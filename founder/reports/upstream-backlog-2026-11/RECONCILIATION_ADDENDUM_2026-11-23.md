# Upstream backlog — reconciliation addendum (2026-11-23)

Post-merge facts recorded during the 2026-11-23 PR reconciliation round. The round's handoff is
[`founder/handovers/pr-reconciliation-2026-11-23/HANDOFF.md`](../../handovers/pr-reconciliation-2026-11-23/HANDOFF.md).

This file only adds information; nothing in this folder is rewritten. In particular,
[`VERIFIED_DISPOSITION.csv`](VERIFIED_DISPOSITION.csv) is deliberately left unedited, because
[`CLOSURE_PREPARATION.json`](CLOSURE_PREPARATION.json) binds its SHA-256 (`dispositionSha256` `ecb6ea92…`).

## 1. Delivery — the campaign's code is on `main`

- #2487 (`dev/upstream-backlog-recovery-2026-11`, head `3ceb09b1`, 98 commits) merged to `main` at `5af59020` on
  2026-11-22T17:09Z. At `3ceb09b1`: 23 checks success, 5 skipped, 0 failed.
- The heads below are all ancestors of `main`. The check is `git rev-list origin/main..X` = 0, run on a full-history clone;
  the shallow shared checkout gave false negatives until it was unshallowed.

  | Ref | Head | How it reached `main` |
  |---|---|---|
  | #2468 `dev/upstream-backlog-watcher-2026-11` | `644d6c3a` | First parent of `687f47ae` in #2487. |
  | #2469 `schema/upstream-contract-2026-11` | `6bed0edf` | Via merges `b6d22007` and `ca564c0a` into the watcher line. |
  | Integration base `dev/upstream-backlog-2026-11` | `bfed2d77` | Ancestor of `644d6c3a`. |

- #2487 added 12 recovery-only commits on top: `687f47ae`, `802f8d4c`, `11215d3e`, `27406e8c`, `a6ba15ec`, `1858ab78`,
  `5b05b7bc`, `37882d3d`, `f2aeb07d`, `6f78a028`, `0c5d1a35`, `3ceb09b1`.
- One of them changes #2468's behaviour. `6f78a028` keeps the scheduled legacy writer live: scheduled unstaged
  `fanout --apply` now goes to `--scheduled-legacy-fanout`, and scheduled weekly staging is refused before polling.
- P1 is a **PASS for detection/plan-only** ([P1_HOSTED_44558188720.md](P1_HOSTED_44558188720.md)). [P1_BLOCKER.md](P1_BLOCKER.md),
  the 2026-11-16/17 `founder/MEMORY.md` snapshots ("P1 BLOCKED") and the #2468/#2469 PR bodies are historical.
- Delivery comments with this proof were posted on
  [#2468](https://github.com/gaia-research/gaia-skill-tree/pull/2468#issuecomment-7110986710) and
  [#2469](https://github.com/gaia-research/gaia-skill-tree/pull/2469#issuecomment-7110988876).
- Closing both PRs and retiring the three branches is founder decision **U1**. Do not delete `dev/upstream-backlog-2026-11`
  while either PR is open: deleting a base auto-closes its PRs without a delivery record.

## 2. Post-merge production — scheduled watcher writes nothing

- First scheduled run on `main`: **45219761675** (head `5e9e12d7`, 2026-11-23T16:43Z, job 137850527926).
  - It polled 24 suites: 14 findings, 10 up to date, 0 unknown.
  - It then logged `Unknown evidence, legacy fanout stopped: same-run umbrella identity conflicts for garrytan/gstack; no writes made`
    and exited 3.
  - All staging variables were empty in the step environment.
- **Cause.** The fail-closed identity guard in `scripts/upstream_watcher/issuer.py` (~L695–704) fires because two suites share
  `upstream.repo garrytan/gstack`: `registry/named/garrytan/gstack.md` and `registry/named/garrytan/garrytan.md`.
- **Latent second case.** Six suites share `ruvnet/ruflo` at v3.67.0. Whether they also conflict in the same run is unverified.
- **This is a limitation of the writer, not a registry error.** The 2026-11-20 ruling
  ([P1_IDENTITY_FOUNDER_DECISIONS.json](P1_IDENTITY_FOUNDER_DECISIONS.json), `repo_envelope`) treats sibling suites on one repo
  as legitimate, and the legacy per-suite writer cannot represent them. The same refusal was already recorded as a campaign blocker
  ([P1_NORMAL_ACCEPTANCE_44135214784.md](P1_NORMAL_ACCEPTANCE_44135214784.md), #1833 / `ruvnet/dual-mode`).
- **Failure history.** The last successful scheduled run was 40868964691 (2026-10-29). From 11-10 to 11-22 every scheduled run
  failed on `[unknown] ruvnet/agentdb`. The AgentDB correction in #2487 cleared that and exposed this conflict.
- The identity check raises before `_open_snapshot()`, so the #2278 inventory guard has not been exercised on the scheduled path since.
- The same log warns of a 404 on `garrytan/gstack` `investigate/SKILL.md`. That item is still open from the 2026-11-08 ruling.
- **Tracking:** [#2495](https://github.com/gaia-research/gaia-skill-tree/issues/2495). The founder decision on the repair path is **U3**.
  Draft #2493 copies the same whole-poll check, so it does not help here (decision **W1**).

## 3. Live Steward closures not reflected in `VERIFIED_DISPOSITION.csv`

| Issue | Closed (UTC) | Rule |
|---|---|---|
| #2229 | 2026-11-23T01:27:51Z | A2-umbrella-synced |
| #1925 | 2026-11-23T01:28:12Z | A1-child-curated |

- Both were closed by the first Steward pilot, run from the unmerged branch `dev/steward-continuation-2026-11-23` @ `bf22cdce`.
  The founder ruling is #2491 comment 7086954155.
- [RECOVERY.md](RECOVERY.md)'s "all 81 open / zero live closures" predates these closures.
- The CSV rows are unchanged on purpose. Any reclassification is a founder-gated edit of a hash-bound record.

## 4. Governance gap — schema approvals

- The `namedSkill.schema.json` widening from #2469 is now on `main` in all three mirrors (blob `956dfac5`) via #2487.
- It landed without the two Core Maintainer approvals GOVERNANCE.md §2 requires: #2469 has 0 reviews, and #2487 has
  2 COMMENTED reviews and no APPROVED review.
- The contract tests pass on `main` (70 passed). Recording the approvals or a founder ruling is decision **U2**.

## 5. Unchanged

- #1833 is untouched: live body SHA-256 `ae62e163…`, last updated 2026-11-04T20:10:06Z.
- The remaining phases each still need their own authorization: weekly rollout, P2 hosted census (run 44914824283 failed safely),
  P4 `obra/superpowers` v7.0.2, P5 #1996, and the Steward rollout. No repository variable, workflow permission, schedule or
  registry record was changed in this round.
