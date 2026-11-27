"""Tests for scripts/trace_timeline.py supersession of reconciliation placeholders.

Regression for the duplicate-demotion shape (martin-stepanoski/nielsen-heuristics-audit):
a synthesized "Reconciled to current registry level ..." placeholder was written
before the registry node documented its 3★→1★ demotion; once the documented
event was backfilled, the tree carried two 3★→1★ transitions.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "trace_timeline", REPO / "scripts" / "trace_timeline.py")
tt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tt)

SKILL = "alice/audit"
PLACEHOLDER = ("Reconciled to current registry level 1★ "
               "(registry-side recalibration; no source event recorded).")


def _setup(tmp_path, monkeypatch, timeline, registryLevel="2★", mdEvents=None):
    named = tmp_path / "registry" / "named"
    (named / "alice").mkdir(parents=True)
    events = mdEvents if mdEvents is not None else [
        ("2026-09-09T20:31:08Z", "demote", "Calibrated level from 3★ to 1★"),
        ("2026-11-24T10:30:38Z", "rank_up", "Calibrated level from 1★ to 2★"),
    ]
    body = "".join(
        f"- timestamp: '{ts}'\n  action: {act}\n  details: {det}\n"
        for ts, act, det in events)
    (named / "alice" / "audit.md").write_text(
        f"---\nid: {SKILL}\nupdatedAt: '2026-11-24T10:30:38Z'\n"
        f"timeline:\n{body}---\nbody\n", encoding="utf-8")
    index = tmp_path / "registry" / "named-skills.json"
    index.write_text(json.dumps({
        "buckets": {"named": [{"id": SKILL, "level": registryLevel}]},
        "awaitingClassification": []}), encoding="utf-8")
    treeDir = tmp_path / "skill-trees" / "alice"
    treeDir.mkdir(parents=True)
    treePath = treeDir / "skill-tree.json"
    treePath.write_text(json.dumps({
        "userId": "alice",
        "unlockedSkills": [{"skillId": SKILL, "level": registryLevel,
                            "levelHistory": []}],
        "timeline": timeline}), encoding="utf-8")
    monkeypatch.setattr(tt, "NAMED_JSON", index)
    monkeypatch.setattr(tt, "NAMED_DIR", named)
    monkeypatch.setattr(tt, "TREES_DIR", tmp_path / "skill-trees")
    return treePath


def _ev(ts, action, prev, new, details):
    return {"timestamp": ts, "action": action, "skillId": SKILL,
            "previousValue": prev, "newValue": new, "details": details}


def _stepanoskiShape():
    return [
        _ev("2026-04-30T00:00:00Z", "register", None, "2★", "Registered"),
        _ev("2026-06-20T06:31:30Z", "rank_up", "2★", "3★", "Level updated"),
        _ev("2026-09-04T00:00:01Z", "demote", "3★", "1★", PLACEHOLDER),
        _ev("2026-09-09T20:31:08Z", "demote", "3★", "1★", "Calibrated level from 3★ to 1★"),
        _ev("2026-11-24T10:30:38Z", "rank_up", "1★", "2★", "Calibrated level from 1★ to 2★"),
    ]


def test_placeholder_superseded_leaves_one_sourced_transition(tmp_path, monkeypatch):
    treePath = _setup(tmp_path, monkeypatch, _stepanoskiShape())
    assert tt.drifting_skills() == [SKILL]

    changed, log = tt.reconcile(SKILL, apply=True)
    assert changed == 1
    assert any("superseded" in line for line in log)

    tree = json.loads(treePath.read_text(encoding="utf-8"))
    events = [e for e in tree["timeline"] if e["skillId"] == SKILL]
    demotes = [e for e in events if e["action"] == "demote"]
    assert [(e["timestamp"], e["previousValue"], e["newValue"]) for e in demotes] == [
        ("2026-09-09T20:31:08Z", "3★", "1★")]
    assert not any("Reconciled" in str(e.get("details")) for e in events)
    # Chain is now consistent: each event starts where the previous one ended.
    for prior, cur in zip(events, events[1:]):
        assert prior["newValue"] == cur["previousValue"]
    entry = tree["unlockedSkills"][0]
    assert entry["level"] == "2★"
    assert [h["level"] for h in entry["levelHistory"]] == ["2★", "3★", "1★", "2★"]
    # Idempotent: nothing further to do.
    assert tt.drifting_skills() == []


def test_dry_run_does_not_write(tmp_path, monkeypatch):
    treePath = _setup(tmp_path, monkeypatch, _stepanoskiShape())
    before = treePath.read_text(encoding="utf-8")
    changed, _ = tt.reconcile(SKILL, apply=False)
    assert changed == 1
    assert treePath.read_text(encoding="utf-8") == before


def test_placeholder_kept_when_registry_does_not_document_it(tmp_path, monkeypatch):
    timeline = [
        _ev("2026-04-30T00:00:00Z", "register", None, "2★", "Registered"),
        _ev("2026-06-20T06:31:30Z", "rank_up", "2★", "3★", "Level updated"),
        _ev("2026-09-04T00:00:01Z", "demote", "3★", "1★", PLACEHOLDER),
    ]
    _setup(tmp_path, monkeypatch, timeline, registryLevel="1★", mdEvents=[])
    changed, _ = tt.reconcile(SKILL, apply=True)
    assert changed == 0


def test_never_removes_events_without_exact_placeholder_text(tmp_path, monkeypatch):
    timeline = _stepanoskiShape()
    timeline[2]["details"] = "Reconciled to current registry level 1★ by a human note."
    _setup(tmp_path, monkeypatch, timeline)
    assert tt.supersededSynth(SKILL, timeline, "2★") == []


def test_repeated_transition_keeps_undocumented_placeholder(tmp_path, monkeypatch):
    """A skill may demote 3★→1★ twice. The earlier documented 3★→1★ must not
    justify removing a later 3★→1★ placeholder that is the only record of the
    second demotion."""
    timeline = [
        _ev("2026-04-30T00:00:00Z", "register", None, "3★", "Registered"),
        _ev("2026-06-01T00:00:00Z", "demote", "3★", "1★", "Calibrated level from 3★ to 1★"),
        _ev("2026-07-01T00:00:00Z", "rank_up", "1★", "3★", "Calibrated level from 1★ to 3★"),
        _ev("2026-09-04T00:00:01Z", "demote", "3★", "1★", PLACEHOLDER),
    ]
    mdEvents = [
        ("2026-06-01T00:00:00Z", "demote", "Calibrated level from 3★ to 1★"),
        ("2026-07-01T00:00:00Z", "rank_up", "Calibrated level from 1★ to 3★"),
    ]
    treePath = _setup(tmp_path, monkeypatch, timeline, registryLevel="1★", mdEvents=mdEvents)
    before = treePath.read_text(encoding="utf-8")
    assert tt.supersededSynth(SKILL, timeline, "1★") == []
    assert tt.drifting_skills() == []
    changed, _ = tt.reconcile(SKILL, apply=True)
    assert changed == 0
    assert treePath.read_text(encoding="utf-8") == before


def test_repeated_transition_removes_only_when_documented_chain_complete(tmp_path, monkeypatch):
    """Same repeated 3★→1★, but now the second demotion is documented too:
    the stale placeholder is redundant and exactly one copy of each real
    demotion remains."""
    timeline = [
        _ev("2026-04-30T00:00:00Z", "register", None, "3★", "Registered"),
        _ev("2026-06-01T00:00:00Z", "demote", "3★", "1★", "Calibrated level from 3★ to 1★"),
        _ev("2026-07-01T00:00:00Z", "rank_up", "1★", "3★", "Calibrated level from 1★ to 3★"),
        _ev("2026-09-04T00:00:01Z", "demote", "3★", "1★", PLACEHOLDER),
        _ev("2026-09-09T00:00:00Z", "demote", "3★", "1★", "Calibrated level from 3★ to 1★"),
    ]
    mdEvents = [
        ("2026-06-01T00:00:00Z", "demote", "Calibrated level from 3★ to 1★"),
        ("2026-07-01T00:00:00Z", "rank_up", "Calibrated level from 1★ to 3★"),
        ("2026-09-09T00:00:00Z", "demote", "Calibrated level from 3★ to 1★"),
    ]
    treePath = _setup(tmp_path, monkeypatch, timeline, registryLevel="1★", mdEvents=mdEvents)
    tt.reconcile(SKILL, apply=True)
    tree = json.loads(treePath.read_text(encoding="utf-8"))
    demotes = [e["timestamp"] for e in tree["timeline"] if e["action"] == "demote"]
    assert demotes == ["2026-06-01T00:00:00Z", "2026-09-09T00:00:00Z"]


def test_older_missing_event_does_not_hide_later_existing_event(tmp_path, monkeypatch):
    """Backfilling an older registry demotion must judge 'reached' from the
    combined sorted run, so the already-present later 1★→2★ is not duplicated
    by a spurious reconciliation."""
    timeline = [
        _ev("2026-04-30T00:00:00Z", "register", None, "2★", "Registered"),
        _ev("2026-06-20T06:31:30Z", "rank_up", "2★", "3★", "Level updated"),
        _ev("2026-11-24T10:30:38Z", "rank_up", "1★", "2★", "Calibrated level from 1★ to 2★"),
    ]
    treePath = _setup(tmp_path, monkeypatch, timeline)
    changed, log = tt.reconcile(SKILL, apply=True)
    assert changed == 1
    assert not any("reconciled" in line for line in log)
    tree = json.loads(treePath.read_text(encoding="utf-8"))
    events = [e for e in tree["timeline"] if e["skillId"] == SKILL]
    assert [(e["timestamp"], e["previousValue"], e["newValue"]) for e in events[-2:]] == [
        ("2026-09-09T20:31:08Z", "3★", "1★"),
        ("2026-11-24T10:30:38Z", "1★", "2★")]
    assert not any("Reconciled" in str(e.get("details")) for e in events)
    assert tt.drifting_skills() == []
