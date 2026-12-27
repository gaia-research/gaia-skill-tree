# Fast ship campaign, 2026-12-27

Backlog campaign ordered by the founder. Integration branch: `dev/fast-ship-2026-12-27`, cut from `main` at
`9e2f6370e91cbdcff6e44d1519ff8ef3a4add24c`. Work lands here through pull requests with merge commits. Only the
aggregate pull request, #2797, goes to `main`, and the founder merges it.

ADR-0002 (#2793) is not ratified. Nothing here relies on it.

## Result

| Issue | State after #2797 is merged |
|---|---|
| #1230 | All agent work done. Stays open for three founder answers (below) |
| #2770 | Complete |
| #2420 | Complete |
| #2512, #2495 | The writer is complete. `garrytan/gstack` and `ruvnet/ruflo` still get no umbrella: older issues hold them. That needs a founder ruling and then a small reader change, which is not written yet |
| #2500 | Complete. The new check does not block until it is a required check |
| #2454 | Complete |

## State found on `main` before any code was touched

| Issue | Already on `main` | Left to do |
|---|---|---|
| #1230 | `push.py` and `treeManager.py` no longer write `extra` | Slices 1 to 4 |
| #2770 | Part 1: evidence that matches the scanner is refused (`6ae6fd4c`). Parts 2 and 3 documented only (`e078d7c0`) | Automatic recovery, census refresh, one shared scan |
| #2420 | 64 MiB default (`f60bef02`) | One ledger snapshot per decision, telemetry that outlives the runner |
| #2512, #2495 | The writer runs on schedule since 2026-12-16. Run 51949295675 exits 0 with no identity refusal | `garrytan/gstack` and `ruvnet/ruflo` are still held by older issues, so nothing is written for them |
| #2500 | The local check and the skill text (`681df03b1`) | The written rule in `CLAUDE.md`, a check in CI |
| #2454 | The refusal names the stale file (`98425a76`) | A rebuild that touches only untracked catalogs |

## Merged into the integration branch

| PR | Head | Merge | Checks before the merge |
|---|---|---|---|
| #2789, #1230 slice 1 | `c0d7c44a3e8317ab6c7239b4623f8f641e41ce79` | `d0a030ba4b64415a2b93d9362f9d42bbbce76096` | Independent review of this head on 2026-12-26; CI 18 passed, 0 failed |
| #2790, #1230 slice 2 | `6418379e4131df1685309dff50351a8896d092c7` | `c3f2d66787b4be64157712225692e37c7eab546e` | Independent review of this head on 2026-12-26; CI 16 passed, 0 failed |
| #2684, sensor test | `5cde2c9a1565e1093ae17cfec23a31403b031792` | `c5fffabd4a46bf53243c60b6aeb1a21d41f72c67` | Test-only diff read by the coordinator; CI 16 passed, 0 failed |
| #2780, #2500 step 1 | `a9c31c20143c96c8a43e3992a4f5811fb70d248a` | `8de1a08d9e66906151e4c99a735a6ff9988ad8a7` | Independent review of this head on 2026-12-25; CI 12 passed, 0 failed |
| #2796, this file | `009219c5f0525ede46e64d864f53093d64855a16` | `a4708aae447f2f2845966506b3b3454c0acc4c02` | Text only |
| #2802, credential dispositions of #2769 | `1d605c06cb2b56defece9437090d25a9c85d71a4` | `266606c45414a182b635e8c7c2021a0e40fd02cf` | Independent review of this head on 2026-12-23; CI 19 passed, 0 failed |
| #2799, #2770 and #2420 | `d64090b939b63b3fbbfe07f362cd9a9718a7b3da` | `3fea947ebad05dbd7a0c680b992a257c2f6bc9aa` | Two independent reviews of the first head, one of this head; CI 13 passed, 0 failed |
| #2801, #2500 and #2454 | `35c7109917c83232b6d77822845ab44f45fa2cf5` | `89a0eb7c5ddff74437f0adc990668efa5ea86d9f` | Three review rounds, the last on this head; CI 17 passed, 0 failed |
| #2798, #1230 slices 3 and 4 | `9cb3490c25aa5d5e4d5732a396e1c844b0645aac` | `186a6405ae8b9c9a73c6358f001e0ea17865e85e` | Two review rounds, the last on this head; CI 22 passed, 0 failed |
| #2800, #2512 and #2495 | `b2f5a011c29613ac092f585f4fbe55b04019a85d` | `0617e118148db123ed185bf7a6b62d3827d6d431` | Two review rounds, the last on this head; CI 12 passed, 0 failed |
| #2803, review notes of the four streams | `969cc4f4105554bb27dc20cdff505a6bbbbb6a03` | `b1f86b6b46995366fbc0954b5644d7d2b5e27417` | Each stream reviewed at its own head; CI 16 passed, 0 failed |
| #2805, fixes from the aggregate review | `0df62e233f0b7bdc308addac17e65adf893b3f68` | `b759df9adfb4a21ceb1c322a0c894b10949911e9` | Independent review of this head; CI 16 passed, 2 skipped, 0 failed |

No review was done by the agent that wrote the code. After #2803, three more reviewers read the whole diff against `main`, one
each for interactions, authority, and site and CI. They found the label deletion and a false credential alarm in the
Steward's own code. #2805 fixes both.

## Proof on the combined tree

Run by the coordinator at `0617e118` (all rows above except the last two):

- 1621 tests of the changed test files passed, 0 failed.
- `scripts/build_docs.py --check` exit 0, with warn-only drift only.
- `pr_guards.py` (7 of 7), `check_ruff.py`, `sync_agent_skill_mirror.py --check`, `validate_skills.py`,
  `check_playbook_contract.py` and `check_security_dispositions.py` passed.
- CI on #2797 at this head: 28 passed, 2 skipped, 0 failed.

The tree after #2805 is identical to the head of #2805, so its CI run covers the combined result. A scan of all 7,999 files at that
head finds no credential leak.

At #2803: the guards, the 414 touched taxonomy, artifact and docs-build tests and the 261 touched watcher and census
tests passed.

## Pull requests kept apart

| PR | Head | Why it is not in the integration branch | Rehearsed on `0617e118` |
|---|---|---|---|
| #2775 | `f9f661131f773273d6d923f7ee217fc1182a0f5e` | Release workflow and supply chain | Clean merge, guards pass, 12 tests pass |
| #2787 | `7f728628cb2c441e7875f7b5630d755de9ab7734` | Trust engine. Needs the 9-skill restamp in its body after the merge | Clean merge, guards pass, 99 tests pass |
| #2778 | `9485d3d40c619274eac02d5195e12b3ed2a3e224` | Visible change on `/trust/` | Clean merge, guards pass, 19 Python and 17 page-script tests pass |
| #2769 | `2dd0cfc37edd11ab30dd789c236a8cdffaaf68f6` | Its dispositions landed through #2802. What is left raises `emilkowalski/apple-design` and `emil-design-eng` to 3★. Both are on hold until the founder answers card MD-10 (question 8) | Not rehearsed |
| #2715 | `8e10c7b6a80d9d1f3271856b050ef8b92f9f6c2d` | It relaxes the frozen-custody guard (question 7) | Contains `0617e118`. Two independent reviews approve this head; CI 29 passed, 2 skipped, 0 failed. Base is the integration branch, so its diff shows only its own six files |

A second trial merge on the final tree, `b759df9a`, is clean for #2775, #2787, #2778 and #2715. Their tests were not run again.

## Waits for the founder

**At the merge of #2797**

- **Merge order:** #2797 before #2715. The branch of #2715 contains this campaign.
- **Workflows:** `pr-guards.yml`, `python-package.yml` (two more paths start it), `steward.yml`, `steward-full.yml` and the new
  `stale-artifact-guard.yml`.
- **Labels:** the edit of `labels.yml` starts the label sync on `main`, which deletes every live label the file does not declare.
  #2805 declares the three that were missing (`oneshot:authorized`, `blocker`, `agentic-workflows`), so none is deleted. The
  sync creates `allow-artifact-rollback` and `oneshot:revoked`.
- **Protected files:** `CLAUDE.md` (#2780), `CONTRIBUTING.md` (three lines on `--registry-only`), `src/gaia_cli/taxonomy.py`,
  `scripts/generateNamedIndex.py`, Steward code and skills, `docs/guard-topology.md`.
- **Merge gate tests:** `tests/test_steward_oneshot_gate.py` lists `stale-artifact-guard.yml` among the read-only workflows, where a
  Steward one-shot run may change script lines. `tests/test_oneshot_merge_gate.py` gains two label tests.
- **Schema description text**, no rule change. The `type` list in `docs/api/v1/openapi.json` and both API clients.
- **Public pages:** `docs/okf/` and two removed leftover pages (#2790), text in the CLI reference, one sentence in
  `docs/index.md`. The three `docs/js` files lose only tables that nothing reads.
- **Founder records:** nine credential dispositions with six receipts (#2802), a new section in the handover of #2512, and
  this folder.

**Questions**

1. **Craft page (#2789).** After the merge, the next craft resync in `gaia-research` reads 163 fusion rows where it read none.
   44 pairs on the page would show a different skill, and one test there fails. Should the research site stop reading that
   table first, or take the new results? Recommendation: stop reading it, with a small pull request there before that
   resync is merged. Details are in the comment on #2789.
2. **Fusion glyph (#1230).** `◇` or `◆`? `DESIGN.md` and `CONTEXT.md` say `◇`. With this campaign `gaia tree`, `gaia share` and the
   color check use `◇`; `registry/schema/meta.json`, cards, `gaia stats` and the skill explorer still use `◆`. Recommendation:
   `◇` everywhere, as its own design change.
3. **Share page and older 3D graph (#1230).** May they draw fusions as fusions? The share page shows `○` and the graph shows
   them like basics. Recommendation: yes, after question 2.
4. **`auto-triage.yml` (#1230).** May the rule for proposals of type `ultimate` go? No valid proposal has that type now.
   Recommendation: yes, because every proposal is already labeled `needs-review`.
5. **Old watcher issues (#2512).** `UPSTREAM_LEGACY_MIGRATION_PLAN.md` in this folder asks separate decisions for the open
   issues, the closed issues and, for Ruflo, `ruvnet/agentdb`. An approval must name the repository, the decision numbers and
   the packet digest. Before #2226 is closed, its instruction about `garrytan/modernize` needs an issue of its own.
6. **Required check (#2500).** Should "Stale Artifact Gate" be required on `main`? Recommendation: yes, after a week without
   false alarms.
7. **#2715.** Should it land? It lets one documentation-link edit go ahead beside a damaged record. A damaged file that lost
   its freeze line completely can still look intact, and `main` refuses that case today. Recommendation: close it, because
   `git restore <file>` already solves the problem.
8. **#2769.** Do `emilkowalski/apple-design` and `emil-design-eng` go to 3★ or stay at 2★? This is card MD-10 of the
   [December 22 marathon](../steward-marathon-2026-12-22/CHECKPOINT.md), which has no saved answer. The record of 2026-12-01 reads
   "No change; both stay 2★ standalone", but that card was about 4★. Recommendation, as there: raise both, in a new pull request.
   Close #2769 either way, because its dispositions are already in here. This campaign did not check the numbers again.

The same questions, and one card for each pull request kept apart, are on a private review page for the founder. Its choices are
copied into this folder word for word before anyone acts on them.

## Found on the way

- #2684 is merged here, so card MD-09 of the December 22 page has one pull request less to close.
- #2804 (new issue): `gaia dev verify-tier`, `merge --named` and `rm` change or delete frozen records on `main`. Not caused or fixed
  by this campaign.

## Undo

Revert the merge commit of #2797 on `main`, but keep `.github/labels.yml` as it is. A full revert starts the label sync again, and
it would delete the five labels named above. No registry record, issue body or release was changed.
