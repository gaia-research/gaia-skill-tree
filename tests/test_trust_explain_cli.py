"""Smoke tests for `gaia trust explain` (Issue #2618).

The command used to import a nonexistent `gaia_cli.registry.load_registry`
and crashed with ImportError before doing any work. These tests drive
`trust_explain_command` against a tiny fixture registry built on disk.
"""

import argparse
import json
from pathlib import Path

from gaia_cli.impl import trust_explain_command


def _write_fixture(tmp_path: Path) -> None:
    nodes_dir = tmp_path / "registry" / "nodes" / "basic"
    nodes_dir.mkdir(parents=True)
    (nodes_dir / "research.json").write_text(
        json.dumps({"id": "research", "name": "Research", "type": "basic", "evidence": []}),
        encoding="utf-8",
    )
    named_dir = tmp_path / "registry" / "named" / "alice"
    named_dir.mkdir(parents=True)
    (named_dir / "research-deep.md").write_text(
        "---\n"
        'id: "alice/research-deep"\n'
        'contributor: "alice"\n'
        'status: "named"\n'
        'level: "2★"\n'
        'genericSkillRef: "research"\n'
        "---\n## Installation\n",
        encoding="utf-8",
    )


def test_explain_named_skill_prints_trust_and_fusion_sections(tmp_path, capsys):
    _write_fixture(tmp_path)

    code = trust_explain_command(argparse.Namespace(skillId="alice/research-deep", registry=str(tmp_path)))

    out = capsys.readouterr().out
    assert code == 0
    assert "Trust Magnitude" in out
    assert "Fusion Score" in out


def test_explain_generic_skill_resolves(tmp_path, capsys):
    _write_fixture(tmp_path)

    code = trust_explain_command(argparse.Namespace(skillId="research", registry=str(tmp_path)))

    out = capsys.readouterr().out
    assert code == 0
    assert "Trust Magnitude" in out
    assert "Fusion Score" in out


def test_explain_unknown_skill_returns_one(tmp_path, capsys):
    _write_fixture(tmp_path)

    code = trust_explain_command(argparse.Namespace(skillId="nope/missing", registry=str(tmp_path)))

    assert code == 1
    assert "not found in registry" in capsys.readouterr().out
