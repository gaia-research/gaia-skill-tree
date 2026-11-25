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
