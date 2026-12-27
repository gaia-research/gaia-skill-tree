---
name: gaia-arbor-publish
description: >-
  Playbook for regenerating and verifying the published Arbor projection after
  records were admitted to registry/arbor: run gaia dev docs, stage only the
  deterministic commit set, confirm scripts/build_docs.py --check exits 0, and
  run the surgical Arbor test selection. Use when: an Arbor admission landed and
  the generated profiles, edges, runtime files and docs/graph/arbor need
  refreshing, a CI docs check is red on Arbor files, or you need the exact
  Arbor commit set. Triggers: "publish the arbor projection", "regenerate
  docs/graph/arbor", "which generated files do I commit after an arbor import",
  "build_docs --check fails on arbor". Does not admit records (that is
  gaia-arbor-ingest) and does not merge anything.
playbookVersion: 1
class: B
objective: >-
  After Arbor records are stored under registry/arbor/sources, regenerate the
  generated profiles, edges, runtime files and the site projection under
  docs/graph/arbor, stage only the deterministic commit set, and prove the
  result with a clean docs check and the Arbor test selection, leaving any
  visitor-visible change for the founder.
capability: >-
  Running the docs build, reading the resulting working-tree diff against the
  commit set the repository allows, separating deterministic generated files
  from warn-only noise, selecting and running the Arbor tests, and recognising
  a visitor-visible change or a generated-file collision that must wait.
preconditions:
  - the admitted records are already stored (gaia-arbor-ingest finished, or the records came from a reviewed branch) and gaia dev arbor check passes
  - gaia whoami resolves to verifier, override, or bootstrap, not denied
  - the working tree is on a review/meta/* or dev/* branch, never main, with no unrelated uncommitted changes
  - the active gaia is this checkout's source, and its own tests directory has the Arbor test files
steps:
  - id: preflight-check
    run: gaia dev arbor check
    proves: the stored sources, pins and generated files are consistent before regeneration starts; its final line is recorded
  - id: build-docs
    run: gaia dev docs
    proves: replay, the Arbor projection under docs/graph/arbor, the retrieval index and the other registry-driven artifacts are regenerated from the stored sources
  - id: classify-diff
    judgment: COMMIT_SET | NOISE_REVERT | VISITOR_VISIBLE | COLLISION
    rules: >-
      Read git status and git diff --stat. COMMIT_SET is the deterministic set
      and nothing else: registry/arbor/profiles, registry/arbor/runtime,
      registry/arbor/edges.json; docs/graph/arbor/**; docs/graph/gaia.json,
      docs/graph/named/index.json, docs/graph/gaia.gexf, docs/graph/gaia.svg;
      docs/api/v1/** for changed skills or contributors; the registry-driven
      stat blocks and mirrors that gaia dev docs changed; and
      docs/graph/ledger/data.json together with docs/api/v1/leaderboard.json,
      always as a pair. NOISE_REVERT is every warn-only file: docs/og/*.svg,
      docs/api/v1/trending/, docs/experiments/ml-graph-viz/layouts_3d.json and
      docs/okf/. These are not committed; restore them from the base ref with a
      reviewed command run by a human or the lead. VISITOR_VISIBLE is any
      change to docs html, js or css, a new surface, or a change in what the
      atlas pages render. COLLISION is the same generated file changed by
      another open integration branch.
  - id: verify-docs
    run: python3 scripts/build_docs.py --check
    proves: exit 0 means the committed artifact set has no undeclared drift beyond the warn-only categories; the last lines of its output are quoted
  - id: verify-nav
    run: python3 scripts/check_nav_mounts.py
    proves: the nav mount list still matches the docs sections, in case the change added or moved a section
  - id: select-tests
    judgment: ARBOR_SELECTION | ARBOR_PLUS_DOCS | ARBOR_PLUS_SITE
    rules: >-
      Run tests surgically, never the full suite; CI already runs it. The base
      selection is tests/test_arbor.py, tests/test_arbor_identity.py,
      tests/test_arbor_inspect.py, tests/test_arbor_committed_store.py and
      tests/test_build_docs_arbor.py. Add tests/test_arbor_skill_index.py and
      tests/test_build_arbor_skill_index.py when the retrieval index or named
      skills changed. Add the node tests/atlas-pages.test.js and
      tests/atlas-safety.test.js and tests/test_docs_site.py when a page or
      script under docs changed. Run them with python3 -m pytest, or node for
      the js files, and record the pass counts.
  - id: final-check
    run: gaia dev arbor check
    proves: the store and generated files still check clean after the build; the literal final line is quoted
stopConditions:
  - classify-diff finds VISITOR_VISIBLE — open or update the PR as draft, say what changed and which pages show it, and land it in the founder queue; an agent does not merge a visitor-visible change, even on green CI
  - classify-diff finds COLLISION with another open integration branch — land in the rolling lane; wait until that branch lands, update this branch from the new base, and regenerate with gaia dev docs; never hand-merge generated JSON and never resolve a conflict inside docs/graph/arbor by editing it
  - build_docs.py --check exits non-zero — land in the review packet with the diff lines; a missing file in the commit set is added by regenerating, never by editing a generated file
  - a hard-fail diff line names a file outside the commit set, or a registry source changed during the build — stop and land in the founder queue; gaia dev docs must not change sources, pins or nodes
  - gaia dev arbor check fails before or after the build — land in the review packet with the output; a stale generated file means replay was not run, which gaia dev docs does, so a failure after the build is a defect to report
  - any selected test fails — land in the review packet with the failing test names; do not skip or delete the test
  - a frozen skill appears in the diff — stop and land in the founder queue; frozen skills are never touched in batch work
proof:
  - preflight-check and final-check final lines are quoted, both exit 0
  - build_docs.py --check exit status and its last lines are quoted
  - the staged file list is given and every path is in the commit set; the reverted or unstaged noise files are listed by path
  - the Arbor test selection ran and its pass counts are recorded, with the exact selection named
  - the PR or review packet states whether anything is visitor-visible, and if so is marked held for the founder
done: >-
  The generated Arbor files and the docs/graph/arbor projection match the stored
  sources, only the deterministic commit set is staged, the docs check and the
  Arbor tests passed with their output quoted, and any visitor-visible change or
  collision is stated and held rather than merged.
---

## Overview

This playbook turns stored Arbor records into the published projection and
checks it. It writes only through `gaia dev docs`. It does not stage, commit or
push: the lead or a human commits the set it names. It does not merge, and it
does not decide whether a visitor-facing change is good.

## Why a commit set

`gaia dev docs` also regenerates files that differ by platform or by clock. The
repository's rule (CLAUDE.md, "Curation PR: which artifacts to commit") is to
commit the deterministic set only. For Arbor the set is
`registry/arbor/{profiles,runtime,edges.json}` and `docs/graph/arbor/**`, plus
the other deterministic artifacts the same run changed. `docs/graph/arbor/skill-index.json`
covers every named skill and is regenerated when named skills change; commit it
when it moved.

Profiles change only when a single-skill declaration, receipt or interpretation
changed. An edge-only admission changes `edges.json` and the runtime files of
the two endpoints, and `docs/graph/arbor/edges.json` and runtime index.

## Visitor-visible changes

The Arbor projection feeds the atlas, benchmark and dossier pages. A data-only
refresh that adds an edge or a subject changes what those pages show. State that
in the PR body. A change to `docs/**/*.html`, `*.js` or `*.css`, or a new page,
is gated outright. When unsure, gate it: a held PR costs a message. Mark it
draft and ask the founder to look; do not mark it merged-ready on green CI.

## Collisions

Two open branches that both touch `registry/arbor/edges.json` or
`docs/graph/arbor/**` conflict on generated bytes. Do not merge them by hand.
Let the first branch land, bring the second up to the new base, run
`gaia dev docs` again, and re-run the checks. The result is deterministic, so the
regenerated files are the correct merge.

## Reference

- `CLAUDE.md` — "Generated Artifacts", "Curation PR: which artifacts to commit",
  "Frontend changes are HUMAN-GATED".
- `registry/arbor/README.md` — what each generated file is.
- `trigger-prompts.md` — realistic positive and negative prompts for triggering.
- `founder/steward/PLAYBOOKS.md` — the playbook contract this file opts into.
