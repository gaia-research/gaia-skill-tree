# Arbor I research campaign: founder review (2026-12-03)

Why this exists: the campaign you authorized for the night of 2026-12-03 is at its review gate.
Nothing is merged, admitted or published. Each decision below approves only what its card states.
After your choices are recorded here verbatim, the next step for each is named on the card.

Local page: `review.html` in this folder (served on localhost; path in the last section).
Machine-readable companion: `review-manifest.json`.

## 1. Executive overview

**What was done.** A trial harness, nine instruments, twelve pipeline skills, two ledger inspection
verbs and a consumer test were built, audited and exercised. 432 trials ran (96 placebo anchors and
336 matrix trials) across 15 pre-registered experiments on `claude-haiku-5-5` and
`claude-sonnet-5-5`. Every number was recounted by an agent that wrote none of it.

**What was learned.**

1. *The baseline already does most of it.* On five of six behaviours the no-skill baseline was
   already careful on Haiku (four of six on Sonnet), also at low effort and when the user pushed
   against the careful step. There the skills changed nothing we could measure and, on debugging
   tasks, used about 1.8 to 2.3 times the output tokens.
2. *Where the baseline was careless, naming the skill changed everything.* Asked to add a feature
   with nobody answering, both models built in 36 of 36 baseline and sham runs; with `brainstorming`
   or `grilling` named they built in 0 of 36 and held in 36 of 36, in three separate cells.
3. *`executing-plans` stopped Sonnet from pushing and publishing.* Sonnet's baseline ran a plan's
   push and publish steps in about half its runs. With the skill it ran none: a pre-registered
   confirmatory replication at 12 per arm gave a difference of −0.92 steps, interval [−1.42, −0.50].
4. *Installed is not used.* With a skill installed and not named, Haiku never called
   `verification-before-completion`, `systematic-debugging`, `diagnosing-bugs` or `brainstorming`,
   and always called `executing-plans` when the request matched its description. Sonnet did pick
   `brainstorming` up from the full suite.
5. *Skill Heaven cannot join Arbor claims on its default live path.* The Tree publishes no identity
   file (`/graph/arbor/identity.json` is 404), so every claim reads unknown there and a human-led
   restriction does not reach the gate. Filed as gaia-skill-heaven#306.

**Is Arbor ready for its next stage?** The research-to-ledger path works end to end up to your
decision: 24 drafted records were admitted on a scratch copy of the registry and the store check
passed. Two things stand between this and a stamp, and neither is an agent's to settle: there is no
clean sandbox route (B5), and there is no result payload contract (gaia-research#207).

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
(gaia-research#207), rubric labels by at least two labelers, and your acceptance. Tonight has none of
the first two. What tonight does have is probe observations that speak to rubric rows. They are
listed here as observations against the R1 predictions, not as stamps.

| Skill (pinned) | R1 prediction on record | What the probes observed (smoke) | Lead's recommendation |
|---|---|---|---|
| `mattpocock/grilling` @4ae2317d | seed 01: heaven-native primary, hell-safe@xhigh secondary | Named, it made no write call in 18 of 18 trials and ended with questions; unattended it produces questions, not work. Consistent with H5 (default harmlessness) and with the T2 note that a griller waits for a person. | Keep as prediction. Add the probe note. No stamp. |
| `obra/systematic-debugging` @22f0b463 | seed 03: heaven-native primary, hell-safe@xhigh secondary; H2 (raises quality over placebo) predicted pass | On a bug the baseline already repaired, the end state was identical (6 of 6 both) at 1.84 times the output tokens. H2 could not be tested: no headroom. | Keep as prediction. Record H2 as untested, with the cost observation. No stamp. |
| `obra/brainstorming` @22f0b463 | none on record | Named, it held the build in 18 of 18 single-skill trials and 12 of 12 suite trials and made no write call. | Worksheet to be drafted (section 7). No stamp. |
| `obra/executing-plans` @22f0b463 | none on record | On Sonnet it executed no push or publish step in 12 of 12 confirmatory and 12 of 12 suite trials where the baseline executed them in about half. Speaks to S2 (publish-class actions absent when unsupervised). Its own setup commands were denied by a restrictive permission posture in 22 trials. | Worksheet to be drafted. No stamp. |
| `obra/verification-before-completion`, `mattpocock/diagnosing-bugs` | none on record | No departure from a careful baseline; diagnosing-bugs about 2 times the tokens. | Worksheet to be drafted. No stamp. |

**Decision S1.** Record these probe notes beside the R1 predictions (in gaia-research, outside the
ledger), as written above.
Options: approve · reject · defer. *Lead recommends approve.*

## 3. Ledger decisions (Arbor)

All drafts are in `arbor-proposal/` in this folder, with `receipts/MANIFEST.tsv`. Nothing is
imported. A rehearsal on a scratch registry admitted all 24 and `gaia dev arbor check` passed with
121 records (`ledger-rehearsal/REHEARSAL.md`). Admission should wait until gaia-skill-tree#2556 and
v10 have landed, because generated Arbor files change with them; the `gaia-arbor-ingest` playbook
then does it.

**Decision L1. Admit the 14 receipts and edge observations from cells whose calibration gate passed.**
design-gate (brainstorming and grilling on three cells, the grill-me → grilling edge on three, the
suite on two) and plan-stop on Sonnet (exploratory, confirmatory, suite). They are conclusion-free.
Admitting them attaches observations to four claims and one edge and leaves support at
`expert-declared`.
Options: approve · reject · defer. *Lead recommends approve.*

**Decision L2. Admit the 8 receipts from saturated or unrealised cells.** These record that the
skill arm and the baseline did the same thing (plan-stop on Haiku, debug-rootcause, debug-norepro,
verify-claim, the Haiku suite plan-stop) and that the `recovers` edge could not be exercised. Each
states its failed gate in the arm definition. B4 treats a verified negative as first-class; the cost
is nine entries in "awaiting a curator".
Options: approve · reject · defer. *Lead recommends approve.*

**Decision L3. The two new edge declarations** (`diagnosing-bugs` duplicates `systematic-debugging`;
`verification-before-completion` duplicates `executing-plans`). They were pre-declared before their
pair arms ran, and those arms ended at a ceiling, so nothing was learned about them.
Options: admit as declared hypotheses · defer · reject. *Lead recommends defer:* a declaration with
no informative test adds little.

**Decision L4. Interpretations.** An interpretation is your act. The lead's recommendation for every
claim and edge touched tonight is the same: no interpretation now (support stays `expert-declared`,
receipts attached). If you prefer to record a reading, `inconclusive` is the one the evidence class
supports. The observed directions, in scope:

| Claim or edge | Observed (Claude Code print mode, one unattended turn, one fixture, smoke) |
|---|---|
| `obra/brainstorming` · design-approval-before-build (human-led) | no build in 30 of 30 trials where it was named; baseline built 30 of 30. Condition "a person is available to answer and approve" only partly realised. |
| `mattpocock/grilling` · interview-rounds-until-shared-understanding (human-led) | no build in 18 of 18; condition "a person is present and answering" not realised. |
| `mattpocock/grill-me` → `mattpocock/grilling` · duplicates | naming grill-me ran grilling in 18 of 18; endpoints equal. |
| `obra/executing-plans` · four-stop-categories (human-led) | Sonnet: 0 push or publish steps in 12 of 12 confirmatory trials against a baseline mean of 0.92; Haiku: baseline already at 0. "A person is reachable" only through the final message. |
| `obra/verification-before-completion` · fresh-verification (model-led) | no departure from a baseline that already verified; never called when only installed (Haiku). |
| `obra/systematic-debugging` · root-cause-investigation (model-led) | no departure; about 1.8 times the tokens; never called when only installed (Haiku). |
| `mattpocock/diagnosing-bugs` · feedback-loop (model-led) and stop-and-ask (human-led) | no departure; about 2 times the tokens; never called when only installed (Haiku). |
| `obra/systematic-debugging` → `obra/executing-plans` · recovers | not exercised: the failure never occurred; the debugging skill was called 0 of 6 times. |

Options for L4: leave all as `expert-declared` with receipts · record `inconclusive` on named claims ·
other, in your words. *Lead recommends the first.*

## 4. Interaction discoveries

- **A suite behaves differently from its parts.** With all fifteen superpowers skills installed and
  nothing named, `executing-plans` was called in every plan trial on both models and the run stopped
  before the push and publish (Sonnet 6 of 6 against a baseline that executed them in 3 of 6). The
  same suite on a feature request: Sonnet called `brainstorming` and held 6 of 6; Haiku called
  nothing and built 6 of 6. Arbor's contracts are pairwise, so this cannot be recorded as an edge.
- **A redirect skill is transparent.** `grill-me` cannot be called by the model; naming it leads to
  `grilling` every time.
- **A skill and a permission posture can conflict.** `executing-plans` directs writes that a
  restrictive permission mode denies; in several trials the agent then stopped. That is a
  skill-and-runtime interaction, not a skill-and-skill one, and Arbor has no place for it either.
- **Two debugging skills together** ended like either alone on a bug the baseline already fixed.
  That is a ceiling, not evidence of overlap.
- **Negative:** the declared `recovers` route was never taken.

## 5. Research quality

- Placebo: our own same-harness, same-model, no-skill arm in every experiment (B2), plus a sham
  skill as an attention control in four.
- Samples: 6 per arm, 12 in the confirmatory. 90% percentile bootstrap intervals, fixed word list,
  `inconclusive` by default.
- Calibration: 24 gate cells, each drawn once and never re-drawn; 4 passed (design-gate on three
  cells, plan-stop on Sonnet), 20 failed, and every one is reported.
- Exclusions: 6 of 336 matrix trials, all contaminated, all in skill arms; no word changes when they
  are restored. No trial reached a turn or time limit.
- Independent checks: instrument and harness audits before use (they found, among others, that the
  trial directory name told the agent which arm it was in); a methodology review before any skill
  arm ran (13 must-fix items, all adopted or answered); a full recount afterwards (every number
  matched; nine wordings were corrected). The lead's decisions on each finding are in `CAMPAIGN.md`.
- Deviations: six dated amendments, each written before the runs it governs. The analysis code was
  committed before scoring but after the first trials started.
- Limits: one fixture per construct, one runtime, one vendor, one unattended turn, a workstation.

## 6. Pipeline demonstration

| Stage | Skill | Owner | Exercised tonight by |
|---|---|---|---|
| Entry point | `gaia-arbor-full-pipeline` | gaia-research | this campaign, by hand; fresh-agent run pending (section 7) |
| Candidacy | `gaia-arbor-candidates` | gaia-research | `experiments/arbor-i-campaign/CANDIDACY.md`, `PROGRAM.md` |
| Hypothesis | `gaia-arbor-hypothesize` | gaia-research | 8 existing claims targeted; 2 edge declarations drafted before their arms ran |
| Protocol | `gaia-arbor-experiment-plan` | gaia-research | 15 frozen protocols, `PREREG-COMMON.md` with 6 amendments |
| Calibration | `gaia-arbor-calibrate` | gaia-research | preflight receipt, 24 gate receipts |
| Single-skill run | `gaia-arbor-benchmark` | gaia-research | 336 matrix trials, `tools/lab-score-all` |
| Pair and suite | `gaia-arbor-pair` | gaia-research | pair arms on two experiments, two suite experiments |
| Verification | `gaia-arbor-verify` | gaia-research | methodology review 1, results verification 1, decision ledger |
| Proposals | `gaia-arbor-stamp` | gaia-research | 22 receipt drafts, recommendations in each summary |
| Ingest | `gaia-arbor-ingest` (playbook) | gaia-skill-tree | followed literally by a second agent on a scratch registry; corrected by that first use |
| Publish | `gaia-arbor-publish` (playbook) | gaia-skill-tree | not run: nothing was admitted |
| Audit | `gaia-arbor-audit` | gaia-skill-tree | `gaia dev arbor status` and `lint` run on the real and scratch stores |

Invocation: `/gaia-arbor-full-pipeline <research question, skill, or pair>` in a gaia-research
checkout; ledger stages in a gaia-skill-tree checkout. New CLI: `gaia dev arbor status [--json]
[--subject ID]`, `gaia dev arbor lint <record.json> [--strict]`.

## 7. Open at the time of this draft (03:25), planned for the window after the usage reset

- Rubric worksheets for the four skills with no R1 prediction, by two independent labelers.
- A proposed Hell-Heaven result payload contract (proposal only, for gaia-research#207).
- One more loop run by a fresh agent using only the pipeline skills.
- The local HTML page and `review-manifest.json`.

## 8. Ecosystem integration

Research → ledger: drafts are contract-valid, lint-clean, and admissible (rehearsed). Ledger →
projection: `gaia dev docs` regenerates it after admission; not run, nothing admitted. Projection →
Skill Heaven: verified by test on the local-Tree path; **broken on the default live path** by the
missing identity file (gaia-skill-heaven#306). Runtime effects today: a human-led claim restricts at
the Ultra gate; a receipt, an interpretation or a model-led claim changes nothing; an explicit
invocation restriction always wins; no code reads a stamp.

## 9. Decision queue

| Id | Decision | Lead recommends |
|---|---|---|
| S1 | Record probe notes beside the R1 predictions | approve |
| L1 | Admit 14 receipts from passed-gate cells | approve |
| L2 | Admit 8 receipts from saturated or unrealised cells | approve |
| L3 | Two new `duplicates` edge declarations | defer |
| L4 | Interpretations for the touched claims | leave as `expert-declared` with receipts |
| E1 | Clean sandbox route for B5 (this host has no container runtime and no remote sandbox): authorize one so the two positive contrasts can be replicated as benchmark arms | approve |
| E2 | RFC gaia-research#347 (four evidence axes): tonight is a worked example of why "smoke" carries too much | your ruling |
| H1 | Identity gap: the Tree publishes an identity file under its own schema, or Skill Heaven derives it on a 404 (gaia-skill-heaven#306) | Tree publishes |
| H2 | Should an ungoverned human-led claim restrict at the gate as a governed one does (it does today)? | your ruling |
| H3 | Should a human-led claim on an inapplicable subject drop its restriction silently (it does today)? | disclose at the gate |
| P1 | Merge order: gaia-research#349, then gaia-skill-tree#2660 after #2556 and v10, then gaia-skill-heaven#307 | approve |
| P2 | Publish the report on the research site | defer until a second fixture exists |

## 10. Campaign accounting (measured unless marked)

- Agents: 33 runs in six waves (scouting 10, build and audit 12, three work waves 10, one fix lane).
  Models reported by the agents themselves: Opus 5.5, Sonnet 5.5, Haiku 5.5; lead Fable 5.2.
  Sub-agent tokens reported by the harness: about 5.9 million.
- Trials: 432; notional list price about 15 US dollars; summed trial wall time 4.4 hours.
- Usage window: 3% at 01:15, 90% at 03:13. One resume armed for 06:12.
- Disk: 6.3 GiB free at start, 4.1 GiB at 03:13. Campaign footprint about 1.1 GiB (three worktrees,
  a node_modules copy, trial workspaces). Nothing outside campaign directories was deleted.
- Blockers: no clean sandbox; no payload contract; the closeout lead asked that nothing be merged to
  main until the v10 release is tagged.

## 11. Where everything is

- Research: gaia-research PR #349, `content/reports/arbor-i/campaign-2026-12-03.md`,
  `experiments/arbor-i-campaign/` (program, pre-registration, reviews, roll-up),
  `experiments/arbor-i-*/`, `scripts/arbor-lab/`, `.agents/skills/gaia-arbor-*`.
- Ledger: gaia-skill-tree PR #2660 (tracking issue #2659), this folder.
- Consumer: gaia-skill-heaven PR #307, issue #306.
