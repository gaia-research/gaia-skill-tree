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

## Next actions (in order)

1. When wave 3 returns: run analysis tests; commit `scripts/arbor-lab/analyze` and `tools` plus the
   skills; record the analysis commit in PREREG-COMMON; commit Tree skills (run the four validators).
2. When the matrices finish (background jobs notify): commit trial records; run
   `scripts/arbor-lab/tools/lab-score-all experiments --prefix arbor-i-`; commit `analysis/`,
   `arbor-proposal/` and `experiments/arbor-i-campaign/results/rollup.*`. Only then read results.
3. Independent methodology review 2 of the results and analysis (an agent that wrote none of it).
4. Tree: rehearse admission of the receipt drafts and the two edge declarations against a scratch
   copy of the registry with the `gaia-arbor-ingest` playbook (`--registry` option); record status
   before and after; open the receipts PR against the campaign branch as its own founder decision.
5. Heaven: open the draft PR for the test; file the identity-gap issue (observed defect) with the
   two fix options; note the two design questions for the founder.
6. After the reset: Sonnet suite runs; stamp-row worksheets against the R1 rubric and a proposed
   Hell-Heaven result payload contract (proposal only, gaia-research#207); dogfood the pipeline
   skills with a fresh agent on one more loop; research report in
   `content/reports/arbor-i/`; founder review packet (local HTML, Markdown and manifest in this
   folder); update all PR bodies; final four-line receipt.

## Status log (newest first)

- 02:25 Checkpoint. Quota 63%. Sonnet suite runs deferred to after the reset.
- 02:22 Edge declaration drafts and Tree CLI verbs committed and pushed (3197aa355). Protocols with
  installed arms re-frozen (research e324f77). Heaven test pushed (37ac4b6).
- 02:19 Amendment 4 with every gate outcome (research e7c2f83). Wave 3 launched.
- 02:17 Amendment 3 applies methodology review 1 (research 25eb5db), before any skill arm.
- 02:12 Amendment 2 after stage-1 gates: five of six saturated (research 76a9253).
- 02:04 Harness, instruments and six frozen protocols committed before any run (research f53c6ce).
- 01:42 Program and common pre-registration committed (research 9442c89). Board first committed.
- 01:40 Build wave launched; 01:34 scouting wave complete; 01:13 campaign start.
