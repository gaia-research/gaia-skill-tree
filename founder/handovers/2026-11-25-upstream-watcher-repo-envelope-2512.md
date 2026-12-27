# Handover: Scheduled Upstream Watcher `repo_envelope` Settlement (#2495 / #2512)

- **Date:** 2026-11-25
- **Branch:** `fix/watcher-repo-envelope-2512` (based on `origin/main` `5eafdeb71ae1b706afd5e83035eb6ac5f5c626df`)
- **Decision Authority:** Founder Decision U3=A (#2512), resolving #2495
- **Author Custody:** `mbtiongson1 <marco.tngsn@gmail.com>` (zero AI trailers, zero Steward/registry overlap)

## Summary of Changes

1. **`scripts/upstream_watcher/watcher.py`**
   - Added `--scheduled-repo-envelope` flag, strictly gated before polling to require `GITHUB_EVENT_NAME == "schedule"`, `--apply`, `--child-mode batch`, inactive staging (`--staging off`), and absence of `--reset-records`, `--escalate`, `challenge_watch_enabled` (`--challenge-watch`, `--challenge-only`, or `GAIA_CHALLENGE_WATCH_ENABLED`), and `--scheduled-legacy-fanout` (any invalid combination exits `1` with zero writes).
   - Routes `--scheduled-repo-envelope` to `repository_batch.run_repository_batch(full_findings, LiveGh(), apply=True, authority=registry_map, mode="batch", staging=stagingConfig, reset_records=False, plan_only=False)`.
   - Preserves all existing plan-only fences (`plan_only=True`, `exit 4` on manual `workflow_dispatch` envelope `--apply`, `exit 3` on `--escalate` and unknown evidence).

2. **`.github/workflows/upstream-watcher.yml`**
   - Removed `if: ${{ github.event_name != 'schedule' }}` from `Fetch pinned historical authority commit` so shallow `schedule` runs have `historicalAuthorityCommit` available for `repository_batch.py` legacy-hold verification.
   - Set `MODE=batch` and passed `--scheduled-repo-envelope` on `schedule` when `STAGING=off`.
   - Kept `STAGING=weekly` refused on `schedule` (`exit 1`) and kept `STEWARD_ISSUE_HYGIENE_V2=true` enforcement intact for `workflow_dispatch` batch/staging/escalate `--apply`, while allowing unstaged `schedule` runs (`STAGING=off`) without `STEWARD_ISSUE_HYGIENE_V2` or `UPSTREAM_BATCH_STAGING`.

3. **`scripts/upstream_watcher/issuer.py`**
   - Preserved the fail-closed same-run identity guard intact and updated its error message per #2495 §3 to include both conflicting skill IDs deterministically:
     `same-run umbrella identity conflicts for {key} ({identities[key]} vs {identity}); no writes made`.

4. **`scripts/upstream_watcher/repository_batch.py`**
   - Added `_safe_authority_repo` in `inspect_history` so named skills in `registry/named/` that legitimately lack a GitHub release source (`"registry has no release authority"`, e.g. 26 unlinked skills in the live registry) do not fail unrelated repository inspections.

5. **Tests & Documentation**
   - Updated `tests/upstream_watcher/test_scheduled_legacy_fanout.py` (including `issuer.py` re-pin against `MAIN` with the exact #2495 §3 diagnostic delta), `tests/upstream_watcher/test_watcher_workflows.py`, `tests/upstream_watcher/test_permission_ab_workflow.py`, `tests/upstream_watcher/test_staging_2283.py`, and `scripts/upstream_watcher/tests/test_workflow_input_safety.py`.
   - Added `tests/upstream_watcher/test_scheduled_repo_envelope_2512.py` covering all required #2495/#2512 reconciliation, legacy hold, `nameDrift`, 404/410/unexpected poll error, fail-closed identity, CLI guard, and workflow Bash contracts.
   - Updated `scripts/upstream_watcher/README.md` and `docs/agents/upstream-watcher.md`.

## Verification & Custody Boundaries

- Full `tests/upstream_watcher/` pytest suite and workflow/safety checks passed offline after final edits.
- Standalone 2x offline scheduled simulation (`watcher.py --child-mode batch --apply --scheduled-repo-envelope`) verified Run 1 creates the native umbrella (`actualIssuesCreated == 1`) while holding legacy `#1833`/`#2203`/`#2226` untouched (`outcome: "held"`), and Run 2 exits `0` with `actualIssuesCreated == 0`, `actualIssuesUpdated == 0`.
- Zero touches to `registry/`, `origin/steward/ledger`, `founder/steward/`, Trust Magnitude stamps, or issue hygiene state.

## Known Limitation / Founder Decision (Terra pass 2 finding, not fixed here)

- This PR settles the **scheduled writer** (#2495 U3=A / #2512). It does **not** add per-named selector support to the downstream approval consumer (`upstream-approve.yml`). Newly created repo-envelope umbrellas are written unapproved (no `upstream:approved` label), so the existing human approval gate is unchanged; but approving an envelope through the current consumer route is not covered by this PR and the consumer's V2 ownership check / legacy fallback read top-level `skillId` fields that envelopes lack.
- The `approval.workflow_payload` selector contract is unit-tested but not yet reachable through the deployed approval workflow. Wiring that consumer touches `upstream-approve.yml` / approval routes adjacent to the Steward's issue-hygiene work and was intentionally left out of scope.
- Founder choice before merge: (a) merge as-is, accepting that envelope umbrellas need an envelope-aware approval route as follow-up (tracked #2512), or (b) hold this PR until that route is authored under Steward custody.
- Challenge watch (Terra pass 2 finding, deliberately not changed): the repo-pinned workflow tests forbid `GAIA_CHALLENGE_WATCH_ENABLED` in the watcher step env (the env gate would make `watcher.py` push the ledger itself), so the CLI guard only sees `--challenge-watch`/`--challenge-only`/an env var set outside the workflow. The separate, variable-gated `challenge-watch` job (`needs: watcher`) is unchanged and may still run after a successful scheduled envelope write, exactly as it could after the previous legacy write; it does not write issues. Founder may choose to add an explicit variable-aware exclusion in a follow-up.

## Cloud takeover — hosted CI repair (2026-11-25, Claude Code cloud session)

Took over from the Antigravity handoff above. Antigravity is decommissioned; nothing here depends on its local session or environment.

- **Hosted CI on the inherited head `a9222e7d`:** `Ruff Multi-Tier Lint Gate` **failed** with 1 new ratchet violation: `F401 're' imported but unused` at `tests/upstream_watcher/test_scheduled_repo_envelope_2512.py:13`. Every other check passed.
- **Fix (`4668b06e`):** removed the unused import. The change touches tests only.
- **Local verification:** with `ruff==0.17.4` and `GITHUB_BASE_REF=main`, `scripts/check_ruff.py` reports 0 blocking violations and 0 new ratchet violations (PASSED). `test_scheduled_repo_envelope_2512.py`: 19 passed.
- **Hosted CI on the current head:** see the PR checks. The cloud takeover report (gaia-research #341) records the final result.
- **Merge hold (founder directive 4): stays BLOCKED.** The known limitation above has not changed: the downstream approval consumer (`upstream-approve.yml`) cannot select per-named envelope findings. No change was made to `upstream-approve.yml`, approval routes, `registry/`, `founder/steward/`, `origin/steward/ledger` or Steward #2524. That consumer route needs separate founder authorization and Steward custody, then independent verification, before this PR can merge.
- **Independent review: BLOCKED.** Terra pass 3 (on `a9222e7d`) hit the Codex usage limit. The new commit has had no review. Following founder directive 3, no substitute reviewer was used. **Next step:** re-run Terra against the current PR head once quota resets, or the founder authorizes a named alternate reviewer.
- **Gates kept:** no merge, no auto-merge, no production writes, no bypass.

## Independent review (2026-11-26): `/code-review medium` in the Claude cloud session

On 2026-11-26 the founder authorized `/code-review medium` as the independent reviewer in place of Terra, which is quota-blocked and not available in the cloud. The reviews ran as forked reviewer contexts, each reviewing the diff only.

| Pass | Scope | Findings | Resolution |
|---|---|---|---|
| 1 | full PR @ `16a958e5` | 2 important: **(a)** scheduled envelope umbrellas cannot be approved by `upstream-approve.yml`; **(b)** legacy-held repositories silently stop getting release updates. Plus 7 nits | (b) in `27e16e82`; nits in-lane; **(a) not fixed, see below** |
| 2 | `16a958e5..27e16e82` | 1 important: held warnings incomplete on an exit-3 run (docs now say so). Plus nits: version-bearing text, escaping, docs | `c70a96b6` |
| 3 | `27e16e82..c70a96b6` | nits only: report written before warnings, noop members, docs, PEP 8 | `c2435f21` |

What changed in-lane:
- Each held repository is reported as a `::warning title=upstream-watcher held repository::` annotation. It names the legacy umbrellas and the new upstream versions, and is escaped and best-effort, written after the report.
- `--scheduled-repo-envelope` refuses `--skill`.
- The docs now state that gstack/ruflo reconciliation does not run live while they are held, and that an exit 3 can follow earlier writes.

The workflow input description and exit-3 comment are byte-pinned by `test_permission_ab_workflow.py`, so the caveat lives in the docs instead.

**Merge blocker (founder directive 4, unchanged):** Finding (a) is the known approval-consumer gap. Fixing it means changing `upstream-approve.yml` and the approval routes, which sit next to Steward's area and need separate authorization. This PR stays unmerged until that consumer exists and has been independently verified. Nothing was touched in `upstream-approve.yml`, `registry/`, `founder/steward/`, `origin/steward/ledger` or Steward #2524.

**Local verification at `c2435f21`:**
- 1200 passed / 2 skipped across `tests/upstream_watcher/`, the workflow input-safety test and the repository-envelope workflow test.
- `test_permission_ab_workflow.py` needs two historical commits fetched in a shallow clone.
- Ruff multi-tier gate: passed.

**Status:** Reconciled 2026-12-06 — `.github/workflows/upstream-approve.yml` wired for explicit `workflow_dispatch` per-named repository-envelope selection (`named_skill_id`, `finding_sha256`, `approved_source_url` via `approval.workflow_payload` + `approval.verify_repository_target`) with sibling-child gate isolation and non-closing `Refs #N` PR bodies; scheduled `repository_envelope` emission in `.github/workflows/upstream-watcher.yml` and the envelope-aware `approve` consumer in `upstream-approve.yml` are atomically gated on `vars.STEWARD_ISSUE_HYGIENE_V2 == 'true'` while legacy scheduled fanout and `legacy-approve` remain untouched when unset.

## Audit and remaining fixes (2026-12-26, branch `dev/fast-ship-watcher-2512`)

Every requirement of #2512 and #2495 was checked against the code at `9e2f6370` (`main`). One defect was found and fixed, and the regression coverage was extended. One acceptance line still needs a founder ruling. (Update 2026-12-27: the founder ruled, and #2815 carries it out. See `founder/reports/fast-ship-2026-12-27/FOUNDER_DECISIONS.md`.)

| Requirement | Status | Evidence |
|---|---|---|
| #2512 build 1: one umbrella per repository, separate finding and approval scope per suite | On `main` since #2526 | `envelope.build` and `envelope.select`, `approval.workflow_payload`, the `named_skill_id`, `finding_sha256` and `approved_source_url` inputs of `upstream-approve.yml` |
| #2512 build 2: every fail-closed guard kept | On `main` | `repository_batch.group_findings`, `envelope.validate`, `LiveGh._verified_open` (#2278), `envelope.authority_repository` (AgentDB source) |
| #2512 build 3: siblings are one envelope in the idempotency key | On `main`, with one gap closed here | A crash while a large umbrella was being created left a placeholder that stopped every later run. The next run now completes that issue, or opens a new umbrella when a person closed it (`isPlaceholder`). An umbrella that was complete once is never treated as unfinished (`refuseOnceFinished`) |
| #2512 build 4: tests for both repositories, with a rerun and a single-sibling approval | On `main` with synthetic records, extended here | `test_scheduled_repo_envelope_2512.py` covers both cases on made-up records. `test_repo_envelope_real_siblings_2512.py` and `tests/test_upstream_approve_real_siblings_2512.py` add the real records of all eight suites, every pair of siblings, a version change for one sibling, damaged umbrellas, races, and the real steps of `upstream-approve.yml` |
| #2512 acceptance: a scheduled run on `main` writes both umbrellas without an identity refusal | **Founder ruling needed** | The refusal is gone: run 51949295675 exited 0 with no unknown evidence. Both repositories are held by legacy issues, so no umbrella is written |
| #2512 acceptance: `issuer.py` re-pin | On `main` | `test_scheduled_legacy_fanout.py` line 35. `issuer.py` is not touched here |
| #2512 acceptance: #2493 reconciled | Done | Closed 2026-12-06 as superseded by #2526 |
| #2495 remediation 1: settle the envelope writer | On `main` | #2526, wired in `upstream-watcher.yml` line 187 |
| #2495 remediation 2: founder decision | Done | U3=A, 2026-11-23 |
| #2495 remediation 3: name both conflicting IDs | On `main` | `issuer.py` line 704 |
| #2495 constraints | Kept | No guard, registry record or issue was changed |

The ruling that is still needed, the plan bound to each legacy issue, and the order of steps are in [`UPSTREAM_LEGACY_MIGRATION_PLAN.md`](../reports/fast-ship-2026-12-27/UPSTREAM_LEGACY_MIGRATION_PLAN.md). It is a proposal, not an approval.
