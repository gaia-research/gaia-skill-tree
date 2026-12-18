# Issue Backlog Next Queue

Updated: 2026-12-18 (G12 weekly documentation run)

This file replaces the 2026-08-04 queue that readied `dev/issue-backlog` for the #1395 merge. #1395 merged the same day, so every "close after #1395" and "final-review" step in that queue is done. The old text is in git history: `git show f4884fbe4:founder/ISSUE_BACKLOG_NEXT.md`.

## Where the backlog stands

- Open issues (pull requests excluded): **270**. On 2026-08-04 it was 67; 215 of today's open issues were opened after that date.
- By label: `intake` 82 (of which `upstream:child` 68), `needs-triage` 86, `tech-debt` 53, `enhancement` 29, `CLI` 21, `infrastructure` 14, `RFC` 12, `frontend` 10, `documentation` 10.
- Of the 54 issues the August file named, 21 are closed (#868, #1004, #1201, #1202, #1231, #1264, #1268, #1336, #1375, #1404, #1419 and the sprint PRs). The 33 still open are listed in sections 3 to 5.

## 1. Open issues with a pull request that closes them

Merge the PR; no new work is needed.

| Issue | PR | State on 2026-12-18 |
|---|---|---|
| #2516, #2618 | #2703 | ready, independent review clean |
| #2498 | #2704 | ready, independent review clean |
| #2608 | #2708 | ready |
| #2701 | #2706 | ready, independent review clean |
| #2697 | #2698 | ready, independent review clean |
| #2680 | #2691 | draft |

## 2. Needs a look before closing or continuing

| Issue | Observation |
|---|---|
| #2278 | Scheduled Upstream Watcher runs failed 2026-12-07 to 2026-12-13 (exit 3: same-run umbrella identity conflict for `garrytan/gstack`) and have succeeded since 2026-12-14. The "215 vs 218" symptom in the title is not the December cause. Verify, then close or retitle. |
| #2504 | Weekly Evidence Health Check still fails in its "Open issue on failures" step (run 49426028801, 2026-12-15). |
| #2700 | Steward reports frozen skills as `trust_stamp_stale`; #2684 (draft, FD-02) addresses frozen stale stamps. |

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
| #565, #638, #652, #858, #952, #964, #973, #1001 | Deferred roadmap and research items. |

## 5. Standing community and badge issues (leave open)

- #844, #845, #847, #848, #983, #984: contributor invitations.
- #455, #494, #495, #1326: badge roadmap and assets.

## 6. Clusters opened since August

Not exhaustive; use labels for the full list.

- **CI and infrastructure:** #2495, #2496, #2497, #2499, #2500, #2501, #2512 (watcher repo-envelope writer), #2338.
- **Steward:** #2283, #2415, #2416, #2418, #2419, #2420, #2426, #2434, #2447, #2658, #2671.
- **CLI gaps:** #2277 and #2583 (no verb corrects or relinks a frozen record), #2513, #2593, #2594, #2454, #2453.
- **Website endgame and redesign (founder-gated, user-visible):** #2462, #2463, #2464, #2481 to #2484, #2528.
- **Arbor:** #2488, #2489, #2517, #2563, #2659.
- **Intake queue:** 82 issues labelled `intake`, e.g. #2274, #2275, #2438, #2476, #2477, #2521, #2707. L4 topology approval stays with the founder.
