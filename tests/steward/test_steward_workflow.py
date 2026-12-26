"""Hermetic checks for the paused Steward workflow's agent opt-in boundary."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[2]
WORKFLOW = REPO / ".github/workflows/steward-full.yml"


def drive_script() -> str:
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    steps = workflow["jobs"]["drive"]["steps"]
    return next(step["run"] for step in steps if step.get("name") == "Drive the pipeline")


def invoke_drive(tmp_path: Path, agent: str) -> list[str]:
    """Run the workflow step with a fake python executable and no network."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(parents=True)
    capture = tmp_path / "args.txt"
    python = bin_dir / "python"
    python.write_text(
        "#!/bin/bash\nprintf '%s\\n' \"$@\" > \"$CAPTURE_ARGS\"\nexit 0\n",
        encoding="utf-8",
    )
    python.chmod(0o755)
    # The existence of claude and the normal local fallback credentials must not
    # override an empty workflow selection; this tests the actual step shell.
    claude = bin_dir / "claude"
    claude.write_text("#!/bin/sh\nexit 99\n", encoding="utf-8")
    claude.chmod(0o755)
    env = {
        **os.environ,
        "PATH": f"{bin_dir}:{os.environ.get('PATH', '')}",
        "CAPTURE_ARGS": str(capture),
        "STEWARD_AGENT": agent,
        "STEWARD_SONNET_MODEL_ID": "sonnet-test-id",
        "ANTHROPIC_API_KEY": "test-only",
        "INTEGRATION_BRANCH": "dev/steward-test",
    }
    result = subprocess.run(
        ["bash", "-c", drive_script()], cwd=REPO, env=env,
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    return capture.read_text(encoding="utf-8").splitlines()


def test_empty_or_whitespace_agent_selection_forces_no_agents_and_keeps_driver(tmp_path):
    for selection in ("", "   \t\n"):
        args = invoke_drive(tmp_path / ("empty" if not selection else "whitespace"), selection)
        assert "scripts/steward_drive.py" in args
        assert "--no-agents" in args
        assert "--integration-branch" in args


def test_explicit_agent_selection_does_not_force_no_agents(tmp_path):
    args = invoke_drive(tmp_path / "selected", "claude")
    assert "scripts/steward_drive.py" in args
    assert "--no-agents" not in args


def test_workflow_stays_founder_paused():
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    # PyYAML's YAML 1.1 parser maps the GitHub Actions `on` key to True.
    assert "workflow_dispatch" in workflow[True]
    assert workflow["jobs"]["drive"]["if"] == "${{ false }}"
    assert workflow["jobs"]["drive"]["env"]["STEWARD_AGENT"] == "${{ inputs.agent || vars.STEWARD_AGENT || '' }}"


@pytest.mark.parametrize(("workflow", "job", "artifact", "paths"), [
    ("steward.yml", "class-a", "steward-receipts", [
        "steward-scan.json", "steward-run.json", "steward-repair.patch",
        ".gaia/steward/receipts/steward-*.json",
    ]),
    ("steward.yml", "full-observe", "steward-test-history", [
        ".gaia/steward/inputs/test-history.json",
    ]),
    ("steward.yml", "full-observe", "steward-full", [
        "steward-full.json", ".gaia/steward/receipts/steward-*.json",
        ".gaia/steward/full/ledger.json", ".gaia/steward/full/ledger-telemetry.jsonl",
    ]),
    ("steward-full.yml", "drive", "steward-full-drive", [
        "drive-report.json", ".gaia/steward/receipts/steward-*.json",
        ".gaia/steward/full/ledger-telemetry.jsonl",
    ]),
])
def test_hidden_artifacts_are_limited_to_intended_output(workflow, job, artifact, paths):
    doc = yaml.safe_load((WORKFLOW.parent / workflow).read_text(encoding="utf-8"))
    steps = doc["jobs"][job]["steps"]
    step, = [step for step in steps if step.get("with", {}).get("name") == artifact]
    assert step["uses"] == "actions/upload-artifact@v4"
    assert step["with"]["include-hidden-files"] is True
    assert step["with"]["if-no-files-found"] == "warn"
    assert step["with"]["path"].splitlines() == paths


@pytest.mark.parametrize(("workflow", "job", "artifact"), [
    ("steward.yml", "full-observe", "steward-full"), ("steward-full.yml", "drive", "steward-full-drive"),
])
def test_ledger_telemetry_outlives_the_runner_even_when_the_run_fails(workflow, job, artifact):
    from gaia_cli.steward.ledgertelemetry import TELEMETRYFILE

    doc = yaml.safe_load((WORKFLOW.parent / workflow).read_text(encoding="utf-8"))
    steps = doc["jobs"][job]["steps"]
    index, = [i for i, step in enumerate(steps) if step.get("with", {}).get("name") == artifact]
    upload = steps[index]
    assert TELEMETRYFILE.as_posix() in upload["with"]["path"].splitlines()
    assert upload["if"] == "always()", "a failed run is the one whose ledger timings are wanted"
    runs = [i for i, step in enumerate(steps) if "gaia steward full run" in step.get("run", "")
            or "steward_drive.py" in step.get("run", "")]
    assert runs and max(runs) < index
