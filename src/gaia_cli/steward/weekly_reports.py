"""Observe published weekly reports from a pinned Git tree, never the worktree."""

from __future__ import annotations

import json
import math
import os
import re
import subprocess
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterator
from urllib.parse import urljoin, urlsplit

from gaia_cli.steward.models import Observation, Subject
# Founder-gated: which weeks may be missing without a finding.
from gaia_cli.steward.policy import WEEKLYFIRSTWEEK as FIRST_WEEK, WEEKLYSKIPS as INTENTIONAL_SKIPS
from gaia_cli.steward.primitives.files import SensorUnavailable
from gaia_cli.steward.primitives.inputs import parse_instant

PUBLICATION_REF = "refs/remotes/origin/main"
API = "docs/api/v1/reports"
SITE = "docs/reports"
JSON_INDEX = f"{API}/index.json"
HTML_INDEX = f"{SITE}/index.html"
ORIGIN = "https://gaiaskilltree.com"
# Monday 08:00 UTC (weekly-content-engine.yml). Allow two days after that
# run for publication approval, and in all cases exclude the whole current week.
RUN_TIME = time(8, tzinfo=timezone.utc)
GRACE = timedelta(days=2)
WEEK = r"[0-9]{4}-[0-9]{2}"
OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
MAX_BLOB = 2 * 1024 * 1024
SECTIONS = ("trending", "ascended", "contested")
SKILL_URL = "/named/#explorer/"
SKILL_ID = re.compile(r"[^\s/?#]+/[^\s/?#]+")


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
    try:
        return parsed.astimezone(timezone.utc)
    except OverflowError as exc:
        raise ValueError("invalid report timestamp") from exc


def _unique(pairs: list[tuple]) -> dict:
    result: dict = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _invalid_constant(_value: str) -> None:
    raise ValueError("invalid JSON constant")


def decodeJson(text: str) -> object:
    try:
        return json.loads(text, object_pairs_hook=_unique, parse_constant=_invalid_constant)
    except RecursionError as exc:
        raise ValueError("JSON exceeds nesting limit") from exc


def json_object(text: str) -> dict:
    value = decodeJson(text)
    if not isinstance(value, dict):
        raise ValueError("expected JSON object")
    return value


def _metadata(row: dict, week: str) -> bool:
    return (row.get("reportId") == week and type(row.get("isoYear")) is int
            and row["isoYear"] == int(week[:4]) and type(row.get("isoWeek")) is int
            and row["isoWeek"] == int(week[5:]) and row.get("salvageLayer") in ("L1", "L2", "L3"))


def nonblank(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def finiteNumber(value: object) -> bool:
    return type(value) is int or (type(value) is float and math.isfinite(value))


def localUrl(url: str) -> str:
    # Normalize only the two published spellings, not similar domains/targets.
    return url.removeprefix(ORIGIN) if url.startswith(ORIGIN + "/") else url


def validSkill(entry: object, section: str) -> bool:
    if not isinstance(entry, dict):
        return False
    skill = entry.get("id")
    url = entry.get("url")
    if (not isinstance(skill, str) or not SKILL_ID.fullmatch(skill)
            or not isinstance(url, str) or localUrl(url) != SKILL_URL + skill
            or not nonblank(entry.get("level")) or not finiteNumber(entry.get("trustMagnitude"))
            or "trustGrade" not in entry or not (entry["trustGrade"] is None or nonblank(entry["trustGrade"]))):
        return False
    if section == "contested":
        return type(entry.get("origin")) is bool
    if not nonblank(entry.get("name")) or entry.get("contributor") != skill.split("/", 1)[0]:
        return False
    if section == "trending":
        return (type(entry.get("isNew")) is bool and finiteNumber(entry.get("trendingScore"))
                and finiteNumber(entry.get("tmDelta")))
    instant(entry.get("ascendedAt"))
    return "previousLevel" in entry and (entry["previousLevel"] is None or nonblank(entry["previousLevel"]))


def uniqueEntries(entries: list, key: str) -> bool:
    # Called after validating the relevant identity fields.
    return len({entry[key] for entry in entries}) == len(entries)


def validBucket(bucket: object) -> bool:
    if not isinstance(bucket, dict):
        return False
    skills = bucket.get("skills")
    count = bucket.get("implementations")
    return (nonblank(bucket.get("genericSkillRef")) and finiteNumber(bucket.get("topTM"))
            and isinstance(skills, list) and type(count) is int and count == len(skills) >= 2
            and all(validSkill(skill, "contested") for skill in skills) and uniqueEntries(skills, "id"))


def read_report(text: str, week: str) -> dict:
    report = json_object(text)
    instant(report.get("generatedAt"))
    urls, sections = report.get("urls"), report.get("sections")
    monday = week_date(week)
    if monday is None or monday <= date.min + timedelta(days=6):
        raise ValueError("invalid report week")
    previous = week_label(monday - timedelta(weeks=1))
    if (set(report) != {"schemaVersion", "reportId", "isoYear", "isoWeek", "generatedAt", "generator",
                        "generatorVersion", "salvageLayer", "sections", "urls"}
            or not _metadata(report, week) or report.get("schemaVersion") != "1.0.0"
            or report.get("generator") != "gaia-content-engine"
            or not nonblank(report.get("generatorVersion"))
            or not isinstance(urls, dict) or urls.get("canonical") != f"{ORIGIN}/reports/{week}/"
            or urls.get("json") not in (f"/api/v1/reports/{week}.json", f"{ORIGIN}/api/v1/reports/{week}.json")
            or urls.get("archive") not in ("/reports/", f"{ORIGIN}/reports/")
            or set(urls) != {"canonical", "json", "previous", "archive"}
            or urls.get("previous") not in ("", f"/reports/{previous}/", f"{ORIGIN}/reports/{previous}/")
            or not isinstance(sections, dict) or set(sections) != set(SECTIONS)):
        raise ValueError("canonical report contract mismatch")
    for key, section in sections.items():
        if (not isinstance(section, dict) or not nonblank(section.get("title"))
                or not isinstance(entries := section.get("entries"), list)):
            raise ValueError(f"canonical {key} report section invalid")
        if key == "contested":
            valid = all(validBucket(entry) for entry in entries) and uniqueEntries(entries, "genericSkillRef")
        else:
            valid = all(validSkill(entry, key) for entry in entries) and uniqueEntries(entries, "id")
        if not valid:
            raise ValueError(f"canonical {key} report entries invalid")
    if not any(section["entries"] for section in sections.values()):
        raise ValueError("canonical report has no populated sections")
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
                self.readStructured("".join(self._ld))
                self._ld = None

    def readStructured(self, text: str) -> None:
        try:
            self.structured.append(json_object(text))
        except ValueError:
            self.structured.append({})


VOID_TAGS = frozenset("area base br col embed hr img input link meta param source track wbr".split())


def normalizeText(text: str) -> str:
    return " ".join(text.split())


@dataclass
class BodyElement:
    tag: str
    attrs: dict[str, str | None]
    hidden: bool = False
    children: list[BodyElement | str] = field(default_factory=list)

    def find(self, tag: str, css: str = "", **attrs: str) -> Iterator[BodyElement]:
        for child in self.children:
            if isinstance(child, BodyElement) and not child.hidden:
                if (child.tag == tag and (not css or css in (child.attrs.get("class") or "").split())
                        and all(child.attrs.get(key) == value for key, value in attrs.items())):
                    yield child
                yield from child.find(tag, css, **attrs)

    def textParts(self) -> Iterator[str]:
        for child in self.children:
            if isinstance(child, str):
                yield child
            elif not child.hidden:
                yield from child.textParts()

    def label(self) -> str:
        return normalizeText("".join(self.textParts()))


class PermanentReportHTML(ReportHTML):
    """Read the publisher's static report body without executing JS or CSS."""

    def __init__(self, text: str):
        self.body: BodyElement | None = None
        self._stack: list[BodyElement] = []
        self.broken_body = False
        super().__init__(text)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        super().handle_starttag(tag, attrs)
        if self._ignored or (tag != "body" and not self._stack):
            return
        if len(self._stack) >= 100:
            raise ValueError("report HTML exceeds body nesting limit")
        attr = dict(attrs)
        element = BodyElement(tag, attr, "hidden" in attr or attr.get("aria-hidden") == "true")
        if tag == "body":
            if self.body is not None:
                self.broken_body = True
                return
            self.body = element
        else:
            self._stack[-1].children.append(element)
        if tag not in VOID_TAGS:
            self._stack.append(element)

    def handle_data(self, data: str) -> None:
        super().handle_data(data)
        if self._stack and not self._ignored:
            self._stack[-1].children.append(data)

    def handle_endtag(self, tag: str) -> None:
        if self._stack and not self._ignored and tag not in VOID_TAGS:
            if self._stack[-1].tag == tag:
                self._stack.pop()
            else:
                self.broken_body = True
        super().handle_endtag(tag)

    def readStructured(self, text: str) -> None:
        # The weekly page shipped a single Article before switching to an array
        # with Article + NewsArticle. Do not change the archive parser's contract.
        try:
            value = decodeJson(text)
            records = value if isinstance(value, list) else [value]
            if not records or any(not isinstance(record, dict) or not record for record in records):
                raise ValueError("invalid report JSON-LD")
            self.structured.extend(records)
        except ValueError:
            self.structured.append({})

    def main(self) -> BodyElement | None:
        if self.body is None or self.body.hidden or self.broken_body or self._stack:
            return None
        mains = list(self.body.find("main", "report-shell"))
        return mains[0] if len(mains) == 1 else None


def reportLinks(section: BodyElement) -> list[tuple[str, str]]:
    return [(localUrl(anchor.attrs.get("href") or ""), anchor.label()) for anchor in section.find("a", "rt-skill")]


def validSection(section: BodyElement, key: str, data: dict | None) -> tuple[bool, bool]:
    headings = [el.label() for el in section.find("h2", id=f"{key}Heading")]
    links = reportLinks(section)
    empty = [el.label() for el in section.find("p", "report-empty")]
    if len(headings) != 1 or not headings[0]:
        return False, False
    if links:
        if empty or any(not label or not url.startswith(SKILL_URL) or not SKILL_ID.fullmatch(url[len(SKILL_URL):])
                        for url, label in links):
            return False, False
    elif len(empty) != 1 or not empty[0]:
        return False, False
    if data is not None and headings != [normalizeText(data["title"])]:
        return False, False
    if key == "contested":
        groups = list(section.find("div", "report-space"))
        actual = []
        for group in groups:
            refs = [el.label() for el in group.find("span", "report-space-ref")]
            group_links = reportLinks(group)
            if len(refs) != 1 or not refs[0] or not group_links:
                return False, False
            actual.append((refs[0], group_links))
        if links != [link for _, group_links in actual for link in group_links]:
            return False, False
        if data is not None:
            expected = [(normalizeText(bucket["genericSkillRef"]),
                         [(localUrl(s["url"]), s["id"]) for s in bucket["skills"]]) for bucket in data["entries"]]
            return actual == expected, bool(links)
    elif data is not None:
        return links == [(localUrl(e["url"]), normalizeText(e["name"])) for e in data["entries"]], bool(links)
    return True, bool(links)


def report_html_valid(text: str, week: str, report: dict | None = None) -> bool:
    page = PermanentReportHTML(text)
    monday = week_date(week)
    main = page.main()
    if (monday is None or main is None or page.has_base or page.canonical != [f"{ORIGIN}/reports/{week}/"]
            or [localUrl(url) for url in page.alternates] != [f"/api/v1/reports/{week}.json"]
            or [el.label() for el in main.find("h1")] != [f"What moved, week {int(week[5:])}."]
            or [el.label() for el in main.find("p", "report-eyebrow")] != [f"Weekly Report · ISO {week[:4]}-W{week[5:]}"]):
        return False
    for item in page.structured:
        if not item or (item.get("@type") in ("Article", "NewsArticle")
                        and (item.get("url") != page.canonical[0] or item.get("headline") != f"Gaia Weekly Report — {week}")):
            return False
    meta = [el.label() for el in main.find("span", "rm-item")]
    if (len(meta) != 3 or not re.fullmatch(r"Generated [0-9]{4}-[0-9]{2}-[0-9]{2}", meta[0])
            or meta[1] not in ("Salvage layer L1", "Salvage layer L2", "Salvage layer L3")
            or not re.fullmatch(r"Generator gaia-content-engine v\S+", meta[2])):
        return False
    nav = [localUrl(a.attrs.get("href") or "") for element in main.find("nav", "report-navlinks") for a in element.find("a")]
    if nav[-2:] != ["/reports/", f"/api/v1/reports/{week}.json"]:
        return False
    if report is not None:
        expected_meta = [f"Generated {report['generatedAt'][:10]}", f"Salvage layer {report['salvageLayer']}",
                         f"Generator gaia-content-engine v{report['generatorVersion']}"]
        if meta != expected_meta or nav[-2:] != [localUrl(report["urls"][key]) for key in ("archive", "json")]:
            return False
    declared = report["urls"]["previous"] if report is not None else ""
    if declared:
        if nav[:-2] != [localUrl(declared)]:
            return False
    elif len(nav) > 2:
        # A data file keeps an empty "previous" when that week was published after it. The data is history and
        # stays, but the page may link the real previous week, and nothing else.
        if monday <= date.min + timedelta(days=6) or nav[:-2] != [f"/reports/{week_label(monday - timedelta(weeks=1))}/"]:
            return False
    sections = list(main.find("section", "report-section"))
    if [s.attrs.get("aria-labelledby") for s in sections] != [f"{key}Heading" for key in SECTIONS]:
        return False
    results = [validSection(section, key, report["sections"][key] if report is not None else None)
               for key, section in zip(SECTIONS, sections)]
    return all(valid for valid, _ in results) and any(populated for _, populated in results)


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
                elif not report_html_valid(text, label, report):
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
                # An archive anomaly can make an apparently missing index member meaningless;
                # such debt stays visible but cannot commission a write.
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
