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

Evidence describes a flagged line and never quotes it. ``evidenceProblems`` is
the shared check: text the secret scanner itself would flag becomes a new
finding once the record is committed (#2770). ``hash`` refuses such a record,
and so does ``draft --write`` when it finds one already in place. Both name the
field and the pattern, never the text.

    python scripts/steward_credential_disposition.py draft <debtId>
    python scripts/steward_credential_disposition.py draft <debtId> --write
    python scripts/steward_credential_disposition.py hash <record.json>

``hash`` prints the reviewed-content sha256 a verification receipt must list for
a record (the record without verifiedBy, verifiedAt and verificationReceipt).

Default output is a JSON array on stdout. ``--write`` creates one file per
finding under founder/steward/security-dispositions/ and refuses to overwrite.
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
from gaia_cli.steward.sensors_security import SecretScanSensor, _SecretTally  # noqa: E402


def evidenceProblems(value: object, label: str) -> list[str]:
    """Name every scanner pattern that ``value`` matches; the matched text is never returned.

    The scanner decides, not a copy of its patterns. It reads the raw JSON file,
    where a quote or a line break is escaped, so the text is checked both as
    written and as JSON stores it.
    """

    forms = [json.dumps(value), json.dumps(value, ensure_ascii=False)]
    forms += [item for item in (value if isinstance(value, list) else [value]) if isinstance(item, str)]
    patterns = {
        finding["pattern"]
        for text in forms
        for finding in SecretScanSensor._findings(label, text, _SecretTally())
    }
    return [
        f"{label} matches the secret scanner's {name} pattern; describe the flagged line, never quote it"
        for name in sorted(patterns)
    ]


def _existingProblems(path: Path, label: str) -> list[str]:
    try:
        body = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return evidenceProblems(body.get("evidence"), f"{label}: evidence") if isinstance(body, dict) else []


def draftRecords(root: Path, debtId: str, observedAt: str = "1970-01-01T00:00:00Z") -> list[dict]:
    """Return skeletons for every current finding of ``debtId``; raise LookupError if none."""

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
            body = json.loads(args.record.read_text(encoding="utf-8"))
            problems = evidenceProblems(body.get("evidence"), f"{args.record}: evidence")
            digest = records.contentSha256(body)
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
        out.write_text(json.dumps(skeleton, indent=2) + "\n", encoding="utf-8")
        print(out.relative_to(root).as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
