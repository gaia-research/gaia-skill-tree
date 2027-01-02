# Changelog

All notable changes to GAIA are documented in this file. Versions follow semver (MAJOR.MINOR.PATCH); the three manifests (`pyproject.toml`, `packages/cli-npm/package.json`, `registry/gaia.json`) move in lockstep.

## [10.2.0] - unreleased (version proposed by the release bot in #2859)

A minor release, and mostly a content release: `v10.1.0..main` changes the registry, the generated site files and badges, one site script (`docs/js/world-tree-layout.js`), how a PyPI wheel is built and checked, and maintainer tools and documents. **Nothing under `packages/` or `registry/schema/` changed since 10.1.0, and under `src/` only two `gaia dev` maintainer commands did**, so every other command behaves as in 10.1.0. It is minor because it brings new skills and one new command (`feat` commits). **No Trust Magnitude weight, grade floor, suite-component cap, Origin rule or schema change in this release.**

### Registry

- **Twenty-one new named skills for 3D, scroll, anime and video** (#2856, #2857, #2867, #2869). `adithya-s-k/manimce-best-practices`, `cloudai-x/threejs-fundamentals`, `egsecda/vocaloid-style-mv`, `el4cteo/blender-asset-qa`, `greensock/gsap-scrolltrigger`, `img2threejs/img2threejs`, seven `majidmanzarpour/threejs-*` skills (`audio-generator`, `debug-profiler`, `game-director`, `game-ui-designer`, `gameplay-systems`, `image-generator`, `qa-release`), seven `remi-kailli/*` skills (`procedural-blender-animation` and six `three-d-*` skills) and `tielixir/blender-anything`. Published levels range from 2★ to 4★: four are at 4★ (`el4cteo/blender-asset-qa`, `greensock/gsap-scrolltrigger`, `img2threejs/img2threejs`, `tielixir/blender-anything`). The named index grows from 434 to 455 records (360 to 381 at 2★ or above), from 233 to 245 buckets and from 82 to 91 contributors.
- **Thirteen new generic skills and two reclassified.** Basic: `asset-validation-3d`, `beat-synchronization`, `character-animation`, `modeling-3d`, `realtime-3d-scenes`, `scroll-animation`. Fusion: `animated-3d-film`, `anime-music-video`, `character-story-video`, `image-to-procedural-3d`, `music-video`, `playable-3d-game`, `video-to-3d`. `scroll-driven-web-design` and `scroll-world` move from basic to fusion; `mathematical-animation` swaps its prerequisite `data-visualize` for `timeline-animation`, and `video-composition` no longer lists `map-animation`, `video-saas`, `video-interactivity` and `video-captions` among its derivatives. Generics total 322 to 335.
- **Two story skills move to 4★ under a new generic.** `fahniazz/cartoon-3d-short` and `fahniazz/minecraft-story` go from 3★ in `video-composition` to 4★ in `character-story-video`, following the founder ruling recorded in `evidence/oneshot/intake-2838/README.md` (landed in #2857).

### Website and content

- **Report.** "Twenty New Skills for 3D, Scroll, Anime and Video" (#2860).
- **World Tree.** The seed bulb stays compact when new root generics are added, so the new basic generics do not stretch it (#2868).
- **Badges.** Current badge assets are regenerated for the new registry (#2870); badge drift is warn-only in CI and badges only change through reviewed badge PRs.

### Release and maintenance tooling

- **`gaia dev move-evidence`** corrects the address of one evidence row after an author moves or renames a file. It keeps the row's type, numbers, dates and verification, logs both addresses, and refuses a frozen skill and any move that would change a score (#2871, closes #2837).
- **`gaia dev calibrate-trust-magnitude --refresh-apex` keeps who signed an apex promotion and when.** Each refresh used to drop both from the record (#2879, part of #2272).
- **A weekly check for skills removed upstream.** It clones each linked repository once, without the GitHub API, and lists in one tracking issue the skills whose file the author deleted, and the skills whose link is fixed to an older version. It changes no record (#2872, #2877, closes #2836). The weekly evidence check now starts at 06:23 UTC, away from the full hour (#2878).
- **Every wheel carries its own registry snapshot.** The publish workflow now takes the snapshot from the release being published, patches included; before, a patch wheel reused the snapshot of its `X.Y.0` release. A new check, `scripts/check_wheel_snapshot.py`, refuses a wheel whose snapshot is missing or empty, or whose index and records list different skills (#2775, closes #2710). Publish from the release tag, not from `main`.
- **Who merges.** ADR-0002 records the founder's rulings of 2026-12-26 and 2027-01-02: Class C and visible design wait for the founder, releases follow their automation, and everything else merges on finished checks and one independent review (#2793, #2886).
- **Steward and founder documents.** The Steward may close issues under one rule (A1) for the one approved batch (#2741), and the cloud routines have a directory with owners, checks and recovery steps (#2698).

## [10.1.0] - 2026-12-28 (GitHub pre-release, never published to PyPI)

A minor release (30 `feat(...)` commits since `v10.0.1`, merges not counted), tagged by the release bot on 2026-12-28 after #2764 merged. It is still a GitHub pre-release (`prerelease: true`) and PyPI's newest `gaia-cli` is `10.0.0`, so **no PyPI user has received 10.0.1 or 10.1.0**; `10.2.0` above is the next version that could, if it is published by hand: only a major release goes to PyPI by itself. 10.0.1 was also tagged as a GitHub pre-release (2026-12-02) and never promoted, so this entry covers both. Because the version ends in `.0`, its release asset carries a refreshed registry snapshot; the published 9.5.1 patch wheel and a 10.0.1 build carried none (#2710). **No Trust Magnitude weight, grade floor, suite-component cap, Origin rule or schema change in this release.** Registry content that reached `main` since 10.0.1 is listed under Registry.

### What a CLI user will notice

- **`gaia dev oneshot`: issue-first one-shot runs.** New verb (`plan`, `steward-plan`, `forecast`, `grant`, `merge-check`, `land`, `status` and more) with a run ledger, a forecast and a founder-grant record, backing the one-shot route on the merge gate that the founder ratified on 2026-12-20 (RFC #2723, #2722, #2726). The route only ever merges a PR on its own allowlisted profile once an independent reviewer approved the exact head, required checks are green and the grant is valid; merge authority, governance text, schemas, the trust engine and releases stay founder-gated. `gaia steward full run --oneshot` binds a Steward run to a campaign (ADR-0001, #2754, #2757).
- **Calibrating a new record writes its first Trust Magnitude stamp.** `gaia dev calibrate` used to leave a freshly added named record unstamped, so `gaia dev validate` failed in CI; it now stamps through `calibrate-trust-magnitude`, checked before the level is written, and leaves existing stamps alone (#2744). Calibrating a record below its 2★ placeholder before it was ever published is logged as a `note`, not a `demote` (#2745).
- **Safer failures.** `gaia dev docs` exits non-zero when a build step errors and reports a failed rebuild after a `--build` verb cleanly (#2498). `gaia trust explain` loads the merged registry map and returns the right exit code (#2516, #2618). A damaged named record no longer crashes lookups (#2608); `freeze`, `trust restamp` and `calibrate-evidence-grades` refuse to run on unreadable or unprovable frozen custody instead of treating members as unfrozen. `gaia init` no longer crashes on a Git identity the locale cannot decode.
- **Evidence and links.** An in-place `gaia dev evidence --index` refresh is no longer flagged as a same-source duplicate (#2594), and the schema text for `github-stars-own` freshness points at that flag. `gaia dev update-named --github-link` timeline events carry `--notes`; there is still no relink verb for frozen records (#2583).
- **Jev advice is off unless you ask for it** (from 10.0.1, #2665). `gaia dev assess --jev off` always returns the fallback; cached replay is the explicit `--jev offline` mode. The monthly dollar envelope is gone. Documented in `docs/agents/jev.md`.
- **Python 3.10 installs get a TOML parser.** `pyproject.toml` adds `tomli>=2.0.1` for Python older than 3.11 (#2661).

### Registry

- **Ten new named skills and four new generics.** Named: `aaryan1524/visualize`, `danielwh2/sprite-stacking`, `fahniazz/captions`, `fahniazz/cartoon-3d-short`, `fahniazz/minecraft-shorts`, `fahniazz/minecraft-story`, `mankidev/antialgorithm`, `mizchi/explainer`, `scrolltide/scrolltide-ai-studio` and `timini/verify`. Generics: `creative-divergence`, `layered-sprite-construction` (basic), `mutation-based-test-adequacy` and `verified-adaptive-explanation` (fusion). Three more `claude-shorts` skills were deferred because their bucket's Origin is blocked (#2730). Landed through the founder-locked one-shot batches for intake issues #2725, #2274 and #2275 (PRs #2729, #2739, #2743); the registry now holds 478 named records (468) and 322 generics (318), and the public named index lists 360 skills at 2★ or above (351).
- **37 `ruvnet` skills point at their own SKILL.md.** Their `links.github` was the `ruvnet/ruflo` repository root, so installing any of them linked Ruflo's top-level SKILL.md under the wrong name (#2635). Suite roots pass the Star Bar through their components in the meta sweep, not by themselves (#2635).
- **Records are read strictly.** A named record is split on whole fence lines in every reader and writer, and the index generator writes nothing while a skill record is damaged (the apex count names the damaged record instead of counting one fewer).

### Website and content

- **Trending.** The page compares with the closest older snapshot when the history has a gap, keeps a usable baseline when pruning and names the comparison date in the feed, so a skill is no longer listed as new because yesterday's snapshot was missing (#2772, #2773). A failed refresh publishes nothing, and damaged trending files are refused. Showing the comparison date on the page is not in this release: it is held for design review in the open draft PR #2774.
- **"Copy page for agents"** works on the docs, badges and share pages, and the footer script runs its own copy button.
- **Reports.** The December meta report in pictures (#2765), the Holiday Steward Marathon report, and weekly content-engine reports 2026-50, 2026-51 and 2026-52. A weekly page no longer counts as damaged for linking the real previous week.
- **Hardening.** Evidence library, skill graph, skill explorer, share bundle and benchmark pages build DOM with `createElement` instead of markup strings, and share and attestor links are validated.

### Release and maintenance tooling

- **Publishing.** A PyPI install smoke test runs after each publish. Making every wheel carry its own release snapshot, and refusing a mixed one, is not in this release: it follows in 10.2.0 (#2775, #2710). Releases keep committing refreshed trending data and new share cards (#2501).
- **Docs build.** `scripts/build_docs.py --check` works on a scratch copy and changes no file, and stops early with a working remedy when the named index is missing.
- **Steward and one-shot gate.** The gate has an absolute floor and a structural path-rule set after two independent reviews; issue hygiene, PR maintenance, credential dispositions, the weekly recovery and the founder desk were hardened. These are maintainer tooling and do not change what the CLI installs for a user.

## [10.0.0] - 2026-12-02

### November 2026 closeout — EPIC #2527 — support skills unranked, Origin needs 2★, renamed ids get aliases

**A breaking release for consumers of the public registry data and URLs, approved by the founder (rulings 2026-11-28 and 2026-12-02). It is the November monthly closeout inside Yggdrasil IV (ratified 2026-10-25), not a new meta generation.** No CLI command or flag is removed and the schema changes are optional fields. What breaks is registry content and published files: 22 named ids leave the public named index (`docs/graph/named/index.json`), the per-skill API, badge and OG files of 16 of them are deleted, and the rule for who holds Origin changes. **No Trust Magnitude weight, suite-component cap (49.9), grade floor (S 250, A 100, B 50, C 20) or Fusion Score rule changes.** One scoring addition, a declared repository lineage that counts as one evidence source, is listed under What is new. Releases 9.1.0 to 9.5.1 are recorded on GitHub Releases, not in this file. 9.5.1 was the last release, so this version also ships what reached `main` after it, including the redesigned website (#2537) and the install hardening (#2541). The sealed monthly record, with verdict "held" because 20 items wait for a founder decision, is `founder/reports/november-closeout-2026-11/meta/closeout-report.md`.

#### What breaks

- **Support skills are no longer Named Skills.** Nine ids leave `registry/named/`, the named index and `docs/api/v1/skills/`: `firecrawl/firecrawl-build-onboarding`, `garrytan/gbrain-upgrade`, `garrytan/gstack-upgrade`, `garrytan/setup-browser-cookies`, `garrytan/setup-deploy`, `garrytan/setup-gbrain`, `garrytan/sync-gbrain`, `heygen-com/remotion-to-hyperframes` and `mattpocock/setup-matt-pocock-skills` (#2614). Each becomes an unranked support piece in `registry/support/components.json`, pinned to a commit, with no stars, Trust Magnitude, grade, Origin, badge or ledger row (`META.md` §4.1, founder rulings 2026-11-30 and 2026-12-01). History is kept in `registry/support/migrations/<owner>/<slug>.json`. A support piece installs only together with the skill it supports.
- **Seven ids are renamed.** `gsd-build/get-shit-done`, `gsd-build/gsd-discuss-phase`, `gsd-build/gsd-execute-phase`, `gsd-build/gsd-plan-phase`, `gsd-build/gsd-ship` and `gsd-build/gsd-verify-work` become `open-gsd/<same slug>` (#2617); `trailhq/graft` becomes `trailhq/trail-code` (#2615). The named index gains a top-level `aliases` map of old id to current id (69 entries: every id change recorded in a skill's timeline, not only these seven). `gaia skills install` follows the map and says which current id it installed (#2640, #2642).
- **Six records are removed outright:** `gaiabot/gaia-triage`, `laravel/upgrade-laravel-v13`, `majiayu000/edge-model-compression`, `mbtiongson1/gaia-integrity`, `mbtiongson1/gaia-wiki-sync` and `remotion-dev/remotion-upgrade`.
- **Published files are deleted, with no redirect pages left in the repository.** For the 16 ids above that were retired or renamed away (9 support, 7 renamed): the `docs/api/v1/skills/<id>.json` file, the badge images (`docs/badges/_assets/<id>.svg` and `<id>-seal.svg`) and the OG image (`docs/og/<id>.svg`; a `.png` too). `docs/api/v1/contributors/gsd-build.json` and `/u/gsd-build/` move to `open-gsd`. The contributor pages `/u/gaiabot/`, `/u/laravel/` and `/u/majiayu000/` are removed with their last skill. Contributors: 78 before, 75 now. A README that embeds one of these badge URLs will show a broken image.
- **Origin needs a Named skill published at 2★ or above.** Awakened records, records at 1★ and records clamped to 1★ by their Trust Grade cannot hold Origin, and frozen skills no longer bypass this (founder ruling 2026-11-30, HOLD-086; `src/gaia_cli/origin.py`, `META.md` §4.1, #2572, #2579). A bucket can now have no Origin holder: 34 of 229 buckets in the named index have none (none of 230 in 9.5.1). Entries with `origin: true` fall from 271 to 228, and `originStandings` from 244 entries to 195. This reverses the 9.0.0 line "a 1★ skill can hold it". Consumers that assume every bucket has an Origin holder must handle an empty one. The `origin` description in `docs/api/v1/openapi.json` changes to match.
- **Champion is retired.** The named index lists each bucket's Origin holders first (`originFirstSortKey` replaces `championSortKey` in `scripts/generateNamedIndex.py`; `META.md` §6.1 is now "Origin First"). This changes display order only; the `role` values stay `origin` and `variant` (#2597).

#### What is new

- **Support pieces and their CLI.** `registry/support/components.json` holds 9 pieces, each with a commit, a pinned SKILL.md blob URL, SHA-256 hashes of the SKILL.md and licence, the skills it supports and its `formerNamedId` (new optional field in `supportComponent.schema.json`, #2603). `gaia dev support migrate|add|rm|list` manages them (the first three need Verifier authorization; `list` is read-only; #2609), and `gaia dev rm` refuses to remove a skill that is the only target of a support piece unless `--with-support` is passed. `CONTEXT.md` defines Support Skill.
- **Id aliases and safe renames.** `gaia dev rename` now works across contributor namespaces and suites, keeps the skill's history, moves user-tree unlocks to the new namespace and publishes the alias; new flags `--notes`, `--keep-name` and `--with-suite` (#2600, #2620).
- **Declared repository lineage.** A named record can carry an optional `repositoryLineage` (schema in all three schema copies, #2598), written only by `gaia dev lineage` (`--approval-ref` required, #2601). `github-stars-own` rows from the repositories of one declared lineage count as one source (the higher row is kept), and the 49.9 suite-component cap applies across the lineage (founder ratification 2026-12-01, HOLD-037). It is declared on the six `open-gsd` records. A record without a declaration scores exactly as before.
- **4★ live-usage gate.** `gaia dev calibrate` and `gaia dev add --named` refuse to write a 4★ or higher record unless it has at least one of its own evidence rows of type `github-stars-own`, `repo-own`, `social-signal`, `npm-downloads`, `proxy-containment` or `benchmark-result` whose source is outside the Gaia repository (`META.md` §2.4, founder ruling 2026-12-01, #2612). Lowering a level is always allowed, and no published level changes because of the gate.
- **Install fixes.** A commit-pinned `links.github` (a 40-hex ref) used to fail on `git clone -b <sha>`; it now fetches that exact commit into a `<repo>@<sha12>` cache folder, and `gaia update` never pulls a pin (#2609). Every support piece is pinned, so they depend on this. Installing a suite over a copy of a former support skill that was installed before this release migrates it to the pinned piece, an install never replaces an installed support piece, and an id that became a support piece is refused with the skills it supports (#2640). Install paths are confined to the cloned repository, path-traversal components in GitHub links are rejected, and a symlink that resolves outside the clone fails the install (#2541, on `main` since 2026-11-28 with the website landing).
- **More `gaia dev` and `gaia steward` options.** `gaia dev add-nested-suite-members` and `remove-nested-suite-members` guard changes to existing nested suites (#2576, #2588); `gaia dev update-named` gains `--description` (#2575) and `--docs-link` (writes `links.docs`; `--installable false` keeps provenance links, #2596); `gaia steward full run` gains `--dispatch-cap-decision ID` (#2524). `scripts/add_post.py` escapes raw HTML in Markdown sources; only fenced code, `{{include: file}}` and `{{fig: name}}` pass through (#2524).
- **Website.** The redesigned site landed on `main` on 2026-11-28 (#2537, Phase I of the epic): one shared shell, two selectable worlds (Yggdrasil IV and Arbor), a per-skill dossier at `/named/report.html?id=<id>` and a new Changelog page at `/changelog/`. Rive motion (#2483) and the Blender world (#2463) are paused by the founder as open issues; their remaining work is not part of this release. This release adds Origin-holders-first ordering to the Skills page's By capability view (#2605), changes the Tree Explorer mouse controls (#2604) and regenerates badges and share images (#2623). The November 2026 Meta report is published at `/meta/reports/` (#2639, #2643).
- **Registry.** 786 records, every one reviewed in the monthly closeout: 318 generic skills and 468 named records (424 Named, 44 Awakened), plus the 9 support pieces. 75 contributors. 228 Origin holders in 195 of 229 buckets. Four skills are frozen: Dify frontend review (#2570), Gooseworks Notte (#2571), `garrytan/cso` and `mattpocock/resolving-merge-conflicts` (#2581); 28 are frozen in all, up from 24 on `main`.

#### Corrections

- `xquik-dev/hermes-tweet`: restored from Awakened 1★ to Named 2★ by founder decision HOLD-022 (#2569); its Trust Magnitude stays 42.47.
- Ten timeline events that were placeholders from an earlier reconciliation are superseded by the dated registry event they stood for (#2545), and 41 evidence, note and link fixes are applied (#2545, answering issue #2262). Three malformed `github-stars` evidence rows are removed from `performance-tuning` and `agent-memory-learning` (#2546).
- `garrytan/gbrain` and `firecrawl/firecrawl-skills` are suite roots with no skill file of their own. A README link and a bare-repository link made `gaia skills install` install every component and then fail on the root; both links are cleared (#2613, #2621).
- `huggingface/huggingface-llm-trainer`: the dead GitHub path is dropped, `links.docs` points to the maintained Space copy and the record is `installable: false` (#2630, HOLD-055).
- `yylo-dev/plan-ledger-tasks-yylo`: one verified external `proxy-containment` evidence row (HOLD-005, #2582) takes its Trust Magnitude from 0.0 to 40.45, grade C; its stored 2★ is unchanged.
- Every tool that reads manifest custody or frozen ids now reads them the same way (preflight, calibrate, Origin, the named index, trust restamp, leaderboard, meta sweep, the Trust Magnitude gate, freeze and trust appraisal; #2642). The release workflow's timeout rises from 10 to 45 minutes (#2642). `scripts/add_post.py` re-renders the pages that list posts and adds the JSON-LD block after saving a post, since those pages no longer carry its old marker zones (#2641).
- Pre-existing problems found by the final review are fixed in this release (#2644, #2645, #2646). `gaia dev add` of a named skill now runs the same status, Star Bar and promotion checks as `gaia dev calibrate` at 3★ and above, refuses frozen suite members at every level, and every nested-suite and support command reads manifest custody through one loader (#2649). `scripts/add_post.py` accepts only real `YYYY-MM-DD` report dates, never falls back to today on unreadable front matter, and writes only inside the reports folder (#2650). The skill-tree schema accepts the `demote` events and 6★ levels the CLI already writes (#2651). `registry/real-skills.json` is labelled as the tracked, hand-maintained catalog source it is; its bytes and readers are unchanged (#2652). Nine named records are repaired through the new `gaia dev repair-named-metadata` verb: eight `intelligentcode-ai` records get `createdAt: 2026-04-30` from their first Git commit, and one evidence key is renamed (#2653).
- By founder ruling 2026-12-02 ("1 stars = redact default"), contributors whose only records are below Named 2★ have no public profile page: 18 `/u/<handle>/` pages and their sitemap entries are removed, and the one rank-clamped 1★ row is withheld from the public leaderboard and Trust Ledger (352 to 351 records; #2654).
- `namedSkill.schema.json` and `skillTree.schema.json` admit the frozen record `Manavarya09/design-extract` by name, so it keeps its uppercase id unedited, and 11 historical skill-tree timeline entries are pinned as exceptions rather than rewritten (founder ruling 2026-12-03). A new test requires every named record and skill tree to validate apart from these (#2656).
- Three maintainer checks are fixed: the calibration drift gate no longer treats a calibration toward the same target as new drift (#2606), founder approvals are matched by target first (#2585), and the OG PNG parity check no longer writes to `main` (#2573).

## [9.0.0] - 2026-11-03

### Yggdrasil IV — EPIC #2189 — challenge-driven, reversible trust governance

**This is a breaking meta shift.** Ratified 2026-10-25 (`founder/YGGDRASIL_IV_RATIFICATION_2026-10-25.md`). Who may question a skill's standing, and how a skill recovers, are rebuilt. **No Trust Magnitude weight, cap, threshold, grade boundary or Fusion Score rule changes.** Releases 7.0.1 to 8.29.1 are recorded on GitHub Releases, not in this file. The fact-checked announcement is the Meta Report "Yggdrasil IV: A Challenge Must Be Earned, and Standing Can Recover" (`docs/meta/reports/2026-10-31-yggdrasil-iv-a-challenge-must-be-earned-and-standing-can-recover.html`).

#### What breaks

- **Origin is derived, never assigned.** The highest-merit named implementation in each generic bucket holds Origin, computed at build time (`src/gaia_cli/origin.py`). `gaia dev update-named --origin` refuses manual assignment, and the frontmatter `origin` field is historical attribution only. Ties share Origin; a 1★ skill can hold it.
- **One displayed level on every surface.** The Trust Grade ceiling (S 6★, A 4★, B 3★, C 2★, ungraded 1★) now applies on the trust ledger and the leaderboard, as it already did on the named index and the skills API. Stored levels are never edited; the ledger keeps `storedStars` beside `currentStars`. Consumers that read the old unclamped ledger stars will see lower numbers for skills above their grade.

#### What is new

- **Evidence-lifecycle schema.** Five evidence-lifecycle schema families are adopted, kept byte-identical across `registry/schema/`, `docs/schema/` and `src/gaia_cli/data/registry/schema/` (#2176). Evidence now counts once per type per source; this corrects how an existing rule was applied and is not a new rule.
- **Challenge lifecycle.** A challenge must be tested, independently re-checked and admitted before it can affect a rating; elapsed time, a broken link or a newer competitor is a reason to look, never a penalty. Four real challenges ran in October and none was admitted. Public record: the Trust Challenges page, `docs/trust/challenges/`.
- **Frozen skills keep their stars.** `gaia_cli.frozen.frozenIds` is the one definition of a frozen skill. A frozen skill keeps its locked Trust Magnitude and grade, competes for Origin, and is exempt from the grade ceiling: `clampLevelToGrade` and `publishedLevelNumber` take `frozen=True` (founder ruling 2026-11-03). `tests/test_frozen_skills.py` guards every frozen skill against un-freezing, recalibration or evidence changes after its freeze.
- **Registry.** 75 named skills added since ratification and 12 new generic skills plus one rename (`grill-me` to `interview-me`). 784 records: 311 generic and 473 named (426 named, 47 awakened). 237 Origin families.
- **Report tooling.** `scripts/add_post.py` supports `{{include: file}}` (confined to the source directory) and `{{fig: name}}` directives for interactive report figures.

#### Corrections

- `leonxlnx/output-skill`: the evidence row removed at its freeze is restored and its score is back at 50 (B). Hand-edited under an explicit founder waiver because no `gaia dev` verb can write a frozen record (#2277).
- `mattpocock/personal`: its owner tree is reconciled to the stored 3★ with `scripts/trace_timeline.py`.

## [7.0.0] - 2026-07-26

### Yggdrasil II — EPIC #1002 — the second meta generation of the registry

**This is a breaking meta shift.** The registry's classification model is rebuilt from the ground up. Ratified 2026-07-07 (v2 amendment 2026-07-14), folded into the live source of truth (`META.md` + `CONTEXT.md`), and released here. Four structural cuts land together, plus the Ascension Overdrive frontend redesign that moved in lockstep on the staging branch.

#### 1 — Type collapse: four values → two

The starless node `type` axis goes from `{basic, extra, ultimate, unique}` to just **`{basic, fusion}`** — `basic` for 0-prerequisite nodes, `fusion` for ≥1. The retired literals `extra` / `ultimate` / `unique` are gone from the schema, the CLI, and every read-time consumer.

- `feat(schema)`: collapse the type enum to `{basic, fusion}`, prune the now-dead `allOf` invariants, drop `evidenceFloors` (#995).
- `feat(cli)`: `gaia dev add --type` and `gaia dev reclassify` choices narrowed to `{basic, fusion}`; `gaia dev fuse` always writes a `fusion` node.
- `feat(#997)`: `scripts/migrate_taxonomy_v6.py` — hard-cutover reclassification (starless type rewrite + directory reorganization, Phase A) and named-skill recalibration (`type_change` + 4★ demotions, Phase B). **Live result: 113 basic + 130 fusion = 243 starless nodes, 0 residue in legacy values.**

#### 2 — Branch derived, never declared

The named-skill **branch** axis stops being a stored field and becomes a read-time derivation `branch = f(suiteComponents present?, rank)`. Three branches — `suite` / `standard` / `unique` — with two 6★ pinnacles: **Apex** (suite) and **Unique Impossible** (unique).

- `feat(tm)`: `computeBranch()` derives branch from `suiteComponents` + rank; provisional `checkUniqueImpossibleGate` (6★ Unique) and `checkUniqueBranchGate`.
- `feat(cli)`: `taxonomy.py` authority module (single source of truth for branch/rank/medallion/contractVersion) + unit tests.
- `feat(index)`: emit `branch` / `rank` / `rankWord` / `medallion` / `contractVersion` from `taxonomy.py` into the Class-S projection.

#### 3 — "Ultimate" rank rename

The rank formerly labeled "Ultimate" is renamed throughout the schema (`meta.json` label), CLI formatters, and every rendering surface. `feat(formatting)`: branch-aware rank labels with a Unique-branch accent.

#### 4 — Evidence Floor removal → Trust Magnitude sole gate

The per-star Evidence Floor and the ≥10k-stars hard requirement are **retired**. Trust Magnitude is now the sole promotion gate (S ≥ 250 / A ≥ 100 / B ≥ 50 / C ≥ 20). Live grades across 249 named skills: S=4 / A=42 / B=56 / C=76 / ungraded=71.

#### Ascension Overdrive (AOV) — the frontend register

The website was rebuilt to render the new taxonomy: rank 4–6 hot-tier node treatments (4★ dwarf / 5★ sun / 6★ pulsar), branch-forked medallions and badges (Suite gold / Unique amethyst→ember ladder), the Hall of Heroes ceremonial manifesto + windowed locator rail, Unique cluster repositioned to the front of the world tree, and a full `--tier-*` → `--rank-*` design-token migration across every JS/CSS/HTML surface. Frontend JS was collapsed onto the emitted taxonomy so the site no longer re-derives branch client-side.

#### Also in this release

- **Docs & agent-prompt ratification** (#994, #1000): `META.md` §4.4 Unique Impossible gate, `CONTEXT.md` quartet scrub, `DESIGN.md` truth-up; retired-floor logic and fabricated taxonomy scrubbed from the curation/audit/fusion agent skills.
- **CI guards** (#999): Yggdrasil II banned-synonym check, meta-sync check, timeline-pairing guard, Taxonomy Authority Guard, Apex/Unique gate checks.
- **Security hardening** (`fix(sec)`): resolved CodeQL high-severity DOM-XSS/taint sinks across `docs/badges/`, `docs/codex.html`, `docs/en/cli-reference.html`, `docs/js/hoh-modal.js`; hardened the `</script>` close-tag regex in the pre-CodeQL guard scripts.
- **Meta-post**: [Yggdrasil II: Two Types, One Trust Gate, and a Branch Axis That Is Never Declared](https://gaiaskilltree.com/meta/reports/2026-07-26-yggdrasil-ii-two-types-one-trust-gate-and-a-branch-axis-that-is-never-declared.html) — every stat verified against the live registry.

### Breaking changes

- Starless `type` values `extra` / `ultimate` / `unique` are removed. Consumers reading these will find `basic` / `fusion`.
- Named-skill `branch` is no longer a stored field — derive it via `computeBranch()` / read the emitted `branch` in the Class-S projection.
- `evidenceFloors` removed from `meta.json`; promotion is gated on Trust Magnitude alone.
- `gaia dev reclassify` is deprecated (type auto-derives from prereq structure).

## [6.0.0] - 2026-07-06

### Sprint D EPIC #902 — Evidence, Benchmarks, and the Content Engine

This release closes Sprint D, the "flywheel orbit" epic. Four key capabilities land together:

- **KC1 — Weekly Content Engine.** `.github/workflows/weekly-content-engine.yml` runs every Monday at 08:00 UTC, generating a canonical JSON report + public HTML page for the ISO week. Draft-only by default; toggle `GAIA_CONTENT_ENGINE_PUBLISH=1` in the `content-engine-live` environment to publish. First live report: [2026-28](https://gaiaskilltree.com/reports/2026-28/).
- **KC2 — `gaia push --benchmark`.** New verb for submitting a claimed benchmark score as a pending evidence row. See [`docs/benchmarks/humaneval-v1/`](https://gaiaskilltree.com/benchmarks/humaneval-v1/).
- **KC3 — Public /benchmarks/ page + reports archive.** New site sections at `gaiaskilltree.com/benchmarks/` and `gaiaskilltree.com/reports/` with nav + footer + homepage entrypoints per CLAUDE.md §Design Entrypoints.
- **KC4 — HumanEval CI reproduction.** `.github/workflows/benchmark-humaneval-ci.yml` reproduces a claimed HumanEval score deterministically and promotes the pending row to `provenance: ci-reproduced` with the workflow-run URL as attestor.

### Also in this release

- `fix(ci)`: branch-scope guard survives all-bot commit windows (#967) — `git log | grep -v github-actions[bot]` under `set -euo pipefail` no longer silently kills the check on cron-generated branches.
- `fix(content-engine)`: weekly report publish step is now idempotent (`git push --force-with-lease` upsert + open-PR detection), so stale same-week branches don't crash the runner.
- `fix(tests)`: `tests/test_seo.py:65` regex updated from `gaia\.tiongson\.co` to `gaiaskilltree\.com` (missed in the June domain migration).
- Domain migration to `gaiaskilltree.com` fully consolidated; all CNAME, sitemap, robots, and test references aligned.

### Breaking changes

None at the CLI or API surface. The major bump marks the Sprint D closure milestone, not a contract break; existing tree JSONs, evidence rows, and benchmark row shapes are all backwards-compatible.

## 5.1.1 — 2026-06-23

### Fixed
- **CI packaging**: Updated `publish-pypi.yml` workflow to copy the `registry/named` directory directly from the workspace instead of `/tmp/gaia-snap/registry/named` (#810). This fixes wheel packaging issues where fresh snapshots weren't bundled correctly.

## 5.1.0 — 2026-06-23

**Epic #780 Close-out & Badge Redaction Safety**

### Added
- **Pre-flight calibration constraints**: Calibrating a named skill to 3★+ now validates that `links.github` is present and uses a `blob/` URL. Missing or `tree/`-only links are rejected before write (#789).
- **Percentile guard**: `gaia dev evidence --type benchmark-result` now requires `--percentile <0-100>` to avoid generating ungraded entries with a 0 trust magnitude score (#789).
- **Redaction backstop**: Shipped `_apply_redaction_backstop` in `scripts/build_docs.py` to automatically evict stale pre-named (≤1★) handle directories from `docs/badges/_assets/` during docs compilation. This fail-safe also validates the committed tree and fails CI on drift (#808).
- **Deprecation warnings**: Wired deprecation warnings to top-level shims (`gaia release`, `gaia validate`, `gaia test`, `gaia docs build`, `gaia mcp`) directing users to their `gaia dev` counterparts. (Removal slated for v7.0.0).

### Changed
- **Housekeeping**: Relocated `MISSION.md`, `NOTES.md`, and `RESOURCES.md` from the repository root to `docs/en/` (#809).
- **Badges regeneration**: Rebuilt `registry.json` and restored deleted handle/skill SVGs for active contributors (#806).

### Removed
- **`gaia dev evidence --class` flag**: Fully removed the deprecated `--class` flag in favor of `--trust <0-100>` (#790). Callers using `--class A|B|C` must migrate to `--trust` before upgrading.

## 5.0.0 — 2026-06-20

**Breaking — Phase 1.5: G7 Trust Infrastructure**

This is the first release where Trust Magnitude is the canonical scoring axis. Old tooling reading `trustNumber` will see legacy values that no longer drive promotion decisions.

### New
- Trust Magnitude formula live in code (`src/gaia_cli/trustMagnitude.py`).
- 6-predicate Apex gate enforcement (was 9; cross-org and system-wide cap moved behind feature flags per 2026-06-17 delta).
- Public Trust Magnitude leaderboard at `/trust/leaderboard/`.
- Interactive `gaia tm-inspect` skill viewer + HTML/JSON output modes for `inspectTrustMagnitude.py`.
- `gaia dev evidence` numeric payload flags: `--magnitude`, `--reviewers`, `--views`, `--skill-count-in-repo`, `--percentile`, `--source-started-at`.
- Timeline action `apex_pr_signed` ratified in v3 RFC.
- Hover-reveal trust grade notch in skill plaques (I8).
- CLI Pre-Flight Rule: `gaia dev update-named` now rejects schema-invalid states before write (status=`named` requires `title` or `catalogRef`); auto-emits `name` timeline event on awakened→named promotion.
- `--title` and `--catalog-ref` flags on `gaia dev update-named` for one-shot canonicalization.
- `/memory-snapshot` skill at `.claude/skills/memory-snapshot/` for additive MEMORY.md updates.

### Changed
- 10-type evidence taxonomy (G7 RFC v2 ratified 2026-06-18, v3 ratified 2026-06-20).
- Trust grade thresholds at G7 floors: **S ≥ 250, A ≥ 100, B ≥ 50, C ≥ 20** (legacy 90/80/60/40 retired). All bundled schemas (`src/gaia_cli/data/registry/schema/`) sync'd to canonical.
- Apex gate depth-2 walker permits `suiteComponent` overlap with depth-1 (cycle-self guard kept). Implemented in I12.
- `generateNamedIndex.py` propagates frontmatter `trustMagnitude` / `overallTrustGrade` canonical (frontmatter wins; recomputation only when missing) — fixes mattpocock badge regression (20 → 34 named, suite TM 480.3) and S=4 leaderboard alignment.
- Top-4 S-grade skills (`garrytan/gstack`, `ruvnet/ruflo`, `mattpocock/skills`, `obra/superpowers`) hold `apex_pr_signed`; awaiting full A-graded-origins-≥-5 + tenure-≥-180-days closure (deferred to Sprint A).

### Distribution snapshot
- 249 named skills total
- **S=4, A=42, B=56, C=76, ungraded=71**
- (was S=4, A=20, B=31, C=93, ungraded=101 pre-Phase-1.5 — +30 across the C floor, +22 to A)

### Migration
- Schema additions (`sourceStartedAt`, `apexGateStatus`, `apex_pr_signed`) are additive — old data validates as-is.
- Tooling reading `trustNumber` for ranking should switch to `trustMagnitude` + `overallTrustGrade`.
- See `founder/handovers/G7_TRUST_TAXONOMY_RFC.md` (v2) and `founder/handovers/G7_RFC_V3_RATIFICATION_2026-06-20.md` (v3 delta).

### Closes
Phase 1.5 milestone (#8) — 29 issues closed. Final consolidation in PR #742 (merged 2026-06-20 at `4dd4e945`, never-squashed merge-commit per founder/GIT.md §3.2).

---

## Earlier versions

For releases prior to 5.0.0, see `git log --oneline --grep "release"` and the GitHub releases page.
