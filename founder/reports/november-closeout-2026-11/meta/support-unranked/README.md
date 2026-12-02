# Support skills go unranked: migration record (HOLD-047, option A)

Written 2026-12-02, before any removal, on branch `review/meta/dec02-support-migrate`
(base `dev/november-2026-meta` @ `b86da4b5f`).

## Rulings applied

- Founder, 2026-12-01 (support-skill plan, `founder-choices-2026-12-01-support-plan.json`):
  `{ "plan": "option-a", "q-a": "remove", "q-b": "support", "q-c": "this-sprint" }`.
  Earlier card note: "Support skills hold no ranks, but requires a skill that it supports.
  Otherwise, remove the skill entirely."
- Founder, 2026-12-02 (support candidates, `founder-choices-2026-12-02-support-candidates.json`):
  all seven candidates → `support`.

Both are recorded verbatim in
`founder/handovers/2026-11-november-closeout/CAMPAIGN.md` on the campaign branch
`docs/november-closeout-campaign` (#2529).

## What this directory holds

- `records/<contributor>/<slug>.md`: each retired Named Skill's final file (frontmatter,
  evidence and timeline) exactly as it stood at `b86da4b5f`, copied before
  `gaia dev support migrate` ran. Six of the nine were first refused because they were still
  unlocked in a user skill tree; #2616 taught `migrate` to drop that entry and log a `demote`
  event, and they were rerun with the same pins.
- `records.json`: each record's last rank, Trust Magnitude, grade, bucket, evidence-row count
  and install link.
- `records/remotion-dev/remotion-upgrade.md`: founder Q-A "remove". It was already removed with
  `gaia dev rm` in #2602 (commit `a5906f75c`); the copy is its file at `a5906f75c^`, kept here so
  every record from this ruling is traceable from one place.

The CLI writes its own per-piece migration records under `registry/support/migrations/`; each
manifest entry's `formerNamedId` points back to the retired id.

## Records

| Named Skill | Last rank / TM / grade | Support piece of | Status |
|---|---|---|---|
| `garrytan/gbrain-upgrade` | 2★ / 49.90 / C | `garrytan/gbrain` | migrated |
| `heygen-com/remotion-to-hyperframes` | 2★ / 49.90 / C | `heygen-com/hyperframes` | migrated |
| `garrytan/gstack-upgrade` | 2★ / 36.00 / C | `garrytan/gstack` | migrated (rerun after #2616; user-tree entry dropped with a `demote` event) |
| `garrytan/setup-gbrain` | 2★ / 36.00 / C | `garrytan/gbrain`, `garrytan/gstack` | migrated (rerun after #2616; user-tree entry dropped with a `demote` event) |
| `garrytan/sync-gbrain` | 2★ / 36.00 / C | `garrytan/gbrain`, `garrytan/gstack` | migrated (rerun after #2616; user-tree entry dropped with a `demote` event) |
| `garrytan/setup-browser-cookies` | 2★ / 36.00 / C | `garrytan/browse`, `garrytan/gstack` | migrated (rerun after #2616; user-tree entry dropped with a `demote` event) |
| `garrytan/setup-deploy` | 2★ / 36.00 / C | `garrytan/land-and-deploy`, `garrytan/gstack` | migrated (rerun after #2616; user-tree entry dropped with a `demote` event) |
| `mattpocock/setup-matt-pocock-skills` | 3★ / 56.21 / B | `mattpocock/engineering` | migrated (rerun after #2616; user-tree entry dropped with a `demote` event) |
| `firecrawl/firecrawl-build-onboarding` | 2★ / 49.90 / C | `firecrawl/firecrawl-skills` | migrated |
| `remotion-dev/remotion-upgrade` | 1★ / 0 / ungraded | removed (Q-A), #2602 | removed in #2602 |

Evidence rows retire with each record; they stay in git history and in the copies above.

## HOLD-047 closed

HOLD-047 (`framework-upgrade` Origin cluster) is closed in `../holds.json` as
`resolved-by-founder-ruling`, and its intake row in `../inputs/inputs-2026-11.json` is replaced by
a `PR#2614` receipt. Every row it named is gone: the support skills are now unranked pieces, and
`remotion-dev/remotion-upgrade` and `laravel/upgrade-laravel-v13` were removed in #2602. The
`supportSkill` mark is retired in the same PR as this closure. `closeout-ledger.json`,
`closeout-report.md` and `checkpoint.json` are run outputs; they still show the hold until
the next `scripts.monthly_closeout run` (post-cutoff reconciliation).
