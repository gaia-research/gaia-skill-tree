# Surface: Share Plaque

**Prototype board:** `founder/handovers/2026-11-20-skill-tree-redesign/prototype/project/Share.dc.html` (hosted by `Main.dc.html`)
**Live routes today:** Fullscreen modal (`#hohFullscreenModal`) on `/`, `/heroes/`, `/named/`, and `/u/<handle>/` (`docs/js/hoh-modal.js`, `docs/js/plaque.js`, `docs/heroes/hero-share.js`, `docs/js/profile-share.js`, and `docs/og/<handle>/<slug>.{svg,png}` via `scripts/generateOgCards.py`)
**Related issues:** None directly assigned (`design-docs-agy.md` L79; `1★` redaction invariant in `docs/agents/frontend-known-issues.md` L13)
**Status:** Design-intent specification for the approved **20 Nov 2026** prototype (`17 Nov 2026` data snapshot). **Docs only; no production wiring is authorized here.**

---

## 1. Purpose

Contributors and visitors open the **Share plaque** modal from any qualifying (`2★+`) Yggdrasil standing plaque to inspect a `1200×630` social share card, download it as PNG or self-contained SVG, copy its profile permalink, share to X or Instagram, or confirm authorship to copy a real `README.md` badge snippet.

---

## 2. Today

- **Live modal (`docs/js/hoh-modal.js`, `docs/js/plaque.js` `renderOg()`, `DESIGN.md` § Hall share modal; the naming-reveal script `docs/js/plaque-reveal.js` was never loaded by a live page and was removed in #2599):** Shared `#hohFullscreenModal` across `docs/index.html`, `docs/heroes/index.html`, `docs/named/index.html`, and `docs/u/<handle>/index.html`. Renders `plaque.renderOg()` immediately, then swaps in the pre-generated `docs/og/<handle>/<slug>.svg` (inlining `.aov` artwork) or falls back to `.png`. *(Note: `docs/share/index.html` is the separate `gaia share` bundle page and is not the Share plaque modal.)*
- **Controls today (`docs/js/hoh-modal.js` L476–785):** Includes `"Are you @handle?"` confirm pill, optional `Add to your README.md!` panel (fetching `docs/badges/registry.json` for `?repo=` and `docs/badges/_assets/<handle>/<slug>.svg`), Download PNG/SVG popover, Copy permalink, Share on X, Share on Instagram, fullscreen toggle, `2000 ms` idle chrome fade, cursor parallax (`±25px`), and `3000 ms` toast (`#hohFsToast`).
- **What is dated (`Brief.dc.html` L83, `scripts/generateOgCards.py`):** Same flow and controls, but `hoh-modal.js`, `plaque.js`, and `generateOgCards.py` render the older `INK_NIGHT` (`#0e0d20`) two-column engraved card and legacy `.hoh-fs-*` modal chrome rather than the warm-obsidian `.atlas` design system.

---

## 3. Approved design

Same flow and controls redrawn in the `.atlas` system (`Share.dc.html`, `Brief.dc.html` L83, `../DESIGN-SYSTEM.md`):

1. **Fullscreen stage & backdrop (`.sh`, `data-world="ygg"` fixed, `Share.dc.html` L87–92):**
   - `position: fixed; inset: 0; z-index: var(--z-tip)` over `oklch(0.12 0.006 75)` and `.sh-bg` (`yggdrasil-backdrop-941.webp` at `opacity: .3` with radial vignette, cursor-shifted `±25px` when motion is allowed).
   - Top chrome (`.sh-top.chrome`): Diamond Seal + `Gaia Skill Tree` `.brand` lockup and `44×44px` close `.sq` button.
2. **`1200×630` plaque card (`.og-fit` / `.og`, `Share.dc.html` L94–117):**
   - Scaled proportionally via `ResizeObserver` (`scale(clientWidth / 1200)` inside `width: min(100%, 1080px, calc((100vh - 230px) * 1.905))`) over warm-obsidian gradient (`oklch(0.19 0.01 75)` → `oklch(0.13 0.008 75)`), `.og-tree` silhouette, and double gold hairline `.og-frame`.
   - **Left `.og-crest`:** `340px` circular avatar `.ph`, gold `.ring`, gold Origin wreath `.wr` when `p.o` is true, and `116px` AOV4 medallion `.md`. *(Note: `Share.dc.html` L43, L242, L269 currently size `.og-crest .wr` at `436px`/`340px` = `128.2%`; production wiring must reconcile this to the canonical `136.6%` Origin wreath framing in `atlas.css` L169–171 and `design-docs-agy.md` L60.)*
   - **Right `.og-txt`:** Kicker (`Gaia Skill Tree · Hall of Heroes` at `4★+`, `Gaia Skill Tree · Named skill` at `2★–3★`), rank `.og-rank` (`--rank-4-unique-ink` / `--rank-5-unique-ink` for Unique contrast), italic `EB Garamond` `.og-slug` (`92px`, stepping to `66px` when `slug.length > 13`), optional `.og-title`, **Honor Red** `.og-by` `@<handle>`, `.og-stats` (`Trust Magnitude` + `Origin of <capability>`), and `.og-foot` (`gaiaskilltree.com/u/<handle>` + `Gaia`).
3. **Authorship confirmation & README badge overlay (`Share.dc.html` L119–135):**
   - Top-center `.confirm.chrome` pill (`"Are you @handle?"`, `Yes` `.pill.yes` / `No` `.pill`). `No` dismisses the pill; `Yes` opens `.readme.chrome` (`Add to your README.md`) with minimize (revealing `.restore` `README badge` pill) and close buttons.
   - Displays the real generated SVG badge from `docs/badges/_assets/<handle>/<slug>.svg` inside `.badge-box` (with `"1★ skills have no badge"` guard if `< 2★`), copyable Markdown `.code` snippet (`[![Gaia](https://gaiaskilltree.com/badges/_assets/<handle>/<slug>.svg)](https://gaiaskilltree.com/u/<handle>/)`), repo-ownership note, and `Get all your badges →` link.
4. **Bottom actions, idle chrome & toast (`Share.dc.html` L137–153, L202–222):**
   - `.sh-bar.chrome` holds four `44×44px` `.sq` buttons and state controls:

   | Control / Behavior | Prototype (`Share.dc.html`) | Production counterpart (`hoh-modal.js` / `og/`) |
   |---|---|---|
   | **Download (`PNG` / `SVG`)** | `.pop` popover (`1200 × 630`); `png()` draws to `<canvas>`, `svg()` embeds data-URI `<image>`s client-side. | Serves pre-rendered `docs/og/<handle>/<slug>.png` and self-contained `docs/og/<handle>/<slug>.svg`. |
   | **Copy link** | Copies `https://gaiaskilltree.com/u/<handle>/#<id-with-dash>`, emits `.toast`. | Copies identical permalink (`hoh-modal.js` L638, L731). |
   | **Share on X / Instagram** | X opens `twitter.com/intent/tweet`; Instagram copies `og/` URL + opens `instagram.com`. | Identical X intent and Instagram clipboard + open flow (`hoh-modal.js` L704–728). |
   | **Idle chrome & `.toast`** | `.idle` fades `.chrome` after `2200 ms` (paused while Download popover or README panel is open); `.toast` clears after `3200 ms`. | `.is-idle` fades chrome after `2000 ms`; `#hohFsToast` clears after `3000 ms` (`hoh-modal.js` L157, L299). |

---

## 4. Data

- **Plaque metadata:** Passed from the triggering surface (`Home` pedestals, `Hall of Heroes` stages, `Skills · Specimens`, or `Skill Dossier`) backed by `docs/graph/named/index.json` and `docs/graph/ledger/data.json` (**17 Nov 2026** snapshot; prototype `SAMPLE` uses `safishamsi/graphify`, `318.14 · Grade S`, `BLOBS.md`).
- **README badges (`/_blob/42c70ced95d3d825de36f2ef46d51ca5`, built by `prototype/tools/hall_data.py`):** Maps generated `docs/badges/_assets/<handle>/<slug>.svg` markup (`docs/badges/registry.json` in live `hoh-modal.js`).
- **Export pipeline (`Brief.dc.html` L107, `Share.dc.html` L220, `scripts/generateOgCards.py`):** Prototype renders PNG (`<canvas>`) and SVG (embedded data-URI `<image>`s) client-side; production serves pre-rendered `docs/og/<handle>/<slug>.{png,svg}` Class S files.
- **Redaction & missing states:** `1★` and `0★` skills are blocked from opening the live share modal (`hoh-modal.js` L483 `isRedacted`) and display `"1★ skills have no badge"` in `Share.dc.html` L126; offline badge fetches show `"Badge preview unavailable offline"`; missing `tm` renders `—`.

---

## 5. Yggdrasil and Arbor

Per `../EXPERIENCE-MANIFESTS.md` §4B, **Share plaque** is **Yggdrasil-only** (`tree-owned`) and **omitted in Arbor**:

- `Share.dc.html` fixes `data-world="ygg"`. Share triggers appear only on Yggdrasil standing plaques (`Home` pedestals, `Hall of Heroes` stages, `Skills · Specimens` cards, `Skill Dossier` stage). Under `[data-world="arbor"]`, standing plaques, medallions, Origin wreaths, and Share triggers are all omitted.

---

## 6. Phone

At `390 px` (`Share.dc.html` L34, L66, L84):

- `.og-fit` scales the `1200×630` card cleanly to fit the viewport width without clipping (`scale(clientWidth / 1200)`).
- `@media (max-width: 640px)` tightens `.confirm` (`top: 70px`) and `.readme` (`width: min(440px, calc(100% - 2rem))`, `bottom: 86px`); `.sh-bar` keeps `44×44px` square controls and `.toast` wraps within `min(90%, 520px)`.

---

## 7. Accessibility and motion

Shared rules live in `MOTION-AND-ACCESS.md` (planned `#2484` deliverable, `../README.md` §4) and `../DESIGN-SYSTEM.md` §6–7. Surface specifics:

- **Dialog & focus management (`Share.dc.html` L87, L186–191, L295–304):** `role="dialog" aria-modal="true" aria-labelledby="sh-title"`, moves initial focus to the close button when opened as a modal (`!inline`), traps `Tab` / `Shift+Tab` within visible focusables, dismisses the Download popover first then closes the modal on `Escape`, and restores `lastFocus` on unmount (live `hoh-modal.js` also marks body siblings `inert` and exits native fullscreen cleanly before hiding).
- **Readouts & reduced motion:** `.og` carries `role="img" aria-label="Share card: /<slug> by @<handle>, ..."`; `.toast` uses `role="status"`. Under `prefers-reduced-motion: reduce`, `.chrome` and `.sh-bg` transitions are disabled (`L26`) and cursor parallax (`onMove` L307) is skipped.

---

## 8. Entrypoints

Per `docs/agents/design-entrypoints.md`:

- **Not a standalone page:** Omitted from primary nav, footer, and `window.GAIA_MOUNTS` (`docs/js/mounts.js` `'share'` belongs to the unrelated `docs/share/index.html` bundle page).
- **Trigger surfaces & outbound links:** Opened from Yggdrasil plaques on `Home`, `Hall of Heroes`, `Skills · Specimens`, and `Skill Dossier`. The README panel links out to `/badges/` (`Get all your badges →`); copied permalinks point to `gaiaskilltree.com/u/<handle>/#<id>`. Cache-busting on `plaque.js`, `plaque-reveal.js`, and `hoh-modal.js` is handled via `scripts/build_docs.py`.

---

## 9. Bridge and deferred states

Per `docs/agents/deferred-surface-convention.md`:

- **Client-side prototype export vs. `docs/og/` (`Brief.dc.html` L107, `Share.dc.html` L220):** Prototype canvas/SVG generation is temporary for standalone preview (`"Production serves the pre-rendered card from og/."`); production wiring updates `scripts/generateOgCards.py` alongside `docs/js/plaque.js` and `docs/js/hoh-modal.js` so `docs/og/<handle>/<slug>.{svg,png}` Class S artifacts stay authoritative.

---

## 10. Assets

| Asset / Blob | Role in Share plaque | Source / Format | Stamp state | Fallback |
|---|---|---|---|---|
| `6a2d8698de517f2560e94464141478fb` | Modal parallax backdrop (`.sh-bg`) & card tree silhouette (`.og-tree`) | `docs/assets/world-tree/yggdrasil-backdrop-941.webp` | Approved & unchanged | Warm-obsidian gradient ground |
| `0d2eb07f0432c1cefb75dd02485bfb39` | Gold Origin wreath (`.og-crest .wr`) | `docs/assets/origin-wreath-gold.svg` | Approved & unchanged | Text `Origin of <capability>` |
| `a683094e…`..`25a22d93…` | AOV4 rank medallions (`c1`–`c6`, `d4`–`d6`, `116px` `.md`) | `docs/assets/ascension-overdrive/` (`BLOBS.md`) | Approved & unchanged | `.og-rank` text label |
| GitHub avatar & README SVG | `340px` crest photo (`?s=480`) & sanitized README badge preview | `avatars.githubusercontent.com/<handle>?s=480`, `docs/badges/_assets/` | Approved & generated | Offline notice / identicon fallback |

No new `A1`–`A5` or `R1`–`R3` requests target this surface (`Handoff.dc.html`).

---

## 11. Open questions

1. **Wreath framing reconciliation:** `Share.dc.html` `.og-crest .wr` (`436px` over `340px` = `128.2%` at `-48px` inset, L43, L242, L269) must be reconciled to the canonical `136.6%` (`82%` photo / `112%` wreath, `-18.3%` inset) framing (`atlas.css` L169–171, `design-docs-agy.md` L60) in both the DOM preview and `scripts/generateOgCards.py`.
2. **Honesty Mode & `?repo=` badge snippet resolution:** Reconciling live `hoh-modal.js` (`badges/registry.json` `?repo=` lookup) with `Share.dc.html` L287 direct `/badges/_assets/<handle>/<slug>.svg` URLs.
3. **Live fullscreen & naming-reveal continuity:** Confirming whether `hoh-modal.js` native fullscreen toggle stays wired into the redesigned modal shell. There is no live naming-reveal handoff: `plaque-reveal.js` was unloaded before the redesign and was removed in #2599.

---

## 12. Acceptance

- **1440 px & 390 px (Yggdrasil):** Modal opens from Yggdrasil plaques on `Home`, `Hall of Heroes`, `Skills · Specimens`, and `Skill Dossier`; `1200×630` card scales smoothly via `ResizeObserver`; `.og-crest` renders canonical `136.6%` Origin wreath + medallion; `"Are you @handle?"` reveals real README SVG badge + copyable Markdown; Download PNG/SVG (`docs/og/` in production), Copy link, X, and Instagram work; idle chrome fades after `2200 ms` and `.toast` clears after `3200 ms`.
- **Arbor omission & `1★` redaction:** Trigger buttons are completely absent in Arbor; `<= 1★` skills cannot open the share modal (`isRedacted()`).
- **Accessibility & guards:** Focus trap, `Escape` dismissal order (popover → modal), `lastFocus` restore, reduced-motion parallax/transition disable, and `npx -y tsx scripts/lexicon/check-lexicon.ts` exit `0`.
