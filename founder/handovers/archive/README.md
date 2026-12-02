# founder/handovers/archive/

## 2026-11-14 multi-Tree website founder reconciliation

- `YGGDRASIL_III_META_AUDIT.md` was archived from `../YGGDRASIL_III_META_AUDIT.md`. It is a pre-Yggdrasil-IV bounded scoring decision packet, not current product doctrine. A link-preserving stub remains at its former path; original evidence text is preserved here.
- `../YGGDRASIL_III_FUSION_SCORE_PLAN.md` is likewise historical but **not moved** in this docs-only PR: the executable `scripts/check_rank_vocabulary.py` hardcodes that path as a vocabulary-guard exemption. Moving it safely requires a code/guard update outside this documentation-only scope.
- `../../ENDGAME.md`, `../../ENDGAME - SCHEMA.md`, `../../ENDGAME - MIGRATION.md` and `../../ARBOR-DESIGN.md` retain distinct live authority. The adaptive website canon is `../../GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md`; none of these founder sources is fully superseded. Existing Yggdrasil IV campaign evidence is retained.


Completed handovers, specs, and roadmaps. **Historical record — not live guidance.**

## EPIC 2527 (November 2026 Closeout) — sprint done: 2026-12-02 (merge awaiting founder)

The November 2026 monthly closeout is **recorded and its ledger sealed** (verdict `held`: 20 items are intentionally held for the founder). It is a closeout inside Yggdrasil IV, **not a new Yggdrasil generation**. The rules it settled (Origin needs a Named skill at 2★ or above, support pieces hold no rank, "Champion" retired, the repository-lineage rule) are **folded into the live source of truth** (`../../../META.md` + `../../../CONTEXT.md`). Standalone close-out record: [`EPIC2527_CLOSEOUT_2026-12-02.md`](EPIC2527_CLOSEOUT_2026-12-02.md). The merge of PR #2556 into `main` is the founder's gate and is recorded in that file, not here.

What this archive pass covered (2026-12-02, EPIC 2527 close-out):

- **Cook intake** — the whole `2026-11-14-leonxlnx-cook-intake-2446/` folder (8 entries: `HANDOFF.md`, `status.json`, `FOUNDER-RULING.md`, `L4-REVIEW.md`, `assessment-receipt.json`, `ev-scout-packet.md`, `intake-skills.yml`, `evidence/`), moved with `git mv` from `founder/handovers/2026-11-14-leonxlnx-cook-intake-2446/`. Basenames are unchanged. **Its `HANDOFF.md` and `status.json` are superseded**: they still say "BLOCKED: L4 PENDING" and "awaiting founder calibration decision", but `leonxlnx/cook` reached 4★ (`registry/named/leonxlnx/cook.md`) and PRs #2514 (intake record) and #2519 (badge) merged. `status.json` keeps its own historical path strings unchanged. No file outside the folder cited the old folder path (checked with `git grep`).
- **Index by marker, not by move** — the November campaign folder and its lane files were not moved. `../2026-11-november-closeout/` is cited by path from 34 other files (462 lines): `META.md`, the Yggdrasil IV ratification, six `registry/named/open-gsd/*.md` records (as `decisionRef`/`approvalRef` anchors) and `registry/named/trailhq/trail-code.md` (in a timeline note), Arbor profiles, generated site data and the sealed ledger. Moving it would need hand edits to registry records and a regeneration, so it stays put permanently and is closed by this marker and by a closeout-state section in its `CAMPAIGN.md`.
- **`done/` was not used.** It holds older handovers; the only EPIC closeout there is EPIC 780's (June). The convention from EPIC 1002 on is this folder.
- **Token ledger** — `COST.md` has a new November close-out summary entry. The full campaign cost report is <<LEAD: cost report path; `../../reports/november-closeout-2026-11/cost/` does not exist at 8c271ab57, so create it in the same change before citing it>>. `founder/COST.md` is not recreated: the cumulative ledger lives here (moved 2026-08-09).
- **Reference reconciliation** — `founder/CLAUDE.md` Key References (November row; four stale rows fixed), `CONTEXT.md` (Yggdrasil II ratification path), the `gaia-image-production` skill (both trees), `founder/website-design/` status text, and the `founder/COST.md` path in the `epic-close` and `memory-snapshot` skills (both trees, byte-identical).

**Kept live (not archived):**

- `../2026-11-november-closeout/` — the campaign record, founder rulings, lane ledger and lead ledgers. Path-locked (above). It also carries the post-merge items that are still ahead (the learnings phase, the `#1957` close route, the release).
- `../2026-11-20-skill-tree-redesign/` — the design source of truth. `docs/css/atlas.css` (line 3) ports from it and 34 files cite it, mostly `../../website-design/**`. The Rive R1 branding decision is parked and issues #2483 and #2463 are paused.
- `../2026-11-13-issue-2448-cloud-evidence-custody.md` — section 15 lists rollout steps that are all founder-side and not deployed; cited by `gaia-steward-full/cloud-custody.md` (both skill trees) and `../../steward/CLOUD_DAILY_BRIEF.md`.
- `../2026-11-23-steward-continuation-checkpoint.md` — superseded (its Steward PR #2524 merged 2026-11-27 UTC) but cited by the 2026-11-24 handoff, `../../reports/upstream-backlog-2026-11/HYGIENE_PILOT_READINESS_2026-11-23.md` and a decided Steward decision record; closed in place.
- `../2026-11-24-steward-campaign-continuation-handoff.md` — a historical campaign log, cited with line anchors by the sealed `meta/holds.json`; moving or editing it breaks sealed evidence.
- `../2026-11-27-steward-closeout-pickup.md` — the escalated builds `pr-guards` and `meta-guard` and the credential-custody item are still founder-gated holds (HOLD-078, 080, 081); cited with line anchors by the sealed `meta/holds.json`.
- `../2026-11-27-issue-2175-merge-authorization.md` — delivered, but section 5 lists accepted residual risks.
- `../2026-10-27-steward-evolution-post-yggdrasil-iv.md` — a separate forward-looking Steward program (unchanged from the EPIC 2189 marker).
- `../../reports/november-closeout-2026-11/` — the proof-of-work tree (sealed ledger, dispositions, dossiers, Phase I browser evidence, post-seal addendum; the cost report is added here when it is written).
- `../../MEMORY.md` and `../../ORCHESTRATOR.md` — operational files.

## EPIC 2189 (Yggdrasil IV) — sprint done: 2026-11-03

Yggdrasil IV (challenge-driven, reversible trust governance) is **ratified and folded into the live source of truth** (`../../../META.md` + `../../../CONTEXT.md`). Standalone close-out record: [`EPIC2189_CLOSEOUT_2026-11-03.md`](EPIC2189_CLOSEOUT_2026-11-03.md).

What this archive pass covered (2026-11-03, EPIC 2189 close-out):

- **Campaign handovers and receipts** — the whole `yggdrasil-iv/` folder (10 files: index, crash recovery, delivery review, the 2026-10-27 and 2026-10-28 handovers, pause and resume records, recovery, restart checkpoint), moved with `git mv` from `founder/handovers/yggdrasil-iv/`. Basenames are unchanged, so older citations resolve by adding `archive/` to the path. Older `MEMORY.md` snapshots and `founder/reports/yggdrasil-iv-october-2026/reconciliation/` keep the pre-archive path verbatim as evidence.
- **Token ledger** — `COST.md` has a new Yggdrasil IV close-out entry.

**Kept live (not archived):** `../../YGGDRASIL_IV_RATIFICATION_2026-10-25.md`, `../../YGGDRASIL_IV_EXECUTION.md`, `../../GAIA_FRONTIER_RULING_2026-10-26.md`, `../../MEMORY.md`, `../../ORCHESTRATOR.md`; the proof-of-work trees `../../reports/yggdrasil-iv-october-2026/` and `../../reports/yggdrasil-iv-evidence/`; and `../2026-10-27-steward-evolution-post-yggdrasil-iv.md` (a separate forward-looking Steward program).

## EPIC 1002 (Yggdrasil II) — sprint done: 2026-07-26

The Yggdrasil II meta shift is **ratified and folded into the live source of truth** (`../../../META.md` + `../../../CONTEXT.md`). The handovers that drove it are archived here; consult META.md, not these, for current taxonomy, trust, and branch semantics.

What this archive pass covered (2026-07-26, EPIC 1002 close-out):

- **Ygg II authority docs** (`YGGDRASIL_II_RATIFICATION_2026-07-07.md`, `YGGDRASIL_II_TAXONOMY_AUTHORITY.md`, `YGGDRASIL_II_DEAD_ASSET_INVENTORY.md`) — superseded by META.md, which now carries the ratified rules.
- **G7 / Trust Magnitude specs** (`G7_IMPLEMENTATION_HANDOVER.md`, related) — TM is live in code (`src/gaia_cli/trustMagnitude.py`); the spec is history.
- **Sprint B/D + feature specs** (`SPRINT_B_CLOSURE_PLAN.md`, `SPRINT_D_EPIC_PLAN.md`, `B1_IMPL_SPEC.md`, `B2_TRENDING_ENGINE_SPEC.md`, `LEADERBOARD_DESIGN_SPEC.md`, `W2_HALL_OF_HEROES_SPEC.md`, `API_PLATFORM_DESIGN_2026-06-20.md`).
- **Ygg II batch handoffs** (`ygg2-batch0-*`, `ygg2-batch23-*`, `ygg2-cli-alignment-*`) and misc (`marketplace-crawl-L4.md`, `2026-07-13-evidence-lake-type-partitioning.md`).
- **Workflow patterns** (`WORKFLOW_PATTERNS.md`), **phase-1.5/** and **sprint-d/** subdirs.
- **Roadmaps v1–v3** (`roadmaps/`) and non-operational **root-docs/** (design ledger, PR #1235 checklist, API product story, AA leaderboard reference, SkillOpt brainstorm, Yggdrasil commission spec, Phase-1 plan).

**Kept live (not archived):** `../GAIA_BENCH_VISION.md` (forward-looking gaia bench, exempt), the operational root docs (`../../CLAUDE.md`, `../../ORCHESTRATOR.md`, `../../README.md`, `../../FOUNDER_APPEND.md`, `../../MEMORY.md`, `../../GIT.md`, `../../COST.md`, `../../BACKLOG_ERADICATION_TRACKER.md`), and the current roadmap `../../GAIA_ROADMAP v4 (BUILD).md`.

Roadmap v5 (the next-EPIC umbrella) is a future write — see `BACKLOG_ERADICATION_TRACKER.md`.
