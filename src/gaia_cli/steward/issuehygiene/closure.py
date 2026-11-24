"""Closure authority for issue hygiene (contract sections 3.4 and 3.5, lane B).

Only items the reconciler marked authority A, under an enabled rule, in a complete census,
become plans. ``executeClosure`` re-reads the live issue and writes nothing unless the
live state still matches the manifest snapshot. Every outcome is one JSON line in an
append-only receipts file. Issues are never deleted.

Closing is serialized per (key, issue) by a lock file next to the receipts. Under the lock the
closer re-reads the receipts and the live issue, so two closers cannot both comment or both
close. Closing comments preserve the full original candidate information, and a long payload
is split across marker-linked comments. The receipt records the sha256 of what was preserved.

Founder ruling #10 (steward-issue-closure-authority): every receipt names both the Steward owner and the worker
(``stewardOwner``, ``worker``), the ratified authority record, the exact closure proof, and the live state before
and after the closure. The public executor refuses to write anything without an attributable owner and worker.

Forge calls go through the small ``IssueForge`` protocol so the executor can be tested
with a fake. The GitHub REST implementation lives in ``scripts/steward_issue_reconcile.py``.
Lock files need POSIX ``fcntl``; the Steward runs on Linux.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
import sys
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Mapping, Protocol

from gaia_cli.steward.issuehygiene.census import bodySha256
from gaia_cli.steward.issuehygiene.hygienepolicy import HygienePolicy, KNOWN_RULE_IDS
from gaia_cli.steward.issuehygiene.reconcile import (
    CLOSABLE_STATES,
    RULE_A1,
    RULE_A2,
    RULE_A3,
    RULE_A4,
    RULE_A5,
)
from gaia_cli.steward.primitives.redact import scrub

RECEIPT_SCHEMA = "steward-issue-closure-receipt-v1"
MARKER_PREFIX = "<!-- gaia-steward-closure:"
PART_PREFIX = "<!-- gaia-steward-closure-part:"
# GitHub accepts comments up to 65,536 characters. Keep headroom under that limit.
COMMENT_LIMIT = 60_000
INLINE_LIMIT = 30_000
PART_SIZE = 40_000
OUTCOMES = ("closed", "stale-skip", "already-closed", "failed", "blocked", "blocked-identity")
DONE_OUTCOMES = ("closed", "already-closed")
COMMENT_URL = re.compile(r"https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/issues/(\d+)#issuecomment-(\d+)")
COMMENT_ID = re.compile(r"issuecomment-(\d+)")
EVIDENCE_DETAIL_LIMIT = 300
# Attribution names (founder ruling #10): short, printable identifiers, never free text.
ATTRIBUTION_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._:@/+-]{0,119}")
OWNER_ENV = "GAIA_STEWARD_OWNER"
WORKER_ENV = "GAIA_STEWARD_WORKER"

REASONS = {
    RULE_A1: "The exact suggested-id registry record links to the same repo and file as the evidence URL (git ref may differ), so the candidate is already curated.",
    RULE_A2: "The suite registry version (or a merged sync PR) matches the umbrella payload, every candidate row is resolved, and no child intake remains open.",
    RULE_A3: "A newer open umbrella of the same suite carries the unresolved component adds and lists every remaining child.",
    RULE_A4: "A lower-numbered open child with the same candidate id and evidence URL stays canonical.",
    RULE_A5: "The gh-aw workflows this report describes are listed in policy and reported disabled by the census workflow listing.",
}


class ActionRefused(Exception):
    """The action cannot be performed as written, or the checkout no longer proves it. Nothing is written.

    ``code`` is the machine-readable reason the driver records as a ``refused`` outcome (B8 H-3a).
    """

    def __init__(self, message: str, code: str = "refused") -> None:
        super().__init__(message)
        self.code = code


def resolveAttribution(attribution: Mapping[str, Any] | None = None, environ: Mapping[str, str] | None = None) -> dict[str, str]:
    """The attributable Steward owner and worker for a closure, or an ``ActionRefused`` before anything is written.

    Founder ruling #10: closures carry receipts that hold the Steward owner accountable, so a closure with no named
    owner or no named worker is not performed. ``attribution`` (``stewardOwner`` and ``worker``) wins over the
    ``GAIA_STEWARD_OWNER`` and ``GAIA_STEWARD_WORKER`` environment variables.
    """
    environ = os.environ if environ is None else environ
    given = dict(attribution or {})
    found: dict[str, str] = {}
    for field, variable in (("stewardOwner", OWNER_ENV), ("worker", WORKER_ENV)):
        value = given.get(field)
        if value is None:
            value = environ.get(variable)
        if not isinstance(value, str) or not value.strip():
            raise ActionRefused(f"a closure needs an attributable {field}: pass it or set {variable}", code="attribution-missing")
        value = value.strip()
        if ATTRIBUTION_RE.fullmatch(value) is None or scrub(value) != value:
            raise ActionRefused(f"{field} must be a short printable identifier (letters, digits, space and . _ : @ / + -)",
                                code="attribution-invalid")
        found[field] = value
    return found


def attributionProblem(entry: Mapping[str, Any]) -> str | None:
    """Why a receipt entry is not attributable, or None when it names a valid Steward owner and worker."""
    for field in ("stewardOwner", "worker"):
        value = entry.get(field)
        if not isinstance(value, str) or ATTRIBUTION_RE.fullmatch(value) is None:
            return f"the receipt does not name a valid {field}"
    return None


class ForgeBlockedError(Exception):
    """Auth, rate or transport failure: nothing about the item is known, so the batch stops."""


class ForgeItemError(Exception):
    """A failure that concerns one item only; the batch may continue."""


class ForgeIdentityError(ForgeItemError):
    """The live issue is not the one the plan names: locked, a pull request, renumbered or transferred."""


class IssueForge(Protocol):
    def getIssue(self, number: int) -> dict:
        """Live issue: number, title, state, stateReason, updatedAt, body, labels, locked, htmlUrl."""

    def listComments(self, number: int) -> list[dict]:
        """Comments as dicts with ``body``, ``url`` and ``author`` (the login) keys."""

    def addComment(self, number: int, body: str) -> str | None:
        """Post a comment; return its URL when the forge reports one."""

    def closeIssue(self, number: int, stateReason: str, duplicateOf: int | None = None) -> None:
        """Close with a GitHub state reason. Never deletes."""

    def whoami(self) -> str:
        """The login the forge writes as. Raises when it cannot be determined."""


@dataclass(frozen=True)
class ResumeState:
    """Which (key, issue) pairs a receipts file already records as done."""

    done: frozenset
    corrupt: int = 0

    def isDone(self, key: str, issue: int) -> bool:
        return (key, issue) in self.done

    def keys(self) -> frozenset:
        return frozenset(key for key, issue in self.done)


def isoTime(now: Any) -> str:
    if isinstance(now, datetime):
        moment = now if now.tzinfo is not None else now.replace(tzinfo=timezone.utc)
        return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return str(now)


def closureSha8(item: Mapping[str, Any]) -> str:
    """Eight hex digits that identify one closure decision, the value our closing markers carry.

    It covers the key, rule, issue, transition, proof evidence and preserved payload, and nothing that moves
    when we comment: not the manifest digest (which includes the census fetch time), not ``updatedAt``. A crash
    between our comment and our close therefore resumes on the same marker even after a census refresh, while
    a marker for a different decision (other evidence, other payload, other rule) is never proof.
    """
    transition = item["proposedTransition"]
    material = {
        "key": item["key"], "issue": item.get("issue"), "ruleId": item["ruleId"],
        "stateReason": transition["stateReason"], "duplicateOf": transition.get("duplicateOf"),
        "canonical": item.get("canonical"), "parent": item.get("parent"),
        "evidence": [[entry["type"], entry["ref"], entry.get("sha256")] for entry in item["evidence"]],
        "original": item["original"],
    }
    canonical = json.dumps(material, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:8]


def markerLine(key: str, sha8: str) -> str:
    return f"{MARKER_PREFIX}{key}:{sha8} -->"


def partMarkerLine(key: str, sha8: str, index: int, total: int) -> str:
    return f"{PART_PREFIX}{key}:{sha8}:{index}/{total} -->"


def fencedText(text: str) -> str:
    """Fence text in a block that its own backticks cannot close."""
    longest = max((len(match.group(0)) for match in re.finditer(r"`+", text)), default=0)
    fence = "`" * max(3, longest + 1)
    return f"{fence}text\n{text}\n{fence}"


def preservedTextOf(original: Mapping[str, Any]) -> str:
    """The preserved candidate information: the original payload as pretty-printed, sorted JSON.

    Scrubbed again here, as a second line of defence (B7 M3): the comments, the receipts and the digests all
    derive from this text, so no stored copy can hold a credential-shaped substring.
    """
    return scrub(json.dumps(original, indent=2, sort_keys=True, ensure_ascii=False))


def chunked(text: str, size: int) -> list[str]:
    return [text[index:index + size] for index in range(0, len(text), size)] or [""]


def buildClosureComments(item: dict, manifest: dict) -> list[str]:
    """The closing comments, in posting order. The first carries the marker; later parts are linked by marker.

    Small preserved information sits inline in the first comment. Larger information is split into
    ``PART_SIZE`` pieces, each in its own comment. Concatenating the pieces reproduces the preserved text
    exactly, and its sha256 is recorded in the receipt.
    """
    sha8 = manifest["manifestSha256"][:8]
    key = item["key"]
    ruleId = item["ruleId"]
    transition = item["proposedTransition"]
    preserved = preservedTextOf(item["original"])
    digest = hashlib.sha256(preserved.encode("utf-8")).hexdigest()
    parts = chunked(preserved, PART_SIZE) if len(preserved) > INLINE_LIMIT else []
    closure = closureSha8(item)
    lines = [
        markerLine(key, closure),
        "",
        "### Closed by the Gaia steward issue hygiene rule",
        "",
        f"Rule **{ruleId}** closed this issue because its proof held in reconciliation manifest `{sha8}`. "
        "**Nothing was deleted.** The preserved work is linked below. Reopen this issue to reverse the closure.",
        "",
        f"- **Reason:** {REASONS[ruleId]}",
        f"- **Closed as:** `{transition['stateReason']}`"
        + (f" (duplicate of #{transition['duplicateOf']})" if transition.get("duplicateOf") else ""),
    ]
    if item.get("parent") is not None:
        lines.append(f"- **Parent umbrella:** #{item['parent']}")
    if item.get("canonical") is not None:
        lines.append(f"- **Canonical:** #{item['canonical']}")
    lines += ["", "**Proof**", ""]
    for entry in item["evidence"]:
        digestNote = f", sha256 {entry['sha256'][:12]}" if entry.get("sha256") else ""
        detail = scrub(str(entry.get("detail", "")))[:EVIDENCE_DETAIL_LIMIT]
        lines.append(f"- `{entry['ref']}` ({entry['type']}{digestNote}): {detail}")
    lines += ["", f"**Preserved candidate information** (sha256 `{digest}`, {len(preserved)} characters)", ""]
    if not parts:
        lines += ["<details><summary>Original payload</summary>", "", fencedText(preserved), "", "</details>", ""]
    else:
        lines += [
            f"The preserved candidate information is larger than one comment. It is split across {len(parts) + 1} "
            f"comments: this one and the {len(parts)} part comment(s) that follow, each marked "
            "`gaia-steward-closure-part`. Concatenated in order, they reproduce the sha256 above.",
            "",
        ]
    comments = ["\n".join(lines)]
    for index, text in enumerate(parts, start=1):
        comments.append("\n".join([
            partMarkerLine(key, closure, index, len(parts)),
            "",
            f"Preserved candidate information, part {index} of {len(parts)} (sha256 `{digest}`).",
            "",
            fencedText(text),
            "",
        ]))
    return comments


def buildClosureComment(item: dict, manifest: dict) -> str:
    """The first closing comment. Kept for callers that only need the marker-carrying comment."""
    return buildClosureComments(item, manifest)[0]


def preservedSha256Of(original: Mapping[str, Any]) -> str:
    return hashlib.sha256(preservedTextOf(original).encode("utf-8")).hexdigest()


COMPACT_FIELDS = (
    "key", "issue", "ruleId", "authority", "state", "stateReason", "duplicateOf", "parent", "canonical",
    "closureSha8", "preservedSha256",
)


def compactPlan(plan: Mapping[str, Any]) -> dict[str, Any]:
    """A closure plan as an action or debt payload: identifiers, digests and the proof's references only.

    The closing comments and the preserved candidate information are dropped. ``gateClosure`` rebuilds them
    from the census, and the digests prove they are the same closure.
    """
    compact = {field: plan.get(field) for field in COMPACT_FIELDS}
    compact["expectedSnapshot"] = dict(plan["expectedSnapshot"])
    compact["evidence"] = [
        {"type": entry.get("type"), "ref": entry.get("ref"), "sha256": entry.get("sha256")}
        for entry in plan.get("evidence") or []
    ]
    return compact


def planClosures(manifest: dict, policy: HygienePolicy, done: frozenset | set | None = None) -> list[dict]:
    """Ordered closure plans for authority-A items, capped by ``maxClosuresPerRun``.

    Empty unless writes are enabled and the census is complete. Duplicate closures are
    planned only when their canonical item is itself not closed by this run.

    ``done`` holds the (key, issue) pairs the checkout's receipts already record as closed. They are dropped
    before the cap is applied (B8 M-2), so ten recorded closures never starve the next plan, and a pair the
    steward closed once is never planned again, even when a person reopened it (B8 H-1).
    """
    if manifest.get("censusStatus") != "complete" or not policy.writesEnabled:
        return []
    doneSet = frozenset(done or ())
    byIssue = {item["issue"]: item for item in manifest["items"]}
    plans: list[dict] = []
    for item in sorted(manifest["items"], key=lambda entry: entry["issue"]):
        if len(plans) >= policy.maxClosuresPerRun:
            break
        if (item["key"], item["issue"]) in doneSet:
            continue
        if item["authority"] != "A" or item["ruleId"] is None or not policy.ruleEnabled(item["ruleId"]):
            continue
        transition = item["proposedTransition"]
        if transition["action"] != "close" or item["state"] not in CLOSABLE_STATES:
            continue
        if item["ruleId"] == RULE_A4:
            canonical = byIssue.get(item["canonical"])
            if canonical is None or canonical["authority"] == "A":
                continue
        if item["ruleId"] == RULE_A3:
            # A3 needs its superseder open after the pass; a superseder closed by this plan is a refusal.
            superseder = byIssue.get(item["canonical"])
            if superseder is None or superseder["authority"] == "A":
                continue
        comments = buildClosureComments(item, manifest)
        plans.append({
            "key": item["key"],
            "issue": item["issue"],
            "ruleId": item["ruleId"],
            "authority": "A",
            "state": item["state"],
            "stateReason": transition["stateReason"],
            "duplicateOf": transition.get("duplicateOf"),
            "parent": item["parent"],
            "canonical": item["canonical"],
            "reason": REASONS[item["ruleId"]],
            "expectedSnapshot": item["snapshot"],
            "original": item["original"],
            "evidence": [dict(entry, detail=scrub(str(entry.get("detail", "")))[:EVIDENCE_DETAIL_LIMIT]) for entry in item["evidence"]],
            "closureSha8": closureSha8(item),
            "preservedSha256": preservedSha256Of(item["original"]),
            "comment": comments[0],
            "comments": comments,
        })
    return plans


def itemDigest(plan: Mapping[str, Any]) -> str:
    """The evidence digest of ONE closure: its key, issue, rule, transition, proof evidence and preserved payload.

    The snapshot part is the issue's own title, body, labels and state (``titleSha256``, ``bodySha256``, ``labels``,
    ``state``). ``updatedAt`` is left out, and so is everything about other issues, the census fetch time and the
    manifest. An unrelated census change therefore does not move this digest, while a change to the closure's own
    proof does (B8 H-3b).
    """
    snapshot = dict(plan.get("expectedSnapshot") or {})
    snapshot.pop("updatedAt", None)
    material = {
        "key": plan.get("key"), "issue": plan.get("issue"), "ruleId": plan.get("ruleId"),
        "state": plan.get("state"), "stateReason": plan.get("stateReason"), "duplicateOf": plan.get("duplicateOf"),
        "parent": plan.get("parent"), "canonical": plan.get("canonical"),
        "evidence": [[entry.get("type"), entry.get("ref"), entry.get("sha256")] for entry in plan.get("evidence") or []],
        "closureSha8": plan.get("closureSha8"), "preservedSha256": plan.get("preservedSha256"),
        "snapshot": snapshot,
    }
    return hashlib.sha256(json.dumps(material, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()


def closureAction(plan: Mapping[str, Any], receiptPath: str, manifestSha256: str, repo: str) -> dict[str, Any]:
    """The ``forge.close_issue`` params for one plan: compact identifiers and digests, the receipt path and both digests.

    ``manifestSha256`` is kept as the census-level reference the action was emitted from. The gate checks ``itemSha256``.
    """
    return {**compactPlan(plan), "receiptPath": receiptPath, "manifestSha256": manifestSha256, "repo": repo,
            "itemSha256": itemDigest(plan)}


def closureCommentsFor(plan: Mapping[str, Any]) -> list[str]:
    """Rebuild a plan's closing comments from its observed fields.

    The sensor keeps debt state small by dropping the comments and keeping the manifest's own digest as
    ``reconciliationSha256``. Rebuilt this way the comments are identical to the ones ``planClosures``
    writes from the full manifest, so the markers still match.
    """
    item = {
        "key": plan["key"],
        "issue": plan["issue"],
        "ruleId": plan["ruleId"],
        "proposedTransition": {"stateReason": plan["stateReason"], "duplicateOf": plan.get("duplicateOf")},
        "parent": plan.get("parent"),
        "canonical": plan.get("canonical"),
        "evidence": plan["evidence"],
        "original": plan["original"],
    }
    return buildClosureComments(item, {"manifestSha256": plan["reconciliationSha256"]})


def closureCommentFor(plan: Mapping[str, Any]) -> str:
    """The first comment of ``closureCommentsFor``: the one carrying the marker."""
    return closureCommentsFor(plan)[0]


def commentIdFromUrl(url: Any) -> int | None:
    """The numeric id in a GitHub comment URL (``...#issuecomment-123``), or None."""
    if not isinstance(url, str):
        return None
    match = COMMENT_ID.search(url)
    return int(match.group(1)) if match else None


def urlNamesThisIssue(url: str, issue: int | None, repo: str | None) -> bool:
    """True only for a whole GitHub comment URL (no trailing text, no newline) on this issue and repository."""
    match = COMMENT_URL.fullmatch(url) if isinstance(url, str) else None
    if match is None:
        return False
    owner, name, number = match.group(1), match.group(2), int(match.group(3))
    if issue is not None and number != issue:
        return False
    return repo is None or f"{owner}/{name}".lower() == str(repo).lower()


def closureProven(outcome: Mapping[str, Any], issue: int | None, repo: str | None) -> bool:
    """A closed outcome must carry exactly ONE proof of its closing comment, and nothing present may be invalid.

    The proofs are a ``commentUrl`` that is a whole GitHub comment URL on this issue and repository, a positive
    integer ``commentId``, or ``markerVerified: true``. A field that is present (even as ``""``, ``0`` or ``null``
    when it is not a valid value) must be valid: a present-but-invalid proof refuses the outcome, it is never ignored.
    ``null`` means the field is absent. ``repo`` is required, because a comment on another repository proves nothing.
    """
    if not isinstance(repo, str) or not repo.strip():
        raise ValueError("closureProven needs the repository the closing comment must belong to")
    proofs = 0
    if outcome.get("commentUrl") is not None:
        url = outcome["commentUrl"]
        if not (isinstance(url, str) and urlNamesThisIssue(url, issue, repo)):
            return False
        proofs += 1
    if outcome.get("commentId") is not None:
        commentId = outcome["commentId"]
        if not (isinstance(commentId, int) and not isinstance(commentId, bool) and commentId > 0):
            return False
        proofs += 1
    if outcome.get("markerVerified") is not None:
        marker = outcome["markerVerified"]
        if not isinstance(marker, bool):
            return False
        if marker:
            proofs += 1
    return proofs == 1


def resumeState(receiptsPath: Path | str) -> ResumeState:
    """Read a receipts file and report which (key, issue) pairs are already done. Never raises."""
    path = Path(receiptsPath)
    if not path.is_file():
        return ResumeState(frozenset(), 0)
    done = set()
    corrupt = 0
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            receipt = json.loads(line)
        except json.JSONDecodeError:
            corrupt += 1
            continue
        if not isinstance(receipt, dict):
            corrupt += 1
            continue
        if receipt.get("outcome") in DONE_OUTCOMES and isinstance(receipt.get("key"), str) and isinstance(receipt.get("issue"), int):
            done.add((receipt["key"], receipt["issue"]))
    return ResumeState(frozenset(done), corrupt)


def storeDonePairs(directory: Path | str) -> frozenset:
    """(key, issue) pairs that EVERY receipts file in ``directory`` records as done (B8 H-1). Never raises on bad lines."""
    done: set = set()
    path = Path(directory)
    if path.is_dir() and not path.is_symlink():
        for receiptFile in sorted(path.glob("*.jsonl")):
            if receiptFile.is_file() and not receiptFile.is_symlink():
                done |= resumeState(receiptFile).done
    return frozenset(done)


def appendReceipt(receiptsPath: Path | str, receipt: dict) -> None:
    """Append one JSON line and fsync. A torn last line from a crash is terminated first."""
    path = Path(receiptsPath)
    path.parent.mkdir(parents=True, exist_ok=True)
    prefix = ""
    if path.is_file() and path.stat().st_size > 0:
        with open(path, "rb") as handle:
            handle.seek(-1, os.SEEK_END)
            if handle.read(1) != b"\n":
                prefix = "\n"
    line = prefix + json.dumps(receipt, sort_keys=True, ensure_ascii=False) + "\n"
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(line)
        handle.flush()
        os.fsync(handle.fileno())


def userLockDir() -> Path:
    """The user-level lock directory. Two checkouts on one machine share it, so they cannot both close one issue."""
    return Path(tempfile.gettempdir()) / "gaia-steward-locks"


def repoIssueLockName(repo: str | None, issue: int) -> str:
    material = f"{str(repo or '').strip().lower()}\n{issue}"
    return hashlib.sha256(material.encode("utf-8")).hexdigest()[:40] + ".lock"


def pairLockName(key: str, issue: int) -> str:
    return hashlib.sha256(f"{key}\n{issue}".encode("utf-8")).hexdigest()[:40] + ".lock"


@contextmanager
def flockFile(path: Path) -> Iterator[None]:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(handle, fcntl.LOCK_UN)
        os.close(handle)


@contextmanager
def closureLock(receiptsPath: Path | str, key: str, issue: int, repo: str | None = None) -> Iterator[None]:
    """Exclusive locks for one closure, held across check, comment, close and receipt.

    Two locks, taken in this order: the (key, issue) lock beside the receipts store, then the (repo, issue) lock in
    the user-level lock directory. The second is what serializes two checkouts that share one repository on one
    machine. Across machines the closers rely on the marker check and the live re-read (see the contract, section 7).
    """
    storeLock = Path(receiptsPath).parent / ".locks" / pairLockName(key, issue)
    with flockFile(storeLock):
        with flockFile(userLockDir() / repoIssueLockName(repo, issue)):
            yield


def budgetLockName(repo: str | None) -> str:
    return hashlib.sha256(f"budget\n{str(repo or '').strip().lower()}".encode("utf-8")).hexdigest()[:40] + ".lock"


def budgetLock(repo: str | None):
    """The repository-keyed lock around the hourly budget check and its reservation (B8 M-3).

    It lives in the user-level lock directory, so two checkouts on one machine share it. Across machines the budget
    is per checkout; that residual is documented with the other cross-machine limits.
    """
    return flockFile(userLockDir() / budgetLockName(repo))


def repoIssueLock(repo: str | None, issue: int):
    """The user-level (repo, issue) lock on its own, for callers and tests that serialize across checkouts."""
    return flockFile(userLockDir() / repoIssueLockName(repo, issue))


def buildReceipt(
    plan: dict, runId: str, outcome: str, now: Any, commentUrl: str | None, failure: str | None,
    commentId: int | None = None, markerVerified: bool = False, closer: str | None = None,
    preservedParts: int | None = None, attribution: Mapping[str, str] | None = None,
    authorityRecord: Mapping[str, Any] | None = None, after: Mapping[str, Any] | None = None,
    pilotDecision: str | None = None,
) -> dict:
    assert outcome in OUTCOMES, outcome
    receipt = {
        "schemaVersion": RECEIPT_SCHEMA,
        "runId": runId,
        "key": plan["key"],
        "issue": plan["issue"],
        "ruleId": plan["ruleId"],
        "evidence": plan["evidence"],
        "parent": plan["parent"],
        "canonical": plan["canonical"],
        "reason": plan["reason"],
        "stateReason": plan["stateReason"],
        "duplicateOf": plan["duplicateOf"],
        "before": {"snapshot": plan["expectedSnapshot"]},
        "originalPayload": plan["original"],
        "preservedSha256": plan.get("preservedSha256"),
        "preservedParts": preservedParts,
        "closer": closer,
        "commentUrl": commentUrl,
        "commentId": commentId,
        "markerVerified": markerVerified,
        "closedAt": isoTime(now) if outcome == "closed" else None,
        "recordedAt": isoTime(now),
        "outcome": outcome,
        "failure": failure,
    }
    if attribution is not None:
        # Founder ruling #10: who is accountable, under which ratified authority, and the exact proof that was acted on.
        receipt["stewardOwner"] = attribution["stewardOwner"]
        receipt["worker"] = attribution["worker"]
        receipt["authority"] = dict(authorityRecord) if authorityRecord is not None else None
        receipt["closureProof"] = {
            "ruleId": plan["ruleId"], "closureSha8": plan.get("closureSha8"), "itemSha256": itemDigest(plan),
            "preservedSha256": plan.get("preservedSha256"),
            "evidenceRefs": [[entry.get("type"), entry.get("ref"), entry.get("sha256")] for entry in plan.get("evidence") or []],
            "commentUrl": commentUrl, "commentId": commentId, "markerVerified": markerVerified,
        }
    if after is not None:
        receipt["after"] = dict(after)
    if pilotDecision is not None:
        receipt["pilotDecision"] = pilotDecision
    return receipt


def afterState(forge: Any, issue: int) -> dict[str, Any]:
    """The live issue right after our close, re-read for the receipt. A failed re-read is recorded, never fatal:
    the issue is already closed and the receipt must still be written."""
    try:
        live = forge.getIssue(issue)
        return {"state": live.get("state"), "stateReason": live.get("stateReason"), "updatedAt": live.get("updatedAt"),
                "verified": live.get("state") == "closed"}
    except Exception as exc:  # noqa: BLE001 - the receipt records the failure; it never undoes the closure
        # The state was not observed, so it is unknown (null), never asserted as closed.
        return {"state": None, "stateReason": None, "updatedAt": None, "verified": False,
                "note": f"post-close re-read failed: {type(exc).__name__}"}


def observedAfter(live: Mapping[str, Any]) -> dict[str, Any]:
    """The after state of an issue we found already closed: exactly what the live read returned."""
    return {"state": live.get("state"), "stateReason": live.get("stateReason"), "updatedAt": live.get("updatedAt"),
            "verified": live.get("state") == "closed", "source": "live-read"}


def receiptProblem(entry: Mapping[str, Any], params: Mapping[str, Any]) -> str | None:
    """Why a terminal (closed or already-closed) receipt does not prove its closure, or None when it does.

    Founder ruling #10: a closure is trusted only with its attribution, the ratified authority, the exact proof that
    matches the action, the issue's state before, and the state observed after. An unobserved after state is
    ``null`` and ``verified: false``; a claimed ``closed`` must be a verified live observation.
    """
    problem = attributionProblem(entry)
    if problem is not None:
        return problem
    authority = entry.get("authority")
    if not isinstance(authority, Mapping) or authority.get("decision") != "steward-issue-closure-authority" \
            or authority.get("resolution") != "approved":
        return "the receipt does not name the approved closure authority record"
    proof = entry.get("closureProof")
    if not isinstance(proof, Mapping):
        return "the receipt carries no closureProof"
    for field in ("ruleId", "closureSha8", "itemSha256", "preservedSha256"):
        if proof.get(field) is None or proof.get(field) != params.get(field):
            return f"the receipt closureProof {field} does not match the action"
    before = entry.get("before")
    snapshot = before.get("snapshot") if isinstance(before, Mapping) else None
    if not isinstance(snapshot, Mapping) or snapshot.get("state") != "open":
        return "the receipt records no open before state"
    after = entry.get("after")
    if not isinstance(after, Mapping) or "state" not in after or not isinstance(after.get("verified"), bool):
        return "the receipt records no after state"
    if after["verified"] is True and after["state"] != "closed":
        return "the receipt's verified after state is not closed"
    if after["verified"] is False and after["state"] is not None:
        return "the receipt's unverified after state must be null, not an asserted state"
    if entry.get("pilotDecision") is not None:
        pilot = entry.get("pilotDecision")
        if not isinstance(pilot, str) or re.fullmatch(r"[a-z0-9][a-z0-9._-]*", pilot) is None:
            return "the receipt pilotDecision is invalid"
    return None


def diffFields(plan: dict, live: dict, ownMarker: bool = False) -> list[str]:
    """Fields of the live issue that moved since the manifest snapshot.

    ``updatedAt`` is ignored only when our own marker comment for this plan explains it. Every
    other drift, title, body, labels or state included, stops the closure.
    """
    snapshot = plan["expectedSnapshot"]
    found = []
    if live.get("updatedAt") != snapshot.get("updatedAt") and not ownMarker:
        found.append("updatedAt")
    if bodySha256(live.get("body")) != snapshot.get("bodySha256"):
        found.append("bodySha256")
    if sorted(live.get("labels") or []) != sorted(snapshot.get("labels") or []):
        found.append("labels")
    liveTitle = live.get("title") if isinstance(live.get("title"), str) else ""
    if "titleSha256" in snapshot:
        titleMoved = hashlib.sha256(liveTitle.encode("utf-8")).hexdigest() != snapshot["titleSha256"]
    else:
        titleMoved = live.get("title") != snapshot.get("title")
    if titleMoved:
        found.append("title")
    return found


def commentContent(body: str) -> str:
    """Only the census-wide audit stamp may change on a same-decision replay.

    The closure digest binds the item and preserved payload; unrelated census
    churn changes the manifest stamp but must not force a duplicate comment.
    Every other character, including every payload part, is compared exactly.
    """
    return re.sub(r"(reconciliation manifest `)[0-9a-f]{8}(`)", r"\1<same-decision>\2", body, count=1)


def isExpectedClosureComment(comment: dict, expected: list[str], closer: str) -> bool:
    """Whether a closer-authored row exactly matches one of this decision's payload comments.

    The login alone is not ownership proof: the same account may be used by a human in
    another browser. Only exact, verified closure payloads may be excluded from history
    comparisons or treated as expected comments after the marker.
    """
    return comment.get("author") == closer and any(
        commentContent(comment["body"]) == commentContent(body) for body in expected
    )


def _historyDigest(comments: list[dict], expected: list[str], closer: str) -> str:
    """Digest the ordered complete non-payload comment history in stable forge fields."""
    rows = [{name: comment.get(name) for name in ("body", "author", "url", "createdAt", "updatedAt")}
            for comment in comments if not isExpectedClosureComment(comment, expected, closer)]
    encoded = json.dumps(rows, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _historyBaselinePath(receiptsPath: Path | str, repo: str | None, key: str, issue: int, sha8: str) -> Path:
    identity = json.dumps([str(repo or "").strip().lower(), key, issue, sha8], separators=(",", ":"))
    name = hashlib.sha256(identity.encode("utf-8")).hexdigest() + ".history.json"
    return Path(receiptsPath).parent / ".history" / name


def _readOrCreateHistoryBaseline(path: Path, digest: str | None) -> str:
    """Read an immutable baseline, or atomically create it before the first marker post.

    A missing baseline is never reconstructed once a marker exists. Symlinks, malformed
    contents and digest disagreement are errors so callers can fail closed.
    """
    directory = path.parent
    if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
        raise OSError("history baseline store is not a confined directory")
    directory.mkdir(parents=True, exist_ok=True)
    if directory.is_symlink():
        raise OSError("history baseline store is a symlink")
    if path.is_symlink():
        raise OSError("history baseline is a symlink")
    if path.exists():
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise OSError("history baseline is unreadable or corrupt") from exc
        if not isinstance(record, dict) or record.get("schemaVersion") != "steward-issue-history-v1" \
                or not isinstance(record.get("sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", record["sha256"]):
            raise OSError("history baseline is corrupt")
        if digest is not None and record["sha256"] != digest:
            raise OSError("comment history differs from the immutable baseline")
        return record["sha256"]
    if digest is None:
        raise OSError("existing marker has no trusted history baseline")
    payload = json.dumps({"schemaVersion": "steward-issue-history-v1", "sha256": digest},
                         sort_keys=True, separators=(",", ":")) + "\n"
    fd, temporary = tempfile.mkstemp(prefix=".history-", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        # The caller holds the pair lock for the shared receipts store. Rename is
        # atomic on the same filesystem; a crash exposes either no baseline or the
        # complete, fsynced immutable record.
        if path.exists():
            return _readOrCreateHistoryBaseline(path, digest)
        os.rename(temporary, path)
        dirFd = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(dirFd)
        finally:
            os.close(dirFd)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
    return digest


def findOwnMarker(comments: list[dict], key: str, sha8: str, closer: str | None) -> dict | None:
    """Our closing comment: the full marker for this key and manifest, authored by the closer identity.

    A foreign comment, another manifest's marker, or any comment when the closer is unknown is not proof.
    """
    if not closer:
        return None
    needle = markerLine(key, sha8)
    for comment in comments:
        if not isinstance(comment, dict) or not isinstance(comment.get("body"), str):
            continue
        if needle in comment["body"] and comment.get("author") == closer:
            return comment
    return None


def findPart(comments: list[dict], key: str, sha8: str, index: int, total: int, closer: str | None) -> dict | None:
    if not closer:
        return None
    needle = partMarkerLine(key, sha8, index, total)
    for comment in comments:
        if isinstance(comment, dict) and isinstance(comment.get("body"), str) and needle in comment["body"] \
                and comment.get("author") == closer:
            return comment
    return None


def findMarker(comments: list[dict], key: str) -> dict | None:
    """Any closing-comment marker for ``key``. Not proof by itself; kept for diagnostics only."""
    prefix = f"{MARKER_PREFIX}{key}:"
    for comment in comments:
        if isinstance(comment, dict) and isinstance(comment.get("body"), str) and prefix in comment["body"]:
            return comment
    return None


def identityProblem(live: Mapping[str, Any], issue: int) -> str | None:
    """Why the live issue is not the one the plan names, or None."""
    if live.get("locked") is True:
        return "issue is locked"
    if live.get("pullRequest") or live.get("isPullRequest") or live.get("pull_request"):
        return "row is a pull request"
    number = live.get("number")
    if number is not None and number != issue:
        return f"live number {number} is not {issue}"
    return None


def closerIdentity(forge: Any) -> str | None:
    """The login our comments are written as. None when it cannot be determined (then no marker is proof)."""
    try:
        value = forge.whoami()
    except Exception:  # noqa: BLE001 - an unknown closer is a fact, not an error to propagate
        return None
    return value if isinstance(value, str) and value.strip() else None


def _executeProvenClosure(plan: dict, forge: IssueForge, receiptsPath: Path | str, now: Any, runId: str = "",
                          repo: str | None = None, reserve: Any = None, beforeClose: Any = None,
                          closedClock: Any = None, attribution: Mapping[str, str] | None = None,
                          authorityRecord: Mapping[str, Any] | None = None,
                          pilotDecision: str | None = None, onReceipt: Any = None, beforeComment: Any = None) -> dict:
    """Close one planned issue after a live re-read, under a per-pair lock. Returns the receipt it appended.

    A pair that ANY receipts file in the store records as done is returned as ``resumed-done`` with no forge call and
    no new receipt (B8 H-1): the own-marker ``updatedAt`` tolerance is never reached for a done pair. Ownership of the
    closing comment is decided by its author, not by its text alone.

    ``reserve``, when given, is called once the pair is known not to be done and before any forge write. It takes the
    budget reservation (B8 M-3) and may raise ``ActionRefused``, which propagates with nothing written.

    ``beforeComment``, when given, is called immediately before the closing comments are posted (and ``beforeClose``
    immediately before the close). Either may raise; the item then ends ``failed`` and that write is never sent.
    """
    if plan.get("authority") != "A" or plan.get("ruleId") not in KNOWN_RULE_IDS:
        raise ValueError("closure plans must carry authority A and a registered rule")
    issue = plan["issue"]
    key = plan["key"]
    comments = list(plan.get("comments") or [plan["comment"]])
    sha8 = plan["closureSha8"]
    total = len(comments)
    preservedParts = total
    afterBox: list[dict[str, Any] | None] = [None]

    def finish(outcome: str, commentUrl: str | None = None, failure: str | None = None,
               commentId: int | None = None, markerVerified: bool = False, closer: str | None = None) -> dict:
        recordedAt = closedClock() if closedClock is not None and outcome == "closed" else now
        receipt = buildReceipt(plan, runId, outcome, recordedAt, commentUrl, failure, commentId=commentId,
                               markerVerified=markerVerified, closer=closer, preservedParts=preservedParts,
                               attribution=attribution, authorityRecord=authorityRecord,
                               after=afterBox[0] if outcome in DONE_OUTCOMES else None,
                               pilotDecision=pilotDecision)
        appendReceipt(receiptsPath, receipt)
        if onReceipt is not None:
            onReceipt(receipt)
        return receipt

    with closureLock(receiptsPath, key, issue, repo):
        if resumeState(receiptsPath).isDone(key, issue) or (key, issue) in storeDonePairs(Path(receiptsPath).parent):
            return {"key": key, "issue": issue, "outcome": "resumed-done"}
        if reserve is not None:
            reserve()
        try:
            live = forge.getIssue(issue)
        except ForgeIdentityError as exc:
            return finish("blocked-identity", failure=f"get-issue: {exc}")
        except ForgeBlockedError as exc:
            return finish("blocked", failure=f"get-issue: {exc}")
        except Exception as exc:  # item-local: continue with the batch
            return finish("failed", failure=f"get-issue: {exc}")

        problem = identityProblem(live, issue)
        if problem is not None:
            return finish("blocked-identity", failure=problem)
        if live.get("state") == "closed":
            afterBox[0] = observedAfter(live)
            return finish("already-closed")

        try:
            closer = closerIdentity(forge)
            listed = forge.listComments(issue)
        except ForgeBlockedError as exc:
            return finish("blocked", failure=f"list-comments: {exc}")
        except Exception as exc:  # item-local
            return finish("failed", failure=f"list-comments: {exc}")
        # A row we cannot read may be a maintainer's objection; the history is not provable, so nothing is written.
        if any(not isinstance(comment, dict) or not isinstance(comment.get("body"), str)
               or not isinstance(comment.get("author"), str) for comment in listed):
            return finish("blocked-identity", failure="unreadable comment row; comment history is not provable",
                          closer=closer)

        # A matching marker belongs to this closure decision even when the token's
        # identity changed or cannot be read. Never post a second closing comment.
        markerNeedle = markerLine(key, sha8)
        markerPositions = [index for index, comment in enumerate(listed)
                           if isinstance(comment, dict) and isinstance(comment.get("body"), str)
                           and markerNeedle in comment["body"]]
        if markerPositions and (not closer or any(
                listed[index].get("author") != closer for index in markerPositions)):
            return finish("blocked-identity", failure="existing closure marker has an unknown or different author",
                          closer=closer)
        if not closer:
            return finish("blocked-identity", failure="closer identity unavailable; refusing comment write")
        ownMarker = findOwnMarker(listed, key, sha8, closer)
        # Bracket the complete initial history read before it can become a trusted
        # immutable baseline. A comment arriving during pagination may advance
        # updatedAt after the first issue read; accepting that history would absorb
        # the objection and authorize a marker write against a stale snapshot.
        try:
            historyLive = forge.getIssue(issue)
        except ForgeIdentityError as exc:
            return finish("blocked-identity", failure=f"get-issue-after-history: {exc}", closer=closer)
        except ForgeBlockedError as exc:
            return finish("blocked", failure=f"get-issue-after-history: {exc}", closer=closer)
        except Exception as exc:  # item-local
            return finish("failed", failure=f"get-issue-after-history: {exc}", closer=closer)
        problem = identityProblem(historyLive, issue)
        if problem is not None:
            return finish("blocked-identity", failure=problem, closer=closer)
        if historyLive.get("updatedAt") != live.get("updatedAt"):
            return finish("stale-skip", failure="updatedAt-during-initial-history", closer=closer)
        differences = diffFields(plan, historyLive, ownMarker=ownMarker is not None)
        if historyLive.get("state") != "open":
            differences.insert(0, "state")
        if differences:
            return finish("stale-skip", failure=",".join(differences), closer=closer)
        # Check any already-present payload pieces before generic history drift. A
        # damaged multipart resume is a preservation failure, not merely stale history.
        for index, expected in enumerate(comments, 1):
            needle = markerNeedle if index == 1 else partMarkerLine(key, sha8, index - 1, total - 1)
            present = [row for row in listed if needle in row["body"]]
            if any(row["author"] != closer or commentContent(row["body"]) != commentContent(expected)
                   for row in present):
                return finish("failed", failure=f"preserved comment part {index} not verified", closer=closer)
        baselinePath = _historyBaselinePath(receiptsPath, repo, key, issue, sha8)
        try:
            baseline = _readOrCreateHistoryBaseline(
                baselinePath, None if markerPositions else _historyDigest(listed, comments, closer))
        except OSError as exc:
            return finish("blocked-identity", failure=f"comment history baseline unavailable: {exc}", closer=closer)
        # Preserve the specific objection-after-marker outcome. An objection before
        # the marker is instead detected by the immutable baseline comparison below.
        laterUnverifiedComment = bool(markerPositions) and any(
            not isExpectedClosureComment(comment, comments, closer)
            for comment in listed[markerPositions[0] + 1:])
        if laterUnverifiedComment:
            return finish("stale-skip", failure="comment-after-closure-marker", closer=closer)
        if _historyDigest(listed, comments, closer) != baseline:
            return finish("stale-skip", failure="comment-history-changed", closer=closer)
        differences = diffFields(plan, historyLive, ownMarker=ownMarker is not None)
        if laterUnverifiedComment:
            differences.append("comment-after-closure-marker")
        if historyLive.get("state") != "open":
            differences.insert(0, "state")
        if differences:
            return finish("stale-skip", failure=",".join(differences), closer=closer)

        # Proof before close: our comment is identified by its marker and author on re-read, or we post it.
        commentUrl = None
        commentId = None
        markerVerified = False
        try:
            if beforeComment is not None:
                beforeComment()
            if ownMarker is not None:
                commentUrl = ownMarker.get("url")
                commentId = commentIdFromUrl(commentUrl)
                markerVerified = True
            else:
                commentUrl = forge.addComment(issue, comments[0])
                commentId = commentIdFromUrl(commentUrl)
                if commentUrl is None:
                    markerVerified = findOwnMarker(forge.listComments(issue), key, sha8, closer) is not None
                    if not markerVerified:
                        return finish("failed", failure="write: closing comment posted but not verifiable; issue left open",
                                      closer=closer)
            for index in range(2, total + 1):
                if findPart(listed, key, sha8, index - 1, total - 1, closer) is None:
                    forge.addComment(issue, comments[index - 1])
            # Posting can take several requests. Re-read issue AND full history
            # after the last part, immediately before closing. A POST URL alone
            # cannot prove that all preserved candidate information survived.
            finalLive = forge.getIssue(issue)
            problem = identityProblem(finalLive, issue)
            if problem is not None:
                return finish("blocked-identity", failure=problem, closer=closer)
            finalComments = forge.listComments(issue)
            if any(not isinstance(row, dict) or not isinstance(row.get("body"), str)
                   or not isinstance(row.get("author"), str) for row in finalComments):
                return finish("blocked-identity", failure="unreadable comment history before close", closer=closer)
            positions = [i for i, row in enumerate(finalComments) if markerNeedle in row["body"]]
            if any(finalComments[i]["author"] != closer for i in positions):
                return finish("blocked-identity", failure="foreign closure marker before close", closer=closer)
            if not positions:
                return finish("failed", failure="preserved comment part 1 not verified", closer=closer)
            for index, expected in enumerate(comments, 1):
                needle = markerNeedle if index == 1 else partMarkerLine(key, sha8, index - 1, total - 1)
                parts = [row for row in finalComments if needle in row["body"]]
                if not parts or any(row["author"] != closer or commentContent(row["body"]) != commentContent(expected)
                                    for row in parts):
                    return finish("failed", failure=f"preserved comment part {index} not verified", closer=closer)
            if any(not isExpectedClosureComment(row, comments, closer)
                   for row in finalComments[positions[0] + 1:]):
                return finish("stale-skip", failure="comment-after-closure-marker", closer=closer)
            # Compare only after validating payload parts so a tampered multipart
            # resume retains the specific preservation-failure contract.
            if _historyDigest(finalComments, comments, closer) != baseline:
                return finish("stale-skip", failure="comment-history-changed", closer=closer)
            markerVerified = True  # The final complete history proved every own payload part.
            # Detect edits or comments that landed during the paginated history read.
            afterHistory = forge.getIssue(issue)
            if afterHistory.get("updatedAt") != finalLive.get("updatedAt"):
                return finish("stale-skip", failure="updatedAt-during-final-history", closer=closer)
            finalLive = afterHistory
            problem = identityProblem(finalLive, issue)
            if problem is not None:
                return finish("blocked-identity", failure=problem, closer=closer)
            differences = diffFields(plan, finalLive, ownMarker=True)
            if finalLive.get("state") != "open":
                differences.append("state")
            if differences:
                return finish("stale-skip", failure=",".join(differences), closer=closer)
            if beforeClose is not None:
                beforeClose()
            forge.closeIssue(issue, plan["stateReason"], plan["duplicateOf"])
            afterBox[0] = afterState(forge, issue)
        except ForgeIdentityError as exc:
            return finish("blocked-identity", commentUrl, f"write: {exc}", commentId, markerVerified, closer)
        except ForgeBlockedError as exc:
            return finish("blocked", commentUrl, f"write: {exc}", commentId, markerVerified, closer)
        except Exception as exc:  # item-local
            return finish("failed", commentUrl, f"write: {exc}", commentId, markerVerified, closer)
        return finish("closed", commentUrl, None, commentId, markerVerified, closer)


def _executeProvenClosures(plans: list[dict], forge: IssueForge, receiptsPath: Path | str, now: Any, runId: str = "",
                           repo: str | None = None, attribution: Mapping[str, str] | None = None) -> list[dict]:
    """Run plans in order. Done pairs in the receipts file are skipped without any forge call.

    Stops after the first ``blocked`` receipt: auth or rate failures stop the batch. A ``blocked-identity``
    receipt is item-local and the batch continues.
    """
    state = resumeState(receiptsPath)
    results: list[dict] = []
    for plan in plans:
        if state.isDone(plan["key"], plan["issue"]):
            results.append({"key": plan["key"], "issue": plan["issue"], "outcome": "resumed-done"})
            continue
        receipt = _executeProvenClosure(plan, forge, receiptsPath, now, runId, repo, attribution=attribution)
        results.append(receipt)
        if receipt["outcome"] == "blocked":
            break
    return results


def executeClosure(plan: dict, forge: IssueForge, receiptsPath: Path | str, now: Any, runId: str = "",
                   repo: str | None = None, *, root: Path | None = None,
                   attribution: Mapping[str, str] | None = None,
                   pilotDecision: str | None = None, resumeAttempt: int | None = None) -> dict:
    """Public executor: re-derive authority and proof even for direct library calls.

    No checkout means no authority. A supplied plan or clock cannot bypass the
    policy, decided record, census freshness, receipt confinement or budgets.

    Founder ruling #10: the closure also needs an attributable Steward owner and worker (``attribution`` or the
    ``GAIA_STEWARD_OWNER`` and ``GAIA_STEWARD_WORKER`` environment). Without both, nothing is written. Every receipt
    then names them, the ratified authority record, the exact proof, and the issue's state before and after.

    A bounded pilot (``pilotDecision`` or ``GAIA_STEWARD_ISSUE_HYGIENE_PILOT``) additionally admits only the exact pairs of
    its spec, refuses a closure whose downstream workflow could make an unauthorized secondary write, and mirrors every
    reservation and receipt into the budget shared by all checkouts of the repository.

    ``resumeAttempt`` (pilot only) re-enters that unresolved ledger attempt instead of reserving a new one: the recovery of
    an attempt that posted its own closing marker and then stopped before the close (a transient read or ledger failure
    after the marker, or a crash). Only the checkout that reserved it may resume it, every gate and live check runs again,
    the existing marker is reused (never a second one; missing payload parts and the close are written), a marker from
    any other closure decision refuses, and so does an issue closed or reopened since the reservation.
    """
    from gaia_cli.steward.clock import utcNow
    from .authority import authorityReceipt
    from .executor import (
        AlreadyRecorded,
        enforcePilotReceiptPath,
        gateClosure,
        loadEffectiveHygienePolicy,
        pilotLedger,
        pilotLiveProblem,
        receiptFor,
        recordPilotReceipt,
        pilotRecordPath,
        reserveClosure,
        resolvePilotDecision,
        readStateEvents,
        resumeHistoryProblem,
        resumePilotReservation,
        sameRepo,
        stateEventsBaseline,
    )

    if root is None or not repo:
        raise ActionRefused("a checkout and target repository are required", code="authority")
    root = root.resolve()
    try:
        relative = Path(receiptsPath).absolute().relative_to(root).as_posix()
    except ValueError:
        raise ActionRefused("receipt path is outside the checkout", code="receipt-path") from None
    receipt = receiptFor(root, relative)
    instant = utcNow()
    action = closureAction(plan, relative, "", repo)
    resolvedPilot = resolvePilotDecision(pilotDecision)
    if resumeAttempt is not None and (resolvedPilot is None or not isinstance(resumeAttempt, int) or isinstance(resumeAttempt, bool)):
        raise ActionRefused("only a pilot attempt can be resumed", code="pilot-unauthorized")
    enforcePilotReceiptPath(root, receipt, resolvedPilot)
    try:
        proven = gateClosure(root, action, receipt, runId, instant, repo, pilotDecision=resolvedPilot,
                             resumeAttempt=resumeAttempt)
    except AlreadyRecorded:
        return {"key": plan["key"], "issue": plan["issue"], "outcome": "resumed-done"}
    named = resolveAttribution(attribution)
    authorityRecord = authorityReceipt(root)
    baseline: list[dict[str, Any] | None] = [None]
    if resolvedPilot is not None:
        # The trusted boundary binds the forge actually used, then reads GitHub before any reservation or write: a refusal
        # here spends nothing. The same checks run again immediately before the close.
        live = pilotLiveProblem({**proven, "resumeOwnMarker": resumeAttempt is not None}, forge, resolvedPilot)
        if live is not None:
            raise ActionRefused(live, code="pilot-live")
        if resumeAttempt is not None:
            # A reopened issue is never re-closed: a close or reopen since the reservation (or an unreadable history) refuses.
            reopened = resumeHistoryProblem(root, resolvedPilot, proven["key"], proven["issue"], resumeAttempt, forge)
            if reopened is not None:
                raise ActionRefused(reopened, code="pilot-ambiguous")
        else:
            # The close/reopen history as it stands now, recorded on the reservation: recovery later compares the history
            # with it by position (GitHub's own order), never by a host clock. Unreadable refuses before any slot is taken.
            baseline[0] = stateEventsBaseline(readStateEvents(forge, proven["issue"]))
    else:
        target = getattr(forge, "repo", None)
        if target is not None and not sameRepo(target, repo):
            raise ActionRefused(f"the forge targets {target!r}, not {repo}", code="repo-mismatch")

    def stillAuthorized() -> HygienePolicy:
        from .authority import closureAuthorityApproved
        try:
            policy = loadEffectiveHygienePolicy(root, resolvedPilot)
        except ActionRefused as exc:
            if exc.code == "pilot-unauthorized":
                raise
            raise ActionRefused(f"closure authority withdrawn: {exc}", code=exc.code) from exc
        if not closureAuthorityApproved(root) or not policy.writesEnabled or not policy.ruleEnabled(proven["ruleId"]):
            raise ActionRefused("closure authority withdrawn", code="authority")
        return policy

    attempt: list[int | None] = [None]

    def reserve() -> None:
        if resumeAttempt is not None:
            attempt[0] = resumePilotReservation(root, receipt, stillAuthorized(), utcNow(), proven["key"], proven["issue"],
                                                runId, repo, pilotDecision=resolvedPilot, attempt=resumeAttempt,
                                                closureSha8=proven["closureSha8"])
            attemptStillLive()
            return
        attempt[0] = reserveClosure(root, receipt, stillAuthorized(), utcNow(), proven["key"],
                                    proven["issue"], runId, repo, pilotDecision=resolvedPilot,
                                    closureSha8=proven.get("closureSha8") if resolvedPilot is not None else None,
                                    stateEventsBaseline=baseline[0],
                                    stateReason=proven.get("stateReason") if resolvedPilot is not None else None)

    def attemptStillLive() -> None:
        # R4: a recovery on another host may have abandoned or superseded this run's attempt while it was in flight. Read
        # the shared ledger again immediately before each GitHub write; anything but our own live attempt writes nothing.
        # The approval record's bytes (just proven equal to main) must also still be the ones the attempt was reserved under.
        if not isinstance(attempt[0], int):
            raise ActionRefused("this pilot run holds no ledger attempt; nothing is written", code="pilot-attempt-superseded")
        try:
            current = hashlib.sha256((root / pilotRecordPath(resolvedPilot)).read_bytes()).hexdigest()
        except OSError as exc:
            raise ActionRefused(f"decision record {resolvedPilot!r} unreadable: {type(exc).__name__}",
                                code="pilot-unauthorized") from exc
        pilotLedger(root, resolvedPilot).requireCurrentAttempt(proven["key"], proven["issue"], attempt[0],
                                                              recordSha256=current)

    def beforeComment() -> None:
        # R6 before the FIRST GitHub write: a revocation merged to main between the reservation and the marker stops the
        # item here, with nothing posted. Same authorization re-check as the close, then our own ledger attempt (R4).
        stillAuthorized()
        attemptStillLive()

    def beforeClose() -> None:
        stillAuthorized()
        if resolvedPilot is not None:
            attemptStillLive()
            # Immediately before the write, after our own marker comment exists: the marker is OUR marker, so it is not a
            # replay; everything else (forge, labels, umbrella state, forbidden labels) is read again.
            again = pilotLiveProblem({**proven, "resumeOwnMarker": True}, forge, resolvedPilot)
            if again is not None:
                raise ActionRefused(again, code="pilot-live")
            if resumeAttempt is not None:
                reopened = resumeHistoryProblem(root, resolvedPilot, proven["key"], proven["issue"], resumeAttempt, forge)
                if reopened is not None:
                    raise ActionRefused(reopened, code="pilot-ambiguous")

    def mirror(rec: dict) -> None:
        try:
            recordPilotReceipt(root, resolvedPilot, repo, rec)
        except ActionRefused as exc:
            # The closure already happened and its local receipt exists. Say so loudly; --pilot-recover adopts it.
            print(f"PILOT LEDGER WRITE FAILED after a recorded closure of #{rec.get('issue')}: {exc}. "
                  "Run steward_issue_close.py --pilot-recover before anything else.", file=sys.stderr)

    return _executeProvenClosure(
        proven, forge, receipt, instant, runId, repo,
        reserve=reserve,
        beforeClose=beforeClose,
        closedClock=utcNow, attribution=named, authorityRecord=authorityRecord,
        pilotDecision=resolvedPilot,
        onReceipt=mirror if resolvedPilot is not None else None,
        beforeComment=beforeComment if resolvedPilot is not None else None,
    )


def executeClosures(plans: list[dict], forge: IssueForge, receiptsPath: Path | str, now: Any, runId: str = "",
                    repo: str | None = None, *, root: Path | None = None,
                    attribution: Mapping[str, str] | None = None,
                    pilotDecision: str | None = None) -> list[dict]:
    """Batch facade; each item goes through the same public policy/proof gate. A pilot stops at the first non-closure."""
    from .executor import resolvePilotDecision

    if root is None:
        raise ActionRefused("a checkout is required", code="authority")
    resolvedPilot = resolvePilotDecision(pilotDecision)
    results = []
    for plan in plans:
        receipt = executeClosure(plan, forge, receiptsPath, now, runId, repo, root=root, attribution=attribution,
                                 pilotDecision=resolvedPilot)
        results.append(receipt)
        if resolvedPilot is not None:
            if receipt["outcome"] != "closed":
                break
        elif receipt["outcome"] == "blocked":
            break
    return results


__all__ = [
    "ATTRIBUTION_RE",
    "ActionRefused",
    "OWNER_ENV",
    "WORKER_ENV",
    "afterState",
    "attributionProblem",
    "observedAfter",
    "receiptProblem",
    "resolveAttribution",
    "COMMENT_LIMIT",
    "DONE_OUTCOMES",
    "ForgeBlockedError",
    "ForgeIdentityError",
    "ForgeItemError",
    "IssueForge",
    "PART_SIZE",
    "RECEIPT_SCHEMA",
    "ResumeState",
    "appendReceipt",
    "buildClosureComment",
    "buildClosureComments",
    "closureCommentFor",
    "closureCommentsFor",
    "closureLock",
    "repoIssueLock",
    "repoIssueLockName",
    "userLockDir",
    "closureSha8",
    "closureAction",
    "closureProven",
    "itemDigest",
    "budgetLock",
    "storeDonePairs",
    "commentIdFromUrl",
    "executeClosure",
    "executeClosures",
    "identityProblem",
    "planClosures",
    "preservedSha256Of",
    "resumeState",
]
