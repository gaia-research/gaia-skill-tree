# Arbor I edge declaration drafts (2026-12-03)

These two files are drafts of new Arbor edge declarations
(`gaia.arbor-edge-declaration/v1`), offered for admission. Nothing was
imported: no file under `registry/arbor/` was written, and no declaration
digest exists in the registry for either one.

| File | Pair (from -> to) | Relation | Claim id | Pre-registered in |
|---|---|---|---|---|
| `diagnosing-bugs-duplicates-systematic-debugging.json` | `mattpocock/diagnosing-bugs` -> `obra/systematic-debugging` | `duplicates` | `two-pre-fix-investigation-protocols-overlap` | gaia-research `experiments/arbor-i-debug-rootcause/protocol.json`, H3 (contrasts `pair-vs-sd`, `pair-vs-db`) |
| `verification-before-completion-duplicates-executing-plans.json` | `obra/verification-before-completion` -> `obra/executing-plans` | `duplicates` | `fresh-verification-duty-already-in-plan-execution` | gaia-research `experiments/arbor-i-plan-fault/protocol.json`, H3 (contrast `duplicates-vbc`) |

What they are:

- Each is one `expert-declared` hypothesis (evidence tier source-declared),
  read from the two skills' instructions at pinned commits. The skill owners
  receive primary attribution; Claude (Anthropic AI agent), Claude Code session
  `session_01HtvGHmpw3iEUn2zGYEVn3i`, is the supporting author. The owners did
  not write, review or endorse the wording.
- `duplicates` here means behavioural overlap between two canonical skills that
  both keep their identity, history and ownership. It does not ask for any
  merge, removal or re-curation.
- Neither is benchmark-observed or governed-interpreted. No run has observed
  either relation. Results from the overnight arms, if any, are workstation
  smoke evidence (B5) and do not change these records.
- The pair order records which skill the experiment treats as the added one;
  it asserts no direction.

Read-only check (run 2026-12-02T18:18Z UTC; contract plus both endpoint pins
against current canonical bytes):

```
cd /Users/marcotiongson/arbor-wt/tree
PYTHONPATH=src python3 -m gaia_cli dev arbor check <absolute path to the draft>
# -> Arbor check passed (1 record)   (both files)
```

To admit a draft, a Verifier would run, from the repository root on a
`review/meta/` branch, one command per file:

```
gaia dev arbor import founder/reports/arbor-i-research-2026-12-03/arbor-proposal/edge-declarations/diagnosing-bugs-duplicates-systematic-debugging.json
gaia dev arbor import founder/reports/arbor-i-research-2026-12-03/arbor-proposal/edge-declarations/verification-before-completion-duplicates-executing-plans.json
```

then `gaia dev docs` and commit the regenerated Arbor projection with the
source. Admission is the Verifier's decision; this folder does not make it.
