"""run_meta_sweep: suite roots pass star-bar through their components (#2635)."""

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "run_meta_sweep.py"
spec = importlib.util.spec_from_file_location("run_meta_sweep_under_test", SCRIPT)
sweep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sweep)

BLOB = "https://github.com/acme/kit/blob/main/skills/{}/SKILL.md"


def _item(meta, body="## Overview\nReal text."):
    return {"meta": meta, "body": body, "path": "registry/named/acme/x.md"}


def _finding(skillId, named):
    """The star-bar finding for one record, or None."""
    results = sweep.starBarFindings(named, sweep.is_skill_frozen)
    return next((item for item in results if item["target"] == skillId), None)


def _named(componentLinks):
    named = {"acme/suite": _item({"level": "3★", "suiteComponents": list(componentLinks)})}
    for componentId, link in componentLinks.items():
        named[componentId] = _item({"level": "2★", "links": {"github": link} if link else {}})
    return named


def test_suite_root_without_own_link_passes_when_components_are_linked():
    named = _named({"acme/a": BLOB.format("a"), "acme/b": BLOB.format("b")})
    assert _finding("acme/suite", named) is None


def test_suite_root_names_components_missing_a_blob_link():
    named = _named({"acme/a": BLOB.format("a"), "acme/b": "https://github.com/acme/kit"})
    finding = _finding("acme/suite", named)
    assert finding is not None
    assert "acme/b" in finding["reason"] and "acme/a" not in finding["reason"]


def test_suite_component_missing_from_registry_is_flagged():
    named = _named({"acme/a": BLOB.format("a")})
    named["acme/suite"]["meta"]["suiteComponents"].append("acme/ghost")
    finding = _finding("acme/suite", named)
    assert finding is not None and "acme/ghost" in finding["reason"]


def test_plain_skill_rules_are_unchanged():
    noLink = _item({"level": "3★"})
    tree = _item({"level": "3★", "links": {"github": "https://github.com/acme/kit/tree/main"}})
    good = _item({"level": "3★", "links": {"github": BLOB.format("x")}})
    assert "no links.github" in _finding("acme/x", {"acme/x": noLink})["reason"]
    assert "blob/" in _finding("acme/x", {"acme/x": tree})["reason"]
    assert _finding("acme/x", {"acme/x": good}) is None


def test_nested_suite_component_counts_through_its_own_components():
    named = _named({"acme/a": BLOB.format("a")})
    named["acme/inner"] = _item({"level": "3★", "suiteComponents": ["acme/b"]})
    named["acme/b"] = _item({"level": "2★", "links": {"github": BLOB.format("b")}})
    named["acme/suite"]["meta"]["suiteComponents"].append("acme/inner")
    assert _finding("acme/suite", named) is None
    named["acme/b"]["meta"]["links"] = {"github": "https://github.com/acme/kit"}
    finding = _finding("acme/suite", named)
    assert finding is not None and "acme/b" in finding["reason"]


def test_suite_cycle_does_not_recurse_forever():
    named = {
        "acme/x": _item({"level": "3★", "suiteComponents": ["acme/y"]}),
        "acme/y": _item({"level": "3★", "suiteComponents": ["acme/x"]}),
    }
    finding = _finding("acme/x", named)
    assert finding is not None
