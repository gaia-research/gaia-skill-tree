"""Upstream trace ledger (F9): the matching pattern, pinned on the real November closeout cases. Offline."""

from __future__ import annotations

from scripts.upstream_watcher.trace_classify import (
    AUTO,
    HOLD,
    INFO,
    is_trap_path,
    new_components,
    proposal_for,
    succession_claims,
)
from tests.upstream_watcher.tracekit import CASES, endpoints, frozenVariant, records, registryIndex, row, run

DIAGNOSE_NEW = "https://github.com/mattpocock/skills/blob/main/skills/engineering/diagnosing-bugs/SKILL.md"
CAREER_NEW = "https://github.com/career-ops-hq/career-ops/blob/main/.agents/skills/career-ops/SKILL.md"
DAA_LINE = (
    "Remove the **`resolving-merge-conflicts`** skill. It's no longer needed, and nothing replaces it: the agent "
    "works through an in-progress merge or rebase conflict without a dedicated skill. It leaves the Claude Code "
    "plugin, the README, the `ask-matt` router, and its docs page at "
    "`https://aihero.dev/skills-resolving-merge-conflicts`."
)


def test_diagnose_rename_is_proven_skill_renamed():
    rows, _, _ = run("diagnose-renamed")
    item = row(rows, "mattpocock/diagnose")
    assert item["class"] == "skill-renamed" and item["classCode"] == "C3"
    assert item["confidence"] >= 0.95 and item["tier"] == "proven"
    assert any((e.get("sha") or "").startswith("221ffca96") for e in item["evidence"])
    assert item["autonomy"] == AUTO
    assert item["proposal"]["argv"] == ["gaia", "dev", "update-named", "mattpocock/diagnose", "--github-link", DIAGNOSE_NEW]
    assert item["heldSuggestions"][0]["verb"] == "rename" and item["heldSuggestions"][0]["held"] is True


def test_diagnose_frozen_is_info_with_conflict_flag():
    rows, _, _ = run("diagnose-renamed", metas=[frozenVariant(m) for m in records("diagnose-renamed")])
    item = row(rows, "mattpocock/diagnose")
    assert item["frozen"] is True
    assert item["class"] == "skill-renamed"
    assert item["autonomy"] == INFO
    assert item["frozenConflict"] is True
    assert item["proposal"] is None and item["heldSuggestions"] == []


def test_rename_evidence_blocks_any_freeze_proposal():
    for case in CASES:
        rows, _, _ = run(case)
        for item in rows:
            renamed = any(e["kind"] == "G3" and e["detail"].startswith(("renamed", "folder-moved", "name changed"))
                          for e in item["evidence"])
            if renamed:
                assert (item["proposal"] or {}).get("verb") != "freeze", (case, item["skillId"])
    rows, _, _ = run("diagnose-renamed")
    forced = dict(row(rows, "mattpocock/diagnose"), **{"class": "removed", "frozen": False})
    assert proposal_for(forced) is None


def test_nothing_replaces_is_removed_not_replaced():
    rows, _, _ = run("resolving-merge-conflicts")
    item = row(rows, "mattpocock/resolving-merge-conflicts")
    assert item["class"] == "removed" and item["classCode"] == "C7"
    assert item["autonomy"] == HOLD
    assert not item.get("replacements")
    assert "ask-matt" not in str(item["proposal"])
    claims = succession_claims([DAA_LINE], "resolving-merge-conflicts")
    assert all("ask-matt" not in c["targets"] for c in claims)
    guarded = succession_claims(["`old-skill` is no longer used and not replaced by `ask-matt`."], "old-skill")
    assert guarded and guarded[0]["negated"] is True and guarded[0]["targets"] == []
    before = succession_claims(["Use `ask-matt` now; `old-skill` was dropped."], "old-skill")
    assert before == []  # the target must come after the phrase, which must come after the slug


def test_explicit_arrow_is_removed_replaced_hold():
    rows, _, _ = run("ubiquitous-language")
    item = row(rows, "mattpocock/ubiquitous-language")
    assert item["class"] == "removed-replaced" and item["classCode"] == "C6"
    assert [r["slug"] for r in item["replacements"]] == ["domain-modeling"]
    assert item["tier"] == "strong" and item["confidence"] <= 0.9
    assert item["autonomy"] == HOLD


def test_cross_repo_same_owner_is_candidate_hold():
    rows, _, _ = run("edge-model-compression")
    item = row(rows, "majiayu000/edge-model-compression")
    assert item["class"] == "cross-repo-move" and item["classCode"] == "C5"
    assert item["confidence"] < 0.8 and item["tier"] == "candidate"
    assert item["autonomy"] == HOLD and item["proposal"]["held"] is True
    assert item["candidates"][0]["repo"] == "majiayu000/claude-skill-registry"


def test_fixture_paths_are_never_candidates():
    rows, _, _ = run("graft-transfer")
    item = row(rows, "trailhq/graft")
    assert item["class"] == "removed"
    assert "repo-transferred" in item["flags"]
    assert "fixture-or-retired-path" in item["trapsFired"]
    assert item["candidates"] == [] and item["class"] != "cross-repo-move"
    assert is_trap_path("test/fixtures/skills/graft/SKILL.md")
    assert is_trap_path("skills/in-progress/foo/SKILL.md")
    assert not is_trap_path("skills/engineering/tdd/SKILL.md")


def test_repo_transfer_same_id_relinks():
    rows, _, _ = run("career-ops-transfer")
    item = row(rows, "santifer/career-ops")
    assert item["class"] == "repo-transferred" and item["classCode"] == "C4"
    assert item["tier"] == "proven" and item["repo"]["id"] == 1201476594
    assert item["autonomy"] == AUTO
    assert item["proposal"]["argv"][-1] == CAREER_NEW
    assert "career-ops-hq" in item["attributionNote"]


def test_transfer_with_different_id_is_not_transfer():
    prior = {"rows": [{"skillId": "santifer/career-ops", "kind": "named-skill", "repo": {"id": 999}}]}
    rows, _, _ = run("career-ops-transfer", prior=prior)
    item = row(rows, "santifer/career-ops")
    assert item["class"] != "repo-transferred"
    assert "repo-id-changed" in item["trapsFired"]
    assert item["autonomy"] != AUTO
    fork = dict(endpoints("career-ops-transfer")["repos/santifer/career-ops"], fork=True)
    rows, _, _ = run("career-ops-transfer", extra={"repos/santifer/career-ops": fork})
    item = row(rows, "santifer/career-ops")
    assert item["class"] != "repo-transferred" and "redirect-to-fork" in item["trapsFired"]


def test_divergent_mirrors_hold_and_suites_info():
    rows, _, _ = run("ruflo-broad")
    mirrors = row(rows, "ruvnet/agentdb-advanced")
    assert mirrors["class"] == "link-too-broad" and mirrors["autonomy"] == HOLD
    assert len(mirrors["candidates"]) == 3 and "divergent-mirrors" in mirrors["flags"]
    assert mirrors["proposal"] is None
    suite = row(rows, "ruvnet/ruflo-v3")
    assert suite["class"] == "link-too-broad" and suite["autonomy"] == INFO and "suite-exempt" in suite["flags"]


def test_single_candidate_narrowing_auto():
    tree = endpoints("ruflo-broad")["repos/ruvnet/ruflo/git/trees/main?recursive=1"]
    keep = [e for e in tree["tree"] if e["path"] == ".agents/skills/agentdb-advanced/SKILL.md"]
    sha = keep[0]["sha"]
    extra = {
        "repos/ruvnet/ruflo/git/trees/main?recursive=1": dict(tree, tree=keep),
        f"repos/ruvnet/ruflo/git/blobs/{sha}": {"encoding": "utf-8", "content": "---\nname: agentdb-advanced\n---\n"},
    }
    rows, _, _ = run("ruflo-broad", extra=extra)
    item = row(rows, "ruvnet/agentdb-advanced")
    assert item["tier"] == "proven" and "single-candidate" in item["flags"]
    assert item["autonomy"] == AUTO
    assert item["proposal"]["argv"][-1] == "https://github.com/ruvnet/ruflo/blob/main/.agents/skills/agentdb-advanced/SKILL.md"


def test_engineering_new_components_exclude_in_progress_and_present():
    rows, _, _ = run("engineering-components")
    found = {r["skillId"] for r in rows if r["class"] == "new-upstream-component"}
    assert found == {f"mattpocock/{s}" for s in
                     ("ask-matt", "codebase-design", "domain-modeling", "implement", "implement-spec", "pr", "retro", "tdd")}
    component = row(rows, "mattpocock/tdd")
    assert component["autonomy"] == HOLD and component["proposal"]["verb"] == "intake"
    assert component["parentSuite"] == "mattpocock/engineering"
    assert all("in-progress" not in r["observed"]["path"] for r in rows if r["class"] == "new-upstream-component")
    suppressed = {s["slug"]: s["reason"] for s in component["suppressed"]}
    assert suppressed["diagnosing-bugs"].startswith("registry-")
    metas = records("engineering-components")
    paths = ["skills/in-progress/wip/SKILL.md", "skills/deprecated/old/SKILL.md", "skills/fresh/SKILL.md"]
    direct = new_components(paths, "skills", registryIndex(metas), contributor="mattpocock",
                            componentSlugs=[], fullName="mattpocock/skills", ref="main")
    assert [c["slug"] for c in direct["candidates"]] == ["fresh"]


def test_static_name_mismatch_is_not_rename():
    rows, _, _ = run("pytest-static-name")
    item = row(rows, "0xdarkmatter/pytest-patterns")
    assert item["class"] == "name-mismatch-static" and item["classCode"] == "C11"
    assert item["autonomy"] == INFO and item["proposal"] is None


def test_ref_missing_is_hold():
    rows, _, _ = run("graphify-ref")
    item = row(rows, "safishamsi/graphify")
    assert item["class"] == "ref-missing" and item["classCode"] == "C13"
    assert item["autonomy"] == HOLD and item["proposal"]["held"] is True
    assert item["candidates"][0]["ref"] == "main"


def test_installable_false_is_not_frozen():
    rows, _, _ = run("laravel-registry-only")
    item = row(rows, "laravel/upgrade-laravel-v13")
    assert records("laravel-registry-only")[0]["installable"] is False
    assert item["frozen"] is False
    assert item["class"] == "untracked" and item["classCode"] == "C12" and item["autonomy"] == INFO
