"""Execute proposal steps in disposable repositories, without a remote or credentials."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/sync-artifacts.yml"


def step(name):
    steps = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]["propose"]["steps"]
    return next(step for step in steps if step["name"] == name)


def git(root, *args):
    env = {**os.environ, "GIT_AUTHOR_NAME": "Fixture", "GIT_AUTHOR_EMAIL": "fixture@example.test",
           "GIT_COMMITTER_NAME": "Fixture", "GIT_COMMITTER_EMAIL": "fixture@example.test"}
    return subprocess.run(["git", *args], cwd=root, env=env, text=True, capture_output=True, check=True).stdout.strip()


def commit(root, *messages):
    git(root, "commit", "--allow-empty", "--no-gpg-sign", *(arg for msg in messages for arg in ("-m", msg)))


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-b", "main")
    (tmp_path / "pyproject.toml").write_text('version = "3.4.5"\n')
    git(tmp_path, "add", "pyproject.toml")
    commit(tmp_path, "feat!: already released")
    git(tmp_path, "tag", "v3.4.5")
    return tmp_path


def runStep(name, root, **env):
    return subprocess.run(["bash", "-e", "-c", step(name)["run"]], cwd=root, text=True,
                          capture_output=True, env={**os.environ, **env})


@pytest.mark.parametrize(("messages", "bump", "channel"), [
    ([('fix: fix edge case',)], "patch", "canary"),
    ([("feat(area): add capability",)], "minor", "beta"),
    ([("feat: add capability",), ("fix(api)!: remove old API",)], "major", "production"),
    ([("feat: add capability",), ("fix: update API", "BREAKING CHANGE: old endpoint removed")],
     "major", "production"),
])
def test_release_classifies_merged_commits_and_reports_range(repo, messages, bump, channel):
    git(repo, "switch", "-c", "work")
    for msg in messages:
        commit(repo, *msg)
    git(repo, "switch", "main")
    # An unrelated higher-version tag off the release range must never be used.
    git(repo, "switch", "-c", "unrelated")
    commit(repo, "feat!: unrelated experiment")
    git(repo, "tag", "v9.9.9")
    git(repo, "switch", "main")
    git(repo, "merge", "--no-ff", "work", "-m", "Merge integration")
    env, summary = repo / "env", repo / "summary"
    result = runStep("Classify the unreleased commit range", repo,
                     GITHUB_ENV=str(env), GITHUB_STEP_SUMMARY=str(summary))
    assert result.returncode == 0, result.stderr
    assert env.read_text().splitlines() == [f"GAIA_BUMP={bump}", f"GAIA_CHANNEL={channel}"]
    report = summary.read_text()
    assert "v3.4.5..HEAD" in report
    assert "Merge integration" in report
    assert all(msg[0] in report for msg in messages)
    assert "already released" not in report and "unrelated experiment" not in report


@pytest.mark.parametrize("case", ["missing", "off-branch", "empty"])
def test_release_refuses_an_unprovable_or_empty_release_range(repo, case):
    if case != "empty":
        git(repo, "tag", "-d", "v3.4.5")
        if case == "off-branch":
            git(repo, "switch", "-c", "unrelated")
            commit(repo, "fix: prepare on unrelated branch")
            git(repo, "tag", "v3.4.5")
            git(repo, "switch", "main")
        commit(repo, "feat: unreleased")
    env = repo / "env"
    result = runStep("Classify the unreleased commit range", repo,
                     GITHUB_ENV=str(env), GITHUB_STEP_SUMMARY=str(repo / "summary"))
    assert result.returncode != 0
    assert "::error::" in result.stdout
    assert not env.exists()


@pytest.mark.parametrize(("pat", "code", "credential", "level", "reason"), [
    ("", 9, "GITHUB_TOKEN", "warning", "is unset"),
    ("fixture-value", 9, "GITHUB_TOKEN", "error", "validation failed (gh exit 9)"),
    ("fixture-value", 0, "RELEASE_PAT", None, "validated RELEASE_PAT"),
])
def test_release_fallback_reports_the_reason_but_not_response(tmp_path, pat, code, credential, level, reason):
    gh = tmp_path / "gh"
    gh.write_text(f"#!{shutil.which('bash')}\n"
                  'echo called > "$MARKER"\necho "$GH_TOKEN"\necho "raw-probe-error" >&2\nexit "$PROBE_EXIT"\n')
    gh.chmod(0o700)
    env, summary, marker = (tmp_path / name for name in ("env", "summary", "invoked"))
    result = runStep("Validate Token for Branch and PR Creation", tmp_path,
                     GITHUB_ENV=str(env), GITHUB_STEP_SUMMARY=str(summary), RELEASE_PAT=pat,
                     PATH=f"{tmp_path}:{os.environ['PATH']}", MARKER=str(marker), PROBE_EXIT=str(code))
    assert result.returncode == 0
    assert env.read_text().strip() == f"AUTH_TOKEN_NAME={credential}"
    assert marker.exists() == bool(pat)
    assert reason in summary.read_text()
    if level:
        assert f"::{level} title=" in result.stdout
        assert "PR checks may need maintainer approval" in summary.read_text()
    combined = result.stdout + result.stderr + summary.read_text() + env.read_text()
    assert "fixture-value" not in combined and "raw-probe-error" not in combined


def writeFiles(repo, paths):
    for path in paths:
        target = repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("fixture\n")


def test_release_stages_only_allowlisted_outputs_including_deletions(repo):
    deleted = "docs/api/v1/skills/example/retired.json"
    excludedDeletion = "docs/api/v1/trending/history/retired.json"
    prior = "docs/named/index.html"
    writeFiles(repo, [deleted, excludedDeletion, prior])
    git(repo, "add", "--", deleted, excludedDeletion, prior)
    commit(repo, "test: fixture baseline")
    (repo / deleted).unlink()
    (repo / excludedDeletion).unlink()
    (repo / prior).write_text("rendered\n")
    included = {
        "docs/api/v1/skills/example/new.json", "docs/api/v1/leaderboard.json",
        "docs/graph/ledger/data.json", "docs/u/example/index.html", "docs/graph/arbor/skill-index.json",
        "registry/arbor/runtime/example.json", "skill-trees/example/skill-tree.md",
    }
    excluded = {
        "docs/api/v1/trending/7d.json", "docs/badges/_assets/example/new.svg", "docs/og/example/new.svg",
        "docs/experiments/ml-graph-viz/layouts_3d.json", "docs/okf/index.json", "docs/okf/skills/basic/name.md",
        "docs/api/v1/reports/unrelated.json", "docs/new-source.html", "registry/nodes/basic/example.json",
        "skill-trees/example/skill-tree.json", "pyproject.toml", "unrelated.txt",
    }
    writeFiles(repo, included | excluded)
    assert step("Stage release artifacts")["run"] == "python scripts/stage_release_artifacts.py"
    subprocess.run([sys.executable, ROOT / "scripts/stage_release_artifacts.py"], cwd=repo, check=True)
    staged = set(git(repo, "diff", "--cached", "--name-only", "--no-renames").splitlines())
    assert staged == included | {deleted, prior}


def test_release_staging_refuses_a_dirty_index(repo):
    writeFiles(repo, ["unrelated.txt", "docs/graph/gaia.json"])
    git(repo, "add", "unrelated.txt")
    result = subprocess.run([sys.executable, ROOT / "scripts/stage_release_artifacts.py"], cwd=repo,
                            capture_output=True, text=True)
    assert result.returncode == 1
    assert "pre-existing staged changes" in result.stderr
    assert git(repo, "diff", "--cached", "--name-only") == "unrelated.txt"
