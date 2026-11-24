# PR reconciliation round — founder decisions (2026-11-23)

**Status: DECIDED 2026-11-23.** Choices read back from the review packet database (`choices` collection, 33 documents) and cross-checked against the JSON the founder pasted into the session; they match. R2 was not saved on the page; the pasted JSON gives `choice: null, note: "any"`, recorded as such. The Recorded column is the page's `savedAt` timestamp.

Choices are made in the founder review packet (Artifact, linked from PR #2506), where each card saves to the page's database. The agent reads them back and records each choice **verbatim** in this file, with the card id, the chosen option and the note. Only then does it act, and only on what the card states.

Context, evidence and recommendations for every card: [`founder/handovers/pr-reconciliation-2026-11-23/HANDOFF.md`](../../handovers/pr-reconciliation-2026-11-23/HANDOFF.md).

| Card | PR / scope | Question (short) | Choice | Note (verbatim) | Recorded |
|---|---|---|---|---|---|
| X1 | #2436 #2494 #2493 | How to complete Terra-gated reviews (pi-reviewer unavailable here) | B | "use /code-review medium max 3 times, then ship the last fix." | 2026-11-23T23:29:13.913Z |
| X2 | #2493 #2494 | Is "Terra rounds stopped by founder ruling (2026-11-23)" accurate? | A | "terra is a temporary available agent" | 2026-11-23T23:29:49.965Z |
| U1 | #2468 #2469 | Close as delivered via #2487; retire three branches | B | (empty) | 2026-11-23T23:30:20.960Z |
| U2 | #2469 via #2487 | Record the two-Core schema approval | B | "im the only approval needed. retire the 2 approval rule, there are no 2 people. otherwise send me link so nova can approve technically" | 2026-11-23T23:31:29.462Z |
| U3 | Watcher on main | Repair path for the shared-source identity refusal | A | "multi suite in a repo is normal. file issue. no terra, code review only for cloud claude team" | 2026-11-23T23:33:28.556Z |
| W1 | #2493 | Adopt, hold or reject the interim weekly-gated legacy fanout | B | "it will be accepted eventually" | 2026-11-23T23:35:52.913Z |
| W2 | #2493 | Review the `643da4df` delta before merge or before activation | B | (empty) | 2026-11-23T23:36:08.150Z |
| W3 | #2493 | Scope of the 2026-11-08 standing activation approval | B | (empty) | 2026-11-23T23:36:38.046Z |
| S1 | #2494 + #2507 | Path of the pilot gate to `main` | A | "code review, instead of terra" | 2026-11-23T23:37:19.489Z |
| S2 | #2494 | Protect the pilot ledger ref | A | (empty) | 2026-11-23T23:38:06.688Z |
| S3 | pilot-b record | Approve #1926/#1929/#1930 A1-only pilot | A | (empty) | 2026-11-23T23:38:40.895Z |
| S4 | dev/steward-continuation-2026-11-23 | Disposition of the paused campaign branch | C | "steward will run separate" | 2026-11-23T23:39:06.375Z |
| D0 | #2436 docs routine | Pause or update the routine before ~01:02 UTC | A | "i paused. I wont replace any prompt. Ill resume routine passes until our reconciliation is done." | 2026-11-23T23:39:57.025Z |
| D1 | #2436 | Merge after Terra and checks | A | "code review not terra" | 2026-11-23T23:40:14.556Z |
| D2 | #2436 | Keep F3 prose (applied) or restore the component | A | (empty) | 2026-11-23T23:40:29.139Z |
| D3 | CONTEXT.md / GOVERNANCE.md | Alignment and the historical-attribution clause | A | "fix docs, automerge, and close issue" | 2026-11-23T23:41:36.217Z |
| R1 | #2479 | Release timing | B | "use the canonical skill and release pypi regardless of the number" | 2026-11-23T23:42:36.401Z |
| R2 | #2479 | Version (9.5.1 / promote / 9.6.0) | (none selected) | "any" | (not in page db; pasted by founder in chat 2026-11-23) |
| R3 | sync-artifacts | Rotate or replace `RELEASE_PAT` | A | (empty) | 2026-11-23T23:43:06.706Z |
| R4 | #2509 | Merge order of the weekly report (feat title forces 9.6.0) | A | (empty) | 2026-11-23T23:43:39.557Z |
| C1 | #2455 | Lift the HOLD and merge order | A | (empty) | 2026-11-23T23:43:49.579Z |
| C2 | leonxlnx/cook | Add post-#2473 social provenance fields | A | (empty) | 2026-11-23T23:44:05.799Z |
| C3 | leonxlnx/cook | Confirm 4★ | A | (empty) | 2026-11-23T23:46:00.573Z |
| C4 | cook rulings | How the verbatim rulings land in the repo | C | "its done, i authorize merge" | 2026-11-23T23:45:28.671Z |
| C5 | #2452 #2446 | Post-merge intake close and cleanup | A | (empty) | 2026-11-23T23:45:51.120Z |
| A1 | #2490 | Ratify `gaia.skill-index/v2` contract | A | "approved" | 2026-11-23T23:46:29.857Z |
| A2 | #2490 | Guard B exact-path exemption | A | "update lexicon to only ban rarity in yggdrasil, not arbor" | 2026-11-23T23:47:21.035Z |
| A3 | #2490 | `sourceRevision` semantics | A | (empty) | 2026-11-23T23:47:28.258Z |
| A4 | #2490 | Expansion scope | B | "no its not, file backlog" | 2026-11-23T23:48:14.269Z |
| A5 | #2492 | Test alignment (3 commit-pinned subjects) | A | (empty) | 2026-11-23T23:48:26.757Z |
| A6 | #2492 | Narrow hikari9/office-submit before admission | A | (empty) | 2026-11-23T23:48:41.509Z |
| A7 | #2492 | Admit the 23 claims | A | (empty) | 2026-11-23T23:48:57.789Z |
| A8 | dev/arbor-ultra-126 | Land with gaia-skill-heaven#256 or first | A | (empty) | 2026-11-23T23:49:05.018Z |
| A9 | #2490 #2492 | Keep or remove `skip-scope-check` applied at 18:51Z | A | (empty) | 2026-11-23T23:49:11.591Z |

## What each choice authorizes (agent reading, recorded before acting)

The option text is the card's own wording from the packet. Where a note narrows or extends an option, the note governs. Anything not listed here stays unauthorized.

| Card | Option text | Agent action |
|---|---|---|
| X1 | B. Waive Terra for these PRs; accept independent Claude reviews as review of record | Review of record for #2436, #2494 (+ stacked #2507), #2493 and #2490 is `/code-review medium`, **at most 3 rounds per PR**, fixes applied after each round; the fix after the last round ships without a further round. |
| X2 | A. Accurate: I stopped the rounds | Terra is a temporarily available agent; the PR-body claim stands. Combined with X1 and the U3 note, cloud Claude sessions use `/code-review`, not Terra. |
| U1 | B. Merge #2468 into its base first so GitHub records it as merged, then retire | Merge #2468 (and #2469) into their bases with merge commits (no content change: both heads are already on `main`), then delete the retired branches listed on the card. |
| U2 | B. Founder ruling that the #2487 merge counts as the schema approval | Record the ruling; amend GOVERNANCE.md §2 so schema changes need the founder's approval only (the two-Core-Maintainer rule is retired). |
| U3 | A. Pursue the repo_envelope writer settlement; disclose red zero-write runs until then | File the writer issue (sibling suites on one repo are normal); disclose red runs; review by `/code-review`, no Terra. |
| W1 | B. Hold #2493 as draft until U3 and an independent review of 643da4df | Keep draft; run the X1 review on the delta; no merge this round. |
| W2 | B. Before activation only | The 643da4df review gates activation, not merge. |
| W3 | B. Yes: the 11-08 approval covers it | Record. No activation is performed in this round (staging variables stay empty). |
| S1 | A. Merge the stacked hardening into #2494, review, re-sanction scope at the new head, then merge #2494 | Merge #2507 into #2494, `/code-review` per X1, re-pin the scope exception at the new head, merge #2494 to `main`. |
| S2 | A. Rename the ledger ref to steward/evidence-pilot-<id> | Agent change in #2507 before it merges. |
| S3 | A. Approve now | Record approval of the pilot-b record (#1926, #1929, #1930; A1 only; cap 3). Execution is not part of this round (S4: Steward runs separately). |
| S4 | C. Leave it as is | `dev/steward-continuation-2026-11-23` untouched; Steward runs separately. |
| D0 | A. Pause the routine until #2436 merges | Founder paused it; routine passes resume after the reconciliation. |
| D1 | A. Merge #2436 after review and green checks | Review is `/code-review` (X1), not Terra. |
| D2 | A. Keep the prose (applied) | No change. |
| D3 | A. Alignment PR for the ratified parts; keep the historical clause, qualified as source attribution | Open the alignment PR, enable auto-merge, close the tracking issue on merge. |
| R1 | B. Release last, after this round's other main merges | Use the canonical `gaia-release` skill; publish to PyPI whatever the version number. |
| R2 | (none) "any" | Version follows the classifier. |
| R3 | A. Rotate RELEASE_PAT | Secrets rotation is an admin action the agent cannot perform; founder action. |
| R4 | A. Merge #2509 before the release and accept 9.6.0 | Merge before the release. |
| C1 | A. Merge #2455 once CI is green, before the release | — |
| C2 | A. Add the provenance fields via gaia dev evidence, re-stamp TM, regenerate, then merge | Done on #2455 before C1. |
| C3 | A. Keep 4★ | No change. |
| C4 | C. Both: docs(founder) PR landing the handover directory, and quote the rulings in the #2452 intake-close comment | "its done, i authorize merge": the agent may merge that PR. |
| C5 | A. Approve intake close, branch deletion and the badge PR | Run after #2455 merges. |
| A1 | A. Ratify v2; merge together with gaia-skill-heaven#256; add the parity pin | — |
| A2 | A. Approve the exact-path exemption | Plus: lexicon bans `rarity` only in the Yggdrasil context, not Arbor. |
| A3 | A. Keep the content digest | No change. |
| A4 | B. Clean the 2 stale and 1 orphan in-sprint; file the 83 missing as backlog | — |
| A5 | A. Approve as committed | No change. |
| A6 | A. Narrow hikari9/office-submit before admission | — |
| A7 | A. Admit all 23 (subject to A5 and A6) | Merge #2492 into `dev/arbor-ultra-126`. |
| A8 | A. Together with gaia-skill-heaven#256 | — |
| A9 | A. I applied it; keep it | Label stays; A9 finding closed. |

## Founder instruction in session (2026-11-24)

After the decision round, the founder wrote "merge" in the session. Asked which PRs that covered, the founder chose **"Arbor together (A8)"**, with this option text: *"Get #256 and #292 green first: diagnose and fix their red checks, three review rounds per X1. Merge #292 into #256, then land #256 (squash) and #2523 (merge commit) back to back."* This authorizes the agent to land gaia-skill-heaven#256 and gaia-skill-tree#2523 together once both are green. Per R1 = B, the 9.6.0 release (#2518) waits until both have landed.
