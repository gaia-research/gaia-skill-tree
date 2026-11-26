"""Differential inventory and Yggdrasil IV reconciliation for monthly closeout."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from .schema import (
    ACTIVITY_CATEGORIES,
    HEX64_RE,
    HUMAN_GATED_BOUNDARIES,
    ITEM_STAGES,
    RANK_KINDS,
    compute_finding_id,
    compute_inventory_digest,
    compute_snapshot_digest,
    format_utc_timestamp,
    normalize_url,
    parse_utc_timestamp,
)

_MONTH_RE = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")
_RANK_KINDS = RANK_KINDS
_DICT_INPUT_KEYS = (
    "dispositions",
    "metaSweep",
    "publicSurfaceVerification",
    "activitySources",
    "optimizationTelemetry",
)
_INPUT_CATEGORY_DEFAULTS: dict[str, tuple[str, str]] = {
    "upstreamUpdates": ("upstream-update", "observation"),
    "challengerLeads": ("challenger-lead", "candidate-lead"),
    "metaFindings": ("meta-finding", "verified-finding"),
    "intakeQueue": ("intake-item", "candidate-lead"),
    "issuesAndPrs": ("issue-or-pr", "observation"),
    "stewardReceipts": ("steward-receipt", "observation"),
}
_ALLOWED_INPUT_KEYS = frozenset(_DICT_INPUT_KEYS) | frozenset(_INPUT_CATEGORY_DEFAULTS)
_PROVENANCE_FIELDS = ("url", "source", "notes", "receipt", "approvalRef")
_EXPLICIT_FID_SUBSTANTIVE_FIELDS = (
    "kind",
    "targetId",
    "normalizedUrl",
    "notes",
    "boundary",
    "approvedBy",
    "approvalRef",
    "disposition",
    "verified",
    "stage",
    "status",
    "material",
)
_DEDUPE_SUBSTANTIVE_FIELDS = (
    "notes",
    "approvedBy",
    "approvalRef",
    "boundary",
    "fromLevel",
    "toLevel",
    "disposition",
    "verified",
    "stage",
    "status",
    "material",
    "findingId",
)
_STRING_SUBSTANTIVE_FIELDS = frozenset(
    {
        "kind",
        "targetId",
        "normalizedUrl",
        "notes",
        "boundary",
        "approvedBy",
        "approvalRef",
        "fromLevel",
        "toLevel",
        "disposition",
        "stage",
        "status",
        "findingId",
    }
)


def substantive_field_value(item: dict[str, Any], field: str) -> Any:
    """Return a canonical value for substantive conflict comparisons."""
    val = item.get(field)
    if field in _STRING_SUBSTANTIVE_FIELDS:
        if isinstance(val, str):
            return val.strip()
        return "" if val is None else val
    return val


def items_differ_substantively(
    left: dict[str, Any],
    right: dict[str, Any],
    fields: tuple[str, ...],
) -> bool:
    """Return True if two normalized items differ in any specified substantive field."""
    return any(
        substantive_field_value(left, field) != substantive_field_value(right, field)
        for field in fields
    )


def _snapshot_from_coverage(coverage_manifest: dict[str, Any]) -> dict[str, dict[str, dict[str, Any]]]:
    generics: dict[str, dict[str, Any]] = {}
    named_skills: dict[str, dict[str, Any]] = {}
    for rec in coverage_manifest.get("records", []):
        if rec.get("kind") == "generic":
            generics[rec["id"]] = {
                "id": rec["id"],
                "type": rec.get("type"),
                "prerequisites": list(rec.get("prerequisites", [])),
                "evidenceCount": rec.get("evidenceCount", 0),
                "evidenceUrls": list(rec.get("evidenceUrls", [])),
                "evidenceDigest": rec.get("evidenceDigest"),
                "contentDigest": rec.get("contentDigest"),
            }
        elif rec.get("kind") == "named":
            named_skills[rec["id"]] = {
                "id": rec["id"],
                "contributor": rec.get("contributor"),
                "genericSkillRef": rec.get("genericSkillRef"),
                "level": rec.get("level"),
                "status": rec.get("status"),
                "suiteComponents": list(rec.get("suiteComponents", [])),
                "links": dict(rec.get("links") or {}),
                "evidenceCount": rec.get("evidenceCount", 0),
                "evidenceUrls": list(rec.get("evidenceUrls", [])),
                "evidenceDigest": rec.get("evidenceDigest"),
                "contentDigest": rec.get("contentDigest"),
            }
    return {"generics": generics, "namedSkills": named_skills}


def _validate_records_list(records: Any, label: str) -> str | None:
    if not isinstance(records, list):
        return f"{label} must be a list of record objects"
    seen: set[tuple[str, str]] = set()
    for idx, rec in enumerate(records):
        if not isinstance(rec, dict):
            return f"{label}[{idx}] must be an object/dict"
        kind = rec.get("kind")
        if kind not in ("generic", "named"):
            return f"{label}[{idx}] has invalid kind {kind!r}"
        rec_id = rec.get("id")
        if not isinstance(rec_id, str) or not rec_id.strip():
            return f"{label}[{idx}] missing non-empty string 'id'"
        key = (kind, rec_id.strip())
        if key in seen:
            return f"{label}[{idx}] duplicate record ({kind}, {rec_id.strip()!r})"
        seen.add(key)
    return None


def _validate_snapshot_mapping(mapping: Any, label: str) -> str | None:
    if not isinstance(mapping, dict):
        return f"baseline.{label} must be an object/dict"
    for key, val in mapping.items():
        if not isinstance(key, str) or not key.strip() or not isinstance(val, dict):
            return f"baseline.{label}[{key!r}] must map a non-empty ID to an object/dict"
    return None


def _extract_baseline_provenance(
    baseline: dict[str, Any],
    *,
    target_month: str | None = None,
    window_start_dt: datetime | None = None,
    month_end_dt: datetime | None = None,
    now_dt: datetime | None = None,
) -> tuple[dict[str, str] | None, list[str]]:
    """Validate and extract temporal provenance from a baseline snapshot."""
    errors: list[str] = []

    raw_sha = baseline.get("sourceSha")
    if raw_sha is None and isinstance(baseline.get("sourceSnapshot"), dict):
        raw_sha = baseline["sourceSnapshot"].get("sourceSha")
    source_sha = ""
    if not isinstance(raw_sha, str) or not raw_sha.strip() or raw_sha.strip() == "unknown":
        errors.append("baseline requires non-empty sourceSha (not 'unknown')")
    else:
        source_sha = raw_sha.strip()

    raw_as_of = baseline.get("asOfUtc")
    if raw_as_of is None:
        raw_as_of = baseline.get("snapshotAtUtc")
    if raw_as_of is None and isinstance(baseline.get("sourceSnapshot"), dict):
        raw_as_of = baseline["sourceSnapshot"].get("headCommitAtUtc")
    if raw_as_of is None and isinstance(baseline.get("cutoff"), dict):
        raw_as_of = baseline["cutoff"].get("monthEndUtc")
    if raw_as_of is None and isinstance(baseline.get("cutoff"), dict):
        raw_as_of = baseline["cutoff"].get("runAtUtc")
    as_of_utc = ""
    if not isinstance(raw_as_of, str) or not raw_as_of.strip():
        errors.append("baseline requires strict RFC3339 UTC timestamp 'asOfUtc' or 'snapshotAtUtc'")
    else:
        try:
            as_of_dt = parse_utc_timestamp(raw_as_of)
        except ValueError as exc:
            errors.append(f"baseline asOfUtc invalid: {exc}")
        else:
            as_of_utc = format_utc_timestamp(as_of_dt)
            if window_start_dt is not None and as_of_dt > window_start_dt:
                errors.append(
                    f"baseline asOfUtc ({as_of_utc}) post-dates target windowStartUtc ({format_utc_timestamp(window_start_dt)})"
                )
            if month_end_dt is not None and as_of_dt > month_end_dt:
                errors.append(
                    f"baseline asOfUtc ({as_of_utc}) post-dates monthEndUtc ({format_utc_timestamp(month_end_dt)})"
                )
            effective_now = now_dt or datetime.now(timezone.utc)
            if as_of_dt > effective_now:
                errors.append(
                    f"baseline asOfUtc ({as_of_utc}) cannot be in the future relative to {format_utc_timestamp(effective_now)}"
                )

    raw_month = baseline.get("month")
    baseline_month = ""
    if not isinstance(raw_month, str) or not _MONTH_RE.fullmatch(raw_month.strip()):
        errors.append("baseline requires valid 'month' in YYYY-MM format")
    else:
        baseline_month = raw_month.strip()
        if target_month and baseline_month >= target_month:
            errors.append(
                f"baseline month {baseline_month!r} must strictly precede target month {target_month!r}"
            )

    if errors:
        return None, errors
    return {
        "sourceSha": source_sha,
        "asOfUtc": as_of_utc,
        "month": baseline_month,
    }, []


def _extract_baseline_snapshot(
    baseline: Any,
    *,
    target_month: str | None = None,
    window_start_dt: datetime | None = None,
    month_end_dt: datetime | None = None,
    now_dt: datetime | None = None,
) -> tuple[
    dict[str, dict[str, dict[str, Any]]] | None,
    bool,
    list[str],
    str,
    dict[str, str] | None,
]:
    """Validate and extract baseline snapshot and temporal provenance.

    Returns ``(snapshot, baseline_provided, errors, status, provenance)`` where
    status is ``'missing'``, ``'invalid'``, or ``'valid'``.
    """
    if baseline is None:
        return None, False, ["missing baseline snapshot"], "missing", None
    if not isinstance(baseline, dict):
        return None, False, ["baseline must be a JSON object/dict"], "invalid", None

    prov, prov_errors = _extract_baseline_provenance(
        baseline,
        target_month=target_month,
        window_start_dt=window_start_dt,
        month_end_dt=month_end_dt,
        now_dt=now_dt,
    )

    struct_errors: list[str] = []
    snap: dict[str, dict[str, dict[str, Any]]] | None = None
    verified_digest = ""

    if "coverage" in baseline:
        cov = baseline["coverage"]
        if not isinstance(cov, dict):
            struct_errors.append("baseline.coverage must be an object/dict")
        else:
            err = _validate_records_list(cov.get("records"), "baseline.coverage.records")
            if err:
                struct_errors.append(err)
            else:
                recomputed = compute_inventory_digest(cov["records"])
                claimed = cov.get("inventoryDigest") if "inventoryDigest" in cov else baseline.get("inventoryDigest")
                if not isinstance(claimed, str) or not HEX64_RE.fullmatch(claimed):
                    struct_errors.append("baseline.coverage requires valid 64-char hex inventoryDigest")
                elif claimed != recomputed:
                    struct_errors.append(
                        f"baseline.coverage.inventoryDigest mismatch: expected {recomputed}, got {claimed!r}"
                    )
                snap_section = baseline.get("sourceSnapshot")
                if isinstance(snap_section, dict) and "inventoryDigest" in snap_section:
                    snap_digest = snap_section.get("inventoryDigest")
                    if not isinstance(snap_digest, str) or snap_digest != recomputed:
                        struct_errors.append(
                            f"baseline.sourceSnapshot.inventoryDigest mismatch: expected {recomputed}, got {snap_digest!r}"
                        )
                if not struct_errors:
                    snap = _snapshot_from_coverage(cov)
                    verified_digest = recomputed

    elif "records" in baseline:
        err = _validate_records_list(baseline.get("records"), "baseline.records")
        if err:
            struct_errors.append(err)
        else:
            recomputed = compute_inventory_digest(baseline["records"])
            claimed = baseline.get("inventoryDigest")
            if not isinstance(claimed, str) or not HEX64_RE.fullmatch(claimed):
                struct_errors.append("baseline.records requires valid 64-char hex inventoryDigest")
            elif claimed != recomputed:
                struct_errors.append(
                    f"baseline.inventoryDigest mismatch: expected {recomputed}, got {claimed!r}"
                )
            if not struct_errors:
                snap = _snapshot_from_coverage(baseline)
                verified_digest = recomputed

    elif "generics" in baseline or "namedSkills" in baseline:
        gen_err = _validate_snapshot_mapping(baseline.get("generics"), "generics")
        if gen_err:
            struct_errors.append(gen_err)
        named_err = _validate_snapshot_mapping(baseline.get("namedSkills"), "namedSkills")
        if named_err:
            struct_errors.append(named_err)
        if not struct_errors:
            candidate_snap = {
                "generics": dict(baseline["generics"]),
                "namedSkills": dict(baseline["namedSkills"]),
            }
            recomputed = compute_snapshot_digest(candidate_snap)
            has_digest_key = "snapshotDigest" in baseline or "inventoryDigest" in baseline
            if not has_digest_key:
                struct_errors.append("baseline requires 'snapshotDigest' or 'inventoryDigest'")
            for digest_key in ("snapshotDigest", "inventoryDigest"):
                if digest_key in baseline:
                    claimed = baseline.get(digest_key)
                    if not isinstance(claimed, str) or not HEX64_RE.fullmatch(claimed):
                        struct_errors.append(
                            f"baseline.{digest_key} must be a valid 64-char hex digest"
                        )
                    elif claimed != recomputed:
                        struct_errors.append(
                            f"baseline.{digest_key} mismatch: expected {recomputed}, got {claimed!r}"
                        )
            if not struct_errors:
                snap = candidate_snap
                verified_digest = recomputed

    else:
        struct_errors.append(
            "baseline lacks valid 'coverage', 'records', or 'generics'/'namedSkills' mappings"
        )

    all_errors = [*struct_errors, *prov_errors]
    if all_errors or snap is None or prov is None:
        return None, False, all_errors, "invalid", None

    provenance = {**prov, "digest": verified_digest}
    return snap, True, [], "valid", provenance


def _diff_inventory(
    current: dict[str, dict[str, dict[str, Any]]],
    baseline_snap: dict[str, dict[str, dict[str, Any]]] | None,
) -> dict[str, Any]:
    if baseline_snap is None:
        return {
            "baselineProvided": False,
            "genericsAdded": [],
            "genericsRemoved": [],
            "genericsChanged": [],
            "namedAdded": [],
            "namedRemoved": [],
            "namedChanged": [],
            "rankChanges": [],
            "evidenceDeltas": [],
        }

    cur_gen = current["generics"]
    base_gen = baseline_snap["generics"]
    cur_named = current["namedSkills"]
    base_named = baseline_snap["namedSkills"]

    generics_added = sorted(set(cur_gen) - set(base_gen))
    generics_removed = sorted(set(base_gen) - set(cur_gen))
    generics_changed: list[dict[str, Any]] = []
    evidence_deltas: list[dict[str, Any]] = []

    for gid in sorted(set(cur_gen) & set(base_gen)):
        cur = cur_gen[gid]
        old = base_gen[gid]
        diffs: list[str] = []
        if cur.get("type") != old.get("type"):
            diffs.append("type")
        if cur.get("prerequisites", []) != old.get("prerequisites", []):
            diffs.append("prerequisites")
        cur_urls = set(cur.get("evidenceUrls", []))
        old_urls = set(old.get("evidenceUrls", []))
        if (
            cur_urls != old_urls
            or cur.get("evidenceCount", 0) != old.get("evidenceCount", 0)
            or cur.get("evidenceDigest") != old.get("evidenceDigest")
        ):
            diffs.append("evidence")
            evidence_deltas.append(
                {
                    "kind": "generic",
                    "id": gid,
                    "beforeCount": old.get("evidenceCount", 0),
                    "afterCount": cur.get("evidenceCount", 0),
                    "addedUrls": sorted(cur_urls - old_urls),
                    "removedUrls": sorted(old_urls - cur_urls),
                    "beforeDigest": old.get("evidenceDigest"),
                    "afterDigest": cur.get("evidenceDigest"),
                }
            )
        if cur.get("contentDigest") != old.get("contentDigest"):
            diffs.append("content")
        if diffs:
            generics_changed.append({"id": gid, "changedFields": diffs})

    named_added = sorted(set(cur_named) - set(base_named))
    named_removed = sorted(set(base_named) - set(cur_named))
    named_changed: list[dict[str, Any]] = []
    rank_changes: list[dict[str, Any]] = []

    for nid in sorted(set(cur_named) & set(base_named)):
        cur = cur_named[nid]
        old = base_named[nid]
        diffs = []
        if cur.get("genericSkillRef") != old.get("genericSkillRef"):
            diffs.append("genericSkillRef")
        if cur.get("status") != old.get("status"):
            diffs.append("status")
        if cur.get("suiteComponents", []) != old.get("suiteComponents", []):
            diffs.append("suiteComponents")
        if cur.get("level") != old.get("level"):
            diffs.append("level")
            rank_changes.append(
                {
                    "id": nid,
                    "fromLevel": old.get("level"),
                    "toLevel": cur.get("level"),
                }
            )
        cur_urls = set(cur.get("evidenceUrls", []))
        old_urls = set(old.get("evidenceUrls", []))
        if (
            cur_urls != old_urls
            or cur.get("evidenceCount", 0) != old.get("evidenceCount", 0)
            or cur.get("evidenceDigest") != old.get("evidenceDigest")
        ):
            diffs.append("evidence")
            evidence_deltas.append(
                {
                    "kind": "named",
                    "id": nid,
                    "beforeCount": old.get("evidenceCount", 0),
                    "afterCount": cur.get("evidenceCount", 0),
                    "addedUrls": sorted(cur_urls - old_urls),
                    "removedUrls": sorted(old_urls - cur_urls),
                    "beforeDigest": old.get("evidenceDigest"),
                    "afterDigest": cur.get("evidenceDigest"),
                }
            )
        if cur.get("contentDigest") != old.get("contentDigest"):
            diffs.append("content")
        if diffs:
            named_changed.append({"id": nid, "changedFields": diffs})

    return {
        "baselineProvided": True,
        "genericsAdded": generics_added,
        "genericsRemoved": generics_removed,
        "genericsChanged": generics_changed,
        "namedAdded": named_added,
        "namedRemoved": named_removed,
        "namedChanged": named_changed,
        "rankChanges": rank_changes,
        "evidenceDeltas": evidence_deltas,
    }


def _has_approval(item: dict[str, Any]) -> bool:
    approved_by = str(item.get("approvedBy") or "").strip()
    approval_ref = str(item.get("approvalRef") or "").strip()
    return bool(approved_by and approval_ref)


def is_material_finding(category: str, kind: str, item: dict[str, Any]) -> bool:
    """Return True if an input or reconciled item is a material finding requiring independent verification."""
    return category == "metaFindings" or kind == "meta-finding" or item.get("material") is True


def _normalize_input_item(
    category: str,
    raw_item: dict[str, Any],
) -> tuple[tuple[str, str, str, str, bool, str], dict[str, Any]]:
    default_kind, default_stage = _INPUT_CATEGORY_DEFAULTS[category]
    kind = str(raw_item.get("kind") or default_kind).strip()
    target_id = str(raw_item.get("targetId") or raw_item.get("id") or "").strip()
    raw_url = str(raw_item.get("url") or raw_item.get("source") or "").strip()
    norm_url = normalize_url(raw_url) if raw_url.lower().startswith("https://") else raw_url.lower()
    notes = str(raw_item.get("notes") or "").strip()

    item = dict(raw_item)
    item["kind"] = kind
    item["targetId"] = target_id
    item["url"] = raw_url
    item["normalizedUrl"] = norm_url
    item["category"] = category

    boundary = item.get("boundary")
    if kind in _RANK_KINDS and not boundary:
        boundary = "canonical-rank-mutation"
        item["boundary"] = boundary

    approved = _has_approval(item)
    is_material = is_material_finding(category, kind, item)
    raw_explicit_fid = raw_item.get("findingId")
    explicit_fid = (
        raw_explicit_fid.strip()
        if isinstance(raw_explicit_fid, str) and raw_explicit_fid.strip()
        else ""
    )
    finding_id = ""
    if is_material:
        finding_id = compute_finding_id(
            kind, target_id, norm_url, notes, raw_explicit_fid
        )
        item["findingId"] = finding_id
    elif explicit_fid:
        item["findingId"] = explicit_fid

    dedupe_key = (
        kind,
        target_id,
        norm_url,
        str(boundary or "").strip(),
        bool(approved),
        finding_id if is_material else ("" if norm_url else notes),
    )

    is_unapproved_challenger = (
        (category == "challengerLeads" or kind == "challenger-lead")
        and not (approved and item.get("verified") is True)
    )
    if is_unapproved_challenger:
        item["stage"] = "candidate-lead"
        item["disposition"] = "contested-no-penalty"
        item["canonicalPenaltyApplied"] = False
        item["autoApplied"] = False

    if boundary in HUMAN_GATED_BOUNDARIES or kind in _RANK_KINDS:
        if approved and not is_unapproved_challenger:
            item["stage"] = "approved-consequence"
            item["status"] = "approved"
        else:
            if not is_unapproved_challenger:
                item["stage"] = "proposed-canonical-action"
            if not approved:
                item["boundary"] = boundary or "canonical-rank-mutation"
                item["status"] = "held"
        item["autoApplied"] = False
        item["canonicalPenaltyApplied"] = False
        return dedupe_key, item

    if is_unapproved_challenger:
        return dedupe_key, item

    requested_stage = item.get("stage")
    if requested_stage in ITEM_STAGES:
        if requested_stage in ("approved-consequence", "published-change") and not approved:
            item["stage"] = "proposed-canonical-action"
        else:
            item["stage"] = requested_stage
    elif category == "metaFindings":
        item["stage"] = "verified-finding" if item.get("verified", True) else default_stage
    else:
        item["stage"] = default_stage

    item["canonicalPenaltyApplied"] = False
    item["autoApplied"] = False
    return dedupe_key, item


def _validate_activity_sources(
    raw_inputs: dict[str, Any],
    reconciliation_errors: list[str],
    *,
    window_start_dt: datetime | None = None,
    now_dt: datetime | None = None,
) -> tuple[dict[str, dict[str, Any]], bool]:
    """Validate explicit activity category lists and per-source check receipts."""
    ok = True
    for category in ACTIVITY_CATEGORIES:
        if category not in raw_inputs:
            reconciliation_errors.append(f"missing activity category '{category}'")
            ok = False

    validated_sources: dict[str, dict[str, Any]] = {}
    if "activitySources" not in raw_inputs:
        reconciliation_errors.append("missing required inputs.activitySources coverage receipts")
        return validated_sources, False

    raw_sources = raw_inputs.get("activitySources")
    if not isinstance(raw_sources, dict):
        return validated_sources, False

    for extra_key in raw_sources:
        if extra_key not in ACTIVITY_CATEGORIES:
            reconciliation_errors.append(
                f"unknown inputs.activitySources category {extra_key!r}"
            )
            ok = False

    effective_now = now_dt or datetime.now(timezone.utc)
    for category in ACTIVITY_CATEGORIES:
        src_entry = raw_sources.get(category)
        if not isinstance(src_entry, dict):
            reconciliation_errors.append(
                f"inputs.activitySources.{category} missing or not an object/dict"
            )
            ok = False
            continue
        checked_ok = src_entry.get("checked") is True
        if not checked_ok:
            reconciliation_errors.append(
                f"inputs.activitySources.{category}.checked must be True"
            )
            ok = False

        raw_checked_at = src_entry.get("checkedAtUtc")
        checked_at_utc = ""
        checked_time_ok = False
        if not isinstance(raw_checked_at, str) or not raw_checked_at.strip():
            reconciliation_errors.append(
                f"inputs.activitySources.{category}.checkedAtUtc missing or empty"
            )
            ok = False
        else:
            try:
                checked_dt = parse_utc_timestamp(raw_checked_at)
            except ValueError as exc:
                reconciliation_errors.append(
                    f"inputs.activitySources.{category}.checkedAtUtc invalid: {exc}"
                )
                ok = False
            else:
                checked_at_utc = format_utc_timestamp(checked_dt)
                checked_time_ok = True
                if window_start_dt is not None and checked_dt < window_start_dt:
                    reconciliation_errors.append(
                        f"inputs.activitySources.{category}.checkedAtUtc ({checked_at_utc}) "
                        f"precedes target windowStartUtc ({format_utc_timestamp(window_start_dt)})"
                    )
                    ok = False
                    checked_time_ok = False
                if checked_dt > effective_now:
                    reconciliation_errors.append(
                        f"inputs.activitySources.{category}.checkedAtUtc ({checked_at_utc}) "
                        f"cannot be in the future relative to {format_utc_timestamp(effective_now)}"
                    )
                    ok = False
                    checked_time_ok = False

        raw_receipt = src_entry.get("receipt")
        receipt_ok = isinstance(raw_receipt, str) and bool(raw_receipt.strip())
        if not receipt_ok:
            reconciliation_errors.append(
                f"inputs.activitySources.{category}.receipt missing or empty"
            )
            ok = False

        if checked_ok and checked_time_ok and checked_at_utc and receipt_ok:
            validated_sources[category] = {
                "checked": True,
                "checkedAtUtc": checked_at_utc,
                "receipt": raw_receipt.strip(),
            }

    return validated_sources, ok


def _build_optimization_metrics(
    *,
    duplicate_input_count: int,
    coverage_manifest: dict[str, Any],
    human_gated_holds: list[dict[str, Any]],
    challenger_leads: list[dict[str, Any]],
    approved_consequences: list[dict[str, Any]],
    reconciliation_errors: list[str],
    raw_inputs: dict[str, Any],
    parity: dict[str, Any] | None,
) -> dict[str, Any]:
    """Build full optimization audit counts, telemetry, and prioritized recommendations."""
    dup_ev = int(coverage_manifest.get("duplicateEvidenceCount", 0) or 0)
    malformed_ev = int(coverage_manifest.get("malformedEvidenceCount", 0) or 0)
    missing_cov = len(coverage_manifest.get("missingCoverage", []))
    holds_count = len(human_gated_holds)
    challengers_count = len(challenger_leads)
    approved_count = len(approved_consequences)

    raw_tel = (
        raw_inputs.get("optimizationTelemetry")
        if isinstance(raw_inputs.get("optimizationTelemetry"), dict)
        else {}
    )

    hotspots: list[str] = []
    if malformed_ev > 0:
        hotspots.append(f"malformed-evidence ({malformed_ev} item(s))")
    if missing_cov > 0:
        hotspots.append(f"missing-coverage ({missing_cov} record(s))")
    if parity is not None and (parity.get("passed") is not True or parity.get("mismatches")):
        hotspots.append(f"projection-parity ({len(parity.get('mismatches', []))} mismatch(es))")
    if holds_count > 0:
        hotspots.append(f"human-gated-holds ({holds_count} held item(s))")
    if challengers_count > 0:
        hotspots.append(f"contested-challengers ({challengers_count} isolated without penalty)")
    if reconciliation_errors:
        hotspots.append(f"reconciliation-errors ({len(reconciliation_errors)} error(s))")
    supplied_hotspots = raw_tel.get("failureHotspots")
    if isinstance(supplied_hotspots, list):
        for entry in supplied_hotspots:
            if isinstance(entry, str) and entry.strip() and entry.strip() not in hotspots:
                hotspots.append(entry.strip())

    def _tel_val(key: str) -> Any:
        val = raw_tel.get(key)
        return val if val is not None else "not-observed"

    pipeline_telemetry = {
        "queueThroughput": _tel_val("queueThroughput"),
        "prLatencyHours": _tel_val("prLatencyHours"),
        "repeatedWorkCount": duplicate_input_count + dup_ev,
        "failureHotspots": hotspots,
        "agentFanoutCount": _tel_val("agentFanoutCount"),
        "tokensObserved": _tel_val("tokensObserved"),
        "durationSeconds": _tel_val("durationSeconds"),
    }

    recommendations: list[dict[str, Any]] = []
    if malformed_ev > 0:
        recommendations.append(
            {
                "priority": "P0",
                "category": "safe-automation-refactor",
                "action": "Enforce pre-closeout evidence URL and canonical type linting",
                "detail": (
                    f"Detected {malformed_ev} malformed evidence/link item(s); reject tree/ URLs "
                    "and non-canonical types during pre-commit validation."
                ),
                "humanGated": False,
            }
        )
    if missing_cov > 0 or reconciliation_errors:
        recommendations.append(
            {
                "priority": "P0",
                "category": "safe-automation-refactor",
                "action": "Backfill missing per-record disposition receipts and activity source proofs",
                "detail": (
                    f"Detected {missing_cov} missing-coverage record(s) and "
                    f"{len(reconciliation_errors)} reconciliation error(s) blocking fail-closed certification."
                ),
                "humanGated": False,
            }
        )
    if duplicate_input_count > 0 or dup_ev > 0:
        recommendations.append(
            {
                "priority": "P1",
                "category": "safe-automation-refactor",
                "action": "Collapse normalized trailing-slash and alias duplicates at intake",
                "detail": (
                    f"Detected {duplicate_input_count} duplicate input(s) and {dup_ev} intra-skill "
                    "duplicate evidence row(s); canonicalize URLs and evidence aliases earlier."
                ),
                "humanGated": False,
            }
        )
    if holds_count > 0:
        recommendations.append(
            {
                "priority": "P1",
                "category": "policy-or-schema-gate",
                "action": "Review and ratify or close held human-gated proposals",
                "detail": (
                    f"{holds_count} proposal(s) remain held at human-gated boundaries; require explicit "
                    "maintainer/founder approval and never automate boundary sign-off."
                ),
                "humanGated": True,
            }
        )
    if challengers_count > 0:
        recommendations.append(
            {
                "priority": "P2",
                "category": "policy-or-schema-gate",
                "action": "Adjudicate contested challenger leads via ev-pipeline and gaia-audit",
                "detail": (
                    f"{challengers_count} challenger lead(s) remain isolated at contested-no-penalty "
                    "pending verified benchmark/evidence review."
                ),
                "humanGated": True,
            }
        )
    recommendations.append(
        {
            "priority": "P3",
            "category": "safe-automation-refactor",
            "action": "Reuse immutable inventory and snapshot digests across --resume runs",
            "detail": (
                "Cache verified content and inventory digests in checkpoint.json to avoid "
                "re-hashing unchanged canonical trees on post-cutoff finalization."
            ),
            "humanGated": False,
        }
    )
    recommendations.append(
        {
            "priority": "P3",
            "category": "policy-or-schema-gate",
            "action": "Address deferred Issue #1353 pre-ingest discovery coverage gap",
            "detail": (
                "Pre-ingest packets and seed provenance remain deferred under RFC3 §3.7 / GAP9 "
                "pending explicit schema and governance adoption."
            ),
            "humanGated": True,
        }
    )

    return {
        "duplicateInputCount": duplicate_input_count,
        "duplicateEvidenceCount": dup_ev,
        "malformedEvidenceCount": malformed_ev,
        "missingCoverageCount": missing_cov,
        "holdsCount": holds_count,
        "contestedChallengerCount": challengers_count,
        "approvedConsequenceCount": approved_count,
        "preIngestGapTracked": 1353,
        "pipelineTelemetry": pipeline_telemetry,
        "prioritizedRecommendations": recommendations,
    }


def reconcile_monthly_changes(
    coverage_manifest: dict[str, Any],
    baseline: Any = None,
    inputs: Any = None,
    *,
    cutoff: dict[str, Any] | None = None,
    parity: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Reconcile monthly inventory changes, deduplicate inputs, and isolate human-gated holds."""
    target_month = str(cutoff.get("month")) if isinstance(cutoff, dict) and cutoff.get("month") else None
    window_start_dt: datetime | None = None
    if isinstance(cutoff, dict) and isinstance(cutoff.get("windowStartUtc"), str):
        window_start_dt = parse_utc_timestamp(cutoff["windowStartUtc"])
    elif target_month:
        month_match = _MONTH_RE.fullmatch(target_month.strip())
        if month_match:
            window_start_dt = datetime(
                int(month_match.group(1)),
                int(month_match.group(2)),
                1,
                0,
                0,
                0,
                tzinfo=timezone.utc,
            )
    month_end_dt = (
        parse_utc_timestamp(cutoff["monthEndUtc"])
        if isinstance(cutoff, dict) and isinstance(cutoff.get("monthEndUtc"), str)
        else None
    )
    now_dt = (
        parse_utc_timestamp(cutoff["runAtUtc"])
        if isinstance(cutoff, dict) and isinstance(cutoff.get("runAtUtc"), str)
        else None
    )

    current_snap = _snapshot_from_coverage(coverage_manifest)
    baseline_snap, baseline_provided, baseline_errors, baseline_status, baseline_provenance = (
        _extract_baseline_snapshot(
            baseline,
            target_month=target_month,
            window_start_dt=window_start_dt,
            month_end_dt=month_end_dt,
            now_dt=now_dt,
        )
    )
    delta = _diff_inventory(current_snap, baseline_snap)

    reconciliation_errors: list[str] = list(baseline_errors)
    reconciliation_complete = baseline_status == "valid"

    seen_keys: dict[tuple[str, str, str, str, bool, str], dict[str, Any]] = {}
    seen_explicit_finding_ids: dict[str, dict[str, Any]] = {}
    seen_by_base_key: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    duplicate_input_count = 0
    deduped_items: list[dict[str, Any]] = []
    challenger_leads: list[dict[str, Any]] = []
    approved_consequences: list[dict[str, Any]] = []
    human_gated_holds: list[dict[str, Any]] = []

    if inputs is not None and not isinstance(inputs, dict):
        reconciliation_errors.append("inputs must be a JSON object/dict")
        reconciliation_complete = False
        raw_inputs: dict[str, Any] = {}
    else:
        raw_inputs = inputs or {}

    for key in raw_inputs:
        if key not in _ALLOWED_INPUT_KEYS:
            reconciliation_errors.append(f"unknown inputs key {key!r}")
            reconciliation_complete = False

    for dict_key in _DICT_INPUT_KEYS:
        if dict_key in raw_inputs:
            if raw_inputs[dict_key] is None:
                reconciliation_errors.append(f"inputs.{dict_key} cannot be null")
                reconciliation_complete = False
            elif not isinstance(raw_inputs[dict_key], dict):
                reconciliation_errors.append(f"inputs.{dict_key} must be an object/dict")
                reconciliation_complete = False

    validated_activity_sources, activity_sources_ok = _validate_activity_sources(
        raw_inputs,
        reconciliation_errors,
        window_start_dt=window_start_dt,
        now_dt=now_dt,
    )
    if not activity_sources_ok:
        reconciliation_complete = False

    for category in _INPUT_CATEGORY_DEFAULTS:
        if category not in raw_inputs:
            continue
        entries = raw_inputs[category]
        if entries is None:
            reconciliation_errors.append(f"inputs.{category} cannot be null")
            reconciliation_complete = False
            continue
        if not isinstance(entries, list):
            reconciliation_errors.append(
                f"inputs.{category} must be a list of objects (got {type(entries).__name__})"
            )
            reconciliation_complete = False
            continue
        for idx, raw_entry in enumerate(entries):
            if not isinstance(raw_entry, dict):
                reconciliation_errors.append(
                    f"inputs.{category}[{idx}] must be an object/dict (got {type(raw_entry).__name__})"
                )
                reconciliation_complete = False
                continue
            raw_target = (
                raw_entry.get("targetId")
                if "targetId" in raw_entry and raw_entry.get("targetId") is not None
                else raw_entry.get("id")
            )
            if not isinstance(raw_target, str) or not raw_target.strip():
                reconciliation_errors.append(
                    f"inputs.{category}[{idx}] requires non-empty string 'targetId' or 'id'"
                )
                reconciliation_complete = False
                continue
            has_provenance = any(
                isinstance(raw_entry.get(field), str) and bool(raw_entry[field].strip())
                for field in _PROVENANCE_FIELDS
            )
            if not has_provenance:
                reconciliation_errors.append(
                    f"inputs.{category}[{idx}] ({raw_target.strip()}) requires at least one "
                    "non-empty provenance field ('url', 'source', 'notes', 'receipt', or 'approvalRef')"
                )
                reconciliation_complete = False
                continue
            dedupe_key, normalized = _normalize_input_item(category, raw_entry)
            base_key = (
                normalized["kind"],
                normalized["targetId"],
                normalized["normalizedUrl"],
            )

            raw_explicit_fid = raw_entry.get("findingId")
            explicit_fid = (
                raw_explicit_fid.strip()
                if isinstance(raw_explicit_fid, str) and raw_explicit_fid.strip()
                else ""
            )
            explicit_fid_conflict = False
            if explicit_fid:
                if explicit_fid in seen_explicit_finding_ids:
                    if items_differ_substantively(
                        seen_explicit_finding_ids[explicit_fid],
                        normalized,
                        _EXPLICIT_FID_SUBSTANTIVE_FIELDS,
                    ):
                        reconciliation_errors.append(
                            f"conflicting reuse of explicit findingId '{explicit_fid}'"
                        )
                        reconciliation_complete = False
                        explicit_fid_conflict = True
                else:
                    seen_explicit_finding_ids[explicit_fid] = normalized

            if dedupe_key in seen_keys:
                prev = seen_keys[dedupe_key]
                conflict_fields = items_differ_substantively(
                    prev, normalized, _DEDUPE_SUBSTANTIVE_FIELDS
                )
                if conflict_fields or explicit_fid_conflict:
                    if conflict_fields:
                        reconciliation_errors.append(
                            f"conflicting duplicate input for ({base_key[0]}, {base_key[1]}, {base_key[2] or '<no-url>'})"
                        )
                    reconciliation_complete = False
                else:
                    duplicate_input_count += 1
                    continue
            else:
                seen_keys[dedupe_key] = normalized

            seen_by_base_key.setdefault(base_key, []).append(normalized)
            deduped_items.append(normalized)

            if normalized.get("disposition") == "contested-no-penalty":
                challenger_leads.append(normalized)
            if normalized.get("status") == "held":
                human_gated_holds.append(normalized)
            elif normalized.get("stage") == "approved-consequence":
                approved_consequences.append(normalized)

    has_inventory_delta = any(
        delta[key]
        for key in (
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
    if baseline_status == "missing":
        month_profile = "unknown-no-baseline"
    elif baseline_status == "invalid":
        month_profile = "invalid-baseline"
    elif (
        baseline_provided is True
        and reconciliation_complete is True
        and not has_inventory_delta
        and len(deduped_items) == 0
        and len(challenger_leads) == 0
        and len(human_gated_holds) == 0
        and len(approved_consequences) == 0
    ):
        month_profile = "quiet-no-change"
    elif not reconciliation_complete:
        month_profile = "incomplete-reconciliation"
    else:
        month_profile = "active-changes"

    optimization_metrics = _build_optimization_metrics(
        duplicate_input_count=duplicate_input_count,
        coverage_manifest=coverage_manifest,
        human_gated_holds=human_gated_holds,
        challenger_leads=challenger_leads,
        approved_consequences=approved_consequences,
        reconciliation_errors=reconciliation_errors,
        raw_inputs=raw_inputs,
        parity=parity,
    )

    return {
        "monthProfile": month_profile,
        "reconciliationComplete": reconciliation_complete,
        "reconciliationErrors": reconciliation_errors,
        "baselineProvenance": baseline_provenance,
        "activitySources": validated_activity_sources,
        "inventoryDelta": delta,
        "reconciledItems": deduped_items,
        "challengerLeads": challenger_leads,
        "approvedConsequences": approved_consequences,
        "humanGatedHolds": human_gated_holds,
        "duplicateInputCount": duplicate_input_count,
        "optimizationMetrics": optimization_metrics,
        "currentSnapshot": current_snap,
    }
