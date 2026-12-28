"""Unit tests for gaia_cli.taxonomy — the Yggdrasil II taxonomy authority (PR1).

Covers:
  - Ygg I input shapes   (type: 'ultimate' / 'unique' / 'extra')
  - Ygg II input shapes  (type: 'fusion' / 'basic' + suiteComponents)
  - the full rank ladder 0..6 across all three branches
  - the absent-field fallback (raw entry vs pre-resolved entry)
  - assertion that NO banned words ('Transcendent', 'Hardened') are ever emitted

Run: PYTHONIOENCODING=utf-8 PYTHONPATH=./src python -m pytest tests/test_taxonomy.py -q
"""

import json
import re
from pathlib import Path
from unittest.mock import patch

import pytest

from gaia_cli import formatting, taxonomy


BANNED = ("Transcendent", "Hardened")


# ---------------------------------------------------------------------------
# levelNum
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("raw,expected", [
    (None, 0),
    (0, 0),
    (3, 3),
    (6, 6),
    (99, 6),      # clamp high
    (-1, 0),      # clamp low
    ("4★", 4),
    ("5", 5),
    ("2 star", 2),
    ("", 0),
    ("garbage", 0),
    (True, 0),    # bool guard
])
def test_levelNum(raw, expected):
    assert taxonomy.levelNum(raw) == expected


# ---------------------------------------------------------------------------
# resolveDisplayBranch — canonical (type-independent) semantics
# ---------------------------------------------------------------------------

def test_branch_standard_below_4_no_suite():
    for lvl in range(0, 4):
        n = taxonomy.normalize({"type": "basic", "level": f"{lvl}★"})
        assert taxonomy.resolveDisplayBranch(n) == "standard", lvl


def test_branch_suite_when_suitecomponents_any_rank():
    # SYNTHESIS RULE: suite-presence decides branch FIRST — at ANY rank 1..6.
    for lvl in range(1, 7):
        n = taxonomy.normalize({"type": "fusion", "level": f"{lvl}★",
                                "suiteComponents": ["a", "b"]})
        assert taxonomy.resolveDisplayBranch(n) == "suite", lvl


def test_branch_unique_when_4plus_no_suitecomponents():
    for lvl in (4, 5, 6):
        n = taxonomy.normalize({"type": "fusion", "level": f"{lvl}★"})
        assert taxonomy.resolveDisplayBranch(n) == "unique", lvl


def test_branch_type_independent_basic_4star_no_suite_is_unique():
    # A basic 4★ with no suiteComponents is UNIQUE (type is never consulted).
    n = taxonomy.normalize({"type": "basic", "level": "4★"})
    assert taxonomy.resolveDisplayBranch(n) == "unique"


def test_branch_basic_carrying_suitecomponents_is_suite():
    # Orthogonality: a basic node carrying suiteComponents is Suite at any rank.
    n = taxonomy.normalize({"type": "basic", "level": "5★",
                            "suiteComponents": ["x"]})
    assert taxonomy.resolveDisplayBranch(n) == "suite"


def test_branch_low_rank_suite_is_still_suite():
    # SYNTHESIS: a 3★ node WITH suiteComponents is 'suite' (NOT 'standard').
    for lvl in (1, 2, 3):
        n = taxonomy.normalize({"type": "fusion", "level": f"{lvl}★",
                                "suiteComponents": ["a"]})
        assert taxonomy.resolveDisplayBranch(n) == "suite", lvl


# ---------------------------------------------------------------------------
# Ygg I input shapes — normalize() fork
# ---------------------------------------------------------------------------

def test_ygg1_ultimate_maps_to_suite():
    # Ygg I: type='ultimate' was a suite carrier. Fold to suite at 4★+.
    n = taxonomy.normalize({"type": "ultimate", "level": "5★"},
                           taxonomy.EPOCH_YGG_I)
    assert n["suiteComponentsPresent"] is True
    assert taxonomy.resolveDisplayBranch(n) == "suite"


def test_ygg1_extra_maps_to_suite():
    n = taxonomy.normalize({"type": "extra", "level": "4★"},
                           taxonomy.EPOCH_YGG_I)
    assert taxonomy.resolveDisplayBranch(n) == "suite"


def test_ygg1_unique_maps_to_unique():
    # Ygg I: type='unique' at 4★+ with no suiteComponents -> unique.
    n = taxonomy.normalize({"type": "unique", "level": "4★"},
                           taxonomy.EPOCH_YGG_I)
    assert taxonomy.resolveDisplayBranch(n) == "unique"


def test_ygg1_ultimate_below_4_is_suite():
    # SYNTHESIS: a legacy suite carrier folds to suiteComponentsPresent, and
    # suite-presence decides branch at any rank -> 'suite' even below 4★.
    n = taxonomy.normalize({"type": "ultimate", "level": "3★"},
                           taxonomy.EPOCH_YGG_I)
    assert taxonomy.resolveDisplayBranch(n) == "suite"


def test_ygg2_type_never_consulted():
    # Under Ygg II, type is display-irrelevant: fusion vs basic at same
    # rank/suiteComponents produce the same branch.
    a = taxonomy.normalize({"type": "fusion", "level": "4★"})
    b = taxonomy.normalize({"type": "basic", "level": "4★"})
    assert taxonomy.resolveDisplayBranch(a) == taxonomy.resolveDisplayBranch(b) == "unique"


# ---------------------------------------------------------------------------
# rank ladder 0..6 across all three branches
# ---------------------------------------------------------------------------

SHARED_EXPECT = {0: "Basic", 1: "Awakened", 2: "Named", 3: "Evolved"}
SUITE_EXPECT = {4: "Extra", 5: "Ultimate", 6: "Apex"}
UNIQUE_EXPECT = {4: "Unique", 5: "Unique Ultimate", 6: "Unique Impossible"}


def test_rankword_shared_ladder_all_branches():
    # 0-3★ is branch-agnostic.
    for branch in ("standard", "suite", "unique"):
        for lvl, word in SHARED_EXPECT.items():
            assert taxonomy.rankWord(f"{lvl}★", branch) == word, (lvl, branch)


def test_rankword_suite_ladder():
    for lvl, word in SUITE_EXPECT.items():
        assert taxonomy.rankWord(f"{lvl}★", "suite") == word


def test_rankword_unique_ladder():
    for lvl, word in UNIQUE_EXPECT.items():
        assert taxonomy.rankWord(f"{lvl}★", "unique") == word


def test_ranklabel_format():
    assert taxonomy.rankLabel("5★", "unique") == "Unique Ultimate · 5★"
    assert taxonomy.rankLabel(4, "suite") == "Extra · 4★"
    assert taxonomy.rankLabel("2★", "standard") == "Named · 2★"


def test_ranklabel_full_ladder_never_banned():
    for branch in ("standard", "suite", "unique"):
        for lvl in range(0, 7):
            label = taxonomy.rankLabel(f"{lvl}★", branch)
            for bad in BANNED:
                assert bad not in label, (lvl, branch, label)


def test_rankword_full_ladder_never_banned():
    for branch in ("standard", "suite", "unique"):
        for lvl in range(0, 7):
            word = taxonomy.rankWord(f"{lvl}★", branch)
            for bad in BANNED:
                assert bad not in word, (lvl, branch, word)


# ---------------------------------------------------------------------------
# Absent-field fallback — raw vs pre-resolved
# ---------------------------------------------------------------------------

def test_fallback_raw_entry_derives_branch():
    # No emitted branch/rank fields; derive from type-independent logic.
    raw = {"type": "fusion", "level": "5★", "suiteComponents": ["a"]}
    n = taxonomy.normalize(raw)
    assert n["branch"] is None            # nothing pre-resolved
    assert taxonomy.resolveDisplayBranch(n) == "suite"


def test_fallback_preresolved_branch_honored_verbatim():
    # A stale snapshot emitted branch='suite' even though raw logic would say
    # 'unique' (no suiteComponents). The pre-resolved field wins.
    entry = {"type": "fusion", "level": "5★", "branch": "suite"}
    n = taxonomy.normalize(entry)
    assert n["branch"] == "suite"
    assert taxonomy.resolveDisplayBranch(n) == "suite"


def test_fallback_preresolved_rank_field():
    # `rank` field takes precedence over `level`/`namedMaxLevel`.
    n = taxonomy.normalize({"rank": 6, "suiteComponents": ["a"]})
    assert n["rank"] == 6
    assert taxonomy.resolveDisplayBranch(n) == "suite"


def test_fallback_namedmaxlevel_when_no_level():
    # gaia.json generic nodes carry only namedMaxLevel.
    n = taxonomy.normalize({"type": "fusion", "namedMaxLevel": "5★"})
    assert n["rank"] == 5
    assert taxonomy.resolveDisplayBranch(n) == "unique"  # no suiteComponents


def test_fallback_unrecognised_branch_field_is_derived():
    entry = {"type": "fusion", "level": "4★", "branch": "bogus"}
    n = taxonomy.normalize(entry)
    assert n["branch"] is None
    assert taxonomy.resolveDisplayBranch(n) == "unique"


def test_branchFor_convenience_raw():
    assert taxonomy.branchFor({"type": "basic", "level": "2★"}) == "standard"
    assert taxonomy.branchFor({"type": "fusion", "level": "4★",
                               "suiteComponents": ["a"]}) == "suite"
    assert taxonomy.branchFor({"type": "fusion", "level": "4★"}) == "unique"


def test_normalize_none_entry():
    n = taxonomy.normalize(None)
    assert n["rank"] == 0
    assert taxonomy.resolveDisplayBranch(n) == "standard"


# ---------------------------------------------------------------------------
# medallion
# ---------------------------------------------------------------------------

def test_medallion_tokens_decorated_ranks():
    # 4..6★: the suite/unique glyph renders.
    assert taxonomy.medallion("unique", 4) == taxonomy.MEDALLION_UNIQUE
    assert taxonomy.medallion("suite", 6) == taxonomy.MEDALLION_SUITE
    assert taxonomy.medallion("standard", 5) == taxonomy.MEDALLION_STANDARD
    # unknown branch -> neutral standard glyph
    assert taxonomy.medallion("wat", 5) == taxonomy.MEDALLION_STANDARD


def test_medallion_distinct_at_high_rank():
    tokens = {taxonomy.medallion(b, 5) for b in ("unique", "suite", "standard")}
    assert len(tokens) == 3


def test_medallion_none_rank_assumes_decorated():
    # rank=None (unknown) => assume decorated so branch glyph still resolves.
    assert taxonomy.medallion("suite", None) == taxonomy.MEDALLION_SUITE
    assert taxonomy.medallion("unique", None) == taxonomy.MEDALLION_UNIQUE


# ---------------------------------------------------------------------------
# BRANCH vs DECORATION split (founder ruling v2)
# ---------------------------------------------------------------------------

def test_suite_below_4_uses_shared_word_not_suite_word():
    # A suite-branch node at 1/2/3★ reads the SHARED word, NOT Extra/etc.
    assert taxonomy.rankWord("1★", "suite") == "Awakened"
    assert taxonomy.rankWord("2★", "suite") == "Named"
    assert taxonomy.rankWord("3★", "suite") == "Evolved"


def test_suite_4to6_uses_suite_words():
    assert taxonomy.rankWord("4★", "suite") == "Extra"
    assert taxonomy.rankWord("5★", "suite") == "Ultimate"
    assert taxonomy.rankWord("6★", "suite") == "Apex"


def test_suite_below_4_uses_plain_glyph_not_suite_glyph():
    # A suite-branch node below 4★ uses the plain glyph, NOT the suite glyph.
    for lvl in (1, 2, 3):
        assert taxonomy.medallion("suite", lvl) == taxonomy.MEDALLION_STANDARD, lvl


def test_suite_4to6_uses_suite_glyph():
    for lvl in (4, 5, 6):
        assert taxonomy.medallion("suite", lvl) == taxonomy.MEDALLION_SUITE, lvl


def test_unique_below_4_guard_shared_word_and_plain_glyph():
    # Unique only exists 4..6 by construction, but guard the below-4 case.
    assert taxonomy.rankWord("2★", "unique") == "Named"
    assert taxonomy.medallion("unique", 2) == taxonomy.MEDALLION_STANDARD


def test_unique_4to6_words_and_glyph():
    assert taxonomy.rankWord("4★", "unique") == "Unique"
    assert taxonomy.rankWord("5★", "unique") == "Unique Ultimate"
    assert taxonomy.rankWord("6★", "unique") == "Unique Impossible"
    for lvl in (4, 5, 6):
        assert taxonomy.medallion("unique", lvl) == taxonomy.MEDALLION_UNIQUE


def test_decoration_split_never_banned():
    # Across every (branch, rank) the decoration split must never emit banned words.
    for branch in ("standard", "suite", "unique"):
        for lvl in range(0, 7):
            word = taxonomy.rankWord(f"{lvl}★", branch)
            for bad in BANNED:
                assert bad not in word, (lvl, branch, word)


# ---------------------------------------------------------------------------
# suiteComponentsPresent edge cases
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("entry,expected", [
    ({"suiteComponents": ["a"]}, True),
    ({"suiteComponents": []}, False),
    ({"suiteComponents": None}, False),
    ({}, False),
    ({"suiteComponents": ("a", "b")}, True),
])
def test_suite_components_present(entry, expected):
    assert taxonomy.suiteComponentsPresent(entry) is expected


# ---------------------------------------------------------------------------
# typeFor (the live type of a raw entry, old user data included)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("entry,expected", [
    ({"type": "basic"}, "basic"),
    ({"type": "fusion", "prerequisites": ["a"]}, "fusion"),
    # structure wins over the stored word
    ({"type": "basic", "prerequisites": ["a"]}, "fusion"),
    ({"type": "unique", "prerequisites": ["a"]}, "fusion"),
    ({"prerequisites": ["a"]}, "fusion"),
    # no prerequisites on the entry: the stored word is all there is
    ({"type": "fusion"}, "fusion"),
    ({"type": "extra"}, "fusion"),
    ({"type": "ultimate"}, "fusion"),
    ({"type": "unique"}, "basic"),
    ({"type": "custom"}, "basic"),
    ({}, "basic"),
    (None, "basic"),
    # malformed user data: a live type, never an exception
    ({"type": ["extra"]}, "basic"),
    ({"type": {"a": 1}, "prerequisites": None}, "basic"),
    ({"type": "fusion", "prerequisites": 5}, "fusion"),
])
def test_type_for_only_returns_live_types(entry, expected):
    assert taxonomy.typeFor(entry) == expected


def test_type_tables_cover_exactly_the_live_types():
    assert set(taxonomy.TYPE_ORDER) == set(taxonomy.TYPE_GLYPH) == {"basic", "fusion"}
    assert set(taxonomy.RETIRED_TYPES.values()) <= set(taxonomy.TYPE_GLYPH)
    assert taxonomy.TYPE_GLYPH["fusion"] != taxonomy.MEDALLION_SUITE


def test_every_type_glyph_table_agrees():
    """meta.json, its copies, the fallback and the skill explorer use one mark."""
    root = Path(__file__).resolve().parents[1]
    for copy in ("registry/schema", "src/gaia_cli/data/registry/schema", "docs/schema"):
        meta = json.loads((root / copy / "meta.json").read_text(encoding="utf-8"))
        assert meta["types"]["symbols"] == taxonomy.TYPE_GLYPH, copy
    assert formatting.TYPE_SYMBOLS == taxonomy.TYPE_GLYPH
    with patch("gaia_cli.formatting.os.path.isfile", return_value=False):
        assert formatting._load_types_from_meta()[0] == taxonomy.TYPE_GLYPH
    explorer = (root / "docs" / "js" / "skill-explorer.js").read_text(encoding="utf-8")
    table = re.search(r"var TYPE_GLYPH = \{([^}]*)\}", explorer).group(1)
    assert dict(re.findall(r"(\w+): '(.)'", table)) == taxonomy.TYPE_GLYPH
