# gaia-arbor-ingest — trigger prompts

Used to check that realistic requests select this playbook, and that near misses
do not. Not a skill entry point: this file is a reference asset only.

## Should select gaia-arbor-ingest

- "The proposal folder has a declaration and two edge observations from the pre-registered pair experiment. Import them on this branch and replay."
- "Lint and check these drafted Arbor receipts, then admit the ones that pass."
- "Rehearse the admission of these Arbor records against a scratch copy of the registry before we touch the real one."
- "Land the reviewed edge declaration and its observations in registry/arbor/sources and show me the final check output."

## Should not select it (use the named alternative)

- "Write the edge interpretation and set its support to benchmark-confirmed." → a curator act; no agent issues it, and this playbook stops at that boundary
- "Regenerate docs/graph/arbor and stage the commit set." → gaia-arbor-publish
- "How healthy is the ledger? What needs a retest?" → gaia-arbor-audit
- "Find new skill candidates for Arbor." → gaia-arbor-candidates in gaia-research
- "Refresh the pin for the skill whose upstream changed." → a reviewed maintainer action, not an ingest
- "Calibrate this named skill's star level." → dev-calibrate
