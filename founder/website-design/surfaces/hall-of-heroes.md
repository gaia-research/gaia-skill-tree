# Surface: Hall of Heroes

**Prototype board:** `founder/handovers/2026-11-20-skill-tree-redesign/prototype/project/Heroes.dc.html` (performance & scope in `Brief.dc.html` L82, L115–122)
**Live route today:** `/heroes/` (`docs/heroes/index.html`, `docs/heroes/heroes.js`, `docs/heroes/heroes.css`, `docs/heroes/hero-animations.js`, `docs/heroes/hero-share.js`, `docs/js/hoh-modal.js`)
**Related issues:** `#1821`, `#1326`
**Status:** Design-intent specification for the approved **20 Nov 2026** prototype (`17 Nov 2026` data snapshot). **Docs only; no production wiring is authorized here.**

---

## 1. Purpose

Visitors enter the **Hall of Heroes** to browse every named implementation ranked `4★` or above in a slow, people-first gallery. They leave with each hero's contributor attribution, Origin status, Trust Magnitude, Overall Trust Grade, separate structural Fusion Score, and direct actions to open the Skill Dossier or share the skill's plaque.

---

## 2. Today

- **Live gallery (`docs/heroes/index.html`, `docs/heroes/heroes.js`, `docs/heroes/heroes.css`, `DESIGN.md` § Hall of Heroes gallery page):** Fetches `docs/graph/named/index.json`, `docs/graph/ledger/data.json`, and `docs/graph/gaia.json` to render `.heroes-header` (Yggdrasil IV Meta Shift pill, fork explanation, branch tally), fixed `.heroes-ledger-rail` (`LEDGER_WINDOW_BEFORE = 2`, `LEDGER_WINDOW_AFTER = 3`), full-viewport `.hero-stage` entries (`5★` and `4★`, Unique before Suite), and `#hohFullscreenModal` (`docs/js/hoh-modal.js`, `docs/heroes/hero-share.js`).
- **What is dated (`Brief.dc.html` L82, L115–122):** Legacy `heroes.css` stacks `position: fixed` background pseudo-elements (`.heroes-gallery::before` grid and `.heroes-gallery::after` `aov4-astrolabe-substrate.webp`), spawns per-stage `<canvas>` particle loops (`hero-animations.js`), uses heavy stage backdrops without `content-visibility: auto`, and lacks the shared `.atlas` shell and Arbor lens disclosure.

---

## 3. Approved design

**Restored, people first (`Brief.dc.html` L82, `Heroes.dc.html`):** Keeps the live Hall structure while restyling every component in the shared `.atlas` shell (`../DESIGN-SYSTEM.md`) below the `64px` sticky `.nav` (`Main.dc.html`):

1. **Intro (`.hh-intro`, `Heroes.dc.html` L137–148):**
   - Optional `.lensnote` banner when visited under Arbor (`toYgg` CTA).
   - `.shift` pill (`Yggdrasil IV · Meta shift: challenge-driven, reversible trust. Held reviews never change standing.` + `Read the report →`), `EB Garamond` `.hh-title` (`Hall of Heroes`), italic `.hh-motto` (`Skills are catalogued. Names are earned.`), `.hh-fork` explaining `Suite` vs `Unique`, `.tally` (`◉` Unique, `◆` Suite, `48 plates`), and `.hint` scroll indicator.
2. **Sticky Hall ledger rail + 4 tier sections (`.hh-body`, `252px minmax(0, 1fr)`, `Heroes.dc.html` L157–229):**
   - **Left `.rail` (`.rail-in`, `top: 88px`):** Vertical gold progress bar (`.rail-track i`), active `/slug`, `<rank> · Plate NN / 48`, `.rail-list` (`7`-item neighborhood window by default or `All 48 plates` toggle `.all`), `28px` avatars, branch glyph (`◉`/`◆`), and `Previous` / `Next` `.sq` buttons.
   - **Four tier sections (`ORDER = [['unique', 5], ['suite', 5], ['unique', 4], ['suite', 4]]`):** `Unique Ultimate · 5★`, `Ultimate · 5★`, `Unique · 4★`, `Extra · 4★` (`Unique` before `Suite` at each rank, sorted by Trust Magnitude descending).
   - **Per-plate stage (`.stage`, `5fr 6fr`, `min-height: 600px`):** Top-right `Plate NN / 48`; left `.crest-wrap` (`320px` square, rotated `.diamond` backplate on Suite stages, `72%` `.crest-av` leading with the `240px` contributor photo, centered gold Origin wreath `.av-wreath` at canonical `136.6%` framing via `atlas.css` L169–171, and `96px` AOV4 medallion `.av-med`); right `.txt` (`.branchmark`, `.rk`, `.stage-slug`, `.stage-title`, Honor Red `@handle` + `Origin of <capability>`, `<dl class="stats">` with `Trust Magnitude · grade` `.metal`, `Named skills`, and `Fused` count on Uniques, separate **Fusion Score** readout `.fu-s` with composition bar for Suites or `.fu` for Uniques per `CONTEXT.md` § Fusion Score on Hall of Heroes ruling `2026-09-03`, plus `View skill entry` `.btn-gold` and `Share plaque` `.btn-share`).
3. **Four-pillar performance architecture (`Brief.dc.html` L115–122, `Heroes.dc.html` L17–24, L88–108, L194–196, L267–292):**

   | Pillar | Mechanism in `Heroes.dc.html` & `Brief.dc.html` | Why it replaces legacy `heroes.css` cost |
   |---|---|---|
   | **1. Paint only what is on screen** | Each `.stage` sets `content-visibility: auto` and `contain-intrinsic-size: auto 600px` (`auto 820px` at `<= 760px`); one static page background (`.hh` gradients + `.hh-astro` `aov4-astrolabe-substrate.webp` at `opacity: .16`). | Browser skips layout and paint for off-screen stages while keeping scrollbar height honest; removes per-stage backdrops, blur, and `background-attachment: fixed`. |
   | **2. One observer, no scroll listener** | Single `IntersectionObserver` (`rootMargin: '-45% 0px -45% 0px'`, `threshold: 0`) marks `[data-seen]` once and updates `active`; `keepRailInView()` scrolls `.rail-list` via `scrollTop`. | Eliminates continuous scroll listeners; rail re-renders only on active plate change and never calls document `scrollIntoView` passively. |
   | **3. Avatars at the size they are drawn** | Requests `avatars.githubusercontent.com/<handle>?s=480` (`240px` stage) and `?s=64` (`28px` rail) with `width`, `height`, `loading="lazy"`, `decoding="async"`; preloads first stage photo only; shared `origin-wreath-gold.svg` cached once. | Avoids oversized image decode, preserves monogram/identicon fallback on error, and avoids inlining the wreath SVG 48 times. |
   | **4. Motion that costs nothing** | Entrances animate `transform` and `opacity` only, fire once (`[data-seen]`), and disable under `prefers-reduced-motion: reduce`; medallions use the `240px` badge tier; reads one precomputed `plates` slice. | Replaces per-stage `<canvas>` particle loops and `800px` card-tier medallions; avoids parsing the entire named index at startup. |

---

## 4. Data

- **Hall slice (`/_blob/b5829cd5ed954bed364b2ca99692d4dd`, built by `prototype/tools/hall_data.py`):** Reads the **17 Nov 2026** snapshot of `docs/graph/named/index.json`, `docs/graph/ledger/data.json`, and `docs/graph/gaia.json`, emitting **`48` `4★+` plates** (`0` at `6★`, `3` at `5★`, `45` at `4★`; suite component counts in `COMP`, `Heroes.dc.html` L242):
  - **Ordering (`ORDER`):** `5★ Unique` → `5★ Suite` → `4★ Unique` → `4★ Suite`, sorted by Trust Magnitude descending within each tier (`hall_data.py` L30–31, `heroes.js` L275–289).
  - **Dual scalars (`CONTEXT.md` § Fusion Score on Hall of Heroes ruling `2026-09-03`):** Every plate shows Trust Magnitude + Overall Trust Grade (`.metal`) and a clearly separated Fusion Score block (`.fu-s` with composition bar scaled against `fusionMax` for Suites, `.fu` for Uniques).
- **Missing & zero rules (`Heroes.dc.html` L313–320, `heroes.js` L355–401):** Missing `tm` displays `—` with `-` grade; missing `fusionScore` omits the Fusion Score block (`heroes.js` L360), whereas an explicit `0` on a Unique displays `0 · composes no distinct structure`; failed avatars render monogram/identicon fallbacks.

---

## 5. Yggdrasil and Arbor

Per `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §3 and `../EXPERIENCE-MANIFESTS.md` §4B, the Hall of Heroes is **Yggdrasil only** and must never be reskinned into green prestige:

- **Fixed world (`Heroes.dc.html` L135, L138–140):** The Hall container locks `data-world="ygg"`. When visited while the active site lens is Arbor (`inArbor`), the page preserves Yggdrasil standing presentation and renders `.lensnote` at the top of `.hh-intro`: *"You are in the Arbor lens. The Hall records standing, and Arbor does not rank, so the Hall always shows Yggdrasil."* with a `Switch to Yggdrasil` `.btn-ghost` CTA.

---

## 6. Phone

At `390 px` (`Heroes.dc.html` L51, L70–75, L91):

- **`<= 900 px`:** `.hh-body` collapses to `1fr`, desktop `.rail` hides, and sticky `.mbar` (`top: 64px`) docks beneath the header with `26px` avatar, `/<slug> · NN / 48`, and Previous/Next `.sq` buttons.
- **`<= 760 px`:** `.stage` stacks `.crest-wrap` above `.txt` (`1fr`, `contain-intrinsic-size: auto 820px`, `padding-block: 2.5rem`), centering the `320px`-capped crest above the branch mark, rank chip, stats, Fusion Score, and actions.

---

## 7. Accessibility and motion

Shared rules live in `MOTION-AND-ACCESS.md` (planned `#2484` deliverable, `../README.md` §4) and `../DESIGN-SYSTEM.md` §6–7. Surface specifics:

- **Landmarks & labels:** `<article class="stage" aria-label="Plate N of 48: /<slug> by @<handle>, <rank>">`, `<aside class="rail" aria-label="Hall ledger">` with `aria-current="true"`, `aria-expanded` on `.all`, descriptive `aria-label` on `.btn-share` and `.sq` buttons, and Fusion Score `title` + `aria-label` clarifying structural independence from Trust Magnitude.
- **Reduced motion (`prefers-reduced-motion: reduce`):** Immediately sets `data-seen` on all stages (`Heroes.dc.html` L284–285), disables `.stage` entrance transforms/opacities (`L104–108`), and stops `.hint svg` `nudge` animation (`L46`).

---

## 8. Entrypoints

Per `docs/agents/design-entrypoints.md` and `docs/agents/frontend-known-issues.md`:

- **Main nav & Footer (`docs/js/site-nav.js`, `docs/js/site-footer.js`, `Main.dc.html` L81):** Reached via `More · Registry · Hall of Heroes`, Footer `Registry`, Homepage Hall pedestals (`Enter the Hall` `.btn-ghost`), and `Contributors` (`Enter the Hall of Heroes →`).
- **`docs/js/mounts.js` (`window.GAIA_MOUNTS`, Guard D):** `'heroes'` is registered at `docs/js/mounts.js` L12; `docs/heroes/index.html` loads `mounts.js` before `site-nav.js`.
- **Cross-links & cache-busting:** Stage actions open `Skill Dossier` (`View skill entry`) and `Share plaque`; `.hh-foot` links back to `/` and `/named/`. Registered in `build_html_cache_busting()` (`scripts/build_docs.py` L744).

---

## 9. Bridge and deferred states

Per `docs/agents/deferred-surface-convention.md`:

- **A2 stage backdrop (`#1326`, `#2482`):** On production `main`, Hall of Heroes continues serving `aov4-astrolabe-substrate.webp` as the static backdrop until candidate **A2** (`st-redesign-a2-hall-stage`, Terra PASS on `gaia-research` #338) receives its Phase I preview stamp (stamped on Phase I preview acceptance, not Claude-stamped); on the controlled Phase I dev preview branch (`dev/november-2026-cosmetics`), eligible Terra-verified **A2** MAY stage in situ for founder preview inspection.
- **`6★` tier omission:** `6★` sections remain absent from the DOM until a skill satisfies the `6★` Apex or Unique Impossible gate.

---

## 10. Assets

| Asset ID / Blob | Role on `/heroes/` | Source / Format | Stamp state | Fallback |
|---|---|---|---|---|
| **A2** (`st-redesign-a2-hall-stage`) | Single static ceremonial vitrine stage backdrop (`#1326`, `#2482`) | `3840×2160` master; `2560×1440` (`< 180 KB`) & `900×1200` WebP (`image-assets-codex-sol.md` L124–158) | **Candidate** (Terra PASS, `gaia-research` #338; preview stamp pending — stamped on Phase I preview acceptance, not Claude-stamped) | `aov4-astrolabe-substrate.webp` |
| `344138fe2966bd3daea583bc3b98afa2` | Current static astrolabe backdrop (`.hh-astro`, `1100px`) | `docs/assets/ascension-overdrive/aov4-astrolabe-substrate.webp` | Approved & unchanged | `.hh` radial gradients on `--ground` |
| `0d2eb07f0432c1cefb75dd02485bfb39` | Shared gold Origin wreath (`136.6%` centered via `atlas.css` L169–171) | `docs/assets/origin-wreath-gold.svg` (cached once) | Approved & unchanged | `Origin of <capability>` text |
| `7ecf86e4…`, `067317f2…`, `670ae5fd…`, `7601aada…`, `5a4f089a…`, `25a22d93…` | `240px` badge-tier AOV4 medallions (`c4`–`c6`, `d4`–`d6`) | `docs/assets/ascension-overdrive/` (`BLOBS.md`) | Approved & unchanged | `.rk` rank chip |

---

## 11. Open questions

1. **A2 preview stamp (`#2482`, `#1326`):** Candidate delivered with Terra PASS on `gaia-research` #338; preview stamp pending — stamped on Phase I preview acceptance, not Claude-stamped.
2. **Wreath CSS override cleanup:** Reconciling `.av-wreath` local `-14%`/`128%` CSS (`Heroes.dc.html` L102) with `atlas.css` L169–171 `136.6%` framing (`../DESIGN-SYSTEM.md` §7).
3. **Challenge marks on Hall stages:** Whether answered material-challenge wreath pins (`DESIGN.md` § Challenge) will surface on Hall plates once `gaia-challenge-projection/v1` ships.

---

## 12. Acceptance

- **1440 px & 390 px (Yggdrasil):** Renders all `4★+` plates from current authoritative `docs/api/v1/leaderboard.json` and `docs/graph/named/index.json` (`48` strictly as the `17 Nov 2026` prototype fixture baseline) across all `4★+` tier sections (`6★ Unique Impossible` / `6★ Apex` rendered alongside `5★ Unique`, `5★ Suite`, `4★ Unique`, `4★ Suite` when promoted, omitted while zero `6★` holders exist), plus explicit loading, empty, filter, and unavailable-source fallback states, leading with `240px` avatars, `136.6%` centered Origin wreaths, badge-tier AOV4 medallions, separate Fusion Score readouts (`CONTEXT.md` ruling), sticky `.rail` (`scrollTop` tracking) on desktop, and `.mbar` on `390px`.
- **Arbor lens visit:** Retains Yggdrasil standing presentation with `.lensnote` banner and `Switch to Yggdrasil` CTA; never reskins into green prestige.
- **Performance & guards:** Verifies `content-visibility: auto` (`contain-intrinsic-size: auto 600px`/`820px`), single `IntersectionObserver`, `?s=480`/`?s=64` avatars with 1st-stage preload only, shared wreath SVG, reduced-motion immediate `[data-seen]`, and `check_nav_mounts.py` / `check-lexicon.ts` exit `0`.
