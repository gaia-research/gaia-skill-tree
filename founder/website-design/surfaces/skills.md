# Surface: Skills (`Ledger`, `Specimens`, `By capability`, `Flow`)

**Prototype board:** `founder/handovers/2026-11-20-skill-tree-redesign/prototype/project/Skills.dc.html` (with Flow data in `BLOBS.md` / `tools/build-local-flow.py` and coverage notes in `Brief.dc.html`)
**Live route today:** `/named/` (`docs/named/index.html`, `docs/js/atlas-core.js`, `docs/js/atlas-skills.js`); skill rows open the dossier `/named/report.html?id=<id>` (`docs/js/atlas-dossier.js`). The prototype-era route used the now-retired `docs/js/named-skills.js` with `docs/js/skill-explorer.js`.
**Related issues:** `#1231`
**Status:** Design-intent specification for the approved **20 Nov 2026** prototype (`17 Nov 2026` data snapshot). **Docs only; no production wiring is authorized here.**

---

## 1. Purpose

Visitors come to **Skills** to search, filter, and browse every contributor-named implementation (`Named Skills`) and trace generic capability prerequisites across the whole registry. They leave either with a chosen skill to inspect in its Dossier (or Share plaque in Yggdrasil) or with a clear prerequisite/dependent lineage read in **Flow** — including capabilities that have no named skill yet.

---

## 2. Today

- **Live route & files (`docs/named/index.html`, `docs/js/named-skills.js`, `docs/js/skill-explorer.js`, `docs/js/plaque.js`):**
  - Renders `/named/` with a centered hero (`.named-hero`), sticky search + filter bar (`.ns-controls--sticky`), `All` / `Fusion` / `Basic` tabs, three view toggles (**`Tile`**, **`List`**, **`Flow`**), sort `<select>`, and click-through to the `#skillExplorer` overlay (`docs/js/skill-explorer.js`) or `#unnamedSkillPopup` for ghost nodes.
- **What is dated (`Brief.dc.html` L77, L111):**
  - Centered hero and legacy `Tile` / `List` mode naming instead of `Specimens` / `Ledger` and `By capability`.
  - No sticky rank/branch facet chips, no starless generic group headers, and no Arbor column/facet projection without stars.
- **Load-bearing live invariants (`docs/agents/frontend-known-issues.md` L29–49):**
  - `docs/js/skill-explorer.js` is split into **two IIFEs** (lines 1–1862 and 1864–end) with separate lexical scopes; shared helpers (such as `getRootPath()` and `version`) cannot be referenced across IIFEs without duplication or `window` attachment.
  - Any edit to `docs/named/index.html` or `docs/js/skill-explorer.js` requires verifying `/named/` opens 2★+ skills with all five sections (`Hero`, `Installation`, `Documentation`, `Upgrade Path`, `Evolution Changelog`) and working topbar actions (`SKILL.md`, `Repo`, `Report`, `Skill Tree`) with zero `[skill-explorer]` console warnings.

---

## 3. Approved design

Composed inside the shared `.atlas` shell (`../DESIGN-SYSTEM.md`). **Prototype-to-canon discrepancy (`docs/agents/fixed-nav-clearance.md`):** Relying on a `64px` sticky `.nav` header (`Main.dc.html`) with `padding-top: 0` on the outermost body-child container and top padding only on nested `.sk-head` violates `docs/agents/fixed-nav-clearance.md` (which forbids `padding-top: 0` on the outermost body-child container and nested-child-only clearance). **Production requirement:** Apply **`5rem` mobile / `8rem` desktop full-shell top clearance directly on the outermost body-child container** (zero `padding-top: 0` on the outermost container):

1. **Page header (`.sk-head`, `7fr 5fr`):**
   - Left: `.plate` (`Plate III · Named implementations · 436 records` in Yggdrasil; `Arbor I · Subjects and capabilities · 436 records` in Arbor, 17 Nov 2026 snapshot), `.h1` (`Named skills` / `Skills, as Arbor reads them`), and `.lede`.
   - Right: Yggdrasil-only Honor Red reminder (`"Your handle appears in Honor Red on every skill you hold"`) and shared `Register your repo` `.btn-ghost` (`Skills.dc.html` L92–97).
2. **Sticky search & facets toolbar (`.toolbar`, `top: 64px`, `z-index: var(--z-sticky)`):**
   - Top row: `.field` live search (`Search skills, capabilities, contributors`) + 4-mode `.seg` view switcher (**`Ledger`**, **`Specimens`**, **`By capability`**, **`Flow`**).
   - Bottom row (`.facets`, `role="group" aria-label="Filters"`): multi-toggle `.chip` pills (`aria-pressed`), world-specific (see §5).
3. **Count & prototype strip (`.count`):** Displays matched count alongside `.proto-tag` (`Prototype sample of the real registry · full list loads from the registry`).
4. **Four view modes (`Skills.dc.html` L126–214):**
   - **`Ledger` (`.rows` / `.srow`):** Dense 6-column rows (5 columns `.arow` in Arbor): structural glyph (`○`/`◇`/`◆`/`◉`), `.sk-name` + title, contributor `22px` `.lav` avatar + Honor Red `@handle` + `.starless` generic name, `.rk` rank chip (or Arbor pin label), `.meter.sm` + `.num` TM (or Arbor `.unknown` `Hell-Heaven not measured`), and rectangular `.metal` grade.
   - **`Specimens` (`.plates` / `.plate-card`):** Responsive card grid (`repeat(auto-fill, minmax(min(230px, 100%), 1fr))`) with full-card `.pc-open` button, `84px` circular avatar (`.pc-av .ph2`), centered Origin wreath (`docs/assets/origin-wreath-gold.svg`, canonical `136.6%` framing via `atlas.css` L169–171; board CSS still holds `-14%`/`128%` flagged in `../DESIGN-SYSTEM.md` §7), `44px` rank medallion (`.md`), `.sk-name`, title, `@handle`, `.rk` + `.metal`, and Yggdrasil-only `Share plaque` (`.pc-share`, `z-index: 2`).
   - **`By capability` (`.cap-group` / `.cap-head`):** Groups named implementations under their generic capability, sorted by top rank then count. **Group headers render `.starless` italic muted (`font-size: 1.3rem`) — never taking rank color** (`DESIGN.md` § Starless) — paired with `.hud` metadata (`○ Basic` / `◇ Fusion · effective rank N★ · M shown`) and child `.srow` rows.
   - **`Flow` (`.flow` / `.zone` / `.orb` / `svg.flow-svg` / `.flow-read`):** Preserves every generic capability (**`317`**), prerequisite link (**`501`**), rank zone (`6★` down to `0★ Starless`), and **`Standalone`** (Unique) / **`Suite`** band of the live flowchart (`Brief.dc.html` L77, L177), rendered as **round `28px` orbs inside `44px` grid cells on a tidy CSS grid** (`.zone-nodes`, `minmax(52px, 1fr)`, deterministic `--sy` stagger `0–13px`). Capabilities with no named skill render dashed `.orb.ghost` rings. Cubic Bézier links (`svg.flow-svg`) connect prerequisites up to dependents; hovering, focusing, or tapping an orb spotlights its ancestor/descendant lineage (`.flow.focus` dims unrelated orbs to `.28` and highlights `.orb.rel` + `path.on`) and updates the sticky `.flow-read` readout bar (`aria-live="polite"`, `Open skill` / `Clear selection`).

---

## 4. Data

- **Main fixture (`/_blob/b5829cd5ed954bed364b2ca99692d4dd`, built by `prototype/tools/fixtures_v2.py`):** Reads the **17 Nov 2026** snapshot from `docs/graph/named/index.json` (`436` named skills in `d.counts.named`, `Skills.dc.html` L437, L453; `Skills.dc.html` filters over the fixture's curated skill sample for `Ledger`, `Specimens`, and `By capability` while production loads all live records).
- **Flow dataset (`/_blob/8b66798fc1cd342f5d6247214f6263ae`, built by `prototype/tools/build-local-flow.py`):** Reads `docs/graph/gaia.json` (`317` generic capabilities, `501` prerequisite links) and `docs/graph/named/index.json` (`buckets` + `awaitingClassification` filtered to entries resolving in `gaia.json`), yielding **`482` named skills** in Flow on the **17 Nov 2026** snapshot (`BLOBS.md` L13) — explaining the `482` Flow count vs. `436` `buckets`-only main fixture count. (Live repo files after 17 Nov 2026 hold newer counts.)
- **Arbor overlay:** Reads pinned flags (`22` pinned subjects) and `3` declared relations from the same 17 Nov 2026 fixture (`docs/graph/arbor/`).
- **Missing & redaction states:** Empty filter matches render `.empty` (`Nothing on the record matches "<q>"` + Starless index pointer + `Clear search and filters`). In Flow, `1★` and below redact contributor handles to `████████` (`Skills.dc.html` L301, L345) per `docs/agents/frontend-known-issues.md` L13. Missing meta in live `/named/` (`named-skills.js` L32–36) renders an empty state rather than silent fallback dictionaries.

---

## 5. Yggdrasil and Arbor

Per `../EXPERIENCE-MANIFESTS.md` §4B and `ARBOR-DESIGN.md` §5, **Skills** is `tree-owned` in Yggdrasil and `replaced` in Arbor:

| Aspect | Yggdrasil IV (default) | Arbor I (`[data-world="arbor"]`) |
|---|---|---|
| **Header & copy** | `Plate III · Named implementations · 436 records`; `"Contributor implementations of each generic capability, ranked by evidence."` + Honor Red note. | `Arbor I · Subjects and capabilities · 436 records`; `"The same skills with no stars attached. Arbor lists what it has pinned and what it has declared, and marks everything else as not measured."` |
| **Facets (`.facets`)** | `5★`, `4★`, `3★`, `2★ and below`, `◆ Suite branch`, `◉ Unique branch`, `Origin holders`. | **`Pinned subjects`**, **`With declared relations`**, **`◇ Fusion capability`**, **`○ Basic capability`**. |
| **`Ledger` & `Specimens`** | Rank glyphs (`○`/`◇`/`◆`/`◉`), `.rk` chip, TM `.meter` + score, `.metal` grade, Origin wreath, AOV4 medallion, `Share plaque`. | **Drops stars, `.rk`, `.metal`, `.meter`, medallions, Origin wreaths, and `Share plaque`.** Glyph shows `●` (pinned) / `□` (unpinned); status prints `pinned` / `pinned · N declared` / `not yet pinned`; right column prints `.unknown` `Hell-Heaven not measured`; Specimen card shows dashed `.ph` circle (`pinned`/`unpinned`). |
| **`Flow` organization** | Rank zones (`6★` down to `0★ Starless`), `Standalone` (Unique) and `Suite` bands, `.zm` zone medallions, rank-coloured orbs. | **Prerequisite-depth layers (`Layer N` down to `Layer 0 · No prerequisites`)** (`Skills.dc.html` L365–368), no medallions, `--accent` rings on pinned subjects, and legend `"Layers count the longest chain of prerequisites beneath a capability."` |

---

## 6. Phone

At `390 px` (`Skills.dc.html` L18, L31, L82):
- **`<= 860 px`:** `.sk-head` stacks from `7fr 5fr` to `1fr`.
- **Sticky `.toolbar`:** Wraps search input and 4-mode `.seg` cleanly via `.wrapx`; `.facets` wraps `.chip` pills.
- **`<= 900 px`:** `.srow` collapses to `1.75rem minmax(0, 1fr) auto auto` (`.arow` to `1.75rem minmax(0, 1fr) auto`), hiding `.c3` (contributor + generic), `.c4` (rank/pin), and `.meter`.
- **`<= 600 px`:** `.zone` reduces left padding to `.6rem`; `.flow-read` anchors at `bottom: .5rem` so coarse-pointer taps inspect an orb first and open via the `Open skill` button (`Skills.dc.html` L338–340). `ResizeObserver` recomputes `svg.flow-svg` Bezier paths (`narrow = cr.width < 640`).

---

## 7. Accessibility and motion

Shared rules live in `MOTION-AND-ACCESS.md` (planned `#2484` deliverable, `../README.md` §4) and `../DESIGN-SYSTEM.md` §6–7. Surface specifics:
- **Controls & landmarks:** `.seg` (`role="group" aria-label="View"`) and `.facets` (`role="group" aria-label="Filters"`) use `aria-pressed="true|false"`.
- **Flow orbs & readout:** Every `<button class="orb">` is a `44px × 44px` hit target with an explicit `aria-label` (named ID + rank + Origin in Yggdrasil, or generic capability + `no named skill yet`). Edge-clamping (`data-edge="l"|"r"`) prevents hover labels from clipping off screen. `.flow-read` uses `aria-live="polite"` so keyboard focus (`onFocus`) and coarse-pointer taps announce lineage counts.
- **Specimens hit targets:** Full-card `.pc-open` carries `aria-label="Open /<slug> by @<handle>"`, cleanly separated from `.pc-share` (`z-index: 2`, `min-height: 36px`).
- **Reduced motion (`prefers-reduced-motion: reduce`):** `.orb`, `.orb .o`, and `.flow-svg path` transitions disable (`Skills.dc.html` L81).

---

## 8. Entrypoints

Per `docs/agents/design-entrypoints.md`:
- **Main nav (`docs/js/site-nav.js`, `Main.dc.html` L43, L52, L82):** `Skills` is a primary navigation destination; `nav-search` (`⌘K`) routes to Skills search in `Main.dc.html`, mobile `.sheet` includes `Skills`, and `More · Registry` links `Starless index` (`data-state="template"`) here.
- **Footer (`docs/js/site-footer.js`):** Retains the `/named/` link.
- **Homepage (`docs/index.html`):** Reached via Hero `Search skills` CTA and registry cross-links.
- **`docs/js/mounts.js` (`window.GAIA_MOUNTS`, Guard D):** `'named'` is registered at `docs/js/mounts.js` L11.
- **Cross-links & cache-busting:** Every row, specimen card, and Flow `Open skill` action opens `Dossier` (`Dossier.dc.html` / `/named/report.html`); Tree Explorer generic inspector `See named implementations` (`Atlas.dc.html` L153) routes here. Cache-busting stays managed by `build_html_cache_busting()` in `scripts/build_docs.py`.

---

## 9. Bridge and deferred states

Per `docs/agents/deferred-surface-convention.md`:
- **Prototype sample disclosure (`.proto-tag`):** `Skills.dc.html` L120 displays `Prototype sample of the real registry · full list loads from the registry`; production wiring loads the full live `docs/graph/named/index.json` and `docs/graph/gaia.json`.
- **Arbor unmeasured status:** `Ledger` and `Specimens` under Arbor display `.unknown` `Hell-Heaven not measured` and `not yet pinned` for unpinned entries until `#2462`/`#2464` benchmark receipts and broader pinning land.
- **Starless index template:** Listed under `More · Registry` (`Main.dc.html` L82) with `data-state="template"` until a dedicated starless-capability view is wired.

---

## 10. Assets

- **Origin wreath:** `docs/assets/origin-wreath-gold.svg` (`/_blob/0d2eb07f0432c1cefb75dd02485bfb39`).
- **AOV4 rank medallions:** `c1`–`c6` (`aov4-c*-suite-*`) and `d4`–`d6` (`aov4-d*-unique-*`) from `docs/assets/ascension-overdrive/` (`BLOBS.md`), used in `Specimens` cards (`44px`) and `Flow` zone headers (`24px`) in Yggdrasil only.
- **Contributor avatars:** `avatars.githubusercontent.com/<handle>` (lazy-loaded with `decoding="async"`).
- No new image or Rive requests (`A1`–`A5`, `R1`–`R3`) target this surface (`Handoff.dc.html`).

---

## 11. Open questions

1. **Pool count alignment (`436` vs. `482`):** `Brief.dc.html` L197 notes pool-labeling clarity where subsets differ; production `/named/` should state clearly whether counts cover classified `buckets` (`436` on 17 Nov 2026) or `buckets + awaitingClassification` (`482` in `build-local-flow.py`).
2. **Wreath CSS proportion cleanup:** Reconcile `.pc-av .wr` local `-14%` / `128%` CSS (`Skills.dc.html` L37) with the canonical `136.6%` rule in `atlas.css` L169–171 (`../DESIGN-SYSTEM.md` §7).
3. **Unimplemented starless capabilities in `By capability`:** Whether `By capability` shows only generic groups that have named children (as in `Skills.dc.html` L431) or also unimplemented generic capabilities alongside Flow (`#1231`).

---

## 12. Acceptance

- **1440 px · Yggdrasil:** All 4 views (`Ledger`, `Specimens`, `By capability`, `Flow`) render from current live `docs/graph/gaia.json` and `docs/graph/named/index.json` (with `317` generic nodes / `501` links / `482` named skills strictly as the `17 Nov 2026` prototype fixture baseline) plus explicit empty-filter (`.empty`) and unavailable-data fallback states, sticky `.toolbar`, all 7 Yggdrasil facets, `.starless` italic muted headers in `By capability`, centered `136.6%` Origin wreaths + medallions in `Specimens`, `Standalone`/`Suite` bands, and `1★` handle redaction (`████████`).
- **1440 px · Arbor:** Facets switch to `Pinned subjects`, `With declared relations`, `◇ Fusion capability`, `○ Basic capability`; pinned flags and declared relations read current live `docs/graph/arbor/` JSON sources (`22` pinned / `3` declared strictly as the `17 Nov 2026` prototype fixture baseline) with explicit unpinned/empty/unavailable fallback states; zero stars, `.rk`, `.metal`, medallions, wreaths, or `Share plaque` render; `Hell-Heaven not measured` `.unknown` displays; `Flow` groups by `Layer N` prerequisite depth.
- **390 px (both Trees):** `.sk-head` stacks, `.srow` hides `.c3`/`.c4`/`.meter` at `<= 900 px`, `Flow` `.flow-read` docks at bottom and coarse-pointer tap highlights lineage before opening, with zero horizontal overflow.
- **Live `/named/` regression check:** Confirm `docs/named/index.html` and `docs/js/skill-explorer.js` two-IIFE invariants (`docs/agents/frontend-known-issues.md` L49) pass before any wiring PR merges.
