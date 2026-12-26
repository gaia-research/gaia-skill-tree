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


def test_removingAFileAfterACleanMergePasses(repo):
    repo.commit({"docs/okf/skills/basic/new.md": "new\n"}, "main adds a page", branch="main")
    repo.merge("main")
    repo.commit({"docs/okf/skills/basic/new.md": None}, "retire the page")
    code, out = repo.check()
    assert code == 0, out


HEALTH = "docs/api/v1/health.json"


def health(version, day, count):
    lines = [f'"version": "{version}"', '"a": 0', '"b": 0', f'"day": "{day}"', '"c": 0', '"d": 0', f'"count": {count}']
    return "{\n" + ",\n".join(lines) + "\n}\n"


def test_rebuildThatReturnsToTheBranchBytesPasses(repo):
    """Both sides moved the date and the branch added a skill, so rebuilding after
    the merge gives the branch's bytes again. Seen on #2455 in health.json."""
    repo.commit({HEALTH: health("1.0", "11-08", 5)}, "seed health", branch="main")
    repo.merge("main")
    repo.commit({HEALTH: health("1.0", "11-14", 6)}, "ingest")
    repo.commit({HEALTH: health("1.0", "11-14", 5)}, "main moves the date", branch="main")
    repo.merge("main", keep={HEALTH: health("1.0", "11-14", 6)})
    code, out = repo.check()
    assert code == 0, out


def test_ownBuildThatLacksTheReleaseFails(repo):
    """Same shape, but main also released a version the kept copy does not have."""
    repo.commit({HEALTH: health("1.0", "11-08", 5)}, "seed health", branch="main")
    repo.merge("main")
    repo.commit({HEALTH: health("1.0", "11-14", 6)}, "ingest")
    repo.commit({HEALTH: health("1.1", "11-14", 5)}, "release", branch="main")
    repo.merge("main", keep={HEALTH: health("1.0", "11-14", 6)})
    code, out = repo.check()
    assert code == 1 and HEALTH in out, out


@pytest.mark.parametrize("path,guarded", [
    (SNAPSHOT, True), (CARD, True), (PAGE, True),
    ("docs/badges/_assets/h/a.svg", True), ("docs/badges/registry.json", True),
    ("docs/experiments/ml-graph-viz/layouts_3d.json", True),
    ("docs/graph/named/index.json", True), ("docs/graph/ledger/data.json", True),
    ("docs/graph/installability/index.json", True), ("docs/graph/arbor/skill-index.json", True),
    ("docs/api/v1/skills/h/a.json", True),
    ("docs/badges/index.html", False), ("docs/api/v1/openapi.json", False),
    ("docs/api/v1/reports/r.json", False), ("docs/graph/gaia.json", False),
    ("docs/index.html", False), ("registry/named/h/a.md", False),
])
def test_guardedPaths(repo, path, guarded):
    """Hand-written files may go back to earlier bytes; hard-fail files have --check."""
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
    byHand = {p.removeprefix("docs/api/v1/").rstrip("/") for p in guard.HAND_AUTHORED if "/api/" in p}
    assert byHand == values["_API_HAND_AUTHORED"] - {"trending"}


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


def test_missingBaseAndUnrelatedHistoryFailClosed(repo):
    keptOld(repo)
    assert repo.check(base="origin/gone")[0] == 2
    repo.git("checkout", "-q", "--orphan", "island")
    repo.commit({SNAPSHOT: "island\n"}, "unrelated")
    code, out = repo.check(head="island")
    assert code == 2 and "no common history" in out, out


def test_worksWithoutAnyFileContents(repo, tmp_path):
    """CI fetches commits and trees only. With the remote gone, reading a blob would fail."""
    keptOld(repo)
    bare = clone(repo, tmp_path / "bare", "--bare", "--filter=blob:none")
    missing = bare.git("rev-list", "--all", "--objects", "--missing=print")
    assert "\n?" in missing
    shutil.rmtree(repo.root)
    code, out = bare.check()
    assert code == 1, out
    assert "3 generated file(s)" in out


def test_unreadableContentFailsClosed(repo, tmp_path):
    """The one comparison that needs contents must not pass when they are missing."""
    repo.commit({HEALTH: health("1.0", "11-08", 5)}, "seed health", branch="main")
    repo.merge("main")
    repo.commit({HEALTH: health("1.0", "11-14", 6)}, "ingest")
    repo.commit({HEALTH: health("1.0", "11-14", 5)}, "main moves the date", branch="main")
    repo.merge("main", keep={HEALTH: health("1.0", "11-14", 6)})
    bare = clone(repo, tmp_path / "bare", "--bare", "--filter=blob:none")
    assert bare.check()[0] == 0  # the clone fetches the three versions on demand
    bare = clone(repo, tmp_path / "bare2", "--bare", "--filter=blob:none")
    shutil.rmtree(repo.root)
    code, out = bare.check()
    assert code == 2 and "cat-file blob failed" in out, out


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
