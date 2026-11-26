# Surface: Utility States

**Prototype board:** `founder/handovers/2026-11-20-skill-tree-redesign/prototype/project/States.dc.html` (consumers in `Skills.dc.html`, `Dossier.dc.html`, `Atlas.dc.html`, `Evidence.dc.html`, `Contributors.dc.html`, `Reports.dc.html`, `Benchmarks.dc.html`, `Home.dc.html`)
**Live routes today:** Various cross-site states across `docs/` (`/named/`, `/named/report.html`, `/evidence/`, `/u/`, `/trending/`, `/reports/`; note `docs/404.html` does **not** exist in the repository today)
**Related issues:** None assigned directly to `States.dc.html` (`design-docs-agy.md` L85); `.wip` specimen cites `#1736`; consumer empty/deferred states cite `#1194`, `#2462`, `#2464`
**Status:** Design-intent specification for the approved **20 Nov 2026** prototype (**17 Nov 2026** data snapshot). **Docs only; no production wiring is authorized here.**

---

## 1. Purpose

Visitors encounter utility states across every surface whenever data is loading, a search matches nothing, a route does not exist, a live registry fetch fails, an Arbor observation has not been measured, or a page ships with a deferred rendering layer. They leave knowing **exactly what happened, how current or provisional the screen is, and what action to take next** — never mistaking missing measurement for zero or safety, and never seeing silently stale data.

---

## 2. Today

- **Fragmented legacy states (`Brief.dc.html` L99):** Loading placeholders, empty filter boxes, and fetch fallbacks are implemented inline per page (`docs/js/skill-graph.js` silent `FALLBACK_SKILLS` on missing selector, `docs/js/named-skills.js`, `docs/js/skill-explorer.js` `_safeRender` `"Section unavailable"`, `docs/trending/`, `docs/reports/`).
- **Existing conventions already codified:**
  - **Deferred-surface banner (`docs/agents/deferred-surface-convention.md`, `scripts/contentEngine/templates/report.html.j2`):** `.wip-banner` (`--font-mono`, `0.78rem`, `--evidence-gold` tint + border, `.wip-tag` `◇ Interim rendering`, `role="note"`, tracking issue link) used on bridge surfaces.
  - **Fixed-nav clearance (`docs/agents/fixed-nav-clearance.md`):** Thin notice strips above `<main>` clear the `~58px` fixed nav on the `5rem` (`<768px`) / `6rem` (`>=768px`) ladder.
- **No custom `docs/404.html` today:** Confirmed absent on disk (`docs/404.html` does not exist; GitHub Pages serves its generic 404).

---

## 3. Approved design

`States.dc.html` (L31–88) establishes one unified six-part utility vocabulary in `.atlas` (`../DESIGN-SYSTEM.md` §6.15–16, `Brief.dc.html` L99). On the specimen board, `.plate` (`States · every surface · loading · empty · error · unknown · interim`), `.h1` (`The quiet states`), and `.lede` sit above a 2-column `.sgrid` (`1.25rem` gap) holding six `.cell` cards (`.stage` + `.cap`):

1. **Loading skeletons (`.sk`, `States.dc.html` L23–25, L39–43):**
   - Shimmer gradient (`linear-gradient(90deg, var(--panel) 0%, var(--panel-2) 50%, var(--panel) 100%)`, `background-size: 640px 100%`, `shimmer 1.6s linear infinite`) preserving the Dossier `.vitrine` (`120×120px`, `12px` radius) + assay bar layout (`40%`, `70% × 30px`, `55%`, `30%`, `100% × 10px`). No centered spinner; `aria-busy="true"` on `.stage`; shimmer halts under `prefers-reduced-motion: reduce`. Also used in `Reports.dc.html` `.trend-empty` for rolling-window loading.
2. **Empty search / filter (`States.dc.html` L46–51, `Skills.dc.html` L122–124):**
   - Centered `.h3` echoing the exact query (`Nothing on the record matches "<query>"`), `.small` copy pointing to contributor handles, capability names, and the **Starless index** for generic capabilities without a named implementation, plus `Clear search and filters` (`.btn-ghost`) and `Open the Starless index` (`.link`).
3. **404 (`This branch has not grown yet`, `States.dc.html` L54–60):**
   - HUD `404` label, `.h2` (`This branch has not grown yet`), `.small` guidance noting the address may have been renamed, merged into another capability, or never proposed (production can link the successor from timeline events), and two recovery CTAs: `Search skills` (`.btn-solid`) and `Back to the tree` (`.btn-ghost`).
4. **Dated fallback error (`States.dc.html` L63–69):**
   - `20×20px` `--ev-gold` warning triangle icon beside `.h3` (`The live registry did not load`), explicit fallback disclosure naming the bundled snapshot date (**`17 Nov 2026`** — *"Showing the bundled registry snapshot from 17 Nov 2026. Ranks and evidence may be out of date."*), `Try again` button (`.btn-ghost`), and `gaia pull` CLI guidance — never silently stale.
5. **Unknown / not-measured (`.unknown`, `States.dc.html` L71–79, `atlas.css` L345–347):**
   - Inline `--f-hud` (`.6875rem`, `var(--ink-3)`) indicator prefixed by an `18px × 8px` **dotted** rectangle (`::before`, `border: 1px dotted var(--ink-3); border-radius: 1px`) reading `not measured`, `no receipt`, or `not evaluated`. **Never drawn as zero (`0`), never drawn as a green tick (`safe`), and never hatched** (diagonal hachure belongs exclusively to Yggdrasil challenges, `DESIGN.md` § Challenge).
6. **Interim `.wip` banner (`States.dc.html` L26–27, L83; paired with `1★` badge cutover at L84):**
   - Implements `docs/agents/deferred-surface-convention.md`: `2`-column grid (`auto 1fr`, `.8rem 1rem` padding, `rgba(212,175,55,.06)` fill, `1px solid rgba(212,175,55,.28)` border, `8px` radius) holding `.wip-tag` (`◇ Interim rendering` in `var(--ev-gold)` `--f-hud`) and `.small` body explaining what is provisional vs. frozen and citing the tracking issue (`"This page shows the Arbor projection with prototype topology. The data contract is fixed; node placement changes when the projection lands. Tracked in issue 1736."`). See [`./badges.md`](./badges.md) for the `1★` cutover specimen in `L84`.

---

## 4. Data

- **Bundled fallback snapshot date (`17 Nov 2026`, `States.dc.html` L65, `prototype/README.md`):** The fallback notice explicitly prints **`17 Nov 2026`** (the prototype's snapshot of `docs/graph/gaia.json`, `docs/graph/named/index.json`, `docs/api/v1/*.json`, `docs/graph/ledger/data.json`, and `docs/graph/arbor/`). Production wiring must bind this string dynamically to the bundled snapshot's actual build/release date rather than hardcoding `17 Nov 2026`.
- **Consumer truth signals (`17 Nov 2026` snapshot):**
  - **Arbor coverage (`Home.dc.html`, `Benchmarks.dc.html`, `Dossier.dc.html`):** `22` pinned subjects and `3` declared relations in the `17 Nov 2026` snapshot, with **`0` observed pairs** and **`0` Hell-Heaven stamps** strictly as **`17 Nov 2026` prototype fixture** values; production renders `.unknown` (`not measured` / `no accepted record`) while no served Arbor pair-count or stamp projection contract exists (reserving muted `0` strictly for authoritative verified zeroes).
  - **Challenges (`Evidence.dc.html`, `Dossier.dc.html`):** `docs/graph/challenges/index.json` (`gaia-challenge-projection/v1`, `sourceStatus: "unavailable"`, **`0` subjects**, `17 Nov 2026` snapshot).
  - **Contributors TM history (`Contributors.dc.html`):** Empty dotted `.chart-empty` box until `#1194` snapshots exist.
- **Missing / failure behavior:** Never replace failed live fetches with unlabeled mock data or zero counts; surface the dated fallback banner (`Try again` + `gaia pull`) or explicit dashed/dotted empty state.

---

## 5. Yggdrasil and Arbor

Per `../EXPERIENCE-MANIFESTS.md` §4B and §5:

- **Shared utility grammar (`States.dc.html` L30, L71):** Loading skeletons (`.sk`), empty search, `404`, dated fallback error, and `.wip` interim banners are `shared` across both worlds, inheriting Layer 2 `--ground`, `--panel`, `--panel-2`, `--line`, `--ink`, and `--accent` tokens.
- **Arbor-owned `.unknown` semantics (`States.dc.html` L71–79):** Cell 5 mounts `data-world="arbor"` explicitly to demonstrate `.unknown` readouts (`Hell-Heaven: not measured`, `Benchmark coverage: no receipt`, `Interactions with garrytan/qa: not evaluated`), also used across `Atlas.dc.html` L129–130, `Skills.dc.html` L139, `Dossier.dc.html` L224–234, and `Benchmarks.dc.html` L121. Under Arbor `Hell` polarity (`#efece7` paper), `--ink-3` updates to `oklch(0.46 0.008 300)` so dotted boxes and HUD labels remain legible without crossing into challenge hachure (`#c4e23e`).

---

## 6. Phone

At `390 px` (`States.dc.html` L19, `../DESIGN-SYSTEM.md` §6.15–16):

- **`<= 900 px`:** `.sgrid` collapses from `repeat(2, minmax(0, 1fr))` to `minmax(0, 1fr)` so every state card spans full width cleanly.
- **`.sk` & `.wip` reflow:** Inside Loading (`L40`), if `.row` narrows below `320px`, production wiring should allow wrap (`flex-wrap: wrap`) around the `120×120px` vitrine block; `.wip` (`auto minmax(0, 1fr)`) stacks cleanly or keeps `.wip-tag` `white-space: nowrap` beside wrapped prose without overflow.
- **Recovery buttons & `.unknown`:** `.btn-solid`, `.btn-ghost`, and `.link` wrap via `.wrapx` while preserving `min-height: 44px` touch targets; `.unknown` indicators stack cleanly inside single-column `.lens-tbl` rows (`Dossier.dc.html` L63).

---

## 7. Accessibility and motion

Shared rules live in `MOTION-AND-ACCESS.md` (planned `#2484` deliverable, `../README.md` §4) and `../DESIGN-SYSTEM.md` §6.15–16:

- **ARIA roles & live states:** Loading containers set `aria-busy="true"` and descriptive `aria-label` (e.g., `Loading a dossier`, `States.dc.html` L39); `.wip` interim banners MUST carry `role="note"` and `aria-label` per `docs/agents/deferred-surface-convention.md` L20; warning SVG icons carry `aria-hidden="true"` beside visible headings.
- **Non-color & non-hatch rules:** `.unknown` always pairs the `18×8px` dotted rectangle with explicit text (`not measured`, `no receipt`, `not evaluated`); warning errors pair the gold triangle with `"The live registry did not load"` and the snapshot date.
- **Reduced motion (`States.dc.html` L25, `atlas.css` L358–360):** `@media (prefers-reduced-motion: reduce) { .sk { animation: none; } }` halts skeleton shimmer completely; static panel contrast preserves loading structure.

---

## 8. Entrypoints

Per `docs/agents/design-entrypoints.md` and `docs/agents/fixed-nav-clearance.md`:

- **Cross-cutting components, not a nav item:** Utility states render in-place inside `Skills`, `Dossier`, `Tree Explorer`, `Evidence`, `Contributors`, `Benchmarks`, `Reports`, and `404` (`Main.dc.html` omits `States` from nav/footer).
- **`docs/404.html` & `docs/js/mounts.js`:** If production adds `docs/404.html` at the root (`/`), it needs no `window.GAIA_MOUNTS` entry, must load `js/mounts.js` before `js/site-nav.js` and `js/site-footer.js` (Guard D), must clear the fixed nav on the `5rem` / `8rem` ladder (`docs/agents/fixed-nav-clearance.md`), and must register in `build_html_cache_busting()` (`scripts/build_docs.py`). Any `.wip-banner` sitting between `<nav>` and `<main>` must follow the `5rem` / `6rem` thin-strip clearance ladder.

---

## 9. Bridge and deferred states

Per `docs/agents/deferred-surface-convention.md`:

- **Applying `.wip-banner` (`docs/agents/deferred-surface-convention.md` L5–29):** Only apply when a user-visible surface meets its ratified kill criterion, its rendering upgrade is slated to a named sprint/issue, and one tracking issue is linked inside `.wip-body`. Never stack multiple `.wip` banners on one page, never use it to hide trivial CSS polish, and always document active banners under `## Deferred surfaces` in the shipping PR body.
- **Current deferred consumers using this vocabulary:** Arbor prototype topology (`#1736`, `States.dc.html` L83), unavailable `gaia-challenge-projection/v1` (`Evidence.dc.html`, `Dossier.dc.html`), unissued Hell-Heaven stamps (`#2462`, `#2464`), and missing TM history snapshots (`#1194`).

---

## 10. Assets

| Asset / Blob | Role in Utility States | Source / Format | Stamp state | Fallback |
|---|---|---|---|---|
| Warning triangle SVG | Error-with-fallback header icon (`States.dc.html` L64) | Inline `20×20px` SVG (`--ev-gold` stroke) | Approved & inline | Heading `"The live registry did not load"` |
| `a683094ec451ed1421d6e3c772818798` | `1★` cutover specimen (`64×64px` grayscale at `opacity: .35`, `States.dc.html` L84) | `docs/assets/ascension-overdrive/aov4-c1-suite-awakened-badge.webp` (`./badges.md`) | Approved & unchanged | `"1★ skills have no badge"` copy |

No new `A1`–`A5` or `R1`–`R3` asset requests target this surface (`Handoff.dc.html`).

---

## 11. Open questions

1. **Shipping a dedicated `docs/404.html`:** `docs/404.html` does not exist in `docs/` today; wiring must decide whether to add root `docs/404.html` (with GitHub Pages relative-root asset handling for nested broken paths, plus timeline merge/rename successor lookup noted in `States.dc.html` L60).
2. **Dynamic snapshot-date binding in fallback errors:** How client scripts (`docs/js/*.js`) source the bundled snapshot date dynamically when `docs/graph/gaia.json` or live fetches fail (`States.dc.html` L65).
3. **Unifying `.wip` CSS with `scripts/contentEngine/templates/report.html.j2`:** Aligning `.wip` (`States.dc.html` L26–27) and `.wip-banner` (`docs/agents/deferred-surface-convention.md` L17–20) into one shared `.atlas` component class.

---

## 12. Acceptance

- **1440 px & 390 px (Yggdrasil & Arbor):** All six utility state patterns render cleanly with zero horizontal overflow: `.sk` skeleton matches Dossier shape with `aria-busy="true"` and stops shimmering under `prefers-reduced-motion`; empty search echoes query + Starless pointer + clear button; `404` renders `This branch has not grown yet` with `Search skills` and `Back to the tree`; error fallback names the snapshot date + `Try again` + `gaia pull`; `.unknown` renders the dotted `18×8px` rectangle (never `0`, never green tick, never hatched); `.wip` renders `role="note"` with tracking issue link and `5rem`/`6rem` nav clearance.
- **Guards:** If `docs/404.html` is added in wiring, `python scripts/check_nav_mounts.py` and `npx -y tsx scripts/lexicon/check-lexicon.ts` exit `0`.
