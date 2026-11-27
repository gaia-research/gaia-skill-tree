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

**What GitHub itself blocks:** not verified from this session. The cloud session has no API access to read repository rulesets. `CLAUDE.md` records a strict ruleset on `main` and merge-commit-only settings. **Founder action:** run `gh api repos/gaia-research/gaia-skill-tree/rules/branches/main` and `gh api repos/gaia-research/gaia-skill-tree/rulesets` and confirm required reviews and checks. The new gate refuses unless that rules endpoint shows a `required_status_checks` rule (a `pull_request` rule alone is not enough), so a missing ruleset now fails closed.

## 2. What the PR changes

- `scripts/pr_merge_authorization.py`: a pure decision gate.
  - Provenance never authorizes.
  - The only grant comes from a login in the base-branch policy, bound to the PR's head SHA: an APPROVED review on that commit, or an **unedited** comment whose **first line** is `/merge-authorize <sha>` (matched case-insensitively), not posted through a GitHub App, and **not by the PR's own author** (agents open PRs as the human account).
  - Withdrawal: `/merge-revoke` as the first line of an issue comment or of any review body, any **edit** to an approver's comment, a CHANGES_REQUESTED review, removal from the policy, or a new commit. A dismissed review on the head is a sticky veto, because GitHub does not expose the dismissal time. Any approver's withdrawal vetoes the merge.
  - Every changed path, including the old path of a rename, must match the **unattended allowlist** (default: `test_*.py` modules under `tests/`) and must not match the built-in protected list. The protected list covers `.github`, `.claude`, `.agents`, `.mcp.json`, `.githooks`, `registry`, `skill-trees`, `founder`, `docs`, `scripts`, `src`, `packages`, workers/wrangler, manifests and lockfiles, every `CLAUDE.md`/`AGENTS.md`, governance docs, `conftest.py`, `__init__.py` and test-runner configs.
  - The workflow writes raw `gh api` responses to files and the gate assembles them, so large comment threads cannot hit the argument-size limit.
  - Fails closed on drafts, forks, unknown state, a truncated file list, missing ruleset info and malformed policy.
- `.github/merge-authorization.json`: **empty approver list**, so nothing lands unattended until you add a login. `unattendedPaths` covers `test_*.py` modules under `tests/` only (segment-aware globs). Test-runner configs, `__init__.py`, `conftest.py` and other non-test modules are protected.
- The gate requires a platform `required_status_checks` rule from a **repository ruleset** on the base branch. Classic branch protection is not visible to the rules API, so it fails closed. `maxChangedFiles` is 19, matching the old `< 20`.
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
- `/code-review` round 1 produced 9 findings: rename bypass, comment-cancel race, ARG_MAX, CRLF commands, protected-path gaps, dismissal ordering, approver veto, trigger/gate mismatch, and naming. All are fixed with tests, and the simulation was re-run (260 KB thread, CRLF grant, rename out of `.github`).
- `/code-review` round 2 produced 8 findings: edited-comment forgery, case-sensitive revoke, app/same-token grants, test-runner config via `tests/**`, same-second ordering, a ruleset that accepted `pull_request` alone, one-shot grant timeout, and auto-triage `GH_REPO`. All are fixed with tests. The same-token limit is documented as decision 6.
- `/code-review` round 3 produced 9 findings. Fixed with tests: off-head dismissal now counts as stale rather than a veto; command comments from non-members can no longer cancel a waiting run; bot intake proposals get their labels again; PR authors cannot self-authorize; comment-only reviews no longer start a run; the 19-file limit. Documented rather than fixed: the classic-protection requirement and the branch name. `check-named-skills` `GH_REPO` was left unchanged as a pre-existing issue (see limits).
- `/code-review` round 4 produced 2 important findings, both fixed with tests: an edited revocation could revive a grant, and `/merge-revoke` in review bodies was ignored. Its nits were also fixed: non-member events no longer start runs, the `[skip-gen]` body edit now happens only after the final authorization, and a withdrawn authorization at merge time now fails red. The deleted-revocation case is documented under limits. Round 4 also flagged two pre-existing items, left unchanged as decisions: `check-named-skills` `GH_REPO`, and the `skip-scope-check` provenance bypass.
- Steward suite: 59 failures identical on unmodified `main` (environmental: jinja2, custody/network). One proxy test failed only once under full-suite load and passed 3/3 in isolation on both trees.
- **Not done:** live verification with the current SHA on GitHub. That needs merge, a configured approver and a real PR, all of which are founder actions.

## 4. Decisions required (founder)

1. **Adopt the grant model?** SHA-bound review approval and/or a `/merge-authorize <sha>` comment by a listed login. Bot PRs opened under your own account cannot receive your review approval (GitHub forbids self-approval), which is why the comment form exists.
2. **Who is listed** in `authorizedApprovers` (empty = unattended landing off).
3. **Unattended allowlist.** Only `test_*.py` modules under `tests/` by default. Widening `unattendedPaths` is a policy edit, which is itself protected. The built-in protected list can only change in code.
4. **`skip-scope-check` from body signatures.** This is still granted to Jules/Codex PRs by `auto-label-bot-prs.yml`. It is a check bypass derived from provenance. Remove it, or keep it?
5. **`auto-triage` bot proposals** now always route to review. `classify` also gets `GH_REPO`, so bot classification actually works now. Confirm that losing body-score auto-merge (which was non-functional) is intended.
6. **Same-token agents (important).** Grants are attributed by GitHub login. Comment grants from the PR's author are rejected, which covers the common "agent opened it as you" case. An agent holding an approver's token can still approve *another* account's PR indistinguishably. App-posted comments are rejected, but a PAT or CLI session is not detectable. Before listing any login, either (a) list only accounts whose credentials no agent holds, or (b) accept grants only from APPROVED reviews by a dedicated human reviewer account. A follow-up gate option can enforce (b).

## 5. Residual limits

- `pull_request` workflows run the PR's own copy of the workflow file. A same-repo PR can edit the workflow itself, so the branch ruleset (required checks and reviews) remains the real barrier. The gate's own code and policy are read from the default branch.
- The rules endpoint reports active rules but not bypass actors.
- A **deleted** `/merge-revoke` comment is invisible to the API. If someone with write access deletes an approver's revocation, that approver's earlier grant becomes current again. Mitigation: revoke with a CHANGES_REQUESTED review, which cannot be deleted, or with a new commit.
- `skip-scope-check` is still granted from body signatures (decision 4). This is provenance acting as a check bypass. A ruleset with broad bypass lists would still pass the gate's presence check.
- Pre-existing, not changed: `auto-triage.yml` `check-named-skills` also calls `gh pr view` without repo context, so its status-named gate likely never fires.
- Branch name: this session must push to `ccr-fd0696b1-7xxifl`, which `branch-scope.yml` classifies as `other`. Apply `skip-scope-check` or ask for an `infra/` branch.
