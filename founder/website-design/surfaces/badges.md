# Surface: Badges (states only)

**Prototype boards:** `founder/handovers/2026-11-20-skill-tree-redesign/prototype/project/States.dc.html` (L84, L86 — states only), plus `Share.dc.html` (L123–135, L194–201, L287, L313–317) for README snippet handoff
**Live route today:** `/badges/` (`docs/badges/index.html`, `docs/badges/registry.json`, `docs/badges/_assets/<handle>/*.svg`, `docs/badges/samples/rank-*.svg`, `docs/badges/powered-by-gaia.svg`, `docs/badges/not-found.svg`, `worker/index.js`, `scripts/generateBadges.py`, `scripts/validate_redaction.py`, `src/gaia_cli/redaction.py`)
**Related issues:** `#1326` (A2 stage art), `#1817` (outbound README badge provisioning), `#2482` (A2 asset handoff), `#674` / `#675` (`renderRows()` fix)
**Status:** Design-intent specification for the approved **20 Nov 2026** prototype (**17 Nov 2026** data snapshot). **States only in this pass; full `/badges/` page redesign awaits A2 stage art. Docs only; no production wiring is authorized here.**

---

## 1. Purpose

Contributors visit `/badges/` to look up their handle, preview their earned `2★+` SVG badges (`handle.svg`, `rank.svg`, `skills.svg`, per-skill `<slug>.svg`, and `-seal.svg` variants), and copy `README.md` Markdown snippets — or inspect the `1★` cutover boundary and `validating…` / generic `powered-by-gaia.svg` states. In this redesign pass (`Brief.dc.html` L94, `design-docs-agy.md` L84), **only the badge states (`1★` cutover and `Share.dc.html` README handoff) are redesigned** while the full `/badges/` bench layout waits for **A2** stage art (`#1326`, `#2482`).

---

## 2. Today

- **Core generator page (`docs/badges/index.html`, lines 1–1915):** Uses legacy `Variation 3 · The Seal Bench` (`docs/css/tokens.css`, `docs/css/styles.css`, `docs/css/plaque.css`, `docs/assets/ascension-overdrive/haze.webp` placeholder backdrop). Features a handle search + fuzzy autocomplete (`#bd-handle`), `specimen` sampler (`SAMPLER_RANKS`, `CLAIM_RANK` pinned at `1★`), `HONESTY_MODE = true` pill (`ON`), repo radio picker, multi-skill picker (`buildSkillOptions` sorting rank descending, Unique before Suite), `Include in README` checkboxes + `Hide "Gaia"` (`localStorage` `gaia.badges.sealOnly`), live `README.md` simulator, `One-liner` / `Per line` copy rows, `9`-slot rank ladder (with `aov4-*-badge.webp` seals and `./samples/rank-*.svg`), `Three impressions`, and `powered-by-gaia.svg`.
- **Static SVG & Worker pipeline (`scripts/generateBadges.py`, `worker/index.js`, `docs/CLOUDFLARE-SETUP.md`):** Generates `28px`-tall camo-safe SVGs into `docs/badges/_assets/<handle>/` (3-segment path so `worker/index.js` can intercept 2-segment `/badges/<handle>/<file>.svg?repo=...` when `HONESTY_MODE` is `false` and return `docs/badges/not-found.svg` `"validating…"` on repo mismatch) plus `docs/badges/registry.json` (`schema: "gaia-badges-registry/2"`).
- **What is dated (`Brief.dc.html` L94):** Uses the placeholder `haze.webp` background and legacy `.process-page` / `.plate-spec` chrome (`#1326`), and does not yet share `.atlas` tokens or the `States.dc.html` `1★` cutover state panel.

### Four Load-Bearing Live Invariants (`docs/agents/frontend-known-issues.md` L5–22)

1. **`docs/badges/index.html` is a core page (`renderRows()` destructuring, PR #675 / #674):** `renderRows()` (`docs/badges/index.html` L1092–1093; cited at `~L1378` in `docs/agents/frontend-known-issues.md` L9) reads `currentState` fields via destructuring (`handle, selectedRepo, hasRank, hasSkills, hasHandle, linkTarget, pickedFiles, namedSkills`). Any new field used inside `renderRows()` **MUST** be added to that destructuring — or defined with `const <field> = currentState.<field> || <default>` — before use; silent `ReferenceError`s blank all badge output with no visible error. **Verification rule:** after any edit to `docs/badges/index.html`, manually verify `https://gaiaskilltree.com/badges/?u=mattpocock&s=grill-me` renders badge markdown before merging.
2. **1★ cutover / redaction invariant (`1★` skills exist, `1★` badges do not):** A contributor whose every named skill is `<= 1★` (Awakened / pre-named / demoted) is a legitimate registry citizen (`registry/named/<handle>/`), but receives **no** `docs/badges/_assets/<handle>/` directory, **no** OG card, **no** per-skill SVG, and **no** entry in `docs/badges/registry.json`. Cutover is **`2★` ("Named")**. Enforced at generation via `is_redacted()` in `src/gaia_cli/redaction.py` (`REDACT_AT_OR_BELOW = 1`), `scripts/generateBadges.py` (`collect_contributors()`, `prenamed_contributor_handles()`, `write_user_badges()`, `build_registry()`), and verified across static surfaces by `scripts/validate_redaction.py` (with `REDACTION_BADGE_DIR_EXEMPTIONS` documented at L57–66).
3. **Auto-sync NEVER touches `docs/badges/`:** `.github/workflows/sync-artifacts.yml` (L118–132, L237–245) runs `git checkout HEAD -- docs/badges/_assets/ docs/badges/registry.json` after `gaia dev docs`, discarding any runner-produced badge regen so stale `gaia pull` snapshots can never wipe live CDN-served SVGs. Badges update **only** via human-reviewed `infra/badge-*` PRs.
4. **Badge drift is warn-only in `gaia dev docs --check`:** `scripts/build_docs.py` (L2326–2363) prints `::warning::docs/badges/ is stale` without failing the `--check` exit code (and honors `[skip-badge-check]` in the HEAD commit message).

---

## 3. Approved design

**Scope limit (`Brief.dc.html` L94, `design-docs-agy.md` L84):** Candidate **A2** (`st-redesign-a2-hall-stage`, `gaia-research` #338 Terra PASS) awaits Phase I preview stamp (production `main` keeps `haze.webp` until stamped; full `/badges/` restyle remains deferred to its own design pass). This pass specifies **states only**:

1. **1★ cutover / redacted badge state (`States.dc.html` L84, L86):**
   - Renders the `1★` Awakened medallion (`aov4-c1-suite-awakened` / `/_blob/a683094ec451ed1421d6e3c772818798`, `64×64px`) muted at **`opacity: .35; filter: grayscale(1)`** beside `.h4` **`"1★ skills have no badge"`** and `.small` body copy: **`"Badges start at 2★. A 1★ skill's badge request shows this state instead of an image."`**
   - Never displays a broken image, never fabricates a `handle.svg` / `<slug>.svg` URL for a `<= 1★` skill, and never leaks a redacted contributor handle.
2. **Share plaque README badge snippet handoff (`Share.dc.html` L119–135, L194–201, L287, L313–317):**
   - Inside Yggdrasil standing Share modals (`Home`, `Hall of Heroes`, `Skills · Specimens`, `Skill Dossier`), confirming `"Are you @<handle>?"` opens `.readme.chrome` (`Add to your README.md`) with:
     - **`< 2★` guard (`noBadge`, `L126`):** Displays `"1★ skills have no badge. Badges start at 2★, so this README panel unlocks when the skill is named."`
     - **`2★+` (`hasBadge`, `L127–130`):** Sanitizes and mounts the real SVG from `docs/badges/_assets/<handle>/<slug>.svg` inside `.badge-box`, provides copyable Markdown (`[![Gaia](https://gaiaskilltree.com/badges/_assets/<handle>/<slug>.svg)](https://gaiaskilltree.com/u/<handle>/)`), notes repository scoping, and links `Get all your badges →` (`toBadges`) to `/badges/`.
3. **Outbound README badge provisioning (`#1817`, `.agents/skills/gaia-badge-provision/SKILL.md`):**
   - Human-gated outbound campaign PRs provision only eligible `2★+` Named Skill badges (`skillsByRepo[repo]`) using static Honesty Mode URLs (`https://gaiaskilltree.com/badges/_assets/<handle>/<filename>.svg?repo=<owner>/<repo>`), never handle/rank/count badges and never claiming repo-ownership authentication (deferred to `#494`).

---

## 4. Data

- **Badge manifest & SVGs (`scripts/generateBadges.py`, `docs/badges/registry.json`, `docs/badges/_assets/`):** Built from `docs/graph/named/index.json` (`17 Nov 2026` snapshot in prototype `BLOBS.md` L10 `/_blob/42c70ced95d3d825de36f2ef46d51ca5` built by `prototype/tools/hall_data.py` from `docs/api/v1` and `docs/badges/`). `registry.json` (`gaia-badges-registry/2`) mirrors `generatedAt` from `NAMED_JSON` and emits only non-redacted (`>= 2★`) contributors and public skills.
- **Missing / mismatch / offline states:** Unknown `?repo=` under Worker mode (`HONESTY_MODE = false`) returns `docs/badges/not-found.svg` (`"validating…"`, HTTP 200); empty handle or unbadged (`<= 1★`) lookup on `/badges/` displays `"No badges yet for @<handle>"` + Codex link (`docs/badges/index.html` L1513); `Share.dc.html` L200 displays `"Badge preview unavailable offline"` if the SVG fetch fails.

---

## 5. Yggdrasil and Arbor

Per `../EXPERIENCE-MANIFESTS.md` §4B, **Badges** is **`tree-owned`** (standing-gated) in Yggdrasil and **`omitted`** in Arbor:

- README badges encode Yggdrasil star ranks (`1★`–`6★`), Suite/Unique forks (`4★+`), Origin gold handles (`ORIGIN_GOLD`), and the `2★` Named cutover (`generateBadges.py` L210–236, L697–703).
- Arbor holds no stars, no rank ladders, and no prestige badges (`founder/ARBOR-DESIGN.md` §5, `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §2). Under `[data-world="arbor"]`, `Share.dc.html` and badge prompts do not appear.

---

## 6. Phone

At `390 px` (`States.dc.html` L19, `Share.dc.html` L66, L84, `docs/badges/index.html` L234):

- `States.dc.html` `.sgrid` collapses from 2 columns to `minmax(0, 1fr)` at `<= 900 px`; inside the `1★` cutover cell, the `64×64px` grayscale `c1` medallion aligns cleanly beside the stacked `.h4` + `.small` explanation without overflow.
- `Share.dc.html` `.readme.chrome` narrows to `width: min(440px, calc(100% - 2rem))` above `.sh-bar` (`bottom: 86px` at `<= 640 px`) with scrollable `.badge-box` and wrapped `.code code` (`overflow-wrap: anywhere`).
- Live `docs/badges/index.html` `.bd-gen-layout` collapses from 2 columns to `1fr` at `<= 820 px`, keeping `min-width: 0` overflow guards on `.usp-cmd` (`L229–233`).

---

## 7. Accessibility and motion

Shared rules live in `MOTION-AND-ACCESS.md` (planned `#2484` deliverable, `../README.md` §4) and `../DESIGN-SYSTEM.md` §6.15–16:

- **Screen-reader & image labels:** The `1★` cutover medallion in `States.dc.html` L84 carries `alt=""` so assistive tech reads the explicit `"1★ skills have no badge"` heading and `"Badges start at 2★..."` explanation rather than a duplicate image label; generated SVGs in `generateBadges.py` L392–393 include `role="img"`, `aria-label`, and `<title>`.
- **Non-color encoding & motion:** `1★` cutover pairs `opacity: .35; filter: grayscale(1)` with explicit text copy; copy buttons and `HONESTY_MODE` pill provide explicit text states (`ON`/`OFF`, `Copy`/`Copied`). Under `prefers-reduced-motion: reduce`, `docs/badges/index.html` L560 disables transitions (`atlas.css` L358–360 in the redesigned shell).

---

## 8. Entrypoints

Per `docs/agents/design-entrypoints.md` and `docs/agents/fixed-nav-clearance.md`:

- **Main nav & `More` (`Main.dc.html` L100, `docs/js/site-nav.js` L74):** Live `site-nav.js` places `GitHub Badges` in the primary bar; in the redesign (`Main.dc.html` L100), it moves into `More · Signals · GitHub badges` tagged `data-state="template"` (`· template`) until the full `/badges/` layout lands after **A2**.
- **Footer & Share cross-links (`Main.dc.html` L196, `docs/js/site-footer.js` L72, `Share.dc.html` L130):** Footer `Registry` (live `Discover`) retains `GitHub badges`; `Share.dc.html` `.readme` panel links `Get all your badges →`, and live `hoh-modal.js` L594 links `/badges/?u=<handle>&s=<slug>`.
- **`docs/js/mounts.js` & cache-busting:** `'badges'` is registered at `docs/js/mounts.js` L11 (Guard D); `docs/badges/index.html` loads `mounts.js` before `site-nav.js` (L583–584), clears the fixed nav via `.process-hero` (`padding-top: 6rem` at L49 — note `profile-back-row` inside `<main>` at L587 sits cleanly without negative-margin hacks), and is registered in `scripts/build_docs.py::build_html_cache_busting()` (L731).

---

## 9. Bridge and deferred states

Per `docs/agents/deferred-surface-convention.md`:

- **Deferred `/badges/` page redesign (`#1326`, `#2482`, `Main.dc.html` L100):** `Main.dc.html` marks `GitHub badges` with `data-state="template"` (`· template`). Full redesign of `docs/badges/index.html` into `.atlas` awaits **A2** stage art (`st-redesign-a2-hall-stage`).
- **Build-time `HONESTY_MODE` (`docs/badges/index.html` L923, `#494`):** Remains `true` (`ON`) until Cloudflare Worker `?repo=` routing and OAuth ownership hardening (`#494`) are active; `Share.dc.html` L287 also emits direct `/badges/_assets/<handle>/<slug>.svg` URLs.

---

## 10. Assets

| Asset ID / Path | Role on `/badges/` | Source / Format | Stamp state | Fallback |
|---|---|---|---|---|
| **A2** (`st-redesign-a2-hall-stage`) | Planned `/badges/` page backdrop (`#1326`, `#2482`, `Handoff.dc.html` L64) | `2560×1440` & `900×1200` WebP (`image-assets-codex-sol.md` L128) | **Candidate** (Terra PASS, `gaia-research` #338; preview stamp pending) | `docs/assets/ascension-overdrive/haze.webp` (live) |
| `a683094ec451ed1421d6e3c772818798` | `1★` cutover grayscale specimen (`64×64px`, `States.dc.html` L84) | `docs/assets/ascension-overdrive/aov4-c1-suite-awakened-badge.webp` | Approved & unchanged | `"1★ skills have no badge"` text |
| `42c70ced95d3d825de36f2ef46d51ca5` | Prototype badge SVG map (`Share.dc.html` L157, `BLOBS.md`) | `prototype/tools/hall_data.py` from `docs/api/v1` + `docs/badges/` | Approved snapshot | `"Badge preview unavailable offline"` |
| `docs/badges/{powered-by-gaia,not-found,samples/*}.svg` | Static generic, validating, and rank-ladder badges | `scripts/generateBadges.py` | Approved & generated | — |

---

## 11. Open questions

1. **A2 preview stamp & full `/badges/` redesign (`#1326`, `#2482`):** Candidate **A2** stage art (`Terra PASS`, `gaia-research` #338) awaits Phase I preview stamp (`Handoff.dc.html` L64); full `.atlas` restyle of `docs/badges/index.html` awaits stamped A2 and its own design pass.
2. **`HONESTY_MODE` & `Share.dc.html` URL reconciliation:** Aligning `Share.dc.html` L287 direct `/badges/_assets/` URLs with `docs/badges/index.html` `HONESTY_MODE` (`true` today) and future Worker `?repo=` / OAuth `#494` states.
3. **1★ cutover preview on `/badges/?u=`:** Whether `/badges/` displays the `States.dc.html` L84 grayscale `c1` cutover panel directly when a `?u=<prenamed-handle>` lookup finds only `<= 1★` registry entries.

---

## 12. Acceptance

- **States verified (`1440 px` & `390 px`, Yggdrasil):** `States.dc.html` L84 renders grayscale `c1` (`opacity: .35`) + `"1★ skills have no badge"` (`Badges start at 2★`); `Share.dc.html` `.readme.chrome` shows the `< 2★` guard for `1★` skills and the real `docs/badges/_assets/<handle>/<slug>.svg` preview + copyable Markdown for `2★+` skills; Arbor omits standing badge states.
- **Four live invariants preserved on any edit to `docs/badges/index.html`:**
  1. `renderRows()` destructures or defaults every `currentState` field used, and `https://gaiaskilltree.com/badges/?u=mattpocock&s=grill-me` renders badge markdown after editing.
  2. `1★` skills/contributors receive zero `_assets/`, `registry.json`, or OG artifacts (`python scripts/validate_redaction.py` exits `0`).
  3. `.github/workflows/sync-artifacts.yml` continues discarding runner changes to `docs/badges/`.
  4. `gaia dev docs --check` continues treating badge drift as warn-only.
- **Guards:** `python scripts/check_nav_mounts.py` and `npx -y tsx scripts/lexicon/check-lexicon.ts` exit `0`.
