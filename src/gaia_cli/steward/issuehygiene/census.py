"""Census input for issue hygiene: schema ``steward-github-census-v1`` (contract section 3.1).

The census is a driver-written snapshot of open GitHub issues and pull requests plus
recently closed rows. This module only reads and judges it: it never fetches anything
and never raises on bad data. Anything unusable is reported through ``CensusStatus``
with machine-readable reasons, so the caller can fail closed.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from gaia_cli.steward.clock import utcNow

SCHEMA_VERSION = "steward-github-census-v1"
COMPLETE = "complete"
INCOMPLETE = "incomplete"
STALE = "stale"
MISSING = "missing"
STATUSES = (COMPLETE, INCOMPLETE, STALE, MISSING)
SECTIONS = ("issues", "pulls")
# Closed umbrella history (founder ruling #6): every closed issue carrying an umbrella label, with no age window.
# It is a label-scoped section beside the windowed ``recentlyClosed`` rows and never makes the census incomplete:
# when it is missing or unusable, only the umbrella-dependent operations are not evaluated.
CLOSED_UMBRELLAS = "closedUmbrellas"
UMBRELLA_LABELS = ("upstream:release", "upstream:bootstrap")


def bodySha256(text: str | None) -> str:
    """Hex sha256 of a body as UTF-8. A null body hashes as the empty string."""
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def parseTimestamp(value: Any) -> datetime | None:
    """Parse an RFC 3339 timestamp such as ``2026-10-21T19:00:00Z``; None when unparsable."""
    if not isinstance(value, str) or not value:
        return None
    text = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


@dataclass(frozen=True)
class CensusStatus:
    """Verdict on a census: one of STATUSES plus every reason that contributed."""

    status: str
    reasons: tuple[str, ...] = ()

    @property
    def complete(self) -> bool:
        return self.status == COMPLETE


@dataclass(frozen=True)
class Census:
    """A loaded census document with its verdict. ``document`` is None when nothing parsed."""

    document: dict | None
    status: CensusStatus
    source: str = ""

    def rows(self, field: str = "issues") -> list[dict]:
        if not isinstance(self.document, dict):
            return []
        value = self.document.get(field)
        if not isinstance(value, list):
            return []
        return [row for row in value if isinstance(row, dict)]

    def openIssues(self) -> list[dict]:
        """Open rows that are issues (not pull requests)."""
        return [row for row in self.rows("issues") if not row.get("isPullRequest")]

    def openPulls(self) -> list[dict]:
        """Open rows that are pull requests."""
        return [row for row in self.rows("issues") if row.get("isPullRequest")]

    def byNumber(self) -> dict[int, dict]:
        """Every open row (issues and pulls) keyed by number."""
        return {row["number"]: row for row in self.rows("issues") if isinstance(row.get("number"), int)}

    def closedUmbrellaHistory(self) -> tuple[list[dict] | None, tuple[str, ...]]:
        """See :func:`closedUmbrellaHistory`."""
        return closedUmbrellaHistory(self.document)

    def mergedPulls(self) -> list[dict]:
        """Merged pull requests from open and recently closed rows (``isPullRequest`` with ``mergedAt``)."""
        found = []
        for field in ("issues", "recentlyClosed"):
            for row in self.rows(field):
                if row.get("isPullRequest") and row.get("mergedAt"):
                    found.append(row)
        return found


def closedUmbrellaHistory(document: Any) -> tuple[list[dict] | None, tuple[str, ...]]:
    """The no-window closed umbrella rows of a census, or ``(None, reasons)`` when that history is not usable.

    Usable means a ``closedUmbrellas`` section that declares itself complete, covers the umbrella labels, and holds
    only unique closed non-pull-request rows whose bodies match their recorded digests. Anything else is not
    evaluated: the caller must skip umbrella-dependent decisions, and nothing else depends on this section.
    """
    if not isinstance(document, dict):
        return None, ("census-unreadable",)
    section = document.get(CLOSED_UMBRELLAS)
    if not isinstance(section, dict):
        return None, ("closed-umbrella-history-absent",)
    if section.get("complete") is not True:
        reason = section.get("reason")
        return None, (f"closed-umbrella-history-incomplete:{reason if isinstance(reason, str) else 'unknown'}"[:160],)
    if sorted(section.get("labels") or []) != sorted(UMBRELLA_LABELS):
        return None, ("closed-umbrella-history-labels-differ",)
    items = section.get("items")
    if not isinstance(items, list):
        return None, ("closed-umbrella-history-items-not-a-list",)
    rows: list[dict] = []
    seen: set = set()
    for row in items:
        if not isinstance(row, dict) or not isinstance(row.get("number"), int) or isinstance(row.get("number"), bool):
            return None, ("closed-umbrella-history-row-malformed",)
        if row["number"] in seen or row.get("state") != "closed" or row.get("isPullRequest"):
            return None, (f"closed-umbrella-history-row-invalid:#{row['number']}",)
        if rowProblems(row, "closedUmbrellas"):
            return None, (f"closed-umbrella-history-body-mismatch:#{row['number']}",)
        seen.add(row["number"])
        rows.append(row)
    return rows, ()


def closedOnlyIncomplete(census: "Census") -> bool:
    """Whether the census is incomplete solely because its closed-history walk failed.

    The collector marks ``completeness.open`` and ``completeness.closed`` separately. When the open inventory is
    complete and every reason traces to the issues and pulls sections that the closed failure also marks, the
    open inventory is still sound: only operations that need closed history have nothing to stand on. Any other
    defect (a stale census, a bad body hash, an unknown schema, an incomplete open walk) keeps this False.
    """

    document = census.document
    if census.status.status != INCOMPLETE or not isinstance(document, dict):
        return False
    completeness = document.get("completeness")
    if not isinstance(completeness, dict):
        return False
    opened, closed = completeness.get("open"), completeness.get("closed")
    if not (isinstance(opened, dict) and opened.get("complete") is True):
        return False
    if not (isinstance(closed, dict) and closed.get("complete") is False):
        return False
    allowed = tuple(f"{section}-{kind}" for section in SECTIONS for kind in ("complete-false", "pages-mismatch"))
    return bool(census.status.reasons) and all(reason.startswith(allowed) for reason in census.status.reasons)


def closedTelemetry(census: "Census") -> str:
    """One bounded line of the collector's closed-history telemetry: provider, pagination, auth, count, refusal."""

    document = census.document if isinstance(census.document, dict) else {}
    history = document.get("closedHistory")
    if not isinstance(history, dict):
        return "no closed-history telemetry recorded"
    pagination = history.get("pagination") if isinstance(history.get("pagination"), dict) else {}
    count = history.get("count") if isinstance(history.get("count"), dict) else {}
    attempts = history.get("attempts") if isinstance(history.get("attempts"), list) else []
    parts = (
        f"provider {str(history.get('provider'))[:20]}",
        f"auth {str(history.get('auth'))[:20]}",
        f"pages {str(pagination.get('pagesFetched'))[:8]}",
        f"count {str(count.get('value'))[:12]} (verified {count.get('verified') is True})",
        f"attempts {len(attempts)}",
        f"refusal {str(history.get('refusal'))[:60]}",
    )
    return ", ".join(parts)


def rowProblems(row: dict, label: str) -> list[str]:
    reasons = []
    number = row.get("number", "?")
    if "body" not in row:
        reasons.append(f"{label}-row-missing-body:#{number}")
        return reasons
    recorded = row.get("bodySha256")
    if not isinstance(recorded, str) or recorded != bodySha256(row.get("body")):
        reasons.append(f"{label}-body-sha256-mismatch:#{number}")
    return reasons


def validateCensus(raw: Any, now: Any, maxAgeSeconds: int) -> CensusStatus:
    """Judge a parsed census document. Never raises on bad data.

    Precedence: missing > incomplete > stale > complete. All reasons are reported.
    ``now`` may be a datetime or an RFC 3339 string.
    """
    if not isinstance(raw, dict):
        return CensusStatus(MISSING, ("not-an-object",))
    reasons: list[str] = []
    level = COMPLETE
    schema = raw.get("schemaVersion")
    if schema != SCHEMA_VERSION:
        reasons.append(f"unknown-schema-version:{schema}")
        level = INCOMPLETE

    completeness = raw.get("completeness")
    if not isinstance(completeness, dict):
        reasons.append("completeness-missing")
        level = INCOMPLETE
        completeness = {}
    for section in SECTIONS:
        info = completeness.get(section)
        if not isinstance(info, dict):
            reasons.append(f"{section}-completeness-missing")
            level = INCOMPLETE
            continue
        if info.get("complete") is not True:
            reasons.append(f"{section}-complete-false")
            level = INCOMPLETE
        fetched = info.get("pagesFetched")
        expected = info.get("expectedPages")
        if fetched != expected or not isinstance(fetched, int):
            reasons.append(f"{section}-pages-mismatch:{fetched}/{expected}")
            level = INCOMPLETE
        # itemCount is what the listing returned: "issues" counts every open row (pull requests included,
        # as GitHub's issues endpoint lists them) and "pulls" counts the pull-request rows.
        openRows = raw.get("issues") if isinstance(raw.get("issues"), list) else []
        openRows = [row for row in openRows if isinstance(row, dict)]
        wanted = len(openRows) if section == "issues" else sum(1 for row in openRows if row.get("isPullRequest"))
        if info.get("itemCount") != wanted:
            reasons.append(f"{section}-item-count-mismatch:{info.get('itemCount')}/{wanted}")
            level = INCOMPLETE

    for field in ("issues", "recentlyClosed"):
        value = raw.get(field, [])
        if not isinstance(value, list):
            reasons.append(f"{field}-not-a-list")
            level = INCOMPLETE
            continue
        seen: set = set()
        for row in value:
            if not isinstance(row, dict):
                reasons.append(f"{field}-row-not-an-object")
                level = INCOMPLETE
                continue
            rowReasons = rowProblems(row, field)
            if rowReasons:
                reasons.extend(rowReasons)
                level = INCOMPLETE
            number = row.get("number")
            if field == "issues":
                # B8 LOW: the open listing holds each number once, and every row in it is open.
                if number in seen:
                    reasons.append(f"issues-duplicate-number:#{number}")
                    level = INCOMPLETE
                seen.add(number)
                if row.get("state") != "open":
                    reasons.append(f"issues-row-not-open:#{number}")
                    level = INCOMPLETE

    fetchedAt = parseTimestamp(raw.get("fetchedAt"))
    nowAt = now if isinstance(now, datetime) else parseTimestamp(now)
    if fetchedAt is None or nowAt is None:
        reasons.append("fetchedAt-unparsable")
        level = INCOMPLETE
    else:
        if nowAt.tzinfo is None:
            nowAt = nowAt.replace(tzinfo=timezone.utc)
        age = (nowAt - fetchedAt).total_seconds()
        # ``now`` is when the scan started; a census refreshed since then is not from the future.
        if fetchedAt > utcNow():
            reasons.append("fetchedAt-in-future")
            level = INCOMPLETE
        elif age > maxAgeSeconds:
            reasons.append(f"fetchedAt-too-old:{int(age)}s")
            if level == COMPLETE:
                level = STALE
    return CensusStatus(level, tuple(reasons))


def loadCensus(path: str | Path, now: Any = None, maxAgeSeconds: int = 6 * 3600) -> Census:
    """Read a census file. A missing or unparsable file yields ``missing``; never raises.

    ``now`` defaults to the current UTC time. ``maxAgeSeconds`` defaults to six hours.
    """
    source = str(path)
    if now is None:
        now = utcNow()
    target = Path(path)
    if not target.is_file():
        return Census(None, CensusStatus(MISSING, ("file-missing",)), source)
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return Census(None, CensusStatus(MISSING, ("unparsable-json",)), source)
    status = validateCensus(raw, now, maxAgeSeconds)
    document = raw if isinstance(raw, dict) else None
    return Census(document, status, source)


__all__ = [
    "SCHEMA_VERSION",
    "STATUSES",
    "COMPLETE",
    "INCOMPLETE",
    "STALE",
    "MISSING",
    "Census",
    "CensusStatus",
    "bodySha256",
    "CLOSED_UMBRELLAS",
    "UMBRELLA_LABELS",
    "closedUmbrellaHistory",
    "closedOnlyIncomplete",
    "closedTelemetry",
    "loadCensus",
    "parseTimestamp",
    "validateCensus",
]
