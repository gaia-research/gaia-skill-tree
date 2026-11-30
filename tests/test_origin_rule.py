"""Origin is automatic: highest merit among eligible named implementations.

Guards cover the published 2★ floor, frozen standings, ties, and the rules
against manual assignment and a fusion-prerequisite requirement for Uniques.
"""

from __future__ import annotations

import contextlib
import inspect
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from gaia_cli.frozen import frozenIds, frozenLock, isSelfFrozen  # noqa: E402
from gaia_cli.origin import (  # noqa: E402
    bucketHolders,
    contributorHoldsOriginIn,
    deriveBucketOrigins,
    holdsBucketOrigin,
    STAMP_TM_DECIMALS,
    meritKey,
    publishedLevelNumber,
)


def c(sid, level, tm):
    return {"id": sid, "levelNumber": level, "tm": tm}


# --------------------------------------------------------------------------- rule

def test_merit_is_level_then_tm():
    assert meritKey(3, 50.0) > meritKey(2, 999.0)
    assert deriveBucketOrigins([c("a", 3, 60.0), c("b", 3, 95.0), c("z", 2, 400.0)]) == {"b"}


def test_tm_compares_at_the_published_stamp_precision():
    # Origin merit uses the two-decimal precision the stamps and the public index carry.
    assert deriveBucketOrigins([c("a", 3, 50.001), c("b", 3, 50.002)]) == {"a", "b"}
    assert deriveBucketOrigins([c("a", 3, 50.00), c("b", 3, 50.01)]) == {"b"}
    assert STAMP_TM_DECIMALS == 2


def test_suite_cap_float_noise_is_a_tie():
    # The 49.9 suite cap can sum to one ulp below 49.9 for one contender and exactly
    # 49.9 for another with identical capped evidence: the same real number.
    noisy = 49.89999999999999
    assert noisy != 49.9
    assert deriveBucketOrigins([c("a", 2, noisy), c("b", 2, 49.9)]) == {"a", "b"}
    assert meritKey(2, noisy) == meritKey(2, 49.9)


@pytest.mark.parametrize(
    "low, high, holders",
    [(50.001, 50.002, {"a", "b"}), (50.00, 50.01, {"b"}), (49.89999999999999, 49.9, {"a", "b"})],
)
def test_every_origin_consumer_agrees_on_the_same_inputs(monkeypatch, low, high, holders):
    """Live derivation, the index generator and the shared rule give one answer.

    Live recomputation yields the raw TM; the generator publishes it rounded to the
    stamp precision first. Both must resolve the same holders.
    """
    from gaia_cli import trustMagnitude
    from gaia_cli.origin import registryOrigins
    from scripts.generateNamedIndex import apply_derived_origins

    raw = {"a/s": low, "b/s": high}
    monkeypatch.setattr(trustMagnitude, "computeTrustMagnitude", lambda entry, mergedMap=None, *a, **k: raw[entry["id"]])
    monkeypatch.setattr(trustMagnitude, "computeOverallTrustGradeFromSkill", lambda entry, mergedMap=None, *a, **k: "B")
    pool = {
        "a/s": _named("a/s", "bucket", "2★", 0.0, "B"),
        "b/s": _named("b/s", "bucket", "2★", 0.0, "B"),
    }
    live = {sid.replace("a/s", "a").replace("b/s", "b") for sid in registryOrigins(pool)["bucket"]}

    buckets = {"bucket": [
        {"id": sid, "level": "2★", "overallTrustGrade": "B", "trustMagnitude": round(tm, STAMP_TM_DECIMALS)}
        for sid, tm in raw.items()
    ]}
    apply_derived_origins(buckets, [])
    generated = {e["id"].split("/")[0] for e in buckets["bucket"] if e["origin"]}

    assert live == generated == holders


def test_ties_all_hold_origin_and_there_is_no_vacancy():
    assert deriveBucketOrigins([c("a", 3, 50.0), c("b", 3, 50.0), c("c", 2, 70.0)]) == {"a", "b"}
    # The rule never consults a stored/incumbent flag.
    assert deriveBucketOrigins([{**c("a", 3, 50.0), "incumbent": True}, c("b", 3, 50.0)]) == {"a", "b"}


def test_only_named_entries_above_the_redaction_floor_compete():
    ineligible = [c("zero", 0, 200.0), c("one", 1, 100.0),
                  {**c("awakened", 4, 100.0), "status": "awakened"}]
    assert not deriveBucketOrigins(ineligible)
    assert deriveBucketOrigins([*ineligible, c("two", 2, 20.0)]) == {"two"}


def test_published_level_is_capped_by_grade():
    assert publishedLevelNumber("4★", "C") == 2
    assert publishedLevelNumber("3★", "ungraded") == 1
    assert publishedLevelNumber("2★", "S") == 2


def test_frozen_published_level_is_exempt_from_the_grade_ceiling():
    """Founder ruling 2026-11-03: a frozen skill publishes the level it was frozen at."""
    assert publishedLevelNumber("3★", "ungraded", frozen=True) == 3
    assert publishedLevelNumber("3★", "C", frozen=True) == 3
    assert publishedLevelNumber("2★", "ungraded", frozen=True) == 2
    # Live skills are still capped, and an explicit frozen=False changes nothing.
    assert publishedLevelNumber("3★", "ungraded", frozen=False) == 1


def test_clamp_level_to_grade_exempts_frozen_only():
    from gaia_cli.trustMagnitude import clampLevelToGrade

    assert clampLevelToGrade("3★", "C") == "2★"
    assert clampLevelToGrade("2★", "ungraded") == "1★"
    assert clampLevelToGrade("3★", "C", frozen=True) == "3★"
    assert clampLevelToGrade("2★", "ungraded", frozen=True) == "2★"
    # Within the ceiling nothing changes for either kind.
    assert clampLevelToGrade("2★", "B") == "2★"
    assert clampLevelToGrade("2★", "B", frozen=True) == "2★"


def _named(sid, ref, level, tm, grade, **extra):
    owner = sid.split("/")[0]
    return {"id": sid, "contributor": owner, "genericSkillRef": ref, "status": "named",
            "level": level, "trustMagnitude": tm, "overallTrustGrade": grade, **extra}


_FROZEN_EVENT = [{"action": "upstream_deprecated", "timestamp": "2026-08-01T00:00:00Z"}]


def test_frozen_contender_competes_with_locked_values_and_can_win(monkeypatch):
    import gaia_cli.trustMagnitude as tmm
    monkeypatch.setattr(tmm, "computeTrustMagnitude", lambda *a, **k: 40.0)
    monkeypatch.setattr(tmm, "computeOverallTrustGradeFromSkill", lambda *a, **k: "C")
    live = _named("live/x", "g", "3★", 0, "ungraded")
    frozen = _named("old/x", "g", "3★", 94.92, "B", installable=False, timeline=_FROZEN_EVENT)
    merged = {live["id"]: live, frozen["id"]: frozen}
    # live recomputes to (C→2★, 40); frozen keeps its lock (B→3★, 94.92)
    assert bucketHolders("g", merged) == {"old/x"}


def test_frozen_contender_competes_at_its_stored_level_not_the_clamp(monkeypatch):
    """An ungraded frozen 3★ merits 3★ (stored), so it beats a live 2★ rival."""
    import gaia_cli.trustMagnitude as tmm
    monkeypatch.setattr(tmm, "computeTrustMagnitude", lambda *a, **k: 60.0)
    monkeypatch.setattr(tmm, "computeOverallTrustGradeFromSkill", lambda *a, **k: "B")
    live = _named("live/x", "g", "2★", 0, "B")
    frozen = _named("old/x", "g", "3★", 0.0, "ungraded", installable=False, timeline=_FROZEN_EVENT)
    merged = {live["id"]: live, frozen["id"]: frozen}
    # live: (2★, 60). frozen: published at its stored 3★ despite the ungraded lock.
    assert bucketHolders("g", merged) == {"old/x"}


def test_hypothetical_rank_does_not_rename_an_awakened_candidate(monkeypatch):
    import gaia_cli.trustMagnitude as tmm

    monkeypatch.setattr(tmm, "computeTrustMagnitude", lambda *a, **k: 120.0)
    monkeypatch.setattr(tmm, "computeOverallTrustGradeFromSkill", lambda *a, **k: "A")
    skill = _named("a/x", "g", "1★", 120.0, "A")
    assert not holdsBucketOrigin(skill)
    assert holdsBucketOrigin(skill, level="4★")
    assert not holdsBucketOrigin({**skill, "status": "awakened"}, level="4★")


def test_live_grade_clamp_and_frozen_star_floor(monkeypatch):
    import gaia_cli.trustMagnitude as tmm

    monkeypatch.setattr(tmm, "computeTrustMagnitude", lambda *a, **k: 10.0)
    monkeypatch.setattr(tmm, "computeOverallTrustGradeFromSkill", lambda *a, **k: "ungraded")
    clamped = _named("live/x", "g", "4★", 10.0, "ungraded")
    frozen_at_one = _named("old/one", "g", "1★", 105.0, "A", frozen=True)
    frozen_at_two = _named("old/two", "g", "2★", 9.0, "ungraded", frozen=True)
    pool = {entry["id"]: entry for entry in [clamped, frozen_at_one]}
    assert not bucketHolders("g", pool)
    assert bucketHolders("g", {**pool, frozen_at_two["id"]: frozen_at_two}) == {"old/two"}


def test_stored_origin_flag_is_ignored(monkeypatch):
    import gaia_cli.trustMagnitude as tmm
    monkeypatch.setattr(tmm, "computeTrustMagnitude", lambda s, *a, **k: s["_tm"])
    monkeypatch.setattr(tmm, "computeOverallTrustGradeFromSkill", lambda *a, **k: "B")
    a = {**_named("a/x", "g", "3★", 0, "B", origin=True), "_tm": 60.0}
    b = {**_named("b/x", "g", "3★", 0, "B", origin=False), "_tm": 80.0}
    assert bucketHolders("g", {a["id"]: a, b["id"]: b}) == {"b/x"}


def test_suite_ultimate_origin_reads_derived_component_origin(monkeypatch):
    import gaia_cli.trustMagnitude as tmm
    monkeypatch.setattr(tmm, "computeTrustMagnitude", lambda s, *a, **k: s["_tm"])
    monkeypatch.setattr(tmm, "computeOverallTrustGradeFromSkill", lambda *a, **k: "B")
    mine = {**_named("me/comp", "g", "3★", 0, "B", origin=False), "_tm": 90.0}
    other = {**_named("you/comp", "g", "3★", 0, "B", origin=True), "_tm": 60.0}
    merged = {mine["id"]: mine, other["id"]: other}
    assert contributorHoldsOriginIn("me", ["me/comp"], merged) is True
    assert contributorHoldsOriginIn("you", ["you/comp"], merged) is False


# ------------------------------------------------------------------------- frozen

def test_frozen_definition_self_and_through_suite():
    personal = {"id": "m/personal", "suiteComponents": ["m/a"], "installable": False, "timeline": _FROZEN_EVENT}
    comp = {"id": "m/a"}
    via_ref = {"id": "m/b", "suiteRef": "m/personal"}
    live_suite = {"id": "m/skills", "suiteComponents": ["m/c"], "timeline": _FROZEN_EVENT}  # component removal only
    comp_c = {"id": "m/c"}
    explicit = {"id": "x/y", "frozen": True}
    not_installable = {"id": "x/z", "installable": False}
    ids = frozenIds([personal, comp, via_ref, live_suite, comp_c, explicit, not_installable])
    assert ids == {"m/personal", "m/a", "m/b", "x/y"}
    assert not isSelfFrozen(live_suite)


def test_frozen_lock_reads_cached_values():
    assert frozenLock({"trustMagnitude": 94.92, "overallTrustGrade": "B"}) == (94.92, "B")
    assert frozenLock({"trustMagnitude": 1.0}) is None


@pytest.mark.parametrize(
    "tm",
    [True, False, "94.92", "NaN", float("nan"), float("inf"), float("-inf"), None, [94.92]],
)
def test_frozen_lock_rejects_malformed_tm_types(tm):
    assert frozenLock({"trustMagnitude": tm, "overallTrustGrade": "B"}) is None


def test_frozen_lock_accepts_int_and_float_tm():
    assert frozenLock({"trustMagnitude": 50, "overallTrustGrade": "B"}) == (50.0, "B")


# ------------------------------------------------------------- named index (build)

def test_named_index_derives_origins_with_star_floor_and_frozen_lock():
    from scripts.generateNamedIndex import apply_derived_origins

    buckets = {
        "solo": [{"id": "a/solo", "level": "1★", "overallTrustGrade": "ungraded", "trustMagnitude": 0.0, "origin": True}],
        "frozen": [
            {"id": "a/clamped", "level": "2★", "overallTrustGrade": "ungraded", "trustMagnitude": 10.0},
            {"id": "b/locked", "level": "2★", "overallTrustGrade": "ungraded", "trustMagnitude": 5.0},
        ],
        "pair": [
            {"id": "a/p", "level": "3★", "overallTrustGrade": "B", "trustMagnitude": 50.0, "origin": True},
            {"id": "b/p", "level": "3★", "overallTrustGrade": "B", "trustMagnitude": 50.0, "origin": False},
            {"id": "c/p", "level": "4★", "overallTrustGrade": "C", "trustMagnitude": 30.0, "origin": True},
        ],
    }
    awaiting = [{"id": "z/await", "origin": True}]
    holders = apply_derived_origins(buckets, awaiting, frozen={"b/locked"})
    assert not holders["solo"]
    assert buckets["solo"][0]["origin"] is False
    assert holders["frozen"] == {"b/locked"}
    assert holders["pair"] == {"a/p", "b/p"}  # c/p is capped to 2★ by grade C
    assert {e["id"]: e["origin"] for e in buckets["pair"]} == {"a/p": True, "b/p": True, "c/p": False}
    assert awaiting[0]["origin"] is False


def test_awakened_records_have_no_origin_even_if_their_id_wins_in_the_named_bucket():
    from scripts.generateNamedIndex import apply_derived_origins

    buckets = {"b": [{"id": "n/x", "level": "2★", "overallTrustGrade": "C", "trustMagnitude": 30.0}]}
    awaiting = [
        {"id": "x/hermes", "genericSkillRef": "x-twitter", "level": "1★", "origin": True},
        {"id": "n/x", "genericSkillRef": "b", "level": "2★", "origin": True},
    ]
    assert apply_derived_origins(buckets, awaiting) == {"b": {"n/x"}}
    assert all(e["origin"] is False for e in awaiting)


def test_named_index_has_no_origin_frontmatter_writer():
    source = (ROOT / "scripts" / "generateNamedIndex.py").read_text(encoding="utf-8")
    assert "sync_origin_frontmatter" not in source


def test_suite_metadata_writer_is_guarded_and_never_writes_origin(tmp_path, monkeypatch):
    from scripts import generateNamedIndex as index

    path = tmp_path / "skill.md"
    path.write_text("---\nid: a/tool\norigin: true\n---\nHistorical attribution.\n", encoding="utf-8")
    guarded = []

    @contextlib.contextmanager
    def guard(target):
        guarded.append(target)
        yield

    monkeypatch.setattr(index, "guardCanonicalPath", guard)
    index._write_frontmatter_updates(path, {"suiteRef": "a/suite"})
    assert guarded == [path]
    result = path.read_text(encoding="utf-8")
    assert "origin: true" in result
    assert 'suiteRef: "a/suite"' in result
    assert result.endswith("Historical attribution.\n")
    before = path.read_bytes()
    with pytest.raises(ValueError, match="Origin is derived"):
        index._write_frontmatter_updates(path, {"origin": False})
    assert path.read_bytes() == before


def test_suite_metadata_sync_preserves_frozen_node_and_suite_member_bytes(tmp_path):
    from scripts import generateNamedIndex as index

    suite = tmp_path / "suite.md"
    member = tmp_path / "member.md"
    suite.write_text("---\nid: a/suite\nfrozen: true\norigin: true\n---\nHistory.\n", encoding="utf-8")
    member.write_text("---\nid: a/member\nsuiteRef: a/suite\norigin: false\n---\nHistory.\n", encoding="utf-8")
    before = {path: path.read_bytes() for path in (suite, member)}
    records = [(suite, {"id": "a/suite", "frozen": True}),
               (member, {"id": "a/member", "suiteRef": "a/suite"})]
    index.update_markdown_files_with_suite_metadata(
        records, {"a/member": "a/other"}, {"a/suite": ["a/member"]},
    )
    assert {path: path.read_bytes() for path in before} == before


# ------------------------------------------------------------ regression guards

def test_unique_gate_has_no_fusion_prerequisite_origin():
    import gaia_cli.promotion as promotion

    src = inspect.getsource(promotion.checkUniqueBranchGate) + inspect.getsource(promotion._holds_bucket_origin)
    assert "prerequisites" not in src.replace("fusion-prerequisite Origin", "")
    assert not hasattr(promotion, "_contributor_holds_origin_in")


_DOC_GLOBS = [
    "META.md", "CONTEXT.md", "CLAUDE.md", "GOVERNANCE.md", "AGENTS.md",
    "docs/agents/*.md", ".agents/skills/**/*.md", ".claude/skills/**/*.md",
    "docs/index.html", "docs/trust/leaderboard/index.html",
]
_FORBIDDEN = [
    r"no star floor on Origin",
    r"a 1★ skill can be Origin",
    r"origins? counted in \*{0,2}fusion structure",
    r"Unique gates count origins in fusion structure",
    r"Origin on a node in the generic parent's prerequisites",
    r"first published the technique",
    r"--origin true",
]


@pytest.mark.parametrize("pattern", _FORBIDDEN)
def test_retired_origin_rules_do_not_reappear_in_docs_or_skills(pattern):
    hits = []
    for glob in _DOC_GLOBS:
        for path in ROOT.glob(glob):
            if path.is_file() and re.search(pattern, path.read_text(encoding="utf-8")):
                hits.append(str(path.relative_to(ROOT)))
    assert hits == [], f"retired Origin rule {pattern!r} reappeared in {hits}"
