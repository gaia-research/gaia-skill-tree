# Handoff: unattended PR merge authorization (#2175, P0)

- **Issue:** gaia-research/gaia-skill-tree#2175
- **Status:** DRAFT PR for founder review. This changes merge-authorization behaviour; nothing here is self-approved and no policy rollout is implied.
- **Date:** 2026-11-27

## 1. Inventory of merge paths (source review at `5eafdeb7`)

| Path | Trigger / token | What authorized a merge before | Gap |
|---|---|---|---|
| `.github/workflows/auto-merge-small-prs.yml` | `pull_request` (same-repo), `contents: write` | **Either** an `auto-merge` label **or** a Jules/Codex URL in the PR body; <20 files; no `.github`/`pyproject.toml`/`package*.json` | Provenance (body text, generic label) acted as the grant. No author or approver check. Drafts were **promoted to ready** then merged. Merge not pinned to the checked SHA. Registry, schema, docs (visual), founder and code surfaces were not protected. |
| `.github/workflows/auto-label-bot-prs.yml` | `pull_request` opened by OWNER/MEMBER | Added `auto-merge` + `skip-scope-check` when the body contained a Jules/Codex URL | Turned a body signature into the merge-label grant above. |
| `.github/workflows/auto-triage.yml` → `auto-merge` job | `pull_request_target` (forks included), `contents: write` | `bot-proposal` label + "Evidence Score ≥ 60" **parsed from the PR body** | Contributor-controlled body text as the threshold. Latent: the merge used `--squash` (disabled repo-wide) behind `|| echo`, and the classify job calls `gh` without repo context, so it likely never merged. It would become live if either were "fixed". |
| `scripts/steward_drive.py` `handleIntegrate` | Steward driver | Integration-branch base only (`baseRefusal`), skips drafts, `--merge --match-head-commit <sha>` | Sound. Unchanged. |

**What GitHub itself blocks:** not verified from this session. The cloud session has no API access to read repository rulesets. `CLAUDE.md` records a strict ruleset on `main` and merge-commit-only settings. **Founder action:** run `gh api repos/gaia-research/gaia-skill-tree/rules/branches/main` and `gh api repos/gaia-research/gaia-skill-tree/rulesets` and confirm required reviews and checks. The new gate refuses unless that same rules endpoint shows a `pull_request` or `required_status_checks` rule, so a missing ruleset now fails closed.

## 2. What the PR changes

- `scripts/pr_merge_authorization.py`: a pure decision gate.
  - Provenance never authorizes.
  - The only grant comes from a login in the base-branch policy, bound to the PR's head SHA: an APPROVED review on that commit, or a comment `/merge-authorize <sha>`.
  - `/merge-revoke`, a later CHANGES_REQUESTED or DISMISSED review, removal from the policy, or a new commit withdraws the grant.
  - Fails closed on drafts, forks, unknown state, a truncated file list, missing ruleset info, protected surfaces and malformed policy.
- `.github/merge-authorization.json`: **empty approver list**, so nothing lands unattended until you add a login. Protected surfaces: `.github`, `registry`, bundled registry, `skill-trees`, `founder`, `docs`, `scripts`, `src/gaia_cli`, manifests and governance docs. The code default cannot be narrowed by the policy.
- `auto-merge-small-prs.yml` runs the gate and policy from the **default branch**. It evaluates twice (before the wait and on a fresh snapshot right before the write), never runs `gh pr ready`, and merges with `--merge --match-head-commit`. It also triggers on reviews and `/merge-authorize` comments.
- `auto-label-bot-prs.yml` no longer adds `auto-merge` (provenance labels are kept).
- `auto-triage.yml`: the body-score merge job is replaced with "label `needs-review`".

## 3. Validation

- `tests/test_pr_merge_authorization.py` covers the positive and negative cases from the acceptance list: stale approval, head-SHA change, withdrawn authority (revoke, changes-requested, dismissed, removed from policy), missing ruleset info, drafts, forks, protected paths, a truncated file list, malformed policy and CLI exit codes.
- `tests/test_auto_merge_workflow.py` pins the wiring (default-branch gate, double evaluation, SHA-pinned merge, no `gh pr ready`, no provenance reads).
- I simulated the workflow's own bash (snapshot with `gh` and `jq`, gate, merge) with a stub `gh`:
  - The shipped empty policy refuses.
  - A configured approver merges with `--match-head-commit`.
  - A rules-API failure refuses.
  - A head-SHA change between evaluations refuses at the merge step.
- **Not done:** live verification with the current SHA on GitHub. That needs merge, a configured approver and a real PR, all of which are founder actions.

## 4. Decisions required (founder)

1. **Adopt the grant model?** SHA-bound review approval and/or a `/merge-authorize <sha>` comment by a listed login. Bot PRs opened under your own account cannot receive your review approval (GitHub forbids self-approval), which is why the comment form exists.
2. **Who is listed** in `authorizedApprovers` (empty = unattended landing off).
3. **Protected surfaces.** The default is broad, so only tests and misc files can land unattended. Narrow it by changing code, not policy.
4. **`skip-scope-check` from body signatures.** This is still granted to Jules/Codex PRs by `auto-label-bot-prs.yml`. It is a check bypass derived from provenance. Remove it, or keep it?
5. **`auto-triage` bot proposals** now always route to review. Confirm that losing body-score auto-merge (which was non-functional) is intended.

## 5. Residual limits

- `pull_request` workflows run the PR's own copy of the workflow file. A same-repo PR can edit the workflow itself, so the branch ruleset (required checks and reviews) remains the real barrier. The gate's own code and policy are read from the default branch.
- The rules endpoint reports active rules but not bypass actors. A ruleset with broad bypass lists would still pass the gate's presence check.
- Branch name: this session must push to `ccr-fd0696b1-7xxifl`, which `branch-scope.yml` classifies as `other`. Apply `skip-scope-check` or ask for an `infra/` branch.
