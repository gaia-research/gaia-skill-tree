# Surface: Tree Explorer (`Explore`)

**Prototype boards:** `founder/handovers/2026-11-20-skill-tree-redesign/prototype/project/Atlas.dc.html`, `Scene.dc.html` (with shell in `Main.dc.html` and interim/unknown patterns in `States.dc.html`)
**Live routes today:** `/?tree=1`, `/?field=1` (`?hud=1` alias)
**Related issues:** `#1736`, `#2463`, `#652` (plus `#2480` via the `Explore in 3D` trigger)
**Status:** Design-intent specification for the approved **20 Nov 2026** prototype (`17 Nov 2026` data snapshot). **Docs only; no production wiring is authorized here.**

> **Naming boundary:** `Atlas.dc.html`, `atlas.css`, and `.atlas` are internal prototype file and CSS identifiers only. Visitor-facing copy calls this surface **Tree Explorer** and its primary navigation label **Explore** (`CONTEXT.md`, `founder/website-design/README.md`).

---

## 1. Purpose

Visitors come to **Tree Explorer** to inspect the capability graph spatially and read a selected capability or named skill without leaving the tree context. They leave with structural and standing context in Yggdrasil (effective rank, Trust Magnitude meter, evidence count, Origin status, or a jump into **Explore in 3D** or a skill's Dossier) or behavioral context in Arbor (pinned status, declared relations, runtime weather response, and explicit unmeasured lens states).

---

## 2. Today

- **Live entrypoints (`docs/index.html`, `docs/js/site-nav.js`, `docs/js/site-footer.js`):**
  - `/?tree=1` opens the Skill Tree dialog owned by `docs/js/skill-explorer.js` (`openTreeDialog` at L3303, triggered by `site-nav.js` L172 / L284).
  - `/?field=1` (and compatibility alias `?hud=1` in `docs/js/hud-toggle.js` L2–4) opens the interactive 3D World Tree explorer rendered by `docs/js/skill-graph.js` and `docs/js/world-tree-layout.js`. `docs/js/site-footer.js` L63 also links `Skill Graph` to `index.html?field=1`.
- **What is dated (`Brief.dc.html` L79, `NavCompare.dc.html` L89):**
  - Two separate navigation triggers open two disconnected modes (`?tree=1` dialog vs. deprecated `?field=1` field mode).
  - There is no unified split workbench pairing a searchable list rail, a central interactive canvas, density controls, and a structured inspector for both named skills and starless generic capabilities.
  - There is no Arbor projection, no Tree lens switch, and no runtime weather control.
- **Load-bearing live invariant (`docs/agents/frontend-known-issues.md` L25):**
  - In `docs/js/skill-graph.js`, module-level bootstrap selectors on `_graphCloseOverlay` (`L3549–3757`, e.g., `.querySelector('[data-graph-fullscreen-close]')`) must always be null-checked before wiring event listeners. An unguarded null `.addEventListener` aborts the IIFE and drops the canvas back to embedded `FALLBACK_SKILLS` (~18 legacy nodes, `skill-graph.js` L248) instead of fetching `docs/graph/gaia.json`.

---

## 3. Approved design

Composed inside the shared `.atlas` shell (`../DESIGN-SYSTEM.md`) below the `64px` `.nav` header (`Main.dc.html` L35–73). **Prototype-to-canon discrepancy (`docs/agents/fixed-nav-clearance.md`):** Relying on nested `.ax-top` `padding-block: 2rem 1.25rem` behind a sticky header without guaranteed top clearance on the outermost body-child container violates `docs/agents/fixed-nav-clearance.md` (which forbids `padding-top: 0` on the outermost body-child container and clearance only on a nested child, and requires `5rem` mobile / `6rem` thin-strip or `8rem` full-shell desktop clearance directly on that outermost container). **Production requirement:** Production wiring under the `position: fixed` site nav must apply `5rem` mobile / `8rem` desktop full-shell top clearance directly on the outermost body-child container:

1. **Header bar (`.ax-top`, shared shell + Tree-owned controls):**
   - Left: `.plate` register (`Plate II · Tree Explorer · 317 capabilities · 436 named` in Yggdrasil; `Instrument · Arbor I · prototype topology` in Arbor, 17 Nov 2026 snapshot) above `.h1` (`Tree Explorer` / `The Arbor instrument`).
   - Right control row:
     - **Arbor-only `.wx` runtime weather group** (`Clear`, `Heaven`, `Hell`, `Ultra`, `Atlas.dc.html` L50–57).
     - **Shared `.seg` Detail density control** (`Far`, `Mid`, `Near`, `Atlas.dc.html` L58–62), matching `ARBOR-DESIGN.md` §13 (`FAR` silhouette, `MID` primary relationships, `NEAR` detailed labels).
     - **Yggdrasil-only `Explore in 3D` `.btn-solid` trigger** (`has3d: !arb`, `Atlas.dc.html` L63), opening the fullscreen 3D explorer documented in [`../EXPLORER-3D.md`](../EXPLORER-3D.md).
2. **Three-column workbench (`.ax`, `280px minmax(0, 1fr) 360px`, `min-height: 760px`):**
   - **Left search & selection rail (`.ax-rail`, shared grammar / Tree-filtered pool):** `.field` search input (`Filter 4★ and 5★ skills` in Yggdrasil; `Filter 22 pinned subjects` in Arbor) and scrollable `.ax-list` of `min-height: 44px` buttons (`aria-current="true"` on active selection).
   - **Central `Scene.dc.html` stage (`.ax-stage`, Tree-owned projection):** Full-height (`760px`) interactive `<canvas>` (`mode="explore"`, `align="center"`, drag to orbit, scroll to zoom, hover tooltip `.scene-tip`, arrow-key selection) with `.ax-legend` overlay (world-specific `.legend` + interaction hint). Under `Ultra` weather, `.ax-stage[data-wx="ultra"]::after` renders the `1px` gold border and `inset 0 0 90px` gold glow (`Atlas.dc.html` L29).
   - **Right inspector (`.ax-insp`, `background: var(--ground-2)`, `aria-live="polite"`):** Switches cleanly between two states:
     - **Named skill / Arbor subject (`inspNamed`):** Displays `.hud` kind (`Named skill` or `Arbor subject`), `.d-family` headline (`/slug` in Yggdrasil; `contributor/slug` ID in Arbor), title, Honor Red `@handle`, world-specific metrics (see §5), summary, `Open dossier` `.btn-solid`, and cross-lens `.btn-ghost` (`See its behavior` / `See its standing`).
     - **Starless generic capability (`inspGeneric`, shared across Trees):** Displays `Generic capability` `.hud` label, `.h3.starless` italic muted name (never taking rank color), `<dl class="dl">` (`Type` `○ Basic` or `◇ Fusion`, `Effective rank` derived from named children or `No named implementation yet`, `Prerequisites` count, `Depth`), explanatory note, and `See named implementations` `.btn-ghost` routing to Skills (`Atlas.dc.html` L142–155).

---

## 4. Data

- **Yggdrasil graph & named records (`/_blob/c71612db03dd0c08b5c962bfeb5fd65b`, `/_blob/b5829cd5ed954bed364b2ca99692d4dd`):** Built from the **17 Nov 2026** snapshot by `prototype/tools/fixtures_v2.py` over `docs/graph/gaia.json` (`317` generic capabilities, `501` prerequisite links) and `docs/graph/named/index.json` + `docs/api/v1/*.json` (`436` named skills in `d.counts.named`). Note: live `docs/graph/gaia.json` has since advanced past the 17 Nov 2026 prototype snapshot.
- **Arbor projection & relations (`/_blob/c71612db03dd0c08b5c962bfeb5fd65b`):** Sourced from `docs/graph/arbor/` on the **17 Nov 2026** snapshot (`22` pinned runtime subjects in `docs/graph/arbor/runtime/`, `3` expert-declared relations in `docs/graph/arbor/edges.json`, `0` observed pairs, `0` Hell-Heaven stamps). Node 3D positions in `Scene.dc.html` (`buildModel`, L146–333) are deterministic prototype fixture coordinates on 5 depth planes, not canonical Arbor coordinates.
- **Missing or empty states:** Search misses display `"No skill matches. Try a contributor handle or a capability."` (`Atlas.dc.html` L78). Unmeasured Arbor lenses render `.unknown` (`no accepted record`, `not measured`, never `0` and never hatched). Live fetch failures fall back to the dated `17 Nov 2026` snapshot banner (`States.dc.html` L63–69).

---

## 5. Yggdrasil and Arbor

Per `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §3 and `../EXPERIENCE-MANIFESTS.md` §4B, Tree Explorer is `tree-owned` in Yggdrasil and `replaced` in Arbor:

| Aspect | Yggdrasil IV (default) | Arbor I (`[data-world="arbor"]`) |
|---|---|---|
| **Scene geometry (`Scene.dc.html`)** | Organic curved DAG: `Basic` roots grouped by cluster, `Fusion` crown by depth, 9 twisted trunk strands, Bezier root fibers, structural branches, quiet `graft` arcs (hidden at `Far`). | 5-plane angular circuit tree (`PLANES = [-0.5, -0.25, 0, 0.25, 0.5]`), `45°` trunk jogs and branch turns, junction diamonds, ground-plane root traces, corner plane brackets (hidden at `Far`). |
| **Header & controls** | `Plate II`, `Detail density` `.seg`, **`Explore in 3D`** CTA (`../EXPLORER-3D.md`). No weather bar. | `Instrument · Arbor I · prototype topology`, `Detail density` `.seg`, **`.wx` runtime weather** (`Clear` / `Heaven` / `Hell` / `Ultra`). **`Explore in 3D` is omitted.** |
| **Stage legend (`.ax-legend`)** | Rank dots (`0–1★`, `Named`, `Evolved`, `Extra`, `Unique` in `--rank-4-unique-ink`, `Ultimate`) + `○ roots are Basic, the crown is Fusion`. | Node vocabulary (`○ □ ◇ capability, fixture position`, `◉ ringed terminal`, `● pinned subject`, `◆ trunk junction`, `◎ selected`) + non-colour stroke glyphs (`duplicates`, `unlocks`, `recovers`). |
| **Left rail pool** | `4★` and `5★` named skills (`Four and five stars`). | `22` pinned runtime subjects (`Pinned subjects`, 17 Nov 2026), tagged with declared relation counts. |
| **Named inspector (`.ax-insp`)** | `.rk` rank chip, `.metal` grade, logarithmic `0–500` `.meter` (`C 20` `48.2%`, `B 50` `62.9%`, `A 100` `74.3%`, `S 250` `88.8%`), `Capability` (`.starless`), `Evidence` rows, `Origin` status. | **No stars, no `.rk`, no `.metal`, no `.meter`, no Origin.** Renders `.lens-row` readouts: `Pinned subject` (`yes` / `not pinned`), `Claims lens` (`.unknown` `no accepted record`), `Hell-Heaven lens` (`.unknown` `not measured`), `Declared relations` count, and `"No stars, no rank: Arbor does not rank"`. |
| **Lens switch (`setWorld`)** | Preserves `skill` and `focus`; animates a `1750 ms` topology morph (`Scene.dc.html` L485) with full-screen `.sweep` light band (`Main.dc.html` L138–139). | Resets local weather to `none` when leaving Arbor (`Atlas.dc.html` L242). |

---

## 6. Phone

At `390 px` (`Atlas.dc.html` L39–40, `atlas.css` L430):
- **`<= 1100 px`:** `.ax` drops `.ax-rail` (`display: none`) and narrows to `minmax(0, 1fr) 320px`.
- **`<= 760 px`:** `.ax` stacks to one column (`minmax(0, 1fr)`); `.ax-stage .scene` reduces height from `760px` to `460px`; `.ax-legend` switches from absolute overlay to `position: static` below the canvas; `.ax-insp` moves below the legend with `border-left: 0; border-top: 1px solid var(--line)`.
- **`<= 560 px`:** `.plate .pl-rule` hides; header controls wrap cleanly via `.wrapx`.

---

## 7. Accessibility and motion

Shared rules live in `MOTION-AND-ACCESS.md` (planned `#2484` deliverable, `../README.md` §4) and `../DESIGN-SYSTEM.md` §6–7. Surface-specific controls:
- **Canvas & keyboard:** `Scene.dc.html` `<canvas>` carries `tabindex="0"`, `role="img"`, and a world-specific `aria-label` (`317 generic capabilities` in Yggdrasil vs. `22 pinned runtime subjects and 3 declared relations` in Arbor, 17 Nov 2026). `ArrowLeft`/`ArrowRight` cycles selection across `4★–5★` capabilities (Yggdrasil) or pinned subjects (Arbor).
- **Live regions & touch targets:** `.ax-insp` sets `aria-live="polite"`; `.wx-live` announces weather transitions (`Runtime weather: Clear|Heaven|Hell|Ultra`); `.ax-list button` and `.btn` maintain `min-height: 44px`.
- **Non-colour differentiation (`ARBOR-DESIGN.md` INV-4):** `duplicates` (double line), `unlocks` (open chevrons), and `recovers` (dotted stroke) remain distinguishable in monochrome and under `Hell` paper inversion.
- **Reduced motion (`prefers-reduced-motion: reduce`):** `Scene.dc.html` halts idle camera sway, draws Arbor growth immediately (`growF = 1`), skips the `1750 ms` morph (`1 ms` snap), and suppresses `Ultra` entry burst lines. `.wxfx` weather transitions collapse to a single `150 ms` crossfade (`Atlas.dc.html` L188).

---

## 8. Entrypoints

Per `docs/agents/design-entrypoints.md`:
- **Main nav (`docs/js/site-nav.js`, `Main.dc.html` L42):** `Explore` is the first primary navigation item, replacing the two separate live buttons (`Skill Tree` and `Skill Graph`, `NavCompare.dc.html` L89). Mobile `.sheet` lists `Explore the tree` (`Main.dc.html` L121).
- **Footer (`docs/js/site-footer.js`):** Kept substantially unchanged; existing `Skill Graph` (`?field=1`) footer link consolidates to Tree Explorer at wiring time.
- **Homepage (`docs/index.html`, `Home.dc.html`):** Linked from the Yggdrasil hero (`Explore the tree`) and Arbor hero (`Open the instrument`), alongside `Explore in 3D` in Yggdrasil.
- **`docs/js/mounts.js` (`window.GAIA_MOUNTS`, Guard D):** If Tree Explorer ships under a new `docs/<section>/` mount rather than root query routing, that segment must be added to `window.GAIA_MOUNTS` (`NavCompare.dc.html` L97).
- **Cross-links & cache-busting:** Bidirectional links with `Skills` (`See named implementations`), `Dossier` (`Open dossier` and mini scenes), and `Explore in 3D` (`../EXPLORER-3D.md`). Any new HTML entrypoint must register in `build_html_cache_busting()` in `scripts/build_docs.py`.

---

## 9. Bridge and deferred states

Per `docs/agents/deferred-surface-convention.md`:
- **Arbor prototype topology (`#1736`):** Until the canonical `ArborProjection` adapter lands (`ARBOR-DESIGN.md` §15, INV-11), Arbor renders deterministic 5-plane fixture coordinates in `Scene.dc.html` (`L33, L150–151`). The shipping surface must carry a `.wip` interim disclosure (`States.dc.html` L83: `"This page shows the Arbor projection with prototype topology. The data contract is fixed; node placement changes when the projection lands. Tracked in issue 1736."`).
- **Blender gold-canon & Three.js anchor contract (`#2463`):** Production WebGL/Three.js port (`Brief.dc.html` L79, L112) waits on the `#2463` anchor contract (`EXPERIENCE-MANIFESTS.md` §2–3).
- **Unmeasured behavioral lenses:** `Claims lens` (`no accepted record`) and `Hell-Heaven lens` (`not measured`) remain `.unknown` until benchmark receipts and governed interpretations exist (`#2462`, `#2464`).

---

## 10. Assets

- **`A1` (`st-redesign-a1-arbor-plate`, `Handoff.dc.html` L47–58):** Arbor still render (Clear and Hell variants) delivered as candidate on `gaia-research` PR `#338` with Terra PASS (preview stamp pending); Blender canon & glTF trace geometry (`#2463`) queued in `P1-MOTION` after `P1-WEB` (`ASSET-REGISTER.md`, planned `#2484` deliverable).
- **Reused approved art:** `docs/assets/world-tree/yggdrasil-backdrop-941.webp` (`/_blob/6a2d8698de517f2560e94464141478fb`) is loaded by `Scene.dc.html` in `hero` mode only; `explore` mode renders the live interactive canvas directly.

---

## 11. Open questions

1. **Canonical routing:** Whether Tree Explorer lives at `/explore/`, `/?tree=arbor`, or ratified `/tree/yggdrasil` and `/tree/arbor` routes (`NavCompare.dc.html` L97, `EXPERIENCE-MANIFESTS.md` §6).
2. **Three.js port & `#2463` anchor contract:** Exact timeline and bundle budget for porting `Scene.dc.html` to Three.js against the Blender canon (`Brief.dc.html` L79, L112).
3. **Canonical Arbor projection (`#1736`):** Final node placement rules replacing the 5-plane deterministic fixture in `Scene.dc.html`.
4. **Real-GPU `Ultra` frame rate:** Software rendering measured `39–50 fps` during 1440px `Ultra` entry (`Brief.dc.html` L183); real-GPU verification remains open (`../README.md` §6).

---

## 12. Acceptance

- **Fixed-nav clearance & live data (`1440 px` & `390 px`):** Outermost body-child container enforces `docs/agents/fixed-nav-clearance.md` (`>= 5rem` mobile, `>= 8rem` desktop full-shell, no `padding-top: 0` violation, zero fixed-nav overlap); graph and projection views read live `docs/graph/gaia.json`, `docs/graph/named/index.json`, and `docs/graph/arbor/*` JSON sources with explicit loading, empty-filter, unmeasured (`.unknown` `no accepted record` / `not measured`, never `0` or hatched), and unavailable-source fallback states (treating `17 Nov 2026` counts strictly as prototype fixture baselines).
- **1440 px · Yggdrasil:** 3-column `.ax` workbench renders search rail (`4★`/`5★` pool), organic DAG `Scene`, rank-coloured legend, `Far`/`Mid`/`Near` `.seg`, `Explore in 3D` trigger (`../EXPLORER-3D.md`), TM log `.meter` (`48.2%`/`62.9%`/`74.3%`/`88.8%` notches), and starless `.starless` italic muted generic inspector.
- **1440 px · Arbor:** 5-plane `45°` circuit tree renders with `.wip` interim disclosure (`#1736`), behavioral legend (non-colour edge glyphs), `.wx` weather (`Clear`/`Heaven`/`Hell`/`Ultra` + `.wxfx` transition), and inspector showing pinned status, `.unknown` lenses, declared relations, and zero stars/medallions/`Explore in 3D`.
- **390 px (both Trees):** `.ax-rail` hides below `1100 px`; `.ax` stacks cleanly at `<= 760 px` with `460px` canvas, static legend, and bottom inspector; zero horizontal overflow.
- **Cross-lens & accessibility:** Toggling `.lens` preserves `skill` and `focus`; `ArrowLeft`/`ArrowRight` moves canvas selection; `prefers-reduced-motion: reduce` collapses morphs, idle sway, and weather cuts (`150 ms` fade); `skill-graph.js` bootstrap null-checks remain intact (`docs/agents/frontend-known-issues.md` L25).
