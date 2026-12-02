# VERIFY-r2: November closeout cost reconstruction (EPIC #2527, PR #2556), round 2

Verifier: independent recount, round 2. Date: 2026-12-02.
Builder snapshot checked: 2026-12-02T13:38:35Z (`aggregates.json` generated_utc). Builder outputs are in `/tmp/nov-final/cost/`.
Verifier code: `/tmp/nov-final/cost/verify/r2/*.py`. Each script writes a matching `*.out.json`. The builder script, its self-check and the round-1 verifier scripts were not used. The parsers in `r2/` are new code.

Privacy: only counters, model names, timestamps, ids, cwd, branch and linkage fields were read. No message content was read and no session log was modified. Per-file path lists from the home-directory sweep were reduced to group level and the scan list was deleted.

All dollar figures are public-rate API-equivalents. They are not bills.

## Verdict: FAIL (one blocking defect)

- Every recount of the agreed stores matches the ledger exactly. That covers the Lead session, all Claude Code files, all Pi files, all Antigravity files and all Codex files.
- No double counting was found.
- Prices, time buckets and attribution all check out.
- One blocking defect: a home-directory sweep found local session logs outside the agreed stores. They hold about 2,035 calls in the window, about 133.5 USD API-equivalent. These calls are not in the ledger, the manifest or the notes:
  - About 130.3 USD is adjacent-other-work, so the adjacent class is about 10.9 percent low.
  - 3.2 USD is unrelated.
  - The grand total is about 3.6 percent low.
- **The campaign-core, inherited and unattributed figures are not affected.**

## Check 1: recount from raw transcripts (tolerance 0.5 percent)

Method:
- Each file was clipped to the manifest's `bytes_read`. Hashed unrelated rows were resolved through sha256(rel)[:10].
- Records before 2026-11-01T00:00Z were dropped.

Per harness:
- **Claude Code:** key `(message.id, requestId)`; within a file the last record wins; across files the larger copy wins; `<synthetic>` is skipped.
- **Pi:** `(header id, entry id)`; children use my own run segmentation (a counter decrease starts a new run, and an identical run is dropped as a replay).
- **Antigravity:** `(conv, step_index)`, last record wins.
- **Codex:** `response_id`; uncached input = input minus cached.

| Unit | Expected (ledger) | Got (verifier) | Δ | Verdict |
|---|---|---|---|---|
| Lead 4dd5d72e: main + 57 subagent + 84 workflow files (`cc_recount.py`) | 11,228 calls; in 23,436; out 7,688,757; cache read 2,071,759,390; 5m write 32,600,129; 1h write 6,793,527 | identical; key sets identical; 0 cross-file duplicate keys | 0% | ok |
| Lead files created after the snapshot | not in the snapshot | 2 workflow agent files born 13:41Z and 13:42Z (62 calls) plus 11 `journal.jsonl` files with no usage | n/a | ok (live growth, expected) |
| Claude 5657a2d0 (large, skill-heaven, 40 files) | 5,032 calls; in 10,762; out 3,904,530; cache read 1,254,776,418; 5m 23,685,461; 1h 6,539,185 | identical | 0% | ok |
| Claude 72b8e3e5 (mid, gaia-research, 3 files) | 416 calls; out 611,269; cache read 121,246,126 | identical, all 5 kinds | 0% | ok |
| Claude 1e3e9929 (small, 1 file) | 86 calls; out 161,820; cache read 21,919,336; 1h 705,647 | identical | 0% | ok |
| Whole Claude Code store, all classes incl. hashed unrelated (`cc_store.py`) | 37,033 calls; in 80,982; out 31,427,418; cache read 8,125,190,619; 5m 128,210,711; 1h 47,285,947 | identical; 3 cross-file duplicate keys resolved | 0% | ok |
| Pi 01a1e196 (35 children, 2 compactions, 1 codemode rollup) (`pi_recount.py`) | main 319; compaction 2; rollup 1; child runs 35 (888 turns); child input 5,440,686; child cache read 97,399,238; child logged 24.5164 | identical in every component | 0% | ok |
| Pi 01a1b716 (31 children, 1 compaction) | main 156 (logged 2.6351); compaction 1; child runs 31 (334 turns, logged 4.5496) | identical | 0% | ok |
| Whole Pi store, all classes (`pi_store.py`) | main+compaction+usage 11,046 calls; codemode+child runs 367 rows | identical after counting the 23-call unrelated child transcript; input 45,209,642, output 5,793,282 and cache read 694,946,417 on children plus rollups match exactly; orphan digests 239 = ledger 239 (tokens exact); the 9 extra orphans are exactly the 9 codemode-validation digests | 0% | ok |
| Agy 1b784542 (P1-DOCS worker, live and archive) (`agy_recount.py`) | 5 steps; in 60,339; out 7,577; cache read 180,217 | live = archive = ledger | 0% | ok |
| Agy 59fa2ab6 (P1-ART orchestrator, live and archive) | 100 steps; in 1,349,180; out 125,507; cache read 20,569,889 | live = archive = ledger | 0% | ok |
| Agy 62c493b8 (P2-META worker, live and archive) | 51 steps; in 421,880 | live = archive = ledger | 0% | ok |
| Agy d977089e (adjacent gaia-reach, live only) | 750 steps; in 16,178,255; cache read 189,638,716 | identical | 0% | ok |
| Whole Agy store | 7,626 calls | 6,242 by path + 1,385 from the 39 hashed-unrelated files. One unrelated file was modified after the snapshot (output +0.4%, cache read +0.1%) | <0.5% | ok |
| Codex, all 3 window files (`codex_recount.py`) | 358 calls; in 311,464; out 57,823; cache read 51,788,160 | identical; all unrelated (`~/other-project-d`) | 0% | ok |

## Check 2: double counting (`dup_check.py`, `cc_store.py`, `pi_store.py`)

| Item | Expected | Got | Verdict |
|---|---|---|---|
| Ledger keys unique | rows = keys | 56,670 rows, 0 duplicate keys (with or without harness) | ok |
| Claude archive copies | not counted twice | 12 archive files, 1,266 distinct in-window keys, all present in live; 0 ledger calls from Claude or Pi archive copies | ok |
| Agy conversation in two stores | 0 | 0; 3 archive-only conversations (2a12848c, 28001adc, 3131a847) | ok |
| Pi child from both snapshot and digest | 0 | 0. The one digest-tail row (01a2172e) equals digest minus snapshots exactly: 51,622 in, 48,756 out, 0.671139 USD | ok |
| Pi codemode-matched digests | not also counted as orphans | the 9 validation-only digests are not in the ledger | ok |
| Pi toolResult rollups (subagent, subagent_wait) | not counted | not counted | ok |
| Claude subagent/workflow files vs parent | additive, not nested | global-key recount equals the ledger; 0 shared keys in the Lead tree | ok |
| ~/.cswap symlinks | counted once | favor and techteam resolve to ~/.claude/projects (asserted). No manifest row names them. No real file appears twice. techsupport is a separate store (2 files) | ok |
| sessions.tsv vs ledger | equal | 68,893 = 68,893 calls | ok |
| aggregates.json vs ledger (`agg_check.py`) | equal | totals, class, bucket, harness and campaign-core workstream all equal; 0 mismatches | ok |

## Check 3: omissions (`cc_store.py`, `pi_store.py`, `agy_recount.py`, `unrelated_check.py`, `foreign_*.py`)

| Store | Files with mtime ≥ 2026-11-01 (mine) | In manifest | Remainder | Verdict |
|---|---|---|---|---|
| ~/.claude/projects | 540 | 527 (104 via hash) | 11 `journal.jsonl` with no usage; 2 files born after the snapshot | ok |
| ~/.cswap/techsupport/projects | 2 | 2 | 0 | ok |
| ~/.pi/agent/sessions | 298 | 298 | 0 | ok |
| ~/.pi/subagent-sessions digests and transcript | orphans in window by endedAt: 248 | 239 digest-only + 9 codemode-validation | 0 | ok |
| Agy transcript_full | 141 | 141 (39 via hash); 5 empty conversation dirs | 0 | ok |
| Agy IDE store ~/.gemini/antigravity | 0 brain/conversation files in window | — | — | ok (not a gap) |
| Codex sessions / archived_sessions | 3 / 0 | 3 / 0 | 0 | ok |
| **Outside the agreed stores** (home sweep, all `*.jsonl` with mtime ≥ Nov 1, matched to the ledger by call key; message id only for stream-json) | 2,784 files scanned | — | see D1 | **blocking** |

Classes:
- Unrelated: 11,352 calls, 706.23 USD. Adjacent: 18,177 calls, 1,194.63 USD. Both are counted, not zeroed.
- All 168 hashed manifest rows map back to files on disk.
- No unrelated file has a gaia-skill-tree, nov-wt, /tmp/rv-, gaia-research, skill-heaven, arbor, skill-ultra or gaia-reach cwd. The unrelated families are personal-infra, other-project-a, other-project-b, other-project-c, other-project-d, and Agy worktrees of the other-project-a parent 6e9c46a7.

Copies outside the agreed stores that **are** counted, so they are not omissions:
- `~/arbor-indep/trials/**/stream.jsonl`: 521 calls, all in the ledger by message id.
- Pi child transcripts under `~/skill-heaven-wt/sessions/*`: 661 calls, counted through parent snapshots under the same child id.
- `~/superadmin/transcripts` and `~/skill-ultra-e2e/logs`: 100 percent covered.

## Check 4: attribution and buckets (`attr_check.py`)

| Item | Expected | Got | Verdict |
|---|---|---|---|
| Bucket per row from its own ts (2026-11-26T08:54:55Z, 2026-12-02T12:07:01Z) | 0 mismatches | 0 of 56,670 | ok |
| Split is per call, not per session | sessions straddle buckets | 8 sessions have rows in two buckets. Lead: 8,940 rows pre-merge and 2,288 final. Nearest Lead rows: 11:20:34 (before) and 12:07:22 (after) | ok |
| post-merge bucket | empty (merge_at unset) | empty | ok |
| Classes by bucket | campaign-core only in the campaign buckets | campaign-core: pre-merge 14,516 and final 2,288 calls; none before the campaign. Inherited: all before the campaign | ok |
| 25-unit stratified sample (seed 20261202), all 4 non-unrelated classes, 13 workstreams, 3 harnesses, re-classified with my own cwd/branch/date rules | 25/25 | 25/25 class, 25/25 workstream where my rules decide (Lead sub-labels accepted by time/label) | ok |
| gaia-skill-tree cwds outside campaign-core | justified | only f988054e and scratchpads (inherited), 01a18e0c (Nov 2-3, unattributed, 50.35 USD), 8cc04514 (Nov 13-14, adjacent on non-campaign branches / unattributed). No local gaia-skill-tree session exists between Nov 15 and Nov 25 | ok |

## Check 5: prices (`prices_check.py`)

| Item | Expected | Got | Verdict |
|---|---|---|---|
| Every ledger model key has a prices-used row | 18/18 | 18/18; `<unknown>` (79 rows) is left unpriced | ok |
| claude-opus-5-5 at 4/20, cache read 0.20, 5m 5, 1h 8 | ledger | 1,921.6815 = 1,921.6815 | ok |
| claude-sonnet-5-5 at 2/10, cache read 0.10 | ledger | 524.9105 = 524.9105 | ok |
| claude-haiku-5-5 at 0.10/0.50, 0.50/2.50 above 100K prompt | ledger | 7.0571 = 7.0571 (382 rows in the upper tier) | ok |
| gpt-6.2-sol at 2/10/0.10, 4/15/0.20 above 272K | ledger | 89.1706 = 89.1706 (265 long-context rows) | ok |
| gemini-4-neon at 3/15/0.15 | ledger | 124.5671 = 124.5671 | ok |
| gemini-4-argon at 4/20/0.20 (official), alt 2/10/0.10 | ledger | 147.4913 = 147.4913; alt 73.7456 = aggregates (ledger alone gives 69.94, see N1) | ok |
| Anthropic source | official | claude-api skill table (cached 2026-11-03), loaded by this verifier: Opus 5.5 4/20 cache read 0.20; Sonnet 5.5 2/10 cache read 0.10; Fable 5.2 8/40 cache read 0.20; Haiku 5.5 0.10/0.50 up to 100K and 0.50/2.50 beyond. This confirms 0.20, not 0.40, for Opus cache read; round 1's "0.4" was wrong. Haiku resolved | ok |
| gpt-6.2-sol, gpt-6.2-astra, gemini-4-neon | official or unknown | sourced to developers.openai.com and aistudio.google.com, dated 2026-12-02. Not re-fetched in round 2; round 1 confirmed them | ok |
| No figure called billed | none | every "bill" mention is a disclaimer; billed spend is stated as unknown | ok |

## Check 6: reconciliation with recorded figures (`recon_check.py`)

| Recorded | Expected | Got | Verdict |
|---|---|---|---|
| Pi P1-WEB 32.123 | reconciles | raw: 25.7060 + 0.6481 + codemode 0.8743 + subagent 0.1997 + subagent_wait 4.6952 = 32.1234. Ledger logged 33.616 = 25.706 + 0.6481 + 0.8743 + children 6.3876. The explanation (gap = children minus rollups = 1.493) is sound | ok |
| Pi P2-META 8.855 | reconciles | raw 8.8546 (7.1196 + 0.2116 + 0.0612 + 0.2681 + 1.1940); ledger 8.8546 | ok |
| Lead lastCost 421.30 | reconciles or explained | `~/.claude.json` lastCost 421.3046, last session 4dd5d72e. Ledger clipped at 09:57:12.472Z: 426.29 (Opus 389.27, Sonnet 36.99, Haiku 0.03), +1.18%. Whole window 703.91. The offsetting-token caveat is honest | ok |
| Agy lane statuslines | explained | Token part sound: ↓ equals cumulative output; R ≈ ctx ≈ last prompt. Dollar part not reproduced (M3) | ok with note |

## Defects

| ID | Severity | Defect | Evidence | Fix |
|---|---|---|---|---|
| D1 | **blocking** | Local session logs outside the agreed store list hold about 2,035 in-window calls (about 133.5 USD API-equivalent). None of these calls are in the ledger, the manifest or BUILD-NOTES. Adjacent class about 10.9% low; grand total about 3.6% low. Campaign-core unaffected. | `foreign_price.py`, call keys absent from the ledger (raw and hashed), message ids absent:<br>• `~/agent-cost-logs/cs239-m4ac-dispatch-2026-11-18/claude-orchestrator`: 887 Claude calls (Opus/Sonnet/Fable/Haiku), cwd ~/gaia-reach-bm25f, Nov 14-18, 112.29 USD. The originals are in no store; the gaia-reach project dir is empty.<br>• `.../pi-leads`: 345 Pi hydrogen calls, 14.96 USD.<br>• `~/skill-heaven-wt/sessions/claude-team-2026-11-23`: 635 Haiku calls, Nov 21-23, about 0.96 USD.<br>• `~/skill-ultra-proof-2/config/projects` (a separate CLAUDE_CONFIG_DIR): 49 Sonnet calls, Nov 29, 1.84 USD.<br>• `~/gaia-reach-bm25f/.pi/delegate`: 15 calls, 0.23 USD.<br>• `~/other-project-b/.state`: 104 calls, 3.20 USD, unrelated. | Add these sources (adjacent: gaia-reach/cs239, skill-heaven, skill-ultra; unrelated: other-project-b), deduping by call key, or list each in BUILD-NOTES with calls and USD as known uncounted. Extend the inventory with a home sweep for usage-bearing jsonl. |
| M1 | minor | Wording: "2,662 Claude calls from archive copies were dropped" counts raw usage records. Distinct calls are 1,266. | manifest calls_seen for the archive rows; my archive key set | Say "2,662 records (1,266 calls)". |
| M2 | minor | DeepSeek usage is understated. DeepSeek is the only per-token-billed key. The notes say 160 calls / 0.53 USD outside campaign cwds; the ledger has 297 deepseek-flash calls (0.79 API-eq, 0.82 logged). The extra calls are Pi child and digest rows with an empty provider, which `by_provider` misses. They include 27 calls in orphan digests dated 2026-11-26 (unattributed, inside the campaign window) and 20 inherited calls. | ledger rows with mk=deepseek-flash | Derive the provider for child rows from the model, and restate the billed-key figure with its class split. |
| M3 | minor | The Agy statusline dollar explanation is asserted, not reproduced. For P1-ART, output alone at the public hydrogen rate (0.90 USD) exceeds the statusline 0.441, so the dollar figure cannot come from public rates on the context-sized counters. | aggregates reconciliation plus ledger output by lane | Keep the token explanation. Say the statusline dollar uses a rate basis that is not known. |
| M4 | minor | "Orphan digests, mostly early November" understates how many are late. 38 of 239 are from Nov 25-27, with 28.5 of 75.6 USD logged. 10 digests from Nov 26 (1.25 USD logged) overlap in time only with the P1-WEB campaign Pi session and are left unattributed. | ledger digest-only rows by date; overlap test | State the Nov 25-27 share. Optionally attribute the 10 by time overlap with a flag. |
| N1 | nit | Hashed unrelated rows carry no `usd_alt`, so the ledger alone gives an argon alternative 3.80 USD below `aggregates.usd_public_alt_rates`. | 59 argon unrelated rows | Keep `usd_alt` in hashed rows. |
| N2 | nit | sessions.tsv says Codex "2 sessions"; the 3 files have 3 distinct session ids. | session_meta ids | Recount. |
| N3 | nit | Two Claude `/private/tmp/probe*` sessions (2 calls) are classed unrelated, although R7b sends /tmp cwds to unattributed. | hashed manifest mapping | Apply R7b consistently, or say why probes are unrelated. |
| N4 | nit | Pi child-run rows choose the long-context tier from the average prompt per turn, so individual turns above 272K can be priced at the base rate. This is not disclosed. | `campaign_cost.py` price(): prompt / ncalls | Disclose it as an approximation. |

Unknowns stated, not counted as defects:
- Codex realtime voice frames carry no counters.
- Agy thinking inside `output_tokens` is unknown.
- 79 Agy steps have no model name.
- Cloud and claude.ai usage, and other machines, are not readable here.
