# Yggdrasil in 3D (`Explore in 3D`)

**Issue:** [#2484](https://github.com/gaia-research/gaia-skill-tree/issues/2484) (umbrella [#2527](https://github.com/gaia-research/gaia-skill-tree/issues/2527), epic [#2481](https://github.com/gaia-research/gaia-skill-tree/issues/2481))
**Branch:** `docs/website-design-intent`
**Status:** Design-intent specification for the approved **20 Nov 2026** redesign prototype (`founder/handovers/2026-11-20-skill-tree-redesign/prototype/`). **Describes and aligns; does not decide. No production wiring is authorized here.**
**Data snapshot:** **17 Nov 2026** (`prototype/BLOBS.md`, `prototype/tools/export.cjs`, `prototype/tools/augment.cjs`).

> **Internal naming note:** `Atlas.dc.html`, `atlas.css`, and `.atlas` are internal prototype identifiers only. Never use `"Atlas"` or `"Living Atlas"` as a product or page name in visitor-facing copy; the public explorer is **Tree Explorer** (`Explore`), and its 3D fullscreen mode is **Explore in 3D** / **Yggdrasil in 3D**.

---

## 1. Scope & Snapshot

Built from `prototype/project/Explorer3D.dc.html`, `prototype/project/Explorer3DHero.dc.html` (review alternative), `prototype/project/Brief.dc.html` (§ "Yggdrasil in 3D"), and the live field pose computed by `docs/js/world-tree-layout.js` (`prototype/tools/export.cjs` + `augment.cjs`, serialized to `/_blob/c5e5787bf089816408111cba8e7fbef7`).

- **17 Nov 2026 snapshot counts:** **317** generic capabilities (`D.counts.skills`), **501** prerequisite links (`D.counts.links`, split into `160` trunk-and-bough structural routes and `341` other prerequisite strands), **31** Uniques (`D.counts.unique`, seated on **24** boughs), and **42** Origin holders packed into an `8`-column avatar sprite sheet (`/_blob/759fe54d3c8d6fc4b0f4b817c52cd7f9`, `64 px` cells, `6` rows).
- **Entrypoints (Yggdrasil only):**
  - **Homepage (`Home.dc.html` L168, L696; [`./surfaces/home.md`](./surfaces/home.md)):** top-right `.tree-cta` (`Explore in 3D`, visible only when `isYgg === true`; enabled on phones as well as desktop).
  - **Tree Explorer (`Atlas.dc.html` L63, L267; [`./surfaces/tree-explorer.md`](./surfaces/tree-explorer.md)):** header `.btn-solid` (`Explore in 3D`, rendered only when `has3d: !arb`).
  - **Omitted in Arbor:** Arbor I omits `Explore in 3D` ([`./EXPERIENCE-MANIFESTS.md`](./EXPERIENCE-MANIFESTS.md) §4B); depth in Arbor lives in the 5-plane `Scene.dc.html` workbench.
- **Host container (`.x3`):** Runs either as a fullscreen modal dialog (`role="dialog"`, `aria-modal="true"`, `aria-label="Yggdrasil in 3D"`, locking `document.documentElement.style.overflow = 'hidden'` in `Main.dc.html` L217–219) or inline (`data-inline="true"`, `role="region"` for standalone board review).

---

## 2. Live Layout & Curved Wood

Per the **20 Nov 2026** founder ruling (`DESIGN.md` § Website redesign: founder rulings of 20 Nov 2026, `Brief.dc.html` L154, L178), `Explorer3D.dc.html` keeps the live site's `docs/js/world-tree-layout.js` field-pose positions and effective-rank colors, and replaces the live explorer's long routed rails with curved wood matching the hero shape's wood grammar (`liveWood`, `Explorer3D.dc.html` L536–569):

| Element | Prototype rule (`Explorer3D.dc.html` L504–569, `LIVE_WOOD`) | Visual treatment |
|---|---|---|
| **Twisted trunk** (`k: 0`) | 9 helical strands (`s = 0..8`, 17 points each) spanning the layout's axis waypoints (`M.trunk[0]` to `Math.min(M.trunk[1], 150)`), **stopping at bough height**; higher attachments grow from its top. | Warm gold (`227,182,98`), alpha `0.42`, `1.2 px`. |
| **Root fibres** (`k: 1`) | One cubic Bezier (`bez3`) from the trunk base (`y0 - 6`) to every `Basic` node (`!M.ty[i]`). | Colored by node rank (`RGB[ci]`), alpha `0.24`, `0.85 px`. |
| **Fusion branches** (`k: 2`) | Each `Fusion` (`M.ty[i] === 1`) grows via `bez3` from its structural parent (`M.sPar[i]`) if that parent is a non-hung Fusion, or from the trunk at the height where its route meets the trunk (`M.sEntry[i]`, clamped between `y0` and `min(y1, B[1] - 8)`). **Long routed loops are retired.** | Colored by target rank (`RGB[ci]`), alpha `0.36`, `1.05 px` (`×1.3` for `ci >= 4`). |
| **Other prerequisites** (`k: 3`) | Every non-structural prerequisite (`!M.ek[e]`) is drawn as a quiet strand (`bez3` with radial control points at `0.4×` endpoints) bowing through the heartwood. | Colored by target rank, alpha `0.12`, `0.75 px`. |
| **Dashed lineage flow** | When a skill is selected (`s.sel >= 0`), `drawEdges` (`L1124–1136`) traces every true prerequisite edge within `lineageOf(M, s.sel)` as a quadratic arc (`arcPath`) from prerequisite to unlock (`D.routes` reversed to source→target at load). | `setLineDash([7, 9])`, `1.6 px`, `INK[et]` at `0.82` alpha, flowing forward (`lineDashOffset = -t * 24`; static `0` under reduced motion). |

---

## 3. Nodes & Rank Treatments

- **Round nodes everywhere (`DESIGN.md` amendment, `Explorer3D.dc.html` L620–628, [`./DESIGN-SYSTEM.md`](./DESIGN-SYSTEM.md) §2.2):** Every node in the tree canvas is drawn round (`coreSprite`, `64 px` offscreen radial sphere). **Fusion nodes (`M.sc[i] === 1`) carry a fine inner ring** (`rgba(12,8,4,.42)`, `3.2 px` stroke at `0.62 * h` radius inside the `64 px` sprite) instead of a diamond. The text glyphs `○` (Basic), `◇` (Fusion), `◆` (Suite), and `◉` (Unique) stay in chips, Lens rows, search results, hover tips, and the inspector.
- **Unawakened 0★ ring (`L1067`):** `0★` nodes without an Origin holder (`M.rk[i] === 0 && M.hd[i] < 0`) draw as a subtle hollow circle (`INK[0]`) rather than a filled orb.
- **Sized by rank with NO Unique floor (`L475`):** `rw[i] = (rank === 0 ? 2.5 : 2.3 * Math.exp(0.25 * rank)) * 0.92`. There is no larger radius floor for Uniques: **4★ Uniques match other 4★ skills** (unlike live `docs/js/skill-graph.js` L1856, which floored Uniques to rank 5).
- **Color by effective rank (`L435–436`):** 0–1★ slate (`148,163,184`), 2★ Named teal (`99,202,183`), 3★ Evolved violet (`167,139,250`), 4★ Suite Extra fuchsia (`232,121,249`), 5★ Suite Ultimate gold (`251,191,36`), 6★ Suite Apex gold (`251,191,36`), 4★ Unique amethyst (`124,58,237`), 5★ Unique Ultimate burnished copper (`--rank-5-unique` `#b26a3a`, `178,106,58`), 6★ Unique Impossible ember copper (`224,137,74`).

| Rank treatment | Condition | Sprite-stamped visual layers (`Explorer3D.dc.html` L637–704, L1244–1309) |
|---|---|---|
| **4★ Extra (Suite)** | `ci === 4 && M.sc[i] === 2` | Burning dwarf (`drawDwarf`): flickering violet-magenta `dwCorona`, `dwBody`, and wandering `ember` hot-spot driven by detuned sines. |
| **5★ Ultimate (Suite)** | `ci === 5` | Golden sun (`drawSun`): breathing `sunCorona`, `sunBody`, and two counter-rotating 8-flare `flares` layers. |
| **6★ Apex (Suite)** | `ci === 6` | Pulsar (`drawPulsar`): pulsing `pulsarCorona`, rotating 2-cone `beams`, 5 orbiting satellites, periodic `white` strobe (`pow(sin, 8)`), and `core[6]`. |
| **4★–6★ Unique** | `M.sc[i] === 3` | Toned-down black hole (`drawHole`): dimmed halo, spiral `arms`, orbiting `parts`, and event-horizon ring. Higher rank reads **calmer and denser**: 4★ (`spin: 1`, `8` particles, alpha `0.55`), 5★ (`spin: 0.78`, `6` particles, alpha `0.45`, `--rank-5-unique`), 6★ (`spin: 0.6`, `4` particles, alpha `0.32`). |

---

## 4. Uniques as Fruit & Issue `#2480`

On the **17 Nov 2026** snapshot, there are **31 Uniques** (up from three in earlier snapshots). Under the **20 Nov 2026** ruling, each Unique hangs as fruit on a thin curved stem (`drawStems`, `L1203–1222`) from a crown bough (`prototype/tools/augment.cjs` L71–125):

1. **Placement hierarchy (`augment.cjs` L83–90):**
   1. A prerequisite in the crown (`parents[u]` non-Unique in crown, highest rank/height first);
   2. Failing that, a crown skill that builds on it (`children[u]` non-Unique in crown);
   3. Failing that, a proven (`rank >= 2`) bough in the same cluster (deterministic hash order);
   4. Fallback: any proven (`rank >= 2`) crown bough.
2. **Bough cap (`<= 3`):** Each candidate pass picks the first bough with `(load[p] || 0) < 3`. This seats all **31 Uniques across 24 boughs** in both the `live` and `hero` shapes (17 Nov 2026 snapshot). A 60-iteration relaxation pass keeps fruit `>= 22` world units from other Uniques and `>= 11` from other skills (`augment.cjs` L108–119).
3. **5★ Unique copper:** 5★ Uniques use burnished copper (`--rank-5-unique` `#b26a3a`; `INK[8]` `208,124,72`) for halo, disk, photon ring, and inspector chip.
4. **Close-approach detail (LOD at `r >= 18 px`, `L1276–1293`, `L1047`, `L1084–1105`):** When a black hole projects to `18 px` radius or larger, `drawHole` switches to close-approach rendering:
   - Tilted (`tilt = 0.2`) lensed accretion disk (`S.disk`) clipped into back (`top`) and front (`bottom`) halves;
   - Brighter approaching left limb (`S.disk` horizontal gradient mask `1 → 0.7 → 0.32`) plus rotating `S.streak` (`lighter` composite);
   - Black event horizon (`r * 1.06`) and crisp photon ring (`r * 1.1` stroke + `S.lens` halo at `r * 1.93`);
   - Bent background starlight (`drawStars` hides stars inside `R * 1.15` and deflects stars within `R * 10` using Einstein radius `re = R * 2.5`).
5. **Inspector callout (`.x3-bh`):** Names the rank, notes that it climbed without a suite beneath it, and explicitly names the host bough (`Hanging from <bough name>` in `Where` and `.x3-bh` copy, `L1457`, `L1471`).
6. **Relationship to [#2480](https://github.com/gaia-research/gaia-skill-tree/issues/2480):** `Brief.dc.html` (L80, L158) records that live `docs/js/world-tree-layout.js` placed all 31 Uniques on six outside anchors—**17 of them stacked on one point**, leaving only six black holes visible or clickable (note current `world-tree-layout.js` L77 defines `OUTSIDE_ANCHOR_COUNT = 5`). The prototype resolves this at export/render time (`augment.cjs` fruit placement, plus a Review switch `"Outside ring"` golden-angle disc spread), while `#2480` tracks fixing `docs/js/world-tree-layout.js` upstream once the fruit vs. ring decision is ratified.

---

## 5. Navigation, Search, Lens, Inspector & Phone

### Camera Modes & Keyboard Shortcuts

| Control / Input | Orbit mode (default) | Fly mode |
|---|---|---|
| **Pointer drag** | Rotates around focus target (`tx, ty, tz`). | Looks around in place (rotates `yaw`/`pitch` while keeping eye fixed). |
| **Scroll / 2-finger pinch** | Zooms target distance `d` (`14`–`1900`). | Moves forward/backward along view vector. |
| **Selection / search / person** | Flies on **0.7–1.7 s** quartic ease (`min(1700, 700 + dist * 0.9)` ms), then orbits selection. | Same flight ease to target. |
| **WASD / QE / Shift / Arrows** | Moves camera target / zooms `d` (`W`/`S` when alone); arrows turn. | `W/A/S/D` fly horizontally/forward, `Q/E` down/up, `Shift` `2.6×` speed, arrows turn; disables slow turn (`auto`). |
| **Near-lens behavior** | Near-plane edge clipping at `NEAR = 6`. | Edges clip cleanly against camera (`NEAR = 6`); nodes fade near lens (`nf = clamp01((z - NEAR) / (NEAR * 4))`). |

- **Keyboard shortcuts (`onKeyDown`, `Explorer3D.dc.html` L1546–1577):** `/` focuses search; `R` resets selection and frames whole tree; `F` flies close to selected skill (`Approach the event horizon` for Uniques); `L` cycles labels (`Labels off` → `Ranked labels` → `All labels`); `Space` toggles slow turn (`0.055 rad/s` after `2600 ms` idle); `+`/`=` and `-` nudge closer/back; `` ` `` toggles the debug frame meter.
- **`Esc` cascade (`L1555–1563`):** Clears active search query (or blurs input) → clears skill/person selection → closes Lens bottom sheet on `< 760 px` → closes 3D dialog (`Leave 3D`).
- **Focus trap (`L1550–1554`):** In fullscreen modal mode (`!inline`), `Tab` / `Shift+Tab` wraps focus across visible `button, input, a[href], canvas[tabindex]` elements inside `.x3` (shared accessibility rules in [`./MOTION-AND-ACCESS.md`](./MOTION-AND-ACCESS.md)).

### HUD Panels, Search, Inspector & Phone

- **Altitude gauge (`.x3-alt`, `L376–383`, `L444–447`):** Vertical rail with 5 clickable height stops (**`Crown`**, **`Boughs`**, **`Heartwood`**, **`Collar`**, **`Roots`** in live shape; `Crown`, `Boughs`, `Trunk`, `Ground`, `Roots` in hero shape) and a live eye-altitude pointer (`.cam`). Hides when the inspector opens (`data-insp="true"`).
- **Combobox search (`.x3-search`, `L239–259`, `L905–921`, `L1440–1448`):** `role="combobox"` with `role="listbox"` (up to 8 results, arrow-key + `Enter` selection). Prefix `/` matches skill IDs only; `@` searches the 42 Origin holders with `28 px` avatar sprites; typing dims non-matching nodes in the 3D scene (`0.1` target alpha) in real time.
- **Lens panel (`.x3-lens`, `L271–300`, `L1425–1437`):** Open by default at `>= 1200 px` width. Displays:
  - *Rank:* shared `Awakened or unclaimed` (`0–1★`), `Named · 2★`, `Evolved · 3★`, then forks at 4★ into **`◆ Suite`** (`Extra`, `Ultimate`, `Apex`) and **`◉ Unique`** (`Unique`, `Unique Ult.`, `Impossible`) columns;
  - *Structure:* `○ Basic`, `◇ Fusion`, `◆ Suite`, `◉ Unique`;
  - *Links:* `Trunk and boughs` (`160`), `Other prerequisites` (`341`) on the 17 Nov 2026 snapshot.
  - Every row shows its count (`n`), previews on hover/focus (`hoverPreview`), toggles filter state on click (`aria-pressed`), disables zero-count rows (`aria-disabled="true"`), and resets via `Clear filters`.
- **Inspector (`.x3-insp`, `L302–374`, `L1450–1487`):**
  - *Skill view:* rank chip, skill name, `/id`, Origin holder card (`.x3-person`, `55 px` wreathed box over `40 px` sprite avatar — using the reused gold wreath in [`./DESIGN-SYSTEM.md`](./DESIGN-SYSTEM.md) §7 / [`./ASSET-REGISTER.md`](./ASSET-REGISTER.md) and naming co-holders when Origin is shared, as on **21 skills** in the 17 Nov 2026 snapshot — or dashed `.x3-vacant` seat when unclaimed/`< 2★`), `.x3-bh` bough callout for Uniques, summary, facts (`Structure`, `Where`, `Named skills`, `Lineage`), action buttons (`Fly to it` / `Approach the event horizon`, `Open dossier`, `Add to collection`), copyable install command (`gaia install <named>` or `gaia push`), and clickable `Needs` / `Unlocks` lists (up to 12 sorted by rank).
  - *Person view (`@person` or clicking Origin holder):* `Origin holder` chip, `90 px` wreathed box over `66 px` sprite avatar, `@handle`, count of Origin skills, lit tree nodes, clickable skill list, and `Frame all of them`.
- **Collection tray (`.x3-coll`, `L406–420`):** Appears bottom-left only once a `2★+` named skill is added (`coll.length > 0`). Lists added skills with per-item `Remove`, `Empty`, and `Copy install commands` (copies all `gaia install` lines at once).
- **Off-screen chevron (`drawSelection`, `L1385–1393`):** When the selected node lies off-screen or behind the camera (`cs.z[i] <= 0`), an edge chevron clamped inside the viewport margin points toward it alongside its label.
- **Phone (`@container x3 (max-width: 760px)`, `L206–224`, `Mobile.dc.html` L34):** Search wraps below the header row; `.x3-lens` and `.x3-insp` become `max-height: 58%` bottom sheets (`border-radius: 14px 14px 0 0`) while the tree shifts upward (`offYT = -H * 0.24`); `.x3-alt`, `.x3-meter`, `.x3-spread`, `.x3-dock .wide`, `.x3-dock .sep`, `.x3-review`, and `.x3-tools .wide` (`Orbit/Fly`, `Labels`, `GEXF`) hide; `.x3-dock` and `.x3-coll` hide while a sheet is open; double-tap (`< 320 ms`) flies to a node and two-finger pinch zooms.

---

## 6. Performance Budget & Technique

Designed to eliminate the live explorer's per-frame allocations (`docs/js/skill-graph.js`) and DOM churn (`Explorer3D.dc.html`, `Brief.dc.html` L160–166):

- **Paint once, stamp every frame (`buildSprites`, `L616–706`):** Node cores (plain and ringed Fusion), radial glows, 4★ dwarf (`dwCorona`, `dwBody`, `ember`), 5★ sun (`sunCorona`, `sunBody`, 8-flare `flares`), 6★ pulsar (`pulsarCorona`, `beams`, `white`), and 4★–6★ black-hole sprites (`halo`, `arms`, Doppler-masked `disk`, `streak`, `lens`) are pre-painted into small offscreen canvases at mount. The frame loop stamps them with `drawImage` only, eliminating ~1,000 `createRadialGradient` allocations per frame in the live explorer.
- **Project once and batch the wood (`drawWood`, `L1166–1202`):** Every wood polyline projects once per frame into reusable typed arrays (`this.wxy`, `this.wo`) and is grouped into `4 × 11 × 3` buckets (kind × color × 3 depth bands), drawing the entire tree in **at most 132 `stroke()` calls** in either shape.
- **Minimal DOM writes (`hud`, `drawLabels`, `L1321–1418`):** Panels re-render only on selection, search, or filter changes. Per frame, the canvas loop writes only **2 DOM transforms** (`tipEl` hover tip and `altEl` altitude marker; plus `.x3-meter` text every `500 ms` when debug is active). Live DOM neighbour cards are replaced by canvas-drawn labels with cached text widths (`labelW`) and collision checks capped at **90 labels** (`placed.length < 90`).
- **Adaptive resolution & loop lifecycle (`applyDpr`, `manageQuality`, `L746–747`, `L960–996`, `L1081–1082`):** Resolution scales across 3 tiers (`q2 = 2` full up to `2×`, `1` balanced up to `1.25×`, `0` lite at `0.75×`, capping at `1.25×` while moving), stepping down when `ivEma > 26 ms` and recovering when `ivEma < 18.5 ms && costEma < 7 ms` after `5000 ms`. The RAF loop pauses when the tab is hidden (`visibilitychange`) or offscreen (`IntersectionObserver`), and under `prefers-reduced-motion: reduce` halts idle animation and renders on user input only.
- **Measured comparison (`Brief.dc.html` L160):** **Measured in headless Chromium at `1440×900` with software rendering and no GPU — treat as comparison, not target:**
  - **Live explorer (`docs/js/skill-graph.js`):** **~16 fps**, worst frame **133 ms**.
  - **Rebuilt (`Explorer3D.dc.html`):** **~60 fps** steady; **46–47 fps** during a full-screen black-hole close approach.
  - **Curved wood draw cost (with concurrent renders on the machine):** **~2.3 ms/frame** (live shape) and **~1.9 ms/frame** (hero shape).

---

## 7. Debug Frame Meter & Hero Shape Alternative

- **Debug frame meter (`.x3-meter`, `L176`, `L423`, `L714`, `L1414–1417`, `L1576`):** Hidden by default; opened by pressing backtick (`` ` ``) or loading with `?debug=frames` (or `debug=true` prop). Reports `<costEma> ms draw · <fps> fps · <lite|balanced|full> · <dprEff>x`.
- **Hero shape (`Explorer3DHero.dc.html`, `shape="hero"`):** Networks Basic roots by cluster and Fusions up the crown by depth along their deepest prerequisite (`heroWood`, `L570–605`). Documented strictly as a **review alternative** switched via the dashed bottom-right `Review` box (`Shape: Live layout | Hero tree`, `Uniques: Fruit | Outside ring / By type`), **not the production direction** (the 20 Nov 2026 ruling keeps the live layout's positions and colors).

---

## 8. Open Questions

1. **Upstream Unique layout fix ([#2480](https://github.com/gaia-research/gaia-skill-tree/issues/2480)):** Confirm whether `docs/js/world-tree-layout.js` adopts fruit-under-bough placement or the spread outside ring, replacing the prototype's export/render-time `augment.cjs` fix.
2. **Three.js port & Blender anchor contract ([#2463](https://github.com/gaia-research/gaia-skill-tree/issues/2463)):** Migration plan and bundle budget for porting the 2D-canvas 3D renderer to Three.js against the `#2463` anchor contract (`Brief.dc.html` L79, L112).
3. **Real-GPU performance figures:** Measure `Explorer3D` frame rates and close-approach black-hole costs on real GPU hardware (desktop and phone), replacing the headless software-rendering comparison.
