"""`gaia dev support migrate|add|rm|list`: the writer for unranked support pieces.

Founder ruling 2026-12-01 (HOLD-047, option A): a support skill holds no rank
and must name at least one registered Named Skill it supports, otherwise it is
removed. Support pieces live only in ``registry/support/components.json``
(schema ``supportComponent.schema.json``), pinned to an exact upstream commit
with SKILL.md and licence hashes; ``gaia skills install <supported skill>``
installs them alongside it.

Every mutating verb runs all of its preflights before writing anything.
``migrate`` holds the canonical transaction lock and restores every file it
touched if any step inside the transaction fails. The optional ``--build`` runs
after the transaction commits: if it fails, the migration stands and the
recovery is ``gaia dev docs``.
"""

from __future__ import annotations

import datetime
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

from gaia_cli.commands.dev.helpers import (
    _add_build_flags,
    _confirm_destructive,
    _fail_dev_preflight,
    _get_contributor,
    _parse_md,
    _run_dev_preflights,
    _run_docs_build,
    namedFrozenIds,
)
from gaia_cli.registry import named_skills_dir, registry_dir, skill_trees_dir
from gaia_cli.install import fetchPinnedCommit, pinnedCacheName
from gaia_cli.support import (
    LICENSECANDIDATES,
    _fetch_pinned_source,
    _sha256,
    detectLicenseName,
    parsePinnedBlobUrl,
    pieceIdsTargeting,
    readSupportManifestRaw,
    support_manifest_path,
    writeSupportManifest,
)
from gaia_cli.timeline import append_skill_event, append_skill_tree_event
from gaia_cli.treeManager import load_tree, save_tree

PIECEIDPATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SHAPATTERN = re.compile(r"^[a-f0-9]{64}$")
MUTATINGSUPPORTCOMMANDS = frozenset({"migrate", "add", "rm"})


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------

def addSupportParser(devSub) -> None:
    support = devSub.add_parser(
        "support",
        help="Manage unranked support pieces (registry/support/components.json)",
        description=(
            "Support pieces hold no rank (no stars, TM, grade, Origin or badge) and must name "
            "at least one registered Named Skill they support; they install with that skill."
        ),
    )
    supportSub = support.add_subparsers(dest="support_command", metavar="{migrate,add,rm,list}")
    supportSub.required = True

    def addPinFlags(parser, pinRequired: bool) -> None:
        parser.add_argument(
            "--supports", required=True,
            help="Comma-separated Named Skill id(s) this piece supports (at least one)",
        )
        parser.add_argument(
            "--pin", required=pinRequired,
            help="Commit-pinned blob URL: https://github.com/<o>/<r>/blob/<40-hex>/<dir>/SKILL.md"
                 + ("" if pinRequired else " (default: the record's links.github when already commit-pinned)"),
        )
        parser.add_argument(
            "--license-path",
            help="Licence file at the repository root (default: first of " + ", ".join(LICENSECANDIDATES) + ")",
        )
        parser.add_argument("--license", help="Licence name (default: detected for MIT / Apache-2.0)")
        parser.add_argument("--upstream-author", help="Upstream author (default: repository owner)")
        parser.add_argument("--expect-skill-sha256", help="Refuse unless the pinned SKILL.md has this sha256")
        parser.add_argument("--expect-license-sha256", help="Refuse unless the pinned licence has this sha256")
        parser.add_argument("--reason", required=True, help="Rationale logged on each supported skill's timeline")
        parser.add_argument("--dry-run", action="store_true", help="Run every preflight and print the plan; write nothing")
        parser.add_argument("--yes", "-y", action="store_true", help="Skip the confirmation prompt")

    migrate = supportSub.add_parser(
        "migrate",
        help="Turn a ranked Named Skill into an unranked support piece (atomic)",
        description=(
            "Writes the manifest entry (with formerNamedId) and a migration record under "
            "registry/support/migrations/, removes the Named Skill through the `gaia dev rm` path "
            "(stripping suite references), and logs a note on each supported skill. If a user's "
            "skill-trees/<user>/skill-tree.json still unlocks the record, the entry is removed and a "
            "`demote` event is logged on that tree, inside the same transaction. Refuses before "
            "writing if the record, a target or any parent suite listing it is frozen, or if a user "
            "tree cannot be read. "
            "--build is not part of the transaction: the migration is committed first, and if the "
            "rebuild then fails the command exits non-zero and asks you to run `gaia dev docs`."
        ),
    )
    migrate.add_argument("named_id", help="Named Skill id (contributor/slug) to migrate")
    migrate.add_argument("--id", dest="piece_id", help="Support piece id (default: the record's slug)")
    migrate.add_argument("--name", help="Display name (default: the record's name)")
    addPinFlags(migrate, pinRequired=False)
    _add_build_flags(migrate, "migrating")

    add = supportSub.add_parser("add", help="Add a new support piece directly (no Named Skill record)")
    add.add_argument("piece_id", help="Support piece id (kebab-case)")
    add.add_argument("--name", required=True, help="Display name")
    addPinFlags(add, pinRequired=True)

    remove = supportSub.add_parser("rm", help="Remove a support piece from the manifest")
    remove.add_argument("piece_id", help="Support piece id")
    remove.add_argument("--reason", required=True, help="Rationale logged on each supported skill's timeline")
    remove.add_argument("--dry-run", action="store_true", help="Print the plan; write nothing")
    remove.add_argument("--yes", "-y", action="store_true", help="Skip the confirmation prompt")

    listing = supportSub.add_parser("list", help="List support pieces (read-only)")
    listing.add_argument("--target", help="Only pieces that support this Named Skill id")
    listing.add_argument("--json", action="store_true", help="Print the matching manifest entries as JSON")


def isMutatingSupport(args) -> bool:
    return getattr(args, "support_command", None) in MUTATINGSUPPORTCOMMANDS


# ---------------------------------------------------------------------------
# Shared preflight state
# ---------------------------------------------------------------------------

def loadNamedRecords(registryPath) -> dict[str, tuple[Path, dict]]:
    """Every Named Skill on disk (the canonical source, not the generated index)."""
    records = {}
    for path in Path(named_skills_dir(registryPath)).glob("**/*.md"):
        try:
            meta, _body = _parse_md(path)
        except (OSError, ValueError):
            continue
        if isinstance(meta, dict) and isinstance(meta.get("id"), str):
            records[meta["id"]] = (path, meta)
    return records


def frozenParentSuites(registryPath, namedId: str, named: dict) -> list[str]:
    """Frozen suites that list ``namedId`` and would be rewritten by its removal.

    Parents are named records whose ``suiteComponents`` list it and suite
    manifests (registry/suites/**/*.json) whose members list it. Frozen custody
    is resolved with the manifest edges too, which the plain named-record frozen
    set does not see, so a manifest-only frozen parent is still caught.
    """
    from gaia_cli.frozen import frozenIds, isSelfFrozen

    metas = {sid: meta for sid, (_path, meta) in named.items()}
    parents = {sid for sid, meta in metas.items() if namedId in (meta.get("suiteComponents") or [])}
    edges: dict[str, set[str]] = {}
    suitesDir = Path(registry_dir(registryPath)) / "suites"
    for path in sorted(suitesDir.glob("**/*.json")) if suitesDir.exists() else []:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(data, dict):
            continue
        owners = {path.relative_to(suitesDir).with_suffix("").as_posix()}
        owners |= {value for value in (data.get("id"), data.get("capstone")) if isinstance(value, str)}
        constituents = set()
        for key in ("standalones", "components"):
            constituents |= {item for item in data.get(key) or [] if isinstance(item, str)}
        for group in data.get("suites") or []:
            if not isinstance(group, dict):
                continue
            members = {item for item in group.get("members") or [] if isinstance(item, str)}
            constituents |= members
            fusion = group.get("fusion")
            if isinstance(fusion, str):
                edges.setdefault(fusion, set()).update(members)
                if namedId in members:
                    parents.add(fusion)
        for owner in owners:
            edges.setdefault(owner, set()).update(constituents)
        if namedId in constituents:
            parents |= owners
    frozen = frozenIds(metas.values(), extraComponents=edges)
    return sorted(parent for parent in parents
                  if parent != namedId and (parent in frozen or isSelfFrozen(metas.get(parent, {}))))


def unlockedInTrees(registryPath, namedId: str) -> list[tuple[str, Path]]:
    """Users whose ``skill-trees/<user>/skill-tree.json`` still unlocks ``namedId``.

    An unreadable tree refuses (preflight): migrate must not leave a tree that
    may still unlock the retired id, and must not guess at its contents.
    """
    treesDir = Path(skill_trees_dir(registryPath))
    found = []
    for treeFile in sorted(treesDir.glob("*/skill-tree.json")) if treesDir.exists() else []:
        try:
            treeData = json.loads(treeFile.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            _fail_dev_preflight(
                f"Cannot read skill-trees/{treeFile.parent.name}/skill-tree.json ({exc}); "
                "it may still unlock the record. Nothing was written.",
                fix="Repair that tree file, then retry.",
            )
        unlocked = treeData.get("unlockedSkills") if isinstance(treeData, dict) else None
        if any(isinstance(entry, dict) and entry.get("skillId") == namedId for entry in unlocked or []):
            found.append((treeFile.parent.name, treeFile))
    return found


def dropUnlockedEntry(registryPath, user: str, namedId: str, details: str) -> None:
    """Remove ``namedId`` from a user's unlockedSkills and log the ``demote`` event.

    The event goes through ``append_skill_tree_event``, the writer behind
    ``gaia dev timeline <id> --user <user> --action demote``.
    """
    treeData = load_tree(user, registryPath)
    before = treeData.get("unlockedSkills") or []
    treeData["unlockedSkills"] = [entry for entry in before
                                  if not (isinstance(entry, dict) and entry.get("skillId") == namedId)]
    removed = len(before) - len(treeData["unlockedSkills"])
    stats = treeData.get("stats")
    if isinstance(stats, dict) and isinstance(stats.get("totalUnlocked"), int):
        stats["totalUnlocked"] = max(0, stats["totalUnlocked"] - removed)
    save_tree(user, treeData, registryPath)
    append_skill_tree_event(user, namedId, "demote", details, registry_path=registryPath)


def parseSupportsFlag(raw: str) -> list[str]:
    targets = []
    for item in (raw or "").split(","):
        item = item.strip().lstrip("/")
        if item and item not in targets:
            targets.append(item)
    return targets


def checkSupportTargets(targets, named, frozen, manifest, selfId=None) -> None:
    if not targets:
        _fail_dev_preflight(
            "A support skill must name the skill it supports (--supports is empty).",
            fix="Name at least one registered Named Skill, or remove the record with `gaia dev rm`.",
        )
    formerIds = {item.get("formerNamedId") for item in manifest["components"]}
    for target in targets:
        if target == selfId:
            _fail_dev_preflight(f"'{target}' cannot support itself.")
        elif target in formerIds:
            _fail_dev_preflight(f"'{target}' is already a support piece; a support piece cannot be a supported skill.")
        elif target not in named:
            _fail_dev_preflight(
                f"Supported skill '{target}' is not a registered Named Skill.",
                fix="Check the id with `gaia dev list --named`; a support skill with no registered target is removed instead.",
            )
        elif target in frozen:
            _fail_dev_preflight(
                f"Supported skill '{target}' is frozen; attaching a support piece would write to its timeline.",
                fix="Frozen records keep their historical bytes. Choose a non-frozen supported skill.",
            )


def checkPieceId(pieceId, manifest) -> None:
    if not PIECEIDPATTERN.match(pieceId or ""):
        _fail_dev_preflight(f"Support piece id '{pieceId}' must be kebab-case ([a-z0-9-]).")
    elif any(item.get("id") == pieceId for item in manifest["components"]):
        _fail_dev_preflight(
            f"Support piece id '{pieceId}' already exists in registry/support/components.json.",
            fix="Choose another --id, or remove the existing piece with `gaia dev support rm`.",
        )


def checkExpectedHashes(args) -> None:
    for flag in ("expect_skill_sha256", "expect_license_sha256"):
        value = getattr(args, flag, None)
        if value and not SHAPATTERN.match(value):
            _fail_dev_preflight(f"--{flag.replace('_', '-')} must be 64 lowercase hex characters.")


def resolvePinnedSource(args, pin: dict, pieceId: str, cacheRoot: Path) -> dict:
    """Fetch the pinned commit once and return verified manifest source fields.

    Fetches into the installer's cache layout and then runs the installer's
    own verification (`_fetch_pinned_source`) on the finished record, so what is
    written is exactly what `gaia skills install` will accept.
    """
    owner, repoName = pin["distribution"].split("/", 1)
    cache = cacheRoot / owner / pinnedCacheName(repoName, pin["commit"])
    licenseChoices = [args.license_path] if args.license_path else list(LICENSECANDIDATES)
    if not fetchPinnedCommit(pin["repository"] + ".git", pin["commit"], str(cache)):
        _fail_dev_preflight(
            f"Could not fetch commit {pin['commit']} of {pin['repository']}.",
            fix="Check that the commit exists upstream and that the network is reachable.",
        )
    skillFile = cache / pin["path"] / "SKILL.md"
    if not skillFile.is_file():
        _fail_dev_preflight(f"{pin['path']}/SKILL.md does not exist at commit {pin['commit']}.")
    licensePath = next((name for name in licenseChoices if (cache / name).is_file()), None)
    if licensePath is None:
        _fail_dev_preflight(
            f"No licence file ({', '.join(licenseChoices)}) at the repository root at commit {pin['commit']}.",
            fix="A support piece must carry its upstream licence. Pass --license-path if it has another name.",
        )
    skillSha = _sha256(skillFile)
    licenseSha = _sha256(cache / licensePath)
    if args.expect_skill_sha256 and args.expect_skill_sha256 != skillSha:
        _fail_dev_preflight(f"SKILL.md sha256 is {skillSha}, not the expected {args.expect_skill_sha256}.")
    if args.expect_license_sha256 and args.expect_license_sha256 != licenseSha:
        _fail_dev_preflight(f"Licence sha256 is {licenseSha}, not the expected {args.expect_license_sha256}.")
    licenseName = args.license or detectLicenseName((cache / licensePath).read_text(encoding="utf-8", errors="replace"))
    if not licenseName:
        _fail_dev_preflight(
            f"Could not recognise the licence in {licensePath}.",
            fix="Pass --license with its name (for example --license \"Remotion License\").",
        )
    source = {
        "repository": pin["repository"],
        "commit": pin["commit"],
        "path": pin["path"],
        "pinnedBlobUrl": pin["pinnedBlobUrl"],
        "skillSha256": skillSha,
        "licensePath": licensePath,
        "licenseSha256": licenseSha,
    }
    probe = {"id": pieceId, "source": source}
    if _fetch_pinned_source(probe, cacheRoot) is None:
        _fail_dev_preflight(
            f"The pinned source for '{pieceId}' failed installer verification (symlink, path or hash).",
        )
    return {"source": source, "license": licenseName}


def runChecks(checks) -> None:
    _run_dev_preflights(checks)


def snapshotFiles(paths) -> dict[Path, bytes | None]:
    return {path: (path.read_bytes() if path.exists() else None) for path in paths}


def restoreFiles(snapshot: dict[Path, bytes | None]) -> None:
    for path, data in snapshot.items():
        try:
            if data is None:
                path.unlink(missing_ok=True)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
        except OSError as exc:
            print(f"Warning: could not restore {path}: {exc}", file=sys.stderr)


def gitHead(registryPath) -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=str(registryPath), capture_output=True, text=True, timeout=10
        )
    except (OSError, subprocess.SubprocessError):
        return None
    head = result.stdout.strip()
    return head if result.returncode == 0 and re.fullmatch(r"[a-f0-9]{40}", head) else None


def utcNow() -> str:
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def migrationRecordPath(registryPath, namedId: str) -> Path:
    contributor, slug = namedId.split("/", 1)
    return Path(registry_dir(registryPath)) / "support" / "migrations" / contributor / f"{slug}.json"


# ---------------------------------------------------------------------------
# Verbs
# ---------------------------------------------------------------------------

def supportMigrateCommand(args) -> int:
    registryPath = args.registry
    namedId = args.named_id.lstrip("/")
    targets = parseSupportsFlag(args.supports)
    pieceId = args.piece_id or namedId.split("/", 1)[-1]

    # The preview below is advisory. The same checks and the authoritative
    # user-tree scan run again under the canonical transaction lock, which then
    # spans the snapshot, every write and any rollback (lockedSupportMigrate).
    plan = migrationPreflight(args, registryPath, namedId, targets, pieceId)
    meta, trees, pin = plan["meta"], plan["trees"], plan["pin"]
    with tempfile.TemporaryDirectory(prefix="gaia-support-pin-") as tempRoot:
        resolved: dict = {}

        def fetchSource():
            resolved.update(resolvePinnedSource(args, pin, pieceId, Path(tempRoot)))
        runChecks([fetchSource])
    component = {
        "id": pieceId,
        "name": args.name or meta.get("name") or pieceId,
        "distribution": pin["distribution"],
        "source": resolved["source"],
        "upstreamAuthor": args.upstream_author or pin["distribution"].split("/", 1)[0],
        "license": resolved["license"],
        "supports": targets,
        "formerNamedId": namedId,
    }
    checkMigratedManifest(plan, component)

    lastRank = meta.get("level")
    print(f"Plan: migrate '{namedId}' (last rank {lastRank}, TM {meta.get('trustMagnitude')}, "
          f"grade {meta.get('overallTrustGrade')}) to unranked support piece '{pieceId}'")
    print(f"  supports: {', '.join(targets)}")
    print(f"  pinned:   {pin['pinnedBlobUrl']}")
    print(f"  SKILL.md sha256 {resolved['source']['skillSha256']}")
    print(f"  licence   {resolved['source']['licensePath']} ({resolved['license']}) sha256 {resolved['source']['licenseSha256']}")
    for user, _treeFile in trees:
        print(f"  unlocked: skill-trees/{user}/skill-tree.json (entry removed, `demote` event logged)")
    if args.dry_run:
        print("Dry run: nothing was written.")
        return 0
    _confirm_destructive(
        f"Migrate '{namedId}' to support piece '{pieceId}' and remove the Named Skill record? "
        "Its rank, TM and evidence retire with it.",
        args,
    )

    from gaia_cli.canonicalTransaction import TransactionError, canonicalTransactionLock
    # One canonical lock spans the authoritative re-check and tree scan, the snapshot, every
    # write and the rollback, so no cooperating writer (timeline, user-tree save, calibrate)
    # can unlock the record or land a write that a rollback would silently undo. The lock is
    # re-entrant per thread, so the nested timeline and tree writers pass straight through.
    # The docs build below runs after the lock is released.
    try:
        with canonicalTransactionLock(registryPath):
            lockedSupportMigrate(args, registryPath, namedId, targets, pieceId, pin, component)
    except TransactionError as exc:
        print(f"Error: the canonical registry lock is unavailable ({exc}). Nothing was changed.", file=sys.stderr)
        sys.exit(1)

    print(f"Wrote support piece '{pieceId}' to {support_manifest_path(registryPath)}")
    print(f"Wrote migration record {migrationRecordPath(registryPath, namedId)}")
    print(f"Successfully migrated '{namedId}' to support piece '{pieceId}'.")
    # The migration transaction ends above; the rebuild is not part of it.
    if not getattr(args, "no_build", True):
        print("Regenerating registry and documentation...")
        try:
            _run_docs_build(registryPath)
        except (Exception, SystemExit) as exc:
            print(
                f"Error: the migration is committed, but the docs build failed ({exc}). "
                "Run `gaia dev docs`.",
                file=sys.stderr,
            )
            return 1
    return 0


def migrationPreflight(args, registryPath, namedId: str, targets: list, pieceId: str) -> dict:
    """Load the registry state a migration depends on and run every pre-flight on it.

    Called twice: once for the preview and once under the canonical lock, where its
    result (including the user-tree scan) is authoritative. Refuses before any write.
    """
    named = loadNamedRecords(registryPath)
    frozen = namedFrozenIds(registryPath)
    state: dict = {"named": named, "frozen": frozen}

    def loadManifest():
        try:
            state["manifest"] = readSupportManifestRaw(registryPath)
        except ValueError as exc:
            _fail_dev_preflight(str(exc))

    runChecks([loadManifest])
    manifest = state["manifest"]
    recordPath, meta = named.get(namedId, (None, {}))
    state["recordPath"], state["meta"] = recordPath, meta

    def checkRecord():
        if recordPath is None:
            _fail_dev_preflight(
                f"Named skill '{namedId}' not found in registry/named/.",
                fix="Check the id with `gaia dev list --named`; use `gaia dev support add` for a new piece.",
            )
        frozenParents = frozenParentSuites(registryPath, namedId, named)
        if frozenParents:
            _fail_dev_preflight(
                f"'{namedId}' is listed by frozen parent suite(s) {', '.join(frozenParents)}; "
                "migrating it would rewrite them. Nothing was written.",
                fix="Never migrate or remove a component of a frozen suite.",
            )
        elif namedId in frozen:
            _fail_dev_preflight(f"Named skill '{namedId}' is frozen. Nothing was written.",
                                fix="Never migrate or remove frozen skills.")
        suiteManifest = Path(registry_dir(registryPath)) / "suites" / f"{namedId}.json"
        if meta.get("suiteComponents") or suiteManifest.exists():
            _fail_dev_preflight(
                f"'{namedId}' is a suite capstone; a capstone cannot become a support piece.",
            )
        if any(item.get("formerNamedId") == namedId for item in manifest["components"]):
            _fail_dev_preflight(f"'{namedId}' has already been migrated to a support piece.")
        sole, shared = pieceIdsTargeting(registryPath, namedId)
        if sole or shared:
            _fail_dev_preflight(
                f"Support piece(s) {', '.join(sole + shared)} support '{namedId}'; migrating it would orphan them.",
                fix="Repoint or remove those pieces first (`gaia dev support rm`).",
            )

    def checkPin():
        url = args.pin or (meta.get("links") or {}).get("github")
        try:
            state["pin"] = parsePinnedBlobUrl(url or "")
        except ValueError as exc:
            _fail_dev_preflight(
                str(exc),
                fix="Pass --pin with the commit-pinned blob URL of the upstream SKILL.md.",
            )

    def checkTrees():
        # Runs after checkRecord, so a frozen record or frozen parent suite has
        # already refused and no tree is ever touched for it.
        state["trees"] = unlockedInTrees(registryPath, namedId)

    runChecks([
        checkRecord,
        lambda: checkSupportTargets(targets, named, frozen, manifest, selfId=namedId),
        lambda: checkPieceId(pieceId, manifest),
        checkPin,
        lambda: checkExpectedHashes(args),
        lambda: (args.reason or "").strip() or _fail_dev_preflight("--reason must not be empty."),
        checkTrees,
    ])
    return state


def checkMigratedManifest(plan: dict, component: dict) -> dict:
    """Return the support manifest with ``component`` added, refusing if it would be invalid."""
    from gaia_cli.support import validate_support_manifest
    newManifest = {**plan["manifest"], "components": [*plan["manifest"]["components"], component]}
    remainingIds = set(plan["named"]) - {component["formerNamedId"]}

    def validateManifest():
        errors = validate_support_manifest(newManifest, named_ids=remainingIds)
        if errors:
            _fail_dev_preflight("support manifest would be invalid: " + "; ".join(errors))
    runChecks([validateManifest])
    return newManifest


def lockedSupportMigrate(args, registryPath, namedId: str, targets: list, pieceId: str,
                         pin: dict, component: dict) -> None:
    """Re-check, scan, snapshot and apply a migration; roll every touched file back on failure.

    Runs only under the caller's canonical transaction lock. The pre-flight and the
    user-tree scan are repeated here because the registry may have changed since the
    preview (a concurrent unlock, removal or pin change); this pass is authoritative.
    """
    plan = migrationPreflight(args, registryPath, namedId, targets, pieceId)
    if plan["pin"] != pin:
        _fail_dev_preflight(
            f"'{namedId}' changed its pinned source since the preview "
            f"({pin['pinnedBlobUrl']} -> {plan['pin']['pinnedBlobUrl']}). Nothing was written.",
            fix="Rerun the migration.",
        )
    newManifest = checkMigratedManifest(plan, component)
    named, meta, recordPath, trees = plan["named"], plan["meta"], plan["recordPath"], plan["trees"]
    remainingIds = set(named) - {namedId}
    lastRank = meta.get("level")

    namedDir = Path(named_skills_dir(registryPath))
    suitesDir = Path(registry_dir(registryPath)) / "suites"
    touched = {recordPath, support_manifest_path(registryPath), migrationRecordPath(registryPath, namedId)}
    touched |= {treeFile for _user, treeFile in trees}
    touched |= {named[target][0] for target in targets}
    touched |= {path for path in namedDir.glob("**/*.md") if namedId in path.read_text(encoding="utf-8")}
    if suitesDir.exists():
        touched |= {path for path in suitesDir.glob("**/*.json") if namedId in path.read_text(encoding="utf-8")}
    snapshot = snapshotFiles(touched)

    try:
        recordFile = migrationRecordPath(registryPath, namedId)
        recordFile.parent.mkdir(parents=True, exist_ok=True)
        recordFile.write_text(json.dumps({
            "schemaVersion": 1,
            "formerNamedId": namedId,
            "supportId": pieceId,
            "supports": targets,
            "retiredAt": utcNow(),
            "retiredAtCommit": gitHead(registryPath),
            "lastRank": lastRank,
            "lastTrustMagnitude": meta.get("trustMagnitude"),
            "lastOverallTrustGrade": meta.get("overallTrustGrade"),
            "reason": args.reason.strip(),
            "frontmatter": meta,
            "body": _parse_md(recordPath)[1],
        }, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
        writeSupportManifest(registryPath, newManifest, namedIds=remainingIds)
        for user, _treeFile in trees:
            dropUnlockedEntry(
                registryPath, user, namedId,
                f"Retired from the registry: migrated to unranked support piece '{pieceId}' "
                f"(last rank {lastRank}). {args.reason.strip()}",
            )
        from gaia_cli.commands.dev import build
        build._remove_named_skill(SimpleNamespace(
            registry=registryPath, skill_id=namedId, yes=True, no_build=True,
            reason=f"migrated to unranked support piece '{pieceId}'. {args.reason.strip()}",
        ))
        actor = _get_contributor()
        for target in targets:
            append_skill_event(
                target, "note", actor,
                f"Support piece '{pieceId}' attached (unranked; formerly named skill {namedId}, "
                f"last rank {lastRank}). {args.reason.strip()}",
                registry_path=registryPath,
            )
    except BaseException:
        restoreFiles(snapshot)
        print("Error: migration failed; every touched file was restored.", file=sys.stderr)
        raise


def supportAddCommand(args) -> int:
    registryPath = args.registry
    pieceId = args.piece_id
    targets = parseSupportsFlag(args.supports)
    named = loadNamedRecords(registryPath)
    frozen = namedFrozenIds(registryPath)
    state: dict = {}

    def loadManifest():
        try:
            state["manifest"] = readSupportManifestRaw(registryPath)
        except ValueError as exc:
            _fail_dev_preflight(str(exc))
    runChecks([loadManifest])
    manifest = state["manifest"]

    def checkPin():
        try:
            state["pin"] = parsePinnedBlobUrl(args.pin)
        except ValueError as exc:
            _fail_dev_preflight(str(exc))

    def checkNotNamed():
        clash = [namedId for namedId in named if namedId.split("/", 1)[-1] == pieceId and namedId in targets]
        if clash:
            _fail_dev_preflight(f"'{pieceId}' cannot support itself ({clash[0]}).")

    runChecks([
        lambda: checkSupportTargets(targets, named, frozen, manifest),
        lambda: checkPieceId(pieceId, manifest),
        checkPin,
        checkNotNamed,
        lambda: checkExpectedHashes(args),
        lambda: (args.reason or "").strip() or _fail_dev_preflight("--reason must not be empty."),
    ])
    pin = state["pin"]
    with tempfile.TemporaryDirectory(prefix="gaia-support-pin-") as tempRoot:
        def fetchSource():
            state["resolved"] = resolvePinnedSource(args, pin, pieceId, Path(tempRoot))
        runChecks([fetchSource])
    component = {
        "id": pieceId,
        "name": args.name,
        "distribution": pin["distribution"],
        "source": state["resolved"]["source"],
        "upstreamAuthor": args.upstream_author or pin["distribution"].split("/", 1)[0],
        "license": state["resolved"]["license"],
        "supports": targets,
    }
    newManifest = {**manifest, "components": [*manifest["components"], component]}
    print(f"Plan: add unranked support piece '{pieceId}' supporting {', '.join(targets)}")
    print(f"  pinned: {pin['pinnedBlobUrl']}")
    if args.dry_run:
        print("Dry run: nothing was written.")
        return 0
    _confirm_destructive(f"Add support piece '{pieceId}'?", args)
    touched = {support_manifest_path(registryPath)} | {named[target][0] for target in targets}
    snapshot = snapshotFiles(touched)
    try:
        writeSupportManifest(registryPath, newManifest, namedIds=set(named))
        actor = _get_contributor()
        for target in targets:
            append_skill_event(
                target, "note", actor,
                f"Support piece '{pieceId}' attached (unranked). {args.reason.strip()}",
                registry_path=registryPath,
            )
    except BaseException:
        restoreFiles(snapshot)
        print("Error: add failed; every touched file was restored.", file=sys.stderr)
        raise
    print(f"Added support piece '{pieceId}' to {support_manifest_path(registryPath)}")
    return 0


def supportRmCommand(args) -> int:
    registryPath = args.registry
    pieceId = args.piece_id
    named = loadNamedRecords(registryPath)
    frozen = namedFrozenIds(registryPath)
    state: dict = {}

    def loadPiece():
        try:
            manifest = readSupportManifestRaw(registryPath)
        except ValueError as exc:
            _fail_dev_preflight(str(exc))
        piece = next((item for item in manifest["components"] if item.get("id") == pieceId), None)
        if piece is None:
            _fail_dev_preflight(f"Support piece '{pieceId}' not found.", fix="List pieces with `gaia dev support list`.")
        state["manifest"], state["piece"] = manifest, piece

    runChecks([loadPiece, lambda: (args.reason or "").strip() or _fail_dev_preflight("--reason must not be empty.")])
    noteTargets = [target for target in state["piece"].get("supports", []) if target in named]
    frozenTargets = [target for target in noteTargets if target in frozen]
    runChecks([
        lambda: frozenTargets and _fail_dev_preflight(
            f"Supported skill(s) {', '.join(frozenTargets)} are frozen; detaching would write to their timeline."
        ),
    ])
    print(f"Plan: remove support piece '{pieceId}' (supports {', '.join(state['piece'].get('supports', []))})")
    if args.dry_run:
        print("Dry run: nothing was written.")
        return 0
    _confirm_destructive(f"Remove support piece '{pieceId}'?", args)
    manifest = state["manifest"]
    manifest["components"] = [item for item in manifest["components"] if item.get("id") != pieceId]
    snapshot = snapshotFiles({support_manifest_path(registryPath)} | {named[target][0] for target in noteTargets})
    try:
        writeSupportManifest(registryPath, manifest)
        actor = _get_contributor()
        for target in noteTargets:
            append_skill_event(
                target, "note", actor,
                f"Support piece '{pieceId}' detached. {args.reason.strip()}",
                registry_path=registryPath,
            )
    except BaseException:
        restoreFiles(snapshot)
        print("Error: removal failed; every touched file was restored.", file=sys.stderr)
        raise
    print(f"Removed support piece '{pieceId}'.")
    return 0


def supportListCommand(args) -> int:
    try:
        components = readSupportManifestRaw(args.registry)["components"]
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    target = (getattr(args, "target", None) or "").lstrip("/")
    if target:
        components = [item for item in components if target in (item.get("supports") or [])]
    if getattr(args, "json", False):
        print(json.dumps(components, indent=2, ensure_ascii=False))
        return 0
    if not components:
        print("No support pieces." if not target else f"No support pieces support '{target}'.")
        return 0
    print(f"{len(components)} support piece(s) (unranked; installed with the skills they support):")
    for item in components:
        source = item.get("source") or {}
        former = f"  formerly {item['formerNamedId']}" if item.get("formerNamedId") else ""
        print(f"  {item.get('id')}  supports {', '.join(item.get('supports') or [])}")
        print(f"    {item.get('distribution')}@{str(source.get('commit', ''))[:12]}  "
              f"{source.get('path')}  {item.get('license')}{former}")
    return 0


def supportCommand(args) -> int:
    handlers = {
        "migrate": supportMigrateCommand,
        "add": supportAddCommand,
        "rm": supportRmCommand,
        "list": supportListCommand,
    }
    return handlers[args.support_command](args)


# ---------------------------------------------------------------------------
# `gaia dev rm` integration
# ---------------------------------------------------------------------------

def preflightRemoveSupportTargets(args) -> None:
    """A support piece whose only supported skill is removed must go too (HOLD-047)."""
    skillId = args.skill_id.lstrip("/")
    try:
        sole, _shared = pieceIdsTargeting(args.registry, skillId)
    except ValueError as exc:
        _fail_dev_preflight(str(exc))
    if sole and not getattr(args, "with_support", False):
        _fail_dev_preflight(
            f"Support piece(s) {', '.join(sole)} support only '{skillId}'; a support piece must name "
            "a skill it supports, so removing it would orphan them.",
            fix="Pass --with-support to remove them too, or repoint them first.",
        )
