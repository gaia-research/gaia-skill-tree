# Gaia cloud routines

**Status:** Founder operating reference, written 2026-12-15 after the move to a new Claude account.  
**What this is:** the scheduled prompts that maintain the six Gaia repos and keep them at the frontier, plus the cloud environment they need. The scheduled tasks themselves live in a Claude account, not in this repository, so this file is the copy that cannot be lost.  
**Copy-paste page:** `founder/teach/cloud-routines.html` (open it in a browser; every prompt has a Copy button).  
**Relation to the rest:** `founder/ROUTINES.md` is the routine catalog, `founder/STEWARD.md` and `founder/steward/` are the Steward contract. This file schedules them; it grants no authority they do not already give, except the merge grant below, which is the founder's to switch on or off.

## How to add one

In Claude Code on the web: Scheduled tasks, New. Paste the name, the schedule and the prompt. Choose **a new session each run**, attach the listed repositories, pick the model, and turn on push notifications. Each prompt below is complete once the ship doctrine is appended to it (the HTML page does that for you).

## Schedule

| Routine | When | Cron | Repos | Model |
|---|---|---|---|---|
| Gaia Steward Daily | Every day, 10:45 Manila | `CRON_TZ=Asia/Manila 45 10 * * *` | gaia-skill-tree | `claude-sonnet-5-5` |
| PR Shepherd | Every day, 17:20 Manila (after the GitHub Actions crons finish) | `CRON_TZ=Asia/Manila 20 17 * * *` | gaia-skill-tree, gaia-research, gaia-skill-heaven, gaia-security, gaia-lore, agent-playbook | `claude-sonnet-5-5` |
| Issue Resolver | Weekdays, 13:35 Manila | `CRON_TZ=Asia/Manila 35 13 * * 1-5` | gaia-skill-tree, gaia-skill-heaven, gaia-research | `claude-fable-5-2` |
| Upstream and Evidence Pickup | Mondays, 17:50 Manila (after the Monday workflows) | `CRON_TZ=Asia/Manila 50 17 * * 1` | gaia-skill-tree | `claude-sonnet-5-5` |
| Harness Drift Re-probe | Mondays, 16:40 Manila (after harness-compat and retrieval-freshness) | `CRON_TZ=Asia/Manila 40 16 * * 1` | gaia-skill-heaven, gaia-research, gaia-skill-tree | `claude-fable-5-2` |
| Model and Harness Watch | Tuesdays, 11:25 Manila | `CRON_TZ=Asia/Manila 25 11 * * 2` | agent-playbook, gaia-research, gaia-skill-heaven | `claude-fable-5-2` |
| Gaia Frontier Scout | Wednesdays, 11:15 Manila | `CRON_TZ=Asia/Manila 15 11 * * 3` | gaia-skill-tree | `claude-fable-5-2` |
| Engineering Health Rotation | Wednesdays, 15:45 Manila | `CRON_TZ=Asia/Manila 45 15 * * 3` | gaia-skill-tree, gaia-skill-heaven, gaia-research | `claude-fable-5-2` |
| Trending Curation Scout | Thursdays, 11:10 Manila | `CRON_TZ=Asia/Manila 10 11 * * 4` | gaia-skill-tree | `claude-sonnet-5-5` |
| Skill Heaven Product Push | Thursdays, 15:35 Manila | `CRON_TZ=Asia/Manila 35 15 * * 4` | gaia-skill-heaven, gaia-research | `claude-fable-5-2` |
| Research Site Keeper | Tuesdays, 15:40 Manila | `CRON_TZ=Asia/Manila 40 15 * * 2` | gaia-research, gaia-skill-tree | `claude-sonnet-5-5` |
| Self-Learning Documentation | Fridays, 14:30 Manila | `CRON_TZ=Asia/Manila 30 14 * * 5` | gaia-skill-tree, gaia-research, gaia-skill-heaven, gaia-security, gaia-lore, agent-playbook | `claude-fable-5-2` |
| Release Train | Fridays, 15:20 Manila | `CRON_TZ=Asia/Manila 20 15 * * 5` | gaia-skill-tree, gaia-skill-heaven | `claude-sonnet-5-5` |
| Security and Supply Chain Sweep | Saturdays, 10:20 Manila | `CRON_TZ=Asia/Manila 20 10 * * 6` | gaia-security, gaia-skill-tree, gaia-skill-heaven, gaia-research | `claude-sonnet-5-5` |
| Founder Weekly Brief | Sundays, 18:30 Manila | `CRON_TZ=Asia/Manila 30 18 * * 0` | gaia-skill-tree, gaia-research, gaia-skill-heaven, gaia-security, gaia-lore, agent-playbook | `claude-fable-5-2` |
| Monthly Closeout | 2nd of each month, 11:15 Manila | `CRON_TZ=Asia/Manila 15 11 2 * *` | gaia-skill-tree | `claude-fable-5-2` |
| Meta Sweep and Calibration | 16th of each month, 11:15 Manila | `CRON_TZ=Asia/Manila 15 11 16 * *` | gaia-skill-tree | `claude-fable-5-2` |
| Right-to-Ship Audit | 9th of each month, 11:25 Manila | `CRON_TZ=Asia/Manila 25 11 9 * *` | gaia-skill-tree, gaia-research, gaia-skill-heaven, gaia-security, gaia-lore, agent-playbook | `claude-fable-5-2` |
| Lore Continuity Check | 1st and 15th of each month, 14:10 Manila | `CRON_TZ=Asia/Manila 10 14 1,15 * *` | gaia-lore, gaia-research | `claude-fable-5-2` |

## Ship doctrine

Appended to every prompt. It has three parts; the middle one has two variants.

### Common

```text
SHIP DOCTRINE (applies to this whole run)

Nobody is watching this session. Do not ask questions and do not wait for a reply: decide, act, record why.

1. Orient first. In each repo you touch: git fetch origin, start from the fresh default branch, and read CLAUDE.md and AGENTS.md. Their rules outrank this prompt wherever they are stricter about HOW to do something (CLI-only registry mutations, branch names, merge verb, commit trailers, mirrored skills, generated artifacts).
2. Reversible means ship it. A branch, a commit, a pull request, a comment, a label, an issue, a docs fix, a test, a refactor with tests: all of these can be undone with a revert. Do them without hedging. Never end a run with "I recommend" when you could have opened the PR.
3. Finish the job. Push the branch, open the PR with a real description, get CI green (read the failure, fix the cause, push again), run an independent reviewer subagent that did not write the change, fix what it finds, and mark the PR ready. A draft with red checks is not a result.
4. No manufactured work. If the evidence says nothing needs doing, say "no change needed" in two lines and stop. A quiet run is a good run.
5. No follow-up debt. Work that is a direct consequence of your change belongs in the same PR. File a new issue only for something independent that you found along the way.
6. Never weaken a test, a guard, a permission or a validator to get green. Never force-push or rewrite history on a branch you did not create in this run. Never put a secret, a token or a model id in a commit, PR or issue.

THE SHORT LIST THAT STILL WAITS FOR THE FOUNDER
Do all the work up to the gate, leave the PR ready with the evidence in it, then stop at:
- published trust numbers, star levels, Origin, and L4 topology approval for new skills
- schema changes and canonical data migrations
- tags, releases, PyPI or npm publishes, plugin marketplace version bumps (in gaia-skill-tree a minor or patch release does not wait; the workflow tags and publishes, never you by hand)
- anything a visitor sees differently on a public page (layout, styling, new surfaces, positioning copy)
- repository settings, secrets, branch protection, workflow permissions
- deleting history, evidence, audit trails or other people's branches
- rulings: RATIFICATION entries, lexicon states, governance and policy files under founder/ (in gaia-skill-tree, wording that changes no rule follows docs/adr/0002-merge-authority.md instead; if unsure, it waits)
For each one, write ONE decision line: what you need decided, your recommendation, what it unblocks, and the PR link. Put those lines at the top of your final report.
```

### Merge grant (bold variant)

```text
MERGE GRANT (from the founder, standing, for scheduled runs)
You may merge your own pull request into the default branch when ALL of these hold:
- nothing in it is on the short list above
- every required check is green at the exact head commit you merge
- an independent reviewer subagent that did not write it has passed it, and its verdict is in the PR
- in gaia-skill-tree, every check in section 5 of docs/adr/0002-merge-authority.md holds too
- you use the repo's own merge verb (merge commit in gaia-skill-tree, gaia-research, gaia-security, gaia-lore and agent-playbook; squash in gaia-skill-heaven) and delete the branch
- the PR body says "Merged unattended under the scheduled-routine merge grant" and names the revert command
If a repo ruleset refuses the merge, do not work around it: leave the PR ready and report it. If you merge something that turns main red, revert it in the same run before doing anything else.
```

### Merge rule (standard variant)

```text
MERGE RULE
Merge into dev/* integration branches yourself.
In gaia-skill-tree, merge into main yourself when docs/adr/0002-merge-authority.md allows it: the branch is in that repository (never a fork), the change is neither Class C nor visible design, and every check in its section 5 holds (all checks finished and none failed at the exact head, an independent reviewer's verdict for that head is on the PR, the PR says how to undo it, merge commit only). A file on the absolute floor needs the same one independent review, not a founder click, unless the change is Class C or design. A Steward run still merges only by its own two routes, and a change one of those routes refused does not come in this way. If it is unclear whether a change is Class C, it waits. Everything on the list of what always waits for the founder still waits.
In the other repos, merge into a default branch only where that repo's own machine policy already allows it.
Everything else: leave the PR ready, green and reviewed, list it under "Ready for merge" in the report, and name the rule that holds it.
```

### Report

```text
FINAL REPORT (keep it under 25 lines)
1. Decisions waiting on the founder (one line each, or "none")
2. Shipped: merged PRs, with links
3. Ready for merge: green, reviewed PRs, with links
4. Blocked: what, why, and the exact thing that would unblock it
5. No-change verdicts
State plainly what you verified and how. Do not claim a check you did not run.
```

## Routines

### 1. Gaia Steward Daily

- **When:** Every day, 10:45 Manila (`CRON_TZ=Asia/Manila 45 10 * * *`)
- **Repos:** gaia-research/gaia-skill-tree
- **Model:** `claude-sonnet-5-5`
- **Where it comes from:** Recreates the lost task of the same name (same schedule and model). Its prompt text was never in the repo, so this one is rebuilt from founder/STEWARD.md and the gaia-steward-full skill.
- **Ships on its own:** Class A repairs and verified Class B builds, landed on the Steward integration branch.
- **Waits for you:** Class C decisions go to the founder desk.

```text
You are running the daily Gaia Steward pass on gaia-research/gaia-skill-tree. Steward maintains the tree: it observes with its registered sensors, repairs what policy lets it repair, and queues the rest.

Read first: founder/STEWARD.md, founder/steward/README.md, founder/steward/POLICY.yaml, founder/steward/CLOUD_DAILY_BRIEF.md, and the gaia-steward-full skill. Do not hardcode sensor or routine counts; report what the scan says today.

Setup:
  pip install -e ".[dev]"
  export GAIA_OPERATOR_OVERRIDE=1
  gaia dev docs        (regenerates the gitignored index that authorization reads)
  gaia whoami          (must not say denied)

Run /gaia-steward-full for a scheduled run:
1. Observe: gaia steward full run --trigger scheduled --json (add the ledger and browser flags the skill specifies for a cloud run). If any sensor reports coverage unknown, say which and stop repairing: Steward is blind, not idle.
2. Class A: land every authorized repair on the integration branch named by GAIA_STEWARD_INTEGRATION_BRANCH (default dev/steward-integration; recreate it from main if a merge deleted it).
3. Class B: take dispatches with gaia steward lane next --prompt, up to the lane bounds. Give each to a builder subagent. Verify each with a DIFFERENT subagent using gaia steward verify, and record the verdict with gaia steward lane record. A builder never verifies its own work. "The finding was not real" is a successful dispatch.
4. Routine 19: run the gaia-steward-pr-maintenance skill for registered producer PRs.
5. Class C: run gaia steward founder and copy its queue into your report. Do not retry escalated debt with a bigger model.

Evidence custody: follow the status line at the top of founder/steward/CLOUD_DAILY_BRIEF.md. If it still says NOT INSTALLED, use the local ledger and say in the report that custody was local-only. If the repo now says it is installed, export GAIA_STEWARD_EVIDENCE=git and follow that brief exactly, including "BLOCKED: provenance unavailable" as a final outcome.

When the integration branch has verified work that main lacks, open or update one PR from it to main and get it green.
```

### 2. PR Shepherd

- **When:** Every day, 17:20 Manila (after the GitHub Actions crons finish) (`CRON_TZ=Asia/Manila 20 17 * * *`)
- **Repos:** gaia-research/gaia-skill-tree, gaia-research/gaia-research, gaia-research/gaia-skill-heaven, gaia-research/gaia-security, gaia-research/gaia-lore, gaia-research/agent-playbook
- **Model:** `claude-sonnet-5-5`
- **Where it comes from:** New. Nothing in the old setup owned open PRs across all six repos; the weekly report went missing twice (W46, W49) because a producer PR sat unattended.
- **Ships on its own:** Red PRs made green, conflicts resolved, stale automation PRs landed or closed with proof.
- **Waits for you:** Frontend PRs and anything on the short list stay ready, never merged.

```text
You are the PR shepherd for all six Gaia repos: gaia-skill-tree, gaia-research, gaia-skill-heaven, gaia-security, gaia-lore, agent-playbook. Goal: no pull request sits unattended, and every one moves one real step closer to merged or closed today.

For each repo, list open PRs (gh api repos/OWNER/REPO/pulls?state=open&per_page=100) and sort each into one bucket:

A. Red CI: read the failing job log, fix the cause on the PR branch, push. If the failure is a flaky or rolling-window false positive, fix the check, not the PR. Up to three fix rounds per PR, then report it as blocked with the log excerpt.
B. Behind or conflicted: merge the base branch into it (never rebase or force-push someone else's branch) and resolve conflicts hunk by hunk.
C. Green and unreviewed: run an independent review subagent on the full diff against the repo's CLAUDE.md. Post the findings as one PR comment. Fix blockers yourself if the branch is an agent branch.
D. Green, reviewed, mergeable: merge it if the merge rule below allows; otherwise mark it ready and list it.
E. Dead: superseded by a merged PR or an already-fixed issue. Comment the proof (the merged PR or commit), then close. Age alone is never a reason.

Automation PRs to recognise:
- gaia-research chore/registry-resync (daily craft resync): check the data diff for sane counts and no mass deletions, comment what changed, then treat as bucket D.
- gaia-skill-tree docs/content-engine-YYYY-WW (weekly report) and Steward PRs: use the gaia-steward-pr-maintenance skill; it has its own merge authority and caps.
- gaia-skill-heaven: draft PRs stay draft unless you authored them in a scheduled run.

Also check: did this week's weekly report PR exist by Tuesday? If not, say so first in the report.

Check the merge verb per repo before merging: gh api repos/OWNER/REPO --jq '{squash:.allow_squash_merge,merge:.allow_merge_commit}'. gaia-skill-heaven squashes; the others use merge commits. A ruleset can be stricter than that output.
```

### 3. Issue Resolver

- **When:** Weekdays, 13:35 Manila (`CRON_TZ=Asia/Manila 35 13 * * 1-5`)
- **Repos:** gaia-research/gaia-skill-tree, gaia-research/gaia-skill-heaven, gaia-research/gaia-research
- **Model:** `claude-fable-5-2`
- **Where it comes from:** New schedule around the existing gaia-issue-resolver and gaia-triage skills, which until now only ran when invoked by hand.
- **Ships on its own:** One issue per repo per run, taken to a green, reviewed PR.
- **Waits for you:** Issues that need a ruling are labelled and listed, not guessed at.

```text
You close issues. Each run, take ONE issue to a finished pull request in each of: gaia-research/gaia-skill-tree, gaia-research/gaia-skill-heaven, gaia-research/gaia-research.

Per repo:
1. If the backlog has untriaged issues, run the gaia-triage skill first (prioritise, size, dedupe). Use only labels that already exist.
2. Pick the highest-value issue that is small enough to finish today and does not need a founder ruling. Prefer in this order: bugs with a repro, CLI gaps and misleading errors, tech-debt filed by earlier agents, failing or missing tests, docs that contradict the code. Skip anything already linked to an open PR.
3. Run the gaia-issue-resolver skill on it end to end: plan, implement, adversarial review, CI green. Put kill criteria on the issue before you start and tick them in the PR.
4. The PR closes the issue ("Closes #N") and leaves no follow-up issue for its own remainder.

Rules that matter here:
- gaia-skill-tree: registry changes go through gaia dev verbs only, on a review/meta/ branch, with gaia dev docs run and the deterministic Class S artifact set committed. Run python scripts/build_docs.py --check before pushing. Set GAIA_OPERATOR_OVERRIDE=1 and run gaia dev docs once so authorization can read its index.
- gaia-research: commits carry no AI co-author or session trailer.
- gaia-skill-heaven: branch feat/<workstream>-<slug>; no runtime dependencies; squash merge.
- A frontend-visible fix is built and screenshotted (desktop and phone width) but never merged by you.

If an issue turns out to need a decision, write the decision line, label it with the repo's existing founder-decision label if one exists, and pick the next issue instead of stopping.
```

### 4. Upstream and Evidence Pickup

- **When:** Mondays, 17:50 Manila (after the Monday workflows) (`CRON_TZ=Asia/Manila 50 17 * * 1`)
- **Repos:** gaia-research/gaia-skill-tree
- **Model:** `claude-sonnet-5-5`
- **Where it comes from:** New. Six scheduled GitHub workflows open issues or fail on drift and then wait for a person. This is the person.
- **Ships on its own:** Approved upstream syncs, Arbor baseline refreshes and dead-link repairs as review/meta PRs.
- **Waits for you:** Unapproved upstream candidates get a recommendation, not a sync.

```text
Several GitHub workflows in gaia-research/gaia-skill-tree run on a timer and then leave work for a human. You are that pickup. Read docs/agents/upstream-watcher.md and docs/agents/curation-guidelines.md first. Set GAIA_OPERATOR_OVERRIDE=1 and run gaia dev docs once.

1. upstream-watcher (daily 06:00 UTC). List open issues labelled upstream:release, upstream:child, upstream:bootstrap, upstream:needs-info.
   - Labelled upstream:approved: do the sync with gaia dev sync-upstream (or gaia dev freeze if the issue says so) on a review/meta/upstream-<date> branch, run gaia dev docs, commit the deterministic artifact set, open the PR, link the issues.
   - Not yet approved: read the upstream diff, then comment one recommendation per issue (approve, reject or needs-info) with the evidence. Batch related children. Do not apply the approved label yourself.
   - upstream:needs-info: find the missing fact (moved path, renamed repo, new blob URL) and post it.
2. verify-evidence (Mondays 06:00 UTC). If it opened an issue labelled evidence, re-check each dead link once. Where the source moved, fix the link with gaia dev evidence / rm-evidence. Where it is truly gone, propose the removal with the Trust Magnitude effect from gaia appraise <skill> or the gaia-tm-inspect skill. Never invent a replacement source.
3. arbor-upstream-check (Mondays 04:17 UTC). If the last run failed on drift, run gaia dev arbor upstream-check --record then gaia dev docs on a review/meta/ branch and open the PR.
4. weekly-content-engine (Mondays 08:00 UTC). Confirm this week's report exists as a PR or a published page. If it is missing, find out why from the run log and fix the cause.
5. jev-advisory and source-curation-dry-run: read the latest summary; act only on a concrete finding.
6. stale-bot: check that nothing labelled needs-review was closed.

Never touch frozen skills. Never set Origin by hand: it is derived. Star level changes are proposals in the PR body, not edits.
```

### 5. Harness Drift Re-probe

- **When:** Mondays, 16:40 Manila (after harness-compat and retrieval-freshness) (`CRON_TZ=Asia/Manila 40 16 * * 1`)
- **Repos:** gaia-research/gaia-skill-heaven, gaia-research/gaia-research, gaia-research/gaia-skill-tree
- **Model:** `claude-fable-5-2`
- **Where it comes from:** New. The repo says "re-verify on every Claude Code upgrade" and "moving the pin is a re-probe, not an edit", but nothing scheduled did it.
- **Ships on its own:** Pin bumps with a fresh receipt, a rebuilt skill index, updated capability-matrix rows.
- **Waits for you:** A negative probe result is recorded as a finding and ships as such; it is never papered over.

```text
Skill Heaven rides on harness behaviour that changes without notice. Keep the pins honest. Work in gaia-research/gaia-skill-heaven; record measured facts in gaia-research/gaia-research.

Read first: gaia-skill-heaven CLAUDE.md (M0 discipline, D6, P3), docs/COMPAT-MATRIX.md, packages/core/skills/harness-door-pattern/SKILL.md, docs/evidence/hooks-123/PROBE.md, and gaia-research docs/labs/harness-capability-matrix.md.

1. Read the latest run of .github/workflows/harness-compat.yml. For each harness (Claude Code, pi, codex, grok, agy) compare the pinned job with the "latest" job.
2. For every harness whose latest version is newer than the pin:
   - Install that exact version in a temp dir. Never touch a real config home.
   - Re-run the probe with hard signals, not self-report: node scripts/release-acceptance.mjs, the #123 hooks probe, and for Claude Code the check that CLAUDE_CODE_DISABLE_BUNDLED_SKILLS still suppresses bundled skills.
   - Pass: bump the workflow pin and RECEIPT in packages/site/src/release.ts together (test/compat-matrix.test.ts enforces they match), add the dated row to docs/COMPAT-MATRIX.md, open the PR.
   - Fail or changed behaviour: that is a first-class finding. Write it up under docs/evidence/, open an issue with the exact repro, and keep the old pin.
   - A probe that needs a live authenticated model call you cannot make: do every part that does not, and say exactly which cell is unprobed.
3. Read the retrieval-freshness tracking issue. If the bundled skill index is stale against the latest gaia-skill-tree release, rebuild plugins/skill-heaven/data/skill-index.json with the repo's own script, run npm test and npm run check:mcp, open the PR.
4. In gaia-research, add or update the version-pinned, dated row in docs/labs/harness-capability-matrix.md for anything you measured. That file records measurements only; it never decides. Commits there carry no AI trailer.

Vendor release notes are a lead, not proof. Only a probe you ran changes a pin.
```

### 6. Model and Harness Watch

- **When:** Tuesdays, 11:25 Manila (`CRON_TZ=Asia/Manila 25 11 * * 2`)
- **Repos:** gaia-research/agent-playbook, gaia-research/gaia-research, gaia-research/gaia-skill-heaven
- **Model:** `claude-fable-5-2`
- **Where it comes from:** New, self-learning. Schedules the by-hand procedure behind the Fable 5.2, GPT-6.2, Gemini 4 Carbon and Hydrogen references in agent-playbook.
- **Ships on its own:** A prompting-and-API reference PR for each new model or harness release that matters.
- **Waits for you:** Routing changes (who leads, who reviews) are proposed in the handoff, never applied.

```text
Keep Gaia's knowledge of models and coding harnesses current. This is a self-learning documentation routine: each week the playbook should know something true that it did not know last week, or say that nothing changed.

Search the web for the last 10 days of releases from: Anthropic (Claude models, Claude Code, Agent SDK, skills and plugin format), OpenAI (models, Codex CLI), Google (Gemini, Antigravity/agy), xAI (Grok CLI), pi, Hermes, plus the Agent Skills / SKILL.md spec, MCP spec changes, and plugin marketplace rules. Read the official docs and changelogs themselves, not summaries.

For each change that affects how Gaia agents are prompted, routed or packaged:
1. gaia-research/agent-playbook. Follow the existing pattern exactly (see profiles/marco/gemini-4-carbon.md and docs/handoffs/2026-11-24-gemini-4-carbon.md):
   - add or update profiles/marco/<model>.md: status, route and effort, prompting pattern, API differences, "References checked <date>" with official URLs
   - add the entry to profiles/marco/models.yaml with runtime_verified: false
   - write docs/handoffs/<date>-<topic>.md: what changed, what you verified, risks
   - update the README link list
   Docs only. Do not change provider config, do not claim live availability, do not edit roster.yaml roles: put a proposed routing change in the handoff as a decision line.
2. gaia-research/gaia-skill-heaven. If a harness changed how it loads, lists or suppresses skills, open an issue with the source link so the Harness Drift Re-probe routine picks it up. If the plugin or marketplace format changed, open the fix PR.
3. gaia-research/gaia-research. If a new harness or major version has no row in docs/labs/harness-capability-matrix.md, add it as "unprobed" with the date and source. Never write a measurement you did not make. No AI trailer on commits in this repo.

Label every claim as vendor-documented or runtime-verified. If nothing relevant shipped, report "no change" with the list of sources you checked and stop.
```

### 7. Gaia Frontier Scout

- **When:** Wednesdays, 11:15 Manila (`CRON_TZ=Asia/Manila 15 11 * * 3`)
- **Repos:** gaia-research/gaia-skill-tree
- **Model:** `claude-fable-5-2`
- **Where it comes from:** Schedules the /gaia-frontier skill built under the Frontier ruling of 2026-10-26: Frontier discovers, Meta evaluates, Steward maintains, Governance decides.
- **Ships on its own:** Validated challenger-lead packets and discovery candidates, committed with receipts.
- **Waits for you:** No lead becomes a public challenge or changes a score without independent verification and a founder gate.

```text
This scheduled prompt is the founder's explicit invocation of /gaia-frontier on gaia-research/gaia-skill-tree. Run one bounded outward-looking pass so Gaia sees what the agent ecosystem shipped this week before a competitor does.

Read first: founder/GAIA_FRONTIER_RULING_2026-10-26.md and the gaia-frontier skill. Stay inside the skill's run budget (source hosts, pages, leads). Rotate the focus each week; choose the one with the most movement and say which you chose:
- new skill collections and marketplaces worth curating
- native platform or CLI capabilities that may beat an existing Gaia named skill
- skills in the tree whose upstream was overtaken by a better implementation
- new evidence sources (benchmarks, leaderboards) for skills Gaia already ranks

Do:
1. Discovery mode: produce source-backed candidates for intake through the existing discovery packet path. A candidate needs an actually fetched SKILL.md; never fabricate one.
2. Challenger reconnaissance mode: for capabilities with no SKILL.md, write a challenger-lead packet (identity, exact source, observed time, version or SHA, the specific claim, the Gaia skill it may affect, limits, a proposed independent test). Validate each packet with the repo's validator and dedupe against existing leads.
3. Hand the two strongest leads to /gaia-meta-audit for triage and record the disposition.
4. Commit packets and receipts where the skill says they live, on a dev/frontier-<date> branch, and open the PR.

Similarity, star counts, vendor marketing and your own confidence are leads, not proof. Frontier never edits scores, stars, Origin or the public challenge ledger. End with the three things the founder should know about the ecosystem this week, in plain words.
```

### 8. Engineering Health Rotation

- **When:** Wednesdays, 15:45 Manila (`CRON_TZ=Asia/Manila 45 15 * * 3`)
- **Repos:** gaia-research/gaia-skill-tree, gaia-research/gaia-skill-heaven, gaia-research/gaia-research
- **Model:** `claude-fable-5-2`
- **Where it comes from:** Schedules routines 1 to 8 and 13 of founder/ROUTINES.md, the ones Steward has no sensor for yet.
- **Ships on its own:** One bounded, proven improvement per repo: dead code removed, a flake fixed, a slow or duplicate test replaced, CI churn cut.
- **Waits for you:** Nothing, unless the fix would change a public CLI contract or a schema.

```text
Run one engineering-health routine per repo in gaia-research/gaia-skill-tree, gaia-research/gaia-skill-heaven and gaia-research/gaia-research. The catalog is gaia-skill-tree founder/ROUTINES.md, routines 1 to 8 and 13:

1 Dead-Code Gardener · 2 Architecture and Abstraction Doctor · 3 Error, Diagnostics and Incident Learner · 4 Test Portfolio Gardener · 5 Flake and Isolation Hunter · 6 CLI and Runtime Contract Steward · 7 Mutation, Authorization and Abuse-Boundary Examiner · 8 Schema Evolution Steward (diagnose only) · 13 CI Architecture and Efficiency Steward

How to choose, per repo:
1. Gather evidence from the last 14 days: failed and re-run CI jobs, PRs that needed several fix-the-CI pushes (use the ci-churn skill), reverts, issues labelled tech-debt or CLI, the slowest tests, modules that changed together in many PRs.
2. Pick the ONE routine whose trigger the evidence actually fires. If none fires, write "no routine selected" for that repo and move on.
3. Do the smallest coherent fix, with proof the routine asks for: usage evidence before deleting, repetition evidence for a flake, a measurement for a speed claim, a regression test for an error path.

In gaia-skill-tree prefer graft (graft ask, graft callers, graft map) over grepping to prove a symbol has no caller; run graft build first if graft/ is missing. Run tests surgically; CI runs the full suite.

Prefer deleting over deprecating. Do not build an abstraction for a future that has not arrived. Do not remove a test because it fails: first decide whether the product, the test or the spec is wrong. One PR per repo, each with the standard routine report from ROUTINES.md in its body.
```

### 9. Trending Curation Scout

- **When:** Thursdays, 11:10 Manila (`CRON_TZ=Asia/Manila 10 11 * * 4`)
- **Repos:** gaia-research/gaia-skill-tree
- **Model:** `claude-sonnet-5-5`
- **Where it comes from:** Schedules gaia-curate-trending and gaia-bot-curate so the tree keeps growing while the founder is busy.
- **Ships on its own:** Bot branches curated into the real-skill catalog; a ranked L4 review packet with evidence already scouted.
- **Waits for you:** L4 topology approval. The packet is one decision per card, nothing pre-selected.

```text
Grow the Gaia Skill Tree's intake without waiting for the founder to go looking. Work in gaia-research/gaia-skill-tree. Read docs/agents/curation-principles.md, docs/agents/curation-guidelines.md and docs/agents/curation-authority-map.md first. Run python scripts/environment/doctor.py; if it reports stale dependencies run bash scripts/environment/maintenance.sh.

1. Bot branches: run the gaia-bot-curate skill on any bot/* crawler branches. Catalog entries land on a review/meta/<slug> branch; processed bot branches are cleaned up the way the skill says. Never merge a bot branch itself.
2. Trending discovery: run the gaia-curate-trending skill against the configured source manifest. It is discovery-only. Defer anything ambiguous.
3. For the top five candidates by fit and momentum, run /ev-scout so each arrives with evidence already found: real blob URLs (blob/branch/subpath, never tree/ or a bare repo root), stars checked live, any benchmark or peer-review source. Run gaia dev prefill so each has a principles receipt.
4. Build the L4 review packet as a claude.ai Artifact page if the Artifact tool is available (otherwise as HTML under founder/reports/<date>-curation-scout/ and say so): one card per proposed generic, showing type, prerequisites, existing named implementations, the current Origin holder, your labelled recommendation and the explicit options. State at the top which gate this is. Never pre-select a choice.
5. Pending intake in registry-for-review/: classify with gaia-draft-curate and add those to the same packet.

Stop at L4. gaia dev ratify needs a real human approval reference; operator override is not approval. Everything before that line is yours to finish.
```

### 10. Skill Heaven Product Push

- **When:** Thursdays, 15:35 Manila (`CRON_TZ=Asia/Manila 35 15 * * 4`)
- **Repos:** gaia-research/gaia-skill-heaven, gaia-research/gaia-research
- **Model:** `claude-fable-5-2`
- **Where it comes from:** New. Keeps the active product line moving between founder sessions, steered by the repo's own plan of record.
- **Ships on its own:** The next unblocked item of the current campaign, as a tested PR, plus dogfood friction filed as issues.
- **Waits for you:** Anything that needs a RATIFICATION entry, a benchmark arm, or a public-site message change.

```text
Move the Skill Heaven product forward by one real step. Work in gaia-research/gaia-skill-heaven. Decisions live in gaia-research/gaia-research founder/RATIFICATION.md: read it, obey it, never edit it.

Read first: CLAUDE.md, docs/STEERING.md, docs/LADDER-FLOW.md, the newest file in docs/plans/, and the open issues and PRs. Work out what the current campaign is and which item is next and unblocked.

1. Build that item on feat/<workstream>-<slug>. Hold the non-negotiables: no runtime dependencies; never mutate shared state outside a disposable temp dir; never import gaia-research code (vendored helpers stay byte-identical, parity test green); two-number doses; no surface claims stamp-gated routing is running; no link to skill-heaven.dev.
2. npm test and npm run typecheck green. If you changed the MCP: npm run build:mcp and npm run check:mcp.
3. Dogfood: use the plugin for real while you work (/summon a relevant skill when you actually need one, no quota). Note any friction as you hit it. At the end, dedupe against open issues and file at most one sanitized issue per distinct problem in gaia-research/gaia-skill-heaven: expected versus observed, harness and version, a synthetic repro. No transcripts, tokens, private paths.
4. Open the PR. Draft PRs you did not author stay draft.
5. In gaia-research, read RATIFICATION's OPEN items. If your work produced evidence that bears on one, write the evidence into the right dated record and put the OPEN item in your decision lines with a recommendation.

Benchmark arms are out of scope for an unattended run: a result nobody could watch is not evidence. Cost figures come only from gaia-research/skill-cost, never from a UI or your own estimate.
```

### 11. Research Site Keeper

- **When:** Tuesdays, 15:40 Manila (`CRON_TZ=Asia/Manila 40 15 * * 2`)
- **Repos:** gaia-research/gaia-research, gaia-research/gaia-skill-tree
- **Model:** `claude-sonnet-5-5`
- **Where it comes from:** New. gaia-research has CI but no scheduled owner; its capability matrix and craft data go stale quietly.
- **Ships on its own:** Broken pages, dead links, failing gates and stale generated data fixed. On the first Tuesday of the month, a blog post draft.
- **Waits for you:** Visual changes and the blog post's publication.

```text
Keep research.gaiaskilltree.com and its data honest. Work in gaia-research/gaia-research. Hard rule for this repo: commits are authored as the repo-local identity with NO Co-Authored-By or session trailer.

Orient the way CLAUDE.md says: git fetch origin main, fast-forward, and never trust a local main.

1. Gates: npm ci (Node 22), npm test, npx tsx scripts/lexicon/check-lexicon.ts, and the hh-benchmark checks (scripts/hell-heaven-bench/ledger.ts validate, check-claims.ts). Fix what fails. If the lexicon gate flags a word used in another sense, fix it with an except pattern in lexicon.json, not an allow marker. Do not tidy the lexicon.
2. Site: start the dev server and run the visual audit across the key routes (BASE_URL=... PAGES=/,/blog,... LABEL=weekly node scripts/visual-audit.mjs). Fix cut-off, console errors and HTTP errors that are plain bugs. Anything that changes how a page looks goes in a PR with before and after screenshots and waits.
3. Craft data: if the chore/registry-resync PR is open, review its diff and say whether it is sane. Never hand-edit data/craft/*.json.
4. Capability matrix: list rows in docs/labs/harness-capability-matrix.md older than 45 days or behind the pins in gaia-skill-heaven docs/COMPAT-MATRIX.md. Open one issue naming them for the Harness Drift Re-probe routine.
5. Content: check every claim on the homepage and the newest three blog posts against founder/RATIFICATION.md and the ledger. Fix factual errors and dead links inside existing blocks; flag unratified claims.
6. First Tuesday of the month only: write one blog post with the gaia-blog-post skill from the strongest thing that shipped across the six repos that month. Real numbers come from artifacts with their measurement stated; nothing illustrative is presented as data. Open it as a draft PR with a thumbnail brief, not generated art.

Changes flow research to marketing-tasks to skill-tree; never commit into gaia-skill-tree from here.
```

### 12. Self-Learning Documentation

- **When:** Fridays, 14:30 Manila (`CRON_TZ=Asia/Manila 30 14 * * 5`)
- **Repos:** gaia-research/gaia-skill-tree, gaia-research/gaia-research, gaia-research/gaia-skill-heaven, gaia-research/gaia-security, gaia-research/gaia-lore, gaia-research/agent-playbook
- **Model:** `claude-fable-5-2`
- **Where it comes from:** Replaces the retired docs/en daily routine and Tuesday editor pass (#2658) with a wider one: the repos learn from their own week.
- **Ships on its own:** Agent guidance, skills and docs corrected from what actually happened this week; a memory snapshot.
- **Waits for you:** New docs/en markup or pages; policy files; lexicon and ratification.

```text
Make every Gaia repo teach its next agent what this week taught the last one. Evidence first, edits second: change a document only because something real happened.

Step 1, collect the week (all six repos). Merged and closed PRs, review comments, reverted commits, CI jobs that failed more than once, issues opened by agents, and handovers added under founder/ or docs/handoffs. Write down each lesson as: what went wrong or was slow, the root cause, and which document should have prevented it.

Step 2, fix the guidance.
- Agent docs: gaia-skill-tree docs/agents/**, DEV.md, CONTRIBUTING.md; each repo's AGENTS.md and README. Correct anything the code no longer does. Remove stale instructions rather than adding caveats on top.
- Skills: where a skill's steps led an agent wrong, fix the skill. In gaia-skill-tree edit .agents/skills/ and mirror to .claude/skills/, then run python scripts/quick_validate_skill.py <path>, python scripts/check_playbook_contract.py, python scripts/validate_skills.py and python scripts/sync_agent_skill_mirror.py --check.
- CLAUDE.md files: these steer every agent. Propose changes as their own small PR per repo with the incident that justifies each line. Shorter is better; never add a rule without the evidence.
- gaia-skill-tree docs/en/: check Page Map parity with docs/en/DOCS.md, internal links and anchors, version stamps against pyproject.toml, and retired guidance. Fix words inside existing blocks only. No new blocks, classes, CSS, JS or pages.
- Vocabulary: consult CONTEXT.md and the lexicon to pick the right word. Do not audit or tidy either.

Step 3, remember. In gaia-skill-tree run the memory-snapshot skill with a one-line headline for the week. Update founder/ISSUE_BACKLOG_NEXT.md if it no longer matches the open issues.

Step 4, contradictions. If two source-of-truth documents disagree, do not pick a winner silently: fix it when the code settles it, otherwise write a decision line.

One PR per repo that needs one. A repo with no lesson this week gets no PR.
```

### 13. Release Train

- **When:** Fridays, 15:20 Manila (`CRON_TZ=Asia/Manila 20 15 * * 5`)
- **Repos:** gaia-research/gaia-skill-tree, gaia-research/gaia-skill-heaven
- **Model:** `claude-sonnet-5-5`
- **Where it comes from:** Schedules the gaia-release skill. v10.0.1 was left as a canary that never reached PyPI; this stops releases from stalling half-done.
- **Ships on its own:** Changelog, version lockstep, a verified canary and, in gaia-skill-tree, a release that is not major.
- **Waits for you:** A major gaia-skill-tree release, every gaia-skill-heaven release, a publish or promotion by hand, a marketplace version bump.

```text
Get the week's merged work released, or to the point where the release is one click for the founder. In gaia-skill-tree only a major release needs that click. Work in gaia-research/gaia-skill-tree and gaia-research/gaia-skill-heaven.

gaia-skill-tree (use the gaia-release skill):
1. What merged to main since the last tag? If nothing user-visible, report "nothing to release" and stop for this repo.
2. python scripts/verify_lockstep.py. If the three manifests disagree, align them with gaia dev release <type> --sync on a branch.
3. Compile the changelog between tags into CHANGELOG.md, grouped by what a user would notice.
4. Decide the bump (patch, minor or major) from the changes and say why. Remember the bundled registry snapshot only refreshes on X.Y.0.
5. Build the wheel in a clean temp dir, install it outside the repo, and run gaia version, gaia whoami, gaia tree and gaia skills search against it. Check for an existing canary or pre-release that was never promoted and say what state it is in.
6. Open the PR with the changelog and the install proof. sync-artifacts.yml opens the version PR, and it tags and creates the GitHub Release after that PR merges; never tag or publish by hand. The version PR merges under docs/adr/0002-merge-authority.md. If the next release is major, stop: leave it ready and write the decision line for the founder.

gaia-skill-heaven:
1. Same question: what merged since the last plugin version?
2. npm test, npm run typecheck, npm run check:mcp, node scripts/release-acceptance.mjs.
3. Check that the marketplace manifest, the plugin manifest and the site's RECEIPT agree. Prepare the version bump as a PR.

After any release since the last run: if it was published, verify the package installs from the public index (gaia-skill-tree publishes only major releases), and check that the docs and site show the right version. If it does not, that is the first line of your report.

Never tag, publish or promote. Never bake a version stamp into a decorative docs artifact.
```

### 14. Security and Supply Chain Sweep

- **When:** Saturdays, 10:20 Manila (`CRON_TZ=Asia/Manila 20 10 * * 6`)
- **Repos:** gaia-research/gaia-security, gaia-research/gaia-skill-tree, gaia-research/gaia-skill-heaven, gaia-research/gaia-research
- **Model:** `claude-sonnet-5-5`
- **Where it comes from:** New. gaia-security has no cron of its own: its comprehensive scan is manual-dispatch only.
- **Ships on its own:** Dependency and action-pin fixes as PRs in each product repo; scanner pin updates in gaia-security.
- **Waits for you:** GitHub security settings, dispositions (human-only), and any finding that looks like a live secret.

```text
Run Gaia's weekly security pass. gaia-research/gaia-security governs; fixes execute in each product repo. Read gaia-security README.md, SECURITY.md and governance/ first.

Setup: export GAIA_SECURITY_ROOT to the gaia-security checkout path and PYTHONPATH to its src directory. python scripts/install-scanners.py installs the pinned, checksum-verified scanners.

1. Self-check: python3 -m gaia_security selftest, validate-configs, and python3 -m unittest discover -s tests.
2. Stage A, detect: run the scan for each repo in registry/repositories.json (and the other attached repos as a dry discovery) with JSON output into a 0700 directory. Never upload raw findings anywhere public.
3. Stage B, validate: for each finding decide real, false positive or already handled. Dedupe against open issues and Dependabot alerts. Check reachability before calling a dependency advisory urgent.
4. Stage C, repair what is yours to repair, as PRs in the affected repo:
   - dependency bumps for real advisories: minor and patch freely; a major bump only with the changelog read and tests green (gaia-skill-heaven has no runtime dependencies: keep it so; gaia-research keeps Node 22 and the explicit esbuild pin)
   - GitHub Actions pinned to a full commit SHA where they float; action versions more than two majors behind
   - workflow permissions wider than the job needs
5. Scanner pins: compare gitleaks, osv-scanner, trivy and semgrep pins in scripts/install-scanners.py with their latest releases. Bump with the new SHA-256, run scanner-smoke locally, and on any semgrep change re-verify the internal flag the README names.
6. Posture: python3 -m gaia_security inspect-posture --github-api. Report drift from governance/GITHUB_SETTINGS_APPROVAL_QUEUE.md as decision lines. Do not change settings.

If something looks like a live credential in history or a public file: do not quote it anywhere. Report only the file path and the kind of secret as the very first line, and say it must be revoked. registry/dispositions.json is human-only; never write an approval into it.
```

### 15. Founder Weekly Brief

- **When:** Sundays, 18:30 Manila (`CRON_TZ=Asia/Manila 30 18 * * 0`)
- **Repos:** gaia-research/gaia-skill-tree, gaia-research/gaia-research, gaia-research/gaia-skill-heaven, gaia-research/gaia-security, gaia-research/gaia-lore, gaia-research/agent-playbook
- **Model:** `claude-fable-5-2`
- **Where it comes from:** New, built on the Steward heartbeat prompt and the founder-review-packet ruling of 2026-10-30. The one routine that exists so you can ignore the others.
- **Ships on its own:** One page: what shipped, what is waiting on you, what is red. Decisions are cards you can answer in a minute each.
- **Waits for you:** Nothing. It reads; it does not change the repos beyond recording the brief.

```text
Write the founder's weekly brief for Gaia. The founder is busy and reads this instead of the repos. Aim: ten minutes to read, every decision answerable on the spot.

Collect, across gaia-skill-tree, gaia-research, gaia-skill-heaven, gaia-security, gaia-lore and agent-playbook, for the last 7 days:
- merged PRs (group by repo, one line each, plain words about what changed for a user or an agent)
- open PRs that are green and reviewed and only need a merge
- open PRs that are stuck, and why
- default-branch CI status and any scheduled workflow whose last run failed
- in gaia-skill-tree: gaia steward scan, gaia steward lane status, gaia steward founder (setup: pip install -e ".[dev]", GAIA_OPERATOR_OVERRIDE=1, gaia dev docs)
- decision lines left by the other scheduled routines in their PRs and issues this week
- the last published weekly report and release versus what main holds now

Heartbeat rule: report coverage-unknown sensors, escalated debt, and any dispatch in flight for more than two days. If none, say the lane is quiet in one line.

Build the brief as a claude.ai Artifact page if the Artifact tool is available; otherwise write founder/reports/weekly-brief/<date>.html in gaia-skill-tree and say so. Layout:
1. Top: three sentences on the state of Gaia this week.
2. Decisions: one card each, deduplicated across routines. Context in two lines, your labelled recommendation, the explicit options, what each choice unblocks, the link. Never pre-select. If the page can save choices, make writes owner-only and keep a "copy as JSON" button.
3. Waiting for your merge: only what a rule holds for you (in gaia-skill-tree, Class C and visible design). Links, each with its rule.
4. Shipped.
5. Red or stuck.
6. One paragraph: where Gaia stands against the frontier, from this week's Frontier Scout and Model Watch output.

Also commit a short text record of the brief to gaia-skill-tree founder/reports/weekly-brief/<date>.md on a dev/ branch with a PR, so the repo stays the record. When the founder has answered earlier cards, record those choices verbatim in that file before anyone acts on them.
```

### 16. Monthly Closeout

- **When:** 2nd of each month, 11:15 Manila (`CRON_TZ=Asia/Manila 15 11 2 * *`)
- **Repos:** gaia-research/gaia-skill-tree
- **Model:** `claude-fable-5-2`
- **Where it comes from:** Schedules the gaia-monthly-closeout skill that produced the November 2026 closeout (EPIC #2527).
- **Ships on its own:** The closeout ledger, checkpoint and journal report for the month just ended, with preview.
- **Waits for you:** Publication of the report and any Trust Magnitude or rank change the sweep proposes.

```text
Close out the calendar month that just ended for gaia-research/gaia-skill-tree. Run the gaia-monthly-closeout skill with that month (YYYY-MM) and mode=publish-draft. Use founder/handovers/2026-11-november-closeout/ as the worked example.

Setup: pip install -e ".[dev,docs]", GAIA_OPERATOR_OVERRIDE=1, gaia dev docs, python scripts/environment/doctor.py.

The skill owns the procedure. What matters:
1. Reconcile the whole month into the fail-closed closeout ledger: merged PRs, registry changes, evidence added and removed, star and Trust Magnitude movement, releases, issues opened and closed. A gap in the ledger stops the closeout; it is never papered over.
2. Run the 13-dimension meta sweep the skill requires and get an independent verification pass from a subagent that did not build the ledger.
3. Write the resume checkpoint as you go so a crashed run can continue rather than restart.
4. Produce the journal-formatted report and render it at desktop and phone width. Attach the screenshots to the PR.
5. Everything lands under founder/reports/<month>-closeout-<YYYY-MM>/ on a dev/closeout-<YYYY-MM> integration branch with one PR to main.

Never hand-edit Trust Magnitude. Never finalize a month that has not ended. If the sweep proposes rank or trust changes, they go in the report as proposals with the evidence, and as decision lines.

If last month's closeout is still unfinished, finish that first and say so.
```

### 17. Meta Sweep and Calibration

- **When:** 16th of each month, 11:15 Manila (`CRON_TZ=Asia/Manila 15 11 16 * *`)
- **Repos:** gaia-research/gaia-skill-tree
- **Model:** `claude-fable-5-2`
- **Where it comes from:** Schedules gaia-meta-sweep and gaia-meta-audit mid-month, so the closeout on the 2nd is not the first time anyone looks.
- **Ships on its own:** Evidence refreshed through the pipeline; safe CLI repairs; a calibration packet ready for one-pass approval.
- **Waits for you:** Every published number: Trust Magnitude, grades, stars, Origin.

```text
Appraise the whole Gaia tree mid-month and leave the founder a calibration packet they can approve in one sitting. Work in gaia-research/gaia-skill-tree. Read META.md, GOVERNANCE.md, founder/YGGDRASIL_IV_RATIFICATION_2026-10-25.md and docs/agents/curation-authority-map.md first: verify numbers against the Yggdrasil III engine and governance against Yggdrasil IV, and distrust older scripts and comments.

Setup: pip install -e ".[dev]", GAIA_OPERATOR_OVERRIDE=1, gaia dev docs.

1. /gaia-meta-audit: build the prioritized review queue.
2. /gaia-meta-sweep in read-only mode: all 13 audit dimensions, recomputed evidence, Trust Magnitude and rank eligibility.
3. /ev-pipeline for the skills the sweep flags: collection, star verification, benchmark verification, adversarial audit, link validation. Generated lake outputs stay uncommitted.
4. For the top items, run /gaia-audit as a focused independent check by a subagent that did not run the sweep.
5. Repairs that are yours: links that moved (gaia dev evidence, gaia dev link), tree/ URLs that should be blob/branch/subpath, installable flags that contradict the evidence, timeline gaps (use the gaia-trace-timeline skill; never hand-edit a timeline array). Each on a review/meta/ branch with gaia dev docs run and the deterministic artifact set committed; python scripts/build_docs.py --check must exit 0.
6. The calibration packet, as a claude.ai Artifact page if available (else HTML under founder/reports/<date>-meta-sweep/): one card per proposed change, grouped by generic, showing stored level, computed grade, the evidence rows that drive it, the Origin effect, your recommendation and the options. Nothing pre-selected. The exact dev-calibrate command for each approved card goes on the card.

Log every case where tooling carried a pre-Yggdrasil-III assumption or a misleading error as an issue with a repro. Never touch frozen skills. Never set Origin. Propose; do not calibrate.
```

### 18. Right-to-Ship Audit

- **When:** 9th of each month, 11:25 Manila (`CRON_TZ=Asia/Manila 25 11 9 * *`)
- **Repos:** gaia-research/gaia-skill-tree, gaia-research/gaia-research, gaia-research/gaia-skill-heaven, gaia-research/gaia-security, gaia-research/gaia-lore, gaia-research/agent-playbook
- **Model:** `claude-fable-5-2`
- **Where it comes from:** Re-runs the five-rule audit campaign of 2026-12-06 (gaia-skill-tree #2668). This is the routine that keeps the other routines brave: it removes gates that stopped earning their keep.
- **Ships on its own:** Review rules tightened to five; stale approval gates and duplicate checks removed or downgraded, each with its reason.
- **Waits for you:** Loosening any non-waivable rail or the merge-authorization policy: proposed with impact and rollback.

```text
Audit whether Gaia's agents still have the right to ship. Gates accumulate; each one was reasonable once. Your job is to find where agents are stopping for things that could simply be reverted, and fix that, without touching the rails that protect something irreversible.

The five rules (gaia-research content/blog/the-right-to-ship/post.md, and the 2026-12-06 handoffs in each repo):
1. Name the non-waivable rail first.
2. Every finding carries severity and evidence.
3. Fix blockers in bounded rounds (cap of 3) with covering tests.
4. Waive non-critical findings explicitly in the ledger.
5. Escalate at the cap and never auto-approve.

For each of the six repos:
A. Read the last 30 days of scheduled-routine and agent PRs. Find every place an agent stopped, asked, left a draft, or filed a follow-up. For each, decide: was the thing reversible? If yes, which sentence in which file made the agent stop?
B. Fix the reversible ones: edit the skill, playbook or docs/agents file so the next agent ships. Keep the fix to the sentence that caused the stop.
C. CLAUDE.md, AGENTS.md, founder/steward/POLICY.yaml, .github/merge-authorization.json and rulesets are the rails themselves. Do not edit them to widen authority. Instead write a proposal: the exact diff, the incidents that justify it, what could go wrong, and the one-command rollback. Strongest single lever to assess every month: which path globs in gaia-skill-tree's .github/merge-authorization.json unattendedPaths could safely grow beyond tests, given the last month's merge history.
D. Check the review loop obeys rule 3 and rule 5: no PR with more than three fix rounds that was not escalated, no approval without an independent reviewer.
E. Check each repo's non-waivable rail is written down in one place and matches what CI enforces.

Report the count of unnecessary stops you found and the count you removed. That number should fall every month.
```

### 19. Lore Continuity Check

- **When:** 1st and 15th of each month, 14:10 Manila (`CRON_TZ=Asia/Manila 10 14 1,15 * *`)
- **Repos:** gaia-research/gaia-lore, gaia-research/gaia-research
- **Model:** `claude-fable-5-2`
- **Where it comes from:** New. gaia-lore has no automation at all; its last commit was 2026-11-26.
- **Ships on its own:** A contradictions report and one workshop piece, all marked working.
- **Waits for you:** Ratification of any canon, and every release outside the repo.

```text
Tend the Gaia writers' room in gaia-research/gaia-lore. It is private fiction for Lucy and Milim. Read README.md, WRITERS-ROOM.md, AGENTS.md, continuity/LEDGER.md and provenance/AUTHORITY-MAP.md before writing a word.

1. Continuity: read everything added or changed since the last run against continuity/LEDGER.md. List each contradiction with both passages quoted and the ledger status of each side (Locked, Working, In-world claim, Open mystery, Rejected, External authority). Fix only what is plainly a slip against a Locked entry; everything else goes in the report for the writers.
2. Product drift: check how Lucy and Milim are described in gaia-research (PRODUCT.md, DESIGN.md, recent blog posts) and in the Skill Heaven site copy. Note anything public that contradicts the ledger. Do not change the product repos from here.
3. Workshop: pick one open thread from the saga, mysteries or theories folders that has had no attention longest. Write one piece for it following the lifecycle in WRITERS-ROOM.md: pitch, contradictions check, at least two interpretations. Mark it working. New ideas are always working, never locked.
4. Spoilers: classify what you wrote by the levels in publication/RELEASE-GATES.md.

One focused issue and one PR, as the repo's default says. Nothing is published, posted or syndicated from this repo, and you ratify nothing: ratification is the founder's.
```

## Cloud environment

Create one environment for all six repositories.

### Environment variables (not secret)

| Name | Value | Why |
|---|---|---|
| `GAIA_OPERATOR_OVERRIDE` | `1` | Lets an automation run mutating gaia dev verbs. Without it a fresh checkout is denied. Not a secret. |
| `GAIA_STEWARD_INTEGRATION_BRANCH` | `dev/steward-integration` | Where Steward lands Class A and verified Class B work. Must be a dev/* branch, never main. |
| `GAIA_STEWARD_OWNER` | `<your GitHub login>` | Named on every Steward closure receipt. Receipts are not written without it. |
| `GAIA_STEWARD_WORKER` | `claude-routine` | The worker named on Steward receipts, beside the owner. |
| `GAIA_HQ` | `gaia-research/gaia-skill-tree` | Where the wayfinder and triage skills file cross-repo decision tickets. |
| `TYPESAFE_LIVE` | `true` | Optional. Turns on live Jev advice; it also needs the key below. Leave unset to keep Jev off. |
| `TYPESAFE_API_KEY` | `set-by-proxy` | Placeholder only, so tools that check the key is present will start. The real key is saved as a network secret (below), never here. |

### Keys (save as network secrets, never as variables)

| Host | Key | Header | Why |
|---|---|---|---|
| `api.typesafe.ai` | `TYPESAFE_API_KEY` | `Authorization: Bearer` | Jev semantic advice in curation, meta sweep and Skill Heaven. Optional: every routine works with Jev off. |
| `api.firecrawl.dev` | `FIRECRAWL_API_KEY` | `Authorization: Bearer` | Web fetch fallback for evidence scouting and frontier discovery. Optional. |
| `api.elevenlabs.io` | `ELEVENLABS_API_KEY` | `xi-api-key` | Milim voice narration. No routine here needs it; add only if you produce audio in the cloud. |
| `api.replicate.com` | `REPLICATE_API_TOKEN` | `Authorization: Bearer` | Image upscale hook in gaia-research. No routine here needs it. |

### Network

Full access is simplest, because Frontier Scout and Model Watch read the open web. For a restricted network, allow at least:

```text
github.com
api.github.com
raw.githubusercontent.com
objects.githubusercontent.com
pypi.org
files.pythonhosted.org
registry.npmjs.org
huggingface.co
api.typesafe.ai
api.firecrawl.dev
storage.googleapis.com
osv.dev
api.osv.dev
gaiaskilltree.com
research.gaiaskilltree.com
gaia-research.github.io
```

### Setup script

The pip install line was run in this repository on 2026-12-15 and works. The script as a whole has not been saved to an environment yet.

```bash
#!/bin/bash
# Runs once when a fresh container is built, from the folder that holds the checkouts.
if [ -d gaia-skill-tree ]; then
  (cd gaia-skill-tree && python3 -m pip install -q -e ".[dev]")
fi
```

### Already on GitHub (not lost in the move)

These live in repository settings, so the account move did not touch them. Listed so you can check them.

| Repo | Kind | Name | Meaning |
|---|---|---|---|
| gaia-skill-tree | variable | `STEWARD_ISSUE_HYGIENE_V2` | true turns on the upstream issue-write paths. Unset means off. |
| gaia-skill-tree | variable | `STEWARD_INTEGRATION_BRANCH` | Defaults to dev/steward-integration. |
| gaia-skill-tree | variable | `GAIA_JEV_ENABLED` | true enables the weekly Jev advisory. Recorded as a pending founder action. |
| gaia-skill-tree | variable | `GAIA_CONTENT_ENGINE_PUBLISH` | 1 makes the weekly report open a PR instead of only a draft artifact. Default 0. |
| gaia-skill-tree | variable | `UPSTREAM_BATCH_STAGING` | weekly turns on staged upstream batches. |
| gaia-skill-tree | variable | `GAIA_CHALLENGE_WATCH_ENABLED` | Off by default. |
| gaia-skill-tree | secret | `TYPESAFE_API_KEY` | For the jev-advisory workflow. |
| gaia-skill-tree | secret | `RELEASE_PAT` | Tag pushes in sync-artifacts; falls back to the default token. |
| gaia-research | secret | `CRAFT_RESYNC_PR_TOKEN` | Optional PAT so CI fires on the daily resync PR. |
