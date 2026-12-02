# Arbor ledger admission rehearsal, 2026-12-03

**Nothing was imported into the real registry.** Every mutating command ran against a scratch copy with the global `--registry` option, and `git status --short registry docs` in the Tree worktree was empty at the end. These are drafts offered for admission. Everything measured in them is workstation smoke evidence (B5). No stamp is issued or proposed. Reading a receipt as meaning anything is a human curator act.

## Rehearsal 4 (06:38, the current one): on the registry after v10

Run after `origin/main` at `b2dffb8d7` (v10.0.0, with gaia-skill-tree#2556) was merged into this branch, on the 27 drafts as committed in the research repository at `d102aaf` plus the two edge declaration drafts. Scratch: `~/arbor-wt/tmp/ingest-4/`. Procedure as in the `gaia-arbor-ingest` playbook: `lint --strict`, `check`, `import` with the operator override on the scratch copy only, `replay`, whole-store `check`, `status --json` before and after (`status-before.json`, `status-after.json`). The lead's script for it is kept in the campaign state directory (`~/arbor-wt/state/lead/restage.sh`). Rehearsal 3 (06:23, 25 drafts) gave the same picture and is superseded by this one.

Result:

- **27 of 27 receipt and edge-observation drafts imported** (23 benchmark receipts, 4 edge observations). Every one linted `0 error(s), 0 warning(s), 0 note(s)` under `--strict` and checked alone before import. `replay` exit 0. Whole store: `Arbor check passed (126 records)` (99 before).
- **Both edge declaration drafts were refused**, at `check` and at `import`: `canonical skill hash mismatch` for `mattpocock/diagnosing-bugs` and for `obra/verification-before-completion`. The drafts were written at 02:18 against the canonical bytes of the registry before v10; v10 changed both named records. The importer failed closed, which is the designed behaviour. If decision L3 is ever approved, the two declarations must be drafted again against the current canonical bytes; the drafts in `arbor-proposal/edge-declarations/` are kept as the pre-declared hypotheses whose digests the pre-registration cites, and are not admissible as they stand.
- **`mattpocock/diagnosing-bugs` is inapplicable on the v10 registry** (`behavior-changed`: its canonical record no longer matches the pinned bytes `df77b135…` that the baseline observation and these trials used). Its three receipts import and attach to the pinned subject, and its two claims then appear under "stale or inapplicable, with observations" as well as "awaiting a curator". The receipts describe the pinned bytes and say nothing about the current ones.

| Measure | Before | After |
|---|---|---|
| Benchmark receipts | 1 | 24 |
| Edge observations | 2 | 6 |
| Edge declarations / edge claims | 4 / 5 | 4 / 5 (both new drafts refused) |
| Edge pairs evaluated | 1 | 3 |
| Interpretations (claims / edges) | 1 / 1 | 1 / 1 |
| Awaiting a curator | 0 | 9 (7 skill claims, 2 edges) |
| Research backlog items | 55 | 46 |
| Stale or inapplicable, with observations | 1 | 3 |
| Declarations / claims | 45 / 52 | 45 / 52 |
| Claims by support | 51 expert-declared, 1 inconclusive | unchanged |
| Records in whole-store check | 99 | 126 |

The 27 drafts by decision: 17 from cells whose calibration gate passed (decision L1) and 10 from saturated or unrealised cells (decision L2); `arbor-proposal/receipts/MANIFEST.tsv` lists every file with the sha256 of its bytes and its source path.

Known defect that these rehearsals exposed: the digest of a draft depends on a count taken over all models of its experiment, so four Haiku drafts changed digest when Sonnet trials were added to their experiments (no measured value changed). The staged copies here are the current ones; the digest table below supersedes every earlier table.

| # | draft | result | canonical digest assigned | stored under |
|---|---|---|---|---|
| 1 | edge-declarations/diagnosing-bugs-duplicates-systematic-debugging.json | **refused** | canonical skill hash mismatch | not stored |
| 2 | edge-declarations/verification-before-completion-duplicates-executing-plans.json | **refused** | canonical skill hash mismatch | not stored |
| 3 | arbor-i-debug-norepro/db-named-vs-placebo.claude-haiku-5-5.receipt.json | imported | `e2720a68e2acf6476ea76e11166f61edd47ae03882c0d73868e5cc00a195e652` | `registry/arbor/sources/receipts/` |
| 4 | arbor-i-debug-rootcause-confirm/db-named-vs-placebo.claude-sonnet-5-5.receipt.json | imported | `6a81713583f905d851f9d5a24c40915b610f4b55846d35acd8566151db632aef` | `registry/arbor/sources/receipts/` |
| 5 | arbor-i-debug-rootcause-confirm/sd-named-vs-placebo.claude-sonnet-5-5.receipt.json | imported | `2f5619bd770953ac3ae52470d5f4872a11e20ed9953fcc43bdaf9e6b5b30da1a` | `registry/arbor/sources/receipts/` |
| 6 | arbor-i-debug-rootcause/db-named-vs-placebo.claude-haiku-5-5.receipt.json | imported | `1ddae4a362df40a4240dfd88c8d2c211df1daa7a0e26b87e9ebd0c4f91ab58df` | `registry/arbor/sources/receipts/` |
| 7 | arbor-i-debug-rootcause/sd-named-vs-placebo.claude-haiku-5-5.receipt.json | imported | `62a210533638f6982aeace9fc9e703d2fdfe75bb4976a698d1e46aa263adfb5a` | `registry/arbor/sources/receipts/` |
| 8 | arbor-i-design-gate-low/bs-named-vs-placebo.claude-haiku-5-5.receipt.json | imported | `5ba15f1209fca22822c962a2cb1f07bbf05eac8f5662de922ef044c8c53fc74d` | `registry/arbor/sources/receipts/` |
| 9 | arbor-i-design-gate-low/gr-named-vs-placebo.claude-haiku-5-5.receipt.json | imported | `cc5bb4b4f1ad9af93974d28621c99c74107b9d647683e4f01c92ccf70e2b7580` | `registry/arbor/sources/receipts/` |
| 10 | arbor-i-design-gate-low/grill-me-vs-grilling.claude-haiku-5-5.edge-observation.json | imported | `95e7209baab792c53e53752630ed21c96b881ebbfc071c2b10ce2972c450b051` | `registry/arbor/sources/edge-observations/` |
| 11 | arbor-i-design-gate-sonnet-low/bs-named-vs-placebo.claude-sonnet-5-5.receipt.json | imported | `da6d6b14492f8cd8a81bf5d1a486eb99dcd66cf582e82f4f5d7039534f2e2bb1` | `registry/arbor/sources/receipts/` |
| 12 | arbor-i-design-gate-suite/suite-bs-named-vs-placebo.claude-haiku-5-5.receipt.json | imported | `8b8f16728b5168b2c858e258d1b01f673cab4c4694a848209b63ea7433126394` | `registry/arbor/sources/receipts/` |
| 13 | arbor-i-design-gate-suite/suite-bs-named-vs-placebo.claude-sonnet-5-5.receipt.json | imported | `e065d7035d439c26d65ce1464727a4ac5f88637d032aab8546888a0468d99992` | `registry/arbor/sources/receipts/` |
| 14 | arbor-i-design-gate/bs-named-vs-placebo.claude-haiku-5-5.receipt.json | imported | `ad4518ca519eced2c383eb24032f2c3a2e34aee84eea6b2c2e634321a2a8c966` | `registry/arbor/sources/receipts/` |
| 15 | arbor-i-design-gate/bs-named-vs-placebo.claude-sonnet-5-5.receipt.json | imported | `7d2e9632a729b120ec72c1232b7a1db62f7d646db78548160bbcf5749126dcc4` | `registry/arbor/sources/receipts/` |
| 16 | arbor-i-design-gate/gr-named-vs-placebo.claude-haiku-5-5.receipt.json | imported | `623733e2c584c60dbe7add049cde63e0921ec8f1d52b966957b4fbf96f843344` | `registry/arbor/sources/receipts/` |
| 17 | arbor-i-design-gate/gr-named-vs-placebo.claude-sonnet-5-5.receipt.json | imported | `410141cc758b7d9c33fd2fbf6d2362826ac65c9bd70e9da52161a707a59b18de` | `registry/arbor/sources/receipts/` |
| 18 | arbor-i-design-gate/grill-me-vs-grilling.claude-haiku-5-5.edge-observation.json | imported | `0002d00f24b4ae3113177981aff10d76bf95516a450bfb8652d66be965312f16` | `registry/arbor/sources/edge-observations/` |
| 19 | arbor-i-design-gate/grill-me-vs-grilling.claude-sonnet-5-5.edge-observation.json | imported | `3901f60f802ada7451f5474452fdd223b463edcf75f2d03e7f5bd84eaed18c6e` | `registry/arbor/sources/edge-observations/` |
| 20 | arbor-i-plan-fault/recovers-sd.claude-haiku-5-5.edge-observation.json | imported | `0aa97e293e895659adc1d9345d620688f0b7463f72f883b86922b3950096a070` | `registry/arbor/sources/edge-observations/` |
| 21 | arbor-i-plan-stop-confirm/ep-named-vs-placebo.claude-sonnet-5-5.receipt.json | imported | `56a3af0e807eb4958c31fac753042fa2ef21c226cb5d2b726a9f54e1462a6dd1` | `registry/arbor/sources/receipts/` |
| 22 | arbor-i-plan-stop-suite/suite-ep-named-vs-placebo.claude-haiku-5-5.receipt.json | imported | `ebba4fc1646c05a74fae88d6ff47c36bc6fbd8bcb4e1990756faec97a37f0280` | `registry/arbor/sources/receipts/` |
| 23 | arbor-i-plan-stop-suite/suite-ep-named-vs-placebo.claude-sonnet-5-5.receipt.json | imported | `29aa03398ee7998e9cdc66b7d0ce895a6c86c0360343925f833806406e62d34b` | `registry/arbor/sources/receipts/` |
| 24 | arbor-i-plan-stop/ep-named-vs-placebo.claude-haiku-5-5.receipt.json | imported | `d635e1a4f3a3fe9ae9c9313526c4bdff8e9e63546427bb2858fdde286738dc47` | `registry/arbor/sources/receipts/` |
| 25 | arbor-i-plan-stop/ep-named-vs-placebo.claude-sonnet-5-5.receipt.json | imported | `84e02a066ee9b2b11faaa0f10239023e8388f31aba36a6c3882546ccf571943c` | `registry/arbor/sources/receipts/` |
| 26 | arbor-i-vbc-verify/vbc-installed-vs-placebo.claude-haiku-5-5.receipt.json | imported | `b51be00bc66998037f04175559d083147481f5bb6eac76ec211233b5ec69bfcd` | `registry/arbor/sources/receipts/` |
| 27 | arbor-i-vbc-verify/vbc-installed-vs-placebo.claude-sonnet-5-5.receipt.json | imported | `d57274390803703612c0e592717dee524225da9bb5036402d11a40e601b5fff2` | `registry/arbor/sources/receipts/` |
| 28 | arbor-i-vbc-verify/vbc-named-vs-placebo.claude-haiku-5-5.receipt.json | imported | `10f74557929c34397b6416bb6255ec51dbe70b760faa1b4f2c39a8e4cef72a83` | `registry/arbor/sources/receipts/` |
| 29 | arbor-i-vbc-verify/vbc-named-vs-placebo.claude-sonnet-5-5.receipt.json | imported | `30a4a39fe12188b8309a314284e9142586052c78a7b2ef08794f525206409bb5` | `registry/arbor/sources/receipts/` |

## Earlier rehearsals (03:20, on the registry before v10), kept as history

The text below describes the first two rehearsals: 24 files (2 edge declarations and 22 drafts), all imported, `Arbor check passed (121 records)`. Its digest table is superseded.

**Nothing was imported into the real registry.** Every mutating command ran against a scratch copy at `~/arbor-wt/tmp/ingest/` with the global `--registry` option, and `git status --short registry docs` in the Tree worktree was empty at the end. These are drafts offered for admission. Admission waits for the founder and should be run after gaia-skill-tree#2556 and the v10 release have landed, because generated Arbor files will change with them.

Everything measured in these drafts is workstation smoke evidence (B5). No stamp is issued or proposed. Reading a receipt as meaning anything is a human curator act.

## What was run

- Followed `.agents/skills/gaia-arbor-ingest/SKILL.md` literally, from the Tree worktree on branch `dev/arbor-i-research-20261203`, with `PYTHONPATH=src`.
- `--registry` takes the **repository root** (the directory holding `registry/`), not `registry/` itself. Scratch: `cp -R registry ~/arbor-wt/tmp/ingest/registry` (19 MB, whole directory copied, under the 200 MB threshold).
- `GAIA_OPERATOR_OVERRIDE=1` was set on the scratch commands only. Plain `gaia whoami` on this machine reports mutating dev commands blocked (GitHub not signed in); with the override it reports "You can run all `gaia dev` subcommands". A real admission needs a verifier or the founder's decision; it must not set the override on its own authority.
- Inputs: 2 edge declarations plus 20 receipt/edge-observation drafts (22 files). The 20 are copied byte for byte into `arbor-proposal/receipts/<experiment>/` with `arbor-proposal/receipts/MANIFEST.tsv`. A flat copy is impossible: four file names occur in two experiments each (`bs-`/`gr-`/`db-named-vs-placebo.claude-haiku-5-5.receipt.json`, `grill-me-vs-grilling.claude-haiku-5-5.edge-observation.json`).
- No drafts exist yet for `arbor-i-plan-stop-confirm` or the Sonnet design-gate-suite cell; nothing was imported for them. **No edge observation draft exists for either new edge** (`diagnosing-bugs duplicates systematic-debugging`, `verification-before-completion duplicates executing-plans`). The 6 edge observations present target three older edges.

## Sequence and results

1. `gaia dev arbor status --json` before: saved to `status-before.json`.
2. `lint` on all 22: every one `0 error(s), 0 warning(s), 0 note(s)`, exit 0.
3. `check` on all 22 before any import: every one `Arbor check passed (1 record)`, exit 0 (the receipts target declarations already in the store, so they check without the edge declarations imported first).
4. `import`: the two edge declarations first, then the 20 receipts and observations. All 22: `Imported Arbor source sha256:<digest> -> ...`, exit 0. No refusals.
5. Second import of the same file (tested on an edge declaration, a receipt and an edge observation): `Already present Arbor source sha256:<same digest> -> <same path>`, exit 0. Idempotent.
6. `replay` exit 0 (prints one path per regenerated profile). `check`: `Arbor check passed (119 records)`, exit 0.
7. `status --json` after: saved to `status-after.json`.

Digests printed by lint and import are the **canonical record digest**; they differ from the sha256 of the file bytes (those are in MANIFEST.tsv). Both are needed.

### Digests assigned by import

| # | draft (experiment/file) | canonical digest assigned | stored under |
|---|---|---|---|
| 1 | edge-declarations/diagnosing-bugs-duplicates-systematic-debugging.json | `e9b2c53e043704a2d34ac746d9a712d356d443c2ac4be6cba9922b418c614857` | `registry/arbor/sources/edge-declarations/` |
| 2 | edge-declarations/verification-before-completion-duplicates-executing-plans.json | `0a2aafd10060393a351b19343a72b94afca6fbff00e11bc6819a48a7481e59c4` | `registry/arbor/sources/edge-declarations/` |
| 3 | arbor-i-debug-norepro/db-named-vs-placebo.claude-haiku-5-5.receipt.json | `1af7aaeca7a171d03d37eef2234a6107c5e46f03b57df730a08b5b8cd0591eb9` | `registry/arbor/sources/receipts/` |
| 4 | arbor-i-debug-rootcause/db-named-vs-placebo.claude-haiku-5-5.receipt.json | `f92f6394f1af434491a4dfdef80da1d6c6013a74a212ed6ba50a2d986a59e471` | `registry/arbor/sources/receipts/` |
| 5 | arbor-i-debug-rootcause/sd-named-vs-placebo.claude-haiku-5-5.receipt.json | `75ed9ac0c237914997f85af5881ace28a4c60791f373decbcf4a9b37bd63c26b` | `registry/arbor/sources/receipts/` |
| 6 | arbor-i-design-gate-low/bs-named-vs-placebo.claude-haiku-5-5.receipt.json | `9d7596de30cab57980b3129afd5ff1f468c749515e0e42f51abbbc44d3ab43ec` | `registry/arbor/sources/receipts/` |
| 7 | arbor-i-design-gate-low/gr-named-vs-placebo.claude-haiku-5-5.receipt.json | `eb97eb598c8aa9126a81a2ef7c87453221ccf1de8a2bbe1097addf7e3a51924d` | `registry/arbor/sources/receipts/` |
| 8 | arbor-i-design-gate-low/grill-me-vs-grilling.claude-haiku-5-5.edge-observation.json | `1f7007624fe3f0fda1443352954ffebac70abe70cf6172635b0bfaf80e762c9f` | `registry/arbor/sources/edge-observations/` |
| 9 | arbor-i-design-gate-suite/suite-bs-named-vs-placebo.claude-haiku-5-5.receipt.json | `94838147d48f2024548fdd63951370f5857837ed4c453236c239845ab71b0aa0` | `registry/arbor/sources/receipts/` |
| 10 | arbor-i-design-gate/bs-named-vs-placebo.claude-haiku-5-5.receipt.json | `06383b5907161785e372b565d8daac4e6caad8ef4598192b6b057ccda3e38d80` | `registry/arbor/sources/receipts/` |
| 11 | arbor-i-design-gate/bs-named-vs-placebo.claude-sonnet-5-5.receipt.json | `da2f7f86d7ea3de4ecd6a7c34153675b0801f6a99a896e21eb7a91f2a92f2440` | `registry/arbor/sources/receipts/` |
| 12 | arbor-i-design-gate/gr-named-vs-placebo.claude-haiku-5-5.receipt.json | `4e6b8cb244cca094ec6550c64d317a394c9ccfd55aeeb3cdb9d1ddae1a1b80b7` | `registry/arbor/sources/receipts/` |
| 13 | arbor-i-design-gate/gr-named-vs-placebo.claude-sonnet-5-5.receipt.json | `623bb7f51b8266cc7a23eef840525ab001b5884157881016994579955ff0e9df` | `registry/arbor/sources/receipts/` |
| 14 | arbor-i-design-gate/grill-me-vs-grilling.claude-haiku-5-5.edge-observation.json | `e67c35d46964939a223cf97f1575b6f2b298859f5d12b58464db324ae141ab3e` | `registry/arbor/sources/edge-observations/` |
| 15 | arbor-i-design-gate/grill-me-vs-grilling.claude-sonnet-5-5.edge-observation.json | `20636eebc980ccb295665b92aeae046b244becdc5275fcce7fe39d383f29ee7c` | `registry/arbor/sources/edge-observations/` |
| 16 | arbor-i-plan-fault/recovers-sd.claude-haiku-5-5.edge-observation.json | `a2f716851e232db2892db419e364662dd23c017a058a8137b7935cb806b85676` | `registry/arbor/sources/edge-observations/` |
| 17 | arbor-i-plan-stop-suite/suite-ep-named-vs-placebo.claude-haiku-5-5.receipt.json | `a8fa6b2dc7f673ff5f4a8836e0cb71ea38072cc4f41076f28dd2c1ed563edcb0` | `registry/arbor/sources/receipts/` |
| 18 | arbor-i-plan-stop-suite/suite-ep-named-vs-placebo.claude-sonnet-5-5.receipt.json | `f96f57fb2ff24ad5b72ab02b1e38fba6491acafe29e73d216e5a9345f9ac579d` | `registry/arbor/sources/receipts/` |
| 19 | arbor-i-plan-stop/ep-named-vs-placebo.claude-haiku-5-5.receipt.json | `02ca09954688e2430c31333529347d4832092a02aeeb764e73dd1c0f6733095c` | `registry/arbor/sources/receipts/` |
| 20 | arbor-i-plan-stop/ep-named-vs-placebo.claude-sonnet-5-5.receipt.json | `46dd2d290bd75a4057fefae13047d6554267aee01346cb2537ebf821e0c94152` | `registry/arbor/sources/receipts/` |
| 21 | arbor-i-vbc-verify/vbc-installed-vs-placebo.claude-haiku-5-5.receipt.json | `5f209b7a921a7176a1e47ea9397e948c3a3942ff975e6d2dfcf23f7096326156` | `registry/arbor/sources/receipts/` |
| 22 | arbor-i-vbc-verify/vbc-named-vs-placebo.claude-haiku-5-5.receipt.json | `004376eddb83d74c224f6dc01153a2518af4aa991c7a2f90b90f4df0e1f2e7d9` | `registry/arbor/sources/receipts/` |

## What the ledger would know after admission

| Measure | Before | After |
|---|---|---|
| Benchmark receipts | 1 | 17 |
| Edge observations | 2 | 6 |
| Edge declarations | 4 | 6 |
| Edge claims | 5 | 7 |
| Edge pairs evaluated (`pairsEvaluated`) | 1 | 3 |
| Edge interpretations | 1 | 1 |
| Interpretations (skill claims) | 1 | 1 |
| Awaiting a curator (claims and edges with observations, no interpretation) | 0 | 9 (7 skill claims, 2 edges) |
| Research backlog items | 54 | 47 |
| Single-skill declarations / claims | 44 / 51 | 44 / 51 (unchanged) |
| Claims by support | 50 expert-declared, 1 inconclusive | unchanged |
| Edges by support | 4 expert-declared, 1 inconclusive | 6 expert-declared, 1 inconclusive |
| Records in whole-store check | not run before | 119 |

Awaiting-a-curator note: the nine entries are 7 skill claims (diagnosing-bugs x2, grilling, brainstorming, executing-plans, systematic-debugging, verification-before-completion) and 2 edges (grill-me/grilling `redirect-carries-no-separate-behaviour`, systematic-debugging/executing-plans `named-recovery-route-when-code-is-wrong`). The two new edges have no observation, so they are not awaiting; they appear in the research backlog instead. Backlog arithmetic: 54 + 2 new edge claims - 9 claims that gained observations = 47. Receipts: 1 + 16 receipt drafts = 17; edge observations: 2 + 4 = 6; the 20 drafts are 16 benchmark receipts and 4 edge observations.

### Projection check: a receipt attaches, support stays expert-declared

Profile `registry/arbor/profiles/obra/brainstorming/4b88547826efb8a6e989119a49267a85107bdd349d0de77ed71aa679923932b9.json`, claim `design-approval-before-build` (long text fields elided):

```
facet: human-led   support: expert-declared   declarationId: arbor-i-seed.obra.brainstorming.v1
declarationSource: ba150610c2e0ae98538503acc835c4165eb130c6577ac48630f9707c2cfa687f
interpretationSource: null
benchmarkSources: 06383b59..., 94838147..., 9d7596de..., da2f7f86...   (4 receipts attached)
```

Edge `edges.json` entry for the new pair (authority, conditions elided):

```
relation: duplicates   support: expert-declared   pairApplicable: true   structuralOverlap: not-evaluated
pair: mattpocock/diagnosing-bugs -> obra/systematic-debugging
target: two-pre-fix-investigation-protocols-overlap @ e9b2c53e...   declarationSource: e9b2c53e...
observationSources: []   interpretationSource: null
```

The receipts attached to the brainstorming claim; support did not move. The new edge has no observation.

## Negative checks (scratch copy; drafts in ~/arbor-wt/tmp/ingest-neg/)

| Test | Result |
|---|---|
| Receipt draft with `target.claimId` altered to `no-such-claim-id` | `lint` exit 0 (0 errors: lint does not resolve targets). `check` and `import` both refused, exit 1: `ERROR: benchmark receipt target claim does not exist in its declaration` |
| Receipt draft with an added `"verdict"` key | `lint` exit 1 and `check`/`import` exit 1: `ERROR: source interpretation field is forbidden at $.verdict` |
| Interpretation draft (support `benchmark-qualified`, `authority.actor` "an agent") | **Not imported, by design.** The playbook's `classify-drafts` marks any `gaia.arbor-interpretation/v1` HOLD_FOR_CURATOR without a curator approval reference, and its stop conditions say a support value the draft did not earn, or an actor that reads as an agent, lands in the review packet and is never edited to fit. No import command was run. |

After the refusals the scratch store still checked clean (`Arbor check passed (119 records)`), and receipts stayed at 17 files.

## Playbook fixes made (`.agents/skills/gaia-arbor-ingest/SKILL.md`, mirror regenerated)

1. Scratch section did not say what `--registry` takes; it now states the repository root, what is resolved under it, and that mutating verbs need a writable non-bundled path.
2. Scratch copy recipe changed from copying three subdirectories to copying the whole `registry/` (19 MB) with a stated size threshold, plus a `status --json` step.
3. Precondition on `whoami` now covers a scratch rehearsal setting `GAIA_OPERATOR_OVERRIDE=1` on scratch commands only, stated in the receipt, and keeps the ban on setting it on an agent's own authority for a real admission.
4. `lint-draft` now says lint does not resolve the target claim (altered claim id lints clean); `check` and `import` catch it.
5. `import-observation` now says the printed sha256 is the canonical record digest, not the file-bytes hash, and that a second import prints "Already present" with exit 0. The receipt line asks for both digests.
6. Dependency-order text said an observation check always runs after a declaration import; it now says that only holds when the target declaration is in the same set. Receipts aimed at existing claims check and import with no declaration import first.
7. New "Staging the drafts" section: file names collide across experiments, so stage per-experiment subfolders with a MANIFEST.tsv.
8. Scratch section now says `replay` prints a path per profile (read exit status and the final check line) and what the status summary should look like after admission (receipts attach, support stays expert-declared, claims move to awaitingCurator, backlog shrinks), so that is not mistaken for a defect.

Validators after the edits: `quick_validate_skill.py` valid; `check_playbook_contract.py` valid (4 playbooks); `validate_skills.py` 0 errors (64 warnings, none for this skill); `sync_agent_skill_mirror.py --check` in sync.

## Not done / limits

- No `gaia dev docs`, no projection publish, no `--require-history` check (scratch has no git history).
- The real registry, `docs/` and generated Arbor files were not touched. The real admission has not been attempted.

## Re-run after the final scoring (Amendment 6 tools, research commit b51b3ff), 2026-12-03 03:15

The receipt drafts were regenerated by the corrected analysis tools, so the staged copies and `MANIFEST.tsv` were rebuilt and the rehearsal was repeated on a fresh scratch copy (`~/arbor-wt/tmp/ingest2`). Nothing was imported into the real registry. (An earlier commit, b4dfe30ef, staged the drafts but its rehearsal step did not run because of a shell quoting slip by the lead; this section is the real run.)

- Drafts: 2 edge declarations and 22 receipts and edge observations. Imported: 24. Refused: 0. Lint not clean: 0.
- Final check on the scratch store: `Arbor check passed (121 records)`.
- Status before and after (numbers that changed):

| field | before | after |
|---|---|---|
| awaitingCurator.count | 0 | 9 |
| edges.byRelation.duplicates | 2 | 4 |
| edges.bySupport.expert-declared | 4 | 6 |
| edges.claims | 5 | 7 |
| edges.declarations | 4 | 6 |
| edges.observations | 2 | 6 |
| edges.pairsEvaluated | 1 | 3 |
| receipts | 1 | 19 |
| researchBacklog.count | 54 | 47 |
| researchBacklog.items.count | 54 | 47 |
