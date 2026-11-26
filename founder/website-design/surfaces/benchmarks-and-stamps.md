# Surface: Benchmarks and Stamps

**Prototype board:** `founder/handovers/2026-11-20-skill-tree-redesign/prototype/project/Benchmarks.dc.html`
**Live route today:** `/benchmarks/` (`docs/benchmarks/index.html`, `docs/api/v1/benchmarks/index.json`, `docs/api/v1/benchmarks/{humaneval,alphaxiv-arxivqa,mmlu}.json`, generated from `registry/benchmark-sources.json`)
**Related issues:** `#2462`, `#2464`, `#1508`
**Data snapshot:** **17 Nov 2026** (`founder/handovers/2026-11-20-skill-tree-redesign/prototype/README.md`)

---

## 1. Purpose

Visitors come to **Benchmarks and stamps** to understand how benchmark runs are fingerprinted as immutable receipts, which external benchmark sources are registered, and how one receipt feeds two separate Trees without ever merging their scores. They leave knowing what Yggdrasil reads (Trust Magnitude credibility), what Arbor reads (the Hell-Heaven Index and 5-state stamp ladder), and why Hell-Heaven stamps remain unmeasured/not issued while the upstream pair-count and stamp projection contracts are unshipped (shown as `0` in the `17 Nov 2026` prototype fixture).

---

## 2. Today

- **Live route (`docs/benchmarks/index.html`):** Uses `.bench-shell` (`5rem`/`8rem` fixed-nav clearance) and renders a Yggdrasil-oriented explainer: thesis hero (`How do we know a skill is real?`), the `verified` (`2.0x`), `reported` (`1.0x`), and `rejected` (`0x`) benchmark lane contract, `.lb-tiles` fetched from `docs/api/v1/benchmarks/index.json` (linking to `/benchmarks/humaneval/`, `/benchmarks/mmlu/`, `/benchmarks/alphaxiv-arxivqa/`, and `/benchmarks/methodology/`), and the `"In design"` `Gaia Skill Bench` section (`#960`) listing the 4 weighted pillars (`40% Performance`, `30% Reliability`, `20% Triggering`, `10% Efficiency`).
- **What is dated (`Brief.dc.html` L87–88):** Has no specimen receipt layout (`gsb-submission · v1`), no side-by-side separation of Yggdrasil Trust Magnitude vs. Arbor Hell-Heaven Index, no 5-state stamp ladder (`Not measured` → `Stamp issued`), and no Hell-Heaven stamp sheet.

---

## 3. Approved design

Composed inside `.atlas` (`Benchmarks.dc.html` L55–155, `../DESIGN-SYSTEM.md`) as a shared multi-Tree measurement explainer:

1. **Hero & snapshot readout (`.bh`, `7fr 5fr`, `L56–66`):**
   - Left: `.plate` (`Signals · Benchmarks and stamps · {{nSources}} registered sources`), `.h1` (`How do we know a skill works?`), and `.lede` (*"A benchmark receipt is an observation. Yggdrasil reads it as credibility; Arbor reads it as behavior. The two readings never merge into one score."*).
   - Right: `In this snapshot` readout citing `benchmark-result` row count across named skills, `0` Hell-Heaven stamps issued, and `0` Arbor pairs evaluated (**17 Nov 2026** snapshot).
2. **Anatomy of a receipt (`.split`, `L68–93`):**
   - Left: `Anatomy of a receipt` (`.h2`), explanatory `.body`, and `.proto-tag` (`Specimen layout · field names only, no published values`).
   - Right: Monospace `.receipt` specimen (`Benchmark receipt` / `gsb-submission · v1`) with six pinned fields and a 4-column weighted `.pillars` bar (`40fr 30fr 20fr 10fr`):
     - **Fields (`L78–83`):** `subject` (`[skill id] @ [content sha256]`), `harness` (`[harness] [pinned version]`), `model` (`[model id, as served]`), `containerSha` (`sha256:[64 hex]`), `suite` (`[registered benchmark source id]`), `observed` (`[UTC date] · [observer]`).
     - **Pillars (`L84–89`):** `0.40 performance` · `0.30 reliability` · `0.20 triggering` · `0.10 efficiency`.
3. **One receipt, two readings (`.split2`, `L95–104`):**
   - Two `.reading` cards across a directional arrow: **Yggdrasil · Trust Magnitude** (*"How strongly should Gaia believe the claim?"* — scores a `benchmark-result` row into TM, counts as an independent S-gate witness, and can move a grade ceiling) vs. **Arbor · Hell-Heaven Index** (*"What behavioral effect was demonstrated?"* — derives a Hell-Heaven stamp under governance; never changes TM, and Trust never grants a stamp).
4. **Registered sources (`.catalog`, `L106–115`):**
   - Lists the `3` sources from the site-served benchmark catalog `docs/api/v1/benchmarks/index.json` and per-source `docs/api/v1/benchmarks/{humaneval,alphaxiv-arxivqa,mmlu}.json` (generated from non-site-served `registry/benchmark-sources.json`); vendor claims stay out until registered and verified.
5. **From nothing to a stamp (`.ladder`, `L117–128`):**

| Step | State | Description (`Benchmarks.dc.html` L121–125) |
|---|---|---|
| `1 · today, almost everywhere` | **Not measured** (`.now`) | `.unknown` `no record`. Shown as unknown; never zero, never safe. |
| `2` | **Declared** | A sourced hypothesis with conditions. Never a stamp. |
| `3` | **Observed** | A receipt exists for the subject and pair. |
| `4` | **Interpreted** | A governed reading of the receipt is accepted. |
| `5` | **Stamp issued** | The derived label appears on the Arbor dossier. |

6. **The six stamps (`.stampsheet`, `L130–154`):**
   - `.section-head` with `.proto-tag` (**`Placeholder marks · the stamp artwork is not ratified; only the placement is`**) and a 3×2 grid of square `.st-card` impressions (each `16:10` `.st-art` box marked `Specimen` with an `80×80` SVG):
     - **`Heaven-native`:** Charcoal ground, solid double border, violet/cyan split-light convergence.
     - **`Heaven-safe`:** Charcoal ground, dashed inner border (`stroke-dasharray="3 3"` marks safe, not native), blue/mint split light.
     - **`Hell-native`:** `#efece7` paper ground, solid border, black branching lines, `#c2181d` hub square.
     - **`Hell-safe`:** `#efece7` paper ground, dashed inner border, black branching lines.
     - **`Dual-safe`:** Split at horizon between washed charcoal top and `#efece7` paper bottom (cyan converge + black explore).
     - **`Ultra-ready`:** Charcoal ground, Arbor-green outer frame, `#d9b25c` gold movement trace (*"Gold here is a trace of movement, not a metal."*).
   - **Founder ruling (20 Nov 2026):** **The Hell-Heaven stamp artwork is a placeholder.** Placement on `Benchmarks.dc.html`, `Home.dc.html`, and `Dossier.dc.html` is approved; the stamp artwork is **not ratified**, and no image or Rive asset request is open for it (`Brief.dc.html` L181, `Handoff.dc.html` L107, `design-docs-agy.md` L63).

---

## 4. Data

- **Registered benchmark sources (site-served `docs/api/v1/benchmarks/index.json` and per-source `docs/api/v1/benchmarks/{humaneval,alphaxiv-arxivqa,mmlu}.json`, generated from non-site-served `registry/benchmark-sources.json`):**

| Source ID | Name | Status | Mode | TM Weight / Lane |
|---|---|---|---|---|
| `humaneval@v1.0` | HumanEval | `verified` | `internal-ci` | Verified lane (`2.0×`) |
| `alphaxiv-arxivqa@v1.0` | alphaXiv ArXivQA Retrieval | `reported` | `external` | Reported lane (`1.0×`) |
| `mmlu@2024-03` | MMLU | `reported` | `mirrored` | Reported lane (`1.0×`) |

- **Snapshot counters (**17 Nov 2026**):** `nBenchRows` reads `d.counts.types['benchmark-result']` from `/_blob/b5829cd5ed954bed364b2ca99692d4dd` (`prototype/tools/fixtures_v2.py` over `docs/graph/named/index.json`); Hell-Heaven stamps issued = `0`; Arbor pairs evaluated = `0` (`docs/graph/arbor/` currently ships `edges.json`, `skill-index.json`, and `runtime/` with **no served pair-count or Hell-Heaven stamp projection contract yet**).
- **Missing / unmeasured / unavailable states:** Unmeasured receipts and stamps never render as `0` trust or `safe`; the receipt card uses bracketed specimen field placeholders (`L78–83`), state `1` renders `.unknown` (`no record`), and fetch failures or unshipped contracts render explicit unavailable-source fallbacks.

---

## 5. Yggdrasil and Arbor

Per `../EXPERIENCE-MANIFESTS.md` §4B and `founder/ENDGAME - SCHEMA.md` §11–12, **Benchmarks and stamps** is **`shared`** across both Trees:

- It is the cross-Tree explanatory bridge showing how one verified `gsb-submission · v1` receipt feeds **Yggdrasil · Trust Magnitude** and **Arbor · Hell-Heaven Index** as strictly non-contaminating indices (`One receipt, two readings`).
- Page world tokens (`--ground`, `--accent`, `--d-family`) adapt to the active header Lens while the two reading cards keep their respective world cues (`ygg` gold wash vs. `arb` green wash) and the stamp sheet keeps its local Heaven/Hell/Ultra specimen grounds without turning the page into a weather theme.

---

## 6. Phone

At `390 px` (`Benchmarks.dc.html` L18, L28, L34, L41, L43–44):

| Container breakpoint | Element | 390 px Behavior |
|---|---|---|
| `<= 900px` | `.bh`, `.stampsheet` | `.bh` header stacks to `1fr`; `.stampsheet` drops from `3` to `2` columns. |
| `<= 860px` | `.split2`, `.ladder` | `One receipt, two readings` stacks vertically with `.arrow` rotated `90deg`; `.ladder` stacks vertically with top hairline dividers. |
| `<= 600px` / `<= 520px` | `.pillars`, `.rf`, `.stampsheet` | `.pillars` wraps `4` → `2×2`; `.rf` receipt rows stack key above value; `.stampsheet` collapses `2` → `1` column at `<= 520px`. |

---

## 7. Accessibility and motion

Shared rules live in `../MOTION-AND-ACCESS.md` (planned `#2484` deliverable) and `../DESIGN-SYSTEM.md`:

- **ARIA & semantic groups:** `.receipt` uses `role="group" aria-label="Benchmark receipt specimen"`, `.pillars` uses `aria-label="Pillar weights"`, sections link via `aria-labelledby`, and each stamp SVG carries `role="img"` with an explicit `aria-label` (e.g., `Heaven-native stamp specimen`).
- **Non-color distinction:** `native` vs. `safe` stamps use solid vs. dashed inner frames (`stroke-dasharray="3 3"`), not color alone; status `Not measured` uses `.unknown` dotted pill styling (`no record`), never challenge hachure.
- **Motion:** Static in the prototype (the live `docs/benchmarks/index.html` `.gsb-bg` `0.45x` scroll parallax and `.lb-tile` entrance honors `prefers-reduced-motion: reduce`, `L135–137`, `L536–539`).

---

## 8. Entrypoints

Per `docs/agents/design-entrypoints.md` and `docs/agents/fixed-nav-clearance.md`:

- **Main nav & `More` (`Main.dc.html` L90, L125):** Linked from `More · Proof · Benchmarks and stamps` and the mobile `.sheet`.
- **Homepage & footer:** Linked from Arbor Home's `How stamps are earned` hero button (`Home.dc.html` L243) and `How a stamp is earned` section link (`L385`), and footer `Evidence · Benchmarks` (`docs/js/site-footer.js` L76).
- **`docs/js/mounts.js`, cache-busting & clearance:** `'benchmarks'` is registered in `window.GAIA_MOUNTS` (`docs/js/mounts.js` L13); `/benchmarks/index.html` and its subpages (`humaneval/`, `mmlu/`, `alphaxiv-arxivqa/`, `methodology/`, `humaneval-v1/`, `mmlu-v1/`) are listed in `build_html_cache_busting()` (`scripts/build_docs.py` L745–750). Live `.bench-shell` enforces the `5rem`/`8rem` fixed-nav clearance ladder (`docs/agents/fixed-nav-clearance.md` L24).

---

## 9. Bridge and deferred states

Per `docs/agents/deferred-surface-convention.md`:

- **Specimen & placeholder disclosures:** Receipt fields carry `.proto-tag` (`Specimen layout · field names only, no published values`), and the stamp sheet carries `.proto-tag` (`Placeholder marks · the stamp artwork is not ratified; only the placement is`).
- **Deferred contracts (`Brief.dc.html` L87–88, L110, `#2462`, `#2464`, `#1508`):** `gsb-submission · v1` receipt ingestion, governed Hell-Heaven interpretation, issued stamp records and Arbor pair evaluations (both shown as `0` on the `17 Nov 2026` prototype fixture, with no served pair-count or stamp projection contract shipped yet in production) remain deferred upstream contracts. Any interim shipping page must keep `.wip-banner` (`role="note"`) pointing to `#2462`/`#1508` until receipts and stamps materialize.

---

## 10. Assets

- Inline placeholder specimen SVGs (`Benchmarks.dc.html` L135–150) — **not ratified** and **not requested** in `Handoff.dc.html` L107 (`design-docs-agy.md` L63).
- No `A1`–`A5` image or `R1`–`R3` Rive assets target this surface (`prototype/BLOBS.md`).

---

## 11. Open questions

1. **Hell-Heaven stamp artwork (`design-docs-agy.md` L63, L154, `Handoff.dc.html` L107):** Placement is approved across `Benchmarks.dc.html`, `Home.dc.html`, and `Dossier.dc.html`, while final artwork remains unratified and unrequested until the stamp contract settles (`#2462`, `#2464`, `#1508`).
2. **Subpage alignment (`/benchmarks/<slug>/` and `/benchmarks/methodology/`):** Prototype covers the `/benchmarks/` landing board; aligning the existing per-benchmark subpages (`humaneval/`, `mmlu/`, `alphaxiv-arxivqa/`, `methodology/`) into the `.atlas` shell remains for the wiring pass.
3. **Live `nBenchRows` count exposure:** `Benchmarks.dc.html` L173 reads `d.counts.types['benchmark-result']` from the 17 Nov 2026 fixture; production wiring must verify whether that count reflects named-skill rows only or all registry benchmark rows (`Brief.dc.html` L197).

---

## 12. Acceptance

- **1440 px (both Trees):** Page reads the site-served benchmark catalog `docs/api/v1/benchmarks/index.json` and per-source `docs/api/v1/benchmarks/{humaneval,alphaxiv-arxivqa,mmlu}.json` (generated from non-site-served `registry/benchmark-sources.json`) plus `docs/graph/arbor/` (`edges.json`, `skill-index.json`, and `runtime/` — explicitly noting **no served pair-count or Hell-Heaven stamp projection contract exists yet** in `docs/graph/arbor/`) with honest **loading**, **empty**, **unmeasured** (`Not measured` / `no record`), and **unavailable-source** fallback states, rendering `.bh` hero + live readout, `gsb-submission · v1` receipt anatomy with `40/30/20/10` pillars, `One receipt, two readings` split (Yggdrasil TM vs. Arbor Hell-Heaven Index, explicitly non-merging), registered sources and observed pair counts (treating the `3` fixture sources — `humaneval@v1.0` `verified`, `alphaxiv-arxivqa@v1.0` `reported`, `mmlu@2024-03` `reported` — and `0` observed pairs strictly as `17 Nov 2026` prototype fixture baseline expectations), 5-state stamp ladder (`Not measured` active with `.unknown` `no record`), and 6 square stamp specimens explicitly tagged as unratified placeholder marks.
- **Cross-Tree invariant:** Switching `.lens` between Yggdrasil and Arbor preserves all content and never merges TM with Hell-Heaven or treats `0` pairs / `Not measured` as `safe`.
- **390 px:** `.bh`, `.split`, `.split2` (arrow rotated `90deg`), and `.ladder` stack cleanly; `.pillars` wraps `2×2`; `.stampsheet` collapses `3` → `2` → `1` column at `<= 900px` / `<= 520px` with zero horizontal overflow; `prefers-reduced-motion: reduce` disables parallax/entrances.
