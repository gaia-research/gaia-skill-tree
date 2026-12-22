# Founder decision records

One JSON file per open founder decision that is **not** produced by a sensor:
a product, ontology, or policy question someone has to answer. The Steward
founder desk (`src/gaia_cli/steward/desk.py`) reads every `*.json` file in this
directory; each record whose `status` is `open` appears under
`NEEDS YOUR DECISION`. Issue reconciliation also reads the four `issue-question-q-*.json`
records and the scoped #1796 repoint decision described below. The existing #2283
marker document is an explicit prerequisite for the four locks, not a decision record.

Records are for questions a person raises on purpose. Questions Steward
discovers itself (Class C debt, escalated lane entries) reach the desk
automatically and need no file here.

## Format

File name `<id>.json`; the `id` inside must equal the file stem.

```json
{
  "schemaVersion": "steward-decision-v1",
  "id": "ship-gate-advisory",
  "status": "open",
  "decision": "Should the ship gate block on a red dependency advisory?",
  "whyItMatters": "A red advisory today ships silently.",
  "evidence": ["advisory run 41", "two incidents last month"],
  "recommended": "Block, with a label override.",
  "alternative": "Warn only.",
  "unblocks": "The release workflow rewrite.",
  "links": ["https://github.com/gaia-research/gaia-skill-tree/issues/0000"]
}
```

| Field | Type | Rule |
|---|---|---|
| `schemaVersion` | string | exactly `steward-decision-v1` |
| `id` | string | lowercase `[a-z0-9][a-z0-9._-]*`, equals the file stem, unique |
| `status` | string | `open` appears on the desk as a pending decision; `decided` is history, except a `decided` record with `resolution: approved` and no `landedIn`, which `gaia steward founder` lists as approved-awaiting-landing (see below) |
| `resolution` | string | optional, non-empty; `approved` marks a founder approval (see below), any other value is interpreted only by an explicitly scoped consumer |
| `landedIn` | string | optional, non-empty; the PR, commit or release where an `approved` record's change landed |
| `decision` | string | the question, stated once, non-empty |
| `whyItMatters` | string | non-empty |
| `evidence` | list of strings | facts, not opinions; may be empty |
| `recommended` | string | the answer you would give, non-empty |
| `alternative` | string | the next-best answer, non-empty |
| `unblocks` | string | what moves once this is decided, non-empty |
| `links` | list of strings | issue, PR, or repo-relative path; may be empty |

Exactly the required keys above plus optional `resolution` and `landedIn`: an unknown or missing
required key makes the record malformed.

## Lifecycle

1. Add `<id>.json` with `"status": "open"`.
2. When the question is answered, set `"status": "decided"` (keep the file as
   the audit trail) and put the ruling where it belongs (RATIFICATION, issue,
   policy).

## Locked issue families (#2283)

C1–C4 are final founder rulings, not requests to re-adjudicate them. Their records
use `id: issue-question-q-<hash>` and preserve the exact `issue-question/q-<hash>`
target in both `links` and `evidence`, the source debt ID in `evidence`, affected
issue links and the founder authority comment. No extra schema fields are used.

`issuehygiene/questions.py` validates these mappings and recognizes only the
explicit resolutions defined for each family (preserving the original #2283
resolutions and, for C2 and C3, their 2026-11-15 amended resolutions). The
sensor, dry-run CLI and closure executor's independent re-derivation all load
them. Reconciliation removes only the answered question; unrelated new questions
remain Class C. C1 permits a technical-only B proposal without closure or
release acceptance. Under the 2026-11-15 rulings (`CAMPAIGN.md` rulings 2 and 3),
C2 (`records-and-version-sync-migration-deferred`) and C3
(`records-and-version-sync-only`) release only the narrowly enumerated baseline
children (`PLAN.md`: 67 `garrytan/*` children and 4 `addy-osmani/*` children)
when exact A1 registry/source proof independently establishes closure; umbrellas,
new/absent/alias-suspect GBrain candidates, breadth audit #2276,
`skip-child-gate` on GBrain, and Addy handle migration/published-ID renames
remain `held`/`none` (or Class C if an unrelated question exists). Old full-hold
resolutions (`migration-deferred`, `curation-deferred`) remain supported
fail-closed. C4 and its held descendants remain `held`/`none`, not actionable
batches or closure proposals. A generic `upstream:needs-info` label also
prevents any item from becoming actionable or A1-closable.
The existing `founder/steward/FOUNDER_LOCK_2283.md` implementation boundary or
any canonical lock record enables the complete lock contract: that marker document
must be a file and all four mapped records must be finalized and valid. Missing or
renamed marker documents and missing, renamed, open, malformed or mismapped records
refuse reconciliation; they cannot silently remove final authority.
Unrelated fresh checkouts without
that document or any canonical lock record retain ordinary reconciliation and
do not acquire these rulings. The manifest retains each source body digest and
cites the decision record; it does not rewrite issue or registry payloads.

These records do **not** decide `steward-issue-closure-authority.json`, change
`writesEnabled`, activate workflows or update a live ledger. Old persisted debt
requires a separate authorized re-observation before its queue state can change.

## Closed issue #1796 — intentional repoint (FD-05)

`steward-issue-1796-intentional-repoint.json` records only the founder's #1796
ruling. Issue hygiene omits the version-discrepancy reason for that exact closed
Ruflo v3.41.2 umbrella only if the AgentDB record still matches the repoint and
its latest upstream sync event matches the pinned digest. Missing or mismatched
proof leaves version detection unchanged. This does not decide any proposal or
question, cover other children, or authorize writes. #1996 is separate: the founder closed it on
2026-12-21 (follow-up #2740).

## Frozen post-freeze history acknowledgements (#2283 S7)

A frozen skill's timeline is append-only, so rank events recorded after its
freeze can never be repaired. `frozen_skill_drift` reports them until a founder
acknowledges them with an ordinary decision record (no extra schema fields):

- file and `id`: any id starting `steward-frozen-history` (e.g. the per-skill
  `steward-frozen-history-mattpocock.diagnose`, or one dated record covering
  several skills, as founder ruling F4 did in `steward-frozen-history-2026-11-08`);
- `status: decided` and `resolution: acknowledged`;
- one `evidence` line per acknowledged event, exactly
  `postFreezeEvent <skill id> <timestamp> <action> sha256:<digest>`, copied from
  the event's `acknowledgementLine` in the sensor's `postFreezeHistory`. The
  digest covers the event's whole content, so a different event that happens to
  share the timestamp and action is not acknowledged; two byte-identical events
  need two copies of the line.

Each evidence line names its skill, so one record can acknowledge several
skills without one skill's line covering another's event. When two records carry
the same line, it counts once per record at most (the largest count in any one
record), so duplicating a record never covers an extra event.

Each event is matched exactly, so a later post-freeze event is reported again. A
malformed, open or differently resolved record acknowledges nothing. A stored
level that differs from the frozen level is never acknowledged this way; it stays
a founder decision. Steward never writes these records.

## Credential findings sent to review (FD-01)

`steward-credential-review-list-fd-01.json` uses the optional `credentialFindings`
field: a list of findings, each with exactly `path`, `pattern`, `fingerprint`,
`occurrence` and `contextSha256`, never a value. The secret scan reports those
findings as Class B `credential_review` instead of Class C `credential_leak`. They
stay open and each still needs an independently verified disposition record. The
record's content is pinned in `credentialDispositions.py`; an edit other than
adding `landedIn` empties the list until a new ruling changes the pin.

## Scoped unsafe-execution exceptions (#2283 F6)

`unsafe_execution` findings the founder ruled a scoped exception are pinned in
`sensors_security._RECORDED_EXECUTION_EXCEPTIONS` as (path, pattern, enclosing
function) -> record id, like the ungated-mutation exemptions. A matching finding is
still listed, annotated `acknowledged` with the record and scope; the file is
`healthy` only when every finding is covered. The same construct in any other file,
function or pattern still flags, and the exception lapses if the record is missing
or not `decided`. Current entry: `steward-humaneval-exec-benchmark-exception`
(HumanEval `_execAndCheck`, `exec-nonliteral`, benchmark use only).

## `gaia steward founder`

`gaia steward founder` lists the same records `gaia steward full` does, in three groups:

- **Pending** (`status: open`): decisions waiting for a ruling. They count toward "Decisions for you".
- **Approved, awaiting implementation or landing** (`status: decided`, `resolution: approved`, no `landedIn`):
  the founder has ruled, no new decision is needed, but the change is not yet recorded as landed. Set
  `landedIn` once it has.
- **Cannot be read**: malformed records, never dropped silently.

The command prints "Nothing requires a decision." only when all three groups and the Class C queue are empty.
A Class C kind that has no founder rule also keeps the queue incomplete: it is listed with its open count, nothing is
asked about it, and the command exits 2.
`--json` carries the same grouping under `decisionRecords`.

## Malformed records

A record that cannot be read, fails the format above, has an `id` that does not
match its file name, or duplicates another `id` never crashes the desk and is
never dropped silently. It is shown under `OPERATIONS` as
`invalid_decision_record` so it gets fixed or removed.

Never put credentials or secret text in a record; the desk prints these fields
verbatim.
