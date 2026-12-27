---
name: gaia-arbor-ingest
description: >-
  Playbook for admitting a reviewed set of drafted Arbor records (declarations,
  edge declarations, benchmark receipts, edge observations) into
  registry/arbor/sources through the gaia dev arbor verbs, in dependency order,
  and proving the store is still consistent afterward. Use when: a proposal
  folder from a pre-registered experiment needs to go into the ledger, a
  reviewed receipt or edge observation is ready to import, or you need to
  rehearse an admission against a scratch copy of the registry first. Triggers:
  "import these arbor drafts", "admit the edge observations", "land the
  arbor proposal on the branch", "rehearse the arbor import", "check this draft
  before it goes in". Does not import interpretations or acceptances without a
  curator approval reference, and does not publish the site projection (that is
  gaia-arbor-publish).
playbookVersion: 1
class: B
objective: >-
  Move a reviewed set of drafted Arbor records from a proposal folder into
  registry/arbor/sources through the gaia dev arbor verbs, declarations before
  the observations that target them, replay the generated profiles and edges,
  and prove the whole store still checks clean, with the status summary
  captured before and after.
capability: >-
  Reading drafted ledger records against the Arbor contracts, sorting them into
  importable, held for a curator, and rejected, resolving or recording advisory
  lint warnings, running the import verbs in dependency order, and confirming
  the resulting store with the read-only check and status summaries.
preconditions:
  - gaia whoami resolves to verifier, override, or bootstrap, not denied (a scratch rehearsal may set GAIA_OPERATOR_OVERRIDE=1 on its scratch commands only, and says so in the receipt; a real admission never sets it on the agent's own authority)
  - the working tree is on a review/meta/* or dev/* branch, never main
  - every draft came from a pre-registered experiment, and each artifact sha256 cited in a receipt or observation resolves to bytes you can hash
  - the active gaia is this checkout's source (PYTHONPATH=src), and gaia dev arbor --help lists status and lint
  - no other process holds registry/arbor/.store-lock
steps:
  - id: whoami
    run: gaia whoami
    proves: the authorization path (verifier, override or bootstrap) is recorded; denied stops the playbook
  - id: status-before
    run: gaia dev arbor status --json > {status_before_path}
    proves: the ledger summary before any write is saved outside registry/arbor, for the before and after comparison
  - id: classify-drafts
    judgment: IMPORTABLE | HOLD_FOR_CURATOR | REJECTED
    rules: >-
      Read each draft's schema and body. IMPORTABLE only for gaia.arbor-expert-declaration/v1,
      gaia.arbor-edge-declaration/v1, gaia.arbor-benchmark-receipt/v1 and
      gaia.arbor-edge-observation/v1 whose artifact hashes resolve and whose
      text states what was measured without concluding. HOLD_FOR_CURATOR for any
      gaia.arbor-interpretation/v1, gaia.arbor-edge-interpretation/v1,
      gaia.hh-observation-ref/v1 or gaia.hh-acceptance/v1, unless the operator supplied the curator's own
      approval reference and authority.actor names that person. REJECTED for a
      draft that carries a conclusion, a verdict word, a support value it did
      not earn, or an artifact hash you could not resolve. REJECTED also for a
      receipt or observation whose trials were launched after B7 (gaia-research
      RATIFICATION, 2026-12-03) when any trial record lacks a claude-zero-bench
      launch receipt (record field launchReceipt) or that receipt fails
      claude-zero-bench verify-receipt, and for any *.qualification.receipt.json
      draft, which is lint-only and never imported. Order the IMPORTABLE
      set: edge and single-skill declarations first, then receipts and
      observations that target them.
  - id: lint-draft
    run: gaia dev arbor lint {draft_path}
    proves: contract errors (exit 1) and advisory warnings for this draft are listed; repeat once per draft before any import. Lint does not resolve the target declaration or claim id, so a receipt aimed at a claim that does not exist lints clean; that is caught by check and import, not here
  - id: resolve-lint
    judgment: RESOLVED | RECORDED | BLOCKS
    rules: >-
      A contract error is BLOCKS. A warning that reflects a real defect in the
      draft (difference does not equal treatment minus control, a count on one
      arm only, observedAt before the target declaredAt, a conclusion-style
      word, a duplicate artifact digest, an authority actor that reads as an
      agent on an interpretation) is BLOCKS until the draft is redrafted and
      re-linted. A warning that is accurate but not a defect (for example an
      authority.basis that cites a ruling rather than a commit, already stored
      in the same form) is RECORDED in the receipt with its text and the reason
      it does not block. A note about identical bytes already stored is not a
      warning.
  - id: check-declaration
    run: gaia dev arbor check {declaration_path}
    proves: the declaration passes the contract, endpoint admission and a full in-memory rebuild (final line "Arbor check passed (1 record)"); repeat once per declaration or edge declaration
  - id: import-declaration
    run: gaia dev arbor import {declaration_path}
    proves: the declaration is stored under registry/arbor/sources, the printed sha256 is recorded, and any new pin was published by the verb; repeat once per declaration
  - id: check-observation
    run: gaia dev arbor check {observation_path}
    proves: the receipt or edge observation resolves its target declaration in the store and rebuilds clean; repeat once per observation
  - id: import-observation
    run: gaia dev arbor import {observation_path}
    proves: the observation is stored, and the printed sha256 (the canonical record digest, not the sha256 of the file's bytes; record both) is recorded; repeat once per observation. A second import of the same file prints "Already present" and exits 0
  - id: replay
    run: gaia dev arbor replay
    proves: profiles, edges.json and runtime files are regenerated from the immutable sources
  - id: check-store
    run: gaia dev arbor check
    proves: the whole store checks clean; the final line of its output is quoted literally in the receipt
  - id: status-after
    run: gaia dev arbor status --json > {status_after_path}
    proves: the ledger summary after the writes is saved next to the before copy, and the counts that changed are listed
stopConditions:
  - classify-drafts marks a draft HOLD_FOR_CURATOR (interpretation, edge interpretation, hh observation ref or hh acceptance) and no curator approval reference was supplied — leave it in the proposal folder and land it in the founder queue with the draft path; never import it, never fill in authority.actor yourself
  - the operator supplied a curator approval reference but the draft's authority.actor does not name that same person, or reads as an agent — land in the review packet; do not edit the actor to fit
  - any contract error from lint or check, or any admission error from import — land in the review packet with the verbatim error; do not retry with an edited record to make it pass
  - check reports that a declaration's endpoint content bytes no longer match canon — land in the review packet for a redraft against current bytes; do not run gaia dev arbor pin to refresh, because a refreshed pin detaches existing records
  - a draft carries a conclusion, a verdict, a prestige field, or a support value it did not earn — land in the review packet; the rewrite is the drafter's act
  - an artifact sha256 cited by a draft cannot be resolved to bytes — land in the review packet; do not import against a hash nobody can check
  - the subject is a frozen skill (itself frozen or inside a frozen suite, see src/gaia_cli/frozen.py) — stop, never touch it, land in the founder queue
  - gaia whoami reports denied, or the work is on main — stop and report in the rolling lane; do not set GAIA_OPERATOR_OVERRIDE on your own authority
  - check-store fails after the imports — do not delete files by hand; land in the founder queue with the output, because sources are immutable and the repair is a reviewed act
proof:
  - whoami output and the branch name are recorded
  - status-before and status-after both exist, and the receipt lists which counts moved
  - each import printed an Imported or Already present line, and every sha256 is listed with its stored path
  - the literal final line of check-store (for example "Arbor check passed (N records)") is quoted, and exit status was 0
  - every lint warning is listed as RESOLVED or RECORDED with its text
  - no file under registry/arbor/profiles, runtime or edges.json was edited by hand, and no frozen skill was touched
done: >-
  Every IMPORTABLE draft is stored under registry/arbor/sources with its digest
  recorded, replay has regenerated the profiles and edges, the final store
  check passed with its output quoted, the status before and after is on file,
  and everything held or rejected is listed with where it landed.
---

## Overview

This playbook admits drafted records to the Arbor ledger. It writes only through
`gaia dev arbor import` and `gaia dev arbor replay`, which are operator-gated.
It does not decide what a record means. A declaration states a hypothesis, an
observation states what was measured, and an interpretation is a curator's own
act. This playbook stops at the interpretation boundary. It does not publish the
site projection; hand that to `gaia-arbor-publish` once this one is done.

Everything measured in these drafts is workstation smoke evidence (B5). Nothing
here is a benchmark result, and no Hell-Heaven stamp can be issued from it.

Since B7 (gaia-research `founder/RATIFICATION.md`, 2026-12-03), every Claude Code
trial behind a receipt must have been launched by `claude-zero-bench`. Its launch
receipt (`gaia.claude-zero-bench.launch-receipt/v2`) records `evidenceClass:
smoke` and `b5.status: not-established` on the workstation backend; that is the
honest label, not a defect to fix here. A higher class needs a backend the founder
has approved. Admission itself still waits on the founder's L1 and L2 rulings.

## Dependency order

1. Declarations (single-skill expert declarations, edge declarations).
2. Receipts and edge observations that target a stored declaration claim.
3. Never by this playbook: interpretations, edge interpretations, hh observation refs, hh acceptances.

An observation cannot be admitted before the declaration it targets is stored,
so `check-observation` runs after `import-declaration` when the target is a
declaration in the same set. When the target declaration is already in the
store (the usual case for a receipt aimed at an existing claim), the
observation checks and imports without any declaration import first. For a draft set with no
dependencies between records, order within a group does not matter. There is no
temporal check in the code (declaredAt against observedAt), so `lint` rule (c)
is the only guard on that ordering; resolve it.

## Staging the drafts

Draft file names are only unique within one experiment: two experiments can
each emit `bs-named-vs-placebo.<tag>.receipt.json`. When a proposal folder
collects drafts from several experiments, copy each draft byte for byte into a
per-experiment subfolder (`receipts/<experiment>/<file>`) and keep a
`MANIFEST.tsv` (file, sha256 of the file bytes, schema, target skill or pair,
claim id, source path). A flat copy silently overwrites. Import in the order
declarations, then everything else; the order within the second group does not
matter.

## Dry-run reading (check only)

By default, read the drafts and run only the `lint-draft` and `check-*` steps
that do not depend on unimported records. That writes nothing. A dependent chain
(an observation whose declaration is not stored yet) cannot be checked in the
real registry; rehearse it in a scratch copy instead.

## Rehearse in a scratch copy

The global `--registry` option takes the repository root (the directory that
contains `registry/`), not the `registry/` directory itself: the code resolves
`<root>/registry/arbor`, `<root>/registry/nodes` and `<root>/registry/named`.
Mutating verbs refuse a registry path that is the bundled snapshot or not a
writable directory. Keep the scratch directory outside the repository. The
whole `registry/` directory was about 19 MB on 2026-12-03, so copy all of it;
copy only `arbor`, `named`, `nodes` and `schema` if it ever grows past about
200 MB. Put `GAIA_OPERATOR_OVERRIDE=1` on the scratch commands only and name it
in the receipt.

```
mkdir -p {scratch}
cp -R registry {scratch}/registry
gaia --registry {scratch} dev arbor status --json
gaia --registry {scratch} dev arbor check
gaia --registry {scratch} dev arbor import {declaration_path}
gaia --registry {scratch} dev arbor check {observation_path}
gaia --registry {scratch} dev arbor import {observation_path}
gaia --registry {scratch} dev arbor replay
gaia --registry {scratch} dev arbor check
```

`replay` prints one line per regenerated profile; read its exit status and the
final check line, not the listing. The scratch copy has no git history, so it
cannot answer `--require-history`. The real run still ends with the plain
check, and CI runs the history check on a full clone. Delete the scratch
directory when done. A rehearsal is not an admission: the real run still goes
through the steps above.

After an admission, receipts and edge observations attach to their claims but
support stays `expert-declared`: each claim with an observation and no
interpretation moves into `awaitingCurator` in the status summary, and the
research backlog shrinks by that many claims. That is the expected result, not
a defect. Only a curator's interpretation changes support.

A draft can go stale between drafting and admission. A release that changes a
named skill's canonical bytes makes `check` and `import` refuse a declaration
pinned to the old bytes (`canonical skill hash mismatch`); seen on 2026-12-03,
when v10 landed between two rehearsals. Rehearse again on the registry you will
import into, never on an older copy. A refused declaration is drafted again by
its author against the current bytes; do not edit a hash to make it pass. A
receipt pinned to the old bytes still imports and attaches to that pinned
subject, and its claim then shows under stale or inapplicable in the status
summary. Say so in the receipt.

## Receipt

Write the receipt in the review packet, not in the registry: the branch, the
whoami line, the drafts and their classification, each lint warning and its
disposition, each stored digest (canonical record digest and file-bytes sha256) and path, the quoted final check line, and the
status counts before and after. Say when something was not run.

## Reference

- `registry/arbor/README.md` — doctrine, record tiers and the verbs.
- `founder/steward/PLAYBOOKS.md` — the playbook contract this file opts into.
- `trigger-prompts.md` — realistic positive and negative prompts for triggering.
- The research stages that draft these records are the skills named
  gaia-arbor-candidates, gaia-arbor-hypothesize, gaia-arbor-experiment-plan,
  gaia-arbor-calibrate, gaia-arbor-benchmark, gaia-arbor-pair and
  gaia-arbor-verify in gaia-research. `gaia-arbor-stamp` is a research-owned
  stage and is not an input here.
