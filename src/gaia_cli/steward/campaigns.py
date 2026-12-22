"""Who may build and verify, and what a founder decision lets a campaign do.

These tables, and the code that judges the decision record behind each entry, are
Steward authority, not runner logic: they admit another agent, let a run dispatch
more work, or reopen escalated work. They live apart from ``fullrun.py`` so the
merge gate can keep them on its absolute floor (docs/adr/0001-steward-one-shot.md)
while the runner, which only calls them, stays ordinary guarded code.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from gaia_cli.steward.decisionrecords import DECISIONS_RELATIVE_DIR, _check_record
from gaia_cli.steward.lane import LanePolicy
from gaia_cli.steward.ledger import parseTime


class FullRunError(RuntimeError):
    """A runner precondition failed; nothing was changed."""


class CampaignAuthorizationError(FullRunError):
    """Raised when campaign roster or dispatch-cap authorization fails or expires."""


# Agent *families*, never version identifiers: the runner constrains who may
# build and verify, not which release of a model answers. For Claude these are
# model families (haiku, sonnet); for other agents the token is the engine name
# (copilot, codex, pi). Campaign-scoped roster decisions may extend these sets
# when backed by an approved decision record in founder/steward/decisions/.
# `outcome.model` is matched against these tokens exactly.
# Independence (verifier agentId != builder agentId, forbiddenAgentIds) is
# enforced separately from the family check, so the family set is not a
# separation mechanism.
BUILDERMODELS = ("haiku", "sonnet", "copilot", "codex", "pi")
VERIFIERMODELS = ("sonnet", "copilot", "codex", "pi")
BADEFFORTS = frozenset({"", "default", "inherit"})
ROSTER_DECISION_ENV = "GAIA_STEWARD_ROSTER_DECISION"
ROSTER_DECISION_PATTERN = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
CAMPAIGN_ROSTER_MODELS: dict[str, dict[str, Any]] = {
    "steward-agy-hydrogen-roster-2026-11-22": {
        "builder": ("gemini-4-hydrogen",),
        "verifier": ("gemini-4-hydrogen",),
        "triggers": ("manual",),
        "integrationBranches": ("dev/steward-integration",),
        "notBefore": datetime(2026, 11, 22, 0, 0, 0, tzinfo=timezone.utc),
        "expiresAt": datetime(2026, 11, 25, 0, 0, 0, tzinfo=timezone.utc),
    },
    "steward-agy-hydrogen-roster-2026-11-23": {
        "builder": ("gemini-4-hydrogen",),
        "verifier": ("gemini-4-hydrogen",),
        "triggers": ("manual",),
        "integrationBranches": ("dev/steward-continuation-2026-11-23",),
        "notBefore": datetime(2026, 11, 23, 0, 0, 0, tzinfo=timezone.utc),
        "expiresAt": datetime(2026, 11, 26, 0, 0, 0, tzinfo=timezone.utc),
    },
}
DISPATCH_CAP_DECISION_ENV = "GAIA_STEWARD_DISPATCH_CAP_DECISION"
CAMPAIGN_DISPATCH_CAPS: dict[str, dict[str, Any]] = {
    "steward-class-b-cap-10-campaign-2026-11-23": {
        "maxDispatchesPerRun": 10,
        "maxInFlight": 10,
        "triggers": ("manual",),
        "integrationBranches": ("dev/steward-continuation-2026-11-23",),
        "notBefore": datetime(2026, 11, 23, 0, 0, 0, tzinfo=timezone.utc),
        "expiresAt": datetime(2026, 11, 26, 0, 0, 0, tzinfo=timezone.utc),
    },
}


# ``config`` below is the runner's FullRunConfig: its checkout, trigger, integration
# branch, clock and the decision ids it was started with. A recorded run's own values
# win over the configuration, and a conflict refuses.


def campaignDecisionFor(configured: str | None, field: str, run: Mapping[str, Any] | None = None) -> str | None:
    if run is None:
        return configured
    recorded = run.get(field)
    if configured is not None and configured != recorded:
        raise CampaignAuthorizationError(
            f"run {run.get('runId', '')} was started with {field} {recorded!r}; "
            f"refusing conflicting {configured!r}"
        )
    return recorded


def validateCampaignDecision(
    config: Any, decisionId: str, spec: Mapping[str, Any], *, kindLabel: str, run: Mapping[str, Any] | None = None,
) -> None:
    """The founder record is decided and approved, and covers this trigger, branch and time."""

    recordPath = config.repo_root / DECISIONS_RELATIVE_DIR / f"{decisionId}.json"
    if recordPath.is_symlink() or not recordPath.is_file():
        raise CampaignAuthorizationError(f"{kindLabel} record not found: {decisionId}")
    try:
        record = json.loads(recordPath.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise CampaignAuthorizationError(f"cannot read {kindLabel} record {decisionId}: {exc}") from exc
    if not isinstance(record, dict):
        raise CampaignAuthorizationError(f"{kindLabel} record {decisionId} must be a JSON object")
    checkErr = _check_record({**record, "_source": f"{DECISIONS_RELATIVE_DIR}/{decisionId}.json"})
    if checkErr:
        raise CampaignAuthorizationError(f"invalid {kindLabel} record {decisionId}: {checkErr}")
    if record.get("id") != decisionId:
        raise CampaignAuthorizationError(
            f"{kindLabel} record id {record.get('id')!r} does not match {decisionId!r}"
        )
    if record.get("status") != "decided" or record.get("resolution") != "approved":
        raise CampaignAuthorizationError(
            f"{kindLabel} {decisionId} is not decided and approved "
            f"(status={record.get('status')!r}, resolution={record.get('resolution')!r})"
        )
    trigger = run.get("trigger") if run is not None else config.trigger
    if trigger not in spec["triggers"]:
        raise CampaignAuthorizationError(
            f"{kindLabel} {decisionId} is not authorized for trigger {trigger!r}"
        )
    branch = run.get("integrationBranch") if run is not None else config.integration_branch
    if branch not in spec["integrationBranches"]:
        raise CampaignAuthorizationError(
            f"{kindLabel} {decisionId} is not authorized for integration branch {branch!r}"
        )
    nowTime = config.clock().astimezone(timezone.utc)
    if not (spec["notBefore"] <= nowTime < spec["expiresAt"]):
        raise CampaignAuthorizationError(
            f"{kindLabel} {decisionId} is outside authorized campaign window "
            f"({spec['notBefore'].isoformat()} to {spec['expiresAt'].isoformat()}; got {nowTime.isoformat()})"
        )
    if run is not None:
        try:
            runTime = parseTime(run.get("startedAt"))
        except ValueError as exc:
            raise CampaignAuthorizationError(
                f"{kindLabel} {decisionId} requires valid startedAt: {exc}"
            ) from exc
        if not (spec["notBefore"] <= runTime < spec["expiresAt"]):
            raise CampaignAuthorizationError(
                f"{kindLabel} {decisionId} is outside authorized campaign window "
                f"({spec['notBefore'].isoformat()} to {spec['expiresAt'].isoformat()}; got {runTime.isoformat()})"
            )


def allowedModels(config: Any, role: str, run: Mapping[str, Any] | None = None) -> tuple[str, ...]:
    """The agent families that may build or verify, plus what an approved campaign roster adds."""

    if role not in {"builder", "verifier"}:
        raise ValueError(f"unknown role {role!r}")
    base = BUILDERMODELS if role == "builder" else VERIFIERMODELS
    decisionId = campaignDecisionFor(config.roster_decision, "rosterDecision", run)
    if decisionId is None:
        return base
    if (
        not isinstance(decisionId, str)
        or not ROSTER_DECISION_PATTERN.fullmatch(decisionId)
        or decisionId not in CAMPAIGN_ROSTER_MODELS
    ):
        raise CampaignAuthorizationError(f"unknown or unauthorized campaign roster decision {decisionId!r}")
    spec = CAMPAIGN_ROSTER_MODELS[decisionId]
    validateCampaignDecision(config, decisionId, spec, kindLabel="campaign roster decision", run=run)
    return base + spec[role]


def effectiveDispatchCaps(config: Any, policy: Any, run: Mapping[str, Any] | None = None) -> tuple[int, LanePolicy]:
    """The policy's dispatch limits, or the campaign's when an approved decision raised them."""

    decisionId = campaignDecisionFor(config.dispatch_cap_decision, "dispatchCapDecision", run)
    if decisionId is None:
        return policy.max_dispatches_per_run, policy.lane
    if (
        not isinstance(decisionId, str)
        or not ROSTER_DECISION_PATTERN.fullmatch(decisionId)
        or decisionId not in CAMPAIGN_DISPATCH_CAPS
    ):
        raise CampaignAuthorizationError(f"unknown or unauthorized campaign dispatch cap decision {decisionId!r}")
    spec = CAMPAIGN_DISPATCH_CAPS[decisionId]
    validateCampaignDecision(config, decisionId, spec, kindLabel="campaign dispatch cap decision", run=run)
    # Policy limits below the global default 8 were explicitly narrowed in POLICY.yaml;
    # campaign overrides only raise the global default 8->10 without overriding narrower caps.
    maxDispatches = policy.max_dispatches_per_run if policy.max_dispatches_per_run < 8 else spec["maxDispatchesPerRun"]
    maxInFlight = policy.lane.max_in_flight if policy.lane.max_in_flight < 8 else spec["maxInFlight"]
    return maxDispatches, replace(policy.lane, max_in_flight=maxInFlight)


def workSlug(debtId: str) -> str:
    return hashlib.sha256(debtId.encode("utf-8")).hexdigest()[:12]


@dataclass(frozen=True)
class ReverifyAuthorization:
    """Which escalated work a founder ruling lets the lead send back to a verifier."""

    ruling: str
    debts: frozenset[str]
    slugs: frozenset[str]
    targets: tuple[Mapping[str, Any], ...]

    def coversDebt(self, debtId: str) -> bool:
        return debtId in self.debts or workSlug(debtId) in self.slugs

    def covers(self, item: str) -> bool:
        """``item``, as the lead typed it, is a debt id or a work slug named by the ruling."""
        return item in self.slugs or self.coversDebt(item)

    def coversRun(self, debtId: str, runId: str) -> bool:
        slug = workSlug(debtId)
        return any(
            target["runId"] == runId and (target["debtId"] == debtId or target.get("workItem") == slug)
            for target in self.targets
        )


def reverifyAuthorization(root: Path, ruling: str) -> ReverifyAuthorization:
    """Read a reverification ruling, or refuse: it must be well formed, decided and approved."""

    stem = Path(ruling).stem
    recordPath = root / DECISIONS_RELATIVE_DIR / f"{stem}.json"
    if not recordPath.is_file():
        raise FullRunError(f"decision record not found: {ruling}")
    try:
        record = json.loads(recordPath.read_text(encoding="utf-8"))
    except Exception as exc:
        raise FullRunError(f"cannot parse decision record {ruling}: {exc}") from exc
    if not isinstance(record, dict):
        raise FullRunError(f"decision record {ruling} must be a JSON object")
    record["_source"] = f"{DECISIONS_RELATIVE_DIR}/{stem}.json"
    checkErr = _check_record(record)
    if checkErr:
        raise FullRunError(f"invalid decision record {ruling}: {checkErr}")
    canonical = str(record.get("id") or stem)
    if record.get("status") != "decided" or record.get("resolution") != "approved":
        raise FullRunError(
            f"decision record {canonical} is not decided and approved "
            f"(status={record.get('status')!r}, resolution={record.get('resolution')!r})"
        )
    return ReverifyAuthorization(
        ruling=canonical,
        debts=frozenset(record.get("authorizedDebtIds") or ()),
        slugs=frozenset(record.get("authorizedWorkItems") or ()),
        targets=tuple(record.get("authorizedTargets") or ()),
    )
