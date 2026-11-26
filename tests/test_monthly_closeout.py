"""Tests for the Gaia monthly closeout package, skill, and sample fixtures."""

from __future__ import annotations

import copy
import json
import re
import shutil
import sys
from pathlib import Path

import pytest

from scripts.add_post import parse_frontmatter as parse_post_frontmatter
from scripts.monthly_closeout import (
    build_coverage_manifest,
    check_source_projection_parity,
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


def test_quiet_unchanged_month(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    out_dir = tmp_path / "out"
    cov = build_coverage_manifest(repo)
    baseline_snap = reconcile_monthly_changes(cov)["currentSnapshot"]
    baseline_path = tmp_path / "quiet_baseline.json"
    baseline_path.write_text(json.dumps(baseline_snap), encoding="utf-8")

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
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "quiet-sha",
        ]
    )
    assert rc == 0
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert ledger["verdict"] == "pass"
    assert ledger["reconciliation"]["monthProfile"] == "quiet-no-change"
    delta = ledger["reconciliation"]["inventoryDelta"]
    assert delta["genericsAdded"] == []
    assert delta["namedAdded"] == []
    assert delta["rankChanges"] == []
    assert delta["evidenceDeltas"] == []
    assert ledger["humanGatedHolds"] == []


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
            "routine-sha",
        ]
    )
    assert rc == 0
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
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
            "--inputs",
            str(repo / "inputs.json"),
            "--now",
            "2026-11-01T00:05:00Z",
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
    cov = build_coverage_manifest(repo)
    rec = reconcile_monthly_changes(
        cov,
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
    assert len(rec["approvedConsequences"]) == 1
    assert rec["approvedConsequences"][0]["stage"] == "approved-consequence"
    assert rec["humanGatedHolds"] == []


def test_provisional_to_final_cutoff_and_resume(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    out_dir = tmp_path / "out"

    rc1 = closeout_main(
        [
            "run",
            "--month",
            "2026-10",
            "--repo-root",
            str(repo),
            "--out-dir",
            str(out_dir),
            "--now",
            "2026-10-31T23:55:00Z",
            "--source-sha",
            "prov-sha",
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
            "--now",
            "2026-11-01T00:05:00Z",
            "--source-sha",
            "final-sha",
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
        ]
    )
    assert rc == 1
    ledger = json.loads((out_dir / "closeout-ledger.json").read_text(encoding="utf-8"))
    assert ledger["verdict"] == "fail"
    assert ledger["coverage"]["coverageComplete"] is False
    assert ledger["coverage"]["namedMissing"] == 1
    assert len(ledger["coverage"]["missingCoverage"]) == 1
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

    cov = build_coverage_manifest(repo)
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

    cov = build_coverage_manifest(repo)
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

    cov = build_coverage_manifest(repo)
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

    bad_cov = build_coverage_manifest(repo)
    assert bad_cov["malformedEvidenceCount"] == 3
    assert len(bad_cov["errors"]) == 3


def test_human_gated_holds_and_no_auto_apply(tmp_path: Path) -> None:
    repo = _copy_fixture_repo(tmp_path)
    inputs_path = tmp_path / "holds_inputs.json"
    inputs_path.write_text(
        json.dumps(
            {
                "intakeQueue": [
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
            }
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
            "--inputs",
            str(inputs_path),
            "--now",
            "2026-11-01T00:05:00Z",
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


def test_ledger_validator_rejects_denominator_and_missing_coverage_false_pass(tmp_path: Path) -> None:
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
            "--now",
            "2026-11-01T00:05:00Z",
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


def test_skill_mirror_vocabulary_and_sample_report_frontmatter() -> None:
    assert AGENTS_SKILL.is_file()
    assert CLAUDE_SKILL.is_file()
    assert AGENTS_SKILL.read_bytes() == CLAUDE_SKILL.read_bytes()

    ok, msg = validate_skill(AGENTS_SKILL.parent)
    assert ok, msg

    skill_text = AGENTS_SKILL.read_text(encoding="utf-8")
    assert len(skill_text.splitlines()) < 400
    assert "playbookVersion:" not in skill_text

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
        fm, body = parse_post_frontmatter(sample_report_md.read_text(encoding="utf-8"))
        assert fm.get("title")
        assert fm.get("author") == "Gaia Research"
        assert fm.get("summary")
        assert fm.get("label")
        assert fm.get("date")
        assert "## Commands, SHAs & Known Limits" in body
        assert "#1353" in body
    else:
        # Also validate render_markdown_report directly against add_post.parse_frontmatter
        cov = build_coverage_manifest(SAMPLE_FIXTURE)
        parity = check_source_projection_parity(
            SAMPLE_FIXTURE, cov, parse_utc_timestamp("2026-11-01T00:05:00Z")
        )
        rec = reconcile_monthly_changes(cov)
        sample_ledger = {
            "schemaVersion": "monthly-closeout-v1",
            "month": "2026-10",
            "mode": "read-only",
            "cutoff": {
                "month": "2026-10",
                "tz": "UTC",
                "windowStartUtc": "2026-10-01T00:00:00Z",
                "cutoffUtc": "2026-10-31T23:59:59Z",
                "runAtUtc": "2026-11-01T00:05:00Z",
                "cutoffStatus": "final",
            },
            "sourceSnapshot": {"sourceSha": "test", "inventoryDigest": cov["inventoryDigest"]},
            "coverage": cov,
            "parity": parity,
            "reconciliation": rec,
            "humanGatedHolds": [],
            "verdict": "pass",
        }
        fm, _ = parse_post_frontmatter(render_markdown_report(sample_ledger))
        assert fm.get("title") and fm.get("author") == "Gaia Research"

    assert sys.version_info >= (3, 11)
