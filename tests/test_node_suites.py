"""Run the Node suites under tests/ that have no wrapper of their own.

CI runs `pytest tests/` and nothing else runs `node --test` on these files. A new
suite goes in SUITES, or gets a pytest module of its own that passes `--test` and
quotes its path relative to tests/; a JavaScript helper that is not a suite goes
in tests/fixtures/.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"

SUITES = (
    "atlas-pages.test.js",
    "atlas-safety.test.js",
    "changelog-redaction.test.js",
    "html-sinks-dom.test.js",
    "hud-lens-routing.test.js",
    "leaderboard-safety.test.js",
    "plaque-specimen-share.test.js",
    "report-challenge-line.test.js",
    "share-bundle-security.test.js",
    "skill-graph-node-shapes.test.js",
    "test_tm_frontend_parity.js",
    "tm-config-parity.test.js",
)

# Suites that are plain assert scripts, with the line each prints when it gets to the end.
PLAINSCRIPTS = {"test_tm_frontend_parity.js": "frontend TM parity checks passed"}

JSSUFFIXES = frozenset({".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx"})


def unrunSuites(tests: Path, listed: tuple[str, ...]) -> list[str]:
    """JavaScript files under *tests* that neither *listed* nor a pytest module runs."""
    wrappers = [
        text
        for text in (
            path.read_text(encoding="utf-8")
            for path in tests.rglob("test_*.py")
            if path.resolve() != Path(__file__).resolve()
        )
        if '"--test"' in text
    ]
    unrun = []
    for path in tests.rglob("*"):
        relative = path.relative_to(tests)
        if not path.is_file() or path.suffix.lower() not in JSSUFFIXES:
            continue
        if relative.parts[0] == "fixtures" or "node_modules" in relative.parts:
            continue
        name = relative.as_posix()
        quoted = re.compile(rf"""["'](?:tests/)?{re.escape(name)}["']""")
        if name not in listed and not any(quoted.search(text) for text in wrappers):
            unrun.append(name)
    return sorted(unrun)


def tapProblems(suite: str, output: str) -> list[str]:
    """Ways a TAP run that exited 0 still proved nothing."""
    counts = {key: int(value) for key, value in re.findall(r"^# (pass|skipped) (\d+)$", output, re.MULTILINE)}
    problems = []
    if counts.get("pass", 0) < 1 or "skipped" not in counts:
        problems.append("no TAP summary with at least one pass")
    if counts.get("skipped", 0) or re.search(r"^\s*ok \d+.*# SKIP", output, re.MULTILINE):
        problems.append("a test or suite was skipped")
    if re.search(r"^\s*not ok \d+.*# TODO", output, re.MULTILINE):
        problems.append("a todo test failed")
    if suite in PLAINSCRIPTS:
        if PLAINSCRIPTS[suite] not in output:
            problems.append("the script did not reach its last line")
    else:
        # A file that registers no test (or exits first) is reported as one passing test named after itself.
        passed = re.findall(r"^\s*ok \d+ - (.*)$", output, re.MULTILINE)
        if not any(not title.endswith(Path(suite).name) for title in passed):
            problems.append("no test ran")
    return problems


def runSuite(node: str, path: Path) -> subprocess.CompletedProcess[str]:
    # The parity suite calls python3; give it the interpreter running these tests.
    searchPath = os.pathsep.join((str(Path(sys.executable).parent), os.environ.get("PATH", "")))
    # NODE_TEST_CONTEXT would make a nested run report to a parent runner instead of printing TAP.
    env = {key: value for key, value in os.environ.items() if key != "NODE_TEST_CONTEXT"}
    return subprocess.run(
        [node, "--test", "--test-reporter=tap", str(path)],
        cwd=ROOT,
        env={**env, "PATH": searchPath},
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def requireNode() -> str:
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is required for the Node suites")
    return node


@pytest.mark.parametrize("suite", SUITES)
def test_node_suite(suite: str) -> None:
    result = runSuite(requireNode(), TESTS / suite)
    tail = result.stdout[-4000:] + result.stderr[-2000:]
    assert result.returncode == 0, tail
    assert tapProblems(suite, result.stdout) == [], tail


@pytest.mark.parametrize(
    "body",
    [
        "",
        "process.exit(0); require('node:test')('a', () => {});",
        "require('node:test').describe('empty', () => {});",
        "require('node:test')('a', { skip: true }, () => {});",
        "const test = require('node:test'); test('a', () => {}); test.describe.skip('b', () => {});",
        "const test = require('node:test'); test('a', () => {}); test('b', { todo: true }, () => { throw 1; });",
    ],
    ids=["empty", "exits-first", "empty-suite", "all-skipped", "skipped-suite", "failing-todo"],
)
def test_a_run_that_proves_nothing_is_rejected(tmp_path: Path, body: str) -> None:
    suite = tmp_path / "hollow.test.js"
    suite.write_text(body, encoding="utf-8")
    result = runSuite(requireNode(), suite)
    assert result.returncode == 0, result.stdout
    assert tapProblems(suite.name, result.stdout) != [], result.stdout


def test_every_node_suite_has_a_runner() -> None:
    assert unrunSuites(TESTS, SUITES) == [], "add each to SUITES in tests/test_node_suites.py"
    assert [suite for suite in SUITES if not (TESTS / suite).is_file()] == []
    assert set(PLAINSCRIPTS) <= set(SUITES)


def test_a_new_suite_nothing_runs_is_reported(tmp_path: Path) -> None:
    for name in (
        "fixtures/helper.js",
        "listed.test.js",
        "wrapped.test.js",
        "deep/wrapped.test.js",
        "deep/fixtures/nested.test.js",
        "mentioned.test.mjs",
        "upper.test.JS",
        "typed.test.ts",
        "view.test.tsx",
        "view.test.jsx",
    ):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("", encoding="utf-8")
    (tmp_path / "test_wrapped_node.py").write_text('run([node, "--test", "wrapped.test.js"])\n', encoding="utf-8")
    (tmp_path / "test_other.py").write_text('"""tests/mentioned.test.mjs shares this matrix."""\n', encoding="utf-8")
    assert unrunSuites(tmp_path, ("listed.test.js",)) == [
        "deep/fixtures/nested.test.js",
        "deep/wrapped.test.js",
        "mentioned.test.mjs",
        "typed.test.ts",
        "upper.test.JS",
        "view.test.jsx",
        "view.test.tsx",
    ]
