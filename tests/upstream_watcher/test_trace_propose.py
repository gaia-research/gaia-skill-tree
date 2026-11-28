"""Upstream trace ledger (F9): the command plan carries only relinks and re-checks them at execution. Offline."""

from __future__ import annotations

import copy

import pytest

from scripts.upstream_watcher.trace_classify import AUTO
from scripts.upstream_watcher.trace_github import FixtureTraceTransport
from scripts.upstream_watcher.trace_ledger import build_ledger
from scripts.upstream_watcher.trace_propose import PlanViolation, build_plan, checkArgv, verify_preconditions
from tests.upstream_watcher.tracekit import FIXTURES, frozenVariant, records, run, writeRegistry

CASES = ("diagnose-renamed", "career-ops-transfer", "resolving-merge-conflicts", "ubiquitous-language",
         "edge-model-compression", "graphify-ref", "ruflo-broad", "cso-removed", "pytest-static-name")
CAREER_CONTENTS = "repos/career-ops-hq/career-ops/contents/.agents/skills/career-ops/SKILL.md?ref=main"


# A prior read where santifer/career-ops resolved without a redirect: its id is the pre-redirect identity.
CAREER_PRIOR = {"rows": [{"skillId": "santifer/career-ops", "kind": "named-skill",
                          "repo": {"id": 1201476594, "fullName": "santifer/career-ops"}}]}
PRIORS = {"career-ops-transfer": CAREER_PRIOR}  # the transfer is proven only against a stored repository id


def ledgerOf(cases=CASES, priors=None):
    rows = []
    for case in cases:
        rows.extend(run(case, prior=(priors or {}).get(case))[0])
    return build_ledger(rows, {"generatedAt": "2026-11-28T00:00:00Z", "registryRef": "fixture"})


def test_plan_contains_only_auto_rows_and_argv_lists():
    unproven = ledgerOf()
    assert {r["skillId"] for r in unproven["rows"] if r["autonomy"] == AUTO} == {"mattpocock/diagnose"}
    ledger = ledgerOf(priors=PRIORS)
    plan = build_plan(ledger)
    autos = {r["skillId"] for r in ledger["rows"] if r["autonomy"] == AUTO}
    assert autos == {"mattpocock/diagnose", "santifer/career-ops"}
    assert {e["skillId"] for e in plan["entries"]} == autos
    for entry in plan["entries"]:
        assert isinstance(entry["argv"], list) and all(isinstance(a, str) for a in entry["argv"])
        assert entry["receipt"] and {p["check"] for p in entry["preconditions"]} == {
            "link-unchanged", "not-frozen", "path-present", "blob-sha"}


def test_preconditions_detect_blob_change_and_new_freeze(tmp_path):
    plan = build_plan(ledgerOf(("career-ops-transfer",), PRIORS))
    entry = plan["entries"][0]
    sha = next(p for p in entry["preconditions"] if p["check"] == "blob-sha")["expected"]
    writeRegistry(tmp_path, records("career-ops-transfer"))
    same = FixtureTraceTransport(FIXTURES / "career-ops-transfer", extra={CAREER_CONTENTS: {"sha": sha}})
    assert verify_preconditions(entry, same, tmp_path) == []
    moved = FixtureTraceTransport(FIXTURES / "career-ops-transfer", extra={CAREER_CONTENTS: {"sha": "0" * 40}})
    assert any("blob SHA moved" in f for f in verify_preconditions(entry, moved, tmp_path))
    gone = FixtureTraceTransport(FIXTURES / "career-ops-transfer", extra={CAREER_CONTENTS: {"__status__": 404}})
    assert any("no longer present" in f for f in verify_preconditions(entry, gone, tmp_path))
    frozenRoot = tmp_path / "frozen"
    writeRegistry(frozenRoot, [frozenVariant(m) for m in records("career-ops-transfer")])
    assert any("frozen" in f for f in verify_preconditions(entry, same, frozenRoot))
    unknown = FixtureTraceTransport(FIXTURES / "career-ops-transfer", extra={CAREER_CONTENTS: {"__status__": 502}})
    assert any("could not re-read" in f for f in verify_preconditions(entry, unknown, tmp_path))


def test_no_plan_entry_touches_rank_tm_origin_evidence():
    plan = build_plan(ledgerOf(priors=PRIORS))
    for entry in plan["entries"]:
        assert entry["argv"][:3] == ["gaia", "dev", "update-named"] and entry["argv"][4] == "--github-link"
        assert len(entry["argv"]) == 6
    for argv in (
        ["gaia", "dev", "calibrate", "x/y", "--level", "4"],
        ["gaia", "dev", "evidence", "x/y", "https://github.com/a/b"],
        ["gaia", "dev", "update-named", "x/y", "--origin", "true"],
        ["gaia", "dev", "freeze", "x/y", "--reason", "gone"],
    ):
        with pytest.raises(PlanViolation):
            checkArgv(argv)
    ledger = ledgerOf(("resolving-merge-conflicts",))
    forged = copy.deepcopy(ledger)
    forged["rows"][0]["autonomy"] = AUTO  # a freeze row forced to auto must never enter the plan
    with pytest.raises(PlanViolation):
        build_plan(forged)
