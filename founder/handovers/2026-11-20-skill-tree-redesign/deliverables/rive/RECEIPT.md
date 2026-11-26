# Rive deliverables R1–R3 — receipt

Issue #2483 · campaign #2527 · lane P1-RIVE · contract `../../rive-claude-local.md`.
Base `dev/november-2026-cosmetics`. No wiring; nothing under `docs/`.

## R1 · Lens glyph morph — produced; Terra run 1 FAIL; BLOCKED on the 24/18 export

- **File:** `lens-glyph.riv`, SHA-256 `8c041a7d6618c74d3242901a33f791161a876e388f1c58f59b99dfc518bfca12` (17 KB runtime export).
- **Source (master, outside git):** Rive editor file id `2756381` ("Untitled", founder account), built through the Rive MCP. No `.rev` backup in git.
- **State machine** `lens` on artboard `lens-glyph-48`: states `ygg_idle`, `to_arbor`, `arbor_idle`, `to_ygg`. Entry goes to `ygg_idle` (`isArbor == false`) or straight to `arbor_idle` (`isArbor == true`); `to_*` exit at 100 % into the idle.
- **Input:** view model `LensGlyph`, Boolean `isArbor`. Colour slots: `colorYgg`, `colorArbor` (colour properties bound to the two strokes). The default instance holds neutral black `#000000` for both slots; no accent colour is baked into the file. The page binds both slots to the accent tokens at runtime.
- **Motion:** 600 ms (36 frames at 60 fps), cubic-bezier(0.16, 1, 0.3, 1) expo-out on every key. Strokes only: two stroke shapes (`ink-ygg`, round caps; `ink-arbor`, square caps and miter joins) morph the same vertices. `ink-arbor` cross-fades over `ink-ygg`, so each idle shows exactly one prototype stroke style. Mapping: trunk extends 12.5 → 3.5; the left upper and left lower curves fold into Arbor's left branch; the right upper curve becomes the right upper branch; the top sprout slides down into the right lower branch.
- **Sizes:** geometry lives in 24-unit space inside the group `glyph`, scaled 200 % / 100 % / 75 %. The editor file has three artboards: `lens-glyph-48`, `lens-glyph-24` and `lens-glyph-18`. **Known gap:** the MCP runtime export emitted only `lens-glyph-48`; the duplicated 24 and 18 artboards were not written into the `.riv`. The 18 and 24 posters are the 48 artboard rendered at those sizes; its geometry is identical, because the 24 and 18 artboards are scaled copies. The export also carries Rive's own `Watermark` / `NuRiveBrandmark01` / `NuRiveWordmark01` artboards; they do not draw on `lens-glyph-48`.

### Terra run 1 — FAIL ([TERRA-R1-run1.md](TERRA-R1-run1.md))

Blocking findings: (1) the 18 and 24 artboards are missing from the `.riv`; (2) machine types, keys and bindings could not be verified from the string table alone. Not self-accepted. Fix attempt: a freshly created artboard is not exported either (the export hash did not change), so the Rive MCP runtime export writes only the first artboard plus Rive's watermark artboards. **BLOCKED:** the founder must export from the editor menu (Export → For Runtime, file id `2756381`), or say whether the account plan limits the export. If the menu export carries all three artboards, a fresh Terra run follows. For finding (2), the next run will get the runtime-render harness (canvas-advanced) so it can play the file itself.

### Evidence

| File | SHA-256 |
|---|---|
| `lens-glyph-48-ygg_idle@2x.webp` | `cf0dcfb3cf94b2aaff65844c4c3fcb3e830c232e9435fd9fa53be393f8f56eeb` |
| `lens-glyph-48-arbor_idle@2x.webp` | `a95a2faa0d816334935fd10451ac8904ef23f9d2fa3651732f509c9b280c8ea6` |
| `lens-glyph-24-ygg_idle@2x.webp` | `9dd7b2bec6e01962f519b0a7341fe56659ead5d4525f0f54f087eb7ed688ad52` |
| `lens-glyph-24-arbor_idle@2x.webp` | `5136d67c4f617aa507d6707d73d63a897868858c1a4ecf3c2478c4e2d5261922` |
| `lens-glyph-18-ygg_idle@2x.webp` | `497d70a63c6cc8139035ed70eccef84143e55c023f98feacf798b2ec02dc0a81` |
| `lens-glyph-18-arbor_idle@2x.webp` | `87d85c00bc83ab506a7453f1fdd1fafcd09ce28ff6c8f0271f0cd1606aa6c0a6` |
| `lens-glyph-48@8x-to_arbor.webm` (50 KB, 0.75 s, VP9 + alpha) | `375cd275eb7c47e129969beeee6eda2fa3c25aef63a1f4d32d59c109e91bb3a2` |
| `lens-glyph-48@8x-to_ygg.webm` (65 KB) | `51713ecb6b1e3a8d2021483c11de5ff50cb7119c8f16eb1278cdd3a444d31d1c` |
| `lens-glyph-overlay-48@8x.webp` (prototype SVG = red, Rive = blue, overlap = black) | `20371b166a354f8a1ea1f4ce8ad56ebbd5dd7326ddac6db139d20c5db6435bff` |
| `lens-glyph-18-mono-1x-nearest8x.webp` (18 px 1× render, black, nearest-neighbour ×8) | `6266b5be30d075e77496d48b560eb6cf507c1b99a1aeec4addc4e1378c2522b3` |

Render method: `@rive-app/canvas-advanced` in Chrome, playing state machine `lens` (posters and recording frames). The prototype paths were drawn with Canvas `Path2D` at the same stroke width, caps and joins (`Main.dc.html` `.ln-ygg` / `.ln-arbor`).

### Acceptance

| Check | Result |
|---|---|
| Both idles overlay the prototype SVGs within 0.5 px at 48 px | **Pass.** At 8× (384 px) the 50 %-coverage masks differ by 37 px for `ygg_idle`, with a maximum distance to the SVG edge of 0.125 px at 48 px; `arbor_idle` differs by 0 px. The 48 px 1× alpha mean difference is 0.0025 (Ygg) and 0.0 (Arbor). |
| Endpoints never overshoot | **Pass by construction.** Every key uses cubic-bezier(0.16, 1, 0.3, 1); both y control values are 1, so progress is monotone in [0, 1] and every vertex stays on the segment between its two idle positions. |
| Legible in monochrome at 18 px | See `lens-glyph-18-mono-1x-nearest8x.webp`; left to Terra. |
| State machine runs | `simulateStateMachine`: Entry → `ygg_idle` → (`isArbor`) `to_arbor` (36 frames) → `arbor_idle` → `to_ygg` (36 frames) → `ygg_idle`; Entry with `isArbor=true` → `arbor_idle`. Checked on the 48 and 18 artboards. |
| Strokes only, no baked colour | Strokes only. Both stroke colours are data-bound; the default instance is neutral black. |

## R2 · Milim field-note idle — BLOCKED: no glance state (per contract, nothing drawn); master check BLOCKED on Rive login

Recheck (Lead, 2026-11-27): the local exports `~/milim-rive-scratch/milim-webp.riv` (SHA-256 prefix `308fabbd4c75280c`) and `milim-5aea2675a1.riv` both contain only the `HeadLook` / `lookX` / `lookY` / `look-x` / `look-y` gaze controls; neither has a `look_up`, glance or other one-shot glance state. `rive update` → 1.11.0; `rive whoami` → `Not logged in`, so the Milim master in the founder's Rive account was not checked. **Founder step:** run `~/.rive/bin/rive login`. The final R2 verdict waits on that check.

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

## R3 · Lucy at rest — NOT STARTED (go received; held)

Founder ruling recorded in CAMPAIGN.md @ fe5fa35e7: go on the contract's terms, after R1. It is held for two reasons. R1 is still blocked. The Lucy master is in the founder's Rive account, behind the same `rive login`. The local candidate `~/lucy/viewer/candidates/lucy-zero-ae101fd478.riv` exists. The Lead also asked for cost restraint (Claude weekly quota near 94 %).

## Stamps

<!-- Stamp lines are added by the stamping seat only. -->
