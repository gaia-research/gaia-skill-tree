# Surface: Reports and Changelog

**Prototype boards:** `founder/handovers/2026-11-20-skill-tree-redesign/prototype/project/Reports.dc.html`, `Changelog.dc.html`
**Live routes today:** `/meta.html` (`docs/meta.html`), `/reports/` (`docs/reports/index.html`, `scripts/contentEngine/templates/archive.html.j2`, `report.html.j2`), `/trending/` (`docs/trending/index.html`, `trending.css`, `trending.js`), homepage Meta Changelog sidebar (`docs/index.html` L1253–1354, `docs/js/page-ia.js` L454–974)
**Related issues:** [#973](https://github.com/gaia-research/gaia-skill-tree/issues/973), [#2265](https://github.com/gaia-research/gaia-skill-tree/issues/2265), [#1309](https://github.com/gaia-research/gaia-skill-tree/issues/1309)
**Data snapshot:** **17 Nov 2026** (`founder/handovers/2026-11-20-skill-tree-redesign/prototype/README.md`)

---

## 1. Purpose

Visitors come to **Reports** and **Changelog** to understand *why* the registry moved—reading narrative Meta reports, automated ISO-week summaries, and rolling 7-day movement—and to audit *what* moved across every canonical and named skill timeline (`5,306` events in the **17 Nov 2026** snapshot), with filters and Markdown export.

## 2. Today

Today this surface family is split across three separate page templates plus a paginated homepage drawer (`Brief.dc.html` L89, L96):

- **`/meta.html` (`docs/meta.html`):** Standalone `.process-page` with `.profile-back-row`, centered `.process-hero`, a `24`-card boxy `.meta-report-grid` linking to `/meta/reports/*.html` with share/download/copy buttons, and a `Meta Timeline` block pointing back to `index.html#meta-report-callout`.
- **`/reports/` (`docs/reports/index.html`, `scripts/contentEngine/templates/archive.html.j2`, `report.html.j2`):** Content-engine archive of ISO-week reports (`20` issues `2026-28` through `2026-48` in `docs/api/v1/reports/index.json`). `.reports-shell` (`archive.html.j2` L42–51) clears the fixed nav at `5rem`/`8rem`. Historically, `report.html.j2` carried the reference `.wip-banner` bridge disclosure added in PR #972 for `#973` (`DESIGN.md` L328, `docs/agents/deferred-surface-convention.md`); the current `report.html.j2` template renders the full report tables without `.wip-banner`.
- **`/trending/` (`docs/trending/index.html`, `docs/trending/trending.css`, `docs/trending/trending.js`):** Separate page whose `.trending-main` clears the fixed nav at `5rem`/`6rem` (`trending.css` L7–16, `docs/agents/fixed-nav-clearance.md`), offering `7 Days` / `30 Days` tabs, an RSS feed link, a `#trending-bootstrap-banner` for `firstRun`, and spinner loading placeholders for `Trending`, `Recently Ascended`, and `Most Contested`.
- **Homepage Meta Changelog sidebar (`docs/index.html` L1315–1354, `docs/js/page-ia.js` L454–974):** A `#metaSidebar` slide-over drawer capped at `15` rows per page (`pageSize = 15`), with `7` legacy filter tabs (`All`, `Promoted`, `Named`, `Evidence`, `Added`, `Fused`, `Demoted`), a year `<select>`, and Markdown copy/download (`gaia-meta-report.md`).

## 3. Approved design

The redesign consolidates the three report templates into one editorial list grammar (`Reports.dc.html`) and promotes the Meta Changelog out of the homepage drawer into a dedicated full page (`Changelog.dc.html`, Round 3 ruling in `Brief.dc.html` L175):

### Reports (`Reports.dc.html` L32–66)

1. **Header (`.rh`) & family tabs (`.tabs`):**
   - `.plate` (`Signals · The ledger, explained · {{nReports}} meta reports in the snapshot`), `.h1` (`Reports`), `.small` intro, and `Full changelog of skills →` `.btn`.
   - Three `role="tablist"` tabs (`Report families`): **`Meta reports`**, **`Weekly`**, and **`Trending`**.
2. **`Meta reports` tab (`L45–58`):**
   - Featured latest report (`.feat` `7fr 5fr`: `{{f.date}} · featured`, `.feat-title`, explanatory note) above `.list` rows (`9rem 1fr auto`: `.hud` date, title, `Meta report` `.fine`). Clicking a report in production opens the `/meta/reports/*.html` report page, which retains its own layout (`L56`).
3. **`Weekly` & `Trending` template states (`L59–64`):**
   - **`Weekly`:** Shares the exact `date · title · family` list grammar (`archive.html.j2`); `.trend-empty` discloses that weekly issues are generated from the ledger and carry no separate layout.
   - **`Trending`:** Renders populated live rolling-window lists (`Trending`, `Recently Ascended`, `Most Contested` from `docs/api/v1/trending/`) when available, falling back to `#trending-bootstrap-banner` / loading / `.trend-empty` (`"Awaiting today's window"`, dotted `.spark`) / unavailable states only when bootstrapping, empty, or unavailable, explaining that 7-day movement recomputes daily from Trust Magnitude delta and new evidence—never a popularity score (`#1309`, `#973`).

### Changelog (`Changelog.dc.html` L66–123)

1. **Header (`.ch-head`):** `.plate` (`Registry · Full changelog of skills · {{range}}`), `.h1` (`Changelog`), `.lede`, and 3 `.ch-stat` counters (`events`, `skills touched`, `meta reports marked`).
2. **Filter & export bar (`.ch-ctl`):**
   - Search `.field` (`Search a skill or contributor`), Month jump `.ch-sel` (`All months` or `Month YYYY (N)` newest first), `Copy as Markdown` and `Download .md` (`gaia-meta-changelog.md`) `.btn-ghost` buttons, and **11 family `.chip` filters with live counts** (`All`, `Promoted`, `Demoted`, `Origin`, `Named`, `Evidence`, `Added`, `Fused`, `Trust`, `Upstream`, `Other`).
3. **Grouped chronicle (`.ch-list`):**
   - Sticky `.it-m` month headers (`top: 0`, event count sublabel), `.it-d` day dividers (`Mon DD MMM YYYY`), inline dashed `.it-r` **`Meta report` markers** inserted on report dates, and `.it-e` rows (`9.5rem 1fr 11rem`): colored `.ev-v` dot + verb (`--rank-2` Promoted, `--honor-red` Demoted, `--apex-gold` Origin, `--rank-3` Named, `--ev-silver` Evidence, `--rank-1` Added, `--tier-fusion` Fused, `--accent` Trust, `--rank-4` Upstream, `--ink-3` Other), clickable named `.sk-b` (opens Dossier) or plain `.sk-t` generic skill + `.ev-ty` kind, `.ev-dt` detail with UTC `title`, and `.ev-who` `@handle` + `22px` `.av` avatar or monogram fallback. Paginates at `120` events per click (`Show more`).

## 4. Data

All prototype counts come from the **17 Nov 2026** snapshot (`prototype/README.md`, `prototype/BLOBS.md`):

- **Changelog (`5,306` events):** Built by `prototype/tools/changelog_data.py` into `/_blob/86f35239f6827d7638f172937dcbe2b6` from `docs/graph/gaia.json` and `docs/graph/named/index.json` (the same sources `docs/js/page-ia.js` reads; post-snapshot files updated on 2026-11-24 hold `5,320` events from `2026-05-13` to `2026-11-24`).
- **Prototype action-to-family mapping (`prototype/README.md` L83, `changelog_data.py` L14–37):** `changelog_data.py` strips trailing `(gaia dev …)` notes and local filesystem paths, then sorts raw `action` values into `10` event families (shown alongside `All` in the `11` filter `.chip` controls). Per `prototype/README.md` L83, **this mapping is prototype-local and must not be copied verbatim without a shared production classifier**:

| Filter family | Dot color token (`Changelog.dc.html` L39–40) | Raw timeline `action` / detail rule (`changelog_data.py` L17–37) |
|---|---|---|
| `Promoted` (`promoted`) | `--rank-2` (`#63cab7`) | `rank_up`, `demote` with upward star arrow (`x★ → y★`, `y > x`), or `from None to N★` |
| `Demoted` (`demoted`) | `--honor-red` (`#ef4444`) | `demote`, or `rank_up`/`demote` with downward star arrow (`y < x`) |
| `Origin` (`origin`) | `--apex-gold` (`#fbbf24`) | `rank_up`/`demote` with `Origin status set to true` in `details` |
| `Named` (`named`) | `--rank-3` (`#a78bfa`) | `name` |
| `Evidence` (`evidence`) | `--ev-silver` (`#9aa6b6`) | `evidence_added`, `evidence_graded`, `evidence_removed` |
| `Added` (`added`) | `--rank-1` (`#38bdf8`) | `propose`, `add` |
| `Fused` (`fused`) | `--tier-fusion` (`#f59e0b`) | `fuse`, `suite_ref_set` |
| `Trust` (`trust`) | `--accent` (world accent) | `recalibrate_trust_magnitude`, `migrate_trust_magnitude` |
| `Upstream` (`upstream`) | `--rank-4` (`#e879f9`) | `upstream_synced`, `upstream_deprecated` |
| `Other` (`other`) | `--ink-3` | `merge`, `type_change`, `rename`, `note`, `installation_updated`, `verified`, or fallback |

- **Reports & Trending:** Meta report titles and Changelog `.it-r` report markers load from `/_blob/b5829cd5ed954bed364b2ca99692d4dd` (`fixtures_v2.py` snapshot of `docs/meta.html` / `docs/meta/reports/`). Live weekly issues read `docs/api/v1/reports/index.json` (`20` issues today); live Trending reads `docs/api/v1/trending/{7d,30d,ascended,contested}.json` and discloses lagging/bootstrapping windows truthfully (`#1309`).

---

## 5. Yggdrasil and Arbor

Per `../EXPERIENCE-MANIFESTS.md` §4A–B and `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §3:

- **Homepage vs. dedicated pages:** On the homepage (`Home.dc.html`), `Meta reports` is `tree-owned` (Yggdrasil-only, `omitted` in Arbor until Arbor characterization reports exist). The dedicated **Reports** and **Changelog** pages stay `shared` across both lenses.
- **Layer 2 vs. Layer 1 adaptation:** Switching `data-world` adapts display headings (`.feat-title`, `.list h3`, `.it-m h2` switch between `EB Garamond` and `75%` condensed `Bricolage Grotesque`), switches Changelog skill names (`.sk-b`, `.sk-t`) from italic serif to `--f-hud` monospace, and updates accent rules. Family dot semantics (`--honor-red` Demoted, `--apex-gold` Origin, `--ev-silver` Evidence, `--tier-fusion` Fused) remain Layer 1 invariants.

## 6. Phone

At `390 px` (`Reports.dc.html` L19, L24, L29; `Changelog.dc.html` L54–62):

| Container breakpoint | Surface / Element | 390 px Behavior |
|---|---|---|
| `<= 860px` | Reports `.feat` | Featured report title and summary stack `1fr`. |
| `<= 760px` | Reports `.trend-empty`, Changelog | `.trend-empty` stacks `1fr`. Changelog `.it-e` switches to 2-row grid (`"v w" / "m m"`); `.ch-act` buttons expand to `100%` width; `.sk-b` hits `44px` min-height; `.chip` rises to `40px` min-height (`44px` target in production). |
| `<= 700px` | Reports `.list article` | Date, title, and `Meta report` label stack vertically (`1fr`). |

## 7. Accessibility and motion

Shared rules live in `../MOTION-AND-ACCESS.md` (forthcoming under `#2484`). Surface specifics (`Reports.dc.html` L40–44, `Changelog.dc.html` L63, L80–91):

- **Semantics & ARIA:** Reports tabs use `role="tablist"` + `aria-selected`; `.spark` is `aria-hidden="true"`. Changelog labels search (`aria-label="Search a skill or contributor"`), month select (`aria-label="Jump to month"`), and family chips (`role="group" aria-label="Filter by kind of change"` with `aria-pressed`), hides decorative dots/avatars (`aria-hidden="true"`), and exposes full UTC timestamps via `title`.
- **Reduced motion:** `@media (prefers-reduced-motion: reduce)` disables all transitions (`Changelog.dc.html` L63; `archive.html.j2` L227–233; `atlas.css`).

## 8. Entrypoints

Per `docs/agents/design-entrypoints.md`, `docs/agents/fixed-nav-clearance.md`, and `docs/agents/frontend-known-issues.md`:

- **Nav & `More` (`Main.dc.html` L97–99, L129):** `More · Signals` links `Changelog`, `Meta reports`, and `Trending` (`data-state="template"`). Mobile `.sheet` includes `Changelog`.
- **Footer & Homepage (`Main.dc.html` L192, L200, `Home.dc.html` L505–521):** Footer `Explore` lists `Meta changelog` and `Signals` lists `Weekly reports` and `Trending`. Homepage `Meta reports` links both `Reports` (`Read the report`) and `Changelog` (`Full changelog of skills`).
- **`docs/js/mounts.js`, clearance & cache-busting:** `'reports'` and `'trending'` are in `window.GAIA_MOUNTS` (`docs/js/mounts.js` L12–13); if `Changelog` receives a `/changelog/` directory, add `'changelog'` to `mounts.js` (Guard D). All body-child shells clear the fixed nav on the `5rem`/`6rem`/`8rem` ladder (`docs/agents/fixed-nav-clearance.md`: `.reports-shell` `5rem`/`8rem`, `.trending-main` `5rem`/`6rem`). `build_html_cache_busting()` (`scripts/build_docs.py` L691–729) auto-globs `docs/reports/[0-9][0-9][0-9][0-9]-[0-9][0-9]/index.html` and covers `meta.html`, `reports/index.html`, and `trending/index.html`.

## 9. Bridge and deferred states

Per `docs/agents/deferred-surface-convention.md`:

- **Trending rolling-window lag (`#1309`, `#973`):** Until daily rolling-window artifacts are live and unified, `Reports` Tab 3 renders the truthful `.trend-empty` loading state (`Awaiting today's window`) and `More · Signals · Trending` carries `data-state="template"`.
- **Weekly & report bridge (`#973`, `#2265`):** `Reports.dc.html` Tab 2 documents the shared row template (`No weekly issue is bundled with this prototype`); any live bridge surface shipping ahead of final rendering parity must carry a `.wip-banner` (`role="note"`) linking its tracking issue (`#973` / `#1309`).

## 10. Assets

- No image packets (`A1`–`A5`) or Rive assets (`R1`–`R3`) are used or requested (`Handoff.dc.html`, `BLOBS.md`).
- Changelog renders `22px` contributor avatars from the `/_blob/b5829cd5ed954bed364b2ca99692d4dd` avatar map (`fixtures_v2.py`) with uppercase `.av` monogram fallbacks (`Changelog.dc.html` L51, L111–112).

## 11. Open questions

1. **Canonical action-to-family mapping (`prototype/README.md` L83):** Reconciling `changelog_data.py`'s 10-family classification (and path/suffix sanitization) with `docs/js/page-ia.js`'s 7-group `FILTER_GROUPS` in one canonical production module.
2. **Legacy `#meta-report` hash & `/changelog/` routing:** Whether `#meta-report` / `#meta` deep links on `/` (`docs/js/page-ia.js` L995) redirect to `/changelog/` or keep a drawer compatibility shim.
3. **Route convergence for Meta, Weekly & Trending (`#973`, `#1309`, `#2265`):** Whether `/meta.html`, `/reports/`, and `/trending/` merge into one tabbed `/reports/` hub or stay separate linked routes sharing the `Reports.dc.html` list grammar, and where RSS (`docs/api/v1/trending/feed.xml`) + per-issue JSON links sit.

## 12. Acceptance

A later wiring PR for Reports and Changelog passes when verified at `1440 px` and `390 px` in both worlds:

1. **Reports (`1440 px` & `390 px`):** `Meta reports`, `Weekly`, and `Trending` tabs switch cleanly (`aria-selected`); `Meta reports` displays featured report + list rows linking to `/meta/reports/*.html` (with loading, empty, and unavailable fallbacks); `Weekly` shares the row grammar (reading `docs/api/v1/reports/index.json` with loading, empty, and unavailable fallbacks); `Trending` renders populated live rolling-window lists (`Trending`, `Recently Ascended`, `Most Contested` from `docs/api/v1/trending/`) when available, falling back to `#trending-bootstrap-banner` / loading / empty / unavailable states only when bootstrapping, empty, or unavailable (`#1309`), with zero fabricated popularity scores.
2. **Changelog (`1440 px` & `390 px`):** Renders all events from current authoritative JSON sources (`docs/graph/gaia.json`, `docs/graph/named/index.json`, `docs/api/v1/reports/`, with `5,306` events strictly as the `17 Nov 2026` prototype fixture test expectation) plus explicit loading, empty-filter, and unavailable-source fallback states, grouped newest-first by sticky month (`.it-m`) and day, with inline `.it-r` Meta report markers, search, month `<select>`, 11 family chips with live counts, `120`-row pagination, clickable named-skill Dossier links, and working `Copy as Markdown` / `Download .md` exports.
3. **Phone, clearance & guards:** `.feat`, `.list article`, `.trend-empty`, and `.it-e` stack cleanly at `390 px`; touch targets meet `>= 44px`; body-child containers clear fixed nav (`5rem`/`6rem`/`8rem`); `npx -y tsx scripts/lexicon/check-lexicon.ts`, `python scripts/check_nav_mounts.py`, and `python scripts/check_html_sinks.py` exit `0`.
