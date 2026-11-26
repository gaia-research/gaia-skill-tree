# Surface: Evidence and Trust (`Library`, `Trust Ledger`, `Methodology`, `Challenges`)

**Prototype board:** `founder/handovers/2026-11-20-skill-tree-redesign/prototype/project/Evidence.dc.html`
**Live routes today:** `/evidence/` (`docs/evidence/index.html`, `docs/js/evidence-library.js`), `/trust/ledger/` (`docs/trust/ledger/index.html`, `ledger.js`, `ledger.css`), `/codex/` (`docs/codex/trust-methodology.html`), `/trust/challenges/` (`docs/trust/challenges/index.html`, `challenges.js`)
**Related issues:** `#1466`, `#1001`
**Data snapshot:** **17 Nov 2026** (`founder/handovers/2026-11-20-skill-tree-redesign/prototype/README.md`)

---

## 1. Purpose

Visitors come to **Evidence and trust** to audit the concrete evidence rows backing skill ranks, read the Trust Magnitude ledger and scoring method, and check whether any skill carries an open or answered public challenge. They leave able to trace any grade back to its source URL, verify how Trust Magnitude and the S/Apex gates work, and inspect a skill's Dossier or Challenge state without leaving the proof hub.

---

## 2. Today

Today this surface spans four separate live pages with divergent templates (`Brief.dc.html` L84–86):

- **Evidence Library (`/evidence/`, `docs/evidence/index.html`, `docs/js/evidence-library.js`):** Centered `.ev-hero` (`ev-hero-kicker`), `.ev-stats` stat cards, `.ev-chart-wrap` legend/chart (`#evChart` with SVG doughnut markup note at L764 alongside `.ev-hbar-*` horizontal bars), sticky filter bar, and grouped source rows reading `docs/graph/gaia.json` and `docs/graph/named/index.json`.
- **Trust Ledger (`/trust/ledger/`, `docs/trust/ledger/index.html`, `ledger.js`, `ledger.css`):** Standalone sortable 6-column table (`#`, `Skill ID`, `MAG`, `Grade`, `May`, `June` G7 cutover columns) reading `docs/graph/ledger/data.json`.
- **Codex Methodology (`/codex/trust-methodology.html`):** Standalone long-form article with `116` inline `style="..."` attributes (`Brief.dc.html` L85 notes `114` inline styles and a long TOC).
- **Challenges (`/trust/challenges/`, `docs/trust/challenges/index.html`, `challenges.js`, `docs/js/trust-lifecycle.js`, `docs/js/challenge-surfaces.js`):** Standalone page for `api/v1/challenges/index.json` and `reviews.json`; challenge geometry components (`GaiaTrustLifecycle.components`) were not yet unified with Evidence and Codex (`Brief.dc.html` L86).

---

## 3. Approved design

Unified into one 4-tab proof hub inside `.atlas` (`Evidence.dc.html` L59–185, `../DESIGN-SYSTEM.md` §2.4–2.5, §6.8–6.9), placing the **Trust Ledger** beside the **Evidence Library** under the Yggdrasil lens only (20 Nov 2026 founder ruling, `design-docs-agy.md` L61):

1. **Header & tabs (`Evidence.dc.html` L60–75):**
   - `.plate` (`The Codex · Evidence and trust · {{nEv}} named-skill rows [· {{nLedger}} ledger records in Yggdrasil]`), `.h1` (`Evidence and trust`), `.lede` (*"Every rank in the registry is backed by evidence you can open. The metal is the grade; the ledger is the sum; the Codex is the method."*), conditional Arbor lens notice (`L64–66`), and `.tabs` (`role="tablist"`): **`Evidence Library`**, **`Trust Ledger`** (Yggdrasil only), **`Methodology`**, and **`Challenges`**.
2. **Tab 1 — `Evidence Library` (`L77–110`):**
   - **Rectangular metallurgy invariant (`DESIGN.md` § Evidence Grades):** A `26px`-tall horizontal `.alloy` bar of five rectangular `.ingot` segments (`S` Platinum `--ev-platinum`, `A` Gold `--ev-gold`, `B` Silver `--ev-silver`, `C` Bronze `--ev-bronze`, `-` Ungraded) sits above a 5-column `.metal-key` of clickable `.metal` filter buttons (`· filtered` active suffix, count, and percentage). Circular grade badges and circular grade charts are prohibited.
   - **Library grid (`.lib`, `260px 1fr`):** Left `.types` rail lists each Evidence Type with its `7px × 7px` `.evt` dot, count, proportional `.bar` track, and snapshot pool caption (`L87`). Right column provides search `.field` (`Search sources, skills, notes`), `Clear filters`, active count, and `.row-ev` items (`.metal` grade, clickable `.sk-name` + date, `.evt` type, `.src` URL + notes).
3. **Tab 2 — `Trust Ledger` (`L112–141`, Yggdrasil only):**
   - 6-column `.sumgrid` (`Records` total + `S`, `A`, `B`, `C`, `Ungraded` `.metal` counts) above `.scroll-x` `<table class="ledger">` (`#`, `Skill` button, `Branch`, `Stars` `.rk`, `Trust Magnitude` `0–500` logarithmic `.meter.sm` with C/B/A/S notches + `.num` TM, and right-aligned `.metal` grade).
4. **Tab 3 — `Methodology` (`L143–168`):**
   - `.codex` layout (`220px` sticky `.toc` at `top: 140px` + `72ch` `.article`), replacing legacy inline styles with `.formula` blocks (`artifact_score(row)`, `TM(skill)`), 4-tile `.floors` grid, `The S diversity gate` (3 distinct positive-scoring types + 1 independent witness; `fusion-recipe` scores `0`), and `The Apex gate` (6 predicates: 5 A-graded origins, 1 directly nested Suite, 1 depth-two-only origin, grade S, A/S source held 180 days, signed pull request; `0` records qualify today):
     - **TOC (`L145`):** `#m1` Per-row score · `#m2` Trust Magnitude · `#m3` Grades and floors · `#m4` The S diversity gate · `#m5` The Apex gate.
     - **Grade floors (`L155–160`):** `C` (`TM >= 20`, up to `2★`), `B` (`TM >= 50`, up to `3★`), `A` (`TM >= 100`, up to `4★`), `S` (`TM >= 250`, up to `6★` with the S gate).
5. **Tab 4 — `Challenges` (`L170–184`):**
   - Status strip disclosing `No public challenge is on record. The challenge projection reports its source as unavailable.` alongside `gaia-challenge-projection/v1 · 0 subjects`.
   - `How a challenge reads` `.marks` 4-card grid rendering the 24-unit chamfered SVG assay marks (`DESIGN.md` § Challenge):

| State | Geometry & material (`Evidence.dc.html` L178–181) | Meaning |
|---|---|---|
| **Open · scoped** | Slate plate (`#161210`), `--challenge` (`#c4e23e`) shallow top V-notch (`y=9`) + animated `.heat` hachure | One capability under test |
| **Open · material** | Slate plate, `--challenge` deep V-notch past centre (`y=15`) + denser `.heat` hachure | Origin is contested |
| **Rebutted** | Struck `--challenge-steel` (`#d6dee8`) plate + inlaid `#566e00` chevron | Answered; permanent record |
| **Resolved upstream** | Struck `--challenge-steel` + `#566e00` chevron + plinth bar (`M7 17H17`) | Answered by improving the skill |

---

## 4. Data

- **Evidence row pool (`778` vs. `1,032`, `Brief.dc.html` L197, `Evidence.dc.html` L87, L106):** On the **17 Nov 2026** snapshot, the prototype counts **`778` named-skill evidence rows** (`nEv` from `/_blob/b5829cd5ed954bed364b2ca99692d4dd`, built from `docs/graph/named/index.json` by `prototype/tools/fixtures_v2.py`), whereas the live Evidence Library reports **`1,032` rows** because it also flattens **generic-layer evidence rows** from `docs/graph/gaia.json` (`docs/js/evidence-library.js` L3). **Production must state explicitly which pool a count covers** (`Brief.dc.html` L197). In the prototype board, Library rows list the evidence behind six bundled dossiers (`L106`); production paginates all rows.
- **Trust Ledger (`352` records):** Reads **17 Nov 2026** `docs/graph/ledger/data.json` (`352` total records; prototype renders top `16` rows, `L139`; live 2026-11-24 file holds `353`).
- **Challenges (`0` subjects):** Reads `docs/graph/challenges/index.json` (`contract: "gaia-challenge-projection/v1"`, `sourceStatus: "unavailable"`, `subjects: []`).

---

## 5. Yggdrasil and Arbor

Per `../EXPERIENCE-MANIFESTS.md` §4B and the 20 Nov 2026 founder ruling (`Evidence.dc.html` L64–75, L202–203):

- **`Trust Ledger` is Yggdrasil-only (`omitted` in Arbor):** When `world === 'arbor'`, `showLed` is `false`, hiding the `Trust Ledger` tab (and `More · Proof · Trust Ledger` in `Main.dc.html` L89); if the visitor switches into Arbor while viewing `ledger`, the active tab falls back to `library` (`L203`).
- **`Library`, `Methodology`, and `Challenges` stay `shared`:** Evidence metals (`S`/`A`/`B`/`C`/`-`), `.evt` type dots, and challenge hachure (`#c4e23e`) are Layer 1 semantic materials and never recolor green under Arbor. In Arbor, an explanatory box (`L64–66`) reminds visitors that evidence grades belong to Yggdrasil standing and directs behavioral benchmark receipts to **Benchmarks and stamps**.

---

## 6. Phone

At `390 px` (`Evidence.dc.html` L21, L32, L36, L38, L49, L51, `atlas.css` L438):

| Container breakpoint | Tab / Element | 390 px Behavior |
|---|---|---|
| `<= 900px` | `.lib`, `.codex .toc` | `.lib` stacks `.types` above rows (`1fr`); `.codex` hides sticky `.toc` (`display: none`). |
| `<= 860px` | `.row-ev`, `.marks` | `.row-ev` collapses to 2 columns (`5.2rem 1fr`) with `.c4` spanning full width; `.marks` switches `4` → `2` columns. |
| `<= 760px` | `.metal-key`, `.sumgrid` | `.metal-key` switches `5` → `2` columns; `.sumgrid` wraps `6` cells into a `3×2` grid. |
| `<= 700px` / `<= 600px` | `.ledger`, `.floors` | `.ledger` hides `.hide-sm` (`Branch`) inside `.scroll-x`; `.floors` switches `4` → `2` columns. |

---

## 7. Accessibility and motion

Shared rules live in `../MOTION-AND-ACCESS.md` (planned `#2484` deliverable) and `../DESIGN-SYSTEM.md` §6.8–6.9:

- **ARIA & semantic structure:** Tab bar uses `role="tablist"` with `aria-selected`; `.alloy` carries `role="img"` and a dynamic `aria-label` enumerating every metal count; `.types` and `.metal-key` expose filter buttons with `aria-pressed` or `· filtered` text; `.row-ev` uses `role="list"`/`listitem`; challenge SVGs carry `role="img"` and descriptive `aria-label`s.
- **Motion & reduced motion (`Evidence.dc.html` L54–56, `DESIGN.md` L225):** Open challenge marks animate `.heat` (`2.8s ease-in-out infinite`, opacity `.55` ↔ `1`); `@media (prefers-reduced-motion: reduce)` disables `.heat` while notch depth preserves severity statically.

---

## 8. Entrypoints

Per `docs/agents/design-entrypoints.md` and `docs/agents/fixed-nav-clearance.md`:

- **Main nav & `More` (`Main.dc.html` L45, L88–89, L124):** `Evidence` is a primary nav destination; `More · Proof` links `Evidence Library` and (in Yggdrasil) `Trust Ledger`; mobile `.sheet` includes `Evidence and trust`.
- **Homepage & Dossier cross-links:** Reached from `Home.dc.html` (`Open the Evidence Library` in Evidence, graded like metal) and `Dossier.dc.html`; clicking any skill name in Library or Ledger opens its Dossier.
- **`docs/js/mounts.js` & cache-busting:** `'evidence'`, `'trust'`, and `'codex'` are registered in `window.GAIA_MOUNTS` (`docs/js/mounts.js` L11) and `build_html_cache_busting()` (`scripts/build_docs.py`). Top-level page containers clear the fixed/sticky nav on the `5rem` / `8rem` ladder (`docs/agents/fixed-nav-clearance.md`).

---

## 9. Bridge and deferred states

Per `docs/agents/deferred-surface-convention.md`:

- **Unavailable challenge projection:** `Challenges` explicitly discloses `gaia-challenge-projection/v1 · 0 subjects` and `sourceStatus: "unavailable"` without fabricating disputed rows (`States.dc.html`).
- **Prototype sample & abridged Codex:** Prototype Library shows rows for `6` dossiers and Ledger shows top `16` of `352` (`L106`, `L139`), while `Methodology` abridges the full `docs/codex/trust-methodology.html` table and worked example (`L165`). Any bridge state retaining legacy `/trust/ledger/` or `/codex/` pages during phased wiring must disclose cross-links cleanly.

---

## 10. Assets

- Inline chamfered SVG challenge assay marks (`Evidence.dc.html` L178–181, matching `DESIGN.md` § Challenge / `docs/js/trust-lifecycle.js`).
- No raster (`A1`–`A5`) or Rive (`R1`–`R3`) assets are used or requested on this surface (`Handoff.dc.html`, `BLOBS.md`).

---

## 11. Open questions

1. **Pool count labeling (`778` vs. `1,032`):** Production `/evidence/` must clarify whether displayed totals count named-skill evidence rows only (`778` on 17 Nov 2026) or named + generic-layer rows (`1,032` in the live library, `Brief.dc.html` L197).
2. **Full Codex integration vs. link-out:** Whether the `Methodology` tab embeds the full type table, worked example, and closed gameability vectors from `docs/codex/trust-methodology.html` (`L165`) or links out to `/codex/trust-methodology.html` awaits the wiring pass.
3. **Challenge projection wiring (`#2462` / Yggdrasil IV):** Wiring live admitted challenges and `/trust/challenges/` held-review records into Tab 4 remains pending `gaia-challenge-projection/v1` source availability.

---

## 12. Acceptance

- **1440 px · Yggdrasil:** All 4 tabs (`Evidence Library`, `Trust Ledger`, `Methodology`, `Challenges`) appear and switch cleanly; `.alloy` bar + 5 rectangular `.metal-key` tiles render (zero circular grade charts) against current live `docs/graph/named/index.json` and `docs/graph/gaia.json` with pool-labelled counts (`778` named-skill rows strictly as the `17 Nov 2026` prototype fixture baseline) plus empty-filter and unavailable-source fallbacks; `Trust Ledger` reads current live `docs/graph/ledger/data.json` (`352` ledger records strictly as the `17 Nov 2026` prototype fixture baseline) with empty/unavailable fallbacks, logarithmic `0–500` `.meter` with C/B/A/S notches, and `.metal` grades; `Methodology` renders sticky `.toc` without legacy inline style soup; `Challenges` reads `docs/graph/challenges/index.json` (`gaia-challenge-projection/v1 · 0 subjects`, explicit `unavailable`/empty fallback) and all 4 chamfered marks.
- **1440 px · Arbor:** `Trust Ledger` tab is absent (and absent from `More · Proof`); switching from `Trust Ledger` to Arbor lands on `Evidence Library`; Arbor lens notice displays; rectangular evidence metals and challenge hachure retain Layer 1 colors unchanged.
- **390 px:** `.metal-key` reflows `5` → `2` columns; `.lib` and `.row-ev` stack cleanly; `.sumgrid` becomes `3×2` and `.ledger` scrolls horizontally with `.hide-sm` hidden; `.codex .toc` hides and `.floors` / `.marks` reflow `4` → `2` columns; `.heat` halts under `prefers-reduced-motion: reduce`.
