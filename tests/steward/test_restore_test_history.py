from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts import steward_restore_test_history as restore

GOOD = {"schemaVersion": "steward-test-history-v1", "collectedAt": "2026-12-12T00:00:00Z",
        "runs": [{"runId": "1", "sha": "a" * 40, "results": {"t.py::x": "passed"}}]}
LISTING = {"artifacts": [
    {"expired": True, "created_at": "2026-12-13T00:00:00Z", "workflow_run": {"id": 9}},
    {"expired": False, "created_at": "2026-12-01T00:00:00Z", "workflow_run": {"id": 1}},
    {"expired": False, "created_at": "2026-12-12T00:00:00Z", "workflow_run": {"id": 2}},
]}


def fakeGh(monkeypatch: pytest.MonkeyPatch, listing: object, payload: str | None) -> list[list[str]]:
    calls: list[list[str]] = []

    def run(args: list[str]) -> str:
        calls.append(args)
        if args[0] == "api":
            return json.dumps(listing)
        if payload is not None:
            Path(args[args.index("--dir") + 1], "test-history.json").write_text(payload, encoding="utf-8")
        return ""

    monkeypatch.setattr(restore, "gh", run)
    return calls


def testNewestUnexpiredArtifactIsRestored(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = fakeGh(monkeypatch, LISTING, json.dumps(GOOD))
    out = tmp_path / "inputs" / "test-history.json"
    assert restore.main(["--repository", "o/r", "--output", str(out)]) == 0
    assert json.loads(out.read_text()) == GOOD
    assert calls[1][:3] == ["run", "download", "2"]


def testInvalidSchemaFailsClosedAndKeepsExistingFile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fakeGh(monkeypatch, LISTING, json.dumps({**GOOD, "schemaVersion": "other"}))
    out = tmp_path / "test-history.json"
    out.write_text("keep", encoding="utf-8")
    assert restore.main(["--repository", "o/r", "--output", str(out)]) == 1
    assert out.read_text() == "keep"


def testInvalidRunFailsClosed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    bad = {**GOOD, "runs": [{"runId": "1", "sha": "a", "results": {"t.py::x": "weird"}}]}
    fakeGh(monkeypatch, LISTING, json.dumps(bad))
    out = tmp_path / "test-history.json"
    assert restore.main(["--repository", "o/r", "--output", str(out)]) == 1
    assert not out.exists()


def testNoLiveArtifactFailsClosed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fakeGh(monkeypatch, {"artifacts": [LISTING["artifacts"][0]]}, None)
    out = tmp_path / "test-history.json"
    assert restore.main(["--repository", "o/r", "--output", str(out)]) == 1
    assert not out.exists()


def testMissingFileInArtifactFailsClosed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fakeGh(monkeypatch, LISTING, None)
    out = tmp_path / "test-history.json"
    assert restore.main(["--repository", "o/r", "--output", str(out)]) == 1
    assert not out.exists()
