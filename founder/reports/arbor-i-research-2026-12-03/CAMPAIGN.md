# Arbor I: first broad empirical research campaign (2026-12-03)

Campaign record and handoff. **State: closed for founder review at 06:50 Asia/Manila, 2026-12-03; founder rulings on five cards at 20:40 opened the foundation-repair phase (`../arbor-i-foundation-2026-12-03/`).**
The review itself is `FOUNDER-REVIEW.md` in this folder (page: `review.html`; manifest:
`review-manifest.json`). This file records how the campaign ran, what the lead decided on each
review finding, and what a successor needs in order to continue after the founder's decisions.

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

## State at close

- **Nothing is merged, admitted, imported or published.** Three draft PRs, none taken out of draft.
  The three repositories are public, so draft branches are readable on GitHub; nothing was posted
  to the research site or anywhere else.
- **Founder rulings recorded during the campaign: none.** No founder input arrived after the brief.
  When choices are made on the review page, paste the copied JSON under "Founder rulings" below,
  verbatim, before anything acts on them.
- **Other sessions.** The November closeout lead asked at about 03:05 that nothing be merged into
  main and that #2660 stay a draft until it sent final SHAs. No such message arrived. The v10.0.0
  release was found tagged and published (05:37), and main was merged *into* the campaign branch
  (not the reverse) at 06:30. The closeout agent's worktrees and gates were not touched.
- **Autoresume.** One was authorized and one was used: a one-shot scheduled prompt fired at 06:12
  after the usage reset. Nothing further is scheduled.

## Repositories, branches, PRs

| Repo | Worktree | Branch | PR | Head at close |
|---|---|---|---|---|
| gaia-research/gaia-skill-tree | `~/arbor-wt/tree` | `dev/arbor-i-research-20261203` | draft #2660 → main; tracking issue #2659 | see the receipt in #2659 |
| gaia-research/gaia-research | `~/arbor-wt/research` | `research/arbor-i-campaign-20261203` | draft #349 → main | `55a77ae` |
| gaia-research/gaia-skill-heaven | `~/arbor-wt/heaven` | `feat/arbor-i-consumer-lane-steering` | draft #307 → main; issue #306 | `37ac4b6` |

Never touched: `~/gaia-skill-tree` (main checkout, another session), `~/nov-wt/*` (November closeout
agent), `~/skill-heaven-wt/*`, `~/skill-heaven` (read once to copy node_modules), `~/gaia-research`.

Commit rules followed: gaia-research takes no AI trailers (repo rule). Tree and Heaven take the
Co-Authored-By and Claude-Session trailers. Workers never ran git writes; the lead committed.

Local, not committed: `~/arbor-wt/state/` (scout digests, worker reports, logs, the lead's scripts
`matrix.sh`, `lead/restage.sh`, `lead/write_review.py`), `~/arbor-wt/upstream/` (pinned skill
checkouts), `~/arbor-wt/lab-runs/` (trial workspaces and gzipped raw streams: unique evidence, keep).

## Evidence class


No clean remote sandbox exists tonight. Every trial is a workstation run: **smoke evidence under B5**,
labelled so everywhere. RFC gaia-research#347 is open; its axes are descriptive labels only. No stamp
can be issued (stamps are not built; no payload contract, gaia-research#207). Interpretations are a
curator act: drafts only. The lead recommends at most `inconclusive` or no interpretation
(PREREG-COMMON Amendment 3 item 7).

## What exists

Research repository (PR #349):
- `scripts/arbor-lab/`: harness, nine instruments, a sham control skill, analysis and tools; 91
  tests pass.
- `experiments/arbor-i-campaign/`: `PROGRAM.md`, `CANDIDACY.md`, `PREREG-COMMON.md` with nine dated
  amendments, `results/rollup.md|json`, `reviews/` (methodology review, four results
  verifications, consumer pathway), `stamp-rows/` (eight worksheets by two labelers, `AGREEMENT.md`).
- 20 frozen experiments `experiments/arbor-i-*/`: 548 trials (104 anchors, 444 matrix; 438 counted).
- `content/reports/arbor-i/campaign-2026-12-03.md`: the report, a draft for review.
- Nine skills `.agents/skills/gaia-arbor-*` (full-pipeline, candidates, hypothesize,
  experiment-plan, calibrate, benchmark, pair, verify, stamp) and `docs/research/arbor-pipeline.md`;
  used twice by fresh agents and corrected by both.
- `docs/research/hh-result-payload-proposal.md` with `hh-result-payload.proposed.schema.json`.

Tree repository (PR #2660):
- `gaia dev arbor status` and `gaia dev arbor lint` (read-only; 30 tests).
- Playbooks `gaia-arbor-ingest`, `gaia-arbor-publish`, `gaia-arbor-audit`, mirrored; validators pass.
- This folder: the review, the page and its builder, the manifest, 27 receipt and edge-observation
  drafts with `MANIFEST.tsv`, two edge declaration drafts (stale on v10), `ledger-rehearsal/`,
  `research-snapshot/` (the roll-up the page was built from).

Skill Heaven (PR #307, issue #306): one test file, no source change.

## For whoever continues

1. Read `FOUNDER-REVIEW.md` section 10. Act only on decisions the founder has made, recorded below.
2. Admission (L1, L2): follow `.agents/skills/gaia-arbor-ingest/SKILL.md` on a `review/meta/`
   branch from current main. Regenerate and re-stage the drafts first if any trial has been added
   (`~/arbor-wt/state/lead/restage.sh <tag>` shows the procedure on a scratch copy). Rehearse on the
   registry you will import into. Run `gaia dev docs` after import and commit the Arbor projection.
3. Replication on clean installs (E1) is the step that can move any result beyond smoke evidence.
   The two positive contrasts and the reproduce-before-edit replication are ready to rerun: the
   protocols are frozen and `scripts/arbor-lab/README.md` gives the commands.
4. Do not edit analysis tools without recording it: they were committed before scoring. The known
   defects are listed in the review, section 5.
5. Page: `python3 build-review.py .` in this folder rebuilds `review.html` from the Markdown, the
   manifest and the roll-up snapshot. The decision list is emitted to both the Markdown and the
   manifest by `~/arbor-wt/state/lead/write_review.py`; if that script is gone, edit both by hand
   and keep them equal.

## Founder rulings

**2026-12-03, about 20:40 Asia/Manila: five cards ruled, nine left open.** The founder's brief "Arbor
I: foundation repair and benchmark readiness" is recorded verbatim in
`founder/reports/arbor-i-foundation-2026-12-03/FOUNDER-BRIEF.md` (its section 2 is the ruling text),
committed before anything acted on it. In short:

| Card | Ruling |
|---|---|
| H1 | Approved. The Tree publishes the canonical Arbor identity artifact under its own versioned schema; Skill Heaven consumes it and keeps no competing identity. |
| H3 | Approved. Disclose inapplicable human-led claims at the Skill Ultra gate; keep explicit invocation restrictions. |
| S2 | Approved for proposal development. Boundary cases and a relabeling method, for founder ratification. |
| S3 | Approved as a working proposal through gaia-research#207. Not schema ratification. |
| E1 | Superseded by the Claude Zero Bench decision (brief section 3): no container or remote sandbox is assumed. |
| S1, L1–L4, E2, H2, P1, P2 | **Open.** Nothing is admitted, interpreted, published or merged; RFC #347 is not ratified; H2 behaviour is unchanged. |

**2026-12-03 20:47, same session:** on Claude Code version pinning the founder wrote "dont pin"
(recorded verbatim, with the lead's reading, at the end of `FOUNDER-BRIEF.md`).

The work these rulings start is recorded in `founder/reports/arbor-i-foundation-2026-12-03/`.

Earlier note kept: before 2026-12-03 20:40 no ruling on the 14 review decisions existed.

**Founder instruction relayed after close (recorded 2026-12-03 07:44, before acting on it).** Source:
the founder's own queued message in the November Closeout session (Claude session
`4dd5d72e-b62c-4a72-906a-5f65ff853811`, recorded 2026-12-02T17:15:30Z, which is 01:15 Asia/Manila on
2026-12-03). The closeout lead relayed it to this session at 07:41; the lead then read the original
in that session's record before acting. Verbatim:

> Hi. Message "Arbor Full Pipeline" tab who is in Fable using herdr once you are done with the
> November Closeout so it can just pick up from your latest commits and update itself/rebase. Then
> have it close your session. Thanks!

Acted on as two things and nothing more: (1) final main (`0e3320886`) merged into this branch by a
merge commit (the repository's rule; a pushed branch is not rebased); (2) the closeout session's
pane (`w3F:p1`) closed at 07:45, after its last screen and final report were saved to
`~/arbor-wt/state/november-closeout-final-pane.txt`. It approves none of the review decisions.

## Quota (account `favor`, read-only with `cswap list`; no account, provider or model was switched)

First window: 01:15 3% · 01:34 18% · 01:51 31% · 02:02 39% · 02:09 44% · 02:17 52% · 02:23 63% ·
02:41 74% · 03:02 85% · 03:13 90% · 03:18 92% · 03:23 95%. Second window: 06:12 8% · 06:24 19% ·
06:41 33%. Trials are cheap (about 21 US dollars notional list price for all 548); the spend was
orchestration. The lead went quiet from 03:23 to 06:12 and left one unattended run going.

## Storage

Free disk: 6.3 GiB at 01:13, 4.1 GiB at 03:13, 5.9 GiB at 06:24, 6.2 GiB at 06:42. Reclaimed at the
end: 362 MiB (four scratch registry copies, three analysis scratch copies, page screenshots, the
node_modules copy in the Heaven worktree). Kept: the three worktrees, `~/arbor-wt/lab-runs` (243 MB
of trial evidence), `~/arbor-wt/state`, `~/arbor-wt/upstream`. Nothing outside `~/arbor-wt` was
deleted. To free the rest after the PRs are settled: remove the three worktrees with `git worktree
remove`, then `~/arbor-wt` except `lab-runs` if the raw streams are still wanted.

## Workers


- Wave 3 workflow `arbor-i-wave-3` (run `wf_c9c2005a-ee8`): lane E analysis v2 (Sonnet), lane F
  research pipeline skills in `research/.agents/skills/gaia-arbor-*` (Opus), lane G Tree skills
  `gaia-arbor-ingest|publish|audit` with mirrors (Sonnet). Reports land in `~/arbor-wt/state/reports/`.

- Wave 5 workflow `arbor-i-wave-5` (run `wf_7d9d2a72-614`, 06:13 to 06:19): review page (Sonnet),
  fresh-agent pipeline run (Sonnet), labeler a (Opus), labeler b (Sonnet), payload proposal (Opus).
- Late agents: results verification 2 (Opus, 06:23), confirmatory replication from the skills
  (Sonnet, 06:31), results verification 3 (Opus, 06:37), final numbers check (Opus, 06:40),
  results verification 4 (Opus, 06:48).

Totals: 43 agent runs; about 7.3 million sub-agent tokens as reported by the harness (the last one
estimated). At most four ran at once; wave 5 queued five lanes through a limit of four.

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
| Results verification 3 | Nothing to correct in the confirmatory cell. Disclosures: no sham arm; "reproduced" means a Python command ran; a one-line heading fix landed two seconds after the protocol file | Disclosures carried into the report |
| Final numbers check (06:47) | Seventeen findings. Material: the manifest said eight amendments (nine); the L1 card said six claims (five); three cells had never been independently recounted (plan-stop replication, both Sonnet suite cells); "confirmed" was used where the evidence allows "replicated once on the same fixture". Others: verification 1's corrections were understated; "1 of 16" pooled three sources; 22 denials of which 19 are counting trials; one pair-arm sentence was wrong for the second pair; six instruments against nine; 51 against 52 claims; a token range; "receipts" for drafts; 8 against 7 claims; decision id S2 read like rubric row S2 | All seventeen adopted in the report, the review and the manifest. A fourth verifier was launched for the three cells. None tolerated |
| Results verification 4 | Nothing to correct in the three cells. Refinements: in the plan-stop replication six placebo trials pushed and five also published; the three skill trials that stopped early were stopped by a denied ordinary command, not a skill-directed one; the suite arms also called test-driven-development; the bootstrap lower bound moves with row order at the 5% cut | All four carried into the report and the review |

## Status log (newest first)

- 07:45 After close, on the founder's relayed instruction (see Founder rulings): final main `0e3320886` merged into this branch (clean; `registry/` unchanged since the v10 merge base, so the rehearsal stands; the campaign's 30 tests, the Arbor store check, version lockstep and the skill validators pass locally). The November Closeout pane `w3F:p1` was closed at 07:45, after its last screen and its final report were saved to `~/arbor-wt/state/november-closeout-final-pane.txt` (its session record also remains: `claude --resume 4dd5d72e-b62c-4a72-906a-5f65ff853811`). CI on the new head was started by the push; the lead's last reading of it is on the tracking issue (#2659).
- 06:50 Campaign closed for review. Fourth results verification and the final numbers check applied (research 55a77ae). Final board, PR descriptions, tracking-issue comment, storage record. No further resume is scheduled; no work is dispatched after this entry.
- 06:42 Storage: 362 MiB reclaimed (scratch registries, screenshots, the node_modules copy). Rehearsal logs copied to `~/arbor-wt/state/logs/rehearsal/` first. Trial streams kept.
- 06:40 Rehearsal 4 on the v10 registry: 27 of 27 drafts imported, check passed (126 records); both pre-v10 edge declaration drafts refused. Founder review, page and manifest final (tree fa6056f7f). Third results verification: nothing to correct (research d918e62).
- 06:36 Confirmatory replication scored: reproduce-before-edit on Sonnet, placebo 0 of 12, systematic-debugging 11 of 12, diagnosing-bugs 12 of 12 (research d102aaf). Run by a fresh agent from the corrected skills.
- 06:30 Amendment 9 committed before that run was frozen (research 410a7b0). Released main merged into the Tree branch (39df5dcda): v10.0.0 was tagged and published at 05:37; clean merge; the campaign's tests and all skill validators pass on it.
- 06:23 Rehearsal 3 on the v10 registry (25 drafts). Second results verification launched for the three cells added after 03:10: nothing to correct.
- 06:19 Wave 5 done in about five minutes: review page, fresh-agent pipeline run (fourth design-gate cell), two labelers, payload proposal. Amendment 8 committed at 06:17, after that run's gate and during its matrix (the lead's lapse; disclosed).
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
