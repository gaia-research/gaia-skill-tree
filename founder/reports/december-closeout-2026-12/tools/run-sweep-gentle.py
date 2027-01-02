#!/usr/bin/env python3
"""Run the 13-dimension Meta sweep with a gentle liveness probe.

Standing operational rule since the November 2026 access incident: no bulk or
parallel bursts to github.com. This wrapper calls scripts/run_meta_sweep.py
unchanged, except that the liveness dimension probes with 2 workers instead
of 25. Unauthenticated HEAD/GET only; no token is used.

Usage (repo root): python founder/reports/december-closeout-2026-12/tools/run-sweep-gentle.py \
    --report-slug <slug> --out-dir <dir>
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "scripts"))
import run_meta_sweep as sweep  # noqa: E402

original = sweep.check_liveness


def gentle(urls, max_workers=2, timeout=10):
    return original(urls, max_workers=2, timeout=10)


sweep.check_liveness = gentle
sys.argv = ["run_meta_sweep.py", *sys.argv[1:]]
raise SystemExit(sweep.run_meta_sweep())
