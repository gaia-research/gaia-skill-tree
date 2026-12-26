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
                `{"type": "extra"}`, `f(skill_type="extra")`, a default value
  type-table    a map, list, union or pattern of type words that includes a
                retired one, and a lookup of a retired key in a type/tier table
  type-path     `registry/nodes/extra` and the like
  deleted-shim  a call to a resolver removed in Yggdrasil II PR3b
  unreadable    a file with these words in it that it cannot read or parse

WHAT IT LEAVES ALONE
  The same words on their live axes: the `unique` branch next to `standard` and
  `suite`, the rank words Extra / Ultimate / Unique, `args.extra`, CSS tokens,
  comments and docstrings. A list of words is a type table only if it holds two
  or more type words, one of them retired, and no branch or rank word.

HOW
  Python is parsed with `ast`. JavaScript, TypeScript and inline <script> blocks
  go through a small lexer that separates comments and strings from code first.

EXCEPTIONS
  EXCLUDE_GLOBS skips whole files that are not live code. ALLOWED names single
  lines, each with its reason. An ALLOWED entry that matches nothing fails the
  run, so the list cannot outlive the code it describes.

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
TYPE_WORDS = RETIRED | {"basic", "fusion"}
# A collection that also names one of these is about branches or ranks.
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
    return not found & OTHER_AXES and len(found & TYPE_WORDS) >= 2 and bool(found & RETIRED)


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
    "scripts/**/*.ts",
    "packages/**/*.py",
    "packages/**/*.js",
    "packages/**/*.mjs",
    "packages/**/*.ts",
    "worker/**/*.js",
    ".agents/skills/**/*.py",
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

Allowed = namedtuple("Allowed", "path snippet reason")

OLDGRAPH = ("draws graph files from older CLI versions, whose nodes still carry the old types; "
            "the live types use the basic entry, and changing that changes what people see")

ALLOWED = [
    Allowed("src/gaia_cli/taxonomy.py", "RETIRED_TYPES = {",
            "the one place that folds retired types from old user files onto the live ones"),
    Allowed("src/gaia_cli/taxonomy.py", 'if kind in ("ultimate", "extra"):',
            "normalize() folds Yggdrasil I data into the current shape"),
    Allowed("src/gaia_cli/steward/sensors.py", "(?:unique|ultimate|extra)",
            "the Steward drift sensor's own search pattern for retired types"),
    Allowed("scripts/buildSkillsIndex.py", 'FAMILIES = ["basic", "extra", "ultimate", "fusion"]',
            "docs/okf/index.json is public; the two empty families stay so old readers do not break"),
    Allowed("docs/js/world-tree-layout.js", "isUnique = type === 'unique';",
            "reached only for Yggdrasil I graph files, which carry the branch in the type"),
    Allowed("docs/js/world-tree-layout.js", "isSuite = type === 'ultimate';",
            "reached only for Yggdrasil I graph files, which carry the branch in the type"),
    Allowed("docs/js/skill-graph.js", "const SPHERE_RADII = {", OLDGRAPH),
    Allowed("docs/js/skill-graph.js", "tier: {", OLDGRAPH),
    Allowed("docs/js/skill-graph.js", "extra: tier('extra'),", OLDGRAPH),
    Allowed("docs/js/skill-graph.js", "ultimate: tier('ultimate'),", OLDGRAPH),
    Allowed("docs/js/skill-graph.js", "return {", OLDGRAPH),
    Allowed("docs/js/skill-graph.js", "const TYPE_ALIASES = {", OLDGRAPH),
    Allowed("docs/js/skill-graph.js", "const groups = {", OLDGRAPH),
    Allowed("docs/js/skill-graph.js", "const radii = {", OLDGRAPH),
    Allowed("docs/js/skill-graph.js", "const _typeLabel = {", OLDGRAPH),
    Allowed("docs/share/share.js", "var TIER_SYMBOL = {",
            "share links made by older CLI versions still carry the old types"),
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
# `type`, `node.type`, `node["type"]`, `node.get("type", ...)`
TYPE_READ = rf"(?:(?<![\w$]){TYPE_ID}|\[\s*['\"]{TYPE_ID}['\"]\s*\]|\.get\(\s*['\"]{TYPE_ID}['\"][^()\n]*\))"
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
JS_KEYED = re.compile(
    r"(?<![\w$])[\w$]*(?:[tT]ype|TYPE|[tT]ier|TIER)[\w$]*\s*(?:\?\.)?"
    rf"(?:\.(?:extra|ultimate)(?![\w$])|\[\s*{RETIRED_LITERAL}\s*\]|\(\s*(?P<q2>['\"`])(?:extra|ultimate|unique)(?P=q2))"
)
JS_ALIAS = re.compile(
    rf"\b(?:var|let|const)\s+([\w$]+)\s*=\s*(?:[\w$]+\??\.)+{TYPE_ID}"
    r"(?:\s*(?:\|\||\?\?)\s*['\"][\w-]*['\"])?\s*(?=[;,\n])"
)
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
        stack = list(ast.iter_child_nodes(scope))
        while stack:
            node = stack.pop()
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
                continue
            stack.extend(ast.iter_child_nodes(node))
            if isinstance(node, ast.Assign):
                targets = node.targets
            elif isinstance(node, (ast.AnnAssign, ast.NamedExpr)) and node.value is not None:
                targets = [node.target]
            else:
                continue
            for target in targets:
                if isinstance(target, ast.Name):
                    if self.holdsType(node.value):
                        self.aliases[-1].add(target.id)
                    literal = self.words(node.value)
                    if literal:
                        self.constants[-1].setdefault(target.id, set()).update(literal)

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
        if any(self.namesType(target) for target in node.targets) and self.retired(node.value):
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
        if name in ("get", "pop", "setdefault") and node.args and isinstance(node.func, ast.Attribute):
            key = text(node.args[0])
            if isTypeName(key) and len(node.args) > 1 and self.retired(node.args[1]):
                self.flag(node, "type-write")
            if key in RETIRED and isTypeTableName(baseName(node.func.value)):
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

JS_TOKEN = re.compile(r"//|/\*|[/'\"`{}]")
JS_STRING = {quote: re.compile(rf"{quote}(?:\\.|[^{quote}\\\n])*{quote}?", re.DOTALL) for quote in "'\""}
JS_REGEX = re.compile(r"/(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n\[])+/")
JS_TEMPLATE = re.compile(r"\\.|`|\$\{", re.DOTALL)
REGEX_AFTER = re.compile(r"(?:^|[(,=:\[!&|?{};+\-*%~^<>]|\b(?:return|typeof|case|in|of|delete|void|throw))\s*\Z")


def lexJs(source: str):
    """Return (code, masked, strings).

    `code` is the source with comments blanked. `masked` also blanks what is
    inside strings, templates and regular expressions, so its brackets are real.
    `strings` maps the offset of a quoted string to (end offset, value). Offsets
    are the same in all three. A string that is never closed ends at its line,
    so a mistake here cannot hide the rest of a file.
    """
    comments, literals, strings = [], [], {}
    pos, depth, templates = 0, 0, []   # templates: brace depth outside each open `${`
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
            pos = len(source) if end < 0 else end + 2
            comments.append((start, pos))
        elif token == "/":
            literal = JS_REGEX.match(source, start)
            if literal and REGEX_AFTER.search(source, max(0, start - 40), start):
                pos = literal.end()
                literals.append((start + 1, pos - 1))
        elif token in "'\"":
            pos = JS_STRING[token].match(source, start).end()
            literals.append((start + 1, pos - 1))
            strings[start] = (pos, source[start + 1:pos - 1])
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
            end = part.start() if part else len(source)
            literals.append((pos, end))
            pos = part.end() if part else end
            if part and part.group() == "${":
                templates.append(depth)
    code = blank(source, comments)
    return code, blank(code, literals), strings


def blank(source: str, spans) -> str:
    pieces, last = [], 0
    for start, end in sorted(spans):
        if end > max(start, last):
            start = max(start, last)
            pieces += [source[last:start], re.sub(r"[^\n]", " ", source[start:end])]
            last = end
    return "".join(pieces + [source[last:]])


def brackets(masked: str):
    """Map the offset of every opening bracket to the offset of its closing one."""
    pairs, stack = {}, []
    for match in re.finditer(r"[{}\[\]()]", masked):
        if match.group() in "{[(":
            stack.append(match.start())
        elif stack:
            pairs[stack.pop()] = match.start()
    return pairs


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


def scanJs(source: str):
    """Return (offset, label) for every retired type use in JavaScript source."""
    if not mentionsRetired(source):
        return []
    lowered = source.lower()
    code, masked, strings = lexJs(source)
    pairs = brackets(masked)
    found = []

    compares = list(JS_COMPARE)
    for name in {match.group(1) for match in JS_ALIAS.finditer(code)}:
        if not isTypeName(name):
            compares.append(re.compile(rf"(?<![\w$.]){re.escape(name)}\s*[=!]==?\s*{RETIRED_LITERAL}"))
    for patterns, label in ((compares, "type-branch"), (JS_WRITE, "type-write"),
                            ([JS_KEYED], "type-table"), ([NODE_PATH], "type-path")):
        for pattern in patterns:
            found += [(match.start(), label) for match in pattern.finditer(code)]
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
        if isTypeMap(keys, values):
            found.append((start, "type-table"))
        if RETIRED & set(values) and re.match(rf"\s*\)?\s*\.(?:includes|indexOf|has)\([^)\n]*?{TYPE_READ}", after):
            found.append((start, "type-branch"))
        elif RETIRED & set(keys) and re.match(rf"\s*\)?\s*\[[^\]\n]*?{TYPE_READ}", after):
            found.append((start, "type-table"))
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
    lines = source.splitlines()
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
            hits = scanJs(block)
            if SHIM_CALL.search(block):
                hits += [(match.start(), "deleted-shim") for match in SHIM_CALL.finditer(lexJs(block)[0])]
            found += [(bisect.bisect_left(newlines, base + offset) + 1, label) for offset, label in hits]
    return [(lineno, lines[lineno - 1].strip()[:160] if lineno <= len(lines) else "", label)
            for lineno, label in sorted(set(found))]


def scan(repoRoot: Path):
    """Return every hit as (rel, lineno, snippet, label), allowed ones included."""
    findings = []
    for filePath, rel in collectFiles(repoRoot):
        try:
            source = filePath.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            findings.append((rel, 1, str(exc), "unreadable"))
            continue
        findings += [(rel, *hit) for hit in scanText(source, rel)]
    return findings


def applyAllowed(findings, allowed):
    """Split findings into those to report and the ALLOWED entries that matched none."""
    used, reported = set(), []
    for finding in findings:
        rel, _lineno, snippet, _label = finding
        entry = next((item for item in allowed if item.path == rel and item.snippet in snippet), None)
        if entry:
            used.add(entry)
        else:
            reported.append(finding)
    return reported, [entry for entry in allowed if entry not in used]


def main(repoRoot: Path | None = None) -> int:
    repoRoot = repoRoot or Path(__file__).resolve().parent.parent

    print("=== Yggdrasil II Taxonomy Guard ===")
    print("Live types: basic, fusion. Retired as types: extra, ultimate, unique.")
    print("Authority : src/gaia_cli/taxonomy.py")
    print()

    reported, stale = applyAllowed(scan(repoRoot), ALLOWED)
    for rel, lineno, snippet, label in reported:
        print(f"  [FAIL] {rel}:{lineno} [{label}] {snippet}")
        print(f"         -> {RATIONALE[label]}")
    for entry in stale:
        print(f"  [FAIL] ALLOWED entry matches nothing, remove it: {entry.path}: {entry.snippet}")

    if reported or stale:
        print()
        print(f"RESULT: FAIL — {len(reported)} retired-type use(s), {len(stale)} stale exception(s).")
        return 1
    print(f"RESULT: PASS — no retired-type use ({len(ALLOWED)} allowed line(s)).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
