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


# --- Issue #2175: provenance never authorizes; policy-only, re-evaluated ---

WORKFLOWS = WORKFLOW.parent


def workflowText(name: str) -> str:
    return (WORKFLOWS / name).read_text(encoding="utf-8")


def workflowDoc(name: str = "auto-merge-small-prs.yml") -> dict:
    return yaml.load(workflowText(name), Loader=yaml.BaseLoader)


def triggers(doc: dict) -> dict:
    on = doc.get("on", {})
    if isinstance(on, str):
        return {on: {}}
    if isinstance(on, list):
        return {name: {} for name in on}
    return on


def test_gate_and_policy_come_from_the_default_branch():
    checkout = steps()["Checkout default branch gate"]
    assert checkout["with"]["ref"] == "${{ github.event.repository.default_branch }}"
    assert checkout["with"]["persist-credentials"] == "false"
    assert checkout["with"]["sparse-checkout"].strip() == "scripts/pr_merge_authorization.py"
    # PR #2539 review finding 4: the policy is re-read from the default branch
    # through the API on every evaluation, never from a job-start checkout.
    check = steps()["Check authorization"]["run"]
    assert "contents/.github/merge-authorization.json?ref=$DEFAULT_BRANCH" in check
    assert "--policy .github/merge-authorization.json" not in workflowText("auto-merge-small-prs.yml")
    assert '--policy "$RUNNER_TEMP/api-2/policy.json"' in steps()["Merge PR"]["run"]


def test_authorization_is_evaluated_twice_and_merge_is_sha_pinned():
    check = steps()["Check authorization"]["run"]
    merge = steps()["Merge PR"]["run"]
    assert "scripts/pr_merge_authorization.py" in check
    assert "scripts/pr_merge_authorization.py" in merge
    assert '--expect-head "$AUTHORIZED_SHA"' in merge
    assert '--expect-base "$AUTHORIZED_BASE"' in merge
    assert '--match-head-commit "$AUTHORIZED_SHA"' in merge
    assert "--api-dir" in check and "--api-dir" in merge
    assert "--argjson" not in check


def test_nothing_writes_between_the_final_snapshot_and_the_merge():
    # PR #2539 review finding 3: the body edit happens before the final
    # snapshot, and the merge follows the final evaluation directly.
    merge = steps()["Merge PR"]["run"]
    assert "[skip-gen]" not in steps()["Wait for checks"]["run"]
    assert (merge.index("gh pr edit") < merge.index('snapshot "$RUNNER_TEMP/api-2"')
            < merge.index("pr_merge_authorization.py") < merge.index("gh pr merge"))
    between = merge[merge.index("pr_merge_authorization.py"):merge.index("gh pr merge")]
    assert "gh api" not in between and "gh pr edit" not in between


def test_drafts_are_never_promoted_and_provenance_is_not_read():
    text = workflowText("auto-merge-small-prs.yml")
    assert "gh pr ready" not in text
    assert "jules\\.google\\.com" not in text and "chatgpt\\.com/codex" not in text
    assert 'grep -qx "auto-merge"' not in text


def test_no_approver_grant_mechanism_remains():
    # Founder ruling 2026-11-27: no approvers, no /merge-authorize.
    text = workflowText("auto-merge-small-prs.yml")
    assert "/merge-authorize" not in text and "/merge-revoke" not in text
    assert "reviews" not in steps()["Check authorization"]["run"]
    assert "issue_comment" not in triggers(workflowDoc())


def test_provenance_labeling_no_longer_adds_auto_merge():
    text = workflowText("auto-label-bot-prs.yml")
    assert "labelsToAdd.push('auto-merge')" not in text


def test_auto_triage_never_merges_from_body_score():
    text = workflowText("auto-triage.yml")
    assert "gh pr merge" not in text
    assert "--squash" not in text


def test_bot_intake_proposals_still_get_routing_labels():
    doc = workflowDoc("auto-triage.yml")
    job = doc["jobs"]["route-bot-proposal"]
    assert "is_intake" not in job["if"]
    assert '--add-label "intake"' in job["steps"][0]["run"]
    assert doc["jobs"]["classify"]["env"]["GH_REPO"] == "${{ github.repository }}"


def test_every_proposal_is_routed_for_review_without_a_type_rule():
    # Founder answer 2026-12-27 (#1230): no rule for proposals of type `ultimate`.
    jobs = workflowDoc("auto-triage.yml")["jobs"]
    assert set(jobs["classify"]["outputs"]) == {"is_bot", "is_intake"}
    assert jobs["route-bot-proposal"]["if"] == "needs.classify.outputs.is_bot == 'true'"
    assert jobs["route-review"]["if"] == "needs.classify.outputs.is_bot == 'false'"
    run = jobs["route-review"]["steps"][-1]["run"]
    assert '--add-label "human-proposal" --add-label "needs-review"' in run
    assert '--add-label "intake"' in run
    assert "ultimate" not in workflowText("auto-triage.yml")


# --- PR #2539 review finding 1: the merging job's YAML is never the PR's ---


def test_merging_workflow_never_runs_pull_request_yaml():
    doc = workflowDoc()
    on = triggers(doc)
    # pull_request and pull_request_review run the PR's own copy of the file.
    assert set(on) == {"pull_request_target"}
    assert "github.event.pull_request.head.repo.full_name == github.repository" in doc["jobs"]["auto-merge"]["if"]


def test_merging_job_never_checks_out_or_interpolates_pull_request_content():
    doc = workflowDoc()
    for step in doc["jobs"]["auto-merge"]["steps"]:
        if "uses" in step:
            assert step["uses"].startswith("actions/checkout@")
            assert step["with"]["ref"] == "${{ github.event.repository.default_branch }}"
        # Every expression reaches scripts through env:, never inline.
        assert "${{" not in step.get("run", "")


def test_no_pull_request_yaml_workflow_requests_contents_write():
    # Workflows started by pull_request / pull_request_review run the PR's own
    # YAML. None of the checked-in ones may ask for contents: write (needed to
    # merge). sync-artifacts reacts only to `closed` release PRs; a merged PR
    # runs main's copy. A PR can still ADD a new workflow of its own: that is
    # the residual risk recorded in the handoff (the ruleset is the barrier).
    exempt = {"sync-artifacts.yml"}
    offenders = []
    for path in sorted(WORKFLOWS.glob("*.yml")):
        doc = yaml.load(path.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
        on = triggers(doc)
        if not ({"pull_request", "pull_request_review", "pull_request_review_comment"} & set(on)):
            continue
        if path.name in exempt:
            assert on["pull_request"]["types"] == ["closed"]
            continue
        grants = [doc.get("permissions")] + [job.get("permissions") for job in doc.get("jobs", {}).values()]
        for grant in grants:
            if grant == "write-all" or (isinstance(grant, dict) and grant.get("contents") == "write"):
                offenders.append(path.name)
    assert offenders == []


def test_snapshot_binds_the_file_list_to_captured_shas():
    # PR #2539 review round 2, finding 1: metadata first, then the diff of the
    # exact base...head SHAs, then metadata again; never the moving file list.
    check = steps()["Check authorization"]["run"]
    assert "pulls/$PR_NUMBER/files" not in check
    assert '"repos/$REPO/compare/$baseSha...$head"' in check
    assert check.index('"$dir/pr.json"') < check.index('"$dir/compare.json"') < check.index('"$dir/pr-after.json"')
