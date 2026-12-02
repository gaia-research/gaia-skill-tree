# Lane P1-DOCS — design-intent documentation (#2484)

Read `_COMMON.md` in this folder first.

**Team:** Agy. Neon orchestrates (this session). Hydrogen High implements.
**Worktree:** `~/nov-wt/docs`, branch `docs/website-design-intent`, based on `dev/november-2026-cosmetics`.
**Write scope:** `founder/website-design/**`, the single new `DESIGN.md` section (plus the one-sentence glyph amendment) the packet allows, and your lane handoff `founder/handovers/2026-11-november-closeout/lanes/P1-DOCS.md`. Nothing else.

## Objective
Deliver `founder/handovers/2026-11-20-skill-tree-redesign/design-docs-agy.md` exactly as written. It defines the files, the surface template, the rules, the gates and "done when". Follow it.

One deviation, Lead ruling LR-5: the PR targets **`dev/november-2026-cosmetics`**, not `main`. Title and body as the packet says, plus `Refs #2484` and `Refs #2527`.

## Why it matters now
A parallel Pi lane (P1-WEB, issue #2528) is wiring the prototype into `docs/` right now. It will read your files as they land. So push each completed file or surface group as soon as Neon has reviewed it, in roughly this order: `README.md`, `DESIGN-SYSTEM.md`, `EXPERIENCE-MANIFESTS.md`, then the surface files, then `EXPLORER-3D.md`, `ARBOR-WEATHER.md`, `MOTION-AND-ACCESS.md`, `ASSET-REGISTER.md`, and the `DESIGN.md` section last.

The docs describe; they do not decide. Open questions stay open and are listed. `ASSET-REGISTER.md` marks every A1–A5 and R1–R3 asset `pending` (none is stamped; A1–A5 and R1–R3 production is currently blocked by roster, see CAMPAIGN.md LR-2 and LR-3).

## How to run Hydrogen workers
From a shell inside the worktree:
`agy -p --model gemini-4-hydrogen-high --dangerously-skip-permissions "<narrow contract>"`
Give each worker one file or one surface group, the exact sources to read, the template, and the receipt you want back. At most two at once.

## Acceptance
- Every file in the packet's deliverables table exists, within its line bounds, and passes the packet's "Gates before the PR".
- Neon has reviewed every file for fidelity to the prototype and the endgame, and checked cross-file consistency.
- Before marking ready, get one independent review: run `pi --model openai-codex/gpt-6.1-terra --thinking high -p "<review contract>"` (Pi `reviewer` seat) against the PR diff, and record the verdict in your handoff.
- PR open, ready, unmerged; handoff written with the common fields.
