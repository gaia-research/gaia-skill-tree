import datetime
import json
import sys
from pathlib import Path
from types import SimpleNamespace

from gaia_cli.registry import named_skills_dir, registry_nodes_dir
from gaia_cli.timeline import append_skill_event, get_utc_now_iso
from gaia_cli.commands.dev.helpers import (
    _parse_md,
    _write_md,
    _find_named_file,
    _update_named_skill_ref,
    _get_contributor,
    _run_docs_build,
    _run_dev_preflights,
    namedFrozenIds,
    preflightRenameCommand,
    preflightNamedRenamePair,
    preflightNamedSkillMutable,
)
from gaia_cli.commands.dev.renamePlan import (
    arborMentions,
    buildNamedRenamePlan,
    embeddingsMentions,
    preflightManifestPaths,
    preflightSchemas,
    preflightSuiteOwnership,
    preflightTrust,
    preflightUnlockCollisions,
    userTreesLeftBehind,
)
from gaia_cli.commands.dev.renameSurfaces import (
    moveOwnedUnlocks,
    ownerTreePath,
    rewriteProseRefs,
    rewriteJsonSurfaces,
    reportStaleRefs,
)


def _rewrite_prose(body: str, old_id: str, new_id: str, path_label: str) -> str:
    """Rewrite prose references to the old id. Always runs — cheap and safe.

    Prose inside a registry markdown file routinely carries the id as a real
    reference — install commands, badge/explorer URLs, cross-links.
    Changelog/history sections are left untouched (they record what the
    skill was called at the time).
    """
    rewritten, count, changelog_hits = rewriteProseRefs(body, old_id, new_id)
    if count:
        print(f"Rewrote {count} prose reference(s) in {path_label}")
    if changelog_hits:
        print(
            f"Left {changelog_hits} changelog/history reference(s) in {path_label} "
            "untouched (historical record)"
        )
    return rewritten


def _update_shared_surfaces(args, old_id: str, new_id: str) -> None:
    """Update every non-node reference surface, then report what is left.

    Used by the generic-node path (#1456); the named path plans its suite
    manifests itself and calls the same two surfaces. Both the suite/tree
    rewrite and the stale-ref report always run — no opt-out flags, since
    both are cheap and safe.
    """
    for message in rewriteJsonSurfaces(args.registry, old_id, new_id):
        print(message)
    reportStaleRefs(args.registry, old_id, new_id)


def renameEventDetails(base: str, notes: str) -> str:
    """Timeline details for a rename, with the operator's rationale appended (#2592)."""
    return f"{base}. {notes}" if notes else base


def _rename_named_skill(args, old_id: str, new_id: str) -> None:
    """Rename a named skill (contributor/slug), or a suite with ``--with-suite``.

    The whole rename is planned first (`renamePlan.buildNamedRenamePlan`) and
    every preflight judges the planned state before anything is written:
    frozen records, target ids, suite ownership, the schema and Trust
    Magnitude. Then each record moves to its new id (rewriting ``contributor``
    when the contributor segment changes), every suiteComponents/suiteRef
    reference is repointed, suite manifests follow their capstone, a
    cross-namespace move takes its unlock to the new owner's tree, other user
    trees get their id fields repointed (never their past timeline), each
    renamed record logs a ``rename`` event carrying
    ``--notes``, and stamped records are restamped through
    ``gaia dev calibrate-trust-magnitude`` (the hash covers id and suiteRef).
    """
    registry_path = args.registry
    keepName = bool(getattr(args, "keep_name", False))
    withSuite = bool(getattr(args, "with_suite", False))
    notes = (getattr(args, "notes", None) or "").strip()

    from gaia_cli.canonicalTransaction import TransactionError, canonicalTransactionLock

    # One canonical lock spans planning, preflights, snapshot, apply and rollback, so no
    # cooperating writer (timeline, calibrate, user-tree save) can land between the snapshot and
    # a rollback and be silently undone by it; a concurrent writer waits for the rename instead.
    # The lock is re-entrant per thread, so the nested timeline and calibrate writers inside the
    # apply pass straight through. The docs build below runs after the lock is released.
    try:
        with canonicalTransactionLock(registry_path):
            renames = lockedNamedRename(args, old_id, new_id, keepName=keepName, withSuite=withSuite, notes=notes)
    except TransactionError as exc:
        print(f"Error: the canonical registry lock is unavailable ({exc}). Nothing was changed.", file=sys.stderr)
        sys.exit(1)

    for old, new in renames.items():
        reportStaleRefs(registry_path, old, new)

    printFollowUps(registry_path, renames)

    if not getattr(args, "no_build", True):
        print("Regenerating registry and documentation...")
        _run_docs_build(args.registry)
    print(f"Successfully renamed '{old_id}' to '{new_id}'"
          + (f" with {len(renames) - 1} suite component(s)." if len(renames) > 1 else "."))


def lockedNamedRename(args, old_id: str, new_id: str, *, keepName: bool, withSuite: bool, notes: str) -> dict:
    """Plan, preflight, snapshot and apply a named rename; roll it all back on any failure.

    Runs only under the caller's canonical transaction lock. Rollback contract:
    every registry record, suite manifest, user tree and directory the rename
    can touch returns to its pre-rename bytes. The one exclusion is the
    operational lock state under ``.gaia/canonical-transactions/`` (the shared
    ``.lock`` file the writers create on first use): it is not registry data,
    other writers rely on it, and a rollback never removes it.
    """
    registry_path = args.registry
    holder = {}

    def buildPlan():
        holder["plan"] = buildNamedRenamePlan(
            registry_path, old_id, new_id, withSuite=withSuite, keepName=keepName,
        )

    _run_dev_preflights([buildPlan])
    plan = holder["plan"]
    renames = plan.renames

    frozen = namedFrozenIds(registry_path)
    _run_dev_preflights([
        *[lambda skill_id=skill_id: preflightNamedSkillMutable(registry_path, skill_id, knownFrozen=frozen)
          for skill_id in sorted(set(plan.records) | set(renames))],
        *[lambda old=old, new=new: preflightNamedRenamePair(registry_path, old, new)
          for old, new in renames.items()],
        lambda: preflightManifestPaths(plan),
        lambda: preflightSuiteOwnership(plan),
        lambda: preflightSchemas(registry_path, plan),
        lambda: preflightTrust(registry_path, plan, keepName=keepName),
        lambda: preflightUnlockCollisions(registry_path, renames),
    ])

    if len(renames) > 1:
        print(f"Suite rename: {len(renames)} record(s) move to '{new_id.split('/', 1)[0]}':")
        for old, new in renames.items():
            print(f"  {old} -> {new}")

    storedTrust = {
        renames.get(sid, sid): (record.before.get("trustMagnitude"), record.before.get("overallTrustGrade"))
        for sid, record in plan.records.items()
    }

    snapshot = takeSnapshot(registry_path, plan)
    try:
        applyNamedRename(args, plan, notes, storedTrust)
    except BaseException as exc:  # noqa: BLE001 - every failure, SystemExit included, rolls back
        unrestored = restoreSnapshot(snapshot)
        reason = exc.code if isinstance(exc, SystemExit) else exc
        if unrestored:
            print(
                f"Error: the rename failed ({reason}) and the rollback is INCOMPLETE for: {', '.join(unrestored)}. "
                f"These files are tracked in git; restore them with: git checkout -- {' '.join(unrestored)}",
                file=sys.stderr,
            )
        else:
            print(f"Error: the rename failed ({reason}); every touched file was restored. Nothing was changed.",
                  file=sys.stderr)
        if isinstance(exc, KeyboardInterrupt):
            raise
        sys.exit(1)

    # Only after the whole rename committed: drop contributor directories it emptied.
    for emptied in sorted(snapshot.sourceDirs):
        if emptied.is_dir() and not any(emptied.iterdir()):
            emptied.rmdir()
    return renames


def applyNamedRename(args, plan, notes: str, storedTrust: dict) -> None:
    """Every write of a named rename, in order. Any exception rolls all of it back."""
    registry_path = args.registry
    renames = plan.renames

    # Records: renamed ones move; the rest only get their references repointed.
    for sid, record in plan.records.items():
        body = record.body
        for old, new in renames.items():
            body = _rewrite_prose(body, old, new, str(record.newPath))
        record.newPath.parent.mkdir(parents=True, exist_ok=True)
        _write_md(record.newPath, record.after, body)
        if record.newPath != record.path:
            record.path.unlink()
            print(f"Renamed {record.path} to {record.newPath}")
        else:
            print(f"Updated suite references in {record.path}")

    # Suite manifests follow their capstone: new contributor and canonical path.
    for manifest in plan.manifests:
        manifest.newPath.parent.mkdir(parents=True, exist_ok=True)
        manifest.newPath.write_text(
            json.dumps(manifest.after, indent=2, ensure_ascii=False) + "\n", encoding="utf-8",
        )
        if manifest.newPath != manifest.path:
            manifest.path.unlink()
            print(f"Moved suite manifest {manifest.path} to {manifest.newPath}")
        else:
            print(f"Updated references in {manifest.path}")

    # A cross-namespace move takes its unlock to the new owner's tree (review N5), then every
    # other tree has its id fields repointed (suite manifests are already current: a no-op).
    for message in moveOwnedUnlocks(registry_path, renames, datetime.date.today().isoformat(), get_utc_now_iso()):
        print(message)
    for old, new in renames.items():
        for message in rewriteJsonSurfaces(registry_path, old, new):
            print(message)

    actor = _get_contributor()
    for old, new in renames.items():
        append_skill_event(
            new,
            "rename",
            actor,
            renameEventDetails(f"Renamed named skill from {old} to {new}", notes),
            registry_path=registry_path,
        )

    restampAfterRename(args, plan, storedTrust)


class RenameSnapshot:
    """Pre-write bytes of every file a named rename can touch (None = did not exist)."""

    def __init__(self):
        self.files: dict[Path, bytes | None] = {}
        self.createdDirs: list[Path] = []
        self.sourceDirs: set[Path] = set()


def takeSnapshot(registry_path, plan) -> RenameSnapshot:
    """Record every path the rename may write, move, or create, before the first write.

    Records and manifests (old and new paths), and every user tree (the
    tree rewrite scans them all). The timeline append and the stamp refresh
    write only into the renamed records, which are already covered.
    """
    snapshot = RenameSnapshot()
    paths = set()
    for record in plan.records.values():
        paths.update((record.path, record.newPath))
        if record.newPath != record.path:
            snapshot.sourceDirs.add(record.path.parent)
    for manifest in plan.manifests:
        paths.update((manifest.path, manifest.newPath))
        if manifest.newPath != manifest.path:
            snapshot.sourceDirs.add(manifest.path.parent)
    trees = Path(registry_path) / "skill-trees"
    if trees.exists():
        paths.update(trees.glob("*/skill-tree.json"))
    # A cross-namespace move may create the new owner's tree (review N5).
    for old, new in plan.renames.items():
        if old.split("/", 1)[0] != new.split("/", 1)[0]:
            paths.add(ownerTreePath(registry_path, new.split("/", 1)[0]))
    for path in sorted(paths):
        snapshot.files[path] = path.read_bytes() if path.is_file() else None
        # Directories the rename would create, outermost first, so a rollback can remove them.
        missing = []
        parent = path.parent
        while not parent.exists():
            missing.append(parent)
            parent = parent.parent
        for directory in reversed(missing):
            if directory not in snapshot.createdDirs:
                snapshot.createdDirs.append(directory)
    return snapshot


def restoreSnapshot(snapshot: RenameSnapshot) -> list[str]:
    """Put every snapshotted file back; return the paths that could not be restored."""
    unrestored = []
    for path, original in snapshot.files.items():
        try:
            if original is None:
                if path.exists():
                    path.unlink()
            elif not path.is_file() or path.read_bytes() != original:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(original)
                if path.read_bytes() != original:
                    unrestored.append(str(path))
        except OSError:
            unrestored.append(str(path))
    for directory in reversed(snapshot.createdDirs):
        try:
            if directory.is_dir() and not any(directory.iterdir()):
                directory.rmdir()
        except OSError:
            pass
    return unrestored


def restampAfterRename(args, plan, storedTrust) -> None:
    """Refresh the Trust Magnitude stamps the rename invalidated.

    The stamp hash covers the id and suiteRef, so every stamped record whose
    id or suiteRef moved goes stale. Refresh it through the one stamp writer,
    `gaia dev calibrate-trust-magnitude --skill <id>` (not --recomputation-only):
    preflightTrust already proved the computed TM and grade do not move and the
    old stamps were current, so only the input hash changes. Verified below.
    """
    if not plan.restampTargets:
        return
    from gaia_cli.commands.dev.calibrate import calibrate_trust_magnitude_command

    print(f"Refreshing Trust Magnitude stamps for {len(plan.restampTargets)} renamed record(s)...")
    calibrate_trust_magnitude_command(SimpleNamespace(
        registry=args.registry, skill=list(plan.restampTargets), all=False, dry_run=False,
        yes=True, no_build=True, refresh_apex=False, recomputation_only=False,
    ))
    from gaia_cli.trustMagnitude import computeTrustMagnitudeInputHash

    namedDir = Path(named_skills_dir(args.registry))
    problems = []
    for skill_id in plan.restampTargets:
        path = _find_named_file(namedDir, skill_id)
        meta = _parse_md(path)[0] if path else {}
        now = (meta.get("trustMagnitude"), meta.get("overallTrustGrade"))
        if now != storedTrust.get(skill_id):
            problems.append(f"{skill_id}: stored TM/grade {storedTrust.get(skill_id)} -> {now}")
        elif meta.get("trustMagnitudeInputHash") != computeTrustMagnitudeInputHash(meta):
            problems.append(f"{skill_id}: stamp hash still stale")
    if problems:
        raise RuntimeError("the stamp refresh did not leave a TM-preserving fresh stamp: " + "; ".join(problems))


def printFollowUps(registry_path, renames: dict) -> None:
    """Name the operator's next steps for surfaces this verb does not rewrite."""
    embedded = embeddingsMentions(registry_path, renames)
    if embedded:
        print(
            f"\nEmbeddings: registry/embeddings.json still lists {len(embedded)} renamed id(s) "
            f"({', '.join(embedded)}). Run `gaia dev embed` to regenerate it, then "
            "`gaia dev embed --check` to confirm it is fresh."
        )
    pinned, expanded = arborMentions(registry_path, renames)
    if pinned:
        print(
            f"\nArbor: {', '.join(pinned)} {'is an' if len(pinned) == 1 else 'are'} Arbor-pinned "
            "subject(s). Arbor binds declarations and pins to the exact old id and never rewrites them "
            "(registry/arbor/README.md), so after `gaia dev docs` (or `gaia dev arbor replay`) the old "
            "subject's runtime reports canonical 'missing' and its guidance stops applying. Run "
            "`gaia dev docs`, then `gaia dev arbor check`. Carrying Arbor guidance to the new id is an "
            "Arbor governance step, not part of this rename."
        )
    if expanded:
        print(
            f"\nArbor retrieval: registry/arbor/retrieval/expansions.json keys {', '.join(expanded)} "
            "under the old id (its fingerprint covers the id), so the renamed skill(s) index without "
            "expansion phrases until a reviewed expansion refresh (registry/arbor/retrieval/README.md)."
        )
    for owner, moved in userTreesLeftBehind(registry_path, renames):
        print(
            f"\nUser tree: skill-trees/{owner}/skill-tree.json belongs to user '{owner}' and now lists "
            f"{', '.join(moved)}. Its ids were updated in place; the rename does not move a user's tree "
            f"to another handle (profile pages read skill-trees/<handle>/)."
        )


def meta_rename_command(args):
    _run_dev_preflights([
        lambda: preflightRenameCommand(args),
    ])
    registry_path = args.registry
    old_id = args.old_id.lstrip("/")
    new_id = args.new_id.lstrip("/")

    # Named-skill rename (contributor/slug) has a separate .md-based path.
    if "/" in old_id:
        _rename_named_skill(args, old_id, new_id)
        return

    namedOnly = [flag for flag, attr in (("--with-suite", "with_suite"), ("--keep-name", "keep_name"))
                 if getattr(args, attr, False)]
    if namedOnly:
        print(f"Error: {', '.join(namedOnly)} applies to named skills (contributor/slug) only; "
              f"'{old_id}' is a generic skill.", file=sys.stderr)
        sys.exit(1)

    nodes_dir = Path(registry_nodes_dir(registry_path))
    old_file = None
    skill_data = None

    # Single pass read of all nodes
    all_nodes = []
    new_id_exists = False

    for p in nodes_dir.glob("**/*.json"):
        with open(p, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError:
                continue

        node_id = data.get("id")
        all_nodes.append((p, data))

        if node_id == old_id:
            old_file = p
            skill_data = data
        elif node_id == new_id:
            new_id_exists = True

    if not old_file:
        print(f"Error: Skill '{old_id}' not found.")
        sys.exit(1)

    # Rename the file and update ID
    new_file = old_file.parent / f"{new_id}.json"
    if new_file.exists():
        print(
            f"Error: '{new_id}' already exists on disk at {new_file}. Rename aborted."
        )
        sys.exit(1)

    if new_id_exists:
        print(f"Error: Skill with id '{new_id}' already exists in registry.")
        sys.exit(1)

    skill_data["id"] = new_id
    skill_data["updatedAt"] = datetime.date.today().isoformat()

    with open(new_file, "w", encoding="utf-8") as f:
        json.dump(skill_data, f, indent=2, ensure_ascii=False)
        f.write("\n")

    old_file.unlink()
    print(f"Renamed {old_file} to {new_file}")

    # Update references in all other nodes
    # Skip processing old_file as it has been renamed and deleted
    for p, data in all_nodes:
        if p.name == old_file.name and p.parent == old_file.parent:
            continue

        changed = False
        if "prerequisites" in data:
            if old_id in data["prerequisites"]:
                data["prerequisites"] = [
                    new_id if pr == old_id else pr for pr in data["prerequisites"]
                ]
                changed = True

        if "derivatives" in data:
            if old_id in data["derivatives"]:
                data["derivatives"] = [
                    new_id if dr == old_id else dr for dr in data["derivatives"]
                ]
                changed = True

        if changed:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.write("\n")
            print(f"Updated references in {p}")

    # Update named skill references
    named_dir = Path(named_skills_dir(registry_path))
    for p in named_dir.glob("**/*.md"):
        if _update_named_skill_ref(p, old_id, new_id):
            print(f"Updated genericSkillRef in {p}")
            pm, pb = _parse_md(p)
            rewritten = _rewrite_prose(pb, old_id, new_id, str(p))
            if rewritten != pb:
                _write_md(p, pm, rewritten)

    # Suite manifests, user skill trees, and the stale-reference report.
    _update_shared_surfaces(args, old_id, new_id)

    append_skill_event(
        new_id,
        "rename",
        _get_contributor(),
        renameEventDetails(f"Renamed from {old_id} to {new_id}", (getattr(args, "notes", None) or "").strip()),
        registry_path=registry_path,
    )

    if not getattr(args, "no_build", True):
        print("Regenerating registry and documentation...")
        _run_docs_build(args.registry)
    print(f"Successfully renamed '{old_id}' to '{new_id}'.")
