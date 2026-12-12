# Unresolved debt, Steward Ultra 2026-12-13

This file records what the campaign did **not** resolve, so nothing is silently dropped or
reported as fixed. Matters that need a founder ruling are on the founder page
(`founder-decisions.html`, cards FD-01 to FD-25); this file points at them and adds the
technical debt that is neither resolved nor a founder decision.

Counts are from the observation `run-20261212T225913Z-e0aff557` (2026-12-12T23:00Z, on `e58ec091`);
it agrees with the third observation (`run-20261212T214409Z-cffd756d`, 22:23Z). Every sensor was
evaluated except `test-history`, which had no input. Later commits changed one test helper and
the campaign records only; the closing observation is recorded in `CHECKPOINT.md`.

## 1. Open Steward debt by kind

| Kind | Open | Class | State | Where it goes |
|---|---|---|---|---|
| credential_leak | 52 | C | deferred | FD-01 |
| trust_stamp_stale | 20 | C | deferred; all 20 are frozen skills, which no calibration verb may restamp | FD-02 |
| issue_founder_decision | 1 | C | deferred | FD-05 |
| issue_closure_ready | 1 (46 closures) | A, writes disabled | deferred | FD-04 |
| workflow_hygiene | 25 | B | 8 lock files lane-ineligible; 17 escalated (4 in this campaign after two attempts each, 5 in cycle 1, 7 in November, 1 stale November build escalated at campaign start) | FD-11, FD-12, FD-13, FD-14 |
| browser_sink_risk | 22 | B | 9 shared scripts (2 of them orphaned), 5 orphaned scripts, 8 sample pages | FD-15, FD-16, FD-17 |
| frontend_contract_drift | 16 | B | visible mobile layout change needed | FD-18 |
| unused_import | 11 | B | escalated in November | FD-14 |
| trust_calibration_drift | 4 | B | lane-ineligible (governed gates) | FD-03 |
| ci_failure | 3 | B | repository variable, label or registry decision needed | FD-08, FD-09, FD-10 |
| issue_suite_review | 3 | B | proposals written and integrated; each ends in a founder question | FD-05 |
| routine_pr_provenance_unknown | 2 | B | release pull requests | FD-06 |
| routine_pr_verification_failed | 1 | B | proof harness repaired; replacement PR not opened | FD-07 |
| swallowed_exception | 2 | B | `src/gaia_cli/auth.py`, `src/gaia_cli/jev.py` are byte-pinned by the #2283 security dispositions | FD-22 |
| code_duplication | 2 | B | deliberately left, see section 2 | this file |

Total open: 165 (A 1, B 91, C 73). At the first observation: 263 (A 1, B 189, C 73).

## 2. Technical debt left open on purpose (not a founder decision)

- **`debt:code_duplication:dup-e245ce730793f073`**: `collectFiles` in `scripts/check_html_sinks.py`
  and `scripts/check_taxonomy_authority.py`. Two enforcement gates that are run as bare scripts
  and whose tests patch `collectFiles`; sharing a walker would touch both gates' public surface
  for a ten-statement function. Left as is. If done later: a `scripts/lib` helper taking
  `(repoRoot, scanGlobs, isExcluded)` with a thin wrapper kept in each script.
- **`debt:code_duplication:dup-93f6908527c819d8`**: `OfflineFakeGh.list_issues` in two upstream
  watcher test files. Test fakes kept local to each module; the classes differ elsewhere. Left as is.
- **`docs/js/plaque.js` `renderDetail`**: uses `links.github` unchecked for the avatar link and
  carries inline `onclick`/`onerror` handlers. Found by the `js-escape-holes` builder; outside
  that unit's files. Not yet a sensor finding of its own (the file is part of FD-15's decision).
- **`test-history` sensor not evaluated**: no `.gaia/steward/inputs/test-history.json` exists in a
  cloud checkout; `scripts/steward_restore_test_history.py` (added by this campaign) restores it
  from a CI artifact once #2338 is fixed (the upload currently skips hidden paths).

## 3. Steward reliability defects found by running it (drafted issues, not filed)

Creating issues was outside this campaign's terms; the drafts are here and on card FD-21. Eight
have a reproduction from this campaign; items 7 and 10 are marked.

1. **Attribution fails closed on any unknown or partial coverage, and escalates a valid build.**
   `routing.compute_patch_attribution` returns nothing when either scratch scan has
   `coverage_unknown` or `partial_coverage`; the build is then escalated, not deferred.
   Reproduced twice in cycle 1: a dependency-advisory input produced from the wrong Python
   environment (partial coverage) escalated four valid timeout builds; a PR census that passed
   its one-hour limit during the verify phase escalated a fifth. Suggested fix: defer (retryable)
   instead of escalate when the cause is input coverage, as the root scan already does.
2. **A census refreshed during a scan is rejected as future-dated.**
   `prmaintenance/census.py::validateCensus` marks `fetchedAt-in-future` when `fetchedAt` is later
   than the scan's `observed_at`, which is fixed at scan start. With a one-hour census limit and
   about ten minutes of mechanical verification per item, a verify phase of more than about five
   items cannot finish inside one census, and refreshing mid-run defers items (three times in
   cycle 2). Suggested fix: validate against the wall clock at read time, or let the runner
   refresh the census itself between items.
3. *(design finding from use)* **The no-change verifier prompt hides the builder's stop reason.** A builder that stops at a
   legitimate stop condition (for example stop condition 4, history unreadable) is judged only on
   "does the finding reproduce", so every such stop is rejected and costs an attempt (six
   rejections across cycles 1 and 3). Suggested fix: a distinct `blocked` build outcome that
   routes to the desk without consuming the attempt budget.
4. **`workflowproof fetch` cannot attribute rows when two jobs share a display name.** Affects
   `upstream-approve.yml`, `upstream-reject.yml`, `upstream-close-children.yml` (each has a job and
   a `legacy-` twin with the same `name:`). Suggested fix: attribute by job key where the API
   exposes it, or give the legacy jobs distinct names (FD-12).
5. **The workflow byte gate rejects a correct insertion in a CRLF file.** `verify-evidence.yml`
   is the only workflow stored `i/crlf`; `workflowproof.byte_gate_problems` matches the inserted
   line including its `\r`. Rejected on both attempts. Suggested fix: normalise the file to LF
   (FD-12) or strip one trailing `\r` before matching when the file is CRLF throughout.
6. **Routine 18, `issuehygiene/reconcile.py`**: a legacy `componentAdds` entry that names the suite
   capstone itself can never resolve, so `legacy-component-add-unresolved` fires on a correct
   registry (seen on #2020, obra/superpowers).
7. **Routine 18, `issuehygiene/sensor.py`**: `notProven` is truncated to three entries, hiding
   rows in larger batches (from reading the code; not reproduced on a live batch).
8. *(found by review, not by a run)* **Detectors do not treat `Range.createContextualFragment`, `DOMParser.parseFromString` or
   `setHTMLUnsafe` as sinks** (browser-sink sensor and `scripts/check_html_sinks.py`). A repair
   can "close" a finding by moving the assignment to one of them; the campaign rejected two such
   units by review (decision ledger SU-031). Part of FD-15.
9. **The workflow-timeout route leaves the ratchet baseline stale.** A lane repair may write only
   the workflow file, but `scripts/lint/workflow-timeout-baseline.json` still grandfathers the
   repaired job, so `scripts/check_workflow_hygiene.py` fails with a stale entry after every
   integrated timeout repair (three entries after cycle 2; pruned by unit
   `regress-fix-timeout-baseline`). Suggested fix: let the route's envelope include the
   `--prune-baseline` result, or prune at integration.
10. **Shared ledger size (a missing feature, not a defect).** The ledger ref is about 12 MB. The code default bound is now 64 MiB
   (issue #2420, founder decision `steward-ledger-capacity-64mib-2283`), but no workflow sets
   telemetry for growth; the telemetry half of #2420 stays open.

## 4. Repairs the campaign made and then withdrew or narrowed

- `src/gaia_cli/auth.py`, `src/gaia_cli/jev.py` and their tests: exception narrowing was merged,
  then restored byte-for-byte because the files are pinned by the #2283 dispositions (FD-22).
- `sink-rest-c3`, `sink-rest-c4` and part of `sink-rest-c1-c2`: rejected or reworked after an Opus
  review found they relocated the sink instead of removing it (SU-031). The reworks
  (`sink-c2-rework`, `sink-c3-rework`) build DOM nodes and are merged.

## 5. Issue backlog items the campaign confirmed but did not repair

See `ISSUE-RECONCILIATION.md` for all 77 (67 labelled `tech-debt` or `bug`, ten other defect reports).
Of the 13 issues the campaign's units touched, 7 are repaired in full (#2499, #2508, #2510, #2608,
#2618, #2625, #2635; #2516 is a duplicate of #2618) and 6 keep a recorded remainder (#1230, #1482,
#2420, #2500, #2583, #2594). Not repaired and not otherwise on a card:

- **#2453** (CONTRIBUTING and curation skills describe an unwired L4 authorization route): the
  rewrite restates how human approval works; reserved to the founder (FD-24).
- **#2498** (`gaia dev docs` exits 0 when a build step fails): which steps are warn-only is a
  design choice; a blanket non-zero exit would break `sync-artifacts.yml` (FD-24).
- **#2594, schema-text half** (`gaia refresh-stars` named in `meta.json`): policy-identity pinned
  (FD-24). The CLI half is repaired.
- **#2272, item 1** (`--refresh-apex` drops the apex sign-off annotations): a carry-forward fix is
  specified, but what a revoked sign-off should keep is a governance call (FD-24). Item 3 (default
  level of `gaia dev add`) is a policy choice and stays open.
- Root `CLAUDE.md` wording for **#2583** (names a `gaia dev relink` verb that does not exist) and
  **#2500** (trending rule): founder-owned file (FD-24).
- **#1230, remainder**: dead type-enum reads remain in `scripts/generateProjections.py`
  (one of them feeds the tracked `registry/combinations.md`); left for a reviewed change.
- **#2420, remainder**: durable ledger telemetry (needs a workflow artifact upload).
- **#1482**: the Termux hint is in the three messages and `DEV.md`; nobody confirmed it on an
  aarch64 device.
- Feature or design issues (14) and backlog items (5) are listed in the reconciliation record
  and were left untouched.

## 6. Test failures that exist on `main` (not caused by this campaign)

From the consolidated validation, identical on the campaign base `8ebf3c0c`:

- `tests/test_adjudication_approvals.py`: 2 failures and 4 errors (`build_adjudication.py` raises
  `KeyError 'laravel/upgrade-laravel-v13'`; the adjudication packet is stale).
- `tests/test_pr_writer.py::TestPrWriterBatchRender::test_issue_body_resolves_batch_branch_from_git_when_unset`:
  expects a branch name; fails on a detached HEAD.
- `tests/upstream_watcher/test_permission_ab_workflow.py`: 2 tests
  (`test_ordinary_bodies_and_trigger_bytes_unchanged_except_authorized_read_scope`,
  `test_authorized_ordinary_scope_is_only_workflow_delta_from_paired_receipt_head`) that need a
  paired receipt head not reachable in a shallow clone.
- `tests/test_packaging.py::test_wheel_install_smoke_tests_console_script` fails only when
  `PYTHONPATH` is set (an environment artefact; 20 of 20 pass with it unset, on both trees).
