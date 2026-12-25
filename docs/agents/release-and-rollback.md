# Release and rollback plan

What a merge to `main` publishes in this repo, in what order, and how to go back.
Written from the workflows as of 2026-12-22; if this page and a workflow disagree, the workflow wins.

## What publishes, and when

| Step | Trigger | What users see |
|---|---|---|
| 1. Site | Any merge to `main` | GitHub Pages serves `main:/docs` as-is at gaiaskilltree.com. There is no build step or approval in between. |
| 2. Release proposal | The same merge (`sync-artifacts.yml`, `propose` job) | Nothing yet. It opens or updates a `chore/auto-release-vX.Y.Z` PR. |
| 3. GitHub Release | Merging that release PR (`finalize` job) | Tag `vX.Y.Z`, a GitHub Release and `gaia-artifacts.tar.gz`, which `gaia pull` downloads. |
| 4. PyPI | Only when that release is a major bump (Production) | `pip install gaia-cli` gets the new version. |

The bump comes from the merge commit message: `feat:` is minor (Beta), `!:` or `BREAKING CHANGE` is major
(Production), anything else is patch (Canary). An ordinary merge therefore updates the site and never reaches PyPI.
See [CONTEXT.md](../../CONTEXT.md) § Release Channels.

Two other ways to reach PyPI: running *Publish gaia-cli to PyPI* by hand, and pushing a `v*` tag as a person.

## Who else is affected

Other repos read this one, so release this repo first:

- **gaia-skill-heaven** reads gaiaskilltree.com at run time. A bad `docs/graph/` file reaches its users without any merge there.
- **gaia-research** copies `registry/` from `main` daily (`craft-registry-resync.yml`) and proposes the change as a PR.

## Before merging to `main`

1. All required checks are green on the integration PR.
2. Write down the current `main` commit. That is the version to go back to.
3. Read the merge commit message for `!:` or `BREAKING CHANGE`; either one leads to PyPI.
4. `delete_branch_on_merge` is on, so the integration branch disappears after its first merge. Land or retarget its open PRs first.

## After merging

1. gaiaskilltree.com loads, and `graph/named/index.json` shows the new data.
2. The auto-release PR has the version you expect. Leave it unmerged if you only wanted the site update.
3. After a PyPI publish, *PyPI install smoke test* is green.

## How to go back

| What went wrong | Undo | Fully undone? |
|---|---|---|
| Site or data | `git revert -m 1 <merge commit>` in a PR to `main`. Pages redeploys on merge. | Yes, once caches expire |
| Release PR open, not merged | Close it and delete its branch | Yes |
| Bad GitHub Release | Edit the release to pre-release, or move **latest** back to the previous one. Fix forward with a new patch. | Partly: people may already have pulled it |
| Bad PyPI version | Yank it on pypi.org, then publish a fixed, higher version | **No** |
| Pages itself is down | [Site failover runbook](../../founder/SITE_FAILOVER_RUNBOOK.md); needs founder approval | Yes |

A revert is itself a merge to `main`, so it also proposes a new patch release.

## What cannot be undone

- **A PyPI version number.** Once `X.Y.Z` is uploaded, that number can never be uploaded again, even after deleting it.
  Yanking only hides it from new unpinned installs; anyone who has it, or pins it, keeps it.
- **A release tag people may have fetched.** Do not move or reuse it. `finalize` refuses a tag that points elsewhere.
- **Reverted merges.** Git treats the reverted commits as already merged. To ship them again, revert the revert first.
