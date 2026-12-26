"""A run that only the scan lock stopped is evaluated again on resume; every other failure is final (#2770)."""

from __future__ import annotations

import json
import shutil
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

import pytest

from gaia_cli.steward import scanlock
from gaia_cli.steward.fullrun import SCANLOCKFAILURE
from gaia_cli.steward.ledger import GitRefLedgerStore

from tests.steward.test_custody_fullrun import dispatchReceipts
from tests.steward.test_fullrun import (
    BUILD,
    Clock,
    StubSensor,
    actionTypes,
    fileStore,
    git,
    makeFixture,
    makeRunner,
    writeBuildArtifacts,
)
from tests.steward.test_scan_lock import _deadPid

HYGIENE = "repository-hygiene"


def sensorFor() -> StubSensor:
    return StubSensor(HYGIENE, "repository_hygiene", ["leaked-artifact"])


def lockOf(repo: Path) -> Path:
    return repo / ".gaia/steward" / scanlock.LOCKNAME


def plantLegacyLock(repo: Path) -> Path:
    lock = lockOf(repo)
    lock.mkdir(parents=True)
    return lock


def plantDeadLock(repo: Path) -> Path:
    lock = plantLegacyLock(repo)
    owner = replace(scanlock.currentOwner(), pid=_deadPid())
    (lock / scanlock.OWNERFILE).write_text(json.dumps({"schemaVersion": scanlock.LOCKSCHEMA, **asdict(owner)}))
    return lock


def runOf(store: Any, runId: str) -> dict[str, Any]:
    return store.load()[0]["runs"][runId]


def test_a_dead_holders_lock_does_not_stop_a_run(tmp_path: Path) -> None:
    repo, _bare = makeFixture(tmp_path)
    if not scanlock.lockState(plantDeadLock(repo)).reclaimable:
        pytest.skip("this platform cannot prove that a process is gone")
    view = makeRunner(repo, fileStore(tmp_path), [sensorFor()], clock=Clock()).start("full")
    assert view.status == "awaiting-action" and actionTypes(view) == ["agent.build"], view.to_dict()
    assert not lockOf(repo).exists()


def test_resume_evaluates_again_and_keeps_the_failure_on_record(tmp_path: Path) -> None:
    repo, bare = makeFixture(tmp_path)
    store = GitRefLedgerStore(repo)
    lock = plantLegacyLock(repo)
    runner = makeRunner(repo, store, [sensorFor()], clock=Clock())
    failed = runner.start("full")
    assert failed.status == "failed" and f"rm -r {lock}" in failed.error
    assert f"--resume {failed.runId}" in failed.nextAction
    tip = git(bare, "rev-parse", "refs/heads/steward/ledger")

    # The lock is still there and nothing proves that its holder is gone: say so, and write nothing.
    refused = runner.resume(failed.runId)
    assert refused.status == "failed" and f"rm -r {lock}" in refused.nextAction
    assert lock.is_dir() and git(bare, "rev-parse", "refs/heads/steward/ledger") == tip

    lock.rmdir()
    view = makeRunner(repo, store, [sensorFor()], clock=Clock()).resume(failed.runId)
    assert view.status == "awaiting-action" and actionTypes(view) == ["agent.build"], view.to_dict()
    assert view.error is None
    (entry,) = runOf(store, failed.runId)["recoveries"]
    assert entry["cause"] == SCANLOCKFAILURE and entry["error"] == failed.error and entry["phase"] == "observe"
    # Append-only: the commit that recorded the failure is still an ancestor, unchanged.
    git(bare, "merge-base", "--is-ancestor", tip, "refs/heads/steward/ledger")
    recorded = json.loads(git(bare, "show", f"{tip}:ledger.json"))["runs"][failed.runId]
    assert recorded["status"] == "failed" and recorded["error"] == failed.error


def test_resume_after_the_lock_never_dispatches_custody_work_twice(tmp_path: Path) -> None:
    repo, bare = makeFixture(tmp_path)
    clock, store = Clock(), GitRefLedgerStore(repo)
    runner = makeRunner(repo, store, [sensorFor()], clock=clock, evidence="git")
    view = runner.start("full")
    build = view.actions[0]
    diff, proof = writeBuildArtifacts(repo)
    runner.record(view.runId, build["stepId"], {**BUILD, "diffPath": str(diff), "proofPath": str(proof)})
    dispatches = dispatchReceipts(repo)
    before = store.load()[0]

    lock = plantLegacyLock(repo)
    stopped = makeRunner(repo, store, [sensorFor()], clock=clock, evidence="git").resume(view.runId)
    assert stopped.status == "failed" and stopped.phase in {"class_b", "verify"}
    lock.rmdir()
    resumed = makeRunner(repo, store, [sensorFor()], clock=clock, evidence="git").resume(view.runId)

    assert actionTypes(resumed) == ["agent.verify"], resumed.to_dict()
    after = store.load()[0]
    actions = after["runs"][view.runId]["actions"]
    assert [a["type"] for a in actions].count("agent.build") == 1
    assert dispatchReceipts(repo) == dispatches
    assert after["lane"] == before["lane"], "no attempt was charged and no slot moved"
    (debtId,) = after["work"]
    for pointer in ("dispatchBundle", "buildBundle"):
        assert after["work"][debtId]["evidence"][pointer] == before["work"][debtId]["evidence"][pointer]


def test_a_lock_met_while_waiting_on_a_builder_offers_the_same_build_again(tmp_path: Path) -> None:
    repo, _bare = makeFixture(tmp_path)
    clock, store = Clock(), fileStore(tmp_path)
    view = makeRunner(repo, store, [sensorFor()], clock=clock).start("full")
    prompt = repo / view.actions[0]["params"]["promptPath"]
    prompt.unlink()  # rendering it again needs a scan, and the scan meets the lock
    lock = plantLegacyLock(repo)
    assert makeRunner(repo, store, [sensorFor()], clock=clock).resume(view.runId).status == "failed"
    lock.rmdir()
    resumed = makeRunner(repo, store, [sensorFor()], clock=clock).resume(view.runId)
    assert [a["stepId"] for a in resumed.actions] == [view.actions[0]["stepId"]] and prompt.is_file()
    assert store.load()[0]["lane"]["entries"][0]["attempts"] == 1


def test_a_failure_recorded_by_an_older_version_is_recognised_by_its_exact_text(tmp_path: Path) -> None:
    repo, _bare = makeFixture(tmp_path)
    store = fileStore(tmp_path)
    lock = plantLegacyLock(repo)
    failed = makeRunner(repo, store, [sensorFor()], clock=Clock()).start("full")
    lock.rmdir()
    oldText = (f"StateError: Steward scan lock exists at {lock}; another scan is active or a prior process crashed. "
               "Refusing to continue; remove the lock only after confirming no scan is running.")

    def age(document: dict[str, Any], text: str) -> None:
        run = document["runs"][failed.runId]
        run.pop("failure", None)
        run["error"] = text

    for text, expected in ((f"RuntimeError: {oldText}", "failed"), (oldText, "awaiting-action")):
        document, version = store.load()
        document = json.loads(json.dumps(document))
        age(document, text)
        store.compare_and_swap(version, document, "older version")
        assert makeRunner(repo, store, [sensorFor()], clock=Clock()).resume(failed.runId).status == expected


def test_every_other_failure_stays_final(tmp_path: Path) -> None:
    repo, _bare = makeFixture(tmp_path)
    store = fileStore(tmp_path)
    runner = makeRunner(repo, store, [sensorFor()], clock=Clock())
    runner.config.controller_factory = lambda: type("Broken", (), {
        "sensors": (), "scan": lambda self, root: (_ for _ in ()).throw(RuntimeError("Steward scan lock exists at x"))})()
    failed = runner.start("full")
    assert failed.status == "failed"
    before = store.load()
    replayed = makeRunner(repo, store, [sensorFor()], clock=Clock()).resume(failed.runId)
    assert replayed.status == "failed" and replayed.error == failed.error
    assert store.load() == before


@pytest.mark.parametrize("mode,expected", [("full", "failed"), ("observe", "awaiting-action")])
def test_a_newer_acting_run_owns_the_work_so_the_old_run_stays_closed(tmp_path: Path, mode: str, expected: str) -> None:
    repo, _bare = makeFixture(tmp_path)
    store, clock = fileStore(tmp_path), Clock()
    lock = plantLegacyLock(repo)
    failed = makeRunner(repo, store, [sensorFor()], clock=clock).start("full")
    lock.rmdir()
    newer = makeRunner(repo, store, [sensorFor()], clock=clock).start(mode)
    if mode == "full":
        makeRunner(repo, store, [sensorFor()], clock=clock).abandon(newer.runId, "fixture")
    view = makeRunner(repo, store, [sensorFor()], clock=clock).resume(failed.runId)
    assert view.status == expected, view.to_dict()
    if mode == "full":
        assert newer.runId in view.nextAction and "newer run" in view.nextAction
    builds = [a for run in store.load()[0]["runs"].values() for a in run["actions"] if a["type"] == "agent.build"]
    assert len(builds) == 1


def test_a_live_lock_is_released_and_the_run_continues(tmp_path: Path) -> None:
    repo, _bare = makeFixture(tmp_path)
    store = fileStore(tmp_path)
    state = repo / ".gaia/steward"
    runner = makeRunner(repo, store, [sensorFor()], clock=Clock())
    with scanlock.exclusive_scan_lock(lockOf(repo), repo_root=repo, state_root=state):
        failed = runner.start("full")
        assert failed.status == "failed" and "still running" in failed.error
        assert "still running" in runner.resume(failed.runId).nextAction
    assert not lockOf(repo).exists()
    assert runner.resume(failed.runId).status == "awaiting-action"
    shutil.rmtree(state)
