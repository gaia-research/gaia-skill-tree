---
name: gaia-steward-issue-hygiene
description: >-
  Perform one proven GitHub issue closure for Gaia Steward issue hygiene (the
  forge.close_issue action): the executor re-derives the proof from the checkout, re-reads
  the live issue, posts or finds our marked comment, closes the issue and writes a receipt.
  Use when a full Steward run emits forge.close_issue, for "/gaia-steward-full" showing
  issue_closure_ready debt, or "close the proven issues". Closes only the one issue the
  action names, and only when the census still proves it.
version: 1.2.0
---

# gaia-steward-issue-hygiene

## Responsibility

Carry out one `forge.close_issue` action: close one GitHub issue whose preservation the
registry already proves, and record what happened. The action file is a request, not a
proof. `scripts/steward_issue_close.py` does not trust it. It re-derives the closure from
the checkout and refuses unless every gate below still holds. This skill does only the forge
work and the bookkeeping. It never reconciles, never accepts a candidate, and never edits
anything but that one issue.

## Input

A pending `forge.close_issue` action from the run. Read it without advancing the run:

```bash
gaia steward full run --resume RUN --json
```

Its `params` are compact (B7 D5): identifiers and digests, not the closing comments. They are
`key`, `issue`, `ruleId`, `authority`, `state`, `stateReason`, `duplicateOf`, `parent`, `canonical`,
`expectedSnapshot`, `evidence` (type, ref and sha256 only), `closureSha8`, `preservedSha256`,
`receiptPath`, `manifestSha256` (the census-level reference the sensor reports), `itemSha256` (the digest of this
closure's own evidence, B8 H-3b) and `repo`. Write `params` verbatim to `ACTION.json`. The executor rebuilds the
closing comments and the preserved candidate information from the census, and refuses unless `itemSha256` and the
closure digests match the re-derived closure.

## Output

1. Perform the closure:

```bash
python scripts/steward_issue_close.py --action ACTION.json --root . --repo gaia-research/gaia-skill-tree --run-id RUN \
  --steward-owner "<accountable Steward owner>" --worker "<this worker>"
```

`--steward-owner` and `--worker` (or `GAIA_STEWARD_OWNER` and `GAIA_STEWARD_WORKER`) are required: without both,
nothing is written (exit 2, reason `attribution-missing`). Every receipt then records `stewardOwner`, `worker`,
the ratified `authority` record, the exact `closureProof`, and the issue's state `before` and `after` the closure.
The full-run record step refuses a closed outcome whose receipt does not name both. The close script applies the same receipt check to every terminal outcome it prints, fresh or replayed (attribution, approved authority, proof matching the action, open before state, consistent after state): a legacy, malformed or contradictory receipt, or an after observation of open, exits 2 with reason `receipt-invalid` and is never reported as a close.

It prints one JSON line: `outcome`, `key`, `issue`, `closedAt`, `failure`,
`preservedSha256`, and exactly ONE proof field: `commentUrl` (a GitHub comment URL on this
issue), `commentId`, or `markerVerified: true`. It appends one receipt to `receiptPath`. A repeat
run on a pair this checkout already recorded prints the recorded outcome again and writes nothing (exit 0).
`--now` is ignored: freshness uses the real clock.

2. Record that line as the outcome of the step:

```bash
gaia steward full record RUN STEP --input outcome.json
```

A `closed` outcome must carry exactly one proof of its closing comment. Two or more proofs,
a URL that does not name this issue and repo, or no proof at all is refused.

## Authority ceiling

The executor re-derives every gate below before any forge is built:

0. `founder/steward/decisions/steward-issue-closure-authority.json` is explicitly `decided`
   with `resolution: "approved"`; a rejected or merely decided question grants no authority.
   The founder ratified it on 2026-11-06 (ruling #10, A1-A5), but ratification is not rollout: no live
   closure dry run or pilot is authorized by it.
1. `founder/steward/POLICY.yaml` sets `issueHygiene.writesEnabled: true`, and the policy parses.
   Changing this switch alone cannot ratify Class A issue-write authority, and the ratified record alone
   never turns writes on. It is false except during a founder-approved bounded batch (currently
   `decisions/steward-issue-hygiene-batch-2026-12-21.json`: A1 only, the 43 children it names).
   A bounded pilot (`--pilot-decision <id>`, see "Pilot procedure") neither reads nor changes this switch: it
   replaces this item with the stricter pilot gate, and every other item below still applies.
2. The action's rule is in `issueHygiene.enabledRules`. An A5 closure also needs a
   non-empty `a5Disabled` covering every workflow its evidence names.
2a. The pair is not recorded as done in ANY receipts file or in the outcome store (B8 H-1). A pair the steward
   closed once is never closed again, even when a person reopened it; the reopened issue is a founder note.
3. This run has not reached `issueHygiene.maxClosuresPerRun` (closures performed and reserved for the run id count).
4. The hourly budget is not spent: closures performed and reserved in any run count. At most `maxClosuresPerRun`
   per UTC hour, and never more than 25 in any 60 minutes. The check and the reservation run under one
   repository-keyed budget lock, and the reservation is written before the forge is called (B8 M-3).
5. `receiptPath` is under `.gaia/steward/issue-hygiene/receipts/`, reached through no symlink.
6. `.gaia/steward/inputs/github-issues.json` is a complete, fresh census for the repository the action
   names (`repo`), and `--repo` (the close script's default is the census repository) names the same one.
7. Reconciling that census still proves the same (key, issue, rule), and the closure's own evidence digest
   (`itemSha256`: the issue's title, body, labels and state, its proof evidence, rule and transition) matches.
   Unrelated census churn, such as another issue's `updatedAt`, does not refuse the action (B8 H-3b). A change
   to this closure's own evidence does, and the next scan re-observes it.

- Closes exactly `params.issue`, and only when its live title, body, labels and state equal
  `expectedSnapshot`. The live `updatedAt` may differ only when our own marker comment for this
  closure explains it. Any other difference is `stale-skip`: no write.
- Writes the marked closing comments, or finds them already posted by the closer identity.
  Another author's marker or unknown closer blocks without a duplicate comment. Before close,
  re-reads the issue and complete history, checks for objections, and verifies every part's full content.
- A closure a person reopened is respected: the pair is never closed again automatically (reason `already-recorded`).
- Ambiguous, contested or unsupported cases are excluded: any doubt is `failed`, `blocked-identity` or `stale-skip`.
- Never edits a title or body, never deletes, never reopens, never touches another issue, and
  never edits `registry/`, `POLICY.yaml` or `.gaia/steward/` state beyond the receipt and the
  recorded outcome.
- Requires `GH_TOKEN` or `GITHUB_TOKEN`. Without one, nothing is performed.
- Downgrade-only: any doubt about the proof, the snapshot or the forge is `failed`,
  `blocked-identity` or `stale-skip`, never a close.

Exit codes, as the script prints them:

- 0 — closed, already-closed, or stale-skip: nothing wrong; the outcome line says which.
- 1 — failed, or blocked-identity (the live issue is locked, a pull request, renumbered or
  transferred; nothing was written): this item only, retryable up to three attempts.
- 2 — refused: a gate above did not hold, or the action cannot be performed as written. No
  forge is built and nothing is written. Stdout then carries one `refused` line with a machine-readable
  `reason` code (for example `item-changed`, `hour-budget`, `already-recorded`, `census-not-complete`). The driver
  records it as the step's outcome, which settles the step (B8 H-3a).
- 3 — blocked: auth, rate limit or transport failure, or no token. The batch stops.
- 4 — pilot stop, only with `--pilot-decision` (or `GAIA_STEWARD_ISSUE_HYGIENE_PILOT`): the outcome is not a fresh
  `closed` (already-closed or stale-skip, which exit 0 without a pilot). The outcome line is still printed. Under a
  pilot only a fresh `closed` exits 0, so any non-zero exit is the stop signal.

Without a pilot, exit 0 also covers `resumed-done`: a repeat of a closure already recorded, printed from its receipt.
Under a pilot a repeat of a pair the shared ledger records as closed is refused first, exit 2 with reason
`pilot-replay`; a replayed receipt that does reach the report exits 4, never 0.

### Pilot procedure (contract section 6)

NOT current authorization: do not execute a pilot in this mission. A bounded pilot runs only after the founder
decides its record and gives separate operational authorization. Enabling writes is neither sufficient nor how a
pilot runs.

A pilot is authorized at the executor by two things that must agree, never by a cap, an action list or `writesEnabled`:

- a reviewed spec in `PILOT_SPECS` (`src/gaia_cli/steward/issuehygiene/executor.py`): the exact `(key, issue)` pairs,
  rules, repository, cap and pinned receipts file;
- the founder record `founder/steward/decisions/<id>.json`, `decided` with `resolution: "approved"`, carrying
  `pilot-spec-sha256: <digest of that spec>`, and byte-identical to the same record (and to the closure-authority
  record) on `main` of the pilot repository, fetched afresh before the gate, the reservation, the marker and the close. Approval
  is the record merged to `main`: a branch or checkout whose record differs authorizes nothing, and a revocation
  merged to `main` stops every host.

The executor also requires complete authenticated collector evidence in the census; a live re-read of the child and
its umbrella before any reservation and again immediately before the close (a release, bootstrap, rejected or approved
label on the child, or an open approved or unreadable umbrella, refuses; this is enforced unconditionally, whatever
the spec's `refuseOpenApprovedUmbrella` says); no closing marker for the key already on the issue; and the shared
pilot ledger on the ref `steward/evidence-pilot-<id>` (permanent and append-only: the `steward/evidence-*` ruleset
forbids its deletion and rewrite), whose remote must resolve to `github.com/<spec repo>` for fetch and
push. The reservation is taken there before any forge write, in the compare-and-swap that checks the cap. A closed
pair is never closed again on any host. Immediately before posting the marker and again before the close, the run
re-checks the record on `main` and re-reads its own attempt, and writes nothing if the record was revoked or another
host abandoned or superseded the attempt.

Emit the actions immediately before running them (they go stale with the census), then run one at a time:

```bash
python scripts/steward_issue_census.py --repo gaia-research/gaia-skill-tree
python scripts/steward_issue_pilot_actions.py --issue <N> --repo gaia-research/gaia-skill-tree \
  --receipts <the spec's receipts file name> --pilot-decision <id>
python scripts/steward_issue_close.py --action <batch>/ACTION-<N>.json --repo gaia-research/gaia-skill-tree \
  --run-id <run> --pilot-decision <id> --steward-owner "<owner>" --worker "<worker>"
```

Stop at the first exit that is not 0. An attempt left unresolved (neither closed nor abandoned) blocks its pair until
the same command with `--pilot-recover` resolves it from live GitHub only, after the same authority check as a
closure (the exact pair of the spec; the approved record byte-identical to `main`). "Since the reservation" is decided
by position in GitHub's own close/reopen history, against the count and digest the reservation recorded, never by a
clock; an unreadable or inconsistent history refuses. Closed with only our marker (this attempt's closure decision,
closer's author), with exactly one close by the closer identity since the reservation and the planned state reason, is
recorded closed (an `already-closed` outcome is never recorded by the run itself);
open with no marker is abandoned only when the reservation is at least 30 minutes old (younger refuses with
`pilot-attempt-in-flight`, since it may be a run in flight on another host) and nothing was closed or reopened since
(open and unmarked is not proof: a deleted comment hides a close); open with only this attempt's own marker
(same closure decision, closer's author), and neither closed nor reopened since the reservation, is resumed under the same attempt, but only in the checkout that reserved it: every gate, the record
on `main` and the live checks run again; no second marker is posted, and missing payload parts and the close are written
(this is how a transient failure after the marker, or a crash, recovers). Anything else (an older or foreign marker,
another checkout, a close or reopen since the reservation, a close by anyone else, closed without our marker) is a
founder decision: a reopened issue is never re-closed. A blocked forge (no token, auth, rate, transport) exits 3.
The 30-minute floor compares this host's clock with the reserving host's `reservedAt`, so it assumes roughly
synchronized host clocks; under clock skew, the run's own in-flight re-read before the marker and before the close is
the backstop.
`POLICY.yaml` is never edited for a pilot.

The older cap-based path (`steward_issue_reconcile.py --apply-closures --max-closures N` in a throwaway copy with
`writesEnabled: true`) is historical and is not a pilot path: `--max-closures` is a cap, not an issue allowlist.

## Stop conditions

- Exit 3 (`blocked`): stop the batch and report. Do not retry in the same run; the forge is
  not trustworthy until a person looks.
- Exit 4 (pilot stop, only under `--pilot-decision` or `GAIA_STEWARD_ISSUE_HYGIENE_PILOT`): the outcome is not `closed`. Stop the pilot, report the
  outcome line, and do not run the next action.
- Exit 2 (`refused`): record the refused outcome the script printed (the driver does this). Report the gate
  that refused it. A pair refused three times (`RETRYLIMIT`) is not emitted again: it becomes one Class C
  question, `closure-refused`, on the founder desk.
- A closing comment posted but not verifiable on re-read: the issue stays open and the outcome
  is `failed`. Never close blind.
- A closure the gate refuses (exit 2) is settled as refused. The pair is emitted again by a later emission
  against the then-current census, and it is never re-sent within the same pass.
- A closure the steward performed, then a person reopened: the steward does not close it again. The sensor
  raises one Class C note, `reopened-after-closure`, that lists the reopened issues.
- Writes switched off (or the closure rule disabled) after a closure was emitted: the runner cancels
  the pending closure (reason `writes-disabled`) and the driver reports "writes disabled". Nothing is written.

## Idempotency

- Exactly-once per (key, issue): the runner never emits a pair already recorded as `closed` or
  `already-closed`. A pair the receipts file already records as done is skipped with no forge call
  and no new receipt.
- A crash between the comment and the close resumes on the same closure: the next attempt finds
  our marked comment, posts nothing new, and closes.
- Closures for the same pair are serialized twice: a lock beside the receipts store, and a lock keyed by
  (repo, issue) in the user-level lock directory, so two checkouts on one machine cannot both comment. A
  second closer waits, then re-reads the live issue and finds it closed: it writes nothing. Across machines
  the marker check and the live re-read are the guard, plus, for a pilot, the shared pilot ledger.
- Recording an identical outcome again is a no-op. A different outcome for a terminal step is refused.

## Failure states

| Outcome | Meaning | Retry |
|---|---|---|
| `closed` | comment verified (or found), issue closed, receipt written | none needed |
| `already-closed` | the live issue was already closed | none needed |
| `stale-skip` | the live issue moved since the manifest; nothing written | next scan re-observes |
| `blocked-identity` | locked, a pull request, renumbered or transferred; nothing written | a person checks the issue |
| `failed` | this item only (write or verify failed) | up to three attempts, then a human |
| `blocked` | auth, rate or transport failure; batch stops | after a person checks the token |

## Validation

```bash
python -m pytest tests/steward/issuehygiene -k "not hardlink" -q
python scripts/check_steward_coverage.py --check
```

## Tests

`tests/steward/issuehygiene/test_b5_closure_guard.py`, `tests/steward/issuehygiene/test_d2_close_script.py`,
`tests/steward/issuehygiene/test_closure_proof.py`, `tests/steward/issuehygiene/test_b5_policy_docs.py`,
`tests/steward/issuehygiene/test_b7_executor.py` (the one gate), `tests/steward/issuehygiene/test_b7_runner.py`
(kill switch, receipts, malformed policy), `tests/steward/issuehygiene/test_b7_scrub.py`,
`tests/steward/issuehygiene/test_b7_lock.py`, `tests/steward/test_steward_skills.py`,
`tests/steward/issuehygiene/test_pilot_gate_exact.py` and `tests/steward/issuehygiene/test_pilot_replay_hardening.py`
(the bounded pilot gate, its shared ledger and replay safety).
