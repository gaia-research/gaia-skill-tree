# gaia-arbor-publish — trigger prompts

Used to check that realistic requests select this playbook, and that near misses
do not. Not a skill entry point: this file is a reference asset only.

## Should select gaia-arbor-publish

- "The edge observations are imported. Regenerate the Arbor projection and tell me exactly which files to commit."
- "build_docs --check is failing on docs/graph/arbor after my import. Fix it the right way."
- "Run gaia dev docs for the Arbor admission and run the Arbor tests; don't commit the og cards."
- "Two integration branches both changed registry/arbor/edges.json. How do we resolve it?"

## Should not select it (use the named alternative)

- "Import these draft receipts into the ledger." → gaia-arbor-ingest
- "Merge the Arbor PR now that CI is green." → not an agent action; visitor-visible changes wait for the founder
- "Report which Arbor claims need a retest." → gaia-arbor-audit
- "Stage the docs after a calibration." → dev-calibrate / gaia-review-meta-close
- "Hand-merge the conflict in docs/graph/arbor/edges.json." → never; regenerate after the other branch lands
