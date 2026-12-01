# Arbor pair: Auto Office × Sol Loop — admitted records and combined findings

Date: 2026-12-01. Research record: gaia-research pull request 348 (round 3, independent) and pull request 346 (rounds 1 and 2). Tracking: #2564; earlier drafts: #2565.

## Founder ruling (verbatim, 2026-12-01)

> Accepted as Tie + tiny gain, unproven and honestly not worth it. Keep Auto Office as is, no need for a fuse with sol loop. Basically, it was tuned really well such that the "legendary" sol loop doesn't really improve it. But post the interesting findings in Arbor, and additional analysis discovered during runs for future studies. Merge and make sure gaia-skill-tree also has the findings showing in the frontend (arbor). Open the dev preview for my visual stamp before merge, then merge all your work in repos required.

Follow-up the same day: "you may already check in the 'previous' runs and combine them with your findings, if you can find them".

## What this branch admits

| Record | Digest | Note |
|---|---|---|
| Edge declaration `arbor-pair.sol-loop-x-auto-office.v1` | `dc13f6b5…59e9` | The draft from #2565, content unchanged (same canonical digest). Two claims: `duplicates` (Sol Loop after an approved Office review overlaps) and `conflicts` (Sol as Office lane reviewer). Declared 2026-11-29, before the observations below. |
| Edge observation, exploratory fixture r2 | `67b13b72…cd3a` | Office alone 0.50, Office then Sol Loop 0.50; 3 trials each |
| Edge observation, held-out fixture r6 | `0597b8fe…a308` | 0.75 against 0.80 over 5 pairs; one pair gained one repair |
| Edge interpretation, claim `sol-loop-after-office-review-overlaps` | `c1ac3c98…2836` | Support `inconclusive`. Authority: the founder's ruling above; text prepared by an agent. |

Not admitted: the two round-1 observation drafts in #2565 (withdrawn as support in round 2: their fixtures had no headroom). No interpretation of the `conflicts` claim: it stays `expert-declared` and untested.

Projection after replay: 5 edges (was 3), `pairsEvaluated` 1 (was 0). `t3dotgg/sol-loop` gains its first pin and runtime record.

## What the site shows

The dossier and home page already listed declared relations and labelled every one "unmeasured". With an observed, interpreted edge on record that label would be false, so four files change (`docs/js/atlas-core.js`, `atlas-dossier.js`, `atlas-home.js`, `atlas-benchmarks.js`):

- Every dossier relation card now states its evidence on its caption line. A relation with observations reads "inconclusive · 2 observations · governed reading" and links to the interpretation record; one with none reads "expert-declared · unmeasured". This adds the word "unmeasured" to the three older relation cards, which previously relied on the section header for it.
- Section headers count instead of asserting: "1 of 2 observed · rest unmeasured" on a dossier, "1 of 5 observed · rest unmeasured" on the home page. An observed relation is described as "read under governance" only when an interpretation exists.
- "1 Arbor pair evaluated" is singular.

Layout, tokens and components are unchanged. The founder approved the preview on 2026-12-01; the header counts, the singular and the link text ("Read the governed interpretation record") were corrected afterwards on an independent pre-merge review. Checked at 1440 px and 390 px.

## Combined findings, rounds 1 to 3

Evidence class throughout: workstation smoke evidence on subscription accounts.

| # | Finding | Rounds | Strength |
|---|---|---|---|
| 1 | Sol Loop after an Auto Office review added one seeded repair in 1 of 8 composition trials and lost none (0.00 and +0.05, margin 0.15) | 3 | inconclusive under the pre-registered rule; a tendency toward overlap |
| 2 | Auto Office with a review gear repaired more than the bare executor on both usable fixtures (+0.28, +0.50) at 3 to 15 times the wall time for runs that landed (19 for the one that stalled) | 3 | seen on two fixtures; not the confirmatory contrast |
| 3 | Sol Loop alone: +0.06 to +0.11 over its baseline on one fixture | 3 | below the margin; one fixture |
| 4 | The Sol Loop stage costs 9 to 30 minutes; Sol gave a final approval in 3 of 8 composition trials, and in round 1 never approved in 3 rounds | 1, 3 | observed |
| 5 | Fixtures written by the benchmark lead were solved by the no-skill baseline in 8 of 9 calibration runs; real upstream fixes with files omitted gave 2 usable of 6 gated (2 ceiling, 2 floor) | 1, 2, 3 | observed; the reason two rounds could not measure |
| 6 | Sol Loop in Claude Code needs a user-supplied route to Sol and reports a blocker without one; in Codex it spawns a native Sol child | 1, 2, 3 | observed on every attempt |
| 7 | Native Codex Sol child: low effort by default, inherits the parent sandbox, messages not readable from the run record | 2 | one probe |
| 8 | Auto Office selects Sol as reviewer only by explicit pin; the pinned lane was mixed in both rounds that tried it (escalated at the cap in round 1; fell back to GPT Luna in round 3) | 1, 3 | one lane each; does not test `conflicts` |
| 9 | Auto Office's reviewer was not constant across runs, including runs whose plan previewed another reviewer | 3 | 8 runs |
| 10 | Three of eight Auto Office runs reached a review-exhaustion gate, each over a request for `OFFICE_SELF_REVIEW.md`, which Office removes at submit; one stalled, two needed a waiver | 3 | 8 runs, from Office's event and gate logs; the benchmark prompt may contribute |
| 11 | Auto Office does not pass `CODEX_HOME` (or the Claude config directory) to agents it dispatches; they run under the operator's real home | 2, 3 | source-read and observed |
| 12 | Auto Office's hook installer writes the default Claude settings path and ignores `CLAUDE_CONFIG_DIR` | 3 | observed |
| 13 | Baseline contamination surfaces: the phrase "sol loop" triggers Claude Code's bundled `loop` skill when Sol Loop is absent; a Codex agent told the name can read a copy elsewhere on disk | 2 | negative controls |
| 14 | The registry pin for `hikari9/auto-office` is about a thousand commits behind upstream; round 3 tested the pin, rounds 1 and 2 a later release | 1, 2, 3 | fact; a pin refresh is a separate curation decision |

## Hell-Heaven: a hypothesis, not a stamp

The founder's view on 2026-12-01 was that Auto Office belongs on the Hell side. Read against the stamp rubric (gaia-research `docs/skill-heaven/R1-STAMP-TAXONOMY-SYNTHESIS.md`), the runs are consistent with that and suggest a low tier at most: writes stayed in its own worktrees behind checks and review and nothing was pushed (S1), but dispatched agents ran under the operator's real account with no environment gate (S2), and cost containment was weak, with one stalled run and three review-exhaustion gates in eight (S5). It does not fit the Heaven criteria: its core function is writing and dispatching, and it raised repairs without reducing variance. Sol Loop is closer to a Heaven-shaped interactive loop, with no demonstrated convergence gain.

None of this is a stamp or a governed finding. No Hell-Heaven benchmark was run, no S-row probe was executed, and no Arbor record here carries a stamp. Both dossiers correctly show "Not measured".

## Dispositions

- The `conflicts` claim is admitted untested and shows on both dossiers; the founder approved the preview with it visible.
- gaia-skill-tree #2565 (earlier drafts) is closed as superseded by this branch.
- gaia-research pull request 346 (rounds 1 and 2) is merged as the record of the earlier rounds.
- The registry pin for `hikari9/auto-office` is deliberately left where it is: these records are pinned to it, and a refresh would detach them.

## What would need new work (not planned)

- The `conflicts` claim has no clean test. It needs lanes where Sol actually reviews every round.
- Tie against small gain needs a few dozen composition pairs seeded from Office trees that still have defects left.
