"""Shared helpers for the upstream trace ledger tests (F9). Offline: every read comes from recorded fixtures.

Each case under ``fixtures/trace/<case>/`` holds ``registry.json`` (the frontmatter subset of the real records)
and ``endpoints.json`` (GitHub responses recorded read-only on 2026-11-28 from the November closeout cases,
trimmed to the fields the trace reads).
"""

from __future__ import annotations

import copy
import json
import tempfile
from pathlib import Path

import yaml

from gaia_cli.frozen import frozenIds
from scripts.upstream_watcher.prechecks import load_registry_index
from scripts.upstream_watcher.trace import runTrace
from scripts.upstream_watcher.trace_classify import buildSubjects
from scripts.upstream_watcher.trace_github import FixtureTraceTransport
from scripts.upstream_watcher.transport import VirtualClock

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "trace"
NOW = "2026-11-28T00:00:00Z"
CASES = sorted(p.name for p in FIXTURES.iterdir() if p.is_dir())


def records(case: str) -> list[dict]:
    return copy.deepcopy(json.loads((FIXTURES / case / "registry.json").read_text(encoding="utf-8"))["records"])


def endpoints(case: str) -> dict:
    return json.loads((FIXTURES / case / "endpoints.json").read_text(encoding="utf-8"))


def writeRegistry(root: Path, metas: list[dict]) -> Path:
    """Write records as ``registry/named/<id>.md`` under ``root``; returns the ``registry/named`` directory."""
    named = root / "registry" / "named"
    for meta in metas:
        path = named / f"{meta['id']}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("---\n" + yaml.safe_dump(meta, sort_keys=True) + "---\n", encoding="utf-8")
    return named


def registryIndex(metas: list[dict]) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        return load_registry_index(writeRegistry(Path(tmp), metas))


def run(case: str, *, metas: list[dict] | None = None, extra: dict | None = None, maxRequests: int = 800,
        prior: dict | None = None, clock=None):
    """Run the trace runner over one fixture case. Returns ``(rows, cache, transport)``."""
    metas = records(case) if metas is None else metas
    transport = FixtureTraceTransport(FIXTURES / case, maxRequests, extra=extra)
    rows, cache = runTrace(buildSubjects(metas, frozenIds(metas)), registryIndex(metas), transport, prior,
                           clock or VirtualClock(NOW))
    return rows, cache, transport


def row(rows: list[dict], skillId: str) -> dict:
    return next(r for r in rows if r["skillId"] == skillId)


def frozenVariant(meta: dict) -> dict:
    """The real freeze shape: ``gaia dev freeze`` writes an upstream_deprecated event and installable: false."""
    meta = copy.deepcopy(meta)
    meta["installable"] = False
    meta["timeline"] = [{"action": "upstream_deprecated", "timestamp": "2026-11-20T00:00:00Z",
                         "details": "frozen: upstream deprecated"}]
    return meta
