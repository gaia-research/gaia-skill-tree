# Surface: Ascension Overdrive (`/#ascension`)

**Prototype board:** `founder/handovers/2026-11-20-skill-tree-redesign/prototype/project/Home.dc.html` (embedded locked capture)
**Live route today:** `/#ascension` (`docs/index.html` L931–1180)
**Related issue:** [#975](https://github.com/gaia-research/gaia-skill-tree/issues/975) (**LOCKED:** unchanged and framed)
**Data snapshot:** **17 Nov 2026** (`founder/handovers/2026-11-20-skill-tree-redesign/prototype/README.md`)

---

## 1. Purpose

Ascension Overdrive is the homepage ceremonial sequence explaining how a Named Skill climbs from `1★ Awakened` through `3★ Evolved` along the shared trunk and forks at `4★` into either the **Suite branch** (`4★ Extra` → `5★ Ultimate` → `6★ Apex`) or the **Unique branch** (`4★ Unique` → `5★ Unique Ultimate` → `6★ Unique Impossible`). Per founder direction (`design-docs-agy.md` L70, `Brief.dc.html` L55, L76), the live Ascension Overdrive section is **locked**: preserved unchanged in Yggdrasil IV and framed seamlessly inside the redesigned homepage.

## 2. Today

On the live site (`docs/index.html` L931–1180), Ascension Overdrive (`Ascension Cycle · Overdrive v4, Cosmic Y-Fork Edition`, Issue `#998`) renders as `<section id="ascension" class="aov" data-section="ascension" aria-labelledby="aov-title">`, styled by `docs/css/ascension-overdrive-v4.css` (`26,205` bytes) and animated by `docs/js/ascension-overdrive-v4.js` (`8,302` bytes). Legacy v2/v3 stylesheets and scripts (`docs/css/ascension-overdrive-v2.css`, `v3.css`, `docs/js/ascension-overdrive-v2.js`, `v3.js`) remain on disk as archival references while `docs/index.html` L39 and L1396 load `v4`.

Live `#ascension` renders an atmospheric backdrop plus eight sequential scenes driven bidirectionally by scroll progress (`docs/js/ascension-overdrive-v4.js` L4–7):

| Scene / Layer | Markup selector (`docs/index.html`) | Content & Behavior |
|---|---|---|
| Atmosphere | `.aov-atmosphere` (L932–943) | Parallax astrolabe substrate (`aov4-astrolabe-substrate.webp`) plus Suite (`aov3-haze-suite.webp`) and Unique (`aov3-haze-unique.webp`) haze layers (`data-aov-parallax`). |
| Opening | `data-aov-scene="opening"` (L945–951) | Eyebrow `The Ascension Cycle`, `h2#aov-title` `Ascension`, subtitle `Rank is earned. Branch is chosen.` |
| `1★` Awakened | `data-aov-scene="rank-1"` (L953–972) | `Act I · The trunk`, `aov4-rank-1-field.webp`, `c1` medallion, caption *"A real skill enters the tree. The first seal is set."* |
| `2★` Named | `data-aov-scene="rank-2"` (L974–993) | Reversed stage, `aov4-rank-2-field.webp`, `c2` medallion, caption *"Given an identity, a signet, and a place in the atlas."* |
| `3★` Evolved | `data-aov-scene="rank-3"` (L995–1014) | `aov4-rank-3-field.webp`, `c3` medallion, caption *"Reproducible, installable, and traceable to its source."* |
| The Y-Fork | `data-aov-scene="fork"` (L1016–1037) | `Act II · The fork` (`One trunk. Two branches.`), `aov4-y-fork.webp`, scroll-drawn SVG thread (`#aov4-fork-trunk`, `#aov4-fork-branch-suite`, `#aov4-fork-branch-unique`), explaining `suiteComponents` derivation and linking to `codex/trust-methodology.html#branches`. |
| `4★` Paired | `data-aov-scene="paired-4"` (L1039–1077) | Side-by-side `.aov-pair-grid` comparing `Extra` (`aov3-suite-plate-4-extra.webp`, `c4` medallion) vs. `Unique` (`d4` medallion). |
| `5★` Paired | `data-aov-scene="paired-5"` (L1079–1118) | Side-by-side `.aov-pair-grid` comparing `Ultimate` (`aov3-suite-plate-5-ultimate.webp`, `c5` medallion) vs. `Unique Ultimate` (`d5` medallion). |
| `6★` Terminal Gates | `data-aov-scene="paired-6"` (L1120–1179) | Side-by-side `Apex` (Suite, 6 predicates with `aov4-apex-seal-*` icons) and `Unique Impossible` (Unique, 5 provisional predicates with `◇ Provisional` tooltip). |

## 3. Approved design

**LOCKED — unchanged and framed.** The redesign does not rebuild, restyle, or re-author Ascension Overdrive (`Brief.dc.html` L55: *"Locked means locked. The Ascension Overdrive is embedded as a capture of the live section, unchanged."*).

In `Home.dc.html` (L468–483) and `atlas.css` (L426–434), the surface sits on the Yggdrasil homepage between `How a skill is reviewed` and `Evidence, graded like metal`:

- **Locked frame (`.locked`):** Full-width band framed by `border-block: 1px solid oklch(0.80 0.115 82 / .28)` over `background: oklch(0.14 0.01 60)` (matching the Overdrive's dark umber ground).
- **World ground harmony:** In `atlas.css` L45 and `System.dc.html`, Yggdrasil's warm obsidian `--ground` (`oklch(0.165 0.008 75)`) is specifically tuned to the Overdrive's dark umber (`oklch(0.14 0.01 60)`) so the locked live section belongs seamlessly to the page rather than reading as an embedded foreign site (`Brief.dc.html` L43, `../DESIGN-SYSTEM.md` §3).
- **Lock indicator (`.locked-tag`):** Top-centered pill (`oklch(0.12 0.008 70 / .92)`, `1px solid oklch(0.80 0.115 82 / .4)`, `--f-hud` `.6875rem`) with lock SVG icon reading: **`Ascension Overdrive · locked · live section, unchanged`**.
- **Collapsible capture window (`.locked-window`):** Renders a `<picture>` switching between the live desktop capture (`/_blob/ac2cc5993d8a4b999aefcac268fcfe49`, `1440×9493`) and phone capture (`/_blob/4ef143c437116175bb61ebf5456688ed` at `(max-width: 600px)`). Starts collapsed at `max-height: 880px` with a `180px` `.locked-fade` scrim (`oklch(0.14 0.01 60)`) and a `Show the full section` `.btn-ghost` button; expanding sets `max-height: none` and reveals `Collapse the section` (`Home.dc.html` L476–482, L695).
- **Production wiring meaning:** In production, `docs/index.html` retains the real interactive `#ascension` DOM, `docs/css/ascension-overdrive-v4.css`, and `docs/js/ascension-overdrive-v4.js` (not a static screenshot), framed seamlessly between the new Yggdrasil sections (`../EXPERIENCE-MANIFESTS.md` §2).

## 4. Data

Ascension Overdrive is a static rules and rank-ladder exposition; it does not fetch dynamic runtime JSON into `#ascension` itself. Its gate copy reflects Yggdrasil II/III specifications (`META.md`, `CONTEXT.md`, `docs/index.html` L1139–1175):

| Element / Gate | Content on Surface | Source / Status (17 Nov 2026 Snapshot) |
|---|---|---|
| Shared trunk (`1★–3★`) | `Awakened`, `Named`, `Evolved` | `META.md`, `CONTEXT.md` |
| Fork derivation | `suiteComponents` presence read-time split (`Suite` vs. `Unique`) | `docs/index.html` L1030, `codex/trust-methodology.html#branches` |
| Suite `Apex` Gate (`6★`) | `aGradedOriginsGte5`, `directNestedSuiteGte1`, `depth2OnlyReachableGte1`, `overallGradeS`, `sourceTenureDaysGte180AorS`, `apexPromotionPrSigned` | `docs/index.html` L1139–1146 (ratified G7 set) |
| `Unique Impossible` Gate (`6★`) | 5 predicates (`Apex` minus `directNestedSuiteGte1`) | `docs/index.html` L1164–1174 (`◇ Provisional`) |
| Registry context (`17 Nov 2026`) | `436` named skills total, `3` at `5★`, `0` at `6★ Apex` or `6★ Unique Impossible` | `docs/graph/named/index.json`, `docs/api/v1/leaderboard.json` |

## 5. Yggdrasil and Arbor

- **Yggdrasil IV (`disposition: tree-owned`):** Present in the Yggdrasil homepage sequence (`Home.dc.html` L468–483, `../EXPERIENCE-MANIFESTS.md` §2, §4).
- **Arbor I (`disposition: omitted`):** **Completely omitted in Arbor.** Per `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §3 and `DESIGN.md` § Multi-Tree website scope: *"Do not apply Yggdrasil stars, prestige-sized nodes, rank medallions, golden Hall of Heroes or Ascension Overdrive to Arbor by default."* Overdrive celebrates Yggdrasil's star ladder, medallions, and Apex gates; it is never reskinned into green prestige for Arbor.

## 6. Phone

At `390 px`:

- **Prototype `.locked` wrapper (`Home.dc.html` L472–474, `atlas.css` L430, `Mobile.dc.html` L28):** `<picture>` switches to the mobile screenshot (`4ef143c437116175bb61ebf5456688ed`) at `(max-width: 600px)`, and `.locked-tag` wraps across lines (`white-space: normal; text-align: center; border-radius: 10px`) at `<= 560px`.
- **Live `#ascension` section (`docs/index.html`, `docs/css/ascension-overdrive-v4.css`, `docs/js/ascension-overdrive-v4.js`):** `<picture>` elements swap to `-mobile.webp` plates (`<= 899px`) and `-card.webp` (`<= 899px`) / `-badge.webp` (`<= 520px`) medallions; `aov4-fork` uses the `1500×2000` mobile SVG viewBox; `.aov-pair-grid` stacks Suite above Unique with `.aov-mobile-branch-tag` (`→ Unique`) separating the rails.

## 7. Accessibility and motion

Shared rules live in `../MOTION-AND-ACCESS.md` (forthcoming under `#2484`). Specifics for `#ascension` and `.locked`:

- **Live `#ascension` (`docs/index.html`, `docs/js/ascension-overdrive-v4.js`):**
  - Honors `prefers-reduced-motion: reduce` by disabling scroll-linked parallax and SVG stroke-draw progression so all stages and fork lines sit at rest.
  - Star counts use `role="img"` with explicit `aria-label` (`"One out of six stars"` through `"Six out of six stars"`).
  - The provisional Unique gate uses `<button class="aov-provisional" aria-describedby="aov-provisional-note">` paired with `<span role="tooltip" id="aov-provisional-note">`.
  - Sets `scroll-margin-top: 5rem` (`docs/css/ascension-overdrive-v4.css`) so jumping to `/#ascension` clears the fixed/sticky navigation.
- **Prototype `.locked` wrapper (`Home.dc.html` L468–483):**
  - Provides a visually hidden `<h2 id="locked-h">Ascension Overdrive (locked section)</h2>` landmark heading.
  - Marks the lock SVG `aria-hidden="true"` and supplies descriptive `alt` text on the capture image.
  - Uses `44px` `.btn-ghost` controls (`Show the full section` / `Collapse the section`).

## 8. Entrypoints

Per `docs/agents/design-entrypoints.md`:

- **Homepage & deep anchor:** Reached in flow on `/` (Yggdrasil only, between `How a skill is reviewed` and `Evidence, graded like metal`) and directly via `/#ascension` (`scroll-margin-top: 5rem` satisfies `docs/agents/fixed-nav-clearance.md`).
- **Nav, footer, `mounts.js`:** Not a separate subdirectory or nav/footer item, so `window.GAIA_MOUNTS` (`docs/js/mounts.js`, Guard D) and `site-nav.js` / `site-footer.js` require no new entries.
- **Cross-links & cache-busting:** `#ascension` links internally to `codex/trust-methodology.html#branches`; `scripts/build_docs.py::build_html_cache_busting()` manages `?v=` tokens on `docs/css/ascension-overdrive-v4.css` and `docs/js/ascension-overdrive-v4.js` in `docs/index.html`.

## 9. Bridge and deferred states

Per `docs/agents/deferred-surface-convention.md`:

- **Provisional Unique Impossible Gate (`docs/index.html` L1164–1166):** Inside the locked `#ascension` section, `Unique Impossible` carries the explicit `◇ Provisional` disclosure (`id="aov-provisional-note"`): the Suite/Unique branch distinction is ratified under Yggdrasil III (`META.md` §4.4), whereas the 5-predicate gate (`Apex` minus `directNestedSuiteGte1`) remains provisional pending a follow-up RFC (`CONTEXT.md`).
- **Prototype capture stand-in:** The `.locked` image capture and collapsible window in `Home.dc.html` exist solely for the static prototype canvas; production retains the live `#ascension` section unchanged (`#975`).

## 10. Assets

All Ascension Overdrive assets are **approved and unchanged** (`image-assets-codex-sol.md` L265; no new Codex asset packets are open for Overdrive):

| Asset / Blob | Role | Location | Status |
|---|---|---|---|
| `ac2cc5993d8a4b999aefcac268fcfe49` | Desktop capture (`1440×9493`) | `prototype/BLOBS.md` (prototype only) | Capture of live `/#ascension` |
| `4ef143c437116175bb61ebf5456688ed` | Phone capture | `prototype/BLOBS.md` (prototype only) | Capture of live `/#ascension` |
| `aov4-astrolabe-substrate{,-mobile}.webp` | Substrate backdrop | `docs/assets/ascension-overdrive/` | Approved & unchanged |
| `aov3-haze-{suite,unique}.webp` | Suite & Unique atmosphere haze | `docs/assets/ascension-overdrive/` | Approved & unchanged |
| `aov4-rank-{1,2,3}-field{,-mobile}.webp` | Shared trunk rank plates | `docs/assets/ascension-overdrive/` | Approved & unchanged |
| `aov4-y-fork{,-mobile}.webp` | Y-fork diagram | `docs/assets/ascension-overdrive/` | Approved & unchanged |
| `aov4-c{1..6}-suite-*-{badge,card,hero}.webp` | Suite branch rank medallions | `docs/assets/ascension-overdrive/` | Approved & unchanged |
| `aov4-d{4..6}-unique-*-{badge,card,hero}.webp` | Unique branch rank medallions | `docs/assets/ascension-overdrive/` | Approved & unchanged |
| `aov3-suite-plate-{4-extra,5-ultimate,6-apex}{,-mobile}.webp` | Suite paired rail plates | `docs/assets/ascension-overdrive/` | Approved & unchanged |
| `aov4-apex-seal-*.webp` | 6 Suite Apex predicate seals | `docs/assets/ascension-overdrive/` | Approved & unchanged |
| `aov4-unique-impossible-terminal{,-mobile}.webp` | Unique Impossible terminal art | `docs/assets/ascension-overdrive/` | Approved & unchanged |

## 11. Open questions

1. **Unique Impossible 5-predicate gate ratification:** When the follow-up RFC ratifies or amends the 5-predicate gate (`CONTEXT.md` § Unique Impossible), the copy and `◇ Provisional` disclosure inside `#ascension` (`docs/index.html` L1164–1166) will need an authorized update.
2. **Container embedding on wiring:** Confirm during `#2464` wiring that `docs/css/ascension-overdrive-v4.css` (`width: 100vw; margin-inline: calc(50% - 50vw)`) introduces no horizontal overflow inside the redesigned `.atlas` container and cleanly unmounts/hides when the visitor switches the Tree lens to Arbor.

## 12. Acceptance

A later wiring PR touching `/` satisfies Ascension Overdrive acceptance when verified at `1440 px` and `390 px` in both Trees:

1. **Yggdrasil IV (`1440` & `390`):** `#ascension` renders unchanged (same 1★–3★ trunk, Y-fork, 4★–6★ Suite/Unique rails, medallions, and gate lists) framed seamlessly between `How a skill is reviewed` and `Evidence, graded like metal` with zero horizontal overflow (`overflow-x`), matching the `oklch(0.165 0.008 75)` / `oklch(0.14 0.01 60)` dark-ground continuity.
2. **Arbor I (`1440` & `390`):** `#ascension` is completely omitted from the DOM/visual flow and never reskinned in Arbor green.
3. **Anchor & accessibility:** Navigating to `/#ascension` lands below the sticky/fixed header (`scroll-margin-top: 5rem`); `Unique Impossible`'s `◇ Provisional` tooltip works via hover, focus, and screen reader; `prefers-reduced-motion: reduce` disables parallax and scroll-draw motion.
