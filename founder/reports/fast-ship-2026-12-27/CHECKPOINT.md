# Fast ship campaign, 2026-12-27

Backlog campaign ordered by the founder. Integration branch: `dev/fast-ship-2026-12-27`, cut from `main` at
`9e2f6370e91cbdcff6e44d1519ff8ef3a4add24c`. Work lands here through pull requests with merge commits. Only the
aggregate pull request, #2797, went to `main` on the founder's word.

ADR-0002 (#2793) is not ratified. Nothing here relies on it.

## Result

| Issue | State after #2797 is merged |
|---|---|
| #1230 | Complete, with the fusion mark (#2811) and the share page and older graph (#2814) |
| #2770 | Complete |
| #2420 | Complete |
| #2512, #2495 | The writer is complete, and the founder settled 36 older issues by name. `garrytan/gstack` and `ruvnet/ruflo` get their umbrella after #2203, #2226 and #1833 are closed. That happens after this merge, so both issues stay open until then |
| #2500 | Complete. The new check does not block until it is a required check |
| #2454 | Complete |

## State found on `main` before any code was touched

| Issue | Already on `main` | Left to do |
|---|---|---|
| #1230 | `push.py` and `treeManager.py` no longer write `extra` | Slices 1 to 4 |
| #2770 | Part 1: evidence that matches the scanner is refused (`6ae6fd4c`). Parts 2 and 3 documented only (`e078d7c0`) | Automatic recovery, census refresh, one shared scan |
| #2420 | 64 MiB default (`f60bef02`) | One ledger snapshot per decision, telemetry that outlives the runner |
| #2512, #2495 | The writer runs on schedule since 2026-12-15. Run 51949295675 exits 0 with no identity refusal | `garrytan/gstack` and `ruvnet/ruflo` are still held by older issues, so nothing is written for them |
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
| #2806, this file | `0d3c16b00bcbe25a904f8caac9b575b3e0801740` | `7e08775bef9be01e6c93609d3fc1d9864210dfa5` | Text only |
| #2808, the founder's answers | `2accc87197a7ee22bf67cf1dfbfbb6e5388b1482` | `4218d3dd5a424c65249d83bd1ebe0770831d4bed` | Text only; CI 9 passed, 0 failed |
| #2811, fusion mark in the terminal (#1230) | `16b7203505dced634f264d42a53b03d8bf93d7ca` | `4b4b19af1b62c8144141229886e403cb931274c1` | Independent review of this head; the founder approved it after a preview; CI 11 passed, 2 skipped, 0 failed |
| #2814, share page, older graph, triage rule (#1230) | `4e95941bc57ac2bf4f01750d45f28a2540321848` | `3b1db5129d9fdce8fa16ea85d9e21798866920f4` | Two independent reviews, the last on this head with a design attestation; CI 11 passed, 2 skipped, 0 failed |
| #2815, settled watcher issues (#2512) | `4155a1fdab57086b3b34a3d21e0d5d6b48f073c8` | `866f0e41bc6d4d52ac5aa1df3d145f61e7464c5b` | Two independent reviewers, the last on this head; CI 10 passed, 2 skipped, 0 failed; `--verify` exit 0 right before the merge |

No review was done by the agent that wrote the code. After #2803, three more reviewers read the whole diff against `main`, one
each for interactions, authority, and site and CI. They found the label deletion and a false credential alarm in the
Steward's own code. #2805 fixes both.

## Proof on the combined tree

**The final tree.** Checked on a rehearsal of all merges up to #2815 plus this record, `640554a5`. The integration branch differs from it only in record text:

- All 15,264 Python tests ran, in parts. Two failed at first because of the test setup, passed when repeated without it, and are unchanged from
  `main`. 226 page-script tests passed.
- `scripts/build_docs.py --check`, `gaia dev validate`, `pr_guards.py` (7 of 7), `check_ruff.py` and `check_stale_artifacts.py` passed.
- #2810, #2775, #2787 and #2778 merge on top without conflicts, alone and one after another.
- CI on #2797 at `866f0e41`, the merge of #2815: 25 passed, 2 skipped, 0 failed.

**Earlier states.** Run by the coordinator at `0617e118` (rows #2789 to #2800):

- 1621 tests of the changed test files passed, 0 failed.
- `scripts/build_docs.py --check` exit 0, with warn-only drift only.
- `pr_guards.py` (7 of 7), `check_ruff.py`, `sync_agent_skill_mirror.py --check`, `validate_skills.py`,
  `check_playbook_contract.py` and `check_security_dispositions.py` passed.
- CI on #2797 at this head: 28 passed, 2 skipped, 0 failed.

The tree after #2805 is identical to the head of #2805, so its CI run covers everything up to #2805. A scan of all 7,999 files at that
head finds no credential leak.

At #2803: the guards, the 414 touched taxonomy, artifact and docs-build tests and the 261 touched watcher and census
tests passed.

## Pull requests kept apart

| PR | Head | State |
|---|---|---|
| #2775 | `f9f661131f773273d6d923f7ee217fc1182a0f5e` | Release workflow. The founder asked whether it adds an automatic release. It does not, and its description now says so. Founder merges |
| #2787 | `7f728628cb2c441e7875f7b5630d755de9ab7734` | Trust engine. On hold by the founder |
| #2778 | `9485d3d40c619274eac02d5195e12b3ed2a3e224` | Visible change on `/trust/`. A preview was deployed. Merged into `main`, see below |
| #2810 | `2955b3d69038cddb882241e59eeaaf998b274e64` | Raises two Emil Kowalski skills to 3★. Merged into `main`, see below |
| gaia-research #397 | `3d5166a16424d59d08d148a12363dc3db66770f5` | Prepares the fusion game for the filled table. Merged before #2797 |
| #2769 | `2dd0cfc37edd11ab30dd789c236a8cdffaaf68f6` | Closed. Its dispositions are in #2802, its star change in #2810 |
| #2715 | `8e10c7b6a80d9d1f3271856b050ef8b92f9f6c2d` | Closed by the founder's choice. The branch stays |

Trial merges of #2775, #2787 and #2778 on `b759df9a` were clean. The first round, on `0617e118`, also ran their tests.

## Waits for the founder

**At the merge of #2797**

- **Merge order:** gaia-research #397, then #2797, then #2810. Take #2775 and #2778 after #2797 too. `main` accepts only branches that are up to
  date with it, so every later pull request must first be updated and pass its checks again.
- **Workflows:** `auto-triage.yml` (one rule removed), `pr-guards.yml`, `python-package.yml` (two more paths start it), `steward.yml`, `steward-full.yml` and the new
  `stale-artifact-guard.yml`.
- **Labels:** the edit of `labels.yml` starts the label sync on `main`, which deletes every live label the file does not declare.
  #2805 declares the three that were missing (`oneshot:authorized`, `blocker`, `agentic-workflows`), so none is deleted. The
  sync creates `allow-artifact-rollback` and `oneshot:revoked`.
- **Protected files:** `CLAUDE.md` (#2780), `CONTRIBUTING.md` (three lines on `--registry-only`), `DESIGN.md` (two sentences on the older 3D
  graph), `docs/css/tokens.css` (the fusion mark, read by no page), `docs/share/styles.css` (one color for fusions),
  `src/gaia_cli/taxonomy.py`, `scripts/generateNamedIndex.py`, Steward code and skills, `docs/guard-topology.md`. Three more skills change:
  `gaia-audit`, `gaia-curate` and `gaia-review-meta-close`.
- **Merge gate tests:** `tests/test_steward_oneshot_gate.py` lists `stale-artifact-guard.yml` among the read-only workflows, where a
  Steward one-shot run may change script lines. `tests/test_oneshot_merge_gate.py` gains two label tests.
  `tests/test_auto_merge_workflow.py` gains one for the removed triage rule.
- **Schemas:** description text, and the mark of the type fusion in `registry/schema/meta.json` (`◆` to `◇`, #2811). No rule change. The `type` list in `docs/api/v1/openapi.json` and both API clients.
- **Public pages:** `docs/okf/` and two removed leftover pages (#2790), text in the CLI reference, one sentence in
  `docs/index.md`. Fusions are drawn as fusions on the share page and in the older 3D graph (#2814). In that graph, 12 suite fusions at 4★ or
  higher keep their round star, and a Unique fusion changes to its Unique mark up close. `page-ia.js` and `skill-explorer.js` lose tables that
  nothing reads. The fallback mark in `skill-explorer.js` is now `◇`, which no page shows today.
- **Founder records:** nine credential dispositions with six receipts (#2802), a new section in the handover of #2512, one
  Steward routine text and its README, `founder/MEMORY.md`, and this folder.

**Merged into `main` on 27 December 2026**

On the founder's word (see `FOUNDER_DECISIONS.md`), each with a merge commit and only after every check was green:

| Pull request | Head | Merge |
|---|---|---|
| gaia-research #397 | `3d5166a16424d59d08d148a12363dc3db66770f5` | `e1b3f034ab08a7306f83d097dcb17e9365cd88ed` |
| #2797 | `63ce16689ab909179daae9dc9fbe13ae7c999036` | `18bf6f98b1e46a58c71315e9ff12b72d25a84878` |
| #2810 | `5545cd290c027557ebad243bb621ff8fabc73e1b` | `5aaece8f1c4e69b3d0558ad943109e467607ce47` |
| #2778 | `4004fcb928fd1d4167660858e01a31035df8426b` | `c86bd40d541a43799e7223bbff530132fd1048b0` |

The heads differ from the ones above because `main` moved in between (#2818, #2809, #2795 and these merges). Two edits came with that,
both because #2809 publishes `docs/graph/arbor/identity.json`: the stale artifact check now covers that file (`51482916`, reviewed
independently), and #2810 rebuilds it for its two skills (`5545cd29`).

**What is left**

1. The founder makes "Stale Artifact Gate" a required check in the Main Ruleset (#2500).
2. Done: the instruction about `garrytan/modernize` moved from #2226 to #2817, word for word.
3. Done: `legacy_migration_plan.py --verify` passed on the new `main` with both digests. #2203, #2226 and #1833 were then closed without any edit,
   #1833 with the reason "not planned". The plan file still calls itself a proposal. Do not edit it, because code reads its JSON file.
4. The next scheduled watcher run creates one umbrella for `garrytan/gstack` and one for `ruvnet/ruflo`. `ruvnet/agentdb` gets one only when it has a
   newer version than the registry. Check steps 8 and 9 of the migration plan, then close #2512 and #2495.
5. The daily craft sync puts the filled fusion table into gaia-research #355. Somebody must review and merge that pull request.

**Answers**

The founder answered the eight questions of this campaign on 27 December. The answers, what was done with them, and one new question about
ruling C1 are in [`FOUNDER_DECISIONS.md`](FOUNDER_DECISIONS.md).

## Found on the way

- #2684 is merged here, so card MD-09 of the December 22 page has one pull request less to close.
- #2804 (new issue): `gaia dev verify-tier`, `merge --named` and `rm` change or delete frozen records on `main`. Not caused or fixed
  by this campaign.
- #2807 (new issue): `gaia dev build` can wait forever on its own lock.
- #2812 (new issue): the page of `gaia graph` shows an error message over a graph that works.
- #2813 (new issue): the `dev-calibrate` playbook does not mention the Origin limit for 4★.

## Undo

1. If "Stale Artifact Gate" is already a required check, remove it from the Main Ruleset first. Otherwise the revert can never merge,
   because it deletes the workflow that reports this check.
2. Run `git revert -m 1 18bf6f98b1e46a58c71315e9ff12b72d25a84878` on a branch named `dev/...`. A branch from GitHub's Revert button fails the required
   branch scope check unless the pull request has the label `skip-scope-check`. Keep `.github/labels.yml` as it is. A full revert starts the label sync again, and it would
   delete the five labels named above.
3. To keep the gate as well, keep `.github/workflows/stale-artifact-guard.yml`, `scripts/check_stale_artifacts.py`,
   `tests/test_check_stale_artifacts.py` and its line in `tests/test_steward_oneshot_gate.py`, and give the revert the label
   `allow-artifact-rollback`.

#2797 changed no registry record, issue body or release. #2810 changed two records, and has its own undo.
