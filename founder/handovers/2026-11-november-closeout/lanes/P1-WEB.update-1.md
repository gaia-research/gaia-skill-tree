# P1-WEB update 1 (Lead, 2026-11-26) — supersedes the brief's "Assets" bullet

Founder ruling of 2026-11-26 is recorded in `CAMPAIGN.md` §Founder rulings.

**The art exists.** gaia-research PR #338, head `bbc1f0afabdb7d671f9527c35a854be4df099d26`, under `assets/generated/skill-tree-redesign/`:

| Asset | Use | Derivatives |
|---|---|---|
| `st-redesign-a1-arbor-plate` | Arbor hero still and Tree Explorer backdrop (decorative only; the live canvas stays the semantic layer) | 1600×1200, 900×1200 |
| `st-redesign-a1-arbor-plate-hell` | Hell variant of the same | 1600×1200, 900×1200 — **must use the copy-clearance composition in `A1-COPY-CONTRAST.md`**; without it bone copy fails 7:1 at 861–1200 px |
| `st-redesign-a2-hall-stage` | Hall of Heroes stage (replaces the #1326 placeholder) | 2560×1440, 900×1200 |
| `st-redesign-a5-keystone-ygg` / `-arbor` | Observatory keystone | 112/192/320 WebP + flat SVG fallback |

Read them with `git -C ~/gaia-research fetch origin pull/338/head:pr338` then `git -C ~/gaia-research show pr338:<path>`. Copy bytes unchanged into `docs/assets/` (WebP and SVG only) and record each file's SHA-256 against the #338 bytes in your handoff. Do not edit gaia-research.

Stamp status: all five are Terra-PASSed but still `candidate`; the stamp is pending. Wire them anyway; the founder accepts or vetoes the whole website at the single integration PR. Keep each asset behind one swap point so a veto is a one-line change.

**Not produced, keep fallbacks:** A3 Observatory floor (optional), A4 bespoke cameos (default is reuse of approved art), R1–R3 Rive (follow-up), Blender canon (follow-up). R1's fallback stays the prototype's static SVG lens glyphs.
