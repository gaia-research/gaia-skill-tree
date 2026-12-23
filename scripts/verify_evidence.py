#!/usr/bin/env python3
"""Evidence health checker — verify that all evidence source URLs are reachable.

Modular design with concurrent checking across generic skills and named skills:
  - check_url()          → HTTP HEAD/GET with status classification; a throttled
                           response (429, or 503 with Retry-After) is retried with
                           bounded backoff and never reported as dead
  - classify_result()    → alive / redirect / dead / throttled / timeout / error
  - HostLimiter          → caps concurrent requests per host so one host
                           (github.com) is not hit by every worker at once
  - generate_report()    → JSON + markdown output, with a per-host breakdown of
                           every non-alive result

Usage:
    python3 scripts/verify_evidence.py [--scope all|generic|named] [--output DIR] [--strict] [--timeout SECS]
                                       [--concurrency N] [--per-host N] [--retries N]

Exit codes:
    0 — All URLs alive (or --strict not set)
    1 — Dead URLs detected (only with --strict)

Throttled URLs are reported separately and are not "issues": a host that rate-limits
the checker says nothing about whether the evidence link is alive (#2504).
"""

import argparse
import concurrent.futures
import glob
import json
import os
import sys
import threading
import time
from collections import Counter
from dataclasses import dataclass, asdict
from typing import Callable, Optional
from urllib.parse import urlparse
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import yaml

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRAPH_PATH = os.path.join(REPO_ROOT, "registry", "gaia.json")
NAMED_DIR = os.path.join(REPO_ROOT, "registry", "named")
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
from gaia_cli.frontmatter import splitRecordFences  # noqa: E402
DEFAULT_TIMEOUT = 6
DEFAULT_CONCURRENCY = 20
DEFAULT_PER_HOST = 4
DEFAULT_RETRIES = 2
# Upper bound on one wait between throttled attempts, whatever Retry-After asks for.
MAX_BACKOFF_SECONDS = 30.0
# Statuses that count as problems with the evidence link itself. "throttled" is not one.
ISSUE_STATUSES = ("dead", "timeout", "error")


@dataclass
class URLResult:
    url: str
    skill_id: str
    evidence_index: int
    evidence_type: str
    status: str  # alive, redirect, dead, throttled, timeout, error
    http_code: Optional[int] = None
    latency_ms: Optional[int] = None
    detail: Optional[str] = None


class HostLimiter:
    """Cap concurrent requests per host. Thread-safe; one semaphore per netloc."""

    def __init__(self, perHost: int = DEFAULT_PER_HOST):
        self.perHost = max(1, int(perHost))
        self.lock = threading.Lock()
        self.semaphores: dict[str, threading.Semaphore] = {}

    def forHost(self, url: str) -> threading.Semaphore:
        host = hostOf(url)
        with self.lock:
            sem = self.semaphores.get(host)
            if sem is None:
                sem = threading.Semaphore(self.perHost)
                self.semaphores[host] = sem
            return sem


def hostOf(url: str) -> str:
    return (urlparse(url).netloc or "?").lower()


def isThrottled(code: int, retryAfter: Optional[str]) -> bool:
    """429 always means throttled; 503 only when the server says when to come back."""
    return code == 429 or (code == 503 and retryAfter is not None)


def backoffSeconds(attempt: int, retryAfter: Optional[str]) -> float:
    """Wait before retry `attempt` (0-based): Retry-After seconds if numeric, else 2**attempt."""
    wait = float(2 ** attempt)
    if retryAfter is not None:
        try:
            wait = float(retryAfter.strip())
        except ValueError:
            pass  # HTTP-date form: keep the exponential default rather than parse dates
    return max(0.0, min(wait, MAX_BACKOFF_SECONDS))


def requestOnce(url: str, timeout: int, opener: Callable = urlopen) -> tuple[str, Optional[int], Optional[str], Optional[str]]:
    """One HEAD (fallback GET) round. Returns (status, http_code, detail, retry_after)."""
    headers = {"User-Agent": "Gaia-Evidence-Checker/2.0"}
    for method in ["HEAD", "GET"]:
        req = Request(url, headers=headers, method=method)
        try:
            with opener(req, timeout=timeout) as resp:
                code = resp.getcode()
                return classify_result(code), code, None, None
        except HTTPError as e:
            if e.code in (403, 405) and method == "HEAD":
                continue  # Method not allowed or blocked, try GET
            retryAfter = e.headers.get("Retry-After") if e.headers is not None else None
            if isThrottled(e.code, retryAfter):
                return "throttled", e.code, str(e.reason), retryAfter
            return classify_result(e.code), e.code, str(e.reason), None
        except URLError as e:
            reason = str(e.reason)
            if "timed out" in reason.lower() or "timeout" in reason.lower():
                return "timeout", None, reason, None
            return "error", None, reason, None
        except Exception as e:
            return "error", None, str(e), None

    return "error", None, "All methods exhausted", None


def check_url(
    url: str,
    timeout: int = DEFAULT_TIMEOUT,
    *,
    retries: int = DEFAULT_RETRIES,
    limiter: Optional[HostLimiter] = None,
    opener: Callable = urlopen,
    sleep: Callable[[float], None] = time.sleep,
) -> tuple[str, Optional[int], Optional[int], Optional[str]]:
    """Check one URL. Returns (status, http_code, latency_ms, detail).

    A throttled answer is retried up to `retries` more times, waiting per Retry-After
    (capped). The per-host slot is released while waiting, so a throttled host does not
    hold its slots idle. If every attempt is throttled the result stays "throttled".
    """
    start = time.time()
    attempt = 0
    while True:
        if limiter is not None:
            with limiter.forHost(url):
                status, code, detail, retryAfter = requestOnce(url, timeout, opener)
        else:
            status, code, detail, retryAfter = requestOnce(url, timeout, opener)
        if status != "throttled" or attempt >= retries:
            latency = int((time.time() - start) * 1000)
            if status == "throttled":
                detail = f"{detail} (still throttled after {attempt + 1} attempts)"
            return status, code, latency, detail
        sleep(backoffSeconds(attempt, retryAfter))
        attempt += 1


def classify_result(http_code: int) -> str:
    """Classify HTTP status code into a health bucket."""
    if http_code == 429:
        return "throttled"
    if 200 <= http_code < 300:
        return "alive"
    elif 300 <= http_code < 400:
        return "redirect"
    else:
        return "dead"


def generate_report(results: list[URLResult], output_dir: Optional[str]) -> tuple[str, str]:
    """Generate JSON and markdown reports. Returns (json_path, md_path) or prints to stdout."""
    summary = {
        "total": len(results),
        "alive": sum(1 for r in results if r.status == "alive"),
        "redirect": sum(1 for r in results if r.status == "redirect"),
        "dead": sum(1 for r in results if r.status == "dead"),
        "throttled": sum(1 for r in results if r.status == "throttled"),
        "timeout": sum(1 for r in results if r.status == "timeout"),
        "error": sum(1 for r in results if r.status == "error"),
    }

    byHost = hostBreakdown(results)
    report_data = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "summary": summary,
        "by_host": byHost,
        "results": [asdict(r) for r in results],
    }

    # Markdown report
    md_lines = [
        "# Evidence Health Report",
        f"**Generated:** {report_data['generated_at']}",
        "",
        "## Summary",
        f"- Total URLs: {summary['total']}",
        f"- Alive: {summary['alive']}",
        f"- Redirect: {summary['redirect']}",
        f"- Dead: {summary['dead']}",
        f"- Throttled (host rate-limited the checker; not counted as an issue): {summary['throttled']}",
        f"- Timeout: {summary['timeout']}",
        f"- Error: {summary['error']}",
        "",
    ]

    if byHost:
        md_lines.append("## Non-alive results by host")
        md_lines.append("")
        md_lines.append("| Host | Status | Code | Count |")
        md_lines.append("|---|---|---|---|")
        for row in byHost:
            md_lines.append(f"| {row['host']} | {row['status']} | {row['http_code'] or '-'} | {row['count']} |")
        md_lines.append("")

    dead_or_bad = [r for r in results if r.status in ISSUE_STATUSES]
    if dead_or_bad:
        md_lines.append("## Issues Found")
        md_lines.append("")
        md_lines.append("| Skill | Type | Status | Code | URL |")
        md_lines.append("|---|---|---|---|---|")
        for r in dead_or_bad:
            md_lines.append(f"| `{r.skill_id}` | {r.evidence_type} | {r.status} | {r.http_code or '-'} | {r.url} |")
        md_lines.append("")
    else:
        md_lines.append("## All URLs Healthy")
        md_lines.append("")

    md_content = "\n".join(md_lines)
    json_content = json.dumps(report_data, indent=2, ensure_ascii=False)

    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        json_path = os.path.join(output_dir, "evidence-health.json")
        md_path = os.path.join(output_dir, "evidence-health.md")
        with open(json_path, "w", encoding="utf-8") as f:
            f.write(json_content + "\n")
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md_content + "\n")
        return json_path, md_path
    else:
        print(md_content)
        return "", ""


def hostBreakdown(results: list[URLResult]) -> list[dict]:
    """Count non-alive results by (host, status, http_code), largest first."""
    counts = Counter(
        (hostOf(r.url), r.status, r.http_code) for r in results if r.status != "alive"
    )
    rows = [
        {"host": host, "status": status, "http_code": code, "count": n}
        for (host, status, code), n in counts.items()
    ]
    rows.sort(key=lambda row: (-row["count"], row["host"], row["status"], row["http_code"] or 0))
    return rows


def collect_generic_urls():
    if not os.path.isfile(GRAPH_PATH):
        return []
    with open(GRAPH_PATH, "r", encoding="utf-8") as f:
        graph = json.load(f)
    items = []
    for skill in graph.get("skills", []):
        skill_id = skill["id"]
        for idx, ev in enumerate(skill.get("evidence", [])):
            url = ev.get("source") or ev.get("url")
            if url and url.startswith("http"):
                ev_type = ev.get("type") or ev.get("class", "?")
                items.append((url, skill_id, idx, ev_type))
    return items


def collect_named_urls():
    items = []
    md_files = glob.glob(os.path.join(NAMED_DIR, "**", "*.md"), recursive=True)
    for path in sorted(md_files):
        with open(path, "r", encoding="utf-8-sig") as f:
            content = f.read()
        frontmatter, _body = splitRecordFences(content, path)
        if frontmatter is None:
            continue
        data = yaml.safe_load(frontmatter)
        if not isinstance(data, dict):
            continue
        skill_id = data.get("id", os.path.basename(path).replace(".md", ""))

        gh = data.get("links", {}).get("github") if isinstance(data.get("links"), dict) else None
        if gh and gh.startswith("http"):
            items.append((gh, skill_id, -1, "links.github"))

        for idx, ev in enumerate(data.get("evidence", [])):
            if not isinstance(ev, dict):
                continue
            url = ev.get("source") or ev.get("url")
            if url and url.startswith("http"):
                ev_type = ev.get("type") or ev.get("class", "evidence")
                items.append((url, skill_id, idx, ev_type))
    return items


def main():
    parser = argparse.ArgumentParser(description="Verify evidence source URLs concurrently")
    parser.add_argument("--scope", choices=["all", "generic", "named"], default="all", help="Scope of check (default: all)")
    parser.add_argument("--output", "-o", help="Output directory for reports")
    parser.add_argument("--strict", action="store_true", help="Exit 1 if any dead URLs found")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT, help="HTTP timeout in seconds")
    parser.add_argument("--concurrency", "-c", type=int, default=DEFAULT_CONCURRENCY, help="Concurrent worker threads")
    parser.add_argument("--per-host", type=int, default=DEFAULT_PER_HOST, help=f"Max concurrent requests to one host (default: {DEFAULT_PER_HOST})")
    parser.add_argument("--retries", type=int, default=DEFAULT_RETRIES, help=f"Retries for a throttled URL (default: {DEFAULT_RETRIES})")
    args = parser.parse_args()
    if args.concurrency < 1 or args.per_host < 1 or args.retries < 0:
        parser.error("--concurrency and --per-host must be >= 1 and --retries >= 0")
    limiter = HostLimiter(args.per_host)

    items_to_check = []
    if args.scope in ("all", "generic"):
        items_to_check.extend(collect_generic_urls())
    if args.scope in ("all", "named"):
        items_to_check.extend(collect_named_urls())

    # Deduplicate by (url, skill_id)
    seen = set()
    unique_items = []
    for item in items_to_check:
        key = (item[0], item[1])
        if key not in seen:
            seen.add(key)
            unique_items.append(item)

    print(
        f"Checking {len(unique_items)} unique evidence URLs ({args.scope} scope) with "
        f"{args.concurrency} threads, at most {args.per_host} per host..."
    )

    def check_worker(item):
        url, skill_id, idx, ev_type = item
        status, code, latency, detail = check_url(url, timeout=args.timeout, retries=args.retries, limiter=limiter)
        return URLResult(
            url=url,
            skill_id=skill_id,
            evidence_index=idx,
            evidence_type=ev_type,
            status=status,
            http_code=code,
            latency_ms=latency,
            detail=detail,
        )

    results: list[URLResult] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as executor:
        for res in executor.map(check_worker, unique_items):
            results.append(res)
            icon = {"alive": ".", "redirect": "~", "dead": "X", "throttled": "R", "timeout": "T", "error": "!"}
            sys.stdout.write(icon.get(res.status, "?"))
            sys.stdout.flush()

    print()

    json_path, md_path = generate_report(results, args.output)
    if args.output:
        print(f"\nReports written to: {json_path}, {md_path}")

    dead_count = sum(1 for r in results if r.status in ISSUE_STATUSES)
    throttled_count = sum(1 for r in results if r.status == "throttled")
    if throttled_count:
        print(f"\n{throttled_count} URL(s) stayed throttled after retries (not counted as issues).")
    if dead_count:
        print(f"\n⚠ {dead_count} URL(s) have issues.")
        if args.strict:
            sys.exit(1)
    else:
        print("\n✅ All evidence URLs are healthy.")


if __name__ == "__main__":
    main()
