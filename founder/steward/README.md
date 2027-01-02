# Gaia Steward policy

`POLICY.yaml` is the machine-enforced authority and priority policy for Gaia
Steward. `gaia steward scan` remains report-only. `gaia steward run` is the
explicit local closed loop for one policy-authorized Class A repair; it refuses
unclassified debt, unsafe paths, unknown coverage, and authority beyond its
single executor.

Steward writes ignored local state under `.gaia/steward/` and, only for the
declared Class A executors, the two mirror surfaces below. It does not dispatch,
create issues or pull requests, mutate canonical registry data, use a model, or
call the network.

| Executor | Canonical (read-only) | Writable mirror | Independent proof |
|---|---|---|---|
| `bundled-schema-mirror` | `registry/schema/**` | `src/gaia_cli/data/registry/schema/**` | `python scripts/sync_bundled_schemas.py --check` |
| `agent-skill-mirror` | `.agents/skills/**` | `.claude/skills/**` | `python scripts/sync_agent_skill_mirror.py --check` |

An executor is an authority envelope over a repair that is *registered in code*
(`src/gaia_cli/steward/mirrors.py`). Policy may narrow the authorized set by
omitting an executor; it can never invent one, point one at another surface, or
grant one a writable path outside `allowedWrites`. `maxRepairsPerRun` caps how
many surfaces a single run may change.

The two surfaces are independent. A mirror whose repair cannot be proven — a
mirror-only path that would have to be deleted, a dirty user edit, a symlink —
is recorded in the receipt's `blocked` list and left open; it never suppresses
the other surface's proven repair.

`agent-skill-mirror` treats `skill-creator/**` and Python bytecode as locally
owned by `.claude/skills/`. Those paths are neither compared nor overwritten,
and the repair carries them across its atomic replacement byte-for-byte.

Each checkout permits one debt transaction at a time via the atomic
`.gaia/steward/.scan.lock` directory. The lock records its holder. When a crash
leaves it in place, the next scan takes it over only if that record proves the
holder is dead on this machine. In every other case the scan fails closed and
prints the exact recovery command. Run it only after confirming that no Steward
scan is active.

A successful changed run retains the displaced pre-repair mirror under
`.gaia/steward/`. The repair receipt records its repository-relative recovery
path and pre-repair SHA-256 manifest. This recovery is intentionally retained
for manual audit or restoration until a maintainer removes that receipt-recorded
local recovery directory; failed transactions restore the target and clean
their temporary recovery instead.

Authority is a ceiling. A future runtime may downgrade A to B or B to C when
proof becomes ambiguous; it may never upgrade authority automatically.

## Class B — dispatch is report-only

`gaia steward dispatch <debt-id>` renders one policy-bounded Tree Keeper packet.
`--prompt` projects that packet into a complete, harness-neutral prompt you can
paste into any agent:

```bash
gaia steward dispatch <debt-id> --prompt | pbcopy
```

Rendering executes nothing and spends nothing. Each dispatch rule names the
routine's human contract in `promptGuide`, which policy validates must be a
markdown file under `founder/steward/routines/` — see that directory's README
for the routine library and its recommended cadences.

Dispatch rules are a declared set, not a fixed one. Wiring another Class B
routine is a `POLICY.yaml` edit plus a sensor that emits its debt kind; no CLI
change is needed. A rule may only route debt that policy classifies Class B, so
neither a Class A repair nor a Class C governance decision can be handed to an
agent by editing routing.

Each rule also carries `capability`: one sentence about the *reasoning the work
demands*, never about who supplies it. Policy refuses a capability line that
names a model, a provider, or a harness (founder ruling 2026-08-13,
`founder/STEWARD.md` § 9). It gates nothing — it exists so whoever schedules the
work knows whether they are handing over a chore or a judgment call, and so a
stronger reasoner is never mistaken for a wider envelope.

### The one `.github/` exception — workflow timeouts (founder ruling #14)

Every dispatch rule must forbid `.github/**`, and `policy.py` refuses a policy
that lets any other debt kind write there. `workflow-timeout-repair`
(`workflow_hygiene`, a job with no `timeout-minutes`) is the single exception,
pinned in code rather than in `POLICY.yaml`: its allowed path is exactly
`.github/workflows/*.yml` (direct children only), it must forbid
`.github/workflows/*.lock.yml` (gh-aw compiled output), `shared/`, `_disabled/`
and `.github/actions/`; the rule id and debt kind are bound to each other in code;
dispatch only ever hands the packet to a debt whose findings are all
`missing-timeout`; and verification applies two gates: byte preservation first (a
pure-insertion diff, every existing byte untouched, each inserted line exactly
`timeout-minutes: 1..360`) and then a strict single-document, anchor-free,
duplicate-key-free YAML structure check that the line is a top-level job's own key.
Run `gaia steward verify` from a checkout whose `HEAD` is the diff's baseline. The sensor marks lock-file
findings `laneEligible: false` so they stay visible but never take a lane slot.
The value is chosen from job semantics and sampled run durations; see
`routines/workflow-timeout.md`. A missing timeout is a configuration finding,
not proof that any job ever timed out
(`founder/reports/steward-campaign-2026-11-05/WORKFLOW_TIMEOUT_ATTRIBUTION.md`).

## Class B — the rolling lane

`gaia steward dispatch <debt-id>` answers *render this one*. The lane answers the
question that decides whether maintenance keeps moving while nobody is watching:
**what next, how much at once, and what happens to work that keeps failing.**

```bash
gaia steward lane status                 # what is queued, in flight, escalated
gaia steward lane next --prompt          # hand out the next dispatch the bounds allow
gaia steward lane record <debt-id> --verdict accept --note "who said so"
```

`lane next` writes the same `dispatch` receipt that `gaia steward dispatch`
writes, so verification finds the envelope without knowing which command
produced it. It is the pickup point: an agent or a scheduled routine calls it,
gets a prompt or nothing, and either way it is done.

Almost all of the lane is limits, and code caps each one so editing `POLICY.yaml`
can never grant unbounded autonomy:

| Bound | Shipped | Why it exists |
|---|---:|---|
| `maxInFlight` | 8 | Autonomy that outruns review is not autonomy, it is backlog. Raised from 1 to 2 by founder authorization 2026-10-21 (steward-class-b-throughput), then to 8, the finite code cap, by founder decision steward-class-b-throughput-2026-11-06 |
| `maxDispatchesPerRun` | 8 | Builds one run may hand out in parallel; code requires 1 up to `maxInFlight`. Raised from 1 by steward-class-b-throughput-2026-11-06 |
| `maxAttempts` | 2 | A debt that keeps failing bounded repair is telling you the envelope is wrong |
| `cooldownSeconds` | 3600 | A broken loop cannot spend an afternoon rediscovering one rejection |

The states are `queued → dispatched → {queued, escalated, closed}`. There is no
`accepted` state — acceptance *closes* an entry, and the entry records who said
so. A `pending` verdict is deliberately **not** progress: machinery finding
nothing wrong leaves the work outstanding until someone judges it.

**Escalation has somewhere to land.** A debt that exhausts its attempts leaves
the agent lane and appears in `gaia steward founder`, grouped by the routine
whose envelope kept failing — so one ruling can unblock everything that routine
gave up on. That is the permitted B → C downgrade. Nothing promotes a founder
matter back into the lane, and a fresh observation does not re-queue an
escalated entry: the sensor keeps seeing the condition precisely because nobody
has ruled on it yet.

Reconciliation is mechanical in both directions. Debt this scan observed as
drift enters as `queued`; debt no longer observed leaves as `closed`, including
debt that was in flight — a finding that stopped reproducing is resolved whether
or not the agent is what resolved it.

`LaneEmpty` is a distinct error from every other routing failure, so a scheduled
pickup can tell *Steward is idle* from *Steward is broken*. The CLI exits `0`
on an empty lane. Quiet days are the common case and must not page anyone.

## How a full run reads, scans and measures

Each decision of `gaia steward full` reads the ledger once and works on that snapshot. A write is applied only
if the item it was decided for is still the same, so another writer cannot mix two states into one decision.

The items of one verification pass share the scan of the checkout and of the unpatched tree. They share it only
while the commit, inputs, censuses, refs, sensors and policy are the same, on the same UTC day and within the
shortest census lifetime. A scan with a coverage gap is never shared. Each patched tree is scanned on its own. A
shared scan can clear a patch but not convict it: any difference is judged again on new scans of both trees.

The runner writes what its ledger operations cost to `.gaia/steward/telemetry/ledger.jsonl`: read and write
time, retries and bytes, never ledger content. The file is bounded, and a line that cannot be written is dropped
without changing the run. `steward.yml` and `steward-full.yml` upload it with their run artifacts.

A run ends `completed` only when the scan behind its final desk could see everything. If a sensor could not
evaluate, the desk names it. A run that finds this in its report phase ends `blocked`. A run that finds it after the
last action was recorded stays `awaiting-action`, and `--resume` looks again.

## Routine 19 critical coordination and rollout boundary

Ordinary `steward full` run/record state is unchanged: it stays on the shared Steward Git ledger (`--ledger auto|git|local`
exactly as before), only the Lead writes it, and it fails closed when unavailable; no local state stands in for it. Observation,
census, profiles and dispatches remain checkout-local as before. This source change does not retire, migrate or drain the
shared ledger or any real writer.

Routine 19 alone uses a separately provisioned dedicated Git coordination ref for critical merge/close identity, durable
verification/justification, one global slot, conservative attempt budgets and outcomes. Gate output is preparation, not a send
grant: explicit `scripts/steward_pr.py execute --operation-id` enters a one-shot adapter; recover/finalize never resends;
abort cancels only unsent preparation. Missing current canonical authority, namespace/history protection or trusted clock
configuration refuses. Receipts are best effort, never proof substitutes. The unattended driver still refuses PR writes.

No namespace/clock is provisioned or activated by source acceptance. See the [Routine 19 guide](routines/pr-maintenance.md)
for authority, closure/reopen and uncertain-response boundaries, bounded full-record capacity and deployment prerequisites.
C1/L4, C2/C3 deferrals, C4 source/compiler/engine/security holds and issue-hygiene write disablement remain unchanged.

## One-shot landing on `main` (founder ruling 2026-12-22)

`/gaia-steward-full --oneshot` lets one Steward run land its own verified, non-design Class A and Class B work on `main`.
It adds no authority to the runner or to any dispatch: envelopes, attempts, cooldowns, the independent verifier and the rule
that the machine may never accept are unchanged. The merge is decided by the shared one-shot gate under one founder grant for the
run. Class C, design decisions, Steward's own authority (`POLICY.yaml`, `decisions/`, the code that pins them) and the gate itself stay
with the founder. Contract: [ADR-0001](../../docs/adr/0001-steward-one-shot.md); procedure:
[`ONESHOT.md`](../../.agents/skills/gaia-steward-full/ONESHOT.md).

## Class C — the founder digest

```bash
gaia steward founder            # the digest a person reads
gaia steward founder --json     # the queue as data, unchanged
```

The digest *is* the human surface. A terse list of decision ids was machine
output wearing a person's clothes.

A Class C kind with no rule in `routing.founderRules` is listed once, with its
open count, apart from the decisions: nothing is asked and nothing is decided
about it. The routed decisions still render, the queue says it is incomplete
(`complete: false` in `--json`) and the command exits 2.

Three rules shape it, and each is easy to lose by "improving" it:

- **Report by exception.** A digest that summarises a healthy repository at
  length trains you to stop opening it. Nothing to decide → one paragraph, stop.
- **Recommend only what is derivable.** A lane escalation has a mechanically
  obvious shape — bounded repair reached its ceiling, so the envelope is the
  likelier defect — and gets a recommendation. A generic-mapping question turns
  on ontology, and gets an explicit *"Steward has no basis for an opinion here."*
  A held routine pull request gets both, kept apart: a *procedural* recommendation
  (retain the hold; it describes Steward's own action and is derivable from policy)
  and an explicit no-opinion on the *substantive* decision (whether the change
  should land). The desk, the digest and the GitHub receipt render them from one
  source, so they cannot disagree.
  A recommendation nobody can trace is worse than none.
- **Blindness is louder than debt.** Open debt is information. A sensor that
  could not run means Steward does not know what is true, and routing refuses
  outright rather than printing a queue that looks complete.

Decision labels (`C-5de8`) are a prefix of the decision's own identity hash, not
a position in the list. A positional `C-001` would renumber everything remaining
the moment one decision was resolved, and a label that moves is not a label. If
two would collide, every label lengthens together, so two printings of one queue
never disagree.

Decisions group by the exact question, not by the debt that surfaced it — one
ruling can close several items at once.

## Class B — verification is where autonomy earns its keep

```bash
gaia steward verify <debt-id> --diff candidate.diff --proof proof.json
```

Verification judges a candidate patch against the envelope **its dispatch
receipt recorded**, not one re-derived from today's policy — otherwise a policy
edit made after dispatch would retroactively change what the builder was held
to. Work that was never dispatched cannot be verified at all, and a receipt
edited after publication no longer hashes to its own name and stops counting as
evidence.

One asymmetry makes the whole lane defensible:

> **The machine may reject. The machine may escalate. The machine may never accept.**

Everything a path comparison, a policy lookup, or an exit code can settle is
settled for free: scope against the envelope, proof coverage and exit codes,
whether the finding came from a sensor or was merely asserted, whether the debt
is still Class B, whether guards were weakened, whether unrelated debt appeared
mid-flight. Anything disqualifying ends the verification there, having spent
nothing.

What survives is the part machinery cannot reach — *does this patch resolve the
finding, and does the proof demonstrate that rather than merely exiting zero?*
Only that goes to an independent verifier:

```bash
gaia steward verify <debt-id> --diff candidate.diff --proof proof.json --prompt
```

`--prompt` is **refused** when machinery already decided. Paying a reasoner to
re-derive a fact a path comparison established is exactly the spend the cost
doctrine exists to prevent.

The verifier's prompt is a separate artifact from the builder's context. It
carries the finding as a sensor recorded it, the envelope, the diff, and the
captured proof output — and deliberately no account from the builder of what
they did or why. A verifier reading that account is verifying the account.

Exit codes: `0` pending, `1` reject, `3` escalate. **`0` does not mean accept**
— Steward has no authority to accept, and never returns a code that should be
read as one.

`--proof` takes a `steward-proof-transcript-v1` document:

```json
{
  "schemaVersion": "steward-proof-transcript-v1",
  "entries": [
    {"contractIndex": 1, "command": "python scripts/validate.py", "exitCode": 0, "output": "..."}
  ]
}
```

`contractIndex` is the 1-based position in the packet's proof contract. Every
item needs at least one entry; every entry must have exited zero.

## Routine 18 — GitHub issue hygiene (#2130)

**Ratified policy, not yet rolled out.** The founder ratified the A1-A5 closure allowlist on
2026-11-06 (ruling #10): `steward-issue-closure-authority.json` is `decided` with
`resolution: "approved"`. The effective policy honors that record only: a rejected or merely
decided question grants no authority, and changing `writesEnabled` alone cannot emit plans or
actions, or authorize either script or public library executor. The ratification is not a
rollout, and no live closure dry run, pilot or burn-down is authorized by the ratification itself.
**Bounded batch (founder decision 2026-12-21):** `issueHygiene.writesEnabled` is `true` with
`enabledRules` limited to `A1-child-curated` for the batch that
`decisions/steward-issue-hygiene-batch-2026-12-21.json` names (43 exact-source GBrain and Addy
child intakes), at most `maxClosuresPerRun` per run. Re-run the reconcile before each run, and
set the switch back to `false` with the full A1–A5 list once the batch is done.
The Oct 21–22 handovers describe historical procedures, not present permission.

Closure receipts are attributable. Each receipt in `.gaia/steward/issue-hygiene/receipts/` names the
Steward owner (`stewardOwner`) and the worker (`worker`), the ratified authority record
(`authority`), the exact proof (`closureProof`: rule, digests, evidence references and closing comment),
and the issue's state before (`before`) and after (`after`) the closure. Pass them with
`--steward-owner` and `--worker` (or `GAIA_STEWARD_OWNER` and `GAIA_STEWARD_WORKER`); without both,
nothing is written. `gaia steward full record` accepts a closed outcome only when its receipt names
both, and `steward_issue_close.py` and `--apply-closures` run the same receipt check before they
report a close (fresh or replayed): an unproven receipt exits 2 as `receipt-invalid`. A closed issue that a person reopens is respected: the pair is never closed again, and the sensor
raises `reopened-after-closure`. Ambiguous, contested or unsupported cases are excluded.

A closed upstream umbrella is a completed epic (ruling #6): the reconciliation suppresses a repeat of
that exact batch (same suite and version, no new candidate), treats a new version or candidate as new
work, and raises one HIGH-PRIORITY `closeout-discrepancy` founder note when a closed umbrella still has
open children or the registry contradicts its closure. The closure is preserved, never reopened or declared
complete by the Steward; the founder reconciles the gap explicitly. Matching is per child: only a child that
positively matches a candidate of the closed batch is held, and a new candidate under a repeated umbrella is
new work. Closed umbrellas come from the census's `closedUmbrellas` section, one label-scoped listing per
umbrella label with no age window (no persistent store). If that listing fails, the census stays complete and
only the umbrella-dependent decisions are reported as not evaluated (the `closed-umbrella-history` skipped
scope and `closeoutEvaluation` in the manifest). Fail closed: while the history is missing, every open umbrella and
every child that names an umbrella parent is `not-evaluated` before any other disposition (A1-A5 proofs, disabled-rule
proofs, founder locks and questions included): never dispatched, closed or held as a duplicate. Only work that cannot
depend on a closed umbrella (for example a child with no umbrella, or a bot report) proceeds. Candidate matching uses
the full candidate id with its evidence repository. A legacy slug-only row takes its full identity from the closed
batch's own closed child intake when the census still holds it and names exactly this child; otherwise (including when
only a differently named closed child is known) the child is `not-evaluated`
(`closed-batch-candidate-identity-ambiguous`), never matched on a slug. The closed-batch verdict is evaluated before proofs,
locks and questions: an ambiguous child is not closable on an A1-A5 proof, and a matched duplicate is held unless the
registry already proves its closure under an enabled rule.

Routine 18 reconciles the open GitHub issues that upstream intake and gh-aw
generate against the registry, and closes only what the registry proves preserved.

The census is driver input. `python scripts/steward_issue_census.py` writes
`.gaia/steward/inputs/github-issues.json` over REST and fails closed: a short or
failed page leaves `completeness` false. The unattended driver refreshes it before
each run and passes `--refresh-census`, so the runner collects it again before a phase
or a verification that would outlive it (`--no-census` turns both off). A census that is still
valid is replaced only by one at least as complete. `steward.yml`
collects it in the observe job.
A missing census reports the routine not evaluated (`notEvaluated`) and no closure is
emitted. An incomplete or stale one reports coverage unknown, which blocks Class A for the run.
The driver deletes a census whose collector exited with any code other than 0 or 3 (exit 1, exit 2, or a
crash), so a stale file cannot pass as current. An exit 3 file is kept so the sensor reports it incomplete. The collector itself only writes.

| Debt kind | Class | Who acts |
|---|---|---|
| `issue_closure_ready` | A | `gaia-steward-issue-hygiene`, through `scripts/steward_issue_close.py` |
| `issue_suite_review` | B | `gaia-steward-lane` (`issue-suite-review`), a written proposal only |
| `issue_founder_decision` | C | `gaia-steward-desk`, one question per affected family |

A closure (`forge.close_issue`) is emitted only under an enabled rule A1 to A5, a
complete census, an unchanged manifest snapshot, and `issueHygiene.writesEnabled: true`.
Outside an approved bounded batch the shipped policy has `writesEnabled: false`. With the authority record open, no
closure plan or action is emitted. In an explicitly approved fixture, disabling
writes reports proven items as `ready (writes disabled)`; neither case can close.

A bounded pilot is a separate, narrower path through the same executor, and it is not current authorization:
`steward_issue_close.py --pilot-decision <id>` admits only the exact `(key, issue)` pairs of a reviewed spec in
`PILOT_SPECS`, and only while the founder record of that id is decided, approved, carries the spec's digest and is
byte-identical to the record on `main` of the pilot repository (fetched afresh before the gate, the reservation, the
marker and the close, so approval is the merged record and a revocation on `main` stops every host). It neither reads nor
changes `writesEnabled`. Its cap, replay protection and in-flight attempts live on the shared ref
`steward/evidence-pilot-<id>` of the pilot repository (the ledger remote must resolve to it for fetch and push). That ref
is inside the protected `steward/evidence-*` namespace (founder decision S2, 2026-11-23), so it is permanent and
append-only: the repository ruleset forbids deleting or rewriting it, and `scripts/check_steward_evidence_protection.py`
proves the namespace is covered. A pilot ledger, once created, cannot be cleaned up. Recovery never abandons an attempt
younger than 30 minutes (a floor that assumes roughly synchronized host clocks), and a run re-checks the record on `main`
and re-reads its own attempt (and checks that the record's bytes are still the ones the attempt was reserved under)
before posting its marker and before closing; under clock skew that re-read is the backstop. An attempt that posted its
own marker and then stopped before the close (a transient failure of those checks, or a crash) is resumed by
`--pilot-recover` under the same attempt, from the checkout that reserved it only and only if the issue was neither
closed nor reopened since the reservation (by position in GitHub's close/reopen history against the count and digest
the reservation recorded, never by a clock), with every check run again: no second marker is posted, and missing payload
parts and the close are written. Any other marker, a close or reopen since the reservation, or an unreadable event
history is a founder decision (a reopened issue is never re-closed). Recovery writes to the permanent ledger only with the
pilot's authority, records a close only when the history shows exactly one close by our closer with the planned reason,
and never abandons an attempt whose issue was closed or reopened since the reservation. Under a pilot, a repeat of a closed pair exits 2
(`pilot-replay`), never 0. The reservation is taken before any forge write. The
downstream umbrella check is enforced unconditionally. The procedure and its residual limits are in
`gaia-steward-issue-hygiene` and `founder/reports/upstream-backlog-2026-11/HYGIENE_PILOT_READINESS_2026-11-23.md`.

The executor does not trust the action file. `scripts/steward_issue_close.py` re-derives the
proof from the checkout (writes, rule, A5 workflows, per-run cap, receipt path, census, manifest
digest, closing comments) and exits 2 on any gap, before a forge is built. It re-reads the live
issue, then posts one marked comment, or finds the one our closer identity already posted.
Immediately before close it re-reads the live issue and complete comment history,
verifies every preserved part byte-for-byte, and refuses edits, objections or unknown
identity. The public `executeClosure(s)` facade independently enforces the same gate;
calling it without a checkout cannot write. It then closes the issue and appends a receipt to `.gaia/steward/issue-hygiene/receipts/<run>.jsonl`.
A `closed` outcome carries exactly one proof of its closing comment: `commentUrl` naming this
issue, `commentId`, or `markerVerified: true`. Two or more proofs are refused.

Closures are exactly-once: the runner never emits a pair already recorded in the outcome store or
a receipts file, and such a pair is skipped with no forge call and no new receipt. A live re-read
that finds the issue already closed, without our receipt, writes an `already-closed` receipt. Exit
codes are documented in `gaia-steward-issue-hygiene` (0 done, 1 failed or blocked-identity, 2 refused,
3 blocked, and for a pilot only (`--pilot-decision` or `GAIA_STEWARD_ISSUE_HYGIENE_PILOT`), 4 when the outcome is not `closed`). An exit-2 refusal is recorded as a `refused` outcome with a reason code: the step settles, and a later
emission may try the pair again. Three refusals of one pair escalate to one founder question (`closure-refused`).

A pair the steward closed is never closed again, even when a person reopens it. The sensor raises one founder note
(`reopened-after-closure`) that lists the reopened issues. The closure budget is per UTC hour and per run; pending
closures count against it at emission, and the gate reserves each slot under a repository-keyed lock (B8).

Nothing is deleted, and nothing is accepted on a person's behalf. A blocked forge
(auth, rate limit, transport) halts the run. A closure with no token is not run and
reports `NOT RUN`.

Routine 18's human contract is `founder/steward/routines/issue-hygiene.md`.
Its decision record is `founder/steward/decisions/steward-issue-closure-authority.json`.
