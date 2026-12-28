---
name: cloud-custody
description: Shared contract for gaia-steward-full, -lane and -verify on ephemeral cloud agents (issue #2448).
---

# Ephemeral cloud-subagent evidence (daily runs)

The daily cloud job is an external scheduled task whose agents are destroyed when
they finish; it is not the GitHub Actions Class A pulse (`.github/workflows/steward.yml`).
**`steward/ledger` carries full-run state only. Checkout-local `.gaia/steward/`
receipts, diffs and proofs die with the container**, so cloud Class B work runs with
evidence custody on: `--evidence git` (or `GAIA_STEWARD_EVIDENCE=git`) on `gaia steward
full run|record`, and on standalone `dispatch`, `lane next` and `verify`. Custody
requires the shared git ledger: `--ledger git`; `auto` never falls back and `local` is
refused (BLOCKED, exit 4, even on a quiet day). Custody
stores the original scan and dispatch receipts byte-for-byte (and the exact builder
prompt), the candidate diff, the validated `steward-proof-transcript-v1` and the
verification receipt on the append-only `steward/evidence` ref (fast-forward CAS, no
force, read back before success). Contract:
`founder/handovers/2026-11-13-issue-2448-cloud-evidence-custody.md`.

| Boundary | Command (Lead unless noted) | If it fails |
|---|---|---|
| Dispatch issued | automatic with `--evidence git`; or `gaia steward evidence publish-dispatch DEBT` | no prompt, no builder, run `blocked` |
| Builder accepts | builder runs `gaia steward evidence accept DEBT` first | builder stops |
| Patch + proof | `gaia steward evidence publish-build DEBT --diff D --proof P --summary S --model M --effort E` (automatic in `full record`) | outcome refused; step stays pending, record again after repair |
| Lost prompt / adoption | automatic: the ORIGINAL prompt is restored from custody | pending work shows `BLOCKED`; resume after repair; nothing is re-rendered |
| Verifier retrieves | different checkout: `gaia steward evidence verify DEBT` (automatic in `full run --verify`) | work deferred, never re-dispatched |
| Outcome recorded | automatic: the verdict receipt is published, bound to that exact build | deferred |
| Before READY / PR | `gaia steward evidence ready DEBT --pin-bundle ID --pin-commit SHA`; paste its ids and hashes in the PR | not READY |

A verdict is bound to the build it judged: its debt, dispatch, diff hash and proof
hash must match that build's bytes, at publication, at every retrieval and in `ready`.
`--pin-bundle` / `--pin-commit` check the chain against identifiers recorded somewhere
the ref's writers do not control (the ledger work item, or the Lead's PR handoff);
`--pin-commit` also detects rewritten history. Writer, model, effort and summary are
part of each bundle's identity. `ready` never claims the ref is protected: that is
repository configuration, verified only by `scripts/check_steward_evidence_protection.py`.

Non-negotiable: never re-dispatch, re-render or write a receipt to recreate lost
authority; a missing or altered original means `BLOCKED: provenance unavailable`
(exit 4), reported verbatim, with no silent local fallback and no founder item
disguised as success. `BLOCKED: verification deferred` (also exit 4) is
different: the originals are safe, but a sensor input was missing. Leave the item, restore the input and verify it again. A mechanical verdict stays `pending`: the independent
verifier still decides, and a recorded founder disposition of one candidate (e.g.
#2445) is not a pass of `gaia steward verify` and authorizes no future bypass.
Without `--evidence git`, `full run --verify` refuses to re-dispatch when the
original receipt is missing.

Recover by repairing the remote or push permission, then re-running the same
command: publishing is idempotent and resumed runs never duplicate a dispatch.
Stop by abandoning the run (`gaia steward full abandon RUN --reason WHY`); nothing is deleted.

## Long cloud runs (#2770)

**A killed scan.** The scan lock `.gaia/steward/.scan.lock` records its holder. The next scan takes the lock over
when that record proves the holder is dead on this machine. You need to do nothing.

When it cannot be proven (the holder is alive, on another host or in another container, or the lock has no owner
record), the scan refuses, says why and prints the exact command to use. Confirm that no Steward process is
scanning this checkout before you run it.

A run that failed only because of the lock is not lost: `gaia steward full run --resume RUN` continues it at the
phase that stopped, once the lock is free or its holder is provably dead. The failure stays in the run under
`recoveries`, and nothing is dispatched twice. Every other failure is final: start a new run with the same `--ledger`
and `--evidence` settings. `gaia steward full run --verify` picks up builds already recorded; work dispatched but not
yet recorded needs a plain `gaia steward full run`. Neither dispatches again what custody holds.

**The censuses.** The pull-request census is good for 1 hour and the issue census for 6 (`maxCensusAgeSeconds` under
`prMaintenance` and `issueHygiene` in `founder/steward/POLICY.yaml`). Pass `--refresh-census` to `full run`,
`full run --resume` and `full reverify`, and the runner collects a census again before each phase that scans, before
each verification and before the final desk when it is missing or would expire during it. `scripts/steward_drive.py`
passes the flag itself. A failed or incomplete collection does not replace a census that is still valid. That census
is used until it expires, and the runner tries again after 5 minutes, or at the first need once it has expired.

Without the flag the runner never collects a census. Past that age, commands that need a complete scan stop with
`sensor coverage is unknown` and name `pr-maintenance` or `issue-hygiene`. A collection that fails or is incomplete is
never treated as fresh: the work is deferred, and `censusRefreshes` in the output says what happened. A run that ended
`blocked` on coverage is final, so start a new one with the flag. A run whose actions are all recorded, but whose last
scan could not see everything, stays `awaiting-action` and names the sensor. Resume it with the flag to finish it.

**Verification.** The items of one verification pass share the scan of the checkout and of the unpatched tree while
nothing they read has changed. Each patched tree is still scanned on its own.
