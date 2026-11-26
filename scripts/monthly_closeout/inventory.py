"""Differential inventory and Yggdrasil IV reconciliation for monthly closeout."""

from __future__ import annotations

from typing import Any

from .schema import (
    HUMAN_GATED_BOUNDARIES,
    ITEM_STAGES,
    RANK_KINDS,
    compute_finding_id,
    compute_inventory_digest,
    compute_snapshot_digest,
    normalize_url,
)

_RANK_KINDS = RANK_KINDS
_DICT_INPUT_KEYS = ("dispositions", "metaSweep", "publicSurfaceVerification")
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


def _extract_baseline_snapshot(
    baseline: Any,
) -> tuple[dict[str, dict[str, dict[str, Any]]] | None, bool, list[str], str]:
    """Validate and extract baseline snapshot.

    Returns ``(snapshot, baseline_provided, errors, status)`` where status is
    ``'missing'``, ``'invalid'``, or ``'valid'``.
    """
    if baseline is None:
        return None, False, ["missing baseline snapshot"], "missing"
    if not isinstance(baseline, dict):
        return None, False, ["baseline must be a JSON object/dict"], "invalid"

    if "coverage" in baseline:
        cov = baseline["coverage"]
        if not isinstance(cov, dict):
            return None, False, ["baseline.coverage must be an object/dict"], "invalid"
        err = _validate_records_list(cov.get("records"), "baseline.coverage.records")
        if err:
            return None, False, [err], "invalid"
        recomputed = compute_inventory_digest(cov["records"])
        if "inventoryDigest" in cov:
            claimed = cov.get("inventoryDigest")
            if not isinstance(claimed, str) or claimed != recomputed:
                return (
                    None,
                    False,
                    [f"baseline.coverage.inventoryDigest mismatch: expected {recomputed}, got {claimed!r}"],
                    "invalid",
                )
        snap_section = baseline.get("sourceSnapshot")
        if isinstance(snap_section, dict) and "inventoryDigest" in snap_section:
            snap_digest = snap_section.get("inventoryDigest")
            if not isinstance(snap_digest, str) or snap_digest != recomputed:
                return (
                    None,
                    False,
                    [f"baseline.sourceSnapshot.inventoryDigest mismatch: expected {recomputed}, got {snap_digest!r}"],
                    "invalid",
                )
        return _snapshot_from_coverage(cov), True, [], "valid"

    if "records" in baseline:
        err = _validate_records_list(baseline.get("records"), "baseline.records")
        if err:
            return None, False, [err], "invalid"
        if "inventoryDigest" in baseline:
            claimed = baseline.get("inventoryDigest")
            recomputed = compute_inventory_digest(baseline["records"])
            if not isinstance(claimed, str) or claimed != recomputed:
                return (
                    None,
                    False,
                    [f"baseline.inventoryDigest mismatch: expected {recomputed}, got {claimed!r}"],
                    "invalid",
                )
        return _snapshot_from_coverage(baseline), True, [], "valid"

    if "generics" in baseline or "namedSkills" in baseline:
        gen_err = _validate_snapshot_mapping(baseline.get("generics"), "generics")
        if gen_err:
            return None, False, [gen_err], "invalid"
        named_err = _validate_snapshot_mapping(baseline.get("namedSkills"), "namedSkills")
        if named_err:
            return None, False, [named_err], "invalid"
        snap = {
            "generics": dict(baseline["generics"]),
            "namedSkills": dict(baseline["namedSkills"]),
        }
        if "snapshotDigest" in baseline or "inventoryDigest" in baseline:
            digest_key = "snapshotDigest" if "snapshotDigest" in baseline else "inventoryDigest"
            claimed = baseline.get(digest_key)
            recomputed = compute_snapshot_digest(snap)
            if not isinstance(claimed, str) or claimed != recomputed:
                return (
                    None,
                    False,
                    [f"baseline.{digest_key} mismatch: expected {recomputed}, got {claimed!r}"],
                    "invalid",
                )
        return snap, True, [], "valid"

    return (
        None,
        False,
        ["baseline lacks valid 'coverage', 'records', or 'generics'/'namedSkills' mappings"],
        "invalid",
    )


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


def reconcile_monthly_changes(
    coverage_manifest: dict[str, Any],
    baseline: Any = None,
    inputs: Any = None,
) -> dict[str, Any]:
    """Reconcile monthly inventory changes, deduplicate inputs, and isolate human-gated holds."""
    current_snap = _snapshot_from_coverage(coverage_manifest)
    baseline_snap, baseline_provided, baseline_errors, baseline_status = (
        _extract_baseline_snapshot(baseline)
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

    optimization_metrics = {
        "duplicateInputCount": duplicate_input_count,
        "duplicateEvidenceCount": coverage_manifest.get("duplicateEvidenceCount", 0),
        "malformedEvidenceCount": coverage_manifest.get("malformedEvidenceCount", 0),
        "missingCoverageCount": len(coverage_manifest.get("missingCoverage", [])),
        "holdsCount": len(human_gated_holds),
        "contestedChallengerCount": len(challenger_leads),
        "approvedConsequenceCount": len(approved_consequences),
        "preIngestGapTracked": 1353,
    }

    return {
        "monthProfile": month_profile,
        "reconciliationComplete": reconciliation_complete,
        "reconciliationErrors": reconciliation_errors,
        "inventoryDelta": delta,
        "reconciledItems": deduped_items,
        "challengerLeads": challenger_leads,
        "approvedConsequences": approved_consequences,
        "humanGatedHolds": human_gated_holds,
        "duplicateInputCount": duplicate_input_count,
        "optimizationMetrics": optimization_metrics,
        "currentSnapshot": current_snap,
    }
