#!/usr/bin/env python3
"""Prefill credential disposition records for humans and verifiers (#2283).

``draft <debtId>`` rescans the checkout and emits one record skeleton per live
finding of that debt, with path, line (informational), pattern, fingerprint,
occurrence and the stable-source-context hash prefilled. The debt id may be
the file's ``credential_leak`` or ``credential_review`` debt; records always
carry the stable ``credential_leak`` id. It never sets policy, disposition,
evidence or author (a builder's judgement), nor verifiedBy, verifiedAt or
verificationReceipt (an independent verifier's attestation, stamped by the
lead's integrate step from a recorded agent.verify outcome). A skeleton is inert, because the Steward
consumer rejects any record with an empty field, so drafting cannot resolve or
exempt anything.

Text describes a flagged line and never quotes it. ``recordProblems`` is the
shared check: anything the secret scanner itself would flag becomes a new
finding once the file is committed (#2770). It covers every field of a record or
receipt and the file as it is written, not the evidence text alone. ``draft``
refuses to emit such a skeleton (a repository path can have the shape too),
``draft --write`` reports one already in place, and ``hash`` refuses one. They
name the field and the pattern, never the text. ``draft`` also refuses a finding
that sits inside a disposition file: rewrite that text, because a record about a
record never ends.

    python scripts/steward_credential_disposition.py draft <debtId>
    python scripts/steward_credential_disposition.py draft <debtId> --write
    python scripts/steward_credential_disposition.py hash <record.json>

``hash`` prints the reviewed-content sha256 a verification receipt must list for
a record (the record without verifiedBy, verifiedAt and verificationReceipt).

Default output is a JSON array on stdout. ``--write`` creates one file per
finding under founder/steward/security-dispositions/, refuses to overwrite, and
prints on stderr which fields the builder fills and the allowed values.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPOROOT = Path(__file__).resolve().parents[1]
if str(REPOROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPOROOT / "src"))

from gaia_cli.steward import credentialDispositions as records  # noqa: E402
from gaia_cli.steward.models import Subject, debtIdFor  # noqa: E402
from gaia_cli.steward.primitives.redact import scrub  # noqa: E402
from gaia_cli.steward.sensors_security import SecretScanSensor, _SecretTally  # noqa: E402


# Field names that may be printed. Any other key is free text, so it is described, never echoed.
KNOWNFIELDS = frozenset((*records._REQUIRED, "line", *(
    "receiptId", "action", "outcome", "dispatchRule", "reviewDebtId", "builderAgentId", "verifierAgentId",
    "recordedAt", "records",
)))


def scannerPatterns(label: str, text: str) -> set[str]:
    """The patterns the real scanner reports for ``text``; there is no second copy of its rules here."""

    return {finding["pattern"] for finding in SecretScanSensor._findings(label, text, _SecretTally())}


def _problem(label: str, pattern: str) -> str:
    return f"{label} matches the secret scanner's {pattern} pattern; describe the flagged line, never quote it"


def valuePatterns(value: object, label: str) -> set[str]:
    """Scanner patterns in ``value``, both as written and as JSON stores it (quotes and line breaks escaped)."""

    forms = [json.dumps(value), json.dumps(value, ensure_ascii=False)]
    forms += [item for item in (value if isinstance(value, list) else [value]) if isinstance(item, str)]
    return {name for text in forms for name in scannerPatterns(label, text)}


def evidenceProblems(value: object, label: str) -> list[str]:
    """Name every scanner pattern that ``value`` matches; the matched text is never returned."""

    return [_problem(label, name) for name in sorted(valuePatterns(value, label))]


def recordProblems(raw: bytes, label: str) -> list[str]:
    """Every way a file under the dispositions tree would itself be reported by the scanner (#2770).

    Two passes. Each field is checked on its own, so the message can name it. Then
    the whole file is checked exactly as the scanner reads it, because a key next to
    its value, two short fields on one line, or a file that is not JSON at all can
    match although no single field does.
    """

    text = raw.decode("utf-8", errors="replace")
    label = scrub(label)
    try:
        body = json.loads(text)
    except ValueError:
        body = None
    problems: list[str] = []
    named: set[str] = set()
    for key, value in (body.items() if isinstance(body, dict) else ()):
        field = f"{label}: {key if key in KNOWNFIELDS else 'an extra field'}"
        problems += [item for item in evidenceProblems(value, field) if item not in problems]
        named |= valuePatterns(value, field)
    unnamed = scannerPatterns(label, text) - named
    return problems + [_problem(f"{label}: the file as written", name) for name in sorted(unnamed)]


def _existingProblems(path: Path, label: str) -> list[str]:
    try:
        return recordProblems(path.read_bytes(), label)
    except OSError:
        return []


def recordBytes(skeleton: dict) -> bytes:
    return (json.dumps(skeleton, indent=2) + "\n").encode("utf-8")


def draftRecords(root: Path, debtId: str, observedAt: str = "1970-01-01T00:00:00Z") -> list[dict]:
    """Return skeletons for every current finding of ``debtId``; raise LookupError when it has none to draft."""

    scan = SecretScanSensor().scan_detailed(root, observedAt)
    subject = next(
        (
            item.subject.id
            for item in scan.observations
            if item.debt_id == debtId or records.reviewDebtId(item.subject.id) == debtId
        ),
        None,
    )
    if subject is None:
        raise LookupError(f"no credential finding currently produces {debtId}")
    if subject.startswith(records.RECORDDIR + "/"):
        raise LookupError(
            f"{subject} is itself a disposition file; rewrite the text the scanner flagged there. "
            "A disposition is never recorded for a disposition."
        )
    data = (root / subject).read_bytes()
    located = SecretScanSensor._locate(subject, data.decode("utf-8", errors="replace"), _SecretTally())
    findings = [item.finding for item in located]
    numbered = list(zip(located, records.occurrences(findings)))
    if debtId == records.reviewDebtId(subject):
        # A review dispatch covers the findings the founder sent to review; anything else in the file stays Class C.
        registry = records.loadRegistry(root)
        listed = [(item, index) for item, index in numbered
                  if registry.listed(subject, item.finding, index, item.contextHash)]
        numbered = listed or numbered
    return [
        {
            "schemaVersion": records.RECORDSCHEMA,
            "debtId": debtIdFor("credential_leak", Subject(type="source-file", id=subject)),
            "path": subject,
            "line": item.finding["line"],
            "pattern": item.finding["pattern"],
            "fingerprint": item.finding["fingerprint"],
            "occurrence": index,
            "contextSha256": item.contextHash,
            "policy": "",
            "disposition": "",
            "evidence": "",
            "author": "",
            "verifiedBy": "",
            "verifiedAt": "",
            "verificationReceipt": "",
            "founderRuling": records.RULINGID,
        }
        for item, index in numbered
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    draft = commands.add_parser("draft", help="prefill record skeletons for one debt id")
    draft.add_argument("debtId")
    draft.add_argument("--root", type=Path, default=REPOROOT)
    draft.add_argument("--write", action="store_true", help="write one file per finding instead of printing")
    hasher = commands.add_parser("hash", help="print the reviewed-content sha256 of one record file")
    hasher.add_argument("record", type=Path)
    args = parser.parse_args(argv)
    if args.command == "hash":
        try:
            raw = args.record.read_bytes()
            digest = records.contentSha256(json.loads(raw.decode("utf-8")))
            problems = recordProblems(raw, str(args.record))
        except (OSError, ValueError, AttributeError) as exc:
            print(f"cannot hash {args.record}: {exc}", file=sys.stderr)
            return 1
        if problems:
            print("\n".join(problems), file=sys.stderr)
            return 1
        print(digest)
        return 0
    root = args.root.resolve()
    try:
        skeletons = draftRecords(root, args.debtId)
    except LookupError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    refused = [
        problem for skeleton in skeletons
        for problem in recordProblems(recordBytes(skeleton), records.recordName(
            skeleton["debtId"], skeleton["fingerprint"], skeleton["occurrence"]))
    ]
    if refused:
        # Only the source path is text the scanner could match here, and a record cannot reword it.
        print("\n".join(refused), file=sys.stderr)
        print("no record was drafted; the finding stays open for the founder", file=sys.stderr)
        return 1
    if not args.write:
        print(json.dumps(skeletons, indent=2))
        return 0
    target = root / records.RECORDDIR
    target.mkdir(parents=True, exist_ok=True)
    for skeleton in skeletons:
        out = target / records.recordName(skeleton["debtId"], skeleton["fingerprint"], skeleton["occurrence"])
        if out.exists():
            for problem in _existingProblems(out, out.relative_to(root).as_posix()):
                print(problem, file=sys.stderr)
            print(f"refusing to overwrite {out.relative_to(root)}", file=sys.stderr)
            return 1
        out.write_bytes(recordBytes(skeleton))
        print(out.relative_to(root).as_posix())
    print(fillHint(), file=sys.stderr)
    return 0


def fillHint() -> str:
    """What a builder fills in each written skeleton, and with which values (#2854)."""

    return (
        "Fill these fields by editing each file above (they stay under the allowed path):\n"
        f"  policy: one of {', '.join(sorted(records.POLICYDECISIONS))}\n"
        f"  disposition: one of {', '.join(records.DISPOSITIONS)}\n"
        f"  evidence: specific, reproducible text of at least {records.MINEVIDENCE} characters; describe the line, never quote it\n"
        "  author: the agentId you report in your builder outcome (the receipt records it as builderAgentId)\n"
        "Leave verifiedBy, verifiedAt and verificationReceipt empty. Then run: python scripts/check_security_dispositions.py\n"
        "draft --write refuses to overwrite a record, so do not re-run it as proof; the checker is the proof."
    )


if __name__ == "__main__":
    raise SystemExit(main())
