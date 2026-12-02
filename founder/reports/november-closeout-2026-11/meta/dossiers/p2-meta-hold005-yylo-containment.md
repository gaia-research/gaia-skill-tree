# HOLD-005 — verified external containment, effective TM and decision

**Recommended: ingest this one verified `proxy-containment` row and retain stored 2★, but hold the write for the Lead to resolve the grade/publication change.** No verified reason to change the stored star value: with this row it already matches the TM-supported level. If the founder meant independent real-world usage by “solid evidence,” no such usage was found in this bounded pass.

| | Current | Simulated with proxy row |
|---|---|---|
| Effective TM (generic `project-management` resolved) | 0.0000 | 40.4456 |
| Overall grade | ungraded | C |
| Stored level | 2★ | 2★ |
| Published level | 1★ | 2★ |
| Origin | no | no; `garrytan/daily-task-manager` remains 2★ / TM 49.9 |

## Source and verification

- Owning implementation: `yylo-dev/yylo-skills` at `a4ec0f656e3027000cb934af40bf32bc2094392a`; inspected `skills/plan-ledger-tasks-yylo/SKILL.md` and its README. Existing one-star row remains and scores zero. Generic Hermes material is not attributable evidence for this implementation.
- Exact-name search led to the [external implementation](https://github.com/sickn33/agentic-awesome-skills/blob/ee8ccaad5d3e1ffc7b31dd236e54e0aadf0bba3b/skills/plan-ledger-tasks-yylo/SKILL.md), read with `git show HEAD:skills/plan-ledger-tasks-yylo/SKILL.md` from the cached shallow clone at `ee8ccaad5d3e1ffc7b31dd236e54e0aadf0bba3b`. It contains all seven original numbered planning actions verbatim and credits the original `yylo-dev/yylo-skills` v2.0.1, with added metadata and use/limitation sections. The current upstream adds other guidance; this is a contained older version, not a byte-identical current release. The copied file proves containment, not use or evaluation.
- One live `gh repo view sickn33/agentic-awesome-skills --json nameWithOwner,stargazerCount,isFork,parent,url` on 2026-11-29 UTC returned `stargazerCount: 50557`, `isFork: false`, `parent: null`. External owner is distinct from the contributor and source repo. The simulated pinned blob row passes `check_proxy_containment_policy(..., require_external_stars=True)` and is not a duplicate.
- Proposed row only: `type: proxy-containment`, `source:` exact pinned blob above, `externalStars: 50557`. Notes: contains the attributed v2.0.1 planning workflow as an external collection inclusion; repository stars are not skill usage. Modelled in memory with `computeTrustMagnitude` and `computeOverallTrustGradeFromSkill` over the effective pool; no apply, cache restamp, or calibration ran.

The card says “Find solid evidence. Then dev calibrate. Stored value is wrong.” This evidence changes grade and published rank, but not the TM-supported stored rank. Present the result rather than converting the published clamp into a demotion or quietly changing public rank.
