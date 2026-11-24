"""GhForge.listStateEvents: the close/reopen history a pilot resume reads so it never re-closes an issue a person reopened
(code review round 2 of #2494 + #2507). Every incomplete or malformed answer raises: unread history is never "no close"."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))   # GhForge imports the census helpers by name

from gaia_cli.steward.issuehygiene.closure import ForgeBlockedError, ForgeItemError  # noqa: E402
from scripts.steward_issue_reconcile import GhForge  # noqa: E402

SENTINEL = "local-fake-transport-sentinel"


class Transport:
    def __init__(self, responses):
        self.responses = list(responses)
        self.requests: list[tuple[str, str]] = []

    def __call__(self, method, url, headers, body):
        self.requests.append((method, url))
        return self.responses.pop(0)


def ok(payload) -> tuple[int, dict, str]:
    return 200, {}, json.dumps(payload)


def test_list_state_events_returns_only_closes_and_reopens_in_order() -> None:
    rows = [
        {"event": "labeled", "created_at": "2026-11-23T10:00:00Z", "actor": {"login": "a"}},
        {"event": "closed", "created_at": "2026-11-23T11:00:00Z", "actor": {"login": "steward-bot"}},
        {"event": "reopened", "created_at": "2026-11-23T12:00:00Z", "actor": {"login": "someone"}},
    ]
    transport = Transport([ok(rows), ok([]), ok({"state": "open", "closed_at": None})])
    events = GhForge("o/r", SENTINEL, transport).listStateEvents(3)
    assert transport.responses == []
    assert events == [{"event": "closed", "createdAt": "2026-11-23T11:00:00Z", "actor": "steward-bot"},
                      {"event": "reopened", "createdAt": "2026-11-23T12:00:00Z", "actor": "someone"}]
    assert transport.requests[0] == ("GET", "https://api.github.com/repos/o/r/issues/3/events?per_page=100&page=1")


@pytest.mark.parametrize("responses", [
    [ok([{"event": "closed", "actor": {"login": "x"}}]), ok([])],         # a close with no time
    [ok([{"created_at": "2026-11-23T11:00:00Z"}]), ok([])],               # a row with no event
    [ok([{"event": "closed", "created_at": "2026-11-23T11:00:00Z"}]),
     ok([{"event": "reopened", "created_at": "2026-11-23T12:00:00Z"}])],   # the listing continued without a link
    [(502, {}, "{}")],
])
def test_list_state_events_fails_closed(responses) -> None:
    with pytest.raises((ForgeBlockedError, ForgeItemError)):
        GhForge("o/r", SENTINEL, Transport(responses)).listStateEvents(3)


@pytest.mark.parametrize("rows, issue", [
    ([], {"state": "closed", "closed_at": "2026-11-23T11:00:00Z"}),                        # closed, yet no close event
    ([{"event": "closed", "created_at": "2026-11-23T11:00:00Z"}], {"state": "open"}),      # open after a close event
    ([{"event": "reopened", "created_at": "2026-11-23T12:00:00Z"}], {"state": "closed"}),  # closed after a reopen event
    ([], {"state": "open", "closed_at": "2026-11-23T11:00:00Z"}),                          # closed_at with no close event
    ([], {"state": "unknown"}),                                                           # state unreadable
])
def test_list_state_events_cross_checks_the_live_issue_state(rows, issue) -> None:
    """Round 3: an empty or short page with no Link must not read as "no events"; the issue's own state must agree."""
    pages = [ok(rows), ok([])] if rows else [ok(rows)]           # a non-empty unlinked last page is followed by one probe
    transport = Transport([*pages, ok(issue)])
    with pytest.raises(ForgeBlockedError, match="event-history-(inconsistent|unverifiable)"):
        GhForge("o/r", SENTINEL, transport).listStateEvents(3)
    assert transport.responses == [] and transport.requests[-1] == ("GET", "https://api.github.com/repos/o/r/issues/3")


def test_list_state_events_accepts_an_issue_never_closed() -> None:
    transport = Transport([ok([]), ok({"state": "open", "closed_at": None})])
    assert GhForge("o/r", SENTINEL, transport).listStateEvents(3) == [] and transport.responses == []


def test_list_state_events_accepts_a_consistent_closed_issue() -> None:
    rows = [{"event": "closed", "created_at": "2026-11-23T11:00:00Z", "actor": {"login": "steward-bot"}}]
    issue = {"state": "closed", "closed_at": "2026-11-23T11:00:00Z"}
    transport = Transport([ok(rows), ok([]), ok(issue)])
    assert GhForge("o/r", SENTINEL, transport).listStateEvents(3)[-1]["event"] == "closed" and transport.responses == []
