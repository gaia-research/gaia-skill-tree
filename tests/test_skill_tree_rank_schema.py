"""The canonical rank-event writer must emit rows the shipped schema accepts."""
import json
from pathlib import Path

from jsonschema import Draft7Validator

from gaia_cli.timeline import append_skill_tree_event


ROOT = Path(__file__).resolve().parents[1]


def test_rank_up_and_demotion_validate_against_all_skill_tree_schema_copies(tmp_path):
    schemaPath = Path("registry/schema/skillTree.schema.json")
    source = (ROOT / schemaPath).read_bytes()
    assert (ROOT / "src/gaia_cli/data" / schemaPath).read_bytes() == source
    assert (ROOT / "docs/schema" / schemaPath.name).read_bytes() == source
    validator = Draft7Validator(json.loads(source), format_checker=Draft7Validator.FORMAT_CHECKER)
    path = tmp_path / "skill-trees/alice/skill-tree.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({
        "userId": "alice", "updatedAt": "2026-01-01", "pendingCombinations": [],
        "stats": {"totalUnlocked": 1, "deepestLineage": 1},
        "unlockedSkills": [{"skillId": "alice/example", "level": "5★", "unlockedIn": "alice/example",
                            "unlockedAt": "2026-01-01T00:00:00Z"}],
    }), encoding="utf-8")

    append_skill_tree_event("alice", "alice/example", "rank_up", "Promoted", tmp_path,
                            timestamp="2026-01-02T00:00:00Z", previous_value="5★", new_value="6★")
    validator.validate(json.loads(path.read_text(encoding="utf-8")))
    append_skill_tree_event("alice", "alice/example", "demote", "Demoted", tmp_path,
                            timestamp="2026-01-03T00:00:00Z", previous_value="6★", new_value="3★")
    tree = json.loads(path.read_text(encoding="utf-8"))
    assert [row["source"] for row in tree["unlockedSkills"][0]["levelHistory"]] == ["promotion", "demote"]
    validator.validate(tree)
