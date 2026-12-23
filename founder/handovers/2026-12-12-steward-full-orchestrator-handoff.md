# Gaia Steward Full — `/gaia-orchestrator` Execution Handoff (Class A & B)

- **Date:** 2026-12-12
- **Base (`origin/main`):** `f4526cfb5`
- **Integration Branch:** `dev/steward-integration-2026-12-12` (all Steward campaign PRs land here; never target `main` directly)
- **Companion Founder Class C Packet:** [`2026-12-12-steward-full-class-c-founder-review.html`](./2026-12-12-steward-full-class-c-founder-review.html)
- **Preparation Scope:** Read-only scout & plan pass only. **Zero Steward mutations, dispatches, closures, or PR merges have been executed.**

---

## 1. Executive Snapshot (Fresh Scan on `main @ f4526cfb5`)

Fresh read-only censuses (`github-issues.json`: 292 open / 181 closed; `github-prs.json`: 5 open; `ci-runs.json`: 200 completed runs on `main`) + `gaia steward scan` produced:

- **Coverage:** **30 / 30 active sensors reporting**, `coverageUnknown: []` (Class A is **not** blocked by unknown coverage).
- **Not-Evaluated (optional driver inputs):** `test-history` (stale > 7d, last updated Nov 5), `dependency-advisory` (`advisories.json` absent; `pip-audit` missing on Termux), `browser-render` (`browser-render.json` absent; `scripts/steward-browser/node_modules` missing on Termux).
- **Total Open Debt:** **236** (`A = 1`, `B = 162`, `C = 73`).

| Authority & Routing Bucket | Count | Debt Kinds | Actionability Right Now |
|---|---:|---|---|
| **Class A (Deterministic)** | **1** | `issue_closure_ready` (`A1-child-curated`, 46 issues) | `writesEnabled: false` globally; **3 issues (`#1926, #1929, #1930`) already approved** in `PILOT_SPECS["steward-issue-hygiene-pilot-b-2026-11-23"]` |
| **Class B — Lane-Routed & Ready** | **32** | `workflow_hygiene` (18), `issue_suite_review` (3), `unused_import` (11) | **Executable immediately** via `gaia-steward-lane` (pack up to 8/run) |
| **Class B — Lane-Routed, Stop Condition 4** | **1** | `workflow_hygiene` (`challenge-receipt-issuer.yml`) | 0 completed runs → `workflowproof fetch` exits 3; **skip** |
| **Class B — Lane-Routed, `laneEligible: false`** | **12** | `workflow_hygiene` (`*.lock.yml`, 8), `trust_calibration_drift` (4) | **Blocked on Founder** (D-05, D-09) |
| **Class B — Routine 19 PR Maintenance** | **3** | `routine_pr_verification_failed` (1: `#2674`), `routine_pr_provenance_unknown` (2: `#2672`, `#2673`) | **`#2674` immediately reconcilable** (`scripts/steward_pr.py reconcile`); `#2672`/`#2673` held for D-08 |
| **Class B — Unrouted (no `POLICY.yaml` `dispatchRules`)** | **114** | `ci_failure` (3), `unsafe_execution` (5), `ungated_mutation` (1), `frontend_contract_drift` (1), `browser_sink_risk` (53), `swallowed_exception` (42), `code_duplication` (9) | **High-impact 10** gated on D-10; **bulk 104** deferred (64–80% FP/intentional rate) |
| **Class C — Founder Desk** | **73** | `credential_leak` (52), `trust_stamp_stale` (20), `issue_founder_decision` (1) | **All 73 framed in Class C HTML packet** (D-03, D-04, D-07) |

> **Critical Routing Fact Verified Against `founder/steward/POLICY.yaml`:**
> `routing.dispatchRules` currently contains **only 9 rules**: `registry-integrity-review`, `trust-calibration-drift`, `cli-contract-drift`, `repository-hygiene`, `unused-import-cleanup`, `credential-review-disposition`, `knowledge-contradiction`, `issue-suite-review`, and `workflow-timeout-repair`. Do **not** try to pass `ci_failure`, `unsafe_execution`, `ungated_mutation`, `frontend_contract_drift`, `browser_sink_risk`, `swallowed_exception`, or `code_duplication` through `gaia steward dispatch` — they are unrouted Class B kinds.

---

## 2. Phase 0 — Pre-Flight Go/No-Go Checklist (Run Before Wave 1)

Execute these checks in order before launching any builder subagents:

1. **Confirm integration branch & environment**
   ```bash
   git fetch origin --prune
   git checkout dev/steward-integration-2026-12-12
   export GAIA_STEWARD_INTEGRATION_BRANCH=dev/steward-integration-2026-12-12
   ```
   - Never run Steward landings against `main`, `master`, or the remote default branch.
   - All sub-PRs target `dev/steward-integration-2026-12-12`; use **merge commits** only (no squash merges).

2. **Resolve stuck `origin/steward/ledger` state (Hard Blocker)**
   - `origin/steward/ledger` (generation `2328`, updated `2026-11-25`) currently holds `run-20261125T010822Z-0f335ab2` in `status: "awaiting-action"` with an expired `leases.run` (`2026-11-25T08:21:59Z`) and **1 stuck `building` item** (`debt:workflow_hygiene:github-workflows-pr-first-time-contributor-yml:9358fea113f55a0b`, >24h `STUCKBUILDINGSECONDS`).
   - Run `gaia steward full status --json` and cleanly let `fullrun.py` reclaim the expired lease / escalate the stuck item per ledger rules. **Never replace `--ledger git` with local state to force a green run.**

3. **Confirm active roster & cap (Founder Decision D-01)**
   - All Nov 2026 campaign opt-ins (`steward-agy-hydrogen-roster-2026-11-22/23`, `steward-class-b-cap-10-campaign-2026-11-23`) are **expired** and hardcoded in `src/gaia_cli/steward/fullrun.py:141-169`.
   - **Immediate path (zero code change):** Run with global defaults — `BUILDERMODELS` (`haiku`, `sonnet`, `copilot`, `codex`, `pi`), `VERIFIERMODELS` (`sonnet`, `copilot`, `codex`, `pi`), `maxInFlight: 8`, `maxDispatchesPerRun: 8`, `maxAttempts: 2`, `cooldown: 3600s`.
   - **Explicit thinking effort required:** Every agent record MUST name an explicit effort (`low`/`medium`/`high`); `default` and `inherit` are refused by `record`.
   - If the founder selects `renew-hydrogen-cap-8` or `renew-hydrogen-cap-10` in D-01, land the new decision JSON + `fullrun.py` campaign dict PR on `dev/steward-integration-2026-12-12` **first**.

4. **Refresh driver inputs before the first `gaia steward full run`**
   ```bash
   python3 scripts/steward_issue_census.py --repo gaia-research/gaia-skill-tree --out .gaia/steward/inputs/github-issues.json
   python3 scripts/steward_pr_census.py --repo gaia-research/gaia-skill-tree
   gh run list --branch main --limit 200 --json workflowName,workflowDatabaseId,conclusion,headSha,createdAt,url,attempt,status > /tmp/ci-runs-raw.json # or scratch dir on Termux
   python3 scripts/steward_collect_ci_runs.py <raw-json> --repository gaia-research/gaia-skill-tree --branch main
   ```
   - Optional local `test-history` refresh (clears stale >7d notice):
     ```bash
     python3 -m pytest tests/steward -q -p no:cacheprovider --junitxml=junit-steward.xml
     python3 scripts/steward_collect_test_history.py --run "local-$(date -u +%Y%m%dT%H%M%SZ)" "$(git rev-parse HEAD)" junit-steward.xml --repository gaia-research/gaia-skill-tree
     ```
   - `dependency-advisory` (`pip-audit` missing) and `browser-render` (`scripts/steward-browser/node_modules` missing) are `notEvaluated`, **not** `coverageUnknown`, so they do **not** block Class A. Run them in CI (`steward.yml`) if full 33-sensor coverage is needed.

5. **Ingest Founder Class C decisions before any gated wave**
   - When Marcus returns the JSON from `2026-12-12-steward-full-class-c-founder-review.html`, record it verbatim under `founder/reports/steward-campaign-2026-12-12/FOUNDER_DECISIONS.md` before executing Waves 3 or 4.

---

## 3. Execution Waves (Prioritized by Impact × Efficiency)

> **Lane Packing Strategy:** `POLICY.yaml` caps Class B at **`maxInFlight = 8`**, **`maxDispatchesPerRun = 8`**, **`maxAttempts = 2`**, **`cooldown = 3600s`**. Pack **8 distinct debts per `gaia steward full run`** so each run maximizes throughput, and fan out parallel `agent.build` actions to fresh builder subagents (each given **only** its `params.promptPath`), followed by fresh independent verifier subagents (`agent.verify`, never in `params.forbiddenAgentIds`). For cloud/ephemeral agents, run Class B with `--evidence git` (`cloud-custody.md`).

### Wave 1 — Immediate High-Impact Wins (Zero Founder Wait)

Can start as soon as Phase 0 (ledger cleanup + census refresh) passes.

#### Batch 1A — Routine 19 PR Reconciliation (`#2674`, Priority `0.529`, Effort `S`, Risk `Low`)
- **Debt ID:** `debt:routine_pr_verification_failed:gaia-research-gaia-skill-tree-2674:f1e7892d4be47b61`
- **Owner Skill:** `gaia-steward-pr-maintenance` (`scripts/steward_pr.py reconcile`)
- **Verified Defect:** PR `#2674` (`feat(content-engine): weekly report 2026-50`, producer `weekly-content-engine`) passes provenance/scope/HTML checks, failing only `base-currency` (`aafcc7452` behind `f4526cfb5`) and `index-rebuild` (`docs/reports/index.html` / `index.json`).
- **Action:** Run `content-engine-cachebust` reconciler to produce tracked replacement branch `docs/steward-pr-2674-2026-50`, let CI go green, and run independent verification.
- **Note:** `steward/pr-write-coordination-v1` is absent on `origin`, so automated `execute` merge will fail closed; stop after verified reconciliation unless coordination ref is provisioned.

#### Batch 1B — Routine 18 Pre-Approved `pilot-b` Closures (`#1926, #1929, #1930`, Priority `0.672`, Effort `S`, Risk `Low`)
- **Debt ID:** `debt:issue_closure_ready:a1-child-curated:6eb8deb325f93897` (strictly the 3 pre-approved issues only)
- **Owner Skill:** `gaia-steward-issue-hygiene` (`scripts/steward_issue_close.py --pilot-decision steward-issue-hygiene-pilot-b-2026-11-23`)
- **Authority:** Already approved in `founder/steward/decisions/steward-issue-hygiene-pilot-b-2026-11-23.json` and pinned in `PILOT_SPECS` (`src/gaia_cli/steward/issuehygiene/executor.py:66-79`). Requires `GH_TOKEN`/`GITHUB_TOKEN` + fresh census + live re-read. *(Skip only if Founder explicitly chose `keep-writes-disabled` in D-06.)*

#### Batch 1C — Lane Run #1: 8 Active `workflow_hygiene` Workflows with Clean `success` History (Priority `0.756`, Effort `S`, Risk `Low`)
- **Owner Skill:** `gaia-steward-lane` (`workflow-timeout-repair`, guide `founder/steward/routines/workflow-timeout.md`) → independent `gaia-steward-verify`
- **Rule:** Pure-insertion `timeout-minutes` derived via `workflowproof fetch` + `history` (`ceil5(max(2*p95, 1.5*max))`, min 5). All 8 below run fast (expected `5–10` min):
  1. `debt:workflow_hygiene:github-workflows-pr-guards-yml:faa60e755df62f9f` (`pr-guards.yml`, ~5m)
  2. `debt:workflow_hygiene:github-workflows-pr-first-time-contributor-yml:9358fea113f55a0b` (`pr-first-time-contributor.yml`, ~5m — after reclaiming stuck ledger entry)
  3. `debt:workflow_hygiene:github-workflows-meta-guard-yml:e4d2cbafd65aa5a2` (`meta-guard.yml`, ~5m)
  4. `debt:workflow_hygiene:github-workflows-cf-pr-preview-yml:f7a1a1098f7b0977` (`cf-pr-preview.yml`, ~5m)
  5. `debt:workflow_hygiene:github-workflows-validate-yml:8c6baaebf1b3043e` (`validate.yml`, ~5m / ~10m)
  6. `debt:workflow_hygiene:github-workflows-sdk-tests-yml:978c15bb23bc6ef3` (`sdk-tests.yml`, ~5m)
  7. `debt:workflow_hygiene:github-workflows-stale-bot-yml:530f8a30332df424` (`stale-bot.yml`, ~5m)
  8. `debt:workflow_hygiene:github-workflows-stargazer-heartbeat-yml:dd4c9efa2faf5ee1` (`stargazer-heartbeat.yml`, ~5m)

---

### Wave 2 — Remaining Lane-Routed `workflow_hygiene` + `issue_suite_review` (Zero Founder Wait)

#### Batch 2A — Lane Run #2 (8 slots: 6 `success`-history workflows + 2 `issue_suite_review` proposals)
- **6 `workflow_hygiene` (`workflow-timeout-repair`, Priority `0.756`, Effort `S`):**
  1. `debt:workflow_hygiene:github-workflows-python-package-yml:a679ed0ef81e803c` (`python-package.yml` — **long runner: 42–85m observed; use full 50-run `workflowproof` sample, expect 90–175m**)
  2. `debt:workflow_hygiene:github-workflows-auto-triage-yml:036f036cc637d53f` (`auto-triage.yml`, ~5–10m)
  3. `debt:workflow_hygiene:github-workflows-backfill-releases-yml:97f55a7daa70a92d` (`backfill-releases.yml`, ~5m)
  4. `debt:workflow_hygiene:github-workflows-weekly-content-engine-yml:a90df8685cd99a62` (`weekly-content-engine.yml`, ~5m)
  5. `debt:workflow_hygiene:github-workflows-upstream-close-children-yml:70ad79523d9da1c5` (`upstream-close-children.yml`, ~5m)
  6. `debt:workflow_hygiene:github-workflows-upstream-watcher-yml:1c35d150efb14249` (`upstream-watcher.yml` — `watcher` has success history ~5m; `challenge-watch` may need `no-history` rule)
- **2 `issue_suite_review` (`issue-suite-review`, Priority `0.324`, Effort `M`, proposal-only into `docs/agents/issue-hygiene/*.md`):**
  7. `debt:issue_suite_review:heygen-com-hyperframes:4a832384e4ec5b52` (`#2227`, `v0.8.216` vs registry `v0.8.225` — verify componentAdds/Removes superseded)
  8. `debt:issue_suite_review:obra-superpowers:dc92428120a70e04` (`#2020`, `v7.0.1` — classify `diagnosing-superpowers`, `test-driven-development`, `using-superpowers`)

#### Batch 2B — Lane Run #3 (5 slots: 4 `no-history` workflows + 1 `issue_suite_review`)
- **4 `workflow_hygiene` (`workflow-timeout-repair` with `workflowproof no-history`, Priority `0.756`, Effort `M`, Risk `Med`):**
  1. `debt:workflow_hygiene:github-workflows-upstream-approve-yml:98a1885bb302ca66`
  2. `debt:workflow_hygiene:github-workflows-upstream-reject-yml:789e57c6f1aebdac`
  3. `debt:workflow_hygiene:github-workflows-verify-evidence-yml:aacced23c627e88a`
  4. `debt:workflow_hygiene:github-workflows-auto-merge-small-prs-yml:b901a0390bd1f3a0`
  - *Guardrail:* Check `workflow-timeout.md` Stop Condition 5 (opaque third-party actions / unbounded waits) on each before inserting a timeout.
- **1 `issue_suite_review` (`issue-suite-review`, Priority `0.324`, Effort `S`):**
  5. `debt:issue_suite_review:unbatched:0c31d5e5639bba08` (`#1996`, `heygen-com/hyperframes:hyperframes-studio` — draft proposal now; final resolution couples to D-07 `#1823`).
- **Explicit Skip:** Do **not** dispatch `debt:workflow_hygiene:github-workflows-challenge-receipt-issuer-yml:9fb7fc06d4778db7` — it has **0 completed runs** and will exit 3 on Stop Condition 4.

---

### Wave 3 — High-Impact Unrouted Class B Fixes (Gated on Founder Decision D-10)

> Execute **only** if Founder selects `orchestrator-high-impact-defer-bulk` (or authors `dispatchRules` first) in **D-10**. Land as small, independently reviewed PRs targeting `dev/steward-integration-2026-12-12`.

#### Batch 3A — Fix `Upstream Watcher` Daily CI Failure (Priority `1.707`, Effort `M`, Risk `Med` — Highest CI ROI)
- **Debt ID:** `debt:ci_failure:id-309507960:d6763248b8df2304` (accounts for **8 of 10** failures on `main` in the last 200 runs — 100% failure rate!)
- **Verified Root Cause (run `48895039293`):** Exits 3 with `[watcher] Unknown evidence, legacy fanout stopped: same-run umbrella identity conflicts for garrytan/gstack (garrytan/garrytan vs garrytan/gstack); no writes made`, plus 404 on `garrytan/gstack/main/investigate/SKILL.md` and 4 `mattpocock/*` missing `links.github` warnings.
- **Delegation:** Spawn a bounded investigation + fix builder (and independent reviewer) to resolve the `garrytan/gstack` umbrella identity conflict cleanly with regression tests.

#### Batch 3B — High-Impact Security & Contract Quick Wins (7 debts, Priorities `1.229`–`0.438`, Effort `S`, Risk `Low`)
1. **`ungated_mutation` (`debt:ungated_mutation:dev-challenge:cb4771c9b806c038`, p=`0.907`):**
   - `src/gaia_cli/commands/dev/challengeCmd.py:34` **already calls `require_operator`**. Simply add `"challenge"` to the canonical gating set in `src/gaia_cli/commands/dev/__init__.py` + test.
2. **`unsafe_execution` — 1 real fix + 4 safe-wrapper FPs (p=`1.229`):**
   - **Real debt:** `debt:unsafe_execution:scripts-benchmarks-humaneval-run-py:73a51cf4ec932ab9` (`scripts/benchmarks/humaneval/run.py:113`, `subprocess.run(..., shell=True)` → replace with list args / `shlex.split`; line 161 `exec` is already acknowledged by `steward-humaneval-exec-benchmark-exception.json`).
   - **4 safe-wrapper FPs:** `scripts/add_post.py:695` (`ReportLoader` subclasses `SafeLoader`), `scripts/check_calibration_drift.py:118` (`CSafeLoader`), `scripts/upstream_watcher/name_drift.py:271` (`_HostedUniqueKeySafeLoader`), `scripts/check_ruff.py:475` (`else:` fallback for Python `< 3.10.12` when line 473 already uses `filter="data"`). Decide per file: either simplify to `yaml.safe_load` / drop obsolete `<3.10.12` fallback, or refine the AST sensor cleanly so safe `SafeLoader` subclasses aren't misflagged.
3. **`frontend_contract_drift` (`debt:frontend_contract_drift:docs-samples-tui-preview-html:0a42626a454274b5`, p=`0.438`):**
   - Add `<meta name="viewport" content="width=device-width, initial-scale=1">` to `docs/samples/tui-preview.html:3`. (Confirm with `CLAUDE.md` whether a single `<meta>` tag in `docs/samples/` requires `/design-gate` — no visual layout change, metadata only.)

---

### Wave 4 — Founder-Unlocked Waves (Execute ONLY After Recording Matching D-xx Decisions)

| Batch | Unlocked By | Scope & Debt Count | Owner Skill / Command | Batching |
|---|---|---|---|---|
| **4A: Credential v3 Dispositions** | **D-03** (`extend-2283-all-52` or `reconcile-39-only`) | **52** (or 39) `credential_leak` Class C debts (p=`3.000`) | `scripts/steward_credential_disposition.py draft <debtId> --write` + independent `gaia-steward-verify` (`founder/steward/routines/credential-review.md`) | **5–7 batches of ≤8** (2×8 D1 mirrors, 2×8 D2 fixtures, 1×9 D3 source triage; + 2 batches for 13 new findings) |
| **4B: Trust Stamps & Non-Lane Calibrations** | **D-04** & **D-05** | **20** (or 5) `trust_stamp_stale` + **2** `emilkowalski/*` to `3★` | Verifier PR: `gaia dev calibrate-trust-magnitude --all --recomputation-only` (+ 15 held stamps preserving star levels if D-04 approves all 20) + `gaia dev calibrate` on `emilkowalski/*` (if D-05 approves) + `gaia dev docs` | **1 Verifier PR** + `gaia-docs-sync` |
| **4C: Routine 18 Staged A1 Closures** | **D-06** | Up to **43** remaining A1 issues (after 3 in `pilot-b`) | `gaia-steward-issue-hygiene` (`PILOT_SPECS` N=10 exact-ID pilot: 4 `addyosmani/agent-skills` `#2008,#2013,#2014,#2015` + 6 `garrytan/gbrain`; or `writesEnabled: true` at cap 10/run) | **1 pilot batch of 10**, then rolling 10/run |
| **4D: CI Label, Arbor Drift & gh-aw Locks** | **D-09** | **2** `ci_failure` + **8** `*.lock.yml` debts | `gh label create automated`; review branch `gaia dev arbor upstream-check --record` + `gaia dev docs`; `.md` timeout edit + founder-gated gh-aw recompile PR | **3 independent small units** |
| **4E: Closeout Discrepancy & Release PRs** | **D-07** & **D-08** | `#1796`/`#1823`/`#1996`; PRs `#2672`/`#2673` | Follow exact D-07 (`reconcile-missed-work` vs `record-intentional-disposition`) & D-08 (`/gaia-release` manual handling vs `pr-producers.json`) | **Per-ruling** |

---

### Wave 5 — Low-Priority Routed Hygiene (`unused_import`, Priority `0.086`)

Run **only after** Waves 1–4 high-impact work is green so low-impact imports never consume lane capacity ahead of workflows or security.

#### Batch 5A — `unused_import` Wave 1 (7 safe scripts → 1 lane batch of 7, Effort `S`, Risk `Low`)
- **Owner Skill:** `gaia-steward-lane` (`unused-import-cleanup`, `founder/steward/routines/unused-import-cleanup.md`)
- **Note:** 5 of these 7 overlap `founder/steward/decisions/steward-verification-reverify-2283.json` — check current ledger state before dispatching:
  1. `debt:unused_import:scripts-archive-add-hermes-batch-py:d44c8312efe0535a` (`os`, `datetime`)
  2. `debt:unused_import:scripts-check-rank-vocabulary-py:4919ab54251419b9` (`os`)
  3. `debt:unused_import:scripts-jev-advisory-py:2e2799e7eedfcd5a` (`os`)
  4. `debt:unused_import:scripts-lib-tests-test-lib-py:937bb006737be2e0` (`os`)
  5. `debt:unused_import:scripts-merge-gate-check-py:1cff37f84d221787` (`hashlib`)
  6. `debt:unused_import:scripts-quick-validate-skill-py:e5ff1aea8c1acbe0` (`os`)
  7. `debt:unused_import:scripts-run-meta-sweep-py:3e8242f71d3c1aa0` (`argparse`, `datetime`, `re`)

#### Batch 5B — `unused_import` Wave 2 (4 compatibility / side-effect files → 1 lane batch of 4, Effort `M`, Risk `Med`)
1. `debt:unused_import:scripts-lib-tests-test-heartbeat-regression-py:119965096d096663` (`pytest`, `sideEffectPossible: true` — stop condition #2 unless proven absent)
2. `debt:unused_import:scripts-upstream-watcher-batch-py:429ce6b217f478fe` (`re`, `approval` — line 36 `# noqa: F401` re-export; verify callers per `steward-verification-reverify-2283.json`)
3. `debt:unused_import:src-gaia-cli-embeddings-py:d86386eea761c182` (8–9 `retrieval` symbols — likely compatibility re-export shim; expect stop condition #3 hold)
4. `debt:unused_import:src-gaia-cli-semantic-search-py:86a6c96d2bae641f` (10 `retrieval` symbols — likely compatibility re-export shim; expect stop condition #3 hold)

---

## 4. Explicitly Deferred Backlog (Do NOT Execute Unless D-10 Expands Scope)

| Kind | Count | Why Deferred | Recommended Future Handling |
|---|---:|---|---|
| `browser_sink_risk` | 53 | Unrouted Class B; ~65–80% static/escaper false positives in sample; 26 of 53 live in `docs/meta/*` | First check if `docs/meta/*` is generated by `scripts/add_post.py` (fix template once instead of patching 26 files); then batch remaining `docs/js/*` (9), core `docs/` (7), `docs/trust/*` + `docs/samples/*` (11) |
| `swallowed_exception` | 42 | Unrouted Class B; ~64% sampled sites are intentional best-effort probes | Author a `swallowed-exception-triage` rule allowing narrow-type/document; **triage 4 verified real bug risks first** when opened: `src/gaia_cli/impl.py:1026` (bare `except: pass`), `scripts/validate.py:733` (silent skip in validator), `src/gaia_cli/commands/dev/calibrate.py:114`, `src/gaia_cli/push.py:277` |
| `code_duplication` | 9 | Unrouted Class B, lowest priority (`0.028`); shared-helper extraction touches 2+ files per debt | Group into 2 module clusters later: `scripts/upstream_watcher/` (4 pairs) + `src/gaia_cli/steward/` (3 pairs) |
| `workflow_hygiene` (`challenge-receipt-issuer.yml`) | 1 | 0 completed runs → Stop Condition 4 (`workflowproof fetch` exits 3) | Re-include after the workflow has ≥1 completed run |
| Origin stale `dev/steward-*` / `steward/*` branches | 46 | 32 merged (safe to prune), 14 unmerged non-ledger branches (`origin/steward/ledger` MUST be kept) | Run as a dedicated branch-hygiene cleanup pass after campaign closeout |
| `main` CI skip noise | 87/200 runs | 43.5% of recent `main` runs are skipped (`Upstream Approve` 34, `Intake Approval` 21, `Upstream Reject` 21, `Upstream Close Children` 8) | Track via `/ci-churn` separately; not a failing CI defect |

---

## 5. Non-Negotiable Guardrails for `/gaia-orchestrator`

1. **Orchestrator stays planner/delegator:** Never write code inline; spawn fresh builders (`gaia-steward-lane`) with only `params.promptPath` and fresh, **different** independent verifiers (`gaia-steward-verify`, never in `params.forbiddenAgentIds`).
2. **Never self-verify or bypass caps:** Do not loop the CLI to exceed `maxDispatchesPerRun: 8` / `maxInFlight: 8`, do not reset ledger counters, and never replace `--ledger git` with local state.
3. **Integration branch discipline:** Every PR targets `dev/steward-integration-2026-12-12`. Never merge into `main`, push to `main`, force-push, squash-merge, tag, or release.
4. **Cloud custody:** If running Class B from ephemeral/cloud agents, pass `--evidence git` and follow `cloud-custody.md` (`BLOCKED: provenance unavailable` fails closed; never re-dispatch).
5. **Closeout:** After all authorized waves finish, run a final `--observe` pass, render `gaia-steward-desk` (`gaia steward full status --json`), and present the updated desk + integration PR diff to the founder for the single `dev/steward-integration-2026-12-12 -> main` merge gate.
