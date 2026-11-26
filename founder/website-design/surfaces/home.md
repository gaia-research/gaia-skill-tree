# Surface: Home (`/`)

**Prototype boards:** `founder/handovers/2026-11-20-skill-tree-redesign/prototype/project/Home.dc.html`, `Main.dc.html`
**Live route today:** `/` (`docs/index.html`)
**Related issues:** [#2462](https://github.com/gaia-research/gaia-skill-tree/issues/2462), [#2464](https://github.com/gaia-research/gaia-skill-tree/issues/2464)
**Data snapshot:** **17 Nov 2026** (`founder/handovers/2026-11-20-skill-tree-redesign/prototype/README.md`)

---

## 1. Purpose

The homepage is the public entry point to `gaiaskilltree.com`, orienting builders, skill contributors, and researchers within one adaptive shell (`founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §1–3). Visitors arrive to inspect the active Tree projection (**Yggdrasil IV** standing monument by default, or **Arbor I** behavioral instrument via the header Lens switch), search canonical capabilities and named skills, install or invoke the Gaia CLI, and navigate into deeper Explorer, Leaderboard, Evidence, Report, and Observatory surfaces.

## 2. Today

Today's `/` route is rendered by `docs/index.html`, styled by `docs/css/styles.css`, `docs/css/world-tree-hero.css`, `docs/css/ascension-overdrive-v4.css`, and `docs/trust/leaderboard/leaderboard.css`, and driven by `docs/js/hud-toggle.js`, `docs/js/site-nav.js`, `docs/js/site-footer.js`, `docs/trust/leaderboard/leaderboard.js`, and `docs/js/ascension-overdrive-v4.js`.

Per `prototype/project/Brief.dc.html` (§ Coverage matrix and § Design-to-production boundary), the dated elements on `/` today are:

- **Navigation and chrome (`docs/js/site-nav.js`):** Rainbow per-link colors and a solid Apex Gold GitHub star pill (`#fbbf24`), replaced by the shared shell in [`navigation-and-footer.md`](./navigation-and-footer.md).
- **Section eyebrows and card grids (`docs/index.html`):** Centered kickers (e.g., `Registry honors`) on every section and card-grid treatments across `#ecosystem`, `#paths`, `#review-showcase`, and `#evidence-cycle`.
- **Duplicate legacy Hall markup (`docs/index.html` L501–519):** An archived `<template id="hall-of-heroes-legacy-template">` block sitting alongside `#hall-of-heroes`.
- **Trust leaderboard placement (`docs/index.html` L521–607):** `#trust-preview` embeds the full `trust/leaderboard/` panel with a methodology accordion rather than a compact homepage cut in the shared shell.
- **Three-names text block (`docs/index.html` L644–687):** `#ecosystem` (`"Gaia is three names"`) renders three bordered summary cards instead of the Observatory threshold band.
- **Two-terminal simulator and static grade bar (`docs/index.html` L881–926, L1191–1245):** `#review-showcase` and `#evidence-cycle` use legacy simulator/bar markup rather than the ordered 5-station assay line and live proportional alloy bar.
- **No Arbor composition:** `/` renders Yggdrasil IV only; there is no Tree lens switch or Arbor homepage composition (`#1736`, `#2464`).

## 3. Approved design

`Home.dc.html` implements an adaptive section sequence (`../EXPERIENCE-MANIFESTS.md` §2–4) governed by `world` (`ygg` or `arbor`), built from the components in `../DESIGN-SYSTEM.md` §6.

### Yggdrasil IV (`default`)

1. **Monument Hero (`tree-owned`, `Home.dc.html` L163–253):**
   - Full-bleed `Scene.dc.html` (`mode="hero"`, `align="hero"`, `height="800px"`) over `yggdrasil-backdrop-941.webp`, masked by `.hero-scrim`, with a top-right `.tree-cta` (`Explore in 3D`) button opening `Explorer3D.dc.html`.
   - Left column (`.hero-copy`): one `.plate` (`Plate I · The World Tree · Snapshot 17 Nov 2026`), `.display.hero-title` (`Gaia` / `.gold-line` `Skill Tree`, `84 px` ceiling), `.lede`, `.search-cta` (`Search 317 capabilities and 436 named skills`, `⌘K`), `.install` block with OS `.seg` (`macOS / Linux` | `Windows`) + copyable command row, and two `.link` triggers (`Explore the tree`, `Submit a skill`).
   - Bottom `.strip` ledger: `317 capabilities · 436 named skills · contributors · 3 Ultimate · Apex unclaimed · Ledger 17 Nov 2026`.
   - **Fixed-nav clearance (`docs/agents/fixed-nav-clearance.md`):** **Prototype-to-canon discrepancy:** `Home.dc.html` L42 leaves `padding-top: 0` on the outermost `.hero` body-child container and applies `padding-top: clamp(5rem, 9cqi, 8.5rem)` only on the nested `.hero-copy`, which violates `docs/agents/fixed-nav-clearance.md` (forbidding `padding-top: 0` on the outermost body-child container and clearance only on a nested child, and mandating `5rem` base / `8rem` desktop full-shell top clearance on that outermost container). Production must place the `5rem` base / `8rem` desktop clearance on the outermost body-child container, achieving full-bleed visuals via backdrop positioning/background layer behind that clearance (or an explicit founder-approved canon exception to `fixed-nav-clearance.md`).
2. **Hall of Heroes pedestals (`tree-owned`, L258–296):** `.hall` split pairing summary copy (`48` `4★+` plates, `3` at `5★`, `6★ Apex` unclaimed) + `Enter the Hall` `.btn-ghost` and `All contributors` `.link` with 4 `.pedestals`: 3 × `5★` pedestals (`Ultimate` / `Unique Ultimate`) showing wreathed avatar (`82%` photo / `112%` wreath = `136.6%` centered), AOV4 medallion (`.md`: `c5`/`d5`), `.sk-name`, Honor Red `.handle`, `.rk`, `S` `.metal`, and `.ped-share` Share plaque trigger, plus 1 dashed unclaimed `6★ Apex` plinth (`.ped.apex`, grayscale `c6` medallion at `0.2` opacity).
3. **Leaderboard compact (`tree-owned`, L298–300):** Imports `Leaderboard.dc.html` (`compact=true`), rendering the vertical Trust Magnitude bar chart (`250px` tall, top 40 bars, `24px` contributor avatars + wreaths, evidence-type `.tabs`, search, and `Full leaderboard` `.btn-ghost`) in the homepage slot previously held by the Trust Ledger (founder ruling, 20 Nov 2026).
4. **Begin console (`shared`, L418–446):** `.console` split (`Put your skills on the record`) and `.console-box` with 3 `.tabs` (`Install the CLI`, `Submit a repo`, `Prompt your agent`) and `.code` blocks (`curl … | sh`, `gaia init`, `gaia scan`, `gaia tree`, `gaia push`).
5. **How a skill is reviewed (`tree-owned`, L450–466):** Ordered 5-station `<ol class="assay">` line: `1` Intake → `2` Topology review (human gate, `.human` accent ring) → `3` Evidence pipeline → `4` Ingest and appraise → `5` Calibration (human gate, `.human`).
6. **Ascension Overdrive (`tree-owned`, L468–483):** Locked capture of live `/#ascension` (`#975`) inside `.locked` with `.locked-tag` and a collapsible `880px` `.locked-window`. Specified in [`ascension-overdrive.md`](./ascension-overdrive.md).
7. **Evidence, graded like metal (`tree-owned`, L485–503):** `.section-head` (`Open the Evidence Library` `.link`), proportional `.alloy` bar of 5 `.ingot` segments (`S`, `A`, `B`, `C`, `-`), and 5 `.metals` tiles showing count and percentage of `778` named-skill rows (`17 Nov 2026`).
8. **Meta reports (`tree-owned`, L505–521):** `.reports` split pairing the featured latest Meta report (`.rep-feature`, with `Read the report` and `Full changelog of skills` `.link` actions) with `.rep-list` (`5` recent reports).
9. **Observatory threshold (`shared`, L525–537):** `.section-tight` (`One house, three rooms`, `Enter the Observatory` `.link`) above the 3-aperture `.threshold` strip (`Gaia Skill Tree`, `Gaia Research`, `Gaia Skill Heaven`).

### Arbor I (`[data-world="arbor"]`, `Home.dc.html` L170–252, L305–446, L525–537)

1. **Framed Instrument Hero (`replaced`):** `.hero-scene` clips to `inset(104px 3rem 104px 45% round 10px)` inside `.hero-frame` corner brackets, with `.frame-top` `.proto-tag` (`Prototype topology · positions are illustrative until the Arbor projection lands`) and `.frame-hud` (`Clear`/`Heaven`/`Hell`/`Ultra` `.wx` controls + 3-edge legend: `duplicates`, `unlocks`, `recovers`). Left column renders `.plate` (`Lens · Arbor I · Behavioral projection`), condensed `Arbor` `.display`, 4-cell `.readout` (`22` Pinned subjects, `3` Declared relations, `0` Observed pairs, `0` Hell-Heaven stamps), `Open the instrument` `.btn-solid` + `How stamps are earned` `.btn-ghost`, and 4-item `.strip` ending in `Absence means not evaluated, never safe`.
2. **Two lenses, one skill (`tree-owned`):** `.two-q` comparison (`Yggdrasil asks: What has this capability earned?` vs. `Arbor asks: What does this capability do?`) on `mattpocock/grill-me` (`3★ Evolved · Trust grade B (63.71)` vs. `pinned subject · 1 declared relation · Hell-Heaven: no accepted record`).
3. **Declared relations (`tree-owned`):** `.rel-row` list of the `3` expert-declared, unmeasured relations (`duplicates`, `unlocks`, `recovers`) with distinct non-color SVG path/dash glyphs, conditions, and `.proto-tag` (`Real records · expert-declared · unmeasured`).
4. **Runtime weather (`tree-owned`):** 3 `.wx-card` explanatory cards (`Heaven converges`, `Hell explores`, `Ultra governs`).
5. **Hell-Heaven stamps (`tree-owned`):** 6 placeholder `.stamp` slots (`Heaven-native`, `Heaven-safe`, `Hell-native`, `Hell-safe`, `Dual-safe`, `Ultra-ready`), all labelled `Specimen · not issued`, linking to Benchmarks.
6. **Pinned subjects (`tree-owned`):** `.subjects` grid of all `22` pinned subjects with behavioral identity SHA prefix, linking to Dossier.
7. **Begin console (`reordered`):** Shared 3-tab console moved after Pinned subjects with Arbor context copy (`One skill, both Trees`).
8. **Observatory threshold (`shared`):** Shared 3-aperture closing band.

## 4. Data

All prototype counts come from the **17 Nov 2026** registry snapshot (`prototype/README.md`, `prototype/BLOBS.md`, `prototype/tools/fixtures_v2.py`). Production rendering must separate four distinct data states across every surface metric: **(1) unavailable data** (fetch failure or unshipped contract → explicit unavailable disclosure), **(2) unmeasured** (`.unknown` / `not measured` / `Specimen · not issued` — never `safe` and never masquerading as verified `0`), **(3) verified zero** (authoritative `0` printed muted; dashed unclaimed `6★ Apex` plinth only when authoritative leaderboard reports zero `6★` holders), and **(4) filtered-empty** (empty match under active query/filters):

| Metric / Section | 17 Nov 2026 Snapshot Count | Repository Authoritative Source(s) | Unavailable / Unmeasured / Verified-Zero / Filtered-Empty Behavior |
|---|---|---|---|
| Generic capabilities & links | `317` capabilities (`501` links in Explorer/Flow) | `docs/graph/gaia.json` (live file updated post-snapshot to `318`) | Unavailable: explicit unavailable disclosure or dated `17 Nov 2026` snapshot fallback (`States.dc.html`); Verified zero: empty-registry disclosure; Filtered-empty: empty-match message |
| Named skills | `436` named skills (`482` in `Skills · Flow` fixture) | `docs/graph/named/index.json`, `docs/api/v1/search-index.json` (`docs/index.html` L415 holds `437`) | Unavailable: explicit unavailable disclosure / dated snapshot disclosure (`States.dc.html`); Verified zero: empty-registry state; Filtered-empty: no-match message |
| Hall of Heroes plates | `48` at `4★+` (`3` at `5★`, `0` at `6★ Apex`) | `docs/graph/named/index.json`, `docs/api/v1/leaderboard.json` | Renders promoted `6★` holders if present; Verified zero `6★` holders: renders dashed unclaimed `6★ Apex` plinth (`ped.apex`) only when authoritative leaderboard reports `0` `6★` holders; Unavailable (fetch failure): explicit unavailable state (`States.dc.html`) |
| Leaderboard & Trust Ledger | `352` records | `docs/api/v1/leaderboard.json`, `docs/graph/ledger/data.json` (live 2026-11-24 files hold `353`) | Unavailable: explicit unavailable disclosure; Verified zero: empty-leaderboard notice; Filtered-empty: `No skills match these filters.` |
| Evidence alloy & tiles | `778` named-skill rows (`1,032` live library incl. generics) | `docs/graph/named/index.json`, `docs/graph/gaia.json` | Production labels which pool is counted (`Brief.dc.html` L197); Verified zero tier count: muted `0`; Unavailable: explicit unavailable disclosure (never masquerading as `0` rows) |
| Meta reports & changelog | Featured + `5` recent reports (`5,306` timeline events) | `docs/api/v1/reports/`, `docs/graph/gaia.json`, `docs/graph/named/index.json` | Loading: `Loading the latest report`; Verified zero: empty-reports notice; Unavailable: explicit unavailable disclosure |
| Arbor coverage & relations | `22` pinned subjects, `3` declared relations, `0` observed pairs, `0` HH stamps | `docs/graph/arbor/edges.json`, `docs/graph/arbor/runtime/index.json` (live file updated to `45` subjects); **no served pair-count or Hell-Heaven stamp projection endpoint exists yet in `docs/graph/arbor/`** | Unmeasured (unshipped pair/stamp contracts): `Specimen · not issued` / `.unknown` `not measured` (never `safe` and never masquerading as verified `0`); Verified zero (authoritative served count `= 0`): `0` printed muted; Unavailable (fetch failure): explicit unavailable-source error state (`States.dc.html`) |
| Challenges (Dossier/Evidence linkouts) | `0` subjects (`unavailable`) | `docs/graph/challenges/index.json` (`gaia-challenge-projection/v1`) | Unavailable (`sourceStatus: "unavailable"` or fetch failure): explicit `unavailable` state (`States.dc.html`), distinct from verified zero challenges and unmeasured states |

## 5. Yggdrasil and Arbor

Per `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §3 and `../EXPERIENCE-MANIFESTS.md` §4, switching the header Lens replaces the full narrative program rather than recoloring Yggdrasil:

- **Omitted in Arbor:** Hall of Heroes pedestals, compact Leaderboard, How a skill is reviewed (assay), Ascension Overdrive (`/#ascension`), Evidence alloy/tiles at homepage prominence, and Meta reports. None is reskinned into green prestige because Arbor does not rank capabilities, holds no star ladder, and refuses to fabricate behavioral leaderboards or benchmark stamps while no served Arbor pair-count or Hell-Heaven stamp projection contract exists yet in production (rendered as `0` observed pairs and `0` stamps in the `17 Nov 2026` prototype fixture, and as explicit unmeasured/`not issued` states in production until those contracts ship).
- **Identity preserved:** Toggling the Lens preserves the selected skill (`mattpocock/grill-me` / `interview-me` by default), sweeps the page between warm obsidian / antique gold / `EB Garamond` and washed charcoal / Arbor green / condensed `Bricolage Grotesque` (`75%`), and resets local Arbor runtime weather to `Clear` when leaving Arbor (`Home.dc.html` L639).

## 6. Phone

At `390 px` (`Home.dc.html` L66–158, `Mobile.dc.html` L28–29, `atlas.css` L430):

| Container breakpoint | Component / Section | 390 px Behavior |
|---|---|---|
| `<= 1000px` | `.hall` | Stacks summary copy above pedestals (`1fr`). |
| `<= 900px` | `.console`, `.reports`, `.rep-list li` | Stacks split panels and report date/title rows to `1fr`. |
| `<= 900px` | `.assay` | Converts 5-station sequence to a vertical timeline with left connector rail. |
| `<= 900px` | `.rel-row`, `.stamps` | Relations stack vertically; 6 stamp slots reflow to 3 columns. |
| `<= 860px` | `.hero`, `.wx-grid` | Hero reorders (`order: 1` `.hero-copy` — prototype `Home.dc.html` L154 `padding-top: 2.5rem` is non-compliant below the fixed nav unless the outermost container supplies `>= 5rem` (`80px`) mobile clearance; production requires `>= 5rem` (`80px`) top clearance above `.hero-copy` at `<= 860px`; `order: 2` `.hero-scene` at `420px` height with `clip-path: none`, `order: 3` `.strip`); `.hero-scrim`, `.hero-frame`, `.frame-hud`, `.frame-top` hide; `.show-sm-wx` puts Arbor `.wx` in `.hero-copy`; `.tree-cta` moves to bottom-right (`44px` min-height); weather cards stack `1fr`. |
| `<= 760px` | `.metals`, `.two-q`, `.threshold` | Metal tiles reflow `5` → `2` columns; Two lenses and Observatory threshold stack `1fr`. |
| `<= 640px` / `<= 600px` / `<= 560px` | `.pedestals`, Overdrive, `.locked-tag` | Pedestals reflow `4` → `2` columns; Overdrive swaps to phone capture (`4ef143c437116175bb61ebf5456688ed`); `.locked-tag` wraps cleanly. |

## 7. Accessibility and motion

Shared motion, focus, contrast, and keyboard rules live in `../MOTION-AND-ACCESS.md` (forthcoming under `#2484`) and `../ARBOR-WEATHER.md`. Surface-specific requirements on `/`:

- **Landmarks & ARIA:** Every section carries `aria-labelledby` or `aria-label`; the Begin console implements `role="tablist"`, `role="tab"` (`aria-selected`), and `role="tabpanel"`; OS and `.wx` switches use `role="group"` with `aria-pressed`; `.readout` uses `role="list"` / `listitem`; `.alloy` carries `role="img"` with a text `aria-label` summarizing every metal count; `.ped-open` / `.ped-share` and Leaderboard bars carry descriptive `aria-label`s.
- **Weather transitions & safety:** Runtime weather changes play `.wxfx` via compositor-only WAAPI (`transform` and `opacity`), enforcing WCAG 2.3.1 (`<= 3` flashes in any 1 s window), zero full-screen red, `<= 55%` light-sheet opacity, non-stacking animation cancellation, and a polite `.wx-live` `aria-live="polite"` announcement (`Home.dc.html` L538, L567–629).
- **Reduced motion (`prefers-reduced-motion: reduce`):** Entrance `.enter`/`.fade` timings collapse (`atlas.css` L358–360), `Scene.dc.html` halts idle motion and renders on input only, and `.wxfx` collapses to a single `150 ms` crossfade (`Home.dc.html` L585).

## 8. Entrypoints

Per `docs/agents/design-entrypoints.md` and `docs/agents/frontend-known-issues.md`:

- **Nav, footer, and `mounts.js` (Guard D):** `/` is the root page; clicking the header Diamond Seal + wordmark (`Main.dc.html` L37) or Footer `Explore · Home` returns here. `/` sits at `docs/index.html` and needs no entry in `window.GAIA_MOUNTS` (`docs/js/mounts.js`), whereas new subdirectories linked from `/` (`Tree Explorer`, `Observatory`, or a dedicated `Leaderboard` mount) must register in `mounts.js` and load `mounts.js` before `site-nav.js`.
- **Cross-links & cache-busting:** `/` links directly to `Explorer3D`, `Tree Explorer`, `Skills`, `Leaderboard`, `Hall of Heroes`, `Contributors`, `Evidence Library`, `Benchmarks`, `Reports`, `Changelog`, `Docs`, and `Observatory`. Production wiring must register `docs/index.html` and any new assets in `build_html_cache_busting()` in `scripts/build_docs.py`.

## 9. Bridge and deferred states

Per `docs/agents/deferred-surface-convention.md`:

- **Illustrative Arbor topology (`#1736`):** Until the production `ArborProjection` adapter lands, the Arbor hero renders deterministic 5-plane fixture coordinates marked by `.proto-tag` (`Prototype topology · positions are illustrative until the Arbor projection lands`, `Home.dc.html` L171), and Declared relations carries `.proto-tag` (`Real records · expert-declared · unmeasured`, L332). Shipping a live bridge state before projection parity requires a `.wip-banner` (`role="note"`) linking `#1736`.
- **Deferred runtime & data dependencies:** Experience Manifest schema/loader (`#2464`), canonical `/tree/yggdrasil` & `/tree/arbor` routes (`#2464`), Blender gold-canon & geometry anchors (`#2463`), A1 Arbor plate (`#2482`), and observed behavioral pairs / Hell-Heaven stamp records (`#2462`, `#2464`, `#1508`).

## 10. Assets

Asset IDs align with `Handoff.dc.html`, `image-assets-codex-sol.md`, and `prototype/BLOBS.md` (canonical index in `../ASSET-REGISTER.md` once published under `#2484`):

| Asset ID / Blob | Role on `/` | Source / Format | Stamp state | Fallback |
|---|---|---|---|---|
| **A1** (`st-redesign-a1-arbor-plate`, `-hell`) | Arbor hero backdrop & glTF | `1600×1200` & `900×1200` WebP + Blender source (`#2482`, `#2463`) | **Candidate** (Terra PASS, `gaia-research` #338; preview stamp pending; Blender #2463 in `P1-MOTION`) | `.hero-frame` corner brackets + circuit `Scene` |
| `6a2d8698de517f2560e94464141478fb` | Yggdrasil hero raster backdrop | `docs/assets/world-tree/yggdrasil-backdrop-{941,480}.webp` | Approved & unchanged | Live `Scene` / static `941.webp` poster |
| `0d2eb07f0432c1cefb75dd02485bfb39` | Origin wreath on Hall pedestals & Leaderboard bars | `docs/assets/origin-wreath-gold.svg` (`82%`/`112%` = `136.6%`) | Approved & unchanged | Text Origin status |
| `067317f281dd6808e896e3baa06d8a89`, `5a4f089a79116491433e15afa4296e82`, `670ae5fd0ba207ea8ec029f130247610` | Hall pedestal medallions (`c5`, `d5`, `c6` unclaimed) | `docs/assets/ascension-overdrive/aov4-{c5,d5,c6}-*.webp` | Approved & unchanged | `.rk` rank chip |
| `ac2cc5993d8a4b999aefcac268fcfe49`, `4ef143c437116175bb61ebf5456688ed` | Locked Ascension Overdrive desktop & phone captures | Screenshots of live `/#ascension` | Capture only (live DOM unchanged) | Live `#ascension` section |

## 11. Open questions

1. **Leaderboard Yggdrasil IV contested marks:** `GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §3 retains contested/challenge standing marks on the Yggdrasil leaderboard, which `Home.dc.html` / `Leaderboard.dc.html` do not yet render (`prototype/README.md`).
2. **Hell-Heaven stamp artwork:** Placement of the 6 stamp slots in Arbor Home is approved; artwork remains an unratified placeholder (`design-docs-agy.md` L63).
3. **A1 delivery & Blender gold canon:** Whether Blender is available in Sol's environment for the A1 trace glTF and `3200×2400` master (`image-assets-codex-sol.md` L91–95, `#2482`, `#2463`).
4. **Experience Manifest loader & `/tree/` routes:** How `docs/` loads Experience Manifests (`../EXPERIENCE-MANIFESTS.md` §6) and whether deep links use `?tree=arbor` or `/tree/arbor` (`#2464`).
5. **Evidence pool labeling:** Prototype shows `778` named-skill rows while the live library counts `1,032` rows (including generic-layer rows); production UI must state which pool is displayed (`Brief.dc.html` L197).
6. **Real-GPU Ultra frame rate:** `Brief.dc.html` L183 measured `39–50 fps` during 1440px `Ultra` entry under headless software rendering (`60 fps` idle); real-GPU measurements remain owed.

## 12. Acceptance

A later wiring PR for `/` passes when verified at `1440 px` and `390 px` in both worlds:

1. **Yggdrasil IV at `1440` & `390`:** Outermost body-child container passes `docs/agents/fixed-nav-clearance.md` (`>= 5rem` mobile, `>= 8rem` desktop, no `padding-top: 0` violation, zero fixed-nav overlap at `1440` and `390`, with full-bleed hero backdrop positioned behind that clearance); `Explore in 3D` opens `Explorer3D`; Hall pedestals (rendering `136.6%` centered Origin wreaths and any actual `6★ Apex` holder when promoted), compact vertical-bar Leaderboard, Evidence alloy bar + metal tiles (explicitly labeling the counted pool), Meta reports, and Changelog link verify dynamically against current authoritative JSON sources (`docs/api/v1/leaderboard.json`, `docs/graph/named/index.json`, `docs/graph/gaia.json`, `docs/api/v1/reports/`) with explicit loading, empty-filter, and unavailable-source fallback states (`3 × 5★ pedestals + 1 unclaimed 6★ Apex plinth` and `778 named-skill rows / 5 metal tiles` are strictly `17 Nov 2026` prototype fixture baseline expectations, never frozen live assertions); and Hero, Hall pedestals, compact Leaderboard, 3-tab Begin console, 5-station Review assay, locked Ascension Overdrive, Evidence alloy + metal tiles, Meta reports + Changelog link, and Observatory threshold render in exact order.
2. **Arbor I at `1440` & `390`:** Outermost body-child container passes `docs/agents/fixed-nav-clearance.md` (`>= 5rem` mobile, `>= 8rem` desktop, zero fixed-nav overlap); framed instrument hero clips at `45%` on desktop and stacks below `.hero-copy` (`420 px`) on phone; weather controls (`Clear`/`Heaven`/`Hell`/`Ultra`) trigger `.wxfx` within WCAG 2.3.1 flash bounds and announce via `aria-live`; coverage verifies against current authoritative Arbor JSON sources (`docs/graph/arbor/runtime/index.json` and `docs/graph/arbor/edges.json`, noting no served pair-count or Hell-Heaven stamp projection endpoint exists yet in `docs/graph/arbor/`; `22` pinned / `3` declared / `0` observed pairs / `0` stamps strictly as the `17 Nov 2026` prototype fixture baseline) with explicit loading, unmeasured (`Specimen · not issued` / `.unknown`), verified-zero, and unavailable fallback states; Yggdrasil standing sections (Hall, Leaderboard, Review assay, Overdrive, Evidence metals, Meta reports) are completely absent.
3. **Cross-cutting gates:** `prefers-reduced-motion: reduce` halts idle tree motion and replaces `.wxfx` with a `150 ms` crossfade; `npx -y tsx scripts/lexicon/check-lexicon.ts`, `python scripts/check_nav_mounts.py`, and `python scripts/check_html_sinks.py` exit 0, with `"Atlas"` never exposed in visitor-facing copy.
