"""FD-05 only reconciles the proven cross-repository comparison for closed #1796."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from gaia_cli.steward.issuehygiene.questions import loadIssueDecisions, loadRepointDecisions
from gaia_cli.steward.issuehygiene.sensor import reconcileCensus
from tests.steward.issuehygiene.test_b_reconcile import NOW, childRow, item, policyFor, skill, umbrellaRow, writeNamed
from tests.steward.issuehygiene.test_closed_umbrella_disposition import censusOf, closeoutNotes, closedUmbrella

DECISION = Path("founder/steward/decisions/steward-issue-1796-intentional-repoint.json")
ROOT = Path(__file__).resolve().parents[3]
AGENTDB = "ruvnet/agentdb"
AT = "2026-11-15T18:09:39Z"
SYNC = {
    "timestamp": AT,
    "action": "upstream_synced",
    "contributor": "mbtiongson1",
    "previousValue": "ruvnet/ruflo@v3.67.0",
    "newValue": "ruvnet/agentdb@v3.10.0",
    "details": (
        "repointed from ruvnet/ruflo@v3.67.0 (https://github.com/ruvnet/ruflo/releases/tag/v3.67.0) "
        "to ruvnet/agentdb@v3.10.0; synced from https://github.com/ruvnet/agentdb/releases/tag/v3.10.0"
    ),
}
VERSION_DRIFT = "registry-behind-closure:registry=v3.10.0,umbrella=v3.41.2"


def recordAt(root, timeline=None, upstream=None, linkRepo=AGENTDB):
    upstreamBlock = {
        "repo": AGENTDB, "version": "v3.10.0", "syncedAt": AT,
        "sourceUrl": "https://github.com/ruvnet/agentdb/releases/tag/v3.10.0",
        **(upstream or {}),
    }
    writeNamed(root, AGENTDB, skill(
        AGENTDB, github=f"https://github.com/{linkRepo}/blob/main/README.md",
        extra=yaml.safe_dump({
            "upstream": upstreamBlock,
            "timeline": [SYNC, {"action": "note", "timestamp": "2026-11-15T18:09:53Z"}] if timeline is None else timeline,
        }),
    ))


def decide(root, **changes):
    record = json.loads((ROOT / DECISION).read_text(encoding="utf-8"))
    path = root / DECISION
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({**record, **changes}), encoding="utf-8")
    return path


def rufloClosure(number=1796, version="v3.41.2", title=None):
    row = umbrellaRow(number, AGENTDB, version, title=title or "[upstream] ruvnet/ruflo → v3.41.2")
    return {**row, "state": "closed", "stateReason": "completed", "closedAt": "2026-09-12T12:30:12Z"}


def scan(root, closed=None, openRows=(), repo="gaia-research/gaia-skill-tree"):
    census = censusOf(openRows, history=[rufloClosure()] if closed is None else closed)
    census.document["repo"] = repo
    return reconcileCensus(census, root, policyFor(), NOW)


def test_only_the_exact_version_discrepancy_is_removed(tmp_path):
    recordAt(tmp_path)
    hyperframes = "heygen-com/hyperframes"
    openRows = [
        childRow(1996, "heygen-com/hyperframes-studio", f"https://github.com/{hyperframes}/blob/main/SKILL.md", parent=1823),
        umbrellaRow(2020, "obra/superpowers", "v7.0.1", title="[upstream] obra/other → v7.0.1"),
    ]
    closed = [rufloClosure(), closedUmbrella(1823, skillId=hyperframes), rufloClosure(number=1800, version="v3.42.4")]
    before = scan(tmp_path, closed, openRows)
    discrepancies = before["closeoutDiscrepancies"]
    assert [r["umbrella"] for r in discrepancies] == [1796, 1800, 1823]
    assert discrepancies[0]["reasons"] == [VERSION_DRIFT]
    assert before["founderQuestions"]

    decide(tmp_path)
    after = scan(tmp_path, closed, openRows)
    assert after["closeoutDiscrepancies"] == discrepancies[1:]
    for field in ("items", "batches", "founderQuestions", "coverage", "closeoutEvaluation"):
        assert after[field] == before[field]
    assert item(after, 1996)["proposedTransition"]["action"] == "keep"
    [note] = closeoutNotes(after)
    assert note.observed_state["affected"] == [1800, 1823, 1996]


def test_open_child_of_1796_is_not_cleared(tmp_path):
    recordAt(tmp_path)
    decide(tmp_path)
    child = childRow(1797, "ruvnet/pending", "https://github.com/ruvnet/ruflo/blob/main/pending/SKILL.md", parent=1796)
    manifest = scan(tmp_path, openRows=[child])
    [finding] = manifest["closeoutDiscrepancies"]
    assert finding["umbrella"] == 1796
    assert finding["reasons"] == ["unfinished-children:1"]
    assert finding["openChildren"] == [1797]
    assert "closeout-discrepancy:#1796" in item(manifest, 1797)["notProven"]
    assert item(manifest, 1797)["proposedTransition"]["action"] == "keep"


@pytest.mark.parametrize("changes", [
    {"status": "open"}, {"resolution": "approved"}, {"links": []}, {"evidence": []}, {"schemaVersion": "invalid"},
])
def test_unfinalized_or_mismapped_decision_does_not_hide_drift(tmp_path, changes):
    recordAt(tmp_path)
    decide(tmp_path, **changes)
    [finding] = scan(tmp_path)["closeoutDiscrepancies"]
    assert finding["reasons"] == [VERSION_DRIFT]


def test_the_repoint_ruling_is_not_one_of_the_family_locks():
    assert [record["id"] for record in loadRepointDecisions(ROOT)] == [DECISION.stem]
    assert DECISION.stem not in {record["id"] for record in loadIssueDecisions(ROOT)}


def test_malformed_decision_does_not_break_reconciliation(tmp_path):
    recordAt(tmp_path)
    path = decide(tmp_path)
    path.write_text("{", encoding="utf-8")
    [finding] = scan(tmp_path)["closeoutDiscrepancies"]
    assert finding["reasons"] == [VERSION_DRIFT]


@pytest.mark.parametrize("timeline,upstream,linkRepo", [
    ([], {}, AGENTDB),
    ([{**SYNC, "previousValue": "ruvnet/other@v3.67.0"}], {}, AGENTDB),
    ([{**SYNC, "details": "imprecise repoint note"}], {}, AGENTDB),
    ([{**SYNC, "timestamp": "2026-11-16T00:00:00Z", "newValue": "v3.11.0"}, SYNC], {}, AGENTDB),
    ([SYNC, SYNC], {}, AGENTDB),
    (None, {"repo": "ruvnet/ruflo"}, AGENTDB),
    (None, {"version": "v3.11.0"}, AGENTDB),
    (None, {"syncedAt": "2026-11-16T00:00:00Z"}, AGENTDB),
    (None, {"sourceUrl": "https://github.com/ruvnet/ruflo/releases/tag/v3.10.0"}, AGENTDB),
    (None, {}, "ruvnet/ruflo"),
])
def test_old_proof_does_not_cover_changed_registry_state(tmp_path, timeline, upstream, linkRepo):
    recordAt(tmp_path, timeline, upstream, linkRepo)
    decide(tmp_path)
    [finding] = scan(tmp_path)["closeoutDiscrepancies"]
    version = upstream.get("version", "v3.10.0")
    assert finding["reasons"] == [f"registry-behind-closure:registry={version},umbrella=v3.41.2"]


@pytest.mark.parametrize("closed,repo", [
    (rufloClosure(number=1800), "gaia-research/gaia-skill-tree"),
    (rufloClosure(version="v3.42.4"), "gaia-research/gaia-skill-tree"),
    (rufloClosure(title="[upstream] ruvnet/ruflo → v3.42.4"), "gaia-research/gaia-skill-tree"),
    (rufloClosure(title="[upstream] ruvnet/other → v3.41.2"), "gaia-research/gaia-skill-tree"),
    ({**rufloClosure(), "closedAt": "2026-12-01T12:30:12Z"}, "gaia-research/gaia-skill-tree"),
    (rufloClosure(), "other/example"),
])
def test_the_decision_does_not_cover_other_umbrella_identities(tmp_path, closed, repo):
    recordAt(tmp_path)
    decide(tmp_path)
    [finding] = scan(tmp_path, [closed], repo=repo)["closeoutDiscrepancies"]
    assert finding["reasons"][0].startswith("registry-behind-closure:")
