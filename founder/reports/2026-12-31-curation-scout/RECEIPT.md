# Curation scout receipt, 2026-12-31 (G09 Trending Curation Scout)

Scheduled run, cloud lane. Repository `gaia-research/gaia-skill-tree` at `048eba289` (`origin/main` merge of #2869). `gh api user` matched the configured owner login before any write. No registry, evidence, score, star, Origin, schema or ledger change. No L4 decision was made or recorded.

**Outcome: discovery blocked in this lane; no candidates, so no L4 packet. Nothing pending in intake.**

## What was done and what it showed

| Step | Result | How it was checked |
|---|---|---|
| Environment | `doctor.py` reported dependencies FAIL and stale embeddings. `maintenance.sh`: 579 curation tests passed. `maintenance.sh --refresh` and `setup.sh` could not finish: `sentence-transformers` is absent and the torch install did not complete in the run budget (the run stopped it). Embeddings stay stale, so `gaia dev prefill` retrieval would be unavailable even with candidates. | `doctor.py`, `maintenance.sh`, `setup.sh` output |
| 1. Bot branches | None. | `git ls-remote --heads origin 'bot/*'` returned nothing |
| 2. Trending discovery | **Blocked.** The only manifest in the repo, `registry-for-review/discovered-artifacts/trending-manifest.yaml` (run id `trending-16-seeds-001`, generated 2026-07-11), lists four sources. `www.aitools.directory` and `awesome-skills.dev` are refused by this lane's network policy (HTTP 403 from the agent proxy). `github.com/gaia-research/skills` and `github.com/topics/gaia-skills` also return 403 here. GitHub access in this lane is scoped to this repository only, so source-repository listings and live star counts for external repositories cannot be read. Sources outside the manifest (`skillsmp.com`, `skillkit.io`) are refused too and were not substituted. | `curl` status codes and proxy lines, 2026-12-31 |
| 3. ev-scout / prefill for the top five | Not run: there are no candidates, and live stars cannot be checked. Nothing was invented. | n/a |
| 4. L4 packet | Not built: no new proposed generic. The two open founder-decided cards are already on the desk and are not new decisions (below). | n/a |
| 5. Pending intake | None pending. All 22 files in `registry-for-review/skill-batches/` validate (`scripts/validate_intake.py`: all checks passed) and every proposal has a named record for the same upstream repository. Exact `skill_file_url` match: the content batches and most 2026-08 to 2026-10 batches. The rest match by author and repository, with the registry link at a moved or commit-pinned path: firecrawl `agent-environment-auth` and `api-call-orchestration` (repo-level record `firecrawl-skills`; the other four firecrawl proposals match by skill name), `heygen-com/hyperframes`, `nateherkai/scroll-craft`, and `hikari9/auto-office` and `office-submit`. The 2026-12-28 and 2026-12-30 batches map to closed intake issues #2838 to #2845 and #2866. HyperFrames records retired upstream are already under founder review (#2740). | Script comparing batch `proposedSkills` with `registry/named-skills.json` and `registry/gaia.json`, built with `GAIA_OPERATOR_OVERRIDE=1 gaia dev build --registry-only` (gitignored catalogs only; `gaia whoami` showed `via: override`) |

## Reconciliation (no duplicates created)

- Run `oneshot-69ded799dd0e` (#2866, closed 2026-12-30) already decided 28 candidates: 1 NEW_GENERIC, 27 DEFER (the corrected final tally on #2866, which supersedes an earlier 2 MAP / 26 DEFER comment). They are not re-opened here.
- Frontier scout PR #2863 (2026-12-30, open) already covers the two native-platform security leads.
- Open intake with a recorded founder L4 decision (2026-12-21), unchanged: #2477 (needs the canonical `links.github` repository decision) and #2438 (batch build in standard mode). #1512 stays on hold (curator investigation). #1499 and #845 are not intake proposals.
- #1308 tracks automating trending setup. This run adds one fact to it: the checked-in manifest has no source reachable from the cloud lane.

## What would unblock discovery

One of: (a) allow the manifest's hosts and public GitHub reads for the source repositories in the cloud lane's network policy; or (b) replace the July seed manifest with sources the founder wants scouted that the lane can reach. Until then a scheduled run of this routine can only produce this kind of receipt.
