"""Regression tests for issue #1816: auto-merge-small-prs.yml could never merge."""

import pathlib

import yaml

WORKFLOW = pathlib.Path(__file__).resolve().parents[1] / ".github" / "workflows" / "auto-merge-small-prs.yml"


def steps():
    doc = yaml.load(WORKFLOW.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
    return {s.get("name"): s for s in doc["jobs"]["auto-merge"]["steps"]}


def test_merge_uses_merge_commit_not_squash():
    # Squash merging is disabled repo-wide; `--squash` always failed silently.
    run = steps()["Merge PR"]["run"]
    assert "--merge" in run
    assert "--squash" not in run
    assert "|| echo" not in run


def test_wait_loop_ignores_its_own_pending_check():
    doc = yaml.load(WORKFLOW.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
    wait = steps()["Wait for checks"]
    assert wait["env"]["SELF_CHECK"] == doc["jobs"]["auto-merge"]["name"]
    assert "select(.name != $self)" in wait["run"]


# --- Issue #2175: provenance never authorizes; SHA-bound, re-evaluated grant ---

WORKFLOWS = WORKFLOW.parent


def workflowText(name: str) -> str:
    return (WORKFLOWS / name).read_text(encoding="utf-8")


def test_gate_and_policy_come_from_the_default_branch():
    checkout = steps()["Checkout default branch gate"]
    assert checkout["with"]["ref"] == "${{ github.event.repository.default_branch }}"
    assert "scripts/pr_merge_authorization.py" in checkout["with"]["sparse-checkout"]
    assert ".github/merge-authorization.json" in checkout["with"]["sparse-checkout"]


def test_authorization_is_evaluated_twice_and_merge_is_sha_pinned():
    check = steps()["Check authorization"]["run"]
    merge = steps()["Merge PR"]["run"]
    assert "scripts/pr_merge_authorization.py" in check
    assert "scripts/pr_merge_authorization.py" in merge
    assert '--expect-head "$AUTHORIZED_SHA"' in merge
    assert '--match-head-commit "$AUTHORIZED_SHA"' in merge
    assert "--api-dir" in check and "--api-dir" in merge
    assert "--argjson" not in check
    assert merge.index("pr_merge_authorization.py") < merge.index("gh pr merge")


def test_drafts_are_never_promoted_and_provenance_is_not_read():
    text = workflowText("auto-merge-small-prs.yml")
    assert "gh pr ready" not in text
    assert "jules\\.google\\.com" not in text and "chatgpt\\.com/codex" not in text
    assert 'grep -qx "auto-merge"' not in text


def test_provenance_labeling_no_longer_adds_auto_merge():
    text = workflowText("auto-label-bot-prs.yml")
    assert "labelsToAdd.push('auto-merge')" not in text


def test_auto_triage_never_merges_from_body_score():
    text = workflowText("auto-triage.yml")
    assert "gh pr merge" not in text
    assert "--squash" not in text


def test_ordinary_comments_cannot_cancel_a_waiting_merge():
    doc = yaml.load(WORKFLOW.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
    group = doc["concurrency"]["group"]
    assert "github.event.comment.id" in group and "github.event.review.id" in group


def test_comment_only_reviews_never_start_a_merging_run():
    doc = yaml.load(WORKFLOW.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
    assert "github.event.review.state != 'commented'" in doc["jobs"]["auto-merge"]["if"]


def test_untrusted_command_comments_cannot_cancel_a_waiting_merge():
    doc = yaml.load(WORKFLOW.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
    assert "author_association" in doc["concurrency"]["group"]


def test_bot_intake_proposals_still_get_routing_labels():
    doc = yaml.load(workflowText("auto-triage.yml"), Loader=yaml.BaseLoader)
    job = doc["jobs"]["route-bot-proposal"]
    assert "is_intake" not in job["if"]
    assert '--add-label "intake"' in job["steps"][0]["run"]
    assert doc["jobs"]["classify"]["env"]["GH_REPO"] == "${{ github.repository }}"


def test_body_is_only_edited_after_the_final_authorization():
    merge = steps()["Merge PR"]["run"]
    assert "[skip-gen]" not in steps()["Wait for checks"]["run"]
    assert merge.index("pr_merge_authorization.py") < merge.index("gh pr edit") < merge.index("gh pr merge")


def test_non_member_events_never_start_a_merging_run():
    doc = yaml.load(WORKFLOW.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
    cond = doc["jobs"]["auto-merge"]["if"]
    assert "github.event.comment.author_association" in cond
    assert "github.event.review.author_association" in cond
