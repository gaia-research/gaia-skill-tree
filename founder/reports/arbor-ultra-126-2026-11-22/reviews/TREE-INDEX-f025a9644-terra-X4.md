# Terra review TREE-INDEX X4 at f025a9644

- **Gate:** TREE-INDEX Terra review, slice X4 (gaia-skill-heaven ledger D-056)
- **Reviewed SHA:** `f025a96440644f9b63d594559665375df154ab8b`
- **Reviewer agent + model:** `reviewer-shared` (`openai-codex/gpt-6.1-terra:high`, thinking `high`)
- **Runner receipt:** `pi-reviewer --agent reviewer-shared --timeout 10800 --json`, launched by the orchestrator in herdr pane `w31:p2C`; receipt `status: "completed"`, `exit_code: 0`, `tools: "read,grep,find,ls,bash"`.

Terra's output follows unchanged below the divider.

---

## Status

**issues_found — CHANGES REQUIRED**  
Reviewed SHA: `f025a96440644f9b63d594559665375df154ab8b`  
Blocking findings: **yes**

## Findings

- `tests/test_build_docs_arbor.py:158` — **warning; deliverable 2 / round-1 failure isolation**: `test_index_failure_never_blocks_arbor_publication` calls the Arbor projection directly **before** invoking the failing index step. It would pass even if the docs pipeline ran the index first and stopped before checkStore, replay, edges, or runtime on failure. Exercise the actual docs-step orchestration with an index failure and assert that the other Arbor steps still run and publish or check their outputs.

- `tests/test_build_arbor_skill_index.py:153` — **warning; deliverable 4**: The test named `test_plan_cli_is_offline_and_writes_nothing` checks file names before and after, not file contents, and does not detect a network or model call. An existing file could be overwritten without failing the test. Snapshot file bytes as well, and deny or instrument network/model entry points while running the command.

## Coverage

- `tests/test_arbor_skill_index.py` — diff and changed functions read in full.
- `tests/test_build_arbor_skill_index.py` — diff and changed functions read in full.
- `tests/test_build_docs_arbor.py` — diff and changed functions read in full; no existing assertions were removed or weakened in the diff.
- `tests/test_docs_cohesion_rarity_guard.py` — diff and changed functions read in full.

## Verification Limits

- `python3 -m pytest -q tests/test_arbor_skill_index.py tests/test_build_arbor_skill_index.py tests/test_build_docs_arbor.py tests/test_docs_cohesion_rarity_guard.py` — **63 passed in 0.77s**.
- No full suite, network, or model calls were run. The review did not independently establish historical index byte parity.
- The worktree contained an existing untracked `.pi/tasks/` directory; no files were modified.
