---
name: gaia-full-pipeline
description: >-
  End-to-end Gaia curation and intake conductor, in two modes. Standard mode routes each
  phase to its canonical skill with human gates (the teaching and recovery path). One-shot
  mode (--oneshot) runs an issue-first batch from declaration to merged, verified closeout
  under one founder run grant, with exception-only escalation. Use when starting a curation
  run, resuming one, or running a founder-granted one-shot batch. Trigger phrases:
  "/gaia-full-pipeline", "/gaia-full-pipeline --oneshot", "run the full curation pipeline",
  "one-shot curation", "curate end-to-end", "take this skill through the full pipeline".
  Fused from: gaia-curate + gaia-curate-chain + gaia-curate-dynamic + gaia-curate-trending
  + gaia-bot-curate + gaia-draft-curate + ev-pipeline + gaia-ingest + gaia-intake-close.
version: 3.0.0
---

# gaia-full-pipeline

The **conductor** for curation: it orders phases and names the owning skill for each.
It is not the implementation. Each phase's commands live in its owning skill; read that
skill when you reach the phase. Lost? `/gaia-consult`.

| Mode | Invocation | Approvals | Use when |
|---|---|---|---|
| **Standard** (default) | `/gaia-full-pipeline <source>` | human at L4, evidence, calibration; merge by ADR-0002 | learning the pipeline, unfamiliar sources, recovery, no grant |
| **One-shot** | `/gaia-full-pipeline --oneshot <source> [<source> ...]` | **one founder run grant** at the start, then none | a routine batch the founder has authorized in that invocation |

One-shot delegates **approval authority**, never **validation**: evidence audits, deterministic
Trust Magnitude, independent review, required CI and the ruleset still decide. Authority:
[`founder/ONESHOT_RATIFICATION_2026-12-20.md`](../../../founder/ONESHOT_RATIFICATION_2026-12-20.md).
One-shot protocol: **[ONESHOT.md](ONESHOT.md)**.

---

## Phase 0 — Issue first, then scout (both modes)

1. **Search before creating.** `gaia dev oneshot plan <sources...>` (preview by default) derives
   the content-addressed run ID, searches open/closed intake issues and registry entries for
   each source, and plans the intake issue. Reuse an existing intake issue; never open a second
   one for the same run or candidate. In one-shot mode add `--apply` to create or reuse it.
2. **Scout.** [`/ev-scout`](../ev-scout/SKILL.md) gathers broad, unverified leads (papers,
   benchmarks, rivals, counterevidence, implementation provenance) for the mapping decision.
   Leads are not evidence; never derive TM or rank from them. Reuse existing scout packets.

## Phase 1 — Discovery strategy (pick one)

| You want to… | Strategy |
|---|---|
| one selected source page, up to five candidates | [`/gaia-curate`](../gaia-curate/SKILL.md) |
| a small batch (2–10) with checkpointed recovery | [`/gaia-curate-chain`](../gaia-curate-chain/SKILL.md) |
| a large or broad batch with parallel workers | [`/gaia-curate-dynamic`](../gaia-curate-dynamic/SKILL.md) |
| discover what is trending on configured sources | [`/gaia-curate-trending`](../gaia-curate-trending/SKILL.md) |
| process crawler output on `bot/*` branches | [`/gaia-bot-curate`](../gaia-bot-curate/SKILL.md) (mutates directly; re-read it) |
| triage pending `gaia push` batches | [`/gaia-draft-curate`](../gaia-draft-curate/SKILL.md) |

Rule of thumb: declaring → A or B; discovering → D; processing a queue → E or F. All
strategies share [CURATION-CORE.md](../gaia-curate/CURATION-CORE.md) (packet contract,
named-first mapping, semantic principles). One-shot runs normally use B's checkpointing.

## Phase 2 — Early decisions and L4

Upfront intelligence first, so weak candidates stop here instead of consuming a full
evidence pipeline:

- **Topology:** `gaia dev oneshot plan ... --candidates <file>` attaches a lexical top-5 over
  the live generic catalog; `gaia dev prefill` adds the semantic options and the mandatory
  principles receipt. Both are recall hints.
- **Forecast:** `gaia dev oneshot forecast <rows.json>` runs the canonical TM engine over
  proposed rows labelled `verified | reported | inferred | unknown` and reports a
  verified-only and a provisional total (scope `named-own/proposal`, never final).
- **Decide:** `gaia dev oneshot decide <run> <candidate> --decision <D> --rationale "..."` for
  every candidate: `MAP`, `NEW_GENERIC`, `NEW_FUSION`, `SUITE`, `SUPPORT`, `DUPLICATE`,
  `REJECT`, `DEFER`. Every candidate is accounted for exactly once.

**L4** is a recorded topology decision ([CURATION-CORE.md](../gaia-curate/CURATION-CORE.md) step 4):
- Standard: the `skills:` YAML through `gaia push --from-file`, the decision comment, and a
  maintainer applying `intake:topology-approved`.
- One-shot: the lead's decision recorded on the intake issue as a policy delegation under the
  grant, after an independent adversarial check for `NEW_GENERIC`, `NEW_FUSION` and `SUITE`.
- The `gaia dev ratify --authorization-envelope` route is unwired and is **not** the L4 route.

## Phase 3 — Packet and intake labels

Packets are downstream artifacts referenced from the intake issue, not prerequisites for it.
Carry the packet/batch on `review/meta/<handle>--<skill>` with `gaia push --from-file <packet>`;
for an existing intake use `--existing-intake <issue> --existing-batch-id <id>` (no second
submission). There is exactly **one** canonical promotion PR, `review/meta/intake-<N>`, opened
by `intake-approval.yml` on `intake:evidence-approved`; never hand-cut a second one.

| Label | Applied by | Triggers |
|---|---|---|
| `intake`, `needs-triage` | `gaia push` | intake queue |
| `intake:topology-approved` | maintainer (standard) or the granted run (one-shot) | `intake:evidence-review` + handoff comment |
| `intake:evidence-ready` | executor | evidence plan ready |
| `intake:evidence-approved` | maintainer (standard) or the granted run (one-shot) | the single draft `review/meta/intake-<N>` PR |
| `intake:rejected` | maintainer or granted run | Phase 6 Path B |

`intake:evidence-approved` requires both `intake:evidence-review` and `intake:evidence-ready`;
the workflow rejects approval labels from actors without write permission.

## Phase 4 — Evidence verification

[`/ev-pipeline`](../ev-pipeline/SKILL.md): `/ev-discovery` (only for promotion candidates that need
`benchmark-result`, `arxiv` or `peer-review`), `/ev-collection`, `/ev-star-verification`,
`/ev-benchmark-verification`, `/ev-adversarial-audit` (never skipped), `/ev-link-validation`
(never skipped). Remove dead-link, subjective and type-mismatched rows before ingest. Standard
mode: a human approves rows. One-shot: rows that pass every audit are accepted under the grant;
an audit failure is an exception.

## Phase 5 — Ingest, appraise, calibrate

[`/gaia-ingest`](../gaia-ingest/SKILL.md) or [`/gaia-ingest-batch`](../gaia-ingest-batch/SKILL.md)
(`gaia dev evidence ... --no-build`, then `gaia dev build`), appraisal with
[`/gaia-tm-inspect`](../gaia-tm-inspect/SKILL.md) or `scripts/trust_appraise.py`, and calibration
through the [`dev-calibrate`](../dev-calibrate/SKILL.md) playbook. TM facts and star gates live in
[curation-authority-map.md](../../../docs/agents/curation-authority-map.md); do not restate them.
Standard mode: a human approves the calibration. One-shot: the calibration the playbook derives
from the computed grade is applied under the grant; nothing above the grade ceiling, ever.

**Suite detour** (capstone with 3+ components): [`/gaia-fuse-full-suite`](../gaia-fuse-full-suite/SKILL.md)
or [`/gaia-suite-intake`](../gaia-suite-intake/SKILL.md). **Support components**: `gaia dev support`
(unranked, never Origin).

## Phase 6 — Merge and close

[`/gaia-intake-close`](../gaia-intake-close/SKILL.md) owns both paths and the closing-comment contract.
- **Path A (accepted):** the promotion PR passes independent review and required CI, then merges
  with a merge commit. Standard: [ADR-0002](../../../docs/adr/0002-merge-authority.md) decides who merges; a
  Class C batch (for example new generics, mappings, suites, promotions, stars, canonical evidence)
  waits for the founder, and so does one you are unsure about. One-shot: the PR carries the run trailers
  (`gaia dev oneshot trailers`) and merges on the policy's one-shot route; confirm the merge SHA
  and generated outputs on `main`, then close.
- **Path B (rejected/deferred/duplicate):** structured closing record on the intake issue, then
  delete any staged batch branch.

## Checkpointing and resume

Discovery checkpoints live in `generated-output/curate-discovery/<run-id>/run.json`; Phases 3–6
write `status.json` beside it (`phase`, `state`, `artifacts`, `nextCommand`, updated in place).
One-shot runs also keep `generated-output/oneshot/<run-id>/ledger.json` (ten checkpointed steps,
decisions, chained receipts); `gaia dev oneshot status <run>` prints the next command. Re-running
`plan` with the same sources resumes the same run.

## Re-entry map

| Where you are | Invoke |
|---|---|
| declared source or small batch | `/gaia-curate`, `/gaia-curate-chain` |
| broad batch / trending / bot branches / pending pushes | `/gaia-curate-dynamic`, `/gaia-curate-trending`, `/gaia-bot-curate`, `/gaia-draft-curate` |
| post-L4, ready to push | `/pr` |
| evidence (all, or one phase) | `/ev-pipeline`, `/ev-collection`, `/ev-star-verification`, `/ev-adversarial-audit`, `/ev-link-validation` |
| evidence rows | `/gaia-ingest`, `/gaia-ingest-batch` |
| suite fusion | `/gaia-fuse-full-suite` |
| closing comments | `/gaia-intake-close` |
| regenerate artifacts | `/regen`, `/gaia-docs-sync` |
| one-shot run status | `gaia dev oneshot status <run>` |
| unsure | `/gaia-consult` |
