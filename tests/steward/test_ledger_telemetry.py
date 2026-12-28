"""Ledger telemetry: bounded, free of content, and never able to change a run (#2420)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from gaia_cli.steward import ledgertelemetry as telemetry
from gaia_cli.steward.controller import local_inputs_fingerprint
from gaia_cli.steward.ledger import (
    FileLedgerStore,
    GitRefLedgerStore,
    LedgerBatch,
    LedgerConflict,
    LedgerUnavailable,
    readLedger,
    update,
)

from tests.steward.test_fullrun import (
    REPO_ROOT,
    Clock,
    StubSensor,
    drive,
    fileStore,
    makeFixture,
    makeRunner,
)

HYGIENE = "repository-hygiene"
RUNID = "run-20261020T000000Z-0123abcd"
NUMBERS = ("readMs", "writeMs", "casRetries", "bytesRead", "bytesWritten")


def rowsOf(repo: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in (repo / telemetry.TELEMETRYFILE).read_text().splitlines()]


def wholeRun(repo: Path, store: Any) -> Any:
    runner = makeRunner(repo, store, [StubSensor(HYGIENE, "repository_hygiene", ["one"])], clock=Clock())
    return drive(runner, runner.start("full"), repo, builderId="builder-with-a-name", verifierId="verifier-with-a-name")


def test_every_operation_of_a_run_is_measured_with_fixed_words_and_numbers_only(tmp_path: Path) -> None:
    repo, _bare = makeFixture(tmp_path, mirrorDrift=True)
    view = wholeRun(repo, GitRefLedgerStore(repo))
    rows = rowsOf(repo)
    assert {"start", "resume", "record", "verify", "class_a", "class_b", "read", "report"} <= {r["operation"] for r in rows}
    for row in rows:
        assert set(row) == {"schemaVersion", "at", "runId", "operation", "transport", "outcome", *NUMBERS}
        assert row["schemaVersion"] == telemetry.SCHEMA and row["transport"] == "git-ref"
        assert row["operation"] in telemetry.OPERATIONS, "every message the runner writes is a listed operation"
        assert row["outcome"] in telemetry.OUTCOMES
        assert row["runId"] in {None, view.runId}
        assert re.fullmatch(r"[0-9TZ:.+-]+", row["at"])
        assert all(type(row[key]) in (int, float) and row[key] >= 0 for key in NUMBERS)
    written = [r for r in rows if r["outcome"] == "written"]
    assert written and all(r["bytesWritten"] > 0 and r["writeMs"] > 0 for r in written)
    assert all(r["bytesRead"] > 0 and r["readMs"] > 0 for r in written[1:])
    # Nothing the ledger holds, and nothing that names a person, a debt or a place, is in the file.
    text = (repo / telemetry.TELEMETRYFILE).read_text()
    for word in ("debt:", "builder-with-a-name", "verifier-with-a-name", "dev/integration", str(tmp_path), "build:", "http"):
        assert word not in text


def test_every_message_the_runner_can_write_is_a_listed_operation() -> None:
    source = (REPO_ROOT / "src/gaia_cli/steward/fullrun.py").read_text(encoding="utf-8")
    messages = set(re.findall(r'f?"(steward full [^"]*)"', source))
    from gaia_cli.steward.fullrun import PHASES

    concrete = {m.replace("{phase}", phase).replace("{status}", "active") for m in messages for phase in PHASES}
    named = {m for m in concrete if "{" not in m.split()[2] and m.split()[2] not in {"done", "recover"}}
    assert len(named) > 30 and all(telemetry.operationOf(m) != telemetry.OTHER for m in named), sorted(
        m for m in named if telemetry.operationOf(m) == telemetry.OTHER)


@pytest.mark.parametrize("message", [
    "a free text", "steward full", "steward full ", "steward full debt:unused_import:x", "steward full Record x", "record x"])
def test_an_unlisted_message_is_recorded_as_other(message: str) -> None:
    assert telemetry.operationOf(message) == telemetry.OTHER


def test_a_row_replaces_anything_that_is_not_a_known_word_or_run_id() -> None:
    batch = LedgerBatch(outcome="token ghp_x")
    row = telemetry.rowOf(batch, operation="evil", transport="https://x", runId="run-1 and more", at="now")
    assert (row["operation"], row["transport"], row["outcome"], row["runId"]) == ("other", "other", "other", None)
    assert telemetry.rowOf(LedgerBatch(), operation="read", transport="git-ref", runId=RUNID, at="now")["runId"] == RUNID
    assert telemetry.rowOf(LedgerBatch(), operation="read", transport="git-ref", runId=RUNID + "\n", at="now")["runId"] is None


class ContendedStore(FileLedgerStore):
    """Loses the first `losses` compare-and-swaps to another writer."""

    losses = 0

    def compare_and_swap(self, expected: Any, document: Any, message: str) -> str:
        if self.losses:
            self.losses -= 1
            raise LedgerConflict("fixture: somebody else wrote first")
        return super().compare_and_swap(expected, document, message)


def test_a_batch_counts_retries_latency_and_bytes_over_all_attempts(tmp_path: Path) -> None:
    store = ContendedStore(tmp_path / "ledger.json")
    seen: list[LedgerBatch] = []

    def touch(document: dict[str, Any]) -> str:
        document["leases"]["x"] = {"holder": "h", "acquiredAt": "2026-10-20T00:00:00Z", "expiresAt": "2026-10-21T00:00:00Z"}
        return "result"

    update(store, touch, observe=seen.append)
    size = (tmp_path / "ledger.json").stat().st_size
    store.losses = 2
    result, _version = update(store, lambda d: d["leases"].clear() or "result", sleep=lambda _s: None, observe=seen.append)
    assert result == "result"
    update(store, lambda _d: None, observe=seen.append)
    first, contended, unchanged = seen
    assert (first.outcome, first.casRetries, first.bytesWritten) == ("written", 0, size)
    assert (contended.outcome, contended.casRetries) == ("written", 2)
    assert contended.bytesRead >= 3 * size and contended.bytesWritten == store.path.stat().st_size
    assert (unchanged.outcome, unchanged.bytesWritten, unchanged.writeSeconds) == ("unchanged", 0, 0.0)

    store.losses = 9
    with pytest.raises(LedgerConflict):
        update(store, touch, retries=1, sleep=lambda _s: None, observe=seen.append)
    assert (seen[-1].outcome, seen[-1].casRetries) == ("conflict", 1)
    store.path.write_text("not json")
    for call in (lambda: update(store, touch, observe=seen.append), lambda: readLedger(store, observe=seen.append)):
        with pytest.raises(LedgerUnavailable):
            call()
        assert seen[-1].outcome == "unavailable"


def test_an_observer_that_raises_changes_neither_a_result_nor_an_error(tmp_path: Path) -> None:
    store = fileStore(tmp_path)

    def broken(_batch: LedgerBatch) -> None:
        raise RuntimeError("telemetry is down")

    assert update(store, lambda _d: 7, observe=broken)[0] == 7
    assert readLedger(store, observe=broken)[0]["schemaVersion"] == "steward-ledger-v1"

    def refuse(_document: dict[str, Any]) -> None:
        raise KeyError("the real error")

    with pytest.raises(KeyError, match="the real error"):
        update(store, refuse, observe=broken)


def _breakWith(kind: str, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = repo / telemetry.TELEMETRYFILE
    path.parent.mkdir(parents=True)
    if kind == "symlink":
        path.symlink_to(repo / "src/app.py")
    elif kind == "directory":
        path.mkdir()
    else:
        def full(*_args: Any) -> None:
            raise OSError(28, "No space left on device")

        monkeypatch.setattr(telemetry, "_append", full)


@pytest.mark.parametrize("kind", ["symlink", "directory", "disk full"])
def test_broken_telemetry_never_changes_a_decision_or_an_exit_code(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str,
) -> None:
    outcomes = []
    for name in ("healthy", "broken"):
        repo, _bare = makeFixture(tmp_path / name)
        if name == "broken":
            _breakWith(kind, repo, monkeypatch)
        store = fileStore(tmp_path / name)
        view = wholeRun(repo, store)
        run = store.load()[0]["runs"][view.runId]
        outcomes.append((view.exitCode, view.status, [(a["type"], a["status"]) for a in run["actions"]],
                         [(s["stepId"], s["status"]) for s in run["steps"]]))
        if name == "broken":
            assert (repo / "src/app.py").read_text() == "VALUE = 1\n"
    assert outcomes[0] == outcomes[1]


def test_the_file_is_bounded_and_keeps_the_newest_whole_lines(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(telemetry, "MAXBYTES", 4000)
    monkeypatch.setattr(telemetry, "KEEPBYTES", 2000)
    recorder = telemetry.LedgerTelemetry(tmp_path, transport="local-file", clock=Clock())
    for number in range(200):
        recorder.record(LedgerBatch(outcome="read", bytesRead=number), operation="read", runId=RUNID)
        assert recorder.path.stat().st_size <= 4000
    numbers = [row["bytesRead"] for row in rowsOf(tmp_path)]
    assert numbers == list(range(200 - len(numbers), 200)) and len(numbers) > 5
    assert recorder.path.stat().st_mode & 0o777 == 0o600


def test_telemetry_is_not_an_input_of_the_next_observation(tmp_path: Path) -> None:
    state = tmp_path / ".gaia/steward"
    state.mkdir(parents=True)
    before = local_inputs_fingerprint(state)
    telemetry.LedgerTelemetry(tmp_path, transport="git-ref", clock=Clock()).record(LedgerBatch(), operation="read")
    assert rowsOf(tmp_path) and local_inputs_fingerprint(state) == before


def test_status_stays_read_only(tmp_path: Path) -> None:
    repo, _bare = makeFixture(tmp_path)
    makeRunner(repo, fileStore(tmp_path), [], clock=Clock()).status()
    assert not (repo / telemetry.TELEMETRYFILE).exists()
