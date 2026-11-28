---
name: gaia-monthly-closeout
description: >
  Reconcile a calendar month of Gaia Skill Tree activity into a fail-closed closeout ledger,
  resume checkpoint, and journal-formatted Markdown report. Use when asked to close out a
  month, run the monthly audit closeout, check source-to-projection parity, or transition
  a provisional end-of-month closeout to final after cutoff.
version: 1.0.0
argument-hint: "[YYYY-MM] [mode=read-only|cleanup|publish-draft] [--tz UTC] [--cutoff ISO8601]"
---

# gaia-monthly-closeout

## Objective and Audience

Produce a complete, auditable monthly closeout for one calendar month (`YYYY-MM`): verify the clean source snapshot, enumerate every canonical generic node and named skill with per-record disposition receipts (`proof`/`receipt`) and zero silent drops, run the whole-corpus 13-dimension Meta sweep and traceable independent verification of material findings, verify source-to-projection JSON parity plus rendered desktop and mobile/focus previews, reconcile monthly deltas across the six stages, isolate contested challengers and unapproved human-gated changes, and emit `closeout-ledger.json`, `checkpoint.json`, and `closeout-report.md`.

Audience: Gaia maintainers, reviewers, and the founder deciding whether to ratify held canonical or public-facing proposals.

## Authority Envelope and Mode Selection

- **Default operational mode:** `read-only` (appraisal, ledger generation, and isolated rehearsal/draft preview only). Explicit operator overrides: `cleanup` (non-canonical hygiene and authorized regeneration runs) or `publish-draft` (prepare a draft report post without publishing production site artifacts).
- **Default execution scaffolding:** `structured economy` (phased verification, explicit checkpointing, and independent reviewer pass). Operator may override to `lean autonomous` (bounded read-only runs with reversible scope) or `hard-gated` (when governed mutations or public report publication are requested).

| Class | Permitted or Required Behavior | Examples |
|---|---|---|
| **Independent action** | Reversible inspection, deterministic checks, isolated publication rehearsal, ledger/checkpoint generation, and draft report synthesis inside the working branch. | Enumerate registry coverage; run `scripts.monthly_closeout`; run `scripts/build_docs.py --publication-rehearsal`; render `closeout-report.md`; capture desktop and mobile/focus preview screenshots. |
| **True boundary (stop)** | Prepare a concrete reviewable item in `humanGatedHolds` (`status: "held"`, `autoApplied: false`) and stop before crossing any unapproved boundary. | `canonical-rank-mutation`, `canonical-tm-mutation`, `canonical-origin-mutation`, `canonical-evidence-mutation`, `schema-adoption`, `policy-change`, `website-production-publish`, `release-promotion`, `final-merge`. |
| **Prohibited** | Refusal, never a pause. | Parallel Trust Magnitude scoring outside repo authority; hand-editing `registry/gaia.json` or cached TM; applying canonical penalties to unverified challenger leads; finalizing a full-month closeout before `monthEndUtc`; running mutating `scripts/build_docs.py --check` in `read-only` mode; fabricating missing deltas or skipping required sweeps/previews. |

## Finish State and Terminal Proof

A closeout run is complete only when:

1. `validate_closeout_ledger` returns zero errors, `coverageComplete` is `true`, `reconciliationComplete` is `true`, and `snapshotVerified` is `true` (or failures are explicitly surfaced with non-zero exit and diagnostic artifacts).
2. Every enumerated generic node and named skill carries an explicit per-record disposition receipt (`proof` or `receipt`), with `namedReviewed + namedMissing == namedTotal` and `genericReviewed + genericMissing == genericTotal`.
3. A valid baseline snapshot is reconciled (`baselineProvided: true`), or missing/invalid baseline fails closed without claiming `quiet-no-change` or `pass`.
4. Whole-corpus 13-dimension Meta sweep (`gaia-meta-sweep`), traceable independent verification of material findings (`gaia-audit`), projection JSON parity (`docs/graph/ledger/data.json`, `docs/api/v1/leaderboard.json`, `docs/graph/named/index.json`), and rendered desktop + mobile/focus preview verification (`gaia-preview`) all pass and record receipts in `auditCoverage`.
5. Every contested challenger has `canonicalPenaltyApplied: false` and every unapproved human-gated proposal remains in `humanGatedHolds` with `status: "held"`.
6. Terminal proof lists inspected files, exact commands run with exit codes, source commit SHA, coverage denominators, cutoff status (`provisional` or `final`), `auditCoverage` status, and any held boundaries or missing-surface limits.

## Invocation and Cutoff Freeze Semantics

- Default timezone is `UTC`. Month window starts at `YYYY-MM-01T00:00:00Z` and ends at the exclusive next-month UTC boundary `monthEndUtc = <next-month>-01T00:00:00Z` (e.g., `2026-10` -> `2026-11-01T00:00:00Z`).
- **Hard calendar boundary:** `effectiveCutoffUtc = max(cutoffOverride, monthEndUtc)`. An early `--cutoff` override sets `earlyCutoffOverride: true` and CANNOT seal `cutoffStatus: "final"` before `monthEndUtc`.
- **Pre-cutoff runs (`runAtUtc < effectiveCutoffUtc`):** `cutoffStatus` MUST be `provisional`, `verdict` cannot be `pass`, and `closeout-report.md` renders an explicit `PROVISIONAL RUN` banner.
- **Post-cutoff reconciliation (`--resume`):** Re-run with `--resume` against the existing `--out-dir` after `monthEndUtc` (`runAtUtc >= effectiveCutoffUtc`) to validate prior `checkpoint.json` state for the same month and seal `cutoffStatus: "final"`.

## Mandatory Monthly Audit & Preview Surfaces

These checks are **required every month (including quiet months)** regardless of whether `docs/` changed:

| Required Surface | Canonical Skill | Fail-Closed Rule |
|---|---|---|
| Whole-corpus 13-dimension Meta sweep | `gaia-meta-sweep` | Require `metaSweep.dimensionsRun == 13` and non-empty `receipt`. If unavailable, record missing coverage in `closeout-ledger.json` and `closeout-report.md` and NEVER claim completion or `pass`. |
| Traceable independent verification of material findings | `gaia-audit` | Record independent verification receipts under `metaSweep.independentVerifications` bound 1-to-1 by `(findingId, targetId)` for every material finding; never auto-apply unapproved canonical actions. |
| Rendered desktop + mobile/focus preview + JSON parity | `gaia-preview` | Verify rendered desktop and mobile/focus captures (`publicSurfaceVerification.desktopCaptured: true`, `mobileCaptured: true`, `captureKind: "live-browser"` on live runs, non-empty `receipt`) alongside JSON parity. If any preview surface is unavailable, record exact limitation in `closeout-ledger.json` and `closeout-report.md` and NEVER claim completion or `pass`. |

## Conditional Composition Table

Invoke additional canonical skills when monthly signals or explicit operator requests require deeper work:

| Condition | Canonical Skill | Fallback Action |
|---|---|---|
| Session orchestration or multi-lane coordination | `gaia-orchestrator` | Coordinate directly via `scripts.monthly_closeout` and repo checks |
| Prioritized P0-P4 registry health queue | `gaia-meta-audit` | Run `python3 scripts/check_calibration_drift.py` |
| Explain Trust Magnitude breakdown or rank eligibility | `gaia-tm-inspect` | Run `python3 scripts/trust_appraise.py --skill <contributor/skill>` |
| Audit timeline event continuity | `gaia-trace-timeline` | Run `python3 scripts/validate_timelines.py` |
| Evidence verification across stars, benchmarks, links | `ev-pipeline` | Run `python3 scripts/verify_evidence.py` |
| Adversarial check for dead or malformed evidence | `ev-adversarial-audit` | Use built-in `scripts.monthly_closeout` evidence validation |
| External ecosystem or challenger lead reconnaissance | `gaia-frontier` | Record unverified leads at `candidate-lead` (`contested-no-penalty`) |
| End-to-end curation of new intake batch | `gaia-full-pipeline` | Record pending intake items in `inputs.json` without promoting |
| Triage incoming issues or intake proposals | `gaia-triage` | Log under `issuesAndPrs` / `intakeQueue` for human triage |
| Format and publish report post (`.agents/skills/meta-post/SKILL.md`) | `gaia-post` | Run `python3 scripts/add_post.py report ... --source <report.md>` (after approval) |
| Release tag or version lockstep check | `gaia-release` | Record `release-promotion` boundary in `humanGatedHolds` |
| Read-only maintenance debt observation | `gaia-steward-observe` | Include Steward observations under `stewardReceipts` |

## Load-Bearing Workflow Spine

Cost-amplifying scaffolding (`checkpoint.json` resume state, phased deterministic checks before report synthesis, per-record disposition receipts, and independent verification of ledger invariants) is retained because cheaper workers and long monthly reconciliations otherwise drop edge-case records or silently accept partial coverage.

1. **[Run - strict] Pin clean source snapshot, month window, cutoff, and baseline:** Verify git HEAD (`git rev-parse HEAD`) with clean `registry/` and `docs/`, target `--month`, live UTC wall clock, and `--baseline` prior snapshot/ledger (with explicit `sourceSha`, `asOfUtc`, `month`, and verified digest). Production live runs require a clean Git repository root, `publicSurfaceVerification.captureKind: "live-browser"`, and (for `final` closeouts) `headCommitAtUtc < cutoffUtc`; `--now` clock overrides and `--fixture` (with `--source-sha fixture-*` and optional `captureKind: "fixture-simulated"`) are restricted strictly to non-production fixture runs.
   Then, before drafting any upstream hold, run the read-only upstream trace pre-step against the pinned ref and feed its rows into `upstreamUpdates`: `PYTHONPATH=src:. python -m scripts.upstream_watcher.trace --ref <pinned ref> --previous <last upstream-trace-ledger.json> --out <closeout-dir>/upstream/` (see `docs/agents/upstream-watcher.md` § F9; only its `upstream-trace-plan.json` relinks are auto-proposed).
2. **[Run - strict] Execute mandatory 13-dimension Meta sweep, independent finding verification, canonical consistency checks + isolated rehearsal, and desktop/mobile preview:** Every month (including quiet months), run `gaia-meta-sweep`, independently verify material findings via `gaia-audit`, run canonical consistency checks plus isolated publication rehearsal, and inspect rendered desktop and mobile/focus captures of `docs/` via `gaia-preview` alongside JSON parity (`docs/graph/ledger/data.json`, `docs/api/v1/leaderboard.json`, `docs/graph/named/index.json`). If any sweep, verification, or preview surface is unavailable, record the exact missing coverage/limitation and NEVER claim completion or `pass`.

```bash
python3 scripts/check_trust_magnitude_consistency.py
python3 scripts/validate_timelines.py
python3 scripts/build_docs.py --publication-rehearsal /tmp/gaia-closeout-rehearsal --evaluation-at-utc <UTC>
python3 scripts/check_calibration_drift.py
```

   Note: `python3 scripts/build_docs.py --check` mutates Class P/S artifacts before comparing and is NOT read-only; it is reserved strictly for explicitly authorized `cleanup` / regeneration runs and CI parity.

3. **[Judgment - advisory] Reconcile monthly items across the six stages and populate `--inputs` JSON:** Classify every delta and input item strictly into `observation` -> `candidate-lead` -> `verified-finding` -> `proposed-canonical-action` -> `approved-consequence` -> `published-change`. Populate `--inputs` JSON with verified per-record `dispositions` (each carrying non-empty `proof`/`receipt`), `metaSweep` (13 dimensions + `receipt` + `independentVerifications` for every material finding), `publicSurfaceVerification` (desktop + mobile captures + `receipt`), all six explicit category lists (`upstreamUpdates`, `challengerLeads`, `metaFindings`, `intakeQueue`, `issuesAndPrs`, `stewardReceipts`), and `activitySources` per-category receipts (`checked: true`, `checkedAtUtc`, `receipt`). Only items carrying both non-empty `approvedBy` and `approvalRef` may enter `approved-consequence`; all unapproved canonical/public actions route to `humanGatedHolds` with `status: "held"`.
4. **[Run - strict] Generate terminal `closeout-ledger.json`, `checkpoint.json`, and `closeout-report.md`:**

```bash
python3 -m scripts.monthly_closeout run \
  --month 2026-10 \
  --repo-root . \
  --out-dir generated-output/monthly-closeout/2026-10 \
  --mode read-only \
  --baseline <prior-baseline.json> \
  --inputs <reconciled-inputs.json>
```

   Production runs use live UTC wall clock (`--now` is restricted to `--fixture` runs, and `final` git snapshots require `headCommitAtUtc < cutoffUtc`). For post-cutoff finalization after an earlier provisional run, add `--resume`:

```bash
python3 -m scripts.monthly_closeout run \
  --month 2026-10 \
  --repo-root . \
  --out-dir generated-output/monthly-closeout/2026-10 \
  --mode read-only \
  --baseline <prior-baseline.json> \
  --inputs <reconciled-inputs.json> \
  --resume
```

5. **[Run - strict] Validate terminal ledger invariants:**

```bash
python3 -m scripts.monthly_closeout validate-ledger \
  --ledger generated-output/monthly-closeout/2026-10/closeout-ledger.json
```

6. **[Judgment - advisory] Audit `optimizationMetrics` and prepare draft post:** Review `optimizationMetrics` including failure hotspots, repeated work/rechecks, stale or unknown source coverage, queue/PR throughput and latency, projection drift, observable fanout/tokens/time, and prioritized evidence-backed recommendations distinguishing safe automation/refactors (`safe-automation-refactor`, `humanGated: false`) from gated policy/schema redesigns (`policy-or-schema-gate`, `humanGated: true`) without automating human gates. Only emit `gaia-post` / `scripts/add_post.py` output in `publish-draft` mode or after explicit `website-production-publish` approval.

## Governance Ownership and Known Coverage Limits

- **Separation of authority:** *Frontier discovers; Meta evaluates; Steward maintains reactively; Governance decides.* Monthly closeout neither computes replacement Trust Magnitude scores nor overrides canonical rank, Origin, or evidence rules.
- **Quiet-month discipline:** Emit `monthProfile: "quiet-no-change"` ONLY when a valid baseline is provided (`baselineProvided: true`), `reconciliationComplete: true`, every record has a validated disposition receipt, the 13-dimension sweep and desktop + mobile/focus preview verification pass, and baseline diffing plus inputs yield zero structural, rank, or evidence deltas, zero items, zero holds, and zero challengers. Never fabricate activity.
- **Pre-ingest coverage gap (Issue #1353):** Discovery-to-ingest artifacts (`registry-for-review/discovery-packets/`, `evidence/seeds/`, `registry/provenance/`) remain deferred and blocked under RFC3 §3.7 / GAP9. Report this explicitly in `## Commands, SHAs & Known Limits`.
- **Vocabulary discipline:** Follow `CONTEXT.md` strictly—use `Basic` and `Fusion` (bare type nouns), Yggdrasil II rank names (`Awakened`, `Named`, `Evolved`, `Extra`/`Unique`, `Ultimate`/`Unique Ultimate`, `Apex`/`Unique Impossible`), and `TM Index` labels.
