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

## 4. Safety Rules

All six safety rules are enforced by `atlas.css` (L119–151, L161–164, L358–360), `wxfxPlay()`, and `Scene.dc.html`:

1. **No more than three flashes in any one second (WCAG 2.3.1):** `wxfxPlay()` logs each non-calm transition in a sliding `1000 ms` `fxLog` window (`now - log[0].t > 1000`). If `sum + P.n > 3` (`Clear`, `Heaven`, `Hell` count `n = 1`; `Ultra` counts `n = 2`), `calm` triggers: impact sheets and wedges are omitted (`g0 = 0`), playing only the slice tear and scanlines (plus dimmed `0.7` `ULTRA` stamp if targeting Ultra).
2. **No full-screen red:** Red (`oklch(0.52 0.20 27)`) never fills the viewport. In `.wxfx`, red is confined to the centered **`10px × 10px`** `.fx-mark` square (`atlas.css` L134); at rest in `Hell`, red marks only route impact points and subtle terminal accents.
3. **Light sheets at 55% opacity or less:** Full-screen light sheets never exceed `0.55` opacity (`Clear` `0.16`, `Heaven` `0.42`, `Ultra` `.fx-sheet` `0.55`, reduced motion `0.22`). *(Implementation note: full-screen dark ink sheets using `--ultra-ink` `#171618` reach `0.90` in `Hell` `.fx-sheet` and `0.78` in `Ultra` `.fx-sheet2`, and `Hell`'s `15%`-height diagonal `.fx-wedge` reaches `1.0` paper white for `60 ms`.)*
4. **One overlay at a time (never stacks):** One `.wxfx` element exists per board (`contain: strict`, `pointer-events: none`). Rapid changes immediately cancel every running WAAPI animation (`root.getAnimations({ subtree: true }).forEach(a => a.cancel())` and `id === 'wxfx'` on `shear` targets) and restart cleanly.
5. **Reduced motion (`prefers-reduced-motion: reduce`):** Collapses the entire transition to a **single `150 ms` fade** on `.fx-sheet` (`opacity: 0 → 0.22 → 0`, `Weather.dc.html` L85, `Home.dc.html` L585, `Atlas.dc.html` L188). `atlas.css` disables `.wx[data-wx="ultra"]` `wx-stamp` and collapses CSS transitions (`0.01ms !important`), while `Scene.dc.html` suppresses the `0.9 s` Ultra speed-line burst, `0.14 s` Hell scene flash, and idle packet/wake loops.
6. **Compositor-only animation:** `wxfxRun()` animates **`transform` and `opacity` only** via the Web Animations API inside a `contain: strict` fixed layer (with `.fx-slice` vertical offsets set before `animate()`).

---

## 5. Accessibility

- **Control semantics (`Home.dc.html` L175–180, L232–237; `Atlas.dc.html` L51–56):** Weather buttons live inside `<div class="wx" role="group" aria-label="Runtime weather...">` with `aria-pressed="true|false"` on each button (`Clear`, `Heaven`, `Hell`, `Ultra`).
- **Live announcement (`.wx-live`):** A visually hidden `aria-live="polite"` region announces every weather change verbatim: `Runtime weather: Clear`, `Runtime weather: Heaven`, `Runtime weather: Hell`, or `Runtime weather: Ultra`.
- **Non-color differentiation (`ARBOR-DESIGN.md` §6, §18, INV-4):** Declared relations retain distinct geometry across all four conditions, including `Hell` paper inversion: `duplicates` (double line), `unlocks` (open chevrons), and `recovers` (dotted stroke).
- **Contrast on Hell paper (`atlas.css` L97–112, L155–157, L396):** `Hell` sets `--ink: oklch(0.20 0.004 300)` and `--ink-3: oklch(0.46 0.008 300)` on `#efece7` paper, shifts `.lens .ln-arbor` to `oklch(0.45 0.16 345)`, and styles `.wx[data-wx="hell"]` with dark ink on paper and `--ultra-ink` pressed buttons.

---

## 6. Performance Caveat & Open Question

- **Software-rendered measurement (`Brief.dc.html` L183, `design-docs-agy.md` L147):** Measured in headless Chromium at `1440×900` with **software rendering and no GPU**:
  - **Idle `Ultra`:** holds **`60 fps`**.
  - **`Ultra` entry transition (`1440 px`):** dips to **`39–50 fps`** (summarized as *"about 40 to 50 fps"* in `Brief.dc.html` L183).
- **Open question:** **Real-GPU measurement** for `Ultra` entry and full-viewport `.wxfx` transitions across desktop and mobile hardware remains owed (`design-docs-agy.md` L147, L159).
