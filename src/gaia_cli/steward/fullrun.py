"""The deterministic, zero-model, resumable runner behind `/gaia-steward-full`.

Skills own *how*; this module owns *order, scheduling, reconciliation and
completion*. It never calls a model and never talks to a forge. Whatever needs
one of those becomes an **action** in the run record - `agent.build`,
`agent.verify`, `forge.open_pr`, `lead.integrate` - for a driver (the Claude
skill session, or the scheduled workflow's driver step) to perform, and the
driver reports back with `record`.

Every state change goes through `ledger.update`, so a run is a sequence of
compare-and-swap commits on one shared document:

    recover -> reconcile -> observe -> triage -> class_a -> class_b -> verify
            -> reobserve -> retro -> report -> done

Properties the rest of the design leans on:

* **One active run per ledger.** Lease `run`, held by the run id. A second
  invocation reports the holder and does nothing else.
* **Intent before effect.** A branch push is recorded as an intent step first;
  a resumed run re-runs the *idempotent* landing (which reports
  `already-exists`) instead of creating a second branch.
* **Phases are re-entrant.** A phase commits its results and the move to the
  next phase in one write, so a crash replays at most the phase it died in.
* **Never claim without re-observation.** Work becomes `resolved` only after a
  fresh scan shows its debt no longer open, and only from `landed`,
  `no_change`, or a Class A `proposed` whose branch the scanned checkout
  contains.
* **Unknown is not healthy.** Unknown sensor coverage refuses Class A and
  Class B, and the retro table never counts an unexecuted sensor as healthy.
* **A one-shot run holds no merge authority.** `--oneshot` ties a run to a
  founder-granted campaign (docs/adr/0001-steward-one-shot.md): its integration
  branch must be the grant's own. The runner records that and stops there;
  landing on `main` is `gaia dev oneshot land`, judged by the merge gate.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import subprocess
import unicodedata
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

from gaia_cli.oneshot import STEWARDPROFILE
from gaia_cli.steward.primitives.redact import scrub
from gaia_cli.steward.campaigns import (
    BADEFFORTS,
    BUILDERMODELS,  # noqa: F401  re-exported
    CAMPAIGN_DISPATCH_CAPS,
    CAMPAIGN_ROSTER_MODELS,
    CampaignAuthorizationError,
    DISPATCH_CAP_DECISION_ENV,
    FullRunError,
    ROSTER_DECISION_ENV,
    ROSTER_DECISION_PATTERN,
    VERIFIERMODELS,  # noqa: F401  re-exported
    allowedModels,
    effectiveDispatchCaps,
    reverifyAuthorization,
)
from gaia_cli.steward.controller import ScanResult, StewardController
from gaia_cli.steward.ledger import (
    LedgerConflict,
    LedgerUnavailable,
    acquire_lease,
    formatTime,
    leaseHolder,
    parseTime,
    readLedger,
    release_lease,
    set_lane,
    transition_work,
    update,
    upsert_work,
)
from gaia_cli.steward.censusrefresh import CensusRefresher, censusStates
from gaia_cli.steward.ledgertelemetry import LedgerTelemetry, operationOf
from gaia_cli.steward.sharedscan import SharedObservation
from gaia_cli.steward.lane import (
    Lane,
    LaneError,
    LanePolicy,
    lane_document,
    load_lane,
    mark_dispatched,
    next_dispatchable,
    reconcile,
    recordBlocked,
    record_verdict,
)
from gaia_cli.steward.models import AuthorityClass, Debt, stable_json
from gaia_cli.steward.policy import PolicyError, StewardPolicy
from gaia_cli.steward.receipts import ensure_local_state_path
from gaia_cli.steward.scanlock import LOCKNAME, MESSAGEPREFIX, LockState, ScanLockHeld, lockState, refusal
from gaia_cli.steward.issuehygiene.census import loadCensus
from gaia_cli.steward.issuehygiene.hygienepolicy import HygienePolicy
from gaia_cli.steward.issuehygiene.closure import closureAction, closureProven, receiptProblem
from gaia_cli.steward.issuehygiene.executor import ActionRefused, hourlyBudget, receiptFor, recordedReceipt
from gaia_cli.steward.issuehygiene.outcomes import (
    OUTCOMES,
    RETRYLIMIT,
    OutcomeStoreError,
    donePairs,
    failedAttempts,
    loadOutcomes,
    manifestEight,
    pairKey,
    writeOutcome,
)
from gaia_cli.steward.issuehygiene.sensor import CENSUS_INPUT
from gaia_cli.steward.clock import utcNow

# Issue hygiene (#2130): closure debt is Class A but is executed by a driver, not a local repair.
ISSUECLOSUREKIND = "issue_closure_ready"
ISSUEROUTINE = "issue-hygiene"
CLOSEACTION = "forge.close_issue"
# Routine PR maintenance (routine 19): merge and closure are forge actions the runner emits and a driver performs.
MERGEACTION = "forge.merge_pr"
CLOSEPRACTION = "forge.close_pr"
RECEIPTDIRECTORY = Path(".gaia/steward/issue-hygiene/receipts")
REASONCODE = re.compile(r"[a-z][a-z0-9-]{0,39}")

# Phases that act on an observation, and so on the censuses behind it.
OBSERVINGPHASES = frozenset({"observe", "triage", "class_a", "class_b", "verify", "reobserve", "retro", "report"})
MAXCENSUSREFRESHES = 20

PHASES = (
    "recover", "reconcile", "observe", "triage", "class_a", "class_b",
    "verify", "reobserve", "retro", "report", "done",
)

# Contract section 6: which phases each mode runs, in order.
MODEPHASES: dict[str, tuple[str, ...]] = {
    "full": PHASES[:-1],
    "observe": ("recover", "reconcile", "observe", "report"),
    "triage": ("recover", "reconcile", "observe", "triage", "report"),
    "verify": ("recover", "verify", "reobserve", "report"),
    "retro": ("recover", "retro", "report"),
}

# Work states in which a debt is already being worked and must not be queued
# again, and the states that hold a debt out of re-dispatch until something
# outside the runner (a human, a merge, a re-observation) moves it.
ACTIVEWORK = ("queued", "building", "proposed", "verified")
HELDWORK = ("escalated", "no_change", "landed")
OPENRUNSTATES = ("active", "awaiting-action")
TERMINALRUNSTATES = ("completed", "blocked", "failed", "abandoned")

# Lane limits live in policy (maxInFlight, maxAttempts, cooldownSeconds). This
# one is the runner's own: work that has been `building` this long without a
# verified outcome is a stuck dispatch, not a slow one. It escalates and frees
# the lane instead of holding the maxInFlight slot forever.
STUCKBUILDINGSECONDS = 24 * 3600

# One-shot campaigns (ADR-0001). The branch names the grant issue, so work done
# anywhere else can never ride the grant.
ONESHOTRUNID = re.compile(r"oneshot-[0-9a-f]{12}")
ONESHOTBRANCH = re.compile(r"dev/steward-oneshot-([1-9][0-9]*)(?:-[a-z0-9][a-z0-9-]*)?")
# The modes that dispatch, verify or land work. The others only observe and report.
ACTINGMODES = ("full", "verify")
MERGEPOLICYPATH = Path(".github/merge-authorization.json")

# The one failure a resume may look at again: the scan lock refused, so the failed step did nothing (#2770).
SCANLOCKFAILURE = "scan-lock"

RUNLEASE = "run"
# No run-retention constants live here: terminal runs are retained in full (founder
# ruling 2026-11-08; see _compact). The real ledger bound is the byte guard in ledger.py
# (decision steward-ledger-capacity-64mib-2283); archival is parked in #2287.
CONTENDEDRETRIES = 80
STATEDIRECTORY = Path(".gaia/steward/full")


class RecordRefused(FullRunError):
    """A driver-supplied outcome was refused. Input error; exit code 2."""


class UnknownRun(FullRunError):
    """The named run does not exist in the ledger."""


class LeaseLost(FullRunError):
    """This run no longer holds the `run` lease; another run owns the ledger."""


class OneShotRefused(FullRunError):
    """The one-shot route is not open to this run (policy, branch or run id)."""


def _checkpoint(name: str) -> None:
    """Named crash-injection point. A no-op in production; tests patch it."""


def _utcNow() -> datetime:
    return utcNow()


HANDOFFHEADING = "\n## Steward hand-off\n"
MAXBLOCKEDCHARS = 2000
BLOCKEDPREFIX = "BLOCKED: provenance unavailable"


def withHandoff(prompt: str, *, base: str, branch: str, diffPath: str, proofPath: str) -> str:
    """Append the full runner's output contract to a rendered dispatch prompt.

    The routing prompt states the work; this section states what the builder
    hands back and where, so mechanical verification can read it. Re-rendering
    replaces any earlier hand-off, so an adopted build points at its own run.
    """

    body = prompt.split(HANDOFFHEADING, 1)[0].rstrip("\n")
    return body + "\n" + HANDOFFHEADING + f"""
This dispatch is driven by `gaia steward full`. Hand back exactly these, and
nothing else (unless you are blocked, see the end of this section):

1. Commit the correction on branch `{branch}`, created from `{base}`. Do not
   push, open a pull request, or merge; the lead integrates after review.
2. Write the unified diff of that commit (`git diff {base}...HEAD`) to
   `{diffPath}`. If you changed nothing, write no diff and say so.
3. Write the proof transcript to `{proofPath}` as JSON in this exact shape:

   ```json
   {{"schemaVersion": "steward-proof-transcript-v1",
    "entries": [{{"contractIndex": 1, "command": "the exact command you ran",
                 "exitCode": 0, "output": "its captured output"}}]}}
   ```

   `contractIndex` is the 1-based number of the proof-contract item above that
   the entry proves. Mechanical verification rejects the build (and it costs an
   attempt) unless every item has at least one entry and every entry exited 0:

   - To prove a failure reproduces, record a command that succeeds when it
     does, e.g. `! python -m pytest tests/x.py -q`, not the bare failing run.
   - An item that asks you to state something (what you left unfixed and why)
     is one entry with command `statement`, exit code 0, and the statement as
     its output.

Both paths are relative to the Steward checkout's root. They are hand-off
slots, not part of the correction: writing them is allowed even where the
forbidden paths above cover them, and they never belong in the commit.

Independent review is not yours to obtain: Steward hands your diff and
transcript to a different agent after you report, and that step discharges the
proof item. Do not escalate because it has not happened yet, and do not write
an entry for it.

If a stop condition above really fired and you cannot do the work, do not report
"no change": that claims the finding does not reproduce. Commit nothing, write no
diff and no transcript, and report the `blocked` outcome instead:

```json
{{"blocked": {{"stopCondition": "the stop condition, quoted",
              "reason": "what you ran and what you observed"}},
 "summary": "one line"}}
```

It goes straight to the founder desk with your reason. There is no verifier and
no second attempt.
"""



def _headline(value: Any) -> Any:
    """A phase summary reduced to its scalars, with every list or map replaced by its size."""

    if not isinstance(value, Mapping):
        return value
    return {
        key: (len(item) if isinstance(item, (list, tuple, dict)) else item)
        for key, item in value.items()
    }

def _hash12(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def _git(root: Path, *args: str, timeout: float = 90.0) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k not in {"GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"}}
    env["GIT_TERMINAL_PROMPT"] = "0"
    try:
        return subprocess.run(
            ["git", "-C", str(root), *args], capture_output=True, text=True,
            env=env, timeout=timeout, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return subprocess.CompletedProcess(args, 127, "", str(exc))


@dataclass
class FullRunConfig:
    repo_root: Path
    store: Any
    integration_branch: str | None = None
    remote: str = "origin"
    push: bool = False
    trigger: str = "manual"
    agents: bool = True
    holder: str = "steward"
    # Run-scoped switch for real/interactive browser access; off unless the run asks (policy browser.interactive can also enable it).
    interactive_browser: bool = False
    # "local": this run starts the headless collector itself (the default for scheduled and founder runs).
    # "external": an earlier least-privilege job already collected and a validator accepted the artifact; this
    # run then collects nothing and evaluates only what was accepted.
    browser_collection: str = "local"
    # Seam for tests: (root, repository, headless, interactive) -> {state, reason, mode}.
    browser_collector: Callable[..., dict[str, Any]] | None = None
    lease_ttl_seconds: int = 1800
    clock: Callable[[], datetime] = _utcNow
    controller_factory: Callable[[], StewardController] | None = None
    prCoordinatorFactory: Callable[[], Any] | None = None
    # Collects a census again when it is missing or about to expire (`--refresh-census`, #2770). None: the run stays
    # offline and only judges the census files it was given.
    censusRefresher: CensusRefresher | None = None
    # Durable cross-host evidence custody (issue #2448). "git" makes every Class B boundary fail closed
    # with `BLOCKED: provenance unavailable` unless the original receipts, diff, proof and verdict are
    # durable on the shared steward/evidence ref and read back. None resolves GAIA_STEWARD_EVIDENCE.
    evidence: str | None = None
    evidence_remote: str = "origin"
    roster_decision: str | None = None
    dispatch_cap_decision: str | None = None
    # Run ID of the one-shot campaign this run works for (`gaia dev oneshot steward-plan`). Implies afk.
    oneshot: str | None = None

    def __post_init__(self) -> None:
        from gaia_cli.steward.custody import requestedMode

        if self.oneshot is not None and not ONESHOTRUNID.fullmatch(str(self.oneshot)):
            raise OneShotRefused(f"--oneshot needs a one-shot run id (oneshot-<12 hex>), not {self.oneshot!r}")

        self.evidence = requestedMode(self.evidence)
        if self.evidence == "git" and not getattr(self.store, "shared", False):
            # A local-only ledger in an ephemeral checkout would record run, lease and quiet-day state that
            # vanishes with the container and that no other agent can see. Custody never degrades to that.
            from gaia_cli.steward.custody import CustodyRefused

            raise CustodyRefused(
                "evidence custody requires the shared git-ref ledger (`--ledger git`); "
                f"a {getattr(self.store, 'transport', 'local')} ledger is not durable across containers"
            )
        self.repo_root = Path(self.repo_root).resolve()
        if self.roster_decision is None:
            self.roster_decision = os.environ.get(ROSTER_DECISION_ENV, "").strip() or None
        if self.roster_decision is not None:
            if (
                not isinstance(self.roster_decision, str)
                or not ROSTER_DECISION_PATTERN.fullmatch(self.roster_decision)
                or self.roster_decision not in CAMPAIGN_ROSTER_MODELS
            ):
                raise FullRunError(
                    f"unknown or unauthorized campaign roster decision {self.roster_decision!r}"
                )
        if self.dispatch_cap_decision is None:
            self.dispatch_cap_decision = os.environ.get(DISPATCH_CAP_DECISION_ENV, "").strip() or None
        if self.dispatch_cap_decision is not None:
            if (
                not isinstance(self.dispatch_cap_decision, str)
                or not ROSTER_DECISION_PATTERN.fullmatch(self.dispatch_cap_decision)
                or self.dispatch_cap_decision not in CAMPAIGN_DISPATCH_CAPS
            ):
                raise FullRunError(
                    f"unknown or unauthorized campaign dispatch cap decision {self.dispatch_cap_decision!r}"
                )
        if self.trigger not in {"manual", "scheduled"}:
            raise ValueError("trigger must be manual or scheduled")
        if self.browser_collection not in {"local", "external"}:
            raise ValueError("browser_collection must be local or external")
        if self.lease_ttl_seconds <= 0:
            raise ValueError("lease_ttl_seconds must be positive")


@dataclass
class RunView:
    """What a caller (human or driver) needs after any runner call."""

    runId: str | None
    mode: str | None
    status: str
    phase: str | None
    nextAction: str
    actions: list[dict[str, Any]] = field(default_factory=list)
    summary: dict[str, Any] = field(default_factory=dict)
    unresolvedWork: list[dict[str, Any]] = field(default_factory=list)
    coverageUnknown: list[str] = field(default_factory=list)
    notEvaluated: list[dict[str, Any]] = field(default_factory=list)
    holder: str | None = None
    holderPhase: str | None = None
    desk: dict[str, Any] | None = None
    ledger: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    browser: dict[str, bool] | None = None
    oneShot: dict[str, Any] | None = None
    censusRefreshes: list[dict[str, Any]] = field(default_factory=list)

    @property
    def exitCode(self) -> int:
        if self.status in {"completed", "awaiting-action"}:
            return 0
        if self.status == "blocked":
            return 3
        if self.status == "observing-existing":
            return 4
        return 1

    def to_dict(self) -> dict[str, Any]:
        data = {
            "schemaVersion": "steward-full-run-view-v1",
            "runId": self.runId,
            "mode": self.mode,
            "status": self.status,
            "phase": self.phase,
            "nextAction": self.nextAction,
            "actions": self.actions,
            "summary": self.summary,
            "unresolvedWork": self.unresolvedWork,
            "coverageUnknown": self.coverageUnknown,
            "notEvaluated": self.notEvaluated,
            "ledger": self.ledger,
        }
        if self.browser is not None:
            data["browser"] = self.browser
        if self.oneShot is not None:
            data["oneShot"] = self.oneShot
        if self.censusRefreshes:
            data["censusRefreshes"] = self.censusRefreshes
        if self.holder is not None:
            data["holder"] = self.holder
            data["holderPhase"] = self.holderPhase
        if self.desk is not None:
            data["desk"] = self.desk
        if self.error is not None:
            data["error"] = self.error
        return data


@dataclass
class StatusView:
    ledger: dict[str, Any]
    holder: str | None
    holderPhase: str | None
    holderExpiresAt: str | None
    activeRuns: list[dict[str, Any]]
    workCounts: dict[str, int]
    work: list[dict[str, Any]]
    lane: dict[str, Any] | None
    lastScheduledRunAt: str | None
    recentRuns: list[dict[str, Any]]
    desk: dict[str, Any] | None = None
    deskRunId: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "schemaVersion": "steward-full-status-v1",
            "desk": self.desk,
            "deskRunId": self.deskRunId,
            "ledger": self.ledger,
            "holder": self.holder,
            "holderPhase": self.holderPhase,
            "holderExpiresAt": self.holderExpiresAt,
            "activeRuns": self.activeRuns,
            "workCounts": self.workCounts,
            "work": self.work,
            "lane": self.lane,
            "lastScheduledRunAt": self.lastScheduledRunAt,
            "recentRuns": self.recentRuns,
        }


def agentIdentity(value: Any) -> str:
    """Canonical form of an agent id, so identity checks cannot be dodged by spelling.

    Unicode-compatibility folded, invisible format characters (zero-width
    spaces and friends) removed, whitespace stripped, case folded.
    """

    text = unicodedata.normalize("NFKC", str(value))
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Cf")
    return text.strip().casefold()


def validateAgent(outcome: Mapping[str, Any], allowed: Sequence[str], role: str) -> None:
    """Common model/effort/identity checks for any recorded agent outcome."""

    agentId = outcome.get("agentId")
    if not isinstance(agentId, str) or not agentIdentity(agentId):
        raise RecordRefused(f"{role} outcome needs a non-empty agentId")
    model = outcome.get("model")
    if model not in allowed:
        raise RecordRefused(
            f"{role} model {model!r} is not permitted; allowed models: {', '.join(allowed)}"
        )
    effort = outcome.get("effort")
    if not isinstance(effort, str) or effort.strip().lower() in BADEFFORTS:
        raise RecordRefused(
            f"{role} outcome must record an explicit thinking effort; {effort!r} is not one"
        )
    for key in ("tokensIn", "tokensOut", "costUsd"):
        value = outcome.get(key)
        if value is None:
            continue
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
            raise RecordRefused(f"{key} must be a non-negative number when supplied")


class FullRunner:
    def __init__(self, config: FullRunConfig) -> None:
        self.config = config
        self.root = config.repo_root
        self._policy: StewardPolicy | None = None
        self._controller: StewardController | None = None
        self._scans: dict[str, ScanResult] = {}
        self._censusesRead: dict[str, dict[str, Any]] = {}
        self._snapshot: dict[str, Any] | None = None
        self._telemetry = LedgerTelemetry(self.root, transport=config.store.transport, clock=config.clock)
        self._handlers: dict[str, Callable[[str], bool]] = {
            "reconcile": self._phaseReconcile,
            "observe": self._phaseObserve,
            "triage": self._phaseTriage,
            "class_a": self._phaseClassA,
            "class_b": self._phaseClassB,
            "verify": self._phaseVerify,
            "reobserve": self._phaseReobserve,
            "retro": self._phaseRetro,
            "report": self._phaseReport,
        }

    # ------------------------------------------------------------------
    # small helpers
    # ------------------------------------------------------------------

    def _now(self) -> str:
        return formatTime(self.config.clock())

    def _custody(self) -> Any:
        """The evidence custody for this run, or None when it was not requested. Never a silent downgrade."""

        if self.config.evidence != "git":
            return None
        from gaia_cli.steward.custody import Custody

        return Custody.open(self.root, self.config.evidence_remote)

    def _policyLoaded(self) -> StewardPolicy:
        if self._policy is None:
            self._policy = StewardPolicy.load(self.root)
        return self._policy

    def _controllerInstance(self) -> StewardController:
        if self._controller is None:
            factory = self.config.controller_factory or StewardController
            self._controller = factory()
        return self._controller

    def _update(self, mutate: Callable[[dict[str, Any]], Any], message: str = "steward full",
                runId: str | None = None) -> Any:
        try:
            result, _version = update(
                self.config.store, mutate, retries=CONTENDEDRETRIES,
                clock=self.config.clock, message=message,
                observe=lambda batch: self._telemetry.record(batch, operation=operationOf(message), runId=runId),
            )
        finally:
            self._forget()
        return result

    def _load(self) -> dict[str, Any]:
        """The ledger as the current decision sees it. Read only; never change what this returns.

        One decision reads the ledger once. Every read up to the runner's next
        write returns that same snapshot, so an append by another process cannot
        put two ledger states into one decision. A write, or `_forget`, ends the
        decision; the write itself is checked again against the document it lands on.
        """

        if self._snapshot is None:
            self._snapshot, _version = readLedger(
                self.config.store, observe=lambda batch: self._telemetry.record(batch, operation="read"))
        return self._snapshot

    def _forget(self) -> None:
        """Start a new decision: the next read goes to the ledger."""

        self._snapshot = None

    def _runIn(self, runId: str) -> tuple[dict[str, Any], dict[str, Any]]:
        """The ledger and this run in it, from one snapshot."""

        doc = self._load()
        run = doc["runs"].get(runId)
        if run is None:
            raise UnknownRun(f"unknown run {runId}")
        return doc, run

    def _ledgerInfo(self, version: str | None = None) -> dict[str, Any]:
        info: dict[str, Any] = {
            "transport": self.config.store.transport,
            "shared": bool(self.config.store.shared),
        }
        if not info["shared"]:
            info["warning"] = "ledger_local_only"
        return info

    def _runDirectory(self, runId: str) -> Path:
        path = self.root / STATEDIRECTORY / runId
        ensure_local_state_path(self.root, self.root / ".gaia/steward", path)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _relative(self, path: Path) -> str:
        try:
            return path.resolve().relative_to(self.root).as_posix()
        except ValueError:
            return str(path)

    def _resolvePath(self, value: str) -> Path:
        path = Path(value)
        return path if path.is_absolute() else self.root / path

    def _git(self, *args: str) -> subprocess.CompletedProcess:
        return _git(self.root, *args)

    def _mutateRun(
        self, runId: str, apply: Callable[[dict[str, Any], dict[str, Any]], Any], *,
        holdsLease: bool = True, message: str = "steward full",
    ) -> Any:
        """Apply `apply(doc, run)` as one compare-and-swap commit.

        When `holdsLease`, the commit also renews the run lease and refuses to
        proceed if another run holds it: a run that lost its lease must stop,
        not keep writing over the run that replaced it.
        """

        def mutate(doc: dict[str, Any]) -> Any:
            run = doc["runs"].get(runId)
            if run is None:
                raise UnknownRun(f"unknown run {runId}")
            if holdsLease:
                now = self._now()
                held = leaseHolder(doc, RUNLEASE, now)
                if run["status"] == "abandoned" or (held is not None and held != runId):
                    raise LeaseLost(f"run {runId} no longer holds the run lease")
                acquire_lease(doc, RUNLEASE, runId, now, self.config.lease_ttl_seconds)
            return apply(doc, run)

        return self._update(mutate, message, runId)

    def _loadRun(self, runId: str) -> dict[str, Any]:
        return self._runIn(runId)[1]

    def _allowedModels(self, role: str, run: Mapping[str, Any] | None = None) -> tuple[str, ...]:
        return allowedModels(self.config, role, run)

    def _effectiveDispatchCaps(
        self, policy: StewardPolicy, run: Mapping[str, Any] | None = None,
    ) -> tuple[int, LanePolicy]:
        return effectiveDispatchCaps(self.config, policy, run)

    def _validateRunCampaignDecisions(
        self, run: Mapping[str, Any] | None = None, policy: StewardPolicy | None = None,
    ) -> None:
        """Validate both campaign roster and dispatch-cap decisions for a run."""
        self._allowedModels("builder", run)
        self._effectiveDispatchCaps(policy or self._policyLoaded(), run)

    def _oneShotRecord(self, campaignRunId: str, mode: str, branch: str | None) -> dict[str, Any]:
        """What a one-shot run records about its campaign, or a refusal.

        Reads only the checkout: the merge policy must carry the Steward profile
        with the route switched on, and a run that can act must work on one of the
        grant's own branches. The grant itself is judged by the merge gate at
        landing time, never here.
        """

        name, version = STEWARDPROFILE
        try:
            policy = json.loads((self.root / MERGEPOLICYPATH).read_text(encoding="utf-8"))
            oneShot = policy["oneShot"]
            enabled, profile = oneShot["enabled"], oneShot["profiles"].get(name)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            raise OneShotRefused(f"cannot read the one-shot policy from {MERGEPOLICYPATH}: {type(exc).__name__}") from exc
        if enabled is not True:
            raise OneShotRefused(f"the one-shot route is switched off (oneShot.enabled in {MERGEPOLICYPATH})")
        if not isinstance(profile, dict) or profile.get("version") != version:
            raise OneShotRefused(f"{MERGEPOLICYPATH} has no one-shot profile {name}@{version}")
        match = ONESHOTBRANCH.fullmatch(branch or "")
        if match is None and mode in ACTINGMODES:
            raise OneShotRefused(
                f"a one-shot {mode} run works on dev/steward-oneshot-<grant issue> or "
                f"dev/steward-oneshot-<grant issue>-<topic>, not {branch!r}; "
                f"`gaia dev oneshot branch {campaignRunId}` prints the name for --integration-branch"
            )
        return {"runId": campaignRunId, "grantIssue": int(match.group(1)) if match else None,
                "profile": f"{name}@{version}"}

    @staticmethod
    def _completedText(run: Mapping[str, Any]) -> str:
        """What is left once a run completed. A one-shot run still has to land."""

        oneShot = run.get("oneShot")
        if not oneShot or run.get("mode") not in ACTINGMODES:
            return "nothing further for this run"
        return (
            f"the run is complete but nothing is on main yet, and this run grants no merge authority. Open the pull "
            f"request from {run.get('integrationBranch')} with the trailers from `gaia dev oneshot trailers "
            f"{oneShot['runId']}`, have its exact head reviewed independently, then land it with "
            f"`gaia dev oneshot land <PR>` under grant issue #{oneShot['grantIssue']}"
        )

    # ------------------------------------------------------------------
    # public API
    # ------------------------------------------------------------------

    def start(
        self, mode: str, *, routine: int | None = None, debt: str | None = None, afk: bool = False,
    ) -> RunView:
        if mode not in MODEPHASES:
            raise FullRunError(f"unknown mode {mode!r}; choose from {', '.join(MODEPHASES)}")
        if routine is not None and not 1 <= int(routine) <= 19:
            raise FullRunError("routine must be between 1 and 19")
        self._validateRunCampaignDecisions(None)
        oneShot = None
        if self.config.oneshot is not None:
            oneShot = self._oneShotRecord(self.config.oneshot, mode, self.config.integration_branch)
        now = self._now()
        runId = f"run-{self.config.clock().astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"
        phases = MODEPHASES[mode]
        options = {
            "routine": routine, "debt": debt, "afk": bool(afk) or oneShot is not None,
            "push": bool(self.config.push), "agents": bool(self.config.agents),
            "browser": self._browserSetting(),
        }

        def mutate(doc: dict[str, Any]) -> dict[str, Any]:
            held = leaseHolder(doc, RUNLEASE, now)
            if held is not None:
                other = doc["runs"].get(held, {})
                return {
                    "existing": True, "holder": held, "phase": other.get("phase"),
                    "expiresAt": doc["leases"][RUNLEASE]["expiresAt"],
                }
            for other in doc["runs"].values():
                if other.get("status") in OPENRUNSTATES:
                    other["status"] = "abandoned"
                    other["abandonedAt"] = now
                    other["abandonedBy"] = runId
                    other["nextAction"] = "abandoned: lease expired; its unfinished work was adopted"
                    # Its pending actions belong to a run that no longer exists. The adopting run
                    # re-offers whatever is still needed under its own step ids, so an outcome
                    # recorded against the old step must be refused, not applied to newer work.
                    for action in other.get("actions", []):
                        if action["status"] == "pending":
                            action["status"] = "superseded"
                            action["supersededAt"] = now
                            action["supersededBy"] = runId
            unresolved = [
                {"debtId": item["debtId"], "state": item["state"], "previousRun": item.get("runId")}
                for item in sorted(doc["work"].values(), key=lambda value: value["debtId"])
                if item["state"] in ACTIVEWORK
            ]
            for entry in unresolved:
                doc["work"][entry["debtId"]]["adoptedBy"] = runId
            self._compact(doc)
            # A monotonic sequence orders runs: the store is written with sorted keys, and two runs can share a start second.
            sequence = 1 + max((int(r.get("sequence", 0)) for r in doc["runs"].values()), default=0)
            runEntry: dict[str, Any] = {
                "runId": runId, "mode": mode, "trigger": self.config.trigger, "sequence": sequence,
                "actor": self.config.holder, "startedAt": now, "finishedAt": None,
                "sourceHead": None, "integrationBranch": self.config.integration_branch,
                "integrationHead": None, "phase": phases[1], "status": "active",
                "options": options,
                "steps": [{"stepId": "phase:recover", "kind": "phase", "status": "done", "at": now}],
                "actions": [], "phases": {},
                "agentAssignments": [], "leases": [{"key": RUNLEASE, "holder": runId, "acquiredAt": now}],
                "branches": [], "pullRequests": [], "proofArtifacts": [], "ciResults": [],
                "receipts": [], "decisions": [], "unresolvedWork": unresolved,
                "modelIds": [], "thinkingEfforts": [], "tokensIn": 0, "tokensOut": 0, "costUsd": 0.0,
                "mutated": False, "nextAction": "",
            }
            if self.config.roster_decision is not None:
                runEntry["rosterDecision"] = self.config.roster_decision
            if self.config.dispatch_cap_decision is not None:
                runEntry["dispatchCapDecision"] = self.config.dispatch_cap_decision
            if oneShot is not None:
                runEntry["oneShot"] = oneShot
            doc["runs"][runId] = runEntry
            acquire_lease(doc, RUNLEASE, runId, now, self.config.lease_ttl_seconds)
            return {"existing": False, "unresolved": len(unresolved)}

        outcome = self._update(mutate, "steward full start", runId)
        if outcome["existing"]:
            return RunView(
                runId=None, mode=mode, status="observing-existing", phase=None,
                holder=outcome["holder"], holderPhase=outcome["phase"],
                nextAction=(
                    f"run {outcome['holder']} (phase {outcome['phase']}) holds the run lease until "
                    f"{outcome['expiresAt']}; nothing was started. Watch it with "
                    "`gaia steward full status`, or resume it with "
                    f"`gaia steward full run --resume {outcome['holder']}` if it is yours."
                ),
                ledger=self._ledgerInfo(),
            )
        return self.advance(runId)

    def _scanLock(self) -> tuple[Path, LockState]:
        lock = self.root / self._policyLoaded().state_directory / LOCKNAME
        return lock, lockState(lock)

    @staticmethod
    def _stoppedByScanLock(run: Mapping[str, Any]) -> bool:
        """Whether a failed run failed on the scan lock and on nothing else.

        New runs record the cause. A run that failed before the cause was recorded
        is recognised only by the exact text the lock itself raised.
        """

        if run["status"] != "failed":
            return False
        failure = run.get("failure")
        if failure is not None:
            return isinstance(failure, dict) and failure.get("kind") == SCANLOCKFAILURE
        return str(run.get("error") or "").startswith(f"StateError: {MESSAGEPREFIX}")

    @staticmethod
    def _reopen(run: dict[str, Any], now: str) -> None:
        """Continue a run the scan lock stopped. The failure is kept beside the recovery, never erased."""

        run.setdefault("recoveries", []).append({
            "cause": SCANLOCKFAILURE, "phase": run["phase"], "error": run.get("error"),
            "failedAt": run.get("finishedAt"), "resumedAt": now,
        })
        run.pop("failure", None)
        # A run that had already reported was waiting for its driver; every other phase is simply run again.
        run.update(status="awaiting-action" if run["phase"] == "done" else "active",
                   error=None, finishedAt=None, nextAction="")

    def resume(self, runId: str) -> RunView:
        now = self._now()
        lockPath, lock = self._scanLock()

        def mutate(doc: dict[str, Any]) -> dict[str, Any]:
            run = doc["runs"].get(runId)
            if run is None:
                raise UnknownRun(f"unknown run {runId}")
            recorded = run.get("oneShot")
            if self.config.oneshot is not None and self.config.oneshot != (recorded or {}).get("runId"):
                raise OneShotRefused(
                    f"run {runId} was started with --oneshot {(recorded or {}).get('runId')!r}; "
                    f"refusing to resume it with {self.config.oneshot!r}"
                )
            reopening = self._stoppedByScanLock(run)
            if run["status"] not in OPENRUNSTATES and not reopening:
                return {"state": run["status"]}
            if reopening:
                newer = [other["runId"] for other in doc["runs"].values()
                         if other["mode"] in ACTINGMODES and int(other.get("sequence", 0)) > int(run.get("sequence", 0))]
                if newer:
                    # A newer run adopted whatever this one left open. Two runs must never drive the same work.
                    return {"state": "failed", "nextAction": (
                        f"run {runId} stopped on the scan lock and a newer run ({sorted(newer)[-1]}) has started since "
                        "and owns the open work; resume that one or start a new run")}
                if lock.present and not lock.reclaimable:
                    return {"state": "failed", "nextAction": refusal(lockPath, lock)}
            if recorded is not None:
                self._oneShotRecord(recorded["runId"], run["mode"], run["integrationBranch"])
            requested = self.config.integration_branch
            if requested is not None and requested != run["integrationBranch"]:
                raise FullRunError(
                    f"run {runId} was started with integration branch {run['integrationBranch']!r}; "
                    f"refusing to resume it with {requested!r}. Resume without --integration-branch "
                    "to use the recorded one, or start a new run."
                )
            self._validateRunCampaignDecisions(run)
            held = leaseHolder(doc, RUNLEASE, now)
            if held is not None and held != runId:
                other = doc["runs"].get(held, {})
                return {"state": "other", "holder": held, "phase": other.get("phase")}
            if reopening:
                self._reopen(run, now)
            acquire_lease(doc, RUNLEASE, runId, now, self.config.lease_ttl_seconds)
            return {"state": "acquired"}

        outcome = self._update(mutate, "steward full resume", runId)
        if outcome["state"] == "acquired":
            return self.advance(runId)
        if outcome["state"] == "other":
            return RunView(
                runId=runId, mode=None, status="observing-existing", phase=None,
                holder=outcome["holder"], holderPhase=outcome["phase"],
                nextAction=f"run {outcome['holder']} holds the run lease; {runId} cannot be resumed until it ends",
                ledger=self._ledgerInfo(),
            )
        view = self._view(self._load(), runId)
        view.nextAction = outcome.get("nextAction", view.nextAction)
        return view

    def advance(self, runId: str) -> RunView:
        """Run phases from the recorded phase until done or a driver is needed."""

        while True:
            self._forget()
            run = self._loadRun(runId)
            if run["status"] not in OPENRUNSTATES:
                break
            self._validateRunCampaignDecisions(run)
            try:
                self._supersede(runId)
                if run["phase"] in OBSERVINGPHASES:
                    self._refreshCensuses(runId, run["phase"])
                self._recoverLostPackets(runId)
                run = self._loadRun(runId)
                if run["phase"] == "done" and run["status"] == "awaiting-action":
                    self._settleDone(runId)
                    break
                if run["phase"] == "done":
                    break
                handler = self._handlers.get(run["phase"])
                if handler is None:
                    raise FullRunError(f"run {runId} is at unknown phase {run['phase']!r}")
                if run["status"] != "active":
                    self._setStatus(runId, "active", "")
                _checkpoint(f"phase:{run['phase']}")
                if not handler(runId):
                    self._markAwaiting(runId)
                    break
            except LeaseLost as exc:
                doc = self._load()
                view = self._view(doc, runId)
                view.status = "abandoned"
                view.error = str(exc)
                view.nextAction = "this run lost the run lease; start a new run"
                return view
            except (LedgerConflict, LedgerUnavailable, CampaignAuthorizationError):
                raise
            except Exception as exc:  # noqa: BLE001 - a failing phase fails the run, loudly
                self._failRun(runId, f"{type(exc).__name__}: {exc}",
                              kind=SCANLOCKFAILURE if isinstance(exc, ScanLockHeld) else None)
                break
        return self._view(self._load(), runId)

    def _recoverLostPackets(self, runId: str) -> None:
        """Give every pending build a task packet that exists on disk.

        The packet lives in ignored `.gaia/`, so a fresh checkout loses it while the
        ledger still says "awaiting-action". Re-render it from the live debt; when the
        debt is no longer routable the action is superseded and its work released, so
        a lost packet is never an indefinite block.
        """

        from gaia_cli.steward.routing import RoutingError, _is_scan_fresh, render_dispatch_prompt

        run = self._loadRun(runId)
        lost = [a for a in self._pending(run, "agent.build")
                if not (self.root / str(a["params"].get("promptPath", ""))).is_file()]
        if not lost:
            return
        if self.config.evidence == "git":
            self._recoverFromCustody(runId, lost)
            return
        now = self._now()
        rendered: dict[str, str | None] = {}
        policy = self._policyLoaded()
        controller = self._controllerInstance()
        active_scan = controller.scan(self.root)
        self._hold(runId, active_scan)
        for action in lost:
            if not _is_scan_fresh(active_scan, self.root, policy=policy, controller=controller):
                active_scan = controller.scan(self.root)
                self._hold(runId, active_scan)
            try:
                result, text = render_dispatch_prompt(
                    self.root, action["debtId"], controller=controller, policy=policy, scan=active_scan
                )
                active_scan = result.scan
                self._hold(runId, active_scan)
            except RoutingError:
                text = None
            rendered[action["stepId"]] = text
        for action in lost:
            text = rendered[action["stepId"]]
            if text is None:
                continue
            params = action["params"]
            path = self._resolvePath(params["promptPath"])
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(withHandoff(text, base=params["base"], branch=params["branch"], **params["outputs"]),
                            encoding="utf-8")

        def apply(doc: dict[str, Any], record: dict[str, Any]) -> None:
            for action in record["actions"]:
                if action["status"] != "pending" or action["stepId"] not in rendered:
                    continue
                item = doc["work"].get(action["debtId"])
                if rendered[action["stepId"]] is not None:
                    action["recoveredAt"] = now
                    continue
                action["status"] = "superseded"
                action["supersededAt"] = now
                for step in record["steps"]:
                    if step["stepId"] == action["stepId"]:
                        step["status"] = "done"
                if item is not None and item["state"] == "building" and not item.get("build"):
                    self._note(item, now, "task packet lost and the debt is no longer routable; the next run reconciles it")

        self._mutateRun(runId, apply, message="steward full recover packets")

    def _recoverFromCustody(self, runId: str, lost: list[dict[str, Any]]) -> None:
        """Restore lost builder prompts from the ORIGINAL authenticated dispatch, never from a new one.

        With custody on, the envelope a builder works under is the one that was
        durably recorded when the work was dispatched. Re-rendering would run the
        current policy and scan, possibly minting a different envelope than the
        ledger and the verifier hold. If the original cannot be authenticated the
        action stays pending and the run is reported blocked; nothing is superseded,
        re-dispatched or substituted.
        """

        from gaia_cli.steward.custody import CustodyError, CustodyRefused
        from gaia_cli.steward.custody_ops import originalPrompt

        now = self._now()
        restored: dict[str, str] = {}
        blocked: dict[str, str] = {}
        work = self._load()["work"]
        for action in lost:
            debtId = action["debtId"]
            pointer = (work.get(debtId) or {}).get("evidence") or {}
            try:
                if not pointer.get("dispatchBundle"):
                    raise CustodyRefused(f"work for {debtId} has no durable dispatch bundle")
                restored[action["stepId"]] = originalPrompt(
                    self._custody(), debtId, dispatchBundle=pointer["dispatchBundle"],
                    dispatchId=action["params"]["dispatchId"],
                )
            except CustodyError as exc:
                blocked[action["stepId"]] = exc.blocked()
        for action in lost:
            text = restored.get(action["stepId"])
            if text is None:
                continue
            params = action["params"]
            path = self._resolvePath(params["promptPath"])
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(withHandoff(text, base=params["base"], branch=params["branch"], **params["outputs"]),
                            encoding="utf-8")

        def apply(_doc: dict[str, Any], record: dict[str, Any]) -> None:
            for action in record["actions"]:
                if action["status"] != "pending":
                    continue
                if action["stepId"] in restored:
                    action["recoveredAt"] = now
                    action["promptSource"] = "custody"
                    action.pop("recoveryBlocked", None)
                elif action["stepId"] in blocked:
                    action["recoveryBlocked"] = blocked[action["stepId"]]
            stillBlocked = [a["recoveryBlocked"] for a in record["actions"]
                            if a["status"] == "pending" and a.get("recoveryBlocked")]
            if stillBlocked:
                # The run keeps its lease and its pending work: after the transport is repaired, `resume` restores
                # the prompt. The operator sees the block instead of a pending action nobody can perform.
                record["provenanceBlocked"] = stillBlocked[0]
                record["nextAction"] = (
                    f"{stillBlocked[0]}. The builder prompt for pending work cannot be restored from its original "
                    f"dispatch; repair the shared steward/evidence transport, then `gaia steward full run --resume {runId}`. "
                    "Nothing was re-dispatched and nothing will be."
                )
            elif record.get("provenanceBlocked") and str(record.get("nextAction", "")).startswith(BLOCKEDPREFIX):
                record.pop("provenanceBlocked", None)
                pending = self._pending(record)
                record["nextAction"] = (
                    f"perform {len(pending)} pending action(s) ({', '.join(sorted({a['type'] for a in pending}))}), "
                    f"record each with `gaia steward full record {runId} <stepId> --input FILE`, then "
                    f"`gaia steward full run --resume {runId}`"
                )

        self._mutateRun(runId, apply, message="steward full recover packets from custody")

    def abandon(self, runId: str, reason: str) -> RunView:
        """Operator disposition: end an open run with an auditable reason.

        Pending actions are superseded and unbuilt work stays `building`, so the next
        run adopts it from the ledger instead of waiting out the lease.
        """

        if not str(reason).strip():
            raise FullRunError("abandon needs a reason; the ledger keeps it as the audit record")
        now = self._now()

        def apply(doc: dict[str, Any], run: dict[str, Any]) -> None:
            if run["status"] not in OPENRUNSTATES:
                raise FullRunError(f"run {runId} is already {run['status']}; only an open run can be abandoned")
            for action in run["actions"]:
                if action["status"] == "pending":
                    action["status"] = "superseded"
                    action["supersededAt"] = now
                    for step in run["steps"]:
                        if step["stepId"] == action["stepId"]:
                            step["status"] = "done"
                item = doc["work"].get(action["debtId"])
                if item is not None and item["state"] == "building" and not item.get("build"):
                    # Stays `building`: the next run adopts it and re-emits the build.
                    self._note(item, now, f"run {runId} abandoned by operator: {reason}")
            run["status"] = "abandoned"
            run["abandonedAt"] = now
            run["abandonedBy"] = f"operator:{self.config.holder}"
            run["abandonReason"] = str(reason).strip()
            run["finishedAt"] = now
            run["nextAction"] = f"abandoned by operator: {str(reason).strip()}"
            if leaseHolder(doc, RUNLEASE, now) == runId:
                release_lease(doc, RUNLEASE, runId)

        self._mutateRun(runId, apply, holdsLease=False, message="steward full abandon")
        return self._view(self._load(), runId)

    def _supersede(self, runId: str) -> None:
        """Retire pending actions whose work moved on without them.

        An adopted run re-offers an abandoned run's action; if the driver's
        outcome then arrives against the old step, the new run's copy is stale
        and must not hold the run open or be performed twice.
        """

        now = self._now()

        def apply(doc: dict[str, Any], run: dict[str, Any]) -> None:
            for action in run["actions"]:
                if action["status"] != "pending":
                    continue
                if action["type"] == CLOSEACTION:
                    # A closure has no work item to move on; it stays pending until its driver records it.
                    continue
                item = doc["work"].get(action["debtId"])
                params = action["params"]
                stale = False
                if item is None:
                    stale = True
                elif action["type"] == "agent.build":
                    built = item.get("build") or {}
                    stale = (item["state"] != "building" or built.get("dispatchId") == params["dispatchId"]
                             or item.get("attempt") != params.get("attempt"))
                elif action["type"] == "agent.verify":
                    judged = (item.get("verification") or {}).get("stage") == "judged"
                    stale = (item["state"] != "building" or judged or not item.get("build")
                             or item.get("attempt") != params.get("attempt"))
                elif action["type"] == "lead.integrate":
                    stale = item["state"] != "verified" or item.get("attempt") != params.get("attempt")
                elif action["type"] == "forge.open_pr":
                    stale = bool(item.get("pullRequest")) or item["state"] != "proposed"
                if stale:
                    action["status"] = "superseded"
                    action["supersededAt"] = now
                    for step in run["steps"]:
                        if step["stepId"] == action["stepId"]:
                            step["status"] = "done"

        self._mutateRun(runId, apply, message="steward full supersede")

    def _settleDone(self, runId: str) -> None:
        """A finished run that was waiting on the driver completes once nothing is pending."""

        now = self._now()
        # Writes switched off (or a rule disabled) since the closures were emitted: the runner ends them here (B7 D3).
        self._cancelClosuresWhenDisabled(runId)
        current = self._loadRun(runId)
        if current["status"] == "awaiting-action" and not self._pending(current):
            # The desk needs a scan. Take it now, so that building the desk below costs no scan inside the write. The
            # driver may have needed hours for its last action, so the censuses are looked at again as before any phase.
            self._refreshCensuses(runId, "done")
            self._scanFor(runId)

        def apply(doc: dict[str, Any], run: dict[str, Any]) -> None:
            if run["status"] != "awaiting-action" or self._pending(run):
                return
            # The driver's outcomes changed what the founder should see (an escalation, a landing). The desk is built
            # from the very document it is stored in, never from an earlier read.
            coverage = self._coverageOf(self._heldScan(runId))
            run["phases"]["report"] = coverage
            run["desk"] = self._buildDesk(runId, doc, run, now, coverage)
            if run.get("deferred"):
                # Deferred verification is never "nothing further": stay awaiting-action, but do
                # not hold the lease for work no driver can finish.
                release_lease(doc, RUNLEASE, runId)
                return
            if coverage["coverageUnknown"]:
                # Every action is recorded, but the last look at the repository was partly blind. That is not a finished
                # run and not a failed one either: the next resume looks again.
                run["nextAction"] = (
                    f"every action is recorded, but sensor coverage is unknown ({', '.join(coverage['coverageUnknown'])}), "
                    f"so the run is not finished. Restore the sensor's input, then `gaia steward full run --resume {runId}`; "
                    "with --refresh-census the runner collects an expired census itself")
                release_lease(doc, RUNLEASE, runId)
                return
            run["status"] = "completed"
            run["finishedAt"] = now
            run["nextAction"] = self._completedText(run)
            release_lease(doc, RUNLEASE, runId)

        self._mutateRun(runId, apply, message="steward full settle")

    def _setStatus(self, runId: str, status: str, nextAction: str) -> None:
        def apply(doc: dict[str, Any], run: dict[str, Any]) -> None:
            if run["status"] in OPENRUNSTATES:
                run["status"] = status
                run["nextAction"] = nextAction

        self._mutateRun(runId, apply, message=f"steward full {status}")

    def _markAwaiting(self, runId: str) -> None:
        now = self._now()

        def apply(doc: dict[str, Any], run: dict[str, Any]) -> None:
            pending = self._pending(run)
            if not pending or run["status"] not in OPENRUNSTATES:
                return
            text = (
                f"perform {len(pending)} pending action(s) ({', '.join(sorted({a['type'] for a in pending}))}), "
                f"record each with `gaia steward full record {runId} <stepId> --input FILE`, then "
                f"`gaia steward full run --resume {runId}`"
            )
            stuck = [a["recoveryBlocked"] for a in pending if a.get("recoveryBlocked")]
            if stuck:
                # A pending build whose original prompt could not be restored is not performable; say so plainly.
                text = (
                    f"{stuck[0]}. The builder prompt for pending work cannot be restored from its original dispatch; "
                    f"repair the shared steward/evidence transport, then `gaia steward full run --resume {runId}`. "
                    "Nothing was re-dispatched and nothing will be."
                )
            run["status"] = "awaiting-action"
            run["nextAction"] = text
            if runId in self._scans:
                # The run stops before `report`, but the person still deserves the desk as of now.
                run["desk"] = self._buildDesk(runId, doc, run, now, self._coverageOf(self._scans[runId]))

        self._mutateRun(runId, apply, message="steward full awaiting-action")

    @staticmethod
    def _observationOf(run: Mapping[str, Any]) -> dict[str, Any]:
        """What the run saw when it last looked. ``report`` describes the scan its desk is built from."""

        phases = run["phases"]
        for name in ("report", "reobserve", "observe"):
            if name in phases:
                return phases[name]
        retro = phases.get("retro")
        if retro:
            return {"coverageUnknown": retro.get("unknown", []), "notEvaluated": retro.get("notEvaluated", []),
                    "partialCoverage": retro.get("partiallyCovered", [])}
        return {}

    def _reconcileDesk(self, desk: dict[str, Any]) -> dict[str, Any]:
        """Drop stored record decisions that the checkout no longer holds open.

        The desk is a snapshot taken when its run last built it; a founder ruling
        recorded since (status "decided", or the record removed) must not keep
        surfacing as pending until some later run happens to rebuild it.
        """

        from gaia_cli.steward.desk import load_decision_records

        openIds = {r.get("id") for r in load_decision_records(self.root) if r.get("status") == "open"}
        kept = [d for d in desk.get("decisions", [])
                if d.get("source") != "decision-record" or d.get("decisionId") in openIds]
        retired = [d["decisionId"] for d in desk.get("decisions", []) if d not in kept]
        desk["decisions"] = kept
        if retired:
            desk["retiredFromSnapshot"] = retired
        return desk

    def status(self) -> StatusView:
        # Read-only: it takes its own snapshot and records no telemetry.
        doc, _version = self.config.store.load()
        now = self._now()
        held = leaseHolder(doc, RUNLEASE, now)
        holderRun = doc["runs"].get(held, {}) if held else {}
        counts: dict[str, int] = {}
        for item in doc["work"].values():
            counts[item["state"]] = counts.get(item["state"], 0) + 1
        runs = sorted(doc["runs"].values(), key=lambda value: value["startedAt"], reverse=True)
        scheduled = [r["startedAt"] for r in runs if r.get("trigger") == "scheduled" and r.get("status") != "abandoned"]
        latestDesk = next((r for r in runs if r.get("desk") is not None), None)
        targetRun = doc["runs"].get(held) if held and held in doc["runs"] else latestDesk
        lane = None
        try:
            policy = self._policyLoaded()
            lanePolicy = policy.lane
            if targetRun is not None:
                try:
                    _, lanePolicy = self._effectiveDispatchCaps(policy, targetRun)
                except FullRunError:
                    lanePolicy = policy.lane
            lane = load_lane(doc["lane"], lanePolicy).summary()
        except Exception:  # noqa: BLE001 - status is read-only and must not fail on policy
            lane = None
        return StatusView(
            desk=self._reconcileDesk(copy.deepcopy(latestDesk["desk"])) if latestDesk else None,
            deskRunId=latestDesk["runId"] if latestDesk else None,
            ledger=self._ledgerInfo(),
            holder=held,
            holderPhase=holderRun.get("phase"),
            holderExpiresAt=doc["leases"][RUNLEASE]["expiresAt"] if held else None,
            activeRuns=[
                {"runId": r["runId"], "mode": r["mode"], "phase": r["phase"], "status": r["status"],
                 **({"oneShot": r["oneShot"]} if r.get("oneShot") else {})}
                for r in runs if r["status"] in OPENRUNSTATES
            ],
            workCounts=dict(sorted(counts.items())),
            work=[
                {"debtId": i["debtId"], "state": i["state"], "authority": i.get("authority"),
                 "branch": i.get("branch"), "runId": i.get("runId")}
                for i in sorted(doc["work"].values(), key=lambda value: value["debtId"])
            ],
            lane=lane,
            lastScheduledRunAt=max(scheduled) if scheduled else None,
            recentRuns=[
                {"runId": r["runId"], "mode": r["mode"], "status": r["status"], "startedAt": r["startedAt"],
                 "readyWritesDisabled": (r.get("issueBacklog") or {}).get("readyWritesDisabled"),
                 **({"oneShot": r["oneShot"]} if r.get("oneShot") else {})}
                for r in runs[:10]
            ],
        )

    # ------------------------------------------------------------------
    # reverify_escalated(): founder-ruled reverification under ruling 1
    # ------------------------------------------------------------------

    def reverify_escalated(
        self,
        runId: str,
        item_ids: Sequence[str] = (),
        ruling: str = "steward-verification-reverify-2283",
        by: str = "lead",
        reason: str = "founder-ruled reverification under ruling 1",
    ) -> dict[str, Any]:
        """Reverify escalated Class B work items under a founder decision ruling.

        Validates the decision record via desk._check_record, strictly enforces
        authorization, verifies that items are escalated with existing diff/proof
        artifacts, preserves append-only history without resetting attempts,
        re-runs mechanical verification with attribution, and emits fresh
        agent.verify actions for independent verifiers.
        """
        from gaia_cli.steward.models import DispatchPacket
        from gaia_cli.steward.prompt import render_verifier_prompt
        from gaia_cli.steward.routing import (
            CoverageDeferred,
            _dispatch_receipt_for,
            render_verification,
        )

        authorization = reverifyAuthorization(self.root, ruling)
        ruling = authorization.ruling

        self._forget()
        doc = self._load()
        run = doc["runs"].get(runId)
        if run is None:
            raise UnknownRun(f"unknown run {runId}")
        self._validateRunCampaignDecisions(run)

        target_debt_ids: list[str] = []
        if item_ids:
            for req in item_ids:
                matched_debt_id: str | None = None
                if req in doc["work"]:
                    matched_debt_id = req
                else:
                    for d_id in doc["work"]:
                        if _hash12(d_id) == req:
                            matched_debt_id = d_id
                            break
                if not (authorization.covers(req) or (matched_debt_id is not None and authorization.coversDebt(matched_debt_id))):
                    raise FullRunError(f"item {req!r} is not authorized by decision record {ruling}")
                if matched_debt_id is None:
                    raise FullRunError(f"work item {req!r} does not exist in run {runId}")
                if not authorization.coversRun(matched_debt_id, runId):
                    raise FullRunError(f"item {req!r} is not authorized for run {runId} by decision record {ruling}")
                target_debt_ids.append(matched_debt_id)
        else:
            target_debt_ids = [
                d_id
                for d_id, w in doc["work"].items()
                if authorization.coversRun(d_id, runId)
                and w.get("runId") == runId
                and w.get("state") == "escalated"
            ]
            if not target_debt_ids:
                raise FullRunError(
                    f"no escalated work items authorized by {ruling} found in run {runId}"
                )

        def runner_baseline(item: dict[str, Any]) -> dict[str, str | None]:
            """The integration head the runner recorded for the run that dispatched this work.

            Only Steward's own ledger is consulted: the one run whose agent.build action carries
            this dispatch id at the attempt the stored build was recorded for (a dispatch id is
            stable across re-dispatch, so the attempt disambiguates). Its recorded
            integrationHead and integrationBranch go to routing, which authenticates them
            (ancestry and before-image hashes) or fails closed.
            """
            build = item.get("build") or {}
            dispatch = item.get("dispatchId") or build.get("dispatchId")
            attempt = build.get("attempt", item.get("attempt"))
            owners = [
                other for other in doc["runs"].values()
                if any(
                    a.get("type") == "agent.build"
                    and (a.get("params") or {}).get("dispatchId") == dispatch
                    and (a.get("params") or {}).get("attempt") == attempt
                    for a in other.get("actions", [])
                )
            ]
            if len(owners) != 1:
                return {"commit": None, "branchRef": None}
            owner = owners[0]
            branch = owner.get("integrationBranch")
            if item.get("baseBranch") and item.get("baseBranch") != branch:
                return {"commit": None, "branchRef": None}
            return {
                "commit": owner.get("integrationHead"),
                "branchRef": f"refs/remotes/{self.config.remote}/{branch}" if branch else None,
            }

        def ruling_consumed(work: dict[str, Any]) -> bool:
            existing = {Path(str(r)).stem for r in (work.get("consumedRulings") or []) if r}
            current = (work.get("verification") or {}).get("ruling")
            prior = {Path(str(v["ruling"])).stem for v in (work.get("priorVerifications") or []) if v.get("ruling")}
            return ruling in existing or (bool(current) and Path(str(current)).stem == ruling) or ruling in prior

        resolved_targets: list[tuple[str, dict[str, Any], Path, Path]] = []
        for debt_id in target_debt_ids:
            item = doc["work"].get(debt_id)
            if item is None:
                raise FullRunError(f"work item {debt_id} does not exist")
            if ruling_consumed(item):
                raise FullRunError(f"work item {debt_id} was already released to re-verification under ruling {ruling}; founder authorization is consumable once")
            if item.get("runId") != runId:
                raise FullRunError(
                    f"work item {debt_id} belongs to run {item.get('runId')!r}, not {runId}"
                )
            if item.get("state") != "escalated":
                raise FullRunError(
                    f"work item {debt_id} is in state {item.get('state')!r}, not 'escalated'"
                )
            dispatch_id = item.get("dispatchId") or (item.get("build") or {}).get("dispatchId")
            if not dispatch_id:
                raise FullRunError(f"work item {debt_id} is missing dispatchId; cannot identify original dispatch authorization")
            build = item.get("build")
            if not build:
                raise FullRunError(f"work item {debt_id} has no build recorded")
            diff_path_str = build.get("diffPath")
            proof_path_str = build.get("proofPath")
            if not diff_path_str or not proof_path_str:
                raise FullRunError(f"work item {debt_id} is missing diffPath or proofPath")
            diff_path = self._resolvePath(diff_path_str)
            proof_path = self._resolvePath(proof_path_str)
            if not diff_path.is_file():
                raise FullRunError(
                    f"diff file {diff_path} for work item {debt_id} does not exist"
                )
            if not proof_path.is_file():
                raise FullRunError(
                    f"proof file {proof_path} for work item {debt_id} does not exist"
                )
            resolved_targets.append((debt_id, item, diff_path, proof_path))

        policy = self._policyLoaded()
        controller = self._controllerInstance()
        receipts = self.root / policy.state_directory / policy.receipts_directory

        judged = {debt_id: item.get("build") for debt_id, item, _diff, _proof in resolved_targets}
        verifications: list[dict[str, Any]] = []
        with SharedObservation(self.root, controller) as shared:
            for debt_id, item, diff_path, proof_path in resolved_targets:
                self._refreshCensuses(runId, "reverify", holdsLease=False)
                try:
                    result, diff_text, outputs = render_verification(
                        self.root,
                        debt_id,
                        diff_path=diff_path,
                        proof_path=proof_path,
                        controller=controller,
                        dispatch_id=item.get("dispatchId") or item.get("build", {}).get("dispatchId"),
                        runner_baseline=runner_baseline(item),
                        shared=shared,
                    )
                except CoverageDeferred as exc:
                    # Nothing was judged, so the item keeps its state and the ruling; the rest still run.
                    verifications.append({"debtId": debt_id, "status": "deferred", "reason": str(exc)})
                    continue
                except Exception as exc:
                    raise FullRunError(f"verification failed for {debt_id}: {exc}") from exc

                verdict = result.artifact
                slug = _hash12(debt_id)
                if verdict.verdict == "pending":
                    dispatch_id = item.get("dispatchId") or item.get("build", {}).get("dispatchId")
                    packet = DispatchPacket.from_dict(_dispatch_receipt_for(receipts, debt_id, dispatch_id)["artifact"])
                    rule = policy.dispatch_rules[packet.rule]
                    prompt = render_verifier_prompt(
                        packet,
                        verdict,
                        prompt_guide=rule.prompt_guide,
                        diff_text=diff_text,
                        proof_outputs=outputs,
                        receipt=result.receipt.to_dict(),
                    )
                    if slug == "01bdcf8a1d9c" or debt_id == "debt:unused_import:scripts-upstream-watcher-batch-py:429ce6b217f478fe":
                        prompt += (
                            "\n\n## Founder Ruling 1 Mandate: Module API & Consumer Contract Compatibility Check\n\n"
                            "For `scripts/upstream_watcher/batch.py`, independently verify whether removing `re` breaks a genuine module API or consumer contract.\n"
                            "- Check whether any external script, test, or consumer accesses `batch.re` or expects `re` in `scripts.upstream_watcher.batch`.\n"
                            "- Retain `re` if compatibility requires it; otherwise permit the bounded repair.\n"
                            "- Stop on any remaining uncertainty.\n"
                        )
                    reverify_seq = len(item.get("priorVerifications") or ()) + 1
                    prompt_file = self._runDirectory(runId) / f"verify-{slug}-reverify-{item.get('attempt', 1)}-{reverify_seq}.prompt.md"
                    prompt_file.write_text(prompt, encoding="utf-8")
                    prompt_path = self._relative(prompt_file)
                    verifications.append({
                        "debtId": debt_id,
                        "slug": slug,
                        "verdict": verdict,
                        "result_receipt": result.receipt.run_id,
                        "prompt_path": prompt_path,
                        "status": "awaiting-verifier",
                    })
                else:
                    verifications.append({
                        "debtId": debt_id,
                        "slug": slug,
                        "verdict": verdict,
                        "result_receipt": result.receipt.run_id,
                        "prompt_path": None,
                        "status": f"mechanical-{verdict.verdict}",
                    })

        reopened_debt_ids: list[str] = []
        action_results: list[dict[str, Any]] = []

        def apply(doc: dict[str, Any], run: dict[str, Any]) -> None:
            self._validateRunCampaignDecisions(run, policy)
            now = self._now()
            lane_data = doc.get("lane")
            _, lane_policy = self._effectiveDispatchCaps(policy, run)
            lane = load_lane(lane_data, lane_policy) if lane_data else None

            for v in verifications:
                debt_id = v["debtId"]
                work = doc["work"][debt_id]

                if ruling_consumed(work):
                    raise FullRunError(f"work item {debt_id} was already released to re-verification under ruling {ruling}; founder authorization is consumable once")
                if work.get("state") != "escalated":
                    raise FullRunError(
                        f"work item {debt_id} concurrently modified: state is {work.get('state')!r}"
                    )
                if work.get("runId") != runId:
                    raise FullRunError(
                        f"work item {debt_id} concurrently modified: runId is {work.get('runId')!r}"
                    )

                if work.get("build") != judged[debt_id]:
                    raise FullRunError(f"work item {debt_id} concurrently modified: it holds another build now")

                if v["status"] == "deferred":
                    work["lastDeferral"] = v["reason"]
                    FullRunner._note(work, now, f"reverification under ruling {ruling} deferred: {v['reason']}")
                    action_results.append({"debtId": debt_id, "result": "deferred", "reasons": [v["reason"]]})
                    continue
                work.pop("lastDeferral", None)

                slug = v["slug"]
                verdict = v["verdict"]
                reverify_seq = len(work.get("priorVerifications") or ()) + 1
                prior_verifications = list(work.get("priorVerifications") or [])
                if "verification" in work and work["verification"]:
                    prior_verifications.append(work["verification"])
                work["priorVerifications"] = prior_verifications
                # Only a decided outcome consumes the ruling: a mechanical reject here, or the
                # independent verifier's judgment recorded later. A release to the verifier
                # reserves it (verification.ruling) so it cannot be released twice; a mechanical
                # escalation decides nothing and leaves the ruling available for a retry.

                if v["status"] == "awaiting-verifier":
                    builders = sorted({
                        a["agentId"]
                        for a in work.get("assignments", [])
                        if a.get("role") == "builder"
                    })
                    transition_work(
                        doc,
                        debt_id,
                        "building",
                        now,
                        f"{reason} (ruling {ruling} by {by})",
                    )
                    FullRunner._note(
                        work,
                        now,
                        f"reverified under ruling {ruling} by {by}: {reason}",
                    )
                    work["verification"] = {
                        "stage": "awaiting-verifier",
                        "verdict": "pending",
                        "receipt": v["result_receipt"],
                        "verifierPromptPath": v["prompt_path"],
                        "ruling": ruling,
                    }
                    if lane is not None:
                        entry = lane.by_id(debt_id)
                        if entry is not None and entry.state == "escalated":
                            lane = lane.replaced(
                                entry.moved(
                                    to="dispatched",
                                    at=now,
                                    reason=f"founder-ruled reverification under ruling {ruling} by {by}",
                                    last_verdict="pending",
                                )
                            )

                    step_id = f"verify:{slug}:{work.get('attempt', 1)}:reverify:{reverify_seq}"

                    added = self._addAction(
                        run,
                        step_id,
                        "agent.verify",
                        debt_id,
                        f"verify:{work.get('dispatchId')}:{work.get('attempt', 1)}:reverify:{reverify_seq}",
                        {
                            "debtId": debt_id,
                            "verifierPromptPath": v["prompt_path"],
                            "forbiddenAgentIds": builders,
                            "attempt": work.get("attempt", 1),
                            "allowedModels": list(self._allowedModels("verifier", run)),
                            "effortRequired": True,
                            "ruling": ruling,
                            "reverification": True,
                        },
                        now,
                    )
                    if not added:
                        raise FullRunError(f"action {step_id} already exists in run {runId}")
                    reopened_debt_ids.append(debt_id)
                    action_results.append({
                        "debtId": debt_id,
                        "result": "awaiting-verifier",
                        "stepId": step_id,
                        "verifierPromptPath": v["prompt_path"],
                        "forbiddenAgentIds": builders,
                    })
                else:
                    note = f"mechanical verification ({v['result_receipt'] or 'input refusal'})"
                    reasons_list = list(verdict.reasons)
                    escalated = verdict.verdict == "escalate"
                    if lane is not None:
                        entry = lane.by_id(debt_id)
                        if entry is not None and entry.state == "dispatched":
                            lane = record_verdict(lane, debt_id, verdict.verdict, now=now, note=note)
                            escalated = lane.by_id(debt_id).state == "escalated"
                    work["verification"] = {
                        "stage": "mechanical",
                        "verdict": verdict.verdict,
                        "reasons": reasons_list,
                        "recordedAt": now,
                    }
                    if verdict.verdict == "escalate":
                        work["verification"]["rulingAttempt"] = ruling
                        work["verification"]["rulingConsumed"] = False
                    else:
                        work["verification"]["ruling"] = ruling
                        work["consumedRulings"] = sorted(set(list(work.get("consumedRulings") or []) + [ruling]))
                    if escalated:
                        self._setState(doc, debt_id, "escalated", now, f"{note}: {'; '.join(reasons_list)[:200]}")
                    else:
                        self._setState(doc, debt_id, "blocked", now, f"{note}: rejected - {'; '.join(reasons_list)[:200]}")
                    action_results.append({
                        "debtId": debt_id,
                        "result": f"mechanical-{verdict.verdict}",
                        "reasons": reasons_list,
                    })

            if lane is not None:
                set_lane(doc, lane_document(lane))

            if reopened_debt_ids:
                if run["status"] not in OPENRUNSTATES:
                    run["status"] = "awaiting-action"
                run["phase"] = "verify"
                run["nextAction"] = (
                    f"perform pending verification action(s), record each with "
                    f"`gaia steward full record {runId} <stepId> --input FILE`, then "
                    f"`gaia steward full run --resume {runId}`"
                )
            release_lease(doc, RUNLEASE, runId)
            run["mutated"] = True

        self._mutateRun(runId, apply, message=f"steward full reverify under {ruling}")

        return {
            "runId": runId,
            "ruling": ruling,
            "reopened": reopened_debt_ids,
            "results": action_results,
        }

    # ------------------------------------------------------------------
    # record(): driver outcomes
    # ------------------------------------------------------------------

    def record(self, runId: str, stepId: str, outcome: Mapping[str, Any]) -> RunView:
        if not isinstance(outcome, Mapping):
            raise RecordRefused("outcome must be a JSON object")
        outcome = copy.deepcopy(dict(outcome))
        self._forget()
        run = self._loadRun(runId)
        action = next((a for a in run["actions"] if a["stepId"] == stepId), None)
        if action is None:
            raise RecordRefused(f"run {runId} has no action with step id {stepId!r}")
        try:
            self._validateRunCampaignDecisions(run)
        except UnknownRun:
            raise
        except FullRunError as exc:
            raise RecordRefused(str(exc)) from exc
        handlers = {
            "agent.build": self._recordBuild,
            "agent.verify": self._recordVerify,
            "forge.open_pr": self._recordPullRequest,
            "forge.close_issue": self._recordCloseIssue,
            MERGEACTION: self._recordPrWrite,
            CLOSEPRACTION: self._recordPrWrite,
            "lead.integrate": self._recordIntegrate,
        }
        handler = handlers.get(action["type"])
        if handler is None:
            raise RecordRefused(f"this runner does not take outcomes for {action['type']}")
        prepared = handler(runId, action, outcome)  # validates, returns the mutation
        return self._applyRecord(runId, stepId, action, outcome, prepared)

    def _applyRecord(
        self, runId: str, stepId: str, action: dict[str, Any], outcome: dict[str, Any],
        prepared: Callable[[dict[str, Any], dict[str, Any], dict[str, Any]], None],
    ) -> RunView:
        normalized = stable_json(outcome)

        def apply(doc: dict[str, Any], run: dict[str, Any]) -> str:
            live = next((a for a in run["actions"] if a["stepId"] == stepId), None)
            if live is None:
                raise RecordRefused(f"run {runId} has no action with step id {stepId!r}")
            if live["status"] != "pending":
                if live["status"] == "done" and stable_json(live.get("outcome")) == normalized:
                    return "repeat"
                raise RecordRefused(
                    f"step {stepId} is already {live['status']}; a different outcome cannot replace it"
                )
            try:
                self._validateRunCampaignDecisions(run)
            except UnknownRun:
                raise
            except FullRunError as exc:
                raise RecordRefused(str(exc)) from exc
            now = self._now()
            prepared(doc, run, live)
            keepPending = live.pop("keepPending", False)
            live["status"] = "pending" if keepPending else ("done" if live.get("heldOnly") is not True else "held")
            live["outcome"] = outcome
            live["recordedAt"] = now
            for step in run["steps"]:
                if step["stepId"] == stepId:
                    step["status"] = "pending" if keepPending else "done"
                    step["at"] = now
            run["mutated"] = True
            run["updatedAt"] = now
            return "recorded"

        # Recording is data from a driver, not a phase of ours: it does not need
        # (and must not fight over) the run lease.
        self._mutateRun(runId, apply, holdsLease=False, message=f"steward full record {stepId}")
        view = self._view(self._load(), runId)
        if view.status in OPENRUNSTATES or view.status == "awaiting-action":
            view.nextAction = f"outcome recorded; resume with `gaia steward full run --resume {runId}`"
        return view

    # -- agent.build -----------------------------------------------------

    def _recordBuild(self, runId: str, action: dict[str, Any], outcome: dict[str, Any]) -> Callable:
        try:
            run = self._loadRun(runId)
            allowed = self._allowedModels("builder", run)
            if self.config.dispatch_cap_decision is not None or run.get("dispatchCapDecision") is not None:
                self._effectiveDispatchCaps(self._policyLoaded(), run)
        except UnknownRun:
            raise
        except FullRunError as exc:
            raise RecordRefused(str(exc)) from exc
        validateAgent(outcome, allowed, "builder")
        if outcome.get("blocked") is not None:
            return self._recordBlockedBuild(action, outcome)
        noChange = outcome.get("noChange")
        if not isinstance(noChange, bool):
            raise RecordRefused("builder outcome needs a boolean noChange")
        summary = outcome.get("summary")
        if not isinstance(summary, str) or not summary.strip():
            raise RecordRefused("builder outcome needs a non-empty summary")
        if not noChange:
            for key in ("diffPath", "proofPath"):
                value = outcome.get(key)
                if not isinstance(value, str) or not value.strip():
                    raise RecordRefused(f"builder outcome with noChange false needs {key}")
                path = self._resolvePath(value)
                if not path.is_file():
                    raise RecordRefused(f"{key} {value!r} is not a file")
            if not self._resolvePath(outcome["diffPath"]).read_bytes().strip():
                raise RecordRefused("diffPath is empty; a build that changed nothing must set noChange true")
        debtId = action["debtId"]
        params = action["params"]
        buildEvidence: dict[str, Any] | None = None
        if self.config.evidence == "git":
            # Boundaries 2-3. A build is not accepted until its patch and a valid proof transcript are
            # durable on the shared ref and read back. This runs OUTSIDE the ledger CAS closure (which may be
            # retried), and refusing here leaves the build step pending, so the outcome can simply be recorded
            # again once the transport is repaired.
            from gaia_cli.steward.custody import CustodyError
            from gaia_cli.steward.custody_ops import publishBuild, writerRecord

            pointer = (self._load()["work"].get(debtId) or {}).get("evidence") or {}
            if not pointer.get("dispatchBundle"):
                raise RecordRefused(
                    f"BLOCKED: provenance unavailable: work for {debtId} has no durable dispatch bundle; "
                    "its original authority was never preserved"
                )
            try:
                published = publishBuild(
                    self.root, self._custody(), debtId,
                    writer=writerRecord(role="builder", agentId=outcome.get("agentId"), model=outcome.get("model"),
                                        effort=outcome.get("effort"), runId=runId),
                    summary=summary, noChange=noChange,
                    diffPath=None if noChange else self._resolvePath(outcome["diffPath"]),
                    proofPath=None if noChange else self._resolvePath(outcome["proofPath"]),
                    dispatchBundleId=pointer["dispatchBundle"], dispatchId=params["dispatchId"],
                )
            except CustodyError as exc:
                raise RecordRefused(exc.blocked()) from exc
            buildEvidence = {"dispatchBundle": pointer["dispatchBundle"], "buildBundle": published.bundleId,
                             "evidenceCommit": published.commit}

        def prepared(doc: dict[str, Any], run: dict[str, Any], live: dict[str, Any]) -> None:
            item = doc["work"].get(debtId)
            if item is None or item["state"] != "building":
                raise RecordRefused(f"work for {debtId} is not building; refusing the build outcome")
            if buildEvidence is not None:
                item["evidence"] = dict(buildEvidence)
            if item.get("dispatchId") != params["dispatchId"]:
                raise RecordRefused("build outcome belongs to a different dispatch than the work item holds")
            if item.get("attempt") != params.get("attempt"):
                raise RecordRefused(
                    f"build outcome belongs to attempt {params.get('attempt')} but the work is on attempt "
                    f"{item.get('attempt')}; a stale step cannot stand in for the current build"
                )
            if item.get("build") and item["build"].get("dispatchId") == params["dispatchId"]:
                raise RecordRefused("a build outcome is already recorded for this dispatch")
            now = self._now()
            self._noteAgent(doc, run, debtId, "builder", live["stepId"], outcome, now)
            item.pop("blocker", None)
            item["build"] = {
                "dispatchId": params["dispatchId"], "attempt": params.get("attempt"), "noChange": noChange,
                "diffPath": str(self._resolvePath(outcome["diffPath"])) if outcome.get("diffPath") else None,
                "proofPath": str(self._resolvePath(outcome["proofPath"])) if outcome.get("proofPath") else None,
                "summary": summary, "agentId": outcome["agentId"], "recordedAt": now,
            }
            item["verification"] = None
            item["updatedAt"] = now
            if outcome.get("proofPath"):
                run["proofArtifacts"].append({"debtId": debtId, "stepId": live["stepId"],
                                              "diffPath": item["build"]["diffPath"], "proofPath": item["build"]["proofPath"]})

        return prepared

    def _recordBlockedBuild(self, action: dict[str, Any], outcome: dict[str, Any]) -> Callable:
        """A builder that stopped at a stop condition: escalate, never verify or integrate.

        No build is recorded and nothing is published to custody (there is no patch),
        so no later step has anything it could accept.
        """

        blocked = outcome["blocked"]
        if not isinstance(blocked, Mapping):
            raise RecordRefused("blocked must be an object with stopCondition and reason")
        if set(blocked) - {"stopCondition", "reason"}:
            raise RecordRefused("blocked takes only stopCondition and reason")
        for key in ("stopCondition", "reason"):
            value = blocked.get(key)
            if not isinstance(value, str) or not value.strip() or len(value) > MAXBLOCKEDCHARS:
                raise RecordRefused(f"blocked needs a non-empty {key} of at most {MAXBLOCKEDCHARS} characters")
        if outcome.get("noChange") not in (None, False):
            raise RecordRefused("a blocked build makes no finding claim; noChange must be false or absent")
        for key in ("diffPath", "proofPath"):
            if outcome.get(key):
                raise RecordRefused(f"a blocked build hands back no {key}")
        if not isinstance(outcome.get("summary"), str) or not outcome["summary"].strip():
            raise RecordRefused("builder outcome needs a non-empty summary")
        stopCondition, reason = (scrub(blocked[key].strip()) for key in ("stopCondition", "reason"))
        debtId = action["debtId"]
        params = action["params"]

        def prepared(doc: dict[str, Any], run: dict[str, Any], live: dict[str, Any]) -> None:
            item = doc["work"].get(debtId)
            if item is None or item["state"] != "building" or item.get("build"):
                raise RecordRefused(f"work for {debtId} is not building; refusing the build outcome")
            if item.get("dispatchId") != params["dispatchId"] or item.get("attempt") != params.get("attempt"):
                raise RecordRefused("blocked outcome belongs to a different dispatch or attempt than the work item holds")
            now = self._now()
            self._noteAgent(doc, run, debtId, "builder", live["stepId"], outcome, now)
            note = f"builder stopped: {reason} (stop condition: {stopCondition})"
            _, lanePolicy = self._effectiveDispatchCaps(self._policyLoaded(), run)
            lane = load_lane(doc["lane"], lanePolicy)
            entry = lane.by_id(debtId)
            if entry is not None and entry.state == "dispatched":
                set_lane(doc, lane_document(recordBlocked(lane, debtId, now=now, reason=note)))
            else:
                self._note(item, now, "shared lane entry is not dispatched; blocked recorded on work only")
            item["build"] = item["verification"] = None
            item["blocker"] = {"stopCondition": stopCondition, "reason": reason,
                               "agentId": outcome["agentId"], "recordedAt": now}
            self._setState(doc, debtId, "escalated", now, note)
            item["updatedAt"] = now

        return prepared

    def _noteAgent(
        self, doc: dict[str, Any], run: dict[str, Any], debtId: str, role: str, stepId: str,
        outcome: Mapping[str, Any], now: str,
    ) -> None:
        entry = {
            "role": role, "agentId": outcome["agentId"], "model": outcome["model"],
            "effort": outcome["effort"], "tokensIn": outcome.get("tokensIn"),
            "tokensOut": outcome.get("tokensOut"), "costUsd": outcome.get("costUsd"),
        }
        doc["work"][debtId].setdefault("assignments", []).append(dict(entry, stepId=stepId, at=now))
        run["agentAssignments"].append(dict(entry, debtId=debtId, stepId=stepId, at=now))
        run["modelIds"] = sorted(set(run["modelIds"]) | {entry["model"]})
        run["thinkingEfforts"] = sorted(set(run["thinkingEfforts"]) | {entry["effort"]})
        run["tokensIn"] += entry["tokensIn"] or 0
        run["tokensOut"] += entry["tokensOut"] or 0
        run["costUsd"] = round(run["costUsd"] + (entry["costUsd"] or 0.0), 6)

    # -- agent.verify ----------------------------------------------------

    def _recordVerify(self, runId: str, action: dict[str, Any], outcome: dict[str, Any]) -> Callable:
        try:
            run = self._loadRun(runId)
            allowed = self._allowedModels("verifier", run)
            policy = self._policyLoaded()
            self._effectiveDispatchCaps(policy, run)
        except UnknownRun:
            raise
        except FullRunError as exc:
            raise RecordRefused(str(exc)) from exc
        validateAgent(outcome, allowed, "verifier")
        verdict = outcome.get("verdict")
        if verdict not in {"accept", "reject", "escalate"}:
            raise RecordRefused("verifier verdict must be accept, reject, or escalate")
        rationale = outcome.get("rationale")
        if not isinstance(rationale, str) or not rationale.strip():
            raise RecordRefused("verifier outcome needs a non-empty rationale")
        debtId = action["debtId"]

        def prepared(doc: dict[str, Any], run: dict[str, Any], live: dict[str, Any]) -> None:
            item = doc["work"].get(debtId)
            if item is None or item["state"] != "building" or not item.get("build"):
                raise RecordRefused(f"work for {debtId} is not awaiting verification")
            if item.get("attempt") != action["params"].get("attempt"):
                raise RecordRefused("verifier outcome belongs to an earlier attempt of this work")
            builders = {agentIdentity(a["agentId"]) for a in item.get("assignments", []) if a["role"] == "builder"}
            builders |= {agentIdentity(value) for value in action["params"].get("forbiddenAgentIds", [])}
            if agentIdentity(outcome["agentId"]) in builders:
                raise RecordRefused(
                    f"verifier {outcome['agentId']!r} built this work; verification must be independent"
                )
            now = self._now()
            _, lanePolicy = self._effectiveDispatchCaps(policy, run)
            lane = load_lane(doc["lane"], lanePolicy)
            if lane.by_id(debtId) is None:
                raise RecordRefused(f"the shared lane is not tracking {debtId}")
            note = f"independent verification by {outcome['agentId']} ({outcome['model']}, effort {outcome['effort']})"
            noChange = bool(item["build"]["noChange"])
            # An accept of a real diff is NOT the end of the lane entry: the work is verified but
            # unreviewed until the lead integrates it, so the slot stays occupied (maxInFlight) and
            # the attempt count survives a later integration rejection. Only a no-change finding
            # (nothing to integrate) closes the entry here.
            if verdict != "accept" or noChange:
                try:
                    lane = record_verdict(lane, debtId, verdict, now=now, note=note)
                except LaneError as exc:
                    raise RecordRefused(f"the lane refused the verdict: {exc}") from exc
                set_lane(doc, lane_document(lane))
            elif lane.by_id(debtId).state != "dispatched":
                raise RecordRefused("the lane entry is not dispatched; it cannot take a verdict")
            self._noteAgent(doc, run, debtId, "verifier", live["stepId"], outcome, now)
            if item.get("verification"):
                item.setdefault("priorVerifications", []).append(item["verification"])
            item["verification"] = {
                "stage": "judged", "verdict": verdict, "rationale": rationale,
                "agentId": outcome["agentId"], "recordedAt": now,
            }
            ruling = action["params"].get("ruling")
            if ruling and action["params"].get("reverification"):
                # The independent judgment is the decided outcome a founder ruling buys.
                item["verification"]["ruling"] = ruling
                item["consumedRulings"] = sorted(set(list(item.get("consumedRulings") or []) + [ruling]))
            escalated = lane.by_id(debtId).state == "escalated"
            if verdict == "accept":
                if noChange:
                    self._setState(doc, debtId, "no_change", now, f"{note}: finding does not reproduce")
                else:
                    self._setState(doc, debtId, "verified", now, note)
                    self._emitIntegrate(run, item, now)
            elif escalated or verdict == "escalate":
                self._setState(doc, debtId, "escalated", now, f"{note}: {verdict}")
            else:
                item["build"] = None
                self._setState(doc, debtId, "blocked", now, f"{note}: rejected - {rationale[:160]}")
            item["updatedAt"] = now

        return prepared

    # -- forge.open_pr ---------------------------------------------------

    def _recordPullRequest(self, runId: str, action: dict[str, Any], outcome: dict[str, Any]) -> Callable:
        pr = outcome.get("pullRequest")
        if not isinstance(pr, Mapping) or not (pr.get("number") or pr.get("url")):
            raise RecordRefused("forge.open_pr outcome needs pullRequest with a number or url")
        merged = outcome.get("merged", False)
        if not isinstance(merged, bool):
            raise RecordRefused("merged must be a boolean")
        if merged and not isinstance(outcome.get("mergedSha"), str):
            raise RecordRefused("a merged pull request needs mergedSha")
        debtId = action["debtId"]

        def prepared(doc: dict[str, Any], run: dict[str, Any], live: dict[str, Any]) -> None:
            item = doc["work"].get(debtId)
            if item is None:
                raise RecordRefused(f"no work item for {debtId}")
            item["pullRequest"] = dict(pr)
            if merged:
                item["mergedSha"] = outcome["mergedSha"]
            item["updatedAt"] = self._now()
            run["pullRequests"].append(dict(pr, debtId=debtId, merged=merged))

        return prepared

    # -- lead.integrate --------------------------------------------------

    def _recordIntegrate(self, runId: str, action: dict[str, Any], outcome: dict[str, Any]) -> Callable:
        decision = outcome.get("decision")
        if decision not in {"integrate", "hold", "reject"}:
            raise RecordRefused("lead.integrate decision must be integrate, hold, or reject")
        by = outcome.get("by")
        if not isinstance(by, str) or not by.strip():
            raise RecordRefused("lead.integrate outcome needs by (who decided)")
        debtId = action["debtId"]

        try:
            policy = self._policyLoaded()
            self._effectiveDispatchCaps(policy, self._loadRun(runId))
        except UnknownRun:
            raise
        except FullRunError as exc:
            raise RecordRefused(str(exc)) from exc

        def prepared(doc: dict[str, Any], run: dict[str, Any], live: dict[str, Any]) -> None:
            item = doc["work"].get(debtId)
            if item is None or item["state"] != "verified":
                raise RecordRefused(f"work for {debtId} is not verified; nothing to integrate")
            if item.get("attempt") != live["params"].get("attempt"):
                raise RecordRefused("integration decision belongs to an earlier attempt of this work")
            now = self._now()
            run["decisions"].append({"type": "integrate", "debtId": debtId, "decision": decision, "by": by, "at": now})
            verifier = (item.get("verification") or {}).get("agentId", "unknown")
            _, lanePolicy = self._effectiveDispatchCaps(policy, run)
            lane = load_lane(doc["lane"], lanePolicy)
            entry = lane.by_id(debtId)
            if decision != "hold" and entry is not None:
                if entry.state != "dispatched":
                    # Verified work must still hold its lane slot; put it back before judging it.
                    lane = lane.replaced(entry.moved(
                        to="dispatched", at=now, reason="reopened: verified work awaiting integration"))
                note = f"integration {decision} by {by}; verified by {verifier}"
                lane = record_verdict(lane, debtId, "accept" if decision == "integrate" else "reject", now=now, note=note)
                set_lane(doc, lane_document(lane))
            if decision == "integrate":
                if outcome.get("pullRequest"):
                    item["pullRequest"] = dict(outcome["pullRequest"])
                    run["pullRequests"].append(dict(outcome["pullRequest"], debtId=debtId, merged=True))
                if outcome.get("mergedSha"):
                    item["mergedSha"] = outcome["mergedSha"]
                self._setState(doc, debtId, "landed", now, f"integrated by {by}")
            elif decision == "reject":
                # A lead rejection is a rejected attempt like any other: it was counted, the lane
                # applies the cooldown, and the attempt ceiling escalates it.
                item["build"] = None
                if entry is not None and lane.by_id(debtId).state == "escalated":
                    self._setState(doc, debtId, "escalated", now,
                                   f"integration rejected by {by}; attempt ceiling reached")
                else:
                    self._setState(doc, debtId, "blocked", now, f"integration rejected by {by}")
            else:
                live["heldOnly"] = True
                self._note(item, now, f"integration held by {by}")
            item["updatedAt"] = now

        return prepared

    # ------------------------------------------------------------------
    # work item and run record mutation helpers (pure, inside `update`)
    # ------------------------------------------------------------------

    @staticmethod
    def _note(item: dict[str, Any], now: str, text: str) -> None:
        notes = item.setdefault("notes", [])
        if notes and notes[-1]["note"] == text:
            return
        notes.append({"at": now, "note": text})
        del notes[:-8]

    @staticmethod
    def _setState(doc: dict[str, Any], debtId: str, to: str, now: str, reason: str) -> None:
        item = doc["work"][debtId]
        if to == "blocked":
            item["blockedReason"] = reason
        else:
            item.pop("blockedReason", None)
        if item["state"] == to:
            FullRunner._note(item, now, reason)
            return
        transition_work(doc, debtId, to, now, reason)
        item["updatedAt"] = now

    def _ensureWork(self, doc: dict[str, Any], run: dict[str, Any], debt: Debt, now: str, **fields: Any) -> dict[str, Any]:
        base = {
            "debtId": debt.id, "kind": debt.kind, "authority": debt.authority.value,
            "source": debt.source, "runId": run["runId"], "updatedAt": now,
        }
        base.update(fields)
        if debt.id in doc["work"]:
            return upsert_work(doc, base)
        base.update({"state": "queued", "assignments": [], "createdAt": now, "notes": [],
                     "build": None, "verification": None, "pullRequest": None})
        return upsert_work(doc, base)

    def _addStep(self, run: dict[str, Any], step: dict[str, Any]) -> None:
        for existing in run["steps"]:
            if existing["stepId"] == step["stepId"]:
                existing.update(step)
                return
        run["steps"].append(step)

    @staticmethod
    def _stepStatus(run: dict[str, Any], stepId: str) -> str | None:
        for step in run["steps"]:
            if step["stepId"] == stepId:
                return step["status"]
        return None

    def _addAction(self, run: dict[str, Any], stepId: str, kind: str, debtId: str, key: str,
                   params: dict[str, Any], now: str) -> bool:
        """Emit an action once. Returns False when this run already has it."""

        if any(a["stepId"] == stepId for a in run["actions"]):
            return False
        run["actions"].append({
            "stepId": stepId, "type": kind, "debtId": debtId, "idempotencyKey": key,
            "status": "pending", "emittedAt": now, "params": params,
        })
        self._addStep(run, {"stepId": stepId, "kind": kind, "status": "awaiting",
                            "idempotencyKey": key, "debtId": debtId, "at": now})
        return True

    @staticmethod
    def _pending(run: dict[str, Any], kind: str | None = None) -> list[dict[str, Any]]:
        return [a for a in run["actions"] if a["status"] == "pending" and (kind is None or a["type"] == kind)]

    def _emitIntegrate(self, run: dict[str, Any], item: dict[str, Any], now: str) -> None:
        build = item.get("build") or {}
        attempt = item.get("attempt", 1)
        stepId = f"integrate:{_hash12(item['debtId'])}:{attempt}"
        self._addAction(
            run, stepId, "lead.integrate", item["debtId"], f"integrate:{item.get('dispatchId')}:{attempt}",
            {"debtId": item["debtId"], "branch": item.get("branch"), "base": run.get("integrationBranch"),
             "attempt": attempt, "diffPath": build.get("diffPath")}, now,
        )

    @staticmethod
    def _compact(doc: dict[str, Any]) -> None:
        """Preserve terminal proof until verified archival is implemented."""
        # The former size-driven compaction discarded evidence and phase detail
        # before any durable archive transfer. Capacity is now bounded by the
        # ledger guard; retain history rather than silently losing provenance.
        return

    def _failRun(self, runId: str, reason: str, *, kind: str | None = None) -> None:
        now = self._now()

        def apply(doc: dict[str, Any], run: dict[str, Any]) -> None:
            run["status"] = "failed"
            run["error"] = reason
            run["failure"] = {"kind": kind or "other"}
            run["finishedAt"] = now
            run["nextAction"] = f"run failed: {reason}"
            if kind == SCANLOCKFAILURE:
                run["nextAction"] += f" To continue this run: `gaia steward full run --resume {runId}`."
            release_lease(doc, RUNLEASE, runId)

        try:
            self._mutateRun(runId, apply, holdsLease=False, message="steward full failed")
        except LeaseLost:
            pass

    # ------------------------------------------------------------------
    # view
    # ------------------------------------------------------------------

    def _browserSetting(self) -> dict[str, bool]:
        """The browser access this run was started with: headless from policy, interactive only from this run's flag."""

        policy = self._policyLoaded().browser
        return policy.setting(interactiveRequested=self.config.interactive_browser)

    def _view(self, doc: dict[str, Any], runId: str) -> RunView:
        run = doc["runs"].get(runId)
        if run is None:
            raise UnknownRun(f"unknown run {runId}")
        observe = self._observationOf(run)
        return RunView(
            runId=runId, mode=run["mode"], status=run["status"], phase=run["phase"],
            nextAction=run.get("nextAction", ""),
            actions=copy.deepcopy(self._pending(run)),
            summary=copy.deepcopy(run["phases"]),
            unresolvedWork=copy.deepcopy(run["unresolvedWork"]),
            coverageUnknown=list(observe.get("coverageUnknown", [])),
            notEvaluated=copy.deepcopy(observe.get("notEvaluated", [])),
            desk=copy.deepcopy(run.get("desk")),
            ledger=self._ledgerInfo(),
            error=run.get("error"),
            browser=copy.deepcopy(run.get("options", {}).get("browser")),
            oneShot=copy.deepcopy(run.get("oneShot")),
            censusRefreshes=copy.deepcopy(run.get("censusRefreshes") or []),
        )

    # ------------------------------------------------------------------
    # phase plumbing
    # ------------------------------------------------------------------

    def _finish(self, runId: str, phase: str, summary: dict[str, Any] | None = None,
                updates: Callable[[dict[str, Any], dict[str, Any]], None] | None = None) -> bool:
        """Commit a phase's results and the move to the next phase atomically."""

        now = self._now()

        def apply(doc: dict[str, Any], run: dict[str, Any]) -> None:
            if run["phase"] != phase:
                return  # a replayed phase that already committed
            self._validateRunCampaignDecisions(run)
            if summary is not None:
                run["phases"][phase] = summary
            if updates is not None:
                updates(doc, run)
            self._addStep(run, {"stepId": f"phase:{phase}", "kind": "phase", "status": "done", "at": now})
            order = MODEPHASES[run["mode"]]
            index = order.index(phase) + 1
            run["phase"] = order[index] if index < len(order) else "done"

        self._mutateRun(runId, apply, message=f"steward full {phase}")
        return True

    def _hold(self, runId: str, scan: ScanResult) -> ScanResult:
        """Keep the scan this run acts on, with what the censuses said when it started."""

        if self._scans.get(runId) is not scan:
            self._scans[runId] = scan
            self._censusesRead[runId] = self._censuses(parseTime(scan.receipt.started_at))
        return scan

    def _censuses(self, at: datetime | None = None) -> dict[str, Any]:
        return censusStates(self.root, self._policyLoaded(), at or self._controllerInstance().clock())

    def _scanFor(self, runId: str) -> ScanResult:
        """The scan this run acts on. A census that was replaced or has expired since then forces a new scan."""

        held = self._scans.get(runId)
        if held is None or self._censusesRead[runId] != self._censuses():
            held = self._newScan(runId)
        return held

    def _newScan(self, runId: str) -> ScanResult:
        scan = self._hold(runId, self._controllerInstance().scan(self.root))
        self._forget()  # a scan takes minutes; the next decision starts from the ledger as it is now
        return scan

    def _heldScan(self, runId: str) -> ScanResult:
        """The scan the last phase acted on. Never scans again while one is held, so it is safe inside a write."""

        held = self._scans.get(runId)
        return self._scanFor(runId) if held is None else held

    def _refreshCensuses(self, runId: str, phase: str, *, holdsLease: bool = True) -> None:
        """Collect a census again when it is missing or will not outlast the next step. Off unless the run asked for it.

        Nothing here decides anything. A collection that failed leaves a file the sensors report as stale, missing or
        incomplete, and the work that needs it is deferred. Each attempt is recorded, which also renews the run lease.
        """

        refresher = self.config.censusRefresher
        if refresher is None:
            return
        policy = self._policyLoaded()
        for source in refresher.sources:
            entry = refresher.ensure(source, policy, self._controllerInstance().clock)
            if entry is None:
                continue
            row = {"at": self._now(), "phase": phase, **entry}

            def apply(_doc: dict[str, Any], run: dict[str, Any], row: dict[str, str] = row) -> None:
                run["censusRefreshes"] = [*(run.get("censusRefreshes") or []), row][-MAXCENSUSREFRESHES:]

            self._mutateRun(runId, apply, holdsLease=holdsLease, message="steward full census")

    # ------------------------------------------------------------------
    # phases
    # ------------------------------------------------------------------

    def _phaseReconcile(self, runId: str) -> bool:
        sourceHead = self._git("rev-parse", "HEAD")
        source = sourceHead.stdout.strip() if sourceHead.returncode == 0 else "unknown"
        branch = self._loadRun(runId)["integrationBranch"]
        integration, reason = "unknown", None
        if not branch:
            reason = "integration branch not configured"
        else:
            refspec = f"+refs/heads/{branch}:refs/remotes/{self.config.remote}/{branch}"
            fetched = self._git("fetch", "--quiet", self.config.remote, refspec)
            if fetched.returncode != 0:
                reason = f"cannot fetch {self.config.remote}/{branch}: {(fetched.stderr or '').strip()[-160:]}"
            else:
                head = self._git("rev-parse", "--verify", f"refs/remotes/{self.config.remote}/{branch}^{{commit}}")
                if head.returncode == 0:
                    integration = head.stdout.strip()
                else:
                    reason = f"{self.config.remote}/{branch} did not resolve after fetch"
        summary: dict[str, Any] = {
            "sourceHead": source, "integrationHead": integration, "integrationBranch": branch,
        }
        if reason:
            summary["integrationHeadUnknown"] = reason

        def updates(doc: dict[str, Any], record: dict[str, Any]) -> None:
            followUp = [e for e in record["unresolvedWork"]
                        if doc["work"].get(e["debtId"], {}).get("state") in ACTIVEWORK]
            record["phases"]["reconcile"] = dict(summary, unresolvedWork=len(followUp))
            record["sourceHead"] = source
            record["integrationHead"] = integration
            record["unresolvedWork"] = followUp

        return self._finish(runId, "reconcile", summary, updates)

    @staticmethod
    def _normNotEvaluated(raw: Sequence[Any]) -> list[dict[str, Any]]:
        result = []
        for item in raw or ():
            if isinstance(item, Mapping):
                entry = {"sensor": str(item.get("sensor")), "reason": str(item.get("reason", ""))}
                if item.get("inputAbsent") is True:
                    entry["inputAbsent"] = True
                result.append(entry)
            elif hasattr(item, "sensor"):
                result.append({"sensor": str(item.sensor), "reason": str(getattr(item, "reason", ""))})
            else:
                sensor, _, reason = item if isinstance(item, tuple) and len(item) == 3 else (item[0], None, item[1])
                result.append({"sensor": str(sensor), "reason": str(reason)})
        return sorted(result, key=lambda value: value["sensor"])

    def _coverageOf(self, scan: ScanResult) -> dict[str, Any]:
        """What this scan could and could not see. A desk and a status describe the scan they are built from, no other."""

        receipt = scan.receipt
        # A sensor that completed but skipped subjects is partially covered: its findings
        # count, but nothing it did not evaluate is healthy, and it never sweeps. It is
        # reported like not-evaluated and, unlike coverage-unknown, does not block Class A.
        partial = sorted(
            ({"sensor": str(item.get("sensor")), "skippedCount": int(item.get("skippedCount", 0)),
              "reasons": sorted({str(row.get("reason")) for row in item.get("skipped", ())})[:3]}
             for item in getattr(receipt, "partial_coverage", ())),
            key=lambda value: value["sensor"],
        )
        unknownWhy = {
            o.subject.id: scrub(f"{o.observed_state.get('errorType', 'error')}: {o.observed_state.get('error', '')}")[:300]
            for o in scan.observations
            if o.kind == "sensor_coverage_unknown" and o.status == "drift"
        }
        return {
            "scanReceiptId": receipt.run_id,
            "observations": receipt.observations_collected,
            "openDebt": len(receipt.open_debt),
            "coverageUnknown": list(receipt.coverage_unknown),
            "coverageUnknownReasons": {s: unknownWhy[s] for s in receipt.coverage_unknown if s in unknownWhy},
            "notEvaluated": self._normNotEvaluated(getattr(receipt, "not_evaluated", ())),
            "partialCoverage": partial,
        }

    def _observationSummary(self, scan: ScanResult, workIds: Iterable[str] = ()) -> dict[str, Any]:
        bySensor: dict[str, dict[str, int]] = {}
        for observation in scan.observations:
            if observation.kind == "sensor_coverage_unknown":
                continue
            counts = bySensor.setdefault(observation.source, {"drift": 0, "healthy": 0})
            counts[observation.status] += 1
        receipt = scan.receipt
        fresh = sorted(scan.fresh_open_debt_ids & {d.id for d in scan.open_debts})
        wanted = set(workIds)
        debtStatus = {d.id: d.status for d in scan.debts if d.id in wanted}
        return {
            **self._coverageOf(scan),
            "debtStatus": debtStatus,
            "censuses": self._censuses(parseTime(receipt.started_at)),
            "openDebtIds": list(receipt.open_debt),
            "freshOpenDebt": fresh,
            "created": len(receipt.debt_created),
            "resolved": list(receipt.debt_resolved),
            "authorityCounts": dict(receipt.authority_counts),
            "observationsBySensor": dict(sorted(bySensor.items())),
        }

    def _collectBrowser(self) -> dict[str, Any] | None:
        """Start this run's own headless collection, tied to this attempt. None when an earlier job supplied it."""

        from gaia_cli.steward import browsercollect

        if self.config.browser_collection == "external":
            # An earlier least-privilege job collected. Evaluate it only if the validator accepted it for this very
            # attempt; otherwise the render is invalidated and the sensor reports NOT EVALUATED.
            return browsercollect.verifyExternal(self.root, os.environ.get(browsercollect.ATTEMPT_ENV))
        from gaia_cli.steward.primitives.inputs import origin_repository

        setting = self._browserSetting()
        repository = origin_repository(self.root) or os.environ.get("GITHUB_REPOSITORY") or None
        collector = self.config.browser_collector or browsercollect.collect
        return dict(collector(
            self.root, repository=repository, headless=setting["headless"], interactive=setting["interactive"],
        ))

    def _phaseObserve(self, runId: str) -> bool:
        browser = self._collectBrowser()
        scan = self._newScan(runId)
        summary = self._observationSummary(scan, self._load()["work"])
        if browser is not None:
            summary["browserCollection"] = browser
        receiptId = summary["scanReceiptId"]

        def updates(_doc: dict[str, Any], run: dict[str, Any]) -> None:
            run["receipts"].append({"kind": "scan", "id": receiptId})

        return self._finish(runId, "observe", summary, updates)

    # -- triage ----------------------------------------------------------

    def _routineBindings(self) -> dict[int, dict[str, set[str]]]:
        path = self.root / "founder/steward/routine-coverage.json"
        table: dict[int, dict[str, set[str]]] = {}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return table
        for routine in data.get("routines", []):
            entry = table.setdefault(int(routine["number"]), {"sensors": set(), "kinds": set()})
            for binding in routine.get("bindings", []):
                if binding.get("sensorId"):
                    entry["sensors"].add(binding["sensorId"])
                if binding.get("debtKind"):
                    entry["kinds"].add(binding["debtKind"])
        return table

    def _routinesFor(self, debt: Debt) -> set[int]:
        found: set[int] = set()
        for sensor in self._controllerInstance().sensors:
            if sensor.id == debt.source:
                found |= {int(n) for n in getattr(sensor, "routine_ids", ())}
        for number, entry in self._routineBindings().items():
            if debt.source in entry["sensors"] or debt.kind in entry["kinds"]:
                found.add(number)
        return found

    def _triageSets(self, scan: ScanResult, run: dict[str, Any], work: Mapping[str, Any]) -> dict[str, Any]:
        policy = self._policyLoaded()
        options = run["options"]
        routine, only = options.get("routine"), options.get("debt")
        freshIds = scan.fresh_open_debt_ids
        fresh = sorted((d for d in scan.open_debts if d.id in freshIds), key=lambda d: (-d.priority.score, d.id))
        result: dict[str, Any] = {
            "classA": [], "classB": [], "reportOnly": [], "classC": [], "issueClosure": [],
            "skippedActive": [], "held": [], "filtered": 0,
            "carried": len(scan.open_debts) - len(fresh),
        }
        debts: dict[str, Debt] = {}
        for debt in fresh:
            if only and debt.id != only:
                result["filtered"] += 1
                continue
            if routine and int(routine) not in self._routinesFor(debt):
                result["filtered"] += 1
                continue
            state = work.get(debt.id, {}).get("state")
            # A Class A no_change only says the integration base matched canonical
            # when it was tried. The landing is zero-model and idempotent, so it is
            # retried while the debt stays open: a base that later gains the drift
            # must not be ignored. Class B no_change stays held (a re-dispatch costs
            # a builder).
            retryA = state == "no_change" and debt.authority is AuthorityClass.A
            if state in HELDWORK and not retryA:
                result["held"].append(debt.id)
                continue
            # `queued` is a Class A landing whose intent was recorded but never
            # confirmed: it must be retried (idempotently), not skipped.
            if state in ACTIVEWORK and state != "queued":
                result["skippedActive"].append(debt.id)
                continue
            debts[debt.id] = debt
            if debt.kind == ISSUECLOSUREKIND and debt.authority is AuthorityClass.A:
                # Closure is forge-executed and only ever writes when the policy allows it.
                hygiene = policy.issue_hygiene
                writable = hygiene.writesEnabled and hygiene.ruleEnabled(debt.subject.id)
                result["issueClosure" if writable else "reportOnly"].append(debt.id)
            elif debt.authority is AuthorityClass.A and policy.executor_for(debt.kind) is not None:
                result["classA"].append(debt.id)
            elif debt.authority is AuthorityClass.B and policy.dispatch_rule_for(debt.kind) is not None:
                result["classB"].append(debt.id)
            elif debt.authority is AuthorityClass.C:
                result["classC"].append(debt.id)
            else:
                result["reportOnly"].append(debt.id)
        result["debts"] = debts
        return result

    def _phaseTriage(self, runId: str) -> bool:
        scan = self._scanFor(runId)
        doc, run = self._runIn(runId)
        sets = self._triageSets(scan, run, doc["work"])
        summary = {key: value for key, value in sets.items() if key != "debts"}
        summary["counts"] = {
            "A": len(sets["classA"]), "B": len(sets["classB"]),
            "B-report-only": len(sets["reportOnly"]), "C": len(sets["classC"]),
        }
        return self._finish(runId, "triage", summary)

    # -- class A ---------------------------------------------------------

    def _blockedByCoverage(self, scan: ScanResult) -> list[str]:
        return list(scan.receipt.coverage_unknown)

    def _phaseClassA(self, runId: str) -> bool:
        from gaia_cli.steward.landing import LandingError, execute_class_a_landing, plan_class_a_landing

        scan = self._scanFor(runId)
        policy = self._policyLoaded()
        unknown = self._blockedByCoverage(scan)
        if unknown:
            summary = {"status": "blocked", "reason": "sensor coverage is unknown; refusing Class A landing",
                       "coverageUnknown": unknown}

            def refuse(_doc: dict[str, Any], run: dict[str, Any]) -> None:
                run["coverageBlocked"] = True

            return self._finish(runId, "class_a", summary, refuse)

        # Forge-executed closures first. While any closure awaits its driver outcome the
        # phase waits, so nothing is repeated or lost on resume.
        self._cancelClosuresWhenDisabled(runId)
        if self._pending(self._loadRun(runId), CLOSEACTION):
            return False
        closures = self._emitIssueClosures(runId, scan, policy)
        if closures["emitted"]:
            return False
        # The floor writes the first time it is asked, so it is settled before this phase reads what it decides on.
        floor = self._floorStatus(runId)
        doc, run = self._runIn(runId)
        sets = self._triageSets(scan, run, doc["work"])
        branch = run["integrationBranch"]
        pushing = bool(run["options"]["push"])
        outcomes: list[dict[str, Any]] = []
        landings = sum(1 for s in run["steps"] if s["kind"] == "landing")

        # Adoption: a proposed Class A branch with no PR action in this run.
        for item in sorted(doc["work"].values(), key=lambda value: value["debtId"]):
            if (item["state"] == "proposed" and item.get("authority") == "A" and item.get("pushed")
                    and not item.get("pullRequest") and floor["ok"]):
                self._emitPullRequestAction(runId, item, branch)
                outcomes.append({"debtId": item["debtId"], "result": "adopted", "branch": item.get("branch")})

        if not floor["ok"] and (sets["classA"] or any(
                i["state"] == "proposed" and i.get("authority") == "A" and i.get("pushed") and not i.get("pullRequest")
                for i in doc["work"].values())):
            self._refusedByFloor(runId, floor)
        for debtId in sets["classA"]:
            debt = sets["debts"][debtId]
            if not floor["ok"]:
                reason = floor["reason"]
                self._blockWork(runId, debt, reason)
                outcomes.append({"debtId": debtId, "result": "blocked", "reason": reason})
                continue
            if landings >= policy.max_repairs_per_run:
                outcomes.append({"debtId": debtId, "result": "deferred", "reason": "policy repair budget for this run is exhausted"})
                continue
            try:
                plan = plan_class_a_landing(self.root, policy, debt, base_branch=branch, remote=self.config.remote)
            except LandingError as exc:
                self._blockWork(runId, debt, f"landing refused: {exc}")
                outcomes.append({"debtId": debtId, "result": "blocked", "reason": str(exc)})
                continue
            stepId = f"landing:{plan.branch}"
            if self._stepStatus(self._loadRun(runId), stepId) == "done":
                continue
            landings += 1
            self._recordIntent(runId, debt, plan, stepId)
            _checkpoint("class_a.intent")
            try:
                result = execute_class_a_landing(self.root, policy, plan, push=pushing)
            except LandingError as exc:
                self._failLanding(runId, debt, stepId, f"landing refused: {exc}")
                outcomes.append({"debtId": debtId, "result": "blocked", "reason": str(exc)})
                continue
            _checkpoint("class_a.executed")
            outcomes.append(self._confirmLanding(runId, debt, plan, stepId, result, pushing, branch))
        summary = {"status": "ok", "landings": outcomes, "issueClosures": closures}
        return self._finish(runId, "class_a", summary)

    # -- forge.close_issue (issue hygiene, #2130) ------------------------

    def _closureCensus(self, policy: StewardPolicy):
        """The census the closure payloads come from. Anything but complete emits nothing."""

        census = loadCensus(self.root / CENSUS_INPUT, now=self._now(),
                            maxAgeSeconds=policy.issue_hygiene.maxCensusAgeSeconds)
        return census if census.status.complete else None

    def _emitIssueClosures(self, runId: str, scan: ScanResult, policy: StewardPolicy) -> dict[str, Any]:
        """Emit one ``forge.close_issue`` per proven, unclosed plan, within the per-run cap.

        Each plan is lane B's closure plan (``closure.planClosures``), carried in the
        debt. The action's params are that plan plus the receipt path, so a driver can
        run ``closure.executeClosure`` on it. Zero-model and zero-network.
        """

        summary: dict[str, Any] = {"emitted": 0, "skipped": [], "deferred": [], "reason": None}
        if not policy.issue_hygiene.writesEnabled:
            # Re-checked at emission: with writes off, proven closures stay debt and no action is recorded.
            summary["reason"] = "issueHygiene.writesEnabled is false; no closure is emitted"
            return summary
        doc, run = self._runIn(runId)
        sets = self._triageSets(scan, run, doc["work"])
        ready = sorted((sets["debts"][debtId] for debtId in sets["issueClosure"]), key=lambda d: d.subject.id)
        if not ready:
            return summary
        try:
            done = donePairs(self.root)
            entries = loadOutcomes(self.root)
        except OutcomeStoreError as exc:
            summary["reason"] = f"closure outcomes unreadable; emitting none: {exc}"
            return summary
        census = self._closureCensus(policy)
        if census is None:
            summary["reason"] = "issue census is not complete at closure time; emitting none"
            return summary
        inFlight = {
            (action["params"].get("key"), action["params"].get("issue"))
            for other in doc["runs"].values()
            for action in other["actions"]
            if action["type"] == CLOSEACTION and action["status"] == "pending"
        }
        budget = policy.issue_hygiene.maxClosuresPerRun - sum(1 for a in run["actions"] if a["type"] == CLOSEACTION)
        # The hourly budget counts every run's receipts, so a fresh run cannot exceed what earlier runs spent (B7 L2).
        # Pending closures of every run count too: they are emitted now and will spend the budget when the driver runs
        # them, so emission never plans more than the gate will allow (B8 H-3c).
        pendingNow = sum(1 for other in doc["runs"].values() for action in other["actions"]
                         if action["type"] == CLOSEACTION and action["status"] == "pending")
        budget = min(budget, hourlyBudget(self.root, self.config.clock(), policy.issue_hygiene) - pendingNow)
        rows = census.byNumber()
        repo = census.document.get("repo") if isinstance(census.document, dict) else None
        if not isinstance(repo, str) or not repo.strip():
            summary["reason"] = "issue census names no repository; emitting none"
            return summary
        receiptPath = (RECEIPTDIRECTORY / f"{runId}.jsonl").as_posix()
        now = self._now()
        for debt in ready:
            digest = str(debt.observed_state.get("manifestDigest", ""))
            for plan in debt.observed_state.get("plans", []):
                key, number, expected = plan["key"], plan["issue"], plan["expectedSnapshot"]
                pair = (key, number)
                if pair in done:
                    summary["skipped"].append({"key": key, "reason": "already closed"})
                    continue
                if pair in inFlight:
                    summary["skipped"].append({"key": key, "reason": "closure already pending"})
                    continue
                if failedAttempts(entries, key, number) >= RETRYLIMIT:
                    summary["skipped"].append({"key": key, "reason": "retry limit reached; needs a human"})
                    continue
                row = rows.get(number)
                live = None if row is None else {
                    "updatedAt": row.get("updatedAt"), "bodySha256": row.get("bodySha256"),
                    "labels": sorted(label for label in row.get("labels", []) if isinstance(label, str)),
                }
                reconciled = {"updatedAt": expected.get("updatedAt"), "bodySha256": expected.get("bodySha256"),
                              "labels": sorted(expected.get("labels") or [])}
                if live != reconciled:
                    summary["skipped"].append({"key": key, "reason": "census snapshot moved; next scan re-observes"})
                    continue
                stepId = f"close:{_hash12(key)}:{manifestEight(digest)}"
                if any(a["stepId"] == stepId for a in run["actions"]):
                    continue
                if budget <= 0:
                    summary["deferred"].append({"key": key, "reason": "policy maxClosuresPerRun for this run is exhausted"})
                    continue
                # Compact: identifiers and digests. The executor rebuilds the comments from the census (B7 D5), and
                # ``itemSha256`` is this closure's own evidence digest, so unrelated census churn does not refuse it (B8 H-3b).
                params = closureAction(plan, receiptPath, digest, repo)

                def apply(d: dict[str, Any], record: dict[str, Any], stepId=stepId, params=params,
                          debtId=debt.id, name=pairKey(key, number), eight=manifestEight(digest)) -> None:
                    self._addAction(record, stepId, CLOSEACTION, debtId, f"{name}@{eight}", params, now)

                self._mutateRun(runId, apply, message="steward full issue closure")
                budget -= 1
                summary["emitted"] += 1
        # The ledger is rewritten on every commit, so a summary carries counts and a short sample, never the list.
        skipped = summary.pop("skipped")
        counts: dict[str, int] = {}
        for entry in skipped:
            counts[entry["reason"]] = counts.get(entry["reason"], 0) + 1
        summary["skipped"] = dict(sorted(counts.items()))
        summary["skippedSample"] = skipped[:10]
        deferred = summary.pop("deferred")
        summary["deferred"] = len(deferred)
        return summary

    def _requireReceipt(self, result: str, outcome: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
        """A terminal closure outcome is trusted only when this checkout's receipts record the same outcome (B7 D7).

        The receipt is written by the executor before the driver reports, in the confined store. A driver
        that reports ``closed`` without a matching receipt, or with a different proof, is refused and the action
        stays pending, so a report cannot close an action on its own word.
        """
        if not isinstance(params.get("receiptPath"), str):
            raise RecordRefused("the closure action names no receipt, so its outcome cannot be verified")
        try:
            receipt = receiptFor(self.root, params["receiptPath"])
        except ActionRefused as exc:
            raise RecordRefused(f"the closure receipt is not in the receipts store: {exc}") from exc
        entry = recordedReceipt(receipt, params["key"], params["issue"])
        matches = entry is not None and entry.get("outcome") == result
        if matches and result == "closed":
            # The outcome carries exactly one proof (closureProven), and the receipt must hold that same proof.
            if outcome.get("commentUrl") is not None:
                matches = entry.get("commentUrl") == outcome["commentUrl"]
            elif outcome.get("commentId") is not None:
                matches = entry.get("commentId") == outcome["commentId"]
            else:
                matches = outcome.get("markerVerified") is True and entry.get("markerVerified") is True
        if not matches:
            raise RecordRefused(f"no receipt records this {result} outcome for the action; it stays pending")
        # Founder ruling #10: a closure is trusted only when its receipt holds the Steward owner and the worker.
        problem = receiptProblem(entry, params)
        if problem is not None:
            raise RecordRefused(f"{problem}; a closure without an attributable, fully proven receipt stays pending")
        return entry

    def _cancelClosuresWhenDisabled(self, runId: str) -> int:
        """Writes switched off, or a rule disabled, ends pending closures here, so the run can settle (B7 D3).

        A cancelled closure is not performed and writes nothing. Its debt is re-observed by the next scan, and it
        is emitted again only when writes are back on. Cancelling releases the run's wait for the driver.
        """
        # Re-read the policy: the runner object may outlive an edit, and a stale "enabled" must not keep a closure alive.
        # An unreadable policy fails closed, so every pending closure is cancelled.
        try:
            hygiene: HygienePolicy | None = StewardPolicy.load(self.root).issue_hygiene
        except PolicyError:
            hygiene = None
        now = self._now()
        cancelled = [0]

        def apply(doc: dict[str, Any], run: dict[str, Any]) -> None:
            for action in run["actions"]:
                if action["status"] != "pending" or action["type"] != CLOSEACTION:
                    continue
                ruleId = action["params"].get("ruleId")
                if hygiene is not None and hygiene.writesEnabled and isinstance(ruleId, str) and hygiene.ruleEnabled(ruleId):
                    continue
                action["status"] = "cancelled"
                action["outcome"] = {"outcome": "cancelled", "reason": "writes-disabled", "at": now}
                for step in run["steps"]:
                    if step.get("stepId") == action["stepId"]:
                        step["status"] = "cancelled"
                cancelled[0] += 1

        self._mutateRun(runId, apply, message="steward full closure cancelled: writes disabled")
        return cancelled[0]

    def _recordCloseIssue(self, runId: str, action: dict[str, Any], outcome: dict[str, Any]) -> Callable:
        result = outcome.get("outcome")
        if result not in OUTCOMES:
            raise RecordRefused(f"forge.close_issue outcome must be one of {list(OUTCOMES)}")
        params = action["params"]
        if outcome.get("key") != params["key"] or outcome.get("issue") != params["issue"]:
            raise RecordRefused("forge.close_issue outcome names a different issue or key than its action")
        commentId = outcome.get("commentId")
        if commentId is not None and (isinstance(commentId, bool) or not isinstance(commentId, int) or commentId <= 0):
            raise RecordRefused("commentId, when given, must be a positive integer")
        receiptEntry: dict[str, Any] = {}
        if result in ("closed", "already-closed"):
            receiptEntry = self._requireReceipt(result, outcome, params)
        if result in ("closed", "already-closed") and not (isinstance(params.get("repo"), str) and params["repo"].strip()):
            raise RecordRefused("the closure action names no repository, so its outcome cannot be verified")
        if result == "closed" and not closureProven(outcome, params["issue"], params.get("repo")):
            raise RecordRefused(
                "a closed outcome must carry exactly one proof of its closing comment: a commentUrl on this issue, "
                "a commentId, or markerVerified true")
        if result in ("failed", "blocked", "refused") and not (isinstance(outcome.get("failure"), str) and outcome["failure"].strip()):
            raise RecordRefused(f"a {result} outcome needs a failure reason")
        reason = outcome.get("reason")
        if result == "refused" and not (isinstance(reason, str) and REASONCODE.fullmatch(reason)):
            raise RecordRefused("a refused outcome needs a machine-readable reason code")
        entry = {
            "outcome": result, "ruleId": params["ruleId"],
            "manifestSha256": params["manifestSha256"], "runId": runId, "stepId": action["stepId"],
            "commentUrl": outcome.get("commentUrl"), "commentId": commentId,
            "markerVerified": outcome.get("markerVerified") is True, "closedAt": outcome.get("closedAt"),
            "failure": scrub(outcome["failure"])[:300] if isinstance(outcome.get("failure"), str) else None,
            "reason": reason if result == "refused" else None,
        }
        if receiptEntry:
            entry["stewardOwner"] = receiptEntry["stewardOwner"]
            entry["worker"] = receiptEntry["worker"]
        key, issue = params["key"], params["issue"]

        def prepared(doc: dict[str, Any], run: dict[str, Any], live: dict[str, Any]) -> None:
            try:
                # Terminal outcomes are never overwritten: a repeat is a no-op, so exactly-once holds.
                writeOutcome(self.root, key, issue, entry)
            except OutcomeStoreError as exc:
                raise RecordRefused(str(exc)) from exc

        return prepared

    # -- forge.merge_pr / forge.close_pr (routine PR maintenance) ----------

    def _emitPrMaintenance(self, runId: str, scan: ScanResult, policy: StewardPolicy) -> dict[str, Any]:
        """Emit at most ONE merge or closure action: integration is sequential because every merge moves the base.

        An action needs a debt whose sensor gates all passed AND an independent verification receipt for that exact head
        and base. Verification is never emitted or assumed here; a debt without one is listed as awaiting it. The action
        carries identifiers only: ``scripts/steward_pr.py gate-*`` re-derives every fact from live GitHub before any write.
        """

        from gaia_cli.steward.prmaintenance import state as prstate
        from gaia_cli.steward.prmaintenance.evaluate import KIND_CLOSURE, KIND_MERGE

        summary: dict[str, Any] = {"emitted": 0, "awaitingVerification": [], "deferred": [], "reason": None}
        pol = policy.pr_maintenance
        if policy.pr_maintenance_error or not pol.writesEnabled or pol.killSwitch or prstate.killSwitchActive(self.root, pol.killSwitch):
            summary["reason"] = "PR maintenance writes are disabled or revoked; nothing is emitted"
            return summary
        run = self._loadRun(runId)
        fresh = scan.fresh_open_debt_ids
        ready = sorted((d for d in scan.open_debts if d.id in fresh and d.kind in (KIND_MERGE, KIND_CLOSURE)),
                       key=lambda d: (str(d.observed_state.get("label") or ""), int(d.observed_state.get("number") or 0)))
        now = self._now()
        for debt in ready:
            st = debt.observed_state
            action = "merge" if debt.kind == KIND_MERGE else "close"
            if not pol.actionEnabled(action):
                continue
            repo, number, head = st["repo"], int(st["number"]), str(st["headSha"])
            # Local outcomes/counters are diagnostics, never shared admission or settlement.
            verified = any(v.get("repo") == repo and v.get("number") == number and v.get("action") == action
                           and v.get("headSha") == head and v.get("baseSha") == st["baseSha"] and v.get("verdict") == "pass"
                           for v in prstate.readRecords(self.root, "verifications"))
            if not verified:
                summary["awaitingVerification"].append({"number": number, "headSha": head[:12], "disposition": debt.kind})
                continue
            stepId = f"pr-{action}:{repo}#{number}:{head[:12]}"
            if any(a["stepId"] == stepId for a in run["actions"]):
                continue
            params = {"repo": repo, "number": number, "headSha": head, "baseRef": st["baseRef"], "baseSha": st["baseSha"],
                      "producerId": st["producerId"], "action": action, "evaluationSha256": st.get("evaluationSha256"),
                      **({"reason": st["closureReason"], "replacement": st["replacement"]} if action == "close" else {})}

            def apply(d: dict[str, Any], record: dict[str, Any], stepId=stepId, params=params, debtId=debt.id,
                      key=f"{repo}#{number}@{head[:12]}", merging=(action == "merge")) -> None:
                if merging:
                    self._addAction(record, stepId, MERGEACTION, debtId, key, params, now)
                else:
                    self._addAction(record, stepId, CLOSEPRACTION, debtId, key, params, now)

            self._mutateRun(runId, apply, message="steward full pr maintenance")
            summary["emitted"] = 1
            break
        summary["awaitingVerification"] = summary["awaitingVerification"][:20]
        summary["deferred"] = summary["deferred"][:20]
        return summary

    def _recordPrWrite(self, runId: str, action: dict[str, Any], outcome: dict[str, Any]) -> Callable:
        """Bind every success/already-* to validated shared subject/evidence, never local JSONL."""

        params = action["params"]
        result = outcome.get("state")
        if result not in ("merged", "closed", "already-merged", "already-closed", "failed", "refused", "aborted", "unknown", "quarantined", "possibly-sent"):
            raise RecordRefused(f"{action['type']} outcome state must be merged, closed, already-*, failed, refused or aborted")
        if outcome.get("repo") != params["repo"] or outcome.get("number") != params["number"]:
            raise RecordRefused(f"{action['type']} outcome names a different pull request than its action")
        if result in ("failed", "refused", "aborted") and not (isinstance(outcome.get("reason"), str) and outcome["reason"].strip()):
            raise RecordRefused(f"a {result} outcome needs a reason")
        operation = None
        attachedId = params.get("operationId")
        reportedId = outcome.get("operationId")
        if attachedId is not None and "operationId" in outcome and reportedId != attachedId:
            raise RecordRefused("operation id conflicts with the attached shared operation")
        operationId = attachedId if attachedId is not None else reportedId
        expectedParams = copy.deepcopy(params)
        success = result in ("merged", "closed", "already-merged", "already-closed")
        if not success and operationId is None and result in ("failed", "refused", "aborted"):
            from gaia_cli.steward import ledger
            from gaia_cli.steward.prmaintenance.executor import makeExecutor
            try:
                coordinator = (self.config.prCoordinatorFactory() if self.config.prCoordinatorFactory
                               else makeExecutor(self.root).coordinator)
                if coordinator.binding.namespace.repositoryName != params["repo"]:
                    raise ValueError("shared repository mismatch")
                # This is a snapshot, not an atomic transaction with the local
                # run CAS. Actions do not contain immutable PR/replacement IDs;
                # a possible match must therefore block rather than guess them.
                shared = coordinator.inspect()
                for item in shared["operations"].values():
                    subject = item["subject"]
                    same = ((subject["number"], subject["headSha"], subject["action"], subject["baseRef"], subject["baseSha"], subject["producerId"]) ==
                            (params["number"], params["headSha"], params["action"], params["baseRef"], params["baseSha"], params["producerId"])
                            and (subject["action"] != "close" or (subject["reason"] == params.get("reason")
                                 and (subject["replacement"] or {}).get("number") == params.get("replacement"))))
                    outstanding = item["runId"] == runId and item["state"] in ("reserved", "intent", "possibly-sent", "unknown", "quarantined")
                    # A matching committed effect (even one that completed before this action was attached to it) is
                    # never contradicted by an uncorrelated failure, from this run or any other: reconcile instead.
                    effective = item["state"] in ("completed-effect", "observed-terminal")
                    if same and (outstanding or effective):
                        raise ValueError("matching shared operation is outstanding or already effective")
            except (ledger.LedgerUnavailable, ValueError, KeyError, OSError) as exc:
                raise RecordRefused("shared operation status unavailable, outstanding or already effective; action stays pending "
                                    "(reconcile with the operation's evidence)") from exc
        if success or operationId is not None or result in ("unknown", "quarantined", "possibly-sent"):
            from gaia_cli.steward.prmaintenance import coordination as critical
            from gaia_cli.steward.prmaintenance.executor import makeExecutor
            try:
                critical.sha(operationId)
                coordinator = (self.config.prCoordinatorFactory() if self.config.prCoordinatorFactory
                               else makeExecutor(self.root).coordinator)
                operation = coordinator.inspect()["operations"].get(operationId)
                if operation is None or coordinator.binding.namespace.repositoryName != params["repo"]:
                    raise ValueError("unknown shared operation")
                subject = operation["subject"]
                if (subject["number"], subject["headSha"], subject["action"], subject["baseRef"], subject["baseSha"], subject["producerId"]) != (
                        params["number"], params["headSha"], params["action"], params["baseRef"], params["baseSha"], params["producerId"]):
                    raise ValueError("operation subject mismatch")
                if subject["action"] == "close" and (subject["reason"] != params.get("reason")
                        or (subject["replacement"] or {}).get("number") != params.get("replacement")):
                    raise ValueError("closure proof/request mismatch")
                if success:
                    expected = "merge" if result in ("merged", "already-merged") else "close"
                    if (subject["action"] != expected or operation["state"] not in ("completed-effect", "observed-terminal")
                            or outcome.get("evidenceSha256") != critical.digest(operation["evidence"])):
                        raise ValueError("terminal evidence mismatch")
                    if expected == "merge":
                        evidence = json.loads(operation["evidence"]["detail"])
                        if not evidence.get("parentsVerified") or not evidence.get("mergeCommitSha"):
                            raise ValueError("matching merge parent proof missing")
                        if outcome.get("mergeCommitSha", evidence["mergeCommitSha"]) != evidence["mergeCommitSha"]:
                            raise ValueError("merge commit mismatch")
                elif result in ("unknown", "quarantined", "possibly-sent") and operation["state"] not in critical.PENDING:
                    raise ValueError("not an outstanding sender")
                elif result in ("failed", "refused", "aborted") and operation["state"] in ("completed-effect", "observed-terminal"):
                    raise ValueError("a failure report cannot contradict a shared effect")
            except (critical.CoordinationError, ValueError, KeyError, OSError) as exc:
                raise RecordRefused("no recorded shared terminal/outstanding operation matches this report; action stays pending") from exc

        def prepared(doc: dict[str, Any], run: dict[str, Any], live: dict[str, Any]) -> None:
            # Revalidate the snapshot on every CAS attempt; shared inspection stays
            # outside this pure mutator. A concurrent attachment must be retried.
            if live["params"] != expectedParams:
                raise RecordRefused("pull request action changed while recording; retry the report")
            if operation is not None:
                live["params"]["operationId"] = operation["operationId"]
                live["sharedState"] = operation["state"]
                if operation["state"] in ("reserved", "intent", "possibly-sent", "unknown", "quarantined"):
                    live["keepPending"] = True

        return prepared

    def _floorStatus(self, runId: str) -> dict[str, Any]:
        """Does this run's integration branch pass the same floor as a landing?

        Every phase that can emit an action (Class A landing, Class B dispatch,
        verification and integration) asks this first, so that no action is ever
        offered against a target the landing code itself would refuse: nothing
        configured, `main`/`master`, the remote's default branch (asked of the
        remote itself), or a branch that cannot be fetched. The answer is
        recorded on the run, and a failure puts the landing-target decision in
        the run record for the desk.
        """

        run = self._loadRun(runId)
        if run.get("floor") is not None:
            return run["floor"]
        branch = run["integrationBranch"]
        if not branch:
            result = {"ok": False, "branch": None, "reason": "landing target not configured"}
        else:
            from gaia_cli.steward import landing

            try:
                landing._assert_base_allowed(self.root, branch, self.config.remote)
                landing._fetch_base(self.root, self.config.remote, branch)
                result = {"ok": True, "branch": branch, "reason": None}
            except landing.LandingError as exc:
                result = {"ok": False, "branch": branch, "reason": f"landing target refused: {exc}"}

        def apply(doc: dict[str, Any], record: dict[str, Any]) -> None:
            record["floor"] = result

        self._mutateRun(runId, apply, message="steward full floor")
        return result

    def _refusedByFloor(self, runId: str, floor: dict[str, Any]) -> None:
        """Put the landing-target decision in the run record, because work was actually refused.

        A clean repository with no target configured has nothing to land, so it asks
        the founder nothing; the decision exists only when the floor stopped real work.
        """

        decision = {
            "type": "landing-target", "reason": floor["reason"],
            "question": "Choose the integration branch Steward work lands on "
                        "(--integration-branch or GAIA_STEWARD_INTEGRATION_BRANCH).",
        }

        def apply(doc: dict[str, Any], record: dict[str, Any]) -> None:
            if decision not in record["decisions"]:
                record["decisions"].append(decision)

        self._mutateRun(runId, apply, message="steward full landing-target decision")

    def _blockWork(self, runId: str, debt: Debt, reason: str, decision: dict[str, Any] | None = None) -> None:
        now = self._now()

        def apply(doc: dict[str, Any], run: dict[str, Any]) -> None:
            self._ensureWork(doc, run, debt, now, routine=self._routineLabel(debt))
            self._setState(doc, debt.id, "blocked", now, reason)
            if decision and decision not in run["decisions"]:
                run["decisions"].append(decision)

        self._mutateRun(runId, apply, message="steward full blocked")

    def _routineLabel(self, debt: Debt) -> str:
        policy = self._policyLoaded()
        if debt.kind == ISSUECLOSUREKIND:
            return ISSUEROUTINE
        rule = policy.dispatch_rule_for(debt.kind)
        if rule is not None:
            return rule.routine
        executor = policy.executor_for(debt.kind)
        return executor.id if executor is not None else debt.kind

    def _recordIntent(self, runId: str, debt: Debt, plan: Any, stepId: str) -> None:
        now = self._now()

        def apply(doc: dict[str, Any], run: dict[str, Any]) -> None:
            self._ensureWork(doc, run, debt, now, routine=self._routineLabel(debt),
                             branch=plan.branch, baseBranch=plan.base_branch, pushed=False)
            if doc["work"][debt.id]["state"] != "queued":
                self._setState(doc, debt.id, "queued", now, f"landing {plan.branch} (re)attempted")
            self._addStep(run, {
                "stepId": stepId, "kind": "landing", "status": "intent", "idempotencyKey": plan.branch,
                "debtId": debt.id, "branch": plan.branch, "base": plan.base_branch, "at": now,
            })

        self._mutateRun(runId, apply, message="steward full class_a intent")

    def _failLanding(self, runId: str, debt: Debt, stepId: str, reason: str) -> None:
        now = self._now()

        def apply(doc: dict[str, Any], run: dict[str, Any]) -> None:
            for step in run["steps"]:
                if step["stepId"] == stepId:
                    step.update(status="failed", reason=reason, at=now)
            self._setState(doc, debt.id, "blocked", now, reason)

        self._mutateRun(runId, apply, message="steward full class_a blocked")

    def _emitPullRequestAction(self, runId: str, item: dict[str, Any], base: str) -> None:
        now = self._now()
        bodyPath = self._writePrBody(runId, item)

        def apply(doc: dict[str, Any], run: dict[str, Any]) -> None:
            self._addAction(run, f"open_pr:{item['branch']}", "forge.open_pr", item["debtId"], item["branch"], {
                "head": item["branch"], "base": base,
                "title": f"chore(steward): repair {item.get('kind', 'drift')}",
                "bodyPath": bodyPath, "idempotencyKey": item["branch"], "ifExists": "record-existing",
            }, now)

        self._mutateRun(runId, apply, message="steward full open_pr")

    def _writePrBody(self, runId: str, item: dict[str, Any]) -> str:
        path = self._runDirectory(runId) / f"{_hash12(item['branch'])}.pr.md"
        path.write_text(
            f"Gaia Steward Class A mechanical repair of `{item.get('kind')}`.\n\n"
            f"- Debt: `{item['debtId']}`\n- Branch: `{item['branch']}`\n"
            f"- Run: `{runId}`\n\nOpened by the zero-model Steward runner; the diff is the\n"
            "executor's writable path only and parity was proven by the observing sensor.\n",
            encoding="utf-8",
        )
        return self._relative(path)

    def _confirmLanding(self, runId: str, debt: Debt, plan: Any, stepId: str, result: Any,
                        pushing: bool, base: str) -> dict[str, Any]:
        now = self._now()
        status = result.status
        remote = status == "branch-pushed" or (status == "already-exists" and pushing)
        bodyPath = self._writePrBody(runId, {"kind": debt.kind, "debtId": debt.id, "branch": plan.branch}) if remote else None
        record = {"debtId": debt.id, "result": status, "branch": plan.branch, "commit": result.commit,
                  "reason": result.reason}

        def apply(doc: dict[str, Any], run: dict[str, Any]) -> None:
            item = doc["work"][debt.id]
            for step in run["steps"]:
                if step["stepId"] == stepId:
                    step.update(status="done" if status != "blocked" else "failed", at=now, result=result.to_dict())
            if status == "blocked":
                self._setState(doc, debt.id, "blocked", now, result.reason)
                return
            if status == "no_change":
                item["branch"] = None
                self._setState(doc, debt.id, "no_change", now,
                               f"{result.reason}; this checkout lags {base} or already matches canonical")
                return
            item["branchHead"] = result.commit
            item["pushed"] = remote
            self._setState(doc, debt.id, "proposed", now,
                           f"branch {plan.branch} {'pushed' if remote else 'committed locally (not pushed)'}")
            run["branches"].append({"branch": plan.branch, "debtId": debt.id, "commit": result.commit, "pushed": remote})
            run["mutated"] = True
            if remote:
                self._addAction(run, f"open_pr:{plan.branch}", "forge.open_pr", debt.id, plan.branch, {
                    "head": plan.branch, "base": base,
                    "title": f"chore(steward): repair {debt.kind}",
                    "bodyPath": bodyPath, "idempotencyKey": plan.branch, "ifExists": "record-existing",
                }, now)

        self._mutateRun(runId, apply, message="steward full class_a confirmed")
        return record

    # -- class B ---------------------------------------------------------

    def _dispatchView(self, lane: Lane, eligible: set[str]) -> Lane:
        entries = tuple(e for e in lane.entries if e.state != "queued" or e.debt_id in eligible)
        return Lane(entries=entries, policy=lane.policy)

    def _chooseCandidate(
        self,
        doc: dict[str, Any],
        scan: ScanResult,
        eligible: set[str],
        now: str,
        *,
        run: Mapping[str, Any] | None = None,
        lanePolicy: LanePolicy | None = None,
    ) -> tuple[Lane, Any, str]:
        policy = self._policyLoaded()
        effectiveLanePolicy = lanePolicy if lanePolicy is not None else self._effectiveDispatchCaps(policy, run)[1]
        lane = load_lane(doc["lane"], effectiveLanePolicy)
        kinds = {rule.debt_kind: rule.id for rule in policy.dispatch_rules.values()}
        fresh = tuple(d for d in scan.open_debts if d.id in scan.fresh_open_debt_ids)
        lane = reconcile(lane, open_debts=fresh, dispatchable_kinds=kinds, now=now)
        for entry in lane.escalated:
            item = doc["work"].get(entry.debt_id)
            if item is not None and item["state"] not in {"escalated", "resolved"}:
                self._setState(doc, entry.debt_id, "escalated", now, "the shared lane escalated this debt")
        # maxInFlight bounds *unreviewed* work, not merely open builds: verified work that the
        # lead has not integrated is still waiting on a person. Count it from the work items
        # too, so a lane entry that was closed early can never free the slot.
        unreviewed = sum(
            1 for item in doc["work"].values()
            if item.get("authority") == "B" and item["state"] in {"building", "verified"}
        )
        if unreviewed >= effectiveLanePolicy.max_in_flight:
            return lane, None, (
                f"{unreviewed} dispatch(es) are building or verified but not integrated, at the "
                f"maxInFlight ceiling of {effectiveLanePolicy.max_in_flight}"
            )
        entry, reason = next_dispatchable(self._dispatchView(lane, eligible), now=now)
        return lane, entry, reason

    def _phaseClassB(self, runId: str) -> bool:
        run = self._loadRun(runId)
        if self._pending(run, "agent.build"):
            return False
        # Deterministic, zero-model PR stewardship comes first and is bounded by its own budget, never the dispatch lane's.
        # A merge or closure waiting on its driver holds this phase. It cannot starve the lane: an awaiting run keeps the run lease only
        # until its TTL, after which the next run adopts the work and marks the stale action superseded (the same rule as every action).
        if self._pending(run, MERGEACTION) or self._pending(run, CLOSEPRACTION):
            return False
        prScan = self._scanFor(runId)
        # --no-agents means no model dispatch AND no merge or closure action: a run that promised no agents never writes a PR.
        if run["options"]["agents"] and not self._blockedByCoverage(prScan):
            prSummary = self._emitPrMaintenance(runId, prScan, self._policyLoaded())
            if prSummary["emitted"] or prSummary["awaitingVerification"] or prSummary["deferred"]:
                self._mutateRun(runId, lambda _d, record: record.__setitem__("prMaintenance", prSummary), message="steward full pr summary")
            if prSummary["emitted"]:
                return False
        if not run["options"]["agents"]:
            return self._finish(runId, "class_b", {"status": "skipped", "reason": "agents disabled (--no-agents)"})
        scan = self._scanFor(runId)
        policy = self._policyLoaded()
        unknown = self._blockedByCoverage(scan)
        if unknown:
            def refuse(_doc: dict[str, Any], record: dict[str, Any]) -> None:
                record["coverageBlocked"] = True

            return self._finish(runId, "class_b", {
                "status": "blocked", "reason": "sensor coverage is unknown; refusing Class B dispatch",
                "coverageUnknown": unknown}, refuse)
        floor = self._floorStatus(runId)
        if not floor["ok"]:
            doc, run = self._runIn(runId)
            sets = self._triageSets(scan, run, doc["work"])
            if sets["classB"] or any(i.get("authority") == "B" and i["state"] in {"building", "verified"}
                                     for i in doc["work"].values()):
                self._refusedByFloor(runId, floor)
            return self._finish(runId, "class_b", {
                "status": "blocked", "reason": floor["reason"], "floor": False,
                "detail": "no Class B action is emitted without a valid integration branch"})
        self._expireStuck(runId)
        # Everything from here to the first write is one decision on one snapshot.
        doc, run = self._runIn(runId)
        maxDispatches, lanePolicy = self._effectiveDispatchCaps(policy, run)
        builds = sum(1 for s in run["steps"] if s["kind"] == "agent.build")
        # One run hands out its builds as a single parallel batch (up to maxDispatchesPerRun,
        # and never past the lane's maxInFlight). Once any build exists in this run the batch
        # is spent: re-entering this phase after the drivers record their outcomes must go on
        # to verification, not top the batch up one build at a time.
        if builds >= 1:
            return self._finish(runId, "class_b", {
                "status": "ok", "dispatched": None,
                "reason": f"this run already dispatched {builds} (maxDispatchesPerRun {maxDispatches})"})
        remaining = maxDispatches - builds

        sets = self._triageSets(scan, run, doc["work"])
        eligible = set(sets["classB"])
        now = self._now()

        # Adoption: building work whose build outcome never arrived (abandoned run).
        adopted = 0
        active_scan = scan
        from gaia_cli.steward.routing import _is_scan_fresh
        for item in sorted(doc["work"].values(), key=lambda value: value["debtId"]):
            if adopted >= remaining:
                break
            if item["state"] == "building" and not item.get("build") and item.get("authority") == "B" and item.get("dispatchId"):
                if not _is_scan_fresh(active_scan, self.root, policy=policy, controller=self._controllerInstance()):
                    active_scan = self._controllerInstance().scan(self.root)
                    self._hold(runId, active_scan)
                ok, active_scan = self._reemitBuild(runId, item, scan=active_scan)
                if active_scan is not scan:
                    scan = active_scan
                    self._hold(runId, scan)
                if ok:
                    adopted += 1
        if adopted:
            return False

        handed: list[dict[str, Any]] = []
        stop = ""
        while len(handed) < remaining:
            # Choosing marks lane escalations on the document it is given, so it works on its own copy of the snapshot.
            doc, curRun = self._runIn(runId)
            doc = copy.deepcopy(doc)
            self._validateRunCampaignDecisions(curRun, policy)
            _, lanePolicy = self._effectiveDispatchCaps(policy, curRun)
            lane, candidate, reason = self._chooseCandidate(doc, scan, eligible, now, lanePolicy=lanePolicy)
            if candidate is None:
                stop = reason
                if not handed:
                    def keepLane(d: dict[str, Any], _run: dict[str, Any]) -> None:
                        self._validateRunCampaignDecisions(_run, policy)
                        _, freshLanePolicy = self._effectiveDispatchCaps(policy, _run)
                        _lane, _entry, _reason = self._chooseCandidate(d, scan, eligible, now, lanePolicy=freshLanePolicy)
                        set_lane(d, lane_document(_lane))

                    self._mutateRun(runId, keepLane, message="steward full lane")
                break
            outcome, stop, active_scan = self._dispatchCandidate(runId, scan, eligible, sets["debts"][candidate.debt_id], candidate, now)
            if active_scan is not scan:
                scan = active_scan
                self._hold(runId, scan)
                doc, run = self._runIn(runId)
                sets = self._triageSets(scan, run, doc["work"])
                eligible = set(sets["classB"])
            if outcome.get("dispatched") is None:
                break
            handed.append(outcome)
        if not handed and stop.startswith("BLOCKED: provenance unavailable"):
            def provenanceBlocked(_doc: dict[str, Any], record: dict[str, Any]) -> None:
                record["provenanceBlocked"] = stop

            return self._finish(runId, "class_b", {"status": "blocked", "reason": stop, "dispatched": None},
                                provenanceBlocked)
        if not handed:
            return self._finish(runId, "class_b", {"status": "ok", "dispatched": None, "reason": stop})

        def record(_d: dict[str, Any], run: dict[str, Any]) -> None:
            self._validateRunCampaignDecisions(run, policy)
            first = handed[0]
            summary: dict[str, Any] = {
                "status": "awaiting-build", "dispatched": first["dispatched"],
                "dispatchId": first["dispatchId"], "stepId": first["stepId"],
            }
            if len(handed) > 1:
                summary["dispatchedAll"] = [dict(h) for h in handed]
            if stop:
                summary["stopReason"] = stop
            run["phases"]["class_b"] = summary

        self._mutateRun(runId, record, message="steward full class_b dispatch")
        _checkpoint("class_b.dispatched")
        return False

    def _dispatchCandidate(self, runId: str, scan: ScanResult, eligible: set[str], debt: Debt, candidate: Any,
                           now: str) -> tuple[dict[str, Any], str, ScanResult]:
        """Render and emit one build for the lane's chosen candidate; the outcome says whether it landed."""

        from gaia_cli.steward.routing import RoutingError, render_dispatch_prompt

        policy = self._policyLoaded()
        try:
            result, prompt = render_dispatch_prompt(
                self.root,
                debt.id,
                controller=self._controllerInstance(),
                policy=policy,
                scan=scan,
            )
        except RoutingError as exc:
            return {"dispatched": None}, f"dispatch not rendered: {exc}", scan
        if result.scan is not scan:
            self._hold(runId, result.scan)
        packet = result.artifact
        rule = policy.dispatch_rule_for(debt.kind)
        assert rule is not None
        _checkpoint("class_b.rendered")
        evidencePointer: dict[str, Any] | None = None
        if self.config.evidence == "git":
            # Boundary 1. The original scan and dispatch receipts must be durable and read back BEFORE
            # a builder can be told about this work or the lane moves; otherwise the authority that
            # commissioned it dies with this container.
            from gaia_cli.steward.custody import CustodyError
            from gaia_cli.steward.custody_ops import publishDispatch, writerRecord

            try:
                published = publishDispatch(
                    self.root, self._custody(), debt.id,
                    writer=writerRecord(role="lead", agentId=self.config.holder, model=None, effort=None, runId=runId),
                    scanRaw=result.scan.receipt_path.read_bytes(), dispatchRaw=result.receipt_path.read_bytes(),
                    prompt=prompt,
                )
            except CustodyError as exc:
                return {"dispatched": None, "blocked": True}, exc.blocked(), result.scan
            evidencePointer = {"dispatchBundle": published.bundleId, "evidenceCommit": published.commit}
        slug = _hash12(debt.id)
        promptPath = self._runDirectory(runId) / f"build-{slug}.prompt.md"
        branchName = f"steward/b/{debt.kind.replace('_', '-')}-{slug}"
        outputs = self._buildOutputs(runId, slug)
        promptPath.write_text(withHandoff(prompt, base=self._loadRun(runId)["integrationBranch"],
                                          branch=branchName, **outputs), encoding="utf-8")
        attempt = candidate.attempts + 1
        outcome: dict[str, Any] = {}

        def commit(d: dict[str, Any], record: dict[str, Any]) -> None:
            outcome.clear()
            active_scan = result.scan
            if active_scan is not scan:
                active_sets = self._triageSets(active_scan, record, d["work"])
                active_eligible = set(active_sets["classB"])
                active_debt = active_sets["debts"].get(debt.id)
            else:
                active_eligible = eligible
                active_debt = debt
            if active_debt is None:
                outcome.update(dispatched=None, reason="debt is no longer eligible after rescan")
                return
            laneNow, chosen, why = self._chooseCandidate(d, active_scan, active_eligible, now, run=record)
            if chosen is None or chosen.debt_id != debt.id:
                set_lane(d, lane_document(laneNow))
                outcome.update(dispatched=None, reason=f"the lane changed during rendering: {why}")
                return
            laneNow = mark_dispatched(laneNow, laneNow.by_id(debt.id), dispatch_id=packet.dispatch_id, now=now)
            set_lane(d, lane_document(laneNow))
            self._ensureWork(d, record, active_debt, now, routine=rule.routine, branch=branchName,
                             dispatchId=packet.dispatch_id, promptPath=self._relative(promptPath),
                             baseBranch=record["integrationBranch"], attempt=attempt, dispatchedAt=now)
            d["work"][debt.id]["build"] = None
            d["work"][debt.id]["verification"] = None
            if evidencePointer is not None:
                d["work"][debt.id]["evidence"] = dict(evidencePointer)
            else:
                d["work"][debt.id].pop("evidence", None)
            self._setState(d, debt.id, "building", now, f"dispatched as {packet.dispatch_id} (attempt {attempt})")
            stepId = f"build:{slug}:{attempt}"
            self._addAction(record, stepId, "agent.build", debt.id, f"{packet.dispatch_id}:{attempt}", {
                "debtId": debt.id, "dispatchId": packet.dispatch_id,
                "promptPath": self._relative(promptPath), "base": record["integrationBranch"],
                "attempt": attempt, "branch": branchName, "allowedModels": list(self._allowedModels("builder", record)), "effortRequired": True,
                "outputs": dict(outputs),
            }, now)
            outcome.update(dispatched=debt.id, dispatchId=packet.dispatch_id, stepId=stepId)

        self._mutateRun(runId, commit, message="steward full class_b dispatch")
        return dict(outcome), str(outcome.get("reason", "")), result.scan

    def _buildOutputs(self, runId: str, slug: str) -> dict[str, str]:
        return {"diffPath": f".gaia/steward/full/{runId}/build-{slug}.diff",
                "proofPath": f".gaia/steward/full/{runId}/build-{slug}.proof.json"}

    def _reemitBuild(self, runId: str, item: dict[str, Any], scan: ScanResult | None = None) -> tuple[bool, ScanResult | None]:
        now = self._now()
        slug = _hash12(item["debtId"])
        previous = item.get("promptPath")
        prompt: str | None = None
        active_scan = scan
        if previous and (self.root / previous).is_file():
            prompt = (self.root / previous).read_text(encoding="utf-8")
        elif self.config.evidence == "git":
            # Adopting abandoned work after its container is gone: the original authenticated dispatch is the
            # only source. No render_dispatch_prompt here: that would mint a new dispatch under today's policy.
            from gaia_cli.steward.custody import CustodyError, CustodyRefused
            from gaia_cli.steward.custody_ops import originalPrompt

            pointer = item.get("evidence") or {}
            try:
                if not pointer.get("dispatchBundle"):
                    raise CustodyRefused(f"work for {item['debtId']} has no durable dispatch bundle")
                prompt = originalPrompt(
                    self._custody(), item["debtId"], dispatchBundle=pointer["dispatchBundle"],
                    dispatchId=item["dispatchId"],
                )
            except CustodyError as exc:
                reason = exc.blocked()

                def blockAdoption(_doc: dict[str, Any], record: dict[str, Any]) -> None:
                    record["provenanceBlocked"] = reason

                self._mutateRun(runId, blockAdoption, message="steward full adoption blocked")
                return False, active_scan
        else:
            from gaia_cli.steward.routing import RoutingError, render_dispatch_prompt

            try:
                result, prompt = render_dispatch_prompt(
                    self.root, item["debtId"], controller=self._controllerInstance(), scan=active_scan
                )
                active_scan = result.scan
            except RoutingError:
                prompt = None
        if prompt is None:
            return False, active_scan
        outputs = self._buildOutputs(runId, slug)
        path = self._runDirectory(runId) / f"build-{slug}.prompt.md"
        path.write_text(withHandoff(prompt, base=self._loadRun(runId)["integrationBranch"],
                                    branch=item.get("branch") or f"steward/b/{item['kind'].replace('_', '-')}-{slug}",
                                    **outputs), encoding="utf-8")
        promptPath = self._relative(path)

        def apply(doc: dict[str, Any], run: dict[str, Any]) -> bool:
            live = doc["work"].get(item["debtId"])
            if (live is None or live["state"] != "building" or live.get("build")
                    or live.get("dispatchId") != item["dispatchId"] or live.get("attempt") != item.get("attempt")):
                return False  # its outcome arrived while the prompt was being restored; there is nothing left to offer
            self._addAction(run, f"build:{slug}:{item.get('attempt', 1)}", "agent.build", item["debtId"],
                            f"{item['dispatchId']}:{item.get('attempt', 1)}", {
                "debtId": item["debtId"], "dispatchId": item["dispatchId"], "promptPath": promptPath,
                "base": run["integrationBranch"], "attempt": item.get("attempt", 1), "branch": item.get("branch"),
                "allowedModels": list(self._allowedModels("builder", run)), "effortRequired": True,
                "outputs": dict(outputs),
            }, now)
            summary = run["phases"].get("class_b") or {}
            adoptedIds = [*summary.get("adoptedAll", [summary["dispatched"]] if summary.get("adopted") else []), item["debtId"]]
            run["phases"]["class_b"] = {"status": "awaiting-build", "dispatched": adoptedIds[0], "adopted": True}
            if len(adoptedIds) > 1:
                run["phases"]["class_b"]["adoptedAll"] = adoptedIds
            live["runId"] = runId
            return True

        return bool(self._mutateRun(runId, apply, message="steward full class_b adopt")), active_scan

    # -- verify ----------------------------------------------------------

    def _verifierPromptNoChange(self, item: dict[str, Any], debt: dict[str, Any] | None) -> str:
        evidence = json.dumps(debt or {"id": item["debtId"], "kind": item.get("kind")}, indent=2, sort_keys=True)
        return (
            "# Steward independent verification - no-change claim\n\n"
            "A builder reports that the finding below does **not** reproduce, so it changed nothing.\n"
            "You have not seen the builder's reasoning, on purpose. Independently check, from current\n"
            "repository state, whether the condition the sensor reported is real.\n\n"
            f"Finding:\n\n```json\n{evidence}\n```\n\n"
            "Reply with `accept` (the finding does not reproduce), `reject` (it reproduces; the builder\n"
            "missed it) or `escalate`, plus a rationale citing what you ran and observed.\n"
        )

    def _expireStuck(self, runId: str) -> list[str]:
        """Escalate dispatches that have been `building` longer than STUCKBUILDINGSECONDS.

        A build that never produces a verifiable outcome would otherwise hold its
        maxInFlight slot for ever. The lane entry is escalated (leaving the agent
        lane for the founder's desk) and the work item follows it.
        """

        policy = self._policyLoaded()
        now = self._now()
        expired: list[str] = []

        def apply(doc: dict[str, Any], run: dict[str, Any]) -> None:
            _, lanePolicy = self._effectiveDispatchCaps(policy, run)
            lane = load_lane(doc["lane"], lanePolicy)
            changed = False
            for debtId, item in sorted(doc["work"].items()):
                if item.get("authority") != "B" or item["state"] != "building":
                    continue
                since = item.get("dispatchedAt") or item.get("updatedAt") or item.get("createdAt")
                if since is None or (parseTime(now) - parseTime(since)).total_seconds() <= STUCKBUILDINGSECONDS:
                    continue
                reason = f"building for more than {STUCKBUILDINGSECONDS // 3600}h without a verified outcome"
                deferral = item.pop("lastDeferral", None)
                if deferral:
                    reason = f"{reason}; last deferral: {deferral}"
                entry = lane.by_id(debtId)
                if entry is not None and entry.state == "dispatched":
                    lane = record_verdict(lane, debtId, "escalate", now=now, note=reason)
                    changed = True
                self._setState(doc, debtId, "escalated", now, reason)
                expired.append(debtId)
            if changed:
                set_lane(doc, lane_document(lane))

        self._mutateRun(runId, apply, message="steward full stuck")
        return expired

    def _phaseVerify(self, runId: str) -> bool:
        floor = self._floorStatus(runId)
        if not floor["ok"]:
            if any(i.get("authority") == "B" and i["state"] in {"building", "verified"}
                   for i in self._load()["work"].values()):
                self._refusedByFloor(runId, floor)
            return self._finish(runId, "verify", {
                "status": "blocked", "reason": floor["reason"], "floor": False,
                "detail": "no verification or integration action is emitted without a valid integration branch"})
        expired = self._expireStuck(runId)
        policy = self._policyLoaded()
        deferred: list[dict[str, Any]] = []
        results: list[dict[str, Any]] = []
        with SharedObservation(self.root, self._controllerInstance()) as shared:
            for debtId in sorted(self._load()["work"]):
                # Each item is its own decision: the work item and the run come from one snapshot, read after the last write.
                doc, run = self._runIn(runId)
                item = doc["work"].get(debtId)
                if item is None or item.get("authority") != "B":
                    continue
                if item["state"] == "verified":
                    held = any(a["debtId"] == debtId and a["type"] == "lead.integrate" for a in run["actions"])
                    if not held:
                        self._emitIntegrateFor(runId, debtId)
                    continue
                if item["state"] != "building" or not item.get("build"):
                    continue
                if any(a["debtId"] == debtId and a["type"] == "agent.verify" and a["status"] == "pending" for a in run["actions"]):
                    continue
                # A queue of verifications can outlive a census, so each one starts on a census that will outlast it. The
                # result is applied only if the ledger still holds this build (`_sameBuild`).
                self._refreshCensuses(runId, "verify")
                results.append(self._verifyOne(runId, item, deferred, policy, shared))

        def store(doc: dict[str, Any], record: dict[str, Any]) -> None:
            record["deferred"] = deferred
            reasons = {entry["debtId"]: entry["reason"] for entry in deferred}
            for result in results:
                work = doc["work"][result["debtId"]]
                if result["debtId"] in reasons:
                    work["lastDeferral"] = reasons[result["debtId"]]
                else:
                    work.pop("lastDeferral", None)

        summary = {"results": results, "deferred": deferred, "expired": expired}
        if shared.rootReused or shared.baseReused:
            # How many full scans of an identical checkout and unpatched tree this pass did not repeat.
            summary["scansShared"] = {"checkout": shared.rootReused, "unpatched": shared.baseReused}
        run = self._loadRun(runId)
        if self._pending(run, "agent.verify"):
            def awaiting(d: dict[str, Any], record: dict[str, Any]) -> None:
                store(d, record)
                record["phases"]["verify"] = dict(summary, status="awaiting-verifier")

            self._mutateRun(runId, awaiting, message="steward full verify awaiting")
            return False
        return self._finish(runId, "verify", dict(summary, status="deferred" if deferred else "ok"), store)

    def _emitIntegrateFor(self, runId: str, debtId: str) -> None:
        now = self._now()

        def apply(doc: dict[str, Any], run: dict[str, Any]) -> None:
            item = doc["work"].get(debtId)
            if item is not None and item["state"] == "verified":
                self._emitIntegrate(run, item, now)

        self._mutateRun(runId, apply, message="steward full integrate")

    @staticmethod
    def _sameBuild(work: Mapping[str, Any] | None, item: Mapping[str, Any]) -> bool:
        """Whether the ledger still holds the very build that was just judged."""

        return (work is not None and work["state"] == "building" and bool(work.get("build"))
                and work["build"] == item["build"] and work.get("dispatchId") == item.get("dispatchId")
                and work.get("attempt") == item.get("attempt"))

    def _movedOn(self, debtId: str) -> dict[str, Any]:
        return {"debtId": debtId, "result": "superseded",
                "reason": "the work item changed in the ledger while its build was being verified; this result was dropped"}

    def _verifyOne(self, runId: str, item: dict[str, Any], deferred: list[dict[str, Any]], policy: StewardPolicy,
                   shared: SharedObservation) -> dict[str, Any]:
        from gaia_cli.steward.routing import RoutingError, _dispatch_receipt_for, _latest_dispatch_receipt, render_verification
        from gaia_cli.steward.models import DispatchPacket
        from gaia_cli.steward.prompt import render_verifier_prompt

        debtId = item["debtId"]
        build = item["build"]
        now = self._now()
        slug = _hash12(debtId)
        if build["noChange"]:
            evidence = None
            try:
                receipts = self.root / policy.state_directory / policy.receipts_directory
                evidence = dict(_latest_dispatch_receipt(receipts, debtId)["artifact"]["debt"])
            except (RoutingError, KeyError, TypeError):
                pass  # the prompt still names the debt id and kind
            prompt = self._verifierPromptNoChange(item, evidence)
            return self._emitVerify(runId, item, prompt, slug, {"verdict": "pending", "mode": "no-change"})
        custody = self._custody() if self.config.evidence == "git" else None
        if custody is not None:
            return self._verifyFromCustody(runId, item, deferred, policy, custody, slug, shared)
        diff, proof = Path(build["diffPath"]), Path(build["proofPath"])
        if not diff.is_file() or not proof.is_file():
            deferred.append({"debtId": debtId, "reason": "diff or proof file is not present on this machine"})
            return {"debtId": debtId, "result": "deferred"}
        controller = self._controllerInstance()
        try:
            # Verify against the dispatch that commissioned THIS work item. If that receipt is not on this
            # machine, the authority is lost: refuse. Re-dispatching here would mint a new envelope under
            # today's policy and judge an old patch against it, which is exactly the fabrication custody exists
            # to prevent (issue #2448).
            result, diffText, outputs = render_verification(
                self.root, debtId, diff_path=diff, proof_path=proof, controller=controller,
                dispatch_id=item.get("dispatchId"), shared=shared)
        except RoutingError as exc:
            reason = str(exc)
            if "no dispatch receipt" in reason:
                reason = ("BLOCKED: provenance unavailable: the original dispatch receipt for this work is not on "
                          "this machine and was never made durable; run with --evidence git, or restore the "
                          f"original receipts. A new dispatch will not be issued to legitimize the patch ({reason})")
            deferred.append({"debtId": debtId, "reason": reason})
            return {"debtId": debtId, "result": "deferred"}
        except Exception as exc:  # VerificationError and friends: the evidence itself is bad
            if type(exc).__name__ != "VerificationError":
                raise
            return self._applyMechanical(runId, item, "reject", [f"verification input refused: {exc}"], None)
        verdict = result.artifact
        if verdict.verdict in {"reject", "escalate"}:
            return self._applyMechanical(runId, item, verdict.verdict, list(verdict.reasons), result.receipt.run_id)
        receipts = self.root / policy.state_directory / policy.receipts_directory
        packet = DispatchPacket.from_dict(
            _dispatch_receipt_for(receipts, debtId, item.get("dispatchId"))["artifact"])
        rule = policy.dispatch_rules[packet.rule]
        prompt = render_verifier_prompt(packet, verdict, prompt_guide=rule.prompt_guide, diff_text=diffText,
                                        proof_outputs=outputs, receipt=result.receipt.to_dict())
        return self._emitVerify(runId, item, prompt, slug, {"verdict": "pending", "receipt": result.receipt.run_id})

    def _verifyFromCustody(self, runId: str, item: dict[str, Any], deferred: list[dict[str, Any]],
                           policy: StewardPolicy, custody: Any, slug: str, shared: SharedObservation) -> dict[str, Any]:
        """Boundaries 4-5 on a possibly different host: retrieve the original evidence, verify, make the verdict durable."""

        import json as _json

        from gaia_cli.steward.custody import CustodyError
        from gaia_cli.steward.custody_ops import publishVerdict, verifyFromCustody, writerRecord
        from gaia_cli.steward.models import DispatchPacket
        from gaia_cli.steward.prompt import render_verifier_prompt

        debtId = item["debtId"]
        # The pointer and the item it belongs to come from the same snapshot; a later one could name another build.
        pointer = item.get("evidence") or {}
        if not pointer.get("buildBundle"):
            deferred.append({"debtId": debtId, "reason": "BLOCKED: provenance unavailable: no durable build bundle is "
                             "recorded for this work item"})
            return {"debtId": debtId, "result": "deferred"}
        try:
            # The ledger work item is the authority anchor: the chain must be the one it recorded.
            verified = verifyFromCustody(
                self.root, custody, debtId, bundleId=pointer["buildBundle"], controller=self._controllerInstance(),
                pinBundle=pointer["buildBundle"], expectDispatchBundle=pointer.get("dispatchBundle"),
                expectDispatchId=item.get("dispatchId"), shared=shared,
            )
            result = verified.result
            publishVerdict(
                self.root, custody, debtId, receiptPath=result.receipt_path,
                buildBundleId=pointer["buildBundle"],
                writer=writerRecord(role="mechanical", agentId=self.config.holder, model=None, effort=None, runId=runId),
            )
        except CustodyError as exc:
            deferred.append({"debtId": debtId, "reason": exc.blocked()})
            return {"debtId": debtId, "result": "deferred"}
        except Exception as exc:
            if type(exc).__name__ != "VerificationError":
                raise
            return self._applyMechanical(runId, item, "reject", [f"verification input refused: {exc}"], None)
        verdict = result.artifact
        if verdict.verdict in {"reject", "escalate"}:
            return self._applyMechanical(runId, item, verdict.verdict, list(verdict.reasons), result.receipt.run_id)
        # The packet is the ORIGINAL one, restored byte-exact from custody.
        packet = DispatchPacket.from_dict(
            _json.loads(verified.restored.dispatch.files["dispatch-receipt"])["artifact"])
        rule = policy.dispatch_rules[packet.rule]
        prompt = render_verifier_prompt(packet, verdict, prompt_guide=rule.prompt_guide, diff_text=verified.diffText,
                                        proof_outputs=verified.outputs, receipt=result.receipt.to_dict())
        return self._emitVerify(runId, item, prompt, slug, {"verdict": "pending", "receipt": result.receipt.run_id})

    def _applyMechanical(self, runId: str, item: dict[str, Any], verdict: str, reasons: list[str], receipt: str | None) -> dict[str, Any]:
        policy = self._policyLoaded()
        debtId = item["debtId"]
        now = self._now()
        result = {"debtId": debtId, "result": f"mechanical-{verdict}", "reasons": reasons}

        def apply(doc: dict[str, Any], run: dict[str, Any]) -> bool:
            work = doc["work"].get(debtId)
            if not self._sameBuild(work, item):
                return False
            _, lanePolicy = self._effectiveDispatchCaps(policy, run)
            lane = load_lane(doc["lane"], lanePolicy)
            entry = lane.by_id(debtId)
            note = f"mechanical verification ({receipt or 'input refusal'})"
            escalated = verdict == "escalate"
            if entry is not None and entry.state == "dispatched":
                lane = record_verdict(lane, debtId, verdict, now=now, note=note)
                set_lane(doc, lane_document(lane))
                escalated = lane.by_id(debtId).state == "escalated"
            else:
                self._note(work, now, "shared lane entry is not dispatched; verdict recorded on work only")
            work["verification"] = {"stage": "mechanical", "verdict": verdict, "reasons": reasons, "recordedAt": now}
            if escalated:
                self._setState(doc, debtId, "escalated", now, f"{note}: {'; '.join(reasons)[:200]}")
            else:
                work["build"] = None
                self._setState(doc, debtId, "blocked", now, f"{note}: rejected - {'; '.join(reasons)[:200]}")
            run["mutated"] = True
            return True

        applied = self._mutateRun(runId, apply, message="steward full verify mechanical")
        return result if applied else self._movedOn(debtId)

    def _emitVerify(self, runId: str, item: dict[str, Any], prompt: str, slug: str, detail: dict[str, Any]) -> dict[str, Any]:
        debtId = item["debtId"]
        now = self._now()
        path = self._runDirectory(runId) / f"verify-{slug}.prompt.md"
        path.write_text(prompt, encoding="utf-8")
        promptPath = self._relative(path)

        def apply(doc: dict[str, Any], run: dict[str, Any]) -> bool:
            work = doc["work"].get(debtId)
            if not self._sameBuild(work, item):
                return False
            builders = sorted({a["agentId"] for a in work.get("assignments", []) if a["role"] == "builder"})
            work["verification"] = {"stage": "awaiting-verifier", **detail, "verifierPromptPath": promptPath}
            self._addAction(run, f"verify:{slug}:{work.get('attempt', 1)}", "agent.verify", debtId,
                            f"verify:{work.get('dispatchId')}:{work.get('attempt', 1)}", {
                "debtId": debtId, "verifierPromptPath": promptPath, "forbiddenAgentIds": builders,
                "attempt": work.get("attempt", 1),
                "allowedModels": list(self._allowedModels("verifier", run)), "effortRequired": True,
            }, now)
            return True

        applied = self._mutateRun(runId, apply, message="steward full verify emit")
        return {"debtId": debtId, "result": "awaiting-verifier", **detail} if applied else self._movedOn(debtId)

    # -- reobserve -------------------------------------------------------

    def _phaseReobserve(self, runId: str) -> bool:
        run = self._loadRun(runId)
        observed = run["phases"].get("observe")
        # An observation made on a census that has expired or been replaced since is not a re-observation.
        current = self._censuses()
        if (observed is not None and not run.get("mutated") and "debtStatus" in observed
                and observed.get("censuses", current) == current):
            summary = dict(observed)
            summary["reused"] = "no state-changing step ran this run; the observe scan is the re-observation"
        else:
            scan = self._newScan(runId)
            summary = self._observationSummary(scan, self._load()["work"])
        openIds = set(summary["openDebtIds"])
        debtStatus = summary["debtStatus"]
        known = not summary["coverageUnknown"]
        policy = self._policyLoaded()
        now = self._now()

        def apply(doc: dict[str, Any], record: dict[str, Any]) -> None:
            if record["phase"] != "reobserve":
                return
            resolvedNow: list[str] = []
            notes: list[dict[str, str]] = []
            _, lanePolicy = self._effectiveDispatchCaps(policy, record)
            lane = load_lane(doc["lane"], lanePolicy)
            if lane.entries:
                # Free lane capacity held by debt that is no longer observed.
                set_lane(doc, lane_document(self._closeVanished(lane, openIds, now)))
            for debtId, item in sorted(doc["work"].items()):
                state = item["state"]
                if state == "resolved":
                    continue
                if debtId in openIds:
                    text = None
                    if state == "landed":
                        text = ("landed on the integration branch and this checkout contains it, but the debt is still open"
                                if self._mergedInto(item)
                                else "landed on integration branch; this checkout does not contain it yet")
                    elif state == "proposed" and item.get("authority") == "A":
                        text = ("branch is in this checkout but the debt is still open" if self._mergedInto(item)
                                else "awaiting merge of the proposed branch; debt still open")
                    if text:
                        self._note(item, now, text)
                        notes.append({"debtId": debtId, "note": text})
                    continue
                if not known:
                    text = "debt not open, but sensor coverage is unknown; not claiming resolved"
                    self._note(item, now, text)
                    notes.append({"debtId": debtId, "note": text})
                    continue
                if debtStatus.get(debtId) == "resolved":
                    # The condition itself is gone, observed by its own sensor in a run whose
                    # coverage is known. Whatever the work was doing is moot, from any state.
                    evidence = (f"re-observation {summary['scanReceiptId']}: debt resolved by observation"
                                f" (work was {state})")
                    if state == "proposed" and item.get("authority") == "A" and not self._mergedInto(item):
                        evidence += "; the proposed branch is not in this checkout"
                    if state == "landed" and self._mergedInto(item) is True:
                        item["resolvedBy"] = {
                            "kind": "lane_repair", "receipt": summary["scanReceiptId"],
                            "runId": item.get("runId"), "mergedSha": item.get("mergedSha"),
                            "verifiedBy": (item.get("verification") or {}).get("agentId"),
                        }
                    else:
                        item["resolvedBy"] = {
                            "kind": "condition_not_reobserved", "receipt": summary["scanReceiptId"],
                            "priorState": state,
                        }
                    self._setState(doc, debtId, "resolved", now, evidence)
                    resolvedNow.append(debtId)
                else:
                    text = (f"debt is not open but was not observed resolved (work is {state}); "
                            "not claiming resolved")
                    self._note(item, now, text)
                    notes.append({"debtId": debtId, "note": text})
            resolvedByRepair = [debtId for debtId in resolvedNow
                                if doc["work"][debtId].get("resolvedBy", {}).get("kind") == "lane_repair"]
            record["phases"]["reobserve"] = dict(summary, resolvedWork=resolvedNow,
                                                   resolvedByRepair=resolvedByRepair, notes=notes)
            self._addStep(record, {"stepId": "phase:reobserve", "kind": "phase", "status": "done", "at": now})
            order = MODEPHASES[record["mode"]]
            record["phase"] = order[order.index("reobserve") + 1]

        self._mutateRun(runId, apply, message="steward full reobserve")
        return True

    @staticmethod
    def _closeVanished(lane: Lane, openIds: set[str], now: str) -> Lane:
        for entry in lane.entries:
            if entry.live and entry.debt_id not in openIds:
                lane = lane.replaced(entry.moved(to="closed", at=now, reason="the condition is no longer observed"))
        return lane

    def _mergedInto(self, item: Mapping[str, Any]) -> bool:
        for sha in (item.get("branchHead"), item.get("mergedSha")):
            if sha and self._git("merge-base", "--is-ancestor", sha, "HEAD").returncode == 0:
                return True
        return False

    # -- retro -----------------------------------------------------------

    def _phaseRetro(self, runId: str) -> bool:
        run = self._loadRun(runId)
        observed = run["phases"].get("observe") or run["phases"].get("reobserve")
        if observed is None:
            scan = self._newScan(runId)
            observed = self._observationSummary(scan)
        executed = True
        unknown = set(observed["coverageUnknown"])
        notEvaluated = {item["sensor"]: item["reason"] for item in observed["notEvaluated"]}
        partial = {item["sensor"]: item for item in observed.get("partialCoverage", [])}
        counts = observed["observationsBySensor"]
        sensors = []
        for sensor in self._controllerInstance().sensors:
            if sensor.id in unknown:
                state = "unknown"
            elif sensor.id in notEvaluated:
                state = "not-evaluated"
            elif sensor.id in partial:
                state = "partially-covered"
            elif executed:
                state = "executed"
            else:
                state = "not-run"
            entry: dict[str, Any] = {
                "id": sensor.id, "registered": True, "state": state,
                "executed": state == "executed", "unknown": state == "unknown",
                "notEvaluated": state == "not-evaluated",
                "observations": counts.get(sensor.id, {"drift": 0, "healthy": 0}),
                "routine_ids": [int(n) for n in getattr(sensor, "routine_ids", ())],
            }
            if state == "not-evaluated":
                entry["reason"] = notEvaluated[sensor.id]
            if state == "partially-covered":
                entry["partial"] = True
                entry["skippedCount"] = partial[sensor.id]["skippedCount"]
                entry["reason"] = "; ".join(partial[sensor.id]["reasons"]) or "some subjects were not evaluated"
            sensors.append(entry)
        byId = {entry["id"]: entry for entry in sensors}
        routines = []
        bindings = self._routineBindings()
        for number in range(1, 20):
            ids = {e["id"] for e in sensors if number in e["routine_ids"]} | {
                s for s in bindings.get(number, {"sensors": set()})["sensors"] if s in byId}
            detectors = [{"sensor": s, "state": byId[s]["state"]} for s in sorted(ids)]
            if not detectors:
                state = "no-detector"
            elif all(d["state"] == "executed" for d in detectors):
                state = "observed"
            elif any(d["state"] in {"executed", "partially-covered"} for d in detectors):
                state = "partial"
            elif any(d["state"] == "unknown" for d in detectors):
                state = "unknown"
            else:
                state = "not-evaluated"
            routines.append({"routine": number, "state": state, "detectors": detectors})
        summary = {
            "sensors": sensors, "routines": routines,
            "registered": len(sensors), "executed": sum(1 for e in sensors if e["executed"]),
            "unknown": sorted(unknown), "notEvaluated": [{"sensor": k, "reason": v} for k, v in sorted(notEvaluated.items())],
            "partiallyCovered": [partial[k] for k in sorted(partial)],
        }

        return self._finish(runId, "retro", summary)

    # -- report ----------------------------------------------------------

    def _phaseReport(self, runId: str) -> bool:
        now = self._now()
        coverage = self._coverageOf(self._scanFor(runId))  # the desk needs the scan; never scan inside the write below

        def apply(d: dict[str, Any], record: dict[str, Any]) -> None:
            if record["phase"] != "report":
                return
            # This scan can be newer than the re-observation. A gap in either one is a gap of the run: a blind
            # re-observation claimed nothing resolved, and a blind last scan cannot say that nothing is open.
            seen = self._observationOf(record)
            unknown = sorted({*coverage["coverageUnknown"], *seen.get("coverageUnknown", [])})
            reasons = {**seen.get("coverageUnknownReasons", {}), **coverage["coverageUnknownReasons"]}
            record["phases"]["report"] = {**coverage, "coverageUnknown": unknown, "coverageUnknownReasons": reasons}
            desk = self._buildDesk(runId, d, record, now, record["phases"]["report"])
            backlog = self._issueBacklog(runId, d, record)
            if backlog is not None:
                # Persisted so the next run can report the net change against this one.
                record["issueBacklog"] = {key: value for key, value in backlog.items() if key != "netChange"}
            pending = self._pending(record)
            deferred = record.get("deferred") or []
            if record.get("coverageBlocked") or unknown:
                status = "blocked"
                action = ("sensor coverage is unknown"
                          + (f" ({', '.join(unknown)})" if unknown else "")
                          + "; fix the failing sensor(s) and start a new run")
            elif record.get("provenanceBlocked"):
                status = "blocked"
                action = (f"{record['provenanceBlocked']}. Repair the shared steward/evidence transport (remote reachable, "
                          "push allowed, original bundle present), then resume or start a new run. Pending work keeps "
                          "its original authority; never re-dispatch an old patch to recreate it.")
            elif pending:
                status = "awaiting-action"
                action = (f"perform {len(pending)} pending action(s) "
                          f"({', '.join(sorted({a['type'] for a in pending}))}), record each with "
                          f"`gaia steward full record {runId} <stepId> --input FILE`, then "
                          f"`gaia steward full run --resume {runId}`")
            elif deferred:
                status = "awaiting-action"
                action = (f"verification was deferred for {len(deferred)} item(s) "
                          f"({'; '.join(d['reason'] for d in deferred)[:200]}); restore the missing "
                          "inputs or coverage and run `gaia steward full run --verify`. Nothing is finished.")
            else:
                status = "completed"
                action = self._completedText(record)
            record["status"] = status
            record["desk"] = desk
            record["nextAction"] = action
            record["finishedAt"] = now
            self._addStep(record, {"stepId": "phase:report", "kind": "phase", "status": "done", "at": now})
            record["phase"] = "done"
            if status != "awaiting-action" or not pending:
                release_lease(d, RUNLEASE, runId)

        self._mutateRun(runId, apply, message="steward full report")
        return True

    def _founderQueue(self, debts: Sequence[Debt]) -> Any:
        """Group open Class C debt by its founder rule and exact decision target.

        Mirrors `routing.render_founder_queue` without a second scan or receipt.
        A debt whose target cannot be read is left to the desk's per-kind group.
        """

        from gaia_cli.steward.models import FounderDecision, FounderQueue, normalize_decision_target

        policy = self._policyLoaded()
        groups: dict[tuple[str, str], list[Debt]] = {}
        for debt in debts:
            if debt.authority is not AuthorityClass.C:
                continue
            rule = policy.founder_rule_for(debt.kind)
            if rule is None:
                continue
            try:
                target = normalize_decision_target(debt.observed_state.get(rule.decision_target_field))
            except ValueError:
                continue
            groups.setdefault((rule.id, target), []).append(debt)
        decisions = []
        for (ruleId, target), members in sorted(groups.items()):
            ordered = sorted(members, key=lambda item: item.id)
            decisions.append(FounderDecision.create(
                rule=ruleId, decision_target=target, objective=policy.founder_rules[ruleId].objective,
                debt_ids=tuple(d.id for d in ordered),
                evidence=tuple({"debtId": d.id, "source": d.source, "subject": d.subject.to_dict(),
                                "currentState": dict(d.current_state), "observedState": dict(d.observed_state),
                                "lastObservedAt": d.last_observed_at, "confidence": d.confidence} for d in ordered),
            ))
        return FounderQueue.create(tuple(decisions))

    def _issueBacklog(self, runId: str, doc: dict[str, Any], run: dict[str, Any]) -> dict[str, Any] | None:
        """Backlog numbers for the desk: open issues, closures this run and in total, and the change since the last run."""

        scan = self._heldScan(runId)
        stats = next((o.provenance.get("stats") for o in scan.observations
                      if o.source == "issue-hygiene" and isinstance(o.provenance.get("stats"), Mapping)), None)
        if stats is None or "openIssues" not in stats:
            return None
        closedThisRun = sum(
            1 for action in run["actions"]
            if action["type"] == CLOSEACTION and (action.get("outcome") or {}).get("outcome") in ("closed", "already-closed")
        )
        try:
            closedTotal: int | None = len(donePairs(self.root))
        except OutcomeStoreError:
            closedTotal = None
        # Runs started before this one that recorded a backlog. Ordered by the run sequence, because two runs can
        # share a start second (the clock is coarse, and tests pin it).
        mine = int(run.get("sequence", 0))
        earlier = sorted(
            (other for other in doc["runs"].values()
             if other["runId"] != runId and isinstance(other.get("issueBacklog"), dict)
             and int(other.get("sequence", 0)) < mine),
            key=lambda other: int(other.get("sequence", 0)),
        )
        previous = earlier[-1]["issueBacklog"]["openIssues"] if earlier else None
        openNow = stats["openIssues"]
        readyWritesDisabled = sum(
            int(o.observed_state.get("count", 0)) for o in scan.observations
            if o.kind == ISSUECLOSUREKIND and o.observed_state.get("writesEnabled") is False
        )
        return {
            "readyWritesDisabled": readyWritesDisabled,
            "openIssues": openNow,
            "botOpen": stats.get("botOpen"),
            "upstreamChildOpen": stats.get("upstreamChildOpen"),
            "closedThisRun": closedThisRun,
            "closedTotal": closedTotal,
            "netChange": (openNow - previous) if isinstance(previous, int) else None,
        }

    def _buildDesk(self, runId: str, doc: dict[str, Any], run: dict[str, Any], now: str,
                   coverage: Mapping[str, Any]) -> dict[str, Any]:
        from gaia_cli.steward.desk import build_desk, load_decision_records

        scheduled = [r["startedAt"] for r in doc["runs"].values()
                     if r.get("trigger") == "scheduled" and r.get("status") != "abandoned"]
        scan = self._heldScan(runId)
        policy = self._policyLoaded()
        records = list(load_decision_records(self.root))
        landingDecisions = [d for d in run["decisions"] if d.get("type") == "landing-target"]
        if landingDecisions:
            blockedIds = sorted(i["debtId"] for i in doc["work"].values()
                                if i["state"] == "blocked" and str(i.get("blockedReason", "")).startswith("landing target"))
            evidence = [d["reason"] for d in landingDecisions]
            if blockedIds:
                evidence.append(f"{len(blockedIds)} Class A debt(s) blocked: " + ", ".join(blockedIds[:5]))
            records.append({
                "schemaVersion": "steward-decision-v1", "id": "landing-target-not-configured", "status": "open",
                "decision": "Choose the integration branch that Steward work lands on.",
                "whyItMatters": "Without a valid landing target the runner finds drift but must not repair, "
                                "verify or integrate it; it refuses main, master and the remote default "
                                "branch in code, so a dev/* branch is needed.",
                "evidence": evidence,
                "recommended": "Set GAIA_STEWARD_INTEGRATION_BRANCH (or pass --integration-branch) to a dev/* branch.",
                "alternative": "Leave it unset and keep fixing Steward debt by hand.",
                "unblocks": "Class A landing branches, Class B dispatch, verification and integration.",
                "links": [],
            })
        failed = [
            {"subject": i["debtId"], "detail": i.get("blockedReason") or "blocked"}
            for i in sorted(doc["work"].values(), key=lambda value: value["debtId"])
            if i["state"] == "blocked" and not str(i.get("blockedReason", "")).startswith("landing target")
        ]
        failed += [
            {"subject": d["debtId"],
             "detail": d["reason"] if d["reason"].removeprefix("BLOCKED: ").startswith("verification deferred")
             else f"verification deferred: {d['reason']}"}
            for d in run.get("deferred") or []
        ]
        _, lanePolicy = self._effectiveDispatchCaps(policy, run)
        builderBlocks = [
            {"subject": i["debtId"],
             "detail": f"builder stopped without a repair. Stop condition: {i['blocker']['stopCondition']}. "
                       f"Reason: {i['blocker']['reason']}"}
            for i in doc["work"].values() if i["state"] == "escalated" and i.get("blocker")
        ]
        desk = build_desk(
            open_debts=scan.open_debts,
            founder_queue=self._founderQueue(scan.open_debts),
            lane=load_lane(doc["lane"], lanePolicy) if doc["lane"] is not None else None,
            coverage_unknown=coverage["coverageUnknown"],
            coverage_unknown_reasons=coverage["coverageUnknownReasons"],
            not_evaluated=list(coverage["notEvaluated"]) + [
                {"sensor": item["sensor"],
                 "reason": f"partially covered: {item['skippedCount']} subject(s) not evaluated"
                           + (f" ({'; '.join(item['reasons'])})" if item.get("reasons") else "")}
                for item in coverage["partialCoverage"]
            ],
            decision_records=records,
            ledger_shared=bool(self.config.store.shared),
            last_scheduled_run_at=max(scheduled) if scheduled else None,
            now=now,
            failed_dispatches=failed,
            builderBlocks=builderBlocks,
            backlog=self._issueBacklog(runId, doc, run),
        )
        return desk.to_dict()
