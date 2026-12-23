"""Regression for #2498: write-mode ``build_docs.py`` must not exit 0 when a step errors.

``_run_step`` records an exception as a warning and treats the step as "not
changed". ``--check`` already returned 1 on any warning, but write mode (what
``gaia dev docs`` runs) returned 0, so a caller reading the exit status could
commit a partial regeneration. These tests stub every ``build_*`` step so
``main`` runs offline, then make one step raise.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "build_docs.py"


def _load():
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    sys.path.insert(0, str(REPO_ROOT / "src"))
    spec = importlib.util.spec_from_file_location("build_docs_write_exit", SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _stubAllSteps(bd, monkeypatch, failing: dict[str, Exception] | None = None) -> None:
    failing = failing or {}
    for name, value in list(vars(bd).items()):
        if not name.startswith("build_") or not callable(value):
            continue
        if name in failing:
            def boom(check, captured=failing[name]):
                raise captured
            monkeypatch.setattr(bd, name, boom)
        else:
            monkeypatch.setattr(bd, name, lambda check: False)


def test_write_mode_exits_zero_when_every_step_succeeds(monkeypatch, capsys):
    bd = _load()
    _stubAllSteps(bd, monkeypatch)
    assert bd.main([]) == 0
    assert "Documentation is up to date." in capsys.readouterr().out


def test_write_mode_exits_nonzero_and_names_the_failing_step(monkeypatch, capsys):
    bd = _load()
    _stubAllSteps(bd, monkeypatch, {"build_tree_md": RuntimeError("No module named 'scipy'")})
    assert bd.main([]) == 1
    err = capsys.readouterr().err
    assert "tree-md: No module named 'scipy'" in err
    assert "Failing steps: tree-md" in err


def test_write_mode_only_warns_for_the_documented_warn_only_artifacts(monkeypatch, capsys):
    bd = _load()
    _stubAllSteps(bd, monkeypatch, {
        "build_badges": RuntimeError("docs/badges/ regen aborted: catastrophic drop"),
        "build_og_cards": RuntimeError("no renderer"),
        "build_okf_bundle": RuntimeError("no bundle"),
        "build_trending_projection": RuntimeError("no window"),
    })
    assert bd.main([]) == 0
    err = capsys.readouterr().err
    assert "badges: docs/badges/ regen aborted: catastrophic drop" in err
    assert "FAILED" not in err


def test_a_warn_only_failure_does_not_hide_a_real_one(monkeypatch, capsys):
    bd = _load()
    _stubAllSteps(bd, monkeypatch, {"build_badges": RuntimeError("stale"), "build_tree_md": RuntimeError("boom")})
    assert bd.main([]) == 1
    assert "Failing steps: tree-md\n" in capsys.readouterr().err


def test_check_mode_still_fails_on_a_warn_only_step_error(monkeypatch, tmp_path):
    bd = _load()
    (tmp_path / "registry").mkdir()
    (tmp_path / "registry" / "named-skills.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(bd, "ROOT", tmp_path)
    _stubAllSteps(bd, monkeypatch, {"build_badges": RuntimeError("stale")})
    assert bd.main(["--check"]) == 1


def test_check_mode_still_fails_on_a_step_error(monkeypatch, tmp_path):
    bd = _load()
    # --check stops early without the gitignored named index.
    (tmp_path / "registry").mkdir()
    (tmp_path / "registry" / "named-skills.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(bd, "ROOT", tmp_path)
    _stubAllSteps(bd, monkeypatch, {"build_tree_md": RuntimeError("boom")})
    assert bd.main(["--check"]) == 1


def test_dev_verb_rebuild_reports_a_failed_build_without_a_traceback(monkeypatch, capsys):
    """`--build` verbs run `gaia dev docs` after writing; a failed build must exit non-zero cleanly."""
    import subprocess

    import pytest

    from gaia_cli.commands.dev import helpers

    def failedBuild(cmd, check):
        raise subprocess.CalledProcessError(1, cmd)

    monkeypatch.setattr(helpers.subprocess, "run", failedBuild)
    with pytest.raises(SystemExit) as raised:
        helpers._run_docs_build(None)
    assert raised.value.code == 1
    err = capsys.readouterr().err
    assert "registry change was written" in err
    assert "gaia dev docs" in err
