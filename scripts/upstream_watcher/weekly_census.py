"""Small offline composition of the P2 weekly seams; never an entrypoint.

This one-shot test/demo census accepts a poll explicitly produced by the genuine
collector, plans against the closed-world synthetic issue service, commits only
to a private TemporaryDirectory, and runs the read-only weekly binding. It cannot
grant durable eligibility.
"""
from __future__ import annotations

import dataclasses
import datetime as dt
import re
import tempfile
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from scripts.upstream_watcher import envelope, liveness as watcher_liveness, name_drift as watcher_name_drift, repository_batch, weekly_binding, weekly_collector, weekly_journal, weekly_reducer
from scripts.upstream_watcher.approval import PayloadError
from scripts.upstream_watcher.name_drift import HostedNameDriftResult
from scripts.upstream_watcher.readonly_issue_port import ReadOnlyIssuePort
from scripts.upstream_watcher.weekly_effect import FakeIssueService
from scripts.upstream_watcher.weekly_collector import CollectedPoll


class _FakeIssueReader:
    """A sealed read-only adapter over FakeIssueService's fixture-owned store."""

    __slots__ = ("_service",)
    _ALLOWED = frozenset({"list_issues", "get_issue", "list_comments", "child_state"})

    def __init__(self, service: FakeIssueService, config_repo: str) -> None:
        if type(service) is not FakeIssueService:
            raise PayloadError("weekly census requires the exact FakeIssueService")
        if service.repo != config_repo:
            raise PayloadError("weekly census fake issue store must match the configured repository")
        self._service = service

    @property
    def repo(self) -> str:
        return self._service.repo

    def __getattr__(self, name: str) -> Any:
        if name not in self._ALLOWED:
            raise AttributeError(name)
        return getattr(self._service, name)


class _SealedReadOnlyReader:
    """Sealed read-only adapter over ReadOnlyIssuePort for hosted census."""

    __slots__ = ("_port",)
    _ALLOWED = frozenset({"list_issues", "get_issue", "list_comments", "child_state"})

    def __init__(self, port: ReadOnlyIssuePort, config_repo: str) -> None:
        if type(port) is not ReadOnlyIssuePort:
            raise PayloadError("weekly census requires exact ReadOnlyIssuePort")
        if port.repo != config_repo:
            raise PayloadError("weekly census read-only port must match the configured repository")
        self._port = port

    @property
    def repo(self) -> str:
        return self._port.repo

    def __getattr__(self, name: str) -> Any:
        if name not in self._ALLOWED:
            raise AttributeError(name)
        return getattr(self._port, name)


@dataclass(frozen=True)
class CensusScope:
    named_id: str
    repository: str | None
    collection_status: str
    proof_status: str
    decision: str
    current_version: str | None = None
    release_version: str | None = None
    release_source: str | None = None
    release_time: str | None = None
    structural_delta: tuple[tuple[str, tuple[str, ...]], ...] = ()
    inventory_status: str = "unknown"
    liveness: tuple[tuple[str, str], ...] = ()
    name_drift_ids: tuple[str, ...] = ()
    version_status: str = "unknown"
    delta_status: str = "unknown"
    canonical_removals: tuple[str, ...] = ()
    hold_reason: str | None = None
    name_drift_status: str = "not-applicable"
    name_drift_unchanged_ids: tuple[str, ...] = ()
    name_drift_unknown: tuple[tuple[str, str], ...] = ()
    collection_reason: str | None = None


@dataclass(frozen=True)
class LegacyHold:
    repository: str
    issue: int
    legacy_named_id: str
    current_release_repository: str | None
    hold: str


@dataclass(frozen=True)
class WeeklyCensus:
    """Sanitized observation/plan receipt; no issue payloads, bodies or diagnostics."""

    poll_id: str
    status: str
    scopes: tuple[CensusScope, ...]
    binding_status: str
    repository_statuses: tuple[tuple[str, str], ...]
    refusal: str | None
    logical_candidate_count: int
    known_legacy_holds: tuple[LegacyHold, ...] = ()
    actual_creates: int = 0
    actual_updates: int = 0
    write_authorized: bool = False
    write_readiness: bool = False
    persisted: bool = False
    state_mode: str = "ephemeral-empty"
    dispositions: tuple[Any, ...] = ()


_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,127}\Z")
_EMPTY_PROJECTION = (None, None, None, None, (), (), (), ())
_ALLOWED_OBSERVED_PROOF_REASONS = frozenset({
    "bootstrap-finding",
    "non-component-mode",
    "missing-tree-enumeration",
    "incomplete-tree-enumeration",
    "component-root-mismatch",
    "inventory-qualification-failed",
})


def _sanitize_collection_reason(
    result: Any,
    *,
    invalid_observed: bool,
    incomplete_component: bool,
) -> str | None:
    """Project a bounded, sanitized reason code for collection/proof failures."""
    if result.status == "unknown":
        reason = getattr(result, "proof_reason", None)
        if not isinstance(reason, str):
            return "unknown"
        if reason in {"uncorroborated-404", "unknown-evidence"}:
            return reason
        sanitized = weekly_collector._sanitize_release_proof_unknown_reason(reason)
        if sanitized != "unknown-evidence":
            return sanitized
        return "unknown"
    if result.status == "unavailable":
        reason = getattr(result, "unavailable_reason", None) or getattr(result, "proof_reason", None)
        if isinstance(reason, str) and (
            reason in {"permanent", "suite-unavailable"}
            or (reason.startswith("permanent-http-") and reason[15:].isdigit() and len(reason) <= 24)
            or reason == "permanent-http-403-refusal"
        ):
            return reason
        return "unavailable"
    if invalid_observed or incomplete_component:
        reason = getattr(result, "proof_reason", None)
        if not isinstance(reason, str):
            return "unknown"
        if reason in _ALLOWED_OBSERVED_PROOF_REASONS:
            return reason
        sanitized = weekly_collector._sanitize_release_proof_unknown_reason(reason)
        if sanitized != "unknown-evidence":
            return sanitized
        return "unknown"
    return None


def _validate_hosted_name_drift(
    result: Any,
    authority: Mapping[str, dict[str, Any]],
) -> tuple[bool, str, tuple[str, ...], tuple[tuple[str, str], ...]]:
    """Validate hosted-only ``HostedNameDriftResult`` against local authority and allowlisted codes."""
    nd = getattr(result, "name_drift_result", None)
    if nd is None:
        return True, "not-applicable", (), ()
    if type(nd) is not HostedNameDriftResult:
        return False, "unknown", (), ()
    meta = authority.get(result.named_id)
    if not isinstance(meta, dict):
        return False, "unknown", (), ()
    components = set(meta.get("suiteComponents") or [])
    if (
        not isinstance(nd.verified_unchanged, tuple)
        or not isinstance(nd.verified_drift, tuple)
        or not isinstance(nd.unknown, tuple)
    ):
        return False, "unknown", (), ()
    if (
        len(nd.verified_unchanged) > envelope.MAX_ROWS
        or len(nd.verified_drift) > envelope.MAX_ROWS
        or len(nd.unknown) > envelope.MAX_ROWS
    ):
        return False, "unknown", (), ()
    unchanged_set: set[str] = set()
    for ident in nd.verified_unchanged:
        if (
            not isinstance(ident, str)
            or ident not in components
            or not envelope.IDENTIFIER.fullmatch(ident)
            or ident in unchanged_set
        ):
            return False, "unknown", (), ()
        unchanged_set.add(ident)
    drift_set: set[str] = set()
    for ident in nd.verified_drift:
        if (
            not isinstance(ident, str)
            or ident not in components
            or not envelope.IDENTIFIER.fullmatch(ident)
            or ident in drift_set
            or ident in unchanged_set
        ):
            return False, "unknown", (), ()
        drift_set.add(ident)
    unknown_pairs: list[tuple[str, str]] = []
    seen_unknown: set[str] = set()
    for pair in nd.unknown:
        if not isinstance(pair, tuple) or len(pair) != 2:
            return False, "unknown", (), ()
        ident, code = pair
        if (
            not isinstance(code, str)
            or code not in watcher_name_drift.HOSTED_NAME_DRIFT_UNKNOWN_REASONS
            or not isinstance(ident, str)
            or ident in seen_unknown
            or ident in unchanged_set
            or ident in drift_set
        ):
            return False, "unknown", (), ()
        if ident != "?" and (ident not in components or not envelope.IDENTIFIER.fullmatch(ident)):
            return False, "unknown", (), ()
        seen_unknown.add(ident)
        unknown_pairs.append((ident, code))
    if not unknown_pairs and (unchanged_set | drift_set) != components:
        return False, "unknown", (), ()
    if isinstance(result.finding, dict):
        finding_drift_ids = {
            row.get("skillId")
            for row in (result.finding.get("nameDrift") or [])
            if isinstance(row, dict)
        }
        if finding_drift_ids != drift_set:
            return False, "unknown", (), ()
    return True, nd.status, tuple(sorted(unchanged_set)), tuple(sorted(unknown_pairs))


def _validate_hosted_release_fields(
    result: Any,
    authority: Mapping[str, dict[str, Any]],
    *,
    expect_same_version: bool,
) -> tuple[str | None, str, str, str] | None:
    """Validate hosted release-only observation fields against local authority."""
    if not isinstance(result.finding, dict):
        return None
    try:
        finding_id = result.finding.get("skillId")
        if finding_id is not None and finding_id != result.named_id:
            return None
        auth_repo = envelope.authority_repository(result.named_id, authority)
        if auth_repo != result.repository:
            return None
        rel_ver = result.finding.get("newVersion")
        rel_url = result.finding.get("sourceUrl")
        rel_time = result.finding.get("releasedAt")
        rel_cur = result.finding.get("currentVersion")
        auth_ver = (authority.get(result.named_id, {}).get("upstream") or {}).get("version")
        if not isinstance(rel_ver, str) or not _TOKEN.fullmatch(rel_ver):
            return None
        if expect_same_version:
            if rel_ver != auth_ver:
                return None
            rel_cur = rel_ver
        else:
            if rel_ver == auth_ver:
                return None
            if rel_cur is not None and (not isinstance(rel_cur, str) or not _TOKEN.fullmatch(rel_cur)):
                return None
            if rel_cur != auth_ver:
                return None
        if (
            not isinstance(rel_url, str)
            or len(rel_url) > 512
            or not isinstance(rel_time, str)
            or envelope.release_repository(rel_url, rel_ver) != auth_repo
        ):
            return None
        weekly_reducer.parse_strict_utc(rel_time)
        from scripts.upstream_watcher.releaseidentity import validateReleaseSource
        validateReleaseSource({"skillId": result.named_id, "sourceUrl": rel_url})
        return rel_cur, rel_ver, rel_url, rel_time
    except Exception:  # steward: best-effort: any envelope validation failure means no accepted release (fail-closed None)
        return None


def _safe_release_projection(result, authority, accepted):
    empty = _EMPTY_PROJECTION
    if result.status != "observed" or not accepted or not isinstance(result.finding, dict):
        return empty
    finding = result.finding
    try:
        repo, named, _, _ = weekly_reducer._validate_raw_observation(finding, authority)
        if (repo, named) != (result.repository, result.named_id):
            return empty
        weekly_reducer.parse_strict_utc(finding["releasedAt"])
        version, source = finding["newVersion"], finding["sourceUrl"]
        if not _TOKEN.fullmatch(version) or len(source) > 512:
            return empty
        current = finding.get("currentVersion")
        if current is not None and (not isinstance(current, str) or not _TOKEN.fullmatch(current)):
            return empty
        delta = []
        for key in ("componentAdds", "componentRemoves"):
            values = finding[key]
            if len(values) > envelope.MAX_ROWS or not all(isinstance(x, str) and _TOKEN.fullmatch(x) for x in values):
                return empty
            delta.append((key, tuple(sorted(values))))
        components = set(authority[named].get("suiteComponents") or [])
        live = set()
        for row in finding["linkLiveness"]:
            ident, status = row.get("skillId"), row.get("status")
            if ident not in components or not isinstance(ident, str) or not envelope.IDENTIFIER.fullmatch(ident):
                return empty
            comp_meta = authority.get(ident)
            expected_url = (comp_meta.get("links") or {}).get("github") if isinstance(comp_meta, dict) else None
            if (not isinstance(comp_meta, dict) or comp_meta.get("id") != ident
                    or not isinstance(expected_url, str) or not expected_url
                    or row.get("url") != expected_url):
                return empty
            if "rawUrl" in row and row.get("rawUrl") != watcher_liveness.blob_to_raw(expected_url):
                return empty
            if status == "network_error":
                code = status
            elif type(status) is int and 100 <= status <= 599 and not 200 <= status < 300:
                code = str(status)
            else:
                return empty
            live.add((ident, code))
        live_ids = {item[0] for item in live}
        for ident in finding.get("linkLivenessUnknown") or []:
            comp_meta = authority.get(ident) if isinstance(ident, str) else None
            expected_url = (comp_meta.get("links") or {}).get("github") if isinstance(comp_meta, dict) else None
            if (not isinstance(ident, str) or ident not in components
                    or not envelope.IDENTIFIER.fullmatch(ident) or ident in live_ids
                    or not isinstance(comp_meta, dict) or comp_meta.get("id") != ident
                    or not isinstance(expected_url, str) or not expected_url):
                return empty
            live.add((ident, "network_error"))
        drift = set()
        for row in finding["nameDrift"]:
            ident = row.get("skillId")
            if ident not in components or not isinstance(ident, str) or not envelope.IDENTIFIER.fullmatch(ident):
                return empty
            drift.add(ident)
        if len(live) > envelope.MAX_ROWS or len(drift) > envelope.MAX_ROWS:
            return empty
        return current, version, source, finding["releasedAt"], tuple(delta), tuple(sorted(live)), tuple(sorted(drift)), (repo, named)
    except (PayloadError, ValueError, TypeError, KeyError, AttributeError):
        return empty


def run_weekly_census(
    suites: Sequence[Mapping[str, Any]],
    authority: Mapping[str, dict[str, Any]],
    fake_issues: FakeIssueService,
    collected: CollectedPoll,
    *,
    poll_id: str,
    observed_at: dt.datetime | str,
    state_mode: str,
    config_repo: str,
    held_repos: frozenset[str] = frozenset(),
    held_named_ids: frozenset[str] = frozenset(),
    unavailable_named_ids: frozenset[str] = frozenset(),
    index_loader,
    policy: dict[str, Any],
    historical_loader=lambda _identifier: {},
) -> WeeklyCensus:
    """Compose offline seams with empty state (exact FakeIssueService only)."""
    reader = _FakeIssueReader(fake_issues, config_repo)
    return _run_weekly_census_impl(
        suites,
        authority,
        reader,
        collected,
        poll_id=poll_id,
        observed_at=observed_at,
        state_mode=state_mode,
        held_repos=held_repos,
        held_named_ids=held_named_ids,
        unavailable_named_ids=unavailable_named_ids,
        index_loader=index_loader,
        policy=policy,
        historical_loader=historical_loader,
        allow_hosted_release_projection=False,
    )


def run_hosted_weekly_census(
    suites: Sequence[Mapping[str, Any]],
    authority: Mapping[str, dict[str, Any]],
    issue_port: ReadOnlyIssuePort,
    collected: CollectedPoll,
    *,
    poll_id: str,
    observed_at: dt.datetime | str,
    state_mode: str,
    config_repo: str,
    held_repos: frozenset[str] = frozenset(),
    held_named_ids: frozenset[str] = frozenset(),
    unavailable_named_ids: frozenset[str] = frozenset(),
    index_loader,
    policy: dict[str, Any],
    historical_loader=lambda _identifier: {},
) -> WeeklyCensus:
    """Hosted read-only census wrapper accepting exact ReadOnlyIssuePort only."""
    reader = _SealedReadOnlyReader(issue_port, config_repo)
    return _run_weekly_census_impl(
        suites,
        authority,
        reader,
        collected,
        poll_id=poll_id,
        observed_at=observed_at,
        state_mode=state_mode,
        held_repos=held_repos,
        held_named_ids=held_named_ids,
        unavailable_named_ids=unavailable_named_ids,
        index_loader=index_loader,
        policy=policy,
        historical_loader=historical_loader,
        allow_hosted_release_projection=True,
    )


def _run_weekly_census_impl(
    suites: Sequence[Mapping[str, Any]],
    authority: Mapping[str, dict[str, Any]],
    reader: _FakeIssueReader | _SealedReadOnlyReader,
    collected: CollectedPoll,
    *,
    poll_id: str,
    observed_at: dt.datetime | str,
    state_mode: str,
    held_repos: frozenset[str] = frozenset(),
    held_named_ids: frozenset[str] = frozenset(),
    unavailable_named_ids: frozenset[str] = frozenset(),
    index_loader,
    policy: dict[str, Any],
    historical_loader=lambda _identifier: {},
    allow_hosted_release_projection: bool = False,
) -> WeeklyCensus:
    if state_mode != "ephemeral-empty":
        raise PayloadError("weekly census supports only explicitly empty ephemeral state; supplied named-v3 state is deferred")
    if not isinstance(poll_id, str) or not poll_id:
        raise PayloadError("poll_id must be explicit")
    if not isinstance(suites, Sequence) or isinstance(suites, (str, bytes)):
        raise PayloadError("suites must be an explicit sequence")
    if type(collected) is not CollectedPoll or collected.poll_id != poll_id:
        raise PayloadError("weekly census requires a CollectedPoll for the exact expected poll ID")
    suite_ids = [fm.get("id") for fm in suites if isinstance(fm, Mapping)]
    if len(suite_ids) != len(suites) or any(not isinstance(item, str) for item in suite_ids):
        raise PayloadError("weekly census suites must have exact named IDs")
    result_ids = [item.named_id for item in collected.results]
    if (len(set(suite_ids)) != len(suite_ids) or len(set(result_ids)) != len(result_ids)
            or set(suite_ids) != set(result_ids)):
        raise PayloadError("weekly census suite IDs must exactly match collected scopes")
    observations = collected.observed_findings
    observed_results = [item for item in collected.results if item.status == "observed"]
    if len(observations) != len(observed_results) or any(
        not isinstance(item.finding, dict) or sum(
            weekly_collector._observations_match_exactly(item.finding, obs) for obs in observations
        ) != 1 for item in observed_results
    ):
        raise PayloadError("weekly census observations disagree with collected results")

    invalid_observed_ids: set[str] = set()
    valid_observed_findings: list[dict[str, Any]] = []
    validated_name_drift: dict[str, tuple[str, tuple[str, ...], tuple[tuple[str, str], ...]]] = {}
    for item in collected.results:
        if item.status != "observed":
            continue
        nd_ok, nd_status, nd_unchanged, nd_unknown = _validate_hosted_name_drift(item, authority)
        if not nd_ok or _safe_release_projection(item, authority, True) == _EMPTY_PROJECTION:
            invalid_observed_ids.add(item.named_id)
        else:
            validated_name_drift[item.named_id] = (nd_status, nd_unchanged, nd_unknown)
            valid_observed_findings.append(item.finding)

    # reader is already validated by run_weekly_census / run_hosted_weekly_census.
    report, planner_code = repository_batch.run_repository_batch(
        valid_observed_findings, reader, apply=False, authority=authority,
        index_loader=index_loader, policy=policy, historical_loader=historical_loader,
        plan_only=True,
    )
    complete = planner_code == 0 and not report.get("unknownEvidence")
    poll = weekly_collector.build_poll_input(
        poll_id, observed_at, report, collected, authority, complete=complete,
        held_repos=held_repos, held_named_ids=held_named_ids,
        unavailable_named_ids=unavailable_named_ids,
    )
    verified_inv_ids = {
        inv.named_id for inv in poll.complete_inventories if inv.poll_id == poll_id
    }
    incomplete_component_ids = {
        item.named_id
        for item in collected.results
        if item.status == "observed"
        and item.named_id not in invalid_observed_ids
        and isinstance(item.finding, dict)
        and item.finding.get("finding_type") == "update"
        and item.finding.get("mode") == "components"
        and item.named_id not in verified_inv_ids
    }
    incomplete_name_drift_ids = {
        item.named_id
        for item in collected.results
        if item.status == "observed"
        and item.named_id not in invalid_observed_ids
        and item.named_id in validated_name_drift
        and validated_name_drift[item.named_id][0] == "unknown"
    }
    incomplete_proof_ids = incomplete_component_ids | incomplete_name_drift_ids
    poll_for_binding = (
        dataclasses.replace(poll, held_named_ids=poll.held_named_ids | frozenset(incomplete_proof_ids))
        if incomplete_proof_ids
        else poll
    )

    with tempfile.TemporaryDirectory(prefix="gaia-weekly-census-") as tmp:
        path = f"{tmp}/named-v3.json"
        commit = weekly_journal.commit_poll(path, poll_for_binding, authority, allow_bootstrap=True, initialized=False)
        bound = weekly_binding.bind_weekly_plans(
            commit, poll_for_binding, reader, authority, index_loader=index_loader, policy=policy,
            historical_loader=historical_loader, journal_path=path,
        )

    known_holds = []
    for hold in report.get("knownLegacyHolds", []):
        if not isinstance(hold, dict):
            continue
        try:
            repo = envelope.repository(hold.get("repository"))
            current = hold.get("currentReleaseRepository")
            if current is not None:
                current = envelope.repository(current)
            identifier, number = hold.get("legacyNamedId"), hold.get("issue")
            if (hold.get("kind") != "preserve-legacy-reference"
                    or hold.get("hold") != "separate-migration-approval-required"
                    or hold.get("writeReadiness") is not False
                    or type(number) is not int or number < 1
                    or not isinstance(identifier, str) or not envelope.IDENTIFIER.fullmatch(identifier)):
                continue
            known_holds.append(LegacyHold(repo, number, identifier, current, hold["hold"]))
        except PayloadError:
            continue

    held_repo_set, held_named_set, unavailable_set = set(poll.held_repos), set(poll.held_named_ids), set(poll.unavailable_named_ids)
    scopes = []
    for result in collected.results:
        validated_same_version = (
            _validate_hosted_release_fields(result, authority, expect_same_version=True)
            if (
                allow_hosted_release_projection
                and result.status == "up-to-date"
                and result.release_status == "same-version"
                and result.proof_reason == "same-version"
            )
            else None
        )
        same_version_ok = validated_same_version is not None
        validated_release_obs = (
            _validate_hosted_release_fields(result, authority, expect_same_version=False)
            if (
                allow_hosted_release_projection
                and result.status == "unknown"
                and result.release_status == "release-observed"
            )
            else None
        )
        release_observed_ok = validated_release_obs is not None
        no_visible_latest_ok = (
            allow_hosted_release_projection
            and result.status == "up-to-date"
            and result.release_status == "no-visible-latest-release"
            and result.proof_reason == "no-visible-latest-release"
        )
        if same_version_ok or no_visible_latest_ok:
            if not complete or collected.unknown_evidence:
                decision = "unknown"
            elif result.named_id in held_named_set:
                decision = "held-named-scope"
            elif result.repository in held_repo_set:
                decision = "held-repository-scope"
            else:
                decision = "same-version" if same_version_ok else "no-visible-latest-release"
        elif result.status in {"unknown", "up-to-date"} or result.named_id in invalid_observed_ids or result.named_id in incomplete_proof_ids:
            decision = "unknown"
        elif result.named_id in held_named_set:
            decision = "held-named-scope"
        elif result.repository in held_repo_set:
            decision = "held-repository-scope"
        elif result.named_id in unavailable_set or result.status == "unavailable":
            decision = "unavailable"
        elif collected.unknown_evidence:
            decision = "unknown"
        else:
            reduced = commit.reduction.decisions.get((result.repository, result.named_id))
            binding = bound.repositories.get(result.repository)
            if (reduced is not None and reduced.eligible and bound.status == "bound"
                  and binding is not None and binding.status == "candidate-intent"
                  and any(member.named_id == result.named_id for member in binding.selected_members)):
                decision = "eligible-for-read-only-binding"
            elif reduced is not None and not reduced.eligible and reduced.decision == "hold":
                decision = "hold"
            else:
                decision = "unknown"
        scope_key = (result.repository, result.named_id)
        accepted = commit.reduction.status == "applied" and scope_key in commit.reduction.accepted_scopes
        reduced = commit.reduction.decisions.get(scope_key) if accepted else None
        matching_planned = [item for item in poll.planned_findings if item.get("skillId") == result.named_id]
        planned = matching_planned[0] if len(matching_planned) == 1 else None
        # Held or incomplete-tree scopes are not folded as eligible by the
        # reducer. Their raw observation may still be displayed as observational
        # only after canonical validation.
        observational_valid = False
        if (not accepted and (commit.reduction.status == "applied" or not poll_for_binding.complete)
                and planned is not None
                and result.named_id not in invalid_observed_ids
                and (result.repository in held_repo_set or result.named_id in held_named_set
                     or result.named_id in incomplete_proof_ids or not poll_for_binding.complete)
                and not any(r.named_id == result.named_id for r in commit.reduction.rejected_observations)):
            try:
                pr, pn, _, pv = weekly_reducer._validate_planned_finding(planned, authority)
                observational_valid = ((pr, pn) == scope_key and isinstance(result.finding, dict)
                                       and pv.get("sourceUrl") == result.finding.get("sourceUrl")
                                       and pv.get("newVersion") == result.finding.get("newVersion"))
            except (PayloadError, ValueError, TypeError, KeyError):
                pass
        current_version, version, source, released, delta, liveness, drift_ids, checked = _safe_release_projection(result, authority, accepted or observational_valid)
        removals = ()
        canonical_source = reduced.finding if (accepted and reduced is not None and isinstance(reduced.finding, dict)) else None
        if checked and accepted and canonical_source is not None:
            try:
                planned_repo, planned_id, _, validated = weekly_reducer._validate_planned_finding(canonical_source, authority)
                values = validated.get("componentRemoves", [])
                if (planned_repo, planned_id) == checked and len(values) <= envelope.MAX_ROWS and all(
                    isinstance(x, str) and envelope.IDENTIFIER.fullmatch(x) for x in values
                ):
                    removals = tuple(sorted(values))
            except (PayloadError, ValueError, TypeError, KeyError):
                pass
        non_component_fact = (
            result.status == "observed"
            and result.named_id not in invalid_observed_ids
            and result.named_id not in incomplete_component_ids
            and result.status != "unavailable"
            and isinstance(result.finding, dict)
            and (result.finding.get("finding_type") == "bootstrap" or result.finding.get("mode") == "version-only")
        )
        if non_component_fact:
            inventory = "not-applicable"
        elif result.named_id not in invalid_observed_ids and result.named_id in verified_inv_ids:
            inventory = "verified"
        else:
            inventory = "unknown"
        proof = (
            "unknown"
            if result.named_id in invalid_observed_ids
            else (
                "verified"
                if inventory == "verified"
                else (
                    result.proof_reason
                    if result.proof_reason in {
                        "bootstrap-finding",
                        "non-component-mode",
                        "missing-tree-enumeration",
                        "incomplete-tree-enumeration",
                        "component-root-mismatch",
                    }
                    else "unknown"
                )
            )
        )
        if result.status == "observed" and inventory == "unknown" and decision == "eligible-for-read-only-binding":
            decision = "unknown"
        if result.named_id in held_named_set:
            hold_reason = "held-named-scope"
        elif result.repository in held_repo_set:
            hold_reason = "held-repository-scope"
        elif result.named_id in incomplete_component_ids:
            hold_reason = "incomplete-tree"
        elif result.named_id in incomplete_name_drift_ids:
            hold_reason = "incomplete-name-drift"
        elif decision == "hold":
            hold_reason = "non-flush-window"
        else:
            hold_reason = None
        if result.named_id in invalid_observed_ids or release_observed_ok:
            nd_status, nd_unchanged, nd_unknown = "unknown", (), ()
        elif same_version_ok or no_visible_latest_ok or result.status != "observed":
            nd_status, nd_unchanged, nd_unknown = "not-applicable", (), ()
        else:
            nd_status, nd_unchanged, nd_unknown = validated_name_drift.get(
                result.named_id, ("not-applicable", (), ())
            )
        if same_version_ok and validated_same_version is not None:
            current_version, version, source, released = validated_same_version
            collection_status = "same-version"
            proof = "same-version"
            inventory = "not-applicable"
            version_status = "same-version"
            delta_status = "not-applicable"
        elif no_visible_latest_ok:
            collection_status = "no-visible-latest-release"
            proof = "no-visible-latest-release"
            inventory = "not-applicable"
            version_status = "no-visible-latest-release"
            delta_status = "not-applicable"
        elif release_observed_ok and validated_release_obs is not None:
            current_version, version, source, released = validated_release_obs
            collection_status = "unknown"
            proof = "unknown"
            inventory = "unknown"
            version_status = "release-observed"
            delta_status = "unknown"
        else:
            collection_status = "no-finding-unconfirmed" if result.status == "up-to-date" else result.status
            version_status = "release-observed" if checked else ("no-finding-unconfirmed" if result.status == "up-to-date" else "unknown")
            delta_status = "observational-raw" if checked else "unknown"
        collection_reason = _sanitize_collection_reason(
            result,
            invalid_observed=result.named_id in invalid_observed_ids,
            incomplete_component=result.named_id in incomplete_component_ids,
        )
        scopes.append(CensusScope(
            result.named_id, result.repository, collection_status, proof, decision,
            current_version, version, source, released, delta, inventory, liveness, drift_ids,
            version_status, delta_status, removals, hold_reason,
            nd_status, nd_unchanged, nd_unknown, collection_reason,
        ))

    repo_statuses = tuple((repo, item.status) for repo, item in sorted(bound.repositories.items()))
    global_unknown = (planner_code != 0 or bool(report.get("unknownEvidence"))
                      or bool(collected.unknown_evidence)
                      or bool(invalid_observed_ids)
                      or bool(incomplete_proof_ids)
                      or commit.reduction.status != "applied"
                      or bool(commit.reduction.rejected_observations)
                      or any(item.status in {"ambiguous", "declined", "incomplete"}
                             for item in bound.repositories.values())
                      or any(scope.decision == "unknown" for scope in scopes))
    if global_unknown:
        status = "unknown-incomplete"
    elif bound.status == "refused":
        status = "global-refusal"
    elif held_repo_set or held_named_set or unavailable_set or known_holds:
        status = "scoped-holds-or-unavailable"
    elif bound.status in {"bound", "idle"} and poll.complete:
        status = "observed-plan-only"
    else:
        status = "unknown-incomplete"
    refusal_code = bound.refusal_reason if bound.refusal_reason in {"incomplete-poll", "invalid-poll", "untrusted-binding"} else None
    return WeeklyCensus(
        poll_id, status, tuple(scopes), bound.status, repo_statuses, refusal_code,
        len(bound.candidate_intents), tuple(known_holds), actual_creates=0, actual_updates=0,
        write_authorized=False, write_readiness=False, persisted=False,
    )
