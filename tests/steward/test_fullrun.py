"""Unit coverage for the Steward Full runner (`gaia_cli.steward.fullrun`).

Every test builds a real fixture repository with a local bare remote in
``tmp_path``; nothing here can reach a real origin or the real ``steward/*``
refs. Sensors are stubs or the real mirror sensors, so a test controls exactly
what the runner observes.
"""

from __future__ import annotations

import copy
import json
import re
import shutil
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Iterable, Sequence

import pytest

import gaia_cli.steward.fullrun as fullrun
from gaia_cli.steward.controller import StewardController
from gaia_cli.steward.fullrun import (
    BUILDERMODELS,
    MODEPHASES,
    VERIFIERMODELS,
    CampaignAuthorizationError,
    FullRunConfig,
    FullRunError,
    FullRunner,
    RecordRefused,
    UnknownRun,
    validateAgent,
)
from gaia_cli.steward.ledger import FileLedgerStore
from gaia_cli.steward.models import Observation, Subject
from gaia_cli.steward.policy import POLICY_RELATIVE_PATH
from gaia_cli.steward.primitives import SensorUnavailable

REPO_ROOT = Path(__file__).resolve().parents[2]
INTEGRATION = "dev/integration"
CAMPAIGN_BRANCH = "dev/steward-integration"
CAMPAIGN_CLOCK = "2026-11-22T18:00:00+00:00"
HYDROGEN_ROSTER_DECISION = "steward-agy-hydrogen-roster-2026-11-22"
CONTINUATION_BRANCH = "dev/steward-continuation-2026-11-23"
CONTINUATION_CLOCK = "2026-11-23T12:00:00+00:00"
HYDROGEN_ROSTER_2026_11_23 = "steward-agy-hydrogen-roster-2026-11-23"
CAP_10_DECISION = "steward-class-b-cap-10-campaign-2026-11-23"


@pytest.fixture(autouse=True)
def noRosterEnv(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GAIA_STEWARD_ROSTER_DECISION", raising=False)
    monkeypatch.delenv("GAIA_STEWARD_DISPATCH_CAP_DECISION", raising=False)


def writeRosterDecision(
    repo: Path,
    decisionId: str = HYDROGEN_ROSTER_DECISION,
    *,
    status: str = "decided",
    resolution: str | None = "approved",
) -> Path:
    directory = repo / "founder" / "steward" / "decisions"
    directory.mkdir(parents=True, exist_ok=True)
    record: dict[str, Any] = {
        "schemaVersion": "steward-decision-v1",
        "id": decisionId,
        "status": status,
        "decision": "Authorize AGY Termux Hydrogen campaign roster.",
        "whyItMatters": "Campaign opt-in only.",
        "evidence": ["Founder campaign authorization 2026-11-22."],
        "recommended": "Opt in via --roster-decision.",
        "alternative": "Stay on global defaults.",
        "unblocks": "AGY Termux Hydrogen execution.",
        "links": ["src/gaia_cli/steward/fullrun.py"],
    }
    if resolution is not None:
        record["resolution"] = resolution
    path = directory / f"{decisionId}.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    return path


# --- fixtures and helpers (shared with the scenario and CLI test modules) -----


def git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=True)
    return result.stdout.strip()


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def commitAll(root: Path, message: str = "update") -> None:
    git(root, "add", "-A")
    git(root, "commit", "-q", "--allow-empty", "-m", message)


def initRepo(root: Path, *, mirrorDrift: bool) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "fixture@example.invalid")
    git(root, "config", "user.name", "Fixture")
    git(root, "config", "commit.gpgsign", "false")
    policy = root / POLICY_RELATIVE_PATH
    policy.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(REPO_ROOT / POLICY_RELATIVE_PATH, policy)
    script = root / "scripts/sync_agent_skill_mirror.py"
    script.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(REPO_ROOT / "scripts/sync_agent_skill_mirror.py", script)
    write(root / ".gitignore", ".gaia/\n")
    write(root / ".agents/skills/x/SKILL.md", "# x canonical\n")
    write(root / ".claude/skills/x/SKILL.md", "# x stale\n" if mirrorDrift else "# x canonical\n")
    write(root / "src/app.py", "VALUE = 1\n")
    commitAll(root, "fixture base")
    return root


def makeFixture(tmp_path: Path, *, mirrorDrift: bool = False) -> tuple[Path, Path]:
    """(repo, bare remote). The checkout sits on `main`; `dev/integration` mirrors it."""

    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], check=True)
    repo = initRepo(tmp_path / "repo", mirrorDrift=mirrorDrift)
    git(repo, "remote", "add", "origin", str(bare))
    git(repo, "push", "-q", "origin", "main")
    git(repo, "remote", "set-head", "origin", "main")
    git(repo, "push", "-q", "origin", f"main:refs/heads/{INTEGRATION}")
    return repo, bare


def cloneOf(bare: Path, destination: Path) -> Path:
    subprocess.run(["git", "clone", "-q", str(bare), str(destination)], check=True)
    git(destination, "config", "user.email", "fixture@example.invalid")
    git(destination, "config", "user.name", "Fixture")
    git(destination, "config", "commit.gpgsign", "false")
    return destination


class StubSensor:
    """A sensor whose findings a test controls. `subjects` may be mutated."""

    resolution_scope = "exhaustive"
    _telemetry_attrs = frozenset({"scans"})

    def __init__(self, sensorId: str, kind: str, subjects: Iterable[str] = (), *,
                 routines: Sequence[int] = (), raises: BaseException | None = None,
                 extra: dict[str, Any] | None = None) -> None:
        self.id = sensorId
        self.kind = kind
        self.subjects = list(subjects)
        self.routine_ids = tuple(routines)
        self.raises = raises
        self.extra = extra or {}
        self.healed: list[str] = []
        self.scans = 0

    def heal(self, subject: str) -> None:
        """The condition is fixed: stop reporting drift and report it healthy."""

        if subject in self.subjects:
            self.subjects.remove(subject)
        self.healed.append(subject)

    def scan(self, repo_root: Path, observed_at: str) -> list[Observation]:
        self.scans += 1
        if self.raises is not None:
            raise self.raises
        healthy = [
            Observation(
                kind=self.kind, subject=Subject("fixture", subject), observed_at=observed_at,
                source=self.id, status="healthy", current_state={"clean": True},
                observed_state={"finding": subject}, confidence=1.0,
            )
            for subject in self.healed
        ]
        return healthy + [
            Observation(
                kind=self.kind, subject=Subject("fixture", subject), observed_at=observed_at,
                source=self.id, status="drift", current_state={"clean": False},
                observed_state={"finding": subject, **self.extra}, confidence=1.0,
            )
            for subject in self.subjects
        ]


class Clock:
    def __init__(self, start: str = "2026-10-20T00:00:00+00:00") -> None:
        self.value = datetime.fromisoformat(start)

    def __call__(self) -> datetime:
        return self.value

    def advance(self, **kwargs: float) -> None:
        self.value += timedelta(**kwargs)


def makeRunner(repo: Path, store: Any, sensors: Sequence[Any], **overrides: Any) -> FullRunner:
    options: dict[str, Any] = dict(
        repo_root=repo, store=store, integration_branch=INTEGRATION, push=True,
        trigger="scheduled", agents=True, holder="test",
    )
    options.update(overrides)
    config = FullRunConfig(**options)
    config.controller_factory = lambda: StewardController(sensors=tuple(sensors))
    return FullRunner(config)


def makeCampaignFixture(tmp_path: Path, *, mirrorDrift: bool = False) -> tuple[Path, Path]:
    repo, bare = makeFixture(tmp_path, mirrorDrift=mirrorDrift)
    git(repo, "push", "-q", "origin", f"main:refs/heads/{CAMPAIGN_BRANCH}")
    return repo, bare


def makeCampaignRunner(repo: Path, store: Any, sensors: Sequence[Any], **overrides: Any) -> FullRunner:
    options: dict[str, Any] = dict(
        integration_branch=CAMPAIGN_BRANCH,
        trigger="manual",
        clock=Clock(CAMPAIGN_CLOCK),
        roster_decision=HYDROGEN_ROSTER_DECISION,
    )
    options.update(overrides)
    return makeRunner(repo, store, sensors, **options)


def makeContinuationFixture(tmp_path: Path, *, mirrorDrift: bool = False) -> tuple[Path, Path]:
    repo, bare = makeFixture(tmp_path, mirrorDrift=mirrorDrift)
    git(repo, "push", "-q", "origin", f"main:refs/heads/{CONTINUATION_BRANCH}")
    return repo, bare


def makeContinuationRunner(repo: Path, store: Any, sensors: Sequence[Any], **overrides: Any) -> FullRunner:
    options: dict[str, Any] = dict(
        integration_branch=CONTINUATION_BRANCH,
        trigger="manual",
        clock=Clock(CONTINUATION_CLOCK),
        roster_decision=HYDROGEN_ROSTER_2026_11_23,
        dispatch_cap_decision=CAP_10_DECISION,
    )
    options.update(overrides)
    return makeRunner(repo, store, sensors, **options)


def fileStore(tmp_path: Path) -> FileLedgerStore:
    return FileLedgerStore(tmp_path / "ledger" / "ledger.json")


def bareBranches(bare: Path) -> list[str]:
    out = git(bare, "for-each-ref", "--format=%(refname:short)", "refs/heads")
    return sorted(line for line in out.splitlines() if line)


def actionTypes(view: Any) -> list[str]:
    return [a["type"] for a in view.actions]


def writeBuildArtifacts(repo: Path, name: str = "c1", *, proofExit: int = 0) -> tuple[Path, Path]:
    """A real diff inside the repository-hygiene envelope plus a full proof transcript."""

    diff = repo / ".gaia" / "inputs" / f"{name}.diff"
    proof = repo / ".gaia" / "inputs" / f"{name}.proof.json"
    diff.parent.mkdir(parents=True, exist_ok=True)
    diff.write_text(
        "diff --git a/scripts/fix.py b/scripts/fix.py\n"
        "new file mode 100644\n--- /dev/null\n+++ b/scripts/fix.py\n@@ -0,0 +1 @@\n+print('fixed')\n",
        encoding="utf-8",
    )
    proof.write_text(json.dumps({
        "schemaVersion": "steward-proof-transcript-v1",
        "entries": [
            {"contractIndex": i, "command": f"check {i}", "exitCode": proofExit, "output": f"ok {i}"}
            for i in range(1, 5)
        ],
    }), encoding="utf-8")
    return diff, proof


BUILD = {"agentId": "builder-1", "model": "haiku", "effort": "high",
         "tokensIn": 1200, "tokensOut": 300, "costUsd": 0.01, "noChange": False,
         "summary": "added scripts/fix.py"}
VERIFY = {"agentId": "verifier-1", "model": "sonnet", "effort": "high",
          "verdict": "accept", "rationale": "diff resolves the finding; proof is genuine"}


def drive(runner: FullRunner, view: Any, repo: Path, *, builderId: str = "builder-1",
          verifierId: str = "verifier-1", integrate: str = "integrate", maxRounds: int = 12) -> Any:
    """A cooperative driver: perform every pending action, record it, resume until the run settles."""

    rounds = 0
    while view.actions and rounds < maxRounds:
        rounds += 1
        for action in list(view.actions):
            kind = action["type"]
            if kind == "agent.build":
                diff, proof = writeBuildArtifacts(repo, action["stepId"].replace(":", "_"))
                outcome = {**BUILD, "agentId": builderId, "diffPath": str(diff), "proofPath": str(proof)}
            elif kind == "agent.verify":
                outcome = {**VERIFY, "agentId": verifierId}
            elif kind == "forge.open_pr":
                outcome = {"pullRequest": {"number": 7, "url": "https://example.invalid/pr/7"}}
            elif kind == "lead.integrate":
                outcome = {"decision": integrate, "by": "lead", "mergedSha": "a" * 40}
            else:
                raise AssertionError(kind)
            runner.record(view.runId, action["stepId"], outcome)
        view = runner.resume(view.runId)
    return view


def editLedger(store: Any, change: Any) -> None:
    """Edit the ledger document directly, the way a crashed or concurrent writer could."""

    from gaia_cli.steward.ledger import update

    update(store, change)


def pinMaxInFlight(repo: Path, value: int, perRun: int = 1) -> None:
    """Set the lane's maxInFlight and maxDispatchesPerRun in the fixture's own policy copy.

    The shipped policy may move (it is 8 and 8 as of 2026-11-06), so this rewrites whatever
    values the fixture currently carries rather than assuming particular ones. Tests that
    exercise the single-slot cap pin 1; tests that exercise concurrency pin 2. `perRun`
    defaults to 1 (one build per run) so those tests keep their serial-run shape; pass a
    larger value (never above `value`) to exercise a parallel batch.
    """

    path = repo / POLICY_RELATIVE_PATH
    text = path.read_text(encoding="utf-8")
    updated, count = re.subn(r"maxInFlight: \d+", f"maxInFlight: {value}", text)
    assert count == 1, "the fixture policy must declare exactly one routing.lane.maxInFlight"
    updated, count = re.subn(r"maxDispatchesPerRun: \d+", f"maxDispatchesPerRun: {perRun}", updated)
    assert count == 1, "the fixture policy must declare exactly one routing.maxDispatchesPerRun"
    path.write_text(updated, encoding="utf-8")
    commitAll(repo, f"maxInFlight {value} maxDispatchesPerRun {perRun}")


# --- mode to phase mapping (contract section 6) --------------------------------


def test_mode_phase_table_matches_the_contract() -> None:
    assert MODEPHASES["full"] == (
        "recover", "reconcile", "observe", "triage", "class_a", "class_b",
        "verify", "reobserve", "retro", "report",
    )
    assert MODEPHASES["observe"] == ("recover", "reconcile", "observe", "report")
    assert MODEPHASES["triage"] == ("recover", "reconcile", "observe", "triage", "report")
    assert MODEPHASES["verify"] == ("recover", "verify", "reobserve", "report")
    assert MODEPHASES["retro"] == ("recover", "retro", "report")


@pytest.mark.parametrize("mode", sorted(MODEPHASES))
def test_each_mode_executes_exactly_its_phases_in_order(tmp_path: Path, mode: str) -> None:
    repo, _ = makeFixture(tmp_path)
    store = fileStore(tmp_path)
    runner = makeRunner(repo, store, [StubSensor("repository-hygiene", "repository_hygiene")])
    view = runner.start(mode)
    assert view.status == "completed", view.to_dict()
    doc, _version = store.load()
    run = doc["runs"][view.runId]
    done = [s["stepId"].split(":")[1] for s in run["steps"] if s["kind"] == "phase" and s["status"] == "done"]
    assert done == list(MODEPHASES[mode])
    assert run["phase"] == "done"


def test_unknown_mode_is_refused(tmp_path: Path) -> None:
    repo, _ = makeFixture(tmp_path)
    runner = makeRunner(repo, fileStore(tmp_path), [])
    with pytest.raises(fullrun.FullRunError):
        runner.start("everything")


# --- model and effort validation ------------------------------------------------


@pytest.mark.parametrize("effort", ["", "default", "inherit", "DEFAULT", "  "])
def test_effort_must_be_explicit(effort: str) -> None:
    with pytest.raises(RecordRefused, match="effort"):
        validateAgent({**BUILD, "effort": effort}, BUILDERMODELS, "builder")


def test_effort_missing_is_refused() -> None:
    outcome = {k: v for k, v in BUILD.items() if k != "effort"}
    with pytest.raises(RecordRefused, match="effort"):
        validateAgent(outcome, BUILDERMODELS, "builder")


@pytest.mark.parametrize("model", ["gpt-5", "opus", "", None])
def test_model_must_be_in_the_allowed_set(model: Any) -> None:
    with pytest.raises(RecordRefused, match="not permitted"):
        validateAgent({**BUILD, "model": model}, BUILDERMODELS, "builder")


def test_negative_cost_is_refused() -> None:
    with pytest.raises(RecordRefused, match="costUsd"):
        validateAgent({**BUILD, "costUsd": -1}, BUILDERMODELS, "builder")


def test_global_model_defaults_exclude_campaign_models() -> None:
    assert BUILDERMODELS == ("haiku", "sonnet", "copilot", "codex", "pi")
    assert VERIFIERMODELS == ("sonnet", "copilot", "codex", "pi")


def test_valid_agent_passes() -> None:
    validateAgent(BUILD, BUILDERMODELS, "builder")


@pytest.mark.parametrize("model", ["copilot", "codex", "pi"])
def test_other_agent_engines_are_accepted_as_builders(model: str) -> None:
    validateAgent({**BUILD, "model": model}, BUILDERMODELS, "builder")


@pytest.mark.parametrize("model", ["copilot", "codex", "pi"])
def test_other_agent_engines_are_accepted_as_verifiers(model: str) -> None:
    validateAgent({**VERIFY, "model": model}, VERIFIERMODELS, "verifier")


def test_haiku_is_not_a_verifier_family() -> None:
    with pytest.raises(RecordRefused, match="not permitted"):
        validateAgent({**VERIFY, "model": "haiku"}, VERIFIERMODELS, "verifier")


@pytest.mark.parametrize("model", ["opus", "gpt5", "gemini-4-hydrogen"])
def test_unlisted_families_are_refused_for_builders_and_verifiers(model: str) -> None:
    with pytest.raises(RecordRefused, match="not permitted"):
        validateAgent({**BUILD, "model": model}, BUILDERMODELS, "builder")
    with pytest.raises(RecordRefused, match="not permitted"):
        validateAgent({**VERIFY, "model": model}, VERIFIERMODELS, "verifier")


@pytest.mark.parametrize("bad", ["other", "../steward-agy-hydrogen-roster-2026-11-22", "", "  "])
def test_unknown_or_path_traversal_roster_decision_fails_closed(tmp_path: Path, bad: str) -> None:
    repo, _ = makeFixture(tmp_path)
    with pytest.raises(FullRunError, match="unknown or unauthorized campaign roster decision"):
        FullRunConfig(repo_root=repo, store=fileStore(tmp_path), roster_decision=bad)


def test_unknown_roster_decision_in_env_fails_closed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo, _ = makeFixture(tmp_path)
    monkeypatch.setenv("GAIA_STEWARD_ROSTER_DECISION", "../steward-agy-hydrogen-roster-2026-11-22")
    with pytest.raises(FullRunError, match="unknown or unauthorized campaign roster decision"):
        FullRunConfig(repo_root=repo, store=fileStore(tmp_path))


def test_default_run_refuses_gemini_4_hydrogen_for_builder_and_verifier(tmp_path: Path) -> None:
    repo, _ = makeFixture(tmp_path)
    store = fileStore(tmp_path)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])
    runner = makeRunner(repo, store, [sensor])
    view = runner.start("full")
    buildStep = view.actions[0]["stepId"]
    assert view.actions[0]["params"]["allowedModels"] == list(BUILDERMODELS)
    assert "rosterDecision" not in ledgerDoc(store)["runs"][view.runId]

    diff, proof = writeBuildArtifacts(repo)
    with pytest.raises(RecordRefused, match="not permitted"):
        runner.record(view.runId, buildStep, {**BUILD, "model": "gemini-4-hydrogen", "diffPath": str(diff), "proofPath": str(proof)})

    runner.record(view.runId, buildStep, {**BUILD, "diffPath": str(diff), "proofPath": str(proof)})
    verifying = runner.resume(view.runId)
    verifyStep = verifying.actions[0]["stepId"]
    assert verifying.actions[0]["params"]["allowedModels"] == list(VERIFIERMODELS)
    with pytest.raises(RecordRefused, match="not permitted"):
        runner.record(view.runId, verifyStep, {**VERIFY, "model": "gemini-4-hydrogen"})


@pytest.mark.parametrize(
    "recordOverrides",
    [
        None,
        {"status": "open", "resolution": None},
        {"status": "decided", "resolution": "rejected"},
        {"status": "decided", "resolution": None},
    ],
)
def test_missing_open_or_rejected_roster_decision_fails_closed_on_start_and_record(
    tmp_path: Path, recordOverrides: dict[str, Any] | None
) -> None:
    repo, _ = makeCampaignFixture(tmp_path)
    store = fileStore(tmp_path)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])
    if recordOverrides is not None:
        writeRosterDecision(repo, **recordOverrides)

    runner = makeCampaignRunner(repo, store, [sensor])
    with pytest.raises(FullRunError):
        runner.start("full")
    assert not store.path.exists()

    # Now start validly, then revoke/remove the decision file before record() and resume().
    decisionPath = writeRosterDecision(repo, status="decided", resolution="approved")
    liveRunner = makeCampaignRunner(repo, store, [sensor])
    view = liveRunner.start("full")
    buildStep = view.actions[0]["stepId"]

    if recordOverrides is None:
        decisionPath.unlink()
    else:
        writeRosterDecision(repo, **recordOverrides)

    with pytest.raises(RecordRefused):
        liveRunner.record(
            view.runId,
            buildStep,
            {**BUILD, "model": "gemini-4-hydrogen", "noChange": True, "summary": "nope"},
        )
    with pytest.raises(FullRunError):
        liveRunner.resume(view.runId)


def test_mismatched_roster_decision_against_recorded_run_fails_closed(tmp_path: Path) -> None:
    repo, _ = makeCampaignFixture(tmp_path)
    store = fileStore(tmp_path)
    writeRosterDecision(repo)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])

    runner = makeCampaignRunner(repo, store, [sensor])
    view = runner.start("full")
    buildStep = view.actions[0]["stepId"]

    # Simulate a run recorded with a different rosterDecision than the active runner config.
    def tamper(doc: dict[str, Any]) -> None:
        doc["runs"][view.runId]["rosterDecision"] = "different-decision"

    editLedger(store, tamper)

    with pytest.raises(FullRunError, match="conflicting"):
        runner.resume(view.runId)
    with pytest.raises(RecordRefused, match="conflicting"):
        runner.record(
            view.runId,
            buildStep,
            {**BUILD, "model": "gemini-4-hydrogen", "noChange": True, "summary": "nope"},
        )


def test_default_run_cannot_be_retroactively_widened_with_campaign_roster(tmp_path: Path) -> None:
    repo, _ = makeCampaignFixture(tmp_path)
    store = fileStore(tmp_path)
    writeRosterDecision(repo)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])

    defaultRunner = makeCampaignRunner(repo, store, [sensor], roster_decision=None)
    view = defaultRunner.start("full")
    buildStep = view.actions[0]["stepId"]
    assert "rosterDecision" not in ledgerDoc(store)["runs"][view.runId]

    widenedRunner = makeCampaignRunner(repo, store, [sensor])
    with pytest.raises(FullRunError, match="conflicting"):
        widenedRunner.resume(view.runId)
    with pytest.raises(RecordRefused, match="conflicting"):
        widenedRunner.record(
            view.runId,
            buildStep,
            {**BUILD, "model": "gemini-4-hydrogen", "noChange": True, "summary": "nope"},
        )


@pytest.mark.parametrize(
    "overrides",
    [
        {"integration_branch": "dev/integration"},
        {"integration_branch": None},
        {"trigger": "scheduled"},
        {"clock": Clock("2026-10-20T00:00:00+00:00")},
        {"clock": Clock("2026-11-25T00:00:00+00:00")},
    ],
)
def test_hydrogen_roster_decision_enforces_campaign_scope_on_start(
    tmp_path: Path, overrides: dict[str, Any]
) -> None:
    repo, _ = makeCampaignFixture(tmp_path)
    store = fileStore(tmp_path)
    writeRosterDecision(repo)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])

    runner = makeCampaignRunner(repo, store, [sensor], **overrides)
    with pytest.raises(FullRunError):
        runner.start("full")
    assert not store.path.exists()


@pytest.mark.parametrize(
    "field,badValue",
    [
        ("integrationBranch", "dev/integration"),
        ("integrationBranch", None),
        ("trigger", "scheduled"),
        ("startedAt", "2026-10-20T00:00:00Z"),
        ("startedAt", "2026-11-25T00:00:00Z"),
        ("startedAt", "not-a-timestamp"),
        ("startedAt", None),
    ],
)
def test_hydrogen_roster_decision_enforces_persisted_run_scope_on_resume_and_record(
    tmp_path: Path, field: str, badValue: Any
) -> None:
    repo, _ = makeCampaignFixture(tmp_path)
    store = fileStore(tmp_path)
    writeRosterDecision(repo)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])

    runner = makeCampaignRunner(repo, store, [sensor])
    view = runner.start("full")
    buildStep = view.actions[0]["stepId"]

    def tamper(doc: dict[str, Any]) -> None:
        doc["runs"][view.runId][field] = badValue

    editLedger(store, tamper)

    with pytest.raises(FullRunError):
        runner.resume(view.runId)
    with pytest.raises(RecordRefused):
        runner.record(
            view.runId,
            buildStep,
            {**BUILD, "model": "gemini-4-hydrogen", "noChange": True, "summary": "nope"},
        )


@pytest.mark.parametrize("bad", ["other", "../steward-class-b-cap-10-campaign-2026-11-23", "", "  "])
def test_unknown_or_path_traversal_dispatch_cap_decision_fails_closed(tmp_path: Path, bad: str) -> None:
    repo, _ = makeFixture(tmp_path)
    with pytest.raises(FullRunError, match="unknown or unauthorized campaign dispatch cap decision"):
        FullRunConfig(repo_root=repo, store=fileStore(tmp_path), dispatch_cap_decision=bad)


def test_unknown_dispatch_cap_decision_in_env_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo, _ = makeFixture(tmp_path)
    monkeypatch.setenv("GAIA_STEWARD_DISPATCH_CAP_DECISION", "../steward-class-b-cap-10-campaign-2026-11-23")
    with pytest.raises(FullRunError, match="unknown or unauthorized campaign dispatch cap decision"):
        FullRunConfig(repo_root=repo, store=fileStore(tmp_path))


def test_global_default_caps_remain_8_when_no_dispatch_cap_decision(tmp_path: Path) -> None:
    repo, _ = makeContinuationFixture(tmp_path)
    store = fileStore(tmp_path)
    writeRosterDecision(repo, HYDROGEN_ROSTER_2026_11_23)
    subjects = [f"leak-{i:02d}" for i in range(10)]
    sensor = StubSensor("repository-hygiene", "repository_hygiene", subjects)
    runner = makeContinuationRunner(repo, store, [sensor], dispatch_cap_decision=None)

    view = runner.start("full")
    assert actionTypes(view) == ["agent.build"] * 8
    assert "dispatchCapDecision" not in ledgerDoc(store)["runs"][view.runId]


@pytest.mark.parametrize(
    "recordOverrides",
    [
        None,
        {"status": "open", "resolution": None},
        {"status": "decided", "resolution": "rejected"},
        {"status": "decided", "resolution": None},
    ],
)
def test_missing_open_or_rejected_dispatch_cap_decision_fails_closed_on_start_and_record(
    tmp_path: Path, recordOverrides: dict[str, Any] | None
) -> None:
    repo, _ = makeContinuationFixture(tmp_path)
    store = fileStore(tmp_path)
    writeRosterDecision(repo, HYDROGEN_ROSTER_2026_11_23)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])
    if recordOverrides is not None:
        writeRosterDecision(repo, CAP_10_DECISION, **recordOverrides)

    runner = makeContinuationRunner(repo, store, [sensor])
    with pytest.raises(FullRunError):
        runner.start("full")
    assert not store.path.exists()

    decisionPath = writeRosterDecision(repo, CAP_10_DECISION, status="decided", resolution="approved")
    liveRunner = makeContinuationRunner(repo, store, [sensor])
    view = liveRunner.start("full")
    buildStep = view.actions[0]["stepId"]

    if recordOverrides is None:
        decisionPath.unlink()
    else:
        writeRosterDecision(repo, CAP_10_DECISION, **recordOverrides)

    with pytest.raises(RecordRefused):
        liveRunner.record(
            view.runId,
            buildStep,
            {**BUILD, "model": "gemini-4-hydrogen", "noChange": True, "summary": "nope"},
        )
    with pytest.raises(FullRunError):
        liveRunner.resume(view.runId)


def test_default_run_cannot_be_retroactively_widened_with_dispatch_cap_decision(tmp_path: Path) -> None:
    repo, _ = makeContinuationFixture(tmp_path)
    store = fileStore(tmp_path)
    writeRosterDecision(repo, HYDROGEN_ROSTER_2026_11_23)
    writeRosterDecision(repo, CAP_10_DECISION)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])

    defaultRunner = makeContinuationRunner(repo, store, [sensor], dispatch_cap_decision=None)
    view = defaultRunner.start("full")
    buildStep = view.actions[0]["stepId"]
    assert "dispatchCapDecision" not in ledgerDoc(store)["runs"][view.runId]

    widenedRunner = makeContinuationRunner(repo, store, [sensor])
    with pytest.raises(FullRunError, match="conflicting"):
        widenedRunner.resume(view.runId)
    with pytest.raises(RecordRefused, match="conflicting"):
        widenedRunner.record(
            view.runId,
            buildStep,
            {**BUILD, "model": "gemini-4-hydrogen", "noChange": True, "summary": "nope"},
        )


@pytest.mark.parametrize(
    "overrides",
    [
        {"integration_branch": "dev/integration"},
        {"integration_branch": CAMPAIGN_BRANCH},
        {"integration_branch": None},
        {"trigger": "scheduled"},
        {"clock": Clock("2026-11-22T23:59:59+00:00")},
        {"clock": Clock("2026-11-26T00:00:00+00:00")},
    ],
)
def test_dispatch_cap_decision_enforces_campaign_scope_on_start(
    tmp_path: Path, overrides: dict[str, Any]
) -> None:
    repo, _ = makeContinuationFixture(tmp_path)
    store = fileStore(tmp_path)
    writeRosterDecision(repo, HYDROGEN_ROSTER_2026_11_23)
    writeRosterDecision(repo, CAP_10_DECISION)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])

    runner = makeContinuationRunner(
        repo, store, [sensor], roster_decision=None, **overrides
    )
    with pytest.raises(FullRunError):
        runner.start("full")
    assert not store.path.exists()


@pytest.mark.parametrize(
    "field,badValue",
    [
        ("integrationBranch", "dev/integration"),
        ("integrationBranch", CAMPAIGN_BRANCH),
        ("integrationBranch", None),
        ("trigger", "scheduled"),
        ("startedAt", "2026-11-22T23:59:59Z"),
        ("startedAt", "2026-11-26T00:00:00Z"),
        ("startedAt", "not-a-timestamp"),
        ("startedAt", None),
    ],
)
def test_dispatch_cap_decision_enforces_persisted_run_scope_on_resume_and_record(
    tmp_path: Path, field: str, badValue: Any
) -> None:
    repo, _ = makeContinuationFixture(tmp_path)
    store = fileStore(tmp_path)
    writeRosterDecision(repo, CAP_10_DECISION)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])

    runner = makeContinuationRunner(repo, store, [sensor], roster_decision=None)
    view = runner.start("full")
    buildStep = view.actions[0]["stepId"]

    def tamper(doc: dict[str, Any]) -> None:
        doc["runs"][view.runId][field] = badValue

    editLedger(store, tamper)

    with pytest.raises(FullRunError):
        runner.resume(view.runId)
    with pytest.raises(RecordRefused):
        runner.record(
            view.runId,
            buildStep,
            {**BUILD, "noChange": True, "summary": "nope"},
        )


@pytest.mark.parametrize(
    "overrides",
    [
        {"integration_branch": CAMPAIGN_BRANCH},
        {"trigger": "scheduled"},
        {"clock": Clock("2026-11-22T23:59:59+00:00")},
        {"clock": Clock("2026-11-26T00:00:00+00:00")},
    ],
)
def test_hydrogen_roster_2026_11_23_enforces_continuation_scope(
    tmp_path: Path, overrides: dict[str, Any]
) -> None:
    repo, _ = makeContinuationFixture(tmp_path)
    store = fileStore(tmp_path)
    writeRosterDecision(repo, HYDROGEN_ROSTER_2026_11_23)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])

    runner = makeContinuationRunner(
        repo, store, [sensor], dispatch_cap_decision=None, **overrides
    )
    with pytest.raises(FullRunError):
        runner.start("full")
    assert not store.path.exists()


@pytest.mark.parametrize(
    "decisionKind",
    ["roster_decision", "dispatch_cap_decision"],
)
def test_campaign_decision_cannot_resume_or_record_after_expiry(
    tmp_path: Path, decisionKind: str
) -> None:
    repo, _ = makeContinuationFixture(tmp_path)
    store = fileStore(tmp_path)
    writeRosterDecision(repo, HYDROGEN_ROSTER_2026_11_23)
    writeRosterDecision(repo, CAP_10_DECISION)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])
    clock = Clock("2026-11-25T23:59:00+00:00")
    overrides: dict[str, Any] = {
        "clock": clock,
        "roster_decision": HYDROGEN_ROSTER_2026_11_23 if decisionKind == "roster_decision" else None,
        "dispatch_cap_decision": CAP_10_DECISION if decisionKind == "dispatch_cap_decision" else None,
    }
    runner = makeContinuationRunner(repo, store, [sensor], **overrides)
    view = runner.start("full")
    buildStep = view.actions[0]["stepId"]
    diff, proof = writeBuildArtifacts(repo)
    model = "gemini-4-hydrogen" if decisionKind == "roster_decision" else "haiku"

    clock.advance(minutes=2)

    with pytest.raises(FullRunError, match="outside authorized campaign window"):
        runner.resume(view.runId)
    with pytest.raises(RecordRefused, match="outside authorized campaign window"):
        runner.record(
            view.runId,
            buildStep,
            {**BUILD, "model": model, "diffPath": str(diff), "proofPath": str(proof)},
        )


def _continuationDecisionRunner(
    tmp_path: Path,
    decisionKind: str,
    sensors: Sequence[Any],
    *,
    mirrorDrift: bool = False,
) -> tuple[Path, Clock, FullRunner]:
    repo, _ = makeContinuationFixture(tmp_path, mirrorDrift=mirrorDrift)
    store = fileStore(tmp_path)
    writeRosterDecision(repo, HYDROGEN_ROSTER_2026_11_23)
    writeRosterDecision(repo, CAP_10_DECISION)
    clock = Clock("2026-11-25T23:59:00+00:00")
    runner = makeContinuationRunner(
        repo,
        store,
        sensors,
        clock=clock,
        roster_decision=HYDROGEN_ROSTER_2026_11_23 if decisionKind == "roster_decision" else None,
        dispatch_cap_decision=CAP_10_DECISION if decisionKind == "dispatch_cap_decision" else None,
    )
    return repo, clock, runner


@pytest.mark.parametrize(
    "decisionKind",
    ["roster_decision", "dispatch_cap_decision"],
)
@pytest.mark.parametrize(
    "actionType",
    ["agent.verify", "lead.integrate"],
)
def test_campaign_decision_cannot_record_verify_or_integrate_after_expiry(
    tmp_path: Path, decisionKind: str, actionType: str
) -> None:
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])
    repo, clock, runner = _continuationDecisionRunner(tmp_path, decisionKind, [sensor])
    view = runner.start("full")
    buildStep = view.actions[0]["stepId"]
    diff, proof = writeBuildArtifacts(repo)
    buildModel = "gemini-4-hydrogen" if decisionKind == "roster_decision" else "haiku"
    verifyModel = "gemini-4-hydrogen" if decisionKind == "roster_decision" else "sonnet"

    runner.record(
        view.runId,
        buildStep,
        {**BUILD, "model": buildModel, "diffPath": str(diff), "proofPath": str(proof)},
    )
    view = runner.resume(view.runId)
    assert actionTypes(view) == ["agent.verify"]
    verifyStep = view.actions[0]["stepId"]

    if actionType == "agent.verify":
        clock.advance(minutes=2)
        with pytest.raises(RecordRefused, match="outside authorized campaign window"):
            runner.record(view.runId, verifyStep, {**VERIFY, "model": verifyModel})
        return

    runner.record(view.runId, verifyStep, {**VERIFY, "model": verifyModel})
    view = runner.resume(view.runId)
    assert actionTypes(view) == ["lead.integrate"]
    integrateStep = view.actions[0]["stepId"]

    clock.advance(minutes=2)
    with pytest.raises(RecordRefused, match="outside authorized campaign window"):
        runner.record(
            view.runId,
            integrateStep,
            {"decision": "integrate", "by": "lead", "mergedSha": "a" * 40},
        )


@pytest.mark.parametrize(
    "decisionKind",
    ["roster_decision", "dispatch_cap_decision"],
)
def test_campaign_decision_cannot_record_forge_open_pr_after_expiry(
    tmp_path: Path, decisionKind: str
) -> None:
    from gaia_cli.steward.sensors import AgentSkillMirrorSensor

    _repo, clock, runner = _continuationDecisionRunner(
        tmp_path, decisionKind, [AgentSkillMirrorSensor()], mirrorDrift=True
    )
    view = runner.start("full")
    assert actionTypes(view) == ["forge.open_pr"]
    prStep = view.actions[0]["stepId"]

    clock.advance(minutes=2)
    with pytest.raises(RecordRefused, match="outside authorized campaign window"):
        runner.record(
            view.runId,
            prStep,
            {"pullRequest": {"number": 7, "url": "https://example.invalid/pr/7"}},
        )


@pytest.mark.parametrize(
    "decisionKind",
    ["roster_decision", "dispatch_cap_decision"],
)
def test_campaign_decision_cannot_reverify_escalated_after_expiry(
    tmp_path: Path, decisionKind: str
) -> None:
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])
    repo, clock, runner = _continuationDecisionRunner(tmp_path, decisionKind, [sensor])
    view = runner.start("full")
    buildStep = view.actions[0]["stepId"]
    debtId = view.actions[0]["debtId"]
    diff, proof = writeBuildArtifacts(repo)
    buildModel = "gemini-4-hydrogen" if decisionKind == "roster_decision" else "haiku"
    verifyModel = "gemini-4-hydrogen" if decisionKind == "roster_decision" else "sonnet"

    runner.record(
        view.runId,
        buildStep,
        {**BUILD, "model": buildModel, "diffPath": str(diff), "proofPath": str(proof)},
    )
    view = runner.resume(view.runId)
    assert actionTypes(view) == ["agent.verify"]
    runner.record(
        view.runId,
        view.actions[0]["stepId"],
        {**VERIFY, "model": verifyModel, "verdict": "escalate"},
    )
    rulingPath = writeRosterDecision(repo, "steward-verification-reverify-2283")
    rulingData = json.loads(rulingPath.read_text(encoding="utf-8"))
    rulingData["authorizedDebtIds"] = [debtId]
    rulingData["authorizedTargets"] = [{"runId": view.runId, "debtId": debtId}]
    rulingPath.write_text(json.dumps(rulingData), encoding="utf-8")

    clock.advance(minutes=2)
    with pytest.raises(FullRunError, match="outside authorized campaign window"):
        runner.reverify_escalated(view.runId, [debtId])


@pytest.mark.parametrize(
    "decisionKind",
    ["roster_decision", "dispatch_cap_decision"],
)
@pytest.mark.parametrize(
    "failureMode",
    ["expired", "revoked"],
)
def test_direct_advance_on_open_run_refuses_without_mutation(
    tmp_path: Path, decisionKind: str, failureMode: str
) -> None:
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])
    repo, clock, runner = _continuationDecisionRunner(tmp_path, decisionKind, [sensor])
    view = runner.start("full")
    before = copy.deepcopy(ledgerDoc(runner.config.store))
    assert before["runs"][view.runId]["status"] == "awaiting-action"

    decisionId = HYDROGEN_ROSTER_2026_11_23 if decisionKind == "roster_decision" else CAP_10_DECISION
    if failureMode == "expired":
        clock.advance(minutes=2)
        match = "outside authorized campaign window"
    else:
        writeRosterDecision(repo, decisionId, status="decided", resolution="rejected")
        match = "not decided and approved"

    with pytest.raises(FullRunError, match=match):
        runner.advance(view.runId)

    assert ledgerDoc(runner.config.store) == before


@pytest.mark.parametrize(
    "decisionKind",
    ["roster_decision", "dispatch_cap_decision"],
)
def test_advance_revalidates_campaign_decisions_between_phases(
    tmp_path: Path, decisionKind: str
) -> None:
    class ExpiryDuringObserveSensor(StubSensor):
        def __init__(self, targetClock: Clock) -> None:
            super().__init__("repository-hygiene", "repository_hygiene", ["leak"])
            self._clock = targetClock

        def scan(self, repo_root: Path, observed_at: str) -> list[Observation]:
            observations = super().scan(repo_root, observed_at)
            self._clock.advance(minutes=2)
            return observations

    repo, _ = makeContinuationFixture(tmp_path)
    store = fileStore(tmp_path)
    writeRosterDecision(repo, HYDROGEN_ROSTER_2026_11_23)
    writeRosterDecision(repo, CAP_10_DECISION)
    clock = Clock("2026-11-25T23:59:00+00:00")
    sensor = ExpiryDuringObserveSensor(clock)
    runner = makeContinuationRunner(
        repo,
        store,
        [sensor],
        clock=clock,
        roster_decision=HYDROGEN_ROSTER_2026_11_23 if decisionKind == "roster_decision" else None,
        dispatch_cap_decision=CAP_10_DECISION if decisionKind == "dispatch_cap_decision" else None,
    )

    with pytest.raises(FullRunError, match="outside authorized campaign window"):
        runner.start("full")

    runs = list(ledgerDoc(store)["runs"].values())
    assert len(runs) == 1
    assert runs[0]["status"] == "active"
    assert runs[0]["phase"] == "observe"
    assert "observe" not in runs[0]["phases"]
    assert "triage" not in runs[0]["phases"]


@pytest.mark.parametrize(
    "decisionKind",
    ["roster_decision", "dispatch_cap_decision"],
)
@pytest.mark.parametrize(
    "failureMode",
    ["expired", "revoked"],
)
def test_advance_propagates_campaign_authorization_error_during_class_b_without_failing_run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    decisionKind: str,
    failureMode: str,
) -> None:
    class StopBeforeClassB(BaseException):
        pass

    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])
    repo, clock, runner = _continuationDecisionRunner(tmp_path, decisionKind, [sensor])

    def stopAtClassB(name: str) -> None:
        if name == "phase:class_b":
            raise StopBeforeClassB()

    monkeypatch.setattr(fullrun, "_checkpoint", stopAtClassB)
    with pytest.raises(StopBeforeClassB):
        runner.start("full")
    monkeypatch.undo()

    docBefore = ledgerDoc(runner.config.store)
    ((runId, runBefore),) = docBefore["runs"].items()
    assert runBefore["status"] == "active"
    assert runBefore["phase"] == "class_b"
    before = copy.deepcopy(docBefore)

    decisionId = HYDROGEN_ROSTER_2026_11_23 if decisionKind == "roster_decision" else CAP_10_DECISION
    realChooseCandidate = runner._chooseCandidate
    tripped = False

    def chooseThenExpireOrRevoke(*args: Any, **kwargs: Any) -> Any:
        nonlocal tripped
        result = realChooseCandidate(*args, **kwargs)
        if not tripped:
            tripped = True
            if failureMode == "expired":
                clock.advance(minutes=2)
            else:
                writeRosterDecision(repo, decisionId, status="decided", resolution="rejected")
        return result

    monkeypatch.setattr(runner, "_chooseCandidate", chooseThenExpireOrRevoke)
    match = "outside authorized campaign window" if failureMode == "expired" else "not decided and approved"
    with pytest.raises(CampaignAuthorizationError, match=match) as excInfo:
        runner.advance(runId)

    assert isinstance(excInfo.value, FullRunError)
    assert tripped is True
    after = ledgerDoc(runner.config.store)
    assert after == before
    assert after["runs"][runId]["status"] == "active"
    assert after["runs"][runId]["phase"] == "class_b"
    assert "class_b" not in after["runs"][runId]["phases"]


@pytest.mark.parametrize(
    "decisionKind",
    ["roster_decision", "dispatch_cap_decision"],
)
@pytest.mark.parametrize(
    "failureMode",
    ["expired", "revoked"],
)
def test_class_b_no_candidate_keep_lane_propagates_campaign_authorization_error_without_mutation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    decisionKind: str,
    failureMode: str,
) -> None:
    class StopBeforeClassB(BaseException):
        pass

    sensor = StubSensor("repository-hygiene", "repository_hygiene", [])
    sensor.heal("leak")
    repo, clock, runner = _continuationDecisionRunner(tmp_path, decisionKind, [sensor])

    def stopAtClassB(name: str) -> None:
        if name == "phase:class_b":
            raise StopBeforeClassB()

    monkeypatch.setattr(fullrun, "_checkpoint", stopAtClassB)
    with pytest.raises(StopBeforeClassB):
        runner.start("full")
    monkeypatch.undo()

    docBefore = ledgerDoc(runner.config.store)
    ((runId, runBefore),) = docBefore["runs"].items()
    assert runBefore["status"] == "active"
    assert runBefore["phase"] == "class_b"
    before = copy.deepcopy(docBefore)

    decisionId = HYDROGEN_ROSTER_2026_11_23 if decisionKind == "roster_decision" else CAP_10_DECISION
    realChooseCandidate = runner._chooseCandidate
    tripped = False

    def chooseNoneThenExpireOrRevoke(*args: Any, **kwargs: Any) -> Any:
        nonlocal tripped
        lane, candidate, reason = realChooseCandidate(*args, **kwargs)
        assert candidate is None
        if not tripped:
            tripped = True
            if failureMode == "expired":
                clock.advance(minutes=2)
            else:
                writeRosterDecision(repo, decisionId, status="decided", resolution="rejected")
        return lane, candidate, reason

    monkeypatch.setattr(runner, "_chooseCandidate", chooseNoneThenExpireOrRevoke)
    match = "outside authorized campaign window" if failureMode == "expired" else "not decided and approved"
    with pytest.raises(CampaignAuthorizationError, match=match) as excInfo:
        runner.advance(runId)

    assert isinstance(excInfo.value, FullRunError)
    assert tripped is True
    after = ledgerDoc(runner.config.store)
    assert after == before
    assert after["lane"] == before["lane"]
    assert after["runs"][runId]["status"] == "active"
    assert after["runs"][runId]["phase"] == "class_b"
    assert "class_b" not in after["runs"][runId]["phases"]


@pytest.mark.parametrize(
    "decisionKind",
    ["roster_decision", "dispatch_cap_decision"],
)
@pytest.mark.parametrize(
    "failureMode",
    ["expired", "revoked"],
)
def test_class_b_no_candidate_finish_propagates_campaign_authorization_error_without_mutation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    decisionKind: str,
    failureMode: str,
) -> None:
    class StopBeforeClassB(BaseException):
        pass

    sensor = StubSensor("repository-hygiene", "repository_hygiene", [])
    sensor.heal("leak")
    repo, clock, runner = _continuationDecisionRunner(tmp_path, decisionKind, [sensor])

    def stopAtClassB(name: str) -> None:
        if name == "phase:class_b":
            raise StopBeforeClassB()

    monkeypatch.setattr(fullrun, "_checkpoint", stopAtClassB)
    with pytest.raises(StopBeforeClassB):
        runner.start("full")
    monkeypatch.undo()

    docBefore = ledgerDoc(runner.config.store)
    ((runId, runBefore),) = docBefore["runs"].items()
    assert runBefore["status"] == "active"
    assert runBefore["phase"] == "class_b"

    decisionId = HYDROGEN_ROSTER_2026_11_23 if decisionKind == "roster_decision" else CAP_10_DECISION
    realFinish = runner._finish
    beforeFinish: dict[str, Any] | None = None
    tripped = False

    def finishAfterExpireOrRevoke(targetRunId: str, phase: str, *args: Any, **kwargs: Any) -> bool:
        nonlocal beforeFinish, tripped
        if phase == "class_b" and not tripped:
            tripped = True
            beforeFinish = copy.deepcopy(ledgerDoc(runner.config.store))
            if failureMode == "expired":
                clock.advance(minutes=2)
            else:
                writeRosterDecision(repo, decisionId, status="decided", resolution="rejected")
        return realFinish(targetRunId, phase, *args, **kwargs)

    monkeypatch.setattr(runner, "_finish", finishAfterExpireOrRevoke)
    match = "outside authorized campaign window" if failureMode == "expired" else "not decided and approved"
    with pytest.raises(CampaignAuthorizationError, match=match) as excInfo:
        runner.advance(runId)

    assert isinstance(excInfo.value, FullRunError)
    assert tripped is True
    assert beforeFinish is not None
    after = ledgerDoc(runner.config.store)
    assert after == beforeFinish
    assert after["runs"][runId]["status"] == "active"
    assert after["runs"][runId]["phase"] == "class_b"
    assert "class_b" not in after["runs"][runId]["phases"]


@pytest.mark.parametrize(
    "decisionKind",
    ["roster_decision", "dispatch_cap_decision"],
)
@pytest.mark.parametrize(
    "failureMode",
    ["expired", "revoked"],
)
def test_reverify_escalated_refuses_in_apply_after_verification_without_consuming_ruling(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    decisionKind: str,
    failureMode: str,
) -> None:
    import gaia_cli.steward.routing as routing_mod

    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])
    repo, clock, runner = _continuationDecisionRunner(tmp_path, decisionKind, [sensor])
    view = runner.start("full")
    buildStep = view.actions[0]["stepId"]
    debtId = view.actions[0]["debtId"]
    diff, proof = writeBuildArtifacts(repo)
    buildModel = "gemini-4-hydrogen" if decisionKind == "roster_decision" else "haiku"
    verifyModel = "gemini-4-hydrogen" if decisionKind == "roster_decision" else "sonnet"

    runner.record(
        view.runId,
        buildStep,
        {**BUILD, "model": buildModel, "diffPath": str(diff), "proofPath": str(proof)},
    )
    view = runner.resume(view.runId)
    assert actionTypes(view) == ["agent.verify"]
    runner.record(
        view.runId,
        view.actions[0]["stepId"],
        {**VERIFY, "model": verifyModel, "verdict": "escalate"},
    )
    rulingPath = writeRosterDecision(repo, "steward-verification-reverify-2283")
    rulingData = json.loads(rulingPath.read_text(encoding="utf-8"))
    rulingData["authorizedDebtIds"] = [debtId]
    rulingData["authorizedTargets"] = [{"runId": view.runId, "debtId": debtId}]
    rulingPath.write_text(json.dumps(rulingData), encoding="utf-8")

    before = copy.deepcopy(ledgerDoc(runner.config.store))
    decisionId = HYDROGEN_ROSTER_2026_11_23 if decisionKind == "roster_decision" else CAP_10_DECISION
    realRender = routing_mod.render_verification

    def renderThenExpireOrRevoke(*args: Any, **kwargs: Any) -> Any:
        result = realRender(*args, **kwargs)
        if failureMode == "expired":
            clock.advance(minutes=2)
        else:
            writeRosterDecision(repo, decisionId, status="decided", resolution="rejected")
        return result

    monkeypatch.setattr(routing_mod, "render_verification", renderThenExpireOrRevoke)
    match = "outside authorized campaign window" if failureMode == "expired" else "not decided and approved"
    with pytest.raises(FullRunError, match=match):
        runner.reverify_escalated(view.runId, [debtId])

    after = ledgerDoc(runner.config.store)
    assert after["work"][debtId] == before["work"][debtId]
    assert after["runs"][view.runId]["actions"] == before["runs"][view.runId]["actions"]

    # Ruling remained unconsumed: restoring validity allows reverify_escalated to succeed.
    monkeypatch.undo()
    if failureMode == "expired":
        clock.advance(minutes=-2)
    else:
        writeRosterDecision(repo, decisionId, status="decided", resolution="approved")
    reverifyResult = runner.reverify_escalated(view.runId, [debtId])
    assert reverifyResult["reopened"] == [debtId]


@pytest.mark.parametrize(
    ("policyInFlight", "policyPerRun", "expectedInFlight", "expectedPerRun"),
    [
        (8, 5, 10, 5),
        (4, 4, 4, 4),
        (8, 8, 10, 10),
    ],
)
def test_campaign_dispatch_cap_preserves_narrowed_policy_limits_below_8(
    tmp_path: Path,
    policyInFlight: int,
    policyPerRun: int,
    expectedInFlight: int,
    expectedPerRun: int,
) -> None:
    repo, _ = makeContinuationFixture(tmp_path)
    pinMaxInFlight(repo, policyInFlight, perRun=policyPerRun)
    git(repo, "push", "-q", "origin", f"main:refs/heads/{CONTINUATION_BRANCH}")
    writeRosterDecision(repo, HYDROGEN_ROSTER_2026_11_23)
    writeRosterDecision(repo, CAP_10_DECISION)

    store = fileStore(tmp_path)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", [f"leak-{i:02d}" for i in range(12)])
    runner = makeContinuationRunner(repo, store, [sensor])

    maxDispatches, lanePolicy = runner._effectiveDispatchCaps(runner._policyLoaded())
    assert maxDispatches == expectedPerRun
    assert lanePolicy.max_in_flight == expectedInFlight

    view = runner.start("full")
    assert actionTypes(view) == ["agent.build"] * expectedPerRun
    status = runner.status()
    assert status.lane is not None
    assert status.lane["policy"]["maxInFlight"] == expectedInFlight


def test_status_reports_effective_cap_10_and_falls_back_to_8_by_default_or_when_expired(
    tmp_path: Path,
) -> None:
    repo, _ = makeContinuationFixture(tmp_path)
    writeRosterDecision(repo, HYDROGEN_ROSTER_2026_11_23)
    writeRosterDecision(repo, CAP_10_DECISION)

    capStore = fileStore(tmp_path / "cap10")
    capClock = Clock("2026-11-25T23:59:00+00:00")
    capSensor = StubSensor("repository-hygiene", "repository_hygiene", [f"leak-{i:02d}" for i in range(10)])
    capRunner = makeContinuationRunner(repo, capStore, [capSensor], clock=capClock)
    capRunner.start("full")

    activeStatus = capRunner.status()
    assert activeStatus.lane is not None
    assert activeStatus.lane["policy"]["maxInFlight"] == 10
    assert activeStatus.lane["counts"]["dispatched"] == 10
    assert activeStatus.lane["capacity"] == 0

    # Advancing past expiresAt makes _effectiveDispatchCaps refuse; status() remains read-only and falls back to 8.
    capClock.advance(minutes=2)
    expiredStatus = capRunner.status()
    assert expiredStatus.lane is not None
    assert expiredStatus.lane["policy"]["maxInFlight"] == 8
    assert expiredStatus.lane["counts"]["dispatched"] == 10
    assert expiredStatus.lane["capacity"] == 0

    defaultStore = fileStore(tmp_path / "default")
    defaultSensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak-00", "leak-01"])
    defaultRunner = makeContinuationRunner(
        repo,
        defaultStore,
        [defaultSensor],
        roster_decision=None,
        dispatch_cap_decision=None,
    )
    defaultRunner.start("full")

    defaultStatus = defaultRunner.status()
    assert defaultStatus.lane is not None
    assert defaultStatus.lane["policy"]["maxInFlight"] == 8
    assert defaultStatus.lane["counts"]["dispatched"] == 2
    assert defaultStatus.lane["capacity"] == 6


# --- landing target, idempotency keys, phases ---------------------------------------


def ledgerDoc(store: Any) -> dict[str, Any]:
    document, _version = store.load()
    return document


def test_class_a_is_refused_without_a_landing_target(tmp_path: Path) -> None:
    from gaia_cli.steward.sensors import AgentSkillMirrorSensor

    repo, bare = makeFixture(tmp_path, mirrorDrift=True)
    store = fileStore(tmp_path)
    runner = makeRunner(repo, store, [AgentSkillMirrorSensor()], integration_branch=None)

    view = runner.start("full")

    assert view.status == "completed" and view.actions == []
    doc = ledgerDoc(store)
    (item,) = doc["work"].values()
    assert item["state"] == "blocked" and item["blockedReason"] == "landing target not configured"
    assert item.get("branch") is None
    assert not [b for b in git(bare, "for-each-ref", "--format=%(refname:short)", "refs/heads").split()
                if b.startswith("steward/")]
    assert view.summary["reconcile"]["integrationHead"] == "unknown"
    assert "not configured" in view.summary["reconcile"]["integrationHeadUnknown"]
    assert [d["decisionId"] for d in view.desk["decisions"]] == ["landing-target-not-configured"]


def test_class_a_never_targets_the_default_branch(tmp_path: Path) -> None:
    from gaia_cli.steward.sensors import AgentSkillMirrorSensor

    repo, bare = makeFixture(tmp_path, mirrorDrift=True)
    store = fileStore(tmp_path)
    for target in ("main", "master"):
        view = makeRunner(repo, store, [AgentSkillMirrorSensor()], integration_branch=target).start("full")
        assert view.actions == [], view.to_dict()
        (item,) = ledgerDoc(store)["work"].values()
        reason = item["blockedReason"]
        assert item["state"] == "blocked", target
        assert reason.startswith("landing target refused:"), reason
        assert "protected branch" in reason or "default branch" in reason, reason
    assert not [b for b in git(bare, "for-each-ref", "--format=%(refname:short)", "refs/heads").split()
                if b.startswith("steward/a/")]


def test_step_ids_and_idempotency_keys_are_deterministic_across_independent_runs(tmp_path: Path) -> None:
    from gaia_cli.steward.sensors import AgentSkillMirrorSensor

    keys = []
    for name in ("one", "two"):
        base = tmp_path / name
        base.mkdir()
        repo, _bare = makeFixture(base, mirrorDrift=True)
        view = makeRunner(repo, fileStore(base), [AgentSkillMirrorSensor()]).start("full")
        (action,) = view.actions
        keys.append((action["stepId"], action["idempotencyKey"], action["params"]["head"]))
    assert keys[0] == keys[1]
    stepId, key, head = keys[0]
    assert stepId == f"open_pr:{head}" and key == head


def test_build_idempotency_key_binds_dispatch_and_attempt(tmp_path: Path) -> None:
    repo, _bare = makeFixture(tmp_path)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])
    view = makeRunner(repo, fileStore(tmp_path), [sensor]).start("full")
    (action,) = view.actions
    assert action["idempotencyKey"] == f"{action['params']['dispatchId']}:1"
    assert action["stepId"].startswith("build:") and action["stepId"].endswith(":1")


def test_second_start_while_leased_does_nothing_at_all(tmp_path: Path) -> None:
    repo, _bare = makeFixture(tmp_path)
    store = fileStore(tmp_path)
    holder = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])
    first = makeRunner(repo, store, [holder]).start("full")
    assert first.status == "awaiting-action"
    before = ledgerDoc(store)
    watcher = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])

    view = makeRunner(repo, store, [watcher]).start("full")

    assert view.status == "observing-existing" and view.holder == first.runId
    assert view.holderPhase == "class_b" and "gaia steward full status" in view.nextAction
    assert watcher.scans == 0
    assert ledgerDoc(store) == before, "not one byte of ledger state changed"


def test_clean_repository_with_no_debt_creates_nothing(tmp_path: Path) -> None:
    repo, bare = makeFixture(tmp_path)
    store = fileStore(tmp_path)
    view = makeRunner(repo, store, [StubSensor("repository-hygiene", "repository_hygiene")]).start("full")
    assert view.status == "completed" and view.actions == [] and view.unresolvedWork == []
    doc = ledgerDoc(store)
    assert doc["work"] == {} and doc["lane"] is not None or doc["lane"] is None
    assert view.summary["triage"]["counts"] == {"A": 0, "B": 0, "B-report-only": 0, "C": 0}
    assert view.summary["class_b"]["dispatched"] is None
    assert view.summary["reobserve"]["reused"].startswith("no state-changing step")


def test_no_agents_flag_means_no_dispatch(tmp_path: Path) -> None:
    repo, _bare = makeFixture(tmp_path)
    store = fileStore(tmp_path)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])
    view = makeRunner(repo, store, [sensor], agents=False).start("full")
    assert view.status == "completed" and view.actions == []
    assert view.summary["class_b"]["status"] == "skipped"
    assert ledgerDoc(store)["work"] == {}


def test_triage_filters_by_debt_and_by_routine(tmp_path: Path) -> None:
    repo, _bare = makeFixture(tmp_path)
    hygiene = StubSensor("repository-hygiene", "repository_hygiene", ["a", "b"], routines=(12,))
    mapping = StubSensor("discovery-generic-mapping", "generic_mapping", ["m"], routines=(11,),
                         extra={"decisionTarget": "alpha"})
    sensors = [hygiene, mapping]
    everything = makeRunner(repo, fileStore(tmp_path / "x"), sensors).start("triage")
    assert everything.summary["triage"]["counts"] == {"A": 0, "B": 2, "B-report-only": 0, "C": 1}
    first = everything.summary["triage"]["classB"][0]

    one = makeRunner(repo, fileStore(tmp_path / "y"), sensors).start("triage", debt=first)
    assert one.summary["triage"]["classB"] == [first] and one.summary["triage"]["filtered"] == 2

    eleven = makeRunner(repo, fileStore(tmp_path / "z"), sensors).start("triage", routine=11)
    assert eleven.summary["triage"]["counts"] == {"A": 0, "B": 0, "B-report-only": 0, "C": 1}
    twelve = makeRunner(repo, fileStore(tmp_path / "w"), sensors).start("triage", routine=12)
    assert twelve.summary["triage"]["counts"]["B"] == 2 and twelve.summary["triage"]["counts"]["C"] == 0


def test_triage_order_is_priority_then_id(tmp_path: Path) -> None:
    repo, _bare = makeFixture(tmp_path)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["c", "a", "b"])
    ids = makeRunner(repo, fileStore(tmp_path), [sensor]).start("triage").summary["triage"]["classB"]
    assert ids == sorted(ids), "equal-priority debts are ordered by id, deterministically"


def test_not_evaluated_is_reported_without_blocking_anything(tmp_path: Path) -> None:
    from gaia_cli.steward.primitives import SensorNotEvaluated

    repo, _bare = makeFixture(tmp_path, mirrorDrift=True)
    optional = StubSensor("optional-input", "ci_failure", raises=SensorNotEvaluated("no CI history supplied"))
    from gaia_cli.steward.sensors import AgentSkillMirrorSensor

    view = makeRunner(repo, fileStore(tmp_path), [AgentSkillMirrorSensor(), optional]).start("full")

    assert view.status == "awaiting-action", "Class A still proceeds"
    assert view.coverageUnknown == []
    assert view.notEvaluated == [{"sensor": "optional-input", "reason": "no CI history supplied"}]
    assert any(op["kind"] == "not_evaluated" for op in view.desk["operations"])


def test_retro_never_counts_an_unexecuted_sensor_as_healthy(tmp_path: Path) -> None:
    from gaia_cli.steward.primitives import SensorNotEvaluated

    repo, _bare = makeFixture(tmp_path)
    good = StubSensor("good", "repository_hygiene", routines=(12,))
    broken = StubSensor("broken", "registry_integrity_failed", routines=(7,), raises=SensorUnavailable("unreadable"))
    optional = StubSensor("optional", "ci_failure", routines=(13,), raises=SensorNotEvaluated("not supplied"))
    view = makeRunner(repo, fileStore(tmp_path), [good, broken, optional]).start("retro")

    retro = view.summary["retro"]
    states = {s["id"]: s for s in retro["sensors"]}
    assert (states["good"]["state"], states["good"]["executed"]) == ("executed", True)
    assert (states["broken"]["state"], states["broken"]["executed"], states["broken"]["unknown"]) == ("unknown", False, True)
    assert states["optional"]["state"] == "not-evaluated" and states["optional"]["reason"] == "not supplied"
    assert states["broken"]["routine_ids"] == [7] and all(s["registered"] for s in states.values())
    assert retro["registered"] == 3 and retro["executed"] == 1
    byRoutine = {r["routine"]: r for r in retro["routines"]}
    assert len(byRoutine) == 19
    assert byRoutine[12]["state"] == "observed"
    assert byRoutine[7]["state"] == "unknown", "an unknown detector is not coverage"
    assert byRoutine[13]["state"] == "not-evaluated"
    assert byRoutine[2]["state"] == "no-detector"
    assert view.coverageUnknown == ["broken"]


def test_old_terminal_runs_are_preserved_with_their_full_evidence() -> None:
    document = {"runs": {}}
    for index in range(fullrun.RETAINEDRUNS + 3):
        document["runs"][f"run-{index:03d}"] = {
            "runId": f"run-{index:03d}", "status": "completed", "startedAt": f"2026-10-{index % 28 + 1:02d}T00:00:00Z",
            "steps": [{"stepId": "x"}], "actions": [], "phases": {"observe": {"openDebt": 1}}, "mode": "full",
        }
    document["runs"]["run-live"] = {"runId": "run-live", "status": "active", "startedAt": "2026-01-01T00:00:00Z",
                                    "steps": [{"stepId": "x"}], "phases": {}}
    before = json.loads(json.dumps(document))
    FullRunner._compact(document)
    assert document == before


def test_status_reports_lease_work_and_last_scheduled_run(tmp_path: Path) -> None:
    repo, _bare = makeFixture(tmp_path)
    store = fileStore(tmp_path)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])
    view = makeRunner(repo, store, [sensor], trigger="scheduled").start("full")

    status = makeRunner(repo, store, [sensor]).status()

    assert status.holder == view.runId and status.holderPhase == "class_b"
    assert status.workCounts == {"building": 1}
    assert status.lastScheduledRunAt is not None
    assert status.activeRuns[0]["status"] == "awaiting-action"
    assert status.ledger["shared"] is False
    assert status.to_dict()["lane"]["counts"]["dispatched"] == 1


def test_an_abandoned_runs_pending_actions_are_superseded_at_adoption(tmp_path: Path) -> None:
    clock = Clock()
    repo, _bare = makeFixture(tmp_path)
    store = fileStore(tmp_path)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])
    first = makeRunner(repo, store, [sensor], clock=clock).start("full")
    old = first.actions[0]
    clock.advance(hours=2)
    second = makeRunner(repo, store, [sensor], clock=clock).start("full")

    doc = ledgerDoc(store)
    assert doc["runs"][first.runId]["status"] == "abandoned"
    assert [a["status"] for a in doc["runs"][first.runId]["actions"]] == ["superseded"]
    # The old step can no longer be recorded against: the adopting run's copy is the live one.
    runner = makeRunner(repo, store, [sensor], clock=clock)
    with pytest.raises(RecordRefused, match="superseded"):
        runner.record(first.runId, old["stepId"], {**BUILD, "noChange": True, "summary": "late but valid"})
    (new,) = second.actions
    assert new["type"] == "agent.build" and new["params"]["dispatchId"] == old["params"]["dispatchId"]
    assert new["params"]["attempt"] == old["params"]["attempt"] == 1

    runner.record(second.runId, new["stepId"], {**BUILD, "noChange": True, "summary": "re-recorded on the live step"})
    resumed = runner.resume(second.runId)
    assert [a["type"] for a in resumed.actions] == ["agent.verify"]


# --- partial coverage, and a missing target that blocks nothing -----------------------------


class PartialSensor(StubSensor):
    """A sensor that completed but could not evaluate some subjects (`SensorScan.skipped`)."""

    def scan_detailed(self, repo_root: Path, observed_at: str) -> Any:
        from gaia_cli.steward.models import SensorScan

        return SensorScan(
            observations=tuple(self.scan(repo_root, observed_at)),
            skipped=({"subjectType": "file", "subjectId": "src/odd.py", "reason": "syntax error"},
                     {"subjectType": "file", "subjectId": "src/odder.py", "reason": "too large"}),
        )


def test_partial_coverage_is_reported_never_healthy_and_does_not_block_class_a(tmp_path: Path) -> None:
    from gaia_cli.steward.sensors import AgentSkillMirrorSensor

    repo, _bare = makeFixture(tmp_path, mirrorDrift=True)
    partial = PartialSensor("code-ish", "repository_hygiene", routines=(1,))

    view = makeRunner(repo, fileStore(tmp_path), [AgentSkillMirrorSensor(), partial]).start("full")

    assert view.status == "awaiting-action" and actionTypes(view) == ["forge.open_pr"], "Class A still lands"
    assert view.coverageUnknown == []
    observed = view.summary["reobserve"]
    assert [p["sensor"] for p in observed["partialCoverage"]] == ["code-ish"]
    assert observed["partialCoverage"][0]["skippedCount"] == 2
    retro = {s["id"]: s for s in view.summary["retro"]["sensors"]}
    assert retro["code-ish"]["state"] == "partially-covered" and retro["code-ish"]["executed"] is False
    assert retro["agent-skill-mirror"]["state"] == "executed"
    routine1 = next(r for r in view.summary["retro"]["routines"] if r["routine"] == 1)
    assert routine1["state"] == "partial", "partial coverage is never reported as observed"
    assert any(op["kind"] == "not_evaluated" and op["subject"] == "code-ish" and "partially covered" in op["detail"]
               for op in view.desk["operations"])


def test_a_clean_repository_without_a_landing_target_asks_the_founder_nothing(tmp_path: Path) -> None:
    repo, _bare = makeFixture(tmp_path)
    store = fileStore(tmp_path)
    view = makeRunner(repo, store, [StubSensor("repository-hygiene", "repository_hygiene")],
                      integration_branch=None).start("full")
    assert view.status == "completed" and view.desk["decisions"] == []
    assert ledgerDoc(store)["runs"][view.runId]["decisions"] == []
    assert ledgerDoc(store)["runs"][view.runId]["floor"]["ok"] is False


def test_handoff_is_replaced_not_stacked_when_a_build_is_re_emitted() -> None:
    from gaia_cli.steward.fullrun import withHandoff

    first = withHandoff("# packet\n", base="dev/x", branch="steward/b/k-1", diffPath="a.diff", proofPath="a.json")
    second = withHandoff(first, base="dev/x", branch="steward/b/k-1", diffPath="b.diff", proofPath="b.json")
    assert second.count("## Steward hand-off") == 1
    assert "b.diff" in second and "b.json" in second and "a.diff" not in second
    assert second.startswith("# packet\n")


def test_retained_runs_beyond_the_newest_preserve_their_full_evidence() -> None:
    document = {"runs": {}}
    for index in range(fullrun.DETAILEDRUNS + 2):
        document["runs"][f"run-{index:03d}"] = {
            "runId": f"run-{index:03d}", "status": "completed", "startedAt": f"2026-10-{index + 1:02d}T00:00:00Z",
            "steps": [{"stepId": "x"}], "actions": [], "mode": "full", "desk": {"quiet": True},
            "phases": {"observe": {"status": "ok", "openDebt": 3, "openDebtIds": ["a", "b", "c"]}},
        }
    before = json.loads(json.dumps(document))
    FullRunner._compact(document)
    assert document == before


# --- lost task packets, operator disposition, and stale desk reporting ------------------------


def pendingBuild(view: Any) -> dict[str, Any]:
    (build,) = [a for a in view.actions if a["type"] == "agent.build"]
    return build


def test_a_lost_task_packet_is_rendered_again_on_resume(tmp_path: Path) -> None:
    repo, _bare = makeFixture(tmp_path)
    store = fileStore(tmp_path)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])
    runner = makeRunner(repo, store, [sensor])
    first = runner.start("full")
    packet = repo / pendingBuild(first)["params"]["promptPath"]
    packet.unlink()

    resumed = runner.resume(first.runId)

    assert packet.is_file()
    assert pendingBuild(resumed)["stepId"] == pendingBuild(first)["stepId"]
    assert "recoveredAt" in ledgerDoc(store)["runs"][first.runId]["actions"][0]


def test_a_lost_packet_for_a_debt_that_is_gone_releases_the_work_instead_of_blocking(tmp_path: Path) -> None:
    repo, _bare = makeFixture(tmp_path)
    store = fileStore(tmp_path)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])
    runner = makeRunner(repo, store, [sensor])
    first = runner.start("full")
    (repo / pendingBuild(first)["params"]["promptPath"]).unlink()
    sensor.heal("leak")

    runner.resume(first.runId)

    doc = ledgerDoc(store)
    assert doc["runs"][first.runId]["actions"][0]["status"] == "superseded"
    assert doc["runs"][first.runId]["actions"][0].get("supersededAt")


def test_abandon_is_terminal_audited_and_releases_unbuilt_work(tmp_path: Path) -> None:
    repo, _bare = makeFixture(tmp_path)
    store = fileStore(tmp_path)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])
    runner = makeRunner(repo, store, [sensor])
    first = runner.start("full")

    view = runner.abandon(first.runId, "task packet lost with the ephemeral container")

    run = ledgerDoc(store)["runs"][first.runId]
    assert view.status == run["status"] == "abandoned"
    assert run["abandonReason"] == "task packet lost with the ephemeral container"
    assert run["abandonedBy"].startswith("operator:") and run["abandonedAt"]
    assert [a["status"] for a in run["actions"]] == ["superseded"]
    assert runner.status().holder is None
    # The unbuilt Class B debt stays eligible: the next run adopts and re-emits the build.
    nxt = makeRunner(repo, store, [sensor]).start("full")
    (rebuilt,) = nxt.actions
    assert rebuilt["type"] == "agent.build" and rebuilt["debtId"] == first.actions[0]["debtId"]
    with pytest.raises(FullRunError, match="only an open run"):
        runner.abandon(first.runId, "again")
    with pytest.raises(FullRunError, match="needs a reason"):
        runner.abandon(first.runId, "  ")


def test_abandon_touches_only_the_named_run(tmp_path: Path) -> None:
    repo, _bare = makeFixture(tmp_path)
    store = fileStore(tmp_path)
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])
    runner = makeRunner(repo, store, [sensor])
    done = runner.start("full")
    runner.abandon(done.runId, "first")
    with pytest.raises(UnknownRun):
        runner.abandon("run-does-not-exist", "nope")
    assert ledgerDoc(store)["runs"][done.runId]["status"] == "abandoned"


def test_status_drops_stored_record_decisions_that_are_no_longer_open(tmp_path: Path) -> None:
    repo, _bare = makeFixture(tmp_path)
    store = fileStore(tmp_path)
    directory = repo / "founder" / "steward" / "decisions"
    directory.mkdir(parents=True, exist_ok=True)
    record = {
        "schemaVersion": "steward-decision-v1", "id": "old-ruling", "status": "open",
        "decision": "Merge it?", "whyItMatters": "w", "evidence": ["e"], "recommended": "r",
        "alternative": "a", "unblocks": "u", "links": ["https://example.test/pull/1"],
    }
    (directory / "old-ruling.json").write_text(json.dumps(record), encoding="utf-8")
    sensor = StubSensor("repository-hygiene", "repository_hygiene", ["leak"])
    runner = makeRunner(repo, store, [sensor])
    runner.start("full")
    assert "old-ruling" in [d["decisionId"] for d in runner.status().desk["decisions"]]

    (directory / "old-ruling.json").write_text(json.dumps({**record, "status": "decided"}), encoding="utf-8")
    desk = runner.status().desk

    assert "old-ruling" not in [d["decisionId"] for d in desk["decisions"]]
    assert desk["retiredFromSnapshot"] == ["old-ruling"]
