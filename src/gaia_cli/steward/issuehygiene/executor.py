"""The one closure gate for issue hygiene (contract sections 3.5 and 7, lanes B7 and B8).

Every write that closes a GitHub issue passes through ``gateClosure`` and then ``reserveClosure``.
``scripts/steward_issue_close.py`` calls both for a single ``forge.close_issue`` action.
``scripts/steward_issue_reconcile.py --apply-closures`` calls both for each proven plan of a manifest.
Nothing else may build a forge for a closure.

``gateClosure`` re-derives the closure from the checkout, so a stored action is only a claim:

* the policy must set ``issueHygiene.writesEnabled``, the rule must be enabled, and A5 needs its ``a5Disabled`` list;
* the pair must not be recorded as done in ANY receipts file or in the outcome store (B8 H-1);
* this run may not exceed ``maxClosuresPerRun``, and no UTC hour may exceed the policy cap or the hard cap of 25 closures
  in any 60 minutes, counting every run's receipts and every open reservation (``hourlyBudget``);
* the receipts store is fixed (``.gaia/steward/issue-hygiene/receipts``) and reached through no symlink;
* the census must be complete, fresh, and for the repository the action and the caller name (``repo``);
* the closure's own evidence must be unchanged: ``itemSha256`` is the digest of this issue's proof (B8 H-3b), so
  unrelated census churn never refuses it;
* the closure's digests (``closureSha8`` and ``preservedSha256``) must match the re-derived plan.

``reserveClosure`` takes the budget slot under the repository's budget lock and records it as a ``reserved`` line before
the forge is called (B8 M-3). A reservation resolves when a terminal line for the same pair is appended to the same file.

Actions and debt plans carry digests and identifiers only (``compactPlan``). The full preserved payload and its
closing comments are rebuilt from the census at execution time, so they are never stored in the ledger.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping

from gaia_cli.steward.issuehygiene.census import loadCensus
from gaia_cli.steward.issuehygiene.closure import (
    RECEIPT_SCHEMA,
    ActionRefused,
    appendReceipt,
    budgetLock,
    compactPlan,
    isoTime,
    itemDigest,
    planClosures,
)
from gaia_cli.steward.issuehygiene.hygienepolicy import HygienePolicy
from gaia_cli.steward.issuehygiene.outcomes import OutcomeStoreError, donePairs
from gaia_cli.steward.issuehygiene.reconcile import RULE_A5, reconcile, workflowProbesFor
from gaia_cli.steward.issuehygiene.registryindex import buildRegistryIndex
from gaia_cli.steward.issuehygiene.sensor import CENSUS_INPUT

RECEIPTDIR = Path(".gaia/steward/issue-hygiene/receipts")
HARD_HOURLY_CAP = 25
PLAN_CEILING = 1_000_000
RESERVED = "reserved"
PILOT_DECISION_ENV = "GAIA_STEWARD_ISSUE_HYGIENE_PILOT"
PILOT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
# A bounded pilot is authorized by TWO things that must agree: this reviewed spec (the exact pairs, rules, repository,
# receipts file and cap, merged by a founder-gated PR) and a founder decision record of the same id that is decided and
# approved. Neither alone closes anything; neither enables ``issueHygiene.writesEnabled``. The spec is an exact allowlist
# of (key, issue) pairs: a cap or an operator-supplied action list can never widen it.
PILOT_SPECS: dict[str, dict[str, Any]] = {
    "steward-issue-hygiene-pilot-b-2026-11-23": {
        "rules": ("A1-child-curated",),
        "repo": "gaia-research/gaia-skill-tree",
        "pairs": (
            ("upstream-candidate:garrytan/gbrain:ask-user", 1926),
            ("upstream-candidate:garrytan/gbrain:brain-ingest-gate", 1929),
            ("upstream-candidate:garrytan/gbrain:brain-link-discipline", 1930),
        ),
        "maxClosures": 3,
        "receiptPath": ".gaia/steward/issue-hygiene/receipts/pilot-b-2026-11-23.jsonl",
        # Closing an upstream:child can re-fire upstream-approve.yml (upstream-close-children.yml Case 1) when its umbrella
        # is open and approved. That secondary write is not part of this pilot's authority: such a closure is refused.
        "refuseOpenApprovedUmbrella": True,
    },
    "steward-issue-hygiene-pilot-c-2026-12-14": {
        "rules": ("A1-child-curated",),
        "repo": "gaia-research/gaia-skill-tree",
        "pairs": (
            ("upstream-candidate:garrytan/gbrain:brain-pdf", 1931),
            ("upstream-candidate:garrytan/gbrain:brain-taxonomist", 1932),
            ("upstream-candidate:garrytan/gbrain:briefing", 1933),
            ("upstream-candidate:garrytan/gbrain:chat-connectors", 1935),
            ("upstream-candidate:garrytan/gbrain:citation-fixer", 1936),
            ("upstream-candidate:garrytan/gbrain:cold-start", 1938),
            ("upstream-candidate:garrytan/gbrain:company-brainify", 1939),
            ("upstream-candidate:garrytan/gbrain:correction-pipeline", 1942),
            ("upstream-candidate:garrytan/gbrain:cron-scheduler", 1943),
            ("upstream-candidate:garrytan/gbrain:cross-modal-review", 1944),
        ),
        "maxClosures": 10,
        "receiptPath": ".gaia/steward/issue-hygiene/receipts/pilot-c-2026-12-14.jsonl",
        "refuseOpenApprovedUmbrella": True,
    },
}
REQUIRED = (
    "key", "issue", "ruleId", "authority", "state", "stateReason", "duplicateOf", "parent", "canonical",
    "expectedSnapshot", "evidence", "closureSha8", "preservedSha256", "receiptPath", "manifestSha256", "repo",
    "itemSha256",
)
__all__ = [
    "ActionRefused", "HARD_HOURLY_CAP", "PILOT_DECISION_ENV", "PILOT_SPECS", "PLAN_CEILING", "RECEIPTDIR",
    "RECORDED_OUTCOMES", "AlreadyRecorded",
    "closedCountFor", "closedEntries", "closuresInUtcHour", "closuresWithinHour", "compactPlan",
    "enforcePilotReceiptPath", "gateClosure", "hourlyBudget", "loadActionFile", "loadEffectiveHygienePolicy",
    "loadHygienePolicyOrRefuse", "openReservations", "pilotClosureCount", "pilotForgeProblem", "pilotLedger",
    "pilotLiveProblem", "pilotEvidenceProblems", "pilotRecordPath", "pilotSpecDigest", "recoverPilotPair", "receiptFor", "resumeHistoryProblem", "readStateEvents", "stateEventsBaseline", "stateEventsSince", "recordPilotReceipt", "recordedReceipt", "reserveClosure", "resumePilotReservation",
    "validateDecisionRecordFile",
    "resolvePilotDecision", "sameRepo", "storeFiles",
]


class AlreadyRecorded(ActionRefused):
    """The pair is already recorded as done. A repeat run reports the recorded outcome; nothing is performed."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code="already-recorded")


def loadActionFile(path: Path) -> dict[str, Any]:
    try:
        action = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ActionRefused(f"action file unreadable: {type(exc).__name__}", code="action-unreadable") from exc
    if not isinstance(action, dict):
        raise ActionRefused("action file must hold a JSON object", code="action-unreadable")
    missing = [name for name in REQUIRED if name not in action]
    if missing:
        raise ActionRefused(f"action is missing {', '.join(missing)}", code="action-unreadable")
    issue = action["issue"]
    if not isinstance(issue, int) or isinstance(issue, bool) or issue <= 0:
        raise ActionRefused("action issue must be a positive integer", code="action-unreadable")
    if not isinstance(action["repo"], str) or not action["repo"].strip():
        raise ActionRefused("action names no repository", code="action-unreadable")
    return action


def receiptFor(root: Path, receiptPath: Any) -> Path:
    """The receipt must sit in the issue-hygiene receipts store, reached through no symlink."""

    if not isinstance(receiptPath, str):
        raise ActionRefused("receiptPath must be a string", code="receipt-path")
    relative = Path(receiptPath)
    if relative.is_absolute() or relative.parent != RECEIPTDIR or relative.suffix != ".jsonl" or ".." in relative.parts:
        raise ActionRefused("receiptPath must be a .jsonl file under .gaia/steward/issue-hygiene/receipts/", code="receipt-path")
    walked = Path(".")
    for part in RECEIPTDIR.parts:
        walked = walked / part
        if (root / walked).is_symlink():
            raise ActionRefused("the receipts store is reached through a symlink", code="receipt-path")
    target = root / relative
    if target.resolve().parent != (root / RECEIPTDIR).resolve():
        raise ActionRefused("receiptPath resolves outside the receipts store", code="receipt-path")
    return target


def storeFiles(root: Path) -> list[Path]:
    """Every receipts file of this checkout, whatever run wrote it."""

    directory = root / RECEIPTDIR
    if not directory.is_dir() or directory.is_symlink():
        return []
    return sorted(path for path in directory.glob("*.jsonl") if path.is_file() and not path.is_symlink())


def fileEntries(path: Path) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict):
            entries.append(entry)
    return entries


def openReservations(path: Path) -> list[dict[str, Any]]:
    """Reservations in one receipts file that no later line for the same (key, issue) has resolved (B8 M-3).

    A reservation left by a crash stays open until the same pair gets a terminal line, which bounds it to its UTC hour
    for the policy cap and to 60 minutes for the hard cap.
    """
    if not path.is_file():
        return []
    open_: dict[tuple[Any, Any], dict[str, Any]] = {}
    for entry in fileEntries(path):
        pair = (entry.get("key"), entry.get("issue"))
        if entry.get("outcome") == RESERVED:
            open_[pair] = entry
        else:
            open_.pop(pair, None)
    return list(open_.values())


def closedEntries(root: Path) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for path in storeFiles(root):
        for entry in fileEntries(path):
            if entry.get("outcome") == "closed" and isinstance(entry.get("closedAt"), str):
                entries.append(entry)
    return entries


def parseClosedAt(text: str) -> datetime | None:
    try:
        moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=timezone.utc)


def isReplacedReservation(entry: Mapping[str, Any], replaced: tuple[str, int, int] | None) -> bool:
    """True for the one open pilot reservation a resume replaces: same (key, issue) and the same ledger attempt."""
    return replaced is not None and (entry.get("key"), entry.get("issue"), entry.get("ledgerAttempt")) == replaced


def countedMoments(root: Path, replaced: tuple[str, int, int] | None = None) -> list[datetime]:
    """Every closure this checkout has performed or reserved: closed receipts and open reservations, in any run.

    ``replaced`` names the one open reservation a pilot resume takes over ``(key, issue, ledgerAttempt)``: it is left out,
    because the resume's own reservation replaces it rather than adding a second closure."""
    moments: list[datetime] = []
    for path in storeFiles(root):
        for entry in fileEntries(path):
            if entry.get("outcome") == "closed" and isinstance(entry.get("closedAt"), str):
                moment = parseClosedAt(entry["closedAt"])
                if moment is not None:
                    moments.append(moment)
        for entry in openReservations(path):
            if isReplacedReservation(entry, replaced):
                continue
            moment = parseClosedAt(entry["reservedAt"]) if isinstance(entry.get("reservedAt"), str) else None
            if moment is not None:
                moments.append(moment)
    return moments


def closuresWithinHour(root: Path, now: datetime, replaced: tuple[str, int, int] | None = None) -> int:
    """Closures (performed or reserved) in any run whose moment falls in the 60 minutes before ``now``."""
    start = now - timedelta(minutes=60)
    return sum(1 for moment in countedMoments(root, replaced) if start <= moment <= now)


def closuresInUtcHour(root: Path, now: datetime, replaced: tuple[str, int, int] | None = None) -> int:
    hour = now.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)
    return sum(1 for moment in countedMoments(root, replaced)
               if hour <= moment.astimezone(timezone.utc) < hour + timedelta(hours=1))


def hourlyBudget(root: Path, now: datetime, policy: HygienePolicy, replaced: tuple[str, int, int] | None = None) -> int:
    """Closures still allowed right now, across every run: the hard cap over 60 minutes and the policy cap per UTC hour.
    ``replaced``: see ``countedMoments``."""
    rolling = HARD_HOURLY_CAP - closuresWithinHour(root, now, replaced)
    perHour = policy.maxClosuresPerRun - closuresInUtcHour(root, now, replaced)
    return max(0, min(rolling, perHour))


RECORDED_OUTCOMES = ("closed", "already-closed")


def recordedReceipt(receipt: Path, key: str, issue: int) -> dict[str, Any] | None:
    """The last receipt this checkout recorded for (key, issue) as done: the one a repeat run reports."""

    if not receipt.is_file():
        return None
    found = None
    for entry in fileEntries(receipt):
        if entry.get("key") == key and entry.get("issue") == issue and entry.get("outcome") in RECORDED_OUTCOMES:
            found = entry
    return found


def closedCountFor(receipt: Path, runId: str, replaced: tuple[str, int, int] | None = None) -> int:
    """Closures this run has performed or reserved in its receipts file (B8 M-3: reservations count for the run cap).
    ``replaced``: see ``countedMoments``."""
    if not receipt.is_file():
        return 0
    closed = sum(1 for entry in fileEntries(receipt) if entry.get("runId") == runId and entry.get("outcome") == "closed")
    reserved = sum(1 for entry in openReservations(receipt)
                   if entry.get("runId") == runId and not isReplacedReservation(entry, replaced))
    return closed + reserved


def workflowsCoveredBy(plan: Mapping[str, Any], policy: HygienePolicy) -> bool:
    """An A5 closure is proven only when every workflow it names is listed in policy."""
    if not policy.a5Disabled:
        return False
    names = [entry.get("ref") for entry in plan.get("evidence") or [] if entry.get("type") == "workflow"]
    return bool(names) and all(name in policy.a5Disabled for name in names)


def sameRepo(left: Any, right: Any) -> bool:
    return isinstance(left, str) and isinstance(right, str) and left.strip().lower() == right.strip().lower() and bool(left.strip())


def resolvePilotDecision(pilotDecision: str | None = None, environ: Mapping[str, str] | None = None) -> str | None:
    """Resolve an optional pilot decision id from an explicit argument or ``GAIA_STEWARD_ISSUE_HYGIENE_PILOT``."""

    if pilotDecision is not None:
        return pilotDecision
    env = os.environ if environ is None else environ
    raw = env.get(PILOT_DECISION_ENV)
    if raw is None or raw == "":
        return None
    return raw


def pilotLedger(root: Path, pilotDecision: str):
    """The cross-host pilot ledger (a compare-and-swap git ref on the existing Steward evidence store). A checkout-local or
    git-common-dir file is not shared by independent clones or hosts, so it is never used as pilot authority. Its remote
    must resolve to the spec's repository on github.com (R7), or it is refused."""

    if not isinstance(pilotDecision, str) or PILOT_ID_RE.fullmatch(pilotDecision) is None or pilotDecision not in PILOT_SPECS:
        raise ActionRefused(f"unauthorized pilot decision: {pilotDecision!r}", code="pilot-unauthorized")
    from .pilotledger import PilotLedger

    return PilotLedger(root, pilotDecision, PILOT_SPECS[pilotDecision]["repo"])


def pilotClosureCount(root: Path, pilotDecision: str) -> int:
    """Distinct pairs holding a slot (any reservation, closed or not) in the shared ledger. Fails closed when unreadable."""

    ledger = pilotLedger(root, pilotDecision)
    return len(ledger.state(ledger.tip()))


def recordPilotReceipt(root: Path, pilotDecision: str | None, repo: str | None, receiptEntry: Mapping[str, Any]) -> None:
    """Mirror a terminal ``closed`` receipt into the shared ledger. Other outcomes leave the attempt unresolved on purpose:
    ``already-closed`` (the issue was closed when this run read it) is NOT proof that the pilot closed it, so it stays for
    ``--pilot-recover``, which records it only when the close/reopen history shows our closer's close since the
    reservation."""

    if pilotDecision is None or receiptEntry.get("outcome") != "closed":
        return
    pilotLedger(root, pilotDecision).close(receiptEntry["key"], receiptEntry["issue"], receiptEntry)


def pilotRecordPath(pilotDecision: str) -> Path:
    """The pilot's founder decision record, relative to the checkout (and to ``main``)."""
    return Path("founder/steward/decisions") / f"{pilotDecision}.json"


def pilotSpecDigest(pilotDecision: str) -> str:
    """sha256 of the reviewed spec. The founder record must carry it, so an approval authorizes exactly this scope."""

    import hashlib

    body = json.dumps(PILOT_SPECS[pilotDecision], sort_keys=True, separators=(",", ":"), default=list)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def validateDecisionRecordFile(root: Path, decisionId: str) -> dict[str, Any]:
    """Validate a founder decision JSON file: no symlinks, valid schema via ``_check_record``, decided and approved."""

    from gaia_cli.steward.desk import _check_record

    decisionRel = Path("founder/steward/decisions") / f"{decisionId}.json"
    walked = root
    for part in decisionRel.parts:
        walked = walked / part
        if walked.is_symlink():
            raise ActionRefused(f"decision record {decisionId!r} is reached through a symlink", code="pilot-unauthorized")
    decisionPath = root / decisionRel
    if not decisionPath.is_file():
        raise ActionRefused(f"decision record {decisionId!r} does not exist", code="pilot-unauthorized")
    try:
        record = json.loads(decisionPath.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ActionRefused(
            f"decision record {decisionId!r} unreadable: {type(exc).__name__}", code="pilot-unauthorized"
        ) from exc
    if not isinstance(record, Mapping):
        raise ActionRefused(f"decision record {decisionId!r} must be a JSON object", code="pilot-unauthorized")
    problem = _check_record({**record, "_source": decisionRel.as_posix()})
    if problem is not None:
        raise ActionRefused(f"decision record {decisionId!r} is invalid: {problem}", code="pilot-unauthorized")
    if record.get("id") != decisionId:
        raise ActionRefused(f"decision record {decisionId!r} id mismatch", code="pilot-unauthorized")
    if record.get("status") != "decided" or record.get("resolution") != "approved":
        raise ActionRefused(
            f"decision record {decisionId!r} is not a decided, approved record", code="pilot-unauthorized"
        )
    return dict(record)


def enforcePilotReceiptPath(root: Path, receipt: Path | str, pilotDecision: str | None) -> None:
    """Refuse when ``pilotDecision`` pins an authoritative ``receiptPath`` and ``receipt`` does not resolve to it."""

    if pilotDecision is None:
        return
    spec = PILOT_SPECS.get(pilotDecision)
    if spec is None or "receiptPath" not in spec:
        return
    pinned = spec["receiptPath"]
    pinnedRel = Path(pinned)
    walked = root
    for part in pinnedRel.parts:
        walked = walked / part
        if walked.is_symlink():
            raise ActionRefused(
                f"authoritative pilot receipt path {pinned!r} is reached through a symlink",
                code="pilot-unauthorized",
            )
    receiptObj = receipt if isinstance(receipt, Path) else Path(receipt)
    candidate = receiptObj if receiptObj.is_absolute() else (root / receiptObj)
    if candidate.is_symlink():
        raise ActionRefused(
            f"pilot decision {pilotDecision!r} refuses symlinked receipt path",
            code="pilot-unauthorized",
        )
    try:
        resolvedRoot = root.resolve()
        resolvedCandidate = candidate.resolve()
        resolvedPinned = (root / pinnedRel).resolve()
        relCandidate = resolvedCandidate.relative_to(resolvedRoot).as_posix()
    except (OSError, ValueError) as exc:
        raise ActionRefused(
            f"pilot decision {pilotDecision!r} requires receiptPath {pinned!r}",
            code="pilot-unauthorized",
        ) from exc
    if resolvedCandidate != resolvedPinned or relCandidate != pinnedRel.as_posix():
        raise ActionRefused(
            f"pilot decision {pilotDecision!r} requires receiptPath {pinned!r}, got {relCandidate!r}",
            code="pilot-unauthorized",
        )


def loadHygienePolicyOrRefuse(root: Path) -> HygienePolicy:
    """The checkout's issue-hygiene policy, read through the one steward policy loader. Refuses when it is unreadable."""

    from gaia_cli.steward.policy import PolicyError, StewardPolicy

    try:
        loaded = StewardPolicy.load(root)
    except PolicyError as exc:
        raise ActionRefused(f"steward policy unreadable: {exc}", code="policy-unreadable") from exc
    if loaded.issue_hygiene_error:
        raise ActionRefused(loaded.issue_hygiene_error, code="policy-unreadable")
    return loaded.issue_hygiene


def loadEffectiveHygienePolicy(root: Path, pilotDecision: str | None = None) -> HygienePolicy:
    """The policy a closure runs under. Global ``writesEnabled`` stays off unless an authorized pilot gates it.

    A pilot needs the ratified closure authority, a reviewed spec in ``PILOT_SPECS`` AND a founder decision record of the
    same id that is decided and approved (an open record is a pending authorization and refuses), and both records must be
    byte-identical to ``main`` of the bound remote (R6). The effective policy is narrowed to the spec's rules and cap; it
    never writes ``POLICY.yaml`` and it enables nothing outside the exact pairs that ``authorizePilotAction`` admits one by
    one. The pilot budget is not checked here: the shared ledger checks it in the reservation's compare-and-swap.
    """

    policy = loadHygienePolicyOrRefuse(root)
    if pilotDecision is None:
        return policy
    if not isinstance(pilotDecision, str) or PILOT_ID_RE.fullmatch(pilotDecision) is None or pilotDecision not in PILOT_SPECS:
        raise ActionRefused(f"unauthorized pilot decision: {pilotDecision!r}", code="pilot-unauthorized")
    from .authority import DECISION_ID as AUTHORITY_DECISION_ID, DECISION_PATH as AUTHORITY_PATH, closureAuthorityApproved

    if not closureAuthorityApproved(root):
        raise ActionRefused("issue closure authority is unratified: steward-issue-closure-authority is not a decided, approved record",
                            code="pilot-unauthorized")
    validateDecisionRecordFile(root, AUTHORITY_DECISION_ID)
    record = validateDecisionRecordFile(root, pilotDecision)
    # The approval must name THIS scope: the record carries the digest of the reviewed spec, so changing a pair, rule,
    # repository, cap or receipts file in code without a fresh founder decision refuses.
    needle = f"pilot-spec-sha256: {pilotSpecDigest(pilotDecision)}"
    if needle not in record.get("evidence", []):
        raise ActionRefused("the approved decision record does not carry this pilot's exact scope digest; the approval "
                            f"covers a different or unreviewed scope (expected evidence line {needle!r})", code="pilot-unauthorized")
    # R6: the approval is the founder-merged record on main of the bound remote, fetched afresh on every call (the gate, the
    # reservation, and immediately before the marker and the close), not this checkout's copy. A stale checkout stops when
    # main revokes it.
    pilotLedger(root, pilotDecision).requirePublished(root, (AUTHORITY_PATH, pilotRecordPath(pilotDecision)))
    spec = PILOT_SPECS[pilotDecision]
    return replace(
        policy,
        writesEnabled=True,
        maxClosuresPerRun=min(policy.maxClosuresPerRun, spec["maxClosures"]),
        enabledRules=tuple(rule for rule in policy.enabledRules if rule in spec["rules"]),
    )


def authorizePilotAction(action: Mapping[str, Any], pilotDecision: str) -> None:
    """Admit one action only when its exact (key, issue) pair, rule and repository are in the pilot's spec."""

    spec = PILOT_SPECS.get(pilotDecision)
    if spec is None:
        raise ActionRefused(f"unauthorized pilot decision: {pilotDecision!r}", code="pilot-unauthorized")
    pair = (action.get("key"), action.get("issue"))
    if pair not in spec["pairs"]:
        raise ActionRefused(f"{pair[0]} #{pair[1]} is not one of the {len(spec['pairs'])} issues pilot {pilotDecision} "
                            "authorizes; it is refused whatever the cap and the policy say", code="pilot-unauthorized")
    if action.get("ruleId") not in spec["rules"]:
        raise ActionRefused(f"rule {action.get('ruleId')} is not authorized by pilot {pilotDecision}", code="pilot-unauthorized")
    if not sameRepo(action.get("repo"), spec["repo"]):
        raise ActionRefused(f"pilot {pilotDecision} authorizes {spec['repo']} only", code="pilot-unauthorized")


def pilotEvidenceProblems(document: Any) -> list[str]:
    """Why the census is not the complete collector evidence a pilot closure needs, or an empty list.

    ``census.status.complete`` judges the open inventory; the closed-umbrella history is a separate section that a
    degraded collector can leave unusable (reconcile then merely holds umbrella-dependent rows). A pilot closure of a
    child proves a completed-epic exception, so it additionally needs the all-time closed history, its verified count and
    an unrefused, unproblematic closed walk. Every reason is returned.
    """

    from gaia_cli.steward.issuehygiene.census import closedUmbrellaHistory

    if not isinstance(document, dict):
        return ["census-unreadable"]
    problems: list[str] = []
    rows, reasons = closedUmbrellaHistory(document)
    if rows is None:
        problems.extend(reasons or ("closed-umbrella-history-unusable",))
    completeness = document.get("completeness") if isinstance(document.get("completeness"), dict) else {}
    for part in ("open", "closed"):
        info = completeness.get(part)
        if not isinstance(info, dict) or info.get("complete") is not True:
            problems.append(f"completeness-{part}-not-complete")
    history = document.get("closedHistory")
    if not isinstance(history, dict):
        problems.append("closed-history-telemetry-absent")
        return problems
    if history.get("auth") != "token" or history.get("provider") != "gh-api" or document.get("source") != "rest":
        problems.append("closed-history-not-authenticated-collection")
    count = history.get("count")
    if not isinstance(count, dict) or count.get("verified") is not True or count.get("checked") is not True:
        problems.append("closed-count-not-verified")
    if history.get("refusal") is not None:
        problems.append("closed-history-refused")
    pagination = history.get("pagination")
    if not isinstance(pagination, dict) or pagination.get("reason") is not None:
        problems.append("closed-history-pagination-incomplete")
    baseline = history.get("baseline")
    if not isinstance(baseline, dict) or baseline.get("problem") is not None:
        problems.append("closed-baseline-problem")
    return problems


FORBIDDEN_CHILD_LABELS = frozenset({"upstream:release", "upstream:bootstrap", "upstream:rejected", "upstream:approved"})


def labelNames(issue: Mapping[str, Any]) -> set[str]:
    return {label if isinstance(label, str) else label.get("name") for label in issue.get("labels") or []}


def pilotForgeProblem(forge: Any, pilotDecision: str) -> str | None:
    """The forge must demonstrably target the pilot's repository: the caller-supplied ``repo`` string alone is not trusted.
    A forge that does not state its target is refused for a pilot."""

    target = getattr(forge, "repo", None)
    if not sameRepo(target, PILOT_SPECS[pilotDecision]["repo"]):
        return f"the forge targets {target!r}, not {PILOT_SPECS[pilotDecision]['repo']}; a pilot never writes through an unbound forge"
    return None


def pilotLiveProblem(plan: Mapping[str, Any], forge: Any, pilotDecision: str) -> str | None:
    """Everything a pilot closure must still see on GitHub immediately before it writes (and again just before the close).

    * the forge targets the pilot repository (the live issue's ``htmlUrl``, when given, must agree);
    * replay: the child's history carries no closing marker for this key from any run or host, which is how a closed-then-
      reopened pair is recognised when no ledger entry covers it; the ledger itself refuses the pairs it knows;
    * downstream workflows, V2 (``close-children``) AND legacy (``legacy-close-children``), which fire on ``issues: closed``
      for ``upstream:child`` or ``upstream:release``: an issue carrying a release, bootstrap, rejected or approved label is
      refused (the rejection cascade), and so is a child whose umbrella is open and ``upstream:approved`` (Case 1 re-fires
      ``upstream-approve.yml``) or cannot be read. Both jobs share these conditions, so the effective ``STEWARD_ISSUE_HYGIENE_V2``
      value, which a checkout cannot read, does not change the answer.

    Anything unreadable is a refusal. Returns the reason, or None.
    """

    from gaia_cli.steward.issuehygiene.closure import MARKER_PREFIX, markerLine
    from gaia_cli.steward.issuehygiene.identity import UMBRELLA_REF_RE

    problem = pilotForgeProblem(forge, pilotDecision)
    if problem:
        return problem
    number = plan["issue"]
    try:
        child = forge.getIssue(number)
        comments = forge.listComments(number)
    except Exception as exc:  # noqa: BLE001 - any forge failure is unknown evidence: nothing is written
        return f"the live child #{number} could not be read for the pilot check: {exc}"
    url = child.get("htmlUrl")
    expected = f"https://github.com/{PILOT_SPECS[pilotDecision]['repo']}/issues/{number}"
    # Equality after dropping a fragment and a trailing slash, as GhForge.getIssue checks it: a substring test would accept
    # .../issues/19260 for #1926 or a URL that merely contains the expected one.
    if isinstance(url, str) and url and url.split("#", 1)[0].rstrip("/").lower() != expected.lower():
        return f"the live issue #{number} is not in {PILOT_SPECS[pilotDecision]['repo']} ({url})"
    needle = f"{MARKER_PREFIX}{plan['key']}:"
    marked = [row.get("body") or "" for row in comments if isinstance(row, dict) and needle in (row.get("body") or "")]
    if marked and not plan.get("resumeOwnMarker"):
        return (f"#{number} already carries a closing marker for {plan['key']}: it was closed and reopened, or a closure "
                "was interrupted. That is a founder decision, never a second pilot closure (use --pilot-recover to resolve an interrupted attempt)")
    if marked and plan.get("resumeOwnMarker"):
        # Our own marker is expected here, but only OUR closure decision's: a marker for the key with another closureSha8
        # (an older or foreign decision) is never ours to continue. Authorship is checked again by the closure itself.
        own = markerLine(plan["key"], plan["closureSha8"])
        if any(own not in body for body in marked):
            return (f"#{number} carries a closing marker for {plan['key']} from a different closure decision than "
                    f"{plan['closureSha8']}: that is a founder decision, never a continuation")
    labels = labelNames(child)
    forbidden = sorted(labels & FORBIDDEN_CHILD_LABELS)
    if forbidden:
        return f"#{number} carries {', '.join(forbidden)}: closing it can trigger the umbrella approve/reject workflows"
    if "upstream:child" not in labels:
        return None
    found = UMBRELLA_REF_RE.search(child.get("body") or "")
    if found is None:
        return None
    umbrella = int(found.group(1))
    try:
        live = forge.getIssue(umbrella)
    except Exception as exc:  # noqa: BLE001 - unknown evidence: nothing is written
        return f"umbrella #{umbrella} could not be read for the downstream check: {exc}"
    if live.get("state") == "open" and "upstream:approved" in labelNames(live):
        return (f"closing child #{number} could re-fire upstream-approve.yml for open, approved umbrella #{umbrella} "
                "(Case 1 of both close-children jobs): that secondary write is not authorized by the pilot")
    return None


def reserveClosure(root: Path, receipt: Path, policy: HygienePolicy, now: datetime, key: str, issue: int,
                   runId: str, repo: str, *, pilotDecision: str | None = None, closureSha8: str | None = None,
                   stateEventsBaseline: Mapping[str, Any] | None = None, stateReason: str | None = None) -> int | None:
    """Take one closure slot: re-check the run cap and the hourly budget under the repository's budget lock, then write a
    ``reserved`` line to the receipts file. The line is written before any forge write (B8 M-3). A pilot first takes its
    slot in the SHARED ledger (one compare-and-swap with the cap check, readable by every host); a retry of the same pair
    never spends a second slot and an unresolved attempt blocks it until ``recover``. Returns the pilot's ledger attempt
    number (None without a pilot), which the closure re-checks before each GitHub write. Raises ActionRefused."""

    with budgetLock(repo):
        if closedCountFor(receipt, runId) >= policy.maxClosuresPerRun:
            raise ActionRefused(f"maxClosuresPerRun ({policy.maxClosuresPerRun}) already reached for run {runId}", code="run-cap")
        if hourlyBudget(root, now, policy) <= 0:
            raise ActionRefused("the closure budget for this hour is spent (policy cap, or the hard cap of 25 in 60 minutes)",
                                code="hour-budget")
        entry: dict[str, Any] = {
            "schemaVersion": RECEIPT_SCHEMA, "outcome": RESERVED, "key": key, "issue": issue, "runId": runId,
            "reservedAt": isoTime(now),
        }
        if pilotDecision is not None:
            spec = PILOT_SPECS.get(pilotDecision)
            if spec is None or (key, issue) not in spec["pairs"]:
                raise ActionRefused(f"{key} #{issue} is not authorized by pilot {pilotDecision}", code="pilot-unauthorized")
            try:
                recordSha256 = hashlib.sha256((root / pilotRecordPath(pilotDecision)).read_bytes()).hexdigest()
            except OSError as exc:
                raise ActionRefused(f"decision record {pilotDecision!r} unreadable: {type(exc).__name__}",
                                    code="pilot-unauthorized") from exc
            if not isinstance(closureSha8, str) or re.fullmatch(r"[0-9a-f]{8}", closureSha8) is None:
                raise ActionRefused("a pilot reservation needs the closure decision's closureSha8", code="pilot-ledger")
            if baselineProblem(stateEventsBaseline) is not None:
                raise ActionRefused("a pilot reservation needs the issue's close/reopen baseline", code="pilot-ledger")
            if not isinstance(stateReason, str) or not stateReason:
                raise ActionRefused("a pilot reservation needs the closure's stateReason", code="pilot-ledger")
            entry["pilotDecision"] = pilotDecision
            entry["closureSha8"] = closureSha8
            entry["ledgerAttempt"] = pilotLedger(root, pilotDecision).reserve(key, issue, runId, spec["maxClosures"],
                                                                              recordSha256=recordSha256,
                                                                              closureSha8=closureSha8,
                                                                              stateEventsBaseline=dict(stateEventsBaseline),
                                                                              stateReason=stateReason)
        appendReceipt(receipt, entry)
        return entry.get("ledgerAttempt")


STATE_EVENTS = ("closed", "reopened")


def readStateEvents(forge: Any, issue: int) -> list[dict[str, Any]]:
    """The issue's complete close/reopen history, normalized to ``{event, createdAt, actor}``, oldest first.

    Anything the forge cannot answer completely (no reader, an error, a row that is not a close or reopen with a time) is a
    refusal: an unread history is never "no close"."""

    reader = getattr(forge, "listStateEvents", None)
    if not callable(reader):
        raise ActionRefused(f"the forge cannot read #{issue}'s close/reopen history", code="pilot-ambiguous")
    try:
        events = reader(issue)
    except Exception as exc:  # noqa: BLE001 - unknown history is never "no close"
        raise ActionRefused(f"#{issue}'s close/reopen history could not be read: {exc}", code="pilot-ambiguous") from exc
    if not isinstance(events, list):
        raise ActionRefused(f"#{issue}'s close/reopen history is unreadable", code="pilot-ambiguous")
    normalized: list[dict[str, Any]] = []
    for event in events:
        if not isinstance(event, Mapping) or event.get("event") not in STATE_EVENTS \
                or not isinstance(event.get("createdAt"), str) or not event["createdAt"]:
            raise ActionRefused(f"#{issue}'s close/reopen history has an unreadable row", code="pilot-ambiguous")
        actor = event.get("actor")
        normalized.append({"event": event["event"], "createdAt": event["createdAt"],
                           "actor": actor if isinstance(actor, str) and actor else None})
    return normalized


def eventsDigest(events: list[dict[str, Any]]) -> str:
    return hashlib.sha256(json.dumps(events, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def stateEventsBaseline(events: list[dict[str, Any]]) -> dict[str, Any]:
    """What a reservation records about the issue's close/reopen history when it is taken: the count and a digest."""
    return {"count": len(events), "sha256": eventsDigest(events)}


def baselineProblem(baseline: Any) -> str | None:
    if not isinstance(baseline, Mapping):
        return "the reservation carries no close/reopen baseline"
    count = baseline.get("count")
    if isinstance(count, bool) or not isinstance(count, int) or count < 0 \
            or not isinstance(baseline.get("sha256"), str) or re.fullmatch(r"[0-9a-f]{64}", baseline["sha256"]) is None:
        return "the reservation's close/reopen baseline is malformed"
    return None


def stateEventsSince(record: Mapping[str, Any], forge: Any, issue: int) -> list[dict[str, Any]]:
    """Every close or reopen of *issue* after the reservation's baseline, by position in GitHub's own history (never by a
    host's clock). The recorded prefix must still be there byte for byte. Raises ActionRefused (a founder decision) when
    the reservation has no baseline, the history cannot be read, or the recorded part of it changed."""

    problem = baselineProblem(record.get("stateEventsBaseline"))
    if problem is not None:
        raise ActionRefused(f"{problem}; whether #{issue} was closed or reopened since cannot be decided", code="pilot-ambiguous")
    baseline = record["stateEventsBaseline"]
    events = readStateEvents(forge, issue)
    count = baseline["count"]
    if len(events) < count or eventsDigest(events[:count]) != baseline["sha256"]:
        raise ActionRefused(f"#{issue}'s close/reopen history no longer matches the reservation's baseline",
                            code="pilot-ambiguous")
    return events[count:]


def resumeHistoryProblem(root: Path, pilotDecision: str, key: str, issue: int, attempt: int, forge: Any) -> str | None:
    """Why a resume of *attempt* must not touch *issue*: any close or reopen since the reservation's baseline, or a history
    that cannot be compared with it. A reopened issue is never re-closed. None when clean."""

    ledger = pilotLedger(root, pilotDecision)
    record = ledger.reservation(ledger.tip(), key, issue, attempt)
    try:
        since = stateEventsSince(record, forge, issue)
    except ActionRefused as exc:
        return str(exc)
    if since:
        return (f"#{issue} was {since[0]['event']} at {since[0]['createdAt']} after attempt {attempt} was reserved: a "
                "reopened issue is never closed again by the pilot; that is a founder decision")
    return None


def resumePilotReservation(root: Path, receipt: Path, policy: HygienePolicy, now: datetime, key: str, issue: int,
                           runId: str, repo: str, *, pilotDecision: str, attempt: int, closureSha8: str) -> int:
    """Re-enter an unresolved pilot attempt whose own closing marker is already on the issue, without a new slot.

    Allowed only for the checkout that reserved it: this checkout's pinned receipts must hold the ``reserved`` line of
    exactly this pilot, pair, attempt and closure decision (the comment-history baseline the closure needs is local too).
    The shared ledger must still show *attempt* as the pair's only unresolved, latest attempt, reserved for the same
    ``closureSha8``. The run cap and the hourly budget are checked again and a new ``reserved`` line is written, as for any
    closure, before the forge is touched. Returns *attempt*. Raises ActionRefused."""

    replaced = (key, issue, attempt)       # the stranded reservation this resume takes over: a replacement, not an addition
    with budgetLock(repo):
        if closedCountFor(receipt, runId, replaced) >= policy.maxClosuresPerRun:
            raise ActionRefused(f"maxClosuresPerRun ({policy.maxClosuresPerRun}) already reached for run {runId}", code="run-cap")
        if hourlyBudget(root, now, policy, replaced) <= 0:
            raise ActionRefused("the closure budget for this hour is spent (policy cap, or the hard cap of 25 in 60 minutes)",
                                code="hour-budget")
        owned = receipt.is_file() and any(
            entry.get("outcome") == RESERVED and entry.get("key") == key and entry.get("issue") == issue
            and entry.get("pilotDecision") == pilotDecision and entry.get("ledgerAttempt") == attempt
            and entry.get("closureSha8") == closureSha8
            for entry in fileEntries(receipt))
        if not owned:
            raise ActionRefused(f"attempt {attempt} for {key} #{issue} was not reserved from this checkout's receipts; only the "
                                "checkout that posted the marker may resume it (anything else is a founder decision)",
                                code="pilot-ambiguous")
        ledger = pilotLedger(root, pilotDecision)
        tip = ledger.tip()
        ledger.admit(ledger.state(tip), key, issue, PILOT_SPECS[pilotDecision]["maxClosures"], resumeAttempt=attempt)
        if ledger.reservation(tip, key, issue, attempt).get("closureSha8") != closureSha8:
            raise ActionRefused(f"attempt {attempt} for {key} #{issue} was reserved for a different closure decision",
                                code="pilot-ambiguous")
        appendReceipt(receipt, {
            "schemaVersion": RECEIPT_SCHEMA, "outcome": RESERVED, "key": key, "issue": issue, "runId": runId,
            "reservedAt": isoTime(now), "pilotDecision": pilotDecision, "closureSha8": closureSha8,
            "ledgerAttempt": attempt, "resumed": True,
        })
        return attempt


def recoverPilotPair(root: Path, pilotDecision: str, key: str, issue: int, forge: Any) -> dict[str, Any]:
    """Resolve an ambiguous (unresolved) pilot attempt from live GitHub evidence, without releasing the pair's slot.

    Recovery needs the pilot's authority first (the exact pair of the spec, and the approved record byte-identical to
    ``main``); the close/reopen history is compared with the baseline the reservation recorded, by position, never by clock.

    * the issue is closed AND every closing marker for the key is OUR marker (the closure decision the latest attempt
      reserved, authored by the closer identity) AND the history since the reservation is exactly one close by the closer
      identity AND the live state reason is the planned one    -> record ``closed`` (the closure did happen);
    * the issue is open AND carries no marker for the key, AND the attempt was reserved at least ``RECOVER_MIN_AGE`` ago,
      AND it was neither closed nor reopened since the reservation -> write ``abandoned`` (retry allowed);
    * an open, unmarked attempt younger than that                 -> refuse: it may be a live run on another host that is
                                                                     about to post its marker (R4); wait and recover again;
    * the issue is open AND every closing marker for the key is exactly the marker of the closure decision the latest
      attempt reserved (``closureSha8``), authored by the closer identity, AND the issue was neither closed nor reopened
      since the reservation (its event history must be readable)  -> ``resume``: nothing is written here; the
                                                                     caller may re-enter that same attempt through the full
                                                                     closure gate (``steward_issue_close.py --pilot-recover``
                                                                     does, in the checkout that reserved it);
    * anything else (a foreign, older or unattributable marker, closed without our marker, closed or reopened since the
      reservation, unreadable) -> refuse: a founder decision.
    """

    from gaia_cli.steward.clock import utcNow
    from gaia_cli.steward.issuehygiene.closure import MARKER_PREFIX, closerIdentity, markerLine

    problem = pilotForgeProblem(forge, pilotDecision)
    if problem:
        raise ActionRefused(problem, code="pilot-forge-target")
    # Recovery writes to the permanent ledger, so it needs the same authority as a closure: the exact pair of the reviewed
    # spec, and the approved record byte-identical to main (a revoked, changed or stale record refuses before anything).
    spec = PILOT_SPECS.get(pilotDecision)
    if spec is None or (key, issue) not in spec["pairs"]:
        raise ActionRefused(f"{key} #{issue} is not authorized by pilot {pilotDecision}", code="pilot-unauthorized")
    loadEffectiveHygienePolicy(root, pilotDecision)
    ledger = pilotLedger(root, pilotDecision)
    from .pilotledger import pairHash

    tip = ledger.tip()
    entry = ledger.state(tip).get(pairHash(key, issue))
    if entry is None or entry["closed"]:
        raise ActionRefused("there is no unresolved attempt for this pair in the shared ledger", code="pilot-ledger")
    unresolved = [n for n in entry["attempts"] if n not in entry["abandoned"]]
    if not unresolved:
        raise ActionRefused("every attempt for this pair is already resolved", code="pilot-ledger")
    latest = max(unresolved)                        # by attempt number, never by listing order
    try:
        live = forge.getIssue(issue)
        comments = forge.listComments(issue)
    except Exception as exc:  # noqa: BLE001 - unknown evidence: nothing is resolved
        raise ActionRefused(f"the live issue #{issue} could not be read: {exc}", code="pilot-ambiguous") from exc
    rows = [row for row in comments if isinstance(row, dict) and f"{MARKER_PREFIX}{key}:" in (row.get("body") or "")]
    marked = bool(rows)
    reservation = ledger.reservation(tip, key, issue, latest)
    sha8 = reservation.get("closureSha8")
    closer = closerIdentity(forge) if marked else None      # only a marked issue needs it (closed and resume branches)
    # Our marker, and only ours: exactly the closure decision the attempt reserved, written by the closer identity. A foreign,
    # older or unattributable marker is never evidence that this attempt closed (or may close) anything.
    ownOnly = marked and isinstance(sha8, str) and bool(closer) and all(
        markerLine(key, sha8) in (row.get("body") or "") and row.get("author") == closer for row in rows)
    if live.get("state") == "closed" and ownOnly:
        # Who closed it, and how: since the reservation the history must hold exactly one event, a close by our closer
        # identity, with no reopen, and the live state reason must be the plan's. Anything else is a founder decision.
        since = stateEventsSince(reservation, forge, issue)
        if len(since) != 1 or since[0]["event"] != "closed" or since[0]["actor"] != closer:
            raise ActionRefused(f"#{issue} is closed with our marker, but its close/reopen history since attempt {latest} was "
                                f"reserved is {[(e['event'], e['actor']) for e in since]}, not exactly one close by {closer}: "
                                "that is a founder decision", code="pilot-ambiguous")
        if not isinstance(reservation.get("stateReason"), str) or live.get("stateReason") != reservation["stateReason"]:
            raise ActionRefused(f"#{issue} is closed as {live.get('stateReason')!r}, not as the planned "
                                f"{reservation.get('stateReason')!r}: that is a founder decision", code="pilot-ambiguous")
        ledger.close(key, issue, {"outcome": "closed", "key": key, "issue": issue, "recoveredFrom": latest,
                                  "observedAt": isoTime(utcNow()), "after": {"state": "closed", "verified": True}})
        return {"resolution": "closed"}
    if live.get("state") == "open" and not marked:
        from .pilotledger import RECOVER_MIN_AGE

        age = ledger.reservationAge(tip, key, issue, latest, utcNow())
        if age < RECOVER_MIN_AGE:
            minutes = int(RECOVER_MIN_AGE.total_seconds() // 60)
            raise ActionRefused(f"attempt {latest} for #{issue} was reserved {max(0, int(age.total_seconds()))}s ago, "
                                f"under {minutes} minutes: it may be a run still in flight on another host, so it is not "
                                f"abandoned; recover again after {minutes} minutes", code="pilot-attempt-in-flight")
        # Open and unmarked is not proof that nothing was closed: a close, a crash, a reopen and a deleted comment look the
        # same. Any close or reopen since the reservation (or an unreadable history) refuses.
        since = stateEventsSince(reservation, forge, issue)
        if since:
            raise ActionRefused(f"#{issue} was {since[0]['event']} at {since[0]['createdAt']} after attempt {latest} was "
                                "reserved; open with no marker is not proof that nothing was closed: that is a founder "
                                "decision", code="pilot-ambiguous")
        ledger.abandon(key, issue, latest, {"state": "open", "marker": False,
                                            "reservationAgeSeconds": int(age.total_seconds())})
        return {"resolution": "abandoned", "attempt": latest}
    if live.get("state") == "open" and ownOnly:
        reopened = resumeHistoryProblem(root, pilotDecision, key, issue, latest, forge)
        if reopened is not None:
            raise ActionRefused(reopened, code="pilot-ambiguous")
        return {"resolution": "resume", "attempt": latest, "closureSha8": sha8}
    raise ActionRefused(f"#{issue} is {live.get('state')} with marker={marked}: the attempt cannot be resolved mechanically; "
                        "that is a founder decision", code="pilot-ambiguous")


def gateClosure(root: Path, action: Mapping[str, Any], receipt: Path, runId: str, now: datetime,
                repo: str | None = None, *, pilotDecision: str | None = None,
                resumeAttempt: int | None = None) -> dict[str, Any]:
    """Every check a closure must pass before a forge is built. Returns the re-derived plan. Raises ActionRefused.

    ``repo`` is the repository the caller will write to (the close script's ``--repo``, or the reconcile
    ``--repo``). It must equal the action's repository and the census repository, case-insensitively.
    Refusals carry a reason ``code`` that the driver records as the outcome of the step.

    ``pilotDecision`` (or ``GAIA_STEWARD_ISSUE_HYGIENE_PILOT``) selects a bounded pilot: the action's exact (key, issue)
    pair must be in that pilot's spec, its approved founder record must exist, its receipts file and shared budget are
    pinned, and the census must carry the complete closed-history evidence. ``writesEnabled`` is not consulted for it and
    is not changed; with no pilot the gate is exactly as before.

    ``resumeAttempt`` (pilot only) admits the pair's single unresolved, latest attempt instead of refusing it: the recovery
    resume of an attempt whose own marker is on the issue. Every other check is unchanged.
    """

    if action.get("authority") != "A":
        raise ActionRefused("only authority A closures are performed", code="authority")
    from .authority import closureAuthorityApproved

    resolvedPilot = resolvePilotDecision(pilotDecision)
    if resumeAttempt is not None and resolvedPilot is None:
        raise ActionRefused("only a pilot attempt can be resumed", code="pilot-unauthorized")
    if resolvedPilot is None:
        if not closureAuthorityApproved(root):
            raise ActionRefused("issue closure authority is unratified: steward-issue-closure-authority is not a decided, approved record", code="authority-pending")
        policy = loadHygienePolicyOrRefuse(root)
    else:
        authorizePilotAction(action, resolvedPilot)
        policy = loadEffectiveHygienePolicy(root, resolvedPilot)
        # Shared, cross-host view: a closed pair (replay, reopened issue), an unresolved attempt, or a full cap refuses here.
        pilotLedger(root, resolvedPilot).check(action["key"], action["issue"], PILOT_SPECS[resolvedPilot]["maxClosures"],
                                               resumeAttempt=resumeAttempt)
        enforcePilotReceiptPath(root, receipt, resolvedPilot)
        if "receiptPath" in action:
            enforcePilotReceiptPath(root, action["receiptPath"], resolvedPilot)
    if not policy.writesEnabled:
        raise ActionRefused("issueHygiene.writesEnabled is false; closures are not performed", code="writes-disabled")
    if action["ruleId"] not in policy.enabledRules:
        raise ActionRefused(f"rule {action['ruleId']} is not enabled in issueHygiene.enabledRules", code="rule-disabled")
    if action["ruleId"] == RULE_A5 and not policy.a5Disabled:
        raise ActionRefused("A5 needs a non-empty issueHygiene.a5Disabled list", code="a5-unlisted")
    try:
        recorded = donePairs(root)
    except OutcomeStoreError as exc:
        raise ActionRefused(f"closure outcomes unreadable: {exc}", code="store-unreadable") from exc
    if (action["key"], action["issue"]) in recorded:
        raise AlreadyRecorded("this pair is already recorded as done in the receipts store or outcome store; "
                              "a reopened issue is a founder decision, never a second closure")
    # A resume takes over its own stranded reservation: it replaces it in both counts instead of adding a closure.
    replaced = (action["key"], action["issue"], resumeAttempt) if resumeAttempt is not None else None
    if closedCountFor(receipt, runId, replaced) >= policy.maxClosuresPerRun:
        raise ActionRefused(f"maxClosuresPerRun ({policy.maxClosuresPerRun}) already reached for run {runId}", code="run-cap")
    if hourlyBudget(root, now, policy, replaced) <= 0:
        raise ActionRefused("the closure budget for this hour is spent (policy cap, or the hard cap of 25 in 60 minutes)",
                            code="hour-budget")

    census = loadCensus(root / CENSUS_INPUT, now=now, maxAgeSeconds=policy.maxCensusAgeSeconds)
    if not census.status.complete:
        raise ActionRefused(f"issue census is {census.status.status}; nothing is proven", code="census-not-complete")
    if resolvedPilot is not None:
        problems = pilotEvidenceProblems(census.document)
        if problems:
            raise ActionRefused("the census lacks the complete collector evidence a pilot closure needs: "
                                + ", ".join(problems), code="pilot-evidence-incomplete")
    censusRepo = (census.document or {}).get("repo")
    if not sameRepo(censusRepo, action["repo"]) or (repo is not None and not sameRepo(censusRepo, repo)):
        raise ActionRefused("the census, the action and the target repository do not name the same repository", code="repo-mismatch")
    from gaia_cli.steward.issuehygiene.questions import loadIssueDecisions

    manifest = reconcile(census, buildRegistryIndex(root), policy, now, workflowDisabled=workflowProbesFor(census, policy),
                         decisionRecords=loadIssueDecisions(root))
    everything = replace(policy, writesEnabled=True, maxClosuresPerRun=PLAN_CEILING)
    matching = [plan for plan in planClosures(manifest, everything, done=recorded)
                if plan["key"] == action["key"] and plan["issue"] == action["issue"] and plan["ruleId"] == action["ruleId"]]
    if len(matching) != 1:
        raise ActionRefused("the census no longer proves this closure", code="not-proven")
    plan = matching[0]
    if itemDigest(plan) != action.get("itemSha256"):
        raise ActionRefused("this closure's own evidence changed since it was emitted; the next scan re-observes it",
                            code="item-changed")
    if plan["closureSha8"] != action["closureSha8"] or plan["preservedSha256"] != action["preservedSha256"]:
        raise ActionRefused("the action's closure digests do not match the re-derived closure", code="item-changed")
    if plan["stateReason"] != action["stateReason"] or plan.get("duplicateOf") != action.get("duplicateOf"):
        raise ActionRefused("the action's transition does not match the re-derived closure", code="item-changed")
    if "comment" in action and action["comment"] != plan["comment"]:
        raise ActionRefused("the action's closing comment does not match the re-derived comment", code="item-changed")
    if plan["ruleId"] == RULE_A5 and not workflowsCoveredBy(plan, policy):
        raise ActionRefused("A5 evidence names workflows that policy does not list", code="a5-unlisted")
    return plan
