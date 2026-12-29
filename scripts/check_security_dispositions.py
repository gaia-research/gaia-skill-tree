#!/usr/bin/env python3
"""Read-only guard for the #2283 evidence matrix and disposition records, never a secret allowlist.

Changed bytes require human re-review. This tool does not resolve debt, alter
Steward authority, or exempt anything from SecretScanSensor or scrub().

It also refuses any text that the secret scanner itself would flag, in the
matrix and in every file under founder/steward/security-dispositions/: records,
receipts and anything else, every field, as the file is written. Committing it
would open a new credential finding (#2770). It names the file, the field and
the pattern, never the text.

Every record and receipt also goes through the Steward consumer's own shape
checks (``validateRecord`` / ``validateReceipt`` in
``gaia_cli.steward.credentialDispositions``), so a record the consumer would
reject as "unknown disposition" fails here too (#2854). A draft whose verifier
stamp (verifiedBy, verifiedAt, verificationReceipt) is still empty is checked
on everything else and counted as unverified; a stamped record is also checked
against its receipt, as the consumer does.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

REPOROOT = Path(__file__).resolve().parents[1]
if str(REPOROOT) not in sys.path:
    sys.path.insert(0, str(REPOROOT))

from scripts.steward_credential_disposition import evidenceProblems, recordProblems, records, scrub  # noqa: E402

# Stand-ins used only to shape-check an unverified draft; never written anywhere.
_UNSTAMPED = {
    "verifiedBy": "unverified-draft-check",
    "verifiedAt": "1970-01-01T00:00:00Z",
    "verificationReceipt": "unverified-draft-check",
}
_HINTS = {
    "unknown disposition": "disposition must be one of: " + ", ".join(records.DISPOSITIONS),
    "unknown policy": "policy must be one of: " + ", ".join(sorted(records.POLICYDECISIONS)),
}

MATRIX = Path("docs/agents/security/2283-dispositions.json")


def checkDispositions(root: Path, document: dict) -> list[str]:
    """Check exact reviewed file bytes and canonical/mirror grouping, no writes."""
    problems = []
    rows = document.get("rows", [])
    if len(rows) != 39 or len({row.get("debtId") for row in rows}) != 39:
        problems.append("expected 39 unique credential finding ID strings")
    counts = {group: sum(row.get("group") == group for row in rows) for group in ("D1", "D2", "D3")}
    if counts != {"D1": 16, "D2": 14, "D3": 9}:
        problems.append("D1/D2/D3 row counts differ")
    for row in rows:
        identifier = row.get("debtId", "")
        if not identifier.startswith("debt:credential_leak:"):
            problems.append("unexpected debt kind")
        for key in ("sourcePath", "canonicalSource"):
            rel = Path(row[key])
            if rel.is_absolute() or ".." in rel.parts or str(rel) == ".":
                problems.append(f"unsafe {key}")
                continue
            full = root / rel
            if any((root / Path(*rel.parts[:index])).is_symlink() for index in range(1, len(rel.parts) + 1)):
                problems.append(f"symlinked {key}: {rel}")
                continue
            try:
                digest = hashlib.sha256(full.read_bytes()).hexdigest()
            except OSError:
                problems.append(f"unreadable {key}: {rel}")
                continue
            if digest != row["reviewedSourceSha256"]:
                problems.append(f"changed {key}: {rel}; classification requires re-review")
        findings = row.get("findings", [])
        if not findings or any(
            not re.fullmatch(r"[0-9a-f]{12}", finding.get("fingerprint", ""))
            or not isinstance(finding.get("line"), int)
            or finding["line"] < 1
            or finding.get("status") not in ("harmless", "fixture", "exposure", "unknown")
            or not finding.get("reason")
            for finding in findings
        ):
            problems.append(f"invalid finding evidence: {identifier}")
        for index, finding in enumerate(findings):
            problems.extend(evidenceProblems(finding.get("reason"), f"{identifier}: findings[{index}].reason"))
    return problems


def checkRecords(root: Path) -> list[str]:
    """Check the text of every file in the dispositions tree on disk, committed or not.

    The scanner reads every tracked file, so receipts, notes and nested folders
    are read here too. A ``.json`` file must also be a readable JSON object.
    """
    problems = []
    for path in sorted((root / records.RECORDDIR).rglob("*")):
        if path.is_dir() and not path.is_symlink():
            continue
        label = scrub(path.relative_to(root).as_posix())
        try:
            if path.is_symlink():
                raise ValueError("symlinked record")
            raw = path.read_bytes()
            if path.suffix == ".json" and not isinstance(json.loads(raw.decode("utf-8")), dict):
                raise ValueError("record is not an object")
        except OSError:
            problems.append(f"unreadable or malformed record: {label}")
            continue
        except ValueError:
            problems.append(f"unreadable or malformed record: {label}")
            if path.is_symlink():
                continue
        problems.extend(recordProblems(raw, label))
    return problems


def isUnstamped(body: object) -> bool:
    """A draft the lead has not stamped yet: all three verifier fields are exactly empty."""

    return isinstance(body, dict) and all(body.get(key) == "" for key in _UNSTAMPED)


def recordShapeProblem(body: object) -> str | None:
    """Why the consumer would reject this record's shape, or None. An unstamped draft is checked without its stamp."""

    if isUnstamped(body):
        body = {**body, **_UNSTAMPED}
    reason = records.validateRecord(body)
    return _HINTS.get(reason, reason) if reason else None


def _jsonFiles(root: Path) -> list[tuple[Path, str, object]]:
    """Every readable JSON object in the tree, with its scrubbed label; the rest is ``checkRecords``' to report."""

    found = []
    for path in sorted((root / records.RECORDDIR).rglob("*.json")):
        if path.is_symlink() or not path.is_file():
            continue
        label = scrub(path.relative_to(root).as_posix())
        try:
            raw = path.read_bytes()
            body = json.loads(raw.decode("utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(body, dict):
            continue
        if len(raw) > records._MAXBYTES:
            body = None  # the consumer refuses it before reading
        found.append((path, label, body))
    return found


def checkShapes(root: Path) -> list[str]:
    """Run the consumer's record and receipt checks on every JSON file in the tree.

    Receipts get ``validateReceipt``. Records get ``validateRecord``, and a
    stamped record is also checked against its receipt (``_receiptProblem``:
    same file's dispatch, verifier, ``author`` equal to the receipt's
    ``builderAgentId``, reviewed-content hash). An unstamped draft is checked on
    everything the builder fills. Names the file and the rule, never a field's text.
    """
    problems = []
    receiptdir = root / records.RECEIPTDIR
    files = _jsonFiles(root)
    receipts: dict[str, dict] = {}
    for path, label, body in files:
        if receiptdir not in path.parents:  # the consumer reads every JSON file under receipts/ as a receipt
            continue
        reason = "oversize receipt" if body is None else records.validateReceipt(body, path.stem)
        if reason:
            problems.append(f"{label}: {reason}")
        else:
            receipts[body["receiptId"]] = body
    for path, label, body in files:
        if receiptdir in path.parents:
            continue
        if body is None:
            reason = "oversize record"
        else:
            reason = recordShapeProblem(body)
            if reason is None and not isUnstamped(body):
                reason = records._receiptProblem(body, receipts)
        if reason:
            problems.append(f"{label}: {reason}")
    return problems


def unverifiedDrafts(root: Path) -> int:
    """How many records still carry an empty verifier stamp (the consumer does not accept them yet)."""

    return sum(
        1 for path, _, body in _jsonFiles(root)
        if (root / records.RECEIPTDIR) not in path.parents and isUnstamped(body)
    )


def checkMatrixText(raw: bytes) -> list[str]:
    """Check the matrix file itself as the scanner reads it, not only its ``reason`` fields."""
    return recordProblems(raw, MATRIX.as_posix())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPOROOT)
    args = parser.parse_args(argv)
    try:
        raw = (args.root / MATRIX).read_bytes()
        problems = checkDispositions(args.root, json.loads(raw.decode("utf-8")))
        problems += checkMatrixText(raw) + checkRecords(args.root) + checkShapes(args.root)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        print("security disposition matrix is unreadable or malformed")
        return 1
    if problems:
        print("\n".join(problems))
        return 1
    drafts = unverifiedDrafts(args.root)
    print(
        "39 matrix rows pass count, shape and reviewed-source-byte checks, and every disposition record and "
        "receipt passes the consumer's record, receipt and stamp checks"
        + (f" ({drafts} unverified draft(s) await a verifier's stamp and are not accepted yet)" if drafts else "")
        + "; identity and scanner authority are not authenticated here"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
