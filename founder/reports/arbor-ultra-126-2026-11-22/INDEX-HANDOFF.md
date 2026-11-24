# INDEX-HANDOFF: Arbor publishes the retrieval index (Skill Ultra #126, unit TREE-INDEX)

- Unit: TREE-INDEX. Repository: `gaia-skill-tree`. Branch `infra/arbor-ultra-126-retrieval-index`, PR (draft) into `dev/arbor-ultra-126`.
- Review: pending orchestrator Terra review (D-056), re-run on the round-2 HEAD. The lane ran no reviewer.
- Review outcome (recorded 2026-11-23, reconciliation; supersedes the line above, which is kept as written): complete, no open blocking finding. Terra X1 PASS at `f025a9644`; X2r and X3r PASS at `448bc2b69`; X4rr PASS at `c16193e04` with no findings (`reviews/TREE-INDEX-c16193e04-terra-X4rr.md`, evidence commit `4f7d00ff8`). Skill Heaven ledger D-060 (2026-11-23) accepted TREE-INDEX as ready for the founder's review; not merged. The "pending" lines under Review rounds are the status at the time each round was written.

## Who did what

| Part | Model and harness |
|---|---|
| Port of the builder to Python, expansions import with provenance, historical parity proof (commits `c333cfa4f`, `5fd6b01f9`) | Earlier lead: Gemini, Antigravity (stopped at a usage cap) |
| Current-revision build, `build_docs.py` wiring, contract file, `plan`/`build`/`check` script, CI path trigger, README (uncommitted at the time, committed unchanged as `f184118b2`) | Earlier lead: Pi Sol `xhigh`, `openai-codex` (stopped at a quota cap) |
| Takeover: re-ran parity, verified the inherited work against the brief, fixed two defects, added tests, handoff | Claude Sonnet 5.5, Claude Code (Claude Team lane) |

## Where it is published, what a consumer reads

- Artifact: `docs/graph/arbor/skill-index.json` (public path `/graph/arbor/skill-index.json`), schema `gaia.skill-index/v2`.
- Contract: `registry/arbor/contracts/skill-index.schema.json` (Draft 7, `additionalProperties: false` at every object level, like the other Arbor contracts).
- Current build (this branch, from Tree `origin/main` 153f6db67): 482 docs, 397 expanded, 2 stale, 46 awaiting classification; `generatedAt` `2026-11-18T00:00:00.000Z`;
  `sourceDigest` = `sourceRevision` = `sha256:5150d7dc74abd21881b4e285fcb070db59576c9d4d11c9b90c59902f5da78992`; file sha256 `24ec7b956f44ba59c8875b032d4f2a6bc938e3cb4cafbf962cf7ba8bede76d1c`.
- Current build after the 2026-11-23 reconciliation (supersedes the line above for the branch HEAD): `dev/arbor-ultra-126` was fast-forwarded to Tree `origin/main` `5e9e12d74`, merged into this branch at `79391f05e`, and the index regenerated at `3122ccbbb` because main changed a consumed named field (`ruvnet/agentdb` `links.github` → `https://github.com/ruvnet/agentdb/blob/2a8115de9ddbc672df4d725069b77228b43af53d/README.md`). Counts unchanged (482 docs, 397 expanded, 2 stale, 46 awaiting classification); `generatedAt` unchanged `2026-11-18T00:00:00.000Z`;
  `sourceDigest` = `sourceRevision` = `sha256:98fa5d524d198d354bab56963dcd793567b37572d6e992f07380ac54d4bf4402`; file sha256 `7c9061609adad746497cc67b3df0d1b6dd3481a5bc44a793a2d9df0555533914`. The diff is those three lines only.

## Byte parity (item 5)

Tree revision `dc07528884a759dbd3668d4a0007469265ab396f` (v8.29.1), same expansions, against Skill Heaven's committed `plugins/skill-heaven/data/skill-index.json`.

```sh
git show dc07528884a759dbd3668d4a0007469265ab396f:docs/graph/named/index.json > <scratch>/named-at-dc07528.json
PYTHONPATH=src python3 scripts/proveArborSkillIndexParity.py \
  <scratch>/named-at-dc07528.json registry/arbor/retrieval/expansions.json \
  <skill-heaven-integration>/plugins/skill-heaven/data/skill-index.json
```

Output (exit 0):

```
Original named projection: sha256:6e6d6513428c6f7654e2098712cd4939c2a4cc7c5c3ccfb3394b984a75b55b10
Reviewed expansions: 10726a6e2a578ca06fb52c8ff08bdd25d1ec98c80dc4708b5546c77f302b45e4
Unfiltered baseline: 949d012e7a2df7aaa58b87fcd1a505feed3077d059bfcbe17584db085f514f77
Published output (no floors or invocation):
  built    70a899a1b04b58f9dc0b941fa274821763a2c87e6cfaedf2c56da26bfd67b861
  baseline 70a899a1b04b58f9dc0b941fa274821763a2c87e6cfaedf2c56da26bfd67b861
Historical wire shape (no floors):
  built    1701898558b863d0a97377811304dae15c3fda00a5172d9598976a6cf5d6f371
  baseline 1701898558b863d0a97377811304dae15c3fda00a5172d9598976a6cf5d6f371
PASS: both byte comparisons; all 400 legacy invocation placeholders accounted for.
```

How to read it. The baseline is reduced independently by regex on its raw bytes (no reserialisation through Tree code):
- "Historical wire shape (no floors)": baseline minus `stats.floor` and `stats.floorCalibration` only. The Tree builder's output with a test-only `invocation: "any"` re-inserted after `links` matches it byte for byte. So the two fields item 6 removes are the only difference of substance.
- "Published output": additionally minus the 400 `invocation: "any"` lines, which item 7 requires the Tree to omit. This is what the production serializer emits, and it matches.

The proof runs the builder with the historical envelope (builder version `skill-index-builder/0.1.0`, `sourceWorkflow` pointing at `docs/graph/named/index.json`, the Tree commit as `sourceRevision`). Production builds use `skill-index-builder/0.2.0` and the content-addressed revision below.

## Build, CI gate, plan command

- Builder: `src/gaia_cli/arborSkillIndex.py` (pure, no disk, network or clock). Port rationale: the Tree's generators are Python, so a port keeps the build in `gaia dev docs` with no Node step in CI and no consumer runtime dependency; parity above is the proof the port is right. Tests: `tests/test_arbor_skill_index.py` (the builder's cases), `tests/test_build_arbor_skill_index.py` (contract, drift, plan, fail-closed, no network).
- Entry points: `python scripts/buildArborSkillIndex.py {build|check|plan}`. `gaia dev docs` builds it as its own `arbor-skill-index` step (after `arbor-projection`) from a freshly generated Class P `registry/named-skills.json`; `gaia dev docs --check` (CI step "Check generated docs" in `validate.yml`) fails on structural drift and only warns on routine trust/date drift (see Review rounds, finding 1).
- CI trigger: `validate.yml` already triggers on `registry/**` and `scripts/**`; this branch adds `docs/graph/arbor/skill-index.json` and `docs/graph/named/index.json` to the push path list. No model call and no network access anywhere in the build.
- Plan: `python scripts/buildArborSkillIndex.py plan [--projection FILE]` prints JSON with `counts` (corpus, current, missing, stale, orphaned) and the ids, expected fingerprint, and stored fingerprint when present. It regenerates a fresh candidate with the Tree's own `generateNamedIndex.py` (never the Class P cache) and prints which input it used. It generates no expansions. Today: corpus 482, current 397, missing 83, stale 2 (`google-deepmind/workflow-skill-creator`, `mattpocock/grill-me`), orphaned 1 (`gaiabot/repo-docs-before-pr`).
- Expansions as Tree data: `registry/arbor/retrieval/{expansions.json,expansions.raw.jsonl,expansions.rejected.json}` are byte copies of Skill Heaven's `packages/core/bench/corpus/` at 75a7c0d (sha256s equal; see `registry/arbor/retrieval/README.md` for who expanded what). Fingerprint rule kept exactly: an expansion belongs to the source text it was generated from; a changed text makes it stale and the skill is published unenriched.

## What U10 must know

- Omitted, by ruling: `stats.floor`, `stats.floorCalibration` (item 6; Skill Heaven's own admission policy), and `docs[].invocation` (item 7: the Tree's named records carry no such field, nothing invented, no named-skill schema change). U10 must not expect `invocation` and must not default it here; the Tree has no fact to give.
- Fields present in v2 and unchanged in meaning: `installable`, `registryOnly`, `stats.unreachable` are legacy link-shape hints, not verified installability.
- `sourceRevision` is not a Git commit. It is `sha256:` + SHA-256 of the normalised named input (consumed fields only, sorted, plus the latest declared `updatedAt` day) and equals `sourceDigest`. It changes when a consumed skill field changes and does not change for other record edits or for expansion-only edits (those still change the artifact bytes, which the CI gate compares). `sourceVersion` is absent (the Tree publishes no version for this input). `generatedAt` is the latest declared `updatedAt` day at UTC midnight, not a build or acquisition time. To bind a copy to a Tree release, read the Tree commit that published the file.
- Staleness: a skill whose held expansion no longer matches its text has `retrieval.stale: true`, `expandedFrom` set, and empty `expansions` and `terms` (the contract enforces this); `stats.staleExpansions` counts them. A skill with no expansion has neither `expandedBy` nor `expandedFrom`. Both are still indexed on their original fields.
- `builder.version` is `skill-index-builder/0.2.0`; `builder.expansion` is `generated` when any doc is enriched.

## Verification (this branch)

- `python3 scripts/buildArborSkillIndex.py check` prints "Arbor skill index is current."
- `python3 scripts/build_docs.py --check` (the command behind CI's `gaia dev docs --check`): exit 0, "Documentation is up to date." The only drift it reports is warn-only and pre-existing (rolling-window trending, badges, adoption evidence); no Arbor path drifts.
- `gaia dev arbor check --require-history`: "Arbor check passed (47 records)". `gaia dev validate`: all gates OK.
- Focused tests: `tests/test_publication_context.py tests/test_build_docs_*.py tests/test_arbor*.py tests/test_build_arbor_skill_index.py`: 173 passed, 2 skipped (Linux-only). Full local suite not run (about 10,500 tests, over an hour serially); CI "Test, Build, and Smoke Test" runs it on the PR. A 620-test subset around workflows, scope, publication context and schemas passed before the final fixes, and the focused set above passes after them.

## Inherited work, kept and undone

- Kept unchanged: the port and parity proof, the expansions import, the contract, `scripts/buildArborSkillIndex.py`, the artifact, `SOURCE_WORKFLOW` now naming `registry/named-skills.json`, the retrieval README.
- Fixed (commit `c564bf406`): the Pi lead rebound `build_named_index` and `build_arbor_projection` with `functools.partial` keyword arguments, which broke `tests/test_publication_context.py::test_production_warning_compatibility_and_strict_worker_refusal` (it stubs every `build_*` as `f(check)`). The fresh Class P candidate is now shared through module state set by `main()`. Undone: the write-mode hard failure the Pi lead added when the arbor step warned; the step stays warn-only like every other generator, while `--check` still fails on any warning or drift.
- Fixed (commit `0a34c1504`): a second, Linux-only consequence of the same change. `tests/test_publication_context.py::test_real_bounded_builders_double_replay_and_surface_corruption` (skipped on macOS, so only CI could show it) calls `build_named_index(False)` outside `main()`. It now falls back to its own temp directory when `main()` has not set the shared candidate, and the original `script.exists()` guard is restored. Smoke-tested standalone on a rehearsal fixture (True, then False).
- Fixed: `tests/test_arbor_skill_index.py` asserted the old `sourceWorkflow` default.
- Added (commit `ac1925633`): `docs-cohesion.yml` Guard B's rarity-reference grep now skips `skill-index.json`. The index tokenises one real skill description (`google-deepmind/gnomad-database`) into the quoted term `"rarity"`, which the guard reads as a reintroduced rarity axis. Terms are derived data pinned by the parity proof, so the guard changes, not the data. It is the one CI-file change outside `validate.yml`.
- Left alone: `.pi/` (tool leftover, never committed).

## Scope and branch check

- No change to any canonical skill record, the named-skill schema, any site page, or Skill Heaven. No new dependency.
- Branch `infra/...` crosses scopes, as ruled (D-050): a red `branch-scope` check on the PR into `dev/arbor-ultra-126` is expected and accepted. `skip-scope-check` was not added.
- `dev/arbor-ultra-126` already existed on the Tree remote (at `origin/main`, 153f6db67); nothing was created.

## What remains for the founder

- Review and merge (integration into `main` is the one gate that must be green); Skill Heaven's U10 then switches to reading the Tree's file.
- The 83 missing and 2 stale expansions are a reviewed data change (a person or an agent), deliberately not done here and never a CI step. The one orphan expansion (`gaiabot/repo-docs-before-pr`) is harmless to the build; remove it in that data change if the skill is gone.
- Decide whether `sourceRevision` should stay a content digest or also carry a release version once the Tree publishes one for this input.

## Review rounds

Round 1: orchestrator `/code-review` of `3baf7a39e` (record: `reviews/TREE-INDEX-3baf7a3-code-review.md`, committed unchanged): changes required, 4 important and 4 nits. All eight fixed, one commit each, each with a test that failed before the fix. Review of the new HEAD: pending orchestrator Terra review (D-056).
*Outcome (recorded 2026-11-23): Terra reviewed the fixed HEAD `f025a9644` in round 2 below.*

| # | Finding | Fix | Commit |
|---|---|---|---|
| 1 | Routine trust churn hard-failed `--check` | `evaluateSkillIndexFreshness` (mirrors `evaluateNamedIndexFreshness`). Warn-only: per-skill `trust.trustNumber`/`trust.grade` and the values derived from named records (`generatedAt`, `sourceDigest`, `sourceRevision`). Hard fail: skills added or removed, any text/tag/link/level/expansion/term/stats change, schema envelope. Write mode republishes exact bytes. Documented in `registry/arbor/retrieval/README.md`. | `ac4234833` |
| 2 | Index failure stopped Arbor publication | Own step `arbor-skill-index`, own stage spec in `publication_context.py`; the Arbor publisher leaves `skill-index.json` alone (no pruning). A failure reports under its own step name with a real message; a missing candidate says the `named-index` step produced none instead of a temp-path `FileNotFoundError`. A failing index leaves edges/runtime published (tested). | `6fd5b7e4d` |
| 3 | Builder output could violate its contract | I read `registry/schema/namedSkill.schema.json`: it **requires** `name`, `contributor` and a `description` of at least 10 characters. So the Tree forbids missing or empty values: the contract is kept, and the builder raises an error naming the skill id (`<id>: named record has no <field> ...`). The old derived contributor (from the id) and the `""` description default are gone. | `a083d39d8` |
| 4 | `trustNumber: null` | Written only when `trustMagnitude` is not null (0 still published); null stays out of the contract. | `42539f774` |
| 5 | Standalone commands read different inputs | Round 1 made `build`, `check` and `plan` read Class P and refuse it when older than `registry/named`; **superseded in round 2 (Terra X2)**, see below. They print `Input: <label> (sha256 <12 hex>)` on stderr; `plan` JSON has an `input` key. The standalone `check` stays exact-bytes. | `f52a1ee88`, `0e0057fc0` |
| 6 | Unbounded `generatedAt` | `futureDatedSkills` names records with `updatedAt` later than today's UTC date: `gaia dev docs --check` and standalone `check` fail, `build`/write mode warn. Bytes are unaffected. | `a31ccaa19` |
| 7 | Rarity-guard exclusion too wide | The grep output is filtered by the exact path `^docs/graph/arbor/skill-index\.json:`; a test runs the real Guard B shell step against fixtures (same-named files elsewhere are still flagged). | `74f3919bd` |
| 8 | snake_case names | camelCase in the three source files and the new tests, plus an AST test (`tests/test_arbor_index_naming.py`). `build_arbor_skill_index` keeps the `build_*` prefix because `build_docs.py` steps and `tests/test_publication_context.py` identify steps by it (existing template). | `8744ef2f2` |

Byte parity after the fixes (same command as above, same inputs): all digests unchanged.
`Published output`: built and baseline both `70a899a1b04b58f9dc0b941fa274821763a2c87e6cfaedf2c56da26bfd67b861`.
`Historical wire shape`: built and baseline both `1701898558b863d0a97377811304dae15c3fda00a5172d9598976a6cf5d6f371`.
Findings 3 and 4 did not move them: every historical record has a contributor, a description and a non-null or absent `trustMagnitude`. The committed current artifact is unchanged (`24ec7b95…6d1c`).

Checks after the fixes: focused set (`tests/test_publication_context.py tests/test_build_docs_*.py tests/test_arbor*.py tests/test_build_arbor_skill_index.py tests/test_docs_cohesion_rarity_guard.py`) 199 passed, 2 skipped; `python3 scripts/build_docs.py --check` exit 0 "Documentation is up to date." (warn-only pre-existing drift only); `gaia dev arbor check --require-history` passed (47 records); `gaia dev validate` OK; `check_ruff.py --base origin/main` passed.

Round 2: Terra review of `f025a9644` by `reviewer-shared`, four slices (records `reviews/TREE-INDEX-f025a9644-terra-X1..X4.md`, committed unchanged). X1 PASS; X2, X3, X4 CHANGES REQUIRED. All findings fixed, one commit each. Review of the new HEAD: pending orchestrator Terra review (D-056).
*Outcome (recorded 2026-11-23): Terra re-reviewed the fixed HEAD `448bc2b69` in round 3 below: X2r and X3r PASS.*

| Slice | Finding | Fix | Commit |
|---|---|---|---|
| X2 | Class P freshness compared mtimes of files that still exist, so a deleted record (or a preserved mtime) left a stale cache accepted | Mtimes are gone. `build`, `check` and `plan` regenerate a fresh candidate with the Tree's `generateNamedIndex.py --no-frontmatter-sync` into a scratch directory (about 7 s, no registry writes, same input as `gaia dev docs`), label it `fresh generateNamedIndex.py candidate`, and surface generator failures with the tail of its output. `--projection FILE` still wins and skips the generator. Test: a Class P holding a record that is gone from the fresh candidate must not reach `build`, `check` or `plan`. Verified on the real tree: identical bytes to Class P, committed index "current". | `0e0057fc0` |
| X3 | `build_arbor_projection` imported `ARTIFACT` from the index builder before `checkStore`/`replay`, so an import-time failure there blocked Arbor | `ARBOR_INDEX_ARTIFACT` is a plain constant in `build_docs.py`, asserted equal to the builder's by a test; index imports live only in `build_arbor_skill_index`. Test: with `buildArborSkillIndex` and `gaia_cli.arborSkillIndex` forced to raise `ImportError`, Arbor still publishes edges; it failed before the fix. | `4b6c125d3` |
| X4 | `test_index_failure_never_blocks_arbor_publication` called the steps directly in a fixed order | New test drives the real `main()` with every other step stubbed: both arbor steps run, in order, in write and check mode, whichever of the two raises, and the failure is reported under its own step name. (It passed on the old code, which was already correct; the old test was the weak one. The old test is kept.) | `73cd2826d` |
| X4 | `test_plan_cli_is_offline_and_writes_nothing` compared file names only | Renamed `..._changes_nothing`: snapshots every file's bytes and mtime, plants a file at the artifact path, and denies `socket.socket` / `create_connection`. Mutation-checked: a write in the plan branch and a socket open both fail it. | `0fe15775b` |

Note on commit granularity: the X4 plan-test strengthening and the X2 fix share one test file; X2 was committed with the weaker plan test first so each commit stands alone. The `subprocess` needle in the network/model-call test now applies only to the pure builder `src/gaia_cli/arborSkillIndex.py`; the standalone script runs the Tree's local generator.

Byte parity after round 2 (same command, same inputs): unchanged. `Published output` `70a899a1…67b861`, `Historical wire shape` `17018985…d6f371`, both equal to baseline.
Checks after round 2: focused set 204 passed, 2 skipped; `python3 scripts/build_docs.py --check` exit 0 "Documentation is up to date."; `gaia dev arbor check --require-history` passed; ruff gate passed; privacy grep clean.

Round 3 (Terra re-review of `448bc2b69`): X2r and X3r PASS (closed); X4r one warning left open (the plan test's network block did not cover the real generator subprocess; records `reviews/TREE-INDEX-448bc2b69-terra-X2r/X3r/X4r.md`, committed unchanged). Fixed in one commit: `tests/test_build_arbor_skill_index.py` now runs the real `buildArborSkillIndex.py plan` as a subprocess, which runs the real `generateNamedIndex.py` subprocess, with a `sitecustomize` shim on `PYTHONPATH` that makes every socket connect, `create_connection` and `getaddrinfo` fail in both processes (chained to any sitecustomize it shadows; a canary test proves subprocesses inherit it). The plan must succeed and leave `docs/graph/arbor/`, Class P and the named mirror byte- and mtime-identical, with `git status` unchanged. Mutation-checked: a socket call and a file write inside `generateNamedIndex.py` each fail it. The test skips only when `registry/gaia.json` is absent (CI builds it first). A static check also asserts `generateNamedIndex.py` has no network or model import. Limit: the shim blocks Python sockets; a child spawned in another language would not be covered, and the generator spawns none. Review of the new HEAD: pending orchestrator Terra review (D-056).

*Outcome (recorded 2026-11-23): Terra X4rr PASS at `c16193e04`, no findings, both prior findings closed (`reviews/TREE-INDEX-c16193e04-terra-X4rr.md`, committed unchanged as `4f7d00ff8`). Skill Heaven ledger D-060 accepted the unit as ready for the founder's review; not merged.*

## Reconciliation update (2026-11-23)

- `dev/arbor-ultra-126` had no commits of its own and was an ancestor of `origin/main`; it was fast-forwarded from `153f6db67` to `5e9e12d74` (no force) so this PR's diff is measured against current main.
- Merge of the integration branch into this branch: `79391f05e` (no conflicts). Index regeneration: `3122ccbbb` (see Current build above).
- Verification at `3122ccbbb`: `python3 scripts/buildArborSkillIndex.py check` → "Arbor skill index is current."; `python3 scripts/build_docs.py --check` → exit 0, "Documentation is up to date." (warn-only drift only: rolling-window trending, badges, named-index adoption evidence with 0 skills updated; no Arbor path drifts; regenerated noise was restored, not committed). In a fresh worktree the first `--check` run fails on the missing gitignored Class P `registry/named-skills.json`; the run after it creates that file is the one reported. Focused tests (`tests/test_arbor_skill_index.py tests/test_build_arbor_skill_index.py tests/test_build_docs_arbor.py tests/test_docs_cohesion_rarity_guard.py tests/test_arbor_index_naming.py tests/test_arbor_committed_store.py`): 80 passed.
- Doc drift corrected in the same PR: `CLAUDE.md` (Curation PR commit set) and `registry/arbor/README.md` said a prestige-only edit changes no generated Arbor file and that no generated timestamp is written. Both are now qualified for `docs/graph/arbor/skill-index.json`, which covers every named skill (added/removed skills and consumed-field changes, including level, hard-fail `--check`; trust number/grade drift is warn-only; a future-dated `updatedAt` fails `--check`), and whose `generatedAt` is the deterministic latest-`updatedAt` day. `.agents/skills/gaia-docs-sync/SKILL.md` was deliberately left unchanged: PR #2492 pins it as an Arbor claim source on mutable main.
- Still the founder's: ratify the new closed Arbor contract `registry/arbor/contracts/skill-index.schema.json` (`gaia.skill-index/v2`); the Guard B exact-path exemption; `sourceRevision` semantics; expansion scope (83 missing, 2 stale, 1 orphan); the merge into `dev/arbor-ultra-126`; and integration → `main` together with gaia-skill-heaven#256.
- Label record (updates the branch-scope note above, which was true when written): `skip-scope-check` was applied to this PR (#2490) at 2026-11-23T18:51:16Z and to #2492 at 18:51:19Z, both by `mbtiongson1`, per the public issue-events API. This campaign's GitHub tool log records no write call between 18:49:57Z and 18:57:03Z, so no agent in this campaign applied it; who applied it outside the campaign cannot be determined from here. With the label present, `Verify branch scope matches changed files` is skipped at the current head, not red. D-050 accepted a red check on PRs into `dev/*` and the PR text reserves the bypass for the founder, so keeping or removing the label is left to the founder.

## Founder decisions A2 and A4 executed (2026-11-24)

Founder decisions of 2026-11-23 (A1 = A, A2 = A, A3 = A, A4 = B on this PR). A1
and A3 need no change. Nothing was merged and no label was changed.

- **A4 = B: clean the 2 stale and the 1 orphan in-sprint, file the 83 missing as
  backlog.** `registry/arbor/retrieval/expansions.json` was regenerated with
  Skill Heaven's `filter-expansions.ts --rank-cutoff none` against the Tree's
  fresh named projection. The tool reproduces the committed bytes against its
  original snapshot. It re-stamps `google-deepmind/workflow-skill-creator` and
  `mattpocock/grill-me`, whose phrasings were reviewed against the current text
  and kept, and drops `gaiabot/repo-docs-before-pr`, whose record is gone
  (`58ce323de`). See the refresh note in `registry/arbor/retrieval/README.md`.
  `plan`: corpus 482, current 399, missing 83, stale 0, orphaned 0. The index
  was rebuilt with `buildArborSkillIndex.py build`: 399 expanded docs, 0 stale.
  The 83 missing are backlog, tracked in #2517.
- **A2 = A, with the founder's note "update lexicon to only ban rarity in
  yggdrasil, not arbor".** `CONTEXT.md` § Rarity and its banned-synonym line now
  scope the ban to the Yggdrasil taxonomy and exclude Arbor (`registry/arbor/**`,
  `docs/graph/arbor/**`). Guard B's rarity grep in `docs-cohesion.yml` now drops
  hits under those two path prefixes instead of the single exact path. The
  approved `docs/graph/arbor/skill-index.json` exemption is covered by that
  scope and its test is kept. `tests/test_docs_cohesion_rarity_guard.py` keeps
  the same-named-file test. The other-references test now uses a non-Arbor path
  (`docs/graph/gaia.json`). It adds a test that Arbor paths are not flagged and a
  test that lookalike paths (`docs/graph/arbor-old/`, `docs/arbor/`,
  `scripts/arbor/`) still are. Both new tests were mutation-checked: the old
  exact-path filter fails the Arbor test, and a prefix without the trailing `/`
  fails the lookalike test. No other lexicon entry was touched.

- **Byte parity after the refresh.** The parity proof above is pinned to Tree
  `dc07528` and the pre-refresh expansions. To re-run it now, pass those
  expansions explicitly:
  `git show bf4b91a0c:registry/arbor/retrieval/expansions.json > <scratch>/expansions-75a7c0d.json`,
  then use that file in place of `registry/arbor/retrieval/expansions.json`.
  Re-run on 2026-11-24: PASS, with the same `70a899a1…67b861` and
  `17018985…d6f371` digests. The refreshed file is expected to differ from that
  baseline (first differing byte at offset 634), because it is stamped against
  the current corpus and no longer holds the removed skill.
- **Test adjusted for the clean-up.**
  `tests/test_build_arbor_skill_index.py::test_stale_expansion_cannot_carry_terms_under_the_contract`
  took its stale doc from the committed index, which now has none. It now builds
  one from an expanded doc in the published stale shape. It asserts that doc is
  valid, then that adding terms makes it invalid. The contract check is
  unchanged.
