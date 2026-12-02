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
    # A candidate alone is not drift: batch runs must not churn on it.
    assert tt.drifting_skills() == []
    assert [c[0] for c in tt.supersessionCandidates()] == [SKILL]

    changed, log = tt.reconcile(SKILL, apply=True, supersede=True)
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
    changed, _ = tt.reconcile(SKILL, apply=False, supersede=True)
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
    tt.reconcile(SKILL, apply=True, supersede=True)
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


def test_full_undocumented_repeated_cycle_keeps_both_placeholders(tmp_path, monkeypatch):
    """Documented chain: 3★ -> 1★ -> 3★. A later, real 3★->1★->3★ cycle is
    recorded only by two placeholders. Both pairs match earlier documented
    events and the documented chain ends at the current 3★, but neither
    placeholder sits in its documented event's slot, so both are kept."""
    timeline = [
        _ev("2026-04-30T00:00:00Z", "register", None, "3★", "Registered"),
        _ev("2026-06-01T00:00:00Z", "demote", "3★", "1★", "Calibrated level from 3★ to 1★"),
        _ev("2026-07-01T00:00:00Z", "rank_up", "1★", "3★", "Calibrated level from 1★ to 3★"),
        _ev("2026-09-04T00:00:01Z", "demote", "3★", "1★", PLACEHOLDER),
        _ev("2026-09-04T00:00:02Z", "rank_up", "1★", "3★",
            "Reconciled to current registry level 3★ "
            "(registry-side recalibration; no source event recorded)."),
    ]
    mdEvents = [
        ("2026-06-01T00:00:00Z", "demote", "Calibrated level from 3★ to 1★"),
        ("2026-07-01T00:00:00Z", "rank_up", "Calibrated level from 1★ to 3★"),
    ]
    treePath = _setup(tmp_path, monkeypatch, timeline, registryLevel="3★", mdEvents=mdEvents)
    before = treePath.read_text(encoding="utf-8")
    assert tt.supersededSynth(SKILL, timeline, "3★") == []
    for flag in (False, True):
        changed, _ = tt.reconcile(SKILL, apply=True, supersede=flag)
        assert changed == 0
        assert treePath.read_text(encoding="utf-8") == before


def test_same_timestamp_placeholder_does_not_suppress_registry_backfill(tmp_path, monkeypatch):
    """A placeholder sharing timestamp+action with its registry event is
    superseded AND the registry event is backfilled in its place."""
    ts = "2026-09-09T20:31:08Z"
    timeline = [
        _ev("2026-04-30T00:00:00Z", "register", None, "2★", "Registered"),
        _ev("2026-06-20T06:31:30Z", "rank_up", "2★", "3★", "Level updated"),
        _ev(ts, "demote", "3★", "1★", PLACEHOLDER),
        _ev("2026-11-24T10:30:38Z", "rank_up", "1★", "2★", "Calibrated level from 1★ to 2★"),
    ]
    treePath = _setup(tmp_path, monkeypatch, timeline)
    changed, _ = tt.reconcile(SKILL, apply=True, supersede=True)
    assert changed == 2  # one placeholder removed, one registry event added
    tree = json.loads(treePath.read_text(encoding="utf-8"))
    events = [e for e in tree["timeline"] if e["skillId"] == SKILL]
    at = [e for e in events if e["timestamp"] == ts]
    assert [(e["action"], e["details"]) for e in at] == [
        ("demote", "Calibrated level from 3★ to 1★")]
    for prior, cur in zip(events, events[1:]):
        assert prior["newValue"] == cur["previousValue"]
    assert tt.drifting_skills() == []


def test_two_placeholders_claiming_one_event_are_both_kept(tmp_path, monkeypatch):
    """pexp13 shape: more placeholders than documented events. One-to-one
    pairing cannot prove them redundant, so none is removed."""
    timeline = [
        _ev("2026-04-30T00:00:00Z", "register", None, "2★", "Registered"),
        _ev("2026-06-20T06:31:35Z", "rank_up", "2★", "4★", "Level updated"),
        _ev("2026-07-30T22:36:49Z", "rank_up", "1★", "4★", "Calibrated level from 1★ to 4★"),
        _ev("2026-07-31T00:00:01Z", "demote", "4★", "1★",
            "Reconciled to current registry level 1★ "
            "(registry-side recalibration; no source event recorded)."),
        _ev("2026-08-01T02:48:27Z", "demote", "4★", "1★", "Calibrated level from 4★ to 1★"),
        _ev("2026-08-01T02:48:29Z", "demote", "4★", "1★",
            "Reconciled to current registry level 1★ "
            "(registry-side recalibration; no source event recorded)."),
    ]
    mdEvents = [
        ("2026-07-30T22:36:49Z", "rank_up", "Calibrated level from 1★ to 4★"),
        ("2026-08-01T02:48:27Z", "demote", "Calibrated level from 4★ to 1★"),
    ]
    _setup(tmp_path, monkeypatch, timeline, registryLevel="1★", mdEvents=mdEvents)
    assert tt.supersededSynth(SKILL, timeline, "1★") == []


def test_missing_previous_value_on_relied_neighbour_keeps_placeholder(tmp_path, monkeypatch):
    timeline = _stepanoskiShape()
    timeline[4]["previousValue"] = None  # the following neighbour states no start level
    _setup(tmp_path, monkeypatch, timeline)
    assert tt.supersededSynth(SKILL, timeline, "2★") == []


def test_chain_guard_rejects_missing_previous_value():
    events = [{"newValue": "2★"}, {"newValue": "3★"}]
    assert tt._chainHolds(events, "3★") is False
    events[1]["previousValue"] = "2★"
    assert tt._chainHolds(events, "3★") is True


# ---------------------------------------------------------------------------
# Opt-in supersession (Terra r3): chronology + chain continuity cannot prove
# provenance, so removal needs an explicit per-skill --supersede.
# ---------------------------------------------------------------------------

def _terraR3(tmp_path, monkeypatch):
    """Registered 3★; registry records a 3★->1★; an undocumented 1★->3★ has no
    event at all; then a 3★->1★ placeholder is the SOLE record of the second
    demotion. The registry demotion is not on the tree yet."""
    timeline = [
        _ev("2026-04-30T00:00:00Z", "register", None, "3★", "Registered"),
        _ev("2026-09-04T00:00:01Z", "demote", "3★", "1★", PLACEHOLDER),
    ]
    mdEvents = [("2026-06-01T00:00:00Z", "demote", "Calibrated level from 3★ to 1★")]
    treePath = _setup(tmp_path, monkeypatch, timeline, registryLevel="1★", mdEvents=mdEvents)
    return treePath


def test_default_run_keeps_placeholder_and_reports_candidate(tmp_path, monkeypatch):
    treePath = _terraR3(tmp_path, monkeypatch)
    before = treePath.read_text(encoding="utf-8")
    # The guard agrees (same slot, one-to-one, chain ends at 1★) ...
    assert len(tt.supersededSynth(SKILL, json.loads(before)["timeline"], "1★")) == 1
    # ... but a default run never acts on it: nothing removed, and the paired
    # registry event is held back rather than written beside its placeholder.
    changed, log = tt.reconcile(SKILL, apply=True)
    assert changed == 0
    assert any("supersession candidate (needs review)" in line for line in log)
    assert treePath.read_text(encoding="utf-8") == before
    assert tt.drifting_skills() == []
    assert [(c[0], c[1]["timestamp"], c[2]["timestamp"])
            for c in tt.supersessionCandidates()] == [
        (SKILL, "2026-09-04T00:00:01Z", "2026-06-01T00:00:00Z")]


def test_all_mode_never_removes_and_lists_candidates(tmp_path, monkeypatch, capsys):
    treePath = _terraR3(tmp_path, monkeypatch)
    before = treePath.read_text(encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["trace_timeline.py", "--all", "--apply"])
    assert tt.main() == 0
    out = capsys.readouterr().out
    assert "Supersession candidates (needs review)" in out
    assert SKILL in out
    assert treePath.read_text(encoding="utf-8") == before


def test_supersede_flag_names_the_skill_and_removes_when_guard_agrees(tmp_path, monkeypatch, capsys):
    treePath = _terraR3(tmp_path, monkeypatch)
    monkeypatch.setattr("sys.argv", ["trace_timeline.py", "--supersede", SKILL, "--apply"])
    assert tt.main() == 0
    assert "superseded by reviewed --supersede" in capsys.readouterr().out
    tree = json.loads(treePath.read_text(encoding="utf-8"))
    events = [e for e in tree["timeline"] if e["skillId"] == SKILL]
    assert [(e["timestamp"], e["action"]) for e in events] == [
        ("2026-04-30T00:00:00Z", "register"), ("2026-06-01T00:00:00Z", "demote")]
    assert tt.supersessionCandidates() == []


def test_supersede_other_skill_does_not_touch_this_one(tmp_path, monkeypatch):
    treePath = _terraR3(tmp_path, monkeypatch)
    before = treePath.read_text(encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["trace_timeline.py", "--all", "--apply",
                                     "--supersede", "alice/other"])
    tt.main()
    assert treePath.read_text(encoding="utf-8") == before


def test_supersede_refuses_when_guard_disagrees(tmp_path, monkeypatch):
    """The flag is the provenance decision, not a bypass: an unsafe pair
    (missing previousValue on the following neighbour) is still kept."""
    timeline = _stepanoskiShape()
    timeline[4]["previousValue"] = None
    treePath = _setup(tmp_path, monkeypatch, timeline)
    before = treePath.read_text(encoding="utf-8")
    changed, log = tt.reconcile(SKILL, apply=True, supersede=True)
    assert changed == 0
    assert any("guard approved no pair" in line for line in log)
    assert treePath.read_text(encoding="utf-8") == before


def test_held_twin_survives_guard_failure_after_registry_level_change(tmp_path, monkeypatch, capsys):
    """Terra final P1: a candidate skill whose registry level later changes makes
    the guard fail. A default --all --apply must still keep the placeholder AND
    must not append its paired registry event (the original duplicate); the rest
    of the drift is handled by a reconciliation."""
    timeline = [
        _ev("2026-04-30T00:00:00Z", "register", None, "3★", "Registered"),
        _ev("2026-09-04T00:00:01Z", "demote", "3★", "1★", PLACEHOLDER),
    ]
    mdEvents = [("2026-06-01T00:00:00Z", "demote", "Calibrated level from 3★ to 1★")]
    treePath = _setup(tmp_path, monkeypatch, timeline, registryLevel="4★", mdEvents=mdEvents)
    # The guard no longer agrees (chain ends at 1★, registry says 4★).
    assert tt.supersededSynth(SKILL, timeline, "4★") == []
    monkeypatch.setattr("sys.argv", ["trace_timeline.py", "--all", "--apply"])
    assert tt.main() == 0
    assert "held: possible duplicate of placeholder" in capsys.readouterr().out
    tree = json.loads(treePath.read_text(encoding="utf-8"))
    events = [e for e in tree["timeline"] if e["skillId"] == SKILL]
    assert not any(e["timestamp"] == "2026-06-01T00:00:00Z" for e in events)
    assert any(e.get("details") == PLACEHOLDER for e in events)
    assert [(e["previousValue"], e["newValue"]) for e in events[1:]] == [
        ("3★", "1★"), ("1★", "4★")]
    for prior, cur in zip(events, events[1:]):
        assert prior["newValue"] == cur["previousValue"]
    assert tree["unlockedSkills"][0]["level"] == "4★"


def test_unrelated_registry_event_is_still_backfilled_beside_a_placeholder(tmp_path, monkeypatch):
    """The hold is only for a possible twin (same prev->new pair); a different
    registry event is backfilled as before."""
    timeline = [
        _ev("2026-04-30T00:00:00Z", "register", None, "3★", "Registered"),
        _ev("2026-09-04T00:00:01Z", "demote", "3★", "1★", PLACEHOLDER),
    ]
    mdEvents = [("2026-05-01T00:00:00Z", "rank_up", "Calibrated level from 2★ to 3★")]
    treePath = _setup(tmp_path, monkeypatch, timeline, registryLevel="1★", mdEvents=mdEvents)
    changed, _ = tt.reconcile(SKILL, apply=True)
    assert changed == 1
    tree = json.loads(treePath.read_text(encoding="utf-8"))
    assert any(e["timestamp"] == "2026-05-01T00:00:00Z" for e in tree["timeline"])


def test_approved_replacement_is_exempt_from_twin_hold_of_other_same_pair_placeholder(
        tmp_path, monkeypatch, capsys):
    """workflow-skill-creator shape: two placeholders share the 4★->3★ pair. The
    Oct placeholder is guard-approved against the Nov registry event; the older
    Jul placeholder stays. The Nov event must be appended in place of the removed
    placeholder, not held back by the Jul one, and nothing new is synthesized."""
    note = ("Reconciled to current registry level 3★ "
            "(registry-side recalibration; no source event recorded).")
    timeline = [
        _ev("2026-04-30T00:00:00Z", "register", None, "4★", "Registered"),
        _ev("2026-07-16T00:00:01Z", "demote", "4★", "3★", note),
        _ev("2026-07-30T22:37:34Z", "rank_up", "3★", "4★", "Calibrated level from 3★ to 4★"),
        _ev("2026-10-30T00:00:01Z", "demote", "4★", "3★", note),
    ]
    mdEvents = [
        ("2026-07-30T22:37:34Z", "rank_up", "Calibrated level from 3★ to 4★"),
        ("2026-11-06T22:41:33Z", "demote", "Calibrated level from 4★ to 3★"),
    ]
    treePath = _setup(tmp_path, monkeypatch, timeline, registryLevel="3★", mdEvents=mdEvents)
    pairs = tt.supersessionPairs(SKILL, timeline, "3★")
    assert [(p["timestamp"], d["timestamp"]) for p, d in pairs] == [
        ("2026-10-30T00:00:01Z", "2026-11-06T22:41:33Z")]

    # Default run: both placeholders kept, Nov event held, nothing changes.
    before = treePath.read_text(encoding="utf-8")
    assert tt.reconcile(SKILL, apply=True)[0] == 0
    assert treePath.read_text(encoding="utf-8") == before

    monkeypatch.setattr("sys.argv", ["trace_timeline.py", "--supersede", SKILL, "--apply"])
    assert tt.main() == 0
    assert "held:" not in capsys.readouterr().out
    tree = json.loads(treePath.read_text(encoding="utf-8"))
    events = [e for e in tree["timeline"] if e["skillId"] == SKILL]
    assert [(e["timestamp"], e["previousValue"], e["newValue"]) for e in events] == [
        ("2026-04-30T00:00:00Z", None, "4★"),
        ("2026-07-16T00:00:01Z", "4★", "3★"),          # older placeholder kept
        ("2026-07-30T22:37:34Z", "3★", "4★"),
        ("2026-11-06T22:41:33Z", "4★", "3★")]          # appended in place of the Oct one
    assert not any(e["timestamp"] >= "2026-11-07" for e in events)  # nothing synthesized
    assert events[-1]["details"] == "Calibrated level from 4★ to 3★"
    for prior, cur in zip(events, events[1:]):
        assert prior["newValue"] == cur["previousValue"] or cur["previousValue"] is None
