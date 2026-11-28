# P1-WEB — November 2026 website closeout

## Update 4: port the stamped design into production (ready for review)

Brief: `lanes/P1-WEB.update-4.md`. Branch `design/nov26-atlas` off `dev/november-2026-cosmetics` @ `cd6a2809e`. Seat: one Claude Code session, `claude-fable-5-2`, medium effort, Herdr tab `nov-atlas`; no subagents. Status: **IN PROGRESS** (shell and Home landed; the other boards follow). PR not yet opened.

### How the port is built

- `docs/css/atlas.css` is the prototype's `atlas.css`, scoped to `.atlas`, with every hex mapped to a token. Layer 1 stays in `tokens.css`/`styles.css`; layer 2 stays in `shell-lens.css`.
- One set of page templates serves the build and the browser. A page's view lives in `docs/js/atlas-<page>.js`. `scripts/atlas/prerender.mjs` (run by `scripts/build_docs.py`, step `atlas-pages`) renders each `<main data-atlas-page>` to real HTML from the current generated data, between `gaia:atlas` markers. The browser (`docs/js/atlas-core.js`) hydrates that HTML in place, then follows the lens and re-reads the live JSON. A page reads, links and indexes without JavaScript (Lead instruction, 2026-11-27).
- Board code is ported, not redrawn: `atlas-scene.js` is `Scene.dc.html`'s renderer fed by `docs/graph/gaia.json` and `docs/graph/arbor/**`; `atlas-leaderboard.js` is `Leaderboard.dc.html` fed by `docs/api/v1/leaderboard.json`; `atlas-home.js` is `Home.dc.html`.
- No figure ships as static text. Dates on built pages use the newest named-skill `updatedAt`, not a file's `generatedAt`, so a rebuild on a later day does not restamp every page.

### Units

| Unit | Board(s) | Route | State | Commit |
|---|---|---|---|---|
| 1 | `atlas.css`, `Main` (shell, footer), `Home`, `Scene`, `Leaderboard` (compact) | `/` | Landed, both worlds, 1440 and 390 | `0bf548db4`, `f8657eb33` |
| 2 | `Leaderboard` | `/trust/leaderboard/` | Landed; Yggdrasil IV contested marks kept | `7cddff153` |
| 3 | `Skills` (Ledger, Specimens, By capability, Flow) | `/named/` | Landed, whole record, both lenses | `52a5a6327` |
| 4 | `Dossier` | `/named/report.html?id=` | Landed, both lenses; the build emits a dossier index (query route) | `27a3b5f29` |
| 5 | `Heroes` | `/heroes/` | Landed; stays Yggdrasil under the Arbor lens | `34133952b` |
| 6 | `Evidence` (Library, Trust Ledger, Methodology, Challenges) | `/evidence/`, `/trust/ledger/`, `/trust/`, `/trust/challenges/` | Landed; each tab is a route | `2089f8d5f` |
| 7 | `Contributors` (Profile, Spotlight, Directory) | `/u/`, `/u/<handle>/` (79 generated pages) | Landed; `generateProfilePages.py` emits the shell and prerenders it | `6e1cea2d2` |
| 8 | `Benchmarks` | `/benchmarks/` | Landed | `94576963f` |
| 9 | `Changelog` | `/changelog/` | Landed; the live anonymity rule is kept (see ledger) | `98c8f6be6` |
| 10 | `Reports` (Meta, Weekly, Trending) | `/meta.html`, `/reports/`, `/trending/` | Landed; the weekly generator's archive template emits the shell | `371a51709` |
| 11 | `Observatory` | `/observatory/` | Landed | `3af180bc4` |
| 12 | `About` | `/about.html` | Landed; live tally | `cee5548a0` |
| 13 | `Docs` (landing and article) | `/en/` and its twelve articles | Landed; articles moved into the board's three-column layout | `06a018407`, `daf36b8c7` |
| 14 | `States` | 404, failed-load notice, dossier loading skeleton | Landed; the build stamps `data-snapshot` on each page | `0758cf680` |
| 15 | `Share` | share view on Home, Heroes, Skills, dossier | Landed; replaces the legacy modal | `1afde50f5` |
| 16 | `Explorer3D` | full-screen "Explore in 3D" (Yggdrasil) | Landed; field built in the browser from the live registry | `c41a2816b` |
| 17 | `Atlas` (Tree Explorer) | `/graph/` | Landed, both worlds; Explore in the nav and footer points here | `70c9fe6db`, `e6ecb5c57` |
| 18 | No board: badges, codex, methodology, privacy, api, starless, share, benchmark boards, weekly reports | their existing routes | Adopt the system through the palette bridge and the older-primitive rules; structure unchanged | `db48b808d`, `16845ab01` |
| 19 | No board: meta reports (30 pages and the generator template) | `/meta/reports/*` | The paper stands inside the site shell | `677eed967` |
| 20 | OG share cards | `scripts/generateOgCards.py` | Generator emits the Share board's card; generated `docs/og/*` not committed (warn-only drift) | `5fee7782b` |

`Weather`, `Mobile`, `System`, `NavCompare`, `Brief`, `Handoff` are specimen and review boards, not pages: their content is in the shell, the tokens and the pages above. `Explorer3DHero` is the review alternative of `Explorer3D`; the shipped explorer is the stamped default (live layout, Uniques as fruit).

### Founder review, pass 1 (2026-11-27, on the interim preview at `0758cf680`)

Source: `lanes/P1-WEB.founder-pass-1.md`. Every item is closed in this lane.

| # | Item | What was done | Commit |
|---|---|---|---|
| 1 | Leaderboard names vanish on horizontal scroll | Every bar carries its name: inside a bar that can hold it, above one that cannot. The Trust Ledger table on a phone keeps names whole and holds the name column in place. | `2a7c9fc30`, ledger fix after `e6ecb5c57` |
| 2 | Ascension Overdrive still has the artifacts | The prototype's lock tag and frame lines are removed; the live section is unchanged. No Overdrive board exists: the Home board shows a capture of the live section. | after `2a7c9fc30` |
| 3 | Share plaque is the old one | Share board ported. | `1afde50f5` |
| 4 | Copy buttons missing | One page-wide copy button for every code and prompt block (Home console, About terminal, docs articles). | `40406eec8` |
| 5 | Badges page old | Colour values in the page's own style block moved to world tokens. No data, asset, markup or script change. **Human-gated: flagged in the PR.** | `16845ab01` |
| 6 | Codex / methodology old | Palette bridge plus flat buttons, HUD kickers, no gradient fills or glow. | `db48b808d`, `16845ab01` |
| 7 | 3D DAG old | `Explorer3D` and `Atlas` boards ported; the old explorer is no longer on Home. | `c41a2816b`, `70c9fe6db` |
| 8 | Dragging the tree downward stops the page | The scene canvas is `touch-action: pan-y`: a vertical drag scrolls the page, a sideways drag turns the tree. | after `2a7c9fc30` |
| 9 | Hamburger does not open | The nav's backdrop-filter made the nav the sheet's containing block; the sheet is sized from the viewport. | `40406eec8` |
| 10 | About numbering | The HUD face draws V close to U, so IV, V, VI read as IU, U, UI: roman numerals are set in the display face. | `40406eec8` |
| 11 | "rank N of 6", rank colour | About shows the rank name and star glyphs in the rank's colour. "N of 6" is gone site-wide (sentences use the glyph, labels say "N stars"). | `40406eec8`, `d5cc9b98a` |

Lead copy note: the Home plate reads "Updated <date>" (the data's generation date once live), not "Snapshot" (`1afde50f5`).

### Decision ledger (update 4)

| Subject | Decision | Reason |
|---|---|---|
| Build renders the pages with Node | `atlas-pages` runs `node scripts/atlas/prerender.mjs`. Where Node is missing the step warns and is skipped; it does not fail the build. | The page templates are JavaScript so that one copy serves build and browser. A second Python copy of every board would drift. `ubuntu-latest` and the frontend test job already have Node. **For the Lead to confirm**: whether the docs build may require Node outright. |
| Arbor palette (founder ruling 2026-11-27, `ARBOR-PALETTE.update.md`) | Green Arbor world retired. Arbor at rest is Heaven: washed charcoal ground, bone ink, violet interactive, blue structure, cyan highlight; the prism appears only as split light (rules, rings, traces, the lens sweep). Tokens are named in `shell-lens.css` (`--heaven-*`, `--prism-*`, `--hell-*`, `--ultra-*`, with `-rgb` forms for the canvas). | Canonical values from `gaia-skill-heaven@39b6489`. Yggdrasil and the shell constants are untouched. |
| Hell surface hue conflict (`DESIGN.md` rose vs `system.css` amber) | Amber (`--hell-amber`) is the Hell UI hue; the Hell text accent is a darkened amber so it holds 4.5:1 on paper. | Lead instruction: follow `system.css`; flagged, not resolved. |
| Red inside the Hell instrument | Kept as the board draws it (trunk filament, terminal halos, impact marks). Red was removed only from UI I control: the Hell weather card and the `--signal` token, which is now rust. | Founder: "hell is correct". The band rule "no UI red applied by hand" conflicts with the stamped scene; **for the Lead to rule** if the scene's red should also go. |
| Weather control | Heaven, Hell, Ultra. The prototype's "Clear" state is gone. | Heaven is now the resting state, so "Clear" would be the retired green world. |
| Arbor subjects | The live projection has 44 applicable subjects; the board's layout had 22 ringed terminals. The extra subjects take secondary terminals, dealt one branch at a time. A subject whose skill is at one star or below keeps its place but shows "Classified subject", no pin and no link. | Live data outgrew the snapshot; redaction law (`src/gaia_cli/redaction.py`). |
| Leaderboard rows | Only graded rows at two stars or more are drawn. Avatars are GitHub avatar images, not the prototype's sprite. | The API also lists five ungraded one-star rows whose holders are withheld. |
| Hell-Heaven stamp count | Shown as 0 with six specimen placements. | No governed stamp projection exists yet (already ledgered as BRIDGE above). |
| Locked Ascension Overdrive | The live section sits in its existing locked frame between the two Home slots, unchanged, Yggdrasil only. | The board shows a capture of it; production keeps the real section. |
| 3D explorer | The live explorer (`skill-graph.js`) keeps its own stage, out of view until opened from the hero, the nav or `?field=1`. | Bridge until the `Explorer3D` and `Atlas` boards are ported in this lane. |
| Fixed-nav clearance | Redesigned pages clear the nav by exactly its height on `main[data-atlas-page]`; each section supplies its own breathing room. Nav height is 64px (the board's). | The board's hero sits directly under the nav. This is one rule on the outermost container, not an invented per-page value. |
| Evidence tabs are routes | The board's four tabs are four pages that share the head and tab row. `/trust/` is now the abridged Methodology tab (it used to redirect to the Codex page, which it links to). | Each tab needs an address and its own built HTML. |
| Dossier route | `/named/report.html?id=` stays a query route: the build emits an index of dossiers and the browser draws the record. | A static page per skill would be a new generated artifact class (about 350 pages). **For the Lead**: say if that class is wanted. |
| Hall backdrop | The Hall uses the approved astrolabe substrate, as its board does, not the A2 candidate stage. | Brief: unstamped A1 to A5 slots keep their approved fallbacks. |
| Evidence of unnamed skills | Rows of a skill at one star or below are counted, and listed without holder, source or notes. | Any of the three can name the holder. |
| Old explorer deep links | `/named/#explorer/<id>` now opens the dossier page. | The Skills board links to the dossier; the overlay is no longer on that page. |
| Tests that pinned old markup | `test_page_script_coload.py` and `test_evidence_ui_redesign.py` now state their rules against the new pages (ten evidence types styled from tokens, type filters from data, plaque ordering only where plaque.js loads). | The rules still hold; the markup they named is gone. |
| Footer | Rebuilt to the board's five columns and closing bar; the "Copy page" control is kept. | Shared by every page through `site-footer.js`. |
| Changelog detail | The page keeps the live anonymity rule: no event details and no actors; identity only on a public-to-public rank change. The board shows details and actors. | The rule is the live site's and protects holders of unnamed skills; a board cannot repeal it. **For the founder if the board's fuller display is wanted.** |
| About copy | "CI keeps the three version manifests in lockstep", not the board's "pre-commit hook / four manifests". | Factual correction: the hook is a stub and there are three manifests. |
| Docs articles | The twelve written pages keep their own content components; they take the board's article layout, world tokens and one shared scroll marker. The nav breadcrumb is retired. | The docs list beside the article says where the reader is; the breadcrumb was clipped by the new nav. |
| Evidence provenance | Dossier and Evidence Library rows go through `evidence-provenance.js` (source host and path, evaluator, date, duplicate mark; absences named). | Every evidence surface must use the one renderer; the port had dropped the evaluator and the duplicate mark. Caught by `test_evidence_provenance_node.py`, which the lane's test glob had not been running. |
| Palette bridge | `--bg`, `--surface`, `--border`, `--text`, `--muted` resolve to the world tokens for every page. | Founder pass 1: no page keeps the old styling. One change moves every page without a board. |
| **Known limit: badges and codex keep their old layouts** | `/badges/`, `/codex.html` and `/codex/trust-methodology.html` have no board. Under the palette bridge they take the system's ground, ink, buttons and kickers, and their page structure (centred hero, section order, component shapes) is the old one. | No stamped design exists for them to be built from, and inventing one is a design decision for the founder. Read this as a known limit of the port, not a missed page. Badges are also human-gated: only colour values in the page's own style block changed. |
| Contributor count | One definition wherever a visitor reads "contributors": the people the `/u/` directory lists, holders of at least one named skill (53 today). Home, the directory, About's tally and the build's own About tally (`build_docs.py`) all use it, from the generated data. | About counted every handle, including those whose skills are all awaiting a name (78), and disagreed with Home and the directory (Lead pass on the preview, 2026-11-28). |
| Meta reports | The paper (white sheet, its typography) stays; the page around it is the site shell. | A report is a document. Paper on the world's ground is also the Hell register. |
| 3D explorer field | Built in the browser from `gaia.json` and the named index through `world-tree-layout.js`; no exported field file. Avatars are loaded per holder into a sheet. The design round's shape and Unique switches are not shipped. | "Updating as Gaia updates": the prototype's field was a one-off export made by the same layout module. |
| 3D explorer host | A small template runtime (`Lite`, in `atlas-explorer3d.js`) hosts the board's component and markup as written. | The board is 1,100 lines of renderer bound to a template; hosting it keeps the stamped code instead of rewriting it. |
| Explore | The nav's Explore is the Tree Explorer page (`/graph/`), as in the prototype. `?field=1` on Home still opens the tree. The old explorer (`skill-graph.js`) is no longer loaded by Home. | The board separates the Tree Explorer page from the full-screen 3D view. |
| Tree Explorer on narrow screens | The skill rail moves below the stage; the board hides it. | Hiding it removed the only skill list from a phone. |
| OG cards | The generator writes the Share board's card with the skill's medallion in the crest. | A build cannot fetch a portrait; the browser share view shows the portrait. |
| Rive deliverables (Rive paused, Lead note 2026-11-27) | R3: Lucy's 24 s rest loop plays in the Observatory's Skill Heaven room where motion is welcome; the built page and reduced motion show her poster. R1: the nav lens glyph stays the stamped SVG drawn from tokens and takes the Rive spec's motion in CSS (600 ms expo-out). The `to_arbor` / `to_ygg` WebM transitions are not used. | The posters and transitions bake in the retired green for Arbor; the overlay proves the SVG geometry is the Rive geometry. |
| Terra code review (update 4) | **No result.** Two runs (`pi --model openai-codex/gpt-6.1-terra --thinking high --no-session -p`), the second narrowed to five files, each passed the 10-minute cap with no output and were stopped. No finding exists to accept or reject. | Not self-accepted as a pass. In its place the lane owner checked every trusted-markup call site in the new views (constants, or the provenance module's escaped output) and the redaction paths of the share view, the 3D field and the Tree Explorer. **For the Lead: re-run Terra when the machine is free, or accept CI plus this check.** |
| Local full Python suite | Not obtained: three runs aborted on timeouts in tests outside this lane (`tests/steward/prmaintenance`, `tests/cli/test_dev_evidence_benchmark.py`, then plain compute in `origin.py`) on a saturated machine. | Read the full suite from CI on PR #2543. Locally: every `tests/*.js` file passes, and the Python groups for SEO, page script loading, cache-busting, evidence provenance, OG, profiles, posts, badges and colour tokens pass. |
| Legacy modules still under test | `leaderboard.js`, `heroes.js`, `changelog.js`, `named-skills.js`, `evidence-library.js`, `skill-graph.js`, `skill-explorer.js` are loaded by no ported page but are still read by tests (and the `samples/` pages). Left in place. | Removing them means retiring or rewriting those tests, which is a decision about coverage, not a cleanup. **For the Lead.** |
| Arbor canon package (`docs/assets/canon/arbor/`, merged from the Blender lane) | **Not wired in this PR.** | Binding needs the projection's per-domain order, which the contract leaves to #1736; the anchors file is marked `candidate`; and it replaces the stamped Arbor scene's drawing. Stated to the Lead in the checkpoint as the next unit. |

### Review ledger: Lead's Terra run on `docs/js/atlas-*.js` at `ed020246c` (FAIL)

Full text: `~/gaia-archive/november-closeout-2026-11/reviews/P1-WEB-u4-lead-terra-0020.md`. Each finding decided; fixes in `31cba1d96`, rules stated in `tests/atlas-safety.test.js` and `tests/atlas-pages.test.js`.

| Finding | Decision | What was done, and why |
|---|---|---|
| B1 `atlas-home.js:266`, `atlas-core.js:40`: a report url from `posts.json` passes `A.url()` with no scheme check | Fixed | `A.url` keeps site paths and http(s) and refuses every other scheme, protocol-relative and backslash forms (control characters stripped first). Fixed in the one function every data-built link uses. |
| B2 `atlas-changelog.js:93`: an `awaitingClassification` record with a 2★+ level and a rank-change event shows its name and contributor | Fixed | Awaiting records are flagged and never named, whatever level or history they carry. |
| B3 `atlas-evidence.js:53`, `atlas-leaderboard.js:34`: rows trusted from the projection without a registry join | Fixed in the client, and one generator fact recorded for the Lead | Both views now draw a row only when the registry's current record is public (not redacted, two stars or more); built pages are unchanged (346 graded rows). **Generator check, as asked:** `generateLeaderboardData.py` applies `is_redacted` to the stored level and then publishes the FD-7 grade-clamped level, so `docs/graph/ledger/data.json` and `docs/api/v1/leaderboard.json` carry five rows at 1★ with their skill ids (`currentStars: 1★`, `storedStars` higher). The pages never drew them (they filter on the published level, and now on the registry too). Whether the public JSON should list those ids is a publication rule of the Yggdrasil IV clamp and a data change, so it is **not changed in this lane: for the Lead and founder.** |
| B4 `atlas-share.js:388`: `GaiaAtlasShare.open()` skips the redaction and two-star checks | Fixed | `open()` checks the record itself; the click path relies on it. |
| N1 `atlas-core.js:591`, `atlas-leaderboard.js:37`: a record without an id throws | Fixed | The registry skips records without a string id; the leaderboard skips rows without an `owner/slug` id. |
| N2 `atlas-tree.js:40` and the same read in dossier, skills, home and scene: an edge without both endpoints throws | Fixed | `A.edgeEnds(edge)` returns both ids or null; all five readers use it. |

**Narrow re-review of the fix diff (`b9a7d3c5b..31cba1d96`, `docs/js`, 234 lines):** asked of Terra from this lane with a five-minute brief and the ten-minute cap. It ended at the cap with warnings only and no final message, as did this lane's two earlier runs. **No re-review verdict exists.** The fixes are not self-accepted as reviewed: the Lead's Terra runs do return, so the re-review is the Lead's to run (the diff is small; the brief was: for each of the six findings say closed or not closed with a bypass input, then list any new defect).

**Lead's Terra re-review of `31cba1d96` (FAIL):** full text `~/gaia-archive/november-closeout-2026-11/reviews/P1-WEB-u4-lead-terra-r2-0106.md`. B1, B2, N1, N2 confirmed fixed. Two High, both redaction, both fixed in `3cfef6db2`:

| Finding | Decision | What was done |
|---|---|---|
| `atlas-share.js:385`: `open()` trusts the caller's level and redacted fields | Fixed | `open()` takes only the id, resolves it against the current registry (`GaiaAtlasShare.resolve`) and draws that record, or nothing when the skill is unknown, withheld or below two stars. |
| `atlas-core.js:568`, `atlas-evidence.js:57`, `atlas-leaderboard.js:39`: an id in a public bucket and in `awaitingClassification` is treated as public | Fixed in the shared registry | Awaiting-classification membership overrides the bucket: the record is marked redacted and reads as unnamed, so every view inherits it. No id is in both lists today; built pages are unchanged. |
| Safety tests mostly checked source patterns | Replaced | `tests/atlas-safety.test.js` builds a small registry fixture and asserts behaviour: a forged five-star object for a withheld id resolves to nothing, and an id in both lists is absent from the rendered leaderboard and Trust Ledger. |

Next re-review is the Lead's.

### Visual stamps (lane owner looked at the rendered page)

| Route | World | Width | Verdict | Changed after looking |
|---|---|---|---|---|
| `/` | Yggdrasil | 1440 | Matches the Home board: plate strip, title, search, install, live scene aligned to the raster, Hall pedestals, compact Leaderboard, console, assay line, locked Overdrive, metals, reports, threshold, footer. | Page did not hydrate (start hook ran before the page script): fixed. Nav was navy (legacy rule won): fixed. Share control wrapped and lost its icon: fixed. Console and threshold sections were pulled out of the grid by legacy `#paths`/`#ecosystem` rules: ids renamed. Legacy scroll-to-top button removed. Old rainbow footer replaced. |
| `/` | Arbor, Heaven | 1440 | Matches the board's Arbor composition in the new palette; the instrument reads as split light on charcoal. | The "two lenses" section was missing (wrong reading of the index's `classified` flag): fixed. |
| `/` | Arbor, Hell | 1440 | Paper and ink inversion inside the frame, as stamped. | The instrument was drawing ink on the dark ground: the scene now carries its own weather ground. |
| `/` | Yggdrasil | 390 | Stacked hero, two-column pedestals, scrolling chart, no horizontal overflow. | "Explore in 3D" sat on the ledger strip: moved onto the scene's lower edge. |
| `/` | Arbor | 390 | Readout, actions and weather control stack cleanly. | None. |
| `/?field=1` path (hero button) | Yggdrasil | 1440 | The live 3D explorer opens full screen from the new hero. | Host was hidden while open: visibility now follows the explorer's own state. |

| `/trust/leaderboard/` | Yggdrasil 1440 and 390, Arbor 1440 | 1440, 390 | Matches the board: tabs, controls, grade chips, bars with portraits and wreaths, ranked list; Arbor shows the switch note. | Phone-width ranked list dropped TM onto its own line (a board slip): five-column grid. |
| `/named/` | Yggdrasil Ledger, Specimens, Flow at 1440; Arbor By capability at 1440; Ledger and empty state at 390 | 1440, 390 | Matches the board in all four views. | Flow zones were laid out by a legacy `.flow` rule: overridden. Sticky toolbar ghosted rows through it: blurred, and unpinned at phone width. Ungraded skills showed the raw word "ungraded" in the metal chip: normalised. |
| `/named/report.html?id=mattpocock/grill-me`, `garrytan/gstack`, unknown id | Yggdrasil and Arbor | 1440, 390 | Matches the board: specimen, assay, evidence, journey, mini scene; Arbor lenses and relations. | Index rows were centred: left-aligned. |
| `/heroes/` | Yggdrasil 1440, Arbor 1440 and 390 | 1440, 390 | Matches the board: intro, rail, tier headings, stages; phone bar. | Substrate plate showed its square frame: masked to fade out. Under Arbor the Hall took Arbor tokens: `.world-ygg`. |
| `/evidence/`, `/trust/ledger/`, `/trust/`, `/trust/challenges/` | Yggdrasil 1440; Arbor 390 (library) and 1440 (ledger gate) | 1440, 390 | Matches the board's four tabs. | Table header carried a legacy background: reset. "Evidence" in the nav now stays current across the four routes. |

| `/u/`, `/u/mattpocock/` | Yggdrasil 1440 and 390, Arbor 1440 | 1440, 390 | Matches the Contributors board; Arbor profile shows no stars. | None after the unit's own fixes. |
| `/benchmarks/`, `/changelog/`, `/meta.html`, `/reports/`, `/trending/`, `/observatory/`, `/about.html` | Yggdrasil 1440 and 390, Arbor 1440 (benchmarks, changelog, observatory, about) | 1440, 390 | Match their boards. | About: ranks as name and stars in rank colour; numerals in the display face; terminal copy button. |
| `/en/`, `/en/getting-started.html`, `/en/cli-reference.html`, `/en/faq.html`, `/en/mcp-server.html`, `/en/named-skills.html`, `/en/evidence-classes.html`, `/en/skill-hierarchy.html`, `/en/fusion.html` | Yggdrasil and Arbor | 1440, 390 | Landing matches the Docs board; articles read as the board's article layout. | Missing nav clearance, duplicate inline contents box, FAQ questions and comparison rows breaking around inline code, oversized section gaps, a contents-rail overlap: all fixed. |
| `/404.html`, failed-load notice, dossier skeleton | Yggdrasil 1440, Arbor 390 | 1440, 390 | Match the States board. | 404 block aligned to the page wrap. |
| Share view (Heroes, dossier) | Yggdrasil | 1440, 390 | Matches the Share board: card, confirm, README panel, download menu. PNG (1.1 MB) and SVG (63 KB) downloads produced. | Bar was a `footer` and took legacy styles; slug clipped at the left; README code did not wrap. |
| Explore in 3D (Home button, `?field=1`) | Yggdrasil | 1440, 390 | Matches the Explorer3D board: lens, search, selection and inspector, fruit Uniques; opens and leaves cleanly. | Lens rows were laid out by a page rule of the same class name: the explorer got its own host scope. |
| `/graph/` | Yggdrasil and Arbor | 1440, 390 | Matches the Atlas board in both worlds. | Phone layout kept two columns: fixed; rail kept below the stage. |
| `/badges/?u=mattpocock&s=grill-me`, `/codex.html`, `/codex/trust-methodology.html`, `/privacy.html`, `/api/`, `/share/`, `/starless.html`, `/benchmarks/humaneval/`, `/benchmarks/methodology/`, `/reports/2026-48/` | Yggdrasil 1440; badges, codex, methodology also at 390 and Arbor | 1440, 390 | On the world's ground and ink, flat buttons, no navy. Badges still render. | Codex gradient discs and glowing button removed. |
| `/meta/reports/2026-10-31-…`, `2026-05-25-…`, `2026-08-10-…` | Yggdrasil and Arbor | 1440, 390 | Paper inside the shell; nav dropdown and phone menu work. | Nav was not fixed without `styles.css`: stated in `paper-shell.css`. |
| Whole-site pass after the list: 24 routes at 1440 and 390 in Yggdrasil, 12 at 1440 in Arbor (contact sheets) | both | 1440, 390 | Stamped. | Found Home throwing on mount after a refactor (fixed, `e6ecb5c57`) and the Trust Ledger table breaking names at 390 (fixed). |

| `/observatory/` Skill Heaven room | Yggdrasil | 1440 | Lucy's rest loop plays (video ready, not paused). | None. |
| Deployed preview, `/` with the phone menu open | Yggdrasil | 390 | The menu opens fully on the deployed build; 0 console errors. | None. |

Console: 0 errors and 0 warnings on every route above in the worlds and widths listed, at the commit that last touched it.

### Receipts (update 4; build and guard lines measured at `b5ac9bc12`, tests re-run at `3cfef6db2`)

- **PR:** [#2543](https://github.com/gaia-research/gaia-skill-tree/pull/2543), `design/nov26-atlas` into `dev/november-2026-cosmetics`, ready, unmerged.
- **Preview:** https://gaia-skill-tree.marco-tngsn.workers.dev/ deployed from `3cfef6db2` (Actions run 46039687604): the contributor count and both rounds of review fixes are in it. Earlier runs: 46030874594 (`b5ac9bc12`), 46033020156 (`b9a7d3c5b`), 46033837181 (`31cba1d96`).
- **Build:** `python scripts/build_docs.py --check` exit 0, "Documentation is up to date". Its diff lines are all warn-only classes: badges, trending and 348 OG cards (expected: the generator now writes the Share board's card and generated OG files are not committed). The files the check rewrote were restored.
- **Prerender:** `node scripts/atlas/prerender.mjs --check` exit 0, 97 pages.
- **Guards:** `check_hex_colors.py` OK, `check_nav_mounts.py` OK, `check_rank_vocabulary.py` OK (pre-existing allowlisted hits only).
- **Tests:** every `tests/*.js` file passes at `3cfef6db2`, including `tests/atlas-safety.test.js`; `prerender.mjs --check` exit 0 there. Python: see the ledger row on the full suite.

---

Issue [#2528](https://github.com/gaia-research/gaia-skill-tree/issues/2528) · umbrella [#2527](https://github.com/gaia-research/gaia-skill-tree/issues/2527) · redesign [#2481](https://github.com/gaia-research/gaia-skill-tree/issues/2481).

**Status: READY FOR REVIEW (founder visual acceptance). [PR #2532](https://github.com/gaia-research/gaia-skill-tree/pull/2532) (`design/nov26-web` → `dev/november-2026-cosmetics`), unmerged. Units 1–8b landed; Terra findings fixed or ledgered below; fresh preview at the head named in Verification receipts. Branch-scope red is accepted for cosmetics integration.**

## Founder pass 2 (2026-11-28): PR #2547, branch `design/nov26-atlas-pass2`

Founder's words and the Lead's triage: `lanes/P1-WEB.founder-pass-2.md`. Draft PR to `dev/november-2026-cosmetics`, unmerged, founder-gated.

| # | Item | Done |
|---|---|---|
| 1 | Leaderboard skills start with a slash | Bars, hover card and ranked list read `/skill-name`; handles read `@handle`. |
| 2 | 4★ Uniques quieter in the 3D tree | Smaller and fainter well, thinner ring, three slow motes. Still a black hole, so distinct from the 4★ Suite dwarf. |
| 3 | 5★ Unique Ultimate, overdrive | Wider shadow with a hot photon ring, tilted accretion disk, infalling matter, and lensing of what lies behind: star arcs with a mirror image inside the ring, nodes pushed outward, wood and stems bent. |
| 4 | Home's leaderboard groups same-scored skills of one author | The compact chart groups by contributor, grade and score. |
| 5 | Easy entrance to Skill Heaven almost everywhere in Arbor | One component, `A.heaven()`, and a nav link under the Arbor lens. |

### Entrypoints (item 5)

Nav bar and phone menu on every page (Arbor only); Home in Arbor (full card); Tree Explorer inspector and Arbor dossier (for the skill in view); Skills, Contributors and Evidence in Arbor (one-line note). No new page, so `GAIA_MOUNTS`, footer and the cache-bust list are unchanged.

### Decision ledger (pass 2)

| Decision | Ruling | Why |
|---|---|---|
| Summon line | Keep `/summon contributor/slug`, labelled as a search; the card says it does not install and does not promise one exact skill. | Lead, 2026-11-28: `/summon` takes free-text intent, so never promise an exact-id install. |
| Nav under Arbor | Skill Heaven takes the Leaderboard slot in the bar; the leaderboard stays in the phone menu and on Home. | A sixth link overlapped the brand at 1440. Arbor does not rank. Accepted by the Lead; the founder sees it in pass 3. |
| Slow devices | In the lite quality tier the Unique Ultimate blacks out its neighbourhood, over nodes in front of it too, and is redrawn on top. | Founder, in session: fall back to an easy distortion, blacker surroundings, covering even those in front. Lite skips the extra field and mirror images, and most phones land there. |
| Redaction | The card names a skill only when its record is public (not withheld, two stars or more). | Standing rule; behavioural test in `tests/atlas-safety.test.js`. |
| Only one Unique Ultimate exists today | The lens list is capped at four per frame, nearest first by draw order. | Frame budget if more arrive. |

### Visual stamp (lane owner looked at real renders, 1440 and 390, 0 console errors)

Leaderboard and Home's leaderboard (Yggdrasil); 3D explorer whole tree, close on the Unique Ultimate, reduced motion, and lite tier at both widths; Home, Tree Explorer, Skills, dossier, Contributors, Evidence and the phone menu in Arbor. Not seen on a real phone: the lite tier was observed in headless Chrome only.

### Receipts

- `node --test` on every `tests/*.js`: pass before the lite-tier commit; `atlas-safety` and `atlas-pages` re-run after each later commit (14 pass).
- `python scripts/build_docs.py --check`: exit 0, warn-only drift (badges, trending, OG), run before the lite-tier commit.
- `python scripts/check_nav_mounts.py`: pass. Full Python suite: not run locally, read from CI.
- Preview runs: 46071677936 (`b0fe4887f`), 46071937498 (`13cf9ccd0`).

### Review ledger: Lead's Terra run on PR #2547 at `13cf9ccd0` (FAIL, two P2)

Full text: `~/gaia-archive/november-closeout-2026-11/reviews/P1-WEB-pass2-lead-terra-0543.md`.

| Finding | Decision | What was done |
|---|---|---|
| `atlas-leaderboard.js:88` groups by rounded overall Trust Magnitude, so `mattpocock/diagnose` (94.92) and `mattpocock/to-tickets` (94.82) share a bar, and an evidence-type tab can merge different category scores | Fixed | The group key is contributor, grade and the exact score the view shows for the active tab (`tmOf(state, row)`), never rounded. On live data the two skills now have their own rows (231 grouped, was 233). Test: those two records plus an exact tie. The tab case is covered by the key reading `tmOf`; no test switches tabs. |
| `atlas-core.js:501`, the Skill Heaven card names any caller-supplied object with `lv >= 2` and no `redacted` flag | Fixed | `A.heaven()` reads only the id and looks it up in the loaded shared registry; the named form is drawn only for the current public record, the general form otherwise, and nothing is named before the registry has loaded. Test: forged objects for a one-star skill, a skill awaiting classification, an unknown id and `__proto__`. |

## Founder pass 3 (2026-11-28): branch `design/nov26-atlas-pass3`

Founder's words and the Lead's triage: `lanes/P1-WEB.founder-pass-3.md`. Draft PR to `dev/november-2026-cosmetics`, unmerged, founder-gated.

| # | Item | Done |
|---|---|---|
| 1 | Split Trust Methodology from the Codex | Nav and phone menu: Trust Methodology goes to `/trust/`, The Codex to `codex.html`. `/trust/` carries the type table (formula, weight, cap, repeat factors, decay, per-row floors, ceiling), suite repository cap, benchmark lanes, overall floors and the S gate's type lists, read from `docs/js/tm-config.js` at build and in the browser. |
| 2 | Dossier panel: near and far views | Toggle "This skill / Whole tree". Near zooms until the capability and everything one link away fit. Default near. |
| 3 | Drag direction | Both canvases follow the previous tree: drag right carries the front left, drag down pulls it down. The explorer's orbit had both axes the other way; the panel did not turn at all in the dossier and had the vertical axis the other way in Tree Explorer. |
| 4 | Hover and click linking | Explorer and panel: hovering a node lights its prerequisites and dependents and their links and dims the rest. Click selects (explorer) or moves the near view (panel). |
| 5 | Random button | Dock button and the X key: flies to a random capability that has a public Origin holder and passes the current filters. |
| 6 | Balance the 5★ | The Unique Ultimate's size boost is removed and its well, disk and ring are tightened; the Suite Ultimate sun gains prominences, a hot rim and outflowing wind. Same world radius for both. |
| 7 | Labels lead with author and skill | `@author /skill` first (handle in Honor Red, skill in rank colour), capability second on the strong label and in the tooltip. A capability nobody holds reads by its own name. |
| 8 | Performance | See the table below. |
| 9 | 6★ chip on Skills | New chip; with nobody at 6★ it shows the grey seal, "Apex · 6★", "Unclaimed", "Six predicates, all at once". A 6★ record replaces it. |

### Frame cost (item 8)

Headless Chrome on a busy laptop, software rendering, meter read after 9 s (`?debug=frames`). Draw is the explorer's own per-frame cost and is the comparable number; frames per second in headless is noise from the machine, not the code.

| View | Before (cosmetics `e71022dab`) | After |
|---|---|---|
| 1440, whole tree | 3.9 ms draw, lite | 2.4 ms draw, lite |
| 1440, close on the Unique Ultimate | 2.0 ms, lite | 0.8 ms, lite |
| 390, whole tree | 3.0 ms, lite | 1.7 ms, full |
| 390, close on the Unique Ultimate | 1.0 ms, lite | 0.6 ms, full |
| 1440, pointer sweeping across nodes (hover linking active) | n/a | 2.0 ms, lite |
| 390, pointer sweeping across nodes | n/a | 2.1 ms, full |

What keeps it flat: neighbour marks live in one `Uint8Array` rewritten only when the hovered node changes; label strings and widths are built once; hover links are two batched paths; no arrays are allocated per frame. Not measured on a real phone.

### Decision ledger (pass 3)

| Decision | Ruling | Why |
|---|---|---|
| Drag convention | Previous tree's, on both axes, in both canvases. | Founder, in session: "use previous tree logic". Read from `origin/main:docs/js/skill-graph.js` (`orbitY += dx`, `orbitX += dy`), not tried by hand. Fly mode in the explorer is unchanged. |
| `/codex/` | The Codex link stays `codex.html`. | There is no `docs/codex/index.html`; making `/codex/` resolve would move or duplicate a page. For the Lead. |
| Star ceilings and Apex predicates on `/trust/` | Written text. | They are Codex rules, not parameters in `tm-config.js`. Every scoring number is read. |
| Dossier panel default | Near. | The dossier is about one skill; the toggle is one click from the whole tree. |
| Panel labels | The public Origin holder of each capability, from the shared registry. | Same redaction rule as everywhere: withheld and one-star skills are never named. |

### Review ledger: Lead's Terra run and visual pass on PR #2548 at `904ed66e1` (FAIL)

Receipt: `~/gaia-archive/november-closeout-2026-11/reviews/PR2548-pass3-terra-0632.md`. Decisions are the Lead's (07:00 PHT, 2026-11-28).

| Finding | Decision | What was done |
|---|---|---|
| T1 changed assets keep their `?v=` (major) | Accepted, tolerance | `?v=` follows the release version through `build_docs.py` and is never hand-patched; the Lead carries a version bump at the landing on main. Not touched. |
| T2 the per-row formula double-counts the social multipliers (major) | Fixed | The formula is stated once, in the engine's order (`computeArtifactScoreOrNone`, `_finalRowScore`, `_applyPlateauAndCreatorDedup`): `min(magnitude, cap) × weight × freshness × inherit × repeat`. No separate creator or engagement term; a paragraph says the social type's own formula carries them, after the cap, ranked per creator. Every table row checked against `trustMagnitude.py`. |
| T2/T4 addendum: the engine scores 12 types, the config has 10 | Fixed on the page; config untouched | `npm-downloads` and `engagement` are shown from the registry's published type list (`docs/api/v1/evidence-types.json`), marked "engine only", with a note that the site configuration does not carry them yet, citing #2549. The rows and note disappear by themselves when the configuration gains the type. |
| T3 hover overrides rank filters (major) | Fixed | Only nodes the filters show can be lit; links and labels follow the same marks; marks rebuild when filters change under the pointer. |
| T4 "every number is read from the configuration" is false (minor) | Fixed | The S gate is quoted from the configuration's own wording. Star ceilings and the Apex predicates are marked "Codex rule" with links to the Codex sections. The closing sentence lists what is read and what is written. |
| T5 dossier double mount (minor) | Fixed | The pending mount's host is tracked; a second update during the mount only stores the newest props, which are applied when it resolves; a superseded scene is destroyed. |
| V1 focus label shows the capability | Fixed | Focus plate reads `@author /skill · Capability` in the dossier panel and Tree Explorer, from the registry's public record. |
| V2 toggle moves between states | Fixed | One bar, no wrap, fixed label. |
| V3 labels overlap in the near view | Fixed | Real boxes with the focus plate reserved first; a label that would touch another tries the node's other side, then is left out. |
| V4 `/trust/` table cut off at 1440 | Fixed | Fits at desktop width; sideways scroll under a pinned type column at 760 and below. |
| V5 eyebrow says The Codex on `/trust/` | Fixed | Reads "Trust Methodology" on that tab. |

**Parity gaps found while checking the table against the engine (not changed here, for the Lead):**
- `tm-config.js` has no `npm-downloads` or `engagement` (filed by the Lead as #2549).
- Social signal: the engine caps `log10(views) × 8` and then applies the creator and engagement multipliers; `tm-config.js` multiplies first and caps the product. The two differ whenever the product exceeds the cap. The page states the engine's order.
- `engagement`: the published type list declares a 50% yearly decay; the engine's decay table (`_freshnessFactor`) lists only benchmark-result, social-signal and peer-review, so no decay is applied today. The page shows the declared text, labelled as declared.
- Inherit multipliers per type exist in the engine and the published list, not in `tm-config.js`; the page gives no numbers for them.

Not covered by a test: the hover filter rule, the pending mount and label collision (browser checks only).

### Review ledger: Terra on the fix diff `904ed66e1..0cd685fab` (FAIL), last round

Receipt: `~/gaia-archive/november-closeout-2026-11/reviews/PR2548-pass3-fix-terra-0704.md`. T2, T4, T5 confirmed fixed. Decisions are the Lead's (07:15 PHT); the Lead verifies by reading the diff, no further Terra run.

| Finding | Decision | What was done |
|---|---|---|
| R1 engagement decay shown as 50% a year (major) | Fixed | The row shows what the engine applies (none) and says the published contract declares 50% a year, citing #2549. |
| R2 the aggregate social cap is missing (major) | Fixed | The sum is `Σ non-social + min(Σ social-signal, cap)`. The engine holds the cap as a literal; the page reads the figure from the configuration's social-signal cap (the same number), says so, and cites #2549. |
| R3 a hovered node stays lit after a filter hides it (major) | Fixed | A node the filters hide drops out of hover in the frame and cannot be picked. Checked in the browser: hover a 4★ node, filter to Named, hover and tooltip clear. |
| R4 hover label could put the dossier's skill on another capability (minor) | Fixed | Only the page's own capability carries the subject; any other node reads by its public Origin holder or its capability. |
| R5 allocations in the label pass (minor) | Fixed, no measurable gain | Label widths are cached per text, collision boxes live in one reused typed buffer, the pass has no closures, arrays or text measuring per frame, and projects without allocating. See the numbers below. |

**Dossier panel frame cost, near view with a node lit** (headless Chrome, 388 by 300 panel, mean of 400 forced frames; the panel only draws on interaction, not continuously):

| | Before R5 | After R5 |
|---|---|---|
| Focus lit | 0.65 ms | 0.71 ms |
| A neighbour hovered | 0.64 ms | 0.70 ms |

The difference is inside run-to-run noise on this machine; the change removes garbage, it does not make the frame faster.

### Main-CI blockers on aggregate #2537 (fixed on this branch)

| Blocker | Cause | Fix |
|---|---|---|
| CodeQL `js/incomplete-url-substring-sanitization`, `tests/atlas-safety.test.js` | The test checked the Skill Heaven link with a substring. | It parses the link and compares origin and path prefix. |
| `test_real_bounded_builders_double_replay_and_surface_corruption` (Linux only): "atlas prerender failed for the contributor pages" | The profiles stage prerendered contributor pages from `docs/graph/gaia.json`, which the later docs-graph-assets stage writes: absent in the fixture, and one build behind in a real run. Behind it, the OG card stage needed `docs/assets/origin-wreath-gold.svg`, which the fixture also lacked. | `prerender.mjs --graph FILE` stands in for `graph/gaia.json`; the profile generator passes `registry/gaia.json`, which the assembly stage has already written, so the pages depend only on data from their own stage or earlier. The fixture now carries `docs/js` and the wreath asset. `STAGE_SPECS` and the test's assertions are unchanged. |

Verified on macOS, where that test skips: the test's own fixture and driver run to completion twice with the Linux-only stage binding (`begin_stage`, `finish_stage`, `activate_rehearsal_context`) removed; all 11 stages exit 0; `docs/u/` is byte-equal between the two builds; a prerender `--check` of `docs/u/` after the full build reports no change (the profile stage's output equals a render made after docs-graph-assets). **Not run:** the real test on Linux, the pinned clock (three timestamped JSON files differed between my two unpinned builds, as expected without the rehearsal context), `stamp_outputs` and the corruption attacks.

### Visual stamp (1440 and 390, 0 console errors)

Explorer: whole tree with labels, hover linking, random flight, Suite Ultimate close up, phone whole tree. Dossier panel near and far (Yggdrasil 1440, Arbor 390). `/trust/` at both widths. Skills with the 6★ chip. Nav More menu. Not seen: drag direction by hand; a real phone.

### Receipts

- `node --test` on every `tests/*.js`: pass. `build_docs.py --check`: exit 0 (warn-only drift). `check_nav_mounts.py`: pass. Full Python suite: not run locally.

## Known local-render limitation: share-card title spacing in cairosvg PNGs (2026-11-28)

**Ruling (Lead, 07:37 PHT, 2026-11-28): option 1.** Left as is. The PNGs the site serves come from sharp/librsvg and are right; a PNG rendered locally or in the rehearsal by cairosvg shows the gaps until the regeneration workflow replaces it. Not an open item.

**Tolerance logged by the Lead for the Origin value (#2552):** at the 14 px floor the value fits 32 characters. Three capability names are 33 to 34 characters, so they can run about 15 px into the right margin, still inside the frame.


**Symptom.** A card rendered to PNG by cairosvg shows the slash title with gaps: `/g stack`, `/graphif y`, `/writing -plans`.

**Cause.** cairosvg draws text through cairo's simple ("toy") text API, which applies no kerning. An italic face relies on kerning far more than an upright one, so the gaps appear after letters with an overhang (g, f, the hyphen). It is not the weight and not PT Serif: PT Serif italic at 400, 500 and 700, Times New Roman italic and Georgia italic all show it; PT Serif upright does not. The glyph advances cairo reports are self-consistent (whole string equals the sum of letters), which rules out a per-letter layout error. Measured on macOS with cairosvg 2.9.0.

**Where it does and does not show.**
- The PNGs the site serves are produced by `.github/workflows/og-png-regen.yml`, which runs `scripts/regen_og_pngs.js` with sharp (librsvg, Pango, HarfBuzz) on ubuntu. Rendered locally through sharp 0.35.5, the same three cards have correct title spacing. The side-by-side is `/tmp/atlasport/og-sheet2.png` (not committed).
- cairosvg is used by `generateOgCards.py` in a local `gaia dev docs` and in the publication rehearsal. Those PNGs carry the flaw until the workflow regenerates them.
- Not checked: what the ubuntu runner draws. It has no PT Serif, so the title falls to the next family in the stack; I could not run the workflow.

**Options considered (option 1 chosen):**
1. Leave it: the served PNGs come from sharp and are correct. Cost: a locally generated PNG looks wrong until the workflow runs.
2. Make `try_render_png` prefer a Pango-based renderer (sharp or `rsvg-convert`) when one is installed, cairosvg otherwise. Fixes local output; adds a second code path.
3. Convert the title to outlines with fontTools from a font file committed to the repo. Identical on every renderer and machine; needs a licensed font file in the repo and more code.
4. Set the title upright. Removes the dependence on kerning; changes the stamped card.

**Fixed alongside (PR #2552, merged):** the "Origin of" value ran past the card's right edge when a true monospace font is used, which is what sharp does ("Founder Mode Orchestration" on the gstack card). It is now sized for a 0.62 em advance, with a floor of 14 px.

## Ownership

The Pi team was retired on 2026-11-27 (~16:55). Since then the lane is run by the Lead (Claude Opus 5.5), which plans and reviews, with in-harness Sonnet 5.5 subagents doing the implementation, one unit each. Earlier Pi-era receipts that are still true are kept below; the Pi seat routes are no longer in use.

## Seats

| Seat | Route and effort | Role / outcome |
|---|---|---|
| Lead | Claude Opus 5.5 | Lane owner: unit planning, merges into `design/nov26-web`, review, decision ledger. |
| Unit 1 (trust sweep) | Sonnet 5.5 subagent, medium | Evidence, Challenges, Benchmarks. |
| Unit 2 (utility routes) | Sonnet 5.5 subagent, medium | 404, API, Privacy, Share, Starless. |
| Unit 3 (share plaque, dossier challenge line) | Sonnet 5.5 subagent, medium | Hall share, dossier challenge line, honest no-badge state. |
| Unit 4 (reports editorial) | Sonnet 5.5 subagent, medium | Meta, Weekly, Trending list treatment. |
| Unit 5 (explorer, 3D, skills regression) | Sonnet 5.5 subagent, high | Explorer, 3D frame loop, Specimens share, `/graph/` forward; 5b added Skills By capability (Yggdrasil). |
| Unit 6 (home, install paths, shell) | Sonnet 5.5 subagent, medium | Home install/contribute paths in Arbor, simulator label, Arbor primary button. |
| Unit 6b (installer Python floor) | Sonnet 5.5 subagent, low | `docs/install.sh`, `docs/install.ps1` minimum Python 3.10. |
| Unit 7 (final QA, handoff) | Sonnet 5.5 subagent, medium | This document, QA pass, report co-loads, Arbor By capability. |
| Reviewer (Terra) | `openai-codex/gpt-6.1-terra`, high | Independent reviews to date: FAIL `174b5b83` at `73927887e`; scoped PASS `64d8aec3` at `86c7fbc59`; scoped PASS `14452b96` on the Trending fix `245cbaaf4`. Full-lane review of the final HEAD is still to run. |

## Surface inventory

Status vocabulary: DONE (implemented and browser-checked in both worlds), BRIDGE (ships a disclosed interim state), N/A. Merge commits are on `design/nov26-web`; plain hashes are lane commits on the same branch. Data paths relative to `docs/`.

| Prototype board / coverage row | Live route or entrypoint | Status | Implemented by |
|---|---|---|---|
| `Main`, `NavCompare`: shell, navigation, footer | `site-nav.js`, `site-footer.js`, `mounts.js` | DONE | `ee47daeec`, `822ca87cf`, `e5436a2e4` (Changelog/Observatory entrypoints) |
| `Home` | `/` (Yggdrasil default, Arbor lens) | DONE | `0a25c05fb`, `927cd2046`, `271ec2a38`; unit 6 `3b26192b7` (install and contribute paths shown in Arbor, simulator relabelled, primary button fix) |
| `Home`: Ascension Overdrive | `/#ascension` | DONE (locked frame only; gate unchanged) | `38d331d1e`, `7cf4c7f37` |
| `Skills`: Ledger, Specimens, By capability, Flow | `/named/` | DONE: Yggdrasil all four views; Arbor index with By capability | `a978af1a6`, `466f4826b`, unit 5 `7c6936bc1`, unit 5b `f14319075` (Yggdrasil By capability), unit 7 (Arbor By capability, `arbor-skills.js`) |
| `Dossier` | `/named/report.html` | DONE | `466f4826b`, `4f61706e6`, unit 3 `9dbf1faae` (challenge line), unit 7 (report co-loads for it) |
| `Atlas`, `Scene` | `/?tree=1`, `/?field=1`, `/graph/` | DONE | `0a25c05fb`, unit 5 `7c6936bc1` (`/graph/` forwards to the explorer) |
| `Explorer3D`, `Mobile` | Home hero, Tree Explorer | DONE | `0064c97b2`, `d3b30011e`, unit 5 `7c6936bc1` |
| `Contributors` | `/u/<handle>/`, `/u/`, Home spotlight | DONE | `66071ca77`, `25f3e1027` |
| `Heroes`: Hall | `/heroes/`, Home pedestals | DONE | `7ed5ab21b`, `88d41af54`, unit 3 `9dbf1faae` (share control) |
| `Share`: plaque modal | Hall, Home, Skills specimens, dossier | DONE | unit 3 `9dbf1faae`; unit 5 `7c6936bc1`; unit 5b `f14319075` (specimen share in `renderTile`) |
| `Evidence`: Library | `/evidence/` | DONE | unit 1 `21f43a368` |
| `Evidence`: Ledger, methodology | `/trust/ledger/`, `/codex/trust-methodology.html` | DONE (Yggdrasil-only; Arbor shows an availability notice) | `f82e6acc9`, unit 1 |
| `Evidence`, `Dossier`: challenges | `/trust/challenges/` | DONE | unit 1 `21f43a368`, unit 3 `9dbf1faae` |
| `Benchmarks` | `/benchmarks/`, per-benchmark routes | DONE | unit 1 `21f43a368` |
| `Benchmarks`, `Home`, `Dossier`: Hell-Heaven | Benchmarks, Arbor home, Arbor dossier | BRIDGE: placement disclosed in-page as unissued; no governed projection exists. No `.wip-banner` or tracking issue was created (see Decision ledger candidates) | unit 1 `21f43a368` |
| `Reports`: meta, weekly, trending | `/meta.html`, `/reports/`, `/trending/` | DONE | `ed2c45ce2`, `245cbaaf4` (no standings in Arbor), unit 4 `456243646` |
| World lens and Arbor weather | global lens, Arbor home/explorer/scene | DONE | `ee47daeec`, `0a25c05fb`, `245cbaaf4` |
| `Observatory`, ecosystem | `/observatory/`, `/#ecosystem` | DONE | `58143e11f`, `ac88007c5`, `0976761a0` |
| `Home`, `Docs`: install and contribute | `/#paths`, `/en/` | DONE | `e9af0ec2f`, unit 6 `3b26192b7`, unit 6b `0be0299cb` (installers require Python 3.10, matching `pyproject.toml`) |
| `Docs`: guided start, Builder/Developer | `/en/`, `/en/*.html` | DONE | `e9af0ec2f` |
| `States`: badges | `/badges/`, `?u=mattpocock&s=grill-me` | DONE (read-only regression; `docs/badges/` has no diff against the base) | none; verified in unit 7 |
| `Leaderboard` | `/trust/leaderboard/`, compact on `/` | DONE (Yggdrasil-only; Arbor shows an availability notice) | `f82e6acc9` |
| `Changelog` | `/changelog/` | DONE | `e5436a2e4` |
| `About` | `/about.html` | DONE | `bfeddd027` |
| Privacy, API, starless, share templates | `/privacy.html`, `/api/`, `/starless.html`, `/share/` | DONE | unit 2 `32d6d5f69` |
| `States`: loading, empty, error, 404 | `/404.html`, cross-route | DONE (static `404.html`); Worker routing of unknown URLs is outside lane scope | `bfeddd027`, `340248c58`, unit 2 |
| `System`: metals, wreath, medallions, Honor Red | cross-route | DONE: audited in unit 7; findings F1-F3 below | unit 7 |
| `Mobile`: 390px | cross-route | DONE: 390px load of every route in both worlds, no horizontal overflow | unit 7 |
| `Brief`, `Handoff` | no public route | N/A | |

## Asset update and byte receipt

The founder's 26 Nov ruling and `P1-WEB.update-1.md` authorize wiring A1, A1 Hell, A2, and both A5 worlds from [gaia-research PR #338](https://github.com/gaia-research/gaia-research/pull/338), pinned to `bbc1f0afabdb7d671f9527c35a854be4df099d26`. All five have a Terra PASS and remain **candidate**. Per `P1-WEB.update-2.md`, **founder acceptance of the dev preview is the stamp**; there is no separate lane stamp or ledger mutation. Keep one swap point per asset. A4 reuses approved art only. P1-MOTION is a separate Pi lane for Blender (#2463) only, due before Phase II lands; P1-WEB ships the supported live renderer and does not wait for it. P1-MOTION is not yet dispatched: P1-WEB is the active priority. The later 26 Nov founder ruling makes Rive Opus-only and on hold. Pi will not open Rive, use its MCP, or edit/wire any Rive asset. Use the approved static SVG lens glyphs, Milim poster, and Lucy v5 Zero WebP.

A1 and Hell: 35% opacity inside the Arbor scene, live canvas handles data, 900 × 1200 portrait art at stacked widths. Enforce [A1 copy-clearance](https://github.com/gaia-research/gaia-research/blob/bbc1f0afabdb7d671f9527c35a854be4df099d26/assets/generated/skill-tree-redesign/A1-COPY-CONTRAST.md): independent copy region and at least 1rem desktop gap before the scene edge; stack at 860px and below. Test intermediate 861–1200px explicitly. Asset use is pending; give each asset one swap point.

Lead ran `git -C ~/gaia-research fetch origin pull/338/head:pr338` (exit 0), verified the exact source head, copied only the 12 WebP derivatives and 2 fallback SVGs, and compared the SHA-256 of each `git show <head>:<source>` stream to its destination in `docs/assets/skill-tree-redesign/` (14/14 matches, exit 0). `file` identified all 14 as intended; 360 KiB on disk. Matching SHA-256 for source and destination:

```text
bd075de2d3d1444c002bf07930135b6632c4cd1f1beaaf7fdd5ee84897340721  st-redesign-a1-arbor-plate-hell-1600x1200.webp
d415c162af4d36a247f004ad1dd1c0b71e8ef5f6facc4816767b38ed70230094  st-redesign-a1-arbor-plate-hell-900x1200.webp
db59836ad31403aa830134a2dc7624757821b53cca6ba05011a8116860afa280  st-redesign-a1-arbor-plate-1600x1200.webp
f83f942147894e9d773124e26849dea210b6626954d3b2c36ac1262ea7aaa592  st-redesign-a1-arbor-plate-900x1200.webp
a44ab026fc3fee00807b882af5b118904be45689fc05eef01465b0b21c2d404f  st-redesign-a2-hall-stage-2560x1440.webp
979f4308b1941d7474064858bd51fad07af155fcc2ebe4d000f952effbdc6716  st-redesign-a2-hall-stage-900x1200.webp
4d20b67846489c2389105b9f41c9183d9cdb0cd36ff222c6606870dc13e037f4  st-redesign-a5-keystone-arbor-112.webp
758e12884b5d9a882469b7833fa3a1c370bf3bd12401f30ddfb095340d96f82f  st-redesign-a5-keystone-arbor-192.webp
91ddaac08dd67b7aa7436b647e816f1784c7d04ba02a10880de25217a9c06d63  st-redesign-a5-keystone-arbor-320.webp
0213fe9eaa5bc8bbc7c0de0f5f8e5b271f3c835c1b9eda31137d2084af7c7bf1  st-redesign-a5-keystone-arbor-flat.svg
e2da03adcd10dc4a0d4e82d76d92127e49b8e3baf38ef368a7853f44718b1e58  st-redesign-a5-keystone-ygg-112.webp
a72785f89fa9590292504e8eb1e0330c9208f6a2b8ce1808f1bb21ba9e5c9a32  st-redesign-a5-keystone-ygg-192.webp
af710c005602da9a98a4c2a6782c7c8cb940b87e58df34efa8b3ca48468633e2  st-redesign-a5-keystone-ygg-320.webp
8df6d12236f25fd4c294cce4cc823de9cad1aa994e25c63e0066a0825c3382aa  st-redesign-a5-keystone-ygg-flat.svg
```

### A3 Observatory floor (update 3)

| Destination in `docs/assets/skill-tree-redesign/` | Source | SHA-256 |
|---|---|---|
| `st-redesign-a3-observatory-floor-1600x1600.webp` | [gaia-research PR #343](https://github.com/gaia-research/gaia-research/pull/343), `7198243ce078ca87f40b48fc8ced2bd7159b5913:assets/generated/skill-tree-redesign/st-redesign-a3-observatory-floor/st-redesign-a3-observatory-floor-1600x1600.webp`; [Terra PASS](https://github.com/gaia-research/gaia-research/pull/343#issuecomment-7197711833) | `d5e2ff18103876d282dec3862286ba97faf9ded9d94f3c830c6d85d9425951bb` |

Lead read source bytes from the pinned candidate, verified exact copy with `shasum -a 256` and `cmp` (exit 0), `wc -c` = 144,462 and `webpinfo` = 1600 × 1600, no error. No master imported. Corrected beams: Tree gold 180°, Research blue/magenta 300°, Heaven prism 60° clockwise from top, dark center radius 10%. The floor and apertures share their rotation in `ac88007c5`; founder acceptance of the dev preview remains the stamp.

### Approved static character fallbacks

Lead copied and SHA-256 verified these WebP files byte-for-byte (exit 0). Mounted on selection in Observatory; no poster fetch from the default Tree room. Load the original derivative only when the relevant presence is shown, especially the 668 kB Lucy image. No Rive app, MCP, runtime, or asset was touched.

| Destination beneath `docs/assets/skill-tree-redesign/` | Source | SHA-256 |
|---|---|---|
| `milim-poster.webp` | gaia-research `bbc1f0afabdb7d671f9527c35a854be4df099d26:public/milim/milim-c7d02c8547.webp` | `c7d02c8547609281bbcafeb8ab5fedb53039f887ca43e3071fb88b50fb4c03ed` |
| `lucy-v5-zero.webp` | gaia-skill-heaven `6eb0507835f3295af8a7d2e2e8f4d03ceeddd60d:packages/site/src/assets/lucy/v5/delivery/lucy-zero.webp` | `89e88e3c0a694b21bd567963682184c1f8f2aadebd133c08855f8a87f9350871` |

## Entrypoints (design-entrypoints checklist)

Units 1-7 added no new user-facing page or section, so no new nav, footer, `window.GAIA_MOUNTS` or `build_html_cache_busting()` entry was needed.

| Entrypoint | Status |
|---|---|
| Main nav | Unchanged by units 1-7 (five destinations plus More, set up earlier in the lane at `ee47daeec`). |
| Footer | Unchanged by units 1-7. |
| Homepage | Touched by unit 6 (`docs/index.html`: Arbor install paths, simulator label). |
| `window.GAIA_MOUNTS` | Unchanged by units 1-7; `scripts/check_nav_mounts.py` passes. |
| Cross-links | Unit 3 added Share entry points (Hall, Specimens) and the dossier challenge line; unit 7 added the By capability view inside the existing Skills page. No orphan route. |
| Cache-bust | Unit 7 added `challenge-surfaces.css` and `trust-lifecycle.js` to `docs/named/report.html` using the same `?v=9.5.1` stamp the page already carries; `python scripts/build_docs.py --check` exits 0, so the stamps are consistent. |

## Founder-gated items

This lane changes what a visitor sees, so none of it merges on green CI. The founder decides on the dev preview:

- Arbor home install paths (Path A and Path B) are now shown in the Arbor world (unit 6).
- "Simulate Review" is labelled a scripted sample: the section copy now says it replays a scripted sample run, and the log lines read "Sample: Intake Issue #402 (illustrative, nothing was submitted)" and `.gaia/config.toml` (unit 6). This is a copy change to a public page.
- Dossier challenge line and the honest no-badge state (unit 3); Share entry points on Hall and Specimens (units 3, 5b).
- Reports list treatment unified across Meta, Weekly and Trending (unit 4).
- Evidence, Challenges and Benchmarks trust sweep, including the Arbor lens note on Evidence (unit 1).
- Skills By capability in the Arbor world (unit 7): groups subjects by their generic capability using the Arbor skill index, with no stars or rank colour; subjects whose identity is withheld form one "Classified subjects" group, listed last.
- Installers now require Python 3.10 (unit 6b): not visual, but user-facing behaviour.
- The five candidate assets below stay candidates; founder acceptance of the preview is the stamp.

## QA findings (unit 7; all open except F4)

Evidence: headless Chrome at 1440 and 390 px, one browser at a time, `?lens=yggdrasil` and `?lens=arbor` set explicitly (the lens persists in `localStorage['gaia:tree-lens']`, so an unset lens inherits the previous page).

- **F1 (design law, INV-2).** In the Arbor world, visible rank chips and star glyphs remain on `/evidence/` (rank chips on rows; repo-star counts such as "★ 100.2k" are data), `/reports/2026-48/` (rank changes), `/about.html` (rank chips) and `/codex/trust-methodology.html` (methodology prose about 4-6 star levels). `/named/`, `/heroes/`, Hall, Home and the Arbor Skills index show none. The Evidence page carries an Arbor lens note that grades keep their meaning there; the rank chips are a separate matter for the Lead and founder.
- **F2.** `/badges/` is lens-agnostic and shows its star seals in the Arbor world (142 glyphs); `docs/badges/` is out of this lane.
- **F3 (data).** Registry description text contains star wording (for example "6 star apex") and surfaces in Arbor lists. It is data and was not edited.
- **F4 (fixed in unit 7).** `docs/samples/index.html` had an invalid `rx="0 0 5 5"` on one `<rect>` that logged a console error in both worlds; the attribute was already ignored, so the render is unchanged.
- **F5.** `/trust/` redirects with a meta refresh that drops the query string, so the methodology page opens in whichever lens was persisted.
- **F6.** The Explorer Back control and Escape call `history.back()` after closing; in a tab opened directly on a deep link this leaves the site rather than returning to the list. Focus restoration code exists (`lastActiveElement`) but was only observable in a tab with prior history.
- **F7.** After the world switch on Home, focus stays on the page body (the Hall and Trust switches move it to the heading). A heuristic keyboard probe found no focus change on a few links (the Docs nav link on `/en/`, two Home hero links, two Hall links in Arbor); these have `:focus-visible` rules in places and may be false negatives of the probe, so confirm by eye.
- The local static server returns 404 for `/favicon.ico`; not checked against production.

## Decision ledger

Founder ruling 2026-11-27 ~17:00 PST (`CAMPAIGN.md`): after a Terra review the lead decides per finding and records it here. Reviews are kept outside git in `~/gaia-archive/november-closeout-2026-11/reviews/`.

| Review | Finding | Decision | Reason |
|---|---|---|---|
| Terra `9c3a6ab1e` (FAIL) | 1 P1 shell-command injection in `/share/` install command | Fixed, unit 8 (`f845f8317`) | strict id charset, URL allowlist, entries rebuilt from validated fields, shell-quoted; `tests/share-bundle-security.test.js` |
| Terra `9c3a6ab1e` | 2 P1 attribute injection in specimen share (`plaque.js`) | Fixed, unit 8 | data attribute + delegated listener; `jsStr` hex-escapes; same class removed from `named-skills.js` (found by the fixer, not Terra); tests for both |
| Terra `9c3a6ab1e` | 3 P2 dossier claims "no challenge" when the projection is unavailable | Fixed, unit 8 | availability reported separately; `tests/report-challenge-line.test.js` |
| Terra `9c3a6ab1e` | 4 P2 malformed nested `skillMeta` passes and crashes render | Fixed, unit 8 | nested validation before success; render errors become an error state |
| Terra narrow `f845f8317` (FAIL; confirms 1–4 fixed) | P1 GitHub URL `../` traversal reaches the copied command | Fixed, unit 8b (`b35903e34`); **no further Terra round** (Lead judgment) | segment charset rejects `.`/`..`/encoded/backslash/empty; parsed URL must equal raw; regression tests; 58 JS tests pass. The CLI side (path confinement in `gaia install`) is fixed in its own `cli/` PR to cosmetics |
| Unit 7 QA F1 | Arbor rank chips/stars on Evidence, About, report detail, methodology | Fixed, unit 7b (`9c3a6ab1e`) | Arbor-scoped rules; preview check: 0 non-GitHub ★ on Evidence/About; methodology repo-star counts tagged "GitHub stars" in unit 8 |
| Unit 7b note | Rank colours (`--rank-*`) remain on the methodology page in Arbor | Accepted | the same tokens carry evidence-grade meaning, which must keep its meaning in both worlds |
| Unit 7 QA F2 | `/badges/` shows star seals in Arbor | Accepted, out of lane | `docs/badges/` changes only via human-reviewed `infra/badge-*` PRs; badges are a Yggdrasil artefact |
| Unit 7 QA F3 | Registry description text with star wording shows in Arbor lists | Accepted | it is registry data; lanes do not edit data |
| Unit 7 QA F5–F7 | `/trust/` lens loss; Explorer Back leaving the site; focus after lens switch | Fixed, units 7b and 8 | preview browser check PASS for F5, F6 navigation and F7; Explorer focus-return fixed in unit 8 |
| Unit 7 note | Hell-Heaven placement marked BRIDGE without a `.wip-banner` | Not a bridge | the 20 Nov decision table approves a Hell-Heaven **placeholder**; the page states the placement is unissued, which is the approved state |
| Unit 7 QA F6 detail | Explorer "Upgrade Path" section is labelled "Progression Path" | Accepted | existing copy, unchanged by this lane |

## Known follow-ups (out of lane scope)

- Unknown-URL routing in the Cloudflare Worker (`wrangler.toml` / Worker code) is outside this lane; `404.html` exists and renders, but the Worker does not route misses to it.
- A governed Hell-Heaven projection and its label artwork do not exist yet; the benchmark and dossier surfaces disclose that.


## Verification receipts

**Final (Lead, 2026-11-27):** preview https://gaia-skill-tree.marco-tngsn.workers.dev/ deployed from `4deb66887` (Actions run 45985345244, success). `node --test tests/*.test.js` 58 pass / 0 fail at `b35903e34`. Unit 7 at `4c4a40d29`: `build_docs.py --check` exit 0, nav-mounts, hex, rank-vocabulary guards exit 0, 124 docs pytest pass. Preview browser check at `9c3a6ab1e`: Explorer five sections PASS, deep-link Back/Escape stay on `/named/`, lens-switch focus PASS, `/trust/` keeps `?lens=`, Arbor Evidence/About 0 non-GitHub ★, badges render; Explorer focus-return fixed after (unit 8). Terra: FAIL at `9c3a6ab1e` (4 findings, fixed), narrow FAIL at `f845f8317` (1 finding, fixed in 8b); see Decision ledger.


Unit 7, at the final HEAD of `design/nov26-web-qa` (see the unit report for the SHA): `python scripts/build_docs.py --check` exit 0 (it rewrites tracked artifacts when run; they were restored with `git checkout`; warn-only drift in badges and trending is expected); `check_nav_mounts.py`, `check_hex_colors.py`, `check_rank_vocabulary.py` pass; `tests/test_page_script_coload.py` passes (7 tests) after the report co-loads; 124 docs-related pytest tests pass; `node --test tests/*.test.js` 31 pass, 0 fail. Browser sweep: 100 page loads (25 routes, two worlds, two widths), zero console errors after F4, no horizontal overflow. Reduced motion (`prefers-reduced-motion: reduce`): zero running infinite animations and zero changing canvases on Home (both worlds), tree and field views, Observatory (both worlds); the lens switch runs only zero-duration transitions. Keyboard: tab order is nav first, then page content, on Home, Skills, Dossier, Evidence, Leaderboard, Hall and Docs; the Hall share modal traps focus and returns it to the opener on Escape; the Explorer dialog traps focus.

Earlier receipts that are still true: the Gaia preview at [gaia-skill-tree.marco-tngsn.workers.dev](https://gaia-skill-tree.marco-tngsn.workers.dev/) deployed from this lane at an earlier checkpoint and is stale for units 1-7; redeploy before the founder looks. Rendered evidence is under [`founder/reports/november-closeout-2026-11/phase-1-website/`](../../../reports/november-closeout-2026-11/phase-1-website/) (WebP, named `<route>-<world>-<width>.webp`). The lane scope check still rejects lane-authorised tests, the cache-bust script and report WebPs under the `design/*` allowed paths; no bypass was applied and the red is accepted.
