"""Schema constants and strict UTC cutoff helpers for monthly closeout."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlsplit

SCHEMA_VERSION = "monthly-closeout-v1"

MODES = ("read-only", "cleanup", "publish-draft")
CUTOFF_STATUSES = ("provisional", "final")
RECORD_DISPOSITIONS = (
    "reviewed-no-change",
    "proposed-change",
    "blocked",
    "missing-coverage",
)
ITEM_STAGES = (
    "observation",
    "candidate-lead",
    "verified-finding",
    "proposed-canonical-action",
    "approved-consequence",
    "published-change",
)
VERIFICATION_PASS_OUTCOMES = frozenset({"verified", "confirmed", "passed"})
VERIFICATION_REJECTED_OUTCOMES = frozenset({"rejected", "refuted", "failed", "false-positive"})
VERIFICATION_COMPLETED_OUTCOMES = VERIFICATION_PASS_OUTCOMES | VERIFICATION_REJECTED_OUTCOMES
VERIFICATION_PENDING_OUTCOMES = frozenset({"pending", "in-progress", "queued", "deferred"})
VALID_VERIFICATION_OUTCOMES = VERIFICATION_COMPLETED_OUTCOMES | VERIFICATION_PENDING_OUTCOMES
ADVANCED_FINDING_STAGES = frozenset(
    {
        "verified-finding",
        "proposed-canonical-action",
        "approved-consequence",
        "published-change",
    }
)
HUMAN_GATED_BOUNDARIES = (
    "canonical-rank-mutation",
    "canonical-tm-mutation",
    "canonical-origin-mutation",
    "canonical-evidence-mutation",
    "schema-adoption",
    "policy-change",
    "website-production-publish",
    "release-promotion",
    "final-merge",
)
RANK_KINDS = frozenset({"rank-correction", "rank-delta", "rank-change"})
CANONICAL_EVIDENCE_TYPES = (
    "repo-own",
    "github-stars-own",
    "social-signal",
    "benchmark-result",
    "arxiv",
    "peer-review",
    "proxy-containment",
    "verifier-attestation",
    "fusion-recipe",
    "self-attestation",
    "npm-downloads",
    "engagement",
)
EVIDENCE_TYPE_ALIASES: dict[str, str] = {"repo": "repo-own"}

_RFC3339_UTC_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|\+00:00)$"
)
_MONTH_RE = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")
HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
ACTIVITY_CATEGORIES = (
    "upstreamUpdates",
    "challengerLeads",
    "metaFindings",
    "intakeQueue",
    "issuesAndPrs",
    "stewardReceipts",
)
REQUIRED_PARITY_SURFACES = (
    "docs/graph/ledger/data.json",
    "docs/api/v1/leaderboard.json",
    "docs/graph/named/index.json",
)
RECOMMENDATION_CATEGORIES = (
    "safe-automation-refactor",
    "policy-or-schema-gate",
)


def normalize_url(url: str) -> str:
    """Normalize an HTTPS URL for intra-skill duplicate detection."""
    parsed = urlsplit(url.strip())
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower()
    port = f":{parsed.port}" if parsed.port else ""
    path = parsed.path.rstrip("/") or "/"
    query = f"?{parsed.query}" if parsed.query else ""
    return f"{scheme}://{host}{port}{path}{query}"


def compute_finding_id(
    kind: str,
    target_id: str,
    normalized_url: str,
    notes: str,
    explicit_finding_id: Any = None,
) -> str:
    """Return explicit findingId or derive deterministic 12-hex finding ID."""
    if isinstance(explicit_finding_id, str) and explicit_finding_id.strip():
        return explicit_finding_id.strip()
    digest = hashlib.sha256(
        f"{normalized_url}|{notes}".encode("utf-8")
    ).hexdigest()[:12]
    return f"{kind}:{target_id}:{digest}"


def _canonical_evidence_row(row: Any) -> dict[str, Any]:
    if not isinstance(row, dict):
        return {"_malformed": str(row)}
    normalized: dict[str, Any] = {}
    for key, val in row.items():
        if key in ("type", "url", "source"):
            continue
        normalized[key] = val
    raw_type = row.get("type")
    if isinstance(raw_type, str):
        normalized["type"] = EVIDENCE_TYPE_ALIASES.get(raw_type, raw_type)
    else:
        normalized["type"] = raw_type
    raw_url = row.get("url") if "url" in row else row.get("source")
    if isinstance(raw_url, str) and raw_url.strip():
        cleaned = raw_url.strip()
        normalized["url"] = (
            normalize_url(cleaned)
            if cleaned.lower().startswith("https://")
            else cleaned.lower()
        )
    else:
        normalized["url"] = raw_url
    return normalized


def compute_evidence_digest(raw_evidence: Any) -> str:
    """Compute SHA-256 digest of canonical sorted normalized evidence rows."""
    if raw_evidence is None:
        canonical_rows: Any = []
    elif not isinstance(raw_evidence, list):
        canonical_rows = {"_invalid": str(raw_evidence)}
    else:
        norm_rows = [_canonical_evidence_row(row) for row in raw_evidence]
        canonical_rows = sorted(
            norm_rows,
            key=lambda item: json.dumps(item, sort_keys=True, separators=(",", ":"), default=str),
        )
    payload = json.dumps(canonical_rows, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def compute_content_digest(payload: Any) -> str:
    """Compute SHA-256 digest of canonical JSON content (node JSON or frontmatter+body)."""
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def compute_inventory_digest(records: list[dict[str, Any]]) -> str:
    """Compute canonical SHA-256 digest over coverage records."""
    canonical = sorted(
        (
            {
                "kind": rec["kind"],
                "id": rec["id"],
                "type": rec.get("type"),
                "level": rec.get("level"),
                "genericSkillRef": rec.get("genericSkillRef"),
                "prerequisites": rec.get("prerequisites", []),
                "suiteComponents": rec.get("suiteComponents", []),
                "evidenceCount": rec.get("evidenceCount", 0),
                "evidenceUrls": rec.get("evidenceUrls", []),
                "evidenceDigest": rec.get("evidenceDigest"),
                "contentDigest": rec.get("contentDigest"),
                "disposition": rec.get("disposition"),
            }
            for rec in records
        ),
        key=lambda item: (item["kind"], item["id"]),
    )
    payload = json.dumps(canonical, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def compute_snapshot_digest(snapshot: dict[str, Any]) -> str:
    """Compute canonical SHA-256 digest over a generics/namedSkills snapshot dict."""
    payload = json.dumps(
        {
            "generics": snapshot.get("generics", {}),
            "namedSkills": snapshot.get("namedSkills", {}),
        },
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def parse_utc_timestamp(value: str) -> datetime:
    """Parse a strict RFC3339 UTC timestamp ending in ``Z`` or ``+00:00``."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Timestamp must be a non-empty RFC3339 UTC string")
    raw = value.strip()
    if not _RFC3339_UTC_RE.fullmatch(raw):
        raise ValueError(
            f"Timestamp {value!r} must be strict RFC3339 UTC ending in 'Z' or '+00:00'"
        )
    normalized = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError(f"Timestamp {value!r} must resolve to UTC")
    return parsed.astimezone(timezone.utc)


def format_utc_timestamp(dt: datetime) -> str:
    """Format an aware datetime as canonical RFC3339 UTC ``YYYY-MM-DDTHH:MM:SSZ``."""
    if dt.tzinfo is None:
        raise ValueError("Datetime must be timezone-aware")
    utc_dt = dt.astimezone(timezone.utc)
    return utc_dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def compute_month_end_utc(year: int, month_num: int) -> datetime:
    """Return the exclusive next-month UTC boundary (``YYYY-MM-01T00:00:00Z`` of next month)."""
    if month_num == 12:
        return datetime(year + 1, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    return datetime(year, month_num + 1, 1, 0, 0, 0, tzinfo=timezone.utc)


def compute_cutoff_window(
    month: str,
    now_utc: datetime,
    tz: str = "UTC",
    cutoff_override: str | None = None,
) -> dict[str, Any]:
    """Compute the UTC closeout window and provisional/final cutoff status."""
    if not isinstance(month, str):
        raise ValueError("month must be a string in YYYY-MM format")
    match = _MONTH_RE.fullmatch(month.strip())
    if not match:
        raise ValueError(f"Invalid month {month!r}; expected YYYY-MM")
    if tz != "UTC":
        raise ValueError(f"Unsupported timezone {tz!r}; only 'UTC' is supported")
    if not isinstance(now_utc, datetime) or now_utc.tzinfo is None:
        raise ValueError("now_utc must be a timezone-aware datetime")

    run_dt = now_utc.astimezone(timezone.utc)
    year = int(match.group(1))
    month_num = int(match.group(2))

    window_start = datetime(year, month_num, 1, 0, 0, 0, tzinfo=timezone.utc)
    month_end = compute_month_end_utc(year, month_num)
    if cutoff_override is not None:
        cutoff_dt = parse_utc_timestamp(cutoff_override)
        if cutoff_dt < window_start:
            raise ValueError(
                f"cutoff {cutoff_override!r} cannot precede windowStartUtc "
                f"{format_utc_timestamp(window_start)}"
            )
    else:
        cutoff_dt = month_end

    early_cutoff_override = cutoff_dt < month_end
    effective_cutoff = max(cutoff_dt, month_end)
    cutoff_status = "provisional" if run_dt < effective_cutoff else "final"
    return {
        "month": f"{year:04d}-{month_num:02d}",
        "tz": "UTC",
        "windowStartUtc": format_utc_timestamp(window_start),
        "monthEndUtc": format_utc_timestamp(month_end),
        "cutoffUtc": format_utc_timestamp(effective_cutoff),
        "requestedCutoffUtc": format_utc_timestamp(cutoff_dt),
        "runAtUtc": format_utc_timestamp(run_dt),
        "cutoffStatus": cutoff_status,
        "cutoffOverrideApplied": cutoff_override is not None,
        "earlyCutoffOverride": early_cutoff_override,
    }
