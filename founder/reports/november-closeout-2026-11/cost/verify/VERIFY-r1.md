# VERIFY-r1: November closeout cost reconstruction (EPIC #2527, PR #2556)

Verifier: independent recount, round 1. Date: 2026-12-02.
Builder snapshot: 2026-12-02T13:08:17Z. Builder outputs are under `/tmp/nov-final/cost/`.
All verifier code is in `/tmp/nov-final/cost/verify/*.py`. Each script writes an `*.out.json`.
The verifier did not reuse the builder script or its self-checks.

Privacy: the verifier read only counters, model names, timestamps, ids, cwd, branch and linkage fields. It read no message content and modified no session log.

Money figures are API-equivalent amounts at public rates. They are not bills.

**Verdict: PASS-WITH-NOTES.**
- Recounts are exact.
- No double counting was found.
- No store or class is silently missing.
- There are 3 material defects and several minor ones. All concern explanations, plus a small child-tail undercount. None changes a total by more than about 1%.

## Check 1: recount from raw transcripts (tolerance 0.5%)

Scripts: `cc_recount.py`, `pi_recount.py`, `agy_recount.py`.

| Session | Expected (ledger) | Got (verifier) | Δ | Verdict |
|---|---|---|---|---|
| Lead 4dd5d72e: main, all subagent files and all workflow files (129 files) | 10,450 calls; input 21,872; output 6,959,176; cache read 1,929,268,372; 5m write 29,162,761; 1h write 6,532,359 | identical; key sets identical; 0 cross-file duplicate keys | 0% | ok |
| Claude f988054e (large, 20 files) | 5,644 calls | identical in all 5 token kinds | 0% | ok |
| Claude 9685275f (gaia-research, mid) | 500 calls | identical | 0% | ok |
| Claude 46ee8f58 (small) | 207 calls | identical | 0% | ok |
| Pi 01a221b3 (children and compactions) | 737 assistant calls, 2 compactions, 18 children, 105 child turns | identical | 0% | ok |
| Pi 01a21718 (P1-WEB; codemode, 27 children in 29 runs) | 624 assistant calls, 2 compactions, 4 codemode rollups, logged cost 5.7165 for the run-aware children | identical | 0% | ok |
| Pi 01a21ef8 (P2-META) | 251 assistant calls, 1 compaction, 1 usage record, 27 children | identical | 0% | ok |
| Pi 01a1b6ad | 546 assistant calls, 3 compactions, 15 children | identical | 0% | ok |
| Agy 981a728b (live and archive) | 210 steps; input 5,378,495 | live = archive = ledger | 0% | ok |
| Agy 5b892968 (live and archive) | 141 steps | identical | 0% | ok |
| Agy 2a12848c (archive only) | 16 steps | identical | 0% | ok |
| Agy 6841def4 (adjacent, gaia-research) | 257 steps | identical | 0% | ok |
| Codex, all 3 window files | 358 calls | identical in all token kinds | 0% | ok |

Codex note: all three Codex files are unrelated (`~/other-project-d`). Realtime voice frames carry no usage counters, so that usage is unknown. It is not zero.

## Check 2: double counting

Script: `dup_check.py`.

| Item | Expected | Got | Verdict |
|---|---|---|---|
| Ledger key uniqueness | rows = distinct keys | 55,869 = 55,869 | ok |
| Archive vs live sessions | each counted once | archived Claude and Pi sessions come only from their live store | ok |
| Agy conversation in more than one store | 0 | 0. All 54 archive Agy lanes are present, except 75521c7a: its archive copy holds 0 calls | ok |
| Pi child counted from both snapshot and digest | 0 | 0. No digest row's child appears in any parent snapshot (360 children checked) | ok |
| Pi toolResult rollups (subagent, subagent_wait) as their own rows | 0 | 0 | ok |
| Claude subagent and workflow files also counted in the parent | 0 | All Claude keys are `msg\|req`. 0 cross-file duplicates in the Lead tree | ok |
| ~/.cswap symlinked directories | counted once | favor and techteam resolve to `~/.claude/projects`. No manifest path contains cswap. techsupport is a separate store: 2 files, 127 unrelated calls | ok |
| sessions.tsv calls vs ledger | equal | 68,144 = 68,144 | ok |

## Check 3: omissions

Scripts: `omissions.py`, `unrelated_check.py`, `child_vs_digest.py`.

| Store | Files with mtime ≥ 2026-11-01 | In manifest | Remainder | Verdict |
|---|---|---|---|---|
| Claude `~/.claude/projects` | 529 | 513 | 16: no-usage `journal.jsonl` files, or files created after the snapshot | ok |
| Claude cswap techsupport | 2 | 2 | 0 | ok |
| Pi `~/.pi/agent/sessions` | 298 | 298 | 0 | ok |
| Pi subagent-sessions digests | 611 | 602 | 8 are Oct-31 digests ending before the window. 1 is a child transcript, `2026-11-05T15-51-21-802Z_01a1ac68-…jsonl`: unrelated (other-project-asteward-dispatch), 23 calls, 0.166 USD logged. It is in neither the manifest nor the notes | minor defect D5 |
| Codex sessions / archived_sessions | 3 / 0 | 3 / 0 | 0 | ok |
| Agy live `transcript_full.jsonl` | 141 | 141 | The companion `transcript.jsonl` files are not needed | ok |
| Agy archive | — | 54 lanes | The 1,111 non-manifest files are chunk or companion copies of live conversations | ok |
| Hashed unrelated rows | all map to disk | every hashed manifest row maps back to a file. 4 Agy sids lack a workspace name, but their files are accounted for | ok |

Classes:
- The unrelated class holds 11,700 calls and 706.19 USD.
- The adjacent class holds 18,240 calls and 1,144.13 USD.
- Both are counted, not zeroed.

No unrelated file has a gaia-skill-tree, nov-wt, `/tmp/rv-`, gaia-research, skill-heaven or arbor cwd. The unrelated families are:
- personal-infra
- other-project-b
- other-project-a
- other-project-c
- `~` and `/tmp`
- `other-project-d`

The Dec-2 Agy swarm under parent 6e9c46a7 has a other-project-a cwd (rule R9).

Child tail: in 4 of 360 Pi children, the digest exceeds the parent's last snapshot, because the child kept running after the parent's last poll. Those calls are in neither source the ledger counts. The missing logged cost is 4.644 USD:
- 0.671 USD on campaign child 01a2172e
- 3.973 USD on non-campaign parents (01a18e17, 01a1912f, 01a18e0f)

This is defect D4.

## Check 4: attribution and buckets

Scripts: `attr_sample.py`, `buckets.py`, `agg_check.py`.

| Item | Expected | Got | Verdict |
|---|---|---|---|
| 25-unit stratified sample, class by independent cwd, branch and time rules | 25/25 | 25/25 match | ok |
| Bucket split at 2026-12-02T12:07:01Z by call timestamp | all rows consistent | 55,869/55,869 consistent. Nearest rows: 12:06:40 (pre-merge) and 12:07:22 (final) | ok |
| Before-campaign boundary at 2026-11-26T08:54:55Z | consistent | consistent | ok |
| post-merge bucket | empty, because merge_at is unset | empty | ok |
| Lead rows after the final start | — | final integration (67 main + 788 workflow), review (586), publication and seal (69) | ok |
| Inherited class | Steward-era roots only | Claude f988054e, f5462f21 and 46ee8f58, plus 376 Pi scratchpad sessions: 16,751 calls, 622.27 USD | ok |
| aggregates.json vs ledger | exact | Exact. Totals: 68,144 calls; 3,541.3956 USD API-equivalent; 433.2519 logged | ok |

Notes:
- Unattributed holds 80.56 USD API-equivalent (108.43 logged). Most of it comes from 239 orphan digests.
- No local sessions exist for Nov 15–26 web or design work. The Nov 23–25 commits likely came from cloud sessions that are not readable here. This is an honest gap.
- Home and `/tmp` cwds (371 calls, 3.93 USD) are classed unrelated rather than unattributed. This is nit D8.

## Check 5: prices

Script: `prices_check.py`.

| Item | Expected | Got | Verdict |
|---|---|---|---|
| Every ledger model has a prices-used row | 18/18 | 18/18. Only `<unknown>` (79 rows) has a null price, and it is left unknown | ok |
| claude-opus-5-5 at 4/20, cache read 0.4, 5m write 5, 1h write 8 | ledger | 1,894.4944 = 1,894.4944 | ok |
| claude-sonnet-5-5 at 2/10 | ledger | 509.7828 = 509.7828 | ok |
| claude-haiku-5-5: 0.10/0.50 up to 100K, 0.50/2.50 above | ledger | 7.0571 = 7.0571. 382 of 665 rows are in the upper tier; the base rate alone would give 2.2854 | ok |
| gpt-6.2-sol: 2/0.10/10, and 4/0.20/15 above 272K | ledger | 89.1706 = 89.1706. 265 rows are in the long tier | ok |
| gemini-4-hydrogen at 1.5/7.5, cache 0.075 | ledger | 309.9682 = 309.9682 | ok |
| Haiku and previously unpriced models come from an official source | official | Anthropic, OpenAI and Google pages confirm them. gemini-4-argon is the exception: its primary rate is LiteLLM 2/10, while the official Google page lists 4/20/0.20. This is disclosed as an alternative total (3,615.14 vs 3,541.40) | minor defect D6 |
| No figure described as billed | none | All "bill" mentions are disclaimers | ok |

## Check 6: reconciliation with recorded figures

| Recorded figure | Expected | Got | Verdict |
|---|---|---|---|
| Pi P2-META 8.855 | reconciles | 7.1196 + 0.2116 + 0.0612 + 1.4622 = 8.8546 | ok |
| Pi P1-WEB 32.123 | reconciles, with a correct explanation | The statusline is 25.706 + 0.648 + codemode 0.874 + raw toolResult rollups (0.1997 + 4.6952) = 32.123. So the statusline **includes** codemode. The notes say it excludes codemode, which contradicts the notes' own breakdown. The ledger's logged figure is 32.945; the gap of 0.821 is run-aware children (5.716) minus rollups (4.895) | material defect D1 |
| P1-WEB "run-aware children match the digests" | true | False. The digests sum to 6.3876 against 5.7165. Child 01a2172e has snapshot 0.7777 (297,109 in / 9,283 out) and digest 1.4488 (348,731 / 58,039) | minor defect D3; the cause is D4 |
| Agy lane statuslines (P1-DOCS, E-COND, P2-META, P1-ART) | explained | The statusline R equals ctx in all four lanes: 240k/242.6k, 199k/201.6k, 438k/441.6k and 354k/358k. The last E-COND step's prompt is exactly 201,600 = ctx 201.6k. Per-step counters are non-monotonic (6 decreases; max 397,116), so they are per call. The statusline's input and cache figures show the **current context**, not cumulative usage. Output matches the cumulative total. The notes leave the cause "not found" and warn that Agy may be overstated. The evidence supports the transcript counters | material defect D2 |
| Lead lastCost 421.30 | reconciles, or difference explained | The clips reproduce: 426.29 at 09:57:12.472Z and 426.55 at 09:57:32Z (main 186.34, subagent 140.08, workflow 100.13). The whole window is 653.40. The 1.2% dollar agreement hides offsetting token differences. The cost-state has input 2.76M against the ledger's 14k, output 4.616M against 4.447M, and cache read 1.265B against 1.287B. The notes give the last cost-state as 09:57:12Z but clip at 09:57:32Z. It is unknown whether the cost-state includes workflow agents; the notes honestly say "not isolated" | minor defect D7 |

## Defects

| ID | Severity | Summary | Fix |
|---|---|---|---|
| D1 | material | The BUILD-NOTES sentence on P1-WEB says the statusline excludes codemode rollups. The notes' own breakdown shows the statusline includes them. The real 0.821 gap comes from run-aware children (5.716) against toolResult rollups (4.895). | Rewrite the P1-WEB reconciliation paragraph with that decomposition. |
| D2 | material | The Agy statusline discrepancy is left as "cause not found", with a warning that Agy may be overstated. The evidence shows that statusline input and cache equal the current context window (R = ctx; last prompt 201,600 = 201.6k). The per-step transcript counters are correct per-call usage. | Replace the open question with this explanation and remove the overstatement warning, or keep the warning and cite the evidence against it. |
| D3 | minor | The claim that P1-WEB run-aware children "match the digests" is false: 5.7165 against 6.3876. | Correct the claim and name child 01a2172e. |
| D4 | material | Child-tail undercount. When a Pi child keeps running after the parent's last snapshot, the calls after that snapshot are counted nowhere: the digest is skipped whenever a snapshot exists. 4 of 360 children are affected, for 4.644 USD logged (0.671 campaign). | Per child, take the larger of the run-aware snapshot total and the digest (by tokens), or add the digest-minus-snapshot remainder as a tail row. Disclose the change. |
| D5 | minor | Pi child transcript `~/.pi/subagent-sessions/2026-11-05T15-51-21-802Z_01a1ac68-….jsonl` is not in the manifest, the ledger or the notes. It is unrelated: 23 calls, 0.166 USD logged. | Count it in the unrelated class, or list it in BUILD-NOTES with a reason. |
| D6 | minor | gemini-4-argon's primary rate is LiteLLM 2/10, while the official Google page lists 4/20/0.20. It is disclosed only as an alternative total. | Make the official rate primary (total 3,615.14) and keep LiteLLM as the alternative. |
| D7 | minor | The Lead lastCost reconciliation gives the last cost-state as 09:57:12Z but clips at 09:57:32Z. The 1.2% dollar agreement hides large offsetting token differences, for example input 2.76M vs 14k. | Use one timestamp consistently and add the token-level comparison and caveat. |
| D8 | minor | Home and `/tmp` cwds (371 calls, 3.93 USD) are classed unrelated rather than unattributed. | Reclass them as unattributed, or justify the rule in the notes. |

No blocking defect was found:
- Totals recount exactly.
- There is no double counting.
- Every store and class is present. The one unlisted file is unrelated, worth 0.166 USD logged.
