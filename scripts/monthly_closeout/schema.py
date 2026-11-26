"""Schema constants and strict UTC cutoff helpers for monthly closeout."""

from __future__ import annotations

import calendar
import re
from datetime import datetime, timezone
from typing import Any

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
    last_day = calendar.monthrange(year, month_num)[1]

    window_start = datetime(year, month_num, 1, 0, 0, 0, tzinfo=timezone.utc)
    month_end = datetime(
        year, month_num, last_day, 23, 59, 59, tzinfo=timezone.utc
    )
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
