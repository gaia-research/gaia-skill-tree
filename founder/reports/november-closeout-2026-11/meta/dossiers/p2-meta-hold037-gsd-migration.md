# HOLD-037 — GSD migration proposal for Lead review

**Do not rename, retitle, transfer contributor ownership, or edit canonical evidence yet.** Founder asked to see TM and structure before landing. The Yggdrasil V evidence policy RFC is Lead-owned.

## Verified upstream identity

- `gsd-build/get-shit-done` is archived (live `gh repo view`, 64,113 stars, 2026-11-29 UTC); its pinned `main` README at `bdcaab2c752d9a33a1a1ca9acf3a3c81fb991815` explicitly directs all active project work to `open-gsd/gsd-core`. This is a project continuation, not two independent adopters. GitHub's listings report both as `isFork: false`; the archived README, not the fork flag, establishes continuity.
- `open-gsd/gsd-core` reports 11,927 stars; default branch `next` at `b9a94b644f52c9474a0b61af4db2fe344d10e68b`. README names GSD Core and the `@opengsd/gsd-core` runtime, and documents the same five-stage loop. The five current registry links are already on the new repo. Read all five component files from that SHA (receipt `b01af7b3a`): Discuss captures phase decisions, Plan writes and verifies phase plans, Execute runs the plans in waves, Verify performs conversational UAT, and Ship prepares/lands the PR after verification. They preserve the current five capability mappings and require the GSD runtime; no new component intake or nested suite is proposed.

## Read-only effective TM replay (generic nodes resolved)

| Scenario | Capstone TM / grade / published | Discuss, Execute, Plan, Ship (each) | Verify work |
|---|---|---|---|
| Base, current stored evidence | 169.31 / A / 4★ | 49.90 / C / 2★ | 52.56 / B / 3★ |
| Rename all six, no changes to evidence | 169.31 / A / 4★ | 169.31 / A / 2★ | 171.97 / A / 3★ |
| Rename, active repository stars only; retain applicable independent evidence | 107.68 / A / 4★ | 49.90 / C / 2★ | 52.56 / B / 3★ |
| Rename, retain archival repo evidence and add active stars, existing cap code | 169.24 / A / 4★ | 169.24 / A / 2★ | 171.90 / A / 3★ |
| Same evidence, counterfactual single shared component cap across the migration | 169.24 / A / 4★ | 49.90 / C / 2★ | 52.56 / B / 3★ |

The last two cases use current archived stars (64,113 vs the stored 64,413) and only existing historical `repo-own` metrics; no new active commit/contributor metrics were verified. The engine already has a **top-one `github-stars-own` plateau**, not a full sum of distinct repositories. `repo-own` has a separate 1/0.5/0.25 plateau. Under a naive rename, old-owner rows no longer match the new suite root, so the old shared baseline escapes the 49.9 cap. That would also move the `verification-before-completion` Origin from `obra/verification-before-completion` (3★, TM 97.81) at the existing stored levels. In the active-only scenario, no Origin changes (the capstone remains below `addy-osmani/agent-skills`, 4★ / TM 176.04). No scenario reaches S, and none adds an eligible independent S witness.

## Structure and recommendation

- Rename the capstone to `open-gsd/get-shit-done` **only after Lead approval**. Preserve the old project name/repo in historical attribution and source/timeline receipts. Use the live project as canonical runtime identity. Keep the same five generic mappings and child roles; ask the Lead whether to move all five child IDs to `open-gsd/` or keep their historical IDs while making the active repo explicit. The five existing generic refs are `brainstorming`, `subagent-driven-development`, `writing-plans`, `finishing-a-development-branch`, and `verification-before-completion`. Preserve original user-tree ownership and history unless a transfer is explicitly ratified; no frozen record is a target.
- The current CLI named rename changes path, ID, suite references, and timeline, but not named frontmatter `contributor`. Suite manifest rewrites replace exact IDs and do not move its path or update the `contributor` owner field. A correct cross-namespace migration must preflight these surfaces together, preserve the historical references that really describe the old identity, and fail on frozen or duplicate records. Do not work around those gaps with manual canonical edits.
- For the Lead's RFC: keep repo-specific raw measurements separately attributable, but treat a continuation and its retired archive as a single lineage for shared-component capping. Do not give both star counters full credit; current top-one star scoring is already protective for this case. Keep the archive as provenance, or cap any transition credit explicitly rather than letting a renamed owner bypass the shared cap. If retaining historical evidence as scoring authority is required, simulate a lineage-aware cap before authorizing any code. With the current engine and evidence, active-only scoring is the clean 4★ option and leaves components as they are.

Replay receipt: `p2-meta-hold037-scenarios.json`. No changes were applied.
