---
title: "November 2026: Every Record Re-read, Origin Earned at 2★, Support Skills Unranked"
author: "Gaia Research"
summary: "November re-read all 786 records, rebuilt the site, limited Origin to Named Skills at 2★ or above, made support skills unranked and retired Champion. 20 decisions wait for the founder."
abstract: |
  November was the monthly closeout under Yggdrasil IV, not a new Yggdrasil generation. Every one of the 786 records in the Gaia Skill Tree registry was read again against the current rules by a 13-dimension sweep, and 110 of its findings were re-checked independently. Five rule changes alter what the registry shows. Origin now goes only to a Named Skill published at 2★ or above. Helper skills that exist only to support another skill became unranked support pieces. The title "Champion" was retired in favour of listing the Origin holder first. Renamed projects keep their history and their old ids. A 4★ or higher rating now needs live-usage evidence from outside this project. The website was rebuilt on new page templates with two views of the same skills. No grade boundary or per-type evidence weight changed; two scoring parameters did. The registry changes are sealed on a separate branch and reach the main branch only when the founder merges them, and 20 decisions remain held for the founder.
label: "Meta Report"
---

## Abstract

November closed one month of work under Yggdrasil IV. It changed who can hold Origin, which skills carry stars, and how renamed projects are counted. It changed no grade boundary, per-type evidence weight or Fusion Score rule. Two scoring parameters changed: the cap on evidence a suite component inherits, and the treatment of a skill author's own public demonstrations.

## November at a glance

**November is not a new Yggdrasil generation.** Gaia names its major rule sets Yggdrasil I to IV. Yggdrasil IV, ratified on 25 October, still governs: trust is challenge-driven and reversible, and only an approved decision moves a rating. November was a monthly closeout: a month of work reviewed, reconciled and recorded in one file, the **closeout ledger**. The ledger is sealed, meaning it is tied to a fixed commit and a cutoff of 2 December, 09:30 UTC, so it can be reproduced. Its verdict is **held**: some decisions still wait for the founder. Of the 92 founder decisions traced in the dispositions record that accompanies the ledger, 52 were carried out, 20 needed no change and 20 are held. None of the held items is done, and none was approved on the founder's behalf.

**Most of the closeout reaches the main branch in one merge.** It was sealed on a separate branch and lands through pull request #2556, on the founder's approval; the public site is published from the main branch. Some November changes reached main earlier: the redesigned website (merged 28 November), the suite-component cap (8 November), the rule that frozen skills are not lowered by the grade cap (3 November), the change to how an author's own demonstrations count (#2473), and the registry work done before main's registry data was last rebuilt on 24 November, including 11 new named skills, 7 new generic skills, all 43 star reductions under the cap and 12 of the 13 moves from 2★ to 4★. The rest arrives with that merge: the Origin rule, the support pieces, the retirement of "Champion", the repository-lineage rule, the live-usage rule for 4★ and above, the renames, the four new freezes, six of the seven removals (the seventh was removed on 6 November and is already off main), the K-Dense recalibration and the Steward continuation.

Terms used throughout:

- A **generic skill** is a capability in the tree, typed **Basic** (no prerequisites) or **Fusion** (built from other skills).
- A **Named Skill** is one contributor's real implementation of a generic skill. Named Skills carry 1★ to 6★. New implementations enter as 1★ **Awakened** intake records and become Named at 2★; 3★ is Evolved; 4★ to 6★ are the higher ranks, with 5★ called Ultimate.
- **Trust Magnitude** (TM) is the evidence total behind a skill. It sets the **Trust Grade**: A from 100, B from 50, C from 20, ungraded below 20. S needs at least 250 and independent corroboration, such as a verified benchmark, so a skill can pass 250 and still be A. The grade caps the stars a skill can show (ungraded 1★, C 2★, B 3★, A 4★). **Stored** stars are what a record holds; **published** stars are what the site shows after the cap.
- **Origin** marks the Named Skill of a generic skill with the highest merit: most published stars first, then highest TM. Since 30 November only a Named Skill published at 2★ or above can hold it. The build computes it; nobody sets it by hand.
- A **suite** is a Named Skill that bundles other skills, its **components**.
- A **frozen** skill is one whose upstream source was retired, or one inside a frozen suite. It keeps its stored stars and its TM and grade as they were when it was frozen, and the grade cap does not lower its stars.
- The **Trust Ledger** is the site's public table of named-skill records stored at 2★ or above, with their TM, grade and stars. Records stored at 1★ have no row; at the closeout that leaves out 72 records with status Named and the 44 Awakened ones.
- The **TM Index** is the public name of the Trust Magnitude scoring method. The **Fusion Score** is a separate score for how much structure a skill composes; it does not affect TM or stars.

Times are UTC. Founder ruling dates are given as the founder recorded them, in US Pacific time.

Counts have three points of comparison. "Start of November" is the October baseline (1 November). "Mid-November" is what the main branch held before this closeout's registry work: its registry data was last rebuilt on 24 November, and it already included the suite-component cap (8 November) and the redesigned website (merged 28 November). "After" is the sealed closeout state.

| Quantity | 1 Nov | Mid-Nov | After |
|---|---|---|---|
| Generic skills | 311 | 318 | 318 |
| Named-skill records | 473 | 483 | 468 |
| Named | 426 | 437 | 424 |
| Awakened | 47 | 46 | 44 |
| All records | 784 | 801 | 786 |
| Support pieces | 0 | 0 | 9 |
| Frozen skills | 23 | 24 | 28 |
| Generic skills with an Origin | 237 | 244 | 195 |
| Origin holders | 295 | 309 | 228 |
| Origin shared by a tie | 28 | 32 | 20 |
| Contributors at 2★ or above | 52 | 53 | 57 |
| Trust Ledger rows | 342 | 353 | 352 |

Notes on the rows: the generic skills were 156 Basic and 155 Fusion at the start of November, and 157 Basic and 161 Fusion from mid-November on. Named-skill records are Named plus Awakened; all records are generic skills plus named-skill records. Support pieces are unranked and not counted in those totals. "Origin shared by a tie" counts generic skills whose Origin is held by more than one skill. "Contributors at 2★ or above" counts contributors with a Named Skill shown at 2★ or above.

The site counts differently from the registry. A preview of the site built from the sealed state shows 424 named skills (records with status Named only) and 57 contributors (only those with a skill shown at 2★ or above). Main's mid-November data gives 437 and 53. The registry holds 468 named-skill records from 75 contributors.

What changed:

- The website was rebuilt, with Yggdrasil as the default view and Arbor, a view of how skills behave in an agent, as the second.
- Every record was read again; 75 stored star values moved since 1 November, 30 up and 45 down.
- Origin now needs a Named Skill published at 2★ or above. 49 generic skills lost their Origin holder.
- Nine helper skills became unranked support pieces attached to the skills they serve.
- "Champion" was retired; each generic skill lists its Origin holder first.
- Two projects were renamed with their history and old ids kept, under a new repository-lineage rule.
- A 4★ or higher rating now requires live-usage evidence from a source outside this project.

## The website was rebuilt

The redesigned site was merged into main on 28 November, ahead of the rest of the closeout, by founder decision. One shell and one set of page templates replace the old pages. Each page is rendered to real HTML when the site is built, so it can be read, linked and indexed without JavaScript; the browser then refreshes it from current data. At the closeout state, 94 pages are built this way, including Home, the Tree Explorer, Skills, Hall of Heroes, the Evidence and Trust Ledger pages, contributor pages, Benchmarks and a new Changelog page.

The site offers two views of the same skills. **Yggdrasil**, the default, shows structure and earned standing: stars, grades and Origin. **Arbor** shows what a skill does to an agent and how skills behave together.

What a visitor sees differently:

- **A skill's page.** Before, choosing a skill opened a pop-up panel over the Skills list. Now it opens a full page for that skill, `/named/report.html?id=<id>`, with its trust assessment, evidence, history ("The journey"), classification and, when they exist, other implementations of the same generic skill. Old `#explorer/<id>` links forward to it.
- **The home page counts.** Main's mid-November data gives the home page 437 named skills and 53 contributors. The preview of the sealed state shows 424 named skills, 57 contributors, 318 capabilities and 3 skills at 5★. The change comes from the registry work below, not from the redesign.

Two parts of the design were paused by the founder until further notice: animation of the site's moving elements, and a 3D world scene for the Yggdrasil view. Until they resume, those places show still images.

## Every record was read again

All 786 records, 468 named-skill records and 318 generic skills, were read against the current rules, with none missing. The reading was a **sweep** over 13 dimensions, each a check of one rule, from whether stars are backed by evidence to whether links are live, attribution is right and a skill installs.

The sweep changes nothing by itself. Its important findings are re-checked by a reader who did not produce them: 110 in November, of which 102 were upheld and 8 refuted. Seven of the refuted ones came from one gap in the sweep: it flagged suites for missing source links, although a suite is exempt when its components each have their own link, as theirs do. The seven cover six suites, one of them checked both before and after its rename. The eighth was a test-account match that appeared only in a skill's prose, not in its history.

The final sweep listed 219 items. Most of them, 180, are skill pages whose body text is still a placeholder, which the November rules treat as cleanup, not a fault in a skill's standing. The rest are 17 dead links (from the 27 November link check; see "How this report was checked"), 10 product-attribution notes, 4 brand-coupling notes, 1 unbacked star (`jpoutrin/create-plugin`), 6 missing-source-link flags on suites at 3★ or above and 1 test-account match. The last seven are not faults: they are the suite and test-account findings that the independent re-checks refuted. Six dimensions found nothing. The ledger then gave every record a disposition: 725 needed no change, and for 61 (51 named-skill records and 10 generic skills) a change was proposed or a founder hold recorded.

### What moved, and why

This compares stored stars at the start of November with the closeout state, following the seven records that were renamed during the month. 75 records moved: 30 up and 45 down.

| Change | Records | Cause |
|---|---|---|
| 3★ to 2★ | 43 | Suite-component cap |
| 2★ to 4★ | 13 | Grade A evidence |
| 1★ to 3★ | 6 | K-Dense recalibration |
| 2★ to 3★ | 5 | Grade B evidence |
| 1★ to 2★ | 4 | K-Dense (2), other (2) |
| 3★ to 4★ | 2 | Steward calibrations |
| 2★ to 1★ | 1 | No evidence for 2★ |
| 4★ to 3★ | 1 | October review debt |

The records behind each row:

- **3★ to 2★ (43).** Suite components under the cap; all now have TM 49.9 and grade C. They are counted by suite below.
- **2★ to 4★ (13).** Calibrated to their grade A evidence: ten `emilkowalski` skills (TM 129.67, A), `anthropics/creating-financial-models`, `cathrynlavery/diagram-design` and `zhaoxuya520/reverse-skill`.
- **1★ to 3★ (6).** The K-Dense recalibration, described below. Example: `k-dense-ai/deepchem` (TM 111.0, A).
- **2★ to 3★ (5).** Calibrated to their grade B evidence: `garrytan/db-repair`, `garrytan/postgres-adopt`, `mattpocock/tdd` (TM 50.0, B), `obra/test-driven-development` (TM 58.9, B) and `theqtcompanyrnd/qt-qml-review`.
- **1★ to 2★ (4).** Two from the K-Dense recalibration, `k-dense-ai/pytorch-lightning` (TM 41.0, C) and `k-dense-ai/qiskit` (48.96, C); two from separate calibrations, `martin-stepanoski/nielsen-heuristics-audit` (31.93, C) and `xquik-dev/hermes-tweet` (42.47, C).
- **3★ to 4★ (2).** Steward calibrations, described below: `panniantong/agent-reach` (TM 260.83, A) and `browser-use/browser-harness` (TM 118.59, A).
- **2★ to 1★ (1).** `cis2042/product-design-harness` (TM 9.76, ungraded) had no evidence to support 2★.
- **4★ to 3★ (1).** `google-deepmind/workflow-skill-creator` (TM 59.65, B); this clears October's open review debt.

**The suite-component cap.** A suite's components inherit part of the suite repository's evidence. On 8 November the founder capped that inherited share at 49.9 TM per component, just below the grade B line of 50. Inherited evidence alone now grades a component C, which shows at most 2★; to reach B and 3★ a component needs evidence of its own. In October the cap was 50, which graded B. The 43 components that moved down belong to eight suites: 15 to `garrytan/gstack`, 10 to `leonxlnx/taste-skill`, 5 to `heygen-com/hyperframes`, 4 to `open-gsd/get-shit-done`, 3 each to `addy-osmani/agent-skills` and `garrytan/gbrain`, 2 to `firecrawl/firecrawl-skills` and 1 to `obra/superpowers`. For example, `garrytan/ship` went from 3★ to 2★ at TM 49.9, grade C. At the closeout 125 named-skill records sit at exactly 49.9, all grade C, which is why grade B shrank and grade C grew:

| Trust Ledger | S | A | B | C | Ungraded | Total |
|---|---|---|---|---|---|---|
| Start of November | 3 | 45 | 177 | 110 | 7 | 342 |
| Mid-November | 3 | 51 | 55 | 237 | 7 | 353 |
| After | 3 | 54 | 57 | 235 | 3 | 352 |

**K-Dense recalibration.** All ten `k-dense-ai` skills stood at 1★ at the start of November, some with grade A evidence. The founder ruled that they be set from current TM: C gives 2★, B gives 3★ with a verified source link, and A gives 4★ only if the live-usage test passes. None passed it, so A-graded skills stopped at 3★: `k-dense-ai/deepchem` went from 1★ to 3★ with TM unchanged at 111.0 (A), as did `k-dense-ai/pymc` at 120.0 (A). `k-dense-ai/scanpy` reached 3★ at 50.0 (B) and `k-dense-ai/qiskit` 2★ at 48.96 (C). `k-dense-ai/rdkit` and `k-dense-ai/scvi-tools` stay at 1★ (TM 5.0, ungraded).

**Evidence refreshes.** `kishorkukreja/inventory-optimization` held 2★ but showed 1★ while ungraded (TM 13.31). Its own-repository star count was refreshed from 24 to 102; it now stands at TM 35.3, grade C, and shows 2★. `yylo-dev/plan-ledger-tasks-yylo` gained outside evidence, from TM 0.0 to 40.45 (C), and also shows 2★. In the other direction, `cis2042/product-design-harness` had nothing to support 2★ and was set to 1★. In October six skills that were not frozen showed fewer stars than they held; now one does, `jpoutrin/create-plugin` (stored 2★, shown 1★, TM 7.14).

Separately, 41 evidence rows, notes and links were corrected, 10 history entries replaced and 3 malformed star-count rows removed, without changing any TM, grade or star value.

## Origin now needs a Named Skill at 2★ or above

In October any named implementation could hold Origin, even at 1★. On 30 November the founder reversed that. Origin now requires a record with status Named, published at 2★ or above; Awakened records and records shown at 1★ are not eligible, including those held to 1★ by their grade. How merit is measured is unchanged: published stars first, then TM. Ties still share Origin. Frozen skills still compete at their stored stars and locked TM, but must meet the same eligibility rule. A generic skill with no eligible implementation has no Origin.

Between mid-November and the closeout, generic skills with an Origin holder fell from 244 to 195. Of the 49 that lost their holder, 48 were held only by 1★ records. The 49th, `framework-upgrade`, was held jointly by two support skills; both became support pieces, which cannot hold Origin, so it now has none. No generic skill gained a holder for the first time. Origin holders fell from 309 to 228, and shared Origins from 32 to 20. Examples:

- `code-explain` and `fine-tune` were held by 1★ records and now have no Origin.
- `cheminformatics-analysis` and `single-cell-omics-modeling` were held by `k-dense-ai/rdkit` and `k-dense-ai/scvi-tools` at 1★; both stay at 1★, so neither generic skill has an Origin now.
- `molecular-machine-learning` was held by `k-dense-ai/deepchem` at 1★. Recalibrated to 3★, it still holds Origin, now under the new rule.

## Support skills became unranked support pieces

Some skills exist only to help another skill work: installers, setup helpers and migration helpers. Until November they carried stars like any Named Skill, and some held Origin. The founder ruled that such a **support skill** is not a Named Skill and is unranked: no stars, TM, grade, Origin, badge or Trust Ledger row. It becomes an unranked **support piece**, pinned to an exact upstream commit with checksums of its skill file and licence. It must name at least one registered skill it supports, and it installs alongside that skill. A support skill with nothing to support is removed. Support pieces are written only through the `gaia dev support` commands.

Nine records became support pieces. Their standing in mid-November:

- `mattpocock/setup-matt-pocock-skills` supports `mattpocock/engineering`. It stood at 3★, TM 56.21, grade B, and held Origin of `agent-environment-setup`.
- `garrytan/gbrain-upgrade` supports `garrytan/gbrain`. It stood at 2★, TM 49.9, grade C, and shared Origin of `framework-upgrade`.
- `heygen-com/remotion-to-hyperframes` supports `heygen-com/hyperframes`. It stood at 2★, TM 49.9, grade C, and shared Origin of `framework-upgrade`.
- `firecrawl/firecrawl-build-onboarding` supports `firecrawl/firecrawl-skills`. It stood at 2★, TM 49.9, grade C, with no Origin.
- `garrytan/setup-deploy` supports `garrytan/land-and-deploy` and `garrytan/gstack`.
- `garrytan/setup-browser-cookies` supports `garrytan/browse` and `garrytan/gstack`.
- `garrytan/setup-gbrain` and `garrytan/sync-gbrain` each support `garrytan/gbrain` and `garrytan/gstack`.
- `garrytan/gstack-upgrade` supports `garrytan/gstack`.

The last five, all from `garrytan`, each stood at 2★, TM 36.0, grade C, with no Origin.

The skills they support keep their standing: `garrytan/gstack` stays at 5★, TM 356.11, grade S. Origin of `agent-environment-setup` passed to `addy-osmani/context-engineering` (2★, TM 49.9), and `framework-upgrade` now has no Origin. Where a support skill was unlocked in a user's skill tree, the migration removed the unlock and logged it in that tree's history. One further support skill, `remotion-dev/remotion-upgrade`, had nothing to support and was removed (see Removals below).

## "Champion" is retired

Until November the rules (META.md section 6.1) featured the implementation of a generic skill with the highest trust as its "Champion". The term was never in the project's vocabulary file, CONTEXT.md. On 1 December the founder retired it. The rule is now **Origin first**: each generic skill lists its Origin holder first and other implementations as variants; tied holders follow by stars, then id; a generic skill with no Origin lists by stars. The Skills page's "By capability" view lists Origin holders first. The word was removed from the rules, the contributor guide, the scripts, a site script and the meta-sweep skill: in mid-November 89 lines in 11 files used it, counting both copies of that skill and a test file since deleted. It survives only as unrelated test values and in dated reports.

## Renames keep their history

The founder ratified one part of an open proposal (RFC #2567) as the **repository-lineage rule**. When a project moves to a new repository and the old one stays publicly reachable as an archive, the two count as one source: star counts from both are counted once, keeping the higher, and the 49.9 suite-component cap applies across both, so a move cannot free extra evidence. The rest of the proposal stays open.

Two renames used it:

- **`gsd-build` to `open-gsd`.** Six records moved: `get-shit-done`, `gsd-discuss-phase`, `gsd-execute-phase`, `gsd-plan-phase`, `gsd-ship` and `gsd-verify-work`. The move itself changed no value. `open-gsd/get-shit-done` is 4★, TM 169.31, grade A, as `gsd-build/get-shit-done` was; `gsd-verify-work` is 3★, TM 52.56, B; the other four are 2★, TM 49.9, C, having dropped from 3★ under the suite-component cap before the move. Each history still begins with its original `gsd-build` entry.
- **`trailhq/graft` to `trailhq/trail-code`.** The record keeps 4★, TM 145.16, grade A, and Origin of `codebase-graph-retrieval`. The new repository has no top-level skill file, so the source link points to the skill file kept there as a test fixture, as the founder chose.

Old ids keep resolving: the published named-skill data now carries an alias table of 69 old ids, 12 from these two renames and the rest from earlier id changes. A proposed rename of `jpoutrin/create-plugin` was withdrawn before it ran.

One dead link was repaired by founder ruling. `huggingface/huggingface-llm-trainer` pointed at a skill file that returned "not found"; it now links to a pinned copy in the Hugging Face Space where the skill lives and is marked not installable. Its standing did not change: 1★, TM 0.0, ungraded.

## Removals and freezes

Seven named-skill records were removed:

- `majiayu000/edge-model-compression`, on the founder's instruction (stored 2★, shown 1★, TM 0.0).
- `laravel/upgrade-laravel-v13`: upstream ships it only as an MCP prompt, not a skill file, so the founder ruled it is not a skill. It was 1★ at TM 159.24 (A) and not installable.
- `remotion-dev/remotion-upgrade`: a support skill with nothing registered to support (1★, TM 0.0).
- Four 1★ records for this project's own maintenance tooling: `gaiabot/gaia-triage`, `mbtiongson1/gaia-wiki-sync` and `mbtiongson1/gaia-integrity` by founder decision, and `gaiabot/repo-docs-before-pr` on 6 November as not a skill.

Four skills whose source files were removed upstream were frozen, taking the count from 24 to 28: `garrytan/cso` and `mattpocock/resolving-merge-conflicts` at 2★, `gooseworks/browser-automation-notte` and `langgenius/frontend-code-review` at 1★. The first two link to a pinned copy of the last verified upstream file. The other two keep their earlier link as a historical record; the file is no longer at that address. None of the 24 skills already frozen was edited.

Since 1 November, 18 named-skill ids were added (11 new skills, such as `leonxlnx/cook` and ten `t3dotgg` skills, plus 7 new ids for renamed records) and 23 left the named-skill records: the 7 old ids of renamed records, the 9 that became support pieces and the 7 removals. Seven generic skills were added, six of them about pull-request work, such as `pr-lifecycle-orchestration`.

## The Steward continuation

Gaia Steward is the registry's rule-bound maintenance process: it observes the tree and makes only the repairs its written authority allows. Four batches of its work, carried over from an earlier round of Steward work, were finished and merged into the closeout on 27 November:

- **Workflow time limits.** Three automation workflows (release, package publishing and pull-request identity checks) received verified time limits. Two further workflow changes are held for the founder.
- **Trust Magnitude.** Eight out-of-date stored TM values were refreshed and five governed calibrations made, among them `panniantong/agent-reach` and `browser-use/browser-harness` from 3★ to 4★ and `zhaoxuya520/reverse-skill` from 2★ to 4★. `browser-use/browser-harness` kept TM 118.59 (A); its history records the move on 24 November.
- **Safer report pages.** The tool that renders these reports now escapes any raw HTML in its Markdown source, and a check enforces it.
- **History repairs.** Placeholder entries in skill histories are replaced only when a skill opts in.

## The rulings behind these changes

- **Origin needs a Named Skill at 2★ or above (30 November).** Replaces the October rule that a 1★ skill could hold Origin. Effect: generic skills with an Origin holder went from 244 to 195.
- **Support skills are unranked (30 November, detailed 1 and 2 December).** A support skill must support a registered skill, or it is removed. Effect: 9 support pieces and 1 removal.
- **Retire "Champion" (1 December).** Origin comes first in every listing. Effect: the term was removed from the rules and the code.
- **Repository lineage (1 December).** A rename with a reachable archive counts as one source, and the cap applies across both. Effect: the `open-gsd` and `trail-code` renames.
- **Live usage for 4★ and above (1 December).** A 4★ or higher rating needs at least one of the skill's own evidence rows of a usage type (such as repository stars, downloads, public demonstrations or benchmarks) from a source outside this project. Lowering is never blocked, and frozen skills are exempt. Effect: the rating tool refuses a raise that fails the test; all 52 records stored at 4★ or above pass.
- **Suite-component cap at 49.9 (8 November).** Inherited suite evidence alone cannot reach grade B. Effect: 43 components moved from 3★ to 2★ since 1 November.
- **K-Dense recalibration (1 December).** Stars are set from current TM, with the 4★ live-usage test. Effect: 8 of 10 moved up.

## Held for the founder

Twenty items are held. Each waits on a decision or a step that only the founder can take, and none was acted on.

- **Proposed new generic skills (12 items).** Research notes are written; each needs the founder's structural review before any skill is created or moved (names below).
- **Awakened intake from verified contributors (1 item).** The 44 Awakened records go to the founder's next review round (46 when the founder's decision note was written on 30 November; two have since left Awakened).
- **Breadth of the `garrytan` suites (1 item).** A separate founder document on pruning.
- **Steward and repository security (3 items).** Two workflow changes, and one security review kept in the founder's custody.
- **Closing issue #1996 (1 item).** `heygen-com/hyperframes-studio` has no separate skill file upstream; closing needs a founder ruling.
- **History of `ruvnet/dual-mode` (1 item).** Three placeholder history entries need a reviewed proposal.
- **Optional advisory check in curation (1 item).** The founder chose on 1 December to turn it on; the founder sets the switch once pull request #2556 and a separate pull request, #2587, are merged.

The twelve proposed generic skills are `postgres-best-practices`, `google-workspace-automation`, `x-twitter-automation`, `visual-design-quality-loop`, `multi-platform-agent-research`, `automated-pr-quality-gate`, `scientific-target-discovery`, `agentic-web-extraction`, `relational-database-optimization`, `managed-baas-platform`, `component-ui-performance` and `developer-workflow-utilities`.

## What October left open

The October report deferred four items to November:

- **Intake for verified upstream contributors** (#2261): held; the 44 Awakened records go to the next founder review.
- **Three evidence corrections** (#2262): done, through the evidence fixes described above.
- **An audit of the suite cap** (#2263): the founder kept the 49.9 cap unchanged.
- **One link under watch** for `mattpocock/skills`, a supporting page cited as evidence: not re-checked in November. The 27 November link check covered skills' own source links, not pages cited as evidence. It stays on record as review debt, as October left it.

## What changed in scoring, and what did not

No grade boundary, per-type evidence weight or Fusion Score rule changed, and no new version of the TM Index was issued; the latest remains TM Index (2026 Q3). Two parameters inside it changed:

- **The suite-component cap** moved from 50 to 49.9 (8 November), as described above.
- **An author's own demonstrations.** Public demonstrations of a skill, such as videos (social-signal evidence), used to score zero when made by the skill's own author. Since #2473 they count at a multiplier of 1.0, the same as a creator with topical authority, under the same 1,000-view floor and 80-point cap, and the 30-day wait before such evidence could count was removed.

Two rules also changed how existing evidence is counted: frozen skills are no longer lowered by the grade cap (founder ruling of 3 November), and the repository-lineage rule counts a renamed repository and its archive as one source (1 December). #2473 also narrowed one evidence type. Proxy-containment evidence, which credits a skill bundled inside a separate, widely starred project, now counts only when that project is external and not the author's own, at or above the existing floor of 10,000 stars; the skill's own repository, an official demo, a citation or a video does not qualify. Before writing, the evidence command rejects a source that belongs to the skill's author, its own repository or its suite's repository, and a star count below 10,000. Its weight and cap did not change. Everything else is about eligibility and structure: who can hold Origin, which skills carry stars, and what a 4★ or higher rating must show.

No challenge penalised any skill. Two upstream changes, to the `gbrain` and `addy-osmani` repositories, were logged as possible challenges; neither was verified or admitted as a Trust Challenge, and neither moved any standing. The three 5★ skills are unchanged: `garrytan/gstack` (TM 356.11), `safishamsi/graphify` (318.14) and `mattpocock/skills` (280.39), all grade S.

## How this report was checked

Every figure was recomputed from the registry files at the three points of comparison and from the sealed ledger.

- **786 of 786 records reviewed.** The ledger's coverage list was compared with the registry files: 468 named-skill records and 318 generic skills, none missing.
- **Generated pages match the registry.** The site's published data was recomputed from the sealed registry and compared entry by entry: 0 mismatches over 352 Trust Ledger rows, 352 rows in `leaderboard.json` and 228 Origin entries.
- **110 independent re-checks.** The ledger records each re-check and its result: 102 upheld, 8 refuted.
- **Origin counts.** Origin holders in the published data, before and after: 244 to 195 generic skills; 49 lost Origin, 0 gained it.
- **Frozen skills.** The frozen rule was applied to every record: 24 to 28, and the 24 earlier records are byte-identical.
- **4★ live-usage test.** The test was applied to every record stored at 4★ or above: 52 of 52 pass.
- **Site counts.** A browser capture of a preview built from the sealed state shows 424 named skills, 57 contributors and 318 capabilities.

Limits, stated plainly:

- **Link liveness is from 27 November.** The final sweep did not probe links again; its 17 dead links are carried from the run of 27 November, five days before the seal, and four of those records have since been removed or renamed. Nothing here is a new claim about whether a given link works today.
- **Pull-request and issue activity** comes from two list requests of 200 items each, taken at 09:27 on 2 December. Anything opened or closed later is not in the record.
- **The site check is a sample**: eight pages captured at desktop and mobile widths, and 14 published files compared byte for byte with the sealed state. It is not a crawl of every page.
- **Two merges arrived after the seal.** One (#2637) brought in work already on the main branch: a new Arbor link between `t3dotgg/sol-loop` and `hikari9/auto-office`, in 19 changed files that include four site scripts and the Benchmarks page. The other (#2638) removed one entry from a lint baseline. Neither changes a record, count or figure in this report.

## References

References [3], [4] and [8] point to the main branch; the content cited there arrives with the merge of pull request #2556.

[1] Gaia Skill Tree. [Yggdrasil IV founder ratification](https://github.com/gaia-research/gaia-skill-tree/blob/main/founder/YGGDRASIL%5FIV%5FRATIFICATION%5F2026-10-25.md). 2026-10-25.

[2] Gaia Research. [Yggdrasil IV: A Challenge Must Be Earned, and Standing Can Recover](2026-10-31-yggdrasil-iv-a-challenge-must-be-earned-and-standing-can-recover.html). 2026-10-31.

[3] Gaia Skill Tree. [META.md: suite-component cap (2.1a), repository lineage and social-signal evidence (2.1c), live usage (2.4), Origin (4.1), Origin first (6.1)](https://github.com/gaia-research/gaia-skill-tree/blob/main/META.md).

[4] Gaia Skill Tree. [CONTEXT.md: vocabulary, including Support Skill and Origin Contributor](https://github.com/gaia-research/gaia-skill-tree/blob/main/CONTEXT.md).

[5] Gaia Skill Tree. [EPIC #2527: November 2026 closeout](https://github.com/gaia-research/gaia-skill-tree/issues/2527).

[6] Gaia Skill Tree. [RFC #2148, cited by META.md 2.1a for the 8 November suite-component cap ruling](https://github.com/gaia-research/gaia-skill-tree/issues/2148).

[7] Gaia Skill Tree. [RFC #2567: multi-repository evidence; lineage rule ratified](https://github.com/gaia-research/gaia-skill-tree/issues/2567).

[8] Gaia Skill Tree. [November 2026 closeout record and sealed ledger](https://github.com/gaia-research/gaia-skill-tree/tree/main/founder/reports/november-closeout-2026-11).

[9] Gaia Skill Tree. [Trust Ledger](../../trust/ledger/).
