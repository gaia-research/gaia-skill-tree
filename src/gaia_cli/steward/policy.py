"""Load and validate the checked-in Gaia Steward policy."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path, PurePosixPath
import re
from typing import Any, Mapping

import yaml

from gaia_cli.steward.calibrationroute import (
    CALIBRATION_ROUTE_ALLOWED as _CALIBRATION_ROUTE_ALLOWED,
    CALIBRATION_ROUTE_DEBT_KIND as _CALIBRATION_ROUTE_DEBT_KIND,
    CALIBRATION_ROUTE_RULE_ID as _CALIBRATION_ROUTE_RULE_ID,
)
from gaia_cli.steward.issuehygiene.hygienepolicy import HygienePolicy, HygienePolicyError, loadHygienePolicy
from gaia_cli.steward.prmaintenance.policy import PrMaintenancePolicy, PrPolicyError, loadPrMaintenancePolicy, prAuthorityApproved
from gaia_cli.steward.lane import LanePolicy
from gaia_cli.steward.mirrors import spec_by_id
from gaia_cli.steward.models import AuthorityClass, Priority, RoutingBudget


POLICY_RELATIVE_PATH = Path("founder/steward/POLICY.yaml")
_TOP_LEVEL_KEYS = {
    "version",
    "mode",
    "state",
    "allowedWrites",
    "authority",
    "priority",
    "budgets",
    "repairs",
    "routing",
}
# Optional: an absent issueHygiene section means no closure authority at all.
_OPTIONAL_TOP_LEVEL_KEYS = {"issueHygiene", "prMaintenance", "browser"}
_BROWSER_KEYS = {"headless"}
_PRIORITY_KEYS = {
    "importance",
    "decisionImpact",
    "exposure",
    "freshnessNeed",
    "expectedCost",
}
_REPAIR_KEYS = {"maxRepairsPerRun", "executors"}
_EXECUTOR_KEYS = {
    "debtKind",
    "authority",
    "canonicalPath",
    "writablePath",
    "allowedCommands",
    "stopConditions",
}
_CLASS_A_MODE = "class-a-closed-loop"
_CLASS_A_ALLOWED_WRITES = (
    ".claude/skills/**",
    ".gaia/steward/**",
    "src/gaia_cli/data/registry/schema/**",
)
_ROUTING_KEYS = {"maxDispatchesPerRun", "lane", "budget", "dispatchRules", "founderRules"}
_LANE_KEYS = {"maxInFlight", "maxAttempts", "cooldownSeconds"}
# Hard ceilings, pinned in code for the same reason Class A envelopes are: the
# lane's bounds are the only thing standing between "bounded autonomous repair"
# and an unattended loop. Policy may narrow these; it may not widen them.
_LANE_LIMITS = {
    "maxInFlight": (1, 8),
    "maxAttempts": (1, 5),
    "cooldownSeconds": (0, 86_400),
}
_ROUTING_BUDGET_KEYS = {"modelCalls", "maxTokens", "maxMinutes"}
_DISPATCH_RULE_KEYS = {
    "debtKind",
    "authority",
    "routine",
    "objective",
    "promptGuide",
    "capability",
    "allowedPaths",
    "allowedCommands",
    "forbiddenPaths",
    "stopConditions",
    "proof",
}
# `capability` states the reasoning a routine demands, generally. Founder ruling
# 2026-08-13 (STEWARD.md § 9) removed `model:` and `harness:` from the packet:
# naming either makes the packet mean different things in different places, and
# invites reading a stronger model as a wider envelope. The ban is enforced here
# rather than left to prompt etiquette, because policy is the only place an
# author would think to put a model name.
BANNED_CAPABILITY_WORDS = (
    "claude", "hermes", "codex", "cursor", "copilot", "gpt", "gemini", "llama",
    "mistral", "openai", "anthropic", "google", "opus", "sonnet", "haiku",
    "fable", "sol", "terra", "luna", "model", "harness", "llm",
)
_BANNED_CAPABILITY_TIER = re.compile(
    r"(?:\b(?:low|med|medium|high|max)[ -](?:tier|rung|effort)\b|"
    r"\b(?:tier|rung|effort)\s+(?:low|med|medium|high|max)\b|"
    r"\b(?:xhigh|ultra)\b)",
    flags=re.IGNORECASE,
)
_ROUTINE_GUIDE_ROOT = "founder/steward/routines/"
# Class A envelopes are pinned in code. Class B envelopes are free text in
# policy, so they need their own floor: no dispatch rule may grant an agent
# write access to the policy that defines authority, the receipts that are the
# audit trail, the CI that enforces the gates, canonical schema or user
# progression, or the canonical side of a mirror the Class A lane is itself
# forbidden to write. Every rule must also state these as forbidden, so the
# rendered prompt always carries them.
_PROTECTED_DISPATCH_PATHS = (
    ".agents/skills/**",
    ".gaia/steward/**",
    ".github/**",
    "founder/**",
    "registry/schema/**",
    "skill-trees/**",
)
# The only carve-outs from the protected set above: a subtree a rule may WRITE
# although it sits under a protected path, each tied to the one debt kind that
# may hold it. The rule must still list the protected parent as forbidden.
# Verification applies the carve-out to exactly this (kind, subtree) pair and
# to the ``founder/**`` ban only; for every other rule, forbidden always wins.
DISPATCH_EXEMPT_SUBTREES = {
    # Credential disposition records are drafted by a builder and signed by an
    # independent verifier; the policy, decisions and receipts beside them stay protected.
    "founder/steward/security-dispositions/**": "credential_review",
}
# Founder ruling #14 (steward-workflow-timeout-route, #2283) carves exactly one
# narrow exception out of the `.github/**` floor above: the Class B route for
# `workflow_hygiene` (a job with no `timeout-minutes`) may write the direct-child
# workflow files `.github/workflows/*.yml` and nothing else under `.github/`.
# gh-aw generated lock files are compiled output; a hand edit is overwritten by
# the next compile, and recompiling is founder-gated (FOUNDER_LOCK_2283.md C4).
# The exception is pinned here, not in policy, so editing POLICY.yaml can
# neither widen it nor hand it to another debt kind.
_WORKFLOW_ROUTE_DEBT_KIND = "workflow_hygiene"
# The exception is bound to this exact rule id AND debt kind, in both directions:
# renaming the rule, or pointing another kind at this id, is refused at load.
_WORKFLOW_ROUTE_RULE_ID = "workflow-timeout-repair"
WORKFLOW_ROUTE_DEBT_KIND = _WORKFLOW_ROUTE_DEBT_KIND
WORKFLOW_ROUTE_RULE_ID = _WORKFLOW_ROUTE_RULE_ID
# The weekly report recovery route (#2680, FD-07): what it is and the only places
# it may write. Pinned here, where only the founder may change it.
WEEKLYDEBTKIND = "weekly_report_gap"
WEEKLYRULE = "weekly-report-recovery"
WEEKLYPATHS = ("docs/api/v1/reports/**", "docs/reports/**")
# What may be missing without a finding: anything before the first published week, and
# exact ``YYYY-WW`` weeks a recorded founder decision skips.
WEEKLYFIRSTWEEK = date.fromisocalendar(2026, 28, 1)
WEEKLYSKIPS: dict[str, str] = {}
_WORKFLOW_ROUTE_ALLOWED = (".github/workflows/*.yml",)
_WORKFLOW_ROUTE_REQUIRED_FORBIDDEN = (
    ".github/workflows/*.lock.yml",
    ".github/workflows/shared/**",
    ".github/workflows/_disabled/**",
    ".github/actions/**",
)
# Founder ruling F1 (#2283, 2026-11-08): the trust-calibration route may write
# canonical named-skill records, and only through `gaia dev calibrate`. Like the
# workflow exception, it is pinned here in both directions: no other rule may
# reach `registry/named/**`, and this rule may reach nothing else. Generated
# Class S artifacts stay forbidden; the lead regenerates them once per wave.
_CALIBRATION_ROUTE_REQUIRED_FORBIDDEN = (
    "docs/**",
    "registry/nodes/**",
    "registry/schema/**",
    "skill-trees/**",
)
_FILE_GLOB = re.compile(r"[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*/\*(?:\.[A-Za-z0-9_-]+)+")
# Founder desk rules: each names the one Class C debt kind it decides.
_FOUNDER_RULE_DEBT = {
    "generic-mapping-decision": "generic_mapping",
    "issue-founder-decision": "issue_founder_decision",
    "routine-pr-founder-decision": "routine_pr_founder_decision",
}
_FOUNDER_RULE_KEYS = {
    "debtKind",
    "authority",
    "decisionTargetField",
    "objective",
}


def _prMaintenanceOf(data: Mapping[str, Any]) -> tuple[PrMaintenancePolicy, str | None]:
    """The prMaintenance block, or the disabled default and the reason when that block is malformed."""
    try:
        return loadPrMaintenancePolicy(data.get("prMaintenance")), None
    except PrPolicyError as exc:
        return PrMaintenancePolicy(), f"prMaintenance is malformed: {exc}"


def _issueHygieneOf(data: Mapping[str, Any]) -> tuple[HygienePolicy, str | None]:
    """The issueHygiene block, or the disabled default and the reason when that block is malformed (B7 D8)."""
    try:
        return loadHygienePolicy(data.get("issueHygiene")), None
    except HygienePolicyError as exc:
        return HygienePolicy(writesEnabled=False, enabledRules=()), f"issueHygiene is malformed: {exc}"


class PolicyError(ValueError):
    """Raised when the repository's machine policy is absent or unsafe."""


@dataclass(frozen=True)
class BrowserPolicy:
    """Browser access for the rendered-frontend collector (founder ruling steward-browser-render-driver).

    ``headless`` is the default: scheduled and founder runs collect rendered facts in headless Chromium, which is
    free to use at any time. A real, interactive browser is NOT a policy setting. Persistent policy cannot grant
    it; only the current run can, with ``gaia steward full run --interactive-browser``.
    """

    headless: bool = True

    def setting(self, *, interactiveRequested: bool = False) -> dict[str, bool]:
        """The browser access for one run: headless from policy, interactive only if this run asked for it."""

        return {"headless": self.headless, "interactive": bool(interactiveRequested)}


def _browserOf(data: Mapping[str, Any]) -> BrowserPolicy:
    raw = data.get("browser")
    if raw is None:
        return BrowserPolicy()
    block = _mapping(raw, "browser")
    unknown = set(block) - _BROWSER_KEYS
    if unknown:
        # `interactive` lands here on purpose: a persistent policy key must never authorize a real browser.
        raise PolicyError(f"browser keys invalid; unknown={sorted(unknown)}")
    if "headless" in block and not isinstance(block["headless"], bool):
        raise PolicyError("browser.headless must be true or false")
    return BrowserPolicy(headless=block.get("headless", True))


@dataclass(frozen=True)
class PriorityWeights:
    importance: float
    decision_impact: float
    exposure: float
    freshness_need: float
    expected_cost: float

    def calculate(self, confidence: float) -> Priority:
        score = round(
            self.importance
            * confidence
            * self.decision_impact
            * self.exposure
            * self.freshness_need
            / self.expected_cost,
            6,
        )
        return Priority(
            importance=self.importance,
            decision_impact=self.decision_impact,
            exposure=self.exposure,
            freshness_need=self.freshness_need,
            expected_cost=self.expected_cost,
            score=score,
        )


@dataclass(frozen=True)
class RepairExecutorPolicy:
    """One mechanically bounded Class A repair authority envelope."""

    id: str
    debt_kind: str
    authority: AuthorityClass
    canonical_path: str
    writable_path: str
    allowed_commands: tuple[str, ...]
    stop_conditions: tuple[str, ...]


@dataclass(frozen=True)
class DispatchRulePolicy:
    """One report-only Class B packet rule."""

    id: str
    debt_kind: str
    authority: AuthorityClass
    routine: str
    objective: str
    prompt_guide: str
    capability: str
    allowed_paths: tuple[str, ...]
    allowed_commands: tuple[str, ...]
    forbidden_paths: tuple[str, ...]
    stop_conditions: tuple[str, ...]
    proof: tuple[str, ...]


@dataclass(frozen=True)
class FounderRulePolicy:
    """One exact Class C founder-grouping rule."""

    id: str
    debt_kind: str
    authority: AuthorityClass
    decision_target_field: str
    objective: str


@dataclass(frozen=True)
class StewardPolicy:
    version: int
    state_directory: Path
    receipts_directory: str
    allowed_writes: tuple[str, ...]
    authority: Mapping[str, AuthorityClass]
    priority: Mapping[str, PriorityWeights]
    max_observations_per_run: int
    max_repairs_per_run: int
    repair_executors: Mapping[str, RepairExecutorPolicy]
    max_dispatches_per_run: int
    lane: LanePolicy
    routing_budget: RoutingBudget
    dispatch_rules: Mapping[str, DispatchRulePolicy]
    founder_rules: Mapping[str, FounderRulePolicy]
    issue_hygiene: HygienePolicy = HygienePolicy(writesEnabled=False, enabledRules=())
    # A malformed issueHygiene block disables only the issue-hygiene surface (B7 D8). The rest of the policy still loads.
    issue_hygiene_error: str | None = None
    # Routine-PR stewardship (routine 19). Absent or malformed => no write authority at all.
    pr_maintenance: PrMaintenancePolicy = PrMaintenancePolicy()
    pr_maintenance_error: str | None = None
    # Browser access for rendered-frontend observation: headless on, real browser off, unless the policy says otherwise.
    browser: BrowserPolicy = BrowserPolicy()

    @classmethod
    def load(cls, repo_root: Path) -> "StewardPolicy":
        policy_path = repo_root / POLICY_RELATIVE_PATH
        try:
            raw_bytes = policy_path.read_bytes()
        except OSError as exc:
            raise PolicyError(f"cannot read Steward policy at {policy_path}: {exc}") from exc
        if len(raw_bytes) > 64 * 1024:
            raise PolicyError("Steward policy exceeds the 64 KiB safety limit")
        try:
            data = yaml.safe_load(raw_bytes.decode("utf-8"))
        except (UnicodeDecodeError, yaml.YAMLError) as exc:
            raise PolicyError(f"invalid Steward policy YAML: {exc}") from exc
        from dataclasses import replace
        from .issuehygiene.authority import closureAuthorityApproved

        loaded = cls._from_mapping(data)
        # A switch or rule-list edit cannot ratify a new external-write authority.
        if not closureAuthorityApproved(repo_root):
            loaded = replace(loaded, issue_hygiene=replace(loaded.issue_hygiene, writesEnabled=False, enabledRules=()))
        # Same rule for PR stewardship: a switch edit alone never grants merge or closure authority.
        if not prAuthorityApproved(repo_root):
            loaded = replace(loaded, pr_maintenance=replace(loaded.pr_maintenance, writesEnabled=False, enabledActions=()))
        return loaded

    @classmethod
    def _from_mapping(cls, data: Any) -> "StewardPolicy":
        if not isinstance(data, dict):
            raise PolicyError("Steward policy must be a YAML mapping")
        unknown = set(data) - _TOP_LEVEL_KEYS - _OPTIONAL_TOP_LEVEL_KEYS
        missing = _TOP_LEVEL_KEYS - set(data)
        if unknown or missing:
            raise PolicyError(
                f"Steward policy keys invalid; missing={sorted(missing)}, unknown={sorted(unknown)}"
            )
        if data["version"] != 1:
            raise PolicyError("Steward policy version must be 1")
        if data["mode"] not in {"report-only", _CLASS_A_MODE}:
            raise PolicyError("Steward policy mode must be report-only or class-a-closed-loop")

        state = _mapping(data["state"], "state")
        if set(state) != {"directory", "receiptsDirectory"}:
            raise PolicyError("state must contain only directory and receiptsDirectory")
        state_directory = _safe_relative_path(state["directory"], "state.directory")
        if state_directory != Path(".gaia/steward"):
            raise PolicyError("Steward V1 state.directory must be .gaia/steward")
        receipts_directory = str(state["receiptsDirectory"])
        if PurePosixPath(receipts_directory) != PurePosixPath("receipts"):
            raise PolicyError("Steward V1 receiptsDirectory must be receipts")

        allowed_writes_raw = data["allowedWrites"]
        if not isinstance(allowed_writes_raw, list) or not allowed_writes_raw:
            raise PolicyError("allowedWrites must be a non-empty list")
        allowed_writes = tuple(str(item) for item in allowed_writes_raw)
        expected_writes = (
            (".gaia/steward/**",)
            if data["mode"] == "report-only"
            else _CLASS_A_ALLOWED_WRITES
        )
        if allowed_writes != expected_writes:
            raise PolicyError(f"Steward {data['mode']} allowedWrites are fixed by policy")

        authority_raw = _mapping(data["authority"], "authority")
        if not authority_raw:
            raise PolicyError("authority must classify at least one debt kind")
        try:
            authority = {
                str(kind): AuthorityClass(str(value))
                for kind, value in authority_raw.items()
            }
        except ValueError as exc:
            raise PolicyError("authority values must be A, B, or C") from exc

        priority_raw = _mapping(data["priority"], "priority")
        if set(priority_raw) != set(authority):
            raise PolicyError("priority and authority must classify the same debt kinds")
        priorities: dict[str, PriorityWeights] = {}
        for kind, raw_weights in priority_raw.items():
            weights = _mapping(raw_weights, f"priority.{kind}")
            if set(weights) != _PRIORITY_KEYS:
                raise PolicyError(f"priority.{kind} must contain exactly {sorted(_PRIORITY_KEYS)}")
            values = {key: _bounded_number(value, f"priority.{kind}.{key}") for key, value in weights.items()}
            if values["expectedCost"] == 0:
                raise PolicyError(f"priority.{kind}.expectedCost must be greater than zero")
            priorities[str(kind)] = PriorityWeights(
                importance=values["importance"],
                decision_impact=values["decisionImpact"],
                exposure=values["exposure"],
                freshness_need=values["freshnessNeed"],
                expected_cost=values["expectedCost"],
            )

        budgets = _mapping(data["budgets"], "budgets")
        if set(budgets) != {"maxObservationsPerRun"}:
            raise PolicyError("budgets must contain only maxObservationsPerRun")
        max_observations = budgets["maxObservationsPerRun"]
        if isinstance(max_observations, bool) or not isinstance(max_observations, int) or max_observations < 1:
            raise PolicyError("maxObservationsPerRun must be a positive integer")

        repairs = _mapping(data["repairs"], "repairs")
        if set(repairs) != _REPAIR_KEYS:
            raise PolicyError("repairs must contain only maxRepairsPerRun and executors")
        max_repairs = repairs["maxRepairsPerRun"]
        if isinstance(max_repairs, bool) or not isinstance(max_repairs, int) or max_repairs < 0:
            raise PolicyError("maxRepairsPerRun must be a non-negative integer")
        executor_data = _mapping(repairs["executors"], "repairs.executors")
        executors: dict[str, RepairExecutorPolicy] = {}
        for executor_id, raw_executor in executor_data.items():
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", executor_id):
                raise PolicyError("repair executor ids must be kebab-case")
            executor = _mapping(raw_executor, f"repairs.executors.{executor_id}")
            if set(executor) != _EXECUTOR_KEYS:
                raise PolicyError(
                    f"repairs.executors.{executor_id} must contain exactly "
                    f"{sorted(_EXECUTOR_KEYS)}"
                )
            debt_kind = _nonempty_string(executor["debtKind"], f"repairs.executors.{executor_id}.debtKind")
            if debt_kind not in authority:
                raise PolicyError(f"repair executor {executor_id} has unclassified debt kind")
            try:
                executor_authority = AuthorityClass(executor["authority"])
            except ValueError as exc:
                raise PolicyError(f"repair executor {executor_id} authority must be A, B, or C") from exc
            if executor_authority is not AuthorityClass.A or authority[debt_kind] is not AuthorityClass.A:
                raise PolicyError(f"repair executor {executor_id} may only execute Class A debt")
            canonical_path = _safe_glob(executor["canonicalPath"], f"repairs.executors.{executor_id}.canonicalPath")
            writable_path = _safe_glob(executor["writablePath"], f"repairs.executors.{executor_id}.writablePath")
            if writable_path not in allowed_writes:
                raise PolicyError(f"repair executor {executor_id} writablePath is not allowed")
            allowed_commands = _string_list(executor["allowedCommands"], f"repairs.executors.{executor_id}.allowedCommands")
            stop_conditions = _string_list(executor["stopConditions"], f"repairs.executors.{executor_id}.stopConditions")
            # A Class A executor is only ever an authority envelope over a
            # registered repair implementation. Policy may narrow that surface
            # by omitting an executor; it may never invent or redirect one.
            spec = spec_by_id(executor_id)
            if spec is None:
                raise PolicyError(f"no registered Class A repair implements executor {executor_id}")
            if (
                debt_kind != spec.debt_kind
                or canonical_path != spec.canonical_glob
                or writable_path != spec.writable_glob
                or spec.check_command not in allowed_commands
                or spec.git_status_command not in allowed_commands
            ):
                raise PolicyError(
                    f"repair executor {executor_id} does not match its fixed authority envelope"
                )
            if any(item.debt_kind == debt_kind for item in executors.values()):
                raise PolicyError(f"multiple repair executors are configured for {debt_kind}")
            executors[executor_id] = RepairExecutorPolicy(
                id=executor_id,
                debt_kind=debt_kind,
                authority=executor_authority,
                canonical_path=canonical_path,
                writable_path=writable_path,
                allowed_commands=allowed_commands,
                stop_conditions=stop_conditions,
            )
        if data["mode"] == "report-only" and (max_repairs or executors):
            raise PolicyError("report-only policy may not authorize repair executors")
        if data["mode"] == _CLASS_A_MODE and not executors:
            raise PolicyError("class-a-closed-loop policy must authorize at least one repair executor")
        # One run may resolve at most one debt per authorized executor. The
        # ceiling stays a policy number so a narrower policy can still cap it.
        if data["mode"] == _CLASS_A_MODE and not 1 <= max_repairs <= len(executors):
            raise PolicyError(
                "class-a-closed-loop maxRepairsPerRun must be between 1 and the authorized executor count"
            )

        routing = _mapping(data["routing"], "routing")
        if set(routing) != _ROUTING_KEYS:
            raise PolicyError(f"routing must contain exactly {sorted(_ROUTING_KEYS)}")
        max_dispatches = routing["maxDispatchesPerRun"]
        lane_raw = _mapping(routing["lane"], "routing.lane")
        if set(lane_raw) != _LANE_KEYS:
            raise PolicyError(f"routing.lane must contain exactly {sorted(_LANE_KEYS)}")
        lane_values: dict[str, int] = {}
        for key, (floor, ceiling) in _LANE_LIMITS.items():
            value = lane_raw[key]
            if isinstance(value, bool) or not isinstance(value, int) or not floor <= value <= ceiling:
                raise PolicyError(
                    f"routing.lane.{key} must be an integer between {floor} and {ceiling}"
                )
            lane_values[key] = value
        # A run may hand out several builds at once, but never more than the lane
        # can hold in flight, so the per-run number can only narrow the lane ceiling.
        if (
            isinstance(max_dispatches, bool)
            or not isinstance(max_dispatches, int)
            or not 1 <= max_dispatches <= lane_values["maxInFlight"]
        ):
            raise PolicyError("routing.maxDispatchesPerRun must be between 1 and routing.lane.maxInFlight")
        lane_policy = LanePolicy(
            max_in_flight=lane_values["maxInFlight"],
            max_attempts=lane_values["maxAttempts"],
            cooldown_seconds=lane_values["cooldownSeconds"],
        )

        budget_raw = _mapping(routing["budget"], "routing.budget")
        if set(budget_raw) != _ROUTING_BUDGET_KEYS:
            raise PolicyError(
                f"routing.budget must contain exactly {sorted(_ROUTING_BUDGET_KEYS)}"
            )
        try:
            routing_budget = RoutingBudget(
                model_calls=budget_raw["modelCalls"],
                max_tokens=budget_raw["maxTokens"],
                max_minutes=budget_raw["maxMinutes"],
            )
        except ValueError as exc:
            raise PolicyError(str(exc)) from exc

        dispatch_data = _mapping(routing["dispatchRules"], "routing.dispatchRules")
        if not dispatch_data:
            raise PolicyError("routing must define at least one dispatch rule")
        dispatch_rules: dict[str, DispatchRulePolicy] = {}
        for rule_id, raw_rule in dispatch_data.items():
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", rule_id):
                raise PolicyError("routing dispatch rule ids must be kebab-case")
            rule = _mapping(raw_rule, f"routing.dispatchRules.{rule_id}")
            if set(rule) != _DISPATCH_RULE_KEYS:
                raise PolicyError(
                    f"routing.dispatchRules.{rule_id} must contain exactly "
                    f"{sorted(_DISPATCH_RULE_KEYS)}"
                )
            debt_kind = _nonempty_string(rule["debtKind"], f"routing.dispatchRules.{rule_id}.debtKind")
            rule_authority = _authority_value(rule["authority"], f"routing.dispatchRules.{rule_id}.authority")
            # Dispatch is the Class B lane and only the Class B lane. A rule may
            # never route Class A work (that belongs to a proven repair) nor
            # Class C work (that belongs to the founder queue).
            if rule_authority is not AuthorityClass.B or authority.get(debt_kind) is not AuthorityClass.B:
                raise PolicyError(
                    f"routing.dispatchRules.{rule_id} must route Class B debt classified as Class B"
                )
            if any(item.debt_kind == debt_kind for item in dispatch_rules.values()):
                raise PolicyError(f"multiple dispatch rules are configured for {debt_kind}")
            prompt_guide = _nonempty_string(
                rule["promptGuide"], f"routing.dispatchRules.{rule_id}.promptGuide"
            )
            _safe_relative_path(prompt_guide, f"routing.dispatchRules.{rule_id}.promptGuide")
            if not prompt_guide.startswith(_ROUTINE_GUIDE_ROOT) or not prompt_guide.endswith(".md"):
                raise PolicyError(
                    f"routing.dispatchRules.{rule_id}.promptGuide must be a markdown routine "
                    f"under {_ROUTINE_GUIDE_ROOT}"
                )
            capability = _nonempty_string(
                rule["capability"], f"routing.dispatchRules.{rule_id}.capability"
            )
            named = find_banned_capability_terms(capability)
            if named:
                raise PolicyError(
                    f"routing.dispatchRules.{rule_id}.capability must describe the "
                    "reasoning the work needs, not who supplies it; it names "
                    f"{named}"
                )
            allowed_paths = tuple(
                _safe_dispatch_glob(item, f"routing.dispatchRules.{rule_id}.allowedPaths")
                for item in _string_list(rule["allowedPaths"], f"routing.dispatchRules.{rule_id}.allowedPaths")
            )
            forbidden_paths = tuple(
                _safe_dispatch_glob(item, f"routing.dispatchRules.{rule_id}.forbiddenPaths")
                for item in _string_list(rule["forbiddenPaths"], f"routing.dispatchRules.{rule_id}.forbiddenPaths")
            )
            if (debt_kind == _WORKFLOW_ROUTE_DEBT_KIND) != (rule_id == _WORKFLOW_ROUTE_RULE_ID):
                raise PolicyError(
                    f"routing.dispatchRules.{rule_id}: the .github/workflows exception belongs to rule "
                    f"{_WORKFLOW_ROUTE_RULE_ID} and debt kind {_WORKFLOW_ROUTE_DEBT_KIND} together; "
                    "neither may be used without the other"
                )
            workflow_route = debt_kind == _WORKFLOW_ROUTE_DEBT_KIND
            if workflow_route:
                # The one exception to the `.github/**` floor. Allowed paths are
                # pinned exactly, and `.github/**` may not stay forbidden: it would
                # forbid the very files the route exists to repair.
                if allowed_paths != _WORKFLOW_ROUTE_ALLOWED:
                    raise PolicyError(
                        f"routing.dispatchRules.{rule_id}.allowedPaths must be exactly "
                        f"{list(_WORKFLOW_ROUTE_ALLOWED)} for {debt_kind}"
                    )
                if ".github/**" in forbidden_paths:
                    raise PolicyError(
                        f"routing.dispatchRules.{rule_id}.forbiddenPaths may not forbid .github/** "
                        f"for {debt_kind}; list the exclusions {list(_WORKFLOW_ROUTE_REQUIRED_FORBIDDEN)}"
                    )
                floor = tuple(
                    item for item in _PROTECTED_DISPATCH_PATHS if item != ".github/**"
                ) + _WORKFLOW_ROUTE_REQUIRED_FORBIDDEN
            else:
                # File globs under .github/ are reachable only through the exception.
                stray = [item for item in allowed_paths + forbidden_paths if _FILE_GLOB.fullmatch(item)]
                if stray:
                    raise PolicyError(
                        f"routing.dispatchRules.{rule_id} may not use file globs {stray}; "
                        f"they are reserved for the {_WORKFLOW_ROUTE_DEBT_KIND} route"
                    )
                floor = _PROTECTED_DISPATCH_PATHS
            # A broader forbidden scope already guards a protected subtree:
            # forbidding registry/** covers registry/schema/**.
            missing_guards = [
                item
                for item in floor
                if not any(_glob_covers(declared, item) for declared in forbidden_paths)
            ]
            if missing_guards:
                raise PolicyError(
                    f"routing.dispatchRules.{rule_id}.forbiddenPaths must include the protected "
                    f"paths {missing_guards}"
                )
            for allowed in allowed_paths:
                if allowed in DISPATCH_EXEMPT_SUBTREES:
                    # One named subtree of founder/**, for one named debt kind,
                    # and nothing broader. Every other protected path still applies.
                    if DISPATCH_EXEMPT_SUBTREES[allowed] != debt_kind:
                        raise PolicyError(
                            f"routing.dispatchRules.{rule_id}.allowedPaths: {allowed} is reserved for "
                            f"{DISPATCH_EXEMPT_SUBTREES[allowed]} rules"
                        )
                    others = tuple(item for item in _PROTECTED_DISPATCH_PATHS if item != "founder/**")
                    if any(_globs_overlap(allowed, item) for item in others):
                        raise PolicyError(f"routing.dispatchRules.{rule_id}.allowedPaths: {allowed} reaches a protected path")
                    continue
                conflict = next(
                    (
                        item
                        for item in _PROTECTED_DISPATCH_PATHS
                        if not (workflow_route and item == ".github/**")
                        if _globs_overlap(allowed, item)
                    ),
                    None,
                )
                if conflict is not None:
                    raise PolicyError(
                        f"routing.dispatchRules.{rule_id}.allowedPaths may not reach the "
                        f"protected path {conflict}: {allowed}"
                    )
            if (debt_kind == _CALIBRATION_ROUTE_DEBT_KIND) != (rule_id == _CALIBRATION_ROUTE_RULE_ID):
                raise PolicyError(
                    f"routing.dispatchRules.{rule_id}: the registry/named write belongs to rule "
                    f"{_CALIBRATION_ROUTE_RULE_ID} and debt kind {_CALIBRATION_ROUTE_DEBT_KIND} together; "
                    "neither may be used without the other"
                )
            if debt_kind == _CALIBRATION_ROUTE_DEBT_KIND:
                if allowed_paths != _CALIBRATION_ROUTE_ALLOWED:
                    raise PolicyError(
                        f"routing.dispatchRules.{rule_id}.allowedPaths must be exactly "
                        f"{list(_CALIBRATION_ROUTE_ALLOWED)} for {debt_kind}"
                    )
                missing = [
                    item for item in _CALIBRATION_ROUTE_REQUIRED_FORBIDDEN
                    if not any(_glob_covers(declared, item) for declared in forbidden_paths)
                ]
                if missing:
                    raise PolicyError(
                        f"routing.dispatchRules.{rule_id}.forbiddenPaths must include {missing} for {debt_kind}"
                    )
            elif any(_globs_overlap(item, "registry/named/**") for item in allowed_paths):
                raise PolicyError(
                    f"routing.dispatchRules.{rule_id}.allowedPaths may not reach registry/named/**; "
                    f"canonical records are written only by the {_CALIBRATION_ROUTE_RULE_ID} route"
                )
            if (debt_kind == WEEKLYDEBTKIND) != (rule_id == WEEKLYRULE):
                raise PolicyError("weekly report debt must use its pinned recovery rule")
            if rule_id == WEEKLYRULE and (
                allowed_paths != WEEKLYPATHS or not any(_glob_covers(path, "registry/**") for path in forbidden_paths)
            ):
                raise PolicyError("weekly report recovery must be confined to report surfaces and forbid registry writes")
            if set(allowed_paths) & set(forbidden_paths):
                raise PolicyError(f"routing dispatch rule {rule_id} path scopes overlap")
            dispatch_rules[rule_id] = DispatchRulePolicy(
                id=rule_id,
                debt_kind=debt_kind,
                authority=rule_authority,
                routine=_nonempty_string(rule["routine"], f"routing.dispatchRules.{rule_id}.routine"),
                objective=_nonempty_string(rule["objective"], f"routing.dispatchRules.{rule_id}.objective"),
                prompt_guide=prompt_guide,
                capability=capability,
                allowed_paths=allowed_paths,
                allowed_commands=_string_list(rule["allowedCommands"], f"routing.dispatchRules.{rule_id}.allowedCommands"),
                forbidden_paths=forbidden_paths,
                stop_conditions=_string_list(rule["stopConditions"], f"routing.dispatchRules.{rule_id}.stopConditions"),
                proof=_string_list(rule["proof"], f"routing.dispatchRules.{rule_id}.proof"),
            )

        founder_data = _mapping(routing["founderRules"], "routing.founderRules")
        if set(founder_data) != set(_FOUNDER_RULE_DEBT):
            raise PolicyError(f"routing must define exactly {sorted(_FOUNDER_RULE_DEBT)}")
        founder_rules: dict[str, FounderRulePolicy] = {}
        for rule_id, raw_rule in founder_data.items():
            rule = _mapping(raw_rule, f"routing.founderRules.{rule_id}")
            if set(rule) != _FOUNDER_RULE_KEYS:
                raise PolicyError(
                    f"routing.founderRules.{rule_id} must contain exactly "
                    f"{sorted(_FOUNDER_RULE_KEYS)}"
                )
            debt_kind = _nonempty_string(rule["debtKind"], f"routing.founderRules.{rule_id}.debtKind")
            rule_authority = _authority_value(rule["authority"], f"routing.founderRules.{rule_id}.authority")
            if (
                debt_kind != _FOUNDER_RULE_DEBT[rule_id]
                or rule_authority is not AuthorityClass.C
                or authority.get(debt_kind) is not AuthorityClass.C
                or rule["decisionTargetField"] != "decisionTarget"
            ):
                raise PolicyError(
                    f"{rule_id} must require decisionTarget for Class C {_FOUNDER_RULE_DEBT[rule_id]} debt"
                )
            founder_rules[rule_id] = FounderRulePolicy(
                id=rule_id,
                debt_kind=debt_kind,
                authority=rule_authority,
                decision_target_field="decisionTarget",
                objective=_nonempty_string(rule["objective"], f"routing.founderRules.{rule_id}.objective"),
            )

        hygiene, hygieneError = _issueHygieneOf(data)
        prPolicy, prError = _prMaintenanceOf(data)
        return cls(
            version=1,
            state_directory=state_directory,
            receipts_directory=receipts_directory,
            allowed_writes=allowed_writes,
            authority=authority,
            priority=priorities,
            max_observations_per_run=max_observations,
            max_repairs_per_run=max_repairs,
            repair_executors=executors,
            max_dispatches_per_run=max_dispatches,
            lane=lane_policy,
            routing_budget=routing_budget,
            dispatch_rules=dispatch_rules,
            founder_rules=founder_rules,
            issue_hygiene=hygiene,
            issue_hygiene_error=hygieneError,
            pr_maintenance=prPolicy,
            pr_maintenance_error=prError,
            browser=_browserOf(data),
        )

    def authority_for(self, kind: str) -> AuthorityClass:
        try:
            return self.authority[kind]
        except KeyError as exc:
            raise PolicyError(f"debt kind is not classified by policy: {kind}") from exc

    def priority_for(self, kind: str, confidence: float) -> Priority:
        try:
            return self.priority[kind].calculate(confidence)
        except KeyError as exc:
            raise PolicyError(f"debt kind has no priority policy: {kind}") from exc

    def executor_for(self, debt_kind: str) -> RepairExecutorPolicy | None:
        matches = [item for item in self.repair_executors.values() if item.debt_kind == debt_kind]
        if len(matches) > 1:
            raise PolicyError(f"multiple repair executors are configured for {debt_kind}")
        return matches[0] if matches else None

    def dispatch_rule_for(self, debt_kind: str) -> DispatchRulePolicy | None:
        matches = [item for item in self.dispatch_rules.values() if item.debt_kind == debt_kind]
        if len(matches) > 1:
            raise PolicyError(f"multiple dispatch rules are configured for {debt_kind}")
        return matches[0] if matches else None

    def founder_rule_for(self, debt_kind: str) -> FounderRulePolicy | None:
        matches = [item for item in self.founder_rules.values() if item.debt_kind == debt_kind]
        if len(matches) > 1:
            raise PolicyError(f"multiple founder rules are configured for {debt_kind}")
        return matches[0] if matches else None


def _mapping(value: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(value, dict):
        raise PolicyError(f"{name} must be a mapping")
    if not all(isinstance(key, str) and key for key in value):
        raise PolicyError(f"{name} keys must be non-empty strings")
    return value


def find_banned_capability_terms(capability: str) -> tuple[str, ...]:
    """Return canonical routing terms forbidden in advisory capability prose."""

    named = {
        match.group(0).lower()
        for word in BANNED_CAPABILITY_WORDS
        if (match := re.search(rf"\b{re.escape(word)}\b", capability, flags=re.IGNORECASE))
    }
    named.update(match.group(0).lower() for match in _BANNED_CAPABILITY_TIER.finditer(capability))
    return tuple(sorted(named))


def _safe_relative_path(value: Any, name: str) -> Path:
    if not isinstance(value, str) or not value:
        raise PolicyError(f"{name} must be a non-empty string")
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts:
        raise PolicyError(f"{name} must be a safe repository-relative path")
    return Path(*path.parts)


def _safe_glob(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.endswith("/**"):
        raise PolicyError(f"{name} must be a safe repository-relative /** path")
    _safe_relative_path(value[:-3], name)
    return value


def _safe_dispatch_glob(value: Any, name: str) -> str:
    """A dispatch path scope: a ``<dir>/**`` subtree, or one ``<dir>/*.<ext>`` file glob.

    File globs match direct children of one directory only. Which rule may carry
    one is decided by the caller, not here.
    """

    if isinstance(value, str) and _FILE_GLOB.fullmatch(value):
        _safe_relative_path(value, name)
        return value
    return _safe_glob(value, name)


def _glob_directory(glob: str) -> tuple[str, ...]:
    """The directory components a scope is rooted at (a file glob's parent)."""

    if glob.endswith("/**"):
        return PurePosixPath(glob[:-3]).parts
    return PurePosixPath(glob).parent.parts


def _glob_covers(outer: str, inner: str) -> bool:
    """Return whether the ``outer`` scope contains the whole ``inner`` one.

    A file glob contains only itself; a subtree contains everything rooted at or
    below its directory.
    """

    if not outer.endswith("/**"):
        return outer == inner
    outer_parts = PurePosixPath(outer[:-3]).parts
    return _glob_directory(inner)[: len(outer_parts)] == outer_parts


def _globs_overlap(first: str, second: str) -> bool:
    """Return whether two ``<dir>/**`` scopes can reach any common path.

    Both are directory subtrees, so they overlap exactly when one directory is
    the other or is an ancestor of it. Comparison is on path components so that
    ``founders/**`` does not read as living under ``founder/**``.
    """

    left = _glob_directory(first)
    right = _glob_directory(second)
    shared = min(len(left), len(right))
    return left[:shared] == right[:shared]


def _nonempty_string(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PolicyError(f"{name} must be a non-empty string")
    return value


def _string_list(value: Any, name: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not value:
        raise PolicyError(f"{name} must be a non-empty list")
    return tuple(_nonempty_string(item, name) for item in value)


def _bounded_number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise PolicyError(f"{name} must be numeric")
    number = float(value)
    if not 0.0 <= number <= 1.0:
        raise PolicyError(f"{name} must be between 0 and 1")
    return number


def _authority_value(value: Any, name: str) -> AuthorityClass:
    try:
        return AuthorityClass(value)
    except (TypeError, ValueError) as exc:
        raise PolicyError(f"{name} must be A, B, or C") from exc
