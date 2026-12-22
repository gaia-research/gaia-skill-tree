"""Run the DOM-construction markup-safety Node suite under pytest so CI executes it.

CI runs `pytest tests/`; nothing else invokes `node --test` for this file.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


def test_html_sinks_dom_node_suite() -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is required for the DOM markup-safety suite")
    result = subprocess.run(
        [node, "--test", str(ROOT / "tests" / "html-sinks-dom.test.js")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert result.returncode == 0, result.stdout[-4000:] + result.stderr[-2000:]
