#!/usr/bin/env python3
"""Build the December 2026 closeout baseline: the registry as main held it at
the month start (2026-12-01T00:00:00Z).

The sealed November ledger cannot serve as the baseline: its source head
(817f029a8, committed 2026-12-02T09:23:15Z) post-dates December's window start,
and scripts.monthly_closeout rejects a baseline newer than the window start.
So the baseline is the last first-parent main commit before the month start,
enumerated with the conductor's own coverage code (build_coverage_manifest)
in a detached worktree. No registry file is changed.

Usage (repo root): python founder/reports/december-closeout-2026-12/tools/build-baseline.py <out.json>
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from scripts.monthly_closeout.coverage import build_coverage_manifest  # noqa: E402
from scripts.monthly_closeout.inventory import _snapshot_from_coverage  # noqa: E402
from scripts.monthly_closeout.schema import compute_snapshot_digest  # noqa: E402

MONTHSTART = "2026-12-01T00:00:00Z"


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.strip()


def main(out):
    sha = git("log", "--first-parent", "-1", f"--before={MONTHSTART}", "--format=%H", "origin/main")
    committed = git("log", "-1", "--format=%cI", sha)
    with tempfile.TemporaryDirectory() as tmp:
        wt = Path(tmp) / "wt"
        git("worktree", "add", "--detach", str(wt), sha)
        try:
            manifest = build_coverage_manifest(wt)
        finally:
            git("worktree", "remove", "--force", str(wt))
    snap = _snapshot_from_coverage(manifest)
    doc = {
        "month": "2026-11",
        "asOfUtc": MONTHSTART,
        "sourceSha": sha,
        "sourceCommittedAt": committed,
        "note": "main at the December window start (last first-parent commit before 2026-12-01T00:00:00Z), enumerated with build_coverage_manifest. The November integration branch (sealed at 817f029a8) landed on main in December through PR #2556, so it counts as December main-line change here.",
        "snapshotDigest": compute_snapshot_digest(snap),
        "generics": snap["generics"],
        "namedSkills": snap["namedSkills"],
    }
    Path(out).write_text(json.dumps(doc, indent=1, sort_keys=False) + "\n", encoding="utf-8")
    print(sha, committed, len(snap["generics"]), len(snap["namedSkills"]), doc["snapshotDigest"])


if __name__ == "__main__":
    main(sys.argv[1])
