"""Guard F in docs-cohesion.yml runs every page-script suite, found by pattern."""
import os
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
NAME = "Guard F — Run the page-script Node suites"


def guardStep() -> dict:
    jobs = yaml.safe_load((ROOT / ".github/workflows/docs-cohesion.yml").read_text("utf-8"))["jobs"]
    step, = [s for s in jobs["cohesion"]["steps"] if s["name"] == NAME]
    assert step["timeout-minutes"] < jobs["cohesion"]["timeout-minutes"]
    return step


def runSuites(root: Path) -> int:
    """The step without its venv, which needs the network."""
    command = "\n".join(line for line in guardStep()["run"].splitlines() if "python3 -m venv" not in line and "/pip" not in line)
    env = {k: v for k, v in os.environ.items() if k != "NODE_TEST_CONTEXT"}
    return subprocess.run(["bash", "-c", command], cwd=root, capture_output=True,
                          env={**env, "RUNNER_TEMP": str(root)}).returncode


def suite(root: Path, name: str, passes: bool) -> None:
    (root / "tests").mkdir(exist_ok=True)
    (root / "tests" / name).write_text(
        f"require('node:test')('x', () => {{ require('node:assert').ok({str(passes).lower()}); }});\n", "utf-8")


def testEverySuiteSitsWhereThePatternLooks():
    assert guardStep()["run"].strip().endswith("node --test tests/*.js")
    stray = [p for p in (ROOT / "tests").rglob("*.js") if p.parent != ROOT / "tests" and "node:test" in p.read_text("utf-8")]
    assert stray == []


def testANewSuiteRunsAndOneFailureFailsTheGuard(tmp_path):
    suite(tmp_path, "one.test.js", True)
    assert runSuites(tmp_path) == 0
    suite(tmp_path, "test_two.js", False)
    assert runSuites(tmp_path) != 0


def testNoSuiteAtAllFailsTheGuard(tmp_path):
    (tmp_path / "tests").mkdir()
    assert runSuites(tmp_path) != 0
