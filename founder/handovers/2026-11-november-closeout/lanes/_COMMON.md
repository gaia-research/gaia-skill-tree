# Common contract for every November closeout lane

Campaign record: `founder/handovers/2026-11-november-closeout/CAMPAIGN.md` (read the roster, the lead rulings and the handoff contract). The local copy is at `~/nov-wt/campaign/founder/handovers/2026-11-november-closeout/`.

## Git
- Work only in the worktree you were given. Before every commit and push run `git branch --show-current` and confirm it is your lane branch.
- Commit as `Marcus Tiongson <153011150+mbtiongson1@users.noreply.github.com>` (already configured). Audit `git log --format='%an <%ae>'` before pushing.
- Commit and push after each logical unit. A pushed commit survives a cutoff; a local one does not. Commit first, then run tests.
- Feature PRs target the lane's integration branch, never `main`. Merge commits only (squash is disabled). **Never merge your own PR.** The Lead merges into the integration branch after independent review.
- Multiline PR bodies: `gh pr create --body-file <file>`, then verify with `gh pr view --json body --jq .body`.
- No binary masters in git: screenshots and images enter the repo only as optimized `.webp`.

## Authority
- Repo law lives in `CLAUDE.md`. In particular: no direct edits to `registry/nodes/` or `registry/named/`; do not commit regenerated Class S artifacts unless your lane says so; no hex colours in `docs/**/*.{js,css}`; frontend changes are founder-gated before `main`.
- No invented data, evidence, edges, benchmarks or ranking changes.
- Stay inside your lane's write scope. If you need a file outside it, stop and say so in your handoff.

## Capacity
- Hydrogen quota is shared between Pi and Agy. Run at most two Hydrogen workers at once inside a lane.
- If a provider reports quota exhaustion: commit and push what you have, write the handoff with status `BLOCKED: quota` and the provider message verbatim, then stop. Do not switch models.
- No model or effort substitution. If a seat you need is unavailable, stop and report it.

## Handoff
Write `founder/handovers/2026-11-november-closeout/lanes/<LANE>.md` **in your own lane branch** (so it travels with your PR) with, per PR:
- PR number and URL
- exact HEAD SHA
- verification receipt (commands run, exit codes, what was checked by whom, independent reviewer verdict)
- `READY FOR REVIEW` or `BLOCKED` (with the precise blocker)
- the seats you actually used: agent name, provider/model, effort, outcome

Update it at every milestone, not only at the end.
