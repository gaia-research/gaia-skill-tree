# Skill ablation — slice 1: the full-pipeline family (#2724)

**Status:** first slice, applied only to the conductor. #2724 stays open for the measured campaign
(matched tasks, variants, fresh-context profiles, outcome-blind review). This slice is a static,
read-only inventory plus one applied simplification; it is **not** the experiment #2724 asks for, and
no other skill was slimmed or deleted.

## Applied

| Skill | Before | After | What changed |
|---|---|---|---|
| `gaia-full-pipeline` | v2.0.0: 409 lines / 2,727 words | v3.0.0: 154 lines / 1,170 words, plus `ONESHOT.md` 94 lines / 814 words | Strategy sections reduced to one decision table (each strategy's commands live in its own skill); duplicated Phase 5/6 command blocks and the closing-comment contract replaced by links to their owners (`gaia-ingest*`, `dev-calibrate`, `gaia-intake-close`); TM table replaced by a link to the authority map (stops formula drift); stale L4 envelope instructions removed (#2453); one-shot mode added as a separate file read only when used |

The standard mode keeps every phase, gate and re-entry route, so newer maintainers still have the guided path.

## Inventory and proposed classification (not applied)

Sizes are `.agents/skills/<name>/SKILL.md` lines / words at this commit. Classes follow #2724: retain essential,
retain as guided onboarding/reference, slim, compose, deprecate with redirect, defer pending proof.

| Skill | Lines / words | Proposed class | Reason (evidence) |
|---|---|---|---|
| `gaia-curate` + `CURATION-CORE.md` | 41 / 427 | retain essential | canonical packet/mapping contract; three strategies depend on it |
| `gaia-curate-chain` | 48 / 562 | retain essential | the one-shot run's checkpointing path |
| `gaia-curate-dynamic` | 107 / 873 | retain | only parallel lane; harness-dependent |
| `gaia-curate-trending` | 74 / 534 | retain as reference | periodic sweeps only |
| `gaia-bot-curate` | 123 / 986 | defer pending proof | only strategy that mutates directly; needs a usage check before any change |
| `gaia-draft-curate` | 144 / 1,174 | slim (candidate) | triage logic partly overlaps one-shot step 6 decisions |
| `ev-scout` | 94 / 616 | retain essential | upfront intelligence (Phase 0) |
| `ev-pipeline` + 6 phase skills | 54–95 each | compose (candidate) | the conductor already lists the phases; `ev-pipeline` could own the phase table alone |
| `gaia-ingest`, `gaia-ingest-batch` | 123 / 682, 90 / 595 | retain essential | CLI-only mutation path |
| `gaia-intake-close` | 285 / 1,603 | slim (candidate) | largest in the family; closing-comment templates could move to a reference file |
| `gaia-fuse-full-suite`, `gaia-suite-intake` | 219 / 1,273, 328 / 1,702 | compose (candidate) | overlapping suite procedures |
| `trust-methodology-consult`, `gaia-tm-inspect`, `trust-appraise` | 166 / 1,604, 107 / 790, 90 / 685 | retain; check for restated TM facts | must defer to the authority map |
| `gaia-consult` | 62 / 500 | retain as onboarding | the "lost?" entry for newcomers |
| `gaia-quick-curate` | 105 / 659 | deprecate with redirect (candidate) | paused scaffold; status-only |
| `dev-calibrate`, `dev-ingest-named` | playbooks | retain essential | binding playbook contracts |
| `pr` | 149 / 833 | out of slice | general PR skill |

## Deterministic work moved out of model reasoning

- run identity, intake search/reuse, registry dedupe, candidate accounting, receipt chaining (`gaia dev oneshot`);
- the merge decision for allowlisted runs (`scripts/pr_merge_authorization.py` one-shot route);
- the TM forecast (canonical engine, claim-labelled) instead of hand estimates.

## Next (stays under #2724)

Run the matched-task comparison (standard vs compact vs reference-only conductor) on fixture batches with a
fresh-context profile, then decide the candidates above. No deletion before that evidence and founder review.
