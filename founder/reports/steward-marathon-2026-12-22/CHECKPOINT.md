# Steward marathon, 22 December 2026: checkpoint

Operational record for resuming the run. The public account of the marathon is the Meta report; this file is not a second report.

## Baseline

Observed on `main` at `abc282582`, 2026-12-22 08:51 UTC. Receipt `steward-20261222T085146Z-ac62657297dd75d4`, shared run
`run-20261222T085037Z-1e1ccc64`.

- Detectors: 33 of 33 evaluated, none unknown, none skipped. All driver inputs were fresh (issue and pull request censuses, CI runs,
  dependency advisories, restored test history).
- Open debt: 259 (Class A 1, Class B 185, Class C 73).
- Open pull requests: 32. Open issues: 261 (the issue census lists 293 rows, because it counts pull requests too).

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
| #2735, #2703, #2708, #2704, #2712, #2691, #2690 | adopted whole in the first Steward landing |
| #2679 | adopted in the first Steward landing, except the parts listed below |
| #2684 | superseded by #2735 (same fix, and #2684 left a test failing) |
| #2715 | not adopted, left open: it narrows the stop that #2708 adds, so it can follow as its own change |
| #2683, #2692, #2686 | adopted in the founder's pull request, #2759 (they change Steward policy, decision records and privileged workflows) |
| #2674, #2694, #2746, #2713, #2714 | superseded by weeks 50 to 52 rebuilt in order in the first Steward landing, payload bytes unchanged. Left open for the founder: closing them is outside the grant, and routine 19 refuses to write until `prMaintenance.writeCoordination` is set up |
| #2742, #2702, #2705, #2734 | dated records under `founder/reports/`; adopted whole in the first Steward landing. The 15 founder choices in #2742 were read back from the review page and match its record word for word |
| #2741 | founder decision (issue-closure switch) |
| #2752, #2753, #2755 and `integration/holiday-2026` | owned by another active session; not touched |
| #2709, #2698, #2677, #2711, #2699 | left open: founder-owned text, a privacy edit, an unverified model route, a stale changelog, and evidence files outside this route |
| #2696, #2660 | out of scope: a release, and a separate research campaign on hold |

Left out of #2679 on purpose: its versions of #2608 and #2618 (the adopted pull requests are better; its frozen-skill lookup failed open), its archive proof
(#2712 replaces it), its fixes for #2594 and #2635 (another session's branch owns them), and the founder-gated files: `steward.yml`, `steward-full.yml`,
`verify-evidence.yml` and the 10-issue closure pilot (#2741 replaces it).

**December cards handled without an answer:** FD-16 (five unused page scripts deleted), FD-17 (four of its eight sample pages rewritten, none excluded) and FD-24 (which docs steps may fail softly)
had no founder answer. #2757 did them as routine engineering under the 22 December ruling and says so; a revert restores each one.

## Landings

| Landing | Merge commit | Reviewed head | What it brought |
|---|---|---|---|
| Governance bootstrap, #2754 | `e271db916` | `b1174e6fd` | `/gaia-steward-full --oneshot`, ADR-0001 |
| First Steward landing, #2757 | `3b565c07e` | `b3976a992` | twelve adopted pull requests, weekly reports 50 to 52, runner and detector repairs |
| Second Steward landing, #2758 | `af76c11be` | `57ddbd890` | fresh weekly data, safer page scripts, a docs check that changes nothing, the founder queue |
| Last landing | see its pull request | | the Meta report, "Copy page for agents" on all 161 footer pages (it worked on 5), two test clean-ups; this file travels with it |
| Founder pull request, #2759 | open, founder merge only | | sixteen changes to policy, decision records and workflows |

**Issues closed after the landings:** #2733 by #2758; #2498, #2516, #2608, #2618 and #2700 by keyword; #2499, #2508, #2510 and #2625 with proof under founder card FD-23. #2680 was closed by keyword
and reopened, because its detector waits in the founder's pull request.

## Steward runs

- `run-20261222T085037Z-1e1ccc64`: baseline on `main` `abc282582`. 33 of 33 detectors evaluated, 259 open debts.
- `run-20261222T140348Z-ff20a4a3`: full lifecycle on the integration branch after the first landing. Every detector evaluated, 138 open debts, three dispatches. It ended as failed because
  the machine's time limit stopped a scan during verification. The three builds stayed in shared custody.
- `run-20261222T150040Z-5ea2cf0a`: `--verify`, blocked because the pull request census had passed its one-hour limit. All three checks were deferred and no attempt was used.
- `run-20261222T152102Z-69bc41b7`: `--verify` with a fresh census, completed. Nothing was dispatched a second time.
- Scan of `main` at `af76c11be`, receipt `steward-20261222T154619Z-bbb8520cfd33ec8f`: 33 of 33 detectors evaluated, 138 open debts (A 1, B 84, C 53); 125 of the baseline's
  findings are gone (20 of them false alarms about frozen skills, retired by the detector repair in #2735) and 4 are new (the three superseded weekly pull requests and a conflict on #2713).

| Dispatch | Build | Outcome |
|---|---|---|
| `emilkowalski/apple-design`, 2 to 3 stars | `f2c19ba93` | verified, held at integration |
| `emilkowalski/emil-design-eng`, 2 to 3 stars | `895019262` | verified, held at integration |
| `hikari9/auto-office` suite review (#2693) | `8b29add3d` | rejected by its verifier: the question to the founder left out the decision in #2564 to keep the registry pin, and that approving detaches the Arbor records with `t3dotgg/sol-loop`. One attempt is left |

**Why both calibrations are held:** the founder ruled on 2026-12-01 (HOLD-007 and HOLD-008) that both skills stay at 2 stars. FD-03 and e-2736 came later and are general.
Neither takes that ruling back, so the founder decides (card MD-10). Do not land either before then.

## Resume here

1. `gaia dev oneshot status oneshot-1983df93c951`, then this file, then the shared ledger (`GAIA_STEWARD_LEDGER_MAX_BYTES=67108864`, `--ledger git --evidence git`).
2. All three landings are done once this file is on `main`. What is left waits for the founder: the decision page
   (https://claude.ai/artifact/Jxy2Zr1QERxRpmFJ5QjTsY, private, cards MD-01 to MD-10). Copy each choice word for word into this folder before acting on it.
3. The founder's pull request #2759 carries what the gate refuses. Never move those files into a landing. After its merge: rescan, then review the 52 credential findings one by one.
4. Card MD-08 has its change ready on a local branch only (`docs/css/paper-shell.css`, `scripts/render_tui_preview.py`); rebuild it from the card if the container is gone.
5. Card MD-10: both calibrations can be rebuilt with `gaia dev calibrate <skill> 3★`; their verified diffs are in Steward custody.

**Left as findings on purpose:** `atlas-core.js`, `trust-lifecycle.js` and `page-ia.js` keep four markup writes (see #2758); `check_html_sinks.py` and `check_taxonomy_authority.py`
each keep their own small file walker, so that either guard works alone; the Arbor upstream check is red because 23 of 42 watched skills changed at their source.
