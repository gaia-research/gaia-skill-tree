# Lead decision ledger: pi review round 3, plus the first reviews of #2609, #2611 and #2612 (2026-12-02)

The pi queue hung for 15½ h: pi was waiting on stdin while running in the background. The review wrapper now passes `</dev/null` and has a 45-minute watchdog. All six reviews were then re-run.

| PR | Verdict | Finding | Lead decision |
|---|---|---|---|
| #2596 | PASS | none | **Merged** at head `6fee67fc4`. |
| #2600 | FAIL | R4: the GitHub URL guard protects only non-nested `( )` and `[ ]` pairs. | **Accept.** Parse balanced, nested delimiters; add tests for nested and mixed delimiters. |
| #2601 | FAIL | L4 (critical): a one-sided member (listed in suiteComponents or the manifest, but with no `suiteRef`) escapes the 49.9 cap in scoring, giving 169.24. | **Accept.** Scoring must recognise accepted one-sided members as components; add an end-to-end scoring test. |
| #2601 | FAIL | L5: a self-referential capstone (`suiteRef` = its own id) is capped like a component. | **Accept.** Exclude self-referential capstones from the component cap; add a scoring test. |
| #2612 | FAIL | G1: the Gaia-repo matcher does not decode percent-escapes or resolve dot segments; trailing-dot hostnames are not handled. | **Accept.** Normalise the path (unquote, then resolve dot segments) and strip a trailing host dot before matching; add tests. |
| #2611 | FAIL | H1: an interrupted pinned fetch can leave a `.git` directory that is then trusted as the cache. | **Accept.** Verify that the cache's `HEAD` equals the requested SHA; rebuild the cache if it is incomplete or mismatched. |
| #2611 | FAIL | H2: `gaia update` rebuilds the shared branch-cache path for pinned entries and can pull another project's checkout. | **Accept.** Record the pin in the install manifest, and skip pulls for pinned entries. |
| #2609 | FAIL | S1 (critical): pinned skills share one cache per repository. | **Accept, by alignment.** Drop #2609's own pinned-install change and rely on #2611's separate `repo@sha12` cache folders (Lead decision recorded 2026-12-01). The support installer must use the same path. |
| #2609 | FAIL | S2 (critical): migrate does not check frozen parent suites before `_remove_named_skill` rewrites them. | **Accept.** Preflight every parent suite that lists the source; refuse before writing if any is frozen. |
| #2609 | FAIL | S3 (critical): meta-guard does not cover `registry/support/**`. | **Decline as duplicate.** #2610 adds exactly this (trigger paths and guarded-file filter). It merges with the support stack. |
| #2609 | FAIL | S4: `migrate --build` runs outside the rollback block. | **Accept, by separation.** The migration transaction ends before the build. If the build fails, the command says so plainly: the migration is committed, run `gaia dev docs`. The docs and help text say the build is not part of the transaction. |
| #2609 | FAIL | S5: uninstalling a linkless suite root by its bare slug leaves its support pieces behind. | **Accept.** Resolve bare slugs against support receipts, with the same ambiguity protection used for ordinary installs. |

Fix lanes, with concurrency held at 2:
- **A:** #2600, #2601, #2612.
- **B:** #2611 first, then #2609 rebased onto #2611's cache design.

Each PR returns to pi for a focused re-review of only these findings.

## Lane A fixes landed (2026-12-02)

| PR | New head | Fixes |
|---|---|---|
| #2600 | `b1b5650c3` | R4, nested-bracket URL scan. The 4 new tests fail without the fix. |
| #2601 | `e61f717d2` | L4 and L5, via a shared `suiteMembership.py` and `componentSuiteRef`. All 6 new tests fail without the fix. Undeclared records score identically across the live registry. |
| #2612 | `d9950674f` | G1, host and path normalisation. 13 new tests fail without the fix. 0 of 52 4★+ records fail. |

Lead decisions on the agent's points:
- **Accepted:** the input hash is unchanged, because the TM comparison still catches a membership change.
- **Accepted:** plain-dict maps fall back to `suiteComponents` and `suiteRef` until the next `gaia dev docs`.
- **Kept:** the `steward/sensors.py` change, so the Steward cap check agrees with scoring.

Focused pi re-reviews are queued (queue 8). These are the last rounds; only realistic findings will be acted on.

## Merges and lane B (2026-12-02)

**Merged** at their reviewed heads after focused pi PASS verdicts:
- #2600 → `8a74deec1`
- #2601 → #2598 branch → `2d937193f`
- #2612 → `a7cdc61ef`

Two merge conflicts with the integration branch were resolved by the Lead, keeping both sides:
- #2598: help text in `DEV.md` and `dev/__init__.py`.
- #2612: `dev/helpers.py`, where each side added its own new preflight function. Every function from both parents survives, and 234 related tests pass.

**Lane B fixes:**
- #2611 → `bde6989fe` (H1, H2).
- #2609 → `23c982199` (S1 aligned by cherry-picking #2611; S2, S4, S5).

The Lead accepts the S1 trade-off: support pieces do a full shallow checkout instead of a sparse one, so they can share the `<repo>@<sha12>` folder with named installs. Focused pi re-reviews are in queue 9.

**Started:** the Graft rename (HOLD-049) and the GSD lineage and rename to `open-gsd` (HOLD-037), now that #2600 and #2601 have landed.

## Round closing: #2611 and #2609 (2026-12-02)

- **#2609 r2 PASS.** #2609 was merged into the #2603 branch, and #2603 into the integration branch at `b86da4b5f`.
- **#2611 r2 FAIL**, two new warnings. The Lead declines both and closes the review rounds; #2611 is ready for the founder's merge to `main`:
  - **Symlink at the pinned-cache path.** Declined as not realistic. Only gaia creates that folder, so this needs a hand-planted symlink inside `~/.gaia`.
  - **Untracked files counted as "clean".** Declined by design. Installed skills are symlinks into the cache, so files a user adds to an installed skill live there. Treating them as dirty would wipe the user's additions on every reinstall. Tracked (pinned) content is still verified: HEAD equals the pin and there are no tracked modifications.
- **#2610** (meta-guard plus the CLI-reference card) still needs a pi review and the founder's look. It is queued for the next free slot.
- **Dispatched:**
  - The renames agent continues under the founder's config-copy authorization.
  - The support-migration agent: plan step 4 covers the 9 moves plus removing `remotion-upgrade`; steps 6 and 7 retire the `supportSkill` mark and close HOLD-047.
  - Step 5 (badges) stays with the Lead and is founder-gated.

## Disk, session cut, and #2614 (2026-12-02)

- **Disk full** (130 MB free). The Lead removed 7 of its own merged, fully pushed worktrees: claude-rename, -lineage, -usage, -docslink, -support, -gbrain and -follow. That brought free space to 2.4 GB. `claude-regen` was kept because it has 71 uncommitted changes. Free space later stood at 12 GB.
- **Session cut.** Both agents were resumed. The Graft agent discards the possibly truncated output of its interrupted docs build and rebuilds it from `78e100d60`.
- **#2614 (step 4): 3 of 9 records migrated** (gbrain-upgrade, remotion-to-hyperframes, firecrawl-build-onboarding). `remotion-upgrade` was already removed in #2602.
  - Six were refused: five gstack pieces and setup-matt-pocock-skills. They are still listed in `unlockedSkills` in `skill-trees/garrytan` and `skill-trees/mattpocock`, and the CLI only offers a hand-edit workaround.
  - **Lead decision:** this is a CLI gap the sprint created, so it is fixed this sprint with no follow-up issue. `support migrate` will remove the unlocked entry and log a `demote` timeline event inside its transaction, refusing when the record is frozen (branch `cli/dec02-support-migrate-unlocked`). Then the 6 migrations are rerun on #2614.
  - HOLD-047 closes only once all 9 records have moved.

## Reviews of #2615 (Graft), #2617 (GSD), #2610 — all FAIL (2026-12-02)

`/tmp/claude-rev` was wiped by the founder's disk cleanup. The review wrapper was recreated. The support plan survives in `~/gaia-archive/november-closeout-2026-11/founder-review/dec01-packet/support.html`.

| PR | Finding | Lead decision |
|---|---|---|
| #2615 | N1: Graft's 3 frozen challenge reviews no longer join to `trailhq/trail-code`. | **Accept.** Build an old→new identity alias map from rename timeline events, publish it with the named index, and use it in the challenge-review projection. Frozen review records stay untouched. |
| #2615 | N2: published report links `#explorer/trailhq/graft` no longer resolve. | **Accept.** The explorer resolves legacy ids through the same alias map. This is a link-target fix with no visual change, so it is not founder-gated. |
| #2615, #2617 | N3: Arbor retrieval expansions stay keyed by the old ids, so the renamed skills lose their phrases. | **Accept, conditionally.** If the expansion fingerprint does not include the id, the rename re-keys them as a mechanical identity change. If it does, the fix goes to the founder as reviewed data. |
| #2615, #2617 | N4: `docs/api/v1/trending/*` still lists the old ids. | **Decline.** Trending is a rolling, warn-only artifact: never committed in curation PRs, and recomputed by auto-sync. |
| #2617 | N5: the new owner `open-gsd` has no `skill-trees/open-gsd/skill-tree.json`, so canonical workflows fail reading the owner's tree. | **Accept.** A cross-namespace rename moves the unlocks to the new owner's tree (creating it) and logs events in both trees. The old tree keeps its history. |
| #2617 | N6: historical timeline details were rewritten. | **Founder ruled "Fix: keep old text".** Rename rewrites only id fields and `unlockedSkills`, never free-text history. |
| #2610 | M1: the CLI reference still claims full rollback including the build. | **Accept.** Document the post-transaction build failure and the `gaia dev docs` recovery. |
| #2610 | M2: `--id` is undocumented. | **Accept.** |

**Plan:**
- One rename-fidelity CLI PR covering N1, N2, N3, N5 and N6, by the renames agent.
- Then #2615 and #2617 are redone on the fixed verb.
- Then the open-gsd/gsd-ship Arbor declaration (founder: "New declaration") as its own PR.
- The #2610 fixes are small; the Lead assigns them when a slot frees.

## Support migration delivered: 9 of 9 (2026-12-02)

| PR | Branch | Head | Content |
|---|---|---|---|
| #2616 | `cli/dec02-support-migrate-unlocked` | `f2f4165d8` | `support migrate` drops `unlockedSkills` entries with a `demote` event inside its transaction (closes the CLI gap). |
| #2614 | `review/meta/dec02-support-migrate` | `da2704b8c` | All 9 records migrated (it merges #2616). |
| #2619 | `cli/dec02-retire-support-mark` | `36494e7e2` | Plan steps 6 and 7: the `supportSkill` mark retired; HOLD-047 closed in `holds.json` and the inputs. |

**Effects:**
- Suite ranks and TM are unchanged.
- `agent-environment-setup` Origin moved to addy-osmani/context-engineering, by computation.
- `framework-upgrade` is empty.
- The leaderboard went from 361 to 352 rows.
- The smoke test passed: the gstack pieces land pinned at `2402a652`.

**Lead decisions:**
- **gstack Arbor subject is "behaviour-changed".** Its component list shrank as a direct consequence of the founder's Option A ruling. Accepted as a ruled exception in `tests/test_arbor_committed_store.py`, following the #2527 precedent. Reported to the founder.
- **8 orphaned retrieval-expansion keys** belong to the migrated records. They are tied to the rename-fidelity N3 outcome:
  - if expansion keys are pure identity, the same mechanism prunes them for migrated and removed ids;
  - otherwise they go to the founder with N3.
- **`closeout-ledger.json`, `closeout-report.md` and `checkpoint.json` still list HOLD-047.** They are regenerated by the seal run (Phase III), which is correct; not before.
- **`firecrawl/firecrawl-skills` `links.github` is a bare repo root.** The suite root fails to install, the same defect gbrain had before #2613. Lead: fix this sprint as a small data PR, the same treatment as #2613.
- **mattpocock `stats.totalUnlocked`** was one too high before this sprint. Tech debt only.
- **Site copy** saying Origin excludes "support skills" is still true. Any rewording is a founder-gated copy change; it is not done in the PRs.
- **Step 5 badges:** removing 9 × 2 SVGs plus `registry.json` entries is the Lead's founder-gated `infra/badge-*` PR, after #2614 merges.

pi reviews of #2616, #2614 and #2619 are queued (queue 11).

## Reviews of #2616, #2614 and #2619 (all FAIL, 1 finding each)

| PR | Finding | Lead decision |
|---|---|---|
| #2616 | `glob()` silently skips an unreadable `skill-trees/<user>/` directory. | **Decline.** It needs a permission-denied directory inside the repo checkout. |
| #2614 | The tree scan and the migration writes are not under one canonical transaction lock. | **Accept.** Hold the re-entrant lock across the scan, snapshot, writes and rollback, and recheck state inside it. Same precedent as #2600 R1. The fix goes on #2616 and is merged into #2614. |
| #2619 | `registry/render/gaia.html` still embeds two retired records with `supportSkill`. | **Accept; fixed in #2614.** It is a tracked semantic artifact, regenerated together with the embeddings (precedent `8d2bb74b4`). #2614 runs `gaia dev embed` and regenerates the render. |

Also assigned: a firecrawl-skills root-link data PR, the same treatment as #2613.

## Support stack merged (2026-12-02)

- #2616 r2 PASS → merged `3292421ec`.
- #2619 → merged into #2614's branch (`8440c2324`). Its one finding was fixed in #2614.
- #2614 r2 PASS → merged `002a53c4f`.
- Integration is now `002a53c4f`.

Dispatched: a rebuild of #2621 on the new base, the #2610 M1/M2 text fixes, and the badge-removal draft (step 5, founder-gated).

Queue 13 reviews #2620, #2617, #2615 and #2622.

## Reviews of #2620, #2617, #2615 and #2622 (2026-12-02)

| PR | Verdict | Finding | Lead decision |
|---|---|---|---|
| #2617 | PASS | none | Waits for #2620 (stacked). |
| #2620 | FAIL | The destination tree already holds the old id, so a duplicate unlock follows the move. | **Accept:** refuse atomically, naming the tree. |
| #2620 | FAIL | After an id is reused, frozen reviews attach to the unrelated new record. | **Accept:** withhold those ambiguous reviews and emit a build warning. |
| #2615 | FAIL | `atlas-dossier.js` matches reviews by exact id, so Graft shows no admission count. | **Accept:** resolve review ids through the alias map. Fixed in #2620. |
| #2615 | FAIL | The profile OG/Twitter image `og/trailhq/trail-code.png` is missing. | **Accept, routed.** It is rendered in the founder-gated OG PR together with the `open-gsd` cards and the three new 2★ cards. |
| #2622 | FAIL | The declaration cites CAMPAIGN.md, which was absent on integration. | **Accept:** campaign record #2529 merged into integration (`4b65a184c`) so the citation is durable. Its branch was recreated for later updates; the new record PR will be opened at closeout. |

## Small items (2026-12-02)

- **#2621 merged** (`7060b1e99`). The Lead checked the record diff: it removes the `links.github` bare-repo link and adds one note event. The integration branch's support-migration events are kept. The suite smoke test installed 4/4.
- **#2624 merged** (`10ad82193`): the Lead's own docstring-only fix to `supportCmd.py`, matching post-transaction `--build`.
- **#2610:** the M1/M2 fixes are at `1366bf39b`. A focused pi re-review is in queue 14. The CLI reference card then goes to the founder for a look.
- **Tech debt filed:** #2625. `generateBadges.py` never prunes SVGs for retired skills. Pre-existing.
- **#2623 badges (draft, founder-gated):** removes the 9 retired skills' 18 SVGs and their `registry.json` entries. The generator also wants other drift:
  - counts for the 4 affected contributors;
  - mbtiongson1's count;
  - rank changes: browser-use, panniantong, zhaoxuya520, mattpocock/tdd;
  - 4 new contributors: k-dense-ai, kishorkukreja, martin-stepanoski, xquik-dev;
  - the new yylo badge;
  - the trailhq repo change.

  **Lead plan:** after #2615 and #2617 merge, regenerate badges and OG cards once on the final registry, in one founder-gated `infra/badge-*` PR. That PR folds #2623 together with the sprint's badge/OG remainder (RESUME item 4: hermes-tweet, plan-ledger-tasks-yylo and inventory-optimization cards; trail-code and open-gsd OG cards). The founder gets one local HTML preview of every changed badge and card, then decides.

## Rename stack merged (2026-12-02)

- Final focused pi verdicts: #2620 r2 PASS, #2615 r3 PASS, #2622 r2 PASS. #2617 had passed in r2.
- Merged:
  - #2620 → `00e0a48ca`.
  - #2622 → into the GSD branch, `790118aea`.
  - #2617 → `5644b1ad7`, after the Lead merged integration in. Generated-file conflicts were taken from integration and regenerated with `gaia dev docs`; deterministic set only; `build_docs --check` 0, arbor check 95, 75 tests passed.
  - #2615 → `0bcfde53f`, merged the same way, plus `gaia dev embed`. The embeddings carry `trailhq/trail-code` and `open-gsd/*` and no old ids; `embed --check` fresh; 85 tests passed.
- The "challenge source is unavailable" text in the agent's scratch dossier render is a script artefact: the real loader maps `sourceStatus` "verified" to `status`. No action.
- Dispatched:
  - the Arbor expansions reviewed refresh (founder ruling);
  - the sprint's single badge and OG regeneration on #2623, with a founder preview page.
