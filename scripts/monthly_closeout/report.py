"""Ledger validation, markdown report rendering, and artifact emission."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .schema import (
    CUTOFF_STATUSES,
    HUMAN_GATED_BOUNDARIES,
    ITEM_STAGES,
    MODES,
    RECORD_DISPOSITIONS,
    parse_utc_timestamp,
)

_REQUIRED_LEDGER_KEYS = (
    "schemaVersion",
    "month",
    "mode",
    "cutoff",
    "sourceSnapshot",
    "coverage",
    "parity",
    "reconciliation",
    "humanGatedHolds",
    "verdict",
)


def determine_verdict(
    cutoff: dict[str, Any],
    coverage: dict[str, Any],
    parity: dict[str, Any],
    reconciliation: dict[str, Any],
) -> str:
    """Compute fail-closed closeout verdict."""
    if (
        coverage.get("coverageComplete") is not True
        or bool(coverage.get("missingCoverage"))
        or coverage.get("malformedEvidenceCount", 0) > 0
        or parity.get("passed") is not True
    ):
        return "fail"

    for item in reconciliation.get("reconciledItems", []):
        if item.get("disposition") == "contested-no-penalty" and (
            item.get("canonicalPenaltyApplied") is True or item.get("autoApplied") is True
        ):
            return "fail"
        if item.get("status") == "held" and item.get("autoApplied") is True:
            return "fail"

    if cutoff.get("cutoffStatus") == "provisional":
        return "pass-provisional"
    if reconciliation.get("humanGatedHolds"):
        return "held"
    return "pass"


def _validate_coverage_section(coverage: dict[str, Any], errors: list[str]) -> None:
    required_counts = (
        "namedTotal",
        "namedReviewed",
        "namedMissing",
        "genericTotal",
        "genericReviewed",
        "genericMissing",
        "malformedEvidenceCount",
        "coverageComplete",
        "records",
        "missingCoverage",
    )
    for key in required_counts:
        if key not in coverage:
            errors.append(f"coverage missing required key {key!r}")
    if errors:
        return

    named_total = coverage["namedTotal"]
    named_reviewed = coverage["namedReviewed"]
    named_missing = coverage["namedMissing"]
    generic_total = coverage["genericTotal"]
    generic_reviewed = coverage["genericReviewed"]
    generic_missing = coverage["genericMissing"]

    if named_reviewed + named_missing != named_total:
        errors.append(
            f"named denominator mismatch: {named_reviewed} + {named_missing} != {named_total}"
        )
    if generic_reviewed + generic_missing != generic_total:
        errors.append(
            f"generic denominator mismatch: {generic_reviewed} + {generic_missing} != {generic_total}"
        )

    records = coverage["records"]
    missing_cov = coverage["missingCoverage"]
    if not isinstance(records, list) or not isinstance(missing_cov, list):
        errors.append("coverage.records and coverage.missingCoverage must be lists")
        return

    named_records = [r for r in records if isinstance(r, dict) and r.get("kind") == "named"]
    generic_records = [r for r in records if isinstance(r, dict) and r.get("kind") == "generic"]
    if len(named_records) != named_total:
        errors.append(
            f"coverage.namedTotal ({named_total}) != named records count ({len(named_records)})"
        )
    if len(generic_records) != generic_total:
        errors.append(
            f"coverage.genericTotal ({generic_total}) != generic records count ({len(generic_records)})"
        )

    rec_missing_named = sum(
        1 for r in named_records if r.get("disposition") == "missing-coverage"
    )
    rec_missing_generic = sum(
        1 for r in generic_records if r.get("disposition") == "missing-coverage"
    )
    if rec_missing_named != named_missing:
        errors.append(
            f"coverage.namedMissing ({named_missing}) != missing-coverage named records ({rec_missing_named})"
        )
    if rec_missing_generic != generic_missing:
        errors.append(
            f"coverage.genericMissing ({generic_missing}) != missing-coverage generic records ({rec_missing_generic})"
        )
    if len(missing_cov) != named_missing + generic_missing:
        errors.append(
            f"len(coverage.missingCoverage) ({len(missing_cov)}) != namedMissing + genericMissing ({named_missing + generic_missing})"
        )

    for idx, rec in enumerate(records):
        if not isinstance(rec, dict) or rec.get("disposition") not in RECORD_DISPOSITIONS:
            errors.append(f"coverage.records[{idx}] has invalid disposition")


def validate_closeout_ledger(ledger: dict[str, Any]) -> list[str]:
    """Validate structural, arithmetic, cutoff, and no-false-pass invariants."""
    errors: list[str] = []
    if not isinstance(ledger, dict):
        return ["Ledger must be a JSON object"]

    for key in _REQUIRED_LEDGER_KEYS:
        if key not in ledger:
            errors.append(f"Missing required ledger key {key!r}")
    if errors:
        return errors

    if ledger["mode"] not in MODES:
        errors.append(f"Invalid mode {ledger['mode']!r}; expected one of {MODES}")

    cutoff = ledger["cutoff"]
    if not isinstance(cutoff, dict):
        errors.append("cutoff must be an object")
    else:
        status = cutoff.get("cutoffStatus")
        if status not in CUTOFF_STATUSES:
            errors.append(f"Invalid cutoffStatus {status!r}")
        try:
            parse_utc_timestamp(cutoff.get("windowStartUtc", ""))
            run_at = parse_utc_timestamp(cutoff.get("runAtUtc", ""))
            cutoff_at = parse_utc_timestamp(cutoff.get("cutoffUtc", ""))
            if status == "final" and run_at < cutoff_at:
                errors.append(
                    "cutoffStatus cannot be 'final' when runAtUtc < cutoffUtc"
                )
            if status == "provisional" and run_at >= cutoff_at:
                errors.append(
                    "cutoffStatus cannot be 'provisional' when runAtUtc >= cutoffUtc"
                )
        except ValueError as exc:
            errors.append(f"Invalid cutoff timestamp: {exc}")

    coverage = ledger["coverage"]
    if not isinstance(coverage, dict):
        errors.append("coverage must be an object")
    else:
        _validate_coverage_section(coverage, errors)

    parity = ledger["parity"]
    if not isinstance(parity, dict) or "passed" not in parity:
        errors.append("parity must be an object with 'passed'")

    reconciliation = ledger["reconciliation"]
    holds = ledger["humanGatedHolds"]
    if not isinstance(reconciliation, dict) or not isinstance(holds, list):
        errors.append("reconciliation must be an object and humanGatedHolds must be a list")
    else:
        for idx, hold in enumerate(holds):
            if not isinstance(hold, dict):
                errors.append(f"humanGatedHolds[{idx}] must be an object")
                continue
            if hold.get("boundary") not in HUMAN_GATED_BOUNDARIES:
                errors.append(
                    f"humanGatedHolds[{idx}] has invalid boundary {hold.get('boundary')!r}"
                )
            if hold.get("status") != "held":
                errors.append(
                    f"humanGatedHolds[{idx}] must have status 'held', got {hold.get('status')!r}"
                )
            if hold.get("autoApplied") is True:
                errors.append(f"humanGatedHolds[{idx}] cannot have autoApplied=True")

        for idx, item in enumerate(reconciliation.get("reconciledItems", [])):
            if not isinstance(item, dict):
                continue
            stage = item.get("stage")
            if stage is not None and stage not in ITEM_STAGES:
                errors.append(f"reconciledItems[{idx}] has invalid stage {stage!r}")
            is_unapproved_challenger = (
                item.get("disposition") == "contested-no-penalty"
                or (
                    (item.get("kind") == "challenger-lead" or item.get("category") == "challengerLeads")
                    and not (item.get("approvedBy") and item.get("approvalRef") and item.get("verified") is True)
                )
            )
            if is_unapproved_challenger and item.get("canonicalPenaltyApplied") is True:
                errors.append(
                    f"reconciledItems[{idx}] unapproved challenger has canonicalPenaltyApplied=True"
                )
            if item.get("boundary") in HUMAN_GATED_BOUNDARIES and not (
                item.get("approvedBy") and item.get("approvalRef")
            ):
                if item.get("autoApplied") is True or item.get("status") == "completed":
                    errors.append(
                        f"reconciledItems[{idx}] unapproved human-gated item cannot be autoApplied/completed"
                    )

    verdict = ledger["verdict"]
    if verdict in ("pass", "pass-provisional", "held"):
        if isinstance(coverage, dict):
            if coverage.get("coverageComplete") is not True:
                errors.append(f"verdict {verdict!r} refused: coverageComplete is not True")
            if coverage.get("missingCoverage"):
                errors.append(f"verdict {verdict!r} refused: missingCoverage is non-empty")
            if coverage.get("malformedEvidenceCount", 0) > 0:
                errors.append(
                    f"verdict {verdict!r} refused: malformedEvidenceCount > 0"
                )
        if isinstance(parity, dict) and parity.get("passed") is not True:
            errors.append(f"verdict {verdict!r} refused: parity.passed is not True")
        if isinstance(cutoff, dict) and cutoff.get("cutoffStatus") == "provisional" and verdict == "pass":
            errors.append("verdict 'pass' refused for provisional cutoff; use 'pass-provisional'")

    return errors


def render_markdown_report(ledger: dict[str, Any]) -> str:
    """Render an academic-template-compatible Markdown closeout report."""
    month = ledger["month"]
    cutoff = ledger["cutoff"]
    coverage = ledger["coverage"]
    parity = ledger["parity"]
    reconciliation = ledger["reconciliation"]
    delta = reconciliation["inventoryDelta"]
    opt = reconciliation["optimizationMetrics"]
    snapshot = ledger["sourceSnapshot"]
    holds = ledger["humanGatedHolds"]
    challengers = reconciliation.get("challengerLeads", [])
    approved = reconciliation.get("approvedConsequences", [])
    verdict = ledger["verdict"]

    is_provisional = cutoff["cutoffStatus"] == "provisional"
    date_str = cutoff["runAtUtc"][:10]
    title = (
        f"Gaia Monthly Closeout Report: {month} (Provisional)"
        if is_provisional
        else f"Gaia Monthly Closeout Report: {month}"
    )
    label = "Monthly Closeout (Provisional)" if is_provisional else "Monthly Closeout"
    summary = (
        f"Monthly closeout reconciliation for {month} covering "
        f"{coverage['namedReviewed']}/{coverage['namedTotal']} named skills and "
        f"{coverage['genericReviewed']}/{coverage['genericTotal']} generic nodes "
        f"with verdict {verdict}."
    )

    lines: list[str] = [
        "---",
        f'title: "{title}"',
        'author: "Gaia Research"',
        f'summary: "{summary}"',
        f'label: "{label}"',
        f"date: {date_str}",
        "---",
        "",
        "## Abstract",
        "",
        (
            f"This report records the {cutoff['cutoffStatus']} monthly closeout for `{month}` "
            f"at source snapshot `{snapshot.get('sourceSha', 'unknown')}` in `{ledger['mode']}` mode. "
            f"Coverage accounted for {coverage['namedReviewed']}/{coverage['namedTotal']} named skills "
            f"and {coverage['genericReviewed']}/{coverage['genericTotal']} generic nodes across "
            f"{coverage['contributorCount']} contributors, {coverage['suiteCount']} suites, and "
            f"{coverage['evidenceRowTotal']} evidence rows; overall verdict is `{verdict}`."
        ),
        "",
        "## Status & Cutoff",
        "",
    ]

    if is_provisional:
        lines.extend(
            [
                (
                    f"> **PROVISIONAL RUN**: Executed at `{cutoff['runAtUtc']}` before the "
                    f"end-of-month cutoff `{cutoff['cutoffUtc']}`. Re-run with `--resume` after "
                    "cutoff to seal final status."
                ),
                "",
            ]
        )

    lines.extend(
        [
            "| Field | Value |",
            "|---|---|",
            f"| Month | `{month}` |",
            f"| Mode | `{ledger['mode']}` |",
            f"| Window Start (UTC) | `{cutoff['windowStartUtc']}` |",
            f"| Cutoff (UTC) | `{cutoff['cutoffUtc']}` |",
            f"| Run At (UTC) | `{cutoff['runAtUtc']}` |",
            f"| Cutoff Status | `{cutoff['cutoffStatus']}` |",
            f"| Month Profile | `{reconciliation['monthProfile']}` |",
            f"| Verdict | `{verdict}` |",
            "",
            "## Coverage Denominators & Missing Coverage",
            "",
            "| Layer | Reviewed | Missing | Total |",
            "|---|---|---|---|",
            f"| Named Skills | {coverage['namedReviewed']} | {coverage['namedMissing']} | {coverage['namedTotal']} |",
            f"| Generic Nodes | {coverage['genericReviewed']} | {coverage['genericMissing']} | {coverage['genericTotal']} |",
            "",
            (
                f"- Suites: **{coverage['suiteCount']}** | Contributors: **{coverage['contributorCount']}** "
                f"| Evidence Rows: **{coverage['evidenceRowTotal']}**"
            ),
            (
                f"- Coverage Complete: `{coverage['coverageComplete']}` | "
                f"Malformed Evidence: `{coverage['malformedEvidenceCount']}` | "
                f"Duplicate Evidence: `{coverage['duplicateEvidenceCount']}`"
            ),
            "",
        ]
    )

    if coverage["missingCoverage"]:
        lines.append("### Missing Coverage Items")
        lines.append("")
        for item in coverage["missingCoverage"]:
            lines.append(f"- `{item['kind']}:{item['id']}` (`{item['path']}`): {item['reason']}")
        lines.append("")

    lines.extend(
        [
            "## Differential Monthly Inventory & Reconciliation",
            "",
            f"- Baseline Provided: `{delta['baselineProvided']}`",
            f"- Generics Added / Removed / Changed: {len(delta['genericsAdded'])} / {len(delta['genericsRemoved'])} / {len(delta['genericsChanged'])}",
            f"- Named Skills Added / Removed / Changed: {len(delta['namedAdded'])} / {len(delta['namedRemoved'])} / {len(delta['namedChanged'])}",
            f"- Rank Changes: {len(delta['rankChanges'])} | Evidence Deltas: {len(delta['evidenceDeltas'])}",
            f"- Reconciled Input Items: {len(reconciliation['reconciledItems'])} (Deduplicated Inputs Dropped: {reconciliation['duplicateInputCount']})",
            f"- Approved Consequences: {len(approved)}",
            "",
            "## Public-Surface & Projection Parity",
            "",
            f"- Parity Passed: `{parity['passed']}` | Mismatches: `{len(parity['mismatches'])}`",
            f"- Checked Surfaces: {', '.join(f'`{s}`' for s in parity['checkedSurfaces'])}",
            "",
        ]
    )

    if parity["mismatches"]:
        lines.append("### Parity Mismatches")
        lines.append("")
        for mm in parity["mismatches"]:
            lines.append(f"- `{mm.get('surface')}` (`{mm.get('kind')}`): {mm.get('detail')}")
        lines.append("")

    lines.extend(
        [
            "## Contested Challengers & Human-Gated Holds",
            "",
            f"- Contested Challengers (No Canonical Penalty): **{len(challengers)}**",
            f"- Human-Gated Holds (`status=held`): **{len(holds)}**",
            "",
        ]
    )

    if challengers:
        lines.append("### Contested Challengers")
        lines.append("")
        for ch in challengers:
            lines.append(
                f"- `{ch['targetId']}` — stage `{ch['stage']}`, disposition `{ch['disposition']}`, "
                f"canonicalPenaltyApplied=`{ch['canonicalPenaltyApplied']}`"
            )
        lines.append("")

    if holds:
        lines.append("### Held Human-Gated Boundaries")
        lines.append("")
        for hold in holds:
            lines.append(
                f"- `{hold['targetId']}` — boundary `{hold['boundary']}`, status `{hold['status']}`, "
                f"stage `{hold['stage']}`, autoApplied=`{hold['autoApplied']}`"
            )
        lines.append("")

    lines.extend(
        [
            "## System Optimization Audit",
            "",
            "| Metric | Count |",
            "|---|---|",
            f"| Duplicate Inputs Collapsed | {opt['duplicateInputCount']} |",
            f"| Duplicate Intra-Skill Evidence | {opt['duplicateEvidenceCount']} |",
            f"| Malformed Evidence / Links | {opt['malformedEvidenceCount']} |",
            f"| Missing Coverage Items | {opt['missingCoverageCount']} |",
            f"| Contested Challengers Held Without Penalty | {opt['contestedChallengerCount']} |",
            f"| Human-Gated Holds | {opt['holdsCount']} |",
            "",
            "## Commands, SHAs & Known Limits",
            "",
            f"- Source SHA: `{snapshot.get('sourceSha', 'unknown')}`",
            f"- Inventory Digest: `{coverage['inventoryDigest']}`",
            (
                "- Pre-Ingest Coverage Limit (Issue #1353): Discovery-to-ingest artifacts "
                "(`registry-for-review/discovery-packets/`, `evidence/seeds/`, `registry/provenance/`) "
                "remain deferred/blocked under RFC3 §3.7 / GAP9 and are outside this post-ingest sweep."
            ),
            "",
            "## References",
            "",
            "[1] Gaia Issue #2194 — Monthly Closeout Skill & Deterministic Ledger Contract.",
            "[2] Gaia Issue #1353 — Deferred Pre-Ingest Audit Coverage (RFC3 §3.7 / GAP9).",
            "",
        ]
    )

    return "\n".join(lines)


def write_closeout_artifacts(
    out_dir: Path,
    ledger: dict[str, Any],
    checkpoint: dict[str, Any],
    report_md: str,
) -> dict[str, str]:
    """Write closeout-ledger.json, checkpoint.json, and closeout-report.md."""
    target_dir = Path(out_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    ledger_path = target_dir / "closeout-ledger.json"
    checkpoint_path = target_dir / "checkpoint.json"
    report_path = target_dir / "closeout-report.md"

    ledger_path.write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")
    checkpoint_path.write_text(json.dumps(checkpoint, indent=2) + "\n", encoding="utf-8")
    report_path.write_text(
        report_md if report_md.endswith("\n") else report_md + "\n",
        encoding="utf-8",
    )

    return {
        "ledgerPath": str(ledger_path),
        "checkpointPath": str(checkpoint_path),
        "reportPath": str(report_path),
    }
