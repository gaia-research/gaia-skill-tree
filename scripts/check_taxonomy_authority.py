#!/usr/bin/env python3
"""
check_taxonomy_authority.py — Yggdrasil II taxonomy guard (hard fail)

The registry has two skill types, `basic` and `fusion`. `extra`, `ultimate` and
`unique` are retired TYPE values (#997). Code that still reads or writes them as
a type does not crash: a filter returns nothing, a glyph map falls back, a count
is short (#1230). This guard finds that code. Branch, rank and type questions go
through src/gaia_cli/taxonomy.py.

WHAT IT FLAGS
  type-branch   a type read compared with a retired word: `x.type === 'extra'`,
                `x["type"] == "unique"`, `x.get("type") in ["extra", "ultimate"]`,
                a match/switch case, also through a local or a named constant
  type-write    a retired word stored as a type: `stype = "extra"`,
                `{"type": "extra"}`, `f(skill_type="extra")`, a default value,
                a branch of `type: ok ? 'extra' : 'basic'`
  type-table    a map, list, union or pattern of type words that includes a
                retired one, and a lookup of a retired key in a type/tier table
  type-path     `registry/nodes/extra` and the like
  deleted-shim  a call to a resolver removed in Yggdrasil II PR3b
  unreadable    a file with these words in it that it cannot read or parse

WHAT IT LEAVES ALONE
  The same words on their live axes: the `unique` branch next to `standard` and
  `suite`, the rank words Extra / Ultimate / Unique, `args.extra`, CSS tokens,
  comments and docstrings. A list of words is a type table if it holds two or
  more type words, one of them retired. A list with a branch or rank word in it
  is about that axis instead, unless it also names `basic` or `fusion`.

HOW
  Python is parsed with `ast`. JavaScript, TypeScript and inline <script> blocks
  go through a small lexer that separates comments and strings from code first.
  A file the lexer cannot follow to the end is reported, not skipped. Workflows
  are checked line by line for comparisons, writes, patterns and paths.

EXCEPTIONS
  EXCLUDE_GLOBS skips whole files that are not live code. Each ALLOWED entry
  excuses one finding, named by its file, its label and its exact lines, and says
  why. An entry that matches nothing, or more than one place, fails the run. So
  the list cannot outlive the code it describes, and cannot cover new code.

Usage: python scripts/check_taxonomy_authority.py
"""

import ast
import bisect
import fnmatch
import re
import sys
from collections import namedtuple
from pathlib import Path

# Force UTF-8 output on Windows so unicode chars in print() don't crash.
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
if sys.stderr.encoding and sys.stderr.encoding.lower() not in ("utf-8", "utf8"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# Vocabulary
# ---------------------------------------------------------------------------

RETIRED = frozenset({"extra", "ultimate", "unique"})
LIVE = frozenset({"basic", "fusion"})
TYPE_WORDS = RETIRED | LIVE
# Words of the branch and rank axes, which also use the retired type words.
OTHER_AXES = frozenset({"standard", "suite", "unawakened", "awakened", "named", "evolved", "apex"})

RATIONALE = {
    "type-branch": "compares a type with a retired word; use taxonomy.isFusion() / typeFor() / branchFor()",
    "type-write": "stores a retired word as a type; the live types are basic and fusion",
    "type-table": "type table with a retired key; key it on basic/fusion, or on the branch or rank",
    "type-path": "folder of a retired type; registry/nodes holds only basic/ and fusion/",
    "deleted-shim": "call to a resolver deleted in PR3b; use taxonomy.branchFor()/rankWord()",
    "unreadable": "cannot be read or parsed, so it cannot be checked",
}


def isTypeTable(words) -> bool:
    """True iff a collection of words lists skill types and includes a retired one."""
    found = set(words)
    if not found & RETIRED or len(found & TYPE_WORDS) < 2:
        return False
    # Only the type axis has `basic` and `fusion`, so either one settles it.
    return bool(found & LIVE) or not found & OTHER_AXES


def isTypeMap(keys, values) -> bool:
    """The same for a map. `{"type": "fusion", "branch": "unique"}` is a skill, not a table."""
    keys = list(keys)
    isRecord = "branch" in keys or any(map(isTypeName, keys))
    return isTypeTable(keys) or (not isRecord and isTypeTable(values))


def isTypeName(name: str) -> bool:
    """`type`, `stype`, `skill_type`, `skillTypes`, `tier`: names that hold a type."""
    return name.lower().rstrip("s").endswith(("type", "tier"))


def mentionsRetired(source: str) -> bool:
    """A quick look: without a retired word in it, a text holds nothing to find."""
    lowered = source.lower()
    return any(word in lowered for word in RETIRED)


# ---------------------------------------------------------------------------
# Scope and exceptions
# ---------------------------------------------------------------------------

# scripts/pr_guards.py must select this guard for every one of these
# (tests/test_check_taxonomy_authority.py).
SCAN_GLOBS = [
    "docs/**/*.js",
    "docs/**/*.html",
    "src/**/*.py",
    "scripts/**/*.py",
    "scripts/**/*.js",
    "scripts/**/*.mjs",
    "scripts/**/*.ts",
    "scripts/**/*.html",
    "packages/**/*.py",
    "packages/**/*.js",
    "packages/**/*.mjs",
    "packages/**/*.ts",
    "worker/**/*.js",
    ".agents/skills/**/*.py",
    ".github/workflows/*.yml",
]

EXCLUDE_GLOBS = [
    # design samples and experiments; no page links to them
    "docs/experiments/**",
    "docs/samples/**",
    # one-off tools kept for the record, and the migration that retired the types
    "scripts/archive/**",
    "scripts/migrate_taxonomy_v6.py",
    # this file spells out the patterns it looks for
    "scripts/check_taxonomy_authority.py",
    # generated, vendored or installed
    "**/__pycache__/**",
    "**/node_modules/**",
    "packages/*/dist/**",
    "docs/assets/**",
]

# `lines` is the code itself: whole lines, from the finding down, without their
# indentation. One line is enough if no other place in the file reads the same.
Allowed = namedtuple("Allowed", "path label lines reason")

OLDGRAPH = ("draws graph files from older CLI versions, whose nodes still carry the old types; "
            "the live types use the basic entry, and changing that changes what people see")
OLDTREE = "reached only for Yggdrasil I graph files, which carry the branch in the type"

ALLOWED = [
    Allowed("src/gaia_cli/taxonomy.py", "type-table",
            'RETIRED_TYPES = {"extra": "fusion", "ultimate": "fusion", "unique": "basic"}',
            "the one place that folds retired types from old user files onto the live ones"),
    Allowed("src/gaia_cli/taxonomy.py", "type-write",
            'RETIRED_TYPES = {"extra": "fusion", "ultimate": "fusion", "unique": "basic"}',
            "the one place that folds retired types from old user files onto the live ones"),
    Allowed("src/gaia_cli/taxonomy.py", "type-table", "kind = RETIRED_TYPES.get(kind, kind)",
            "typeFor() reads that fold; every caller gets a live type back"),
    Allowed("src/gaia_cli/taxonomy.py", "type-branch", 'if kind in ("ultimate", "extra"):',
            "normalize() folds Yggdrasil I data into the current shape"),
    Allowed("src/gaia_cli/taxonomy.py", "type-table", 'if kind in ("ultimate", "extra"):',
            "normalize() folds Yggdrasil I data into the current shape"),
    Allowed("src/gaia_cli/steward/sensors.py", "type-table",
            r"""r"(?<![\w'\"])type['\"]?\]?\s*[=!]={1,2}\s*['\"](?:unique|ultimate|extra)['\"]",""",
            "the Steward drift sensor's own search pattern for retired types"),
    Allowed("scripts/buildSkillsIndex.py", "type-table", 'FAMILIES = ["basic", "extra", "ultimate", "fusion"]',
            "docs/okf/index.json is public; the two empty families stay so old readers do not break"),
    Allowed("docs/js/world-tree-layout.js", "type-branch", "isUnique = type === 'unique';", OLDTREE),
    Allowed("docs/js/world-tree-layout.js", "type-branch", "isSuite = type === 'ultimate';", OLDTREE),
    Allowed("docs/js/skill-graph.js", "type-table",
            "const SPHERE_RADII = { basic: 250, extra: 145, ultimate: 44 };", OLDGRAPH),
    Allowed("docs/js/skill-graph.js", "type-table", "tier: {\nbasic: tier('basic'),", OLDGRAPH),
    Allowed("docs/js/skill-graph.js", "type-table", "extra: tier('extra'),", OLDGRAPH),
    Allowed("docs/js/skill-graph.js", "type-table", "ultimate: tier('ultimate'),", OLDGRAPH),
    Allowed("docs/js/skill-graph.js", "type-table",
            "return {\nbasic: { rgb: t.basic.rgb, hex: t.basic.hex },", OLDGRAPH),
    Allowed("docs/js/skill-graph.js", "type-table",
            "const TYPE_ALIASES = { atomic: 'basic', composite: 'extra', legendary: 'ultimate' };", OLDGRAPH),
    Allowed("docs/js/skill-graph.js", "type-table",
            "const groups = { basic: [], extra: [], ultimate: [] };", OLDGRAPH),
    Allowed("docs/js/skill-graph.js", "type-table",
            "const radii = {\nbasic: SPHERE_RADII.basic * scale,", OLDGRAPH),
    Allowed("docs/js/skill-graph.js", "type-table",
            "const _typeLabel = { basic: 'BASIC', extra: 'FUSION', ultimate: 'SUITE', unique: 'UNIQUE' }"
            "[skill.type] || skill.type.toUpperCase();", OLDGRAPH),
    Allowed("docs/share/share.js", "type-table", "var TIER_SYMBOL = {\nbasic:    '○',",
            "share links made by older CLI versions still carry the old types"),
    Allowed(".github/workflows/auto-triage.yml", "type-write",
            """if echo "$CONTENT" | grep -q '"type": "ultimate"'; then""",
            "decides who reviews a proposal, which only the founder may change; no valid proposal matches it"),
]


# ---------------------------------------------------------------------------
# Shared patterns
# ---------------------------------------------------------------------------

SHIM_CALL = re.compile(
    r"(?:trustMagnitude\.computeBranch\s*\("
    r"|(?<![\w.])rank_word\s*\("
    r"|(?<![\w.])format_rank_label\s*\()"
)
NODE_PATH = re.compile(r"\bnodes/(?:extra|ultimate|unique)\b")
ALTERNATION = re.compile(r"(?<![\w|-])[\w-]+(?:\|[\w-]+)+")

TYPE_ID = r"[\w$]*(?:[tT]ype|TYPE|[tT]ier|TIER)s?(?![\w$])"
RETIRED_LITERAL = r"(?i:(?P<q>['\"`])(?:extra|ultimate|unique)(?P=q))"
# `type`, `node.type`, `skillType(node)`, `node["type"]`, `node.get("type", ...)`
TYPE_READ = (
    rf"(?:(?<![\w$]){TYPE_ID}(?:\([^()\n]*\))?"
    rf"|\[\s*['\"]{TYPE_ID}['\"]\s*\]|\.get\(\s*['\"]{TYPE_ID}['\"][^()\n]*\))"
)
# `|| 'basic'`, `.toLowerCase()`, closing parentheses
READ_TAIL = r"(?:\s*(?:\|\||\?\?)\s*['\"][\w-]*['\"])?(?:\s*\))*(?:\.\w+\(\))*"
JS_COMPARE = [
    re.compile(rf"{TYPE_READ}{READ_TAIL}\s*[=!]==?\s*{RETIRED_LITERAL}"),
    re.compile(rf"{RETIRED_LITERAL}\s*[=!]==?\s*\(*\s*(?:[\w$]+\??\.)*{TYPE_ID}"),
]
JS_WRITE = [
    re.compile(rf"(?<![\w$-])(?P<k>['\"]?){TYPE_ID}(?P=k)(?:\s*\])?\s*(?::|=(?!=))\s*{RETIRED_LITERAL}"),
    re.compile(rf"{TYPE_READ}\s*(?:\|\||\?\?)\s*{RETIRED_LITERAL}"),
]
# The start of the same write, for a value that is a choice: `type: ok ? 'extra' : 'basic'`.
JS_STORED = re.compile(rf"(?<!case )(?<![\w$-])(?P<k>['\"]?){TYPE_ID}(?P=k)(?:\s*\])?\s*(?::|=(?![=>]))")
JS_CHOICE = re.compile(r"(?:[?:]|\|\||&&)\s*\Z")
# The parts of such a value, and where it ends: at a line break only if neither side carries on.
JS_VALUE_PART = re.compile(
    r"[,;(){}\[\]'\"`]|(?<![\s?:=&|+\-*<>!(])[^\S\n]*\n\s*(?![\s?:.&|+*<>=])"
)
JS_KEYED = re.compile(
    r"(?<![\w$])[\w$]*(?:[tT]ype|TYPE|[tT]ier|TIER)[\w$]*\s*(?:\?\.)?"
    rf"(?:\.(?:extra|ultimate)(?![\w$])|\[\s*{RETIRED_LITERAL}\s*\]|\(\s*(?P<q2>['\"`])(?:extra|ultimate|unique)(?P=q2))"
)
# `const kind = skill.type`, and `kind = skill.type` for a name declared earlier
JS_ALIAS = re.compile(
    rf"(?<![\w$.])([\w$]+)\s*=\s*(?:[\w$]+\??\.)+{TYPE_ID}"
    r"(?:\s*(?:\|\||\?\?)\s*['\"][\w-]*['\"])?\s*(?=[;,\n)}]|\Z)"
)
# `type: kind` renames a type inside `const { ... }`, `({ ... } = skill)` or `({ ... }) =>`
JS_RENAMED = re.compile(rf"(?<![\w$.])(?P<k>['\"]?){TYPE_ID}(?P=k)\s*:\s*(?P<name>[\w$]+)")
JS_UNPACKS_BEFORE = re.compile(r"\b(?:var|let|const)\s*\Z")
JS_UNPACKS_AFTER = re.compile(r"\s*(?:=(?![=>])|(?:,[^()]*)?\)\s*(?:=>|\{))")
JS_DECLARED = re.compile(r"\b(?:var|let|const)\s+([\w$]+)\s*=\s*\Z")
TS_UNION = re.compile(r"['\"][\w-]+['\"](?:\s*\|(?!\|)\s*['\"][\w-]+['\"])+")
QUOTED = re.compile(r"['\"]([\w-]+)['\"]")


# ---------------------------------------------------------------------------
# Python
# ---------------------------------------------------------------------------

class PythonScan(ast.NodeVisitor):
    """Collect (lineno, label) for one module."""

    def __init__(self, tree):
        self.found = []
        self.aliases = [set()]     # locals that hold a type, innermost scope last
        self.constants = [{}]      # names bound to string literals or collections
        self.functions = {}        # functions defined here, for positional arguments
        self.prose = set()         # bare string statements: docstrings and comments
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.functions[node.name] = node
            elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
                self.prose.add(id(node.value))
        self.readScope(tree)
        self.visit(tree)

    def flag(self, node, label):
        self.found.append((node.lineno, label))

    # -- what an expression is ------------------------------------------------

    def holdsType(self, node) -> bool:
        """True iff the expression reads a skill type."""
        if isinstance(node, ast.Name):
            return isTypeName(node.id) or any(node.id in scope for scope in self.aliases)
        if isinstance(node, ast.Attribute):
            return isTypeName(node.attr)
        if isinstance(node, ast.Subscript):
            return isTypeName(text(node.slice))
        if isinstance(node, ast.BoolOp):
            return any(self.holdsType(value) for value in node.values)
        if isinstance(node, ast.IfExp):
            return self.holdsType(node.body) or self.holdsType(node.orelse)
        if isinstance(node, ast.NamedExpr):
            return self.holdsType(node.value)
        if isinstance(node, ast.Call):
            called = baseName(node.func)
            if isTypeName(called) or called == "typeFor":   # ctx.skill_type(sid)
                return True
            if isinstance(node.func, ast.Attribute):
                if node.func.attr in ("get", "pop", "setdefault"):
                    return bool(node.args) and isTypeName(text(node.args[0]))
                return node.func.attr in ("lower", "strip", "casefold") and self.holdsType(node.func.value)
            if isinstance(node.func, ast.Name) and node.args:
                if node.func.id == "getattr":
                    return len(node.args) > 1 and isTypeName(text(node.args[1]))
                return node.func.id == "str" and self.holdsType(node.args[0])
        return False

    def words(self, node) -> set:
        """The strings an expression can stand for: literals, collections, named constants."""
        if isinstance(node, ast.Constant):
            return {node.value} if isinstance(node.value, str) else set()
        if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            return set().union(*(self.words(item) for item in node.elts))
        if isinstance(node, ast.Dict):
            return set().union(*(self.words(key) for key in node.keys))
        if isinstance(node, ast.BoolOp):
            return set().union(*(self.words(value) for value in node.values))
        if isinstance(node, ast.IfExp):
            return self.words(node.body) | self.words(node.orelse)
        if isinstance(node, ast.BinOp):
            return self.words(node.left) | self.words(node.right)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and len(node.args) == 1:
            return self.words(node.args[0]) if node.func.id in ("set", "frozenset", "tuple", "list") else set()
        if isinstance(node, ast.Name):
            for scope in reversed(self.constants):
                if node.id in scope:
                    return scope[node.id]
        return set()

    def retired(self, node) -> bool:
        return any(word.lower() in RETIRED for word in self.words(node))

    # -- scopes ---------------------------------------------------------------

    def readScope(self, scope):
        """Record locals bound to a type read or to literal words, before visiting."""
        bound, stack = [], [scope]
        while stack:
            node = stack.pop()
            if node is not scope and isinstance(
                    node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
                continue
            stack.extend(reversed(list(ast.iter_child_nodes(node))))   # reversed: read in source order
            if isinstance(node, ast.Assign):
                targets = node.targets
            elif isinstance(node, (ast.AnnAssign, ast.NamedExpr)) and node.value is not None:
                targets = [node.target]
            else:
                continue
            bound += [(target.id, value) for item in targets for target, value in bindings(item, node.value)
                      if isinstance(target, ast.Name)]
        # A name bound to another name holds what that one holds, so repeat until nothing is new.
        aliases, constants, grew = self.aliases[-1], self.constants[-1], True
        while grew:
            grew = False
            for name, value in bound:
                if name not in aliases and self.holdsType(value):
                    aliases.add(name)
                    grew = True
                if not self.words(value) <= constants.get(name, set()):
                    constants.setdefault(name, set()).update(self.words(value))
                    grew = True

    def visitScope(self, node):
        self.aliases.append(set())
        self.constants.append({})
        self.readScope(node)
        self.generic_visit(node)
        self.aliases.pop()
        self.constants.pop()

    def visit_FunctionDef(self, node):
        args = node.args
        named = args.posonlyargs + args.args
        pairs = list(zip(named[len(named) - len(args.defaults):], args.defaults))
        pairs += [(arg, default) for arg, default in zip(args.kwonlyargs, args.kw_defaults) if default is not None]
        for arg, default in pairs:
            if isTypeName(arg.arg) and self.retired(default):
                self.flag(default, "type-write")
        self.visitScope(node)

    visit_AsyncFunctionDef = visit_FunctionDef
    visit_ClassDef = visitScope

    # -- comparisons ----------------------------------------------------------

    def visit_Compare(self, node):
        operands = [node.left, *node.comparators]
        for left, right in zip(operands, operands[1:]):
            if (self.holdsType(left) and self.retired(right)) or (self.holdsType(right) and self.retired(left)):
                self.flag(node, "type-branch")
        self.generic_visit(node)

    def visit_Match(self, node):
        if self.holdsType(node.subject):
            for case in node.cases:
                for part in ast.walk(case.pattern):
                    if isinstance(part, ast.MatchValue) and self.retired(part.value):
                        self.flag(part, "type-branch")
        self.generic_visit(node)

    # -- writes ---------------------------------------------------------------

    def visit_Assign(self, node):
        pairs = (pair for target in node.targets for pair in bindings(target, node.value))
        if any(self.namesType(target) and self.retired(value) for target, value in pairs):
            self.flag(node, "type-write")
        self.generic_visit(node)

    def visit_AnnAssign(self, node):
        if node.value is not None and self.namesType(node.target) and self.retired(node.value):
            self.flag(node, "type-write")
        self.generic_visit(node)

    @staticmethod
    def namesType(target) -> bool:
        if isinstance(target, ast.Subscript):
            return isTypeName(text(target.slice))
        return isTypeName(getattr(target, "id", getattr(target, "attr", "")))

    def visit_Call(self, node):
        for keyword in node.keywords:
            if keyword.arg and isTypeName(keyword.arg) and self.retired(keyword.value):
                self.flag(keyword.value, "type-write")
        name = getattr(node.func, "attr", getattr(node.func, "id", ""))
        if name == "add_argument":   # add_argument("--type", default="extra")
            options = {keyword.arg: keyword.value for keyword in node.keywords}
            if any(isTypeName(text(option)) for option in [*node.args, options.get("dest")]):
                for value in (options.get("default"), options.get("const")):
                    if self.retired(value):
                        self.flag(value, "type-write")
        if name in ("get", "pop", "setdefault") and node.args and isinstance(node.func, ast.Attribute):
            key = text(node.args[0])
            if isTypeName(key) and len(node.args) > 1 and self.retired(node.args[1]):
                self.flag(node, "type-write")
            if key in RETIRED and isTypeTableName(baseName(node.func.value)):
                self.flag(node, "type-table")
            if self.holdsType(node.args[0]) and self.retired(node.func.value):
                self.flag(node, "type-table")
        elif isTypeTableName(name) and any(text(arg) in RETIRED for arg in node.args):
            self.flag(node, "type-table")
        # A positional argument, when the function is defined in this module.
        elif isinstance(node.func, ast.Name) and name in self.functions:
            params = self.functions[name].args
            for param, arg in zip(params.posonlyargs + params.args, node.args):
                if isTypeName(param.arg) and self.retired(arg):
                    self.flag(arg, "type-write")
        # os.path.join(..., "nodes", "extra") and Path("nodes", "extra")
        for before, after in zip(node.args, node.args[1:]):
            if isNodesFolder(before) and text(after).split("/")[0] in RETIRED:
                self.flag(after, "type-path")
        self.generic_visit(node)

    # -- tables, lookups and paths ---------------------------------------------

    def visit_Dict(self, node):
        for key, value in zip(node.keys, node.values):
            if isTypeName(text(key)) and self.retired(value):
                self.flag(value, "type-write")
        if isTypeMap(map(text, node.keys), map(text, node.values)):
            self.flag(node, "type-table")
        self.generic_visit(node)

    def visitCollection(self, node):
        if isTypeTable(map(text, node.elts)):
            self.flag(node, "type-table")
        self.generic_visit(node)

    visit_List = visit_Tuple = visit_Set = visitCollection

    def visit_Subscript(self, node):
        if text(node.slice) in RETIRED and isTypeTableName(baseName(node.value)):
            self.flag(node, "type-table")
        if self.holdsType(node.slice) and self.retired(node.value):   # {"unique": 1}[skill["type"]]
            self.flag(node, "type-table")
        self.generic_visit(node)

    def visit_BinOp(self, node):
        if isinstance(node.op, ast.Div) and text(node.right).split("/")[0] in RETIRED:
            last = node.left.right if isinstance(node.left, ast.BinOp) else node.left
            if isNodesFolder(last):
                self.flag(node, "type-path")
        self.generic_visit(node)

    def visit_Constant(self, node):
        if isinstance(node.value, str) and id(node) not in self.prose:
            for offset, label in scanString(node.value):
                self.found.append((node.lineno + node.value.count("\n", 0, offset), label))


def text(node) -> str:
    """The value of a string literal node, else an empty string."""
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else ""


def bindings(target, value):
    """Yield (target, value) for an assignment, pair by pair for `a, b = x, y`."""
    unpacks = isinstance(target, (ast.Tuple, ast.List)) and isinstance(value, (ast.Tuple, ast.List))
    if unpacks and len(target.elts) == len(value.elts):
        for pair in zip(target.elts, value.elts):
            yield from bindings(*pair)
    else:
        yield target, value


def baseName(node) -> str:
    """The last name in `x`, `a.x`, `a["x"]` or `a.get("x")`."""
    if isinstance(node, ast.Subscript):
        return text(node.slice)
    if isinstance(node, ast.Call):
        return text(node.args[0]) if node.args and baseName(node.func) == "get" else ""
    return getattr(node, "id", getattr(node, "attr", ""))


def isTypeTableName(name: str) -> bool:
    return "type" in name.lower() or "tier" in name.lower()


def isNodesFolder(node) -> bool:
    folder = text(node) or getattr(node, "id", getattr(node, "attr", ""))
    return folder.lower().rstrip("/").endswith("nodes") or "nodes_" in folder.lower()


def scanString(value: str):
    """Yield (offset, label) for code, patterns and paths carried in a string."""
    if not mentionsRetired(value):
        return
    for match in NODE_PATH.finditer(value):
        yield match.start(), "type-path"
    for match in ALTERNATION.finditer(value):
        if isTypeTable(match.group().split("|")):
            yield match.start(), "type-table"
    for pattern in JS_COMPARE:
        for match in pattern.finditer(value):
            yield match.start(), "type-branch"


def scanPython(source: str):
    if not mentionsRetired(source):
        return []
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError) as exc:
        return [(getattr(exc, "lineno", None) or 1, "unreadable")]
    return PythonScan(tree).found


# ---------------------------------------------------------------------------
# JavaScript and TypeScript
# ---------------------------------------------------------------------------

JS_TOKEN = re.compile(r"//|/\*|[/'\"`{}()]")
JS_STRING = {quote: re.compile(rf"{quote}(?:\\.|[^{quote}\\\n])*{quote}?", re.DOTALL) for quote in "'\""}
JS_REGEX = re.compile(r"/(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n\[])+/")
JS_TEMPLATE = re.compile(r"\\.|`|\$\{", re.DOTALL)
# What may stand before a `/` that opens a regular expression. After a value it divides.
REGEX_AFTER = re.compile(
    r"(?:^|[(,=:\[!&|?{};*%~^<>]|(?<!\+)\+|(?<!-)-"
    r"|(?<![\w$.])(?:return|typeof|case|in|of|delete|void|throw|else|do|await|yield|new|instanceof|default))\Z"
)
# `if (...) /x/` opens one too, although `f(...) / x` divides.
CONTROL_WORD = re.compile(r"(?<![\w$.])(?:if|while|with|for(?:\s+await)?)\s*\Z")


def lexJs(source: str):
    """Return (code, masked, strings, unclosed).

    `code` is the source with comments blanked. `masked` also blanks what is
    inside strings, templates and regular expressions, so its brackets are real.
    `strings` maps the offset of a quoted string to (end offset, value). Offsets
    are the same in all three. A string that is never closed ends at its line. A
    comment or template that is never closed hides the rest of the file, so
    `unclosed` lists where each one starts.
    """
    comments, literals, strings, unclosed = [], [], {}, []
    pos, depth, templates = 0, 0, []   # templates: brace depth outside each open `${`
    parens, afterControl = [], False   # for each open `(`, and the last closed one: does it follow `if`, `while`, ...
    while True:
        match = JS_TOKEN.search(source, pos)
        if not match:
            break
        token, start = match.group(), match.start()
        pos = match.end()
        if token == "//":
            end = source.find("\n", start)
            pos = len(source) if end < 0 else end
            comments.append((start, pos))
        elif token == "/*":
            end = source.find("*/", pos)
            if end < 0:
                unclosed.append(start)
            pos = len(source) if end < 0 else end + 2
            comments.append((start, pos))
        elif token == "/":
            literal = JS_REGEX.match(source, start)
            before = codeBefore(source, comments, start)
            opens = afterControl if source[before - 1:before] == ")" else (
                REGEX_AFTER.search(source, max(0, before - 20), before))
            if literal and opens:
                pos = literal.end()
                literals.append((start + 1, pos - 1))
        elif token in "'\"":
            pos = JS_STRING[token].match(source, start).end()
            literals.append((start + 1, pos - 1))
            strings[start] = (pos, source[start + 1:pos - 1])
        elif token == "(":
            parens.append(bool(CONTROL_WORD.search(source, max(0, start - 20), start)))
        elif token == ")":
            afterControl = parens.pop() if parens else False
        elif token == "{":
            depth += 1
        elif token == "}" and not (templates and templates[-1] == depth):
            depth -= 1
        else:   # a backtick, or the brace that closes `${`
            if token == "}":
                templates.pop()
            while True:
                part = JS_TEMPLATE.search(source, pos)
                if not part or part.group() in ("`", "${"):
                    break
                literals.append((pos, part.end()))
                pos = part.end()
            if not part:
                unclosed.append(start)
            end = part.start() if part else len(source)
            literals.append((pos, end))
            pos = part.end() if part else end
            if part and part.group() == "${":
                templates.append(depth)
    code = blank(source, comments)
    return code, blank(code, literals), strings, unclosed


def codeBefore(source: str, comments, start: int) -> int:
    """The offset where the code before `start` ends, past any space and comments."""
    count = len(comments)
    while True:
        while start and source[start - 1].isspace():
            start -= 1
        if not count or not comments[count - 1][0] < start <= comments[count - 1][1]:
            return start
        count -= 1
        start = comments[count][0]


def blank(source: str, spans) -> str:
    pieces, last = [], 0
    for start, end in sorted(spans):
        if end > max(start, last):
            start = max(start, last)
            pieces += [source[last:start], re.sub(r"[^\n]", " ", source[start:end])]
            last = end
    return "".join(pieces + [source[last:]])


def brackets(masked: str):
    """Return (pairs, unpaired).

    `pairs` maps the offset of every opening bracket to that of its closing one.
    `unpaired` lists brackets without a partner, which working code does not
    have: the lexer took some text for code, or some code for text.
    """
    pairs, stack, unpaired = {}, [], []
    for match in re.finditer(r"[{}\[\]()]", masked):
        if match.group() in "{[(":
            stack.append(match.start())
        elif stack and masked[stack[-1]] + match.group() in ("{}", "[]", "()"):
            pairs[stack.pop()] = match.start()
        else:
            unpaired.append(match.start())
    return pairs, unpaired + stack


FRAME_TOKEN = re.compile(r"[\w$]+|[^\s]")


def frameWords(masked: str, strings, pairs, start: int):
    """Return (keys, values) of the object or array literal that opens at `start`.

    Only the literal's own level counts. An array has no keys; a value counts
    when it is exactly one string.
    """
    keys, values, item, key = [], [], [], None
    pos, end, isObject = start + 1, pairs[start], masked[start] == "{"
    while pos <= end:
        match = FRAME_TOKEN.search(masked, pos)
        token, at = match.group(), match.start()
        pos = match.end()
        if at >= end or token == ",":
            if len(item) == 1 and item[0][0] == "string":
                values.append(item[0][1])
            item, key = [], None
        elif at in strings:
            item.append(("string", strings[at][1]))
            pos = strings[at][0]
        elif at in pairs:
            item.append(("group", token))
            pos = pairs[at] + 1
        elif token == ":" and isObject and key is None and len(item) == 1 and item[0][0] != "group":
            key = item[0][1]
            keys.append(key)
            item = []
        else:
            item.append(("code", token))
    return keys, values


def canBeRetired(masked: str, strings, pairs, start: int) -> bool:
    """True iff the value that starts at `start` is a choice that can end in a retired word.

    A word inside a call, an object or a list is not the value, and neither is one
    that the condition compares with.
    """
    seen, groups, pos = "", 0, start   # seen: the value so far, with `_` for a string or a bracketed part
    while part := JS_VALUE_PART.search(masked, pos):
        token, at = part.group(), part.start()
        seen += masked[pos:at]
        pos = part.end()
        if at in strings:
            pos, word = strings[at]
            if word.lower() in RETIRED and JS_CHOICE.search(seen):
                return True
            seen += "_"
        elif token == "(" and not re.search(r"[\w$)\]]\s*\Z", seen):   # `(a ? b : c)`, not a call
            groups += 1
        elif at in pairs:
            pos = pairs[at] + 1
            seen += "_"
        elif token == "`":
            seen += "_"
        elif groups and (token == ")" or token.isspace()):
            groups -= token == ")"
        else:
            break
    return False


def typeAliases(code: str, masked: str, pairs) -> set:
    """The names this source binds to a type read."""
    names = {match.group(1) for match in JS_ALIAS.finditer(code)}
    for start, end in pairs.items():
        if masked[start] == "{" and (
            JS_UNPACKS_BEFORE.search(masked, max(0, start - 20), start) or JS_UNPACKS_AFTER.match(masked, end + 1)
        ):
            names |= {match.group("name") for match in JS_RENAMED.finditer(code, start, end)}
    return names


def scanJs(source: str):
    """Return (offset, label) for every retired type use in JavaScript source."""
    if not mentionsRetired(source):
        return []
    lowered = source.lower()
    code, masked, strings, unclosed = lexJs(source)
    pairs, unpaired = brackets(masked)
    found = [(offset, "unreadable") for offset in (unclosed + unpaired)[:1]]

    compares = list(JS_COMPARE)
    for name in typeAliases(code, masked, pairs):
        if not isTypeName(name):
            compares.append(re.compile(rf"(?<![\w$.]){re.escape(name)}\s*[=!]==?\s*{RETIRED_LITERAL}"))
    for patterns, label in ((compares, "type-branch"), (JS_WRITE, "type-write"),
                            ([JS_KEYED], "type-table"), ([NODE_PATH], "type-path")):
        for pattern in patterns:
            found += [(match.start(), label) for match in pattern.finditer(code)]
    found += [(match.start(), "type-write") for match in JS_STORED.finditer(code)
              if masked[match.end() - 1] in ":=" and canBeRetired(masked, strings, pairs, match.end())]
    for pattern, split in ((ALTERNATION, lambda run: run.split("|")), (TS_UNION, QUOTED.findall)):
        found += [(match.start(), "type-table") for match in pattern.finditer(code) if isTypeTable(split(match.group()))]

    for match in re.finditer(r"\bswitch\s*\(", masked):
        close = pairs.get(match.end() - 1)
        body = close and masked.find("{", close)
        if close and body in pairs and re.search(TYPE_READ, code[match.end():close]):
            for case in re.finditer(rf"\bcase\s+{RETIRED_LITERAL}\s*:", code[body:pairs[body]]):
                found.append((body + case.start(), "type-branch"))

    for start in pairs:
        if masked[start] == "(" or not any(word in lowered[start:pairs[start]] for word in RETIRED):
            continue
        keys, values = frameWords(masked, strings, pairs, start)
        after = code[pairs[start] + 1:pairs[start] + 120]
        lookup = rf"\s*(?:\?\.)?\[[^\]\n]*?{TYPE_READ}"
        declared = JS_DECLARED.search(code, max(0, start - 120), start)
        if isTypeMap(keys, values):
            found.append((start, "type-table"))
        if RETIRED & set(values) and re.match(rf"\s*\)?\s*\.(?:includes|indexOf|has)\([^)\n]*?{TYPE_READ}", after):
            found.append((start, "type-branch"))
        elif RETIRED & set(keys) and (
            re.match(rf"\s*\)?{lookup}", after)
            or declared and re.search(rf"(?<![\w$.]){re.escape(declared[1])}{lookup}", code)
        ):
            found.append((start, "type-table"))
    return found


def scanWorkflow(source: str):
    """Return (offset, label) for retired types in a workflow file's shell and script lines."""
    text = re.sub(r"(?m)^[ \t]*(?:#|//).*$", lambda match: " " * len(match.group()), source)
    found = list(scanString(text))
    found += [(match.start(), "type-write") for pattern in JS_WRITE for match in pattern.finditer(text)]
    return found


# Inline <script> extraction for .html files. Closing-tag pattern per CodeQL
# py/bad-tag-filter guidance: `</script` + any whitespace/attribute run before
# `>` (HTML closes on `</script\t\n foo>`), so a crafted end tag can't hide text.
SCRIPT_BLOCK = re.compile(r"<script\b[^>]*>(.*?)</script\s*[^>]*>", re.IGNORECASE | re.DOTALL)


# ---------------------------------------------------------------------------
# Repository scan
# ---------------------------------------------------------------------------

def isExcluded(relPath: str) -> bool:
    norm = relPath.replace("\\", "/")
    return any(fnmatch.fnmatch(norm, pattern) for pattern in EXCLUDE_GLOBS)


def collectFiles(repoRoot: Path):
    seen = set()
    for globPattern in SCAN_GLOBS:
        for p in repoRoot.glob(globPattern):
            rel = p.relative_to(repoRoot).as_posix()
            if rel not in seen and not isExcluded(rel) and p.is_file():
                seen.add(rel)
                yield p, rel


def scanText(source: str, relPath: str):
    """Return sorted, de-duplicated (lineno, snippet, label) for one file."""
    lines = source.split("\n")
    if relPath.endswith(".py"):
        found = scanPython(source)
        found += [(lineno, "deleted-shim") for lineno, line in enumerate(lines, start=1)
                  if not line.lstrip().startswith("#") and SHIM_CALL.search(line)]
    else:
        blocks = [(0, source)]
        if relPath.endswith((".html", ".htm")):
            blocks = [(match.start(1), match.group(1)) for match in SCRIPT_BLOCK.finditer(source)]
        newlines = [match.start() for match in re.finditer("\n", source)]
        found = []
        for base, block in blocks:
            hits = scanWorkflow(block) if relPath.endswith(".yml") else scanJs(block)
            if SHIM_CALL.search(block):
                hits += [(match.start(), "deleted-shim") for match in SHIM_CALL.finditer(lexJs(block)[0])]
            found += [(bisect.bisect_left(newlines, base + offset) + 1, label) for offset, label in hits]
    return [(lineno, lines[lineno - 1].strip()[:160] if lineno <= len(lines) else "", label)
            for lineno, label in sorted(set(found))]


class Finding(namedtuple("Finding", "path lineno snippet label lines")):
    """One hit. `lines` is the code from the hit down, as an ALLOWED entry quotes it."""


def scan(repoRoot: Path):
    """Return every Finding, allowed ones included."""
    findings = []
    for filePath, rel in collectFiles(repoRoot):
        try:
            source = filePath.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            findings.append(Finding(rel, 1, str(exc), "unreadable", ""))
            continue
        findings += findingsIn(source, rel)
    return findings


def findingsIn(source: str, rel: str):
    lines = [line.strip() for line in source.split("\n")]
    return [Finding(rel, lineno, snippet, label, "\n".join(lines[lineno - 1:lineno + 2]) + "\n")
            for lineno, snippet, label in scanText(source, rel)]


def applyAllowed(findings, allowed):
    """Return (findings to report, what is wrong with the ALLOWED list).

    An entry excuses exactly one finding. When its lines turn up twice it excuses
    neither: a copy of an old table is new code.
    """
    excused, problems = set(), []
    for entry in allowed:
        hits = [finding for finding in findings if (finding.path, finding.label) == (entry.path, entry.label)
                and finding.lines.startswith(entry.lines + "\n")]
        if len(hits) == 1:
            excused.add(hits[0])
            continue
        problem = f"matches {len(hits)} places, it may excuse one" if hits else "matches nothing, remove it"
        problems.append(f"ALLOWED entry {problem}: {entry.path} [{entry.label}] {entry.lines.splitlines()[0]}")
    return [finding for finding in findings if finding not in excused], problems


def main(repoRoot: Path | None = None) -> int:
    repoRoot = repoRoot or Path(__file__).resolve().parent.parent

    print("=== Yggdrasil II Taxonomy Guard ===")
    print("Live types: basic, fusion. Retired as types: extra, ultimate, unique.")
    print("Authority : src/gaia_cli/taxonomy.py")
    print()

    reported, problems = applyAllowed(scan(repoRoot), ALLOWED)
    for finding in reported:
        print(f"  [FAIL] {finding.path}:{finding.lineno} [{finding.label}] {finding.snippet}")
        print(f"         -> {RATIONALE[finding.label]}")
    for problem in problems:
        print(f"  [FAIL] {problem}")

    if reported or problems:
        print()
        print(f"RESULT: FAIL — {len(reported)} retired-type use(s), {len(problems)} problem(s) in ALLOWED.")
        return 1
    print(f"RESULT: PASS — no retired-type use ({len(ALLOWED)} allowed).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
