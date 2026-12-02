# November 2026 closeout: post-seal addendum (2 December 2026)

This file records what changed on the integration branch after the monthly ledger was sealed, what was checked at the final head, and what is still limited. It sits next to the README on purpose, outside `meta/`, so it cannot be mistaken for a sealed artifact.

**The sealed ledger, checkpoint, report and inputs are not touched by this addendum.** `meta/closeout-ledger.json`, `meta/checkpoint.json`, `meta/closeout-report.md`, `meta/rendered-verification.md` and everything under `meta/inputs/` stay exactly as the seal wrote them. `checkpoint.json` lists only closeout runs; no post-seal row was added because no new run happened.

## 1. What was sealed

| Field | Value |
|---|---|
| Source commit | `817f029a804f0d0f9245fc5a4707019b010bc873` (committed 2026-12-02T09:23:15Z), an ancestor of the final head |
| Seal merge | PR #2634 (`dev/nov-closeout-seal`, commit `4a6041b20`), first-parent merge `4fdc90a29` |
| Status | `cutoffStatus: final`, cutoff `2026-12-02T09:30:00Z` (recorded at 09:23:40Z, before the run), run `2026-12-02T09:37:14Z` |
| Verdict | `held`: 20 founder-gated items are intentionally held for the founder (see section 7) |
| Inventory digest | `1cb8e5101db74aa1f1d667516ab25227cd1dfffefe3db360d083e2f166ba74ef` |
| Coverage | 468 of 468 named records and 318 of 318 generic records reviewed, 0 missing, 0 malformed evidence |
| Dispositions | 725 `reviewed-no-change`, 61 `proposed-change` |
| Verifications | 110 independent finding verifications: 102 verified, 8 refuted |
| Parity | 0 mismatches over 352 leaderboard rows, 352 Trust Ledger rows and 228 Origin standings |
| `validate-ledger` | `VALID`, exit 0 |

The final head examined here is `8c271ab57eff599dae4450990faa506c87bc1ef6` (`dev/november-2026-meta`, the head of PR #2556). `origin/main` is `5e5aad73e` and is an ancestor of the head, so `main` carries nothing the head lacks; the head is 563 commits ahead of `main`.

## 2. Changes after the seal

`git diff 817f029a8 8c271ab57` touches 33 files (+14,733 and -4,642 lines). `git log --first-parent 817f029a8..8c271ab57` is exactly three merges:

| Merge | What it is |
|---|---|
| `4fdc90a29`, PR #2634 | The seal itself: 13 files, all under `founder/reports/november-closeout-2026-11/`. No registry or docs file. |
| `9aa51fcba`, PR #2637 (`dev/nov-merge-main`, merge commit `88a191f13`, parents `4fdc90a29` and `5e5aad73e`) | Merge of `main` into the integration branch. It brings in one pull request from `main`, #2589 (the Arbor pair `t3dotgg/sol-loop` x `hikari9/auto-office`), 19 files, +603 and -20. A clean merge: the 19-file diff has the same added and removed lines as `main`'s own `cdc9c32ad..5e5aad73e` diff for those files. |
| `8c271ab57`, PR #2638 (`dev/nov-prune-hygiene`, commit `89a2bd2ca`) | `scripts/lint/workflow-timeout-baseline.json`: removes one stale `og-png-regen.yml` baseline entry (4 lines deleted). A CI lint baseline, no rendered or registry effect. |

The 19 files from #2589 (main's three commits `34a76b0a7`, `62a313969`, `5e5aad73e`):

- Arbor registry source, 8 files under `registry/arbor/` (`edges.json`; a new pin, runtime record, edge declaration, edge interpretation and two edge observations for `t3dotgg/sol-loop`; one modified runtime record for `hikari9/auto-office`).
- Arbor projection, 4 files under `docs/graph/arbor/` (`edges.json`, edge count 3 to 5; `runtime/index.json`, one more pinned subject; two runtime records).
- Five rendered files: `docs/js/atlas-core.js` (adds an `edgeEvidence()` export), `atlas-home.js`, `atlas-dossier.js`, `atlas-benchmarks.js` and `docs/benchmarks/index.html` (the static line "0 Arbor pairs evaluated" became "1 Arbor pair evaluated").
- One test (`tests/atlas-pages.test.js`, a new `edgeEvidence` test) and one record (`founder/reports/arbor-pair-sol-loop-x-auto-office-2026-12-01/HANDOFF.md`).

The seal already knew about #2589: the ledger lists it as merged into `main`. What changed is that the integration branch now contains it.

## 3. Effect on the sealed figures: none

- **Registry source records did not change.** `git diff --name-only 817f029a8 8c271ab57` matches no file under `registry/named`, `registry/nodes` or `registry/support` (0 files). The file counts are identical at both commits: 318 generic nodes, 468 named records (`.md`), and the support store (`components.json` with 9 components plus 9 migration records).
- **The only data difference is the Arbor projection** (`docs/graph/arbor/**` and `registry/arbor/**`). Arbor is a separate store with its own pins, sources and edges. It is not one of the 786 reviewed records and no sealed figure counts it.
- **The parity surfaces are byte-unchanged:** `docs/graph/ledger/data.json`, `docs/api/v1/leaderboard.json`, `docs/graph/named/index.json`, and all of `docs/api`, `docs/u`, `docs/badges` and `docs/og`.
- **Recomputation.** The seal's own coverage and parity code was re-run against the head tree with the sealed dispositions (`meta/inputs/inputs-2026-11.json`). It reproduced `namedTotal` 468, `genericTotal` 318, `suiteCount` 25, `contributorCount` 75, `evidenceRowTotal` 1,032, `duplicateEvidenceCount` 7, `malformedEvidenceCount` 0, the 786-row `records` array and the sealed inventory digest exactly. The parity check at the head, with `now` set to the seal's run time, gives `passed: True` and the same summary (0 mismatches; 352, 352 and 228). Caution for anyone repeating it: calling `build_coverage_manifest` without the `dispositions` input reports 228 `stale-origin-entry` mismatches and a different digest. That is an artifact of omitting the input, not drift.
- `registry/named/` also holds 4 legacy `.json` files (`apify/crawlee.json`, `apache/airflow.json`, `firecrawl/mcp.json`, `ladislav-sopko/mcp-vs.json`) that the seal's coverage code does not enumerate (it reads `*/*.md`). They are unchanged since the seal; whether they belong in the named denominator is not settled by the files read.

## 4. Gates at the final head

### CI on PR #2556 at `8c271ab57`

From the PR's check list at that head (`headRefOid` `8c271ab57eff599dae4450990faa506c87bc1ef6`, `mergeable: MERGEABLE`, `mergeStateStatus: CLEAN`): 24 checks pass, 3 are skipping (`Apex gate check (6★ promotion)`, `Quick checks for small PRs`, `route-bot-proposal`), 0 fail. Per-job run SHAs were not checked (no GitHub API was used); the claim rests on the PR's `headRefOid` and the check list. The checks that prove source-to-projection parity:

- `Schema + DAG + Integrity Checks` (`validate.yml`): builds the intermediate artifacts, then `verify_lockstep.py`, `gaia dev validate`, `gaia dev validate --intake`, `gaia dev arbor check --require-history`, `gaia dev docs --check` (regenerates Class P and Class S and fails on drift of the tracked `docs/graph/*`), and `gaia dev validate --meta-sync`.
- `Design-system lint guards` (twice, for the pull request and push events; `docs-cohesion.yml`), including Guard E (docs/graph regeneration) and Guard D (nav mounts).
- Also passing: `Calibration Drift Gate`, `Curation Semantic Verification`, `check-named-skills`, `PR guards (vocabulary, taxonomy, version stamp, HTML sinks, licenses)`, `Verify registry/timeline mutations come from an authorized actor`, `Verify branch scope matches changed files`, `Test, Build, and Smoke Test` (`python-package.yml`), `Agent Skill Quality Gates`, `Ruff Multi-Tier Lint Gate`, `Workflow Hygiene Gate` (twice), `Analyze` (actions, javascript-typescript, python), `CodeQL`, `System-wide apex cap check`, `Verify commit authors are attributed`, `Auto-merge if eligible`, `route-review` and `classify`.

### Local read-only checks

Run by the seal lane in `~/nov-wt/final-verify`, a detached checkout of `8c271ab57`, with `PYTHONPATH="$PWD/src"`. The two gitignored Class P files (`registry/gaia.json`, `registry/named-skills.json`) were generated with the two scripts CI uses (`assemble_gaia.py`, `generateNamedIndex.py`), not with `gaia dev docs`; `git status --short` stayed empty. `python scripts/build_docs.py --check` and `gaia dev docs --check` were not run (both regenerate files); the CI job above is the evidence for that gate. The full test suite was not run locally; CI's `Test, Build, and Smoke Test` passed.

| Command | Exit | Result |
|---|---|---|
| `python3 scripts/verify_lockstep.py` | 0 | "all version manifests are in lockstep" |
| `python3 scripts/check_trust_magnitude_consistency.py` (before the index existed) | 1 | "named index not built" (a precondition, not a finding) |
| `python3 scripts/validate_timelines.py` (before the index existed) | 1 | "cannot find registry/named-skills.json" (a precondition) |
| `python3 scripts/check_calibration_drift.py` (no flag) | 2 | "cannot determine the base ref; pass --base" (fails closed by design) |
| `python3 scripts/assemble_gaia.py` | 0 | "Assembled 318 skills and 504 edges" |
| `python3 scripts/generateNamedIndex.py` | 0 | wrote `registry/named-skills.json`; byte-identical to the tracked `docs/graph/named/index.json` |
| `python3 scripts/check_trust_magnitude_consistency.py` (rerun) | 0 | "424 named skills, 398 cache-validity checks, 424 generated-index checks. All Trust Magnitude surfaces agree." |
| `python3 scripts/validate_timelines.py` (rerun) | 0 | 232 owned skills across 41 trees OK; 29 batched demotes checked across 468 named, OK |
| `python3 scripts/check_calibration_drift.py --base 5e5aad73e` (the PR base, `main`) | 0 | new drift 0; tolerated at base 4; narrowed 0; resolved since base 17; frozen 0; unevaluated 0; PASSED |
| `python3 scripts/check_calibration_drift.py --base 817f029a8` (the seal) | 0 | new drift 0; tolerated 4; resolved 0; PASSED |
| `python3 -m gaia_cli.main dev arbor check --require-history` | 0 | "Arbor check passed (99 records)" (the gate that sees the post-seal #2589 data) |
| `python3 -m gaia_cli.main dev validate` | 0 | redaction invariant OK (117 pre-named, 351 named, 18 pre-named contributors), timeline gates OK, Trust Magnitude consistency OK |
| `python3 -m scripts.monthly_closeout validate-ledger --ledger <final-head>/founder/reports/november-closeout-2026-11/meta/closeout-ledger.json` | 0 | `VALID` |

## 5. Rendered surfaces

**Captured by the seal** (preview of exactly `817f029a8`, workflow run 46850572340; archive `~/gaia-archive/november-closeout-2026-11/rendered-817f029a8/`, not committed; file hashes are in `meta/rendered-verification.md`): 8 routes at desktop 1440x960 and mobile 390x844 with reduced motion, captured 2026-12-02T09:30:06Z to 09:31:02Z in a live browser: `/`, `/about`, `/evidence/`, `/trust/leaderboard/`, `/trust/ledger/`, `/u/garrytan/`, `/u/huggingface/` and `/badges/?u=mattpocock&s=grill-me` (page and badge output). HTTP byte parity was 14 of 14 at 09:29:27Z and 3 of 3 on recheck at 09:31:44Z. These are sampled routes, not a crawl.

**Changed after the seal.** No sealed route changed a byte of its own HTML (none of `docs/index.html`, `about.html`, `evidence`, `trust`, `u/*` or `badges` changed). `docs/js/atlas-core.js`, which 94 pages load, changed additively (a new `edgeEvidence()` export), so no visible change on those pages is expected.

**The Lead's own rendered check** (2026-12-02, in a live browser using Chrome DevTools, served from a clean checkout of `8c271ab57` at `http://127.0.0.1:8771`; scope: the pages whose scripts or markup changed after the seal, all of which came from `main` through #2637 and are therefore already live in production):

| Page | Viewport | Result |
|---|---|---|
| `/benchmarks/` | 1440x900 | Renders. "1 benchmark-result rows · 0 Hell-Heaven stamps issued · 1 Arbor pair evaluated". |
| `/benchmarks/` | 390x844 mobile | Renders, no horizontal overflow (document width 390). |
| `/index.html?lens=arbor` | 390x844 mobile | Declared relations: "There are 5 on record. 1 has been observed and read under governance."; tag "Real records · 1 of 5 observed · rest unmeasured". No overflow. |
| `/named/report.html?id=hikari9/auto-office&lens=arbor` | 1440x900 | Dossier renders. Relations head "1 of 2 observed · rest unmeasured"; the observed pair shows "claim · inconclusive · 2 observations · governed reading · never grants a stamp". |
| same | 390x844 mobile | Renders, no overflow; the "Read the governed interpretation record" link is present. |

Console: no errors or warnings on the dossier page. The interpretation link targets `registry/arbor/sources/edge-interpretations/c1ac3c98…2836.json` on `main`; the file exists at `8c271ab57`, so the link resolves after the merge (it already resolves today because #2589 is on `main`).

**Not looked at after the seal** (changed inputs, no capture or recorded look): the home page in the Arbor lens at 1440 wide (only 390 mobile was checked); the dossier of the new pinned subject `t3dotgg/sol-loop` (`/named/report.html?id=t3dotgg/sol-loop&lens=arbor`); the named explorer in the Arbor lens (`/named/index.html`); the Tree Explorer and the home 3D scene, which both load the Arbor runtime, index and edges; the contributor and people widgets loaded by `site-nav.js`, which read `graph/arbor/runtime/index.json` (one more pinned subject; this is inferred from the source, not observed); and the sealed pages as a regression sample for the changed `atlas-core.js`. Also, pages whose inputs did not change were not re-checked; their captures are the sealed set. No capture archive exists for `8c271ab57` (the archive has `rendered-817f029a8`, `rendered-d97750c3a` and `rendered-dfcc9ce74` only); the Lead's table above is the record.

## 6. Limitations carried forward unchanged from the seal

- **Link liveness.** The 13-dimension sweep at the tip ran with link probing switched off, by Lead ruling on 2026-12-02 (no burst of calls to github.com). The liveness dimension therefore carries the result of the sweep run at **2026-11-27T15:57Z**: **17 findings**, all "dead evidence or source URL (HTTP 404)". It was **not re-probed at the seal**, so the liveness evidence is about four days and 17 hours older than the seal run, and **current liveness is unknown**. A link that was alive on 27 November and dead at the seal would be missing from the sealed liveness dimension, and a link that was dead then and has since been fixed would still be listed. The other 12 dimensions ran at `817f029a8`. The verdict `held` is not a statement of current link health.
  - Re-checked against the head records without any network call (substring match on the URL, not a liveness probe): 14 of the 17 URLs are still present in the head records: 13 under the same id and 1 under `trailhq/trail-code`, which was renamed from `trailhq/graft`. The other 3 targets were removed (`majiayu000/edge-model-compression`, `mbtiongson1/gaia-wiki-sync`, `mbtiongson1/gaia-integrity`), so those 3 carried findings are stale as written. For the 13 under the same id the head record still contains the same URL (for `huggingface/huggingface-llm-trainer`, HOLD-055 removed it from `links.github`, so it now appears only in the record's other text). Whether any of those URLs still returns 404 is unknown.
- **GitHub activity snapshot.** Pull request and issue state in the seal inputs comes from two capped list calls at 09:27:44Z (200 PRs from #2358, 200 issues from #2019). Anything opened or closed after that moment is not in it. A `git fetch` at 09:34:32Z found no commit after the tip on any branch.
- **Hosted upstream census** was not re-run. The upstream source was re-checked from the issue snapshot and local git only.
- **Preview verification is sampled:** 14 files plus 3 rechecks over 8 routes at two widths, not every route, card or asset. The preview's `/about` redirect differs from production.
- **Sweep tooling gap.** The missing-link branch of `scripts/run_meta_sweep.py` ignores the suite exemption. At the seal it raised three star-bar findings (`firecrawl/firecrawl-skills`, `garrytan/gbrain`, `open-gsd/get-shit-done`), each refuted by an independent read-only check because each is a suite capstone whose components all carry `blob/` links. Issue #2635.
- **`gaia dev docs --check` and the full test suite** were not run locally for this addendum; CI's results at the head are cited in section 4.

## 7. Founder-gated items and open facts at the final head

- **The 20 holds are unchanged and still held.** Nothing in #2634, #2637 or #2638 touches them: DEF-3; HOLD-039, 042, 045 and 069 to 077 (twelve L4 reviews); HOLD-066; HOLD-068; HOLD-078, 080, 081; HOLD-083; HOLD-084. The ledger records all 20 as `held`, `autoApplied: false`, `canonicalPenaltyApplied: false`. Each is described in `EPIC2527_CLOSEOUT_2026-12-02.md` (in `founder/handovers/archive/`).
- **The two contested challengers** (`garrytan/gbrain` and `addy-osmani`, stage `candidate-lead`, disposition `contested-no-penalty`, `canonicalPenaltyApplied: false`, `verified: false`) still carry no penalty. They are Steward upstream-shift leads, not admitted Trust Challenges.
- **#1957 is open and not executed.** The founder's 2026-12-02 answer keeps rule A1 and closes it through the issue-hygiene playbook; that route cannot run because `issueHygiene.writesEnabled` is false in `founder/steward/POLICY.yaml` and #1957 is Class B. Closing it is a founder action.
- **Release.** On 2026-12-02 the founder approved the design gate and pre-stamped the merge of PR #2556 once the closeout phases finish; the release is the major 10.0.0 ruled on 2026-11-28. The fixes that landed after the seal on review findings (#2639 to #2643) touch no sealed figure: no registry source record changes, and the alias map grows from 64 to 69 entries because every earlier id change is now published.

## 8. Release cross-reference

Version 10.0.0. The merge commit, the release PR, the tag, PyPI and the production checks are recorded after the merge in the Phase D section of `founder/handovers/archive/EPIC2527_CLOSEOUT_2026-12-02.md`. The Meta report was published through `scripts/add_post.py report` (#2639).

## Sources

`founder/reports/november-closeout-2026-11/README.md`, `meta/closeout-ledger.json`, `meta/checkpoint.json`, `meta/closeout-report.md`, `meta/rendered-verification.md`, `meta/inputs/seal-receipts-2026-12-02.json`, `meta/inputs/sweep-13d-tip-817f029a8.json`, `meta/inputs/sweep-13d-canonical.json`, `meta/inputs/gh-snapshot-2026-12-02.json`; git history at `817f029a8` and `8c271ab57`; the PR #2556 check list at the head.
