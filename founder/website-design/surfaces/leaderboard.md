# Surface: Leaderboard

**Prototype boards:** `founder/handovers/2026-11-20-skill-tree-redesign/prototype/project/Leaderboard.dc.html`, `Home.dc.html`
**Live routes today:** `/` (`#trust-preview` section) and `/trust/leaderboard/` (`docs/trust/leaderboard/index.html`, `docs/trust/leaderboard/leaderboard.js`, `docs/trust/leaderboard/leaderboard.css`)
**Related issues:** None logged in `design-docs-agy.md` (`Brief.dc.html` L95)
**Data snapshot:** **17 Nov 2026** (`founder/handovers/2026-11-20-skill-tree-redesign/prototype/README.md`)

---

## 1. Purpose

Visitors come to **Leaderboard** to compare every graded named skill side by side by Trust Magnitude, inspect per-Evidence-Type contributions, filter by contributor or Overall Trust Grade, and spot Origin holders at a glance. They leave either having navigated from the compact homepage cut into the full ranked list or having opened a specific skill's Dossier.

---

## 2. Today

- **Homepage embed (`docs/index.html` L521–615):** `#trust-preview` mounts `#lbNamed` inline via `window.GAIA_LB_EMBED_HOST = true`, loading `docs/trust/leaderboard/leaderboard.css` and `docs/trust/leaderboard/leaderboard.js`. It renders Evidence Type tabs (`#lbTypeTabs`), grade distribution pills (`#lbNamedDist`), skill search (`#lbSkillSearch`), contributor multi-select (`#lbContribMulti`), sort (`#lbSortSelect`), `Grouped` toggle (`#lbGroupToggle`), an inline `.lb-meta-shift-banner` ("Yggdrasil IV New Meta"), the scrollable `#lbNamedChart` SVG chart, `.lb-origin-tip`, a collapsible `Trust Magnitude methodology` accordion (`#lbTmAccordion`), and CTAs to `named/`, `trending/`, and `trust/leaderboard/`.
- **Dedicated route (`docs/trust/leaderboard/index.html`):** Renders `<body class="lb-dark-page">` with `.lb-shell`, a sticky left `.lb-toc` rail (`Trust Leaderboard`, `Suites`, `Named Skills`, `Trust Ledger`, `Starless`, `In Registry`), and six full sections (`#lbHero`, `#lbSuites`, `#lbUltimates`, `#lbNamed`, `#lbLedgerInline`, `#lbGeneric`, `#lbRegistry`).
- **What is dated (`Brief.dc.html` L95, `NavCompare.dc.html`):** Uses a standalone dark blue palette (`oklch(0.09 0.025 250)`), `Space Grotesk` (`--font-data`), legacy SVG bars (`BAR_W = 28`, `BAR_GAP = 4`, `TM_CEILING = 600` in `leaderboard.js` L37–43), and page-local shell chrome. `Leaderboard` is absent from top-level navigation in `docs/js/site-nav.js`, and there is no Arbor lens state explaining why Arbor does not rank standing.

---

## 3. Approved design

Composed inside the shared `.atlas` shell (`../DESIGN-SYSTEM.md` §6.10) in **dual mode** (`Leaderboard.dc.html` L104–211), promoted to a primary navigation destination (`Leaderboard`, 20 Nov 2026 Round 3 founder ruling, `Brief.dc.html` L174):

### Mode 1: Homepage compact cut (`compact: true`, `Home.dc.html` L298–300)

Replaces the Trust Ledger's former homepage slot under Yggdrasil IV (`design-docs-agy.md` L61):
- `.lbx.cmp` leads with `.lbx-head` (`Leaderboard` `.h2` + `Full leaderboard` `.btn-ghost` arrow link).
- `.ctl` includes the `11` Evidence Type `.tabs`, polite `.cnt` counter, skill search `.field`, and star-rank `.leg` swatches.
- `.chart` renders at **`250px` height**, capped at the **top `40` bars** (`vis.slice(0, 40)`), followed by `.otip`. Contributor multi-select, sort, `Grouped`, grade `.gchip` bars, and the ranked `.tbl` table are omitted.

### Mode 2: Dedicated Leaderboard page (`compact: false`, `Leaderboard.dc.html` L106–208)

1. **Header:** `.plate` (`Standing · Trust Magnitude, by named skill · {{nTotal}} graded skills · {{updated}}`), `.h1` (`Leaderboard`), and `.lede`.
2. **Controls (`.ctl`):**
   - **Evidence Type `.tabs` (`role="tablist"`):** `All`, `Peer review` (`peer-review`), `Repo` (`repo-own`), `Stars` (`github-stars-own`), `Social` (`social-signal`), `Benchmark` (`benchmark-result`), `arXiv` (`arxiv`), `Verifier` (`verifier-attestation`), `Proxy` (`proxy-containment`), `Fusion` (`fusion-recipe`), and `Self` (`self-attestation`).
   - **`.ctl-row`:** Polite `.cnt` (`<b>N</b> of M skills[, K grouped]`), search `.field` (`Search skills`), `.ms` contributor multi-select dropdown (`role="listbox" aria-multiselectable="true"` with internal search, skill counts, and `Clear all`), `.sel` sort `<select>` (`Trust Magnitude`, `Grade`, `Contributor`), and `Grouped` `.chip` toggle (`min-height: 44px`, grouping skills with identical contributor, grade, and rounded TM).
   - **`.dist` grade chips (`.gchip`):** `All`, `S`, `A`, `B`, `C` buttons with miniature proportional vertical bars and counts.
   - **`.leg` star-rank legend:** `r1`–`r5` and `u4`–`u5` color keys with counts.
3. **Vertical bar chart (`.chart`, `340px` height):**
   - Fixed `46px` `.yax` axis ticks (`nice(maxTM)`), dashed `.gl` gridlines, and horizontally scrollable `.scr` plot (`gap: 7px`).
   - **`34px`-wide vertical gradient `.bar` buttons** (`border-radius: 4px 4px 0 0`) colored by star rank (`r0`–`r5` via `--rank-0`..`--rank-5`; `u4`–`u5` via `--rank-4-unique`, `--rank-5-unique`).
   - **`24px` circular contributor `.av`** placed near the bar top (or `.bar.sm .av` floating `5px` above bars `< 34px` tall), with centered **`136.6%` gold Origin wreath** (`.wr`, `82%` photo / `112%` wreath via `atlas.css` L169–171), rotated vertical skill slug (`.nm`, when height `>= 120px`), and `240px` floating `.tip` (`role="status"`) showing name, ID, stars, TM (or active Evidence Type TM), Overall Trust Grade, branch (`Standard`, `Unique`, `Suite`), Origin (`Yes`/`No`), and grouped count.
4. **Origin callout (`.otip`) & `Ranked list` (`.tbl`):** `28px` wreath icon + automatic-Origin note, then a 7-column `.tbl` (`role="table"`: `#`, `Skill` with `28px` wreathed `.av`, `Contributor`, `Stars` `.stz`, `Grade`, `Origin`, `TM`), paginated by `50` rows with `Show N more`.

---

## 4. Data

- **Prototype snapshot (`Leaderboard.dc.html` L214–227, `prototype/tools/lb-data.py`):** Inlines `LB` built from the **17 Nov 2026** snapshot of `docs/api/v1/leaderboard.json`:
  - `lb-data.py` L5 filters out `ungraded` rows, leaving **`345` graded rows** in `LB.rows` (`S: 3`, `A: 50`, `B: 55`, `C: 237`), while full `leaderboard.json` on 17 Nov 2026 carried `7` ungraded rows (`352` total records, matching Trust Ledger; live `docs/api/v1/leaderboard.json` dated `2026-11-24` holds `353` total rows with `51` `A` and `7` `ungraded`).
- **Avatars & sprite (`Leaderboard.dc.html` L215–219, `prototype/BLOBS.md`):** Packs the `42` Origin holders into `/_blob/759fe54d3c8d6fc4b0f4b817c52cd7f9` (`8`-column grid of `64px` cells), falls back to `/_blob/b5829cd5ed954bed364b2ca99692d4dd` (`avatars` map built by `prototype/tools/fixtures_v2.py`), and renders `.mono` initial circles if an image is absent.
- **Missing / empty states:** Filtered empty sets render `No skills match these filters.` (`L182`). Production wiring reads live `docs/api/v1/leaderboard.json` (`docs/trust/leaderboard/leaderboard.js`).

---

## 5. Yggdrasil and Arbor

Per `../EXPERIENCE-MANIFESTS.md` §4A–B and `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §3, Leaderboard is **Yggdrasil only**:

- **Homepage (`Home.dc.html`):** Compact Leaderboard is `tree-owned` under Yggdrasil IV and **`omitted`** under Arbor I (never reskinned as an Arbor ranking).
- **Dedicated page (`Leaderboard.dc.html` L117–119):** Under Arbor (`world === 'arbor'`), the chart, filter controls, and ranked table omit completely (`<sc-if value="{{isYgg}}">`) and render `.lbx-note`: *"The leaderboard ranks standing: Trust Magnitude, grade and Origin, which are Yggdrasil readings. Arbor does not rank skills, so switch to Yggdrasil to see it."* with a `Switch to Yggdrasil` `.btn-solid`.

---

## 6. Phone

At `390 px` (`Leaderboard.dc.html` L93–100):

| Container breakpoint | Element | 390 px Behavior |
|---|---|---|
| All widths | `.chart` / `.scr` / `.tip` | `.yax` stays pinned left; `.scr` scrolls horizontally across `34px` bars; `.tip` clamps inside chart bounds (`8` to `w.width - 248`). |
| `<= 760px` | `.cnt`, `.ctl .field`, `.ms`, `.sel` | Counter and search span `100%`; `.ms` / `.ms-t` expand to `100%` (`justify-content: space-between`); `.sel` takes `flex: 1`. |
| `<= 760px` | `.tbl` / `.tr` | Collapses from 7 columns to 4 (`2rem minmax(0, 1fr) 4.5rem 4.5rem`), hiding `.hc` (`Contributor`, `Origin`) while keeping `#`, `Skill`, `Stars`, and `TM`. |

---

## 7. Accessibility and motion

Shared rules live in `../MOTION-AND-ACCESS.md` (planned `#2484` deliverable, `../README.md` §4) and `../DESIGN-SYSTEM.md` §6.9–6.10:

- **ARIA & keyboard:** `.tabs` uses `role="tablist"` and `aria-selected`; `.ms-t` exposes `aria-expanded` and `aria-haspopup="listbox"` with `role="listbox" aria-multiselectable="true"` and `role="option"` (`aria-pressed` / `aria-selected`); `.gchip` and `Grouped` `.chip` expose `aria-pressed`; `.cnt` uses `aria-live="polite"`. Every `<button class="bar">` carries an explicit `aria-label` (skill ID, stars, TM, grade, Origin, grouped count) and opens `.tip` (`role="status"`) on `onFocus` as well as hover; `Escape` or horizontal scroll dismisses `.tip` and `.ms-d`.
- **Motion & reduced motion:** `.bar` uses `transition: filter .2s, transform .2s var(--ease)` and clears transitions under `@media (prefers-reduced-motion: reduce)` (`Leaderboard.dc.html` L64, L101).

---

## 8. Entrypoints

Per `docs/agents/design-entrypoints.md` and `docs/agents/fixed-nav-clearance.md`:

- **Main nav & `More` (`Main.dc.html` L44, L96, L123):** `Leaderboard` is a primary navigation destination (Round 3 founder ruling) and appears under `More · Signals` and in the mobile `.sheet`.
- **Homepage & footer:** Reached directly from the compact homepage section's `Full leaderboard` CTA (`Home.dc.html`) and footer `Signals`.
- **`docs/js/mounts.js` & clearance:** Live `/trust/leaderboard/` resolves via `'trust'` in `window.GAIA_MOUNTS` (`docs/js/mounts.js` L11); if a dedicated `/leaderboard/` mount is introduced during wiring, add `'leaderboard'` to `mounts.js` (Guard D, `scripts/check_nav_mounts.py`) and register its HTML in `build_html_cache_busting()` (`scripts/build_docs.py`). **Prototype-to-canon discrepancy (`docs/agents/fixed-nav-clearance.md`):** Sticky header clearance or nested child padding with `padding-top: 0` on the outermost body-child container violates `docs/agents/fixed-nav-clearance.md`; production wiring must apply **`5rem` mobile / `8rem` desktop full-shell top clearance directly on the outermost body-child container** (zero `padding-top: 0` on the outermost container).

---

## 9. Bridge and deferred states

Per `docs/agents/deferred-surface-convention.md`:

- **Contested standing marks (Yggdrasil IV):** Live `#trust-preview` currently renders `.lb-meta-shift-banner` noting contested marks only appear after an admitted challenge, while `docs/graph/challenges/index.json` reports `sourceStatus: "unavailable"` (`0 subjects`). Until `gaia-challenge-projection/v1` supplies admitted records and the Leaderboard bar/row contested integration is settled, contested marks remain deferred (see §11).
- **Prototype-inlined data:** `LB` is inlined for the board (`prototype/README.md` L80); production wiring fetches `docs/api/v1/leaderboard.json` without dropping ungraded rows silently.

---

## 10. Assets

- **Origin wreath:** `docs/assets/origin-wreath-gold.svg` (`/_blob/0d2eb07f0432c1cefb75dd02485bfb39`, `BLOBS.md`), rendered at `136.6%` (`82%` photo / `112%` wreath) centered via `atlas.css` L169–171, plus `28px` beside `.otip`.
- **Origin avatar sprite:** `/_blob/759fe54d3c8d6fc4b0f4b817c52cd7f9` (`8`-column `64px` sheet of `42` Origin holders, `avatars.githubusercontent.com/<handle>?s=96`).
- No new image (`A1`–`A5`) or Rive (`R1`–`R3`) requests target this surface (`Handoff.dc.html`).

---

## 11. Open questions

1. **Yggdrasil IV contested marks on Leaderboard:** `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §3 explicitly retains *"TM, rank, contested standing and Origin"* on the Yggdrasil leaderboard, whereas `Leaderboard.dc.html` and `Home.dc.html` do not yet display contested/challenge standing marks (`prototype/README.md` L82, `design-docs-agy.md` L153).
2. **Slug-only bar labels:** `prototype/README.md` L82 notes that prototype bars are labelled by skill slug (`r.name`, e.g. `gstack`) rather than full `owner/slug`; whether tall bars or tooltips retain slug-only labels or disambiguate colliding slugs in production remains open.
3. **Live route path (`/trust/leaderboard/` vs `/leaderboard/`):** Whether the primary nav `Leaderboard` link routes to existing `/trust/leaderboard/` or adds a top-level `/leaderboard/` mount (`mounts.js`) awaits the post-review wiring handoff.

---

## 12. Acceptance

- **1440 px · Yggdrasil (Homepage compact & dedicated page):** Both the Homepage `250px` vertical-bar chart (capped at `40` bars with `Full leaderboard` CTA, Evidence Type tabs, and search) and the dedicated Leaderboard page (`340px` chart, all `11` Evidence Type tabs, contributor `.ms`, sort, `Grouped`, grade `.gchip` bars, `34px` rank-colored gradient bars, `24px` avatars with centered `136.6%` Origin wreaths, floating `.tip`, and paginated `Ranked list` `.tbl`) read live `docs/api/v1/leaderboard.json` and `docs/graph/named/index.json` data with explicit loading, empty-filter (`No skills match these filters.`), and unavailable-source fallback states (treating `17 Nov 2026` snapshot rows strictly as prototype fixture baseline expectations).
- **1440 px · Arbor:** Homepage omits the compact Leaderboard section completely; dedicated page omits chart, controls, and table and displays `.lbx-note` (`Arbor does not rank skills`) with working `Switch to Yggdrasil` `.btn-solid`.
- **390 px:** Chart plots scroll horizontally without page overflow; search/contributor controls stack full-width; `.tbl` hides `.hc` columns at `<= 760px` while keeping `44px`+ touch targets and keyboard `.tip` access (`Escape` dismisses).
