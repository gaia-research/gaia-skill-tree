"""Observe published weekly reports from a pinned Git tree, never the worktree."""

from __future__ import annotations

import json
import os
import re
import subprocess
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from gaia_cli.steward.models import Observation, Subject
from gaia_cli.steward.primitives.files import SensorUnavailable
from gaia_cli.steward.primitives.inputs import parse_instant

PUBLICATION_REF = "refs/remotes/origin/main"
API = "docs/api/v1/reports"
SITE = "docs/reports"
JSON_INDEX = f"{API}/index.json"
HTML_INDEX = f"{SITE}/index.html"
ORIGIN = "https://gaiaskilltree.com"
FIRST_WEEK = date.fromisocalendar(2026, 28, 1)
# Monday 08:00 UTC (weekly-content-engine.yml). Allow two days after that
# run for publication approval, and in all cases exclude the whole current week.
RUN_TIME = time(8, tzinfo=timezone.utc)
GRACE = timedelta(days=2)
# Only exact weeks with a documented founder disposition may be added here.
INTENTIONAL_SKIPS: dict[str, str] = {}
WEEK = r"[0-9]{4}-[0-9]{2}"
OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
MAX_BLOB = 2 * 1024 * 1024


def git(root: Path, *args: str) -> subprocess.CompletedProcess[bytes]:
    try:
        return subprocess.run(
            ["git", "-C", str(root), *args], capture_output=True, timeout=15,
            env={**os.environ, "GIT_NO_REPLACE_OBJECTS": "1", "GIT_NO_LAZY_FETCH": "1"},
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise SensorUnavailable("weekly report Git input is unavailable") from exc


def published_commit(root: Path) -> str:
    result = git(root, "rev-parse", "--verify", "--quiet", f"{PUBLICATION_REF}^{{commit}}")
    commit = result.stdout.decode("ascii", errors="replace").strip()
    if result.returncode or not OID.fullmatch(commit):
        raise SensorUnavailable("weekly reports require a local origin/main commit; feature worktrees and PR refs are not publications")
    return commit


def week_date(label: object) -> date | None:
    if not isinstance(label, str) or not re.fullmatch(WEEK, label):
        return None
    try:
        return date.fromisocalendar(int(label[:4]), int(label[5:]), 1)
    except ValueError:
        return None


def week_label(day: date) -> str:
    year, week, _ = day.isocalendar()
    return f"{year:04d}-{week:02d}"


def week_paths(week: str) -> tuple[str, str]:
    return f"{API}/{week}.json", f"{SITE}/{week}/index.html"


def instant(value: object) -> datetime:
    if not isinstance(value, str):
        raise ValueError("invalid report timestamp")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("missing report timestamp offset")
    return parsed.astimezone(timezone.utc)


def _unique(pairs: list[tuple]) -> dict:
    result: dict = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _invalid_constant(_value: str) -> None:
    raise ValueError("invalid JSON constant")


def json_object(text: str) -> dict:
    value = json.loads(text, object_pairs_hook=_unique, parse_constant=_invalid_constant)
    if not isinstance(value, dict):
        raise ValueError("expected JSON object")
    return value


def _metadata(row: dict, week: str) -> bool:
    return (row.get("reportId") == week and type(row.get("isoYear")) is int
            and row["isoYear"] == int(week[:4]) and type(row.get("isoWeek")) is int
            and row["isoWeek"] == int(week[5:]) and row.get("salvageLayer") in ("L1", "L2", "L3"))


def read_report(text: str, week: str) -> dict:
    report = json_object(text)
    instant(report.get("generatedAt"))
    urls, sections = report.get("urls"), report.get("sections")
    previous = week_label(week_date(week) - timedelta(weeks=1))
    if (set(report) != {"schemaVersion", "reportId", "isoYear", "isoWeek", "generatedAt", "generator",
                        "generatorVersion", "salvageLayer", "sections", "urls"}
            or not _metadata(report, week) or report.get("schemaVersion") != "1.0.0"
            or report.get("generator") != "gaia-content-engine"
            or not isinstance(report.get("generatorVersion"), str) or not report["generatorVersion"]
            or not isinstance(urls, dict) or urls.get("canonical") != f"{ORIGIN}/reports/{week}/"
            or urls.get("json") not in (f"/api/v1/reports/{week}.json", f"{ORIGIN}/api/v1/reports/{week}.json")
            or urls.get("archive") not in ("/reports/", f"{ORIGIN}/reports/")
            or set(urls) != {"canonical", "json", "previous", "archive"}
            or urls.get("previous") not in ("", f"/reports/{previous}/", f"{ORIGIN}/reports/{previous}/")
            or not isinstance(sections, dict) or set(sections) != {"trending", "ascended", "contested"}):
        raise ValueError("canonical report contract mismatch")
    for key in ("trending", "ascended", "contested"):
        section = sections.get(key)
        if (not isinstance(section, dict) or not isinstance(section.get("title"), str)
                or not isinstance(section.get("entries"), list)
                or any(not isinstance(entry, dict) for entry in section["entries"])):
            raise ValueError("canonical report section invalid")
    return report


def read_index(text: str) -> dict:
    index = json_object(text)
    instant(index.get("generatedAt"))
    if index.get("schemaVersion") != "1.0.0" or not isinstance(index.get("reports"), list):
        raise ValueError("invalid archive JSON contract")
    return index


def index_row_valid(row: dict, week: str, report: dict | None) -> bool:
    try:
        instant(row.get("generatedAt"))
    except ValueError:
        return False
    return (set(row) == {"reportId", "url", "json", "generatedAt", "salvageLayer", "isoYear", "isoWeek"}
            and _metadata(row, week) and row.get("url") == f"/reports/{week}/"
            and row.get("json") == f"/api/v1/reports/{week}.json"
            and (report is None or all(row.get(key) == report[key] for key in ("generatedAt", "salvageLayer"))))


class ReportHTML(HTMLParser):
    def __init__(self, text: str):
        super().__init__()
        self.canonical: list[str] = []
        self.alternates: list[str] = []
        self.anchors: list[tuple[str, str]] = []
        self._anchor: tuple[str, list[str]] | None = None
        self.structured: list[dict] = []
        self._ld: list[str] | None = None
        self._ignored: list[str] = []
        self.has_base = False
        try:
            self.feed(text)
            self.close()
        except AssertionError as exc:
            raise ValueError("invalid HTML declaration") from exc

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        if tag in ("script", "style", "template", "noscript"):
            if not self._ignored and tag == "script" and attr.get("type") == "application/ld+json":
                self._ld = []
            self._ignored.append(tag)
        elif not self._ignored:
            href = attr.get("href") or ""
            if tag == "base":
                self.has_base = True
            elif tag == "a" and href:
                if self._anchor is not None:
                    self.handle_endtag("a")
                self._anchor = (href, [])
            elif tag == "link" and attr.get("rel") == "canonical":
                self.canonical.append(href)
            elif tag == "link" and attr.get("rel") == "alternate" and attr.get("type") == "application/json":
                self.alternates.append(href)

    def handle_data(self, data: str) -> None:
        if self._ld is not None:
            self._ld.append(data)
        if self._anchor is not None and not self._ignored:
            self._anchor[1].append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._anchor is not None and not self._ignored:
            href, label = self._anchor
            self.anchors.append((href, "".join(label)))
            self._anchor = None
        if self._ignored and tag == self._ignored[-1]:
            self._ignored.pop()
            if self._ld is not None and not self._ignored:
                try:
                    self.structured.append(json_object("".join(self._ld)))
                except ValueError:
                    self.structured.append({})
                self._ld = None


def report_html_valid(text: str, week: str) -> bool:
    page = ReportHTML(text)
    return (not page.has_base and page.canonical == [f"{ORIGIN}/reports/{week}/"] and len(page.alternates) == 1
            and page.alternates[0] in (f"/api/v1/reports/{week}.json", f"{ORIGIN}/api/v1/reports/{week}.json"))


def archive_links(page: ReportHTML) -> tuple[Counter, Counter]:
    """Count canonical links separately from malformed targets claiming a week."""
    links: Counter = Counter()
    wrong: Counter = Counter()
    for href, title in page.anchors:
        heading = re.fullmatch(r"Week\s+([0-9]{1,2}),\s*([0-9]{4})", title.strip())
        claimed = f"{heading[2]}-{int(heading[1]):02d}" if heading else None
        try:
            url = urlsplit(urljoin(f"{ORIGIN}/reports/", href))
        except ValueError:
            if claimed:
                wrong[claimed] += 1
            continue
        match = re.fullmatch(r"/reports/([^/]+)(?:/index\.html|/)?", url.path)
        if claimed and url.geturl() != f"{ORIGIN}/reports/{claimed}/":
            wrong[claimed] += 1
            continue
        if not match:
            continue
        label = match[1]
        if not re.fullmatch(r"[0-9]{4}-(?:W?[0-9]{1,3})", label):
            continue
        if not week_date(label) or url.geturl() != f"{ORIGIN}/reports/{label}/":
            wrong[label] += 1
        else:
            links[label] += 1
    return links, wrong


def archive_shell_valid(page: ReportHTML) -> bool:
    return (not page.has_base and page.canonical == [f"{ORIGIN}/reports/"]
            and page.alternates == ["/api/v1/reports/index.json"]
            and any(item.get("@type") == "CollectionPage" and item.get("url") == f"{ORIGIN}/reports/"
                    for item in page.structured) and all(page.structured))


class ArchiveTree:
    def __init__(self, root: Path, commit: str):
        self.root = root
        result = git(root, "ls-tree", "-rz", "--full-tree", commit, "--", API, SITE)
        if result.returncode:
            raise SensorUnavailable("weekly report Git tree is unreadable")
        self.entries: dict[str, tuple[bytes, str]] = {}
        for record in result.stdout.split(b"\0"):
            if record:
                meta, path = record.split(b"\t", 1)
                mode, _kind, oid = meta.split()
                # Non-UTF8 unrelated paths cannot masquerade as a canonical week.
                self.entries[path.decode("utf-8", errors="surrogateescape")] = (mode, oid.decode("ascii"))

    def raw(self, path: str) -> bytes | None:
        if path not in self.entries:
            return None
        mode, oid = self.entries[path]
        if mode != b"100644":
            raise ValueError("report path is not a regular non-executable file")
        size = git(self.root, "cat-file", "-s", oid)
        if size.returncode:
            raise SensorUnavailable("weekly report Git blob is unavailable")
        if int(size.stdout) > MAX_BLOB:
            raise SensorUnavailable("weekly report exceeds read safety limit")
        blob = git(self.root, "cat-file", "blob", oid)
        if blob.returncode or len(blob.stdout) != int(size.stdout):
            raise SensorUnavailable("weekly report Git blob is unreadable")
        return blob.stdout

    def read(self, path: str) -> str | None:
        raw = self.raw(path)
        return raw.decode("utf-8") if raw is not None else None


class WeeklyReportSensor:
    id = "weekly-report-archive"
    debt_kinds = ("weekly_report_gap",)
    routine_ids = (12,)
    publication_ref = PUBLICATION_REF
    # Enumerate the whole supported calendar, but resolve only by explicit
    # healthy proof (not by absence after a clock change or skip ruling).
    resolution_scope = "observed-only"

    def scan(self, repo_root: Path, observed_at: str) -> list[Observation]:
        now = parse_instant(observed_at, "weekly observation time")
        current = week_date(week_label(now.date()))
        assert current is not None
        commit = published_commit(repo_root)
        tree = ArchiveTree(repo_root, commit)
        observations = []
        archive_issues = []
        malformed_row_identity = False
        rows: dict[str, list[dict]] = defaultdict(list)
        links: Counter = Counter()
        wrong: Counter = Counter()
        try:
            index = tree.read(JSON_INDEX)
            if index is None:
                raise ValueError("archive JSON missing")
            for row in read_index(index)["reports"]:
                if not isinstance(row, dict) or not week_date(row.get("reportId")):
                    archive_issues.append("archive-json-invalid-row")
                    malformed_row_identity = True
                else:
                    rows[row["reportId"]].append(row)
            json_known = True
        except ValueError:
            json_known = False
            archive_issues.append("archive-json-missing-or-invalid")
        try:
            html = tree.read(HTML_INDEX)
            if html is None:
                raise ValueError("archive HTML missing")
            page = ReportHTML(html)
            links, wrong = archive_links(page)
            html_known = archive_shell_valid(page)
        except ValueError:
            html_known = False
        if not html_known:
            archive_issues.append("archive-html-missing-or-invalid-contract")

        identities = set(rows) | set(links) | set(wrong)
        for path in tree.entries:
            match = re.fullmatch(rf"(?:{API}/([^/]+)\.json|{SITE}/([^/]+)/index\.html)", path)
            if match and re.fullmatch(r"[0-9]{4}-W?[0-9]{1,3}", label := match[1] or match[2]):
                identities.add(label)
        for label in sorted(identities):
            day = week_date(label)
            if day is None or day < FIRST_WEEK or day > current:
                archive_issues.append(f"out-of-range-or-invalid-week:{label}")

        day = FIRST_WEEK
        through = None
        while day < current and now >= datetime.combine(day, RUN_TIME) + GRACE:
            label = through = week_label(day)
            day += timedelta(weeks=1)
            if label in INTENTIONAL_SKIPS:
                continue
            report_path, page_path = week_paths(label)
            findings: list[str] = []
            report = None
            try:
                text = tree.read(report_path)
                if text is None:
                    findings.append("missing-report-json")
                else:
                    report = read_report(text, label)
            except ValueError:
                findings.append("invalid-or-mismatched-report-json")
            try:
                text = tree.read(page_path)
                if text is None:
                    findings.append("missing-report-html")
                elif not report_html_valid(text, label):
                    findings.append("invalid-or-mismatched-report-html")
            except ValueError:
                findings.append("invalid-or-mismatched-report-html")
            if json_known:
                count = len(rows[label])
                if count == 0 and not malformed_row_identity:
                    findings.append("missing-archive-json-row")
                elif count > 1:
                    findings.append("duplicate-archive-json-row")
                if any(not index_row_valid(row, label, report) for row in rows[label]):
                    findings.append("invalid-or-mismatched-archive-json-row")
            if html_known:
                if not links[label]:
                    findings.append("missing-archive-html-link")
                elif links[label] > 1:
                    findings.append("duplicate-archive-html-link")
                if wrong[label]:
                    findings.append("invalid-or-mismatched-archive-html-link")
            if findings or (json_known and html_known and not malformed_row_identity):
                eligible = not archive_issues and all(item.startswith("missing-") for item in findings)
                observations.append(self._observation(label, findings, commit, observed_at, bool(findings) and eligible))

        observations.append(self._observation("archive", sorted(set(archive_issues)), commit, observed_at, False, {
            "coverageFrom": week_label(FIRST_WEEK), "assessedThrough": through,
            "currentWeekExcluded": week_label(current), "intentionalSkips": dict(INTENTIONAL_SKIPS),
            "graceAfterMonday0800UtcHours": int(GRACE.total_seconds() // 3600),
            "jsonIndexReadable": json_known, "htmlIndexReadable": html_known,
            "jsonMembershipComplete": json_known and not malformed_row_identity,
            "coverageLimits": ["local origin/main snapshot only; remote freshness requires a separate fetch",
                               "no PR, retained-artifact, historical source or live-site census"],
        }))
        # A report-archive anomaly can make an apparently missing index member
        # meaningless; these debts remain visible but cannot commission a write.
        return observations

    def _observation(self, subject: str, findings: list[str], commit: str, at: str,
                     eligible: bool, coverage: dict | None = None) -> Observation:
        state = {"findings": findings, "mainCommit": commit, **(coverage or {})}
        if findings:
            state["laneEligible"] = eligible
            if not eligible:
                state["laneIneligibleReason"] = "archive integrity or an existing report needs reviewed diagnosis; additive recovery is not proven"
        return Observation(
            kind="weekly_report_gap", subject=Subject(type="weekly-report", id=subject),
            observed_at=at, source=self.id, status="drift" if findings else "healthy",
            current_state={"expected": "complete published weekly archive"}, observed_state=state,
            confidence=1.0, provenance={"publicationRef": PUBLICATION_REF, "mainCommit": commit},
        )
