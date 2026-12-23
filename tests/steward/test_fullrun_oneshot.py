"""ADR-0001: `gaia steward full run --oneshot` binds a run to a campaign and grants nothing."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

import gaia_cli.steward.fullrun as fullrun
from gaia_cli.steward.fullrun import FullRunError, OneShotRefused

from tests.steward.test_fullrun import REPO_ROOT, commitAll, fileStore, git, makeFixture, makeRunner
from tests.steward.test_fullrun_cli import runCli, useSensors
from tests.steward.test_steward_drive import drive

RUN = "oneshot-0123456789ab"
BRANCH = "dev/steward-oneshot-77"
MERGEPOLICY = ".github/merge-authorization.json"


@pytest.fixture(autouse=True)
def noStewardEnv(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("GAIA_STEWARD_INTEGRATION_BRANCH", "GAIA_STEWARD_ROSTER_DECISION", "GAIA_STEWARD_DISPATCH_CAP_DECISION"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def campaign(tmp_path: Path) -> tuple[Path, Any]:
    repo, _ = makeFixture(tmp_path)
    (repo / ".github").mkdir()
    shutil.copyfile(REPO_ROOT / MERGEPOLICY, repo / MERGEPOLICY)
    commitAll(repo, "merge policy")
    for branch in (BRANCH, f"{BRANCH}-ci"):
        git(repo, "push", "-q", "origin", f"main:refs/heads/{branch}")
    return repo, fileStore(tmp_path)


def runner(campaign: tuple[Path, Any], **overrides: Any) -> Any:
    repo, store = campaign
    return makeRunner(repo, store, [], **{"integration_branch": BRANCH, "oneshot": RUN, "trigger": "manual", **overrides})


def editPolicy(campaign: tuple[Path, Any], edit) -> None:
    path = campaign[0] / MERGEPOLICY
    data = json.loads(path.read_text(encoding="utf-8"))
    edit(data["oneShot"])
    path.write_text(json.dumps(data), encoding="utf-8")


def test_a_one_shot_run_records_its_campaign_and_points_at_the_landing_gate(campaign) -> None:
    view = runner(campaign).start("full")
    assert view.status == "completed"
    expected = {"runId": RUN, "grantIssue": 77, "profile": "steward-maintenance@1"}
    assert view.oneShot == expected and view.to_dict()["oneShot"] == expected
    stored = campaign[1].load()[0]["runs"][view.runId]
    assert stored["oneShot"] == expected and stored["options"]["afk"] is True
    assert "gaia dev oneshot land <PR>" in view.nextAction and "grants no merge authority" in view.nextAction
    assert "reviewed independently" in view.nextAction and "#77" in view.nextAction
    assert runner(campaign).status().to_dict()["recentRuns"][0]["oneShot"] == expected
    assert runner(campaign, integration_branch=f"{BRANCH}-ci").start("verify").oneShot == expected


def test_an_ordinary_run_is_unchanged(campaign) -> None:
    view = runner(campaign, oneshot=None).start("full")
    assert "oneShot" not in view.to_dict() and view.nextAction == "nothing further for this run"
    assert "oneShot" not in campaign[1].load()[0]["runs"][view.runId]
    assert "oneShot" not in runner(campaign).status().to_dict()["recentRuns"][0]


@pytest.mark.parametrize("branch", [
    None, "main", "dev/steward-integration", "dev/steward-oneshot", "dev/steward-oneshot-", "dev/steward-oneshot-x",
    "dev/steward-oneshot-077", "dev/steward-oneshot-77/ci", "dev/steward-oneshot-77-", "dev/oneshot-77",
    "x/dev/steward-oneshot-77", "dev/steward-oneshot-77\n",
])
def test_acting_modes_need_the_grants_own_branch(campaign, branch) -> None:
    for mode in ("full", "verify"):
        with pytest.raises(OneShotRefused, match="dev/steward-oneshot-<grant issue>"):
            runner(campaign, integration_branch=branch).start(mode)
    assert campaign[1].load()[0]["runs"] == {}, "a refused start leaves no run behind"
    view = runner(campaign, integration_branch=branch).start("observe")  # reads only, names no grant issue
    assert view.oneShot["grantIssue"] is None and "land" not in view.nextAction


@pytest.mark.parametrize("edit,reason", [
    (lambda o: o.update(enabled=False), "switched off"), (lambda o: o.update(enabled="yes"), "switched off"),
    (lambda o: o["profiles"].pop("steward-maintenance"), "no one-shot profile"),
    (lambda o: o["profiles"]["steward-maintenance"].update(version=2), "no one-shot profile"),
    (lambda o: o.pop("profiles"), "cannot read"), (lambda o: o.update(profiles=[]), "cannot read"),
])
def test_the_checkout_policy_must_open_the_route(campaign, edit, reason) -> None:
    editPolicy(campaign, edit)
    with pytest.raises(OneShotRefused, match=reason):
        runner(campaign).start("full")
    (campaign[0] / MERGEPOLICY).unlink()
    with pytest.raises(OneShotRefused, match="cannot read"):
        runner(campaign).start("observe")


@pytest.mark.parametrize("value", ["", "x", "oneshot-", "oneshot-0123456789AB", "oneshot-0123456789abc", RUN + "\n"])
def test_run_id_must_be_a_one_shot_run_id(campaign, value) -> None:
    with pytest.raises(OneShotRefused, match="one-shot run id"):
        runner(campaign, oneshot=value)


def openRun(campaign, monkeypatch, **overrides: Any) -> str:
    """A run that stops before its first phase, as a crash would leave it."""

    monkeypatch.setattr(fullrun, "_checkpoint", lambda name: (_ for _ in ()).throw(KeyboardInterrupt(name)))
    with pytest.raises(KeyboardInterrupt):
        runner(campaign, **overrides).start("full")
    monkeypatch.setattr(fullrun, "_checkpoint", lambda name: None)
    return next(iter(campaign[1].load()[0]["runs"]))


def test_resume_keeps_the_campaign_and_refuses_another(campaign, monkeypatch) -> None:
    runId = openRun(campaign, monkeypatch)
    with pytest.raises(FullRunError, match="refusing to resume"):
        runner(campaign, oneshot="oneshot-ffffffffffff").resume(runId)
    editPolicy(campaign, lambda o: o.update(enabled=False))  # the kill switch reaches a run already open
    with pytest.raises(OneShotRefused, match="switched off"):
        runner(campaign, oneshot=None).resume(runId)
    editPolicy(campaign, lambda o: o.update(enabled=True))
    view = runner(campaign, oneshot=None).resume(runId)  # the recorded campaign applies without the flag
    assert view.status == "completed" and view.oneShot["runId"] == RUN and "oneshot land" in view.nextAction


def test_an_ordinary_run_cannot_become_one_shot_on_resume(campaign, monkeypatch) -> None:
    runId = openRun(campaign, monkeypatch, oneshot=None)
    with pytest.raises(OneShotRefused, match="started with --oneshot None"):
        runner(campaign).resume(runId)
    assert runner(campaign, oneshot=None).resume(runId).oneShot is None


def test_cli_flag_reaches_the_runner(campaign, monkeypatch, capsys) -> None:
    repo, _ = campaign
    useSensors(monkeypatch, [])
    code, out, _err = runCli(monkeypatch, capsys, repo, "run", "--ledger", "local", "--json", "--oneshot", RUN,
                             "--integration-branch", BRANCH)
    assert code == 0 and json.loads(out)["oneShot"]["grantIssue"] == 77
    code, out, _err = runCli(monkeypatch, capsys, repo, "run", "--ledger", "local", "--oneshot", RUN,
                             "--integration-branch", BRANCH)
    assert code == 0 and f"One-shot             {RUN}  (steward-maintenance@1, grant issue #77)" in out
    code, _out, err = runCli(monkeypatch, capsys, repo, "run", "--ledger", "local", "--oneshot", RUN)
    assert code == 2 and "dev/steward-oneshot-<grant issue>" in err


def test_the_runner_has_no_landing_code() -> None:
    source = Path(fullrun.__file__).read_text(encoding="utf-8")
    assert "landPullRequest" not in source and "ghRun" not in source and "/merge\"" not in source


def test_the_driver_passes_the_campaign_through(tmp_path, monkeypatch) -> None:
    seen: list[Any] = []
    monkeypatch.setattr(drive.Driver, "drive", lambda self: seen.append(self) or 0)
    assert drive.main(["--root", str(tmp_path), "--oneshot", RUN, "--integration-branch", BRANCH]) == 0
    assert drive.main(["--root", str(tmp_path), "--integration-branch", BRANCH]) == 0
    withCampaign, without = seen
    for tail in (withCampaign.runTail(), withCampaign.runTail("run-1")):
        assert tail[tail.index("--oneshot") + 1] == RUN
    assert "--oneshot" not in without.runTail()
