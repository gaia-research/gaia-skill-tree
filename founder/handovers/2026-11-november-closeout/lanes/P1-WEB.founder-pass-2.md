# P1-WEB — founder review, pass 2 (2026-11-28)

On the preview deployed from `design/nov26-atlas` @ `3cfef6db2` (run 46039687604; same code as cosmetics `b8d280993`).

## Founder's words (verbatim)

> Leaderboard -> skills should start with slash. 3D DAG - 4 star uniques make a bit quieter, and 5 star unique ultimate make more /overdrive with black hole distorting surroundings more and pronounced event horizon. For leaderboard in front page, group same-scored skills of the same author just like previous design. Other than that, magnificent job. Final third pass should be easy peasy.

## Triage (Lead)

| # | Item | Surface | Reading |
|---|---|---|---|
| 1 | Skills start with a slash | Leaderboard (`/trust/leaderboard/`: bars and ranked list) | Every skill name shown on the leaderboard uses the slash form (`/skill-name`), the same convention the Tree Explorer and dossier already use (`src/gaia_cli/formatting.py` slash-naming). Handles keep `@`. |
| 2 | 4★ Unique quieter | 3D DAG (Explore in 3D, Yggdrasil) | Lower the visual weight of 4★ Unique nodes (glow, size or pulse) so they sit below 5★; keep them distinct from Suite 4★. |
| 3 | 5★ Unique Ultimate: more overdrive | 3D DAG | Use `/impeccable` overdrive: a black hole that visibly distorts its surroundings (lensing of nearby nodes, edges and field) with a pronounced event horizon. Must respect reduced motion and the frame budget on a phone. |
| 4 | Group same-scored skills of one author | Home's compact leaderboard | As the previous design did: skills by the same author with the same score collapse into one grouped row (the full leaderboard already has a "Grouped" mode; Home should group by default). |

Everything else: approved by the founder ("magnificent job"). Pass 3 follows.

## Addendum (same pass, founder, verbatim)

> Hmm final nit -> I need to have easy entrance to skill heaven website almost everywhere in arbor so users can consume. Since skill heaven is the runtime that consumes arbor

| # | Item | Surface | Reading |
|---|---|---|---|
| 5 | Easy entrance to the Skill Heaven website almost everywhere in Arbor | Every Arbor-world surface (Home in Arbor, Arbor instrument/profiles, dossiers and skill views under the Arbor lens, Tree Explorer in Arbor, Observatory's Arbor room) | Skill Heaven is the runtime that consumes Arbor, so each Arbor surface carries a clear, consistent way into it: `https://gaia-research.github.io/gaia-skill-heaven/` (live, HTTP 200; repo `gaia-research/gaia-skill-heaven`). Where a specific skill is in view, the entrance should say how to use that skill in Skill Heaven (e.g. the plugin install line `claude plugin install skill-heaven@gaia-skill-heaven` and summon by id) rather than only a generic link. Designed into the stamped system (one component, Heaven/Hell/Ultra tokens), not a banner. Entrypoints: list every surface touched in the PR body per `docs/agents/design-entrypoints.md`. |
