# Changes that need your own merge

These changes touch files that only you may approve: policy, decision records, workflows, project
rules and the reviewed credential list. You approved sections 1 to 6 and 9 on 2026-12-14. Sections 7,
8 and 10 to 16 were not on a card then. Nothing here publishes a release, closes an issue,
changes a permission or settles a credential finding.

To undo a section, run its commands in the order given. Each was tried on this branch.

## 1. Notice missing weekly reports

**Commits:** `0d9dc4449` (merge of PR #2683), then `60eed0251`, `40e3320d5`,
`844183bee` and `cdaa0dfaf` (corrections)
**Your decision:** FD-07 and "Historical report recovery" (#2680)

- **What it does:** Every scan now checks that each finished week since Week 28 has its data file, its
  page, its row in the archive list and its link on the archive page. A gap can become a proposed
  repair for that one week. It can add missing files but never overwrite a report or publish by itself.
- **What it finds today:** nothing is missing. On `main` (`3b565c07e`, 2026-12-22) it reports weeks 28 to
  51 complete and the archive healthy. It leaves out the current week by design; checked by hand, week
  52 is complete too.
- **Correction after the merge:** on `main` it wrongly called five pages damaged (weeks 42, 45, 47, 50 and
  51), because their repaired "Previous week" link is not in their old data files. The pages are fine. The
  check was corrected right after the merge, and a test now runs it over every published report.
- **A rule it adds:** the calibration guide (`trust-calibration-drift.md`) now says that no new
  calibration may merge until the missing reports are on `main`, as you ordered. They are now.
- **What we corrected:**
  - Someone could invent a report and present it as the recovered original. If a report is said to come
    from Git, the tool now asks GitHub whether it has that commit, and refuses if it cannot ask.
  - The limits on where a repair may write, and the list of weeks that may be skipped (none today), now
    sit in the policy code that only you can change.
  - A correct archive page was refused if its registry date had moved on. That one date may now differ.
  - A recovered week must now go in date order in the archive list.
- **What the tool cannot prove:** the GitHub check shows only that the commit is there now. Someone who can
  push a branch could still push an invented report, so the independent reviewer must check where it came
  from. A report taken from a saved workflow file, or rebuilt from old data, is not checked at all: the
  reviewer must download or rebuild it. The tool never accepts a repair by itself.
- **What to look at:** the `weekly-report-recovery` entry in `founder/steward/POLICY.yaml`.
- **To undo it:** `git revert cdaa0dfaf`, `git revert 844183bee`, `git revert 40e3320d5`, `git revert 60eed0251`, `git revert -m 1 0d9dc4449`.

## 2. Record that issue #1796 was repointed on purpose

**Commits:** `05c91f57d` (merge of PR #2692), then `fbb62b15c` and `1b9a08f8c` (corrections)
**Your decision:** FD-05

- **What it does:** Issue #1796 no longer shows as a version mismatch, because the skill was moved to a
  different source repository on purpose. This covers that one closed issue, and only while the skill
  record still matches. It closes nothing. It does not touch #1996, which you closed on 2026-12-21
  (follow-up #2740).
- **What we corrected:** The record was being counted among your four earlier issue-family rulings. It
  is now read separately.
- **What to look at:** `founder/steward/decisions/steward-issue-1796-intentional-repoint.json`.
- **To undo it:** `git revert 1b9a08f8c`, `git revert fbb62b15c`, `git revert -m 1 05c91f57d`.

## 3. Keep the Steward's receipts after each run

**Commit:** `22b0aa9e1`
**Your decision:** FD-25 (#2338)

- **What it does:** The upload step silently skipped the folder that holds the receipts, so they were
  lost after every run. They are now uploaded, and an empty upload shows a warning.
- **What is uploaded:** the scan and run summaries, any proposed repair, the receipts, the list of open
  findings and the test history. Agent prompts and working files are left out.
- **What to look at:** the four `path:` lists in `steward.yml` and `steward-full.yml`.
- **To undo it:** `git revert 22b0aa9e1`.

## 4. Stop writing the release version into two site files

**Commit:** `84299270d`
**Your decision:** FD-25 (#2501)

- **What it does:** The trust ledger data and the experimental 3D layout no longer carry the release
  version, which caused needless conflicts between pull requests. Only that line is removed from each.
- **Also changed:** two lines in `CLAUDE.md` that described those version numbers.
- **What visitors see:** no change. No page shows either value.
- **To undo it:** `git revert 4375427e5` (the sentence section 5 adds beside it), then `git revert 84299270d`.

## 5. Safer release proposals (please read the credential note)

**Commits:** `bc8a56c80`, then `1c997a62e` (correction) and `4375427e5` (one sentence in `CLAUDE.md`)
**Your decision:** FD-25 (#2496, louder warning only; #2497; #2501)

- **Louder warning:** If the release credential is missing you get a warning. If it is set but rejected
  you get an error. Both appear in the run summary. The run still continues with the standard token.
- **Right version number:** The next version is chosen from every change since the last release, not
  only the latest merge. If the last release cannot be found, the run stops instead of guessing. On
  today's history the next proposal would be a minor version, 10.1.0.
- **Only the right files:** The proposal includes a fixed list of generated files instead of everything
  that happened to change. The trending page and its data stay on the list, because only releases
  refresh them. So do share cards for skills that have none yet. `CLAUDE.md` now states this exception.
- **Left out on purpose:**
  - badges, which change only in a badge pull request you review
  - share cards that already exist, because they draw slightly differently on each machine
  - the decorative knowledge export in `docs/okf`. Releases used to refresh it; now only a pull request
    that includes it will
  - the experimental 3D layout, which comes out different every time
  - report drafts and hand-made samples
- **Gaps are named, with two limits:** any other regenerated file under `docs/` that is left out is named in
  a warning. Files outside `docs/`, and the groups listed above, are not.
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
**To undo it:** `git revert 4375427e5`, `git revert 1c997a62e`, `git revert bc8a56c80`.

## 6. Send the 52 credential findings to independent review

**Commits:** `acf351cd9`, then `b1aeaf0b1` (keeps the checks passing if you reopen or delete the record)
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
- **To undo it, the simple way:** in that file change `"status": "decided"` to `"open"`, or delete the
  file. All 52 files return to your desk at once.
- **To remove the code as well:** `git revert b1aeaf0b1`. Then `git revert acf351cd9` stops with a conflict; run
  `git checkout HEAD -- src/gaia_cli/steward/desk.py`, `git add -A` and `git revert --continue`. One unused
  optional field stays in `decisionrecords.py`.

## 7. Never treat a frozen skill as unfrozen because a file is broken

**Commits:** `cc6246767`, then `95eebe1b6` (covers more kinds of damage) and `e1cca96dc` (a test sample gets the `id`
that every suite file must have)
**Your decision:** none on 2026-12-14. This is a repair that protects your existing frozen-skill rules.

- **What it does:** Some skills are frozen only because a suite file lists them. If that file was
  damaged, the tools ignored it and the skill could be changed. They now stop and name the file to fix.
- **Also fixed:** on Python 3.13 a refusal could appear as an unrelated crash. It now shows properly.
- **What you may notice:** building the site also stops if a suite file is damaged. All current suite
  files pass.
- **To undo it:** `git revert 95eebe1b6`, `git revert cc6246767`. The test correction can stay.

## 8. Watch the page file that is really used

**Commit:** `f4561f41c`
**Your decision:** none on 2026-12-14. It needs you because it edits a workflow file.

- **What it does:** An automatic check was watching a script that no page loads and that another change
  removes. It now watches the live one, `docs/js/atlas-evidence.js`. The check itself is unchanged.
- **What to look at:** two matching lines in `.github/workflows/pr-guards.yml`.
- **To undo it:** `git revert f4561f41c`.

## 9. Use the right label in the weekly evidence check

**Commit:** `eeecca208`
**Your decision:** FD-09

- **What it does:** The weekly check opens an issue when evidence links die. It asked for a label that
  does not exist, so the issue was never created. It now uses only `evidence`.
- **What to look at:** one line in `.github/workflows/verify-evidence.yml`.
- **To undo it:** `git revert eeecca208`.

## 10. Recognise an old umbrella issue that names its own suite

**Commit:** `0b1ccc005`
**Your decision:** none on 2026-12-14. It needs you because it changes how the Steward judges whether an
issue is resolved.

- **What it does:** Some old umbrella issues list the suite itself among the skills to add. The Steward
  could not find it, because a suite never lists itself, and reported the issue as unproven. It now
  accepts the suite's own record. Nothing closes because of this: closures stay switched off.
- **What to look at:** three lines in `src/gaia_cli/steward/issuehygiene/reconcile.py`. The case came from
  umbrella #2020. The commit title names another issue by mistake.
- **To undo it:** undo section 15 first, because it edits the same lines. Then `git revert 0b1ccc005`.

## 11. Two corrected sentences

**Commit:** `5b1453ed5`
**Your decision:** none on 2026-12-14

- `DESIGN.md` listed page scripts that no longer exist as users of the rank vocabulary. It now lists the
  four that use it. No design rule changes.
- `founder/steward/CLOUD_DAILY_BRIEF.md` now covers a second stop message, "verification deferred": the
  proof is safe but an input was missing, so the item waits and is checked again later.
- **To undo it:** `git checkout 5b1453ed5^ -- DESIGN.md founder/steward/CLOUD_DAILY_BRIEF.md`, then commit.

## 12. When your decision queue is incomplete

**Commit:** `713d82541`
**Your decision:** none on 2026-12-14. It needs you because it edits the guide to your decision records.

- **What it does:** One sentence. If a kind of finding needs you but has no rule for how to ask, the queue
  lists it and says it is incomplete, instead of saying that nothing requires a decision. The behaviour
  itself (#2733) is in the second Steward landing.
- **To undo it:** `git revert 713d82541`.

## 13. Test the page scripts when only they change

**Commits:** `3c02e6f3d`, then `5be447d1f` (no stored token, fixed package versions)
**Your decision:** none on 2026-12-14. It needs you because it edits a workflow file.

- **What it does:** A new step, "Guard F", runs all tests for the website's scripts. New tests are found
  automatically. It took 13 seconds here and adds no permission, secret or trigger.
- **When it runs:** with the other documentation checks. That means every push to `main` and to `claude/`,
  `gemini/`, `design/`, `docs/` and `dev/` branches, and pull requests with ten or more files. A smaller
  pull request from any other branch still skips it.
- **To undo it:** `git revert 5be447d1f`, `git revert 3c02e6f3d`.

## 14. A dash in a description cannot damage a skill record

**Commits:** `d7c8de2ed`, then `924aacc4b` (stops before writing if a record is damaged)
**Your decision:** none on 2026-12-14. It needs you because this script decides Origin and writes to skill
records.

- **What it does:** Rebuilding the site reads every skill record. A description with ` --- ` in it made the
  script cut the record in two, and could make it rewrite a frozen suite. It now recognises only a whole
  `---` line, and if any record cannot be read it stops and writes nothing. No record has that shape
  today, and the rebuilt index is the same.
- **To undo it:** `git revert 924aacc4b`, `git revert d7c8de2ed`.

## 15. Read every skill in the newer kind of upstream issue

**Commits:** `4406d0c74`, then `a95f1f218` and `82b24b0b4` (stricter checks), then `c34681652` (moves the rules into
a file only you may change)
**Your decision:** none on 2026-12-14. It needs you because it changes how the Steward judges whether an
issue is resolved.

- **What it does:** A newer kind of upstream issue lists several skills at once. The Steward looked only at
  the version in the title, so it could call such an issue resolved while new skills in it were still
  waiting. It now checks every skill listed. If it cannot read the whole list, or the title and the list
  disagree, it calls nothing resolved.
- **Removals count too, in every kind of upstream issue:** if an issue asks to remove a skill that the suite
  still lists, it is not resolved. If you decide to keep such a skill, the issue will not close by itself;
  a person closes it. Today this concerns #2227, which asks for 12 removals.
- **What changes today:** no result. Two open issues now list more reasons for staying open: #2693, the only one of
  the newer kind, and #2227. Neither was resolved before. Closures are switched off, so nothing was closed wrongly.
- **To undo it:** `git revert c34681652`, `git revert 82b24b0b4`, `git revert a95f1f218`, `git revert 4406d0c74`.

## 16. A correct note about the docs check

**Commit:** `2f626dcf9`
**Your decision:** none on 2026-12-14. It needs you because it edits a workflow file.

- **What it does:** Only a comment and one printed line in `validate.yml`. They said that the docs check
  rewrites files. Since the second Steward landing it works on a copy and changes nothing.
- **To undo it:** `git checkout 2f626dcf9^ -- .github/workflows/validate.yml`, then commit.
