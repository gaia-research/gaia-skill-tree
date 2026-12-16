"""Regression tests for narrowed best-effort handlers (steward swallow-src-c2)."""

import subprocess

from gaia_cli import impl
from gaia_cli.push import build_skill_batch


def test_corrupt_custom_state_still_builds_batch(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".gaia").mkdir()
    (tmp_path / ".gaia" / "custom_state.json").write_text("{not json", encoding="utf-8")
    registry = tmp_path / "registry"
    registry.mkdir()
    batch = build_skill_batch([], {"gaiaUser": "u"}, registry, source_repo="o/r")
    assert batch["proposedSkills"] == []
    assert batch["proposedCombinations"] == []


def test_username_probe_survives_missing_git(monkeypatch):
    def boom(*args, **kwargs):
        raise FileNotFoundError("git")

    monkeypatch.setattr(subprocess, "run", boom)
    assert impl._detect_github_username() is None


def test_username_probe_survives_git_timeout(monkeypatch):
    def slow(cmd, **kwargs):
        raise subprocess.TimeoutExpired(cmd, 5)

    monkeypatch.setattr(subprocess, "run", slow)
    assert impl._detect_github_username() is None
