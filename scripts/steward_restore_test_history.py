#!/usr/bin/env python3
"""Restore the newest Steward test-history artifact into a local checkout.

The scheduled observe workflow uploads ``.gaia/steward/inputs/test-history.json``
as the ``steward-test-history`` artifact. A local or campaign checkout never
downloads it, so the test-history sensor reports not-evaluated there. This helper
mirrors the workflow's restore step: read-only ``gh`` calls (list artifacts, then
download), validate the ``steward-test-history-v1`` document, and only then
place it atomically. It fails closed: a missing, expired or invalid artifact
leaves any existing file untouched and exits non-zero.

    python scripts/steward_restore_test_history.py --repository gaia-research/gaia-skill-tree
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

try:
    from scripts import steward_collect_test_history as collector
except ImportError:  # run as a plain script from the repository root
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from scripts import steward_collect_test_history as collector

ARTIFACT = "steward-test-history"
FILENAME = "test-history.json"


class RestoreError(RuntimeError):
    """The artifact could not be found, downloaded or validated; nothing was written."""


def gh(args: list[str]) -> str:
    try:
        done = subprocess.run(["gh", *args], capture_output=True, text=True, check=False, timeout=300)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RestoreError(f"gh could not run: {exc}") from exc
    if done.returncode != 0:
        raise RestoreError(f"gh {args[0]} failed: {done.stderr.strip()[:300]}")
    return done.stdout


def newestRunId(repository: str) -> str:
    listing = gh(["api", f"repos/{repository}/actions/artifacts?name={ARTIFACT}&per_page=20"])
    try:
        artifacts = json.loads(listing).get("artifacts", [])
    except (ValueError, AttributeError) as exc:
        raise RestoreError("artifact listing is not valid JSON") from exc
    live = [a for a in artifacts if isinstance(a, dict) and not a.get("expired") and (a.get("workflow_run") or {}).get("id")]
    if not live:
        raise RestoreError(f"no unexpired {ARTIFACT} artifact found for {repository}")
    newest = max(live, key=lambda a: str(a.get("created_at", "")))
    return str(newest["workflow_run"]["id"])


def validate(text: str) -> dict[str, Any]:
    try:
        document = json.loads(text)
    except ValueError as exc:
        raise RestoreError(f"downloaded history is not valid JSON: {exc}") from exc
    if not isinstance(document, dict) or document.get("schemaVersion") != collector.SCHEMA:
        raise RestoreError(f"downloaded history must declare schemaVersion {collector.SCHEMA}")
    runs = document.get("runs")
    if not isinstance(runs, list) or len(runs) > collector.RUNCAP:
        raise RestoreError("downloaded history 'runs' must be a bounded list")
    try:
        for run in runs:
            collector.checkRun(run)
        collector.render(document)
    except collector.InputError as exc:
        raise RestoreError(f"downloaded history is invalid: {exc}") from exc
    return document


def restore(repository: str, output: Path) -> str:
    runid = newestRunId(repository)
    with tempfile.TemporaryDirectory() as scratch:
        gh(["run", "download", runid, "--repo", repository, "--name", ARTIFACT, "--dir", scratch])
        path = Path(scratch) / FILENAME
        if not path.is_file():
            raise RestoreError(f"artifact from run {runid} holds no {FILENAME}")
        text = path.read_text(encoding="utf-8")
    validate(text)
    collector.write(output, text)
    return runid


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repository", required=True, help="owner/name that holds the artifact")
    parser.add_argument("--output", type=Path, default=collector.OUTPUT)
    args = parser.parse_args(argv)
    try:
        runid = restore(args.repository, args.output)
    except RestoreError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"restored {ARTIFACT} from run {runid} to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
