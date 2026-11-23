# Terra review TREE-INDEX X3 at f025a9644

- **Gate:** TREE-INDEX Terra review, slice X3 (gaia-skill-heaven ledger D-056)
- **Reviewed SHA:** `f025a96440644f9b63d594559665375df154ab8b`
- **Reviewer agent + model:** `reviewer-shared` (`openai-codex/gpt-6.1-terra:high`, thinking `high`)
- **Runner receipt:** `pi-reviewer --agent reviewer-shared --timeout 10800 --json`, launched by the orchestrator in herdr pane `w31:p2C`; receipt `status: "completed"`, `exit_code: 0`, `tools: "read,grep,find,ls,bash"`.

Terra's output follows unchanged below the divider.

---

## Status

**Reviewed SHA:** `f025a96440644f9b63d594559665375df154ab8b`  
**Verdict:** CHANGES REQUIRED  
**Blocking findings:** yes

## Findings

- `scripts/build_docs.py:1391` — **warning; round-1 step-isolation requirement:** `build_arbor_projection` imports `ARTIFACT` from the retrieval-index builder before calling `checkStore` or `replay`. An import-time failure in that builder or one of its dependencies therefore blocks the Arbor projection step as well as the index step. Move the artifact name to a dependency-free shared constant, or otherwise exclude the path without importing the index builder. Keep index-specific imports inside `build_arbor_skill_index`.

## Coverage

- `scripts/build_docs.py` — diff and changed functions read in full.
- `scripts/publication_context.py` — diff and changed mapping read; no functions changed.
- `.github/workflows/validate.yml` — diff and workflow read in full.
- `.github/workflows/docs-cohesion.yml` — diff and workflow read in full.

## Verification

- `python3 -m pytest -q tests/test_build_docs_arbor.py tests/test_docs_cohesion_rarity_guard.py` — **18 passed**.
- Checked the reviewed SHA and worktree status; `.pi/tasks/` was untracked.

## Verification Limits

No full suite, network access, model calls, or live CI run. The import-failure isolation finding was established by code inspection rather than fault injection.
