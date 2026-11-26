# Surface: Skill Dossier

**Prototype board:** `founder/handovers/2026-11-20-skill-tree-redesign/prototype/project/Dossier.dc.html` (with mini `Scene.dc.html`, `Share.dc.html`, and `States.dc.html`)
**Live routes today:** `/named/report.html` (`docs/named/report.html`) and `#skillExplorer` overlay (`docs/js/skill-explorer.js` on `/` and `/named/`)
**Related issues:** `#2063`, `#1194` (plus `#2462`, `#2464` for Arbor receipts/stamps)
**Status:** Design-intent specification for the approved **20 Nov 2026** prototype (`17 Nov 2026` data snapshot). **Docs only; no production wiring is authorized here.**

---

## 1. Purpose

Visitors come to a **Skill Dossier** (`contributor/slug`) to audit everything behind one named skill: its standing or behavioral identity, install command, provenance, Trust Magnitude assay, evidence rows, chronological rank timeline, classification, and prerequisite lineage. They leave with a verifiable install command, a clear understanding of why the skill sits at its rank (or why Arbor leaves it unmeasured/unpinned), and cross-links to sibling implementations or the Tree Explorer.

---

## 2. Today

- **Live standalone report (`docs/named/report.html`):** Fetches `docs/graph/named/index.json` and `docs/graph/gaia.json` by `?id=contributor/skill-name` to render header badges, Overall Trust Grade, Tenure, Trust Magnitude card, Links, `"Upgrade Path"` (`renderUpgradeCard`), Evidence table, Actionable Gap, Gate Progress, and Timeline.
- **Live explorer modal (`docs/js/skill-explorer.js`):** Renders `#skillExplorer` over `/` and `/named/` across five mounts (`#seHero`, `#se-install`, `#se-docs`, `#se-upgrade`, `#se-tm`, `#se-changelog`) plus topbar actions (`Repo`, `SKILL.md`, `Share`, `Report`).
- **What is dated (`Brief.dc.html` L78):** Split across two different UI surfaces (script-built report cards vs. modal overlay), no `.vitrine` specimen stage, no Arbor runtime-lens projection or declared relations, and mismatched install commands (`skill-explorer.js` L1123/L2710 emits `gaia install` / `--ultimate`, tracked under `#2063`).
- **Load-bearing live invariants (`docs/agents/frontend-known-issues.md` L29–49):**
  - `docs/js/skill-explorer.js` is split into **two IIFEs** (lines 1–1862 and 1864–end) with separate lexical scopes; helpers needed across both (such as `getRootPath()` and `version`) must be duplicated or attached to `window`.
  - `_restoreSeBody()` must rebuild `.se-body` from the constant `SE_BODY_SKELETON` literal (L2743), never from a cached DOM snapshot.
  - Every section call inside `openExplorer` (`Install`, `Docs`, `Upgrade`, `Trust Lifecycle`, `Timeline` at L2977–2990) must stay wrapped in `_safeRender(name, mountId, fn)` so a throw in one section degrades only that mount rather than blanking subsequent sections.

---

## 3. Approved design

Composed inside the shared `.atlas` shell (`../DESIGN-SYSTEM.md`). **Prototype-to-canon discrepancy (`docs/agents/fixed-nav-clearance.md`):** Placing a `64px` sticky `.nav` (`Main.dc.html`) with `padding-top: 0` on the outermost body-child container and `padding-top: 2rem` only on the nested `.crumbs` child violates `docs/agents/fixed-nav-clearance.md` (which forbids `padding-top: 0` on the outermost body-child container and nested-child-only clearance). **Production requirement:** Apply **`5rem` mobile / `8rem` desktop full-shell top clearance directly on the outermost body-child container** (zero `padding-top: 0` on the outermost container):

1. **Breadcrumbs (`<nav class="crumbs" aria-label="Breadcrumb">`):** `Skills` button `/` `.starless` generic capability `/` `/<slug>` (Yggdrasil) or `<contributor>/<slug>` (Arbor).
2. **Specimen stage (`<section class="spec">`, `300px minmax(0, 1fr)`):**
   - **Left `.vitrine` pedestal:** `1:1` recessed `--ground-2` frame with four corner `.tick` brackets. Shows the `240px` AOV4 rank medallion in Yggdrasil, or an angular circuit SVG (`aria-hidden="true"`) in Arbor (`Dossier.dc.html` L81–88).
   - **Right identity stack:** `.plate` (`Specimen · <id> · <N> timeline events` in Yggdrasil; `Subject · <id> · behavioral identity pinned` or `not pinned` in Arbor), `.spec-name` headline, `.spec-title` lede, `.who-row` (`52px` `.dav` avatar + centered Origin wreath `.wr` + Honor Red `@handle` + `.wreath` `Origin of <capability>` + Yggdrasil-only `.rk`), whole-word clipped description (`clip()`, L280), action bar (**`Copy install command`** copying **`gaia skills install <id>`** per `#2063`, cross-lens switcher `See its behavior in Arbor` / `See its standing in Yggdrasil`, Yggdrasil-only `Share plaque`), and upstream URL `.hud`.
3. **Two-column body (`.body-grid`, `8fr 4fr`):**
   - **Yggdrasil main column (`Dossier.dc.html` L120–166):**
     - **Trust assay (`#assay-h`):** `12px` `.meter` (`0–500` log scale with `C 20` `48.2%`, `B 50` `62.9%`, `A 100` `74.3%`, `S 250` `88.8%` notches), `.tm-big` reading + rectangular `.metal` Overall Trust Grade, rank ceiling explanation (`CEIL`: `S→6★`, `A→4★`, `B→3★`, `C→2★`, `-→1★`), `.breakdown` bars per Evidence Type (`.evt[data-t=...]`, `.bd-bar` in `--challenge-steel`), and **Challenges assay card** showing the 24-unit chamfered plate (`"Challenge record: no public challenge on file. The challenge projection source currently reports unavailable."`).
     - **Evidence ledger (`#ev-h`):** `.ev-row` rows showing rectangular `.metal` grade, `.evt` Evidence Type + date, monospace source + notes, and `Inspect` button routing to Evidence.
     - **The journey (`#tl-h`):** Chronological `<ol class="tl">` (`"Every rank change is on the record, demotions included"`, `#1194`) with rotated diamond markers (`data-k="rank"`) for `rank_up`, `demote`, and `calibrate`, and circular markers for evidence/sync events.
   - **Yggdrasil `.side` rail (`Dossier.dc.html` L168–195):**
     - **Mini scene (`.mini`):** `Scene.dc.html` (`world="ygg"`, `mode="mini"`, `height="300px"`, `density="far"`, `still="true"`).
     - **Classification card (`.side-card`):** `Capability` (`.starless`), `Type` (`○ Basic` / `◇ Fusion`), `Branch` (`◉ Unique` / `◆ Suite` / `Shared ladder (below 4★)`), `Builds on` prerequisites, and generic summary.
     - **Apex gate card (`5★+` only, `hasApex`):** Displays the **6 Apex predicates** (`Five A-graded origins`, `One directly nested Suite`, `One depth-two-only origin`, `Overall Trust Grade S`, `A or S source held 180 days`, `Promotion pull request signed`) with `met` / `not met` count (`"Apex needs every predicate at once. No record has met them yet."`).
     - **Other implementations (`.side-card`):** Sibling named implementations under the same generic capability.

---

## 4. Data

- **Registry & named dossiers (`/_blob/b5829cd5ed954bed364b2ca99692d4dd`, built by `prototype/tools/fixtures_v2.py`):** Sourced from the **17 Nov 2026** snapshot of `docs/graph/named/index.json` (`436` named skills in `d.counts.named`), `docs/graph/gaia.json` (`317` generic capabilities, `501` links), `docs/graph/ledger/data.json` (`352` ledger records), and `docs/api/v1/skills/*.json`.
- **Prototype six-dossier sample (`Dossier.dc.html` L109–115):** To bound artifact size, the prototype bundles **6 complete dossiers** (`mattpocock/grill-me`, `garrytan/gstack`, `safishamsi/graphify`, `obra/systematic-debugging`, `garrytan/context-save`, `obra/brainstorming`); other skills display a `.missing` `"Summary record only"` card linking those six. Production loads full dossiers for all named skills.
- **Challenges (`docs/graph/challenges/index.json`):** `contract: gaia-challenge-projection/v1`, `sourceStatus: "unavailable"`, `subjects: []` (`17 Nov 2026` snapshot).
- **Arbor runtime (`docs/graph/arbor/runtime/index.json`, `docs/graph/arbor/edges.json`):** `22` pinned subjects and `3` expert-declared unmeasured relations in the **17 Nov 2026** snapshot (live checkout has since grown to 45 subjects in `arbor/runtime/index.json`).

---

## 5. Yggdrasil and Arbor

Per `../EXPERIENCE-MANIFESTS.md` §4B, Skill Dossier is `tree-owned` in Yggdrasil and `replaced` in Arbor while sharing identity (`Skill ID`, `@handle`, `.starless` capability) and the cross-lens switcher:

| Aspect | Yggdrasil IV (default) | Arbor I (`[data-world="arbor"]`) |
|---|---|---|
| **Specimen `.vitrine` & header** | `240px` AOV4 medallion; rank-coloured `.spec-name`; Origin wreath + `.wreath` badge; `.rk` chip; `Share plaque`. | **Angular circuit SVG `.vitrine.arbor`** (`aria-hidden="true"`); condensed Bricolage `75%` `.spec-name`; **no medallion, no `.rk`, no Origin wreath, no `Share plaque`**. |
| **Main column (pinned subject)** | `Trust assay` (log `.meter`, grade, type breakdown, unavailable Challenges card), `Evidence` rows, `The journey` timeline. | **`Runtime lenses`** (`gaia.arbor-runtime/v1`: `Behavioral identity` `pinned` + SHA prefix, `Instruction baseline`, `Claims` `absent`, `Hell-Heaven` `absent`, `Interactions`), **`Declared relations`** (`expert-declared · unmeasured` `.rel-card`s or `"Absence means not evaluated"`), and **`Hell-Heaven stamp`** dotted `.slot` (`64px` dotted box, `"Not measured"`). |
| **`.side` rail (pinned subject)** | Mini Yggdrasil `Scene` (`300px`), `Classification`, `Apex gate` (`5★+`), `Other implementations`. | **Mini Arbor `Scene`** (`320px`, `still="true"`) + **`Identity, shared across Trees`** card (`Skill ID`, `@handle`, `.starless` capability, note that standing lives in Yggdrasil). |
| **Round 3 mini-scene label fix (`Brief.dc.html` L179)** | Applies to `mode="mini"` across both worlds via `Scene.dc.html` `plateLabel()` (L729, L839–849). | Selection label sits centred on a **solid rounded plate above the reticle** (flipping below near the top edge, clamped inside the frame) so it never overlaps nodes or connectors. |
| **Unpinned skill state** | Shows full Yggdrasil dossier (or summary notice in prototype). | Replaces `.body-grid` with dashed `.missing` notice: **`Not pinned in Arbor yet`** (`"Arbor has pinned 22 subjects so far. This skill has no behavioral identity record..."`, 17 Nov 2026) + `See its standing in Yggdrasil` CTA (`Dossier.dc.html` L254–260). |

---

## 6. Phone

At `390 px` (`Dossier.dc.html` L36, L48, L63, `Mobile.dc.html` L30):
- **`<= 980 px`:** `.spec` and `.body-grid` collapse from two columns to `minmax(0, 1fr)`; `.spec .vitrine` caps at `max-width: 240px`.
- **`<= 760 px`:** `.ev-row` collapses from 4 columns (`4.6rem 1.4fr 2.6fr 6rem`) to `4.6rem minmax(0, 1fr)` with source/notes (`.c3`) and `Inspect` (`.c4`) stacking in column 2; `.lens-tbl > div` stacks to 1 column (`gap: .3rem`).
- `Mobile.dc.html` L30 confirms single-column vertical flow: vitrine → identity/install → Trust assay → evidence rows → journey → classification/mini scene.

---

## 7. Accessibility and motion

Shared rules live in `MOTION-AND-ACCESS.md` (planned `#2484` deliverable, `../README.md` §4) and `../DESIGN-SYSTEM.md` §6–7. Surface specifics:
- **Semantics & `alt` text:** Breadcrumbs use `<nav class="crumbs" aria-label="Breadcrumb">`; each `.blk` section binds `aria-labelledby`; `.side` uses `aria-label="Classification"` (Yggdrasil) or `"Position in Arbor"`. Medallion `<img>` uses `alt="<Rank> rank medallion"`; Arbor circuit `.vitrine` SVG sets `aria-hidden="true"`; `.dav .ph` carries `alt="@<handle> on GitHub"` while `.wr` wreath sets `alt=""`.
- **Interactive feedback & contrast:** `Copy install command` updates button text inline to `Copied: gaia skills install <id>`; `.spec-name` uses `--rank-4-unique-ink` and `--rank-5-unique-ink` (`>= 4.5:1`); `plateLabel()` in `Scene.dc.html` draws an opaque plate (`rgba(20,22,20,.94)` / `rgba(17,15,12,.94)`) behind the subject label.
- **Reduced motion (`prefers-reduced-motion: reduce`):** Disables `.enter` / `.enter-1` stage animations (`atlas.css` L358–360); mini `Scene` renders `still="true"` in both motion modes.

---

## 8. Entrypoints

Per `docs/agents/design-entrypoints.md`:
- **Main nav & Footer (`docs/js/site-nav.js`, `docs/js/site-footer.js`):** Not top-level nav/footer destinations; Dossier is a specimen route opened from skill listings and tree selections.
- **Homepage (`docs/index.html`, `Home.dc.html`):** Reached directly from Hall pedestals, Leaderboard bars/rows, and Arbor `Pinned subjects` cards.
- **`docs/js/mounts.js` (`window.GAIA_MOUNTS`, Guard D):** Served under the existing `'named'` mount (`docs/named/report.html` / `/named/`).
- **Cross-links & cache-busting:** Reached from Tree Explorer (`Open dossier`), `Skills` (`Ledger`, `Specimens`, `By capability`, `Flow`), `Leaderboard`, `Contributors`, `Evidence` (`Inspect`), and `Hall of Heroes`. Breadcrumbs link back to `Skills`; Evidence `Inspect` links to `Evidence`. Registered in `build_html_cache_busting()` in `scripts/build_docs.py`.

---

## 9. Bridge and deferred states

Per `docs/agents/deferred-surface-convention.md`:
- **Install truthfulness (`#2063`):** Dossier standardizes on `gaia skills install <id>` (`Dossier.dc.html` L318) rather than stale `gaia install` / `--ultimate` variants in `skill-explorer.js` L1123; wiring must reconcile live install blocks and truthfulness checks under `#2063`.
- **TM history snapshots (`#1194`):** `The journey` displays all timeline events (`rank_up`, `demote`, `calibrate`, evidence events); historical TM snapshot series remain deferred to `#1194`.
- **Challenge projection (`gaia-challenge-projection/v1`):** Trust assay discloses `sourceStatus: unavailable` (`Dossier.dc.html` L139) until challenge projection rows ship.
- **Arbor unmeasured & unpinned states:** `Claims` (`absent`), `Hell-Heaven` (`absent · not measured`), dotted `Hell-Heaven stamp` `.slot` (`Not measured`), and `Not pinned in Arbor yet` (`22` pinned subjects on 17 Nov 2026) stay explicit until `#2462`/`#2464` receipts land.

---

## 10. Assets

- **AOV4 rank medallions:** `c1`–`c6` and `d4`–`d6` (`docs/assets/ascension-overdrive/`, `BLOBS.md`) rendered at `240px` in `.vitrine` (`Yggdrasil` only).
- **Origin wreath:** `docs/assets/origin-wreath-gold.svg` (`/_blob/0d2eb07f0432c1cefb75dd02485bfb39`).
- **Contributor avatar:** `avatars.githubusercontent.com/<handle>` (`52px` `.dav .ph`).
- **Hell-Heaven stamp slot:** No asset requested (`Handoff.dc.html` L107); `Dossier.dc.html` L232 renders the empty dotted `64px` SVG `.slot` until stamp artwork is ratified.

---

## 11. Open questions

1. **Report route vs. `#skillExplorer` unification:** Whether production converges `/named/report.html` and the `#skillExplorer` overlay (`docs/js/skill-explorer.js`) onto one dossier component while preserving `SE_BODY_SKELETON`, `_safeRender`, and two-IIFE scope guarantees (`docs/agents/frontend-known-issues.md`).
2. **Hell-Heaven stamp artwork (`../README.md` §6):** Unratified placeholder status; `.slot` remains empty until stamps are issued and artwork is approved (`Handoff.dc.html` L107).
3. **Wreath CSS proportion cleanup:** Align `.dav .wr` local `-14%` / `128%` rule (`Dossier.dc.html` L71) with the canonical `136.6%` rule in `atlas.css` L169–171 (`../DESIGN-SYSTEM.md` §7).
4. **Challenge & TM snapshot wiring:** Exact payload wiring for `gaia-challenge-projection/v1` and `#1194` TM history once upstream contracts land.

---

## 12. Acceptance

- **1440 px · Yggdrasil:** Outermost body-child container applies `5rem` mobile / `8rem` desktop full-shell top clearance (zero `padding-top: 0`); loads current live `docs/graph/named/index.json`, `docs/graph/gaia.json`, `docs/api/v1/skills/*.json`, and `docs/graph/challenges/index.json` (with explicit loading, missing/empty, and unavailable/error fallbacks); `.vitrine` (`240px` medallion), centered `136.6%` Origin wreath, `gaia skills install <id>` copy (`#2063`), `Trust assay` log `.meter` + breakdown, conditional **Challenge card** (rendering live admitted/held challenges when `docs/graph/challenges/index.json` is populated, or the explicit `unavailable` card when `sourceStatus: "unavailable"`, plus loading and error fallbacks), `Evidence` rows, `The journey` timeline with demotions (`#1194`), mini Yggdrasil `Scene`, `Classification`, and `Apex gate` (`5★+`, 6 predicates) all render accurately.
- **1440 px · Arbor:** Circuit `.vitrine.arbor`, `Runtime lenses` (`gaia.arbor-runtime/v1` from current live `docs/graph/arbor/runtime/index.json`), `Declared relations` (`docs/graph/arbor/edges.json`), dotted `Hell-Heaven stamp` `.slot` (`Not measured`), and mini Arbor `Scene` with `plateLabel()` solid plate above the reticle (zero node/connector overlap) render for pinned subjects; unpinned skills render `Not pinned in Arbor yet` (citing current live `arbor/runtime/index.json` count, with `22` pinned subjects strictly as the `17 Nov 2026` prototype fixture baseline) plus explicit unmeasured/unavailable fallbacks, with zero stars, medallions, wreaths, or `Share plaque`.
- **390 px (both Trees):** `.spec` and `.body-grid` collapse cleanly; `.vitrine` caps at `240px`; `.ev-row` and `.lens-tbl` stack without horizontal overflow.
- **Live regression invariants:** Any wiring touching `docs/js/skill-explorer.js` preserves the two-IIFE boundary, `SE_BODY_SKELETON`, and `_safeRender`, and passes the `/named/` 5-section verification (`docs/agents/frontend-known-issues.md` L49).
