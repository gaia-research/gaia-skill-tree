# Completion receipts — 2026-12-14 UTC

- Observation on b6dd6fe30: run-20261214T072817Z-6b0c3235, 147 open (A 1 / B 73 / C 73). No unknown sensors. Test history, CI health, dependency advisories and browser rendering not evaluated. Not comparable to 165. Browser: Playwright missing.
- FD-08: V2 set true, no staging variables. [Manual batch dry run](https://github.com/gaia-research/gaia-skill-tree/actions/runs/49235312313) succeeded on f4526cfb5; writeReadiness false, actual creates/updates 0/0, held 13, planned 1. Not a scheduled write test.
- #2678 closed after independent ancestry and two-file equality check against #2679; separately authorized by the integration directive, not an additional card.
- FD-23: main f4526cfb5, [prior independent proof](ISSUE-RECONCILIATION.md), targeted Python 555 passed / 4 skipped plus 4 case/mismatch tests, Node 28 passed, taxonomy guard passed; graph schema zero errors, OG zero missing PNGs, badge registry parity excluding generatedAt, zero untyped evidence. GraphQL read-back verified COMPLETED and a proof comment for each:
  - [#1202](https://github.com/gaia-research/gaia-skill-tree/issues/1202#issuecomment-7691134019)
  - [#1231](https://github.com/gaia-research/gaia-skill-tree/issues/1231#issuecomment-7691135707)
  - [#2042](https://github.com/gaia-research/gaia-skill-tree/issues/2042#issuecomment-7691137759)
  - [#2050](https://github.com/gaia-research/gaia-skill-tree/issues/2050#issuecomment-7691139468)
  - [#2052](https://github.com/gaia-research/gaia-skill-tree/issues/2052#issuecomment-7691141189)
  - [#2055](https://github.com/gaia-research/gaia-skill-tree/issues/2055#issuecomment-7691142643)
  - [#2088](https://github.com/gaia-research/gaia-skill-tree/issues/2088#issuecomment-7691144157)
  - [#2138](https://github.com/gaia-research/gaia-skill-tree/issues/2138#issuecomment-7691145687)
  - [#2152](https://github.com/gaia-research/gaia-skill-tree/issues/2152#issuecomment-7691207420)
  - [#2201](https://github.com/gaia-research/gaia-skill-tree/issues/2201#issuecomment-7691147393)
  - [#2262](https://github.com/gaia-research/gaia-skill-tree/issues/2262#issuecomment-7691209441)
  - [#2301](https://github.com/gaia-research/gaia-skill-tree/issues/2301#issuecomment-7691148986)
  - [#2431](https://github.com/gaia-research/gaia-skill-tree/issues/2431#issuecomment-7691150623)
  - [#2480](https://github.com/gaia-research/gaia-skill-tree/issues/2480#issuecomment-7691152132)
  - [#2485](https://github.com/gaia-research/gaia-skill-tree/issues/2485#issuecomment-7691153526)
  - [#2503](https://github.com/gaia-research/gaia-skill-tree/issues/2503#issuecomment-7691154968)
  - [#2520](https://github.com/gaia-research/gaia-skill-tree/issues/2520#issuecomment-7691211086)
  - [#2550](https://github.com/gaia-research/gaia-skill-tree/issues/2550#issuecomment-7691156455)
  - [#2591](https://github.com/gaia-research/gaia-skill-tree/issues/2591#issuecomment-7691157876)
  - [#2592](https://github.com/gaia-research/gaia-skill-tree/issues/2592#issuecomment-7691159795)

## FD-04 pilot-b — pass 1, stopped

Census 07:26:43Z, batch b86bcd4d; all three item and closure prefixes matched the readiness table; file digests matched BATCH. Repository V2 true, repository-visible organization variables count 0. Parent #1835 OPEN upstream:release/upstream:needs-info/P3 unchanged since 2026-11-04T20:10:11Z; 66 open references (needs-triage, intake, upstream:child), all three children unchanged. Latest approval run 49227877401. Ledger push dry-run passed. Executor exited 2 at the first action. No ledger ref created, #1926 remained open, #1929 and #1930 not attempted. No resend in this pass.

```json
{"closedAt": null, "failure": "worker must be a short printable identifier (letters, digits, space and . _ : @ / + -)", "issue": 1926, "key": "upstream-candidate:garrytan/gbrain:ask-user", "outcome": "refused", "reason": "attribution-invalid"}
```

## FD-04 pilot-b — new emission, completed

Census 07:41:25Z, batch 14d36bcd. All child timestamps, sibling labels, parent and repository-visible organization variable checks matched the first pass. All BATCH checksums and readiness-table hashes matched. A1 only, decision steward-issue-hygiene-pilot-b-2026-11-23, owner mbtiongson1, worker openai/gpt-6.3-astra:high via the canonical executor. Original pilot receipts were not touched. Global writes remain false.

| Issue | Closure | Proof comment | Downstream run |
|---|---|---|---|
| #1926 | 368ab342 | [verified](https://github.com/gaia-research/gaia-skill-tree/issues/1926#issuecomment-7691517751) | 49238965458 |
| #1929 | 38ff0e0a | [verified](https://github.com/gaia-research/gaia-skill-tree/issues/1929#issuecomment-7691549613) | 49239185411 |
| #1930 | 3fee4c8d | [verified](https://github.com/gaia-research/gaia-skill-tree/issues/1930#issuecomment-7691598671) | 49239520988 |

All three before=open, after=closed/completed, marker verified, exactly one each. Parent unchanged; latest approval run 49227877401 before and after. Downstream runs succeeded. Receipt file copied outside checkout: pilot-b-2026-11-23.jsonl SHA-256 5301ed4ad923b804fc747cf89554d0ea16cd91ca7e34cfc07237d667c3f3e6f7. Shared ledger steward/evidence-pilot-steward-issue-hygiene-pilot-b-2026-11-23 at c72d0d999428f7c7f99325a1168bd4edeff6ebdb.

Observation run-20261214T074301Z-35fda845 (before pilot): 149 open (A 1, B 75, C 73); added CI history (200 completed runs), no unknown sensors, browser, dependency advisory and test history not evaluated. Not a debt reduction claim.
