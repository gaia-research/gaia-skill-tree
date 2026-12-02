# Issue #2658 Handoff — Gaia Steward Inheritance of Retired Documentation Routines

- **Issue:** https://github.com/gaia-research/gaia-skill-tree/issues/2658
- **Branch:** `dev/steward-inherit-docs-routines-2658` (base: `origin/main` @ `5e5aad73e`)
- **Implementation runtime:** Pi (`antigravity/claude-opus-5-5`, thinking `medium`), solo implementation
- **Independent review:** **BLOCKED** — preflighted Pi `subagent` tool, agent `reviewer` (`openai-codex/gpt-6.1-terra`, thinking `high`, RO tools `[read, grep, find, ls]`); live invocation failed with `Codex error: The usage limit has been reached`. Per #2658 ("no silent fallback"), no alternate reviewer model was substituted.
- **Status:** **BLOCKED** (pending independent review on final HEAD via `reviewer` once `openai-codex` quota is available or an operator-authorized reviewer override is granted; PR kept in draft, not merged)
- **Policy / authority delta:** None (`founder/steward/POLICY.yaml` unchanged; zero mutation or merge authority expansion)

## Retired Routine Inventory & Old-to-New Mapping

| Former Routine / Schedule | Former Cadence & Source | New Steward Owner & Executable Path | Cadence, Dedup & Authority Boundary |
|---|---|---|---|
| **Daily English Documentation Routine** (`docs/en/ROUTINE_PROMPT.md`, `docs/en/DOCS.md`, `docs/en/MEMORY.md`) | Daily (`0 8 * * *` UTC) standalone scheduled agent appending to `docs/routines/<NNN>` | **Routine 17 (`Knowledge, Nomenclature, and Agent-Surface Editor`)**: `KnowledgeContradictionSensor` (`check_english_docs` in `src/gaia_cli/steward/knowledge_contracts.py`) → `knowledge_contradiction` (Class B) → `gaia-steward-observe` → `gaia-steward-triage --routine 17` → `gaia-steward-lane` (`knowledge-contradiction` rule) → `gaia-steward-verify`; version sync via `gaia dev docs` (`gaia-docs-sync`) | Observed on Steward's existing pulse (`.github/workflows/steward.yml`) and weekly rhythm (#2001). Attention ceiling only; no manufactured work. Deduplicates on `debt:knowledge_contradiction:governance-policy:<digest>`. `POLICY.yaml` `allowedPaths` remains `["docs/agents/**", "tests/steward/**"]`: `docs/en/**` findings are diagnosed/proposed, never autonomously written by Class B builders. Words-only rule preserved. |
| **Weekly Editor / Ship-Gate Pass — Site-Wide `docs/en/` Health Audit** (`editor-NNNwk` in `docs/en/MEMORY.md`) | Weekly (Tuesdays) standalone scheduled editor/ship-gate session | **Routine 17** (`knowledge-contradiction`: Page Map parity, internal `docs/en/*.html` links & `#anchors`, local asset `?v=` / `.nav-version` parity with `pyproject.toml`, retired trust/CLI/Yggdrasil I guidance) + **Routine 15 (`Frontend Quality and Resilience Steward`)** (`frontend-contract` + `browser-render`, already scanning tracked `docs/en/*.html`) + **CI Docs Cohesion Guards** (`docs-cohesion.yml`) | Same Steward lifecycle and deduplication; weekly editorial attention ceiling. Visual, layout, new-page, CSS, and JS changes remain founder-gated (unrouted Class B / human visual review). |
| **Weekly Editor / Ship-Gate Pass — Rolling `docs/routines/*` PR Ship-Gate** (incl. in-flight draft PR #2525 `docs/routines/072`) | Weekly (Tuesdays) consolidation & merge (`founder/steward/decisions/steward-pr-2235-merge.json`) | **Routine 19 (`Routine Pull-Request Maintenance`)**: `PrMaintenanceSensor` + `founder/steward/pr-producers.json` (`scheduled-docs-routine`, `validator: "docs-routine"`) → `gaia-steward-pr-maintenance` / `gaia-steward-desk` | Preserves `docs/en/**` scope, `draftPolicy: "hold"`, `requiredApprovals: 1`, hold labels (`needs-review`, `hold`, `do-not-merge`, `founder-hold`), `renderedSurface: "docs-edit"`, and required independent `docs-accuracy` verification. Drafts and missing approvals escalate to Class C (`routine_pr_founder_decision`). |

### Explicitly Retained / Out-of-Scope Surfaces (Not Retired Standalone Docs Schedules)

- **First-time skill submission learning package** (`docs/en/MISSION.md`, `NOTES.md`, `RESOURCES.md`): static contributor tutorial, never scheduled; left untouched.
- **Weekly Content Engine** (`.github/workflows/weekly-content-engine.yml`, `cron: '0 8 * * 1'`): active GitHub workflow generating `/reports/YYYY-WW/`, already governed on its last mile by Routine 19 (`weekly-content-engine`, `content-engine-replacement`); left untouched.
- **Agy Redesign Design-Intent Documentation** (`founder/handovers/2026-11-20-skill-tree-redesign/design-docs-agy.md`, #2484): one-off redesign sprint under `founder/website-design/`; left untouched.

## Summary of Changes

1. **Executable sensor wiring** (`src/gaia_cli/steward/knowledge_contracts.py`, `src/gaia_cli/steward/sensors.py`):
   - Added bounded, deterministic `check_english_docs(repo_root)` covering `docs/en/DOCS.md` Page Map parity, internal `docs/en/*.html` links and `#anchors`, local asset `?v=` and `.nav-version` parity with `pyproject.toml`, and retired trust/CLI/Yggdrasil I guidance (`docs/en/evidence-classes.html`, `gaia promote`, retired rank vocabulary outside explicit retirement/denial warning clauses).
   - Wired `check_english_docs` into `KnowledgeContradictionSensor.scan()` and recorded `"docsEnPath": "docs/en/DOCS.md"` in provenance. Fleet size (33 sensors) and routine count (19) remain unchanged.
2. **Coverage catalog & PR producer metadata** (`founder/steward/routine-coverage.json`, `founder/steward/pr-producers.json`):
   - Updated Routine 17 and `knowledge-contradiction` detector metadata (`docs/en/DOCS.md` input, `#2658` owner, proof test path, explicit remaining gaps).
   - Updated Routine 19 and `scheduled-docs-routine` descriptive `workflow`/`cadence` text only to reflect retirement of the standalone schedules while preserving every identity, scope, approval, draft-hold, and validator gate unchanged.
3. **Canonical ownership & retired-schedule docs** (`founder/ROUTINES.md`, `founder/STEWARD-OPERATING-MODEL.md`, `founder/steward/routines/README.md`, `founder/steward/routines/knowledge-contradiction.md`, `docs/en/ROUTINE_PROMPT.md`, `docs/en/DOCS.md`):
   - Removed the obsolete exclusion telling Routine 17 to leave `docs/en` to its own routine, documented the old-to-new Steward routing and words-only/visual boundaries, and marked `docs/en/ROUTINE_PROMPT.md` as a retired standalone schedule while preserving its words-only and merge-not-rebase guidance as reference.
4. **Focused regression & dry-run pickup tests** (`tests/steward/test_docs_routine_inheritance.py`):
   - Covers healthy real-repo scan, Page Map drift, broken internal links/anchors (and script/external non-false-positives), local asset/`nav-version` drift, retired guidance & denial-clause handling, end-to-end Steward dry-run scan/dedup/`render_lane_next(prompt=True)` pickup, mechanical verification rejection of out-of-envelope `docs/en/` writes, coverage catalog validation, and preserved Routine 19 gates.

## Verification Evidence

- `PYTHONPATH=src python3 scripts/check_steward_coverage.py --check --json` → `ok: true` (`routineCount: 19`, `registeredSensorCount: 33`, `accountedSensorCount: 33`, `dispatchRuleCount: 9`, `errors: []`).
- `PYTHONPATH=src python3 -m pytest tests/steward/test_docs_routine_inheritance.py tests/steward/test_sensors.py tests/steward/test_routine_coverage.py tests/steward/test_knowledge_contracts.py tests/steward/test_repository_hygiene.py tests/steward/test_models_policy.py tests/steward/test_steward_skills.py tests/steward/prmaintenance/test_sensor.py tests/steward/prmaintenance/test_gate.py -q` → all passing.
- `python3 scripts/check_rank_vocabulary.py` → `PASS — 0 hard violations`.
- `python3 scripts/check_hex_colors.py` & `python3 scripts/check_nav_mounts.py` → `PASS`.
- Safe dry-run pickup (`render_lane_next(..., prompt=True)` on isolated fixture with `docs/en/` link + version drift) → emitted `knowledge_contradiction` Class B dispatch (`rule: knowledge-contradiction`, `allowed_paths: ('docs/agents/**', 'tests/steward/**')`, `budget: {modelCalls: 0, maxTokens: 0, maxMinutes: 0}`) carrying exact `docs-en-broken-link` and `docs-en-version-drift` evidence verbatim; out-of-envelope diff against `docs/en/index.html` rejected by `verification.evaluate`.
- Safe live CLI dry-run (`gaia steward full run --triage --routine 17 --ledger local --json`) on clean `docs/en/` checkout → `exit 0`, `status: completed`, `coverageUnknown: []`, `actions: []`, `nextAction: "nothing further for this run"` (zero manufactured work).

## Remaining Blocker

- **Independent review (`reviewer` / `openai-codex/gpt-6.1-terra:high`):** Required by #2658 on the final HEAD. Preflight succeeded (`model=openai-codex/gpt-6.1-terra`, `thinking=high`, `access=RO`, `tools=[read,grep,find,ls]`), but live dispatch returned `Codex error: The usage limit has been reached`.
- **Next action:** Once `openai-codex` usage quota resets (or the operator authorizes an alternate reviewer model), run `subagent(agent="reviewer")` on the PR HEAD, resolve any material findings, and mark the PR ready for review. Do not merge without founder authorization.
