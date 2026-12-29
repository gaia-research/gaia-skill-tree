"""scripts/check_stale_artifacts.py: no branch may roll back generated files main
has published (#2500). Every case runs against a real throwaway git repository;
the last group replays the merge that caused the issue."""
import ast
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_stale_artifacts.py"
WORKFLOW = ROOT / ".github" / "workflows" / "stale-artifact-guard.yml"
PUBLICREPO = "https://github.com/gaia-research/gaia-skill-tree"

TRENDING = "docs/api/v1/trending/"
SNAPSHOT = TRENDING + "snapshot.json"
OLDDAY = TRENDING + "history/2026-10-07.json"
NEWDAY = TRENDING + "history/2026-11-14.json"
CARD = "docs/og/h/card.svg"
PAGE = "docs/okf/skills/basic/a.md"
SEED = {
    SNAPSHOT: "snapshot 1\n",
    OLDDAY: "old day\n",
    CARD: "card 1\n",
    PAGE: "page 1\n",
    "docs/index.html": "home 1\n",
}
RELEASE = {SNAPSHOT: "snapshot 2\n", OLDDAY: None, NEWDAY: "new day\n"}


def loadModule():
    spec = importlib.util.spec_from_file_location("staleArtifactsUnderTest", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


guard = loadModule()


class Repo:
    """A main branch with published files and a feature branch beside it."""

    def __init__(self, root):
        self.root = root
        root.mkdir()
        self.git("init", "-q", "-b", "main")
        self.commit(SEED, "seed")
        self.git("checkout", "-q", "-b", "work")
        self.commit({"registry/a.md": "a\n"}, "work starts")

    def git(self, *args, check=True):
        return subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
            cwd=self.root, text=True, capture_output=True, check=check,
        ).stdout.strip()

    def put(self, files):
        for rel, text in files.items():
            path = self.root / rel
            if text is None:
                path.unlink()
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8", newline="\n")

    def commit(self, files, message, branch=None):
        back = self.git("branch", "--show-current") if branch else None
        if branch:
            self.git("checkout", "-q", branch)
        self.put(files)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        if back:
            self.git("checkout", "-q", back)

    def merge(self, other, keep=None, **extra):
        """Merge `other`; `keep` maps paths to the content the merge commit ends up with."""
        self.git("merge", "-q", "--no-commit", "--no-ff", "-X", "ours", other, check=False)
        self.put(keep or {})
        self.git("add", "-A")
        self.git("commit", "-q", "-m", f"merge {other}")

    def check(self, base="main", head="work", main="main", branch="feature/x", label=False, **env):
        env = {"HEAD_BRANCH": branch, "PR_LABELS": json.dumps([guard.ROLLBACK_LABEL] if label else []), **env}
        code = (
            "import importlib.util, pathlib, sys\n"
            f"spec = importlib.util.spec_from_file_location('guard', {str(SCRIPT)!r})\n"
            "guard = importlib.util.module_from_spec(spec)\n"
            "sys.modules['guard'] = guard\n"
            "spec.loader.exec_module(guard)\n"
            f"guard.REPO_ROOT = pathlib.Path({str(self.root)!r})\n"
            f"raise SystemExit(guard.main(['--base', {base!r}, '--head', {head!r}, '--main', {main!r}]))\n"
        )
        done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                              env={**os.environ, **env}, check=False)
        return done.returncode, done.stdout + done.stderr


@pytest.fixture
def repo(tmp_path):
    return Repo(tmp_path / "repo")


def keptOld(repo):
    """The #2455 mistake: merge main, keep the branch's copy of the trending files."""
    repo.commit(RELEASE, "release", branch="main")
    repo.merge("main", keep={SNAPSHOT: SEED[SNAPSHOT], OLDDAY: SEED[OLDDAY], NEWDAY: None})


# ---- rule 1: stale copies ----------------------------------------------------

def test_mergeThatKeptTheBranchSideFails(repo):
    keptOld(repo)
    code, out = repo.check()
    assert code == 1, out
    assert f"{SNAPSHOT}: a merge kept the branch's side although the base had changed the file" in out
    assert f"{OLDDAY}: a merge kept the branch's side although the base had removed the file" in out
    assert f"{NEWDAY}: a merge kept the branch's side although the base had added the file" in out
    assert "::error::3 generated file(s)" in out


def test_thePrintedCommandRepairsTheBranch(repo):
    keptOld(repo)
    _, out = repo.check()
    command = out.split("fix: ", 1)[1].split("\n  If", 1)[0]
    assert command.startswith("git restore --source=main --staged --worktree -- ")
    subprocess.run(["bash", "-c", command], cwd=repo.root, check=True, capture_output=True)
    assert repo.git("diff", "--name-only", "main", "--", "docs") == ""
    repo.git("commit", "-q", "-m", "restore")
    assert repo.check()[0] == 0


def test_branchThatIsOnlyBehindPasses(repo):
    repo.commit(RELEASE, "release", branch="main")
    code, out = repo.check()
    assert code == 0, out


def test_oldBytesWithoutAMergeFail(repo):
    repo.commit({CARD: "card 2\n", PAGE: None}, "main moves", branch="main")
    repo.merge("main")
    repo.commit({CARD: SEED[CARD], PAGE: SEED[PAGE]}, "bring back old files")
    code, out = repo.check()
    assert code == 1, out
    assert CARD in out and PAGE in out


def test_versionOlderThanTheBranchPointFails(repo):
    """No merge at all: the bytes were replaced on main before the branch began."""
    repo.commit({CARD: "card 2\n"}, "second", branch="main")
    replaced = repo.git("rev-parse", "main")[:12]
    repo.git("checkout", "-q", "-b", "later", "main")
    repo.commit({CARD: SEED[CARD]}, "stale rebuild")
    code, out = repo.check(head="later")
    assert code == 1, out
    assert f"{CARD}: same bytes as an earlier version the base replaced in {replaced}" in out


def test_branchCopyRestoredAfterACleanMergeFails(repo):
    """The branch's own regeneration, put back over what main published meanwhile."""
    repo.commit({SNAPSHOT: "branch build\n"}, "own regeneration")
    repo.commit({SNAPSHOT: "snapshot 2\n"}, "release", branch="main")
    repo.merge("main", keep={SNAPSHOT: "snapshot 2\n"})
    assert repo.check()[0] == 0
    repo.commit({SNAPSHOT: "branch build\n"}, "restore our trending")
    code, out = repo.check()
    assert code == 1 and SNAPSHOT in out, out


def test_staleCopyInsideANestedMergeFails(repo):
    """main -> feature keeps an old copy; feature -> dev -> main carries it along."""
    repo.git("branch", "dev", "main")
    keptOld(repo)
    repo.git("checkout", "-q", "dev")
    repo.git("merge", "-q", "--no-ff", "-m", "merge feature", "work")
    repo.commit({"registry/b.md": "b\n"}, "more work")
    code, out = repo.check(head="dev")
    assert code == 1, out
    for path in RELEASE:
        assert path in out


def test_newRegenerationPasses(repo):
    repo.commit(RELEASE, "release", branch="main")
    repo.merge("main")
    repo.commit({SNAPSHOT: "snapshot 3\n", CARD: "card 3\n", "docs/og/new/card.svg": "n\n"}, "regenerate")
    code, out = repo.check()
    assert code == 0, out


def test_removingLongPublishedPagesPasses(repo):
    """#2790 removed two OKF pages; main changing another page must not matter."""
    repo.commit({PAGE: None, "docs/okf/skills/fusion/index.md": "list\n"}, "taxonomy")
    repo.commit({PAGE: "page 2\n", CARD: "card 2\n"}, "main moves", branch="main")
    repo.merge("main", keep={PAGE: "page 2\n"})
    repo.commit({PAGE: None}, "still removed")
    code, out = repo.check()
    assert code == 0, out


def test_mergeThatKeepsAnIntendedDeletionPasses(repo):
    """The branch deleted a published page, main edited it, and the merge settled on the deletion."""
    repo.commit({PAGE: None}, "retire the page")
    repo.commit({PAGE: "page 2\n"}, "main edits it", branch="main")
    repo.merge("main", keep={PAGE: None})
    assert PAGE not in repo.git("ls-tree", "-r", "--name-only", "work").splitlines()
    code, out = repo.check()
    assert code == 0, out


def test_removingAFileAfterACleanMergePasses(repo):
    repo.commit({"docs/okf/skills/basic/new.md": "new\n"}, "main adds a page", branch="main")
    repo.merge("main")
    repo.commit({"docs/okf/skills/basic/new.md": None}, "retire the page")
    code, out = repo.check()
    assert code == 0, out


# ---- a merge that kept the branch's side is judged by content -------------------

HEALTH = "docs/api/v1/health.json"
LEDGER = "docs/graph/ledger/data.json"
GRAPH = "docs/graph/gaia.json"
SKILL = "docs/api/v1/skills/h/a.json"


def asJson(value):
    return json.dumps(value, indent=2, ensure_ascii=False)


def health(version, day, count):
    return asJson({"ok": True, "version": version, "registryGeneratedAt": day, "namedSkillsCount": count})


def ledger(version, built, **trust):
    rows = [{"skillId": f"h/{name}", "trustMagnitude": tm, "grade": "B"} for name, tm in trust.items()]
    return asJson({"generatedAt": built, "version": version, "rows": rows})


def keptAfterBothChanged(repo, path, start, onMain, onBranch, result=None):
    """Both sides change `path`; the merge ends with the branch's copy, or with `result`."""
    repo.commit({path: start}, "start", branch="main")
    repo.merge("main")
    repo.commit({path: onBranch}, "branch build")
    repo.commit({path: onMain}, "main build", branch="main")
    repo.merge("main", keep={path: result or onBranch})
    return repo.check()


OKF = "docs/okf/skills/basic/index.md"
TREEPAGE = "skill-trees/h/skill-tree.md"
SCHEMA = "docs/schema/evidence/result.schema.json"


def treePage(updated, built, *skills):
    rows = "".join(f"| {name} | Basic | 2★ |\n" for name in skills)
    return f"# Skill Tree — h\n**Last Updated:** {updated}\n\n{rows}\nSKILL TREE — h  ·  generated {built}\n"


CORRECT = {
    # Main only moved the date and the branch added a skill. Seen on #2455.
    "health": (HEALTH, health("9.5.0", "2026-11-08", 330), health("9.5.0", "2026-11-14", 330),
               health("9.5.0", "2026-11-14", 331)),
    "later build": (LEDGER, ledger("9.5.0", "2026-11-08T01:00:00Z", a=10), ledger("9.5.1", "2026-11-14T01:00:00Z", a=11),
                    ledger("9.5.1", "2026-11-14T02:00:00Z", a=11, b=5)),
    "okf list": (OKF, "- a\n- b\n- c\n", "- a\n- b2\n- c\n", "- a\n- b2\n- c\n- d\n"),
    "skill-tree page": (TREEPAGE, treePage("2026-05-25", "2026-11-08", "a"), treePage("2026-11-14", "2026-11-14", "a", "b"),
                        treePage("2026-11-15", "2026-11-15", "a", "b", "c")),
    "schema": (SCHEMA, asJson({"enum": ["a"]}), asJson({"enum": ["a"], "title": "T"}),
               asJson({"enum": ["a"], "title": "T", "type": "string"})),
}
OUTDATED = {
    # Main released a version that the kept copy does not have.
    "health without the release": (HEALTH, health("9.5.0", "2026-11-08", 330), health("9.5.1", "2026-11-14", 330),
                                   health("9.5.0", "2026-11-14", 331)),
    # Both sides moved the same number: `git merge-file --ours` calls that merged.
    "same trust number": (LEDGER, ledger("9.5.0", "2026-11-08T01:00:00Z", a=10),
                          ledger("9.5.0", "2026-11-14T01:00:00Z", a=11), ledger("9.5.0", "2026-11-14T02:00:00Z", a=12)),
    # The shapes of 63722cc71 (8.21.0 back to 8.20.2) and 608843f9c (8.14.1 back to 8.13.0).
    "older release, all else newer": (LEDGER, ledger("8.20.0", "2026-10-07T01:00:00Z", a=10),
                                      ledger("8.21.0", "2026-10-09T01:00:00Z", a=10),
                                      ledger("8.20.2", "2026-10-09T02:00:00Z", a=10)),
    "older release, same date": (LEDGER, ledger("8.13.0", "2026-09-18T01:00:00Z", a=10),
                                 ledger("8.14.1", "2026-09-23T01:00:00Z", a=10),
                                 ledger("8.13.0", "2026-09-23T02:00:00Z", a=10, b=5)),
    "older build date": (LEDGER, ledger("9.5.0", "2026-11-08T01:00:00Z", a=10),
                         ledger("9.5.0", "2026-11-14T02:00:00Z", a=10), ledger("9.5.0", "2026-11-14T01:00:00Z", a=10)),
    "missing row": (LEDGER, ledger("9.5.0", "2026-11-08T01:00:00Z", a=10),
                    ledger("9.5.0", "2026-11-14T01:00:00Z", a=10, c=7), ledger("9.5.0", "2026-11-14T02:00:00Z", a=10, b=5)),
    "missing okf line": (OKF, "- a\n- b\n- c\n", "- a\n- b2\n- c\n", "- a\n- b\n- c\n- d\n"),
    "missing skill-tree row": (TREEPAGE, treePage("2026-05-25", "2026-11-08", "a"),
                               treePage("2026-11-14", "2026-11-14", "a", "b"),
                               treePage("2026-11-15", "2026-11-15", "a", "c")),
    "missing schema value": (SCHEMA, asJson({"enum": ["a"]}), asJson({"enum": ["a", "b"]}), asJson({"enum": ["a", "c"]})),
    "missing registry row": ("registry/registry.md", "| a | 2★ |\n", "| a | 3★ |\n", "| a | 2★ |\n| b | 2★ |\n"),
    "broken json": (LEDGER, ledger("1.0.0", "2026-11-08", a=1), ledger("1.0.0", "2026-11-09", a=1), "{"),
}


@pytest.mark.parametrize("name", CORRECT)
def test_rebuildThatReturnsToTheBranchBytesPasses(repo, name):
    """Building after the merge gives the bytes the branch had before it."""
    code, out = keptAfterBothChanged(repo, *CORRECT[name])
    assert code == 0, out


@pytest.mark.parametrize("name", OUTDATED)
def test_branchCopyThatLacksAChangeOfTheBaseFails(repo, name):
    code, out = keptAfterBothChanged(repo, *OUTDATED[name])
    assert code == 1 and f"{OUTDATED[name][0]}: a merge kept the branch's side" in out, out


def test_partOfTheBranchSideKeptInAMergeFails(repo):
    """The result equals neither side: the new row of the branch, and its old number."""
    start = ledger("9.5.0", "2026-11-08", a=10, b=20)
    onMain = ledger("9.5.0", "2026-11-08", a=11, b=21)
    onBranch = ledger("9.5.0", "2026-11-08", a=10, b=20, c=5)
    code, out = keptAfterBothChanged(repo, LEDGER, start, onMain, onBranch,
                                     result=ledger("9.5.0", "2026-11-08", a=11, b=20, c=5))
    assert code == 1 and "a merge kept part of the branch's side" in out, out
    repo.commit({LEDGER: ledger("9.5.0", "2026-11-08", a=11, b=21, c=5)}, "rebuild")
    code, out = repo.check()
    assert code == 0, out


def test_mergeThatRollsBackFilesTheCheckNeverComparesFails(repo):
    """A long-running branch keeps its own copies of all of them. skill-tree.json is source data."""
    source = "skill-trees/h/skill-tree.json"
    old = {"docs/schema/meta.json": "{}", "registry/registry.md": "| a | 2★ |\n",
           "registry/combinations.md": "| a | b |\n", TREEPAGE: treePage("2026-05-25", "2026-05-25", "a"),
           "docs/css/tokens.css": ":root {\n  --rank-4: a;\n}\n", source: "{}\n"}
    new = {path: text.replace("a", "aa").replace("{}", '{"b": 1}') for path, text in old.items()}
    repo.commit(old, "published", branch="main")
    repo.merge("main")
    repo.commit({**new, SCHEMA: "{}\n"}, "release", branch="main")
    repo.merge("main", keep={**old, SCHEMA: None})
    code, out = repo.check()
    assert code == 1, out
    listed = {line.split(":")[0].strip() for line in out.splitlines() if ": a merge kept" in line}
    assert listed == {*old, SCHEMA} - {source}


def test_mergeResultWithBothSidesOrARebuildPasses(repo):
    start = ledger("9.5.0", "2026-11-08", a=10, b=20)
    onMain = ledger("9.5.0", "2026-11-08", a=11, b=20)
    onBranch = ledger("9.5.0", "2026-11-08", a=10, b=22)
    both = ledger("9.5.0", "2026-11-08", a=11, b=22)
    code, out = keptAfterBothChanged(repo, LEDGER, start, onMain, onBranch, result=both)
    assert code == 0, out
    repo.commit({LEDGER: ledger("9.5.0", "2026-11-08", a=13, b=22)}, "main again", branch="main")
    repo.commit({LEDGER: ledger("9.5.0", "2026-11-08", a=12, b=22)}, "branch again")
    repo.merge("main", keep={LEDGER: ledger("9.5.0", "2026-11-08", a=14, b=22)})
    code, out = repo.check()
    assert code == 0, out


# ---- files that only --check can judge ----------------------------------------------

def skillFile(origin=True, tm=60.98, grade="B", stars=5700):
    row = {"type": "github-stars-own", "source": "https://github.com/h/a", "stars": stars, "notes": f"{stars} stars"}
    return asJson({"id": "h/a", "trustMagnitude": tm, "overallTrustGrade": grade, "origin": origin, "evidence": [row]})


def goesBack(repo, path, first, second, source):
    """Main published `first`, then `second` (None = removed). A branch has `first` again."""
    repo.commit({path: first}, "first", branch="main")
    repo.commit({path: second}, "second", branch="main")
    repo.git("checkout", "-q", "-b", "later", "main")
    repo.commit({path: first, source: "x\n"}, "rebuild")
    return repo.check(head="later")


@pytest.mark.parametrize("first,second", [
    (skillFile(origin=False), skillFile(origin=True)),  # 3de328f84 and 80fb535bb
    (skillFile(), None),  # f8f88e1cd published a removed file again
])
def test_wordsInAnApiFileAreLeftToTheCheck(repo, first, second):
    code, out = goesBack(repo, SKILL, first, second, "registry/named/h/b.md")
    assert code == 0, out
    assert "1 file(s) go back to an old state" in out and f"{SKILL}: same bytes as" in out
    assert "No other generated file goes back" in out


@pytest.mark.parametrize("path,first,second,source", [
    # CI runs --check only when the branch changed the sources.
    (SKILL, skillFile(origin=False), skillFile(origin=True), "docs/en/a.md"),
    (SKILL, skillFile(), None, "docs/en/a.md"),
    # --check forgives numbers, counters, notes and dates.
    (SKILL, skillFile(tm=60.98), skillFile(tm=61.5), "registry/a.md"),
    (SKILL, skillFile(stars=5700), skillFile(stars=5900), "registry/a.md"),
    (SKILL, skillFile(origin=False, tm=60.98), skillFile(origin=True, tm=61.5), "registry/a.md"),
    (HEALTH, health("9.5.0", "2026-11-08", 330), health("9.5.1", "2026-11-14", 330), "registry/a.md"),
    # CI copies a fresh named index over the committed one before --check.
    ("docs/graph/named/index.json", skillFile(origin=False), skillFile(origin=True), "registry/a.md"),
    # --check skips a benchmark file that no evidence row produces.
    ("docs/api/v1/benchmarks/b.json", asJson({"rows": []}), asJson({"rows": ["h/a"]}), "registry/a.md"),
    ("docs/api/v1/skills/page-2.json", asJson({"skills": [{"id": "h/a"}]}), asJson({"skills": [{"id": "h/b"}]}),
     "registry/a.md"),
])
def test_whatTheCheckWouldNotCatchFails(repo, path, first, second, source):
    code, out = goesBack(repo, path, first, second, source)
    assert code == 1 and path in out, out


@pytest.mark.parametrize("path", [
    "docs/u/h/index.html", "docs/sitemap.xml", "docs/graph/arbor/edges.json", "docs/graph/arbor/runtime/index.json",
    "docs/graph/challenges/index.json", "docs/api/v1/challenges/index.json",
])
@pytest.mark.parametrize("source,code", [("registry/a.md", 0), ("docs/en/a.md", 1)])
def test_comparedFilesAreLeftToTheCheckOnlyWhereItRuns(repo, path, source, code):
    """A branch that changes nothing but docs/ does not start --check in CI."""
    assert path.startswith(guard.COMPARED)
    got, out = goesBack(repo, path, '{"generatedAt": "2026-11-08"}\n', '{"generatedAt": "2026-11-14"}\n', source)
    assert got == code and f"{path}: same bytes as an earlier version" in out, out
    assert ("1 file(s) go back to an old state" in out) == (code == 0)


def test_keptApiFileWithAnOldNumberFailsEvenIfTheWordsAreTheBranchs(repo):
    code, out = keptAfterBothChanged(repo, SKILL, skillFile(origin=True, tm=60), skillFile(origin=True, tm=61),
                                     skillFile(origin=False, tm=60))
    assert code == 1 and SKILL in out, out


def loadFreshness():
    sys.path.insert(0, str(ROOT / "src"))
    try:
        from gaia_cli import trustFreshness
    finally:
        sys.path.pop(0)
    return trustFreshness


def test_forgivenKeysAreExactlyWhatTheCheckForgives():
    fresh = loadFreshness()
    assert guard.FORGIVEN_KEYS == (
        fresh.VOLATILE_FIELDS | fresh.API_TRUST_DERIVED_NUMERIC_KEYS | fresh.API_TRUST_DERIVED_NUMERIC_SUBTREES
        | fresh.API_HEALTH_VOLATILE_KEYS | {"topSkill", "generatedAt"})


@pytest.mark.parametrize("name", ["health.json", "leaderboard.json", "search-index.json", "evidence-types.json",
                                  "contributors/index.json", "contributors/mattpocock.json",
                                  "skills/mattpocock/tdd.json"])
def test_theCheckReallyFailsOnWhatIsLeftToIt(name):
    """Change one value at a time in the published file and ask the real classifier."""
    fresh = loadFreshness()
    published = json.loads((ROOT / guard.API_PREFIX / name).read_text(encoding="utf-8"))
    before = guard.facts(name, json.dumps(published).encode())
    seen = set()

    def visit(node):
        for key, value in list(node.items() if isinstance(node, dict) else enumerate(node)):
            if isinstance(value, (dict, list)):
                visit(value)
                continue
            if isinstance(key, str) and key in seen and key not in ("id", "level"):
                continue
            seen.add(key)
            node[key] = not value if isinstance(value, bool) else value + 1 if isinstance(value, (int, float)) else "zz"
            lost = guard.differing(before, guard.facts(name, json.dumps(published).encode()))
            if guard.checkFails(guard.API_PREFIX + name, lost):
                routine, _ = fresh.verify_api_file_drift(name, json.loads(json.dumps(published)), original)
                assert not routine, (name, key, value)
                judged.append(key)
            node[key] = value

    original, judged = json.loads(json.dumps(published)), []
    rows = published if isinstance(published, list) else published.get("contributors") or published.get("rows")
    del (rows or [])[6:]
    before = guard.facts(name, json.dumps(published).encode())
    original = json.loads(json.dumps(published))
    visit(published)
    assert judged


def test_ciRunsTheCheckWhenApiSourcesChange():
    doc = yaml.load((ROOT / ".github/workflows/validate.yml").read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
    assert {f"{source}/**" for source in guard.API_SOURCES} <= set(doc["on"]["push"]["paths"])


# ---- which files are guarded ---------------------------------------------------

@pytest.mark.parametrize("path,guarded", [
    (SNAPSHOT, True), (CARD, True), (PAGE, True),
    ("docs/badges/_assets/h/a.svg", True), ("docs/badges/registry.json", True),
    ("docs/experiments/ml-graph-viz/layouts_3d.json", True),
    ("docs/graph/named/index.json", True), ("docs/graph/ledger/data.json", True),
    ("docs/graph/installability/index.json", True), ("docs/graph/arbor/skill-index.json", True),
    ("docs/graph/arbor/identity.json", True),
    ("docs/api/v1/skills/h/a.json", True),
    ("docs/api/v1/reports/r.json", True), ("docs/reports/index.html", True), ("docs/reports/2026-w50/index.html", True),
    (GRAPH, True), ("docs/graph/gaia.gexf", True), ("docs/graph/gaia.svg", True), ("docs/tree.md", True),
    ("docs/schema/meta.json", True), (SCHEMA, True), ("docs/css/tokens.css", True),
    ("registry/registry.md", True), ("registry/combinations.md", True),
    ("registry/real-skills.md", True), ("registry/real-skills.html", True), (TREEPAGE, True),
    ("docs/u/index.html", True), ("docs/u/h/index.html", True), ("docs/sitemap.xml", True),
    ("docs/named/records/h/skill.html", True),
    ("docs/api/v1/benchmarks/b.json", True), ("docs/api/v1/challenges/index.json", True),
    ("docs/badges/index.html", False), ("docs/api/v1/openapi.json", False),
    ("docs/index.html", False), ("docs/css/site.css", False), ("registry/named/h/a.md", False),
    ("registry/schema/meta.json", False), ("registry/real-skills.json", False),
    ("skill-trees/h/skill-tree.json", False), ("skill-trees/README.md", False),
])
def test_guardedPaths(repo, path, guarded):
    """Files written by hand and source data may go back to earlier bytes."""
    repo.commit({path: "one\n"}, "one", branch="main")
    repo.commit({path: "two\n"}, "two", branch="main")
    repo.git("checkout", "-q", "-b", "later", "main")
    repo.commit({path: "one\n"}, "back to one")
    code, out = repo.check(head="later")
    assert code == (1 if guarded else 0), out


def test_guardedPathsFollowBuildDocs():
    """A new warn-only step or hand-authored API entry must be decided here too."""
    values = {}
    for node in ast.parse((ROOT / "scripts/build_docs.py").read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and node.targets[0].id in ("WARNONLYSTEPS", "_API_HAND_AUTHORED"):
            literal = node.value.args[0] if isinstance(node.value, ast.Call) else node.value
            values[node.targets[0].id] = set(ast.literal_eval(literal))
    where = {"badges": "docs/badges/x", "og-cards": "docs/og/x", "okf-bundle": "docs/okf/x",
             "trending-projection": TRENDING + "x"}
    assert values["WARNONLYSTEPS"] == where.keys()
    assert all(guard.isGuarded(p) for p in where.values())
    # The API step does not compare these, so its rule must not apply to them.
    ownRule = {p.removeprefix(guard.API_PREFIX).rstrip("/")
               for p in guard.WARN_ONLY + guard.COMPARED + guard.NOT_GUARDED if p.startswith(guard.API_PREFIX)}
    assert ownRule == values["_API_HAND_AUTHORED"]


def trackedFiles(*specs):
    out = subprocess.run(["git", "ls-files", "-z", "--", *specs], cwd=ROOT, capture_output=True, text=True, check=True)
    return {path for path in out.stdout.split("\0") if path}


def test_everyPublishedOutputOfTheDocsBuildIsGuarded(monkeypatch):
    """The lists that releases and rehearsals use name every output. A new one must be
    guarded, or be added here with the reason why not."""
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import publication_context as rehearsal
    import stage_release_artifacts as release

    stages = {**rehearsal.STAGE_SPECS, **rehearsal.AUXILIARY_SPECS}
    del stages["json-ld"]  # edits parts of pages written by hand
    outputs = trackedFiles(*release.ARTIFACTS, *(path for _, paths in stages.values() for path in paths))
    byHand = {"README.md", "docs/about.html", "docs/index.html", *guard.NOT_GUARDED}  # some hold generated parts
    missed = {path for path in outputs - byHand if not guard.isGuarded(path)}
    # Any change to these starts --check in CI, and it compares them.
    assert {path for path in missed if not path.startswith("registry/arbor/")} == set()
    assert len(outputs) > 500


def test_everyGuardedPathExists():
    """A renamed output must not leave a list entry that matches nothing."""
    for spec in guard.pathspecs():
        assert any(map(guard.isGuarded, trackedFiles(spec))), spec


# ---- the label and release branches ------------------------------------------

def test_labelTurnsRuleOneIntoAWarning(repo):
    keptOld(repo)
    code, out = repo.check(label=True)
    assert code == 0, out
    assert "::warning::3 generated file(s) go back to an old state" in out and SNAPSHOT in out


def test_labelsMustBeAList(repo):
    keptOld(repo)
    for raw in ("not json", '"allow-artifact-rollback"'):
        code, out = repo.check(PR_LABELS=raw)
        assert code == 2, out


OWNREPO = {"HEAD_REPO": "gaia-research/gaia-skill-tree", "BASE_REPO": "gaia-research/gaia-skill-tree"}
FORK = {**OWNREPO, "HEAD_REPO": "someone/gaia-skill-tree"}


@pytest.mark.parametrize("repos,code", [(OWNREPO, 0), (FORK, 1), ({"HEAD_REPO": "", "BASE_REPO": ""}, 1)])
def test_releaseRebuildMayMatchAnEarlierVersion(repo, repos, code):
    """A fork does not get the release treatment by copying the branch name."""
    repo.commit({CARD: "card 2\n"}, "second", branch="main")
    repo.git("checkout", "-q", "-b", "release", "main")
    repo.commit({CARD: SEED[CARD]}, "chore(auto): release")
    got, out = repo.check(head="release", branch="chore/auto-release-v9.9.9", **repos)
    assert got == code, out
    assert CARD in out


def test_releaseMergeThatKeptAnOldCopyStillFails(repo):
    keptOld(repo)
    code, out = repo.check(branch="chore/auto-release-v9.9.9", **OWNREPO)
    assert code == 1, out


# ---- rule 2: review/meta/* keeps main's trending data --------------------------

def test_reviewMetaMayNotChangeTrending(repo):
    repo.commit({SNAPSHOT: "own build\n"}, "regenerate")
    assert repo.check()[0] == 0
    for label in (False, True):
        code, out = repo.check(branch="review/meta/x", label=label)
        assert code == 1, out
        assert "review/meta/* branches must keep main's copy" in out and SNAPSHOT in out
        assert "git restore --source=main --staged --worktree --" in out


@pytest.mark.parametrize("asMerge", [True, False])
def test_thePrintedTrendingCommandClearsRuleTwo(repo, asMerge):
    """Main has published newer data since the branch started. Following the message must
    be enough, whether or not the branch merges main as well."""
    repo.commit({SNAPSHOT: "own build\n", TRENDING + "history/2026-10-08.json": "own day\n"}, "regenerate")
    repo.commit(RELEASE, "release", branch="main")
    code, out = repo.check(branch="review/meta/x")
    assert code == 1, out
    command = out.split("fix: ", 1)[1].split("\nRun ", 1)[0]
    assert command.split() == "git restore --source=main --staged --worktree -- \\ docs/api/v1/trending".split()
    if asMerge:
        repo.git("merge", "-q", "--no-commit", "--no-ff", "main", check=False)
    subprocess.run(["bash", "-c", command], cwd=repo.root, check=True, capture_output=True)
    repo.git("commit", "-q", "-m", "restore")
    assert repo.git("diff", "--name-only", "main", "HEAD", "--", TRENDING) == ""
    code, out = repo.check(branch="review/meta/x")
    assert code == 0, out


def test_reviewMetaMayBeBehindOrRemoveOtherPages(repo):
    repo.commit({PAGE: None}, "curation")
    repo.commit(RELEASE, "release", branch="main")
    code, out = repo.check(branch="review/meta/x")
    assert code == 0, out


def test_reviewMetaMayBringMainsNewerDataToAnIntegrationBranch(repo):
    """The integration base is older than main; the branch merged main itself."""
    repo.git("branch", "dev", "main")
    repo.commit(RELEASE, "release", branch="main")
    repo.merge("main")
    code, out = repo.check(base="dev", branch="review/meta/x")
    assert code == 0, out
    repo.commit({SNAPSHOT: "own build\n"}, "regenerate")
    code, out = repo.check(base="dev", branch="review/meta/x")
    assert code == 1, out
    assert SNAPSHOT in out and NEWDAY not in out


# ---- failing closed ------------------------------------------------------------

def clone(repo, target, *options):
    repo.git("config", "uploadpack.allowFilter", "true")
    subprocess.run(["git", "clone", "-q", *options, f"file://{repo.root}", str(target)],
                   check=True, capture_output=True)
    copy = Repo.__new__(Repo)
    copy.root = target
    return copy


def test_shallowHistoryFailsClosed(repo, tmp_path):
    keptOld(repo)
    shallow = clone(repo, tmp_path / "shallow", "--depth", "1", "--no-single-branch")
    code, out = shallow.check(base="origin/main", head="origin/work", main="origin/main")
    assert code == 2, out
    assert "git fetch --unshallow" in out


def test_aTagCannotStandInForARemoteBranch(repo, tmp_path):
    """git prefers refs/tags/origin/main over refs/remotes/origin/main."""
    old = repo.git("rev-parse", "main")
    repo.commit({CARD: "card 2\n"}, "second", branch="main")
    repo.git("checkout", "-q", "-b", "later", "main")
    repo.commit({CARD: SEED[CARD]}, "stale rebuild")
    copy = clone(repo, tmp_path / "copy")
    copy.git("tag", "origin/main", old)
    assert copy.git("rev-parse", "origin/main") == old
    for base in ("origin/main", "refs/remotes/origin/main"):
        code, out = copy.check(base=base, head="refs/remotes/origin/later", main=base)
        assert code == 1 and "git restore --source=origin/main --staged" in out, out


def test_missingBaseAndUnrelatedHistoryFailClosed(repo):
    keptOld(repo)
    assert repo.check(base="origin/gone")[0] == 2
    repo.git("checkout", "-q", "--orphan", "island")
    repo.commit({SNAPSHOT: "island\n"}, "unrelated")
    code, out = repo.check(head="island")
    assert code == 2 and "no common history" in out, out


def test_trendingRollbackIsFoundWithoutAnyFileContents(repo, tmp_path):
    """CI fetches commits and trees only. With the remote gone, reading a blob would fail."""
    keptOld(repo)
    bare = clone(repo, tmp_path / "bare", "--bare", "--filter=blob:none")
    missing = bare.git("rev-list", "--all", "--objects", "--missing=print")
    assert "\n?" in missing
    shutil.rmtree(repo.root)
    code, out = bare.check()
    assert code == 1, out
    assert "3 generated file(s)" in out


def packs(copy):
    return len(list((copy.root / "objects/pack").glob("*.pack")))


def test_contentsAreFetchedTogetherAndFailClosed(repo, tmp_path):
    """A partial clone asks for all file versions in one request, not one by one, and
    the check does not pass when it cannot get them."""
    paths = [HEALTH, *(f"docs/graph/arbor/skill-index.json/{n}.json" for n in range(4))]
    for text, message, branch in ((health("9.5.0", "2026-11-08", 5), "start", "main"),
                                  (health("9.5.0", "2026-11-14", 6), "branch build", None),
                                  (health("9.5.0", "2026-11-14", 5), "main build", "main")):
        repo.commit(dict.fromkeys(paths, text.replace("true", f'"{message}"')), message, branch=branch)
    repo.merge("main", keep={p: repo.git("show", f"work:{p}") for p in paths})
    options = ("--bare", "--filter=blob:none")
    bare, cut = clone(repo, tmp_path / "bare", *options), clone(repo, tmp_path / "cut", *options)
    before = packs(bare)
    code, out = bare.check()
    assert code == 1 and all(p in out for p in paths), out
    assert packs(bare) == before + 1
    assert bare.check()[0] == 1 and packs(bare) == before + 1  # nothing left to ask for
    shutil.rmtree(repo.root)
    code, out = cut.check()
    assert code == 2 and "git cat-file --batch failed" in out, out


def test_hostileFileNamesStayOnOneQuotedLine(repo):
    name = "docs/og/x\n::error::$(touch pwned) y.svg"
    repo.commit({name: "one\n"}, "one", branch="main")
    repo.commit({name: "two\n"}, "two", branch="main")
    repo.git("checkout", "-q", "-b", "later", "main")
    repo.commit({name: "one\n"}, "back")
    code, out = repo.check(head="later")
    assert code == 1, out
    assert not any(line.startswith("::error::$(") for line in out.splitlines())
    assert "'docs/og/x\\n::error::$(touch pwned) y.svg'" in out


# ---- the workflow ----------------------------------------------------------------

def loadWorkflow():
    return yaml.load(WORKFLOW.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)


def test_workflowIsReadOnlyAndTakesNoUntrustedText():
    doc = loadWorkflow()
    assert set(doc["on"]) == {"pull_request"}
    assert doc["on"]["pull_request"] == {
        "types": ["opened", "synchronize", "reopened", "edited", "labeled", "unlabeled"]}
    assert doc["permissions"] == {"contents": "read"}
    (job,) = doc["jobs"].values()
    assert "permissions" not in job and "if" not in job and int(job["timeout-minutes"]) <= 10
    assert "secrets." not in WORKFLOW.read_text(encoding="utf-8")
    checkout, check = job["steps"]
    assert checkout["with"] == {"fetch-depth": "0", "filter": "blob:none", "sparse-checkout": "scripts",
                                "persist-credentials": "false"}
    assert "${{" not in check["run"] and "continue-on-error" not in check


def test_rollbackLabelIsDeclared():
    labels = yaml.safe_load((ROOT / ".github/labels.yml").read_text(encoding="utf-8"))
    (label,) = [entry for entry in labels if entry["name"] == guard.ROLLBACK_LABEL]
    assert len(label["description"]) <= 100


@pytest.mark.parametrize("branch,stale,code", [
    ("feature/x", False, 0), ("feature/x", True, 1), ("review/meta/x", True, 1)])
def test_workflowStepRunsOnAPartialSparseCheckout(repo, tmp_path, branch, stale, code):
    """Run the workflow's own command the way its checkout step leaves the runner."""
    shutil.copytree(ROOT / "scripts", repo.root / "scripts", ignore=lambda folder, names: [
        n for n in names if Path(folder, n) != SCRIPT])
    repo.commit({}, "add the script")
    if stale:
        keptOld(repo)
    else:
        repo.commit(RELEASE, "release", branch="main")
    head = repo.git("rev-parse", "work")
    runner = clone(repo, tmp_path / "runner", "--filter=blob:none", "--sparse", "--no-checkout")
    runner.git("sparse-checkout", "set", "scripts")
    runner.git("checkout", "-q", "origin/work")
    shutil.rmtree(repo.root)
    assert not (runner.root / "docs/api").exists()

    step = loadWorkflow()["jobs"]["stale-artifacts"]["steps"][1]
    values = {"BASE_BRANCH": "main", "DEFAULT_BRANCH": "main", "HEAD_SHA": head, "HEAD_BRANCH": branch,
              "HEAD_REPO": "o/r", "BASE_REPO": "o/r", "PR_LABELS": "[]"}
    assert step["env"].keys() == values.keys()
    done = subprocess.run(["bash", "-e", "-c", step["run"]], cwd=runner.root, capture_output=True, text=True,
                          env={**os.environ, **values}, check=False)
    assert done.returncode == code, done.stdout + done.stderr


# ---- replay of the merge from the issue --------------------------------------------

BADMERGE = "40cb03d6a43a9c187939cd474be72545dc58dee2"
BADMERGEBASE = "9b4d9b98043140188f00b14d0ac8fa6bc02491b7"
ROLLEDBACK = sorted(
    [TRENDING + n for n in ("30d.json", "7d.json", "ascended.json", "contested.json", "feed.xml", "snapshot.json")]
    + [f"{TRENDING}history/2026-{day}.json" for day in ("10-07", "10-08", "10-09", "10-10", "10-11", "10-15", "11-14")]
)


@pytest.fixture(scope="module")
def history(tmp_path_factory):
    """The real commits with full history and no blobs (about 15 MB)."""
    copy = Repo.__new__(Repo)
    copy.root = tmp_path_factory.mktemp("replay")
    copy.git("init", "-q", "--bare")
    try:
        done = subprocess.run(["git", "fetch", "-q", "--filter=blob:none", PUBLICREPO, BADMERGE],
                              cwd=copy.root, capture_output=True, text=True, timeout=120, check=False,
                              env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    except subprocess.TimeoutExpired:
        pytest.skip("replay not run: fetching 40cb03d6a timed out")
    if done.returncode != 0:
        pytest.skip(f"replay not run: 40cb03d6a is unreachable ({done.stderr.strip()[-120:]})")
    return copy


@pytest.mark.parametrize("branch", ["review/meta/intake-2452", "feature/x"])
def test_replayOfTheBadMergeNamesAllThirteenFiles(history, branch):
    code, out = history.check(base=BADMERGEBASE, head=BADMERGE, main=BADMERGEBASE, branch=branch)
    assert code == 1, out
    listed = sorted(line.split(":")[0].strip() for line in out.splitlines() if ": a merge kept" in line)
    assert listed == ROLLEDBACK


def test_replayWithBothParentsPasses(history):
    """Neither side of that merge was stale before it was made."""
    for head in (f"{BADMERGE}^1", BADMERGEBASE):
        code, out = history.check(base=BADMERGEBASE, head=head, main=BADMERGEBASE, branch="review/meta/intake-2452")
        assert code == 0, out
