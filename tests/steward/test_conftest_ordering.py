"""#2508: the steward conftest fixtures reach every steward test, whatever order the files come in on the command line.

``tests/steward/issuehygiene/`` and ``tests/steward/prmaintenance/`` are packages while ``tests/steward/`` is not, so a
conftest inside either package was not attached to items collected after a ``tests/steward/test_*.py`` file. Those tests
then ran on the real clock and failed with ``issue census is stale``. The fixtures live in ``tests/steward/conftest.py``.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PARENT_FILE = "tests/steward/test_conftest_ordering.py"
FIRST_ISSUE_HYGIENE_FILE = "tests/steward/issuehygiene/test_b5_pilot.py"
ISSUE_HYGIENE_ITEM = "tests/steward/issuehygiene/test_b8_budget.py::test_a_same_hour_second_run_emits_only_what_the_hour_has_left"
PR_MAINTENANCE_FIRST_FILE = "tests/steward/prmaintenance/test_executor.py"
PR_MAINTENANCE_FILE = "tests/steward/prmaintenance/test_advice.py"
ENVIRONMENT_ITEM = f"{PARENT_FILE}::test_no_steward_variable_is_visible_to_a_test"


def pytestRun(*arguments: str) -> subprocess.CompletedProcess[str]:
    environment = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *arguments],
        cwd=ROOT, env=environment, capture_output=True, text=True, timeout=300, check=False,
    )


def fixturesUsed(plan: str, nodeId: str) -> set[str]:
    for line in plan.splitlines():
        stripped = line.strip()
        if stripped.startswith(nodeId) and "(fixtures used:" in stripped:
            return {name.strip() for name in stripped.split("(fixtures used:", 1)[1].rstrip(") ").split(",")}
    raise AssertionError(f"{nodeId} is not in the setup plan:\n{plan}")


def test_the_issue_hygiene_fixtures_apply_after_a_parent_directory_file():
    result = pytestRun("--setup-plan", FIRST_ISSUE_HYGIENE_FILE, PARENT_FILE, ISSUE_HYGIENE_ITEM)
    assert result.returncode == 0, result.stdout + result.stderr
    used = fixturesUsed(result.stdout, ISSUE_HYGIENE_ITEM)
    assert {"pinnedSteward", "attributableSteward"} <= used


def test_the_pr_maintenance_clock_applies_after_a_parent_directory_file():
    result = pytestRun("--setup-plan", PR_MAINTENANCE_FIRST_FILE, PARENT_FILE, PR_MAINTENANCE_FILE)
    assert result.returncode == 0, result.stdout + result.stderr
    first = next(line.strip().split(" ")[0] for line in result.stdout.splitlines() if line.strip().startswith(PR_MAINTENANCE_FILE + "::"))
    assert "pinnedSteward" in fixturesUsed(result.stdout, first)


def test_no_steward_variable_is_visible_to_a_test():
    assert [name for name in os.environ if name.startswith("GAIA_STEWARD_")] == []


def test_the_callers_steward_variables_do_not_reach_a_test(monkeypatch: pytest.MonkeyPatch):
    """#2763: an exported GAIA_STEWARD_EVIDENCE=git used to refuse custody in hundreds of unrelated tests."""
    monkeypatch.setenv("GAIA_STEWARD_EVIDENCE", "git")
    monkeypatch.setenv("GAIA_STEWARD_OWNER", "someone-from-the-shell")
    result = pytestRun(ENVIRONMENT_ITEM)
    assert result.returncode == 0, result.stdout + result.stderr
