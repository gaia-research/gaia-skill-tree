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
    validate_independent_verifications,
    write_closeout_artifacts,
)
from .schema import (
    CUTOFF_STATUSES,
    MODES,
    SCHEMA_VERSION,
    compute_cutoff_window,
    parse_utc_timestamp,
)


def _verify_source_snapshot(
    repo_root: Path,
    explicit_sha: str | None,
) -> dict[str, Any]:
    """Verify source snapshot against git HEAD/cleanliness or explicit fixture SHA."""
    resolved_root = repo_root.resolve()
    cleaned_explicit = explicit_sha.strip() if isinstance(explicit_sha, str) else ""
    snapshot_errors: list[str] = []
    dirty_canonical_paths: list[str] = []
    head_sha: str | None = None
    is_git_repo = False

    try:
        top_res = subprocess.run(
            ["git", "-C", str(resolved_root), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            check=False,
        )
        if top_res.returncode == 0 and top_res.stdout.strip():
            top_path = Path(top_res.stdout.strip()).resolve()
            is_git_repo = top_path == resolved_root
    except OSError:
        is_git_repo = False

    if is_git_repo:
        head_res = subprocess.run(
            ["git", "-C", str(resolved_root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
        )
        if head_res.returncode == 0 and head_res.stdout.strip():
            head_sha = head_res.stdout.strip()
        else:
            snapshot_errors.append("failed to resolve git HEAD")

        status_res = subprocess.run(
            ["git", "-C", str(resolved_root), "status", "--porcelain", "--", "registry/", "docs/"],
            capture_output=True,
            text=True,
            check=False,
        )
        if status_res.returncode != 0:
            snapshot_errors.append("failed to check git status for registry/ and docs/")
        else:
            dirty_canonical_paths = [
                line[3:].strip()
                for line in status_res.stdout.splitlines()
                if line.strip()
            ]
            if dirty_canonical_paths:
                snapshot_errors.append(
                    "dirty canonical paths in registry/ or docs/: "
                    + ", ".join(dirty_canonical_paths)
                )

        if cleaned_explicit:
            exp_res = subprocess.run(
                ["git", "-C", str(resolved_root), "rev-parse", "--verify", f"{cleaned_explicit}^{{commit}}"],
                capture_output=True,
                text=True,
                check=False,
            )
            if exp_res.returncode != 0 or not exp_res.stdout.strip():
                snapshot_errors.append(
                    f"explicit --source-sha {cleaned_explicit!r} could not be resolved in git repository"
                )
                source_sha = cleaned_explicit
            else:
                resolved_explicit = exp_res.stdout.strip()
                if head_sha and resolved_explicit != head_sha:
                    snapshot_errors.append(
                        f"explicit --source-sha {cleaned_explicit!r} ({resolved_explicit}) "
                        f"does not match git HEAD ({head_sha})"
                    )
                    source_sha = cleaned_explicit
                else:
                    source_sha = head_sha or resolved_explicit
        else:
            source_sha = head_sha or "unknown"

        fixture_snapshot = False
        snapshot_verified = (
            bool(head_sha)
            and len(dirty_canonical_paths) == 0
            and len(snapshot_errors) == 0
        )
    else:
        source_sha = cleaned_explicit if cleaned_explicit else "unknown"
        fixture_snapshot = source_sha.startswith("fixture-")
        has_valid_sha = bool(cleaned_explicit and cleaned_explicit != "unknown")
        if not has_valid_sha:
            snapshot_errors.append(
                "non-git repository requires explicit non-empty --source-sha (not 'unknown')"
            )
        snapshot_verified = has_valid_sha

    try:
        repo_root_value = resolved_root.relative_to(Path.cwd().resolve()).as_posix() or "."
    except ValueError:
        repo_root_value = str(resolved_root)

    return {
        "sourceSha": source_sha,
        "headSha": head_sha,
        "repoRoot": repo_root_value,
        "isGitRepo": is_git_repo,
        "fixtureSnapshot": fixture_snapshot,
        "dirtyCanonicalPaths": dirty_canonical_paths,
        "snapshotVerified": snapshot_verified,
        "snapshotErrors": snapshot_errors,
    }


def _display_cli_path(raw: str | None) -> str | None:
    """Return a clean display path without leaking cwd machine prefixes."""
    if not raw:
        return raw
    candidate = Path(raw)
    if not candidate.is_absolute():
        return raw
    try:
        return candidate.resolve().relative_to(Path.cwd().resolve()).as_posix() or "."
    except ValueError:
        return raw


def _resolve_generator_repo_sha() -> str | None:
    """Resolve git HEAD SHA of the repository containing scripts.monthly_closeout."""
    generator_root = Path(__file__).resolve().parents[2]
    try:
        res = subprocess.run(
            ["git", "-C", str(generator_root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip()
    except OSError:
        return None
    return None


def _collect_material_finding_targets(inputs: dict[str, Any] | None) -> list[str]:
    """Collect deduplicated target IDs for all material findings in inputs."""
    if not isinstance(inputs, dict):
        return []
    targets: list[str] = []
    seen: set[str] = set()

    def _add(item: Any) -> None:
        if not isinstance(item, dict):
            return
        raw_target = (
            item.get("targetId")
            if "targetId" in item and item.get("targetId") is not None
            else item.get("id")
        )
        tid = (
            raw_target.strip()
            if isinstance(raw_target, str) and raw_target.strip()
            else "<missing-targetId>"
        )
        if tid not in seen:
            seen.add(tid)
            targets.append(tid)

    raw_mf = inputs.get("metaFindings")
    if isinstance(raw_mf, list):
        for item in raw_mf:
            _add(item)

    for category in ("intakeQueue", "upstreamUpdates"):
        raw_items = inputs.get(category)
        if isinstance(raw_items, list):
            for item in raw_items:
                if isinstance(item, dict) and item.get("material") is True:
                    _add(item)

    return targets


def _evaluate_audit_coverage(inputs: dict[str, Any] | None) -> dict[str, Any]:
    """Extract and validate 13-dimension Meta sweep and desktop/mobile preview receipts."""
    missing: list[str] = []
    meta_sweep = inputs.get("metaSweep") if isinstance(inputs, dict) else None
    public_surface = (
        inputs.get("publicSurfaceVerification") if isinstance(inputs, dict) else None
    )
    material_targets = _collect_material_finding_targets(inputs)

    dimensions_run = 0
    meta_sweep_complete = False
    verified_targets: set[str] = set()

    if not isinstance(meta_sweep, dict):
        missing.append("metaSweep missing or not an object (13-dimension sweep required)")
    else:
        raw_dims = meta_sweep.get("dimensionsRun")
        dims_ok = (
            isinstance(raw_dims, int)
            and not isinstance(raw_dims, bool)
            and raw_dims == 13
        )
        if isinstance(raw_dims, int) and not isinstance(raw_dims, bool):
            dimensions_run = raw_dims
        if not dims_ok:
            missing.append(
                f"metaSweep.dimensionsRun must equal 13 (got {raw_dims!r})"
            )

        ms_receipt = meta_sweep.get("receipt")
        receipt_ok = isinstance(ms_receipt, str) and bool(ms_receipt.strip())
        if not receipt_ok:
            missing.append("metaSweep.receipt missing or empty")

        iv_errors, verified_targets = validate_independent_verifications(
            meta_sweep.get("independentVerifications")
        )
        iv_ok = len(iv_errors) == 0
        missing.extend(iv_errors)

        verifications_ok = True
        for tid in material_targets:
            if tid == "<missing-targetId>" or tid not in verified_targets:
                missing.append(f"unverified material finding: {tid}")
                verifications_ok = False

        meta_sweep_complete = dims_ok and receipt_ok and iv_ok and verifications_ok

    if not isinstance(meta_sweep, dict) and material_targets:
        for tid in material_targets:
            missing.append(f"unverified material finding: {tid}")

    desktop_captured = False
    mobile_captured = False
    public_surface_verified = False
    capture_kind: str | None = None
    if not isinstance(public_surface, dict):
        missing.append(
            "publicSurfaceVerification missing or not an object (desktop and mobile captures required)"
        )
    else:
        desktop_captured = public_surface.get("desktopCaptured") is True
        mobile_captured = public_surface.get("mobileCaptured") is True
        if not desktop_captured:
            missing.append("publicSurfaceVerification.desktopCaptured must be True")
        if not mobile_captured:
            missing.append("publicSurfaceVerification.mobileCaptured must be True")

        ps_receipt = public_surface.get("receipt")
        ps_receipt_ok = isinstance(ps_receipt, str) and bool(ps_receipt.strip())
        if not ps_receipt_ok:
            missing.append("publicSurfaceVerification.receipt missing or empty")

        raw_capture_kind = public_surface.get("captureKind")
        capture_kind_ok = True
        if raw_capture_kind is not None:
            if not isinstance(raw_capture_kind, str) or not raw_capture_kind.strip():
                missing.append(
                    "publicSurfaceVerification.captureKind must be a non-empty string when provided"
                )
                capture_kind_ok = False
            else:
                capture_kind = raw_capture_kind.strip()

        public_surface_verified = (
            desktop_captured and mobile_captured and ps_receipt_ok and capture_kind_ok
        )

    complete = meta_sweep_complete and public_surface_verified and len(missing) == 0
    return {
        "metaSweepComplete": meta_sweep_complete,
        "dimensionsRun": dimensions_run,
        "publicSurfaceVerified": public_surface_verified,
        "desktopCaptured": desktop_captured,
        "mobileCaptured": mobile_captured,
        "captureKind": capture_kind,
        "complete": complete,
        "missing": missing,
        "metaSweep": dict(meta_sweep) if isinstance(meta_sweep, dict) else {},
        "publicSurfaceVerification": (
            dict(public_surface) if isinstance(public_surface, dict) else {}
        ),
    }


def _load_optional_json(path_str: str | None) -> dict[str, Any] | None:
    if not path_str:
        return None
    data = json.loads(Path(path_str).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object in {path_str}")
    return data


_VALID_VERDICTS = ("pass", "pass-provisional", "held", "fail")


def _load_prior_checkpoint(
    out_dir: Path,
    resume: bool,
    expected_month: str,
    now_utc: datetime | None = None,
) -> tuple[list[dict[str, Any]], str | None]:
    if not resume:
        return [], None
    cp_path = out_dir / "checkpoint.json"
    if not cp_path.exists():
        return [], f"cannot --resume: checkpoint.json not found in {out_dir}"
    try:
        cp_data = json.loads(cp_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return [], f"corrupted or unreadable checkpoint.json: {exc}"
    if not isinstance(cp_data, dict):
        return [], "checkpoint.json must contain a JSON object"
    if cp_data.get("schemaVersion") != SCHEMA_VERSION:
        return [], (
            f"checkpoint schemaVersion mismatch: expected {SCHEMA_VERSION!r}, "
            f"got {cp_data.get('schemaVersion')!r}"
        )
    if cp_data.get("month") != expected_month:
        return [], (
            f"checkpoint month mismatch: expected {expected_month!r}, "
            f"got {cp_data.get('month')!r}"
        )
    runs = cp_data.get("runs")
    if not isinstance(runs, list) or len(runs) == 0:
        return [], "checkpoint.runs must be a non-empty list"

    prev_dt: datetime | None = None
    for idx, run in enumerate(runs):
        if not isinstance(run, dict):
            return [], f"checkpoint.runs[{idx}] must be an object"
        if run.get("month") != expected_month:
            return [], (
                f"checkpoint.runs[{idx}] month mismatch: expected {expected_month!r}, "
                f"got {run.get('month')!r}"
            )
        source_sha = run.get("sourceSha")
        if not isinstance(source_sha, str) or not source_sha.strip() or source_sha.strip() == "unknown":
            return [], f"checkpoint.runs[{idx}] requires non-empty sourceSha (not 'unknown')"
        inv_digest = run.get("inventoryDigest")
        if not isinstance(inv_digest, str) or not inv_digest.strip():
            return [], f"checkpoint.runs[{idx}] requires non-empty inventoryDigest"
        if run.get("verdict") not in _VALID_VERDICTS:
            return [], f"checkpoint.runs[{idx}] has invalid verdict {run.get('verdict')!r}"
        if run.get("cutoffStatus") not in CUTOFF_STATUSES:
            return [], (
                f"checkpoint.runs[{idx}] has invalid cutoffStatus {run.get('cutoffStatus')!r}"
            )
        try:
            run_dt = parse_utc_timestamp(run.get("runAtUtc", ""))
        except ValueError as exc:
            return [], f"checkpoint.runs[{idx}] has invalid runAtUtc: {exc}"
        if prev_dt is not None and run_dt < prev_dt:
            return [], f"checkpoint.runs[{idx}] runAtUtc is not in chronological order"
        prev_dt = run_dt

    if now_utc is not None and prev_dt is not None and prev_dt > now_utc:
        return [], "checkpoint.runs[-1] runAtUtc cannot be in the future relative to --now"

    latest_run = cp_data.get("latestRun")
    if not isinstance(latest_run, dict) or latest_run != runs[-1]:
        return [], "checkpoint.latestRun must be an object equal to checkpoint.runs[-1]"

    return runs, None


def _extract_baseline_digest(baseline: dict[str, Any] | None) -> str | None:
    if not isinstance(baseline, dict):
        return None
    cov = baseline.get("coverage")
    if isinstance(cov, dict) and isinstance(cov.get("inventoryDigest"), str):
        return cov["inventoryDigest"]
    snap = baseline.get("sourceSnapshot")
    if isinstance(snap, dict) and isinstance(snap.get("inventoryDigest"), str):
        return snap["inventoryDigest"]
    top = baseline.get("inventoryDigest")
    return top if isinstance(top, str) and top else None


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

    source_snapshot = _verify_source_snapshot(repo_root, args.source_sha)
    source_snapshot["generatorRepoSha"] = _resolve_generator_repo_sha()
    source_snapshot["inventoryDigest"] = coverage["inventoryDigest"]
    source_snapshot["repoRootDisplay"] = _display_cli_path(args.repo_root)
    source_snapshot["outDirDisplay"] = _display_cli_path(args.out_dir)
    source_snapshot["baselineDisplay"] = _display_cli_path(args.baseline)
    source_snapshot["inputsDisplay"] = _display_cli_path(args.inputs)
    audit_coverage = _evaluate_audit_coverage(inputs)

    prior_runs, checkpoint_error = _load_prior_checkpoint(
        out_dir, args.resume, cutoff["month"], now_utc=now_utc
    )
    run_dt = parse_utc_timestamp(cutoff["runAtUtc"])
    month_end_dt = parse_utc_timestamp(cutoff["monthEndUtc"])
    reconciled_from_provisional = (
        checkpoint_error is None
        and cutoff["cutoffStatus"] == "final"
        and run_dt >= month_end_dt
        and any(
            r.get("cutoffStatus") == "provisional" and r.get("verdict") == "pass-provisional"
            for r in prior_runs
        )
    )
    cutoff["reconciledFromProvisional"] = reconciled_from_provisional

    prior_inventory_digest = (
        prior_runs[-1].get("inventoryDigest") if prior_runs else None
    )
    source_snapshot["priorInventoryDigest"] = prior_inventory_digest
    if baseline is not None:
        base_digest = _extract_baseline_digest(baseline)
        source_snapshot["baselineMatchesPriorRun"] = (
            base_digest == prior_inventory_digest
            if (base_digest and prior_inventory_digest)
            else None
        )
        if (
            checkpoint_error is None
            and prior_inventory_digest
            and baseline.get("month") == cutoff["month"]
            and base_digest != prior_inventory_digest
        ):
            checkpoint_error = "baseline digest contradicts prior checkpoint run for same month"

    verdict = determine_verdict(
        cutoff,
        coverage,
        parity,
        reconciliation,
        source_snapshot,
        audit_coverage,
    )
    if checkpoint_error is not None:
        verdict = "fail"

    ledger: dict[str, Any] = {
        "schemaVersion": SCHEMA_VERSION,
        "month": cutoff["month"],
        "mode": args.mode,
        "cutoff": cutoff,
        "sourceSnapshot": source_snapshot,
        "auditCoverage": audit_coverage,
        "coverage": coverage,
        "parity": parity,
        "reconciliation": reconciliation,
        "humanGatedHolds": reconciliation["humanGatedHolds"],
        "verdict": verdict,
        "priorRuns": prior_runs,
    }
    if checkpoint_error is not None:
        ledger["checkpointError"] = checkpoint_error

    current_run_record = {
        "month": cutoff["month"],
        "runAtUtc": cutoff["runAtUtc"],
        "cutoffStatus": cutoff["cutoffStatus"],
        "verdict": verdict,
        "sourceSha": source_snapshot["sourceSha"],
        "inventoryDigest": coverage["inventoryDigest"],
    }
    checkpoint: dict[str, Any] = {
        "schemaVersion": SCHEMA_VERSION,
        "month": cutoff["month"],
        "latestRun": current_run_record,
        "runs": [*prior_runs, current_run_record],
    }

    report_md = render_markdown_report(ledger)
    paths = write_closeout_artifacts(
        out_dir,
        ledger,
        checkpoint,
        report_md,
        write_checkpoint=(checkpoint_error is None),
    )
    validation_errors = validate_closeout_ledger(ledger)

    print(
        f"monthly-closeout: month={cutoff['month']} status={cutoff['cutoffStatus']} "
        f"verdict={verdict} named={coverage['namedReviewed']}/{coverage['namedTotal']} "
        f"generic={coverage['genericReviewed']}/{coverage['genericTotal']} "
        f"ledger={paths['ledgerPath']}"
    )

    if validation_errors or verdict == "fail" or checkpoint_error is not None:
        if checkpoint_error is not None:
            print(f"ERROR (checkpoint): {checkpoint_error}", file=sys.stderr)
        for err in validation_errors:
            print(f"ERROR (ledger): {err}", file=sys.stderr)
        for err in source_snapshot.get("snapshotErrors", []):
            print(f"ERROR (snapshot): {err}", file=sys.stderr)
        for err in audit_coverage.get("missing", []):
            print(f"ERROR (auditCoverage): {err}", file=sys.stderr)
        for err in coverage.get("errors", []):
            print(f"ERROR (coverage): {err}", file=sys.stderr)
        for err in reconciliation.get("reconciliationErrors", []):
            print(f"ERROR (reconciliation): {err}", file=sys.stderr)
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
