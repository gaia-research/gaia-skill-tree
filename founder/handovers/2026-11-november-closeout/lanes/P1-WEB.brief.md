# Lane P1-WEB — wire the approved redesign into the live site (#2528)

Read `_COMMON.md` in this folder first.

**Team:** Pi. You are the lead (`openai-codex/gpt-6.2-sol`, xhigh). Authorized seats: `scout-luna`, `worker-hydrogen` (main executor), `worker-neon`, `planner-sol-shared`, `advisor-astra`, `reviewer` (Terra). You decide when to scout, plan, execute and review, and how deep. Run the canonical Pi subagent preflight for each seat you intend to use and record it in your handoff.
**Worktree:** `~/nov-wt/web`, branch `design/nov26-web` off `dev/november-2026-cosmetics`. Stack further branches off it if you want smaller PRs (`gh stack` is fine); every PR's final base is `dev/november-2026-cosmetics`.
**Write scope:** `docs/**` site source (HTML, CSS, JS, `docs/assets/**` WebP only), frontend tests under `tests/`, the cache-bust page list in `scripts/build_docs.py` `build_html_cache_busting()`, browser evidence under `founder/reports/november-closeout-2026-11/phase-1-website/`, and your handoff `founder/handovers/2026-11-november-closeout/lanes/P1-WEB.md`.
**Not yours:** `founder/website-design/**` (lane P1-DOCS writes it), `registry/**`, `src/**`, generated Class S data (`docs/graph/**`, `docs/api/**`, `docs/og/**`), `docs/badges/**` except through a change you flag first.

## Objective
The approved 20 Nov prototype becomes the real gaiaskilltree.com experience on `dev/november-2026-cosmetics`: every surface family it composes, working from live generated data, at 1440 px and 390 px, in both worlds (Yggdrasil IV default, Arbor I lens). Issue #2528 has the scope list and rules. This is the site, not another prototype.

## Sources (precedence order; the owner wins on conflict)
1. `META.md`, `GOVERNANCE.md` — standing, Origin, trust semantics.
2. `founder/GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md` §§1–6 — adaptive composition, three visual-authority layers, manifests.
3. `DESIGN.md` (tokens, components), `founder/ARBOR-DESIGN.md` (Arbor law), `PRODUCT.md`, `CONTEXT.md` (vocabulary; banned words).
4. `founder/handovers/2026-11-20-skill-tree-redesign/README.md` — the decision table is binding (round nodes, Fusion inner ring, Uniques as fruit, Trust Ledger beside Evidence Library under Yggdrasil only, Leaderboard page + homepage section, Hell-Heaven placeholder, Diamond Seal geometry).
5. The prototype: `…/prototype/README.md` first (including "Known prototype shortcuts" — do not copy them), `BLOBS.md`, `project/Brief.dc.html` (coverage matrix, round three), then each board. `project/atlas.css` holds the prototype tokens.
6. `founder/website-design/**` as lane P1-DOCS pushes it to `origin/docs/website-design-intent`. Fetch it as you go. Where it disagrees with the prototype or canon, canon then prototype win; note the conflict in your handoff.
7. `docs/agents/design-entrypoints.md`, `deferred-surface-convention.md`, `fixed-nav-clearance.md`, `frontend-known-issues.md` — invariants with CI guards behind them.

Skills to load by reading their `SKILL.md` under `.agents/skills/` or the user skill dirs: `impeccable` (build and finish quality), `feature-pipeline` (explore → plan → implement → review), `gaia-preview` (Cloudflare preview of a branch). Use them; do not paste them into worker prompts — point workers at the files.

## Constraints that are easy to miss
- **Assets.** No A1–A5 or R1–R3 asset is stamped, and their production is blocked (CAMPAIGN.md LR-2, LR-3). Build every slot so a stamped asset drops in later, and ship the handoff-named fallback now: R1 → the prototype's static SVG lens glyphs; A5 → canonical `docs/assets/marks/diamond-seal.svg`; A1 → no plate, live canvas only; A2 → the existing Hall placeholder (#1326; disclose per the deferred-surface convention if it is a bridge state). Reused approved art (medallions, Origin wreath, Yggdrasil backdrop, Ascension Overdrive, approved character posters) stays as is.
- **Semantics.** Evidence Platinum/Gold/Silver/Bronze, the Origin wreath, rank medallions and Honor Red keep their meaning in both worlds. Arbor shows no stars or rank colour. Graph relationships come from the real graph only. Ranking order comes from the real data only.
- **Existing behaviour.** Keep deep links working (skill, contributor, badge URLs). The badges page and the named Skill Explorer have known breakage traps; read `frontend-known-issues.md` before touching either, and run its manual checks.
- **Scope honesty.** Implement the full approved scope. Do not quietly drop an approved surface; do not promote a deferred endgame aspiration (for example a React migration or a Blender gold-canon scene) into scope. If a surface cannot be finished, ship its disclosed bridge state with a tracking issue and say so.
- **Guards to run locally before each PR:** `python scripts/check_nav_mounts.py`, the hex-colour guard (Guard A in `.github/workflows/docs-cohesion.yml`), `python scripts/build_docs.py --check` (warn-only categories are fine; explain any hard diff), and the frontend tests you touch.

## Acceptance (falsifiable)
1. A surface inventory committed in your handoff: every prototype board → live route → data source → PR that implements it → status. Nothing in the prototype's coverage matrix is missing from it.
2. Each surface family renders from live data in both worlds and at both widths, with no console errors. Evidence: WebP screenshots (1440 and 390, Yggdrasil and Arbor) plus a keyboard/focus pass and a reduced-motion pass, under `founder/reports/november-closeout-2026-11/phase-1-website/`.
3. Every PR body has an **Entrypoints** section (nav, footer, homepage, `GAIA_MOUNTS`, cross-links, cache-bust).
4. Independent review by the `reviewer` seat (Terra) on each PR, verdict recorded; findings fixed and re-reviewed by an independent seat, never self-accepted.
5. A `gaia-preview` deployment of your final branch head, URL in the handoff.
6. PRs ready, unmerged, base `dev/november-2026-cosmetics`. The Lead merges them, opens the aggregate PR to `main`, and the founder accepts or vetoes.

## Reporting
Update `lanes/P1-WEB.md` after each PR opens. When the lane is done or blocked, end your turn with a one-paragraph status the Lead can read with `herdr agent read`.
