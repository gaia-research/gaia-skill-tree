# Legacy watcher issues: migration plan for gstack and Ruflo

**This is a proposal, not an approval.** No issue was edited, closed, relabelled or migrated to make it. It gives nobody permission to do so.

Issues: [#2512](https://github.com/gaia-research/gaia-skill-tree/issues/2512), [#2495](https://github.com/gaia-research/gaia-skill-tree/issues/2495). Full record: [`UPSTREAM_LEGACY_MIGRATION_PLAN.json`](UPSTREAM_LEGACY_MIGRATION_PLAN.json).

## Why this needs the founder

The scheduled writer can now keep one umbrella per repository, with a separate finding and approval for each suite. It still writes nothing for `garrytan/gstack` and `ruvnet/ruflo`, because each has old single-suite watcher issues. The ruling of 2026-11-20 blocks writes to such a repository "pending specific migration approval", and requires a "lossless, payload-hash-bound, deployment-ordered plan" first. This is that plan. The last acceptance line of #2512 (umbrellas written for both repositories) waits on the answer.

The two repositories no longer stop the run. Scheduled run [51949295675](https://github.com/gaia-research/gaia-skill-tree/actions/runs/51949295675) (2026-12-26, `main` at `9e2f6370`) found both gstack suites at v1.115.0.0 and all six Ruflo suites at v3.88.1, reported no unknown evidence, exited 0, and held both repositories.

## The decisions

Each repository section below states them with the exact issues and digests. They can be answered per repository. Decision 3 is only asked for `ruvnet/ruflo`.

| Decision | If yes | If no |
|---|---|---|
| 1. Settle the **open** legacy issues by reference, then close them unedited | They stop holding the repository once closed | The repository stays held |
| 2. Let the **closed** legacy issues stop holding | The closed history no longer blocks an umbrella | The repository stays held, even with decision 1 |
| 3. Let the ten Ruflo issues that name `ruvnet/agentdb` stop holding that repository too | Nothing holds `ruvnet/agentdb` any more | `ruvnet/agentdb` stays held. `ruvnet/ruflo` is not affected |

**Decisions 1 and 2 must both be yes before `garrytan/gstack` or `ruvnet/ruflo` gets an umbrella.** A yes also needs a small reader change that does not exist yet (step 4). It was left out on purpose, so that nothing in this branch can carry out a migration.

Agent recommendation, not a ruling: yes to all, for both repositories. No legacy issue here lists an added, removed, renamed or unreachable component. The registry is past every gstack release listed here, and past every Ruflo release for the six current Ruflo suites. `ruvnet/agentdb` now follows its own repository, and its ten issues here all propose Ruflo releases, so they say nothing about its own.

## Where the code holds more than the ruling says

- The ratified text ([`CAMPAIGN.md`](../upstream-backlog-2026-11/CAMPAIGN.md), 2026-11-20) names only #1833, which is open. #2495 adds #2203 and #2226, which are also open. No ratified text mentions closed issues.
- The code also holds on closed ones. `read_repository_live` and `inspect_history` in `scripts/upstream_watcher/repository_batch.py` read closed `upstream:release` and `upstream:bootstrap` issues on purpose, so that old history cannot lead to a second umbrella. `test_real_legacy_issues_hold_their_whole_repository_and_nothing_else[closed-only]` shows that #2168 and #2169 alone hold gstack.
- This was not loosened. Decision 2 is the ruling that would change it.
- A general rule ("a closed legacy issue never holds") would reach further than this plan. It would cover all eleven held repositories, nine more than this plan is about, and some of their closed issues do list component changes. This plan does not propose it.

## Read before deciding

- **#2226 holds unfinished work.** Its one comment (2026-11-16) is a founder instruction to run a separate intake for `garrytan/modernize`. A search on 2026-12-26 found no other issue for it, and the registry has no such record. Closing #2226 would hide that instruction, so step 6 moves it first.
- **#1833 has an earlier ruling.** Its last comment (C1, posted 2026-11-04) allows a bounded Class B repair of its title and payload. The later ruling of 2026-11-20 preserves its body and history unchanged. This plan follows the later one. If C1 should still apply, the founder has to say so.
- **Seven closed Ruflo issues were not opened by the watcher's own account.** `nova-gaia`, a user account, opened #1034 to #1040. The writer holds on them like the others, because their payloads are valid. The "Opened by" column shows this for every issue.
- **The #1833 digest looks different from the one on record, but the body is the same.** The founder record has `9344b0c0…`, which is the body plus one extra line break added by the `gh` command line. The raw body gives `ae62e163…`. `test_legacy_fixture_is_the_ratified_1833_body` proves it.
- **Closing is safe for automation.** `upstream-close-children.yml` acts only on a closed umbrella that carries `upstream:rejected`. None of the open issues here does.

## How to check this plan

```bash
python scripts/upstream_watcher/legacy_migration_plan.py \
  --verify founder/reports/fast-ship-2026-12-27/UPSTREAM_LEGACY_MIGRATION_PLAN.json \
  --expect-digest PACKET_DIGEST
```

It reads the same issues again and builds the plan afresh. Exit 0 means that no legacy issue changed, that the file still says what the tool would plan now, and that it holds the packet with that digest. Exit 3 says what differs, and then this plan is out of date. Give `--expect-digest` once per approved packet. Without it the command only prints the digests, and does not show whether the file is the approved one. The tool selects issues with the writer's own code, and all 36 issues and digests below match the holds that run 51949295675 reported.

To approve, record the ruling under `founder/` with the repository, the decision numbers and the packet digest from its section.

## `garrytan/gstack`

**Proposal, not an approval.** Nothing in this section has been carried out.

- Packet digest: `223f19c49fbedc855f42889accd1aaa689a3ef8da8f3103d07e1b3f1be1bebc6`
- Read at: 2026-12-26T19:26:52Z
- Suites that cannot get an umbrella: `garrytan/garrytan`, `garrytan/gstack`
- Legacy issues: 2 open, 2 closed.
- Legacy issues with open facts to carry over: none
- Open intake issues under them: none
- Open legacy issues with comments by people: #2226
- Not opened by the watcher's own account: none

### Rulings needed

1. May the open legacy issues #2203, #2226 of garrytan/gstack be settled by reference at the body digests in this packet, and then closed without any edit?
2. May the closed legacy issues #2168, #2169 of garrytan/gstack stop holding garrytan/gstack, at the body digests in this packet?

### Steps, in order

| Step | Action | Needs | Undo |
|---|---|---|---|
| 1 | Deploy readers that understand repository envelopes and hold legacy issues. | nothing further | none |
| 2 | Review this packet and run --verify on it. The reviewer must not be its author. | an independent reviewer | none |
| 3 | Approve this repository, these issue numbers and this packet digest, in writing, under founder/. Answer each ruling in this packet. | the founder | withdraw the ruling |
| 4 | Write a reader change that treats exactly the approved issues as settled history, only for the repositories the rulings name, and each only while its body still has the approved digest. An open issue keeps holding. This code does not exist yet. | step 3 | none |
| 5 | Run --verify right before merging that change, with the approved digest as --expect-digest, then merge it. If the digest or an issue differs, stop: a new packet and a new approval are needed. | an independent review of step 4 | revert the pull request; the hold returns |
| 6 | Read the comments people left on #2226 and move any open work to its own issue. | step 5 | none |
| 7 | Close #2203, #2226. Change the state only. Do not edit a title, body, label or comment. | step 6 | reopen them; the hold returns |
| 8 | Let the next scheduled run create the one repository umbrella from a fresh poll. | step 7 | close the new umbrella |
| 9 | Check the result: one open umbrella, one finding per suite, every legacy body still at its digest in this packet, and a second run that writes nothing. | step 8 | none |

### Issues

| Issue | State | Opened by | Suite | Proposed version | Registry today | Comments | Body SHA-256 (raw API bytes) |
|---|---|---|---|---|---|---|---|
| #2168 | closed | `github-actions[bot]` | `garrytan/garrytan` | v1.91.242.0 | v1.91.318.0 (registry is past it) | 2 | `5320f71c7cf4220bba8727730cbe1830a76e5e06ec13729ff6404c4c06bb1c21` |
| #2169 | closed | `github-actions[bot]` | `garrytan/gstack` | v1.91.242.0 | v1.91.318.0 (registry is past it) | 2 | `0ab7b9826aa6d5ff1b3a025a23e6da4f73cb2613df4ff43ba791368d08fa0130` |
| #2203 | open | `github-actions[bot]` | `garrytan/garrytan` | v1.91.242.0 | v1.91.318.0 (registry is past it) | 0 | `5320f71c7cf4220bba8727730cbe1830a76e5e06ec13729ff6404c4c06bb1c21` |
| #2226 | open | `github-actions[bot]` | `garrytan/gstack` | v1.91.242.0 | v1.91.318.0 (registry is past it) | 1 | `0ab7b9826aa6d5ff1b3a025a23e6da4f73cb2613df4ff43ba791368d08fa0130` |

## `ruvnet/ruflo`

**Proposal, not an approval.** Nothing in this section has been carried out.

- Packet digest: `20a75cbe33d3f0b3f6e14207c8ee301356261e9d8db4b76e6691182bb833ffd8`
- Read at: 2026-12-26T19:26:52Z
- Suites that cannot get an umbrella: `ruvnet/dual-mode`, `ruvnet/flow-nexus`, `ruvnet/github-suite`, `ruvnet/reasoningbank`, `ruvnet/ruflo`, `ruvnet/ruflo-v3`
- Legacy issues: 1 open, 31 closed. 10 of them also hold `ruvnet/agentdb`, where their suite moved.
- Legacy issues with open facts to carry over: none
- Open intake issues under them: none
- Open legacy issues with comments by people: #1833
- Not opened by the watcher's own account: #1034, #1035, #1036, #1037, #1038, #1039, #1040 (by `nova-gaia`)

### Rulings needed

1. May the open legacy issue #1833 of ruvnet/ruflo be settled by reference at the body digest in this packet, and then closed without any edit?
2. May the closed legacy issues #1034, #1035, #1036, #1037, #1038, #1039, #1040, #1574, #1575, #1576, #1577, #1578, #1602, #1603, #1604, #1605, #1606, #1614, #1615, #1616, #1617, #1630, #1631, #1632, #1707, #1708, #1709, #1710, #1760, #1775, #1796 of ruvnet/ruflo stop holding ruvnet/ruflo, at the body digests in this packet?
3. The suite named in issues #1034, #1574, #1602, #1614, #1630, #1707, #1760, #1775, #1796, #1833 has moved to ruvnet/agentdb, so they hold that repository too. Once settled for ruvnet/ruflo, may they also stop holding ruvnet/agentdb? No other legacy issue holds it.

### Steps, in order

| Step | Action | Needs | Undo |
|---|---|---|---|
| 1 | Deploy readers that understand repository envelopes and hold legacy issues. | nothing further | none |
| 2 | Review this packet and run --verify on it. The reviewer must not be its author. | an independent reviewer | none |
| 3 | Approve this repository, these issue numbers and this packet digest, in writing, under founder/. Answer each ruling in this packet. | the founder | withdraw the ruling |
| 4 | Write a reader change that treats exactly the approved issues as settled history, only for the repositories the rulings name, and each only while its body still has the approved digest. An open issue keeps holding. This code does not exist yet. | step 3 | none |
| 5 | Run --verify right before merging that change, with the approved digest as --expect-digest, then merge it. If the digest or an issue differs, stop: a new packet and a new approval are needed. | an independent review of step 4 | revert the pull request; the hold returns |
| 6 | Read the comments people left on #1833 and move any open work to its own issue. | step 5 | none |
| 7 | Close #1833. Change the state only. Do not edit a title, body, label or comment. | step 6 | reopen them; the hold returns |
| 8 | Let the next scheduled run create the one repository umbrella from a fresh poll. | step 7 | close the new umbrella |
| 9 | Check the result: one open umbrella, one finding per suite, every legacy body still at its digest in this packet, and a second run that writes nothing. | step 8 | none |

### Issues

| Issue | State | Opened by | Suite | Proposed version | Registry today | Comments | Body SHA-256 (raw API bytes) |
|---|---|---|---|---|---|---|---|
| #1034 | closed | `nova-gaia` | `ruvnet/agentdb` | v3.25.5 | v3.10.0 (source moved) | 2 | `12cc4405d6321bf9f0f1200d64b0fdfd5618ca9bc6e8507f8ca0e467e1eb1ccb` |
| #1035 | closed | `nova-gaia` | `ruvnet/dual-mode` | v3.25.5 | v3.67.0 (registry is past it) | 2 | `ad5edcbc4f457de44e0d3d2bf8c46f5829b2b6192c2919691a8fb41bb8afec0c` |
| #1036 | closed | `nova-gaia` | `ruvnet/flow-nexus` | v3.25.5 | v3.67.0 (registry is past it) | 2 | `398002c4b5a44d4c73561551abc3020c06fd55565e681c7c54c0fff56f072470` |
| #1037 | closed | `nova-gaia` | `ruvnet/github-suite` | v3.25.5 | v3.67.0 (registry is past it) | 2 | `1dac20350909dea56f8f51af9f60a1d4a7a5d38edc424734a6ea6ba7f16229e5` |
| #1038 | closed | `nova-gaia` | `ruvnet/reasoningbank` | v3.25.5 | v3.67.0 (registry is past it) | 2 | `8b492d04d885c3e0dd0e0ed41cca2b715c5d86db592a574600eddf0194a12f19` |
| #1039 | closed | `nova-gaia` | `ruvnet/ruflo-v3` | v3.25.5 | v3.67.0 (registry is past it) | 2 | `1ba8dc0a6496003a29127cb4bbc97b0d865a5a67bb8279ba6172459501311e55` |
| #1040 | closed | `nova-gaia` | `ruvnet/ruflo` | v3.25.5 | v3.67.0 (registry is past it) | 2 | `fbbb6f0f0fae3f2285d5717ae484283dd27dd2bcaad4e95dbefcb2f7412b785a` |
| #1574 | closed | `github-actions[bot]` | `ruvnet/agentdb` | v3.38.9 | v3.10.0 (source moved) | 1 | `e1bf29e942f0092f48e2a3b3296aae4dfc2f1284817517e529583ee2d3b3e49b` |
| #1575 | closed | `github-actions[bot]` | `ruvnet/dual-mode` | v3.38.9 | v3.67.0 (registry is past it) | 0 | `4548c7f823c866c71e02dfef99a74b270b5b2252101914d7a46f1144b3559f64` |
| #1576 | closed | `github-actions[bot]` | `ruvnet/flow-nexus` | v3.38.9 | v3.67.0 (registry is past it) | 0 | `dcf2bd305994271aff35297e5c79b5838deae4f7fcab0e1887e93873edcfc459` |
| #1577 | closed | `github-actions[bot]` | `ruvnet/github-suite` | v3.38.9 | v3.67.0 (registry is past it) | 0 | `a7e01ce2b0dfc52011a356141f98d8bfaed07517da0259b2068b6222aad0855d` |
| #1578 | closed | `github-actions[bot]` | `ruvnet/reasoningbank` | v3.38.9 | v3.67.0 (registry is past it) | 0 | `08d22f2dc5843f6e02683e989d2a81bd0033f923e4fb6f12964c5a1388c5b351` |
| #1602 | closed | `github-actions[bot]` | `ruvnet/agentdb` | v3.38.16 | v3.10.0 (source moved) | 1 | `95a1a6ce78ec39d33464fcc9e5c443a959c29f7ac43bda448f48857ed0da96d2` |
| #1603 | closed | `github-actions[bot]` | `ruvnet/dual-mode` | v3.38.16 | v3.67.0 (registry is past it) | 0 | `88284fb463aa1148040a8cb9fc46f038bbd298f4e08f704c648ac8ba3662cc85` |
| #1604 | closed | `github-actions[bot]` | `ruvnet/flow-nexus` | v3.38.16 | v3.67.0 (registry is past it) | 0 | `1ae7017d2a087bc8abbffcc7fc1d8fc1b578b3d6ca42d36661cec0271f4b638f` |
| #1605 | closed | `github-actions[bot]` | `ruvnet/github-suite` | v3.38.16 | v3.67.0 (registry is past it) | 0 | `22df50a0f7a18b0cc11dc06b3a05add41d16c7f5cffb78fe8775a2eb734c9987` |
| #1606 | closed | `github-actions[bot]` | `ruvnet/reasoningbank` | v3.38.16 | v3.67.0 (registry is past it) | 0 | `5aa6f4a5d096ec925cf23666a5fce6356a105deffada9fecf5e44cee6372fcd0` |
| #1614 | closed | `github-actions[bot]` | `ruvnet/agentdb` | v3.38.19 | v3.10.0 (source moved) | 2 | `f2acfcf25d2add0939a61aa05370dc1ba6ab33d1d45b110586331b01442b11d9` |
| #1615 | closed | `github-actions[bot]` | `ruvnet/dual-mode` | v3.38.19 | v3.67.0 (registry is past it) | 0 | `6f985ca6ee72646983d5d744f8077e8724b345a8cb86c007f5704eff7b666e0d` |
| #1616 | closed | `github-actions[bot]` | `ruvnet/flow-nexus` | v3.38.19 | v3.67.0 (registry is past it) | 0 | `28e4d4c5d14ce320dd4044f72c14e5a2ad1ae19ab2beda21c9638c7947fa5f0b` |
| #1617 | closed | `github-actions[bot]` | `ruvnet/github-suite` | v3.38.19 | v3.67.0 (registry is past it) | 0 | `f2b18dc8f333d0dd589772a6794c7beee97791fc9c742bf8c4154e88dabbc80c` |
| #1630 | closed | `github-actions[bot]` | `ruvnet/agentdb` | v3.38.20 | v3.10.0 (source moved) | 3 | `e13d588b758b65846259578574b9474de6964681e4955c6cc8dd742cb901e61a` |
| #1631 | closed | `github-actions[bot]` | `ruvnet/dual-mode` | v3.38.20 | v3.67.0 (registry is past it) | 0 | `18d284a4bf998eb3bc0a8af5c8f3f3afed0af26b2c6b8527d86ceba0b912b088` |
| #1632 | closed | `github-actions[bot]` | `ruvnet/flow-nexus` | v3.38.20 | v3.67.0 (registry is past it) | 0 | `ec0c25ff82abdcc4676ae375172a24201865a2b0cd9f6141954dae4d00cba509` |
| #1707 | closed | `github-actions[bot]` | `ruvnet/agentdb` | v3.38.21 | v3.10.0 (source moved) | 1 | `051625bf2be7027568c8d782f7f0b6c5bba3980ff8ad3474176765e4b796c120` |
| #1708 | closed | `github-actions[bot]` | `ruvnet/dual-mode` | v3.38.21 | v3.67.0 (registry is past it) | 1 | `6aac88f8647b52dfe9838b957a2c4809d16a3337f98bb2d0a5d4e48b9d924e3a` |
| #1709 | closed | `github-actions[bot]` | `ruvnet/flow-nexus` | v3.38.21 | v3.67.0 (registry is past it) | 1 | `34a893d0944775c50795941643dad6575fa2784dc9451a236dbb848b007fea8b` |
| #1710 | closed | `github-actions[bot]` | `ruvnet/github-suite` | v3.38.21 | v3.67.0 (registry is past it) | 1 | `c2a8e2faed33092e513367db0829c1aecd5dd791a87fbdc037f816a1af1fae54` |
| #1760 | closed | `github-actions[bot]` | `ruvnet/agentdb` | v3.38.23 | v3.10.0 (source moved) | 1 | `d7c889453cd780e9dcde03385c85f84398d6be4ba80336131acaba12b84e1aeb` |
| #1775 | closed | `github-actions[bot]` | `ruvnet/agentdb` | v3.40.0 | v3.10.0 (source moved) | 1 | `101b41ef0756450682a172598710f91d2a83c9baf901003600f4785788224737` |
| #1796 | closed | `github-actions[bot]` | `ruvnet/agentdb` | v3.41.2 | v3.10.0 (source moved) | 0 | `e9b14b0a288db1a3f30fbde774d207f6694cd8d808c148b5a70d75df3de06e2b` |
| #1833 | open | `github-actions[bot]` | `ruvnet/agentdb` | v3.63.8 | v3.10.0 (source moved) | 32 | `ae62e163b04c2b24057d629ff1024a19982c8180d88a7ad2c5b64707f3ab8d1a` |
