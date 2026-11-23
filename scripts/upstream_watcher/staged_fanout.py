"""
scripts.upstream_watcher.staged_fanout - weekly-gated legacy fanout (#2283, founder rulings #12 and 2026-11-08).

Daily observation, weekly write, through the deployed legacy writer.

The daily run still polls every suite. With ``UPSTREAM_BATCH_STAGING=weekly`` the finding of each suite is first folded
into the durable pending-observation journal (``staging.Journal``, the same required state, digest, bootstrap and
fail-closed recovery as before) and ``staging.decide`` chooses hold, flush or urgent. Only flushed and urgent findings
reach ``issuer.create_issues``, the writer the daily schedule uses today; held findings are written by nobody.

Why the legacy writer and not the repository-envelope writer: the envelope writer has no live settlement yet (see
``weekly_binding`` "Next-Slice Seam"), and every live umbrella is a legacy umbrella that the P1 ``preserve_plan`` record
holds. Writing through the envelope would hold every repository and silence the queue. This module changes only WHEN
the deployed writer runs for a finding, never WHAT it writes, so every legacy protection (identity, release authority,
C1/#1833, closed-epic handling) is the deployed one.

Contract
--------
* One writer call per run, one writer per observation: each finding is either held (journal only) or in the single
  ``writer`` batch. Nothing here calls the envelope writer, and the scheduled unstaged writer
  (``--scheduled-legacy-fanout``) is refused when staging is active, so no observation can be written twice.
* A blocked journal (missing, lost, corrupt) stops the run BEFORE any write: exit 3, nothing reset, nothing saved.
* The journal is saved on a staged ``--apply`` or an explicit ``--staging-bootstrap`` dry run, never over a blocked one.
* A writer failure leaves every flushed repository's pending observations in the journal (nothing is cleared), so the
  next run retries; the legacy writer is idempotent against the live umbrella.
* ``bootstrap`` findings are one-time baselines, not staged: they pass straight to the writer, as in the staged batch.
* A repository is cleared from the journal only when every suite polled for it flushed in this run, so a held sibling
  keeps its first-observation clock.

Known limits (disclosed, not hidden): the legacy writer does not read the journal's per-candidate first-seen pins or
transient candidates, so those stay in the journal and the report (``staging.held`` / ``staging.absent``) but are not
replayed into the legacy issue. The envelope writer is the home for that, once its settlement exists.
"""

from __future__ import annotations

import sys
from typing import Callable

from scripts.upstream_watcher import batch, staging
from scripts.upstream_watcher.batch import new_report


def _repoOf(finding: dict) -> str:
    return batch.owner_repo_of(finding)


def runStagedFanout(
    findings: list[dict],
    config: staging.StagingConfig,
    apply: bool,
    unavailable: list[dict],
    verbose: bool = False,
    writer: Callable[..., list[dict]] | None = None,
) -> tuple[dict, int]:
    """Return ``(report, exit code)``. ``writer`` defaults to ``issuer.create_issues`` and is called at most once."""
    from scripts.upstream_watcher.issuer import IdempotencyLookupError, UmbrellaWriteError, create_issues

    write = writer or create_issues
    report = new_report()
    report.update(childMode="fanout", dryRun=not apply, unavailable=unavailable, protocol="legacy-fanout-staged")
    report["actualIssuesCreated"] = 0
    report["actualIssuesUpdated"] = 0
    stager = staging.Stager(config)
    if stager.blocked:
        # Fail closed before ANY write: not the suites, not the bootstrap baselines. Nothing is reset or saved.
        report["unknownEvidence"].append({"source": "staging-journal", "detail": stager.blockedDetail(), "stopped": True})
        stager.finish(report, apply)
        print(f"::error::{stager.blockedDetail()}", file=sys.stderr)
        return report, 3

    flush: list[dict] = []
    held: list[dict] = []
    passthrough = [f for f in findings if f.get("finding_type") == "bootstrap"]
    updates = [f for f in findings if f.get("finding_type") == "update"]
    for finding in updates:
        repo = _repoOf(finding)
        rows = batch.candidate_rows(finding)
        stager.prepare(finding, repo, rows)
        # prepare() registers the repository's current rows and marks it seen; its journal annotations (pendingRows,
        # pendingFirstSeen) are consumed only by the envelope planner, never by the legacy writer, so the return value
        # is deliberately unused. A flushed legacy issue therefore reflects the current poll only (disclosed limit 1).
        row = stager.gate(finding, {"suite": repo, "action": "update", "newRows": []})
        # The Stager keeps ONE row per repository; per-suite decisions are reported in flushedSuites / heldSuites.
        (held if row["decision"] == staging.DECISIONHOLD else flush).append(finding)

    heldRepos = {_repoOf(f) for f in held}
    toWrite = flush + passthrough
    summaries: list[dict] = []
    outcome = "planned"
    if apply and toWrite:
        try:
            summaries = write(toWrite, apply=True, verbose=verbose)
            outcome = "updated"
        except IdempotencyLookupError as exc:
            report["unknownEvidence"].append({"source": "github-list", "detail": str(exc), "stopped": True})
            outcome = "failed"
        except UmbrellaWriteError as exc:
            report["unknownEvidence"].append({"source": "github-write", "detail": str(exc), "stopped": True})
            outcome = "failed"
    elif apply:
        outcome = "nothing-to-write"

    # Flushed suites first, held ones last: the Stager keeps one row per repository, and a held sibling must win it.
    for finding in flush + held:
        repo = _repoOf(finding)
        row = stager.rows.get(repo)
        if row is None or finding.get("finding_type") != "update":
            continue
        if finding in held:
            stager.settle({"suite": repo, "outcome": "held", "action": "update", "version": finding["newVersion"]})
        elif outcome == "updated" and repo not in heldRepos:
            stager.settle({"suite": repo, "outcome": "updated", "action": "update", "version": finding["newVersion"]})
        else:
            # Planned (dry run), failed, or flushed beside a held sibling: record it, but do NOT clear the journal.
            row["outcome"] = "planned" if not apply else ("failed" if outcome == "failed" else "flushed-sibling-held")

    report["issuesCreated"] = sum(1 for r in summaries if r.get("umbrella") and not r.get("updated"))
    report["issuesUpdated"] = sum(1 for r in summaries if r.get("updated"))
    report["actualIssuesCreated"] = report["issuesCreated"]
    report["actualIssuesUpdated"] = report["issuesUpdated"]
    stager.finish(report, apply)
    report["staging"]["writerCalls"] = 1 if (apply and toWrite) else 0
    report["staging"]["flushedSuites"] = sorted(f["skillId"] for f in flush)
    report["staging"]["heldSuites"] = sorted(f["skillId"] for f in held)
    report["staging"]["passthroughBootstrap"] = sorted(f["skillId"] for f in passthrough)
    return report, 3 if outcome == "failed" else 0
