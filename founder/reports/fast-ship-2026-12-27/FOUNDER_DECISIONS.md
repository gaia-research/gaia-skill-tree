# Founder decisions, 27 December 2026

The founder answered the private review page of this campaign between 01:23 and 01:34 UTC and then wrote "done on my end." in the session.
Everything in quotes is copied word for word. The same rows are in `founder-decisions.json`. Card MD-10 of the 22 December page is
answered here, by `pr-2769`.

| Card | Applies to | Choice | What the card said happens next | Note |
|---|---|---|---|---|
| `craft-page` Should the research site stop reading the fusion table? | #2789 at c0d7c44a3e8317ab6c7239b4623f8f641e41ce79 | **Take the new results** | "The test there is updated, and you review the 44 changed names." | "im confused. These are very old problems. Gaia research reads what the tree has, and that should never change. it doesnt matter how the tree changed, fusion will always read the tree. Not sure what it doesnt have to read or what needs to be merged before resync. i just want it synced." |
| `pr-2775` Build every release from its own snapshot | #2775 at f9f661131f773273d6d923f7ee217fc1182a0f5e | **Needs changes** | "Say what in the note." | "why? patches and versioning has always been separate from releases. releases to pypi has some automation, but mostly manual. No auto patch release if this is what you are proposing. If the actual mechanism is broken then fine fix it" |
| `pr-2787` Mark a trust stamp stale when a post’s creator changes | #2787 at 7f728628cb2c441e7875f7b5630d755de9ab7734 | **Hold** | "It stays open and unchanged." | "ok hold on. Trust stamp? ive never heard of such a thing. Stamp is for hh index, trust magnitude is automated, and changes from creator triggers upstream. What is the trust stamp and why complicate things" |
| `pr-2778` Score evidence on the site as the engine does | #2778 at 9485d3d40c619274eac02d5195e12b3ed2a3e224 | **Prepare a preview** | "You decide after you have seen it." | - |
| `pr-2715` Allow one link edit beside a damaged record? | #2715 at 8e10c7b6a80d9d1f3271856b050ef8b92f9f6c2d | **Close it** | "The branch stays, so it can be reopened." | - |
| `pr-2769` What happens to the two Emil Kowalski skills? | #2769 at 2dd0cfc37edd11ab30dd789c236a8cdffaaf68f6, and card MD-10 | **Raise both to 3★** | "An agent rebuilds the change on its own and has it reviewed. You merge it." | "let the policy decide, not the declaration." |
| `gstack-open` gstack: settle the open issues and close them unedited? | garrytan/gstack decision 1, packet 223f19c49fbedc855f42889accd1aaa689a3ef8da8f3103d07e1b3f1be1bebc6 | **Yes, for these two issues** | "They are closed only after the instruction has moved and the plan was checked again." | - |
| `gstack-closed` gstack: may the closed issues stop holding it? | garrytan/gstack decision 2, packet 223f19c49fbedc855f42889accd1aaa689a3ef8da8f3103d07e1b3f1be1bebc6 | **Yes, for these two issues** | "They stay closed and unchanged." | - |
| `ruflo-open` Ruflo: settle the open issue and close it unedited? | ruvnet/ruflo decision 1, packet 20a75cbe33d3f0b3f6e14207c8ee301356261e9d8db4b76e6691182bb833ffd8 | **Yes, unedited** | "The November 4 repair is dropped." | - |
| `ruflo-closed` Ruflo: may the 31 closed issues stop holding it? | ruvnet/ruflo decision 2, packet 20a75cbe33d3f0b3f6e14207c8ee301356261e9d8db4b76e6691182bb833ffd8 | **Yes, for the 31 listed issues** | "They stay closed and unchanged." | - |
| `ruflo-agentdb` May ten of them also stop holding ruvnet/agentdb? | ruvnet/ruflo decision 3, packet 20a75cbe33d3f0b3f6e14207c8ee301356261e9d8db4b76e6691182bb833ffd8 | **Yes** | "Nothing holds ruvnet/agentdb any more." | - |
| `fusion-glyph` Which mark does a fusion have? | #1230 | none | - | "doesnt matter" |
| `share-graph` May the share page and older 3D graph draw fusions as fusions? | #1230 | **Yes** | "You see a preview before the merge." | "yes and auto merge" |
| `auto-triage` May the triage rule for “ultimate” proposals go? | #1230 | **Remove it** | "One rule goes from auto-triage.yml." | - |
| `required-check` Should “Stale Artifact Gate” block merges? | #2500 | **Right after the merge** | "You change the setting on GitHub." | "just infer, revert if bad." |

## How this campaign reads them

- **No card asked about merging #2797, and none of these answers merges it.** That merge stays with the founder.
- `craft-page`: the research site keeps reading whatever the tree has. The test there is updated and the craft data is synced after #2797 is on `main`.
- `pr-2775`: no automatic patch release may be added. Repairing the snapshot is fine if it is really broken. The founder merges.
- `pr-2787`: stays on hold. The founder's question gets an answer first.
- `pr-2769`: the calibration method decides. Both go to 3★ only if `gaia dev calibrate` allows it on the current evidence.
- `fusion-glyph`: left to the campaign, which uses `◇` as recommended. Cards, `gaia stats` and the skill lists in the terminal change visibly, so
  that part still comes back as a preview. (Corrected on 27 December: this line first named the skill explorer, but the website does not change.)
- `share-graph`: "auto merge" drops the preview for the share page and the older 3D graph only. The change goes into the integration branch
  after independent review and green checks, and reaches `main` with #2797.
- `required-check`: the card leaves the setting to the founder, right after the merge.
- The five watcher answers name their packets. They cover those issues only, and the order in the migration plan stays.

## What was done with them

State of 27 December 2026.

| Card | Result |
|---|---|
| `craft-page` | gaia-research #397 prepares the site for the filled table. It is merged. The next daily sync there puts the new results into its pull request #355, which then needs a review and a merge |
| `pr-2775` | Code unchanged. The description now says that it releases nothing on its own and changes no trigger. Waits for the founder's merge |
| `pr-2787` | Unchanged, on hold. The question about the stamp was answered in the session |
| `pr-2778` | A preview of the page was deployed. Merged into `main` after the founder's look (below) |
| `pr-2715` | Closed, branch kept |
| `pr-2769` | #2810 raises both skills to 3★. The method refuses 4★, because neither is the Origin of its bucket. #2769 is closed. #2810 is approved (below) and merged into `main` |
| the five watcher answers | #2815 lets exactly the named issues stop holding. Merged into the integration branch. The instruction in #2226 moved to #2817. The three open issues are closed |
| `fusion-glyph` | #2811 at `16b7203505dced634f264d42a53b03d8bf93d7ca`. Approved after the preview (below) and merged into the integration branch |
| `share-graph`, `auto-triage` | #2814, merged into the integration branch |
| `required-check` | After the merge of #2797, the founder makes "Stale Artifact Gate" a required check. How to undo it is in the checkpoint |

## Approval in the session, 27 December

After the before and after picture of #2811, and a message that named #2811 as waiting for that look, the founder wrote:

> good. I havent honestly touched the cli in a long time, these are good updates. Approved

The campaign read this as the approval of the visible terminal change in #2811 at the head above, including its three `registry/schema` copies, and
said so. The founder then wrote:

> approved the other updates as well

The message before the approval named four other updates, so this is read as the approval of their content at these heads: #2810 at
`2955b3d69038cddb882241e59eeaaf998b274e64`, #2814 at `4e95941bc57ac2bf4f01750d45f28a2540321848`, #2815 at
`4155a1fdab57086b3b34a3d21e0d5d6b48f073c8`, and the record text of #2816. Neither message names #2775 or #2778, and neither says who merges into
`main`. So those two still wait, and nothing goes into `main` on these words alone.

A moment later the founder added:

> go do your merges, checked preview and all.

The campaign carried out its merges into the integration branch on this. For the merges into `main` it asked once more:

> Do you want me to merge `gaia-research` #397, then #2797, #2810 and #2778 into `main` myself, each once its checks are green?

The founder answered:

> merge.

All four are merged. The exact numbers are in the checkpoint. #2775 and #2787 were not part of the question and are unchanged by this campaign.

## Still to decide

- **Ruling C1 of 4 November (#1833).** Its repair is dropped, but the record `founder/steward/decisions/issue-question-q-08ecd62d.json` stays in force.
  It makes the Steward hold every new open issue for `ruvnet/ruflo` and `ruvnet/agentdb` without a notice, so also the new one that the watcher
  creates. No card asked about this. Recommendation: end that hold now that #1833 is closed.
- **#1833** was closed with the reason "not planned". Closed as "completed", it would come back on the founder desk as a false question.
