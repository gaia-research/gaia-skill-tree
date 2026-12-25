# Issue Backlog Next Queue

Updated: 2026-12-25 (G12 weekly documentation run)

This file replaces the 2026-08-04 queue that readied `dev/issue-backlog` for the #1395 merge. #1395 merged the same day, so every "close after #1395" and "final-review" step in that queue is done. The old text is in git history: `git show f4884fbe4:founder/ISSUE_BACKLOG_NEXT.md`.

## Where the backlog stands

- Open issues (pull requests excluded): **247** on 2026-12-25 (270 on 2026-12-18; 67 on 2026-08-04).
- By label: `needs-triage` 79, `intake` 71 (of which `upstream:child` 66), `tech-debt` 45, `enhancement` 29, `CLI` 18, `evidence` 14, `infrastructure` 12, `RFC` 12, `frontend` 11, `documentation` 10.
- Of the 54 issues the August file named, 22 are closed (#565, #868, #1004, #1201, #1202, #1231, #1264, #1268, #1336, #1375, #1404, #1419 and the sprint PRs). The 32 still open are listed in sections 3 to 5.

## 1. Open issues with a pull request that closes them

Merge the PR; no new work is needed. The 2026-12-18 rows #2703, #2704, #2706, #2708 and #2691 merged on 2026-12-21 and 2026-12-22 and closed #2516, #2618, #2498, #2701, #2608 and #2680.

| Issue | PR | State on 2026-12-25 |
|---|---|---|
| #2504 | #2771 | open, ready |
| #2697 | #2698 | open, ready |
| #2549 | #2778 | draft |
| #2762 | #2767 | open, ready |
| #2763 | #2766 | open, ready |
| #2770 | #2779, #2781 | drafts (partial: the scanner self-match guard and the recovery steps) |

## 2. Needs a look before closing or continuing

| Issue | Observation |
|---|---|
| #2278 | Scheduled Upstream Watcher runs failed 2026-12-07 to 2026-12-13 (exit 3: same-run umbrella identity conflict for `garrytan/gstack`) and have succeeded on every run from 2026-12-14 to 2026-12-24. The "215 vs 218" symptom in the title is not the December cause. Verify, then close or retitle. |
| #2732 | Every `pull_request_target` workflow ends in `startup_failure` (open since 2026-12-07). A repository or organization Actions setting, so it is the founder's to read; no agent session can. Nothing auto-merges or auto-labels until it is fixed. |
| #2740 | Founder review: 13 registry records retired upstream (HyperFrames). |
| #2710 | Patch-release wheels ship with no bundled registry snapshot; #2775 (open) builds every wheel from its own release snapshot. |

## 3. Held until the founder releases them

| Issue | Reason |
|---|---|
| #1028 | Shared `scripts/lib` package; draft-held. |
| #1060 | Destructive history rewrite; needs its own gate and rehearsal. |
| #990 | Commit identity posture for delegated worker commits. |
| #1101, #1102, #1104 | Umbrella RFCs: evidence integrity, CLI local-first defaults, governance of the canonical graph. |
| #1178 | Whether `skill-trees/` leaves this repo. |
| #1302, #1267 | Lexicon-of-record and source-of-truth archival. |
| #1307, #1308, #1309 | Agent Skills install standard, trending automation, blog publishing pipeline. |

## 4. Engineering candidates still open from August

| Issue | Why next |
|---|---|
| #1230 | Dead type-enum reads (`ultimate`/`unique`/`extra`) remain in shared scripts and CLI. |
| #1393 | Re-home and recalibrate `karpathy/autoresearch`; evidence-gated. |
| #1194 | TM-over-time on profiles; confirm it is still wanted. |
| #638, #652, #858, #952, #964, #973, #1001 | Deferred roadmap and research items. |

## 5. Standing community and badge issues (leave open)

- #844, #845, #847, #848, #983, #984: contributor invitations.
- #455, #494, #495, #1326: badge roadmap and assets.

## 6. Clusters opened since August

Not exhaustive; use labels for the full list.

- **CI and infrastructure:** #2495, #2496, #2500, #2512 (watcher repo-envelope writer), #2732.
- **Steward:** #2283, #2415, #2416, #2418, #2419, #2420, #2426, #2434, #2447, #2658, #2671.
- **CLI gaps:** #2277 and #2583 (no verb corrects or relinks a frozen record), #2513, #2593, #2594, #2454.
- **Website endgame and redesign (founder-gated, user-visible):** #2462, #2463, #2464, #2481 to #2484, #2528.
- **Arbor:** #2488, #2489, #2517, #2563, #2659.
- **Intake queue:** 71 issues labelled `intake`, e.g. #2438, #2477, #2707 (#2274, #2275, #2476 and #2521 are closed). L4 topology approval stays with the founder.
