# Curation Authority Map — Trust Magnitude, effective evidence, gates, appraisal scope

This file is the one place where agent skills and curation docs get Trust Magnitude (TM)
facts. Skills link here and do **not** restate formulas. Each fact below names the code or
policy that owns it. When this map and an owner disagree, **the owner wins**, and this
file is wrong. `tests/test_curation_authority_map.py` checks the tables below against the
live engine and fails on any disagreement. It also fails if a mirrored trust skill brings
back a claim this map has retired.

| Concern | Owner (canonical) | Notes |
|---|---|---|
| TM computation, weights, caps, dedup, plateau, inheritance | `src/gaia_cli/trustMagnitude.py` | `computeTrustMagnitude`, `_scoredEvidenceRows`, `_effectivePool`, `TYPE_WEIGHTS`, `TYPE_CAPS`, `EVIDENCE_TYPE_LAYER_CONTRACT` |
| Benchmark lanes and catalog eligibility | `src/gaia_cli/benchmarkCatalog.py` | `isBenchmarkScoringEligible`, `benchmarkFinalMagnitude` |
| Star levels and their TM gates | `META.md` §1.1, §2, §4 | Enforced in `src/gaia_cli/promotion.py` (`_UNIQUE_GATE_BY_LEVEL`) and the grade-ceiling clamp in `scripts/generateNamedIndex.py` (`GRADE_MAX_STARS`) |
| Review process, L4 human approval | `GOVERNANCE.md` | Manual L4 = topology YAML + decision comment + maintainer `intake:topology-approved` label. One-shot L4 = policy delegation under a founder run grant ([`founder/ONESHOT_RATIFICATION_2026-12-20.md`](../../founder/ONESHOT_RATIFICATION_2026-12-20.md) §IX); it delegates approval, never TM or validation |
| Mutation surface | `gaia dev` verbs and their playbooks (`.agents/skills/dev-calibrate/`) | No hand edits (CLAUDE.md § Programmatic-First Policy) |

## 1. Per-type scoring (engine constants)

`artifact_score = min(raw magnitude, cap) × weight × freshness [× creator × engagement for social-signal] × inherit multiplier (inherited rows only) × plateau factor`.
TM is the sum of artifact scores. Social-signal is hard-capped at 80 in total.

The probe column holds one synthetic row scored on its own, with no generic context. The
values are checked live.

| Evidence Type | Weight | Cap | Inherit multiplier | Raw magnitude | Probe row | Probe TM |
|---|---|---|---|---|---|---|
| github-stars-own | 1.0 | 175.0 | pinned-named | `min(175, 35 × log10(stars/10))`, 0 when stars ≤ 10 | `{"stars": 1000}` | 70.0 |
| repo-own | 0.6 | 60.0 | pinned-named | `commits/200 + contributors² × 2` | `{"commits": 816, "contributors": 2}` | 7.248 |
| arxiv | 1.0 | 100.0 | 0.70 | `citations / 5` | `{"citations": 100}` | 20.0 |
| peer-review | 1.2 | none | 0.30 | `25 × reviewers` | `{"reviewers": 3}` | 90.0 |
| social-signal | 1.0 | 80.0 | 0.35 | `log10(views) × 8`, 0 when views < 1000 | `{"views": 10000}` | 32.0 |
| self-attestation | 0.5 | 10.0 | pinned-named | `10` | `{}` | 5.0 |
| proxy-containment | 1.0 | 160.0 | 0.25 | `externalStars/1000 × 0.8`, 0 when < 10000 | `{"externalStars": 20000}` | 16.0 |
| verifier-attestation | 1.5 | none | pinned-named | `30 × verifiers`; deranked verifier → excluded (null) | `{"verifiers": 1}` | 45.0 |
| npm-downloads | 0.9 | 150.0 | pinned-named | `min(150, 30 × log10(downloads/100))`, 0 when ≤ 100 | `{"downloads": 10000}` | 54.0 |
| engagement | 0.7 | 60.0 | 0.25 | `min(60, 15 × log10(likes + 3 × comments))`, 0 when ≤ 1 | `{"likes": 100}` | 21.0 |
| benchmark-result | 1.4 | 100.0 | 0.15 | catalog-gated: percentile or normalized score × lane (verified 2×, reported 1×, else 0) | catalog-gated | n/a |
| fusion-recipe | 0.0 | none | pinned-named | structural only, always 0 TM (Fusion Score is separate and informational) | `{"gradedOriginCount": 5}` | 0.0 |

Rules the engine applies and skills must not contradict:

- **Same-source dedup is within type.** `_dedupeSameSource` keys rows on `(evidence type, canonical URL)`. A `github-stars-own` row and a `repo-own` row at the same URL are different keys, and **both count**. Two rows of the *same* type at the same URL collapse, and the higher one wins.
- **Declared repository lineage (founder ratification 2026-12-01, HOLD-037; RFC #2567, lineage rule only).** A declared rename or successor whose public archive is still reachable counts as **one source** with the archive: `github-stars-own` rows from any repository in the record's `repositoryLineage` share one dedup key (`sourceKey`), and the higher row is kept. On a suite component, every lineage repository is suite-root evidence, so the 49.9 TM cap below applies across the lineage after a rename. Only `gaia dev lineage` writes the declaration (approval reference, plus the date and receipt of the reachability check); the engine makes no network call and has no star threshold. Nothing else changes: `repo-own` rows keep their `(type, canonical URL)` key, and records without a declaration score exactly as before. Diminishing returns across distinct repositories and a same-repo sibling cap (the rest of RFC #2567) stay open for Yggdrasil V.
- **There is no repository-count divisor.** `skillCountInRepo` is recorded provenance and part of `computeTrustMagnitudeInputHash`. It never divides a score; the old repository-count discount retired with the #1705 logarithmic curve.
- **Suite-component repository cap.** A component's shared suite-root `github-stars-own` + `repo-own` contributions are bounded to 49.9 TM together (`SUITE_COMPONENT_REPOSITORY_CAP`), just below the inclusive Grade B floor, so the inherited baseline alone grades C (founder ruling 2026-11-08, RFC #2148).
- **Plateau.** A stackable type scores its rows in descending order, at factors such as 1.0 / 0.5 / 0.25. Rows past the type's max-row count score 0 (`_PLATEAU_CONFIG`).
- **Freshness** decays only `benchmark-result`, `social-signal` and `peer-review` with `lastVerified`.

## 2. Effective evidence and appraisal scope

A named skill's TM is computed over its **effective pool**: its own rows plus the eligible
generic-layer rows of its `genericSkillRef` node (`_effectivePool`). Flexible types are
inherited at their multiplier. Pinned-named types are never inherited.

Every appraisal states its scope and generic-resolution status:

| Scope | What was summed | Generic resolution | May be called final? |
|---|---|---|---|
| `named-own/proposal` | only the proposal's own rows (e.g. `trust_appraise.py --repo`) | `not evaluated` | **No.** It is a partial total, never the effective named TM |
| `generic` | a generic node's own rows | `not applicable` | Yes, for the generic node |
| `effective named` | own rows plus resolved generic inheritance | `resolved` | Yes |
| `named-own` (generic ref unresolved) | own rows; the `genericSkillRef` did not resolve | `not evaluated` | **No** |

Missing generic context reads **"not evaluated"**. Never write "inheritance disallowed". Later
generic academic backing still counts when it is inherited, even though it does not prove
implementation usage.

Worked examples (synthetic and offline; checked live):

| Scenario | TM |
|---|---|
| named `example/tool`, own `repo-own` (commits 816, contributors 2), scope `named-own` | 7.248 |
| same skill, generic `arxiv` (citations 100, layer generic) resolved, scope `effective named` | 21.248 |
| `github-stars-own` (stars 1000) and `repo-own` at the same repository URL (cross-type) | 77.248 |
| `github-stars-own` (stars 1000) with `skillCountInRepo` 50 | 70.0 |

## 3. Grades and star gates

| Overall Trust Grade | TM floor | Extra condition | Max star level (clamp) |
|---|---|---|---|
| S | 250.0 | ≥ 3 distinct scoring types and an eligible independent witness (`benchmark-result`, `verifier-attestation`, or `peer-review` graded ≥ A) | 6 |
| A | 100.0 | — | 4 |
| B | 50.0 | — | 3 |
| C | 20.0 | — | 2 |
| ungraded | below 20.0 | — | 1 |

- **4★ strictly requires grade A (TM ≥ 100).** B is not enough at 4★, even "in practice". It caps a skill at 3★ (META.md §1.1). 5★ requires S (TM ≥ 250). 6★ adds the Apex gate (Suite, §4.3) or the Unique Impossible gate (Unique, §4.4).
- **Frozen skills are exempt from the clamp** (`gaia_cli.frozen.frozenIds`, passed as `frozen=True` to `clampLevelToGrade` and `publishedLevelNumber`). They publish their stored level on the named index, ledger, leaderboard and API, and can compete for Origin at that level if named and at least 2★ (META §4.1). Only their locked TM and grade show as recorded (founder ruling 2026-11-03). `tests/test_frozen_skills.py` guards this.
- TM is the only numeric promotion gate; there is no per-star evidence-class floor. The Star Bar (verified `links.github` blob at 3★+, live non-seed evidence at 4★+) is checked separately in META.md §2.

## 4. Persistence: computed, not hand-written

- TM and the Overall Trust Grade are **computed** by the engine.
- `trustMagnitude`, `overallTrustGrade` and `trustMagnitudeInputHash` may appear in named-skill frontmatter. They are a **hash-signed cache** written only by `gaia dev calibrate-trust-magnitude` (playbook: `.agents/skills/dev-calibrate/`). `scripts/generateNamedIndex.py` trusts the cache only when the stored hash matches the current inputs; otherwise it recomputes.
- Never hand-edit those fields, and never add or recommend a separate write-back helper. A stale cache is refreshed through the CLI verb.
- First stamp (#2744): a new named record has no stamp, and `gaia dev validate` rejects it. `gaia dev calibrate` writes the first one, through that same verb, when none of the three fields exists. It never refreshes an existing stamp, even a stale or partial one.
- Event-driven refresh (founder ruling 2026-11-06, #1642): `gaia dev evidence` and `gaia dev rm-evidence` restamp, through that same verb, only the skills whose computed TM the write moved, and only when the computed grade still agrees with the stored star level and the refresh would not rewrite the stored grade (`--recomputation-only`; owner: `src/gaia_cli/trustRestamp.py`, with `require_operator` and the canonical transaction lock enforced at the writer and at the restamp body, a partial stamp without a grade held rather than given one, unfingerprintable skills held and reported, and a from-disk re-verification). Frozen skills are skipped and no star level is ever written. Periodic reconciliation is the Steward `trust_stamp_stale` sensor (which skips frozen skills too: their stamp is the locked TM/grade, #2700) plus `gaia dev calibrate-trust-magnitude --all --recomputation-only`.
- Raw inputs (`stars`, `commits`, `contributors`, `citations`, `views`, `reviewers`, `percentile`, …) are the persisted evidence inventory.

## 5. Metric provenance and claim status

- **`repo-own` measures the repository.** It uses repository-wide metrics at the repository root URL. Installability (a verified `links.github` skill-file `blob/` URL) is a separate fact. Path-specific history may be added as context, and it never silently replaces repository-wide metrics.
- **A contributor-contribution sum is not a unique-commit count.** GitHub's `repos/{repo}/contributors` returns per-contributor `contributions` on the default branch. Their sum is one measurement; unique reachable commits on a ref are another. A report that feeds the sum into the engine's `repo-own.commits` input labels it as `contributorContributionSum` with status `inferred`, and never as plain "commits".
- Every reported metric or draft assertion carries a status:

| Status | Meaning | Required provenance |
|---|---|---|
| `verified` | observed in this run by a reproducible method | `method` and `repro` (command or fixture) plus collection time |
| `reported` | stated by a source that was not re-observed | `source` |
| `inferred` | derived from another measurement (e.g. contribution sum used as a commit input) | `method` naming the derivation |
| `unknown` | none of the above | — |

A claim without `repro` provenance cannot be exported as `verified`; export downgrades it
(`gaia_cli.curationCheckpoint.exportClaims`).

## 6. Resumed curation: current-state checkpoint

A resumed curation run reads a compact checkpoint, not raw history:
- active blockers
- resolved blockers, each with its resolution evidence
- source revisions

`gaia_cli.curationCheckpoint.activeBlockers` applies the rule:
- An open blocker stays active.
- A resolved blocker that has resolution evidence stays resolved, unless a **fresh failing check** with the same `checkId` re-raises it. It then comes back as `regressed`, carrying the fresh evidence.
- A resolved blocker without resolution evidence is not trusted and stays active.

## Social versus proxy eligibility

- **`social-signal` admits both first-party and third-party demonstrations (#2473).** Public videos, walkthroughs, talks, and posts by either the skill's author/maintainer or an external creator are eligible (`creatorMultipliers.sameAsAuthor: 1.0`, `publishCooldownDays: 0` in `registry/schema/meta.json` and `docs/api/v1/evidence-types.json`).
- **Relevance, provenance, view floor, and caps remain mandatory.** A `social-signal` source must substantively demonstrate or evaluate the target skill (unrelated channel uploads or generic promotional videos are rejected), record provenance (`creatorRelation: first-party | third-party` and `relevanceNote`), meet the 1,000-view floor (`views < 1000` scores 0 TM), and obey `(type, canonical URL)` dedup, the per-creator 3-row `1.0 / 0.5 / 0.25` plateau (`byCreator` in `src/gaia_cli/trustMagnitude.py`; rows without `creator` collapse into `_unknown`), and the 80.0 TM hard cap per skill.
- **`proxy-containment` is strictly external (#2473).** A `proxy-containment` row requires genuine containment in a qualifying external, non-first-party project (`externalStars >= 10000`) whose GitHub `owner/repo` is distinct from the skill's `contributor`, `links.github`/`links.repo`/`canonicalRepo`, and `suiteRef` repository (`gaia_cli.validate.check_proxy_containment_policy`). Setting `unverified: true` never waives external ownership or the 10,000-star floor.
- **No synthetic `self-attestation` to clear suite caps.** Never fabricate or attach a `self-attestation` row solely to push a suite component past the 49.9 TM shared-repository baseline cap (`SUITE_COMPONENT_REPOSITORY_CAP`).

## Freshness mechanisms

- **No 30-day publication hold on `social-signal` (#2473).** Ordinary curation has no publication waiting window (`publishCooldownDays: 0`). Newly published first-party and third-party demonstrations can be curated and ingested immediately once verified.
- **Four separate freshness mechanisms (never conflate):**
  1. **TM freshness decay (`src/gaia_cli/trustMagnitude.py`):** Annual score decay from `lastVerified` applied only to `benchmark-result` (50%/yr), `social-signal` (50%/yr), and `peer-review` (25%/2yr).
  2. **Curation assessment-receipt freshness (`gaia dev prefill` / `gaia dev ratify`):** Verifies that an advisory principles receipt matches current candidate source bytes and the live generic catalog.
  3. **Frontier / Challenger observation timestamps (`docs/architecture/ecosystem-intelligence.md`):** Record when external ecosystem leads were observed; they never impose a publication cooldown on canonical evidence ingestion.
  4. **Steward discovery age labels (`founder/steward/routines/trust-evidence-gap.md`):** Descriptive age classes (`fresh` ≤ 365d, `aging` ≤ 1095d, `stale` > 1095d) in read-only gap-discovery receipts (`gaia_cli.steward.evidencediscovery`); they are never an admission or cooldown gate.
- **Precedence:** Active codified policy in `META.md`, `GOVERNANCE.md`, `registry/schema/meta.json`, and this authority map supersedes historical draft clauses in `founder/handovers/done/G7_TRUST_TAXONOMY_RFC.md` (§2.11).

## Banned claims (retired; the agreement test rejects them)

- "`github-stars-own` and `repo-own` at the same URL are deduped."
- "`skill_count_in_repo` / `skillCountInRepo` divides" a score; "mothership discount".
- "4★ may hold at B / TM ≥ 50", or "A is merely the norm" for 4★.
- Any helper that writes `trustMagnitude` / `overallTrustGrade` outside `gaia dev calibrate-trust-magnitude`.
- An own-only proposal total presented as final effective named TM.
- "`social-signal` is from external creators only" / "`sameAsAuthor: 0`".
- "`social-signal` has a 30-day publish cooldown" / "`publishCooldownDays: 30`".
- First-party repository URLs counted as `proxy-containment`, or synthetic `self-attestation` added to clear the 49.9 TM suite-component cap.
