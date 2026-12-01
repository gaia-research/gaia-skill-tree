---
title: "Gaia Monthly Closeout Report: 2026-11 (Provisional)"
author: "Gaia Research"
summary: "Monthly closeout reconciliation for 2026-11 covering 483/483 named skills and 318/318 generic nodes with verdict pass-provisional."
label: "Monthly Closeout (Provisional)"
date: 2026-11-28
---

## Abstract

This report records the provisional monthly closeout for `2026-11` at source snapshot `3bc5241b1f0a1f0d53cb43f15c0a5a4a2c8c9dcd` in `read-only` mode. Coverage accounted for 483/483 named skills and 318/318 generic nodes across 78 contributors, 25 suites, and 1048 evidence rows; overall verdict is `pass-provisional`.

## Status & Cutoff

> **PROVISIONAL RUN**: Executed at `2026-11-28T08:31:15Z` before the end-of-month cutoff `2026-12-01T00:00:00Z`. Re-run with `--resume` after cutoff to seal final status.

| Field | Value |
|---|---|
| Month | `2026-11` |
| Mode | `read-only` |
| Window Start (UTC) | `2026-11-01T00:00:00Z` |
| Month End (UTC) | `2026-12-01T00:00:00Z` |
| Cutoff (UTC) | `2026-12-01T00:00:00Z` |
| Run At (UTC) | `2026-11-28T08:31:15Z` |
| Actual Wall-Clock (UTC) | `2026-11-28T08:31:15Z` |
| Clock Override Applied | `False` |
| Cutoff Status | `provisional` |
| Month Profile | `active-changes` |
| Snapshot Verified | `True` |
| Verdict | `pass-provisional` |

## Coverage Denominators & Missing Coverage

| Layer | Reviewed | Missing | Total |
|---|---|---|---|
| Named Skills | 483 | 0 | 483 |
| Generic Nodes | 318 | 0 | 318 |

- Suites: **25** | Contributors: **78** | Evidence Rows: **1048**
- Coverage Complete: `True` | Malformed Evidence: `0` | Duplicate Evidence: `7`

## Audit & Public-Surface Coverage

- 13-Dimension Meta Sweep (`gaia-meta-sweep`): Complete=`True` | Dimensions Run=`13/13` | Receipt=`p2-meta-sweep-13d-canonical-2026-11-27T15:57:00Z (receipts: founder/reports/november-closeout-2026-11/meta/inputs/sweep-13d-canonical.json, founder/reports/november-closeout-2026-11/meta/inputs/phase2-2-independent-verification.json, founder/reports/november-closeout-2026-11/meta/inputs/phase2-2-reconciliation.json)` | Independent Verifications=`107`
- Per-Record Dispositions: `reviewed-no-change`=755, `proposed-change`=46, `blocked`=0, `missing-coverage`=0
- Preview Mode: `live-browser`
- Desktop & Mobile Preview Verification (`gaia-preview`): Verified=`True` | Desktop=`True` | Mobile=`True` | Receipt=`founder/reports/november-closeout-2026-11/meta/rendered-verification.md`
- Preview Limitation: Sampled combined preview d97750c3a (workflow run 46125143443), not a crawl of every route or asset. Four Phase II badge rank differences and a branch-only profile share-card PNG gap remain; preview About redirects differently from production. The calendar cutoff and post-cutoff reconciliation still apply.

### Independent Finding Verifications

- `VER-2026-11-001` (`mattpocock/engineering`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`refuted`, receipt=`iv-2026-11-VER-2026-11-001`
- `VER-2026-11-002` (`mattpocock/productivity`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`refuted`, receipt=`iv-2026-11-VER-2026-11-002`
- `VER-2026-11-003` (`mattpocock/misc`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`refuted`, receipt=`iv-2026-11-VER-2026-11-003`
- `VER-2026-11-004` (`gsd-build/get-shit-done`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`refuted`, receipt=`iv-2026-11-VER-2026-11-004`
- `VER-2026-11-005` (`langgenius/frontend-code-review`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-005`
- `VER-2026-11-006` (`mattpocock/ubiquitous-language`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-006`
- `VER-2026-11-007` (`mattpocock/obsidian-vault`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-007`
- `VER-2026-11-008` (`mattpocock/write-a-skill`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-008`
- `VER-2026-11-009` (`mattpocock/zoom-out`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-009`
- `VER-2026-11-010` (`mattpocock/resolving-merge-conflicts`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-010`
- `VER-2026-11-011` (`mattpocock/edit-article`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-011`
- `VER-2026-11-012` (`majiayu000/edge-model-compression`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-012`
- `VER-2026-11-013` (`mbtiongson1/gaia-wiki-sync`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-013`
- `VER-2026-11-014` (`mbtiongson1/gaia-integrity`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-014`
- `VER-2026-11-015` (`leonxlnx/output-skill`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-015`
- `VER-2026-11-016` (`yonatangross/rag-retrieval`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-016`
- `VER-2026-11-017` (`trailhq/graft`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-017`
- `VER-2026-11-018` (`gooseworks/browser-automation-notte`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-018`
- `VER-2026-11-019` (`huggingface/huggingface-llm-trainer`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-019`
- `VER-2026-11-020` (`garrytan/cso`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-020`
- `VER-2026-11-021` (`garrytan/investigate`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-021`
- `VER-2026-11-022` (`majiayu000/edge-model-compression`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-022`
- `VER-2026-11-023` (`kishorkukreja/inventory-optimization`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-023`
- `VER-2026-11-024` (`jpoutrin/create-plugin`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-024`
- `VER-2026-11-025` (`cis2042/product-design-harness`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-025`
- `VER-2026-11-026` (`yylo-dev/plan-ledger-tasks-yylo`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-026`
- `VER-2026-11-027` (`firecrawl`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-027`
- `VER-2026-11-028` (`postgres-best-practices`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-028`
- `VER-2026-11-029` (`supabase`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-029`
- `VER-2026-11-030` (`react-performance-optimization`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-030`
- `VER-2026-11-031` (`mbtiongson1/gaia-meta-audit`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`refuted`, receipt=`iv-2026-11-VER-2026-11-031`
- `VER-2026-11-032` (`framework-upgrade`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-032`
- `VER-2026-11-033` (`google-deepmind/pymol`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-033`
- `VER-2026-11-034` (`google-deepmind/uniprot-database`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-034`
- `VER-2026-11-035` (`k-dense-ai/rdkit`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-035`
- `VER-2026-11-036` (`k-dense-ai/deepchem`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-036`
- `VER-2026-11-037` (`k-dense-ai/pymc`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-037`
- `VER-2026-11-038` (`k-dense-ai/pytorch-lightning`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-038`
- `VER-2026-11-039` (`k-dense-ai/scanpy`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-039`
- `VER-2026-11-040` (`k-dense-ai/scvi-tools`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-040`
- `VER-2026-11-041` (`k-dense-ai/stable-baselines3`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-041`
- `VER-2026-11-042` (`k-dense-ai/torch-geometric`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-042`
- `VER-2026-11-043` (`browser-use/browser-harness`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-043`
- `VER-2026-11-044` (`firecrawl/firecrawl-skills`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-044`
- `VER-2026-11-045` (`ruvnet/ruflo`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-045`
- `VER-2026-11-046` (`knowledge-graph-build`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-046`
- `VER-2026-11-047` (`pbakaus/impeccable`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-047`
- `VER-2026-11-048` (`code-explain`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-048`
- `VER-2026-11-049` (`few-shot-learning`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-049`
- `VER-2026-11-050` (`fine-tune`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-050`
- `VER-2026-11-051` (`image-caption`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-051`
- `VER-2026-11-052` (`issue-triage`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-052`
- `VER-2026-11-053` (`optical-character-recognition`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-053`
- `VER-2026-11-054` (`sentiment-analysis`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-054`
- `VER-2026-11-055` (`sentiment-analysis`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-055`
- `VER-2026-11-056` (`text-to-speech`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-056`
- `VER-2026-11-057` (`time-series-forecasting`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-057`
- `VER-2026-11-058` (`vision-qa`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-058`
- `VER-2026-11-059` (`mcp-server-creation`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-059`
- `VER-2026-11-060` (`ontology-alignment`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-060`
- `VER-2026-11-061` (`real-time-voice-assistant`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-061`
- `VER-2026-11-062` (`mattpocock/ask-matt`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-062`
- `VER-2026-11-063` (`mattpocock/codebase-design`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-063`
- `VER-2026-11-064` (`mattpocock/diagnosing-bugs`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-064`
- `VER-2026-11-065` (`mattpocock/domain-modeling`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-065`
- `VER-2026-11-066` (`mattpocock/git-guardrails-claude-code`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-066`
- `VER-2026-11-067` (`mattpocock/grilling`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-067`
- `VER-2026-11-068` (`mattpocock/implement`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-068`
- `VER-2026-11-069` (`mattpocock/migrate-to-shoehorn`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-069`
- `VER-2026-11-070` (`mattpocock/resolving-merge-conflicts`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-070`
- `VER-2026-11-071` (`mattpocock/scaffold-exercises`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-071`
- `VER-2026-11-072` (`mattpocock/setup-pre-commit`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-072`
- `VER-2026-11-073` (`mattpocock/tdd`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-073`
- `VER-2026-11-074` (`mattpocock/teach`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-074`
- `VER-2026-11-075` (`mattpocock/writing-for-agents`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-075`
- `VER-2026-11-076` (`obra/brainstorming`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-076`
- `VER-2026-11-077` (`obra/executing-plans`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-077`
- `VER-2026-11-078` (`obra/subagent-driven-development`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-078`
- `VER-2026-11-079` (`obra/systematic-debugging`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-079`
- `VER-2026-11-080` (`obra/using-git-worktrees`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-080`
- `VER-2026-11-081` (`obra/verification-before-completion`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-081`
- `VER-2026-11-082` (`obra/writing-plans`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-082`
- `VER-2026-11-083` (`hikari9/auto-office`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-083`
- `VER-2026-11-084` (`hikari9/office-submit`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-084`
- `VER-2026-11-085` (`majiayu000/edge-model-compression`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-085`
- `VER-2026-11-086` (`yylo-dev/plan-ledger-tasks-yylo`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-086`
- `VER-2026-11-087` (`browser-use/browser-harness`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-087`
- `VER-2026-11-088` (`cis2042/product-design-harness`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-088`
- `VER-2026-11-089` (`emilkowalski/apple-design`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-089`
- `VER-2026-11-090` (`emilkowalski/emil-design-eng`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-090`
- `VER-2026-11-091` (`jpoutrin/create-plugin`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-091`
- `VER-2026-11-092` (`k-dense-ai/deepchem`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-092`
- `VER-2026-11-093` (`k-dense-ai/pymc`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-093`
- `VER-2026-11-094` (`k-dense-ai/pytorch-lightning`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-094`
- `VER-2026-11-095` (`k-dense-ai/qiskit`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-095`
- `VER-2026-11-096` (`k-dense-ai/scanpy`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-096`
- `VER-2026-11-097` (`k-dense-ai/stable-baselines3`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-097`
- `VER-2026-11-098` (`k-dense-ai/torch-geometric`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-098`
- `VER-2026-11-099` (`k-dense-ai/transformers`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-099`
- `VER-2026-11-100` (`kishorkukreja/inventory-optimization`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-100`
- `VER-2026-11-101` (`laravel/upgrade-laravel-v13`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-101`
- `VER-2026-11-102` (`martin-stepanoski/nielsen-heuristics-audit`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-102`
- `VER-2026-11-103` (`mattpocock/tdd`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-103`
- `VER-2026-11-104` (`panniantong/agent-reach`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-104`
- `VER-2026-11-105` (`pexp13/sentiment-analysis`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-105`
- `VER-2026-11-106` (`xquik-dev/hermes-tweet`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-106`
- `VER-2026-11-107` (`zhaoxuya520/reverse-skill`): verifier=`Executor #5 (Phase 2.2 Independent Verification)`, status=`verified`, receipt=`iv-2026-11-VER-2026-11-107`

## Differential Monthly Inventory & Reconciliation

- Baseline Provided: `True` | Reconciliation Complete: `True`
- Baseline Provenance: month=`2026-10`, sourceSha=`525f3c93730a3f726a0cc0d50860ac51e011f8b4`, asOfUtc=`2026-11-01T00:00:00Z`, digest=`0f1d9a3527d8c3461d6f08bd2934767a67582a19428b8c9b20a113cf4075e5c6`
- Generics Added / Removed / Changed: 7 / 0 / 16
- Named Skills Added / Removed / Changed: 11 / 1 / 194
- Rank Changes: 67 | Evidence Deltas: 42
- Reconciled Input Items: 271 (Deduplicated Inputs Dropped: 0)
- Approved Consequences: 0

### Inventory Changes

- Generic Added: `autonomous-pr-delivery`
- Generic Added: `merge-ready-pr-delivery`
- Generic Added: `pr-ci-monitoring`
- Generic Added: `pr-lifecycle-orchestration`
- Generic Added: `pull-request-authoring`
- Generic Added: `reference-guided-visual-iteration`
- Generic Added: `stale-pr-reconciliation`
- Generic Changed: `agent-memory-learning` (fields: `evidence`, `content`)
- Generic Changed: `code-explain` (fields: `evidence`, `content`)
- Generic Changed: `few-shot-learning` (fields: `evidence`, `content`)
- Generic Changed: `fine-tune` (fields: `evidence`, `content`)
- Generic Changed: `image-caption` (fields: `evidence`, `content`)
- Generic Changed: `issue-triage` (fields: `evidence`, `content`)
- Generic Changed: `knowledge-graph-build` (fields: `evidence`, `content`)
- Generic Changed: `mcp-server-creation` (fields: `evidence`, `content`)
- Generic Changed: `ontology-alignment` (fields: `evidence`, `content`)
- Generic Changed: `optical-character-recognition` (fields: `evidence`, `content`)
- Generic Changed: `performance-tuning` (fields: `evidence`, `content`)
- Generic Changed: `real-time-voice-assistant` (fields: `evidence`, `content`)
- Generic Changed: `sentiment-analysis` (fields: `evidence`, `content`)
- Generic Changed: `text-to-speech` (fields: `evidence`, `content`)
- Generic Changed: `time-series-forecasting` (fields: `evidence`, `content`)
- Generic Changed: `vision-qa` (fields: `evidence`, `content`)
- Named Skill Added: `leonxlnx/cook`
- Named Skill Added: `t3dotgg/babysit-pr`
- Named Skill Added: `t3dotgg/council`
- Named Skill Added: `t3dotgg/file-pr`
- Named Skill Added: `t3dotgg/full-send`
- Named Skill Added: `t3dotgg/full-stop`
- Named Skill Added: `t3dotgg/leaving-pr-comments`
- Named Skill Added: `t3dotgg/modernize`
- Named Skill Added: `t3dotgg/sol-loop`
- Named Skill Added: `t3dotgg/takeover`
- Named Skill Added: `t3dotgg/tstack`
- Named Skill Removed: `gaiabot/repo-docs-before-pr`
- Named Skill Changed: `addy-osmani/api-and-interface-design` (fields: `content`)
- Named Skill Changed: `addy-osmani/browser-testing-with-devtools` (fields: `content`)
- Named Skill Changed: `addy-osmani/ci-cd-and-automation` (fields: `content`)
- Named Skill Changed: `addy-osmani/code-review-and-quality` (fields: `level`, `content`)
- Named Skill Changed: `addy-osmani/code-simplification` (fields: `content`)
- Named Skill Changed: `addy-osmani/constraint-driven-development` (fields: `content`)
- Named Skill Changed: `addy-osmani/context-engineering` (fields: `content`)
- Named Skill Changed: `addy-osmani/debugging-and-error-recovery` (fields: `content`)
- Named Skill Changed: `addy-osmani/deprecation-and-migration` (fields: `content`)
- Named Skill Changed: `addy-osmani/documentation-and-adrs` (fields: `content`)
- Named Skill Changed: `addy-osmani/doubt-driven-development` (fields: `content`)
- Named Skill Changed: `addy-osmani/frontend-ui-engineering` (fields: `content`)
- Named Skill Changed: `addy-osmani/git-workflow-and-versioning` (fields: `content`)
- Named Skill Changed: `addy-osmani/idea-refine` (fields: `content`)
- Named Skill Changed: `addy-osmani/incremental-implementation` (fields: `content`)
- Named Skill Changed: `addy-osmani/interview-me` (fields: `content`)
- Named Skill Changed: `addy-osmani/observability-and-instrumentation` (fields: `content`)
- Named Skill Changed: `addy-osmani/performance-optimization` (fields: `level`, `content`)
- Named Skill Changed: `addy-osmani/planning-and-task-breakdown` (fields: `content`)
- Named Skill Changed: `addy-osmani/security-and-hardening` (fields: `content`)
- Named Skill Changed: `addy-osmani/shipping-and-launch` (fields: `level`, `content`)
- Named Skill Changed: `addy-osmani/source-driven-development` (fields: `content`)
- Named Skill Changed: `addy-osmani/spec-driven-development` (fields: `content`)
- Named Skill Changed: `anthropics/creating-financial-models` (fields: `level`, `content`)
- Named Skill Changed: `browser-use/browser-harness` (fields: `level`, `evidence`, `content`)
- Named Skill Changed: `cathrynlavery/diagram-design` (fields: `level`, `content`)
- Named Skill Changed: `emilkowalski/animate` (fields: `level`, `content`)
- Named Skill Changed: `emilkowalski/animate-expo` (fields: `level`, `content`)
- Named Skill Changed: `emilkowalski/animation-performance` (fields: `level`, `content`)
- Named Skill Changed: `emilkowalski/break-ui` (fields: `level`, `content`)
- Named Skill Changed: `emilkowalski/find-animation-opportunities` (fields: `level`, `content`)
- Named Skill Changed: `emilkowalski/improve-animations` (fields: `level`, `content`)
- Named Skill Changed: `emilkowalski/mobile-native` (fields: `level`, `content`)
- Named Skill Changed: `emilkowalski/prototype` (fields: `level`, `content`)
- Named Skill Changed: `emilkowalski/review-animations` (fields: `level`, `content`)
- Named Skill Changed: `emilkowalski/write-swift` (fields: `level`, `content`)
- Named Skill Changed: `firecrawl/firecrawl-build-interact` (fields: `level`, `content`)
- Named Skill Changed: `firecrawl/firecrawl-build-onboarding` (fields: `level`, `content`)
- Named Skill Changed: `firecrawl/firecrawl-build-scrape` (fields: `content`)
- Named Skill Changed: `firecrawl/firecrawl-build-search` (fields: `content`)
- Named Skill Changed: `firecrawl/firecrawl-research-index` (fields: `level`, `content`)
- Named Skill Changed: `firecrawl/firecrawl-skills` (fields: `evidence`, `content`)
- Named Skill Changed: `gaiabot/gaia-triage` (fields: `content`)
- Named Skill Changed: `garrytan/academic-verify` (fields: `content`)
- Named Skill Changed: `garrytan/archive-crawler` (fields: `content`)
- Named Skill Changed: `garrytan/article-enrichment` (fields: `content`)
- Named Skill Changed: `garrytan/ask-user` (fields: `content`)
- Named Skill Changed: `garrytan/benchmark` (fields: `level`, `content`)
- Named Skill Changed: `garrytan/blog-ingest` (fields: `content`)
- Named Skill Changed: `garrytan/book-mirror` (fields: `content`)
- Named Skill Changed: `garrytan/brain-ingest-gate` (fields: `content`)
- Named Skill Changed: `garrytan/brain-link-discipline` (fields: `content`)
- Named Skill Changed: `garrytan/brain-ops` (fields: `level`, `content`)
- Named Skill Changed: `garrytan/brain-pdf` (fields: `content`)
- Named Skill Changed: `garrytan/brain-taxonomist` (fields: `content`)
- Named Skill Changed: `garrytan/briefing` (fields: `content`)
- Named Skill Changed: `garrytan/bulk-ingestion` (fields: `content`)
- Named Skill Changed: `garrytan/canary` (fields: `level`, `content`)
- Named Skill Changed: `garrytan/capture` (fields: `level`, `content`)
- Named Skill Changed: `garrytan/chat-connectors` (fields: `content`)
- Named Skill Changed: `garrytan/citation-fixer` (fields: `content`)
- Named Skill Changed: `garrytan/citation-graph-ingest` (fields: `content`)
- Named Skill Changed: `garrytan/cold-start` (fields: `content`)
- Named Skill Changed: `garrytan/company-brainify` (fields: `content`)
- Named Skill Changed: `garrytan/concept-synthesis` (fields: `level`, `content`)
- Named Skill Changed: `garrytan/context-audit` (fields: `content`)
- Named Skill Changed: `garrytan/conversation-archive` (fields: `content`)
- Named Skill Changed: `garrytan/correction-pipeline` (fields: `content`)
- Named Skill Changed: `garrytan/cron-scheduler` (fields: `content`)
- Named Skill Changed: `garrytan/cross-modal-review` (fields: `content`)
- Named Skill Changed: `garrytan/cso` (fields: `level`, `content`)
- Named Skill Changed: `garrytan/daily-task-manager` (fields: `content`)
- Named Skill Changed: `garrytan/daily-task-prep` (fields: `content`)
- Named Skill Changed: `garrytan/data-loss-gate` (fields: `content`)
- Named Skill Changed: `garrytan/data-research` (fields: `content`)
- Named Skill Changed: `garrytan/db-repair` (fields: `level`, `content`)
- Named Skill Changed: `garrytan/design-consultation` (fields: `level`, `content`)
- Named Skill Changed: `garrytan/design-html` (fields: `level`, `content`)
- Named Skill Changed: `garrytan/design-shotgun` (fields: `level`, `content`)
- Named Skill Changed: `garrytan/document-generate` (fields: `level`, `content`)
- Named Skill Changed: `garrytan/draft-in-voice` (fields: `content`)
- Named Skill Changed: `garrytan/eiirp` (fields: `content`)
- Named Skill Changed: `garrytan/enrich` (fields: `content`)
- Named Skill Changed: `garrytan/fact-check` (fields: `content`)
- Named Skill Changed: `garrytan/frontmatter-guard` (fields: `content`)
- Named Skill Changed: `garrytan/functional-area-resolver` (fields: `content`)
- Named Skill Changed: `garrytan/gbrain-upgrade` (fields: `content`)
- Named Skill Changed: `garrytan/google-loops` (fields: `content`)
- Named Skill Changed: `garrytan/idea-ingest` (fields: `content`)
- Named Skill Changed: `garrytan/idea-lineage` (fields: `content`)
- Named Skill Changed: `garrytan/ingest` (fields: `content`)
- Named Skill Changed: `garrytan/investigate` (fields: `content`)
- Named Skill Changed: `garrytan/land-and-deploy` (fields: `level`, `content`)
- Named Skill Changed: `garrytan/mcp-access` (fields: `content`)
- Named Skill Changed: `garrytan/measure-before-you-fix` (fields: `content`)
- Named Skill Changed: `garrytan/media-ingest` (fields: `content`)
- Named Skill Changed: `garrytan/meeting-ingestion` (fields: `content`)
- Named Skill Changed: `garrytan/minion-orchestrator` (fields: `content`)
- Named Skill Changed: `garrytan/perplexity-research` (fields: `content`)
- Named Skill Changed: `garrytan/plan-ceo-review` (fields: `level`, `content`)
- Named Skill Changed: `garrytan/plan-design-review` (fields: `level`, `content`)
- Named Skill Changed: `garrytan/plan-devex-review` (fields: `level`, `content`)
- Named Skill Changed: `garrytan/postgres-adopt` (fields: `level`, `content`)
- Named Skill Changed: `garrytan/publish` (fields: `content`)
- Named Skill Changed: `garrytan/qa` (fields: `level`, `content`)
- Named Skill Changed: `garrytan/query` (fields: `content`)
- Named Skill Changed: `garrytan/remote-mcp` (fields: `content`)
- Named Skill Changed: `garrytan/repo-architecture` (fields: `content`)
- Named Skill Changed: `garrytan/reports` (fields: `content`)
- Named Skill Changed: `garrytan/research-compendium` (fields: `content`)
- Named Skill Changed: `garrytan/resolve-before-asking` (fields: `content`)
- Named Skill Changed: `garrytan/review` (fields: `level`, `content`)
- Named Skill Changed: `garrytan/schema-author` (fields: `content`)
- Named Skill Changed: `garrytan/schema-unify` (fields: `content`)
- Named Skill Changed: `garrytan/ship` (fields: `level`, `content`)
- Named Skill Changed: `garrytan/signal-detector` (fields: `content`)
- Named Skill Changed: `garrytan/skill-autobench` (fields: `content`)
- Named Skill Changed: `garrytan/skill-creator` (fields: `content`)
- Named Skill Changed: `garrytan/skill-optimizer` (fields: `content`)
- Named Skill Changed: `garrytan/skillify` (fields: `level`, `content`)
- Named Skill Changed: `garrytan/skillpack-harvest` (fields: `content`)
- Named Skill Changed: `garrytan/smoke-test` (fields: `content`)
- Named Skill Changed: `garrytan/soul-audit` (fields: `content`)
- Named Skill Changed: `garrytan/strategic-reading` (fields: `content`)
- Named Skill Changed: `garrytan/testing` (fields: `content`)
- Named Skill Changed: `garrytan/two-tier-extraction` (fields: `content`)
- Named Skill Changed: `garrytan/voice-note-ingest` (fields: `content`)
- Named Skill Changed: `garrytan/webhook-transforms` (fields: `content`)
- Named Skill Changed: `google-deepmind/workflow-skill-creator` (fields: `level`, `content`)
- Named Skill Changed: `gsd-build/gsd-discuss-phase` (fields: `level`, `content`)
- Named Skill Changed: `gsd-build/gsd-execute-phase` (fields: `level`, `content`)
- Named Skill Changed: `gsd-build/gsd-plan-phase` (fields: `level`, `content`)
- Named Skill Changed: `gsd-build/gsd-ship` (fields: `level`, `content`)
- Named Skill Changed: `gsd-build/gsd-verify-work` (fields: `content`)
- Named Skill Changed: `heygen-com/figma` (fields: `level`, `content`)
- Named Skill Changed: `heygen-com/hyperframes-cli` (fields: `level`, `content`)
- Named Skill Changed: `heygen-com/hyperframes-registry` (fields: `level`, `content`)
- Named Skill Changed: `heygen-com/media-use` (fields: `level`, `content`)
- Named Skill Changed: `heygen-com/remotion-to-hyperframes` (fields: `level`, `content`)
- Named Skill Changed: `heygen-com/slideshow` (fields: `level`, `content`)
- Named Skill Changed: `langgenius/backend-code-review` (fields: `content`)
- Named Skill Changed: `langgenius/e2e-cucumber-playwright` (fields: `content`)
- Named Skill Changed: `langgenius/frontend-code-review` (fields: `content`)
- Named Skill Changed: `langgenius/frontend-testing` (fields: `content`)
- Named Skill Changed: `leonxlnx/brandkit` (fields: `level`, `content`)
- Named Skill Changed: `leonxlnx/brutalist-skill` (fields: `level`, `content`)
- Named Skill Changed: `leonxlnx/gpt-tasteskill` (fields: `level`, `content`)
- Named Skill Changed: `leonxlnx/image-to-code-skill` (fields: `level`, `content`)
- Named Skill Changed: `leonxlnx/imagegen-frontend-mobile` (fields: `level`, `content`)
- Named Skill Changed: `leonxlnx/imagegen-frontend-web` (fields: `level`, `content`)
- Named Skill Changed: `leonxlnx/minimalist-skill` (fields: `level`, `content`)
- Named Skill Changed: `leonxlnx/output-skill` (fields: `evidence`, `content`)
- Named Skill Changed: `leonxlnx/redesign-skill` (fields: `level`, `content`)
- Named Skill Changed: `leonxlnx/soft-skill` (fields: `level`, `content`)
- Named Skill Changed: `leonxlnx/stitch-skill` (fields: `level`, `content`)
- Named Skill Changed: `martin-stepanoski/nielsen-heuristics-audit` (fields: `level`, `content`)
- Named Skill Changed: `mattpocock/ask-matt` (fields: `evidence`, `content`)
- Named Skill Changed: `mattpocock/codebase-design` (fields: `evidence`, `content`)
- Named Skill Changed: `mattpocock/diagnosing-bugs` (fields: `evidence`, `content`)
- Named Skill Changed: `mattpocock/domain-modeling` (fields: `evidence`, `content`)
- Named Skill Changed: `mattpocock/engineering` (fields: `content`)
- Named Skill Changed: `mattpocock/git-guardrails-claude-code` (fields: `evidence`, `content`)
- Named Skill Changed: `mattpocock/grilling` (fields: `evidence`, `content`)
- Named Skill Changed: `mattpocock/implement` (fields: `evidence`, `content`)
- Named Skill Changed: `mattpocock/migrate-to-shoehorn` (fields: `evidence`, `content`)
- Named Skill Changed: `mattpocock/productivity` (fields: `content`)
- Named Skill Changed: `mattpocock/resolving-merge-conflicts` (fields: `evidence`, `content`)
- Named Skill Changed: `mattpocock/scaffold-exercises` (fields: `evidence`, `content`)
- Named Skill Changed: `mattpocock/setup-pre-commit` (fields: `evidence`, `content`)
- Named Skill Changed: `mattpocock/tdd` (fields: `level`, `evidence`, `content`)
- Named Skill Changed: `mattpocock/teach` (fields: `evidence`, `content`)
- Named Skill Changed: `mattpocock/to-tickets` (fields: `content`)
- Named Skill Changed: `mattpocock/writing-for-agents` (fields: `evidence`, `content`)
- Named Skill Changed: `obra/brainstorming` (fields: `evidence`, `content`)
- Named Skill Changed: `obra/dispatching-parallel-agents` (fields: `level`, `content`)
- Named Skill Changed: `obra/executing-plans` (fields: `evidence`, `content`)
- Named Skill Changed: `obra/subagent-driven-development` (fields: `evidence`, `content`)
- Named Skill Changed: `obra/systematic-debugging` (fields: `evidence`, `content`)
- Named Skill Changed: `obra/test-driven-development` (fields: `level`, `content`)
- Named Skill Changed: `obra/using-git-worktrees` (fields: `evidence`, `content`)
- Named Skill Changed: `obra/verification-before-completion` (fields: `evidence`, `content`)
- Named Skill Changed: `obra/writing-plans` (fields: `evidence`, `content`)
- Named Skill Changed: `obra/writing-skills` (fields: `content`)
- Named Skill Changed: `panniantong/agent-reach` (fields: `level`, `content`)
- Named Skill Changed: `pbakaus/impeccable` (fields: `evidence`, `content`)
- Named Skill Changed: `ruvnet/agentdb` (fields: `content`)
- Named Skill Changed: `ruvnet/hive-mind` (fields: `content`)
- Named Skill Changed: `ruvnet/ruflo` (fields: `evidence`, `content`)
- Named Skill Changed: `sickn33/ai-dev-jobs-mcp` (fields: `content`)
- Named Skill Changed: `sickn33/mcp-builder` (fields: `content`)
- Named Skill Changed: `sickn33/n8n-mcp-tools-expert` (fields: `content`)
- Named Skill Changed: `theqtcompanyrnd/qt-qml-review` (fields: `level`, `content`)
- Named Skill Changed: `yonatangross/rag-retrieval` (fields: `content`)
- Named Skill Changed: `zhaoxuya520/reverse-skill` (fields: `level`, `content`)
- Rank Change: `addy-osmani/code-review-and-quality`: `3★` -> `2★`
- Rank Change: `addy-osmani/performance-optimization`: `3★` -> `2★`
- Rank Change: `addy-osmani/shipping-and-launch`: `3★` -> `2★`
- Rank Change: `anthropics/creating-financial-models`: `2★` -> `4★`
- Rank Change: `browser-use/browser-harness`: `3★` -> `4★`
- Rank Change: `cathrynlavery/diagram-design`: `2★` -> `4★`
- Rank Change: `emilkowalski/animate`: `2★` -> `4★`
- Rank Change: `emilkowalski/animate-expo`: `2★` -> `4★`
- Rank Change: `emilkowalski/animation-performance`: `2★` -> `4★`
- Rank Change: `emilkowalski/break-ui`: `2★` -> `4★`
- Rank Change: `emilkowalski/find-animation-opportunities`: `2★` -> `4★`
- Rank Change: `emilkowalski/improve-animations`: `2★` -> `4★`
- Rank Change: `emilkowalski/mobile-native`: `2★` -> `4★`
- Rank Change: `emilkowalski/prototype`: `2★` -> `4★`
- Rank Change: `emilkowalski/review-animations`: `2★` -> `4★`
- Rank Change: `emilkowalski/write-swift`: `2★` -> `4★`
- Rank Change: `firecrawl/firecrawl-build-interact`: `3★` -> `2★`
- Rank Change: `firecrawl/firecrawl-build-onboarding`: `3★` -> `2★`
- Rank Change: `firecrawl/firecrawl-research-index`: `3★` -> `2★`
- Rank Change: `garrytan/benchmark`: `3★` -> `2★`
- Rank Change: `garrytan/brain-ops`: `3★` -> `2★`
- Rank Change: `garrytan/canary`: `3★` -> `2★`
- Rank Change: `garrytan/capture`: `3★` -> `2★`
- Rank Change: `garrytan/concept-synthesis`: `3★` -> `2★`
- Rank Change: `garrytan/cso`: `3★` -> `2★`
- Rank Change: `garrytan/db-repair`: `2★` -> `3★`
- Rank Change: `garrytan/design-consultation`: `3★` -> `2★`
- Rank Change: `garrytan/design-html`: `3★` -> `2★`
- Rank Change: `garrytan/design-shotgun`: `3★` -> `2★`
- Rank Change: `garrytan/document-generate`: `3★` -> `2★`
- Rank Change: `garrytan/land-and-deploy`: `3★` -> `2★`
- Rank Change: `garrytan/plan-ceo-review`: `3★` -> `2★`
- Rank Change: `garrytan/plan-design-review`: `3★` -> `2★`
- Rank Change: `garrytan/plan-devex-review`: `3★` -> `2★`
- Rank Change: `garrytan/postgres-adopt`: `2★` -> `3★`
- Rank Change: `garrytan/qa`: `3★` -> `2★`
- Rank Change: `garrytan/review`: `3★` -> `2★`
- Rank Change: `garrytan/ship`: `3★` -> `2★`
- Rank Change: `garrytan/skillify`: `3★` -> `2★`
- Rank Change: `google-deepmind/workflow-skill-creator`: `4★` -> `3★`
- Rank Change: `gsd-build/gsd-discuss-phase`: `3★` -> `2★`
- Rank Change: `gsd-build/gsd-execute-phase`: `3★` -> `2★`
- Rank Change: `gsd-build/gsd-plan-phase`: `3★` -> `2★`
- Rank Change: `gsd-build/gsd-ship`: `3★` -> `2★`
- Rank Change: `heygen-com/figma`: `3★` -> `2★`
- Rank Change: `heygen-com/hyperframes-cli`: `3★` -> `2★`
- Rank Change: `heygen-com/hyperframes-registry`: `3★` -> `2★`
- Rank Change: `heygen-com/media-use`: `3★` -> `2★`
- Rank Change: `heygen-com/remotion-to-hyperframes`: `3★` -> `2★`
- Rank Change: `heygen-com/slideshow`: `3★` -> `2★`
- Rank Change: `leonxlnx/brandkit`: `3★` -> `2★`
- Rank Change: `leonxlnx/brutalist-skill`: `3★` -> `2★`
- Rank Change: `leonxlnx/gpt-tasteskill`: `3★` -> `2★`
- Rank Change: `leonxlnx/image-to-code-skill`: `3★` -> `2★`
- Rank Change: `leonxlnx/imagegen-frontend-mobile`: `3★` -> `2★`
- Rank Change: `leonxlnx/imagegen-frontend-web`: `3★` -> `2★`
- Rank Change: `leonxlnx/minimalist-skill`: `3★` -> `2★`
- Rank Change: `leonxlnx/redesign-skill`: `3★` -> `2★`
- Rank Change: `leonxlnx/soft-skill`: `3★` -> `2★`
- Rank Change: `leonxlnx/stitch-skill`: `3★` -> `2★`
- Rank Change: `martin-stepanoski/nielsen-heuristics-audit`: `1★` -> `2★`
- Rank Change: `mattpocock/tdd`: `2★` -> `3★`
- Rank Change: `obra/dispatching-parallel-agents`: `3★` -> `2★`
- Rank Change: `obra/test-driven-development`: `2★` -> `3★`
- Rank Change: `panniantong/agent-reach`: `3★` -> `4★`
- Rank Change: `theqtcompanyrnd/qt-qml-review`: `2★` -> `3★`
- Rank Change: `zhaoxuya520/reverse-skill`: `2★` -> `4★`
- Evidence Delta (`generic:agent-memory-learning`): count `2` -> `0`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`generic:code-explain`): count `2` -> `2`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`generic:few-shot-learning`): count `1` -> `1`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`generic:fine-tune`): count `3` -> `3`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`generic:image-caption`): count `1` -> `1`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`generic:issue-triage`): count `2` -> `2`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`generic:knowledge-graph-build`): count `3` -> `3`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`generic:mcp-server-creation`): count `3` -> `3`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`generic:ontology-alignment`): count `3` -> `3`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`generic:optical-character-recognition`): count `2` -> `2`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`generic:performance-tuning`): count `1` -> `0`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`generic:real-time-voice-assistant`): count `3` -> `3`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`generic:sentiment-analysis`): count `9` -> `9`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`generic:text-to-speech`): count `1` -> `1`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`generic:time-series-forecasting`): count `3` -> `3`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`generic:vision-qa`): count `2` -> `2`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:browser-use/browser-harness`): count `5` -> `4`, addedUrls=[none], removedUrls=[`https://browser-use.com/posts/online-mind2web-benchmark`]
- Evidence Delta (`named:firecrawl/firecrawl-skills`): count `3` -> `2`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:leonxlnx/output-skill`): count `1` -> `2`, addedUrls=[`https://github.com/leonxlnx/taste-skill/blob/main/skills/output-skill/SKILL.md`], removedUrls=[none]
- Evidence Delta (`named:mattpocock/ask-matt`): count `6` -> `5`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:mattpocock/codebase-design`): count `4` -> `3`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:mattpocock/diagnosing-bugs`): count `4` -> `3`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:mattpocock/domain-modeling`): count `4` -> `3`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:mattpocock/git-guardrails-claude-code`): count `4` -> `3`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:mattpocock/grilling`): count `4` -> `3`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:mattpocock/implement`): count `4` -> `3`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:mattpocock/migrate-to-shoehorn`): count `4` -> `3`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:mattpocock/resolving-merge-conflicts`): count `4` -> `3`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:mattpocock/scaffold-exercises`): count `4` -> `3`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:mattpocock/setup-pre-commit`): count `4` -> `3`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:mattpocock/tdd`): count `4` -> `3`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:mattpocock/teach`): count `4` -> `3`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:mattpocock/writing-for-agents`): count `4` -> `3`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:obra/brainstorming`): count `6` -> `5`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:obra/executing-plans`): count `5` -> `4`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:obra/subagent-driven-development`): count `8` -> `7`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:obra/systematic-debugging`): count `4` -> `3`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:obra/using-git-worktrees`): count `7` -> `6`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:obra/verification-before-completion`): count `5` -> `4`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:obra/writing-plans`): count `8` -> `7`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:pbakaus/impeccable`): count `3` -> `3`, addedUrls=[none], removedUrls=[none]
- Evidence Delta (`named:ruvnet/ruflo`): count `5` -> `4`, addedUrls=[none], removedUrls=[none]

### Reconciled Monthly Items

- `upstream-backlog-2026-11` (`upstream-update`) | stage=`observation` | disposition=`none` | notes=Upstream backlog watcher P2 hosted census (run 44914824283) stopped fail-closed as unknown-incomplete (13 observed, 1 collection-unknown for GBrain, 24 invalid-raw-url repo-root links, 0 writes).
- `gbrain` (`challenger-lead`) | stage=`candidate-lead` | disposition=`contested-no-penalty` | notes=upstream-shift-hold: records-and-version-sync-only (founder/steward/decisions/issue-question-q-bfd37238.json)
- `addy-osmani` (`challenger-lead`) | stage=`candidate-lead` | disposition=`contested-no-penalty` | notes=upstream-shift-hold: records-and-version-sync-migration-deferred (founder/steward/decisions/issue-question-q-2568173e.json)
- `mattpocock/engineering` (`meta-finding`) | findingId=`VER-2026-11-001` | stage=`observation` | disposition=`none` | notes=Suite capstone has 14 component links: 12 concrete SKILL.md blob links and 2 directory links with SKILL.md blobs in evidence[0].source. Verify the case-specific suite exemption under META.md §2.4; absence of an own link alone does not authorize rank action.
- `mattpocock/productivity` (`meta-finding`) | findingId=`VER-2026-11-002` | stage=`observation` | disposition=`none` | notes=[star-bar][P1] Refuted as a Star Bar violation: mattpocock/productivity is a suite capstone with 6 suiteComponents, 100% of which carry concrete blob/ links.github URLs (blob_ok=True). Per META.md §2.4 and CLAUDE.md §Curation Guidelines, suites with linked components are exempt from individual links.github; scripts/run_meta_sweep.py line 268 failed to exempt is_suite_capstone on empty gh.
- `mattpocock/misc` (`meta-finding`) | findingId=`VER-2026-11-003` | stage=`observation` | disposition=`none` | notes=[star-bar][P1] Refuted as a Star Bar violation: mattpocock/misc is a suite capstone with 4 suiteComponents, 100% of which carry concrete blob/ links.github URLs (blob_ok=True). Per META.md §2.4 and CLAUDE.md §Curation Guidelines, suites with linked components are exempt from individual links.github; scripts/run_meta_sweep.py line 268 failed to exempt is_suite_capstone on empty gh.
- `gsd-build/get-shit-done` (`meta-finding`) | findingId=`VER-2026-11-004` | stage=`observation` | disposition=`none` | notes=[star-bar][P1] Refuted as a Star Bar violation: gsd-build/get-shit-done is a suite capstone with 5 suiteComponents, 100% of which carry concrete blob/ links.github URLs (blob_ok=True). Per META.md §2.4 and CLAUDE.md §Curation Guidelines, suites with linked components are exempt from individual links.github; scripts/run_meta_sweep.py line 268 failed to exempt is_suite_capstone on empty gh. Secondary observation: empty links.github causes upstream watcher skip until upstream.repo fallback (PLAN.md §A).
- `langgenius/frontend-code-review` (`meta-finding`) | findingId=`VER-2026-11-005` | stage=`verified-finding` | disposition=`none` | notes=[liveness][P1] Confirmed HTTP 404 on main and verified via GitHub tree API that langgenius/dify@main no longer contains .agents/skills/frontend-code-review/SKILL.md (remaining .agents/skills are backend-code-review, e2e-cucumber-playwright, frontend-testing, how-to-write-component). PR #2524 (ab18be4d4) cleared custody (TM stamp only); HTTP 404 remains held in HOLD-048.
- `mattpocock/ubiquitous-language` (`meta-finding`) | findingId=`VER-2026-11-006` | stage=`observation` | disposition=`none` | notes=[liveness][P1] Upheld as historical liveness observation only: https://github.com/mattpocock/skills/blob/main/skills/deprecated/ubiquitous-language/SKILL.md returns HTTP 404, but mattpocock/ubiquitous-language is FROZEN (frozen=True via gaia_cli.frozen.frozenIds). Per Yggdrasil IV and frozen.py, frozen skills keep their links, evidence, TM, and stars untouched.
- `mattpocock/obsidian-vault` (`meta-finding`) | findingId=`VER-2026-11-007` | stage=`observation` | disposition=`none` | notes=[liveness][P1] Upheld as historical liveness observation only: https://github.com/mattpocock/skills/blob/main/skills/personal/obsidian-vault returns HTTP 404, but mattpocock/obsidian-vault is FROZEN (frozen=True via gaia_cli.frozen.frozenIds). Per Yggdrasil IV and frozen.py, frozen skills keep their links, evidence, TM, and stars untouched.
- `mattpocock/write-a-skill` (`meta-finding`) | findingId=`VER-2026-11-008` | stage=`observation` | disposition=`none` | notes=[liveness][P1] Upheld as historical liveness observation only: https://github.com/mattpocock/skills/blob/main/skills/productivity/write-a-skill/SKILL.md returns HTTP 404, but mattpocock/write-a-skill is FROZEN (frozen=True via gaia_cli.frozen.frozenIds). Per Yggdrasil IV and frozen.py, frozen skills keep their links, evidence, TM, and stars untouched.
- `mattpocock/zoom-out` (`meta-finding`) | findingId=`VER-2026-11-009` | stage=`observation` | disposition=`none` | notes=[liveness][P1] Upheld as historical liveness observation only: https://github.com/mattpocock/skills/blob/main/skills/engineering/zoom-out/SKILL.md returns HTTP 404, but mattpocock/zoom-out is FROZEN (frozen=True via gaia_cli.frozen.frozenIds). Per Yggdrasil IV and frozen.py, frozen skills keep their links, evidence, TM, and stars untouched.
- `mattpocock/resolving-merge-conflicts` (`meta-finding`) | findingId=`VER-2026-11-010` | stage=`verified-finding` | disposition=`none` | notes=[liveness][P1] Confirmed HTTP 404 on main; upstream mattpocock/skills@main tree shows skills/engineering/resolving-merge-conflicts/SKILL.md was moved/converted to docs/engineering/resolving-merge-conflicts.md. Requires Class C / Steward structural freeze-vs-repoint decision (no auto-demotion per Yggdrasil IV).
- `mattpocock/edit-article` (`meta-finding`) | findingId=`VER-2026-11-011` | stage=`observation` | disposition=`none` | notes=[liveness][P1] Upheld as historical liveness observation only: https://github.com/mattpocock/skills/blob/main/skills/personal/edit-article/SKILL.md returns HTTP 404, but mattpocock/edit-article is FROZEN (frozen=True via gaia_cli.frozen.frozenIds). Per Yggdrasil IV and frozen.py, frozen skills keep their links, evidence, TM, and stars untouched.
- `majiayu000/edge-model-compression` (`meta-finding`) | findingId=`VER-2026-11-012` | stage=`verified-finding` | disposition=`none` | notes=[liveness][P1] Confirmed HTTP 404 on ai-ml/edge-model-compression/SKILL.md in majiayu000/claude-skill-registry-data@main. Skill also sits at TM 0.00 (ungraded, stored 2★). Requires Class C / Steward freeze-or-relink verification; no auto-demotion.
- `mbtiongson1/gaia-wiki-sync` (`meta-finding`) | findingId=`VER-2026-11-013` | stage=`verified-finding` | disposition=`none` | notes=[liveness][P1] Confirmed HTTP 404: .agents/skills/gaia-wiki-sync/SKILL.md was deprecated in #945 and deleted in commit b91e933ba (2026-07-12). Local 1★ skill; candidate for gaia dev freeze.
- `mbtiongson1/gaia-integrity` (`meta-finding`) | findingId=`VER-2026-11-014` | stage=`verified-finding` | disposition=`none` | notes=[liveness][P1] Confirmed HTTP 404: .agents/skills/gaia-integrity/SKILL.md was deleted in commit b91e933ba (2026-07-12). Local 1★ skill; candidate for gaia dev freeze.
- `leonxlnx/output-skill` (`meta-finding`) | findingId=`VER-2026-11-015` | stage=`observation` | disposition=`none` | notes=[liveness][P1] Upheld as historical liveness observation only: https://github.com/leonxlnx/taste-skill/blob/main/skills/output-skill/SKILL.md returns HTTP 404, but leonxlnx/output-skill is FROZEN (frozen=True via gaia_cli.frozen.frozenIds). Per Yggdrasil IV and frozen.py, frozen skills keep their links, evidence, TM, and stars untouched.
- `yonatangross/rag-retrieval` (`meta-finding`) | findingId=`VER-2026-11-016` | stage=`published-change` | disposition=`none` | notes=[liveness][P1] Confirmed HTTP 404 at old path plugins/ork/skills/rag-retrieval/SKILL.md, and verified moved upstream path at https://github.com/yonatangross/orchestkit/blob/main/plugins/ork-extras/skills/rag-retrieval/SKILL.md in yonatangross/orchestkit@main. Apply-eligible links.github repoint on 1★ awakened record (zero TM/level/grade change). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `trailhq/graft` (`meta-finding`) | findingId=`VER-2026-11-017` | stage=`verified-finding` | disposition=`none` | notes=[liveness][P1] Confirmed HTTP 404 at trailhq/Graft/blob/main/.claude/skills/graft/SKILL.md: upstream repo renamed/redirected to trailhq/Trail-Code and .claude/skills/graft/SKILL.md is absent on main (only test/fixtures/skills/graft/SKILL.md exists). 4★ Star Bar link requires human-gated relink-vs-freeze decision.
- `gooseworks/browser-automation-notte` (`meta-finding`) | findingId=`VER-2026-11-018` | stage=`verified-finding` | disposition=`none` | notes=[liveness][P1] Confirmed HTTP 404: gooseworks-ai/goose-skills@main tree (truncated=False, 185 SKILL.md files) has zero matches for 'browser' or 'notte'. 1★ awakened skill; candidate for freeze or intake rejection.
- `huggingface/huggingface-llm-trainer` (`meta-finding`) | findingId=`VER-2026-11-019` | stage=`verified-finding` | disposition=`none` | notes=[liveness][P1] Confirmed HTTP 404: huggingface/skills@main tree (truncated=False, 20 SKILL.md files) no longer contains skills/huggingface-llm-trainer/SKILL.md (now has huggingface-vision-trainer and train-sentence-transformers). 1★ named skill; candidate for freeze.
- `garrytan/cso` (`meta-finding`) | findingId=`VER-2026-11-020` | stage=`verified-finding` | disposition=`none` | notes=[liveness][P1] Confirmed HTTP 404 on blob/main/cso/SKILL.md (removed on garrytan/gstack@main), HOWEVER cso/SKILL.md exists live at synced release tag v1.91.318.0 (https://github.com/garrytan/gstack/blob/v1.91.318.0/cso/SKILL.md). Held for upstream sync / #2276 freeze-vs-tag-pin decision.
- `garrytan/investigate` (`meta-finding`) | findingId=`VER-2026-11-021` | stage=`observation` | disposition=`none` | notes=[liveness][P1] Upheld as historical liveness observation only: https://github.com/garrytan/gstack/blob/main/investigate/SKILL.md returns HTTP 404, but garrytan/investigate is FROZEN (frozen=True via gaia_cli.frozen.frozenIds). Per Yggdrasil IV and frozen.py, frozen skills keep their links, evidence, TM, and stars untouched.
- `majiayu000/edge-model-compression` (`meta-finding`) | findingId=`VER-2026-11-022` | stage=`verified-finding` | disposition=`none` | notes=[unbacked-star][P1] Upheld: stored level 2★ exceeds computed Trust Grade 'ungraded' ceiling (1★, TM 0.00 < 20.0 Grade C floor). Generic inherited pool adds 0.0 TM. Published index already clamps display to 1★. Steward sensor classifies as trust_evidence_gap (#2201). Demotion to 1★ requires Founder Class C approval (Yggdrasil IV / P2-META §3).
- `kishorkukreja/inventory-optimization` (`meta-finding`) | findingId=`VER-2026-11-023` | stage=`verified-finding` | disposition=`none` | notes=[unbacked-star][P1] Upheld: stored level 2★ exceeds computed Trust Grade 'ungraded' ceiling (1★, TM 13.31 < 20.0 Grade C floor). Generic inherited pool adds 0.0 TM. Published index already clamps display to 1★. Steward sensor classifies as trust_calibration_drift (ceiling-exceeded). Demotion to 1★ requires Founder Class C approval (Yggdrasil IV / P2-META §3).
- `jpoutrin/create-plugin` (`meta-finding`) | findingId=`VER-2026-11-024` | stage=`verified-finding` | disposition=`none` | notes=[unbacked-star][P1] Upheld: stored level 2★ exceeds computed Trust Grade 'ungraded' ceiling (1★, TM 7.14 < 20.0 Grade C floor). Generic inherited pool adds 0.0 TM. Published index already clamps display to 1★. Steward sensor classifies as trust_calibration_drift (ceiling-exceeded). Demotion to 1★ requires Founder Class C approval (Yggdrasil IV / P2-META §3).
- `cis2042/product-design-harness` (`meta-finding`) | findingId=`VER-2026-11-025` | stage=`verified-finding` | disposition=`none` | notes=[unbacked-star][P1] Upheld: stored level 2★ exceeds computed Trust Grade 'ungraded' ceiling (1★, TM 9.76 < 20.0 Grade C floor). Generic inherited pool adds 0.0 TM. Published index already clamps display to 1★. Steward sensor classifies as trust_calibration_drift (ceiling-exceeded). Demotion to 1★ requires Founder Class C approval (Yggdrasil IV / P2-META §3).
- `yylo-dev/plan-ledger-tasks-yylo` (`meta-finding`) | findingId=`VER-2026-11-026` | stage=`verified-finding` | disposition=`none` | notes=[unbacked-star][P1] Upheld: stored level 2★ exceeds computed Trust Grade 'ungraded' ceiling (1★, TM 0.00 < 20.0 Grade C floor). Generic inherited pool adds 0.0 TM. Published index already clamps display to 1★. Steward sensor classifies as trust_evidence_gap (#2201). Demotion to 1★ requires Founder Class C approval (Yggdrasil IV / P2-META §3).
- `firecrawl` (`meta-finding`) | findingId=`VER-2026-11-027` | stage=`verified-finding` | disposition=`none` | notes=[brand-coupled][P2] Verified token 'firecrawl' in generic; 1 named child. Compare alternatives in HOLD-038 under META.md §1.2 and GOVERNANCE.md §2/L4; no taxonomy action authorized.
- `postgres-best-practices` (`meta-finding`) | findingId=`VER-2026-11-028` | stage=`verified-finding` | disposition=`none` | notes=[brand-coupled][P2] Verified token 'postgres' in generic; 3 named children. Compare alternatives in HOLD-039 under META.md §1.2 and GOVERNANCE.md §2/L4; no taxonomy action authorized.
- `supabase` (`meta-finding`) | findingId=`VER-2026-11-029` | stage=`verified-finding` | disposition=`none` | notes=[brand-coupled][P2] Verified token 'supabase' in generic; 1 named child. Compare alternatives in HOLD-040 under META.md §1.2 and GOVERNANCE.md §2/L4; no taxonomy action authorized.
- `react-performance-optimization` (`meta-finding`) | findingId=`VER-2026-11-030` | stage=`verified-finding` | disposition=`none` | notes=[brand-coupled][P2] Verified token 'react' in generic; 1 named child. Compare alternatives in HOLD-041 under META.md §1.2 and GOVERNANCE.md §2/L4; no taxonomy action authorized.
- `mbtiongson1/gaia-meta-audit` (`meta-finding`) | findingId=`VER-2026-11-031` | stage=`observation` | disposition=`none` | notes=[testuser-timelines][P2] Refuted (false positive): 'testuser' appears in_fm=False, in_body=True. Verified on disk in registry/named/mbtiongson1/gaia-meta-audit.md: zero occurrences in YAML frontmatter (timeline, evaluator, contributor). The sole match is line 99 in the Markdown documentation body ('- **Placeholder bodies / `testuser` timelines** — common artifacts of intake automation.'), legitimately documenting what gaia-meta-audit detects. scripts/run_meta_sweep.py line 426 scanned the raw file instead of frontmatter.
- `framework-upgrade` (`meta-finding`) | findingId=`VER-2026-11-032` | stage=`verified-finding` | disposition=`none` | notes=[origin-cluster][P3] Upheld as rank/Origin ordering review item (never write an ordering field): among 4 implementations of 'framework-upgrade', garrytan/gbrain-upgrade (2★, TM 49.90, C, tied Origin with heygen-com/remotion-to-hyperframes 2★ TM 49.90) is listed first (id order among tied Origin holders) over laravel/upgrade-laravel-v13 (1★, TM 159.24, A, installable: false, missing links.github despite blob URL in evidence[0].source). Held for Founder/L4 review of laravel/upgrade-laravel-v13 Star Bar / installability standing.
- `google-deepmind/pymol` (`meta-finding`) | findingId=`VER-2026-11-033` | stage=`verified-finding` | disposition=`none` | notes=[product-attribution][P1] Upheld: verified on disk that neither Markdown body (len=5728) nor evidence notes credit the third-party tool maker. Skill is currently at 1★ (status=awakened, TM=10.82, grade=ungraded). Held under Tier 4 Product-Coupled / #1801-#1803 attribution bar for maker credit, body enrichment, or reclassification.
- `google-deepmind/uniprot-database` (`meta-finding`) | findingId=`VER-2026-11-034` | stage=`verified-finding` | disposition=`none` | notes=[product-attribution][P1] Upheld: verified on disk that neither Markdown body (len=11918) nor evidence notes credit the third-party tool maker. Skill is currently at 1★ (status=awakened, TM=10.82, grade=ungraded). Held under Tier 4 Product-Coupled / #1801-#1803 attribution bar for maker credit, body enrichment, or reclassification.
- `k-dense-ai/rdkit` (`meta-finding`) | findingId=`VER-2026-11-035` | stage=`verified-finding` | disposition=`none` | notes=[product-attribution][P1] Upheld: verified on disk that neither Markdown body (len=51) nor evidence notes credit the third-party tool maker. Skill is currently at 1★ (status=named, TM=5.0, grade=ungraded). Held under Tier 4 Product-Coupled / #1801-#1803 attribution bar for maker credit, body enrichment, or reclassification.
- `k-dense-ai/deepchem` (`meta-finding`) | findingId=`VER-2026-11-036` | stage=`verified-finding` | disposition=`none` | notes=[product-attribution][P1] Upheld: verified on disk that neither Markdown body (len=51) nor evidence notes credit the third-party tool maker. Skill is currently at 1★ (status=named, TM=111.0, grade=A). Held under Tier 4 Product-Coupled / #1801-#1803 attribution bar for maker credit, body enrichment, or reclassification.
- `k-dense-ai/pymc` (`meta-finding`) | findingId=`VER-2026-11-037` | stage=`verified-finding` | disposition=`none` | notes=[product-attribution][P1] Upheld: verified on disk that neither Markdown body (len=51) nor evidence notes credit the third-party tool maker. Skill is currently at 1★ (status=named, TM=120.0, grade=A). Held under Tier 4 Product-Coupled / #1801-#1803 attribution bar for maker credit, body enrichment, or reclassification.
- `k-dense-ai/pytorch-lightning` (`meta-finding`) | findingId=`VER-2026-11-038` | stage=`verified-finding` | disposition=`none` | notes=[product-attribution][P1] Upheld: verified on disk that neither Markdown body (len=51) nor evidence notes credit the third-party tool maker. Skill is currently at 1★ (status=named, TM=41.0, grade=C). Held under Tier 4 Product-Coupled / #1801-#1803 attribution bar for maker credit, body enrichment, or reclassification.
- `k-dense-ai/scanpy` (`meta-finding`) | findingId=`VER-2026-11-039` | stage=`verified-finding` | disposition=`none` | notes=[product-attribution][P1] Upheld: verified on disk that neither Markdown body (len=51) nor evidence notes credit the third-party tool maker. Skill is currently at 1★ (status=named, TM=50.0, grade=B). Held under Tier 4 Product-Coupled / #1801-#1803 attribution bar for maker credit, body enrichment, or reclassification.
- `k-dense-ai/scvi-tools` (`meta-finding`) | findingId=`VER-2026-11-040` | stage=`verified-finding` | disposition=`none` | notes=[product-attribution][P1] Upheld: verified on disk that neither Markdown body (len=51) nor evidence notes credit the third-party tool maker. Skill is currently at 1★ (status=named, TM=5.0, grade=ungraded). Held under Tier 4 Product-Coupled / #1801-#1803 attribution bar for maker credit, body enrichment, or reclassification.
- `k-dense-ai/stable-baselines3` (`meta-finding`) | findingId=`VER-2026-11-041` | stage=`verified-finding` | disposition=`none` | notes=[product-attribution][P1] Upheld: verified on disk that neither Markdown body (len=51) nor evidence notes credit the third-party tool maker. Skill is currently at 1★ (status=named, TM=50.0, grade=B). Held under Tier 4 Product-Coupled / #1801-#1803 attribution bar for maker credit, body enrichment, or reclassification.
- `k-dense-ai/torch-geometric` (`meta-finding`) | findingId=`VER-2026-11-042` | stage=`verified-finding` | disposition=`none` | notes=[product-attribution][P1] Upheld: verified on disk that neither Markdown body (len=51) nor evidence notes credit the third-party tool maker. Skill is currently at 1★ (status=named, TM=111.0, grade=A). Held under Tier 4 Product-Coupled / #1801-#1803 attribution bar for maker credit, body enrichment, or reclassification.
- `browser-use/browser-harness` (`meta-finding`) | findingId=`VER-2026-11-043` | stage=`published-change` | disposition=`none` | notes=[benchmark-catalog-audit][P1] Upheld: row 1 (type=benchmark-result, url=https://browser-use.com/posts/online-mind2web-benchmark) lacks benchmarkId in registry/benchmark-sources.json and scores 0.0 TM. Held due to PR #2524 overlap. APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `firecrawl/firecrawl-skills` (`meta-finding`) | findingId=`VER-2026-11-044` | stage=`published-change` | disposition=`none` | notes=[benchmark-catalog-audit][P1] Upheld: row 1 (type=benchmark-result, url=https://github.com/firecrawl/firecrawl) lacks benchmarkId in registry/benchmark-sources.json and scores 0.0 TM. Apply-eligible under Lead Adjustment #3: removing/retyping leaves published level (3★) and TM (72.86) unchanged. APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `ruvnet/ruflo` (`meta-finding`) | findingId=`VER-2026-11-045` | stage=`published-change` | disposition=`none` | notes=[benchmark-catalog-audit][P1] Upheld: row 3 (type=benchmark-result, url=https://github.com/ruvnet/ruflo) lacks benchmarkId in registry/benchmark-sources.json and scores 0.0 TM. Apply-eligible under Lead Adjustment #3: removing/retyping leaves published level (4★) and TM (175.34) unchanged. APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `knowledge-graph-build` (`meta-finding`) | findingId=`VER-2026-11-046` | stage=`published-change` | disposition=`none` | notes=[benchmark-catalog-audit][P1] Upheld: row 2 (type=benchmark-result, url=https://arxiv.org/abs/2408.03910) lacks benchmarkId in registry/benchmark-sources.json and scores 0.0 TM. Apply-eligible under Lead Adjustment #3: removing/retyping leaves published level (generic) and TM (0.0) unchanged. APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `pbakaus/impeccable` (`meta-finding`) | findingId=`VER-2026-11-047` | stage=`published-change` | disposition=`none` | notes=[subjective-wording-notes][P3] Upheld: verified verbatim terms ['elite'] in named pbakaus/impeccable evidence[0].notes. Note cleanup (replacing promotional/unquantified terms with neutral factual phrasing) changes zero scoring inputs, zero TM, zero Trust Grade, and zero published star levels (apply-eligible under Lead Adjustment #3). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `code-explain` (`meta-finding`) | findingId=`VER-2026-11-048` | stage=`published-change` | disposition=`none` | notes=[subjective-wording-notes][P3] Upheld: verified verbatim terms ['sota'] in generic code-explain evidence[0].notes. Note cleanup (replacing promotional/unquantified terms with neutral factual phrasing) changes zero scoring inputs, zero TM, zero Trust Grade, and zero published star levels (apply-eligible under Lead Adjustment #3). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `few-shot-learning` (`meta-finding`) | findingId=`VER-2026-11-049` | stage=`published-change` | disposition=`none` | notes=[subjective-wording-notes][P3] Upheld: verified verbatim terms ['sota'] in generic few-shot-learning evidence[0].notes. Note cleanup (replacing promotional/unquantified terms with neutral factual phrasing) changes zero scoring inputs, zero TM, zero Trust Grade, and zero published star levels (apply-eligible under Lead Adjustment #3). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `fine-tune` (`meta-finding`) | findingId=`VER-2026-11-050` | stage=`published-change` | disposition=`none` | notes=[subjective-wording-notes][P3] Upheld: verified verbatim terms ['state-of-the-art'] in generic fine-tune evidence[1].notes. Note cleanup (replacing promotional/unquantified terms with neutral factual phrasing) changes zero scoring inputs, zero TM, zero Trust Grade, and zero published star levels (apply-eligible under Lead Adjustment #3). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `image-caption` (`meta-finding`) | findingId=`VER-2026-11-051` | stage=`published-change` | disposition=`none` | notes=[subjective-wording-notes][P3] Upheld: verified verbatim terms ['sota'] in generic image-caption evidence[0].notes. Note cleanup (replacing promotional/unquantified terms with neutral factual phrasing) changes zero scoring inputs, zero TM, zero Trust Grade, and zero published star levels (apply-eligible under Lead Adjustment #3). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `issue-triage` (`meta-finding`) | findingId=`VER-2026-11-052` | stage=`published-change` | disposition=`none` | notes=[subjective-wording-notes][P3] Upheld: verified verbatim terms ['high-quality'] in generic issue-triage evidence[1].notes. Note cleanup (replacing promotional/unquantified terms with neutral factual phrasing) changes zero scoring inputs, zero TM, zero Trust Grade, and zero published star levels (apply-eligible under Lead Adjustment #3). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `optical-character-recognition` (`meta-finding`) | findingId=`VER-2026-11-053` | stage=`published-change` | disposition=`none` | notes=[subjective-wording-notes][P3] Upheld: verified verbatim terms ['sota'] in generic optical-character-recognition evidence[0].notes. Note cleanup (replacing promotional/unquantified terms with neutral factual phrasing) changes zero scoring inputs, zero TM, zero Trust Grade, and zero published star levels (apply-eligible under Lead Adjustment #3). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `sentiment-analysis` (`meta-finding`) | findingId=`VER-2026-11-054` | stage=`published-change` | disposition=`none` | notes=[subjective-wording-notes][P3] Upheld: verified verbatim terms ['sota'] in generic sentiment-analysis evidence[0].notes. Note cleanup (replacing promotional/unquantified terms with neutral factual phrasing) changes zero scoring inputs, zero TM, zero Trust Grade, and zero published star levels (apply-eligible under Lead Adjustment #3). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `sentiment-analysis` (`meta-finding`) | findingId=`VER-2026-11-055` | stage=`published-change` | disposition=`none` | notes=[subjective-wording-notes][P3] Upheld: verified verbatim terms ['sota'] in generic sentiment-analysis evidence[1].notes. Note cleanup (replacing promotional/unquantified terms with neutral factual phrasing) changes zero scoring inputs, zero TM, zero Trust Grade, and zero published star levels (apply-eligible under Lead Adjustment #3). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `text-to-speech` (`meta-finding`) | findingId=`VER-2026-11-056` | stage=`published-change` | disposition=`none` | notes=[subjective-wording-notes][P3] Upheld: verified verbatim terms ['sota'] in generic text-to-speech evidence[0].notes. Note cleanup (replacing promotional/unquantified terms with neutral factual phrasing) changes zero scoring inputs, zero TM, zero Trust Grade, and zero published star levels (apply-eligible under Lead Adjustment #3). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `time-series-forecasting` (`meta-finding`) | findingId=`VER-2026-11-057` | stage=`published-change` | disposition=`none` | notes=[subjective-wording-notes][P3] Upheld: verified verbatim terms ['sota'] in generic time-series-forecasting evidence[1].notes. Note cleanup (replacing promotional/unquantified terms with neutral factual phrasing) changes zero scoring inputs, zero TM, zero Trust Grade, and zero published star levels (apply-eligible under Lead Adjustment #3). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `vision-qa` (`meta-finding`) | findingId=`VER-2026-11-058` | stage=`published-change` | disposition=`none` | notes=[subjective-wording-notes][P3] Upheld: verified verbatim terms ['high-quality'] in generic vision-qa evidence[0].notes. Note cleanup (replacing promotional/unquantified terms with neutral factual phrasing) changes zero scoring inputs, zero TM, zero Trust Grade, and zero published star levels (apply-eligible under Lead Adjustment #3). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `mcp-server-creation` (`meta-finding`) | findingId=`VER-2026-11-059` | stage=`published-change` | disposition=`none` | notes=[subjective-wording-notes][P3] Upheld: verified verbatim terms ['high-quality'] in generic mcp-server-creation evidence[0].notes. Note cleanup (replacing promotional/unquantified terms with neutral factual phrasing) changes zero scoring inputs, zero TM, zero Trust Grade, and zero published star levels (apply-eligible under Lead Adjustment #3). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `ontology-alignment` (`meta-finding`) | findingId=`VER-2026-11-060` | stage=`published-change` | disposition=`none` | notes=[subjective-wording-notes][P3] Upheld: verified verbatim terms ['gold standard'] in generic ontology-alignment evidence[2].notes. Note cleanup (replacing promotional/unquantified terms with neutral factual phrasing) changes zero scoring inputs, zero TM, zero Trust Grade, and zero published star levels (apply-eligible under Lead Adjustment #3). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `real-time-voice-assistant` (`meta-finding`) | findingId=`VER-2026-11-061` | stage=`published-change` | disposition=`none` | notes=[subjective-wording-notes][P3] Upheld: verified verbatim terms ['sota'] in generic real-time-voice-assistant evidence[0].notes. Note cleanup (replacing promotional/unquantified terms with neutral factual phrasing) changes zero scoring inputs, zero TM, zero Trust Grade, and zero published star levels (apply-eligible under Lead Adjustment #3). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `mattpocock/ask-matt` (`meta-finding`) | findingId=`VER-2026-11-062` | stage=`published-change` | disposition=`none` | notes=[adj-179-untyped-rows][P2] Upheld: verified on disk that evidence[0] has type=None, grade=None, class=B, source=https://github.com/mattpocock/skills/blob/main/skills/productivity/ask-matt/SKILL.md. Removing duplicate/untyped legacy row or typing without new metrics yields ΔTM = 0.0 and preserves stored/published 2★ (C). Apply-eligible under Lead Adjustment #3 (ΔTM = 0.0, grade & level unchanged). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `mattpocock/codebase-design` (`meta-finding`) | findingId=`VER-2026-11-063` | stage=`published-change` | disposition=`none` | notes=[adj-179-untyped-rows][P2] Upheld: verified on disk that evidence[0] has type=None, grade=None, class=B, source=https://github.com/mattpocock/skills/blob/main/skills/engineering/codebase-design/SKILL.md. Removing duplicate/untyped legacy row or typing without new metrics yields ΔTM = 0.0 and preserves stored/published 2★ (C). Apply-eligible under Lead Adjustment #3 (ΔTM = 0.0, grade & level unchanged). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `mattpocock/diagnosing-bugs` (`meta-finding`) | findingId=`VER-2026-11-064` | stage=`published-change` | disposition=`none` | notes=[adj-179-untyped-rows][P2] Upheld: verified on disk that evidence[0] has type=None, grade=None, class=B, source=https://github.com/mattpocock/skills/blob/main/skills/engineering/diagnosing-bugs/SKILL.md. Removing duplicate/untyped legacy row or typing without new metrics yields ΔTM = 0.0 and preserves stored/published 2★ (C). Apply-eligible under Lead Adjustment #3 (ΔTM = 0.0, grade & level unchanged). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `mattpocock/domain-modeling` (`meta-finding`) | findingId=`VER-2026-11-065` | stage=`published-change` | disposition=`none` | notes=[adj-179-untyped-rows][P2] Upheld: verified on disk that evidence[0] has type=None, grade=None, class=B, source=https://github.com/mattpocock/skills/blob/main/skills/engineering/domain-modeling/SKILL.md. Removing duplicate/untyped legacy row or typing without new metrics yields ΔTM = 0.0 and preserves stored/published 2★ (C). Apply-eligible under Lead Adjustment #3 (ΔTM = 0.0, grade & level unchanged). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `mattpocock/git-guardrails-claude-code` (`meta-finding`) | findingId=`VER-2026-11-066` | stage=`published-change` | disposition=`none` | notes=[adj-179-untyped-rows][P2] Upheld: verified on disk that evidence[0] has type=None, grade=None, class=B, source=https://github.com/mattpocock/skills/blob/main/skills/misc/git-guardrails-claude-code/SKILL.md. Removing duplicate/untyped legacy row or typing without new metrics yields ΔTM = 0.0 and preserves stored/published 2★ (C). Apply-eligible under Lead Adjustment #3 (ΔTM = 0.0, grade & level unchanged). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `mattpocock/grilling` (`meta-finding`) | findingId=`VER-2026-11-067` | stage=`published-change` | disposition=`none` | notes=[adj-179-untyped-rows][P2] Upheld: verified on disk that evidence[0] has type=None, grade=None, class=B, source=https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md. Removing duplicate/untyped legacy row or typing without new metrics yields ΔTM = 0.0 and preserves stored/published 2★ (C). Apply-eligible under Lead Adjustment #3 (ΔTM = 0.0, grade & level unchanged). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `mattpocock/implement` (`meta-finding`) | findingId=`VER-2026-11-068` | stage=`published-change` | disposition=`none` | notes=[adj-179-untyped-rows][P2] Upheld: verified on disk that evidence[0] has type=None, grade=None, class=B, source=https://github.com/mattpocock/skills/blob/main/skills/engineering/implement/SKILL.md. Removing duplicate/untyped legacy row or typing without new metrics yields ΔTM = 0.0 and preserves stored/published 2★ (C). Apply-eligible under Lead Adjustment #3 (ΔTM = 0.0, grade & level unchanged). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `mattpocock/migrate-to-shoehorn` (`meta-finding`) | findingId=`VER-2026-11-069` | stage=`published-change` | disposition=`none` | notes=[adj-179-untyped-rows][P2] Upheld: verified on disk that evidence[0] has type=None, grade=None, class=B, source=https://github.com/mattpocock/skills/blob/main/skills/misc/migrate-to-shoehorn/SKILL.md. Removing duplicate/untyped legacy row or typing without new metrics yields ΔTM = 0.0 and preserves stored/published 2★ (C). Apply-eligible under Lead Adjustment #3 (ΔTM = 0.0, grade & level unchanged). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `mattpocock/resolving-merge-conflicts` (`meta-finding`) | findingId=`VER-2026-11-070` | stage=`published-change` | disposition=`none` | notes=[adj-179-untyped-rows][P2] Upheld: verified on disk that evidence[0] has type=None, grade=None, class=B, source=https://github.com/mattpocock/skills/blob/main/skills/engineering/resolving-merge-conflicts/SKILL.md. Removing duplicate/untyped legacy row or typing without new metrics yields ΔTM = 0.0 and preserves stored/published 2★ (C). Apply-eligible under Lead Adjustment #3 (ΔTM = 0.0, grade & level unchanged). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `mattpocock/scaffold-exercises` (`meta-finding`) | findingId=`VER-2026-11-071` | stage=`published-change` | disposition=`none` | notes=[adj-179-untyped-rows][P2] Upheld: verified on disk that evidence[0] has type=None, grade=None, class=B, source=https://github.com/mattpocock/skills/blob/main/skills/misc/scaffold-exercises/SKILL.md. Removing duplicate/untyped legacy row or typing without new metrics yields ΔTM = 0.0 and preserves stored/published 2★ (C). Apply-eligible under Lead Adjustment #3 (ΔTM = 0.0, grade & level unchanged). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `mattpocock/setup-pre-commit` (`meta-finding`) | findingId=`VER-2026-11-072` | stage=`published-change` | disposition=`none` | notes=[adj-179-untyped-rows][P2] Upheld: verified on disk that evidence[0] has type=None, grade=None, class=B, source=https://github.com/mattpocock/skills/blob/main/skills/misc/setup-pre-commit/SKILL.md. Removing duplicate/untyped legacy row or typing without new metrics yields ΔTM = 0.0 and preserves stored/published 2★ (C). Apply-eligible under Lead Adjustment #3 (ΔTM = 0.0, grade & level unchanged). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `mattpocock/tdd` (`meta-finding`) | findingId=`VER-2026-11-073` | stage=`published-change` | disposition=`none` | notes=[adj-179-untyped-rows][P2] Upheld: verified on disk that evidence[0] has type=None, grade=None, class=B, source=https://github.com/mattpocock/skills/blob/main/skills/engineering/tdd/SKILL.md. Removing duplicate/untyped legacy row or typing without new metrics yields ΔTM = 0.0 and preserves stored/published 2★ (B). Held due to PR #2524 overlap. APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `mattpocock/teach` (`meta-finding`) | findingId=`VER-2026-11-074` | stage=`published-change` | disposition=`none` | notes=[adj-179-untyped-rows][P2] Upheld: verified on disk that evidence[0] has type=None, grade=None, class=B, source=https://github.com/mattpocock/skills/blob/main/skills/productivity/teach/SKILL.md. Removing duplicate/untyped legacy row or typing without new metrics yields ΔTM = 0.0 and preserves stored/published 2★ (C). Apply-eligible under Lead Adjustment #3 (ΔTM = 0.0, grade & level unchanged). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `mattpocock/writing-for-agents` (`meta-finding`) | findingId=`VER-2026-11-075` | stage=`published-change` | disposition=`none` | notes=[adj-179-untyped-rows][P2] Upheld: verified on disk that evidence[0] has type=None, grade=None, class=B, source=https://github.com/mattpocock/skills/blob/main/skills/productivity/writing-great-skills/SKILL.md. Removing duplicate/untyped legacy row or typing without new metrics yields ΔTM = 0.0 and preserves stored/published 2★ (C). Apply-eligible under Lead Adjustment #3 (ΔTM = 0.0, grade & level unchanged). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `obra/brainstorming` (`meta-finding`) | findingId=`VER-2026-11-076` | stage=`published-change` | disposition=`none` | notes=[adj-179-untyped-rows][P2] Upheld: verified on disk that evidence[4] has type=None, grade=None, class=None, source=https://www.youtube.com/watch?v=6YltXh12W-g. Removing duplicate/untyped legacy row or typing without new metrics yields ΔTM = 0.0 and preserves stored/published 4★ (A). Apply-eligible under Lead Adjustment #3 (ΔTM = 0.0, grade & level unchanged). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `obra/executing-plans` (`meta-finding`) | findingId=`VER-2026-11-077` | stage=`published-change` | disposition=`none` | notes=[adj-179-untyped-rows][P2] Upheld: verified on disk that evidence[4] has type=None, grade=None, class=None, source=https://www.youtube.com/watch?v=6YltXh12W-g. Removing duplicate/untyped legacy row or typing without new metrics yields ΔTM = 0.0 and preserves stored/published 3★ (B). Apply-eligible under Lead Adjustment #3 (ΔTM = 0.0, grade & level unchanged). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `obra/subagent-driven-development` (`meta-finding`) | findingId=`VER-2026-11-078` | stage=`published-change` | disposition=`none` | notes=[adj-179-untyped-rows][P2] Upheld: verified on disk that evidence[6] has type=None, grade=None, class=None, source=https://www.youtube.com/watch?v=6YltXh12W-g. Removing duplicate/untyped legacy row or typing without new metrics yields ΔTM = 0.0 and preserves stored/published 4★ (A). Apply-eligible under Lead Adjustment #3 (ΔTM = 0.0, grade & level unchanged). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `obra/systematic-debugging` (`meta-finding`) | findingId=`VER-2026-11-079` | stage=`published-change` | disposition=`none` | notes=[adj-179-untyped-rows][P2] Upheld: verified on disk that evidence[3] has type=None, grade=None, class=None, source=https://www.youtube.com/watch?v=6YltXh12W-g. Removing duplicate/untyped legacy row or typing without new metrics yields ΔTM = 0.0 and preserves stored/published 3★ (B). Apply-eligible under Lead Adjustment #3 (ΔTM = 0.0, grade & level unchanged). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `obra/using-git-worktrees` (`meta-finding`) | findingId=`VER-2026-11-080` | stage=`published-change` | disposition=`none` | notes=[adj-179-untyped-rows][P2] Upheld: verified on disk that evidence[6] has type=None, grade=None, class=None, source=https://www.youtube.com/watch?v=6YltXh12W-g. Removing duplicate/untyped legacy row or typing without new metrics yields ΔTM = 0.0 and preserves stored/published 4★ (A). Apply-eligible under Lead Adjustment #3 (ΔTM = 0.0, grade & level unchanged). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `obra/verification-before-completion` (`meta-finding`) | findingId=`VER-2026-11-081` | stage=`published-change` | disposition=`none` | notes=[adj-179-untyped-rows][P2] Upheld: verified on disk that evidence[4] has type=None, grade=None, class=None, source=https://www.youtube.com/watch?v=6YltXh12W-g. Removing duplicate/untyped legacy row or typing without new metrics yields ΔTM = 0.0 and preserves stored/published 3★ (B). Apply-eligible under Lead Adjustment #3 (ΔTM = 0.0, grade & level unchanged). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `obra/writing-plans` (`meta-finding`) | findingId=`VER-2026-11-082` | stage=`published-change` | disposition=`none` | notes=[adj-179-untyped-rows][P2] Upheld: verified on disk that evidence[7] has type=None, grade=None, class=None, source=https://www.youtube.com/watch?v=6YltXh12W-g. Removing duplicate/untyped legacy row or typing without new metrics yields ΔTM = 0.0 and preserves stored/published 4★ (A). Apply-eligible under Lead Adjustment #3 (ΔTM = 0.0, grade & level unchanged). APPLIED in PR #2545 (49f07ec08) with verified 0.00 TM/grade/level delta (phase2-3-before-after.json).
- `hikari9/auto-office` (`meta-finding`) | findingId=`VER-2026-11-083` | stage=`observation` | disposition=`none` | notes=[github-stars-own-consistency][P2] Upheld: verified on disk that evidence[1] (github-stars-own) has stars=1 (<= 10 floor) and evaluates to 0.0 TM under the #1705 logarithmic formula; grade field is omitted. Skill retains valid repo-own scoring evidence (TM=88.97, grade=B, level=3★); observation only.
- `hikari9/office-submit` (`meta-finding`) | findingId=`VER-2026-11-084` | stage=`observation` | disposition=`none` | notes=[github-stars-own-consistency][P2] Upheld: verified on disk that evidence[1] (github-stars-own) has stars=1 (<= 10 floor) and evaluates to 0.0 TM under the #1705 logarithmic formula; grade field is omitted. Skill retains valid repo-own scoring evidence (TM=24.34, grade=C, level=2★); observation only.
- `majiayu000/edge-model-compression` (`meta-finding`) | findingId=`VER-2026-11-085` | stage=`verified-finding` | disposition=`none` | notes=[github-stars-own-consistency][P1] Upheld: verified on disk that evidence[0] (github-stars-own) has stars=8 (<= 10 floor) and evaluates to 0.0 TM under the #1705 logarithmic formula; grade field is omitted. Skill has TM=0.0 (ungraded) while stored at 2★, overlapping unbacked-star / trust_evidence_gap (held).
- `yylo-dev/plan-ledger-tasks-yylo` (`meta-finding`) | findingId=`VER-2026-11-086` | stage=`verified-finding` | disposition=`none` | notes=[github-stars-own-consistency][P1] Upheld: verified on disk that evidence[0] (github-stars-own) has stars=1 (<= 10 floor) and evaluates to 0.0 TM under the #1705 logarithmic formula; grade field is omitted. Skill has TM=0.0 (ungraded) while stored at 2★, overlapping unbacked-star / trust_evidence_gap (held).
- `browser-use/browser-harness` (`meta-finding`) | findingId=`VER-2026-11-087` | stage=`published-change` | disposition=`none` | notes=[tolerated-calibration-drift][P2] Upheld: stored=3★, target=4★ (promotion-candidate), liveTM=118.59, liveGrade=A. Overlaps PR #2524; Rank promotion is Founder/L4-gated per P2-META §3. RESOLVED in Steward PR #2524 (ab18be4d4).
- `cis2042/product-design-harness` (`meta-finding`) | findingId=`VER-2026-11-088` | stage=`verified-finding` | disposition=`none` | notes=[tolerated-calibration-drift][P1] Upheld: stored=2★, target=1★ (ceiling-exceeded), liveTM=9.76, liveGrade=ungraded. Demotion requires Founder Class C approval.
- `emilkowalski/apple-design` (`meta-finding`) | findingId=`VER-2026-11-089` | stage=`verified-finding` | disposition=`none` | notes=[tolerated-calibration-drift][P2] Upheld: stored=2★, target=4★ (promotion-candidate), liveTM=129.67, liveGrade=A. Rank promotion is Founder/L4-gated per P2-META §3; Blocked by unmet preflight gate(s): ['star-gate'].
- `emilkowalski/emil-design-eng` (`meta-finding`) | findingId=`VER-2026-11-090` | stage=`verified-finding` | disposition=`none` | notes=[tolerated-calibration-drift][P2] Upheld: stored=2★, target=4★ (promotion-candidate), liveTM=129.67, liveGrade=A. Rank promotion is Founder/L4-gated per P2-META §3; Blocked by unmet preflight gate(s): ['star-gate'].
- `jpoutrin/create-plugin` (`meta-finding`) | findingId=`VER-2026-11-091` | stage=`verified-finding` | disposition=`none` | notes=[tolerated-calibration-drift][P1] Upheld: stored=2★, target=1★ (ceiling-exceeded), liveTM=7.14, liveGrade=ungraded. Demotion requires Founder Class C approval.
- `k-dense-ai/deepchem` (`meta-finding`) | findingId=`VER-2026-11-092` | stage=`verified-finding` | disposition=`none` | notes=[tolerated-calibration-drift][P2] Upheld: stored=1★, target=4★ (promotion-candidate), liveTM=111.00, liveGrade=A. Also flagged for Tier 4 product-attribution and 51-char placeholder body; Rank promotion is Founder/L4-gated per P2-META §3.
- `k-dense-ai/pymc` (`meta-finding`) | findingId=`VER-2026-11-093` | stage=`verified-finding` | disposition=`none` | notes=[tolerated-calibration-drift][P2] Upheld: stored=1★, target=4★ (promotion-candidate), liveTM=120.00, liveGrade=A. Also flagged for Tier 4 product-attribution and 51-char placeholder body; Rank promotion is Founder/L4-gated per P2-META §3.
- `k-dense-ai/pytorch-lightning` (`meta-finding`) | findingId=`VER-2026-11-094` | stage=`verified-finding` | disposition=`none` | notes=[tolerated-calibration-drift][P2] Upheld: stored=1★, target=2★ (promotion-candidate), liveTM=41.00, liveGrade=C. Also flagged for Tier 4 product-attribution and 51-char placeholder body; Rank promotion is Founder/L4-gated per P2-META §3.
- `k-dense-ai/qiskit` (`meta-finding`) | findingId=`VER-2026-11-095` | stage=`verified-finding` | disposition=`none` | notes=[tolerated-calibration-drift][P2] Upheld: stored=1★, target=2★ (promotion-candidate), liveTM=48.96, liveGrade=C. Rank promotion is Founder/L4-gated per P2-META §3.
- `k-dense-ai/scanpy` (`meta-finding`) | findingId=`VER-2026-11-096` | stage=`verified-finding` | disposition=`none` | notes=[tolerated-calibration-drift][P2] Upheld: stored=1★, target=3★ (promotion-candidate), liveTM=50.00, liveGrade=B. Also flagged for Tier 4 product-attribution and 51-char placeholder body; Rank promotion is Founder/L4-gated per P2-META §3.
- `k-dense-ai/stable-baselines3` (`meta-finding`) | findingId=`VER-2026-11-097` | stage=`verified-finding` | disposition=`none` | notes=[tolerated-calibration-drift][P2] Upheld: stored=1★, target=3★ (promotion-candidate), liveTM=50.00, liveGrade=B. Also flagged for Tier 4 product-attribution and 51-char placeholder body; Rank promotion is Founder/L4-gated per P2-META §3.
- `k-dense-ai/torch-geometric` (`meta-finding`) | findingId=`VER-2026-11-098` | stage=`verified-finding` | disposition=`none` | notes=[tolerated-calibration-drift][P2] Upheld: stored=1★, target=4★ (promotion-candidate), liveTM=111.00, liveGrade=A. Also flagged for Tier 4 product-attribution and 51-char placeholder body; Rank promotion is Founder/L4-gated per P2-META §3.
- `k-dense-ai/transformers` (`meta-finding`) | findingId=`VER-2026-11-099` | stage=`verified-finding` | disposition=`none` | notes=[tolerated-calibration-drift][P2] Upheld: stored=1★, target=3★ (promotion-candidate), liveTM=50.00, liveGrade=B. Rank promotion is Founder/L4-gated per P2-META §3.
- `kishorkukreja/inventory-optimization` (`meta-finding`) | findingId=`VER-2026-11-100` | stage=`verified-finding` | disposition=`none` | notes=[tolerated-calibration-drift][P1] Upheld: stored=2★, target=1★ (ceiling-exceeded), liveTM=13.31, liveGrade=ungraded. Demotion requires Founder Class C approval.
- `laravel/upgrade-laravel-v13` (`meta-finding`) | findingId=`VER-2026-11-101` | stage=`verified-finding` | disposition=`none` | notes=[tolerated-calibration-drift][P2] Upheld: stored=1★, target=4★ (promotion-candidate), liveTM=159.24, liveGrade=A. Rank promotion is Founder/L4-gated per P2-META §3; Blocked by unmet preflight gate(s): ['star-bar-blob-link'].
- `martin-stepanoski/nielsen-heuristics-audit` (`meta-finding`) | findingId=`VER-2026-11-102` | stage=`published-change` | disposition=`none` | notes=[tolerated-calibration-drift][P2] Upheld: stored=1★, target=2★ (promotion-candidate), liveTM=31.93, liveGrade=C. Overlaps PR #2524; Rank promotion is Founder/L4-gated per P2-META §3. RESOLVED in Steward PR #2524 (ab18be4d4).
- `mattpocock/tdd` (`meta-finding`) | findingId=`VER-2026-11-103` | stage=`published-change` | disposition=`none` | notes=[tolerated-calibration-drift][P2] Upheld: stored=2★, target=3★ (promotion-candidate), liveTM=50.00, liveGrade=B. Overlaps PR #2524; Rank promotion is Founder/L4-gated per P2-META §3. RESOLVED in Steward PR #2524 (ab18be4d4).
- `panniantong/agent-reach` (`meta-finding`) | findingId=`VER-2026-11-104` | stage=`published-change` | disposition=`none` | notes=[tolerated-calibration-drift][P2] Upheld: stored=3★, target=4★ (promotion-candidate), liveTM=260.83, liveGrade=A. Overlaps PR #2524; Rank promotion is Founder/L4-gated per P2-META §3. RESOLVED in Steward PR #2524 (ab18be4d4).
- `pexp13/sentiment-analysis` (`meta-finding`) | findingId=`VER-2026-11-105` | stage=`verified-finding` | disposition=`none` | notes=[tolerated-calibration-drift][P2] Upheld: stored=1★, target=4★ (promotion-candidate), liveTM=126.07, liveGrade=A. Rank promotion is Founder/L4-gated per P2-META §3; Blocked by unmet preflight gate(s): ['star-bar-blob-link', 'calibrate-status'].
- `xquik-dev/hermes-tweet` (`meta-finding`) | findingId=`VER-2026-11-106` | stage=`verified-finding` | disposition=`none` | notes=[tolerated-calibration-drift][P2] Upheld: stored=1★, target=2★ (promotion-candidate), liveTM=42.47, liveGrade=C. Rank promotion is Founder/L4-gated per P2-META §3; Blocked by unmet preflight gate(s): ['calibrate-status'].
- `zhaoxuya520/reverse-skill` (`meta-finding`) | findingId=`VER-2026-11-107` | stage=`verified-finding` | disposition=`none` | notes=[tolerated-calibration-drift][P2] Upheld: stored=2★, target=4★ (promotion-candidate), liveTM=127.37, liveGrade=A. Rank promotion is Founder/L4-gated per P2-META §3. Rank 2★ -> 4★ calibrated in PR #2524 (ab18be4d4); 51-char placeholder body remains held in HOLD-058.
- `majiayu000/edge-model-compression` (`unbacked-star-demotion`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-001: Retain stored 2★; do not execute the proposed 1★ rank change. Published 1★ remains the grade-ceiling projection; retaining stored 2★ does not change it. | No material defect establishes demotion; projection clamp is not stored-rank authority. Individual evidence and WHY review is required, not popularity-only inference.
- `kishorkukreja/inventory-optimization` (`unbacked-star-demotion`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-002: Retain stored 2★; do not execute the proposed 1★ rank change. Published 1★ remains the grade-ceiling projection; retaining stored 2★ does not change it. | No material defect establishes demotion; projection clamp is not stored-rank authority. Individual evidence and WHY review is required, not popularity-only inference.
- `jpoutrin/create-plugin` (`unbacked-star-demotion`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-003: Retain stored 2★; do not execute the proposed 1★ rank change. Published 1★ remains the grade-ceiling projection; retaining stored 2★ does not change it. | No material defect establishes demotion; projection clamp is not stored-rank authority. Individual evidence and WHY review is required, not popularity-only inference.
- `cis2042/product-design-harness` (`unbacked-star-demotion`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-004: Retain stored 2★; do not execute the proposed 1★ rank change. Published 1★ remains the grade-ceiling projection; retaining stored 2★ does not change it. | No material defect establishes demotion; projection clamp is not stored-rank authority. Individual evidence and WHY review is required, not popularity-only inference.
- `yylo-dev/plan-ledger-tasks-yylo` (`unbacked-star-demotion`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-005: Retain stored 2★; do not execute the proposed 1★ rank change. Published 1★ remains the grade-ceiling projection; retaining stored 2★ does not change it. | No material defect establishes demotion; projection clamp is not stored-rank authority. Individual evidence and WHY review is required, not popularity-only inference.
- `emilkowalski/apple-design` (`tolerated-promotion-candidate`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-007: Retain stored 2★; do not execute the proposed 4★ rank change. | Preflight/TM and HTTP liveness do not establish all rank-specific gates; 4★: verify attributable live usage, grade and live blob; verify derived Origin if Unique.
- `emilkowalski/emil-design-eng` (`tolerated-promotion-candidate`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-008: Retain stored 2★; do not execute the proposed 4★ rank change. | Preflight/TM and HTTP liveness do not establish all rank-specific gates; 4★: verify attributable live usage, grade and live blob; verify derived Origin if Unique.
- `k-dense-ai/deepchem` (`tolerated-promotion-candidate`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-009: Retain stored 1★; do not execute the proposed 4★ rank change. | Preflight/TM and HTTP liveness do not establish all rank-specific gates; 4★: verify attributable live usage, grade and live blob; verify derived Origin if Unique.
- `k-dense-ai/pymc` (`tolerated-promotion-candidate`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-010: Retain stored 1★; do not execute the proposed 4★ rank change. | Preflight/TM and HTTP liveness do not establish all rank-specific gates; 4★: verify attributable live usage, grade and live blob; verify derived Origin if Unique.
- `k-dense-ai/pytorch-lightning` (`tolerated-promotion-candidate`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-011: Retain stored 1★; do not execute the proposed 2★ rank change. | Preflight/TM and HTTP liveness do not establish all rank-specific gates; 2★: no blob gate; verify status and evidence provenance.
- `k-dense-ai/qiskit` (`tolerated-promotion-candidate`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-012: Retain stored 1★; do not execute the proposed 2★ rank change. | Preflight/TM and HTTP liveness do not establish all rank-specific gates; 2★: no blob gate; verify status and evidence provenance.
- `k-dense-ai/scanpy` (`tolerated-promotion-candidate`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-013: Retain stored 1★; do not execute the proposed 3★ rank change. | Preflight/TM and HTTP liveness do not establish all rank-specific gates; 3★: verify concrete live blob and evidence provenance.
- `k-dense-ai/stable-baselines3` (`tolerated-promotion-candidate`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-014: Retain stored 1★; do not execute the proposed 3★ rank change. | Preflight/TM and HTTP liveness do not establish all rank-specific gates; 3★: verify concrete live blob and evidence provenance.
- `k-dense-ai/torch-geometric` (`tolerated-promotion-candidate`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-015: Retain stored 1★; do not execute the proposed 4★ rank change. | Preflight/TM and HTTP liveness do not establish all rank-specific gates; 4★: verify attributable live usage, grade and live blob; verify derived Origin if Unique.
- `k-dense-ai/transformers` (`tolerated-promotion-candidate`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-016: Retain stored 1★; do not execute the proposed 3★ rank change. | Preflight/TM and HTTP liveness do not establish all rank-specific gates; 3★: verify concrete live blob and evidence provenance.
- `laravel/upgrade-laravel-v13` (`tolerated-promotion-candidate`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-017: Retain stored 1★; do not execute the proposed 4★ rank change. | Preflight/TM and HTTP liveness do not establish all rank-specific gates; 4★: verify attributable live usage, grade and live blob; verify derived Origin if Unique.
- `pexp13/sentiment-analysis` (`tolerated-promotion-candidate`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-021: Retain stored 1★; do not execute the proposed 4★ rank change. | Preflight/TM and HTTP liveness do not establish all rank-specific gates; 4★: verify attributable live usage, grade and live blob; verify derived Origin if Unique.
- `xquik-dev/hermes-tweet` (`tolerated-promotion-candidate`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-022: Retain stored 1★; do not execute the proposed 2★ rank change. | Preflight/TM and HTTP liveness do not establish all rank-specific gates; 2★: no blob gate; verify status and evidence provenance.
- `google-deepmind/pymol` (`product-attribution`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-024: Substantive existing body; investigate maker credit, not placeholder enrichment. Retain current rank; no demotion authorized. | Maker attribution requires individual verification; body length alone is not a demotion finding.
- `google-deepmind/uniprot-database` (`product-attribution`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-025: Substantive existing body; investigate maker credit, not placeholder enrichment. Retain current rank; no demotion authorized. | Maker attribution requires individual verification; body length alone is not a demotion finding.
- `k-dense-ai/rdkit` (`product-attribution`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-026: 51-character registry body stub; investigate maker credit and documentation separately. Retain current rank; no demotion authorized. | Maker attribution requires individual verification; body length alone is not a demotion finding.
- `k-dense-ai/deepchem` (`product-attribution`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-027: 51-character registry body stub; investigate maker credit and documentation separately. Retain current rank; no demotion authorized. | Maker attribution requires individual verification; body length alone is not a demotion finding.
- `k-dense-ai/pymc` (`product-attribution`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-028: 51-character registry body stub; investigate maker credit and documentation separately. Retain current rank; no demotion authorized. | Maker attribution requires individual verification; body length alone is not a demotion finding.
- `k-dense-ai/pytorch-lightning` (`product-attribution`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-029: 51-character registry body stub; investigate maker credit and documentation separately. Retain current rank; no demotion authorized. | Maker attribution requires individual verification; body length alone is not a demotion finding.
- `k-dense-ai/scanpy` (`product-attribution`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-030: 51-character registry body stub; investigate maker credit and documentation separately. Retain current rank; no demotion authorized. | Maker attribution requires individual verification; body length alone is not a demotion finding.
- `k-dense-ai/scvi-tools` (`product-attribution`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-031: 51-character registry body stub; investigate maker credit and documentation separately. Retain current rank; no demotion authorized. | Maker attribution requires individual verification; body length alone is not a demotion finding.
- `k-dense-ai/stable-baselines3` (`product-attribution`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-032: 51-character registry body stub; investigate maker credit and documentation separately. Retain current rank; no demotion authorized. | Maker attribution requires individual verification; body length alone is not a demotion finding.
- `k-dense-ai/torch-geometric` (`product-attribution`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-033: 51-character registry body stub; investigate maker credit and documentation separately. Retain current rank; no demotion authorized. | Maker attribution requires individual verification; body length alone is not a demotion finding.
- `mattpocock/engineering` (`star-bar-suite-exemption`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-034: Retain 4★; review suite exemption checklist under META.md §2.4. No watcher change authorized. | Suite exemption requires component-by-component review; URL shape is not fresh liveness proof.
- `mattpocock/productivity` (`star-bar-suite-exemption`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-035: Retain 4★; review suite exemption checklist under META.md §2.4. No watcher change authorized. | Suite exemption requires component-by-component review; URL shape is not fresh liveness proof.
- `mattpocock/misc` (`star-bar-suite-exemption`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-036: Retain 4★; review suite exemption checklist under META.md §2.4. No watcher change authorized. | Suite exemption requires component-by-component review; URL shape is not fresh liveness proof.
- `gsd-build/get-shit-done` (`star-bar-suite-exemption`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-037: Retain 4★; review suite exemption checklist under META.md §2.4. No watcher change authorized. | Suite exemption requires component-by-component review; URL shape is not fresh liveness proof.
- `firecrawl` (`brand-coupled-generic`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-038: Research and compare this taxonomy question; no creation, migration or ratification. | Scope and structural proof remain unresolved; this is not an approval or execution decision.
- `postgres-best-practices` (`brand-coupled-generic`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-039: Research and compare this taxonomy question; no creation, migration or ratification. | Scope and structural proof remain unresolved; this is not an approval or execution decision.
- `supabase` (`brand-coupled-generic`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-040: Research and compare this taxonomy question; no creation, migration or ratification. | Scope and structural proof remain unresolved; this is not an approval or execution decision.
- `react-performance-optimization` (`brand-coupled-generic`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-041: Research and compare this taxonomy question; no creation, migration or ratification. | Scope and structural proof remain unresolved; this is not an approval or execution decision.
- `google-workspace-automation` (`brand-coupled-generic-unflagged`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-042: Research and compare this taxonomy question; no creation, migration or ratification. | Scope and structural proof remain unresolved; this is not an approval or execution decision.
- `mattpocock-misc` (`brand-coupled-generic-unflagged`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-043: Research and compare this taxonomy question; no creation, migration or ratification. | Scope and structural proof remain unresolved; this is not an approval or execution decision.
- `transactional-email-resend` (`brand-coupled-generic-unflagged`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-044: Research and compare this taxonomy question; no creation, migration or ratification. | Scope and structural proof remain unresolved; this is not an approval or execution decision.
- `x-twitter-automation` (`brand-coupled-generic-unflagged`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-045: Research and compare this taxonomy question; no creation, migration or ratification. | Scope and structural proof remain unresolved; this is not an approval or execution decision.
- `agent-reach` (`brand-coupled-generic-unflagged`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-046: Research and compare this taxonomy question; no creation, migration or ratification. | Scope and structural proof remain unresolved; this is not an approval or execution decision.
- `framework-upgrade` (`origin-cluster`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-047: Retain derived Origin and bucket order; investigate Laravel missing install link without calibration. | Origin and bucket order are derived; a reachable evidence URL is not an install link or promotion authorization.
- `langgenius/frontend-code-review` (`liveness-404-structural`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-048: Investigate the specific missing path and source identity; preserve current status and custody. | Missing-path evidence alone does not authorize action; source identity and applicable governance remain unresolved.
- `trailhq/graft` (`liveness-404-structural`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-049: Investigate the specific missing path and source identity; preserve current status and custody. | Missing-path evidence alone does not authorize action; source identity and applicable governance remain unresolved.
- `garrytan/cso` (`liveness-404-structural`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-050: Investigate the specific missing path and source identity; preserve current status and custody. | Missing-path evidence alone does not authorize action; source identity and applicable governance remain unresolved.
- `mbtiongson1/gaia-wiki-sync` (`liveness-404-structural`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-051: Investigate the specific missing path and source identity; preserve current status and custody. | Missing-path evidence alone does not authorize action; source identity and applicable governance remain unresolved.
- `mbtiongson1/gaia-integrity` (`liveness-404-structural`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-052: Investigate the specific missing path and source identity; preserve current status and custody. | Missing-path evidence alone does not authorize action; source identity and applicable governance remain unresolved.
- `mattpocock/resolving-merge-conflicts` (`liveness-404-structural`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-053: Investigate the specific missing path and source identity; preserve current status and custody. | Missing-path evidence alone does not authorize action; source identity and applicable governance remain unresolved.
- `gooseworks/browser-automation-notte` (`liveness-404-structural`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-054: Investigate the specific missing path and source identity; preserve current status and custody. | Missing-path evidence alone does not authorize action; source identity and applicable governance remain unresolved.
- `huggingface/huggingface-llm-trainer` (`liveness-404-structural`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-055: Investigate the specific missing path and source identity; preserve current status and custody. | Missing-path evidence alone does not authorize action; source identity and applicable governance remain unresolved.
- `zhaoxuya520/reverse-skill` (`pr2524-overlap-placeholder-body`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-058: Check the 51-character registry body and documentation; no Star Bar or rank conclusion follows from body length alone. | Documentation merits a case-specific check; a stub alone does not prove a Star Bar violation or warrant a rank change.
- `issue-2261-verified-contributor-intake` (`deferred-2261-intake-policy`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-066: Preserve hold and custody; pursue case-specific evidence and governance review only. | Evidence and applicable authority are not established for execution; preserve existing custody.
- `issue-2263-suite-cap-audit` (`deferred-2263-suite-cap`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-067: Preserve hold and custody; pursue case-specific evidence and governance review only. | Evidence and applicable authority are not established for execution; preserve existing custody.
- `issue-2276-garrytan-suite-breadth-pruning` (`deferred-2276-garrytan-breadth`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-068: Preserve hold and custody; pursue case-specific evidence and governance review only. | Evidence and applicable authority are not established for execution; preserve existing custody.
- `visual-design-quality-loop` (`structural-proposal-semantic-fusion`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-069: Research and compare this taxonomy question; no creation, migration or ratification. | Scope and structural proof remain unresolved; this is not an approval or execution decision.
- `multi-platform-agent-research` (`structural-proposal-semantic-fusion`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-070: Research and compare this taxonomy question; no creation, migration or ratification. | Scope and structural proof remain unresolved; this is not an approval or execution decision.
- `automated-pr-quality-gate` (`structural-proposal-semantic-fusion`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-071: Research and compare this taxonomy question; no creation, migration or ratification. | Scope and structural proof remain unresolved; this is not an approval or execution decision.
- `scientific-target-discovery` (`structural-proposal-semantic-fusion`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-072: Research and compare this taxonomy question; no creation, migration or ratification. | Scope and structural proof remain unresolved; this is not an approval or execution decision.
- `agentic-web-extraction` (`structural-proposal-new-generic`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-073: Research and compare this taxonomy question; no creation, migration or ratification. | Scope and structural proof remain unresolved; this is not an approval or execution decision.
- `relational-database-optimization` (`structural-proposal-new-generic`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-074: Research and compare this taxonomy question; no creation, migration or ratification. | Scope and structural proof remain unresolved; this is not an approval or execution decision.
- `managed-baas-platform` (`structural-proposal-new-generic`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-075: Research and compare this taxonomy question; no creation, migration or ratification. | Scope and structural proof remain unresolved; this is not an approval or execution decision.
- `component-ui-performance` (`structural-proposal-new-generic`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-076: Research and compare this taxonomy question; no creation, migration or ratification. | Scope and structural proof remain unresolved; this is not an approval or execution decision.
- `developer-workflow-utilities` (`structural-proposal-new-generic`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-077: Research and compare this taxonomy question; no creation, migration or ratification. | Scope and structural proof remain unresolved; this is not an approval or execution decision.
- `.github/workflows/pr-guards.yml` (`steward-wave2a-workflow-hygiene`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-078: Preserve hold and custody; pursue case-specific evidence and governance review only. | Evidence and applicable authority are not established for execution; preserve existing custody.
- `.github/workflows/og-png-regen.yml` (`steward-wave2a-workflow-hygiene`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-079: Preserve hold and custody; pursue case-specific evidence and governance review only. | Evidence and applicable authority are not established for execution; preserve existing custody.
- `.github/workflows/meta-guard.yml` (`steward-wave2a-workflow-hygiene`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-080: Preserve hold and custody; pursue case-specific evidence and governance review only. | Evidence and applicable authority are not established for execution; preserve existing custody.
- `SecretScanSensor (52 historical credential_leak findings)` (`steward-wave2c-credential-dispositions`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-081: Preserve hold and custody; pursue case-specific evidence and governance review only. | Evidence and applicable authority are not established for execution; preserve existing custody.
- `Wave 2B held rank governance & exceptional cases` (`steward-wave2b-held-ranks`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-082: Maintain Steward custody and held ranks pending individual WHY dossiers, lost-link reconciliation, and fresh authorized decisions. | Steward custody and individual rank governance remain in force; no automatic demotions.
- `Issue #1996 (heygen-com/hyperframes-studio)` (`steward-upstream-404-1996`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-083: Preserve hold and custody; pursue case-specific evidence and governance review only. | Evidence and applicable authority are not established for execution; preserve existing custody.
- `ruvnet/dual-mode` (`timeline-ambiguous-placeholder`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-084: Preserve hold and custody; pursue case-specific evidence and governance review only. | The July pairings are distinct or ambiguous, and the group is mixed; batch supersede would affect all three without occurrence-specific proof.
- `src/gaia_cli/origin.py + META.md §4.1` (`origin-awakened-contenders`) | stage=`proposed-canonical-action` | disposition=`held` | notes=HOLD-086: Choose whether to follow META §4.1 and exclude awakened contenders or amend META §4.1 to match the code; defer remains available. Neither option displaces a named skill. | Resolving the conflict requires a policy decision; no choice, approval, or execution is authorized.
- `PR#2558` (`merged-pr`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/pull/2558` | notes=HOLD-085 resolved by founder ruling via human-reviewed main merge 340ec39db (campaign PR #2529, CAMPAIGN.md §Founder rulings). Main: 0/348 mismatches. Combined meta: 4/348 branch-only mismatches, including one #2524 custody overlap; Phase II follow-through, not a reopen or an authorization to regenerate.
- `Issue#2549` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2549` | notes=Site TM_CONFIG lacks npm-downloads and engagement despite the engine scoring those types. Open verification gap; do not alter the engine or site in this lane.
- `Issue#2550` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2550` | notes=Awakened Origin code/META §4.1 conflict remains tracked by unselected policy decision HOLD-086.
- `Issue#2555` (`closed-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2555` | notes=Profile og:image fixed by #2559 (f7bb02cc3); combined preview /u/garrytan/ emits absolute gstack.png and summary_large_image, and preview PNG bytes match the pinned branch.
- `PR#2546` (`open-pr`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/pull/2546` | notes=Merged into dev/november-2026-meta at fda5d2723: removed the 3 remaining legacy type='github-stars' generic rows via rm-evidence --index (performance-tuning, agent-memory-learning) with 0.00 TM/grade/level delta across all 14 affected records, about.html tally 254->251, Terra PASS.
- `PR#2545` (`open-pr`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/pull/2545` | notes=Merged into dev/november-2026-meta at 49f07ec08: 41 zero-delta CLI evidence/note/link fixes across 40 registry files, 10 --supersede --apply timeline repairs, 81 deterministic Class S artifacts, Terra PASS.
- `PR#2542` (`open-pr`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/pull/2542` | notes=docs(meta): Phase II November 2026 Meta plan and appraisal ledger (#2527) (base=dev/november-2026-meta, head=docs/nov26-meta-appraisal)
- `PR#2537` (`open-pr`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/pull/2537` | notes=November 2026 closeout — Phase I (cosmetics) aggregate (base=main, head=dev/november-2026-cosmetics)
- `PR#2529` (`open-pr`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/pull/2529` | notes=docs(founder): November 2026 closeout campaign record (base=dev/november-2026-cosmetics, head=docs/november-closeout-campaign)
- `PR#2526` (`open-pr`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/pull/2526` | notes=fix(watcher): route scheduled runs to repo-envelope batch settlement (#2495 / #2512) (base=main, head=fix/watcher-repo-envelope-2512)
- `PR#2525` (`open-pr`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/pull/2525` | notes=docs(en): routine 081 — star-change wording on contributing page (base=main, head=docs/routines/072)
- `PR#2524` (`open-pr`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/pull/2524` | notes=Merged into dev/november-2026-meta at ab18be4d4 (resolved 12/16 direct overlap holds; 2 evidence cleanups later resolved by PR #2545; HOLD-048 & HOLD-058 remain active).
- `PR#2506` (`open-pr`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/pull/2506` | notes=docs(founder): PR reconciliation round 2026-11-23 — handoff and records (base=main, head=claude/gaia-skill-tree-reconcile-w6vakl)
- `PR#2493` (`open-pr`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/pull/2493` | notes=infra(watcher): weekly-gated legacy fanout cutover (inert until UPSTREAM_BATCH_STAGING=weekly) (base=main, head=ccr-210135a3-ylvaqi)
- `issue#2528` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2528` | notes=Wire the approved redesign into docs/ (November 2026 closeout, Phase I)
- `issue#2527` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2527` | notes=[EPIC] November 2026 Closeout — website redesign, November Meta, closeout report
- `issue#2520` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2520` | notes=[badges] Committed docs/badges tree is stale since 2026-10-11; a full regeneration rewrites many contributors
- `issue#2517` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2517` | notes=Arbor retrieval index: expand the 83 missing skill documents (backlog)
- `issue#2516` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2516` | notes=[CLI] `gaia trust explain` crashes: ImportError for load_registry from gaia_cli.registry
- `issue#2515` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2515` | notes=trustMagnitudeInputHash leaves out `creator`, so a creator edit changes TM but not the hash
- `issue#2513` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2513` | notes=CLI gap: no verb normalizes a URL-valued `origin` in named-skill frontmatter to the required boolean
- `issue#2512` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2512` | notes=[watcher] Implement the repo_envelope writer: one umbrella per upstream repo for sibling suites
- `issue#2510` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2510` | notes=Flaky: test_trusted_certificate_sends_one_bearer_request_and_ignores_proxy_environment fails on an unrelated markdown-only change
- `issue#2508` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2508` | notes=tests: issue-hygiene conftest fixtures are skipped when its files follow a tests/steward/*.py file on the pytest command line
- `issue#2505` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2505` | notes=Arbor upstream drift unrecorded: 9 garrytan Arbor subjects changed upstream; scheduled drift check red since 2026-11-16
- `issue#2504` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2504` | notes=[CI] Weekly Evidence Health Check has failed on all 30 retained runs: issue step uses nonexistent 'automated' label
- `issue#2503` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2503` | notes=[CI] og-png-regen.yml pushes directly to main and is now rejected by the Main Ruleset (GH013); 108 OG SVGs on main have no PNG
- `issue#2501` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2501` | notes=[docs] Release commits contradict CLAUDE.md Class S rules: sync-artifacts `git add .` commits trending/layouts_3d/og, and ledger/layouts carry version stamps
- `issue#2500` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2500` | notes=[infra] Merging main into a curation branch can silently revert main's warn-only Class S artifacts (docs/api/v1/trending/**); no guard catches it
- `issue#2499` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2499` | notes=[infra] review_meta_close.py: stage allowlist diverges from CLAUDE.md curation artifact list; check flags main's incoming founder/handovers files as leaks mid-merge
- `issue#2498` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2498` | notes=[CLI] gaia dev docs (build_docs.py write mode) exits 0 when build steps fail, so partial regenerations look successful
- `issue#2497` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2497` | notes=[CI] Release bump classifier reads only main's HEAD commit message, so feat commits inside merged PRs never produce a minor bump
- `issue#2496` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2496` | notes=[CI] sync-artifacts: RELEASE_PAT is set but fails validation on every run and silently falls back to GITHUB_TOKEN; release PR checks then need manual approval (action_required)
- `issue#2495` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2495` | notes=[CI] Scheduled Upstream Watcher refuses on shared-source sibling suites (garrytan/gstack): legacy fanout writer cannot represent repo_envelope siblings
- `issue#2489` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2489` | notes=Arbor: Hell/Heaven stamps supersede the invocation facets as what Skill Ultra campaigns consume
- `issue#2488` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2488` | notes=Arbor: carry what Skill Ultra needs to keep human-led and publishing skills off a campaign's automatic path
- `issue#2485` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2485` | notes=gaia-image-production skill copy drifts from the canonical gaia-research skill
- `issue#2484` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2484` | notes=Redesign design-intent documentation (Agy docs team)
- `issue#2483` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2483` | notes=Redesign Rive requests R1 to R3 (local Claude team)
- `issue#2482` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2482` | notes=Redesign image assets A1 to A5 (Codex Sol, Terra verifies, Claude stamps)
- `issue#2481` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2481` | notes=Skill Tree redesign: stamped assets, Rive and design docs before wiring
- `issue#2480` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2480` | notes=World Tree layout: 31 Unique skills collapse onto 6 outside anchors, so only 6 black holes can be seen or clicked
- `issue#2464` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2464` | notes=[Website Endgame] Adaptive homepage, Tree experience manifests and semantic design invariants
- `issue#2463` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2463` | notes=[Website Endgame] Blender Tree canon, web export and graph-anchor contract
- `issue#2462` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2462` | notes=[Website Endgame][EPIC] Adaptive multi-Tree Gaia Atlas (Yggdrasil IV default)
- `issue#2454` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2454` | notes=gaia dev build rewrites hundreds of tracked Class S files; ratify freshness error hides stale-catalog cause
- `issue#2453` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2453` | notes=Docs/tooling drift: CONTRIBUTING and CURATION-CORE describe an unwired L4 authorization-envelope route
- `issue#2447` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2447` | notes=Steward: cloud subagent runs must durably persist scan/dispatch/proof/verifier evidence, and fail closed
- `issue#2434` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2434` | notes=steward: reduce full-campaign orchestration overhead through scheduling and coordination
- `issue#2433` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2433` | notes=docs(Claude): clarify API-equivalent cost reporting in CLAUDE.md
- `issue#2431` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2431` | notes=namedSkill schema has drifted from the registry: 472/472 named files fail full schema validation
- `issue#2426` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2426` | notes=Steward #2283 closeout: routable leftovers
- `issue#2420` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2420` | notes=Steward leftover: 64 MiB ledger cap default + durable ledger telemetry (from closed #2393)
- `issue#2419` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2419` | notes=Steward improvement: shared ratchet-gate kit + a prevention gate per repairable debt kind
- `issue#2418` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2418` | notes=Steward improvement: scope re-observation to the change and drop the repo-wide merge freeze
- `issue#2416` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2416` | notes=[Steward][Proposal] Five narrowly scoped deterministic Class A routes and prevention gates
- `issue#2415` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2415` | notes=[Steward][Design] One run, one integration PR: batch Class A and verified Class B safely
- `issue#2405` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2405` | notes=Steward route: browser_sink_risk repair route + sink ratchet gate (renderer trust boundary needs founder design call)
- `issue#2404` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2404` | notes=Steward route: swallowed_exception repair route (allowlist proof + read-only opens)
- `issue#2403` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2403` | notes=RFC: count upstream framework/CLI package downloads as a separate, ungraded evidence category
- `issue#2338` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2338` | notes=Steward workflows upload hidden .gaia paths that upload-artifact@v4 skips
- `issue#2318` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2318` | notes=tech-debt(steward): #1981 closed by an agent under a personal token; Upstream Watcher neither detects nor self-corrects an out-of-band child closure
- `issue#2306` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2306` | notes=tech-debt(curation): implement trustworthy L4 authorization for new-discovery ratify route
- `issue#2305` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2305` | notes=tech-debt(intake): make approved L4 receipts durable beyond Actions artifact retention
- `issue#2301` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2301` | notes=fix(cli): gaia dev list --generic --json must work without generated registry/gaia.json
- `issue#2283` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2283` | notes=[Steward Full][P1] Ledger memory/archival repair + 43 Class C decision queue (Nov 5 Termux)
- `issue#2280` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2280` | notes=[Evidence integrity] Frozen output-skill retains a dead upstream evidence URL: establish historical-link handling
- `issue#2279` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2279` | notes=[Governance][Yggdrasil IV] Reconcile ratification implementation-status header after v9.0.0 release
- `issue#2278` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2278` | notes=[CI] Upstream Watcher fails every scheduled run: open-issue listing 215 vs repository 218 (refusing)
- `issue#2277` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2277` | notes=[CLI] No gaia dev verb can correct a frozen record (no restore or thaw); forced a hand-edit under founder waiver
- `issue#2276` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2276` | notes=Audit: prune garrytan suite breadth to keep the tree curated (future pass)
- `issue#2272` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2272` | notes=CLI tech debt surfaced during October 2026 calibration (#2251 C9)
- `issue#2265` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2265` | notes=Meta report template overflows horizontally at 390px (add_post.py)
- `issue#2263` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2263` | notes=Audit: suite-component repository TM cap (50 per component, META §2.1a)
- `issue#2262` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2262` | notes=November: deferred evidence corrections (ADJ-152, ADJ-179, ADJ-090)
- `issue#2228` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2228` | notes=[upstream:bootstrap] leonxlnx/taste-skill → baseline at v2.1.5
- `issue#2227` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2227` | notes=[upstream] heygen-com/hyperframes → v0.8.216
- `issue#2226` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2226` | notes=[upstream:bootstrap] garrytan/gstack → baseline at v1.91.242.0
- `issue#2203` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2203` | notes=[upstream:bootstrap] garrytan/garrytan → baseline at v1.91.242.0
- `issue#2201` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2201` | notes=Steward: discover qualifying evidence before treating zero-row trust calibration as demotion
- `issue#2194` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2194` | notes=feat(skills): /gaia-monthly-closeout — comprehensive reusable Gaia month-end audit and publication workflow
- `issue#2175` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2175` | notes=P0: Harden bot PR merge authorization before unattended Gaia execution
- `issue#2158` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2158` | notes=[RFC/Pilot] Gaia Economic Orchestration: Pi-first deterministic dispatch, shared context, and verification-aware escalation
- `issue#2152` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2152` | notes=[P2][CLI] Match GitHub repositories case-insensitively in sync-upstream preflight
- `issue#2138` (`open-issue`) | stage=`observation` | disposition=`none` | url=`https://github.com/gaia-research/gaia-skill-tree/issues/2138` | notes=Founder-scoped Steward ruling: evaluate 1★ exception for addy-osmani/api-and-interface-design
- `phase2-1-adversarial-evidence-audit` (`steward-receipt`) | stage=`observation` | disposition=`none` | notes=Phase 2.1 adversarial evidence audit completed across 801 records (ADJ-152, ADJ-179, ADJ-090 appraised).
- `phase2-1-tolerated-calibration-drift` (`steward-receipt`) | stage=`observation` | disposition=`none` | notes=Tolerated calibration drift: 21 items, 0 frozen skipped.
- `phase2-1-timeline-continuity` (`steward-receipt`) | stage=`observation` | disposition=`none` | notes=Timeline continuity: 40 user trees, 483 named skills checked.
- `phase2-3-pr2545-merged` (`steward-receipt`) | stage=`observation` | disposition=`none` | notes=PR #2545 merged at 49f07ec08: 41 zero-delta registry fixes (malformedEvidenceCount dropped 24 -> 3), 10 timeline supersessions; remaining 3 legacy type='github-stars' generic rows (performance-tuning, agent-memory-learning) verified 0.00 TM delta across dependents and queued for Lead decision.
- `phase2-3-pr2546-merged` (`steward-receipt`) | stage=`observation` | disposition=`none` | notes=PR #2546 merged at fda5d2723: removed 3 legacy type='github-stars' generic evidence rows via CLI --index (malformedEvidenceCount reduced from 3 to 0; 0.00 TM/grade/level delta across all 14 affected records).

### Approved Consequences

- None.

## Public-Surface & Projection Parity

- Parity Passed: `True` | Mismatches: `0`
- Checked Surfaces: `docs/graph/ledger/data.json`, `docs/api/v1/leaderboard.json`, `docs/graph/named/index.json`

## Contested Challengers & Human-Gated Holds

- Contested Challengers (No Canonical Penalty): **2**
- Human-Gated Holds (`status=held`): **71**

### Contested Challengers

- `gbrain` — stage `candidate-lead`, disposition `contested-no-penalty`, canonicalPenaltyApplied=`False`
- `addy-osmani` — stage `candidate-lead`, disposition `contested-no-penalty`, canonicalPenaltyApplied=`False`

### Held Human-Gated Boundaries

- `majiayu000/edge-model-compression` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `kishorkukreja/inventory-optimization` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `jpoutrin/create-plugin` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `cis2042/product-design-harness` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `yylo-dev/plan-ledger-tasks-yylo` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `emilkowalski/apple-design` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `emilkowalski/emil-design-eng` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `k-dense-ai/deepchem` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `k-dense-ai/pymc` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `k-dense-ai/pytorch-lightning` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `k-dense-ai/qiskit` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `k-dense-ai/scanpy` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `k-dense-ai/stable-baselines3` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `k-dense-ai/torch-geometric` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `k-dense-ai/transformers` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `laravel/upgrade-laravel-v13` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `pexp13/sentiment-analysis` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `xquik-dev/hermes-tweet` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `google-deepmind/pymol` — boundary `canonical-origin-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `google-deepmind/uniprot-database` — boundary `canonical-origin-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `k-dense-ai/rdkit` — boundary `canonical-origin-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `k-dense-ai/deepchem` — boundary `canonical-origin-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `k-dense-ai/pymc` — boundary `canonical-origin-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `k-dense-ai/pytorch-lightning` — boundary `canonical-origin-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `k-dense-ai/scanpy` — boundary `canonical-origin-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `k-dense-ai/scvi-tools` — boundary `canonical-origin-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `k-dense-ai/stable-baselines3` — boundary `canonical-origin-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `k-dense-ai/torch-geometric` — boundary `canonical-origin-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `mattpocock/engineering` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `mattpocock/productivity` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `mattpocock/misc` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `gsd-build/get-shit-done` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `firecrawl` — boundary `schema-adoption`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `postgres-best-practices` — boundary `schema-adoption`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `supabase` — boundary `schema-adoption`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `react-performance-optimization` — boundary `schema-adoption`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `google-workspace-automation` — boundary `schema-adoption`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `mattpocock-misc` — boundary `schema-adoption`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `transactional-email-resend` — boundary `schema-adoption`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `x-twitter-automation` — boundary `schema-adoption`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `agent-reach` — boundary `schema-adoption`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `framework-upgrade` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `langgenius/frontend-code-review` — boundary `canonical-evidence-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `trailhq/graft` — boundary `canonical-evidence-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `garrytan/cso` — boundary `canonical-evidence-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `mbtiongson1/gaia-wiki-sync` — boundary `canonical-evidence-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `mbtiongson1/gaia-integrity` — boundary `canonical-evidence-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `mattpocock/resolving-merge-conflicts` — boundary `canonical-evidence-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `gooseworks/browser-automation-notte` — boundary `canonical-evidence-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `huggingface/huggingface-llm-trainer` — boundary `canonical-evidence-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `zhaoxuya520/reverse-skill` — boundary `canonical-evidence-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `issue-2261-verified-contributor-intake` — boundary `policy-change`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `issue-2263-suite-cap-audit` — boundary `schema-adoption`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `issue-2276-garrytan-suite-breadth-pruning` — boundary `schema-adoption`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `visual-design-quality-loop` — boundary `schema-adoption`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `multi-platform-agent-research` — boundary `schema-adoption`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `automated-pr-quality-gate` — boundary `schema-adoption`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `scientific-target-discovery` — boundary `schema-adoption`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `agentic-web-extraction` — boundary `schema-adoption`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `relational-database-optimization` — boundary `schema-adoption`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `managed-baas-platform` — boundary `schema-adoption`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `component-ui-performance` — boundary `schema-adoption`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `developer-workflow-utilities` — boundary `schema-adoption`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `.github/workflows/pr-guards.yml` — boundary `policy-change`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `.github/workflows/og-png-regen.yml` — boundary `policy-change`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `.github/workflows/meta-guard.yml` — boundary `policy-change`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `SecretScanSensor (52 historical credential_leak findings)` — boundary `policy-change`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `Wave 2B held rank governance & exceptional cases` — boundary `canonical-rank-mutation`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `Issue #1996 (heygen-com/hyperframes-studio)` — boundary `policy-change`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `ruvnet/dual-mode` — boundary `policy-change`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`
- `src/gaia_cli/origin.py + META.md §4.1` — boundary `policy-change`, status `held`, stage `proposed-canonical-action`, autoApplied=`False`

## System Optimization Audit

| Metric | Count |
|---|---|
| Duplicate Inputs Collapsed | 0 |
| Duplicate Intra-Skill Evidence | 7 |
| Malformed Evidence / Links | 0 |
| Missing Coverage Items | 0 |
| Contested Challengers Held Without Penalty | 2 |
| Human-Gated Holds | 71 |
| Approved Consequences | 0 |

### Pipeline Telemetry & Hotspots

| Signal | Value |
|---|---|
| Queue Throughput | `not-observed` |
| PR Latency (Hours) | `not-observed` |
| Repeated Work Count | `7` |
| Agent Fanout Count | `not-observed` |
| Tokens Observed | `not-observed` |
| Duration (Seconds) | `not-observed` |
| Failure Hotspots | `human-gated-holds (71 held item(s))`, `contested-challengers (2 isolated without penalty)` |

### Prioritized Optimization Recommendations

- **[P1] `safe-automation-refactor`** (`humanGated=False`): **Collapse normalized trailing-slash and alias duplicates at intake** — Detected 0 duplicate input(s) and 7 intra-skill duplicate evidence row(s); canonicalize URLs and evidence aliases earlier.
- **[P1] `policy-or-schema-gate`** (`humanGated=True`): **Review and ratify or close held human-gated proposals** — 71 proposal(s) remain held at human-gated boundaries; require explicit maintainer/founder approval and never automate boundary sign-off.
- **[P2] `policy-or-schema-gate`** (`humanGated=True`): **Adjudicate contested challenger leads via ev-pipeline and gaia-audit** — 2 challenger lead(s) remain isolated at contested-no-penalty pending verified benchmark/evidence review.
- **[P3] `safe-automation-refactor`** (`humanGated=False`): **Reuse immutable inventory and snapshot digests across --resume runs** — Cache verified content and inventory digests in checkpoint.json to avoid re-hashing unchanged canonical trees on post-cutoff finalization.
- **[P3] `policy-or-schema-gate`** (`humanGated=True`): **Address deferred Issue #1353 pre-ingest discovery coverage gap** — Pre-ingest packets and seed provenance remain deferred under RFC3 §3.7 / GAP9 pending explicit schema and governance adoption.

## Commands, SHAs & Known Limits

- Source SHA: `3bc5241b1f0a1f0d53cb43f15c0a5a4a2c8c9dcd` (Snapshot Verified: `True`)
- Head Commit Timestamp (UTC): `2026-11-28T08:30:34Z`
- Generator Code SHA: `3bc5241b1f0a1f0d53cb43f15c0a5a4a2c8c9dcd`
- Inventory Digest: `5b18f860319c85eaaea84ff3ff31141bac24dd2383c474fea9971ff760a56248`
- Actual Wall-Clock (UTC): `2026-11-28T08:31:15Z` | Clock Override Applied: `False`
- Reproduction Command: `python3 -m scripts.monthly_closeout run --month 2026-11 --repo-root . --out-dir founder/reports/november-closeout-2026-11/meta --mode read-only --baseline founder/reports/november-closeout-2026-11/meta/inputs/baseline-2026-10.json --inputs founder/reports/november-closeout-2026-11/meta/inputs/inputs-2026-11.json --source-sha 3bc5241b1f0a1f0d53cb43f15c0a5a4a2c8c9dcd` (Result: `verdict=pass-provisional`, `cutoffStatus=provisional`, `exit=0`)
- Validate Ledger Command: `python3 -m scripts.monthly_closeout validate-ledger --ledger founder/reports/november-closeout-2026-11/meta/closeout-ledger.json` (Result: `PASS (exit 0)`)
- Pre-Ingest Coverage Limit (Issue #1353): Discovery-to-ingest artifacts (`registry-for-review/discovery-packets/`, `evidence/seeds/`, `registry/provenance/`) remain deferred/blocked under RFC3 §3.7 / GAP9 and are outside this post-ingest sweep.

## References

[1] Gaia Issue #2194 — Monthly Closeout Skill & Deterministic Ledger Contract.
[2] Gaia Issue #1353 — Deferred Pre-Ingest Audit Coverage (RFC3 §3.7 / GAP9).
