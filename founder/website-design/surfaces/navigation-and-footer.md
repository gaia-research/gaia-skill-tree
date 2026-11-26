# Surface: Navigation and Footer

**Prototype boards:** `founder/handovers/2026-11-20-skill-tree-redesign/prototype/project/Main.dc.html`, `NavCompare.dc.html`
**Live files today:** `docs/js/site-nav.js`, `docs/js/site-footer.js`, `docs/js/mounts.js`, `docs/css/styles.css`
**Related guards & rules:** Guard D (`scripts/check_nav_mounts.py`), `docs/agents/design-entrypoints.md`, `docs/agents/fixed-nav-clearance.md`, `docs/agents/frontend-known-issues.md`
**Data snapshot:** **17 Nov 2026** (`founder/handovers/2026-11-20-skill-tree-redesign/prototype/README.md`)

---

## 1. Purpose

The navigation header and site footer form the invariant **Gaia product shell** (`founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §2) rendered on every page across `gaiaskilltree.com`. Visitors use them to navigate all registry surfaces, open skill search (`⌘K`), reach the GitHub repository, switch between the **Yggdrasil · Standing** and **Arbor · Behavior** Tree lenses while preserving their selected skill, and browse the complete footer directory.

## 2. Today

Global navigation and footer markup are injected at runtime by `docs/js/site-nav.js` and `docs/js/site-footer.js`, both reading `window.GAIA_MOUNTS` in `docs/js/mounts.js` (`15` mount segments: `named`, `en`, `badges`, `u`, `samples`, `graph`, `evidence`, `share`, `trust`, `api`, `codex`, `trending`, `heroes`, `reports`, `benchmarks`) to compute relative root paths (`../`).

- **Live navigation (`docs/js/site-nav.js`, `docs/css/styles.css` L331–389, `NavCompare.dc.html` L41–55):** Fixed `~58 px` bar (`position: fixed`, `padding: .9rem 2rem`, `z-index: 200`) containing `.nav-logo` (64-unit Diamond Seal SVG + wordmark), `.nav-era-stamp` (`IV` linking to the Yggdrasil IV report), conditional `/en/*` `.nav-breadcrumb`, six rainbow-colored top links (`Home` white, `About` Apex Gold, `GitHub Badges` 4★ Unique violet, `Skills` Honor Red, `Docs` Basic sky blue, `More` slate), a solid `#fbbf24` `.nav-star-cta` pill (`★ Star on GitHub`), an ungrouped 11-item `More` dropdown (carrying both `Skill Tree` and deprecated `Skill Graph` triggers plus an external link to `research.gaiaskilltree.com/about`), and `.nav-mobile-drawer` (`<= 700px`). As `NavCompare.dc.html` L48–53 documents, the per-link colors borrow rank/brand tokens, the gold pill spends Apex Gold on utility chrome, `More` is flat and ungrouped, and there is no search control or Tree lens switch.
- **Live footer (`docs/js/site-footer.js`):** Mounts `<footer class="footer-v2">` into `#site-footer-mount` with `.footer-roots` (`yggdrasil-backdrop-941.webp`), `.footer-close` CTA (`Every capability, earned.`), a 6-group `.footer-rail` (`Registry`, `Discover`, `Evidence`, `Docs`, `Contribute`, `About` including `#copyAgentFooterBtn` `Copy Page`), `.footer-anchor` (`Skill Tree` + `A project of Gaia Research ↗`), and `.footer-bottom`.

## 3. Approved design

Shell components follow `../DESIGN-SYSTEM.md` §6 and `Main.dc.html` (noting that `NavCompare.dc.html` L58–66 captured an earlier **4-destination** proposal before **Round 3** in `Brief.dc.html` L174 and `design-docs-agy.md` L61 added `Leaderboard` to make **5 primary destinations**):

### Header bar (`.nav`, `Main.dc.html` L35–73, `atlas.css` L363–396)

- **Bar geometry:** `position: sticky; top: 0; z-index: var(--z-nav)` (`30`), `min-height: 64px`, `color-mix(in oklch, var(--ground) 88%, transparent)` over `1px solid var(--line)`.
- **Brand (`.brand`):** 26 px Diamond Seal (`.brand-seal`) + `.brand-word` (`Gaia Skill Tree`, `EB Garamond` 600). Clicking navigates to `/` (retiring the separate `Home` link).
- **5 primary destinations + `More` (`.nav-links`):** **`Explore`** (Tree Explorer), **`Skills`**, **`Leaderboard`**, **`Evidence`**, **`Docs`**, and **`More`** (`aria-expanded`, `aria-controls="more-panel"`). All items use uniform `--ink-2` / `--ink` with a `2px` `--accent` underline bar on `aria-current="page"`; rainbow link colors are retired.
- **Tools cluster (`.nav-tools`):** `.nav-search` (`Search skills` + `⌘K`), outline `.icon-btn.nav-gh` star link (`https://github.com/gaia-research/gaia-skill-tree`, retiring the `#fbbf24` gold pill per *"Gold is earned"*), and the persistent **Tree Lens** (`.lens`): `Yggdrasil · Standing` (`svg.ln-ygg` curved branch) and `Arbor · Behavior` (`svg.ln-arbor` 45° angular trace), Rive **R1** morph target.

### Grouped `More` mega-panel (`.more-panel`, `Main.dc.html` L74–113)

| Column | Items & Prototype Notes |
|---|---|
| **Registry** | `Contributors`, `Hall of Heroes`, `Starless index` (`data-state="template"`) |
| **Proof** | `Evidence Library`, `Trust Ledger` (`352 records` at 17 Nov 2026 snapshot; **Yggdrasil only, omitted in Arbor**), `Benchmarks and stamps` |
| **Signals** | `Leaderboard`, `Changelog`, `Meta reports`, `Trending` (`data-state="template"`), `GitHub badges` (`data-state="template"`) |
| **Gaia** | `The Observatory` (in-site threshold replacing direct external bounce), `API reference` (`data-state="template"`), `About` |

### Legacy-to-proposed link disposition (`NavCompare.dc.html` L78–96 + Round 3)

| Live `site-nav.js` item | Proposed destination | Rationale |
|---|---|---|
| `Home` | `.brand` seal + wordmark | Universal convention; frees a top slot |
| `About` | `More · Gaia · About` | Low traffic; grouped with ecosystem |
| `GitHub Badges` | `More · Signals · GitHub badges` | Tool reached mostly from READMEs |
| `Skill Tree` + `Skill Graph` | `Explore` (Tree Explorer) | One explorer; `?field=1` is deprecated |
| `The Codex`, `Trust Ledger`, `Evidence Library` | `Evidence` (tabs) & `More · Proof` | Consolidated proof hub (`Trust Ledger` Yggdrasil-only) |
| `Star on GitHub` (`#fbbf24` pill) | `.icon-btn.nav-gh` outline star | Preserves affordance without spending Apex Gold |
| `The Gaia ecosystem ↗` | `More · Gaia · The Observatory` | In-site threshold before leaving |

### Footer (`.foot`, `Main.dc.html` L187–216, `NavCompare.dc.html` L38, `design-docs-agy.md` L86)

- **Kept substantially unchanged:** The 5-column footer (`Explore`, `Registry`, `Signals`, `Build`, `Gaia`) and its groups/links are kept substantially unchanged from the live site (`docs/js/site-footer.js`), restyled in the new shell tokens (`atlas.css` L408–415: `--ground`, `1px solid var(--line)` top border, `--f-hud` uppercase headings, `--ink-2` links, Honor Red `.handle` on `@mbtiongson1`, and `.foot-bar` attribution `A Gaia Research project · research.gaiaskilltree.com`).

## 4. Data

- **Ledger count in `More · Proof`:** `Trust Ledger` displays `352 records, beside the evidence they sum` (`Main.dc.html` L89) from the **17 Nov 2026** snapshot of `docs/graph/ledger/data.json` (the live file generated on 2026-11-24 holds `353` rows).
- **Mount & breadcrumb inventories:** Path-depth detection reads `window.GAIA_MOUNTS` (`docs/js/mounts.js`, `15` directories today, mirrored in `site-nav.js` L24 and `site-footer.js` L26). `/en/*` breadcrumbs read `DOCS_PAGE_LABELS` (`docs/js/site-nav.js` L184–198).
- **No star count on GitHub icon:** Per `docs/js/site-nav.js` L84–86, the GitHub star link remains count-free until the repository reaches 1,000 stars.

## 5. Yggdrasil and Arbor

Per `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §2 and `../EXPERIENCE-MANIFESTS.md` §4, the header and footer stay `shared` across both worlds:

- **Lens switch mechanics (`Main.dc.html` L243–247):** Switching `.lens` toggles `data-world` (`ygg` ↔ `arbor`), fires the `.sweep` (`1.05s` `--ease-io`) transition band in destination accent hue, preserves the active `skill` and `focus` IDs across the shell, and updates `--ground`, `--line`, `--accent`, and `.sheet-list` `--d-family`.
- **Arbor omissions in `More`:** Under Arbor (`!isYggB`), **`Trust Ledger` is omitted from `More · Proof`** (`Main.dc.html` L89) per the 20 Nov 2026 founder ruling (`Trust Ledger` belongs strictly to Yggdrasil standing).
- **Hell weather contrast guard:** Under Arbor `Hell` weather (`#efece7` paper), `.lens .ln-arbor` shifts to `oklch(0.45 0.16 345)` (`atlas.css` L396) so the Arbor glyph keeps contrast on paper.

## 6. Phone

At `390 px` (`Main.dc.html` L26–30, L116–136, `atlas.css` L382–385, L410):

| Container breakpoint | Shell element | 390 px Behavior |
|---|---|---|
| `<= 1180px` | `.nav-search` | Hides `.ns-label` and `.kbd`, collapsing to a search icon button. |
| `<= 1100px` | `.lens-sub`, `.nav-links` | Hides `Standing` / `Behavior` subtitles; narrows nav button padding (`0 .6rem`). |
| `<= 980px` | `.nav-links`, `.nav-menu`, `.sheet` | Hides `.nav-links` and reveals `44×44px` `.nav-menu`; tapping opens `.sheet` (`inset: 64px 0 0 0`) with 12 vertical `52px` buttons (`Home`..`About`) + `"The Tree lens stays in the header at every width."` |
| `<= 560px` | `.brand-word`, `.nav-search`, `.nav-gh` | Hides wordmark, search button, and GitHub star icon so the Diamond Seal, compact `.lens`, and `.nav-menu` fit comfortably at `390 px`. |
| All widths | `.foot-grid` | `repeat(auto-fit, minmax(min(150px, 100%), 1fr))` stacks footer columns cleanly without overflow. |

## 7. Accessibility and motion

Shared rules live in `../MOTION-AND-ACCESS.md` (forthcoming under `#2484`). Shell-specific requirements:

- **ARIA & landmarks:** `<header class="nav">` wraps `<nav class="nav-links" aria-label="Primary">` with `aria-current="page"`; `More` uses `aria-expanded` + `aria-controls="more-panel"`; `.lens` uses `role="group" aria-label="Tree lens"` with `aria-pressed` on both buttons; `.sr-only` `aria-live="polite"` region (`Main.dc.html` L140, L246) announces lens switches and confirms the selected skill is kept; `.sheet` uses `role="dialog" aria-label="Site menu"`. All interactive controls meet `>= 44px` height (`52px` in `.sheet-list`).
- **Motion & reduced motion:** `.more-panel` (`enter .35s`), `.sheet` (`enter .3s`), `.sweep` (`1.05s`), and R1 glyph morph (`600 ms` expo-out) collapse to instant transitions under `prefers-reduced-motion: reduce` (`atlas.css` L358–360, `rive-claude-local.md` L49).

## 8. Entrypoints

Per `docs/agents/design-entrypoints.md`, `docs/agents/frontend-known-issues.md`, and `docs/agents/fixed-nav-clearance.md`:

- **Guard D (`scripts/check_nav_mounts.py`):** Every `docs/<section>/` subdirectory using `site-nav.js` or `site-footer.js` MUST appear in `window.GAIA_MOUNTS` (`docs/js/mounts.js`, kept in sync with inline fallbacks in `site-nav.js` and `site-footer.js`), and every page loading `site-nav.js` MUST load `mounts.js` first. Adding directories for `Tree Explorer` or `Observatory` (or `Leaderboard` if given a subdir) requires adding their segment names to `mounts.js` (`NavCompare.dc.html` L97).
- **Fixed-nav clearance ladder:** Live `#site-nav` is `position: fixed` (~58 px) and prototype `.nav` is `position: sticky` (64 px). Every top-level body-child page container continues to enforce **`5rem` (80 px) base**, **`6rem` (96 px) desktop thin strips**, and **`8rem` (128 px) desktop full-page shells** (`docs/agents/fixed-nav-clearance.md`). Never add global `body { padding-top }` (breaks full-bleed hero) or negative-margin hacks.
- **Cache-busting & DOM-XSS:** `scripts/build_docs.py::build_html_cache_busting()` updates `?v=` on `mounts.js`, `site-nav.js`, and `site-footer.js`; DOM updates in `site-nav.js` and `site-footer.js` must avoid dynamic `innerHTML` interpolation (`scripts/check_html_sinks.py`).

## 9. Bridge and deferred states

Per `docs/agents/deferred-surface-convention.md`:

- **Template-tagged `More` links (`Main.dc.html` L25, L82, L99–100, L107):** `Starless index`, `Trending`, `GitHub badges`, and `API reference` carry `data-state="template"` (`· template` HUD label), indicating live routes whose redesigned layouts remain deferred (`Reports.dc.html`, `Docs.dc.html`, `States.dc.html`).
- **Deferred routing & manifest binding:** Runtime `?tree=arbor` vs `/tree/arbor` URL persistence and modular Experience Manifest loading (`../EXPERIENCE-MANIFESTS.md` §6) await the post-review wiring handoff (`#2464`).

## 10. Assets

Asset references align with `Handoff.dc.html`, `image-assets-codex-sol.md`, `rive-claude-local.md`, and `prototype/BLOBS.md`:

| Asset ID / Path | Role | Details | Stamp state | Fallback |
|---|---|---|---|---|
| **R1** (`lens-glyph.riv`) | Morph `.ln-ygg` ↔ `.ln-arbor` | `18`, `24`, `48 px` artboards; `600 ms` expo-out; 2 token-bound color slots (`#2483`) | **On hold** (Opus-only per 2026-11-26 ruling; fallback static SVGs ship) | Static SVGs (`Main.dc.html` L61, L65) |
| `docs/assets/marks/diamond-seal.svg` (`icons.svg#seal-diamond`) | Canonical `26–28 px` header seal | Single diamond + EB Garamond SemiBold `G` (prototype's extra inner square is not requested) | Approved & unchanged | Inline SVG (`site-nav.js` L43) |
| `docs/assets/world-tree/yggdrasil-backdrop-941.webp` | Live `.footer-roots` backdrop | Used in `docs/js/site-footer.js` L41 (omitted in prototype `.foot`) | Approved & unchanged | Solid `--ground` footer |

## 11. Open questions

1. **28 px nav use of A5 keystone:** `image-assets-codex-sol.md` L220–221 and `design-docs-agy.md` L158 ask whether rendered 3D Diamond Seal **A5** (`st-redesign-a5-keystone-{ygg,arbor}`) stays scoped to The Observatory dome (`90–160 px`) or also replaces the 28 px nav seal later; deferred and not requested in A5.
2. **Deep-link routing (`?tree=arbor` vs `/tree/yggdrasil` & `/tree/arbor`):** `NavCompare.dc.html` L97 notes `?tree=arbor` as the interim deep link until `/tree/arbor` or subdomain routing (`GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §1) is ratified (`#2464`).
3. **R1 Rive on hold (`#2483`):** `lens-glyph.riv` is **On hold** (Opus-only per 2026-11-26 ruling); static SVGs (`Main.dc.html` L61, L65) ship as the approved fallback.
4. **Live shell items omitted from prototype header/footer:** Wiring must reconcile live `site-nav.js`'s `.nav-era-stamp` (`IV`) and `/en/*` `.nav-breadcrumb`, plus `site-footer.js`'s 6-heading `.footer-rail`, `#copyAgentFooterBtn` (`Copy Page`), and `.footer-roots` backdrop with the prototype's 5-column `.foot-grid`.

## 12. Acceptance

A later wiring PR touching `site-nav.js`, `site-footer.js`, or `mounts.js` passes when verified at `1440 px` and `390 px` in both worlds:

1. **Desktop (`1440 px`):** Header shows Diamond Seal + wordmark, 5 uniform links (`Explore`, `Skills`, `Leaderboard`, `Evidence`, `Docs`) + `More`, Search `⌘K`, outline GitHub star icon (no `#fbbf24` gold pill), and `.lens` (`Yggdrasil · Standing` / `Arbor · Behavior`). Opening `More` shows 4 columns (`Registry`, `Proof`, `Signals`, `Gaia`); `Trust Ledger` validates the live record count from `docs/graph/ledger/data.json` (`352` strictly as the `17 Nov 2026` prototype fixture baseline) with an explicit unavailable/empty fallback state, rendering in Yggdrasil and hiding in Arbor.
2. **Phone (`390 px`):** `.brand-word`, `.nav-search`, `.nav-gh`, and `.lens-sub` collapse cleanly; `.lens` remains accessible in the header; `.nav-menu` (`44×44px`) opens `.sheet` (`role="dialog"`) with `52px` destination buttons; footer columns stack without overflow.
3. **Lens continuity, clearance & guards:** Switching `.lens` announces the active Tree via `aria-live="polite"`, preserves selected Skill ID, and sweeps cleanly (`150 ms`/instant under reduced motion); all body-child containers clear the header on the `5rem`/`6rem`/`8rem` ladder; `python scripts/check_nav_mounts.py`, `python scripts/check_html_sinks.py`, and `npx -y tsx scripts/lexicon/check-lexicon.ts` exit 0.
