"""Tests for the Gaia monthly closeout package, skill, and sample fixtures."""

from __future__ import annotations

import copy
import json
import os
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
from scripts.monthly_closeout.cli import (
    _evaluate_audit_coverage,
    main as closeout_main,
)
from scripts.monthly_closeout.schema import (
    ACTIVITY_CATEGORIES,
    compute_snapshot_digest,
    parse_utc_timestamp,
)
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
            "captureKind": "live-browser",
            "receipt": "test-preview-desktop-mobile",
        },
        "upstreamUpdates": [],
        "challengerLeads": [],
        "metaFindings": [],
        "intakeQueue": [],
        "issuesAndPrs": [],
        "stewardReceipts": [],
        "activitySources": {
            category: {
                "checked": True,
                "checkedAtUtc": "2026-10-01T00:05:00Z",
                "receipt": f"test-activity-{category}",
            }
            for category in ACTIVITY_CATEGORIES
        },
    }
    payload.update(extra)
    return payload


def _quiet_baseline(repo: Path) -> dict[str, object]:
    cov = build_coverage_manifest(repo, dispositions=_complete_dispositions())
    snap = reconcile_monthly_changes(cov)["currentSnapshot"]
    return {
        "month": "2026-09",
        "asOfUtc": "2026-10-01T00:00:00Z",
        "sourceSha": "fixture-baseline-2026-09",
        "snapshotDigest": compute_snapshot_digest(snap),
        **snap,
    }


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
            "--fixture",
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
            "--fixture",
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
            "--fixture",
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
            "--fixture",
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
            "--fixture",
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
            "--fixture",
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
        inputs=_complete_inputs(
            intakeQueue=[
                {
                    "kind": "rank-correction",
                    "targetId": "alice/code-reviewer",
                    "url": "https://github.com/alice/code-reviewer/blob/main/fixture.skill.md",
                    "approvedBy": "mbtiongson1",
                    "approvalRef": "PR#2500",
                }
            ]
        ),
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
            "--fixture",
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
            "--fixture",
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
    assert cutoff["monthEndUtc"] == "2026-11-01T00:00:00Z"
    assert cutoff["cutoffUtc"] == "2026-11-01T00:00:00Z"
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
            "--fixture",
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
            "--fixture",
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
                "runs": [
                    {
                        "runAtUtc": "2026-09-30T23:55:00Z",
                        "cutoffUtc": "2026-09-30T23:59:59Z",
                        "cutoffStatus": "provisional",
                    }
                ],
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
            "--fixture",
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
            "--fixture",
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
        ]
    )
    assert rc_no_sha == 1
    no_sha_ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert no_sha_ledger["sourceSnapshot"]["snapshotVerified"] is False
    assert no_sha_ledger["verdict"] == "fail"

    # Real git repository checks HEAD match and clean registry/ and docs/.
    git_env = {
        **os.environ,
        "GIT_AUTHOR_DATE": "2026-10-31T23:00:00Z",
        "GIT_COMMITTER_DATE": "2026-10-31T23:00:00Z",
    }
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "add", "."], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=repo, env=git_env, check=True, capture_output=True)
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
            "--fixture",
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
                    "captureKind": "fixture-simulated",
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
            "--fixture",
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
            "--fixture",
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
            "--fixture",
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
            "--fixture",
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
            "--fixture",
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

    # Finding 6: evidence-producing steps precede ledger generation and validation in the spine.
    pos_meta_sweep = spine_section.index("gaia-meta-sweep")
    pos_rehearsal = spine_section.index("--publication-rehearsal")
    pos_preview = spine_section.index("gaia-preview")
    pos_run = spine_section.index("scripts.monthly_closeout run")
    pos_validate = spine_section.index("validate-ledger")
    assert pos_meta_sweep < pos_run
    assert pos_rehearsal < pos_run
    assert pos_preview < pos_run
    assert pos_run < pos_validate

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
        "rar" + "ity",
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
        # Finding 7: honest fixture-simulated preview disclosure and Generator Code SHA.
        assert "Preview Mode: fixture-simulated (static JSON parity verified; no live browser capture)" in body
        assert "Fixture Snapshot Identifier: `fixture-sample-2026-10`" in body
        assert "Generator Code SHA:" in body
        assert "Inventory Digest:" in body
        sample_ledger_data = json.loads((SAMPLE_REPORT_DIR / "closeout-ledger.json").read_text(encoding="utf-8"))
        assert sample_ledger_data["sourceSnapshot"].get("generatorRepoSha")
        assert sample_ledger_data["auditCoverage"].get("captureKind") == "fixture-simulated"
        assert validate_closeout_ledger(sample_ledger_data) == []
    else:
        cov = build_coverage_manifest(SAMPLE_FIXTURE, dispositions=_complete_dispositions())
        parity = check_source_projection_parity(
            SAMPLE_FIXTURE, cov, parse_utc_timestamp("2026-11-01T00:05:00Z")
        )
        rec = reconcile_monthly_changes(
            cov, baseline=_quiet_baseline(SAMPLE_FIXTURE), inputs=_complete_inputs()
        )
        sample_ledger = {
            "schemaVersion": "monthly-closeout-v1",
            "month": "2026-10",
            "mode": "read-only",
            "cutoff": {
                "month": "2026-10",
                "tz": "UTC",
                "windowStartUtc": "2026-10-01T00:00:00Z",
                "monthEndUtc": "2026-11-01T00:00:00Z",
                "cutoffUtc": "2026-11-01T00:00:00Z",
                "runAtUtc": "2026-11-01T00:05:00Z",
                "actualWallClockUtc": "2026-11-01T00:05:00Z",
                "clockOverrideApplied": True,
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


def test_probe1_material_findings_require_traceable_independent_verifications(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")

    # 1a. metaFindings non-empty with empty independentVerifications fails closed.
    inputs_path = tmp_path / "unverified_mf.json"
    inputs_path.write_text(
        json.dumps(
            _complete_inputs(
                metaFindings=[
                    {
                        "targetId": "alice/code-reviewer",
                        "url": "https://github.com/alice/code-reviewer/blob/main/fixture.skill.md",
                        "notes": "Material finding without independent verification.",
                    }
                ],
                metaSweep={
                    "dimensionsRun": 13,
                    "receipt": "sweep-receipt",
                    "independentVerifications": [],
                },
            )
        ),
        encoding="utf-8",
    )
    out_dir = tmp_path / "out_unverified_mf"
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
            "fixture-unverified-mf",
            "--fixture",
        ]
    )
    assert rc == 1
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert ledger["verdict"] == "fail"
    assert ledger["auditCoverage"]["metaSweepComplete"] is False
    assert ledger["auditCoverage"]["complete"] is False
    assert any(
        "unverified material finding: meta-finding:alice/code-reviewer:" in m
        for m in ledger["auditCoverage"]["missing"]
    )

    # 1b. material=True in intakeQueue with malformed independentVerifications fails closed.
    inputs_mat_path = tmp_path / "unverified_material_intake.json"
    inputs_mat_path.write_text(
        json.dumps(
            _complete_inputs(
                intakeQueue=[
                    {
                        "targetId": "bob/test-runner",
                        "url": "https://github.com/bob/test-runner/blob/main/fixture.skill.md",
                        "material": True,
                    }
                ],
                metaSweep={
                    "dimensionsRun": 13,
                    "receipt": "sweep-receipt",
                    "independentVerifications": [
                        {"targetId": "bob/test-runner", "outcome": "verified", "receipt": ""}
                    ],
                },
            )
        ),
        encoding="utf-8",
    )
    out_mat = tmp_path / "out_unverified_mat"
    rc_mat = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_mat),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(inputs_mat_path),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-unverified-mat",
            "--fixture",
        ]
    )
    assert rc_mat == 1
    mat_ledger = json.loads((out_mat / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert mat_ledger["verdict"] == "fail"
    assert mat_ledger["auditCoverage"]["complete"] is False

    # 1c. Tampered passing ledger with unverified meta-finding is rejected by validate_closeout_ledger.
    valid_dir = tmp_path / "out_valid_mf"
    valid_inputs_path = tmp_path / "valid_mf.json"
    valid_inputs_path.write_text(
        json.dumps(
            _complete_inputs(
                metaFindings=[
                    {
                        "findingId": "mf-alice-verified-1",
                        "targetId": "alice/code-reviewer",
                        "url": "https://github.com/alice/code-reviewer/blob/main/fixture.skill.md",
                        "notes": "Verified material finding.",
                    }
                ],
                metaSweep={
                    "dimensionsRun": 13,
                    "receipt": "sweep-receipt",
                    "independentVerifications": [
                        {
                            "findingId": "mf-alice-verified-1",
                            "targetId": "alice/code-reviewer",
                            "outcome": "verified",
                            "receipt": "audit-receipt-1",
                        }
                    ],
                },
            )
        ),
        encoding="utf-8",
    )
    assert (
        closeout_main(
            [
                "run",
                "--month",
                "2026-10",
                "--repo-root",
                str(repo),
                "--out-dir",
                str(valid_dir),
                "--baseline",
                str(baseline_path),
                "--inputs",
                str(valid_inputs_path),
                "--now",
                "2026-11-01T00:05:00Z",
                "--source-sha",
                "fixture-valid-mf",
                "--fixture",
            ]
        )
        == 0
    )
    tampered = json.loads((valid_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    tampered["auditCoverage"]["metaSweep"]["independentVerifications"] = []
    assert any("unverified material finding" in e for e in validate_closeout_ledger(tampered))


def test_probe2_disposition_proof_preserved_and_validated(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    out_dir = tmp_path / "out"
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")
    inputs_path = tmp_path / "quiet_inputs.json"
    inputs_path.write_text(json.dumps(_complete_inputs()), encoding="utf-8")

    assert (
        closeout_main(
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
                "fixture-proof-sha",
                "--fixture",
            ]
        )
        == 0
    )
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert all(
        isinstance(rec.get("dispositionProof"), str) and rec["dispositionProof"].strip()
        for rec in ledger["coverage"]["records"]
    )

    tampered = copy.deepcopy(ledger)
    tampered["coverage"]["records"][0]["dispositionProof"] = ""
    errors = validate_closeout_ledger(tampered)
    assert any("dispositionProof" in e for e in errors)


@pytest.mark.parametrize(
    "bad_inputs",
    [
        {"issuesAndPrs": None},
        {"metaSweep": None},
        {"upstreamUpdates": [{}]},
        {"metaFindings": [{"targetId": "alice/code-reviewer"}]},
        {"unknownCategory": []},
    ],
)
def test_probe3_null_empty_unknown_reconciliation_inputs_fail_closed(
    tmp_path: Path, bad_inputs: dict[str, object]
) -> None:
    repo = _copy_fixture_repo(tmp_path)
    out_dir = tmp_path / "out"
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")
    inputs_payload = _complete_inputs(**bad_inputs)
    inputs_path = tmp_path / "bad_inputs.json"
    inputs_path.write_text(json.dumps(inputs_payload), encoding="utf-8")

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
            "fixture-bad-reconcile",
            "--fixture",
        ]
    )
    assert rc == 1
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert ledger["verdict"] == "fail"
    assert ledger["reconciliation"]["reconciliationComplete"] is False
    assert ledger["reconciliation"]["monthProfile"] != "quiet-no-change"
    assert ledger["reconciliation"]["reconciliationErrors"]


def test_probe4_contradictory_verdicts_and_deep_ledger_validation(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    out_dir = tmp_path / "out"
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")
    inputs_path = tmp_path / "quiet_inputs.json"
    inputs_path.write_text(json.dumps(_complete_inputs()), encoding="utf-8")

    assert (
        closeout_main(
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
                "fixture-deep-val",
                "--fixture",
            ]
        )
        == 0
    )
    base_ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))

    # 1. pass-provisional on final cutoff refused.
    bad_prov = copy.deepcopy(base_ledger)
    bad_prov["verdict"] = "pass-provisional"
    assert any("pass-provisional" in e for e in validate_closeout_ledger(bad_prov))

    # 2. held with empty holds refused.
    bad_held = copy.deepcopy(base_ledger)
    bad_held["verdict"] = "held"
    assert any("humanGatedHolds" in e for e in validate_closeout_ledger(bad_held))

    # 3. empty metaSweep / publicSurfaceVerification with verdict="pass" refused.
    bad_ms = copy.deepcopy(base_ledger)
    bad_ms["auditCoverage"]["metaSweep"] = {}
    assert any("metaSweep" in e for e in validate_closeout_ledger(bad_ms))

    bad_ps = copy.deepcopy(base_ledger)
    bad_ps["auditCoverage"]["publicSurfaceVerification"] = {}
    assert any("publicSurfaceVerification" in e for e in validate_closeout_ledger(bad_ps))

    # 4. sourceSnapshot={"snapshotVerified": true} (no sourceSha) refused.
    bad_snap = copy.deepcopy(base_ledger)
    bad_snap["sourceSnapshot"] = {"snapshotVerified": True}
    assert any("sourceSha" in e for e in validate_closeout_ledger(bad_snap))

    # 5. parity passed=False with empty mismatches or empty checkedSurfaces refused.
    bad_parity = copy.deepcopy(base_ledger)
    bad_parity["parity"] = {"passed": False, "mismatches": [], "checkedSurfaces": []}
    parity_errs = validate_closeout_ledger(bad_parity)
    assert any("checkedSurfaces" in e for e in parity_errs)
    assert any("empty mismatches" in e for e in parity_errs)

    # 6. reconciledFromProvisional=True without provisional priorRuns refused.
    bad_rec_prov = copy.deepcopy(base_ledger)
    bad_rec_prov["cutoff"]["reconciledFromProvisional"] = True
    bad_rec_prov["priorRuns"] = []
    assert any("reconciledFromProvisional" in e for e in validate_closeout_ledger(bad_rec_prov))


def test_probe5_checkpoint_schema_chronology_and_baseline_digest_mismatch(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")
    inputs_path = tmp_path / "quiet_inputs.json"
    inputs_path.write_text(json.dumps(_complete_inputs()), encoding="utf-8")

    # Seed valid provisional checkpoint first.
    out_dir = tmp_path / "out"
    assert (
        closeout_main(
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
                "fixture-cp-prov",
                "--fixture",
            ]
        )
        == 0
    )
    cp_path = out_dir / "checkpoint.json"
    valid_cp = json.loads(cp_path.read_text(encoding="utf-8"))

    # 1. Missing sourceSha / inventoryDigest / verdict / latestRun or non-chronological runAtUtc fails --resume.
    mutations: list[tuple[str, dict[str, object]]] = []

    no_sha = copy.deepcopy(valid_cp)
    del no_sha["runs"][0]["sourceSha"]
    no_sha["latestRun"] = copy.deepcopy(no_sha["runs"][-1])
    mutations.append(("sourceSha", no_sha))

    no_digest = copy.deepcopy(valid_cp)
    no_digest["runs"][0]["inventoryDigest"] = ""
    no_digest["latestRun"] = copy.deepcopy(no_digest["runs"][-1])
    mutations.append(("inventoryDigest", no_digest))

    bad_verdict = copy.deepcopy(valid_cp)
    bad_verdict["runs"][0]["verdict"] = "bogus"
    bad_verdict["latestRun"] = copy.deepcopy(bad_verdict["runs"][-1])
    mutations.append(("verdict", bad_verdict))

    bad_latest = copy.deepcopy(valid_cp)
    bad_latest["latestRun"] = {"month": "2026-10"}
    mutations.append(("latestRun", bad_latest))

    non_chrono = copy.deepcopy(valid_cp)
    second = copy.deepcopy(non_chrono["runs"][0])
    second["runAtUtc"] = "2026-10-31T23:00:00Z"
    non_chrono["runs"].append(second)
    non_chrono["latestRun"] = copy.deepcopy(second)
    mutations.append(("chronological", non_chrono))

    for expected_substr, cp_payload in mutations:
        cp_path.write_text(json.dumps(cp_payload), encoding="utf-8")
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
                "fixture-cp-fail",
                "--fixture",
                "--resume",
            ]
        )
        assert rc == 1
        fail_ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
        assert fail_ledger["verdict"] == "fail"
        assert expected_substr in fail_ledger["checkpointError"]

    # 2. Same-month baseline digest mismatch fails --resume closed.
    cp_path.write_text(json.dumps(valid_cp), encoding="utf-8")
    same_month_baseline = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    # Restore valid provisional ledger shape with a contradicting inventoryDigest.
    same_month_baseline["month"] = "2026-10"
    same_month_baseline["coverage"] = {
        "inventoryDigest": "0" * 64,
        "records": [
            {"kind": "generic", "id": gid, **gdata}
            for gid, gdata in _quiet_baseline(repo)["generics"].items()  # type: ignore[union-attr]
        ]
        + [
            {"kind": "named", "id": nid, **ndata}
            for nid, ndata in _quiet_baseline(repo)["namedSkills"].items()  # type: ignore[union-attr]
        ],
    }
    bad_base_path = tmp_path / "mismatch_baseline.json"
    bad_base_path.write_text(json.dumps(same_month_baseline), encoding="utf-8")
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
            str(bad_base_path),
            "--inputs",
            str(inputs_path),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-base-mismatch",
            "--fixture",
            "--resume",
        ]
    )
    assert rc_mismatch == 1
    mismatch_ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert mismatch_ledger["verdict"] == "fail"
    assert "baseline digest contradicts prior checkpoint run for same month" in mismatch_ledger["checkpointError"]


def test_terra_probe1_no_silent_drop_of_urlless_hold_or_conflicting_duplicate(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")

    # 1a. Two URL-less issuesAndPrs items with same targetId where second has a human-gated boundary.
    inputs_path = tmp_path / "urlless_hold.json"
    inputs_path.write_text(
        json.dumps(
            _complete_inputs(
                issuesAndPrs=[
                    {
                        "targetId": "release-2026-10",
                        "notes": "Initial observation note.",
                    },
                    {
                        "targetId": "release-2026-10",
                        "boundary": "website-production-publish",
                        "notes": "Requires founder publish approval.",
                    },
                ]
            )
        ),
        encoding="utf-8",
    )
    out_dir = tmp_path / "out_urlless"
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
            "fixture-probe1-hold",
            "--fixture",
        ]
    )
    assert rc == 0
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert ledger["verdict"] == "held"
    assert ledger["reconciliation"]["duplicateInputCount"] == 0
    assert len(ledger["reconciliation"]["reconciledItems"]) == 2
    assert len(ledger["humanGatedHolds"]) == 1
    assert ledger["humanGatedHolds"][0]["boundary"] == "website-production-publish"
    assert ledger["humanGatedHolds"][0]["status"] == "held"

    # 1b. Conflicting duplicate with same URL and differing verified/disposition fails closed.
    cov = build_coverage_manifest(repo, dispositions=_complete_dispositions())
    conflict_rec = reconcile_monthly_changes(
        cov,
        baseline=_quiet_baseline(repo),
        inputs=_complete_inputs(
            challengerLeads=[
                {
                    "targetId": "bob/test-runner",
                    "url": "https://github.com/challenger/alt-runner/blob/main/fixture.skill.md",
                    "verified": False,
                    "notes": "First lead.",
                },
                {
                    "targetId": "bob/test-runner",
                    "url": "https://github.com/challenger/alt-runner/blob/main/fixture.skill.md/",
                    "verified": True,
                    "notes": "Conflicting lead.",
                },
            ]
        ),
    )
    assert conflict_rec["reconciliationComplete"] is False
    assert any("conflicting duplicate input" in e for e in conflict_rec["reconciliationErrors"])


def test_terra_probe2_per_finding_independent_verification_binding(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")

    two_findings = [
        {
            "findingId": "mf-alice-1",
            "targetId": "alice/code-reviewer",
            "url": "https://github.com/alice/code-reviewer/blob/main/fixture.skill.md",
            "notes": "First distinct finding on alice.",
        },
        {
            "findingId": "mf-alice-2",
            "targetId": "alice/code-reviewer",
            "url": "https://github.com/alice/code-reviewer/blob/main/fixture.skill.md",
            "notes": "Second distinct finding on alice.",
        },
    ]

    # Only one verification receipt -> fails closed even though targetId matches.
    one_receipt_path = tmp_path / "one_receipt.json"
    one_receipt_path.write_text(
        json.dumps(
            _complete_inputs(
                metaFindings=two_findings,
                metaSweep={
                    "dimensionsRun": 13,
                    "receipt": "sweep-receipt",
                    "independentVerifications": [
                        {
                            "findingId": "mf-alice-1",
                            "targetId": "alice/code-reviewer",
                            "outcome": "verified",
                            "receipt": "receipt-1",
                        }
                    ],
                },
            )
        ),
        encoding="utf-8",
    )
    out_one = tmp_path / "out_one_receipt"
    rc_one = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_one),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(one_receipt_path),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-probe2-one",
            "--fixture",
        ]
    )
    assert rc_one == 1
    one_ledger = json.loads((out_one / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert one_ledger["verdict"] == "fail"
    assert one_ledger["auditCoverage"]["complete"] is False
    assert "unverified material finding: mf-alice-2" in one_ledger["auditCoverage"]["missing"]

    # Reusing the same receipt across two findings -> fails closed.
    reused_path = tmp_path / "reused_receipt.json"
    reused_path.write_text(
        json.dumps(
            _complete_inputs(
                metaFindings=two_findings,
                metaSweep={
                    "dimensionsRun": 13,
                    "receipt": "sweep-receipt",
                    "independentVerifications": [
                        {
                            "findingId": "mf-alice-1",
                            "targetId": "alice/code-reviewer",
                            "outcome": "verified",
                            "receipt": "shared-receipt",
                        },
                        {
                            "findingId": "mf-alice-2",
                            "targetId": "alice/code-reviewer",
                            "outcome": "verified",
                            "receipt": "shared-receipt",
                        },
                    ],
                },
            )
        ),
        encoding="utf-8",
    )
    out_reused = tmp_path / "out_reused"
    assert (
        closeout_main(
            [
                "run",
                "--month",
                "2026-10",
                "--repo-root",
                str(repo),
                "--out-dir",
                str(out_reused),
                "--baseline",
                str(baseline_path),
                "--inputs",
                str(reused_path),
                "--now",
                "2026-11-01T00:05:00Z",
                "--source-sha",
                "fixture-probe2-reused",
                "--fixture",
            ]
        )
        == 1
    )

    # Distinct findingIds with distinct receipts -> passes!
    both_path = tmp_path / "both_receipts.json"
    both_path.write_text(
        json.dumps(
            _complete_inputs(
                metaFindings=two_findings,
                metaSweep={
                    "dimensionsRun": 13,
                    "receipt": "sweep-receipt",
                    "independentVerifications": [
                        {
                            "findingId": "mf-alice-1",
                            "targetId": "alice/code-reviewer",
                            "outcome": "verified",
                            "receipt": "receipt-1",
                        },
                        {
                            "findingId": "mf-alice-2",
                            "targetId": "alice/code-reviewer",
                            "outcome": "verified",
                            "receipt": "receipt-2",
                        },
                    ],
                },
            )
        ),
        encoding="utf-8",
    )
    out_both = tmp_path / "out_both"
    rc_both = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_both),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(both_path),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-probe2-both",
            "--fixture",
        ]
    )
    assert rc_both == 0
    both_ledger = json.loads((out_both / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert both_ledger["verdict"] == "pass"
    assert both_ledger["auditCoverage"]["complete"] is True
    finding_ids = {item.get("findingId") for item in both_ledger["reconciliation"]["reconciledItems"]}
    assert {"mf-alice-1", "mf-alice-2"} <= finding_ids


def test_terra_probe3_deep_ledger_validation_closes_all_five_mutations(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    out_dir = tmp_path / "out_held"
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
            "fixture-probe3-held",
            "--fixture",
        ]
    )
    assert rc == 0
    held_ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert held_ledger["verdict"] == "held"
    assert validate_closeout_ledger(held_ledger) == []

    # Mutation 1: duplicate coverage record.
    dup_cov = copy.deepcopy(held_ledger)
    dup_cov["coverage"]["records"].append(copy.deepcopy(dup_cov["coverage"]["records"][0]))
    dup_cov["coverage"]["genericTotal"] += 1
    dup_cov["coverage"]["genericReviewed"] += 1
    assert any("duplicate" in e for e in validate_closeout_ledger(dup_cov))

    # Mutation 2: scalar in reconciledItems and missing reconciledItems.
    scalar_rec = copy.deepcopy(held_ledger)
    scalar_rec["reconciliation"]["reconciledItems"].append("bad-scalar")
    assert any("reconciledItems" in e and "object/dict" in e for e in validate_closeout_ledger(scalar_rec))

    missing_rec = copy.deepcopy(held_ledger)
    del missing_rec["reconciliation"]["reconciledItems"]
    assert any("reconciledItems" in e for e in validate_closeout_ledger(missing_rec))

    # Mutation 3: missing sourceSnapshot.inventoryDigest.
    no_snap_digest = copy.deepcopy(held_ledger)
    del no_snap_digest["sourceSnapshot"]["inventoryDigest"]
    assert any("sourceSnapshot.inventoryDigest" in e for e in validate_closeout_ledger(no_snap_digest))

    # Mutation 4: fake non-Git sourceSha with snapshotVerified=True.
    fake_sha = copy.deepcopy(held_ledger)
    fake_sha["sourceSnapshot"]["isGitRepo"] = False
    fake_sha["sourceSnapshot"]["fixtureSnapshot"] = False
    fake_sha["sourceSnapshot"]["sourceSha"] = "invented-non-git-sha"
    fake_sha["sourceSnapshot"]["snapshotVerified"] = True
    assert any("fixtureSnapshot=True" in e or "fixture-" in e for e in validate_closeout_ledger(fake_sha))

    # Mutation 5: held ledger changed to verdict="fail" when all gates passed.
    false_fail = copy.deepcopy(held_ledger)
    false_fail["verdict"] = "fail"
    assert any("verdict 'fail' refused" in e for e in validate_closeout_ledger(false_fail))


def test_terra_probe4_checkpoint_run_consistency_and_baseline_digest_binding(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_data = _quiet_baseline(repo)
    baseline_path.write_text(json.dumps(baseline_data), encoding="utf-8")
    inputs_path = tmp_path / "quiet_inputs.json"
    inputs_path.write_text(json.dumps(_complete_inputs()), encoding="utf-8")

    out_dir = tmp_path / "out"
    assert (
        closeout_main(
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
                "fixture-probe4-prov",
                "--fixture",
            ]
        )
        == 0
    )
    cp_path = out_dir / "checkpoint.json"
    cp = json.loads(cp_path.read_text(encoding="utf-8"))

    # Checkpoint run with cutoffStatus="final" and verdict="pass-provisional" rejected by --resume.
    bad_cp = copy.deepcopy(cp)
    bad_cp["runs"][0]["cutoffStatus"] = "final"
    bad_cp["runs"][0]["verdict"] = "pass-provisional"
    bad_cp["latestRun"] = copy.deepcopy(bad_cp["runs"][0])
    cp_path.write_text(json.dumps(bad_cp), encoding="utf-8")
    rc_bad_cp = closeout_main(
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
            "fixture-probe4-final",
            "--fixture",
            "--resume",
        ]
    )
    assert rc_bad_cp == 1
    bad_cp_ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert bad_cp_ledger["verdict"] == "fail"
    assert "checkpointError" in bad_cp_ledger

    # Tampered baseline inventoryDigest / snapshotDigest rejected by content binding.
    cov = build_coverage_manifest(repo, dispositions=_complete_dispositions())
    tampered_cov_base = {"records": cov["records"], "inventoryDigest": "f" * 64}
    rec_cov_tamper = reconcile_monthly_changes(cov, baseline=tampered_cov_base)
    assert rec_cov_tamper["reconciliationComplete"] is False
    assert any("inventoryDigest mismatch" in e for e in rec_cov_tamper["reconciliationErrors"])

    tampered_snap_base = copy.deepcopy(baseline_data)
    tampered_snap_base["snapshotDigest"] = "e" * 64
    rec_snap_tamper = reconcile_monthly_changes(cov, baseline=tampered_snap_base)
    assert rec_snap_tamper["reconciliationComplete"] is False
    assert any("snapshotDigest mismatch" in e for e in rec_snap_tamper["reconciliationErrors"])


def test_terra_probe5_fixture_flag_and_non_git_snapshot_rejection(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")
    inputs_path = tmp_path / "quiet_inputs.json"
    inputs_path.write_text(json.dumps(_complete_inputs()), encoding="utf-8")

    # 5a. Non-Git dir with --source-sha invented (with and without --fixture) fails closed.
    for extra_flags in ([], ["--fixture"]):
        out_dir = tmp_path / f"out_invented_{len(extra_flags)}"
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
                "invented",
                *extra_flags,
            ]
        )
        assert rc == 1
        ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
        assert ledger["sourceSnapshot"]["snapshotVerified"] is False
        assert ledger["verdict"] == "fail"

    # 5b. Non-Git dir with --source-sha fixture-test WITHOUT --fixture also fails closed.
    out_no_flag = tmp_path / "out_no_fixture_flag"
    rc_no_flag = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_no_flag),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(inputs_path),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-test",
        ]
    )
    assert rc_no_flag == 1
    no_flag_ledger = json.loads((out_no_flag / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert no_flag_ledger["sourceSnapshot"]["snapshotVerified"] is False
    assert no_flag_ledger["verdict"] == "fail"


def test_terra_probe6_same_url_evidence_and_content_digest_deltas(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    base_snap = _quiet_baseline(repo)

    # 6a. Same-URL / same-count evidence change (stars 320 -> 999) triggers evidence delta.
    alice_path = repo / "registry" / "named" / "alice" / "code-reviewer.md"
    orig_text = alice_path.read_text(encoding="utf-8")
    alice_path.write_text(orig_text.replace("stars: 320", "stars: 999"), encoding="utf-8")

    cov_ev = build_coverage_manifest(repo, dispositions=_complete_dispositions())
    rec_ev = reconcile_monthly_changes(cov_ev, baseline=base_snap, inputs=_complete_inputs())
    assert rec_ev["monthProfile"] == "active-changes"
    assert len(rec_ev["inventoryDelta"]["evidenceDeltas"]) == 1
    assert rec_ev["inventoryDelta"]["evidenceDeltas"][0]["id"] == "alice/code-reviewer"
    assert any(
        c["id"] == "alice/code-reviewer" and "evidence" in c["changedFields"]
        for c in rec_ev["inventoryDelta"]["namedChanged"]
    )

    # 6b. Description/body change without evidence change triggers content delta (never quiet-no-change).
    alice_path.write_text(
        orig_text.replace("Alice Code Reviewer fixture skill.", "Updated fixture body text."),
        encoding="utf-8",
    )
    cov_body = build_coverage_manifest(repo, dispositions=_complete_dispositions())
    rec_body = reconcile_monthly_changes(cov_body, baseline=base_snap, inputs=_complete_inputs())
    assert rec_body["monthProfile"] == "active-changes"
    assert any(
        c["id"] == "alice/code-reviewer" and "content" in c["changedFields"]
        for c in rec_body["inventoryDelta"]["namedChanged"]
    )


def test_terra_probe7_simulated_preview_rejected_on_non_fixture_run(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")

    git_env = {
        **os.environ,
        "GIT_AUTHOR_DATE": "2026-10-31T23:00:00Z",
        "GIT_COMMITTER_DATE": "2026-10-31T23:00:00Z",
    }
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "add", "."], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=repo, env=git_env, check=True, capture_output=True)

    # 7a. captureKind="fixture-simulated" on a real git (non-fixture) run fails closed.
    sim_inputs_path = tmp_path / "sim_inputs.json"
    sim_inputs_path.write_text(
        json.dumps(
            _complete_inputs(
                publicSurfaceVerification={
                    "desktopCaptured": True,
                    "mobileCaptured": True,
                    "captureKind": "fixture-simulated",
                    "receipt": "sim-receipt",
                }
            )
        ),
        encoding="utf-8",
    )
    out_sim = tmp_path / "out_sim_on_git"
    rc_sim = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_sim),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(sim_inputs_path),
        ]
    )
    assert rc_sim == 1
    sim_ledger = json.loads((out_sim / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert sim_ledger["verdict"] == "fail"
    assert sim_ledger["auditCoverage"]["publicSurfaceVerified"] is False
    assert sim_ledger["auditCoverage"]["complete"] is False

    # Forging complete=True with fixture-simulated on non-fixture ledger is rejected by validator.
    forged = copy.deepcopy(sim_ledger)
    forged["auditCoverage"]["publicSurfaceVerified"] = True
    forged["auditCoverage"]["complete"] = True
    forged["auditCoverage"]["missing"] = []
    forged["verdict"] = "pass"
    assert any("captureKind must be 'live-browser'" in e for e in validate_closeout_ledger(forged))

    # 7b. captureKind="live-browser" on the same clean git repo passes!
    live_inputs_path = tmp_path / "live_inputs.json"
    live_inputs_path.write_text(json.dumps(_complete_inputs()), encoding="utf-8")
    out_live = tmp_path / "out_live_on_git"
    rc_live = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_live),
            "--baseline",
            str(baseline_path),
            "--inputs",
            str(live_inputs_path),
        ]
    )
    assert rc_live == 0
    live_ledger = json.loads((out_live / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert live_ledger["verdict"] == "pass"
    assert live_ledger["auditCoverage"]["publicSurfaceVerified"] is True
    assert live_ledger["auditCoverage"]["complete"] is True


def test_terra_recheck_probe1_explicit_finding_id_reuse_conflict_fails_closed(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")

    inputs_path = tmp_path / "reused_fid_inputs.json"
    inputs_path.write_text(
        json.dumps(
            _complete_inputs(
                metaFindings=[
                    {
                        "findingId": "mf-shared-id",
                        "targetId": "alice/code-reviewer",
                        "url": "https://github.com/alice/code-reviewer/blob/main/fixture.skill.md",
                        "notes": "First distinct observation.",
                    },
                    {
                        "findingId": "mf-shared-id",
                        "targetId": "alice/code-reviewer",
                        "url": "https://github.com/alice/code-reviewer/blob/main/fixture.skill.md",
                        "notes": "Conflicting second observation reusing explicit findingId.",
                    },
                ],
                metaSweep={
                    "dimensionsRun": 13,
                    "receipt": "sweep-receipt",
                    "independentVerifications": [
                        {
                            "findingId": "mf-shared-id",
                            "targetId": "alice/code-reviewer",
                            "outcome": "verified",
                            "receipt": "receipt-1",
                        }
                    ],
                },
            )
        ),
        encoding="utf-8",
    )

    out_dir = tmp_path / "out_reused_fid"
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
            "fixture-reused-fid",
            "--fixture",
        ]
    )
    assert rc == 1
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert ledger["verdict"] == "fail"
    assert ledger["reconciliation"]["reconciliationComplete"] is False
    assert ledger["reconciliation"]["duplicateInputCount"] == 0
    assert len(ledger["reconciliation"]["reconciledItems"]) == 2
    assert any(
        "conflicting reuse of explicit findingId 'mf-shared-id'" in e
        for e in ledger["reconciliation"]["reconciliationErrors"]
    )
    assert ledger["auditCoverage"]["complete"] is False


@pytest.mark.parametrize(
    "second_override",
    [
        {"notes": "Different upstream release observation."},
        {"approvedBy": "mbtiongson1", "approvalRef": "PR#2002"},
    ],
)
def test_terra_recheck_probe2_non_material_conflicting_duplicates_fail_closed(
    tmp_path: Path, second_override: dict[str, str]
) -> None:
    repo = _copy_fixture_repo(tmp_path)
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")

    first = {
        "targetId": "bob/test-runner",
        "url": "https://github.com/bob/test-runner/releases/tag/v1.4.0",
        "notes": "Upstream v1.4.0 release observed.",
    }
    second = {
        "targetId": "bob/test-runner",
        "url": "https://github.com/bob/test-runner/releases/tag/v1.4.0/",
        "notes": "Upstream v1.4.0 release observed.",
    }
    if "approvalRef" in second_override:
        first["approvedBy"] = "mbtiongson1"
        first["approvalRef"] = "PR#1001"
    second.update(second_override)

    inputs_path = tmp_path / "conflicting_upstream.json"
    inputs_path.write_text(
        json.dumps(_complete_inputs(upstreamUpdates=[first, second])),
        encoding="utf-8",
    )

    out_dir = tmp_path / "out_conflict_upstream"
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
            "fixture-conflict-upstream",
            "--fixture",
        ]
    )
    assert rc == 1
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert ledger["verdict"] == "fail"
    assert ledger["reconciliation"]["reconciliationComplete"] is False
    assert ledger["reconciliation"]["duplicateInputCount"] == 0
    assert len(ledger["reconciliation"]["reconciledItems"]) == 2
    assert any(
        "conflicting duplicate input" in e
        for e in ledger["reconciliation"]["reconciliationErrors"]
    )


def test_terra_recheck_probe3_contested_challenger_with_gated_boundary_and_strict_hold_invariant(
    tmp_path: Path,
) -> None:
    repo = _copy_fixture_repo(tmp_path)
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")

    inputs_path = tmp_path / "gated_challenger.json"
    inputs_path.write_text(
        json.dumps(
            _complete_inputs(
                challengerLeads=[
                    {
                        "targetId": "bob/test-runner",
                        "url": "https://github.com/challenger/alt-runner/blob/main/fixture.skill.md",
                        "verified": False,
                        "boundary": "canonical-rank-mutation",
                        "notes": "Contested challenger proposing canonical rank mutation.",
                    }
                ]
            )
        ),
        encoding="utf-8",
    )

    out_dir = tmp_path / "out_gated_challenger"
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
            "fixture-gated-challenger",
            "--fixture",
        ]
    )
    assert rc == 0
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert ledger["verdict"] == "held"
    assert len(ledger["reconciliation"]["challengerLeads"]) == 1
    assert ledger["reconciliation"]["challengerLeads"][0]["disposition"] == "contested-no-penalty"
    assert ledger["reconciliation"]["challengerLeads"][0]["canonicalPenaltyApplied"] is False
    assert ledger["reconciliation"]["challengerLeads"][0]["status"] == "held"
    assert len(ledger["reconciliation"]["humanGatedHolds"]) == 1
    assert len(ledger["humanGatedHolds"]) == 1
    assert ledger["humanGatedHolds"][0]["boundary"] == "canonical-rank-mutation"
    assert ledger["humanGatedHolds"][0]["status"] == "held"
    assert validate_closeout_ledger(ledger) == []

    # Mutating held item to status="pending", clearing hold lists, and setting verdict="pass" must fail.
    tampered = copy.deepcopy(ledger)
    tampered["reconciliation"]["reconciledItems"][0]["status"] = "pending"
    tampered["reconciliation"]["humanGatedHolds"] = []
    tampered["humanGatedHolds"] = []
    tampered["verdict"] = "pass"
    errors = validate_closeout_ledger(tampered)
    assert any("must have status 'held'" in e for e in errors)
    assert any("missing from humanGatedHolds" in e for e in errors)


def test_terra_recheck_probe4_effective_cutoff_utc_enforced_on_checkpoint_and_prior_runs(
    tmp_path: Path,
) -> None:
    repo = _copy_fixture_repo(tmp_path)
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")
    inputs_path = tmp_path / "quiet_inputs.json"
    inputs_path.write_text(json.dumps(_complete_inputs()), encoding="utf-8")

    # Seed provisional run where runAtUtc > monthEndUtc (2026-11-01T00:00:00Z) but < cutoffUtc (2026-11-05T00:00:00Z).
    out_dir = tmp_path / "out_late_cutoff"
    rc_prov = closeout_main(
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
            "--cutoff",
            "2026-11-05T00:00:00Z",
            "--source-sha",
            "fixture-late-cutoff-prov",
            "--fixture",
        ]
    )
    assert rc_prov == 0
    cp_path = out_dir / "checkpoint.json"
    cp = json.loads(cp_path.read_text(encoding="utf-8"))
    assert cp["latestRun"]["cutoffUtc"] == "2026-11-05T00:00:00Z"
    assert cp["latestRun"]["cutoffStatus"] == "provisional"

    # Mutate checkpoint run to claim cutoffStatus="final" before effective cutoffUtc -> rejected by --resume.
    tampered_cp = copy.deepcopy(cp)
    tampered_cp["runs"][0]["cutoffStatus"] = "final"
    tampered_cp["runs"][0]["verdict"] = "pass"
    tampered_cp["latestRun"] = copy.deepcopy(tampered_cp["runs"][0])
    cp_path.write_text(json.dumps(tampered_cp), encoding="utf-8")

    rc_resume = closeout_main(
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
            "2026-11-06T00:00:00Z",
            "--cutoff",
            "2026-11-05T00:00:00Z",
            "--source-sha",
            "fixture-late-cutoff-final",
            "--fixture",
            "--resume",
        ]
    )
    assert rc_resume == 1
    resumed_ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert resumed_ledger["verdict"] == "fail"
    assert "cutoffStatus must be 'provisional'" in resumed_ledger["checkpointError"]

    # validate_closeout_ledger also rejects the same premature "final" record in priorRuns.
    bad_prior_ledger = copy.deepcopy(resumed_ledger)
    bad_prior_ledger.pop("checkpointError", None)
    bad_prior_ledger["verdict"] = "pass"
    bad_prior_ledger["priorRuns"] = [copy.deepcopy(tampered_cp["runs"][0])]
    assert any(
        "cutoffStatus must be 'provisional'" in e
        for e in validate_closeout_ledger(bad_prior_ledger)
    )


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("namedReviewed", None),
        ("namedMissing", "bad"),
        ("malformedEvidenceCount", True),
        ("namedTotal", -1),
    ],
)
def test_terra_recheck_probe5_malformed_coverage_counts_never_raise_type_error(
    tmp_path: Path, field: str, bad_value: object
) -> None:
    repo = _copy_fixture_repo(tmp_path)
    out_dir = tmp_path / "out_bad_counts"
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")
    inputs_path = tmp_path / "quiet_inputs.json"
    inputs_path.write_text(json.dumps(_complete_inputs()), encoding="utf-8")

    assert (
        closeout_main(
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
                "fixture-bad-counts",
                "--fixture",
            ]
        )
        == 0
    )
    base_ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    tampered = copy.deepcopy(base_ledger)
    tampered["coverage"][field] = bad_value
    errors = validate_closeout_ledger(tampered)
    assert any(f"coverage.{field}" in e for e in errors)


@pytest.mark.parametrize(
    ("case_name", "expected_substr"),
    [
        ("undated-baseline", "asOfUtc"),
        ("same-month-baseline", "must strictly precede target month"),
        ("missing-digest", "snapshotDigest"),
        ("omitted-activity-category", "missing activity category 'stewardReceipts'"),
        ("missing-activity-sources-receipt", "activitySources.issuesAndPrs.receipt"),
        ("unchecked-activity-sources", "activitySources.upstreamUpdates.checked must be True"),
    ],
)
def test_terra_finding1_baseline_provenance_and_activity_source_gates(
    tmp_path: Path, case_name: str, expected_substr: str
) -> None:
    repo = _copy_fixture_repo(tmp_path)
    baseline = _quiet_baseline(repo)
    inputs = _complete_inputs()

    if case_name == "undated-baseline":
        baseline.pop("asOfUtc", None)
        baseline.pop("month", None)
    elif case_name == "same-month-baseline":
        baseline["month"] = "2026-10"
        baseline["asOfUtc"] = "2026-10-15T00:00:00Z"
    elif case_name == "missing-digest":
        baseline.pop("snapshotDigest", None)
        baseline.pop("inventoryDigest", None)
    elif case_name == "omitted-activity-category":
        inputs.pop("stewardReceipts", None)
    elif case_name == "missing-activity-sources-receipt":
        inputs["activitySources"]["issuesAndPrs"]["receipt"] = ""  # type: ignore[index]
    elif case_name == "unchecked-activity-sources":
        inputs["activitySources"]["upstreamUpdates"]["checked"] = False  # type: ignore[index]

    baseline_path = tmp_path / "baseline.json"
    baseline_path.write_text(json.dumps(baseline), encoding="utf-8")
    inputs_path = tmp_path / "inputs.json"
    inputs_path.write_text(json.dumps(inputs), encoding="utf-8")

    out_dir = tmp_path / f"out_{case_name}"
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
            f"fixture-{case_name}",
            "--fixture",
        ]
    )
    assert rc == 1
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert ledger["verdict"] == "fail"
    assert ledger["reconciliation"]["reconciliationComplete"] is False
    assert ledger["reconciliation"]["monthProfile"] != "quiet-no-change"
    assert any(expected_substr in e for e in ledger["reconciliation"]["reconciliationErrors"])


def test_terra_finding2_non_fixture_clock_and_git_head_timestamp_gates(tmp_path: Path) -> None:
    def _init_git_repo(dest: Path, commit_ts: str) -> str:
        git_env = {
            **os.environ,
            "GIT_AUTHOR_DATE": commit_ts,
            "GIT_COMMITTER_DATE": commit_ts,
        }
        subprocess.run(["git", "init"], cwd=dest, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=dest, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=dest, check=True, capture_output=True)
        subprocess.run(["git", "add", "."], cwd=dest, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=dest, env=git_env, check=True, capture_output=True)
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=dest, check=True, capture_output=True, text=True
        ).stdout.strip()

    # 2a. Pre-cutoff commit succeeds on live UTC clock without --now, and rejects --now without --fixture.
    repo_pre = tmp_path / "repo_pre"
    shutil.copytree(SAMPLE_FIXTURE, repo_pre)
    head_pre = _init_git_repo(repo_pre, "2026-10-31T23:00:00Z")
    baseline_pre = tmp_path / "baseline_pre.json"
    baseline_pre.write_text(json.dumps(_quiet_baseline(repo_pre)), encoding="utf-8")
    inputs_pre = tmp_path / "inputs_pre.json"
    inputs_pre.write_text(json.dumps(_complete_inputs()), encoding="utf-8")

    out_now_rejected = tmp_path / "out_now_rejected"
    rc_now = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo_pre),
            "--out-dir",
            str(out_now_rejected),
            "--baseline",
            str(baseline_pre),
            "--inputs",
            str(inputs_pre),
            "--now",
            "2026-11-01T00:05:00Z",
        ]
    )
    assert rc_now == 1
    now_ledger = json.loads((out_now_rejected / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert now_ledger["verdict"] == "fail"
    assert now_ledger["sourceSnapshot"]["snapshotVerified"] is False
    assert any("--now clock override is only permitted with --fixture" in e for e in now_ledger["sourceSnapshot"]["snapshotErrors"])
    assert now_ledger["cutoff"]["clockOverrideApplied"] is True
    assert parse_utc_timestamp(now_ledger["cutoff"]["actualWallClockUtc"])

    tampered_now = copy.deepcopy(now_ledger)
    tampered_now["sourceSnapshot"]["snapshotVerified"] = True
    tampered_now["sourceSnapshot"]["snapshotErrors"] = []
    tampered_now["verdict"] = "pass"
    assert any("clockOverrideApplied=True" in e for e in validate_closeout_ledger(tampered_now))

    out_live_ok = tmp_path / "out_live_ok"
    rc_live = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo_pre),
            "--out-dir",
            str(out_live_ok),
            "--baseline",
            str(baseline_pre),
            "--inputs",
            str(inputs_pre),
        ]
    )
    assert rc_live == 0
    live_ledger = json.loads((out_live_ok / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert live_ledger["verdict"] == "pass"
    assert live_ledger["cutoff"]["cutoffStatus"] == "final"
    assert live_ledger["cutoff"]["clockOverrideApplied"] is False
    assert live_ledger["cutoff"]["actualWallClockUtc"] == live_ledger["cutoff"]["runAtUtc"]
    assert live_ledger["sourceSnapshot"]["sourceSha"] == head_pre
    assert live_ledger["sourceSnapshot"]["headCommitAtUtc"] == "2026-10-31T23:00:00Z"
    assert live_ledger["sourceSnapshot"]["snapshotVerified"] is True
    assert validate_closeout_ledger(live_ledger) == []

    # 2b. Git HEAD commit timestamp >= cutoffUtc fails closed on final.
    for idx, post_ts in enumerate(("2026-11-01T00:00:00Z", "2026-11-02T12:00:00Z")):
        repo_post = tmp_path / f"repo_post_{idx}"
        shutil.copytree(SAMPLE_FIXTURE, repo_post)
        _init_git_repo(repo_post, post_ts)
        baseline_post = tmp_path / f"baseline_post_{idx}.json"
        baseline_post.write_text(json.dumps(_quiet_baseline(repo_post)), encoding="utf-8")
        inputs_post = tmp_path / f"inputs_post_{idx}.json"
        inputs_post.write_text(json.dumps(_complete_inputs()), encoding="utf-8")
        out_post = tmp_path / f"out_post_{idx}"
        rc_post = closeout_main(
            [
                "run",
                "--month",
                "2026-10",
                "--repo-root",
                str(repo_post),
                "--out-dir",
                str(out_post),
                "--baseline",
                str(baseline_post),
                "--inputs",
                str(inputs_post),
            ]
        )
        assert rc_post == 1
        post_ledger = json.loads((out_post / "closeout-ledger.json").read_text(encoding="utf-8"))
        assert post_ledger["verdict"] == "fail"
        assert post_ledger["sourceSnapshot"]["snapshotVerified"] is False
        assert post_ledger["sourceSnapshot"]["headCommitAtUtc"] == post_ts
        assert any("post-dates cutoffUtc" in e for e in post_ledger["sourceSnapshot"]["snapshotErrors"])

        forged_post = copy.deepcopy(post_ledger)
        forged_post["sourceSnapshot"]["snapshotVerified"] = True
        forged_post["sourceSnapshot"]["snapshotErrors"] = []
        forged_post["verdict"] = "pass"
        assert any("post-dates cutoffUtc" in e for e in validate_closeout_ledger(forged_post))

    # 2c. Production Step 4 commands in SKILL.md omit --now and --fixture.
    skill_text = AGENTS_SKILL.read_text(encoding="utf-8")
    step4_section = skill_text.split("4. **[Run - strict]", 1)[1].split("5. **[Run - strict]", 1)[0]
    step4_blocks = re.findall(r"```bash\n(.*?)```", step4_section, flags=re.DOTALL)
    assert len(step4_blocks) == 2
    for block in step4_blocks:
        assert "scripts.monthly_closeout run" in block
        assert "--now" not in block
        assert "--fixture" not in block


def test_terra_finding3_validator_rejects_fabricated_parity_coverage_provenance_schema(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    out_dir = tmp_path / "out"
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")
    inputs_path = tmp_path / "quiet_inputs.json"
    inputs_path.write_text(json.dumps(_complete_inputs()), encoding="utf-8")
    assert (
        closeout_main(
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
                "fixture-finding3",
                "--fixture",
            ]
        )
        == 0
    )
    base_ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert validate_closeout_ledger(base_ledger) == []

    bad_surfaces = copy.deepcopy(base_ledger)
    bad_surfaces["parity"]["checkedSurfaces"] = ["made-up"]
    assert any("missing required canonical surfaces" in e for e in validate_closeout_ledger(bad_surfaces))

    for count_field in ("evidenceRowTotal", "suiteCount", "contributorCount"):
        bad_cov = copy.deepcopy(base_ledger)
        bad_cov["coverage"][count_field] += 1
        assert any(f"coverage.{count_field}" in e for e in validate_closeout_ledger(bad_cov))

    bad_no_base = copy.deepcopy(base_ledger)
    bad_no_base["reconciliation"]["inventoryDelta"]["baselineProvided"] = False
    assert any("baselineProvided is not True" in e for e in validate_closeout_ledger(bad_no_base))

    bad_no_prov = copy.deepcopy(base_ledger)
    del bad_no_prov["reconciliation"]["baselineProvenance"]
    assert any("baselineProvenance" in e for e in validate_closeout_ledger(bad_no_prov))

    bad_no_act = copy.deepcopy(base_ledger)
    del bad_no_act["reconciliation"]["activitySources"]
    assert any("activitySources" in e for e in validate_closeout_ledger(bad_no_act))

    bad_schema = copy.deepcopy(base_ledger)
    bad_schema["schemaVersion"] = "monthly-closeout-v999"
    assert any("Invalid schemaVersion" in e for e in validate_closeout_ledger(bad_schema))


def test_terra_finding4_exclusive_next_month_utc_boundary_semantics(tmp_path: Path) -> None:
    c_sec = compute_cutoff_window("2026-10", parse_utc_timestamp("2026-10-31T23:59:59Z"))
    assert c_sec["monthEndUtc"] == "2026-11-01T00:00:00Z"
    assert c_sec["cutoffUtc"] == "2026-11-01T00:00:00Z"
    assert c_sec["cutoffStatus"] == "provisional"

    c_subsec = compute_cutoff_window("2026-10", parse_utc_timestamp("2026-10-31T23:59:59.5Z"))
    assert c_subsec["cutoffStatus"] == "provisional"

    c_exact = compute_cutoff_window("2026-10", parse_utc_timestamp("2026-11-01T00:00:00Z"))
    assert c_exact["cutoffStatus"] == "final"

    c_dec = compute_cutoff_window("2026-12", parse_utc_timestamp("2027-01-01T00:00:00Z"))
    assert c_dec["monthEndUtc"] == "2027-01-01T00:00:00Z"
    assert c_dec["cutoffUtc"] == "2027-01-01T00:00:00Z"
    assert c_dec["cutoffStatus"] == "final"

    # CLI run at 2026-10-31T23:59:59Z must remain provisional and reject forged final status.
    repo = _copy_fixture_repo(tmp_path)
    out_dir = tmp_path / "out_boundary"
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")
    inputs_path = tmp_path / "quiet_inputs.json"
    inputs_path.write_text(json.dumps(_complete_inputs()), encoding="utf-8")
    assert (
        closeout_main(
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
                "2026-10-31T23:59:59Z",
                "--source-sha",
                "fixture-boundary",
                "--fixture",
            ]
        )
        == 0
    )
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert ledger["cutoff"]["monthEndUtc"] == "2026-11-01T00:00:00Z"
    assert ledger["cutoff"]["cutoffStatus"] == "provisional"

    forged = copy.deepcopy(ledger)
    forged["cutoff"]["cutoffStatus"] = "final"
    forged["verdict"] = "pass"
    assert any("cutoffStatus cannot be 'final'" in e for e in validate_closeout_ledger(forged))


def test_terra_finding5_optimization_telemetry_recommendations_and_report(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    out_dir = tmp_path / "out_opt"
    inputs_data = json.loads((repo / "inputs.json").read_text(encoding="utf-8"))
    inputs_data["optimizationTelemetry"] = {
        "queueThroughput": 14,
        "tokensObserved": 42000,
    }
    inputs_path = tmp_path / "inputs_opt.json"
    inputs_path.write_text(json.dumps(inputs_data), encoding="utf-8")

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
            str(inputs_path),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-finding5",
            "--fixture",
        ]
    )
    assert rc == 0
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert validate_closeout_ledger(ledger) == []

    opt = ledger["reconciliation"]["optimizationMetrics"]
    tel = opt["pipelineTelemetry"]
    assert tel["queueThroughput"] == 14
    assert tel["tokensObserved"] == 42000
    assert tel["prLatencyHours"] == "not-observed"
    assert tel["agentFanoutCount"] == "not-observed"
    assert tel["durationSeconds"] == "not-observed"
    assert tel["repeatedWorkCount"] >= 1
    assert isinstance(tel["failureHotspots"], list) and tel["failureHotspots"]

    recs = opt["prioritizedRecommendations"]
    auto_recs = [r for r in recs if r["category"] == "safe-automation-refactor"]
    gated_recs = [r for r in recs if r["category"] == "policy-or-schema-gate"]
    assert auto_recs and all(r["humanGated"] is False for r in auto_recs)
    assert gated_recs and all(r["humanGated"] is True for r in gated_recs)

    # Validator rejects invalid category, invalid humanGated boolean/mismatch, and empty recs when signals exist.
    bad_cat = copy.deepcopy(ledger)
    bad_cat["reconciliation"]["optimizationMetrics"]["prioritizedRecommendations"][0]["category"] = "bogus"
    assert any("invalid category" in e for e in validate_closeout_ledger(bad_cat))

    bad_bool = copy.deepcopy(ledger)
    bad_bool["reconciliation"]["optimizationMetrics"]["prioritizedRecommendations"][0]["humanGated"] = "yes"
    assert any("humanGated must be a boolean" in e for e in validate_closeout_ledger(bad_bool))

    bad_mismatch = copy.deepcopy(ledger)
    for rec in bad_mismatch["reconciliation"]["optimizationMetrics"]["prioritizedRecommendations"]:
        if rec["category"] == "safe-automation-refactor":
            rec["humanGated"] = True
            break
    assert any("cannot set humanGated=True" in e for e in validate_closeout_ledger(bad_mismatch))

    empty_recs = copy.deepcopy(ledger)
    empty_recs["reconciliation"]["optimizationMetrics"]["prioritizedRecommendations"] = []
    assert any("prioritizedRecommendations cannot be empty" in e for e in validate_closeout_ledger(empty_recs))

    # Report renders telemetry, prioritized recommendations, and command exit results.
    report_text = (out_dir / "closeout-report.md").read_text(encoding="utf-8")
    assert "### Pipeline Telemetry & Hotspots" in report_text
    assert "`not-observed`" in report_text
    assert "### Prioritized Optimization Recommendations" in report_text
    assert "`safe-automation-refactor`" in report_text
    assert "`policy-or-schema-gate`" in report_text
    assert "humanGated=False" in report_text
    assert "humanGated=True" in report_text
    assert "Result: `verdict=held`, `cutoffStatus=final`, `exit=0`" in report_text
    assert "Result: `PASS (exit 0)`" in report_text


def test_hydrogen_finding_a_temporal_binding_for_baseline_and_activity_sources(
    tmp_path: Path,
) -> None:
    repo = _copy_fixture_repo(tmp_path)
    inputs_ok = _complete_inputs()

    # 1. Baseline with month="2026-09" but asOfUtc inside target month (2026-10-31T23:59:59Z)
    # must fail closed and never classify as quiet-no-change.
    late_baseline = _quiet_baseline(repo)
    late_baseline["month"] = "2026-09"
    late_baseline["asOfUtc"] = "2026-10-31T23:59:59Z"
    late_base_path = tmp_path / "late_baseline.json"
    late_base_path.write_text(json.dumps(late_baseline), encoding="utf-8")
    inputs_path = tmp_path / "inputs_ok.json"
    inputs_path.write_text(json.dumps(inputs_ok), encoding="utf-8")

    out_late = tmp_path / "out_late_base"
    rc_late = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_late),
            "--baseline",
            str(late_base_path),
            "--inputs",
            str(inputs_path),
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "fixture-late-base",
            "--fixture",
        ]
    )
    assert rc_late == 1
    late_ledger = json.loads((out_late / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert late_ledger["verdict"] == "fail"
    assert late_ledger["reconciliation"]["reconciliationComplete"] is False
    assert late_ledger["reconciliation"]["monthProfile"] != "quiet-no-change"
    assert any("windowStartUtc" in e for e in late_ledger["reconciliation"]["reconciliationErrors"])

    # 2. Prior ledger fallback prefers headCommitAtUtc -> monthEndUtc over runAtUtc.
    cov = build_coverage_manifest(repo, dispositions=_complete_dispositions())
    cutoff_oct = compute_cutoff_window("2026-10", parse_utc_timestamp("2026-11-01T00:05:00Z"))
    prior_ledger_base = {
        "month": "2026-09",
        "sourceSnapshot": {
            "sourceSha": "a" * 40,
            "headCommitAtUtc": "2026-09-30T23:50:00Z",
            "inventoryDigest": cov["inventoryDigest"],
        },
        "cutoff": {
            "monthEndUtc": "2026-10-01T00:00:00Z",
            "runAtUtc": "2026-10-05T00:00:00Z",
        },
        "coverage": {"records": cov["records"], "inventoryDigest": cov["inventoryDigest"]},
    }
    rec_head = reconcile_monthly_changes(
        cov, baseline=prior_ledger_base, inputs=inputs_ok, cutoff=cutoff_oct
    )
    assert rec_head["reconciliationComplete"] is True
    assert rec_head["baselineProvenance"]["asOfUtc"] == "2026-09-30T23:50:00Z"

    prior_ledger_month_end = copy.deepcopy(prior_ledger_base)
    prior_ledger_month_end["sourceSnapshot"]["headCommitAtUtc"] = None
    rec_mend = reconcile_monthly_changes(
        cov, baseline=prior_ledger_month_end, inputs=inputs_ok, cutoff=cutoff_oct
    )
    assert rec_mend["reconciliationComplete"] is True
    assert rec_mend["baselineProvenance"]["asOfUtc"] == "2026-10-01T00:00:00Z"

    # 3. Future and pre-window activitySources.*.checkedAtUtc fail closed.
    valid_base_path = tmp_path / "valid_base.json"
    valid_base_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")

    for label, bad_ts, expected_err in (
        ("future", "2099-01-01T00:00:00Z", "cannot be in the future"),
        ("prewindow", "2026-09-15T00:00:00Z", "precedes target windowStartUtc"),
    ):
        bad_inputs = _complete_inputs()
        bad_inputs["activitySources"]["upstreamUpdates"]["checkedAtUtc"] = bad_ts  # type: ignore[index]
        bad_in_path = tmp_path / f"inputs_{label}.json"
        bad_in_path.write_text(json.dumps(bad_inputs), encoding="utf-8")
        out_bad = tmp_path / f"out_{label}"
        rc_bad = closeout_main(
            [
                "run",
                "--month",
                "2026-10",
                "--repo-root",
                str(repo),
                "--out-dir",
                str(out_bad),
                "--baseline",
                str(valid_base_path),
                "--inputs",
                str(bad_in_path),
                "--now",
                "2026-11-01T00:05:00Z",
                "--source-sha",
                f"fixture-{label}",
                "--fixture",
            ]
        )
        assert rc_bad == 1
        bad_ledger = json.loads((out_bad / "closeout-ledger.json").read_text(encoding="utf-8"))
        assert bad_ledger["verdict"] == "fail"
        assert bad_ledger["reconciliation"]["reconciliationComplete"] is False
        assert any(expected_err in e for e in bad_ledger["reconciliation"]["reconciliationErrors"])


def test_hydrogen_finding_b_standalone_validator_invariants(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    out_dir = tmp_path / "out"
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")
    inputs_path = tmp_path / "quiet_inputs.json"
    inputs_path.write_text(json.dumps(_complete_inputs()), encoding="utf-8")
    assert (
        closeout_main(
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
                "fixture-finding-b",
                "--fixture",
            ]
        )
        == 0
    )
    base_ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert validate_closeout_ledger(base_ledger) == []

    # 1. Extra unsupported parity surface & duplicate surface rejected.
    extra_surface = copy.deepcopy(base_ledger)
    extra_surface["parity"]["checkedSurfaces"].append("fictional.json")
    assert any("unsupported surfaces" in e for e in validate_closeout_ledger(extra_surface))

    dup_surface = copy.deepcopy(base_ledger)
    dup_surface["parity"]["checkedSurfaces"].append(dup_surface["parity"]["checkedSurfaces"][0])
    assert any("duplicate surfaces" in e for e in validate_closeout_ledger(dup_surface))

    # 2. Missing cutoff.actualWallClockUtc or cutoff.clockOverrideApplied rejected.
    no_wall = copy.deepcopy(base_ledger)
    del no_wall["cutoff"]["actualWallClockUtc"]
    assert any("actualWallClockUtc" in e for e in validate_closeout_ledger(no_wall))

    no_override_flag = copy.deepcopy(base_ledger)
    del no_override_flag["cutoff"]["clockOverrideApplied"]
    assert any("clockOverrideApplied" in e for e in validate_closeout_ledger(no_override_flag))

    # 3. baselineProvenance future/target month and late asOfUtc rejected.
    bad_prov_month = copy.deepcopy(base_ledger)
    bad_prov_month["reconciliation"]["baselineProvenance"]["month"] = "2099-12"
    assert any("must strictly precede target month" in e for e in validate_closeout_ledger(bad_prov_month))

    bad_prov_same_month = copy.deepcopy(base_ledger)
    bad_prov_same_month["reconciliation"]["baselineProvenance"]["month"] = "2026-10"
    assert any("must strictly precede target month" in e for e in validate_closeout_ledger(bad_prov_same_month))

    bad_prov_future = copy.deepcopy(base_ledger)
    bad_prov_future["reconciliation"]["baselineProvenance"]["asOfUtc"] = "2099-12-31T00:00:00Z"
    assert any("baselineProvenance.asOfUtc" in e for e in validate_closeout_ledger(bad_prov_future))

    bad_prov_in_month = copy.deepcopy(base_ledger)
    bad_prov_in_month["reconciliation"]["baselineProvenance"]["asOfUtc"] = "2026-10-15T00:00:00Z"
    assert any("post-dates cutoff.windowStartUtc" in e for e in validate_closeout_ledger(bad_prov_in_month))

    # 4. Future/pre-window activitySources.*.checkedAtUtc and unexpected key rejected.
    bad_act_future = copy.deepcopy(base_ledger)
    bad_act_future["reconciliation"]["activitySources"]["upstreamUpdates"]["checkedAtUtc"] = "2099-01-01T00:00:00Z"
    assert any("post-dates cutoff.runAtUtc" in e for e in validate_closeout_ledger(bad_act_future))

    bad_act_early = copy.deepcopy(base_ledger)
    bad_act_early["reconciliation"]["activitySources"]["upstreamUpdates"]["checkedAtUtc"] = "2026-09-15T00:00:00Z"
    assert any("precedes cutoff.windowStartUtc" in e for e in validate_closeout_ledger(bad_act_early))

    bad_act_extra = copy.deepcopy(base_ledger)
    bad_act_extra["reconciliation"]["activitySources"]["fictionalSource"] = {
        "checked": True,
        "checkedAtUtc": "2026-10-05T00:00:00Z",
        "receipt": "fake",
    }
    assert any("unexpected category" in e for e in validate_closeout_ledger(bad_act_extra))


def test_hydrogen_finding_c_substantive_report_details_and_none_safety(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    out_dir = tmp_path / "out_routine"
    assert (
        closeout_main(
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
                "fixture-finding-c",
                "--fixture",
            ]
        )
        == 0
    )
    report_text = (out_dir / "closeout-report.md").read_text(encoding="utf-8")
    assert "### Independent Finding Verifications" in report_text
    assert "mf-alice-rank-up-2026-10" in report_text
    assert "fixture-independent-audit" in report_text
    assert "fixture-audit-alice-code-reviewer-2026-10" in report_text

    assert "- Baseline Provenance: month=`2026-09`, sourceSha=`fixture-baseline-2026-09`, asOfUtc=`2026-10-01T00:00:00Z`" in report_text
    assert "### Inventory Changes" in report_text
    assert "`alice/code-reviewer`: `1★` -> `2★`" in report_text
    assert "https://github.com/alice/code-reviewer/stargazers" in report_text

    assert "### Reconciled Monthly Items" in report_text
    assert "`bob/test-runner` (`upstream-update`)" in report_text
    assert "stage=`candidate-lead`" in report_text
    assert "disposition=`contested-no-penalty`" in report_text
    assert "findingId=`mf-alice-rank-up-2026-10`" in report_text

    assert "### Approved Consequences" in report_text
    assert "approvedBy=`mbtiongson1`" in report_text
    assert "approvalRef=`PR#2194-fixture-ratified`" in report_text

    # Quiet month renders '- None.' cleanly under Inventory Changes / Reconciled / Approved.
    quiet_dir = tmp_path / "out_quiet"
    q_base = tmp_path / "q_base.json"
    q_base.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")
    q_in = tmp_path / "q_in.json"
    q_in.write_text(json.dumps(_complete_inputs()), encoding="utf-8")
    assert (
        closeout_main(
            [
                "run",
                "--month",
                "2026-10",
                "--repo-root",
                str(repo),
                "--out-dir",
                str(quiet_dir),
                "--baseline",
                str(q_base),
                "--inputs",
                str(q_in),
                "--now",
                "2026-11-01T00:05:00Z",
                "--source-sha",
                "fixture-quiet-c",
                "--fixture",
            ]
        )
        == 0
    )
    quiet_md = (quiet_dir / "closeout-report.md").read_text(encoding="utf-8")
    assert "### Inventory Changes\n\n- None." in quiet_md
    assert "### Reconciled Monthly Items\n\n- None." in quiet_md
    assert "### Approved Consequences\n\n- None." in quiet_md

    # Optional/missing subkeys handled gracefully without raising.
    minimal_ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    minimal_ledger["auditCoverage"]["metaSweep"]["independentVerifications"] = [
        {"findingId": "mf-x", "targetId": "t-x", "outcome": None, "receipt": "r-x"}
    ]
    minimal_ledger["reconciliation"]["reconciledItems"] = [
        {"targetId": "t-min", "kind": "upstream-update", "stage": "observation"}
    ]
    minimal_ledger["approvedConsequences"] = [
        {
            "targetId": "t-app",
            "kind": "rank-correction",
            "stage": "approved-consequence",
            "approvedBy": "mbtiongson1",
            "approvalRef": "PR#999",
        }
    ]
    minimal_md = render_markdown_report(minimal_ledger)
    assert "`mf-x` (`t-x`)" in minimal_md
    assert "`t-app` (`rank-correction`)" in minimal_md


def test_terra_forged_window_start_utc_cannot_bypass_provenance_or_reconciliation(
    tmp_path: Path,
) -> None:
    # 1. Sample ledger with forged windowStartUtc, target-month baseline asOfUtc, and
    #    end-of-month activitySources checkedAtUtc must fail both windowStartUtc and asOfUtc checks.
    sample_ledger = json.loads(
        (SAMPLE_REPORT_DIR / "closeout-ledger.json").read_text(encoding="utf-8")
    )
    forged_ledger = copy.deepcopy(sample_ledger)
    forged_ledger["cutoff"]["windowStartUtc"] = "2026-10-31T23:59:59Z"
    forged_ledger["reconciliation"]["baselineProvenance"]["asOfUtc"] = "2026-10-31T23:59:59Z"
    for entry in forged_ledger["reconciliation"]["activitySources"].values():
        entry["checkedAtUtc"] = "2026-11-01T00:00:00Z"

    errors = validate_closeout_ledger(forged_ledger)
    assert any("cutoff.windowStartUtc" in e for e in errors)
    assert any("reconciliation.baselineProvenance.asOfUtc" in e for e in errors)

    # 2. reconcile_monthly_changes with forged cutoff["windowStartUtc"] and target-month
    #    baseline asOfUtc still fails closed and never produces quiet-no-change.
    repo = _copy_fixture_repo(tmp_path)
    cov = build_coverage_manifest(repo, dispositions=_complete_dispositions())
    forged_base = _quiet_baseline(repo)
    forged_base["asOfUtc"] = "2026-10-31T23:59:59Z"

    forged_cutoff = compute_cutoff_window("2026-10", parse_utc_timestamp("2026-11-01T00:05:00Z"))
    forged_cutoff["windowStartUtc"] = "2026-10-31T23:59:59Z"

    forged_inputs = _complete_inputs()
    for entry in forged_inputs["activitySources"].values():  # type: ignore[union-attr]
        entry["checkedAtUtc"] = "2026-11-01T00:00:00Z"

    rec = reconcile_monthly_changes(
        cov,
        baseline=forged_base,
        inputs=forged_inputs,
        cutoff=forged_cutoff,
    )
    assert rec["reconciliationComplete"] is False
    assert rec["monthProfile"] != "quiet-no-change"
    assert any("baseline asOfUtc" in e for e in rec["reconciliationErrors"])


@pytest.mark.parametrize("bad_outcome", ["pending", "in-progress", "queued", "deferred", "bogus"])
def test_unresolved_or_invalid_verification_outcomes_fail_closed(
    tmp_path: Path, bad_outcome: str
) -> None:
    repo = _copy_fixture_repo(tmp_path)
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")

    inputs_payload = _complete_inputs(
        metaFindings=[
            {
                "findingId": "mf-alice-pending-1",
                "targetId": "alice/code-reviewer",
                "url": "https://github.com/alice/code-reviewer/blob/main/fixture.skill.md",
                "notes": "Finding with unresolved or invalid outcome.",
            }
        ],
        metaSweep={
            "dimensionsRun": 13,
            "receipt": "sweep-receipt",
            "independentVerifications": [
                {
                    "findingId": "mf-alice-pending-1",
                    "targetId": "alice/code-reviewer",
                    "outcome": bad_outcome,
                    "receipt": f"receipt-{bad_outcome}",
                }
            ],
        },
        publicSurfaceVerification={
            "desktopCaptured": True,
            "mobileCaptured": True,
            "captureKind": "fixture-simulated",
            "receipt": "fixture-preview-receipt",
        },
    )

    cov_eval = _evaluate_audit_coverage(inputs_payload, is_fixture=True)
    assert cov_eval["metaSweepComplete"] is False
    assert cov_eval["complete"] is False
    assert cov_eval["missing"]

    inputs_path = tmp_path / f"inputs_{bad_outcome}.json"
    inputs_path.write_text(json.dumps(inputs_payload), encoding="utf-8")
    out_dir = tmp_path / f"out_{bad_outcome}"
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
            f"fixture-{bad_outcome}",
            "--fixture",
        ]
    )
    assert rc == 1
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert ledger["verdict"] == "fail"
    assert ledger["auditCoverage"]["metaSweepComplete"] is False
    assert ledger["auditCoverage"]["complete"] is False
    assert ledger["auditCoverage"]["missing"]
    assert validate_closeout_ledger(ledger) == []

    # Mutating the committed sample ledger to an unresolved/invalid outcome must fail validation.
    sample_ledger = json.loads(
        (SAMPLE_REPORT_DIR / "closeout-ledger.json").read_text(encoding="utf-8")
    )
    tampered = copy.deepcopy(sample_ledger)
    tampered["auditCoverage"]["metaSweep"]["independentVerifications"][0]["outcome"] = bad_outcome
    errors = validate_closeout_ledger(tampered)
    assert errors
    assert any(
        "unresolved outcome" in e or "invalid outcome" in e or "unverified material finding" in e
        for e in errors
    )


@pytest.mark.parametrize(
    "advanced_stage",
    ["verified-finding", "proposed-canonical-action", "approved-consequence"],
)
def test_rejected_verification_conflicts_with_advanced_stages(
    tmp_path: Path, advanced_stage: str
) -> None:
    repo = _copy_fixture_repo(tmp_path)
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")

    finding_entry: dict[str, object] = {
        "findingId": "mf-alice-rejected-1",
        "targetId": "alice/code-reviewer",
        "url": "https://github.com/alice/code-reviewer/blob/main/fixture.skill.md",
        "notes": "Claimed finding that independent verification rejected.",
        "stage": advanced_stage,
    }
    if advanced_stage == "approved-consequence":
        finding_entry["approvedBy"] = "mbtiongson1"
        finding_entry["approvalRef"] = "PR#9999"

    inputs_payload = _complete_inputs(
        metaFindings=[finding_entry],
        metaSweep={
            "dimensionsRun": 13,
            "receipt": "sweep-receipt",
            "independentVerifications": [
                {
                    "findingId": "mf-alice-rejected-1",
                    "targetId": "alice/code-reviewer",
                    "outcome": "rejected",
                    "receipt": "audit-rejected-1",
                }
            ],
        },
        publicSurfaceVerification={
            "desktopCaptured": True,
            "mobileCaptured": True,
            "captureKind": "fixture-simulated",
            "receipt": "fixture-preview-receipt",
        },
    )

    cov_eval = _evaluate_audit_coverage(inputs_payload, is_fixture=True)
    assert cov_eval["metaSweepComplete"] is False
    assert cov_eval["complete"] is False
    assert any("rejected verification conflicts with stage" in m for m in cov_eval["missing"])

    inputs_path = tmp_path / f"inputs_rejected_{advanced_stage}.json"
    inputs_path.write_text(json.dumps(inputs_payload), encoding="utf-8")
    out_dir = tmp_path / f"out_rejected_{advanced_stage}"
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
            f"fixture-rejected-{advanced_stage}",
            "--fixture",
        ]
    )
    assert rc == 1
    fail_ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert fail_ledger["verdict"] == "fail"
    assert fail_ledger["auditCoverage"]["metaSweepComplete"] is False
    assert fail_ledger["auditCoverage"]["complete"] is False
    assert validate_closeout_ledger(fail_ledger) == []

    # Standalone validator also rejects a completed ledger whose rejected verification
    # contradicts an advanced stage in reconciledItems / approvedConsequences.
    sample_ledger = json.loads(
        (SAMPLE_REPORT_DIR / "closeout-ledger.json").read_text(encoding="utf-8")
    )
    tampered = copy.deepcopy(sample_ledger)
    tampered["auditCoverage"]["metaSweep"]["independentVerifications"][0]["outcome"] = "rejected"
    for item in tampered["reconciliation"]["reconciledItems"]:
        if item.get("findingId") == "mf-alice-rank-up-2026-10":
            item["stage"] = advanced_stage
    if advanced_stage == "approved-consequence":
        tampered["reconciliation"]["approvedConsequences"].append(
            {
                "findingId": "mf-alice-rank-up-2026-10",
                "targetId": "alice/code-reviewer",
                "kind": "meta-finding",
                "stage": "approved-consequence",
                "approvedBy": "mbtiongson1",
                "approvalRef": "PR#9999",
            }
        )
    errors = validate_closeout_ledger(tampered)
    assert any("rejected independent verification conflicts with claimed stage" in e for e in errors)


@pytest.mark.parametrize("safe_stage", ["observation", "candidate-lead"])
def test_rejected_verification_at_non_advanced_stage_passes_negative_verification(
    tmp_path: Path, safe_stage: str
) -> None:
    repo = _copy_fixture_repo(tmp_path)
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(_quiet_baseline(repo)), encoding="utf-8")

    inputs_payload = _complete_inputs(
        metaFindings=[
            {
                "findingId": "mf-alice-negative-1",
                "targetId": "alice/code-reviewer",
                "url": "https://github.com/alice/code-reviewer/blob/main/fixture.skill.md",
                "notes": "Refuted lead kept at non-advanced stage.",
                "stage": safe_stage,
            }
        ],
        metaSweep={
            "dimensionsRun": 13,
            "receipt": "sweep-receipt",
            "independentVerifications": [
                {
                    "findingId": "mf-alice-negative-1",
                    "targetId": "alice/code-reviewer",
                    "outcome": "rejected",
                    "receipt": "audit-negative-1",
                }
            ],
        },
        publicSurfaceVerification={
            "desktopCaptured": True,
            "mobileCaptured": True,
            "captureKind": "fixture-simulated",
            "receipt": "fixture-preview-receipt",
        },
    )

    cov_eval = _evaluate_audit_coverage(inputs_payload, is_fixture=True)
    assert cov_eval["metaSweepComplete"] is True
    assert cov_eval["complete"] is True
    assert cov_eval["missing"] == []

    inputs_path = tmp_path / f"inputs_neg_{safe_stage}.json"
    inputs_path.write_text(json.dumps(inputs_payload), encoding="utf-8")
    out_dir = tmp_path / f"out_neg_{safe_stage}"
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
            f"fixture-neg-{safe_stage}",
            "--fixture",
        ]
    )
    assert rc == 0
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert ledger["verdict"] == "pass"
    assert ledger["auditCoverage"]["metaSweepComplete"] is True
    assert ledger["auditCoverage"]["complete"] is True
    assert validate_closeout_ledger(ledger) == []
    report_md = (out_dir / "closeout-report.md").read_text(encoding="utf-8")
    assert "status=`rejected`" in report_md
