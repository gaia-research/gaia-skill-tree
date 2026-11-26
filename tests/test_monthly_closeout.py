"""Tests for the Gaia monthly closeout package, skill, and sample fixtures."""

from __future__ import annotations

import copy
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.add_post import parse_frontmatter as parse_post_frontmatter
from scripts.monthly_closeout import (
    build_coverage_manifest,
    check_source_projection_parity,
    compute_cutoff_window,
    reconcile_monthly_changes,
    render_markdown_report,
    validate_closeout_ledger,
)
from scripts.monthly_closeout.cli import main as closeout_main
from scripts.monthly_closeout.schema import parse_utc_timestamp
from scripts.quick_validate_skill import validate_skill

REPO_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_FIXTURE = REPO_ROOT / "tests" / "fixtures" / "monthly_closeout" / "sample_2026_10_routine"
SAMPLE_REPORT_DIR = REPO_ROOT / "tests" / "fixtures" / "monthly_closeout" / "sample_report"
AGENTS_SKILL = REPO_ROOT / ".agents" / "skills" / "gaia-monthly-closeout" / "SKILL.md"
CLAUDE_SKILL = REPO_ROOT / ".claude" / "skills" / "gaia-monthly-closeout" / "SKILL.md"


def _copy_fixture_repo(tmp_path: Path) -> Path:
    dest = tmp_path / "repo"
    shutil.copytree(SAMPLE_FIXTURE, dest)
    return dest


def _complete_dispositions() -> dict[str, dict[str, str]]:
    return {
        "generic:code-review": {
            "disposition": "reviewed-no-change",
            "proof": "test-proof-code-review",
        },
        "generic:test-automation": {
            "disposition": "reviewed-no-change",
            "proof": "test-proof-test-automation",
        },
        "generic:ci-quality-pipeline": {
            "disposition": "reviewed-no-change",
            "proof": "test-proof-ci-quality-pipeline",
        },
        "named:alice/code-reviewer": {
            "disposition": "reviewed-no-change",
            "proof": "test-proof-alice-code-reviewer",
        },
        "named:bob/test-runner": {
            "disposition": "reviewed-no-change",
            "proof": "test-proof-bob-test-runner",
        },
        "named:carol/quality-suite": {
            "disposition": "reviewed-no-change",
            "proof": "test-proof-carol-quality-suite",
        },
    }


def _complete_inputs(**extra: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "dispositions": _complete_dispositions(),
        "metaSweep": {
            "dimensionsRun": 13,
            "receipt": "test-meta-sweep-13d",
            "independentVerifications": [],
        },
        "publicSurfaceVerification": {
            "desktopCaptured": True,
            "mobileCaptured": True,
            "receipt": "test-preview-desktop-mobile",
        },
    }
    payload.update(extra)
    return payload


def _quiet_baseline(repo: Path) -> dict[str, object]:
    cov = build_coverage_manifest(repo, dispositions=_complete_dispositions())
    return reconcile_monthly_changes(cov)["currentSnapshot"]


def test_quiet_unchanged_month_requires_baseline_dispositions_sweep_and_preview(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    out_dir = tmp_path / "out"
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")
    inputs_path = tmp_path / "quiet_inputs.json"
    inputs_path.write_text(json.dumps(_complete_inputs()), encoding="utf-8")

    rc = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_dir),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(inputs_path),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-quiet-sha",
        ]
    )
    assert rc == 0
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert ledger["verdict"] == "pass"
    assert ledger["reconciliation"]["monthProfile"] == "quiet-no-change"
    assert ledger["reconciliation"]["reconciliationComplete"] is True
    assert ledger["auditCoverage"]["complete"] is True
    delta = ledger["reconciliation"]["inventoryDelta"]
    assert delta["baselineProvided"] is True
    assert delta["genericsAdded"] == []
    assert delta["namedAdded"] == []
    assert delta["rankChanges"] == []
    assert delta["evidenceDeltas"] == []
    assert ledger["humanGatedHolds"] == []

    # Missing baseline must NEVER return quiet-no-change and must fail closed.
    no_base_dir = tmp_path / "no_base"
    rc_no_base = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(no_base_dir),
            "--inputs",
            str(inputs_path),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-no-base",
        ]
    )
    assert rc_no_base == 1
    no_base_ledger = json.loads((no_base_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert no_base_ledger["verdict"] == "fail"
    assert no_base_ledger["reconciliation"]["monthProfile"] == "unknown-no-baseline"
    assert no_base_ledger["reconciliation"]["reconciliationComplete"] is False
    assert "missing baseline snapshot" in no_base_ledger["reconciliation"]["reconciliationErrors"]


def test_invalid_baseline_shape_fails_closed(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    cov = build_coverage_manifest(repo, dispositions=_complete_dispositions())
    bad_rec = reconcile_monthly_changes(cov, baseline={"foo": "bar"})
    assert bad_rec["reconciliationComplete"] is False
    assert bad_rec["monthProfile"] == "invalid-baseline"
    assert bad_rec["reconciliationErrors"]

    bad_rec2 = reconcile_monthly_changes(cov, baseline={"generics": {}, "namedSkills": "bad"})
    assert bad_rec2["reconciliationComplete"] is False
    assert bad_rec2["monthProfile"] == "invalid-baseline"


def test_missing_and_invalid_dispositions_fail_closed(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)

    # Absent dispositions must default every record to missing-coverage.
    cov_none = build_coverage_manifest(repo)
    assert cov_none["coverageComplete"] is False
    assert cov_none["namedMissing"] == 3
    assert cov_none["genericMissing"] == 3
    assert len(cov_none["missingCoverage"]) == 6
    assert all(r["disposition"] == "missing-coverage" for r in cov_none["records"])
    assert all(
        "unreviewed: missing per-record audit disposition receipt" in r["reason"]
        for r in cov_none["records"]
    )

    # Non-dict dispositions fails closed with error.
    cov_nondict = build_coverage_manifest(repo, dispositions=["bad"])
    assert cov_nondict["coverageComplete"] is False
    assert any("dispositions must be an object/dict" in e for e in cov_nondict["errors"])

    # Invalid disposition or missing proof/receipt fails closed.
    bad_disp = _complete_dispositions()
    bad_disp["named:alice/code-reviewer"] = {"disposition": "reviewed-no-change", "proof": ""}
    bad_disp["named:bob/test-runner"] = {"disposition": "bogus", "proof": "ok"}
    bad_disp["generic:code-review"] = "not-a-dict"  # type: ignore[assignment]
    cov_bad = build_coverage_manifest(repo, dispositions=bad_disp)
    assert cov_bad["coverageComplete"] is False
    assert cov_bad["namedMissing"] == 2
    assert cov_bad["genericMissing"] == 1
    assert len(cov_bad["errors"]) == 3

    # CLI run without dispositions exits 1.
    out_dir = tmp_path / "out_missing_disp"
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")
    inputs_path = tmp_path / "no_disp_inputs.json"
    no_disp = _complete_inputs()
    del no_disp["dispositions"]
    inputs_path.write_text(json.dumps(no_disp), encoding="utf-8")
    rc = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_dir),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(inputs_path),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-no-disp",
        ]
    )
    assert rc == 1
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert ledger["verdict"] == "fail"
    assert ledger["coverage"]["coverageComplete"] is False


def test_malformed_inputs_category_fails_closed_never_quiet(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    out_dir = tmp_path / "out"
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")
    inputs_path = tmp_path / "bad_inputs.json"
    inputs_path.write_text(
        json.dumps(_complete_inputs(challengerLeads={"not": "a-list"})),
        encoding="utf-8",
    )

    rc = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_dir),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(inputs_path),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-bad-inputs",
        ]
    )
    assert rc == 1
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert ledger["verdict"] == "fail"
    assert ledger["reconciliation"]["reconciliationComplete"] is False
    assert ledger["reconciliation"]["monthProfile"] != "quiet-no-change"
    assert any("challengerLeads" in err for err in ledger["reconciliation"]["reconciliationErrors"])


def test_routine_month_dedupe_and_stage_separation(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    out_dir = tmp_path / "out"

    rc = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_dir),
            "--baseline",
            str(repo / "baseline.json"),
            "--inputs",
            str(repo / "inputs.json"),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-routine-sha",
        ]
    )
    assert rc == 0
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert ledger["verdict"] == "held"
    rec = ledger["reconciliation"]
    assert rec["monthProfile"] == "active-changes"
    assert rec["duplicateInputCount"] == 1
    assert rec["inventoryDelta"]["rankChanges"] == [
        {"id": "alice/code-reviewer", "fromLevel": "1★", "toLevel": "2★"}
    ]
    assert len(rec["inventoryDelta"]["evidenceDeltas"]) == 1
    stages_by_kind = {item["kind"]: item["stage"] for item in rec["reconciledItems"]}
    assert stages_by_kind["upstream-update"] == "observation"
    assert stages_by_kind["meta-finding"] == "verified-finding"
    assert stages_by_kind["challenger-lead"] == "candidate-lead"
    assert stages_by_kind["rank-correction"] == "approved-consequence"
    assert stages_by_kind["publish-request"] == "proposed-canonical-action"


def test_contested_challenger_no_penalty_and_no_false_pass(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    out_dir = tmp_path / "out"
    rc = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_dir),
            "--baseline",
            str(repo / "baseline.json"),
            "--inputs",
            str(repo / "inputs.json"),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-challenger-sha",
        ]
    )
    assert rc == 0
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    challengers = ledger["reconciliation"]["challengerLeads"]
    assert len(challengers) == 1
    assert challengers[0]["disposition"] == "contested-no-penalty"
    assert challengers[0]["canonicalPenaltyApplied"] is False

    tampered = copy.deepcopy(ledger)
    for item in tampered["reconciliation"]["reconciledItems"]:
        if item["kind"] == "challenger-lead":
            item["canonicalPenaltyApplied"] = True
    errors = validate_closeout_ledger(tampered)
    assert any("canonicalPenaltyApplied" in e for e in errors)


def test_authorized_approved_rank_correction(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    cov = build_coverage_manifest(repo, dispositions=_complete_dispositions())
    rec = reconcile_monthly_changes(
        cov,
        baseline=_quiet_baseline(repo),
        inputs={
            "intakeQueue": [
                {
                    "kind": "rank-correction",
                    "targetId": "alice/code-reviewer",
                    "url": "https://github.com/alice/code-reviewer/blob/main/fixture.skill.md",
                    "approvedBy": "mbtiongson1",
                    "approvalRef": "PR#2500",
                }
            ]
        },
    )
    assert rec["reconciliationComplete"] is True
    assert len(rec["approvedConsequences"]) == 1
    assert rec["approvedConsequences"][0]["stage"] == "approved-consequence"
    assert rec["humanGatedHolds"] == []


def test_provisional_to_final_cutoff_and_resume(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    out_dir = tmp_path / "out"
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")
    inputs_path = tmp_path / "quiet_inputs.json"
    inputs_path.write_text(json.dumps(_complete_inputs()), encoding="utf-8")

    rc1 = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_dir),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(inputs_path),
            "--now",
            "2026-10-31T23:55:00Z",
            "--source-sha",
            "fixture-prov-sha",
        ]
    )
    assert rc1 == 0
    prov_ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert prov_ledger["cutoff"]["cutoffStatus"] == "provisional"
    assert prov_ledger["verdict"] == "pass-provisional"
    prov_report = (out_dir / "closeout-report.md").read_text(encoding="utf-8")
    assert "PROVISIONAL RUN" in prov_report

    tampered_final = copy.deepcopy(prov_ledger)
    tampered_final["cutoff"]["cutoffStatus"] = "final"
    assert any("cutoffStatus cannot be 'final'" in e for e in validate_closeout_ledger(tampered_final))

    rc2 = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_dir),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(inputs_path),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-final-sha",
            "--resume",
        ]
    )
    assert rc2 == 0
    final_ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert final_ledger["cutoff"]["cutoffStatus"] == "final"
    assert final_ledger["cutoff"]["reconciledFromProvisional"] is True
    assert final_ledger["verdict"] == "pass"
    assert len(final_ledger["priorRuns"]) == 1
    checkpoint = json.loads((out_dir / "checkpoint.json").read_text(encoding="utf-8"))
    assert len(checkpoint["runs"]) == 2


def test_early_cutoff_override_cannot_finalize_before_month_end(tmp_path: Path) -> None:
    cutoff = compute_cutoff_window(
        month="2026-10",
        now_utc=parse_utc_timestamp("2026-10-03T12:00:00Z"),
        cutoff_override="2026-10-02T00:00:00Z",
    )
    assert cutoff["monthEndUtc"] == "2026-10-31T23:59:59Z"
    assert cutoff["cutoffUtc"] == "2026-10-31T23:59:59Z"
    assert cutoff["earlyCutoffOverride"] is True
    assert cutoff["cutoffStatus"] == "provisional"

    with pytest.raises(ValueError, match="windowStartUtc"):
        compute_cutoff_window(
            month="2026-10",
            now_utc=parse_utc_timestamp("2026-10-03T12:00:00Z"),
            cutoff_override="2026-09-30T23:59:59Z",
        )

    repo = _copy_fixture_repo(tmp_path)
    for rel_path, ts in (
        ("docs/graph/ledger/data.json", "2026-10-03T11:00:00Z"),
        ("docs/api/v1/leaderboard.json", "2026-10-03T11:00:00Z"),
        ("docs/graph/named/index.json", "2026-10-03"),
    ):
        surface_path = repo / rel_path
        surface_data = json.loads(surface_path.read_text(encoding="utf-8"))
        surface_data["generatedAt"] = ts
        surface_path.write_text(json.dumps(surface_data), encoding="utf-8")

    out_dir = tmp_path / "out"
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")
    inputs_path = tmp_path / "quiet_inputs.json"
    inputs_path.write_text(json.dumps(_complete_inputs()), encoding="utf-8")

    rc = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_dir),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(inputs_path),
            "--now",
            "2026-10-03T12:00:00Z",
            "--cutoff",
            "2026-10-02T00:00:00Z",
            "--source-sha",
            "fixture-early-cutoff",
        ]
    )
    assert rc == 0
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert ledger["cutoff"]["cutoffStatus"] == "provisional"
    assert ledger["cutoff"]["earlyCutoffOverride"] is True
    assert ledger["verdict"] == "pass-provisional"

    tampered = copy.deepcopy(ledger)
    tampered["cutoff"]["cutoffStatus"] = "final"
    tampered["cutoff"]["cutoffUtc"] = "2026-10-02T00:00:00Z"
    assert any("monthEndUtc" in e for e in validate_closeout_ledger(tampered))


def test_corrupted_or_wrong_month_checkpoint_fails_closed(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    out_dir = tmp_path / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")
    inputs_path = tmp_path / "quiet_inputs.json"
    inputs_path.write_text(json.dumps(_complete_inputs()), encoding="utf-8")

    # 1. Corrupted JSON checkpoint.
    cp_path = out_dir / "checkpoint.json"
    cp_path.write_text("{not valid json", encoding="utf-8")
    rc_corrupt = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_dir),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(inputs_path),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-corrupt-cp",
            "--resume",
        ]
    )
    assert rc_corrupt == 1
    corrupt_ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert corrupt_ledger["verdict"] == "fail"
    assert "corrupted" in corrupt_ledger["checkpointError"]
    # Corrupted checkpoint preserved for inspection.
    assert cp_path.read_text(encoding="utf-8") == "{not valid json"

    # 2. Wrong-month checkpoint.
    cp_path.write_text(
        json.dumps(
            {
                "schemaVersion": "monthly-closeout-v1",
                "month": "2026-09",
                "runs": [{"runAtUtc": "2026-09-30T23:55:00Z", "cutoffStatus": "provisional"}],
            }
        ),
        encoding="utf-8",
    )
    rc_mismatch = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_dir),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(inputs_path),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-wrong-month-cp",
            "--resume",
        ]
    )
    assert rc_mismatch == 1
    mismatch_ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert mismatch_ledger["verdict"] == "fail"
    assert "month mismatch" in mismatch_ledger["checkpointError"]

    # 3. Missing checkpoint when --resume is passed on an empty --out-dir.
    empty_out = tmp_path / "empty_out"
    empty_out.mkdir(parents=True, exist_ok=True)
    rc_missing = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(empty_out),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(inputs_path),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-missing-cp",
            "--resume",
        ]
    )
    assert rc_missing == 1
    missing_ledger = json.loads((empty_out / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert missing_ledger["verdict"] == "fail"
    assert "checkpoint.json not found" in missing_ledger["checkpointError"]
    assert not (empty_out / "checkpoint.json").exists()


def test_git_snapshot_verification_and_non_git_sha_requirement(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    out_dir = tmp_path / "out_no_sha"
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")
    inputs_path = tmp_path / "quiet_inputs.json"
    inputs_path.write_text(json.dumps(_complete_inputs()), encoding="utf-8")

    # Non-git directory without --source-sha must fail closed.
    rc_no_sha = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_dir),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(inputs_path),
            "--now",
            "2026-11-01T00:05:00Z",
        ]
    )
    assert rc_no_sha == 1
    no_sha_ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert no_sha_ledger["sourceSnapshot"]["snapshotVerified"] is False
    assert no_sha_ledger["verdict"] == "fail"

    # Real git repository checks HEAD match and clean registry/ and docs/.
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "add", "."], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, capture_output=True)
    head_sha = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()

    # Mismatched --source-sha fails closed.
    out_bad_sha = tmp_path / "out_bad_sha"
    rc_bad_sha = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_bad_sha),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(inputs_path),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "deadbeefdeadbeef",
        ]
    )
    assert rc_bad_sha == 1
    bad_sha_ledger = json.loads((out_bad_sha / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert bad_sha_ledger["sourceSnapshot"]["isGitRepo"] is True
    assert bad_sha_ledger["sourceSnapshot"]["snapshotVerified"] is False
    assert bad_sha_ledger["verdict"] == "fail"

    # Prefix SHA match on clean git repo passes.
    out_good_sha = tmp_path / "out_good_sha"
    rc_good_sha = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_good_sha),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(inputs_path),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            head_sha[:10],
        ]
    )
    assert rc_good_sha == 0
    good_ledger = json.loads((out_good_sha / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert good_ledger["sourceSnapshot"]["snapshotVerified"] is True
    assert good_ledger["sourceSnapshot"]["sourceSha"] == head_sha
    assert good_ledger["verdict"] == "pass"


def test_missing_meta_sweep_or_preview_fails_closed(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")

    # 1. Incomplete metaSweep (< 13 dimensions).
    bad_sweep_inputs = tmp_path / "bad_sweep.json"
    bad_sweep_inputs.write_text(
        json.dumps(_complete_inputs(metaSweep={"dimensionsRun": 12, "receipt": "partial"})),
        encoding="utf-8",
    )
    out_sweep = tmp_path / "out_sweep"
    rc_sweep = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_sweep),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(bad_sweep_inputs),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-bad-sweep",
        ]
    )
    assert rc_sweep == 1
    sweep_ledger = json.loads((out_sweep / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert sweep_ledger["verdict"] == "fail"
    assert sweep_ledger["auditCoverage"]["metaSweepComplete"] is False
    assert sweep_ledger["auditCoverage"]["complete"] is False

    # 2. Missing mobile capture in publicSurfaceVerification.
    bad_preview_inputs = tmp_path / "bad_preview.json"
    bad_preview_inputs.write_text(
        json.dumps(
            _complete_inputs(
                publicSurfaceVerification={
                    "desktopCaptured": True,
                    "mobileCaptured": False,
                    "receipt": "desktop-only",
                }
            )
        ),
        encoding="utf-8",
    )
    out_preview = tmp_path / "out_preview"
    rc_preview = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_preview),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(bad_preview_inputs),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-bad-preview",
        ]
    )
    assert rc_preview == 1
    preview_ledger = json.loads((out_preview / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert preview_ledger["verdict"] == "fail"
    assert preview_ledger["auditCoverage"]["publicSurfaceVerified"] is False
    assert preview_ledger["auditCoverage"]["complete"] is False


def test_malformed_evidence_and_unreadable_frontmatter_fail_closed(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    bad_named = repo / "registry" / "named" / "alice" / "code-reviewer.md"
    bad_named.write_text("not frontmatter at all\n", encoding="utf-8")

    bad_tree_skill = repo / "registry" / "named" / "bob" / "test-runner.md"
    txt = bad_tree_skill.read_text(encoding="utf-8")
    txt = txt.replace(
        "https://github.com/bob/test-runner/blob/main/fixture.skill.md",
        "https://github.com/bob/test-runner/tree/main",
    )
    bad_tree_skill.write_text(txt, encoding="utf-8")

    out_dir = tmp_path / "out"
    rc = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_dir),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-bad-evidence",
        ]
    )
    assert rc == 1
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert ledger["verdict"] == "fail"
    assert ledger["coverage"]["coverageComplete"] is False
    assert ledger["coverage"]["namedMissing"] >= 1
    assert len(ledger["coverage"]["missingCoverage"]) >= 1
    assert ledger["coverage"]["malformedEvidenceCount"] >= 1


@pytest.mark.parametrize(
    "mutation",
    ["tm_mismatch", "star_mismatch", "unsorted", "missing_file"],
)
def test_inconsistent_projection_surfaces_fail_closed(tmp_path: Path, mutation: str) -> None:
    repo = _copy_fixture_repo(tmp_path)
    lb_path = repo / "docs" / "api" / "v1" / "leaderboard.json"
    lb = json.loads(lb_path.read_text(encoding="utf-8"))

    if mutation == "tm_mismatch":
        lb["rows"][0]["trustMagnitude"] = 200.0
        lb_path.write_text(json.dumps(lb), encoding="utf-8")
    elif mutation == "star_mismatch":
        lb["rows"][0]["level"] = "6★"
        lb["rows"][0]["storedStars"] = "6★"
        lb_path.write_text(json.dumps(lb), encoding="utf-8")
    elif mutation == "unsorted":
        lb["rows"] = list(reversed(lb["rows"]))
        lb_path.write_text(json.dumps(lb), encoding="utf-8")
    elif mutation == "missing_file":
        (repo / "docs" / "graph" / "named" / "index.json").unlink()

    cov = build_coverage_manifest(repo, dispositions=_complete_dispositions())
    parity = check_source_projection_parity(repo, cov, parse_utc_timestamp("2026-11-01T00:05:00Z"))
    assert parity["passed"] is False
    assert len(parity["mismatches"]) >= 1

    out_dir = tmp_path / "out"
    rc = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_dir),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-bad-parity",
        ]
    )
    assert rc == 1


def test_ungraded_skill_effective_vs_stored_stars_parity(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    ld_path = repo / "docs" / "graph" / "ledger" / "data.json"
    lb_path = repo / "docs" / "api" / "v1" / "leaderboard.json"

    ledger = json.loads(ld_path.read_text(encoding="utf-8"))
    for row in ledger["rows"]:
        if row["skillId"] == "alice/code-reviewer":
            row["grade"] = "ungraded"
            row["currentStars"] = "1★"
            row["storedStars"] = "2★"
    ledger["summary"]["C"] -= 1
    ledger["summary"]["ungraded"] += 1
    ld_path.write_text(json.dumps(ledger), encoding="utf-8")

    lb = json.loads(lb_path.read_text(encoding="utf-8"))
    for row in lb["rows"]:
        if row["id"] == "alice/code-reviewer":
            row["grade"] = "ungraded"
            row["level"] = "1★"
            row["storedStars"] = "2★"
    lb["distribution"]["C"] -= 1
    lb["distribution"]["ungraded"] += 1
    lb_path.write_text(json.dumps(lb), encoding="utf-8")

    cov = build_coverage_manifest(repo, dispositions=_complete_dispositions())
    run_utc = parse_utc_timestamp("2026-11-01T00:05:00Z")
    parity = check_source_projection_parity(repo, cov, run_utc)
    assert parity["passed"] is True, parity["mismatches"]
    assert parity["mismatches"] == []

    # Altering leaderboard.storedStars must fail parity.
    bad_stored = copy.deepcopy(lb)
    for row in bad_stored["rows"]:
        if row["id"] == "alice/code-reviewer":
            row["storedStars"] = "1★"
    lb_path.write_text(json.dumps(bad_stored), encoding="utf-8")
    parity_bad_stored = check_source_projection_parity(repo, cov, run_utc)
    assert parity_bad_stored["passed"] is False
    kinds_stored = {m["kind"] for m in parity_bad_stored["mismatches"]}
    assert "stars-mismatch" in kinds_stored
    assert "canonical-level-mismatch" in kinds_stored

    # Altering leaderboard.level while keeping storedStars intact must also fail parity.
    bad_level = copy.deepcopy(lb)
    for row in bad_level["rows"]:
        if row["id"] == "alice/code-reviewer":
            row["level"] = "2★"
    lb_path.write_text(json.dumps(bad_level), encoding="utf-8")
    parity_bad_level = check_source_projection_parity(repo, cov, run_utc)
    assert parity_bad_level["passed"] is False
    kinds_level = {m["kind"] for m in parity_bad_level["mismatches"]}
    assert "stars-mismatch" in kinds_level


def test_evidence_type_aliases_and_new_canonical_types(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    skill_path = repo / "registry" / "named" / "alice" / "code-reviewer.md"
    skill_path.write_text(
        """---
id: alice/code-reviewer
name: Alice Code Reviewer
contributor: alice
origin: true
genericSkillRef: code-review
status: named
level: 2★
description: Automated pull request review implementation focusing on regression risk.
links:
  github: https://github.com/alice/code-reviewer/blob/main/fixture.skill.md
evidence:
  - type: repo
    url: https://github.com/alice/code-reviewer
    commits: 140
    contributors: 2
  - type: repo-own
    url: https://github.com/alice/code-reviewer/
    commits: 140
    contributors: 2
  - type: npm-downloads
    url: https://api.npmjs.org/downloads/point/last-week/code-reviewer
    downloads: 1200
  - type: engagement
    url: https://social.example.com/posts/123
    likes: 40
---

## Overview

Alice Code Reviewer fixture skill.
""",
        encoding="utf-8",
    )

    cov = build_coverage_manifest(repo, dispositions=_complete_dispositions())
    assert cov["malformedEvidenceCount"] == 0
    assert cov["errors"] == []
    assert cov["duplicateEvidenceCount"] == 1
    assert cov["duplicateEvidence"][0]["type"] == "repo-own"
    alice_rec = next(r for r in cov["records"] if r["kind"] == "named" and r["id"] == "alice/code-reviewer")
    assert alice_rec["evidenceTypes"] == ["repo-own", "repo-own", "npm-downloads", "engagement"]

    # Missing/None type and unknown types must still fail closed as malformed evidence.
    skill_path.write_text(
        """---
id: alice/code-reviewer
name: Alice Code Reviewer
contributor: alice
origin: true
genericSkillRef: code-review
status: named
level: 2★
description: Automated pull request review implementation focusing on regression risk.
links:
  github: https://github.com/alice/code-reviewer/blob/main/fixture.skill.md
evidence:
  - type: null
    url: https://github.com/alice/code-reviewer
  - type: bogus
    url: https://example.com/bogus
  - type: github-stars
    url: https://github.com/alice/code-reviewer/stargazers
---

## Overview

Alice Code Reviewer fixture skill.
""",
        encoding="utf-8",
    )

    bad_cov = build_coverage_manifest(repo, dispositions=_complete_dispositions())
    assert bad_cov["malformedEvidenceCount"] == 3
    assert len(bad_cov["errors"]) == 3


def test_human_gated_holds_and_no_auto_apply(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")
    inputs_path = tmp_path / "holds_inputs.json"
    inputs_path.write_text(
        json.dumps(
            _complete_inputs(
                intakeQueue=[
                    {
                        "kind": "schema-proposal",
                        "targetId": "meta-schema-update",
                        "url": "https://github.com/gaia-research/gaia-skill-tree/issues/2148",
                        "boundary": "schema-adoption",
                    },
                    {
                        "kind": "rank-correction",
                        "targetId": "bob/test-runner",
                        "url": "https://github.com/bob/test-runner/blob/main/fixture.skill.md",
                    },
                    {
                        "kind": "publish-request",
                        "targetId": "site-prod",
                        "url": "https://github.com/gaia-research/gaia-skill-tree/issues/2194",
                        "boundary": "website-production-publish",
                    },
                ]
            )
        ),
        encoding="utf-8",
    )

    out_dir = tmp_path / "out"
    rc = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_dir),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(inputs_path),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-holds-sha",
        ]
    )
    assert rc == 0
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert ledger["verdict"] == "held"
    holds = ledger["humanGatedHolds"]
    assert len(holds) == 3
    assert {h["boundary"] for h in holds} == {
        "schema-adoption",
        "canonical-rank-mutation",
        "website-production-publish",
    }
    assert all(h["status"] == "held" and h["autoApplied"] is False for h in holds)

    bad_hold = copy.deepcopy(ledger)
    bad_hold["humanGatedHolds"][0]["autoApplied"] = True
    assert any("autoApplied=True" in e for e in validate_closeout_ledger(bad_hold))

    bad_status = copy.deepcopy(ledger)
    bad_status["humanGatedHolds"][0]["status"] = "completed"
    assert any("must have status 'held'" in e for e in validate_closeout_ledger(bad_status))


def test_ledger_validator_rejects_contradictory_and_false_pass_ledgers(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    out_dir = tmp_path / "out"
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")
    inputs_path = tmp_path / "quiet_inputs.json"
    inputs_path.write_text(json.dumps(_complete_inputs()), encoding="utf-8")
    rc = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_dir),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(inputs_path),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-valid-sha",
        ]
    )
    assert rc == 0
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))

    bad_arith = copy.deepcopy(ledger)
    bad_arith["coverage"]["namedReviewed"] -= 1
    assert any("named denominator mismatch" in e for e in validate_closeout_ledger(bad_arith))

    bad_missing = copy.deepcopy(ledger)
    bad_missing["coverage"]["missingCoverage"] = [
        {"kind": "named", "id": "ghost/skill", "path": "x.md", "reason": "missing"}
    ]
    bad_missing["verdict"] = "pass"
    errors = validate_closeout_ledger(bad_missing)
    assert any("missingCoverage" in e for e in errors)

    # Contradictory: verdict="pass" with non-empty humanGatedHolds.
    bad_holds = copy.deepcopy(ledger)
    bad_holds["humanGatedHolds"] = [
        {
            "targetId": "site-prod",
            "boundary": "website-production-publish",
            "status": "held",
            "autoApplied": False,
        }
    ]
    assert any("humanGatedHolds is non-empty" in e for e in validate_closeout_ledger(bad_holds))

    # Contradictory: parity.passed=True with non-empty mismatches.
    bad_parity = copy.deepcopy(ledger)
    bad_parity["parity"]["mismatches"] = [{"surface": "x", "kind": "k", "detail": "d"}]
    assert any("parity.passed cannot be True" in e for e in validate_closeout_ledger(bad_parity))

    # Contradictory: auditCoverage.complete=False with verdict="pass".
    bad_audit = copy.deepcopy(ledger)
    bad_audit["auditCoverage"]["complete"] = False
    assert any("auditCoverage.complete is not True" in e for e in validate_closeout_ledger(bad_audit))

    # Contradictory: snapshotVerified=False with verdict="pass".
    bad_snap = copy.deepcopy(ledger)
    bad_snap["sourceSnapshot"]["snapshotVerified"] = False
    assert any("snapshotVerified is not True" in e for e in validate_closeout_ledger(bad_snap))


def test_skill_mirror_vocabulary_and_sample_report_frontmatter() -> None:
    assert AGENTS_SKILL.is_file()
    assert CLAUDE_SKILL.is_file()
    assert AGENTS_SKILL.read_bytes() == CLAUDE_SKILL.read_bytes()

    ok, msg = validate_skill(AGENTS_SKILL.parent)
    assert ok, msg

    skill_text = AGENTS_SKILL.read_text(encoding="utf-8")
    assert len(skill_text.splitlines()) < 400
    assert "playbookVersion:" not in skill_text

    # Finding 1 & 7 assertions: mandatory 13-dimension sweep + desktop/mobile preview every month,
    # and isolated --publication-rehearsal in the default read-only spine.
    assert "gaia-meta-sweep" in skill_text
    assert "gaia-audit" in skill_text
    assert "gaia-preview" in skill_text
    assert "required every month (including quiet months)" in skill_text
    assert "when `docs/` or report HTML is touched" not in skill_text
    assert "--publication-rehearsal /tmp/gaia-closeout-rehearsal --evaluation-at-utc" in skill_text
    # Ensure mutating --check is NOT a runnable command in the default read-only spine.
    spine_section = skill_text.split("## Load-Bearing Workflow Spine", 1)[1].split("## Governance Ownership", 1)[0]
    assert "build_docs.py --publication-rehearsal" in spine_section
    assert "python3 scripts/build_docs.py --check\n" not in spine_section

    # No model names or banned vocabulary in SKILL.md
    for forbidden in (
        "GPT-",
        "Claude",
        "Gemini",
        "Luna",
        "Sol",
        "Astra",
        "Sonnet",
        "Opus",
        "Haiku",
        "rarity",
        "Basic Skill",
        "Fusion Skill",
        "Transcendent",
        "Hardened",
        "G7",
        "G8",
    ):
        assert not re.search(rf"\b{re.escape(forbidden)}\b", skill_text), f"Forbidden term {forbidden!r}"

    # Verify no SKILL.md exists anywhere inside tests/fixtures/monthly_closeout/
    assert list((REPO_ROOT / "tests" / "fixtures" / "monthly_closeout").rglob("SKILL.md")) == []

    # Verify sample report frontmatter parses with scripts/add_post.py if generated
    sample_report_md = SAMPLE_REPORT_DIR / "closeout-report.md"
    if sample_report_md.is_file():
        report_text = sample_report_md.read_text(encoding="utf-8")
        fm, body = parse_post_frontmatter(report_text)
        assert fm.get("title")
        assert "NON-PRODUCTION FIXTURE SAMPLE" in str(fm["title"])
        assert fm.get("author") == "Gaia Research"
        assert fm.get("summary")
        assert fm.get("label")
        assert fm.get("date")
        assert "## Audit & Public-Surface Coverage" in body
        assert "## Commands, SHAs & Known Limits" in body
        assert "validate-ledger" in body
        assert "#1353" in body
        assert "/Users/" not in report_text
        assert "--baseline tests/fixtures/monthly_closeout/sample_2026_10_routine/baseline.json" in body
        assert "--inputs tests/fixtures/monthly_closeout/sample_2026_10_routine/inputs.json" in body
        assert "/Users/" not in (SAMPLE_REPORT_DIR / "closeout-ledger.json").read_text(encoding="utf-8")
    else:
        cov = build_coverage_manifest(SAMPLE_FIXTURE, dispositions=_complete_dispositions())
        parity = check_source_projection_parity(
            SAMPLE_FIXTURE, cov, parse_utc_timestamp("2026-11-01T00:05:00Z")
        )
        rec = reconcile_monthly_changes(cov, baseline=_quiet_baseline(SAMPLE_FIXTURE))
        sample_ledger = {
            "schemaVersion": "monthly-closeout-v1",
            "month": "2026-10",
            "mode": "read-only",
            "cutoff": {
                "month": "2026-10",
                "tz": "UTC",
                "windowStartUtc": "2026-10-01T00:00:00Z",
                "monthEndUtc": "2026-10-31T23:59:59Z",
                "cutoffUtc": "2026-10-31T23:59:59Z",
                "runAtUtc": "2026-11-01T00:05:00Z",
                "cutoffStatus": "final",
            },
            "sourceSnapshot": {
                "sourceSha": "fixture-test",
                "fixtureSnapshot": True,
                "snapshotVerified": True,
                "inventoryDigest": cov["inventoryDigest"],
            },
            "auditCoverage": {
                "metaSweepComplete": True,
                "dimensionsRun": 13,
                "publicSurfaceVerified": True,
                "desktopCaptured": True,
                "mobileCaptured": True,
                "complete": True,
                "missing": [],
            },
            "coverage": cov,
            "parity": parity,
            "reconciliation": rec,
            "humanGatedHolds": [],
            "verdict": "pass",
        }
        fm, body = parse_post_frontmatter(render_markdown_report(sample_ledger))
        assert fm.get("title") and fm.get("author") == "Gaia Research"
        assert "## Audit & Public-Surface Coverage" in body

    assert sys.version_info >= (3, 11)
