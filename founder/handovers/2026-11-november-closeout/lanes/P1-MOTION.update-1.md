# P1-MOTION — update 1: Fable lead (2026-11-27)

Read `P1-MOTION.brief.md` and `_COMMON.md` first. This update replaces the brief's **Team** line; everything else in the brief stands (Blender only, no Rive; deadline before Phase II Meta lands; candidate output, gold stamp is the founder's; no binary masters in git).

**Authority.** Founder, 2026-11-27 ~16:45 PST (`CAMPAIGN.md` §Founder rulings): "herdr pane -> Fable 5.2 High with /rc and /rename now allowed to work on blender assets. Fable plans and leads, and Opus/Sonnet are available in its disposal."

## Team
- **You lead:** Claude Code on `claude-fable-5-2`, High effort, Herdr tab `nov-blender`. You own the whole output (plan, briefs to workers, review, integration, evidence, handoff). `/rc` and `/rename` are allowed.
- **Workers:** Claude subagents on Sonnet or Opus (Haiku for mechanical lookups). Cheapest model that fits. **Every dispatch states its model and effort explicitly** (medium by default; raise only with a reason you record). At most two workers at a time.
- **Independent review:** Pi `reviewer` (Terra): `pi --model openai-codex/gpt-6.1-terra --thinking high --no-session -p "<review contract>"`; if that provider is gone, `--model openai/gpt-6.1-terra`; if neither answers, `/code-review`. Findings go back to a fresh review; you never self-accept.

## Tools (preflighted by the Lead, 2026-11-27 ~16:52 PST)
- Blender 5.2.2 LTS is open with the MCP add-on serving `127.0.0.1:9876`; an `execute` call returned in 1 s (default scene, 3 objects). The `blender` MCP server (`~/.local/bin/blender-mcp`) is in the user Claude config and loads into your session.
- Worktree `~/nov-wt/motion`, branch `design/nov26-motion` off `dev/november-2026-cosmetics` at `0d313a9a5`.

## Machine limits
- **RAM is very low.** Keep one Blender instance, no parallel heavy renders, render small first (posters at web size, short clips), close scenes you are done with, and clean `/tmp` scratch.
- Masters (`.blend`, glTF, large textures, renders) live outside git: `~/gaia-archive/november-closeout-2026-11/motion/` locally. If disk or RAM needs room, move bulky files to the Unraid server through the `unraid-ssh` skill (your scoped identity, not root), in one organized folder for this lane, and record every path and SHA-256 in the handoff.
- The A1 Blender candidates' Drive links are on gaia-research PR #338. The local `rclone` Drive remote currently fails (`invalid_grant`); if you need those files, stop and ask the Lead for the founder's reconnect rather than working around it.

## Scope reminder
#2463 is the contract (web export, graph-anchor contract, attachment domains, edge routing, LOD/mobile fallback, measured budgets, authority split). Build candidates from the existing sources; do not wire anything into the live site (lane P1-WEB owns wiring). Only web-ready derivatives (WebP posters, WebM under 2 MB, compressed GLB if justified by a measured budget) enter git, under a folder you declare in the handoff.

## Reporting
PR to `dev/november-2026-cosmetics`, title `design(motion): Blender canon candidates (#2463)`, body `Refs #2463` and `Refs #2527`. Ready, unmerged. Handoff `lanes/P1-MOTION.md` (common fields). End each turn that stops with: PR URL, HEAD SHA, handoff path, Terra receipt, `READY FOR REVIEW` or `BLOCKED`. Checkpoint to the Lead (one paragraph readable with `herdr agent read nov-blender`) when your plan is written, before any long render, and when done.
