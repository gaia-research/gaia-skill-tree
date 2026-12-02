# Fix review, round 1: cli/dec02-review-consistency

- Reviewed head: e26cc47205763583938dea0d78cd6620c40d83a3 (base 8c271ab57, 5 commits)
- Reviewer: independent; did not edit or commit in ~/nov-wt/fix-consistency (worktree still clean after review)
- Scratch: /tmp/nov-final/rvfix-consistency (cmp.py, f1.py, chk.py, base.json, new.json); pytest basetemps deleted

## Verdict: pass-with-nits

All six original findings are closed. Origin holders, levels, TM, grades and the frozen set are
unchanged on the real registry. The alias map gains exactly the five intended ids. One latent
should-fix remains: the generator now uses the larger frozen set but the TM consistency checker
does not (outside the author's write scope, so the lead decides). Two nits.

## Original findings

| id | status | evidence |
|---|---|---|
| S1-F1 | closed | Reviewer's synthetic repro (acme/part: lineage, no suiteRef, manifest-only): base `computeTrustMagnitude(part, origin._trustMap(pool))` = 169.2, componentSuiteRef None; fix = 49.9, componentSuiteRef acme/kit, the same as the MergedSkillMap engine. `carryManifests` keeps `suiteManifests` through `_trustMap`, `contenderPool` and `holdsBucketOrigin`. Real registry: 0 TM differences between the Origin path and the real map (base and fix), so 0 records were affected. |
| S1-F2 | closed (scope of the finding's list) | `registryFrozenIds` / `manifestCustodyEdges` are now used in namedFrozenIds (preflight), origin._frozenIn (via pool.custodyEdges), generateNamedIndex (sync protection + frozen_ids_for), trustRestamp, generateLeaderboardData, run_meta_sweep and calibrate's two batch paths. Real registry: 28 frozen ids without the edges and 28 with them, identical set. The edge loader is a superset of nestedSuite.custodyEdges and supportCmd's loader. See R1 for the consumers left on plain frozenIds. |
| S3-F1 | closed | The alias map goes from 64 to 69 entries. Added only: karpathy/autoresearch-universal, firecrawl/{academic-literature-retrieval, web-search-integration, browser-interaction-integration, web-scrape-integration}. Every one of the 69 targets is a live index id, no old id is live, there are no chains, and reusedIds is unchanged. Matches are anchored; a note counts only when its target is the record's own or former id. expansions.json has no keys that are aliases (renamedExpansionKeys = []). |
| s7-F3 | closed | release.yml test-python timeout changed from 10 to 45, nothing else changed. check_workflow_hygiene.py: PASSED, exit 0, 0 new, 0 growth. |
| Steward F3 | closed | verify_latest_sample now returns the validated headSha from the same `gh run list` call. build_document uses it, and a missing sha still falls back to _run_head_sha. The unpinned path is unchanged. The byte-identical refetch test still passes, and the new test asserts 0 per-run API calls. |
| S1-F3 | closed | META 6.1: only the support sentence was reworded, and the founder-ruling citation is kept. CLAUDE.md: `support migrate, support add, support rm` added to the Verifier list. No other hunks in either file. |

## Projection and artifact check

- The only committed generated file is docs/graph/named/index.json (+5 alias lines).
- Regenerated the named index in a scratch copy (generateNamedIndex.py --out). The only differences from the committed index are 2 challengeReviews fields, because the scratch copy has no challenge inputs. Origin, levels, TM and grades are identical.
- `scripts/build_docs.py --check` on a full scratch copy of the head: exit 0, "Documentation is up to date". The only diff lines are in the warn-only sets docs/api/v1/trending/* and docs/okf/*.
- Nothing was committed under og, badges, okf, trending, layouts_3d or registry/named or registry/nodes, and there are no timestamp-only changes.

## Tests

- Targeted run in the fix worktree: 24 files (origin, frozen, aliases/rename, rekey, workflow history, workflow hygiene, support, lineage, nested suite, restamp, meta-sweep, TM consistency frozen). Result: 695 passed.
- Fail-before check: I ran the new tests against the base source and docs in a scratch tree. All failed:
  - the 5 tests in test_origin_manifest_custody, run through a stub for the missing import. The S1-F1 test fails on `registryOrigins(pool) == expected`, and the F2 tests fail on the frozen-set assertions.
  - the 2 alias tests
  - the release timeout test
  - the head-sha reuse test
  - the CLAUDE.md verbs test
  - the META forbidden-phrase test

## New findings

R1 should-fix (latent; outside the author's write scope, lead decides):
- What: the generator and its CI checker now disagree on the frozen set.
  - generateNamedIndex now publishes the lock for a skill that is frozen only through a manifest edge.
  - scripts/check_trust_magnitude_consistency.py (lines 211 and 297) still calls plain frozenIds, so it treats that skill as live and demands a live stamp and hash.
- Demonstrated in /tmp/nov-final/rvfix-consistency/chk.py: `findViolations` on a manifest-frozen m/leaf with an index that publishes its lock reports 2 hard violations.
- Before the fix the generator and checker agreed, both using plain frozenIds. 0 records are affected at this head.
- Same plain-frozenIds gap: freeze.py `_pf_not_already_frozen` / `_pf_suite_closure_has_locks` would let `gaia dev freeze` write onto a skill that is already frozen through a manifest edge, and trust_appraise.py:294 has the same gap.
- Fix: switch those callers to `registryFrozenIds(..., registryPath)`.

N1 nit: there are now three manifest edge loaders: frozen.manifestCustodyEdges, the inline loop in supportCmd and nestedSuite.custodyEdges. supportCmd's loop is the same as manifestCustodyEdges except that it also tracks parents. Consolidate them later.

N2 nit: the registryFrozenIds docstring says "the one frozen set for every consumer that reads a registry", which is not yet true (see R1).

## Repo rules

- Scope: every changed file is in the allowed scope. calibrate.py is a calibrate consumer that S1-F2 names. No install.py, support.py or share.py changes.
- New names are camelCase; reused names in workflowhistory are the existing ones.
- Both trailer lines are present on all 5 commits.
- No skill files were touched, so no mirror check was needed.
