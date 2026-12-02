"""Narrow legacy heals must prove provenance and never touch frozen bytes."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from gaia_cli.commands.dev import repairNamedMetadata as repair
from gaia_cli.commands.dev.helpers import _parse_md


ROOT = Path(__file__).resolve().parents[1]
META = {"id": "alice/example", "name": "Example", "contributor": "alice", "origin": False,
        "genericSkillRef": "example", "status": "awakened", "level": "1★",
        "description": "A synthetic repair fixture.", "updatedAt": "2026-01-12"}


def writeRecord(path, meta):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("---\n" + yaml.safe_dump(meta) + "---\n\nExample text.\n", encoding="utf-8")


@pytest.fixture
def named(tmp_path, monkeypatch):
    schema = tmp_path / "registry/schema/namedSkill.schema.json"
    schema.parent.mkdir(parents=True)
    shutil.copyfile(ROOT / "registry/schema/namedSkill.schema.json", schema)
    monkeypatch.setattr(repair, "_get_contributor", lambda: "operator")
    return tmp_path / "registry/named/alice/example.md"


def args(root, *, sha=None, dry=False):
    return SimpleNamespace(registry=root, skill_id="alice/example", created_at_from=sha,
                           normalize_evidence_tenure_key=sha is None, dry_run=dry, no_build=True)


def git(root, *argv):
    return subprocess.check_output(["git", "-C", str(root), *argv], text=True).strip()


def test_backfills_only_from_the_verified_original_git_addition(tmp_path, named, monkeypatch, capsys):
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.name", "Fixture")
    git(tmp_path, "config", "user.email", "fixture@example.test")
    monkeypatch.setenv("GIT_AUTHOR_DATE", "2026-01-01T00:15:00+08:00")
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2026-01-11T00:15:00+08:00")
    original = tmp_path / "graph/named/alice/example.md"
    writeRecord(original, META)
    git(tmp_path, "add", "graph")
    git(tmp_path, "commit", "-qm", "Add named record")
    introduced = git(tmp_path, "rev-parse", "HEAD")
    named.parent.mkdir(parents=True)
    git(tmp_path, "mv", str(original), str(named))
    git(tmp_path, "commit", "-qm", "Move named records")
    moved = git(tmp_path, "rev-parse", "HEAD")
    originalBytes = named.read_bytes()

    with pytest.raises(SystemExit):
        repair.repairNamedMetadataCommand(args(tmp_path, sha=moved))
    assert "file history identifies" in capsys.readouterr().err
    assert repair.repairNamedMetadataCommand(args(tmp_path, sha=introduced, dry=True)) == 0
    assert named.read_bytes() == originalBytes
    assert repair.repairNamedMetadataCommand(args(tmp_path, sha=introduced)) == 0
    meta, body = _parse_md(named)
    assert meta["createdAt"] == "2026-01-01"
    assert introduced in meta["timeline"][-1]["details"]
    assert body.strip() == "Example text."
    repaired = named.read_bytes()
    with pytest.raises(SystemExit):
        repair.repairNamedMetadataCommand(args(tmp_path, sha=introduced))
    assert named.read_bytes() == repaired


def test_tenure_normalization_preserves_every_other_row_field(tmp_path, named):
    row = {"type": "repo-own", "source": "https://github.com/alice/example", "grade": "B",
           "commits": 30, "contributors": 2, "evaluator": "operator", "date": "2026-01-10"}
    writeRecord(named, {**META, "createdAt": "2026-01-01",
                        "evidence": [{**row, "source_started_at": "2025-05-01"}]})
    assert repair.repairNamedMetadataCommand(args(tmp_path)) == 0
    meta, _ = _parse_md(named)
    assert meta["evidence"] == [{**row, "sourceStartedAt": "2025-05-01"}]
    assert "stored dates unchanged" in meta["timeline"][-1]["details"]


def test_dispatch_refuses_repair_by_a_non_verifier_in_a_gated_registry(tmp_path, named, monkeypatch, capsys):
    from gaia_cli import authz
    from gaia_cli.commands.dev import DevCommand

    row = {"type": "repo-own", "source": "https://github.com/alice/example", "grade": "B",
           "commits": 30, "contributors": 2, "evaluator": "operator", "date": "2026-01-10",
           "source_started_at": "2025-05-01"}
    writeRecord(named, {**META, "createdAt": "2026-01-01", "evidence": [row]})
    index = tmp_path / "registry/named-skills.json"
    index.write_text(json.dumps({"buckets": {"example": [{"contributor": "verifier", "level": "4★"}]}}))
    monkeypatch.delenv(authz.OPERATOR_OVERRIDE_ENV, raising=False)
    monkeypatch.setattr(authz, "current_operator", lambda *_: "nonverifier")
    cliArgs = args(tmp_path)
    cliArgs.dev_command = "repair-named-metadata"
    before = named.read_bytes()

    with pytest.raises(SystemExit):
        DevCommand().execute(cliArgs)

    assert "requires Verifier authorization" in capsys.readouterr().err
    assert named.read_bytes() == before


@pytest.mark.parametrize("freeze,tenure,error", [
    (True, {"source_started_at": "2025-05-01"}, "is frozen"),
    (False, {"source_started_at": "2025-05-01", "sourceStartedAt": "2025-06-01"}, "both tenure keys"),
    (False, {"source_started_at": "2025-02-29"}, "canonical named schema"),
])
def test_refuses_frozen_conflicting_or_invalid_evidence_before_write(tmp_path, named, capsys, freeze, tenure, error):
    row = {"type": "repo-own", "source": "https://github.com/alice/example", "grade": "B",
           "commits": 30, "contributors": 2, "evaluator": "operator", "date": "2026-01-10", **tenure}
    writeRecord(named, {**META, "createdAt": "2026-01-01", "frozen": freeze, "evidence": [row]})
    original = named.read_bytes()
    with pytest.raises(SystemExit):
        repair.repairNamedMetadataCommand(args(tmp_path))
    assert error in capsys.readouterr().err
    assert named.read_bytes() == original
