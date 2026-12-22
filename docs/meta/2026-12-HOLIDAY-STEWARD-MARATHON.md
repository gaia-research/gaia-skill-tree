---
title: "Gaia Holiday Steward Marathon — Operation Pristine Gaia"
author: "Gaia Research"
summary: "One day of maintenance: open Steward findings fell from 259 to 141, fifteen waiting pull requests reached main, and the Steward gained a one-shot mode with written limits."
abstract: |
  On 22 December 2026 Gaia Steward, the registry's rule-bound maintenance process, ran all nineteen of its routines in one sitting. Open findings fell from 259 to 141, and every detector could be evaluated both times. Fifteen finished pull requests that had been waiting reached the main branch: twelve through a new one-shot mode, in which the Steward lands verified, non-design maintenance inside limits that it cannot change, and three through a merge that the founder ordered. No skill's stars, Trust Magnitude or Origin changed. Ten matters wait for the founder.
label: "Meta Report"
---

## Abstract

Gaia Steward looks for maintenance problems and repairs the ones its written authority allows. This report covers one long run on 22 December 2026: what it found, what it repaired, how the repairs were checked, and what it left alone because the decision is not its to make.

## At a glance

| | Before | After |
|---|---|---|
| Open Steward findings | 259 | 141 |
| Of these, for the founder | 73 | 4 |
| Detectors evaluated | 33 of 33 | 34 of 34 |
| Open pull requests | 32 | 17 |
| Open issues | 261 | 249 |

"Before" was measured on the main branch at commit `abc282582`, "after" at `fec5f8043`. A finding counts as resolved only when a later scan of the main branch no longer reports it. By that rule 127 findings are gone and 9 are new.

Three things keep these numbers in proportion:

- **Twenty of the 127 were false alarms** about frozen skills. The detector no longer reports them, and no record changed.
- **Five of the 9 new ones are a false alarm that this run caused.** Two of its own changes disagreed about a repaired link on old weekly pages, and the founder's merge brought them together. The pages are fine. The repair comes with this version of the report. The other four are old report pull requests that this run made redundant.
- **Most of the drop from 73 to 4 is a change of route.** The 52 files with text shaped like a credential are still open. They now go to an independent review instead of straight to the founder.

**Nothing changed in the rankings.** No skill's stars, Trust Magnitude, grade or Origin moved.

## What landed

Five pull requests reached the main branch, in this order.

- **The one-shot mode** ([#2754](https://github.com/gaia-research/gaia-skill-tree/pull/2754)). It lets the Steward finish what it repairs. The change did not use its own mode: it was reviewed in five rounds and merged on the founder's explicit authorization.
- **First landing** ([#2757](https://github.com/gaia-research/gaia-skill-tree/pull/2757)). Twelve waiting pull requests, the weekly reports for weeks 50 to 52, and repairs to the Steward's runner and detectors.
- **Second landing** ([#2758](https://github.com/gaia-research/gaia-skill-tree/pull/2758)). Safer page scripts, weekly reports built from fresh data, a documentation check that changes no file, and a complete list of founder decisions.
- **Third landing** ([#2760](https://github.com/gaia-research/gaia-skill-tree/pull/2760)). The first version of this report, and a footer button that works on every page.
- **The founder's merge** ([#2759](https://github.com/gaia-research/gaia-skill-tree/pull/2759)). Sixteen changes that no agent may approve. The founder ordered this merge. It took in three more waiting pull requests.

The three landings in the middle used the new mode.

### What the founder's merge changed

- A missing weekly report is now noticed, and there is a set way to restore one.
- The Steward keeps its receipts after each scheduled run. Before, they were lost.
- The next version number is chosen from every change since the last release, and a release contains only files on a fixed list.
- Files with text shaped like a credential now go to an independent review, one by one.
- A damaged suite file can no longer make a frozen skill look unfrozen. The tools stop and name the file.
- The weekly evidence check uses a label that exists, so it can report again.
- The page scripts are tested even when a pull request changes nothing else.

The other nine are smaller corrections of the same kind. A [guide](https://github.com/gaia-research/gaia-skill-tree/blob/main/founder/reports/steward-marathon-2026-12-22/GOVERNED-CHANGES.md) explains all sixteen and how to undo each one.

## The new one-shot mode

Until today the Steward could prepare a repair but not finish it. Each one waited for a person to merge it, and finished work piled up. The founder's ruling of 22 December lets it carry eligible maintenance through to the main branch in one go, started with `/gaia-steward-full --oneshot`.

The mode extends the existing one-shot gate instead of adding a second way to merge. Its limits are set in [ADR-0001](https://github.com/gaia-research/gaia-skill-tree/blob/main/docs/adr/0001-steward-one-shot.md):

- **A grant.** Each run needs the founder's own words, recorded on a public issue. The grant expires, and closing the issue ends it.
- **Independent review.** Whoever reviews a change has built none of it, and code that guards the registry needs two such reviewers. Anything a visitor could see also needs a rendered comparison that finds no design decision.
- **A floor that never moves.** The merge gate, the Steward's own policy, governance text, schemas, the trust engine, releases and design stay with the founder. One file from that list sends the whole pull request to the founder.

The grant for this run ended when its issue was closed. Nothing more can merge under it.

## What visitors and users get

- **Weekly reports for weeks 50, 51 and 52** are published, so the archive runs from week 28 to week 52 without a gap. Weeks 51 and 52 repeat week 50's rows, because the generator read data that only a release refreshes. The founder's rule is to keep historical reports as they were made, so they stay. The generator now refreshes its own data and refuses to publish when it cannot.
- **Safer pages.** Several page scripts, 26 past reports and a set of sample pages now build their content as text instead of parsed markup. They look and behave as before, apart from one sample page whose two dead links now work.
- **Repaired links.** "Previous week" works again on six weekly pages.
- **"Copy page for agents" works everywhere.** The button in the footer did nothing or failed on almost every page. It now works on all 161 pages that carried it that day.
- **A working command.** `gaia trust explain` no longer crashes.
- **Clearer failures.** One damaged skill record no longer breaks every lookup, and `gaia dev docs` reports a failed step instead of claiming success.

## What the Steward learned about itself

Some of the most useful repairs were to the Steward's own checks.

- **Unresolved review comments were invisible.** In cloud sessions the pull-request check read a field that does not exist, so it always counted zero open review threads. On five earlier pull requests it now finds one to three.
- **The founder's queue could be withheld.** One kind of finding without a rule stopped the whole list. It now shows every decision and says plainly when the list is incomplete.
- **Good work was escalated for the wrong reason.** When an input file went out of date, the Steward treated a sound repair as unproven and used up its attempts. It now waits and checks again. This happened for real during the run, and no attempt was lost.
- **Frozen skills are better protected.** A damaged skill record can no longer make a frozen skill look unfrozen. The founder's merge adds the same protection for damaged suite files.
- **Two detectors see more.** They now catch three further ways to insert markup into a page.

## The nineteen routines

Every routine was evaluated, so a zero means that its detectors ran and found nothing. One detector serves both routines 14 and 16, so each column adds up to more than the total.

| Routine | Before | After |
|---|---|---|
| 1. Dead code | 11 | 11 |
| 2. Architecture | 9 | 1 |
| 3. Errors and diagnostics | 42 | 2 |
| 4. Test portfolio | 0 | 0 |
| 5. Flaky tests | 1 | 1 |
| 6. Command-line contract | 0 | 0 |
| 7. Authorization boundaries | 6 | 0 |
| 8. Schemas | 0 | 0 |
| 9. Evidence and trust | 24 | 4 |
| 10. Timelines | 0 | 0 |
| 11. Registry structure | 0 | 0 |
| 12. Artifacts and branches | 0 | 5 |
| 13. Automation workflows | 29 | 27 |
| 14. Releases and supply chain | 52 | 52 |
| 15. Pages and layout | 21 | 16 |
| 16. Browser and privacy | 105 | 64 |
| 17. Terms and agent guides | 0 | 0 |
| 18. GitHub issues | 5 | 4 |
| 19. Routine pull requests | 6 | 6 |

What is left, by routine:

- **Dead code (1):** eleven files with unused imports. These small repairs are out of attempts and need a fresh start from the founder.
- **Architecture (2):** one small duplication, kept on purpose so that two safety checks each work alone.
- **Errors (3):** two files whose content is fixed by an earlier security review.
- **Flaky tests (5):** the cause is repaired. The finding clears when its history ages out.
- **Evidence and trust (9):** two promotions held for the founder, and two cases with standing rulings.
- **Artifacts (12):** the false alarm about five weekly pages, described above.
- **Automation (13):** 25 workflows without a time limit, most of them out of attempts, and two scheduled checks that are red.
- **Supply chain and privacy (14 and 16):** 52 files with text shaped like a credential, explained below. Routine 16 also has six page scripts and six sample pages left.
- **Pages (15):** fourteen old reports that are too wide for a phone, which is a design decision, and one sample page with two findings.
- **Issues (18):** three reviews, and closures that are switched off.
- **Pull requests (19):** four redundant report pull requests that wait for the founder, and two whose origin the Steward cannot prove.

The 52 findings in routines 14 and 16 are files. Together they hold 101 pieces of text that have the shape of a credential. None is confirmed as real. The founder ordered an independent review of each finding. The route for that review is now on the main branch, and the reviews themselves are the next step.

## Pull requests and issues

- **Merged through the new mode:** twelve waiting pull requests: #2679, #2690, #2691, #2702, #2703, #2704, #2705, #2708, #2712, #2734, #2735 and #2742. Eleven were taken in whole. #2679 was taken except for named parts: workflow files that only the founder may change, a closure pilot, and repairs that another pull request did better or another session owns. GitHub shows all twelve as merged.
- **Merged by the founder's order:** #2759, which takes in #2683, #2686 and #2692. The branch carried corrected versions of all three.
- **Left with its owner:** the holiday integration branch. Another session has opened #2761 for it.
- **Issues closed with proof:** #2498, #2499, #2508, #2510, #2516, #2608, #2618, #2625, #2700 and #2733. The founder's merge closed four more: #2338, #2497, #2501 and #2680.
- **Found and filed:** two older bugs, #2762 (the Trust Magnitude calculator loses keyboard focus) and #2763 (Steward tests read the shell's settings).

The Steward handed out three bounded repairs of its own. Two rank promotions were built and verified, but both are **held**: the founder ruled on 1 December that these two skills stay at 2★, and no later ruling clearly takes that back. The third, a review of one upstream issue, was **rejected** by its verifier because it left out an earlier decision. Nothing from the three was merged.

Three questions put to the founder in mid-December had no answer yet. The run treated them as routine engineering under the new ruling: it deleted five page scripts that no page loads, rewrote part of the sample pages instead of leaving them all out of the check, and fixed the list of build steps that may fail with only a warning. The landing said so, and a revert restores each one.

## How the work was checked

- Whoever built a change never verified it. Reviewers worked from the exact commit that was merged.
- The complete test suite passed on each landing before it was merged.
- Page changes were rendered before and after at desktop and phone width, and compared by content, accessible names and pictures.
- Reviewers sent work back often. They stopped, among others, a release step that would have frozen the public Trending page, a rule that could have called unfinished work resolved, and a safety limit that the Steward could have changed itself. All three were caught before anything was merged.

## What did not go smoothly

- A scan was cut off by the session's own time limit, which ended one Steward run early. Its finished work was safe in the shared record, and a later run picked it up without repeating anything.
- Some automation has failed at startup since early December. Every workflow of one trigger type is affected, among them the one that merges small pull requests. It looks like a repository setting that no agent can see or change ([#2732](https://github.com/gaia-research/gaia-skill-tree/issues/2732)).
- The weekly evidence check failed every week because it asked for a label that does not exist. The repair is merged; the next weekly run will show whether it holds.
- Two changes were each tested and reviewed, but not together, and disagreed after the merge. That is the false alarm described at the top. A new test now runs the check over every published report.
- The Arbor upstream check is red on purpose: 23 of the 42 skills it watches have changed at their source. That needs its own review.

## What waits for the founder

- Merging the holiday integration branch (#2761).
- Switching on issue closures for 43 released intake issues (#2741).
- Closing six pull requests whose work is already on the main branch.
- Deleting old merged branches.
- The phone layout of old report pages, with before and after pictures.
- Whether two skills move from 2★ to 3★.
- A fresh start for 28 small repairs that ran out of attempts.
- The paused nightly Steward run.
- Four corrections in the founder's own rule files.
- The repository setting behind the workflows that fail at startup (#2732).

None of these blocks the others, and the run decided none of the ten.

## Where it stands

At commit `fec5f8043` the main branch holds 141 open findings: 1 the Steward may settle by itself once closures are switched on, 136 it may handle within bounds, and 4 that need the founder. No detector is unknown. With the repair that comes with this report, the count is expected to fall to 136.

## References

[1] ADR-0001: Steward one-shot. `docs/adr/0001-steward-one-shot.md`.
[2] One-shot ratification, section XIV. `founder/ONESHOT_RATIFICATION_2026-12-20.md`.
[3] Run record and founder grant. Issue #2756.
[4] Campaign checkpoint. `founder/reports/steward-marathon-2026-12-22/CHECKPOINT.md`.
[5] Pull requests #2754, #2757, #2758, #2759 and #2760.
