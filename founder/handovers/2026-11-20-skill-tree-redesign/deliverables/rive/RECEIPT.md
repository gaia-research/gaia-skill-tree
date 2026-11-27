# Rive deliverables R1–R3 — receipt

Issue #2483 · campaign #2527 · lane P1-RIVE · contract `../../rive-claude-local.md`.
Base `dev/november-2026-cosmetics`. No wiring; nothing under `docs/`.

## R1 · Lens glyph morph — BLOCKED on founder decision (Rive splash on every build on this plan; CLI build strips state names). Terra run 2 FAIL ([TERRA-R1-run2.md](TERRA-R1-run2.md))

- **File (outside git, withdrawn for Rive branding — see the lane handoff founder note):** `~/Documents/gaia-rive-builds/lens-glyph-publish-6a44e222.riv`, SHA-256 `6a44e222569c993632fb77c5af7073c6a314fa0d4c86ac4c5d26bb0425ff53ef` (34,191 bytes). It carries artboards `lens-glyph-48`, `lens-glyph-24` and `lens-glyph-18`, each with its own `lens` machine, plus Rive's watermark artboards. It replaces the 17 KB `8c041a7d…` export, which held only `lens-glyph-48`.
- **How it was built:** `rive create --from-remote-file=2756381` into a scratch project, then `rive <dir> --publish=local` (CLI 1.11.0, unsigned, no scripts, watermarked per the workspace plan). The editor runtime export (MCP `export_file`, and the founder's app export, byte-identical) writes only the first artboard. The cloud file itself has all three.
- **Source (master, outside git):** Rive editor file id `2756381` ("Untitled", founder account), built through the Rive MCP. No `.rev` backup in git.
- **State machine** `lens` on artboard `lens-glyph-48`: states `ygg_idle`, `to_arbor`, `arbor_idle`, `to_ygg`. Entry goes to `ygg_idle` (`isArbor == false`) or straight to `arbor_idle` (`isArbor == true`); `to_*` exit at 100 % into the idle.
- **Input:** view model `LensGlyph`, Boolean `isArbor`. Colour slots: `colorYgg`, `colorArbor` (colour properties bound to the two strokes). The default instance holds neutral black `#000000` for both slots; no accent colour is baked into the file. The page binds both slots to the accent tokens at runtime.
- **Motion:** 600 ms (36 frames at 60 fps), cubic-bezier(0.16, 1, 0.3, 1) expo-out on every key. Strokes only: two stroke shapes (`ink-ygg`, round caps; `ink-arbor`, square caps and miter joins) morph the same vertices. `ink-arbor` cross-fades over `ink-ygg`, so each idle shows exactly one prototype stroke style. Mapping: trunk extends 12.5 → 3.5; the left upper and left lower curves fold into Arbor's left branch; the right upper curve becomes the right upper branch; the top sprout slides down into the right lower branch.
- **Sizes:** geometry lives in 24-unit space inside the group `glyph`, scaled 200 % / 100 % / 75 %. The editor file has three artboards: `lens-glyph-48`, `lens-glyph-24` and `lens-glyph-18`. The 18 and 24 posters and the 18 px mono proof were first rendered from the 48 artboard scaled down. Re-rendered from the real `lens-glyph-24` and `lens-glyph-18` artboards of the new `.riv`, they are pixel-identical: max channel difference 0 on all six posters, and 0 on the mono proof. So the committed images stand as renders of the real artboards. The export also carries Rive's own `Watermark` / `NuRiveBrandmark01` / `NuRiveWordmark01` artboards; they do not draw on `lens-glyph-48`.

### Terra run 1 — FAIL ([TERRA-R1-run1.md](TERRA-R1-run1.md))

Blocking findings: (1) the 18 and 24 artboards are missing from the `.riv`; (2) machine types, keys and bindings could not be verified from the string table alone. Not self-accepted. Fix attempt: a freshly created artboard is not exported either (the export hash did not change), so the Rive MCP runtime export writes only the first artboard plus Rive's watermark artboards. (At the time: BLOCKED pending a founder export from the editor menu (Export → For Runtime, file id `2756381`), or say whether the account plan limits the export. If the menu export carries all three artboards, a fresh Terra run follows. For finding (2), the next run will get the runtime-render harness (canvas-advanced) so it can play the file itself.)

**Finding (1) resolved (2026-11-27).** The founder's menu export (`8c041a7d…`) was byte-identical to the MCP export, so the editor runtime export on this plan writes only the first artboard. This was not a missing manual step. The cloud file has all three artboards (`rive inspect` of the pulled project). `rive --publish=local` writes all three into the new `.riv` above. Finding (2) is addressed by giving run 2 the runtime harness (`/tmp/rive-r1/rt/render.html`, canvas-advanced), so the machine can be played rather than inferred from strings.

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

## R2 · Milim field-note idle — NOT POSSIBLE AS SPECIFIED: the Milim master has no glance state (per contract, nothing drawn)

Master check (2026-11-27, after the founder's `rive login`; workspace Gaia Research 1661576): `rive ls` lists the master `milim` (file 2612098, project Personal Files 2003179). It was downloaded read-only with `rive create --from-remote-file=2612098` into `/tmp` (outside git, never pushed) and inspected with `rive inspect --summary` plus its scene markup. Artboard `Milim` has one state machine with 14 layers: arms, arms-l, blink, breath, expression, gesture, hair-l, hair-r, head, strings, sway, tilt, tips-l and tips-r. It has 26 linear animations: blink-a…d, blink-park, expr-*, gesture-*, idle-* and look-x/look-y. The view model has `lookX`, `lookY`, `expression`, `greet`, `point` and `celebrate`. The only gaze mechanism is the `look` joystick (look-x/look-y), driven continuously by `lookX`/`lookY`. **There is no `look_up`, glance or one-shot look state or trigger in the master.** That matches the local exports: `~/milim-rive-scratch/milim-webp.riv` (SHA-256 prefix `308fabbd4c75280c`) and the file below. This is the final R2 verdict: it is reported, not drawn.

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

## R3 · Lucy at rest — produced by reuse; Terra run 1 PASS ([TERRA-R3-run1.md](TERRA-R3-run1.md))

The go is the founder ruling in CAMPAIGN.md @ fe5fa35e7: reuse only, the existing Lucy master, zero_idle, eyes closed, no eye flare, no new art. Nothing was drawn, renamed or edited, and the master was not modified.

**Source and provenance.**

- Master: `lucy-zero` (file 2701927, project Personal Files 2003179). The account also holds the combined `lucy` (2702457) and `lucy-heaven/hell/ultra`.
- The master was downloaded read-only (`rive create --from-remote-file=2701927` into `/tmp`, chmod a-w, never pushed).
- The committed `.riv` is the existing runtime build `~/lucy/rig/project-zero/build/lucy-zero.riv`. It is the same bytes as `~/lucy/viewer/candidates/lucy-zero-ae101fd478.riv`.
- Proof that it is the master:
  - `rive inspect --json` of the master and of `~/lucy/rig/project-zero` give the same canonical artboard hash, `245e5e11ad5abbcb303eb5f919e11f2388e0a0b11bf3733246f94bd811041e31`. The hash ignores ids and line numbers; the only root difference is an editor `Space` object.
  - All 10 master image assets are embedded byte-for-byte in the `.riv`.

**Machine (as in the master).**

- Artboard `Lucy`, 2304 × 3328.
- State machine `Lucy`: one layer `idle`, entry → `zero-idle`.
- `zero-idle` is a 1440-frame loop at 60 fps (24 s).
- No inputs, no triggers, no view model.
- The contract's name `zero_idle` maps to the master's animation `zero-idle`. It was not renamed, because this is reuse only.

**Checks.**

- No eye flare: the master has no eye or glow asset. Its images are aura, body, ember, flame-near-0..2, flame-near-shadow, spark, star-far and star-near. The bones `FlareFar` and `FlareNear` drive flame flares, not the eyes.
- Eyes closed: confirmed on a 1024 px render (frame 0) at the runtime.
- Never mirrored: no negative `scaleX` or `scaleY` anywhere in the resolved master scene.
- Rendered with `@rive-app/canvas-advanced`:
  - the runtime reports state `zero-idle`, with no inputs;
  - mean pixel motion between t = 0 and t = 12 s is 1.08/255, so the motion is barely there.

**Files** (in this folder):

| File | Bytes | SHA-256 |
|---|---|---|
| `lucy-zero.riv` — outside git, reuse of `~/lucy/rig/project-zero/build/lucy-zero.riv` (not duplicated into git) | 1,228,499 | `ae101fd4781c35bc6878e83bf02ff28e16349ec7068a52e014ea50e624953d5b` |
| `lucy-zero-96@2x-poster.webp` (96 px tall at 2× = 133 × 192, lossless; also the reduced-motion static) | 30,442 | `da2b023066b3ff98544a9edb67c57fa00c6be2124a490b7d323c0e775213530c` |
| `lucy-zero-384-zero_idle.webm` (266 × 384, 30 fps, 24 s full loop, VP9 + alpha) | 867,935 | `c33f24f56b7d78b74af55707db0340d61d5ff898770c24e7dcf458bd2170da41` |

**Fallback.** The v5 Zero delivery WebP is `~/lucy/authority/v5/delivery/lucy-zero.webp` (2048 × 3072, SHA-256 `89e88e3c0a694b21bd567963682184c1f8f2aadebd133c08855f8a87f9350871`). It is referenced, not copied; wiring it is the consumer's job (no wiring in this lane).

## Stamps

<!-- Stamp lines are added by the stamping seat only. -->
