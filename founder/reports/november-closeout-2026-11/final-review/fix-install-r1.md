# Fix review round 1: cli/dec02-install-upgrade-path (group A, s4-cli-install F1, F2, F3)

Reviewer: independent (Claude). Read-only on ~/nov-wt/fix-install. Reviewed head 4d268ea311b5203d6776e1f4d813930488cd1b79 (matches origin), base 8c271ab57.
Verdict: PASS with nits.

## Scope
Changed files: DEV.md (one existing row extended), src/gaia_cli/install.py, src/gaia_cli/share.py, src/gaia_cli/support.py, tests/test_install.py, tests/test_share.py, tests/test_support_components.py. All inside the allowed write scope. No registry, generated or mirrored skill files touched. No unrelated refactor. Three commits, each ends with the two required trailer lines. `git diff --check` clean.

## Tests
- Targeted run on the fix head: test_install, test_support_components, test_share, test_suite_install, test_install_commit_pinned, test_support_components_cli: 204 passed, 5 skipped (the skips need a generated registry/named-skills.json; same as before).
- Tests are real: scratch copy with base (8c271ab57) src plus the new test files: 17 of the 20 new tests fail on base. The 3 that pass on base are guards, not regression tests: ordinary directory still replaced, never-registered id keeps the direct fallback, migration rollback on receipt-write failure (base refuses, so the link is unchanged anyway). Failures on base are assertion failures on behaviour, not import errors.

## Original findings re-run against the new code (head registry from ~/nov-wt/final-verify, git and the pinned fetch stubbed, scratch cwd)
- F3 closed. gsd-build/get-shit-done -> open-gsd/get-shit-done, gsd-build/gsd-ship -> open-gsd/gsd-ship, trailhq/graft -> trailhq/trail-code, each with "Note: <old> was renamed to <new>." on stderr. garrytan/gbrain-upgrade, mattpocock/setup-matt-pocock-skills, garrytan/setup-deploy are refused ("now a support piece of <ids>; install one of those"); no clone. All 9 formerNamedIds resolve to a refusal; none is also an alias. Alias map: 64 entries, no dead targets, no chains. Bare slug setup-deploy and never-registered gaiabot/gaia-triage still return None (generic fallback unchanged). SupportPieceIdError subclasses ValueError, which every caller (gaia install, gaia skills install incl. --suite, skills info) already catches -> stderr + exit 1. Share bundle entry with an old support id returns "failed" without using the bundle's github link.
- F1 closed. Symlink at .claude/skills/setup-deploy into an old branch cache, recorded in install-manifest under garrytan/setup-deploy: install_support_components('garrytan/gstack') replaces it with the pinned piece (marker present, not a link), the old cache target is untouched (link removed, never followed), the manifest entry is dropped, a stderr note is printed. Unrecorded occupant (sync-gbrain, hand-made dir) is still refused, now with "move or remove <path> yourself, then rerun the install"; occupant recorded under another id gets "run `gaia skills uninstall <id>`". Suite test shows install_suite returns True over a migratable copy. Rollback on receipt-write failure restores the link and keeps the manifest entry. The pinned fetch (_fetch_pinned_source, hash checks) is still on the migration path.
- F2 closed. Direct URL install of .../gstack/blob/main/setup-deploy/SKILL.md over the installed piece: refused ("it is the support piece 'setup-deploy' pinned to 2402a652da5b, installed for garrytan/gstack ..."), payload intact. Share bundle entry other/setup-deploy with a github link to the same slug: "failed", payload intact. Refusal is placed before the only delete in the occupied-target branch of _install_single.

## Security / regression checks
- Deletes: migration renames the occupant to a sibling backup name it just verified is free, then unlinks a link (os.remove, never follows) or rmtree's a real directory, all inside the skills root; rollback restores it. supportPieceRefusal never follows a link at the target: receipt match is lexical (parent realpath + basename, receipt paths are resolved), marker is only read inside a non-link directory; a link swapped in at a receipt path is still refused. Path confinement in _install_single unchanged.
- Migration requires: no receipt for the piece, manifest entry id == formerNamedId, same location, same lexical localPath. Anything else keeps refusing.
- All new messages go to stderr; stdout unchanged.
- Unreachable-in-practice note (not a finding): the "location changed" old-path cleanup at the end of _install_single is not guarded by supportPieceRefusal; reaching a support piece there needs a manifest entry pointing at a piece path, which the F1/F2 guards prevent (only a failed manifest save after migration, which warns, could leave one).

## Nits (non-blocking)
- N1 tests: new helper names with underscores (`_stage`, `_registry`, `_world`, `_bundle`, `mock_run_git`, lambda params `_record`, `_cache`, `_args`, `_kwargs`, `_cacheSkill`). They follow the existing helper style in the same files (`_nested`, `_write_json_registry`), so arguably "existing template"; source code names are all camelCase.
- N2 install.py: supportPieceRefusal runs after the clone/pull, so a refused install still clones (prints "Cloning ..." on stdout first). Harmless, slightly wasteful.
- N3 install.py: the F2 remedy text reads "Uninstall garrytan/gstack first (`gaia skills uninstall <id>`)", which is clunky when several targets are listed; wording only.
- N4 install.py: supportFormerIds returns {} when components.json is unreadable, so a former id would then fall through to the direct clone; acceptable degraded mode, consistent with how the support install itself reports the broken manifest.

Scratch (/tmp/nov-final/rvfix-install) and pytest basetemps deleted.
