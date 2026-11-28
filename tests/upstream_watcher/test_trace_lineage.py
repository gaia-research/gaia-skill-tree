"""Upstream trace ledger (F9): Jev as a lineage tie-breaker. No network, no spend.

Offline runs use ``JevClient(live=False)``. The advisory cases use the real ``JevClient`` with an injected
transport, a fake key and a budget ledger in ``tmp_path``: the client validates and caches the answer exactly as it
would a live one, and no HTTP call leaves the process.
"""

from __future__ import annotations

import json

import pytest

from gaia_cli.jev import MAX_REQUEST_BYTES, PINNED_MODEL, JevClient
from scripts.upstream_watcher.trace_classify import AUTO, HOLD
from scripts.upstream_watcher.trace_lineage import LINEAGE_CHOICES, advise, lineage_packet, requestBytes
from tests.upstream_watcher.tracekit import row, run


def fakeJev(choice: str, confidence: float, calls: list):
    """A Jev transport answering ``lineage`` with ``choice`` at ``confidence`` (``successor``: none)."""

    def answer(criteria: dict, pick: str, conf: float) -> dict:
        others = [k for k in criteria if k != pick]
        rest = (1.0 - conf) / len(others) if others else 0.0
        probs = {k: (conf if k == pick else rest) for k in criteria}
        return {"type": "choice", "choice": pick, "confidence": conf, "probabilities": probs}

    def transport(url, headers, body, timeout):
        request = json.loads(body)
        calls.append(request)
        answers = {}
        for qid, question in request["questions"].items():
            if qid == "lineage":
                answers[qid] = answer(question["criteria"], choice, confidence)
            else:
                answers[qid] = answer(question["criteria"], "none", confidence)
        payload = {"model": PINNED_MODEL, "usage": {"input_tokens": 800, "output_tokens": 0}, "answers": answers}
        return 200, json.dumps(payload).encode("utf-8")

    return transport


@pytest.fixture
def liveFake(tmp_path, monkeypatch):
    monkeypatch.setenv("TYPESAFE_API_KEY", "test-not-a-key")

    def make(choice, confidence):
        calls: list = []
        client = JevClient(tmp_path / f"jev-{choice}-{confidence}", live=True, transport=fakeJev(choice, confidence, calls))
        client.initializeBudget()
        return client, calls

    return make


def test_offline_returns_luna_fallback_with_lineage_questions(tmp_path):
    rows, _, _ = run("resolving-merge-conflicts")
    advise(rows, JevClient(tmp_path / "jev", live=False))
    item = row(rows, "mattpocock/resolving-merge-conflicts")
    assert item["advisory"] is None
    assert item["handoff"]["reason"] == "dry_run"
    assert item["handoff"]["agent"] == "worker-luna-high"
    assert set(item["handoff"]["questions"]["lineage"]["criteria"]) == set(LINEAGE_CHOICES)
    assert item["handoff"]["context"]["removalCommit"]["sha"].startswith("daa01d8aa")
    assert item["autonomy"] == HOLD


def test_packet_under_12kb():
    rows, _, _ = run("ubiquitous-language")
    item = row(rows, "mattpocock/ubiquitous-language")
    item["lineage"]["oldDescription"] = "d" * 5000
    item["lineage"]["changesetLines"] = ["ubiquitous-language " + "x" * 3000] * 10
    item["lineage"]["candidates"] = [{"path": f"skills/c{n}/SKILL.md", "name": "n" * 500, "description": "z" * 4000}
                                     for n in range(12)]
    state, questions = lineage_packet(item)
    assert requestBytes(state, questions) <= MAX_REQUEST_BYTES
    assert len(state["candidates"]) <= 5 and len(state["oldDescription"]) <= 400
    assert sum(len(line) for line in state["changesetLines"]) <= 1200
    assert set(questions) == {"lineage", "successor"} and "none" in questions["successor"]["criteria"]


def test_jev_cannot_raise_autonomy(liveFake):
    rows, _, _ = run("ubiquitous-language")
    item = row(rows, "mattpocock/ubiquitous-language")
    assert item["autonomy"] == HOLD
    client, calls = liveFake("replaced_by_candidate", 0.95)
    advise(rows, client)
    assert calls, "the fake transport must have been consulted"
    assert item["advisory"]["choice"] == "replaced_by_candidate"
    assert item["autonomy"] == HOLD
    assert item["proposal"]["held"] is True


def test_jev_disagreement_lowers_proven_rename(liveFake):
    rows, _, _ = run("diagnose-renamed")
    item = row(rows, "mattpocock/diagnose")
    assert item["autonomy"] == AUTO and item["tier"] == "proven"
    client, _ = liveFake("retired_no_successor", 0.9)
    advise(rows, client)
    assert item["advisory"]["choice"] == "retired_no_successor"
    assert item["advisoryLowered"] is True
    assert item["autonomy"] == HOLD and item["proposal"]["held"] is True


def test_low_confidence_routes_to_luna(liveFake):
    rows, _, _ = run("resolving-merge-conflicts")
    item = row(rows, "mattpocock/resolving-merge-conflicts")
    client, calls = liveFake("retired_no_successor", 0.6)
    advise(rows, client)
    assert calls
    assert item["advisory"] is None
    assert item["handoff"]["reason"] == "low_confidence"
    assert item["handoff"]["agent"] == "worker-luna-high"
    assert item["autonomy"] == HOLD
