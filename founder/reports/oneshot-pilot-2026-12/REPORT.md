# One-shot pilot — five upstream repositories (preview)

**RFC:** #2723 · **Implementation:** #2722 · **Intake anchor:** #2725 · **Run:** `oneshot-009d5d56b4bc`
**Mode:** preview (no GitHub writes, no registry mutation). The founder is settling these five live; the
founder-locked L4 decisions on #2725 are used here as the run's decisions, recorded with authority
"preview only". The live end-to-end batch is a separate one-shot run against #2725.

## Invocation (exact)

```
gaia dev oneshot plan https://github.com/mankidev/antialgorithm https://github.com/scrolltide/ai-studio-skill \
  https://github.com/Aaryan1524/Visualize https://github.com/fahniazz/claude-shorts-skills \
  https://github.com/danielwh2/ply2d --issue 2725 --candidates candidates.json
gaia dev oneshot decide oneshot-009d5d56b4bc <candidate> --decision <D> --rationale "..." [--generic ID | --proposal JSON]
gaia dev oneshot status oneshot-009d5d56b4bc
```

A live run adds `--apply` to `plan` and then records the grant
(`gaia dev oneshot grant oneshot-009d5d56b4bc --invocation '/gaia-full-pipeline --oneshot …' --apply`).

## Steps demonstrated

| Step | Result |
|---|---|
| 1 Declare | 5 sources normalised; content-addressed run ID `oneshot-009d5d56b4bc` (same sources → same run) |
| 2 Search | registry: no existing entry references any source; issues: #2725 (open, `intake`) matches by source, plus the RFC issues #2722/#2723 that only mention them |
| 3 Issue | **would-adopt #2725** (validated open + `intake`); no duplicate intake issue planned |
| 4 Retrieve | 8 real `SKILL.md` files at pinned HEADs (1+1+1+4+1); SHA-256 and `blob/` URLs recorded; lexical top-5 per candidate |
| 5 Forecast | canonical engine over own rows, claim-labelled (below) |
| 6 Decide | 8/8 accounted: 6 MAP, 2 NEW_GENERIC (both flagged for independent adversarial check) |
| 7–10 | not run in preview (live run on #2725) |

Pinned sources: antialgorithm `c40b602`, ai-studio-skill `c8f31ea`, Visualize `b4811cf`, claude-shorts-skills `e744eb1`, ply2d `d375859`.

## Candidates, decisions and advisory forecasts

Forecast scope `named-own/proposal`, generic resolution `not evaluated`: **not canonical TM**. "verified" uses only
`github-stars-own` (stars read 2026-12-19T19:30Z through the founder's GitHub connector); "provisional" adds
`repo-own` from full git history (commit count; distinct non-bot author emails as a contributor proxy, status `inferred`).

| Candidate | Source | Locked decision | Lexical top-3 (hint) | Verified TM / grade / cap | Provisional TM / grade / cap | Shared-repo siblings |
|---|---|---|---|---|---|---|
| `aaryan1524/visualize` | `aaryan1524/visualize` | MAP → `interactive-mechanism-illustration` | vision-qa (0.058), image-caption (0.0469), data-visualize (0.0462) | 82.87 / B / ≤3★ | 84.847 / B / ≤3★ | 0 |
| `danielwh2/sprite-stacking` | `danielwh2/ply2d` | NEW_GENERIC → `layered-sprite-construction` | design-source-import (0.0345), computer-use (0.0323), browser-control (0.0309) | 86.089 / B / ≤3★ | 91.045 / B / ≤3★ | 0 |
| `fahniazz/captions` | `fahniazz/claude-shorts-skills` | MAP → `video-captions` | real-time-voice-assistant (0.0484), video-captions (0.0377), text-to-speech (0.037) | 68.978 / B / ≤3★ | 104.978 / A / ≤4★ | 3 |
| `fahniazz/cartoon-3d-short` | `fahniazz/claude-shorts-skills` | MAP → `video-composition` | registry-entry-audit (0.0303), code-review-pipeline (0.0227), requirements-analysis (0.0222) | 68.978 / B / ≤3★ | 104.978 / A / ≤4★ | 3 |
| `fahniazz/minecraft-shorts` | `fahniazz/claude-shorts-skills` | MAP → `video-composition` | event-attendance-metrics (0.029), dual-mode (0.0274), x-twitter-automation (0.027) | 68.978 / B / ≤3★ | 104.978 / A / ≤4★ | 3 |
| `fahniazz/minecraft-story` | `fahniazz/claude-shorts-skills` | MAP → `video-composition` | video-captions (0.029), auto-review (0.0267), prd-generation (0.0157) | 68.978 / B / ≤3★ | 104.978 / A / ≤4★ | 3 |
| `mankidev/antialgorithm` | `mankidev/antialgorithm` | NEW_GENERIC → `creative-divergence` | design-source-import (0.0519), ui-audit (0.0506), cloud-platform-management (0.0476) | 79.676 / B / ≤3★ | 115.676 / A / ≤4★ | 0 |
| `scrolltide/scrolltide-ai-studio` | `scrolltide/ai-studio-skill` | MAP → `scroll-world` | scroll-driven-web-design (0.0933), scroll-world (0.0758), e2e-testing (0.0556) | 77.538 / B / ≤3★ | 78.75 / B / ≤3★ | 0 |

## Findings

1. **Issue-first works with an existing anchor.** The run adopts #2725 instead of opening a second intake. The
   first version had no adoption path (it would have planned a new issue because #2725 carries no run marker);
   `--issue` was added and tested during the pilot.
2. **Lexical retrieval is only a recall hint.** It ranked the locked generic first for none of the 8, but placed it in the top 3
   for scrolltide (`scroll-world` #2) and captions (`video-captions` #2). It is useless for the video and sprite
   skills (top hits like `registry-entry-audit`). Semantic `gaia dev prefill` stays mandatory; the lead's judgement decides.
   Scrolltide confirms the founder's note: the higher-scoring `scroll-driven-web-design` is not the selected bucket.
3. **Shared repository evidence is visible, not divided.** The four claude-shorts skills get identical repository rows
   (no repository-count divisor in the engine). The ledger now flags `sharedRepositoryWith` so the lead does not
   read them as four independent validations.
4. **The forecast's A/4★ ceilings rest on an inferred row.** With verified rows only, every candidate is grade B (≤3★).
   The provisional A for antialgorithm and the claude-shorts skills depends on the `repo-own` contributor proxy
   (9 and 8 authors). Calibration must use canonically ingested evidence, not this forecast.
5. **Licence:** ai-studio-skill reports `NOASSERTION` (custom terms). Its locked decision stands, but the live run
   must verify the instructions/templates/assets licence before ingest (exception if restrictive).
6. **Retrieval route:** `gh api` to the five upstream repos is outside this session's GitHub scope (403). Anonymous
   git (sources, history) plus the founder's Composio GitHub connector (stars, licence) covered it. A proxy route through
   a third-party JSON service was refused and not used.

## Measured overhead

| Item | Measurement |
|---|---|
| `plan` (5 sources, 8 candidates: search, adopt check, registry scan, topology, forecast, ledger) | 2.35 s wall, 0 model calls |
| 8 `decide` calls | deterministic CLI, < 1 s each |
| Upstream discovery (mechanical tier subagent, partial due to the API scope) | 14 tool calls, ~125k tokens, 78 s |
| Founder interactions during the run | 0 (decisions came locked on #2725) |

Receipt chain: intact; last digest `9eada906…` (`ledger.preview.json`).
