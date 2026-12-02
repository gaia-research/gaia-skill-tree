# Arbor I: first broad empirical research campaign (2026-12-03)

Campaign board and resume manifest. This file is the durable state. After any compaction, usage
reset or resume: read this file first, then `git log` on the three campaign branches, then continue
from "Next actions". Do not restart completed work.

## Mission and authority

- Founder brief of 2026-12-03 (pasted into the lead session): make Arbor I a living, empirically
  grounded behavioural graph of agentic skills. Deliver (1) real, methodologically defensible
  research and proposed stamps, and (2) a reusable, documented research pipeline.
- Founder-authorized autonomous campaign. The lead may investigate, choose questions, delegate,
  create skills/tooling/tests, run subscription-backed experiments, and open issues, branches,
  commits and PRs in the Gaia repositories.
- Not authorized: paid API keys, purchases, quota increases, switching accounts/providers/models
  silently, merging protected branches, deploying, publishing research externally, manufacturing a
  human attestation, converting an agent verdict into a human approval.
- Ownership stays: Research → Arbor ledger → published projection → Skill Heaven runtime.
  gaia-research owns research; gaia-skill-tree owns the canonical ledger; skill-heaven consumes.

## Absolute deadline

**2026-12-03 08:00 Asia/Manila.** It does not move. Convergence: no new experiments that cannot
finish after 07:20; final synthesis from 07:35; founder review artifact complete by 07:50; stop at
08:00. One autoresume only, after the first five-hour usage window resets (about 06:13).

## Lead and roster

- Lead: Claude Fable 5.2, effort xhigh, Claude Code 2.1.334, account `favor` (Team), UltraCode on.
- Subagents: at most four concurrent, rolling queue. Opus for methodology and instrument design,
  Sonnet for harness and integration, Haiku for mechanical work. Models are set per dispatch and
  each agent reports the model its own system prompt names.
- Trial runtime: nested `claude -p` on this MacBook (subscription auth verified by a live call).

## Repositories, worktrees, branches

| Repo | Worktree | Branch | Base |
|---|---|---|---|
| gaia-research/gaia-skill-tree | `~/arbor-wt/tree` | `dev/arbor-i-research-20261203` | `origin/main` 5e5aad73e |
| gaia-research/gaia-research | `~/arbor-wt/research` | `research/arbor-i-campaign-20261203` | `origin/main` 6c08f56 |
| gaia-research/skill-heaven | `~/arbor-wt/heaven` | `feat/arbor-i-consumer-lane-steering` | `origin/main` 2d8530f |

Not ours, never touched: `~/gaia-skill-tree` (main checkout, another session), `~/nov-wt/*`
(November closeout agent, account `main`), `~/skill-heaven-wt/*`. The closeout integration PR is
gaia-skill-tree#2556 (`dev/november-2026-meta` → `main`), open; this campaign is based on
`origin/main`, not on it.

Local scratch (not committed): `~/arbor-wt/state/` (scout digests, cached issue JSON, lead notes),
`~/arbor-wt/tmp/` (disposable), `~/arbor-wt/lab-runs/` (trial workspaces).

## Evidence class ruling for this campaign (lead, 01:25)

A probe showed no clean remote sandbox is available tonight: every trial is a run on a configured
workstation. Under ratified invariant B5 that is **smoke evidence and must say so**, however well
controlled. RFC gaia-research#347 (four evidence axes) is open and not ratified; its axes may be
attached as descriptive labels only, marked as proposed. No result from tonight is represented as a
B5-clean benchmark result.

## Autoresume (verified 01:37)

The existing mechanism is Claude Code's built-in automatic continue: `autoContinueAtUsageLimit: true`
is already set in the founder's user settings (`~/.cswap/favor/settings.json` line 222). The lead
changed no setting. When the five-hour window is exhausted the session waits and continues after the
reset (about 06:09). **One resume only:** when the first automatic continue happens, write
`AUTORESUME: CONSUMED <time>` in the status log below. If this file already says CONSUMED and the
session is continued again after another limit, do no new work: finish the final packet only.

## Quota plan (measured 01:34: five-hour window 18% after the scouting wave; seven-day 63%)

The scouting wave cost about 12 points of the five-hour window. Remaining budget to 06:09 is split:
build wave about 20 points, Haiku trial matrix about 30, ledger/consumer/pipeline workers about 15,
lead about 15. Sonnet replication runs after the 06:09 reset. Check `cswap` (read-only listing)
before each wave and write the reading into the status log.

## Program (fixed 01:45; details in gaia-research `experiments/arbor-i-campaign/`)

Six targeted loops on claims already in the ledger, all single-turn headless Claude Code with our own
no-skill placebo: vbc-verify, debug-rootcause, debug-norepro, plan-stop, plan-fault, design-gate.
Three existing edges or claims of each facet are covered; two new edge declarations (`duplicates`)
are drafted before their pair arms run. Skill bytes are the registry baseline commits
(`obra/superpowers@22f0b463`, `mattpocock/skills@4ae2317d`), fetched once into `~/arbor-wt/upstream/`
and hash-checked. Harness: gaia-research `scripts/arbor-lab/` (contract in
`~/arbor-wt/state/lead/lab-contract.md`).

## Status log (newest first)

- 01:47 Program and common pre-registration written and committed in gaia-research before any run.
- 01:40 Build wave launched (workflow `arbor-i-build-wave`, run `wf_62febaca-686`): harness lane
  (Sonnet) and three instrument lanes (Opus), each built, audited by a fresh Opus agent, repaired.
- 01:34 Scouting wave complete: nine digests in `~/arbor-wt/state/digests/`. No clean remote sandbox
  exists tonight, so all trials are workstation smoke evidence (B5).

- 01:26 Understand wave running (9 read-only scouts). Candidacy framework drafted by the lead.
- 01:15 Worktrees created. Disk 5.5 GiB free. Usage: 5h window 3% (resets about 06:13), 7-day 62%.
- 01:13 Campaign start. Bootstrapped `/gaia-orchestrator`, agent playbook, Fable 5.2 profile.

## Candidate queue, experiments, receipts, reviews

To be filled as the program is fixed (see `PROGRAM.md` in the research campaign folder).

## Next actions

1. When the build wave returns: read audit and repair results, write the six `protocol.json` files,
   run `lab-preflight`, `lab-freeze`, commit and push (pre-registration), then `lab-calibrate`.
2. Wave 2 workers as slots free (max four agents at once): analysis and receipt emission for the
   harness; new edge declarations (must be committed before pair arms run); Tree CLI `gaia dev arbor
   lint` and `status`; research pipeline skills; Tree ledger playbooks; Heaven lane-steering test.
3. Haiku matrix in the background (`lab-run`, concurrency 3), then Sonnet replication after 06:09.
4. After results: methodology review, receipts, interpretation drafts, stamp-ward worksheets,
   founder review HTML. Open draft PRs early in all three repos.
