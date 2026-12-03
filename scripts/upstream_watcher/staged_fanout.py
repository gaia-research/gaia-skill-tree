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
the deployed writer runs for a finding, never WHAT it writes (one exception: L2 settles a transient link error against
the umbrella's recorded state before the write), so every legacy protection (identity, release authority,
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

import json
import re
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


_LABELS = ("upstream:release", "intake")


def _contributorOf(finding: dict) -> str:
    return finding["skillId"].split("/")[0] if "/" in finding["skillId"] else finding["skillId"]


def _livenessKey(row: dict) -> tuple:
    """A total order for link-liveness rows: component id first, then the whole row, so equal ids still sort stably."""
    return (str(row.get("skillId", "")), json.dumps(row, sort_keys=True, ensure_ascii=False))


def _sortedLiveness(rows: list | None) -> list:
    return sorted(rows or [], key=_livenessKey)


def _expectedPayload(finding: dict) -> dict:
    """The payload the legacy writer would render into this finding's umbrella (same call as ``create_issues``)."""
    from scripts.upstream_watcher import issuer

    return issuer.fanout_payload(finding, finding.get("mode", "version-only"), finding.get("componentAdds", []),
                                 finding.get("componentRemoves", []), finding.get("linkLiveness", []),
                                 finding.get("nameDrift", []))


def _comparable(payload: dict | None) -> dict | None:
    """*payload* with ``linkLiveness`` in canonical order. ``settle_liveness`` appends carried rows after the fresh ones,
    and the issuer writes rows in poll order, so the same set of rows can arrive in another order; order is not
    content and must never reset an approval."""
    if payload is None:
        return None
    return {**payload, "linkLiveness": _sortedLiveness(payload.get("linkLiveness"))}


def _isForeignPayload(stored: dict | None) -> bool:
    """A readable payload with any field outside the legacy fanout set (a batch ``payloadVersion``/``candidates``/
    ``candidateRecords`` payload) was not written by the legacy writer. It is not ours to reconcile: comparing it with
    the legacy dict would never be equal, so every flush would rewrite it and reset its approval.

    Only reached AFTER the identity check. A repository-envelope payload never gets here: ``validateUmbrellaIdentity``
    refuses it first (``IdentityStop``), exactly as the deployed writer refuses it before its own same-version skip,
    and a batch-keyed payload naming another suite is a conflict, not a foreign payload to settle over."""
    if stored is None:
        return False
    return bool(set(stored) - {"payloadSha256"} - batch.LEGACY_KEYS)


def _legacyView(stored: dict | None) -> dict | None:
    """The legacy fields of a stored legacy payload, with the legacy defaults for list fields an older body omits.
    ``payloadSha256`` is dropped, as ``approval.changed_fields`` drops it."""
    if stored is None:
        return None
    return {key: stored.get(key, batch.LEGACY_DEFAULTS.get(key)) for key in batch.LEGACY_KEYS}


def _settled(finding: dict, row: dict) -> dict:
    """L2, exactly as the planner applies it: a component whose HEAD check hit a network error is not a broken link,
    and its previous recorded state on this umbrella is carried forward. Without this a one-off network error would read
    as a changed payload, reset a human approval and rewrite the body."""
    from scripts.upstream_watcher import issuer

    settled = batch.settle_liveness(finding, issuer._payload_of_body(row.get("body")))
    # Canonical row order, so a body this repair renders is the same whatever order the rows were carried in.
    return {**settled, "linkLiveness": _sortedLiveness(settled.get("linkLiveness"))}


def _preSettle(flush: list[dict]) -> list[dict]:
    """L2 across an in-place version bump. The issuer writes ``linkLiveness`` as given, so a flushed finding whose HEAD
    check hit a network error is settled against the payload its umbrella holds BEFORE the writer runs (the canonical
    open umbrella of the repository at any version). The writer then renders the carried rows in its one write, and the
    repair's own settle, which reads the post-write body, agrees with it. Read only when some flushed finding has an
    unknown link; a failed read raises ``IdempotencyLookupError`` before any write (the writer's own list would fail)."""
    from scripts.upstream_watcher import issuer

    if not any(f.get("linkLivenessUnknown") for f in flush):
        return flush
    snapshot = issuer._open_snapshot(("upstream:release",))
    out = []
    for finding in flush:
        if not finding.get("linkLivenessUnknown"):
            out.append(finding)
            continue
        found = issuer._find_existing_suite_issue(f"[upstream] {_repoOf(finding)} → ", "upstream:release", None, snapshot)
        row = next((r for r in snapshot.get("upstream:release", []) if found and r["number"] == found[0]), None)
        out.append(_settled(finding, row or {}))
    return out


def _umbrellaRow(finding: dict, snapshot: dict) -> dict | None:
    """The canonical open umbrella for *finding* at ITS version in *snapshot* (the issuer's own dedup key), or None."""
    from scripts.upstream_watcher import issuer

    prefix = f"[upstream] {_repoOf(finding)} → "
    found = issuer._find_existing_suite_issue(prefix, "upstream:release", None, snapshot)
    if found is None or found[1][len(prefix):] != finding["newVersion"]:
        return None
    return next((row for row in snapshot.get("upstream:release", []) if row["number"] == found[0]), None)


def _payloadCurrent(finding: dict, row: dict) -> bool:
    """Does the umbrella still carry the content this flush intends? The issuer skips a same-version umbrella without
    looking, so a changed component list or link-liveness would otherwise be settled while the old content stays. Only
    the legacy fields are compared (*finding* must already be liveness-settled)."""
    from scripts.upstream_watcher import issuer

    return _comparable(_legacyView(issuer._payload_of_body(row.get("body")))) == _comparable(_expectedPayload(finding))


def _listClosed(label: str) -> list[dict]:
    from scripts.upstream_watcher.live import LiveGh

    return LiveGh().list_issues("closed", labels=label)


def _getIssue(number: int) -> dict:
    from scripts.upstream_watcher.live import LiveGh

    return LiveGh().get_issue(number)


_CHILDREFRE = re.compile(r"#(\d+)\b")


class ChildHistory:
    """Child intakes that EXIST OR EXISTED, so the repair never recreates one a reviewer closed.

    Open children come from the run snapshot (the issuer's own lookup). For a title not open, two more sources are read,
    lazily and at most once per run: the full closed ``intake`` and ``upstream:child`` histories (a child keeps one of
    them when the other is removed), and the umbrella's own ``Child intakes:`` references, resolved by number (which also
    covers a closed child stripped of both labels). Every read is fail closed: a failure raises, so a child that cannot
    be proven never to have existed is not created. A referenced number GitHub answers 404 for does not exist."""

    def __init__(self) -> None:
        self.closed: dict[str, int] | None = None
        self.referenced: dict[int, dict[str, int]] = {}

    def closedNumber(self, title: str) -> int | None:
        if self.closed is None:
            found: dict[str, int] = {}
            for label in ("intake", "upstream:child"):
                for issue in _listClosed(label):
                    if issue.get("pull_request"):
                        continue
                    key = issue.get("title", "").strip().lower()
                    if key not in found or issue["number"] < found[key]:
                        found[key] = issue["number"]
            self.closed = found
        return self.closed.get(title.strip().lower())

    def referencedNumber(self, umbrella: int, title: str, known: set[int]) -> int | None:
        from scripts.upstream_watcher.live import GhNotFound

        if umbrella not in self.referenced:
            text = "\n".join(row.get("body") or "" for row in _listComments(umbrella)
                             if "Child intakes:" in (row.get("body") or ""))
            titles: dict[str, int] = {}
            for number in sorted({int(n) for n in _CHILDREFRE.findall(text)} - known):
                try:
                    issue = _getIssue(number)
                except GhNotFound:
                    continue                    # transferred or deleted: it does not exist here
                titles.setdefault(issue.get("title", "").strip().lower(), number)
            self.referenced[umbrella] = titles
        return self.referenced[umbrella].get(title.strip().lower())


def _childNumbers(finding: dict, snapshot: dict, history: ChildHistory | None = None,
                  umbrella: int | None = None) -> dict[str, int]:
    """slug -> child intake number, for every added component whose child is open in *snapshot* or, with *history*,
    existed (closed, or referenced on *umbrella*)."""
    from scripts.upstream_watcher import issuer

    contributor = _contributorOf(finding)
    found = {}
    openNumbers = {issue["number"] for issue in snapshot.get("intake", [])}
    for slug in finding.get("componentAdds", []):
        title = f"[intake] {contributor}/{slug}"
        number = issuer._find_existing_issue(title, "intake", None, snapshot)
        if not number and history is not None:
            number = history.closedNumber(title)
            if not number and umbrella is not None:
                number = history.referencedNumber(umbrella, title, openNumbers | set((history.closed or {}).values()))
        if number:
            found[slug] = number
    return found


def _missingChildren(finding: dict, snapshot: dict, history: ChildHistory | None = None,
                     umbrella: int | None = None) -> list[str]:
    present = _childNumbers(finding, snapshot, history, umbrella)
    return [slug for slug in finding.get("componentAdds", []) if slug not in present]


def _listComments(number: int) -> list[dict]:
    from scripts.upstream_watcher.live import LiveGh

    return LiveGh().list_comments(number)


def _refsMissing(umbrella: int, numbers: list[int]) -> list[int] | None:
    """The child numbers NOT named in any ``Child intakes:`` comment on *umbrella*, or None when the comments cannot be
    read. Whole-token match, so ``#12`` is not satisfied by ``#123``. The issuer swallows a failed comment, so a normal
    return of ``_edit_umbrella_body`` proves nothing."""
    try:
        text = "\n".join(row.get("body") or "" for row in _listComments(umbrella) if "Child intakes:" in (row.get("body") or ""))
    except Exception:  # noqa: BLE001 - unreadable comments are unverified, not posted
        return None
    return [number for number in numbers if not re.search(rf"#{number}\b", text)]


class IdentityStop(RuntimeError):
    """An identity or release-source conflict met during the repair. Like ``issuer.create_issues``, which stops the
    whole run before any write on the same conflict, the repair then makes no further write for ANY suite this run."""


def _checkIdentity(finding: dict, issue: dict, generated: bool) -> None:
    from scripts.upstream_watcher.live import GhError
    from scripts.upstream_watcher.releaseidentity import validateUmbrellaIdentity

    try:
        validateUmbrellaIdentity(finding, issue, generated=generated)
    except GhError as exc:
        raise IdentityStop(str(exc)) from exc


def _postRefs(umbrella: int, numbers: list[int]) -> None:
    from scripts.upstream_watcher import issuer

    if not numbers:
        return
    try:
        issuer._edit_umbrella_body(umbrella, numbers, dry_run=False)
    except Exception:  # noqa: BLE001 - a navigation aid; the read back below reports it unverified
        pass


def _checkOne(finding: dict, verdict: dict, attempted: set[str], verbose: bool,
              runRefs: dict[int, set[int]] | None = None, history: ChildHistory | None = None) -> None:
    """Verify one flushed suite and repair it with the smallest idempotent writes. Mutates *verdict*; may raise (the
    caller turns any exception into an unverified verdict that keeps the journal; an ``IdentityStop`` also stops every
    later repair write of the run). *runRefs* maps an umbrella to the child numbers THE REPAIR already posted a reference
    for in this run; each child gets at most one repair post per run, so a lagging comment list costs at most one
    harmless repeat, never a loop. The writer's own claimed references are not counted: the issuer swallows a failed
    comment, so they are trusted only once a read back shows them. *history* is the run's ``ChildHistory``."""
    from scripts.upstream_watcher import approval, issuer
    from scripts.upstream_watcher.live import GhError

    runRefs = {} if runRefs is None else runRefs
    history = ChildHistory() if history is None else history
    try:
        repo = _repoOf(finding)
    except GhError as exc:
        raise IdentityStop(str(exc)) from exc
    snapshot = issuer._open_snapshot(_LABELS)
    row = _umbrellaRow(finding, snapshot)
    if row is None:
        verdict["reason"] = "umbrella-missing-or-not-current"
        verdict["missing"] = list(finding.get("componentAdds", []))
        return
    _checkIdentity(finding, row, generated=False)       # read only; the issuer ran the same check before its skip
    stored = issuer._payload_of_body(row.get("body"))
    if _isForeignPayload(stored):
        # Not a legacy fanout payload: the issuer skips it at this version, and so does the repair. No approval reset,
        # no body write, no child create (batch children are escalation-only), no ref comment. It settles only when its
        # own record covers every flushed component (a candidate row ``owner/repo:slug`` each); otherwise the flushed
        # adds would be lost with the journal entry, so the suite stays pending (``foreign-payload-uncovered``).
        rows = stored.get("candidates") if isinstance(stored.get("candidates"), list) else []
        ids = {str(r.get("id", "")).lower() for r in rows if isinstance(r, dict)}
        uncovered = [r["slug"] for r in batch.candidate_rows(finding) if r["id"].lower() not in ids]
        verdict["foreignPayload"] = {"issue": row["number"],
                                     "keys": sorted(set(stored) - {"payloadSha256"} - batch.LEGACY_KEYS),
                                     "uncovered": uncovered}
        if uncovered:
            verdict["reason"] = "foreign-payload-uncovered"
            verdict["missing"] = uncovered
            return
        verdict["complete"] = True
        return
    finding = _settled(finding, row)
    if not _payloadCurrent(finding, row):
        # Same version, other content: reconcile exactly as the issuer's update branch does (identity check, approval
        # reset before the body write), then require GitHub to show it.
        payload = _expectedPayload(finding)
        body = issuer.render_umbrella_body(finding, finding.get("mode", "version-only"), finding.get("componentAdds", []),
                                           finding.get("componentRemoves", []), finding.get("linkLiveness", []),
                                           finding.get("nameDrift", []))
        _checkIdentity(finding, {"number": row["number"], "body": body}, generated=True)
        changed = approval.changed_fields(_comparable(_legacyView(stored)), _comparable(payload))
        issuer._fanout_approval_reset(row["number"], payload)
        updated = issuer._update_issue(
            row["number"], f"[upstream] {repo} → {finding['newVersion']}", body,
            comment=f"Refreshed the umbrella payload for **`{finding['newVersion']}`** at the weekly flush: the release "
                    "was already tracked here, but its payload changed (changed fields: "
                    + (", ".join(f"`{name}`" for name in changed) or "none") + ").",
            dry_run=False, verbose=verbose)
        verdict["reconciledPayload"] = bool(updated)
        snapshot = issuer._open_snapshot(_LABELS)
        row = _umbrellaRow(finding, snapshot)
        if not updated or row is None or not _payloadCurrent(finding, row):
            verdict["reason"] = "umbrella-payload-stale"
            verdict["missing"] = (_missingChildren(finding, snapshot, history, row["number"]) if row is not None
                                  else list(finding.get("componentAdds", [])))
            return
    contributor = _contributorOf(finding)
    missing = _missingChildren(finding, snapshot, history, row["number"])
    verdict["missing"] = list(missing)
    posted: list[int] = []
    try:
        for slug in missing:
            title = f"[intake] {contributor}/{slug}"
            if title in attempted:
                continue                     # one attempt per child per run, whatever its result: no repeated creates
            attempted.add(title)
            # Re-read immediately before the write: another suite's repair, or an earlier ambiguous create, may have made it.
            if issuer._find_existing_issue(title, "intake", None, issuer._open_snapshot(("intake",))):
                continue
            raised = None
            try:
                number = issuer._create_issue(
                    title, ["intake", "needs-triage", "upstream:child"],
                    issuer.render_child_body(slug=slug, contributor=contributor, umbrella_number=row["number"],
                                             suite_gh_url=finding.get("sourceUrl", "")),
                    dry_run=False, verbose=verbose)
            except Exception as exc:  # noqa: BLE001 - a timeout can follow a create that landed: resolve by reading, never by retrying
                number, raised = None, type(exc).__name__
            # The issuer returns None both for a non-zero gh exit and for an exit-0 reply it could not parse (it is
            # byte-pinned, so its exit code is not visible here); a LIST that does not show the child yet cannot tell a
            # refusal from a lagging list either, so neither is reported as a definite refusal.
            entry = f"{slug}: {raised}" if raised else f"{slug}: no-number (refused-or-unlisted)"
            if number is None:
                # Never repeated: resolved by a fresh LIST read. The entry is recorded BEFORE the read, so a read that
                # raises still leaves it in the verdict.
                verdict.setdefault("ambiguous", []).append(entry)
            landed = issuer._find_existing_issue(title, "intake", None, issuer._open_snapshot(("intake",)))
            if number is not None:
                landed = landed or number        # GitHub returned its number: it landed even if the LIST lags
            elif landed:
                # It did land (an unparsable success, or a timeout after the write): settled, and annotated.
                verdict["ambiguous"].remove(entry)
                verdict.setdefault("ambiguousResolved", []).append(f"{entry} -> landed #{landed}")
            if landed:
                verdict["repaired"].append(slug)         # recorded as each child lands, not after the loop
                posted.append(landed)
    finally:
        # Cross-references for every child this repair landed, even when a later step raised.
        _postRefs(row["number"], posted)
        runRefs.setdefault(row["number"], set()).update(posted)
    if not verdict.get("ambiguous"):
        verdict.pop("ambiguous", None)
    snapshot = issuer._open_snapshot(_LABELS)
    row = _umbrellaRow(finding, snapshot)
    verdict["missing"] = (_missingChildren(finding, snapshot, history, row["number"]) if row is not None
                          else list(finding.get("componentAdds", [])))
    if row is not None and finding.get("componentAdds"):
        # Every current child must be referenced, not only those created this run: a child the repair found already on
        # GitHub (open or closed), one whose reference a crashed run never posted, or one whose writer comment the issuer
        # swallowed, gets its reference comment here.
        children = _childNumbers(finding, snapshot, history, row["number"])
        unreferenced = _refsMissing(row["number"], sorted(children.values())) if children else []
        if unreferenced is None:
            unreferenced = sorted(children.values())   # unreadable: nothing is posted blind, every child is unverified
        elif unreferenced:
            # One repair post per child per run. A child the writer claimed but the read back does not show is posted
            # once (if the writer's comment did land and the list lags, the repeat is harmless: references are matched
            # by whole token). A child the repair itself already posted stays unverified (and pending) instead.
            already = runRefs.setdefault(row["number"], set())
            fresh = [n for n in unreferenced if n not in already]
            _postRefs(row["number"], fresh)
            already.update(fresh)
            again = _refsMissing(row["number"], unreferenced)
            if again is not None:                       # an unreadable re-read keeps the list it already had
                unreferenced = again
        if unreferenced:
            verdict["refsUnverified"] = sorted(slug for slug, number in children.items() if number in unreferenced)
    if row is None:
        verdict["reason"] = "umbrella-missing-or-not-current"
    elif not _payloadCurrent(finding, row):
        verdict["reason"] = "umbrella-payload-stale"
    elif verdict["missing"]:
        verdict["reason"] = "child-intake-missing"
    elif verdict.get("refsUnverified"):
        # A reference not confirmed on GitHub is not completion: the journal entry stays and the next flush re-checks.
        verdict["reason"] = "child-refs-unverified"
    else:
        verdict["complete"] = True


def _verifyAndRepair(flush: list[dict], verbose: bool) -> dict[str, dict]:
    """Verify every flushed suite against GitHub and repair what the issuer left incomplete. A verdict per skill id:
    ``complete`` only when the umbrella carries the flushed version AND payload and every added component has its child.

    Nothing here raises: any exception, including a timeout after a write that may have landed, is an UNVERIFIED verdict
    (``reason`` starts ``unverified``), which keeps the journal's pending state and fails the run closed. An identity or
    release-source conflict (``IdentityStop``) stops the repair for the rest of the run, as the issuer stops the whole
    run before any write: every later suite is left unrepaired and unsettled (``reason`` starts ``repair-stopped``).
    """
    verdicts: dict[str, dict] = {}
    attempted: set[str] = set()
    stopped: str | None = None
    runRefs: dict[int, set[int]] = {}       # references the REPAIR posted this run, per umbrella
    history = ChildHistory()                 # closed-child history, read at most once per run
    for finding in flush:
        verdict = {"complete": False, "reason": "", "repaired": [], "missing": []}
        verdicts[finding["skillId"]] = verdict
        if stopped is not None:
            verdict["reason"] = f"repair-stopped: {stopped}"[:300]
            verdict["missing"] = list(finding.get("componentAdds", []))
            continue
        try:
            _checkOne(finding, verdict, attempted, verbose, runRefs, history)
        except IdentityStop as exc:
            verdict["complete"] = False
            verdict["reason"] = f"unverified: identity conflict, repair stopped for the run: {exc}"[:300]
            stopped = f"identity conflict on {finding['skillId']}: {exc}"
        except Exception as exc:  # noqa: BLE001 - unknown evidence: preserve everything, settle nothing
            verdict["complete"] = False
            verdict["reason"] = f"unverified: {type(exc).__name__}: {exc}"[:300]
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

    # Observations are on disk BEFORE any remote write: a crash, kill or exception after a write that may have landed
    # then cannot lose them (a blocked journal never reaches here).
    stager.checkpoint(apply)
    summaries: list[dict] = []
    verdicts: dict[str, dict] = {}
    outcome = "planned"
    writerCalls = 0
    if apply and (flush or passthrough):
        try:
            flush = _preSettle(flush)    # read only; settles link liveness against the pre-write umbrella (L2)
            writerCalls = 1
            summaries = write(flush + passthrough, apply=True, verbose=verbose)
            outcome = "updated"
        except IdempotencyLookupError as exc:
            report["unknownEvidence"].append({"source": "github-list", "detail": str(exc), "stopped": True})
            outcome = "failed"
        except UmbrellaWriteError as exc:
            report["unknownEvidence"].append({"source": "github-write", "detail": str(exc), "stopped": True})
            outcome = "failed"
        except Exception as exc:  # noqa: BLE001 - e.g. a subprocess timeout: a write may have landed, so nothing is settled
            report["unknownEvidence"].append({
                "source": "github-write", "stopped": True,
                "detail": f"unexpected {type(exc).__name__} from the writer; a remote write may have landed: {exc}"})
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
    report["staging"]["writerCalls"] = writerCalls
    report["staging"]["flushedSuites"] = sorted(f["skillId"] for f in flush)
    report["staging"]["heldSuites"] = sorted(f["skillId"] for f in held)
    report["staging"]["passthroughBootstrap"] = sorted(f["skillId"] for f in passthrough)
    report["staging"]["incomplete"] = incomplete
    report["staging"]["childRefsUnverified"] = {k: v["refsUnverified"] for k, v in sorted(verdicts.items()) if v.get("refsUnverified")}
    report["staging"]["ambiguousCreates"] = {k: v["ambiguous"] for k, v in sorted(verdicts.items()) if v.get("ambiguous")}
    report["staging"]["ambiguousResolved"] = {k: v["ambiguousResolved"] for k, v in sorted(verdicts.items())
                                              if v.get("ambiguousResolved")}
    report["staging"]["foreignPayloads"] = {k: v["foreignPayload"] for k, v in sorted(verdicts.items())
                                            if v.get("foreignPayload")}
    report["staging"]["repairStopped"] = next((v["reason"] for _k, v in sorted(verdicts.items())
                                               if v["reason"].startswith("unverified: identity conflict")), None)
    report["staging"]["reconciledPayloads"] = sorted(k for k, v in verdicts.items() if v.get("reconciledPayload"))
    report["staging"]["repairedChildren"] = {k: v["repaired"] for k, v in sorted(verdicts.items()) if v["repaired"]}
    report["staging"]["unresolvedSiblings"] = unresolved if apply else {}
    return report, 3 if (outcome == "failed" or incomplete) else 0
