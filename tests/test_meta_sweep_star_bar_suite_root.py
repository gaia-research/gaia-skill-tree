"""Regression for issue #2635: the meta-sweep star-bar check and suite roots.

A skill carrying ``suiteComponents`` needs no ``links.github`` of its own; each
component carries its own ``blob/branch/subpath`` link, so the star bar is
checked on the components. Non-suite 3-star-plus skills still need a link, and
frozen skills are skipped by the sweep before this check runs.
"""

from __future__ import annotations

import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
sys.path.insert(0, os.path.join(REPO_ROOT, "scripts"))

from run_meta_sweep import is_skill_frozen, starBarFindings  # noqa: E402

BLOB = "https://github.com/o/r/blob/main/skills/x/SKILL.md"


def entry(skillId, level="3★", github=None, components=None, **extra):
    meta = {"id": skillId, "level": level, **extra}
    if github is not None:
        meta["links"] = {"github": github}
    if components is not None:
        meta["suiteComponents"] = components
    return {"meta": meta, "path": f"registry/named/{skillId}.md"}


def run(named, skillId, stars=3):
    return starBarFindings(skillId, named[skillId], named, stars)


def test_suite_root_with_all_component_blobs_has_no_finding():
    named = {
        "o/root": entry("o/root", components=["o/a", "o/b"]),
        "o/a": entry("o/a", "2★", BLOB),
        "o/b": entry("o/b", "2★", BLOB),
    }
    assert run(named, "o/root") == []


def test_suite_root_with_component_lacking_blob_is_flagged_by_component():
    named = {
        "o/root": entry("o/root", components=["o/a", "o/b", "o/c"]),
        "o/a": entry("o/a", "2★", BLOB),
        "o/b": entry("o/b", "2★", "https://github.com/o/r/tree/main/skills/b"),
        "o/c": entry("o/c", "2★"),
    }
    findings = run(named, "o/root")
    assert len(findings) == 1
    assert "o/b" in findings[0]["reason"] and "o/c" in findings[0]["reason"]
    assert "o/a" not in findings[0]["reason"]


def test_suite_root_with_unresolvable_component_is_flagged():
    named = {"o/root": entry("o/root", components=["o/ghost"])}
    findings = run(named, "o/root")
    assert len(findings) == 1 and "o/ghost" in findings[0]["reason"]


def test_non_suite_skill_without_github_is_still_flagged():
    named = {"o/solo": entry("o/solo")}
    findings = run(named, "o/solo")
    assert len(findings) == 1 and "no links.github" in findings[0]["reason"]


def test_non_suite_skill_with_non_blob_link_is_still_flagged():
    named = {"o/solo": entry("o/solo", github="https://github.com/o/r/tree/main")}
    findings = run(named, "o/solo")
    assert len(findings) == 1 and "blob/" in findings[0]["reason"]


def test_suite_root_with_own_link_is_not_flagged():
    named = {
        "o/root": entry("o/root", github="https://github.com/o/r", components=["o/a"]),
        "o/a": entry("o/a", "2★", BLOB),
    }
    assert run(named, "o/root") == []


def test_frozen_skill_is_skipped_by_the_sweep_guard():
    assert is_skill_frozen({"id": "o/x", "frozen": True})
