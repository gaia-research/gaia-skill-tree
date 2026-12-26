"""The verifications of one pass share a scan only when a new one would read the same things (#2770)."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest

from gaia_cli.steward import routing
from gaia_cli.steward.clock import setClock
from gaia_cli.steward.controller import StewardController
from gaia_cli.steward.ledger import GitRefLedgerStore, formatTime
from gaia_cli.steward.models import SensorScan
from gaia_cli.steward.policy import StewardPolicy
from gaia_cli.steward.routing import RoutingError, compute_patch_attribution, render_verification
from gaia_cli.steward.sharedscan import MAXBASES, SharedObservation

from tests.steward.test_census_refresh import CensusSensor, PULLS, built, place, runnerOn
from tests.steward.test_fullrun import (
    BUILD,
    Clock,
    StubSensor,
    actionTypes,
    cloneOf,
    commitAll,
    fileStore,
    git,
    makeFixture,
    pinMaxInFlight,
    write,
    writeBuildArtifacts,
)
from tests.steward.test_input_read_clock import pulls

HYGIENE = "repository-hygiene"
KIND = "repository_hygiene"


@pytest.fixture
def clock() -> Iterator[Clock]:
    value = Clock("2026-10-20T00:00:00+00:00")
    previous = setClock(value)
    try:
        yield value
    finally:
        setClock(previous)


class TreeSensor(StubSensor):
    """Reports the queue's findings and remembers which tree each scan looked at."""

    _telemetry_attrs = frozenset({"scans", "trees", "checkout", "late"})

    def __init__(self, checkout: Path, subjects: list[str]) -> None:
        super().__init__(HYGIENE, KIND, subjects)
        self.checkout = checkout
        self.trees: list[str] = []
        self.late: Callable[[str, int], list[str]] = lambda tree, number: []

    def scan(self, repo_root: Path, observed_at: str):
        patched = (repo_root / "scripts/fix.py").is_file()
        tree = "checkout" if repo_root == self.checkout else "patched" if patched else "unpatched"
        self.trees.append(tree)
        found, self.subjects = self.subjects, [*self.subjects, *self.late(tree, len(self.trees))]
        try:
            return super().scan(repo_root, observed_at)
        finally:
            self.subjects = found

    def count(self, tree: str) -> int:
        return self.trees.count(tree)


class PartialSensor(StubSensor):
    """Skips a subject in every tree, so its coverage is never complete."""

    def scan(self, repo_root: Path, observed_at: str) -> SensorScan:
        return SensorScan(observations=(), skipped=({"subjectType": "input", "subjectId": "one", "reason": "unreadable"},))


def queue(tmp_path: Path, clock: Clock, count: int, *others: Any):
    """A run with ``count`` builds waiting for verification."""

    repo, _bare = makeFixture(tmp_path)
    pinMaxInFlight(repo, count, perRun=count)
    commitAll(repo, "policy")
    git(repo, "push", "-q", "origin", "main", "main:refs/heads/dev/integration", "--force")
    sensor = TreeSensor(repo, [f"item-{number}" for number in range(count)])
    store = fileStore(tmp_path)
    runner = runnerOn(repo, store, clock, [sensor, *others], None)
    view = runner.start("full")
    assert actionTypes(view) == ["agent.build"] * count, view.to_dict()
    artifacts = []
    for number, action in enumerate(view.actions):
        diff, proof = writeBuildArtifacts(repo, f"c{number}")
        artifacts.append((action["debtId"], diff, proof))
        runner.record(view.runId, action["stepId"], {**BUILD, "diffPath": str(diff), "proofPath": str(proof)})
    sensor.trees.clear()
    return repo, runner, sensor, view.runId, sorted(artifacts)


def afterItem(runner: Any, number: int, change: Callable[[], None]) -> None:
    """Make ``change`` once the ``number``-th verification of the pass is done."""

    original, done = runner._verifyOne, []

    def verify(*args: Any, **kwargs: Any) -> Any:
        result = original(*args, **kwargs)
        done.append(result)
        if len(done) == number:
            change()
        return result

    runner._verifyOne = verify


def duringVerify(runner: Any, sensor: TreeSensor) -> list[str]:
    """The trees scanned by the verify phase alone."""

    trees: list[str] = []
    original = runner._phaseVerify

    def phase(runId: str) -> bool:
        sensor.trees.clear()
        try:
            return original(runId)
        finally:
            trees.extend(sensor.trees)

    runner._handlers["verify"] = phase
    return trees


def worktrees(repo: Path) -> int:
    return git(repo, "worktree", "list", "--porcelain").count("worktree ")


# --- one pass, one baseline -----------------------------------------------------


def test_a_queue_of_items_takes_one_baseline_scan(tmp_path: Path, clock: Clock) -> None:
    repo, runner, sensor, runId, _items = queue(tmp_path, clock, 4)
    trees = duringVerify(runner, sensor)
    view = runner.resume(runId)
    assert actionTypes(view) == ["agent.verify"] * 4, view.to_dict()
    assert {tree: trees.count(tree) for tree in sorted(set(trees))} == {"checkout": 1, "patched": 4, "unpatched": 1}
    assert view.summary["verify"]["scansShared"] == {"checkout": 3, "unpatched": 3}
    assert worktrees(repo) == 1, "the shared tree is removed with the pass"


def test_every_item_keeps_a_receipt_and_a_scan_of_its_own_patch(tmp_path: Path, clock: Clock) -> None:
    repo, runner, sensor, runId, items = queue(tmp_path, clock, 3)
    runner.resume(runId)
    receipts = [json.loads(path.read_text()) for path in (repo / ".gaia/steward/receipts").glob("*.json")]
    verdicts = [r["artifact"] for r in receipts if r.get("action") == "verify"]
    assert sorted(v["debtId"] for v in verdicts) == [debtId for debtId, _diff, _proof in items]
    assert sensor.count("patched") == 3


# --- any difference is a new scan -------------------------------------------------


def commitSomething(repo: Path, _clock: Clock) -> None:
    write(repo / "src/app.py", "VALUE = 2\n")
    commitAll(repo, "moved")


def leaveTheTreeDirty(repo: Path, _clock: Clock) -> None:
    write(repo / "src/app.py", "VALUE = 3\n")


def changeAnInput(repo: Path, _clock: Clock) -> None:
    write(repo / ".gaia/steward/inputs/extra.json", '{"generatedAt": "2026-10-20T00:00:00Z"}\n')


def moveARemoteRef(repo: Path, _clock: Clock) -> None:
    git(repo, "update-ref", "refs/remotes/origin/other", "HEAD")


def crossMidnight(_repo: Path, clock: Clock) -> None:
    """Twenty minutes, well inside the census lifetime: the date is the only thing that changes."""

    assert clock().strftime("%H:%M") == "23:50"
    clock.advance(minutes=20)


def outliveACensus(_repo: Path, clock: Clock) -> None:
    clock.advance(minutes=61)


@pytest.mark.parametrize(
    "change,checkout,unpatched",
    [
        (lambda _repo, clock: clock.advance(minutes=30), 1, 1),
        (commitSomething, 2, 2),
        (leaveTheTreeDirty, 2, 1),  # the unpatched tree is a clean checkout of the base commit, and that has not changed
        (changeAnInput, 2, 2),
        (moveARemoteRef, 2, 2),
        (crossMidnight, 2, 2),
        (outliveACensus, 2, 2),
    ],
    ids=["nothing", "commit", "dirty-tree", "input", "remote-ref", "utc-day", "census-lifetime"],
)
def test_a_changed_tree_or_input_forces_a_new_scan(
    tmp_path: Path, clock: Clock, change: Callable[[Path, Clock], None], checkout: int, unpatched: int,
) -> None:
    if change is crossMidnight:
        clock.advance(hours=23, minutes=50)
    repo, runner, sensor, runId, _items = queue(tmp_path, clock, 2)
    runner.config.lease_ttl_seconds = 3 * 86400
    trees = duringVerify(runner, sensor)
    afterItem(runner, 1, lambda: change(repo, clock))
    view = runner.resume(runId)
    assert len(view.summary["verify"]["results"]) == 2, view.to_dict()
    assert (trees.count("checkout"), trees.count("unpatched"), trees.count("patched")) == (checkout, unpatched, 2)


def test_a_changed_sensor_forces_a_new_scan(tmp_path: Path, clock: Clock) -> None:
    repo, runner, sensor, runId, _items = queue(tmp_path, clock, 2)
    trees = duringVerify(runner, sensor)
    afterItem(runner, 1, lambda: setattr(sensor, "routine_ids", (7,)))
    runner.resume(runId)
    assert (trees.count("checkout"), trees.count("unpatched")) == (2, 2)


def test_an_expired_census_forces_a_new_scan_and_nothing_is_judged_on_the_old_one(tmp_path: Path, clock: Clock) -> None:
    subjects = ["one", "two"]
    repo, store, sensors, probe, _none, _collector, runId = built(tmp_path, clock, subjects, refresh=False)
    runner = runnerOn(repo, store, clock, sensors, None, lease_ttl_seconds=7200)
    afterItem(runner, 1, lambda: clock.advance(minutes=60, seconds=1))
    probe.ages.clear()
    view = runner.resume(runId)
    assert [r["result"] for r in view.summary["verify"]["results"]] == ["awaiting-verifier", "deferred"], view.to_dict()
    assert "complete" in probe.ages and "stale" in probe.ages


def test_a_replaced_census_forces_a_new_scan(tmp_path: Path, clock: Clock) -> None:
    repo, runner, sensor, runId, _items = queue(tmp_path, clock, 2, CensusSensor(clock))
    place(repo, PULLS, pulls(formatTime(clock())))

    def replace() -> None:
        clock.advance(minutes=5)
        place(repo, PULLS, pulls(formatTime(clock())))

    trees = duringVerify(runner, sensor)
    afterItem(runner, 1, replace)
    view = runner.resume(runId)
    assert actionTypes(view) == ["agent.verify"] * 2, view.to_dict()
    assert (trees.count("checkout"), trees.count("unpatched")) == (2, 2)


# --- verdicts stay independent ------------------------------------------------------


def verifyAll(repo: Path, runner: Any, items: list[tuple[str, Path, Path]], *, share: bool) -> tuple[list[Any], Any]:
    controller = runner._controllerInstance()
    with SharedObservation(repo, controller) as shared:
        results = [
            render_verification(repo, debtId, diff_path=diff, proof_path=proof, controller=controller,
                                shared=shared if share else None)[0].artifact
            for debtId, diff, proof in items
        ]
        counts = (shared.rootReused, shared.baseReused)
    return results, counts


@pytest.mark.parametrize("share", [True, False])
def test_a_patch_that_adds_debt_is_charged_and_its_neighbours_are_not(tmp_path: Path, clock: Clock, share: bool) -> None:
    repo, runner, sensor, _runId, items = queue(tmp_path, clock, 3)
    bad = items[1][1]
    bad.write_text(bad.read_text().replace("+print('fixed')", "+print('worse')"), encoding="utf-8")
    original = sensor.scan

    def scan(tree: Path, observedAt: str):
        fix = tree / "scripts/fix.py"
        worse = fix.is_file() and "worse" in fix.read_text()
        sensor.late = lambda _tree, _number: ["made-by-the-patch"] if worse else []
        return original(tree, observedAt)

    sensor.scan = scan
    results, _counts = verifyAll(repo, runner, items, share=share)
    assert [r.verdict for r in results] == ["pending", "escalate", "pending"]
    assert any("patch introduced new debt" in reason for reason in results[1].reasons)


def test_a_shared_baseline_never_convicts_a_patch(tmp_path: Path, clock: Clock) -> None:
    """A finding that appears by itself after the shared scan is in both trees, so the patch did not cause it."""

    repo, runner, sensor, _runId, items = queue(tmp_path, clock, 2)
    # Scans: checkout, unpatched and patched for item 1; the finding appears from the patched scan of item 2 on.
    sensor.late = lambda _tree, _number: ["appeared-by-itself"] if sensor.count("patched") >= 2 else []
    results, (_rootReused, baseReused) = verifyAll(repo, runner, items, share=True)
    assert [r.verdict for r in results] == ["pending", "pending"], [r.reasons for r in results]
    assert baseReused == 0 and sensor.count("unpatched") == 2 and sensor.count("patched") == 3


@pytest.mark.parametrize("share", [True, False])
def test_both_trees_get_the_same_inputs_when_one_changes_in_between(
    tmp_path: Path, clock: Clock, monkeypatch: pytest.MonkeyPatch, share: bool,
) -> None:
    """Another process may collect a census while the two trees are made. That is not the patch's doing."""

    repo, runner, sensor, _runId, items = queue(tmp_path, clock, 1)
    census = Path(".gaia/steward/inputs/github-prs.json")
    write(repo / census, "before\n")
    mirror, read, original = routing._mirror_sensor_inputs, [], sensor.scan

    def mirrorThenReplace(source: Path, tree: Path) -> bool:
        done = mirror(source, tree)
        write(repo / census, "after\n")
        return done

    def scan(tree: Path, observedAt: str) -> Any:
        if tree != repo:
            read.append((tree / census).read_text())
        return original(tree, observedAt)

    monkeypatch.setattr(routing, "_mirror_sensor_inputs", mirrorThenReplace)
    sensor.scan = scan
    commit = git(repo, "rev-parse", "HEAD")
    controller = runner._controllerInstance()
    with SharedObservation(repo, controller) as shared:
        assert compute_patch_attribution(repo, items[0][1].read_text(), items[0][0], controller, base_commit=commit,
                                         shared=shared if share else None) == ()
    assert read == ["before\n", "before\n"]


def test_a_scan_with_a_gap_is_never_shared(tmp_path: Path, clock: Clock) -> None:
    repo, runner, sensor, runId, _items = queue(tmp_path, clock, 2, PartialSensor("gap-probe", "gap"))
    trees = duringVerify(runner, sensor)
    view = runner.resume(runId)
    assert [r["result"] for r in view.summary["verify"]["results"]] == ["deferred", "deferred"], view.to_dict()
    assert trees.count("unpatched") == 2 and "scansShared" not in view.summary["verify"]


def test_a_rolled_back_item_leaves_the_shared_scan_usable(
    tmp_path: Path, clock: Clock, monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo, runner, sensor, _runId, items = queue(tmp_path, clock, 3)
    controller = runner._controllerInstance()
    persist, calls = routing._persist, []

    def failOnce(**kwargs: Any) -> Any:
        calls.append(kwargs["action"])
        if len(calls) == 2:
            raise OSError("no space left on device")
        return persist(**kwargs)

    monkeypatch.setattr(routing, "_persist", failOnce)
    outcomes = []
    with SharedObservation(repo, controller) as shared:
        for debtId, diff, proof in items:
            try:
                result, _diff, _outputs = render_verification(
                    repo, debtId, diff_path=diff, proof_path=proof, controller=controller, shared=shared)
                outcomes.append(result.artifact.verdict)
            except OSError:
                outcomes.append("rolled back")
    assert outcomes == ["pending", "rolled back", "pending"]
    assert (sensor.count("checkout"), sensor.count("unpatched")) == (1, 1)


def test_a_shared_observation_belongs_to_one_controller(tmp_path: Path, clock: Clock) -> None:
    repo, runner, sensor, _runId, items = queue(tmp_path, clock, 1)
    debtId, diff, proof = items[0]
    other = StewardController(sensors=(sensor,), clock=clock)
    with SharedObservation(repo, runner._controllerInstance()) as shared, pytest.raises(RoutingError, match="one controller"):
        render_verification(repo, debtId, diff_path=diff, proof_path=proof, controller=other, shared=shared)


def test_only_a_few_unpatched_trees_are_kept_and_all_are_removed(tmp_path: Path, clock: Clock) -> None:
    repo, runner, sensor, _runId, items = queue(tmp_path, clock, 1)
    commits = [git(repo, "rev-parse", "HEAD")]
    for number in range(MAXBASES + 1):
        write(repo / "src/app.py", f"VALUE = {number + 10}\n")
        commitAll(repo, f"base {number}")
        commits.append(git(repo, "rev-parse", "HEAD"))
    controller = runner._controllerInstance()
    with SharedObservation(repo, controller) as shared:
        for commit in commits:
            assert compute_patch_attribution(repo, items[0][1].read_text(), items[0][0], controller,
                                             base_commit=commit, shared=shared) == ()
            assert worktrees(repo) <= 1 + MAXBASES
        assert shared.base(commits[-1], shared._bases[commits[-1]].inputs, StewardPolicy.load(repo)) is not None
        assert shared.base(commits[0], "", StewardPolicy.load(repo)) is None, "the oldest tree made room"
    assert worktrees(repo) == 1


def test_items_restored_from_custody_on_another_machine_share_a_baseline_too(tmp_path: Path, clock: Clock) -> None:
    """Restoring an item writes its patch and receipts under the state directory. That is no change of what a scan reads."""

    repo, bare = makeFixture(tmp_path)
    pinMaxInFlight(repo, 3, perRun=3)
    commitAll(repo, "policy")
    git(repo, "push", "-q", "origin", "main", "main:refs/heads/dev/integration", "--force")

    def cloud(checkout: Path) -> tuple[Any, TreeSensor]:
        sensor = TreeSensor(checkout, ["one", "three", "two"])
        return runnerOn(checkout, GitRefLedgerStore(checkout), clock, [sensor], None, evidence="git"), sensor

    first, _sensor = cloud(repo)
    view = first.start("full")
    for number, action in enumerate(view.actions):
        diff, proof = writeBuildArtifacts(repo, f"c{number}")
        first.record(view.runId, action["stepId"], {**BUILD, "diffPath": str(diff), "proofPath": str(proof)})
    clock.advance(hours=2)  # the first machine is gone and its lease has lapsed

    second, sensor = cloud(cloneOf(bare, tmp_path / "cloudB").resolve())
    trees = duringVerify(second, sensor)
    verifying = second.start("verify")
    assert actionTypes(verifying) == ["agent.verify"] * 3, verifying.to_dict()
    assert {tree: trees.count(tree) for tree in sorted(set(trees))} == {"checkout": 1, "patched": 3, "unpatched": 1}
