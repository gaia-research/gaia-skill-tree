# Phase A1: sealed snapshot reconciliation (November 2026 closeout)

Prepared 2026-12-02. Read-only census. Nothing was committed, nothing sealed was altered, no GitHub API call and no link probe was made.

- Integration HEAD examined: `8c271ab57eff599dae4450990faa506c87bc1ef6` (`~/nov-wt/final-head`, detached; `origin/dev/november-2026-meta` = same SHA, `~/gaia-skill-tree` refs).
- Seal source commit: `817f029a804f0d0f9245fc5a4707019b010bc873` (committed 2026-12-02T09:23:15Z). `817f029a8` is an ancestor of HEAD (`git merge-base --is-ancestor`).
- `origin/main` = `5e5aad73e`; it is an ancestor of HEAD (`git rev-list --count 8c271ab57..origin/main` = 0), so main carries nothing HEAD lacks. HEAD is 563 commits ahead of main.
- Sealed artifacts: `founder/reports/november-closeout-2026-11/meta/{closeout-ledger.json,checkpoint.json,closeout-report.md}` plus `inputs/` and `tools/` (all paths below are relative to that directory unless they start with another root).
- Skill read first: `.claude/skills/gaia-monthly-closeout/SKILL.md` at HEAD (terminal proof items 1-6; `cutoffStatus: final` needs `runAtUtc >= effectiveCutoffUtc`).

## Bottom line

1. Every sealed headline figure re-derives from the ledger, and `validate-ledger` returns VALID (exit 0).
2. After the seal nothing under `registry/named`, `registry/nodes` or `registry/support` changed (0 files). None of the sealed parity surfaces changed (`docs/graph/ledger/data.json`, `docs/api/v1/leaderboard.json`, `docs/graph/named/index.json`, and all of `docs/api`, `docs/u`, `docs/badges`, `docs/og`). No sealed figure is affected.
3. The lead's belief is right but incomplete. Post-seal changes are exactly three first-parent merges: #2634 (the seal), #2637 (merge of main) and #2638 (one baseline entry). #2637 is not only three files: it is all of main's PR #2589 (19 files), which changes Arbor source records under `registry/arbor/`, four Arbor projection files under `docs/graph/arbor/`, four `docs/js/atlas-*.js` scripts, `docs/benchmarks/index.html`, a handoff note and a test. These are not sealed figures, but they do change rendered pages that the seal never captured (section 6).
4. Re-running the seal's own coverage and parity code against the HEAD tree reproduces the sealed coverage records, `inventoryDigest` and parity summary exactly.
5. Link liveness was not re-probed at the seal. The 13-D sweep's liveness dimension is the 2026-11-27T15:57Z result, carried over (about 4 days 17 hours older than the seal run). Limitation is stated in the ledger and is real (section 5).

## 1. Sealed ledger headline figures, verified from the ledger itself

Source: `closeout-ledger.json` parsed with python3 (`json.load`), `checkpoint.json`, `founder-decisions-2026-11-30-dispositions.json`.

| Figure | Expected | Ledger value | Check |
|---|---|---|---|
| Records reviewed | 786/786 | `coverage.records` has 786 rows; named 468/468 (missing 0), generic 318/318 (missing 0); `coverageComplete: true` | OK |
| Split by disposition | n/a | 725 `reviewed-no-change` (417 named + 308 generic); 61 `proposed-change` (51 named + 10 generic). Every one of the 786 rows has a non-empty `dispositionProof` (the field is `dispositionProof`, not `proof`) | OK, matches README "725 / 61" |
| Other denominators | n/a | `suiteCount` 25, `contributorCount` 75, `evidenceRowTotal` 1032, `malformedEvidenceCount` 0, `duplicateEvidenceCount` 7 | recorded |
| Independent finding verifications | 110 | `auditCoverage.metaSweep.independentVerifications` has 110 entries: 102 `verified`, 8 `refuted`. They are 107 from Phase 2.2 (`inputs/phase2-2-independent-verification.json`, generated 2026-11-27T16:09:51Z; 102 upheld, 5 refuted) plus 3 added at the seal (VER-2026-11-108..110, all refuted, `inputs/seal-receipts-2026-12-02.json#newFindings`) | OK (107 + 3 = 110; 102 + 8 = 110) |
| Projection mismatches | 0 | `parity.passed: true`, `mismatches: []`, `summary`: `mismatchCount` 0, 352 leaderboard rows, 352 ledger rows, 228 originStandings entries checked; surfaces `docs/graph/ledger/data.json`, `docs/api/v1/leaderboard.json`, `docs/graph/named/index.json` | OK |
| Meta sweep | 13 dimensions | `dimensionsRun` 13, `metaSweepComplete: true`; 219 sweep findings in `inputs/sweep-13d-tip-817f029a8.json` | OK, with the liveness limitation (section 5) |
| Contested challengers | 2, no penalty | `reconciliation.challengerLeads` has 2: `gbrain` and `addy-osmani`, both `disposition: contested-no-penalty`, `verified: false`, `canonicalPenaltyApplied: false`, `autoApplied: false` | OK |
| humanGatedHolds | 20 held | 20 at top level and 20 in `reconciliation.humanGatedHolds`; all `status: "held"`, `autoApplied: false`, `canonicalPenaltyApplied: false`; boundaries: 13 `schema-adoption`, 7 `policy-change` | OK |
| Founder decisions | 92 = 52 + 20 + 20 | `founder-decisions-2026-11-30-dispositions.json`: `counts.total` 92; `byDisposition` executed 52, no-op 20, founder-gated 20; `items` has 92 entries with the same split | OK |
| Approved consequences | n/a | `reconciliation.approvedConsequences` 58 (README: "58 approved consequences") | recorded |
| Verdict | held | `verdict: "held"` | OK |
| cutoffStatus | final | `cutoff.cutoffStatus: "final"`; `cutoffUtc` 2026-12-02T09:30:00Z (recorded at 09:23:40Z, before the run), `runAtUtc` 2026-12-02T09:37:14Z, `cutoffOverrideApplied: true`, `earlyCutoffOverride: false` (override is later than `monthEndUtc` 2026-12-01T00:00:00Z), `reconciledFromProvisional: true` | OK |
| sourceSha | 817f029a8 | `sourceSnapshot.sourceSha` and `headSha` both `817f029a804f0d0f9245fc5a4707019b010bc873`; `snapshotVerified: true`; `dirtyCanonicalPaths` empty | OK |
| inventoryDigest | n/a | `1cb8e5101db74aa1f1d667516ab25227cd1dfffefe3db360d083e2f166ba74ef` (prior provisional run `5b18f860...`) | recorded |
| Prior run | n/a | one prior: provisional, `pass-provisional`, sourceSha `3bc5241b1f0a1f0d53cb43f15c0a5a4a2c8c9dcd`, 2026-11-28T08:31:15Z; `checkpoint.json` lists both runs and `latestRun` = the final one | OK |

Command and exit code:

```
cd ~/nov-wt/final-verify && PYTHONPATH="$PWD/src" python3 -m scripts.monthly_closeout validate-ledger \
  --ledger ~/nov-wt/final-head/founder/reports/november-closeout-2026-11/meta/closeout-ledger.json
-> VALID: ~/nov-wt/final-head/founder/reports/november-closeout-2026-11/meta/closeout-ledger.json
EXIT=0
```

(`~/nov-wt/final-verify` is a detached checkout of the same SHA `8c271ab57`; the ledger file is byte-identical there.)

Notes on how the held holds got their statuses: 14 holds resolved by PRs before the founder packet are recorded as observations with no approval claimed (README, "Founder rulings" row); the 20 that remain are the founder-gated items in the dispositions file (`founder-gated` = 20).

## 2. Diff `817f029a8..8c271ab57`

Command: `git diff --name-status 817f029a8 8c271ab57` and `git log --first-parent --format='%h %cI %s' 817f029a8..8c271ab57`.
Totals: 33 files changed, 14,733 insertions, 4,642 deletions. First-parent history (3 merges):

| Merge | Time (UTC+08 as committed) | What it is |
|---|---|---|
| `4fdc90a29` PR #2634 (`dev/nov-closeout-seal`, commit `4a6041b20`) | 17:53 | The seal itself: 13 files, all under `founder/reports/november-closeout-2026-11/` (+14,130 / -4,618). No registry or docs file. |
| `9aa51fcba` PR #2637 (`dev/nov-merge-main`, merge commit `88a191f13`, parents `4fdc90a29` + `5e5aad73e`) | 18:41 | Merge of `main` into the integration branch. Brings in main's single new PR, #2589. 19 files, +603 / -20. |
| `8c271ab57` PR #2638 (`dev/nov-prune-hygiene`, commit `89a2bd2ca`) | 18:45 | `scripts/lint/workflow-timeout-baseline.json`: removes the stale `og-png-regen.yml` / `regen` baseline entry (4 lines deleted). |

### Classification of all 33 files

A. The seal (PR #2634, 13 files; these are the sealed artifacts and their inputs, expected to change from the provisional state):
- `README.md`, `meta/closeout-ledger.json`, `meta/checkpoint.json`, `meta/closeout-report.md`, `meta/founder-decisions-2026-11-30-dispositions.json` (re-keyed `sourceCommit` c7fe7630c -> 817f029a8; one HOLD-055 source note updated from "not yet on the integration branch" to "via campaign PR #2632, merge 9012b5d43"), `meta/rendered-verification.md`, `meta/inputs/inputs-2026-11.json`.
- Added inputs: `meta/inputs/gh-snapshot-2026-12-02.json`, `meta/inputs/seal-receipts-2026-12-02.json`, `meta/inputs/seal-rekey-2026-12-02.json`, `meta/inputs/sweep-13d-tip-817f029a8.json`.
- Tools: `meta/tools/build-dispositions.py` (modified), `meta/tools/build-seal-inputs.py` (added).

B. Main's #2589 via PR #2637 (19 files). Content check: the 19-file diff of the merge against its first parent has the same added and removed lines as main's `cdc9c32ad..5e5aad73e` diff for those files (+603 / -20 both ways), i.e. a clean merge with no conflict resolution edits. Main's three commits: `34a76b0a7` (feat(arbor): admit the Auto Office x Sol Loop pair), `62a313969` (pre-merge review corrections), `5e5aad73e` (merge of #2589, 2026-12-01 14:15 +08). The merge base with the integration branch was `cdc9c32ad` (2026-11-28 17:16 +08).
- Arbor registry source, 12 files, under `registry/arbor/`: `edges.json` (M), `pins/t3dotgg/sol-loop/292a2a4c...json` (A), `runtime/hikari9/auto-office/5cfa2e04...json` (M), `runtime/t3dotgg/sol-loop/292a2a4c...json` (A), `sources/edge-declarations/dc13f6b5...json` (A), `sources/edge-interpretations/c1ac3c98...json` (A), `sources/edge-observations/0597b8fe...json` and `67b13b72...json` (A, A).
- Arbor projection, 4 files, under `docs/graph/arbor/`: `edges.json` (M; edge count 3 -> 5), `runtime/index.json` (M; +1 pinned subject `t3dotgg/sol-loop`), `runtime/hikari9/auto-office/5cfa2e04...json` (M), `runtime/t3dotgg/sol-loop/292a2a4c...json` (A).
- Rendered code and pages, 5 files: `docs/js/atlas-core.js` (adds `edgeEvidence()`), `docs/js/atlas-home.js`, `docs/js/atlas-dossier.js`, `docs/js/atlas-benchmarks.js`, `docs/benchmarks/index.html` (static line "0 Arbor pairs evaluated" -> "1 Arbor pair evaluated"; the JS pluralises the same way).
- Test, 1 file: `tests/atlas-pages.test.js` (+22, a new `edgeEvidence` test).
- Record, 1 file: `founder/reports/arbor-pair-sol-loop-x-auto-office-2026-12-01/HANDOFF.md` (A).

C. PR #2638 (1 file): `scripts/lint/workflow-timeout-baseline.json` (CI lint baseline, no rendered or registry effect).

### Precise answers

- Registry source records (`registry/named`, `registry/nodes`, `registry/support`) changed after the seal: **no**. `git diff --name-only 817f029a8 8c271ab57 | grep -cE '^registry/(named|nodes|support)/'` = 0. Counts of files in those trees are identical at both commits (318 / 468 md / 10).
- Other `registry/` changes: **yes, only `registry/arbor/**` (12 files, from #2589)**. Arbor is a separate store with its own pins, sources and edge records. It is not one of the 786 reviewed records and no sealed figure counts it. The seal ledger does list #2589 (as "merged into main (5e5aad73e)", report line 886) and PR #2565 (closed unmerged), so the seal already knew it existed; what changed is that the integration branch now contains it.
- Docs projections (`docs/graph`, `docs/api`, `docs/u`) changed after the seal: **`docs/graph/arbor/**` only (4 files). `docs/api/**`, `docs/u/**`, `docs/graph/{gaia.json,named/index.json,ledger/,gaia.gexf,gaia.svg}`, `docs/badges/`, `docs/og/` did not change** (`git diff --name-only` filtered on `^docs/` returns only: `docs/benchmarks/index.html`, four `docs/graph/arbor/*` paths and four `docs/js/atlas-*.js`).
- Rendered pages that changed: `docs/benchmarks/index.html` (markup) plus pages driven by the four changed scripts and the changed Arbor JSON (list in section 6).
- Effect on sealed figures: **none**. The sealed figures come from `registry/nodes`, `registry/named` and the three parity surfaces, all byte-unchanged. Proof is in section 3 and 4.
- Lead's belief confirmed? Partly. The three first-parent merges are as stated. The #2637 file list `tests/atlas-pages.test.js`, `docs/graph/arbor/runtime/index.json`, `docs/benchmarks/index.html` is a subset of the 19 files; the rest is all of #2589 as listed above. Corrected statement: "post-seal changes = the seal merge, PR #2637 (main's #2589 Arbor pair, whole), and PR #2638".

## 3. Registry recount at `8c271ab57`

Commands: `git ls-tree -r --name-only <sha> registry/<dir> | ...` at both `817f029a8` and `8c271ab57`, `find registry/<dir> -type f`, and the seal's own `scripts.monthly_closeout.coverage.build_coverage_manifest`.

| Item | At 817f029a8 | At 8c271ab57 | Ledger denominator |
|---|---|---|---|
| Generic nodes (`registry/nodes/*.json`) | 318 | 318 | `genericTotal` 318 |
| Named records (`registry/named/*/*.md`) | 468 | 468 | `namedTotal` 468 |
| Support pieces (`registry/support/`) | 10 files = `components.json` with 9 components + 9 migration records under `support/migrations/` | same | not in the 786; support pieces are unranked and out of scope of the named denominator |
| Named-index entries | 424 in buckets + 44 awaiting classification = 468 (from `rendered-verification.md`) | not recounted from the index; the regenerated index is byte-identical to tracked `docs/graph/named/index.json` | consistent |

Further details:
- `registry/named/` also holds 4 legacy `.json` files (`apify/crawlee.json`, `apache/airflow.json`, `firecrawl/mcp.json`, `ladislav-sopko/mcp-vs.json`). `scripts/monthly_closeout/coverage.py` enumerates `named_dir.glob("*/*.md")` (line 408), so they are not in the 468. They are unchanged since the seal. Whether they are meant to be outside the denominator is unknown from the files I read; it is an existing property of the sealed run, not a post-seal change.
- Re-running the seal's own code against the HEAD tree, with the sealed dispositions from `inputs/inputs-2026-11.json`, reproduced: `namedTotal` 468, `genericTotal` 318, `suiteCount` 25, `contributorCount` 75, `evidenceRowTotal` 1032, `duplicateEvidenceCount` 7, `malformedEvidenceCount` 0, `coverageComplete` true, the 786-row `records` array (equal), and the sealed `inventoryDigest` `1cb8e5101db74aa1f1d667516ab25227cd1dfffefe3db360d083e2f166ba74ef` (equal). The same `check_source_projection_parity` against HEAD (`now` = `runAtUtc`) gives `passed: True`, summary equal to the ledger's (0 mismatches; 352 / 352 / 228).
- A caution for whoever repeats this: calling `build_coverage_manifest` without `dispositions` reports 228 `stale-origin-entry` mismatches and a different digest. That is an artifact of omitting the dispositions input, not drift. It is a false alarm I first produced and then explained.

## 4. Projection parity at HEAD

### CI evidence for PR #2556 at `8c271ab57`

Source: `/tmp/nov-final/gh/pr2556-checks.txt` and `pr2556.json` (`headRefOid` = `8c271ab57eff...`, `mergeable: MERGEABLE`, `mergeStateStatus: CLEAN`, `reviewDecision` empty). I could not verify per-job run SHAs locally (no API); the rollup is the PR's current check list at that head. Job-to-workflow mapping read from `.github/workflows/`.

Checks that prove source-to-projection parity, all `pass`:
- `Schema + DAG + Integrity Checks` (3m34s, `validate.yml`, job at line 98). Its steps at HEAD: build intermediate artifacts, `verify_lockstep.py`, `gaia dev validate`, `gaia dev validate --intake`, `gaia dev arbor check --require-history` (Arbor store and projection staleness), `gaia dev docs --check` (regenerates Class P and S and fails on drift of tracked `docs/graph/*`; this is the build_docs parity gate), `gaia dev validate --meta-sync`.
- `Design-system lint guards` x2 (pull_request and push events, `docs-cohesion.yml`): includes Guard E "docs/graph regeneration" (fails on registry changes without the regenerated Class S files) and Guard D nav mounts.
- `Calibration Drift Gate` (50s), `Curation Semantic Verification` (1m39s), `check-named-skills` (3s), `PR guards (vocabulary, taxonomy, version stamp, HTML sinks, licenses)` (26s), `Verify registry/timeline mutations come from an authorized actor` (22s), `Verify branch scope matches changed files` (7s).
- `Test, Build, and Smoke Test` (34m8s, `python-package.yml`, fast tests and `gaia dev test all`), `Agent Skill Quality Gates` (21s), `Ruff Multi-Tier Lint Gate`, `Workflow Hygiene Gate` x2, `Analyze (actions|javascript-typescript|python)`, `CodeQL`, `System-wide apex cap check`, `Verify commit authors are attributed`, `Auto-merge if eligible`, `route-review`, `classify`: pass.
- Skipping (not failures): `Apex gate check (6★ promotion)`, `Quick checks for small PRs`, `route-bot-proposal`.
- I did not find a failing check in the list (24 pass lines, 3 skipping, 0 failing).

### Read-only checks I ran locally in `~/nov-wt/final-verify` (detached at `8c271ab57`)

`registry/gaia.json` and `registry/named-skills.json` (Class P, gitignored) were missing, so two of the gates could not run until they existed. I generated them with the same two scripts CI uses (`python3 scripts/assemble_gaia.py`, `python3 scripts/generateNamedIndex.py`), not with `gaia dev docs`. `git status --short` was empty afterwards (`generateNamedIndex.py` can rewrite tracked `registry/named/*.md` suite metadata; it did not). Free disk stayed above 6 GB (`df -h /`: 6.2 GiB after all runs).

| Command (cwd `~/nov-wt/final-verify`, `PYTHONPATH="$PWD/src"`) | Exit | Result |
|---|---|---|
| `python3 scripts/verify_lockstep.py` | 0 | "all version manifests are in lockstep" |
| `python3 scripts/check_trust_magnitude_consistency.py` (first try, before the index existed) | 1 | "named index not built" (precondition, not a finding) |
| `python3 scripts/validate_timelines.py` (first try) | 1 | "cannot find registry/named-skills.json" (precondition) |
| `python3 scripts/check_calibration_drift.py` (no flag) | 2 | "cannot determine the base ref; pass --base" (fail closed by design) |
| `python3 scripts/assemble_gaia.py` | 0 | "Assembled 318 skills and 504 edges" |
| `python3 scripts/generateNamedIndex.py` | 0 | wrote `registry/named-skills.json`; `cmp` shows it is byte-identical to tracked `docs/graph/named/index.json` |
| `python3 scripts/check_trust_magnitude_consistency.py` (rerun) | 0 | "424 named skills, 398 cache-validity checks, 424 generated-index checks. All Trust Magnitude surfaces agree." |
| `python3 scripts/validate_timelines.py` (rerun) | 0 | 232 owned skills across 41 trees OK; 29 batched demotes checked across 468 named, OK |
| `python3 scripts/check_calibration_drift.py --base 5e5aad73e` (PR base = main) | 0 | New drift 0; tolerated at base 4; narrowed 0; resolved since base 17; frozen 0; unevaluated 0; "PASSED" |
| `python3 scripts/check_calibration_drift.py --base 817f029a8` (the seal) | 0 | New drift 0; tolerated 4; resolved 0; "PASSED" |
| `python3 -m gaia_cli.main dev arbor check --require-history` | 0 | "Arbor check passed (99 records)" (this is the gate that sees the post-seal #2589 data) |
| `python3 -m gaia_cli.main dev validate` | 0 | redaction invariant OK (117 pre-named, 351 named, 18 pre-named contributors), timeline gates OK, TM consistency OK |
| in-process `build_coverage_manifest` + `check_source_projection_parity` (see section 3) | n/a (python3, no exit gate) | digest, 786 records and parity summary equal to the ledger |

Not run, on purpose: `python scripts/build_docs.py --check` and `gaia dev docs --check` (both regenerate files; CI's `Schema + DAG + Integrity Checks` job passing is the evidence for that gate). The full pytest suite was not run (CI's `Test, Build, and Smoke Test` passed).

## 5. Link-liveness evidence

What the seal says (all verbatim-checked in the files named):
- `CAMPAIGN.md` line 1054 ("Lead notes (same day)"): "Lead seal decisions: cutoff is a recorded instant a few minutes after the final tip's commit time; 13-D sweep re-run with github.com link probing off (carrying the 2026-11-27 link results, stated as a limitation, to avoid a bulk burst on the personal token); two capped `gh` list calls allowed for the activity refresh."
- `inputs/sweep-13d-tip-817f029a8.json`: `linkProbing`: "disabled (Lead ruling 2026-12-02: no burst to github.com)"; `livenessCarriedFrom`: file `inputs/sweep-13d-canonical.json`, `runAtUtc` 2026-11-27T15:57:00Z, 17 findings; `dimensionSource`: liveness = `carried-2026-11-27`, the other 12 dimensions = `tip-run`; generator note: `scripts/run_meta_sweep.py` at 817f029a8 in a scratch copy with `check_liveness` replaced by an empty result.
- `inputs/seal-receipts-2026-12-02.json#sweep`: run 2026-12-02T09:25:33Z to 09:25:40Z, exit 0, "liveness probing replaced by an empty result; 440 URLs not probed", "202/202 findings survived the sweep's own skeptic pass" (202 new + 17 carried = 219 total, matching `totalFindings`).
- Ledger `auditCoverage.metaSweep.receipt` and `auditCoverage.publicSurfaceVerification.limitation` repeat the limitation; `tools/build-seal-inputs.py` lines ~106 to 119 and ~415 to 417 are the code that writes it. `README.md` lists it first under "Limitations stated in the ledger and report".

Exactly what evidence was reused:
- The 17 `liveness` findings of the 2026-11-27 sweep (`inputs/sweep-13d-canonical.json`, `findings.liveness`), produced from the registry as of about 2026-11-27 (the integration branch's first-parent tip before 15:57Z was `fc3b32b55`, 2026-11-27 15:28Z; I inferred this from `git log --before`, the canonical file itself has no source SHA field). Typical finding: "Dead evidence/source URL (links.github): HTTP 404 on https://github.com/..." (for example `langgenius/frontend-code-review`, `mattpocock/ubiquitous-language`, `mattpocock/obsidian-vault`, `garrytan/cso`).
- Independent verification of those findings is dated 2026-11-27T16:09:51Z (`inputs/phase2-2-independent-verification.json`, executor "Executor #5"); for example VER-2026-11-005 cites an HTTP 404 plus the GitHub tree API for `langgenius/dify`.
- The earlier 2026-11-27 sweep reported `unprobedUrlsChecked: 0`; the seal run left 440 URLs unprobed.

What it covers and what it does not:
- Covers: the 17 URLs that were dead on 2026-11-27, i.e. it still documents known-dead links.
- Does not cover: any link that changed state (died, was fixed, moved, or was newly added) between 2026-11-27T15:57Z and the seal (2026-12-02T09:25Z, a gap of about 4 days 17.5 hours), and it does not cover any later date. A link that was alive on 11-27 and dead at the seal would be missing from the sealed liveness dimension. The seal verdict `held` is therefore not a statement of current link health.
- I checked the 17 carried findings read-only against the HEAD registry (`registry/named/<target>.md` contains the same URL): 14 of 17 still carry the exact URL at HEAD (so those findings are still current as claims about the record); 3 targets no longer exist as a named record at HEAD (`majiayu000/edge-model-compression`, `mbtiongson1/gaia-wiki-sync`, `mbtiongson1/gaia-integrity`) and `trailhq/graft` was renamed to `trailhq/trail-code` (#2615); so those carried findings are stale as written. Whether the 14 URLs are still HTTP 404 today is unknown (no probe allowed). Whether any other link broke since 11-27 is unknown.
- Consequence for the release: the sealed ledger is accurate about what it says; link liveness is the one dimension whose freshness is 11-27 and should stay labelled that way in the addendum (section 7). A bounded, rate-limited probe of a small sample from a non-personal token, or a note that the upstream-watcher/steward covers it, is the founder's call and was not done here.

## 6. Rendered surfaces

### Captured by the seal (all at preview of exactly `817f029a8`, workflow run 46850572340)

Archive `~/gaia-archive/november-closeout-2026-11/rendered-817f029a8/` (3 entries: `browser-observations.json`, `badge-focus.json`, `shots/` with 18 PNGs; `du` 2.9 MB). SHA-256 of `browser-observations.json` and two sampled PNGs matched the hashes in `meta/rendered-verification.md`. Captured 2026-12-02T09:30:06Z to 09:31:02Z, Ego Browser (live Chromium), desktop 1440x960 and mobile 390x844 with reduced motion. 16 capture records = 8 routes x 2 viewports, plus 2 badge-output PNGs per viewport:
1. `/` (home; default Yggdrasil lens: "THE WORLD TREE", "318 capabilities and 424 named skills")
2. `/about`
3. `/evidence/` ("745 NAMED-SKILL ROWS · 352 LEDGER RECORDS")
4. `/trust/leaderboard/` ("349 GRADED SKILLS")
5. `/trust/ledger/` (61 rows seen)
6. `/u/garrytan/`
7. `/u/huggingface/`
8. `/badges/?u=mattpocock&s=grill-me` (page and badge output)

Ledger `auditCoverage.publicSurfaceVerification`: `desktopCaptured` true, `mobileCaptured` true, `captureKind: "live-browser"`, receipt `meta/rendered-verification.md`. Stated limit: sampled routes, not a crawl; HTTP byte parity 14/14 at 09:29:27Z and 3/3 at 09:31:44Z. Earlier captures (not the seal): `rendered-d97750c3a/` (2026-11-28), `rendered-dfcc9ce74/` (2026-12-01, JSON only). `founder/reports/november-closeout-2026-11/phase-1-website/` holds the Phase 1 WebP set (both lenses, 1440 and 390), which is separate from the seal.

### Changed after the seal (needs a fresh look by the lead)

No sealed route was changed by a byte of its own HTML (none of `docs/index.html`, `about.html`, `evidence`, `trust`, `u/*`, `badges` changed). Three things can still change what a sealed route renders: `docs/js/atlas-core.js` is loaded by 94 HTML pages (every `/u/<handle>/`, about, evidence, trust, home), but the change is purely additive (a new `edgeEvidence()` export) so a visible change is not expected there; `docs/js/site-nav.js` loads `arbor-people.js` and `contributor-spotlight.js`, which read `graph/arbor/runtime/index.json` (now +1 subject), so Arbor-lens counts in those widgets may differ (my inference from the grep, not observed); and `/index.html` loads `atlas-home.js` and `atlas-scene.js`.

Pages that definitely differ from anything sealed, with the cause:

| Page / state | Why | Seen by the lead already? |
|---|---|---|
| `/benchmarks/` (1440 and 390) | markup and `atlas-benchmarks.js`: "1 Arbor pair evaluated" (singular), pair count from `edges.json` | Yes, `/tmp/nov-final/rendered-postseal.md` records both viewports |
| `/index.html?lens=arbor` (home, Arbor lens) | `atlas-home.js`: strip "pairs evaluated" pluralisation, `relationsObserved`/`relationsRead`, "Real records · 1 of 5 observed · rest unmeasured", relation rows now append the evidence label; data: 5 edges instead of 3, pinned subject count +1 | 390 mobile only; **1440 desktop not recorded** |
| `/named/report.html?id=hikari9/auto-office&lens=arbor` (dossier) | `atlas-dossier.js`: observation counts, governed-reading link; changed runtime JSON for auto-office | Yes, 1440 and 390 |
| `/named/report.html?id=t3dotgg/sol-loop&lens=arbor` (dossier of the new pinned subject) | new `docs/graph/arbor/runtime/t3dotgg/sol-loop/...json` | **Not recorded** |
| `/named/index.html` (named explorer, Arbor lens) | `atlas-skills.js` loads `arborRuntime` and `arborEdges` | **Not recorded** |
| `/graph/` and home 3D scene (`atlas-scene.js`, `atlas-explorer3d.js`) | both load Arbor runtime, index and edges | **Not recorded** |
| Contributor/people widgets (Arbor lens) loaded via `site-nav.js` | read `runtime/index.json` (inference, see above) | **Not recorded** |
| Sealed pages as a regression sample (`/`, `/u/garrytan/`, `/evidence/`, `/trust/*`) | load the modified `atlas-core.js` | Not recorded; low risk |

The lead's note `/tmp/nov-final/rendered-postseal.md` (served from `~/nov-wt/final-head/docs` at `http://127.0.0.1:8771`) says the pages that changed after the seal "all came from main through #2637, so it is already live in production" and records console clean on the dossier. I did not open a browser (the lead does the visual review personally); the table above lists which pages that note does not yet cover.

## 7. Recommendation: preserve the seal, record later changes separately

Do not edit `closeout-ledger.json`, `checkpoint.json`, `closeout-report.md` or the `inputs/` files. They are the sealed record: the ledger records `sourceSha` 817f029a8 and `validate-ledger` passes on them as is; `checkpoint.json` carries a `runs` list that the tool appends to only on a new closeout run, and adding a post-seal row there would claim a run that did not happen. `rendered-verification.md` is organized as one section per SHA but its top section is the seal's receipt; leave it alone too.

Put the addendum in a new file next to the README, at `founder/reports/november-closeout-2026-11/POST-SEAL-ADDENDUM-2026-12-02.md`. It is outside `meta/`, so it cannot be mistaken for a sealed artifact, and the folder is where the founder already looks. Also add one pointer line to `founder/reports/november-closeout-2026-11/README.md` under "Final seal (2 December)" ("Release changes after the seal: see POST-SEAL-ADDENDUM-2026-12-02.md; the sealed ledger is unchanged"). The README is a navigation file, not a sealed artifact (nothing in the ledger hashes it), and the seal commit already edited it. If the campaign record needs the narrative, add a short dated entry to `founder/handovers/2026-11-november-closeout/CAMPAIGN.md` that links the addendum; the founder-facing record stays there, the proof lives in `founder/reports/`.

Branch scope: the file lives under `founder/reports/**`, a `*.md` path. It can ride on `dev/november-2026-meta` before the integration to main merge (the integration branch is a workbench), or on a small `docs/` branch after; the first is better because it keeps all proof on the integration branch before the merge, as `CLAUDE.md` requires.

Content outline for the addendum (all facts here come from this report):
1. Header: sealed ledger identity (commit 817f029a8, `cutoffStatus: final`, `verdict: held`, `runAtUtc` 09:37:14Z, `inventoryDigest` 1cb8e510...), seal commit `4a6041b20` merged as #2634 (`4fdc90a29`), and the statement "sealed artifacts are unchanged by this addendum".
2. Post-seal change list: the three first-parent merges (#2634, #2637, #2638) with SHAs and times, the 33-file diff classification, and what main brought in (#2589, its three commits, the 19 files).
3. Effect on sealed figures: none; show the 0-file `registry/named|nodes|support` diff, unchanged parity surfaces, and the recomputation that reproduced digest, 786 records and parity summary.
4. Gates at HEAD: the PR #2556 check list at 8c271ab57 (which checks prove parity), plus the local read-only commands and exit codes from section 4.
5. Rendered surfaces: seal captures (archive path and hashes), post-seal pages and who looked at them (the lead's note, archived to `~/gaia-archive/november-closeout-2026-11/rendered-8c271ab57/` if captures exist), and any not looked at.
6. Open limitations carried forward, unchanged from the seal: link liveness dimension is 2026-11-27 (with the 14-of-17 still-current and 3 stale check), GitHub activity snapshot ended 09:27:44Z, hosted upstream census not re-run, sampled preview only.
7. Founder-gated items: the 20 holds are still held at HEAD (no change); the two contested challengers still carry no penalty; #1957 close is a founder action per README.
8. Release record cross-reference: version the release will carry and where `gaia-release` and `gaia-post` outputs are recorded (those facts are not in this lane).

## What I did not or could not verify

- Per-job CI run SHAs: no API; I rely on `pr2556.json` `headRefOid` and the pre-collected checks file.
- `gaia dev docs --check` / `build_docs.py --check` on HEAD: not run (mutating); CI's `Schema + DAG + Integrity Checks` job is the evidence.
- Live state of any link and the 14 carried 404s: not probed by instruction.
- The browser rendering of any page: not opened; the lead owns visual review.
- The exact registry commit the 2026-11-27T15:57Z sweep ran against: the canonical file has no SHA; `fc3b32b55` is my inference from the timestamp.
- Whether `registry/named/*.json` (4 legacy files) should be in the named denominator: unknown, not a post-seal change.
- The cost-analysis JSON logs mentioned in the user's relay were not part of this lane; I did not touch `/tmp/nov-final/cost` or any other lane's files, and I deleted only the scratch outputs I created.
