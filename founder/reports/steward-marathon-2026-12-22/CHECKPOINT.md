# Steward marathon, 22 December 2026: checkpoint

Operational record for resuming the run. The public account of the marathon is the Meta report; this file is not a second report.

## Baseline

Observed on `main` at `abc282582`, 2026-12-22 08:51 UTC. Receipt `steward-20261222T085146Z-ac62657297dd75d4`, shared run
`run-20261222T085037Z-1e1ccc64`.

- Detectors: 33 of 33 evaluated, none unknown, none skipped. All driver inputs were fresh (issue and pull request censuses, CI runs,
  dependency advisories, restored test history).
- Open debt: 259 (Class A 1, Class B 185, Class C 73).
- Open pull requests: 32. Open issues: 293.

| Kind | Class | Open |
|---|---|---|
| issue_closure_ready | A | 1 (43 closures) |
| browser_sink_risk | B | 53 |
| swallowed_exception | B | 42 |
| workflow_hygiene | B | 27 |
| frontend_contract_drift | B | 21 |
| unused_import | B | 11 |
| code_duplication | B | 9 |
| unsafe_execution | B | 5 |
| trust_calibration_drift | B | 4 |
| issue_suite_review | B | 3 |
| routine pull requests (conflict 1, provenance 2, verification 3) | B | 6 |
| ci_failure | B | 2 |
| flaky_test | B | 1 |
| ungated_mutation | B | 1 |
| credential_leak | C | 52 |
| trust_stamp_stale | C | 20 (all frozen skills) |
| issue_founder_decision | C | 1 (#1796) |

## Authority

Founder ruling of 22 December 2026: [ADR-0001](../../../docs/adr/0001-steward-one-shot.md) and
[`steward-oneshot-2026-12-22`](../../steward/decisions/steward-oneshot-2026-12-22.json). Earlier rulings in force: the founder's choices of
14 December (carried with #2679) and 21 December (#2742).

Run grant: `oneshot-1983df93c951` on [#2756](https://github.com/gaia-research/gaia-skill-tree/issues/2756), 2026-12-22 12:41 UTC to 2026-12-29.
Governance bootstrap: #2754, merged as `e271db916`.

## Reconciliation of open pull requests (2026-12-22)

| Pull request | Outcome |
|---|---|
| #2735, #2703, #2708, #2704, #2712, #2691 | adopted whole in the first Steward landing |
| #2679, #2690 | adopted in the first Steward landing, except the parts listed below |
| #2684 | superseded by #2735 (same fix, and #2684 left a test failing) |
| #2715 | not adopted, left open: it narrows the stop that #2708 adds, so it can follow as its own change |
| #2683, #2692, #2686 | adopted in the founder's pull request (they change Steward policy, decision records and privileged workflows) |
| #2674, #2694, #2746, #2713, #2714 | superseded by weeks 50 to 52 rebuilt in order in the first Steward landing, payload bytes unchanged |
| #2742, #2702, #2705, #2734 | dated records under `founder/reports/`; adopted whole in the first Steward landing. The 15 founder choices in #2742 were read back from the review page and match its record word for word |
| #2741 | founder decision (issue-closure switch) |
| #2752, #2753, #2755 and `integration/holiday-2026` | owned by another active session; not touched |
| #2709, #2698, #2677, #2711, #2699 | left open: founder-owned text, a privacy edit, an unverified model route, a stale changelog, and evidence files outside this route |
| #2696, #2660 | out of scope: a release, and a separate research campaign on hold |

Left out of #2679 on purpose: its versions of #2608 and #2618 (the adopted pull requests are better; its frozen-skill lookup failed open), its archive proof
(#2712 replaces it), its fixes for #2594 and #2635 (another session's branch owns them), and the founder-gated files: `steward.yml`, `steward-full.yml`,
`verify-evidence.yml` and the 10-issue closure pilot (#2741 replaces it).

## Resume here

1. `gaia dev oneshot status oneshot-1983df93c951`, then this file, then the shared ledger (`GAIA_STEWARD_LEDGER_MAX_BYTES=67108864`, `--ledger git --evidence git`).
2. Landings, in order: Steward repairs with weekly reports 50 to 52 and the dated records; then the second repair batch and lane work; then the Meta report.
3. The founder's pull request carries what the gate refuses. Never move those files into a landing.
