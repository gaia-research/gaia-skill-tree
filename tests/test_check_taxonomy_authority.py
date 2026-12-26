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
    # writes
    ('stype = "extra"', "type-write"),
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
    'row = {"type": "fusion", "branch": "unique"}',
    # rank words
    'WORDS = {4: "Extra", 5: "Ultimate", 6: "Apex"}',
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
    ("switch (skill.type) {\n  case 'basic': break;\n  case 'ultimate': break;\n}", "type-branch"),
    ("const html = `<b>${skill.type === 'unique' ? 'U' : 'S'}</b>`;", "type-branch"),
    ("const node = { id: 'x', type: 'extra' };", "type-write"),
    ("const node = { \"type\": \"extra\" };", "type-write"),
    ("skill.type = 'extra';", "type-write"),
    ("let stype = \"extra\";", "type-write"),
    ("const kind = skill.type || 'ultimate';", "type-write"),
    ("const GLYPH = { basic: 'o', extra: 'd', unique: 'u', ultimate: 's' };", "type-table"),
    ("const RADII = {\n  'basic': 300,\n  'extra': 180,\n};", "type-table"),
    ("const ORDER = ['ultimate', 'unique', 'extra', 'basic'];", "type-table"),
    ("const color = typeColors.extra;", "type-table"),
    ("const color = TIER_COLORS['unique'];", "type-table"),
    ("const color = tier('ultimate');", "type-table"),
    ("const mark = { unique: 'U' }[skill.type];", "type-table"),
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
    "const node = { type: 'fusion', branch: 'unique' };",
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
])
def test_javascript_after_tricky_text_is_still_checked(before):
    """A comment marker inside a string, regex or template must not hide code after it."""
    assert labels(f"{before}\nif (skill.type === 'unique') {{}}", "docs/js/sample.js") == {"type-branch"}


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
    "scripts/archive/old.py", "scripts/migrate_taxonomy_v6.py", "docs/samples/a.html", "docs/experiments/x/a.js",
])
def test_retired_tools_and_samples_are_skipped(repo, rel):
    source = '<script>const stype = "extra";</script>' if rel.endswith("html") else 'stype = "extra"\n'
    assert guard.main(repo(rel, source)) == 0


def test_an_allowed_line_passes_but_its_neighbour_does_not(repo, monkeypatch, capsys):
    root = repo("src/old.py", 'stype = "extra"  # from old files\n')
    monkeypatch.setattr(guard, "ALLOWED", [guard.Allowed("src/old.py", 'stype = "extra"', "reason")])
    assert guard.main(root) == 0
    repo("src/old.py", 'stype = "extra"  # from old files\nstype = "ultimate"\n')
    assert guard.main(root) == 1
    out = capsys.readouterr().out
    assert "src/old.py:2" in out and "src/old.py:1 " not in out


def test_a_stale_exception_fails_the_run(repo, monkeypatch, capsys):
    monkeypatch.setattr(guard, "ALLOWED", [guard.Allowed("src/gone.py", "stype", "reason")])
    assert guard.main(repo("src/other.py", "")) == 1
    assert "matches nothing" in capsys.readouterr().out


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
