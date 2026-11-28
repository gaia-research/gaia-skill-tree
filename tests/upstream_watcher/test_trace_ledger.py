"""Upstream trace ledger (F9): probe clock, conservative memory, budget, digest and Steward manifest. Offline."""

from __future__ import annotations

import pytest

from gaia_cli.steward.sensors import UpstreamWatcherSensor
from scripts.lib.github_api import GitHubFetchError
from scripts.upstream_watcher import live
from scripts.upstream_watcher.trace_github import LiveTraceTransport, TraceBudgetExhausted
from scripts.upstream_watcher.trace_classify import AUTO, HOLD, INFO
from scripts.upstream_watcher.trace_ledger import build_ledger, dumpLedger, ledger_digest, merge_prior, steward_manifest
from scripts.upstream_watcher.transport import VirtualClock
from tests.upstream_watcher.tracekit import NOW, endpoints, records, row, run

GONE = {"repos/garrytan/gstack": {"__status__": 404}}
CSO = "garrytan/cso"


def traced(case, clock, prior=None, **kwargs):
    rows, cache, transport = run(case, prior=prior, clock=clock, **kwargs)
    cache.update(merge_prior(rows, prior, clock))
    header = {"generatedAt": clock.now_utc(), "registryRef": "fixture", "registrySha": None, "transport": "fixture",
              "requests": transport.requests, "budgetExhausted": transport.budgetExhausted}
    return build_ledger(rows, header, cache)


def test_single_404_is_observing():
    ledger = traced("cso-removed", VirtualClock(NOW), extra=GONE)
    item = row(ledger["rows"], CSO)
    assert item["class"] == "repo-unreachable"
    assert item["probe"]["status"] == "probe_t0" and item["probe"]["failedProbes"] == 1
    assert item["autonomy"] == INFO and item["proposal"] is None


def test_404_confirmed_after_72h():
    clock = VirtualClock(NOW)
    ledger = traced("cso-removed", clock, extra=GONE)
    clock.advance_hours(24)
    ledger = traced("cso-removed", clock, prior=ledger, extra=GONE)
    assert row(ledger["rows"], CSO)["probe"]["status"] == "probe_t24"
    assert row(ledger["rows"], CSO)["autonomy"] == INFO
    clock.advance_hours(48)
    ledger = traced("cso-removed", clock, prior=ledger, extra=GONE)
    item = row(ledger["rows"], CSO)
    assert item["probe"]["status"] == "unavailability_review_pending" and item["probe"]["failedProbes"] == 3
    assert item["autonomy"] == HOLD
    assert item["firstObservedAt"] == NOW


def test_recovery_resets_clock():
    clock = VirtualClock(NOW)
    gone = {"repos/santifer/career-ops": {"__status__": 404}}
    ledger = traced("career-ops-transfer", clock, extra=gone)
    assert row(ledger["rows"], "santifer/career-ops")["probe"]["failedProbes"] == 1
    metas = records("career-ops-transfer")
    metas[0]["links"]["github"] = "https://github.com/career-ops-hq/career-ops/blob/main/.agents/skills/career-ops/SKILL.md"
    back = {"repos/career-ops-hq/career-ops": endpoints("career-ops-transfer")["repos/santifer/career-ops"]}
    clock.advance_hours(24)
    ledger = traced("career-ops-transfer", clock, prior=ledger, metas=metas, extra=back)
    item = row(ledger["rows"], "santifer/career-ops")
    assert item["class"] == "ok"
    assert item["probe"]["failedProbes"] == 0 and item["probe"]["t0"] is None and item["probe"]["status"] == "healthy"


def test_transient_is_unknown_not_404():
    clock = VirtualClock(NOW)
    first = traced("cso-removed", clock, extra=GONE)
    assert row(first["rows"], CSO)["probe"]["failedProbes"] == 1
    transients = [
        {"__status__": 503},
        {"__status__": 429},
        {"__status__": 403, "headers": {"x-ratelimit-remaining": "0"}, "body": "API rate limit exceeded"},
    ]
    for failure in transients:
        clock.advance_hours(30)
        ledger = traced("cso-removed", clock, prior=first, extra={"repos/garrytan/gstack": failure})
        item = row(ledger["rows"], CSO)
        assert item["class"] == "unobserved", failure
        assert item["probe"]["failedProbes"] == 1, "a transient read must count no probe step"
        assert item["lastKnown"]["class"] == "repo-unreachable"
        assert item["autonomy"] == INFO


def test_lost_previous_ledger_is_conservative():
    clock = VirtualClock(NOW)
    ledger = traced("cso-removed", clock, extra=GONE)
    clock.advance_hours(100)
    traced("cso-removed", clock, prior=ledger, extra=GONE)
    clock.advance_hours(100)
    lost = traced("cso-removed", clock, prior=None, extra=GONE)  # the previous artifact is gone
    item = row(lost["rows"], CSO)
    assert item["probe"]["status"] == "probe_t0" and item["probe"]["failedProbes"] == 1
    assert item["autonomy"] == INFO
    assert lost["previousLedgerSha256"] is None


def test_budget_exhaustion_marks_unobserved():
    ledger = traced("engineering-components", VirtualClock(NOW), maxRequests=2)
    assert ledger["budgetExhausted"] is True
    linked = [r for r in ledger["rows"] if r["kind"] == "named-skill" and r["link"]["url"]]
    assert linked and all(r["class"] == "unobserved" for r in linked)
    assert not any(r["class"] in ("ok", "removed", "removed-replaced") for r in linked)
    assert all(r["autonomy"] == INFO for r in linked)


def test_ledger_digest_stable():
    first = traced("engineering-components", VirtualClock(NOW))
    second = traced("engineering-components", VirtualClock(NOW))
    assert dumpLedger(first) == dumpLedger(second)
    assert first["ledgerSha256"] == ledger_digest(first)
    assert all(r["rowDigest"] for r in first["rows"])


def test_steward_manifest_shape():
    ledger = traced("engineering-components", VirtualClock(NOW))
    manifest = steward_manifest(ledger)
    drift, violations = [], []
    UpstreamWatcherSensor()._check_watcher_manifest(manifest, ".gaia/upstream-watcher/trace-x.json", drift, violations)
    assert violations == []
    actionable = {r["skillId"] for r in ledger["rows"] if r["autonomy"] in (AUTO, HOLD)}
    assert {d["skillId"] for d in drift} == actionable
    assert all(d["findingType"].startswith("trace:") for d in drift)


# --------------------------------------------------------------------------------------------------------------
# Review r1 regressions
# --------------------------------------------------------------------------------------------------------------

CSO_HISTORY = "repos/garrytan/gstack/commits?path=cso/SKILL.md&sha=main&per_page=100"


def twoFailures(clock):
    ledger = traced("cso-removed", clock, extra=GONE)
    clock.advance_hours(24)
    ledger = traced("cso-removed", clock, prior=ledger, extra=GONE)
    probe = row(ledger["rows"], CSO)["probe"]
    assert probe["failedProbes"] == 2 and probe["failureKind"] == "repo"
    assert probe["source"] == "github.com/garrytan/gstack/blob/main/cso/SKILL.md"
    clock.advance_hours(48)
    return ledger


def test_changed_link_starts_a_fresh_probe_clock():
    """Review r1 P1: a clock is keyed by (skill id, normalized source, failure kind); a new link starts at t0."""
    clock = VirtualClock(NOW)
    ledger = twoFailures(clock)
    metas = records("cso-removed")
    metas[0]["links"]["github"] = "https://github.com/garrytan/gstack-next/blob/main/cso/SKILL.md"
    ledger = traced("cso-removed", clock, prior=ledger, metas=metas,
                    extra={"repos/garrytan/gstack-next": {"__status__": 404}})
    item = row(ledger["rows"], CSO)
    assert item["class"] == "repo-unreachable"
    assert item["probe"]["status"] == "probe_t0" and item["probe"]["failedProbes"] == 1
    assert item["autonomy"] == INFO


def test_different_failure_kind_starts_a_fresh_probe_clock():
    """Review r1 P1: the repository recovers but the path is missing with no history: a new path clock at t0."""
    clock = VirtualClock(NOW)
    ledger = twoFailures(clock)
    ledger = traced("cso-removed", clock, prior=ledger, extra={CSO_HISTORY: []})
    item = row(ledger["rows"], CSO)
    assert item["class"] == "path-vanished-unexplained"
    assert item["probe"]["failureKind"] == "path"
    assert item["probe"]["status"] == "probe_t0" and item["probe"]["failedProbes"] == 1
    assert item["autonomy"] == INFO
    legacy = {"rows": [dict(row(ledger["rows"], CSO), probe={"status": "probe_t24", "failedProbes": 2,
                                                             "t0": NOW, "t24": NOW, "t72": None})]}
    clock.advance_hours(72)
    ledger = traced("cso-removed", clock, prior=legacy, extra={CSO_HISTORY: []})
    assert row(ledger["rows"], CSO)["probe"]["failedProbes"] == 1  # an unkeyed clock never advances


class FlakyFetcher:
    """Fails transiently ``failures`` times, then answers. Records every HTTP attempt."""

    def __init__(self, failures: int) -> None:
        self.failures = failures
        self.calls = 0

    def __call__(self, endpoint, token, timeout, strict=True, allow_list=False):
        self.calls += 1
        if self.calls <= self.failures:
            raise GitHubFetchError(f"HTTP 503 for {endpoint}", status=503)
        return {"full_name": "o/r", "id": 1, "default_branch": "main"}


def test_retries_count_against_the_request_budget(monkeypatch):
    """Review r1 P2: every HTTP attempt, including retries inside retry_transient, counts against --max-requests."""
    monkeypatch.setattr(live, "RETRY_SLEEP", lambda seconds: None)
    fetcher = FlakyFetcher(failures=1)
    transport = LiveTraceTransport(None, 5, fetcher=fetcher)
    assert transport.repo("o", "r")["full_name"] == "o/r"
    assert fetcher.calls == 2 and transport.requests == 2
    fetcher = FlakyFetcher(failures=2)
    tight = LiveTraceTransport(None, 2, fetcher=fetcher)
    with pytest.raises(TraceBudgetExhausted):
        tight.repo("o", "r")
    assert fetcher.calls == 2 and tight.requests == 2 and tight.budgetExhausted is True
