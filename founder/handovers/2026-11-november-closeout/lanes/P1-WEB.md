# P1-WEB — November 2026 website closeout

Issue [#2528](https://github.com/gaia-research/gaia-skill-tree/issues/2528) · umbrella [#2527](https://github.com/gaia-research/gaia-skill-tree/issues/2527) · redesign [#2481](https://github.com/gaia-research/gaia-skill-tree/issues/2481).

**Status: IN PROGRESS — seat preflight and surface inventory; NOT READY FOR REVIEW.**

Lane `design/nov26-web` → `dev/november-2026-cosmetics`. Verified starting HEAD/base: `5eafdeb71ae1b706afd5e83035eb6ac5f5c626df`. The initial checkpoint commit is the commit containing this file. No PR, preview, or independent review yet. All inventory rows are pending for a single planned lane PR unless noted as a reference; these are route/data mappings for implementation, not claims about rendered behavior.

## Seat preflight

| Seat | Route and effort | Access and outcome |
|---|---|---|
| Pi lead | `openai-codex/gpt-6.2-sol`, xhigh assigned | Lane owner. Provider/model confirmed via session environment; environment effort field empty. Authored initial inventory. |
| `worker-hydrogen` | `antigravity/gemini-4-hydrogen`, high | Pi general/RW, isolated worktree, `read,bash,edit,write`. Dry-run passed. One-turn identity probe started; no build dispatched. |
| `reviewer` | `openai-codex/gpt-6.1-terra`, high | Pi review/RO, shared read-only, `read,grep,find,ls`. Dry-run passed. One-turn identity probe started; no review dispatched. |
| `scout-luna` | `openai/gpt-6-luna`, minimal requested | Pi explore/RO. Dry-run resolved minimal to low. No dispatch or substitution; lead owns inventory. |
| Other authorized seats | — | Not used. |

The initial dry-run refused an inherited `bash` tool for the explore profile (nothing spawned). The successful dry-run explicitly restricted both read-only seats to read/grep/find/ls. Probe run `f2ed1423-aa98-45bc-9b4a-aef9b986962a`.

## Surface inventory

Crosswalk: prototype `README.md` file list and every row of `project/Brief.dc.html` § Coverage matrix. Data paths in this table are relative to `docs/`; abbreviated `api/v1/` and `graph/` paths denote existing, site-served projections. The lane must not modify generated data. Both worlds and both widths apply unless the canon requires a Yggdrasil-only surface; in Arbor, verify an honest restriction or alternate composition, not a copy of rank and trust surfaces.

| Prototype board / coverage row | Live route or entrypoint | Live source or authority | Implementing PR / status |
|---|---|---|---|
| `Main`, `NavCompare`: connected site, navigation and footer | Global `site-nav.js`, `site-footer.js`, `mounts.js` | Actual route registry, `api/v1/search-index.json`, existing repository count source; four destinations, grouped More, search, lens, repo star icon | TBD / pending |
| `Home`: homepage | `/` (Yggdrasil IV default; Arbor I lens) | `graph/gaia.json`, `graph/named/index.json`, Hall plates, `api/v1/leaderboard.json`, existing posts/reports, Arbor runtime index and edges | TBD / pending |
| `Home`: Ascension Overdrive | `/#ascension` | Existing locked panel and approved existing art; collapse does not change the gate | TBD / pending |
| `Skills`: Ledger, Specimens, By capability, Flow | `/named/` | `graph/named/index.json`; real `graph/gaia.json` topology and rank zones in Yggdrasil; runtime/skill index in Arbor, no stars or rank colour | TBD / pending |
| `Dossier`: skill detail | `/named/report.html`, existing Explorer deep links | Named skill projection and evidence/timeline, `api/v1/skills/`, Arbor runtime profiles and declared edges; real install links | TBD / pending |
| `Atlas`, `Scene`: Tree Explorer and mini scenes | `/?tree=1`, `/?field=1` compatibility, `/graph/`, dossier | `graph/gaia.json` plus world-tree layout; Arbor runtime profiles and `graph/arbor/edges.json`; do not infer edges | TBD / pending |
| `Explorer3D`, `Explorer3DHero`, `Mobile`: Explore in 3D | Home hero and Tree Explorer controls | Live layout positions/colours, live DAG and named Origin; hero shape as review alternative; curved wood, round nodes, Fusion inner ring, Unique fruit only on a real prerequisite where supported | TBD / pending |
| `Contributors`: profile, spotlight, directory | `/u/<handle>/`, `/u/`, Home spotlight | `api/v1/contributors/`, named index and existing profiles; absent historical TM not invented | TBD / pending |
| `Heroes`: Hall of Heroes | `/heroes/`, Home pedestals | Existing Hall plate/projection source, named Origin, medallions and avatars; A2 fallback #1326 | TBD / pending |
| `Share`: plaque modal | Hall stages, Home pedestals, Skills specimens, dossier | Current named skill/holder, canonical URLs, actual badge policy at 2★ and above | TBD / pending |
| `Evidence`: Evidence Library | `/evidence/` | Existing evidence data and `api/v1/evidence-types.json`; real alloy breakdown and row provenance in both worlds | TBD / pending |
| `Evidence`: Trust Ledger and methodology | Evidence sibling tab under Yggdrasil only; preserve `/trust/ledger/`, `/codex.html`, `/codex/trust-methodology.html` | `graph/ledger/data.json`, existing canonical methodology and evidence types | TBD / pending |
| `Evidence`, `Dossier`: challenges | Evidence and dossier; preserve `/trust/challenges/` | Existing `api/v1/challenges/{index,reviews}.json` and challenge surfaces; inspect actual schemas and no-data cases, no synthetic states | TBD / pending |
| `Benchmarks`: reading and receipts | `/benchmarks/`, existing per-benchmark routes | `api/v1/benchmarks/` and registered methodology; no scores or receipts inferred | TBD / pending |
| `Benchmarks`, `Home`, `Dossier`: Hell-Heaven | Benchmark placement, Arbor home and Arbor dossier | Label artwork placeholder/unratified; empty if no governed projection; no demo logos or benchmark claims | TBD / pending |
| `Reports`: meta, weekly, trending | `/meta.html`, `/reports/`, `/trending/`, detail links | Existing meta entries; `api/v1/reports/` and `api/v1/trending/`; preserve date and missing-data semantics | TBD / pending |
| `Main`, `Home`, `Atlas`, `Weather`: world lens and Arbor runtime weather | Global lens and Arbor Home, Explorer and Scene | Live Arbor projection; weather is local presentation only, not evidence, standing or benchmark status; reduced-motion branch | TBD / pending |
| `Observatory`, `Home`: ecosystem | `/#ecosystem` and Observatory entrypoint | Existing ecosystem destinations and approved character assets only; A5 canonical Diamond Seal SVG | TBD / pending |
| `Home`, `Docs`: install and contribute | `/#paths`, `/en/` | Existing documented install commands and contribution paths; no pretend success | TBD / pending |
| `Docs`: guided start, Builder/Developer, articles | `/en/` and `/en/*.html` | Existing live articles and TOCs; actual links and mode persistence | TBD / pending |
| `States`: badges | `/badges/`, including `?u=mattpocock&s=grill-me` | Existing badge index/assets and 2★ cutover; read-only regression check unless editing `docs/badges/` is flagged first | TBD / pending |
| `Leaderboard`, `Home`: vertical leaderboard | `/trust/leaderboard/`, compact on `/`; preserve existing deep link | `api/v1/leaderboard.json` and published Yggdrasil IV standing; real order, contested marks, filters; no Arbor standings | TBD / pending |
| `Changelog`, `Reports`: skill changelog | Planned `/changelog/`; Home and Reports entrypoints | Named skill timelines from live projection, actual action types; no prototype snapshot or counts | TBD / pending |
| `About`: founder story | `/about.html` | Existing founder copy, email link, live registry statistics and timeline | TBD / pending |
| `Docs`, `Reports`: Privacy, API, starless, share templates | `/privacy.html`, `/api/`, `/starless.html`, `/share/` | Existing privacy and API contract; live starless data and validated user-provided share bundle | TBD / pending |
| `States`: loading, empty, error, 404, dated fallback, unknown, deferred | Cross-route; missing-route handling | Real availability, empty results, fetch failures and dated sources; bridge disclosure per tracked issue | TBD / pending |
| `System`: three layers of visual authority | Cross-route tokens and components | `DESIGN.md`, `founder/ARBOR-DESIGN.md`, multi-tree endgame; canonical evidence metals, Origin wreath, medallions and Honor Red | TBD / pending |
| `Mobile`: 390px compositions | Cross-route, including menu, Home, Explorer, Skills, dossier | Same data and routes as desktop; keyboard, touch and reduced-motion evidence | TBD / pending |
| `Brief`, `Handoff`: coverage and asset instructions | No public route; controls implementation above | 20 Nov decisions and campaign LR-1–LR-4. A1 live canvas, A2 existing placeholder, A5 canonical SVG, R1 static lens glyphs. No unstamped A/R assets or private prototype runtime. | Reference, not a public surface |

## Initial verification receipt

- Lead: `git status --short --branch`, `git rev-parse HEAD` and identity checks exited 0; clean lane at integration SHA before the handoff. Author configured as `Marcus Tiongson <153011150+mbtiongson1@users.noreply.github.com>`.
- Lead: `gh issue view 2528` exited 0 and confirmed approved scope; `git ls-remote --heads` showed the integration base, no remote lane or P1-DOCS branch at that check; `gh pr list --base dev/november-2026-cosmetics --head design/nov26-web --state all` returned no PR. `graft ask` and targeted `git ls-files` confirmed initial existing paths.
- Next: reconcile data fields and source constraints; wire shared shell/lens, then production route families; verify four desktop/mobile/world render combinations, keyboard/focus and reduced motion; run Guard A, Guard D, `python scripts/build_docs.py --check`, and frontend tests before review. Record exact review SHA, Terra verdict and final branch preview URL here. Do not merge.
