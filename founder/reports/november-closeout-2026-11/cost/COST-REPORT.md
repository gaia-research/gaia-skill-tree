# November 2026 closeout: token and cost report

EPIC #2527, integration PR #2556. Prepared 2026-12-02 by the Lead for the founder merge gate.

**Every dollar figure here is a public-rate API equivalent, not a bill.** All harnesses ran on flat-rate subscriptions or shared plan pools (Claude Team seats; ChatGPT and Codex sign-in for Pi and Codex; Google sign-in for Antigravity), so no per-call invoice exists. **Actual billed spend is unknown.** A missing usage record is reported as unknown, never as zero.

## 1. Status of this report

| Item | State |
|---|---|
| Build | `campaign_cost.py` v1.0, standard-library Python, read-only on every source. Snapshot 2026-12-02T13:38:35Z. |
| Self-check | 36 of 36 independent checks pass (`selfcheck-results.json`). |
| Independent verification | Two rounds by a separate verifier, each with new parsers written from scratch (`verify/VERIFY-r1.md`, `verify/VERIFY-r2.md`). In round 2 every recount of the agreed stores matched the ledger exactly: the Lead session, all Claude Code, Pi, Antigravity and Codex files. Double counting, prices, time buckets and attribution all checked out. |
| Open verifier finding | D1 (blocking in round 2): local logs outside the agreed stores hold about 2,035 calls and about 133.5 USD. None of it is campaign-core work. The finding's own fix allows listing them as known uncounted; section 6 does that, by source. The round-3 rebuild that would have added them did not run, because the builder stopped on a usage limit. |
| Post-merge | Rerun after the release with `--merge-at 2026-12-02T20:40:53Z`, snapshot 2026-12-02T23:32:19Z: campaign-core 1,100.72 USD (1,111.77 with the tech-debt lane lead). See section 8. |

## 2. Classes (whole window, 2026-11-01 to the snapshot)

Every call in the window is counted once and placed in exactly one class. Only **campaign-core** is the cost of this campaign. The other classes are shown so nothing is silently dropped.

| Class | Calls | Tokens | API-equivalent USD | Harness-logged USD |
|---|---:|---:|---:|---:|
| **campaign-core** (EPIC #2527 lanes, Lead, reviews, integration) | 16,804 | 3,225.3M | **1,039.20** | 69.08 (Pi only) |
| inherited-or-preparatory (work the campaign inherited, before it opened) | 16,751 | 2,793.5M | 622.27 | 130.09 |
| adjacent-other-work (other Gaia work in the same period) | 18,177 | 3,740.2M | 1,194.63 | 105.98 |
| unattributed (no rule could decide) | 5,809 | 282.1M | 103.05 | 109.85 |
| unrelated (other projects; counts only) | 11,352 | 2,233.8M | 706.23 | 18.21 |
| **Total counted** | **68,893** | **12,275.0M** | **3,665.37** | 433.20 |

"Harness-logged" is what a harness itself recorded. Only Pi logs a cost per call. Claude Code keeps per-session cumulative cost-state records (section 5), and Antigravity and Codex log no cost. The two money columns are never added together.

## 3. Campaign-core by component and period

Periods are assigned per call by its own UTC timestamp. Pre-merge runs from the first Lead record (2026-11-26T08:54:55Z). Final integration and review runs from 2026-12-02T12:07:01Z. Post-merge starts at the #2556 merge.

| Component | Period | Calls | Input | Output | Cache read | Cache write | API-eq USD |
|---|---|---:|---:|---:|---:|---:|---:|
| Claude Code main sessions (Lead and lane sessions) | pre-merge | 3,711 | 8,296 | 2,785,068 | 1,116,765,793 | 10,248,421 | 406.44 |
| Claude Code subagents and workflow agents | pre-merge | 6,495 | 13,246 | 4,213,406 | 1,017,764,335 | 23,376,115 | 362.46 |
| Pi lanes (lead, planner, worker, reviewer) | pre-merge | 3,075 | 12,314,403 | 994,710 | 389,075,726 | 0 | 68.29 (logged 69.08) |
| Antigravity lanes | pre-merge | 1,235 | 23,091,913 | 2,074,029 | 213,942,190 | 0 | 70.81 (+6 unpriced steps) |
| Codex | pre-merge | 0 | | | | | 0.00 |
| **Pre-merge subtotal** | | **14,516** | 35,427,858 | 10,067,213 | 2,737,548,044 | 33,624,536 | **908.01** |
| Lead session, main | final integration and review | 104 | 212 | 150,770 | 23,184,906 | 562,677 | 19.67 |
| Lead session, subagents and workflows | final integration and review | 2,184 | 4,378 | 1,876,291 | 372,721,993 | 10,131,494 | 111.51 |
| **Final integration and review subtotal** (to 13:38:35Z; still running, so a floor) | | **2,288** | 4,590 | 2,027,061 | 395,906,899 | 10,694,171 | **131.18** |
| Post-merge closeout | | 80 (section 8) | 178 | 29,958 | 11,798,094 | 74,372 | 3.55 |
| **Campaign-core total at the snapshot** | | **16,804** | 35,432,448 | 12,094,274 | 3,133,454,943 | 44,318,707 | **1,039.20** |

The Lead session `4dd5d72e` (main plus its subagents) accounts for 572.72 USD of pre-merge and all 131.18 USD of final integration.

### By workstream (campaign-core, API-equivalent USD)

| Workstream | USD | Workstream | USD |
|---|---:|---|---:|
| Lead orchestration | 292.76 | Motion | 30.88 |
| Website | 198.68 | Docs | 25.51 |
| Support pieces and renames | 128.05 | Rive | 17.78 |
| Review | 96.30 | Design | 6.26 |
| Meta reappraisal | 90.63 | Image | 3.97 |
| Final integration | 87.97 | Steward | 3.76 |
| Publication and seal | 55.95 | Skill | 0.68 |

## 4. Where the money went

- **Cache reads dominate.** 97.5% of campaign-core prompt tokens were cache reads, and cache reads are 525.79 USD (50.6%) of its 1,039.20 USD. Long-lived Lead and lane contexts drove this.
- **Review cost 105.47 USD** of campaign-core (10.1%, 3,020 calls). 82 review subjects were reviewed. 5 of them needed more than one round, which is 9 extra rounds.
- **Harness split (whole window):** Claude Code 2,783.22; Pi 451.28 (logged 433.20); Antigravity 424.55 (78 steps unpriced); Codex 6.32 USD.

## 5. Reconciliation with recorded figures

- **Pi:** the ledger reproduces the recorded statuslines. For example, P1-WEB's recorded 32.12 USD decomposes exactly into its assistant, compaction and roll-up components. Child runs explain the 1.49 USD gap to the ledger.
- **Claude Code cost-state:** the Lead session's own cost-state record (421.30 USD at 2026-12-01T09:57Z) is 1.2% below the ledger's figure clipped to the same time. Some other sessions differ more; one is 61% higher in the ledger than in its cost-state. That is because cost-state restarts on resume and excludes rows before the window. The ledger counts transcript usage, not cost-state.
- **Antigravity statusline:** the statusline shows about 5 to 6 times fewer tokens than the transcripts. The token explanation is context-sized counters. The rate basis behind its dollar figure is **not known**: for P1-ART, output alone at public rates (0.90 USD) already exceeds the statusline's 0.441 USD.

## 6. Known uncounted usage (verifier D1)

These local logs lie outside the agreed stores and are **not** in the totals above. Figures are the verifier's (`VERIFY-r2.md`, D1). **None is campaign-core.**

| Source | Calls | API-eq USD | Class |
|---|---:|---:|---|
| Archived Claude orchestrator logs of the gaia-reach / CS239 dispatch, 2026-11-14 to 18 | 887 | 112.29 | adjacent |
| Pi leads from the same dispatch | 345 | 14.96 | adjacent |
| Skill Heaven team session, 2026-11-21 to 23 (Haiku) | 635 | about 0.96 | adjacent |
| Separate Claude config directory for skill-ultra proof, 2026-11-29 | 49 | 1.84 | adjacent |
| gaia-reach Pi delegate | 15 | 0.23 | adjacent |
| Another project's state logs | 104 | 3.20 | unrelated |
| **Total** | **about 2,035** | **about 133.5** | about 130.3 adjacent, 3.2 unrelated |

With these added, adjacent-other-work is about 10.9% higher and the grand total is about 3.6% higher, at about 3,798.9 USD. Campaign-core, inherited and unattributed do not change.

## 7. Unknowns and limits (not counted, not zero)

- **Billed spend:** provider dashboards, plan invoices and seat charges were not readable.
- **Not readable here:** Claude Code cloud sessions, claude.ai chats, other machines, and paid services.
- **79 rows have no model name and no public rate:** 78 Antigravity steps and 1 Pi row, 24.5M tokens. Six of them are campaign-core.
- **gemini-4-argon has two candidate public rates.** The alternative rate gives a total of 3,591.63 USD instead of 3,665.37. Campaign-core does not depend on that model.
- **Antigravity thinking tokens** inside output are not separable. Codex realtime voice frames carry no counters.
- **DeepSeek** (the only per-token-billed key found): 297 calls in the window, 0.79 USD API-equivalent and 0.82 USD logged. The build notes' earlier "160 calls, 0.53 USD" missed the Pi child and digest rows with an empty provider. None is campaign-core.
- **Pi orphan digests:** 239 digests have no session. 38 of them are from 2026-11-25 to 27 and carry 28.5 of their 75.6 USD logged. The 10 dated 2026-11-26 overlap in time with the P1-WEB lane but stay unattributed.
- **Method approximations:**
  - Pi child rows choose the long-context price tier from the average prompt per turn, so a single turn over 272K tokens can be priced at the base rate.
  - "2,662 archive records dropped as duplicates" means 1,266 distinct calls.
  - Codex had 3 sessions, not 2.
  - Two `/tmp/probe*` sessions (2 calls) are classed unrelated rather than unattributed.

## 8. Post-merge closeout

Build rerun after the release: `campaign_cost.py` v1.1 with `--merge-at 2026-12-02T20:40:53Z` (the #2556 merge), snapshot **2026-12-02T23:32:19Z**, same LiteLLM catalog (sha256 `aff7e461…`). Every dollar figure is still a public-rate API equivalent, not a bill.

| Campaign-core period | Calls | Input | Output | Cache read | Cache write | API-eq USD |
|---|---:|---:|---:|---:|---:|---:|
| Pre-merge (unchanged) | 14,516 | 35,427,858 | 10,067,213 | 2,737,548,044 | 33,624,536 | 908.01 |
| Final integration and review, 12:07:01Z to the merge at 20:40:53Z (now closed) | 3,152 | 438,770 | 2,699,610 | 562,241,991 | 13,327,260 | 189.16 |
| Post-merge closeout, from 20:40:53Z to the snapshot (merge, v10.0.0 and v10.0.1 releases, production checks, DEF-3; still running, so a floor) | 80 | 178 | 29,958 | 11,798,094 | 74,372 | 3.55 |
| **Campaign-core total at the final snapshot** | **17,748** | **35,866,806** | **12,796,781** | **3,311,588,129** | **47,026,168** | **1,100.72** |

Final integration by component: Lead main session 500 calls (52.28 USD), Lead sub-agents 61 (1.78), Lead workflow agents 2,548 (134.54), Pi reviewer runs in the tech-debt worktrees 43 (0.56). The Lead session `4dd5d72e` now totals 764.87 USD (572.72 pre-merge, 188.60 final integration, 3.55 post-merge).

Usage the build leaves unattributed, attributed here by the Lead from session metadata only (session id, model, working directory, time; no content read):

- **Tech-debt lane lead (campaign-core by role, not in the 1,100.72 above):** Pi session `01a23786`, model `gpt-6.2-sol`, 2026-12-02 16:15 to 17:12 UTC, 284 calls, 11.05 USD API-equivalent. With it, campaign-core is **1,111.77 USD**.
- **Arbor Full Pipeline session (not campaign-core):** Claude Code session `6b77da16`, 17:13 to 23:17 UTC, 1,279 calls, 138.82 USD. It is the separate Arbor I research campaign (#2660), which shares the checkout.

Whole window at the final snapshot (2026-11-01 to 23:32:19Z): campaign-core 1,100.72; inherited or preparatory 622.27; adjacent other work 1,446.64; unattributed 252.52 (including the two sessions above); unrelated 732.96 (counts only). Total counted 4,155.11 USD across 78,073 calls; harness-logged 570.24 USD (Pi only; never added to the API-equivalent).

Self-check: 46 of 47 pass. The failure, A3 (workstream totals), is a label difference, not missing usage: the 43 Pi reviewer rows above carry an empty workstream in the ledger and are grouped as `(none)` (0.56 USD) in `aggregates.json`. No independent verifier round was run on this rerun; the pre-merge figures it reproduces exactly were verified twice.

## Files

- `COST-REPORT.md`: this report.
- `aggregates.json`: every total by class, period, workstream, harness, provider, model, date and agent kind, plus coverage and reconciliation. Names of unrelated projects are neutralised (`personal-infra`, `other-project-a` to `-d`) here and in the verifier reports.
- `prices-used.json`: rates with source and date, from the LiteLLM catalog fetched 2026-11-16, sha256 `aff7e461…`.
- `selfcheck-results.json`.
- `verify/VERIFY-r1.md` and `verify/VERIFY-r2.md`: the independent verifier reports.

The build script, the per-call ledger (56,670 rows), the per-session table and the source manifest are kept in the private archive. They carry local paths and session-level detail. Privacy: only token counters, model names, timestamps, ids, working directories and branches were read. No message content was read, and no session log was modified.
