"""Separate resolver and installer for immutable, non-ranked support components."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from gaia_cli.install import (
    fetchPinnedCommit,
    get_gaia_home,
    get_global_cache_dir,
    isCommitPin,
    load_manifest,
    pinnedCacheName,
    pinnedCacheReady,
    save_manifest,
)
from gaia_cli.windowsLinks import isLinkOrJunction


_SCHEMA_NAME = "supportComponent.schema.json"
_MANIFEST_NAME = "components.json"


def support_manifest_path(registry_path: str) -> Path:
    from gaia_cli.registry import registry_dir
    return Path(registry_dir(registry_path)) / "support" / _MANIFEST_NAME


def validate_support_manifest(
    data: object,
    schema_path: str | Path | None = None,
    named_ids: set[str] | None = None,
) -> list[str]:
    """Strictly validate support records; never interpret them as skill nodes."""
    if schema_path is None:
        schema_path = Path(__file__).parent / "data" / "registry" / "schema" / _SCHEMA_NAME
    try:
        import jsonschema
    except ImportError as exc:
        raise RuntimeError("Support component validation requires jsonschema") from exc
    try:
        schema = json.loads(Path(schema_path).read_text(encoding="utf-8"))
        jsonschema.Draft7Validator.check_schema(schema)
        validator = jsonschema.Draft7Validator(schema)
        errors = sorted(
            validator.iter_errors(data),
            key=lambda error: list(map(str, error.absolute_path)),
        )
        messages = [".".join(map(str, error.absolute_path)) + f": {error.message}" for error in errors]
        if isinstance(data, dict) and isinstance(data.get("components"), list):
            seen_ids = set()
            for index, component in enumerate(data["components"]):
                if not isinstance(component, dict):
                    continue
                component_id = component.get("id")
                if not isinstance(component_id, str):
                    continue
                if component_id in seen_ids:
                    messages.append(
                        f"components.{index}.id: duplicate support component id '{component_id}'"
                    )
                seen_ids.add(component_id)
                source = component.get("source")
                distribution = component.get("distribution")
                if not isinstance(source, dict):
                    continue
                repository = source.get("repository")
                commit = source.get("commit")
                source_path = source.get("path")
                if isinstance(repository, str):
                    owner_repo = repository.removeprefix("https://github.com/")
                    if distribution != owner_repo:
                        messages.append(
                            f"components.{index}.distribution: must match source repository '{owner_repo}'"
                        )
                    if isinstance(commit, str) and isinstance(source_path, str):
                        expected_url = f"{repository}/blob/{commit}/{source_path}/SKILL.md"
                        if source.get("pinnedBlobUrl") != expected_url:
                            messages.append(
                                f"components.{index}.source.pinnedBlobUrl: must equal '{expected_url}'"
                            )
                supports = component.get("supports", [])
                if named_ids is not None and isinstance(supports, list):
                    for target in supports:
                        if isinstance(target, str) and target not in named_ids:
                            messages.append(
                                f"components.{index}.supports: target '{target}' is not in the canonical named catalog"
                            )
        return messages
    except (OSError, json.JSONDecodeError) as exc:
        return [f"cannot load support component schema: {exc}"]


def _load_named_catalog_ids(registry_path: str) -> set[str]:
    from gaia_cli.registry import named_skills_index_path

    path = Path(named_skills_index_path(registry_path))
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not load canonical named catalog {path}: {exc}") from exc
    buckets = data.get("buckets") if isinstance(data, dict) else None
    if not isinstance(buckets, dict):
        raise ValueError(f"Invalid canonical named catalog {path}: missing buckets")
    return {
        entry["id"]
        for entries in buckets.values()
        if isinstance(entries, list)
        for entry in entries
        if isinstance(entry, dict) and isinstance(entry.get("id"), str)
    }


def load_support_components(registry_path: str) -> list[dict]:
    """Read optional support data. Missing manifests preserve legacy registries."""
    path = support_manifest_path(registry_path)
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Invalid support manifest {path}: {exc}") from exc
    try:
        named_ids = _load_named_catalog_ids(registry_path)
    except ValueError as exc:
        raise ValueError(f"Invalid support manifest {path}: {exc}") from exc
    errors = validate_support_manifest(data, named_ids=named_ids)
    if errors:
        raise ValueError(f"Invalid support manifest {path}: {errors[0]}")
    return data["components"]


def resolve_support_components(target_id: str, registry_path: str) -> list[dict]:
    """Resolve only records explicitly declaring target_id in supports."""
    return [
        record
        for record in load_support_components(registry_path)
        if target_id in record["supports"]
    ]


def _support_receipt_path(location: str) -> Path:
    if location == "global":
        return Path(get_gaia_home()) / "support-install-manifest.json"
    if location != "local":
        raise ValueError(f"Invalid location '{location}'; must be 'local' or 'global'")
    return Path(".gaia") / "support-install-manifest.json"


def _support_root(location: str) -> Path:
    from gaia_cli.install import get_repo_skills_dir
    return Path(get_repo_skills_dir(location))


def _read_receipts(location: str) -> dict:
    path = _support_receipt_path(location)
    if not path.exists():
        return {"installed": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("installed"), list):
            raise ValueError("expected an installed list")
        for entry in data["installed"]:
            if (
                not isinstance(entry, dict)
                or not isinstance(entry.get("id"), str)
                or not isinstance(entry.get("localPath"), str)
                or not isinstance(entry.get("targets"), list)
                or any(not isinstance(target, str) for target in entry["targets"])
            ):
                raise ValueError("installed entries require id, localPath, and string targets")
        return data
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError(f"Invalid support install receipt {path}: {exc}") from exc


def _write_receipts(location: str, receipts: dict) -> None:
    path = _support_receipt_path(location)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as temp:
            temp.write(json.dumps(receipts, indent=2) + "\n")
        Path(temp_name).replace(path)
    finally:
        Path(temp_name).unlink(missing_ok=True)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _fetch_pinned_source(record: dict, cache_root: Path) -> tuple[Path, Path] | None:
    source = record["source"]
    repo_parts = source["repository"].removeprefix("https://github.com/").split("/")
    if len(repo_parts) != 2 or any(part in ("", ".", "..") for part in repo_parts):
        return None
    owner, repo_name = repo_parts
    if not isCommitPin(source["commit"]):
        return None
    # The same <repo>@<sha12> folder a commit-pinned named skill installs from
    # (install.pinnedCacheName): reused only when it is a complete checkout of the
    # pin, otherwise rebuilt; never pulled.
    cache = cache_root / owner / pinnedCacheName(repo_name, source["commit"])
    if not pinnedCacheReady(str(cache), source["commit"]):
        if os.path.lexists(cache):
            shutil.rmtree(cache, ignore_errors=True)
        if not fetchPinnedCommit(source["repository"] + ".git", source["commit"], str(cache)):
            return None
    skill_dir = cache / source["path"]
    skill_file = skill_dir / "SKILL.md"
    license_file = cache / source["licensePath"]
    try:
        skill_dir.resolve().relative_to(cache.resolve())
        license_file.resolve().relative_to(cache.resolve())
    except ValueError:
        return None
    cursor = cache
    for part in Path(source["path"]).parts:
        cursor = cursor / part
        if cursor.is_symlink():
            return None
    if license_file.is_symlink():
        return None
    if not skill_file.is_file():
        return None
    for directory, child_dirs, child_files in os.walk(skill_dir, followlinks=False):
        if any((Path(directory) / name).is_symlink() for name in child_dirs + child_files):
            return None
    if _sha256(skill_file) != source["skillSha256"]:
        print(f"Error: pinned source hash mismatch for support component '{record['id']}'.", file=sys.stderr)
        return None
    if not license_file.is_file() or _sha256(license_file) != source["licenseSha256"]:
        print(f"Error: pinned license hash mismatch for support component '{record['id']}'.", file=sys.stderr)
        return None
    return skill_dir, license_file


def samePath(recorded: object, destination: Path) -> bool:
    """True when a manifest localPath names ``destination`` (lexically; no link is followed)."""
    if not isinstance(recorded, str) or not recorded:
        return False
    return os.path.normcase(os.path.abspath(recorded)) == os.path.normcase(os.path.abspath(str(destination)))


def manifestOccupant(destination: Path) -> str | None:
    """The id of the named install the install manifest records at ``destination``, if any."""
    for entry in load_manifest().get("installed", []):
        if isinstance(entry, dict) and isinstance(entry.get("id"), str) and samePath(entry.get("localPath"), destination):
            return entry["id"]
    return None


def preUpgradeInstall(record: dict, destination: Path, location: str) -> bool:
    """True when ``destination`` is the pre-upgrade named install of this piece.

    That is the install manifest entry filed under the piece's ``formerNamedId``
    (the Named Skill it was migrated from) with the same location and path.
    """
    formerId = record.get("formerNamedId")
    if not isinstance(formerId, str) or not formerId:
        return False
    return any(
        isinstance(entry, dict)
        and entry.get("id") == formerId
        and entry.get("location", "local") == location
        and samePath(entry.get("localPath"), destination)
        for entry in load_manifest().get("installed", [])
    )


def removeReplacedPath(path: Path) -> None:
    """Delete a replaced sibling under the skills root: unlink a link, never follow it."""
    if path.is_symlink() or isLinkOrJunction(str(path)):
        try:
            os.remove(path)
        except OSError:
            os.rmdir(path)
    elif path.is_dir():
        shutil.rmtree(path, ignore_errors=True)
    else:
        path.unlink(missing_ok=True)


def install_support_components(target_id: str, registry_path: str, location: str = "local") -> bool:
    """Install declared support SKILL.md payloads into the harness skill directory."""
    try:
        records = resolve_support_components(target_id, registry_path)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Error: could not resolve support components for '{target_id}': {exc}", file=sys.stderr)
        return False
    if location not in ("local", "global"):
        print(f"Error: Invalid location '{location}'; must be 'local' or 'global'", file=sys.stderr)
        return False
    if not records:
        return True
    root = _support_root(location)
    cache = Path(get_global_cache_dir())
    try:
        receipts = _read_receipts(location)
    except (OSError, ValueError) as exc:
        print(f"Error: could not read support install receipt: {exc}", file=sys.stderr)
        return False
    failures = []
    committed_paths = []
    migrated = []
    for record in records:
        # Validate identifiers again at the filesystem boundary.
        support_id = record["id"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", support_id):
            failures.append(support_id)
            continue
        prior = next((item for item in receipts["installed"] if item.get("id") == support_id), None)
        try:
            source_result = _fetch_pinned_source(record, cache)
            source_dir, license_file = source_result if source_result is not None else (None, None)
        except (OSError, subprocess.SubprocessError) as exc:
            print(f"Error: could not fetch support component '{support_id}': {exc}", file=sys.stderr)
            source_dir = None
        if source_dir is None:
            failures.append(support_id)
            continue
        destination = root / support_id
        expected_path = str(destination.resolve())
        if prior and prior.get("commit") == record["source"]["commit"] and prior.get("localPath") == expected_path and (destination / ".gaia-support-component").is_file() and (destination / "SKILL.md").is_file():
            prior["targets"] = sorted(set(prior.get("targets", [])) | {target_id})
            continue
        # Never overwrite an unrelated harness skill or a symlink at the target,
        # except the pre-upgrade named install of this very piece, which is replaced.
        migrating = prior is None and os.path.lexists(destination) and preUpgradeInstall(record, destination, location)
        if not migrating and (destination.is_symlink() or (destination.exists() and (prior is None or not (destination / ".gaia-support-component").is_file()))):
            failures.append(support_id)
            occupant = manifestOccupant(destination)
            remedy = (
                f"run `gaia skills uninstall {occupant}` to remove the old copy"
                if occupant else f"move or remove {destination} yourself"
            )
            print(
                f"Error: refusing to overwrite existing skill path for support component '{support_id}' "
                f"({destination}); {remedy}, then rerun the install.",
                file=sys.stderr,
            )
            continue
        if prior and prior.get("localPath") != expected_path:
            failures.append(support_id)
            print(f"Error: refusing unsafe managed path for support component '{support_id}'.", file=sys.stderr)
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        staging = destination.with_name(destination.name + ".gaia-support-tmp")
        backup = destination.with_name(destination.name + ".gaia-support-backup") if os.path.lexists(destination) else None
        # lexists also catches dangling symlinks. These sibling names are not
        # ours until this invocation creates them, so collisions must be left alone.
        if os.path.lexists(staging) or (backup is not None and os.path.lexists(backup)):
            failures.append(support_id)
            print(f"Error: refusing to use existing staging or backup path for support component '{support_id}'.", file=sys.stderr)
            continue
        staging_owned = False
        backup_owned = False
        try:
            staging.mkdir()
            staging_owned = True
            shutil.copytree(source_dir, staging, dirs_exist_ok=True)
            # The upstream notice may live at repository root, outside the skill directory.
            license_name = Path(record["source"]["licensePath"]).name
            license_destination = staging / license_name
            if license_destination.exists() and _sha256(license_destination) != record["source"]["licenseSha256"]:
                license_destination = staging / f"UPSTREAM-{license_name}"
            shutil.copy2(license_file, license_destination)
            (staging / ".gaia-support-component").write_text("support-only\n", encoding="utf-8")
            if backup is not None:
                destination.replace(backup)
                backup_owned = True
            staging.replace(destination)
            staging_owned = False
            committed_paths.append((destination, backup))
            if migrating:
                migrated.append((record["formerNamedId"], support_id, destination))
        except OSError:
            if staging_owned and os.path.lexists(staging):
                if staging.is_dir() and not staging.is_symlink():
                    shutil.rmtree(staging, ignore_errors=True)
                else:
                    staging.unlink(missing_ok=True)
            if backup_owned and os.path.lexists(backup) and not os.path.lexists(destination):
                backup.replace(destination)
            failures.append(support_id)
            continue
        entry = {
            "id": support_id,
            "installedAt": datetime.now(timezone.utc).isoformat(),
            "commit": record["source"]["commit"],
            "skillSha256": record["source"]["skillSha256"],
            "localPath": str(destination.resolve()),
            "location": location,
            "targets": sorted(set((prior or {}).get("targets", [])) | {target_id}),
        }
        if prior:
            receipts["installed"].remove(prior)
        receipts["installed"].append(entry)
    try:
        _write_receipts(location, receipts)
    except OSError as exc:
        for destination, backup in reversed(committed_paths):
            if destination.exists() and (destination / ".gaia-support-component").is_file():
                shutil.rmtree(destination, ignore_errors=True)
            if backup and os.path.lexists(backup):
                backup.replace(destination)
        print(f"Error: could not write support install receipt: {exc}", file=sys.stderr)
        return False
    for _destination, backup in committed_paths:
        if backup and os.path.lexists(backup):
            removeReplacedPath(backup)
    if migrated:
        manifest = load_manifest()
        manifest["installed"] = [
            entry for entry in manifest.get("installed", [])
            if not any(
                isinstance(entry, dict) and entry.get("id") == formerId and samePath(entry.get("localPath"), destination)
                for formerId, _supportId, destination in migrated
            )
        ]
        try:
            save_manifest(manifest)
        except OSError as exc:
            print(f"Warning: could not update the install manifest: {exc}", file=sys.stderr)
        for formerId, supportId, destination in migrated:
            print(
                f"Note: {formerId} is now the support piece '{supportId}'; "
                f"replaced its pre-upgrade install at {destination} with the pinned copy.",
                file=sys.stderr,
            )
    if failures:
        print(f"Error: support component install failed: {', '.join(failures)}", file=sys.stderr)
        return False
    return True


def uninstall_target_support(target_id: str, location: str = "local") -> None:
    """Remove target references and delete support payloads no longer referenced."""
    if not _support_receipt_path(location).exists():
        return
    receipts = _read_receipts(location)
    remaining = []
    paths_to_remove = []
    for entry in receipts["installed"]:
        targets = entry.get("targets", [])
        if target_id not in targets:
            remaining.append(entry)
            continue
        entry["targets"] = [target for target in targets if target != target_id]
        if entry["targets"]:
            remaining.append(entry)
            continue
        path = Path(entry.get("localPath", ""))
        root = _support_root(location).resolve()
        try:
            if path.is_symlink() or path.resolve(strict=False).parent != root or not (path / ".gaia-support-component").is_file():
                raise ValueError("not an owned support payload")
            paths_to_remove.append(path)
        except (ValueError, OSError):
            print(f"Warning: refusing to remove unowned support path: {path}", file=sys.stderr)
            remaining.append(entry)
    receipts["installed"] = remaining
    _write_receipts(location, receipts)
    for path in paths_to_remove:
        try:
            if path.is_dir():
                shutil.rmtree(path)
            elif path.exists():
                path.unlink()
        except OSError as exc:
            print(f"Warning: could not remove support payload {path}: {exc}", file=sys.stderr)


# ---------------------------------------------------------------------------
# Manifest authoring (gaia dev support ...). The manifest is the only writer
# surface for support pieces; every write is schema-validated first.
# ---------------------------------------------------------------------------

PINNEDBLOBPATTERN = re.compile(
    r"^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/blob/([a-f0-9]{40})/"
    r"((?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+)/SKILL\.md$"
)
LICENSECANDIDATES = ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING")


def parsePinnedBlobUrl(url: str) -> dict:
    """Split a commit-pinned SKILL.md blob URL into manifest source fields."""
    match = PINNEDBLOBPATTERN.match(url or "")
    if not match:
        raise ValueError(
            f"'{url}' is not a commit-pinned blob URL: expected "
            "https://github.com/<owner>/<repo>/blob/<40-hex commit>/<dir>/SKILL.md"
        )
    owner, repo, commit, path = match.groups()
    if any(part in (".", "..") for part in [owner, repo, *path.split("/")]):
        raise ValueError(f"'{url}' contains a relative path segment")
    return {
        "distribution": f"{owner}/{repo}",
        "repository": f"https://github.com/{owner}/{repo}",
        "commit": commit,
        "path": path,
        "pinnedBlobUrl": url,
    }


def detectLicenseName(text: str) -> str | None:
    """Recognise a few unambiguous licence headers; anything else needs --license."""
    head = text[:600]
    if re.search(r"^\s*MIT License", head, re.IGNORECASE):
        return "MIT"
    if "Apache License" in head and "Version 2.0" in head:
        return "Apache-2.0"
    return None


def readSupportManifestRaw(registryPath: str) -> dict:
    """Read the manifest without catalog checks; a missing file is an empty manifest."""
    path = support_manifest_path(registryPath)
    if not path.exists():
        return {"schemaVersion": 1, "components": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Invalid support manifest {path}: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("components"), list):
        raise ValueError(f"Invalid support manifest {path}: missing components list")
    return data


def writeSupportManifest(registryPath: str, data: dict, namedIds: set[str] | None = None) -> Path:
    """Validate then atomically replace registry/support/components.json."""
    from gaia_cli.registry import registry_dir

    schemaPath = Path(registry_dir(registryPath)) / "schema" / _SCHEMA_NAME
    errors = validate_support_manifest(
        data, schemaPath if schemaPath.is_file() else None, named_ids=namedIds
    )
    if errors:
        raise ValueError("support manifest would be invalid: " + "; ".join(errors))
    path = support_manifest_path(registryPath)
    path.parent.mkdir(parents=True, exist_ok=True)
    data["components"] = sorted(data["components"], key=lambda item: item["id"])
    fd, tempName = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as temp:
            temp.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        Path(tempName).replace(path)
    finally:
        Path(tempName).unlink(missing_ok=True)
    return path


def pieceIdsTargeting(registryPath: str, skillId: str) -> tuple[list[str], list[str]]:
    """Support pieces naming ``skillId``: (only target, one of several targets)."""
    sole, shared = [], []
    for component in readSupportManifestRaw(registryPath)["components"]:
        supports = component.get("supports") or []
        if skillId in supports:
            (sole if len(supports) == 1 else shared).append(component["id"])
    return sole, shared


def dropSupportTarget(registryPath: str, skillId: str, removeSole: bool) -> list[str]:
    """Apply the rm cascade: drop ``skillId`` from shared pieces, remove sole-target pieces.

    Callers run the refusal preflight first; with ``removeSole`` False a
    sole-target piece is a programming error, not a silent orphan.
    """
    data = readSupportManifestRaw(registryPath)
    messages, kept = [], []
    for component in data["components"]:
        supports = component.get("supports") or []
        if skillId not in supports:
            kept.append(component)
        elif len(supports) == 1:
            if not removeSole:
                raise ValueError(f"support piece '{component['id']}' would be left with no supported skill")
            messages.append(f"Removed support piece '{component['id']}' (its only supported skill was removed)")
        else:
            component["supports"] = [item for item in supports if item != skillId]
            kept.append(component)
            messages.append(f"Dropped '{skillId}' from support piece '{component['id']}' supports")
    if messages:
        data["components"] = kept
        writeSupportManifest(registryPath, data)
    return messages


def repointSupportTargets(registryPath: str, oldId: str, newId: str) -> list[str]:
    """Rename hook: repoint ``supports`` only. ``formerNamedId`` is history and stays."""
    path = support_manifest_path(registryPath)
    if "/" not in oldId or not path.exists():
        return []
    data = readSupportManifestRaw(registryPath)
    changed = []
    for component in data["components"]:
        supports = component.get("supports") or []
        if oldId in supports:
            repointed = []
            for item in supports:
                value = newId if item == oldId else item
                if value not in repointed:
                    repointed.append(value)
            component["supports"] = repointed
            changed.append(component["id"])
    if not changed:
        return []
    writeSupportManifest(registryPath, data)
    return [f"Repointed support piece(s) {', '.join(changed)} from {oldId} to {newId} in {path}"]
