"""Cross-host, durable, transactional accounting for a bounded issue-hygiene pilot (#2494 review).

A checkout-local file, or a file in a git common directory, is not shared by independent clones or hosts, so it cannot
bound a live pilot or stop a replay. The existing Steward coordination primitive does: ``GitEvidenceStore`` appends files
to a dedicated ref by fast-forward push only (git itself refuses a stale writer; no force, no lease, no lock service) and
never replaces an existing path. This module is a thin, append-only protocol on that primitive; it adds no service.

Ref ``steward/evidence-pilot-<decision id>``, one directory per (key, issue) pair, every file immutable. The ref sits inside
the ``steward/evidence-*`` namespace on purpose (founder decision S2, 2026-11-23): the repository ruleset that blocks
deletion and non-fast-forward updates there, and ``scripts/check_steward_evidence_protection.py``, cover it, so the ledger
is permanent and append-only on the remote:

* ``reserved-<n>.json``   attempt *n* took the pair's slot. Written BEFORE any forge write, in the same compare-and-swap
                          that checks the cap, so two hosts cannot both take the last slot.
* ``closed.json``         the pair was closed (the terminal receipt). A pair with this file is never reserved again, on any
                          host: that is the replay and reopened-pair protection.
* ``abandoned-<n>.json``  attempt *n* is proven not to have closed anything (written only by ``recover``).

The cap counts DISTINCT pairs that have any ``reserved`` file, so a retry of the same pair never spends a second slot and an
uncertain slot is never released. An attempt with no ``closed`` and no matching ``abandoned`` is **ambiguous**: a new attempt
for that pair is refused until ``recover`` resolves it from live GitHub evidence, or the checkout that reserved it resumes
that same attempt when only its own marker is on the open issue (``check(..., resumeAttempt=n)``; no new slot). Each
reservation records the approval record's sha256 and the closure decision (``closureSha8``) its marker may carry. Nothing
here ever deletes or edits.

The ledger is only shared if every host talks to the SAME remote, so the remote is bound to the pilot's repository: its
fetch and push URLs (resolved by ``GitRefLedgerStore.resolveUrls``, ``insteadOf`` rewrites included) must both name
``github.com/<spec repo>`` over https or ssh. A checkout whose ``origin``, or whose ``GAIA_STEWARD_PILOT_REMOTE``, points
anywhere else is refused before anything is read or written (#2494 hardening, R7).

Approval is the founder-merged record on ``main`` of that same remote, not whatever a checkout holds (R6): before every
pilot gate, reservation, closing marker and close, ``requirePublished`` fetches ``main`` afresh into a private ref and requires each
decision record's local bytes to equal the bytes at that fetched commit. A host with a stale checkout therefore stops as
soon as ``main`` revokes or changes the record, and a host that cannot fetch ``main`` refuses. Each reservation also
carries the record's sha256; a reservation whose digest differs from an earlier one is refused, so a record changed in
the middle of a pilot stops it rather than silently continuing under different text.

An attempt belongs to the run that reserved it until it closes or is abandoned (R4). The executor calls
``requireCurrentAttempt`` immediately before it posts the closing marker and again immediately before the close, so a run
whose attempt another host has abandoned (or superseded with a later attempt, or closed) stops without writing to GitHub.
``abandon`` refuses a pair that is closed, an attempt already abandoned and an attempt that is not the latest, and the
executor's recovery refuses to abandon a reservation younger than ``RECOVER_MIN_AGE``.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from gaia_cli.steward.clock import utcNow
from gaia_cli.steward.custody import CustodyError, GitEvidenceStore
from gaia_cli.steward.issuehygiene.closure import ActionRefused
from gaia_cli.steward.ledger import FETCH_LOCK_MARKERS, LedgerConflict, LedgerUnavailable

REMOTE_ENV = "GAIA_STEWARD_PILOT_REMOTE"
# Under the protected ``steward/evidence-*`` namespace (S2): a pilot ledger ref can be neither deleted nor rewritten.
LEDGER_REF_PREFIX = "steward/evidence-pilot-"
ATTEMPTS = 6
PAIRS = "pairs"
AUTHORITY_BRANCH = "main"
RECORD_LIMIT = 256 * 1024
# An executor run (gate, reservation, marker, re-reads, close) takes seconds to a few minutes. Recovery may abandon an
# attempt only when it is far older than that, so a live run on another host is never abandoned under it. There is no
# override: an attempt younger than this waits. The age compares this host's clock with the reserving host's ``reservedAt``,
# so the floor assumes roughly synchronized host clocks; under clock skew the run's own re-read of its attempt immediately
# before the marker and before the close is the backstop.
RECOVER_MIN_AGE = timedelta(minutes=30)
# https://[user[:token]@]github.com/<owner>/<repo>[.git][/], ssh://git@github.com[:22]/<owner>/<repo>[.git] and the scp form
# git@github.com:<owner>/<repo>[.git]. Anything else (another host, a local path, plain http, a lookalike host) is not
# the pilot repository.
GITHUB_REMOTE_RE = re.compile(
    r"^(?:https://(?:[^@/\s]+@)?github\.com(?::443)?/|ssh://git@github\.com(?::22)?/|git@github\.com:)"
    r"([A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)/([A-Za-z0-9._-]+?)(?:\.git)?/?$",
    re.IGNORECASE,
)


def githubRepoOf(url: object) -> str | None:
    """``owner/repo`` (lower case) for a github.com https or ssh remote URL, or None for anything else."""

    if not isinstance(url, str):
        return None
    found = GITHUB_REMOTE_RE.fullmatch(url.strip())
    if found is None or found.group(2) in (".", ".."):
        return None
    return f"{found.group(1)}/{found.group(2)}".lower()


def pairHash(key: str, issue: int) -> str:
    return hashlib.sha256(f"{key}\n{issue}".encode("utf-8")).hexdigest()[:20]


def stamp() -> str:
    """The Steward clock (the real UTC clock in production; tests pin it), so ledger times and gate times agree."""
    return utcNow().strftime("%Y-%m-%dT%H:%M:%SZ")


def canonical(data: Mapping[str, Any]) -> bytes:
    return (json.dumps(data, sort_keys=True, indent=2) + "\n").encode("utf-8")


class PilotLedger:
    """The shared pilot ledger for one decision id. Every failure is an ``ActionRefused`` (fail closed)."""

    def __init__(self, root: Path, decisionId: str, repo: str, *, remote: str | None = None,
                 store: GitEvidenceStore | None = None) -> None:
        self.decisionId = decisionId
        self.repo = repo
        self.ref = f"{LEDGER_REF_PREFIX}{decisionId}"
        self.authorityRef = "refs/steward/pilot-authority-" + hashlib.sha256(
            f"{remote or os.environ.get(REMOTE_ENV, 'origin')}\0{decisionId}".encode("utf-8")).hexdigest()[:12]
        try:
            self.store = store or GitEvidenceStore(root, remote or os.environ.get(REMOTE_ENV, "origin"), self.ref)
        except (ValueError, CustodyError) as exc:
            raise ActionRefused(f"the shared pilot ledger is unavailable: {exc}", code="pilot-ledger") from exc
        self.bindRemote()

    def bindRemote(self) -> None:
        """Refuse unless the remote's fetch AND push URLs both name ``github.com/<pilot repo>`` (R7). The URLs are never
        echoed: they can carry a credential."""

        want = githubRepoOf(f"https://github.com/{self.repo}") if isinstance(self.repo, str) else None
        if want is None:
            raise ActionRefused(f"pilot {self.decisionId} names no valid GitHub repository", code="pilot-ledger-remote")
        try:
            urls = self.store.resolveUrls()
        except (LedgerUnavailable, CustodyError) as exc:
            raise ActionRefused(f"the shared pilot ledger remote {self.store.remote!r} has no usable URL: {exc}",
                                code="pilot-ledger-remote") from exc
        if any(githubRepoOf(url) != want for url in urls):
            raise ActionRefused(f"the shared pilot ledger remote {self.store.remote!r} does not resolve to github.com/{self.repo} "
                                "for both fetch and push; a ledger on any other remote is not shared with the other hosts, "
                                f"so it bounds nothing (set {REMOTE_ENV} to a remote of the pilot repository)",
                                code="pilot-ledger-remote")

    # -- authority: the founder-merged record on main (R6) -----------------------------------------------------------
    def publishedTip(self) -> str:
        """Fetch ``main`` of the bound remote afresh into a private ref and return its commit. Refuses when it cannot."""

        store = self.store
        try:
            fetchUrl, _ = store.resolveUrls()
            refspec = f"+refs/heads/{AUTHORITY_BRANCH}:{self.authorityRef}"
            with store.fetchGuard:
                for attempt in range(ATTEMPTS):
                    result = store.git(["fetch", "--no-tags", "--quiet", "--refmap=", store.ephemeralRemote, refspec],
                                       timeout=store.remoteTimeout, env=store._remoteEnv(fetchUrl))
                    if result.returncode == 0:
                        break
                    text = store.outputText(result)
                    if any(marker in text for marker in FETCH_LOCK_MARKERS) and attempt < ATTEMPTS - 1:
                        time.sleep(0.05 * (attempt + 1))
                        continue
                    raise ActionRefused(f"{AUTHORITY_BRANCH} of github.com/{self.repo} could not be fetched, so the approval "
                                        "cannot be confirmed against the founder-merged record", code="pilot-authority-unverified")
                return store.plumb(["rev-parse", "--verify", f"{self.authorityRef}^{{commit}}"])
        except ActionRefused:
            raise
        except (CustodyError, LedgerUnavailable) as exc:
            raise ActionRefused(f"{AUTHORITY_BRANCH} of github.com/{self.repo} could not be fetched: {exc}",
                                code="pilot-authority-unverified") from exc

    def requirePublished(self, root: Path, paths: Iterable[Path | str]) -> dict[str, str]:
        """Each decision record's local bytes must equal the bytes at freshly fetched ``main``. Returns ``{path: sha256}``.

        An approval that exists only in this checkout (a branch, an edit, or a stale copy that ``main`` has since revoked or
        changed) authorizes nothing."""

        tip = self.publishedTip()
        digests: dict[str, str] = {}
        for path in paths:
            relative = Path(path).as_posix()
            try:
                local = (root / relative).read_bytes()
                published = self.store.readFile(tip, relative, limit=RECORD_LIMIT)
            except OSError as exc:
                raise ActionRefused(f"{relative} could not be read: {type(exc).__name__}", code="pilot-unauthorized") from exc
            except (CustodyError, LedgerUnavailable) as exc:
                raise ActionRefused(f"{relative} could not be read at {AUTHORITY_BRANCH}: {exc}",
                                    code="pilot-authority-unverified") from exc
            if published is None:
                raise ActionRefused(f"{relative} is not on {AUTHORITY_BRANCH} of github.com/{self.repo}: a pilot runs only on "
                                    "the founder-merged record, never on a checkout's own copy", code="pilot-unauthorized")
            if published != local:
                raise ActionRefused(f"{relative} in this checkout differs from {AUTHORITY_BRANCH} of github.com/{self.repo} "
                                    f"(commit {tip[:12]}): the approval was revoked or changed there, or this checkout is stale; "
                                    "update the checkout and decide again", code="pilot-unauthorized")
            digests[relative] = hashlib.sha256(local).hexdigest()
        return digests

    # -- reads -------------------------------------------------------------------------------------------------------
    def tip(self) -> str | None:
        try:
            return self.store.snapshot()
        except (CustodyError, LedgerUnavailable) as exc:
            raise ActionRefused(f"the shared pilot ledger could not be read: {exc}", code="pilot-ledger") from exc

    def state(self, tip: str | None) -> dict[str, dict[str, Any]]:
        """``{pair hash: {key, issue, attempts: [n], abandoned: [n], closed: bool}}`` at *tip*."""
        if tip is None:
            return {}
        try:
            listing = self.store.git(["ls-tree", "-r", "--name-only", tip], timeout=self.store.localTimeout)
            if listing.returncode != 0:
                raise ActionRefused("the shared pilot ledger tree could not be listed", code="pilot-ledger")
            found: dict[str, dict[str, Any]] = {}
            for name in listing.stdout.decode("utf-8", "replace").split():
                parts = name.split("/")
                if len(parts) != 3 or parts[0] != PAIRS:
                    continue
                entry = found.setdefault(parts[1], {"attempts": [], "abandoned": [], "closed": False})
                leaf = parts[2]
                if leaf == "closed.json":
                    entry["closed"] = True
                elif leaf.startswith("reserved-") and leaf.endswith(".json"):
                    entry["attempts"].append(int(leaf[len("reserved-"):-5]))
                elif leaf.startswith("abandoned-") and leaf.endswith(".json"):
                    entry["abandoned"].append(int(leaf[len("abandoned-"):-5]))
            for digest, entry in found.items():
                # ``ls-tree`` lists names lexically (``reserved-10`` before ``reserved-2``); attempts are numbers.
                entry["attempts"].sort()
                entry["abandoned"].sort()
                first = entry["attempts"][0] if entry["attempts"] else None
                if first is None:
                    raise ActionRefused(f"pilot ledger pair {digest} has no reservation; refusing to interpret it", code="pilot-ledger")
                raw = self.store.readFile(tip, f"{PAIRS}/{digest}/reserved-{first}.json", limit=64 * 1024)
                record = json.loads(raw or b"{}")
                entry["key"], entry["issue"] = record.get("key"), record.get("issue")
                entry["recordSha256"] = record.get("recordSha256")
                if pairHash(str(entry["key"]), int(entry["issue"])) != digest:
                    raise ActionRefused(f"pilot ledger pair {digest} does not match its own record", code="pilot-ledger")
            return found
        except ActionRefused:
            raise
        except (CustodyError, LedgerUnavailable, ValueError, TypeError) as exc:
            raise ActionRefused(f"the shared pilot ledger could not be interpreted: {exc}", code="pilot-ledger") from exc

    def reservation(self, tip: str | None, key: str, issue: int, attempt: int) -> dict[str, Any]:
        """The ``reserved-<attempt>.json`` record of a pair at *tip*. Refuses when it is missing or unreadable."""
        try:
            raw = None if tip is None else self.store.readFile(
                tip, f"{PAIRS}/{pairHash(key, issue)}/reserved-{attempt}.json", limit=64 * 1024)
            record = json.loads(raw) if raw is not None else None
        except (CustodyError, LedgerUnavailable, ValueError) as exc:
            raise ActionRefused(f"pilot ledger reservation {attempt} for {key} #{issue} is unreadable: {exc}",
                                code="pilot-ledger") from exc
        if not isinstance(record, dict) or record.get("key") != key or record.get("issue") != issue \
                or record.get("attempt") != attempt:
            raise ActionRefused(f"pilot ledger reservation {attempt} for {key} #{issue} is missing or does not match",
                                code="pilot-ledger")
        return record

    def reservationAge(self, tip: str | None, key: str, issue: int, attempt: int, now: datetime) -> timedelta:
        """How long ago attempt *attempt* was reserved. An unreadable or future time refuses (it is never treated as old)."""
        record = self.reservation(tip, key, issue, attempt)
        try:
            moment = datetime.strptime(str(record.get("reservedAt")), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        except ValueError as exc:
            raise ActionRefused(f"pilot ledger reservation {attempt} for {key} #{issue} has no valid reservedAt",
                                code="pilot-ledger") from exc
        return now - moment

    def requireCurrentAttempt(self, key: str, issue: int, attempt: int, *, recordSha256: str | None = None) -> None:
        """Refuse unless *attempt* is still this pair's live attempt on the shared remote: not closed, not abandoned, and no
        later attempt. Read fresh; called immediately before each GitHub write of a pilot closure (R4).

        ``recordSha256``, when given, is the digest of the approval record as it stands now (already proven equal to
        ``main``); it must equal the digest stamped on the reservation, so a record changed after the reservation stops the
        run before its marker and before its close, not only at the next reservation."""
        tip = self.tip()
        entry = self.state(tip).get(pairHash(key, issue))
        if entry is None or attempt not in entry["attempts"]:
            raise ActionRefused(f"attempt {attempt} for {key} #{issue} is not in the shared pilot ledger; nothing is written",
                                code="pilot-attempt-superseded")
        if entry["closed"]:
            raise ActionRefused(f"{key} #{issue} was recorded closed by another attempt while attempt {attempt} was in flight; "
                                "nothing is written", code="pilot-attempt-superseded")
        if attempt in entry["abandoned"]:
            raise ActionRefused(f"attempt {attempt} for {key} #{issue} was abandoned by a recovery while it was in flight; "
                                "nothing is written", code="pilot-attempt-superseded")
        if max(entry["attempts"]) != attempt:
            raise ActionRefused(f"a later attempt ({max(entry['attempts'])}) for {key} #{issue} exists; attempt {attempt} "
                                "writes nothing", code="pilot-attempt-superseded")
        if recordSha256 is not None and self.reservation(tip, key, issue, attempt).get("recordSha256") != recordSha256:
            raise ActionRefused(f"the approval record changed after attempt {attempt} for {key} #{issue} was reserved (its bytes "
                                "no longer match the reservation's recordSha256); a changed record is a new founder decision, "
                                "so nothing is written", code="pilot-unauthorized")

    def check(self, key: str, issue: int, maxClosures: int, *, resumeAttempt: int | None = None) -> dict[str, Any]:
        """Read-only gate view: refuses a closed pair, an ambiguous attempt, or a full cap; else returns the pair's state.

        ``resumeAttempt`` admits exactly one unresolved attempt: the pair's latest, when it is the only unresolved one. That
        is the recovery resume of an attempt whose own marker is already on the issue (``--pilot-recover``); it never takes
        a new slot and never admits any other attempt."""
        found = self.state(self.tip())
        return self.admit(found, key, issue, maxClosures, resumeAttempt=resumeAttempt)

    @staticmethod
    def admit(found: Mapping[str, dict[str, Any]], key: str, issue: int, maxClosures: int, *,
              resumeAttempt: int | None = None) -> dict[str, Any]:
        entry = found.get(pairHash(key, issue))
        if resumeAttempt is not None:
            if entry is None or entry["closed"]:
                raise ActionRefused(f"{key} #{issue} has no unresolved attempt {resumeAttempt} to resume", code="pilot-ledger")
            unresolved = [n for n in entry["attempts"] if n not in entry["abandoned"]]
            if unresolved != [resumeAttempt] or max(entry["attempts"]) != resumeAttempt:
                raise ActionRefused(f"attempt {resumeAttempt} for {key} #{issue} is not the pair's only unresolved, latest "
                                    "attempt; it cannot be resumed", code="pilot-ledger")
            return entry
        if entry is not None:
            if entry["closed"]:
                raise ActionRefused(f"{key} #{issue} is already closed in the shared pilot ledger; a reopened issue is a "
                                    "founder decision, never a second closure", code="pilot-replay")
            unresolved = [n for n in entry["attempts"] if n not in entry["abandoned"]]
            if unresolved:
                raise ActionRefused(f"{key} #{issue} has an unresolved attempt ({max(unresolved)}) in the shared pilot ledger; "
                                    "resolve it with --pilot-recover from live GitHub evidence before any retry",
                                    code="pilot-ambiguous")
            return entry
        if len(found) >= maxClosures:
            raise ActionRefused(f"pilot cap ({maxClosures}) already exhausted in the shared pilot ledger", code="pilot-cap")
        return {"attempts": [], "abandoned": [], "closed": False}

    # -- writes (compare-and-swap, append-only) ---------------------------------------------------------------------------
    def append(self, build: Any, message: str) -> Any:
        """Run ``build(state) -> (files, result)`` against the freshest tip and CAS-publish ``files``; retry only on a lost
        race, re-deciding from the new state. The result is returned only after the write is read back."""
        last: Exception | None = None
        for _ in range(ATTEMPTS):
            tip = self.tip()
            files, result = build(self.state(tip))
            try:
                self.store.commitFiles(tip, files, message)
            except LedgerConflict as exc:
                last = exc
                continue
            except (CustodyError, LedgerUnavailable) as exc:
                raise ActionRefused(f"the shared pilot ledger write failed: {exc}", code="pilot-ledger") from exc
            for path, data in files.items():       # a write counts only when the remote shows it
                after = self.tip()
                if after is None or self.store.readFile(after, path, limit=64 * 1024) != data:
                    raise ActionRefused("the shared pilot ledger write could not be read back", code="pilot-ledger")
            return result
        raise ActionRefused(f"the shared pilot ledger stayed contended: {last}", code="pilot-ledger")

    def reserve(self, key: str, issue: int, runId: str, maxClosures: int, *, recordSha256: str,
                closureSha8: str | None = None, stateEventsBaseline: Mapping[str, Any] | None = None,
                stateReason: str | None = None) -> int:
        """Take the pair's slot in one compare-and-swap with the cap check. Returns the attempt number.

        ``recordSha256`` is the digest of the approval record this reservation runs under (already proven equal to
        ``main``). It is stamped on the reservation, and a digest that differs from any earlier reservation's is refused.
        ``closureSha8`` is the closure decision whose marker this attempt may post; a resume requires the marker on the
        issue to carry exactly this value. ``stateEventsBaseline`` (the count and digest of the issue's close/reopen events
        when the slot is taken) and ``stateReason`` (the planned close reason) let recovery decide from GitHub's own
        history, by position and never by a host clock, whether anything was closed or reopened since."""

        if not isinstance(recordSha256, str) or re.fullmatch(r"[0-9a-f]{64}", recordSha256) is None:
            raise ActionRefused("a pilot reservation needs the approval record's sha256", code="pilot-unauthorized")
        if closureSha8 is not None and (not isinstance(closureSha8, str) or re.fullmatch(r"[0-9a-f]{8}", closureSha8) is None):
            raise ActionRefused("a pilot reservation's closureSha8 must be eight hex digits", code="pilot-ledger")

        def build(found: Mapping[str, dict[str, Any]]) -> tuple[dict[str, bytes], int]:
            earlier = {entry.get("recordSha256") for entry in found.values()}
            if None in earlier:
                raise ActionRefused("an earlier reservation in this pilot's ledger predates record stamping (it carries no "
                                    "recordSha256), so the approval it ran under cannot be compared; only clearing the pilot "
                                    "ledger ref with founder approval lifts this", code="pilot-unauthorized")
            if earlier and earlier != {recordSha256}:
                raise ActionRefused("the approval record changed during this pilot (earlier reservations ran under different "
                                    "record bytes); a changed record is a new founder decision, never a continuation",
                                    code="pilot-unauthorized")
            entry = self.admit(found, key, issue, maxClosures)
            number = (max(entry["attempts"]) if entry["attempts"] else 0) + 1
            record = {"schemaVersion": "steward-pilot-reservation-v1", "decision": self.decisionId, "key": key, "issue": issue,
                      "attempt": number, "runId": runId, "reservedAt": stamp(), "host": os.uname().nodename,
                      "recordSha256": recordSha256}
            if closureSha8 is not None:
                record["closureSha8"] = closureSha8
            if stateEventsBaseline is not None:
                record["stateEventsBaseline"] = dict(stateEventsBaseline)
            if stateReason is not None:
                record["stateReason"] = stateReason
            return {f"{PAIRS}/{pairHash(key, issue)}/reserved-{number}.json": canonical(record)}, number

        return self.append(build, f"pilot {self.decisionId}: reserve {key} #{issue}")

    def close(self, key: str, issue: int, receipt: Mapping[str, Any]) -> None:
        """Record the terminal closed receipt. Idempotent for the same bytes; refuses different bytes."""

        def build(found: Mapping[str, dict[str, Any]]) -> tuple[dict[str, bytes], None]:
            return {f"{PAIRS}/{pairHash(key, issue)}/closed.json": canonical(
                {"schemaVersion": "steward-pilot-closed-v1", "decision": self.decisionId, "key": key, "issue": issue,
                 "receipt": dict(receipt)})}, None

        self.append(build, f"pilot {self.decisionId}: closed {key} #{issue}")

    def abandon(self, key: str, issue: int, attempt: int, evidence: Mapping[str, Any]) -> None:
        """Record that *attempt* closed nothing. Decided again inside the compare-and-swap: a closed pair, an attempt already
        abandoned, or an attempt that is not the pair's latest is refused (R4)."""

        def build(found: Mapping[str, dict[str, Any]]) -> tuple[dict[str, bytes], None]:
            entry = found.get(pairHash(key, issue))
            if entry is None or attempt not in entry["attempts"]:
                raise ActionRefused("no such attempt to abandon", code="pilot-ledger")
            if entry["closed"]:
                raise ActionRefused(f"{key} #{issue} is closed in the shared pilot ledger; an attempt of a closed pair is "
                                    "never abandoned", code="pilot-ledger")
            if attempt in entry["abandoned"]:
                raise ActionRefused(f"attempt {attempt} for {key} #{issue} is already abandoned", code="pilot-ledger")
            if max(entry["attempts"]) != attempt:
                raise ActionRefused(f"attempt {attempt} for {key} #{issue} is not the latest attempt; refusing to abandon it",
                                    code="pilot-ledger")
            return {f"{PAIRS}/{pairHash(key, issue)}/abandoned-{attempt}.json": canonical(
                {"schemaVersion": "steward-pilot-abandoned-v1", "decision": self.decisionId, "key": key, "issue": issue,
                 "attempt": attempt, "evidence": dict(evidence), "abandonedAt": stamp()})}, None

        self.append(build, f"pilot {self.decisionId}: abandon {key} #{issue} attempt {attempt}")
