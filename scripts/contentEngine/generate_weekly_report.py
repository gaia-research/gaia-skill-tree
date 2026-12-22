#!/usr/bin/env python3
"""Generate Gaia's weekly content-engine report.

Reads Sprint B's trending API surface (docs/api/v1/trending/{7d,ascended,contested}.json)
and produces a report keyed by ISO year+week (%G-%V).

Publish gate: `GAIA_CONTENT_ENGINE_PUBLISH` (or --publish flag). Unset/0 writes
docs/reports/DRAFT/YYYY-WW.md (gitignored). 1 writes both the canonical JSON
under docs/api/v1/reports/YYYY-WW.json and the public HTML at
docs/reports/YYYY-WW/index.html, and rebuilds the archive index.

Invariants (Sprint F frozen):
  - URL /reports/YYYY-WW/         — SEO permanent, tweetable
  - Canonical JSON shape          — SDK contract
  - ISO week format %G-%V         — disagrees with %Y-%W at year boundaries

Public functions are camelCase (workspace rule); module filename keeps the
underscore per repo precedent (build_docs.py, check_nav_mounts.py).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Repo root is three parents up: contentEngine/ → scripts/ → repo root
ROOT = Path(__file__).resolve().parents[2]

# Make the sibling scripts/contentEngine/ package importable when this file is
# invoked directly (`python scripts/contentEngine/generate_weekly_report.py`).
# `scripts/` is intentionally NOT a Python package, so we drop this file's
# parent onto sys.path and import bare ("synthesizer") rather than dotted.
_PKG_DIR = Path(__file__).resolve().parent
if str(_PKG_DIR) not in sys.path:
    sys.path.insert(0, str(_PKG_DIR))

# `publication_context` lives one level up in scripts/ and is imported bare by
# `_isoNow()` / `run()`. When this file runs as a script, sys.path[0] is
# scripts/contentEngine/, so scripts/ must be added explicitly or the import
# raises ModuleNotFoundError (regression from #2172).
_SCRIPTS_DIR = _PKG_DIR.parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.append(str(_SCRIPTS_DIR))

# ---------------------------------------------------------------------------
# ISO week helpers
# ---------------------------------------------------------------------------


def isoYearWeek(dt: datetime) -> tuple[int, int]:
    """Return (isoYear, isoWeek) using %G-%V semantics.

    Note: ISO year != calendar year at boundaries. 2026-01-01 is a Thursday, so
    ISO week 53 of 2025 ends on 2026-01-04.  %Y and %W would return (2026, 0),
    which is wrong for our permanent-URL semantics.
    """
    isoCal = dt.isocalendar()
    return isoCal.year, isoCal.week


def weekLabel(year: int, week: int) -> str:
    """YYYY-WW zero-padded — the URL-facing label."""
    return f"{year:04d}-{week:02d}"


def prevWeekLabel(year: int, week: int) -> str:
    """Return the label for the ISO week preceding (year, week)."""
    # Anchor to Monday of the given ISO week, subtract 7 days, re-derive ISO.
    monday = datetime.fromisocalendar(year, week, 1)
    prior = monday.replace(tzinfo=None)
    from datetime import timedelta
    priorMonday = prior - timedelta(days=7)
    priorYear, priorWeek = isoYearWeek(priorMonday)
    return weekLabel(priorYear, priorWeek)


# ---------------------------------------------------------------------------
# Data loaders — read the trending API surface
# ---------------------------------------------------------------------------


def _readJson(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}
    return data if isinstance(data, dict) else {}


def loadTrending(apiDir: Path, window: str = "7d", top: int = 5) -> list[dict]:
    """Load the top-N trending skills from docs/api/v1/trending/<window>.json.

    Returns entries in the API's own sort order (already ranked by trendingScore
    or trustMagnitude — see buildTrendingProjection.py:build_trending_window).
    """
    data = _readJson(apiDir / "trending" / f"{window}.json")
    skills = data.get("skills", []) or []
    return skills[:top]


def loadAscended(apiDir: Path, top: int = 5) -> list[dict]:
    """Load the most-recent rank_up/calibrate events from ascended.json."""
    data = _readJson(apiDir / "trending" / "ascended.json")
    skills = data.get("skills", []) or []
    return skills[:top]


def loadContested(apiDir: Path, top: int = 3) -> list[dict]:
    """Load the top contested genericSkillRef buckets.

    contested.json's top-level is {generatedAt, buckets: [...]} — there is
    NO 'skills' key at root. Each bucket carries genericSkillRef, implementations,
    topTM, skills. We fail loudly if the shape is wrong rather than emitting a
    silently-empty section (red-team fix).
    """
    data = _readJson(apiDir / "trending" / "contested.json")
    if not data:
        return []
    if "buckets" not in data:
        raise ValueError(
            "contested.json missing required 'buckets' key — "
            "loadContested() cannot proceed with an unknown shape."
        )
    buckets = data.get("buckets", []) or []
    return buckets[:top]


# ---------------------------------------------------------------------------
# Refresh — the committed trending files only move when a release runs
# ---------------------------------------------------------------------------


class ReportNotPublished(RuntimeError):
    """A publish run without trustworthy rankings. Nothing was written."""


def _unreadableTrending(apiDir: Path) -> list[str]:
    """Trending files that are missing or malformed, which is not the same as empty."""
    return [
        f"trending/{name}.json"
        for name, key in (("7d", "skills"), ("ascended", "skills"), ("contested", "buckets"))
        if not isinstance(_readJson(apiDir / "trending" / f"{name}.json").get(key), list)
    ]


def _needsRefresh(apiDir: Path, year: int, week: int) -> bool:
    """True when this week's report would otherwise repeat an earlier week's rows.

    Only for this checkout's own API directory and the week in progress: another
    directory or a past week is a replay of pinned inputs, and old weeks are
    never rebuilt from today's rankings.
    """
    if apiDir.resolve() != (ROOT / "docs" / "api" / "v1").resolve():
        return False
    if (year, week) != isoYearWeek(datetime.now(timezone.utc)):
        return False
    weekStart = datetime.fromisocalendar(year, week, 1).strftime("%Y-%m-%dT%H:%M:%SZ")
    return any(
        str(_readJson(apiDir / "trending" / f"{name}.json").get("generatedAt") or "") < weekStart
        for name in ("7d", "ascended", "contested")
    )


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True,
        encoding="utf-8", timeout=60,
    ).stdout.strip()


def _writeBaseline(historyDir: Path) -> None:
    """Add the committed skill projection of 7 days ago to the builder's history.

    That history only gains a day when a release runs. With none near that date
    the builder lists every skill as new, its whole TM as the change.
    """
    then = datetime.now(timezone.utc) - timedelta(days=7)
    commit = _git("rev-list", "-1", "--first-parent", f"--before={then:%Y-%m-%dT%H:%M:%SZ}", "HEAD")
    if not commit:
        raise RuntimeError("git history holds no commit from 7 days ago")
    index = json.loads(_git("show", f"{commit}:docs/api/v1/skills/index.json"))
    skills = list(index["skills"])
    for page in range(2, index.get("totalPages", 1) + 1):
        skills += json.loads(_git("show", f"{commit}:docs/api/v1/skills/page-{page}.json"))["skills"]
    historyDir.mkdir(parents=True, exist_ok=True)
    state = {s["id"]: {"tm": s.get("trustMagnitude", 0)} for s in skills}
    (historyDir / f"{then:%Y-%m-%d}.json").write_text(json.dumps({"skills": state}), encoding="utf-8")


def _buildFreshTrending(apiDir: Path, workDir: Path) -> Path:
    """Rebuild the trending projection under workDir and return it as an API dir.

    docs/api/v1/trending is never written: it is warn-only and must not ride
    along in the report's pull request.
    """
    if (apiDir / "trending").is_dir():
        shutil.copytree(apiDir / "trending", workDir / "trending")
    _writeBaseline(workDir / "trending" / "history")
    built = subprocess.run(
        [sys.executable, str(_SCRIPTS_DIR / "buildTrendingProjection.py"), "--out-dir", str(workDir)],
        capture_output=True, text=True, check=False, encoding="utf-8", errors="replace", timeout=180,
    )
    if built.returncode != 0:
        tail = (built.stderr.strip().splitlines() or ["no output"])[-1]
        raise RuntimeError(f"buildTrendingProjection.py exited {built.returncode}: {tail}")
    return workDir


# ---------------------------------------------------------------------------
# Section renderers — pure Python, feed the report dict
# ---------------------------------------------------------------------------


def renderTrendingSection(entries: list[dict]) -> dict:
    """Shape the trending section for the report dict."""
    return {
        "title": "Trending this week",
        "entries": [
            {
                "id": e.get("id", ""),
                "name": e.get("name", "") or e.get("id", ""),
                "contributor": e.get("contributor", ""),
                "level": e.get("level", ""),
                "trustMagnitude": e.get("trustMagnitude", 0),
                "trustGrade": e.get("overallTrustGrade"),
                "trendingScore": e.get("trendingScore", 0),
                "tmDelta": e.get("tmDelta", 0),
                "isNew": bool(e.get("new", False)),
                "url": f"/named/#explorer/{e.get('id', '')}",
            }
            for e in entries
        ],
    }


def renderAscendedSection(entries: list[dict]) -> dict:
    """Shape the recently-ascended section."""
    return {
        "title": "Recently ascended",
        "entries": [
            {
                "id": e.get("id", ""),
                "name": e.get("name", "") or e.get("id", ""),
                "contributor": e.get("contributor", ""),
                "level": e.get("level", ""),
                "previousLevel": e.get("previousLevel"),
                "trustMagnitude": e.get("trustMagnitude", 0),
                "trustGrade": e.get("overallTrustGrade"),
                "ascendedAt": e.get("ascendedAt", ""),
                "url": f"/named/#explorer/{e.get('id', '')}",
            }
            for e in entries
        ],
    }


def renderContestedSection(buckets: list[dict]) -> dict:
    """Shape the contested-space section from the buckets array."""
    return {
        "title": "Most contested spaces",
        "entries": [
            {
                "genericSkillRef": b.get("genericSkillRef", ""),
                "implementations": b.get("implementations", 0),
                "topTM": b.get("topTM", 0),
                "skills": [
                    {
                        "id": s.get("id", ""),
                        "level": s.get("level", ""),
                        "trustMagnitude": s.get("trustMagnitude", 0),
                        "trustGrade": s.get("overallTrustGrade"),
                        "origin": bool(s.get("origin", False)),
                        "url": f"/named/#explorer/{s.get('id', '')}",
                    }
                    for s in (b.get("skills", []) or [])
                ],
            }
            for b in buckets
        ],
    }


# ---------------------------------------------------------------------------
# Assembly
# ---------------------------------------------------------------------------


def _readVersion() -> str:
    """Best-effort gaia-cli version — importlib.metadata first, pyproject fallback."""
    try:
        from importlib.metadata import PackageNotFoundError, version as packageVersion
        try:
            return packageVersion("gaia-cli")
        except PackageNotFoundError:
            pass
    except ImportError:
        pass
    pyproject = ROOT / "pyproject.toml"
    if pyproject.exists():
        text = pyproject.read_text(encoding="utf-8")
        m = re.search(r'^version\s*=\s*"([^"]+)"', text, re.MULTILINE)
        if m:
            return m.group(1)
    return "0.0.0"


def assembleReport(
    year: int,
    week: int,
    sections: dict,
    salvageLayer: str,
    generatedAt: str,
    version: str,
    docsRoot: Path | None = None,
) -> dict:
    """Build the canonical report dict — this shape is frozen for Sprint F."""
    # Only surface a "← Previous week" link when that report actually exists on
    # disk. The very first report (and any week whose predecessor was never
    # published) has no prior page; emitting the link anyway 404s. The template
    # renders a greyed-out span when `previous` is falsy.
    prevLabel = prevWeekLabel(year, week)
    previousUrl = ""
    if docsRoot is not None and (docsRoot / "reports" / prevLabel / "index.html").exists():
        previousUrl = f"/reports/{prevLabel}/"
    return {
        "schemaVersion": "1.0.0",
        "reportId": weekLabel(year, week),
        "isoYear": year,
        "isoWeek": week,
        "generatedAt": generatedAt,
        "generator": "gaia-content-engine",
        "generatorVersion": version,
        "salvageLayer": salvageLayer,
        "sections": {
            "trending": sections.get("trending", {"title": "Trending this week", "entries": []}),
            "ascended": sections.get("ascended", {"title": "Recently ascended", "entries": []}),
            "contested": sections.get("contested", {"title": "Most contested spaces", "entries": []}),
        },
        "urls": {
            "canonical": f"https://gaiaskilltree.com/reports/{weekLabel(year, week)}/",
            "json": f"/api/v1/reports/{weekLabel(year, week)}.json",
            "previous": previousUrl,
            "archive": "/reports/",
        },
    }


# ---------------------------------------------------------------------------
# Publish target resolution — DRAFT vs canonical
# ---------------------------------------------------------------------------


def resolvePublishTarget(
    year: int,
    week: int,
    publishFlag: bool,
    docsRoot: Path,
) -> dict:
    """Return the set of output paths for the given publish flag.

    Publish OFF → draft-only. Written to `docs/reports/DRAFT/YYYY-WW.md`
                  (gitignored — never leaves the runner).
    Publish ON  → writes canonical JSON AND public HTML AND rebuilds index.

    Always returns absolute paths.
    """
    label = weekLabel(year, week)
    if publishFlag:
        return {
            "mode": "publish",
            "canonicalJson": docsRoot / "api" / "v1" / "reports" / f"{label}.json",
            "publicHtml": docsRoot / "reports" / label / "index.html",
            "archiveJson": docsRoot / "api" / "v1" / "reports" / "index.json",
            "archiveHtml": docsRoot / "reports" / "index.html",
            "draftMd": None,
        }
    return {
        "mode": "draft",
        "canonicalJson": None,
        "publicHtml": None,
        "archiveJson": None,
        "archiveHtml": None,
        "draftMd": docsRoot / "reports" / "DRAFT" / f"{label}.md",
    }


# ---------------------------------------------------------------------------
# Rendering — canonical JSON + Jinja markdown + HTML
# ---------------------------------------------------------------------------


def writeCanonicalJson(report: dict, outPath: Path) -> None:
    """Write the frozen-shape canonical JSON."""
    outPath.parent.mkdir(parents=True, exist_ok=True)
    outPath.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _jinjaEnv(templateDir: Path):
    """Lazy-import Jinja2 with a friendly error if missing."""
    try:
        from jinja2 import Environment, FileSystemLoader, select_autoescape
    except ImportError as exc:  # pragma: no cover — CI installs jinja2 in [dev]
        raise RuntimeError(
            "jinja2 is required to render Content Engine templates. "
            "Install with `pip install -e '.[dev]'` or `pip install jinja2`."
        ) from exc

    return Environment(
        loader=FileSystemLoader([
            str(templateDir),
            str(templateDir / "_partials"),
        ]),
        autoescape=select_autoescape(["html"]),
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )


def renderDraftMarkdown(report: dict, templateDir: Path, outPath: Path) -> None:
    """Render report.md.j2 → the DRAFT markdown file."""
    env = _jinjaEnv(templateDir)
    tpl = env.get_template("report.md.j2")
    text = tpl.render(report=report)
    outPath.parent.mkdir(parents=True, exist_ok=True)
    outPath.write_text(text, encoding="utf-8")


def _publishedPreviousUrl(report: dict, templateDir: Path, outPath: Path) -> str:
    """Link to the previous week when its page is published but the payload says none.

    The canonical JSON is frozen, and a report can be generated before the week
    before it has landed. A page rendered outside the tree (the Steward proof)
    is judged against the tree its templates come from.
    """
    try:
        label = prevWeekLabel(report["isoYear"], report["isoWeek"])
    except (KeyError, TypeError, ValueError):
        return ""
    reportsDir = outPath.parent.parent
    if outPath.parent.name != report.get("reportId"):
        reportsDir = templateDir.resolve().parents[2] / "docs" / "reports"
    return f"/reports/{label}/" if (reportsDir / label / "index.html").is_file() else ""


def renderHtml(report: dict, templateDir: Path, outPath: Path) -> None:
    """Render report.html.j2 → the public /reports/YYYY-WW/index.html."""
    env = _jinjaEnv(templateDir)
    mdTpl = env.get_template("report.md.j2")
    markdownBody = mdTpl.render(report=report)
    htmlTpl = env.get_template("report.html.j2")
    urls = report.get("urls") or {}
    previous = "" if urls.get("previous") else _publishedPreviousUrl(report, templateDir, outPath)
    page = {**report, "urls": {**urls, "previous": previous}} if previous else report
    text = htmlTpl.render(report=page, markdownBody=markdownBody)
    outPath.parent.mkdir(parents=True, exist_ok=True)
    outPath.write_text(text, encoding="utf-8")


def _rebuildArchive(
    docsRoot: Path,
    templateDir: Path,
    archiveJsonPath: Path,
    archiveHtmlPath: Path,
    generatedAt: str,
    version: str,
) -> None:
    """Rebuild (not append) docs/api/v1/reports/index.json + docs/reports/index.html.

    Scans docs/reports/*/index.html and orders newest first by directory name.
    Rebuilds from scratch so a deleted report gets pruned in the same pass.
    """
    reportsDir = docsRoot / "reports"
    entries: list[dict] = []
    if reportsDir.exists():
        candidates = sorted(reportsDir.glob("*/index.html"))
        for htmlPath in candidates:
            label = htmlPath.parent.name
            if label == "DRAFT":
                continue
            if not re.match(r"^\d{4}-\d{2}$", label):
                continue
            jsonPath = docsRoot / "api" / "v1" / "reports" / f"{label}.json"
            report = _readJson(jsonPath)
            entries.append({
                "reportId": label,
                "url": f"/reports/{label}/",
                "json": f"/api/v1/reports/{label}.json",
                "generatedAt": report.get("generatedAt"),
                "salvageLayer": report.get("salvageLayer"),
                "isoYear": report.get("isoYear"),
                "isoWeek": report.get("isoWeek"),
            })
    entries.sort(key=lambda e: e["reportId"], reverse=True)

    archiveJsonPath.parent.mkdir(parents=True, exist_ok=True)
    archiveJsonPath.write_text(
        json.dumps({
            "schemaVersion": "1.0.0",
            "generatedAt": generatedAt,
            "reports": entries,
        }, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # Landing HTML — thin Jinja render, same tokens.css conventions.
    env = _jinjaEnv(templateDir)
    tpl = env.get_template("archive.html.j2")
    archiveHtmlPath.parent.mkdir(parents=True, exist_ok=True)
    archiveHtmlPath.write_text(
        tpl.render(reports=entries, generatedAt=generatedAt, version=version),
        encoding="utf-8",
    )
    _prerenderArchive(docsRoot)


def _prerenderArchive(docsRoot: Path) -> None:
    """Render the archive page's own view into the shell the template just wrote.

    The archive is the Weekly tab of the Reports page; its view lives in
    docs/js/atlas-reports.js and scripts/atlas/prerender.mjs renders it. This is best
    effort: without Node the template's plain list stands until the next `gaia dev docs`
    build, whose atlas-pages step renders it.
    """
    node = shutil.which("node")
    script = Path(__file__).resolve().parents[1] / "atlas" / "prerender.mjs"
    if not node or not script.exists():
        print("[content-engine] atlas prerender skipped (Node.js not found); "
              "the next `gaia dev docs` build renders /reports/.", file=sys.stderr)
        return
    repoDocs = Path(__file__).resolve().parents[2] / "docs"
    res = subprocess.run(
        [node, str(script), "--docs", str(docsRoot), "--only", "reports", "--data", str(docsRoot if (docsRoot / "api").exists() else repoDocs)],
        capture_output=True, text=True, check=False, encoding="utf-8", errors="replace",
    )
    if res.returncode != 0:
        print("[content-engine] atlas prerender failed; the template's plain list stands.\n"
              + res.stdout + res.stderr, file=sys.stderr)


# ---------------------------------------------------------------------------
# run() — the main entrypoint (also invoked from build_docs.py)
# ---------------------------------------------------------------------------


def _isoNow() -> str:
    from publication_context import evaluation_at_utc_from_env
    return evaluation_at_utc_from_env() or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(
    apiDir: Path,
    docsRoot: Path,
    publishFlag: bool,
    now: datetime | None = None,
    refresh: bool = True,
) -> dict:
    """Execute one full content-engine cycle.

    Returns the assembled report dict (for tests / callers). Writes:
      - draft markdown if publishFlag is False
      - canonical JSON + public HTML + archive rebuild if publishFlag is True

    A publish run raises ReportNotPublished, before writing anything, when the
    stale files cannot be rebuilt or a trending file cannot be read.
    ``refresh=False`` reads apiDir as given.
    """
    from synthesizer import synthesize  # noqa: WPS433 — local import to avoid cycle

    if now is None:
        from publication_context import evaluation_at_utc_from_env
        pinned = evaluation_at_utc_from_env()
        now = (datetime.fromisoformat(pinned.replace("Z", "+00:00")) if pinned else datetime.now(timezone.utc)).replace(tzinfo=None)

    year, week = isoYearWeek(now)
    generatedAt = _isoNow()
    version = _readVersion()

    # 1. Load + shape sections (mechanical, always succeeds on valid data).
    draftNotice = None
    with tempfile.TemporaryDirectory(prefix="gaia-weekly-trending-") as tmp:
        if refresh and _needsRefresh(apiDir, year, week):
            try:
                apiDir = _buildFreshTrending(apiDir, Path(tmp))
                print("[content-engine] committed trending files predate this week; "
                      "rebuilt them in a temporary copy", file=sys.stderr)
            except (OSError, subprocess.SubprocessError, RuntimeError, ValueError, KeyError, TypeError) as exc:
                detail = (getattr(exc, "stderr", None) or "").strip()
                cause = f"trending refresh failed: {exc}" + (f": {detail}" if detail else "")
                if publishFlag:
                    raise ReportNotPublished(cause) from exc
                # A draft is never published; it shows no rows rather than stale ones.
                print(f"[content-engine] {cause}", file=sys.stderr)
                draftNotice = "The trending refresh failed, so no rankings are shown."
                apiDir = Path(tmp) / "unavailable"
        if publishFlag and (unreadable := _unreadableTrending(apiDir)):
            raise ReportNotPublished(f"cannot read {', '.join(unreadable)} under {apiDir}")
        trending = renderTrendingSection(loadTrending(apiDir, "7d", top=5))
        ascended = renderAscendedSection(loadAscended(apiDir, top=5))
        contested = renderContestedSection(loadContested(apiDir, top=3))

    sections = {
        "trending": trending,
        "ascended": ascended,
        "contested": contested,
    }

    # 2. Assemble a first-pass report so synthesize() has a stable input.
    firstPass = assembleReport(year, week, sections, "L3", generatedAt, version, docsRoot)

    # 3. L1 → L2 → L3 salvage — synthesize() reports its own layer flag.
    try:
        report, layerFlag = synthesize(firstPass)
    except ValueError:
        # L3 refused because ALL sections are empty. Emit a stub report so
        # the URL still exists — the header tells readers no data was available.
        emptyStub = assembleReport(
            year, week, sections, "L3-empty", generatedAt, version, docsRoot
        )
        # Fixed text: the canonical JSON is public and permanent.
        emptyStub["notice"] = draftNotice or "No trending data available for this week."
        report, layerFlag = emptyStub, "L3-empty"

    report["salvageLayer"] = layerFlag

    # 4. Resolve publish target and write.
    targets = resolvePublishTarget(year, week, publishFlag, docsRoot)
    templateDir = Path(__file__).resolve().parent / "templates"

    if targets["mode"] == "draft":
        renderDraftMarkdown(report, templateDir, targets["draftMd"])
        print(f"[content-engine] wrote DRAFT: {targets['draftMd']}", file=sys.stderr)
    else:
        # Render first: if it fails, the report already there is left whole.
        renderHtml(report, templateDir, targets["publicHtml"])
        writeCanonicalJson(report, targets["canonicalJson"])
        _rebuildArchive(
            docsRoot,
            templateDir,
            targets["archiveJson"],
            targets["archiveHtml"],
            generatedAt,
            version,
        )
        print(
            f"[content-engine] published: "
            f"{targets['canonicalJson']} + {targets['publicHtml']} "
            f"(layer={layerFlag})",
            file=sys.stderr,
        )

    return report


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _resolveFlag(rawValue: str | None, envValue: str | None) -> bool:
    """Truthy iff either CLI flag or env var is set to '1' (case-insensitive)."""
    for v in (rawValue, envValue):
        if v is None:
            continue
        if str(v).strip().lower() in ("1", "true", "yes", "on"):
            return True
    return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate Gaia's weekly Content Engine report.",
    )
    parser.add_argument(
        "--out-dir",
        default=str(ROOT / "docs"),
        help="Docs root directory (defaults to <repo>/docs). "
             "The report lands under <out-dir>/reports/ and <out-dir>/api/v1/reports/.",
    )
    parser.add_argument(
        "--publish",
        default=None,
        help="0 (default via env) → DRAFT. 1 → canonical + HTML + archive.",
    )
    parser.add_argument(
        "--dry-run",
        default=None,
        help="Write to this tempdir instead of --out-dir. Implies publish=1 "
             "so the full artefact set is emitted.",
    )
    parser.add_argument(
        "--api-dir",
        default=None,
        help="Directory containing trending/{7d,ascended,contested}.json, read as given. "
             "Without it: <repo>/docs/api/v1, rebuilt in a temporary copy when stale.",
    )
    args = parser.parse_args(argv)

    apiDir = Path(args.api_dir or ROOT / "docs" / "api" / "v1").resolve()
    refresh = args.api_dir is None

    if args.dry_run:
        dryRoot = Path(args.dry_run).resolve()
        dryRoot.mkdir(parents=True, exist_ok=True)
        # Dry-run writes a full publish tree so the operator sees every file.
        docsRoot, publishFlag = dryRoot, True
    else:
        docsRoot = Path(args.out_dir).resolve()
        publishFlag = _resolveFlag(args.publish, os.environ.get("GAIA_CONTENT_ENGINE_PUBLISH"))

    try:
        run(apiDir, docsRoot, publishFlag=publishFlag, refresh=refresh)
    except ReportNotPublished as exc:
        print(f"[content-engine] nothing was published: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
