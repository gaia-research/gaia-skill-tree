"""Issue #2175: provenance never authorizes; only a trusted, SHA-bound grant does.

All logins, SHAs and timestamps are synthetic.
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.pr_merge_authorization import DEFAULTPROTECTEDPATHS, evaluate

ROOT = Path(__file__).resolve().parents[1]
HEAD = "a" * 40
OLDHEAD = "b" * 40
APPROVER = "fixture-founder"
OUTSIDER = "fixture-contributor"

POLICY = {
    "authorizedApprovers": [APPROVER],
    "allowedBaseBranches": ["main"],
    "maxChangedFiles": 20,
    "protectedPaths": list(DEFAULTPROTECTEDPATHS),
}


def review(who: str, state: str, sha: str, when: str) -> dict:
    return {"user": {"login": who}, "state": state, "commit_id": sha, "submitted_at": when}


def comment(who: str, body: str, when: str) -> dict:
    return {"user": {"login": who}, "body": body, "created_at": when}


def snapshot(**overrides) -> dict:
    snap = {
        "pullRequest": {
            "state": "open",
            "isDraft": False,
            "headSha": HEAD,
            "headRepo": "gaia-research/gaia-skill-tree",
            "baseRepo": "gaia-research/gaia-skill-tree",
            "baseRef": "main",
            "changedFiles": 2,
            # Provenance markers are present on purpose: they must not matter.
            "body": "https://chatgpt.com/codex/tasks/fixture https://jules.google.com/task/fixture",
            "labels": ["auto-merge", "codex", "jules", "skip-scope-check"],
        },
        "files": ["tests/test_example.py", "README.md"],
        "baseRules": [{"type": "pull_request"}, {"type": "required_status_checks"}],
        "reviews": [],
        "comments": [comment(APPROVER, f"/merge-authorize {HEAD}", "2026-11-27T10:00:00Z")],
    }
    for key, value in overrides.items():
        if key in snap["pullRequest"]:
            snap["pullRequest"][key] = value
        else:
            snap[key] = value
    return snap


def test_positive_trusted_comment_grant_on_head_sha():
    decision = evaluate(snapshot(), POLICY)
    assert decision.authorized, decision.reasons
    assert decision.approvedBy == [APPROVER]
    assert decision.headSha == HEAD


def test_positive_trusted_review_on_head_sha():
    decision = evaluate(snapshot(comments=[], reviews=[review(APPROVER, "APPROVED", HEAD, "2026-11-27T10:00:00Z")]), POLICY)
    assert decision.authorized, decision.reasons


def test_provenance_body_signature_and_labels_alone_never_authorize():
    decision = evaluate(snapshot(comments=[]), POLICY)
    assert not decision.authorized
    assert any("no current authorization" in r for r in decision.reasons)


def test_untrusted_account_cannot_grant():
    snap = snapshot(comments=[comment(OUTSIDER, f"/merge-authorize {HEAD}", "2026-11-27T10:00:00Z")],
                    reviews=[review(OUTSIDER, "APPROVED", HEAD, "2026-11-27T10:00:00Z")])
    assert not evaluate(snap, POLICY).authorized


def test_grant_text_quoted_by_untrusted_content_does_not_count():
    # PR body / outsider comments that *contain* the command are content, not a grant.
    snap = snapshot(comments=[comment(OUTSIDER, f"> {APPROVER} said:\n/merge-authorize {HEAD}", "2026-11-27T10:00:00Z")],
                    body=f"/merge-authorize {HEAD}")
    assert not evaluate(snap, POLICY).authorized


def test_stale_approval_after_head_sha_change():
    snap = snapshot(comments=[comment(APPROVER, f"/merge-authorize {OLDHEAD}", "2026-11-27T10:00:00Z")],
                    reviews=[review(APPROVER, "APPROVED", OLDHEAD, "2026-11-27T10:00:00Z")])
    decision = evaluate(snap, POLICY)
    assert not decision.authorized
    assert any("stale" in n for n in decision.notes)


def test_head_sha_changed_between_evaluations():
    decision = evaluate(snapshot(), POLICY, expectHead=OLDHEAD)
    assert not decision.authorized
    assert any("head SHA changed" in r for r in decision.reasons)


@pytest.mark.parametrize("withdrawal", [
    comment(APPROVER, "/merge-revoke", "2026-11-27T11:00:00Z"),
    review(APPROVER, "CHANGES_REQUESTED", HEAD, "2026-11-27T11:00:00Z"),
    review(APPROVER, "DISMISSED", HEAD, "2026-11-27T11:00:00Z"),
])
def test_withdrawn_grant(withdrawal):
    snap = snapshot()
    key = "comments" if "body" in withdrawal else "reviews"
    snap[key] = snap[key] + [withdrawal]
    decision = evaluate(snap, POLICY)
    assert not decision.authorized
    assert any("withdrawn" in n for n in decision.notes)


def test_regrant_after_revoke_counts_when_latest():
    snap = snapshot()
    snap["comments"] += [comment(APPROVER, "/merge-revoke", "2026-11-27T11:00:00Z"),
                         comment(APPROVER, f"/merge-authorize {HEAD}", "2026-11-27T12:00:00Z")]
    assert evaluate(snap, POLICY).authorized


def test_withdrawn_authority_approver_removed_from_policy():
    policy = {**POLICY, "authorizedApprovers": ["someone-else"]}
    assert not evaluate(snapshot(), policy).authorized


def test_empty_approver_list_fails_closed():
    decision = evaluate(snapshot(), {**POLICY, "authorizedApprovers": []})
    assert not decision.authorized
    assert any("policy list is empty" in r for r in decision.reasons)


@pytest.mark.parametrize("rules", [None, [], [{"type": "deletion"}], "unknown"])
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
    "package.json",
    "SECURITY.md",
    "CLAUDE.md",
])
def test_protected_surfaces_never_land(path):
    snap = snapshot(files=["tests/test_example.py", path], changedFiles=2)
    decision = evaluate(snap, POLICY)
    assert not decision.authorized
    assert any("protected" in r for r in decision.reasons)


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
])
def test_pr_shape_problems_fail_closed(overrides):
    assert not evaluate(snapshot(**overrides), POLICY).authorized


@pytest.mark.parametrize("policy", [None, {}, {"authorizedApprovers": "fixture-founder"}, {**POLICY, "maxChangedFiles": 0}])
def test_malformed_policy_fails_closed(policy):
    assert not evaluate(snapshot(), policy).authorized


def test_unreadable_reviews_or_comments_fail_closed():
    assert not evaluate(snapshot(comments=None), POLICY).authorized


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


def test_checked_in_policy_is_fail_closed():
    policy = json.loads((ROOT / ".github" / "merge-authorization.json").read_text(encoding="utf-8"))
    assert policy["authorizedApprovers"] == []
    assert not evaluate(snapshot(), policy).authorized
    # Same protected list as the code default (the policy can only widen it).
    assert set(DEFAULTPROTECTEDPATHS) <= set(policy["protectedPaths"])
