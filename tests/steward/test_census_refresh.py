"""A run keeps its censuses fresh, and a census that is not fresh is never used as if it were (#2770)."""

from __future__ import annotations

import json
import shutil
import sys
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from gaia_cli.steward import censusrefresh, fullrun
from gaia_cli.steward.censusrefresh import CensusConfigError, CensusRefresher, repositoryFor
from gaia_cli.steward.clock import setClock
from gaia_cli.steward.controller import StewardController
from gaia_cli.steward.issuehygiene import census as issueCensus
from gaia_cli.steward.ledger import formatTime
from gaia_cli.steward.policy import StewardPolicy
from gaia_cli.steward.primitives import SensorNotEvaluated, SensorUnavailable
from gaia_cli.steward.prmaintenance import collect
from gaia_cli.steward.prmaintenance.census import loadPrCensus
from gaia_cli.steward.prmaintenance.producers import REGISTRY_PATH

from tests.steward.test_fullrun import (
    BUILD,
    REPO_ROOT,
    Clock,
    StubSensor,
    VERIFY,
    actionTypes,
    commitAll,
    fileStore,
    git,
    makeFixture,
    makeRunner,
    pinMaxInFlight,
    writeBuildArtifacts,
)
from tests.steward.test_input_read_clock import issues, pulls

HYGIENE = "repository-hygiene"
ISSUES, PULLS = censusrefresh.SOURCES
START = "2026-10-20T00:00:00+00:00"


@pytest.fixture
def clock() -> Iterator[Clock]:
    value = Clock(START)
    previous = setClock(value)
    try:
        yield value
    finally:
        setClock(previous)


class CensusSensor(StubSensor):
    """Judges the pull-request census exactly as the real sensor does, then takes ``takes`` minutes."""

    _telemetry_attrs = frozenset({"scans", "clock", "ages"})

    def __init__(self, clock: Clock, *, takes: float = 0) -> None:
        super().__init__("pr-maintenance-probe", "pr_probe")
        self.clock = clock
        self.takes = takes
        self.ages: list[str] = []

    def scan(self, repo_root: Path, observed_at: str):
        path = repo_root / PULLS.path
        self.clock.advance(minutes=self.takes)
        if not path.is_file():
            raise SensorNotEvaluated("no pull-request census")
        status = loadPrCensus(path, now=observed_at, maxAgeSeconds=3600).status
        self.ages.append(status.status)
        if not status.complete:
            raise SensorUnavailable(f"pull-request census is {status.status}")
        return super().scan(repo_root, observed_at)


class Collector:
    """Stands in for the two collector scripts: writes a census of now, or fails the way they fail."""

    def __init__(self, repo: Path, clock: Clock) -> None:
        self.repo = repo
        self.clock = clock
        self.calls: list[str] = []
        self.mode = "complete"

    def __call__(self, argv: Any, root: Path) -> int | None:
        assert root == self.repo and argv[argv.index("--repo") + 1] == "owner/name"
        source = ISSUES if argv[1].endswith("steward_issue_census.py") else PULLS
        out = Path(argv[argv.index("--out") + 1])
        # Beside the live file and never on it: the issue collector finds its closed-issue baseline next to ``--out``.
        assert out.parent == (self.repo / source.path).parent and out.name != source.path.name
        self.calls.append(source.name)
        if self.mode == "crash":
            return 1
        if self.mode == "hang":
            return None
        document = (issues if source is ISSUES else pulls)(formatTime(self.clock()))
        if self.mode == "incomplete":
            for section in document["completeness"].values():
                section["complete"] = False
        if self.mode == "open-only":
            document["completeness"].update(open={"complete": True}, closed={"complete": False})
            for section in issueCensus.SECTIONS:
                document["completeness"][section]["complete"] = False
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("{" if self.mode == "garbage" else json.dumps(document), encoding="utf-8")
        return 0 if self.mode == "complete" else 3


def place(repo: Path, source: Any, document: dict[str, Any]) -> None:
    path = repo / source.path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document), encoding="utf-8")


def scripted(repo: Path) -> None:
    for source in censusrefresh.SOURCES:
        path = repo / source.script
        path.write_text("raise SystemExit('the tests never run this')\n", encoding="utf-8")
    commitAll(repo, "collectors")
    git(repo, "push", "-q", "origin", "main", "main:refs/heads/dev/integration", "--force")


def refresherOn(tmp_path: Path, clock: Clock) -> tuple[Path, CensusRefresher, Collector, StewardPolicy]:
    repo, _bare = makeFixture(tmp_path)
    scripted(repo)
    collector = Collector(repo, clock)
    return repo, CensusRefresher(repo, "owner/name", run=collector), collector, StewardPolicy.load(repo)


# --- the refresher ------------------------------------------------------------


def test_a_census_is_collected_when_missing_and_again_only_when_it_will_not_last(tmp_path: Path, clock: Clock) -> None:
    repo, refresher, collector, policy = refresherOn(tmp_path, clock)
    for source in refresher.sources:
        assert refresher.ensure(source, policy, clock)["state"] == "refreshed"
        assert refresher.ensure(source, policy, clock) is None
    clock.advance(minutes=44)
    assert [refresher.ensure(source, policy, clock) for source in refresher.sources] == [None, None]
    clock.advance(minutes=2)  # 46 minutes old: valid now, stale before a 15 minute step is over
    assert PULLS.read(repo, policy, clock())[0] == "complete"
    assert refresher.ensure(ISSUES, policy, clock) is None, "the issue census is valid for six hours"
    entry = refresher.ensure(PULLS, policy, clock)
    assert (entry["was"], entry["now"], entry["state"]) == ("complete", "complete", "refreshed")
    assert collector.calls == ["issues", "pull-requests", "pull-requests"]


@pytest.mark.parametrize("mode,state,now", [("incomplete", "incomplete", "incomplete"), ("crash", "failed", "stale"),
                                             ("hang", "failed", "stale")])
def test_a_collection_that_did_not_work_is_never_fresh_and_is_not_hammered(
    tmp_path: Path, clock: Clock, mode: str, state: str, now: str,
) -> None:
    repo, refresher, collector, policy = refresherOn(tmp_path, clock)
    place(repo, PULLS, pulls(formatTime(clock())))
    clock.advance(hours=2)
    collector.mode = mode
    entry = refresher.ensure(PULLS, policy, clock)
    assert (entry["was"], entry["now"], entry["state"]) == ("stale", now, state)
    assert not PULLS.staysFresh(repo, policy, clock())
    clock.advance(seconds=299)
    assert refresher.ensure(PULLS, policy, clock) is None and len(collector.calls) == 1
    clock.advance(seconds=1)
    collector.mode = "complete"
    assert refresher.ensure(PULLS, policy, clock)["state"] == "refreshed"


@pytest.mark.parametrize("age,takes,wait,left", [(58, 0, 3, "complete"), (46, 15, 0, "stale")],
                         ids=["expires-after-the-attempt", "expires-during-the-attempt"])
def test_a_failed_early_attempt_does_not_hold_back_the_collection_of_an_expired_census(
    tmp_path: Path, clock: Clock, age: int, takes: int, wait: int, left: str,
) -> None:
    """The back-off spares a census that is still good. Once it has expired, the next phase needs a new one."""

    repo, refresher, collector, policy = refresherOn(tmp_path, clock)
    place(repo, PULLS, pulls(formatTime(clock())))
    clock.advance(minutes=age)
    collector.mode = "crash"

    def slow(argv: Any, root: Path) -> int | None:
        clock.advance(minutes=takes)
        return collector(argv, root)

    refresher.run = slow
    entry = refresher.ensure(PULLS, policy, clock)
    assert (entry["was"], entry["now"], entry["state"]) == ("complete", left, "failed")
    if left == "complete":
        clock.advance(minutes=1)
        assert refresher.ensure(PULLS, policy, clock) is None, "59 minutes old: still good, so not tried again yet"
    clock.advance(minutes=wait)
    refresher.run, collector.mode = collector, "complete"
    entry = refresher.ensure(PULLS, policy, clock)
    assert entry is not None and (entry["was"], entry["now"], entry["state"]) == ("stale", "complete", "refreshed")


def test_a_census_that_went_missing_after_a_failed_early_attempt_is_collected_again(tmp_path: Path, clock: Clock) -> None:
    repo, refresher, collector, policy = refresherOn(tmp_path, clock)
    place(repo, PULLS, pulls(formatTime(clock())))
    clock.advance(minutes=46)
    collector.mode = "crash"
    assert refresher.ensure(PULLS, policy, clock)["now"] == "complete"
    (repo / PULLS.path).unlink()
    collector.mode = "complete"
    entry = refresher.ensure(PULLS, policy, clock)
    assert entry is not None and (entry["now"], entry["state"]) == ("complete", "refreshed")


@pytest.mark.parametrize("mode", ["incomplete", "garbage", "crash", "hang"])
def test_a_dead_collector_gets_one_attempt_when_the_census_expires_and_then_backs_off(
    tmp_path: Path, clock: Clock, mode: str,
) -> None:
    repo, refresher, collector, policy = refresherOn(tmp_path, clock)
    place(repo, PULLS, pulls(formatTime(clock())))
    clock.advance(minutes=58)
    collector.mode = mode
    attempts = []
    for _ in range(14):  # 58:00 to 64:30, the way a queue of verifications asks before every item
        if refresher.ensure(PULLS, policy, clock) is not None:
            attempts.append(clock())
        clock.advance(seconds=30)
    assert len(collector.calls) == len(attempts) == 2, "the early attempt, then one for the expired census"
    assert attempts[1] - attempts[0] < censusrefresh.RETRYAFTER
    clock.advance(minutes=2)
    assert refresher.ensure(PULLS, policy, clock) is not None and len(collector.calls) == 3, "the back-off ends by itself"


def test_exit_code_zero_without_a_new_census_is_a_failure(tmp_path: Path, clock: Clock) -> None:
    repo, _refresher, _collector, policy = refresherOn(tmp_path, clock)
    place(repo, PULLS, pulls(formatTime(clock())))
    clock.advance(minutes=50)
    entry = CensusRefresher(repo, "owner/name", run=lambda _argv, _root: 0).ensure(PULLS, policy, clock)
    assert entry["state"] == "failed" and entry["now"] == "complete", "the old one stays valid until it expires, no longer"


def inputNames(repo: Path) -> list[str]:
    return sorted(path.name for path in (repo / PULLS.path).parent.iterdir())


@pytest.mark.parametrize("mode,state", [("incomplete", "incomplete"), ("garbage", "failed"), ("crash", "failed"), ("hang", "failed")])
def test_a_valid_census_is_not_given_up_for_a_worse_one_and_still_expires(
    tmp_path: Path, clock: Clock, mode: str, state: str,
) -> None:
    repo, refresher, collector, policy = refresherOn(tmp_path, clock)
    place(repo, PULLS, pulls(formatTime(clock())))
    held = (repo / PULLS.path).read_bytes()
    clock.advance(minutes=46)
    collector.mode = mode
    entry = refresher.ensure(PULLS, policy, clock)
    assert (entry["was"], entry["now"], entry["state"]) == ("complete", "complete", state)
    assert (repo / PULLS.path).read_bytes() == held and inputNames(repo) == ["github-prs.json"]
    clock.advance(minutes=15)  # 61 minutes old: keeping it bought no extra life
    assert PULLS.read(repo, policy, clock())[0] == "stale"
    assert refresher.ensure(PULLS, policy, clock)["now"] == ("incomplete" if mode == "incomplete" else "stale")
    assert inputNames(repo) == ["github-prs.json"]


def test_a_complete_issue_census_is_not_given_up_for_one_without_closed_history(tmp_path: Path, clock: Clock) -> None:
    """Without closed history the sensor covers less, which defers every verification. After expiry it is better than nothing."""

    repo, refresher, collector, policy = refresherOn(tmp_path, clock)
    place(repo, ISSUES, issues(formatTime(clock())))
    clock.advance(hours=5, minutes=50)
    collector.mode = "open-only"
    entry = refresher.ensure(ISSUES, policy, clock)
    assert (entry["was"], entry["now"], entry["state"]) == ("complete", "complete", "incomplete")
    clock.advance(minutes=11)
    entry = refresher.ensure(ISSUES, policy, clock)
    assert (entry["was"], entry["now"], entry["state"]) == ("stale", censusrefresh.DEGRADED, "refreshed")


def test_the_real_collector_does_not_overwrite_a_valid_census_when_one_read_fails(
    tmp_path: Path, clock: Clock, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """One HTTP 502 on one open pull request makes the whole census incomplete (exit 3)."""

    from scripts import steward_pr_census

    repo, _refresher, _collector, policy = refresherOn(tmp_path, clock)
    name = "gaia-research/gaia-skill-tree"
    shutil.copyfile(REPO_ROOT / REGISTRY_PATH, repo / REGISTRY_PATH)

    def api(path: str, params: Any = None) -> tuple[Any, str]:
        if path.endswith("/pulls/7"):
            raise collect.CollectError(f"{path}: HTTP 502")
        if path.endswith("/pulls"):
            return ([{"number": 7}] if (params or {}).get("state") == "open" else []), ""
        if "/branches/" in path:
            return {"commit": {"sha": "a" * 40}}, ""
        return ([] if "/rules" in path else {"default_branch": "main"}), ""

    monkeypatch.setattr(steward_pr_census, "ghApi", api)
    monkeypatch.setattr(collect, "isoNow", lambda: formatTime(clock()))
    codes: list[int] = []

    def run(argv: Any, _root: Path) -> int:
        codes.append(steward_pr_census.main(list(argv[2:])))
        return codes[-1]

    place(repo, PULLS, pulls(formatTime(clock())))
    held = (repo / PULLS.path).read_bytes()
    clock.advance(minutes=46)
    entry = CensusRefresher(repo, name, run=run).ensure(PULLS, policy, clock)
    assert codes == [3] and (entry["now"], entry["state"]) == ("complete", "incomplete")
    assert (repo / PULLS.path).read_bytes() == held and inputNames(repo) == ["github-prs.json"]


def test_a_checkout_without_the_collector_runs_nothing(tmp_path: Path, clock: Clock) -> None:
    repo, refresher, collector, policy = refresherOn(tmp_path, clock)
    (repo / PULLS.script).unlink()
    assert refresher.ensure(PULLS, policy, clock)["state"] == "failed" and collector.calls == []


def test_the_default_runner_reports_the_exit_code_and_survives_a_hang(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(censusrefresh, "COLLECTTIMEOUT", 1)
    assert censusrefresh._run([sys.executable, "-c", "raise SystemExit(3)"], tmp_path) == 3
    assert censusrefresh._run([sys.executable, "-c", "import time; time.sleep(30)"], tmp_path) is None
    assert censusrefresh._run([str(tmp_path / "missing")], tmp_path) is None


@pytest.mark.parametrize("name", ["", "owner", "-x/name", "owner/name extra", "owner/na;me", "a/b/c", "owner/name\n"])
def test_only_a_plain_repository_name_reaches_the_collector(tmp_path: Path, name: str) -> None:
    with pytest.raises(CensusConfigError):
        CensusRefresher(tmp_path, name)


def test_the_repository_comes_from_the_flag_then_origin_then_the_workflow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo, _bare = makeFixture(tmp_path)  # its origin is a local path, which names no repository
    monkeypatch.delenv("GITHUB_REPOSITORY", raising=False)
    with pytest.raises(CensusConfigError, match="OWNER/NAME"):
        repositoryFor(repo, None)
    monkeypatch.setenv("GITHUB_REPOSITORY", "from/workflow")
    assert repositoryFor(repo, None) == "from/workflow"
    git(repo, "remote", "set-url", "origin", "https://github.com/from/origin.git")
    assert repositoryFor(repo, None) == "from/origin" and repositoryFor(repo, "from/flag") == "from/flag"


# --- the run ------------------------------------------------------------------


def runnerOn(repo: Path, store: Any, clock: Clock, sensors: list[Any], refresher: CensusRefresher | None, **overrides: Any):
    runner = makeRunner(repo, store, sensors, clock=clock, censusRefresher=refresher, **overrides)
    runner.config.controller_factory = lambda: StewardController(sensors=tuple(sensors), clock=clock)
    return runner


def built(tmp_path: Path, clock: Clock, subjects: list[str], *, takes: float = 0, refresh: bool = True):
    """A run whose builders all delivered. Everything after this is verification."""

    repo, refresher, collector, _policy = refresherOn(tmp_path, clock)
    pinMaxInFlight(repo, max(1, len(subjects)), perRun=max(1, len(subjects)))
    commitAll(repo, "policy")
    git(repo, "push", "-q", "origin", "main", "main:refs/heads/dev/integration", "--force")
    probe = CensusSensor(clock)
    sensors = [StubSensor(HYGIENE, "repository_hygiene", subjects), probe]
    store = fileStore(tmp_path)
    place(repo, PULLS, pulls(formatTime(clock())))
    place(repo, ISSUES, issues(formatTime(clock())))
    runner = runnerOn(repo, store, clock, sensors, refresher if refresh else None)
    view = runner.start("full")
    assert actionTypes(view) == ["agent.build"] * len(subjects), view.to_dict()
    for number, action in enumerate(view.actions):
        diff, proof = writeBuildArtifacts(repo, f"c{number}")
        runner.record(view.runId, action["stepId"], {**BUILD, "diffPath": str(diff), "proofPath": str(proof)})
    probe.takes = takes
    return repo, store, sensors, probe, refresher if refresh else None, collector, view.runId


def test_a_resumed_run_collects_an_expired_census_before_it_verifies(tmp_path: Path, clock: Clock) -> None:
    repo, store, sensors, probe, refresher, collector, runId = built(tmp_path, clock, ["one"])
    assert collector.calls == []
    clock.advance(hours=2)
    view = runnerOn(repo, store, clock, sensors, refresher).resume(runId)
    assert actionTypes(view) == ["agent.verify"], view.to_dict()
    assert collector.calls == ["pull-requests"] and set(probe.ages) == {"complete"}
    (entry,) = view.to_dict()["censusRefreshes"]
    assert entry["census"] == "pull-requests" and entry["was"] == "stale" and entry["state"] == "refreshed"


def test_without_the_flag_the_run_stays_offline_and_defers_on_a_stale_census(tmp_path: Path, clock: Clock) -> None:
    repo, store, sensors, probe, _none, collector, runId = built(tmp_path, clock, ["one"], refresh=False)
    clock.advance(hours=2)
    view = runnerOn(repo, store, clock, sensors, None).resume(runId)
    assert collector.calls == [] and "agent.verify" not in actionTypes(view)
    assert view.summary["verify"]["results"][0]["result"] == "deferred" and view.status == "blocked"
    assert "censusRefreshes" not in view.to_dict()


@pytest.mark.parametrize("mode", ["incomplete", "crash", "hang"])
def test_a_failed_collection_defers_the_verification_and_never_judges_on_the_old_census(
    tmp_path: Path, clock: Clock, mode: str,
) -> None:
    repo, store, sensors, _probe, refresher, collector, runId = built(tmp_path, clock, ["one", "two"])
    clock.advance(hours=2)
    collector.mode = mode
    view = runnerOn(repo, store, clock, sensors, refresher).resume(runId)
    assert [r["result"] for r in view.summary["verify"]["results"]] == ["deferred", "deferred"], view.to_dict()
    assert "agent.verify" not in actionTypes(view) and view.status == "blocked"
    assert collector.calls == ["pull-requests"], "one failed attempt is not repeated before every item"
    assert all(item["state"] == "building" and item["verification"] is None for item in store.load()[0]["work"].values())


@pytest.mark.parametrize("mode", ["incomplete", "crash", "hang"])
def test_a_failed_early_collection_does_not_stop_work_the_old_census_still_covers(
    tmp_path: Path, clock: Clock, mode: str,
) -> None:
    repo, store, sensors, probe, refresher, collector, runId = built(tmp_path, clock, ["one", "two"])
    held = (repo / PULLS.path).read_bytes()
    clock.advance(minutes=46)
    collector.mode = mode
    view = runnerOn(repo, store, clock, sensors, refresher).resume(runId)
    assert actionTypes(view) == ["agent.verify"] * 2 and view.status == "awaiting-action", view.to_dict()
    assert collector.calls == ["pull-requests"] and set(probe.ages) == {"complete"}
    assert (repo / PULLS.path).read_bytes() == held


def test_a_queue_of_verifications_never_outlives_its_census(tmp_path: Path, clock: Clock) -> None:
    subjects = ["one", "two", "three"]
    # Every scan takes twelve minutes, so the queue takes longer than the hour a census is valid, even though the items
    # share the scans that a new census does not invalidate.
    repo, store, sensors, probe, refresher, collector, runId = built(tmp_path, clock, subjects, takes=12)
    started = clock()
    view = runnerOn(repo, store, clock, sensors, refresher, lease_ttl_seconds=7200).resume(runId)
    assert clock() - started > timedelta(minutes=45), "the queue is long enough to need a second census"
    assert actionTypes(view) == ["agent.verify"] * 3, view.to_dict()
    assert set(probe.ages) == {"complete"} and "pull-requests" in collector.calls


def test_a_scan_taken_on_a_census_that_has_expired_is_not_reused_by_a_later_phase(tmp_path: Path, clock: Clock) -> None:
    repo, _refresher, _collector, _policy = refresherOn(tmp_path, clock)
    place(repo, PULLS, pulls(formatTime(clock())))
    probe = CensusSensor(clock)
    runner = runnerOn(repo, fileStore(tmp_path), clock, [StubSensor(HYGIENE, "repository_hygiene", ["one"]), probe], None)
    original = runner._phaseTriage

    def slowTriage(runId: str) -> bool:
        done = original(runId)
        clock.advance(minutes=61)
        return done

    runner._handlers["triage"] = slowTriage
    runner.config.lease_ttl_seconds = 7200
    view = runner.start("full")
    assert view.status == "blocked" and actionTypes(view) == [], view.to_dict()
    assert view.summary["class_b"]["coverageUnknown"] == ["pr-maintenance-probe"]


def test_a_quiet_run_does_not_report_an_expired_observation_as_the_re_observation(tmp_path: Path, clock: Clock) -> None:
    repo, _refresher, _collector, _policy = refresherOn(tmp_path, clock)
    place(repo, PULLS, pulls(formatTime(clock())))
    probe = CensusSensor(clock)
    runner = runnerOn(repo, fileStore(tmp_path), clock, [probe], None, lease_ttl_seconds=7200)
    original = runner._phaseVerify

    def slowVerify(runId: str) -> bool:
        done = original(runId)
        clock.advance(minutes=61)
        return done

    runner._handlers["verify"] = slowVerify
    view = runner.start("full")
    assert "reused" not in view.summary["reobserve"]
    assert view.summary["reobserve"]["coverageUnknown"] == ["pr-maintenance-probe"] and view.status == "blocked"


# --- the end of a run ---------------------------------------------------------------


UNSEEN = {"kind": "coverage_unknown", "subject": "pr-maintenance-probe"}


def unseen(desk: dict[str, Any]) -> bool:
    return any(UNSEEN.items() <= item.items() for item in desk["operations"])


def quietRun(tmp_path: Path, clock: Clock, *, refresh: bool, after: str, wait: int, before: Any = None) -> tuple[Any, Any, Collector]:
    """A run with nothing to do that loses ``wait`` minutes right after the ``after`` phase."""

    repo, refresher, collector, _policy = refresherOn(tmp_path, clock)
    place(repo, PULLS, pulls(formatTime(clock())))
    place(repo, ISSUES, issues(formatTime(clock())))
    store, probe = fileStore(tmp_path), CensusSensor(clock)
    runner = runnerOn(repo, store, clock, [probe], refresher if refresh else None, lease_ttl_seconds=7200)
    original = runner._handlers[after]

    def slow(runId: str) -> bool:
        done = original(runId)
        clock.advance(minutes=wait)
        if before is not None:
            before(collector)
        return done

    runner._handlers[after] = slow
    return runner.start("full"), store, collector


@pytest.mark.parametrize("after", ["reobserve", "retro"])
@pytest.mark.parametrize("mode", ["offline", "incomplete", "crash", "hang"])
def test_a_census_that_expires_after_the_re_observation_blocks_the_run(
    tmp_path: Path, clock: Clock, after: str, mode: str,
) -> None:
    view, store, collector = quietRun(
        tmp_path, clock, refresh=mode != "offline", after=after, wait=65, before=lambda collector: setattr(collector, "mode", mode))
    assert view.summary["reobserve"]["coverageUnknown"] == [], "the census was still good at that point"
    assert view.status == "blocked" and view.exitCode == 3, view.to_dict()
    assert "pr-maintenance-probe" in view.nextAction and view.coverageUnknown == ["pr-maintenance-probe"]
    assert unseen(view.desk) and not view.desk["quiet"]
    assert view.summary["report"]["coverageUnknown"] == ["pr-maintenance-probe"]


@pytest.mark.parametrize("wait,mode", [(65, "complete"), (46, "incomplete"), (46, "crash")])
def test_a_run_that_can_still_see_everything_at_the_end_completes(tmp_path: Path, clock: Clock, wait: int, mode: str) -> None:
    view, _store, collector = quietRun(
        tmp_path, clock, refresh=True, after="retro", wait=wait, before=lambda collector: setattr(collector, "mode", mode))
    assert view.status == "completed" and view.coverageUnknown == [] and not unseen(view.desk), view.to_dict()
    assert "pull-requests" in collector.calls


def test_a_blind_re_observation_still_blocks_the_run_when_the_report_can_see_again(tmp_path: Path, clock: Clock) -> None:
    """The re-observation claimed nothing resolved, so a later complete scan does not finish its work."""

    def fail(collector: Collector) -> None:
        collector.mode = "crash"

    repo, refresher, collector, _policy = refresherOn(tmp_path, clock)
    place(repo, PULLS, pulls(formatTime(clock())))
    place(repo, ISSUES, issues(formatTime(clock())))
    probe = CensusSensor(clock)
    runner = runnerOn(repo, fileStore(tmp_path), clock, [probe], refresher, lease_ttl_seconds=7200)
    verify, reobserve = runner._phaseVerify, runner._phaseReobserve

    def slowVerify(runId: str) -> bool:
        done = verify(runId)
        clock.advance(minutes=65)
        fail(collector)
        return done

    def slowReobserve(runId: str) -> bool:
        done = reobserve(runId)
        clock.advance(minutes=6)
        collector.mode = "complete"
        return done

    runner._handlers.update(verify=slowVerify, reobserve=slowReobserve)
    view = runner.start("full")
    assert view.summary["reobserve"]["coverageUnknown"] == ["pr-maintenance-probe"] and probe.ages[-1] == "complete"
    assert view.status == "blocked" and view.coverageUnknown == ["pr-maintenance-probe"], view.to_dict()
    assert unseen(view.desk) and not view.desk["quiet"]


def integrated(tmp_path: Path, clock: Clock, *, wait: int):
    """A run at ``done`` whose last action, the lead's merge, was recorded ``wait`` minutes after the censuses."""

    repo, store, sensors, probe, refresher, collector, runId = built(tmp_path, clock, ["one"])
    runner = runnerOn(repo, store, clock, sensors, None, lease_ttl_seconds=14400)
    view = runner.resume(runId)
    assert actionTypes(view) == ["agent.verify"], view.to_dict()
    runner.record(runId, view.actions[0]["stepId"], VERIFY)
    view = runner.resume(runId)
    assert actionTypes(view) == ["lead.integrate"] and view.phase == "done", view.to_dict()
    assert view.coverageUnknown == [] and not unseen(view.desk)
    clock.advance(minutes=wait)
    runner.record(runId, view.actions[0]["stepId"], {"decision": "integrate", "by": "lead", "mergedSha": "a" * 40})
    probe.ages.clear()
    return repo, store, sensors, probe, refresher, collector, runId


def test_the_final_desk_of_a_long_merge_is_built_on_a_fresh_census(tmp_path: Path, clock: Clock) -> None:
    repo, store, sensors, probe, refresher, collector, runId = integrated(tmp_path, clock, wait=65)
    view = runnerOn(repo, store, clock, sensors, refresher).resume(runId)
    assert collector.calls == ["pull-requests"] and probe.ages == ["complete"]
    assert view.status == "completed" and not unseen(view.desk) and view.coverageUnknown == [], view.to_dict()
    assert [(row["phase"], row["state"]) for row in view.censusRefreshes] == [("done", "refreshed")]


@pytest.mark.parametrize("mode", ["offline", "incomplete", "crash"])
def test_a_run_does_not_finish_on_an_expired_census_and_can_finish_later(tmp_path: Path, clock: Clock, mode: str) -> None:
    repo, store, sensors, probe, refresher, collector, runId = integrated(tmp_path, clock, wait=65)
    collector.mode = mode
    view = runnerOn(repo, store, clock, sensors, None if mode == "offline" else refresher).resume(runId)
    assert view.status == "awaiting-action" and view.actions == [], view.to_dict()
    assert view.coverageUnknown == ["pr-maintenance-probe"] and unseen(view.desk) and not view.desk["quiet"]
    assert "pr-maintenance-probe" in view.nextAction and f"--resume {runId}" in view.nextAction
    assert fullrun.RUNLEASE not in store.load()[0]["leases"], "a run no driver can act on does not hold the lease"

    collector.mode = "complete"
    clock.advance(minutes=6)
    view = runnerOn(repo, store, clock, sensors, refresher).resume(runId)
    assert view.status == "completed" and not unseen(view.desk) and view.coverageUnknown == [], view.to_dict()
    assert probe.ages[-1] == "complete"


def test_waiting_for_the_lead_costs_no_scan_and_no_collection(tmp_path: Path, clock: Clock) -> None:
    repo, store, sensors, probe, refresher, collector, runId = built(tmp_path, clock, ["one"])
    runner = runnerOn(repo, store, clock, sensors, None, lease_ttl_seconds=14400)
    runner.record(runId, runner.resume(runId).actions[0]["stepId"], VERIFY)
    assert actionTypes(runner.resume(runId)) == ["lead.integrate"]
    clock.advance(minutes=65)
    probe.ages.clear()
    view = runnerOn(repo, store, clock, sensors, refresher).resume(runId)
    assert actionTypes(view) == ["lead.integrate"] and collector.calls == [] and probe.ages == []


def test_each_attempt_renews_the_lease_and_the_record_stays_bounded(tmp_path: Path, clock: Clock) -> None:
    repo, store, sensors, _probe, refresher, _collector, runId = built(tmp_path, clock, ["one"])
    runner = runnerOn(repo, store, clock, sensors, refresher)
    for _ in range(fullrun.MAXCENSUSREFRESHES + 5):
        clock.advance(minutes=50)
        runner._refreshCensuses(runId, "verify", holdsLease=False)
    document = store.load()[0]
    assert len(document["runs"][runId]["censusRefreshes"]) == fullrun.MAXCENSUSREFRESHES
    clock.advance(minutes=50)
    runner.resume(runId)
    assert store.load()[0]["leases"][fullrun.RUNLEASE]["holder"] == runId


# --- the command line ----------------------------------------------------------


def test_the_flag_configures_the_refresher_and_refuses_a_checkout_it_cannot_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    from tests.steward.test_fullrun_cli import runCli

    repo, _bare = makeFixture(tmp_path)
    monkeypatch.delenv("GITHUB_REPOSITORY", raising=False)
    seen: list[Any] = []

    def capture(self: Any, *_args: Any, **_kwargs: Any):
        seen.append(self.config.censusRefresher)
        raise fullrun.FullRunError("stop here")

    monkeypatch.setattr(fullrun.FullRunner, "start", capture)
    base = ["run", "--observe", "--ledger", "local"]
    assert runCli(monkeypatch, capsys, repo, *base)[0] == 2 and seen == [None]
    assert runCli(monkeypatch, capsys, repo, *base, "--refresh-census", "owner/name")[0] == 2
    assert seen[-1].repository == "owner/name"
    code, _out, err = runCli(monkeypatch, capsys, repo, *base, "--refresh-census")
    assert code == 2 and "--refresh-census OWNER/NAME" in err and len(seen) == 2
