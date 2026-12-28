"""One runner decision reads exactly one ledger snapshot (#2420).

The review of PR #2393 found the runner reading the ledger several times inside one decision. These tests hold the
rule in two ways: no two reads without a write, a scan or a new call between them, and no result built from one state
of a work item but recorded against another.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from gaia_cli.steward import fullrun
from gaia_cli.steward.ledger import FileLedgerStore, GitRefLedgerStore, update

from tests.steward.test_fullrun import (
    BUILD,
    Clock,
    StubSensor,
    actionTypes,
    drive,
    editLedger,
    fileStore,
    makeFixture,
    makeRunner,
    pinMaxInFlight,
    writeBuildArtifacts,
)

HYGIENE = "repository-hygiene"


class LoggedStore(FileLedgerStore):
    """Records every read the runner makes for a decision, apart from the reads inside a write."""

    def __init__(self, path: Path) -> None:
        super().__init__(path)
        self.events: list[str] = []
        self.writing = False

    def load(self):
        if not self.writing:
            self.events.append("read")
        return super().load()


class LoggedSensor(StubSensor):
    _telemetry_attrs = frozenset({"scans", "events"})

    def __init__(self, events: list[str], subjects: list[str]) -> None:
        super().__init__(HYGIENE, "repository_hygiene", subjects)
        self.events = events

    def scan(self, repo_root: Path, observed_at: str):
        self.events.append("scan")
        return super().scan(repo_root, observed_at)


def logged(monkeypatch: pytest.MonkeyPatch, store: LoggedStore) -> None:
    """Mark writes, and mark each public call: a new call is a new decision."""

    def wrapped(target: Any, mutate: Any, **kwargs: Any):
        store.writing = True
        try:
            return update(target, mutate, **kwargs)
        finally:
            store.writing = False
            store.events.append("write")

    monkeypatch.setattr(fullrun, "update", wrapped)
    for name in ("start", "resume", "record", "status"):
        original = getattr(fullrun.FullRunner, name)

        def entry(self: Any, *args: Any, _original: Any = original, **kwargs: Any):
            store.events.append("call")
            return _original(self, *args, **kwargs)

        monkeypatch.setattr(fullrun.FullRunner, name, entry)


@pytest.mark.parametrize("subjects,drift", [(["one", "two", "three"], True), ([], False)])
def test_a_whole_run_never_reads_the_ledger_twice_for_one_decision(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, subjects: list[str], drift: bool,
) -> None:
    repo, _bare = makeFixture(tmp_path, mirrorDrift=drift)
    pinMaxInFlight(repo, 2, perRun=2)
    store = LoggedStore(tmp_path / "ledger" / "ledger.json")
    logged(monkeypatch, store)
    held: list[tuple[dict[str, Any], str]] = []
    original = fullrun.FullRunner._load

    def load(self: Any) -> dict[str, Any]:
        document = original(self)
        if not held or held[-1][0] is not document:
            held.append((document, json.dumps(document, sort_keys=True)))
        return document

    monkeypatch.setattr(fullrun.FullRunner, "_load", load)
    runner = makeRunner(repo, store, [LoggedSensor(store.events, subjects)], clock=Clock())
    view = drive(runner, runner.start("full"), repo)
    assert view.status in {"completed", "awaiting-action"}, view.to_dict()
    pairs = [index for index, pair in enumerate(zip(store.events, store.events[1:])) if pair == ("read", "read")]
    assert pairs == [], [store.events[max(0, index - 3):index + 3] for index in pairs]
    assert store.events.count("read") > 5
    # A decision only reads its snapshot. Nothing it does may change it for the next reader.
    assert all(json.dumps(document, sort_keys=True) == before for document, before in held)


def test_reads_between_two_writes_ignore_a_concurrent_append(tmp_path: Path) -> None:
    repo, _bare = makeFixture(tmp_path)
    store = fileStore(tmp_path)
    runner = makeRunner(repo, store, [StubSensor(HYGIENE, "repository_hygiene", ["one"])], clock=Clock())
    runId = runner.start("full").runId
    runner._forget()
    before = runner._loadRun(runId)

    def append(document: dict[str, Any]) -> None:
        document["runs"][runId]["integrationBranch"] = "dev/other"
        for item in document["work"].values():
            item["attempt"] = 9

    editLedger(store, append)
    document, run = runner._runIn(runId)
    assert run is before and run["integrationBranch"] != "dev/other"
    assert all(item["attempt"] == 1 for item in document["work"].values())
    runner._setStatus(runId, "active", "")
    document, run = runner._runIn(runId)
    assert run["integrationBranch"] == "dev/other" and all(item["attempt"] == 9 for item in document["work"].values())


def _builtRun(tmp_path: Path, **overrides: Any):
    repo, _bare = makeFixture(tmp_path)
    store = overrides.pop("store", None) or fileStore(tmp_path)
    sensor = StubSensor(HYGIENE, "repository_hygiene", ["one"])
    runner = makeRunner(repo, store, [sensor], clock=Clock(), **overrides)
    view = runner.start("full")
    diff, proof = writeBuildArtifacts(repo)
    runner.record(view.runId, view.actions[0]["stepId"], {**BUILD, "diffPath": str(diff), "proofPath": str(proof)})
    return repo, store, sensor, view.runId


@pytest.mark.parametrize("proofExit", [0, 1], ids=["clean patch", "mechanical reject"])
def test_a_verdict_is_dropped_when_the_work_item_moved_to_another_build(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, proofExit: int,
) -> None:
    repo, store, sensor, runId = _builtRun(tmp_path)
    if proofExit:
        writeBuildArtifacts(repo, proofExit=proofExit)
    (debtId,) = store.load()[0]["work"]
    moved: list[int] = []

    def rebuild(document: dict[str, Any]) -> None:
        item = document["work"][debtId]
        item["attempt"] = 2
        item["build"] = {**item["build"], "attempt": 2, "summary": "a second build by somebody else"}

    original = fullrun.FullRunner._verifyOne

    def verifyOne(self: Any, *args: Any):
        moved.append(1)
        editLedger(store, rebuild)  # another process appends while this one is verifying build 1
        return original(self, *args)

    monkeypatch.setattr(fullrun.FullRunner, "_verifyOne", verifyOne)
    view = makeRunner(repo, store, [sensor], clock=Clock()).resume(runId)
    document = store.load()[0]
    run, item = document["runs"][runId], document["work"][debtId]
    assert moved and run["phases"]["verify"]["results"][0]["result"] == "superseded", view.to_dict()
    # Build 1's result is never attached to attempt 2: no verifier is asked, nothing is rejected, no attempt is spent.
    assert [a["type"] for a in run["actions"]] == ["agent.build"]
    assert item["state"] == "building" and item["build"]["attempt"] == 2 and item["verification"] is None

    # The build that is there now is verified on its own by the next run.
    if not proofExit:
        monkeypatch.setattr(fullrun.FullRunner, "_verifyOne", original)
        nextView = makeRunner(repo, store, [sensor], clock=Clock()).start("verify")
        assert actionTypes(nextView) == ["agent.verify"] and nextView.actions[0]["params"]["attempt"] == 2


def test_custody_verification_takes_the_item_and_its_bundle_from_one_snapshot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from gaia_cli.steward import custody_ops

    repo, _bare = makeFixture(tmp_path)
    store = GitRefLedgerStore(repo)
    sensor = StubSensor(HYGIENE, "repository_hygiene", ["one"])
    runner = makeRunner(repo, store, [sensor], clock=Clock(), evidence="git")
    view = runner.start("full")
    diff, proof = writeBuildArtifacts(repo)
    runner.record(view.runId, view.actions[0]["stepId"], {**BUILD, "diffPath": str(diff), "proofPath": str(proof)})
    (debtId,) = store.load()[0]["work"]
    own = store.load()[0]["work"][debtId]["evidence"]["buildBundle"]
    asked: list[str] = []
    original = custody_ops.verifyFromCustody

    def spy(*args: Any, **kwargs: Any):
        asked.append(kwargs["bundleId"])
        return original(*args, **kwargs)

    monkeypatch.setattr(custody_ops, "verifyFromCustody", spy)
    openCustody = fullrun.FullRunner._custody

    def repoint(self: Any):
        # Between the read of the item and the read of its pointer, another process names a different bundle.
        editLedger(store, lambda document: document["work"][debtId]["evidence"].update(buildBundle="b" * 64))
        return openCustody(self)

    monkeypatch.setattr(fullrun.FullRunner, "_custody", repoint)
    makeRunner(repo, store, [sensor], clock=Clock(), evidence="git").resume(view.runId)
    assert asked == [own]


def test_an_adopted_build_is_not_offered_again_once_its_outcome_arrived(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo, _bare = makeFixture(tmp_path)
    store, clock = fileStore(tmp_path), Clock()
    sensor = StubSensor(HYGIENE, "repository_hygiene", ["one"])
    first = makeRunner(repo, store, [sensor], clock=clock)
    view = first.start("full")
    diff, proof = writeBuildArtifacts(repo)
    clock.advance(hours=2)
    original = fullrun.FullRunner._buildOutputs

    def late(self: Any, runId: str, slug: str):
        if runId != view.runId:

            def arrive(document: dict[str, Any]) -> None:
                (item,) = document["work"].values()
                item["build"] = {"dispatchId": item["dispatchId"], "attempt": 1, "noChange": False, "diffPath": str(diff),
                                 "proofPath": str(proof), "summary": "late", "agentId": "builder-1", "recordedAt": "x"}

            editLedger(store, arrive)
        return original(self, runId, slug)

    monkeypatch.setattr(fullrun.FullRunner, "_buildOutputs", late)
    adopting = makeRunner(repo, store, [sensor], clock=clock).start("full")
    assert actionTypes(adopting) == ["agent.verify"], adopting.to_dict()
