"""Tests for G7 Trust Magnitude (Phase 1.5 I2).

Covers RFC §2-§4 + §10 with delta §A/§B amendments.
"""

from __future__ import annotations

import datetime
import math

import pytest

from gaia_cli.trustMagnitude import (
    GRADE_A_FLOOR,
    GRADE_B_FLOOR,
    GRADE_C_FLOOR,
    GRADE_S_FLOOR,
    SUITE_COMPONENT_REPOSITORY_CAP,
    TYPE_WEIGHTS,
    checkAGradedOriginsGte5,
    checkApexPromotionPrSigned,
    checkCrossOrgVerifier,
    checkDepth2OnlyReachableGte1,
    checkDirectNestedSuiteGte1,
    checkOverallGradeS,
    checkSourceTenureDaysGte180AorS,
    checkSystemWideCap,
    computeArtifactScore,
    computeArtifactScoreOrNone,
    computeOverallTrustGrade,
    computeOverallTrustGradeFromSkill,
    computeRowArtifactScores,
    computeTrustMagnitude,
    computeTrustMagnitudeInputHash,
    computeTrustMagnitudeByType,
    enforceAntiAutoMint,
    explainTrustMagnitude,
    isSuiteApex,
    passesSuiteApexGate,
)
from gaia_cli.promotion import _passes_rank_floor


def _verified_benchmark_row(**overrides):
    row = {
        "type": "benchmark-result",
        "benchmarkId": "humaneval@v1.0",
        "score": 0.75,
        "unit": "pass@1",
        "runAt": "2026-07-06T10:44:08Z",
        "provenance": "ci-reproduced",
        "attestor": "https://github.com/gaia-research/gaia-skill-tree/actions/runs/1@abc1234",
        "datasetHash": "a" * 64,
        "benchmarkInputHash": "b" * 64,
        "percentile": 90,
    }
    row.update(overrides)
    return row


# ---------------------------------------------------------------------------
# Batch A: Per-type magnitude (10 tests, one per RFC §2 evidence type)
# ---------------------------------------------------------------------------


def test_fusion_recipe_is_structural_provenance_with_zero_tm():
    """Yggdrasil III retains fusion rows but fixes their TM contribution at zero."""
    row = {"type": "fusion-recipe", "origins": ["a", "b", "c"]}
    assert computeArtifactScore(row) == 0.0
    assert computeArtifactScoreOrNone(row) == 0.0


def test_fusion_recipe_type_weight_is_zero():
    """fusion-recipe must have an explicit 0.0 weight in TYPE_WEIGHTS —
    Yggdrasil III fixes its TM contribution at zero because structure is
    reported separately as the informational Fusion Score, never as a Trust
    Magnitude input. A non-zero weight here would silently re-couple
    structure into Trust Magnitude; this is a stronger guard than an
    absence check, since it catches both "key missing" and "key non-zero".
    """
    assert "fusion-recipe" in TYPE_WEIGHTS
    assert TYPE_WEIGHTS["fusion-recipe"] == 0.0


def test_github_stars_own_magnitude_basic():
    """Yggdrasil III (#1705): m = min(175, 35 * log10(stars / 10)). weight=1.0."""
    row = {"type": "github-stars-own", "stars": 5000}
    score = computeArtifactScore(row)
    # 35 * log10(500) = 35 * 2.69897 = 94.46395...
    assert score == pytest.approx(35.0 * math.log10(500.0))


def test_proxy_containment_below_threshold_returns_zero():
    """RFC §2.4: external stars < 10000 contributes 0."""
    row = {"type": "proxy-containment", "externalStars": 5000}
    assert computeArtifactScore(row) == 0.0


def test_proxy_containment_above_threshold_scales():
    """RFC §2.4: m = (externalStars/1000)*0.8. weight=1.0."""
    row = {"type": "proxy-containment", "externalStars": 20000}
    # 20000/1000=20; *0.8 = 16; weight 1.0 = 16
    assert computeArtifactScore(row) == pytest.approx(16.0)


def test_verifier_attestation_magnitude_per_verifier():
    """RFC §2.5: m = 30 * verifiers. weight=1.5."""
    row = {"type": "verifier-attestation", "verifiers": 2}
    # 30*2=60; weight 1.5 => 90
    assert computeArtifactScore(row) == pytest.approx(90.0)


def test_benchmark_result_magnitude_verified_lane_uses_percentile_with_2x_cap():
    """#1419: verified benchmark lane doubles base magnitude, then existing cap applies."""
    row = _verified_benchmark_row(percentile=90)
    # 90 * 2 = 180, capped at 100, weight 1.4 => 140
    assert computeArtifactScore(row) == pytest.approx(140.0)


def test_benchmark_result_reported_lane_normalizes_score():
    """#1419: reported rows use normalized score when percentile is absent."""
    row = _verified_benchmark_row(
        benchmarkId="alphaxiv-arxivqa@v1.0",
        provenance="reported",
        unit="pct",
        score=53.3,
        runAt=None,
        datasetHash=None,
        benchmarkInputHash=None,
        percentile=None,
    )
    assert computeArtifactScore(row) == pytest.approx(53.3 * 1.4)


def test_arxiv_magnitude_from_citations():
    """RFC §2.7: m = citations / 5. weight=1.0. cap=100."""
    row = {"type": "arxiv", "citations": 200}
    # 200/5=40; weight 1.0 => 40
    assert computeArtifactScore(row) == pytest.approx(40.0)


def test_peer_review_magnitude_per_reviewer():
    """RFC §2.8: m = 25 * reviewers. weight=1.2."""
    row = {"type": "peer-review", "reviewers": 2}
    # 25*2=50; weight 1.2 => 60
    assert computeArtifactScore(row) == pytest.approx(60.0)


def test_repo_own_magnitude_combines_commits_and_contributors():
    """RFC §2.9: m = commits/200 + contributors^2 * 2. weight=0.6. cap 60."""
    row = {"type": "repo-own", "commits": 200, "contributors": 3}
    # 200/200=1; 3^2*2=18; sum=19; weight 0.6 => 11.4
    assert computeArtifactScore(row) == pytest.approx(11.4)


def test_self_attestation_magnitude_is_constant():
    """RFC §2.10: m = 10 (constant). weight=0.5. cap 10."""
    row = {"type": "self-attestation"}
    # 10 capped at 10, weight 0.5 => 5
    assert computeArtifactScore(row) == pytest.approx(5.0)


def test_social_signal_magnitude_log_views():
    """RFC §2.11: m = log10(views) * 8 if views >= 1000. weight=1.0."""
    row = {"type": "social-signal", "views": 10000}
    # log10(10000) = 4; 4*8=32; weight 1.0 => 32
    assert computeArtifactScore(row) == pytest.approx(32.0)


def test_npm_downloads_below_floor_returns_zero():
    """#1787: downloads <= 100 contributes 0 (no adoption signal below floor)."""
    row = {"type": "npm-downloads", "downloads": 100}
    assert computeArtifactScore(row) == 0.0


def test_npm_downloads_magnitude_scales_logarithmically():
    """#1787: m = min(150, 30*log10(downloads/100)). weight=0.9."""
    row = {"type": "npm-downloads", "downloads": 10000}
    # 30 * log10(100) = 30*2 = 60; weight 0.9 => 54
    assert computeArtifactScore(row) == pytest.approx(60.0 * 0.9)


def test_npm_downloads_magnitude_caps_at_150_raw():
    """#1787: raw magnitude caps at 150 before the 0.9 type weight is applied."""
    row = {"type": "npm-downloads", "downloads": 10_000_000_000}
    assert computeArtifactScore(row) == pytest.approx(150.0 * 0.9)


def test_engagement_below_floor_returns_zero():
    """#1787: likes + comments*3 < 1 contributes 0."""
    row = {"type": "engagement", "likes": 0, "comments": 0}
    assert computeArtifactScore(row) == 0.0


def test_engagement_magnitude_weights_comments_triple_likes():
    """#1787: m = min(60, 15*log10(likes + comments*3)). weight=0.7."""
    row = {"type": "engagement", "likes": 70, "comments": 10}
    # combined = 70 + 30 = 100; 15*log10(100) = 30; weight 0.7 => 21
    assert computeArtifactScore(row) == pytest.approx(30.0 * 0.7)


def test_engagement_magnitude_caps_at_60_raw():
    """#1787: raw magnitude caps at 60 before the 0.7 type weight is applied."""
    row = {"type": "engagement", "likes": 10_000_000, "comments": 10_000_000}
    assert computeArtifactScore(row) == pytest.approx(60.0 * 0.7)


def test_engagement_combined_exactly_one_returns_zero_not_dead_zone():
    """Sandbox review (PR #1792): combined == 1.0 (e.g. a single like) used to
    slip past the `< 1.0` guard and then compute 15*log10(1.0) == 0.0 -- a
    row that "passed" but was worth nothing. The guard is now `<= 1.0` so
    this case is excluded outright, same numeric result but no dead zone."""
    row = {"type": "engagement", "likes": 1, "comments": 0}
    assert computeArtifactScore(row) == 0.0


def test_engagement_negative_likes_does_not_offset_comments():
    """Sandbox review (PR #1792): a hand-authored/ingested row (bypassing the
    CLI pre-flight, which does reject negative --likes/--comments) with a
    large negative `likes` must not cancel out `comments` into a small
    positive `combined` that reads as legitimate engagement."""
    row = {"type": "engagement", "likes": -100, "comments": 50}
    # Without clamping: combined = -100 + 150 = 50 -> nonzero magnitude.
    # With clamping: likes clamps to 0, combined = 0 + 150 = 150.
    assert computeArtifactScore(row) == pytest.approx(min(60.0, 15.0 * math.log10(150.0)) * 0.7)


def test_engagement_negative_comments_alone_clamped_to_zero():
    row = {"type": "engagement", "likes": 0, "comments": -50}
    assert computeArtifactScore(row) == 0.0


def test_npm_downloads_same_source_dedup_is_type_and_url_keyed():
    """#1787/§5.2: dedup key is (type, url) — two npm-downloads rows at the
    same source collapse to the higher-scoring entry, same as every other type."""
    skill = {
        "evidence": [
            {"type": "npm-downloads", "downloads": 1000, "source": "https://npmjs.com/package/x"},
            {"type": "npm-downloads", "downloads": 10000, "source": "https://npmjs.com/package/x"},
        ]
    }
    tm = computeTrustMagnitude(skill)
    assert tm == pytest.approx(60.0 * 0.9)


def test_npm_downloads_and_engagement_at_same_url_do_not_collapse():
    """#1787/§5.2: same-source dedup never collapses across types — a
    npm-downloads row and an engagement row sharing a URL both count."""
    skill = {
        "evidence": [
            {"type": "npm-downloads", "downloads": 10000, "source": "https://example.com/pkg"},
            {"type": "engagement", "likes": 70, "comments": 10, "source": "https://example.com/pkg"},
        ]
    }
    tm = computeTrustMagnitude(skill)
    assert tm == pytest.approx(60.0 * 0.9 + 30.0 * 0.7)


# ---------------------------------------------------------------------------
# Batch B: Repository adoption calibration (3) + same-source dedup (2)
# ---------------------------------------------------------------------------


def test_repo_adoption_single_skill():
    """Yggdrasil III: repository adoption follows log curve without mothership divisor."""
    row = {"type": "github-stars-own", "stars": 4000, "skillCountInRepo": 1}
    assert computeArtifactScore(row) == pytest.approx(35.0 * math.log10(400.0))


def test_repo_adoption_is_not_divided_by_two_skills():
    """skillCountInRepo no longer discounts the shared adoption signal."""
    row = {"type": "github-stars-own", "stars": 4000, "skillCountInRepo": 2}
    assert computeArtifactScore(row) == pytest.approx(35.0 * math.log10(400.0))


def test_repo_adoption_is_not_divided_by_large_skill_count():
    """Large curated suites retain the repository's direct adoption evidence."""
    row = {"type": "github-stars-own", "stars": 4000, "skillCountInRepo": 100}
    assert computeArtifactScore(row) == pytest.approx(35.0 * math.log10(400.0))


def test_same_source_dedup_collapses_duplicate_urls():
    """RFC §5.2: identical canonical URL on same type -> highest wins, only one counted."""
    skill = {
        "evidence": [
            {"type": "github-stars-own", "stars": 1000, "source": "https://github.com/o/r"},
            {"type": "github-stars-own", "stars": 5000, "source": "https://github.com/o/r/"},
        ]
    }
    tm = computeTrustMagnitude(skill)
    # Both same canonical URL; higher (5000 -> 94.46) wins; 1000 dropped.
    assert tm == pytest.approx(35.0 * math.log10(500.0))


def test_same_source_dedup_normalizes_tree_to_blob():
    """Canonical URL normalization: tree/ and blob/ collapse together."""
    skill = {
        "evidence": [
            {"type": "repo-own", "commits": 200, "contributors": 0,
             "source": "https://github.com/o/r/tree/main/x"},
            {"type": "repo-own", "commits": 400, "contributors": 0,
             "source": "https://github.com/o/r/blob/main/x"},
        ]
    }
    tm = computeTrustMagnitude(skill)
    # Higher of (200/200=1) vs (400/200=2); take 2; weight 0.6 => 1.2
    assert tm == pytest.approx(1.2)


@pytest.mark.parametrize(
    "originCount",
    [5, 10, 46],
)
def test_fusion_recipe_scores_zero_regardless_of_origin_count(originCount):
    """The old fusion contribution cap is gone: structural rows never score."""
    row = {"type": "fusion-recipe", "gradedOriginCount": originCount}
    assert computeArtifactScore(row) == 0.0


def test_fusion_zero_is_consistent_across_aggregate_reporting_and_explanation():
    skill = {"evidence": [{"type": "fusion-recipe", "gradedOriginCount": 10}]}

    assert computeTrustMagnitude(skill) == 0.0
    assert computeTrustMagnitudeByType(skill) == {}
    rows = computeRowArtifactScores(skill)
    assert rows[0][1] == 0.0
    explanation = explainTrustMagnitude(skill)
    assert "Trust Magnitude: 0.00" in explanation
    assert "structural provenance retained; TM contribution fixed at 0.00" in explanation
    assert "fusion contribution cap" not in explanation


def test_fusion_provenance_remains_zero_if_legacy_layer_data_is_present():
    skill = {
        "genericSkillRef": "generic-fusion",
        "evidence": [{
            "type": "fusion-recipe",
            "gradedOriginCount": 10,
            "layer": "generic",
        }],
    }
    generic_map = {"generic-fusion": {"evidence": []}}
    assert computeTrustMagnitude(skill, generic_map) == 0.0
    assert "Trust Magnitude: 0.00" in explainTrustMagnitude(skill, generic_map)


# ---------------------------------------------------------------------------
# Batch C: Anti-auto-mint (3) + null-on-derank (2) + diversity (3) + rank-floor (2)
# ---------------------------------------------------------------------------


def test_anti_auto_mint_strips_phantom_rows():
    """RFC §10.14: rows marked _phantom or phantom are stripped."""
    skill = {
        "evidence": [
            {"type": "github-stars-own", "stars": 5000},
            {"type": "verifier-attestation", "verifiers": 1, "_phantom": True},
            {"type": "arxiv", "citations": 100, "phantom": True},
        ]
    }
    cleaned = enforceAntiAutoMint(skill)
    assert len(cleaned) == 1
    assert cleaned[0]["type"] == "github-stars-own"


def test_anti_auto_mint_strips_auto_minted_non_fusion_rows():
    """Only fusion-recipe rows can be auto-derived; auto-minted others get dropped."""
    skill = {
        "evidence": [
            {"type": "verifier-attestation", "verifiers": 1, "autoMinted": True},
            {"type": "fusion-recipe", "origins": ["a", "b"], "autoMinted": True},
        ]
    }
    cleaned = enforceAntiAutoMint(skill)
    assert len(cleaned) == 1
    assert cleaned[0]["type"] == "fusion-recipe"


def test_anti_auto_mint_preserves_real_evidence():
    """Real (non-phantom, non-auto-minted) evidence rows pass through unchanged."""
    rows = [
        {"type": "github-stars-own", "stars": 1000},
        {"type": "arxiv", "citations": 50},
        {"type": "self-attestation"},
    ]
    skill = {"evidence": list(rows)}
    cleaned = enforceAntiAutoMint(skill)
    assert len(cleaned) == 3
    assert cleaned == rows


def test_null_on_derank_excludes_verifier_with_inactive_rank():
    """RFC §10.4 / §5.6: verifierActiveRank=False -> row evaluates to None and is excluded."""
    row = {"type": "verifier-attestation", "verifiers": 2, "verifierActiveRank": False}
    assert computeArtifactScoreOrNone(row) is None
    # The non-or-none variant returns 0
    assert computeArtifactScore(row) == 0.0


def test_null_on_derank_legacy_derank_field_also_honored():
    """Legacy `derank: true` should also evaluate to None."""
    row = {"type": "verifier-attestation", "verifiers": 1, "derank": True}
    assert computeArtifactScoreOrNone(row) is None


def test_diversity_gate_blocks_S_when_only_self_producible():
    """Yggdrasil III fusion cannot promote self-produced repository evidence."""
    skill = {
        "evidence": [
            {"type": "fusion-recipe", "gradedOriginCount": 12},
            {"type": "repo-own", "commits": 1000, "contributors": 5},
            {"type": "self-attestation"},
        ]
    }
    grade = computeOverallTrustGradeFromSkill(skill)
    assert grade == "C"


def test_diversity_gate_S_requires_three_distinct_types():
    """Fusion structural provenance does not count as a third scoring type."""
    skill = {
        "evidence": [
            {"type": "verifier-attestation", "verifiers": 5},  # 225
            {"type": "github-stars-own", "stars": 50000},  # 50
            {"type": "fusion-recipe", "gradedOriginCount": 5},
        ]
    }
    # TM = 275 but only verifier + stars are positive scoring types.
    grade = computeOverallTrustGradeFromSkill(skill)
    assert grade == "A"


def test_diversity_gate_S_passes_with_three_types_and_independent_witness():
    """A positive verifier remains an eligible independent S witness."""
    skill = {
        "evidence": [
            {"type": "verifier-attestation", "verifiers": 4},  # 30*4*1.5 = 180
            {"type": "github-stars-own", "stars": 50000},  # 50*1.0=50, capped 200
            {"type": "arxiv", "citations": 200},  # 40*1.0 = 40
        ]
    }
    # TM = 180+50+40 = 270 with three scoring types and a verifier -> S.
    grade = computeOverallTrustGradeFromSkill(skill)
    assert grade == "S"


@pytest.mark.parametrize(
    "witness",
    [
        {"type": "verifier-attestation", "verifiers": 2},
        _verified_benchmark_row(),
        {"type": "peer-review", "reviewers": 3},
    ],
)
def test_s_accepts_each_positive_eligible_independent_witness_class(witness):
    """Each approved witness class can satisfy S when the rest of the gate holds."""
    skill = {
        "evidence": [
            {"type": "github-stars-own", "stars": 500000},
            {"type": "arxiv", "citations": 250},
            {"type": "repo-own", "commits": 100000, "contributors": 100},
            witness,
        ]
    }
    assert computeTrustMagnitude(skill) >= GRADE_S_FLOOR
    assert computeOverallTrustGradeFromSkill(skill) == "S"


@pytest.mark.parametrize(
    "invalidWitness",
    [
        _verified_benchmark_row(provenance="rejected"),
        {"type": "verifier-attestation", "verifiers": 2, "verifierActiveRank": False},
        {"type": "peer-review", "reviewers": 2, "autoMinted": True},
        {"type": "peer-review", "reviewers": 2, "lastVerified": "2000-01-01"},
        {"type": "peer-review", "reviewers": 1, "grade": "C"},
    ],
)
def test_s_rejects_invalid_phantom_deranked_and_zero_independent_witnesses(invalidWitness):
    """Only a positive, eligible, physically present witness may satisfy S."""
    skill = {
        "evidence": [
            {"type": "github-stars-own", "stars": 200000},
            {"type": "arxiv", "citations": 500},
            {"type": "repo-own", "commits": 100000, "contributors": 100},
            invalidWitness,
        ]
    }
    assert computeTrustMagnitude(skill) >= GRADE_S_FLOOR
    assert computeOverallTrustGradeFromSkill(skill) == "A"


def test_s_rejects_an_inherited_only_independent_witness():
    """A generic-layer benchmark can add TM and diversity but cannot witness S."""
    genericId = "parent-generic"
    generic = {
        "evidence": [_verified_benchmark_row(source="https://bench.example/parent")],
    }
    named = {
        "genericSkillRef": genericId,
        "evidence": [
            {"type": "github-stars-own", "stars": 500000},
            {"type": "arxiv", "citations": 500, "source": "https://arxiv.org/abs/2401.00000"},
            {
                "type": "repo-own",
                "commits": 100000,
                "contributors": 100,
                "source": "https://github.com/named/component",
            },
        ],
    }

    assert computeTrustMagnitude(named, {genericId: generic}) >= GRADE_S_FLOOR
    assert computeOverallTrustGradeFromSkill(named, {genericId: generic}) == "A"
    assert "grade: A" in explainTrustMagnitude(named, {genericId: generic})


def test_fusion_repo_and_stars_cannot_reach_s():
    """Fusion plus own-repository signals is neither a witness nor three scoring types."""
    skill = {
        "evidence": [
            {"type": "fusion-recipe", "gradedOriginCount": 30},
            {"type": "github-stars-own", "stars": 200000},
            {"type": "repo-own", "commits": 100000, "contributors": 100},
        ]
    }
    expected = 35.0 * math.log10(20000.0) + 36.0
    assert computeTrustMagnitude(skill) == pytest.approx(expected)
    assert "fusion-recipe" not in computeTrustMagnitudeByType(skill)
    assert computeOverallTrustGradeFromSkill(skill) == "A"


def test_fusion_only_capstone_no_longer_overtakes_richer_standalone():
    """A Taste-like capstone cannot outrank independent evidence solely via fusion."""
    fusionCapstone = {
        "evidence": [{"type": "fusion-recipe", "gradedOriginCount": 50}],
    }
    richerStandalone = {
        "evidence": [
            {"type": "verifier-attestation", "verifiers": 3},
            {"type": "github-stars-own", "stars": 100000},
            {"type": "repo-own", "commits": 100000, "contributors": 100},
        ]
    }
    assert computeTrustMagnitude(fusionCapstone) == 0.0
    assert computeTrustMagnitude(fusionCapstone) < computeTrustMagnitude(richerStandalone)


def _taste_like_component(extraEvidence=None):
    return {
        "id": "taste/component",
        "suiteRef": "taste/taste",
        "evidence": [
            {
                "type": "github-stars-own",
                "stars": 200000,
                "source": "https://github.com/taste/taste/stargazers",
            },
            {
                "type": "repo-own",
                "commits": 100000,
                "contributors": 100,
                "source": "https://github.com/taste/taste/blob/main/SKILL.md",
            },
            *(extraEvidence or []),
        ],
    }


def test_suite_component_shared_repository_rows_cap_below_grade_b():
    """A component inherits at most 49.9 TM from its suite root's repository.

    Founder ruling 2026-11-08 (RFC #2148): the cap sits just below the inclusive
    Grade B floor, so the inherited baseline alone grades C (2★ ceiling).
    """
    component = _taste_like_component()
    rows = computeRowArtifactScores(component)
    sharedTotal = sum(
        score for row, score in rows if row.get("source", "").startswith("https://github.com/taste/taste")
    )
    byType = computeTrustMagnitudeByType(component)

    assert SUITE_COMPONENT_REPOSITORY_CAP == 49.9 < GRADE_B_FLOOR
    assert sharedTotal == pytest.approx(49.9)
    assert computeTrustMagnitude(component) == pytest.approx(49.9)
    assert sum(byType.values()) == pytest.approx(49.9)
    assert computeOverallTrustGradeFromSkill(component) == "C"
    explanation = explainTrustMagnitude(component)
    assert "suite component repository baseline: 49.90 / 49.90 TM" in explanation


def test_one_more_scoring_row_lifts_a_capped_component_to_grade_b():
    """The capped baseline plus any own scoring row of at least 0.1 TM reaches B."""
    component = _taste_like_component(extraEvidence=[{
        "type": "repo-own",
        "commits": 50,
        "contributors": 2,
        "source": "https://github.com/someone-else/taste-component/blob/main/SKILL.md",
    }])
    assert computeTrustMagnitude(component) >= GRADE_B_FLOOR
    assert computeOverallTrustGradeFromSkill(component) == "B"


def test_suite_component_keeps_other_repository_evidence_fully_eligible():
    """Only suite-root repository rows are bounded; a component repo row is not."""
    component = _taste_like_component()
    component["evidence"] = [component["evidence"][0], {
        "type": "repo-own",
        "commits": 100000,
        "contributors": 100,
        "source": "https://github.com/taste/component/blob/main/SKILL.md",
    }]
    rows = computeRowArtifactScores(component)
    componentRow = next(score for row, score in rows if "taste/component" in row.get("source", ""))

    assert componentRow == pytest.approx(36.0)
    assert computeTrustMagnitude(component) == pytest.approx(SUITE_COMPONENT_REPOSITORY_CAP + 36.0)


def test_suite_component_benchmark_and_review_lift_normally():
    """Component-specific independent evidence is uncapped and can promote normally."""
    component = _taste_like_component([
        _verified_benchmark_row(source="https://bench.example/taste-component"),
        {"type": "peer-review", "reviewers": 4, "source": "https://review.example/taste-component"},
    ])
    byType = computeTrustMagnitudeByType(component)

    assert byType["benchmark-result"] == pytest.approx(140.0)
    assert byType["peer-review"] == pytest.approx(120.0)
    assert computeTrustMagnitude(component) == pytest.approx(SUITE_COMPONENT_REPOSITORY_CAP + 140.0 + 120.0)
    assert computeOverallTrustGradeFromSkill(component) == "S"


def test_standalone_own_repository_evidence_remains_uncapped():
    """A root/standalone skill without suiteRef keeps normal own-repository TM."""
    standalone = _taste_like_component()
    standalone.pop("suiteRef")

    expected = 35.0 * math.log10(20000.0) + 36.0
    assert computeTrustMagnitude(standalone) == pytest.approx(expected)
    assert computeOverallTrustGradeFromSkill(standalone) == "A"


def test_tm_input_hash_ignores_structural_fusion_metadata_but_tracks_suite_ref():
    """Only suiteRef, not fusion provenance, changes the component baseline hash."""
    base = {
        "id": "taste/component",
        "suiteRef": "taste/taste",
        "suiteComponents": ["taste/a"],
        "evidence": [
            {
                "type": "github-stars-own",
                "stars": 200000,
                "source": "https://github.com/taste/taste/stargazers",
            },
            {
                "type": "fusion-recipe",
                "origins": ["taste/a"],
                "gradedOriginCount": 1,
            },
        ],
    }
    changedStructuralMetadata = {
        **base,
        "suiteComponents": ["taste/b", "taste/c"],
        "evidence": [
            base["evidence"][0],
            {
                "type": "fusion-recipe",
                "origins": ["taste/b", "taste/c"],
                "gradedOriginCount": 2,
            },
        ],
    }
    changedSuiteRef = {**base, "suiteRef": "other/other"}

    assert computeTrustMagnitude(base) == computeTrustMagnitude(changedStructuralMetadata)
    assert computeTrustMagnitudeInputHash(base) == computeTrustMagnitudeInputHash(changedStructuralMetadata)
    assert computeTrustMagnitude(base) != computeTrustMagnitude(changedSuiteRef)
    assert computeTrustMagnitudeInputHash(base) != computeTrustMagnitudeInputHash(changedSuiteRef)


def _twoPostSkill(firstCreator=None, secondCreator=None, **extra):
    """A skill with two social posts, each naming a creator only when given one."""
    rows = []
    for index, creator in enumerate((firstCreator, secondCreator)):
        row = {
            "type": "social-signal",
            "grade": "B",
            "views": 400000,
            "source": f"https://example.com/post/{index}",
            **extra,
        }
        if creator is not None:
            row["creator"] = creator
        rows.append(row)
    return {"id": "acme/posts", "evidence": rows}


def test_input_hash_changes_when_only_a_creator_changes():
    """#2515: a creator decides the plateau group, so it must move the hash."""
    unnamed = _twoPostSkill()
    oneNamed = _twoPostSkill("Ada")
    renamed = _twoPostSkill("Grace")

    assert computeTrustMagnitude(unnamed) != computeTrustMagnitude(oneNamed)
    hashes = {computeTrustMagnitudeInputHash(skill) for skill in (unnamed, oneNamed, renamed)}
    assert len(hashes) == 3


def test_input_hash_reads_creator_id_like_the_plateau_does():
    """creatorId is the plateau's fallback, so it counts as the same creator."""
    byName = _twoPostSkill("ada", "ada")
    byId = _twoPostSkill(creatorId="ada")

    assert computeTrustMagnitude(byName) == computeTrustMagnitude(byId)
    assert computeTrustMagnitudeInputHash(byName) == computeTrustMagnitudeInputHash(byId)


def test_input_hash_without_a_creator_is_unchanged():
    """#2515: records without a creator keep the hash already stamped on them."""
    skill = _twoPostSkill()
    # Written by the engine before the hash covered creators.
    stamped = "2631d8ce24ce98f841ac62a3e6dc80b493e738003116d7b1a77b900561bd3d0b"

    assert computeTrustMagnitudeInputHash(skill) == stamped
    emptyCreator = _twoPostSkill("", "")
    assert computeTrustMagnitudeInputHash(emptyCreator) == stamped


def test_input_hash_ignores_creator_where_it_never_scores():
    """Only social-signal rows are grouped by creator; elsewhere it moves nothing."""
    row = {"type": "github-stars-own", "stars": 5000, "source": "https://github.com/acme/tool"}
    plain = {"id": "acme/tool", "evidence": [row]}
    named = {"id": "acme/tool", "evidence": [{**row, "creator": "Ada"}]}

    assert computeTrustMagnitude(plain) == computeTrustMagnitude(named)
    assert computeTrustMagnitudeInputHash(plain) == computeTrustMagnitudeInputHash(named)


def test_rank_floor_grade_thresholds_constants():
    """Rank-floor sanity (RFC §4.3): the four thresholds are exposed and ordered."""
    assert GRADE_S_FLOOR == 250.0
    assert GRADE_A_FLOOR == 100.0
    assert GRADE_B_FLOOR == 50.0
    assert GRADE_C_FLOOR == 20.0
    assert GRADE_S_FLOOR > GRADE_A_FLOOR > GRADE_B_FLOOR > GRADE_C_FLOOR


def test_rank_floor_grade_returns_ungraded_below_C():
    """TM under 20 -> ungraded."""
    assert computeOverallTrustGrade(15.0, 1, False) == "ungraded"
    assert computeOverallTrustGrade(20.0, 1, False) == "C"
    assert computeOverallTrustGrade(50.0, 1, False) == "B"
    assert computeOverallTrustGrade(100.0, 1, False) == "A"


# ---------------------------------------------------------------------------
# Batch D: Apex gate (5) + role=variant zeroing (2) + edge cases (3)
# ---------------------------------------------------------------------------


def _apexReadySkill():
    """Build a skill that should pass all 6 active apex predicates."""
    today = datetime.datetime.now(datetime.timezone.utc)
    longAgo = (today - datetime.timedelta(days=365)).date().isoformat()
    return {
        "id": "apex-skill",
        "suiteComponents": ["nestedSuiteId"],
        "evidence": [
            # Fusion-recipe with 5 non-variant origins (A-graded in the map).
            # origin1 is also depth1Skill to satisfy depth2OnlyReachableGte1.
            {
                "type": "fusion-recipe",
                "origins": ["origin1", "origin2", "origin3", "origin4", "origin5"],
            },
            # A/S-graded evidence rows for sourceTenureDaysGte180AorS predicate
            {"type": "verifier-attestation", "verifiers": 4, "grade": "A",
             "source": "https://verifier.example/1", "sourceStartedAt": longAgo},
            {"type": "arxiv", "citations": 200, "grade": "A",
             "source": "https://arxiv.org/abs/1234.5678", "sourceStartedAt": longAgo},
            {"type": "github-stars-own", "stars": 50000, "grade": "A",
             "source": "https://github.com/o/r", "sourceStartedAt": longAgo},
        ],
        "apexGateStatus": {"apexPromotionPrSigned": True},
    }


def _apexReadyGenericMap():
    """GenericSkillMap for use with _apexReadySkill.

    - nestedSuiteId: has suiteComponents -> directNestedSuiteGte1 passes.
    - origin1: has a fusion-recipe leading to depth2Skill -> depth2OnlyReachableGte1 passes.
    - origin1..origin5: all A-graded -> aGradedOriginsGte5 passes.
    """
    return {
        "nestedSuiteId": {"id": "nestedSuiteId", "suiteComponents": ["x", "y"]},
        "origin1": {
            "id": "origin1",
            "overallTrustGrade": "A",
            "evidence": [
                {"type": "fusion-recipe", "origins": ["depth2Skill"]},
            ],
        },
        "origin2": {"id": "origin2", "overallTrustGrade": "A"},
        "origin3": {"id": "origin3", "overallTrustGrade": "A"},
        "origin4": {"id": "origin4", "overallTrustGrade": "A"},
        "origin5": {"id": "origin5", "overallTrustGrade": "A"},
        "depth2Skill": {"id": "depth2Skill"},
    }


def test_apex_gate_passes_with_full_setup():
    """Six active predicates all True => isSuiteApex returns True."""
    skill = _apexReadySkill()
    genericSkillMap = _apexReadyGenericMap()
    state = {"genericSkillMap": genericSkillMap}
    result = passesSuiteApexGate(skill, state)
    # Inactive scaffolds -> None
    assert result["crossOrgVerifier"] is None
    assert result["systemWideCap"] is None
    # Six active predicates all pass
    assert result["aGradedOriginsGte5"] is True
    assert result["sourceTenureDaysGte180AorS"] is True
    assert result["directNestedSuiteGte1"] is True
    assert result["depth2OnlyReachableGte1"] is True
    assert result["overallGradeS"] is True
    assert result["apexPromotionPrSigned"] is True
    assert isSuiteApex(result) is True


def test_apex_gate_fails_when_only_4_a_graded_origins():
    """Predicate 1 fails when only 4 out of 5 fusion-graph origins are A-graded."""
    skill = _apexReadySkill()
    genericSkillMap = _apexReadyGenericMap()
    # Downgrade origin5 to B so only 4 origins are A-graded
    genericSkillMap["origin5"] = {"id": "origin5", "overallTrustGrade": "B"}
    result = passesSuiteApexGate(skill, {"genericSkillMap": genericSkillMap})
    assert result["aGradedOriginsGte5"] is False
    assert isSuiteApex(result) is False


def test_apex_gate_fails_when_tenure_under_180_days():
    """Predicate 2 fails when no A/S row has sourceStartedAt >= 180 days old."""
    skill = _apexReadySkill()
    recent = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=30)).date().isoformat()
    for row in skill["evidence"]:
        if "sourceStartedAt" in row:
            row["sourceStartedAt"] = recent
    genericSkillMap = _apexReadyGenericMap()
    result = passesSuiteApexGate(skill, {"genericSkillMap": genericSkillMap})
    assert result["sourceTenureDaysGte180AorS"] is False
    assert isSuiteApex(result) is False


def test_apex_gate_fails_without_signed_promotion_pr():
    """Predicate 6 fails when apexPromotionPrSigned not set."""
    skill = _apexReadySkill()
    skill["apexGateStatus"] = {}
    skill.pop("apexPromotionPr", None)
    assert checkApexPromotionPrSigned(skill) is False


def test_apex_gate_inactive_predicates_return_none():
    """crossOrgVerifier and systemWideCap are feature-flagged OFF."""
    assert checkCrossOrgVerifier({}) is None
    assert checkSystemWideCap({"systemWideApexCount": 100}) is None


def test_role_variant_origin_keeps_fusion_structural_score_zero():
    """Variant handling remains structural; fusion itself contributes no TM."""
    row = {
        "type": "fusion-recipe",
        "origins": [
            {"id": "a", "grade": "A"},
            {"id": "b", "grade": "A"},
            {"id": "c", "role": "variant", "grade": "S"},  # excluded
        ],
    }
    score = computeArtifactScore(row)
    assert score == 0.0


def test_role_variant_excluded_from_depth1_fusion_origins_for_apex():
    """Apex predicate 4 must skip variant edges in fusion graph traversal."""
    skill = {
        "id": "host",
        "evidence": [
            {"type": "fusion-recipe",
             "origins": [
                 {"id": "variantOrigin", "role": "variant"},
                 {"id": "realOrigin"},
             ]},
        ],
    }
    state = {"genericSkillMap": {
        "variantOrigin": {"id": "variantOrigin",
                          "evidence": [{"type": "fusion-recipe", "origins": ["x"]}]},
        "realOrigin": {"id": "realOrigin",
                       "evidence": [{"type": "fusion-recipe", "origins": ["y"]}]},
        "x": {}, "y": {},
    }}
    # depth1 must include realOrigin only; depth2 reaches y (not x)
    assert checkDepth2OnlyReachableGte1(skill, state) is True


def test_edge_case_empty_evidence_returns_zero_tm_and_ungraded():
    """Empty evidence -> TM=0 -> ungraded."""
    skill = {"evidence": []}
    assert computeTrustMagnitude(skill) == 0.0
    assert computeOverallTrustGradeFromSkill(skill) == "ungraded"


def test_edge_case_unknown_type_yields_zero_score():
    """Unknown evidence type returns 0 (defensive default)."""
    row = {"type": "completely-made-up-type", "value": 99999}
    assert computeArtifactScore(row) == 0.0


def test_edge_case_social_signal_below_1000_views_zero():
    """RFC §2.11: views < 1000 contributes 0."""
    row = {"type": "social-signal", "views": 500}
    assert computeArtifactScore(row) == 0.0


# ---------------------------------------------------------------------------
# Batch E: Rank-floor direct unit tests (CRITICAL #1)
# ---------------------------------------------------------------------------


def test_rank_floor_4star_at_C_grade_fails():
    """RFC §4.3: a skill at 4★ with grade=C fails the rank-floor sanity rule."""
    result = _passes_rank_floor({}, "4★", "C")
    assert result is False


def test_rank_floor_4star_at_B_grade_passes():
    """RFC §4.3: a skill at 4★ with grade=B passes the rank-floor sanity rule."""
    result = _passes_rank_floor({}, "4★", "B")
    assert result is True


# ---------------------------------------------------------------------------
# Batch F: Apex gate delta §B edge cases (MAJOR #2)
# ---------------------------------------------------------------------------


def test_apex_gate_source_tenure_absent_treats_as_age_zero():
    """Delta §B: A/S row with no sourceStartedAt -> age=0 -> tenure predicate False."""
    skill = {
        "id": "tenure-test",
        "evidence": [
            # A-graded row with no sourceStartedAt field
            {"type": "verifier-attestation", "verifiers": 2, "grade": "A",
             "source": "https://verifier.example/1"},
            {"type": "arxiv", "citations": 200, "grade": "A",
             "source": "https://arxiv.org/abs/9999.0000"},
        ],
    }
    # Conservative fallback treats absent sourceStartedAt as age=0 days.
    # max([0, 0]) = 0 < 180, so result is False.
    result = checkSourceTenureDaysGte180AorS(skill)
    assert result is False
    # Also confirm via passesSuiteApexGate
    gate = passesSuiteApexGate(skill, {})
    assert gate["sourceTenureDaysGte180AorS"] is False


def test_apex_gate_depth2_suite_inclusion():
    """Founder ruling #746: suiteComponents edges DO count in the fusion graph.

    Suite-based ultimates (e.g. garrytan/gstack) carry no fusion-recipe rows;
    their fusion graph IS the suiteComponents array. Per RFC §11.12.3 founder
    ruling, the apex depth walker must include both fusion-recipe origins AND
    suiteComponents at every depth.
    """
    skill = {
        "id": "suite-host",
        "suiteComponents": ["suiteChild"],
        # No fusion-recipe evidence row — depth-1 must come from suiteComponents.
        "evidence": [],
    }
    suiteChildNode = {
        "id": "suiteChild",
        "suiteComponents": ["grandchild"],
    }
    state = {
        "genericSkillMap": {
            "suiteChild": suiteChildNode,
            "grandchild": {"id": "grandchild"},
        },
        "namedSkillMap": {
            "suiteChild": suiteChildNode,
        },
    }
    # depth1 = {"suiteChild"}; depth2 reaches "grandchild" via suiteComponents.
    result = checkDepth2OnlyReachableGte1(skill, state)
    assert result is True
    gate = passesSuiteApexGate(skill, state)
    assert gate["depth2OnlyReachableGte1"] is True


# ---------------------------------------------------------------------------
# Batch G: Same-creator social-signal plateau (MAJOR #3)
# ---------------------------------------------------------------------------


def test_same_creator_social_signal_plateau():
    """Three social-signal rows from same creator plateau at 1.0x / 0.5x / 0.25x."""
    # All rows from creator="alice", views=10000 each.
    # Raw score per row: log10(10000)*8 * 1.0 (weight) = 32.0
    skill = {
        "evidence": [
            {"type": "social-signal", "views": 10000, "creator": "alice",
             "source": "https://social.example/1"},
            {"type": "social-signal", "views": 10000, "creator": "alice",
             "source": "https://social.example/2"},
            {"type": "social-signal", "views": 10000, "creator": "alice",
             "source": "https://social.example/3"},
        ]
    }
    # Rank 0 (highest) -> 32.0 * 1.0 = 32.0
    # Rank 1 -> 32.0 * 0.5 = 16.0
    # Rank 2 -> 32.0 * 0.25 = 8.0
    # Sum = 56.0; well under social 80-cap, so TM = 56.0
    tm = computeTrustMagnitude(skill)
    assert tm == pytest.approx(56.0)


# ---------------------------------------------------------------------------
# Batch H: engagementRatio computed from raw fields (MAJOR #5)
# ---------------------------------------------------------------------------


def test_social_signal_computes_engagement_ratio_from_raw_fields():
    """RFC §2.11: engagementRatio computed from views/likes/comments when not pre-stored."""
    # views=10000, likes=200, comments=50; no engagementRatio field
    # engagement_ratio = min(1.5, (200 + 50*5) / 10000 * 50) = min(1.5, 2.25) = 1.5
    # raw_magnitude = log10(10000)*8 = 32.0
    # score = 32.0 * 1.0 (weight) * 1.5 (engagement) = 48.0
    row = {"type": "social-signal", "views": 10000, "likes": 200, "comments": 50}
    score = computeArtifactScore(row)
    assert score == pytest.approx(48.0)


# ---------------------------------------------------------------------------
# Batch I: Single self-attestation edge case (MAJOR #6)
# ---------------------------------------------------------------------------


def test_edge_case_single_self_attestation_only_yields_ungraded():
    """I2 edge case: one self-attestation -> TM≈5; below 20 floor -> ungraded."""
    skill = {"evidence": [{"type": "self-attestation"}]}
    # self-attestation: m=10, cap=10, weight=0.5 -> 5.0
    tm = computeTrustMagnitude(skill)
    assert tm == pytest.approx(5.0)
    # Compute grade: TM=5 < 20 -> ungraded
    grade = computeOverallTrustGrade(tm, 1, False)
    assert grade == "ungraded"
    # Also via convenience wrapper
    assert computeOverallTrustGradeFromSkill(skill) == "ungraded"


# ---------------------------------------------------------------------------
# Batch J: aGradedOriginsGte5 strict-semantics tests (issue #729)
# ---------------------------------------------------------------------------


def test_aGradedOriginsGte5_counts_fusion_recipe_origins_with_A_grade():
    """Fusion-recipe origins all A-graded in namedSkillMap -> True."""
    skill = {
        "evidence": [
            {
                "type": "fusion-recipe",
                "origins": ["s1", "s2", "s3", "s4", "s5"],
            }
        ]
    }
    namedSkillMap = {
        "s1": {"overallTrustGrade": "A"},
        "s2": {"overallTrustGrade": "A"},
        "s3": {"overallTrustGrade": "A"},
        "s4": {"overallTrustGrade": "S"},
        "s5": {"overallTrustGrade": "A"},
    }
    assert checkAGradedOriginsGte5(skill, namedSkillMap=namedSkillMap) is True


def test_aGradedOriginsGte5_counts_suite_components_with_A_grade():
    """Suite components all A-graded in genericSkillMap -> True (strict+expansion)."""
    skill = {
        "suiteComponents": ["c1", "c2", "c3", "c4", "c5"],
        "evidence": [],
    }
    genericSkillMap = {
        "c1": {"overallTrustGrade": "A"},
        "c2": {"overallTrustGrade": "S"},
        "c3": {"overallTrustGrade": "A"},
        "c4": {"overallTrustGrade": "A"},
        "c5": {"overallTrustGrade": "A"},
    }
    assert checkAGradedOriginsGte5(skill, genericSkillMap=genericSkillMap) is True


def test_aGradedOriginsGte5_dedupes_suite_and_fusion_overlap():
    """Overlap between suiteComponents and fusion-recipe origins is deduplicated.

    3 IDs in both sources + 2 unique fusion + 2 unique suite = 7 distinct origins.
    5 are A-graded. Returns True. Dedup verified (overlap counted once).
    """
    # shared: x1, x2, x3 appear in BOTH fusion-recipe origins and suiteComponents
    # uniqueFusion: f1, f2  unique to fusion-recipe
    # uniqueSuite: u1, u2   unique to suiteComponents
    skill = {
        "suiteComponents": ["x1", "x2", "x3", "u1", "u2"],
        "evidence": [
            {
                "type": "fusion-recipe",
                "origins": ["x1", "x2", "x3", "f1", "f2"],
            }
        ],
    }
    genericSkillMap = {
        "x1": {"overallTrustGrade": "A"},
        "x2": {"overallTrustGrade": "A"},
        "x3": {"overallTrustGrade": "A"},
        "f1": {"overallTrustGrade": "A"},
        "f2": {"overallTrustGrade": "A"},
        "u1": {"overallTrustGrade": "B"},  # not A/S
        "u2": {"overallTrustGrade": "C"},  # not A/S
    }
    # 7 distinct origins; 5 are A-graded (x1..x3, f1, f2) -> True
    result = checkAGradedOriginsGte5(skill, genericSkillMap=genericSkillMap)
    assert result is True


def test_aGradedOriginsGte5_evidence_rows_alone_do_not_count():
    """Bare verifier-attestation rows graded A with no fusion/suite -> False.

    This is the loose-semantic refutation per #729 strict ruling.
    """
    skill = {
        "evidence": [
            {"type": "verifier-attestation", "verifiers": 1, "grade": "A",
             "source": "https://v.example/1"},
            {"type": "verifier-attestation", "verifiers": 1, "grade": "A",
             "source": "https://v.example/2"},
            {"type": "verifier-attestation", "verifiers": 1, "grade": "A",
             "source": "https://v.example/3"},
            {"type": "verifier-attestation", "verifiers": 1, "grade": "A",
             "source": "https://v.example/4"},
            {"type": "verifier-attestation", "verifiers": 1, "grade": "A",
             "source": "https://v.example/5"},
        ]
    }
    genericSkillMap: dict = {}
    # Zero fusion-recipe rows and no suiteComponents -> no origins -> False
    assert checkAGradedOriginsGte5(skill, genericSkillMap=genericSkillMap) is False


def test_aGradedOriginsGte5_role_variant_origin_excluded():
    """Fusion-recipe with role='variant' origin excluded; only 4 non-variant A-graded -> False."""
    skill = {
        "evidence": [
            {
                "type": "fusion-recipe",
                "origins": [
                    {"id": "a", "grade": "A"},
                    {"id": "b", "grade": "A"},
                    {"id": "c", "grade": "A"},
                    {"id": "d", "grade": "A"},
                    {"id": "variant-x", "role": "variant", "grade": "S"},  # excluded
                ],
            }
        ]
    }
    genericSkillMap = {
        "a": {"overallTrustGrade": "A"},
        "b": {"overallTrustGrade": "A"},
        "c": {"overallTrustGrade": "A"},
        "d": {"overallTrustGrade": "A"},
        "variant-x": {"overallTrustGrade": "S"},
    }
    # variant-x excluded from origin set; only 4 A-graded non-variant origins -> False
    assert checkAGradedOriginsGte5(skill, genericSkillMap=genericSkillMap) is False


def test_aGradedOriginsGte5_unresolvable_origin_skipped():
    """Origins that resolve in neither map are skipped; 4 A-graded + 1 B -> False."""
    skill = {
        "evidence": [
            {
                "type": "fusion-recipe",
                "origins": ["r1", "r2", "r3", "r4", "unknown-skill"],
            }
        ]
    }
    genericSkillMap = {
        "r1": {"overallTrustGrade": "A"},
        "r2": {"overallTrustGrade": "A"},
        "r3": {"overallTrustGrade": "A"},
        "r4": {"overallTrustGrade": "A"},
        # "unknown-skill" is NOT in either map -> skipped
    }
    # 5 origins in origin set; 4 resolve to A, 1 unresolvable -> count=4 < 5 -> False
    assert checkAGradedOriginsGte5(skill, genericSkillMap=genericSkillMap) is False


# ---------------------------------------------------------------------------
# Batch K: v2 inheritance contract — 5 tests (Section H.3)
# ---------------------------------------------------------------------------


def test_inheritance_arxiv_inherits_with_multiplier_0_70():
    """H.3 test 1: named child inherits arxiv row from generic with 0.70 multiplier.

    Generic skill has one arxiv row (citations=500 -> raw=100, capped at 100).
    Named child has no own evidence, only genericSkillRef.
    The inherited row should contribute 100 * weight(1.0) * 0.70 = 70.0
    (freshness=1.0 since no lastVerified).
    """
    genericId = "generic-ml"
    generic = {
        "id": genericId,
        "evidence": [
            {
                "type": "arxiv",
                "citations": 500,  # 500/5=100, capped at 100
                "source": "https://arxiv.org/abs/2024.00001",
                "layer": "generic",
            }
        ],
    }
    named = {
        "id": "marco-ml",
        "genericSkillRef": genericId,
        "evidence": [],
    }
    genericSkillMap = {genericId: generic}
    tm = computeTrustMagnitude(named, genericSkillMap=genericSkillMap)
    # Expected: base 100 x weight 1.0 x freshness 1.0 x inheritMultiplier 0.70 = 70.0
    assert 65 < tm < 75, f"Expected ~70 but got {tm}"


def test_inheritance_named_layer_arxiv_no_discount():
    """H.3 test 2: arxiv row on the named skill itself (layer='named') — no 0.70 discount.

    When the arxiv row is attached directly to the named skill (same layer),
    _inheritMultiplierFor returns 1.0 and the full magnitude applies.
    """
    named = {
        "id": "marco-ml",
        "genericSkillRef": "some-generic",
        "evidence": [
            {
                "type": "arxiv",
                "citations": 500,  # 100 raw, capped; full weight
                "source": "https://arxiv.org/abs/2024.99999",
                "layer": "named",  # own layer — no inherit discount
            }
        ],
    }
    tm = computeTrustMagnitude(named, genericSkillMap={})
    # Expected: base 100 x weight 1.0 x inheritMultiplier 1.0 = 100.0
    assert 95 < tm <= 100.0, f"Expected ~100 (no discount) but got {tm}"


def test_inheritance_pinned_named_only_zero_or_passes_through():
    """H.3 test 3: pinned-named type (verifier-attestation) slipping through on a generic.

    Schema validator (PR #726) is the layer that rejects this at intake time.
    If a row slips through anyway, _inheritMultiplierFor returns 1.0 (defensive:
    does NOT silently zero it) — the compute layer is not the enforcement gate.
    """
    # Schema validator (PR #726) is the gate that rejects verifier-attestation
    # on generic nodes. compute is defensive and does not silently zero.
    genericId = "generic-with-verifier"
    generic = {
        "id": genericId,
        "evidence": [
            {
                "type": "verifier-attestation",
                "verifiers": 1,
                "source": "https://verifier.example/1",
                "layer": "generic",  # invalid per schema, but we test compute defensiveness
            }
        ],
    }
    named = {
        "id": "named-child",
        "genericSkillRef": genericId,
        "evidence": [],
    }
    genericSkillMap = {genericId: generic}
    # Should not crash; should contribute at face value (1.0 multiplier)
    tm = computeTrustMagnitude(named, genericSkillMap=genericSkillMap)
    # verifier-attestation: 30*1=30; weight 1.5 => 45.0 at face value (no discount)
    assert tm > 0, f"Expected non-zero contribution (1.0 multiplier), got {tm}"
    # The exact value should be 45.0 (30 * 1.5 * 1.0 inherit)
    assert abs(tm - 45.0) < 1.0, f"Expected ~45.0 (face-value, no discount), got {tm}"


def test_inheritance_multi_child_amplification_bounded():
    """H.3 test 4: N named children each inherit the same arxiv row from generic.

    Each child's TM includes the full inherited contribution (arxiv * 0.70).
    This documents the N-child amplification math from RFC Section 2.14.4:
    total contribution across 8 children = 8 * ~70 = ~560.
    """
    genericId = "shared-generic"
    generic = {
        "id": genericId,
        "evidence": [
            {
                "type": "arxiv",
                "citations": 500,  # 100 raw, capped
                "source": "https://arxiv.org/abs/2024.multi",
                "layer": "generic",
            }
        ],
    }
    genericSkillMap = {genericId: generic}

    children = []
    for i in range(8):
        children.append({
            "id": f"named-child-{i}",
            "genericSkillRef": genericId,
            "evidence": [],
        })

    total = sum(
        computeTrustMagnitude(child, genericSkillMap=genericSkillMap)
        for child in children
    )
    # Each child gets ~70.0; 8 * 70 = 560 (tolerance for freshness drift)
    assert 520 < total < 600, f"Expected ~560 across 8 children, got {total}"


def test_inheritance_multiplier_chain_visible_in_explain():
    """H.3 test 5: explainTrustMagnitude output annotates inherited rows.

    For a named skill with one inherited arxiv row (0.70 multiplier), the
    explain output must contain '0.70' AND ('inherited' OR '^').
    """
    from gaia_cli.trustMagnitude import explainTrustMagnitude

    genericId = "explain-generic"
    generic = {
        "id": genericId,
        "evidence": [
            {
                "type": "arxiv",
                "citations": 500,
                "source": "https://arxiv.org/abs/2024.explain",
                "layer": "generic",
            }
        ],
    }
    named = {
        "id": "named-for-explain",
        "genericSkillRef": genericId,
        "evidence": [],
    }
    genericSkillMap = {genericId: generic}

    output = explainTrustMagnitude(named, genericSkillMap=genericSkillMap)
    assert "0.70" in output, "Expected '0.70' in output, got: " + repr(output[:200])
    assert ("inherited" in output or "^" in output), "Expected inheritance annotation in output, got: " + repr(output[:200])


# ---------------------------------------------------------------------------
# Batch J: Apex lock-in tests (Issue #746)
# ---------------------------------------------------------------------------


def test_suiteBasedDepth2TraversalWorksForSuiteOnlyUltimates():
    """Verify suite-based depth-2 traversal works for suite-only ultimates (Issue #746 target 1).

    An ultimate skill has no fusion-recipe evidence, only suiteComponents.
    Its depth-1 suite component itself has suiteComponents.
    """
    ultimate = {
        "id": "ultimate-suite",
        "suiteComponents": ["d1-component"],
        "evidence": []
    }
    d1Node = {
        "id": "d1-component",
        "suiteComponents": ["d2-component"],
        "evidence": []
    }
    state = {
        "genericSkillMap": {
            "d1-component": d1Node,
            "d2-component": {"id": "d2-component"}
        },
        "namedSkillMap": {
            "d1-component": d1Node
        }
    }
    # Should resolve depth1 = {"d1-component"}, depth2 = {"d2-component"}.
    # Since len(depth2) >= 1, the predicate passes.
    assert checkDepth2OnlyReachableGte1(ultimate, state) is True

    # Test failure: if depth-1 node has no suiteComponents or fusion origins.
    ultimateNoD2 = {
        "id": "ultimate-suite",
        "suiteComponents": ["d1-component-leaf"],
        "evidence": []
    }
    stateNoD2 = {
        "genericSkillMap": {
            "d1-component-leaf": {"id": "d1-component-leaf"}
        },
        "namedSkillMap": {}
    }
    assert checkDepth2OnlyReachableGte1(ultimateNoD2, stateNoD2) is False


def test_missingSourceStartedAtOnAOrSEvidenceFailsTenure():
    """Verify missing sourceStartedAt on A/S evidence fails tenure predicate (Issue #746 target 2)."""
    # Case A: A/S row has no sourceStartedAt field
    skillNoField = {
        "id": "tenure-fail-no-field",
        "evidence": [
            {"type": "arxiv", "citations": 200, "grade": "A"}  # No sourceStartedAt
        ]
    }
    assert checkSourceTenureDaysGte180AorS(skillNoField) is False

    # Case B: A/S row has None for sourceStartedAt
    skillNone = {
        "id": "tenure-fail-none",
        "evidence": [
            {"type": "arxiv", "citations": 200, "grade": "A", "sourceStartedAt": None}
        ]
    }
    assert checkSourceTenureDaysGte180AorS(skillNone) is False

    # Case C: A/S row has empty string for sourceStartedAt
    skillEmpty = {
        "id": "tenure-fail-empty",
        "evidence": [
            {"type": "arxiv", "citations": 200, "grade": "A", "sourceStartedAt": ""}
        ]
    }
    assert checkSourceTenureDaysGte180AorS(skillEmpty) is False

    # Case D: A/S row has malformed sourceStartedAt
    skillMalformed = {
        "id": "tenure-fail-malformed",
        "evidence": [
            {"type": "arxiv", "citations": 200, "grade": "A", "sourceStartedAt": "invalid-date-format"}
        ]
    }
    assert checkSourceTenureDaysGte180AorS(skillMalformed) is False


def test_validSourceStartedAtOlderThan180DaysPassesTenure():
    """Verify valid sourceStartedAt older than 180 days passes tenure predicate (Issue #746 target 3)."""
    nowRef = datetime.datetime(2026, 7, 2, 12, 0, 0, tzinfo=datetime.timezone.utc)

    # Case A: Exactly 180 days ago: 2026-07-02 - 180 days = 2026-01-03
    started180Days = "2026-01-03T12:00:00Z"
    skill180 = {
        "id": "tenure-pass-180",
        "evidence": [
            {"type": "arxiv", "citations": 200, "grade": "A", "sourceStartedAt": started180Days}
        ]
    }
    assert checkSourceTenureDaysGte180AorS(skill180, now=nowRef) is True

    # Case B: Older than 180 days (e.g. 181 days ago): 2026-01-02
    started181Days = "2026-01-02T12:00:00Z"
    skill181 = {
        "id": "tenure-pass-181",
        "evidence": [
            {"type": "arxiv", "citations": 200, "grade": "A", "sourceStartedAt": started181Days}
        ]
    }
    assert checkSourceTenureDaysGte180AorS(skill181, now=nowRef) is True

    # Case C: Less than 180 days ago (e.g. 179 days ago): 2026-01-04
    started179Days = "2026-01-04T12:00:00Z"
    skill179 = {
        "id": "tenure-fail-179",
        "evidence": [
            {"type": "arxiv", "citations": 200, "grade": "A", "sourceStartedAt": started179Days}
        ]
    }
    assert checkSourceTenureDaysGte180AorS(skill179, now=nowRef) is False

    # Case D: Multi-row where one row passes and one fails (due to missing or young)
    skillMulti = {
        "id": "tenure-pass-multi",
        "evidence": [
            {"type": "arxiv", "citations": 200, "grade": "A", "sourceStartedAt": started179Days},
            {"type": "github-stars-own", "stars": 500, "grade": "A", "sourceStartedAt": started181Days}
        ]
    }
    assert checkSourceTenureDaysGte180AorS(skillMulti, now=nowRef) is True


def test_asOriginCountingUsesIntendedClosureAndDoesNotOvercount():
    """Verify A/S-origin counting uses intended suite/fusion origin closure and does not overcount (Issue #746 target 4).

    Deduplicates elements listed in both suiteComponents and fusion-recipe origins.
    """
    # We set up an origin list of 5 distinct A-graded skills.
    # If B is in both suiteComponents and fusion-recipe, it must only be counted once.
    # genericSkillMap will contain the definitions and grades.
    genericSkillMap = {
        "origin-a": {"id": "origin-a", "overallTrustGrade": "A"},
        "origin-b": {"id": "origin-b", "overallTrustGrade": "A"},
        "origin-c": {"id": "origin-c", "overallTrustGrade": "A"},
        "origin-d": {"id": "origin-d", "overallTrustGrade": "A"},
        "origin-e": {"id": "origin-e", "overallTrustGrade": "A"},
    }

    # Case 1: Deduplication between suiteComponents and fusion-recipe origins.
    # If "origin-b" is in both, total unique A/S graded origins = 5.
    # Should PASS checkAGradedOriginsGte5.
    skillDup = {
        "id": "host-skill",
        "suiteComponents": ["origin-a", "origin-b"],
        "evidence": [
            {
                "type": "fusion-recipe",
                "origins": ["origin-b", "origin-c", "origin-d", "origin-e"]
            }
        ]
    }
    assert checkAGradedOriginsGte5(skillDup, genericSkillMap=genericSkillMap) is True

    # Case 2: Overcounting prevention.
    # If we had 4 unique origins, but one was listed multiple times (which would count as 5 if not deduped),
    # it should FAIL checkAGradedOriginsGte5.
    skillOvercount = {
        "id": "host-skill",
        "suiteComponents": ["origin-a", "origin-b"],
        "evidence": [
            {
                "type": "fusion-recipe",
                "origins": ["origin-b", "origin-c", "origin-d"]
            }
        ]
    }
    # Unique origins are A, B, C, D (4 unique). Should fail because min required is 5.
    assert checkAGradedOriginsGte5(skillOvercount, genericSkillMap=genericSkillMap) is False

    # Case 3: Exclusion of variant roles.
    # "origin-e" is listed as variant, so only A, B, C, D count. Total 4. Should fail.
    genericSkillMapVariant = dict(genericSkillMap)
    genericSkillMapVariant["origin-e"] = {"id": "origin-e", "overallTrustGrade": "A", "role": "variant"}
    skillVariant = {
        "id": "host-skill",
        "suiteComponents": ["origin-a", "origin-b"],
        "evidence": [
            {
                "type": "fusion-recipe",
                "origins": ["origin-b", "origin-c", "origin-d", "origin-e"]
            }
        ]
    }
    assert checkAGradedOriginsGte5(skillVariant, genericSkillMap=genericSkillMapVariant) is False


# ---------------------------------------------------------------------------
# Batch M: genericSkillMap=None fusion-recipe fallback (Issue #1600)
# ---------------------------------------------------------------------------


def test_fusion_only_suite_keeps_structural_apex_helpers_while_scoring_zero():
    """Fusion provenance stays available to origin and depth traversal helpers."""
    skill = {
        "id": "host/suite",
        "evidence": [{
            "type": "fusion-recipe",
            "origins": ["origin/a", "origin/b", "origin/c", "origin/d", "origin/e"],
        }],
    }
    genericSkillMap = {
        "origin/a": {"overallTrustGrade": "A", "evidence": [{"type": "fusion-recipe", "origins": ["depth/two"]}]},
        "origin/b": {"overallTrustGrade": "A"},
        "origin/c": {"overallTrustGrade": "A"},
        "origin/d": {"overallTrustGrade": "A"},
        "origin/e": {"overallTrustGrade": "A"},
        "depth/two": {},
    }
    assert computeTrustMagnitude(skill, genericSkillMap=genericSkillMap) == 0.0
    assert checkAGradedOriginsGte5(skill, genericSkillMap=genericSkillMap) is True
    assert checkDepth2OnlyReachableGte1(skill, {"genericSkillMap": genericSkillMap}) is True


def test_fusion_only_suite_with_ungraded_origins_still_scores_zero():
    """Origin grade resolution no longer changes fusion's TM contribution."""
    skill = {
        "id": "host/suite",
        "suiteComponents": ["comp/a", "comp/b"],
    }
    genericSkillMap = {
        "comp/a": {"id": "comp/a"},
        "comp/b": {"id": "comp/b"},
    }
    tm = computeTrustMagnitude(skill, genericSkillMap=genericSkillMap)
    assert tm == pytest.approx(0.0)
