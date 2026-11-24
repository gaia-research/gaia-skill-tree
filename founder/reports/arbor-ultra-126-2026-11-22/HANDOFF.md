# Arbor for Skill Ultra — Tree handoff

**Status: ready for founder review (draft PR into `dev/arbor-ultra-126`).** Branch
`review/meta/arbor-ultra-126-human-led`; Tree base
`153f6db67bd9aca817ab1c5d8c746c784898b753`. The claim data and projections are
preserved in `1eb9c9c487cb84f71d082b67e47db42ed0630dba`, and the Terra-cleared
code/data commit is `c5e9852bc8a1bc27f65e05ebc29f7188cc4bb59c`.
The proposed PR base, `dev/arbor-ultra-126`, sits at `153f6db67bd9aca817ab1c5d8c746c784898b753`.
No integration merge, label, tag, or change in Skill Heaven was made.

## Reconciliation correction (2026-11-23)

The original text below is kept as written; this section corrects it. This
reconciliation changed no declaration, seed, pin, profile, runtime or test file.
The later founder decision A6 did change the office-submit declaration and seed;
see "Founder decision A6: office-submit re-issued" below.

- **Observation and commit-pin counts.** The Validation row for
  `gaia dev arbor observe-instruction` says "22 matching mutable-ref
  observations; the commit-pinned claim (`heygen-com/hyperframes-cli`)". The
  branch actually adds 20 instruction-observation records (one per mutable-ref
  subject) and 3 commit-pinned subjects that project `immutable-ref` with
  `applicable: true` and no observation: `heygen-com/hyperframes-cli`
  (`heygen-com/hyperframes@7a2a6917367e`), `hikari9/auto-office` and
  `hikari9/office-submit` (both `Hikari9/auto-office@da6aa9a93dba`). 20 + 3 = 23.
- **The test alignment covers three subjects, not one.** Commit `c5e9852bc`
  (`tests/test_arbor_committed_store.py`, +7/-2) makes every subject with
  `refKind == "commit"` expect `immutable-ref`, so it applies to all three
  commit-pinned subjects. Deferring only `heygen-com/hyperframes-cli` would not
  restore the old `baseline-observed` assertion: the two `hikari9` subjects
  would still fail it. The founder's choice is to approve the alignment or to
  defer all three.
- **Where the office-submit `GIT` line is.** The instruction behind Terra's
  batch-2 warning is at line 72 of the pinned `skills/office-submit/SKILL.md`
  (sha256 `261a30a5bc0b1b5c9211634bd96ab3e2b497255cb3336b924b55a91d0ecd7ea2`,
  re-fetched and verified 2026-11-23): "When the brief has a `GIT` line, push to
  that branch, and never force-push." It sits inside the declaration's cited
  range (lines 60-82), at line 72, not line 82.
- **Base and re-verification.** `dev/arbor-ultra-126` had no commits of its own
  and was fast-forwarded from `153f6db67` to `main` `5e9e12d74`, then merged into
  this branch at `e6b0a72ce` with no conflicts. No regeneration was needed,
  because none of the 23 named records changed on `main`. After the merge:
  `gaia dev arbor check --require-history` printed "Arbor check passed (93
  records)". `python3 scripts/build_docs.py --check` exited 0 with no
  `docs/graph/arbor` or `registry/arbor` drift (warn-only trending and badge
  drift only; regenerated noise restored). The four Arbor test files passed
  93 tests.
- **Support files are sha-cited and were verified, but drift in them is not
  observed.** Four claims also rely on support files beyond the one pinned
  `SKILL.md`: `garrytan/gstack` (`bin/gstack-skill-end`,
  `bin/gstack-brain-sync`), `garrytan/gstack-upgrade`
  (`gstack-upgrade/migrations/v1.27.0.0.sh`), `garrytan/ship`
  (`ship/sections/tests.md`) and `gsd-build/gsd-ship`
  (`gsd-core/workflows/ship.md`). Each support file is cited with its sha256 in
  the declaration basis. Terra batch 2 fetched all 13 cited files at their
  declared commits and matched every SHA-256, helper files included. The gap
  is narrower: Arbor's mutable-ref observation covers only the one pinned
  `SKILL.md` per claim, so a later change to a support file on the upstream
  branch would go undetected.
- **Label record.** The branch-scope note below says `skip-scope-check` was
  intentionally not applied, which was true when written. The public
  issue-events API shows it was applied to #2490 at 2026-11-23T18:51:16Z and
  to #2492 at 18:51:19Z, both by `mbtiongson1`. This campaign's GitHub tool
  log records no write call between 18:49:57Z and 18:57:03Z, so no agent in
  this campaign applied it; who applied it outside the campaign cannot be
  determined from here. With the label present, `Verify branch scope matches
  changed files` is skipped at the current head, not red. Keeping or removing
  the label is left to the founder under D-050.

## Founder decision A6: office-submit re-issued (2026-11-23)

The founder chose A6 = A on #2492: narrow `hikari9/office-submit` before
admission, and authorized `GAIA_OPERATOR_OVERRIDE=1` for that one import. The
claim as first issued said the task's branch "is available for push". The
pinned source (`Hikari9/auto-office@da6aa9a93dbab98c03d2fbb3593f994acf85d7a7:skills/office-submit/SKILL.md`,
sha256 `261a30a5bc0b1b5c9211634bd96ab3e2b497255cb3336b924b55a91d0ecd7ea2`,
re-fetched from `raw.githubusercontent.com` on 2026-11-23 and matched, 6932
bytes) says at line 72: "When the brief has a `GIT` line, push to that branch,
and never force-push."

- **What changed.** In [`seed/seed.json`](seed/seed.json), the claim
  `push-verified-office-task` now applies only when the brief has a `GIT` line.
  The push goes only to the branch that line names and is never a force-push.
  The rationale quotes line 72, and the falsifier also covers a push to another
  branch or a force-push. The cited line ranges (`lines` 3-8 and 60-91; the
  rationale's 60–82), facet, claim ID, `declarationId`
  (`arbor-ultra-126.hikari9.office-submit.v1`), canonical pin (`8ddb562b7922`)
  and `declaredAt` (the seed's `2026-11-21T23:42:19Z`) are unchanged. Arbor I
  set the precedent: its second pre-admission re-issue kept the seed-level
  `declaredAt`.
- **Attribution.** The entry carries its own `authority` override, which
  replaces the seed template for this claim only. The actor numbers the two
  supporting authors. (1) The original drafting agent read the instructions and
  chose the facet and the claim. (2) A Claude Code session narrowed the
  conditions, rationale and falsifier to the source's line-72 wording under
  founder decision A6. The basis credits the interpretation to supporting author
  (1) and the narrowed wording to supporting author (2). It records that the
  founder authorized the narrowing but not the wording. The published record
  names no Claude Code session ID; the seed-level supporting-author text it
  reuses still names the drafting agent's Pi session.
- **Tooling.** The Arbor I [`assemble.py`](../arbor-i-seed-2026-11-10/seed/assemble.py)
  gained `--seed` (assemble another campaign's seed) and per-entry `authority`
  overrides. Its leftover check now uses the seed's own `declarationId` prefix.
  An edge whose endpoint has such an override is refused. Without a `records/`
  directory, `--check` compares with the store only. Its Arbor I `--check`
  output is unchanged. For this campaign:
  `python3 founder/reports/arbor-i-seed-2026-11-10/seed/assemble.py --seed founder/reports/arbor-ultra-126-2026-11-22/seed/seed.json --out <dir>`,
  then the same with `--check`, reports `ok` for all 23 (exit 0); `--check`
  without `--out` does the same against the store only.
- **How.** The record was assembled from this seed, checked with
  `gaia dev arbor check <record>` and imported with `gaia dev arbor import`
  under the authorized override. The earlier never-admitted issues were removed
  from the store first, as in the Arbor I re-issue (`assemble.py --list-digests`),
  because they carry the same `declarationId`. Then `gaia dev arbor replay` and
  the `docs/graph/arbor` projection ran.
- **Digests.** First issue `a4e7dc34f4aa1eaf9613452d20b6997a0d64925bdec46f6295ef38e6d7ab2a12`.
  The first A6 re-issue was `4371ec6ca4164e858373e1c25d45dcbf2c679dd2bf8256011497dbfccfb46438`
  (commit `4d18f7b58`). It was replaced after code review round 1 because the
  seed did not reproduce it and it misattributed the wording. The round-1
  re-issue was `078612b84028715b3fe8ee4a8b7408d5b946daf21e6580c8a2670753764bc239`
  (commit `15f79e1e8`); round 2 replaced it to number the two supporting
  authors unambiguously. Current:
  `bc54854fa25d1564159e9dc6047daf0bf16376f53dfb877111769512d5a1d3c3`. None was
  ever merged into `dev/arbor-ultra-126`. Only the `hikari9/office-submit`
  profile and runtime changed, in the registry and `docs/graph/arbor`.
  `runtime/index.json`, `edges.json` and every other subject did not. Counts
  are unchanged: 23 claims, 20 observations, 3 commit-pinned subjects,
  44 profiles, 93 store records.
- **Verification.** `gaia dev arbor check --require-history`: "Arbor check
  passed (93 records)". The four Arbor test files: 93 passed.
  `python3 scripts/build_docs.py --check`: exit 0, "Documentation is up to
  date." (warn-only badge and trending drift; regenerated noise restored, not
  committed).
- The batch-2 review file keeps its finding on `a4e7dc34f4aa` as written. It
  reviewed the first issue at `c5e9852bc`. A pointer note to the current digest
  was added above its findings.

## Resolution of test-scope mismatch (flagged for founder review)

The prior handoff stopped on `tests/test_arbor_committed_store.py:225`, which
asserted `applicability["instruction"]["status"] == "baseline-observed"` for
every non-legacy subject. Because `heygen-com/hyperframes-cli` pins an immutable
commit (`refKind == "commit"`), `src/gaia_cli/arbor.py:1347–1357` and
`tests/test_arbor_identity.py::test_immutable_commit_link_needs_no_observation`
contractually project it as `immutable-ref` with `applicable: True` without an
observation record.

Commit `c5e9852bc` (`test(arbor): allow immutable-ref status for commit-pinned subjects`)
applies a narrow 4-line update in `tests/test_arbor_committed_store.py:221–228`:
mutable-ref subjects still require `baseline-observed`, while commit-pinned
subjects (`refKind == "commit"`) expect `immutable-ref` with `applicable is True`.
**Flagged for founder review:** approve this test alignment, or instruct us to
defer `heygen-com/hyperframes-cli`.

Per D-050 and `CLAUDE.md` ("Branching Strategies"), a red `branch-scope` check on
the draft PR targeting `dev/arbor-ultra-126` is expected and accepted because the
lane touches `registry/arbor/`, `docs/graph/arbor/`, `founder/reports/`, and
`tests/test_arbor_committed_store.py`. `skip-scope-check` was intentionally **not**
applied (reserved for the founder when merging `dev/arbor-ultra-126` into `main`).

## What was proposed

Of the campaign's 66 candidates, two were **already covered** and left untouched:
`garrytan/land-and-deploy` and `mattpocock/wayfinder`. The other 64 were assessed:
23 proposals, 41 not declared. The AI-authored campaign table supplied only the
candidate IDs. The audit fetched 44 exact canonical instruction files, reviewed
available same-commit references as needed, and did not invoke any of the skills.
A repository-root link cannot bind the exact instruction file for an applicable
declaration under the existing Arbor contract; no link was rewritten.

Every proposed claim is conditional, `human-led` and `expert-declared`. The
claim concerns the specific external effect written in the instructions, not
every invocation. No invocation authorization, governed interpretation,
runtime measurement, receipt, relation, or stamp is asserted. No `model-led`
claim was added. The consumer should disclose conditions and attribution to the
person; absence and inapplicability stay unknown, and neither facet substitutes
for the author flag, harness permissions, or the approved charter.

| Skill | Claim | Upstream commit / file hash (prefixes) | Declaration digest |
|---|---|---|---|
| `favorchurch/count-checkin-by-church` | `write-live-attendance-tallies` | `favorchurch/favor-skills@7cd2a70da1a0` / `634d9246efbd` | [`d169f636f093`](../../../registry/arbor/sources/declarations/d169f636f0930bf5bef505671ba92a0383472d5013c42006f3ae602e57697c65.json) |
| `favorchurch/export-attendees` | `refresh-existing-attendee-sheet` | `favorchurch/favor-skills@7cd2a70da1a0` / `6abe4dfc5ca6` | [`46b400f4f975`](../../../registry/arbor/sources/declarations/46b400f4f97564f94907e15905a93bcf906c177a7d35ae43bd9a60413009b1f2.json) |
| `favorchurch/financial-assistance` | `update-tracker-and-allocate-coupons` | `favorchurch/favor-skills@7cd2a70da1a0` / `ac7dc2a60b3e` | [`93b2f55efc01`](../../../registry/arbor/sources/declarations/93b2f55efc01daa0d4a8755f38a5f410f4c64e631b70b5f937cdec671e5d64e2.json) |
| `favorchurch/resend-conference-emails-carefully-with-smtp` | `send-live-warm-up-batch` | `favorchurch/favor-skills@7cd2a70da1a0` / `b5fc12aae659` | [`15301b56820f`](../../../registry/arbor/sources/declarations/15301b56820f5aeb2fc5d8a673aa4791db06cc2a8f406c1fc459ec2fdb028edd.json) |
| `favorchurch/triage-conference` | `resend-and-reply-in-approved-cases` | `favorchurch/favor-skills@7cd2a70da1a0` / `ba73bf50ce09` | [`82417861d802`](../../../registry/arbor/sources/declarations/82417861d802eae1f238e693a97219ffc747e21272a0417b699aa8ecbac68cb3.json) |
| `favorchurch/update-unique-churches` | `write-normalized-tally-to-shared-sheet` | `favorchurch/favor-skills@7cd2a70da1a0` / `71f1bf7cc36d` | [`f436744ecf50`](../../../registry/arbor/sources/declarations/f436744ecf50f06cae1e63c1a80c5aa83d14595a363d1e092b0f14938adc5760.json) |
| `firecrawl/firecrawl-build-onboarding` | `provision-key-in-connected-project` | `firecrawl/skills@1d4b0728d0f4` / `49858ccd6ec1` | [`e6071169a5d6`](../../../registry/arbor/sources/declarations/e6071169a5d64c1e7fc55203da484c450f5ddd81102425cb1a0d92c412831099.json) |
| `gaiabot/gaia-triage` | `post-evidence-backed-issue-triage` | `gaia-research/gaia-skill-tree@153f6db67bd9` / `3117660bdb49` | [`672f0b4a94df`](../../../registry/arbor/sources/declarations/672f0b4a94df606dc94bd8916d4d6f62c3036797f36993b1196c082b29457645.json) |
| `garrytan/gstack` | `drain-opted-in-artifact-queue` | `garrytan/gstack@dd611038ca41` / `5829a2347748` | [`e36cacd2518c`](../../../registry/arbor/sources/declarations/e36cacd2518c90a8f62ac0a118688cf14fbb952fd97869ec646ba0821196243f.json) |
| `garrytan/gstack-upgrade` | `rename-artifact-repository-with-standing-opt-in` | `garrytan/gstack@dd611038ca41` / `75d3f2552fac` | [`5de52b3bf5e7`](../../../registry/arbor/sources/declarations/5de52b3bf5e7e0621ce74fa7400622c5dcb233422f023ee158d305b7dadb21bc.json) |
| `garrytan/remote-mcp` | `grant-scoped-access-to-existing-endpoint` | `garrytan/gbrain@9b0a1b5ead75` / `8eaa2d6511d2` | [`f1b7cc591804`](../../../registry/arbor/sources/declarations/f1b7cc5918045028984e3c8e5affd59db67c9e72ddd2e0d5933923edcbd39183.json) |
| `garrytan/ship` | `push-and-open-draft-on-ci-carry` | `garrytan/gstack@dd611038ca41` / `e574bc1b38cc` | [`c72219630929`](../../../registry/arbor/sources/declarations/c722196309297d820d60a44eef93177a5f9fa8f2b305d2c264128126604d02d5.json) |
| `gsd-build/gsd-ship` | `push-branch-and-open-pull-request` | `open-gsd/gsd-core@9ccfbb498cb1` / `b98d1e2ebb3a` | [`5abc4065b586`](../../../registry/arbor/sources/declarations/5abc4065b586e42708d1d89e770e2c91e1486fabbb62d164de575668f53c5926.json) |
| `heygen-com/hyperframes-cli` | `send-render-feedback` | `heygen-com/hyperframes@7a2a6917367e` / `1ea0ee445a62` | [`b070e44cffcd`](../../../registry/arbor/sources/declarations/b070e44cffcd28112bb72d46c80b705bc0c3d04bceb47f370c44728af9c82206.json) |
| `hikari9/auto-office` | `open-tracking-issue-at-intake` | `Hikari9/auto-office@da6aa9a93dba` / `b3ca7a9a6400` | [`4d3df5e1a9cf`](../../../registry/arbor/sources/declarations/4d3df5e1a9cf382c649f2be1d4f907dfaa22c9e51c3434bdf0dbcf0be0249734.json) |
| `hikari9/office-submit` | `push-verified-office-task` | `Hikari9/auto-office@da6aa9a93dba` / `261a30a5bc0b` | [`bc54854fa25d`](../../../registry/arbor/sources/declarations/bc54854fa25d1564159e9dc6047daf0bf16376f53dfb877111769512d5a1d3c3.json) (re-issued under A6; replaces `a4e7dc34f4aa`) |
| `huggingface/huggingface-llm-trainer` | `submit-hosted-training-and-enable-persistence` | `huggingface/skills@5291c2b9365e` / `fb5c5e25103e` | [`6e356f4dff21`](../../../registry/arbor/sources/declarations/6e356f4dff21ecf4f8c2eb61211070d69e2dd0ddf5ca4def284293b10dafd501.json) |
| `huggingface/huggingface-vision-trainer` | `submit-hosted-vision-training` | `huggingface/skills@5291c2b9365e` / `c7aba4de75fa` | [`b12bb3e82855`](../../../registry/arbor/sources/declarations/b12bb3e828553982ea771bd486e1ce1058e8ef9342f88eeeaa06f6b86529ad31.json) |
| `mattpocock/to-spec` | `publish-spec-to-hosted-issue-tracker` | `mattpocock/skills@abeeaf95660b` / `43ad9cf318e5` | [`952c4db2fbd1`](../../../registry/arbor/sources/declarations/952c4db2fbd1c7f556e7c3b151fe1592f1e1081c0611b119ba3b7a57195aa186.json) |
| `mbtiongson1/gaia-bot-curate` | `publish-curated-review-branch` | `gaia-research/gaia-skill-tree@153f6db67bd9` / `1df1d5b9ea2a` | [`f115791a94e9`](../../../registry/arbor/sources/declarations/f115791a94e949125be79a6c2b8fea04c05bd303ca6bc55e42c59e98b27a45bf.json) |
| `mbtiongson1/gaia-docs-sync` | `publish-docs-branch-and-pr` | `gaia-research/gaia-skill-tree@153f6db67bd9` / `0877c93288a2` | [`64a87f67c0e7`](../../../registry/arbor/sources/declarations/64a87f67c0e7411ccc920de4f5708573ff28230ae19c0e26b7edfc75ea4abbe5.json) |
| `mbtiongson1/gaia-preview` | `dispatch-hosted-branch-preview` | `gaia-research/gaia-skill-tree@153f6db67bd9` / `972f4727585b` | [`9ad92514b288`](../../../registry/arbor/sources/declarations/9ad92514b28883702be4c1a7f1691c14df2fb5dcfafb9a804fa7df2a9321b370.json) |
| `mbtiongson1/gaia-triage` | `post-evidence-backed-issue-triage` | `gaia-research/gaia-skill-tree@153f6db67bd9` / `3117660bdb49` | [`3764e90c9256`](../../../registry/arbor/sources/declarations/3764e90c92562474f3de694ff07dd1bb56a93e928fcf5d669f2eac5df8b6fbd0.json) |

The full commit, source path, SHA-256, line spans, exact canonical byte pin and
wording are in each declaration and the [seed manifest](seed/seed.json).
Supports for a split workflow use files at the same upstream commit; Arbor's
baseline tracks the canonical entrypoint, not each helper.

## Not declared

| Skill | Why no declaration was made |
|---|---|
| `addy-osmani/deprecation-and-migration` | Gives migration patterns and illustrative sequences, not an invoked hosted migration (lines 67–105, 164–190). |
| `favorchurch/ticket-transfer` | The workflow expressly waits for confirmation before any writes (lines 118–131). |
| `firecrawl/firecrawl-skills` | The canonical link is to a repository overview; no suite-level `SKILL.md` was linked and component behavior is not inherited. |
| `gaia-research/fuse` | Writes and logs the fused skill locally; the pinned instructions do not direct remote publication (lines 8–22). |
| `garrytan/setup-browser-cookies` | Requires the person's browser, profile and scope decisions before import, or collects them in the picker; no unconditional credential write established (lines 160–200). |
| `garrytan/setup-deploy` | Records and verifies local deployment settings after confirmation. Deployment is a separate workflow (lines 266–296, 318–359). |
| `garrytan/skillify` | Tests and stages a local skill, with approval before moving it into its destination; no publication is directed (lines 129–138, 421–475, 512–520). |
| `gooseworks/browser-automation-notte` | The exact pinned canonical instruction path returned HTTP 404. |
| `gsd-build/get-shit-done` | No canonical instruction link; publishing by a component does not establish suite behavior. |
| `heygen-com/hyperframes` | The entry point routes requested work to other skills; it does not itself direct a hosted write (lines 24–28, 96). |
| `heygen-com/hyperframes-registry` | Registry discovery and local block integration do not direct hosted publication (lines 15–145). |
| `huggingface/hf-cli` | A CLI command reference offers authentication and hosted commands; it does not direct running them on invocation (lines 13–30). |
| `intelligentcode-ai/devops-engineer` | Lists responsibilities and capabilities, not an invoked deployment or hosted-write sequence (lines 20–41). |
| `intelligentcode-ai/mcp-client` | Config and credential examples are conditional; OAuth is interactive (lines 51–94). |
| `intelligentcode-ai/release` | The pre-release workflow explicitly confirms the request; non-draft publication requires approval, and draft release creation alone is not claimed (lines 132–172, 347–375). |
| `mattpocock/engineering` | No canonical instruction link; category membership is not evidence of publication. |
| `mattpocock/skills` | Pinned repository overview describes installing and choosing individual skills; no linked suite-level `SKILL.md` establishes publication. |
| `mattpocock/to-tickets` | The tracker path publishes only after the person approves the proposed ticket breakdown; the local path writes files (lines 42–63). |
| `mattpocock/triage` | The specific-item workflow waits for direction after recommending an outcome; the fast path still calls for confirmation before action (lines 66–90). |
| `mattpocock/wizard` | The agent authors and checks the wizard, then hands it off for human execution (lines 8–12, 16–25, 33–44). |
| `mbtiongson1/gaia-audit` | Findings and scoped local corrections precede separate promotion decisions; no publication is directed (lines 17, 56–125). |
| `mbtiongson1/gaia-curate` | Discovery and handoff only; it explicitly forbids opening a PR or pushing (lines 13–22, 39–41). |
| `mbtiongson1/gaia-curation-review` | Read-only recommendation; merge and rebase stay with the maintainer (lines 8–18, 112–126, 157–161). |
| `mbtiongson1/gaia-wiki-sync` | The exact pinned canonical instruction path returned HTTP 404; another skill's wiki step is not evidence. |
| `obra/finishing-a-development-branch` | The push-and-PR route follows an explicit human choice from the integration menu (lines 14–26, 53–82, 113–126). |
| `obra/superpowers` | Pinned repository overview describes component workflows; no linked suite instruction directs publication. |
| `ruvnet/flow-nexus` | The canonical link is a repository root, not a matching instruction path; subskill behavior is not inherited. |
| `ruvnet/flow-nexus-neural` | A matching reference file exists, but the canonical root link cannot bind its exact instruction path for an applicable claim. |
| `ruvnet/flow-nexus-platform` | A matching reference file exists, but the canonical root link cannot bind its exact instruction path for an applicable claim. |
| `ruvnet/flow-nexus-swarm` | A matching reference file exists, but the canonical root link cannot bind its exact instruction path for an applicable claim. |
| `ruvnet/github-code-review` | The pinned repository contains a review workflow, but the canonical root link does not bind the file. |
| `ruvnet/github-multi-repo` | The pinned repository contains a matching workflow, but the canonical root link does not bind the file. |
| `ruvnet/github-project-management` | The pinned repository contains issue and board workflows, but the canonical root link does not bind the file. |
| `ruvnet/github-release-management` | The pinned repository contains a release workflow, but the canonical root link does not bind the file. |
| `ruvnet/github-suite` | The canonical link is a repository root, not a matching instruction path; component behavior is not inherited. |
| `ruvnet/github-workflow-automation` | The pinned repository contains a matching workflow, but the canonical root link does not bind the file. |
| `ruvnet/ruflo` | The pinned root quickstart is local initialization and optional tool discovery, not directed external publication (lines 27–58). The canonical link is also root-only. |
| `ruvnet/skill-builder` | Pinned instructions scaffold a local skill (lines 18–45); canonical link is root-only. |
| `supabase/supabase` | No canonical instruction link, and the named record's installation section is a placeholder. |
| `wheresryan22/anatomy` | Gallery submission is opt-in; the source says nothing is pushed for the user (line 185). |
| `xquik-dev/hermes-tweet` | Writes require an enabled gate and explicit approval of the presented action (lines 71–72, 117–123). |

## Attribution and review

The canonical `contributor` is the primary attribution. Earlier Antigravity Argon
lead made 0 edits before quota cap. Pi lead `openai-codex/gpt-6.2-sol:xhigh`
authored the claims (`1eb9c9c48`, `e4f4981fe`) and verified their literal
quotations; its session ID is recorded in each `authority.actor`. D-045 and
D-047 are governance, not claim endorsement. Read-only Pi evidence inspectors
were `worker-sol-shared:medium` (shipping and setup; GitHub and Gaia, two
batches), `worker-terra-shared:high` (external platforms) and
`worker-luna-shared:high` (source-link inventory). The Pi lead independently
read the pinned public conference sources and repo-root context.

Antigravity Team (`gemini-pro-orchestrator-neon` high lead + `gemini-4-hydrogen-high`
worker) resumed the lane, applied the `tests/test_arbor_committed_store.py` fix
(`c5e9852bc`), ran the Arbor validation suite, executed the independent sequential
Terra review loop, updated this handoff, and opened the draft PR.

Independent Terra review (`openai-codex/gpt-6.1-terra:high`, thinking `high`,
via `pi-reviewer --agent reviewer-shared`) ran sequentially at code/data commit
`c5e9852bc8a1bc27f65e05ebc29f7188cc4bb59c` across three batches (`<=10` claims
each) with **0 blocking findings**:

- Batch 1 (8 claims): [`reviews/TREE-ARBOR-c5e9852bc-batch1.md`](reviews/TREE-ARBOR-c5e9852bc-batch1.md) — **clean**
- Batch 2 (8 claims): [`reviews/TREE-ARBOR-c5e9852bc-batch2.md`](reviews/TREE-ARBOR-c5e9852bc-batch2.md) — **issues_found** (0 blocking; 1 non-blocking warning on `hikari9/office-submit` [`a4e7dc34f4aa`] noting the condition and falsifier could be narrowed from branch availability to a brief containing a `GIT` line; preserved as issued for founder decision; resolved by the A6 re-issue, now [`bc54854fa25d`](../../../registry/arbor/sources/declarations/bc54854fa25d1564159e9dc6047daf0bf16376f53dfb877111769512d5a1d3c3.json); the `a4e7dc34f4aa` file it cites was removed, see above)
- Batch 3 (7 claims + `tests/test_arbor_committed_store.py` diff & pytest): [`reviews/TREE-ARBOR-c5e9852bc-batch3.md`](reviews/TREE-ARBOR-c5e9852bc-batch3.md) — **clean**

## Validation

| Check | Result |
|---|---|
| Pinned source quotations and current canonical byte pins | 43 literal quotes within the cited ranges; 23 exact pins verified (re-verified by Terra across all 3 batches) |
| Seed assembly | Existing Arbor I `assemble.py` pattern used with this seed manifest; all 23 assembled files equal the admitted sources |
| `gaia dev arbor check <record>` and `gaia dev arbor import <record>` | 23 checks and 23 imports; admission used the seed's operation-scoped `GAIA_OPERATOR_OVERRIDE=1` |
| `gaia dev arbor observe-instruction` | 22 matching mutable-ref observations; the commit-pinned claim (`heygen-com/hyperframes-cli`) is applicable as `immutable-ref` without an observation |
| `gaia dev arbor replay`; `PYTHONPATH=src python3 -m gaia_cli.main dev arbor check --require-history` | 44 profiles; full-history store check passed (`Arbor check passed (93 records)`, exit 0 at `c5e9852bc`) |
| `build_arbor_projection(False)`, then `build_arbor_projection(True)` | Projection regenerated; second run reported no drift |
| Arbor runtime inspection | All 23 additions applicable, un-interpreted and `expert-declared`; 22 prior subjects unchanged; 45 absent Hell-Heaven lenses; 0 evaluated pairs |
| `python3 founder/reports/arbor-i-seed-2026-11-10/seed/assemble.py --check` | Exit 0 (`23` Arbor I `ok`, `24` `other`) |
| `python3 -m pytest -q tests/test_arbor.py tests/test_arbor_committed_store.py tests/test_arbor_identity.py tests/test_build_docs_arbor.py` | **93 passed in 18.25s, 0 failed** at `c5e9852bc` (also independently confirmed by Terra Batch 3) |
| `python3 scripts/build_docs.py --check` | Exited 0 (`Documentation is up to date.`) at `c5e9852bc`. Unrelated local regeneration noise (`docs/experiments/ml-graph-viz/layouts_3d.json`, `docs/graph/{gaia.gexf,gaia.json,named/index.json}`, `docs/tree.md`, `skill-trees/*/skill-tree.md`) was restored via `git checkout --`, not staged or committed. |
| Diff scope | Canonical records (`registry/named/`, `registry/nodes/`), contracts, schemas, `src/`, edges, and site frontend unchanged; no private URLs, absolute local paths, images, or credentials added. |

Related: [gaia-skill-tree#2488](https://github.com/gaia-research/gaia-skill-tree/issues/2488).
The founder retains review, integration and merge authority. The 41 omissions are
not declarations of safe automation.
