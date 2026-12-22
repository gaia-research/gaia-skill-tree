"""The index generator splits records on whole '---' lines, so a docs sync cannot damage one."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import generateNamedIndex  # noqa: E402


def _named(tmp_path: Path, slug: str, frontmatter: str) -> Path:
    path = tmp_path / "owner" / f"{slug}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\nid: owner/{slug}\n{frontmatter}---\nBody\n", encoding="utf-8")
    return path


def test_the_index_sync_leaves_a_frozen_suite_with_a_dashed_value_untouched(tmp_path: Path) -> None:
    suite = _named(tmp_path, "suite", "description: fast --- and small\nfrozen: true\nsuiteComponents:\n  - owner/member\n")
    member = _named(tmp_path, "member", "description: a member\n")
    before = [path.read_bytes() for path in (suite, member)]

    generateNamedIndex.update_markdown_files_with_suite_metadata(
        generateNamedIndex.load_named_skills(str(tmp_path)),
        {"owner/suite": "other/suite", "owner/member": "other/suite"},
        {},
    )

    assert [path.read_bytes() for path in (suite, member)] == before


def test_the_index_sync_round_trips_a_dashed_value(tmp_path: Path) -> None:
    record = _named(tmp_path, "live", "description: Plan --- then build\nlevel: 3★\n")

    generateNamedIndex.update_markdown_files_with_suite_metadata(
        generateNamedIndex.load_named_skills(str(tmp_path)), {"owner/live": "owner/suite"}, {}
    )

    fields, body = generateNamedIndex.parse_frontmatter(record.read_text(encoding="utf-8"))
    assert fields == {
        "id": "owner/live", "description": "Plan --- then build", "level": "3★", "suiteRef": "owner/suite",
    }
    assert body == "Body\n"


def test_a_damaged_record_stops_the_generator_before_it_writes(tmp_path: Path) -> None:
    """The damaged file is the frozen suite; without it, its member looks free to rewrite."""
    root = tmp_path / "repo"
    shutil.copytree(ROOT / "scripts", root / "scripts", ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
    named = root / "registry" / "named"
    suite = _named(named, "suite", "frozen: true\nsuiteComponents:\n  - owner/member\n")
    suite.write_text(suite.read_text(encoding="utf-8").replace("\n---\nBody", "\n-- -\nBody"), encoding="utf-8")
    member = _named(named, "member", "description: a member\n")
    (root / "registry" / "gaia.json").write_text(json.dumps({"skills": []}), encoding="utf-8")
    manifest = root / "registry" / "suites" / "other" / "suite.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({"id": "other/suite", "capstone": "other/suite", "suites": [
        {"id": "x", "name": "X", "fusion": None, "members": ["owner/member"]}]}), encoding="utf-8")
    before = member.read_bytes()

    result = subprocess.run([sys.executable, str(root / "scripts" / "generateNamedIndex.py")], cwd=root,
                            capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(ROOT / "src")})

    assert member.read_bytes() == before
    assert result.returncode == 1, result.stderr
    assert "Nothing was written" in result.stdout and "suite.md" in result.stdout
    assert not (root / "registry" / "named-skills.json").exists()
