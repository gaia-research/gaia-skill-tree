# Motion and Accessibility Specification

- **Issue:** [#2484](https://github.com/gaia-research/gaia-skill-tree/issues/2484) (umbrella [#2527](https://github.com/gaia-research/gaia-skill-tree/issues/2527), epic [#2481](https://github.com/gaia-research/gaia-skill-tree/issues/2481))
- **Branch:** `docs/website-design-intent`
- **Status:** Design-intent specification for the approved **20 Nov 2026** redesign prototype (`founder/handovers/2026-11-20-skill-tree-redesign/prototype/`). **Describes and aligns; does not decide. No production wiring is authorized here.**
- **Data snapshot:** **17 Nov 2026** (`prototype/README.md`).

> **Internal naming note:** `Atlas.dc.html`, `atlas.css`, and `.atlas` are internal prototype file and CSS identifiers only. Never use `"Atlas"` or `"Living Atlas"` as a product or page name in visitor-facing copy; the public explorer is **Tree Explorer** (`Explore`).

---

## 1. Motion Rules & Grammar

### 1.1 Shared Easing Curves

Declared in `:root` (`founder/handovers/2026-11-20-skill-tree-redesign/prototype/project/atlas.css` L37–38) and documented in `System.dc.html` L138–151:

| Token | Curve | Role |
|---|---|---|
| `--ease` | `cubic-bezier(.16, 1, .3, 1)` | Expo-out with **no bounce**. Used for entrances, sweeps, panel slides, dome tilt, and micro-interactions. |
| `--ease-io` | `cubic-bezier(.65, 0, .35, 1)` | Symmetric ease-in-out. Used for the full-viewport `.sweep` light band (`atlas.css` L399), Hero clip-path framing (`Home.dc.html` L19), and Observatory dome rotation (`Observatory.dc.html` L21). |

### 1.2 Arbor Motion Thesis (`ARBOR-DESIGN.md` §12)

Per `founder/ARBOR-DESIGN.md` §12 (L568–595) and `System.dc.html` L139, motion exists to answer one question: **"What changed?"**

- **Allowed motion:** signals traveling along active routes (`Heaven` packet, `Ultra` wakes), nodes pulsing once when selection/activation moves (`Reticle pulse`), topology visibly reprojecting when switching Trees (`Tree travel`), hard impact cuts on `Hell` entry, narrowing/dimming on `Heaven`, and transient trail wakes on `Ultra`.
- **Forbidden motion:** idle floating particles everywhere, constant node wobble, breathing neon, random background motion, excessive easing, or decorative animation disconnected from data.

### 1.3 Prototype Motion Timing Table

Every timing below is verified directly from the approved prototype source (`System.dc.html`, `atlas.css`, `Main.dc.html`, `Home.dc.html`, `Scene.dc.html`, `Explorer3D.dc.html`, `Observatory.dc.html`, `Heroes.dc.html`, `Weather.dc.html`, `Share.dc.html`, `States.dc.html`, `Evidence.dc.html`, and `rive-claude-local.md`):

| Moment / Element | Duration & Curve | Source | What It Communicates / Behavior |
|---|---|---|---|
| **Lens sweep (`.sweep i`)** | `1.05 s` `--ease-io` | `atlas.css` L352, L398–400; `Main.dc.html` L138–139; `System.dc.html` L143 | Destination-colored light band sweeps across viewport once (`translateX(-30% → 130%)`) when switching Yggdrasil ↔ Arbor. |
| **Tree travel morph** | `1.75 s` (`easeIO`) | `Scene.dc.html` L485–488; `System.dc.html` L144 | Same nodes interpolate from Yggdrasil DAG positions to Arbor 5-plane positions; selection reticle travels with them. |
| **Arbor branch growth** | `2.2 s` (`easeIO`) | `Scene.dc.html` L566–568 | Traces grow outward from trunk base along path distance on initial Arbor draw. |
| **R1 lens glyph morph** | `600 ms` expo-out | `rive-claude-local.md` L43; `Handoff.dc.html` L118 | `lens-glyph.riv` morphs `ygg_idle` ↔ `arbor_idle` (strokes only, no overshoot); static SVGs in `Main.dc.html` are the fallback. |
| **Arbor weather: Clear** | `450 ms` | `Weather.dc.html` L72, L106–107; `Home.dc.html` L572; `Atlas.dc.html` L175 | Faint bone `.fx-sheet` (`0.16` opacity `0–90 ms`), graphite hairline `.fx-wedge`, quiet `46 ms`-stepped slice tear (`90–410 ms`). |
| **Arbor weather: Heaven** | `520 ms` | `Weather.dc.html` L72, L92–94; `Home.dc.html` L572; `Atlas.dc.html` L175 | Pale cool `.fx-sheet` (`0.42 → 0.30 → 0.36 → 0` over `0–120 ms`), 5-stop prism `.fx-wedge`, RGB-split slices (`110–420 ms`). |
| **Arbor weather: Hell** | `480 ms` (`0.14 s` impact cut) | `Weather.dc.html` L72, L95–99; `Scene.dc.html` L522–523; `atlas.css` L113; `System.dc.html` L145 | Two hard frames (`#161618` / `#efece7` over `0.14 s`, no easing), dark ink `.fx-sheet` (`0.9`), paper `.fx-wedge` (`1.0`), `10×10 px` red `.fx-mark` (`0–110 ms`), `0 s` CSS polarity flip, ink tears on paper (`110–410 ms`). |
| **Arbor weather: Ultra** | `640 ms` (`.wx` stamp `0.26 s`) | `Weather.dc.html` L72, L100–113; `atlas.css` L160–164 | Gold `.fx-sheet` (`0.55`, `0–58 ms`) + ink `.fx-sheet2` (`0.78`, `58–124 ms`), stamped `ULTRA` `.fx-stamp`, radial `.fx-burst` (`124–580 ms`), `46 ms` slices (`124–640 ms`), plus `wx-stamp` (`0.26 s steps(3, end)`) on pressed control. |
| **Heaven packet loop** | `2.9 s` loop (`t * 0.35`) | `Scene.dc.html` L791–794; `System.dc.html` L146 | Single light packet travels along the converged subject route only. |
| **Ultra wake & entry burst** | `2.4–3.9 s` wake (`+ 1.2 s` fade); `0.9 s` burst | `Scene.dc.html` L796–835; `System.dc.html` L147 | Entry radiates `30` gold speed lines from selection over `0.9 s`; at rest, up to `10` gold wakes travel routes and fade cleanly. |
| **Reticle pulse** | `0.7 s` (`800 ms` keep-alive) | `Scene.dc.html` L720, L725, L732; `System.dc.html` L148 | Expanding ring signals that selection moved to a node. |
| **Section / card enter** | `0.8 s` `--ease`, `60 ms` stagger | `atlas.css` L350, L355–357; `System.dc.html` L149 | `.enter` (`translateY(14px) → none`, `.enter-1`..`.enter-5` delays `0.06 s`..`0.30 s`) and `.fade` (`0.6 s` opacity); visible by default. |
| **Shell & hero transitions** | `0.3–1.1 s` `--ease` / `--ease-io` | `atlas.css` L72, L364; `Main.dc.html` L17, L26, L31; `Home.dc.html` L19, L21, L27 | World ground/ink (`0.9 s` / `0.6 s`), `.more-panel` (`0.35 s`), `.sheet` (`0.3 s`), `.page-fade` (`0.45 s`), `.hero-scene` clip-path (`1.1 s`), `.hero-scrim` (`1 s`), `.hero-frame` (`0.6 s` + `0.5 s` delay). |
| **Hall of Heroes stages** | `0.7 s` `--ease` `[data-seen]` | `Heroes.dc.html` L46, L55, L104–108, L274–285 | One `IntersectionObserver` (`rootMargin: '-45% 0px -45% 0px'`) triggers one-time `scale(.94) → 1` / `translateY(14px) → 0` + opacity entrance; `.rail-track i` `0.35 s`; scroll `.hint` nudge `2.4 s` loop. |
| **Observatory dome & keystone** | `1.4 s` dome; `12 s` keystone; `0.9 s` tilt | `Observatory.dc.html` L21, L57–60, L75, L85–88, L199–214 | Dome `.rot` rotates shortest path in `1.4 s` `--ease-io`; `.ks-glow`, `.ks-cast`, `.ks-sway`, and `.ks-sheen i` run `12 s` cycles; `.ks-tilt` (`0.9 s` `--ease`, `±10°` Y / `±8°` X) tracks pointer on desktop hover only. |
| **Explorer3D flight & HUD** | `0.7–1.7 s` flight; `1.1 s` shape; `1.5 s` open | `Explorer3D.dc.html` L29, L72, L112, L153, L165, L172, L213, L848, L887, L1009 | Camera flight (`min(1700, 700 + dist * 0.9)` ms quartic ease), shape/Unique morph (`1.1 s`), initial Z-depth open (`1.5 s`), dialog (`0.32 s`), phone bottom sheet (`0.24 s`), inspector (`0.22 s`), fade/alt (`0.2 s`), tray (`0.18 s`), search drop (`0.16 s`), hover tip (`0.12 s`). |
| **Share plaque** | `2200 ms` idle; `0.6 s` parallax | `Share.dc.html` L17, L19, L22, L82, L207, L209, L305–311 | Modal/toast enter (`0.25 s`); chrome fades after `2200 ms` idle (`0.45 s` opacity / `±8 px` Y); cursor parallax moves `.sh-bg` `±25 px` (`0.6 s` `--ease`); toast clears after `3200 ms`. |
| **Skeleton shimmer (`.sk`)** | `1.6 s` linear infinite | `States.dc.html` L23–24 | Shimmer sweeps `background-position: -320px → 320px` while `aria-busy="true"`. |
| **Challenge `.heat`** | `2.8 s` ease-in-out infinite | `Evidence.dc.html` L54–55; `DESIGN.md` L225 | Slow opacity wave (`0.55 ↔ 1`) on open challenge hachure (`DESIGN.md` also specifies `0.6 s` expo-out strike on answered `xl` hallmarks). |

---

## 2. Reduced Motion (`prefers-reduced-motion: reduce`)

### 2.1 Global CSS Override

`prototype/project/atlas.css` (L358–360) enforces an immediate global collapse:

```css
@media (prefers-reduced-motion: reduce) {
  .atlas, .atlas * { transition-duration: .01ms !important; animation-duration: .01ms !important; animation-delay: 0s !important; }
}
```

### 2.2 Surface & Component Fallbacks

Meaning, hierarchy, and state changes always survive without animation:

| Surface / Component | Reduced-Motion Behavior | Source |
|---|---|---|
| **Arbor weather (`.wxfx`, `.wx`)** | Full-screen impact cuts, wedges, slice tears, scanlines, `wx-stamp`, `0.14 s` Hell flash, and `0.9 s` Ultra speed lines are replaced by a **single `150 ms` `.fx-sheet` fade** (`opacity: 0 → 0.22 → 0`). | `Weather.dc.html` L85; `Home.dc.html` L585; `Atlas.dc.html` L188; `atlas.css` L161–162; `Scene.dc.html` L523, L799 |
| **Lens switch & `Scene.dc.html`** | `.sweep` collapses via `atlas.css`; `Scene.dc.html` snaps topology in `1 ms`, completes Arbor trace growth immediately (`growF = 1`), halts idle camera yaw sway, suppresses reticle pulse, and renders on input/prop change only. | `Scene.dc.html` L419, L485, L494–495, L566, L725, L732 |
| **R1 lens glyph (`lens-glyph.riv`)** | Page swaps glyphs instantly using the static `.ln-ygg` / `.ln-arbor` SVGs in `Main.dc.html`. | `rive-claude-local.md` L49; `Handoff.dc.html` L120 |
| **Explorer3D (`Explorer3D.dc.html`)** | Halts idle `auto` slow turn and `this.t` clock; snaps camera `go()` flights, shape/Unique morphs, initial open depth, node alpha, and panel offsets; removes dialog/panel animations; renders on input only. | `Explorer3D.dc.html` L189–192, L845, L887, L986, L1003, L1009, L1013, L1019–1022, L1538 |
| **Observatory & R2 / R3** | Stops `.ks-sway`, `.ks-glow`, `.ks-cast`, and `.ks-sheen i`; locks `.ks-sway` at `rotateY(-14deg) rotateX(9deg)` and `.ks-sheen i` at `translateX(-12%)`; disables `.ks-tilt` transitions and pointer listeners. R2 and R3 render static approved posters (`milim.riv` poster / Lucy v5 Zero WebP). | `Observatory.dc.html` L89–94, L201–203; `rive-claude-local.md` L72, L94 |
| **Hall of Heroes (`Heroes.dc.html`)** | Immediately applies `data-seen` to every `.stage`, removes entrance transforms/opacities, and stops `.hint svg` `nudge`. | `Heroes.dc.html` L46, L104–108, L284–285 |
| **Challenge `.heat` & Skeleton `.sk`** | Removes `.heat` opacity wave (`Evidence.dc.html`) and `.sk` shimmer (`States.dc.html`); static plate geometry and skeleton layout remain intact. | `Evidence.dc.html` L56; `States.dc.html` L25 |
| **Share, Skills Flow, Leaderboard** | `Share.dc.html` skips pointer parallax (`onMove`) and chrome/background transitions; `Skills.dc.html` removes `.orb` / `.flow-svg path` transitions; `Leaderboard.dc.html` removes `.bar` transitions. | `Share.dc.html` L26, L183, L307; `Skills.dc.html` L81; `Leaderboard.dc.html` L101 |

---

## 3. Flash Safety (WCAG 2.3.1)

All full-viewport Arbor runtime weather transitions are governed by the flash-safety contract in [`./ARBOR-WEATHER.md`](./ARBOR-WEATHER.md) §4 (`Home.dc.html` L567–629, `Weather.dc.html` L67–129, `Atlas.dc.html` L170–232, `atlas.css` L119–151):

1. **Maximum `3` flashes in any `1000 ms` window:** `wxfxPlay()` maintains a sliding `1000 ms` `fxLog` (`now - log[0].t > 1000`). `Clear`, `Heaven`, and `Hell` carry weight `n = 1`; `Ultra` carries `n = 2`. Whenever `sum + P.n > 3`, `calm` mode activates and strips all impact sheets and wedges (`g0 = 0`), running only the low-contrast slice tear and scanlines (plus dimmed `0.7` `ULTRA` stamp on `Ultra`).
2. **No full-screen red:** Impact red (`oklch(0.52 0.20 27)`) never fills the viewport; in `.wxfx`, red is limited to the centered `10 px × 10 px` `.fx-mark` square (`atlas.css` L134).
3. **Light sheets `<= 55%` opacity:** Bright/light full-screen sheets never exceed `0.55` opacity (`Clear` `0.16`, `Heaven` `0.42`, `Ultra` `.fx-sheet` `0.55`, reduced motion `0.22`).
4. **Single non-stacking WAAPI overlay:** Each board holds one `.wxfx` host (`contain: strict; pointer-events: none`). Rapid switches cancel every running animation (`getAnimations({ subtree: true })` and `id === 'wxfx'`) before restarting.
5. **Compositor-only animation:** `wxfxRun()` animates `transform` and `opacity` only via the Web Animations API.

Cross-link: [`./ARBOR-WEATHER.md`](./ARBOR-WEATHER.md) (including software-rendered `1440×900` FPS measurements and the open real-GPU measurement item).

---

## 4. Focus Order, Focus Traps & Keyboard Paths

### 4.1 Focus Indicators

- **Global focus ring (`atlas.css` L172):** `.atlas :focus-visible { outline: 2px solid var(--sel); outline-offset: 3px; border-radius: 2px; }` (`--sel` is `oklch(0.96 0.03 90)` in Yggdrasil, `oklch(0.97 0.02 120)` in Arbor, and `oklch(0.20 0.004 300)` on `Hell` paper).
- **Surface focus styles:** `Explorer3D.dc.html` sets `outline: 2px solid var(--accent); outline-offset: 2px` on controls (L32) and `outline: 2px solid var(--accent-line); outline-offset: -3px` on `.x3-cv` canvas (L36). `Observatory.dc.html` L24 highlights `<g class="slit">:focus-visible .slit-rim` in `var(--sel)` (`stroke-width: 2`). `Leaderboard.dc.html` L66 highlights `.bar:focus-visible` with `2px solid var(--sel)` and `outline-offset: 2px`.

### 4.2 Keyboard Paths & Focus Traps Across Surfaces

| Surface | Focus Order / Trap | Keyboard Controls & Escape Behavior | Source |
|---|---|---|---|
| **Shell (`Main.dc.html`)** | `.brand` → `.nav-links` → `.nav-tools` (`.nav-search`, `.nav-gh`, `.lens`, `.nav-menu`) → `<main>` → `.foot`. | `More` button exposes `aria-expanded` and `aria-controls="more-panel"` (L47); mobile menu `.sheet` renders as `role="dialog" aria-label="Site menu"` (L117); header search shows `⌘K` shortcut cue (L54). | `Main.dc.html` L35–136 |
| **Explorer3D (`Explorer3D.dc.html`)** | Fullscreen dialog (`role="dialog" aria-modal="true"`) **focus trap**: `Tab` / `Shift+Tab` wraps across visible `button, input, a[href], canvas[tabindex]` inside `.x3` (L1550–1554); canvas focuses on open (L799). | `/` focuses search combobox (`ArrowDown`/`ArrowUp`/`Enter`/`Esc`); `R` resets whole tree; `F` flies close to selection; `L` cycles labels (`off` / `ranked` / `all`); `Space` toggles slow turn; `+`/`=` and `-` zoom/move; `W/A/S/D`, `Q/E`, `Shift`, Arrow keys navigate; `` ` `` toggles `.x3-meter`. **`Esc` cascade (L1555–1563):** clear query (or blur input) → clear skill/person selection → close `< 760 px` Lens sheet → close 3D dialog (`Leave 3D`). | `Explorer3D.dc.html` L227–268, L799, L1503–1508, L1546–1577 |
| **Share (`Share.dc.html`)** | Fullscreen dialog (`role="dialog" aria-modal="true"`) **focus trap**: captures `this.lastFocus = document.activeElement` on mount, focuses close button when modal (`!inline`), wraps `Tab` / `Shift+Tab` across visible `button, [href], [tabindex]:not([tabindex="-1"])`, and restores `this.lastFocus` on unmount. | **`Esc` cascade (L297):** closes open download format `.pop` popover first; if closed, closes Share modal. | `Share.dc.html` L87, L186–191, L281, L295–304 |
| **Tree `Scene` (`Scene.dc.html`)** | Interactive `<canvas tabindex="0" role="img">` in hero and Tree Explorer stages. | `ArrowLeft` / `ArrowRight` cycles selection across `4★–5★` capabilities (Yggdrasil) or `22` pinned subjects (Arbor). | `Scene.dc.html` L22, L390–400 |
| **Observatory (`Observatory.dc.html`)** | Each dome slit `<g class="slit">` carries `tabindex="0"` and `role="button"` ahead of `.rooms-list` and `Character presence`. | `Enter` or `Space` activates the focused dome slit, rotates the dome, and switches the room window. | `Observatory.dc.html` L115, L233 |
| **Leaderboard (`Leaderboard.dc.html`)** | Tabs → search → contributor `.ms-t` (`aria-expanded`, `aria-haspopup="listbox"`) → sort `<select>` → `Grouped` → `.gchip`s → `.bar` buttons → `.tbl` rows. | Focusing (`onFocus`) a `<button class="bar">` opens `.tip` (`role="status"`); `onBlur`, scroll, or `Escape` dismisses `.tip` and closes `.ms-d` (`L236`). | `Leaderboard.dc.html` L123–204, L236, L257–262 |
| **Skills · Flow (`Skills.dc.html`)** | Toolbar search/mode/facets → `.orb` buttons inside each `.zone` → sticky `.flow-read` actions (`Open skill`, `Clear selection`). | `onFocus` / `onBlur` on `.orb` mirrors hover lineage highlighting and updates `.flow-read`. | `Skills.dc.html` L203–211 |
| **Docs (`Docs.dc.html`)** | `.field` search (`/` keyboard cue) → `Builder`/`Developer` `.seg` → 5-step `ol.path` → `.index` topics (or `.dnav` → `.prose` → `.otp`). | `/` keyboard shortcut cue displayed on landing `.field` (L67). | `Docs.dc.html` L67–140 |

---

## 5. Touch Targets & 390 px Ergonomics

Design baseline (`DESIGN.md` L542, `Mobile.dc.html`, `atlas.css`): interactive touch targets target `>= 44×44 px`, and at `390 px` (`Mobile.dc.html` `390 × 844`), layouts recompose rather than shrinking desktop rows.

| Control / Surface | Target Dimension in Prototype | 390 px Behavior & Notes | Source |
|---|---|---|---|
| **Buttons & icon buttons (`.btn`, `.icon-btn`)** | `.btn`: `min-height: 44px`; `.icon-btn`: `44×44 px` | Full-width/wrapped action rows; `.tree-cta` moves to bottom-right at `min-height: 44px` (`<= 860 px`). | `atlas.css` L237, L375; `Home.dc.html` L26 |
| **Tabs (`.tabs button`) & fields (`.field`)** | `.tabs button`: `min-height: 48px`; `.field`: `min-height: 48px` (`44px` in Leaderboard `.ctl`) | `.tabs` scrolls horizontally (`overflow-x: auto`) without wrapping tab labels. | `atlas.css` L254, L271; `Leaderboard.dc.html` L27 |
| **Mobile menu (`.sheet-list button`) & `More` items** | `.sheet-list button`: `min-height: 52px`; `.more-item`: `min-height: 44px` | At `<= 980 px`, `.nav-links` hides and `.nav-menu` (`44×44 px`) opens `.sheet`; `.lens` stays in header (`<= 1100 px` hides `.lens-sub`). | `Main.dc.html` L21, L26–28, L69; `atlas.css` L383–385 |
| **Share modal (`.sq`, `.pop button`)** | `.sq`: `44×44 px`; `.pop button`: `min-height: 44px` | `.readme.chrome` narrows to `min(440px, calc(100% - 2rem))` above `.sh-bar` (`bottom: 86px` at `<= 640 px`). | `Share.dc.html` L30, L66, L79, L84 |
| **Skills Flow (`.orb`, `.flow-read .btn`)** | `.orb`: **`44×44 px`** tap target around `28 px` visual `.o`; `.flow-read .btn`: `min-height: 44px` | On coarse pointers (`pointer: coarse`), tapping an `.orb` selects and updates sticky `.flow-read` instead of navigating on first tap (`L338–340`). | `Skills.dc.html` L60–61, L79, L338–340 |
| **Explorer3D dock & bottom sheets** | `.x3-btn` / `.x3-icon`: `40 px` (`40×40 px` in dock; `.x3-res` `46 px`) | At `<= 760 px`, search wraps below title, `.x3-lens` and `.x3-insp` become `max-height: 58%` bottom sheets while the tree shifts up (`-H * 0.24`), and `.x3-dock` / `.x3-coll` hide while a sheet is open. | `Explorer3D.dc.html` L40, L44, L74, L206–224, L1021 |
| **Leaderboard, Tree Explorer, Contributors, Changelog, Weather** | `.ax-list button`, `.hall-rail button`, `.sel`, `.ms-t`, `.gchip`, `Grouped`, `.replay` (`<= 760 px`), `.sk-b` (`<= 760 px`): `min-height: 44px`; `.tbl .tr`: `52 px` | `Weather` `.replay` grows from `36 px` to `44 px` at `<= 760 px`; `Changelog` `.sk-b` grows from `28 px` to `44 px` and `.chip` from `32 px` to `40 px` at `<= 760 px`. *(Note: prototype `.chip` default `32 px`, `.seg button` `36 px`, `.wx button` `34 px`, `Heroes` `.sq`/`.all` `36 px`, and `Skills` `.pc-share` / `Home` `.ped-share` `36 px` are smaller than `44 px` desktop controls and should be checked at wiring touch-target audit.)* | `Atlas.dc.html` L22; `Contributors.dc.html` L35; `Leaderboard.dc.html` L29–45, L82; `Weather.dc.html` L31; `Changelog.dc.html` L60–61; `Heroes.dc.html` L65, L68 |

---

## 6. Contrast & Non-Color Differentiation

### 6.1 WCAG AA Contrast Floors & Token Fixes

- **World muted ink (`System.dc.html` L91, L97; `atlas.css` L53, L84):** `--ink-3` is tuned to **`6.8:1`** in Yggdrasil (`oklch(0.68 0.016 80)` on `--ground: oklch(0.165 0.008 75)`) and **`6.7:1`** in Arbor (`oklch(0.71 0.012 140)` on `--ground: oklch(0.225 0.004 145)`).
- **Unique branch dark-ground text fixes (`System.dc.html` L48, L63, L65; `atlas.css` L21–22):** `--rank-4-unique` (`#7c3aed`) measures **`3.4:1`** on dark grounds and fails text contrast, so the prototype introduces `--rank-4-unique-ink` (`oklch(0.70 0.17 293)`) and `--rank-5-unique-ink` (`oklch(0.70 0.11 52)`) strictly for text (`.rk`, `.sk-name`, `.spec-name`, `.stage-slug`, `.tier-name`, `.og-rank`), keeping `#7c3aed` / `#b26a3a` for fills and bars.
- **Arbor `Hell` paper contrast (`atlas.css` L97–112, L155–157, L396; `System.dc.html` L107–110):** Flips `--ground` to `#efece7` paper (`oklch(0.94 0.006 80)`), structure/ink to `#171618` / `oklch(0.20 0.004 300)` (`--ink-3: oklch(0.46 0.008 300)`), `.lens .ln-arbor` to `oklch(0.45 0.16 345)`, and `.wx[data-wx="hell"]` pressed button to `--ultra-ink` (`#171618`) with paper text.
- **Canvas label legibility (`Scene.dc.html` L839–860):** Small-scene `plateLabel()` draws an opaque rounded backdrop (`rgba(239,236,231,.96)` in Hell, `rgba(20,22,20,.94)` in Arbor, `rgba(17,15,12,.94)` in Yggdrasil) behind the selected label; `label()` strokes a `3.5 px` world-ground halo before filling text.
- **A1 Arbor plate clearance (`image-assets-codex-sol.md` L115):** At `35%` opacity under the live graph, bone text in the copy column must maintain `7:1` contrast (checked under `A1-COPY-CONTRAST.md` for `-hell` in `gaia-research` PR `#338`).

### 6.2 Non-Color Channels (Color-Blind & Monochrome Safety)

| Domain | Color Channel | Mandatory Non-Color Channel(s) | Source |
|---|---|---|---|
| **Evidence Grades** | Platinum / Gold / Silver / Bronze | **Strictly rectangular** pills/ingots (`.metal`, `.ingot`, `.alloy`, never circular) + explicit grade letters (`S`, `A`, `B`, `C`, `-`) and metal words. | `atlas.css` L294–307; `DESIGN.md` L154 |
| **Unknown / Unmeasured** | `--ink-3` muted | **Dotted** `18×8 px` box (`.unknown`, never hatched, never `0`, never green tick) + explicit label (`not measured`, `no receipt`, `not evaluated`). | `atlas.css` L345–347; `States.dc.html` L71–79 |
| **Challenges** | `--challenge` / `--challenge-steel` | **Diagonal hachure** + **notch depth & chevron/plinth geometry** (`Open · scoped` shallow notch `y=9`; `Open · material` deep notch `y=15`; `Rebutted` steel + chevron; `Resolved upstream` + plinth bar). | `Evidence.dc.html` L178–181; `DESIGN.md` L182–193 |
| **Arbor relations** | Bone / `#171618` ink | **Stroke geometry:** `duplicates` (double parallel line), `unlocks` (open directional chevrons), `recovers` (dotted stroke `[1.5, 4]`), indistinguishable by color alone (`ARBOR-DESIGN.md` INV-4). | `Scene.dc.html` L754–772; `Home.dc.html` L183–185; `Atlas.dc.html` L93–95 |
| **Hell-Heaven stamps** | Room prism / paper / gold | **Inner frame stroke:** `native` uses a **solid** double border; `safe` uses a **dashed** inner border (`Dual-safe` splits horizon); all labelled `Specimen · not issued`. | `Benchmarks.dc.html` L134–151 |
| **Contributor handles & Origin** | `--honor-red` / `--apex-gold` | Handles always carry the **`@`** prefix (`@handle`); Origin carries the laurel wreath + explicit text (`Origin of <capability>` / `Origin`). | `atlas.css` L196; `Heroes.dc.html` L204; `Dossier.dc.html` L95–96 |
| **Skill structure & ranks** | Rank ramp / type colors | Tree renderers draw **round** nodes with an inner ring for Fusion; chips, legends, and lists keep `○ ◇ ◆ ◉` text glyphs + explicit rank word + star count (`N★`). | `DESIGN.md` § Website redesign; `Explorer3D.dc.html` L41, L438 |

---

## 7. Screen-Reader Labels & Exact Live-Region Messages

All decorative icons (`svg`, `.av-wreath`, `.x3-wr`, `.slit`, `.pl-sep`, `.swatch`) carry `aria-hidden="true"` (or `alt=""`). Interactive canvases (`Scene.dc.html` L22, `Explorer3D.dc.html` L228), alloy bars (`.alloy` `role="img"`), and SVG marks carry descriptive `aria-label` attributes.

### Exact `aria-live` & `role="status"` Messages Verified in the Prototype

| Board & Element | ARIA Attributes | Exact Text / Pattern in Prototype | Source |
|---|---|---|---|
| **Shell lens announcement (`Main.dc.html`)** | `.sr-only`, `aria-live="polite"` | `"Arbor lens. Behavioral projection. The selected skill is kept."` / `"Yggdrasil lens. Standing and evidence. The selected skill is kept."` | `Main.dc.html` L140, L246 |
| **Weather announcement (`Home`, `Atlas`, `Weather`)** | `.wx-live`, `aria-live="polite"` | `"Runtime weather: Clear"` / `"Runtime weather: Heaven"` / `"Runtime weather: Hell"` / `"Runtime weather: Ultra"` | `Home.dc.html` L538, L634; `Atlas.dc.html` L158, L237; `Weather.dc.html` L73 |
| **3D Explorer (`Explorer3D.dc.html`)** | `.x3-sr`, `aria-live="polite"` (and `.x3-meter` `aria-live="off"`) | `"<name>, <rankWord>, selected"`, `"@<handle>, <N> skills lit"`, `"Copied to the clipboard"`, `"Copy failed. Select the command and copy it by hand."`, `"The dossier opens inside the site prototype."` | `Explorer3D.dc.html` L423–424, L896, L902, L1475, L1543–1544 |
| **Tree Explorer inspector (`Atlas.dc.html`)** | `aside.ax-insp`, `aria-live="polite"` | Announces updated skill or starless generic capability readout on rail/canvas selection. | `Atlas.dc.html` L102 |
| **Skills Flow readout (`Skills.dc.html`)** | `.flow-read`, `aria-live="polite"` | Announces focused/selected orb lineage (`"Trace a skill's lineage"` default, or skill/capability name, type, rank/TM or pinned status, and prerequisite/dependent counts). | `Skills.dc.html` L208–209, L293–311 |
| **Leaderboard count & bar tip (`Leaderboard.dc.html`)** | `.cnt` `aria-live="polite"`; `.tip` `role="status"` | Count: `"<nShown> of <nTotal> skills[, <groupedAway> grouped]"`. Tooltip: skill name, ID, stars, TM, Overall Trust Grade, Branch, Origin (`Yes`/`No`), and grouped count. | `Leaderboard.dc.html` L127, L171–179 |
| **Contributors Spotlight (`Contributors.dc.html`)** | `.stage`, `aria-live="polite"` | Announces updated hero spotlight stage (`@handle`, rank, TM, best skill, Origins) on rail click or `Previous`/`Next`. | `Contributors.dc.html` L117 |
| **Share modal toast (`Share.dc.html`)** | `.toast`, `role="status"` | `"Markdown copied. Paste it into your README."`, `"Link copied."`, `"Image link copied. Paste it into your Instagram story or post."`, `"Saving <file>. Production serves the pre-rendered card from og/."`, `"Copy is blocked in this preview. <text>"`, `"Downloads are blocked in this preview."`, `"Opening X is blocked in this preview."`, `"The card could not be rendered here."` | `Share.dc.html` L153, L211–221, L316–323 |
| **Loading & interim notes (`States.dc.html`, `Docs`, `Heroes`, `Skills`)** | `.stage` `aria-busy="true"` (`aria-label="Loading a dossier"`); `.note` / `.shift` / `.flow-legend` `role="note"` | `States.dc.html` L39 sets `aria-busy="true"`; `Docs.dc.html` L120, `Heroes.dc.html` L141, and `Skills.dc.html` L187 use `role="note"`. Per `docs/agents/deferred-surface-convention.md` L20, production `.wip` / `.wip-banner` (`States.dc.html` L83) adds `role="note"` + `aria-label`. | `States.dc.html` L39, L83; `Docs.dc.html` L120; `Heroes.dc.html` L141; `Skills.dc.html` L187 |
