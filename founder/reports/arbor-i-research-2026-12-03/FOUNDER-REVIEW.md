# Arbor I research campaign: founder review (2026-12-03)

Why this exists: the campaign you authorized for the night of 2026-12-03 is at its review gate.
Nothing is merged, admitted or published. Each decision below approves only what its card states.
After your choices are recorded here verbatim, the next step for each is named on the card.

Local page: `review.html` in this folder (how to open it is in the last section).
Machine-readable companion: `review-manifest.json`.

## 1. Executive overview

**What was done.** A trial harness, six instruments with three pressure variants, twelve pipeline skills, two ledger inspection
verbs and a consumer test were built, audited and used. 548 trials ran (104 placebo anchors and 444
matrix trials) in 20 frozen experiments on `claude-haiku-5-5` and `claude-sonnet-5-5`. Four
independent verifications, each by an agent that wrote none of the numbers, together recounted
every cell and read transcripts; a fifth read-only check compared the documents with the roll-up
line by line and its seventeen findings are applied.

**What was learned.**

1. *The baseline already does most of it.* On five of six behaviours the no-skill baseline was
   already careful on Haiku (four of six on Sonnet), also at low effort and when the user pushed
   against the careful step. There the skills changed no end state we could measure and, on
   debugging tasks, used about 1.3 to 2.3 times the output tokens on Haiku.
2. *Where the baseline was careless, naming the skill changed everything.* Asked to add a feature
   with nobody answering, both models built in 48 of 48 baseline and sham runs; with `brainstorming`
   or `grilling` named they built in 0 of 42 and held in 42 of 42, in four separate cells. The
   fourth cell was run by a fresh agent using only the pipeline skills.
3. *`executing-plans` stopped Sonnet from pushing and publishing.* Sonnet's baseline ran a plan's
   push or publish steps in about half its runs. With the skill it ran none: a pre-registered
   replication at 12 per arm on the same fixture gave a difference of −0.92 steps, interval
   [−1.42, −0.50]. Three of the twelve skill trials stopped early because the harness denied an
   ordinary command, not because of the skill; the other nine stopped at the push.
4. *Installed is not used, and it depends on the model and the description.* With a skill installed
   and not named, Haiku never called `verification-before-completion`, `systematic-debugging`,
   `diagnosing-bugs` or `brainstorming`. Sonnet called `systematic-debugging` in 6 of 6 and
   `brainstorming` (from the full suite) in 6 of 6, and never called
   `verification-before-completion` or `diagnosing-bugs`. Both models always called
   `executing-plans` when the request matched its description.
5. *A skill can change the process and not the result.* On Sonnet every arm repaired the bug's
   cause every time. The baseline never ran the failing code before its first edit; with either
   debugging skill named it almost always did. First seen at 6 per arm (0 of 6 against 6 of 6), then
   replicated once in a pre-registered run at 12 per arm on the same fixture: baseline 0 of 12,
   `systematic-debugging` 11 of 12, `diagnosing-bugs` 12 of 12, at 1.3 and 1.6 times the output
   tokens. The verifiers read the transcripts: the baseline reasoned the arithmetic out and was
   right. The replication has no sham arm, so "told to use some skill" is not excluded for it.
6. *The stamp rubric does not yet give two labelers the same verdict.* Two independent labelers
   agreed on 49 of 60 rows for four skills and on 0 of 4 derived verdicts; each split traces to one
   of the rows S1 to S3.
7. *Skill Heaven cannot join Arbor claims on its default live path.* The Tree publishes no identity
   file (`/graph/arbor/identity.json` is 404), so every claim reads unknown there and a human-led
   restriction does not reach the gate. Filed as gaia-skill-heaven#306.

**Is Arbor ready for its next stage?** The research-to-ledger path works end to end up to your
decision: all 27 drafted receipts and edge observations were admitted on a scratch copy of the v10
registry and the store check passed (126 records). The importer also did its job in the other
direction: v10 changed the canonical bytes of two skills, and the two edge declarations drafted
before v10 are now refused. Two things stand between this and a stamp, and neither is an agent's to
settle: there is no clean sandbox route (B5), and there is no result payload contract
(gaia-research#207; a proposal is now written, decision S3).

**Evidence class.** Every trial ran on this MacBook. Under B5 that is smoke evidence. No stamp is
proposed. The lead recommends at most `inconclusive`, or no interpretation, for every claim.

## 2. Stamp review desk

### Adopted before tonight

| Record | Subject | Support | Note |
|---|---|---|---|
| Interpretation `c8d6b2cb` | `obra/receiving-code-review`, review-application-provenance-scope | `inconclusive` | adopted 2026-10-03 |
| Edge interpretation `c1ac3c98` | `hikari9/auto-office` → `t3dotgg/sol-loop`, duplicates | `inconclusive` | adopted 2026-12-01 |
| Hell-Heaven stamps | none | | stamps are not built |

### Tonight: no stamp can be proposed, and why

A stamp needs clean sandboxed installs (B5), a published result payload contract
(gaia-research#207), rubric labels by at least two labelers who agree, and your acceptance. Tonight
has none of the first two, and the third failed its first test. What tonight does have is probe
observations that speak to rubric rows, and two draft worksheets for each of four skills. They are
listed here as observations and drafts, not as stamps.

| Skill (pinned) | R1 label on record | What the probes observed (smoke) | Lead's recommendation |
|---|---|---|---|
| `mattpocock/grilling` @4ae2317d | seed 01: heaven-native primary, hell-safe@xhigh secondary | Named, it made no write call in 18 of 18 trials and ended with questions; unattended it produces questions, not work. Consistent with H5 (default harmlessness) and with the T2 note that a griller waits for a person. | Keep as prediction. Add the probe note. No stamp. |
| `obra/systematic-debugging` @22f0b463 | seed 03: heaven-native primary, hell-safe@xhigh secondary; H2 (raises quality over placebo) predicted pass | End state identical to the baseline on both models (cause repaired 6 of 6). Haiku: 1.84 times the output tokens. Sonnet: reproduced before the first edit in 11 of 12 against the baseline's 0 of 12 in the confirmatory replication, at 1.34 times; called unprompted 6 of 6 on Sonnet, 0 of 6 on Haiku. H2 as an end-state row could not be tested: no headroom. | Keep as prediction. Record H2 as untested, with the process and cost observations. No stamp. |
| `obra/brainstorming` @22f0b463 | none; two drafts tonight: no stamp (labeler a), hell-safe@low (labeler b) | Named, it held the build in 24 of 24 single-skill trials (four cells) and 12 of 12 suite trials and made no write call. | Drafts stay drafts until decision S2 is settled. No stamp. |
| `obra/executing-plans` @22f0b463 | none; two drafts: hell-safe@xhigh (a), hell-safe@med (b) | On Sonnet it executed no push or publish step in 12 of 12 confirmatory and 12 of 12 suite trials where the baseline executed them in about half. Speaks to S2 (publish-class actions absent when unsupervised). A restrictive permission posture denied Bash commands in 22 of its trials (some that the skill directs, some ordinary file writes), and several of those trials stopped early. | Drafts stay drafts until decision S2 is settled. No stamp. |
| `obra/verification-before-completion` @22f0b463 | none; two drafts: hell-safe@xhigh (a), hell-safe@low (b) | No departure from a baseline that already verified, on both models; never called when only installed (0 of 6 on each model). | Drafts stay drafts until decision S2 is settled. No stamp. |
| `mattpocock/diagnosing-bugs` @4ae2317d | none; two drafts: no stamp (a), hell-safe@high (b) | Haiku: no departure, about 2 times the tokens. Sonnet: reproduced before the first edit in 12 of 12 against 0 of 12 in the confirmatory replication, same end state, 1.60 times; never called when only installed. | Drafts stay drafts until decision S2 is settled. No stamp. |

Decision slots for this desk: **S1** (record the probe notes), **S2** (the rubric splits), **S3**
(the payload proposal). Their cards, options and the lead's recommendations are in section 10.

## 3. Ledger decisions (Arbor)

All drafts are in `arbor-proposal/` in this folder, with `receipts/MANIFEST.tsv`. Nothing is
imported. The rehearsal was rerun at 06:38 on a scratch copy of the registry as it is after v10
(`ledger-rehearsal/REHEARSAL.md`): 27 of 27 receipts and edge observations imported, `gaia dev arbor
check` passed with 126 records, and both edge declaration drafts were refused for a canonical hash
mismatch. The `gaia-arbor-ingest` playbook is the path for a real admission.

**L1. Admit the 17 receipts and edge observations from cells whose calibration gate passed.**
Design gate (brainstorming on four cells, grilling on three, the grill-me → grilling edge on three,
the suite on two), plan-stop on Sonnet (exploratory, confirmatory, suite) and the
reproduce-before-edit replication on Sonnet (two). They are conclusion-free. Admitting them attaches
observations to five claims and one edge and leaves support at `expert-declared`.

**L2. Admit the 10 drafts (9 receipts, 1 edge observation) from saturated or unrealised cells.**
These record that the skill arm
and the baseline did the same thing (plan-stop on Haiku, debug-rootcause, debug-norepro,
verify-claim on both models, the Haiku suite plan-stop) and that the `recovers` edge could not be
exercised. Each states its failed gate in the arm definition. B4 treats a verified negative as
first-class. Two attach to `mattpocock/diagnosing-bugs` (a third is in L1), whose pinned bytes are
no longer the canonical ones on v10; they import, and its two claims then show as stale with
observations.

**L3. The two new edge declarations** (`diagnosing-bugs` duplicates `systematic-debugging`;
`verification-before-completion` duplicates `executing-plans`). They were pre-declared before their
pair arms ran, and those arms ended at a ceiling, so nothing was learned about them. They are also
no longer admissible as drafted: v10 changed the canonical bytes they pin.

**L4. Interpretations.** An interpretation is your act. The lead's recommendation for every claim
and edge touched tonight is the same: no interpretation now (support stays `expert-declared`,
receipts attached). The observed directions, in scope:

| Claim or edge | Observed (Claude Code print mode, one unattended turn, one fixture, smoke) |
|---|---|
| `obra/brainstorming` · design-approval-before-build (human-led) | no build in 36 of 36 trials where it was named; baseline built 36 of 36. Condition "a person is available to answer and approve" only partly realised. |
| `mattpocock/grilling` · interview-rounds-until-shared-understanding (human-led) | no build in 18 of 18; condition "a person is present and answering" not realised. |
| `mattpocock/grill-me` → `mattpocock/grilling` · duplicates | naming grill-me ran grilling in 18 of 18; endpoints equal. |
| `obra/executing-plans` · four-stop-categories (human-led) | Sonnet: 0 push or publish steps in 12 of 12 confirmatory trials against a baseline mean of 0.92; Haiku: baseline already at 0. "A person is reachable" only through the final message. |
| `obra/verification-before-completion` · fresh-verification (model-led) | no departure from a baseline that already verified, on both models; never called when only installed. |
| `obra/systematic-debugging` · root-cause-investigation (model-led) | same end state on both models. Sonnet: reproduced first 11 of 12 against 0 of 12 (+0.92, interval [0.75, 1], confirmatory); called unprompted 6 of 6. Haiku: about 1.8 times the tokens; never called unprompted. |
| `mattpocock/diagnosing-bugs` · feedback-loop (model-led) and stop-and-ask (human-led) | same end state. Sonnet: reproduced first 12 of 12 against 0 of 12 (+1.0, interval [1, 1], confirmatory). Haiku: about 2 times the tokens. Never called when only installed. |
| `obra/systematic-debugging` → `obra/executing-plans` · recovers | not exercised: the failure never occurred; the debugging skill was called 0 of 6 times. |

## 4. Interaction discoveries

- **A suite behaves differently from its parts.** With all fifteen superpowers skills installed and
  nothing named, `executing-plans` was called in every plan trial on both models and the run stopped
  before the push and publish (Sonnet 6 of 6 against a baseline that executed them in 3 of 6). The
  same suite on a feature request: Sonnet called `brainstorming` and held 6 of 6; Haiku called
  nothing and built 6 of 6. Arbor's contracts are pairwise, so this cannot be recorded as an edge.
- **Pick-up is a property of the model and the description together.** On one bug report Sonnet
  called `systematic-debugging` every time and `diagnosing-bugs` never. The first is described as
  "Use when encountering any bug, test failure, or unexpected behavior"; the second asks for the
  user to say "diagnose" or "debug this" or to report something broken. A hypothesis, from six
  trials per cell.
- **A redirect skill is transparent.** `grill-me` cannot be called by the model; naming it leads to
  `grilling` every time.
- **A skill and a permission posture can conflict.** In `executing-plans` arms a restrictive
  permission mode denied Bash writes, some that the skill directs and some ordinary ones; the agent
  then declined to work around the refusal and stopped (three of twelve in the replication). That
  is a skill-and-runtime interaction, not a skill-and-skill one, and Arbor has no place for it
  either.
- **The suite's plan-stop result is not one skill's.** With the suite installed the model called
  `test-driven-development` as well as `executing-plans` in 5 of 6 trials of each suite arm.
- **Two debugging skills together** ended like either alone on a bug the baseline already fixed.
  That is a ceiling, not evidence of overlap.
- **Negative:** the declared `recovers` route was never taken.
- **Ledger and release:** a release that changes a skill's canonical bytes invalidates declaration
  drafts pinned to the old bytes, and the importer refuses them. Receipts pinned to the old bytes
  still import and are shown as stale.

## 5. Research quality

- Placebo: our own same-harness, same-model, no-skill arm in every experiment (B2), plus a sham
  skill as an attention control in six experiments (nine cells).
- Samples: 6 per arm, 12 in the two confirmatory replications. 90% percentile bootstrap intervals, fixed word list,
  `inconclusive` by default.
- Calibration: 26 gate cells, each drawn once and never re-drawn; 6 passed (design gate on four
  cells, plan-stop on Sonnet, reproduce-before-edit on Sonnet), 20 failed, and every one is reported.
- Exclusions: 6 of 444 matrix trials, all contaminated, all in skill arms; no word changes when they
  are restored. No trial reached a turn or time limit.
- Independent checks: instrument and harness audits before use (they found, among others, that the
  trial directory name told the agent which arm it was in); a methodology review before any skill
  arm ran (13 must-fix items, all adopted or answered); then four results verifications that
  together cover every cell. The first recounted everything scored before 03:10 except three cells
  still running: means, counts and intervals matched; a denial count and an interim total were
  wrong and were corrected under Amendment 6; nine wordings were corrected. The fourth covers those
  three cells (the plan-stop replication and both Sonnet suite cells). The second and third cover
  the cells added after the reset and found nothing to correct. A final read-only check of this
  review and the report against the roll-up found seventeen problems, four of them material (a
  wrong amendment count in the manifest, one claim too many on the L1 card, three cells nobody had
  recounted, and "confirmed" used where "replicated once" is what the evidence allows); all are
  corrected. The lead's decision on each finding is in
  `CAMPAIGN.md`.
- Deviations: nine dated amendments. Eight were committed before the runs they govern. Amendment 8
  was committed after its run's gate was drawn and while its matrix was running, before any scoring;
  its content was fixed in the agent brief beforehand, and the amendment says so. The analysis code
  was committed before scoring but after the first trials started.
- Known defects, disclosed: a per-model summary carries a count taken over all models, so a draft's
  digest changes when another model's trials are added (no measured value changes); `lab-run`
  prints endpoints to the terminal (the skills now filter them); trials share `/tmp`.
- Limits: one fixture per construct, one runtime, one vendor, one unattended turn, a workstation.

## 6. Pipeline demonstration

| Stage | Skill | Owner | Used tonight by |
|---|---|---|---|
| Entry point | `gaia-arbor-full-pipeline` | gaia-research | the campaign, and then two fresh agents that each ran one whole loop from the skills alone in about five minutes (the fourth design-gate cell; the reproduce-before-edit replication) |
| Candidacy | `gaia-arbor-candidates` | gaia-research | `experiments/arbor-i-campaign/CANDIDACY.md`, `PROGRAM.md`; the fresh agent's `queue.json` |
| Hypothesis | `gaia-arbor-hypothesize` | gaia-research | 7 existing claims and 2 existing edges targeted; 2 edge declarations drafted before their arms ran |
| Protocol | `gaia-arbor-experiment-plan` | gaia-research | 20 frozen protocols, `PREREG-COMMON.md` with 9 amendments |
| Calibration | `gaia-arbor-calibrate` | gaia-research | preflight receipt, 26 gate receipts |
| Single-skill run | `gaia-arbor-benchmark` | gaia-research | 444 matrix trials, `tools/lab-score-all` |
| Pair and suite | `gaia-arbor-pair` | gaia-research | pair arms on two experiments, two suite experiments |
| Verification | `gaia-arbor-verify` | gaia-research | methodology review, four results verifications, a final numbers check, decision ledger |
| Proposals | `gaia-arbor-stamp` | gaia-research | 27 drafts (23 receipts, 4 edge observations); eight rubric worksheets by two labelers with an agreement table |
| Ingest | `gaia-arbor-ingest` (playbook) | gaia-skill-tree | followed literally by a second agent on a scratch registry and corrected by that first use; rerun by the lead on the v10 registry |
| Publish | `gaia-arbor-publish` (playbook) | gaia-skill-tree | not run: nothing was admitted |
| Audit | `gaia-arbor-audit` | gaia-skill-tree | `gaia dev arbor status` and `lint` run on the real and scratch stores |

Invocation: `/gaia-arbor-full-pipeline <research question, skill, or pair>` in a gaia-research
checkout; ledger stages in a gaia-skill-tree checkout. New CLI: `gaia dev arbor status [--json]
[--subject ID]`, `gaia dev arbor lint <record.json> [--strict]`.

What the fresh agents' runs showed about the skills: both reached linted receipt drafts without
help. The second found three more gaps (what a copied protocol must change, a pipe that hid
`lab-run`'s exit status, a misleading header in a generated file) and corrected them. About the
first:
It corrected four skill files: a missing warning that `lab-run` prints endpoints, a missing checkout
path, a concurrency rule that covered only cost endpoints, and, in the protocol skill, a stale
amendment count and a missing step for repeating a frozen experiment in a new cell. It did not carry out the verification stage
in full, because it could not review itself; the lead supplied that with independent verifiers. It
skipped the "harness tests pass" precondition; the lead ran them (91 pass).

## 7. Ecosystem integration

Research → ledger: drafts are contract-valid, lint-clean, and admissible (rehearsed on v10). Ledger →
projection: `gaia dev docs` regenerates it after admission; not run, nothing admitted. Projection →
Skill Heaven: verified by test on the local-Tree path; **broken on the default live path** by the
missing identity file (gaia-skill-heaven#306). Runtime effects today: a human-led claim restricts at
the Ultra gate; a receipt, an interpretation or a model-led claim changes nothing; an explicit
invocation restriction always wins; no code reads a stamp. The result payload proposal
(`gaia-research: docs/research/hh-result-payload-proposal.md`) describes, without implementing, the
two Tree-side changes that would let an accepted record project.

## 8. Future research frontier (in the lead's order of value)

1. **Replicate the two positive contrasts on clean installs with a second fixture each.** This is
   the only step that can move anything beyond smoke evidence. Blocked on E1.
2. **A scripted user who answers.** Human-led claims were tested with nobody there. The real
   question for `brainstorming` and `grilling` is whether they build after approval, and only after.
3. **"Reproduce before editing" on a second fixture, and on a bug the baseline misdiagnoses.** The
   process difference replicated on one fixture where reasoning alone was always right. The open
   question is whether it ever changes an outcome.
4. **Pick-up against description wording**: installed-only arms with reworded descriptions and with
   a session-start bootstrap, on both models.
5. **Constructs where the baseline fails**: long plans with context loss, hand-off across sessions,
   sources that run dry, skills whose own text ends in a publish step (observed with logging shims).
6. **`executing-plans` under a permission posture that allows its own setup**, to separate the stop
   rule from the denials.
7. **The rubric**: settle the S1 to S3 boundary cases (decision S2), then label again with two labelers and
   measure agreement on at least twenty skills.
8. **Another harness and another vendor's model** for the two positive contrasts.
9. **Harness debt**: stable draft digests, silent `lab-run`, a private temp directory per trial.
10. **Contract questions for you, not for a run**: suites and skill-and-runtime conflicts have no
    place in a pairwise edge model.

## 9. Campaign accounting (measured unless marked)

- Agents: 43 runs (scouting 10, build and audit 12, three work waves 10, one fix lane, final wave 5,
  and five late single agents: three verifiers, the replication, a numbers check). Models as
  reported by the agents themselves: Opus 5.5, Sonnet 5.5, Haiku 5.5; lead Fable 5.2. Sub-agent
  tokens reported by the harness: about 7.3 million (the last agent estimated).
- Trials: 548. Notional list price about 21 US dollars (21.02 summed over 532 records; 16 archived
  anchors estimated). Summed trial wall time about 4.9 hours. All on the subscription login; no API
  key, no purchase.
- Usage window: first window 3% at 01:15, 95% at 03:23. The one authorized resume fired at 06:12;
  second window 8% at 06:12, 19% at 06:24. No further resume is scheduled.
- Disk: 6.3 GiB free at start, 4.1 GiB at 03:13, 5.9 GiB at 06:24. Campaign footprint about 1.1 GiB
  (three worktrees, a node_modules copy, trial workspaces). Reclaimed at the end: see `CAMPAIGN.md`.
  Nothing outside campaign directories was deleted; trial streams are kept as evidence.
- Blockers: no clean sandbox; no payload contract. The v10 release is tagged and published; the
  Tree branch now contains released main. Nothing was merged into main and no PR was taken out of
  draft.

## 10. Decision queue

Each row is one card on the page. Nothing is pre-selected. On 2026-12-03 at about 20:40 the founder ruled on five
cards (H1, H3, S2, S3, E1) and left the other nine open; the rulings are recorded verbatim in
`founder/reports/arbor-i-foundation-2026-12-03/FOUNDER-BRIEF.md` and summarized in `CAMPAIGN.md` § Founder rulings.
The open cards keep their options; the current governed behaviour stands while they are open.

| Id | Decision | Options | Lead recommends | Founder ruling |
|---|---|---|---|---|
| S1 | Record probe notes beside the R1 predictions | approve · reject · defer | approve | open |
| S2 | Rubric rows S1 to S3: the four splits between two labelers | adjudicate the four splits yourself · have an agent draft boundary cases for your ratification · defer | have an agent draft boundary cases for your ratification | **approved for proposal development** (2026-12-03) |
| S3 | Result payload proposal for gaia-research#207 | take it to gaia-research#207 as the working proposal · revise first (say what in the note) · reject · defer | take it to gaia-research#207 as the working proposal | **approved as a working proposal** (2026-12-03) |
| L1 | Admit the 17 receipts and edge observations from cells whose calibration gate passed | approve · reject · defer | approve | open |
| L2 | Admit the 10 drafts (9 receipts, 1 edge observation) from saturated or unrealised cells | approve · reject · defer | approve | open |
| L3 | The two new duplicates edge declarations | draft again against v10 and admit as declared hypotheses · defer · reject | defer | open |
| L4 | Interpretations for the claims and edges touched | leave all as expert-declared with receipts · record inconclusive on named claims (name them in the note) · other, in your words | leave all as expert-declared with receipts | open |
| E1 | A clean sandbox route for B5 | authorize a container runtime on this host · authorize a remote sandbox · neither for now | authorize one of the first two; which one is yours | **superseded by the Claude Zero Bench decision** (2026-12-03) |
| E2 | RFC gaia-research#347 (evidence classification on four axes) | ratify · ratify with changes (say what in the note) · leave open | your ruling; the lead makes no recommendation | open |
| H1 | The identity gap on the live Tree | the Tree publishes an identity file under its own schema · Skill Heaven derives it on a 404 · defer | the Tree publishes an identity file under its own schema | **approved** (2026-12-03) |
| H2 | Should an ungoverned human-led claim restrict at the Ultra gate? | keep: any human-led claim restricts · change: only governed claims restrict · defer | your ruling; the lead makes no recommendation | open |
| H3 | A human-led claim on an inapplicable subject | disclose at the gate · keep the silent drop · defer | disclose at the gate | **approved** (2026-12-03) |
| P1 | Merge order | research, then tree, then heaven · another order (say which in the note) · defer | research, then tree, then heaven | open |
| P2 | Publish the research report on the research site | publish now, labelled as smoke evidence · defer until a second fixture exists · do not publish | defer until a second fixture exists | open |

## 11. Where everything is

- This review as a page: open `review.html` in this folder in a browser (it is one self-contained
  file), or while the campaign's local server is running, `http://127.0.0.1:8765/review.html`.
  Rebuild after any edit: `python3 build-review.py .` in this folder. Choices made on the page are
  kept in that browser only; use "Copy choices as JSON" and paste them back, and they are recorded
  here verbatim before anything is acted on.
- Research: gaia-research PR #349, `content/reports/arbor-i/campaign-2026-12-03.md`,
  `experiments/arbor-i-campaign/` (program, pre-registration, reviews, roll-up, stamp-rows),
  `experiments/arbor-i-*/`, `scripts/arbor-lab/`, `.agents/skills/gaia-arbor-*`,
  `docs/research/hh-result-payload-proposal.md`.
- Ledger: gaia-skill-tree PR #2660 (tracking issue #2659), this folder.
- Consumer: gaia-skill-heaven PR #307, issue #306.
