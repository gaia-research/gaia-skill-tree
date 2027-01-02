"""``gaia dev move-evidence`` changes one row's address and nothing else (#2837)."""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import pytest
import yaml

from gaia_cli import main as cli
from gaia_cli.trustRestamp import namedTrustSnapshot
from tests.authindex import writeBootstrapIndex

REPO = Path(__file__).resolve().parents[1]
OLD = "https://github.com/acme/skills/blob/main/skills/old/SKILL.md"
NEW = "https://github.com/acme/skills/blob/main/skills/new/SKILL.md"
ROOT = "https://github.com/acme/skills"
STARS = {"source": OLD, "evaluator": "acme", "date": "2026-01-01", "type": "github-stars-own", "stars": 5000,
         "skillCountInRepo": 3, "sourceStartedAt": "2025-01-01", "grade": "C", "notes": "Stars at the time."}
OWN = {"source": ROOT, "evaluator": "acme", "date": "2026-01-02", "type": "repo-own", "commits": 40, "contributors": 3, "grade": "C"}


def write(root: Path, sid: str, evidence: list, **extra) -> Path:
    owner, slug = sid.split("/")
    meta = {"id": sid, "name": slug, "contributor": owner, "origin": False, "genericSkillRef": "gen", "status": "named",
            "title": slug, "level": "2★", "description": "A skill of the move-evidence test.", "evidence": evidence,
            "timeline": [], "updatedAt": "2026-01-01", **extra}
    path = root / "registry/named" / f"{sid}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\n{yaml.safe_dump(meta, sort_keys=False, allow_unicode=True)}---\n\nBody.\n", encoding="utf-8")
    return path


def read(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8").split("---", 2)[1])


@pytest.fixture
def root(tmp_path, monkeypatch) -> Path:
    (tmp_path / "registry/nodes/basic").mkdir(parents=True)
    (tmp_path / "registry/schema").mkdir(parents=True)
    (tmp_path / "registry/schema/meta.json").write_bytes((REPO / "registry/schema/meta.json").read_bytes())
    (tmp_path / "registry/nodes/basic/gen.json").write_text(json.dumps({
        "id": "gen", "name": "Gen", "type": "basic", "description": "A generic.", "timeline": [],
        "evidence": [{"source": "https://arxiv.org/abs/2401.00001", "type": "arxiv", "citations": 50,
                      "evaluator": "acme", "date": "2026-01-01"}]}), encoding="utf-8")
    writeBootstrapIndex(tmp_path)
    monkeypatch.setenv("GAIA_OPERATOR_OVERRIDE", "1")
    return tmp_path


def move(root: Path, monkeypatch, sid: str, old: str, new: str, *more: str, notes: str = "moved in abc1234") -> int:
    monkeypatch.setattr(sys, "argv", ["gaia", "--registry", str(root), "dev", "move-evidence", sid, "--from", old,
                                      "--to", new, "--notes", notes, "--no-build", *more])
    try:
        return cli.main() or 0
    except SystemExit as stop:
        return stop.code if isinstance(stop.code, int) else int(stop.code is not None)


def test_only_the_address_of_the_named_row_changes(root, monkeypatch, capsys):
    path = write(root, "acme/one", [OWN, STARS])
    before, scores = read(path), namedTrustSnapshot(str(root))["acme/one"]
    assert move(root, monkeypatch, "acme/one", OLD, NEW) == 0, capsys.readouterr().err
    after = read(path)
    assert after["evidence"] == [OWN, {**STARS, "source": NEW}]
    event = after["timeline"][-1]
    assert event["action"] == "evidence_graded"
    assert OLD in event["details"] and NEW in event["details"] and "moved in abc1234" in event["details"]
    changed = {key for key in before.keys() | after.keys() if before.get(key) != after.get(key)}
    assert changed == {"evidence", "timeline", "updatedAt"} and after["updatedAt"] == date.today().isoformat()
    now = namedTrustSnapshot(str(root))["acme/one"]
    assert (now.tm, now.grade) == (scores.tm, scores.grade)


def test_a_generic_row_can_move(root, monkeypatch):
    path = root / "registry/nodes/basic/gen.json"
    old, new = "https://arxiv.org/abs/2401.00001", "https://arxiv.org/abs/2401.00001v2"
    assert move(root, monkeypatch, "gen", old, new) == 0
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["evidence"][0]["source"] == new and data["evidence"][0]["date"] == "2026-01-01"
    assert old in data["timeline"][-1]["details"]


def test_another_repository_gets_a_note_and_the_same_one_does_not(root, monkeypatch, capsys):
    write(root, "acme/one", [STARS])

    assert move(root, monkeypatch, "acme/one", OLD, NEW, "--dry-run") == 0
    assert "another repository" not in capsys.readouterr().out
    assert move(root, monkeypatch, "acme/one", OLD, "https://github.com/other/skills", "--dry-run") == 0
    assert "another repository" in capsys.readouterr().out


def test_a_dry_run_writes_nothing(root, monkeypatch, capsys):
    path = write(root, "acme/one", [STARS])
    before = path.read_bytes()
    assert move(root, monkeypatch, "acme/one", OLD, NEW, "--dry-run") == 0
    assert path.read_bytes() == before and "Nothing was written" in capsys.readouterr().out


@pytest.mark.parametrize("evidence, old, new, more, says", [
    ([STARS], OLD + "/", NEW, (), "no evidence row"),
    ([STARS], OLD, NEW, ("--type", "repo-own"), "no evidence row"),
    ([STARS, {**OWN, "source": OLD}], OLD, NEW, (), "2 evidence rows"),
    ([STARS, {**STARS, "stars": 1}], OLD, NEW, ("--type", "github-stars-own"), "Remove the duplicate"),
    ([STARS, {**STARS, "source": NEW}], OLD, NEW, (), "already has a row"),
    ([STARS, {**STARS, "source": NEW}], OLD, NEW.replace("/blob/", "/tree/") + "/", (), "already has a row"),
    ([STARS], OLD, OLD, (), "same address"),
    ([STARS], OLD, "skills/new/SKILL.md", (), "absolute http(s) URL"),
    ([STARS], OLD, NEW + " x", (), "without spaces"),
    ([], OLD, NEW, (), "no evidence row"),
])
def test_a_move_that_is_not_clear_is_refused_before_any_write(root, monkeypatch, capsys, evidence, old, new, more, says):
    path = write(root, "acme/one", evidence)
    before = path.read_bytes()
    assert move(root, monkeypatch, "acme/one", old, new, *more) != 0
    assert says in capsys.readouterr().err and path.read_bytes() == before


def test_a_reason_is_required(root, monkeypatch, capsys):
    path = write(root, "acme/one", [STARS])
    before = path.read_bytes()
    assert move(root, monkeypatch, "acme/one", OLD, NEW, notes="  ") != 0
    assert "--notes" in capsys.readouterr().err and path.read_bytes() == before


def test_type_names_one_of_two_rows_at_one_address(root, monkeypatch):
    path = write(root, "acme/one", [STARS, {**OWN, "source": OLD}])
    assert move(root, monkeypatch, "acme/one", OLD, NEW, "--type", "repo-own") == 0
    assert [row["source"] for row in read(path)["evidence"]] == [OLD, NEW]


def test_splitting_two_rows_that_count_as_one_source_is_refused(root, monkeypatch, capsys):
    # `/tree/` and `/blob/` are one address to the score, so the second row adds nothing today.
    row = {"evaluator": "acme", "date": "2026-01-01", "type": "social-signal", "views": 90000, "creatorRelation": "third-party", "grade": "B"}
    path = write(root, "acme/one", [{**row, "creator": "ann", "source": OLD}, {**row, "creator": "bob", "source": OLD.replace("/blob/", "/tree/")}])
    before = path.read_bytes()
    for more in ((), ("--dry-run",)):
        assert move(root, monkeypatch, "acme/one", OLD, NEW, *more) != 0
        assert "would change 1 score" in capsys.readouterr().err and path.read_bytes() == before


def test_a_four_star_skill_keeps_its_live_usage_row(root, monkeypatch, capsys):
    path = write(root, "acme/one", [STARS], level="4★")
    before = path.read_bytes()
    assert move(root, monkeypatch, "acme/one", OLD, "https://github.com/gaia-research/gaia-skill-tree/blob/main/x.md") != 0
    assert "live-usage" in capsys.readouterr().err and path.read_bytes() == before


def test_a_frozen_skill_is_refused(root, monkeypatch, capsys):
    path = write(root, "acme/one", [STARS], frozen=True, installable=False)
    before = path.read_bytes()
    assert move(root, monkeypatch, "acme/one", OLD, NEW) != 0
    assert "frozen" in capsys.readouterr().err and path.read_bytes() == before


def test_an_unknown_skill_is_refused(root, monkeypatch, capsys):
    assert move(root, monkeypatch, "acme/none", OLD, NEW) != 0
    assert "not found" in capsys.readouterr().err
