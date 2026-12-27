"""Regression for #2636: the meta-sweep must surface leftover template text.

`gaia dev add` writes a stub body ("Add installation instructions here."). The
sweep compared the whole body with that stub, so a skill that gained any other
text while keeping the placeholder line was no longer reported.
"""

from __future__ import annotations

import inspect
import os
import sys

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
sys.path.insert(0, os.path.join(REPO_ROOT, "scripts"))

from gaia_cli.commands.dev import build  # noqa: E402
from run_meta_sweep import PLACEHOLDER_LINE, placeholderBodyFindings  # noqa: E402

STUB = "Skill documentation body is an empty scaffold stub"
LEFTOVER = "still holds the template placeholder line"


def sweep(body):
    named = {"a/x": {"meta": {"id": "a/x"}, "body": body, "path": "registry/named/a/x.md"}}
    return placeholderBodyFindings(named)


@pytest.mark.parametrize("body", [
    "",
    "## Installation\nAdd installation instructions here.",
    "## Installation\n\nAdd installation instructions here.",
    "\n\n  ## Installation\n\n  Add installation instructions here.  \n\n",
    "## Installation",
])
def test_stub_or_empty_body_is_flagged(body):
    finding, = sweep(body)
    assert finding["target"] == "a/x"
    assert finding["priority"] == "P3"
    assert finding["sources"] == ["registry/named/a/x.md"]
    assert STUB in finding["reason"]


@pytest.mark.parametrize("body", [
    "## Overview\nDoes a thing.\n\n## Installation\nAdd installation instructions here.",
    "## Installation\nAdd installation instructions here.\n\n## Usage\nRun it.",
])
def test_placeholder_line_beside_real_text_is_flagged(body):
    finding, = sweep(body)
    assert LEFTOVER in finding["reason"]
    assert finding["priority"] == "P3"


@pytest.mark.parametrize("body", [
    "## Overview\nDoes a thing.\n\n## Installation\nnpx skills add a/x",
    'Refuses bodies that say "Add installation instructions here." in a review.',
])
def test_real_or_quoting_body_is_not_flagged(body):
    assert sweep(body) == []


def test_placeholder_matches_the_line_the_cli_writes():
    assert PLACEHOLDER_LINE in inspect.getsource(build)
