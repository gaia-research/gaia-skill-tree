# HOLD-080–082 — Steward custody research only

## HOLD-080 — Meta Guard timeout proposal

Preserved commit `fd8f210486e00348ea4ec08813fb6bfa15e5cd3b` adds only 5/30/5 minute job timeouts. Both the base and the preserved attempt fetch Git history (`apex-gate` uses `fetch-depth: 0` and `filter: blob:none`). The escalated *no-history* point is about successful job runtime samples, not Git history availability. `apex-gate` is conditional, checks out the base worktree, installs dependencies, and builds a base index before validating sign-offs. Both versions still use `actions/checkout@v4` and `actions/setup-python@v5`. Do not count a sibling timing run or assume a 30-minute default without an accepted independently verified no-history input for this job.

The existing `steward-workflow-timeout-no-history-2283` ruling requires readable sampled history, fail-closed classification, and declared wait bounds. The accepted history-fetch route can produce that proof for scoped Steward work; this closeout is research-only and did not query Actions, rerun workflows, pin action tags, or change the preserved branch. Recommendation: keep the mixed action-integrity/timing question with Lead; resolve dependencies and proof route before taking any timeout-only PR.

## HOLD-081 — SecretScanSensor findings

The card says 52 historical findings (39 in `docs/agents/security/2283-dispositions.json`, 13 newer). Only the recorded 39-row matrix was re-counted: D1 16, D2 14, D3 9; no canonical disposition files under `founder/steward/security-dispositions/` in the tracked snapshot. The 13 newer findings and sensor liveness are not established by reading the matrix; 52 findings is not 52 confirmed credentials. No raw source, token, or fingerprint reviewed here, no scanner rerun, and no security records changed.

`steward-credential-reconciliation-2283` requires exact finding identity, source-bound independent verification, canonical disposition, and re-observation, with ambiguous or genuinely live material remaining in secure Class C escalation. Preserve founder-only custody for this hold. Do not ask the Lead to paste secret content or adopt a blanket scanner exception.

## HOLD-082 — Wave 2B rank custody

`steward-rank-governance-2026-11-23` refuses automatic 1★ demotions without per-skill WHY, lost-link reconciliation and a separate human ruling. The handoff's 5 frozen recomputation items and 16 stale-stamp holds are not permission to write. Until each item is identified and individually passed, keep the held 50.0→49.9 stamps and preflight-refused actions unchanged. Later explicit Nov 30 hold decisions are case-specific (`HOLD-004` only), not a retroactive batch grant. `gaiabot/repo-docs-before-pr` was removed previously (`58ce323de` on the base); do not repeat the removal or reopen its non-skill decision. No Steward or frozen-record writes made.
