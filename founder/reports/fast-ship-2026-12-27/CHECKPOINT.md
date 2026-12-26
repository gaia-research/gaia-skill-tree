# Fast ship campaign, 2026-12-27

Backlog campaign ordered by the founder. Integration branch: `dev/fast-ship-2026-12-27`, cut from `main` at
`9e2f6370e91cbdcff6e44d1519ff8ef3a4add24c`. Work lands here through pull requests with merge commits. Only the
aggregate pull request goes to `main`, and the founder merges it.

ADR-0002 (#2793) is not ratified. Nothing here relies on it.

## State found on `main` before any code was touched

| Issue | Already on `main` | Left to do |
|---|---|---|
| #1230 | `push.py` and `treeManager.py` no longer write `extra` | Slices 1 to 4 |
| #2770 | Part 1: evidence that matches the scanner is refused (`6ae6fd4c`). Parts 2 and 3 documented only (`e078d7c0`) | Automatic recovery, census refresh, one shared scan |
| #2420 | 64 MiB default (`f60bef02`) | One ledger snapshot per decision, telemetry that outlives the runner |
| #2512, #2495 | The writer runs on schedule since 2026-12-16. Run 51949295675 exits 0 with no identity refusal | `garrytan/gstack` and `ruvnet/ruflo` are still held by older issues, so nothing is written for them |
| #2500 | The local check and the skill text (`681df03b1`) | The written rule in `CLAUDE.md`, a check in CI |
| #2454 | The refusal names the stale file (`98425a76`) | A rebuild that touches only untracked catalogs |

## Merged into the integration branch

| PR | Head | Merge | Checks before the merge |
|---|---|---|---|
| #2789, #1230 slice 1 | `c0d7c44a3e8317ab6c7239b4623f8f641e41ce79` | `d0a030ba4b64415a2b93d9362f9d42bbbce76096` | Independent review of this head on 2026-12-26; CI 18 passed, 0 failed |
| #2790, #1230 slice 2 | `6418379e4131df1685309dff50351a8896d092c7` | `c3f2d66787b4be64157712225692e37c7eab546e` | Independent review of this head on 2026-12-26; CI 16 passed, 0 failed |
| #2684, sensor test | `5cde2c9a1565e1093ae17cfec23a31403b031792` | `c5fffabd4a46bf53243c60b6aeb1a21d41f72c67` | Test-only diff read by the coordinator; CI 16 passed, 0 failed |
| #2780, #2500 step 1 | `a9c31c20143c96c8a43e3992a4f5811fb70d248a` | `8de1a08d9e66906151e4c99a735a6ff9988ad8a7` | Independent review of this head on 2026-12-25; CI 12 passed, 0 failed |

The four were first merged together in a scratch worktree: 181 focused tests passed, and the taxonomy guard, the
OKF index check and the skill mirror check passed.

## Waits for the founder at the merge to `main`

- **#2789:** once on `main`, the next craft resync in `gaia-research` reads 163 fusion rows where it read none. 44 pairs
  on the craft page would show a different skill, and one test there fails. Details are in the comment on #2789.
- **#2789:** the fusion glyph is `◇`, as in `DESIGN.md` and `CONTEXT.md`. `registry/schema/meta.json` and the CLI use `◆`.
- **#2790:** changes public files under `docs/okf/` and removes two leftover pages.
- **#2780:** edits `CLAUDE.md`.
