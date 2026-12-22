# Founder choices, Steward Ultra 2026-12-13

## Founder session — 2026-12-14

Source: direct founder instruction (individual decision times not supplied). Verbatim decisions below with option headings. Amendments control. No other card is decided. This is not an executor receipt or release approval.

These are the founder's decisions from this session. Record them in the current campaign's "FOUNDER-CHOICES.md", using the card IDs, selected option IDs where applicable, the founder's amendments, and the session date before execution.

There are 13 decided cards. For the decisions amended verbally, the amendments override the original recommended option.

Security and trust

### FD-01 — `extend-2283-all-52` — Extend the #2283 reconciliation to all 52 findings

FD-01: Credential findings. APPROVED

Extend reconciliation to all 52 credential-shaped findings.

- Reconcile the 39 previously ruled findings.
- Examine the 13 newer findings.
- Require independent verification and disposition records.
- Escalate potentially live credentials or findings needing a new security ruling.
- Never expose secret values in logs or reports.

### FD-02 — `sensor-skips-frozen` — Rule that trust_stamp_stale does not apply to frozen skills

FD-02: Frozen trust stamps. APPROVED

Exclude frozen skills from stale trust-stamp detection.

Preserve their intentionally locked values and existing ratings. Do not restamp frozen skills merely to silence the sensor. Retain frozen-skill integrity checks.

### FD-03 — Founder amendment replaces the listed options

FD-03: Trust calibration. REVISED DIRECTIVE

Calibration should be methodology-driven automation, not routine founder escalation.

Inspect the existing Trust Methodology and "trust-calibration-drift" playbook. The current policy already allows eligible, below-ceiling promotions through the governed Class B route.

Make that existing route work correctly:

- Determine eligibility mechanically from the methodology.
- Apply permitted changes through "gaia dev calibrate", subject to its preflight checks.
- Do not manually promote the two Emil Kowalski skills merely because they appeared on this card.
- Do not override Origin restrictions, star bars, caps, prior governed demotions, frozen-state protections, or other methodology rules.
- Keep genuinely prohibited or governance-changing cases in their appropriate review queue.

The objective is reliable automation of already-authorized calibration, not blanket authority to alter trust policy.

Important dependency: No new calibration changes may merge into "main" until the historical weekly-report recovery described below has landed.

### FD-22 — `re-review-and-reland` — Re-review the two narrowed files and authorize re-landing them with updated pins

FD-22: Protected source fixes. APPROVED

Independently re-review the exception-handling fixes in "auth.py" and "jev.py".

Reapply only verified changes and update their protected source hashes through the appropriate governed process. Do not bypass integrity checks.

Issues and pull requests

### FD-04 — `pilot-b-then-n10` — Run pilot-b (3 issues), then authorize an exact-ID pilot of 10

FD-04: Routine issue closures. APPROVED

Execute the three previously approved pilot-b closures (#1926, #1929, #1930).

After verifying the pilot, run the authorized exact-ID pilot of 10 additional proven issues.

- Record exact issue IDs and decision evidence.
- Preserve the canonical executor's safety gates.
- Require a fresh issue census.
- Do not globally enable unrestricted issue writes.

### FD-05 — `record-1796-intentional-rule-proposals` — Record the #1796 flag as intentional (the record was repointed) and rule on the three proposals as written

FD-05: Issue-suite reconciliation. APPROVED WITH CLARIFICATION

- Resolve the #1796 discrepancy as an intentional repository repointing.
- Process the documented issue-suite disposition proposals within their proven authority.
- Keep unresolved HyperFrames candidate #1996 on hold until its upstream evidence is verified.
- Do not fabricate missing candidate evidence or silently accept a new registry entry.

### FD-23 — `close-20-now-8-on-merge` — Authorize closing the 20 now and the 8 when the integration PR merges, each with a proof comment

FD-23: Verified issue closures. APPROVED

Close 20 issues independently proven fixed on "main", with supporting proof comments.

After the Steward integration PR lands, close the eight additional issues proved fully fixed by that merge.

Keep partially repaired issues open.

Release, reports, and workflow repairs

### FD-06 — Founder amendment replaces the listed options

FD-06: Release PRs. REVISED DIRECTIVE

Inspect "PR #2672" (https://github.com/gaia-research/gaia-skill-tree/pull/2672) and "PR #2673" (https://github.com/gaia-research/gaia-skill-tree/pull/2673).

The founder suspects redundant automated releases and authorizes closing redundant PRs, but only after checking whether they contain unreleased work.

Verified during the session:

- Latest published release: v10.0.1.
- "main" has subsequent source changes.
- #2672 proposes v10.0.2 and is blocked.
- #2673 proposes v10.1.0 and has conflicts.

Reconcile the intended release contents, version, and generated artifacts. Preserve real changes. Close obsolete proposals with an explanatory comment.

Do not issue an unnecessary release, and do not trigger release publication without satisfying its existing release gates.

### FD-07 — Founder amendment replaces the listed options

FD-07: Weekly report. REVISED DIRECTIVE

Land Week 50. Never discard it merely because a newer report exists.

"PR #2674" (https://github.com/gaia-research/gaia-skill-tree/pull/2674) contains the missing Week 50 JSON, HTML, and archive updates.

- Preserve every existing archive entry.
- Restore the structured-data metadata unexpectedly removed from the archive page.
- Bring the PR current with "main".
- Ensure required checks pass.
- Independently verify the JSON, HTML, archive links, and public contracts.
- Merge the verified report without changing its historical data.

Also execute the related historical recovery directive below.

### FD-25 — `authorize-workflow-set` — Authorize one follow-up campaign for the four workflow and release issues, with explicit workflow-edit authority

FD-25: Workflow defects. APPROVED

Deliver one focused, independently reviewed repair campaign for:

- #2338
- #2496, limited to its approved loud-fallback correction
- #2497
- #2501

Keep unrelated registry and scoring decisions outside the scope.

CI and scheduled workflows

### FD-08 — `set-v2-true` — Set STEWARD_ISSUE_HYGIENE_V2=true now (staging variables left off)

FD-08: Upstream Watcher. APPROVED

Enable the repository-aware v2 workflow ("STEWARD_ISSUE_HYGIENE_V2=true") as the narrower initial route.

Verify with a manual dry run before relying on the next schedule. Leave the staging variables unchanged unless independently authorized. Do not mutate sibling skill records as a workaround.

### FD-09 — `edit-workflow-label` — Edit the workflow to use the existing 'evidence' label only

FD-09: Evidence Health Check. APPROVED

Replace the nonexistent "automated" label with the existing "evidence" label, then verify the weekly workflow succeeds.

Investigate other failures independently rather than assuming this single correction resolves every reported URL problem.

### FD-10 — `record-on-review-branch` — Record the current drift on a review/meta branch

FD-10: Arbor drift. APPROVED

Record current upstream drift on a review/meta branch.

Preserve source evidence and distinguish changed links from unavailable sources. Keep unresolved relink-or-freeze questions separate, and do not silently alter trust or frozen records.

3. Additional binding directive: Historical report recovery

Governing issue: "#2680" (https://github.com/gaia-research/gaia-skill-tree/issues/2680)

The founder explicitly ordered Steward to detect missing historical weekly reports and recover them before new trust calibrations merge.

Implement the following:

1. Add an exhaustive, read-only Steward sensor for missing, incomplete, or accidentally pruned weekly reports.
2. Integrate the sensor with policy, debt tracking, bounded remediation routing, and tests.
3. Make Steward propose independently reviewable recovery PRs where historical evidence permits.
4. Recover missing Weeks 46 and 49, using exact historical artifacts when available or reproducible reconstruction from historical repository inputs.
5. Preserve source dates, source commit identities, and provenance. Never rebuild old weeks using today's rankings.
6. Preserve and land Week 50, already in PR #2674.
7. Check Week 51's scheduled reporting state and reconcile it if overdue or missing.
8. Preserve all existing report files, permanent URLs, archive entries, structured metadata, and canonical JSON contracts.

Known historical input commits:

- Week 46: "f27bfd1881ee96d14c28c7474914f11743f741c3"
- Week 49: "4c1f2724daf74a60e1e80fae181efce85e49d4da"

Neither missing week was found as a committed report on "main"; use these historical projections only with explicit reconstruction provenance.

Mandatory landing order

1. Restore and verify historical report gaps.
2. Land and verify Week 50 and any eligible newer report.
3. Confirm the archive is complete and correct.
4. Only then merge new calibration changes.

Do not rewrite historical metrics to fit today's state.

## Original review surface

The review surface is `founder-decisions.html` in this directory, also published as a private
claude.ai Artifact: https://claude.ai/artifact/5PWXmuBrqLSx6TaSXwGhZB
(slug `23891dcf-c818-460f-b678-f548f21c8e22`; choices are stored in its database, collection
`decisions`, one document per card id; only the owner can write).

When the founder chooses, the agent that reads the choices records them here word for word, with
the card id, the option id, the option label, any note, and the time, before acting on any of
them. A choice approves only what its card states. If the Artifact is unavailable, the page's
"Copy as JSON" output pasted into a session is the same record.
