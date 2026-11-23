"""
scripts.upstream_watcher.watcher — main entry point for the Gaia upstream watcher.

Usage
-----
    python scripts/upstream_watcher/watcher.py [--dry-run] [--apply] [--skill <id>]
        [--child-mode batch|fanout] [--escalate <candidate-id>] [--report FILE] [--verbose]

Flags
-----
--dry-run         (default) Print findings as a markdown report; do NOT create issues.
--apply           Envelope routes hold --apply fail-closed (exit 4, zero writes).
                  The scheduled workflow alone selects the existing legacy fanout writer.
--skill <id>      Scope to a single suite skill-id (e.g. mattpocock/skills).
--child-mode M    fanout (default): preserve the deployed emission contract.
                  batch: opt-in payloadVersion 2 record, no per-candidate children.
--staging MODE    off (default): write whenever a finding exists, exactly as before.
                  weekly: staged batching (#2283, founder ruling #12). Requires --child-mode batch. Every run still
                  observes; the one umbrella per upstream repository is written only on the flush weekday, once the
                  FIRST pending observation of the change is a window old (release age plays no part), or at once for
                  an urgent finding (a tracked component's link is 404/410 in a check that ran).
--staging-journal FILE        REQUIRED with --staging weekly: the durable pending-observation journal (JSON, self-digested).
                              Missing or corrupt = fail closed: the run stops before ANY GitHub write (suites and
                              bootstrap findings), every suite is held, exit 3. Written on --apply or
                              --staging-bootstrap; a corrupt journal is never overwritten. Pending rows are never
                              dropped: they are cleared only once demonstrably incorporated in a flush.
--staging-bootstrap           Explicitly allow a first run with no journal yet, or (with --staging-initialized) recovery
                              of a lost journal by re-observing current upstream state: observations of candidates no
                              longer upstream are lost and first-seen provenance of the rest restarts (rows are marked
                              provenanceReset: true). Never papers over a corrupt journal.
--staging-initialized         The durable initialized marker (repo variable UPSTREAM_STAGING_INITIALIZED=true): a missing
                              journal is then a LOST journal (cache eviction), not a first run.
Note: a staged --apply additionally requires env STEWARD_ISSUE_HYGIENE_V2=true, checked before any write.
Note: --staging cannot be combined with --escalate, --challenge-watch or --challenge-only (separate write
paths that never load the journal); the CLI rejects the combination before anything runs.
--staging-flush-day DAY       Flush weekday for --staging weekly (default monday, UTC).
--staging-as-of ISO           Treat this instant as now (dry-run replays and tests).
--staged-fanout   Weekly-gated legacy fanout (UPSTREAM_BATCH_STAGING=weekly): observe every day into the journal and
                  hand only flushed or urgent findings (and one-time bootstrap baselines) to the deployed legacy writer.
                  Requires --staging weekly and --child-mode fanout. --apply is accepted only on the schedule event
                  (GITHUB_EVENT_NAME=schedule) with STEWARD_ISSUE_HYGIENE_V2=true; a dry run with --staging-bootstrap
                  creates the journal without any GitHub write. Refused with --scheduled-legacy-fanout, so no
                  observation can be written by both writers. See staged_fanout.py.
--escalate ID     Create (or adopt) ONE intake child for the batch row ``ID``
                  (for example ``garrytan/gbrain:foo``) and exit.
--report FILE     Write the JSON run report (issuesCreated, issuesUpdated,
                  suppressedDuplicates, retainedCandidates, unknownEvidence, suites).
--verbose         Extra logging to stderr.
--challenge-only  Run ONLY the opt-in two-sided challenge watch (no suite poll, no issue writes). The workflow
                  runs this in its own job, the only one granted ``contents: write``, because the shared CAS
                  ledger pushes the ``steward/ledger`` ref. Implies --challenge-watch.

Exit codes
----------
0  Success (even when some suites are skipped or have no findings).
1  Hard failure (import error, unrecoverable exception).
2  Escalation target not found in any open umbrella.
3  Unknown evidence or a stopped writer; see unknownEvidence in the report.
   Global poll failure stops before issue writes. Once legacy fanout starts,
   later list, identity, or write failures may leave partial effects.
4  Plan-only / operational hold: --apply was requested on a held or plan-only
   watcher envelope route (zero issue writes were made).

A suite that is permanently refused, or whose truncated tree cannot be walked within budget, is skipped for the
run and listed under ``unavailable`` (its ``reason`` is ``permanent`` or ``tree-truncated``). It never blocks the
other suites and never produces a finding.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

# Ensure project root on sys.path for `scripts.*` imports when run directly
_HERE = Path(__file__).resolve()
_REPO_ROOT = _HERE.parent.parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.lib.github_api import (
    GitHubFetchError,
    GitHubNotFound,
    fetch_json,
    is_permanent_unavailable,
)
from scripts.lib.named_iterator import iter_named_skills
from scripts.upstream_watcher.challenge_watch import (
    ChallengeWatchResult,
    WatchBudget,
    run_challenge_watch,
)
from scripts.upstream_watcher.finder import (
    compute_finding,
    detect_mode,
    iter_suite_skills,
    resolve_suite_source,
)
from scripts.upstream_watcher import staging
from scripts.upstream_watcher.batch import new_report
from scripts.upstream_watcher.live import (
    LiveGh,
    SuiteUnavailable,
    UnknownEvidenceError,
    retry_transient,
    unknown_read_detail,
)
from scripts.upstream_watcher.liveness import (
    ComponentTreeEnumeration,
    check_component_liveness,
    enumerate_component_tree,
    fetch_component_diff,
)
from scripts.upstream_watcher.name_drift import check_name_drift

# ---------------------------------------------------------------------------
# Registry map builder
# ---------------------------------------------------------------------------


def _build_registry_map(root: Path | None = None) -> dict[str, dict]:
    """Return a dict mapping skill-id → frontmatter for all named skills."""
    authority = {}
    for _path, fm in iter_named_skills(root=root):
        identifier = fm.get("id")
        if not identifier:
            continue
        if identifier in authority:
            raise ValueError(f"duplicate canonical named identity: {identifier}")
        authority[identifier] = fm
    return authority


# ---------------------------------------------------------------------------
# Markdown report renderer (dry-run output)
# ---------------------------------------------------------------------------


def _render_report(
    full_findings: list[dict],
    challenge_result: ChallengeWatchResult | None = None,
) -> str:
    """Render full_findings and optional challenge_result as a markdown report for stdout."""
    if not full_findings and not (challenge_result and challenge_result.packets):
        base = "# Upstream Watcher — Dry-Run Report\n\n_No findings. All suites are up-to-date (or had no release data)._\n"
        if challenge_result and challenge_result.summaries:
            base += (
                f"\n## Challenge Watch Summary\n"
                f"- **Active monitored challenges:** {challenge_result.active_count}\n"
                f"- **Resolved (returned to routine):** {challenge_result.resolved_count}\n"
                f"- **Unverified inputs rejected:** {challenge_result.rejected_unverified_count}\n"
                f"- **Trusted receipt resolver unavailable:** {challenge_result.unavailable_count}\n"
                f"- **New verification packets emitted:** {len(challenge_result.packets)}\n"
            )
        return base

    lines = ["# Upstream Watcher — Dry-Run Report", ""]
    lines.append(f"**Total findings:** {len(full_findings)}")
    lines.append("")

    if challenge_result:
        lines.append(f"## Two-Sided Challenge Watch")
        lines.append(f"- **Active challenges:** {challenge_result.active_count}")
        lines.append(f"- **Resolved challenges (returned to routine):** {challenge_result.resolved_count}")
        lines.append(f"- **Unverified inputs rejected:** {challenge_result.rejected_unverified_count}")
        lines.append(f"- **Trusted receipt resolver unavailable:** {challenge_result.unavailable_count}")
        lines.append(f"- **Verification packets emitted:** {len(challenge_result.packets)}")
        lines.append("")
        if challenge_result.packets:
            lines.append("### Emitted Verification Packets")
            for pkt in challenge_result.packets:
                lines.append(f"- **`{pkt.packet_id[:12]}`** — `{pkt.subject_id}` vs `{pkt.comparator_id or 'none'}`")
                lines.append(f"  - **Trigger:** `{pkt.trigger_side}` ({pkt.trigger_type})")
                lines.append(f"  - **Notes:** {pkt.notes}")
            lines.append("")

    bootstrap_findings = [f for f in full_findings if f["finding_type"] == "bootstrap"]
    update_findings = [f for f in full_findings if f["finding_type"] == "update"]

    if bootstrap_findings:
        lines.append(f"## Bootstrap findings ({len(bootstrap_findings)})")
        lines.append("")
        lines.append("These suites have no `upstream:` block yet. Approval will baseline them.")
        lines.append("")
        for f in bootstrap_findings:
            lines.append(f"### `{f['skillId']}`")
            lines.append(f"- **Proposed baseline:** `{f['newVersion']}`")
            lines.append(f"- **Released:** `{f.get('releasedAt', 'unknown')}`")
            lines.append(f"- **Source:** {f.get('sourceUrl', '')}")
            lines.append("")

    if update_findings:
        lines.append(f"## Update findings ({len(update_findings)})")
        lines.append("")
        for f in update_findings:
            lines.append(f"### `{f['skillId']}`")
            lines.append(f"- **Previous version:** `{f['currentVersion']}`")
            lines.append(f"- **New version:** `{f['newVersion']}`")
            lines.append(f"- **Released:** `{f.get('releasedAt', 'unknown')}`")
            lines.append(f"- **Mode:** `{f.get('mode', 'version-only')}`")
            lines.append(f"- **Source:** {f.get('sourceUrl', '')}")

            adds = f.get("componentAdds", [])
            removes = f.get("componentRemoves", [])
            liveness = f.get("linkLiveness", [])
            name_drift = f.get("nameDrift", [])

            if adds:
                lines.append(f"- **Component adds:** {', '.join(f'`{s}`' for s in adds)}")
            if removes:
                lines.append(f"- **Component removes:** {', '.join(f'`{s}`' for s in removes)}")
            if liveness:
                lines.append(f"- **Broken links:** {len(liveness)}")
                for row in liveness:
                    lines.append(f"  - `{row['skillId']}` → `{row['url']}` ({row['status']})")
            if name_drift:
                lines.append(f"- **Name drift:** {len(name_drift)}")
                for row in name_drift:
                    lines.append(
                        f"  - `{row['skillId']}` registry:`{row['registrySlug']}` "
                        f"upstream:`{row['sanitizedName']}` — fix: `{row['fixCommand']}`"
                    )
            lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Core poll loop
# ---------------------------------------------------------------------------


def _status_of(exc: Exception) -> int | None:
    return getattr(exc.__cause__, "status", None)


def _poll_suite_impl(
    fm: dict,
    registry_map: dict[str, dict],
    verbose: bool,
    *,
    include_enumeration: bool = False,
) -> tuple[dict | None, ComponentTreeEnumeration | None]:
    """Poll a single suite and return ``(finding, enumeration)`` from one shared read."""
    skill_id = fm.get("id", "?")
    gh_url = (fm.get("links") or {}).get("github", "")

    resolved = resolve_suite_source(fm)
    if not resolved:
        print(
            f"  [warn] {skill_id} — cannot derive owner/repo from links.github={gh_url!r}; skipping.",
            file=sys.stderr,
        )
        return None, None

    owner, repo, source_url_for_identity = resolved
    # A stored version belongs to its declared source, never to a newly relinked
    # repository by coincidence. Reconcile the baseline through the canonical CLI.
    declared = (fm.get("upstream") or {}).get("repo")
    if declared is not None and str(declared).lower() != f"{owner}/{repo}".lower():
        raise UnknownEvidenceError(f"{skill_id}: links.github contradicts upstream.repo; source/version reconciliation required")
    from scripts.upstream_watcher.releaseidentity import validateReleaseSource
    from scripts.upstream_watcher.live import GhError

    try:
        validateReleaseSource({"skillId": skill_id, "sourceUrl": source_url_for_identity})
    except GhError as exc:
        raise UnknownEvidenceError(str(exc)) from exc

    if verbose:
        print(f"  Polling {owner}/{repo} for {skill_id} ...", file=sys.stderr)

    # Fail closed (M1). Only a definitive HTTP 404 means "no releases tagged" and is
    # skipped. Any other failure (403, 5xx, network, unparseable body) is unknown
    # evidence, so the run writes nothing and exits 3.
    release_url = f"https://api.github.com/repos/{owner}/{repo}/releases/latest"
    try:
        # C9 (H-B): a transient failure gets three attempts before it is unknown evidence.
        release_data = retry_transient(lambda: fetch_json(release_url, strict=True))
    except GitHubNotFound:
        print(
            f"  [skip] {skill_id} — {owner}/{repo} has no releases tagged (HTTP 404).",
            file=sys.stderr,
        )
        return None, None
    except GitHubFetchError as exc:
        # H2: a permanent refusal (451, 410, or a 403 without a rate-limit signal) skips this suite only.
        if is_permanent_unavailable(exc):
            raise SuiteUnavailable(
                f"releases/latest for {owner}/{repo} is unavailable (HTTP {exc.status}): {exc}"
            ) from exc
        raise UnknownEvidenceError(
            f"releases/latest for {owner}/{repo} could not be read: {exc}{unknown_read_detail(exc)}"
        ) from exc
    if not isinstance(release_data, dict) or not release_data.get("tag_name"):
        raise UnknownEvidenceError(f"releases/latest for {owner}/{repo} returned no tag")

    finding = compute_finding(fm, release_data)
    if finding is None:
        if verbose:
            print(f"  [ok] {skill_id} — up-to-date at {fm.get('upstream', {}).get('version', '?')}.", file=sys.stderr)
        return None, None

    # Auto-detect mode
    mode = detect_mode(fm, registry_map)
    finding["mode"] = mode

    new_version = finding["newVersion"]
    components = fm.get("suiteComponents") or []
    component_root = fm.get("upstreamComponentRoot") or "skills"

    # Only do component diff, liveness, and name-drift for update findings
    # in components mode.
    enumeration: ComponentTreeEnumeration | None = None
    if finding["finding_type"] == "update" and mode == "components":
        if include_enumeration:
            enumeration = enumerate_component_tree(
                owner, repo, new_version, component_root, components
            )
            adds, removes = list(enumeration.adds), list(enumeration.removes)
        else:
            adds, removes = fetch_component_diff(
                owner, repo, new_version, component_root, components
            )
        finding["componentAdds"] = adds
        finding["componentRemoves"] = removes

        liveness = check_component_liveness(components, registry_map)
        # L2: a transient network error is not a broken link. It stays out of the
        # hashed linkLiveness; the planner carries the previous state for it.
        finding["linkLiveness"] = [row for row in liveness if row["status"] != "network_error"]
        finding["linkLivenessUnknown"] = sorted(
            row["skillId"] for row in liveness if row["status"] == "network_error"
        )

        # Issue #1457: compare each tracked component's registry slug against
        # its sanitized upstream SKILL.md frontmatter `name` — catches
        # DIRNAME_MISMATCH drift at release time, before a periodic
        # install_parity.py sweep would surface it.
        finding["nameDrift"] = check_name_drift(components, registry_map)
    else:
        finding["componentAdds"] = []
        finding["componentRemoves"] = []
        finding["linkLiveness"] = []
        finding["linkLivenessUnknown"] = []
        finding["nameDrift"] = []

    return finding, enumeration


def _poll_suite(
    fm: dict,
    registry_map: dict[str, dict],
    verbose: bool,
) -> dict | None:
    """Poll a single suite and return a full finding dict or None."""
    finding, _ = _poll_suite_impl(fm, registry_map, verbose, include_enumeration=False)
    return finding


def _poll_suite_with_enumeration(
    fm: dict,
    registry_map: dict[str, dict],
    verbose: bool = False,
) -> tuple[dict | None, ComponentTreeEnumeration | None]:
    """Internal offline seam: poll a suite and return its single-read tree enumeration."""
    return _poll_suite_impl(fm, registry_map, verbose, include_enumeration=True)


def runChallengeWatchStep(args: argparse.Namespace, registry_map: dict[str, dict], verbose: bool) -> ChallengeWatchResult:
    """Run the bounded two-sided challenge watch with the CLI's budget, ledger and packet options."""
    if verbose:
        print("[watcher] Executing two-sided challenge watch seam ...", file=sys.stderr)
    c_budget = WatchBudget(
        max_requests=args.challenge_budget_requests,
        max_subjects=args.challenge_budget_subjects,
    )
    shared_store = None
    if args.challenge_ledger is None:
        from gaia_cli.steward.ledger import GitRefLedgerStore
        shared_store = GitRefLedgerStore(Path.cwd(), "origin")
    return run_challenge_watch(
        challenges=args.challenge_input,
        registry_map=registry_map,
        budget=c_budget,
        ledger_path=args.challenge_ledger,
        packets_dir=args.challenge_output,
        shared_store=shared_store,
        allow_shadow=args.challenge_shadow,
        verbose=verbose,
    )


# ---------------------------------------------------------------------------
# main()
# ---------------------------------------------------------------------------


def _write_report(report: dict, path: str | None) -> None:
    if not path:
        return
    Path(path).write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def resolveStaging(args: argparse.Namespace) -> staging.StagingConfig:
    """Validate the staging switch. ``--staging off`` (the default) is inert and ignores the other staging flags."""
    if args.staging == "off":
        return staging.StagingConfig()
    if args.staged_fanout:
        if args.child_mode != "fanout":
            raise ValueError("--staged-fanout requires --child-mode fanout.")
    elif args.child_mode != "batch":
        raise ValueError("--staging weekly requires --child-mode batch (or --staged-fanout with --child-mode fanout).")
    if not args.staging_journal:
        raise ValueError("--staging weekly requires --staging-journal: pending observations are durable state.")
    now = None
    if args.staging_as_of:
        now = staging.parseTime(args.staging_as_of)
        if now is None:
            raise ValueError(f"--staging-as-of {args.staging_as_of!r} is not an ISO-8601 instant.")
    return staging.StagingConfig(
        mode=args.staging,
        flushWeekday=staging.parseWeekday(args.staging_flush_day),
        now=now,
        journalPath=args.staging_journal,
        bootstrap=args.staging_bootstrap,
        initialized=args.staging_initialized,
    )


def main(argv: list[str] | None = None) -> int:
    """Return exit code. 0 on success; 1 on hard failure; 2 escalation target missing; 3 unknown evidence."""
    parser = argparse.ArgumentParser(
        description="Gaia upstream watcher — poll suite skill repos for new releases."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=True,
        help="Print findings as a markdown report; do NOT create issues (default).",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        default=False,
        help="Plan-only guarded: ordinary watcher envelope routes hold --apply fail-closed (exit 4, zero writes).",
    )
    parser.add_argument(
        "--scheduled-legacy-fanout",
        action="store_true",
        help="Internal: retain the deployed unstaged fanout writer on the scheduled workflow only.",
    )
    parser.add_argument(
        "--staged-fanout",
        action="store_true",
        help="Weekly-gated legacy fanout: daily journaled observation, writes only on flush or urgent. Requires "
        "--staging weekly --child-mode fanout; --apply only on the schedule event.",
    )
    parser.add_argument(
        "--skill",
        metavar="SKILL_ID",
        default=None,
        help="Scope to a single suite skill-id (e.g. mattpocock/skills).",
    )
    parser.add_argument(
        "--child-mode",
        choices=("batch", "fanout"),
        default="fanout",
        help="batch: repository-envelope planner (unstaged --apply held fail-closed at watcher entry point, exit 4). "
             "fanout (default): envelope planning outside the scheduled legacy writer.",
    )
    parser.add_argument(
        "--escalate",
        metavar="CANDIDATE_ID",
        default=None,
        help="Held fail-closed (exit 3) under repository-envelope until exact named-selector escalation is added.",
    )
    parser.add_argument(
        "--report",
        metavar="FILE",
        default=None,
        help="Write the JSON run report to FILE (also in dry-run).",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        default=False,
        help="Extra logging to stderr.",
    )
    # Challenge Watch (Yggdrasil IV P2)
    parser.add_argument(
        "--challenge-watch",
        action="store_true",
        default=False,
        help="Enable bounded two-sided challenge watch.",
    )
    parser.add_argument(
        "--challenge-input",
        metavar="PATH",
        default=None,
        help="Optional path to active challenges input JSON file.",
    )
    parser.add_argument(
        "--challenge-ledger",
        metavar="PATH",
        default=None,
        help="Optional path to durable challenge watch ledger file.",
    )
    parser.add_argument(
        "--challenge-output",
        metavar="DIR",
        default=None,
        help="Optional directory to write emitted verification packets.",
    )
    parser.add_argument(
        "--challenge-shadow",
        action="store_true",
        default=False,
        help="Admit unverified challenges in shadow mode without public authority.",
    )
    parser.add_argument(
        "--challenge-budget-requests",
        type=int,
        default=20,
        help="Maximum HTTP requests allocated for challenge watch (default: 20).",
    )
    parser.add_argument(
        "--challenge-budget-subjects",
        type=int,
        default=10,
        help="Maximum subjects evaluated in challenge watch (default: 10).",
    )
    parser.add_argument(
        "--challenge-only",
        action="store_true",
        default=False,
        help="Run only the challenge watch: no suite poll and no issue writes (the workflow's contents:write job).",
    )
    parser.add_argument(
        "--reset-records",
        metavar="SUITE",
        default=None,
        help="Rebuild SUITE's record state from the fresh poll (M4). Requires --apply --child-mode batch. Per-row status and child "
        "links stored only in the lost record comments are not recovered.",
    )
    parser.add_argument(
        "--staging",
        choices=staging.MODES,
        default="off",
        help="off (default): unstaged. weekly: hold writes to the weekly review window; urgent findings bypass it. "
        "Requires --child-mode batch.",
    )
    parser.add_argument(
        "--staging-journal",
        metavar="FILE",
        default=None,
        help="Required with --staging weekly: durable pending-observation journal (JSON). Written with --apply or "
        "--staging-bootstrap. Missing or corrupt stops the run before any GitHub write.",
    )
    parser.add_argument(
        "--staging-initialized",
        action="store_true",
        default=False,
        help="The durable initialized marker is set: a missing journal is a lost journal, not a first run.",
    )
    parser.add_argument(
        "--staging-bootstrap",
        action="store_true",
        default=False,
        help="Explicitly allow a first staged run when the journal does not exist yet (never for a corrupt one).",
    )
    parser.add_argument(
        "--staging-flush-day",
        metavar="DAY",
        default="monday",
        help="Weekday the weekly window flushes (UTC, default monday).",
    )
    parser.add_argument(
        "--staging-as-of",
        metavar="ISO",
        default=None,
        help="Treat this ISO-8601 instant as now (replays and tests).",
    )
    args = parser.parse_args(argv)
    try:
        stagingConfig = resolveStaging(args)
    except ValueError as exc:
        print(f"[watcher] {exc}", file=sys.stderr)
        return 1

    if stagingConfig.active and (
        args.escalate or args.challenge_only or args.challenge_watch
        or os.environ.get("GAIA_CHALLENGE_WATCH_ENABLED", "").lower() in {"1", "true", "yes"}
    ):
        # Staging guards the journal before every write, but escalation and the challenge watch are separate
        # write-capable paths that never load it. Combining them is rejected outright, before anything runs.
        print("[watcher] --staging cannot be combined with --escalate, --challenge-watch or --challenge-only "
              "(or GAIA_CHALLENGE_WATCH_ENABLED): those are separate write paths that do not validate the staging "
              "journal. Run them without --staging.", file=sys.stderr)
        return 1

    # --apply wins over --dry-run
    apply = args.apply
    verbose = args.verbose
    challenge_watch_enabled = args.challenge_watch or args.challenge_only or (
        os.environ.get("GAIA_CHALLENGE_WATCH_ENABLED", "").lower() in {"1", "true", "yes"}
    )

    if args.scheduled_legacy_fanout and (
        os.environ.get("GITHUB_EVENT_NAME") != "schedule" or not apply
        or args.child_mode != "fanout" or stagingConfig.active
        or args.skill is not None or args.escalate is not None or args.reset_records is not None
        or challenge_watch_enabled
    ):
        print("[watcher] scheduled legacy writer requires the schedule event and unscoped, "
              "unstaged fanout --apply; refusing before polling.", file=sys.stderr)
        return 1

    if args.staged_fanout:
        # The weekly-gated legacy fanout is the only staged route that can write. Every precondition is checked before
        # polling, so a misconfigured run makes no GitHub call at all and never reaches the writer.
        problem = None
        if not stagingConfig.active:
            problem = "requires --staging weekly (staging off is the unstaged deployed path)"
        elif args.scheduled_legacy_fanout:
            problem = "cannot be combined with --scheduled-legacy-fanout: one writer per observation"
        elif args.skill is not None or args.escalate is not None or args.reset_records is not None:
            problem = "runs unscoped: no --skill, --escalate or --reset-records"
        elif args.challenge_only or challenge_watch_enabled:
            problem = "cannot be combined with the challenge watch (a separate write path)"
        elif apply and os.environ.get("GITHUB_EVENT_NAME") != "schedule":
            problem = "writes only on the schedule event; a dispatched run is an observation (dry run)"
        elif apply and args.staging_as_of:
            problem = "--staging-as-of is for dry-run replays; a write uses the real clock"
        elif apply and stagingConfig.bootstrap:
            problem = "never bootstraps on a write: --staging-bootstrap is a no-write dispatch observation"
        if problem:
            print(f"[watcher] --staged-fanout {problem}; refusing before polling.", file=sys.stderr)
            return 1

    if args.challenge_only:
        if args.escalate or args.reset_records:
            print("[watcher] --challenge-only cannot be combined with --escalate or --reset-records.", file=sys.stderr)
            return 1
        try:
            registry_map = _build_registry_map()
        except Exception as exc:  # noqa: BLE001
            print(f"[error] Failed to build registry map: {exc}", file=sys.stderr)
            return 1
        result = runChallengeWatchStep(args, registry_map, verbose)
        print(
            f"[watcher] Challenge watch: {len(result.packets)} verification packet(s) written, "
            f"{result.active_count} active challenge(s) monitored."
        )
        return 0

    if args.reset_records and not apply:
        print("[watcher] --reset-records requires --apply: a reset rewrites the umbrella's record comments.",
              file=sys.stderr)
        return 1

    if stagingConfig.active and apply and os.environ.get("STEWARD_ISSUE_HYGIENE_V2", "") != "true":
        # Staged writes ride the hardened v2 jobs. The workflow checks the same variable, but a direct CLI apply must
        # not be able to skip it: refuse before the poll, so there is no write at all.
        print("[watcher] --staging weekly --apply requires STEWARD_ISSUE_HYGIENE_V2=true in the environment "
              "(founder rollout gate); refusing before any write.", file=sys.stderr)
        return 1

    if args.reset_records and stagingConfig.active:
        print("[watcher] --reset-records cannot be combined with --staging: a reset is an explicit manual repair.",
              file=sys.stderr)
        return 1

    if args.reset_records and args.child_mode != "batch":
        print("[watcher] --reset-records requires --child-mode batch; fanout cannot reset records.", file=sys.stderr)
        return 1

    if args.escalate:
        # A repository-only candidate selector cannot select a named sibling.
        # Do not route it into the legacy single-ID escalation writer.
        print(json.dumps({"candidate": args.escalate, "dryRun": not apply,
                          "outcome": "unknown", "writeReadiness": False,
                          "detail": "repository envelopes require an exact named candidate selector; legacy escalation cannot prove the target and is read-only"}))
        return 3

    batch_mode = args.child_mode == "batch"
    try:
        registry_map = _build_registry_map()
    except Exception as exc:  # noqa: BLE001
        print(f"[error] Failed to build registry map: {exc}", file=sys.stderr)
        if not batch_mode:
            return 1
        # Fail closed: registry unreadable => zero writes, unknown evidence, exit 3.
        report = new_report()
        report["dryRun"] = not apply
        report["unknownEvidence"].append({"source": "registry", "detail": str(exc)})
        _write_report(report, args.report)
        return 3

    full_findings: list[dict] = []
    unknown: list[dict] = []
    unavailable: list[dict] = []
    up_to_date = 0

    suite_iter = (
        (p, fm)
        for p, fm in iter_suite_skills()
        if (args.skill is None or fm.get("id") == args.skill)
    )

    # ── Routine Suite Watch ────────────────────────────────────────────────
    for _path, fm in suite_iter:
        skill_id = fm.get("id", "?")
        try:
            finding = _poll_suite(fm, registry_map, verbose)
        except SuiteUnavailable as exc:
            # H2 and C9 (H-B): skipped, listed, and never blocking. The suite has no finding, so it cannot change anything.
            if exc.reason == "tree-truncated":
                print(f"::notice::{skill_id} skipped: unavailable: tree-truncated ({exc})", file=sys.stderr)
            else:
                print(f"::notice::{skill_id} skipped: upstream is permanently unavailable ({exc})", file=sys.stderr)
            unavailable.append(
                {"suite": skill_id, "detail": str(exc), "status": _status_of(exc), "reason": exc.reason}
            )
            continue
        except UnknownEvidenceError as exc:
            print(f"  [unknown] {skill_id} — {exc}", file=sys.stderr)
            unknown.append({"source": "github-poll", "suite": skill_id, "detail": str(exc)})
            continue
        except Exception as exc:  # noqa: BLE001 — fail closed: an unexpected failure is unknown evidence, never "skipped"
            print(f"  [unknown] {skill_id} — unexpected error while polling: {exc}", file=sys.stderr)
            unknown.append({"source": "github-poll", "suite": skill_id, "detail": f"unexpected error: {exc}"})
            continue

        if finding is None:
            up_to_date += 1
        else:
            full_findings.append(finding)

    print(
        f"\n[watcher] Polled suites: {len(full_findings) + up_to_date + len(unknown)} total, "
        f"{len(full_findings)} finding(s), {up_to_date} up-to-date, {len(unknown)} unknown.",
        file=sys.stderr,
    )

    if unknown:
        # M1: one unreadable poll makes the whole run unknown. Nothing is written, not
        # even for suites that polled cleanly, so the next run starts from the same state.
        # The challenge watch is skipped too: it persists a shared ledger, which is a write.
        report = new_report()
        report["childMode"] = args.child_mode
        report["dryRun"] = not apply
        report["unknownEvidence"] = unknown
        report["unavailable"] = unavailable
        _write_report(report, args.report)
        print(
            f"[watcher] Unknown evidence on {len(unknown)} suite(s); zero issues written this run.",
            file=sys.stderr,
        )
        return 3

    # ── Optional Two-Sided Challenge Watch (Opt-In / Configured) ────────────
    challenge_result = runChallengeWatchStep(args, registry_map, verbose) if challenge_watch_enabled else None

    if not apply:
        # Dry-run: render markdown report to stdout
        print(_render_report(full_findings, challenge_result))
    elif challenge_result:
        print(
            f"[watcher] Challenge watch: {len(challenge_result.packets)} verification packet(s) written, "
            f"{challenge_result.active_count} active challenge(s) monitored."
        )

    if args.staged_fanout:
        # Weekly-gated legacy fanout: daily journaled observation, the deployed writer only for flushed or urgent
        # findings. A blocked journal stops here with exit 3 before any write; no envelope or second writer runs.
        from scripts.upstream_watcher.staged_fanout import runStagedFanout

        report, code = runStagedFanout(full_findings, stagingConfig, apply, unavailable, verbose)
        _write_report(report, args.report)
        print(json.dumps({"staging": {k: report.get("staging", {}).get(k) for k in
                                      ("flushDay", "flushedSuites", "heldSuites", "writerCalls")},
                          "issuesCreated": report["issuesCreated"], "issuesUpdated": report["issuesUpdated"],
                          "unknownEvidence": report["unknownEvidence"]}, ensure_ascii=False), file=sys.stderr)
        return code

    if args.scheduled_legacy_fanout:
        # Preserve main's unstaged fanout contract. Never fall back here from
        # an envelope plan or a failed read; the global poll guard has passed.
        from scripts.upstream_watcher.issuer import IdempotencyLookupError, UmbrellaWriteError, create_issues

        report = new_report()
        report.update(childMode="fanout", dryRun=False, unavailable=unavailable)
        try:
            summaries = create_issues(full_findings, apply=True, verbose=verbose)
        except IdempotencyLookupError as exc:
            report["unknownEvidence"].append({"source": "github-list", "detail": str(exc)})
            _write_report(report, args.report)
            print(f"[watcher] Unknown evidence, legacy fanout stopped: {exc}", file=sys.stderr)
            return 3
        except UmbrellaWriteError as exc:
            report["unknownEvidence"].append({"source": "github-write", "detail": str(exc)})
            _write_report(report, args.report)
            print(f"[watcher] Umbrella write failed, run stopped: {exc}", file=sys.stderr)
            return 3
        report["issuesCreated"] = sum(1 for row in summaries if row.get("umbrella") and not row.get("updated"))
        report["issuesUpdated"] = sum(1 for row in summaries if row.get("updated"))
        _write_report(report, args.report)
        print(f"[watcher] Issue creation complete. {len(summaries)} finding(s) processed.")
        return 0

    # All envelope routes (including manual fanout, batch, staging and reset)
    # stay plan-only. The existing scheduled legacy writer is not a fallback.
    from scripts.upstream_watcher.repository_batch import run_repository_batch
    report, code = run_repository_batch(
        full_findings, LiveGh(), apply=apply, authority=registry_map,
        mode=args.child_mode, staging=stagingConfig, reset_records=args.reset_records,
        plan_only=True,
    )
    report["unavailable"] = unavailable
    # Bootstrap observations share the same verified-repository envelope and
    # exact per-named approval scope. Never run the old per-suite bootstrap writer.
    _write_report(report, args.report)
    print(json.dumps({k: report[k] for k in ("issuesCreated", "issuesUpdated", "suppressedDuplicates",
                                             "retainedCandidates", "unknownEvidence")},
                     ensure_ascii=False), file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
