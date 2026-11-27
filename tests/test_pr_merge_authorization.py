"""Issue #2175: provenance never authorizes; only the default-branch policy does.

Founder ruling 2026-11-27: there are no approvers and no grant commands.

All logins, SHAs and timestamps are synthetic.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.pr_merge_authorization import DEFAULTPROTECTEDPATHS, buildSnapshot, evaluate

ROOT = Path(__file__).resolve().parents[1]
HEAD = "a" * 40
OLDHEAD = "b" * 40
BASE = "c" * 40
POLICY = {
    "allowedBaseBranches": ["main"],
    "maxChangedFiles": 20,
    "unattendedPaths": ["tests/test_*.py", "tests/**/test_*.py"],
    "protectedPaths": list(DEFAULTPROTECTEDPATHS),
}


def snapshot(**overrides) -> dict:
    snap = {
        "pullRequest": {
            "state": "open",
            "isDraft": False,
            "headSha": HEAD,
            "baseSha": BASE,
            "headRepo": "gaia-research/gaia-skill-tree",
            "baseRepo": "gaia-research/gaia-skill-tree",
            "baseRef": "main",
            "changedFiles": 2,
            # Provenance markers are present on purpose: they must not matter.
            "author": "fixture-author",
            "body": "https://chatgpt.com/codex/tasks/fixture https://jules.google.com/task/fixture",
            "labels": ["auto-merge", "codex", "jules", "skip-scope-check"],
        },
        "files": ["tests/test_example.py", "tests/sub/test_other.py"],
        "previousFiles": [],
        "baseRules": [{"type": "pull_request"}, {"type": "required_status_checks"}],
    }
    for key, value in overrides.items():
        if key in snap["pullRequest"]:
            snap["pullRequest"][key] = value
        else:
            snap[key] = value
    # A consistent snapshot: the diff and the second metadata read match the
    # PR identity, unless a test overrides them explicitly.
    pr = snap["pullRequest"]
    snap.setdefault("diffRange", {"baseSha": pr["baseSha"], "headSha": pr["headSha"]})
    snap.setdefault("recheck", {"headSha": pr["headSha"], "baseSha": pr["baseSha"], "baseRef": pr["baseRef"]})
    return snap


def pages(items) -> str:
    return json.dumps([items])  # --paginate --slurp shape


def prDump(files: int, head: str = HEAD, baseRef: str = "main") -> str:
    return json.dumps({
        "state": "open", "draft": False, "changed_files": files, "user": {"login": "fixture-author"},
        "head": {"sha": head, "repo": {"full_name": "o/r"}},
        "base": {"ref": baseRef, "sha": BASE, "repo": {"full_name": "o/r"}}})


def compareDump(files: list[dict], head: str = HEAD, total: int | None = None) -> str:
    commits = [{"sha": "d" * 40}, {"sha": head}]
    return json.dumps({"base_commit": {"sha": BASE}, "total_commits": len(commits) if total is None else total,
                       "commits": commits, "files": files})


def writeDumps(path: Path, files: list[dict]) -> None:
    # Workflow order: pr.json, compare.json (base.sha...head.sha), pr-after.json.
    (path / "pr.json").write_text(prDump(len(files)))
    (path / "compare.json").write_text(compareDump(files))
    (path / "pr-after.json").write_text(prDump(len(files)))
    (path / "rules.json").write_text(pages([{"type": "pull_request"}, {"type": "required_status_checks"}]))


def test_policy_allowlisted_change_lands():
    decision = evaluate(snapshot(), POLICY)
    assert decision.authorized, decision.reasons
    assert decision.headSha == HEAD


def test_provenance_never_widens_the_allowlist():
    # Bot labels and body signatures are present in every snapshot; a
    # non-allowlisted path is still refused.
    decision = evaluate(snapshot(files=["README.md"], changedFiles=1), POLICY)
    assert not decision.authorized


def test_head_sha_changed_between_evaluations():
    decision = evaluate(snapshot(), POLICY, expectHead=OLDHEAD)
    assert not decision.authorized
    assert any("head SHA changed" in r for r in decision.reasons)


def test_base_branch_change_between_evaluations_is_refused():
    # PR #2539 review finding 3: the final check re-verifies the base.
    assert evaluate(snapshot(), POLICY, expectHead=HEAD, expectBase="main").authorized
    policy = {**POLICY, "allowedBaseBranches": ["main", "release"]}
    decision = evaluate(snapshot(baseRef="release"), policy, expectHead=HEAD, expectBase="main")
    assert not decision.authorized
    assert any("base branch changed" in r for r in decision.reasons)


def test_build_snapshot_from_raw_api_dumps(tmp_path):
    writeDumps(tmp_path, [{"filename": "tests/test_new.py", "status": "renamed", "previous_filename": "registry/old.json"}])
    snap = buildSnapshot(tmp_path)
    assert snap["files"] == ["tests/test_new.py"] and snap["previousFiles"] == ["registry/old.json"]
    assert not evaluate(snap, POLICY).authorized  # the rename source is protected
    writeDumps(tmp_path, [{"filename": "tests/test_new.py", "status": "added"}])
    assert evaluate(buildSnapshot(tmp_path), POLICY).authorized
    (tmp_path / "rules.json").write_text("")  # failed read
    assert not evaluate(buildSnapshot(tmp_path), POLICY).authorized


@pytest.mark.parametrize("status", ["renamed", "copied"])
def test_rename_entry_without_its_source_fails_closed(tmp_path, status):
    # PR #2539 review finding 6.
    writeDumps(tmp_path, [{"filename": "tests/test_new.py", "status": status}])
    snap = buildSnapshot(tmp_path)
    assert snap["previousFiles"] is None
    decision = evaluate(snap, POLICY)
    assert not decision.authorized
    assert any("renamed-file sources" in r for r in decision.reasons)
    # With the source present (and allowlisted) the same entry is fine.
    writeDumps(tmp_path, [{"filename": "tests/test_new.py", "status": status, "previous_filename": "tests/test_old.py"}])
    assert evaluate(buildSnapshot(tmp_path), POLICY).authorized


def test_github_folder_is_always_protected():
    assert ".github/**" in DEFAULTPROTECTEDPATHS
    policy = {**POLICY, "protectedPaths": [], "unattendedPaths": ["**"]}
    snap = snapshot(files=[".github/workflows/auto-merge-small-prs.yml"], changedFiles=1)
    assert not evaluate(snap, policy).authorized


@pytest.mark.parametrize("rules", [None, [], [{"type": "deletion"}], [{"type": "pull_request"}], "unknown"])
def test_missing_or_insufficient_ruleset_information_fails_closed(rules):
    snap = snapshot()
    if rules is None:
        del snap["baseRules"]
    else:
        snap["baseRules"] = rules
    decision = evaluate(snap, POLICY)
    assert not decision.authorized
    assert any("rule" in r for r in decision.reasons)


@pytest.mark.parametrize("isDraft", [True, None, "false"])
def test_drafts_and_unknown_draft_state_never_land(isDraft):
    assert not evaluate(snapshot(isDraft=isDraft), POLICY).authorized


@pytest.mark.parametrize("path", [
    ".github/workflows/auto-merge-small-prs.yml",
    ".github/merge-authorization.json",
    "registry/nodes/basic/x.json",
    "registry/schema/namedSkill.schema.json",
    "registry/named/someone/skill.md",
    "skill-trees/someone/skill-tree.json",
    "founder/RATIFICATION.md",
    "docs/index.html",
    "docs/graph/gaia.json",
    "src/gaia_cli/authorization.py",
    "scripts/pr_merge_authorization.py",
    "pyproject.toml",
    "packages/cli-npm/package.json",
    "packages/api-client-ts/src/index.ts",
    "package.json",
    "SECURITY.md",
    "CLAUDE.md",
    "registry/CLAUDE.md",
    ".claude/settings.json",
    ".agents/skills/x/SKILL.md",
    ".mcp.json",
    ".githooks/pre-commit",
    "tests/pytest.ini",
    "tests/sub/__init__.py",
    "tests/setup.cfg",
    "worker/wrangler.toml",
    "uv.lock",
    "tests/conftest.py",
])
def test_protected_surfaces_never_land(path):
    snap = snapshot(files=["tests/test_example.py", path], changedFiles=2)
    # Even a policy that allowlists everything cannot open these.
    decision = evaluate(snap, {**POLICY, "unattendedPaths": ["**"]})
    assert not decision.authorized
    assert any("protected" in r for r in decision.reasons)


@pytest.mark.parametrize("path", ["README.md", "newtopdir/file.py", "Makefile", "tests/yaml.py",
                                  "tests/test_dir/yaml.py", "tests/fixtures/a.json"])
def test_paths_outside_the_allowlist_fail_closed(path):
    decision = evaluate(snapshot(files=["tests/test_example.py", path], changedFiles=2), POLICY)
    assert not decision.authorized
    assert any("allowlist" in r for r in decision.reasons)


def test_rename_out_of_a_protected_folder_is_refused():
    # Review finding: only the new name was checked.
    snap = snapshot(files=["tests/meta-guard.yml"], changedFiles=1,
                    previousFiles=[".github/workflows/meta-guard.yml"])
    decision = evaluate(snap, POLICY)
    assert not decision.authorized
    assert any("protected" in r for r in decision.reasons)


def test_missing_rename_sources_fail_closed():
    snap = snapshot()
    del snap["previousFiles"]
    assert not evaluate(snap, POLICY).authorized


def test_policy_cannot_narrow_builtin_protected_paths():
    policy = {**POLICY, "protectedPaths": []}
    snap = snapshot(files=["registry/nodes/basic/x.json"], changedFiles=1)
    assert not evaluate(snap, policy).authorized


@pytest.mark.parametrize("overrides", [
    {"files": None},
    {"files": ["a.py"], "changedFiles": 5},  # truncated listing
    {"files": [], "changedFiles": 0},
    {"files": [f"tests/f{i}.py" for i in range(21)], "changedFiles": 21},
])
def test_file_list_problems_fail_closed(overrides):
    assert not evaluate(snapshot(**overrides), POLICY).authorized


@pytest.mark.parametrize("overrides", [
    {"headRepo": "fork-owner/gaia-skill-tree"},
    {"baseRef": "dev/integration"},
    {"state": "closed"},
    {"headSha": "not-a-sha"},
    {"baseRepo": None},
])
def test_pr_shape_problems_fail_closed(overrides):
    assert not evaluate(snapshot(**overrides), POLICY).authorized


@pytest.mark.parametrize("policy", [None, [], {**POLICY, "maxChangedFiles": 0}, {**POLICY, "unattendedPaths": "tests/**"},
                                    {**POLICY, "allowedBaseBranches": "main"}])
def test_malformed_policy_fails_closed(policy):
    assert not evaluate(snapshot(), policy).authorized


def test_retired_approver_list_is_refused():
    # Founder ruling 2026-11-27: no approvers. A policy still naming them was
    # written for another contract and fails closed.
    decision = evaluate(snapshot(), {**POLICY, "authorizedApprovers": ["fixture-founder"]})
    assert not decision.authorized
    assert any("retired" in r for r in decision.reasons)


def test_empty_allowlist_switches_unattended_landing_off():
    assert not evaluate(snapshot(), {**POLICY, "unattendedPaths": []}).authorized


def test_cli_exit_codes(tmp_path):
    snapPath = tmp_path / "snap.json"
    policyPath = tmp_path / "policy.json"
    policyPath.write_text(json.dumps(POLICY))
    script = ROOT / "scripts" / "pr_merge_authorization.py"

    snapPath.write_text(json.dumps(snapshot()))
    ok = subprocess.run([sys.executable, str(script), "--snapshot", str(snapPath), "--policy", str(policyPath),
                         "--expect-head", HEAD], capture_output=True, text=True)
    assert ok.returncode == 0, ok.stdout
    assert json.loads(ok.stdout)["authorized"] is True

    snapPath.write_text(json.dumps(snapshot(isDraft=True)))
    refused = subprocess.run([sys.executable, str(script), "--snapshot", str(snapPath), "--policy", str(policyPath)],
                             capture_output=True, text=True)
    assert refused.returncode == 1
    assert json.loads(refused.stdout)["authorized"] is False

    snapPath.write_text("{not json")
    broken = subprocess.run([sys.executable, str(script), "--snapshot", str(snapPath), "--policy", str(policyPath)],
                            capture_output=True, text=True)
    assert broken.returncode == 2


def test_checked_in_policy_is_the_narrow_default():
    policy = json.loads((ROOT / ".github" / "merge-authorization.json").read_text(encoding="utf-8"))
    assert "authorizedApprovers" not in policy
    assert policy["allowedBaseBranches"] == ["main"]
    assert evaluate(snapshot(), policy).authorized
    # Same protected list as the code default (the policy can only widen it).
    assert set(DEFAULTPROTECTEDPATHS) <= set(policy["protectedPaths"])
    assert policy["unattendedPaths"] == ["tests/test_*.py", "tests/**/test_*.py"]


def test_checked_in_limit_keeps_the_previous_under_twenty_rule():
    policy = json.loads((ROOT / ".github" / "merge-authorization.json").read_text(encoding="utf-8"))
    files = [f"tests/test_f{i}.py" for i in range(20)]
    assert not evaluate(snapshot(files=files, changedFiles=20), policy).authorized
    assert evaluate(snapshot(files=files[:19], changedFiles=19), policy).authorized


# --- PR #2539 review round 2, finding 1: the file list is bound to the head ---

ALLOWED = [{"filename": "tests/test_new.py", "status": "added"}]


def test_head_change_between_file_list_and_metadata_reads_is_refused(tmp_path):
    # The diff was read for HEAD, but a push landed before the second metadata
    # read: the allowlisted list may belong to a different head. Refuse.
    writeDumps(tmp_path, ALLOWED)
    assert evaluate(buildSnapshot(tmp_path), POLICY).authorized
    (tmp_path / "pr-after.json").write_text(prDump(1, head=OLDHEAD))
    decision = evaluate(buildSnapshot(tmp_path), POLICY)
    assert not decision.authorized
    assert any("changed while the snapshot was taken" in r for r in decision.reasons)


def test_retarget_during_the_snapshot_is_refused(tmp_path):
    writeDumps(tmp_path, ALLOWED)
    (tmp_path / "pr-after.json").write_text(prDump(1, baseRef="dev/other"))
    assert not evaluate(buildSnapshot(tmp_path), POLICY).authorized


def test_file_list_for_another_head_is_refused(tmp_path):
    # Same file count, different head in the diff: the list is not bound.
    writeDumps(tmp_path, ALLOWED)
    (tmp_path / "compare.json").write_text(compareDump(ALLOWED, head=OLDHEAD))
    decision = evaluate(buildSnapshot(tmp_path), POLICY)
    assert not decision.authorized
    assert any("not bound to the evaluated" in r for r in decision.reasons)


@pytest.mark.parametrize("problem", ["missing", "incomplete-commits", "at-cap", "no-base"])
def test_unverifiable_diff_fails_closed(tmp_path, problem):
    writeDumps(tmp_path, ALLOWED)
    if problem == "missing":
        (tmp_path / "compare.json").write_text("")
    elif problem == "incomplete-commits":
        (tmp_path / "compare.json").write_text(compareDump(ALLOWED, total=400))
    elif problem == "at-cap":
        many = [{"filename": f"tests/test_f{i}.py", "status": "added"} for i in range(300)]
        (tmp_path / "pr.json").write_text(prDump(300))
        (tmp_path / "pr-after.json").write_text(prDump(300))
        (tmp_path / "compare.json").write_text(compareDump(many))
    else:
        (tmp_path / "pr.json").write_text(prDump(1).replace(f'"sha": "{BASE}", ', ""))
    assert not evaluate(buildSnapshot(tmp_path), {**POLICY, "maxChangedFiles": 1000}).authorized


def test_missing_recheck_fails_closed():
    snap = snapshot(recheck=None)
    assert not evaluate(snap, POLICY).authorized
