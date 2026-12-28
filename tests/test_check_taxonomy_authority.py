"""scripts/check_taxonomy_authority.py finds retired skill types and nothing else (#1230).

`extra`, `ultimate` and `unique` are retired as TYPE values. The branch `unique`
and the rank words Extra, Ultimate and Unique are live, so the guard has to tell
the axes apart.
"""

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(f"{name}_1230", ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # @dataclass in pr_guards.py looks itself up here
    spec.loader.exec_module(module)
    return module


guard = load("check_taxonomy_authority")


def labels(source, path):
    return {label for _lineno, _snippet, label in guard.scanText(source, path)}


# ---------------------------------------------------------------------------
# Python
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("source, label", [
    # dictionary lookups
    ('if skill.get("type") in ["extra", "ultimate"]:\n    pass', "type-branch"),
    ('if skill.get("type", "basic") == "extra":\n    pass', "type-branch"),
    ('if skill["type"] == "unique":\n    pass', "type-branch"),
    ('if (skill.get("type") or "basic").lower() != "unique":\n    pass', "type-branch"),
    ('if str(getattr(skill, "skillType", None)) == "ultimate":\n    pass', "type-branch"),
    ('ok = "unique" == skill["type"]', "type-branch"),
    ('ok = skill.type == "extra"', "type-branch"),
    # membership in tuples, sets and named constants
    ('ok = skill["type"] in ("extra", "ultimate")', "type-branch"),
    ('ok = skill["type"] not in {"unique"}', "type-branch"),
    ('ok = skill["type"] in frozenset(["unique"])', "type-branch"),
    ('OLD = ("unique",)\ndef check(skill):\n    return skill["type"] in OLD', "type-branch"),
    # through a local, a walrus, a match
    ('def check(skill):\n    kind = skill.get("type")\n    return kind == "unique"', "type-branch"),
    ('if (kind := skill["type"]) == "unique":\n    pass', "type-branch"),
    ('match skill["type"]:\n    case "basic":\n        pass\n    case "extra" | "ultimate":\n        pass', "type-branch"),
    # through a tuple, a method, a function, the canonical derivation
    ('sid, kind = skill["id"], skill["type"]\nok = kind == "extra"', "type-branch"),
    ('ok = context.skill_type(sid) == "unique"', "type-branch"),
    ('ok = skillType(skill) in ("ultimate",)', "type-branch"),
    ('ok = typeFor(skill) == "extra"', "type-branch"),
    # through an alias of an alias, a constant assigned from another one, and round a loop
    ('def check(skill):\n    kind = skill["type"]\n    other = kind\n    return other == "unique"', "type-branch"),
    ('OLD = ("extra",)\nALSO = OLD\nok = skill["type"] in ALSO', "type-branch"),
    ('OLD = ("extra",)\nALSO = OLD + MORE\ndef check(skill):\n    return skill["type"] in ALSO', "type-branch"),
    ('for skill in skills:\n    ok = last == "extra"\n    last = kind\n    kind = skill["type"]', "type-branch"),
    # writes
    ('OLD = "extra"\nALSO = OLD\nstype = ALSO', "type-write"),
    ('parser.add_argument("--type", default="extra")', "type-write"),
    ('parser.add_argument("--skill-type", nargs="?", const="unique")', "type-write"),
    ('parser.add_argument("-t", dest="skillType", default="ultimate")', "type-write"),
    ('OLD = "extra"\nparser.add_argument("--type", default=OLD)', "type-write"),
    ('stype = "extra"', "type-write"),
    ('sid, stype = "x", "extra"', "type-write"),
    ('skill["type"] = "ultimate"', "type-write"),
    ('skill.type = "unique"', "type-write"),
    ('node = {"id": "x", "type": "extra"}', "type-write"),
    ('stype = "extra" if prerequisites else "basic"', "type-write"),
    ('add(skill_type="unique")', "type-write"),
    ('def add(name, skillType="extra"):\n    pass', "type-write"),
    ('def add(name, *, skillType="extra"):\n    pass', "type-write"),
    ('stype = data.get("type", "extra")', "type-write"),
    ('data.setdefault("type", "ultimate")', "type-write"),
    ('def show(sid, skill_type):\n    pass\nshow("x", "unique")', "type-write"),
    # tables, and lookups in them
    ('GLYPH = {"basic": "o", "extra": "d", "ultimate": "s"}', "type-table"),
    ('ORDER = ["ultimate", "extra", "basic"]', "type-table"),
    ('RENAMED = {"old": "extra", "older": "ultimate"}', "type-table"),
    ('SkillType = Literal["basic", "extra", "unique", "ultimate"]', "type-table"),
    ('for kind in ("fusion", "unique"):\n    pass', "type-table"),
    ('PATTERN = re.compile(r"^(basic|extra|ultimate)$")', "type-table"),
    ('color = TIER_COLORS.get("extra")', "type-table"),
    ('color = TIER_COLORS["unique"]', "type-table"),
    ('color = meta["typeColors"]["ultimate"]', "type-table"),
    ('color = load_tier_color("unique")', "type-table"),
    # a table with one key, looked up by a type
    ('mark = {"extra": "d"}.get(skill["type"], "o")', "type-table"),
    ('mark = {"unique": "U"}[skill["type"]]', "type-table"),
    ('MARK = {"unique": "U"}\ndef mark(skill):\n    return MARK.get(skill.get("type"))', "type-table"),
    # a type table stays one when it also counts branches or ranks
    ('COUNTS = {"basic": 0, "extra": 0, "ultimate": 0, "named": 0}', "type-table"),
    ('ORDER = ["fusion", "unique", "suite"]', "type-table"),
    # folders
    ('path = root / "registry" / "nodes" / "extra" / name', "type-path"),
    ('path = NODES_DIR / "ultimate"', "type-path"),
    ('path = os.path.join("registry", "nodes", "extra", name)', "type-path"),
    ('path = f"registry/nodes/unique/{name}.json"', "type-path"),
    # script text inside a page template
    ('PAGE = """<script>if (skill.type === \'unique\') draw();</script>"""', "type-branch"),
    # resolvers deleted in PR3b
    ("branch = trustMagnitude.computeBranch(skill)", "deleted-shim"),
    ("word = rank_word(3)", "deleted-shim"),
])
def test_python_retired_type_is_found(source, label):
    assert label in labels(source, "src/gaia_cli/sample.py")


@pytest.mark.parametrize("source", [
    # the branch axis
    'if skill["branch"] == "unique":\n    pass',
    'if entry.get("branch") in ("suite", "unique"):\n    pass',
    'ORDER = {"unique": 0, "suite": 1, "standard": 2}',
    'branch = "suite" if skill.get("suiteComponents") else "unique"',
    'counts["unique"] += 1',
    'color = BRANCH_ACCENT["unique"]',
    'color = {"unique": violet}[skill["branch"]]',
    'sid, branch = skill["id"], skill["branch"]\nok = branch == "unique"',
    'row = {"type": "fusion", "branch": "unique"}',
    'def check(entry):\n    kind = entry["branch"]\n    other = kind\n    return other == "unique"',
    'OLD = "unique"\nALSO = OLD\nbranch = ALSO',
    'parser.add_argument("--branch", default="unique")',
    'parser.add_argument("--type", default="fusion", help="extra and unique are retired")',
    'parser.add_argument("--extra", default=None)',
    # rank words
    'WORDS = {4: "Extra", 5: "Ultimate", 6: "Apex"}',
    'LADDER = ["awakened", "named", "evolved", "extra", "ultimate", "apex"]',
    'UNIQUE_WORDS = ["Unique", "Unique Ultimate", "Unique Impossible"]',
    'if rankWord(level, branch) == "Ultimate":\n    pass',
    # live types
    'if skill["type"] in ("basic", "fusion"):\n    pass',
    'GLYPH = {"basic": "o", "fusion": "d"}',
    # the plain English words
    'if getattr(args, "extra", None):\n    pass',
    'report = {"missing": missing, "extra": extra}',
    'scope = {"scope": "unique"}',
    'unique = sorted(set(names))',
    'path = root / "extra" / name',
    'evidence = {"type": "fusion-recipe"}',
    # prose
    '"""The old types were "basic|extra|ultimate"; type == "unique" is gone."""',
    'def check():\n    """skill["type"] == "extra" is retired."""',
    '# if skill["type"] == "extra": trustMagnitude.computeBranch(skill)',
])
def test_python_live_vocabulary_is_left_alone(source):
    assert labels(source, "src/gaia_cli/sample.py") == set()


def test_a_type_local_does_not_leak_into_another_function():
    source = (
        "def one(skill):\n"
        "    kind = skill['type']\n"
        "    return kind\n"
        "def two(entry):\n"
        "    kind = entry['branch']\n"
        "    return kind == 'unique'\n"
    )
    assert labels(source, "src/sample.py") == set()


def test_python_reports_the_line_inside_a_long_string():
    source = 'PAGE = """\n<script>\nif (skill.type === "extra") {}\n</script>\n"""\n'
    [(lineno, snippet, label)] = guard.scanText(source, "src/sample.py")
    assert (lineno, label) == (3, "type-branch")
    assert snippet.startswith("if (skill.type")


def test_python_that_does_not_parse_is_reported():
    assert labels("def broken(:\n    kind = 'extra'\n", "src/sample.py") == {"unreadable"}


# ---------------------------------------------------------------------------
# JavaScript, TypeScript and inline scripts
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("source, label", [
    ("if (skill.type === 'extra') {}", "type-branch"),
    ("if (skill.type == \"ultimate\") {}", "type-branch"),
    ("if (skill.type !== 'unique') {}", "type-branch"),
    ("if (skill['type'] === 'unique') {}", "type-branch"),
    ("if ('unique' === skill.type) {}", "type-branch"),
    ("if ((skill.type || 'basic').toLowerCase() === 'extra') {}", "type-branch"),
    ("if (['extra', 'ultimate'].includes(skill.type)) {}", "type-branch"),
    ("if (['unique'].indexOf(skill.type) !== -1) {}", "type-branch"),
    ("if (new Set(['unique']).has(skill.type)) {}", "type-branch"),
    ("const kind = skill.type;\nif (kind === 'unique') {}", "type-branch"),
    ("let kind;\nif (skill) { kind = skill.type }\nif (kind === 'unique') {}", "type-branch"),
    ("let kind;\nkind = skill.type;\nif (kind === 'unique') {}", "type-branch"),
    ("const { type: kind } = skill;\nif (kind === 'ultimate') {}", "type-branch"),
    ("const {\n  id = '',\n  'type': kind = 'basic',\n} = skill;\nif (kind !== 'extra') {}", "type-branch"),
    ("const { meta: { type: kind } } = skill;\nif (kind === 'extra') {}", "type-branch"),
    ("let kind;\n({ type: kind } = skill);\nif (kind === 'extra') {}", "type-branch"),
    ("for (const { type: kind } of skills) {\n  if (kind === 'extra') {}\n}", "type-branch"),
    ("skills.filter(({ type: kind }, index) => kind === 'unique');", "type-branch"),
    ("function isOld({ type: kind }) { return kind === 'unique'; }", "type-branch"),
    ("switch (skill.type) {\n  case 'basic': break;\n  case 'ultimate': break;\n}", "type-branch"),
    ("const html = `<b>${skill.type === 'unique' ? 'U' : 'S'}</b>`;", "type-branch"),
    ("const node = { id: 'x', type: 'extra' };", "type-write"),
    ("const node = { \"type\": \"extra\" };", "type-write"),
    ("skill.type = 'extra';", "type-write"),
    ("let stype = \"extra\";", "type-write"),
    ("const kind = skill.type || 'ultimate';", "type-write"),
    # a choice, one side of which is a retired word
    ("const node = { type: ok ? 'extra' : 'basic' };", "type-write"),
    ("node.type = parents.length ? 'extra' : 'basic';", "type-write"),
    ("node['type'] = parents.length ? 'fusion' : \"unique\"\nnext()", "type-write"),
    ("const node = {\n  type: parents.length > 1\n    ? 'extra'\n    : 'basic',\n};", "type-write"),
    ("const node = { type: isBig(a, 'x') ? 'extra' : 'basic' };", "type-write"),
    ("const stype = (big && deep) ? 'ultimate' : 'basic';", "type-write"),
    ("const stype = (big ? 'ultimate' : 'basic');", "type-write"),
    ("node.type = basic ? 'basic' : big ? ('extra') : 'fusion';", "type-write"),
    ("node.type = basic ? 'basic' : given || 'extra';", "type-write"),
    ("const list = `${nodes.map((n) => ({ type: n.deep ? 'extra' : 'basic' }))}`;", "type-write"),
    ("const GLYPH = { basic: 'o', extra: 'd', unique: 'u', ultimate: 's' };", "type-table"),
    ("const RADII = {\n  'basic': 300,\n  'extra': 180,\n};", "type-table"),
    ("const ORDER = ['ultimate', 'unique', 'extra', 'basic'];", "type-table"),
    ("const color = typeColors.extra;", "type-table"),
    ("const color = TIER_COLORS['unique'];", "type-table"),
    ("const color = tier('ultimate');", "type-table"),
    ("const mark = { unique: 'U' }[skill.type];", "type-table"),
    ("const MARK = { unique: 'U' };\nconst mark = MARK[skill.type];", "type-table"),
    ("const COUNTS = { basic: 0, extra: 0, ultimate: 0, suite: 0 };", "type-table"),
    ("if (skillType(skill) === 'extra') {}", "type-branch"),
    ("const known = /^(basic|extra|ultimate)$/;", "type-table"),
    ("fetch('registry/nodes/extra/index.json');", "type-path"),
    ("const branch = trustMagnitude.computeBranch(skill);", "deleted-shim"),
])
def test_javascript_retired_type_is_found(source, label):
    assert label in labels(source, "docs/js/sample.js")


def test_typescript_union_is_found():
    assert labels('export type SkillType = "basic" | "extra" | "unique" | "ultimate";', "packages/a/types.ts") == {"type-table"}
    assert labels('export type SkillType = "basic" | "fusion";', "packages/a/types.ts") == set()
    assert labels('export type Branch = "standard" | "suite" | "unique";', "packages/a/types.ts") == set()


@pytest.mark.parametrize("source", [
    "if (entry.branch === 'unique') {}",
    "if (['suite', 'unique'].includes(entry.branch)) {}",
    "const ORDER = { unique: 0, suite: 1, standard: 2 };",
    "const color = tokens.tier.unique;",
    "const ACCENT = { unique: violet };\nconst color = ACCENT[entry.branch];",
    "const node = { type: 'fusion', branch: 'unique' };",
    # a choice for something other than the type
    "const node = { type: ok ? 'fusion' : 'basic', branch: deep ? 'unique' : 'suite' };",
    "node.type = 'fusion'\nnode.branch = deep ? 'unique' : 'suite'",
    "node.type = word === 'unique' ? 'fusion' : 'basic';",
    "node.type = pick(deep ? 'unique' : 'suite');",
    "node.type = ok ? { word: 'unique' } : null;",
    "node.type = ok ? 'fusion' : 'basic' /* : 'extra' */;",
    "const label = 'type: ' + (deep ? 'unique' : 'suite');",
    "const label = `<b>Type: ${deep ? 'unique' : 'suite'}</b>`;",
    "const node = { type: \"a: 'extra'\" };",
    "switch (axis) {\n  case 'type': return deep ? 'unique' : 'suite';\n}",
    "function name(type) { return deep ? 'unique' : 'suite'; }",
    # a name that holds something other than the type
    "const { branch: kind } = entry;\nif (kind === 'unique') {}",
    "const { type: kind, branch } = entry;\nif (branch === 'unique') {}",
    "let kind;\nkind = entry.branch;\nif (kind === 'unique') {}",
    "a.kind = skill.type;\nif (b.kind === 'unique') {}",
    "draw({ type: shape });\nif (shape === 'unique') {}",
    "if (draws({ type: shape })) {}\nif (shape === 'unique') {}",
    "const WORDS = { 4: 'Extra', 5: 'Ultimate', 6: 'Apex' };",
    "if (rankWord(level, branch) === 'Ultimate') {}",
    "if (skill.type === 'fusion') {}",
    "const unique = [...new Set(names)];",
    "const diff = { missing: [], extra: [] };",
    "// if (skill.type === 'extra') {}",
    "/* const GLYPH = { basic: 'o', extra: 'd' }; */",
    "/**\n * skill.type === 'unique' is retired\n */",
])
def test_javascript_live_vocabulary_is_left_alone(source):
    assert labels(source, "docs/js/sample.js") == set()


@pytest.mark.parametrize("before", [
    "const glob = 'docs/**/*.js';",
    "const url = \"https://gaiaskilltree.com/*\";",
    "const quote = /['\"`/*]/g;",
    "const slashes = value.replace(/\\/\\/*/g, '');",
    "const page = `// not a comment ${name} /* nor this`;",
    "const nested = `a ${list.map((x) => `<i>${x}</i>`).join('')} b`;",
    "const half = width / 2; // it's half",
    "const text = 'it\\'s // fine';",
    "if (ok) /[/*]/.test(url);",
    "while (next(a, (b))) /[/*]/.exec(url);",
    "if (ok) go(); else /[/*]/.test(url);",
    "const found = await /[/*]/.exec(url);",
    "return /* why */ /[/*]/.test(url);",
    "const match = pick(\n                                                  /[/*]/, url);",
    "const third = size(a) / 3; const glob = 'docs/*';",
    "const ratio = i++ / 2 + (j / 3); const glob = \"a/*\";",
])
def test_javascript_after_tricky_text_is_still_checked(before):
    """A comment marker inside a string, regex or template must not hide code after it."""
    assert labels(f"{before}\nif (skill.type === 'unique') {{}}", "docs/js/sample.js") == {"type-branch"}


@pytest.mark.parametrize("before", [
    "const open = 1; /* never closed",
    "const open = `never closed",
    "const open = [1, 2;",
])
def test_javascript_the_lexer_cannot_follow_is_reported(before):
    """Text that hides the code after it must fail the run, not pass it."""
    assert "unreadable" in labels(f"{before}\nif (skill.type === 'unique') {{}}", "docs/js/sample.js")


def test_workflow_lines_are_checked_and_comments_are_not():
    source = (
        "\n"
        "  # grep '\"type\": \"extra\"' was retired\n"
        "      - run: |\n"
        "          if grep -q '\"type\": \"ultimate\"' \"$FILE\"; then exit 1; fi\n"
        "          gh pr edit --add-label \"ultimate\" --add-label \"needs-review\"\n"
        "      - uses: actions/github-script@v7\n"
        "        with:\n"
        "          script: if (skill.type === 'unique') return;\n"
    )
    found = [(lineno, label) for lineno, _snippet, label in guard.scanText(source, ".github/workflows/a.yml")]
    assert found == [(4, "type-write"), (8, "type-branch")]


def test_html_checks_scripts_and_not_the_page_text():
    page = (
        "<p>type === 'extra' was retired</p>\n"
        "<script>\n"
        "  if (skill.type === 'extra') {}\n"
        "</script >\n"
        "<p data-type=\"extra\">Extra</p>\n"
    )
    [(lineno, _snippet, label)] = guard.scanText(page, "docs/sample.html")
    assert (lineno, label) == (3, "type-branch")


# ---------------------------------------------------------------------------
# Files, exceptions and the exit code
# ---------------------------------------------------------------------------

@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setattr(guard, "ALLOWED", [])

    def write(rel, source):
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8")
        return tmp_path

    write("src/clean.py", 'if skill["branch"] == "unique":\n    pass\n')
    return write


@pytest.mark.parametrize("rel, source", [
    ("src/gaia_cli/new.py", 'stype = "extra"\n'),
    ("scripts/new.py", 'stype = "extra"\n'),
    ("scripts/deep/new.ts", 'const stype = "extra";\n'),
    ("scripts/atlas/new.mjs", 'const stype = "extra";\n'),
    ("scripts/new.html", '<script>const stype = "extra";</script>\n'),
    ("scripts/deep/new.html", '<script>const stype = "extra";</script>\n'),
    (".github/workflows/new.yml", 'type: "extra"\n'),
    ("packages/api-client-py/src/models.py", 'stype = "extra"\n'),
    ("packages/api-client-ts/src/types.ts", 'const stype = "extra";\n'),
    ("worker/index.js", 'const stype = "extra";\n'),
    ("docs/js/new.js", 'const stype = "extra";\n'),
    ("docs/named/index.html", '<script>const stype = "extra";</script>\n'),
])
def test_new_drift_fails_the_run(repo, capsys, rel, source):
    assert guard.main(repo("src/other.py", "")) == 0
    assert guard.main(repo(rel, source)) == 1
    assert f"{rel}:1 [type-write]" in capsys.readouterr().out


@pytest.mark.parametrize("rel", [
    "scripts/archive/old.py", "scripts/archive/old.html", "scripts/migrate_taxonomy_v6.py", "docs/samples/a.html", "docs/experiments/x/a.js",
])
def test_retired_tools_and_samples_are_skipped(repo, rel):
    source = '<script>const stype = "extra";</script>' if rel.endswith("html") else 'stype = "extra"\n'
    assert guard.main(repo(rel, source)) == 0


def allow(path, label, lines):
    return guard.Allowed(path, label, lines, "a reason for the exception")


def test_an_allowed_line_passes_but_its_neighbour_does_not(repo, monkeypatch, capsys):
    root = repo("src/old.py", 'stype = "extra"  # from old files\n')
    monkeypatch.setattr(guard, "ALLOWED", [allow("src/old.py", "type-write", 'stype = "extra"  # from old files')])
    assert guard.main(root) == 0
    repo("src/old.py", 'stype = "extra"  # from old files\nstype = "ultimate"\n')
    assert guard.main(root) == 1
    out = capsys.readouterr().out
    assert "src/old.py:2" in out and "src/old.py:1 " not in out


@pytest.mark.parametrize("entry, why", [
    (("src/gone.py", "type-write", 'stype = "extra"'), "matches nothing"),
    (("src/old.py", "type-table", 'stype = "extra"'), "matches nothing"),           # another label
    (("src/old.py", "type-write", 'stype = "ext'), "matches nothing"),              # part of a line
    (("src/old.py", "type-write", 'stype = "extra"\nkeep()'), "matches nothing"),   # another next line
    (("src/old.py", "type-write", 'stype = "extra"'), "matches 2 places"),
])
def test_an_exception_that_does_not_name_one_finding_fails_the_run(repo, monkeypatch, capsys, entry, why):
    monkeypatch.setattr(guard, "ALLOWED", [allow(*entry)])
    source = 'stype = "extra"\n' * (2 if "2 places" in why else 1)
    assert guard.main(repo("src/old.py", source)) == 1
    out = capsys.readouterr().out
    assert why in out
    assert f"{source.count('stype')} retired-type use(s)" in out  # nothing is excused


SKILL_GRAPH = "docs/js/skill-graph.js"


@pytest.mark.parametrize("added", [
    "return { basic: 'o', extra: 'd', unique: 'u', ultimate: 's' };",
    "return {\n  basic: 'o',\n  extra: 'd',\n};",
    "return { big: s.type === 'ultimate' };",
    "return { id, type: 'extra' };",
    "const groups = { basic: 1, extra: 2 };",
    "const radii = { extra: 1, ultimate: 2 };",
    "const look = { tier: { basic: 1, extra: 2 } };",
    "const TIER_SYMBOL = { basic: 'o', ultimate: 's' };",
])
def test_the_exceptions_for_the_old_graph_do_not_cover_new_code(added):
    """The real ALLOWED list, on the real file with most of its entries (#1230)."""
    source = (ROOT / SKILL_GRAPH).read_text(encoding="utf-8")
    allowed = [entry for entry in guard.ALLOWED if entry.path == SKILL_GRAPH]
    assert guard.applyAllowed(guard.findingsIn(source, SKILL_GRAPH), allowed) == ([], [])
    more = guard.findingsIn(f"{source}\nfunction probe(s) {{\n  {added}\n}}\n", SKILL_GRAPH)
    reported, _problems = guard.applyAllowed(more, allowed)
    assert [finding.lineno for finding in reported if finding.lineno > source.count("\n")]


def test_a_copy_of_any_allowed_line_fails_the_run():
    findings = guard.scan(ROOT)
    for entry in guard.ALLOWED:
        [hit] = [item for item in findings if item.path == entry.path and item.label == entry.label
                 and item.lines.startswith(entry.lines + "\n")]
        copy = hit._replace(lineno=hit.lineno + 100000)
        reported, problems = guard.applyAllowed(findings + [copy], guard.ALLOWED)
        assert set(reported) == {hit, copy}
        assert len(problems) == 1 and "matches 2 places" in problems[0]


def test_every_exception_carries_a_reason():
    assert all(len(entry.reason.split()) >= 5 for entry in guard.ALLOWED)
    assert len(set(guard.ALLOWED)) == len(guard.ALLOWED)


def test_this_repository_passes(capsys):
    code = guard.main()
    assert code == 0, capsys.readouterr().out


def test_ci_runs_the_guard_for_every_path_it_scans():
    """tests/test_pr_guards.py ties these globs to the workflow's own `paths:` lists."""
    [entry] = [item for item in load("pr_guards").GUARDS if item.name == "taxonomy-authority"]
    assert set(guard.SCAN_GLOBS) <= set(entry.paths)
