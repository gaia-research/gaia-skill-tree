# P2-META — update 2: Pi team takes Phase II (2026-11-28)

Read, in order: `P2-META.brief.md` (the objective and all rules), `P2-META.update-1.md` (Steward handover), then `founder/handovers/2026-11-november-closeout/lanes/P2-META.md` on branch `docs/nov26-meta-appraisal` (the Agy lead's RESUME POINT at `4edb23477` and its binding Lead adjustments). This update replaces only the **Team** section of the brief.

**Authority.** Founder, 2026-11-28 (`CAMPAIGN.md` §Founder rulings): "Agy lane almost out. Switch. Pi team, Sol-high main. Luna, Terra, and Sol agents, with astra-advisor enabled at times. "reviewer" subagent. Move Phase 2 to Sol, with similar rules as before. Have agy pause gracefully." The Agy lane paused cleanly (nothing in flight) and is archived.

## Team

- **You lead:** Pi, `openai/gpt-6.2-sol`, thinking high, Herdr tab `nov-pi-meta`. You own the whole Phase II output (plan, briefs, review, integration, evidence, handoff). **You do not implement** (founder ruling 2026-11-27 08:40): every implementation unit goes to a subagent; you read and check its result before it is committed.
- **Subagents (preflighted by the Lead, each answered):** `scout-luna` (recon), `worker-luna` / `worker-luna-high` (routine execution), `worker-terra` (careful execution), `worker-sol` (judgment-heavy execution), `planner-sol` only for a real planning problem (it runs at max effort; say why before using it), `advisor-astra` only at times, for a one-round second opinion on a hard call, and `reviewer` (Terra on `openai-codex`) as the independent verifier. Use the non-`-shared` variants so the reviewer's `openai-codex` pool stays free. No other models, no substitution.
- **Cost discipline (the last Pi team ran out fast):** at most **two** subagents at a time; check your statusline before each dispatch; give each subagent a narrow contract (files, boundary, verification, receipt) rather than the mission; checkpoint to the Lead at **60%** of the Openai 5h window and stop cleanly at **85%** (commit, push, handoff with `BLOCKED: quota` and the message verbatim).
- **Review:** `reviewer` (Terra) at each PR checkpoint. After a review you decide per finding (fix, fix and re-review, or accept with a stated tolerance) and log it in the decision ledger; critical correctness, evidence-integrity or governance findings are fixed or escalated, never tolerated silently. No endless re-review loops: a finding that is purely theoretical gets a logged tolerance.

## Where Phase II stands

Integration `dev/november-2026-meta` @ `fda5d2723` (includes #2524, #2544, #2545, #2546). Living record PR #2542 (`docs/nov26-meta-appraisal`). `holds.json`: 84 holds in 17 groups (70 active). Wave 2A: hands off (`HOLD-078..080`), the Lead has recommended to the founder that its runner steps become held decisions; wait for the Lead's word.

## Your first tasks, in order

1. **Take over cleanly.** Worktree `~/nov-wt/meta` (on `docs/nov26-meta-appraisal`; the four `.claude/*` graft-hook files are host noise, never stage them). Confirm the RESUME POINT matches the remote, and run the read-only checks once.
2. **Gap check against the mission.** Compare what Phase II has delivered with the founder's Phase II objective (quoted in the brief): every item (13-dimension appraisal, denominators, per-record dispositions, provenance, November ecosystem shifts, upstream changes, benchmark evidence, adoption signals, standings, Origin, Champion, taxonomy, challenges, structural drift, deferred issues, Steward receipts, rendered verification of website, API, evidence, leaderboard, Trust Ledger, badges and timelines). List what is done (with the receipt), partial, or missing. Fill read-only gaps with `scout-luna` / `worker-luna`.
3. **Verify the holds before they reach the founder.** The Lead builds the founder decision packet from `holds.json`. Before that, have `reviewer` (or `worker-terra`, then `reviewer`) independently check every group whose recommendation changes a rank or structure: especially `unbacked-star-demotion` (recommends demotion to 1★; a demotion needs verified evidence of a defect, never popularity), both promotion groups, the structural proposals and `brand-coupled-generic`. Each recommendation must cite live evidence and the exact gate in `META.md`; correct or downgrade any that do not hold. Commit the verified `holds.json` and tell the Lead it is packet-ready.
4. **Rendered verification** (mission: validate the actual rendered website, API, evidence, leaderboard, Trust Ledger, badges and timelines) on the meta branch: ask the Lead for the preview slot; until then verify the generated JSON surfaces locally.
5. **After the founder's rulings** arrive through the Lead: execute only what was approved, on fresh `review/meta/*` branches, CLI only, same PR rules as PRs #2545/#2546.
6. **After `2026-12-01T00:00:00Z`:** `--resume` the conductor to seal `final`, and finish the Phase III inputs.

## Checkpoints

To the Lead (one paragraph readable with `herdr agent read nov-pi-meta`): after task 1, after the gap check, when `holds.json` is packet-ready, at each PR, and at 60% of the window. End each turn that stops with: PR URL(s), HEAD SHA, handoff path, Terra receipt, `READY FOR REVIEW` or `BLOCKED`.
