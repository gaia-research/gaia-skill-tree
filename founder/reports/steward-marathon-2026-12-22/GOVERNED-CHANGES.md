# Changes that need your own merge

These changes touch files that only you may approve: policy, decision records, workflows and the
reviewed credential list. You approved most of them on 2026-12-14. The last two sections were not on
a card then, and say so. Nothing here publishes a release, closes an issue, changes a permission or
settles a credential finding.

Each section is one commit, or a commit and a small correction to it. To undo one, run
`git revert <commit>`. For the two marked "merge", use `git revert -m 1 <commit>`.

## 1. Notice missing weekly reports

**Commits:** `0d9dc4449` (merge of PR #2683), then `60eed0251` (corrections)
**Your decision:** FD-07 and "Historical report recovery" (#2680)

- **What it does:** Every scan now checks that each finished week since Week 28 has its data file, its
  page, its row in the archive list and its link on the archive page. A gap can become a proposed
  repair for that one week. It can add missing files but never overwrite a report or publish by itself.
- **What it finds today:** Weeks 28 to 49 are complete. Weeks 50 and 51 are missing on `main`.
- **What we corrected:**
  - Someone could invent a report, save it locally and present it as the recovered original. The
    original must now come from a fetched branch, pull request or tag.
  - A correct archive page was refused if its registry date had moved on. That one date may now differ.
  - A recovered week must now go in date order in the archive list.
- **What to look at:** the `weekly-report-recovery` entry in `founder/steward/POLICY.yaml`.
- **To undo it:** revert `60eed0251` first, then `0d9dc4449`.

## 2. Record that issue #1796 was repointed on purpose

**Commits:** `05c91f57d` (merge of PR #2692), then `fbb62b15c` (correction)
**Your decision:** FD-05

- **What it does:** Issue #1796 no longer shows as a version mismatch, because the skill was moved to a
  different source repository on purpose. This covers that one closed issue, and only while the skill
  record still matches. It closes nothing, and #1996 stays on hold.
- **What we corrected:** The record was being counted among your four earlier issue-family rulings. It
  is now read separately.
- **What to look at:** `founder/steward/decisions/steward-issue-1796-intentional-repoint.json`.
- **To undo it:** revert `fbb62b15c` first, then `05c91f57d`.

## 3. Keep the Steward's receipts after each run

**Commit:** `22b0aa9e1`
**Your decision:** FD-25 (#2338)

- **What it does:** The upload step silently skipped the folder that holds the receipts, so they were
  lost after every run. They are now uploaded, and an empty upload shows a warning.
- **What is uploaded:** the scan and run summaries, any proposed repair, the receipts, the list of open
  findings and the test history. Agent prompts and working files are left out.
- **What to look at:** the four `path:` lists in `steward.yml` and `steward-full.yml`.

## 4. Stop writing the release version into two site files

**Commit:** `84299270d`
**Your decision:** FD-25 (#2501)

- **What it does:** The trust ledger data and the experimental 3D layout no longer carry the release
  version, which caused needless conflicts between pull requests. Only that line is removed from each.
- **What visitors see:** no change. No page shows either value.

## 5. Safer release proposals (please read the credential note)

**Commit:** `bc8a56c80`
**Your decision:** FD-25 (#2496, louder warning only; #2497; #2501)

- **Louder warning:** If the release credential is missing you get a warning. If it is set but rejected
  you get an error. Both appear in the run summary. The run still continues with the standard token.
- **Right version number:** The next version is chosen from every change since the last release, not
  only the latest merge. If the last release cannot be found, the run stops instead of guessing. On
  today's history the next proposal would be a minor version, 10.1.0.
- **Only the right files:** The proposal includes a fixed list of generated files instead of everything
  that happened to change.
- **Not touched:** the part of the workflow that tags and publishes is identical, byte for byte. So are
  its permissions and triggers.

**Credential note.** `sync-artifacts.yml` is on your reviewed list because line 66 looks like it could
contain a credential. Any change to the file needs a person to look again, and **merging this commit is
that second look.**

- Line 66 is the same line, in the same place, with the same text. It is a comment showing an old
  command, and it contains the name `RELEASE_PAT`, not a value.
- The lines after it changed: they now separate "missing" from "rejected". They print neither the
  credential nor the reply from GitHub, and no longer print the account name.
- The value still comes only from the repository secret named `RELEASE_PAT`, passed in when the job
  runs. That line is unchanged.
- The reviewed list changes by one entry: the new fingerprint of this file.

**What to look at:** the "Validate Token for Branch and PR Creation" step.

## 6. Send the 52 credential findings to independent review

**Commit:** `acf351cd9`
**Your decision:** FD-01

- **What it does:** You asked for all 52 to be independently verified, but the review process could not
  accept them. A new record now names each one, so they can be reviewed one at a time. The 52 are files;
  they hold 101 separate matches.
- **What it does not do:** It does not say any finding is safe, and it closes none. Each stays open until
  a second reviewer has verified its own record. No such record is written here.
- **What still comes to you:** any new, changed, moved or extra match, and any match in another file. If
  the record itself is edited, all of them come back to you.
- **Possible live credentials:** none was held back. Every match was checked by its position and masked
  shape, without testing it against any service. That is a first look, not a clearance.
- **What to look at:** `founder/steward/decisions/steward-credential-review-list-fd-01.json`, which quotes
  your ruling and contains no credential values.

## 7. Never treat a frozen skill as unfrozen because a file is broken

**Commit:** `cc6246767`
**Your decision:** none on 2026-12-14. This is a repair that protects your existing frozen-skill rules.

- **What it does:** Some skills are frozen only because a suite file lists them. If that file was
  damaged, the tools ignored it and the skill could be changed. They now stop and name the file to fix.
- **Also fixed:** on Python 3.13 a refusal could appear as an unrelated crash. It now shows properly.
- **What you may notice:** building the site also stops if a suite file is damaged. All current suite
  files pass.

## 8. Watch the page file that is really used

**Commit:** `f4561f41c`
**Your decision:** none on 2026-12-14. It needs you because it edits a workflow file.

- **What it does:** An automatic check was watching a script that no page loads and that another change
  removes. It now watches the live one, `docs/js/atlas-evidence.js`. The check itself is unchanged.
- **What to look at:** two matching lines in `.github/workflows/pr-guards.yml`.

## 9. Use the right label in the weekly evidence check

**Commit:** `eeecca208`
**Your decision:** FD-09

- **What it does:** The weekly check opens an issue when evidence links die. It asked for a label that
  does not exist, so the issue was never created. It now uses only `evidence`.
- **What to look at:** one line in `.github/workflows/verify-evidence.yml`.

## 10. Recognise an old umbrella issue that names its own suite

**Commit:** `0b1ccc005`
**Your decision:** none on 2026-12-14. It needs you because it changes how the Steward judges whether an
issue is resolved.

- **What it does:** Some old umbrella issues list the suite itself among the skills to add. The Steward
  could not find it, because a suite never lists itself, and reported the issue as unproven. It now
  accepts the suite's own record. Nothing closes because of this: closures stay switched off.
- **What to look at:** three lines in `src/gaia_cli/steward/issuehygiene/reconcile.py` (#2453).

## 11. Two corrected sentences

- `DESIGN.md` listed page scripts that no longer exist as users of the rank vocabulary. It now lists the
  four that use it. No design rule changes.
- `founder/steward/CLOUD_DAILY_BRIEF.md` now covers a second stop message, "verification deferred": the
  proof is safe but an input was missing, so the item waits and is checked again later.
