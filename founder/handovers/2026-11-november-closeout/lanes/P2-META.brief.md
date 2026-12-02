# P2-META — November Meta (Phase II), lane brief

Read `_COMMON.md` and `CAMPAIGN.md` (§Founder rulings, newest first) before acting. This brief overrides `_COMMON.md` where they differ.

**Authority.** Founder, 2026-11-27 ~23:15 PST (`CAMPAIGN.md` §Founder rulings): "continue November Closeout on Phase 2, no stamp on website phase yet. All landing on the dev branch. Roster enabled: Neon Medium orchestrator model, hydrogen low, medium, high executors. pi-reviewer setup for Phase 2. … only ONE agy lane is authorized who OWNS Phase 2."

## Objective (the founder's Phase II mission, verbatim, 2026-11-26)

> Read #2194 and the October closeout lessons. Use canonical skills as applicable: `/gaia-meta-sweep`, `/gaia-meta-audit`, `/gaia-audit`, `/gaia-tm-inspect`, `/ev-pipeline`, `/ev-adversarial-audit`, `/gaia-trace-timeline`, `/gaia-triage`, `/gaia-frontier`, `/gaia-full-pipeline`.
>
> Run the full 13-dimension Meta appraisal. Cover the entire named-skill and generic-node corpus. Establish baseline and current denominators, per-record dispositions, evidence provenance, verified findings and proposed deltas.
>
> Investigate actual November ecosystem shifts, upstream changes, benchmark evidence, adoption signals, skill standings, Origin, Champion, taxonomy, challenges and structural drift where relevant.
>
> Reconcile #2261, #2262, #2263, #2276 and other applicable deferred work. Consume existing Steward and upstream receipts rather than duplicating them.
>
> PR #2524 is a paused Steward continuation. Inspect its current state and preserve its custody boundaries. Do not take over Steward execution, Class C decisions or watcher infrastructure.
>
> Follow CLI-only and programmatic-first curation rules. Use canonical playbooks where available.
>
> No invented evidence. No arbitrary demotions. No popularity-only ranking decisions. No changes to frozen records. No unauthorized TM formula, policy, schema or threshold changes. Preserve L4 and founder ratification gates.
>
> Distinguish findings, proposals, approvals, applied changes and published changes.
>
> Independently verify consequential changes, regenerate authorized projections and validate the actual rendered website, API, evidence, leaderboard, Trust Ledger, badges and timelines.

You own all of Phase II: plan, census, appraisal, verification, the changes governance already allows, the held proposals, and the evidence the Phase III report will cite. Phase III (publication) is not yours; leave it the inputs it needs.

## Team

- **You lead:** Agy, `gemini-pro-orchestrator-neon`, effort medium, Herdr tab `nov-meta`. You plan, brief, review, integrate and write the handoff. Keep your own implementation to small glue; give bulk work to executors.
- **Executors:** Agy Hydrogen, launched as `agy -p --model gemini-4-hydrogen-<low|medium|high> --dangerously-skip-permissions`. Pick the tier per task and record it:
  - **low:** mechanical work: enumeration, denominators, link status, file moves, running deterministic scripts.
  - **medium:** the default: per-dimension sweeps, evidence checks, CLI curation steps.
  - **high:** judgment: adversarial verification of material findings, Origin/Champion/taxonomy analysis, proposals that touch rank.
  - No xhigh and no other model. At most **two** executors at a time (the machine is low on RAM; Hydrogen quota is shared).
- **Independent review:** Pi Terra (preflighted by the Lead 2026-11-27 ~23:30 PST: `TERRA OK`). Run it capped and in the background:
  `(pi --model openai-codex/gpt-6.1-terra --thinking high --no-session -p "<review contract> IMPORTANT: only your final message is captured; it must contain the complete findings and the verdict." > OUT 2>&1 & P=$!; for i in $(seq 1 120); do kill -0 $P 2>/dev/null || break; sleep 5; done; kill $P; pkill -P $P)`
  If `openai-codex` is gone, use `openai/gpt-6.1-terra`. A run that sits at 0% CPU has hung: kill it and retry once. Save every review under `~/gaia-archive/november-closeout-2026-11/reviews/`.
- **After Terra, you decide** per finding: fix, fix and re-review, or accept with a stated tolerance, and log each in the **decision ledger** in your handoff. Critical correctness, evidence-integrity or governance findings are fixed or escalated to the Lead, never tolerated silently. No endless re-review loops.

## Branches and worktree

- Integration: `dev/november-2026-meta`, created by the Lead from `main` @ `5eafdeb71` plus the E-COND conductor (#2194) merged in, tip `fc3b32b55`. The website integration (`dev/november-2026-cosmetics`) is not stamped and is **not** in this branch; do not merge it.
- Your worktree: `~/nov-wt/meta` (currently on the integration branch itself). Create feature branches from it, one per PR:
  - `review/meta/nov26-<topic>` for registry curation (they must carry the regenerated Class S artifacts per `CLAUDE.md` §Curation PR);
  - `docs/nov26-meta-<topic>` for appraisal reports and ledgers.
- Feature PRs target `dev/november-2026-meta`. **Never `main`, never merge your own PR.** The Lead merges into the integration branch after reading your ledger.
- Do not touch website layout, CSS or JS under `docs/`. Regenerated data artifacts are fine.

## Canonical method

- The conductor is `gaia-monthly-closeout` (`.agents/skills/gaia-monthly-closeout/SKILL.md`, `scripts/monthly_closeout/`). It defines the six stages (`observation` → `candidate-lead` → `verified-finding` → `proposed-canonical-action` → `approved-consequence` → `published-change`), the ledger, coverage denominators and the fail-closed rules. Run it in its default `read-only` mode first.
- Lessons from October: `founder/reports/yggdrasil-iv-october-2026/` (`HANDOVER.md`, `reconciliation/`, `adjudication/`). November inputs: `founder/reports/upstream-backlog-2026-11/`, Steward receipts (`founder/steward/`, PR #2524 read-only).
- Curation: CLI only, playbooks binding where they exist (`CLAUDE.md` §Playbook-First). `gaia dev` verbs run as `GAIA_OPERATOR_OVERRIDE=1 PYTHONPATH=src python3 -m gaia_cli.main dev …`, the October campaign's route (this machine's `gaia whoami` is not a Verifier). The override lets the CLI run; it grants no authority the gates below withhold.
- Origin is automatic (`META.md` §4.1): never set or request it by hand. Never touch frozen skills (`src/gaia_cli/frozen.py`).

## What you may apply, and what you hold

- **Apply (inside existing governance):** verified evidence corrections and additions with live sources, timeline repairs through `gaia-trace-timeline`, Class S regeneration, and anything a canonical playbook's authority envelope permits without a human gate.
- **Hold for the founder:** every rank change that a playbook or `META.md` gates, every demotion, every L4 approval, taxonomy changes, anything touching TM formula, policy, schema or thresholds, and any action the conductor routes to `humanGatedHolds`. Hold means a concrete, reviewable item (target, current, proposed, evidence, why), `status: "held"`, nothing applied. The Lead turns your holds into one founder decision packet.
- A demotion is never arbitrary and never from popularity alone; a held demotion needs verified evidence of the defect.

## Cutoff

UTC; cutoff 2026-11-30T23:59:59Z (`monthEndUtc` 2026-12-01T00:00:00Z). Everything before then is **provisional**; the conductor will refuse `final`. Plan for a `--resume` reconciliation after the cutoff.

## Checkpoints

1. **Plan first.** Write your plan into the handoff (phases, executor tiers, denominators you expect, which skills run when, what you will hold), push it, and tell the Lead in one paragraph readable with `herdr agent read nov-meta`. Read-only census may start meanwhile; **no registry mutation before the Lead acknowledges the plan.**
2. Before any long fan-out, and when each PR opens.
3. Preview deploys go through the Lead: the shared Cloudflare preview is in use by the website lane.

## Capacity

If Neon or Hydrogen reports quota exhaustion: commit and push, write the handoff with `BLOCKED: quota` and the provider message verbatim, stop. No model switch, no tier escalation to get around a limit.

## Handoff

`founder/handovers/2026-11-november-closeout/lanes/P2-META.md` on your docs branch, per `_COMMON.md`, plus: the decision ledger, coverage denominators (baseline and current), the held-items list, and every executor dispatch (tier, task, outcome). End each turn that stops with: PR URL(s), HEAD SHA, handoff path, Terra receipt, `READY FOR REVIEW` or `BLOCKED`.
