"""CLI entrypoint for `python3 -m scripts.monthly_closeout`."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .coverage import build_coverage_manifest
from .inventory import reconcile_monthly_changes
from .parity import check_source_projection_parity
from .report import (
    determine_verdict,
    render_markdown_report,
    validate_closeout_ledger,
    write_closeout_artifacts,
)
from .schema import MODES, SCHEMA_VERSION, compute_cutoff_window, parse_utc_timestamp


def _resolve_source_sha(repo_root: Path, explicit_sha: str | None) -> str:
    if explicit_sha and explicit_sha.strip():
        return explicit_sha.strip()
    try:
        res = subprocess.run(
            ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip()
    except OSError:
        pass
    return "unknown"


def _load_optional_json(path_str: str | None) -> dict[str, Any] | None:
    if not path_str:
        return None
    data = json.loads(Path(path_str).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object in {path_str}")
    return data


def _load_prior_checkpoint(out_dir: Path, resume: bool) -> list[dict[str, Any]]:
    if not resume:
        return []
    cp_path = out_dir / "checkpoint.json"
    if not cp_path.is_file():
        return []
    try:
        cp_data = json.loads(cp_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return []
    if not isinstance(cp_data, dict):
        return []
    runs = cp_data.get("runs")
    if isinstance(runs, list):
        return [r for r in runs if isinstance(r, dict)]
    return []


def _cmd_run(args: argparse.Namespace) -> int:
    repo_root = Path(args.repo_root).resolve()
    out_dir = Path(args.out_dir)

    now_utc = (
        parse_utc_timestamp(args.now)
        if args.now
        else datetime.now(timezone.utc)
    )
    cutoff = compute_cutoff_window(
        month=args.month,
        now_utc=now_utc,
        tz=args.tz,
        cutoff_override=args.cutoff,
    )

    baseline = _load_optional_json(args.baseline)
    inputs = _load_optional_json(args.inputs)
    dispositions = inputs.get("dispositions") if isinstance(inputs, dict) else None

    coverage = build_coverage_manifest(repo_root, dispositions=dispositions)
    parity = check_source_projection_parity(repo_root, coverage, now_utc)
    reconciliation = reconcile_monthly_changes(
        coverage, baseline=baseline, inputs=inputs
    )

    source_sha = _resolve_source_sha(repo_root, args.source_sha)
    prior_runs = _load_prior_checkpoint(out_dir, args.resume)
    reconciled_from_provisional = any(
        r.get("cutoffStatus") == "provisional" for r in prior_runs
    ) and cutoff["cutoffStatus"] == "final"
    cutoff["reconciledFromProvisional"] = reconciled_from_provisional

    verdict = determine_verdict(cutoff, coverage, parity, reconciliation)

    ledger: dict[str, Any] = {
        "schemaVersion": SCHEMA_VERSION,
        "month": cutoff["month"],
        "mode": args.mode,
        "cutoff": cutoff,
        "sourceSnapshot": {
            "sourceSha": source_sha,
            "repoRoot": str(repo_root),
            "inventoryDigest": coverage["inventoryDigest"],
        },
        "coverage": coverage,
        "parity": parity,
        "reconciliation": reconciliation,
        "humanGatedHolds": reconciliation["humanGatedHolds"],
        "verdict": verdict,
        "priorRuns": prior_runs,
    }

    current_run_record = {
        "runAtUtc": cutoff["runAtUtc"],
        "cutoffStatus": cutoff["cutoffStatus"],
        "verdict": verdict,
        "sourceSha": source_sha,
        "inventoryDigest": coverage["inventoryDigest"],
    }
    checkpoint: dict[str, Any] = {
        "schemaVersion": SCHEMA_VERSION,
        "month": cutoff["month"],
        "latestRun": current_run_record,
        "runs": [*prior_runs, current_run_record],
    }

    report_md = render_markdown_report(ledger)
    paths = write_closeout_artifacts(out_dir, ledger, checkpoint, report_md)
    validation_errors = validate_closeout_ledger(ledger)

    print(
        f"monthly-closeout: month={cutoff['month']} status={cutoff['cutoffStatus']} "
        f"verdict={verdict} named={coverage['namedReviewed']}/{coverage['namedTotal']} "
        f"generic={coverage['genericReviewed']}/{coverage['genericTotal']} "
        f"ledger={paths['ledgerPath']}"
    )

    if validation_errors or verdict == "fail":
        for err in validation_errors:
            print(f"ERROR (ledger): {err}", file=sys.stderr)
        for err in coverage.get("errors", []):
            print(f"ERROR (coverage): {err}", file=sys.stderr)
        for mm in parity.get("mismatches", []):
            print(f"ERROR (parity): {mm.get('detail')}", file=sys.stderr)
        return 1
    return 0


def _cmd_validate_ledger(args: argparse.Namespace) -> int:
    ledger_path = Path(args.ledger)
    try:
        ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"Failed to read ledger {ledger_path}: {exc}", file=sys.stderr)
        return 1

    errors = validate_closeout_ledger(ledger)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    print(f"VALID: {ledger_path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Construct CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="python3 -m scripts.monthly_closeout",
        description="Deterministic Gaia monthly closeout ledger and report generator.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run_p = sub.add_parser("run", help="Execute monthly closeout appraisal and write artifacts.")
    run_p.add_argument("--month", required=True, help="Target closeout month (YYYY-MM).")
    run_p.add_argument("--repo-root", required=True, help="Path to repository root.")
    run_p.add_argument("--out-dir", required=True, help="Output directory for closeout artifacts.")
    run_p.add_argument("--mode", choices=MODES, default="read-only", help="Operating mode.")
    run_p.add_argument("--tz", default="UTC", help="Timezone for cutoff window (default: UTC).")
    run_p.add_argument("--now", default=None, help="Override current UTC time (RFC3339).")
    run_p.add_argument("--cutoff", default=None, help="Override cutoff UTC time (RFC3339).")
    run_p.add_argument("--baseline", default=None, help="Optional prior ledger/snapshot JSON.")
    run_p.add_argument("--inputs", default=None, help="Optional reconciled inputs JSON.")
    run_p.add_argument("--source-sha", default=None, help="Optional source SHA override.")
    run_p.add_argument(
        "--resume",
        action="store_true",
        help="Resume from prior checkpoint.json in --out-dir and reconcile through --now.",
    )

    val_p = sub.add_parser("validate-ledger", help="Validate an existing closeout-ledger.json.")
    val_p.add_argument("--ledger", required=True, help="Path to closeout-ledger.json.")

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI main function."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "run":
        return _cmd_run(args)
    if args.command == "validate-ledger":
        return _cmd_validate_ledger(args)
    parser.error(f"Unknown command: {args.command}")
    return 2
