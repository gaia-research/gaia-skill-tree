# Arbor Runtime Weather

**Issue:** [#2484](https://github.com/gaia-research/gaia-skill-tree/issues/2484) (umbrella [#2527](https://github.com/gaia-research/gaia-skill-tree/issues/2527), epic [#2481](https://github.com/gaia-research/gaia-skill-tree/issues/2481))
**Branch:** `docs/website-design-intent`
**Status:** Design-intent specification for the approved **20 Nov 2026** redesign prototype (`founder/handovers/2026-11-20-skill-tree-redesign/prototype/`). **Describes and aligns; does not decide. No production wiring is authorized here.**
**Data snapshot:** **17 Nov 2026** (`22` pinned Arbor runtime subjects, `3` expert-declared relations, `0` observed pairs, `0` Hell-Heaven stamps; `docs/graph/arbor/` via `prototype/BLOBS.md`).

> **Internal naming note:** `Atlas.dc.html`, `atlas.css`, and `.atlas` are internal prototype identifiers only. Never use `"Atlas"` or `"Living Atlas"` as a product or page name in visitor-facing copy; the public surface is **Tree Explorer** (`Explore`).

---

## 1. Scope & Governing Rule

Arbor runtime weather is governed by `founder/ARBOR-DESIGN.md` §7 (`INV-5`, `INV-6`, `INV-7`), `DESIGN.md` § Multi-Tree website scope, `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §2, and the **20 Nov 2026** founder rulings (`founder/handovers/2026-11-20-skill-tree-redesign/design-docs-agy.md` L62, L128–147). It is implemented across `prototype/project/Weather.dc.html`, `Home.dc.html`, `Atlas.dc.html`, `Scene.dc.html`, and `atlas.css` Layer 3 (`L96–164`).

- **Instrument-scoped at rest:** Weather applies strictly to the Arbor instrument (the `Scene.dc.html` canvas, `.wx` weather control bar, and `.ax-stage` in Tree Explorer or `.hero-frame` / `.frame-hud` / `.frame-top` on Home).
- **Never a site-wide theme:** Surrounding navigation, body copy, footer, and semantic materials (evidence metals, Honor Red, challenge hachure) remain unchanged in the Arbor world (`data-world="arbor"`).
- **Full-screen transition only on change:** Per the 20 Nov 2026 founder ruling, switching weather triggers a brief full-viewport cut (`.wxfx`, `450–640 ms`) before settling back onto the instrument. Leaving Arbor for Yggdrasil resets local weather to `Clear` (`none`, `Atlas.dc.html` L242, `Home.dc.html` L639).

---

## 2. The Four States at Rest

Every state renders on the same **17 Nov 2026** Arbor topology (`22` pinned subjects, `3` declared relations, `0` observed pairs, `0` Hell-Heaven stamps; `Weather.dc.html` L40–47, `Scene.dc.html` L521–836, `atlas.css` L96–164):

| State | `data-weather` | Resting tokens (`atlas.css` L96–164) | Scene & `.wx` control behavior (`Scene.dc.html`, `Home.dc.html`, `Atlas.dc.html`) |
|---|---|---|---|
| **Clear** | `none` | Inherits Layer 2 Arbor tokens: washed charcoal `--ground: oklch(0.225 0.004 145)`, bone `--ink: oklch(0.935 0.010 85)`, Arbor green `--accent: oklch(0.745 0.15 148)`, `--signal: oklch(0.86 0.12 148)`. | Baseline Arbor instrument. Green identifies the Arbor lens; bone marks pinned subjects; hollow squares mark unprojected capabilities. |
| **Heaven** *(converge)* | `heaven` | `--signal: var(--prism-cyan)` (`#5fc2d6`). `.wx[data-wx="heaven"] button[aria-pressed="true"]` adds a split cyan/violet bottom inset rule (`inset 0 -2px 0 var(--prism-cyan), inset 0 -3px 0 var(--prism-violet)`). | Narrows focus to the selected route (`drawHeaven`, `L774–795`): non-selected trunk/branches/ghosts/roots dim (`0.4` / `0.14` / `0.35`), and 5 split-light prism strands (`--prism-violet` `#a58ae0`, `--prism-blue` `#6f96d8`, `--prism-cyan` `#5fc2d6`, `--prism-mint` `#71ccae`, `--prism-rose` `#e094c8`) plus a `2.9 s` light packet and radial corona travel the converged branch. **Arbor is never repainted blue (`INV-6`).** |
| **Hell** *(explore)* | `hell` | Polarity flip (`transition-duration: 0s`): `--ground: oklch(0.94 0.006 80)` (`#efece7` paper), `--ground-2: oklch(0.91 0.007 80)`, `--panel: oklch(0.965 0.004 80)`, `--panel-2: oklch(0.90 0.006 80)`, `--line: oklch(0.70 0.008 300)`, `--line-2: oklch(0.45 0.008 300)`, `--ink: oklch(0.20 0.004 300)` dark ink, `--ink-2: oklch(0.36 0.006 300)`, `--ink-3: oklch(0.46 0.008 300)`, inverted magenta accent (`--accent: oklch(0.50 0.16 345)`, `--accent-ink: oklch(0.45 0.16 345)`, `--sel: oklch(0.20 0.004 300)`), and restrained impact red (`--signal: oklch(0.52 0.20 27)`). | **Hell's colours are approved as they stand (`Brief.dc.html` L182, `INV-5`).** Dark ink fractures cross paper (`#efece7`), selection reticle turns magenta (`158,51,120`), 46 dark shards sit near the base, and red (`194,24,29`) appears **only at impact points** (route impact diamonds, one trunk filament, subtle outer terminal ring). `.wx[data-wx="hell"]` flips to `#efece7` paper with `--ultra-ink` (`#171618`) pressed button. **Never a red theme.** |
| **Ultra** *(govern)* | `ultra` | `--signal: var(--ultra-hot)` (`#ffd24a`); `.atlas` defines `--ultra-hot: #ffd24a`, `--ultra-ink: #171618`; `:root` defines `--ultra-gold: #d9b25c`. | **Gold field, brackets, heavy labels & solid gold control (`Brief.dc.html` L183, `atlas.css` L158–164, `Home.dc.html` L35–40, `Atlas.dc.html` L29):** radial gold field rises behind the green Tree (`0.22 → 0.09 → 0.03` alpha) with transient gold wakes (`2.4–3.9 s` + `1.2 s` fade) running subject routes; `.hero-frame[data-wx="ultra"]` / `.ax-stage[data-wx="ultra"]` gain gold borders (`oklch(0.88 0.16 88 / .5)`–`.55`), **`28 px` (`3 px` thick)** gold corner brackets, inset gold glow (`inset 0 0 90px`), and heavy bold uppercase gold labels; `.wx[data-wx="ultra"]` tints gold and sets the pressed button solid `--ultra-hot` with `--ultra-ink` text, `font-weight: 800`, `font-stretch: 80%`, `letter-spacing: .07em`, `text-transform: uppercase`, offset hard shadow `.14em .14em 0 var(--ultra-ink)`, and `wx-stamp` `.26s steps(3, end)`. |

> **Ultra gold canon rule (`DESIGN.md` § Multi-Tree website scope, `ARBOR-DESIGN.md` §7.3):** **Ultra gold is a temporary signal of agency, never a rank or Origin material.** Yggdrasil is made of gold; Ultra is lit by gold—the underlying Arbor structure stays green (`Scene.dc.html` L574–595).

---

## 3. Full-Screen Transition Sequence & Timing Table

Every change between `Clear`, `Heaven`, `Hell`, and `Ultra` plays `wxfxPlay()` (`Weather.dc.html` L72–129, `Home.dc.html` L572–629, `Atlas.dc.html` L175–232) across the full-viewport `.wxfx` overlay (`position: fixed; inset: 0; z-index: calc(var(--z-tip) + 10)`):

1. **Impact frame (hard stepped cuts, `steps(1, end)`, no easing):** Full-viewport `.fx-sheet` / `.fx-sheet2` and `-28deg` diagonal `.fx-wedge` / `.fx-wedge2` flash in the destination palette (`0 → 90/110/120/124 ms`).
2. **Slice tear & scanline glitch (`46 ms` steps):** Five horizontal `.fx-slice` bands tear across X (`translateX` scaled by `amp`), `.fx-scan` repeating scanlines decay, and the scene container (`.hero-scene` on Home, `.ax-stage` in Tree Explorer) shears `<= 8 px` (`translate3d(-8px, 1px, 0) skewX(3deg)` → `translate3d(6px, -2px, 0) skewX(-2deg)` → `translate3d(-3px, 0, 0)` → `none`).
3. **Resolve:** Animations finish cleanly (`fill: 'none'`), leaving the destination weather active on the instrument.

| Destination | Total duration | Flash budget weight (`n`) | Glitch amplitude (`amp`) | Impact & transition sequence (`Weather.dc.html`, `atlas.css` L142–150, `Scene.dc.html`) |
|---|---|---|---|---|
| **Clear (`none`)** | **`450 ms`** | `1` | `8` | Faint bone sheet (`0.16` opacity `0–90 ms`) + graphite hairline wedge (`0.7` opacity, `scaleY(.12 → .08)`), then a short quiet tear (`90–410 ms`). |
| **Heaven** | **`520 ms`** | `1` | `14` | Pale cool sheet (`oklch(0.92 0.03 250)`, `0.42 → 0.30 → 0.36 → 0` over `0–120 ms`) + 5-stop prism `.fx-wedge`, then RGB-split slices (`110–420 ms`). |
| **Hell** | **`480 ms`** | `1` | `26` | Dark ink sheet (`--ultra-ink` `#171618`, `0.9` at `0–60 ms`), diagonal paper wedge (`1.0` at `0–60 ms`), secondary ink wedge (`60–110 ms`), `10px × 10px` red `.fx-mark` (`0–110 ms`), plus `0.14 s` scene cut (`#161618` / `#efece7` in `Scene.dc.html` L523), then ink tears on paper (`110–410 ms`). |
| **Ultra** | **`640 ms`** | `2` | `22` | Gold sheet (`--ultra-gold`, `0.55` at `0–58 ms`) + ink wedge (`0.9`), then ink sheet (`--ultra-ink`, `0.78` at `58–124 ms`) + `--ultra-hot` wedge (`0.9`), **stamped `ULTRA` `.fx-stamp`** (`clamp(5.5rem, 4rem + 14vw, 15rem)`, weight `800`, stretch `75%`, `58–400–640 ms`), **gold radial `.fx-burst`** (`repeating-conic-gradient`, `124–580 ms`), slice tear (`124–640 ms`), and **`0.9 s` gold speed lines** bursting from the selected skill on the scene (`Scene.dc.html` `drawUltra` L799–805). |

---

## 4. `.wxfx` DOM Anatomy, CSS Mapping & WAAPI Schedule

Every host board (`Weather.dc.html` L56–57, `Home.dc.html` L539, `Atlas.dc.html` L159) mounts one `.wxfx` overlay containing **13 `aria-hidden="true"` children**, all starting at `position: absolute; opacity: 0; display: block` (`atlas.css` L127):

- **Impact layers:** `.fx-sheet`, `.fx-sheet2` (`inset: 0`), and `-28deg` diagonal bands `.fx-wedge` (`top: 42%; height: 15%`) and `.fx-wedge2` (`top: 30%; height: 26%`, `left: -25%; right: -25%`).
- **Ultra-only layers:** `.fx-burst` (`width: min(104vw, 104vh)`, `repeating-conic-gradient` rays at `50% 50%` masked from `18%` inner cutout through `34%` black to `70%` transparent) and `<b class="fx-stamp">Ultra</b>` (`Bricolage Grotesque`, weight `800`, stretch `75%`, `clamp(5.5rem, 4rem + 14vw, 15rem)`, `-webkit-text-stroke: 6px var(--ultra-ink)`, `paint-order: stroke fill`, `text-shadow: .06em .06em 0 var(--ultra-ink)`).
- **Glitch & Hell accent layers:** `5×` `.fx-slice` bands (height `0.4–3.6%` in Hell or `0.4–4.6%` otherwise, positioned vertically before `animate()`), `.fx-scan` (`repeating-linear-gradient` `2 px` line / `5 px` gap), and centered `10px × 10px` `.fx-mark` (`oklch(0.52 0.20 27)`).

`atlas.css` L123–150 binds `[data-to="heaven"|"hell"|"ultra"|"none"]` to six CSS custom properties (`--fx-sheet`, `--fx-sheet2`, `--fx-wedge`, `--fx-wedge2`, `--fx-slice`, `--fx-scan`):
- **`heaven`:** Pale cool `--fx-sheet` (`oklch(0.92 0.03 250)`), 5-stop horizontal prism `--fx-wedge` (`--prism-violet` → `--prism-blue` → `--prism-cyan` → `--prism-mint` → `--prism-rose`), 3-band RGB-split `--fx-slice`, and cool `--fx-scan` (`oklch(0.90 0.04 240 / .16)`).
- **`hell`:** `--ultra-ink` `--fx-sheet`, paper `--fx-wedge` (`oklch(0.94 0.006 80)`), `--ultra-ink` `--fx-wedge2`, ink/paper/ink `--fx-slice`, and dark `--fx-scan` (`oklch(0.20 0.004 300 / .2)`).
- **`ultra`:** `--ultra-gold` `--fx-sheet`, `--ultra-ink` `--fx-sheet2` & `--fx-wedge`, `--ultra-hot` `--fx-wedge2`, `--ultra-hot` / `--ultra-ink` `--fx-slice`, and gold `--fx-scan` (`oklch(0.88 0.16 88 / .16)`).
- **`none`:** Bone `--fx-sheet` (`oklch(0.93 0.004 85)`), graphite `--fx-wedge` (`oklch(0.71 0.012 140 / .7)`), and muted bone `--fx-slice`.

`Weather.dc.html` (L52–60, L138–158) also renders `.wxfx.is-specimen` (`position: absolute; z-index: 1`, `atlas.css` L126, L140–141) inside `16:10` preview tiles with a `3.4rem` stamp (`-webkit-text-stroke-width: 3px`) and `140%` burst (`margin: -70% 0 0 -70%`), frozen at impact (`a`) and glitch (`b`) timestamps or replayed inline via `Replay`.

`wxfxRun()` schedules every layer via `el.animate(..., { duration: dur, fill: 'none', id: 'wxfx' })` with `steps(1, end)` (`hard = true`) for impact and glitch frames and `linear` easing (`hard = false`) for `.fx-stamp`, `.fx-burst`, and the reduced-motion fade:

| Element | Trigger / Condition | Verified WAAPI keyframe schedule (`Weather.dc.html` L91–128) |
|---|---|---|
| `.fx-sheet` | `!calm` (all states) | `Clear`: `0.16` (`0–90 ms`); `Heaven`: `0.42 → 0.30 → 0.36 → 0` (`0/46/92/120 ms`); `Hell`: `0.90` (`0–60 ms`); `Ultra`: `0.55` (`0–58 ms`). |
| `.fx-sheet2` | `!calm` (`Ultra` only) | `0` (`0–58 ms`), `0.78` (`58–124 ms`), `0` (`124–640 ms`). |
| `.fx-wedge` | `!calm` (all states) | `-28deg` diagonal: `Clear` `0.7` `scaleY(.12 → .08)` (`0–90 ms`); `Heaven` `0.85 → 0.85 → 0.6` (`0–120 ms`); `Hell` `1.0` (`0–60 ms`); `Ultra` `0.9` (`0–58 ms`). |
| `.fx-wedge2` | `!calm` (`Hell`, `Ultra`) | `Hell`: `0.92`, `translateX(-4%) scaleY(.5)` (`60–110 ms`); `Ultra`: `0.9`, `translateX(-3%)` (`58–124 ms`). |
| `.fx-mark` | `!calm` (`Hell` only) | `1.0` `scale(1)` (`0 ms`) → `1.0` `scale(1.6) rotate(45deg)` (`60 ms`) → `0` (`110 ms`). |
| `.fx-stamp` | `Ultra` (always) | `0` `scale(1.3)` → `1` `scale(1.22) skewX(-8deg)` (`58 ms`) → `scale(1.04) skewX(3deg)` (`104 ms`) → `scale(1)` (`150–400 ms`, `0.7` if `calm`) → `0` `scale(.98)` (`640 ms`). |
| `.fx-burst` | `Ultra` (always) | `0` `scale(.6)` (`0–118 ms`) → `0.75` `scale(.8)` (`124 ms`) → `0.3` `scale(1.15)` (`420 ms`) → `0` `scale(1.25)` (`580–640 ms`). |
| `5×` `.fx-slice` | All non-reduced changes | `6` steps from `g0` (`0` if `calm`, `124` in `Ultra`, `110` otherwise) at `g0 + k*46 + (i%3)*8 ms`, opacity `0.6` (`Clear`) or `0.85`, resolving by `min(D - 1, g0 + 300) ms`. |
| `.fx-scan` & `shear` | All non-reduced changes | `.fx-scan`: `0.3` at `0 ms` if `calm`, then `0.6*sc → 0.45*sc → 0.3*sc → 0` (`sc = 0.6` in `Ultra`, ends `g0+230`/`g0+300`); `shear`: `<= 8 px` (`g0` to `g0+138 ms`). |

---

## 5. Per-Surface Integration & Scene Rendering

- **Home (`Home.dc.html`, `Mobile.dc.html` L29):** On desktop, `.wx` lives inside `.frame-hud` (`L172–181`) beneath `.hero-frame[data-wx="ultra"]` (`L35–38`) and `.frame-top` (`L34, L40`); `shear` targets `.hero-scene` (`L636`). At `<= 860px` (`L149–158`), `.hero-scrim`, `.hero-frame`, `.frame-hud`, and `.frame-top` hide while `.show-sm-wx` places `.wx` inside `.hero-copy` (`L230–238`). Below the fold, `.wx-grid` (`L361–374`) shows three static SVG cards (`Heaven converges`, `Hell explores`, `Ultra governs`).
- **Tree Explorer (`Atlas.dc.html`):** `.wx` sits in `.ax-top` header controls (`L50–57`, rendered only when `isArbor`); `.ax-stage[data-wx="ultra"]::after` (`L29`) adds the `1px` gold border and `inset 0 0 90px` glow; `shear` targets `.ax-stage` (`L239`).
- **Scene canvas (`Scene.dc.html`):**
  - `heaven` (`L570–588, L616, L659, L683, L774–795`): dims non-selected trunk (`0.4`), branches (`0.14`), ghosts/roots (`0.35`), terminal rings (`0.25`), generics (`0.3`), and other subjects (`0.35`), while `drawHeaven` draws a `10 px` glow, 5-ray terminal corona, 5 prism strands, and a `2.9 s` (`(t * 0.35) % 1`) light packet along the route.
  - `hell` (`L521–523, L534, L546, L574–620, L713–729`): flashes `#161618` (`< 0.07 s`) then `#efece7` (`0.07–0.14 s`, skipped under reduced motion), switches canvas composite to `source-over`, draws `22,22,24` ink edges on `#efece7` paper, `46` base shards (`L269–272`), a `194,24,29` red trunk filament and terminal rings, magenta selection reticle (`158,51,120`), and `#c2181d` impact diamonds on the selected route.
  - `ultra` (`L538–545, L628, L796–836`): raises the radial gold field (`0.22 → 0.09 → 0.03`, fading in over `0.4 s`) behind the green Tree, fires `30` radial gold speed lines from the selected terminal for `0.9 s` on entry (suppressed under reduced motion), and cycles up to `10` transient gold wakes (`2.4–3.9 s` + `1.2 s` fade).
- **Lens reset rule:** Leaving Arbor (`world !== 'arbor'`) resets weather to `'none'` (`Clear`, `Atlas.dc.html` L242, `Home.dc.html` L639), and `Scene.dc.html` (`L489, L864`) gates all weather rendering on `world === 'arbor'`.

---

## 6. Safety Rules & Calm-Budget State Machine

All six safety rules are enforced by `atlas.css` (L119–151, L161–164, L358–360), `wxfxPlay()`, and `Scene.dc.html`:

1. **No more than three flashes in any one second (WCAG 2.3.1):** `wxfxPlay(root, to, shear, log)` runs a four-step state machine (`Weather.dc.html` L78–129, `Home.dc.html` L578–629, `Atlas.dc.html` L181–232):
   1. **Cancel active runs:** Cancels every running subtree WAAPI animation on `.wxfx` and any `id === 'wxfx'` animation on `shear` targets, then sets `root.dataset.to = to`.
   2. **Reduced-motion short-circuit:** If `(prefers-reduced-motion: reduce)` matches, runs one `150 ms` `linear` fade on `.fx-sheet` (`opacity: 0 → 0.22` at `60 ms` → `0` at `150 ms`) and returns.
   3. **Sliding `1000 ms` `fxLog` window:** Evicts entries with `now - log[0].t > 1000` and computes `calm = sum + P.n > 3` (`Clear`, `Heaven`, `Hell` count `n = 1`; `Ultra` counts `n = 2`). When `!calm`, logs `{ t: now, n: P.n }` and plays impact sheets/wedges; when `calm`, skips impact sheets/wedges (`g0 = 0`, `.fx-scan` starts at `0.3`, Ultra `.fx-stamp` peaks at `0.7` opacity).
   4. **Glitch & resolve:** Schedules `5×` `.fx-slice` (`46 ms` steps), `.fx-scan`, and `shear` (`<= 8 px`), resolving cleanly via `fill: 'none'`.
2. **No full-screen red:** Red (`oklch(0.52 0.20 27)`) never fills the viewport. In `.wxfx`, red is confined to the centered **`10px × 10px`** `.fx-mark` square (`atlas.css` L134); at rest in `Hell`, red marks only route impact points and subtle terminal accents.
3. **Light sheets at 55% opacity or less:** Full-screen light sheets never exceed `0.55` opacity (`Clear` `0.16`, `Heaven` `0.42`, `Ultra` `.fx-sheet` `0.55`, reduced motion `0.22`). *(Implementation note: full-screen dark ink sheets using `--ultra-ink` `#171618` reach `0.90` in `Hell` `.fx-sheet` and `0.78` in `Ultra` `.fx-sheet2`, and `Hell`'s `15%`-height diagonal `.fx-wedge` reaches `1.0` paper white for `60 ms`.)*
4. **One overlay at a time (never stacks):** One `.wxfx` element exists per board (`contain: strict`, `pointer-events: none`), cancelling running animations before starting a new transition.
5. **Reduced motion (`prefers-reduced-motion: reduce`):** Collapses `.wxfx` to the single `150 ms` `.fx-sheet` fade (`0.22` peak). `atlas.css` disables `.wx[data-wx="ultra"]` `wx-stamp` and collapses CSS transitions (`0.01ms !important`), while `Scene.dc.html` suppresses the `0.9 s` Ultra speed-line burst, `0.14 s` Hell scene flash, and idle packet/wake loops.
6. **Compositor-only animation:** `wxfxRun()` animates **`transform` and `opacity` only** via WAAPI inside `contain: strict` (setting `.fx-slice` `top`/`height` before `animate()`).

---

## 7. Accessibility

- **Control semantics (`Home.dc.html` L175–180, L232–237; `Atlas.dc.html` L51–56):** Weather buttons live inside `<div class="wx" role="group" aria-label="Runtime weather...">` with `aria-pressed="true|false"` on each button (`Clear`, `Heaven`, `Hell`, `Ultra`).
- **Live announcement (`.wx-live`):** A visually hidden `aria-live="polite"` region announces every weather change verbatim: `Runtime weather: Clear`, `Runtime weather: Heaven`, `Runtime weather: Hell`, or `Runtime weather: Ultra`.
- **Non-color differentiation (`ARBOR-DESIGN.md` §6, §18, INV-4):** Declared relations retain distinct geometry across all four conditions, including `Hell` paper inversion: `duplicates` (double line), `unlocks` (open chevrons), and `recovers` (dotted stroke).
- **Contrast on Hell paper (`atlas.css` L97–112, L155–157, L396):** `Hell` sets `--ink: oklch(0.20 0.004 300)` and `--ink-3: oklch(0.46 0.008 300)` on `#efece7` paper, shifts `.lens .ln-arbor` to `oklch(0.45 0.16 345)`, and styles `.wx[data-wx="hell"]` with dark ink on paper and `--ultra-ink` pressed buttons.

---

## 8. Performance Caveat & Open Question

- **Software-rendered measurement (`Brief.dc.html` L183, `design-docs-agy.md` L147):** Measured in headless Chromium at `1440×900` with **software rendering and no GPU**:
  - **Idle `Ultra`:** holds **`60 fps`**.
  - **`Ultra` entry transition (`1440 px`):** dips to **`39–50 fps`** (summarized as *"about 40 to 50 fps"* in `Brief.dc.html` L183).
- **Open question:** **Real-GPU measurement** for `Ultra` entry and full-viewport `.wxfx` transitions across desktop and mobile hardware remains owed (`design-docs-agy.md` L147, L159).

---

## 9. Wiring Acceptance Checklist

- **Desktop (`1440 px`):** Confirm `.wx` renders inside `.frame-hud` on Home (`Home.dc.html` L172–181) and `.ax-top` in Tree Explorer (`Atlas.dc.html` L50–57) only when `world === 'arbor'`, applies `Ultra` gold borders/brackets/glow strictly to `.hero-frame` / `.ax-stage` / `.wx`, and leaves navigation, footer, body copy, and evidence metals unaltered.
- **Phone (`390 px`):** Confirm `Home` hides `.hero-scrim`, `.hero-frame`, `.frame-hud`, and `.frame-top` at `<= 860px` (`Home.dc.html` L149–158, `Mobile.dc.html` L29) and displays `.wx` inside `.hero-copy` via `.show-sm-wx` without horizontal overflow or `44 px` target regressions.
- **Lens exit reset:** Confirm switching from Arbor back to Yggdrasil resets local weather state to `'none'` (`Clear`) and clears `.wxfx` state (`Atlas.dc.html` L242, `Home.dc.html` L639, `Scene.dc.html` L489).
- **Reduced motion:** Under `prefers-reduced-motion: reduce`, confirm `.wxfx` runs only the `150 ms` `.fx-sheet` fade (`0.22` peak), CSS disables `wx-stamp`, and `Scene` suppresses Hell's `0.14 s` cut, Ultra's `0.9 s` speed lines, and idle loops.
- **Rapid-click flash budget:** Confirm triggering `Ultra` (`n = 2`) followed immediately by another change within `1000 ms` trips `calm` (`sum + P.n > 3`), omitting impact sheets/wedges and cancelling prior WAAPI animations (`id === 'wxfx'`) without stacking.
- **Hell contrast & shared accessibility:** Confirm WCAG contrast on `#efece7` paper, `.lens .ln-arbor` (`oklch(0.45 0.16 345)`), and `.wx[data-wx="hell"]`, non-color relation strokes (`duplicates`, `unlocks`, `recovers`), `aria-pressed` updates, and `.wx-live` announcements alongside [`./MOTION-AND-ACCESS.md`](./MOTION-AND-ACCESS.md), [`./DESIGN-SYSTEM.md`](./DESIGN-SYSTEM.md), and [`./surfaces/tree-explorer.md`](./surfaces/tree-explorer.md).
