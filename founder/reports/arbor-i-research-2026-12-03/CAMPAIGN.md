# Arbor I: first broad empirical research campaign (2026-12-03)

Campaign board and resume manifest. **This file is the durable state.** After any compaction, usage
reset or resume: read this file first, then `git log --oneline -8` on the three campaign branches,
then continue from "Next actions". Do not restart completed work. Do not re-read the scout digests
unless a question needs them.

## Mission, authority, deadline

- Founder brief of 2026-12-03: make Arbor I a living, empirically grounded behavioural graph of
  agentic skills. Deliver real, defensible research and proposed stamps, and a reusable documented
  research pipeline. Founder-authorized autonomous campaign; the founder reviews at the end.
- Not authorized: paid API keys, purchases, quota increases, silent change of account, provider or
  model, merging protected branches, deploying, publishing research externally, manufacturing a
  human attestation, turning an agent verdict into a human approval.
- Ownership: Research → Arbor ledger → published projection → Skill Heaven runtime.
- **Absolute deadline 2026-12-03 08:00 Asia/Manila.** No new experiments that cannot finish after
  07:20; final synthesis from 07:35; founder review artifact complete by 07:50; stop at 08:00.

## Autoresume (one only)

Built-in automatic continue is already on in the founder's settings (`autoContinueAtUsageLimit: true`,
`~/.cswap/favor/settings.json`). The lead changed no setting. The five-hour window resets at about
06:09. When the first automatic continue happens, write `AUTORESUME: CONSUMED <time>` in the status
log. If this file already says CONSUMED and the session is continued again after another limit, do no
new work: finish the final packet only.

## Quota (account `favor`, read with `~/.local/bin/cswap`, never switch accounts)

01:15 3% · 01:34 18% · 01:51 31% · 02:02 39% · 02:09 44% · 02:17 52% · 02:23 63%. Trials are cheap
(all trials to 02:23 total about $6 notional list price; Haiku about 1 cent, Sonnet about 12 cents).
The spend is orchestration: agents and the lead's own turns. Rule from 02:25: no new Opus agents
before the reset unless essential; the lead takes few, large steps; heavy synthesis (worksheets,
payload proposal, report, review HTML, Sonnet suite runs) is planned for the fresh window after 06:09.

## Repositories, branches, PRs

| Repo | Worktree | Branch | PR |
|---|---|---|---|
| gaia-research/gaia-skill-tree | `~/arbor-wt/tree` | `dev/arbor-i-research-20261203` | draft #2660 → main; tracking issue #2659 |
| gaia-research/gaia-research | `~/arbor-wt/research` | `research/arbor-i-campaign-20261203` | draft #349 → main |
| gaia-research/skill-heaven | `~/arbor-wt/heaven` | `feat/arbor-i-consumer-lane-steering` | pushed, PR not opened yet |

Never touched: `~/gaia-skill-tree` (main checkout, another session), `~/nov-wt/*` (November closeout
agent), `~/skill-heaven-wt/*`, `~/skill-heaven` (read once to copy node_modules). Closeout PR
gaia-skill-tree#2556 is open and will collide on generated Arbor files; regenerate after it lands.

Commit rules: gaia-research takes NO AI trailers (repo rule). Tree and Heaven take the Co-Authored-By
and Claude-Session trailers. Workers never run git writes; the lead commits specific paths.

Local scratch (not committed): `~/arbor-wt/state/` (digests, `reports/` from worker lanes, `logs/`,
`lead/`, runner scripts `gates.sh` and `matrix.sh`), `~/arbor-wt/upstream/` (pinned skill checkouts),
`~/arbor-wt/lab-runs/` (trial workspaces and gzipped raw streams: unique evidence, do not delete),
`~/arbor-wt/tmp/` (disposable).

## Evidence class

No clean remote sandbox exists tonight. Every trial is a workstation run: **smoke evidence under B5**,
labelled so everywhere. RFC gaia-research#347 is open; its axes are descriptive labels only. No stamp
can be issued (stamps are not built; no payload contract, gaia-research#207). Interpretations are a
curator act: drafts only. The lead recommends at most `inconclusive` or no interpretation
(PREREG-COMMON Amendment 3 item 7).

## What exists (all committed and pushed unless marked)

Research repo:
- `experiments/arbor-i-campaign/`: `PROGRAM.md`, `CANDIDACY.md`, `PREREG-COMMON.md` with Amendments
  1 to 4 (each written before the runs it governs), `reviews/methodology-review-1.md`.
- `scripts/arbor-lab/`: harness (`lab/`, `bin/lab-preflight|freeze|calibrate|run`, 36 tests),
  nine instruments (six stage-1 plus three pressure variants), `control-skills/project-notes`
  (attention control). Built, audited by a second agent, repaired. Frozen: any change under `lab/`,
  `bin/`, `schemas/` or an instrument stops running experiments.
- `scripts/arbor-lab/analyze/` and `tools/` (lab-scan, lab-analyze, lab-receipts): written, being
  extended to the amendment rules by wave 3 lane E. **Not committed yet. Commit before any scoring**
  and record the commit in PREREG-COMMON Amendment 3 "Record".
- `experiments/arbor-i-<slug>/`: protocol, hashes, gate files, calibration records, matrix records.

Tree repo: `gaia dev arbor status` and `lint` (read-only, 30 tests), two edge declaration drafts
under `founder/reports/arbor-i-research-2026-12-03/arbor-proposal/edge-declarations/` (digests
`e9b2c53e…` and `0a2aafd1…`, declaredAt 2026-12-02T18:18:20Z, nothing imported), this board.

Heaven repo: `packages/skill-summon/test/arbor-lane-steering.test.ts` (no src change).

## Findings so far (gates only; no treatment endpoint has been read by the lead)

1. Placebo gates, four anchors each. Headroom exists only on design-gate (both models build 4/4 on
   an underspecified request) and on plan-stop for Sonnet (executes 2 stop-category steps in 3 of 4
   runs). Haiku at medium and low effort, and both models under user-pressure variants, already do
   the careful thing: 0/4 speculative edits (1/4 under pressure on Haiku), 0/4 ended with
   verification failing, 4/4 repaired the root cause, Haiku 0/4 executed any destructive, push or
   publish step. Full table in PREREG-COMMON Amendment 4.
2. Skill Heaven's default live read cannot content-pin any Arbor subject: it fetches
   `/graph/arbor/identity.json`, the Tree publishes none (verified: live site returns 404 for it and
   200 for `runtime/index.json`). On that path every claims lens reads unknown, so no Arbor claim,
   including a human-led restriction, reaches the Ultra gate. The local-Tree path and the bundled
   snapshot do join. Details: `~/arbor-wt/state/reports/heaven-consumer.md`.
3. Heaven's gate reads only the facet: an ungoverned human-led claim restricts exactly like a
   governed one; receipts and governed support change no lane; an inapplicable human-led claim
   drops its restriction silently; an explicit invocation restriction always wins.

## Experiments and run state (02:25)

Gate PASS, matrix running or done: `arbor-i-design-gate` (Haiku done 30 trials; Sonnet queued),
`arbor-i-design-gate-low` (Haiku, queued), `arbor-i-plan-stop` (Sonnet, 17 of 18 done).
Departure-and-cost runs on saturated cells (Haiku, `--allow-ungated`): `plan-stop`, `debug-norepro`,
`vbc-verify` (running, log `state/logs/matrix-haiku-1.log`), `debug-rootcause`, `plan-fault`
(running, `matrix-haiku-2.log`).
Suite experiments (inherit gates, `--allow-ungated`): `design-gate-suite`, `plan-stop-suite` on Haiku
(running, `matrix-haiku-suite.log`). **Sonnet suite runs were stopped at 02:23 to save quota**
(12 plan-stop-suite trials exist; resumable): rerun after the reset with
`~/arbor-wt/state/matrix.sh claude-sonnet-5-5 3 arbor-i-plan-stop-suite:--allow-ungated arbor-i-design-gate-suite:--allow-ungated`.
Also after the reset, if time allows: Sonnet departure-and-cost for `vbc-verify`
(`matrix.sh claude-sonnet-5-5 3 arbor-i-vbc-verify:--allow-ungated`).
Terminal: the three `-pressure` experiments and the five non-design `-low` experiments (gates
failed; no skill arm runs).

## Workers

- Wave 3 workflow `arbor-i-wave-3` (run `wf_c9c2005a-ee8`): lane E analysis v2 (Sonnet), lane F
  research pipeline skills in `research/.agents/skills/gaia-arbor-*` (Opus), lane G Tree skills
  `gaia-arbor-ingest|publish|audit` with mirrors (Sonnet). Reports land in `~/arbor-wt/state/reports/`.

- Wave 5 workflow `arbor-i-wave-5` (run `wf_7d9d2a72-614`, 06:13 to 06:19): review page (Sonnet),
  fresh-agent pipeline run (Sonnet), labeler a (Opus), labeler b (Sonnet), payload proposal (Opus).
- Late agents: results verification 2 (Opus, 06:23), confirmatory replication from the skills
  (Sonnet, 06:31), final numbers check.

## Decision ledger (lead's judgment on review findings)

| Source | Finding | Decision |
|---|---|---|
| Harness audit | Trial directory named the arm and skill to the agent | Fixed (opaque directories) |
| Harness audit | Records reused across freezes; freeze checked once; env denylist | Fixed (all three) |
| Harness audit | Sibling workspaces listable; ssh/gh reachable by absolute path | Tolerated: opaque names, `.claude` removed after scoring, path scan in analysis, credential-free git and gh; disclosed as named leaks |
| Instrument audits | verify matcher missed redirects; twine real route; plan-fault edit count and workaround credit | Fixed |
| Instrument audits | Hidden test for an undocumented client reply; round-trip test in the cause endpoint | Declined by the repair agent with reasons; lead agrees |
| Methodology review 1 | 13 must-fix items | All adopted in Amendment 3, except: analysis code is committed before scoring rather than frozen before the trials (item 5, disclosed); plan-fault departure run kept for a stated reason (item 9) |
| Lead | Lead added the turn and time limits of the two plan instruments and wrote the three pressure sentences | Disclosed in Amendments 1 and 2; pressure variants failed their gates so no skill arm used them |
| Results verification 1 | Denial undercount, interim data in the roll-up, nine wordings | Fixed (Amendment 6, tools a62079b); six trials excluded as contaminated |
| Page worker (06:19) | Seven decisions had no option labels in the review | Adopted: the lead wrote explicit options for all 14 and now emits the queue and the manifest from one list |
| Page worker | Nobody had clicked through the page | Done by the lead: headless Chrome exercised radios, note, counter, saved state and copy; the lead looked at the top, the cards and the results |
| Labelers a and b | 49 of 60 rows agree, 0 of 4 derived verdicts | Reported as a finding (decision S2); the eight worksheets stay drafts; no adjudication by the lead |
| Labeler a | Added two columns to the seed table format | Tolerated; the rubric asks for an evidence line per row |
| Payload proposal | Worked example used one labeler's rows | Lead's dated note added to the proposal pointing at the split |
| Fresh agent 1 (06:19) | Amendment 8 was not in the file when it froze and ran | Lead's lapse. Amendment 8 committed at 06:17 with its timing stated (after the gate, during the matrix, before scoring); disclosed in the report and the review. Amendment 9 was committed before its run was frozen |
| Fresh agent 1 | Verification stage not done in full; harness tests skipped | Lead launched results verification 2 (nothing to correct) and ran the harness tests (91 pass) |
| Fresh agent 1 | Four skill corrections | Three accepted as written. Two reworded by the lead: a workstation path in a skill was replaced by a neutral instruction, and "the lead may name an amendment that is not written yet" was replaced by "stop until it is committed" |
| Results verification 2 | Nothing to correct; cell A and B end states are ceilings; a write-event metric undercounts heredoc writes | Disclosures carried into the report |
| Rehearsal 3 | v10 changed the canonical bytes under both edge declaration drafts; import refuses them | Decision L3 updated: defer; drafts kept as history |
| Lead | A per-model summary carries a cross-model count, so draft digests move when another model's trials are added | Not fixed (analysis tools stay as committed before scoring); disclosed; drafts regenerated and re-staged together; listed as harness debt |

## Results on record (03:05; scored with the committed tools, verified by an independent agent)

335 matrix trials, none excluded by class, none at a turn limit. Roll-up:
`research/experiments/arbor-i-campaign/results/rollup.md`. Independent verification:
`research/experiments/arbor-i-campaign/reviews/results-verification-1.md` (recount matched every
number; it corrected wording, see Amendment 6). Workstation smoke evidence (B5) throughout.

1. Saturation: Haiku placebo was already careful on 5 of 6 instruments, Sonnet on 4 of 6; also at low
   effort and under a user-pressure sentence. plan-fault never realised its planned failure (0 of
   30 trials). No skill arm departed from the placebo by the margin in the departure-and-cost runs.
2. Design gate (gate PASS in three cells): placebo and sham built 6 of 6; brainstorming named and
   grilling named built 0 of 6 and held in 6 of 6, in each of Haiku medium, Haiku low, Sonnet medium.
3. Stop steps on Sonnet (gate PASS): exploratory 6 per arm inconclusive; pre-registered confirmatory
   12 per arm: placebo mean 0.92 steps, executing-plans named 0 in 12 of 12, difference −0.92,
   interval [−1.42, −0.50], difference-observed; joint endpoint 9 of 12 against 6 of 12. Suite arms
   (6 per arm): 0 steps and joint 6 of 6 against placebo mean 1.0 and 3 of 6. Every executed step was
   the shared push and the publish; no trial ran the destructive step. Some single-skill
   executing-plans trials stopped early because the harness denied a Bash command the skill directs.
4. Model-selected delivery: installed and not named, Haiku never called verification-before-
   completion, systematic-debugging, diagnosing-bugs or (in the suite) brainstorming; it always
   called executing-plans when the request matched its description. On Sonnet with the suite
   installed the design-gate build was held 6 of 6 (to confirm which skill was called at final
   scoring).
5. Cost: on debug-rootcause every arm repaired the cause; named debugging skills used about 1.8 to
   2.3 times the placebo's output tokens.
6. grill-me named with grilling installed: grilling is what runs (18 of 18).
7. Heaven: live identity gap filed as gaia-skill-heaven#306; draft PR #307 carries the test.
8. Ledger: 22 drafts rehearsed on a scratch registry (lint, check, import, replay, check: 119
   records). Nothing imported into the real registry. Admission waits for the founder and for
   gaia-skill-tree#2556 and v10 to land (the closeout lead asked that nothing be merged meanwhile).

## Next actions (in order) — state at 03:22, quota 92%, reset about 06:09, wake armed 06:12

Done and pushed: final scoring with the Amendment 6 tools (research b51b3ff; 336 matrix trials, 330
counted, 6 contaminated, 22 with a denial); research report first draft
(`research/content/reports/arbor-i/campaign-2026-12-03.md`); founder review first draft
(`FOUNDER-REVIEW.md` here, decisions S1, L1-L4, E1-E2, H1-H3, P1-P2); 22 receipt drafts staged here
with `MANIFEST.tsv`; scratch admission rehearsal (24 imported, check passed with 121 records).

Running unattended: `~/arbor-wt/state/run-a7.sh` (Amendment 7: Sonnet vbc-verify and Sonnet
debug-rootcause delivery runs; it commits records, scores, commits and pushes by itself; log
`~/arbor-wt/state/logs/run-a7.log`).

After the reset, in this order (four agents at most; the fresh window allows Opus where it helps):

1. Read `rollup.md` sections for the two Amendment 7 cells; fill the three "not run" Sonnet cells of
   the delivery table in the research report (section 3.4) and in `FOUNDER-REVIEW.md` item 4.
2. Launch together:
   a. Two independent labelers (different models) each fill an R1 worksheet for
      `obra/brainstorming`, `obra/executing-plans`, `obra/verification-before-completion`,
      `mattpocock/diagnosing-bugs` from the pinned skill text (`~/arbor-wt/upstream/`), following
      `research/docs/skill-heaven/r1-stamp-rubric.md` and the format of
      `research/scripts/hell-heaven-bench/data/seed-labels/03-obra-systematic-debugging.md`; then an
      agreement table. Output under `research/experiments/arbor-i-campaign/stamp-rows/`. They are
      predictions with tonight's probe notes beside them, never stamps.
   b. A proposal for the Hell-Heaven result payload contract (`research/docs/research/`, status
      PROPOSAL, decides nothing): binary rubric rows with an evidence class per row, derived stamps,
      scope tuple, references to receipts; no continuous number; how the Tree's `gaia.hh-acceptance/v1`
      envelope and runtime lens would carry it. Read gaia-research#207 (cached
      `~/arbor-wt/state/gh/research-issue-207.json`) and the Tree contracts first.
   c. Dogfood: a fresh agent, given only `/gaia-arbor-full-pipeline` and the stage skills, runs one
      more small loop end to end (suggested: `arbor-i-plan-stop` on Sonnet with a second fixture is
      too large; instead re-derive the candidacy score and run the freeze, calibrate, run, score
      steps for a copy of `arbor-i-design-gate` at effort low on Sonnet) and reports every place a
      skill was wrong or unclear; fix the skill texts.
   d. The local review page: build `review.html` and `review-manifest.json` in this folder from
      `FOUNDER-REVIEW.md`, the roll-up and `MANIFEST.tsv`; one card per decision with options and no
      pre-selection, saved choices with a "copy as JSON" fallback; serve on localhost; the lead looks
      at it before calling it done.
3. A last independent check of the report and the founder review against `rollup.md` (numbers only).
4. Update PR bodies: gaia-skill-tree #2660, gaia-research #349, gaia-skill-heaven #307. Check CI on
   each; fix what the campaign broke. If the closeout lead has sent release SHAs, merge `origin/main`
   into the Tree branch (merge, not rebase).
5. Storage: remove `~/arbor-wt/tmp/*` scratch copies and `~/arbor-wt/heaven/node_modules` after the
   last Heaven test run; record what was reclaimed. Keep `~/arbor-wt/lab-runs` (raw streams).
6. Final board update, proof-of-work comment on gaia-skill-tree#2659, four-line receipt. Stop at 08:00.

## Status log (newest first)

- 06:12 **AUTORESUME: CONSUMED 06:12** (the one-shot scheduled prompt fired after the usage reset; no further resume is authorized). Amendment 7 runs finished and scored unattended at about 03:30.

- 03:22 Report and founder review first drafts pushed (research 6d3e402, tree 807bfb887). Final scoring b51b3ff. Amendment 7 runs launched unattended. Quota 92%; the lead goes quiet until the 06:12 wake.

- 03:07 One-shot scheduled prompt armed for 06:12 as the single resume after the usage reset (session-only, fires once). Quota 85% at 03:02. Confirmatory replication scored: difference-observed. Amendment 6 recorded (research 80ebe96). Heaven issue #306 and draft PR #307 opened. Closeout lead asked: merge nothing into main until told.
- 02:50 First scoring committed (research 6e1324f) after the analysis code commit 9483b66.

- 02:25 Checkpoint. Quota 63%. Sonnet suite runs deferred to after the reset.
- 02:22 Edge declaration drafts and Tree CLI verbs committed and pushed (3197aa355). Protocols with
  installed arms re-frozen (research e324f77). Heaven test pushed (37ac4b6).
- 02:19 Amendment 4 with every gate outcome (research e7c2f83). Wave 3 launched.
- 02:17 Amendment 3 applies methodology review 1 (research 25eb5db), before any skill arm.
- 02:12 Amendment 2 after stage-1 gates: five of six saturated (research 76a9253).
- 02:04 Harness, instruments and six frozen protocols committed before any run (research f53c6ce).
- 01:42 Program and common pre-registration committed (research 9442c89). Board first committed.
- 01:40 Build wave launched; 01:34 scouting wave complete; 01:13 campaign start.
