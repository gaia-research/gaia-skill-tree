# Steward Ultra campaign checkpoint

- **Campaign id:** `steward-ultra-2026-12-13`
- **Hard stop:** `2026-12-13T09:00:00Z` (17:00 Asia/Manila). No execution after it.
- **Integration branch:** `integration/steward-ultra-2026-12-13` (base `main@f4526cfb` + planning commit `8ebf3c0c`)
- **Shared Steward state:** `refs/heads/steward/ledger` (run state), `refs/heads/steward/evidence` (Class B custody)
- **Environment for every Steward command:** `GAIA_STEWARD_LEDGER_MAX_BYTES=67108864 GAIA_STEWARD_EVIDENCE=git GAIA_STEWARD_INTEGRATION_BRANCH=integration/steward-ultra-2026-12-13`, `--ledger git --evidence git`
- **Decision ledger:** `founder/reports/steward-ultra-2026-12-13/decision-ledger.jsonl`
- **Founder decisions (Class C only):** `founder/reports/steward-ultra-2026-12-13/founder-decisions.html`
- **Scheduled check-ins (one-shot, self-disabling):** 2026-12-12T21:40Z, 2026-12-13T02:40Z, 2026-12-13T07:30Z

## How to resume

1. `git fetch origin && git checkout integration/steward-ultra-2026-12-13`; `pip install -e '.[dev,docs]'`.
2. Refresh driver inputs (see `.claude/skills/gaia-steward-full/SKILL.md` step 0); for dependency advisories run
   `pip-audit` in a clean virtualenv that has only `pip install -e .`, never the host environment.
3. `gaia steward full status --json` shows the active run and lane. Resume an open run with
   `gaia steward full run --resume <RUN> --json --afk --ledger git --evidence git --push`.
4. Never merge into the integration branch while lane builds are between dispatch and verification
   (the new-debt check compares scans), and never push or open a PR in that window for workflows
   whose runs are pinned.

## State log (newest last)

### 2026-12-12T17:55Z (checkpoint 1)

- **HEAD before this commit:** `e85dd017` (16 verified Class B repair units merged).
- **Steward run 1** `run-20261212T163919Z-518417a5`: terminal (`blocked` at re-observation, stale PR census). Lane batch 1: 8 dispatched, 0 integrated, 5 escalated by the machine (lead-side input causes, SU-024 and SU-034), 3 no-change claims rejected by independent verifiers (cooldown until about 18:45Z).
- **Open debt:** 263 at first observation (A 1, B 189, C 73); Class B 105 at re-observation after the merges.
- **Active work:** code-duplication units (workflow `steward-ultra-heaven`, 4 units); full test suite on the merged head in `/home/user/wt/validate`.
- **Next executable actions:** (1) cycle 2 `gaia steward full run` with fresh censuses (lane: validate, verify-evidence, weekly-content-engine timeouts; three issue-suite reviews); (2) sink rework units per the Opus adjudication (SU-031); (3) open the consolidated draft PR after the lane verify window; (4) founder decision artifact.
- **Deferred Class C so far:** see decision ledger entries with disposition `deferred-class-c` or `escalated-class-c`.
- **Agent ownership:** lead = orchestrator session; builders and verifiers are per-unit subagents listed in the ledger.

