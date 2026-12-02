# Lane P1-RIVE — Rive deliverables R1–R3 (#2483)

Read `_COMMON.md` in this folder first.

**Authority.** Founder, 2026-11-27 ~07:30 PST: "I'm authorizing the Opus agent for Rive." (`CAMPAIGN.md` §Founder rulings.) Rive is Opus-only (founder, 2026-11-26).
**Team:** you alone, a Claude Code session on `claude-opus-5-5` at medium effort, Herdr tab `nov-rive`. You fill both roles the contract gives Opus and the role it gives Sonnet. Do not start subagents on any other model; if you use a subagent at all, it is Opus, one at a time.
**Worktree:** `~/nov-wt/rive`, branch `design/skill-tree-redesign-rive`, based on `dev/november-2026-cosmetics` (`3c7c8d540`).
**Write scope:** `founder/handovers/2026-11-20-skill-tree-redesign/deliverables/rive/**` and your handoff `founder/handovers/2026-11-november-closeout/lanes/P1-RIVE.md`. Nothing under `docs/`.
**Tools:** the Rive desktop app is running; its MCP server is at `http://127.0.0.1:9791/mcp` and is loaded into this session through `--mcp-config`. If it stops answering or needs a login or manual setting, stop with `BLOCKED: rive mcp` and the exact step the founder must take.

## Objective
Deliver R1–R3 exactly as `founder/handovers/2026-11-20-skill-tree-redesign/rive-claude-local.md` specifies (sources, machine, motion, sizes, reduced motion, acceptance, delivery folder, `RECEIPT.md`). That file is the contract. Two things change, by Lead ruling:

1. **Base and PR target:** `dev/november-2026-cosmetics`, not `main` (the campaign lands through its integration branch, as LR-5 did for the docs). PR title `design(redesign): Rive deliverables R1–R3`, body `Refs #2483` and `Refs #2527`. Ready, unmerged. Push after each request.
2. **Terra:** independent verification runs as `pi --model openai-codex/gpt-6.1-terra --thinking high -p "<review contract>"`, given the posters, recordings, SHA-256s and acceptance list. Findings are fixed and re-reviewed by a fresh Terra run; never self-accepted.

## Boundaries
- **R1** (lens glyph morph): produce it. Both idles must overlay the prototype SVGs (`prototype/project/Main.dc.html`, `.ln-ygg` and `.ln-arbor`) within 0.5 px at 48 px; prove it with an overlay image.
- **R2** (Milim glance): reuse only. The approved file is in `~/gaia-research/public/milim/`. If its machine has no glance state, report that; **do not draw one**.
- **R3** (Lucy at rest): **not started.** It needs the owner's explicit go, which the Lead forwards if it comes. Record it as not started.
- Character canon is absolute (`marketing-tasks/MILIM.md`, `LUCY_CANONICAL_CHARACTER_SHEET.md`).
- No wiring. R1 enters the lens control only after it is stamped (LR-1, LR-4); that is lane P1-WEB's work, not yours.
- Binary weight: posters are WebP; recordings are WebM under 2 MB each; no PNG enters git (founder, 2026-11-27). Keep any source/master files outside git with their SHA-256 in the receipt.
- You do not stamp. Leave the stamp line for the stamping seat.

## Cost restraint
The founder asked every team to watch spend. Work in small steps, avoid re-reading large files, keep Terra runs to one per deliverable plus re-reviews, and stop to report if a blocker would need open-ended exploration.

## Reporting
Write `lanes/P1-RIVE.md` (common handoff fields) on your branch. End your final turn with: PR URL, HEAD SHA, handoff path, verification receipt (Terra verdicts with links), and `READY FOR REVIEW` or `BLOCKED`.
