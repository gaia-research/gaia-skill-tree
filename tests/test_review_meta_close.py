"""Regressions for scripts/review_meta_close.py (#2499 allowlist + mid-merge leak
check, #2500 trending guard). Every case runs against a throwaway git repo."""
import argparse
import importlib.util
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "review_meta_close.py"


TRACKED_SEED = (
    "docs/api/v1/skills/x.json",
    "docs/api/v1/trending/history/d.json",
    "docs/u/h/index.html",
    "skill-trees/h/skill-tree.md",
    "registry/arbor/edges.json",
    "registry/arbor/profiles/p.json",
    "registry/arbor/runtime/r.json",
    "docs/tree.md",
    "docs/about.html",
    "docs/index.html",
    "README.md",
    "docs/graph/arbor/skill-index.json",
    "docs/graph/ledger/data.json",
    "docs/experiments/ml-graph-viz/layouts_3d.json",
    "docs/badges/registry.json",
    "docs/badges/_assets/h/a.svg",
    "docs/badges/_assets/other/a.svg",
    "docs/og/h/card.svg",
)


def loadModule():
    spec = importlib.util.spec_from_file_location("reviewMetaCloseUnderTest", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def git(root, *args):
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
        cwd=root, text=True, capture_output=True, check=True,
    ).stdout


def write(root, rel, text):
    path = Path(root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def commit(root, message):
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    write(root, "registry/named/x/a.md", "one\n")
    write(root, "docs/api/v1/trending/snapshot.json", "main-v1\n")
    write(root, "docs/okf/index.json", "okf-v1\n")
    # Seed tracked files so later edits show as per-file changes (git status
    # collapses wholly untracked directories into one entry).
    for rel in TRACKED_SEED:
        write(root, rel, "old\n")
    commit(root, "base")
    git(root, "update-ref", "refs/remotes/origin/main", "main")
    git(root, "checkout", "-q", "-b", "review/meta/demo")
    write(root, "registry/named/x/a.md", "two\n")
    commit(root, "pr change")
    module = loadModule()
    monkeypatch.setattr(module, "REPO_ROOT", root)
    return root, module


def advanceMain(root, files, message="main moves"):
    git(root, "checkout", "-q", "main")
    for rel, text in files.items():
        write(root, rel, text)
    commit(root, message)
    git(root, "update-ref", "refs/remotes/origin/main", "main")
    git(root, "checkout", "-q", "review/meta/demo")


def checkArgs(base="origin/main", allowTrending=False, allowRollback=False):
    return argparse.Namespace(base=base, allowTrending=allowTrending, allowRollback=allowRollback)


def stageArgs(contributor=None, base="origin/main", apply=False):
    return argparse.Namespace(base=base, contributor=contributor, apply=apply)


def runCheck(module, capsys, **kw):
    code = module.cmd_check(checkArgs(**kw))
    return code, capsys.readouterr().out


# ---- #2499 (b): mid-merge leak check ---------------------------------------

def test_midMergeIncomingHandoverIsNotALeak(repo, capsys):
    root, module = repo
    advanceMain(root, {"founder/handovers/note.md": "main's note\n"})
    git(root, "merge", "--no-commit", "--no-ff", "origin/main")
    assert (root / "founder/handovers/note.md").exists()
    code, out = runCheck(module, capsys)
    assert code == 0, out
    assert "CHECK: CLEAN" in out
    git(root, "commit", "-q", "-m", "merge")
    code, out = runCheck(module, capsys)
    assert code == 0, out


def test_prAddedHandoverStillFailsInAndOutOfMerge(repo, capsys):
    root, module = repo
    write(root, "founder/handovers/x.md", "pr leak\n")
    commit(root, "oops")
    code, out = runCheck(module, capsys)
    assert code == 1 and "founder/handovers/x.md" in out
    advanceMain(root, {"founder/handovers/note.md": "main's note\n"})
    git(root, "merge", "--no-commit", "--no-ff", "origin/main")
    code, out = runCheck(module, capsys)
    assert code == 1
    assert "founder/handovers/x.md" in out
    assert "founder/handovers/note.md" not in out


def test_stagedPrLeakFailsMidMerge(repo, capsys):
    root, module = repo
    advanceMain(root, {"registry/named/x/b.md": "b\n"})
    git(root, "merge", "--no-commit", "--no-ff", "origin/main")
    write(root, "founder/handovers/staged.md", "leak\n")
    git(root, "add", "founder/handovers/staged.md")
    code, out = runCheck(module, capsys)
    assert code == 1 and "founder/handovers/staged.md" in out


@pytest.mark.parametrize("rel", [".venv/lib/x.py", ".claude/workflows/w.yml"])
def test_otherLeaksStillFail(repo, capsys, rel):
    root, module = repo
    write(root, rel, "x\n")
    git(root, "add", "-f", rel)
    git(root, "commit", "-q", "-m", "leak")
    code, out = runCheck(module, capsys)
    assert code == 1 and rel in out


# ---- #2499 (a): stage allowlist ---------------------------------------------

def test_stageAllowlistCoversCurationArtifacts(repo, capsys):
    root, module = repo
    wanted = [
        "docs/api/v1/skills/x.json",
        "docs/u/h/index.html",
        "skill-trees/h/skill-tree.md",
        "registry/arbor/edges.json",
        "registry/arbor/profiles/p.json",
        "registry/arbor/runtime/r.json",
        "docs/tree.md",
        "docs/about.html",
        "docs/index.html",
        "README.md",
        "docs/graph/arbor/skill-index.json",
        "docs/graph/ledger/data.json",
    ]
    for rel in wanted:
        write(root, rel, "new\n")
    code = module.cmd_stage(stageArgs(contributor="h"))
    out = capsys.readouterr().out
    assert code == 0
    for rel in wanted:
        assert f"  + {rel}" in out, rel


def test_stageNeedsContributorForPerUserPagesAndSkipsWarnOnly(repo, capsys):
    root, module = repo
    for rel in ("docs/u/h/index.html", "skill-trees/h/skill-tree.md",
                "docs/api/v1/trending/snapshot.json", "docs/api/v1/trending/history/d.json",
                "docs/okf/index.json", "docs/experiments/ml-graph-viz/layouts_3d.json"):
        write(root, rel, "changed\n")
    module.cmd_stage(stageArgs())
    out = capsys.readouterr().out
    for rel in ("docs/u/h/index.html", "skill-trees/h/skill-tree.md"):
        assert f"  - {rel}" in out
    for rel in ("docs/api/v1/trending/snapshot.json", "docs/okf/index.json",
                "docs/experiments/ml-graph-viz/layouts_3d.json"):
        assert f"  + {rel}" not in out


def test_stageBadgeBehaviourUnchanged(repo, capsys):
    root, module = repo
    for rel in ("docs/badges/registry.json", "docs/badges/_assets/h/a.svg",
                "docs/badges/_assets/other/a.svg", "docs/og/h/card.svg"):
        write(root, rel, "b\n")
    module.cmd_stage(stageArgs(contributor="h"))
    out = capsys.readouterr().out
    for rel in ("docs/badges/registry.json", "docs/badges/_assets/h/a.svg", "docs/og/h/card.svg"):
        assert f"  + {rel}" in out
    assert "  + docs/badges/_assets/other/a.svg" not in out


def test_stageApplyStagesOnlyAllowlisted(repo, capsys):
    root, module = repo
    write(root, "docs/api/v1/skills/x.json", "new\n")
    write(root, "docs/api/v1/trending/snapshot.json", "main-v2\n")
    module.cmd_stage(stageArgs(apply=True))
    staged = git(root, "diff", "--cached", "--name-only").split()
    assert staged == ["docs/api/v1/skills/x.json"]


# ---- #2500: trending guard --------------------------------------------------

def test_unchangedTrendingPasses(repo, capsys):
    root, module = repo
    code, out = runCheck(module, capsys)
    assert code == 0 and "trending" not in out


@pytest.mark.parametrize("mutate", ["modify", "delete", "add"])
def test_branchTrendingChangeFails(repo, capsys, mutate):
    root, module = repo
    if mutate == "modify":
        write(root, "docs/api/v1/trending/snapshot.json", "branch-copy\n")
        name = "snapshot.json"
    elif mutate == "delete":
        (root / "docs/api/v1/trending/snapshot.json").unlink()
        name = "snapshot.json"
    else:
        write(root, "docs/api/v1/trending/history/2026-10-07.json", "old\n")
        name = "2026-10-07.json"
    commit(root, "trending")
    code, out = runCheck(module, capsys)
    assert code == 1
    assert name in out and "git restore --source=origin/main" in out
    code, out = runCheck(module, capsys, allowTrending=True)
    assert code == 0, out


def test_mergeRevertingMainTrendingIsCaughtThenRepaired(repo, capsys):
    root, module = repo
    advanceMain(root, {"docs/api/v1/trending/snapshot.json": "main-v2\n"})
    git(root, "merge", "--no-commit", "--no-ff", "-X", "ours", "origin/main")
    write(root, "docs/api/v1/trending/snapshot.json", "main-v1\n")
    git(root, "add", "docs/api/v1/trending/snapshot.json")
    code, out = runCheck(module, capsys)
    assert code == 1 and "snapshot.json" in out
    git(root, "restore", "--source=origin/main", "--staged", "--worktree", "--",
        "docs/api/v1/trending")
    code, out = runCheck(module, capsys)
    assert code == 0, out
    git(root, "commit", "-q", "-m", "merge")
    code, out = runCheck(module, capsys)
    assert code == 0, out


def test_otherWarnOnlyPathsWarnWithoutFailing(repo, capsys):
    root, module = repo
    write(root, "docs/okf/index.json", "okf-v2\n")
    write(root, "docs/badges/registry.json", "stage-handled\n")
    commit(root, "okf")
    code, out = runCheck(module, capsys)
    assert code == 0, out
    assert "WARN" in out and "docs/okf/index.json" in out
    assert "docs/badges/registry.json" not in out


# ---- #2500 step 2: the CI rules run locally, also before the merge is committed ---

CARD = "docs/og/h/card.svg"


def test_midMergeStaleCardIsCaughtThenRepaired(repo, capsys):
    root, module = repo
    advanceMain(root, {CARD: "main's new card\n", "docs/og/new/card.svg": "added by main\n"})
    git(root, "merge", "--no-commit", "--no-ff", "origin/main")
    git(root, "restore", "--source=HEAD", "--staged", "--worktree", "--", "docs/og")
    code, out = runCheck(module, capsys)
    assert code == 1, out
    assert CARD in out and "docs/og/new/card.svg" in out
    assert "fix: git restore --source=origin/main --staged --worktree --" in out
    assert runCheck(module, capsys, allowRollback=True)[0] == 0
    git(root, "restore", "--source=origin/main", "--staged", "--worktree", "--", "docs/og")
    assert runCheck(module, capsys)[0] == 0
    git(root, "commit", "-q", "-m", "merge")
    assert runCheck(module, capsys)[0] == 0


def test_allowTrendingStillRefusesAStaleSnapshot(repo, capsys):
    """--allow-trending is for new release data, not for putting an old copy back."""
    root, module = repo
    advanceMain(root, {"docs/api/v1/trending/snapshot.json": "main-v2\n"})
    git(root, "merge", "--no-ff", "-m", "merge", "origin/main")
    write(root, "docs/api/v1/trending/snapshot.json", "main-v1\n")
    commit(root, "stale")
    code, out = runCheck(module, capsys, allowTrending=True)
    assert code == 1 and "snapshot.json" in out, out


def test_checkFailsClosedWithoutTheBase(repo, capsys):
    root, module = repo
    code, out = runCheck(module, capsys, base="origin/gone")
    assert code == 1 and "cannot check generated files against origin/gone" in out


def test_restoringMainsTrendingOnABranchBehindMainPasses(repo, capsys):
    """The printed fix, committed on its own, without merging main."""
    root, module = repo
    write(root, "docs/api/v1/trending/snapshot.json", "branch-copy\n")
    commit(root, "trending")
    advanceMain(root, {"docs/api/v1/trending/snapshot.json": "main-v2\n"})
    code, out = runCheck(module, capsys)
    assert code == 1, out
    git(root, "restore", "--source=origin/main", "--staged", "--worktree", "--", "docs/api/v1/trending")
    assert runCheck(module, capsys)[0] == 0
    git(root, "commit", "-q", "-m", "restore")
    code, out = runCheck(module, capsys)
    assert code == 0, out


def test_mainsTrendingIsFineOnAnOlderIntegrationBase(repo, capsys):
    root, module = repo
    git(root, "update-ref", "refs/remotes/origin/dev", "main")
    advanceMain(root, {"docs/api/v1/trending/snapshot.json": "main-v2\n"})
    git(root, "merge", "--no-ff", "-m", "merge", "origin/main")
    code, out = runCheck(module, capsys, base="origin/dev")
    assert code == 0, out
    write(root, "docs/api/v1/trending/snapshot.json", "own build\n")
    commit(root, "trending")
    code, out = runCheck(module, capsys, base="origin/dev")
    assert code == 1 and "snapshot.json" in out, out


def test_apiFileLeftToTheDocsCheckIsNotedNotFailed(repo, capsys):
    """The branch changed registry/, so `gaia dev docs --check` judges the Origin flag."""
    root, module = repo
    rel = "docs/api/v1/skills/x/a.json"
    advanceMain(root, {rel: '{"origin": false, "trustMagnitude": 5}\n'})
    advanceMain(root, {rel: '{"origin": true, "trustMagnitude": 5}\n'})
    git(root, "merge", "--no-ff", "-m", "merge", "origin/main")
    write(root, rel, '{"origin": false, "trustMagnitude": 5}\n')
    git(root, "add", rel)
    code, out = runCheck(module, capsys)
    assert code == 0, out
    assert "NOTE: 1 API file(s) go back to an old state" in out and rel in out
