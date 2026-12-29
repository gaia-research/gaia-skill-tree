# Routine — Credential review

| | |
|---|---|
| **Policy rule** | `credential-review-disposition` |
| **Sensor** | `secret-scan` — credential-shaped strings, stored only as a fingerprint |
| **Debt kind** | `credential_review` |
| **Authority** | Class B — draft a record, an independent verifier signs |
| **Cadence** | Every scan |
| **Decision** | `steward-credential-reconciliation-2283` (founder rulings 2026-11-06 and its follow-up), extended by `steward-credential-review-list-fd-01` (FD-01, 2026-12-14) |

---

## What it is for

Routing defaults to the founder desk (Class C). The scanner never moves a finding
here because of how its value looks: a reference, a placeholder or a file under
`tests/` is Class C like anything else.

A finding lands here only when the founder sent it here by name. The decided
record `founder/steward/decisions/steward-credential-review-list-fd-01.json`
(card FD-01, 2026-12-14) lists each one by path, pattern, fingerprint, occurrence
and context hash, never by value. The list settles nothing: every finding on it
stays open until its own disposition record is independently verified.

A new, changed or moved finding, an extra copy of a listed one and any finding in
an unlisted file stay Class C. A file can therefore have both a Class B debt for
its listed findings and a Class C debt for the rest; this route covers only the
first. The scanner pins the record's content, so if the record is edited,
reopened, unreadable or untracked, everything returns to Class C. Extending
the list takes a new founder ruling.

The work is a disposition record per finding, nothing else.

## Envelope to grant

The `POLICY.yaml` rule is authoritative; this guide cannot widen it.

- **May write:** `founder/steward/security-dispositions/**` only.
- **Never writes:** any source file, test, workflow, policy, decision or receipt.
  Nothing is rotated, revoked or edited.
- **May run:** `python scripts/steward_credential_disposition.py draft <debt id> --write`,
  `python scripts/check_security_dispositions.py`, the disposition tests.

## Procedure

1. Run the draft helper for the debt. It prefills path, pattern, fingerprint,
   occurrence and the stable-source-context hash.
2. Read the flagged line and its callers. Pick the locked policy: D1 mirrored
   Firecrawl/Impeccable source, D2 test/fixture value, D3 code/workflow/docs.
3. Fill in `policy`, `disposition`, `evidence` (specific, reproducible) and
   `author` by editing each drafted file in place: that edit, inside the allowed
   path, is the fill path, and no command does it for you. `disposition` is one of
   `synthetic-fixture`, `mirror`, `harmless-pattern` or
   `runtime-header-construction` (the helper prints them after `--write`).
   `author` is exactly the `agentId` you report in your builder outcome: the
   lead's integrate step copies that into the receipt's `builderAgentId`, and the
   consumer rejects a record whose `author` differs. Leave `verifiedBy`,
   `verifiedAt` and `verificationReceipt` empty. Describe a flagged line, never quote it: any
   text in a record or receipt that the secret scanner itself matches, in any
   field, is refused by the draft helper, by `hash` and by
   `check_security_dispositions.py`, because it would open a new finding. A
   finding inside a disposition file is fixed by rewriting that text; it never
   gets a disposition of its own.
4. Run `python scripts/check_security_dispositions.py`. It applies the
   consumer's own record checks, so an unknown `policy` or `disposition` fails
   here, before verification. It is the re-runnable proof: `draft --write` runs
   once and refuses to overwrite a record that already exists.
5. Stop and escalate rather than guess if the value could be live.

## Stop conditions

1. The value looks live, or its provenance is ambiguous.
2. The diff would touch anything outside `founder/steward/security-dispositions/`.
3. A record would need `verifiedBy` or a receipt, or any receipt would be written.
4. The line or token changed since the debt was observed.

## Independent verification

`verifiedBy` is never self-asserted. A different verifier agent reproduces the
evidence through the dispatch's `agent.verify` step. The lead's integrate step
then records that outcome as a receipt in
`founder/steward/security-dispositions/receipts/<id>.json` (schema:
`founder/steward/credential-verification-receipt.schema.json`) listing each
covered record's reviewed-content hash (`scripts/steward_credential_disposition.py
hash <record>`), and stamps `verifiedBy`, `verifiedAt` and `verificationReceipt`
into the records. The builder's envelope forbids the receipts directory, so it
cannot write one. The consumer accepts a record only when its receipt exists and
is committed, is for this file's `credential_review` debt, names the same
verifier, a different builder equal to `author`, and covers the record's content.

A record binds to the finding's token, its occurrence and its stable source
context: the token's line, the two non-blank lines either side, and the chain of
enclosing less-indented block headers (the function or class around it). Only
edge ASCII whitespace and CR/LF are ignored, so a space or non-breaking space
inside the line counts. It does not bind to the whole file: an edit outside that
window and scope does not reopen it; a changed token, line, window or enclosing
scope, or moving the line to another function, does. If two live findings share
pattern, fingerprint and context (identical occurrences) neither is decided, so
make them distinguishable in the source. A record that omits `occurrence` is
malformed and blocks every occurrence of that token.
