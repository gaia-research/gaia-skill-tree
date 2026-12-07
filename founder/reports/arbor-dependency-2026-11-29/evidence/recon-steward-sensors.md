# Steward sensor recon (read-only) — tree cdc9c32a, heaven 4bcb144

## Governance rules (founder/STEWARD-OPERATING-MODEL.md)
- L8: "Freshness periods below schedule observation, not automatic published trust decay or demotion." (Ygg IV precedence); numerical trust, stars, evidence, Origin, policy remain Class C.
- §7: "Every sensor emits observations, not commands." Sensors "must not independently decide: founder escalation; canonical promotion; model selection; PR policy; auto-merge eligibility."
- §6: "A runtime may downgrade authority automatically. It may never upgrade authority automatically." (A->B->C ok; C->B never.)
- §2 freshness defaults: installability 7d probe; evidence URL liveness 7d; dependency/security 7d or event; upstream release 24h; benchmark receipt "environment-versioned, never silently reinterpret"; HH profile "benchmark-version dependent".
- routines/README: "Cadence is a ceiling on attention, not a clock that creates work."
- No sensor/rule in the model permits installs. Watcher "only reads the repo and writes issues" (upstream-watcher.yml L58).

## Steward sensors computed by `gaia steward scan` (src/gaia_cli/steward/sensors*.py, default_sensors())
bundled-schema-mirror, agent-skill-mirror (mirrors.py); registry-integrity, cli-contract, discovery-generic-mapping, taxonomy-script-drift, upstream-watcher, knowledge-contradiction, evidence-link-health, generated-projections, benchmark-freshness, trust-calibration-drift, frozen-skill-integrity (sensors.py); repository-hygiene; dead-code, code-structure, error-handling; test-portfolio, test-isolation, test-history; mutation-boundary, browser-sink, secret-scan; ci-workflow, ci-health, supply-chain, dependency-advisory (repo's own python deps, not skills'); schema-validity, timeline-causality, frontend-contract; browser-render; issue-hygiene; pr-maintenance. Registry-wide, none probes skill installability.
Routines dir (founder/steward/routines): cli-contract-drift (B, pre-release/monthly), credential-review (B, every scan), heartbeat (lane health), issue-hygiene (B, per census), knowledge-contradiction (B, monthly), pr-maintenance (B), registry-integrity-review (B, every scan; routine #11 "Registry Structure and Installability Examiner" but only schema/graph checks), repository-hygiene (B, weekly), trust-calibration-drift (B, below-ceiling promotions), trust-evidence-gap (C), unused-import-cleanup (B), workflow-timeout (B). Catalog: founder/steward/routine-coverage.json.

## scripts/run_meta_sweep.py (13 dims; on-demand, not in workflows)
star-bar, liveness (URL 404), origin-attribution, unbacked-star, brand-coupled, heavy-deps (3★+ whose desc contains "heavyweight/requires root/proprietary hardware/cuda-only" — keyword on description only), installability (3★+ non-suite with installable:false), placeholder-bodies (stub ## Installation), testuser-timelines, champion-cluster, unique-isolation, grade-mismatch, product-attribution. No workflow runs it (grep of .github/workflows).

## upstream watcher (scripts/upstream_watcher, docs/agents/upstream-watcher.md)
Daily 06:00 UTC cron; polls source repos of curated skills: new releases, component add/remove, HEAD liveness of each component links.github, name drift (SKILL.md frontmatter name vs registry slug, #1457). Opens issues only (no PRs/branches). Only daily unstaged legacy fanout writes issues; manual/local runs plan-only, --apply exits 4.

## Workflows
- arbor-upstream-check.yml: weekly Mon 04:17, read-only, fails run if any baselined Arbor instruction link bytes differ/unavailable; no issue; maintainer records via `gaia dev arbor upstream-check --record`.
- upstream-watcher.yml: daily, opens issues.
- verify-evidence.yml: weekly Mon 06:00, opens gh issue on dead/timeout/error evidence URLs.
- steward.yml: daily 07:10 Class A pulse. steward-full.yml, steward-build/verify-*.
- stargazer-heartbeat.yml monthly; calibration-drift-guard.yml PR.
- install_parity.py: NOT run by any workflow ("deliberately NOT wired into CI", diagnostic) — only referenced in tests/test_installability.py, watcher comments.
## gaia-skill-heaven
- harness-compat.yml: push/PR + weekly Mon 05:17; claude-code pinned 2.1.318 (blocking, equals RECEIPT.claude via test/compat-matrix.test.ts) + `latest` informational (continue-on-error); pi 1.5.0 pinned etc; structural/dry-run only, no session cell, no credentials. Runs claude-zero vitest (asserts CLAUDE_CODE_DISABLE_BUNDLED_SKILLS=1 in plan env).
- retrieval-freshness.yml: weekly Mon 06:00; check-index-freshness.ts compares bundled snapshot vs canon Tree, opens/updates single tracking issue (#216), read-only repo.
- ci.yml (typecheck/test/bundle determinism). pages.yml.
- packages/status (compat.ts, install-plan.ts, compat-console.ts) = compat/install-plan surface; recon.ts has installability lens per candidate (skill-summon/src/campaign/ops/recon.ts) — a ranking-time lens, not a sensor.
- CLAUDE_CODE_DISABLE_BUNDLED_SKILLS: documented undocumented/version-pinned in core/src/compile.ts L524 ("re-verify on CLI upgrades"); re-verification happens only via weekly informational latest + pinned tests.

## Matrix
| class | status | cite |
|---|---|---|
| version drift of upstream skill | EXISTS | upstream_watcher/watcher.py; upstream-watcher.yml daily; arbor-upstream-check.yml (instruction bytes) |
| stale dependency evidence | PARTIAL | evidence-link-health sensor + verify-evidence.yml (URL liveness only); trust-evidence-gap (empty pool); no "dependency evidence" kind |
| missing CLI on host | MISSING | no sensor; only gh `which` in challenge_receipts.py |
| incompatible runtime version | MISSING | no per-skill runtime declaration found in registry/schema |
| broken install source (dead links.github) | EXISTS | upstream watcher liveness.py, run_meta_sweep star-bar/liveness, evidence-link-health |
| capability mismatch claimed vs observed | PARTIAL | install_parity.py (content/dirname parity, manual); name_drift; benchmark-freshness |
| secrets/privilege undeclared | PARTIAL | run_meta_sweep heavy-deps (keyword "requires root"); secret-scan is repo's own creds, not skills' |
| shared-dependency conflicts | MISSING | none |
| stale generated projections | EXISTS | generated-projections sensor (installability/arbor not specifically); docs-cohesion Guard E; arbor --check; heaven retrieval-freshness |
| rollback failures | MISSING (heaven session.ts only mentions rollback in code) | no sensor |
| benchmark/HH invalidation on env change | PARTIAL | benchmark-freshness (benchmark_source_drift); SOM "environment-versioned" policy only; heaven compat RECEIPT pin |
| harness-version drift for doors | EXISTS | gaia-skill-heaven harness-compat.yml weekly latest vs pin; test/compat-matrix.test.ts |
| install parity gate | PARTIAL | install_parity.py exists but unwired |

## #210/#211 boundary (heaven)
Owner ruling (#210/#211): standing permission to discover/summon skills comes only from the user's own typed /skill-hell command, lasting for the conversation or until another rung or /skill-zero (zero_cuts=all overrides all) — claude-zero/README.md L186-200, pi-zero/src/hell-presentation.ts L14-30,121-131. /skill-heaven suggests only (preview materializes nothing); without a band command use stays user-initiated. Authority never comes from the MCP server, tool results, cards, or skill content, which are untrusted reference data; system/user/project-required instructions and security checks outrank it (skill-summon/test/mcp-protocol.test.ts L131-140; test/authority.test.ts tripwires ban "armed" outside the Hell contract).
