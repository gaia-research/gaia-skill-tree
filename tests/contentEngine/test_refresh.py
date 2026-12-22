"""The weekly report refreshes stale trending files itself, and links a published previous week."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PKG_DIR = ROOT / "scripts" / "contentEngine"
TEMPLATES = PKG_DIR / "templates"
if str(PKG_DIR) not in sys.path:
    sys.path.insert(0, str(PKG_DIR))

import generate_weekly_report as g  # noqa: E402

STALE = "2020-01-06T00:00:00Z"
NOW = datetime.now(timezone.utc)


def _writeJson(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def _commit(root: Path, message: str, when: datetime) -> None:
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
    stamp = when.strftime("%Y-%m-%dT%H:%M:%SZ")
    env = {"PATH": "/usr/bin:/bin:/usr/local/bin", "HOME": str(root),
           "GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp}
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, env=env)
    subprocess.run(["git", *identity, "commit", "-q", "-m", message], cwd=root, check=True, env=env)


def _skills(api: Path, tms: dict[str, float]) -> None:
    rows = [{"id": i, "name": i, "contributor": i.split("/")[0], "level": "3★", "trustMagnitude": tm}
            for i, tm in tms.items()]
    _writeJson(api / "skills" / "index.json", {"totalPages": 1, "skills": rows})


def _trending(api: Path, generatedAt: str) -> None:
    old = {"id": "old/row", "name": "old row", "trustMagnitude": 1, "level": "2★"}
    _writeJson(api / "trending" / "7d.json", {"generatedAt": generatedAt, "skills": [old]})
    _writeJson(api / "trending" / "ascended.json", {"generatedAt": generatedAt, "skills": [old]})
    _writeJson(api / "trending" / "contested.json", {"generatedAt": generatedAt, "buckets": []})
    _writeJson(api / "trending" / "snapshot.json", {"skills": {"a/kept": {"tm": 1}}})


def _bytes(folder: Path) -> dict[str, bytes]:
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def _checkout(tmp_path: Path, monkeypatch, baselineAgeDays: int = 9) -> Path:
    """A repository with the real builder, an old skill projection and a current one."""
    root = tmp_path / "repo"
    for relative in ("scripts/buildTrendingProjection.py", "scripts/publication_context.py",
                     "src/gaia_cli/__init__.py", "src/gaia_cli/redaction.py"):
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, root / relative)
    api = root / "docs" / "api" / "v1"
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    _skills(api, {"a/kept": 50.0})
    _trending(api, STALE)
    _commit(root, "a week ago", NOW - timedelta(days=baselineAgeDays))
    _skills(api, {"a/kept": 80.0, "b/added": 10.0})
    _commit(root, "today", NOW)
    monkeypatch.setattr(g, "ROOT", root)
    monkeypatch.setattr(g, "_SCRIPTS_DIR", root / "scripts")
    monkeypatch.setattr(g, "_prerenderArchive", lambda _docs: None)
    return api


def _rows(report: dict) -> list[tuple]:
    return [(e["id"], e["tmDelta"], e["isNew"]) for e in report["sections"]["trending"]["entries"]]


def test_stale_files_are_rebuilt_in_a_copy_with_measured_deltas(tmp_path: Path, monkeypatch) -> None:
    api = _checkout(tmp_path, monkeypatch)
    before = _bytes(api / "trending")

    report = g.run(api, tmp_path / "out", publishFlag=True)

    assert _rows(report) == [("a/kept", 30.0, False), ("b/added", 10.0, True)]
    assert report["salvageLayer"] == "L3" and "notice" not in report
    assert _bytes(api / "trending") == before


def test_files_generated_this_week_are_used_as_committed(tmp_path: Path, monkeypatch) -> None:
    api = _checkout(tmp_path, monkeypatch)
    _trending(api, NOW.strftime("%Y-%m-%dT%H:%M:%SZ"))

    assert _rows(g.run(api, tmp_path / "out", publishFlag=True))[0][0] == "old/row"


def test_pinned_inputs_and_past_weeks_are_never_refreshed(tmp_path: Path, monkeypatch) -> None:
    api = _checkout(tmp_path, monkeypatch)
    pinned = tmp_path / "pinned"
    shutil.copytree(api, pinned)

    copy = g.run(pinned, tmp_path / "copy", publishFlag=True)
    past = g.run(api, tmp_path / "past", publishFlag=True, now=datetime(2021, 3, 1))

    assert [_rows(copy)[0][0], _rows(past)[0][0]] == ["old/row", "old/row"]


def test_an_explicit_api_dir_is_read_as_given_even_when_it_is_the_default(tmp_path: Path, monkeypatch) -> None:
    api = _checkout(tmp_path, monkeypatch)
    year, week = g.isoYearWeek(NOW)

    def published(out: str, *extra: str) -> str:
        assert g.main([*extra, "--publish", "1", "--out-dir", str(tmp_path / out)]) == 0
        report = tmp_path / out / "api" / "v1" / "reports" / f"{year}-{week:02d}.json"
        return _rows(json.loads(report.read_text(encoding="utf-8")))[0][0]

    assert published("default") == "a/kept"
    assert published("explicit", "--api-dir", str(api)) == "old/row"


def _noBaseline(tmp_path: Path, monkeypatch) -> list[str]:
    _checkout(tmp_path, monkeypatch, baselineAgeDays=2)  # no commit 7 days back
    return []


def _noGit(tmp_path: Path, monkeypatch) -> list[str]:
    shutil.rmtree(_checkout(tmp_path, monkeypatch).parents[2] / ".git")
    return []


def _brokenBuilder(tmp_path: Path, monkeypatch) -> list[str]:
    api = _checkout(tmp_path, monkeypatch)
    (api.parents[2] / "scripts" / "buildTrendingProjection.py").write_text("raise SystemExit('boom')", encoding="utf-8")
    return []


def _damagedFile(text: str):
    def breakIt(tmp_path: Path, monkeypatch) -> list[str]:
        api = _checkout(tmp_path, monkeypatch)
        _trending(api, NOW.strftime("%Y-%m-%dT%H:%M:%SZ"))
        (api / "trending" / "7d.json").write_text(text, encoding="utf-8")
        return ["--api-dir", str(api)]  # read as given, so no rebuild can replace it

    return breakIt


@pytest.mark.parametrize(
    "breakIt, cause",
    [(_noBaseline, "no commit from 7 days ago"), (_noGit, "not a git repository"),
     (_brokenBuilder, "boom"),
     *((_damagedFile(text), "cannot read trending/7d.json")
       for text in ("<<<<<<< conflict", "null", "[]", '{"skills": null}'))],
)
def test_a_failed_publish_writes_nothing(tmp_path: Path, monkeypatch, capsys, breakIt, cause: str) -> None:
    extra = breakIt(tmp_path, monkeypatch)
    year, week = g.isoYearWeek(NOW)
    out = tmp_path / "out"
    _writeJson(out / "api" / "v1" / "reports" / f"{year}-{week:02d}.json", {"good": "report"})
    before = _bytes(out)

    assert g.main([*extra, "--publish", "1", "--out-dir", str(out)]) == 1

    assert _bytes(out) == before
    error = capsys.readouterr().err
    assert "nothing was published" in error and cause in error


def test_a_failed_refresh_drafts_no_old_rows_and_no_local_detail(tmp_path: Path, monkeypatch) -> None:
    api = _checkout(tmp_path, monkeypatch, baselineAgeDays=2)

    report = g.run(api, tmp_path / "out", publishFlag=False)

    assert report["notice"] == "The trending refresh failed, so no rankings are shown."
    assert str(tmp_path) not in json.dumps(report)
    assert all(not section["entries"] for section in report["sections"].values())


def test_data_that_is_really_empty_still_publishes(tmp_path: Path) -> None:
    api = tmp_path / "api"
    for name, key in (("7d", "skills"), ("ascended", "skills"), ("contested", "buckets")):
        _writeJson(api / "trending" / f"{name}.json", {key: []})

    report = g.run(api, tmp_path / "out", publishFlag=True)

    assert report["salvageLayer"] == "L3-empty"
    assert report["notice"] == "No trending data available for this week."


def _report(previous: str = "") -> dict:
    report = g.assembleReport(2026, 50, {}, "L3", "2026-12-07T00:00:00Z", "1.0.0")
    report["urls"]["previous"] = previous
    return report


def _page(report: dict, target: Path, templates: Path = TEMPLATES) -> str:
    g.renderHtml(report, templates, target)
    return target.read_text(encoding="utf-8")


def test_an_empty_previous_link_is_taken_from_the_page_tree(tmp_path: Path) -> None:
    report = _report()
    target = tmp_path / "reports" / "2026-50" / "index.html"
    alone = _page(report, target)
    (tmp_path / "reports" / "2026-49").mkdir()
    (tmp_path / "reports" / "2026-49" / "index.html").write_text("", encoding="utf-8")
    linked = _page(report, target)

    changed = [pair for pair in zip(alone.splitlines(), linked.splitlines()) if pair[0] != pair[1]]
    assert len(alone.splitlines()) == len(linked.splitlines()) and len(changed) == 1
    assert '<a href="/reports/2026-49/">← Previous week</a>' in changed[0][1]
    assert report["urls"]["previous"] == ""


def test_a_page_rendered_outside_the_tree_reads_the_templates_tree(tmp_path: Path) -> None:
    templates = tmp_path / "scripts" / "contentEngine" / "templates"
    shutil.copytree(TEMPLATES, templates)
    (tmp_path / "docs" / "reports" / "2026-49").mkdir(parents=True)
    (tmp_path / "docs" / "reports" / "2026-49" / "index.html").write_text("", encoding="utf-8")

    assert 'href="/reports/2026-49/"' in _page(_report(), tmp_path / "rendered.html", templates)
