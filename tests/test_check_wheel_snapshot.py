"""The PyPI wheel must carry one complete registry snapshot (#2710)."""

import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from check_wheel_snapshot import ROOT, main, snapshotProblems  # noqa: E402

GRAPH = {"skills": [{"id": "grill"}]}


def _index(*ids):
    return {"buckets": {"grill": [{"id": i} for i in ids]}, "awaitingClassification": []}


def _wheel(tmp_path, files):
    path = tmp_path / "gaia_cli-10.0.2-py3-none-any.whl"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("gaia_cli/__init__.py", "")
        for name, content in files.items():
            archive.writestr(ROOT + name, content if isinstance(content, str) else json.dumps(content))
    return path


def test_complete_snapshot_passes(tmp_path):
    wheel = _wheel(tmp_path, {"gaia.json": GRAPH, "named-skills.json": _index("a/one"), "named/a/one.md": "x"})
    assert snapshotProblems(wheel) == []
    assert main([str(wheel)]) == 0


@pytest.mark.parametrize(
    "files, expected",
    [
        ({}, "missing"),
        ({"gaia.json": GRAPH}, "named-skills.json"),
        ({"gaia.json": GRAPH, "named-skills.json": "{"}, "unreadable"),
        ({"gaia.json": GRAPH, "named-skills.json": _index()}, "lists no skills"),
        ({"gaia.json": {}, "named-skills.json": _index("a/one"), "named/a/one.md": "x"}, "gaia.json is empty"),
        (
            {"gaia.json": GRAPH, "named-skills.json": _index("a/one"), "named/a/one.md": "x", "named/a/new.md": "x"},
            "1 records missing from named-skills.json (for example a/new)",
        ),
        (
            {"gaia.json": GRAPH, "named-skills.json": _index("a/one", "a/gone"), "named/a/one.md": "x"},
            "1 indexed skills with no record (for example a/gone)",
        ),
    ],
)
def test_bad_snapshots_are_refused(tmp_path, capsys, files, expected):
    wheel = _wheel(tmp_path, files)
    assert main([str(wheel)]) == 1
    out = capsys.readouterr().out
    assert "::error::" in out and expected in out


def test_no_wheel_is_an_error():
    assert main([]) == 1


def _publishSteps():
    workflow = yaml.safe_load((REPO_ROOT / ".github/workflows/publish-pypi.yml").read_text(encoding="utf-8"))
    return workflow["jobs"]["publish"]["steps"]


@pytest.mark.skipif(sys.platform == "win32", reason="runs the workflow's bash step")
@pytest.mark.parametrize("version", ["10.1.0", "10.0.2"])
def test_every_release_bundles_its_own_asset(tmp_path, version):
    """Run the real step up to the download, with a recording `gh`."""
    step = next(s for s in _publishSteps() if s.get("name") == "Bundle registry snapshot")
    (tmp_path / "pyproject.toml").write_text(f'version = "{version}"\n', encoding="utf-8")
    fake = tmp_path / "gh"
    fake.write_text('#!/bin/sh\necho "$@" > gh-args\nexit 7\n', encoding="utf-8")
    fake.chmod(0o755)
    result = subprocess.run(
        ["bash", "-c", step["run"]], cwd=tmp_path, capture_output=True, text=True, env={"PATH": f"{tmp_path}:/usr/bin:/bin"}
    )
    assert result.returncode == 7, "a failed download must stop the build"
    assert (tmp_path / "gh-args").read_text(encoding="utf-8").startswith(f"release download v{version} ")


def test_the_check_runs_between_build_and_publish():
    steps = _publishSteps()

    def position(needle):
        return next(i for i, s in enumerate(steps) if needle in s.get("run", "") + s.get("uses", ""))

    assert position("python -m build") < position("check_wheel_snapshot.py") < position("gh-action-pypi-publish")
