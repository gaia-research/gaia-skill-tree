# Skill Tree Website Redesign — Design-Intent Documentation

**Status:** Design-intent documentation for the approved **20 Nov 2026** Skill Tree website redesign (`gaiaskilltree.com`, Claude Design canvas v16).
**Scope:** Describes and aligns the approved prototype (`founder/handovers/2026-11-20-skill-tree-redesign/prototype/`) with product canon. **It describes and aligns; it does not decide.** Where the prototype leaves a choice open, this documentation records it as open.
**Wiring status:** **Design-intent specification; Phase I wiring landed on `main` on 2026-11-28 (PR #2537).** Per the historical 20 Nov 2026 handoff rule (`founder/handovers/2026-11-20-skill-tree-redesign/README.md`), `founder/website-design/` remains design-intent specification and does not itself authorize copying `prototype/` into `docs/` or editing production code. Under the 2026-11-26/27 campaign rulings (`CAMPAIGN.md` LR-1), however, production `main` and the controlled Phase I dev preview branch (`dev/november-2026-cosmetics`) are explicitly separated: on production `main`, unstamped slots MUST ship their approved fallbacks and no unstamped `candidate` asset enters `main` or receives `status: "approved"` before preview acceptance; on the non-production staging branch `dev/november-2026-cosmetics`, `P1-WEB` / `P1-MOTION` **is** authorized to wire the approved design and stage eligible Terra-verified `candidate` WebP derivatives (not on hold) for founder inspection in situ while unverified, held, missing, or waived slots render their approved fallbacks. Founder acceptance of the Phase I dev preview stamps (`candidate` → `approved` in `gaia-research` `content/assets/asset-ledger.json`) only the Terra-verified candidates actually shown and accepted in that preview, authorizing their inclusion in `docs/assets/` when `dev/november-2026-cosmetics` merges to `main` (waived, unshown, or vetoed candidates remain on approved fallbacks or return `deprecated`). **Status after the wiring (2026-12-02):** the staging-branch rules above are historical. The redesign reached `main` with PR #2537. Rive motion (R1 to R3, issue #2483) and the Yggdrasil Blender world (issue #2463) were paused by the founder as open issues, so those slots ship their approved static fallbacks.
**Snapshot date:** **17 Nov 2026** (unless another source date is explicitly cited).
**Tracking:** [#2484](https://github.com/gaia-research/gaia-skill-tree/issues/2484) (documentation), under epic [#2481](https://github.com/gaia-research/gaia-skill-tree/issues/2481) (website redesign), and [#2527](https://github.com/gaia-research/gaia-skill-tree/issues/2527) (umbrella).

---

## 1. Authority and Precedence

Restated from `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §2 and `founder/handovers/2026-11-20-skill-tree-redesign/design-docs-agy.md`. Resolve any disagreement by owner, never by whichever file is newest:

1. **`META.md` and `GOVERNANCE.md`** — standing, Trust Magnitude, rank gates, and Origin authority.
2. **[`founder/ENDGAME - SCHEMA.md`](../ENDGAME%20-%20SCHEMA.md)** — multi-index separation, observation/index/projection ownership, and the Projection Manifest contract.
3. **[`DESIGN.md`](../../DESIGN.md)** — established shared tokens, rank ladders, rectangular evidence grades, challenge marks, typography, and component contracts.
4. **[`founder/ARBOR-DESIGN.md`](../ARBOR-DESIGN.md)** — Arbor-specific visual grammar, angular geometry, design invariants, and runtime weather law.
5. **[`founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md`](../GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md)** — adaptive website composition, three visual-authority layers, section dispositions, Blender gold-canon contract, seamless scene travel, and the Website Experience Manifest.
6. **`founder/website-design/` (this directory)** — sits below all five authorities above and documents the approved 20 Nov 2026 prototype (`prototype/`).

Cross-cutting site conventions that each surface document accounts for live in `docs/agents/design-entrypoints.md`, `docs/agents/deferred-surface-convention.md`, `docs/agents/fixed-nav-clearance.md`, and `docs/agents/frontend-known-issues.md` (`design-docs-agy.md`).

---

## 2. Founder Rulings Recorded (20 Nov 2026)

Seven rulings from the founder's 20 Nov 2026 review (`founder/handovers/2026-11-20-skill-tree-redesign/design-docs-agy.md`, `founder/handovers/2026-11-20-skill-tree-redesign/README.md`, and `prototype/project/Brief.dc.html` § Round three) govern how the prototype is documented:

1. **Tree nodes are round in tree renderers.** Every node in tree renderers (`Scene.dc.html`, `Explorer3D.dc.html`, `Explorer3DHero.dc.html`) is drawn round; a Fusion node carries a fine inner ring instead of a diamond. The text glyphs `○` `◇` `◆` `◉` remain in chips, legends, and plaques. Recorded via a one-sentence amendment to [`DESIGN.md` § Glyph = structural class](../../DESIGN.md#website-redesign-founder-rulings-of-20-nov-2026).
2. **3D explorer keeps the live layout's positions and colours, with curved wood.** `Explorer3D.dc.html` preserves the live node positions and colours computed from `docs/js/world-tree-layout.js` and grows its links as curved wood (a twisted trunk up the layout's axis, a root fibre to every Basic, each Fusion on a branch from its structural parent or trunk meeting point, and other prerequisites as quiet strands bowing through the heartwood), matching the hero shape's wood grammar (`Brief.dc.html`).
3. **Uniques hang as fruit (at most three per bough).** A Unique hangs as fruit on a thin stem from a prerequisite bough in the crown (or failing that, a crown skill that builds on it, or a proven bough in its own cluster), capped at three Uniques per bough. On the 17 Nov 2026 snapshot (`Brief.dc.html`, `Explorer3D.dc.html`), this seats all 31 Uniques across 24 boughs in both 3D shapes. Related layout bug filed as [#2480](https://github.com/gaia-research/gaia-skill-tree/issues/2480).
4. **Origin wreath framing matches the live plaque.** One shared rule in `prototype/project/atlas.css` (`.atlas img.wr, .atlas img.av-wreath`) frames every Origin wreath (`docs/assets/origin-wreath-gold.svg`) at the live plaque's proportion: photo at 82% of the frame and wreath at 112% (so the wreath renders at `136.6%` / 1.366× the photo, centred, with `max-width: none` so it is never squeezed left).
5. **Vertical-bar Leaderboard and Trust Ledger placement.** The vertical-bar Leaderboard (`Leaderboard.dc.html`) is both a compact homepage section (in the homepage slot previously held by the Trust Ledger in `Home.dc.html`) and a full dedicated page, and `Leaderboard` joins the primary navigation (`Main.dc.html`). The **Trust Ledger** sits as a tab beside the Evidence Library (`Evidence.dc.html`) and under `More · Proof` (`Main.dc.html`), shown under the Yggdrasil lens only.
6. **Arbor weather changes cut the whole screen, and Ultra is golder and bolder.** Transitions between `Clear`, `Heaven`, `Hell`, and `Ultra` cut the full viewport with an impact frame followed by slice-and-scanline glitch, resolving in 450–640 ms (`Home.dc.html`, `Weather.dc.html`, `atlas.css`), while remaining scoped to the instrument at rest. `Ultra` enters with a stamped `ULTRA` frame, gold burst, and speed lines, and rests with a gold field, gold corner brackets, heavy gold labels, and a solid gold pressed control (`atlas.css`, `Brief.dc.html`). `Ultra` gold remains a transient signal, never a rank or Origin material. Safety rules in [`ARBOR-WEATHER.md`](ARBOR-WEATHER.md) apply (including WCAG 2.3.1 ≤3 flashes/second, no full-screen red, and a 150 ms crossfade under reduced motion).
7. **Hell-Heaven stamp artwork is a placeholder; A5 keystone follows the Diamond Seal.** The Hell-Heaven stamp artwork in `Benchmarks.dc.html` and `Home.dc.html` is a placeholder: placement is approved, artwork is not ratified, and no asset request is open for it (`handovers/2026-11-20-skill-tree-redesign/README.md`, `Handoff.dc.html`). Separately, the A5 rendered keystone for The Observatory follows the canonical Diamond Seal (`docs/assets/marks/diamond-seal.svg`: single diamond with EB Garamond SemiBold `G`); the extra inner square drawn in the prototype (`Observatory.dc.html`, `Main.dc.html`) is a prototype embellishment and is not requested (`image-assets-codex-sol.md`).

---

## 3. How to Read the Prototype

- **Location and runtime:** [`founder/handovers/2026-11-20-skill-tree-redesign/prototype/`](../handovers/2026-11-20-skill-tree-redesign/prototype/README.md) holds the source snapshot of Claude Design canvas v16, approved 20 Nov 2026 (private canvas URL: `https://claude.ai/artifact/8LmXZkYNH2HggishnaDwow`). **It is not production code; do not copy it into `docs/`.** The Claude Design runtime itself is not redistributed in the snapshot.
- **Connected site shell (`Main.dc.html`):** Start with `prototype/project/Main.dc.html` ("Gaia Skill Tree (play this)"). It connects all page boards inside one adaptive shell with the primary navigation bar, grouped `More` panel, mobile menu sheet, persistent Tree lens switch (`Yggdrasil` / `Arbor`), world-transition sweep, `Explorer3D` fullscreen dialog, and `Share` modal.
- **Board format (`*.dc.html` and `canvas.json`):** Each file under `prototype/project/` is a self-contained board using `{{holes}}`, `<sc-if>`, `<sc-for>`, `<dc-import>`, and a `class Component extends DCLogic` script. `prototype/project/canvas.json` indexes all 26 boards across four canvas pages (`site`, `families`, `system`, `handoff`).
- **Three CSS token layers (`atlas.css`):** `prototype/project/atlas.css` implements the three visual-authority layers from `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §2:
  1. **Layer 1 — Gaia shell constants (`:root`):** rank ladders (`--rank-0`…`--rank-6`, `--rank-4-unique`…`--rank-6-unique`, plus `-ink` text tokens), `--tier-basic` / `--tier-fusion`, `--honor-red`, `--apex-gold`, rectangular evidence metals (`--ev-platinum`…`--ev-bronze`), `--challenge` / `--challenge-steel`, and the Scholar's Plate font stack. Never redefined by a Tree.
  2. **Layer 2 — Tree worlds (`.atlas`):** default Yggdrasil IV (`warm obsidian` ground, antique gold accent, `EB Garamond` display) vs. `.atlas[data-world="arbor"]` (washed charcoal ground, bone ink, Arbor green accent, condensed `Bricolage Grotesque` 75% width display).
  3. **Layer 3 — Arbor runtime weather (`.atlas[data-world="arbor"][data-weather="…"]`):** scoped to the Arbor instrument (`heaven`, `hell`, `ultra`) plus the `.wxfx` transition overlay.
- **Data snapshot (`17 Nov 2026`), `BLOBS.md`, and `tools/`:** All figures in the prototype are frozen from the **17 Nov 2026** registry snapshot (`docs/graph/gaia.json`, `docs/graph/named/index.json`, `docs/api/v1/*.json`, `docs/graph/ledger/data.json`, `docs/graph/arbor/`, and `docs/js/world-tree-layout.js`). Media and JSON assets loaded as `/_blob/<id>` are mapped in [`prototype/BLOBS.md`](../handovers/2026-11-20-skill-tree-redesign/prototype/BLOBS.md) and rebuilt from repository files by the scripts in `prototype/tools/` (`fixtures_v2.py`, `export.cjs` + `augment.cjs`, `build-local-flow.py`, `changelog_data.py`, `lb-data.py`, `hall_data.py`, `serve.py`).
- **Internal vs. public naming:** **"Living Atlas"** (`atlas.css`, `Atlas.dc.html`, `Brief.dc.html` internal title) is an **internal codename only**. Never use "Atlas" (or "Living Atlas") as a product or page name in any copy a visitor could see; the public explorer is **Tree Explorer**, and its navigation label is **Explore** (`Brief.dc.html`, `prototype/README.md`, `design-docs-agy.md`).
- **Known prototype shortcuts (do NOT copy into production, per `prototype/README.md` and `Brief.dc.html`):**
  - Data is inlined or fetched from static snapshot blobs (`/_blob/...`); production reads live generated Class S files (e.g., `Dossier.dc.html` and `Evidence.dc.html` bundle 6 complete dossiers, `Evidence.dc.html` displays top 16 of 352 ledger records, `Contributors.dc.html` directory shows 12 contributors, and `Brief.dc.html` notes the prototype's 778 named-skill evidence rows exclude generic-layer rows counted in the live library's 1,032 total).
  - Boards manage local state in `DCLogic` where production uses site modules and URL/history state (`docs/js/mounts.js` Guard D).
  - Leaderboard bars in `Leaderboard.dc.html` are labelled by slug, and Yggdrasil IV contested/challenge standing marks are not yet displayed.
  - `Changelog.dc.html` sorts timeline actions into families with a prototype-local mapping (`tools/changelog_data.py`).
  - `About.dc.html` intentionally omits the founder's email address; production retains it (`Brief.dc.html`).
  - Hell-Heaven stamp graphics in `Benchmarks.dc.html` and `Home.dc.html` are unratified placeholders.
  - `NavCompare.dc.html` reflects an earlier 4-destination comparison before Round 3 added `Leaderboard` to the primary nav (`Main.dc.html`).
  - `Observatory.dc.html` and `Main.dc.html` draw an extra inner square inside the Diamond Seal; A5 specifies `docs/assets/marks/diamond-seal.svg` without that inner square.

---

## 4. Document Index

Sibling documents in `founder/website-design/` and the `DESIGN.md` anchor below are part of the `#2484` documentation deliverables under [`design-docs-agy.md`](../handovers/2026-11-20-skill-tree-redesign/design-docs-agy.md).

### Top-level documents

| Document | Covers | Primary prototype & canon sources |
|---|---|---|
| [`README.md`](README.md) | Index, authority precedence, 20 Nov 2026 rulings, prototype reading guide, vocabulary pointer, open questions | `design-docs-agy.md`, `prototype/README.md`, `Brief.dc.html` |
| [`EXPERIENCE-MANIFESTS.md`](EXPERIENCE-MANIFESTS.md) | Draft illustrative Experience Manifests (Yggdrasil IV, Arbor I), two-manifest binding model, complete section/surface dispositions, per-Tree fallbacks | `GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §3/§6, `ENDGAME - SCHEMA.md` §12/§12a, `Home.dc.html`, `Main.dc.html` |
| [`DESIGN-SYSTEM.md`](DESIGN-SYSTEM.md) | Three token layers (`atlas.css`), world and weather layers, typography, component catalogue with anatomy/states/worlds/390 px/accessibility | `atlas.css`, `System.dc.html`, `DESIGN.md`, `ARBOR-DESIGN.md` |
| [`EXPLORER-3D.md`](EXPLORER-3D.md) | 3D explorer live layout + curved wood, round nodes, Uniques as fruit (≤3/bough, #2480), Orbit/Fly/keys/sheets, sprite/wood-batching budget, debug frame meter, hero-shape review alternative | `Explorer3D.dc.html`, `Explorer3DHero.dc.html`, `Brief.dc.html` |
| [`ARBOR-WEATHER.md`](ARBOR-WEATHER.md) | Clear/Heaven/Hell/Ultra states, 450–640 ms full-screen transitions, Ultra gold-signal rules, WCAG 2.3.1 flash budget & reduced-motion safety, accessibility, software-vs-GPU performance note | `Weather.dc.html`, `Home.dc.html`, `Atlas.dc.html`, `atlas.css`, `ARBOR-DESIGN.md` §7 |
| [`MOTION-AND-ACCESS.md`](MOTION-AND-ACCESS.md) | Shared motion grammar, reduced motion, flash safety, focus order, keyboard paths, 44 px touch targets, contrast, screen-reader labels, and `aria-live` announcements | `atlas.css`, `Main.dc.html`, `Explorer3D.dc.html`, `Share.dc.html`, `DESIGN.md` |
| [`ASSET-REGISTER.md`](ASSET-REGISTER.md) | Image packets A1–A5, Rive requests R1–R3, reused approved art, stamp state (production `main` ships approved fallbacks for unstamped slots and accepts no unstamped `candidate`; `dev/november-2026-cosmetics` may stage eligible Terra-verified `candidate` WebPs not on hold for controlled preview while unverified, held, missing, or waived slots render approved fallbacks; preview acceptance stamps only shown and accepted candidates to `status: "approved"` for `docs/assets/` on merge), and fallbacks | `Handoff.dc.html`, `BLOBS.md`, `image-assets-codex-sol.md`, `rive-claude-local.md` |
| [`BLENDER-CANON.md`](BLENDER-CANON.md) | Candidate art-to-web contract for Blender Tree canon (#2463): authority split, handoff package, scene anchors v0, assignment and overflow, edge overlay, fallback ladder, budget method, gold receipt | `GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §4, `ARBOR-DESIGN.md` §4/§6/§13/§14, `EXPERIENCE-MANIFESTS.md` |

### Surface documents (`surfaces/`)

| Document | Prototype board(s) | Live route today | Related issues |
|---|---|---|---|
| [`surfaces/home.md`](surfaces/home.md) | `Home.dc.html`, `Main.dc.html` | `/` | #2462, #2464 |
| [`surfaces/ascension-overdrive.md`](surfaces/ascension-overdrive.md) | `Home.dc.html` (locked capture) | `/#ascension` | #975 (locked; unchanged and framed) |
| [`surfaces/navigation-and-footer.md`](surfaces/navigation-and-footer.md) | `Main.dc.html`, `NavCompare.dc.html` | `site-nav.js`, `site-footer.js`, `mounts.js` | Guard D (footer kept substantially unchanged) |
| [`surfaces/tree-explorer.md`](surfaces/tree-explorer.md) | `Atlas.dc.html`, `Scene.dc.html` | `/?tree=1`, `/?field=1` | #1736, #2463, #652 |
| [`surfaces/skills.md`](surfaces/skills.md) | `Skills.dc.html` | `/named/` | #1231 |
| [`surfaces/skill-dossier.md`](surfaces/skill-dossier.md) | `Dossier.dc.html` | `/named/report.html` | #2063, #1194 |
| [`surfaces/leaderboard.md`](surfaces/leaderboard.md) | `Leaderboard.dc.html`, `Home.dc.html` | `/` (leaderboard section) | — |
| [`surfaces/evidence-and-trust.md`](surfaces/evidence-and-trust.md) | `Evidence.dc.html` | `/evidence/`, `/trust/ledger/`, `/codex/` | #1466, #1001 |
| [`surfaces/benchmarks-and-stamps.md`](surfaces/benchmarks-and-stamps.md) | `Benchmarks.dc.html` | `/benchmarks/` | #2462, #2464, #1508 |
| [`surfaces/contributors.md`](surfaces/contributors.md) | `Contributors.dc.html` | `/u/<handle>/` | #1194, #2046 |
| [`surfaces/hall-of-heroes.md`](surfaces/hall-of-heroes.md) | `Heroes.dc.html` | `/heroes/` | #1821, #1326 |
| [`surfaces/share-plaque.md`](surfaces/share-plaque.md) | `Share.dc.html` | Modal on every plaque | — |
| [`surfaces/docs.md`](surfaces/docs.md) | `Docs.dc.html` | `/en/*.html` | #952, #775, #2042 |
| [`surfaces/observatory.md`](surfaces/observatory.md) | `Observatory.dc.html` | `/#ecosystem` | — |
| [`surfaces/reports-and-changelog.md`](surfaces/reports-and-changelog.md) | `Reports.dc.html`, `Changelog.dc.html` | `/meta.html`, `/reports/`, `/trending/`, homepage changelog sidebar | #973, #2265, #1309 |
| [`surfaces/about.md`](surfaces/about.md) | `About.dc.html` | `/about.html` | — |
| [`surfaces/badges.md`](surfaces/badges.md) | `States.dc.html` (states only) | `/badges/` | #1326, #1817 |
| [`surfaces/utility-states.md`](surfaces/utility-states.md) | `States.dc.html` | Various | — |

Canonical ruling anchor in root design spec: [`../../DESIGN.md#website-redesign-founder-rulings-of-20-nov-2026`](../../DESIGN.md#website-redesign-founder-rulings-of-20-nov-2026).

---

## 5. Vocabulary and Glossary

Canonical terminology and banned synonyms live in [`../../CONTEXT.md`](../../CONTEXT.md) (enforced by `scripts/lexicon/check-lexicon.ts`). Key rules observed across all `founder/website-design/` documents:

- **Banned synonyms:** Follow [`CONTEXT.md` § Banned synonyms](../../CONTEXT.md#banned-synonyms) strictly. Do not modify `CONTEXT.md` or `scripts/lexicon/` unless a founder ruling requires it (`design-docs-agy.md`).
- **`propose` vs. `promote`:** Contributors **propose** skills via `gaia push` (or the intake issue form per AGENTS.md; prototype wording in `Home.dc.html`, `Docs.dc.html`, `Brief.dc.html`). There is no self-promote CLI verb; rank is assigned by canon curation, and visitor-facing progression verbs are **rank up** or **level up**.
- **`starless` / *generic*:** Generic capability nodes carry no stars of their own; `starless` is the collective noun, and *generic* renders italic and muted in UI (`CONTEXT.md`, `DESIGN.md`). A starless capability's *effective rank* is the highest star among its named implementations.
- **Type bare vs. rank `"Skill"` suffix:** Structural types (`basic`, `fusion`) stand bare — **Basic**, **Fusion** (never with the `"Skill"` suffix). The `"Skill"` suffix attaches only to 4★+ rank names: **Extra Skill**, **Unique Skill**, **Ultimate Skill**, **Apex Skill** (and 5★ Unique Ultimate / 6★ Unique Impossible).
- **Trust Magnitude:** Unbounded additive evidence score computed from effective evidence rows, determining Overall Trust Grade (`S` ≥ 250, `A` ≥ 100, `B` ≥ 50, `C` ≥ 20, `ungraded` < 20). Distinct from **Fusion Score** (structural composition reading; `CONTEXT.md`).
- **No `rarity` outside Arbor:** The `rarity` axis is removed from Yggdrasil taxonomy, schemas, site copy, and workflows (`CONTEXT.md` § Rarity). Guard B allows Arbor data paths (`registry/arbor/**`, `docs/graph/arbor/**`) to carry ordinary English words from source descriptions.
- **Internal vs. public explorer name:** Never use **"Atlas"** or **"Living Atlas"** as a product or page name in visitor-facing copy; the public surface is **Tree Explorer**, and its nav label is **Explore**.

---

## 6. Open Questions Summary

These seven open questions from `founder/handovers/2026-11-20-skill-tree-redesign/design-docs-agy.md` remain unresolved and are not decided in these docs:

1. **Leaderboard Yggdrasil IV contested marks:** `GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §3 and `DESIGN.md` keep Yggdrasil IV contested/challenge standing marks, while `Leaderboard.dc.html` and `Home.dc.html` do not yet render them (`prototype/README.md`).
2. **Hell-Heaven stamp artwork:** Placement in `Home.dc.html`, `Benchmarks.dc.html`, and `Dossier.dc.html` is approved, but the six stamp graphics remain unratified placeholders (`handovers/2026-11-20-skill-tree-redesign/README.md`, `Handoff.dc.html`).
3. **Optional A3 (Observatory interior):** For `st-redesign-a3-observatory-floor`, the prior **Terra PASS** at `gaia-research` PR `#343` @ `7198243` (WebP SHA-256 `d5e2ff18...51bb`; handoff PR `#2531` merged to `dev/november-2026-cosmetics` at `a282f24d8`) is superseded by the **2026-11-27** founder ruling (`'only WebP enters git'`) reopening and placing `#343` on hold to strip PNG masters from branch history (`P1-ART.update-2`), with a fresh Terra re-check required on the rewritten head (prior PASS at `7198243` does not cover the rewritten head) before Phase I preview stamp or waive.
4. **R2 glance state (`milim.riv`):** Whether the approved `milim.riv` in `gaia-research` (`public/milim`) already contains the `look_up` glance state; if not, R2 is blocked without new approval (`rive-claude-local.md`).
5. **R3 owner approval (`lucy.riv`):** Reusing `lucy.riv` (`zero_idle`) in The Observatory's Skill Heaven aperture requires explicit owner approval before work begins (`rive-claude-local.md`, `Brief.dc.html`).
6. **28 px navigation use of A5 keystone:** A5 specifies the rendered Diamond Seal for the 90–160 px Observatory dome keystone; whether it will later replace the 28 px header seal in `Main.dc.html` is deferred (`image-assets-codex-sol.md`, `Brief.dc.html`).
7. **Real-GPU Ultra performance figures:** `Brief.dc.html` records 39–50 fps during 1440×900 `Ultra` entry (60 fps idle) under headless software rendering without GPU; real-GPU frame-rate measurement is still owed (`design-docs-agy.md`).
