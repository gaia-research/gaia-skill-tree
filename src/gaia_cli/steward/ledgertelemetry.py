"""What each shared-ledger operation cost, kept locally and bounded (#2420).

One JSON line per operation: which operation, how long the reads and the write
took, how often the compare-and-swap was retried, how many bytes moved. A line
holds numbers and words from the fixed lists below, plus the run id when it has
the runner's own shape. It never holds ledger content, a commit message, a step
or debt id, an error text, a path or a URL.

The file lives in ignored local state, in a directory of its own because it is no
run state. It is bounded: past ``MAXBYTES`` only the newest ``KEEPBYTES`` are kept.
On a hosted runner it goes with the machine, so the workflows upload it (see
`.github/workflows/steward.yml`).

Telemetry is never a reason for anything. A line that cannot be written is
dropped, and nothing here raises into the operation it measures.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

try:  # POSIX only; without it nothing is recorded, because the bound could not be kept.
    import fcntl
except ImportError:  # pragma: no cover - exercised only on non-POSIX hosts
    fcntl = None  # type: ignore[assignment]

from gaia_cli.steward.ledger import LedgerBatch, formatTime
from gaia_cli.steward.receipts import ensure_local_state_path

SCHEMA = "steward-ledger-telemetry-v1"
STATEROOT = Path(".gaia/steward")
TELEMETRYFILE = STATEROOT / "telemetry" / "ledger.jsonl"
MAXBYTES = 512 * 1024
KEEPBYTES = 256 * 1024
MESSAGEPREFIX = "steward full "
OTHER = "other"
# The first word of the runner's own commit messages. A word outside this list is recorded as "other", so a message
# that carries an id, or a new one nobody listed, can never put free text in the file.
OPERATIONS = frozenset({
    "abandon", "active", "adoption", "awaiting-action", "blocked", "census", "class_a", "class_b", "closure", "failed",
    "floor", "integrate", "issue", "landing-target", "lane", "observe", "open_pr", "pr", "read", "reconcile", "record",
    "recover", "reobserve", "report", "resume", "retro", "reverify", "settle", "start", "stuck", "supersede", "triage",
    "verify",
})
TRANSPORTS = frozenset({"git-ref", "local-file"})
OUTCOMES = frozenset({"written", "unchanged", "read", "conflict", "unavailable", "refused"})
RUNID = re.compile(r"run-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}\Z")


def operationOf(message: str) -> str:
    """The operation a commit message belongs to, as one word from ``OPERATIONS``."""

    words = message.removeprefix(MESSAGEPREFIX).split()
    return words[0] if message.startswith(MESSAGEPREFIX) and words and words[0] in OPERATIONS else OTHER


def rowOf(batch: LedgerBatch, *, operation: str, transport: str, runId: str | None, at: str) -> dict[str, Any]:
    def known(value: Any, allowed: frozenset[str]) -> str:
        return value if isinstance(value, str) and value in allowed else OTHER

    return {
        "schemaVersion": SCHEMA,
        "at": at,
        "runId": runId if isinstance(runId, str) and RUNID.match(runId) else None,
        "operation": known(operation, OPERATIONS),
        "transport": known(transport, TRANSPORTS),
        "outcome": known(batch.outcome, OUTCOMES),
        "readMs": round(float(batch.readSeconds) * 1000, 3),
        "writeMs": round(float(batch.writeSeconds) * 1000, 3),
        "casRetries": int(batch.casRetries),
        "bytesRead": int(batch.bytesRead),
        "bytesWritten": int(batch.bytesWritten),
    }


def _append(path: Path, line: bytes) -> None:
    descriptor = os.open(path, os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW, 0o600)
    try:
        # Another runner in this checkout is writing its own line: drop this one rather than wait.
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        size = os.fstat(descriptor).st_size
        if size + len(line) > MAXBYTES:
            kept = os.pread(descriptor, KEEPBYTES, max(0, size - KEEPBYTES))
            # The first line of the tail is usually cut; keep whole lines only.
            kept = kept[kept.find(b"\n") + 1:] if size > KEEPBYTES else kept
            os.ftruncate(descriptor, 0)
            os.write(descriptor, kept)
        os.write(descriptor, line)
    finally:
        os.close(descriptor)  # closing the descriptor releases the lock


class LedgerTelemetry:
    """Appends one bounded line per ledger operation of one checkout. Never raises."""

    def __init__(self, root: Path, *, transport: str, clock: Callable[[], datetime]) -> None:
        self.root = Path(root)
        self.transport = transport
        self.clock = clock

    @property
    def path(self) -> Path:
        return self.root / TELEMETRYFILE

    def record(self, batch: LedgerBatch, *, operation: str, runId: str | None = None) -> None:
        try:
            if fcntl is None:  # pragma: no cover
                return
            row = rowOf(batch, operation=operation, transport=self.transport, runId=runId, at=formatTime(self.clock()))
            ensure_local_state_path(self.root, self.root / STATEROOT, self.path)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            _append(self.path, (json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8"))
        except Exception:  # noqa: BLE001 - steward: best-effort: a lost telemetry line must never change a run
            return


__all__ = ["KEEPBYTES", "MAXBYTES", "OPERATIONS", "OUTCOMES", "SCHEMA", "TELEMETRYFILE", "LedgerTelemetry", "operationOf",
           "rowOf"]
