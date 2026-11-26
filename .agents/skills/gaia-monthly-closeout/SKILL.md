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

Produce a complete, auditable monthly closeout for one calendar month (`YYYY-MM`): enumerate every canonical generic node and named skill with zero silent drops, verify source-to-projection parity across canonical registry files and generated site data, reconcile differential monthly changes across the six evidence-to-publication stages, isolate contested challengers and unapproved human-gated changes, and emit `closeout-ledger.json`, `checkpoint.json`, and `closeout-report.md`.

Audience: Gaia maintainers, reviewers, and the founder deciding whether to ratify held canonical or public-facing proposals.

## Authority Envelope and Mode Selection

- **Default operational mode:** `read-only` (appraisal, ledger generation, and draft report preview only). Explicit operator overrides: `cleanup` (non-canonical hygiene and deduplication proposals) or `publish-draft` (prepare a draft report post without publishing production site artifacts).
- **Default execution scaffolding:** `structured economy` (phased verification, explicit checkpointing, and independent reviewer pass). Operator may override to `lean autonomous` (for bounded read-only runs with reversible scope) or `hard-gated` (when governed mutations or public report publication are requested).

| Class | Permitted or Required Behavior | Examples |
|---|---|---|
| **Independent action** | Reversible inspection, deterministic checks, ledger/checkpoint generation, and draft report synthesis inside the working branch. | Enumerate registry coverage; run `scripts.monthly_closeout`; run parity and validator scripts; render `closeout-report.md`; capture local preview screenshots. |
| **True boundary (stop)** | Prepare a concrete reviewable item in `humanGatedHolds` (`status: "held"`, `autoApplied: false`) and stop before crossing any unapproved boundary. | `canonical-rank-mutation`, `canonical-tm-mutation`, `canonical-origin-mutation`, `canonical-evidence-mutation`, `schema-adoption`, `policy-change`, `website-production-publish`, `release-promotion`, `final-merge`. |
| **Prohibited** | Refusal, never a pause. | Parallel Trust Magnitude scoring outside repo authority; hand-editing `registry/gaia.json` or cached TM; applying canonical penalties to unverified challenger leads; marking a pre-cutoff run `final`; fabricating missing deltas or skipping broken files. |

## Finish State and Terminal Proof

A closeout run is complete only when:

1. `validate_closeout_ledger` returns zero errors and `coverageComplete` is `true` (or failures are explicitly surfaced with non-zero exit and diagnostic artifacts).
2. `namedReviewed + namedMissing == namedTotal` and `genericReviewed + genericMissing == genericTotal`, with zero silent skips.
3. Projection parity across `docs/graph/ledger/data.json`, `docs/api/v1/leaderboard.json`, and `docs/graph/named/index.json` passes or records every exact mismatch.
4. Every contested challenger has `canonicalPenaltyApplied: false` and every unapproved human-gated proposal remains in `humanGatedHolds` with `status: "held"`.
5. Terminal proof lists the inspected files, exact commands run with exit codes, source commit SHA, coverage denominators, cutoff status (`provisional` or `final`), and any held boundaries.

## Invocation and Cutoff Freeze Semantics

- Default timezone is `UTC`. Month window starts at `YYYY-MM-01T00:00:00Z` and closes at the last calendar second `YYYY-MM-DDT23:59:59Z` (unless overridden via `--cutoff`).
- **Pre-cutoff runs (`runAtUtc < cutoffUtc`):** `cutoffStatus` MUST be `provisional`, `verdict` cannot be `pass`, and `closeout-report.md` renders an explicit `PROVISIONAL` banner.
- **Post-cutoff reconciliation (`--resume`):** Re-run with `--resume` against the existing `--out-dir` after cutoff (`runAtUtc >= cutoffUtc`) to preserve prior provisional run history in `checkpoint.json` and seal `cutoffStatus: "final"`.

## Conditional Composition Table

Invoke canonical skills only when the corresponding monthly signal or surface requires deeper work; otherwise use the direct CLI/script fallback so closeout execution is never blocked.

| Condition | Canonical Skill | Fallback Command / Action |
|---|---|---|
| Session orchestration or multi-lane coordination | `gaia-orchestrator` | Coordinate directly via `scripts.monthly_closeout` and repo checks |
| Whole-tree 13-dimension appraisal needed | `gaia-meta-sweep` | `python3 scripts/check_trust_magnitude_consistency.py` |
| Prioritized P0-P4 registry health queue | `gaia-meta-audit` | `python3 scripts/check_calibration_drift.py` |
| Focused single-skill verification or audit | `gaia-audit` | `python3 scripts/trust_appraise.py --skill <contributor/skill>` |
| Explain Trust Magnitude breakdown or rank eligibility | `gaia-tm-inspect` | `python3 scripts/trust_appraise.py --skill <contributor/skill>` |
| Audit timeline event continuity | `gaia-trace-timeline` | `python3 scripts/validate_timelines.py` |
| Evidence verification across stars, benchmarks, links | `ev-pipeline` | `python3 scripts/verify_evidence.py` |
| Adversarial check for dead or malformed evidence | `ev-adversarial-audit` | `python3 -m scripts.monthly_closeout run ...` (built-in evidence audit) |
| External ecosystem or challenger lead reconnaissance | `gaia-frontier` | Record unverified leads at stage `candidate-lead` (`contested-no-penalty`) |
| End-to-end curation of new intake batch | `gaia-full-pipeline` | Record pending intake items in `inputs.json` without promoting |
| Triage incoming issues or intake proposals | `gaia-triage` | Log under `issuesAndPrs` / `intakeQueue` for human triage |
| Local or branch preview of `docs/` changes | `gaia-preview` | `python3 -m http.server 8080 --directory docs` |
| Format and publish report post (`.agents/skills/meta-post/SKILL.md`) | `gaia-post` | `python3 scripts/add_post.py report ... --source <report.md>` (after approval) |
| Release tag or version lockstep check | `gaia-release` | Record `release-promotion` boundary in `humanGatedHolds` |
| Read-only maintenance debt observation | `gaia-steward-observe` | Include Steward observations under `stewardReceipts` |

## Load-Bearing Workflow Spine

Cost-amplifying scaffolding (`checkpoint.json` resume state, phased deterministic checks before report synthesis, and independent verification of ledger invariants) is retained because cheaper workers and long monthly reconciliations otherwise drop edge-case records or silently accept partial coverage.

1. **[Run - strict] Snapshot cutoff and inputs:** Pin source SHA (`git rev-parse HEAD`), target `--month`, `--now` (UTC), optional `--baseline` prior ledger/snapshot, and optional `--inputs` JSON.
2. **[Run - strict] Execute deterministic closeout ledger:**

```bash
python3 -m scripts.monthly_closeout run \
  --month 2026-10 \
  --repo-root . \
  --out-dir generated-output/monthly-closeout/2026-10 \
  --mode read-only \
  --now 2026-11-01T00:05:00Z
```

   For post-cutoff finalization after an earlier provisional run, add `--resume`:

```bash
python3 -m scripts.monthly_closeout run \
  --month 2026-10 \
  --repo-root . \
  --out-dir generated-output/monthly-closeout/2026-10 \
  --mode read-only \
  --resume
```

3. **[Run - strict] Run canonical repository consistency checks:**

```bash
python3 scripts/check_trust_magnitude_consistency.py
python3 scripts/validate_timelines.py
python3 scripts/build_docs.py --check
python3 scripts/check_calibration_drift.py
```

4. **[Run - strict] Validate ledger invariants:**

```bash
python3 -m scripts.monthly_closeout validate-ledger \
  --ledger generated-output/monthly-closeout/2026-10/closeout-ledger.json
```

5. **[Judgment - advisory] Reconcile monthly items across the six stages:** Classify every delta and input item strictly into `observation` -> `candidate-lead` -> `verified-finding` -> `proposed-canonical-action` -> `approved-consequence` -> `published-change`. Only items carrying both non-empty `approvedBy` and `approvalRef` may enter `approved-consequence`; all unapproved canonical/public actions route to `humanGatedHolds` with `status: "held"`.
6. **[Judgment - advisory] Verify public surface & visual parity:** Inspect desktop and mobile/focus captures of rendered `docs/` pages when `docs/` or report HTML is touched, alongside the deterministic JSON parity check (`docs/graph/ledger/data.json`, `docs/api/v1/leaderboard.json`, `docs/graph/named/index.json`).
7. **[Judgment - advisory] Audit system optimization & publish draft:** Review `optimizationMetrics` (duplicate inputs collapsed, duplicate intra-skill evidence, malformed evidence/links, missing coverage, held boundaries). Only emit `gaia-post` / `scripts/add_post.py` output in `publish-draft` mode or after explicit `website-production-publish` approval.

## Governance Ownership and Known Coverage Limits

- **Separation of authority:** *Frontier discovers; Meta evaluates; Steward maintains reactively; Governance decides.* Monthly closeout neither computes replacement Trust Magnitude scores nor overrides canonical rank, Origin, or evidence rules.
- **Quiet-month discipline:** When baseline diffing and inputs yield zero structural, rank, or evidence deltas and zero findings or holds, emit `monthProfile: "quiet-no-change"` and never fabricate activity.
- **Pre-ingest coverage gap (Issue #1353):** Discovery-to-ingest artifacts (`registry-for-review/discovery-packets/`, `evidence/seeds/`, `registry/provenance/`) remain deferred and blocked under RFC3 §3.7 / GAP9. Report this explicitly in `## Commands, SHAs & Known Limits`.
- **Vocabulary discipline:** Follow `CONTEXT.md` strictly—use `Basic` and `Fusion` (bare type nouns), Yggdrasil II rank names (`Awakened`, `Named`, `Evolved`, `Extra`/`Unique`, `Ultimate`/`Unique Ultimate`, `Apex`/`Unique Impossible`), and `TM Index` labels.
