"""Planning and preflight for a named-skill `gaia dev rename` (#2592).

A named rename used to rewrite only id, name, title and updatedAt, one record
at a time. Re-attributing a skill (changing its contributor segment) left
`contributor` stale, a suite capstone could be moved away from its own
components, and the Trust Magnitude stamp hash (which covers the id and
suiteRef) went stale with no restamp.

This module computes the whole rename before anything is written:

* ``renames`` maps every old id to its new id. A plain rename has one pair; a
  ``--with-suite`` rename adds every same-namespace suite constituent of the
  capstone, each keeping its slug under the new contributor.
* Every named record that the renames touch (the renamed records, and records
  whose ``suiteComponents``/``suiteRef`` point at a renamed id) gets its new
  frontmatter from one pure transform, :func:`renamedRecord`.
* Suite manifests get their new content and, when the capstone moves, their
  new contributor and canonical path ``registry/suites/<capstone id>.json``.

The preflights then judge that planned state: the schema (no new violations),
suite ownership (a suite never ends up split across contributors), and Trust
Magnitude (no skill's computed TM or Overall Trust Grade may move because of a
rename alone; stamps that will be refreshed must be complete and current).
"""

from __future__ import annotations

import copy
import datetime
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from gaia_cli.commands.dev.helpers import _fail_dev_preflight, _parse_md
from gaia_cli.commands.dev.renameSurfaces import replaceRefsDeep
from gaia_cli.registry import named_skills_dir, registry_schema_dir

stampFields = ("trustMagnitude", "overallTrustGrade", "trustMagnitudeInputHash")


def ownerOf(skillId: str) -> str:
    return skillId.split("/", 1)[0]


def slugOf(skillId: str) -> str:
    return skillId.split("/", 1)[1]


def titleFromSlug(slug: str) -> str:
    return slug.replace("-", " ").title()


def renamedRecord(meta: dict, renames: dict[str, str], *, keepName: bool, today: str) -> dict:
    """The frontmatter a named record carries once ``renames`` apply. Pure.

    A renamed record gets its new id, its new ``contributor`` when the
    contributor segment changes, and ``updatedAt``. Its display name and title
    follow the new slug only when the slug changes, ``keepName`` is off, and
    they still mirror the old slug (a hand-set display name is never
    replaced). Any record has its ``suiteComponents``/``suiteRef`` repointed.
    """
    out = copy.deepcopy(meta)
    oldId = meta.get("id")
    if oldId in renames:
        newId = renames[oldId]
        oldSlug, newSlug = slugOf(oldId), slugOf(newId)
        out["id"] = newId
        if ownerOf(newId) != ownerOf(oldId):
            out["contributor"] = ownerOf(newId)
        if not keepName and newSlug != oldSlug:
            mirrors = (oldSlug, titleFromSlug(oldSlug))
            if out.get("name") in (*mirrors, None):
                out["name"] = titleFromSlug(newSlug)
            # title is schema-optional and reviewer-only: rewrite it only when it
            # exists and mirrors the old slug, never invent one.
            if out.get("title") is not None and out.get("title") in mirrors:
                out["title"] = titleFromSlug(newSlug)
        out["updatedAt"] = today
    components = out.get("suiteComponents")
    if isinstance(components, list) and any(c in renames for c in components):
        out["suiteComponents"] = [renames.get(c, c) for c in components]
    if out.get("suiteRef") in renames:
        out["suiteRef"] = renames[out["suiteRef"]]
    return out


def manifestConstituents(document: dict) -> list[str]:
    """Every named id one suite manifest lists (standalones, members, fusions)."""
    ids = list(document.get("standalones") or [])
    for group in document.get("suites") or []:
        if isinstance(group, dict):
            ids.extend(group.get("members") or [])
            if group.get("fusion"):
                ids.append(group["fusion"])
    return [i for i in ids if isinstance(i, str)]


@dataclass
class ManifestPlan:
    path: Path
    newPath: Path
    before: dict
    after: dict


@dataclass
class RecordPlan:
    path: Path
    newPath: Path
    before: dict
    after: dict
    body: str


@dataclass
class NamedRenamePlan:
    renames: dict[str, str]
    records: dict[str, RecordPlan] = field(default_factory=dict)  # keyed by OLD id
    manifests: list[ManifestPlan] = field(default_factory=list)
    allMetas: dict[str, dict] = field(default_factory=dict)  # every named record, by id
    restampTargets: list[str] = field(default_factory=list)  # NEW ids


def loadNamedRecords(registryPath) -> dict[str, tuple[Path, dict, str]]:
    namedDir = Path(named_skills_dir(registryPath))
    records: dict[str, tuple[Path, dict, str]] = {}
    for path in sorted(namedDir.glob("**/*.md")):
        meta, body = _parse_md(path)
        if isinstance(meta, dict) and meta.get("id"):
            records[meta["id"]] = (path, meta, body)
    return records


def loadSuiteManifests(registryPath) -> list[tuple[Path, dict]]:
    base = Path(registryPath) / "registry" / "suites"
    manifests = []
    if base.exists():
        for path in sorted(base.glob("**/*.json")):
            try:
                manifests.append((path, json.loads(path.read_text(encoding="utf-8"))))
            except (OSError, json.JSONDecodeError):
                continue
    return manifests


def suiteMembersToMove(capstoneId: str, metas: dict[str, dict], manifests: list[tuple[Path, dict]]) -> list[str]:
    """Same-namespace constituents of a capstone, transitively (nested suites included).

    A constituent is anything the capstone lists in ``suiteComponents``, any
    record whose ``suiteRef`` is the capstone, and anything its manifest lists.
    Constituents under another contributor stay where they are.
    """
    owner = ownerOf(capstoneId)
    found: set[str] = set()
    stack = [capstoneId]
    while stack:
        current = stack.pop()
        children = set(metas.get(current, {}).get("suiteComponents") or [])
        children |= {sid for sid, meta in metas.items() if meta.get("suiteRef") == current}
        for _path, document in manifests:
            if document.get("id") == current:
                children |= set(manifestConstituents(document))
        for child in children:
            if (isinstance(child, str) and "/" in child and child != capstoneId and child not in found
                    and ownerOf(child) == owner and child in metas):
                found.add(child)
                stack.append(child)
    return sorted(found)


def buildNamedRenamePlan(registryPath, oldId: str, newId: str, *, withSuite: bool, keepName: bool) -> NamedRenamePlan:
    """Plan a named rename (raises DevPreflightError when the shape is refused)."""
    records = loadNamedRecords(registryPath)
    manifests = loadSuiteManifests(registryPath)
    metas = {sid: meta for sid, (_path, meta, _body) in records.items()}
    renames = {oldId: newId}

    if withSuite:
        members = suiteMembersToMove(oldId, metas, manifests)
        if not members:
            _fail_dev_preflight(
                f"--with-suite: '{oldId}' has no same-namespace suite components to move.",
                fix=f"Rename it alone: `gaia dev rename {oldId} {newId}`.",
            )
        if ownerOf(oldId) == ownerOf(newId):
            _fail_dev_preflight(
                "--with-suite moves a suite to a new contributor namespace, but the contributor is unchanged.",
                fix=f"Rename the capstone alone (`gaia dev rename {oldId} {newId}`); its components keep their ids.",
            )
        for member in members:
            renames[member] = f"{ownerOf(newId)}/{slugOf(member)}"

    today = datetime.date.today().isoformat()
    namedDir = Path(named_skills_dir(registryPath))
    plan = NamedRenamePlan(renames=renames, allMetas=metas)
    for sid, (path, meta, body) in records.items():
        after = renamedRecord(meta, renames, keepName=keepName, today=today)
        if after == meta:
            continue
        newPath = path
        if sid in renames:
            target = renames[sid]
            newPath = namedDir / ownerOf(target) / f"{slugOf(target)}.md"
        plan.records[sid] = RecordPlan(path=path, newPath=newPath, before=meta, after=after, body=body)

    suitesDir = Path(registryPath) / "registry" / "suites"
    for path, document in manifests:
        after, changed = document, False
        for old, new in renames.items():
            after, pairChanged = replaceRefsDeep(after, old, new)
            changed = changed or pairChanged
        if not changed:
            continue
        after = dict(after)
        newPath = path
        oldManifestId = document.get("id")
        if oldManifestId in renames:
            newManifestId = renames[oldManifestId]
            moved = ownerOf(newManifestId) != ownerOf(oldManifestId)
            if moved and document.get("contributor") == ownerOf(oldManifestId):
                after["contributor"] = ownerOf(newManifestId)
            if moved or path == suitesDir / f"{oldManifestId}.json":
                newPath = suitesDir / f"{newManifestId}.json"
        after["updatedAt"] = today
        plan.manifests.append(ManifestPlan(path=path, newPath=newPath, before=document, after=after))
    preflightPlannedDestinations(plan)
    return plan


def preflightPlannedDestinations(plan: NamedRenamePlan) -> None:
    """Refuse a plan whose own writes collide, before any other check reads it.

    Every target must be distinct: no two records (or manifests) may land on
    the same id or path, and no target may be another planned source (a chain
    or swap). The on-disk existence check cannot see these, because none of
    the targets exists yet. Paths are compared case-insensitively, as a
    case-insensitive filesystem would.
    """
    problems = []
    seen: dict[str, str] = {}
    for old, new in plan.renames.items():
        if new in seen:
            problems.append(f"{seen[new]} and {old} both map to {new}")
        seen[new] = old
        if new in plan.renames and new != old:
            problems.append(f"{old} -> {new}, but {new} is itself being renamed")
    for label, items in (
        ("record", [(str(r.path), r.newPath) for r in plan.records.values()]),
        ("suite manifest", [(str(m.path), m.newPath) for m in plan.manifests]),
    ):
        claimed: dict[str, str] = {}
        for source, target in items:
            key = str(target).casefold()
            if key in claimed and claimed[key] != source:
                problems.append(f"{label}s {claimed[key]} and {source} both write {target}")
            claimed[key] = source
    if problems:
        _fail_dev_preflight(
            "This rename plan collides with itself: " + "; ".join(sorted(set(problems))) + ". Nothing was written.",
            fix="Choose a new capstone id that no moved component also takes (with --with-suite each component "
                "keeps its slug under the new contributor).",
        )


# ---------------------------------------------------------------------------
# Preflights over the planned state
# ---------------------------------------------------------------------------


def preflightManifestPaths(plan: NamedRenamePlan) -> None:
    for manifest in plan.manifests:
        if manifest.newPath != manifest.path and manifest.newPath.exists():
            _fail_dev_preflight(
                f"Suite manifest {manifest.path} would move to {manifest.newPath}, which already exists.",
                fix="Resolve the duplicate manifest first; a suite has one manifest.",
            )


def suiteOwners(capstoneId: str, componentIds) -> set[str]:
    return {ownerOf(capstoneId), *(ownerOf(c) for c in componentIds if isinstance(c, str) and "/" in c)}


def suiteNeighbourhood(sid: str, meta: dict, renames: dict[str, str] | None = None) -> set[str]:
    """Contributors of a record and every suite edge it carries (suiteComponents and suiteRef)."""
    renames = renames or {}
    ids = [sid, *(meta.get("suiteComponents") or [])]
    if isinstance(meta.get("suiteRef"), str):
        ids.append(meta["suiteRef"])
    return {ownerOf(renames.get(i, i)) for i in ids if isinstance(i, str) and "/" in i}


def preflightSuiteOwnership(plan: NamedRenamePlan) -> None:
    """Refuse a rename that splits a single-contributor suite across contributors.

    Every suite edge counts, in both directions: a capstone's suiteComponents, a
    component's suiteRef (even when the capstone does not list it back), and a
    manifest's constituents.
    """
    splits = []
    for sid, meta in plan.allMetas.items():
        ownersBefore = suiteNeighbourhood(sid, meta)
        ownersAfter = suiteNeighbourhood(sid, meta, plan.renames)
        if len(ownersBefore) == 1 and len(ownersAfter) > 1:
            splits.append(f"{sid} -> {sorted(ownersAfter)}")
    for manifest in plan.manifests:
        before = manifest.before
        after = manifest.after
        if before.get("id") and after.get("id"):
            ownersBefore = suiteOwners(before["id"], manifestConstituents(before))
            ownersAfter = suiteOwners(after["id"], manifestConstituents(after))
            if len(ownersBefore) == 1 and len(ownersAfter) > 1:
                splits.append(f"manifest {manifest.path.name} -> {sorted(ownersAfter)}")
    if splits:
        _fail_dev_preflight(
            "This rename would split a single-contributor suite across contributors: "
            + "; ".join(sorted(set(splits))) + ". Nothing was written.",
            fix="Move a suite as one unit: rename its capstone with `--with-suite`, which moves every "
                "same-namespace component to the new contributor and keeps each slug.",
        )


def loadSchema(registryPath, name: str) -> dict | None:
    """The registry's schema, else the CLI's bundled copy of the same file."""
    candidates = [
        Path(registry_schema_dir(registryPath)) / name,
        Path(__file__).resolve().parents[2] / "data" / "registry" / "schema" / name,
    ]
    for path in candidates:
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
    return None


def schemaErrors(validator, instance) -> set[tuple[str, str]]:
    return {
        ("/".join(str(p) for p in error.absolute_path), error.validator)
        for error in validator.iter_errors(instance)
    }


def preflightSchemas(registryPath, plan: NamedRenamePlan) -> None:
    """Refuse when a planned record or manifest gains a schema violation.

    Violations the record already carried are not this rename's doing and are
    left to their own curation; only new ones block the write.
    """
    import jsonschema

    problems = []
    for schemaName, items in (
        ("namedSkill.schema.json", [(r.newPath, r.before, r.after) for r in plan.records.values()]),
        ("skillSuite.schema.json", [(m.newPath, m.before, m.after) for m in plan.manifests]),
    ):
        if not items:
            continue
        schema = loadSchema(registryPath, schemaName)
        if schema is None:
            _fail_dev_preflight(
                f"Cannot validate the renamed records: {schemaName} not found. Nothing was written.",
                fix="Run from a registry checkout that carries registry/schema/.",
            )
        validator = jsonschema.Draft7Validator(schema)
        for path, before, after in items:
            # Round-trip through JSON so YAML dates compare the way they serialize.
            jsonBefore = json.loads(json.dumps(before, default=str))
            jsonAfter = json.loads(json.dumps(after, default=str))
            for location, rule in sorted(schemaErrors(validator, jsonAfter) - schemaErrors(validator, jsonBefore)):
                problems.append(f"{path}: {rule} at /{location}")
    if problems:
        _fail_dev_preflight(
            "The renamed records would violate the schema: " + "; ".join(problems[:8]) + ". Nothing was written.",
            fix="Choose a schema-valid new id (lowercase contributor/slug) or fix the record first.",
        )


def trustFingerprints(skillMap: dict[str, dict]) -> dict[str, tuple[float, str]]:
    from gaia_cli.trustMagnitude import computeOverallTrustGradeFromSkill, computeTrustMagnitude

    values = {}
    for sid, skill in skillMap.items():
        if skill.get("status") == "named" and skill.get("contributor"):
            values[sid] = (
                round(computeTrustMagnitude(skill, skillMap), 2),
                computeOverallTrustGradeFromSkill(skill, skillMap),
            )
    return values


def preflightTrust(registryPath, plan: NamedRenamePlan, *, keepName: bool) -> None:
    """Refuse a rename that would move any computed TM or grade, or restamp a stale stamp.

    The Trust Magnitude engine reads the id and suiteRef (the suite-component
    repository cap compares evidence repositories with the suiteRef owner), so
    a cross-namespace rename can change a computed value. A rename is identity
    work, not a trust decision: any movement is refused here and belongs to
    curation. Stamps refreshed after the rename must already be complete and
    current, so the refresh moves only the input hash.
    """
    from gaia_cli.registryMaps import buildMergedSkillMap
    from gaia_cli.trustMagnitude import (
        computeOverallTrustGradeFromSkill,
        computeTrustMagnitude,
        computeTrustMagnitudeInputHash,
    )
    from gaia_cli.trustRestamp import staleFields

    today = datetime.date.today().isoformat()
    before = buildMergedSkillMap(registryPath)
    after: dict[str, dict] = {}
    for sid, skill in before.items():
        if sid in plan.records:
            renamed = renamedRecord(skill, plan.renames, keepName=keepName, today=today)
            after[renamed.get("id") or sid] = renamed
        else:
            after[sid] = skill

    beforeValues = trustFingerprints(before)
    afterValues = trustFingerprints(after)
    drift = []
    for sid, value in sorted(beforeValues.items()):
        moved = afterValues.get(plan.renames.get(sid, sid))
        if moved != value:
            drift.append(f"{sid}: TM {value[0]} grade {value[1]} -> "
                         + (f"TM {moved[0]} grade {moved[1]}" if moved else "missing"))
    if drift:
        _fail_dev_preflight(
            "This rename would change computed Trust Magnitude or Overall Trust Grade: "
            + "; ".join(drift[:8]) + (f"; and {len(drift) - 8} more" if len(drift) > 8 else "")
            + ". A rename must not move trust. Nothing was written.",
            fix="The engine ties these skills' evidence to their old id or suiteRef contributor. Resolve that "
                "through curation (evidence or the TM rule) first, then re-run the rename.",
        )

    targets, problems, blocked = [], [], []
    for sid, record in plan.records.items():
        meta = record.before
        if not any(meta.get(name) is not None for name in stampFields):
            continue
        if computeTrustMagnitudeInputHash(record.after) == computeTrustMagnitudeInputHash(meta):
            continue
        missing = [name for name in stampFields if meta.get(name) is None]
        if missing:
            problems.append(f"{sid} has a partial stamp (missing {', '.join(missing)})")
            blocked.append(sid)
            continue
        if sid in before:
            tm = round(computeTrustMagnitude(meta, before), 2)
            grade = computeOverallTrustGradeFromSkill(meta, before)
            stale = [name for name in staleFields(meta, tm, grade, computeTrustMagnitudeInputHash(meta))
                     if name != "trustMagnitudeInputHash"]
            if stale:
                problems.append(f"{sid} stamp is already stale ({', '.join(stale)})")
                blocked.append(sid)
                continue
        targets.append(record.after["id"])
    if problems:
        ids = " ".join(f"--skill {sid}" for sid in sorted(blocked))
        _fail_dev_preflight(
            "The rename must refresh these Trust Magnitude stamps, but refreshing them would change more "
            "than the input hash: " + "; ".join(problems) + ". Nothing was written.",
            fix=f"Recalibrate first (a governed trust step): `gaia dev calibrate-trust-magnitude {ids}`, "
                "then re-run the rename.",
        )
    plan.restampTargets = sorted(targets)


def embeddingsMentions(registryPath, ids) -> list[str]:
    path = Path(registryPath) / "registry" / "embeddings.json"
    if not path.is_file():
        return []
    try:
        entries = json.loads(path.read_text(encoding="utf-8")).get("entries") or []
    except (OSError, json.JSONDecodeError, AttributeError):
        return []
    wanted = set(ids)
    return sorted({entry.get("id") for entry in entries if isinstance(entry, dict) and entry.get("id") in wanted})


def arborMentions(registryPath, ids) -> tuple[list[str], list[str]]:
    """Old ids that are Arbor-pinned subjects, and old ids keyed in the retrieval expansions."""
    arbor = Path(registryPath) / "registry" / "arbor"
    pinned = sorted(sid for sid in ids if (arbor / "pins" / sid).is_dir())
    expanded: list[str] = []
    path = arbor / "retrieval" / "expansions.json"
    if path.is_file():
        try:
            rows = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            rows = {}
        if isinstance(rows, dict):
            expanded = sorted(sid for sid in ids if sid in rows)
    return pinned, expanded


def userTreesLeftBehind(registryPath, renames: dict[str, str]) -> list[tuple[str, list[str]]]:
    """User trees owned by an old contributor that now list ids under a new one."""
    out = []
    owners = {ownerOf(old) for old, new in renames.items() if ownerOf(old) != ownerOf(new)}
    for owner in sorted(owners):
        path = Path(registryPath) / "skill-trees" / owner / "skill-tree.json"
        if not path.is_file():
            continue
        try:
            tree: Any = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        listed = {entry.get("skillId") for entry in tree.get("unlockedSkills") or [] if isinstance(entry, dict)}
        moved = sorted(new for old, new in renames.items() if ownerOf(old) == owner and new in listed)
        if moved:
            out.append((owner, moved))
    return out


def preflightUnlockCollisions(registryPath, renames: dict[str, str]) -> None:
    """Refuse a rename that would leave a user tree listing the same skill twice.

    Two shapes, both checked before any write:
    - a tree already lists both the old and the new id (the id rewrite merges them);
    - a cross-namespace move carries the old owner's unlock into the new owner's tree, which
      already lists the old id (its own unlock, rewritten to the new id) or the new id.
    """
    root = Path(registryPath) / "skill-trees"
    trees: dict[str, set] = {}
    for path in sorted(root.glob("*/skill-tree.json")):
        try:
            tree: Any = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        trees[path.parent.name] = {entry.get("skillId") for entry in tree.get("unlockedSkills") or []
                                   if isinstance(entry, dict)}
    for old, new in renames.items():
        for owner, listed in sorted(trees.items()):
            if old in listed and new in listed:
                _fail_dev_preflight(
                    f"skill-trees/{owner}/skill-tree.json lists both {old} and {new}; renaming would "
                    f"leave two {new} unlocks.",
                    fix="Resolve the duplicate unlock in that tree first, then rename.",
                )
        oldOwner, newOwner = ownerOf(old), ownerOf(new)
        if oldOwner == newOwner or old not in trees.get(oldOwner, set()):
            continue
        clash = sorted(trees.get(newOwner, set()) & {old, new})
        if clash:
            _fail_dev_preflight(
                f"skill-trees/{newOwner}/skill-tree.json already lists {', '.join(clash)}; moving "
                f"{oldOwner}'s unlock of {old} there as {new} would leave two {new} unlocks.",
                fix="Resolve the existing unlock in that tree first, then rename.",
            )
