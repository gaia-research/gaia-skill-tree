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
* The deployed pre-write checks (release authority, one identity per upstream repository) run over the COMPLETE poll
  before any finding is filtered, exactly as the unstaged writer runs them over its whole input. A failure there is
  zero writes and leaves the journal untouched.
* A writer failure leaves every flushed repository's pending observations in the journal (nothing is cleared), so the
  next run retries; the legacy writer is idempotent against the live umbrella.
* A normal writer return is not completion. The legacy issuer records a failed child create without raising, and it
  skips an umbrella that is already current without reconciling its children. After the writer, every flushed suite is
  read back from a fresh GitHub snapshot: its umbrella must carry the flushed version and every added component must have
  its child intake. Missing children are created (the one repair, separate from the writer call, and idempotent), then
  read back again. A suite that is still incomplete keeps its journal entry and the run exits 3; the next flush runs the
  same repair, so a partial write is retried reliably even though the issuer would skip the current umbrella.
* ``bootstrap`` findings are one-time baselines, not staged: they pass straight to the writer, as in the staged batch.
* A repository is cleared from the journal only when EVERY suite the journal holds for it (present or absent from this
  poll, held or flushed) was flushed in this run and verified complete. A held or absent sibling keeps the repository's
  first-observation clock and candidates; the flushed suite is reported as ``flushed-sibling-unresolved``.

Known limits (disclosed, not hidden): the legacy writer does not read the journal's per-candidate first-seen pins or
transient candidates, so those stay in the journal and the report (``staging.held`` / ``staging.absent``) but are not
replayed into the legacy issue. The envelope writer is the home for that, once its settlement exists.
"""

from __future__ import annotations

import sys
from typing import Callable

from scripts.upstream_watcher import batch, staging
from scripts.upstream_watcher.batch import new_report


def preflightFindings(findings: list[dict]) -> None:
    """The deployed pre-write checks over a COMPLETE poll: release authority per finding, one identity per repository.

    A faithful copy of the loop at the head of ``issuer.create_issues`` (that module stays byte-identical to production,
    which ``test_scheduled_legacy_fanout`` pins), run here over the whole poll before any finding is filtered. Raises
    ``IdempotencyLookupError`` with zero writes made; a parity test holds this to the writer's own verdicts.
    """
    from scripts.lib.github_api import parse_owner_repo
    from scripts.upstream_watcher.issuer import IdempotencyLookupError
    from scripts.upstream_watcher.live import GhError
    from scripts.upstream_watcher.releaseidentity import validateReleaseSource

    identities: dict[str, str] = {}
    for finding in findings:
        try:
            validateReleaseSource(finding)
        except GhError as exc:
            raise IdempotencyLookupError(str(exc)) from exc
        if finding["finding_type"] != "bootstrap":
            parsed = parse_owner_repo(finding.get("sourceUrl", "")) if finding.get("sourceUrl") else None
            key = ("/".join(parsed) if parsed else finding["skillId"]).lower()
            identity = finding["skillId"].lower()
            if key in identities and identities[key] != identity:
                raise IdempotencyLookupError(f"same-run umbrella identity conflicts for {key}; no writes made")
            identities[key] = identity


def _repoOf(finding: dict) -> str:
    return batch.owner_repo_of(finding)


def _readBack(finding: dict, snapshot: dict) -> tuple[int | None, list[str]]:
    """``(umbrella number or None, missing child slugs)`` for *finding* in *snapshot*, by the issuer's own dedup keys."""
    from scripts.upstream_watcher import issuer

    ownerRepo = _repoOf(finding)
    prefix = f"[upstream] {ownerRepo} → "
    found = issuer._find_existing_suite_issue(prefix, "upstream:release", None, snapshot)
    if found is None or found[1][len(prefix):] != finding["newVersion"]:
        return None, list(finding.get("componentAdds", []))
    contributor = finding["skillId"].split("/")[0] if "/" in finding["skillId"] else finding["skillId"]
    missing = [slug for slug in finding.get("componentAdds", [])
               if not issuer._find_existing_issue(f"[intake] {contributor}/{slug}", "intake", None, snapshot)]
    return found[0], missing


def _verifyAndRepair(flush: list[dict], verbose: bool) -> dict[str, dict]:
    """Read every flushed suite back from GitHub and create any missing child intake. Returns a verdict per skill id.

    A verdict is ``{"complete": bool, "reason": str, "repaired": [slugs], "missing": [slugs]}``. A failed read leaves the
    suite unverified (incomplete): completion is never assumed.
    """
    from scripts.upstream_watcher import issuer

    verdicts: dict[str, dict] = {}
    try:
        snapshot = issuer._open_snapshot(("upstream:release", "intake"))
    except issuer.IdempotencyLookupError as exc:
        return {f["skillId"]: {"complete": False, "reason": f"unverified: {exc}", "repaired": [], "missing": []}
                for f in flush}
    repairedAny = False
    for finding in flush:
        umbrella, missing = _readBack(finding, snapshot)
        verdict = {"complete": False, "reason": "", "repaired": [], "missing": missing}
        verdicts[finding["skillId"]] = verdict
        if umbrella is None:
            verdict["reason"] = "umbrella-missing-or-not-current"
            continue
        if missing:
            contributor = finding["skillId"].split("/")[0] if "/" in finding["skillId"] else finding["skillId"]
            created = []
            for slug in missing:
                number = issuer._create_issue(
                    f"[intake] {contributor}/{slug}", ["intake", "needs-triage", "upstream:child"],
                    issuer.render_child_body(slug=slug, contributor=contributor, umbrella_number=umbrella,
                                             suite_gh_url=finding.get("sourceUrl", "")),
                    dry_run=False, verbose=verbose)
                if number:
                    created.append((slug, number))
            if created:
                repairedAny = True
                issuer._edit_umbrella_body(umbrella, [number for _slug, number in created], dry_run=False)
            verdict["repaired"] = [slug for slug, _number in created]
    if repairedAny or any(v["missing"] for v in verdicts.values()):
        # Read back again: a repair counts only when GitHub shows it.
        try:
            snapshot = issuer._open_snapshot(("upstream:release", "intake"))
        except issuer.IdempotencyLookupError as exc:
            return {key: {**v, "complete": False, "reason": f"unverified: {exc}"} for key, v in verdicts.items()}
    for finding in flush:
        verdict = verdicts[finding["skillId"]]
        if verdict["reason"]:
            continue
        umbrella, missing = _readBack(finding, snapshot)
        verdict["missing"] = missing
        if umbrella is None:
            verdict["reason"] = "umbrella-missing-or-not-current"
        elif missing:
            verdict["reason"] = "child-intake-missing"
        else:
            verdict["complete"] = True
    return verdicts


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

    # The deployed pre-write checks over the WHOLE poll, before anything is filtered or observed: an urgent sibling must
    # not write while a conflicting sibling is held. Zero writes, journal untouched.
    try:
        preflightFindings(findings)
    except IdempotencyLookupError as exc:
        report["unknownEvidence"].append({"source": "github-list", "detail": str(exc), "stopped": True})
        stager.finish(report, apply, persist=False)
        report["staging"].update(writerCalls=0, flushedSuites=[], heldSuites=[], passthroughBootstrap=[])
        print(f"::error::{exc}", file=sys.stderr)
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

    toWrite = flush + passthrough
    summaries: list[dict] = []
    verdicts: dict[str, dict] = {}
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
        if outcome == "updated" and flush:
            verdicts = _verifyAndRepair(flush, verbose)
    elif apply:
        outcome = "nothing-to-write"

    # A repository is settled only when every suite its journal bucket holds is flushed AND verified complete.
    resolved: dict[str, set[str]] = {}
    for finding in flush:
        if verdicts.get(finding["skillId"], {}).get("complete"):
            resolved.setdefault(_repoOf(finding), set()).add(finding["skillId"])
    unresolved: dict[str, list[str]] = {}
    incomplete = [{"suite": key, **{k: v for k, v in verdict.items() if k != "complete"}}
                  for key, verdict in sorted(verdicts.items()) if not verdict["complete"]]
    for repo in sorted({_repoOf(f) for f in flush}):
        leftover = stager.journal.suitesOf(repo) - resolved.get(repo, set())
        if leftover:
            unresolved[repo] = sorted(leftover)

    # Flushed suites first, held ones last: the Stager keeps one row per repository, and a held sibling must win it.
    for finding in flush + held:
        repo = _repoOf(finding)
        row = stager.rows.get(repo)
        if row is None or finding.get("finding_type") != "update":
            continue
        if finding in held:
            stager.settle({"suite": repo, "outcome": "held", "action": "update", "version": finding["newVersion"]})
        elif outcome == "updated" and repo not in unresolved:
            stager.settle({"suite": repo, "outcome": "updated", "action": "update", "version": finding["newVersion"]})
        elif outcome == "updated" and verdicts.get(finding["skillId"], {}).get("complete"):
            # Written and verified, but a held or absent sibling keeps the repository's pending state.
            row["outcome"] = "flushed-sibling-unresolved"
        else:
            # Planned (dry run), writer failed, or the write could not be verified complete: record it, clear nothing.
            row["outcome"] = "planned" if not apply else ("failed" if outcome == "failed" else "incomplete")

    report["issuesCreated"] = sum(1 for r in summaries if r.get("umbrella") and not r.get("updated"))
    report["issuesUpdated"] = sum(1 for r in summaries if r.get("updated"))
    report["actualIssuesCreated"] = report["issuesCreated"]
    report["actualIssuesUpdated"] = report["issuesUpdated"]
    if incomplete:
        report["unknownEvidence"].append({"source": "github-write", "stopped": True,
                                          "detail": "a flushed suite could not be verified complete after the write; "
                                                    "its journal entry is kept and the next flush repairs it: "
                                                    + "; ".join(f"{i['suite']} ({i['reason']})" for i in incomplete)})
    stager.finish(report, apply)
    report["staging"]["writerCalls"] = 1 if (apply and toWrite) else 0
    report["staging"]["flushedSuites"] = sorted(f["skillId"] for f in flush)
    report["staging"]["heldSuites"] = sorted(f["skillId"] for f in held)
    report["staging"]["passthroughBootstrap"] = sorted(f["skillId"] for f in passthrough)
    report["staging"]["incomplete"] = incomplete
    report["staging"]["repairedChildren"] = {k: v["repaired"] for k, v in sorted(verdicts.items()) if v["repaired"]}
    report["staging"]["unresolvedSiblings"] = unresolved if apply else {}
    return report, 3 if (outcome == "failed" or incomplete) else 0
