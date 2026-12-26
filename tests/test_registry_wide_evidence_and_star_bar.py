"""Registry-wide checks for the evidence dedup (#2594) and suite star-bar (#2635) fixes.

These run both rules over every committed record, so they assert how the rules
behave and never which skills currently pass. A registry edit that adds or
clears a gap does not break them.
"""

import re

import pytest

from gaia_cli.commands.dev.helpers import _preflight_duplicate_evidence_source
from scripts import run_meta_sweep as sweep


@pytest.fixture(scope="module")
def registry():
    nodes, named = sweep.load_registry()
    assert nodes and named
    return nodes, named


def _evidenceLists(registry):
    nodes, named = registry
    for skillId, node in nodes.items():
        yield skillId, node.get("evidence") or []
    for skillId, item in named.items():
        yield skillId, item["meta"].get("evidence") or []


def _warnedCount(capsys, *args):
    """How many existing entries the preflight warned about, 0 when silent."""
    _preflight_duplicate_evidence_source(*args)
    match = re.search(r"already has (\d+) evidence", capsys.readouterr().err)
    return int(match.group(1)) if match else 0


def test_evidence_refresh_never_counts_its_own_row(registry, capsys):
    """Refreshing a row warns only about OTHER rows; appending a copy counts it too."""
    checked = 0
    wrong = []
    for skillId, rows in _evidenceLists(registry):
        keys = [(row.get("type"), row.get("source")) for row in rows]
        for index, (evidenceType, source) in enumerate(keys):
            if not source or not evidenceType:
                continue
            checked += 1
            copies = keys.count((evidenceType, source))
            refreshed = _warnedCount(capsys, skillId, rows, source, evidenceType, index)
            appended = _warnedCount(capsys, skillId, rows, source, evidenceType)
            if (refreshed, appended) != (copies - 1, copies):
                wrong.append((skillId, index, evidenceType, refreshed, appended, copies))
    assert checked, "registry has no sourced evidence rows to check"
    assert not wrong


def _hasBlobLink(meta):
    links = meta.get("links")
    return isinstance(links, dict) and "blob/" in (links.get("github") or "")


def _unlinkedLeaves(rootId, named):
    """Independent walk: suite leaves (through nested suites) with no blob/ link."""
    unlinked = set()
    pending = [(componentId, {rootId}) for componentId in named[rootId]["meta"]["suiteComponents"]]
    while pending:
        skillId, path = pending.pop()
        meta = named[skillId]["meta"] if skillId in named else {}
        nested = meta.get("suiteComponents") or []
        if nested and skillId not in path:
            pending.extend((childId, path | {skillId}) for childId in nested)
        elif not _hasBlobLink(meta):
            unlinked.add(skillId)
    return unlinked


def _starBarById(named):
    """Star-bar findings with every record treated as a live 3★, keyed by skill."""
    atBar = {
        skillId: {**item, "meta": {**item["meta"], "level": "3★"}}
        for skillId, item in named.items()
    }
    return {item["target"]: item for item in sweep.starBarFindings(atBar, lambda data: False)}


def test_every_suite_is_judged_only_by_its_components(registry):
    _, named = registry
    suites = [skillId for skillId, item in named.items() if item["meta"].get("suiteComponents")]
    assert suites, "registry has no suites to check"
    findings = _starBarById(named)
    wrong = []
    for skillId in suites:
        finding = findings.get(skillId)
        flagged = set(re.findall(r"([^\s,]+/[^\s,]+) \(", finding["reason"].split(": ", 1)[1])) if finding else set()
        expected = _unlinkedLeaves(skillId, named)
        if flagged != expected:
            wrong.append((skillId, sorted(flagged ^ expected)))
    assert not wrong


def test_every_standalone_skill_is_judged_by_its_own_link(registry):
    _, named = registry
    standalone = [skillId for skillId, item in named.items() if not item["meta"].get("suiteComponents")]
    assert standalone, "registry has no standalone skills to check"
    findings = _starBarById(named)
    wrong = [
        skillId
        for skillId in standalone
        if (skillId not in findings)
        != _hasBlobLink(named[skillId]["meta"])
    ]
    assert not wrong
