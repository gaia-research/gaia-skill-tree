# When an upstream skill changes: what to check, what to do

For steward and curation agents. Skills get renamed, moved, merged and retired all the time. **A dead link is a signal that something changed upstream, not proof that something is wrong here.** Your job is to find out what happened to the skill, then bring an action with its reason. A list of dead links is not a finding.

Related: [upstream-watcher.md](upstream-watcher.md) (release polling and its CLI verbs), [curation-guidelines.md](curation-guidelines.md) (link shapes), [curation-authority-map.md](curation-authority-map.md) (declared lineage).

## 1. Check whether it is already settled

Do this before you report anything.

1. Read the skill's own `timeline:`. A `rename`, a link `note` or an `upstream_deprecated` event usually explains the dead address.
2. If the record is frozen, stop. A frozen record keeps its links, evidence, stars and rating as history, so its dead links are expected (open policy question: #2280).
3. Search `founder/handovers/` and `founder/reports/` for the skill id. Many cases already have a founder ruling, and a ruling outranks your reading.

Example: `trailhq/trail-code`. The repository `trailhq/Graft` became `trailhq/Trail-Code`, and `.claude/skills/graft/SKILL.md` was deleted. The founder had already ruled on the link and the rename (HOLD-049, December 2026). Only the address on one star row is old. Reporting it as a rating at risk was wrong.

## 2. Read the Git history, not the API

Clone once and read the log locally. Do not walk the GitHub API per skill: a change sensor that did was dropped on review (#2586).

```bash
git clone -q --bare --single-branch --filter=blob:none https://github.com/OWNER/REPO repo
# every add, delete and rename of the file, wherever it moved
git -C repo log --format='%h %cs %s' --name-status --diff-filter=ADR -M40% -- '*SKILL-NAME/SKILL.md'
# the commit that removed it: message, changeset, and where its text went
git -C repo show REMOVING_COMMIT --stat -M40%
```

Start from what we recorded: the commit in `links.github` if it is pinned, otherwise the date of the last link or evidence event in the timeline. Then read forward to today. Look for the author's own reason in the commit message, the changeset, `CHANGELOG`, `README`, `MIGRATION.md` or a page of removed skills.

**A pinned link hides a removal.** `blob/<commit>/...` still opens after the author deletes the skill, so a link check stays green. Check that the path still exists on the default branch:

```bash
git -C repo ls-tree -r --name-only HEAD | grep 'SKILL-NAME'
```

If several skills from one repository fail together, look for one commit that explains all of them before you treat them one by one.

## 3. Match the pattern

| What the history shows | What it is | Action |
|---|---|---|
| Same skill, new folder | Move | `gaia dev update-named <id> --github-link <blob-url> --notes "<commit>"`. A frozen record has no link command yet (#2583) |
| Same skill, new name, content carried over | Rename | `gaia dev rename`, then the link. Keep history and evidence |
| Repository renamed or transferred | Lineage | Relink. Declare lineage with `gaia dev lineage` when a successor repository must count as one source (HOLD-037) |
| Text folded into another skill, or replaced by one with a different shape | Merged | **Freeze candidate.** Name the successor in the reason. Do not relink the old id to it |
| Author deleted it: unused, or a plain prompt did as well, or it was unsafe | Retired | **Freeze candidate.** Quote the author's reason |
| Skill file gone, but the project lives on in another form | Changed shape | **Freeze candidate.** Say what replaced the skill file |
| Author says it was never meant to be public, or it only sets up other skills | Scrapped, or support | **Removal candidate** |
| Only an evidence row's address is old | Stale address | Not a rating problem. Report it as a stale address |
| Account or repository gone | Source lost | Try a plain `git clone` and look for the author's new home before you call it a freeze candidate |

The standing ruling is "If deleted, freeze. If renamed, rename." ([rulings of 2026-11-08](../../founder/reports/steward-campaign-2026-11-05/FOUNDER_RULINGS_CLOSEOUT_2026-11-08.md)). It settles the action once the history is clear. What a steward brings to the founder is the finding that a skill really was deleted, not renamed, and any case where full removal fits better. So the table says candidate: bring each one with its removing commit, the author's reason, the successor if there is one, and the closest earlier case from section 4. The founder confirms the list before `gaia dev freeze` or a removal runs.

Never treat a new folder as a new skill, and never treat a rename as a removal.

## 4. Earlier cases to compare with

**Frozen**, under the ruling quoted in section 3.

| Skill | What happened |
|---|---|
| `mattpocock/ubiquitous-language` | Folded into `domain-modeling`. Kept as a record of a well-known skill |
| `mattpocock/write-a-skill` | Replaced by a differently shaped skill, so not relinked |
| `mattpocock/zoom-out` | Author: it went unused. No replacement |
| `mattpocock/obsidian-vault` | Deleted because it was unsafe for other people to run |
| `mattpocock/resolving-merge-conflicts` | Became a document. Frozen at 2★ |
| `garrytan/cso`, `garrytan/investigate` | Lost to a plain prompt in the author's own tests |
| `heygen-com/hyperframes-*` and its workflow skills | Folded into references inside `hyperframes` |

**A correction.** `mattpocock/diagnose` was frozen, but upstream had renamed it to `diagnosing-bugs`. The freeze treated a rename as a removal. Check for a rename first.

**Removed in full.** `mattpocock/caveman` left its suite because the author said it was a duplicate that was never meant to be public. Support skills such as `garrytan/setup-deploy` became unranked support pieces (HOLD-047).

## 5. Suites

- Some repositories are the suite. `mattpocock/skills` is one record for the whole repository, and its members are its components.
- A suite has no install folder of its own. A missing `links.github` on a suite is normal ([curation-guidelines.md](curation-guidelines.md) section 3).
- When a member goes, judge the member. Do not mark the suite as broken. Then check whether the suite's component list and description still match upstream.

## 6. What the upstream watcher does not see

The daily watcher follows **suites** by their **GitHub releases**. It does not see:

- skills that are not part of a suite;
- repositories that publish no releases;
- a skill deleted on the default branch before the next release;
- a deletion behind a link pinned to a commit.

It also writes nothing for a repository that still has legacy tracking issues. Those show as `is held` warnings on the workflow run, with the upstream version found, so a green run with no new issue is not proof that nothing changed. Read the `held` warnings.

An upstream tracking issue closes when the registry matches upstream: links open on the default branch, components match, and each removed skill has its decision recorded.
