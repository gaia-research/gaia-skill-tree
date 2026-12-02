# Fix review, round 2: cli/dec02-review-consistency

- Reviewed head: 8bc39c1b174153d94af91a4d2d5432bf6f8ccd15 (base 8c271ab57; round 1 reviewed e26cc4720, one new commit 8bc39c1b1)
- Reviewer: independent; read-only in ~/nov-wt/fix-consistency (worktree clean, HEAD unchanged after review)
- Scratch: /tmp/nov-final/rvfix-consistency/r2/chk2.py (R1 repro); pre-fix scratch tree and pytest basetemps deleted

## Verdict: pass-with-nits

R1 is closed. The new commit touches only the 4 consumers R1 named, plus a docstring and one test file. On the real registry:
- the frozen set is unchanged: 28 ids without the manifest edges and 28 with them, the same set
- the real TM consistency gate passes
- no generated artifacts changed in the new commit

## Earlier round-1 findings

| id | status | evidence |
|---|---|---|
| R1 | closed | These callers now use `registryFrozenIds(..., registryPath)`: `_validateStamps` and `findViolations` (`main` passes `REPO_ROOT`), `freeze._pf_not_already_frozen` and `_pf_suite_closure_has_locks` (passed `args.registry`, the same root `named_skills_dir` uses), and trust_appraise (`REPO_ROOT`, matching its loader). Re-ran the R1 repro (chk2.py, manifest-only m/leaf): with registryPath, findViolations returns [] (cache 0, index 2). Without it, there are still 2 violations, which shows the edge is load-bearing. The freeze preflight raises DevPreflightError. Real gate output: 424 named, 398 cache checks, 424 index checks, "All Trust Magnitude surfaces agree". |
| N1 | not closed (nit, deferred) | There are still 3 edge loaders. nestedSuite.custodyEdges keys by manifest id. manifestCustodyEdges also keys by file path; at this head that adds the extra key firecrawl/firecrawl, because the manifest's id and capstone are firecrawl/firecrawl-skills. So nestedSuite's set is a subset. 0 records are affected (28 = 28). The new commit did not touch it, and it is outside scope. |
| N2 | partly closed | The docstring now names the consumers, and every call site for those consumers is converted. The only remaining plain `frozenIds` callers pass their own edges: origin passes `pool.custodyEdges`, generateNamedIndex passes `manifestCustodyEdges`, and nestedSuite and supportCmd use their own loaders. The words "the one frozen set for every consumer" are still slightly too broad because of nestedSuite and supportCmd (see N1). sensors.py:2093 also has a stale comment, "built on gaia_cli.frozen.frozenIds", but its code goes through namedFrozenIds, so it is correct. |

## Original findings (re-checked at the new head)

- S1-F1: closed. Round-1 evidence stands; the new commit does not touch origin.py.
- S1-F2: closed. The frozen set is a superset (equal at this head), and the R1 consumers are now included.
- S3-F1: closed. The new commit does not touch aliases. The alias tests pass.
- s7-F3: closed. The workflow hygiene tests pass.
- Steward F3: closed. The workflow history tests pass.
- S1-F3: closed. The new commit does not touch the META.md or CLAUDE.md hunks.

## Tests

- Targeted run in the fix worktree (PYTHONDONTWRITEBYTECODE, no cache provider): 30 files, 1038 passed. The files cover:
  - frozen, the frozen manifest consumers, origin (5 files), the named index origin and the meta-sweep origin cluster
  - rename fidelity, rekey, dev rename
  - support (3 files)
  - trust_appraise, the TM consistency frozen test, TM lineage, restamp (3 files)
  - workflow hygiene, nested suite (2 files), lineage, upstream verbs and approve workflow
  - steward workflow history, no-history and calibration route
- Fail-before check: copied the e26cc4720 src and scripts into a scratch tree and patched in signature-only shims that accept and ignore registryPath. Then ran tests/test_frozen_manifest_consumers.py:
  - 5 of 6 tests fail on behaviour: gate violations, the missing-hash InputError, freeze DID NOT RAISE, an empty inherited closure, and trust_appraise frozen=None.
  - The 6th test checks the registryFrozenIds helper from an earlier commit, so it is expected to pass there.

## Scope and repo rules

- The new commit changes scripts/check_trust_magnitude_consistency.py, scripts/trust_appraise.py, src/gaia_cli/commands/dev/freeze.py, src/gaia_cli/frozen.py (docstring only) and the new test file.
- These files are outside the original write scope, but they are exactly the R1 sites that the lead was asked to decide on. Nothing else changed.
- There is a behaviour change, and it is intended: `gaia dev freeze` on a suite now counts manifest-listed members in the inherited closure and requires their locks. This is the same rule that generateNamedIndex's requireFrozenLocks enforces at build time, so freeze now refuses up front a state the build would refuse later.
- New names are camelCase (`registryPath`, `manifestRegistry`). Existing `_pf_*` names are kept.
- Both trailer lines are present. No skill files were touched, and no generated or noise artifacts were committed.
