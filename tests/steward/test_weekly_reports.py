"""Committed-publication census and independently reviewed recovery proposals (#2680)."""

import hashlib
import json
import os
import re
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from gaia_cli.steward import weekly_recovery, weekly_reports
from gaia_cli.steward.controller import StewardController
from gaia_cli.steward.policy import PolicyError, StewardPolicy
from gaia_cli.steward.routing import RoutingError, render_dispatch_prompt, render_lane_next, render_verification
from gaia_cli.steward.verification import parse_proof_transcript, parse_unified_diff
from gaia_cli.steward.weekly_reports import HTML_INDEX, JSON_INDEX, ORIGIN, PUBLICATION_REF, WeeklyReportSensor, week_paths

NOW = "2026-07-21T10:00:00Z"  # Weeks 28 and 29 complete; W30 is current.
STAMP = "2026-07-06T08:00:00Z"
GUIDE = "founder/steward/routines/weekly-report-recovery.md"
POLICY = "founder/steward/POLICY.yaml"
ROOT = Path(__file__).resolve().parents[2]


def git(root, *args, stamp=None):
    env = {**os.environ, "GIT_COMMITTER_DATE": stamp} if stamp else None
    return subprocess.run(["git", "-c", "user.name=Weekly Test", "-c", "user.email=weekly@example.invalid",
                           *args], cwd=root, check=True, capture_output=True, env=env).stdout.decode("utf-8")


def write(root, path, text):
    path = root / path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def commit(root, *, publish=False):
    git(root, "add", "--", "docs", "founder")
    git(root, "commit", "--quiet", "--allow-empty", "-m", "weekly test commit")
    head = git(root, "rev-parse", "HEAD").strip()
    if publish:
        git(root, "update-ref", PUBLICATION_REF, head)
    return head


def json_text(data):
    return json.dumps(data, indent=2) + "\n"


def row(week):
    return {"reportId": week, "isoYear": int(week[:4]), "isoWeek": int(week[5:]), "salvageLayer": "L3",
            "generatedAt": STAMP, "url": f"/reports/{week}/", "json": f"/api/v1/reports/{week}.json"}


def page(canonical, alternate, body):
    return (f'<!DOCTYPE html><html><head><link rel="canonical" href="{ORIGIN}{canonical}">'
            f'<link rel="alternate" type="application/json" href="{alternate}"></head>'
            f'<body>{body}</body></html>\n')


def report(root, week):
    data = row(week)
    url, api = data.pop("url"), data.pop("json")
    sections = {key: {"title": key, "entries": []} for key in ("trending", "ascended", "contested")}
    skill = {"id": "test/skill", "url": "/named/#explorer/test/skill", "name": "Test skill", "contributor": "test",
             "level": "2★", "trustMagnitude": 10, "trustGrade": None, "isNew": False, "trendingScore": 0, "tmDelta": 0}
    sections["trending"]["entries"] = [skill]
    data.update({"schemaVersion": "1.0.0", "generator": "gaia-content-engine", "generatorVersion": "1.2.3",
                 "sections": sections,
                 "urls": {"canonical": ORIGIN + url, "json": api, "archive": "/reports/", "previous": ""}})
    jpath, hpath = week_paths(week)
    write(root, jpath, json_text(data))
    body = (f'<main class="report-shell"><h1>What moved, <em>week {int(week[5:])}</em>.</h1>'
            f'<p class="report-eyebrow">Weekly Report · ISO {week[:4]}-W{week[5:]}</p>'
            f'<span class="rm-item"><strong>Generated</strong> {STAMP[:10]}</span>'
            '<span class="rm-item">Salvage layer <code>L3</code></span>'
            '<span class="rm-item">Generator gaia-content-engine v1.2.3</span>'
            f'<nav class="report-navlinks"><a href="/reports/">Archive</a><a href="{api}">JSON</a></nav>')
    for key in sections:
        content = (f'<a class="rt-skill" href="{skill["url"]}">{skill["name"]}</a>' if key == "trending"
                   else '<p class="report-empty">No entries this week.</p>')
        body += (f'<section class="report-section" aria-labelledby="{key}Heading">'
                 f'<h2 id="{key}Heading">{key}</h2>{content}</section>')
    write(root, hpath, page(url, api, body + "</main>"))


def indexes(root, weeks, *, rows=None, html_extra="", shell=""):
    write(root, JSON_INDEX, json_text({"schemaVersion": "1.0.0", "generatedAt": STAMP,
                                      "reports": [row(week) for week in weeks] if rows is None else rows}))
    ld = json.dumps({"@type": "CollectionPage", "url": ORIGIN + "/reports/"})
    links = "".join(f'<a href="../reports/{week}/">Week {int(week[5:])}, {week[:4]}</a>' for week in weeks)
    write(root, HTML_INDEX, page("/reports/", "/api/v1/reports/index.json",
          f'<script type="application/ld+json">{ld}</script>{shell}'
          f'<!-- gaia:atlas-start -->\n{links}{html_extra}\n<!-- gaia:atlas-end -->'))


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "--quiet")
    write(tmp_path, POLICY, (ROOT / POLICY).read_text(encoding="utf-8"))
    write(tmp_path, GUIDE, (ROOT / GUIDE).read_text(encoding="utf-8"))
    report(tmp_path, "2026-28")
    indexes(tmp_path, ["2026-28"])
    return tmp_path


def sensor(root, now=NOW):
    return {o.subject.id: o for o in WeeklyReportSensor().scan(root, now)}


def controller(now=NOW):
    return StewardController(sensors=(WeeklyReportSensor(),), clock=lambda: datetime.fromisoformat(now))


def publishedPair(week):
    jpath, hpath = week_paths(week)
    return (json.loads((ROOT / jpath).read_text(encoding="utf-8")), (ROOT / hpath).read_text(encoding="utf-8"))


PUBLISHED = sorted(path.parent.name for path in (ROOT / "docs/reports").glob("*/index.html"))


def test_every_published_report_page_passes_the_check():
    """A change to the pages and a change to this check must not drift apart unnoticed."""
    assert len(PUBLISHED) >= 25
    refused = []
    for week in PUBLISHED:
        data, html = publishedPair(week)
        if not weekly_reports.report_html_valid(html, week, weekly_reports.read_report(json_text(data), week)):
            refused.append(week)
    assert refused == []


@pytest.mark.parametrize("link, accepted", [
    ('<a href="/reports/2026-49/">← Previous week</a>', True),
    ('<span class="navlink-disabled" aria-disabled="true">← Previous week</span>', True),
    ('<a href="/reports/2026-48/">← Previous week</a>', False),
    ('<a href="/reports/2026-50/">← Previous week</a>', False),
    ('<a href="https://example.com/reports/2026-49/">← Previous week</a>', False),
    ('<a href="/reports/2026-49/">← Previous week</a><a href="/reports/2026-49/">again</a>', False),
])
def test_page_may_link_the_real_previous_week_when_old_data_names_none(link, accepted):
    data, html = publishedPair("2026-50")
    current = '<a href="/reports/2026-49/">← Previous week</a>'
    assert data["urls"]["previous"] == "" and html.count(current) == 1
    assert weekly_reports.report_html_valid(html.replace(current, link), "2026-50", data) is accepted


def test_page_must_link_the_previous_week_its_data_names():
    data, html = publishedPair("2026-49")
    assert data["urls"]["previous"] == "/reports/2026-48/"
    removed = re.sub(r'<a href="/reports/2026-48/">[^<]*</a>', "", html)
    assert removed != html
    assert not weekly_reports.report_html_valid(removed, "2026-49", data)


@pytest.mark.parametrize("replacement", ["", "<!-- report -->", '<script>const report = "Week 48";</script>'])
def test_week48_canonical_head_cannot_mask_empty_body(replacement):
    week = "2026-48"
    data, html = publishedPair(week)
    assert weekly_reports.report_html_valid(html, week, data)
    empty = re.sub(r"(?s)<body>.*?</body>", f"<body>{replacement}</body>", html)
    assert empty != html
    assert not weekly_reports.report_html_valid(empty, week)


@pytest.mark.parametrize("old, new", [
    ("week 48</em>", "week 47</em>"),
    ("ISO 2026-W48</p>", "ISO 2025-W48</p>"),
    ("<main class=\"report-shell\">", '<main class="report-shell" hidden>'),
    ("</main>", ""),
    ('<h2 id="trendingHeading">Trending this week</h2>', ""),
    ('href="/named/#explorer/garrytan/gstack">Founder Mode', 'href="/named/#explorer/test/skill">Founder Mode'),
    ('<span class="report-space-ref">ux-audit</span>', '<span class="report-space-ref">other-bucket</span>'),
    ("</strong> 2026-11-23</span>", "</strong> 2026-11-24</span>"),
    ('href="/reports/2026-47/">← Previous week', 'href="/reports/2026-46/">← Previous week'),
    ('"headline": "Gaia Weekly Report — 2026-48"', '"headline": "Gaia Weekly Report — 2026-47"'),
])
def test_week48_detects_canonical_body_and_metadata_mismatch(old, new):
    data, html = publishedPair("2026-48")
    assert old in html
    assert not weekly_reports.report_html_valid(html.replace(old, new), "2026-48", data)


@pytest.mark.parametrize("section", ["trending", "ascended", "contested"])
def test_week48_rejects_placeholder_report_entries(section):
    data, _ = publishedPair("2026-48")
    data["sections"][section]["entries"] = [{}]
    with pytest.raises(ValueError, match=section):
        weekly_reports.read_report(json_text(data), "2026-48")


@pytest.mark.parametrize("section, field, value", [
    ("trending", "url", "/named/#explorer/test/wrong"),
    ("trending", "trendingScore", True),
    ("trending", "isNew", 0),
    ("ascended", "name", "  "),
    ("ascended", "ascendedAt", "not-a-date"),
    ("contested", "skills", [{}]),
    ("contested", "implementations", 1),
])
def test_week48_rejects_incomplete_or_mismatched_entry_fields(section, field, value):
    data, _ = publishedPair("2026-48")
    data["sections"][section]["entries"][0][field] = value
    with pytest.raises(ValueError):
        weekly_reports.read_report(json_text(data), "2026-48")


def test_week48_rejects_pruned_sections_or_rows():
    data, html = publishedPair("2026-48")
    for section in data["sections"].values():
        section["entries"] = []
    with pytest.raises(ValueError, match="no populated sections"):
        weekly_reports.read_report(json_text(data), "2026-48")
    data, html = publishedPair("2026-48")
    html = re.sub(r"(?s)<tbody>\s*<tr>.*?</tr>", "<tbody>", html, count=1)
    assert not weekly_reports.report_html_valid(html, "2026-48", data)


def test_accepts_legacy_metadata_and_empty_individual_sections():
    data, html = publishedPair("2026-43")  # legitimate empty trending section
    assert not data["sections"]["trending"]["entries"]
    script = re.search(r'(?s)(<script type="application/ld\+json"[^>]*>)(.*?)(</script>)', html)
    records = json.loads(script[2])
    assert len(records) == 2
    legacy = html[:script.start(2)] + json.dumps(records[0]) + html[script.end(2):]
    assert weekly_reports.read_report(json_text(data), "2026-43") == data
    assert weekly_reports.report_html_valid(legacy, "2026-43", data)
    assert not weekly_reports.report_html_valid(legacy.replace("No trending skills this week.", ""), "2026-43", data)
    data, html = publishedPair("2026-29")  # generated on a different ISO week
    assert weekly_reports.report_html_valid(html, "2026-29", weekly_reports.read_report(json_text(data), "2026-29"))


def test_exhaustive_join_detects_pruned_artifacts_and_ignores_draft_worktree(repo):
    commit(repo, publish=True)
    report(repo, "2026-29")
    indexes(repo, ["2026-29", "2026-28"])
    candidate = commit(repo)
    result = sensor(repo)
    assert result["2026-28"].status == "healthy"
    assert result["2026-29"].observed_state["findings"] == list(weekly_recovery.FINDINGS)
    assert result["2026-29"].observed_state["mainCommit"] != candidate
    assert "2026-30" not in result
    assert result["archive"].observed_state["assessedThrough"] == "2026-29"
    assert not (repo / ".gaia").exists()
    git(repo, "update-ref", PUBLICATION_REF, candidate)
    assert sensor(repo)["2026-29"].status == "healthy"


def test_calendar_year_rollover_w53_and_grace(repo, monkeypatch):
    commit(repo, publish=True)
    monkeypatch.setattr(weekly_reports, "FIRST_WEEK", weekly_reports.week_date("2026-53"))
    # The current week is never considered late, including after its nominal grace.
    assert set(sensor(repo, "2027-01-02T12:48:00Z")) == {"archive"}
    out = sensor(repo, "2027-01-04T00:00:00Z")
    assert out["2026-53"].status == "drift" and "2027-01" not in out
    monkeypatch.setattr(weekly_reports, "GRACE", timedelta(days=7))
    assert "2026-53" not in sensor(repo, "2027-01-04T07:59:59Z")
    assert "2026-53" in sensor(repo, "2027-01-04T08:00:00Z")


def test_duplicate_mismatched_dangling_and_invalid_week_members(repo):
    wrong = {**row("2026-29"), "url": "/reports/2026-28/"}
    indexes(repo, ["2026-28"], rows=[row("2026-28"), wrong, wrong, row("2026-00")],
            html_extra='<a href="/reports/2026-28/">copy</a><a href="/wrong/">Week 29, 2026</a>'
                       '<a href="/reports/2026-65/">bad-week</a>'
                       '<template><a href="/reports/2026-29/">not public</a></template>')
    commit(repo, publish=True)
    found = sensor(repo)
    assert found["2026-28"].observed_state["findings"] == ["duplicate-archive-html-link"]
    assert set(found["2026-29"].observed_state["findings"]) == {
        "missing-report-json", "missing-report-html", "duplicate-archive-json-row",
        "invalid-or-mismatched-archive-json-row", "missing-archive-html-link", "invalid-or-mismatched-archive-html-link",
    }
    assert not found["2026-29"].observed_state["laneEligible"]
    assert "archive-json-invalid-row" in found["archive"].observed_state["findings"]
    assert "out-of-range-or-invalid-week:2026-65" in found["archive"].observed_state["findings"]


def test_damaged_or_unavailable_coverage_cannot_clear_existing_debt(repo, monkeypatch):
    indexes(repo, [])
    commit(repo, publish=True)
    ctl = controller()
    scan = ctl.scan(repo)
    subject = next(d for d in scan.open_debts if d.subject.id == "2026-28")
    assert subject.authority.value == "B"
    write(repo, JSON_INDEX, '{"reports": [], "reports": []}')
    (repo / HTML_INDEX).unlink()
    commit(repo, publish=True)
    out = sensor(repo)
    assert "2026-28" not in out  # both copies exist; neither index can prove membership
    assert not out["archive"].observed_state["jsonIndexReadable"]
    assert not out["archive"].observed_state["htmlIndexReadable"]
    scan = ctl.scan(repo)
    assert subject.id in {d.id for d in scan.open_debts} - scan.fresh_open_debt_ids
    git(repo, "update-ref", "-d", PUBLICATION_REF)
    scan = ctl.scan(repo)
    assert scan.receipt.coverage_unknown == (WeeklyReportSensor.id,)
    assert any(d.id == subject.id for d in scan.open_debts)
    indexes(repo, ["2026-28"])
    commit(repo, publish=True)
    # An explicit skip is neither a missing report nor proof of recovery.
    monkeypatch.setattr(weekly_reports, "INTENTIONAL_SKIPS", {"2026-28": "fixture decision"})
    assert subject.id not in ctl.scan(repo).receipt.debt_resolved
    monkeypatch.setattr(weekly_reports, "INTENTIONAL_SKIPS", {})
    assert subject.id in ctl.scan(repo).receipt.debt_resolved


def test_policy_cannot_expand_weekly_proposal(repo):
    policy = (repo / POLICY).read_text(encoding="utf-8")
    write(repo, POLICY, policy.replace("        - docs/api/v1/reports/**", "        - docs/**"))
    with pytest.raises(PolicyError, match="weekly report recovery"):
        StewardPolicy.load(repo)


MAIN = '<main class="atlas" data-atlas-page="reports" data-root="../" data-snapshot="{}">'


def test_the_recovery_module_cannot_widen_the_founder_gated_paths(repo, monkeypatch):
    commit(repo, publish=True)
    ctl = controller()
    debt = next(d for d in ctl.scan(repo).open_debts if d.subject.id == "2026-29")
    monkeypatch.setattr(weekly_recovery, "paths_for", lambda *_: ("registry/named/x/y.md",))
    with pytest.raises(RoutingError, match="outside the report archive"):
        render_dispatch_prompt(repo, debt.id, controller=ctl)


def build_exact(repo, monkeypatch, *, alter_json=False, prune=False, alter_html_shell=False, mismatch_source=False,
                unpublished_source=False, misorder=False, snapshot=False):
    if snapshot:
        indexes(repo, ["2026-28"], shell=MAIN.format("2026-07-20"))
    commit(repo, publish=True)
    ctl = controller()
    debt = next(d for d in ctl.scan(repo).open_debts if d.subject.id == "2026-29")
    result, prompt = render_dispatch_prompt(repo, debt.id, controller=ctl)
    packet = result.artifact
    assert packet.allowed_paths == (*week_paths("2026-29"), JSON_INDEX, HTML_INDEX)
    assert "#2674" in prompt and "never write here" in prompt.lower()
    git(repo, "checkout", "-qb", "exact-source")
    report(repo, "2026-29")
    if mismatch_source:
        path = week_paths("2026-29")[1]
        write(repo, path, (repo / path).read_text().replace(">Test skill</a>", ">Different skill</a>"))
    source = commit(repo)
    remote = repo.parent / f"{repo.name}-origin.git"
    git(repo, "init", "--quiet", "--bare", str(remote))
    monkeypatch.setattr(weekly_recovery, "PUBLICATION", str(remote))
    git(repo, "push", "--quiet", str(remote), f"{packet.head_commit if unpublished_source else source}:refs/heads/kept")
    if unpublished_source:
        # Everything a builder can write locally still proves nothing.
        git(repo, "tag", "builder-made", source)
        git(repo, "update-ref", "refs/remotes/origin/exact-source", source)
        git(repo, "remote", "add", "origin", str(repo))  # an origin the builder controls does not count either
    git(repo, "checkout", "--detach", packet.head_commit)
    for path in week_paths("2026-29"):
        write(repo, path, git(repo, "show", f"{source}:{path}"))
    shell = "changed" if alter_html_shell else MAIN.format("2026-07-21") if snapshot else ""
    indexes(repo, ["2026-29"] if prune else ["2026-28", "2026-29"] if misorder else ["2026-29", "2026-28"], shell=shell)
    pair = week_paths("2026-29")
    if alter_json:
        data = json.loads((repo / pair[0]).read_text())
        data["sections"]["trending"]["entries"][0]["trendingScore"] = 1
        write(repo, pair[0], json_text(data))
    git(repo, "add", "docs")
    diff = git(repo, "diff", "--cached", "--full-index")
    proof = {
        "mode": "exact-git", "week": "2026-29", "mainCommit": packet.head_commit, "sourceCommit": source,
        "sha256": {p: hashlib.sha256((repo / p).read_bytes()).hexdigest() for p in pair},
        "blobs": {p: git(repo, "rev-parse", f"{source}:{p}").strip() for p in pair},
        "search": "fixture ref search", "limitations": "fixture only",
    }
    transcript = json_text({"schemaVersion": "steward-proof-transcript-v1", "entries": [
        {"contractIndex": 1, "command": "statement", "exitCode": 0, "output": json.dumps(proof)},
        {"contractIndex": 2, "command": "git log", "exitCode": 0, "output": "fixture source"},
        {"contractIndex": 3, "command": "git diff --check", "exitCode": 0, "output": "fixture checks"},
    ]})
    return ctl, debt, packet, diff, transcript


def test_exact_recovery_routes_through_mechanical_and_independent_review(repo, tmp_path, monkeypatch):
    ctl, debt, packet, diff, transcript = build_exact(repo, monkeypatch)
    # Put only proposal evidence (not report writes) into the local verification handoff.
    diff_path, proof_path = tmp_path / "candidate.diff", tmp_path / "proof.json"
    diff_path.write_text(diff)
    proof_path.write_text(transcript)
    result, _, _ = render_verification(repo, debt.id, diff_path=diff_path, proof_path=proof_path,
                                       controller=ctl, dispatch_id=packet.dispatch_id)
    assert result.artifact.verdict == "pending", result.artifact.reasons
    assert {d.id for d in result.scan.open_debts} == {debt.id}


@pytest.mark.parametrize("mutation, reason", [
    ("alter_json", "original Git blobs"), ("prune", "preserve all existing rows"), ("alter_html_shell", "archive HTML must preserve"),
    ("mismatch_source", "does not match the canonical JSON"),
    ("unpublished_source", "not on any fetched branch"), ("misorder", "newest-first"),
])
def test_recovery_refuses_fabricated_bytes_and_collateral_edits(repo, mutation, reason, monkeypatch):
    _, _, packet, diff, transcript = build_exact(repo, monkeypatch, **{mutation: True})
    violations = weekly_recovery.recovery_violations(
        repo, packet, parse_unified_diff(diff), diff,
        parse_proof_transcript(transcript, proof_contract_length=len(packet.proof)), packet.head_commit, NOW,
    )
    assert reason in violations[0]


def test_exact_recovery_is_refused_when_github_cannot_be_asked(repo, monkeypatch):
    _, _, packet, diff, transcript = build_exact(repo, monkeypatch)
    monkeypatch.setattr(weekly_recovery, "PUBLICATION", str(repo.parent / "gone.git"))
    violations = weekly_recovery.recovery_violations(
        repo, packet, parse_unified_diff(diff), diff,
        parse_proof_transcript(transcript, proof_contract_length=len(packet.proof)), packet.head_commit, NOW,
    )
    assert "GitHub could not be asked" in violations[0]


def test_local_git_settings_cannot_redirect_the_published_check(repo, monkeypatch):
    """A builder who controls the checkout's configuration must not choose who answers."""
    commit(repo, publish=True)
    real, fake = (str(repo.parent / f"{repo.name}-{name}.git") for name in ("real", "fake"))
    for remote in (real, fake):
        git(repo, "init", "--quiet", "--bare", remote)
    git(repo, "push", "--quiet", real, "HEAD:refs/heads/main")
    invented = commit(repo)
    git(repo, "push", "--quiet", fake, "HEAD:refs/heads/main")
    monkeypatch.setattr(weekly_recovery, "PUBLICATION", real)
    git(repo, "config", f"url.{fake}.insteadOf", real)
    for name, value in {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": f"url.{fake}.insteadOf", "GIT_CONFIG_VALUE_0": real,
                        "GIT_DIR": str(repo / ".git")}.items():
        monkeypatch.setenv(name, value)
    assert invented in subprocess.run(["git", "ls-remote", real], cwd=repo, capture_output=True, text=True).stdout
    with pytest.raises(weekly_recovery.RecoveryRefused, match="not on any fetched branch"):
        weekly_recovery._requirePublished(repo, invented)


def test_recovery_accepts_the_prerender_snapshot_date_but_no_other_shell_change(repo, monkeypatch):
    _, _, packet, diff, transcript = build_exact(repo, monkeypatch, snapshot=True)

    def violations(text):
        return weekly_recovery.recovery_violations(
            repo, packet, parse_unified_diff(text), text,
            parse_proof_transcript(transcript, proof_contract_length=len(packet.proof)), packet.head_commit, NOW,
        )

    assert violations(diff) == []
    dated = 'data-snapshot="2026-07-21">'
    assert dated in diff
    for wrong in ('data-snapshot="soon">', 'data-snapshot="2026-07-21" onclick="x()">'):
        assert "archive HTML must preserve" in violations(diff.replace(dated, wrong))[0]


@pytest.mark.parametrize("surface", ["json", "html", "pair"])
def test_lane_scopes_index_only_and_refuses_existing_corrupt_report(repo, surface):
    report(repo, "2026-29")
    commit(repo, publish=True)
    ctl = controller()
    result, _ = render_lane_next(repo, controller=ctl)
    assert result.artifact.allowed_paths == (JSON_INDEX, HTML_INDEX)
    jpath, hpath = week_paths("2026-29")
    if surface == "json":
        data = json.loads((repo / jpath).read_text())
        data["sections"]["trending"]["entries"] = [{}]
        write(repo, jpath, json_text(data))
    elif surface == "html":
        write(repo, hpath, re.sub(r"<body>.*</body>", "<body></body>", (repo / hpath).read_text()))
    else:
        write(repo, hpath, (repo / hpath).read_text().replace(">Test skill</a>", ">Wrong skill</a>"))
    commit(repo, publish=True)
    observation = sensor(repo)["2026-29"]
    assert f"invalid-or-mismatched-report-{'json' if surface == 'json' else 'html'}" in observation.observed_state["findings"]
    assert observation.observed_state["laneEligible"] is False
    with pytest.raises(RoutingError, match="not eligible"):
        render_dispatch_prompt(repo, result.artifact.debt["id"], controller=ctl)


def test_historical_projection_source_pins_and_postdating(repo):
    source_time = "2026-07-13T07:55:00Z"
    for path, collection in zip(weekly_recovery.INPUTS, ("skills", "skills", "buckets")):
        write(repo, path, json_text({"generatedAt": STAMP, collection: []}))
    write(repo, weekly_recovery.GENERATOR, "# pinned fixture\n")
    write(repo, weekly_recovery.TEMPLATES + "/report.html", "fixture\n")
    git(repo, "add", "docs", "scripts", "founder")
    git(repo, "commit", "-qm", "source projection snapshot", stamp=source_time)
    source = git(repo, "rev-parse", "HEAD").strip()
    # Commit a later snapshot on main but do not publish the missing week there.
    write(repo, weekly_recovery.INPUTS[0], json_text({"generatedAt": NOW, "skills": []}))
    main = commit(repo, publish=True)
    week = "2026-29"
    report(repo, week)
    jpath, hpath = week_paths(week)
    write(repo, jpath, (repo / jpath).read_text().replace(STAMP, source_time))
    candidate = {p: (repo / p).read_text() for p in (jpath, hpath)}
    pins = {
        "week": week, "mainCommit": main, "mode": "historical-projections",
        "sha256": {p: hashlib.sha256(text.encode()).hexdigest() for p, text in candidate.items()},
        "search": "no originals in fixture", "limitations": "snapshot only", "sourceCommit": source,
        "generatorBlob": git(repo, "rev-parse", f"{source}:{weekly_recovery.GENERATOR}").strip(),
        "templateTree": git(repo, "rev-parse", f"{source}:{weekly_recovery.TEMPLATES}").strip(),
        "inputs": {p: {"blob": git(repo, "rev-parse", f"{source}:{p}").strip(), "generatedAt": STAMP}
                   for p in weekly_recovery.INPUTS},
    }
    tree = weekly_reports.ArchiveTree(repo, main)
    weekly_recovery._require_source(repo, main, week, candidate, pins, tree)
    with pytest.raises(weekly_recovery.RecoveryRefused, match="pre-run source window"):
        weekly_recovery._require_source(repo, main, week, candidate, {**pins, "sourceCommit": main}, tree)
    altered = {**pins, "inputs": {**pins["inputs"], weekly_recovery.INPUTS[0]: {"generatedAt": NOW}}}
    with pytest.raises(weekly_recovery.RecoveryRefused, match="three historical blob IDs"):
        weekly_recovery._require_source(repo, main, week, candidate, altered, tree)
    artifact = {**pins, "mode": "retained-artifact", "runId": 12, "artifactId": 34, "artifactSha256": "a" * 64}
    weekly_recovery._require_source(repo, main, week, candidate, artifact, tree)
    with pytest.raises(weekly_recovery.RecoveryRefused, match="immutable run"):
        weekly_recovery._require_source(repo, main, week, candidate, {**artifact, "artifactId": True}, tree)


def test_verification_refuses_moved_main_even_if_gap_still_exists(repo, monkeypatch):
    _, _, packet, diff, transcript = build_exact(repo, monkeypatch)
    git(repo, "checkout", "--detach", "--force", packet.head_commit)
    commit(repo, publish=True)
    violations = weekly_recovery.recovery_violations(
        repo, packet, parse_unified_diff(diff), diff,
        parse_proof_transcript(transcript, proof_contract_length=len(packet.proof)), packet.head_commit, NOW,
    )
    assert "publication tip or finding changed" in violations[0]
