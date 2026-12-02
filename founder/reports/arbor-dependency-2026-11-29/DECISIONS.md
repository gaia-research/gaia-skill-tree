# Decision log: Arbor dependency and installation

Founder choices are recorded here **verbatim** before any work acts on them (CLAUDE.md § Founder review packets). The review surface is the claude.ai Artifact "Arbor Dependency & Installation Decision Board" (https://claude.ai/artifact/1gQXmVbkSyGVuzTYpmLo13, private to the owner). A card on the board approves only what that card states. The lead's recommendations in [`REPORT.md`](REPORT.md) §7 are not approvals.

States: **unresolved** (not yet asked) · **asked** (open on the board) · **approved** · **approved with changes** · **rejected** · **blocked** (cannot be decided until a prerequisite is decided).

| ID | Question | State | Founder choice (verbatim) | Recorded | Unlocks |
|---|---|---|---|---|---|
| Q1 | Dedicated Arbor operational graph and projection; Yggdrasil keeps identity, structure and support skills | **approved with changes** | A + note (see entry) | 2026-11-29T08:48:21Z | T1, W1 (rescoped) |
| Q2 | Evidence tiers for requirement declarations; `declaresNone` upstream-only | asked | — | — | T1 |
| Q3 | Executor authority (Tree for persistent; session executor location) | asked | — | — | T3, H2 |
| Q4 | Persistence default and consent memory | asked | — | — | H2 |
| Q5 | Shared dependency lifecycle (owned vs borrowed) | asked | — | — | T3 |
| Q6 | Permissions: elevation, credentials, cost-bearing services | asked | — | — | T3, H2 |
| Q7 | Supported environments first | asked | — | — | H2 |
| Q8 | Readiness threshold for `native` vs `essence-reduced` / `blocked` | asked | — | — | H1, H2 |
| Q9 | Sensor authority classes | asked | — | — | S1 |

## Entries

### Q1 — 2026-11-29T08:48:21Z (board version 1)

- **Question:** Should operational dependencies live in a dedicated Arbor graph, with Yggdrasil keeping identity and structure?
- **Choice:** `A`, "Dedicated Arbor operational graph"
- **Outcome:** `approved-with-changes`
- **Founder notes (verbatim):** "The second projection in website already exists. We can just add onto it a small frontend UI that lists dependencies for Arbor per skill page."

**Lead reading (not part of the decision):**
- Verified: the per-skill dossier already loads `graph/arbor/runtime/<id>/<sha>.json` (`docs/js/atlas-dossier.js:85`). Arbor data is also read by `atlas-core.js`, `arbor-people.js` and `contributor-spotlight.js`.
- W1 is therefore rescoped from "website/API exposure" to a small dependencies section on the existing Arbor per-skill dossier, reading the operational projection.
- Frontend changes stay founder-gated under CLAUDE.md, so W1 still needs your visual review before merge.
- Approving A does **not** ratify the draft contract field list in REPORT §3. T1 still lands as a reviewable schema PR.

### Board format change — 2026-11-29

The founder asked to see every question at once ("I prefer showing them"). From board version 3 on, all questions are visible with their dependencies marked and any of them can be answered. The dependency order stays as guidance.
