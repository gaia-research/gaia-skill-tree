# GAIA Pre-December 6 PR Reconciliation Campaign Ledger

- **Campaign ID:** `20261206-gaia-pr-reconciliation`
- **Snapshot Captured:** `2026-12-06T15:41:40Z`
- **Orchestrator:** Neon | **Worker:** Hydrogen | **Independent Reviewer:** `pi-reviewer` (`openai-codex/gpt-6.1-terra:high`)

## G0 Mandatory Tooling Receipts

1. **Skill Heaven Agent Plugin (`skill-heaven` v0.1.3)**
   - Source: `https://gaia-research.github.io/gaia-skill-heaven/install-agent-plugin.sh` (upstream `gaia-research/gaia-skill-heaven` `main` @ `d008b67`)
   - Installed: `~/.gemini/config/plugins/skill-heaven`
   - `agy plugin list`: `skill-heaven (enabled, 0.1.3)` — `5 skills, 1 MCP server`
   - `agy plugin validate`: passed (`skills 5`, `mcpServers 1`)
   - Live Agy `/skill-heaven:summon` probe: `scratch/g0-skill-heaven-summon-probe.jsonl` (`call_mcp_tool` `skill-heaven_skill-summon/summon` `DONE`, materialized `t3dotgg/modernize`)
   - Live Agy `/skill-heaven:skill-ultra` + `campaign` probe: `scratch/g0-skill-ultra-cmd-probe.jsonl` (`expanded_commands: [skill-heaven:skill-ultra]`, `campaign` callable via `skill-heaven_skill-summon`)
2. **Theo's PR Tooling (`t3dotgg/tstack`)**
   - Source: `https://github.com/t3dotgg/tstack` (`main` @ `1a1d7b076a633d31a33b2f3b984b7f9a9351246d`)
   - Installed in Agy global skills: `~/.gemini/config/skills/` (`babysit-pr`, `catch-up`, `council`, `file-pr`, `full-send`, `full-stop`, `leaving-pr-comments`, `modernize`, `sol-loop`, `takeover`)
   - `pr-wait --help` exits 0 after local shebang repair
   - Live Agy skill discovery probe: `scratch/g0-skill-ultra-probe.jsonl`
3. **Independent Reviewer (`pi-reviewer`)**
   - `pi` v1.7.0 + `pi-reviewer` shebangs repaired for local PATH; symlinked at `~/.local/bin/pi-reviewer`
   - Model: `openai-codex/gpt-6.1-terra:high`
   - Live read-only smoke test: `scratch/g0-pi-reviewer-smoke.json` (`exit_code: 0`, `Status: clean`)

## Excluded Five-Rule Governance Campaign PRs (Out of Scope)

- `gaia-security#3`, `gaia-skill-tree#2669`, `gaia-operator#12`, `gaia-research#351`, `agent-playbook#9`, `skill-cost#17`, `marketing-tasks#321`

## Chronological 30-PR Live Inventory (Initial Snapshot)

| # | Created | Repository / PR | State | Draft | Mergeable | Checks (Fail) | Head SHA | Target |
|---|---|---|---|---|---|---|---|---|
| 1 | 2026-09-14 | [skill-context-diet#7](https://github.com/gaia-research/skill-context-diet/pull/7) | OPEN | False | UNKNOWN/UNKNOWN | 0 (0) | `fbd4cf5` | Rule-preserving, any-size context optimization |
| 2 | 2026-10-10 | [skill-cost#8](https://github.com/gaia-research/skill-cost/pull/8) | OPEN | True | CONFLICTING/DIRTY | 0 (0) | `89813cf` | External offline regression test contribution |
| 3 | 2026-11-06 | [gaia-operator#9](https://github.com/gaia-research/gaia-operator/pull/9) | OPEN | False | UNKNOWN/UNKNOWN | 1 (0) | `261c28c` | Interactive marketing publishing authorization |
| 4 | 2026-11-08 | [gaia-research#326](https://github.com/gaia-research/gaia-research/pull/326) | OPEN | False | MERGEABLE/CLEAN | 4 (0) | `6237321` | Cloudflare workflow durability |
| 5 | 2026-11-08 | [gaia-research#329](https://github.com/gaia-research/gaia-research/pull/329) | OPEN | False | MERGEABLE/CLEAN | 3 (0) | `265f6c1` | Worker resource-limit mitigation |
| 6 | 2026-11-08 | [gaia-research#330](https://github.com/gaia-research/gaia-research/pull/330) | OPEN | False | MERGEABLE/CLEAN | 1 (0) | `cd6c2b9` | Independent review of #326 and #329 |
| 7 | 2026-11-12 | [agent-playbook#3](https://github.com/gaia-research/agent-playbook/pull/3) | OPEN | False | UNKNOWN/UNKNOWN | 0 (0) | `fef771e` | Hydrogen migration guidance |
| 8 | 2026-11-13 | [gaia-skill-heaven#254](https://github.com/gaia-research/gaia-skill-heaven/pull/254) | OPEN | False | UNKNOWN/UNKNOWN | 13 (0) | `1d4d05c` | Hono dependency security update |
| 9 | 2026-11-20 | [gaia-research#338](https://github.com/gaia-research/gaia-research/pull/338) | OPEN | False | MERGEABLE/CLEAN | 2 (0) | `bbc1f0a` | Skill Tree redesign candidate assets |
| 10 | 2026-11-23 | [gaia-skill-tree#2493](https://github.com/gaia-research/gaia-skill-tree/pull/2493) | OPEN | True | MERGEABLE/BEHIND | 15 (1) | `1cc8202` | Interim weekly watcher |
| 11 | 2026-11-23 | [gaia-skill-tree#2506](https://github.com/gaia-research/gaia-skill-tree/pull/2506) | OPEN | True | CONFLICTING/DIRTY | 13 (0) | `56d5c83` | Founder decision packet containing 34 cards |
| 12 | 2026-11-25 | [gaia-skill-tree#2525](https://github.com/gaia-research/gaia-skill-tree/pull/2525) | OPEN | True | CONFLICTING/DIRTY | 13 (0) | `977d31c` | Outstanding documentation changes |
| 13 | 2026-11-25 | [gaia-research#340](https://github.com/gaia-research/gaia-research/pull/340) | OPEN | False | MERGEABLE/CLEAN | 4 (0) | `15cdaa3` | Craft registry synchronization repair |
| 14 | 2026-11-25 | [marketing-tasks#311](https://github.com/gaia-research/marketing-tasks/pull/311) | OPEN | False | MERGEABLE/CLEAN | 3 (0) | `6951fae` | Syndication repair |
| 15 | 2026-11-25 | [gaia-skill-tree#2526](https://github.com/gaia-research/gaia-skill-tree/pull/2526) | OPEN | False | MERGEABLE/BEHIND | 15 (0) | `fd95764` | Watcher envelope settlement |
| 16 | 2026-11-25 | [gaia-research#341](https://github.com/gaia-research/gaia-research/pull/341) | OPEN | False | MERGEABLE/CLEAN | 2 (0) | `11a740b` | Consolidated CI repair campaign report |
| 17 | 2026-11-25 | [skill-cost#15](https://github.com/gaia-research/skill-cost/pull/15) | OPEN | False | MERGEABLE/UNSTABLE | 2 (1) | `d3afda3` | Gemini and Pi cost accounting corrections |
| 18 | 2026-11-26 | [gaia-research#342](https://github.com/gaia-research/gaia-research/pull/342) | OPEN | True | CONFLICTING/DIRTY | 3 (0) | `dd78aad` | BM25F research publication |
| 19 | 2026-11-26 | [gaia-research#343](https://github.com/gaia-research/gaia-research/pull/343) | OPEN | False | MERGEABLE/CLEAN | 2 (0) | `d314eec` | Observatory floor candidate |
| 20 | 2026-11-26 | [gaia-research#344](https://github.com/gaia-research/gaia-research/pull/344) | OPEN | False | MERGEABLE/CLEAN | 1 (0) | `19e62d0` | WebP-only asset production policy |
| 21 | 2026-11-27 | [gaia-skill-heaven#293](https://github.com/gaia-research/gaia-skill-heaven/pull/293) | OPEN | True | UNKNOWN/UNKNOWN | 16 (0) | `9b96639` | Theme-switching feasibility NO-GO report |
| 22 | 2026-11-29 | [gaia-skill-tree#2566](https://github.com/gaia-research/gaia-skill-tree/pull/2566) | OPEN | True | CONFLICTING/DIRTY | 23 (0) | `6fd11f0` | Arbor dependency intelligence audit |
| 23 | 2026-11-29 | [gaia-skill-heaven#302](https://github.com/gaia-research/gaia-skill-heaven/pull/302) | OPEN | True | UNKNOWN/UNKNOWN | 16 (0) | `297f6be` | Environment preparation and consent UX |
| 24 | 2026-12-01 | [gaia-skill-heaven#305](https://github.com/gaia-research/gaia-skill-heaven/pull/305) | OPEN | False | UNKNOWN/UNKNOWN | 13 (0) | `cf348bb` | React Router dependency update |
| 25 | 2026-12-02 | [gaia-skill-tree#2660](https://github.com/gaia-research/gaia-skill-tree/pull/2660) | OPEN | True | MERGEABLE/CLEAN | 19 (0) | `2228734` | Arbor I foundational campaign |
| 26 | 2026-12-02 | [gaia-research#349](https://github.com/gaia-research/gaia-research/pull/349) | OPEN | True | CONFLICTING/DIRTY | 1 (0) | `57531c9` | Arbor research pipeline and experiments |
| 27 | 2026-12-02 | [gaia-skill-tree#2661](https://github.com/gaia-research/gaia-skill-tree/pull/2661) | OPEN | True | MERGEABLE/BEHIND | 21 (2) | `2e8861e` | Steward inheritance of documentation routines |
| 28 | 2026-12-02 | [gaia-skill-heaven#307](https://github.com/gaia-research/gaia-skill-heaven/pull/307) | OPEN | True | UNKNOWN/UNKNOWN | 16 (0) | `41b0497` | Arbor Tree identity integration |
| 29 | 2026-12-03 | [gaia-skill-heaven#309](https://github.com/gaia-research/gaia-skill-heaven/pull/309) | OPEN | True | UNKNOWN/UNKNOWN | 16 (0) | `f6264ad` | Founder Skill Ultra PASS ledger |
| 30 | 2026-12-03 | [gaia-skill-heaven#311](https://github.com/gaia-research/gaia-skill-heaven/pull/311) | OPEN | True | UNKNOWN/UNKNOWN | 16 (0) | `8cead30` | Claude Zero Bench research launcher |

## November Closeout Historical Reference (`gaia-skill-tree`)

- **PyPI `gaia-cli`:** latest stable `10.0.0`, recent `7.8.1, 8.0.0, 8.12.0, 8.25.0, 8.29.1, 8.8.2, 9.0.0, 9.4.0, 9.5.0, 9.5.1`
- **GitHub latest release:** `v10.0.1` (prerelease=`True`, published=`2026-12-02T23:30:53Z`)

| PR | State | Base | Merged At | Title |
|---|---|---|---|---|
| [#2556](https://github.com/gaia-research/gaia-skill-tree/pull/2556) | MERGED | `main` | `2026-12-02T20:40:53Z` | November 2026 closeout — Phase II: November Meta reappraisal (meta aggregate) |
| [#2629](https://github.com/gaia-research/gaia-skill-tree/pull/2629) | MERGED | `dev/november-2026-meta` | `2026-12-02T09:22:35Z` | docs(closeout): dispositions ledger for DEF-1..6 and HOLD-001..086 |
| [#2667](https://github.com/gaia-research/gaia-skill-tree/pull/2667) | MERGED | `main` | `2026-12-02T23:39:13Z` | docs(closeout): Phase D record, v10.0.0 release and final cost (EPIC #2527) |
| [#2587](https://github.com/gaia-research/gaia-skill-tree/pull/2587) | CLOSED | `main` | `None` | Jev: single on/off switch with fallback; drop the monthly dollar envelope (DEF-3, #2527) |
| [#2665](https://github.com/gaia-research/gaia-skill-tree/pull/2665) | MERGED | `main` | `2026-12-02T22:54:23Z` | Jev: single on/off switch with fallback; drop the monthly dollar envelope (DEF-3, #2527) |
| [#2666](https://github.com/gaia-research/gaia-skill-tree/pull/2666) | MERGED | `main` | `2026-12-02T23:23:29Z` | chore(auto): release v10.0.1 [skip-gen] |
| [#2586](https://github.com/gaia-research/gaia-skill-tree/pull/2586) | CLOSED | `main` | `None` | infra(upstream): change sensor and trace ledger (DEF-2, #2527) |
| [#2611](https://github.com/gaia-research/gaia-skill-tree/pull/2611) | CLOSED | `main` | `None` | fix(install): commit-pinned links.github fail to install (git clone -b <sha>) |
| [#2609](https://github.com/gaia-research/gaia-skill-tree/pull/2609) | MERGED | `schema/dec01-support-former-id` | `2026-12-02T03:03:30Z` | cli(support): gaia dev support migrate|add|rm|list, rm cascade, installer fixes (HOLD-047) |
| [#2565](https://github.com/gaia-research/gaia-skill-tree/pull/2565) | CLOSED | `main` | `None` | feat(arbor): propose Sol Loop x Auto Office pair drafts (edge declaration + 2 observations) |
| [#2589](https://github.com/gaia-research/gaia-skill-tree/pull/2589) | MERGED | `main` | `2026-12-01T06:15:52Z` | feat(arbor): Auto Office x Sol Loop pair findings (declaration, 2 observations, founder reading) + observed-relation labels |
| [#2657](https://github.com/gaia-research/gaia-skill-tree/pull/2657) | MERGED | `dev/november-2026-meta` | `2026-12-02T17:18:51Z` | docs(closeout): founder ruling on #2645 frozen residual; merge message synced |

## Skill Ultra Campaign Plan

- **Receipt Log:** `scratch/skill-ultra-campaign-plan.jsonl`
- **Goal:** Plan the GAIA Pre-December 6 PR Reconciliation Campaign (20261206-gaia-pr-reconciliation) covering 30 open PRs across 8 gaia-research repos (skill-context-diet, skill-cost, gaia-operator, gaia-research, agent-playbook, gaia-skill-heaven, gaia-skill-tree, marketing-tasks), excluding the 7 December 6 five-rule governance PRs, organized into 7 dependency-aware phases with skill reconnaissance across 9 capability areas.
- **Strategy:** Dependency-ordered seven-phase reconciliation loop across 30 pre-December-6 PRs (excluding the 7 Dec-6 five-rule governance PRs). For each PR unit: (1) PR archaeology — inspect base branch, merge-base against fresh origin/main, existing commits, and superseding changes; (2) branch modernization/rebase & dependency resolution; (3) targeted regression testing (Vitest/Pytest/Workers/Next.js) and security verification; (4) independent code review and cross-repo compatibility check; (5) ledger receipt capture an…

### Phase 1: Phase A: Pricing, dependencies & compatibility (`rung=med`)
- `t3dotgg/tstack` — Start of every Phase A PR unit for PR archaeology, stack/base inspection, and reconciliation triage.
- `t3dotgg/modernize` — When rebasing stale Phase A PR branches onto fresh origin/main before dependency/test runs.
- `addy-osmani/security-and-hardening` — During dependency resolution, lockfile updates, and supply-chain verification on skill-cost, skill-context-diet, and gaia-skill-heaven.
- `addy-osmani/code-review-and-quality` — Before marking any Phase A PR unit review-ready.
- `ruvnet/github-multi-repo` — After rebasing pricing/compatibility changes across skill-context-diet, skill-cost, agent-playbook, and gaia-skill-heaven.

### Phase 2: Phase B: Cloudflare & Worker durability (`rung=high`)
- `t3dotgg/modernize` — First step on gaia-research#326, #329, and #330 to rebase Worker branches cleanly onto current main.
- `t3dotgg/babysit-pr` — While monitoring CI builds, preview checks, and review threads on Worker durability PRs.
- `vercel-labs/vercel-react-best-practices` — During review and regression testing of Next.js App Router and edge runtime durability changes.
- `addy-osmani/ci-cd-and-automation` — When validating build/deploy pipelines and wrangler/Next.js CI workflows.
- `garrytan/canary` — During deployment durability verification and rollback readiness checks for gaia-research edge routes.

### Phase 3: Phase C: Nov 25 CI repair campaign (`rung=med`)
- `t3dotgg/tstack` — During PR archaeology and reconciliation across the 5 Nov 25 CI repair PRs in 3 repos.
- `t3dotgg/modernize` — When rebasing Nov 25 CI repair branches onto post-Phase-A/B main.
- `ruvnet/github-workflow-automation` — When inspecting and repairing GitHub Actions workflow definitions across gaia-research, marketing-tasks, and gaia-skill-tree.
- `mattpocock/diagnosing-bugs` — When isolating root causes of flaky or broken CI jobs instead of patching symptoms.
- `0xdarkmatter/pytest-patterns` — When verifying Python/Pytest suites alongside Node/Vitest checks in CI repair PRs.

### Phase 4: Phase D: Steward & documentation inheritance + November closeout (`rung=low`)
- `t3dotgg/tstack` — At intake of each steward/closeout PR to verify what landed on main vs. what remains open.
- `t3dotgg/modernize` — When rebasing documentation and steward inheritance PRs before closeout verification.
- `mbtiongson1/gaia-docs-sync` — When checking documentation inheritance consistency across gaia-skill-tree and gaia-skill-heaven.
- `caioribeiroclw-pixel/evidence-attestation` — When assembling November closeout receipts and campaign ledger entries.
- `mbtiongson1/gaia-audit` — Final closeout audit of steward records and repo-boundary compliance.

### Phase 5: Phase E: Creative assets, policy & publication (`rung=high`)
- `t3dotgg/tstack` — During PR archaeology and merge-readiness checks across the 5 creative/policy PRs.
- `mattpocock/code-review` — During independent editorial, skill-file, and policy review of blog and publication diffs.
- `obra/receiving-code-review` — When addressing existing PR review comments and policy feedback without silent regressions.
- `mbtiongson1/gaia-audit` — When verifying asset ledger integrity, thumbnail policy, and lexicon/brand compliance on gaia-research#338/#342/#343/#344 and gaia-skill-heaven#293.

### Phase 6: Phase F: Interactive publishing authorization (`rung=xhigh`)
- `addy-osmani/security-and-hardening` — Primary security verification pass on gaia-operator#9 authorization flows, credential boundaries, and privilege checks.
- `intelligentcode-ai/security-engineer` — Deep threat-modeling and attack-surface analysis of interactive publishing authorization paths.
- `langgenius/backend-code-review` — Line-by-line backend authorization logic and failure-mode review on gaia-operator#9.
- `garrytan/review` — Final independent adversarial code review before human authorization sign-off.

### Phase 7: Phase G: Arbor coordinated release & Claude Zero Bench (`rung=high`)
- `t3dotgg/tstack` — Reconciling merge order and PR dependencies across the 6 coordinated Arbor and Claude Zero Bench PRs.
- `t3dotgg/modernize` — Final rebase of all 6 release/benchmark PRs onto post-Phase-F main immediately before release checks.
- `garrytan/ship` — Running coordinated release readiness checklists across Arbor and Claude Zero Bench PRs.
- `garrytan/land-and-deploy` — Verifying post-merge deployment readiness and smoke-check gates for the coordinated release.
- `garrytan/testing` — Executing full cross-repo regression test passes before Arbor release cutover.
- `obra/verification-before-completion` — Before recording any Claude Zero Bench metric or marking a Phase G PR release-ready.
- `caioribeiroclw-pixel/evidence-attestation` — Compiling the final campaign ledger and Arbor release evidence packet.


## Wave 1 Reconciled Dispositions (9 / 30 Finalized)

| # | Repository / PR | Target | Disposition | Live State | Head / Merge SHA | Independent Review (`pi-reviewer`) & Verification |
|---|---|---|---|---|---|---|
| 1 | `skill-context-diet#7` | Rule-preserving, any-size context optimization | **SHIP** | **MERGED** | `e32c2b7` -> merged `530798d734df2e19b4dbbdb62258de67e699ca5b` | `scratch/reviews/skill-context-diet-pr7-v4.json` (`Status: clean`); 24/24 pytest + `node --check *.workflow.js` + `bash -n install.sh` + CI green via `pr-wait` |
| 2 | `skill-cost#8` | External offline regression test contribution (`@1nfernet`) | **SUPERSEDED** | **CLOSED** | `89813cf` -> ported via `skill-cost#19` (`178c657` -> merged `c15c6b1c42e25e18851b151e1f50e20d18d9b5a3`) | `scratch/reviews/skill-cost-pr8-successor-v1.json` (`Status: clean`); 173/173 unittest + `Offline tests / test (3.14)` SUCCESS; contributor attribution preserved |
| 4 | `gaia-research#326` | Cloudflare workflow durability | **FOUNDER DECISION (`FD-01`)** | **OPEN** | `6237321` | `gh secret list` lacks `CLOUDFLARE_API_TOKEN`/`CLOUDFLARE_ACCOUNT_ID`; `cloudflare-workers-and-pages` Git Integration still active; `/api/version` returns 404; status comment posted |
| 5 | `gaia-research#329` | Worker resource-limit mitigation | **SUPERSEDED** | **CLOSED** | `265f6c1` | `main` `app/research/orchestration-guide/page.tsx` exports `dynamic="force-static"` + `revalidate=false`; production returns HTTP 200 with `x-nextjs-prerender: 1` for document & RSC/prefetch requests |
| 6 | `gaia-research#330` | Independent review of #326 and #329 | **SUPERSEDED** | **CLOSED** | `cd6c2b9` | Historical review artifact bound to `95647f9` / `9aea677`; superseded by `#326` (`FD-01`) and closed `#329` |
| 7 | `agent-playbook#3` | Hydrogen migration guidance | **SHIP** | **MERGED** | `ebc5f5a` -> merged `bbe85f45fdaed98863e83c9a5122bd9d2441dc01` | `scratch/reviews/agent-playbook-pr3-modern-v2.json` (`Status: clean`); reconciled onto `origin/main` (`e0ff86a`) dropping already-shipped `#5`/`#7`/`#9` hunks |
| 8 | `gaia-skill-heaven#254` | Hono dependency security update (4.13.13 -> 4.13.18) | **SHIP** | **MERGED** | `1d4d05c` -> merged `af4f889f8ddbf77b4d13dae58cb3d588ab9161bc` | `scratch/reviews/gaia-skill-heaven-pr254-1d4d05c-v2.json` (`Status: clean`); 12/12 CI checks green |
| 17 | `skill-cost#15` | Gemini & Pi cost accounting corrections | **SHIP** | **MERGED** | `71971fe` -> merged `b17a656f223bb43263a43ae7c1a8d11081b36c9e` | `scratch/reviews/skill-cost-pr15-v11.json` (`Status: clean`); 171/171 unittest + `bash -n install.sh` + `Offline tests / test (3.14)` SUCCESS (`test (3.8)` pre-existing Ubuntu 26.04 failure matches `main`) |
| 24 | `gaia-skill-heaven#305` | React Router dependency update (7.18.2 -> 7.18.7) | **SHIP** | **MERGED** | `cf348bb` -> merged `aaada37baba08ef2a0580ddaeb1bb77f6c67f430` | `scratch/reviews/gaia-skill-heaven-pr305-cf348bb.json` (`Status: clean`); 12/12 CI + post-merge `main` + Pages deploy + CodeQL SUCCESS |

## November Closeout Verified Facts (`gaia-skill-tree`)

- **DEF-3 (`#2665` Jev switch):** `gh variable list` confirms `GAIA_JEV_ENABLED=true` is already configured and read directly by `.github/workflows/jev-advisory.yml` (weekly runs green, `TYPESAFE_API_KEY` set).
- **PyPI `v10.0.1` Promotion (`FD-02`):** GitHub release `v10.0.1` (`#2666`, published `2026-12-02T23:30:53Z`) remains a `prerelease`, while PyPI `gaia-cli` latest stable is `10.0.0`. Queued as `FD-02` for founder decision artifact.
- **DEF-2 (`#2586`) & `HOLD-039..084`:** Closed-unmerged DEF-2 and held backlog items remain undisturbed.
- **Operational Reminder (`R3` from `#2506`):** Rotate/replace `RELEASE_PAT` on `gaia-research/gaia-skill-tree` (secret admin action outside agent permissions; tracked alongside founder decisions).

## Wave 2 + Wave 3 + Wave 4 Reconciled Dispositions (30 / 30 Finalized)

| # | Repository / PR | Target | Disposition | Live State | Head / Merge SHA | Independent Review (`pi-reviewer`) & Verification |
|---|---|---|---|---|---|---|
| 3 | `gaia-operator#9` | Interactive marketing publishing boundary | **FOUNDER DECISION (`FD-05`)** | **OPEN** | `261c28c` | `scratch/reviews/gaia-operator-pr9-v1.json` (`Status: clean` on trial merge vs `main` `4bad4588`); `81/81` vitest + `tsc --noEmit` exit 0; `marketing-tasks/docs/autonomous-marketing.md` verified present (21,124 B); `#issuecomment-7463633106` posted |
| 9 | `gaia-research#338` | Skill Tree redesign candidate assets (`A1`–`A5`) | **FOUNDER DECISION (`FD-04`)** | **OPEN** | `bbc1f0a` | `MERGEABLE`/`CLEAN`; `website-ci` + Workers previews green; Terra PASS (`#issuecomment-7047235393`); `candidate` ledger status awaits founder dev-preview stamp (`#issuecomment-7463565010`) |
| 10 | `gaia-skill-tree#2493` | Interim weekly watcher | **SUPERSEDED** | **CLOSED** | `1cc8202` | Closed (`#issuecomment-7463443511`) without deleting `ccr-210135a3-ylvaqi`; superseded by `gaia-skill-tree#2526` (`6efc4467e619345a39c99356252039d4495466c1`) + Nov 23 rulings (`U3=A`, `W1=B`) |
| 11 | `gaia-skill-tree#2506` | Nov 23 34-card founder decision packet | **SUPERSEDED** | **CLOSED** | `56d5c83` | Audited all 34 cards (`scratch/pr2506-reconciliation-check.md`); `U2` in `GOVERNANCE.md`, 14 PRs/issues landed, `#2493` closed, `#2629`/`#2667` landed; closed (`#issuecomment-7463502924`), `R3` carried forward |
| 12 | `gaia-skill-tree#2525` | Outstanding docs routines (081–083 prose fixes) | **SHIP** | **MERGED** | `5db774d` -> merged `76c0123f91ff1c11f3e511932148090158d23f34` | `scratch/reviews/gaia-skill-tree-pr2525-v2.json` (`Status: clean`); words-only HTML prose fixes on `contributing.html`, `faq.html`, `share-bundles.html` + `DOCS.md` + `MEMORY.md`; 4/4 local guards + 11/11 CI green |
| 13 | `gaia-research#340` | Craft registry synchronization repair | **SHIP** | **MERGED** | rebased onto `83b6d56b` -> merged `f1aadf336ca5be190ba91c4d88f7f53e2aaa2000` | `scratch/reviews/gaia-research-pr340-v1.json` (`Status: clean`); single-author `mbtiongson1`; `data/craft/*` regenerated (318 nodes, 468 named skills); `npm run lint` + 238/238 vitest + lexicon 0 findings + 4/4 CI green |
| 14 | `marketing-tasks#311` | Syndication repair | **SHIP** | **MERGED** | rebased onto `344539a` -> merged `1a89110fbd06806bb0a954d79ef4da675971b426` | `scratch/reviews/marketing-tasks-pr311-v8.json` (`Status: clean`); single-author `mbtiongson1`; 119/119 `validate-queue.py` OK; 106/106 unittest (with/without PyYAML); 2x CLI repro idempotent (`10->46->46`) + 3/3 CI green |
| 15 | `gaia-skill-tree#2526` | Watcher envelope settlement & V2 approve consumer | **SHIP** | **MERGED** | `92199c9` -> merged `6efc4467e619345a39c99356252039d4495466c1` | `scratch/reviews/gaia-skill-tree-pr2526-v4.json` (`Status: clean`); atomic `STEWARD_ISSUE_HYGIENE_V2` gating (unset); `248`/`25`/`21`/`169` pytest passed; 14/14 CI green (`Python Package` 33m24s + Ruff + CodeQL) |
| 16 | `gaia-research#341` | Consolidated Nov 25 CI repair campaign report | **SHIP** | **MERGED** | `8dcc6c1` -> merged `c5e565758babf66d6bf56222c0e98164b7c77a2c` | `scratch/reviews/gaia-research-pr341-v1.json` (`Status: clean`); reconciled with verified SHAs for `#340`, `#311`, `#2526`, `#2493`; lexicon `--strict` 0 findings; 2/2 CI green |
| 18 | `gaia-research#342` | BM25F research publication | **DELIBERATE HOLD** | **OPEN** (Draft) | `dd78aad` | Preserving founder publication hold (`#issuecomment-7463564609`); `gaia-reach-bm25f-public` verified public (`isPrivate: false`), `#337` open, branch currently `CONFLICTING` pending paper submission |
| 19 | `gaia-research#343` | Observatory floor candidate (`A3`, stacked on `#338`) | **FOUNDER DECISION (`FD-04`)** | **OPEN** | `d314eec` | `MERGEABLE`/`CLEAN`; `website-ci` + Workers previews green; A3 master SHA-256 Drive backup verified (`1Ntv4B3f1LZPzMNq147K8XzpQFWL3k66e`); grouped with `#338` as `FD-04` (`#issuecomment-7463565384`) |
| 20 | `gaia-research#344` | WebP-only asset production policy | **SHIP** | **MERGED** | `eb3c775` -> merged `13be5b497703fd9925f402fc2f7b87999e9d4ead` | `scratch/reviews/gaia-research-pr344-v4.json` (`Status: clean`); updated `SKILL.md` (`.agents`/`.pi`) + `docs/assets/asset-production-workflows.md`; lexicon `--strict` 0 + `check-fs-usage.mjs` + Workers green |
| 21 | `gaia-skill-heaven#293` | Theme-switching feasibility NO-GO report (`#150`) | **SHIP** | **MERGED** | `babc517` -> merged `5d13782860c3c471d32a5b0b7a9820c0f0b6dfae` | `scratch/reviews/gaia-skill-heaven-pr293-v2.json` (`Status: clean`); resolved route-B qualification & non-native restoration caveats; 16/16 CI checks green; squash-merged |
| 22 | `gaia-skill-tree#2566` | Arbor dependency intelligence audit (`Q1`–`Q9`) & D1 relink | **FOUNDER DECISION (`FD-06`)** | **OPEN** (Draft) | `6fd11f0` | Audit awaiting `Q1`–`Q9`; D1 `rag-retrieval` & `setup-matt-pocock-skills` already superseded on `v10.0.0` `main`, leaving only `mattpocock/prototype`; `CONFLICTING` (`#issuecomment-7463871623`) |
| 23 | `gaia-skill-heaven#302` | Environment preparation audit (`#301`) | **SHIP** | **MERGED** | `a4ecfe8` -> merged `2a28593b838e22db2d5ad13c6818e8e518f590a7` | `scratch/reviews/gaia-skill-heaven-pr302-v3.json` (`Status: clean`); narrowed `preview: true` (`appendSummonLog`), `materializable` (`SKILL.md` probe), & H2 sandbox bounds; 16/16 CI green |
| 25 | `gaia-skill-tree#2660` | Arbor I foundational campaign (`H1` identity, `#2659`) | **FOUNDER DECISION (`FD-07`)** | **OPEN** (Draft) | `2228734` | `MERGEABLE`/`BEHIND`, 19/19 CI green; open admission/policy cards (`S1`, `L1`–`L4`, `E2`, `H2`, `P1`, `P2`, B7, B5); sequenced before `#307` (`#issuecomment-7463872066`) |
| 26 | `gaia-research#349` | Arbor research pipeline & 20 experiments (`B5` smoke) | **FOUNDER DECISION (`FD-07`)** | **OPEN** (Draft) | `57531c9` | Coordinated with `#2660`/`#307`; currently `CONFLICTING` against `main` (`#336`/`#351`), ready to rebase upon `FD-07` approval (`#issuecomment-7463872426`) |
| 27 | `gaia-skill-tree#2661` | Steward inheritance of docs routines (`#2658`) | **FOUNDER DECISION (`FD-03`)** | **OPEN** | `08f588ce5` | `scratch/reviews/gaia-skill-tree-pr2661-v9.json` (`Status: clean`, v8 & v9); `tomli` + fail-closed `knowledge_contracts.py` + `sensor_fixtures.py`; all hosted CI green (`47695044736` incl. Ruff PR/push + Ubuntu Python Package); held OPEN per `#2658` |
| 28 | `gaia-skill-heaven#307` | Arbor Tree identity consumer (`H1`) & Ultra disclosure (`H3`) | **FOUNDER DECISION (`FD-07`)** | **OPEN** (Draft) | `41b0497` | `MERGEABLE`/`CLEAN`, 16/16 CI green; sequenced strictly **after** `gaia-skill-tree#2660` merges to re-vendor `identity.json` (`#issuecomment-7463872781`) |
| 29 | `gaia-skill-heaven#309` | Founder Skill Ultra PASS ledger (`D-091`) | **SHIP** | **MERGED** | `368ebb2` -> merged `03ae4ad14feb637bc05d0537c88dd3fb3bf21bd0` | `scratch/reviews/gaia-skill-heaven-pr309-v2.json` (`Status: clean`); `render.mjs` 0 drift; `#304`/`#308`/`#126` verified; 16/16 CI green; squash-merged |
| 30 | `gaia-skill-heaven#311` | `claude-zero-bench` canonical research launcher (`B7`) | **FOUNDER DECISION (`FD-08`)** | **OPEN** (Draft) | `8cead30` | `MERGEABLE`/`CLEAN`, 16/16 CI green; accepted at `956ab1a` (`smoke`-capped); held for owner merge call + B5 backend & placebo comparator decisions (`#issuecomment-7463873290`) |

## Continuation Execution Outcomes (2026-12-06 / 2026-12-07)

Executed against founder rulings reviewing commit `1cef45000213c7a7dad90a7f779ae282d2ec48af`.

| Verdict / Area | Ruling | Outcome & Status | Exact Head / Merge / Closed Evidence |
|---|---|---|---|
| **FD-01** | **C** (Retain CF Git integration; extract `/api/version` + OpenNext CI) | **EXECUTED** — Successor merged; live endpoint verified; `#326` closed | `gaia-research#352` merged `7ab8b00e9f910378e773decc4dbaea349b33b1c9`; `https://research.gaiaskilltree.com/api/version` -> `HTTP/2 200` (`x-opennext: 1`); `gaia-research#326` **CLOSED** (`pi-reviewer` v2 `clean`) |
| **FD-02** | **B** (Keep `v10.0.1` canary prerelease; Jev resolved) | **RECORDED** — No separate PyPI promotion | PyPI `gaia-cli` remains `10.0.0`; GitHub release `v10.0.1` stays prerelease; `GAIA_JEV_ENABLED=true` already active in `jev-advisory.yml` |
| **FD-03** | **A** (Merge Steward docs inheritance contract only) | **EXECUTED** — Revalidated & merged `--merge` | `gaia-skill-tree#2661` (`decef3fc604715716785ed3508a2c036bc769a03`) -> merged `fae36119fe32ddb84573b3a901f4d86fa5adcc21` (`2026-12-07T14:35:44Z`, run `47717772649` pass, `pi-reviewer` v11 `clean`) |
| **FD-04** | **A, amended** (Accept non-green assets; exclude green Arbor; reconcile profile & triple-bar UI; WebP-only ledger) | **EXECUTED** — Successor merged; `#338` & `#343` closed | `gaia-research#353` merged `676f20770533e29c8743a30dffa4b0f1b21c4b7a` (`a1-arbor-plate` & `a5-keystone-arbor` excluded; `a1-arbor-plate-hell`, `a2-hall-stage`, `a3-observatory-floor`, `a5-keystone-ygg` shipped; `check-asset-ledger.ts --strict` pass; `pi-reviewer` v2 `clean`); `#338` & `#343` **CLOSED** |
| **FD-05** | **A** (Verify control plane boundary & merge `gaia-operator#9`) | **EXECUTED** — Verified & merged | `gaia-operator#9` (`261c28cf`) -> merged `2eb69e1b6ca8ca772e2ea7bb479db5cbe227bef5` (`2026-12-06T23:05:40Z`; `ENABLE_PUBLIC_WRITE=false` verified; 81/81 Vitest; `pi-reviewer` v1 `clean`) |
| **FD-06 + Q1–Q9** | **A** (Modernize `#2566`, recover `mattpocock/prototype` relink, record Q1–Q9, separate facts vs unratified contracts) | **EXECUTED** — Modernized & merged `--merge` | `gaia-skill-tree#2566` (`d5465b89499ae56b8e797161c105db93af9a84fa`) -> merged `aafcc7452f73ab03624fac8f1f91421b095eb7f1` (`2026-12-07T18:21:10Z`; `build_docs.py --check` + 66 pytest + 16 CI pass; `pi-reviewer` v2 `clean`) |
| **FD-07** | **DEFER** (Release hold; modernize & continue research, do NOT merge/stamp/publish) | **HELD OPEN & DRAFT** — All 3 modernized, CI-green & reviewed | `gaia-skill-tree#2660` (`2d446b28d`, `OPEN`/`Draft`, 20/20 CI incl. `47893199124`, `pi-reviewer` v3 `clean`); `gaia-skill-heaven#307` (`07f4a7ae83`, `OPEN`/`Draft`, 16/16 CI, `pi-reviewer` v3 `clean`); `gaia-research#349` (`8507faf5`, `OPEN`/`Draft`, 2/2 CI, `pi-reviewer` v2 `clean`) |
| **FD-08** | **A** (Merge `#311` as canonical smoke-only research infra; non-VM B5; customer `claude-zero` unaffected) | **EXECUTED** — Hardened & squash-merged | `gaia-skill-heaven#311` (`5522546f46`) -> merged `41b42679ea8ce4622cb6938bb41693cb57d6b7c7` (`2026-12-07T00:14:21Z`; 16/16 PR CI + 4 post-merge workflows green; `pi-reviewer` v4 `clean`) |

### Section 3 Architecture Rulings (`Q1`–`Q9` Recorded in `gaia-skill-tree#2566`)

- **Q1 (`approved with changes`, retained):** Arbor owns operational dependency intelligence; Yggdrasil keeps identity/structure/support skills; extend website per-skill dossier (`W1`).
- **Q2 (`approved`):** Accept `upstream-declared` and `curator-asserted` with explicit provenance; only cited upstream evidence establishes `declaresNone`.
- **Q3 (`approved with condition`, option B):** Tree owns persistent installs; Heaven may run a minimal user-authorized session executor under shared conformance tests.
- **Q4 (`approved with amendments`):** Permit automatic preparation for skill-specific *"Do not ask again"* grants (`(skillId, scope)`-scoped, invalidated on requirement/permission/scope change, `Q6`-bounded); reuse probe-passing dependencies as `borrowed`; session cleanup default with optional retention handoff; consent/revocation design (`gaia.arbor-consent/v1`) staged in `DECISIONS.md` for contract review.
- **Q5 (`approved`):** Maintain `owned` vs `borrowed` records; never upgrade, uninstall, or clean up `borrowed` dependencies.
- **Q6 (`approved`):** Retain v1 boundaries (no unauthorized elevation, no unauthorized credential persistence, user-controlled credentials, explicit cost acknowledgement).
- **Q7 (`approved with expanded coverage`):** Cover **Claude Code + Pi + Agy** across **Linux + macOS + Windows** with environment-specific adapters and honest partial-support disclosure.
- **Q8 (`approved`):** `native` readiness requires passing probes in current execution env; otherwise disclose `essence-reduced` or `blocked`.
- **Q9 (`revisit; retain current authority`):** Reject blanket Class A-only sensor restriction; preserve existing Class B calibration (`POLICY.yaml` `trust_calibration_drift`, objective technical challenge closure in `GOVERNANCE.md:83`); amended four-tier Observation / Calibration / Remediation / Governance model staged for separate review.

### Section 5 Non-VM B5 Sandbox Evaluation (`gaia-research#349`) & Operational Audits

- **B5 Host Evaluation (`B5-NON-VM-SANDBOX-EVALUATION.md`):**
  - `tower-box` `agent-box` container **rejected** (`CapEff=0`, `NoNewPrivs=1`, `Seccomp=2`, `unshare -Ur -> EPERM`, shared `/tmp` & live agent credentials).
  - macOS Docker Desktop / OrbStack / Virtualization.framework / Firecracker / QEMU **excluded** per no-VM mandate.
  - **Recommended unqualified design target:** Unraid `Tower` native Linux Docker sibling containers (`Docker 29.8.2` `btrfs` daemon observed read-only), conditional on owner infrastructure authorization and passing `PROBES.md` Probes 1–7 (`b5.status` remains `not-established`).
- **`OPS-R3` (`RELEASE_PAT` vs PyPI OIDC):** `publish-pypi.yml` already uses OIDC (`id-token: write`); `sync-artifacts.yml` uses `secrets.RELEASE_PAT` (with `GITHUB_TOKEN` fallback) solely to push `chore/auto-release-v*` branch/tag triggers — pending owner rotation or migration to fine-grained PAT / GitHub App.
- **Unchanged Holds & Exclusions:** `gaia-research#342` preserved `OPEN`/Draft; `STEWARD_ISSUE_HYGIENE_V2` remains unset; `DEF-2` (`#2586`) undisturbed; all 7 Dec 6 five-rule governance PRs (`gaia-security#3`, `gaia-skill-tree#2669`, `gaia-operator#12`, `gaia-research#351`, `agent-playbook#9`, `skill-cost#17`, `marketing-tasks#321`) untouched.

### Remaining Genuine Founder Decisions

1. **`FD-B5-INFRA`:** Authorize Unraid `Tower` sibling-container B5 qualification setup (allowlisting proxy + runner) so Probes 1–7 can run.
2. **`FD-Q9`:** Review and ratify the amended four-tier `Q9` Steward calibration/sensor model before any `POLICY.yaml` update or `S1` implementation.
3. **`FD-Q4`:** Review the `gaia.arbor-consent/v1` scoped consent, revocation, and teardown contract design before `T2`–`T3` / `H2` implementation.
4. **`FD-OPS-R3`:** Owner/admin action to rotate `RELEASE_PAT` or migrate `sync-artifacts.yml` push auth to a GitHub App / fine-grained PAT.
5. **`FD-ARBOR-I`:** Eventual go/no-go authorization for the held Arbor I release (`Tree #2660` -> `Heaven #307` -> `Research #349`) once methodological calibration & non-VM B5 prerequisites are satisfied.
