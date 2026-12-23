# G17 meta sweep — 2026-12-16 (mid-month calibration packet)

**Mode:** read-only appraisal. Nothing in `registry/` was mutated. **Base:** `origin/main` @ `f4884fbe`.
**Review surface:** claude.ai Artifact "December calibration packet" (https://claude.ai/artifact/7toSfYDEXvZdLyom4RPcQA, private) (owner-only `db` writes, collection `decisions`; nothing pre-selected). A local copy of the page is `calibration-packet.html`. **Machine-readable receipt:** `findings.json`.

## Verdict

No star level is proposed to move. Four non-frozen named skills have a stored level that disagrees with their computed grade:

| Skill | Stored | TM / grade | Why no card |
|---|---|---|---|
| `emilkowalski/apple-design` | 2★ | 129.67 A | HOLD-007: the founder's 2026-12-01 clarification, read by the Lead as no change, both stay 2★ standalone (CAMPAIGN.md). 4★ is refused anyway (Unique needs bucket Origin; `leonxlnx/taste-skill` 4★ holds it). |
| `emilkowalski/emil-design-eng` | 2★ | 129.67 A | HOLD-008, same ruling |
| `jpoutrin/create-plugin` | 2★ (published 1★) | 7.14 ungraded | HOLD-003, 2026-11-30: retain stored 2★ |
| `pexp13/sentiment-analysis` | 1★ awakened | 126.07 A (inherited only) | Raise refused: no blob link, awakened status |

Six items no ruling covers yet are packet cards. Each card shows the exact command for each option:

1. `firecrawl/firecrawl-build-scrape` (web-scrape, 4★, Origin). The grade is A only because of a `repo-own` row on the product repo `firecrawl/firecrawl`; without that row the skill is B (96.87). Recommendation: hold for a ruling on product-repo `repo-own`.
2. `safishamsi/graphify` (knowledge-graph-build, 5★, Origin). 5★ rests on an arXiv row recording 500 citations for a July 2026 preprint; without it the skill is A (218.14). The stars row's notes (68,766) disagree with its value (122,926), but that does not change the grade. Recommendation: hold for re-verification.
3. `mattpocock/tdd` (test-driven-development, 3★). B (50.00) depends on a 2026-06-20 self-attestation row on a suite component. Recommendation: keep (legacy row, engine-compliant).
4. `mattpocock/setup-pre-commit` (guardrails, 2★). The install link returns 404 and the file appears removed upstream. Recommendation: hold for the bounded probes, then freeze.
5. `yonatangross/rag-retrieval` (rag-pipeline, 1★). Same as card 4.
6. `ruvnet/dual-mode`. HOLD-084 asked for this case dossier: superseding three reconciled placeholders makes the user-tree chart match the registry. Recommendation: supersede.

The Origin effect is "no change" on every card under every option.

## Coverage (what ran, how)

- `gaia dev docs` on a clean `main`, then `python scripts/build_docs.py --check` reported "Documentation is up to date". All other diffs were timestamp-only and were reverted.
- 13 deterministic dimensions: `python scripts/run_meta_sweep.py`. Its output was copied out and the overwritten tracked report restored (see #2701).
- Rank appraisal of all 468 named skills: engine `computeTrustMagnitude` / `computeOverallTrustGradeFromSkill` over `buildMergedSkillMap`, targets and gates from `TrustCalibrationDriftSensor._targetFor` / `_CalibrationGateProbe`. This matches `gaia steward scan` (4 `trust_calibration_drift` items). 781 evidence rows, 28 frozen skills observed only.
- Install links: 364 non-frozen `blob/` links checked by HTTP HEAD on `raw.githubusercontent.com`; 362 returned 200 and 2 returned 404. Whole tree: 0 `tree/` links, 0 contradictory `installable: false`, 0 non-suite 3★+ skills without a link.
- Timelines: `scripts/validate_timelines.py` passes (232 owned skills). `scripts/trace_timeline.py --all` finds no drift and one supersession candidate.
- Evidence pipeline: Phase 2B `evidence/scripts/verify_benchmark_sources.py --check` found 1 row and 0 blockers. The adversarial pass flagged 76 rows; the 3 grade-affecting rows are in the cards.
- An independent focused audit (`/gaia-audit` method, by a separate agent that did not run the sweep) re-checked 5 skills. It agreed with the numbers and raised the graphify arXiv count.

## Not verified (sanitized blockers)

- Live GitHub star counts and arXiv citation counts. This cloud session's GitHub API access is scoped to Gaia repositories, and arxiv.org is unreachable. Star verification (ev Phase 2) was therefore not performed; it is needed for cards 1–2 before any demotion.
- No Jev live advice (not provisioned). Semantic judgments in the cards are the agent's, labelled as recommendations.
- Generated evidence-lake outputs were not produced or committed.

## Repairs

None were needed. No moved links could be located (both 404s look like removals, not moves), and there were no `tree/` URLs, no installable contradictions and no timeline gaps. No `review/meta/` branch was opened.

## Tooling issues filed

- #2700 — the `trust-calibration-drift` sensor emits `trust_stamp_stale` for all 20 frozen skills, with a restamp command the CLI refuses.
- #2701 — `run_meta_sweep.py` overwrites the 2026-09-04 report in place, ignores CLI args and reports a fabricated 100% adversarial precision.

## Founder choices

_Not yet recorded._ The next run reads the Artifact's `decisions` collection and records the choices here verbatim before acting.
