"""scripts/pr_guards.py selects the same guards the six old workflows ran."""

import importlib.util
import os
import pathlib
import subprocess
import sys

import yaml

from gaia_cli.steward import knowledge_contracts as knowledgeContracts

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("prguards", ROOT / "scripts" / "pr_guards.py")
prguards = importlib.util.module_from_spec(spec)
# @dataclass resolves its module through sys.modules, so register before exec.
sys.modules[spec.name] = prguards
spec.loader.exec_module(prguards)


def names(files):
    return {g.name for g in prguards.selectGuards(files)}


def test_glob_star_stops_at_slash_and_doublestar_does_not():
    assert prguards.matches("README.md", ["*.md"])
    assert not prguards.matches("docs/guide.md", ["*.md"])
    assert prguards.matches("docs/app.js", ["docs/**/*.js"])
    assert prguards.matches("docs/js/deep/app.js", ["docs/**/*.js"])
    assert not prguards.matches("docsx/app.js", ["docs/**/*.js"])
    assert prguards.matches("packages/cli-npm/README.md", ["packages/*/README.md"])
    assert not prguards.matches("packages/cli-npm/docs/README.md", ["packages/*/README.md"])


def test_selection_matches_old_workflow_triggers():
    assert names(["src/gaia_cli/main.py"]) == {"taxonomy-authority", "version-stamp"}
    assert names(["CLAUDE.md"]) == {"rank-vocabulary", "lexicon", "evidence-policy"}
    # Scripts can restate trust policy, so evidence-policy watches them all.
    assert names(["docs/js/skill-graph.js"]) == {"html-sink", "taxonomy-authority", "evidence-policy"}
    assert names(["scripts/leaderboard.html"]) == {"taxonomy-authority"}
    assert names(["docs/graph/gaia.json"]) == {"license"}
    assert names(["registry/nodes/x.json"]) == {"rank-vocabulary"}
    assert names(["tests/test_push.py", "skill-trees/a/skill-tree.json"]) == set()


def test_runner_changes_and_unknown_diffs_run_everything():
    everything = {g.name for g in prguards.GUARDS}
    assert names(["scripts/pr_guards.py"]) == everything
    assert names([".github/workflows/pr-guards.yml"]) == everything
    assert {g.name for g in prguards.selectGuards(None)} == everything
    assert {g.name for g in prguards.selectGuards([], runAll=True)} == everything


def test_workflow_paths_equal_union_of_guard_globs():
    # BaseLoader keeps the `on:` key a string instead of YAML 1.1's True.
    workflow = yaml.load((ROOT / ".github/workflows/pr-guards.yml").read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
    for event in ("pull_request", "push"):
        assert set(workflow["on"][event]["paths"]) == prguards.workflowPaths(), event


def test_workflow_defaults_to_read_only_token():
    workflow = yaml.load((ROOT / ".github/workflows/pr-guards.yml").read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
    assert workflow["permissions"] == {"contents": "read"}


def runGuardsStep(tmp_path, env):
    """Run the workflow's "Run guards" script with a stub python that logs its argv."""
    workflow = yaml.load((ROOT / ".github/workflows/pr-guards.yml").read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
    step = next(s for s in workflow["jobs"]["guards"]["steps"] if s.get("name") == "Run guards")
    stubs = tmp_path / "bin"
    stubs.mkdir()
    stub = stubs / "python"
    stub.write_text('#!/bin/sh\necho "$@" >> "$RUNNER_TEMP/python-calls.txt"\n', encoding="utf-8")
    stub.chmod(0o755)
    runner = tmp_path / "runner"
    runner.mkdir()
    fullEnv = {**os.environ, "PATH": f"{stubs}{os.pathsep}{os.environ['PATH']}", "RUNNER_TEMP": str(runner), **env}
    subprocess.run(["bash", "-c", step["run"]], cwd=env["CHECKOUT"], env=fullEnv, check=True)
    return (runner / "python-calls.txt").read_text(encoding="utf-8")


def test_pull_request_fetches_an_event_base_the_shallow_checkout_lacks(tmp_path):
    """#2862: pull_request.base.sha is not always the merge commit's first parent."""
    def git(*args, cwd):
        return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()

    origin = tmp_path / "origin"
    origin.mkdir()
    git("init", "-q", "-b", "main", cwd=origin)
    git("config", "user.email", "ci@example.invalid", cwd=origin)
    git("config", "user.name", "ci", cwd=origin)
    git("config", "uploadpack.allowReachableSHA1InWant", "true", cwd=origin)
    git("config", "commit.gpgsign", "false", cwd=origin)

    def commit(name):
        (origin / name).write_text(name, encoding="utf-8")
        git("add", name, cwd=origin)
        git("commit", "-q", "-m", name, cwd=origin)
        return git("rev-parse", "HEAD", cwd=origin)

    commit("root")
    eventBase = commit("event-base")      # pull_request.base.sha in the payload
    git("checkout", "-q", "-b", "feature", cwd=origin)
    commit("feature")
    git("checkout", "-q", "main", cwd=origin)
    commit("main-moved-on")               # the base branch advanced afterwards
    git("merge", "-q", "--no-ff", "-m", "merge", "feature", cwd=origin)
    git("update-ref", "refs/pull/1/merge", "HEAD", cwd=origin)
    git("reset", "-q", "--hard", "HEAD^1", cwd=origin)

    checkout = tmp_path / "checkout"
    checkout.mkdir()
    git("init", "-q", cwd=checkout)
    git("remote", "add", "origin", origin.as_uri(), cwd=checkout)
    git("fetch", "-q", "--no-tags", "--depth=2", "origin", "+refs/pull/1/merge:refs/remotes/pull/1/merge", cwd=checkout)
    git("checkout", "-q", "refs/remotes/pull/1/merge", cwd=checkout)
    missing = subprocess.run(["git", "cat-file", "-e", f"{eventBase}^{{commit}}"], cwd=checkout)
    assert missing.returncode != 0, "fixture must reproduce the depth-2 checkout without the event base"

    calls = runGuardsStep(tmp_path, {
        "CHECKOUT": str(checkout), "GITHUB_EVENT_NAME": "pull_request",
        "BASE_SHA": eventBase, "BEFORE": "", "DEFAULT_BRANCH": "main",
    })

    git("cat-file", "-e", f"{eventBase}^{{commit}}", cwd=checkout)
    assert "scripts/pr_guards.py --files-from" in calls


def test_every_evidence_policy_surface_selects_the_guard():
    surfaces = (*knowledgeContracts.EVIDENCE_POLICY_SURFACES, *knowledgeContracts.EVIDENCE_POLICY_CLAIM_ONLY_SURFACES)
    unguarded = [surface for surface in surfaces if "evidence-policy" not in names([surface])]
    assert unguarded == []
