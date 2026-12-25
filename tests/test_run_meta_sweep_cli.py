"""Regression for #2701: run_meta_sweep.py CLI, output paths and honest labelling.

The runner used to ignore its arguments (``--help`` ran the full sweep), rewrite
the tracked 2026-09-04 report in place under September's date, print a
fabricated "100% precision" adversarial figure, and ship hardcoded fusion and
generic-proposal literals as if they were findings.
"""

from __future__ import annotations

import datetime
import json
import os
import subprocess
import sys

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(REPO_ROOT, "scripts", "run_meta_sweep.py")
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
sys.path.insert(0, os.path.join(REPO_ROOT, "scripts"))

import run_meta_sweep as sweep  # noqa: E402

FIXED = datetime.datetime(2031, 2, 3, 4, 5, 6, tzinfo=datetime.timezone.utc)
HISTORICAL = [
    os.path.join(REPO_ROOT, "docs", "meta", "reports", "2026-09-04-registry-integrity-sweep.findings.json"),
    os.path.join(REPO_ROOT, "docs", "meta", "reports", "2026-09-04-registry-integrity-sweep.html"),
]


def fileState(paths):
    state = {}
    for path in paths:
        if os.path.exists(path):
            with open(path, "rb") as handle:
                state[path] = handle.read()
        else:
            state[path] = None
    return state


def test_help_prints_usage_and_runs_nothing():
    before = fileState(HISTORICAL)
    result = subprocess.run(
        [sys.executable, SCRIPT, "--help"], capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0
    assert "usage:" in result.stdout
    assert "--report-slug" in result.stdout
    assert "=== Gaia Meta Sweep Audit ===" not in result.stdout
    assert fileState(HISTORICAL) == before


def test_refuses_to_overwrite_existing_default_report(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sweep, "utcNow", lambda: FIXED)

    def mustNotRun():
        raise AssertionError("the sweep must not start when the output would overwrite a report")

    monkeypatch.setattr(sweep, "load_registry", mustNotRun)
    existing = tmp_path / "2031-02-03-meta-audit.html"
    existing.write_text("keep me", encoding="utf-8")

    code = sweep.run_meta_sweep(["--out-dir", str(tmp_path), "--skip-liveness"])

    assert code == 2
    assert existing.read_text(encoding="utf-8") == "keep me"
    assert not (tmp_path / "2031-02-03-meta-audit.findings.json").exists()
    assert "refusing to overwrite" in capsys.readouterr().err


def test_relative_out_dir_resolves_against_the_current_directory(tmp_path, monkeypatch):
    monkeypatch.setattr(sweep, "utcNow", lambda: FIXED)
    monkeypatch.setattr(sweep, "load_registry", lambda: pytest.fail("sweep must not start"))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "out").mkdir()
    existing = tmp_path / "out" / "2031-02-03-meta-audit.findings.json"
    existing.write_text("keep me", encoding="utf-8")
    # The refusal proves the relative path was resolved under the cwd, not the repo.
    assert sweep.run_meta_sweep(["--out-dir", "out", "--skip-liveness"]) == 2
    assert existing.read_text(encoding="utf-8") == "keep me"
    assert not os.path.exists(os.path.join(REPO_ROOT, "out"))


@pytest.mark.parametrize("slug", ["../escape", "nested/slug", ".hidden", ""])
def test_rejects_slug_that_is_not_a_plain_stem(tmp_path, monkeypatch, slug):
    monkeypatch.setattr(sweep, "load_registry", lambda: pytest.fail("sweep must not start"))
    assert sweep.run_meta_sweep(["--out-dir", str(tmp_path), "--report-slug", slug]) == 2
    assert list(tmp_path.iterdir()) == []


def test_no_write_runs_the_sweep_and_writes_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(sweep, "utcNow", lambda: FIXED)
    before = fileState(HISTORICAL)
    assert sweep.run_meta_sweep(["--out-dir", str(tmp_path), "--skip-liveness", "--no-write"]) == 0
    assert list(tmp_path.iterdir()) == []
    assert fileState(HISTORICAL) == before


@pytest.fixture(scope="module")
def writtenReport(tmp_path_factory):
    """One real (offline) sweep with an explicit slug over pre-existing files."""
    outDir = tmp_path_factory.mktemp("sweep")
    slug = "explicit-overwrite"
    for suffix in (".findings.json", ".html"):
        (outDir / f"{slug}{suffix}").write_text("stale", encoding="utf-8")
    before = fileState(HISTORICAL)
    patch = pytest.MonkeyPatch()
    patch.setattr(sweep, "utcNow", lambda: FIXED)
    try:
        code = sweep.run_meta_sweep(
            ["--out-dir", str(outDir), "--report-slug", slug, "--skip-liveness"]
        )
    finally:
        patch.undo()
    assert fileState(HISTORICAL) == before
    findings = json.loads((outDir / f"{slug}.findings.json").read_text(encoding="utf-8"))
    html = (outDir / f"{slug}.html").read_text(encoding="utf-8")
    return code, findings, html


def test_explicit_slug_overwrites_and_exits_zero(writtenReport):
    code, findings, html = writtenReport
    assert code == 0
    assert findings["reportSlug"] == "explicit-overwrite"
    assert html != "stale"


def test_audit_date_comes_from_the_clock(writtenReport):
    _, findings, html = writtenReport
    assert findings["auditDate"] == "2031-02-03T04:05:06Z"
    assert "February 2031" in html
    assert "February 3, 2031" in html
    assert "2026-09-04" not in json.dumps(findings)
    assert "September" not in html


def test_no_fabricated_precision_or_adversarial_claim(writtenReport):
    _, findings, html = writtenReport
    assert "survivalRate" not in findings
    wf = findings["wellFormedness"]
    assert wf["flagged"] == wf["kept"] + wf["dropped"]
    assert findings["coverage"]["phases"]["verify"].startswith("not covered")
    assert "% precision" not in html.lower()
    assert "Adversarial Survival" not in html


def test_hardcoded_proposals_are_gone_and_coverage_is_partial(writtenReport):
    _, findings, html = writtenReport
    assert findings["semanticFusionCandidates"] == []
    assert findings["newGenericProposals"] == []
    assert findings["label"] == "PARTIAL META AUDIT"
    phases = findings["coverage"]["phases"]
    for phase in ("appraise", "fuse", "propose", "verify"):
        assert phases[phase].startswith("not covered"), phase
    assert "gaia steward scan" in phases["appraise"]
    dims = findings["coverage"]["dimensions"]
    assert dims["liveness"].startswith("skipped")
    assert dims["grade-mismatch"].startswith("not run")
    others = {dim: text for dim, text in dims.items() if dim not in ("liveness", "grade-mismatch")}
    assert len(others) == 11
    assert set(others.values()) == {"covered"}
    assert phases["survey"].startswith("partial")
    assert "grade-mismatch" not in findings["findings"]
    # Former hardcoded proposal ids (react-performance-optimization is a real
    # generic that the brand-coupled dimension may legitimately list).
    for literal in ("web-data-extraction", "autonomous-deep-research",
                    "managed-backend-services", "frontend-runtime-profiling",
                    "self-healing-test-loop"):
        assert literal not in html
    assert "<code>firecrawl</code>, <code>supabase</code>" not in html
    assert "PARTIAL META AUDIT" in html
    assert "Fuse phase not covered" in html
    assert "Propose phase not covered" in html


def test_grade_floor_table_reads_the_engine(writtenReport):
    from gaia_cli.trustMagnitude import GRADE_A_FLOOR, GRADE_C_FLOOR, GRADE_S_FLOOR

    _, _, html = writtenReport
    assert f"TM ≥ {GRADE_S_FLOOR:.1f}" in html
    assert "n/a" not in html
    assert f"TM ≥ {GRADE_A_FLOOR:.1f}" in html
    assert f"TM &lt; {GRADE_C_FLOOR:.1f}" in html
