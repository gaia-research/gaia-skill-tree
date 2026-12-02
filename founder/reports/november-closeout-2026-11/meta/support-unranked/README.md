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
`founder/handovers/2026-11-november-closeout/CAMPAIGN.md`.

## What this directory holds

- `records/<contributor>/<slug>.md`: each retired Named Skill's final file (frontmatter,
  evidence and timeline) exactly as it stood at `b86da4b5f`, copied before
  `gaia dev support migrate` ran. Six of the nine were refused (see the table) and still exist
  in `registry/named/`; their copies are the pre-migration snapshot for the follow-up run.
- `records.json`: each record's last rank, Trust Magnitude, grade, bucket, evidence-row count
  and install link.
- `records/remotion-dev/remotion-upgrade.md`: founder Q-A "remove". It was already removed with
  `gaia dev rm` in #2602 (commit `a5906f75c`); the copy is its file at `a5906f75c^`, kept here so
  every record from this ruling is traceable from one place.

The CLI writes its own per-piece migration records under `registry/support/migrations/`; each
manifest entry's `formerNamedId` points back to the retired id.

## Records

| Named Skill | Last rank / TM / grade | Support piece of | Status in this PR |
|---|---|---|---|
| `garrytan/gbrain-upgrade` | 2★ / 49.90 / C | `garrytan/gbrain` | migrated |
| `heygen-com/remotion-to-hyperframes` | 2★ / 49.90 / C | `heygen-com/hyperframes` | migrated |
| `garrytan/gstack-upgrade` | 2★ / 36.00 / C | `garrytan/gstack` | **refused** by `gaia dev support migrate` (still unlocked in a user skill tree); record unchanged |
| `garrytan/setup-gbrain` | 2★ / 36.00 / C | `garrytan/gbrain`, `garrytan/gstack` | **refused** by `gaia dev support migrate` (still unlocked in a user skill tree); record unchanged |
| `garrytan/sync-gbrain` | 2★ / 36.00 / C | `garrytan/gbrain`, `garrytan/gstack` | **refused** by `gaia dev support migrate` (still unlocked in a user skill tree); record unchanged |
| `garrytan/setup-browser-cookies` | 2★ / 36.00 / C | `garrytan/browse`, `garrytan/gstack` | **refused** by `gaia dev support migrate` (still unlocked in a user skill tree); record unchanged |
| `garrytan/setup-deploy` | 2★ / 36.00 / C | `garrytan/land-and-deploy`, `garrytan/gstack` | **refused** by `gaia dev support migrate` (still unlocked in a user skill tree); record unchanged |
| `mattpocock/setup-matt-pocock-skills` | 3★ / 56.21 / B | `mattpocock/engineering` | **refused** by `gaia dev support migrate` (still unlocked in a user skill tree); record unchanged |
| `firecrawl/firecrawl-build-onboarding` | 2★ / 49.90 / C | `firecrawl/firecrawl-skills` | migrated |
| `remotion-dev/remotion-upgrade` | 1★ / 0 / ungraded | removed (Q-A), #2602 | removed in #2602 |

Evidence rows retire with each record; they stay in git history and in the copies above.
