"""Ledger validation, markdown report rendering, and artifact emission."""

from __future__ import annotations

import calendar
import json
import re
from datetime import datetime, timezone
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

_MONTH_RE = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")

_REQUIRED_LEDGER_KEYS = (
    "schemaVersion",
    "month",
    "mode",
    "cutoff",
    "sourceSnapshot",
    "auditCoverage",
    "coverage",
    "parity",
    "reconciliation",
    "humanGatedHolds",
    "verdict",
)

_VERDICTS = ("pass", "pass-provisional", "held", "fail")


def validate_independent_verifications(ind_ver: Any) -> tuple[list[str], set[str]]:
    """Validate ``metaSweep.independentVerifications`` entries and collect verified targets."""
    errors: list[str] = []
    verified_targets: set[str] = set()
    if not isinstance(ind_ver, list):
        return ["metaSweep.independentVerifications must be a list"], verified_targets

    for idx, entry in enumerate(ind_ver):
        if not isinstance(entry, dict):
            errors.append(
                f"metaSweep.independentVerifications[{idx}] must be an object/dict"
            )
            continue
        target_id = entry.get("targetId")
        outcome = entry.get("outcome")
        receipt = entry.get("receipt")

        target_ok = isinstance(target_id, str) and bool(target_id.strip())
        outcome_ok = isinstance(outcome, str) and bool(outcome.strip())
        receipt_ok = isinstance(receipt, str) and bool(receipt.strip())

        if not target_ok:
            errors.append(
                f"metaSweep.independentVerifications[{idx}] requires non-empty string 'targetId'"
            )
        if not outcome_ok:
            errors.append(
                f"metaSweep.independentVerifications[{idx}] requires non-empty string 'outcome'"
            )
        if not receipt_ok:
            errors.append(
                f"metaSweep.independentVerifications[{idx}] requires non-empty string 'receipt'"
            )
        if target_ok and outcome_ok and receipt_ok:
            verified_targets.add(target_id.strip())

    return errors, verified_targets


def _has_missing_disposition_proof(coverage: dict[str, Any]) -> bool:
    records = coverage.get("records")
    if not isinstance(records, list):
        return False
    for rec in records:
        if not isinstance(rec, dict):
            return True
        if rec.get("disposition") != "missing-coverage":
            proof = rec.get("dispositionProof")
            if not isinstance(proof, str) or not proof.strip():
                return True
    return False


def _has_unapproved_challenger_or_hold_violation(reconciliation: dict[str, Any]) -> bool:
    for item in reconciliation.get("reconciledItems", []):
        if not isinstance(item, dict):
            continue
        is_contested = item.get("disposition") == "contested-no-penalty" or (
            (item.get("kind") == "challenger-lead" or item.get("category") == "challengerLeads")
            and not (item.get("approvedBy") and item.get("approvalRef") and item.get("verified") is True)
        )
        if is_contested and (
            item.get("canonicalPenaltyApplied") is True or item.get("autoApplied") is True
        ):
            return True
        if item.get("status") == "held" and item.get("autoApplied") is True:
            return True
    return False


def determine_verdict(
    cutoff: dict[str, Any],
    coverage: dict[str, Any],
    parity: dict[str, Any],
    reconciliation: dict[str, Any],
    source_snapshot: dict[str, Any] | None = None,
    audit_coverage: dict[str, Any] | None = None,
) -> str:
    """Compute fail-closed closeout verdict."""
    if (
        coverage.get("coverageComplete") is not True
        or bool(coverage.get("missingCoverage"))
        or coverage.get("malformedEvidenceCount", 0) > 0
        or bool(coverage.get("errors"))
        or _has_missing_disposition_proof(coverage)
        or parity.get("passed") is not True
        or bool(parity.get("mismatches"))
        or reconciliation.get("reconciliationComplete") is not True
        or bool(reconciliation.get("reconciliationErrors"))
        or (source_snapshot or {}).get("snapshotVerified") is not True
        or (audit_coverage or {}).get("complete") is not True
        or _has_unapproved_challenger_or_hold_violation(reconciliation)
    ):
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
            continue
        if rec.get("disposition") != "missing-coverage":
            proof = rec.get("dispositionProof")
            if not isinstance(proof, str) or not proof.strip():
                errors.append(
                    f"coverage.records[{idx}] ({rec.get('kind')}:{rec.get('id')}) "
                    "with non-missing disposition requires non-empty 'dispositionProof'"
                )

    if not isinstance(coverage["coverageComplete"], bool):
        errors.append("coverage.coverageComplete must be a boolean")
    elif coverage["coverageComplete"] is True:
        if missing_cov:
            errors.append("coverage.coverageComplete cannot be True with non-empty missingCoverage")
        if coverage.get("errors"):
            errors.append("coverage.coverageComplete cannot be True with non-empty errors")
        if named_missing > 0 or generic_missing > 0:
            errors.append("coverage.coverageComplete cannot be True when namedMissing or genericMissing > 0")
        if coverage.get("malformedEvidenceCount", 0) > 0:
            errors.append("coverage.coverageComplete cannot be True when malformedEvidenceCount > 0")
        if _has_missing_disposition_proof(coverage):
            errors.append(
                "coverage.coverageComplete cannot be True when any non-missing record lacks dispositionProof"
            )


def _validate_snapshot_section(snapshot: Any, errors: list[str]) -> None:
    if not isinstance(snapshot, dict):
        errors.append("sourceSnapshot must be an object")
        return
    source_sha = snapshot.get("sourceSha")
    if not isinstance(source_sha, str) or not source_sha.strip() or source_sha.strip() == "unknown":
        errors.append("sourceSnapshot.sourceSha must be a non-empty string (not 'unknown')")
    if not isinstance(snapshot.get("snapshotVerified"), bool):
        errors.append("sourceSnapshot.snapshotVerified must be a boolean")
    elif snapshot["snapshotVerified"] is True:
        if snapshot.get("snapshotErrors"):
            errors.append("sourceSnapshot.snapshotVerified cannot be True with snapshotErrors")
        if snapshot.get("dirtyCanonicalPaths"):
            errors.append("sourceSnapshot.snapshotVerified cannot be True with dirtyCanonicalPaths")
        if snapshot.get("isGitRepo") is True:
            head_sha = snapshot.get("headSha")
            if not isinstance(head_sha, str) or not head_sha.strip():
                errors.append("sourceSnapshot.snapshotVerified with isGitRepo=True requires non-empty headSha")


def _validate_audit_coverage_section(
    audit_cov: Any,
    errors: list[str],
    reconciliation: Any = None,
) -> None:
    if not isinstance(audit_cov, dict):
        errors.append("auditCoverage must be an object")
        return
    for bool_key in ("metaSweepComplete", "publicSurfaceVerified", "desktopCaptured", "mobileCaptured", "complete"):
        if not isinstance(audit_cov.get(bool_key), bool):
            errors.append(f"auditCoverage.{bool_key} must be a boolean")
    dims = audit_cov.get("dimensionsRun")
    if not isinstance(dims, int) or isinstance(dims, bool):
        errors.append("auditCoverage.dimensionsRun must be an integer")

    meta_sweep = audit_cov.get("metaSweep")
    if "metaSweep" in audit_cov and not isinstance(meta_sweep, dict):
        errors.append("auditCoverage.metaSweep must be an object")
    public_surface = audit_cov.get("publicSurfaceVerification")
    if "publicSurfaceVerification" in audit_cov and not isinstance(public_surface, dict):
        errors.append("auditCoverage.publicSurfaceVerification must be an object")

    verified_targets: set[str] = set()
    if audit_cov.get("metaSweepComplete") is True or audit_cov.get("complete") is True:
        if not isinstance(meta_sweep, dict):
            errors.append("auditCoverage.metaSweep must be a non-empty object when metaSweepComplete/complete is True")
        else:
            ms_dims = meta_sweep.get("dimensionsRun")
            if not isinstance(ms_dims, int) or isinstance(ms_dims, bool) or ms_dims != 13:
                errors.append("auditCoverage.metaSweep.dimensionsRun must equal 13")
            ms_receipt = meta_sweep.get("receipt")
            if not isinstance(ms_receipt, str) or not ms_receipt.strip():
                errors.append("auditCoverage.metaSweep.receipt must be a non-empty string")
            iv_errors, verified_targets = validate_independent_verifications(
                meta_sweep.get("independentVerifications")
            )
            errors.extend(f"auditCoverage.{e}" for e in iv_errors)

    if audit_cov.get("publicSurfaceVerified") is True or audit_cov.get("complete") is True:
        if not isinstance(public_surface, dict):
            errors.append(
                "auditCoverage.publicSurfaceVerification must be a non-empty object when publicSurfaceVerified/complete is True"
            )
        else:
            if public_surface.get("desktopCaptured") is not True:
                errors.append("auditCoverage.publicSurfaceVerification.desktopCaptured must be True")
            if public_surface.get("mobileCaptured") is not True:
                errors.append("auditCoverage.publicSurfaceVerification.mobileCaptured must be True")
            ps_receipt = public_surface.get("receipt")
            if not isinstance(ps_receipt, str) or not ps_receipt.strip():
                errors.append("auditCoverage.publicSurfaceVerification.receipt must be a non-empty string")

    if audit_cov.get("complete") is True:
        if audit_cov.get("metaSweepComplete") is not True or dims != 13:
            errors.append("auditCoverage.complete cannot be True without 13-dimension metaSweepComplete")
        if (
            audit_cov.get("publicSurfaceVerified") is not True
            or audit_cov.get("desktopCaptured") is not True
            or audit_cov.get("mobileCaptured") is not True
        ):
            errors.append("auditCoverage.complete cannot be True without desktop and mobile publicSurfaceVerified")
        if audit_cov.get("missing"):
            errors.append("auditCoverage.complete cannot be True with non-empty missing list")
        if isinstance(reconciliation, dict):
            for idx, item in enumerate(reconciliation.get("reconciledItems", [])):
                if not isinstance(item, dict):
                    continue
                is_material = (
                    item.get("kind") == "meta-finding"
                    or item.get("category") == "metaFindings"
                    or item.get("material") is True
                )
                if not is_material:
                    continue
                tid = str(item.get("targetId") or item.get("id") or "").strip()
                if not tid or tid not in verified_targets:
                    errors.append(
                        f"auditCoverage.complete cannot be True with unverified material finding "
                        f"reconciledItems[{idx}] ({tid or '<missing-targetId>'})"
                    )


def _validate_parity_section(parity: Any, errors: list[str]) -> None:
    if not isinstance(parity, dict) or not isinstance(parity.get("passed"), bool):
        errors.append("parity must be an object with boolean 'passed'")
        return

    mismatches = parity.get("mismatches")
    if not isinstance(mismatches, list):
        errors.append("parity.mismatches must be a list")
    else:
        for idx, mm in enumerate(mismatches):
            if not isinstance(mm, dict):
                errors.append(f"parity.mismatches[{idx}] must be an object/dict")
                continue
            for field in ("surface", "kind", "detail"):
                val = mm.get(field)
                if not isinstance(val, str) or not val.strip():
                    errors.append(
                        f"parity.mismatches[{idx}] requires non-empty string {field!r}"
                    )

    checked = parity.get("checkedSurfaces")
    if (
        not isinstance(checked, list)
        or len(checked) == 0
        or any(not isinstance(s, str) or not s.strip() for s in checked)
    ):
        errors.append("parity.checkedSurfaces must be a non-empty list of strings")

    if parity["passed"] is True and isinstance(mismatches, list) and mismatches:
        errors.append("parity.passed cannot be True with non-empty mismatches")
    if parity["passed"] is False and isinstance(mismatches, list) and not mismatches:
        errors.append("parity.passed cannot be False with empty mismatches")


def _validate_prior_runs_section(
    ledger: dict[str, Any],
    cutoff: Any,
    run_at: datetime | None,
    errors: list[str],
) -> None:
    prior_runs = ledger.get("priorRuns", [])
    if not isinstance(prior_runs, list):
        errors.append("priorRuns must be a list")
        return

    expected_month = ledger.get("month")
    prev_dt: datetime | None = None
    has_provisional_pass = False

    for idx, run in enumerate(prior_runs):
        if not isinstance(run, dict):
            errors.append(f"priorRuns[{idx}] must be an object/dict")
            continue
        if run.get("month") != expected_month:
            errors.append(
                f"priorRuns[{idx}] month mismatch: expected {expected_month!r}, got {run.get('month')!r}"
            )
        r_sha = run.get("sourceSha")
        if not isinstance(r_sha, str) or not r_sha.strip() or r_sha.strip() == "unknown":
            errors.append(f"priorRuns[{idx}] requires non-empty sourceSha (not 'unknown')")
        r_digest = run.get("inventoryDigest")
        if not isinstance(r_digest, str) or not r_digest.strip():
            errors.append(f"priorRuns[{idx}] requires non-empty inventoryDigest")
        if run.get("verdict") not in _VERDICTS:
            errors.append(f"priorRuns[{idx}] has invalid verdict {run.get('verdict')!r}")
        if run.get("cutoffStatus") not in CUTOFF_STATUSES:
            errors.append(f"priorRuns[{idx}] has invalid cutoffStatus {run.get('cutoffStatus')!r}")
        try:
            r_dt = parse_utc_timestamp(run.get("runAtUtc", ""))
            if prev_dt is not None and r_dt < prev_dt:
                errors.append(f"priorRuns[{idx}] runAtUtc is out of chronological order")
            if run_at is not None and r_dt > run_at:
                errors.append(f"priorRuns[{idx}] runAtUtc exceeds ledger cutoff.runAtUtc")
            prev_dt = r_dt
        except ValueError as exc:
            errors.append(f"priorRuns[{idx}] has invalid runAtUtc: {exc}")

        if (
            run.get("month") == expected_month
            and run.get("cutoffStatus") == "provisional"
            and run.get("verdict") == "pass-provisional"
        ):
            has_provisional_pass = True

    if isinstance(cutoff, dict) and cutoff.get("reconciledFromProvisional") is True:
        if not has_provisional_pass:
            errors.append(
                "cutoff.reconciledFromProvisional=True requires a 'pass-provisional' entry in priorRuns for the same month"
            )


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

    verdict = ledger["verdict"]
    if verdict not in _VERDICTS:
        errors.append(f"Invalid verdict {verdict!r}; expected one of {_VERDICTS}")

    cutoff = ledger["cutoff"]
    run_at: datetime | None = None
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

            month_match = _MONTH_RE.fullmatch(str(ledger.get("month", "")))
            if not month_match:
                errors.append(f"Invalid ledger month {ledger.get('month')!r}")
                month_end = cutoff_at
            else:
                yr = int(month_match.group(1))
                mo = int(month_match.group(2))
                last_day = calendar.monthrange(yr, mo)[1]
                expected_month_end = datetime(yr, mo, last_day, 23, 59, 59, tzinfo=timezone.utc)
                if "monthEndUtc" in cutoff:
                    month_end = parse_utc_timestamp(cutoff.get("monthEndUtc", ""))
                    if month_end != expected_month_end:
                        errors.append(
                            f"cutoff.monthEndUtc {cutoff.get('monthEndUtc')!r} does not match calendar end of {ledger['month']}"
                        )
                else:
                    month_end = expected_month_end

            if status == "final" and (run_at < month_end or run_at < cutoff_at):
                errors.append(
                    "cutoffStatus cannot be 'final' when runAtUtc < monthEndUtc or runAtUtc < cutoffUtc"
                )
            if status == "provisional" and run_at >= month_end and run_at >= cutoff_at:
                errors.append(
                    "cutoffStatus cannot be 'provisional' when runAtUtc >= monthEndUtc and runAtUtc >= cutoffUtc"
                )
        except ValueError as exc:
            errors.append(f"Invalid cutoff timestamp: {exc}")

    snapshot = ledger["sourceSnapshot"]
    _validate_snapshot_section(snapshot, errors)

    reconciliation = ledger["reconciliation"]
    audit_cov = ledger["auditCoverage"]
    _validate_audit_coverage_section(audit_cov, errors, reconciliation)

    coverage = ledger["coverage"]
    if not isinstance(coverage, dict):
        errors.append("coverage must be an object")
    else:
        _validate_coverage_section(coverage, errors)

    parity = ledger["parity"]
    _validate_parity_section(parity, errors)

    holds = ledger["humanGatedHolds"]
    if not isinstance(reconciliation, dict) or not isinstance(holds, list):
        errors.append("reconciliation must be an object and humanGatedHolds must be a list")
    else:
        if not isinstance(reconciliation.get("reconciliationComplete"), bool):
            errors.append("reconciliation.reconciliationComplete must be a boolean")
        elif reconciliation["reconciliationComplete"] is True and reconciliation.get("reconciliationErrors"):
            errors.append("reconciliation.reconciliationComplete cannot be True with reconciliationErrors")

        if not isinstance(reconciliation.get("reconciliationErrors", []), list):
            errors.append("reconciliation.reconciliationErrors must be a list")

        if reconciliation.get("monthProfile") == "quiet-no-change":
            inv_delta = reconciliation.get("inventoryDelta") or {}
            has_delta = any(
                bool(inv_delta.get(k))
                for k in (
                    "genericsAdded",
                    "genericsRemoved",
                    "genericsChanged",
                    "namedAdded",
                    "namedRemoved",
                    "namedChanged",
                    "rankChanges",
                    "evidenceDeltas",
                )
            )
            if (
                reconciliation.get("reconciliationComplete") is not True
                or inv_delta.get("baselineProvided") is not True
                or has_delta
                or bool(reconciliation.get("reconciledItems"))
                or bool(reconciliation.get("humanGatedHolds"))
                or bool(holds)
                or bool(reconciliation.get("challengerLeads"))
                or bool(reconciliation.get("approvedConsequences"))
            ):
                errors.append(
                    "monthProfile 'quiet-no-change' requires baselineProvided=True, reconciliationComplete=True, zero deltas, zero items, zero holds, and zero challengers"
                )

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

    _validate_prior_runs_section(ledger, cutoff, run_at, errors)

    if verdict in ("pass", "pass-provisional", "held"):
        if ledger.get("checkpointError"):
            errors.append(f"verdict {verdict!r} refused: checkpointError present")
        if isinstance(snapshot, dict) and snapshot.get("snapshotVerified") is not True:
            errors.append(f"verdict {verdict!r} refused: snapshotVerified is not True")
        if isinstance(audit_cov, dict) and audit_cov.get("complete") is not True:
            errors.append(f"verdict {verdict!r} refused: auditCoverage.complete is not True")
        if isinstance(coverage, dict):
            if coverage.get("coverageComplete") is not True:
                errors.append(f"verdict {verdict!r} refused: coverageComplete is not True")
            if coverage.get("missingCoverage"):
                errors.append(f"verdict {verdict!r} refused: missingCoverage is non-empty")
            if coverage.get("errors"):
                errors.append(f"verdict {verdict!r} refused: coverage.errors is non-empty")
            if coverage.get("malformedEvidenceCount", 0) > 0:
                errors.append(
                    f"verdict {verdict!r} refused: malformedEvidenceCount > 0"
                )
        if isinstance(parity, dict):
            if parity.get("passed") is not True:
                errors.append(f"verdict {verdict!r} refused: parity.passed is not True")
            if parity.get("mismatches"):
                errors.append(f"verdict {verdict!r} refused: parity.mismatches is non-empty")
        if isinstance(reconciliation, dict):
            if reconciliation.get("reconciliationComplete") is not True:
                errors.append(f"verdict {verdict!r} refused: reconciliationComplete is not True")
            if reconciliation.get("reconciliationErrors"):
                errors.append(f"verdict {verdict!r} refused: reconciliationErrors is non-empty")
            if _has_unapproved_challenger_or_hold_violation(reconciliation):
                errors.append(
                    f"verdict {verdict!r} refused: contested challenger penalty or auto-applied hold detected"
                )
        if verdict == "pass":
            if isinstance(cutoff, dict) and cutoff.get("cutoffStatus") != "final":
                errors.append("verdict 'pass' requires cutoffStatus == 'final'; use 'pass-provisional'")
            if holds or (isinstance(reconciliation, dict) and reconciliation.get("humanGatedHolds")):
                errors.append("verdict 'pass' refused when humanGatedHolds is non-empty; use 'held'")
        elif verdict == "pass-provisional":
            if isinstance(cutoff, dict) and cutoff.get("cutoffStatus") != "provisional":
                errors.append("verdict 'pass-provisional' requires cutoffStatus == 'provisional'")
        elif verdict == "held":
            if isinstance(cutoff, dict) and cutoff.get("cutoffStatus") != "final":
                errors.append("verdict 'held' requires cutoffStatus == 'final'")
            if not holds:
                errors.append("verdict 'held' requires non-empty humanGatedHolds")
            elif isinstance(reconciliation, dict) and holds != reconciliation.get("humanGatedHolds"):
                errors.append("verdict 'held' requires humanGatedHolds to match reconciliation.humanGatedHolds")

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
    audit_cov = ledger.get("auditCoverage") or {}
    holds = ledger["humanGatedHolds"]
    challengers = reconciliation.get("challengerLeads", [])
    approved = reconciliation.get("approvedConsequences", [])
    verdict = ledger["verdict"]

    source_sha = str(snapshot.get("sourceSha", "unknown"))
    is_fixture = bool(snapshot.get("fixtureSnapshot")) or source_sha.startswith("fixture-")
    is_provisional = cutoff["cutoffStatus"] == "provisional"
    date_str = cutoff["runAtUtc"][:10]
    base_title = (
        f"Gaia Monthly Closeout Report: {month} (Provisional)"
        if is_provisional
        else f"Gaia Monthly Closeout Report: {month}"
    )
    title = f"[NON-PRODUCTION FIXTURE SAMPLE] {base_title}" if is_fixture else base_title
    label = "Monthly Closeout (Provisional)" if is_provisional else "Monthly Closeout"
    summary = (
        f"Monthly closeout reconciliation for {month} covering "
        f"{coverage['namedReviewed']}/{coverage['namedTotal']} named skills and "
        f"{coverage['genericReviewed']}/{coverage['genericTotal']} generic nodes "
        f"with verdict {verdict}."
    )

    fixture_prefix = "**NON-PRODUCTION FIXTURE SAMPLE** — " if is_fixture else ""
    disp_counts: dict[str, int] = {d: 0 for d in RECORD_DISPOSITIONS}
    for rec in coverage.get("records", []):
        if isinstance(rec, dict):
            d = rec.get("disposition")
            if d in disp_counts:
                disp_counts[d] += 1

    meta_sweep = audit_cov.get("metaSweep") or {}
    public_surface = audit_cov.get("publicSurfaceVerification") or {}
    capture_kind = audit_cov.get("captureKind") or public_surface.get("captureKind")
    is_simulated_preview = capture_kind == "fixture-simulated" or is_fixture
    if is_simulated_preview:
        preview_mode_line = (
            "- Preview Mode: fixture-simulated (static JSON parity verified; no live browser capture)"
        )
        preview_status_line = (
            f"- Simulated Fixture Preview Flags (`gaia-preview` stub): "
            f"Verified=`{audit_cov.get('publicSurfaceVerified', False)}` | "
            f"DesktopFlag=`{audit_cov.get('desktopCaptured', False)}` | "
            f"MobileFlag=`{audit_cov.get('mobileCaptured', False)}` | "
            f"Receipt=`{public_surface.get('receipt', 'none')}`"
        )
    else:
        preview_mode_line = f"- Preview Mode: `{capture_kind or 'live-browser'}`"
        preview_status_line = (
            f"- Desktop & Mobile Preview Verification (`gaia-preview`): "
            f"Verified=`{audit_cov.get('publicSurfaceVerified', False)}` | "
            f"Desktop=`{audit_cov.get('desktopCaptured', False)}` | "
            f"Mobile=`{audit_cov.get('mobileCaptured', False)}` | "
            f"Receipt=`{public_surface.get('receipt', 'none')}`"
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
            f"{fixture_prefix}This report records the {cutoff['cutoffStatus']} monthly closeout for `{month}` "
            f"at source snapshot `{source_sha}` in `{ledger['mode']}` mode. "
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
            f"| Month End (UTC) | `{cutoff.get('monthEndUtc', cutoff['cutoffUtc'])}` |",
            f"| Cutoff (UTC) | `{cutoff['cutoffUtc']}` |",
            f"| Run At (UTC) | `{cutoff['runAtUtc']}` |",
            f"| Cutoff Status | `{cutoff['cutoffStatus']}` |",
            f"| Month Profile | `{reconciliation['monthProfile']}` |",
            f"| Snapshot Verified | `{snapshot.get('snapshotVerified')}` |",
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
            "## Audit & Public-Surface Coverage",
            "",
            (
                f"- 13-Dimension Meta Sweep (`gaia-meta-sweep`): "
                f"Complete=`{audit_cov.get('metaSweepComplete', False)}` | "
                f"Dimensions Run=`{audit_cov.get('dimensionsRun', 0)}/13` | "
                f"Receipt=`{meta_sweep.get('receipt', 'none')}` | "
                f"Independent Verifications=`{len(meta_sweep.get('independentVerifications') or [])}`"
            ),
            (
                f"- Per-Record Dispositions: "
                f"`reviewed-no-change`={disp_counts['reviewed-no-change']}, "
                f"`proposed-change`={disp_counts['proposed-change']}, "
                f"`blocked`={disp_counts['blocked']}, "
                f"`missing-coverage`={disp_counts['missing-coverage']}"
            ),
            preview_mode_line,
            preview_status_line,
        ]
    )

    if public_surface.get("previewUrl"):
        lines.append(f"- Preview URL: `{public_surface['previewUrl']}`")
    if public_surface.get("limitation"):
        lines.append(f"- Preview Limitation: {public_surface['limitation']}")

    audit_missing = audit_cov.get("missing") or []
    if audit_missing:
        lines.append("- Missing Audit/Preview Coverage:")
        for item in audit_missing:
            lines.append(f"  - {item}")

    lines.append("")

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
            f"- Baseline Provided: `{delta['baselineProvided']}` | Reconciliation Complete: `{reconciliation.get('reconciliationComplete')}`",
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

    repo_root_display = (
        snapshot.get("repoRootDisplay")
        or snapshot.get("repoRoot")
        or "."
    )
    out_dir_display = snapshot.get("outDirDisplay") or "<out-dir>"
    repro_parts = [
        "python3 -m scripts.monthly_closeout run",
        f"--month {month}",
        f"--repo-root {repo_root_display}",
        f"--out-dir {out_dir_display}",
        f"--mode {ledger['mode']}",
    ]
    if snapshot.get("baselineDisplay"):
        repro_parts.append(f"--baseline {snapshot['baselineDisplay']}")
    if snapshot.get("inputsDisplay"):
        repro_parts.append(f"--inputs {snapshot['inputsDisplay']}")
    repro_parts.append(f"--now {cutoff['runAtUtc']}")
    repro_parts.append(f"--source-sha {source_sha}")
    repro_cmd = " ".join(repro_parts)
    ledger_display = f"{out_dir_display.rstrip('/')}/closeout-ledger.json"

    generator_sha = snapshot.get("generatorRepoSha") or "unavailable"
    if is_fixture:
        snapshot_line = (
            f"- Fixture Snapshot Identifier: `{source_sha}` (non-production fixture; "
            f"Snapshot Verified: `{snapshot.get('snapshotVerified')}`)"
        )
    else:
        snapshot_line = (
            f"- Source SHA: `{source_sha}` (Snapshot Verified: `{snapshot.get('snapshotVerified')}`)"
        )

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
            snapshot_line,
            f"- Generator Code SHA: `{generator_sha}`",
            f"- Inventory Digest: `{coverage['inventoryDigest']}`",
            f"- Reproduction Command: `{repro_cmd}`",
            f"- Validate Ledger Command: `python3 -m scripts.monthly_closeout validate-ledger --ledger {ledger_display}`",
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
    *,
    write_checkpoint: bool = True,
) -> dict[str, str]:
    """Write closeout-ledger.json, checkpoint.json, and closeout-report.md."""
    target_dir = Path(out_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    ledger_path = target_dir / "closeout-ledger.json"
    checkpoint_path = target_dir / "checkpoint.json"
    report_path = target_dir / "closeout-report.md"

    ledger_path.write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")
    if write_checkpoint:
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
