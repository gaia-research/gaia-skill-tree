# Handoff: unattended PR merge authorization (#2175, P0)

- **Issue:** gaia-research/gaia-skill-tree#2175
- **Status:** DRAFT PR for founder review. This changes merge-authorization behaviour; nothing here is self-approved.
- **Date:** 2026-11-27

## 0. Founder ruling (verbatim, 2026-11-27)

> "I dont like the idea of having approvers as I'm the only maintainer."

Consequence, as relayed by the Lead: the approver list and the `/merge-authorize` / `/merge-revoke` grant mechanism are removed entirely (code, policy, workflow triggers on reviews and comments, tests). Unattended merge authority comes **only** from the default-branch policy file the founder controls. Everything outside it is not auto-merged and waits for the founder's own manual merge.

## 1. Inventory of merge paths (source review at `5eafdeb7`)

| Path | Trigger / token | What authorized a merge before | Gap |
|---|---|---|---|
| `.github/workflows/auto-merge-small-prs.yml` | `pull_request` (same-repo), `contents: write` | **Either** an `auto-merge` label **or** a Jules/Codex URL in the PR body; <20 files; no `.github`/`pyproject.toml`/`package*.json` | Provenance (body text, generic label) acted as the authority. Drafts were **promoted to ready** then merged. Merge not pinned to the checked SHA. Registry, schema, docs (visual), founder and code surfaces were not protected. The job ran the PR's own copy of the workflow. |
| `.github/workflows/auto-label-bot-prs.yml` | `pull_request` opened by OWNER/MEMBER | Added `auto-merge` + `skip-scope-check` when the body contained a Jules/Codex URL | Turned a body signature into the merge label above. |
| `.github/workflows/auto-triage.yml` → `auto-merge` job | `pull_request_target` (forks included), `contents: write` | `bot-proposal` label + "Evidence Score ≥ 60" **parsed from the PR body** | Contributor-controlled body text as the threshold. Latent (the merge used `--squash`, disabled repo-wide, behind `|| echo`), but it would have become live if fixed. |
| `scripts/steward_drive.py` `handleIntegrate` | Steward driver | Integration-branch base only (`baseRefusal`), skips drafts, `--merge --match-head-commit <sha>` | Unattended merge into `dev/*` with no policy check. **Not changed here** (Steward custody); see decision 2. |

**What GitHub itself enforces (read 2026-11-27 with `gh api`):** `rules/branches/main` returns `deletion`, `non_fast_forward`, `required_status_checks`. There is **no `pull_request` (required review) rule**. `actions/permissions/workflow` returns `default_workflow_permissions: read` and `can_approve_pull_request_reviews: true`. Bypass actors were not readable from this endpoint.

## 2. What the PR changes

- `scripts/pr_merge_authorization.py` is a pure decision gate. It never merges, labels, edits or promotes a draft. A PR is eligible only if **all** hold:
  - It is open, **not a draft** (unknown draft state refuses), and from this repository (forks refuse).
  - Its base is in `allowedBaseBranches` (`main`) and carries a `required_status_checks` rule from a **repository ruleset** (classic branch protection is invisible to the rules API and fails closed).
  - It changes between 1 and `maxChangedFiles` (19) files, and the file list is complete (`changed_files` matches the listing, and the listing is below the compare API's 300-file cap).
  - The file list is **bound to immutable SHAs** (review round 2, finding 1). Each snapshot reads PR metadata first and captures `head.sha` and `base.sha`. It then takes the file list from `compare/<base.sha>...<head.sha>`, not from the PR's moving file listing. The compare response's base commit and final commit must equal those SHAs, and its commit list must be complete. Finally it re-reads the metadata, and any change to head SHA, base SHA or base branch refuses.
  - Every changed path, **including the old path of a rename or copy**, matches `unattendedPaths` (default `tests/test_*.py`, `tests/**/test_*.py`, segment-aware) and none matches the protected list. The built-in protected list (`.github/**`, `.claude/**`, `.agents/**`, `registry/**`, `skill-trees/**`, `founder/**`, `docs/**`, `scripts/**`, `src/**`, `packages/**`, manifests, lockfiles, every `CLAUDE.md`/`AGENTS.md`, governance docs, `conftest.py`, `__init__.py`, test-runner configs) is always added; a policy can widen it but never narrow it.
  - A file entry whose status is `renamed` or `copied` but which has no `previous_filename` makes the rename sources unknown, so the gate refuses (review finding 6).
  - `--expect-head` / `--expect-base` from the first evaluation must still match (review finding 3).
  - Provenance (labels, body signatures, the PR author) is never read. A policy that still carries `authorizedApprovers` is refused as written for the retired contract.
- `.github/merge-authorization.json` holds no approvers. It **is** the authority. Setting `unattendedPaths` to `[]` switches unattended landing off.
- `auto-merge-small-prs.yml` (review finding 1):
  - Triggers only on `pull_request_target` (`opened`, `reopened`, `ready_for_review`, `synchronize`), so the job definition is always the **base branch's** copy. `pull_request`, `pull_request_review` and `issue_comment` are gone. Fork PRs stop at the job `if`.
  - Checks out only `scripts/pr_merge_authorization.py` from the default branch (`persist-credentials: false`). It never checks out, imports or runs PR-head code. Every `${{ }}` value reaches scripts through `env:`; tests pin that no `run:` contains an expression.
  - Reads the **policy from the default branch through the contents API on every evaluation**, not from the job-start checkout (review finding 4).
  - Evaluates twice. The `[skip-gen]` body edit now happens **before** the final snapshot. The final snapshot is taken immediately before the write. It re-verifies head SHA, base branch and the freshly read policy, and re-evaluates the diff of the captured SHAs. `gh pr merge --merge --match-head-commit <sha>` follows directly, with no API call in between, pinned to the head whose diff was evaluated (review finding 3).
- `auto-label-bot-prs.yml` no longer adds `auto-merge` (provenance labels are kept).
- `auto-triage.yml`: the body-score merge job is replaced with "label `needs-review`".
- Test `test_no_pull_request_yaml_workflow_requests_contents_write` pins that no checked-in workflow started by `pull_request`/`pull_request_review` asks for `contents: write` (`sync-artifacts.yml` is exempt: it reacts only to `closed` release PRs).

## 3. Validation

- `python -m pytest -q tests/test_pr_merge_authorization.py tests/test_auto_merge_workflow.py tests/test_workflows.py` passes. It covers the policy-only positive case, provenance never widening the allowlist, head and base changes between evaluations, renames with and without sources, protected surfaces, the allowlist, ruleset information, drafts, forks, malformed or retired policies, the 19-file limit and CLI exit codes. It also pins the workflow wiring: `pull_request_target` only, default-branch checkout, API-read policy, double evaluation, nothing between the final evaluation and the merge, no expressions inside `run:`, and no grant mechanism.
- `ruff check` on the changed Python, `scripts/check_ruff.py --base origin/main` and `scripts/check_workflow_hygiene.py --base-ref origin/main` pass.
- Earlier `/code-review` rounds 1–4 and the independent review of `37c3a3de2` are superseded where they concerned grants. Their path, rename, ARG_MAX, draft and ruleset fixes are kept.
- **Not done:** live verification on GitHub. That needs this merged and a real allowlisted PR.

## 4. Decisions required (founder)

1. **Adopt the policy-only model as now built?** Once merged, a same-repo, non-draft PR that touches only `tests/test_*.py` modules (≤19 files) against `main` lands unattended when its checks are green. Nobody reviews it. If that is too wide, set `unattendedPaths` to `[]` before or right after merging.
2. **Steward integrate path (review finding 2).** `scripts/steward_drive.py` `handleIntegrate` merges a non-draft PR into a `dev/*` integration branch, pinned to its head SHA, with no policy check. Steward code is untouched here. Choose one:
   - **(a) Authorized Steward path.** Integration merges are allowed as they are, limited to: base passes `baseRefusal` (`dev/*` only, never `main`), PR not a draft, merge pinned with `--match-head-commit`, merge commit only. The integration→`main` merge stays a manual founder merge.
   - **(b) Same gate as `main`.** Integration merges must also pass `scripts/pr_merge_authorization.py` against a policy that lists the integration branch in `allowedBaseBranches`. Anything outside the allowlist waits for a manual merge. This would be a separate Steward PR.
3. **`skip-scope-check` from body signatures.** Still granted to Jules/Codex PRs by `auto-label-bot-prs.yml`. This is provenance acting as a check bypass. Remove it, or keep it?
4. **`auto-triage` bot proposals** now always route to review. `classify` also gets `GH_REPO`, so bot classification works. Confirm that losing body-score auto-merge (which never worked) is intended.
5. **Ruleset hardening (recommended, settings change).** `main` has no required-review rule, and `can_approve_pull_request_reviews` is `true`. See section 5.

## 5. Residual limits

- **A PR can still add its own workflow.** `pull_request` runs the PR's own YAML, and a same-repo PR may add a new workflow file that explicitly requests `contents: write`. The repo default (`read`) does not stop an explicit `permissions:` key. Such a workflow runs **before its own PR is merged** and can use its token to merge **any** open PR, not just its own. That includes a PR that touches no `.github/**` path at all.
  - Moving this workflow to `pull_request_target` removes it as the vector. But GitHub offers no repository setting that stops a same-repo PR from running new YAML with a write token.
  - Rules scoped to the attacking PR's own paths do not help. Required code-owner review on `.github/**` does not close this, because the merged target need not touch `.github/**`.
  - Only a platform control that protects **every** target PR from that token closes it. Example: a `main` ruleset `pull_request` rule requiring an approval that the Actions token cannot supply, with `can_approve_pull_request_reviews` set to `false` and no bypass for GitHub Actions.
  - Trade-off: the same control also stops this workflow's legitimate unattended merges, because they use the same token. Exempting the Actions bot as a bypass actor reopens the hole for every workflow, since a bypass applies to the token, not to the workflow file. Keeping unattended landing therefore means accepting this residual, or moving the merge to a separate credential that rulesets can single out: a dedicated GitHub App installation used only by this default-branch workflow and listed as the sole bypass actor. Its key must sit in an environment whose deployment-branch rule admits only the default branch. A plain repository secret is readable by any same-repo PR workflow, which would reopen the hole. This design is not verified here. Until then, the `main` ruleset only requires status checks, which an attacking workflow can wait for or satisfy. This is the founder's call.
- **Pushers can merge anyway.** Anyone (or any agent) holding a write-scoped token can merge directly when the ruleset allows it. This gate governs the unattended workflow only.
- **Snapshot consistency, and what is atomic.**
  - The file list is now a function of two immutable SHAs, so it cannot belong to a different head. A push or retarget between the two metadata reads refuses.
  - The merge is pinned atomically to the evaluated head (`--match-head-commit`). The file content that lands is therefore exactly the evaluated head's tree. GitHub merges it against the **current** base tip, not necessarily against the captured `base.sha`.
  - Not atomic:
    - A base retarget or policy edit after the second metadata read and before `gh pr merge`. After a retarget, the merge would land on the new base under that base's own rules.
    - Base-branch movement. The diff is computed from the merge base of the captured `base.sha` and the head. If the base moves, GitHub's own file count may change, and the gate does not re-diff against the new tip.
    - The policy and rules reads, which are separate calls in the same seconds-long window. GitHub offers no compare-and-swap for any of these.
- **`pull_request_target` on a non-default base.** The job definition comes from the PR's **base** branch. For PRs targeting a `dev/*` branch, a workflow edited on that branch runs. Such PRs are never eligible (`allowedBaseBranches` is `main`), but a modified copy on `dev/*` would not call the gate at all. This is the same residual as the first bullet: write access to any branch lets you run YAML with a write token.
- **Test code runs after merge.** Allowlisted test modules execute in CI on `main` after an unattended merge, under whatever permissions and secrets the push-triggered workflows hold. They also run in PR CI before merge, as any PR's code does.
- The rules endpoint reports active rules but not bypass actors.
- `skip-scope-check` is still granted from body signatures (decision 3).
- Pre-existing and unchanged: `auto-triage.yml` `check-named-skills` calls `gh pr view` without repo context, so its status-named gate likely never fires.
- Branch name: this session pushes to `ccr-fd0696b1-7xxifl`, which `branch-scope.yml` classifies as `other`. Apply `skip-scope-check` or move to an `infra/` branch.
