# PR reconciliation round — handoff (2026-11-23)

**Status: DECISIONS EXECUTED; RELEASE v9.5.1 PUBLISHED (2026-11-24); see §9.** The founder decided all 34 cards on 2026-11-23, recorded verbatim in FOUNDER_DECISIONS.md. §9 records what was executed and what still needs the founder. Sections 1–8 are the original 2026-11-23 handoff and are kept as written.

- **Founder review packet** (Artifact, choices are saved to it): see the link in PR #2506 and in the session report.
- **Choices record:** [`founder/reports/pr-reconciliation-2026-11-23/FOUNDER_DECISIONS.md`](../../reports/pr-reconciliation-2026-11-23/FOUNDER_DECISIONS.md). Choices are recorded there verbatim before anything is acted on.
- **This handoff:** PR #2506 (`claude/gaia-skill-tree-reconcile-w6vakl`, draft), head given in the PR.

## 1. What was asked, and the authority envelope

Reconcile all open PRs against the latest `origin/main` (`5e9e12d7`): preserve legitimate work, eliminate duplication, and take each PR to its furthest authorized state.

The rules applied throughout:

- **Branch handling.** Integrate by merge, never rebase. No force-push. Nothing pushed to `main`.
- **Gates honoured, none passed:** frontend, schema, evidence, trust, production, release and integration-to-`main` founder gates. No variable activation, pilot closures, upstream writes, release publication, merges or closures.
- **Reviewer.** The independent reviewer named by the rulings (Terra Shared via `pi-reviewer`) does not exist in this harness. Independent Claude reviews were run and are labelled supplementary, not substitutes.

## 2. Method and receipts

### Bootstrap

- Loaded `/gaia-orchestrator` and read CLAUDE.md, AGENTS.md, META.md, GOVERNANCE.md and `founder/ORCHESTRATOR.md`.
- **Skill Hell (`high`).** The Skill Heaven plugin's MCP is not registered in this harness, so the bundled `plugins/skill-heaven/mcp/skill-summon.mjs` (gaia-skill-heaven `cc8888d`) was driven over stdio with `surface: "hell"`.
  - The tree's committed retrieval index (generated 2026-10-30) predates the tstack intake (2026-11-17), so queries against gaiaskilltree.com returned `below_floor`.
  - `source: "t3dotgg/tstack"` summoned `modernize`, `takeover`, `babysit-pr`, `full-send` and `full-stop`. All five were safety-checked before use.
  - Two parts of those skills were overridden by repository rules: their rebase/`--force-with-lease` guidance became merge-not-rebase, and `full-send`'s merge grant does not apply here. `sol-loop` and `council` were not used.
- **Shallow checkout.** The shared checkout was shallow (26 boundaries), which made ancestry checks and merge bases unreliable. It was unshallowed (`git fetch --unshallow`) before any executor merged anything.

### Phases

1. **Investigation (read-only).** One investigator per PR group, each followed by an adversarial verifier that re-checked SHAs, CI logs, threads and supersession claims against live state. All seven verdicts agreed with the dispositions, with corrections; see §5.
2. **Execution.** Each item ran in its own worktree, followed by an independent read-only review and one bounded fix round where needed.
3. **Tech-debt filing.** Candidates were deduplicated, then filed as #2495–#2505, #2508 and #2510.

## 3. PR table

| PR | Original SHA | Final SHA | CI at final | Review | Action | Merge/close evidence | Blocker |
|---|---|---|---|---|---|---|---|
| [#2468](https://github.com/gaia-research/gaia-skill-tree/pull/2468) | `644d6c3a` | `644d6c3a` | Stale reds. All fixed on `main` (`5b05b7bc`, `802f8d4c`, `37882d3d`, `1858ab78`) | 0 reviews | CLOSE proposed (delivered) | Head is an ancestor of `main` via #2487 merge `5af59020`. [Proof comment](https://github.com/gaia-research/gaia-skill-tree/pull/2468#issuecomment-7110986710) | Founder U1 |
| [#2469](https://github.com/gaia-research/gaia-skill-tree/pull/2469) | `6bed0edf` | `6bed0edf` | Branch scope red (moot) | 0 reviews | CLOSE proposed (delivered) | Head is an ancestor of `main` via #2487. On `main` all three schema mirrors are blob `956dfac5`; the PR head has `a9a989bf`, and the difference is the later #2473 additions. [Proof comment](https://github.com/gaia-research/gaia-skill-tree/pull/2469#issuecomment-7110988876) | Founder U1, U2 (two-Core approval gap) |
| [#2493](https://github.com/gaia-research/gaia-skill-tree/pull/2493) | `643da4df` | `643da4df` (not pushed; scope pin kept) | Green; branch scope skipped under the founder's SHA-pinned exception | Terra PASS-with-conditions at `9ebfc47f`. Delta to `643da4df` unreviewed | HOLD. Staging-off equivalence proven (4,624 env combinations). [Live-evidence comment](https://github.com/gaia-research/gaia-skill-tree/pull/2493#issuecomment-7110992860) | Not superseded. It amends #2487's scheduled-weekly refusal | Founder W1–W3, U3; Terra (X1); X2 |
| [#2494](https://github.com/gaia-research/gaia-skill-tree/pull/2494) | `f4dabafb` | `f4dabafb` (not pushed; scope pin kept) | Green; branch scope skipped under the pin | Terra NOT READY at `6e1a1cac`. `f4dabafb` unreviewed by Terra | HOLD. Hardening stacked in #2507. [Findings comment](https://github.com/gaia-research/gaia-skill-tree/pull/2494#issuecomment-7111429209), [head update to `dd05be71`](https://github.com/gaia-research/gaia-skill-tree/pull/2494#issuecomment-7113691360) | Not superseded. Conflicts with `dev/steward-continuation-2026-11-23` in 3 executor files | Founder S1–S4; Terra (X1); X2 |
| [#2507](https://github.com/gaia-research/gaia-skill-tree/pull/2507) (new, stacked on #2494) | — | `954443aa` | Green at `dd05be71` (11 success, 1 skipped, branch scope passed). CI for `954443aa` (message, docstring and test-pin nits only) was running at hand-off | Independent Claude reviews: `d68c5423` PASS-with-nits → `dd05be71` (authorization re-checked before the marker; numeric attempt order; docs); `dd05be71` PASS-with-nits → `954443aa`. 1018 issue-hygiene tests pass | Fixes R4 (concurrent recover → duplicate marker), R6 (stale-checkout authorization; approval = record on `main`), R7 (unpinned ledger remote). Docs drift fixed. Spec digest `13d2099a…ef9e` and pilot-b record unchanged | Stacked into #2494's branch | Founder S1, S2; Terra (X1) |
| [#2436](https://github.com/gaia-research/gaia-skill-tree/pull/2436) | `de63aa10` | `4fd98f7e` | Green (11 success, 2 skipped) | Terra issues_found at `610d9c16`, now repaired. Independent Claude review: PASS-with-nits; nits fixed in `4fd98f7e` | MODERNIZE. `main` merged (`c6fbdfe3`, 0 conflicts). Terra F1 and F2 fixed. F3 resolved by folding the parameters into prose, so the PR is copy-only and no longer frontend-gated. Routine prompt now merges instead of rebasing, with a words-only rule. Title updated to 071–080. [Repair comment](https://github.com/gaia-research/gaia-skill-tree/pull/2436#issuecomment-7110692916), [retarget to `4fd98f7e`](https://github.com/gaia-research/gaia-skill-tree/pull/2436#issuecomment-7110861496), [routine warning](https://github.com/gaia-research/gaia-skill-tree/pull/2436#issuecomment-7113690865) | #2491 directive: conditional on independent review, branch currency and checks | **D0 first (§4)**; Terra re-review at the current head (X1); founder D1–D3 |
| [#2479](https://github.com/gaia-research/gaia-skill-tree/pull/2479) | `98d42c48` | `98d42c48` (bot-owned; not touched) | CodeQL green; 11 PR workflows `action_required` | 0 reviews | HOLD. Content fresh: 187 of 201 files differ only in version/date stamps, and the other 14 are rolling trending and `layouts_3d` artifacts. `build_docs --check` passes. It also overlaps #2436 on 8 `docs/en` version stamps and #2509 on `docs/reports/index.html`. Cause is a `RELEASE_PAT` fallback (#2496). [Status comment](https://github.com/gaia-research/gaia-skill-tree/pull/2479#issuecomment-7110996195) | Only `Schema + DAG + Integrity Checks` and `Verify branch scope` are ruleset-required | Founder R1–R4 (timing, version, PAT, #2509 order); run approval at the final head |
| [#2509](https://github.com/gaia-research/gaia-skill-tree/pull/2509) (bot, opened 19:54Z during this round) | `a7c2b948` | `a7c2b948` (bot-owned; not touched) | CodeQL green; 7 PR workflows `action_required` (same cause as #2479) | 0 reviews | HOLD. Weekly content-engine report 2026-48; direct child of `main`, 4 files. [Status comment](https://github.com/gaia-research/gaia-skill-tree/pull/2509#issuecomment-7113695725) | Precedent: 2026-47 reached `main` via #2491 | Founder R4. Its `feat(...)` title forces 9.6.0 if it merges before #2479 |
| [#2455](https://github.com/gaia-research/gaia-skill-tree/pull/2455) | `40cb03d6` | `b9e56865` | Green (17 success, 4 skipped; branch scope skipped by the pre-campaign 2026-11-14 label) | Independent Claude review: PASS-with-nits | MODERNIZE. `main` merged; the 17 generated conflicts were regenerated with `gaia dev docs`; the silent trending revert from `40cb03d6` was undone. 29 files; source blobs byte-identical | Not superseded. Overlaps #2479 on 11 generated paths | Founder C1–C5 (2026-11-14 HOLD, provenance fields, rulings record, intake close) |
| [#2490](https://github.com/gaia-research/gaia-skill-tree/pull/2490) | `4f7d00ff` | `bf4b91a0` | Green; branch scope skipped (label applied 18:51Z, outside this campaign) | Terra X1/X2r/X3r/X4rr PASS (prior lane). Independent Claude review: issues → fixed | MODERNIZE. Base `dev/arbor-ultra-126` fast-forwarded `153f6db6`→`5e9e12d7`; merged (`79391f05`); skill index regenerated (`3122ccbb`, sha256 `7c906160…`); CLAUDE.md and `registry/arbor/README.md` drift qualified; stale review status corrected. [Comment](https://github.com/gaia-research/gaia-skill-tree/pull/2490#issuecomment-7113689234) | Not superseded | Founder A1–A4, A8, A9; Terra for the post-X4rr delta (X1); merge into `dev/arbor-ultra-126` |
| [#2492](https://github.com/gaia-research/gaia-skill-tree/pull/2492) | `52c14483` | `027cd10b` | Green after re-run (13 success, 4 skipped). Attempt 1 of run 45248114337 failed on the #2510 flake; attempt 2 passed at 20:50Z. Branch scope skipped (label 18:51:19Z, §5) | Terra batches 1–3 (prior lane). Independent Claude review: issues → fixed | MODERNIZE. Merged base (`e6b0a72c`, no regeneration, `arbor check` 93 records). Counts corrected to 20 observations + 3 commit-pinned. Support-file verification recorded. [Comment](https://github.com/gaia-research/gaia-skill-tree/pull/2492#issuecomment-7113689850) | Not superseded | Founder A5–A7, A9; merge into `dev/arbor-ultra-126` |
| [#2506](https://github.com/gaia-research/gaia-skill-tree/pull/2506) (new) | — | see PR | Green | Self-authored founder docs | Records: this handoff, upstream addendum, decisions record, MEMORY snapshot | — | Founder merge |

No integration→`main` PR was opened:

- **`dev/arbor-ultra-126`:** one should open only after #2490 and #2492 are founder-merged and the index is regenerated against the latest `main`. It then lands together with gaia-skill-heaven#256, as ruled on #2488 (card A8).
- **`dev/upstream-backlog-2026-11`:** already fully on `main`; it only needs retiring (card U1).

## 4. Time-sensitive item

**The daily docs routine for #2436 runs at about 01:02 UTC.** `docs/en/ROUTINE_PROMPT.md` now says to merge `main` rather than rebase, and adds a words-only rule. The file says to "copy and paste the block below as the prompt", so the live schedule almost certainly runs a pasted copy. No scheduled task is visible to this account (`list_triggers` returned none).

Before the next run, either replace the routine's pasted prompt with the updated block, or pause it. Otherwise it may try `git rebase origin/main` on a branch that now contains merge commits. Any routine commit also moves #2436's head off `4fd98f7e`, so Terra (X1) and the merge decision (D1) must target whatever head is current at review time. This is card D0, flagged at the top of the packet and in a [PR comment](https://github.com/gaia-research/gaia-skill-tree/pull/2436#issuecomment-7113690865).

## 5. Findings the investigation surfaced (beyond the PR list)

### Production and process

- **Production watcher writes nothing.** Run 45219761675 refused on the `garrytan/gstack` shared-source identity conflict. That is a structural limit of the legacy per-suite writer under the 2026-11-20 `repo_envelope` ruling, not a registry error. #2493's staged path copies the same check. Tracked in #2495; card U3.
- **`skip-scope-check` applied to #2490 and #2492** at 18:51:16Z and 18:51:19Z under the founder's account. No tool call in this campaign applied it; session transcripts were checked. The labels landed 32 seconds after a branch-scope failure on a campaign push. D-050 says the lanes do not add it, so this needs your confirmation (card A9). Both PR bodies and handoffs record the events.
- **Steward continuation campaign.** `dev/steward-continuation-2026-11-23` (`bf22cdce`, no PR) is paused mid-Wave 2A with its own roster, a runner lease and four `steward/b/*` builds. It holds the #2491 directive records and the first-pilot record, and conflicts with #2494 in 3 files. It was deliberately left untouched because its roster cannot run here. Its four `steward/b/workflow-hygiene-*` builds each hold one unlanded `timeout-minutes` fix that is on no PR: `648c23e9` (pr-author-identity.yml), `33988237` (meta-guard.yml), `c1c1c5fd` (og-png-regen.yml) and `bab664cb` (pr-first-time-contributor.yml). Retiring the branch must not drop them. Card S4.
- **Other upstream-backlog refs.** `inspection/upstream-backlog-2026-11-pause` (`cc671591`) and `census/p2-hosted-readonly-2026-11` (`b1906bc2`, ruleset-protected) are content-superseded by #2487 (`27406e8c`) and are not merge candidates. The first is in U1's cleanup list; the census ref stays while its ruleset exists.

### Governance and records

- **Unrecorded claim:** "Terra rounds stopped by founder ruling (2026-11-23)" appears only in the #2493 and #2494 PR bodies. Card X2.
- **Schema approval gap:** the `namedSkill` schema widening is on `main` without the two Core Maintainer approvals. Card U2.
- **Cook intake record off `main`:** the whole 12-file intake record (founder rulings, L4 review, assessment receipt, evidence manifest, adversarial audit, TM appraisal, discovery packet) lives only on unmerged branch `claude/leonxlnx-cook-intake-2446` (`b1c598af`). It is the provenance behind C2 and C3. Card C4.

### Tooling

- **Footer stripped.** The issue-write path strips the required "Generated by Claude Code" footer from issue bodies. 12 of the 13 issues filed in this round lost it (#2495–#2505, #2510), and re-adding it was stripped again. #2508, filed by a different path, kept it. It was not worked around.
- **Release classifier and PR titles.** A merge commit's body is the PR title, and `sync-artifacts.yml` greps every line for `^feat(...)?:`. So any `feat(...)`-titled PR merged to `main` (#2509, a likely Arbor integration PR) forces a minor bump, not just feat commits. #2497 understates this.

## 6. Tech-debt issues filed (deduplicated first)

| Issue | Topic |
|---|---|
| #2495 | Scheduled watcher fails closed on shared-source sibling suites |
| #2496 | `RELEASE_PAT` silently falls back to `GITHUB_TOKEN` |
| #2497 | Bump classifier reads only the main HEAD message |
| #2498 | `gaia dev docs` exits 0 on partial failure |
| #2499 | `review_meta_close.py` allowlist drift and mid-merge leak false positive |
| #2500 | Merging main can silently revert warn-only Class S artifacts (trending) |
| #2501 | Release commit scope vs CLAUDE.md Class S rules; decorative version stamps |
| #2502 | CONTEXT.md / GOVERNANCE.md drift vs META §4.1 and meta.json |
| #2503 | `og-png-regen` direct push to `main` rejected by ruleset (GH013); 108 SVGs without PNG |
| #2504 | Evidence Health Check fails: missing `automated` label |
| #2505 | Arbor upstream drift unrecorded for 9 `garrytan` subjects |
| #2508 | Steward issue-hygiene conftest ordering quirk (filed without labels; `tech-debt`, `infrastructure` added) |
| #2510 | Flaky `test_trusted_certificate_sends_one_bearer_request_and_ignores_proxy_environment` |

## 7. Skill Heaven dogfooding note (kept local, not filed)

The `below_floor` result came from the tree's committed index predating the tstack intake. It reported `stale: false` at 24 days, under the 30-day threshold. That is a documented coverage limit, and index ownership is already moving to the Tree (#2490, with gaia-skill-heaven#256). Naming the source repo worked. This is not new actionable friction, so nothing was filed in gaia-skill-heaven.

## 8. Next pickup

1. Read the founder's saved choices from the review packet and record them verbatim in `FOUNDER_DECISIONS.md`.
2. Act only on what each card approves.
3. Before any approved merge, re-fetch and verify the PR head, required checks and up-to-date status.
4. Merge order for approved main-bound merges:
   - D0 before about 01:02 UTC.
   - #2455 first.
   - Then #2436 (after Terra) and #2494 + #2507 (after Terra and scope re-sanction). #2506 and #2509 can go at any point before the release, subject to R4.
   - Then the Arbor integration with gaia-skill-heaven#256.
   - #2479 (or its 9.6.0 successor) last, with run approval at its final head. Every other `main` merge makes `sync-artifacts` rebuild it.
   - **If R2 is A or B (stay on 9.5.x):** merge #2479 before any `feat(...)`-titled PR (#2509, the Arbor integration), or edit those merge messages so no line starts with `feat(`. **If R2 is C:** the first `feat` merge opens `chore/auto-release-v9.6.0`; close #2479 then.

## 9. Decision execution (2026-11-24)

Review of record for every Terra-gated PR was `/code-review medium`, at most three rounds, with the last round's fix shipped without another round (X1 = B). Every merge used a merge commit, except in gaia-skill-heaven, which squashes.

| PR | Decision | Final head | Result |
|---|---|---|---|
| #2468 / #2469 | U1 = B | `644d6c3a` / `6bed0edf` | Merged into base `61cdf086`; #2469 auto-recorded as merged. Head branches auto-deleted. |
| #2511 (new) | D3 = A, U2 = B | `1fe15753` | Auto-merged `ee0d9979`; closed #2502. Two-Core rule retired for **schema** changes only. |
| #2512 (issue) | U3 = A | — | repo_envelope writer filed; #2495 discloses red zero-write runs. |
| #2436 | D1 = A, D2 = A | `716e73d2` | 3 rounds; merged `2547c166`. |
| #2509 | R4 = A | `5afbe7e8` | Merged `6d3cfa52`. |
| #2514 (new) | C4 = C | `0ac08c7c` | Cook intake record on main `ce76920b`. |
| #2455 | C1–C3 = A | `27f973c4` | C2 fields added (TM 142.65, A, 4★); merged `7e76be14`. |
| #2452 / #2446 | C5 = A | — | Closed (#2452 by merge, #2446 by agent); rulings quoted verbatim. |
| #2519 (new) | C5 = A | `17a667e2` | Cook badge merged `a3af1169`. |
| #2522 (new) | (fallout) | `2d368814` | Badge-registry test counts 43 → 44; merged `874bc7c1`. |
| #2493 | W1 = B, W2 = B, W3 = B | `1cc8202e` | 3 rounds on the write-safety delta; **held as draft**; activation is gated by this review set. |
| #2507 → #2494 | S1 = A, S2 = A, S3 = A | `12c5365c` → `08fdeb08` | 3 rounds; ledger ref renamed; pilot-b approved; scope re-sanctioned (comment 7119488237, skipped ≠ passed); merged `415e1dd4`. **Pilot not run** (S4 = C). |
| #2492 → dev | A5–A7, A9 = A | `00867139` | office-submit narrowed and re-issued (digest `bc54854f`); merged `9f22e70c`. |
| #2490 → dev | A1–A4 = A/A/A/B | `598bf08f` | 2 rounds (round 2 nits only); merged `04f9617c`; backlog #2517. |
| SH #292 → #256 | A1 = A, in-session "Arbor together" | `cf0bff99` | Parity pin + #256 CI repair + 3 rounds on #256; squashed `239b8f45`. |
| SH #256 → main | A8 = A | `239b8f45` | Squashed `84468035`. |
| #2523 dev → main | A8 = A | `5a27b7d6` | Merged `2f6e5726`, back to back with SH #256. |
| Release #2479 | R1 = B, R2 any, R4 = A | `8a589833` | Merged `5eafdeb7`; tag `v9.5.1` (canary pre-release, artifacts attached) is on main. PyPI `gaia-cli` 9.5.1 published by manual `publish-pypi.yml` dispatch from the tag (R1 note); the tag was confirmed on `main` first (gaia-release §4). #2518 (v9.6.0) closed as superseded: sync-artifacts sets the version per push, and #2518 was built on an older main. |

**Still with the founder**
- **Branch deletes blocked (proxy HTTP 403):** `dev/upstream-backlog-2026-11`, `inspection/upstream-backlog-2026-11-pause`, `review/meta/leonxlnx--cook`.
- **R3 (rotate `RELEASE_PAT`):** a secrets action the agent cannot perform. Until it's done, release-PR runs stay action_required; the agent approved them by re-running them as the session account.
- **GOVERNANCE.md §1.3/§2:** still require two Core Maintainers for 5★/6★ promotions. U2 covered schema changes only; the founder decides whether "retire the 2 approval rule" also covers promotions.
- **CodeQL on gaia-skill-heaven:** the `record.ts` `--endpoint-regex` alert (operator-supplied by design, pre-existing) needs dismissal, or acceptance as red.
- **Skill Heaven behaviour change (round-3 fix):** the dead session root a resumed conversation would reattach is now kept 7 days (`INDEXED_SESSION_RETENTION_HOURS`); paused campaigns keep their charter retention.
- **Bundled Arbor publication** in Skill Heaven is pinned at `9b4d9b9` while the corpus is at `dc07528`; re-pinning is a data refresh.
- **#2506 (this record):** not merged by the agent; it has no card of its own.
- **Leftover labels:** `needs-triage` on #2446, `needs-review` on #2452.
- **Issues filed this round:** #2512, #2513, #2515, #2516, #2517, #2520.
