# Five-rule audit remediation: gaia-skill-tree lane (2026-12-06)

Refs #2668 (umbrella). Branch `ccr-3de282f5-mnhd9g`, draft PR. Independent review:
round 1 requested changes (one blocking finding on F2); see "Review round 1 response"
below.

This lane fixes three audit findings with small changes to existing files. Each fix
comes with a check that fails without it. It does not change registry data, run
`gaia dev docs`, or touch `docs/`.

## Findings addressed

| ID | Finding | Fix | Check |
|---|---|---|---|
| F1 | A suite root's `links.github` can point at something other than SKILL.md, and `gaia skills install` then reports the whole suite as failed. This was fixed by hand twice (4c4e8e32, 4e78f81a) with no check. | `scripts/validate.py` now checks `links.github` on any named skill with `suiteComponents`, next to the existing SKILL.md casing check. A blob link to a file other than SKILL.md is an error. A bare repository root is a warning. A commented baseline turns the four existing offenders into warnings. | `tests/test_validate_suite_root_links.py` (new, fast tier) |
| F2 | `publish-pypi.yml` had no test gate and published from any ref. v9.5.0 reached PyPI even though release.yml's Python Tests failed, and dispatches from `main` published too. | Adds a `test` job that mirrors release.yml's `test-python`. `publish` now has `needs: [test]` and `if: startsWith(github.ref, 'refs/tags/v')`. The first step of `test` fails loudly on a ref that is not a tag. The legacy tag-push trigger is kept. CONTEXT.md § Release Channels is updated to match. | `tests/test_publish_pypi_workflow.py` (new, fast tier) |
| F4 | prmaintenance transport tests failed when `SSL_CERT_FILE` was inherited from the environment, as on proxied dev and agent machines. | Each affected test now removes the inherited trust variables with `monkeypatch.delenv(..., raising=False)`. `executor.py` and its refusal of inherited overrides are unchanged. | The affected tests themselves |

## Implementation

- **F1.** `scripts/validate.py` gains `knownSuiteRootFileLinks` and `suiteRootLinkFinding()`, plus about 20 lines in the `validate_named_skills` loop.
  - The error message names the skill and suggests `gaia dev update-named <id> --github-link ""`.
  - Lowercase `skill.md` is left to the existing casing check, so it is not reported twice.
  - The baseline holds exactly the four live records the brief's decisions name: `addy-osmani/agent-skills`, `disler/agent-fusion`, `ruvnet/agentdb` and `t3dotgg/tstack`. The comment says to remove each entry in the founder-approved data-fix PR and never to add new IDs.
  - Bare roots print the existing `⚠  [WARN]` line format. An offline check cannot tell whether the repo root has a SKILL.md.
- **F2.** Changes in `.github/workflows/publish-pypi.yml`:
  - The header comment now documents the gates.
  - New `test` job: `contents: read`, a full-history checkout (`fetch-depth: 0`), Python 3.12, `pip install -e ".[dev]"`, a Class P build (`assemble_gaia.py`, `generateNamedIndex.py`), then `python -m pytest tests/`, timeout 45 minutes. release.yml's `test-python` gets the same checkout depth and Class P step, so the two jobs stay mirrored (both added in review round 1).
  - `publish`: `needs: [test]`, plus a job-level tag guard. With no status function in the guard, GitHub keeps the implicit `success()` check on `needs`.
  - `sync-artifacts.yml` already dispatches with `--ref "v${GAIA_VERSION}"`, so the automated Production path still passes the guard. A test pins that line.
- **F4.** `tests/steward/prmaintenance/test_executor.py::test_https_mutation_transport_never_retries_or_follows_redirects`, as in the brief. Running the whole directory with the variable inherited exposed two more tests with the same cause in `test_r19_review_regressions.py`, so both got the same one-line fix:
  - `test_ssl_trust_overrides_are_refused_like_git_overrides[SSL_CERT_DIR]`: an inherited `SSL_CERT_FILE` made the "no override, constructs fine" step raise. The test still sets the override it is testing and still asserts it is refused, both when the transport is built and when a request is made.
  - `test_invalid_route_is_reported_as_not_sent`.

## Validation evidence

This environment exports `SSL_CERT_FILE=/root/.ccr/ca-bundle.crt`, so every prmaintenance run below inherited it. Python 3.13, pytest 9.2.

- **F1 reproduction.** In a scratch clone with Class P artifacts built (`python scripts/assemble_gaia.py && python scripts/generateNamedIndex.py`), I ran `HOME=$T GAIA_HOME=$T/.gaia python -m gaia_cli skills install t3dotgg/tstack --install-location global`. It exited 1: `Error: no SKILL.md at .../t3dotgg/tstack@11e37a74d0a6/.` and `Suite t3dotgg/tstack: 9/10 installed. Failed: t3dotgg/tstack`. The same command for `obra/superpowers` (bare root) also exited 1: `11/12 installed. Failed: obra/superpowers`.
- **F1 data census** (frontmatter scan of `registry/named/**`). 17 suite roots set `links.github`:
  - 4 link README.md: the four baseline IDs above.
  - 8 link a bare repo root: `mattpocock/skills`, `obra/superpowers`, and `ruvnet/{dual-mode,flow-nexus,github-suite,reasoningbank,ruflo-v3,ruflo}`.
  - 5 link SKILL.md.
- **F1 test, with the fix.** `python -m pytest tests/test_validate_suite_root_links.py`: 9 passed.
- **F1 test, without the fix.** I put back the original `validate.py`, keeping only the new helper and constant so the import still works and dropping the loop check. Result: 6 failed, 3 passed. The 3 passes are the cases that must stay clean.
- **F1 on the real registry, scratch clone.**
  - Before the change, `python scripts/validate.py` exited 0.
  - After the change it still exits 0, with 12 new warnings: the 4 known offenders and the 8 bare roots. Nothing else in the output changed (diffed).
  - With the baseline emptied it exits 1 with exactly 4 errors, one each for `addy-osmani/agent-skills`, `disler/agent-fusion`, `ruvnet/agentdb` and `t3dotgg/tstack`.
- **F1 regressions.**
  - `tests/test_validate.py`, run in the built scratch clone: 24 passed before the change and 24 passed after it (33 counting the new file).
  - In this clone, `tests/test_validate.py` has 4 failures before and after the change, all `Graph file not found: registry/gaia.json`. That file is Class P and not built here, so the failures come from the environment and are unrelated.
  - The other tests that import or run `validate.py`, in the fast tier (`test_graph_schema`, `test_skillbatch_schema_intake`, `test_dev_rename_namespace`, `cli/test_dev_evidence_benchmark`, `steward/test_steward_verification`, `steward/test_routing_models`): 159 passed.
- **F2 test, with the fix.** `python -m pytest tests/test_publish_pypi_workflow.py tests/test_auto_merge_workflow.py tests/test_workflow_permissions.py tests/test_workflow_hygiene_gate.py`: 56 passed. After review round 1, those four files plus `tests/test_validate_suite_root_links.py`: 67 passed.
- **F2 test, without the fix.** Against the original `publish-pypi.yml`: 4 failed, 2 passed. The 2 passes are the kept trigger and the sync-artifacts tag ref.
- **F2 mutations.** Deleting only `needs: [test]` fails `test_publish_needs_the_test_job` (1 failed, 5 passed). Deleting only the publish tag guard fails `test_publish_job_only_runs_on_a_v_tag_ref` (1 failed, 5 passed).
- **F2 lint.** actionlint 1.x (`actionlint-py`, run with shellcheck disabled) exits 0 on the new workflow and on the original. After review round 1, actionlint 1.7.12 (shellcheck disabled) exits 0 on both publish-pypi.yml and release.yml. `yaml.safe_load` parses it.
- **F2 publish history** (read-only `gh api .../publish-pypi.yml/runs`). The guard would have refused these past runs:
  - `workflow_dispatch` runs on `main`: 2026-10-16, 10-30, 11-03 (github-actions[bot]) and 11-10.
  - The `push` of `v9.5.0`, whose release.yml Python Tests failed. Its job log shows `5 failed, 10403 passed`, and all 5 failures are `FileNotFoundError` or "cannot find" for the gitignored `registry/gaia.json` / `registry/named-skills.json`. So release.yml's Python Tests was red for an environment reason (Class P not built), not a code defect. Every tagged release.yml run from v7.1.0 to v9.5.0 concluded `failure` (read-only `gh api .../release.yml/runs`). A test job mirroring that broken job would have refused every publish; review round 1 caught this, and both jobs now build Class P first.
  - The 2026-12-02 bot dispatch on `v10.0.0` passes the guard.
- **F4 reproduction.** With the variable inherited, `python -m pytest tests/steward/prmaintenance/test_executor.py` gave 1 failed (the named test, `CoordinationError` from `executor.py:56`) and 64 passed. With `env -u SSL_CERT_FILE`, 65 passed.
- **F4, targeted.** The three fixed tests, plus the redirect and TLS tests in `test_r19_review_regressions.py`, with the variable inherited: 4 passed after the fix. With only the test changes reverted (git stash), 2 failed.
- **F4, whole directory.** `python -m pytest tests/steward/prmaintenance` with the variable inherited:
  - Before the r19 fixes: 2 failed, 413 passed. Those two are the r19 tests listed under Implementation.
  - Final state, after all three test fixes: 415 passed, 0 failed (229.9 s).
- **Vocabulary.** `python scripts/check_rank_vocabulary.py` exits 0. `npx tsx scripts/lexicon/check-lexicon.ts` reports "lexicon clean — 0 new findings".

## Review round 1 response

Round 1 reviewed the first push and requested changes: one blocking finding on F2 and three non-blocking ones.

1. **Blocking: the new test job could never pass.** Accepted, and it went further than reported.
   - Confirmed first. Every tagged release.yml run from v7.1.0 to v9.5.0 concluded `failure`. The v9.5.0 Python Tests log reads `5 failed, 10403 passed`, and all 5 failures are the missing Class P files.
   - Added a step named "Build intermediate registry artifacts (Class P)" (`python scripts/assemble_gaia.py`, `python scripts/generateNamedIndex.py`) before `Run tests`. It goes in both publish-pypi.yml `test` and release.yml `test-python`.
   - Running the gate's steps on a fresh checkout then showed 9 more failures, which were hidden in CI only because Class P was never built:
     - 8 come from a shallow checkout. `test_adjudication_approvals` (6) and `upstream_watcher/test_permission_ab_workflow` (2) read past revisions with `git ls-tree`/`diff`. Since #2527 removed `laravel/upgrade-laravel-v13` on 2026-12-01, the adjudication tool needs the sweep revision to know the record existed. python-package.yml, which runs the same `pytest tests/` through `gaia dev test all`, already uses `fetch-depth: 0` for this reason. Both test jobs now do too.
     - 1 (`test_pr_writer::test_issue_body_resolves_batch_branch_from_git_when_unset`) is local only. It needs a branch name, and on Actions `GITHUB_REF_NAME` provides one on a detached tag checkout. With that variable set it passes.
   - New pin tests in `tests/test_publish_pypi_workflow.py`: `test_test_jobs_build_class_p_before_the_suite` and `test_test_jobs_check_out_full_history`, each covering both jobs. With either workflow reverted, the matching pin fails. The existing check on the last two `run:` lines still passes.
   - Fresh-checkout runs of the gate's steps, using a Python 3.12 venv with `pip install -e ".[dev]"` as CI does:
     - Without Class P: the 5 known tests fail. With Class P: those 3 files pass, 52 tests.
     - Class P on a shallow, detached checkout: 5 failed and 4 errors, i.e. the 9 failures above.
     - Re-checked by a second pass on a shallow `git clone --depth 1` of the branch with Class P built: the 8 shallow-history failures reproduce (4 failed, 4 errors in those two files). After `git fetch --unshallow` the same three files pass (77). `test_pr_writer.py` fails 1 without `GITHUB_REF_NAME` and passes with it.
     - The whole gate on a fresh `git worktree` of the branch head (full history, detached HEAD, no Class P at checkout), with a new Python 3.12.3 venv and `pip install -e ".[dev]"`, then `assemble_gaia.py` and `generateNamedIndex.py`, then `python -m pytest tests/` with `GITHUB_ACTIONS=true`, `GITHUB_REF=refs/tags/v10.0.0`, `GITHUB_REF_NAME=v10.0.0`: **12581 passed, 15 skipped, 0 failed, exit 0** (8 min 23 s). Two differences from CI: it ran with `-n 4` (pytest-xdist) for time, where the workflow runs serially, and this machine also exports `SSL_CERT_FILE`, which the F4 fix covers. A serial run on Actions has not happened yet, because publish-pypi.yml and release.yml run only on a tag or a dispatch.
     - `scripts/validate.py` on the same fresh worktree still exits 0 with the 12 suite-root warnings (4 README.md, 8 bare roots).
   - Supporting CI evidence: "Test, Build, and Smoke Test" (python-package.yml: full history, Class P, then a fast tier and `gaia dev test all`) passed on the reviewed head.
2. **Non-blocking: the handoff understated F2.** Fixed. The F2 publish-history bullet and the "Full suite gates publishing" limitation now say that release.yml's Python Tests was red because Class P was missing, not because of code defects, and that a mirror of it would have refused every publish.
3. **Non-blocking: wording in `suiteRootLinkFinding`.** Fixed, since it was trivial and in scope.
   - The docstring and error now say a non-SKILL.md blob link is likely, not always, uninstallable.
   - A blob link whose last segment contains no `.` counts as a directory and is not flagged. A fixture covers this.
   - On the real registry the output is the same: 4 known-offender warnings, 8 bare-root warnings, exit 0.
4. **Non-blocking: branch-scope check.** No code change, as the brief requires. It still classifies the branch as `other`, with no label or bypass applied.

## Real-usage exercise

- **F1.** Ran the real `gaia skills install` on two live suites to reproduce the failure, then ran the real `scripts/validate.py` on the full live registry: it warns, stays green, and turns red once the baseline is removed. Both are listed above.
- **F2.** Cannot be exercised for real: running `publish-pypi.yml` would publish to PyPI, which is not authorized. I checked it with actionlint, the structural tests and the mutations, and against the real run history.
- **F4.** Ran the real test suite on a proxied machine that inherits the variable, which is exactly the failing case.

## Findings not addressed

None of the three selected findings was left out. F3 and the others were not selected for this lane.

## Limitations

- **Bare roots.** They stay warnings. Whether a bare root has a SKILL.md can only be checked online. This lane did not confirm the 8 live bare roots one by one; only `obra/superpowers` was reproduced as failing.
- **No ratchet on the baseline.** Nothing flags a baseline entry once it stops offending. A test pins the set to exactly four, so the data-fix PR has to update both.
- **Full suite gates publishing.** The new test job runs the full `tests/` suite, like release.yml, including integration and slow tests. Before review round 1 that job would have failed on every run, because the 5 Class P tests always fail on a fresh checkout. It now builds Class P first and was checked on a fresh checkout (see "Review round 1 response"). A genuinely flaky test (see #2510) can still block a publish until it is re-run; that is intended, but it costs time.
- **Branch scope check.** The required "Verify branch scope" check classifies `ccr-3de282f5-mnhd9g` as `other`. As instructed, no label or bypass was applied.
- **Protected path.** `.github/**` is protected, so this PR needs a founder merge.

## Owner decisions

1. **Data correction.** Land the founder-approved fix (`gaia dev update-named <id> --github-link ""` on a `review/meta/` branch) for the four baseline IDs, and remove them from `knownSuiteRootFileLinks` in the same PR. Decide whether to check and clear the 8 bare roots too.
2. **Legacy tag-push trigger.** Keep or drop it in `publish-pypi.yml`. It is kept here. While it stays, a hand-pushed Beta or Canary tag can still reach PyPI once its tests pass, as v9.5.0 did.
3. **Merge.** Founder merge of this PR, because it touches `.github/**`.
