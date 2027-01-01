# Issue Backlog Next Queue

Updated: 2027-01-01 (G12 weekly documentation run)

This file replaces the 2026-08-04 queue that readied `dev/issue-backlog` for the #1395 merge. #1395 merged the same day, so every "close after #1395" and "final-review" step in that queue is done. The old text is in git history: `git show f4884fbe4:founder/ISSUE_BACKLOG_NEXT.md`.

## Where the backlog stands

- Open issues (pull requests excluded): **243** on 2027-01-01 (247 on 2026-12-25, 270 on 2026-12-18, 67 on 2026-08-04). Counted by paging `GET /issues?state=open` and dropping pull requests.
- By label: `needs-triage` 83, `intake` 71 (of which `upstream:child` 66), `tech-debt` 33, `enhancement` 29, `CLI` 16, `evidence` 14, `RFC` 12, `frontend` 11, `documentation` 10, `infrastructure` 6.
- Every issue and pull request number below was read from the API on 2027-01-01. A state that changes later is not tracked here.

## 1. Open issues with an open pull request

| Issue | PR | Note on 2027-01-01 |
|---|---|---|
| #2813 | #2829 | open |
| #2830 | #2876 | open |
| #2862 | #2864 | open |
| #2833 | #2834 | open |
| #2837 | #2871 | open |
| #2836 | #2872 | open |
| #2854 | #2855 | open |
| #2812 | #2819 | open, visible design change: founder review |
| #2710 | #2775 | open; the 2026-12-30 review asks for a founder decision on its `CLAUDE.md` and `CONTEXT.md` lines |
| #2697 | #2698 | open; the 2026-12-30 review found its registry snapshot two weeks old |
| #2865 | #2858 | open (SEO reconciliation blocked by strict API projection drift) |

## 2. Resolved on `main`, issue still open

Closure goes through `gaia-steward-issue-hygiene`, not by hand.

| Issue | Resolved by | Note |
|---|---|---|
| #2831 | #2832 (2026-12-28) | The issue's last comment says the closing keyword did not fire. |
| #2549 | #2778 (2026-12-27) | The PR names the issue; a later comment lists more engine-versus-site differences, so check them before closing. |

## 3. Needs a look

| Issue | Observation |
|---|---|
| #2732 | Every `pull_request_target` workflow ends in `startup_failure` (opened 2026-12-19; failing since at least 2026-12-07). A repository or organization Actions setting, so it is the founder's to read; no agent session can. Nothing auto-merges or auto-labels until it is fixed. |
| #2740 | Founder review: 13 registry records retired upstream (HyperFrames). |
| #2874 | Steward: the daily run re-dispatches debts already built on the integration branch. |
| #2817 | Curate `garrytan/modernize` as its own intake (reuses `stale-pr-reconciliation`); L4 topology approval stays with the founder. |
| #2850, #2851, #2861 | Upstream release issues (`needs-triage`). |

## 4. Held until the founder releases them

| Issue | Reason |
|---|---|
| #1028 | Shared `scripts/lib` package; draft-held. |
| #1060 | Destructive history rewrite; needs its own gate and rehearsal. |
| #990 | Commit identity posture for delegated worker commits. |
| #1101, #1102, #1104 | Umbrella RFCs: evidence integrity, CLI local-first defaults, governance of the canonical graph. |
| #1178 | Whether `skill-trees/` leaves this repo. |
| #1302, #1267 | Lexicon-of-record and source-of-truth archival. |
| #1307, #1308, #1309 | Agent Skills install standard, trending automation, blog publishing pipeline. |

## 5. Engineering candidates still open from August

| Issue | Why next |
|---|---|
| #1393 | Re-home and recalibrate `karpathy/autoresearch`; evidence-gated. |
| #1194 | TM-over-time on profiles; confirm it is still wanted. |
| #638, #652, #858, #952, #964, #973, #1001 | Deferred roadmap and research items. |

(#1230, the dead type-enum reads, is closed.)

## 6. Standing community and badge issues (leave open)

- #844, #845, #847, #848, #983, #984: contributor invitations.
- #455, #494, #495, #1326: badge roadmap and assets.

## 7. Clusters opened since August

Not exhaustive; use labels for the full list.

- **CI and infrastructure:** #2496, #2732, #2862, #2865.
- **Steward:** #2283, #2415, #2416, #2418, #2419, #2426, #2434, #2447, #2658, #2671, #2854, #2874.
- **CLI gaps:** #2277 and #2583 (no verb corrects or relinks a frozen record), #2831, #2837, #2880 (`review_meta_close stage` leaves out the sitemap and Atlas pages).
- **Website endgame and redesign (founder-gated, user-visible):** #2462, #2463, #2464, #2481 to #2484, #2528.
- **Arbor:** #2488, #2489, #2517, #2563, #2659.
- **Intake queue:** 71 issues labelled `intake`, e.g. #2438, #2477. L4 topology approval stays with the founder.
