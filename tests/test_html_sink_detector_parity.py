"""The CI guard and the steward sensor must watch the same HTML-parsing APIs.

They share no code (the guard is a standalone script), so this test compares them.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from gaia_cli.steward import sensors_security

ROOT = Path(__file__).resolve().parents[1]
APIS = ("createContextualFragment", "setHTMLUnsafe", "parseHTMLUnsafe")

DYNAMIC = [
    "const f = range.createContextualFragment(markup);",
    "range.createContextualFragment(`<b>${name}</b>`);",
    "document.createRange().createContextualFragment('<b>' + name);",
    "el.setHTMLUnsafe(markup);",
    "el?.setHTMLUnsafe(build(data));",
    "el.shadowRoot.setHTMLUnsafe?.(markup);",
    "const doc = Document.parseHTMLUnsafe(markup);",
    "range.createContextualFragment(",
]
QUIET = [
    "range.createContextualFragment('<hr>');",
    'el.setHTMLUnsafe("<p>static, with ) and ,</p>");',
    "Document.parseHTMLUnsafe(`<p>static</p>`);",
    "const doc = new DOMParser().parseFromString(source, 'text/html');",
    "// el.setHTMLUnsafe(markup);",
]


def loadGuard():
    spec = importlib.util.spec_from_file_location("htmlSinkGuard", ROOT / "scripts/check_html_sinks.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sensorFindings(source: str) -> list[dict]:
    return sensors_security.BrowserSinkSensor()._findings(source)


def test_both_detectors_name_the_same_call_sinks() -> None:
    guard = loadGuard()
    assert tuple(guard.CALL_SINK_APIS) == APIS
    assert sensors_security._HTML_CALL_SINKS == APIS


@pytest.mark.parametrize("line", DYNAMIC)
def test_a_dynamic_call_is_reported_by_both(line: str) -> None:
    assert list(loadGuard().scanLine(line)), "guard missed it"
    assert [item["pattern"] for item in sensorFindings(line)][0] in APIS


@pytest.mark.parametrize("line", QUIET)
def test_static_comment_and_inert_parser_are_reported_by_neither(line: str) -> None:
    assert not list(loadGuard().scanLine(line))
    assert sensorFindings(line) == []


def test_the_audited_marker_speaks_for_the_new_sinks() -> None:
    line = "el.setHTMLUnsafe(markup); // gaia-html-sink-ok: build-time constant"
    assert not list(loadGuard().scanLine(line))
    assert sensorFindings(line)[0]["acknowledged"] is True
