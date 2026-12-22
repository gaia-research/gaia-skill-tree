"""Reading and judging ``founder/steward/decisions/*.json``.

Whether a founder decision record is well formed decides what an executor may do on
its strength, so this is Steward authority and sits on the merge gate's absolute
floor (docs/adr/0001-steward-one-shot.md). How the desk shows a record is
presentation and stays in ``desk.py``, which re-exports these names.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Mapping

DECISION_RECORD_SCHEMA = "steward-decision-v1"
DECISIONS_RELATIVE_DIR = "founder/steward/decisions"

_RECORD_KEYS = frozenset({
    "schemaVersion", "id", "status", "decision", "whyItMatters", "evidence",
    "recommended", "alternative", "unblocks", "links",
})
_RECORD_OPTIONAL_KEYS = frozenset({
    "resolution", "landedIn", "authorizedDebtIds", "authorizedWorkItems", "authorizedTargets",
    "credentialFindings",
})
# One credential-shaped finding by exact identity: never the matched value, never a line number.
_CREDENTIAL_FINDING_KEYS = frozenset({"path", "pattern", "fingerprint", "occurrence", "contextSha256"})
_RECORD_ID = re.compile(r"[a-z0-9][a-z0-9._-]{0,127}")
_MAX_RECORD_BYTES = 64 * 1024


def load_decision_records(repo_root: Path) -> tuple[dict, ...]:
    """Read ``founder/steward/decisions/*.json`` without ever raising.

    Every file yields exactly one mapping carrying a ``_source`` key (its
    repo-relative path).  A file that cannot be read or parsed yields
    ``{"_source": ..., "_error": ...}`` so ``build_desk`` can surface it as an
    operation instead of dropping it.  Validation lives in ``build_desk``.
    """

    directory = Path(repo_root) / DECISIONS_RELATIVE_DIR
    try:
        if not directory.exists() and not directory.is_symlink():
            return ()  # no records directory is the normal, quiet case
        if directory.is_symlink() or not directory.is_dir():
            raise OSError("not a regular directory")
        with os.scandir(directory) as entries:
            paths = sorted(
                directory / entry.name for entry in entries if entry.name.endswith(".json")
            )
    except OSError as exc:
        # Present but unusable: say so, rather than looking like "no decisions".
        return ({"_source": DECISIONS_RELATIVE_DIR, "_error": f"directory unreadable: {exc}"},)
    records: list[dict] = []
    for path in paths:
        source = f"{DECISIONS_RELATIVE_DIR}/{path.name}"
        try:
            if path.is_symlink() or not path.is_file():
                raise ValueError("not a regular file")
            raw = path.read_bytes()
            if len(raw) > _MAX_RECORD_BYTES:
                raise ValueError(f"exceeds {_MAX_RECORD_BYTES} bytes")
            parsed = json.loads(raw.decode("utf-8"))
        # ValueError covers UnicodeDecodeError and JSONDecodeError; pathological
        # nesting raises RecursionError and a huge literal can raise MemoryError.
        except (OSError, ValueError, RecursionError, MemoryError) as exc:
            records.append({"_source": source, "_error": f"unreadable: {type(exc).__name__}: {exc}"[:240]})
            continue
        if not isinstance(parsed, dict):
            records.append({"_source": source, "_error": "top level must be a JSON object"})
            continue
        records.append({**parsed, "_source": source})
    return tuple(records)


def _credentialFindingsValid(value: Any) -> bool:
    """A non-empty list of exact, distinct finding identities and nothing else."""

    if not isinstance(value, list) or not value:
        return False
    seen = set()
    for item in value:
        if (
            not isinstance(item, dict)
            or set(item) != _CREDENTIAL_FINDING_KEYS
            or not all(isinstance(item[key], str) and item[key].strip() for key in ("path", "pattern"))
            or not isinstance(item["fingerprint"], str) or not re.fullmatch(r"[0-9a-f]{12}", item["fingerprint"])
            or not isinstance(item["contextSha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", item["contextSha256"])
            or type(item["occurrence"]) is not int or item["occurrence"] < 0
        ):
            return False
        seen.add((item["path"], item["pattern"], item["fingerprint"], item["occurrence"]))
    return len(seen) == len(value)


def _check_record(record: Mapping[str, Any]) -> str | None:
    """Return why a record is malformed, or None when it is valid."""

    if "_error" in record:
        return str(record["_error"])
    body = {key: value for key, value in record.items() if not str(key).startswith("_")}
    if body.get("schemaVersion") != DECISION_RECORD_SCHEMA:
        return f"schemaVersion must be {DECISION_RECORD_SCHEMA!r}"
    missing = sorted(_RECORD_KEYS - set(body))
    extra = sorted(set(body) - _RECORD_KEYS - _RECORD_OPTIONAL_KEYS)
    if missing:
        return "missing keys: " + ", ".join(missing)
    if extra:
        return "unknown keys: " + ", ".join(extra)
    identifier = body["id"]
    if not isinstance(identifier, str) or not _RECORD_ID.fullmatch(identifier):
        return "id must be a lowercase identifier"
    source = record.get("_source")
    if isinstance(source, str) and Path(source).stem != identifier:
        return f"id {identifier!r} does not match the file name"
    if body["status"] not in ("open", "decided"):
        return "status must be 'open' or 'decided'"
    if "resolution" in body and (not isinstance(body["resolution"], str) or not body["resolution"].strip()):
        return "resolution must be a non-empty string when present"
    if "landedIn" in body and (not isinstance(body["landedIn"], str) or not body["landedIn"].strip()):
        return "landedIn must be a non-empty string when present"
    if "authorizedDebtIds" in body and (
        not isinstance(body["authorizedDebtIds"], list)
        or not all(isinstance(item, str) and item.strip() for item in body["authorizedDebtIds"])
    ):
        return "authorizedDebtIds must be a list of non-empty strings when present"
    if "authorizedTargets" in body and (
        not isinstance(body["authorizedTargets"], list)
        or not all(
            isinstance(item, dict)
            and isinstance(item.get("runId"), str) and item["runId"].strip()
            and isinstance(item.get("debtId"), str) and item["debtId"].strip()
            for item in body["authorizedTargets"]
        )
    ):
        return "authorizedTargets must be a list of mappings with non-empty runId and debtId"
    if "authorizedWorkItems" in body and (
        not isinstance(body["authorizedWorkItems"], list)
        or not all(isinstance(item, str) and item.strip() for item in body["authorizedWorkItems"])
    ):
        return "authorizedWorkItems must be a list of non-empty strings when present"
    if "credentialFindings" in body and not _credentialFindingsValid(body["credentialFindings"]):
        return "credentialFindings must list distinct findings by path, pattern, fingerprint, occurrence and contextSha256"
    for key in ("decision", "whyItMatters", "recommended", "alternative", "unblocks"):
        if not isinstance(body[key], str) or not body[key].strip():
            return f"{key} must be a non-empty string"
    for key in ("evidence", "links"):
        value = body[key]
        if not isinstance(value, list) or not all(isinstance(item, str) and item.strip() for item in value):
            return f"{key} must be a list of non-empty strings"
    return None
