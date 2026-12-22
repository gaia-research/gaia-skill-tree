"""Regression for #2635: the meta-sweep Star Bar judges suite roots by their components.

A skill with ``suiteComponents`` needs no ``links.github`` of its own (CLAUDE.md
§ Curation Guidelines, and ``_preflight_starbar_blob_link`` exempts it the same
way). The sweep used to flag every 3★+ suite root without a link; it must now
flag a suite root only when one of its (recursively expanded) components lacks a
concrete ``blob/`` link.
"""

from __future__ import annotations

import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
sys.path.insert(0, os.path.join(REPO_ROOT, "scripts"))

from run_meta_sweep import starBarFindings  # noqa: E402

BLOB = "https://github.com/o/r/blob/main/skills/{}/SKILL.md"


def skill(skillId, level, github=None, components=None, frozen=False):
    meta = {"id": skillId, "level": level}
    if github is not None:
        meta["links"] = {"github": github}
    if components is not None:
        meta["suiteComponents"] = components
    if frozen:
        meta["frozen"] = True
    return skillId, {"meta": meta, "body": "", "path": f"registry/named/{skillId}.md"}


def sweep(*skills):
    named = dict(skills)
    return {f["target"]: f["reason"] for f in starBarFindings(named, lambda d: bool(d.get("frozen")))}


def test_suite_root_without_link_passes_when_components_have_blob_links():
    assert sweep(
        skill("a/suite", "4★", components=["a/x", "a/y"]),
        skill("a/x", "2★", BLOB.format("x")),
        skill("a/y", "3★", BLOB.format("y")),
    ) == {}


def test_suite_root_flagged_when_a_component_lacks_a_blob_link():
    found = sweep(
        skill("a/suite", "3★", components=["a/x", "a/y"]),
        skill("a/x", "2★", BLOB.format("x")),
        skill("a/y", "2★", "https://github.com/o/r"),
    )
    assert list(found) == ["a/suite"]
    assert "a/y (links.github https://github.com/o/r)" in found["a/suite"]
    assert "a/x" not in found["a/suite"]


def test_suite_root_link_does_not_mask_component_gaps():
    found = sweep(
        skill("a/suite", "4★", "https://github.com/o/r", components=["a/x"]),
        skill("a/x", "2★"),
    )
    assert "a/x (links.github missing)" in found["a/suite"]


def test_unknown_component_is_reported():
    found = sweep(skill("a/suite", "3★", components=["a/ghost"]))
    assert "a/ghost (not a named record)" in found["a/suite"]


def test_nested_suites_expand_to_leaf_components():
    good = sweep(
        skill("a/top", "5★", components=["a/mid"]),
        skill("a/mid", "4★", components=["a/x"]),
        skill("a/x", "2★", BLOB.format("x")),
    )
    assert good == {}
    bad = sweep(
        skill("a/top", "5★", components=["a/mid"]),
        skill("a/mid", "2★", components=["a/x"]),
        skill("a/x", "2★"),
    )
    assert list(bad) == ["a/top"] and "a/x (links.github missing)" in bad["a/top"]


def test_cycle_is_reported_not_followed():
    found = sweep(
        skill("a/p", "3★", components=["a/q"]),
        skill("a/q", "3★", components=["a/p"]),
    )
    assert "suite cycle" in found["a/p"] and "suite cycle" in found["a/q"]


def test_shared_component_is_not_a_cycle():
    assert sweep(
        skill("a/top", "4★", components=["a/left", "a/right"]),
        skill("a/left", "2★", components=["a/x"]),
        skill("a/right", "2★", components=["a/x"]),
        skill("a/x", "2★", BLOB.format("x")),
    ) == {}


def test_non_suite_rules_unchanged():
    found = sweep(
        skill("a/none", "3★"),
        skill("a/root", "4★", "https://github.com/o/r"),
        skill("a/ok", "3★", BLOB.format("ok")),
        skill("a/low", "2★"),
        skill("a/frozen", "4★", frozen=True),
    )
    assert set(found) == {"a/none", "a/root"}
    assert found["a/none"] == "3★ skill has no links.github"
    assert "does not point to a concrete blob/ path" in found["a/root"]


def test_component_reached_twice_is_listed_once():
    found = sweep(
        skill("a/top", "4★", components=["a/left", "a/right"]),
        skill("a/left", "2★", components=["a/x"]),
        skill("a/right", "2★", components=["a/x"]),
        skill("a/x", "2★"),
    )
    assert found["a/top"].count("a/x (") == 1


def test_frozen_component_is_never_recommended_for_edit():
    assert sweep(
        skill("a/suite", "4★", components=["a/x", "a/cold"]),
        skill("a/x", "2★", BLOB.format("x")),
        skill("a/cold", "3★", "https://github.com/o/r", frozen=True),
    ) == {}
