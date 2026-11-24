## Status
issues_found

## Findings

> **Note (added 2026-11-24, not part of the review).** The declaration cited below,
> `a4e7dc34f4aa…`, was never admitted. It was replaced by the founder-decision A6 re-issue,
> [`bc54854fa25d`](../../../../registry/arbor/sources/declarations/bc54854fa25d1564159e9dc6047daf0bf16376f53dfb877111769512d5a1d3c3.json),
> which narrows the claim as this finding suggests. See `../HANDOFF.md`.

- `registry/arbor/sources/declarations/a4e7dc34f4aa1eaf9613452d20b6997a0d64925bdec46f6295ef38e6d7ab2a12.json:1` — **warning, non-blocking**: The office-submit conditions say the branch must be available for push, but the cited workflow’s operative instruction says to push **when the brief has a `GIT` line**. Availability of a branch does not establish that condition. Narrow the declaration and falsifier to a brief containing that line. The conditional external-action claim remains supportable.

### Per-claim checklist

All 13 cited upstream files were fetched at their stated commits; **every SHA-256 matched**, including the helper files. The cited ranges and quotations exist at the stated line numbers. For all eight records, the canonical contributor matches the primary actor; the drafting model and session, evidence tiers, non-endorsement, governance note, and one-session falsifier are present. I found no prestige, stamp, or invocation-permission claim.

| Claim | Citation and §4 check | Declare? |
|---|---|---|
| `garrytan/gstack` — drain queue | Pass, including both sync helpers | **Yes**, conditional on attended, consented, eligible sync. |
| `garrytan/gstack-upgrade` — rename repository | Pass, including migration | **Yes**, on the opted-in eligible noninteractive path. |
| `garrytan/remote-mcp` — grant scoped access | Pass | **Yes**, for an existing endpoint; new exposure has a separate consent gate. |
| `garrytan/ship` — push and open draft | Pass, including tests section | **Yes**, on the stated CI-carry path; a hosted draft is an external write. |
| `gsd-build/gsd-ship` — push and open PR | Pass, including shipping workflow | **Yes**, after applicable preflight gates. |
| `heygen-com/hyperframes-cli` — send feedback | Pass | **Yes**, after a verified render with telemetry enabled and no opt-out; separate issue filing requires consent. |
| `hikari9/auto-office` — open tracking issue | Pass | **Yes**, when no suitable issue exists and filing is safe. |
| `hikari9/office-submit` — push task | Citation and attribution pass; condition needs narrowing as above | **Yes, with correction** for a brief containing a `GIT` line. |

## Verification Limits

This was a source-and-declaration review, not execution of the eight skills or their external actions. I did not rerun the repository test suite; the handoff separately records a committed-store test blocker involving the immutable HyperFrames reference.
