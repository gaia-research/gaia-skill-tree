"""GraphQL review-thread coverage must never turn an incomplete read into zero."""

import copy

import pytest

from gaia_cli.steward.prmaintenance.collect import CollectError, ghApi, threadsUnresolved


def page(nodes, total, more=False, cursor=None):
    return {"data": {"repository": {"pullRequest": {"reviewThreads": {
        "totalCount": total, "nodes": nodes,
        "pageInfo": {"hasNextPage": more, "endCursor": cursor},
    }}}}}


def node(identifier, resolved):
    return {"id": identifier, "isResolved": resolved}


def reader(*pages):
    replies = iter(pages)
    calls = []

    def api(path, params):
        calls.append((path, dict(params or {})))
        reply = next(replies)
        if isinstance(reply, Exception):
            raise reply
        return reply, ""

    return api, calls


def test_empty_and_paginated_threads():
    api, _ = reader(page([], 0))
    assert threadsUnresolved(api, "owner/repo", 42) == 0
    api, calls = reader(page([node("a", False)], 2, True, "cursor"),
                        page([node("b", True)], 2, False, "end"))
    assert threadsUnresolved(api, "owner/repo", 42) == 1
    assert calls[0][0] == "graphql"
    assert calls[1][1]["cursor"] == "cursor"
    assert calls[0][1]["number"] == 42


@pytest.mark.parametrize("pages", [
    [CollectError("auth"), CollectError("not here")],
    [CollectError("auth"), {"message": "Not Found"}],
    [CollectError("auth"), [{"resolved": False}, {"path": "no state"}]],
    [CollectError("auth"), [{"isResolved": False}]],
    [{"errors": [{"message": "denied"}], **page([], 0)}],
    [{"errors": None, **page([], 0)}],
    [{"data": {"repository": None}}],
    [page([], 1)],
    [page([node("a", None)], 1)],
    [page([node("a", False)], 2, True, None)],
    [page([], 2, True, "cursor")],
    [page([node("a", False)], 2, True, "c"), CollectError("network")],
    [page([node("a", False)], 2, True, "c"), page([node("a", False)], 2)],
    [page([node("a", False)], 2, True, "c"), page([node("b", True)], 3)],
    [page([node("a", False)], 3, True, "c"), page([node("b", True)], 3, True, "c")],
])
def test_unknown_on_failure_or_incomplete(pages):
    api, _ = reader(*copy.deepcopy(pages))
    assert threadsUnresolved(api, "owner/repo", 42) is None


def test_a_refused_graphql_request_falls_back_to_the_cloud_session_route():
    api, calls = reader(CollectError("GraphQL is not available"),
                        [{"resolved": False, "path": "a.py"}, {"resolved": True, "path": "b.py"}, {"resolved": False, "path": "c.py"}])
    assert threadsUnresolved(api, "owner/repo", 42) == 2
    assert [path for path, _ in calls] == ["graphql", "repos/owner/repo/pulls/42/ccr/review_threads"]


@pytest.mark.parametrize("answer", [
    {"errors": [{"message": "denied"}], **page([], 0)},
    page([], 1),
    page([node("a", False)], 2, True, "c"),
])
def test_a_bad_graphql_answer_never_consults_the_other_route(answer):
    api, calls = reader(answer, CollectError("second page"), [])
    assert threadsUnresolved(api, "owner/repo", 42) is None
    assert all(path == "graphql" for path, _ in calls)


def test_page_cap_never_returns_partial_count(monkeypatch):
    monkeypatch.setattr("gaia_cli.steward.prmaintenance.collect.MAX_PAGES", 2)
    api, _ = reader(page([node("a", True)], 3, True, "a"),
                    page([node("b", True)], 3, True, "b"))
    assert threadsUnresolved(api, "owner/repo", 42) is None


def test_gh_graphql_transport_and_auth_failure(monkeypatch):
    calls = []

    def run(command, **kwargs):
        calls.append(command)
        class Response:
            returncode = 1
            stdout = "HTTP/2 401 Unauthorized\n\n{}"
        return Response()

    monkeypatch.setattr("gaia_cli.steward.prmaintenance.collect.subprocess.run", run)
    assert threadsUnresolved(ghApi, "owner/repo", 42) is None
    assert calls[0][:6] == ["gh", "api", "-i", "-X", "POST", "graphql"]
    assert ["-F", "number=42"] == calls[0][-2:]
