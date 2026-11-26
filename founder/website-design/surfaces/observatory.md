# Surface: The Observatory (`/#ecosystem`)

**Prototype boards:** `founder/handovers/2026-11-20-skill-tree-redesign/prototype/project/Observatory.dc.html`, `Home.dc.html` (`#obs-h`), `Main.dc.html`
**Live route today:** `/#ecosystem` (`docs/index.html` L644–687)
**Related canon & issues:** `DESIGN.md` § E5, [#2482](https://github.com/gaia-research/gaia-skill-tree/issues/2482) (A3, A4, A5), [#2483](https://github.com/gaia-research/gaia-skill-tree/issues/2483) (R2, R3)
**Data snapshot:** **17 Nov 2026** (`founder/handovers/2026-11-20-skill-tree-redesign/prototype/README.md`)

---

## 1. Purpose

Visitors enter **The Observatory** (`One house, three rooms`) to understand how Gaia's three public spaces relate—**Gaia Skill Tree** (`gaiaskilltree.com`, the permanent capability record), **Gaia Research** (`research.gaiaskilltree.com`, benchmarks and methodology), and **Gaia Skill Heaven** (the runtime that summons one skill without installing)—and to step directly into each sibling room. Per `DESIGN.md` § E5 and `Observatory.dc.html` L171, rooms never import content or schema across repositories: only hyperlinks and sibling lockups cross the threshold.

## 2. Today

Today there is no dedicated Observatory page. Instead, `docs/index.html` L644–687 renders `#ecosystem` (`"Gaia is three names"`), a 3-column `.eco-row` text-card pointer (`Room 01 · The laboratory`, `Room 02 · You are here`, `Room 03 · The runtime umbrella`) plus a `Read the ecosystem explainer ↗` ghost button linking out to `research.gaiaskilltree.com/about`. In `docs/js/site-nav.js`, `More` links directly off-site via `The Gaia ecosystem ↗`.

## 3. Approved design

The redesign replaces the homepage text cards with a compact **Observatory threshold** (`Home.dc.html` L525–537) and routes `Enter the Observatory` and `More · Gaia · The Observatory` to a dedicated interactive **Observatory** surface (`Observatory.dc.html` L97–175):

### Homepage threshold (`Home.dc.html` L525–537)

- `.section-tight` (`aria-labelledby="obs-h"`) titled `One house, three rooms` with trailing `Enter the Observatory` `.link` above `.threshold`: 3 equal `.aperture` columns, each displaying a vertical room-lit `.slit`, host `.hud`, `EB Garamond` room name, and 1-sentence summary.

### Dedicated Observatory page (`Observatory.dc.html`)

1. **Observatory stage (`.obs`, `6fr 5fr`, `gap: clamp(2rem, 5cqi, 4.5rem)`):**
   - **Left — Rotating SVG Dome & Central Keystone (`.dome-wrap`, max-width `640px`):**
     - Circular `viewBox="0 0 600 600"` plan with concentric compass rings (`r=282`, `270`, dashed `190`, `110`), `60` perimeter ticks (every `6°`, longer every `30°`), bottom viewer pointer triangle (`M300 556 L292 572 H308 Z`), and `3` clickable/keyboard-focusable slit apertures (`g.slit` at `180°`, `300°`, `60°`, `36×150` rounded slots at `x=282 y=34 rx=18`). Selecting a room rotates `.rot` (`1.4s var(--ease-io)`) by shortest-path delta (`((target - cur) % 360 + 540) % 360 - 180`) so the active slit faces the bottom viewer pointer (`Observatory.dc.html` L221–226).
     - **Central Diamond Seal keystone (`.dome-center` / `.keystone`, Round 3 founder ruling, `Brief.dc.html` L180, L186–192):** Lit, beveled, extruded Diamond Seal (`--s: 21.5cqi`, targeting `90–160 px` at desktop dome scale) built from layered depth planes (`KS_OUTER` `11` planes `0` to `-22`, `KS_INNER` `5` planes `-5` to `-16`, `KS_G` `7` planes `2` to `-16`), radial field, metallic bevels (`.f1`–`.f4`), `12s` breathing `.ks-glow`, cast shadow `.ks-cast`, `12s` diagonal `.ks-sheen` sweep, gentle `.ks-sway`, pointer-tracked `.ks-tilt` on desktop (`±10°` Y / `±8°` X), `"GAIA"` `.ks-word`, and `.ks-rule`.
       - **Geometry & light contract (`Brief.dc.html` L189–191, `image-assets-codex-sol.md` L223–242):** Front view (`<= 8°` tilt), key light from upper left, soft fill from lower right, raised `"G"` in `EB Garamond` SemiBold over recessed metal. Prototype markup draws an extra inner square inside the seal; asset brief **A5** explicitly mandates canonical `docs/assets/marks/diamond-seal.svg` (`M 32 4 L 60 32 L 32 60 L 4 32 Z` on a `64`-unit grid) with **no extra inner square**.
   - **Right — Active Room Window & Detail (`.room`, L143–157):**
     - `.plate` (`The Observatory · {{cur.host}}`), arched `.window` (`border-radius: 150px 150px 10px 10px`, `height: 300px`) filled with room lighting and optional background/figure layer, `.swatch` color strip, `.h2` title, `.lede`, `.small` explanation, and `.bridge` room link in `--room-c`.
     - **Room lighting & accents (`Observatory.dc.html` L102–104, L178–187; `DESIGN.md` E5; `atlas.css` L29–31):**

| Room | Aperture angle | Room lighting & accent tokens | Window visual (`Observatory.dc.html` L145–150) |
|---|---|---|---|
| **Gaia Skill Tree** (`gaiaskilltree.com`) | `180°` | Yggdrasil / Apex Gold (`oklch(0.80 0.115 82)`, `#fbbf24`, `#e3b662`, `#ebe7df`; `DESIGN.md` E5 `#d4a853`) | World Tree raster (`yggdrasil-backdrop-941.webp`, `height: 360px`) |
| **Gaia Research** (`research.gaiaskilltree.com`) | `300°` | Rimuru-Blue (`--research-blue` `#38bdf8`) & Milim-Pink (`--research-pink` `#ec4899`) over `#0b1220` | Milim poster (`milim.riv` poster, `96 px` tall) when `presence === 'quiet'` |
| **Gaia Skill Heaven** (`Skill Heaven`) | `60°` | Split prism (`--prism-violet` `#a58ae0`, `--prism-blue` `#6f96d8`, `--prism-cyan` `#5fc2d6`, `--prism-rose` `#e094c8`; `DESIGN.md` E5 `#c084fc`) | Zero-state Lucy (`lucy.riv` v5 Zero delivery, `96 px` tall) when `presence === 'quiet'` |

2. **Bottom Room Selector & Presence Control (`.rooms-list` + `.wrapx`, L160–174):**
   - 3-column `.rooms-list` buttons (`aria-pressed`, `--room-c` active underline + 7% tint), cross-room boundary note (*"Each room keeps its own light. A link into another room takes that room's colour. Nothing is imported across rooms: hyperlinks and sibling lockups only."*), and the **`Character presence` `.seg` toggle (`Quiet` | `Off`)**. Choosing `Off` hides both character figures while keeping room lights and the dome active.

---

## 4. Data

`Observatory.dc.html` and Home `#obs-h` are architectural navigation surfaces driven by static room definitions (`ROOMS`, L178–188) and canonical sibling links (`DESIGN.md` E5, `docs/index.html` L644–670) on the **17 Nov 2026** snapshot (`prototype/README.md`). No registry graph JSON, Trust Magnitude count, or cross-repo feed is fetched. When `presence === 'off'` or character assets are unavailable/unapproved, `.window` displays pure room lighting with no empty image boxes.

## 5. Yggdrasil and Arbor

Per `../EXPERIENCE-MANIFESTS.md` §4A–B, both the Home threshold (`#obs-h`) and The Observatory page are `shared` across Yggdrasil IV and Arbor I:

- **World-adapted keystone & typography (`Observatory.dc.html` L50–55, L80):** Under `[data-world="arbor"]`, `.keystone` shifts from warm Yggdrasil gold (`--ks-f1`..`--ks-f4` hue `62–90`, `--ks-glow: oklch(0.80 0.13 82 / .30)`) to cooler green-teal metal (`--ks-f1`..`--ks-f4` hue `150–200`, `--ks-glow: oklch(0.74 0.14 152 / .26)`), matching **A5 (`st-redesign-a5-keystone-arbor`)** with **zero gold in Arbor's keystone** (`image-assets-codex-sol.md` L260). `.ks-word` swaps to condensed `Bricolage Grotesque` (`75%` stretch, `650` weight), and `.plate` switches its `.pl-sep` to a flat dash.
- **Invariant room accents:** Skill Tree, Gaia Research, and Skill Heaven room lights keep their own room accents in both lenses; Arbor never recolors Research or Skill Heaven green.

## 6. Phone

At `390 px` (`Observatory.dc.html` L18, L37, `Home.dc.html` L131):

| Container breakpoint | Element | 390 px Behavior |
|---|---|---|
| `<= 960px` | `.obs` | Stacks `.dome-wrap` above `.room` (`1fr`); `.keystone` scales proportionally via `--s: 21.5cqi` (`Observatory.dc.html` L18, L43). |
| `<= 760px` | `.rooms-list` | Collapses from 3 columns to `1fr` with `border-top: 1px solid var(--line)` dividers (`L37`). |
| `<= 760px` | Home `#obs-h` `.threshold` | Collapses the 3-aperture homepage closing strip from 3 columns to `1fr` (`Home.dc.html` L131). |
| Narrow widths | `.wrapx`, `.window` | Wraps `Character presence` `.seg` cleanly below the cross-room note (`L170–173`); `.window` preserves its `300 px` arched frame. |

## 7. Accessibility and motion

Shared accessibility and motion rules live in `../MOTION-AND-ACCESS.md` (forthcoming under `#2484`). Surface-specific contracts (`Observatory.dc.html` L89–94, L100–172, L199–218):

- **Keyboard & ARIA:** Dome SVG carries `role="group" aria-label="The Observatory: three apertures"`; each `<g class="slit">` carries `tabindex="0"`, `role="button"`, `aria-label="Face <Room>"`, Enter/Space activation, and `:focus-visible .slit-rim` focus outline (`var(--sel)`); `.rooms-list` (`role="group" aria-label="Choose a room"`) and `Character presence` (`role="group" aria-label="Character presence"`) use `aria-pressed`; `.ks-stage`, `.ks-rule`, and `.swatch` carry `aria-hidden="true"`; character `<img>` tags include explicit `alt` descriptions.
- **Reduced motion & pointer gating:** Desktop pointer tilt (`.ks-tilt`) activates only under `(hover: hover) and (pointer: fine)` and `(prefers-reduced-motion: no-preference)`. Under `@media (prefers-reduced-motion: reduce)`, `.ks-sway`, `.ks-glow`, `.ks-cast`, and `.ks-sheen i` animations stop, `.ks-tilt` disables transitions, the keystone rests still (`rotateY(-14deg) rotateX(9deg)`), and Rive **R2** / **R3** fall back to static posters (`rive-claude-local.md` L72, L94).

## 8. Entrypoints

Per `docs/agents/design-entrypoints.md`, `docs/agents/fixed-nav-clearance.md`, and `docs/agents/frontend-known-issues.md`:

- **Nav & Footer (`Main.dc.html` L106, L130, L208):** `More · Gaia · The Observatory` (`One house, three rooms`) and mobile `.sheet` (`The Observatory`) replace the direct external bounce (`The Gaia ecosystem ↗`), while Footer `Gaia · The Gaia ecosystem` links here.
- **Homepage (`Home.dc.html` L525–537):** `#obs-h` threshold band (`Enter the Observatory`) closes both Yggdrasil and Arbor homepages.
- **`docs/js/mounts.js`, clearance & cache-busting:** If The Observatory ships as `docs/observatory/index.html`, `'observatory'` MUST be added to `window.GAIA_MOUNTS` (`docs/js/mounts.js`) and `mounts.js` loaded before `site-nav.js` (Guard D), the outermost container must clear the fixed nav on the `5rem`/`8rem` ladder (`docs/agents/fixed-nav-clearance.md`), and the page must register in `build_html_cache_busting()` (`scripts/build_docs.py`).

## 9. Bridge and deferred states

Per `docs/agents/deferred-surface-convention.md`:

- Live `/#ecosystem` continues to hold the 3-card pointer until Observatory wiring lands.
- On production `main`, until **A5** (`st-redesign-a5-keystone-ygg` / `-arbor`, Terra PASS on `gaia-research` #338) receives its Phase I preview stamp, the keystone uses the flat `diamond-seal.svg` / CSS layered stand-in; on the controlled Phase I dev preview branch (`dev/november-2026-cosmetics`), eligible Terra-verified **A5** MAY stage in situ for founder preview inspection; while **R2** (`milim.riv` `look_up`) and **R3** (`lucy.riv` `zero_idle`) remain **On hold** (Opus-only per 2026-11-26 ruling; `#2483`), character presence uses the approved static `milim.riv` poster / `lucy` v5 behind `Quiet` only if owner-approved, or defaults cleanly to `Off` without broken frames.

## 10. Assets

Per `Handoff.dc.html`, `image-assets-codex-sol.md`, `rive-claude-local.md`, `Brief.dc.html` L186–198, and `prototype/BLOBS.md` (canonical index in `../ASSET-REGISTER.md`):

| Asset ID / Blob | Role in Observatory | Format & Constraints | Status | Fallback |
|---|---|---|---|---|
| **A5** (`st-redesign-a5-keystone-ygg`, `-arbor`) | Central `90–160 px` dome keystone (`#2482`) | Transparent `2×` WebP at `160`, `96`, `56 px` per world + 2-tone SVG; strictly `docs/assets/marks/diamond-seal.svg` (**NO extra inner square**; Arbor uses no gold) | **Candidate** (Terra PASS, `gaia-research` #338; preview stamp pending) | Flat `diamond-seal.svg` / CSS bevel stand-in |
| **A3** (`st-redesign-a3-observatory-floor`) | Optional stone floor & 3 room beams behind dome SVG | `3000×3000` master, `1600×1600` WebP; 3 beams aligned to Observatory slits (`180°`, `300°`, `60°` CSS clockwise-from-top, equivalent to `0°`, `120°`, `240°` measured from bottom `6 o'clock` viewer pointer); clear center | **Unstamped candidate / On hold** (prior `gaia-research` `#343` @ `7198243` Terra PASS is on hold: `#343` reopened per 2026-11-27 founder ruling `'only WebP enters git'`, `P1-ART.update-2`, `CAMPAIGN.md` L149 & L178, to strip PNG masters from branch history and undergo a fresh Terra re-check on the rewritten head — prior `7198243` PASS does not cover the rewritten head; pending history rewrite + Terra re-check + Phase I preview accept or waive) | Dark `--ground` + subtle SVG `#floorglow` |
| **A4 / R2** (`milim.riv`, blob `addaa4effaafea78fe4b3a07bbc383bb`) | Research room `96 px` figure (`idle` → `look_up` → `idle`, `#2483`) | Prototype uses poster of approved `milim.riv` (`gaia-research/public/milim`); Rive `#2483` is Opus-only on hold per 2026-11-26 ruling | **On hold** (Opus-only per 2026-11-26 ruling; fallback static `milim.riv` poster ships) | Static `milim.riv` poster WebP / `Off` |
| **A4 / R3** (`lucy.riv`, blob `d8f31bcadb5931e0f57b0f6a21876e73`) | Skill Heaven `96 px` figure (`zero_idle`, eyes closed, no eye flare, `#2483`) | Prototype uses `lucy` v5 Zero delivery behind `Quiet` only; Rive `#2483` is Opus-only on hold per 2026-11-26 ruling and nothing on file approves Lucy on Skill Tree | **On hold / Blocked** (Opus-only per 2026-11-26 ruling; requires owner approval) | Omit figure / `Off` (static `lucy` v5 behind `Quiet` only if owner-approved) |
| `6a2d8698de517f2560e94464141478fb` | Skill Tree `.window` backdrop | `docs/assets/world-tree/yggdrasil-backdrop-941.webp` | Approved & unchanged | Gold radial `.light` |

**Character governance (`Handoff.dc.html` L89–94, `image-assets-codex-sol.md` L196–212, `rive-claude-local.md` L15–18):**
- If bespoke cameos were ever approved under **A4**, Milim must pass `marketing-tasks/MILIM.md` face settei checks and Lucy must match `LUCY_CANONICAL_CHARACTER_SHEET.md` Zero state (seated, eyes closed, no wings, one katana; never horns, armour, boots, or eye flare).
- Neither character may appear in new costumes, story poses, lore clues, or as a Skill Tree ambassador (`Handoff.dc.html` L93).

## 11. Open questions

1. **A3 preview accept or waive (`st-redesign-a3-observatory-floor`):** Prior candidate `gaia-research` PR `#343` @ `7198243` Terra PASS is **on hold** because `#343` was reopened by the 2026-11-27 founder ruling (`'only WebP enters git'`, `P1-ART.update-2`, `CAMPAIGN.md` L149 & L178) to strip PNG masters from branch history and undergo a fresh Terra re-check on the rewritten head (prior `7198243` PASS does not cover the rewritten head); A3 remains an unstamped candidate pending history rewrite + Terra re-check + Phase I preview accept or waive (`image-assets-codex-sol.md` L162, `design-docs-agy.md` L155).
2. **R2 / R3 Rive hold & owner approval (`#2483`):** Both **R2** (`milim.riv` `look_up`) and **R3** (`lucy.riv` `zero_idle`) are **On hold** (Opus-only per 2026-11-26 ruling); fallback static `milim.riv` poster / `lucy` v5 ships behind `Quiet` **only if owner-approved** (`Brief.dc.html` L198, `rive-claude-local.md` L68, L81).
3. **28 px navigation use of A5 keystone:** Whether rendered Diamond Seal **A5** (`Candidate`, Terra PASS, `gaia-research` #338) will later replace the `28 px` header seal in `Main.dc.html` (deferred and not requested in A5; `Brief.dc.html` L188, `image-assets-codex-sol.md` L221).

## 12. Acceptance

A later wiring PR for The Observatory passes when verified at `1440 px` and `390 px` in both worlds:

1. **Dome & room switching:** Clicking or activating (`Enter`/`Space`) each of the 3 SVG apertures or `.rooms-list` buttons rotates the dome smoothly to face the viewer, updates `.window`, `.swatch`, copy, and `.bridge` link with exact room accents (`oklch(0.80 0.115 82)` / `#d4a853`, `#38bdf8`/`#ec4899`, `#a58ae0`/`#5fc2d6`/`#e094c8`), and imports zero cross-repo data.
2. **Keystone & reduced motion:** Central **A5** keystone (`90–160 px`) matches canonical `diamond-seal.svg` (no extra inner square), switches cleanly between Yggdrasil gold and Arbor green-teal (no gold in Arbor), tracks pointer tilt on desktop hover only, and remains still under `prefers-reduced-motion: reduce`.
3. **Presence, phone & guards:** `Character presence` (`Quiet` | `Off`) toggles approved character figures cleanly (`R3` absent unless owner-approved); at `390 px`, `.obs`, `.rooms-list`, and Home `#obs-h` `.threshold` stack `1fr` cleanly; top-level shells clear fixed nav (`5rem`/`8rem`), and `check-lexicon.ts`, `check_nav_mounts.py`, and `check_html_sinks.py` exit `0`.
