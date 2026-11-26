# Draft Website Experience Manifests (Yggdrasil IV and Arbor I)

**Status:** **Draft — illustrative and not ratified.** Describes the approved **20 Nov 2026** prototype (`founder/handovers/2026-11-20-skill-tree-redesign/prototype/`) aligned with `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §3 and §6.
**Schema warning:** The YAML schema, keys, and `projectionRef` / `canonRef` / `module` identifiers below follow the **illustrative** shape of `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §6 and are **not ratified fields**. Authoritative graph, index, and projection data live in the separate **Projection Manifest** (`founder/ENDGAME - SCHEMA.md` §12, §12a).
**Snapshot date:** **17 Nov 2026** (`prototype/README.md`). No wiring or runtime manifest loader is authorized by this document.

---

## 1. Two-Manifest Binding Model

Per `founder/ENDGAME - SCHEMA.md` §12–12a and `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §6, the multi-Tree architecture separates **data projection** from **website presentation**:

| Contract | Owner doc | What it defines | What it must never do |
|---|---|---|---|
| **Projection Manifest** | `founder/ENDGAME - SCHEMA.md` §12 | `tree` (`id`, `version`), `nodes.source`, `edges.source`, `structure`/`layout`, `visualMappings` (e.g., Yggdrasil rank/branch/prestige; Arbor polarity/behavioralEffect/benchmarkCoverage) | Own website section choreography, marketing copy, or Blender camera/token presentation |
| **Website Experience Manifest** | `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §6 | `tree`, `projectionRef`, `experienceVersion`, `scene` (`canonRef`, `geometryAnchorsRef`), `themeRef`, `homepage` (`hero`, ordered `sections`), `inspectorRef`, `fallbackRef` | Mint ranks, compute Trust Magnitude or Hell-Heaven stamps, fabricate behavioral edges, or override semantic materials |

### Typed Data Adapter and Truth Check

1. **Manifest declares presentation; adapter checks truth.** The Experience Manifest declares which sections and modules a Tree presents (`GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §6). A typed data adapter resolves those modules against materialized, provenance-bearing repository artifacts (`docs/graph/gaia.json`, `docs/graph/named/index.json`, `docs/graph/ledger/data.json`, `docs/api/v1/*.json`, `docs/graph/arbor/`, `docs/graph/challenges/`).
2. **No silent fabrication.** If a declared record or index source is absent or unmeasured (such as `docs/graph/challenges/index.json` reporting `unavailable`, or Arbor having `0` observed pairs and `0` Hell-Heaven stamps in the 17 Nov 2026 snapshot), the adapter surfaces the explicit `unavailable`, `absent`, or `not measured` state (`States.dc.html`, `Evidence.dc.html`, `Dossier.dc.html`).
3. **Tree switch preserves Skill identity.** When the visitor toggles the header Lens (`Main.dc.html` `setWorld`), the shared Gaia shell preserves the selected canonical Skill ID (`skill`) and capability focus (`focus`), while switching `projectionRef`, scene, supporting sections, inspector, and display voice (`GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §5; `ARBOR-DESIGN.md` §8).

---

## 2. Draft Manifest: Yggdrasil IV (Default World)

> **Illustrative YAML only** (follows `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §6; not ratified). Section lineup matches `prototype/project/Home.dc.html` under `world === 'ygg'`.

```yaml
# ILLUSTRATIVE — NOT RATIFIED (web endgame §6 shape)
tree: yggdrasil
projectionRef: gaia.tree-projection/yggdrasil/v4
experienceVersion: 1
defaultWorld: true

scene:
  canonRef: yggdrasil-world-tree-v4          # live layout (world-tree-layout.js) + raster backdrop
  geometryAnchorsRef: yggdrasil-anchors-v4   # pending Blender / Three.js anchor contract (#2463)
  backdropRef: docs/assets/world-tree/yggdrasil-backdrop-941.webp
  explorer3d: true                           # Explore in 3D overlay (Explorer3D.dc.html)

themeRef: yggdrasil                          # atlas.css Layer 2: warm obsidian ground, antique gold accent, EB Garamond display

homepage:
  hero:
    module: yggdrasil-hero                   # Home.dc.html: full-bleed Scene + scrim, search CTA, OS install toggle, snapshot strip
    actions: [explore-3d, search-skills, install-cli, explore-tree, submit-skill]
  sections:
    - id: hall-of-heroes
      module: yggdrasil-honors               # 4 pedestals: 3 × 5★ Ultimate/Unique Ultimate + 1 unclaimed 6★ Apex plinth (48 4★+ total, 17 Nov 2026)
      disposition: tree-owned
    - id: leaderboard
      module: yggdrasil-leaderboard-compact  # Compact vertical Trust Magnitude bar chart (Leaderboard.dc.html compact=true)
      disposition: tree-owned
    - id: begin-console
      module: shared-begin-console           # Tabbed console: Install the CLI / Submit a repo / Prompt your agent
      disposition: shared
    - id: review-assay
      module: yggdrasil-review-assay         # 5-station ordered sequence (Intake, Topology review [human], Evidence pipeline, Ingest & appraise, Calibration [human])
      disposition: tree-owned
    - id: ascension-overdrive
      module: yggdrasil-overdrive-locked     # Locked capture of live /#ascension (#975); collapsible 880 px window
      disposition: tree-owned
    - id: evidence-metals
      module: yggdrasil-evidence-metals      # Alloy bar + 5 metal tiles (Platinum/Gold/Silver/Bronze/Ungraded over 778 named-skill rows, 17 Nov 2026)
      disposition: tree-owned
    - id: meta-reports
      module: yggdrasil-meta-reports         # Featured Meta report + 5 recent titles + link to Full changelog (5,306 events, 17 Nov 2026)
      disposition: tree-owned
    - id: observatory-threshold
      module: shared-observatory-threshold   # "One house, three rooms" 3-aperture strip (Skill Tree, Research, Skill Heaven)
      disposition: shared

inspectorRef: yggdrasil-inspector            # Atlas.dc.html / Explorer3D.dc.html: rank, TM meter, grade metal, Origin wreath, generic type/effRank
fallbackRef: yggdrasil-poster                # yggdrasil-backdrop-941.webp + bundled 17 Nov 2026 snapshot disclosure
```

---

## 3. Draft Manifest: Arbor I

> **Illustrative YAML only** (follows `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §6; not ratified). Section lineup matches `prototype/project/Home.dc.html` under `world === 'arbor'`. Prototype topology uses deterministic fixture coordinates on five depth planes until the Arbor projection lands (`#1736`, `ARBOR-DESIGN.md` INV-11).

```yaml
# ILLUSTRATIVE — NOT RATIFIED (web endgame §6 shape)
tree: arbor
projectionRef: gaia.tree-projection/arbor/v1 # prototype uses fixture positions (Scene.dc.html) + docs/graph/arbor/ data
experienceVersion: 1
defaultWorld: false

scene:
  canonRef: st-redesign-a1-arbor-plate       # plate A1 candidate (Terra PASS, PR #338; preview stamp pending); Blender canon #2463 in P1-MOTION
  geometryAnchorsRef: arbor-anchors-v1       # 5 depth planes, 45° circuit-trace grammar (ARBOR-DESIGN.md §4)
  explorer3d: false                          # Explore in 3D button omitted in Arbor; depth lives in Tree Explorer Scene
  weatherControls: [none, heaven, hell, ultra] # Layer 3 runtime weather scoped to instrument

themeRef: arbor                              # atlas.css Layer 2: washed charcoal, bone ink, Arbor green, Bricolage 75% display

homepage:
  hero:
    module: arbor-instrument-hero            # Home.dc.html: framed Scene (inset 104px 3rem 104px 45%), weather controls, edge legend, 4-cell coverage readout (22 pinned, 3 declared, 0 observed pairs, 0 HH stamps)
    interimTag: "Prototype topology · positions are illustrative until the Arbor projection lands"
  sections:
    - id: two-lenses-comparison
      module: arbor-two-lenses               # Side-by-side Yggdrasil vs Arbor question pair on shared skill mattpocock/grill-me
      disposition: tree-owned
    - id: declared-relations
      module: arbor-declared-relations       # 3 expert-declared relations (duplicates, unlocks, recovers) tagged unmeasured
      disposition: tree-owned
    - id: runtime-weather
      module: arbor-runtime-weather-cards    # 3 explanatory cards: Heaven converges, Hell explores, Ultra governs
      disposition: tree-owned
    - id: hell-heaven-stamps
      module: arbor-hh-stamps-grid           # 6 placeholder stamp slots (Heaven-native, Heaven-safe, Hell-native, Hell-safe, Dual-safe, Ultra-ready), all "Specimen · not issued"
      disposition: tree-owned
    - id: pinned-subjects
      module: arbor-pinned-subjects          # 22 pinned subjects with behavioral identity SHA prefix (17 Nov 2026)
      disposition: tree-owned
    - id: begin-console
      module: shared-begin-console           # Reordered shared console with Arbor copy ("One skill, both Trees")
      disposition: reordered
    - id: observatory-threshold
      module: shared-observatory-threshold   # "One house, three rooms" 3-aperture strip
      disposition: shared

inspectorRef: arbor-inspector                # Atlas.dc.html: pinned status, Claims/Hell-Heaven (absent/not measured), declared relations; no stars or rank
fallbackRef: arbor-instrument-plate          # A1 plate when stamped (or schematic instrument frame + dotted unknown states)
```

---

## 4. Complete Section Disposition Table (Homepage and Site Surfaces)

Dispositions follow the five terms defined in `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §3 and `founder/handovers/2026-11-20-skill-tree-redesign/design-docs-agy.md`: **`shared`**, **`tree-owned`**, **`replaced`**, **`reordered`**, **`omitted`**.

### A. Homepage sections (`Home.dc.html`)

| Section / Surface | Yggdrasil IV Disposition | Arbor I Disposition | Prototype Composition & Notes |
|---|---|---|---|
| **Hero & scene stage** (`Home.dc.html` L163–253) | `tree-owned` | `replaced` | **Yggdrasil:** full-bleed World Tree `Scene.dc.html` + raster `yggdrasil-backdrop-941.webp`, `Explore in 3D` CTA, capability/named search CTA (`317` capabilities, `436` named skills in `Home.dc.html`, 17 Nov 2026), macOS/Windows install toggle, 6-item ledger strip. **Arbor:** clipped framed viewport (`hero-frame`), prototype topology tag, 4-state runtime weather controls (`Clear`, `Heaven`, `Hell`, `Ultra`), 3-edge legend (`duplicates`, `unlocks`, `recovers`), 4-cell coverage readout (`22` pinned subjects, `3` declared relations, `0` observed pairs, `0` Hell-Heaven stamps), `Open the instrument` / `How stamps are earned` CTAs, honest 4-item strip. |
| **Hall of Heroes pedestals** (`Home.dc.html` L258–296) | `tree-owned` | `omitted` | **Yggdrasil:** 4 pedestals (3 × 5★ plates with Origin wreath + medallion + Share plaque, plus 1 dashed unclaimed 6★ Apex plinth; summarizes 48 4★+ plates). **Arbor:** omitted; never reskinned into green prestige. |
| **Leaderboard (compact)** (`Home.dc.html` L298–300) | `tree-owned` | `omitted` | **Yggdrasil:** compact `Leaderboard.dc.html` vertical Trust Magnitude bar chart + evidence-type tabs + search + `Full leaderboard` link (placed where Trust Ledger previously sat, per 20 Nov 2026 ruling). **Arbor:** omitted; Arbor does not rank. |
| **Two lenses, one skill** (`Home.dc.html` L307–323) | `omitted` | `tree-owned` | **Arbor:** compares what Yggdrasil asks (`What has this capability earned?`) vs. what Arbor asks (`What does this capability do?`) using `mattpocock/grill-me` without blending answers. |
| **Declared relations** (`Home.dc.html` L325–351) | `omitted` | `tree-owned` | **Arbor:** lists the 3 expert-declared, unmeasured relations on record (`docs/graph/arbor/edges.json`, 17 Nov 2026) with distinct non-colour line glyphs (`duplicates`, `unlocks`, `recovers`). |
| **Runtime weather explainer** (`Home.dc.html` L353–376) | `omitted` | `tree-owned` | **Arbor:** 3 cards (`Heaven converges`, `Hell explores`, `Ultra governs`) explaining local weather conditions on the instrument. |
| **Hell-Heaven stamps** (`Home.dc.html` L378–397) | `omitted` | `tree-owned` | **Arbor:** 6 placeholder stamp slots (`Heaven-native`, `Heaven-safe`, `Hell-native`, `Hell-safe`, `Dual-safe`, `Ultra-ready`), all labelled `Specimen · not issued`. Artwork not ratified. |
| **Pinned subjects** (`Home.dc.html` L399–413) | `omitted` | `tree-owned` | **Arbor:** grid of all 22 pinned subjects (`docs/graph/arbor/`, 17 Nov 2026) with behavioral identity hash prefix; links to Dossier. |
| **Begin console** (`Home.dc.html` L418–446) | `shared` | `reordered` | Shared 3-tab console (`Install the CLI`, `Submit a repo`, `Prompt your agent`). In Yggdrasil it sits between Leaderboard and Review assay; in Arbor it follows Pinned subjects and adapts its heading/body copy (`One skill, both Trees`). |
| **How a skill is reviewed (assay)** (`Home.dc.html` L450–466) | `tree-owned` | `omitted` | **Yggdrasil:** 5-station ordered sequence (1 Intake → 2 Topology review [human] → 3 Evidence pipeline → 4 Ingest and appraise → 5 Calibration [human]). **Arbor:** omitted. |
| **Ascension Overdrive (locked)** (`Home.dc.html` L468–483) | `tree-owned` | `omitted` | **Yggdrasil:** unchanged desktop/mobile capture of live `/#ascension` (`#975`) in a collapsible 880 px frame. **Arbor:** omitted; never reskinned for Arbor. |
| **Evidence, graded like metal** (`Home.dc.html` L485–503) | `tree-owned` | `omitted` | **Yggdrasil:** alloy distribution bar and 5 metal tiles over `778` named-skill evidence rows (17 Nov 2026 snapshot). **Arbor:** omitted at homepage prominence (`GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §3). |
| **Meta reports** (`Home.dc.html` L505–521) | `tree-owned` | `omitted` | **Yggdrasil:** featured Meta report card + 5 recent reports + `Full changelog of skills` link. **Arbor:** omitted in this pass (future Arbor characterization reports may occupy a similar slot once published, per web endgame §3). |
| **Observatory threshold** (`Home.dc.html` L525–537) | `shared` | `shared` | Shared 3-aperture closing band ("One house, three rooms": Gaia Skill Tree, Gaia Research, Gaia Skill Heaven) linking to `Observatory.dc.html`. |

### B. Site surfaces and page families (`Main.dc.html`, `Brief.dc.html`, `design-docs-agy.md`)

| Section / Surface | Yggdrasil IV Disposition | Arbor I Disposition | Prototype Composition & Notes |
|---|---|---|---|
| **Navigation & Footer** (`Main.dc.html`, `NavCompare.dc.html`) | `shared` | `shared` | Shared header (`Explore`, `Skills`, `Leaderboard`, `Evidence`, `Docs`, `More`, search `⌘K`, GitHub star icon, Tree lens switch) and 5-column footer. Inside `More · Proof`, **`Trust Ledger` (`352 records`) is Yggdrasil-only (`omitted` in Arbor)**. Note: `NavCompare.dc.html` pre-dates Round 3 adding `Leaderboard` to primary nav. |
| **Tree Explorer** (`Atlas.dc.html`, `Scene.dc.html`) | `tree-owned` | `replaced` | Shared 3-column shell (search rail, `Scene.dc.html` stage, inspector) and `Far` / `Mid` / `Near` density control. **Yggdrasil:** organic DAG, rank-coloured legend, `Explore in 3D` button, inspector shows rank, TM log meter, grade metal, Origin, and starless generic metadata. **Arbor:** 5-plane circuit tree, runtime weather toggle (`Clear`/`Heaven`/`Hell`/`Ultra`), behavioral legend, inspector shows pinned status, `absent`/`not measured` lenses, declared relations, no stars or rank; `Explore in 3D` omitted. |
| **Explore in 3D** (`Explorer3D.dc.html`, `Explorer3DHero.dc.html`) | `tree-owned` | `omitted` | Fullscreen 3D explorer (317 skills, 501 links, 31 Uniques on 24 boughs, 42 Origin holders in sprite sheet, 17 Nov 2026) with Orbit/Fly, altitude gauge, `@people` search, Lens filters, curved wood, and Uniques as fruit. Trigger buttons render under `isYgg` only. |
| **Skills** (`Skills.dc.html`: Ledger, Specimens, By capability, Flow) | `tree-owned` | `replaced` | Same 4 view modes and sticky toolbar, with world-specific facets, rows, and Flow bands. **Yggdrasil:** star/branch/Origin facets, rank glyphs, medallions, TM meters, Share plaque, rank-zone Flow (`317` generic skills, `501` links, `482` named skills in `BLOBS.md` / `build-local-flow.py`). **Arbor:** `Pinned subjects` / `With declared relations` / `◇ Fusion` / `○ Basic` facets, no stars/medallions/Share, `Hell-Heaven not measured` status, prerequisite-depth Flow layers. |
| **Skill Dossier** (`Dossier.dc.html`) | `tree-owned` | `replaced` | Shared breadcrumbs, skill identity, contributor handle, install command, and cross-lens switch. **Yggdrasil:** medallion vitrine, Trust assay (meter + breakdown + unavailable challenge status), Evidence rows, Journey timeline, mini scene, Classification, Apex gate (`5★+`), siblings. **Arbor:** circuit vitrine, `Runtime lenses` (`gaia.arbor-runtime/v1`), `Declared relations`, empty `Hell-Heaven stamp` slot, mini Arbor scene — or honest `Not pinned in Arbor yet` notice (`22 pinned subjects so far`). |
| **Leaderboard** (`Leaderboard.dc.html`) | `tree-owned` | `omitted` | **Yggdrasil:** vertical Trust Magnitude bars, evidence-type tabs, contributor multi-select, sort, Grouped toggle, grade distribution chips, ranked table. **Arbor:** omitted; visiting under Arbor renders an explanatory panel (`Arbor does not rank skills`) with a `Switch to Yggdrasil` CTA. |
| **Evidence and Trust** (`Evidence.dc.html`) | `shared` (Library, Methodology, Challenges) / `tree-owned` (Trust Ledger) | `shared` (Library, Methodology, Challenges) / `omitted` (Trust Ledger) | Evidence metals, Library rows (`778` named-skill rows in 17 Nov 2026 snapshot), Codex Methodology, and Challenges (`gaia-challenge-projection/v1 · 0 subjects`) keep semantic identity across both Trees (Arbor displays a note that evidence grades belong to Yggdrasil standing). **Trust Ledger tab (`352` records) is Yggdrasil-only (`omitted` in Arbor; defaults back to Library).** |
| **Benchmarks and Stamps** (`Benchmarks.dc.html`) | `shared` | `shared` | Shared page presenting both readings side by side (`One receipt, two readings`: Yggdrasil TM vs. Arbor Hell-Heaven Index), receipt anatomy (`gsb-submission · v1`), registered sources, 5-state stamp ladder (`Not measured` → `Stamp issued`), and 6 placeholder stamp specimens. |
| **Contributors** (`Contributors.dc.html`) | `shared` | `shared` | Shared identity (`Profile`, `Spotlight`, `Directory`, Honor Red handles, rank histogram, honest empty TM history `#1194`). Under Arbor, a header note clarifies that attribution is shared while Hall of Heroes and Leaderboard are Yggdrasil-only. |
| **Hall of Heroes** (`Heroes.dc.html`) | `tree-owned` | `omitted` | **Yggdrasil:** 48 4★+ scroll stages (`5★ Unique`, `5★ Suite`, `4★ Unique`, `4★ Suite`), sticky ledger rail, Fusion Score readouts, Share plaque. **Arbor:** not restyled for Arbor; page always renders Yggdrasil and shows an Arbor banner (`The Hall records standing, and Arbor does not rank`) with a `Switch to Yggdrasil` CTA. |
| **Share plaque** (`Share.dc.html`) | `tree-owned` | `omitted` | Fullscreen 1200×630 plaque modal (`data-world="ygg"` fixed), `"Are you @handle?"` confirmation, README badge snippet, PNG/SVG export. Opened from Yggdrasil plaques only. |
| **Docs** (`Docs.dc.html`) | `shared` | `shared` | Ordered 5-step start path, topic index, `Builder` / `Developer` mode toggle, article + TOC. Adapts Layer 2 tokens only; CLI/contribution semantics stay shared. |
| **The Observatory** (`Observatory.dc.html`) | `shared` | `shared` | Rotating 3-aperture SVG dome, room window, Quiet/Off presence control (`milim.riv` poster, Lucy v5 Zero), and central Diamond Seal keystone (whose metal palette adapts per world: warm gold for Yggdrasil, cooler green-teal for Arbor). |
| **Reports & Trending** (`Reports.dc.html`) | `shared` | `shared` | Shared editorial list grammar for Meta reports, Weekly template, and Trending rolling-window loading state. Adapts Layer 2 display voice per world. |
| **Changelog** (`Changelog.dc.html`) | `shared` | `shared` | Full timeline (`5,306` events in 17 Nov 2026 snapshot, `BLOBS.md`) with month/day grouping, family chips, search, month jump, report markers, Markdown copy/download. |
| **About** (`About.dc.html`) | `shared` | `shared` | Founder story plates I–VI carried over verbatim; adapts Layer 2 tokens/display voice only. |
| **Badges (states only)** (`States.dc.html`) | `tree-owned` (standing-gated) | `omitted` | Prototype covers utility/redaction states only: 1★ cutover rule (`Badges start at 2★`, `States.dc.html` L84) and reuse of A2 stage backdrop (`#1326`, `#1817`). |
| **Utility states** (`States.dc.html`) | `shared` | `shared` + `tree-owned` unknown | Shared skeleton loading, empty search, 404, dated bundled-snapshot fallback (`17 Nov 2026`), and `.wip` interim banner (`#1736`). Arbor adds dotted `.unknown` states (`not measured`, `no receipt`, `not evaluated`). |

### Why Arbor Omits Yggdrasil Standing Surfaces

Per `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §1–3, `founder/ENDGAME.md` §11, and `founder/ARBOR-DESIGN.md` §5, §16 (INV-2), and §17:

- **No green prestige clones:** Hall of Heroes, Leaderboard, Ascension Overdrive, Review assay, Evidence metals (at homepage prominence), and Trust Ledger all measure or celebrate **earned standing, stars, Trust Magnitude, and rank ceremonies**. Arbor does not rank capabilities and holds no star ladder.
- **No fabricated equivalents:** Until observed pairs and interpreted benchmark receipts exist (both `0` in the 17 Nov 2026 snapshot), Arbor omits ranking surfaces rather than inventing behavioral leaderboards or fake prestige stages, foregrounding declared relations, pinned behavioral hashes, runtime weather, and explicit `not measured` states instead.

---

## 5. Fallback per Tree

Per `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §5, `founder/ENDGAME - SCHEMA.md` §12a, and `prototype/project/States.dc.html`:

### Yggdrasil IV (`fallbackRef: yggdrasil-poster`)

- **Non-WebGL / canvas-unavailable / static scene:** Render `docs/assets/world-tree/yggdrasil-backdrop-941.webp` (or `yggdrasil-backdrop-480.webp` on small viewports) as the hero/scene poster (`Scene.dc.html` `.scene-backdrop`) **while retaining live fetched registry counts whenever live JSON fetches succeed**; use static bundled snapshot counts (`317` generic capabilities, `436` named skills on `17 Nov 2026` fixture, `Home.dc.html`) **only when live registry fetches also fail**, accompanied by the explicit dated fallback disclosure (`States.dc.html` L64–66).
- **Reduced motion (`prefers-reduced-motion: reduce`):** `Scene.dc.html` and `Explorer3D.dc.html` halt idle motion and render on user input only (`Brief.dc.html`); CSS entrances and transitions collapse (`atlas.css` L358–360); `Observatory.dc.html` holds the keystone still.
- **Live registry fetch failure:** Display the explicit error-with-fallback banner (`States.dc.html` L64–66) naming the bundled snapshot date (`17 Nov 2026`), a retry action, and CLI guidance (`gaia pull`).
- **Missing challenge or TM-history data:** Challenge projection (`gaia-challenge-projection/v1`) discloses `unavailable` / `0 subjects` (`Evidence.dc.html` L173, `Dossier.dc.html` L139); contributor TM history (`Contributors.dc.html` L103–104) stays an empty dotted chart until snapshots exist (`#1194`).

### Arbor I (`fallbackRef: arbor-instrument-plate`)

- **Non-WebGL / canvas-unavailable / static scene:** Render the stamped A1 Arbor reference plate (`st-redesign-a1-arbor-plate`, or `st-redesign-a1-arbor-plate-hell` for Hell, once approved) — or fall back to the schematic instrument frame (`.hero-frame` corner brackets in `Home.dc.html`, `.vitrine.arbor` schematic SVG in `Dossier.dc.html`) before A1 approval on `main` — **while retaining live fetched Arbor counts whenever live JSON fetches succeed**; reserve static unavailable/unmeasured disclosures strictly for unavailable data, and never print fixture counts (`22` pinned subjects, `3` declared relations, `0` observed pairs, `0` Hell-Heaven stamps) or `0` to mask missing Arbor sources.
- **Reduced motion (`prefers-reduced-motion: reduce`):** All Arbor runtime weather transitions collapse to a single 150 ms crossfade (`Home.dc.html` L585, `Weather.dc.html` L85); `Ultra` entry burst lines and animated wakes are suppressed (`Scene.dc.html` L799).
- **Prototype / unloaded projection disclosure:** Surfaces using fixture node coordinates display an explicit interim notice (`Home.dc.html` L171 `proto-tag`, `States.dc.html` L83 `.wip` banner referencing `#1736`) so prototype topology is never mistaken for canonical Arbor positions (`ARBOR-DESIGN.md` INV-11).
- **Missing behavioral observations / unpinned subjects:** Every missing observation, receipt, or stamp renders with the dotted `.unknown` indicator (`not measured`, `no receipt`, `not evaluated` in `States.dc.html` L71–78; `Not pinned in Arbor yet` in `Dossier.dc.html` L254–260). **Unknown is never hatched (hachure belongs to Yggdrasil challenges), never `0` as a stand-in for missing data, and never `safe`.**

---

## 6. Open Questions and Non-Ratified Items

These items remain open in the canon and prototype (`design-docs-agy.md`, `GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §9, `NavCompare.dc.html`):

1. **Experience Manifest schema ratification:** Exact YAML keys, module IDs, and validator rules for Website Experience Manifests are illustrative only until ratified alongside `#2464`.
2. **Canonical `/tree/yggdrasil` and `/tree/arbor` routes:** Proposed deep-link routes (`/tree/yggdrasil`, `/tree/arbor`, and optional `arbor.gaiaskilltree.com` subdomain) are not yet ratified or deployed; `NavCompare.dc.html` notes `?tree=arbor` as the interim deep link until routing is decided.
3. **Arbor projection adapter vs. fixture:** Production Arbor node positions and the `ArborProjection` adapter (`ARBOR-DESIGN.md` §15, `#1736`) are not yet landed; `Scene.dc.html` uses a deterministic 5-plane fixture layout.
4. **Experience Manifest loader architecture:** Whether the static site (`docs/`) loads Experience Manifests via narrow modular JS extraction (`GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §7) or build-time generation, and how `docs/js/mounts.js` (Guard D) registers new `Tree Explorer` and `Observatory` routes, remains for the post-review wiring handoff.
5. **Upstream deferred data contracts:** Challenge projection (`gaia-challenge-projection/v1`), Hell-Heaven index & benchmark receipts (`#2462`, `#2464`, `#1508`), TM history snapshots (`#1194`), Blender gold-canon & geometry anchors (`#2463`, A1), and Hell-Heaven stamp artwork remain deferred and must not be fabricated by manifest bindings.
