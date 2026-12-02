# Token Cost Ledger

Cumulative token spend across the GAIA project, broken down by session and agent. Costs are estimates based on published Anthropic API pricing at time of run.

**Pricing reference (June 2026):**

| Model | Input ($/MTok) | Output ($/MTok) |
|---|---|---|
| Opus 4.8 (claude-opus-latest) | $15 | $75 |
| Sonnet 4.6 | $3 | $15 |
| Haiku 4.5 | $0.80 | $4 |

## EPIC 2527 (November 2026 Closeout) — full campaign — 2026-12-02

Summary entry for the whole November closeout campaign (opened 2026-11-26, umbrella EPIC #2527, integration PR #2556). The full report is `../../reports/november-closeout-2026-11/cost/COST-REPORT.md`. It covers classes, periods, workstreams, reconciliation, known uncounted usage and unknowns, and links the independent verifier reports. This entry is the headline only. `founder/COST.md` no longer exists; this file is the cumulative ledger.

How to read the figures: all usage was on flat-rate subscriptions or shared plan pools (Claude Team seats; ChatGPT and Codex sign-in for Pi and Codex; Google sign-in for Antigravity). Every dollar figure is a **public-rate API equivalent at LiteLLM catalog prices fetched 2026-11-16, not a bill**. **Billed spend is unknown.** A missing usage record is unknown, never zero. Each call is assigned to a period by its own UTC timestamp. Sub-agent files add to their parent, and no call is counted twice (verified).

| Component (campaign-core) | Calls | Input | Output | Cache read | Cache write | Cost (public-rate equivalent) |
|---|---:|---:|---:|---:|---:|---:|
| Pre-merge: Claude Code main sessions (Lead and lane sessions), from 2026-11-26T08:54:55Z | 3,711 | 8,296 | 2,785,068 | 1,116,765,793 | 10,248,421 | $406.44 |
| Pre-merge: Claude Code sub-agents and workflow agents | 6,495 | 13,246 | 4,213,406 | 1,017,764,335 | 23,376,115 | $362.46 |
| Pre-merge: Pi lanes (lead, planner, worker, reviewer) | 3,075 | 12,314,403 | 994,710 | 389,075,726 | 0 | $68.29 (Pi logged $69.08) |
| Pre-merge: Antigravity lanes | 1,235 | 23,091,913 | 2,074,029 | 213,942,190 | 0 | $70.81 (+6 unpriced steps) |
| Pre-merge: Codex | 0 | | | | | $0.00 |
| Final integration and review, from 2026-12-02T12:07:01Z, as read at 13:38:35Z (superseded below) | 2,288 | 4,590 | 2,027,061 | 395,906,899 | 10,694,171 | $131.18 |
| Campaign-core total at the pre-merge snapshot (superseded below) | 16,804 | 35,432,448 | 12,094,274 | 3,133,454,943 | 44,318,707 | $1,039.20 |
| Final integration and review, closed at the #2556 merge 2026-12-02T20:40:53Z (rerun snapshot 23:32:19Z) | 3,152 | 438,770 | 2,699,610 | 562,241,991 | 13,327,260 | $189.16 |
| Post-merge closeout: merge, v10.0.0 and v10.0.1, production checks, DEF-3 (to 23:32:19Z, a floor) | 80 | 178 | 29,958 | 11,798,094 | 74,372 | $3.55 |
| **Campaign-core total at the final snapshot** (1,111.77 with the tech-debt lane lead, Pi `01a23786`, 11.05, unattributed by the build) | **17,748** | **35,866,806** | **12,796,781** | **3,311,588,129** | **47,026,168** | **$1,100.72** |

**Notes:**
- **Coverage.** 1,529 transcript units were read across Claude Code, Pi, Antigravity and Codex, from 2026-11-01. Every call in that window is classed:
  - campaign-core $1,039.20;
  - inherited or preparatory $622.27;
  - adjacent other work $1,194.63;
  - unattributed $103.05;
  - unrelated $706.23 (counts only).
  - Total counted: $3,665.37.
- **Known uncounted:** about 2,035 calls and about $133.5 sit in local logs outside the agreed stores. None of it is campaign-core.
- **Not readable here:** Claude Code cloud sessions, claude.ai chats, provider dashboards, other machines and paid services.
- **Checks.** The self-check passes 36 of 36. Two independent verification rounds recounted every store with new parsers and matched the ledger exactly, with no double counting.
- **Where it went.** Cache reads are 97.5% of campaign-core prompt tokens and 50.6% of its cost. Review was $105.47 (10.1%). The Lead session `4dd5d72e` was $572.72 pre-merge, plus all $131.18 of final integration.
- **Method limits:**
  - 79 rows have no model name (78 Antigravity, 1 Pi).
  - gemini-4-argon has two candidate public rates; the alternative total is $3,591.63.
  - The Antigravity statusline dollar uses an unknown rate basis.
  - Pi child rows choose the long-context tier from the average prompt per turn.

## EPIC 2189 (Yggdrasil IV) — close-out session — 2026-11-03

Orchestrator coding directly (no subagents) on `dev/yggdrasil-iv`: frozen-skill correction, report refresh, CI repair, archive pass, release gate. Figures are the `cost` skill's public-rate estimate for this one session, read from its Claude Code log at 12:20Z while the session was still open, so the total is a floor. Prices are offline LiteLLM catalog values fetched 2026-10-30; the table above is Anthropic's rate card and is not used here. The earlier campaign sessions are logged in the `MEMORY.md` snapshots (for example the 2026-11-02 snapshot: $25.76).

| Component | Input | Output | Cache read | Cache write (1h) | Cost |
|---|---|---|---|---|---|
| Orchestrator session `46ee8f58` | 254 | 156,265 | 30,241,984 | 340,219 | $5.95 |

**Notes:**
- 98.9% of 30.6M prompt tokens were cache hits; the cache saved about $57 against uncached input.
- Spend split: output $1.56, cache read $3.02, cache write $1.36, fresh input under $0.01.

## EPIC 1002 (Ygg II) — dead-`type` remainder + TUI resolver audit — 2026-07-27

Superadmin mode (orchestrator coding directly; no coding subagents). Spend is overwhelmingly orchestrator-only, plus one adversarial-audit workflow.

| Component | Model | Input | Output | Subagent tokens | Cost |
|---|---|---|---|---|---|
| Orchestrator (dead-`type` fix across generators + treeManager + levelup, rebase onto v7.0.3, Class S regen, docs/index.html stat fix, PR #1321, CI diagnosis) | Opus 5 | ~200k | ~45k | — | ~$6.40 |
| `ygg2-tui-resolver-audit` workflow (9 surface auditors + adversarial verify + completeness critic) | Opus 5 (workflow) | — | — | ~472k | ~$12–16 |
| **Session total** | | **~200k in** | **~45k out** | **~472k subagent** | **~$18–22** |

**Notes:**
- Audit result: **0 confirmed BUILD+READ violations** across all 9 TUI/render surfaces — independent verification the TUI is clean of banned resolvers/vocab.
- The `ultimateGateStatus` reactivation (27 suite/unique skills) is a genuine data change (old `type == 'ultimate'` trigger was dead post-migration), surfaced to Marco for review on the dev/* branch rather than silently merged.
- Guard E ("Schema + DAG + Integrity") failure root cause: `docs/index.html` homepage stats comment counted `type=='unique'` (always 0 post-Ygg II); `build_docs_index` now derives via `taxonomy.branchFor` → `uniqueSkills=23`. One-line LF-preserving fix committed. og-card + gaia.json regen deltas are CRLF/timestamp noise (per founder/CLAUDE.md hazard #9), not real content — left uncommitted.

### Merge + release ops — v7.0.4 (production / Latest) — 2026-07-27

| Component | Model | Input | Output | Cost |
|---|---|---|---|---|
| Orchestrator (PR-body finalize, merge #1321, watch auto-sync, `/gaia-release` promote + PyPI dispatch/verify, spend logging) | Opus 5 | ~55k | ~9k | ~$1.50 |

**Notes:**
- PR #1321 merged via **merge commit** `8c5200f59` (no squash — EPIC integration rule, founder/CLAUDE.md).
- Auto-sync (`sync-artifacts.yml`) bumped main → **7.0.4**, tagged `v7.0.4`, created the GitHub Release as **canary** (a plain merge commit classifies as a patch bump → canary channel; only `major`/`!:` auto-promotes to Latest + PyPI).
- Manual `/gaia-release`: ancestry guard PASS (`v7.0.4` commit = `origin/main` tip) → promoted `v7.0.4` to **Latest** (prerelease cleared, changelog v7.0.0→v7.0.4) → dispatched `publish-pypi.yml` (run `30233881991` ✓); `gaia_cli-7.0.4` live on PyPI (`/pypi/gaia-cli/7.0.4/json` → 200).
- v7.0.4 is a **patch** → the wheel's "Bundle fresh registry snapshot" step is a no-op (minor/major-only); wheel inherits the v7.0.0 snapshot. The 27 gate blocks live in Class S `docs/graph` (served by Pages), not the wheel — expected, not a defect.
- Closed #1220 #1221 #1222 #1224 #1228 #1229 #1230 via merge footer.
- Superadmin mode throughout — orchestrator-only spend, no coding subagents this session.

---

## Design/* Ascension Overdrive commission rollup — operator supplied — 2026-07-15

These figures are the exact commission statistics supplied by the operator for the `design/*` Overdrive work. No additional telemetry is inferred.

### Daily rollup (operator supplied)
| Date | Spend | Requests |
|---|---:|---:|
| 07-11 | $123.46 | 1463 |
| 07-12 | $85.04 | 970 |
| 07-13 | $145.65 | 1271 |
| 07-14 | $144.76 | 1578 |
| 07-15 | $29.52 | 347 |
| **Derived subtotal** | **$528.43** | **5,629** |

### Model rollup (operator supplied)
| Model | Spend | Quality | Requests | Quality |
|---|---:|---:|---:|---:|
| gpt-5.6-sol | $467.72 | 95.1% | 4018 | 97.0% |
| gpt-5.6-terra | $42.52 | 93.7% | 704 | 97.4% |
| Gemini 3.5 Fla | $16.93 | 89.6% | 546 | 100.0% |
| Gemini 3.1 Pro | $15.56 | 94.8% | 390 | 100.0% |
| **Derived subtotal** | **$542.73** | — | **5,658** | — |

The model request subtotal is a derived arithmetic sum of the supplied rows. The daily and model subtotals are explicitly derived; all row values above are operator supplied.

---

## Session 15 — Phase 1.5 consolidation (I10 + I11 + I12 + meta-post) — 2026-06-20

| Component | Model | Input | Output | Subagent tokens | Cost |
|---|---|---|---|---|---|
| Orchestrator (planning, dispatch, GIT hygiene, MEMORY, GIT.md polish) | Opus 4.8 | ~120k | ~30k | — | ~$4.05 |
| I10 agent — `/trust/leaderboard/` page + CTAs + generator | Opus 4.8 (worktree) | ~55k | ~16k | 116k | ~$3.50 |
| I12 agent — apex gate (depth-2 walker, `--source-started-at`, 4 stamps) | Opus 4.8 (worktree) | ~75k | ~15k | 145k | ~$3.50 |
| I11 agent — ev-pipeline source curation (58 evidence rows, 19 floor lifts) | Sonnet 4.6 (worktree) | ~280k | ~60k | — | ~$1.75 |
| Meta-post workflow (`wx5yz90ix`) — 6 section writers + 6 fact-checkers + 3 figure builders + synthesizer | Opus 4.8 (workflow) | ~180k | ~45k | — | ~$6.10 |
| **Session 15 total** | | **~710k in** | **~166k out** | **~261k subagent** | **~$18.90** |

**Notes:**
- I11's Sonnet dispatch was **5–6× cheaper per-token than equivalent Opus**, with no quality regression on schema-driven curation work — keep ev-pipeline on Sonnet by default.
- Meta-post workflow is the largest single-call cost this session (~$6.10) because of 16+ parallel section/fact-check/figure agents on Opus. Synthesizer agent dominates the output cost.
- Worktree-isolated dispatches (I10, I11, I12) shipped independently with no rollback — pattern is working.

---

## Cumulative G7 — Phase 1.5 (sessions 11–15)

| Session | Date | Focus | Cost |
|---|---|---|---|
| Session 11 | 2026-06-15 | I9 evidence backfill, I8 corrections | ~$5.00 |
| Session 12 | 2026-06-16 | I8 hover-reveal redesign, ev-pipeline + mattpocock curation | ~$8.50 |
| Session 13 | 2026-06-17 | I8 trust-grade-notch redesign, migration bugs | ~$6.20 |
| Session 14 | 2026-06-18 | I8 + I9 merge to dev, leaderboard prototype | ~$7.77 |
| Session 15 | 2026-06-20 | I10 + I11 + I12 ship + consolidation PR + meta-post | ~$18.90 |
| **Cumulative G7 (Phase 1.5)** | | | **~$46.37** |

Plus **Phase 1 (I1–I7) earlier sessions: ~$8.00** → **Total G7 program: ~$54.37**.

---

## Spend by component category (Phase 1.5)

| Category | % of total |
|---|---|
| Implementation (CLI/migration/registry edits) | ~35% |
| Curation (evidence pipelines, source verification) | ~25% |
| Design + frontend (notch, leaderboard page, CTAs) | ~15% |
| Orchestration (planning, dispatching, hygiene, memory) | ~15% |
| Documentation + meta-post + retrospectives | ~10% |

---

## Lessons (cost-side)

1. **Sonnet for curation, Opus for architecture.** I11's Sonnet pass was the largest single curation job (58 rows) and cheapest per-row.
2. **Worktree isolation prevents rollback cost.** A failed agent dies with its worktree; no main-branch corruption to undo.
3. **Workflows over megaprompts.** The meta-post workflow (16+ parallel agents) is more expensive than a solo write but produces fact-checked output that doesn't need rework.
4. **Commit + push frequently** (founder/CLAUDE.md §working-rules) — Opus 4.8 cutoff at ~105k tokens is real. Pushed commits survive; uncommitted work doesn't.
5. **Consolidation-PR pattern saves review cost.** Marco reviews one PR (#742), not 12. Lower cognitive load = faster ship.

---

*Last updated: 2026-06-20, end of session 15.*
*Next update: post-merge of PR #742 to main, when feature branches are pruned.*
