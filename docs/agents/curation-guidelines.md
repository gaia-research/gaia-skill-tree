# Curation Guidelines

Refer to [DEV.md](../../DEV.md) and [curation-environment.md](curation-environment.md) for local environment setup, portable diagnostic verification (`python scripts/environment/doctor.py`), testing, and CI troubleshooting. Keep these curation-specific rules in mind.

All meta shifts route through `gaia dev add` / `gaia dev merge` / `gaia dev split` / `gaia dev evidence` (Programmatic-First Policy) rather than hand-edits.

## 1. `links.github` URL must use `blob/` not `tree/`
`src/gaia_cli/install.py::_parse_github_url` only recognises `https://github.com/owner/repo/blob/branch/subpath`. A bare repo URL (`https://github.com/owner/repo`) installs to the repo root and makes the skill undiscoverable (symlink has no `SKILL.md` at top level). GitHub's directory-view URLs use `tree/` — convert them to `blob/` manually.

## 2. Only `links.github` is read by the installer
The install pipeline reads `meta.get("links", {}).get("github")` and nothing else. Wrong keys seen in the wild and their fixes:
| Wrong key | Fix |
|---|---|
| `links.repo:` | rename to `links.github:` |
| `links.docs:` holding the install source | rename to `links.github:` (strip any `#fragment`). A real documentation or landing page stays in `links.docs` (set it with `gaia dev update-named <id> --docs-link <https-url>`); the installer never reads it |
| `links.arxiv:` | add `links.github:` alongside (keep arxiv) |
| `origin: https://...` | move URL to `links.github:`, set `origin: false` |

## 3. Suites never need `links.github` — do not flag them as uninstallable
Any skill with `suiteComponents` (e.g. `mattpocock/skills`, `garrytan/gstack`) installs by iterating its components. It has no installation directory of its own and does not need `links.github`. Only **non-suite** individual skills need `links.github`.
For non-suite skills at 2★ or below with no known public repo: run `gaia dev update-named <id> --installable false` and do not re-research on repeated audit passes. That removes `links.github` but keeps `links.docs`, so a registry-only record can still point at its documentation or landing page. See **CONTRIBUTING.md §12** for the full exempt list and the 3★+ demotion rule.

## 4. Suite component links need subpaths
A suite skill (has `suiteComponents`) whose `links.github` is a bare repo root will install symlinks pointing to the repo root. Every component must have a `blob/branch/subpath` URL pointing to its actual skill directory.

## 5. Canonical source URL by evidence type

Each Stage-1 evidence type has one canonical URL shape. Using the wrong shape
either breaks the type's own scoring inputs or collides with same-source
dedup (`(type, url)`-keyed — see §6 below) in unintended ways.

| Type | Canonical URL | Notes |
|---|---|---|
| `repo-own` | `https://github.com/owner/repo` | Repo root — commits/contributors counted from the repo API. |
| `github-stars-own` | `https://github.com/owner/repo/blob/branch/subpath/SKILL.md` | Use the specific blob URL, not the repo root, in a multi-skill (suite) repo — one `github-stars-own` row per skill at its own blob URL avoids every skill in the suite colliding on the same `(type, url)` dedup key. |
| `proxy-containment` | URL of the external project bundling the skill | Strictly external (`externalStars >= 10000`, distinct `owner/repo` from the skill's contributor, own/canonical repo, and `suiteRef` repo) — never the skill's own repo. |
| `verifier-attestation` | URL to the attestation record (PR review, issue comment, signed statement) | |
| `benchmark-result` | URL to the published benchmark leaderboard/results page | Requires a `percentile` field alongside the URL — see §6 below. |
| `arxiv` | `https://arxiv.org/abs/XXXX.XXXXX` | Abstract page, not the PDF. |
| `peer-review` | URL to the written critique/review record | See #1418 multi-target peer-review partitioning for one URL covering several skills. |
| `self-attestation` | Skill's own repo or a contributor declaration URL | Max 1 entry per skill; flat 10 magnitude regardless of URL content. Never add a synthetic `self-attestation` row solely to push a suite component past the 49.9 TM shared-repository cap. |
| `social-signal` | URL to the specific video/post | Eligible first-party (author/maintainer) or third-party demonstration directly covering the target skill (not a channel/profile URL or unrelated upload); no 30-day publication hold (#2473). |
| `npm-downloads` | `https://www.npmjs.com/package/<name>` | Package page; download counts fetched via the npm registry API, not scraped from this URL. |
| `fusion-recipe` | N/A (structural) | Auto-derived for fused/Ultimate skills; never hand-added. |

## 6. Evidence pipeline — Trust Magnitude learnings (I11, 2026-06-20; reconciled #2052)

Formulas, weights, caps, dedup, inheritance, grade floors and star gates are **not**
restated here. They live in the canonical [curation authority map](curation-authority-map.md),
which `tests/test_curation_authority_map.py` checks against the live engine. The notes below
are operational learnings and defer to that map.

**Same-source dedup is `(type, url)`-keyed — cross-type never collapses** (`_dedupeSameSource` in `trustMagnitude.py`): two rows only collapse into one when they share BOTH the same evidence `type` AND the same canonical URL; the highest-magnitude entry wins and the rest are recorded in `_collapsedSources`. A `repo-own` row and a `github-stars-own` row at the identical URL are DIFFERENT keys (different type) and both count independently — they do NOT dedupe against each other. Dedup only bites when you add a *second row of the same type* at a URL already carrying one (e.g. two `repo-own` entries at the same repo, or two `github-stars-own` entries at the same URL after a rename) — in that case only the higher-scoring one counts.

**github-stars-own has no repository-count divisor**: the score follows the logarithmic adoption curve (authority map §1). `skillCountInRepo` is recorded provenance and never divides it. What bounds a large suite is the suite-component shared-repository cap (49.9 TM per component, so the baseline alone grades C) together with the one-row plateau, not a divisor. For high-impact additions, prefer independent evidence (`peer-review`, an eligible `benchmark-result`).

**peer-review is the highest-impact type for science skills**: `reviewers=3` gives magnitude=75, weight=1.2, so artifact_score≈90. One published NAR/Nature paper lifts a skill from TM=10 to TM=100+ (A grade) immediately.

**benchmark-result is catalog-gated**: a row scores only when its `benchmarkId` is approved in the benchmark source catalog and its provenance normalizes to a scoring lane (`verified` 2×, `reported` 1×). Its magnitude uses `percentile` when present, otherwise a normalized `score` (`gaia_cli.benchmarkCatalog`). A row with neither, or one that is not eligible, contributes nothing.

**rm-evidence --source removes ALL entries at that URL**: If two entries share the same source URL (e.g. `repo` and `github-stars-own`), `--source URL` removes both. Inspect indices first.

**An upstream file moved, the evidence did not**: `gaia dev move-evidence <id> --from <old> --to <new> --notes "<commit>"` changes that one row's address and keeps its date, numbers and grade (#2837). It refuses a frozen skill, and any move that would change a score. Use it only when the new address is the same source. Pointing a row at a different source changes the evidence itself, which is a Class C decision; the command prints a note when the repository or site differs, but it cannot check this for you.

**CLI run path in worktrees**: In worktrees, `python3 -m gaia_cli` may resolve to the installed system version, not the worktree source. Use `PYTHONPATH=/path/to/worktree/src python3 -m gaia_cli` to ensure branch-local CLI (e.g. when testing a new flag from a pending branch).

**social-signal eligibility, view floor, and no 30-day hold (#2473)**: Both first-party (author/maintainer) and third-party public demonstrations of the target skill are eligible (`sameAsAuthor = 1.0`, `publishCooldownDays = 0` — no 30-day waiting window; see [curation authority map](curation-authority-map.md)). Each row must substantively demonstrate the skill (record `creatorRelation` and `relevanceNote`; reject unrelated uploads), clear the view floor (`views < 1000 → score = 0`; 10K views ≈ 32 score), and obey `(type, url)` dedup, the per-creator 3-row `1.0 / 0.5 / 0.25` plateau (rows without `creator` collapse into `_unknown`), and the 80.0 TM hard cap per skill.

**proxy-containment vs social-signal and no synthetic self-attestation (#2473)**: `proxy-containment` strictly requires a qualifying external, non-first-party repository (`externalStars >= 10000`, distinct `owner/repo` from the skill's contributor, own/canonical repo, and `suiteRef` root). Never file a first-party repo or demo video as `proxy-containment`, and never add a synthetic `self-attestation` row to push a suite component past the 49.9 TM shared-repository baseline cap.

**firecrawl-search as WebSearch fallback**: When WebSearch API is down, use `firecrawl search "<query>" -o .firecrawl/result.json --json`. Always write to `.firecrawl/` directory.
