"""Deterministic security, mutation-boundary and browser/privacy sensors.

Three read-only sensors, one per concern:

- ``MutationBoundarySensor`` (routine 7) — the ``gaia dev`` authorization
  boundary and unsafe Python execution constructs.
- ``BrowserSinkSensor`` (routine 16) — unsafe markup/navigation sinks in
  hand-authored browser code.
- ``SecretScanSensor`` (routines 16, 14) — credential-shaped strings in tracked
  text files. A match is never stored or printed, only a short fingerprint.

All of them emit drift observations only, one per subject, and are exhaustive
over their own domain so the controller can retire debt whose condition is no
longer observed. Inventory comes from Git via ``primitives.tracked_files``.

Limitations (stated here because the findings are heuristics):

- Python checks are AST-based and structural; they do not track data flow, so
  an ``exec`` of a variable that only ever holds a trusted constant is still
  reported (confidence 0.8, not 1.0).
- Browser checks are lexical (regular expressions over source text). They see
  neither comments-in-strings nor minified control flow, and an escaper that
  exists in a file is not proven to guard a particular sink.
- The write-site analysis for ungated dev commands follows calls inside the
  handler module and a bounded number of ``gaia_cli`` import hops. It cannot
  see dynamic dispatch, so it can miss a write (false negative) and cannot
  tell scratch output from registry output beyond a path-text heuristic.
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
import tomllib
from collections import Counter
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Iterable

from gaia_cli.steward import credentialDispositions
from gaia_cli.steward.models import Observation, SensorScan, Subject
from gaia_cli.steward.primitives import (
    SensorUnavailable,
    SkipLog,
    finding_payload,
    git_root,
    parse_python,
    read_text_bounded,
    tracked_files,
)
from gaia_cli.steward.primitives.pyast import dotted_name
from gaia_cli.steward.primitives.redact import CREDENTIAL_PATTERNS

_IMPL_PATH = "src/gaia_cli/impl.py"
_DEV_COMMAND_PATH = "src/gaia_cli/commands/dev/__init__.py"
# Dev commands the founder ruled intentionally ungated, each tied to the decided
# record that says so. The exemption holds only while that record exists and is
# still ``decided``; otherwise the command is reported as drift again. Commands
# are matched by name, never by pattern, so a new writer cannot inherit one.
_RECORDED_UNGATED = {
    "assess": "steward-dev-mutation-gates",
    "prefill": "steward-dev-mutation-gates",
}
_DECISIONS_DIR = "founder/steward/decisions"
# Unsafe-execution findings the founder ruled a scoped exception (F6,
# 2026-11-08: "Record a scoped exception for benchmark use only"). An entry is
# (path, pattern, qualified name of a unique module-level function) -> decided
# record id; a same-named method or nested def never matches. A matching finding
# is still reported, annotated ``acknowledged`` with the record; the same
# construct anywhere else (another file, function or pattern) is not covered.
# The exemption holds only while the record exists and is ``decided``.
_RECORDED_EXECUTION_EXCEPTIONS = {
    ("scripts/benchmarks/humaneval/run.py", "exec-nonliteral", "_execAndCheck"):
        "steward-humaneval-exec-benchmark-exception",
}
_GATING_NAME = "MUTATING_DEV_COMMANDS"
_PYTHON_ROOTS = ("src/gaia_cli", "scripts")
_CROSS_MODULE_DEPTH = 1
_MAX_WRITE_SITES = 8


def _rel(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


# --------------------------------------------------------------------------
# Mutation boundary
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class _WriteSite:
    path: str
    line: int
    call: str
    scratch: bool

    def to_dict(self) -> dict[str, Any]:
        return {"path": self.path, "line": self.line, "call": self.call}


_SCRATCH_HINT = re.compile(r"generated-output|tempfile|tmp|temp|\.gaia|cache|scratch", re.IGNORECASE)

_ALWAYS_WRITE_ATTRS = frozenset({"write_text", "write_bytes", "unlink", "mkdir", "touch"})
_SHUTIL_WRITES = frozenset({"copy", "copy2", "copyfile", "copytree", "move", "rmtree"})
_OS_WRITES = frozenset(
    {"remove", "unlink", "rename", "replace", "rmdir", "removedirs", "makedirs", "mkdir"}
)


def _mode_writes(mode: ast.AST | None) -> bool:
    if isinstance(mode, ast.Constant) and isinstance(mode.value, str):
        return any(flag in mode.value for flag in "wax+")
    return False


def _write_call(call: ast.Call) -> str | None:
    """Return a label if ``call`` is a filesystem write, else ``None``."""

    func = call.func
    positional = len(call.args)
    if isinstance(func, ast.Name):
        if func.id == "open":
            mode = call.args[1] if positional > 1 else _keyword(call, "mode")
            return "open(<write mode>)" if _mode_writes(mode) else None
        return None
    if not isinstance(func, ast.Attribute):
        return None
    attr = func.attr
    owner = dotted_name(func.value)
    if owner == "json" and attr == "dump":
        sink = dotted_name(call.args[1]) if positional > 1 else ""
        return None if sink in {"sys.stdout", "sys.stderr"} else "json.dump"
    if owner == "shutil" and attr in _SHUTIL_WRITES:
        return f"shutil.{attr}"
    if owner == "os" and attr in _OS_WRITES:
        return f"os.{attr}"
    if attr == "open" and owner not in {"os", "io", "tarfile", "zipfile", "webbrowser", "Image"}:
        mode = call.args[0] if positional else _keyword(call, "mode")
        return "Path.open(<write mode>)" if _mode_writes(mode) else None
    if attr in _ALWAYS_WRITE_ATTRS:
        return f".{attr}"
    # str.replace takes two arguments; Path.replace/rename take one target.
    if attr in {"rename", "replace"} and positional == 1 and not call.keywords:
        return f"Path.{attr}"
    return None


def _keyword(call: ast.Call, name: str) -> ast.AST | None:
    for keyword in call.keywords:
        if keyword.arg == name:
            return keyword.value
    return None


class _ModuleInfo:
    """Parsed Python module with its functions and import aliases."""

    def __init__(self, rel: str, tree: ast.Module) -> None:
        self.rel = rel
        self.tree = tree
        self.functions: dict[str, ast.AST] = {}
        self.imports: dict[str, tuple[str, str]] = {}
        package = rel[len("src/"):] if rel.startswith("src/") else rel
        parts = package[:-3].split("/") if package.endswith(".py") else package.split("/")
        if parts and parts[-1] == "__init__":
            parts = parts[:-1]
            self.package = ".".join(parts)
        else:
            self.package = ".".join(parts[:-1])
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.functions[node.name] = node
            elif isinstance(node, ast.ClassDef):
                for member in node.body:
                    if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        self.functions.setdefault(member.name, member)
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                module = self._absolute(node)
                for alias in node.names:
                    self.imports[alias.asname or alias.name] = (module, alias.name)

    def _absolute(self, node: ast.ImportFrom) -> str:
        if node.level == 0:
            return node.module or ""
        base = self.package.split(".") if self.package else []
        if node.level > 1:
            base = base[: len(base) - (node.level - 1)]
        return ".".join([*base, *([node.module] if node.module else [])])


class _ModuleLoader:
    def __init__(self, root: Path, skips: SkipLog | None = None) -> None:
        self._root = root
        self._skips = skips
        self._cache: dict[str, _ModuleInfo | None] = {}

    def load(self, dotted: str) -> _ModuleInfo | None:
        if not dotted.startswith("gaia_cli"):
            return None
        if dotted in self._cache:
            return self._cache[dotted]
        info: _ModuleInfo | None = None
        base = self._root / "src" / dotted.replace(".", "/")
        for candidate in (base.with_suffix(".py"), base / "__init__.py"):
            if candidate.is_file():
                tree, error = parse_python(candidate)
                if tree is not None and error is None:
                    info = _ModuleInfo(_rel(self._root, candidate), tree)
                elif self._skips is not None:
                    self._skips.add(
                        "source-file", _rel(self._root, candidate), error or "unparseable Python source"
                    )
                break
        self._cache[dotted] = info
        return info


def _function_write_sites(module: _ModuleInfo, function: ast.AST) -> list[_WriteSite]:
    sites: list[_WriteSite] = []
    for node in ast.walk(function):
        if not isinstance(node, ast.Call):
            continue
        label = _write_call(node)
        if label is None:
            continue
        scratch = bool(_SCRATCH_HINT.search(ast.unparse(node)[:240]))
        sites.append(_WriteSite(module.rel, node.lineno, label, scratch))
    return sites


def _reachable_write_sites(
    loader: _ModuleLoader, module: _ModuleInfo, function_name: str | None
) -> list[_WriteSite]:
    """Collect write sites in a handler and what it calls (bounded)."""

    if function_name is None or function_name not in module.functions:
        entries: list[tuple[_ModuleInfo, ast.AST, int]] = [(module, module.tree, 0)]
    else:
        entries = [(module, module.functions[function_name], 0)]
    seen: set[tuple[str, int]] = set()
    sites: list[_WriteSite] = []
    index = 0
    while index < len(entries):
        current, body, depth = entries[index]
        index += 1
        key = (current.rel, getattr(body, "lineno", 0))
        if key in seen:
            continue
        seen.add(key)
        sites.extend(_function_write_sites(current, body))
        for node in ast.walk(body):
            if not isinstance(node, ast.Call):
                continue
            callee: tuple[_ModuleInfo, ast.AST, int] | None = None
            if isinstance(node.func, ast.Name):
                name = node.func.id
                if name in current.functions:
                    callee = (current, current.functions[name], depth)
                elif name in current.imports and depth < _CROSS_MODULE_DEPTH:
                    source, attr = current.imports[name]
                    target = loader.load(source)
                    if target is not None and attr in target.functions:
                        callee = (target, target.functions[attr], depth + 1)
            elif isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
                alias = node.func.value.id
                if alias in current.imports and depth < _CROSS_MODULE_DEPTH:
                    source, attr = current.imports[alias]
                    target = loader.load(f"{source}.{attr}")
                    if target is not None and node.func.attr in target.functions:
                        callee = (target, target.functions[node.func.attr], depth + 1)
            if callee is not None:
                entries.append(callee)
    unique = {(site.path, site.line, site.call): site for site in sites}
    return [unique[key] for key in sorted(unique)]


def _gating_set(tree: ast.Module, rel: str) -> frozenset[str]:
    found: list[frozenset[str]] = []
    for node in ast.walk(tree):
        target: ast.AST | None = None
        value: ast.AST | None = None
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target, value = node.targets[0], node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            target, value = node.target, node.value
        if not (isinstance(target, ast.Name) and target.id == _GATING_NAME):
            continue
        if isinstance(value, ast.Call) and len(value.args) == 1:
            value = value.args[0]
        if not isinstance(value, (ast.Set, ast.List, ast.Tuple)):
            raise SensorUnavailable(f"{rel}: {_GATING_NAME} is not a static collection literal")
        names: set[str] = set()
        for element in value.elts:
            if not (isinstance(element, ast.Constant) and isinstance(element.value, str)):
                raise SensorUnavailable(f"{rel}: {_GATING_NAME} holds a non-literal element")
            names.add(element.value)
        found.append(frozenset(names))
    if not found:
        raise SensorUnavailable(f"{rel}: no {_GATING_NAME} definition was found")
    if len(found) > 1:
        raise SensorUnavailable(f"{rel}: {len(found)} {_GATING_NAME} definitions; cannot choose one")
    return found[0]


def _subparser_variable(tree: ast.Module) -> str:
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and isinstance(node.value, ast.Call)
            and isinstance(node.value.func, ast.Attribute)
            and node.value.func.attr == "add_subparsers"
            and isinstance(_keyword(node.value, "dest"), ast.Constant)
            and _keyword(node.value, "dest").value == "dev_command"  # type: ignore[union-attr]
        ):
            return node.targets[0].id
    raise SensorUnavailable(f"{_DEV_COMMAND_PATH}: no add_subparsers(dest='dev_command') registration")


def _registered_commands(tree: ast.Module) -> list[str]:
    variable = _subparser_variable(tree)
    names: set[str] = set()
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "add_parser"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == variable
            and node.args
            and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)
        ):
            names.add(node.args[0].value)
    if not names:
        raise SensorUnavailable(f"{_DEV_COMMAND_PATH}: no dev subcommand registrations were found")
    return sorted(names)


def _dev_command_compare(test: ast.AST) -> str | None:
    if (
        isinstance(test, ast.Compare)
        and isinstance(test.left, ast.Name)
        and test.left.id == "dev_cmd"
        and len(test.ops) == 1
        and isinstance(test.ops[0], ast.Eq)
        and isinstance(test.comparators[0], ast.Constant)
        and isinstance(test.comparators[0].value, str)
    ):
        return test.comparators[0].value
    return None


def _dispatch_table(tree: ast.Module) -> dict[str, tuple[str, str | None]]:
    """Map dev subcommand -> (handler module, handler function) from the if/elif chain."""

    table: dict[str, tuple[str, str | None]] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.If):
            continue
        name = _dev_command_compare(node.test)
        if name is None or name in table:
            continue
        imports: dict[str, str] = {}
        for statement in node.body:
            if isinstance(statement, ast.ImportFrom) and statement.module:
                for alias in statement.names:
                    imports[alias.asname or alias.name] = statement.module
        called = [
            call.func.id
            for statement in node.body
            for call in ast.walk(statement)
            if isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id in imports
        ]
        if called:
            table[name] = (imports[called[0]], called[0])
    return table


def _entry_guarded(function: ast.AST | None) -> bool:
    """True when ``function`` calls ``require_operator`` unconditionally at entry.

    Only a docstring, imports and call-free assignments may precede the guard
    call, all at the function's top level; a guard inside a branch, a ``try``
    or after other work does not count.
    """

    if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    for statement in function.body:
        if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call):
            return dotted_name(statement.value.func).endswith("require_operator")
        if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant):
            continue
        if isinstance(statement, (ast.Import, ast.ImportFrom)):
            continue
        if isinstance(statement, (ast.Assign, ast.AnnAssign)) and not any(
            isinstance(node, ast.Call) for node in ast.walk(statement)
        ):
            continue
        return False
    return False


def _conditionally_gated(tree: ast.Module) -> frozenset[str]:
    """Names gated by a guard ``if`` that calls ``require_operator`` in its body."""

    names: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.If):
            continue
        calls_guard = any(
            isinstance(call, ast.Call) and dotted_name(call.func).endswith("require_operator")
            for statement in node.body
            for call in ast.walk(statement)
        )
        if not calls_guard:
            continue
        for part in ast.walk(node.test):
            name = _dev_command_compare(part)
            if name is not None:
                names.add(name)
    return frozenset(names)


_LEGACY_MODULE = "gaia_cli.impl"
_PYPROJECT = "pyproject.toml"
_ENTRY_HOPS = 3


def _entry_points(root: Path) -> list[tuple[str, str]]:
    """Return ``(module, callable)`` for every ``[project.scripts]`` entry; empty when unknown."""

    if _PYPROJECT not in tracked_files(root, [_PYPROJECT], require_any=False):
        return []
    try:
        data = tomllib.loads(read_text_bounded(root / _PYPROJECT))
    except tomllib.TOMLDecodeError as exc:
        raise SensorUnavailable(f"{_PYPROJECT} is not valid TOML") from exc
    scripts = data.get("project", {}).get("scripts", {})
    entries: list[tuple[str, str]] = []
    if isinstance(scripts, dict):
        for target in scripts.values():
            if isinstance(target, str) and ":" in target:
                module, _, function = target.partition(":")
                entries.append((module.strip(), function.strip().split("[", 1)[0].strip()))
    return sorted(entries)


def _module_tree(root: Path, dotted: str) -> ast.Module | None:
    base = Path(*dotted.split("."))
    for candidate in (root / "src" / base.with_suffix(".py"), root / "src" / base / "__init__.py",
                      root / base.with_suffix(".py"), root / base / "__init__.py"):
        if candidate.is_file():
            tree, error = parse_python(candidate)
            return tree if error is None else None
    return None


def _calls_legacy_main(tree: ast.Module, function: str) -> bool:
    """Whether ``function`` is, or (through same-module calls) calls, the legacy ``main``."""

    legacy_aliases: set[str] = set()
    legacy_mains: set[str] = set()
    package, _, leaf = _LEGACY_MODULE.rpartition(".")
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == _LEGACY_MODULE and alias.asname:
                    legacy_aliases.add(alias.asname)
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            for alias in node.names:
                if node.module == package and alias.name == leaf:
                    legacy_aliases.add(alias.asname or alias.name)
                elif node.module == _LEGACY_MODULE and alias.name == "main":
                    legacy_mains.add(alias.asname or alias.name)
    functions = {
        node.name: node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    if function in legacy_mains and function not in functions:
        return True
    pending, seen = [function], set()
    while pending:
        name = pending.pop()
        if name in seen or name not in functions:
            continue
        seen.add(name)
        for node in ast.walk(functions[name]):
            if not isinstance(node, ast.Call):
                continue
            dotted = dotted_name(node.func)
            if dotted == f"{_LEGACY_MODULE}.main" or (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "main"
                and dotted_name(node.func.value) in legacy_aliases
            ):
                return True
            if isinstance(node.func, ast.Name):
                if node.func.id in legacy_mains:
                    return True
                pending.append(node.func.id)
    return False


def _legacy_dispatcher_reachable(root: Path) -> bool:
    """True when a ``[project.scripts]`` entry point runs ``gaia_cli.impl.main``.

    The legacy ``MUTATING_DEV_COMMANDS`` set only matters if its dispatcher can
    run. When every entry point routes elsewhere, the legacy module is dead code
    (the dead-code detector's concern) and comparing its set to the live gate
    would report a disagreement nobody can reach.
    """

    for module, function in _entry_points(root):
        if module == _LEGACY_MODULE:
            return True
        tree = _module_tree(root, module)
        if tree is not None and _calls_legacy_main(tree, function):
            return True
    return False


class MutationBoundarySensor:
    """Detect ungated ``gaia dev`` mutations and unsafe Python execution."""

    id = "mutation-boundary"
    debt_kinds = ("ungated_mutation", "unsafe_execution")
    routine_ids = (7,)
    resolution_scope = "exhaustive"

    def scan(self, repo_root: Path, observed_at: str) -> list[Observation]:
        return list(self.scan_detailed(repo_root, observed_at).observations)

    def scan_detailed(self, repo_root: Path, observed_at: str) -> SensorScan:
        """Observations plus the subjects this scan could not evaluate.

        A dev command whose handler cannot be analysed, or a Python file with a
        syntax error, is unknown rather than clean: the controller must not
        sweep this sensor's debt while any such subject exists.
        """

        root = git_root(repo_root)
        skips = SkipLog()
        observations = self._gating_observations(root, observed_at, skips)
        observations.extend(self._execution_observations(root, observed_at, skips))
        return SensorScan(tuple(observations), skips.entries())

    # -- ungated_mutation -------------------------------------------------

    def _gating_observations(
        self, root: Path, observed_at: str, skips: SkipLog
    ) -> list[Observation]:
        tracked_files(root, [_DEV_COMMAND_PATH], require_any=True)
        reachable = _legacy_dispatcher_reachable(root)
        legacy_present = bool(tracked_files(root, [_IMPL_PATH], require_any=False))
        if reachable and not legacy_present:
            raise SensorUnavailable(f"{_IMPL_PATH} is an entry point's dispatcher but is not tracked")
        legacy = (
            _gating_set(self._parse_required(root / _IMPL_PATH, _IMPL_PATH), _IMPL_PATH)
            if legacy_present
            else frozenset()
        )
        dev_tree = self._parse_required(root / _DEV_COMMAND_PATH, _DEV_COMMAND_PATH)
        live = _gating_set(dev_tree, _DEV_COMMAND_PATH)
        conditional = _conditionally_gated(dev_tree)
        registered = _registered_commands(dev_tree)
        dispatch = _dispatch_table(dev_tree)

        observations: list[Observation] = []
        # The two sets are compared only when the legacy dispatcher can run.
        disagreements = [
            {"command": name, "inLive": name in live, "inLegacy": name in legacy}
            for name in sorted(live ^ legacy)
        ] if reachable else []
        if disagreements:
            observations.append(
                Observation(
                    kind="ungated_mutation",
                    subject=Subject(type="cli-surface", id="mutating-dev-commands"),
                    observed_at=observed_at,
                    source=self.id,
                    status="drift",
                    current_state={"setsAgree": True},
                    observed_state={
                        **finding_payload(disagreements),
                        "setsAgree": False,
                        "liveSet": {"path": _DEV_COMMAND_PATH, "size": len(live)},
                        "legacySet": {"path": _IMPL_PATH, "size": len(legacy)},
                    },
                    confidence=1.0,
                    provenance={
                        "check": "two MUTATING_DEV_COMMANDS definitions compared via AST",
                        "liveSet": _DEV_COMMAND_PATH,
                        "legacySet": _IMPL_PATH,
                    },
                )
            )

        loader = _ModuleLoader(root, skips)
        unanalysed: list[str] = []
        for name in registered:
            if name in live or name in conditional:
                continue
            handler = dispatch.get(name)
            if handler is None:
                unanalysed.append(name)
                skips.add("cli-surface", f"dev:{name}", "no analysable dispatch handler for this registered dev command")
                continue
            module = loader.load(handler[0])
            if module is None:
                unanalysed.append(name)
                skips.add("cli-surface", f"dev:{name}", "handler module could not be loaded or parsed")
                continue
            sites = _reachable_write_sites(loader, module, handler[1])
            if not sites:
                continue
            scratch_only = all(site.scratch for site in sites)
            gated_in_handler = _entry_guarded(module.functions.get(handler[1]) if handler[1] else None)
            finding = {
                "command": name,
                "handler": f"{handler[0]}:{handler[1]}",
                "writeSiteCount": len(sites),
                "writeSites": [site.to_dict() for site in sites[:_MAX_WRITE_SITES]],
                "inLegacySet": name in legacy,
                "writesLookLikeScratch": scratch_only,
                # #2283 S6 (annotation): the handler itself calls require_operator
                # unconditionally before any other work. The command is still
                # drift: it is absent from the canonical gating set.
                "gatedInHandler": gated_in_handler,
                "inCanonicalSet": False,
            }
            exemption = self._decidedExemption(root, name)
            if exemption is not None:
                observations.append(
                    Observation(
                        kind="ungated_mutation",
                        subject=Subject(type="cli-surface", id=f"dev:{name}"),
                        observed_at=observed_at,
                        source=self.id,
                        status="healthy",
                        current_state={"gated": True},
                        observed_state={
                            "gated": False,
                            "intentionallyUngated": True,
                            "decisionRecord": f"{_DECISIONS_DIR}/{exemption}.json",
                            "writeSiteCount": len(sites),
                        },
                        confidence=1.0,
                        provenance={"check": "founder-decided exemption", "decision": exemption},
                    )
                )
                continue
            observations.append(
                Observation(
                    kind="ungated_mutation",
                    subject=Subject(type="cli-surface", id=f"dev:{name}"),
                    observed_at=observed_at,
                    source=self.id,
                    status="drift",
                    current_state={"gated": True},
                    observed_state={
                        **finding_payload([finding]),
                        "gated": False,
                        "gatedInHandler": gated_in_handler,
                        "inCanonicalSet": False,
                    },
                    confidence=0.5 if scratch_only else 0.7,
                    provenance={
                        "check": "registered dev subcommand with filesystem writes absent from the live gating set",
                        "gatingSet": _DEV_COMMAND_PATH,
                        "unanalysedCommands": unanalysed,
                        "note": (
                            "writes appear to target scratch/cache paths"
                            if scratch_only
                            else "writes are reachable from the handler; target not proven to be registry state"
                        ),
                    },
                )
            )
        return observations

    @staticmethod
    def _decidedRecord(root: Path, record_id: str) -> bool:
        try:
            record = json.loads((root / _DECISIONS_DIR / f"{record_id}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        return isinstance(record, dict) and record.get("id") == record_id and record.get("status") == "decided"

    def _acknowledgeExceptions(
        self, root: Path, rel: str, tree: ast.Module, findings: list[dict[str, Any]]
    ) -> None:
        """Annotate findings covered by a decided scoped exception (F6); never drop them."""

        scoped = {
            (pattern, function): record
            for (path, pattern, function), record in _RECORDED_EXECUTION_EXCEPTIONS.items()
            if path == rel
        }
        if not scoped:
            return
        # Scope is the qualified name of the innermost enclosing def/class, so
        # "_execAndCheck" means the module-level function only: a same-named
        # method ("Other._execAndCheck") or a nested def ("_execAndCheck.inner")
        # is a different scope. A name defined more than once at module level is
        # ambiguous and fails closed for every definition (#2372 review).
        spans: list[tuple[int, int, str]] = []

        def collect(node: ast.AST, prefix: str) -> None:
            for child in ast.iter_child_nodes(node):
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    qualname = f"{prefix}.{child.name}" if prefix else child.name
                    spans.append((child.lineno, child.end_lineno or child.lineno, qualname))
                    collect(child, qualname)
                else:
                    collect(child, prefix)

        collect(tree, "")
        top_level = Counter(name for start, end, name in spans if "." not in name)
        for item in findings:
            # The innermost enclosing scope is the one that starts last.
            qualname = max(
                ((start, name) for start, end, name in spans if start <= item["line"] <= end),
                default=(0, None),
            )[1]
            record = scoped.get((item["pattern"], qualname))
            if record is None or top_level.get(qualname, 0) != 1:
                continue
            if self._decidedRecord(root, record):
                item["acknowledged"] = True
                item["decisionRecord"] = f"{_DECISIONS_DIR}/{record}.json"
                item["scope"] = f"{rel}:{qualname} ({item['pattern']}), benchmark use only"

    @staticmethod
    def _decidedExemption(root: Path, name: str) -> str | None:
        """Return the decided record id that exempts ``name``, or None (fail closed)."""

        record_id = _RECORDED_UNGATED.get(name)
        if record_id is None:
            return None
        try:
            record = json.loads((root / _DECISIONS_DIR / f"{record_id}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if isinstance(record, dict) and record.get("id") == record_id and record.get("status") == "decided":
            return record_id
        return None

    @staticmethod
    def _parse_required(path: Path, rel: str) -> ast.Module:
        tree, error = parse_python(path)
        if tree is None:
            raise SensorUnavailable(f"{rel} cannot be parsed: {error}")
        return tree

    # -- unsafe_execution -------------------------------------------------

    def _execution_observations(
        self, root: Path, observed_at: str, skips: SkipLog
    ) -> list[Observation]:
        paths = tracked_files(root, _PYTHON_ROOTS, suffixes=(".py",))
        observations: list[Observation] = []
        syntax_errors = 0
        for rel in paths:
            tree, error = parse_python(root / rel)
            if tree is None:
                syntax_errors += 1
                skips.add("source-file", rel, error or "unparseable Python source")
                continue
            findings = _UnsafeVisitor(tree).findings()
            if not findings:
                continue
            self._acknowledgeExceptions(root, rel, tree, findings)
            ambiguous = all(item.get("ambiguous") for item in findings)
            unacknowledged = [item for item in findings if not item.get("acknowledged")]
            observations.append(
                Observation(
                    kind="unsafe_execution",
                    subject=Subject(type="source-file", id=rel),
                    observed_at=observed_at,
                    source=self.id,
                    # Healthy only when every finding is covered by a decided
                    # scoped exception; the findings stay listed either way.
                    status="drift" if unacknowledged else "healthy",
                    current_state={"unsafeConstructs": 0},
                    observed_state={
                        **finding_payload(findings),
                        "patternCounts": dict(sorted(Counter(item["pattern"] for item in findings).items())),
                        "acknowledgedCount": len(findings) - len(unacknowledged),
                    },
                    confidence=0.5 if ambiguous else 0.8,
                    provenance={
                        "check": "AST scan for shell=True, eval/exec, yaml.load, pickle.load, tar extractall",
                        "filesScanned": len(paths),
                        "filesSkippedSyntaxError": syntax_errors,
                    },
                )
            )
        return observations


_SUBPROCESS_FUNCS = frozenset(
    {"run", "call", "check_call", "check_output", "Popen", "getoutput", "getstatusoutput"}
)
_SAFE_YAML_LOADERS = frozenset({"SafeLoader", "CSafeLoader", "BaseLoader"})


def _literal_command(node: ast.AST | None) -> bool:
    if node is None:
        return False
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return True
    if isinstance(node, (ast.List, ast.Tuple)):
        return all(isinstance(item, ast.Constant) for item in node.elts)
    if isinstance(node, ast.JoinedStr):
        return not any(isinstance(part, ast.FormattedValue) for part in node.values)
    return False


class _UnsafeVisitor:
    """Structural scan of one module for unsafe execution constructs."""

    def __init__(self, tree: ast.Module) -> None:
        self._tree = tree
        self._modules: dict[str, str] = {}
        self._names: dict[str, tuple[str, str]] = {}
        self._zip: set[str] = set()
        self._tar: set[str] = set()
        self._safe_loader_classes: set[str] = set()
        self._safe_loader_names: set[str] = set()
        self._extended: set[str] = set()
        self._prepare()
        self._prepare_yaml_loaders()

    def _prepare(self) -> None:
        for node in ast.walk(self._tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self._modules[alias.asname or alias.name.split(".")[0]] = alias.name.split(".")[0]
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                for alias in node.names:
                    self._names[alias.asname or alias.name] = (node.module.split(".")[0], alias.name)
            elif isinstance(node, (ast.Assign, ast.withitem)):
                value = node.value if isinstance(node, ast.Assign) else node.context_expr
                targets = (
                    node.targets
                    if isinstance(node, ast.Assign)
                    else ([node.optional_vars] if node.optional_vars is not None else [])
                )
                kind = self._archive_kind(value)
                if kind is None:
                    continue
                for target in targets:
                    if isinstance(target, ast.Name):
                        (self._zip if kind == "zip" else self._tar).add(target.id)

    def _prepare_yaml_loaders(self) -> None:
        """Module-local names that provably hold a safe yaml loader (#2283 S5).

        A class counts only when **every** base is a safe loader (or another such
        class in this module) and the module never registers constructors on it,
        on a base, or on an alias of either (see ``_extended_loaders``). A name
        counts only when every assignment to it in the module is a safe loader,
        including ``getattr(yaml, "CSafeLoader", yaml.SafeLoader)``. Anything
        unresolved stays unsafe, so the finding is still reported.
        """

        classes = [node for node in ast.walk(self._tree) if isinstance(node, ast.ClassDef)]
        self._extended = self._extended_loaders()
        changed = True
        while changed:
            changed = False
            for node in classes:
                if node.name in self._safe_loader_classes or node.name in self._extended:
                    continue
                # Every base must be a known-safe loader: one unsafe or
                # unresolvable base (class M(yaml.UnsafeLoader, yaml.SafeLoader))
                # keeps the class unsafe. A metaclass= keyword can rewrite
                # construction, so it is never trusted either.
                if node.bases and not node.keywords and all(
                    self._names_safe_loader(base, names=False) for base in node.bases
                ):
                    self._safe_loader_classes.add(node.name)
                    changed = True
        verdicts: dict[str, bool] = {}
        for node in ast.walk(self._tree):
            if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for target in targets:
                    if isinstance(target, ast.Name):
                        safe = (
                            isinstance(node, (ast.Assign, ast.AnnAssign))
                            and node.value is not None
                            and self._names_safe_loader(node.value, names=False)
                        )
                        verdicts[target.id] = verdicts.get(target.id, True) and safe
            else:
                # Any other binding of a name (loop, with, walrus, comprehension,
                # parameter, except alias, import) can hold anything.
                bound: list[str] = []
                if isinstance(node, (ast.For, ast.AsyncFor, ast.NamedExpr, ast.comprehension)):
                    bound = [item.id for item in ast.walk(node.target) if isinstance(item, ast.Name)]
                elif isinstance(node, ast.withitem) and node.optional_vars is not None:
                    bound = [item.id for item in ast.walk(node.optional_vars) if isinstance(item, ast.Name)]
                elif isinstance(node, ast.arg):
                    bound = [node.arg]
                elif isinstance(node, ast.ExceptHandler) and node.name:
                    bound = [node.name]
                elif isinstance(node, (ast.Import, ast.ImportFrom)):
                    bound = [alias.asname or alias.name.split(".")[0] for alias in node.names]
                for name in bound:
                    verdicts[name] = False
        self._safe_loader_names = {name for name, safe in verdicts.items() if safe}
        # A class name rebound to anything unsafe is no longer trusted.
        self._safe_loader_classes -= {name for name, safe in verdicts.items() if not safe}

    def _extended_loaders(self) -> set[str]:
        """Loader names (terminal) that this module registers constructors on.

        Covers ``X.add_constructor``/``add_multi_constructor``,
        ``yaml.add_constructor(..., Loader=X)`` (keyword or third positional),
        ``X.yaml_constructors = ...`` / ``X.yaml_constructors[...] = ...`` and a
        class body assigning ``yaml_constructors``. Extending an alias
        (``A = X``) extends ``X``. An extended name is never trusted, including
        the built-in ``SafeLoader`` itself; an extended class also taints its
        subclasses, because a subclass is trusted only through safe bases.
        """

        def terminal(node: ast.AST | None) -> str | None:
            if isinstance(node, ast.Name):
                return node.id
            if isinstance(node, ast.Attribute):
                return node.attr
            return None

        def loader_argument(call: ast.Call) -> ast.AST | None:
            return _keyword(call, "Loader") or (call.args[2] if len(call.args) > 2 else None)

        extended: set[str] = set()
        aliases: dict[str, set[str]] = {}
        for node in ast.walk(self._tree):
            if isinstance(node, ast.Assign) and isinstance(node.value, (ast.Name, ast.Attribute)):
                source = terminal(node.value)
                for target in node.targets:
                    if isinstance(target, ast.Name) and source:
                        aliases.setdefault(target.id, set()).add(source)
            if isinstance(node, ast.Call):
                origin = self._origin(node.func)
                if origin is not None and origin[0] == "yaml" and origin[1] in {
                    "add_constructor", "add_multi_constructor",
                }:
                    # yaml.add_constructor without Loader= targets Loader,
                    # FullLoader and UnsafeLoader, never a safe loader.
                    name = terminal(loader_argument(node))
                    if name:
                        extended.add(name)
                elif isinstance(node.func, ast.Attribute) and node.func.attr in {
                    "add_constructor", "add_multi_constructor",
                }:
                    name = terminal(node.func.value)
                    if name:
                        extended.add(name)
            if isinstance(node, (ast.Assign, ast.AugAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for target in targets:
                    base = target.value if isinstance(target, ast.Subscript) else target
                    if isinstance(base, ast.Attribute) and base.attr in {"yaml_constructors", "yaml_multi_constructors"}:
                        name = terminal(base.value)
                        if name:
                            extended.add(name)
            if isinstance(node, ast.ClassDef):
                for statement in node.body:
                    if isinstance(statement, ast.Assign) and any(
                        isinstance(target, ast.Name)
                        and target.id in {"yaml_constructors", "yaml_multi_constructors"}
                        for target in statement.targets
                    ):
                        extended.add(node.name)
        changed = True
        while changed:
            changed = False
            for alias, sources in aliases.items():
                if alias in extended:
                    for source in sources - extended:
                        extended.add(source)
                        changed = True
        return extended

    def _names_safe_loader(self, node: ast.AST, *, names: bool = True) -> bool:
        if isinstance(node, ast.IfExp):
            return self._names_safe_loader(node.body, names=names) and self._names_safe_loader(node.orelse, names=names)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "getattr":
            args = node.args
            if (
                len(args) == 3
                and isinstance(args[0], ast.Name)
                and self._modules.get(args[0].id) == "yaml"
                and isinstance(args[1], ast.Constant)
                and args[1].value in _SAFE_YAML_LOADERS
            ):
                return self._names_safe_loader(args[2], names=names)
            return False
        if isinstance(node, ast.Name):
            if node.id in self._extended:
                return False
            if node.id in self._safe_loader_classes or (names and node.id in self._safe_loader_names):
                return True
            origin = self._names.get(node.id)
            return (
                origin is not None
                and origin[0] == "yaml"
                and origin[1] in _SAFE_YAML_LOADERS
                and origin[1] not in self._extended
            )
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            return (
                self._modules.get(node.value.id) == "yaml"
                and node.attr in _SAFE_YAML_LOADERS
                and node.attr not in self._extended
            )
        return False

    @staticmethod
    def _archive_kind(value: ast.AST) -> str | None:
        if not isinstance(value, ast.Call):
            return None
        name = dotted_name(value.func)
        if name.endswith("ZipFile"):
            return "zip"
        if name.endswith(("tarfile.open", "TarFile", "TarFile.open")):
            return "tar"
        return None

    def _origin(self, func: ast.AST) -> tuple[str, str] | None:
        """Resolve a call target to ``(module, attribute)`` through import aliases."""

        if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
            module = self._modules.get(func.value.id)
            if module is not None:
                return module, func.attr
        if isinstance(func, ast.Name) and func.id in self._names:
            return self._names[func.id]
        return None

    def findings(self) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for node in ast.walk(self._tree):
            if isinstance(node, ast.Call):
                results.extend(self._check(node))
        results.sort(key=lambda item: (item["line"], item["pattern"]))
        return results

    def _check(self, call: ast.Call) -> Iterable[dict[str, Any]]:
        origin = self._origin(call.func)
        line = call.lineno
        if origin is not None and origin[0] == "subprocess" and origin[1] in _SUBPROCESS_FUNCS:
            shell = _keyword(call, "shell")
            if isinstance(shell, ast.Constant) and shell.value is True:
                command = call.args[0] if call.args else _keyword(call, "args")
                if not _literal_command(command):
                    yield {"line": line, "pattern": "subprocess-shell-true-nonliteral"}
        if isinstance(call.func, ast.Name) and call.func.id in {"eval", "exec"} and call.args:
            argument = call.args[0]
            if not (isinstance(argument, ast.Constant) and isinstance(argument.value, str)):
                yield {"line": line, "pattern": f"{call.func.id}-nonliteral"}
        if origin is not None and origin[0] == "yaml" and origin[1] in {"load", "load_all", "unsafe_load"}:
            if origin[1] == "unsafe_load" or not self._safe_loader(call):
                yield {"line": line, "pattern": f"yaml-{origin[1]}-unsafe-loader"}
        if origin is not None and origin[0] in {"pickle", "cPickle", "_pickle"} and origin[1] in {"load", "loads"}:
            yield {"line": line, "pattern": f"pickle-{origin[1]}"}
        if isinstance(call.func, ast.Attribute) and call.func.attr == "extractall":
            if _keyword(call, "filter") is None:
                receiver = call.func.value.id if isinstance(call.func.value, ast.Name) else ""
                if receiver in self._zip:
                    return
                known_tar = receiver in self._tar
                yield {
                    "line": line,
                    "pattern": "tarfile-extractall-no-filter",
                    "ambiguous": not known_tar,
                    **({} if known_tar else {"note": "receiver type not proven to be a tar archive"}),
                }

    def _safe_loader(self, call: ast.Call) -> bool:
        loader = _keyword(call, "Loader") or _keyword(call, "loader")
        if loader is None and len(call.args) > 1:
            loader = call.args[1]
        if loader is None:
            return False
        terminal = dotted_name(loader).split(".")[-1]
        if terminal in _SAFE_YAML_LOADERS and terminal not in self._extended:
            return True
        # #2283 S5: a module-local SafeLoader subclass or a name bound only to
        # safe loaders (e.g. getattr(yaml, "CSafeLoader", yaml.SafeLoader)).
        return self._names_safe_loader(loader)


# --------------------------------------------------------------------------
# Browser sinks
# --------------------------------------------------------------------------

_BROWSER_EXCLUDE = (
    "docs/graph",
    "docs/api",
    "docs/og",
    "docs/u",
    "docs/okf",
    "docs/experiments",
)
# The house helper is a local ``function esc(s)`` (page-ia.js, site-nav.js, ...);
# ``esc(`` is matched as a call or definition, never as a prefix of another word.
_ESCAPER = re.compile(r"escape|esc[A-Z_]|\besc\s*\(|sanitize|DOMPurify")
# The audited per-line marker the repository's own guard defines
# (scripts/check_html_sinks.py SUPPRESS). A reason is required. A marked sink
# is still reported: the marker only annotates it as acknowledged.
_SINK_ACK = re.compile(r"gaia-html-sink-ok:\s*(\S.*)")
# An HTML comment may also end with the browser-tolerated ``--!>``, so the reason
# must stop at either ``-->`` or ``--!>`` (CodeQL: bad HTML filtering regexp).
_SINK_ACK_TRAILER = re.compile(r"\*/|--!?>")
_HTML_ASSIGN = re.compile(r"\.(innerHTML|outerHTML)\s*\+?=(?!=)\s*")
_INSERT_ADJACENT = re.compile(r"\.insertAdjacentHTML\s*\(\s*[^,()]+,\s*")
_DOCUMENT_WRITE = re.compile(r"\bdocument\.write(?:ln)?\s*\(")
# Calls that parse a string as HTML; the same list scripts/check_html_sinks.py
# watches (tests compare the two). DOMParser.parseFromString builds an inert
# document, so it is deliberately absent.
_HTML_CALL_SINKS = ("createContextualFragment", "setHTMLUnsafe", "parseHTMLUnsafe")
_HTML_CALL = re.compile(rf"\.({'|'.join(_HTML_CALL_SINKS)})\s*(?:\?\.)?\(\s*")
_EVAL = re.compile(r"(?<![\w$])eval\s*\(")
_NEW_FUNCTION = re.compile(r"\bnew\s+Function\s*\(")
_STRING_TIMER = re.compile(r"(?<![\w$.])(?:setTimeout|setInterval)\s*\(\s*[\"'`]")
_TAG = re.compile(r"<(?:a|area|form)\b[^<>]*>", re.IGNORECASE)
_ANY_TAG = re.compile(r"<(script|link|img|iframe)\b[^<>]*>", re.IGNORECASE)
_TARGET_BLANK = re.compile(r"\btarget\s*=\s*\\?[\"']?_blank", re.IGNORECASE)
_REL_NOOPENER = re.compile(r"\brel\s*=\s*\\?[\"'][^\"']*noopener", re.IGNORECASE)
_JS_TARGET_BLANK = re.compile(r"\.target\s*=\s*[\"']_blank[\"']")
_INSECURE_URL = re.compile(
    r"\b(?:src|href)\s*=\s*\\?[\"']?http://(?!(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\])(?:[:/\"'\s>]|$))",
    re.IGNORECASE,
)
_JS_INSECURE_URL = re.compile(
    r"\.(?:src|href)\s*=\s*[\"']http://(?!(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\])(?:[:/\"']|$))"
)
_COMMENT_LINE = re.compile(r"^\s*(?://|\*|/\*|<!--)")


def _sink_shape(text: str, position: int) -> str:
    """Classify the HTML handed to a sink at ``position`` (annotation only).

    ``template-interpolation``: a template literal that interpolates ``${...}``.
    ``string-concatenation``: a quoted fragment joined with ``+`` to something
    else (either side). ``expression``: anything else (an identifier, a call, a
    ``join``); whether it carries runtime data is a data-flow question. The
    first two are the classes ``scripts/check_html_sinks.py`` tracks as
    interpolating a runtime value.
    """

    length = len(text)
    while position < length and text[position] in " \t\r\n":
        position += 1
    if position >= length:
        return "expression"
    if text[position] == "`":
        cursor = position + 1
        while cursor < length:
            char = text[cursor]
            if char == "\\":
                cursor += 2
                continue
            if char == "`":
                break
            if char == "$" and text[cursor + 1:cursor + 2] == "{":
                return "template-interpolation"
            cursor += 1
        return "expression"
    end = text.find("\n", position)
    statement = text[position:] if end < 0 else text[position:end]
    statement = statement.split(";", 1)[0]
    if re.match(r"""['"][^'"]*['"]\s*\+""", statement) or re.match(
        r"""[A-Za-z_$][\w$.]*(?:\([^()]*\))?\s*\+\s*['"`]""", statement
    ):
        return "string-concatenation"
    return "expression"


def _pure_literal(text: str, position: int) -> bool:
    """True when the expression at ``position`` is one static string literal."""

    length = len(text)
    while position < length and text[position] in " \t\r\n":
        position += 1
    if position >= length or text[position] not in "\"'`":
        return False
    quote = text[position]
    cursor = position + 1
    while cursor < length:
        char = text[cursor]
        if char == "\\":
            cursor += 2
            continue
        if char == quote:
            break
        if quote == "`" and char == "$" and text[cursor + 1:cursor + 2] == "{":
            return False
        if quote != "`" and char == "\n":
            return False
        cursor += 1
    else:
        return False
    cursor += 1
    while cursor < length and text[cursor] in " \t":
        cursor += 1
    return cursor >= length or text[cursor] in ";\r\n})],/"


class BrowserSinkSensor:
    """Lexical scan of hand-authored browser code for unsafe sinks."""

    id = "browser-sink"
    debt_kinds = ("browser_sink_risk",)
    routine_ids = (16,)
    resolution_scope = "exhaustive"

    def scan(self, repo_root: Path, observed_at: str) -> list[Observation]:
        return list(self.scan_detailed(repo_root, observed_at).observations)

    def scan_detailed(self, repo_root: Path, observed_at: str) -> SensorScan:
        """Observations plus the files that were not valid, bounded UTF-8 text."""

        root = git_root(repo_root)
        paths = tracked_files(root, ["docs"], suffixes=(".js", ".html"), exclude=_BROWSER_EXCLUDE)
        skips = SkipLog()
        observations: list[Observation] = []
        for rel in paths:
            try:
                text = read_text_bounded(root / rel)
            except SensorUnavailable as exc:
                skips.add("source-file", rel, str(exc))
                continue
            findings = self._findings(text)
            if not findings:
                continue
            escaper_only = all(item.get("escaperPresent") for item in findings)
            shapes = Counter(item["shape"] for item in findings if "shape" in item)
            observations.append(
                Observation(
                    kind="browser_sink_risk",
                    subject=Subject(type="source-file", id=rel),
                    observed_at=observed_at,
                    source=self.id,
                    status="drift",
                    current_state={"sinkFindings": 0},
                    observed_state={
                        **finding_payload(findings),
                        "patternCounts": dict(sorted(Counter(item["pattern"] for item in findings).items())),
                        "escaperPresent": bool(_ESCAPER.search(text)),
                        # Annotations (#2283 S2/S3): nothing is filtered out.
                        "shapeCounts": dict(sorted(shapes.items())),
                        "acknowledgedCount": sum(1 for item in findings if item.get("acknowledged")),
                    },
                    confidence=0.4 if escaper_only else 0.6,
                    provenance={
                        "check": "lexical regular-expression scan; data flow is not traced",
                        "filesScanned": len(paths),
                        "excluded": list(_BROWSER_EXCLUDE),
                    },
                )
            )
        skips.require_coverage(len(paths), "browser files")
        return SensorScan(tuple(observations), skips.entries())

    @staticmethod
    def _line(text: str, offset: int) -> int:
        return text.count("\n", 0, offset) + 1

    def _findings(self, text: str) -> list[dict[str, Any]]:
        lines = text.split("\n")
        escaper = bool(_ESCAPER.search(text))

        def live(offset: int) -> bool:
            return not _COMMENT_LINE.match(lines[self._line(text, offset) - 1])

        results: list[dict[str, Any]] = []

        for match in _HTML_ASSIGN.finditer(text):
            if not live(match.start()) or _pure_literal(text, match.end()):
                continue
            item: dict[str, Any] = {
                "line": self._line(text, match.start()),
                "pattern": f"{match.group(1)}-assignment",
                "shape": _sink_shape(text, match.end()),
            }
            if escaper:
                item["escaperPresent"] = True
                item["note"] = "escaper present; data-flow not proven"
            results.append(item)
        for match in _INSERT_ADJACENT.finditer(text):
            if not live(match.start()) or _pure_literal(text, match.end()):
                continue
            item = {
                "line": self._line(text, match.start()),
                "pattern": "insertAdjacentHTML",
                "shape": _sink_shape(text, match.end()),
            }
            if escaper:
                item["escaperPresent"] = True
                item["note"] = "escaper present; data-flow not proven"
            results.append(item)
        for match in _HTML_CALL.finditer(text):
            if not live(match.start()) or text[match.end():match.end() + 1] == ")" \
                    or _pure_literal(text, match.end()):
                continue
            item = {
                "line": self._line(text, match.start()),
                "pattern": match.group(1),
                "shape": _sink_shape(text, match.end()),
            }
            if escaper:
                item["escaperPresent"] = True
                item["note"] = "escaper present; data-flow not proven"
            results.append(item)
        for pattern, label in (
            (_DOCUMENT_WRITE, "document.write"),
            (_EVAL, "eval"),
            (_NEW_FUNCTION, "new-Function"),
            (_STRING_TIMER, "timer-with-string"),
            (_JS_TARGET_BLANK, "target-blank-no-noopener"),
            (_JS_INSECURE_URL, "insecure-http-resource"),
        ):
            for match in pattern.finditer(text):
                if not live(match.start()):
                    continue
                if label == "target-blank-no-noopener" and "noopener" in text:
                    continue
                entry: dict[str, Any] = {"line": self._line(text, match.start()), "pattern": label}
                if label == "document.write":
                    entry["shape"] = _sink_shape(text, match.end())
                results.append(entry)
        for tag in _TAG.finditer(text):
            if _TARGET_BLANK.search(tag.group(0)) and not _REL_NOOPENER.search(tag.group(0)):
                if live(tag.start()):
                    results.append(
                        {"line": self._line(text, tag.start()), "pattern": "target-blank-no-noopener"}
                    )
        for tag in _ANY_TAG.finditer(text):
            if _INSECURE_URL.search(tag.group(0)) and live(tag.start()):
                results.append(
                    {"line": self._line(text, tag.start()), "pattern": "insecure-http-resource"}
                )
        for item in results:
            if "shape" not in item:
                continue  # the marker speaks for HTML sinks only, never eval or links
            marker = _SINK_ACK.search(lines[item["line"] - 1])
            if marker:
                reason = _SINK_ACK_TRAILER.split(marker.group(1), 1)[0].strip()
                if reason:
                    item["acknowledged"] = True
                    item["acknowledgedReason"] = reason[:160]
        unique = {(item["line"], item["pattern"]): item for item in results}
        return [unique[key] for key in sorted(unique)]


# --------------------------------------------------------------------------
# Secret scan
# --------------------------------------------------------------------------

# A file larger than this is not read at all and is reported as a skipped
# subject. Large generated text (embeddings, graph dumps) is well inside it.
_SECRET_MAX_BYTES = 32 * 1024 * 1024
_SECRET_MAX_FILES = 50000
# There is deliberately NO path-based skip. A credential-shaped match under
# tests/ (or any other directory) is judged on its own evidence like every
# other match: an issuer-shaped token stays Class C there until a per-finding
# record decides it, and a generic match is Class B only when its whole value is
# positively benign. Founder ruling: no downgrade solely because of where a file lives.

_SECRET_PATTERNS = CREDENTIAL_PATTERNS


@dataclass
class _SecretTally:
    scanned: int = 0
    # Files that are not valid UTF-8 are still scanned (credential patterns are
    # ASCII), so a stray byte cannot hide a secret; this only counts them.
    nonUtf8: int = 0
    oversize: int = 0
    reasons: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class _Located:
    finding: dict[str, Any]
    contextHash: str


class SecretScanSensor:
    """Find credential-shaped strings; store only a fingerprint, never the value.

    Routing defaults to Class C (``credential_leak``). The scanner never classifies
    a credential finding as B (``credential_review``) from source text alone.
    A credential finding leaves Class C in two ways only (see ``credentialDispositions``):
    an independently verified per-finding disposition record decides it, or the
    founder's pinned FD-01 list names it exactly, which moves it, still open, to
    Class B review. Everything else, including every reference-looking value, stays C.
    """

    id = "secret-scan"
    debt_kinds = ("credential_leak", "credential_review")
    routine_ids = (16, 14)
    resolution_scope = "exhaustive"

    def scan(self, repo_root: Path, observed_at: str) -> list[Observation]:
        return list(self.scan_detailed(repo_root, observed_at).observations)

    def scan_detailed(self, repo_root: Path, observed_at: str) -> SensorScan:
        """Observations plus the files too large to read.

        Every readable file is scanned, binary or not: a leak must not be
        hidden by appending a non-UTF-8 byte. Only a file above the size
        ceiling is unevaluated, and it is reported rather than dropped.
        """

        root = git_root(repo_root)
        paths = tracked_files(root, ["."], max_files=_SECRET_MAX_FILES)
        tally = _SecretTally()
        skips = SkipLog()
        per_file: list[tuple[str, list[_Located]]] = []
        registry = credentialDispositions.loadRegistry(root)
        for rel in paths:
            full = root / rel
            try:
                size = full.stat().st_size
                if size > _SECRET_MAX_BYTES:
                    tally.oversize += 1
                    skips.add("source-file", rel, f"larger than the {_SECRET_MAX_BYTES}-byte read limit")
                    continue
                data = full.read_bytes()
            except OSError as exc:
                raise SensorUnavailable(f"cannot read {rel}: {exc}") from exc
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                tally.nonUtf8 += 1
                text = data.decode("utf-8", errors="replace")
            tally.scanned += 1
            located = self._locate(rel, text, tally)
            if located:
                per_file.append((rel, located))

        summary = {
            "filesScanned": tally.scanned,
            "scannedNonUtf8": tally.nonUtf8,
            "skippedOversize": tally.oversize,
        }
        if registry.rejected:
            summary["rejectedDispositionRecords"] = len(registry.rejected)
        observations: list[Observation] = []
        for rel, located in per_file:
            observations.extend(self._observe(rel, located, registry, summary, observed_at))
        skips.require_coverage(len(paths), "tracked files")
        return SensorScan(tuple(observations), skips.entries())

    def _observe(
        self,
        rel: str,
        located: list[_Located],
        registry: credentialDispositions.Registry,
        summary: dict[str, Any],
        observed_at: str,
    ) -> list[Observation]:
        findings = [item.finding for item in located]
        private = any(item["pattern"] == "private-key-block" for item in findings)
        confidence = 1.0 if private else 0.9
        subject = Subject(type="source-file", id=rel)
        current = {"credentialMatches": 0}
        leak = Observation(
            kind="credential_leak",
            subject=subject,
            observed_at=observed_at,
            source=self.id,
            status="drift",
            current_state=current,
            observed_state=self._payload(findings),
            confidence=confidence,
            provenance={
                "check": "credential-shaped regular expressions; matches are fingerprinted, never stored",
                **summary,
            },
        )
        # A finding is decided only by one independently verified record that
        # matches debt id, path, pattern, fingerprint, occurrence and its stable
        # source context (line, surrounding window, enclosing scope chain).
        # Unrelated edits elsewhere in the file do not matter; a changed token,
        # line, window or scope does.
        indexes = credentialDispositions.occurrences(findings)
        # Identical occurrences (same pattern, fingerprint AND context) cannot be
        # told apart after any edit, so neither is rebound: fail closed.
        shared = Counter((item.finding["pattern"], item.finding["fingerprint"], item.contextHash) for item in located)
        distinct = [
            shared[(item.finding["pattern"], item.finding["fingerprint"], item.contextHash)] == 1 for item in located
        ]
        matches = [
            registry.match(leak.debt_id, rel, item.finding, index, item.contextHash) if alone else None
            for item, index, alone in zip(located, indexes, distinct)
        ]
        # Findings the founder's pinned list (FD-01) sends to review. They stay open.
        review = [
            item
            for item, index, alone, match in zip(located, indexes, distinct, matches)
            if match is None and alone and registry.listed(rel, item.finding, index, item.contextHash)
        ]
        decided = [(item, match) for item, match in zip(located, matches) if match is not None]
        undecided = [item for item, match in zip(located, matches) if match is None]
        if not undecided:
            state = {
                "decidedDisposition": True,
                "decisionRecord": f"{credentialDispositions.DECISIONSDIR}/{credentialDispositions.RULINGID}.json",
                "findingCount": len(findings),
                "dispositions": [match.summary(item.finding["line"]) for item, match in decided],
            }
            provenance = {
                "check": "founder-decided per-finding credential dispositions, exact debt/path/pattern/fingerprint/occurrence/line match",
                "decision": credentialDispositions.RULINGID,
                **summary,
            }
            return [
                Observation(
                    kind=kind, subject=subject, observed_at=observed_at, source=self.id, status="healthy",
                    current_state=current, observed_state=state, confidence=confidence, provenance=provenance,
                )
                for kind in ("credential_leak", "credential_review")
            ]
        annotations: dict[str, Any] = {}
        if decided:
            annotations = {
                "decidedFindings": [match.summary(item.finding["line"]) for item, match in decided],
                "undecidedFindingCount": len(undecided),
            }
        if not review:
            return [replace(leak, observed_state={**leak.observed_state, **annotations})] if annotations else [leak]
        routed = {id(item) for item in review}
        kept = [item for item in located if id(item) not in routed]
        if annotations:
            annotations["undecidedFindingCount"] = len(undecided) - len(review)
        reviewDebt = replace(
            leak,
            kind="credential_review",
            observed_state={
                **self._payload([item.finding for item in review]),
                "reviewList": f"{credentialDispositions.DECISIONSDIR}/{credentialDispositions.REVIEWLISTID}.json",
            },
        )
        if len(undecided) > len(review):
            leak = replace(leak, observed_state={**self._payload([item.finding for item in kept]), **annotations})
        else:
            # Nothing Class C is left in this file. The findings are not resolved: they are open under review.
            leak = replace(leak, status="healthy", observed_state={
                "reclassifiedTo": "credential_review", "reviewDebtId": reviewDebt.debt_id, **annotations,
            })
        return [leak, reviewDebt]

    @staticmethod
    def _payload(findings: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            **finding_payload(findings),
            "patternCounts": dict(sorted(Counter(item["pattern"] for item in findings).items())),
        }

    @staticmethod
    def _locate(rel: str, text: str, tally: _SecretTally) -> list[_Located]:
        results: list[_Located] = []
        lines: list[str] | None = None
        for name, pattern in _SECRET_PATTERNS:
            for match in pattern.finditer(text):
                matched = match.group(0)
                if name == "openai-api-key" and not any(char.isdigit() for char in matched):
                    continue
                if lines is None:
                    lines = text.split("\n")
                number = text.count("\n", 0, match.start()) + 1
                results.append(
                    _Located(
                        finding={
                            "line": number,
                            "pattern": name,
                            "fingerprint": hashlib.sha256(matched.encode("utf-8")).hexdigest()[:12],
                        },
                        contextHash=credentialDispositions.contextHash(lines, number - 1),
                    )
                )
        return sorted(
            results, key=lambda item: (item.finding["line"], item.finding["pattern"], item.finding["fingerprint"])
        )

    @staticmethod
    def _findings(rel: str, text: str, tally: _SecretTally) -> list[dict[str, Any]]:
        return [item.finding for item in SecretScanSensor._locate(rel, text, tally)]
