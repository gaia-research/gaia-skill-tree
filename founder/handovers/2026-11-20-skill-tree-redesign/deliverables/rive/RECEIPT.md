# Rive deliverables R1–R3 — receipt

Issue #2483 · campaign #2527 · lane P1-RIVE · contract `../../rive-claude-local.md`.
Base `dev/november-2026-cosmetics`. No wiring; nothing under `docs/`.

## R1 · Lens glyph morph — BLOCKED: rive mcp

Not produced yet. The Rive MCP server answers (`session_info` returned
`success: true`), but the editor has **no file open** (`openTabs: []`,
`getCurrentFile` → `No file context available`). The MCP surface has no
command to create or open a file, so `lens-glyph` cannot be started from
this session.

Founder step to unblock: in the Rive desktop app, create a new blank file
named `lens-glyph` (File → New file) and leave its tab active, then tell the
lane to resume.

Targets recorded for the resume (from `prototype/project/Main.dc.html`, viewBox 24):

- `.ln-ygg`: `M12 21v-8.5 M12 12.5C12 8.6 8.7 6.4 4.6 5.6 M12 12.5c0-4.1 3.1-6.6 7.4-7.6 M12 16.3c-2.1-1.5-4.6-1.9-6.8-1.4 M12 9.2c.2-2 1.1-4 2.6-5.6`; stroke 1.6, round caps.
- `.ln-arbor`: `M12 21V3.5 M12 15.5L6.5 10V6.5 M12 11l4.6-4.6h2.4 M12 18.5l3.6-3.6v-2.4`; stroke 1.6, miter joins, square caps.

## R2 · Milim field-note idle — BLOCKED: no glance state (per contract, nothing drawn)

- File inspected (not copied): `~/gaia-research/public/milim/milim-5aea2675a1.riv`
  - SHA-256 `5aea2675a11985a8edd16cc0b370f72940392c07b302cac80b58f46f181f8c29`
  - gaia-research commit `f690b817c8b097eac1ee5e590cc8d2c45814d46a`
- Artboard `Milim`, state machine `Milim`, bound view model (from the consumer
  adapter `lib/milim-rive/character.ts`).
- Inputs present: `lookX`, `lookY` (numbers, −1..1, continuous gaze);
  `expression` enum (`neutral`, `joyful`, `thinking`, `surprised`);
  triggers `greet`, `point`, `celebrate` (one-shot gestures, 2.1–2.5 s).
- Named animations in the file (string table): `idle-breath`, `idle-head`,
  `idle-sway`, `idle-tilt`, `idle-arms`, `idle-hair-*`, `idle-tips-*`,
  blinks, expressions, gestures. **No `look_up`/glance state or trigger.**

Result: the requested `idle → look_up → idle` one-shot does not exist in the
approved machine. Per the contract it is reported, not drawn. Adding it needs
its own approval on `milim.riv`.

Option for the founder (not taken; it would be wiring, lane P1-WEB): the
existing `lookY` gaze input can approximate a glance at runtime (drive
`lookY` up then back to 0 on aperture focus) with no change to the file.
Fallback poster stays the approved `milim-c7d02c8547.webp`.

Acceptance: not applicable until a glance source exists (face test at 96 px,
no added effects or text — nothing was added).

## R3 · Lucy at rest — NOT STARTED

Requires the owner's explicit go, forwarded by the Lead. None received.

## Stamps

<!-- Stamp lines are added by the stamping seat only. -->
