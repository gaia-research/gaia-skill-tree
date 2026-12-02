# Lane P1-MOTION — the Blender canon (#2463)

> **Update 2026-11-26 (founder):** Rive is Opus-only and on hold. **Do not touch Rive.** The Rive section below is withdrawn from this lane and kept only for reference. This lane is Blender only.

Read `_COMMON.md` in this folder first.

**Team:** Pi lead (second lane alongside P1-WEB). Same seats. Pi's MCP adapter lists a `blender` server (`~/.local/bin/blender-mcp`) and a `rive` server (`http://127.0.0.1:9791/mcp`, served by the Rive desktop app; Blender 5.2.2 LTS and Rive.app are installed). At the time of writing the Rive endpoint was not answering: the app is not running. You may open it (`open -a Rive`); if it needs a login or a manual setting to expose MCP, stop with `BLOCKED: rive mcp` and the exact step the founder must take.
**Deadline:** lands before the Phase II Meta integration lands. Unfinished parts then become follow-ups; record precisely what is done.
**Branch:** `design/nov26-motion` off `dev/november-2026-cosmetics` (its own worktree, `~/nov-wt/motion`). If Phase I has already merged when you finish, the Lead retargets.

## Rive (#2483)
`founder/handovers/2026-11-20-skill-tree-redesign/rive-claude-local.md` is the contract for R1–R3 (states, inputs, motion, sizes, acceptance, delivery folder, `RECEIPT.md`). The team named there is replaced by you by founder ruling; everything else stands.
- **R1** lens glyph morph: produce it; wire it into the lens control in place of the static SVGs, which remain the reduced-motion fallback.
- **R2** Milim glance: reuse only. If the approved `milim.riv` has no glance state, report it; **do not draw one**.
- **R3** Lucy at rest: **not started** until the Lead forwards the owner's explicit go.
- Character canon is absolute (`marketing-tasks/MILIM.md`, `LUCY_CANONICAL_CHARACTER_SHEET.md`).

## Blender (#2463)
Read #2463 and `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §4. The A1 Blender candidates already exist (A1 ledger notes on gaia-research PR #338 carry the Drive links and SHA-256s). Scope: the web export and the graph-anchor contract #2463 asks for, built from those sources. Gold-canon status remains the founder's; your output is a candidate. No binary masters in git; `.blend`/glTF masters go outside git with SHA-256 recorded, only web-ready derivatives enter `docs/`.

## Acceptance
Each deliverable's acceptance list from its contract, checked and recorded; independent `reviewer` (Terra) verification of each; posters and short recordings so the founder can review without a runtime; PR ready, unmerged, handoff `lanes/P1-MOTION.md` with the common fields.
