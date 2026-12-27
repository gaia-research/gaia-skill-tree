"""scripts/refreshSkillFiles.py: which file is read, and what a failure may change."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]

import refreshSkillFiles as script  # noqa: E402
from gaia_cli.arbor import ArborError  # noqa: E402


def url(repo: str) -> str:
    return f"https://github.com/o/{repo}/blob/main/SKILL.md"


def entry(repo: str, content: bytes) -> dict:
    return {"sourceUrl": url(repo), "sha256": hashlib.sha256(content).hexdigest()}


@pytest.mark.parametrize("link, expected", [
    ("https://github.com/o/r/blob/main/skills/x/SKILL.md", ("o/r", "main", "skills/x/SKILL.md")),
    ("https://github.com/o/r/tree/v1/skills/x", ("o/r", "v1", "skills/x/SKILL.md")),
    ("https://github.com/o/r/blob/main/README.md", ("o/r", "main", "SKILL.md")),
    ("https://github.com/o/r", ("o/r", "HEAD", "SKILL.md")),
    ("https://example.com/o/r/SKILL.md", None),
])
def test_it_reads_the_skill_file_that_the_link_installs(link, expected):
    assert script.skillFile(link) == expected


def test_new_changed_and_dropped_files_are_recorded():
    current = {"a/new": url("new"), "a/changed": url("changed"), "a/same": url("same")}
    recorded = {"a/changed": entry("changed", b"old"), "a/same": entry("same", b"x"), "a/dropped": entry("d", b"x")}
    served = {"o/new": b"n", "o/changed": b"now", "o/same": b"x"}
    skills, report = script.refresh(current, recorded, lambda repo, ref, path: served[repo], 0)
    assert skills == {"a/changed": entry("changed", b"now"), "a/new": entry("new", b"n"), "a/same": entry("same", b"x")}
    assert report == ["changed  a/changed", "added    a/new", "dropped  a/dropped"]


def test_a_404_removes_a_hash_and_a_failed_fetch_keeps_it():
    names = [f"r{n}" for n in range(8)]
    current = {f"a/{name}": url(name) for name in names}
    recorded = {f"a/{name}": entry(name, b"x") for name in names}

    def fetch(repo, ref, path):
        if repo == "o/r0":
            return None
        if repo == "o/r1":
            raise ArborError("503")
        return b"x"

    skills, report = script.refresh(current, recorded, fetch, 0)
    assert "a/r0" not in skills and skills["a/r1"] == recorded["a/r1"]
    assert report == ["gone     a/r0", "failed   a/r1: 503"]


def test_a_hash_read_through_an_old_link_is_not_kept():
    def fetch(repo, ref, path):
        raise ArborError("down")

    moved = {"a/s": {**entry("s", b"x"), "sourceUrl": "https://github.com/o/s/blob/v1/SKILL.md"}}
    assert script.refresh({"a/s": url("s")}, moved, fetch, 0)[0] == {}


def test_one_repository_may_move_everything_but_many_may_not():
    current = {f"a/big{n}": f"https://github.com/o/big/blob/main/{n}/SKILL.md" for n in range(50)}
    current |= {f"a/r{n}": url(f"r{n}") for n in range(5)}
    recorded = {skillId: {"sourceUrl": link, "sha256": "0" * 64} for skillId, link in current.items()}
    skills, _ = script.refresh(current, recorded, lambda repo, ref, path: None if repo == "o/big" else b"x", 0)
    assert sorted(skills) == [f"a/r{n}" for n in range(5)]
    with pytest.raises(ValueError, match="6 of 6 repositories"):
        script.refresh(current, recorded, lambda repo, ref, path: None, 0)


def test_check_reports_without_writing_and_a_write_settles(tmp_path, capsys):
    index = tmp_path / "docs/graph/named/index.json"
    index.parent.mkdir(parents=True)
    index.write_text(json.dumps({"buckets": {"g": [{"id": "a/s", "links": {"github": url("s")}}]},
                                 "awaitingClassification": [{"id": "a/none"}]}), encoding="utf-8")
    record = tmp_path / "registry/arbor/identity/skill-files.json"

    def run(*args):
        return script.main(list(args), tmp_path, lambda *_: b"x", 0)

    assert run("--check") == 1 and not record.exists()
    assert run() == 0
    assert json.loads(record.read_bytes())["skills"] == {"a/s": entry("s", b"x")}
    assert run("--check") == 0
    assert "added    a/s" in capsys.readouterr().out


def test_the_committed_record_describes_current_skills():
    recorded = script.readSkillFiles((ROOT / Path(*script.RECORD)).read_bytes())
    assert recorded and set(recorded) <= set(script.links(ROOT))
