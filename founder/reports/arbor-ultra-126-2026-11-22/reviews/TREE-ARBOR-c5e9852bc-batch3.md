## Status

clean

## Findings

No blocking or non-blocking discrepancies found in Batch 3.

### Part A — Claim review

For all seven claims, I verified the pinned file bytes against the declared SHA-256, checked the cited ranges and quotations at their stated line numbers, and compared the attributed owner with the canonical record’s `contributor`. Each declaration identifies the drafting model and session, records the requested evidence-tier and governance caveats, and includes a one-session falsifier. None asserts prestige, a stamp, or invocation permission.

| Claim | Bytes, citations, and §4 rules | Human-led external action supported? |
|---|---|---|
| `huggingface/huggingface-llm-trainer` | Pass | Yes — submits hosted training with Hub persistence enabled under the stated prerequisites. |
| `huggingface/huggingface-vision-trainer` | Pass | Yes — submits hosted vision training after the specified input choices and checks. |
| `mattpocock/to-spec` | Pass | Yes — publishes to the hosted tracker after the user validates test seams. The invocation restriction is not presented as permission. |
| `mbtiongson1/gaia-bot-curate` | Pass | Yes — publishes the verified review branch and opens a PR after filtration. |
| `mbtiongson1/gaia-docs-sync` | Pass | Yes — pushes the verified documentation branch and opens a PR. |
| `mbtiongson1/gaia-preview` | Pass | Yes — dispatches a hosted branch preview, subject to the stated coordination condition. |
| `mbtiongson1/gaia-triage` | Pass | Yes — posts evidence-backed issue findings in the applicable live workflows. |

### Part B — Committed-store test

The change in `tests/test_arbor_committed_store.py` matches the runtime precedence in `src/gaia_cli/arbor.py`: commit refs expect `immutable-ref`; other seeded refs continue to expect `baseline-observed`. It also asserts `applicable is True`, consistent with `tests/test_arbor_identity.py::test_immutable_commit_link_needs_no_observation`.

The requested pytest command completed: **93 passed, 0 failed**.

## Verification Limits

This was a source-and-test review; no external workflows were invoked, and no claim is benchmark-observed.
