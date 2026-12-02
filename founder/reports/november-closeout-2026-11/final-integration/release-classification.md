# Release classification: PR #2556 (dev/november-2026-meta @ 8c271ab57) into main

Lane: release architecture and semantic version classification. Read-only census, 2026-12-02.
Sources: read-only checkout `~/nov-wt/final-head` (8c271ab57), refs in `~/gaia-skill-tree` (`origin/main` = 5e5aad73e), and `/tmp/nov-final/gh/*.json`. I made no network or GitHub API calls.

## Verdict

- **Classification: MAJOR, so v9.5.1 becomes 10.0.0** on the Production channel. That means a GitHub Release marked Latest, a PyPI publish, and a refreshed registry snapshot in the wheel.
- The CLI's programmatic surface (verbs, flags, schemas, exit codes) is **additive only**. The major comes from **public data and URL contract breaks**: 22 named ids leave the public named index, public API, badge, share-card and profile files are deleted, Origin semantics change, and old ids are not resolved by the installer. The governance rule changes (support skills unranked, Origin floor at 2★) add to the case.
- This matches the founder's verbatim ruling of 2026-11-28 08:55 PST: "do a Major release using the canonical skill /gaia-release complete with changelog and pypi publishing" (`founder/handovers/2026-11-november-closeout/CAMPAIGN.md:510`, reading at `:519`).
- **A plain merge ships the wrong version.** GitHub's default merge message (subject "Merge pull request #2556 from …", body = PR title) classifies as **patch, giving 9.5.2**. That would update stale PR #2554 rather than cut 10.0.0. I simulated this; see §4.
- November is a campaign closeout inside Yggdrasil IV, not a new Yggdrasil generation. The message and release notes must say so.

## 1. How the bump is classified today, and what happens after the merge

### 1.1 The classifier (`.github/workflows/sync-artifacts.yml`, at 8c271ab57; this file is unchanged in the delta)

- **Trigger:** `push` to `main` (L7-8). The `propose` job runs only when all of these hold (L33-39):
  - the actor is not `github-actions[bot]`
  - `head_commit.message` does not contain `[skip-gen]`
  - it does not contain `chore(auto): release v`
- **Second gate:** the job re-reads `git log -1 --format=%B` of the checked-out `main` (L49-59). If the message contains `[skip-gen]` or `chore(auto): release v`, `proceed=false` and **no release is proposed at all**.
- **Which message is read:** `MSG=$(git log -1 --format=%B)` (L100), the **full message of the HEAD commit on main**. After a merge-commit merge, that is the merge commit's subject plus body.
  - The PR title counts only because GitHub's default merge body is the PR title. You can see this on main: 5e5aad73e's body is `feat(arbor): …`, which produced #2595 v9.6.0.
  - The 563 child commits' messages are never read.
- **Token mapping (L101-103), evaluated in this order:**
  1. Default is `patch`.
  2. If the message matches `BREAKING CHANGE` anywhere (unanchored), or any line matches `^[a-zA-Z]+(\([^)]*\))?!:` (for example `feat!:`, `fix(x)!:`), the bump becomes `major`.
  3. **Then**, if any line matches `^feat(\([^)]*\))?:`, the bump becomes `minor`. **This check runs after the major check and overrides it.** So a message with both a `BREAKING CHANGE` footer and any line starting `feat:` or `feat(scope):` ships **minor**. I simulated this: "hazard: minor".
  4. `feat!:` does not match the minor regex, so it stays major.
- **Channels (L104-108):** major is Production, minor is Beta, patch is Canary. `CONTEXT.md:446-468` §Release Channels says the same: "PyPI is production-only".
- **`[skip-gen]` behaviour:** a message containing it skips proposal entirely (no bump, no release PR). The same applies to the text `chore(auto): release v`. The merge message must contain neither, not even in prose.

### 1.2 What the pipeline does after the merge to main

1. **Proposal job** (L96-188):
   - Runs `gaia dev release <bump> --sync --no-push` (L115).
     - `release_command` (`src/gaia_cli/impl.py:3185-3287`) syncs the three manifests to the highest version, then bumps through `bump_versions` (`src/gaia_cli/versioning.py:92-96`; major gives `{major+1}.0.0`, L20-21).
     - It runs `build_docs.py --cache-bust-only`, commits `chore: release v10.0.0 [skip-gen]`, and creates a **local** annotated tag. The tag is not pushed because of `--no-push`.
   - Runs `gaia dev docs` (L116).
   - Restores `docs/badges/` from HEAD (L118-132).
   - Amends the commit to `chore(auto): release v${VERSION} [skip-gen]` (L141-153).
   - Force-pushes branch `chore/auto-release-v${VERSION}` (L155-171).
   - **Updates the open PR on that exact branch if one exists, otherwise creates one** (L173-188).
2. **Founder merges the release PR.** Its changed paths (`registry/**`, `docs/**`, `src/**`, `packages/**`) are protected, and `maxChangedFiles` is 19, so it cannot auto-merge (`.github/merge-authorization.json`).
3. **Finalize job** (L190-405) runs on `pull_request: closed` only when all of these hold:
   - the PR was merged and its base is `main`
   - it comes from the same repository
   - the head branch starts with `chore/auto-release-v`
   - the title starts `chore(auto): release v` and ends `[skip-gen]`

   It then:
   - validates the title/branch pair (L210-221);
   - regenerates Class P (L232-235);
   - **checks the merge SHA is an ancestor of origin/main** (L250-256) and that committed Class S passes `build_docs.py --check` (L263-271);
   - derives the channel from `version(merge^1)` to `version(merge)` and requires an exact one-step major/minor/patch transition (L272-296);
   - refuses to reuse a release whose metadata conflicts with the channel (L298-315);
   - **creates and pushes tag `vX.Y.Z` at the merge SHA**, refusing to move an existing tag (L317-337);
   - runs `gh release create` with `--latest` for Production, or `--prerelease --latest=false` otherwise, plus `--generate-notes` (L339-364);
   - uploads `gaia-artifacts.tar.gz`: registry/gaia.json, gexf, layouts_3d, named-skills, real-skills, `docs/graph/`, plus `registry/support/` if present (L366-394).
4. **PyPI** (L396-405): **Production only.** Finalize runs `gh workflow run publish-pypi.yml --ref vX.Y.Z`.
   - Tags pushed with `GITHUB_TOKEN` do not fire `release.yml` or the tag trigger of `publish-pypi.yml` (comment at L334-335). That is why the dispatch is needed.
   - Beta and Canary never reach PyPI automatically.
5. **Wheel snapshot** (`.github/workflows/publish-pypi.yml:44-77`): only when the patch component is 0 (vX.Y.0):
   - downloads the release tarball;
   - replaces `src/gaia_cli/data/registry/{gaia.json,named-skills.json,named/,support/}`;
   - copies `registry/named` from the tag checkout;
   - copies `registry/support` from the tarball (L72-74).

   `pyproject.toml:89-103` packages `data/registry/support/*.json` (that is, `components.json`; the `migrations/**` subfolder is not packaged and does not need to be). The publish step uses `skip-existing: true` (L82-87).

### 1.3 The two stale auto-release PRs

Refs below are from local `origin/*`.

| PR | Branch | Branch tip | Based on | Version | Produced by |
|---|---|---|---|---|---|
| #2554 | `chore/auto-release-v9.5.2` | 8e6f6f152 | cdc9c32ad (2026-11-28) | 9.5.2 | patch-class pushes (latest: `test(badges): …` merge #2561) |
| #2595 | `chore/auto-release-v9.6.0` | 5ef6864b7 | 5e5aad73e (2026-12-01) | 9.6.0 | merge #2589 whose body is `feat(arbor): …` |

- Main still carries 9.5.1 (`git show origin/main:pyproject.toml`), and so does 8c271ab57. Every push recomputes from 9.5.1.
- The next version therefore depends **only on the #2556 merge message**:
  - **patch:** 9.5.2 force-updates #2554 in place;
  - **minor:** 9.6.0 force-updates #2595 in place;
  - **major:** 10.0.0 gets a new branch and a new PR. #2554 and #2595 stay open, stale, and must be **closed unmerged** with their branches deleted, citing the founder's "supersede or close it" note (`CAMPAIGN.md:170`, `:1097`).
- Neither stale PR may ever be merged:
  - their generated artifacts predate the campaign;
  - after 10.0.0 lands, either one would rewrite the manifests downward or conflict on `pyproject.toml`;
  - finalize would reject a 10.0.0 to 9.x transition (L283-292), but only after the merge had already landed.
- Related: draft hotfix #2611 (`fix(install): commit-pinned …`, base main) is superseded. The same fix (`isCommitPin`, `fetchPinnedCommit`) is in 8c271ab57 `src/gaia_cli/install.py:291-353`. If it merged to main first it would trigger its own patch proposal and probably conflict. Close it after #2556 lands.

## 2. Compatibility inventory: `git diff origin/main...8c271ab57`

Delta size: 563 commits, 0 commits behind main (`git rev-list --count` both ways). The merge-base equals origin/main, so the merge is a true merge commit.

| # | Change | Class | Who is affected | Evidence |
|---|---|---|---|---|
| A1 | **Support skills leave the Named Skill registry.** 9 named records are deleted from `registry/named/` and re-created as commit-pinned support pieces in `registry/support/components.json` (new file; 9 components, each with `formerNamedId`) plus `registry/support/migrations/<owner>/<slug>.json` history. Ids: firecrawl/firecrawl-build-onboarding; garrytan/{gbrain-upgrade, gstack-upgrade, setup-browser-cookies, setup-deploy, setup-gbrain, sync-gbrain}; heygen-com/remotion-to-hyperframes; mattpocock/setup-matt-pocock-skills | **Breaking** (ids removed from the public index; rank, TM, Origin and badge removed) | Consumers of `docs/graph/named/index.json`, `docs/api/v1/skills/*`, badge embedders, anyone running `gaia skills install <old id>` | `git diff --name-status -M origin/main...8c271ab57 -- registry/named registry/support`; `META.md` §4.1 "Support skills" (diff); `CONTEXT.md` new "Support Skill" entry |
| A2 | Installer behaviour for retired support ids: `resolve_named_skill_reference` (`install.py:371-393`) has no alias or `formerNamedId` lookup. `install_skill` (`:618-655`) then falls back to `_resolve_direct_reference`, which treats `owner/slug` as a GitHub repo shorthand (`:216-278`). So `gaia skills install garrytan/setup-deploy` now tries to clone `github.com/garrytan/setup-deploy` instead of the registered SKILL.md. The pieces install only as companions of their supported skill (`install.py:653-655`, `:715-718`) | **Breaking** (resolution of a formerly valid id changes) | CLI users and scripts installing by old id | code cited; `grep -rn formerNamedId src` shows only `support.py` and `supportCmd.py`, no installer use |
| A3 | Support infrastructure already existed on main: `support.py`, the `gaia pull` extraction of `registry/support/` (`impl.py:2863` on main), and the tarball/wheel copy in both workflows. The delta populates it for the first time (`registry/support/` did not exist on main) | Additive (machinery) | Wheel and pull users get `components.json` | `git show origin/main:registry/support/components.json` gives "does not exist"; `git log origin/main -- src/gaia_cli/support.py` shows 90bde9d40 `feat(installer): add support-only components` |
| B1 | **Renames:** `gsd-build/*` becomes `open-gsd/*` (get-shit-done, gsd-discuss-phase, gsd-execute-phase, gsd-plan-phase, gsd-ship, gsd-verify-work); `trailhq/graft` becomes `trailhq/trail-code` | **Breaking** for id-keyed consumers and URLs | Id-keyed API, badge and URL consumers | `git diff -M` shows R entries in registry/named, docs/api/v1/skills, docs/og, docs/u/gsd-build to docs/u/open-gsd |
| B2 | **Alias map:** a new top-level `aliases` key in `docs/graph/named/index.json` (64 entries at 8c271ab57, including all 7 renames above), derived from rename timeline events (`src/gaia_cli/identityAliases.py`, `scripts/generateNamedIndex.py:779-819`), with optional `reusedIds`. Only the index generator, Arbor index and rekey scripts read it. **`gaia skills install` does not.** | Additive key; the lack of installer resolution is a gap that leaves B1 breaking | JSON consumers can now join old ids; CLI users cannot | `python3 … list(d.keys())`: main = 5 keys, head = 6 (`aliases`) |
| C1 | **6 named records removed outright:** gaiabot/gaia-triage, laravel/upgrade-laravel-v13, majiayu000/edge-model-compression, mbtiongson1/gaia-integrity, mbtiongson1/gaia-wiki-sync, remotion-dev/remotion-upgrade. Profile pages `/u/gaiabot/`, `/u/laravel/` and `/u/majiayu000/` are deleted | **Breaking** (ids and URLs gone; these were ≤1★, so they had no API files) | Index consumers; profile links | commits 02e3b804a, 84b44db71, e49d06610, 58311699e, a5906f75c; `git diff --name-status … -- docs/u` |
| C2 | **Public files and URLs removed** (no redirect stubs). By status: 103 A, 61 D, 197 M, 30 R under docs/api, docs/badges, docs/u, docs/og and docs/graph. Deleted or renamed-away: 16 `docs/api/v1/skills/<old>.json` (9 deleted, 7 renamed), `docs/api/v1/contributors/gsd-build.json`, the badge SVGs of every removed or renamed id (garrytan, gsd-build including `handle`, heygen-com, mattpocock/setup-matt-pocock-skills, trailhq/graft, firecrawl), their OG cards, and 4 profile pages | **Breaking** (published URLs return 404 on GitHub Pages) | Upstream READMEs embedding Gaia badges; API clients; shared links | `git diff --name-status -M origin/main...8c271ab57 -- docs/api docs/badges docs/u docs/og docs/graph` |
| D1 | **Origin eligibility floor:** only `status: named` at published 2★+ may hold Origin. Awakened, ≤1★ and grade-clamped-to-1★ records no longer compete, and frozen skills no longer bypass eligibility. **A bucket can now have no Origin.** Measured in the named index: `origin: true` entries 271 on main vs 228 at head; buckets without an Origin 0 vs 34. Buckets with no Origin drop out of `originStandings` in `docs/graph/named/index.json` and `docs/api/v1/leaderboard.json` | **Breaking** (published semantic invariant "every bucket with a named implementation has an Origin" removed; documented field meaning changed) | Consumers that assume `bucket[0].origin === true` or read Origin counts; contributors who lose Origin | `src/gaia_cli/origin.py` (diff), `META.md` §4.1, `GOVERNANCE.md` §2.1, `CLAUDE.md` Origin bullet, `docs/api/v1/openapi.json` `origin` description (the only openapi change) |
| D2 | **"Champion" retired.** `championSortKey` becomes `originFirstSortKey` (`scripts/generateNamedIndex.py:99-113`): buckets list Origin holders first. `META.md` §6.1 is renamed "Origin First". `role` values (`origin`/`variant`) are unchanged on both refs. No published field named champion existed (`git grep -i champion origin/main -- src registry/schema docs/api/v1/openapi.json` finds only script internals) | Behaviour change (display order); not a field break | Consumers that take the first bucket entry as the featured skill | code and META diff cited |
| E1 | **Commit-pinned installs:** a 40-hex `links.github` ref is fetched exactly (`git init/fetch --depth 1 <sha>/checkout --detach`) into a separate `<repo>@<sha12>` cache folder, written to the manifest as `pinnedCommit` and `cachePath`, and skipped by `gaia update`. Previously `git clone -b <sha>` failed | **Fix** (plus additive manifest keys) | All installers of pinned skills, including every support piece (pinned by design) | `install.py:291-353`, `:440-466`, `:586-592`, `:752-755`; superseded draft hotfix #2611 |
| E2 | Suite install now installs support pieces even when the capstone has no installable source, and reports a support failure as `"<sid> (support pieces)"`. Uninstall of a suite root with only support receipts now works, and a bare slug ambiguous across manifest and support targets errors | Fix / behaviour change | Suite installers | `install.py:711-718`, `:777-871` |
| F1 | **Live-usage gate:** raising a named skill to 4★+ requires at least one own evidence row of a live-usage type whose source is outside the Gaia repo. `gaia dev calibrate` and `gaia dev add --named` refuse before writing. The Steward sensor targets at most 3★. Write-time only: no published level is clamped by it | Additive guard on maintainer-only verbs (verifier-gated); not a consumer break | Curators | `src/gaia_cli/liveUsage.py:154-177`; `helpers.py:175-260`, `:1356-1369`; `steward/sensors.py:1697-1705`; `META.md` §2.4 |
| G1 | **CLI verbs and flags, additive only:** new `gaia dev support {migrate, add, rm, list}`, `gaia dev lineage`, `gaia dev add-nested-suite-members` / `remove-nested-suite-members`; new flags `rename --notes/--keep-name/--with-suite`, `rm --with-support`, `update-named --description/--docs-link/--notes`, `steward run --dispatch-cap-decision`. **No verb or flag removed.** The apparent removals in `helpers.py` are a CRLF-to-LF normalization (`git diff -w --stat` shows 198+/14-), and `_add_build_flags`/`_add_restamp_flag` are still wired at 8c271ab57 `commands/dev/__init__.py:553-707` | Additive | Curators | `git diff … -- src/gaia_cli \| grep -E '^-.*add_argument'`; `file` on both helpers.py versions |
| G2 | `gaia dev rm <named>` now **refuses** to remove a skill that is the sole target of a support piece unless `--with-support` is given | Tightened guard (new refusal path on a dev verb) | Curators | `commands/dev/__init__.py` diff (`preflightRemoveSupportTargets`, `dropSupportTarget`) |
| H1 | **Schemas:** `namedSkill.schema.json` gains optional `repositoryLineage`; `supportComponent.schema.json` gains optional `formerNamedId`. No enum, required-field or removal changes. All three schema copies are byte-identical (`cmp` OK) | Additive | Schema validators | `git diff origin/main...8c271ab57 -- registry/schema/` |
| H2 | Repository-lineage dedup: `github-stars-own` rows across a declared lineage count as one source, and the 49.9 TM suite cap applies across the lineage | Scoring rule addition (founder ratified 2026-12-01, HOLD-037) | Trust Magnitude of lineage-declared records | `META.md` diff (new "Declared repository lineage" bullet) |
| I1 | Named-index entry fields: only `repositoryLineage` added; no entry key removed | Additive | JSON consumers | comparison of the union of entry keys across refs |
| I2 | Packaging, release machinery and share bundles: `packages/`, `pyproject.toml`, `src/gaia_cli/share.py`, `versioning.py`, `verify_lockstep.py` and `sync-artifacts.yml` are unchanged. `publish-pypi.yml`/`release.yml` only add `timeout-minutes` | No change | n/a | `git diff --stat origin/main...8c271ab57 -- packages pyproject.toml src/gaia_cli/share.py .github/workflows` |
| I3 | Published levels: 16 continuing ids changed level (1★ to 2★ ×6, 1★ to 3★ ×6, 3★ to 4★ ×2, 2★ to 4★ ×1, 2★ to 3★ ×1) | Data change (normal curation) | Rank consumers | named-index comparison (aliases applied) |

## 3. Classification and the strongest argument against it

**Choice: major. Machinery result: 9.5.1 becomes 10.0.0 on the Production channel.**
- `bump_version` gives `10.0.0`.
- Finalize accepts it as an exact one-step major (`sync-artifacts.yml:283-284`).
- The release is created with `--latest`, replacing v9.5.0 as Latest.
- PyPI is dispatched.
- The wheel snapshot is refreshed because patch = 0.

Reasoning:
- The public, versioned data contract of this project (the named index, the `/api/v1/` files and the badge, OG and profile URLs) loses 22 ids and their URLs. Seven are renamed, but the installer does not read the alias map.
- The invariant "every bucket has an Origin" is dropped. That changes the documented meaning of the `origin` field in `openapi.json`.
- Support skills stop being Named Skills.
- These are compatibility breaks for downstream readers, not just data churn.
- The project's own rule (`.claude/skills/epic-close/SKILL.md` step 5: "A meta shift is breaking → major") and the founder's ruling both say major.
- Minor would also be functionally wrong for delivery: Beta never reaches PyPI. The commit-pin install fix (E1) is required to install every support piece (all are pinned by design). Under minor it would stay off `pip install gaia-cli`.

**Strongest argument against (for minor, 9.6.0):**
- The **CLI package's programmatic API is strictly additive.** No verb, flag, schema enum or required field was removed, and no exit-code contract changed in user-facing commands.
- Everything "breaking" is registry *content*: removed and renamed records, plus Origin re-derivation. Curation churns content in ordinary releases, so semver for a Python CLI arguably should not count it.
- Two more points:
  - **Version inflation:** the only identified 2026 majors with breaking tokens are Yggdrasil generations. These are 644b57e31 `feat!: Yggdrasil II …` (v7.0.0) and f8f88e1cd `feat!: Yggdrasil IV …` (v9.0.0); I found no breaking token in the v7.14.0..v8.0.0 range, so v8.0.0's trigger is unidentified. Readers may take 10.0.0 as a new generation, which the founder says November is not.
  - Renames have shipped without a major before (for example `mattpocock/to-prd` became `mattpocock/to-spec` on 2026-08-19, timeline in `registry/named/mattpocock/to-spec.md`). I did not verify how that release was classified.
- I still choose major because:
  - the founder ruled it explicitly;
  - the Origin-invariant change and URL removals hit external embedders who cannot migrate silently;
  - only Production gets the pin fix onto PyPI.

  The inflation risk is mitigated by wording: the message and CHANGELOG state "a campaign closeout within Yggdrasil IV, not a new meta generation".

## 4. The merge-commit message

Files, written for the founder to paste:
- full message: `/tmp/nov-final/census/merge-commit-2556.txt`
- subject only: `merge-commit-2556.subject.txt`
- body only: `merge-commit-2556.body.txt`

Subject:

```
feat!: November 2026 closeout, Phase II meta reappraisal (EPIC #2527, PR #2556)
```

The body (in the file) lists:
- what breaks: support skills to `registry/support`, renamed ids and aliases, the 6 removed records, Origin eligibility, Champion retired;
- what is additive (new verbs, flags and optional schema fields);
- fixes (commit-pinned installs, the live-usage gate);
- a footer:

```
BREAKING CHANGE: support skills leave the Named Skill registry and its public
projections; 22 named ids leave docs/graph/named/index.json (9 to
registry/support, 7 renamed with aliases, 6 removed) with their public API,
badge, share-card and profile URLs; Origin now requires 2 stars or above and
a bucket may have no Origin holder.

Refs #2527
```

Classifier simulation: I ran the exact L101-103 logic plus the skip gate in bash.

| Message | Result |
|---|---|
| this message | `bump=major skip=no` |
| GitHub default merge message | `bump=patch skip=no` (ships 9.5.2) |
| `feat!:` + a body line starting `feat(cli):` + `BREAKING CHANGE` | `minor` |

The message was checked for these hazards (none present):
- no line starts with `feat:` or `feat(…):`;
- no `[skip-gen]`;
- no `chore(auto): release v`.

Do not add a `Co-Authored-By` or other line starting with `feat`. Leave the body free of any quoted child commit subject that starts with `feat(`.

How the founder supplies it. Merge commit only: squash is disabled, and the integration PR must never be squashed or rebased.
- **CLI:**

  ```
  gh pr merge 2556 --merge --match-head-commit 8c271ab57eff599dae4450990faa506c87bc1ef6 \
    --subject "$(cat /tmp/nov-final/census/merge-commit-2556.subject.txt)" \
    --body-file /tmp/nov-final/census/merge-commit-2556.body.txt
  ```

  `--match-head-commit` refuses the merge if the branch moved. If the tip changes, refresh the counts in the body.
- **Web UI:** choose "Create a merge commit". Replace the pre-filled title with the subject line and the extended description with the body file's contents.
- `delete_branch_on_merge: true` will delete `dev/november-2026-meta` on merge (root `CLAUDE.md` § Multi-PR work).

## 5. Release risks and post-merge checklist

### Risks

1. **Wrong message, wrong version.**
   - The default merge message gives patch (9.5.2), on Canary, with no PyPI.
   - Any line beginning `feat:` downgrades major to minor.
   - `[skip-gen]` or `chore(auto): release v` anywhere skips the release.
2. **Keep main frozen between the #2556 merge and the v10.0.0 release-PR merge.**
   - Any other merge to main (for example #2587, #2611, #2526) re-runs proposal from 9.5.1 using *its own* message. It opens or updates a 9.5.2 or 9.6.0 PR, and the v10.0.0 PR's generated artifacts go stale against main.
   - A `workflow_dispatch` re-run reads main's HEAD message, so after another merge it would no longer see the BREAKING token.
3. **Stale PRs #2554 and #2595:** close both unmerged and delete their branches once the v10.0.0 PR exists. Close #2611 as superseded.
4. **Release-PR CI:** the release PR must pass the main ruleset checks. Finalize also re-runs `build_docs.py --check`; the v9.4.0 and v9.5.0 finalizations failed on docs drift before the normalized check (comment at `sync-artifacts.yml:258-263`).
5. **CHANGELOG gap.**
   - `CHANGELOG.md` at 8c271ab57 has no entry after `[9.0.0]`, and the delta does not touch it.
   - The founder ruling requires "complete with changelog", and epic-close step 5 requires a `CHANGELOG.md` entry.
   - Finalize writes only `--generate-notes`, so a `[10.0.0]` entry should land on the integration branch before the merge, or release notes must be edited afterwards via `/gaia-release` §1/§3.
6. **PyPI dispatch dependencies (unknown):**
   - whether the `pypi` environment requires a manual approval;
   - whether trusted publishing is configured;
   - which version PyPI currently serves. I could not check without network access; the local record has no PyPI version.

   The dispatch falls back to a warning only (L403-405), so a failed dispatch is silent unless someone checks.
7. **Breaking-change communication:** upstream READMEs embedding removed badge URLs (gsd-build, garrytan, heygen-com, mattpocock, trailhq, firecrawl) will show broken images. Old ids are not installable by name. Release notes should list the old-to-new ids and the support-piece ids.
8. PR #2556's body still opens with "**Draft — founder-gated. Do not merge.**" while `isDraft` is false (`/tmp/nov-final/gh/pr2556.json`). It is mergeable, `mergeStateStatus: CLEAN`, and `pr2556-checks.txt` lists 24 pass and 3 skipping, with no failures. Refresh the body before merging.

### Post-merge checklist

1. `git log -1 --format=%B origin/main`: the subject is `feat!: …`, the commit has two parents, and the `BREAKING CHANGE:` footer is present.
2. The Auto-Sync run on main logs `Bump: major → channel: production`, and a PR `chore(auto): release v10.0.0 [skip-gen]` exists on `chore/auto-release-v10.0.0`.
3. In the release PR: `python scripts/verify_lockstep.py` prints success. `pyproject.toml`, `packages/cli-npm/package.json` and (regenerated) `registry/gaia.json` all read 10.0.0, and the `?v=` cache-bust strings read 10.0.0.
4. Close #2554, #2595 and #2611 unmerged; delete their branches.
5. After the founder merges the release PR, the Finalize job:
   - logs `9.5.1 → 10.0.0 (production)`;
   - passes the ancestry guard (`merge-base --is-ancestor`);
   - creates tag `v10.0.0` that peels to the release-PR merge SHA, which is on main. Check with `git ls-remote --tags origin v10.0.0` and `git merge-base --is-ancestor $(git rev-list -n1 v10.0.0) origin/main`.
6. The GitHub Release `v10.0.0 (production)` is not a prerelease and is marked Latest. Asset `gaia-artifacts.tar.gz` contains `registry/support/components.json` (`tar -tzf … | grep registry/support`).
7. The `publish-pypi.yml` run, dispatched at ref `v10.0.0`, logs `Minor/major release v10.0.0 — downloading …` and `Bundled snapshot refreshed`, and the publish succeeds. Then:
   - `pip index versions gaia-cli`, or the PyPI page, shows 10.0.0;
   - `unzip -l gaia_cli-10.0.0-*.whl | grep data/registry` shows `gaia.json`, `named-skills.json`, `named/…` and `support/components.json`.
8. In a clean venv after install:
   - `gaia version` prints 10.0.0;
   - `gaia skills install garrytan/gstack` installs its support pieces at their pinned commits (cache folder `<repo>@<sha12>`);
   - `gaia update` prints "pinned … never pulled" for pins.
9. Run `/gaia-release` for changelog compilation and notes (§1); promotion is unnecessary because Production is already Latest. Post proof-of-work and the version on EPIC #2527.
