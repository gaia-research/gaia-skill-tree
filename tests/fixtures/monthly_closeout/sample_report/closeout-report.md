---
title: "Gaia Monthly Closeout Report: 2026-10"
author: "Gaia Research"
summary: "Monthly closeout reconciliation for 2026-10 covering 3/3 named skills and 3/3 generic nodes with verdict held."
label: "Monthly Closeout"
date: 2026-11-01
---

## Abstract

This report records the final monthly closeout for `2026-10` at source snapshot `fixture-sample-2026-10` in `read-only` mode. Coverage accounted for 3/3 named skills and 3/3 generic nodes across 3 contributors, 1 suites, and 10 evidence rows; overall verdict is `held`.

## Status & Cutoff

| Field | Value |
|---|---|
| Month | `2026-10` |
| Mode | `read-only` |
| Window Start (UTC) | `2026-10-01T00:00:00Z` |
| Cutoff (UTC) | `2026-10-31T23:59:59Z` |
| Run At (UTC) | `2026-11-01T00:05:00Z` |
| Cutoff Status | `final` |
| Month Profile | `active-changes` |
| Verdict | `held` |

## Coverage Denominators & Missing Coverage

| Layer | Reviewed | Missing | Total |
|---|---|---|---|
| Named Skills | 3 | 0 | 3 |
| Generic Nodes | 3 | 0 | 3 |

- Suites: **1** | Contributors: **3** | Evidence Rows: **10**
- Coverage Complete: `True` | Malformed Evidence: `0` | Duplicate Evidence: `0`

## Differential Monthly Inventory & Reconciliation

- Baseline Provided: `True`
- Generics Added / Removed / Changed: 0 / 0 / 0
- Named Skills Added / Removed / Changed: 0 / 0 / 1
- Rank Changes: 1 | Evidence Deltas: 1
- Reconciled Input Items: 5 (Deduplicated Inputs Dropped: 1)
- Approved Consequences: 1

## Public-Surface & Projection Parity

- Parity Passed: `True` | Mismatches: `0`
- Checked Surfaces: `docs/graph/ledger/data.json`, `docs/api/v1/leaderboard.json`, `docs/graph/named/index.json`

## Contested Challengers & Human-Gated Holds

- Contested Challengers (No Canonical Penalty): **1**
- Human-Gated Holds (`status=held`): **1**

### Contested Challengers

- `bob/test-runner` — stage `candidate-lead`, disposition `contested-no-penalty`, canonicalPenaltyApplied=`False`

### Held Human-Gated Boundaries

- `monthly-closeout-2026-10` — boundary `website-production-publish`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`

## System Optimization Audit

| Metric | Count |
|---|---|
| Duplicate Inputs Collapsed | 1 |
| Duplicate Intra-Skill Evidence | 0 |
| Malformed Evidence / Links | 0 |
| Missing Coverage Items | 0 |
| Contested Challengers Held Without Penalty | 1 |
| Human-Gated Holds | 1 |

## Commands, SHAs & Known Limits

- Source SHA: `fixture-sample-2026-10`
- Inventory Digest: `ac0f191bf8549840e44171f927943c6e091bd660fde21d3dbcdbf29efd480be9`
- Pre-Ingest Coverage Limit (Issue #1353): Discovery-to-ingest artifacts (`registry-for-review/discovery-packets/`, `evidence/seeds/`, `registry/provenance/`) remain deferred/blocked under RFC3 §3.7 / GAP9 and are outside this post-ingest sweep.

## References

[1] Gaia Issue #2194 — Monthly Closeout Skill & Deterministic Ledger Contract.
[2] Gaia Issue #1353 — Deferred Pre-Ingest Audit Coverage (RFC3 §3.7 / GAP9).
