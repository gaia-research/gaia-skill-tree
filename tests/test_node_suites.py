"""Run the Node suites under tests/ that have no wrapper of their own.

CI runs `pytest tests/` and nothing else runs `node --test` on these files. A new
suite goes in SUITES, or gets a pytest module of its own that names it and passes
`--test`; a JavaScript helper that is not a suite goes in tests/fixtures/.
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
    "hud-lens-routing.test.js",
    "leaderboard-safety.test.js",
    "plaque-specimen-share.test.js",
    "report-challenge-line.test.js",
    "share-bundle-security.test.js",
    "test_tm_frontend_parity.js",
)


def unrunSuites(tests: Path, listed: tuple[str, ...]) -> list[str]:
    """JavaScript files under *tests* that neither *listed* nor a pytest module runs."""
    wrappers = [
        text
        for text in (path.read_text(encoding="utf-8") for path in tests.rglob("test_*.py") if path.name != Path(__file__).name)
        if '"--test"' in text
    ]
    unrun = []
    for path in tests.rglob("*"):
        relative = path.relative_to(tests)
        if path.suffix not in (".js", ".mjs", ".cjs") or {"fixtures", "node_modules"} & set(relative.parts):
            continue
        named = re.compile(rf"""["'/]{re.escape(path.name)}["']""")
        if relative.as_posix() not in listed and not any(named.search(text) for text in wrappers):
            unrun.append(relative.as_posix())
    return sorted(unrun)


@pytest.mark.parametrize("suite", SUITES)
def test_node_suite(suite: str) -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is required for the Node suites")
    # The parity suite calls python3; give it the interpreter running these tests.
    path = os.pathsep.join((str(Path(sys.executable).parent), os.environ.get("PATH", "")))
    result = subprocess.run(
        [node, "--test", str(TESTS / suite)],
        cwd=ROOT,
        env={**os.environ, "PATH": path},
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert result.returncode == 0, result.stdout[-4000:] + result.stderr[-2000:]


def test_every_node_suite_has_a_runner() -> None:
    assert unrunSuites(TESTS, SUITES) == [], "add each to SUITES in tests/test_node_suites.py"
    assert [suite for suite in SUITES if not (TESTS / suite).is_file()] == []


def test_a_new_suite_nothing_runs_is_reported(tmp_path: Path) -> None:
    (tmp_path / "fixtures").mkdir()
    for name in ("fixtures/helper.js", "listed.test.js", "wrapped.test.js", "forgotten.test.js", "mentioned.test.mjs"):
        (tmp_path / name).write_text("", encoding="utf-8")
    (tmp_path / "test_wrapped_node.py").write_text('run([node, "--test", "wrapped.test.js"])\n', encoding="utf-8")
    (tmp_path / "test_other.py").write_text('"""tests/mentioned.test.mjs shares this matrix."""\n', encoding="utf-8")
    assert unrunSuites(tmp_path, ("listed.test.js",)) == ["forgotten.test.js", "mentioned.test.mjs"]
