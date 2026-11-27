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
