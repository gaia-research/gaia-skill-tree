# Lane P2-META — November 2026 Meta (Phase II) Plan & Handoff

- **Umbrella:** `#2527`
- **Deferred issues in scope:** `#2261`, `#2262`, `#2263`, `#2276`
- **Paused Steward PR (read-only boundary):** `#2524` (`dev/steward-continuation-2026-11-23` -> `main`; custody preserved — zero Steward execution, Class C decisions, or watcher takeover)
- **Integration base:** `dev/november-2026-meta` @ `fc3b32b55` (`dev/november-2026-cosmetics` is NOT merged and will NOT be merged here)
- **Feature branch:** `docs/nov26-meta-appraisal` -> `dev/november-2026-meta`
- **PR:** `#2542` (`https://github.com/gaia-research/gaia-skill-tree/pull/2542`, draft)
- **HEAD SHA:** *(updated at commit)*
- **Reporting timezone & cutoff:** `UTC`; cutoff `2026-11-30T23:59:59Z` (`monthEndUtc`: `2026-12-01T00:00:00Z`). All pre-cutoff runs are **provisional**; post-cutoff `--resume` reconciliation runs after `2026-12-01T00:00:00Z`.
- **Status:** `PHASE 2.1 COMPLETE (READ-ONLY) — PHASE 2.3 ON HOLD PENDING PR #2524 HANDOFF`

### Lead Adjustments & Sequencing Hold (Binding)
1. **Class P built locally (read-only tree preserved):** `GAIA_OPERATOR_OVERRIDE=1 PYTHONPATH=src python3 -m gaia_cli.main dev docs` generated gitignored Class P files (`registry/gaia.json`, `registry/named-skills.json`), followed by `git checkout --` restoring all tracked `docs/`, `registry/`, `skill-trees/`, and `README.md` diffs.
2. **Missing-surface limitation (publication rehearsal):** `scripts/build_docs.py --publication-rehearsal` requires Linux `/proc/self/maps` (`scripts/publication_context.py`); recorded as a missing-surface limitation on macOS (no container workaround).
3. **Grade/star gate hold rule:** Any evidence change whose TM delta moves a skill across a grade or star gate is **held as a whole**, not applied; only changes leaving every published level and Trust Grade unchanged are apply-eligible (with before/after TM and grade shown).
4. **Curation PR hygiene:** Every `review/meta` PR commits only the deterministic Class S artifact set per `CLAUDE.md` §Curation PR and passes `python3 scripts/build_docs.py --check` exit `0`.
5. **Playbooks:** Use `dev-calibrate` / `dev-ingest-named` playbooks where they cover the verb.
6. **Preview deploys:** Coordinated through Lead (shared Cloudflare slot).
7. **Phase 2.3 sequencing hold (PR `#2524`):** Phase 2.3 (all registry mutations and `review/meta/*` PRs) is **ON HOLD** until the Lead hands off PR `#2524` (`dev/steward-continuation-2026-11-23`). All findings touching the **13 named skill files** modified in `origin/main...origin/dev/steward-continuation-2026-11-23 -- registry/` (`browser-use/browser-harness`, `gaiabot/gaia-triage`, `langgenius/backend-code-review`, `langgenius/e2e-cucumber-playwright`, `langgenius/frontend-code-review`, `langgenius/frontend-testing`, `martin-stepanoski/nielsen-heuristics-audit`, `mattpocock/tdd`, `panniantong/agent-reach`, `sickn33/ai-dev-jobs-mcp`, `sickn33/mcp-builder`, `sickn33/n8n-mcp-tools-expert`, `zhaoxuya520/reverse-skill`) are tagged `overlapPr2524: true` and held as pending `#2524` input.

---

## 1. Coverage Denominators (Baseline vs Current)

| Metric | October 2026 Final Baseline (`525f3c937`) | Current (`fc3b32b55`, Census 2.0) | Net Delta | Notes |
|---|---:|---:|---:|---|
| Total corpus records | 784 | 801 | +17 | `prepass-final-2026-10-31.json` vs `fc3b32b55` |
| Generic nodes (`registry/nodes/`) | 311 (156 basic + 155 fusion) | 318 (159 basic + 159 fusion) | +7 | `+3` basic, `+4` fusion |
| Named skill files (`registry/named/`) | 473 | 483 | +10 | `437` indexed + `46` awaitingClassification |
| Named indexed buckets | 223 | 230 | +7 | From `docs/graph/named/index.json` |
| Named indexed skills | 426 | 437 | +11 | From `docs/graph/named/index.json` |
| Named awaitingClassification | 47 | 46 | -1 | From `docs/graph/named/index.json` |
| Contributors (`byContributor`) | 77 | 78 | +1 | From `docs/graph/named/index.json` |
| Origin standings | — | 244 | — | `docs/graph/named/index.json` `originStandings` |
| Evidence rows appraised | 1,031 | 1,075 | +44 | `821` in `registry/named/**/*.md` + `254` in `registry/nodes/**/*.json` |
| Frozen skills (`gaia_cli.frozen.frozenIds`) | — | 24 | — | Never mutated |

---

## 2. Phase Plan, Canonical Skills & Executor Tiers

Concurrency cap: at most **two** Agy Hydrogen executors active at once (`gemini-4-hydrogen-<low|medium|high>`). No `xhigh`, no model substitution. All mutating `gaia dev` commands run via `GAIA_OPERATOR_OVERRIDE=1 PYTHONPATH=src python3 -m gaia_cli.main dev ...` under binding playbooks (`CLAUDE.md` §Playbook-First) and ONLY after Lead acknowledgment of this plan.

| Phase | Scope & Deliverables | Canonical Skills & Scripts | Executor Tier | Mutation? |
|---|---|---|---|---|
| **2.0** | **Read-Only Baseline Census & Deterministic Pre-Flight** *(runs parallel with Plan review)*: lock exact denominators (basic/fusion, evidence rows, frozen skills), run deterministic repo checks + isolated publication rehearsal, summarize `founder/reports/upstream-backlog-2026-11/`, `founder/steward/` receipts, and PR `#2524` read-only status. | `gaia-monthly-closeout` (read-only), `gaia-steward-observe` (read-only), `scripts/check_trust_magnitude_consistency.py`, `scripts/validate_timelines.py`, `scripts/check_calibration_drift.py`, `scripts/build_docs.py --publication-rehearsal /tmp/gaia-closeout-rehearsal-nov26` | `gemini-4-hydrogen-low` | **None** |
| **2.1** | **Whole-Corpus 13-Dimension Meta Sweep & Evidence Verification**: run all 13 deterministic audit dimensions across all `801` records; verify live GitHub stars and URL liveness (bounded concurrency `<= 3` per October lesson); audit TM consistency and timeline continuity. | `/gaia-meta-sweep`, `/ev-pipeline`, `/ev-adversarial-audit`, `/gaia-tm-inspect`, `/gaia-trace-timeline` | `gemini-4-hydrogen-low` (deterministic scripts, star/link probes) + `gemini-4-hydrogen-medium` (per-dimension sweeps, evidence/TM/timeline checks) | **None** |
| **2.2** | **Deferred Work Reconciliation, Ecosystem Shifts & Adversarial Verification**: reconcile `#2261`, `#2262` (`ADJ-152`, `ADJ-179`, `ADJ-090`), `#2263` (50-TM suite cap audit + impact table), `#2276` (`garrytan` suite breadth audit); investigate November upstream changes, benchmarks, adoption signals, Origin (automatic per `META.md` §4.1), Champion, taxonomy, and structural drift; 1-to-1 traceable independent verification of every material finding (`gaia-audit`); keep challenger leads at `candidate-lead` (`contested-no-penalty`). | `/gaia-meta-audit`, `/gaia-audit`, `/gaia-triage`, `/gaia-frontier`, `/gaia-full-pipeline` (read-only intake accounting) | `gemini-4-hydrogen-medium` (reconciliation & receipt consumption) + `gemini-4-hydrogen-high` (adversarial verification, `#2263`/`#2276` judgment, Origin/Champion/taxonomy, rank proposals) | **None** |
| **2.3** | **Governed Registry Curation** *(BLOCKED until Lead acknowledges plan)*: open `review/meta/nov26-<topic>` -> `dev/november-2026-meta` for changes already permitted inside existing governance (verified live-source evidence fixes/additions, CLI timeline repairs, deterministic Class S regeneration via `gaia dev docs`, verified with `python3 scripts/build_docs.py --check` exit 0). Never touch frozen skills, never set Origin manually, never edit website layout/CSS/JS. | `gaia-ingest`, `gaia-ingest-batch`, `gaia-trace-timeline`, `gaia dev docs` (`GAIA_OPERATOR_OVERRIDE=1`) | `gemini-4-hydrogen-medium` | **Governed CLI-only** |
| **2.4** | **Closeout Conductor, Surface Validation & Independent Terra Review**: run `gaia-monthly-closeout` (`--mode read-only` provisional pre-cutoff; `--resume` post-cutoff after `2026-12-01T00:00:00Z`), verify live-browser desktop + mobile/focus previews + JSON parity (`docs/graph/ledger/data.json`, `docs/api/v1/leaderboard.json`, `docs/graph/named/index.json`, badges, timelines), run Pi Terra independent review (`openai-codex/gpt-6.1-terra` high, 10-min cap, saved to `~/gaia-archive/november-closeout-2026-11/reviews/`), record Decision Ledger, and hand off Phase III inputs (`closeout-ledger.json`, `checkpoint.json`, provisional `closeout-report.md`, held founder decision packet inputs). | `/gaia-monthly-closeout`, `gaia-preview`, Pi Terra (`openai-codex/gpt-6.1-terra`) | `gemini-4-hydrogen-medium` / `gemini-4-hydrogen-high` + Pi Terra | **None** (outputs in ledger/docs) |

---

## 3. Governance Boundary — Apply vs Hold (`humanGatedHolds`)

| Category | Authority | Disposition in Phase II |
|---|---|---|
| Verified live-source evidence additions/corrections not crossing a human gate (e.g., `#2262` `ADJ-090` note fix, `ADJ-152` verified retype/removal) | Existing governance (CLI-only) | **Apply** on `review/meta/nov26-*` after Lead plan ack |
| Timeline ordering/backfill repairs (`gaia-trace-timeline`) | Existing governance (CLI-only) | **Apply** on `review/meta/nov26-*` after Lead plan ack |
| Deterministic Class S artifact regeneration (`gaia dev docs`, deterministic file set only) | Existing governance | **Apply** alongside any `review/meta/nov26-*` PR |
| Gated rank changes (4★+/5★/6★, calibrations crossing `META.md` gates) | Founder / L4 gate | **Hold** (`status: "held"`, `autoApplied: false`) |
| Any demotion (never arbitrary, never popularity-only; requires verified defect evidence) | Founder gate | **Hold** (`status: "held"`, `autoApplied: false`) |
| L4 intake approvals & new generic/fusion taxonomy proposals (`#2261` system flow, `#2276` suite pruning merges/splits) | Founder / L4 gate | **Hold** (`status: "held"`, `autoApplied: false`) |
| `#2263` 50-TM suite-component repository cap changes & ratification note | Founder gate | **Hold** (impact analysis + draft note only; zero code/policy mutation) |
| Any TM formula, policy, schema, or threshold change | Founder gate | **Hold** (`status: "held"`, `autoApplied: false`) |
| Frozen skills (`src/gaia_cli/frozen.py`) & manual `origin` field edits | Prohibited | **Never touch** (Origin is automatic per `META.md` §4.1) |
| PR `#2524` Steward continuation, Class C decisions, watcher infrastructure | Steward custody | **Read-only** (preserve custody boundaries) |
| Phase III report publication & integration -> `main` merges | Phase III / Founder gate | **Out of scope** (deliver validated Phase III inputs only) |

---

## 4. Executor Dispatch Log

| # | Tier | Task | Command / Scope | Outcome | Notes |
|---|---|---|---|---|---|
| 1 | `gemini-4-hydrogen-low` | Phase 2.0 Read-Only Baseline Census & Pre-Flight | `agy --model gemini-4-hydrogen-low --dangerously-skip-permissions -p=...` | **Exit 0** (`generated-output/monthly-closeout/2026-11/census-phase2-0.json`) | Locked `801` records (`318` nodes, `483` named), `1,075` evidence rows, `24` frozen skills; captured read-only check outputs & upstream/Steward/`#2524` receipts |
| 2 | `gemini-4-hydrogen-low` | Phase 2.1 Prepass Diff, Concurrency-3 Liveness, and 13D Sweep | `agy --model gemini-4-hydrogen-low --dangerously-skip-permissions -p=...` | **Exit 0** (`prepass-nov26.json`, `prepass-diff.json`, `liveness/evidence-health.json`, `sweep-13d.json`) | `1,134` URLs checked at `--concurrency 3` (`1,076` alive, `58` dead); Oct→Nov diff `+7` generics / `+11` named / `-1` removed (`gaiabot/repo-docs-before-pr`). Note: executor's `run_13d.py` used legacy `installability`/`unique-isolation` rules (`1,087` findings), so Orchestrator re-ran canonical `scripts/run_meta_sweep.py` logic into `sweep-13d-canonical.json` (`226` findings) |
| 3 | `gemini-4-hydrogen-medium` | Phase 2.1 Adversarial Evidence Audit, `#2262` TM Deltas, Drift & Timeline Audit | `agy --model gemini-4-hydrogen-medium --dangerously-skip-permissions -p=...` | **Exit 0** (`generated-output/monthly-closeout/2026-11/phase2-1-evidence-audit.json`) | Audited `1,075` rows, computed `#2262` (`ADJ-152`, `ADJ-179`, `ADJ-090`) before/after TM & grade, inspected `21` tolerated drift skills, verified `0` timeline anomalies |

---

## 5. Held-Items List (`humanGatedHolds`)

*Populated during Phases 2.1–2.4. Every item carries `target`, `current`, `proposed`, `evidence`, `whyHeld`, `status: "held"`, `autoApplied: false`.*

| ID | Target | Current | Proposed | Evidence | Why Held | Status |
|---|---|---|---|---|---|---|
| *(full held list populated in Phase 2.2 synthesis)* | — | — | — | — | — | — |

---

## 6. Decision Ledger (Post-Terra)

*Populated after Pi Terra independent review(s).*

| Review | Finding | Decision | Reason | Decided By |
|---|---|---|---|---|
| *(pending Terra review)* | — | — | — | — |

---

## 7. Verification Receipt & Seats Used

### Seats Used
| Seat | Provider / Model | Effort | Role | Outcome |
|---|---|---|---|---|
| Lane Lead | `gemini-pro-orchestrator-neon` (Gemini 4 Neon) | Medium | Plan, brief, review, integrate, handoff | Active |
| Executor #1 | `gemini-4-hydrogen-low` | Low | Phase 2.0 read-only census & deterministic pre-flight | Completed (exit 0) |
| Executor #2 | `gemini-4-hydrogen-low` | Low | Phase 2.1 prepass diff, concurrency-3 liveness, 13D sweep | Completed (exit 0) |
| Executor #3 | `gemini-4-hydrogen-medium` | Medium | Phase 2.1 adversarial evidence audit, `#2262` TM appraisal, 21 drift, timelines | Completed (exit 0) |
| Independent Reviewer | `openai-codex/gpt-6.1-terra` | High | Independent adversarial review (Phase 2.4) | Pending |

### Verification Receipt (Phases 2.0–2.1 Read-Only)
- **Plan & branch:** `docs/nov26-meta-appraisal` branched from `dev/november-2026-meta` (`fc3b32b55`), draft PR `#2542`. Zero tracked mutations to `registry/`, `docs/`, or `skill-trees/`.
- **Class P deterministic gates (after `GAIA_OPERATOR_OVERRIDE=1 PYTHONPATH=src python3 -m gaia_cli.main dev docs` + `git checkout --` restore):**
  - `python3 scripts/check_calibration_drift.py --base origin/main` -> **exit `0`** (`New drift: 0`, `Tolerated (at base): 21`, `Resolved since base: 0`, `Frozen (skipped): 0`, `Unevaluated at head: 0`).
  - `python3 scripts/check_trust_magnitude_consistency.py` -> **exit `0`** (`437` named skills, `414` cache-validity checks, `437` generated-index checks; all surfaces agree).
  - `python3 scripts/validate_timelines.py` -> **exit `0`** (`240` owned named skills across `40` user trees; `29` batched demotes across `483` registry named skills; `0` anomalies).
  - `python3 scripts/check_evidence_policy.py --check` -> **exit `0`** (`0` violations).
  - `python3 scripts/check_product_attribution.py` -> **exit `0`** (`10` known product-documenting skills checked, `10` unattributed).
  - `python3 scripts/build_docs.py --publication-rehearsal /private/tmp/gaia-closeout-rehearsal-nov26 --evaluation-at-utc <UTC>` -> **exit `1`** (`publication_context.py` `_native_runtime_identity` requires Linux `/proc/self/maps`; **recorded as missing-surface limitation on macOS**).

### Phase 2.1 Read-Only Findings Summary
- **October → November corpus delta (`prepass-diff.json`):**
  - Generics: `311 -> 318` (`+7` added: `autonomous-pr-delivery`, `merge-ready-pr-delivery`, `pr-ci-monitoring`, `pr-lifecycle-orchestration`, `pull-request-authoring`, `reference-guided-visual-iteration`, `stale-pr-reconciliation`; `0` removed; `0` changed).
  - Named: `473 -> 483` (`+11` added: `leonxlnx/cook` + 10 `t3dotgg/*` skills; `-1` removed: `gaiabot/repo-docs-before-pr`; `155` changed; `0` prepass gate violations).
  - Star distribution (`483` named): `5★`: 3, `4★`: 46, `3★`: 57, `2★`: 247, `1★`: 130.
- **Canonical 13-Dimension Meta Sweep (`sweep-13d-canonical.json`, `226` total findings across `801` records):**
  - `star-bar`: **4** (`mattpocock/{engineering,productivity,misc}`, `gsd-build/get-shit-done`; `0` `#2524` overlaps)
  - `liveness`: **17** (`1` `#2524` overlap: `langgenius/frontend-code-review` 404; bounded concurrency-3 probe across `1,134` unique evidence URLs: `1,076` alive, `58` dead across all rows, `0` timeouts/errors)
  - `origin-attribution`: **0**
  - `unbacked-star`: **5** (`majiayu000/edge-model-compression`, `kishorkukreja/inventory-optimization`, `jpoutrin/create-plugin`, `cis2042/product-design-harness`, `yylo-dev/plan-ledger-tasks-yylo`; `0` `#2524` overlaps)
  - `brand-coupled`: **4** (`firecrawl`, `postgres-best-practices`, `supabase`, `react-performance-optimization`)
  - `heavy-deps`: **0**
  - `installability`: **0**
  - `placeholder-bodies`: **184** (`1` `#2524` overlap: `zhaoxuya520/reverse-skill`)
  - `testuser-timelines`: **1** (`mbtiongson1/gaia-meta-audit`)
  - `champion-cluster`: **1** (`framework-upgrade`: derived Champion `garrytan/gbrain-upgrade` `2★` TM `49.90` < `laravel/upgrade-laravel-v13` `1★` TM `159.24`)
  - `unique-isolation`: **0**
  - `grade-mismatch`: **0**
  - `product-attribution`: **10** (`google-deepmind/{pymol,uniprot-database}`, 8 `k-dense-ai/*` skills)
- **Adversarial Evidence Audit & `#2262` Appraisal (`phase2-1-evidence-audit.json`):**
  - `1,075` evidence rows (`821` named + `254` generic): `0` `tree/` URLs; `15` subjective wording rows (`1` named `pbakaus/impeccable`, `14` generic); `21` untyped named rows; `384` missing `grade` (`102` missing both `grade` and `class`); `4` unregistered `benchmark-result` rows (`browser-use/browser-harness`, `firecrawl/firecrawl-skills`, `ruvnet/ruflo`, `knowledge-graph-build`); `37` same-source URL duplicates; `4` row-level + `7` cross-skill `github-stars-own` discrepancies.
  - **`#2262` (`ADJ-152`, `ADJ-179`, `ADJ-090`) under Lead Adjustment #3:**
    - `ADJ-152` (`ruvnet/ruflo`): Before `4★` `A` TM `175.34` -> removing vendor-claim row 3 + regrading leaves `4★` `A` TM `175.34` (`Δ 0.0`); retyping to `self-attestation` gives `4★` `A` TM `180.34` (`Δ +5.0`). **`apply-eligible`** (0 level/grade change).
    - `ADJ-179` (`21` untyped rows): `Δ 0.0` TM, unchanged grades and star gates across all `21/21` skills (`1` `#2524` overlap: `mattpocock/tdd` held as pending `#2524` input; remaining `20` **`apply-eligible`** once Phase 2.3 opens).
    - `ADJ-090` (`knowledge-graph-build`): Retyping row 2 (`arXiv:2408.03910`) to `arxiv` + fixing note keeps `knowledge-graph-build` at TM `0.0` (`ungraded`) and both dependents unchanged (`garrytan/citation-graph-ingest` `2★` `C` `49.90`, `safishamsi/graphify` `5★` `S` `318.14`). **`apply-eligible`**.
  - **21 Tolerated Calibration Drift Skills (`check_calibration_drift.py --base origin/main`):** `3` `ceiling-exceeded` (held demotions) + `18` `promotion-candidate` (`5` blocked by unmet gates, `13` `gatesUnmet: []`; **`5` overlap PR `#2524`** and are held as pending `#2524` input: `browser-use/browser-harness`, `martin-stepanoski/nielsen-heuristics-audit`, `mattpocock/tdd`, `panniantong/agent-reach`, `zhaoxuya520/reverse-skill`).
  - **Existing receipts consumed (read-only):** `founder/reports/upstream-backlog-2026-11/` (`81` rows), `founder/steward/POLICY.yaml`, and PR `#2524` (`OPEN`, failing `Schema + DAG + Integrity Checks`; custody boundary preserved untouched).
