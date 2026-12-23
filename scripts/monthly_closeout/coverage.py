"""Full-tree coverage enumeration and fail-closed validation for monthly closeout."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from gaia_cli.frontmatter import splitRecordFences  # noqa: E402

from .schema import (
    CANONICAL_EVIDENCE_TYPES,
    EVIDENCE_TYPE_ALIASES,
    RECORD_DISPOSITIONS,
    compute_content_digest,
    compute_evidence_digest,
    compute_inventory_digest,
    normalize_url,
)

_STAR_LEVEL_RE = re.compile(r"^([0-6])★$")


def _validate_https_url(
    raw_url: Any,
    *,
    require_github_blob: bool = False,
) -> tuple[bool, str, str]:
    """Validate an HTTPS URL without credentials and without forbidden GitHub tree/ paths."""
    if not isinstance(raw_url, str) or not raw_url.strip():
        return False, "", "URL must be a non-empty string"

    cleaned = raw_url.strip()
    parsed = urlsplit(cleaned)
    if parsed.scheme.lower() != "https":
        return False, "", f"URL must use https:// (got {parsed.scheme or 'none'!r})"
    if not parsed.netloc:
        return False, "", "URL must include a host"
    if parsed.username is not None or parsed.password is not None:
        return False, "", "URL must not embed credentials"

    host = (parsed.hostname or "").lower()
    if host in ("github.com", "www.github.com"):
        segments = [seg for seg in parsed.path.split("/") if seg]
        if len(segments) >= 3 and segments[2] == "tree":
            return False, "", "GitHub tree/ URL is forbidden; use a blob/ or canonical URL"
        if require_github_blob and (len(segments) < 4 or segments[2] != "blob"):
            return False, "", "3★+ non-suite links.github must use a GitHub blob/ URL"
    elif require_github_blob:
        return False, "", "3★+ non-suite links.github must be a GitHub blob/ URL"

    return True, normalize_url(cleaned), ""


def _parse_star_count(level: Any) -> int | None:
    if not isinstance(level, str):
        return None
    match = _STAR_LEVEL_RE.fullmatch(level.strip())
    return int(match.group(1)) if match else None


def _parse_named_frontmatter(path: Path) -> tuple[dict[str, Any] | None, str, str | None]:
    try:
        content = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        return None, "", f"unreadable file: {exc}"

    try:
        frontmatter, body = splitRecordFences(content)
    except ValueError as exc:
        return None, content.strip(), str(exc)
    if frontmatter is None:
        return None, content.strip(), "missing opening YAML frontmatter delimiter '---'"

    body = body.strip()
    try:
        data = yaml.safe_load(frontmatter)
    except yaml.YAMLError as exc:
        return None, body, f"malformed YAML frontmatter: {exc}"

    if not isinstance(data, dict):
        return None, body, "YAML frontmatter must be a mapping"
    return data, body, None


def _validate_evidence_rows(
    *,
    skill_id: str,
    kind: str,
    rel_path: str,
    raw_evidence: Any,
    malformed_evidence: list[dict[str, Any]],
    duplicate_evidence: list[dict[str, Any]],
    errors: list[str],
) -> tuple[int, list[str], list[str]]:
    """Validate all evidence rows on one skill, returning count, types, and normalized URLs."""
    if raw_evidence is None:
        return 0, [], []
    if not isinstance(raw_evidence, list):
        msg = f"{kind} {skill_id} ({rel_path}): evidence must be a list"
        errors.append(msg)
        malformed_evidence.append(
            {"kind": kind, "id": skill_id, "path": rel_path, "index": None, "reason": "evidence is not a list"}
        )
        return 0, [], []

    seen: set[tuple[str, str]] = set()
    ev_types: list[str] = []
    ev_urls: list[str] = []

    for idx, row in enumerate(raw_evidence):
        if not isinstance(row, dict):
            reason = f"evidence[{idx}] must be an object/dict"
            errors.append(f"{kind} {skill_id} ({rel_path}): {reason}")
            malformed_evidence.append(
                {"kind": kind, "id": skill_id, "path": rel_path, "index": idx, "reason": reason}
            )
            continue

        raw_type = row.get("type")
        ev_type = (
            EVIDENCE_TYPE_ALIASES.get(raw_type, raw_type)
            if isinstance(raw_type, str)
            else raw_type
        )
        if not isinstance(ev_type, str) or ev_type not in CANONICAL_EVIDENCE_TYPES:
            reason = f"evidence[{idx}] has non-canonical type {raw_type!r}"
            errors.append(f"{kind} {skill_id} ({rel_path}): {reason}")
            malformed_evidence.append(
                {"kind": kind, "id": skill_id, "path": rel_path, "index": idx, "reason": reason}
            )
            continue

        raw_url = row.get("url") if "url" in row else row.get("source")
        url_ok, norm_url, url_err = _validate_https_url(raw_url, require_github_blob=False)
        if not url_ok:
            reason = f"evidence[{idx}] ({ev_type}) invalid URL: {url_err}"
            errors.append(f"{kind} {skill_id} ({rel_path}): {reason}")
            malformed_evidence.append(
                {"kind": kind, "id": skill_id, "path": rel_path, "index": idx, "reason": reason}
            )
            continue

        dedupe_key = (ev_type, norm_url)
        if dedupe_key in seen:
            duplicate_evidence.append(
                {
                    "kind": kind,
                    "id": skill_id,
                    "path": rel_path,
                    "index": idx,
                    "type": ev_type,
                    "url": norm_url,
                }
            )
        else:
            seen.add(dedupe_key)

        ev_types.append(ev_type)
        ev_urls.append(norm_url)

    return len(raw_evidence), ev_types, ev_urls


def _resolve_disposition(
    skill_id: str,
    kind: str,
    rel_path: str,
    dispositions: dict[str, Any] | None,
) -> tuple[str, str, str, str | None]:
    """Resolve and strictly validate a per-record audit disposition receipt.

    Returns ``(disposition, reason, proof_or_receipt, validation_error)``.
    """
    if dispositions is None:
        return (
            "missing-coverage",
            "unreviewed: missing per-record audit disposition receipt",
            "",
            None,
        )

    qualified_key = f"{kind}:{skill_id}"
    if qualified_key in dispositions:
        entry = dispositions[qualified_key]
    elif skill_id in dispositions:
        entry = dispositions[skill_id]
    else:
        return (
            "missing-coverage",
            "unreviewed: missing per-record audit disposition receipt",
            "",
            None,
        )

    if not isinstance(entry, dict):
        err = f"{kind} {skill_id} ({rel_path}): disposition entry must be an object/dict"
        return "missing-coverage", err, "", err

    disp = entry.get("disposition")
    if not isinstance(disp, str) or disp not in RECORD_DISPOSITIONS:
        err = f"{kind} {skill_id} ({rel_path}): invalid disposition {disp!r}"
        return "missing-coverage", err, "", err

    proof_or_receipt = ""
    if disp != "missing-coverage":
        proof = entry.get("proof")
        receipt = entry.get("receipt")
        has_proof = isinstance(proof, str) and bool(proof.strip())
        has_receipt = isinstance(receipt, str) and bool(receipt.strip())
        if not (has_proof or has_receipt):
            err = (
                f"{kind} {skill_id} ({rel_path}): disposition {disp!r} "
                "requires a non-empty string 'proof' or 'receipt'"
            )
            return "missing-coverage", err, "", err
        proof_or_receipt = proof.strip() if has_proof else receipt.strip()

    reason = str(entry.get("reason") or entry.get("notes") or "")
    if disp == "missing-coverage" and not reason:
        reason = "marked missing-coverage"
    return disp, reason, proof_or_receipt, None


def _build_error_record_digests(raw_payload: Any) -> tuple[str, str]:
    return compute_evidence_digest(None), compute_content_digest(raw_payload)


def build_coverage_manifest(
    repo_root: Path,
    dispositions: Any = None,
) -> dict[str, Any]:
    """Enumerate all generic nodes and named skills and validate coverage fail-closed."""
    root = Path(repo_root)
    nodes_dir = root / "registry" / "nodes"
    named_dir = root / "registry" / "named"

    records: list[dict[str, Any]] = []
    missing_coverage: list[dict[str, Any]] = []
    malformed_evidence: list[dict[str, Any]] = []
    duplicate_evidence: list[dict[str, Any]] = []
    errors: list[str] = []

    dispositions_valid = True
    effective_dispositions: dict[str, Any] | None
    if dispositions is None:
        effective_dispositions = None
    elif not isinstance(dispositions, dict):
        dispositions_valid = False
        effective_dispositions = None
        errors.append("dispositions must be an object/dict mapping skill IDs to disposition receipts")
    else:
        effective_dispositions = dispositions

    generic_ids: set[str] = set()
    generic_total = 0
    generic_reviewed = 0
    generic_missing = 0
    named_total = 0
    named_reviewed = 0
    named_missing = 0
    suite_count = 0
    evidence_row_total = 0
    contributors: set[str] = set()

    if not nodes_dir.is_dir():
        errors.append(f"Missing generic nodes directory: {nodes_dir}")
    else:
        for node_path in sorted(nodes_dir.rglob("*.json")):
            rel_path = node_path.relative_to(root).as_posix()
            generic_total += 1
            fallback_id = node_path.stem
            try:
                raw_node_text = node_path.read_text(encoding="utf-8")
                node_data = json.loads(raw_node_text)
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                reason = f"malformed or unreadable JSON: {exc}"
                errors.append(f"generic {fallback_id} ({rel_path}): {reason}")
                missing_coverage.append(
                    {"kind": "generic", "id": fallback_id, "path": rel_path, "reason": reason}
                )
                ev_digest, cont_digest = _build_error_record_digests({"path": rel_path, "error": reason})
                records.append(
                    {
                        "kind": "generic",
                        "id": fallback_id,
                        "path": rel_path,
                        "disposition": "missing-coverage",
                        "dispositionProof": "",
                        "reason": reason,
                        "evidenceCount": 0,
                        "evidenceUrls": [],
                        "evidenceDigest": ev_digest,
                        "contentDigest": cont_digest,
                    }
                )
                generic_missing += 1
                continue

            if not isinstance(node_data, dict):
                reason = "generic node JSON must be an object"
                errors.append(f"generic {fallback_id} ({rel_path}): {reason}")
                missing_coverage.append(
                    {"kind": "generic", "id": fallback_id, "path": rel_path, "reason": reason}
                )
                ev_digest, cont_digest = _build_error_record_digests(node_data)
                records.append(
                    {
                        "kind": "generic",
                        "id": fallback_id,
                        "path": rel_path,
                        "disposition": "missing-coverage",
                        "dispositionProof": "",
                        "reason": reason,
                        "evidenceCount": 0,
                        "evidenceUrls": [],
                        "evidenceDigest": ev_digest,
                        "contentDigest": cont_digest,
                    }
                )
                generic_missing += 1
                continue

            node_id = node_data.get("id")
            node_type = node_data.get("type")
            if not isinstance(node_id, str) or not node_id.strip():
                reason = "missing required 'id' field"
                errors.append(f"generic {fallback_id} ({rel_path}): {reason}")
                missing_coverage.append(
                    {"kind": "generic", "id": fallback_id, "path": rel_path, "reason": reason}
                )
                records.append(
                    {
                        "kind": "generic",
                        "id": fallback_id,
                        "path": rel_path,
                        "disposition": "missing-coverage",
                        "dispositionProof": "",
                        "reason": reason,
                        "evidenceCount": 0,
                        "evidenceUrls": [],
                        "evidenceDigest": compute_evidence_digest(node_data.get("evidence")),
                        "contentDigest": compute_content_digest(node_data),
                    }
                )
                generic_missing += 1
                continue

            node_id = node_id.strip()
            generic_ids.add(node_id)
            row_count, ev_types, ev_urls = _validate_evidence_rows(
                skill_id=node_id,
                kind="generic",
                rel_path=rel_path,
                raw_evidence=node_data.get("evidence"),
                malformed_evidence=malformed_evidence,
                duplicate_evidence=duplicate_evidence,
                errors=errors,
            )
            evidence_row_total += row_count
            ev_digest = compute_evidence_digest(node_data.get("evidence"))
            cont_digest = compute_content_digest(node_data)

            disp, disp_reason, disp_proof, disp_err = _resolve_disposition(
                node_id, "generic", rel_path, effective_dispositions
            )
            if disp_err:
                errors.append(disp_err)
            prereqs = node_data.get("prerequisites")
            prereq_list = list(prereqs) if isinstance(prereqs, list) else []

            if disp == "missing-coverage":
                generic_missing += 1
                missing_coverage.append(
                    {
                        "kind": "generic",
                        "id": node_id,
                        "path": rel_path,
                        "reason": disp_reason or "unreviewed: missing per-record audit disposition receipt",
                    }
                )
            else:
                generic_reviewed += 1

            records.append(
                {
                    "kind": "generic",
                    "id": node_id,
                    "type": node_type,
                    "path": rel_path,
                    "prerequisites": prereq_list,
                    "evidenceCount": row_count,
                    "evidenceTypes": ev_types,
                    "evidenceUrls": ev_urls,
                    "evidenceDigest": ev_digest,
                    "contentDigest": cont_digest,
                    "disposition": disp,
                    "dispositionProof": disp_proof,
                    "reason": disp_reason,
                }
            )

    if not named_dir.is_dir():
        errors.append(f"Missing named skills directory: {named_dir}")
    else:
        for named_path in sorted(named_dir.glob("*/*.md")):
            rel_path = named_path.relative_to(root).as_posix()
            named_total += 1
            fallback_id = f"{named_path.parent.name}/{named_path.stem}"
            fm, body, fm_err = _parse_named_frontmatter(named_path)
            if fm is None:
                reason = fm_err or "invalid YAML frontmatter"
                errors.append(f"named {fallback_id} ({rel_path}): {reason}")
                missing_coverage.append(
                    {"kind": "named", "id": fallback_id, "path": rel_path, "reason": reason}
                )
                ev_digest, cont_digest = _build_error_record_digests({"path": rel_path, "body": body, "error": reason})
                records.append(
                    {
                        "kind": "named",
                        "id": fallback_id,
                        "path": rel_path,
                        "disposition": "missing-coverage",
                        "dispositionProof": "",
                        "reason": reason,
                        "evidenceCount": 0,
                        "evidenceUrls": [],
                        "evidenceDigest": ev_digest,
                        "contentDigest": cont_digest,
                        "links": {},
                    }
                )
                named_missing += 1
                continue

            skill_id = fm.get("id")
            level = fm.get("level")
            generic_ref = fm.get("genericSkillRef")
            missing_reasons: list[str] = []
            if not isinstance(skill_id, str) or not skill_id.strip():
                missing_reasons.append("missing required 'id'")
                resolved_id = fallback_id
            else:
                resolved_id = skill_id.strip()

            if not isinstance(level, str) or _parse_star_count(level) is None:
                missing_reasons.append(f"missing or invalid 'level' ({level!r})")

            if not isinstance(generic_ref, str) or not generic_ref.strip():
                missing_reasons.append("missing required 'genericSkillRef'")
            elif generic_ref.strip() not in generic_ids:
                missing_reasons.append(f"unresolved genericSkillRef {generic_ref!r}")

            contributor = fm.get("contributor")
            contrib_str = (
                contributor.strip()
                if isinstance(contributor, str) and contributor.strip()
                else named_path.parent.name
            )
            contributors.add(contrib_str)

            suite_components = fm.get("suiteComponents")
            is_suite = isinstance(suite_components, list) and len(suite_components) > 0
            if is_suite:
                suite_count += 1

            row_count, ev_types, ev_urls = _validate_evidence_rows(
                skill_id=resolved_id,
                kind="named",
                rel_path=rel_path,
                raw_evidence=fm.get("evidence"),
                malformed_evidence=malformed_evidence,
                duplicate_evidence=duplicate_evidence,
                errors=errors,
            )
            evidence_row_total += row_count
            ev_digest = compute_evidence_digest(fm.get("evidence"))
            cont_digest = compute_content_digest({"frontmatter": fm, "body": body})
            raw_links = fm.get("links")
            links_obj = dict(raw_links) if isinstance(raw_links, dict) else {}

            stars = _parse_star_count(level)
            if stars is not None and stars >= 3 and not is_suite:
                github_link = raw_links.get("github") if isinstance(raw_links, dict) else None
                link_ok, _, link_err = _validate_https_url(
                    github_link, require_github_blob=True
                )
                if not link_ok:
                    reason = f"3★+ non-suite links.github invalid: {link_err}"
                    errors.append(f"named {resolved_id} ({rel_path}): {reason}")
                    malformed_evidence.append(
                        {
                            "kind": "named",
                            "id": resolved_id,
                            "path": rel_path,
                            "index": "links.github",
                            "reason": reason,
                        }
                    )

            if missing_reasons:
                reason = "; ".join(missing_reasons)
                errors.append(f"named {resolved_id} ({rel_path}): {reason}")
                missing_coverage.append(
                    {"kind": "named", "id": resolved_id, "path": rel_path, "reason": reason}
                )
                records.append(
                    {
                        "kind": "named",
                        "id": resolved_id,
                        "contributor": contrib_str,
                        "genericSkillRef": generic_ref,
                        "level": level,
                        "status": fm.get("status"),
                        "isSuite": is_suite,
                        "suiteComponents": list(suite_components) if is_suite else [],
                        "links": links_obj,
                        "path": rel_path,
                        "disposition": "missing-coverage",
                        "dispositionProof": "",
                        "reason": reason,
                        "evidenceCount": row_count,
                        "evidenceTypes": ev_types,
                        "evidenceUrls": ev_urls,
                        "evidenceDigest": ev_digest,
                        "contentDigest": cont_digest,
                    }
                )
                named_missing += 1
                continue

            disp, disp_reason, disp_proof, disp_err = _resolve_disposition(
                resolved_id, "named", rel_path, effective_dispositions
            )
            if disp_err:
                errors.append(disp_err)
            if disp == "missing-coverage":
                named_missing += 1
                missing_coverage.append(
                    {
                        "kind": "named",
                        "id": resolved_id,
                        "path": rel_path,
                        "reason": disp_reason or "unreviewed: missing per-record audit disposition receipt",
                    }
                )
            else:
                named_reviewed += 1

            records.append(
                {
                    "kind": "named",
                    "id": resolved_id,
                    "contributor": contrib_str,
                    "genericSkillRef": str(generic_ref).strip(),
                    "level": str(level).strip(),
                    "status": fm.get("status"),
                    "isSuite": is_suite,
                    "suiteComponents": list(suite_components) if is_suite else [],
                    "links": links_obj,
                    "path": rel_path,
                    "evidenceCount": row_count,
                    "evidenceTypes": ev_types,
                    "evidenceUrls": ev_urls,
                    "evidenceDigest": ev_digest,
                    "contentDigest": cont_digest,
                    "disposition": disp,
                    "dispositionProof": disp_proof,
                    "reason": disp_reason,
                }
            )

    coverage_complete = (
        named_missing == 0
        and generic_missing == 0
        and len(missing_coverage) == 0
        and len(errors) == 0
        and len(malformed_evidence) == 0
        and dispositions_valid
        and nodes_dir.is_dir()
        and named_dir.is_dir()
    )

    return {
        "namedTotal": named_total,
        "namedReviewed": named_reviewed,
        "namedMissing": named_missing,
        "genericTotal": generic_total,
        "genericReviewed": generic_reviewed,
        "genericMissing": generic_missing,
        "suiteCount": suite_count,
        "contributorCount": len(contributors),
        "evidenceRowTotal": evidence_row_total,
        "malformedEvidenceCount": len(malformed_evidence),
        "duplicateEvidenceCount": len(duplicate_evidence),
        "records": records,
        "missingCoverage": missing_coverage,
        "malformedEvidence": malformed_evidence,
        "duplicateEvidence": duplicate_evidence,
        "errors": errors,
        "coverageComplete": coverage_complete,
        "inventoryDigest": compute_inventory_digest(records),
    }
