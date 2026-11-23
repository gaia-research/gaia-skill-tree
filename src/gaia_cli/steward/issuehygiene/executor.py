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

import json
import os
import re
import subprocess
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
from gaia_cli.steward.issuehygiene.outcomes import OutcomeStoreError, donePairs, loadOutcomes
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
    "loadHygienePolicyOrRefuse", "openReservations", "pilotClosureCount", "pilotDownstreamProblem",
    "pilotEvidenceProblems", "receiptFor", "recordPilotReceipt", "recordedReceipt", "reserveClosure",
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


def countedMoments(root: Path) -> list[datetime]:
    """Every closure this checkout has performed or reserved: closed receipts and open reservations, in any run."""
    moments: list[datetime] = []
    for path in storeFiles(root):
        for entry in fileEntries(path):
            if entry.get("outcome") == "closed" and isinstance(entry.get("closedAt"), str):
                moment = parseClosedAt(entry["closedAt"])
                if moment is not None:
                    moments.append(moment)
        for entry in openReservations(path):
            moment = parseClosedAt(entry["reservedAt"]) if isinstance(entry.get("reservedAt"), str) else None
            if moment is not None:
                moments.append(moment)
    return moments


def closuresWithinHour(root: Path, now: datetime) -> int:
    """Closures (performed or reserved) in any run whose moment falls in the 60 minutes before ``now``."""
    start = now - timedelta(minutes=60)
    return sum(1 for moment in countedMoments(root) if start <= moment <= now)


def closuresInUtcHour(root: Path, now: datetime) -> int:
    hour = now.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)
    return sum(1 for moment in countedMoments(root) if hour <= moment.astimezone(timezone.utc) < hour + timedelta(hours=1))


def hourlyBudget(root: Path, now: datetime, policy: HygienePolicy) -> int:
    """Closures still allowed right now, across every run: the hard cap over 60 minutes and the policy cap per UTC hour."""
    rolling = HARD_HOURLY_CAP - closuresWithinHour(root, now)
    perHour = policy.maxClosuresPerRun - closuresInUtcHour(root, now)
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


def closedCountFor(receipt: Path, runId: str) -> int:
    """Closures this run has performed or reserved in its receipts file (B8 M-3: reservations count for the run cap)."""
    if not receipt.is_file():
        return 0
    closed = sum(1 for entry in fileEntries(receipt) if entry.get("runId") == runId and entry.get("outcome") == "closed")
    reserved = sum(1 for entry in openReservations(receipt) if entry.get("runId") == runId)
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


def _sharedPilotBudgetPath(root: Path, pilotDecision: str) -> Path:
    """Return the shared per-git-repo pilot budget JSONL path across worktrees; fail closed outside a git repo."""

    if not isinstance(pilotDecision, str) or PILOT_ID_RE.fullmatch(pilotDecision) is None:
        raise ActionRefused(f"unauthorized pilot decision: {pilotDecision!r}", code="pilot-unauthorized")
    gitMarker = root / ".git"
    if gitMarker.is_symlink():
        raise ActionRefused("repository .git marker must not be a symlink", code="pilot-unauthorized")
    if not gitMarker.exists():
        raise ActionRefused("pilot execution requires a git checkout (.git missing)", code="pilot-unauthorized")
    cleanEnv = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    proc = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--git-common-dir"],
        env=cleanEnv,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise ActionRefused(
            "pilot execution requires a valid git repository (git rev-parse failed)",
            code="pilot-unauthorized",
        )
    raw = proc.stdout.strip()
    if not raw:
        raise ActionRefused("pilot execution requires a non-empty git common dir", code="pilot-unauthorized")
    common = Path(raw)
    if not common.is_absolute():
        walked = root
        for part in common.parts:
            if part in ("", "."):
                continue
            walked = walked / part
            if walked.is_symlink():
                raise ActionRefused("git common dir parent component must not be a symlink", code="pilot-unauthorized")
        common = root / common
    elif common.is_symlink():
        raise ActionRefused("git common dir must not be a symlink", code="pilot-unauthorized")
    commonDir = common.resolve()
    if not commonDir.is_dir():
        raise ActionRefused("pilot execution requires an existing git common dir", code="pilot-unauthorized")
    budgetDir = commonDir / "steward-pilot-budget"
    if budgetDir.is_symlink():
        raise ActionRefused("shared pilot budget directory is a symlink", code="pilot-unauthorized")
    if budgetDir.exists() and not budgetDir.is_dir():
        raise ActionRefused("shared pilot budget path is not a directory", code="pilot-unauthorized")
    target = budgetDir / f"{pilotDecision}.jsonl"
    if target.is_symlink():
        raise ActionRefused("shared pilot budget file is a symlink", code="pilot-unauthorized")
    if budgetDir.exists() and target.resolve().parent != budgetDir.resolve():
        raise ActionRefused("shared pilot budget file resolves outside the budget store", code="pilot-unauthorized")
    return target


def _pilotPairsInFile(path: Path, pilotDecision: str) -> set[tuple[Any, Any]]:
    """Unique (key, issue) pairs closed or openly reserved under ``pilotDecision`` in one JSONL file."""

    pairs: set[tuple[Any, Any]] = set()
    for entry in fileEntries(path):
        if entry.get("pilotDecision") == pilotDecision and entry.get("outcome") in RECORDED_OUTCOMES:
            pairs.add((entry.get("key"), entry.get("issue")))
    for entry in openReservations(path):
        if entry.get("pilotDecision") == pilotDecision:
            pairs.add((entry.get("key"), entry.get("issue")))
    return pairs


def pilotClosureCount(root: Path, pilotDecision: str) -> int:
    """Unique closures and open reservations recorded under ``pilotDecision`` across checkout, outcomes, and shared budget."""

    walked = Path(".")
    for part in RECEIPTDIR.parts:
        walked = walked / part
        if (root / walked).is_symlink():
            raise ActionRefused("the receipts store is reached through a symlink", code="receipt-path")
    pairs: set[tuple[Any, Any]] = set()
    for path in storeFiles(root):
        pairs |= _pilotPairsInFile(path, pilotDecision)
    shared = _sharedPilotBudgetPath(root, pilotDecision)
    if shared.is_file():
        pairs |= _pilotPairsInFile(shared, pilotDecision)
    try:
        outcomes = loadOutcomes(root)
    except OutcomeStoreError as exc:
        raise ActionRefused(f"closure outcomes unreadable: {exc}", code="store-unreadable") from exc
    for entry in outcomes.values():
        if entry.get("pilotDecision") == pilotDecision and entry.get("outcome") in RECORDED_OUTCOMES:
            pairs.add((entry.get("key"), entry.get("issue")))
    return len(pairs)


def recordPilotReceipt(root: Path, pilotDecision: str | None, repo: str | None, receiptEntry: Mapping[str, Any]) -> None:
    """Mirror a pilot reservation or terminal receipt into the git-common-dir shared budget file."""

    if pilotDecision is None:
        return
    shared = _sharedPilotBudgetPath(root, pilotDecision)
    with budgetLock(repo):
        appendReceipt(shared, dict(receiptEntry))


def _validateDecisionRecordFile(root: Path, decisionId: str, *, allowPendingFailure: bool = False) -> dict[str, Any]:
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
    if not allowPendingFailure and (record.get("status") != "decided" or record.get("resolution") != "approved"):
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


def loadEffectiveHygienePolicy(root: Path, pilotDecision: str | None = None, *, checkBudget: bool = True) -> HygienePolicy:
    """The policy a closure runs under. Global ``writesEnabled`` stays off unless an authorized pilot gates it.

    A pilot needs the ratified closure authority, a reviewed spec in ``PILOT_SPECS`` AND a founder decision record of the
    same id that is decided and approved (an open record is a pending authorization and refuses). The effective policy is
    narrowed to the spec's rules and cap; it never writes ``POLICY.yaml`` and it enables nothing outside the exact pairs
    that ``authorizePilotAction`` admits one by one.
    """

    policy = loadHygienePolicyOrRefuse(root)
    if pilotDecision is None:
        return policy
    if not isinstance(pilotDecision, str) or PILOT_ID_RE.fullmatch(pilotDecision) is None or pilotDecision not in PILOT_SPECS:
        raise ActionRefused(f"unauthorized pilot decision: {pilotDecision!r}", code="pilot-unauthorized")
    from .authority import DECISION_ID as AUTHORITY_DECISION_ID, closureAuthorityApproved

    if not closureAuthorityApproved(root):
        raise ActionRefused("issue closure authority is unratified: steward-issue-closure-authority is not a decided, approved record",
                            code="pilot-unauthorized")
    _validateDecisionRecordFile(root, AUTHORITY_DECISION_ID)
    _validateDecisionRecordFile(root, pilotDecision)
    spec = PILOT_SPECS[pilotDecision]
    if checkBudget and pilotClosureCount(root, pilotDecision) >= spec["maxClosures"]:
        raise ActionRefused(f"pilot cap ({spec['maxClosures']}) already exhausted", code="pilot-cap")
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


def pilotDownstreamProblem(plan: Mapping[str, Any], forge: Any, pilotDecision: str) -> str | None:
    """Refuse a closure whose downstream workflow could make a secondary write the pilot does not authorize.

    Closing an ``upstream:child`` fires ``upstream-close-children.yml`` (when ``STEWARD_ISSUE_HYGIENE_V2`` is true, which
    a checkout cannot read), and its Case 1 re-fires ``upstream-approve.yml`` once every sibling is closed, but only for an
    umbrella that is open and ``upstream:approved``. This reads the live child and umbrella before anything is written.
    Anything it cannot read is a refusal, never a pass. Returns the reason, or None when no such write is reachable.
    """

    spec = PILOT_SPECS.get(pilotDecision) or {}
    if not spec.get("refuseOpenApprovedUmbrella"):
        return None
    from gaia_cli.steward.issuehygiene.identity import UMBRELLA_REF_RE

    try:
        child = forge.getIssue(plan["issue"])
    except Exception as exc:  # noqa: BLE001 - any forge failure is unknown evidence: nothing is written
        return f"the live child #{plan['issue']} could not be read for the downstream check: {exc}"
    labels = {label if isinstance(label, str) else label.get("name") for label in child.get("labels") or []}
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
    umbrellaLabels = {label if isinstance(label, str) else label.get("name") for label in live.get("labels") or []}
    if live.get("state") == "open" and "upstream:approved" in umbrellaLabels:
        return (f"closing child #{plan['issue']} could re-fire upstream-approve.yml for open, approved umbrella #{umbrella} "
                "(upstream-close-children.yml Case 1): that secondary write is not authorized by the pilot")
    return None


def reserveClosure(root: Path, receipt: Path, policy: HygienePolicy, now: datetime, key: str, issue: int,
                   runId: str, repo: str, *, pilotDecision: str | None = None) -> None:
    """Take one closure slot: re-check the run cap and the hourly budget under the repository's budget lock, then write a
    ``reserved`` line to the receipts file. The line is written before the forge is called (B8 M-3). A pilot reservation
    also re-checks the pilot's own cap across every checkout and mirrors the line into the shared budget. Raises ActionRefused."""

    with budgetLock(repo):
        if closedCountFor(receipt, runId) >= policy.maxClosuresPerRun:
            raise ActionRefused(f"maxClosuresPerRun ({policy.maxClosuresPerRun}) already reached for run {runId}", code="run-cap")
        if hourlyBudget(root, now, policy) <= 0:
            raise ActionRefused("the closure budget for this hour is spent (policy cap, or the hard cap of 25 in 60 minutes)",
                                code="hour-budget")
        shared = None
        if pilotDecision is not None:
            spec = PILOT_SPECS.get(pilotDecision)
            if spec is None:
                raise ActionRefused(f"unauthorized pilot decision: {pilotDecision!r}", code="pilot-unauthorized")
            if (key, issue) not in spec["pairs"]:
                raise ActionRefused(f"{key} #{issue} is not authorized by pilot {pilotDecision}", code="pilot-unauthorized")
            if pilotClosureCount(root, pilotDecision) >= spec["maxClosures"]:
                raise ActionRefused(f"pilot cap ({spec['maxClosures']}) already exhausted", code="pilot-cap")
            shared = _sharedPilotBudgetPath(root, pilotDecision)
        entry: dict[str, Any] = {
            "schemaVersion": RECEIPT_SCHEMA, "outcome": RESERVED, "key": key, "issue": issue, "runId": runId,
            "reservedAt": isoTime(now),
        }
        if pilotDecision is not None:
            entry["pilotDecision"] = pilotDecision
        appendReceipt(receipt, entry)
        if shared is not None:
            appendReceipt(shared, entry)


def gateClosure(root: Path, action: Mapping[str, Any], receipt: Path, runId: str, now: datetime,
                repo: str | None = None, *, pilotDecision: str | None = None) -> dict[str, Any]:
    """Every check a closure must pass before a forge is built. Returns the re-derived plan. Raises ActionRefused.

    ``repo`` is the repository the caller will write to (the close script's ``--repo``, or the reconcile
    ``--repo``). It must equal the action's repository and the census repository, case-insensitively.
    Refusals carry a reason ``code`` that the driver records as the outcome of the step.

    ``pilotDecision`` (or ``GAIA_STEWARD_ISSUE_HYGIENE_PILOT``) selects a bounded pilot: the action's exact (key, issue)
    pair must be in that pilot's spec, its approved founder record must exist, its receipts file and shared budget are
    pinned, and the census must carry the complete closed-history evidence. ``writesEnabled`` is not consulted for it and
    is not changed; with no pilot the gate is exactly as before.
    """

    if action.get("authority") != "A":
        raise ActionRefused("only authority A closures are performed", code="authority")
    from .authority import closureAuthorityApproved

    resolvedPilot = resolvePilotDecision(pilotDecision)
    if resolvedPilot is None:
        if not closureAuthorityApproved(root):
            raise ActionRefused("issue closure authority is unratified: steward-issue-closure-authority is not a decided, approved record", code="authority-pending")
        policy = loadHygienePolicyOrRefuse(root)
    else:
        authorizePilotAction(action, resolvedPilot)
        policy = loadEffectiveHygienePolicy(root, resolvedPilot)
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
    if closedCountFor(receipt, runId) >= policy.maxClosuresPerRun:
        raise ActionRefused(f"maxClosuresPerRun ({policy.maxClosuresPerRun}) already reached for run {runId}", code="run-cap")
    if hourlyBudget(root, now, policy) <= 0:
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
