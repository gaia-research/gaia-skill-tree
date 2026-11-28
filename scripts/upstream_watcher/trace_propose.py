"""
scripts.upstream_watcher.trace_propose: the command plan of the upstream trace ledger (F9). Executes nothing.

Only ``auto-propose`` rows enter the plan, and the plan may carry exactly one verb:
``gaia dev update-named <id> --github-link <blob-url>``. Each entry is an argv list (never a shell string) plus the
preconditions the executor must re-verify immediately before running it (:func:`verify_preconditions`): the
record's link is still the traced one, the skill is not frozen at the execution ref, and the new path is still
present with the traced blob SHA. The receipt id is the row's ``rowDigest``.

A Verifier runs the plan on a ``review/meta/`` branch, then ``gaia dev docs`` and ``build_docs.py --check``, and a
human merges. Freezes, renames, attribution and new components never ride the plan; they stay holds.
"""

from __future__ import annotations

from pathlib import Path

from scripts.lib.named_iterator import iter_named_skills
from scripts.upstream_watcher.live import GhNotFound, SuiteUnavailable, UnknownEvidenceError
from scripts.upstream_watcher.trace_classify import (
    ALLOWED_PLAN_ARGV_PREFIX,
    ALLOWED_PLAN_FLAG,
    AUTO,
    parseLink,
)

PLAN_SCHEMA = "gaia-upstream-trace-plan/v1"


class PlanViolation(ValueError):
    """A row would put something other than ``update-named --github-link`` into the plan."""


def checkArgv(argv: list) -> None:
    if not isinstance(argv, list) or not all(isinstance(a, str) for a in argv):
        raise PlanViolation("plan argv must be a list of strings")
    if tuple(argv[:3]) != ALLOWED_PLAN_ARGV_PREFIX or len(argv) != 6 or argv[4] != ALLOWED_PLAN_FLAG:
        raise PlanViolation(f"only `gaia dev update-named <id> --github-link <url>` may be planned, got {argv!r}")
    if parseLink(argv[5]) is None or "/blob/" not in argv[5]:
        raise PlanViolation(f"plan link must be a GitHub blob URL, got {argv[5]!r}")


def build_plan(ledger: dict) -> dict:
    """Plan entries for the ``auto-propose`` rows only."""
    entries = []
    for row in ledger.get("rows") or []:
        if row.get("autonomy") != AUTO:
            continue
        proposal = row.get("proposal") or {}
        if proposal.get("verb") != "update-named" or row.get("frozen"):
            raise PlanViolation(f"{row.get('skillId')}: an auto-propose row must carry an update-named proposal")
        argv = list(proposal["argv"])
        checkArgv(argv)
        pre = proposal.get("preconditions") or {}
        link = parseLink(argv[5]) or {}
        entries.append({
            "receipt": row.get("rowDigest"),
            "skillId": row["skillId"],
            "class": row["class"],
            "argv": argv,
            "preconditions": [
                {"check": "link-unchanged", "expected": pre.get("oldUrl")},
                {"check": "not-frozen"},
                {"check": "path-present", "owner": link.get("owner"), "repo": link.get("repo"),
                 "ref": link.get("ref"), "path": link.get("path")},
                {"check": "blob-sha", "expected": pre.get("blobSha")},
            ],
        })
    return {
        "schemaVersion": PLAN_SCHEMA,
        "ledgerSha256": ledger.get("ledgerSha256"),
        "registryRef": ledger.get("registryRef"),
        "registrySha": ledger.get("registrySha"),
        "entries": entries,
    }


def registryRecord(registryRoot: Path, skillId: str) -> tuple[dict | None, set[str]]:
    from gaia_cli.frozen import frozenIds

    named = Path(registryRoot) / "registry" / "named"
    metas = [fm for _, fm in iter_named_skills(root=named)]
    record = next((m for m in metas if m.get("id") == skillId), None)
    return record, frozenIds(metas)


def verify_preconditions(entry: dict, transport, registry_root: Path | str) -> list[str]:
    """Re-check one plan entry at execution time. Returns the failures; empty means the command may run.

    Fails closed: an unreadable registry or an unknown GitHub read is a failure, never a pass.
    """
    failures: list[str] = []
    try:
        checkArgv(entry.get("argv"))
    except PlanViolation as exc:
        return [str(exc)]
    skillId = entry["skillId"]
    try:
        record, frozen = registryRecord(Path(registry_root), skillId)
    except Exception as exc:  # noqa: BLE001 - any registry read failure blocks execution
        return [f"registry unreadable: {exc}"]
    checks = {c.get("check"): c for c in entry.get("preconditions") or []}
    if record is None:
        failures.append(f"{skillId} is not in the registry at execution time")
    else:
        if skillId in frozen:
            failures.append(f"{skillId} is frozen at the execution ref")
        current = ((record.get("links") or {}) if isinstance(record.get("links"), dict) else {}).get("github")
        expected = (checks.get("link-unchanged") or {}).get("expected")
        if current != expected:
            failures.append(f"{skillId} link changed since the trace: {current!r} != {expected!r}")
    where = checks.get("path-present") or {}
    expectedSha = (checks.get("blob-sha") or {}).get("expected")
    try:
        data = transport.contents(where.get("owner"), where.get("repo"), where.get("path"), where.get("ref"))
        sha = data.get("sha")
        if expectedSha and sha != expectedSha:
            failures.append(f"blob SHA moved: {sha} != traced {expectedSha}")
    except GhNotFound:
        failures.append(f"{where.get('path')} is no longer present at {where.get('owner')}/{where.get('repo')}@{where.get('ref')}")
    except (UnknownEvidenceError, SuiteUnavailable) as exc:
        failures.append(f"could not re-read the new path: {exc}")
    return failures
