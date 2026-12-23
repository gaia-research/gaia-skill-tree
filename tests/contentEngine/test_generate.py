"""Tests for scripts/contentEngine/generate_weekly_report.py."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import pytest

# The content engine ships as a bare module (scripts/contentEngine is a package,
# but scripts/ is not). Add the package dir to sys.path so imports resolve.
ROOT = Path(__file__).resolve().parents[2]
PKG_DIR = ROOT / "scripts" / "contentEngine"
if str(PKG_DIR) not in sys.path:
    sys.path.insert(0, str(PKG_DIR))

import generate_weekly_report as g  # noqa: E402
from synthesizer import synthesize, synthesizeL3Mechanical  # noqa: E402


# ---------------------------------------------------------------------------
# Fixtures — synthetic trending data that lives ONLY in the test's tempdir
# ---------------------------------------------------------------------------


def _seedTrendingApi(root: Path) -> Path:
    """Write minimal but valid trending/*.json fixtures for the loaders."""
    apiDir = root / "api" / "v1"
    trendingDir = apiDir / "trending"
    trendingDir.mkdir(parents=True, exist_ok=True)

    (trendingDir / "7d.json").write_text(json.dumps({
        "window": "7d",
        "generatedAt": "2026-07-04T10:00:00Z",
        "firstRun": False,
        "skills": [
            {
                "id": "alice/foo",
                "name": "Foo",
                "level": "3★",
                "contributor": "alice",
                "trustMagnitude": 42.5,
                "overallTrustGrade": "B",
                "trendingScore": 10.0,
                "tmDelta": 5.0,
                "new": False,
            },
            {
                "id": "bob/bar",
                "name": "Bar",
                "level": "4★",
                "contributor": "bob",
                "trustMagnitude": 88.1,
                "overallTrustGrade": "A",
                "trendingScore": 25.0,
                "tmDelta": 12.5,
                "new": True,
            },
        ],
    }))

    (trendingDir / "ascended.json").write_text(json.dumps({
        "generatedAt": "2026-07-04T10:00:00Z",
        "skills": [
            {
                "id": "alice/foo",
                "name": "Foo",
                "level": "3★",
                "contributor": "alice",
                "trustMagnitude": 42.5,
                "overallTrustGrade": "B",
                "ascendedAt": "2026-07-03T15:00:00Z",
                "previousLevel": "2★",
            },
        ],
    }))

    (trendingDir / "contested.json").write_text(json.dumps({
        "generatedAt": "2026-07-04T10:00:00Z",
        "buckets": [
            {
                "genericSkillRef": "ux-audit",
                "implementations": 3,
                "topTM": 100.0,
                "skills": [
                    {"id": "alice/foo", "trustMagnitude": 100.0, "level": "4★",
                     "overallTrustGrade": "A", "origin": True},
                    {"id": "bob/bar", "trustMagnitude": 55.0, "level": "3★",
                     "overallTrustGrade": "B", "origin": False},
                ],
            },
        ],
    }))

    return apiDir


def _emptyReport() -> dict:
    return g.assembleReport(
        year=2026, week=27,
        sections={
            "trending": {"title": "Trending this week", "entries": []},
            "ascended": {"title": "Recently ascended", "entries": []},
            "contested": {"title": "Most contested spaces", "entries": []},
        },
        salvageLayer="L3",
        generatedAt="2026-07-04T10:00:00Z",
        version="0.0.0-test",
    )


def _validReport() -> dict:
    return g.assembleReport(
        year=2026, week=27,
        sections={
            "trending": g.renderTrendingSection([{"id": "a/x", "name": "X"}]),
            "ascended": {"title": "Recently ascended", "entries": []},
            "contested": {"title": "Most contested spaces", "entries": []},
        },
        salvageLayer="L3",
        generatedAt="2026-07-04T10:00:00Z",
        version="0.0.0-test",
    )


# ---------------------------------------------------------------------------
# Tests — canonical from the plan
# ---------------------------------------------------------------------------


def test_L3_never_raises_on_valid_data():
    report = _validReport()
    out = synthesizeL3Mechanical(report)
    assert out["salvageLayer"] == "L3"
    # Must preserve the input shape (no field drops).
    assert out["sections"]["trending"]["entries"][0]["id"] == "a/x"


def test_L3_raises_on_empty_data():
    with pytest.raises(ValueError, match="empty sections"):
        synthesizeL3Mechanical(_emptyReport())


def test_publish_gate_off_writes_to_draft(tmp_path: Path):
    apiDir = _seedTrendingApi(tmp_path)
    docsRoot = tmp_path / "docs"
    g.run(apiDir, docsRoot, publishFlag=False,
          now=datetime(2026, 7, 4, 10, 0, 0))

    draftPath = docsRoot / "reports" / "DRAFT" / "2026-27.md"
    assert draftPath.exists(), f"DRAFT markdown missing at {draftPath}"
    body = draftPath.read_text(encoding="utf-8")
    assert "Weekly Report" in body
    assert "Foo" in body  # trending fixture bleeds through
    # Publish target artefacts must NOT exist in draft mode.
    assert not (docsRoot / "reports" / "2026-27").exists()
    assert not (docsRoot / "api" / "v1" / "reports" / "2026-27.json").exists()


def test_publish_gate_on_writes_canonical(tmp_path: Path):
    apiDir = _seedTrendingApi(tmp_path)
    docsRoot = tmp_path / "docs"
    g.run(apiDir, docsRoot, publishFlag=True,
          now=datetime(2026, 7, 4, 10, 0, 0))

    canonical = docsRoot / "api" / "v1" / "reports" / "2026-27.json"
    html = docsRoot / "reports" / "2026-27" / "index.html"
    archiveJson = docsRoot / "api" / "v1" / "reports" / "index.json"
    archiveHtml = docsRoot / "reports" / "index.html"

    for p in (canonical, html, archiveJson, archiveHtml):
        assert p.exists(), f"expected {p} to be published"

    data = json.loads(canonical.read_text(encoding="utf-8"))
    assert data["reportId"] == "2026-27"
    assert data["schemaVersion"] == "1.0.0"
    assert data["salvageLayer"] in ("L1", "L2", "L3")
    assert data["urls"]["canonical"].endswith("/reports/2026-27/")

    reportHtml = html.read_text(encoding="utf-8")
    jsonLdMarker = '<script type="application/ld+json" data-injector="gaia-json-ld">'
    jsonLd = json.loads(reportHtml.split(jsonLdMarker, 1)[1].split("</script>", 1)[0])
    assert [node["@type"] for node in jsonLd] == ["Article", "NewsArticle"]
    assert all(node["url"].endswith("/reports/2026-27/") for node in jsonLd)

    # Archive must contain the freshly-published entry.
    archive = json.loads(archiveJson.read_text(encoding="utf-8"))
    ids = [r["reportId"] for r in archive["reports"]]
    assert "2026-27" in ids


def test_isoYearWeek_year_boundary():
    """ISO year != calendar year at boundaries. 2027-01-01 is a Friday and
    belongs to ISO week 53 of 2026 (%G-%V), not week 1 of 2027 (%Y-%W)."""
    year, week = g.isoYearWeek(datetime(2027, 1, 1))
    assert (year, week) == (2026, 53)
    assert g.weekLabel(year, week) == "2026-53"

    # Sanity: 2021-01-01 (Friday) → ISO 2020-W53.
    year2, week2 = g.isoYearWeek(datetime(2021, 1, 1))
    assert (year2, week2) == (2020, 53)


def test_contested_shape_reads_buckets_not_skills(tmp_path: Path):
    apiDir = _seedTrendingApi(tmp_path)
    buckets = g.loadContested(apiDir, top=5)
    assert len(buckets) == 1
    assert buckets[0]["genericSkillRef"] == "ux-audit"

    # Wrong shape must raise loudly (red-team fix).
    contestedPath = apiDir / "trending" / "contested.json"
    contestedPath.write_text(json.dumps({"generatedAt": "x", "skills": []}))
    with pytest.raises(ValueError, match="buckets"):
        g.loadContested(apiDir)


@pytest.mark.parametrize("with_newer", [False, True])
def test_archive_rebuild_preserves_existing_rows_shell_and_jsonld(tmp_path: Path, monkeypatch, with_newer):
    """Rebuild all live rows, including newer reports, without losing historical data."""
    sourceDocs = ROOT / "docs"
    sourceIndex = json.loads((sourceDocs / "api/v1/reports/index.json").read_text(encoding="utf-8"))
    historical = [row for row in sourceIndex["reports"] if row["reportId"] <= "2026-49"]
    assert len(historical) == 22

    docsRoot = tmp_path / "docs"
    for entry in sourceIndex["reports"]:
        label = entry["reportId"]
        shutil.copytree(sourceDocs / "reports" / label, docsRoot / "reports" / label)
        targetJson = docsRoot / "api/v1/reports" / f"{label}.json"
        targetJson.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(sourceDocs / "api/v1/reports" / f"{label}.json", targetJson)

    # If W50 is not yet in this checkout, synthesize it only in scratch. Never
    # overwrite an existing W50 (or any later report) with W49's payload.
    w50Json = docsRoot / "api/v1/reports/2026-50.json"
    if not w50Json.exists():
        report = json.loads((sourceDocs / "api/v1/reports/2026-49.json").read_text(encoding="utf-8"))
        report.update(reportId="2026-50", isoYear=2026, isoWeek=50,
                      generatedAt="2026-12-14T08:00:00Z")
        report["urls"].update(canonical="https://gaiaskilltree.com/reports/2026-50/",
                              json="/api/v1/reports/2026-50.json")
        w50Json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        g.renderHtml(report, ROOT / "scripts/contentEngine/templates", docsRoot / "reports/2026-50/index.html")

    if with_newer:
        # Model the post-W50 live tree without replacing a real later report.
        laterJson = docsRoot / "api/v1/reports/2026-51.json"
        if not laterJson.exists():
            later = json.loads(w50Json.read_text(encoding="utf-8"))
            later.update(reportId="2026-51", isoYear=2026, isoWeek=51)
            later["urls"].update(canonical="https://gaiaskilltree.com/reports/2026-51/",
                                 json="/api/v1/reports/2026-51.json")
            laterJson.write_text(json.dumps(later), encoding="utf-8")
            g.renderHtml(later, ROOT / "scripts/contentEngine/templates", docsRoot / "reports/2026-51/index.html")

    before = {path: path.read_bytes() for path in docsRoot.glob("reports/*/index.html")}
    before.update({path: path.read_bytes() for path in docsRoot.glob("api/v1/reports/*.json")})
    # Keep the portable test independent of optional Node; a separate integration
    # test exercises the real atlas prerender when Node is available.
    monkeypatch.setattr(g, "_prerenderArchive", lambda _docs: None)
    archiveJson = docsRoot / "api/v1/reports/index.json"
    archiveHtml = docsRoot / "reports/index.html"
    g._rebuildArchive(docsRoot, ROOT / "scripts/contentEngine/templates", archiveJson,
                      archiveHtml, "2026-12-14T08:00:00Z", g._readVersion())

    rebuilt = json.loads(archiveJson.read_text(encoding="utf-8"))
    sourceRows = {row["reportId"]: row for row in sourceIndex["reports"]}
    rebuiltRows = {row["reportId"]: row for row in rebuilt["reports"]}
    expected = set(sourceRows) | {"2026-50"} | ({"2026-51"} if with_newer else set())
    assert list(rebuiltRows) == sorted(expected, reverse=True)
    for label, row in sourceRows.items():
        assert rebuiltRows[label] == row
    assert all(path.read_bytes() == data for path, data in before.items())
    assert rebuilt["generatedAt"] == "2026-12-14T08:00:00Z"

    html = archiveHtml.read_text(encoding="utf-8")
    canonical = '<script type="application/ld+json" data-injector="gaia-json-ld">\n{\n  "@context": "https://schema.org",\n  "@type": "CollectionPage",\n  "name": "Weekly Reports",\n  "url": "https://gaiaskilltree.com/reports/"\n}\n</script>'
    assert html.count(canonical) == 1
    assert html.count('data-injector="gaia-json-ld"') == 1
    assert f'../css/atlas.css?v={g._readVersion()}' in html
    assert 'name="description" content="Every weekly report of the Gaia registry' in html
    assert '<link rel="canonical" href="https://gaiaskilltree.com/reports/">' in html
    assert 'data-atlas-page="reports"' in html and 'class="atlas-page"' in html
    assert 'href="2026-50/">Week 50, 2026</a>' in html

    # The injector accepts the template's canonical block unchanged and remains stable on repeat passes.
    import importlib.util
    spec = importlib.util.spec_from_file_location("gaia_inject_jsonld_archive_test", ROOT / "scripts/injectJsonLd.py")
    assert spec is not None and spec.loader is not None
    injector = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(injector)
    monkeypatch.setattr(injector, "DOCS_DIR", docsRoot)
    assert injector.inject_file(archiveHtml, check=True) is False
    assert injector.inject_file(archiveHtml, check=False) is False
    assert archiveHtml.read_text(encoding="utf-8") == html


@pytest.mark.skipif(shutil.which("node") is None, reason="Node required for atlas prerender")
def test_archive_real_atlas_prerender_preserves_metadata(tmp_path: Path, capsys):
    docsRoot = tmp_path / "docs"
    reportId = "2026-49"
    for relative in ("meta/posts.json", "graph/gaia.json", "graph/named/index.json"):
        source = ROOT / "docs" / relative
        destination = docsRoot / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(source, destination)
    shutil.copytree(ROOT / "docs/reports" / reportId, docsRoot / "reports" / reportId)
    target = docsRoot / "api/v1/reports" / f"{reportId}.json"
    target.parent.mkdir(parents=True)
    shutil.copy(ROOT / "docs/api/v1/reports" / f"{reportId}.json", target)
    g._rebuildArchive(docsRoot, ROOT / "scripts/contentEngine/templates",
                      target.parent / "index.json", docsRoot / "reports/index.html",
                      "2026-12-14T08:00:00Z", g._readVersion())
    assert "atlas prerender failed" not in capsys.readouterr().err
    html = (docsRoot / "reports/index.html").read_text(encoding="utf-8")
    assert html.count('data-injector="gaia-json-ld"') == 1
    assert '"@type": "CollectionPage"' in html
    assert '"url": "https://gaiaskilltree.com/reports/"' in html
    assert '<!-- gaia:atlas-start -->\n' in html
    assert '2026-49' in html.split('<!-- gaia:atlas-start -->', 1)[1]


def test_index_json_rebuilt_not_appended(tmp_path: Path):
    """Two consecutive publish runs against different weeks should both appear
    in the archive index — but a THIRD publish where one report's HTML has
    been deleted must prune the stale entry (rebuild semantics, not append)."""
    apiDir = _seedTrendingApi(tmp_path)
    docsRoot = tmp_path / "docs"

    g.run(apiDir, docsRoot, publishFlag=True,
          now=datetime(2026, 7, 4, 10, 0, 0))  # 2026-27
    g.run(apiDir, docsRoot, publishFlag=True,
          now=datetime(2026, 7, 11, 10, 0, 0))  # 2026-28

    archivePath = docsRoot / "api" / "v1" / "reports" / "index.json"
    archive = json.loads(archivePath.read_text(encoding="utf-8"))
    ids = {r["reportId"] for r in archive["reports"]}
    assert {"2026-27", "2026-28"}.issubset(ids)

    # Now delete week 27's HTML dir and re-publish week 28. The archive must
    # be REBUILT from disk — the pruned 27 disappears from index.json.
    import shutil
    shutil.rmtree(docsRoot / "reports" / "2026-27")

    g.run(apiDir, docsRoot, publishFlag=True,
          now=datetime(2026, 7, 11, 10, 0, 0))
    archive2 = json.loads(archivePath.read_text(encoding="utf-8"))
    ids2 = {r["reportId"] for r in archive2["reports"]}
    assert "2026-27" not in ids2
    assert "2026-28" in ids2


def test_no_snake_case_new_publics():
    """Public functions added in this workstream must be camelCase (workspace
    rule). We reflect the module and check every callable that isn't a
    private helper (leading underscore) or an imported dunder.

    Whitelisted grandfathered names: main, run — matching the CLI shape used
    across scripts/ (see build_docs.py, buildTrendingProjection.py)."""
    import inspect

    whitelist = {"main", "run"}
    banned = []
    for name, obj in inspect.getmembers(g):
        if name.startswith("_") or name in whitelist:
            continue
        if not inspect.isfunction(obj):
            continue
        # Only inspect functions defined in this module (not re-exports).
        if inspect.getmodule(obj) is not g:
            continue
        if "_" in name:
            banned.append(name)

    assert not banned, (
        f"Public functions must be camelCase per workspace rules; found "
        f"snake_case: {banned}"
    )


def test_entry_runs_as_script_like_build_docs(tmp_path: Path):
    """Regression (#2172): the entry imports `publication_context` from scripts/.

    build_docs.py runs this file as a subprocess, so sys.path[0] is
    scripts/contentEngine/ and the parent scripts/ dir is NOT importable unless
    the entry puts it there. In-process imports mask the failure (conftest
    already has scripts/ on sys.path), so spawn a clean interpreter.
    """
    import os
    import subprocess

    apiDir = _seedTrendingApi(tmp_path)
    docsRoot = tmp_path / "docs"
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env["PYTHONPATH"] = str(ROOT / "src")
    proc = subprocess.run(
        [
            sys.executable,
            str(PKG_DIR / "generate_weekly_report.py"),
            "--out-dir", str(docsRoot),
            "--api-dir", str(apiDir),
            "--publish", "0",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env=env,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "ModuleNotFoundError" not in proc.stderr
    assert list((docsRoot / "reports" / "DRAFT").glob("*"))
