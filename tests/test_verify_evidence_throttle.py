"""Network-free tests for the evidence checker's throttling handling (#2504).

A host that rate-limits the checker (429, or 503 with Retry-After) says nothing about
whether an evidence link is alive, so it must be retried and never reported as dead.
"""

import io
import json
import threading
import time
from email.message import Message
from urllib.error import HTTPError

from scripts import verify_evidence as ve


class FakeResponse:
    def __init__(self, code):
        self.code = code

    def getcode(self):
        return self.code

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def httpError(url, code, retryAfter=None):
    headers = Message()
    if retryAfter is not None:
        headers["Retry-After"] = retryAfter
    return HTTPError(url, code, "status", headers, io.BytesIO(b""))


def scriptedOpener(answers):
    """Return an opener that replays `answers` (int code or Exception) in order."""
    calls = []

    def opener(req, timeout):
        calls.append(req.get_method())
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        if answer >= 400:
            raise httpError(req.full_url, answer)
        return FakeResponse(answer)

    opener.calls = calls
    return opener


def test_429_is_throttled_not_dead():
    assert ve.classify_result(429) == "throttled"
    assert ve.classify_result(404) == "dead"
    assert ve.classify_result(200) == "alive"
    assert "throttled" not in ve.ISSUE_STATUSES


def test_503_is_throttled_only_with_retry_after():
    assert ve.isThrottled(503, "5")
    assert not ve.isThrottled(503, None)
    assert ve.isThrottled(429, None)


def test_backoff_honours_retry_after_and_caps_it():
    assert ve.backoffSeconds(0, None) == 1.0
    assert ve.backoffSeconds(2, None) == 4.0
    assert ve.backoffSeconds(0, "7") == 7.0
    assert ve.backoffSeconds(0, "86400") == ve.MAX_BACKOFF_SECONDS
    # HTTP-date form falls back to the exponential default.
    assert ve.backoffSeconds(1, "Wed, 21 Oct 2026 07:28:00 GMT") == 2.0


def test_throttled_then_alive_is_alive_after_retry():
    url = "https://github.com/example/repo"
    answers = [httpError(url, 429, "3"), 200]
    opener = scriptedOpener(answers)
    waits = []
    status, code, _latency, _detail = ve.check_url(url, retries=2, opener=opener, sleep=waits.append)
    assert (status, code) == ("alive", 200)
    assert waits == [3.0]


def test_persistent_throttle_stays_throttled_with_bounded_attempts():
    url = "https://github.com/example/repo"
    answers = [httpError(url, 429) for _ in range(3)]
    opener = scriptedOpener(answers)
    waits = []
    status, code, _latency, detail = ve.check_url(url, retries=2, opener=opener, sleep=waits.append)
    assert (status, code) == ("throttled", 429)
    assert waits == [1.0, 2.0]
    assert "3 attempts" in detail
    assert answers == []


def test_head_403_falls_back_to_get_and_real_404_is_dead():
    url = "https://example.org/gone"
    opener = scriptedOpener([403, 404])
    status, code, _latency, _detail = ve.check_url(url, retries=2, opener=opener, sleep=lambda s: None)
    assert (status, code) == ("dead", 404)
    assert opener.calls == ["HEAD", "GET"]


def test_host_limiter_caps_concurrency_per_host():
    limiter = ve.HostLimiter(perHost=2)
    active = {"github.com": 0, "example.org": 0}
    peak = {"github.com": 0, "example.org": 0}
    lock = threading.Lock()

    def opener(req, timeout):
        host = ve.hostOf(req.full_url)
        with lock:
            active[host] += 1
            peak[host] = max(peak[host], active[host])
        time.sleep(0.02)
        with lock:
            active[host] -= 1
        return FakeResponse(200)

    urls = [f"https://github.com/r/{i}" for i in range(10)] + [f"https://example.org/{i}" for i in range(10)]
    threads = [threading.Thread(target=ve.check_url, args=(u,), kwargs={"limiter": limiter, "opener": opener}) for u in urls]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert peak["github.com"] <= 2
    assert peak["example.org"] <= 2
    assert limiter.forHost("https://GitHub.com/x") is limiter.forHost("https://github.com/y")


def test_report_has_host_breakdown_and_excludes_throttled_from_issues(tmp_path):
    results = [
        ve.URLResult("https://github.com/a", "s1", 0, "repo", "throttled", 429),
        ve.URLResult("https://github.com/b", "s2", 0, "repo", "throttled", 429),
        ve.URLResult("https://example.org/x", "s3", 0, "doc", "dead", 404),
        ve.URLResult("https://example.org/y", "s4", 0, "doc", "alive", 200),
    ]
    jsonPath, mdPath = ve.generate_report(results, str(tmp_path))
    data = json.loads(open(jsonPath, encoding="utf-8").read())
    assert data["summary"]["throttled"] == 2
    assert data["summary"]["dead"] == 1
    assert data["by_host"][0] == {"host": "github.com", "status": "throttled", "http_code": 429, "count": 2}
    assert {"host": "example.org", "status": "dead", "http_code": 404, "count": 1} in data["by_host"]
    md = open(mdPath, encoding="utf-8").read()
    assert "## Non-alive results by host" in md
    assert "| github.com | throttled | 429 | 2 |" in md
    issues = md.split("## Issues Found", 1)[1]
    assert "https://example.org/x" in issues
    assert "https://github.com/a" not in issues
