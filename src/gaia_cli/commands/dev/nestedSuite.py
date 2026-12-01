"""Add or remove leaves of one nested suite in its parent manifest.

The add verb never rewrites named records: ``gaia dev docs`` syncs ``suiteRef``
onto new members from the manifest. The build cannot unset that field, so the
remove verb clears a removed leaf's stored ``suiteRef`` when it names the parent,
with a timeline note, to keep it the exact inverse of add plus regeneration.
"""
from __future__ import annotations

import datetime
import json
import os
import re
import stat
import tempfile
from contextlib import nullcontext
from pathlib import Path

from gaia_cli.canonicalTransaction import TransactionError, assertNoPendingTransaction, canonicalTransactionLock
from gaia_cli.commands.dev.helpers import (
    _fail_dev_preflight,
    _get_contributor,
    _parse_md,
    _run_dev_preflights,
    serializeMarkdown,
)
from gaia_cli.frozen import frozenIds
from gaia_cli.registry import named_skills_dir, registry_schema_dir

_COMMAND = "add-nested-suite-members"
REMOVECOMMAND = "remove-nested-suite-members"
_ID = re.compile(r"[a-z0-9][a-z0-9_-]*/[a-z0-9][a-z0-9_-]*")


def configureNestedSuiteMembers(dev_sub) -> None:
    parser = dev_sub.add_parser(_COMMAND, help="Add curated leaves to an existing nested suite manifest")
    parser.add_argument("parent_id", help="Existing parent suite ID, e.g. owner/skills")
    parser.add_argument("nested_id", help="Existing nested fusion ID, e.g. owner/engineering")
    parser.add_argument("members", nargs="+", help="Existing named skill IDs, in append order")
    parser.add_argument("--dry-run", action="store_true", help="Report the proposed membership without writing")
    remover = dev_sub.add_parser(REMOVECOMMAND, help="Remove leaves from an existing nested suite manifest")
    remover.add_argument("parent_id", help="Existing parent suite ID, e.g. owner/skills")
    remover.add_argument("nested_id", help="Existing nested fusion ID, e.g. owner/engineering")
    remover.add_argument("members", nargs="+", help="Current members of the nested fusion to remove")
    remover.add_argument("--dry-run", action="store_true", help="Report the proposed removal without writing")


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key {key!r} in suite manifest.")
        result[key] = value
    return result


def _read_named(root: Path) -> dict:
    rows = {}
    named = Path(named_skills_dir(root))
    for path in named.rglob("*.md"):
        if not path.is_file() or path.resolve() != path:
            raise ValueError(f"Named record must be a regular non-symlink path: {path}")
        row, _ = _parse_md(path)
        if not isinstance(row, dict):
            raise ValueError(f"Malformed named record: {path}")
        sid = row.get("id")
        if not sid:
            continue
        if not isinstance(sid, str) or path != named / f"{sid}.md":
            raise ValueError(f"Named record path does not match its declared ID: {path}")
        if sid in rows:
            raise ValueError(f"Duplicate canonical named record {sid!r}.")
        rows[sid] = row
    return rows


def loadNestedSuite(root: Path, parent: str, nested: str, members: list[str]):
    """Shared add/remove preflight: IDs, every manifest's schema and identity, named records."""
    owner = parent.split("/", 1)[0]
    if any(not _ID.fullmatch(sid) or sid.split("/", 1)[0] != owner for sid in [parent, nested, *members]):
        raise ValueError("Parent, nested fusion and members must be valid IDs under the same contributor.")
    if parent == nested or parent in members or nested in members or len(set(members)) != len(members):
        raise ValueError("Refusing duplicate members or a suite self-reference.")

    suites = root / "registry" / "suites"
    manifest = suites / f"{parent}.json"
    if manifest.resolve() != manifest or not manifest.is_file():
        raise ValueError(f"No regular canonical manifest for {parent!r}; this command never creates one.")
    import jsonschema  # runtime dependency, imported lazily so `gaia --help` never needs it

    schema = json.loads((Path(registry_schema_dir(root)) / "skillSuite.schema.json").read_text(encoding="utf-8"))
    validator = jsonschema.Draft7Validator(schema, format_checker=jsonschema.Draft7Validator.FORMAT_CHECKER)
    original = manifest.read_bytes()
    documents = {}
    for path in sorted(suites.rglob("*.json")):
        if path.resolve() != path:
            raise ValueError(f"Suite paths must not be symlinks: {path}")
        raw = original if path == manifest else path.read_bytes()
        document = json.loads(raw, object_pairs_hook=_unique_object)
        validator.validate(document)
        sid = document["id"]
        # Historical files outside the target can have a different filename;
        # their declared ID and memberships still count for conflicts.
        if document["capstone"] != sid or sid in documents or (path == manifest and sid != parent):
            raise ValueError(f"Suite manifest identity is ambiguous at {path}.")
        documents[sid] = document
    document = documents[parent]
    if document["contributor"] != owner:
        raise ValueError(f"Parent {parent!r} has a different contributor.")
    matches = [entry for entry in document["suites"] if entry.get("fusion") == nested]
    if len(matches) != 1 or nested in documents:
        raise ValueError(f"Expected exactly one nested fusion {nested!r} in {parent!r} and no competing manifest.")
    entry = matches[0]
    if len({item["id"] for item in document["suites"]}) != len(document["suites"]):
        raise ValueError(f"Parent {parent!r} has duplicate nested suite IDs.")

    rows = _read_named(root)
    for sid in [parent, nested, *members]:
        row = rows.get(sid)
        if not row or row.get("contributor") != owner or row.get("status") != "named":
            raise ValueError(f"{sid!r} is not an existing Named skill of {owner!r}.")
    if rows[nested].get("suiteRef") not in (None, parent):
        raise ValueError(f"{nested!r} has a different stored parent suiteRef.")
    return owner, manifest, original, validator, documents, document, entry, rows


def suiteConstituents(document: dict) -> list[str]:
    """Every ID one manifest lists: standalones, group members and group fusions."""
    constituents = list(document.get("standalones", []))
    for group in document["suites"]:
        constituents.extend(group["members"])
        if fusion := group.get("fusion"):
            constituents.append(fusion)
    return constituents


def custodyEdges(documents: dict) -> dict[str, set[str]]:
    """Manifest-only parent-to-child edges, so frozen custody covers unsynced members."""
    edges: dict[str, set[str]] = {}
    for manifestId, other in documents.items():
        for group in other["suites"]:
            if fusion := group.get("fusion"):
                edges.setdefault(fusion, set()).update(group["members"])
        edges.setdefault(manifestId, set()).update(suiteConstituents(other))
    return edges


def _stage(root: Path, parent: str, nested: str, members: list[str]):
    owner, manifest, original, validator, documents, document, entry, rows = loadNestedSuite(
        root, parent, nested, members)
    requested = set(members)
    stored = {sid: set(row.get("suiteComponents") or []) for sid, row in rows.items()}
    for sid, components in stored.items():
        if sid not in (parent, nested) and (conflict := sorted(requested & components)):
            raise ValueError(f"Stored component refs in {sid!r} already own: {', '.join(conflict)}.")
    # Manifest-only relationships propagate frozen custody without altering
    # whether the original canonical record counts as self-frozen.
    edges = custodyEdges(documents)
    for manifest_id, other in documents.items():
        constituents = suiteConstituents(other)
        if manifest_id == parent and (len(constituents) != len(set(constituents)) or parent in constituents):
            raise ValueError(f"Parent {parent!r} already has duplicate members or a suite self-reference.")
        other_members = set(constituents) - set(entry["members"]) if manifest_id == parent else set(constituents)
        if conflict := sorted(requested & other_members):
            raise ValueError(f"Members already assigned outside {nested!r}: {', '.join(conflict)}.")
        if manifest_id != parent and nested in constituents:
            raise ValueError(f"Nested fusion {nested!r} already belongs to {manifest_id!r}.")

    frozen = frozenIds(rows.values(), extraComponents=edges)
    if protected := sorted(frozen.intersection([parent, nested, *members])):
        raise ValueError(f"Frozen named skills cannot be modified or added: {', '.join(protected)}.")
    for sid in members:
        if sid in documents or stored[sid] or edges.get(sid):
            raise ValueError(f"{sid!r} is a suite, not a leaf.")
        if rows[sid].get("suiteRef") not in (None, parent):
            raise ValueError(f"{sid!r} has a different stored suiteRef.")

    additions = [sid for sid in members if sid not in entry["members"]]
    if additions:
        entry["members"].extend(additions)
        document["updatedAt"] = datetime.date.today().isoformat()
        validator.validate(document)
    return manifest, original, document, additions


def stageRemoval(root: Path, parent: str, nested: str, members: list[str]):
    """Preflight the inverse of ``_stage``; returns the new manifest and the records to clear."""
    owner, manifest, original, validator, documents, document, entry, rows = loadNestedSuite(
        root, parent, nested, members)
    if absent := [sid for sid in members if sid not in entry["members"]]:
        raise ValueError(f"Not current members of {nested!r} in {parent!r}: {', '.join(absent)}. Nothing was removed.")
    edges = custodyEdges(documents)
    elsewhere: set[str] = set()
    for manifestId, other in documents.items():
        constituents = suiteConstituents(other)
        if manifestId == parent and (len(constituents) != len(set(constituents)) or parent in constituents):
            raise ValueError(f"Parent {parent!r} already has duplicate members or a suite self-reference.")
        if manifestId != parent:
            if nested in constituents:
                raise ValueError(f"Nested fusion {nested!r} already belongs to {manifestId!r}.")
            elsewhere.update(constituents)

    frozen = frozenIds(rows.values(), extraComponents=edges)
    if protected := sorted(frozen.intersection([parent, nested, *members])):
        raise ValueError(f"Frozen named skills cannot be modified or removed: {', '.join(protected)}.")
    for sid in members:
        if sid in documents or rows[sid].get("suiteComponents") or edges.get(sid):
            raise ValueError(f"{sid!r} is a suite, not a leaf.")
        if rows[sid].get("suiteRef") not in (None, parent):
            raise ValueError(f"{sid!r} has a different stored suiteRef.")

    remaining = [sid for sid in entry["members"] if sid not in set(members)]
    if not remaining:
        raise ValueError(f"Refusing to empty nested fusion {nested!r}; the suite schema needs at least one member.")
    entry["members"] = remaining
    document["updatedAt"] = datetime.date.today().isoformat()
    validator.validate(document)
    # `gaia dev docs` set suiteRef from the manifest and cannot unset it, so the
    # inverse clears it here; a member another manifest still lists keeps it.
    named = Path(named_skills_dir(root))
    cleared = {}
    for sid in members:
        if rows[sid].get("suiteRef") == parent and sid not in elsewhere:
            record = named / f"{sid}.md"
            cleared[sid] = (record, record.read_bytes())
    return manifest, original, document, list(members), cleared


def _replace_manifest(manifest: Path, payload: bytes) -> None:
    mode = stat.S_IMODE(manifest.stat().st_mode)
    fd, name = tempfile.mkstemp(dir=manifest.parent, suffix=".tmp")
    staged = Path(name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        staged.chmod(mode)
        staged.replace(manifest)
    finally:
        staged.unlink(missing_ok=True)


def _restoreBytes(path: Path, original: bytes) -> bool:
    """Put ``original`` back at ``path``; fall back to an in-place write when no temp file fits."""
    try:
        _replace_manifest(path, original)
        return True
    except OSError:
        pass
    try:
        path.write_bytes(original)
        return path.read_bytes() == original
    except OSError:
        return False


def _writeAllOrRestore(writes) -> None:
    """Atomically write ``(path, originalBytes, newBytes)`` rows; restore every attempted path if one fails.

    A rollback that cannot restore a path (for example on a full disk) is never silent: the
    command fails with every unrestored path and the git command that recovers it.
    """
    written = []
    try:
        for path, original, payload in writes:
            written.append((path, original))
            _replace_manifest(path, payload)
    except BaseException as exc:
        unrestored = [str(path) for path, original in reversed(written) if not _restoreBytes(path, original)]
        if unrestored:
            raise OSError(
                f"Write failed ({exc}) and the rollback is INCOMPLETE for: {', '.join(unrestored)}. "
                f"These files are tracked in git; restore them with: git checkout -- {' '.join(unrestored)}"
            ) from exc
        raise


def addNestedSuiteMembersCommand(args) -> int:
    import jsonschema
    import yaml

    root = Path(args.registry).resolve()
    try:
        with (nullcontext() if args.dry_run else canonicalTransactionLock(root)):
            if args.dry_run:
                assertNoPendingTransaction(root)
            manifest, original, document, additions = _stage(root, args.parent_id, args.nested_id, args.members)
            if not additions:
                print(f"No membership changes for {args.nested_id}.")
            elif args.dry_run:
                print(f"Dry run: would append {', '.join(additions)} to {args.nested_id} in {manifest.relative_to(root)}.")
            else:
                if manifest.resolve() != manifest or manifest.read_bytes() != original:
                    raise ValueError("The suite manifest changed during preflight; run again on the current state.")
                payload = (json.dumps(document, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()
                _replace_manifest(manifest, payload)
                print(f"Added {', '.join(additions)} to {args.nested_id} in {manifest.relative_to(root)}.")
                print("Regenerate with gaia dev docs after reviewing the membership change.")
    except (OSError, ValueError, yaml.YAMLError, jsonschema.ValidationError, TransactionError) as exc:
        message = str(exc)
        _run_dev_preflights([
            lambda: _fail_dev_preflight(message, fix="Use a mutable parent and nested fusion, and unassigned mutable Named leaves."),
        ])
    return 0


def removeNestedSuiteMembersCommand(args) -> int:
    import jsonschema
    import yaml

    root = Path(args.registry).resolve()
    parent, nested = args.parent_id, args.nested_id
    try:
        with (nullcontext() if args.dry_run else canonicalTransactionLock(root)):
            if args.dry_run:
                assertNoPendingTransaction(root)
            manifest, original, document, removals, cleared = stageRemoval(root, parent, nested, args.members)
            where = manifest.relative_to(root)
            if args.dry_run:
                print(f"Dry run: would remove {', '.join(removals)} from {nested} in {where}.")
                if cleared:
                    print(f"Dry run: would clear stored suiteRef {parent} on {', '.join(cleared)}, "
                          "each with a timeline note.")
                return 0
            if (manifest.resolve() != manifest or manifest.read_bytes() != original
                    or any(record.read_bytes() != raw for record, raw in cleared.values())):
                raise ValueError("The suite manifest or a member record changed during preflight; "
                                 "run again on the current state.")
            from gaia_cli.timeline import get_utc_now_iso

            contributor = _get_contributor()
            today = datetime.date.today().isoformat()
            # All-or-nothing: build and validate every payload before any write,
            # keep each touched file's original bytes, and on any write failure
            # restore every file already written before re-raising.
            writes = []
            for record, raw in cleared.values():
                meta, body = _parse_md(record)
                meta.pop("suiteRef", None)
                meta["updatedAt"] = today
                meta["timeline"] = [*(meta.get("timeline") or []), {
                    "timestamp": get_utc_now_iso(),
                    "action": "note",
                    "contributor": contributor,
                    "details": f"Removed from nested suite {nested} in {parent} "
                               f"(gaia dev {REMOVECOMMAND}); cleared stored suiteRef {parent}.",
                }]
                writes.append((record, raw, serializeMarkdown(meta, body).encode("utf-8")))
            payload = (json.dumps(document, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()
            writes.append((manifest, original, payload))
            _writeAllOrRestore(writes)
            print(f"Removed {', '.join(removals)} from {nested} in {where}.")
            if cleared:
                print(f"Cleared stored suiteRef {parent} on {', '.join(cleared)}, each with a timeline note.")
            print("Regenerate with gaia dev docs after reviewing the membership change.")
    except (OSError, ValueError, yaml.YAMLError, jsonschema.ValidationError, TransactionError) as exc:
        message = str(exc)
        _run_dev_preflights([
            lambda: _fail_dev_preflight(message, fix="Name current members of a mutable nested fusion; "
                                                     "frozen suites and members are never edited."),
        ])
    return 0
