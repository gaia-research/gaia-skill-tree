"""Network-free tests: a link the checker could not read is not a dead link (#2833)."""

import json
import re
from pathlib import Path

import pytest

from scripts import verify_evidence as ve
from tests.test_verify_evidence_throttle import scriptedOpener

REPO_ROOT = Path(__file__).resolve().parents[1]
URL = "https://example.org/page"


def check(answers, url=URL, **kwargs):
    """Run check_url against scripted answers; return (status, code, methods, waits, detail)."""
    opener = scriptedOpener(list(answers))
    waits = []
    status, code, _latency, detail = ve.check_url(url, opener=opener, sleep=waits.append, **kwargs)
    return status, code, opener.calls, waits, detail


@pytest.mark.parametrize("code", [401, 403, 405, 406, 451])
def test_a_refusal_is_unchecked_and_not_retried(code):
    status, got, methods, waits, _detail = check([code, code])
    assert (status, got) == ("unchecked", code)
    assert methods == ["HEAD", "GET"]
    assert waits == []


@pytest.mark.parametrize("code", [404, 410])
def test_a_page_that_is_gone_for_head_and_get_is_dead(code):
    status, got, methods, waits, _detail = check([code, code])
    assert (status, got) == ("dead", code)
    assert methods == ["HEAD", "GET"]
    assert waits == []


@pytest.mark.parametrize("headCode", [403, 404, 405, 410, 500, 501])
def test_a_wrong_head_answer_does_not_outvote_get(headCode):
    status, code, methods, waits, _detail = check([headCode, 200])
    assert (status, code) == ("alive", 200)
    assert methods == ["HEAD", "GET"]
    assert waits == []


@pytest.mark.parametrize("code", [500, 502, 503])
def test_a_server_error_is_retried_a_bounded_number_of_times_then_unchecked(code):
    status, got, methods, waits, detail = check([code] * 6, retries=5)
    assert (status, got) == ("unchecked", code)
    assert methods == ["HEAD", "GET"] * 3
    assert waits == [5.0, 10.0]
    assert "3 attempts" in detail


def test_a_server_error_that_clears_is_alive():
    status, code, _methods, waits, _detail = check([502, 502, 200])
    assert (status, code) == ("alive", 200)
    assert waits == [5.0]


def test_a_server_error_that_turns_into_a_404_is_dead():
    status, code, _methods, _waits, _detail = check([502, 502, 404, 404])
    assert (status, code) == ("dead", 404)


def test_retries_zero_and_a_spent_budget_stop_server_error_retries():
    assert check([500, 500], retries=0)[3] == []
    assert check([500, 500], retryDeadline=0.0)[3] == []


def test_a_server_error_waits_without_holding_the_slot_or_cooling_the_host():
    limiter = ve.HostLimiter(perHost=1)
    seen = []

    def sleep(seconds):
        sem = limiter.forHost(URL)
        free = sem.acquire(blocking=False)
        if free:
            sem.release()
        seen.append((seconds, free, limiter.cooldownRemaining(URL)))

    status, _code, _latency, _detail = ve.check_url(
        URL, limiter=limiter, opener=scriptedOpener([500, 500, 200]), sleep=sleep
    )
    assert status == "alive"
    assert seen == [(5.0, True, 0.0)]


@pytest.mark.parametrize("suffix", ["/stargazers", "/stargazers/", "/stargazers?page=2", "/stargazers#top"])
def test_a_star_list_is_checked_through_its_repository(suffix):
    requested = []
    replay = scriptedOpener([200])

    def opener(req, timeout):
        requested.append(req.full_url)
        return replay(req, timeout)

    status, code, _latency, detail = ve.check_url("https://github.com/owner/repo" + suffix, opener=opener)
    assert (status, code) == ("alive", 200)
    assert requested == ["https://github.com/owner/repo"]
    assert "repository page was checked instead" in detail


def test_a_star_list_of_a_missing_repository_is_dead():
    status, code, _methods, _waits, _detail = check([404, 404], url="https://github.com/owner/gone/stargazers")
    assert (status, code) == ("dead", 404)


@pytest.mark.parametrize("url", [
    "https://github.com/owner/stargazers",
    "https://github.com/owner/repo/blob/main/stargazers",
    "https://github.com/owner/repo/stargazers/extra",
    "https://example.org/owner/repo/stargazers",
])
def test_other_urls_are_requested_as_written(url):
    assert ve.pageToRequest(url) == (url, None)


def result(status, code, n):
    return ve.URLResult(f"https://example.org/{status}/{n}", f"{status}-{n}", 0, "doc", status, code)


def report(tmp_path, results):
    jsonPath, mdPath = ve.generate_report(results, str(tmp_path))
    return json.loads(Path(jsonPath).read_text(encoding="utf-8"))["summary"], Path(mdPath).read_text(encoding="utf-8")


def test_unchecked_links_get_their_own_section_and_are_not_issues(tmp_path):
    alive = [result("alive", 200, n) for n in range(18)]
    summary, md = report(tmp_path, alive + [result("unchecked", 403, 0), result("dead", 404, 0)])
    assert (summary["dead"], summary["unchecked"], summary["unread_over_limit"]) == (1, 1, False)
    issues, unchecked = md.split("## Issues Found", 1)[1].split("## Couldn't Check", 1)
    assert "https://example.org/dead/0" in issues and "/unchecked/" not in issues
    assert "https://example.org/unchecked/0" in unchecked and "/dead/" not in unchecked


def test_a_report_with_only_unchecked_links_does_not_claim_all_is_healthy(tmp_path):
    _summary, md = report(tmp_path, [result("alive", 200, n) for n in range(19)] + [result("unchecked", 403, 0)])
    assert "All URLs Healthy" not in md
    assert "No Issues Found, 1 URL(s) Not Checked" in md


def test_unchecked_and_throttled_links_add_up_to_an_incomplete_run(tmp_path):
    alive = [result("alive", 200, n) for n in range(17)]
    half = [result("unchecked", 403, 0), result("throttled", 429, 0)]
    summary, md = report(tmp_path, alive + half + [result("alive", 200, 17)])
    assert (summary["unread_share"], summary["unread_over_limit"]) == (0.1, False)
    assert "Incomplete check" not in md
    summary, md = report(tmp_path, alive + half + [result("unchecked", 500, 1)])
    assert (summary["unread_share"], summary["unread_over_limit"]) == (0.15, True)
    assert "Incomplete check" in md


def test_the_workflow_reads_keys_the_report_has(tmp_path):
    workflow = (REPO_ROOT / ".github/workflows/verify-evidence.yml").read_text(encoding="utf-8")
    line = next(row for row in workflow.splitlines() if "has_issues=$(" in row)
    keys = re.findall(r"s\['(\w+)'\]", line)
    summary, _md = report(tmp_path, [result("alive", 200, 0)])
    assert "unread_over_limit" in keys
    assert set(keys) <= set(summary)
