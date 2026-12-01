"""gaia dev lineage: declare (or withdraw) a repository lineage on a named record.

Founder ratification 2026-12-01 (HOLD-037, RFC #2567, lineage rule only): a
declared rename or successor whose public archive is still reachable counts as
ONE source with the archive (higher ``github-stars-own`` row kept), and the 49.9
TM suite-component cap applies across the lineage. The Trust Magnitude engine
reads ``repositoryLineage`` (``gaia_cli.trustMagnitude.lineageRepositories``);
this verb is its only writer.

The declaration is a founder judgment ("very rare", "very high stars in
history"), so it needs an approval reference and a reachability receipt dated
at declaration time. There is no star threshold and no network call.

Scope: a standalone named skill, or a suite capstone. A capstone declaration is
written to the capstone and to every direct component in one pass, because each
component's cap reads the lineage from its own record. A capstone's components
are the union of its ``suiteComponents``, its suite manifest's members and the
records whose ``suiteRef`` points at it; when those sources disagree the verb
refuses and lists the inconsistent records rather than omit any. A capstone
whose own ``suiteRef`` is its id is self-reference, not membership. Components
are refused as direct targets (declare on the capstone) and nested suites are
refused.

Pre-flight (CLAUDE.md CLI Pre-Flight Rule), all before any write:
  1. The target and every component exist; no record in scope is frozen.
  2. Repositories are owner/repo (or GitHub URLs) and continuing != predecessor.
  3. --approval-ref and --reachability-ref are non-empty; --reachable-at is a
     date, not in the future and at most RECEIPT_MAX_AGE_DAYS old.
  4. One lineage per record: a different continuing repo, or a duplicate
     predecessor, is refused.
  5. The resulting ``repositoryLineage`` and timeline event validate against
     namedSkill.schema.json.
Every written record gets a ``note`` timeline event carrying ``decisionRef``.
Trust stamps of affected skills are refreshed as a recomputation-only restamp
(the same event-driven path as ``gaia dev evidence``); no star level is written.
"""

from __future__ import annotations

import copy
import datetime
import json
import re
import sys
from pathlib import Path

RECEIPT_MAX_AGE_DAYS = 30
REPO_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9._-]+$")


def configureLineage(parser) -> None:
    parser.add_argument("skill_id", help="Standalone named skill or suite capstone ID (e.g. gsd-build/get-shit-done)")
    parser.add_argument("--repo", dest="lineageRepo", metavar="OWNER/REPO", help="Continuing (active) repository: owner/repo or GitHub URL")
    parser.add_argument("--predecessor", dest="predecessorRepo", metavar="OWNER/REPO", help="Renamed or archived predecessor repository: owner/repo or GitHub URL")
    parser.add_argument("--reachable-at", dest="reachableAt", metavar="YYYY-MM-DD", help="Date (YYYY-MM-DD) the predecessor was verified publicly reachable")
    parser.add_argument("--reachability-ref", dest="reachabilityRef", metavar="RECEIPT", help="Receipt for that check (URL, command receipt or report path)")
    parser.add_argument("--remove-predecessor", dest="removePredecessor", metavar="OWNER/REPO", help="Withdraw one declared predecessor (the lineage is removed when none remain)")
    parser.add_argument("--approval-ref", dest="approvalRef", metavar="RULING", required=True, help="Founder ruling that approves this change (recorded as decisionRef)")
    parser.add_argument("--dry-run", dest="dryRun", action="store_true", default=False, help="Print the intended changes without writing")
    parser.add_argument("--no-restamp", dest="no_restamp", action="store_true", default=False,
                        help="Do not refresh the derived trust stamps of affected skills (the trust_stamp_stale sensor will flag them)")
    parser.add_argument("--user", default=None, help="Contributor handle for the timeline events (defaults to whoami actor)")


def normalizeRepo(value):
    """Return ``owner/repo`` from ``owner/repo`` or a GitHub URL, else None."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    match = re.match(r"^(?:https?://)?(?:www\.)?github\.com/([^/\s]+)/([^/\s#?]+)", text, re.IGNORECASE)
    if match:
        text = f"{match.group(1)}/{match.group(2)}"
    text = text[:-4] if text.lower().endswith(".git") else text
    return text if REPO_PATTERN.match(text) else None


def manifestMembers(data: dict) -> set:
    """Every named id a suite manifest lists: standalones, nested suite capstones and their members."""
    members = set()
    for entry in list(data.get("standalones") or []) + list(data.get("suites") or []):
        if isinstance(entry, str):
            members.add(entry)
        elif isinstance(entry, dict):
            if isinstance(entry.get("fusion"), str):
                members.add(entry["fusion"])
            members.update(m for m in entry.get("members") or [] if isinstance(m, str))
    return members


def suiteManifests(registryPath) -> dict:
    """Map each manifest capstone to the ids its manifest lists (itself excluded)."""
    from gaia_cli.registry import registry_dir

    found = {}
    for manifest in sorted(Path(registry_dir(registryPath), "suites").rglob("*.json")):
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        capstone = data.get("capstone") or data.get("id")
        if isinstance(capstone, str):
            # Some manifests list their own capstone among standalones; that is not membership.
            found[capstone] = manifestMembers(data) - {capstone}
    return found


def suiteManifestCapstone(registryPath, skillId):
    """The capstone whose suite manifest lists ``skillId`` as a member, if any."""
    for capstone, members in suiteManifests(registryPath).items():
        if skillId != capstone and skillId in members:
            return capstone
    return None


def suiteTopology(registryPath, namedDir: Path, skillId: str, targetMeta: dict):
    """The three sources that name a capstone's components, and their union.

    Returns ``(declared, manifest, referencing, union, unreadable)``: the capstone's own
    ``suiteComponents``, the ids its suite manifest lists (``None`` when it
    has no manifest) and the records whose ``suiteRef`` points at it. The
    capstone itself is never its own component (a self ``suiteRef`` such as
    ``t3dotgg/tstack`` is self-reference, not membership). ``unreadable``
    lists named records whose frontmatter could not be parsed.
    """
    import yaml

    from gaia_cli.commands.dev.helpers import _parse_md

    declared = {c for c in targetMeta.get("suiteComponents") or [] if isinstance(c, str)} - {skillId}
    manifest = suiteManifests(registryPath).get(skillId)
    referencing, unreadable = set(), []
    for path in sorted(namedDir.rglob("*.md")):
        try:
            meta, _body = _parse_md(path)
        except (OSError, ValueError, yaml.YAMLError):
            unreadable.append(str(path))
            continue
        if isinstance(meta, dict) and meta.get("suiteRef") == skillId and meta.get("id") and meta.get("id") != skillId:
            referencing.add(meta["id"])
    union = declared | (manifest or set()) | referencing
    return declared, manifest, referencing, union, unreadable


def lineageCommand(args):
    from gaia_cli.commands.dev.evidence import _restampAfter, _restampSnapshot
    from gaia_cli.commands.dev.helpers import (
        _fail_dev_preflight,
        _find_named_file,
        _get_contributor,
        _parse_md,
        _run_dev_preflights,
        _write_md,
        namedFrozenIds,
    )
    from gaia_cli.registry import named_skills_dir
    from gaia_cli.timeline import get_utc_now_iso

    registryPath = args.registry
    skillId = args.skill_id.lstrip("/")
    approvalRef = (args.approvalRef or "").strip()
    removing = getattr(args, "removePredecessor", None) is not None
    lineageRepo = normalizeRepo(getattr(args, "lineageRepo", None))
    predecessorRepo = normalizeRepo(getattr(args, "predecessorRepo", None))
    removeRepo = normalizeRepo(getattr(args, "removePredecessor", None))
    reachableAt = (getattr(args, "reachableAt", None) or "").strip()
    reachabilityRef = (getattr(args, "reachabilityRef", None) or "").strip()
    today = datetime.date.today()

    namedDir = Path(named_skills_dir(registryPath))
    targetFile = _find_named_file(namedDir, skillId)
    if not targetFile:
        print(f"Error: Named skill '{skillId}' not found. Nothing was written.", file=sys.stderr)
        sys.exit(1)
    targetMeta, targetBody = _parse_md(targetFile)

    scope: list[tuple[str, Path, dict, str]] = [(skillId, targetFile, targetMeta, targetBody)]
    frozen = namedFrozenIds(registryPath)

    def checkMode():
        if removing:
            if getattr(args, "lineageRepo", None) or getattr(args, "predecessorRepo", None):
                _fail_dev_preflight("--remove-predecessor cannot be combined with --repo/--predecessor. Nothing was written.")
            if not removeRepo:
                _fail_dev_preflight(f"--remove-predecessor {args.removePredecessor!r} is not owner/repo or a GitHub repository URL. Nothing was written.")
            return
        if not lineageRepo:
            _fail_dev_preflight("--repo must be the continuing repository as owner/repo or a GitHub URL. Nothing was written.")
        if not predecessorRepo:
            _fail_dev_preflight("--predecessor must be the archived or renamed repository as owner/repo or a GitHub URL. Nothing was written.")
        if lineageRepo and predecessorRepo and lineageRepo.lower() == predecessorRepo.lower():
            _fail_dev_preflight("--repo and --predecessor name the same repository; a lineage needs two. Nothing was written.")
        if not reachabilityRef:
            _fail_dev_preflight(
                "--reachability-ref is required: record how the predecessor was verified publicly reachable. Nothing was written.",
                fix="e.g. --reachability-ref 'gh repo view gsd-build/get-shit-done 2026-11-29: public, archived'",
            )
        try:
            checked = datetime.date.fromisoformat(reachableAt)
        except ValueError:
            _fail_dev_preflight(f"--reachable-at {reachableAt!r} is not a YYYY-MM-DD date. Nothing was written.")
            return
        if checked > today:
            _fail_dev_preflight(f"--reachable-at {reachableAt} is in the future. Nothing was written.")
        if (today - checked).days > RECEIPT_MAX_AGE_DAYS:
            _fail_dev_preflight(
                f"--reachable-at {reachableAt} is more than {RECEIPT_MAX_AGE_DAYS} days old; reachability must be "
                "verified at declaration time. Nothing was written.",
                fix="Re-check that the predecessor archive is publicly reachable, then pass today's date and receipt.",
            )

    def checkApproval():
        if not approvalRef:
            _fail_dev_preflight(
                "--approval-ref is required: a lineage is a founder decision. Nothing was written.",
                fix="Cite the founder ruling, e.g. the campaign record section for HOLD-037.",
            )

    def checkScope():
        ownSuiteRef = targetMeta.get("suiteRef")
        capstone = (ownSuiteRef if ownSuiteRef and ownSuiteRef != skillId else None) \
            or suiteManifestCapstone(registryPath, skillId)
        if capstone:
            _fail_dev_preflight(
                f"'{skillId}' is a component of suite '{capstone}'. Nothing was written.",
                fix=f"Declare the lineage on the capstone: gaia dev lineage {capstone} ...; it is written to every component.",
            )
        declared, manifest, referencing, union, unreadable = suiteTopology(registryPath, namedDir, skillId, targetMeta)
        if unreadable:
            _fail_dev_preflight(
                f"Cannot read the frontmatter of {len(unreadable)} named record(s), so the suite topology of "
                f"'{skillId}' is unknown: {', '.join(unreadable)}. Nothing was written.",
            )
            return
        # Every source must name the same components, or a component the lineage
        # misses keeps predecessor evidence outside the shared cap. Refuse; never omit.
        inconsistent = []
        for componentId in sorted(union):
            missing = [label for label, members in (("suiteComponents", declared),
                                                    ("suiteRef", referencing),
                                                    ("suite manifest", manifest))
                       if members is not None and componentId not in members]
            if missing:
                inconsistent.append(f"{componentId} (missing from {', '.join(missing)})")
        if inconsistent:
            _fail_dev_preflight(
                f"Suite '{skillId}' has inconsistent topology: its suiteComponents, its components' suiteRef "
                f"and its suite manifest disagree on {len(inconsistent)} record(s): {'; '.join(inconsistent)}. "
                "A lineage must reach every component. Nothing was written.",
                fix=(f"Reconcile the topology first: `gaia dev update-named {skillId} --suite-components a,b,c` "
                     f"for the capstone list, `gaia dev update-named <component> --suite-ref {skillId}` for each "
                     f"component, and `gaia dev fuse <generic> --named-capstone {skillId} --suite-components a,b,c` "
                     "for the manifest; then re-run gaia dev lineage."),
            )
        for componentId in sorted(union):
            componentFile = _find_named_file(namedDir, componentId)
            if not componentFile:
                _fail_dev_preflight(f"Suite component '{componentId}' of '{skillId}' has no named record. Nothing was written.")
                continue
            meta, body = _parse_md(componentFile)
            if meta.get("suiteComponents"):
                _fail_dev_preflight(
                    f"Component '{componentId}' is itself a suite; a lineage across nested suites is not supported. Nothing was written."
                )
            if meta.get("suiteRef") and meta.get("suiteRef") != skillId:
                _fail_dev_preflight(
                    f"Component '{componentId}' has suiteRef '{meta.get('suiteRef')}', not '{skillId}'. Nothing was written."
                )
            scope.append((componentId, componentFile, meta, body))

    _run_dev_preflights([checkMode, checkApproval, checkScope])

    def checkFrozen():
        blocked = [sid for sid, _f, _m, _b in scope if sid in frozen]
        if blocked:
            _fail_dev_preflight(
                f"Frozen record(s) in scope: {', '.join(blocked)}. Frozen skills keep their historical bytes. Nothing was written.",
            )

    planned: list[tuple[str, Path, dict, str, dict]] = []

    def planChanges():
        for sid, path, meta, body in scope:
            current = meta.get("repositoryLineage")
            newMeta = copy.deepcopy(meta)
            if removing:
                if not isinstance(current, dict):
                    _fail_dev_preflight(f"'{sid}' declares no repository lineage. Nothing was written.")
                kept = [p for p in current.get("predecessors") or []
                        if not (isinstance(p, dict) and str(p.get("repo", "")).lower() == removeRepo.lower())]
                if len(kept) == len(current.get("predecessors") or []):
                    _fail_dev_preflight(f"'{sid}' does not declare predecessor '{removeRepo}'. Nothing was written.")
                if kept:
                    newMeta["repositoryLineage"] = {**current, "predecessors": kept}
                else:
                    newMeta.pop("repositoryLineage", None)
                details = (
                    f"Withdrew repository lineage predecessor {removeRepo}"
                    + ("" if kept else "; no lineage remains")
                    + ("" if sid == skillId else f" (declared on suite capstone {skillId})")
                    + "."
                )
            else:
                if isinstance(current, dict):
                    if str(current.get("repo", "")).lower() != lineageRepo.lower():
                        _fail_dev_preflight(
                            f"'{sid}' already declares a lineage continuing at '{current.get('repo')}'; one lineage per record. Nothing was written.",
                            fix="Withdraw it first with --remove-predecessor, or use the same --repo.",
                        )
                    known = {str(p.get("repo", "")).lower() for p in current.get("predecessors") or [] if isinstance(p, dict)}
                    if predecessorRepo.lower() in known:
                        _fail_dev_preflight(f"'{sid}' already declares predecessor '{predecessorRepo}'. No change; nothing was written.")
                    lineage = copy.deepcopy(current)
                else:
                    lineage = {"repo": lineageRepo, "predecessors": [], "approvalRef": approvalRef,
                               "declaredAt": today.isoformat()}
                lineage["predecessors"].append({"repo": predecessorRepo, "reachableAt": reachableAt,
                                                "reachabilityRef": reachabilityRef})
                newMeta["repositoryLineage"] = lineage
                details = (
                    f"Declared repository lineage: {predecessorRepo} (publicly reachable {reachableAt}) continues at "
                    f"{lineage['repo']}. github-stars-own rows across the lineage count as one source and the "
                    "suite-component cap spans it (META.md section 2.1c)"
                    + ("" if sid == skillId else f"; declared on suite capstone {skillId}")
                    + "."
                )
            event = {
                "timestamp": get_utc_now_iso(),
                "action": "note",
                "contributor": getattr(args, "user", None) or _get_contributor(),
                "details": details,
                "decisionRef": approvalRef,
            }
            newMeta.setdefault("timeline", [])
            newMeta["timeline"] = list(newMeta["timeline"]) + [event]
            newMeta["updatedAt"] = today.isoformat()
            planned.append((sid, path, newMeta, body, event))

    def checkSchema():
        import jsonschema
        from gaia_cli.commands.dev.sync_upstream import _resolve_named_skill_schema

        schema = _resolve_named_skill_schema(registryPath)
        lineageSchema = schema.get("properties", {}).get("repositoryLineage")
        eventSchema = schema.get("definitions", {}).get("timelineEvent")
        if not isinstance(lineageSchema, dict) or not isinstance(eventSchema, dict):
            _fail_dev_preflight(
                "namedSkill.schema.json in this registry has no repositoryLineage property. Nothing was written.",
                fix="Update the registry schema (schema/dec01-evidence-lineage) before declaring a lineage.",
            )
            return
        for sid, _path, newMeta, _body, event in planned:
            for label, sub, value in (("repositoryLineage", lineageSchema, newMeta.get("repositoryLineage")),
                                      ("timeline event", eventSchema, event)):
                if value is None:
                    continue
                errors = sorted(jsonschema.Draft7Validator(sub).iter_errors(value), key=str)
                if errors:
                    _fail_dev_preflight(f"{sid}: {label} would violate the schema: {errors[0].message}. Nothing was written.")

    _run_dev_preflights([checkFrozen, planChanges])
    _run_dev_preflights([checkSchema])

    if getattr(args, "dryRun", False):
        import yaml
        print("=== DRY RUN, no files written ===")
        for sid, path, newMeta, _body, event in planned:
            print(f"\n{sid} ({path})")
            print(yaml.dump({"repositoryLineage": newMeta.get("repositoryLineage")}, sort_keys=False, allow_unicode=True).rstrip())
            print(yaml.dump({"timeline+": [event]}, sort_keys=False, allow_unicode=True).rstrip())
        return 0

    restampBefore = _restampSnapshot(args)
    for _sid, path, newMeta, body, _event in planned:
        _write_md(path, newMeta, body)
    verb = "Withdrew" if removing else "Declared"
    print(f"{verb} repository lineage on {len(planned)} record(s): {', '.join(sid for sid, *_rest in planned)}")
    _restampAfter(args, restampBefore, "gaia dev lineage", skillId)
    return 0
