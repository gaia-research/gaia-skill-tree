# Founder choices on the weekly brief of 2026-12-27 (G15)

Sent by the founder in a Claude Code session on 2027-01-02, as a copy of the brief page with the saved choice under each card. Recorded before anything was done on them.

The message, word for word:

> "Sending you decisions for G15 skill tree. Merge the ready ones once reconciled, better if we use an integration branch first then merge."

## Saved choices, word for word

No card carried a note. The option text is the page's own.

| Card | Question | Saved choice |
|---|---|---|
| M1 | Merge the 27 December campaign into main (#2797) | Option A: Merge #2797 with a merge commit |
| R1 | Cut release 10.1.0 | Option A: Release 10.1.0 after #2797, by the commands in #2784 |
| A1 | Fix the Actions setting behind every pull_request_target failure | Option A: Fix the Actions settings and re-run one run |
| M2 | #2775: build every release from its own snapshot | Option A: Merge #2775 |
| M3 | #2778: Trust Methodology page scores evidence as the engine does | Option A: Approve: update from main, mark ready, merge |
| G1 | ADR-0002: who waits for you at the merge (open point) | **Option B:** Rule: non-C, non-design floor changes merge on one independent review |
| S1 | Turn on issue-hygiene closures for one bounded batch (#2741) | Option A: Merge #2741 |
| X1 | Security sweep: Dependabot alerts and two Pillow alerts | Option A: Enable alerts on the three repos; leave Pillow open |
| X2 | Security sweep: one set of pinned GitHub Action versions | Option B: Approve one pinned set for all repos |
| E1 | Discovery scouts cannot reach their sources | **Option A:** Widen network scope for the scouts |
| AR1 | Arbor I campaign: 14 decisions open since 12-03 | Option B: Defer to January |
| I1 | Image-model policy: allow only two models | Option A: Merge research #363, then tree #2677 |
| W1 | Research site: mark the Gaia MCP card DEPRECATED (#374) | Option A: Approve and merge #374 |
| W2 | Who owns the benchmark submission schema? (research #383, G5) | Option A: Research owns it; remove the Tree dependency |
| H1 | Skill Heaven: product questions waiting for a human | **Option B:** Work through #450 in order |
| P1 | Agent roster: two playbook docs PRs | Option A: Merge #10 and #12; run the one-task trial |

## Where each one stood on 2027-01-02, before acting

| Card | State |
|---|---|
| M1 | #2797 already merged. Making "Stale Artifact Gate" a required check was not yet done. |
| M3 | #2778 already merged. |
| R1 | `v10.1.0` tagged, pre-release, not on PyPI. Tags, releases and PyPI stay the founder's. #2784 is closed. Its publish step used `--ref main`, which #2775 now refuses: publish 10.1.0 with `--ref v10.1.0`. The commands in #2882 are for 10.2.0. |
| AR1 | Deferred to January 2027. That month has begun, so the campaign is due for a ruling now; #2660 and heaven #307 stay drafts until then. |
| M2, G1, S1, I1, W1, W2, P1 | Acted on through the integration branches. |
| A1, X1, X2, E1, H1 | Settings, new work or the founder's answers; followed up after the merges. |
