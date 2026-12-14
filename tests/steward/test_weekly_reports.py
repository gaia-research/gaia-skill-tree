"""Committed-publication census and independently reviewed recovery proposals (#2680)."""

import hashlib
import json
import os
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
    data.update({"schemaVersion": "1.0.0", "generator": "gaia-content-engine", "generatorVersion": "1.2.3",
                 "sections": {key: {"title": key, "entries": []} for key in ("trending", "ascended", "contested")},
                 "urls": {"canonical": ORIGIN + url, "json": api, "archive": "/reports/", "previous": ""}})
    jpath, hpath = week_paths(week)
    write(root, jpath, json_text(data))
    write(root, hpath, page(url, api, f"<h1>Week {week[5:]}</h1>"))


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


def build_exact(repo, *, alter_json=False, prune=False, alter_html_shell=False):
    commit(repo, publish=True)
    ctl = controller()
    debt = next(d for d in ctl.scan(repo).open_debts if d.subject.id == "2026-29")
    result, prompt = render_dispatch_prompt(repo, debt.id, controller=ctl)
    packet = result.artifact
    assert packet.allowed_paths == (*week_paths("2026-29"), JSON_INDEX, HTML_INDEX)
    assert "#2674" in prompt and "never write here" in prompt.lower()
    git(repo, "checkout", "-qb", "exact-source")
    report(repo, "2026-29")
    source = commit(repo)
    git(repo, "checkout", "--detach", packet.head_commit)
    for path in week_paths("2026-29"):
        write(repo, path, git(repo, "show", f"{source}:{path}"))
    indexes(repo, ["2026-29"] if prune else ["2026-29", "2026-28"], shell="changed" if alter_html_shell else "")
    pair = week_paths("2026-29")
    if alter_json:
        write(repo, pair[0], (repo / pair[0]).read_text().replace('"1.2.3"', '"1.2.4"'))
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


def test_exact_recovery_routes_through_mechanical_and_independent_review(repo, tmp_path):
    ctl, debt, packet, diff, transcript = build_exact(repo)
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
])
def test_recovery_refuses_fabricated_bytes_and_collateral_edits(repo, mutation, reason):
    _, _, packet, diff, transcript = build_exact(repo, **{mutation: True})
    violations = weekly_recovery.recovery_violations(
        repo, packet, parse_unified_diff(diff), diff,
        parse_proof_transcript(transcript, proof_contract_length=len(packet.proof)), packet.head_commit, NOW,
    )
    assert reason in violations[0]


def test_lane_scopes_index_only_and_refuses_existing_corrupt_report(repo):
    report(repo, "2026-29")
    commit(repo, publish=True)
    ctl = controller()
    result, _ = render_lane_next(repo, controller=ctl)
    assert result.artifact.allowed_paths == (JSON_INDEX, HTML_INDEX)
    write(repo, week_paths("2026-29")[0], "{}")
    commit(repo, publish=True)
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


def test_verification_refuses_moved_main_even_if_gap_still_exists(repo):
    _, _, packet, diff, transcript = build_exact(repo)
    git(repo, "checkout", "--detach", "--force", packet.head_commit)
    commit(repo, publish=True)
    violations = weekly_recovery.recovery_violations(
        repo, packet, parse_unified_diff(diff), diff,
        parse_proof_transcript(transcript, proof_contract_length=len(packet.proof)), packet.head_commit, NOW,
    )
    assert "publication tip or finding changed" in violations[0]
