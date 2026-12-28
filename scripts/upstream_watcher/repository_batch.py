"""Repository-level orchestration around the existing per-named batch planner.

Virtual issue projections isolate each named finding's carry-forward/processed
history. They are never sent to GitHub. Only the complete repository envelope is
written; legacy issues are immutable migration holds, never projected as another
named finding. No policy record can enable execution of a legacy migration.
The only legacy issues that do not hold are the closed ones the founder settled
by number and body digest (``legacy_settlement``).
"""
from __future__ import annotations

import copy
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
import sys

from scripts.upstream_watcher import batch, envelope, legacy_settlement, prechecks, records
from scripts.upstream_watcher.approval import APPROVAL_RE, APPROVAL_RESET_MARKER, PayloadError, extract_payload
from scripts.upstream_watcher.live import GhError, canonical_umbrellas, read_live, umbrella_suite

ROOT = Path(__file__).resolve().parents[2]
PLAN_POLICY_PATH = Path(__file__).with_name("legacy_plan_policy.json")


def plan_policy():
    config = json.loads(PLAN_POLICY_PATH.read_text(encoding="utf-8"))
    import re
    if (not isinstance(config, dict) or config.get("planPolicyVersion") != 1 or config.get("planOnly") is not True
            or not isinstance(config.get("historicalAuthorityCommit"), str)
            or not re.fullmatch(r"[0-9a-f]{40}", config["historicalAuthorityCommit"])):
        raise PayloadError("legacy reference policy must be plan-only and commit-pinned")
    path = config.get("directionRecord")
    if not isinstance(path, str) or not (ROOT / path).resolve().is_relative_to(ROOT):
        raise PayloadError("legacy direction record is outside this checkout")
    return config


def historical_authority(identifier):
    """Bounded local immutable blob read, no issue/network access or mutation."""
    from gaia_cli.frontmatter import split_frontmatter, load_yaml_simple
    if not isinstance(identifier, str) or not envelope.IDENTIFIER.fullmatch(identifier):
        return {}
    commit = plan_policy()["historicalAuthorityCommit"]
    result = subprocess.run(["git", "show", f"{commit}:registry/named/{identifier}.md"],
                            capture_output=True, text=True, timeout=10, cwd=ROOT)
    if result.returncode:
        probe = subprocess.run(["git", "cat-file", "-e", f"{commit}^{{commit}}"],
                               capture_output=True, text=True, timeout=10, cwd=ROOT)
        if probe.returncode:
            raise PayloadError(f"pinned historical authority commit {commit} is unavailable in local checkout")
        return {}
    try:
        _, front, _ = split_frontmatter(result.stdout)
        meta = load_yaml_simple(front)
    except Exception:
        return {}
    return {identifier: meta}


def policy_record():
    config = plan_policy()
    policy = json.loads((ROOT / config["directionRecord"]).read_text(encoding="utf-8"))
    if (policy.get("shared_source_model") != "repo_envelope" or policy.get("legacy_transition") != "preserve_plan"
            or policy.get("decisions") != {"shared_source_model": "repo_envelope", "legacy_transition": "preserve_plan"}):
        raise PayloadError("repository-envelope policy record is missing or inconsistent")
    # Include the historical-authority pin in the plan reference, never change
    # the founder's verbatim record or turn it into an execution receipt.
    return {"direction": policy, "referencePolicy": config,
            "shared_source_model": policy["shared_source_model"], "legacy_transition": policy["legacy_transition"]}


def group_findings(findings, authority):
    groups = {}
    unique = {}
    for finding in findings:
        identifier = finding.get("skillId")
        repo = envelope.release_repository(finding.get("sourceUrl"), finding.get("newVersion"))
        if envelope.authority_repository(identifier, authority) != repo:
            raise PayloadError("incoming finding conflicts with registry release authority")
        key = (repo, identifier)
        if key in unique:
            if unique[key] != finding:
                raise PayloadError("conflicting duplicate incoming named finding")
            continue  # byte-equivalent logical finding; no data is lost
        unique[key] = copy.deepcopy(finding)
        groups.setdefault(repo, []).append(copy.deepcopy(finding))
    return {repo: sorted(rows, key=lambda row: row["skillId"]) for repo, rows in sorted(groups.items())}


def read_repository_live(gh):
    live = read_live(gh)
    # Legacy bootstrap history must not disappear at the recent-window boundary
    # or allow a parallel repository umbrella. Keep the existing strict port.
    bootstrap = gh.list_issues("closed", labels="upstream:bootstrap")
    known = {i["number"] for i in live["issues"]}
    live["issues"].extend(i for i in bootstrap if not i.get("pull_request") and i["number"] not in known)
    return live


def _safe_authority_repo(identifier, authority):
    """Return authority repository for *identifier*, or None if the skill has no release authority."""
    try:
        return envelope.authority_repository(identifier, authority)
    except PayloadError as exc:
        if "no release authority" in str(exc):
            return None
        raise


def isPlaceholder(issue):
    """True for an umbrella the watcher itself opened whose body is still exactly the creation placeholder.

    ``write_repository`` creates a large umbrella with ``batch.PLACEHOLDER_BODY``, attaches the
    record comments, then writes the real body. A run that dies in between leaves the placeholder.
    It holds no payload, no approval and no named scope. The next run completes an open one in
    place and leaves a closed one alone. Only the exact placeholder text on a release issue the
    watcher itself opened counts. Every other body without a payload is unknown evidence and still
    stops the run.
    """
    return (not issue.get("pull_request") and issue.get("body") == batch.PLACEHOLDER_BODY
            and "upstream:release" in batch.label_names(issue)
            and records.is_watcher_comment(issue))


def parseUnfinishedRecord(text):
    """``records.parse_chunk`` for one of the watcher's own comments on a half-created umbrella.

    Everywhere else the umbrella body names the records it needs, so a comment that does not open
    with a record header can be passed over as an ordinary one. Here no body names them. A comment
    that still carries a record marker but has lost its header is therefore damaged, not ordinary.
    Only record comments carry these markers.
    """
    parsed = records.parse_chunk(text)
    if parsed is None and any(marker in text for marker in ("gaia-upstream-record", "gaia-upstream-rows")):
        raise records.RecordError("a record comment has no readable header at its start (edited?)")
    return parsed


def refuseOnceFinished(issue, live, gh):
    """Raise when a placeholder body sits on an umbrella that was complete before.

    Then somebody replaced the body, and completing or skipping the issue would lose what was
    recorded on it. The proofs are things that only a complete umbrella can get: an intake issue
    under it, an approval marker, or a row that was escalated here (a carried row keeps
    ``carriedFrom``). Only labelled intake issues and the watcher's own comments are read, so an
    outside account cannot stop a run this way.

    A damaged record comment on an open placeholder also raises. A closed one is never written, so
    there the damage raises only while the text still names an escalated row. If the damage removed
    that word, the intake issue of the row is still a proof.
    """
    proof = [f"#{row['number']} is its intake issue" for row in live["issues"]
             if "upstream:child" in batch.label_names(row)
             and prechecks.umbrella_number_of(row.get("body")) == issue["number"]]
    for comment in records.trusted_comments(gh.list_comments(issue["number"])):
        text = comment.get("body") or ""
        if APPROVAL_RE.search(text) or f"<!-- {APPROVAL_RESET_MARKER} " in text:
            proof.append("it carries an approval marker")
        try:
            parsed = parseUnfinishedRecord(text)
        except records.RecordError as exc:
            if issue.get("state") != "closed":
                raise
            if "escalated" in text:
                raise records.RecordError(f"{exc}; it names an escalated row, so restore the comment from its "
                                          "edit history") from exc
            print(f"::notice::closed half-created umbrella #{issue['number']} skipped despite damage: {exc}",
                  file=sys.stderr)
            continue
        if parsed and any(row.get("status") == "escalated" and not row.get("carriedFrom") for row in parsed[4]):
            proof.append("it records an escalated row")
    if proof:
        raise PayloadError("the body was replaced by the creation placeholder after the umbrella was complete "
                           f"({proof[0]}); restore the body from its edit history")


@contextmanager
def namingIssue(number):
    """Put the issue number in front of a refusal, so a person knows which issue to look at."""
    try:
        yield
    except (PayloadError, records.RecordError) as exc:
        raise type(exc)(f"issue #{number}: {exc}") from exc


def inspect_history(repo, live, gh, authority, policy, historical_loader, includeSettled=False):
    """Validate every claimed OPEN target and closed repository history before writes.

    An unfinished create, open or closed, has nothing to validate. It appears in neither the holds
    nor the envelopes, so a caller that needs a stored payload for it finds none.

    A closed legacy issue that the founder settled for *repo* is validated like the others, but it is
    not a hold. *includeSettled* lists it all the same. Only the read-only plan tool asks for that, so
    that an approved plan can still be verified.
    """
    found = canonical_umbrellas(live["issues"], repo)
    if found.ambiguous:
        raise PayloadError("malformed claimed repository umbrella title")
    matching = {i["number"]: i for i in live["issues"] + live["closedUmbrellas"]
                if "upstream:release" in batch.label_names(i) and umbrella_suite(i.get("title", "")) == repo}
    for issue in live["issues"] + live["closedUmbrellas"]:
        labels = batch.label_names(issue)
        if "upstream:release" in labels:
            candidate = batch.parse_payload(issue.get("body"))
            identities = []
            if isinstance(candidate, dict):
                if envelope.is_envelope(candidate) and isinstance(candidate.get("findings"), list):
                    identities = [f.get("skillId") for f in candidate["findings"] if isinstance(f, dict)]
                else:
                    identities = [candidate.get("skillId")]
            # A historical named scope follows its own migration hold even when
            # the current release source is now a DIFFERENT repository. This
            # blocks a new parallel umbrella for the old named identity too.
            if any(isinstance(identifier, str) and identifier in authority
                   and _safe_authority_repo(identifier, authority) == repo for identifier in identities):
                matching[issue["number"]] = issue
            continue
        if "upstream:bootstrap" not in labels:
            continue
        from scripts.upstream_watcher.evidence import title_suite_and_version
        parsed_title = title_suite_and_version(issue.get("title", ""), "bootstrap")
        claimed = False
        if parsed_title:
            # A title can claim a target but cannot prove its payload. Unknown or
            # malformed claimed payloads below remain unknown, not benign holds.
            for identifier in authority:
                if identifier.lower() == parsed_title[0] and _safe_authority_repo(identifier, authority) == repo:
                    claimed = True
        payload = batch.parse_payload(issue.get("body"))
        if isinstance(payload, dict):
            try:
                claimed = claimed or envelope.release_repository(payload.get("sourceUrl"), payload.get("newVersion")) == repo
            except PayloadError:
                pass
        if claimed:
            matching[issue["number"]] = issue
    holds, envelopes, settled = [], {}, []
    approved = {} if includeSettled else legacy_settlement.approvedDigests(repo)
    for number, issue in sorted(matching.items()):
        with namingIssue(number):
            if isPlaceholder(issue):
                refuseOnceFinished(issue, live, gh)
                continue
            payload, _ = extract_payload(issue.get("body"))
            if envelope.is_envelope(payload):
                comments = gh.list_comments(number) if "candidateRecords" in payload else None
                envelopes[number] = envelope.read(issue.get("body"), authority,
                                                  title_text=issue.get("title"), comments=comments)
                continue
            try:
                plan = envelope.migration_plan(issue, payload, authority, {}, policy)
            except PayloadError:
                plan = envelope.migration_plan(issue, payload, authority,
                                               historical_loader(payload.get("skillId")), policy)
            if "candidateRecords" in payload:
                original_rows = records.read_rows(gh.list_comments(number), payload["candidateRecords"])
                plan = envelope.seal({**plan, "originalRecordRows": original_rows})
            if legacy_settlement.isSettled(issue, plan, approved):
                settled.append(number)
                continue
            holds.append(plan)
    if settled:
        print(f"::notice::{repo}: closed legacy issues settled by founder ruling, not holding: "
              + ", ".join(f"#{number}" for number in settled), file=sys.stderr)
    return found, holds, envelopes


def projection(live, repo, identifier, envelopes):
    """Only this named member enters the old planner's processed/carry-forward keys.

    A repo-level ``upstream:rejected`` label on a closed envelope is not a per-named
    disposition, so strip it from projected envelope issues before ``carry_forward``
    to prevent sibling childless rows from silently settling as rejected.
    """
    def project(issue):
        if umbrella_suite(issue.get("title", "")) != repo or "upstream:release" not in batch.label_names(issue):
            return copy.deepcopy(issue)
        payload = envelopes.get(issue["number"])
        if payload is None:  # legacy is retained by reference in the hold, not reassigned
            return None
        finding = next((f for f in payload["findings"] if f["skillId"] == identifier), None)
        if finding is None:
            return None
        labels = [
            label for label in issue.get("labels", [])
            if (label.get("name") if isinstance(label, dict) else label) != "upstream:rejected"
        ]
        return {**issue, "labels": labels, "title": batch.umbrella_title(repo, finding["newVersion"]),
                "body": batch.payload_block(finding)}
    return {**live, **{key: [p for issue in live[key] if (p := project(issue)) is not None]
                     for key in ("issues", "closedUmbrellas")}}


def resolve_component_removals(finding: dict, authority: dict) -> dict:
    """Resolve fresh slug removals against the exact selected named suite's suiteComponents.

    Never guesses contributor prefixes, never resolves across sibling or nested suites,
    and fails closed on missing, ambiguous, malformed, or out-of-scope removals.
    """
    raw_removes = finding.get("componentRemoves", [])
    if not isinstance(raw_removes, list):
        raise PayloadError("invalid componentRemoves")
    if not raw_removes:
        return finding

    identifier = finding.get("skillId")
    meta = authority.get(identifier)
    if not isinstance(meta, dict) or meta.get("id") != identifier:
        raise PayloadError("named identity is not in registry authority")

    raw_components = meta.get("suiteComponents")
    if raw_components is None:
        suite_components = []
    elif isinstance(raw_components, list):
        suite_components = raw_components
    else:
        raise PayloadError("malformed suiteComponents authority")

    exact_components: set[str] = set()
    by_slug: dict[str, list[str]] = {}
    for comp_id in suite_components:
        if not isinstance(comp_id, str) or not envelope.IDENTIFIER.fullmatch(comp_id):
            raise PayloadError("malformed suiteComponents authority")
        if comp_id in exact_components:
            continue
        exact_components.add(comp_id)
        slug = comp_id.rsplit("/", 1)[-1]
        by_slug.setdefault(slug, []).append(comp_id)

    resolved: list[str] = []
    seen_raw: set[str] = set()
    seen_resolved: set[str] = set()
    for entry in raw_removes:
        if not isinstance(entry, str) or not entry or any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in entry):
            raise PayloadError("duplicate or malformed componentRemoves")
        if entry in seen_raw:
            raise PayloadError("duplicate or malformed componentRemoves")
        seen_raw.add(entry)

        if "/" in entry:
            if not envelope.IDENTIFIER.fullmatch(entry) or entry not in exact_components:
                raise PayloadError("component removal is outside the selected named scope")
            target = entry
        else:
            matches = by_slug.get(entry, [])
            if len(matches) == 0:
                raise PayloadError("component removal is outside the selected named scope")
            if len(matches) > 1:
                raise PayloadError("ambiguous component removal in selected named scope")
            target = matches[0]

        target_meta = authority.get(target)
        if not isinstance(target_meta, dict) or target_meta.get("id") != target:
            raise PayloadError("component removal target is missing or malformed in registry authority")
        if "suiteComponents" in target_meta:
            target_components = target_meta["suiteComponents"]
            if not isinstance(target_components, list):
                raise PayloadError("malformed target suiteComponents authority")
            if target_components:
                raise PayloadError("a selected finding cannot mutate another named suite root")
        if target in seen_resolved:
            raise PayloadError("duplicate or malformed componentRemoves")
        seen_resolved.add(target)
        resolved.append(target)

    return {**finding, "componentRemoves": resolved}


def unfinishedComments(issue, gh):
    """The comments of an unfinished create, once every record chunk on it is proven to be ours.

    Completing the create deletes the chunks of any other generation. That is only safe for rows
    this envelope writer attached. A damaged chunk, or a chunk of the older single-suite writer
    (its rows name no suite), stops the run instead.
    """
    comments = gh.list_comments(issue["number"])
    for comment in records.trusted_comments(comments):
        parsed = parseUnfinishedRecord(comment.get("body") or "")
        if parsed is not None and not all(isinstance(row.get("namedSkillId"), str) for row in parsed[4]):
            raise PayloadError(f"unfinished umbrella #{issue['number']} carries records of another writer; "
                               "close it and the next run opens a new one")
    return comments


def plan_repository(repo, findings, gh, index, live, authority, policy, historical_loader=historical_authority):
    found, holds, stored = inspect_history(repo, live, gh, authority, policy, historical_loader)
    unfinished = found.canonical is not None and isPlaceholder(found.canonical)
    if unfinished and any(issue["number"] in stored for issue in found.duplicates):
        # Completing the lower number would strand the rows and approvals of the higher one.
        raise PayloadError(f"unfinished umbrella #{found.canonical['number']} has a complete open duplicate; "
                           "close the unfinished one and the next run continues with the complete one")
    members = {}
    if found.canonical is not None and found.canonical["number"] in stored:
        members = {f["skillId"]: copy.deepcopy(f) for f in stored[found.canonical["number"]]["findings"]}
    plans = []
    for finding in findings:
        finding = resolve_component_removals(finding, authority)
        identifier = finding["skillId"]
        view = projection(live, repo, identifier, stored)
        plan = batch.plan_suite(finding, view, index, probe=gh.child_state, gh=gh)
        if plan["action"] == "blocked-identity":
            raise PayloadError("named closed history is ambiguous")
        plans.append({"skillId": identifier, "sourceUrl": finding["sourceUrl"],
                      "newVersion": finding["newVersion"], "action": plan["action"],
                      "covering": plan["covering"], "carried": plan["carried"],
                      "newRows": plan["newRows"], "suppressed": plan["suppressed"],
                      "totalRows": plan["totalRows"]})
        if plan["action"] != "suppressed-processed":
            # Hydrate the old planner's logical rows before repository-level
            # layout. Its per-named record generation is never executed.
            full = {k: v for k, v in plan["payload"].items() if k != "candidateRecords"}
            if plan["records"] is not None:
                full["candidates"] = plan["records"]
            # New candidate evidence is pinned to the release at first sight,
            # never to unapproved mutable main. Carried facts keep their exact pin.
            from urllib.parse import quote
            for row in full["candidates"]:
                if row["id"] in plan["newRows"]:
                    row["evidenceUrl"] = row["evidenceUrl"].replace(
                        "/blob/main/", f"/blob/{quote(row['firstSeenVersion'], safe='')}/", 1)
            if finding.get("finding_type") == "bootstrap":
                full["findingType"] = "bootstrap"
            members[identifier] = envelope.seal(full)
    if (found.canonical is None or unfinished) and any(p["action"] != "suppressed-processed" for p in plans):
        # A new repository batch also carries unresolved siblings which had no
        # new release finding today. Never turn their rows into the incoming
        # member's identity, nor recreate a wholly processed closed batch.
        newest = {}
        for closed in sorted(live["closedUmbrellas"], key=lambda i: i["number"], reverse=True):
            for prior in stored.get(closed["number"], {}).get("findings", []):
                newest.setdefault(prior["skillId"], prior)
        for identifier, prior in newest.items():
            if identifier in members:
                continue
            view = projection(live, repo, identifier, stored)
            carried = batch.carry_forward(view, repo, batch.child_state_lookup(live, gh.child_state), gh)
            if carried:
                members[identifier] = envelope.seal({**prior, "candidates": carried})
    payload = envelope.build(repo, list(members.values()), authority) if members else None
    wire_payload, body, record_rows = envelope.layout(payload) if payload else (None, None, None)
    canonical = found.canonical
    record_plan = None
    had_records = canonical and "candidateRecords" in (batch.parse_payload(canonical.get("body")) or {})
    if payload is not None and unfinished:
        record_plan = records.plan_generation(unfinishedComments(canonical, gh), record_rows)
    elif record_rows is not None or had_records:
        comments = gh.list_comments(canonical["number"]) if canonical else []
        record_plan = records.plan_generation(comments, record_rows)
    record_pending = record_plan is not None and (record_plan.prewrites or record_plan.cleanup)
    if payload is None:
        action = "suppressed-processed"
    elif canonical is None:
        action = "create"
    elif (stored.get(canonical["number"]) == payload and canonical["title"] == envelope.title(payload)
          and not record_pending):
        action = "noop"
    else:
        action = "update"
    return {"repository": repo, "umbrella": canonical["number"] if canonical else None,
            "action": action, "payload": payload, "body": body, "wirePayload": wire_payload,
            "records": record_rows, "recordPlan": record_plan,
            "snapshot": batch.snapshot_of(canonical) if canonical else None, "completesCreate": unfinished,
            "findings": plans, "knownLegacyHolds": holds, "writeReadiness": not holds,
            "duplicates": [{"number": i["number"], "title": i.get("title", "")} for i in found.duplicates]}


def write_repository(plan, gh):
    """Only native envelopes, never legacy migrations. Guard each update mutation."""
    if not plan["writeReadiness"] or plan["knownLegacyHolds"]:
        raise GhError("legacy migration hold cannot be executed")
    if plan["action"] == "create":
        plan["umbrella"] = gh.create_issue(envelope.title(plan["payload"]),
            ["upstream:release", "needs-triage"], batch.PLACEHOLDER_BODY if plan["records"] is not None else plan["body"])
        if plan["records"] is not None:
            batch._switch_records(batch.ClosureGuard(gh, plan["umbrella"]), plan["umbrella"],
                                  envelope.title(plan["payload"]), plan["body"], plan["recordPlan"])
        return "created"
    number = plan["umbrella"]
    current = gh.get_issue(number)
    if not isPlaceholder(current):  # closed or not: a closed one must reach the UmbrellaClosed re-plan below
        existing, _ = extract_payload(current.get("body"))
        if not envelope.is_envelope(existing):
            raise GhError("legacy migration hold appeared before write")
    if current.get("state") != "open":
        raise batch.UmbrellaClosed(number)
    if batch.snapshot_of(current) != plan["snapshot"]:
        raise RepositoryRaced("repository target changed before write")
    guarded = batch.ClosureGuard(gh, number)
    # A repo label is never per-named authority. Reset it before any body change;
    # exact named approval comments bind immutable individual finding digests.
    if "upstream:approved" in batch.label_names(current):
        guarded.edit_labels(number, add=["upstream:needs-info"], remove=["upstream:approved"])
    batch._switch_records(guarded, number, envelope.title(plan["payload"]), plan["body"], plan["recordPlan"])
    return "updated"


class RepositoryRaced(RuntimeError):
    """A changed snapshot cannot be overwritten by a stale plan."""


def execute_repository(plan, findings, gh, index, authority, policy, historical_loader):
    for _ in range(2):
        # Complete revalidation at adoption/update, including newly introduced
        # legacy holds. A second race is read-only until the next normal poll.
        fresh = read_repository_live(gh)
        replanned = plan_repository(plan["repository"], findings, gh, index, fresh,
                                     authority, policy, historical_loader)
        if not replanned["writeReadiness"]:
            return replanned, "held"
        if replanned["action"] in {"noop", "suppressed-processed"}:
            return replanned, replanned["action"]
        if replanned["umbrella"] is not None:
            current = gh.get_issue(replanned["umbrella"])
            if current.get("state") != "open" or batch.snapshot_of(current) != replanned["snapshot"]:
                continue
        try:
            return replanned, write_repository(replanned, gh)
        except (batch.UmbrellaClosed, RepositoryRaced):
            continue
    return plan, "raced-skip"


def run_repository_batch(findings, gh, apply, authority, *, index_loader=prechecks.load_registry_index,
                         policy=None, historical_loader=historical_authority, mode="batch", staging=None,
                         reset_records=None, plan_only=False):
    """Complete read-only planning precedes the first mutation for ALL repositories.

    Fanout/staged execution is explicitly held, not silently sent through old
    single-ID writers or ambiguous repo-only journals. When ``plan_only=True``,
    ordinary dry-run reports ``writeReadiness=False`` and the plan-only
    ``executionHold`` while keeping ``exit 0`` and ``outcome="planned"`` for
    valid unheld repos (``outcome="held"`` for known legacy holds), and
    ``--apply`` is held fail-closed (exit 4) with zero GitHub writes; direct
    callers (``plan_only=False``) keep the native writer testable offline.
    """
    legacy_hold = bool(reset_records) or mode != "batch" or (staging is not None and staging.active)
    plan_hold = bool(plan_only)
    operational_hold = legacy_hold or plan_hold
    if legacy_hold:
        hold_reason = "fanout-records-reset-or-legacy-repository-journal-requires-scoped-upgrade"
    elif plan_hold:
        hold_reason = "watcher-plan-only-guard-blocks-envelope-apply"
    else:
        hold_reason = None
    report = batch.new_report()
    report.update(childMode=mode, dryRun=not apply, protocol="repository-envelope-v2",
                  repositories=[], knownLegacyHolds=[], writeReadiness=not operational_hold,
                  executionHold=hold_reason, actualIssuesCreated=0, actualIssuesUpdated=0,
                  observedFindings=copy.deepcopy(findings))
    if staging is not None and staging.active:
        from scripts.upstream_watcher.staging import Journal
        journal = Journal.load(staging.journalPath, staging.bootstrap, staging.initialized)
        report["staging"] = {"journal": {"status": journal.status, "detail": journal.detail},
                             "executionHold": "legacy repo-only journal cannot be assigned to a named finding",
                             "unassignedPendingState": True, "writeReadiness": False}
        if staging.journalPath and Path(staging.journalPath).is_file():
            import hashlib
            try:
                report["staging"]["journal"]["rawSha256"] = hashlib.sha256(Path(staging.journalPath).read_bytes()).hexdigest()
            except OSError as exc:
                report["unknownEvidence"].append({"source": "staging-journal", "detail": str(exc), "stopped": True})
                return report, 3
        report["staging"]["journal"]["pendingRepositories"] = sorted(journal.data.get("repos", {}))
        if journal.blocked:
            report["unknownEvidence"].append({"source": "staging-journal", "detail": journal.detail, "stopped": True})
            return report, 3
    updates = [f for f in findings if f.get("finding_type") in {"update", "bootstrap"}]
    try:
        policy = policy_record() if policy is None else policy
        groups = group_findings(updates, authority)
        index = index_loader()
        live = read_repository_live(gh)
        plans = [plan_repository(repo, rows, gh, index, live, authority, policy, historical_loader)
                 for repo, rows in groups.items()]
    except (PayloadError, GhError, prechecks.RegistryUnreadable, OSError, ValueError, TypeError, KeyError,
            subprocess.SubprocessError) as exc:
        report["unknownEvidence"].append({"source": "repository-plan", "detail": str(exc), "stopped": True})
        report["writeReadiness"] = False
        return report, 3
    for plan in plans:
        repo_held = not plan["writeReadiness"]
        outcome = "planned"
        if operational_hold:
            plan["writeReadiness"] = False
            plan["executionHold"] = hold_reason
        if repo_held or legacy_hold or (plan_hold and apply):
            outcome = "held"
        elif plan["action"] in {"noop", "suppressed-processed"}:
            outcome = plan["action"]
        elif apply:
            try:
                plan, outcome = execute_repository(plan, groups[plan["repository"]], gh, index,
                                                   authority, policy, historical_loader)
            except (PayloadError, GhError, OSError, ValueError, TypeError, KeyError) as exc:
                report["unknownEvidence"].append({"source": "repository-write", "repository": plan["repository"],
                                                  "detail": str(exc), "stopped": True})
                report["writeReadiness"] = False
                return report, 3
        report["writeReadiness"] = report["writeReadiness"] and plan["writeReadiness"]
        seen_holds = {hold["payloadSha256"] for hold in report["knownLegacyHolds"]}
        report["knownLegacyHolds"].extend(
            hold for hold in plan["knownLegacyHolds"] if hold["payloadSha256"] not in seen_holds)
        public = {k: v for k, v in plan.items() if k not in {"snapshot", "body", "recordPlan", "records"}}
        public["outcome"] = outcome
        report["repositories"].append(public)
        if plan["duplicates"]:
            report["duplicateOpenUmbrellas"].append({"suite": plan["repository"],
                "canonical": plan["umbrella"], "duplicates": plan["duplicates"]})
        # Logical planned counters vs actual physical mutator counters.
        if plan["action"] == "create" and outcome in {"planned", "held", "created"}:
            report["issuesCreated"] += 1
        if plan["action"] == "update" and outcome in {"planned", "held", "updated"}:
            report["issuesUpdated"] += 1
        if outcome == "created":
            report["actualIssuesCreated"] += 1
        if outcome == "updated":
            report["actualIssuesUpdated"] += 1
        logical_members = (plan["payload"] or {}).get("findings", [])
        report["retainedCandidates"] += sum(len(f.get("candidates", [])) for f in logical_members)
        report["suppressedDuplicates"] += sum(
            r.get("status") in prechecks.SUPPRESSED_STATUSES for f in logical_members for r in f.get("candidates", []))
        for finding in plan["findings"]:
            report["suites"].append({"suite": plan["repository"], "skillId": finding["skillId"],
                "umbrella": plan["umbrella"], "totalRows": finding["totalRows"],
                "newRows": len(finding["newRows"]), "carriedForward": len(finding["carried"]), "outcome": outcome,
                "sourceUrl": finding["sourceUrl"], "newVersion": finding["newVersion"]})
    if apply and operational_hold:
        return report, 4
    return report, 0
