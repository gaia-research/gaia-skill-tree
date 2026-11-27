# P1-RIVE handoff — Rive deliverables R1–R3 (#2483)

**Status: BLOCKED — R1 needs one founder decision (Rive splash branding; see founder note, ledger L3/L5).** R2 is final (no glance state; nothing drawn). R3: Terra **PASS**. PR #2535 is a draft against `dev/november-2026-cosmetics`; it is not merged.

- PR: #2535 https://github.com/gaia-research/gaia-skill-tree/pull/2535
- Branch: `design/skill-tree-redesign-rive`. HEAD is the commit that carries this file (see `git log -1`).
- Receipt: `founder/handovers/2026-11-20-skill-tree-redesign/deliverables/rive/RECEIPT.md`
- Terra: `TERRA-R1-run1.md`, `TERRA-R1-run2.md` and `TERRA-R3-run1.md` in the same folder.

## Founder note — Rive plan limits (no plan or billing change made)

The workspace **Gaia Research (1661576)** is on a plan with the Rive splash screen. It is the only workspace on the account. Measured on 2026-11-27:

1. **One artboard per editor export.** Editor *Export → For Runtime* (the app menu, and the MCP `export_file`, byte-identical `8c041a7d…`) writes only the first artboard. The cloud file 2756381 has all three (18/24/48).
2. **Splash on every build.** Both the editor export and the CLI `rive --publish=local` build (which carries all three artboards, `6a44e222…`) contain Rive's `Watermark` / `NuRiveBrandmark01` / `NuRiveWordmark01` artboards.
   - The standard web runtime (`@rive-app/canvas` 2.55) plays a black Rive "R → RIVE" splash for about 1.5 s before the glyph appears: it shows at 0–700 ms and the glyph at 1500 ms on both builds.
   - The low-level `canvas-advanced` renderer that made the posters draws the artboard directly and shows no splash. So the committed posters are clean, but the `.riv` files are not.
   - The earlier Lucy and Milim runtime files (`lucy-zero-ae101fd478.riv`, `milim-5aea2675a1.riv`, the Skill Heaven `lucy-live` copy) carry no watermark artboards.

There is no branding-free `.riv` route on this plan, and removing or suppressing the splash would get around Rive's licence terms, so the lane does not do it. **Founder decision needed:**

- **(a)** Allow a plan or workspace without the splash. The lane then exports from the editor, which keeps the state names: all three artboards in one file if that plan allows it, or one file per size otherwise. Not via `rive --publish`, which strips the names (Terra L5).
- **(b)** Accept the splash on the lens glyph.
- **(c)** Ship R1 as a non-Rive asset instead (out of this lane's contract).

The watermarked build is kept outside git: `~/Documents/gaia-rive-builds/lens-glyph-publish-6a44e222.riv`.

## Per deliverable

- **R1 (lens glyph):**
  - The machine, geometry and proofs are done:
    - overlay ≤ 0.125 px at 48 px (Ygg), 0 px (Arbor);
    - mono legible at 18 px;
    - no baked colour (black slots, bound at runtime);
    - 600 ms expo-out.
  - The real 18 and 24 artboards render pixel-identical to the committed posters and mono proof (max difference 0).
  - **No `.riv` is in git** until the founder's branding decision.
  - Terra run 1 FAIL; run 2 FAIL on stripped names in the CLI build (L5). Both are escalated with branding.
- **R2 (Milim glance):**
  - The master `milim` (2612098) was checked read-only after login.
  - It has no glance or `look_up` state, only the continuous `lookX`/`lookY` joystick.
  - Final verdict: reported, nothing drawn.
- **R3 (Lucy at rest):**
  - Reuse of the `lucy-zero` master (2701927):
    - the canonical scene hash `245e5e11…` matches the rig that built `lucy-zero-ae101fd478.riv`;
    - all 10 images are byte-identical;
    - machine `Lucy` → `zero-idle` only, with no inputs.
  - The checks:
    - eyes closed;
    - no eye asset or eye flare;
    - no negative scale;
    - no watermark.
  - Committed: a 96 px poster at 2× (also the reduced-motion static) and a 24 s WebM (868 KB).

## Why the Lucy `.riv` is not in git

The brief keeps masters outside git with their SHA-256. The `lucy-zero` runtime file is not a master, but R3 is pure reuse: it would be a byte-for-byte duplicate (1.2 MB) of a build that already exists at `~/lucy/rig/project-zero/build/lucy-zero.riv` (= `~/lucy/viewer/candidates/lucy-zero-ae101fd478.riv`, SHA-256 `ae101fd4781c35bc6878e83bf02ff28e16349ec7068a52e014ea50e624953d5b`). The consumer takes it from its existing delivery path, and the lane does not wire it. Here it would only be a reference, so it stays outside git with its SHA-256. It was briefly committed in `52c3aba5e` and removed in the next commit.

## Decision ledger

Founder ruling 2026-11-27 ~17:35: after a Terra review, the lead decides per finding whether to fix, fix and re-review, or accept with a stated tolerance. Critical correctness, canon or safety findings are fixed or escalated, never silently tolerated.

| # | Finding | Decision | Reason |
|---|---|---|---|
| L1 | Terra R1 run 1 (1): 18/24 artboards missing from the `.riv` | **Fixed, re-reviewed (run 2)** | Root cause: the editor export writes only the first artboard on this plan. `rive --publish=local` from the pulled cloud file carries all three. |
| L2 | Terra R1 run 1 (2): machine and bindings not verifiable from strings | **Fixed, re-reviewed (run 2)** | Run 2 got the typed scene (`rive inspect --json` of the pulled file) and the runtime harness. |
| L3 | Lead: the `--publish` build shows Rive branding | **Escalated to founder** (founder note above); `.riv` withdrawn from git | Verified: a ~1.5 s splash in the standard web runtime. Every route on this plan, editor export included, carries it. Branding on a site asset is the founder's call; plan or billing is not the lane's to change. |
| L4 | Lead: why the 1.2 MB `lucy-zero.riv` is in git | **Removed from git**; SHA-256 recorded | It is a byte-identical reuse of an existing build, needed only for reference. |

| L5 | Terra R1 run 2 (1) **blocking**: the `--publish` build has blank animation and state names; `strings` finds none of `ygg_idle` / `arbor_idle` / `to_arbor` / `to_ygg` | **Escalated with L3**; that build is already withdrawn | Confirmed: the CLI publish strips names and has no flag to keep them, while the editor export keeps them (`8c041a7d…` carries all four). Machine behaviour is correct without names, because consumers drive `isArbor` and toggles worked on all three artboards in Terra's runtime test. But the contract names the states, so this is not tolerated. The shipping build must come from a route that keeps names and all three artboards without the splash; today that needs the founder's plan decision. |
| L6 | Terra R1 run 2 (2)–(5) non-blocking: artboards, machine, motion, colours, overlay (0.125 / 0 px), packaging, all 11 SHA-256s | **Accepted** | Independently reproduced by Terra; nothing to fix. |
| L7 | Terra R3 run 1: **PASS**, six non-blocking notes. (1) Terra did not decompile the whole `.riv` scene. (2) The animation is `zero-idle`, not `zero_idle`. | **Accepted with tolerance** | (1) Assets are byte-identical and the master and rig scenes match canonically. The `.riv` is the rig's own build: same SHA-256 as `~/lucy/rig/project-zero/build/lucy-zero.riv`. (2) Reuse only, so no rename; consumers use `zero-idle`, as the handoff states. |
| L8 | Process: both first Terra runs hung on the provider and were killed by the Lead | **Re-ran once each with a 10-minute cap**; both completed | Per the Lead's instruction; no further Terra loop. |

## Visual stamp

Founder ruling 2026-11-27 evening: visual work is approved by the Claude lead looking at the images, not by Terra. Stamped by the lane lead (`claude-opus-5-5`) on 2026-11-27. I opened every committed image with the Read tool as PNG copies (flattened, nearest-neighbour upscale), plus frame sheets decoded from the WebMs. The copies live in `/tmp/rive-view`, outside git.

| What I looked at | Width / world | Verdict | Changed after looking |
|---|---|---|---|
| `lens-glyph-{18,24,48}-{ygg,arbor}_idle@2x.webp` | 36 / 48 / 96 px, viewed at 8× / 6× / 3× on white, gold Ygg and green Arbor bound at render | **Approved.** Both marks read clearly at all three sizes. The Ygg curves stay smooth; the Arbor branches stay crisp and square. At 18 px the edges soften but the silhouette holds. | Nothing |
| `lens-glyph-overlay-48@8x.webp` | 384 px | **Approved.** The image is entirely black (overlap), with no red or blue, so the Rive marks match the stamped prototype. | Nothing |
| Arbor junctions (8× crop of the overlay) | 384 px | **Faithful to the stamp; tolerated.** Small square-cap nubs stick out past the trunk where the straight diagonals end on it (`ink-arbor`, `cap="square"`). They appear in the prototype too (overlay all black), so they are design, not a Rive artefact. They are faintly visible at 48 px and invisible at 24 and 18 px. Removing them would change the stamped design; that is the founder's call at preview, not mine. | Nothing |
| `lens-glyph-18-mono-1x-nearest8x.webp` | 18 px at 1× | **Approved with tolerance.** Ygg is legible. The Arbor trunk falls on a half pixel, so it renders grey, and the lower-right junction clumps into one dark cluster. It still reads as Arbor, which is the bar for 18 px mono. | Nothing |
| `lens-glyph-48@8x-to_{arbor,ygg}.webm`, 6 frames each at 8 fps | 384 px | **Approved.** The expo-out front-loads the motion, so the shape settles quickly. The cross-fade shows one style at each end. Only the first frame, mid-fade, shows both strokes overlapping, and that is the intended morph. The end frames match the idle posters. | Nothing |
| `lucy-zero-96@2x-poster.webp` | 133×192, viewed at 2× on dark `#202020` | **Approved.** Eyes closed, seated in seiza, sword across the lap, glow intact. Matches the canon "at rest" pose; no eye flare. | Nothing |
| `lucy-zero-384-zero_idle.webm`, one frame every 3 s across the 24 s loop | 384 px tall | **Approved for dark worlds.** The idle is subtle (breathing and hair), with no pops across the loop. The glow is designed for a dark ground; on a light page it washes out. If R3 is ever placed on a light world, the consumer should use the dark backdrop. | Nothing |

R2: nothing was rendered, so there is nothing to stamp. Earlier Terra reviews of visual items (R3 run 1, and the visual parts of R1) are kept as history. Under the new ruling, any further Terra run on this lane covers code or structure only. The founder's preview is still the final stamp before main.

## Verification receipt

- `rive inspect --summary/--json` of the pulled cloud files `lens` (2756381), `milim` (2612098) and `lucy-zero` (2701927). They were pulled read-only to `/tmp/rive-m` and never pushed.
- Runtime renders in Chrome via chrome-devtools:
  - `@rive-app/canvas-advanced` for the posters, proofs and Lucy frames;
  - `@rive-app/canvas` for the splash probe.
- `shasum -a 256` of every deliverable, listed in the receipt.
- Terra: `pi --model openai-codex/gpt-6.1-terra --thinking high --no-session -p …` with a 10-minute cap. R1 run 2: FAIL, one blocker (L5). R3 run 1: PASS.

## Seats used

- Lead and implementer: Claude Code, `claude-opus-5-5`.
- Verifier: Terra, `openai-codex/gpt-6.1-terra`, thinking high. Three runs in total: R1 run 1, R1 run 2, R3 run 1.
- No subagents.
