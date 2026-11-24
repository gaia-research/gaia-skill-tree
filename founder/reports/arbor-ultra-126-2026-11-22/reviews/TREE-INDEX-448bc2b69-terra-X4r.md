# Terra review TREE-INDEX X4r at 448bc2b69

- **Gate:** TREE-INDEX Terra re-review, slice X4r (D-056)
- **Reviewed SHA:** `448bc2b69b39c40614ba9da3dda5578fc4f6b0ec`
- **Reviewer agent + model:** `reviewer-shared` (`openai-codex/gpt-6.1-terra:high`, thinking `high`)
- **Runner receipt:** `pi-reviewer --agent reviewer-shared --timeout 10800 --json`, launched by the orchestrator in herdr pane `w31:p2C`; receipt `status: "completed"`, `exit_code: 0`, `tools: "read,grep,find,ls,bash"`.

Terra's output follows unchanged below the divider.

---

## Status

**issues_found — CHANGES REQUIRED**  
Reviewed SHA: `448bc2b69b39c40614ba9da3dda5578fc4f6b0ec`  
Blocking findings: **yes**

## Findings

- `tests/test_build_arbor_skill_index.py:54` — **warning; deliverable 4**: The offline plan test replaces `generateCandidate` with an in-process stand-in. Its socket patches therefore do not cover the real generator subprocess, and the source-string check does not inspect that generator. A network or model call introduced there could pass the test. Exercise the real plan path with network/model access denied or instrumented across the subprocess boundary.

## Prior findings

- **Arbor failure isolation: closed.** The added orchestration test exercises `main` in both write and check modes with each Arbor step failing.
- **Plan offline and no writes: not closed.** The byte-and-mtime snapshot addresses overwrites, but the real generator is excluded from the network check as described above.

## Coverage

- `tests/test_arbor_skill_index.py` — diff and changed functions read in full.
- `tests/test_build_arbor_skill_index.py` — diff and changed functions read in full.
- `tests/test_build_docs_arbor.py` — diff and changed functions read in full; no existing assertion was removed or weakened.
- `tests/test_docs_cohesion_rarity_guard.py` — diff and changed functions read in full.

## Verification Limits

- `python3 -m pytest -q tests/test_arbor_skill_index.py tests/test_build_arbor_skill_index.py tests/test_build_docs_arbor.py tests/test_docs_cohesion_rarity_guard.py` — **68 passed in 0.90s**.
- No full suite, network, or model calls were run. Historical index byte parity was not independently verified.
- The worktree had an existing untracked `.pi/tasks/` directory.
