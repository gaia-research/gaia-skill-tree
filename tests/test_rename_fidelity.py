"""`gaia dev rename` fidelity (review round 3 of #2615/#2617; founder ruling 2026-12-02).

N6: a rename rewrites id fields and `unlockedSkills`, never free-text history (timeline
    details, notes, past events) in named records or user trees.
N5: a cross-namespace rename moves the unlock to the new owner's tree, creating it; both trees
    log the move; the old tree's history stays as written; the move is rolled back with the rest.
N1: rename events yield an old -> current id alias map, published in the named index; held
    challenge reviews written under an old id join the renamed record without being edited.
"""

import importlib.util
import json
import sys
from pathlib import Path

import jsonschema
import pytest

from gaia_cli.commands.dev.rename import meta_rename_command
from gaia_cli.identityAliases import buildAliases, renamedFrom, resolveId
from tests.test_dev_rename_namespace import args, frontmatter, namedPath, registryRoot, stateOf, writeNamed

pytestmark = [pytest.mark.integration]

REPO = Path(__file__).resolve().parent.parent
TREESCHEMA = json.loads((REPO / "registry" / "schema" / "skillTree.schema.json").read_text(encoding="utf-8"))
HISTORY = [
    {"timestamp": "2026-06-01T00:00:00Z", "action": "register", "skillId": "alice/x-tool",
     "details": "Registered named skill alice/x-tool", "newValue": "2★"},
]


@pytest.fixture(autouse=True)
def quietActors(monkeypatch):
    monkeypatch.setattr("gaia_cli.commands.dev.rename._get_contributor", lambda: "tester")
    monkeypatch.setattr("gaia_cli.commands.dev.rename._run_docs_build", lambda *a, **kw: None)
    monkeypatch.setattr("gaia_cli.commands.dev.calibrate._get_contributor", lambda: "tester")


def writeTree(root: Path, user: str, unlocked: list[str], timeline=None) -> Path:
    tree = root / "skill-trees" / user / "skill-tree.json"
    tree.parent.mkdir(parents=True, exist_ok=True)
    tree.write_text(json.dumps({
        "userId": user, "updatedAt": "2026-06-01",
        "unlockedSkills": [{"skillId": sid, "level": "2★", "unlockedAt": "2026-06-01T00:00:00Z",
                            "unlockedIn": f"{user}/repo", "combinedFrom": [], "levelHistory": []}
                           for sid in unlocked],
        "pendingCombinations": [], "stats": {"totalUnlocked": len(unlocked), "deepestLineage": 1},
        "timeline": list(timeline or []),
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return tree


def readTree(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def latestLevel(tree: dict, skillId: str):
    """The Transparency Gate's read (scripts/validate_timelines.py)."""
    events = sorted((e for e in tree.get("timeline") or [] if e.get("skillId") == skillId and e.get("newValue")),
                    key=lambda e: e.get("timestamp", ""))
    return events[-1]["newValue"] if events else None


# --- N6: history is never rewritten ---------------------------------------------------------

def test_same_owner_rename_keeps_tree_history_and_logs_the_level(tmp_path):
    root = registryRoot(tmp_path)
    writeNamed(root, "alice/x-tool")
    tree = writeTree(root, "alice", ["alice/x-tool"], HISTORY)

    meta_rename_command(args(root, "alice/x-tool", "alice/y-tool"))

    data = readTree(tree)
    assert data["unlockedSkills"][0]["skillId"] == "alice/y-tool"
    assert data["timeline"][0] == HISTORY[0], "a past event keeps its id and its text"
    rename = [e for e in data["timeline"] if e["action"] == "rename"]
    assert rename == [{**rename[0], "skillId": "alice/y-tool", "details": "Renamed from alice/x-tool to alice/y-tool",
                       "previousValue": "2★", "newValue": "2★"}]
    assert latestLevel(data, "alice/y-tool") == "2★"
    jsonschema.validate(data, TREESCHEMA)


def test_foreign_tree_rewrites_ids_but_not_history(tmp_path):
    root = registryRoot(tmp_path)
    writeNamed(root, "alice/x-tool")
    history = [{"timestamp": "2026-06-02T00:00:00Z", "action": "fuse", "skillId": "carol/combo",
                "details": "Fused from alice/x-tool and carol/base"}]
    tree = writeTree(root, "carol", ["alice/x-tool"], history)
    data = readTree(tree)
    data["pendingCombinations"] = [{"candidateResult": "carol/combo", "detectedSkills": ["alice/x-tool"]}]
    tree.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    meta_rename_command(args(root, "alice/x-tool", "alice/y-tool"))

    data = readTree(tree)
    assert data["unlockedSkills"][0]["skillId"] == "alice/y-tool"
    assert data["pendingCombinations"][0]["detectedSkills"] == ["alice/y-tool"]
    assert data["timeline"][0] == history[0]


def test_named_record_history_is_kept(tmp_path):
    root = registryRoot(tmp_path)
    past = [{"timestamp": "2026-06-01T00:00:00Z", "action": "note", "contributor": "x",
             "details": "Fused suite components: alice/x-tool, alice/other."}]
    writeNamed(root, "alice/x-tool", timeline=past)

    meta_rename_command(args(root, "alice/x-tool", "bob/x-tool"))

    meta = frontmatter(namedPath(root, "bob/x-tool"))
    assert meta["timeline"][0] == past[0]


# --- N5: the unlock follows the skill to its new owner ---------------------------------------

def test_cross_namespace_rename_moves_the_unlock_to_a_new_owner_tree(tmp_path):
    root = registryRoot(tmp_path)
    writeNamed(root, "alice/x-tool")
    writeNamed(root, "alice/keep")
    old = writeTree(root, "alice", ["alice/x-tool", "alice/keep"], HISTORY)

    meta_rename_command(args(root, "alice/x-tool", "bob/x-tool"))

    source = readTree(old)
    assert [e["skillId"] for e in source["unlockedSkills"]] == ["alice/keep"]
    assert source["stats"]["totalUnlocked"] == 1
    assert source["timeline"][0] == HISTORY[0], "the old tree's history is kept as written"
    assert source["timeline"][-1]["action"] == "rename" and source["timeline"][-1]["skillId"] == "alice/x-tool"

    created = root / "skill-trees" / "bob" / "skill-tree.json"
    target = readTree(created)
    assert target["userId"] == "bob"
    assert [e["skillId"] for e in target["unlockedSkills"]] == ["bob/x-tool"]
    assert target["unlockedSkills"][0]["unlockedIn"] == "alice/repo"
    assert target["stats"] == {"totalUnlocked": 1, "deepestLineage": 1}
    assert latestLevel(target, "bob/x-tool") == "2★", "the new tree explains the current rank"
    assert "moved from skill-trees/alice/" in target["timeline"][-1]["details"]
    for data in (source, target):
        jsonschema.validate(data, TREESCHEMA)


def test_cross_namespace_move_into_an_existing_tree(tmp_path):
    root = registryRoot(tmp_path)
    writeNamed(root, "alice/x-tool")
    writeTree(root, "alice", ["alice/x-tool"])
    existing = writeTree(root, "bob", ["bob/own"], [{"timestamp": "2026-05-01T00:00:00Z", "action": "register",
                                                     "skillId": "bob/own", "details": "Registered"}])
    writeNamed(root, "bob/own")

    meta_rename_command(args(root, "alice/x-tool", "bob/x-tool"))

    target = readTree(existing)
    assert [e["skillId"] for e in target["unlockedSkills"]] == ["bob/own", "bob/x-tool"]
    assert target["timeline"][0]["skillId"] == "bob/own"
    assert target["stats"]["totalUnlocked"] == 2


def test_failed_rename_rolls_back_the_move_and_the_created_tree(tmp_path, monkeypatch, capsys):
    root = registryRoot(tmp_path)
    writeNamed(root, "alice/x-tool")
    writeTree(root, "alice", ["alice/x-tool"], HISTORY)
    before = stateOf(root)

    def explode(*a, **kw):
        raise RuntimeError("injected failure after the move")

    monkeypatch.setattr("gaia_cli.commands.dev.rename.append_skill_event", explode)
    with pytest.raises(SystemExit):
        meta_rename_command(args(root, "alice/x-tool", "bob/x-tool"))

    assert stateOf(root) == before, "the old tree, the new tree and its directory are all rolled back"
    assert not (root / "skill-trees" / "bob").exists()
    assert "every touched file was restored" in capsys.readouterr().err


@pytest.mark.parametrize("held", ["alice/x-tool", "bob/x-tool"])
def test_move_refuses_when_the_new_owner_tree_already_holds_the_skill(tmp_path, capsys, held):
    """Bob's own unlock of the old (or new) id would become a second bob/x-tool: refuse before any write."""
    root = registryRoot(tmp_path)
    writeNamed(root, "alice/x-tool")
    writeTree(root, "alice", ["alice/x-tool"])
    writeTree(root, "bob", [held])
    before = stateOf(root)
    with pytest.raises(SystemExit):
        meta_rename_command(args(root, "alice/x-tool", "bob/x-tool"))
    assert stateOf(root) == before
    err = capsys.readouterr().err
    assert "skill-trees/bob/skill-tree.json" in err and held in err


def test_rename_refuses_when_a_tree_holds_both_the_old_and_the_new_id(tmp_path, capsys):
    root = registryRoot(tmp_path)
    writeNamed(root, "alice/x-tool")
    writeTree(root, "carol", ["alice/x-tool", "alice/y-tool"])
    before = stateOf(root)
    with pytest.raises(SystemExit):
        meta_rename_command(args(root, "alice/x-tool", "alice/y-tool"))
    assert stateOf(root) == before
    assert "skill-trees/carol/skill-tree.json" in capsys.readouterr().err


def test_frozen_record_still_refuses_before_any_tree_write(tmp_path, capsys):
    root = registryRoot(tmp_path)
    writeNamed(root, "alice/x-tool", frozen=True)
    writeTree(root, "alice", ["alice/x-tool"])
    before = stateOf(root)
    with pytest.raises(SystemExit):
        meta_rename_command(args(root, "alice/x-tool", "bob/x-tool"))
    assert stateOf(root) == before


# --- N1: identity aliases ----------------------------------------------------------------------

def test_aliases_follow_rename_chains_and_never_shadow_a_live_id():
    entries = [
        {"id": "open-gsd/gsd-ship", "timeline": [
            {"action": "rename", "details": "Renamed named skill from gsd-build/ship to gsd-build/gsd-ship"},
            {"action": "rename", "details": "Renamed named skill from gsd-build/gsd-ship to open-gsd/gsd-ship. HOLD-037."},
        ]},
        {"id": "trailhq/trail-code", "timeline": [
            {"action": "rename", "details": "Renamed named skill from trailhq/graft to trailhq/trail-code. HOLD-049."},
            {"action": "note", "details": "Renamed named skill from not/an-event to x/y"},
        ]},
        {"id": "a/live", "timeline": []},
        {"id": "b/one", "timeline": [{"action": "rename", "details": "Renamed from a/live to b/one"}]},
        {"id": "c/one", "timeline": [{"action": "rename", "details": "Renamed from z/twice to c/one"}]},
        {"id": "c/two", "timeline": [{"action": "rename", "details": "Renamed from z/twice to c/two"}]},
    ]
    assert buildAliases(entries) == {
        "gsd-build/gsd-ship": "open-gsd/gsd-ship",
        "gsd-build/ship": "open-gsd/gsd-ship",
        "trailhq/graft": "trailhq/trail-code",
    }
    assert resolveId("trailhq/graft", buildAliases(entries)) == "trailhq/trail-code"
    assert resolveId("a/live", buildAliases(entries)) == "a/live"
    assert renamedFrom({"action": "rename", "details": "Renamed from skill-old to skill-new"}) is None


def test_aliases_cover_reattributions_and_legacy_note_logged_renames():
    """S3-F1: "Reattributed from" rename events and legacy note-logged renames alias too."""
    entries = [
        {"id": "balukosuri/autoresearch-universal", "timeline": [
            {"action": "rename", "details": "Renamed from karpathy/autoresearch to karpathy/autoresearch-universal"},
            {"action": "rename",
             "details": "Reattributed from karpathy/autoresearch-universal to balukosuri/autoresearch-universal"},
        ]},
        {"id": "firecrawl/firecrawl-build-scrape", "timeline": [
            {"action": "note", "details": "Renamed from firecrawl/web-scrape-integration to "
                                          "firecrawl/firecrawl-build-scrape — aligned to official naming"},
            # A note about another record, a mid-sentence mention and a non-anchored form never alias.
            {"action": "note", "details": "Renamed from other/old to other/new"},
            {"action": "note", "details": "See: Renamed from firecrawl/free to firecrawl/firecrawl-build-scrape"},
            {"action": "note", "details": "Renamed named skill from firecrawl/wordy to firecrawl/firecrawl-build-scrape"},
            {"action": "note", "details": "Reattributed from firecrawl/credit to firecrawl/firecrawl-build-scrape"},
        ]},
        {"id": "a/live", "timeline": []},
        {"id": "b/one", "timeline": [{"action": "note", "details": "Renamed from a/live to b/one"}]},
        {"id": "c/one", "timeline": [{"action": "note", "details": "Renamed from z/twice to c/one"}]},
        {"id": "c/two", "timeline": [{"action": "rename", "details": "Reattributed from z/twice to c/two"}]},
    ]
    assert buildAliases(entries) == {
        "firecrawl/web-scrape-integration": "firecrawl/firecrawl-build-scrape",
        "karpathy/autoresearch": "balukosuri/autoresearch-universal",
        "karpathy/autoresearch-universal": "balukosuri/autoresearch-universal",
    }
    from gaia_cli.identityAliases import reusedIds

    assert reusedIds(entries) == ["a/live"]
    # Alone, a note event never counts: it needs the record's ids to check its target.
    assert renamedFrom({"action": "note", "details": "Renamed from a/b to c/d"}) is None
    assert renamedFrom({"action": "note", "details": "Renamed from a/b to c/d"}, {"c/d"}) == "a/b"


def test_published_aliases_include_the_historical_id_changes():
    published = json.loads((REPO / "docs" / "graph" / "named" / "index.json").read_text(encoding="utf-8"))
    aliases = published.get("aliases") or {}
    for old, current in {
        "karpathy/autoresearch-universal": "balukosuri/autoresearch-universal",
        "firecrawl/academic-literature-retrieval": "firecrawl/firecrawl-research-index",
        "firecrawl/web-search-integration": "firecrawl/firecrawl-build-search",
        "firecrawl/browser-interaction-integration": "firecrawl/firecrawl-build-interact",
        "firecrawl/web-scrape-integration": "firecrawl/firecrawl-build-scrape",
    }.items():
        assert aliases.get(old) == current, old


def loadGenerator():
    sys.path.insert(0, str(REPO / "scripts"))
    spec = importlib.util.spec_from_file_location("generateNamedIndexAliasTest", REPO / "scripts" / "generateNamedIndex.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_named_index_publishes_aliases_and_joins_held_reviews_under_an_old_id(tmp_path):
    module = loadGenerator()
    buckets = {"g": [{"id": "trailhq/trail-code", "genericSkillRef": "g", "level": "4★", "origin": True,
                      "contributor": "trailhq", "timeline": [
                          {"action": "rename", "details": "Renamed named skill from trailhq/graft to trailhq/trail-code"}]}]}
    review = {"caseId": "c3", "subjectId": "trailhq/graft", "status": "admission-held"}
    out = tmp_path / "index.json"
    module.write_index(buckets, [], {}, str(out), "2026-12-02", challenge_reviews={"trailhq/graft": [review]})

    index = json.loads(out.read_text(encoding="utf-8"))
    assert index["aliases"] == {"trailhq/graft": "trailhq/trail-code"}
    entry = index["buckets"]["g"][0]
    assert entry["challengeReviews"] == [review], "the frozen review joins unchanged"
    assert entry["challengeReviews"][0]["subjectId"] == "trailhq/graft"


def test_named_index_without_renames_has_no_alias_key(tmp_path):
    module = loadGenerator()
    out = tmp_path / "index.json"
    module.write_index({"g": [{"id": "a/b", "genericSkillRef": "g", "level": "2★", "contributor": "a"}]},
                       [], {}, str(out), "2026-12-02")
    assert "aliases" not in json.loads(out.read_text(encoding="utf-8"))


def test_reviews_of_a_reused_id_attach_to_neither_record(tmp_path, capsys):
    """alice/x was renamed to carol/x; an unrelated record now holds alice/x. Reviews filed under
    alice/x may concern either, so the build withholds them from both and warns."""
    module = loadGenerator()
    buckets = {"g": [
        {"id": "carol/x", "genericSkillRef": "g", "level": "3★", "contributor": "carol", "timeline": [
            {"action": "rename", "details": "Renamed named skill from alice/x to carol/x"}]},
        {"id": "alice/x", "genericSkillRef": "g", "level": "2★", "contributor": "alice", "timeline": []},
    ]}
    review = {"caseId": "c9", "subjectId": "alice/x", "status": "admission-held"}
    out = tmp_path / "index.json"
    module.write_index(buckets, [], {}, str(out), "2026-12-02", challenge_reviews={"alice/x": [review]})

    index = json.loads(out.read_text(encoding="utf-8"))
    assert all("challengeReviews" not in entry for entry in index["buckets"]["g"])
    assert index["reusedIds"] == ["alice/x"]
    assert "aliases" not in index, "a reused id is never an alias"
    err = capsys.readouterr().err
    assert "alice/x" in err and "withheld" in err

