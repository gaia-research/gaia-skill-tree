"""Upstream trace ledger (F9): the matching pattern, pinned on the real November closeout cases. Offline."""

from __future__ import annotations

import pytest

from scripts.upstream_watcher.trace_classify import (
    AUTO,
    HOLD,
    INFO,
    is_trap_path,
    new_components,
    proposal_for,
    succession_claims,
)
from scripts.upstream_watcher.trace_github import CODE_SEARCH_LIMIT, FixtureTraceTransport
from scripts.upstream_watcher.trace_ledger import build_ledger, merge_prior
from scripts.upstream_watcher.transport import VirtualClock
from scripts.upstream_watcher.live import UnknownEvidenceError
from tests.upstream_watcher.tracekit import (
    CASES,
    FIXTURES,
    NOW,
    endpoints,
    frozenVariant,
    records,
    registryIndex,
    row,
    run,
)

DIAGNOSE_NEW = "https://github.com/mattpocock/skills/blob/main/skills/engineering/diagnosing-bugs/SKILL.md"
CAREER_NEW = "https://github.com/career-ops-hq/career-ops/blob/main/.agents/skills/career-ops/SKILL.md"
# A prior read where santifer/career-ops resolved without a redirect: its id is the pre-redirect identity.
CAREER_PRIOR = {"rows": [{"skillId": "santifer/career-ops", "kind": "named-skill",
                          "repo": {"id": 1201476594, "fullName": "santifer/career-ops"}}]}
RMC = "mattpocock/resolving-merge-conflicts"
SKILLS_TREE = "repos/mattpocock/skills/git/trees/main?recursive=1"
RMC_SEARCH = "search/code?q=resolving-merge-conflicts%20filename%3ASKILL.md%20user%3Amattpocock&per_page=20"
UL_COMMIT = "repos/mattpocock/skills/commits/c66bdeeee002d81e3f8b21403c07f9a0d7bea6da"
UL_SEARCH = "search/code?q=ubiquitous-language%20filename%3ASKILL.md%20user%3Amattpocock&per_page=20"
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
    rows, _, _ = run("career-ops-transfer", prior=CAREER_PRIOR)
    item = row(rows, "santifer/career-ops")
    assert item["class"] == "repo-transferred" and item["classCode"] == "C4"
    assert item["tier"] == "proven" and item["repo"]["id"] == 1201476594
    assert "repo-id-unverified" not in item["flags"]
    assert item["autonomy"] == AUTO
    assert item["proposal"]["argv"][-1] == CAREER_NEW
    assert "career-ops-hq" in item["attributionNote"]


def test_transfer_needs_a_pre_redirect_id():
    """Review r1/r2 P2: a redirect is proven only when its destination id equals an id stored from a read where the
    recorded name resolved WITHOUT a redirect. Observing the destination again never promotes it."""
    clock = VirtualClock(NOW)
    rows, cache, _ = run("career-ops-transfer", clock=clock)  # first run: redirected, no prior ledger
    item = row(rows, "santifer/career-ops")
    assert item["class"] == "repo-transferred" and item["tier"] != "proven"
    assert "repo-id-unverified" in item["flags"]
    assert item["autonomy"] == HOLD and item["proposal"]["held"] is True
    merge_prior(rows, None, clock)
    assert "firstSeenId" not in item["repo"]  # a redirect destination's id is never stored as first-seen
    ledger = build_ledger(rows, {"generatedAt": NOW}, cache)
    clock.advance_hours(24)
    rows, cache, _ = run("career-ops-transfer", prior=ledger, clock=clock)  # second redirected run
    item = row(rows, "santifer/career-ops")
    assert item["tier"] != "proven" and "repo-id-unverified" in item["flags"]
    assert item["autonomy"] == HOLD

    # A run that first saw the original name unredirected, then a redirect with the same id, is proven.
    clock = VirtualClock(NOW)
    original = dict(endpoints("career-ops-transfer")["repos/santifer/career-ops"], full_name="santifer/career-ops")
    rows, cache, _ = run("career-ops-transfer", clock=clock, extra={"repos/santifer/career-ops": original})
    merge_prior(rows, None, clock)
    item = row(rows, "santifer/career-ops")
    assert item["repo"]["firstSeenId"] == 1201476594 and item["repo"]["firstSeenFor"] == "santifer/career-ops"
    ledger = build_ledger(rows, {"generatedAt": NOW}, cache)
    clock.advance_hours(24)
    rows, _, _ = run("career-ops-transfer", prior=ledger, clock=clock)
    item = row(rows, "santifer/career-ops")
    assert item["class"] == "repo-transferred" and item["tier"] == "proven"
    assert "repo-id-unverified" not in item["flags"] and item["autonomy"] == AUTO
    recreated = dict(endpoints("career-ops-transfer")["repos/santifer/career-ops"], id=42)
    rows, _, _ = run("career-ops-transfer", prior=ledger, clock=clock, extra={"repos/santifer/career-ops": recreated})
    item = row(rows, "santifer/career-ops")
    assert item["class"] != "repo-transferred" and "repo-id-changed" in item["trapsFired"]


def test_transfer_with_different_id_is_not_transfer():
    prior = {"rows": [{"skillId": "santifer/career-ops", "kind": "named-skill",
                       "repo": {"id": 999, "fullName": "santifer/career-ops"}}]}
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


# --------------------------------------------------------------------------------------------------------------
# Review r1 regressions
# --------------------------------------------------------------------------------------------------------------


def test_negated_succession_never_yields_a_replacement():
    """Review r1 P1: negation anywhere between the old name and the target voids the claim (C6)."""
    for text in (
        "`old-skill` was never replaced by `new-skill`.",
        "`old-skill` was not actually replaced by `new-skill`.",
        "`old-skill` has not, in the end, been superseded by `new-skill`.",
        "`old-skill` is no longer merged into `new-skill`.",
        "`old-skill` wasn't moved to `new-skill`.",
        "`old-skill`: nothing replaces it, though `new-skill` is close.",
        "`old-skill` has no replacement; see `new-skill`.",
    ):
        claims = succession_claims([text], "old-skill")
        assert claims, text
        assert all(c["negated"] and c["targets"] == [] for c in claims), text
    assert not [c for c in succession_claims([DAA_LINE], "resolving-merge-conflicts") if not c["negated"]]
    positive = succession_claims(["`old-skill` was replaced by `new-skill`."], "old-skill")
    assert positive == [{"line": "`old-skill` was replaced by `new-skill`.", "targets": ["new-skill"],
                         "negated": False, "phrase": "replaced by"}]


def test_negated_changeset_is_not_removed_replaced():
    commit = endpoints("ubiquitous-language")[UL_COMMIT]
    files = []
    for entry in commit["files"]:
        if entry["filename"].startswith(".changeset/"):
            entry = dict(entry, patch=entry["patch"].replace(
                "**`ubiquitous-language`** \u2192 **`/domain-modeling`**",
                "**`ubiquitous-language`** was never replaced by **`/domain-modeling`**"))
            assert "never replaced by" in entry["patch"]
        files.append(entry)
    extra = {UL_COMMIT: dict(commit, files=files), UL_SEARCH: {"items": []}}
    rows, _, _ = run("ubiquitous-language", extra=extra)
    item = row(rows, "mattpocock/ubiquitous-language")
    assert item["class"] == "removed" and not item.get("replacements")
    assert "negated-succession" in item["trapsFired"]
    assert "replaced by" not in str(item["proposal"])


def splitMove(*paths: str, name: str = "resolving-merge-conflicts") -> dict:
    """The resolving-merge-conflicts fixture plus SKILL.md files under other directories carrying ``name``."""
    tree = endpoints("resolving-merge-conflicts")[SKILLS_TREE]
    entries = list(tree["tree"])
    extra = {}
    for n, path in enumerate(paths):
        sha = f"{n + 1:040x}"
        entries.append({"path": path, "sha": sha, "type": "blob"})
        extra[f"repos/mattpocock/skills/git/blobs/{sha}"] = {"encoding": "utf-8", "content": f"---\nname: {name}\n---\n"}
    extra[SKILLS_TREE] = dict(tree, tree=entries)
    return extra


def test_split_move_into_differently_named_folder_is_not_removed():
    """Review r1 P1: a remove in one commit and an add in another, under a new folder name, is a move (C2)."""
    moved = "skills/engineering/merge-conflict-helper/SKILL.md"
    rows, _, _ = run("resolving-merge-conflicts", extra=splitMove(moved))
    item = row(rows, RMC)
    assert item["class"] == "path-moved" and item["tier"] == "strong"
    assert item["newUrl"] == f"https://github.com/mattpocock/skills/blob/main/{moved}"
    assert item["autonomy"] == HOLD and item["proposal"]["verb"] == "update-named" and item["proposal"]["held"]
    assert "split-move-same-name" in item["trapsChecked"]
    rows, _, _ = run("resolving-merge-conflicts", extra=splitMove(moved, "skills/misc/merge-conflicts/SKILL.md"))
    item = row(rows, RMC)
    assert item["class"] == "path-moved" and item["tier"] == "candidate" and len(item["candidates"]) == 2
    assert item["autonomy"] == HOLD and item["proposal"] is None
    rows, _, _ = run("resolving-merge-conflicts", extra=splitMove("test/fixtures/merge/SKILL.md"))
    assert row(rows, RMC)["class"] == "removed"  # a trap path never counts as the move


def test_failed_search_or_name_read_is_not_removed():
    """Review r1 P1: a failed or unavailable move check is unobserved, never a negative."""
    for failure in ({"__status__": 503}, {"__status__": 429}):
        rows, _, _ = run("resolving-merge-conflicts", extra={RMC_SEARCH: failure})
        item = row(rows, RMC)
        assert item["class"] == "unobserved" and item["autonomy"] == INFO, failure
        assert item["proposal"] is None and "unknown-read" in item["flags"]
    tree = endpoints("resolving-merge-conflicts")[SKILLS_TREE]
    some = next(e["sha"] for e in tree["tree"] if e["path"].endswith("/SKILL.md"))
    rows, _, _ = run("resolving-merge-conflicts", extra={f"repos/mattpocock/skills/git/blobs/{some}": {"__status__": 502}})
    item = row(rows, RMC)
    assert item["class"] == "unobserved" and item["proposal"] is None
    rows, _, _ = run("resolving-merge-conflicts", extra={SKILLS_TREE: dict(tree, truncated=True)})
    assert row(rows, RMC)["class"] != "removed"
    spent = FixtureTraceTransport(FIXTURES / "resolving-merge-conflicts")
    spent.searches = CODE_SEARCH_LIMIT
    with pytest.raises(UnknownEvidenceError):
        spent.code_search("resolving-merge-conflicts filename:SKILL.md user:mattpocock")


def test_unreadable_cross_repo_hit_is_not_removed():
    """Review r2: a 404 on a same-owner search hit leaves the candidate unresolved: unobserved, never removed."""
    hit = {"path": "skills/resolving-merge-conflicts/SKILL.md",
           "repository": {"fork": False, "full_name": "mattpocock/other-skills", "id": 7, "owner": {"login": "mattpocock"}}}
    contents = "repos/mattpocock/other-skills/contents/skills/resolving-merge-conflicts/SKILL.md"
    for failure in ({"__status__": 404}, {"__status__": 502}):
        rows, _, _ = run("resolving-merge-conflicts", extra={RMC_SEARCH: {"items": [hit], "total_count": 1},
                                                             contents: failure})
        item = row(rows, RMC)
        assert item["class"] == "unobserved" and item["proposal"] is None, failure


def test_incomplete_move_scan_makes_a_single_match_ambiguous():
    """Review r2: one observed same-name path while another name read failed is a candidate, not a destination."""
    moved = "skills/engineering/merge-conflict-helper/SKILL.md"
    extra = splitMove(moved)
    tree = endpoints("resolving-merge-conflicts")[SKILLS_TREE]
    other = next(e["sha"] for e in tree["tree"] if e["path"].endswith("/SKILL.md"))
    extra[f"repos/mattpocock/skills/git/blobs/{other}"] = {"__status__": 502}
    rows, _, _ = run("resolving-merge-conflicts", extra=extra)
    item = row(rows, RMC)
    assert item["class"] == "path-moved" and item["tier"] == "candidate"
    assert "move-scan-incomplete" in item["flags"] and not item.get("newUrl")
    assert item["autonomy"] == HOLD and item["proposal"] is None
    assert [c["path"] for c in item["candidates"]] == [moved]
