# HOLD-047 / HOLD-017 — support skill and Laravel decision packet

## Why the support change stops before code

The founder’s rule is clear: a support skill cannot hold Origin. What existing records become, however, differs between the only two precedents. Installer support at `90bde9d40` is a separate unranked, pinned component object; it has install provenance and dependency checks but no place in the named skill/Origin index. The October L4 precedents used “support skill” as rationale to decline intake, not as a flag on a ranked record. Neither establishes “Named and ranked, but Origin-ineligible.” An exclusion-only flag would therefore be a new product model; migrating to installer support would unpublish the ranked records and require pinned install provenance. The execution brief says to stop if the historical concept differs. No CLI, schema, Origin exception, link, or rank writes for these HOLDs.

## Explicit scope options

Pinned `docs/graph/named/index.json` at `8a257fdff` and `d77304036` agree:

| `framework-upgrade` child | Published level / grade / TM | Origin now |
|---|---|---|
| `garrytan/gbrain-upgrade` | 2★ / C / 49.90 | Yes (tie) |
| `heygen-com/remotion-to-hyperframes` | 2★ / C / 49.90 | Yes (tie) |
| `remotion-dev/remotion-upgrade` | 1★ / ungraded / 0.00 | No |
| `laravel/upgrade-laravel-v13` | 1★ / A / 159.24 | No |

Recommend asking Lead to confirm the first three as the non-Laravel cohort (the card names only the two tied holders), and preserve Laravel custody separately. Ranked-but-ineligible would preserve their ranks and vacate the bucket after removing both holders; unranked would change publication/install semantics too. Do not infer which consequence was approved.

Laravel published at 2★ then 1★, not a verified frozen 4★. Registry commit `ef757632c` is the registry-only/link investigation; `748518d64` appraised the source and repo, using `laravel/boost` and its `UpgradeLaravelV13.php` path as evidence rather than an approved install link. Trust grade A does not authorize 4★ or Origin. The card asserts freeze custody even though the current frozen predicate does not detect a self-lock. Treat as protected and do not write. Upstream verification at `laravel/boost@7b70eb11fa402e6edb3ee1b1ed05c92ae5927bd0`: [`UpgradeLaravelV13.php`](https://github.com/laravel/boost/blob/7b70eb11fa402e6edb3ee1b1ed05c92ae5927bd0/src/Mcp/Prompts/UpgradeLaravelv13/UpgradeLaravelV13.php) registers `upgrade-laravel-v13` as an MCP prompt for Laravel `>=12.0.0 <13.0.0` and renders a sibling [Blade guide](https://github.com/laravel/boost/blob/7b70eb11fa402e6edb3ee1b1ed05c92ae5927bd0/src/Mcp/Prompts/UpgradeLaravelv13/upgrade-laravel-v13.blade.php). `src/Mcp/Boost.php` includes the class. This proves the named capability exists as a first-party MCP prompt, not a standalone `SKILL.md`, repo rename, configured Gaia install link, or successful live install. No new evidence row or custody/rank change.
