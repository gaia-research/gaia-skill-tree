# Surface: About

**Prototype board:** `founder/handovers/2026-11-20-skill-tree-redesign/prototype/project/About.dc.html` (hosted in `Main.dc.html`; Round 3 notes in `Brief.dc.html` L97, L176; `prototype/README.md` L84)
**Live route today:** `/about.html` (`docs/about.html`, tally hydrated by `scripts/build_docs.py::build_about_stats()`)
**Related issues:** None directly assigned (`founder/handovers/2026-11-20-skill-tree-redesign/design-docs-agy.md` L83)
**Status:** Design-intent specification for the approved **20 Nov 2026** prototype (**17 Nov 2026** data snapshot). **Docs only; no production wiring is authorized here.**

---

## 1. Purpose

Visitors come to **About** (`/about.html`) to read the founder's story, understand why Gaia Skill Tree exists as a permanent public registry rather than a marketplace, inspect the guarantees that keep the record forkable and auditable, and find how to contribute a repository or contact the founder. They leave with verified attribution context, the four-command CLI contribution flow, and links to docs, GitHub, and the Gaia Research ecosystem explainer.

---

## 2. Today

- **Live page (`docs/about.html`, lines 1–1310):** Static HTML page mounting `#site-nav` (`docs/js/mounts.js`, `docs/js/site-nav.js`) and `#site-footer-mount` (`docs/js/site-footer.js`), hydrated at `DOMContentLoaded` by `docs/js/rank-badge.js` on `.rank-slot` elements (`v9.5.1`). Contains all six founder plates (`Plate I` Frontispiece through `Plate VI` Timeline & Contact), the ecosystem disambiguation note (`research.gaiaskilltree.com/about`), and the closing Diamond Seal colophon.
- **Automated tally (`scripts/build_docs.py::build_about_stats()`, L399–473):** Rewrites the region between `<!-- gaia:about-tally-start -->` and `<!-- gaia:about-tally-end -->` from `registry/gaia.json` and `registry/named-skills.json` (`318` generic refs, `271` origin skills, `78` contributors, `3` Ultimates, `254` evidence entries in `v9.5.1`).
- **What is dated (`Brief.dc.html` L97, `docs/agents/fixed-nav-clearance.md` L32):** Uses page-local `.ab-frontis-eyebrow` / `.ab-plate-mark` eyebrows, the legacy `.profile-back-row` negative-margin clearance wrapper (`docs/about.html` L920–925), legacy `docs/css/styles.css` variables (`--bg`, `--text`, `--muted`, `--border`, `JetBrains Mono`), and viewport `@media` rules rather than the `.atlas` container-query shell and Layer 2 world tokens.

---

## 3. Approved design

Composed inside the shared `.atlas` shell (`../DESIGN-SYSTEM.md`) beneath the `64px` sticky `.nav` (`Main.dc.html` L182–184). **Every plate of the live About page is carried over word for word** (`Brief.dc.html` L97, L176; `About.dc.html` L104–222):

1. **Plate I — Frontispiece (`.ab-front`, `minmax(0, 17rem) minmax(0, 1fr)`, `About.dc.html` L104–120):**
   - **Left column:** `240×240px` square portrait `.ab-portrait` (`docs/assets/mbtiongson1-avatar.jpg` / `/_blob/f3c4a78f650495709742b34c13ba9ba9`, `1px solid var(--accent-line)`, `5px` `--accent-wash` ring) above `.ab-meta` (`Plate: I`, `Role: Founder, Maintainer`, `GitHub:` **Honor Red** `@mbtiongson1`, `LinkedIn: marcus-tiongson`).
   - **Right column:** `.plate` (`About Gaia · Plate I`), `.ab-name` (`Marcus B. Tiongson`), `.ab-role` (`Founder & Maintainer of Gaia, the open, evidence-backed atlas of agent capabilities.`), and quoted `.ab-statement`.
2. **Ecosystem disambiguation strip (`.ab-eco`, `About.dc.html` L122–124):**
   - `2px` `--research-blue` (`#38bdf8`) left-bordered note directing visitors to `https://research.gaiaskilltree.com/about` for how Skill Tree, Research, and Skill Heaven (housing Skill Zero and Skill Hell) relate.
3. **Plate II — On the Record Today (`.ab-sec`, `About.dc.html` L126–141):**
   - `.plate` (`II · On the Record Today`), `.ab-h` (`A registry, not a marketplace.`), 5-cell `.ab-tally` grid (`Generic refs`, `Origin skills`, `Contributors`, `Ultimates` in `--apex-gold`, `Evidence entries`), `registry/gaia.json` source note, and the two verbatim `.ab-prose` paragraphs on permanent public attribution.
4. **Plate III — What Makes It Last (`.ab-sec`, `About.dc.html` L143–153):**
   - `.plate` (`III · What Makes It Last`), `.ab-h` (`Built so the record outlives the repo.`), `.ab-lede`, and 2-column `.ab-trust` grid enumerating the four guarantees (`i.` timeline event per change + build Transparency Gate, `ii.` open forkable `registry/gaia.json` + JSON schema, `iii.` commit history per origin skill, `iv.` versioned releases with pre-commit lockstep).
5. **Plate IV — Why These Names (`.ab-sec`, `About.dc.html` L155–176):**
   - `.plate` (`IV · Why These Names`), `.ab-h` (`The tools that taught Gaia what to keep.`), intro `.lede`, and `.ab-names` list (`.ab-ent`, `minmax(0, 20rem) minmax(0, 1fr)`): each `.ab-card` pairs a `56px` `.ab-av` avatar (or `.ab-mono` initial fallback), **Honor Red** `.ab-handle`, `--apex-gold` rank string, skill title, and `.ab-src` link beside the developer's verbatim `<blockquote class="ab-quote">` (`@pbakaus`, `@mattpocock`, `@garrytan`).
6. **Plate V — Contribute (`.ab-sec`, `About.dc.html` L178–195):**
   - `.ab-contrib` (`1fr 1fr`) pairing `.plate` (`V · Put your work on the record`), `.ab-cta-h` (`Bring a repo. Earn a name.` with `name` in `--honor-red`), three action controls (`Register your repo` `.btn-solid`, `View on GitHub` `.btn-ghost`, `Read the curation process` `.btn-ghost`), and the `~/your-repo` `.ab-shell` `.code` terminal (`gaia init --user <your-handle>`, `gaia scan`, `gaia appraise`, `gaia push`).
7. **Plate VI — Timeline & Contact + Colophon (`About.dc.html` L197–221):**
   - `.plate` (`VI · How I Got Here`), `.ab-h` (`A decade across IT, EdTech, and AI.`), `.ab-lede`, ordered 8-entry `.ab-tl` timeline (`2013–2019` through `Aug 2026` `.now`, `9px` rotated diamond markers), `.ab-pills` contact rail, and `.ab-close` Diamond Seal colophon (`The record is open. Read it.`).
   - **Production email link invariant (`Brief.dc.html` L176, `prototype/README.md` L84, `About.dc.html` L216):** The founder's email address (`mailto:marco.tngsn@gmail.com` in `docs/about.html` L1266–1269) is **intentionally omitted** from the prototype `About.dc.html` (which renders a non-link `.ab-pill` `"Email · as on the live page"` with an explanatory `title`) and **must be kept in production**.

---

## 4. Data

- **Registry tally (`About.dc.html` L129–136, `prototype/README.md`):** On the **17 Nov 2026** snapshot (`registry/gaia.json` `v9.5.0` / `docs/graph/gaia.json` and `docs/graph/named/index.json`), Plate II displays `317` generic refs, `270` origin skills, `78` contributors, `3` Ultimates (`>= 5★`), and `254` evidence entries. Production `scripts/build_docs.py::build_about_stats()` updates those five counters and version link in `docs/about.html` (`318` / `271` / `78` / `3` / `254` at `v9.5.1`).
- **Plate IV avatars (`/_blob/b5829cd5ed954bed364b2ca99692d4dd`, built by `prototype/tools/fixtures_v2.py`):** Supplies avatars from the **17 Nov 2026** snapshot for `@pbakaus`, `@mattpocock`, and `@garrytan` (`About.dc.html` L226–243).
- **Missing state:** When a Plate IV avatar fails or is absent in `d.avatars`, `About.dc.html` renders the `.ab-mono` uppercase initial circle (`56px`, `L164`) rather than a broken image.

---

## 5. Yggdrasil and Arbor

Per `../EXPERIENCE-MANIFESTS.md` §4B, **About** is **`shared`** across both Trees (`About.dc.html` L102 `data-world="{{world}}"`):

- **Layer 2 world & display voice adaptation:** Switching between Yggdrasil and Arbor updates `--ground`, `--line`, `--accent`, `--accent-ink`, `.plate` diamond vs. dash separators (`../DESIGN-SYSTEM.md` §6.1), and display typography (`EB Garamond` weight `500` in Yggdrasil vs. condensed `Bricolage Grotesque` weight `600`, `font-stretch: 75%` in Arbor) on `.ab-name`, `.ab-h`, `.ab-cta-h`, `.ab-tally dd`, and `.ab-tl h3`.
- **Prose & quote voice overrides (`About.dc.html` L29, L31, L47, L68):** Under `[data-world="arbor"]`, `.ab-role`, `.ab-statement`, `.ab-prose p`, and `.ab-quote` shift from `EB Garamond` to `var(--f-ui)` (`Bricolage Grotesque`) so body storytelling matches Arbor's technical voice.
- **Layer 1 invariants:** Founder story copy, `--honor-red` (`#ef4444`) on contributor handles, `--apex-gold` (`#fbbf24`) on `Ultimates` count and Plate III numerals, and `--research-blue` (`#38bdf8`) on the `.ab-eco` strip remain unchanged in both worlds.

---

## 6. Phone

At `390 px` (`About.dc.html` L20, L39, L51, L59, L71, L88–93):

| Container breakpoint | Element | 390 px Behavior |
|---|---|---|
| `<= 860 px` | `.ab-contrib` | Collapses `1fr 1fr` to `minmax(0, 1fr)` (copy + CTAs above terminal `.code` block). |
| `<= 760 px` | `.ab-front`, `.ab-trust`, `.ab-ent` | Each collapses from 2 columns to `minmax(0, 1fr)`; `.ab-portrait` and `.ab-meta` remain visible above the name/statement (unlike legacy `docs/about.html` L207–209, which hid `.ab-frontis-meta`). |
| `<= 720 px` | `.ab-tally` | Reflows 5 columns to `repeat(2, minmax(0, 1fr))` with the 5th cell (`Evidence entries`) spanning 2 columns (`grid-column: span 2`). |
| `<= 640 px` | `.ab-tl` | Moves vertical timeline line to `left: 4px`, aligns rotated diamond markers to `left: 0`, sets `1fr` layout with `padding-left: 1.75rem`, and stacks `.yr` left-aligned above `<h3>`. |

---

## 7. Accessibility and motion

Shared rules live in `MOTION-AND-ACCESS.md` (planned `#2484` deliverable, `../README.md` §4) and `../DESIGN-SYSTEM.md` §5–6. Surface specifics:

- **Landmarks & labels:** `<section aria-labelledby="...">` wraps Frontispiece (`#ab-name`), Record (`#ab-record-h`), Guarantees (`#ab-trust-h`), Names (`#ab-names-h`), Contribute (`#ab-cta-h`), and Timeline (`#ab-timeline-h`); `<aside aria-label="Where the ecosystem explainer lives">`, `<dl aria-label="Identity">`, `<dl aria-label="What is on the record today">`, `<figure aria-label="Steps to contribute">`, and `<div aria-label="Get in touch">` provide explicit context.
- **Images & links:** Founder portrait carries `alt="Marcus B. Tiongson at an immersive art installation"` (`width="240" height="240"`); Plate IV `.ab-av` thumbnails beside visible `@handle` links carry `alt=""` (`L163`); external links carry `rel="noopener"`.
- **Touch targets & reduced motion:** `.btn` and `.ab-pill` enforce `min-height: 44px`; `@media (prefers-reduced-motion: reduce)` (`atlas.css` L358–360) disables any world color/entrance transitions (replacing legacy `.ab-animate` `ab-rise`).

---

## 8. Entrypoints

Per `docs/agents/design-entrypoints.md`, `docs/agents/fixed-nav-clearance.md`, and `docs/agents/frontend-known-issues.md`:

- **Main nav & Footer (`Main.dc.html` L108, L131, L208; `docs/js/site-footer.js` L95):** In the redesign, `About` moves out of the primary top nav bar into `More · Gaia · About` (`The founder and the record`), mobile `.sheet` (`About`), and Footer `Gaia · About Gaia`.
- **Homepage & `docs/js/mounts.js` (Guard D):** Not a homepage section; root-level `docs/about.html` requires no `window.GAIA_MOUNTS` segment, and must keep loading `js/mounts.js` before `js/site-nav.js` and `js/site-footer.js`.
- **Fixed-nav clearance & cache-busting:** Wiring must retire `.profile-back-row` (`docs/about.html` L920; negative-margin anti-pattern in `docs/agents/fixed-nav-clearance.md` L32) and clear the sticky/fixed header via the standard `5rem` / `8rem` ladder. `about.html` remains registered in `build_html_cache_busting()` (`scripts/build_docs.py` L726).

---

## 9. Bridge and deferred states

Per `docs/agents/deferred-surface-convention.md`:

- **No `.wip` banner needed:** Every section of `About.dc.html` is complete; no provisional data contract or deferred topology applies.
- **Prototype email omission (`About.dc.html` L216, `Brief.dc.html` L176):** The prototype's `"Email · as on the live page"` placeholder pill is a prototype-only omission and must be replaced with the live `mailto:marco.tngsn@gmail.com` pill (`docs/about.html` L1266–1269) during production wiring.

---

## 10. Assets

| Asset / Blob | Role on `/about.html` | Source / Format | Stamp state | Fallback |
|---|---|---|---|---|
| `f3c4a78f650495709742b34c13ba9ba9` | Founder portrait (`.ab-portrait`, `240×240px`) | `docs/assets/mbtiongson1-avatar.jpg` | Approved & unchanged | Native image border/box |
| `b5829cd5ed954bed364b2ca99692d4dd` | Plate IV developer avatars (`56px` `.ab-av`) | `d.avatars` from GitHub avatars (`BLOBS.md`) | Approved & unchanged | `.ab-mono` initial circle |
| Closing seal & `icons.svg` | Colophon Diamond Seal (`About.dc.html` L221) | Inline SVG / `docs/assets/marks/diamond-seal.svg` | Approved & unchanged | Inline SVG path |

No new `A1`–`A5` or `R1`–`R3` asset requests target this surface (`Handoff.dc.html`).

---

## 11. Open questions

1. **Tally snapshot vs. live `build_about_stats()`:** Wiring retains `scripts/build_docs.py::build_about_stats()` (`<!-- gaia:about-tally-start -->`..`end`) so Plate II reflects current `registry/gaia.json` / `registry/named-skills.json` counts rather than static `17 Nov 2026` prototype numbers.
2. **Mobile `.ab-meta` and Plate IV hydration:** Confirm keeping `.ab-meta` visible on phones (`About.dc.html` L22) instead of legacy `display: none` (`docs/about.html` L208), and confirm whether Plate IV rank labels (`@pbakaus`, `@mattpocock`, `@garrytan`) stay curated text or read from `docs/graph/named/index.json`.
3. **Production email & `ab-frontis` clearance:** Ensure `mailto:marco.tngsn@gmail.com` (`docs/about.html` L1266) is preserved and `.profile-back-row` (`L920`) is retired under `docs/agents/fixed-nav-clearance.md`.

---

## 12. Acceptance

- **1440 px · Yggdrasil & Arbor:** All six plates (`I`–`VI`), the `--research-blue` ecosystem strip, and the closing colophon render word for word from `docs/about.html`; **production keeps the `mailto:marco.tngsn@gmail.com` contact pill** (`About.dc.html` omits it only in prototype); Plate II validates against current generated `build_about_stats()` counts from `registry/gaia.json` and `registry/named-skills.json` (`317` / `270` / `78` / `3` / `254` strictly as the `17 Nov 2026` prototype fixture baseline) plus explicit missing-avatar (`.ab-mono` fallback) and unavailable-data fallback states; Arbor switches Layer 2 palette and `Bricolage Grotesque` display/prose voice while keeping `--honor-red`, `--apex-gold`, and `--research-blue` intact.
- **390 px (both Trees):** `.ab-front`, `.ab-trust`, `.ab-ent`, and `.ab-contrib` stack to `1fr`; `.ab-tally` wraps cleanly (`2+2+1` span); `.ab-tl` aligns markers along the left rail without horizontal overflow; top container clears the fixed/sticky nav on the `5rem`/`8rem` ladder.
- **Checks & guards:** `python scripts/check_nav_mounts.py` and `npx -y tsx scripts/lexicon/check-lexicon.ts` exit `0`.
