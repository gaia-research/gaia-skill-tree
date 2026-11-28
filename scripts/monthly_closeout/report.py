"""Ledger validation, markdown report rendering, and artifact emission."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .schema import (
    ACTIVITY_CATEGORIES,
    ADVANCED_FINDING_STAGES,
    CUTOFF_STATUSES,
    HEX40_RE,
    HEX64_RE,
    HUMAN_GATED_BOUNDARIES,
    ITEM_STAGES,
    MODES,
    RANK_KINDS,
    RECOMMENDATION_CATEGORIES,
    RECORD_DISPOSITIONS,
    REQUIRED_PARITY_SURFACES,
    SCHEMA_VERSION,
    VALID_VERIFICATION_OUTCOMES,
    VERIFICATION_COMPLETED_OUTCOMES,
    VERIFICATION_PENDING_OUTCOMES,
    VERIFICATION_REJECTED_OUTCOMES,
    compute_inventory_digest,
    compute_month_end_utc,
    parse_utc_timestamp,
)

_MONTH_RE = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")
_REQUIRED_PARITY_SURFACES_SET = frozenset(REQUIRED_PARITY_SURFACES)
_REQUIRED_TELEMETRY_KEYS = (
    "queueThroughput",
    "prLatencyHours",
    "repeatedWorkCount",
    "failureHotspots",
    "agentFanoutCount",
    "tokensObserved",
    "durationSeconds",
)


def _is_nonneg_int(val: Any) -> bool:
    """Return True if val is a non-negative integer (excluding bool)."""
    return isinstance(val, int) and not isinstance(val, bool) and val >= 0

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


def validate_independent_verifications(
    ind_ver: Any,
) -> tuple[list[str], dict[tuple[str, str], dict[str, str]]]:
    """Validate ``metaSweep.independentVerifications`` and map completed ``(findingId, targetId)`` outcomes."""
    errors: list[str] = []
    completed_verifications: dict[tuple[str, str], dict[str, str]] = {}
    seen_pairs: set[tuple[str, str]] = set()
    seen_receipts: dict[str, tuple[str, str]] = {}
    if not isinstance(ind_ver, list):
        return ["metaSweep.independentVerifications must be a list"], completed_verifications

    for idx, entry in enumerate(ind_ver):
        if not isinstance(entry, dict):
            errors.append(
                f"metaSweep.independentVerifications[{idx}] must be an object/dict"
            )
            continue
        finding_id = entry.get("findingId")
        target_id = entry.get("targetId")
        outcome = entry.get("outcome")
        receipt = entry.get("receipt")

        finding_ok = isinstance(finding_id, str) and bool(finding_id.strip())
        target_ok = isinstance(target_id, str) and bool(target_id.strip())
        outcome_ok = isinstance(outcome, str) and bool(outcome.strip())
        receipt_ok = isinstance(receipt, str) and bool(receipt.strip())

        if not finding_ok:
            errors.append(
                f"metaSweep.independentVerifications[{idx}] requires non-empty string 'findingId'"
            )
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

        norm_outcome = outcome.strip().lower() if outcome_ok else ""
        if outcome_ok:
            if norm_outcome not in VALID_VERIFICATION_OUTCOMES:
                errors.append(
                    f"metaSweep.independentVerifications[{idx}] has invalid outcome {outcome.strip()!r}; "
                    f"expected one of {sorted(VALID_VERIFICATION_OUTCOMES)}"
                )
            elif norm_outcome in VERIFICATION_PENDING_OUTCOMES:
                fid_label = finding_id.strip() if finding_ok else "<missing-findingId>"
                errors.append(
                    f"metaSweep.independentVerifications[{idx}] ({fid_label}) has unresolved outcome {outcome.strip()!r}"
                )

        if finding_ok and target_ok and outcome_ok and receipt_ok:
            pair = (finding_id.strip(), target_id.strip())
            receipt_str = receipt.strip()
            if pair in seen_pairs:
                errors.append(
                    f"metaSweep.independentVerifications[{idx}] duplicate verification for {pair!r}"
                )
            elif receipt_str in seen_receipts:
                errors.append(
                    f"metaSweep.independentVerifications[{idx}] reuses receipt {receipt_str!r} "
                    f"already bound to {seen_receipts[receipt_str]!r}"
                )
            else:
                seen_pairs.add(pair)
                seen_receipts[receipt_str] = pair
                if norm_outcome in VERIFICATION_COMPLETED_OUTCOMES:
                    completed_verifications[pair] = {
                        "outcome": norm_outcome,
                        "receipt": receipt_str,
                    }

    return errors, completed_verifications


def validate_run_record(
    run: Any,
    expected_month: str,
    idx: int,
    errors: list[str],
    *,
    prefix: str = "priorRuns",
) -> datetime | None:
    """Validate a single checkpoint/prior run record including status/verdict/time consistency."""
    if not isinstance(run, dict):
        errors.append(f"{prefix}[{idx}] must be an object/dict")
        return None

    if run.get("month") != expected_month:
        errors.append(
            f"{prefix}[{idx}] month mismatch: expected {expected_month!r}, got {run.get('month')!r}"
        )
    r_sha = run.get("sourceSha")
    if not isinstance(r_sha, str) or not r_sha.strip() or r_sha.strip() == "unknown":
        errors.append(f"{prefix}[{idx}] requires non-empty sourceSha (not 'unknown')")
    r_digest = run.get("inventoryDigest")
    if not isinstance(r_digest, str) or not HEX64_RE.fullmatch(r_digest):
        errors.append(f"{prefix}[{idx}] requires 64-char hex inventoryDigest")

    verdict = run.get("verdict")
    if verdict not in _VERDICTS:
        errors.append(f"{prefix}[{idx}] has invalid verdict {verdict!r}")
    cutoff_status = run.get("cutoffStatus")
    if cutoff_status not in CUTOFF_STATUSES:
        errors.append(f"{prefix}[{idx}] has invalid cutoffStatus {cutoff_status!r}")

    r_dt: datetime | None = None
    try:
        r_dt = parse_utc_timestamp(run.get("runAtUtc", ""))
    except ValueError as exc:
        errors.append(f"{prefix}[{idx}] has invalid runAtUtc: {exc}")

    cutoff_dt: datetime | None = None
    if "cutoffUtc" not in run:
        errors.append(f"{prefix}[{idx}] missing required 'cutoffUtc'")
    else:
        try:
            cutoff_dt = parse_utc_timestamp(run.get("cutoffUtc", ""))
        except ValueError as exc:
            errors.append(f"{prefix}[{idx}] has invalid cutoffUtc: {exc}")

    month_match = _MONTH_RE.fullmatch(str(expected_month or ""))
    if month_match:
        yr = int(month_match.group(1))
        mo = int(month_match.group(2))
        month_end_dt = compute_month_end_utc(yr, mo)
        if cutoff_dt is not None and cutoff_dt < month_end_dt:
            errors.append(
                f"{prefix}[{idx}] cutoffUtc cannot precede monthEndUtc"
            )
        if r_dt is not None:
            effective_cutoff = (
                max(cutoff_dt, month_end_dt) if cutoff_dt is not None else month_end_dt
            )
            if r_dt < effective_cutoff and cutoff_status in CUTOFF_STATUSES and cutoff_status != "provisional":
                errors.append(
                    f"{prefix}[{idx}] cutoffStatus must be 'provisional' when runAtUtc < effective cutoffUtc"
                )
            if r_dt >= effective_cutoff and cutoff_status in CUTOFF_STATUSES and cutoff_status != "final":
                errors.append(
                    f"{prefix}[{idx}] cutoffStatus must be 'final' when runAtUtc >= effective cutoffUtc"
                )
    elif r_dt is not None and cutoff_dt is not None:
        if r_dt < cutoff_dt and cutoff_status in CUTOFF_STATUSES and cutoff_status != "provisional":
            errors.append(
                f"{prefix}[{idx}] cutoffStatus must be 'provisional' when runAtUtc < cutoffUtc"
            )
        if r_dt >= cutoff_dt and cutoff_status in CUTOFF_STATUSES and cutoff_status != "final":
            errors.append(
                f"{prefix}[{idx}] cutoffStatus must be 'final' when runAtUtc >= cutoffUtc"
            )

    if cutoff_status == "provisional" and verdict in _VERDICTS and verdict not in ("pass-provisional", "fail"):
        errors.append(
            f"{prefix}[{idx}] provisional run cannot have verdict {verdict!r}"
        )
    if cutoff_status == "final" and verdict in _VERDICTS and verdict == "pass-provisional":
        errors.append(
            f"{prefix}[{idx}] final run cannot have verdict 'pass-provisional'"
        )

    return r_dt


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
        has_approval = bool(
            str(item.get("approvedBy") or "").strip()
            and str(item.get("approvalRef") or "").strip()
        )
        is_contested = item.get("disposition") == "contested-no-penalty" or (
            (item.get("kind") == "challenger-lead" or item.get("category") == "challengerLeads")
            and not (has_approval and item.get("verified") is True)
        )
        if is_contested and (
            item.get("canonicalPenaltyApplied") is True or item.get("autoApplied") is True
        ):
            return True
        is_gated = (
            item.get("boundary") in HUMAN_GATED_BOUNDARIES
            or item.get("kind") in RANK_KINDS
        )
        if is_gated and not has_approval:
            if item.get("status") != "held" or item.get("autoApplied") is not False:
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
    mc = coverage.get("malformedEvidenceCount", 0)
    malformed_bad = not _is_nonneg_int(mc) or mc > 0
    if (
        coverage.get("coverageComplete") is not True
        or bool(coverage.get("missingCoverage"))
        or malformed_bad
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
        "suiteCount",
        "contributorCount",
        "evidenceRowTotal",
        "malformedEvidenceCount",
        "coverageComplete",
        "records",
        "missingCoverage",
    )
    missing_req = False
    for key in required_counts:
        if key not in coverage:
            errors.append(f"coverage missing required key {key!r}")
            missing_req = True
    if missing_req:
        return

    count_keys = (
        "namedTotal",
        "namedReviewed",
        "namedMissing",
        "genericTotal",
        "genericReviewed",
        "genericMissing",
        "malformedEvidenceCount",
        "duplicateEvidenceCount",
        "suiteCount",
        "contributorCount",
        "evidenceRowTotal",
    )
    invalid_count = False
    for key in count_keys:
        if key in coverage and not _is_nonneg_int(coverage[key]):
            errors.append(
                f"coverage.{key} must be a non-negative integer (got {coverage[key]!r})"
            )
            invalid_count = True
    if invalid_count:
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

    seen_kind_ids: set[tuple[str, str]] = set()
    seen_paths: set[str] = set()
    valid_records: list[dict[str, Any]] = []
    for idx, rec in enumerate(records):
        if not isinstance(rec, dict):
            errors.append(f"coverage.records[{idx}] must be an object")
            continue
        rec_kind = rec.get("kind")
        rec_id = rec.get("id")
        rec_path = rec.get("path")
        if rec_kind not in ("named", "generic"):
            errors.append(f"coverage.records[{idx}] has invalid kind {rec_kind!r}")
        if not isinstance(rec_id, str) or not rec_id.strip():
            errors.append(f"coverage.records[{idx}] requires non-empty string 'id'")
        if not isinstance(rec_path, str) or not rec_path.strip():
            errors.append(f"coverage.records[{idx}] requires non-empty string 'path'")
        if rec_kind in ("named", "generic") and isinstance(rec_id, str) and rec_id.strip():
            pair = (rec_kind, rec_id.strip())
            if pair in seen_kind_ids:
                errors.append(f"coverage.records[{idx}] duplicate record {pair!r}")
            else:
                seen_kind_ids.add(pair)
                valid_records.append(rec)
        if isinstance(rec_path, str) and rec_path.strip():
            norm_path = rec_path.strip()
            if norm_path in seen_paths:
                errors.append(f"coverage.records[{idx}] duplicate path {norm_path!r}")
            else:
                seen_paths.add(norm_path)
        if rec.get("disposition") not in RECORD_DISPOSITIONS:
            errors.append(f"coverage.records[{idx}] has invalid disposition")
            continue
        if not _is_nonneg_int(rec.get("evidenceCount")):
            errors.append(
                f"coverage.records[{idx}] ({rec.get('kind')}:{rec.get('id')}) "
                "requires non-negative integer 'evidenceCount'"
            )
        if rec.get("disposition") != "missing-coverage":
            proof = rec.get("dispositionProof")
            if not isinstance(proof, str) or not proof.strip():
                errors.append(
                    f"coverage.records[{idx}] ({rec.get('kind')}:{rec.get('id')}) "
                    "with non-missing disposition requires non-empty 'dispositionProof'"
                )

    if all(isinstance(r, dict) and _is_nonneg_int(r.get("evidenceCount")) for r in records):
        expected_ev_total = sum(r["evidenceCount"] for r in records)
        if coverage["evidenceRowTotal"] != expected_ev_total:
            errors.append(
                f"coverage.evidenceRowTotal ({coverage['evidenceRowTotal']}) != "
                f"sum of record evidenceCount ({expected_ev_total})"
            )

    expected_suite_count = sum(1 for r in named_records if r.get("isSuite") is True)
    if coverage["suiteCount"] != expected_suite_count:
        errors.append(
            f"coverage.suiteCount ({coverage['suiteCount']}) != "
            f"derived suite count ({expected_suite_count})"
        )

    expected_contrib_count = len(
        {
            r["contributor"].strip()
            for r in named_records
            if isinstance(r.get("contributor"), str) and r["contributor"].strip()
        }
    )
    if coverage["contributorCount"] != expected_contrib_count:
        errors.append(
            f"coverage.contributorCount ({coverage['contributorCount']}) != "
            f"derived contributor count ({expected_contrib_count})"
        )

    inv_digest = coverage.get("inventoryDigest")
    if not isinstance(inv_digest, str) or not HEX64_RE.fullmatch(inv_digest):
        errors.append("coverage.inventoryDigest must be a 64-char hex string")
    elif len(valid_records) == len(records):
        recomputed_digest = compute_inventory_digest(valid_records)
        if inv_digest != recomputed_digest:
            errors.append(
                f"coverage.inventoryDigest mismatch: expected {recomputed_digest}, got {inv_digest!r}"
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


def _validate_snapshot_section(
    snapshot: Any,
    coverage: Any,
    errors: list[str],
    cutoff: Any = None,
) -> None:
    if not isinstance(snapshot, dict):
        errors.append("sourceSnapshot must be an object")
        return
    source_sha = snapshot.get("sourceSha")
    if not isinstance(source_sha, str) or not source_sha.strip() or source_sha.strip() == "unknown":
        errors.append("sourceSnapshot.sourceSha must be a non-empty string (not 'unknown')")
    snap_digest = snapshot.get("inventoryDigest")
    if not isinstance(snap_digest, str) or not HEX64_RE.fullmatch(snap_digest):
        errors.append("sourceSnapshot.inventoryDigest must be a 64-char hex string")
    elif isinstance(coverage, dict) and isinstance(coverage.get("inventoryDigest"), str):
        if snap_digest != coverage["inventoryDigest"]:
            errors.append(
                f"sourceSnapshot.inventoryDigest ({snap_digest}) != coverage.inventoryDigest ({coverage['inventoryDigest']})"
            )

    is_git_repo = snapshot.get("isGitRepo")
    if not isinstance(is_git_repo, bool):
        errors.append("sourceSnapshot.isGitRepo must be a boolean")

    if not isinstance(snapshot.get("snapshotVerified"), bool):
        errors.append("sourceSnapshot.snapshotVerified must be a boolean")
    elif snapshot["snapshotVerified"] is True:
        if snapshot.get("snapshotErrors"):
            errors.append("sourceSnapshot.snapshotVerified cannot be True with snapshotErrors")
        if snapshot.get("dirtyCanonicalPaths"):
            errors.append("sourceSnapshot.snapshotVerified cannot be True with dirtyCanonicalPaths")
        if isinstance(cutoff, dict) and cutoff.get("clockOverrideApplied") is True and snapshot.get("fixtureSnapshot") is not True:
            errors.append("cutoff.clockOverrideApplied=True is only permitted on fixture snapshots")
        if is_git_repo is True:
            head_sha = snapshot.get("headSha")
            if not isinstance(head_sha, str) or not HEX40_RE.fullmatch(head_sha):
                errors.append(
                    "sourceSnapshot.snapshotVerified with isGitRepo=True requires 40-char hex headSha"
                )
            elif isinstance(source_sha, str) and source_sha.strip() != head_sha:
                errors.append(
                    "sourceSnapshot.snapshotVerified with isGitRepo=True requires sourceSha == headSha"
                )
            if snapshot.get("fixtureSnapshot") is True:
                errors.append(
                    "sourceSnapshot.snapshotVerified with isGitRepo=True cannot set fixtureSnapshot=True"
                )
            raw_commit_ts = snapshot.get("headCommitAtUtc")
            if not isinstance(raw_commit_ts, str) or not raw_commit_ts.strip():
                errors.append(
                    "sourceSnapshot.snapshotVerified with isGitRepo=True requires headCommitAtUtc"
                )
            else:
                try:
                    head_commit_dt = parse_utc_timestamp(raw_commit_ts)
                except ValueError as exc:
                    errors.append(f"sourceSnapshot.headCommitAtUtc invalid: {exc}")
                else:
                    if isinstance(cutoff, dict):
                        try:
                            cutoff_dt = parse_utc_timestamp(cutoff.get("cutoffUtc", ""))
                            run_dt = parse_utc_timestamp(cutoff.get("runAtUtc", ""))
                        except ValueError:
                            cutoff_dt = None
                            run_dt = None
                        if (
                            cutoff_dt is not None
                            and cutoff.get("cutoffStatus") == "final"
                            and head_commit_dt >= cutoff_dt
                        ):
                            errors.append(
                                "sourceSnapshot.headCommitAtUtc post-dates cutoffUtc on a final snapshot"
                            )
                        if run_dt is not None and head_commit_dt > run_dt:
                            errors.append(
                                "sourceSnapshot.headCommitAtUtc post-dates cutoff.runAtUtc"
                            )
        elif is_git_repo is False:
            if snapshot.get("fixtureSnapshot") is not True:
                errors.append(
                    "sourceSnapshot.snapshotVerified with isGitRepo=False requires fixtureSnapshot=True"
                )
            if not isinstance(source_sha, str) or not source_sha.strip().startswith("fixture-"):
                errors.append(
                    "sourceSnapshot.snapshotVerified with isGitRepo=False requires sourceSha starting with 'fixture-'"
                )
            gen_sha = snapshot.get("generatorRepoSha")
            if not isinstance(gen_sha, str) or not HEX40_RE.fullmatch(gen_sha):
                errors.append(
                    "sourceSnapshot.snapshotVerified with isGitRepo=False requires 40-char hex generatorRepoSha"
                )


def _validate_audit_coverage_section(
    audit_cov: Any,
    errors: list[str],
    reconciliation: Any = None,
    snapshot: Any = None,
    approved_consequences: Any = None,
) -> None:
    if not isinstance(audit_cov, dict):
        errors.append("auditCoverage must be an object")
        return
    for bool_key in ("metaSweepComplete", "publicSurfaceVerified", "desktopCaptured", "mobileCaptured", "complete"):
        if not isinstance(audit_cov.get(bool_key), bool):
            errors.append(f"auditCoverage.{bool_key} must be a boolean")
    dims = audit_cov.get("dimensionsRun")
    if not _is_nonneg_int(dims):
        errors.append("auditCoverage.dimensionsRun must be a non-negative integer")

    meta_sweep = audit_cov.get("metaSweep")
    if "metaSweep" in audit_cov and not isinstance(meta_sweep, dict):
        errors.append("auditCoverage.metaSweep must be an object")
    public_surface = audit_cov.get("publicSurfaceVerification")
    if "publicSurfaceVerification" in audit_cov and not isinstance(public_surface, dict):
        errors.append("auditCoverage.publicSurfaceVerification must be an object")

    completed_verifications: dict[tuple[str, str], dict[str, str]] = {}
    sweep_claimed = audit_cov.get("metaSweepComplete") is True or audit_cov.get("complete") is True
    if sweep_claimed:
        if not isinstance(meta_sweep, dict):
            errors.append("auditCoverage.metaSweep must be a non-empty object when metaSweepComplete/complete is True")
        else:
            ms_dims = meta_sweep.get("dimensionsRun")
            if not isinstance(ms_dims, int) or isinstance(ms_dims, bool) or ms_dims != 13:
                errors.append("auditCoverage.metaSweep.dimensionsRun must equal 13")
            ms_receipt = meta_sweep.get("receipt")
            if not isinstance(ms_receipt, str) or not ms_receipt.strip():
                errors.append("auditCoverage.metaSweep.receipt must be a non-empty string")
            iv_errors, completed_verifications = validate_independent_verifications(
                meta_sweep.get("independentVerifications")
            )
            errors.extend(f"auditCoverage.{e}" for e in iv_errors)

    is_fixture = isinstance(snapshot, dict) and snapshot.get("fixtureSnapshot") is True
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
            ps_capture_kind = public_surface.get("captureKind")
            if not is_fixture:
                if ps_capture_kind != "live-browser":
                    errors.append(
                        f"auditCoverage.publicSurfaceVerification.captureKind must be 'live-browser' on non-fixture runs (got {ps_capture_kind!r})"
                    )
            elif ps_capture_kind not in ("fixture-simulated", "live-browser"):
                errors.append(
                    f"auditCoverage.publicSurfaceVerification.captureKind must be 'fixture-simulated' or 'live-browser' on fixture runs (got {ps_capture_kind!r})"
                )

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

    if sweep_claimed:
        if isinstance(reconciliation, dict) and isinstance(reconciliation.get("reconciledItems"), list):
            used_pairs: set[tuple[str, str]] = set()
            used_receipts: set[str] = set()
            for idx, item in enumerate(reconciliation["reconciledItems"]):
                if not isinstance(item, dict):
                    continue
                is_material = (
                    item.get("kind") == "meta-finding"
                    or item.get("category") == "metaFindings"
                    or item.get("material") is True
                )
                fid = str(item.get("findingId") or "").strip()
                tid = str(item.get("targetId") or item.get("id") or "").strip()
                stage = item.get("stage")
                if is_material:
                    if not fid or not tid or (fid, tid) not in completed_verifications:
                        errors.append(
                            f"auditCoverage.complete cannot be True with unverified material finding "
                            f"reconciledItems[{idx}] ({fid or tid or '<missing-findingId>'})"
                        )
                        continue
                    ver = completed_verifications[(fid, tid)]
                    receipt = ver["receipt"]
                    outcome = ver["outcome"]
                    if (fid, tid) in used_pairs or receipt in used_receipts:
                        errors.append(
                            f"auditCoverage.complete cannot reuse independent verification receipt "
                            f"for reconciledItems[{idx}] ({fid})"
                        )
                        continue
                    used_pairs.add((fid, tid))
                    used_receipts.add(receipt)
                    if outcome in VERIFICATION_REJECTED_OUTCOMES and stage in ADVANCED_FINDING_STAGES:
                        errors.append(
                            f"rejected independent verification conflicts with claimed stage {stage!r} "
                            f"for reconciledItems[{idx}] ({fid})"
                        )
                elif fid and tid and (fid, tid) in completed_verifications:
                    outcome = completed_verifications[(fid, tid)]["outcome"]
                    if outcome in VERIFICATION_REJECTED_OUTCOMES and stage in ADVANCED_FINDING_STAGES:
                        errors.append(
                            f"rejected independent verification conflicts with claimed stage {stage!r} "
                            f"for reconciledItems[{idx}] ({fid})"
                        )

        app_lists: list[tuple[str, Any]] = []
        if isinstance(reconciliation, dict) and isinstance(reconciliation.get("approvedConsequences"), list):
            app_lists.append(("reconciliation.approvedConsequences", reconciliation["approvedConsequences"]))
        if isinstance(approved_consequences, list):
            app_lists.append(("approvedConsequences", approved_consequences))
        for label, app_items in app_lists:
            for idx, item in enumerate(app_items):
                if not isinstance(item, dict):
                    continue
                is_material = (
                    item.get("kind") == "meta-finding"
                    or item.get("category") == "metaFindings"
                    or item.get("material") is True
                )
                fid = str(item.get("findingId") or "").strip()
                tid = str(item.get("targetId") or item.get("id") or "").strip()
                stage = item.get("stage") or "approved-consequence"
                if is_material and (not fid or not tid or (fid, tid) not in completed_verifications):
                    errors.append(
                        f"auditCoverage.complete cannot be True with unverified material finding "
                        f"{label}[{idx}] ({fid or tid or '<missing-findingId>'})"
                    )
                    continue
                if fid and tid and (fid, tid) in completed_verifications:
                    outcome = completed_verifications[(fid, tid)]["outcome"]
                    if outcome in VERIFICATION_REJECTED_OUTCOMES:
                        errors.append(
                            f"rejected independent verification conflicts with claimed stage {stage!r} "
                            f"for {label}[{idx}] ({fid})"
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
    else:
        cleaned = [s.strip() for s in checked]
        checked_set = set(cleaned)
        if len(cleaned) != len(checked_set):
            errors.append("parity.checkedSurfaces must not contain duplicate surfaces")
        missing_surfaces = sorted(_REQUIRED_PARITY_SURFACES_SET - checked_set)
        if missing_surfaces:
            errors.append(
                "parity.checkedSurfaces missing required canonical surfaces: "
                + ", ".join(missing_surfaces)
            )
        extra_surfaces = sorted(checked_set - _REQUIRED_PARITY_SURFACES_SET)
        if extra_surfaces:
            errors.append(
                "parity.checkedSurfaces contains unsupported surfaces: "
                + ", ".join(extra_surfaces)
            )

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

    expected_month = str(ledger.get("month") or "")
    prev_dt: datetime | None = None
    has_provisional_pass = False

    for idx, run in enumerate(prior_runs):
        r_dt = validate_run_record(run, expected_month, idx, errors, prefix="priorRuns")
        if r_dt is not None:
            if prev_dt is not None and r_dt < prev_dt:
                errors.append(f"priorRuns[{idx}] runAtUtc is out of chronological order")
            if run_at is not None and r_dt > run_at:
                errors.append(f"priorRuns[{idx}] runAtUtc exceeds ledger cutoff.runAtUtc")
            prev_dt = r_dt

        if (
            isinstance(run, dict)
            and run.get("month") == expected_month
            and run.get("cutoffStatus") == "provisional"
            and run.get("verdict") == "pass-provisional"
        ):
            has_provisional_pass = True

    if isinstance(cutoff, dict) and cutoff.get("reconciledFromProvisional") is True:
        if not has_provisional_pass:
            errors.append(
                "cutoff.reconciledFromProvisional=True requires a 'pass-provisional' entry in priorRuns for the same month"
            )


def _validate_reconciliation_provenance_and_opt(
    reconciliation: dict[str, Any],
    errors: list[str],
    *,
    target_month: Any = None,
    window_start: datetime | None = None,
    run_at: datetime | None = None,
) -> None:
    """Validate baseline provenance, activity sources, and optimizationMetrics."""
    inv_delta = reconciliation.get("inventoryDelta")
    if not isinstance(inv_delta, dict) or not isinstance(inv_delta.get("baselineProvided"), bool):
        errors.append("reconciliation.inventoryDelta.baselineProvided must be a boolean")

    if reconciliation.get("reconciliationComplete") is True:
        if not isinstance(inv_delta, dict) or inv_delta.get("baselineProvided") is not True:
            errors.append(
                "reconciliation.reconciliationComplete cannot be True when baselineProvided is not True"
            )
        prov = reconciliation.get("baselineProvenance")
        if not isinstance(prov, dict):
            errors.append(
                "reconciliation.reconciliationComplete=True requires baselineProvenance object"
            )
        else:
            p_sha = prov.get("sourceSha")
            if not isinstance(p_sha, str) or not p_sha.strip() or p_sha.strip() == "unknown":
                errors.append(
                    "reconciliation.baselineProvenance.sourceSha must be a non-empty string (not 'unknown')"
                )
            raw_as_of = prov.get("asOfUtc")
            if not isinstance(raw_as_of, str) or not raw_as_of.strip():
                errors.append("reconciliation.baselineProvenance.asOfUtc is required")
            else:
                try:
                    as_of_dt = parse_utc_timestamp(raw_as_of)
                except ValueError as exc:
                    errors.append(f"reconciliation.baselineProvenance.asOfUtc invalid: {exc}")
                else:
                    if window_start is not None and as_of_dt > window_start:
                        errors.append(
                            f"reconciliation.baselineProvenance.asOfUtc ({raw_as_of.strip()}) "
                            "post-dates cutoff.windowStartUtc"
                        )
                    if run_at is not None and as_of_dt > run_at:
                        errors.append(
                            f"reconciliation.baselineProvenance.asOfUtc ({raw_as_of.strip()}) "
                            "post-dates cutoff.runAtUtc"
                        )
            p_month = prov.get("month")
            if not isinstance(p_month, str) or not _MONTH_RE.fullmatch(p_month.strip()):
                errors.append(
                    "reconciliation.baselineProvenance.month must be a valid YYYY-MM string"
                )
            elif (
                isinstance(target_month, str)
                and _MONTH_RE.fullmatch(target_month.strip())
                and p_month.strip() >= target_month.strip()
            ):
                errors.append(
                    f"reconciliation.baselineProvenance.month ({p_month.strip()!r}) "
                    f"must strictly precede target month {target_month.strip()!r}"
                )
            p_digest = prov.get("digest")
            if not isinstance(p_digest, str) or not HEX64_RE.fullmatch(p_digest):
                errors.append(
                    "reconciliation.baselineProvenance.digest must be a 64-char hex string"
                )

        act_sources = reconciliation.get("activitySources")
        if not isinstance(act_sources, dict):
            errors.append(
                "reconciliation.reconciliationComplete=True requires activitySources object"
            )
        else:
            for extra_key in sorted(str(k) for k in act_sources if k not in ACTIVITY_CATEGORIES):
                errors.append(
                    f"reconciliation.activitySources contains unexpected category {extra_key!r}"
                )
            for category in ACTIVITY_CATEGORIES:
                src_entry = act_sources.get(category)
                if not isinstance(src_entry, dict):
                    errors.append(
                        f"reconciliation.activitySources.{category} missing or not an object"
                    )
                    continue
                if src_entry.get("checked") is not True:
                    errors.append(
                        f"reconciliation.activitySources.{category}.checked must be True"
                    )
                raw_checked_at = src_entry.get("checkedAtUtc")
                if not isinstance(raw_checked_at, str) or not raw_checked_at.strip():
                    errors.append(
                        f"reconciliation.activitySources.{category}.checkedAtUtc is required"
                    )
                else:
                    try:
                        checked_dt = parse_utc_timestamp(raw_checked_at)
                    except ValueError as exc:
                        errors.append(
                            f"reconciliation.activitySources.{category}.checkedAtUtc invalid: {exc}"
                        )
                    else:
                        if window_start is not None and checked_dt < window_start:
                            errors.append(
                                f"reconciliation.activitySources.{category}.checkedAtUtc "
                                f"({raw_checked_at.strip()}) precedes cutoff.windowStartUtc"
                            )
                        if run_at is not None and checked_dt > run_at:
                            errors.append(
                                f"reconciliation.activitySources.{category}.checkedAtUtc "
                                f"({raw_checked_at.strip()}) post-dates cutoff.runAtUtc"
                            )
                src_receipt = src_entry.get("receipt")
                if not isinstance(src_receipt, str) or not src_receipt.strip():
                    errors.append(
                        f"reconciliation.activitySources.{category}.receipt must be a non-empty string"
                    )

    opt = reconciliation.get("optimizationMetrics")
    if not isinstance(opt, dict):
        errors.append("reconciliation.optimizationMetrics must be an object")
        return

    tel = opt.get("pipelineTelemetry")
    if not isinstance(tel, dict):
        errors.append("reconciliation.optimizationMetrics.pipelineTelemetry must be an object")
    else:
        for tel_key in _REQUIRED_TELEMETRY_KEYS:
            if tel_key not in tel:
                errors.append(
                    f"reconciliation.optimizationMetrics.pipelineTelemetry missing key {tel_key!r}"
                )
        if "failureHotspots" in tel and not isinstance(tel.get("failureHotspots"), list):
            errors.append(
                "reconciliation.optimizationMetrics.pipelineTelemetry.failureHotspots must be a list"
            )

    recs = opt.get("prioritizedRecommendations")
    if not isinstance(recs, list):
        errors.append(
            "reconciliation.optimizationMetrics.prioritizedRecommendations must be a list"
        )
    else:
        for idx, rec in enumerate(recs):
            if not isinstance(rec, dict):
                errors.append(
                    f"reconciliation.optimizationMetrics.prioritizedRecommendations[{idx}] must be an object"
                )
                continue
            for field in ("priority", "action", "detail"):
                val = rec.get(field)
                if not isinstance(val, str) or not val.strip():
                    errors.append(
                        f"reconciliation.optimizationMetrics.prioritizedRecommendations[{idx}] requires non-empty string {field!r}"
                    )
            cat = rec.get("category")
            if cat not in RECOMMENDATION_CATEGORIES:
                errors.append(
                    f"reconciliation.optimizationMetrics.prioritizedRecommendations[{idx}] has invalid category {cat!r}"
                )
            hg = rec.get("humanGated")
            if not isinstance(hg, bool):
                errors.append(
                    f"reconciliation.optimizationMetrics.prioritizedRecommendations[{idx}].humanGated must be a boolean"
                )
            elif cat == "safe-automation-refactor" and hg is not False:
                errors.append(
                    f"reconciliation.optimizationMetrics.prioritizedRecommendations[{idx}] safe-automation-refactor cannot set humanGated=True"
                )
            elif cat == "policy-or-schema-gate" and hg is not True:
                errors.append(
                    f"reconciliation.optimizationMetrics.prioritizedRecommendations[{idx}] policy-or-schema-gate must set humanGated=True"
                )

        has_signals = any(
            _is_nonneg_int(opt.get(k)) and opt[k] > 0
            for k in (
                "duplicateInputCount",
                "duplicateEvidenceCount",
                "malformedEvidenceCount",
                "missingCoverageCount",
                "holdsCount",
                "contestedChallengerCount",
            )
        ) or bool(reconciliation.get("reconciledItems"))
        if has_signals and len(recs) == 0:
            errors.append(
                "reconciliation.optimizationMetrics.prioritizedRecommendations cannot be empty when findings, duplicates, or holds exist"
            )


def _hold_identity(item: dict[str, Any]) -> tuple[Any, Any, Any, Any]:
    return (
        item.get("kind"),
        item.get("targetId"),
        item.get("boundary"),
        item.get("normalizedUrl") if "normalizedUrl" in item else item.get("url"),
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

    if ledger["schemaVersion"] != SCHEMA_VERSION:
        errors.append(
            f"Invalid schemaVersion {ledger['schemaVersion']!r}; expected {SCHEMA_VERSION!r}"
        )

    if ledger["mode"] not in MODES:
        errors.append(f"Invalid mode {ledger['mode']!r}; expected one of {MODES}")

    verdict = ledger["verdict"]
    if verdict not in _VERDICTS:
        errors.append(f"Invalid verdict {verdict!r}; expected one of {_VERDICTS}")

    cutoff = ledger["cutoff"]
    month_match = _MONTH_RE.fullmatch(str(ledger.get("month", "")))
    canonical_window_start: datetime | None = (
        datetime(
            int(month_match.group(1)),
            int(month_match.group(2)),
            1,
            0,
            0,
            0,
            tzinfo=timezone.utc,
        )
        if month_match
        else None
    )
    run_at: datetime | None = None
    if not isinstance(cutoff, dict):
        errors.append("cutoff must be an object")
    else:
        status = cutoff.get("cutoffStatus")
        if status not in CUTOFF_STATUSES:
            errors.append(f"Invalid cutoffStatus {status!r}")
        if "clockOverrideApplied" not in cutoff or not isinstance(
            cutoff.get("clockOverrideApplied"), bool
        ):
            errors.append("cutoff.clockOverrideApplied is required and must be a boolean")
        raw_wall = cutoff.get("actualWallClockUtc")
        if not isinstance(raw_wall, str) or not raw_wall.strip():
            errors.append(
                "cutoff.actualWallClockUtc is required and must be a non-empty RFC3339 UTC timestamp"
            )
        else:
            try:
                parse_utc_timestamp(raw_wall)
            except ValueError as exc:
                errors.append(f"Invalid cutoff.actualWallClockUtc: {exc}")
        try:
            window_start = parse_utc_timestamp(cutoff.get("windowStartUtc", ""))
            run_at = parse_utc_timestamp(cutoff.get("runAtUtc", ""))
            cutoff_at = parse_utc_timestamp(cutoff.get("cutoffUtc", ""))

            if not month_match:
                errors.append(f"Invalid ledger month {ledger.get('month')!r}")
                month_end = cutoff_at
            else:
                yr = int(month_match.group(1))
                mo = int(month_match.group(2))
                expected_window_start = datetime(yr, mo, 1, 0, 0, 0, tzinfo=timezone.utc)
                if window_start != expected_window_start:
                    errors.append(
                        f"cutoff.windowStartUtc {cutoff.get('windowStartUtc')!r} does not match canonical month start of {ledger['month']}"
                    )
                expected_month_end = compute_month_end_utc(yr, mo)
                if "monthEndUtc" in cutoff:
                    month_end = parse_utc_timestamp(cutoff.get("monthEndUtc", ""))
                    if month_end != expected_month_end:
                        errors.append(
                            f"cutoff.monthEndUtc {cutoff.get('monthEndUtc')!r} does not match exclusive next-month UTC boundary of {ledger['month']}"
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
    coverage = ledger["coverage"]
    if not isinstance(coverage, dict):
        errors.append("coverage must be an object")
    else:
        _validate_coverage_section(coverage, errors)

    _validate_snapshot_section(snapshot, coverage, errors, cutoff=cutoff)

    reconciliation = ledger["reconciliation"]
    audit_cov = ledger["auditCoverage"]
    _validate_audit_coverage_section(
        audit_cov,
        errors,
        reconciliation,
        snapshot,
        ledger.get("approvedConsequences"),
    )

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

        _validate_reconciliation_provenance_and_opt(
            reconciliation,
            errors,
            target_month=ledger.get("month"),
            window_start=canonical_window_start,
            run_at=run_at,
        )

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

        rec_holds = reconciliation.get("humanGatedHolds")
        if not isinstance(rec_holds, list):
            errors.append("reconciliation.humanGatedHolds must be a list")
            rec_hold_dicts: list[dict[str, Any]] = []
        else:
            rec_hold_dicts = [h for h in rec_holds if isinstance(h, dict)]
        dict_holds = [h for h in holds if isinstance(h, dict)]
        top_hold_identities = {_hold_identity(h) for h in dict_holds}
        rec_hold_identities = {_hold_identity(h) for h in rec_hold_dicts}

        reconciled_items = reconciliation.get("reconciledItems")
        if "reconciledItems" not in reconciliation or not isinstance(reconciled_items, list):
            errors.append("reconciliation.reconciledItems must be a list")
            reconciled_items = []

        held_in_reconciled: list[dict[str, Any]] = []
        for idx, item in enumerate(reconciled_items):
            if not isinstance(item, dict):
                errors.append(f"reconciledItems[{idx}] must be an object/dict")
                continue
            item_kind = item.get("kind")
            if not isinstance(item_kind, str) or not item_kind.strip():
                errors.append(f"reconciledItems[{idx}] requires non-empty string 'kind'")
            item_target = item.get("targetId")
            if not isinstance(item_target, str) or not item_target.strip():
                errors.append(f"reconciledItems[{idx}] requires non-empty string 'targetId'")
            stage = item.get("stage")
            if not isinstance(stage, str) or stage not in ITEM_STAGES:
                errors.append(f"reconciledItems[{idx}] has invalid stage {stage!r}")
            has_approval = bool(
                str(item.get("approvedBy") or "").strip()
                and str(item.get("approvalRef") or "").strip()
            )
            is_unapproved_challenger = (
                item.get("disposition") == "contested-no-penalty"
                or (
                    (item.get("kind") == "challenger-lead" or item.get("category") == "challengerLeads")
                    and not (has_approval and item.get("verified") is True)
                )
            )
            if is_unapproved_challenger and item.get("canonicalPenaltyApplied") is True:
                errors.append(
                    f"reconciledItems[{idx}] unapproved challenger has canonicalPenaltyApplied=True"
                )
            is_gated_boundary = (
                item.get("boundary") in HUMAN_GATED_BOUNDARIES
                or item.get("kind") in RANK_KINDS
            )
            if is_gated_boundary and not has_approval:
                if item.get("status") != "held":
                    errors.append(
                        f"reconciledItems[{idx}] unapproved human-gated item must have status 'held', got {item.get('status')!r}"
                    )
                if item.get("autoApplied") is not False:
                    errors.append(
                        f"reconciledItems[{idx}] unapproved human-gated item must have autoApplied=False"
                    )
                ident = _hold_identity(item)
                if ident not in top_hold_identities or ident not in rec_hold_identities:
                    errors.append(
                        f"reconciledItems[{idx}] unapproved human-gated item missing from humanGatedHolds/reconciliation.humanGatedHolds"
                    )
            if item.get("status") == "held":
                held_in_reconciled.append(item)

        if len(held_in_reconciled) != len(dict_holds) or [
            _hold_identity(h) for h in held_in_reconciled
        ] != [_hold_identity(h) for h in dict_holds]:
            errors.append(
                "humanGatedHolds must match held items in reconciliation.reconciledItems"
            )
        if holds != rec_holds:
            errors.append(
                "humanGatedHolds must match reconciliation.humanGatedHolds"
            )

    _validate_prior_runs_section(ledger, cutoff, run_at, errors)

    coverage_malformed_raw = coverage.get("malformedEvidenceCount", 0) if isinstance(coverage, dict) else 0
    coverage_malformed_bad = not _is_nonneg_int(coverage_malformed_raw) or coverage_malformed_raw > 0

    if verdict == "fail":
        has_actual_failure = (
            bool(ledger.get("checkpointError"))
            or (isinstance(snapshot, dict) and snapshot.get("snapshotVerified") is not True)
            or (isinstance(audit_cov, dict) and audit_cov.get("complete") is not True)
            or (
                isinstance(coverage, dict)
                and (
                    coverage.get("coverageComplete") is not True
                    or bool(coverage.get("missingCoverage"))
                    or bool(coverage.get("errors"))
                    or coverage_malformed_bad
                    or _has_missing_disposition_proof(coverage)
                )
            )
            or (
                isinstance(parity, dict)
                and (parity.get("passed") is not True or bool(parity.get("mismatches")))
            )
            or (
                isinstance(reconciliation, dict)
                and (
                    reconciliation.get("reconciliationComplete") is not True
                    or bool(reconciliation.get("reconciliationErrors"))
                    or _has_unapproved_challenger_or_hold_violation(reconciliation)
                )
            )
        )
        if not has_actual_failure:
            errors.append(
                "verdict 'fail' refused when all closeout gates passed"
            )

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
            if coverage_malformed_bad:
                errors.append(
                    f"verdict {verdict!r} refused: malformedEvidenceCount invalid or > 0"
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


def _render_inventory_change_lines(delta: dict[str, Any]) -> list[str]:
    """Render concrete inventory diff lines or '- None.' when unchanged."""
    lines: list[str] = ["### Inventory Changes", ""]
    generics_added = delta.get("genericsAdded") or []
    generics_removed = delta.get("genericsRemoved") or []
    generics_changed = delta.get("genericsChanged") or []
    named_added = delta.get("namedAdded") or []
    named_removed = delta.get("namedRemoved") or []
    named_changed = delta.get("namedChanged") or []
    rank_changes = delta.get("rankChanges") or []
    evidence_deltas = delta.get("evidenceDeltas") or []

    change_lines: list[str] = []
    for gid in generics_added:
        change_lines.append(f"- Generic Added: `{gid}`")
    for gid in generics_removed:
        change_lines.append(f"- Generic Removed: `{gid}`")
    for entry in generics_changed:
        if isinstance(entry, dict):
            fields = ", ".join(f"`{f}`" for f in (entry.get("changedFields") or [])) or "none"
            change_lines.append(f"- Generic Changed: `{entry.get('id') or 'unknown'}` (fields: {fields})")
        else:
            change_lines.append(f"- Generic Changed: {entry}")
    for nid in named_added:
        change_lines.append(f"- Named Skill Added: `{nid}`")
    for nid in named_removed:
        change_lines.append(f"- Named Skill Removed: `{nid}`")
    for entry in named_changed:
        if isinstance(entry, dict):
            fields = ", ".join(f"`{f}`" for f in (entry.get("changedFields") or [])) or "none"
            change_lines.append(f"- Named Skill Changed: `{entry.get('id') or 'unknown'}` (fields: {fields})")
        else:
            change_lines.append(f"- Named Skill Changed: {entry}")
    for rc in rank_changes:
        if isinstance(rc, dict):
            from_lvl = rc.get("fromLevel") or "unknown"
            to_lvl = rc.get("toLevel") or "unknown"
            change_lines.append(
                f"- Rank Change: `{rc.get('id') or 'unknown'}`: `{from_lvl}` -> `{to_lvl}`"
            )
        else:
            change_lines.append(f"- Rank Change: {rc}")
    for ed in evidence_deltas:
        if isinstance(ed, dict):
            ekind = ed.get("kind") or "skill"
            eid = ed.get("id") or "unknown"
            before_cnt = ed.get("beforeCount")
            after_cnt = ed.get("afterCount")
            added_urls = ed.get("addedUrls") or []
            removed_urls = ed.get("removedUrls") or []
            added_str = ", ".join(f"`{u}`" for u in added_urls) if added_urls else "none"
            removed_str = ", ".join(f"`{u}`" for u in removed_urls) if removed_urls else "none"
            detail = (
                f"- Evidence Delta (`{ekind}:{eid}`): count `{before_cnt}` -> `{after_cnt}`, "
                f"addedUrls=[{added_str}], removedUrls=[{removed_str}]"
            )
            if ed.get("notes"):
                detail += f", notes={ed['notes']}"
            change_lines.append(detail)
        else:
            change_lines.append(f"- Evidence Delta: {ed}")

    if not change_lines:
        lines.append("- None.")
    else:
        lines.extend(change_lines)
    lines.append("")
    return lines


def _render_reconciled_item_lines(items: list[Any]) -> list[str]:
    """Render concrete reconciled monthly activity items."""
    lines: list[str] = ["### Reconciled Monthly Items", ""]
    if not items:
        lines.append("- None.")
        lines.append("")
        return lines
    for item in items:
        if not isinstance(item, dict):
            lines.append(f"- {item}")
            continue
        target_id = item.get("targetId") or item.get("id") or "unknown"
        kind = item.get("kind") or "unknown"
        stage = item.get("stage") or "unknown"
        disposition = item.get("disposition") or item.get("status") or "none"
        parts = [f"`{target_id}` (`{kind}`)"]
        if item.get("findingId"):
            parts.append(f"findingId=`{item['findingId']}`")
        parts.append(f"stage=`{stage}`")
        parts.append(f"disposition=`{disposition}`")
        url_val = item.get("url") or item.get("normalizedUrl")
        if url_val:
            parts.append(f"url=`{url_val}`")
        note_val = item.get("notes") or item.get("summary")
        if note_val:
            parts.append(f"notes={note_val}")
        lines.append("- " + " | ".join(parts))
    lines.append("")
    return lines


def _render_approved_consequence_lines(approved: list[Any]) -> list[str]:
    """Render approved monthly consequences with human approval provenance."""
    lines: list[str] = ["### Approved Consequences", ""]
    if not approved:
        lines.append("- None.")
        lines.append("")
        return lines
    for item in approved:
        if not isinstance(item, dict):
            lines.append(f"- {item}")
            continue
        target_id = item.get("targetId") or item.get("id") or "unknown"
        kind = item.get("kind") or "unknown"
        stage = item.get("stage") or "unknown"
        approved_by = item.get("approvedBy") or "unknown"
        approval_ref = item.get("approvalRef") or "none"
        notes = item.get("notes") or item.get("summary") or "none"
        transition = (
            f" ({item['fromLevel']} -> {item['toLevel']})"
            if item.get("fromLevel") and item.get("toLevel")
            else ""
        )
        lines.append(
            f"- `{target_id}` (`{kind}`{transition}) | stage=`{stage}` | "
            f"approvedBy=`{approved_by}` | approvalRef=`{approval_ref}` | notes={notes}"
        )
    lines.append("")
    return lines


def render_markdown_report(
    ledger: dict[str, Any],
    *,
    validation_errors: list[str] | None = None,
) -> str:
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
    approved = ledger.get("approvedConsequences") or reconciliation.get("approvedConsequences") or []
    reconciled_items = reconciliation.get("reconciledItems") or []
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
    is_simulated_preview = capture_kind == "fixture-simulated" or (
        is_fixture and capture_kind != "live-browser"
    )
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
            f"| Actual Wall-Clock (UTC) | `{cutoff.get('actualWallClockUtc', cutoff['runAtUtc'])}` |",
            f"| Clock Override Applied | `{cutoff.get('clockOverrideApplied', False)}` |",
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

    ind_vers = meta_sweep.get("independentVerifications") if isinstance(meta_sweep, dict) else None
    if isinstance(ind_vers, list) and ind_vers:
        lines.extend(["", "### Independent Finding Verifications", ""])
        for iv in ind_vers:
            if not isinstance(iv, dict):
                lines.append(f"- {iv}")
                continue
            fid = iv.get("findingId") or "unknown"
            tid = iv.get("targetId") or "unknown"
            verifier = iv.get("verifier") or "unspecified"
            iv_status = iv.get("status") or iv.get("outcome") or "unknown"
            receipt = iv.get("receipt") or "none"
            lines.append(
                f"- `{fid}` (`{tid}`): verifier=`{verifier}`, status=`{iv_status}`, receipt=`{receipt}`"
            )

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
            f"- Baseline Provided: `{delta.get('baselineProvided', False)}` | Reconciliation Complete: `{reconciliation.get('reconciliationComplete')}`",
        ]
    )
    base_prov = reconciliation.get("baselineProvenance")
    if isinstance(base_prov, dict) and base_prov:
        p_month = base_prov.get("month") or "unknown"
        p_sha = base_prov.get("sourceSha") or "unknown"
        p_as_of = base_prov.get("asOfUtc") or "unknown"
        prov_line = (
            f"- Baseline Provenance: month=`{p_month}`, sourceSha=`{p_sha}`, "
            f"asOfUtc=`{p_as_of}`"
        )
        if base_prov.get("digest"):
            prov_line += f", digest=`{base_prov['digest']}`"
        lines.append(prov_line)

    lines.extend(
        [
            f"- Generics Added / Removed / Changed: {len(delta.get('genericsAdded') or [])} / {len(delta.get('genericsRemoved') or [])} / {len(delta.get('genericsChanged') or [])}",
            f"- Named Skills Added / Removed / Changed: {len(delta.get('namedAdded') or [])} / {len(delta.get('namedRemoved') or [])} / {len(delta.get('namedChanged') or [])}",
            f"- Rank Changes: {len(delta.get('rankChanges') or [])} | Evidence Deltas: {len(delta.get('evidenceDeltas') or [])}",
            f"- Reconciled Input Items: {len(reconciled_items)} (Deduplicated Inputs Dropped: {reconciliation.get('duplicateInputCount', 0)})",
            f"- Approved Consequences: {len(approved)}",
            "",
        ]
    )
    lines.extend(_render_inventory_change_lines(delta))
    lines.extend(_render_reconciled_item_lines(reconciled_items))
    lines.extend(_render_approved_consequence_lines(approved))
    lines.extend(
        [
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
    if is_fixture:
        repro_parts.append(f"--now {cutoff['runAtUtc']}")
    repro_parts.append(f"--source-sha {source_sha}")
    if is_fixture:
        repro_parts.append("--fixture")
    repro_cmd = " ".join(repro_parts)
    ledger_display = f"{out_dir_display.rstrip('/')}/closeout-ledger.json"

    effective_val_errors = (
        validation_errors if validation_errors is not None else validate_closeout_ledger(ledger)
    )
    run_exit_code = (
        1
        if (effective_val_errors or verdict == "fail" or ledger.get("checkpointError"))
        else 0
    )
    validate_status = (
        "PASS (exit 0)"
        if len(effective_val_errors) == 0
        else f"FAIL (exit 1; {len(effective_val_errors)} error(s))"
    )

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

    tel = opt.get("pipelineTelemetry") or {}
    hotspots = tel.get("failureHotspots") or []
    recs = opt.get("prioritizedRecommendations") or []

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
            f"| Approved Consequences | {opt.get('approvedConsequenceCount', len(approved))} |",
            "",
            "### Pipeline Telemetry & Hotspots",
            "",
            "| Signal | Value |",
            "|---|---|",
            f"| Queue Throughput | `{tel.get('queueThroughput', 'not-observed')}` |",
            f"| PR Latency (Hours) | `{tel.get('prLatencyHours', 'not-observed')}` |",
            f"| Repeated Work Count | `{tel.get('repeatedWorkCount', opt['duplicateInputCount'] + opt['duplicateEvidenceCount'])}` |",
            f"| Agent Fanout Count | `{tel.get('agentFanoutCount', 'not-observed')}` |",
            f"| Tokens Observed | `{tel.get('tokensObserved', 'not-observed')}` |",
            f"| Duration (Seconds) | `{tel.get('durationSeconds', 'not-observed')}` |",
            f"| Failure Hotspots | {', '.join(f'`{h}`' for h in hotspots) if hotspots else '`none`'} |",
            "",
            "### Prioritized Optimization Recommendations",
            "",
        ]
    )

    if recs:
        for rec in recs:
            lines.append(
                f"- **[{rec.get('priority', 'P2')}] `{rec.get('category', 'safe-automation-refactor')}`** "
                f"(`humanGated={rec.get('humanGated')}`): **{rec.get('action', '')}** — {rec.get('detail', '')}"
            )
    else:
        lines.append("- None.")

    lines.extend(
        [
            "",
            "## Commands, SHAs & Known Limits",
            "",
            snapshot_line,
        ]
    )
    if snapshot.get("headCommitAtUtc"):
        lines.append(f"- Head Commit Timestamp (UTC): `{snapshot['headCommitAtUtc']}`")
    lines.extend(
        [
            f"- Generator Code SHA: `{generator_sha}`",
            f"- Inventory Digest: `{coverage['inventoryDigest']}`",
            f"- Actual Wall-Clock (UTC): `{cutoff.get('actualWallClockUtc', cutoff['runAtUtc'])}` | Clock Override Applied: `{cutoff.get('clockOverrideApplied', False)}`",
            f"- Reproduction Command: `{repro_cmd}` (Result: `verdict={verdict}`, `cutoffStatus={cutoff['cutoffStatus']}`, `exit={run_exit_code}`)",
            f"- Validate Ledger Command: `python3 -m scripts.monthly_closeout validate-ledger --ledger {ledger_display}` (Result: `{validate_status}`)",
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
