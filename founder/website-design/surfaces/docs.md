# Surface: Docs (`/en/*.html`)

**Prototype board:** `founder/handovers/2026-11-20-skill-tree-redesign/prototype/project/Docs.dc.html` (`Main.dc.html`)
**Live route today:** `/en/*.html` (`13` pages: `docs/en/index.html` plus `12` topic pages; shared template targets `docs/privacy.html`, `docs/api/index.html`, `docs/badges/index.html`)
**Related issues:** [#952](https://github.com/gaia-research/gaia-skill-tree/issues/952), [#775](https://github.com/gaia-research/gaia-skill-tree/issues/775), [#2042](https://github.com/gaia-research/gaia-skill-tree/issues/2042)
**Data snapshot:** **17 Nov 2026** (`founder/handovers/2026-11-20-skill-tree-redesign/prototype/README.md`)

---

## 1. Purpose

Builders and developers come to **Docs** (`/en/*.html`) to install the Gaia CLI, initialise a profile, scan a repository for skills, propose structures to canon, and understand how taxonomy, evidence grading, fusion, and timeline audits work. They leave either with a completed 5-command first-run path or with exact CLI flags, curation procedures, and audit rules—without navigating disconnected one-off layouts (`Docs.dc.html`, `Brief.dc.html` L93, L98).

## 2. Today

Today's `/en/*.html` documentation set consists of `13` static HTML files (`docs/en/index.html`, `getting-started.html`, `cli-reference.html`, `skill-hierarchy.html`, `contributing.html`, `manual-curation-pipeline.html`, `named-skills.html`, `evidence-classes.html`, `fusion.html`, `mcp-server.html`, `share-bundles.html`, `faq.html`, and `timeline-audit.html`), styled by per-page inline `<style>` blocks, `docs/en/docs-en-shell.css`, `docs/css/styles.css`, and `docs/css/tokens.css`, with mobile drawer support via `docs/js/docs-nav-mobile.js`.

Per `Brief.dc.html` L41, L93, L98 and `docs/en/index.html`, what is dated today includes:

- **Emoji icons and identical cards (`docs/en/index.html` L428–513):** Topic cards use emoji icons (`🚀`, `⌨️`, `🔬`, `🔌`, `📦`, `❓`, `📋`), uniform `.docs-card` boxes, and `"● New"` pills across every group.
- **Inline style blocks and hidden secondary nav:** Each `/en/*.html` page carries its own `<style>` block and legacy `<nav class="docs-nav">` bar (`docs/en/index.html` L404–410, `docs/en/getting-started.html` L34–68), which `docs/en/docs-en-shell.css` L4–29 hides and offsets with `--docs-en-nav-clearance: 5rem` below `#site-nav`.
- **Breadcrumb injection in `docs/js/site-nav.js` (L181–225):** `site-nav.js` maintains a static `DOCS_PAGE_LABELS` map for `/en/*` pages and injects `.nav-breadcrumb` beside `.nav-logo` (a shell detail not reproduced in `Main.dc.html`).
- **One-off auxiliary templates (`Brief.dc.html` L98):** `docs/privacy.html`, `docs/api/index.html`, and badge documentation routes currently use separate one-off layouts rather than sharing the Docs article template.

## 3. Approved design

`Docs.dc.html` replaces the card-grid landing and per-file inline shells with two coordinated views inside `.atlas` (`../DESIGN-SYSTEM.md` §6):

### Landing view (`Docs.dc.html` L60–98)

1. **Header split (`.dh`, `7fr 5fr`):**
   - Left column: `.plate` (`Docs · gaiaskilltree.com/en · CLI 7.7`), `.h1` (`Build with Gaia`), mode-sensitive `.lede`, and search `.field` (`Search the docs`, `/` keyboard cue).
   - Right column (`.mode`): `Reading as` `.hud` label above a `.seg` segmented switch (`Builder` | `Developer`) and `.fine` explanatory note (`modeNote`).
2. **Ordered 5-step start path (`ol.path`, `Start here: five commands, in order`, L78–87):**
   - Five horizontally joined cells inside one `1px solid var(--line)` rounded container: `1 Install` (`curl … | sh`, *"Python 3.10 or newer."*), `2 Initialise` (`gaia init`, *"Your handle, permanently."*), `3 Scan` (`gaia scan`, *"Finds skills you already hold."*), `4 Propose` (`gaia push`, *"Sends structure to canon."*), and `5 See your tree` (`gaia tree`, *"Renders it locally."*). Copy follows `CONTEXT.md` vocabulary (`propose`, never self-`promote`).
3. **Topic index (`.index`, L88–96):**
   - Auto-fit columns grouped under 5 uppercase `--f-hud` headings (`Start`, `Contribute`, `Trust`, `Integrate`, `Help`). Rows are button links with bold title and `.small` summary divided by `1px solid var(--line)` hairlines—no emoji icons, no boxed cards, no `"New"` pills.
   - **Mode filtering:** `Builder` mode displays `10` topic pages with plain-language descriptions (`b`). Switching to `Developer` swaps descriptions to technical summaries (`d`, including flags, schemas, and exit codes) and reveals `2` developer-only guides: `Manual curation pipeline` (under `Contribute`) and `Timeline audit and repair` (under `Trust`).
   - **Empty search state (L95):** Prints `"No page matches \"{{q}}\". Try a command name such as scan or push."`

| Group | `Builder` & `Developer` topic entries (`Docs.dc.html` L146–159) | `Developer`-only entries |
|---|---|---|
| **Start** | `Getting started`, `CLI reference`, `Skill hierarchy` | — |
| **Contribute** | `Contributing`, `Named skills and Origin` | `Manual curation pipeline` |
| **Trust** | `Evidence and trust` | `Timeline audit and repair` |
| **Integrate** | `MCP server`, `Share bundles`, `Skill fusion` | — |
| **Help** | `FAQ` | — |

### Article view & shared templates (`Docs.dc.html` L100–142, `Brief.dc.html` L98)

- **Three-column reading grid (`.art`, `220px minmax(0, 1fr) 200px`):**
  - Left sticky `.dnav` (`top: 90px`): `← Docs home` return button plus grouped topic navigation (`Start`, `Contribute`, `Trust`, …) with `aria-current="page"` on the active article.
  - Center `.prose` (`max-width: 70ch`): `.plate` (`Getting started · about 10 minutes`), `.h1`, `.lede`, section headings (`#d-pre`, `#d-install`, `#d-init`, `#d-scan`, `#d-push`), `.note` callouts (`role="note"` with info SVG icon, e.g., Workspace Mode), `.codeblk` blocks with language label (`.lang`) and `.copy` button (`Copy` / `Copied`), conditional `Developer`-only subsections (`Install from source` + `python -m gaia_cli <command>` hint at L124–130), Honor Red `.handle` cue (`L133`), and `.pn` previous/next article buttons (`L52–55`).
  - Right sticky `.otp` (`On this page` TOC at `top: 90px` with `1px solid var(--line)` left rule).
- **Shared template coverage (`Brief.dc.html` L98):** `Privacy` (`docs/privacy.html`), `API reference` (`docs/api/index.html`), and `GitHub badges` (`docs/badges/` guide copy) inherit the Docs article template rather than maintaining bespoke one-off layouts.

---

## 4. Data

All prototype documentation counts come from the **17 Nov 2026** snapshot (`Docs.dc.html` L64, L146–159, `prototype/README.md`):

- **Topic inventory:** `Docs.dc.html` indexes `12` topic entries (`PAGES` L146–159: `10` visible in `Builder`, `+2` dev-only in `Developer`), matching the `12` topic HTML files alongside `docs/en/index.html` (`13` files total in `docs/en/*.html`).
- **Version indicator:** Prototype `.plate` displays `CLI 7.7` (`Docs.dc.html` L64); live `docs/en/index.html` L4 displays `window.GAIA_VERSION = "9.5.1"` injected into `#ver`.
- **Client-only search & missing state:** `Docs.dc.html` reads no external JSON fixture (`BLOBS.md`); landing search filters `PAGES` in memory and renders `.noHits` recovery copy when zero titles or summaries match.

## 5. Yggdrasil and Arbor

Per `../EXPERIENCE-MANIFESTS.md` §4B and `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §3, **Docs** is `shared` across both worlds:

- Switching between Yggdrasil IV and Arbor I adapts Layer 2 shell tokens (`--ground`, `--line`, `--accent-ink`, `.pl-sep` diamond vs. dash, `.dnav` active highlight, and `--d-family`/`--d-stretch` on headings).
- CLI installation, `gaia init` / `gaia scan` / `gaia push` semantics, curation procedures, and Honor Red contributor handle rules remain completely shared and never fork into an Arbor-specific install flow.

## 6. Phone

At `390 px` (`Docs.dc.html` L18, L25, L33–34, `Mobile.dc.html` L31):

| Container breakpoint | Element | 390 px Behavior |
|---|---|---|
| `<= 1100px` | `.art .otp` | Hides right `On this page` TOC; article grid shifts to `200px 1fr`. |
| `<= 900px` | `.dh`, `ol.path` | `.dh` stacks `Builder`/`Developer` `.mode` below search; `ol.path` stacks the 5 steps vertically (`1fr`) with top hairline rules and `min-height: 0`. |
| `<= 760px` | `.art .dnav` | Hides left `.dnav` rail (`display: none`), leaving `.prose` full width in `1fr`. |
| All narrow widths | `.index`, `.pn` | Topic `.index` collapses cleanly to 1 column (`Mobile.dc.html` L31). |

## 7. Accessibility and motion

Shared accessibility and reduced-motion rules live in `../MOTION-AND-ACCESS.md` (forthcoming under `#2484`). Surface-specific contracts (`Docs.dc.html` L67–140):

- **Semantics & ARIA:** `.mode` wraps `Builder` and `Developer` in `role="group" aria-label="Documentation mode"` with `aria-pressed`; search `<label class="field">` provides a visually hidden label (`Search the docs`); `.dnav` uses `aria-label="Docs"` and `aria-current="page"`; `.otp` uses `aria-label="On this page"`; callout boxes use `role="note"` with `aria-hidden="true"` on icons.
- **Reduced motion:** `Docs.dc.html` uses no continuous animations; background hover transitions obey `atlas.css` reduced-motion rules.

## 8. Entrypoints

Per `docs/agents/design-entrypoints.md`, `docs/agents/fixed-nav-clearance.md`, and `docs/agents/frontend-known-issues.md`:

- **Primary nav & `More` (`Main.dc.html` L46, L100, L107, L128):** `Docs` is one of the 5 primary top-level nav links and appears in the mobile `.sheet`. `More · Signals · GitHub badges` and `More · Gaia · API reference` carry `data-state="template"` and route into the shared Docs template.
- **Footer & Homepage (`Main.dc.html` L203–209, `Home.dc.html`):** Footer `Build` links `Docs home`, `Getting started`, `CLI reference`, and `Push a skill`; Footer `Gaia` links `Privacy`. Homepage Begin console pairs the 3-tab quick-start with Docs start-path actions.
- **`docs/js/mounts.js` & fixed-nav clearance:** `'en'`, `'api'`, and `'badges'` are registered in `window.GAIA_MOUNTS` (`docs/js/mounts.js` L11–14), and `/en/*` pages load `mounts.js` before `site-nav.js` (Guard D). Live `docs/en/docs-en-shell.css` clears the fixed nav at `5rem` (wiring must confirm `5rem`/`8rem` ladder compliance across landing and article shells).
- **Cache-busting (`scripts/build_docs.py` L679–729, `#2042`):** `build_html_cache_busting()` automatically globs every `docs/en/*.html` file (`L685–688`), so newly added `/en/*.html` pages receive `?v=` updates the day they land without manual list registration (`CLAUDE.md` / `#2042`). `privacy.html` and stamped `api/` / `badges/` pages are also covered (`L712–735`).

## 9. Bridge and deferred states

Per `docs/agents/deferred-surface-convention.md`:

- **Prototype single-article scope:** `Docs.dc.html` renders the landing index and the `Getting started` article body; the remaining `11` topic articles, plus `Privacy`, `API reference`, and `GitHub badges` (`Main.dc.html` L100, L107 `data-state="template"`), remain deferred to production wiring (`#952`, `#775`).
- **Disclosure rule:** If any auxiliary docs route ships in an interim template bridge state before full wiring completes, it must carry a `.wip-banner` (`role="note"`) linking its tracking issue.

## 10. Assets

- Inline SVG icons only (search icon, info note icon, copy interaction).
- No image packets (`A1`–`A5`) or Rive assets (`R1`–`R3`) are used or requested (`Handoff.dc.html`, `BLOBS.md`).

## 11. Open questions

1. **Builder / Developer mode persistence across pages (`Brief.dc.html` L93):** `Docs.dc.html` holds `mode` (`builder` | `dev`) in local component state; how production persists that choice across `/en/*.html` navigations (`localStorage`, URL query parameter, or per-page default) remains unsettled.
2. **Version label & breadcrumb reconciliation:** Reconciling prototype `.plate` (`CLI 7.7`) with live `window.GAIA_VERSION` (`9.5.1`) and `docs/js/site-nav.js` `/en/*` `.nav-breadcrumb` (`DOCS_PAGE_LABELS`) awaits the wiring pass.
3. **Shared template integration (`Privacy`, `API reference`, `GitHub badges`):** Exact `.dnav` group placement and URL/mount handling when `docs/privacy.html`, `docs/api/index.html`, and badge documentation share the Docs article layout (`Brief.dc.html` L98).

## 12. Acceptance

A later wiring PR for Docs passes when verified at `1440 px` and `390 px` in both Yggdrasil and Arbor:

1. **Landing (`1440 px` & `390 px`):** `.plate`, `.h1`, search `.field`, and `Builder`/`Developer` `.seg` render without emoji icons or legacy `.docs-card` `"New"` badges; 5-step start path reads in 5 columns at `1440 px` and stacks cleanly at `390 px`; `Builder` shows `10` topic entries and `Developer` reveals `Manual curation pipeline` + `Timeline audit and repair`; search filters live and renders the empty recovery message on zero hits.
2. **Article (`1440 px` & `390 px`):** `Getting started` and sibling pages render `.dnav`, `.prose` (`<= 70ch`), and sticky `.otp` at `1440 px`, hide `.otp` (`<= 1100px`) and `.dnav` (`<= 760px`) cleanly on phone, toggle `Install from source` with `Developer` mode, and copy code snippets cleanly.
3. **Cross-cutting gates & cache-busting:** Top-level containers clear the fixed/sticky nav (`5rem`/`8rem`), `build_html_cache_busting()` covers all `docs/en/*.html` via glob (`#2042`), and `npx -y tsx scripts/lexicon/check-lexicon.ts`, `python scripts/check_nav_mounts.py`, and `python scripts/check_html_sinks.py` exit `0`.
