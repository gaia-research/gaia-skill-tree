"""Registry-level dev fuse — Issue #926.

Creates/updates `registry/suites/<contributor>/<suite>.json` and optionally the
starless generic fusion node that acts as the taxonomic anchor for a named
capstone. Player-facing `gaia fuse` writes user-tree fuse events; this command
touches only registry-level structure and never mutates a user tree.

Usage
-----

    gaia dev fuse <generic-id> \\
      --name "Get Shit Done" \\
      --prereqs a,b,c,d \\
      --named-capstone open-gsd/get-shit-done \\
      --suite-components open-gsd/gsd-discuss-phase,open-gsd/gsd-plan-phase,...

The generic id (positional) is the starless anchor skill. Passing
--named-capstone additionally writes a suite manifest at
`registry/suites/<contributor>/<suite>.json` so `gaia dev docs` regeneration
picks up the suiteRef/suiteComponents links without stripping them.

Timeline Behavior
-----------------

The prerequisite/fusion timeline event appended when prereqs are set uses
action `fuse`. Legacy `note` events whose details contain "via `gaia dev fuse`"
are repaired to `fuse` on rerun. Other actions (like `add` or `suite_ref_set`)
may be appended by other parts of the command's setup.
"""

import json
import sys
import datetime
import tempfile
from pathlib import Path

from gaia_cli.registry import (
    registry_nodes_dir,
    named_skills_dir,
)
from gaia_cli.timeline import append_skill_event
from gaia_cli.commands.dev.helpers import (
    _run_dev_preflights,
    _get_contributor,
    _run_docs_build,
    _find_named_file,
    _parse_md,
    _write_md,
    parseCommaSeparatedIds,
    _fail_dev_preflight,
    preflightNamedSkillMutable,
)


# Yggdrasil II: the starless type enum is {basic, fusion} only. A node created
# via `gaia dev fuse` carries prerequisites, so it is structurally a fusion.
VALID_TYPES = ("basic", "fusion")

# `gaia dev fuse` always produces a fusion node — type is no longer a flag.
FUSE_NODE_TYPE = "fusion"


def _preflight_generic_id(generic_id: str) -> None:
    if not generic_id or "/" in generic_id:
        _fail_dev_preflight(
            f"Generic skill id must be a bare slug (no '/'); got {generic_id!r}.",
            fix="Use the starless anchor id, e.g. 'get-shit-done', not 'contributor/slug'.",
        )


def _preflight_type(skill_type: str) -> None:
    if skill_type not in VALID_TYPES:
        _fail_dev_preflight(
            f"fusion node type must be one of {', '.join(VALID_TYPES)}; got {skill_type!r}.",
            fix="`gaia dev fuse` always creates a 'fusion' node (Yggdrasil II).",
        )


def _preflight_named_capstone(registry_path: str, capstone_id: str | None) -> None:
    if not capstone_id:
        return
    if "/" not in capstone_id:
        _fail_dev_preflight(
            f"--named-capstone must be a contributor/slug id; got {capstone_id!r}.",
            fix="Format the id as '<contributor>/<slug>' matching a named skill file.",
        )
    named_dir = Path(named_skills_dir(registry_path))
    if not _find_named_file(named_dir, capstone_id):
        _fail_dev_preflight(
            f"Named capstone '{capstone_id}' not found under {named_dir}.",
            fix="Create the capstone with `gaia dev add <name> --named --contributor <c>` first, "
                "or point --named-capstone at an existing named skill.",
        )


def _preflight_suite_components(registry_path: str, components: list[str]) -> None:
    if not components:
        return
    named_dir = Path(named_skills_dir(registry_path))
    for comp in components:
        if not _find_named_file(named_dir, comp):
            _fail_dev_preflight(
                f"Suite component '{comp}' does not exist as a named skill.",
                fix="Every entry in --suite-components must reference an existing "
                    "named skill under registry/named/. Add missing skills first.",
            )


def _preflight_prereqs_exist(registry_path: str, prereqs: list[str]) -> None:
    if not prereqs:
        return
    nodes_dir = Path(registry_nodes_dir(registry_path))
    known_ids = set()
    for p in nodes_dir.glob("**/*.json"):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        node_id = data.get("id")
        if node_id:
            known_ids.add(node_id)
    for prereq in prereqs:
        if prereq not in known_ids:
            _fail_dev_preflight(
                f"Prerequisite '{prereq}' is not a known generic skill id.",
                fix=f"Add the prerequisite first via `gaia dev add {prereq}`, "
                    "or drop it from --prereqs.",
            )


def preflightFusionPath(registryPath: str, genericId: str) -> None:
    """Reject ambiguous IDs and occupied destinations before any registry write."""
    nodesDir = Path(registry_nodes_dir(registryPath))
    matches = []
    for path in nodesDir.glob("**/*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        if data.get("id") == genericId:
            matches.append(path)
    if len(matches) > 1:
        _fail_dev_preflight(
            f"Generic ID collision: '{genericId}' exists in multiple node files.",
            fix="Resolve the duplicate generic IDs before fusing.",
        )
    destination = nodesDir / FUSE_NODE_TYPE / f"{genericId}.json"
    if destination.exists() and (not matches or matches[0] != destination):
        _fail_dev_preflight(
            f"Fusion destination collision at {destination}.",
            fix="Resolve the destination collision before fusing.",
        )


def preflightFusionDag(registryPath: str, genericId: str, prereqs: list[str]) -> None:
    """Adding a prerequisite must not introduce a self/transitive cycle."""
    nodesDir = Path(registry_nodes_dir(registryPath))
    graph = {}
    for path in nodesDir.glob("**/*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        graph[data.get("id")] = data.get("prerequisites") or []
    pending = list(prereqs)
    seen = set()
    while pending:
        nodeId = pending.pop()
        if nodeId == genericId:
            _fail_dev_preflight(
                f"Fusion prerequisites for '{genericId}' would create a DAG cycle.",
                fix="Choose prerequisites that do not depend on the fusion itself.",
            )
        if nodeId not in seen:
            seen.add(nodeId)
            pending.extend(graph.get(nodeId, []))


def _generic_node_exists(nodes_dir: Path, generic_id: str) -> bool:
    for p in nodes_dir.glob("**/*.json"):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        if data.get("id") == generic_id:
            return True
    return False


def _preflight_create_requirements(registry_path: str, generic_id: str,
                                   name: str | None, description: str | None) -> None:
    """If the generic node doesn't exist, --name and valid --description are required."""
    nodes_dir = Path(registry_nodes_dir(registry_path))
    if _generic_node_exists(nodes_dir, generic_id):
        return
    if not name:
        _fail_dev_preflight(
            f"Generic node '{generic_id}' does not exist yet — --name is required to create it.",
            fix="Pass --name \"Human Readable Name\" so the new fusion node has a display label.",
        )
    if not description or len(description.strip()) < 10:
        _fail_dev_preflight(
            f"Generic node '{generic_id}' does not exist yet — --description (>=10 chars) is required to create it.",
            fix="Pass --description \"...\" to seed a schema-valid skill.",
        )


def _load_or_create_generic_node(nodes_dir: Path, generic_id: str, skill_type: str,
                                 name: str | None, description: str | None) -> tuple[Path, dict, bool]:
    """Return (file_path, node_data, created_new). Prefer existing node; else create.

    Preflights guarantee name/description are provided when creating; here we
    trust that contract.
    """
    for p in nodes_dir.glob("**/*.json"):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        if data.get("id") == generic_id:
            return p, data, False

    dest_dir = nodes_dir / skill_type
    dest_file = dest_dir / f"{generic_id}.json"
    data = {
        "id": generic_id,
        "name": name,
        "type": skill_type,
        "description": description.strip(),
        "prerequisites": [],
        "derivatives": [],
        "evidence": [],
        "knownAgents": [],
        "status": "provisional",
        "createdAt": datetime.date.today().isoformat(),
        "updatedAt": datetime.date.today().isoformat(),
        "version": "0.1.0",
    }
    return dest_file, data, True


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def writeFusionNode(source: Path, destination: Path, data: dict) -> None:
    """Publish a complete payload, then retire the old path; rollback on failure.

    Correctly located fusions need no relocation. For conversions, serialization
    happens off-registry before the atomic replacement; a failed write leaves
    the source untouched and a failed unlink removes the newly published copy.
    """
    if source == destination:
        _write_json(destination, data)
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=destination.parent, suffix=".tmp", delete=False) as temp:
        staged = Path(temp.name)
    try:
        _write_json(staged, data)
        staged.replace(destination)
        try:
            source.unlink()
        except OSError:
            destination.unlink()
            raise
    finally:
        staged.unlink(missing_ok=True)


def _upsert_suite_manifest(registry_path: str,
                           capstone_id: str,
                           components: list[str],
                           suite_name: str | None,
                           suite_description: str | None) -> tuple[Path, bool]:
    """Create or update registry/suites/<contributor>/<slug>.json.

    Returns (path, created_new). The manifest 'id' matches the capstone id and
    the file layout mirrors the existing suites we ship (see registry/suites/open-gsd/get-shit-done.json).
    """
    contributor, slug = capstone_id.split("/", 1)
    suites_dir = Path(registry_path) / "registry" / "suites" / contributor
    dest_file = suites_dir / f"{slug}.json"

    today = datetime.date.today().isoformat()

    if dest_file.exists():
        try:
            data = json.loads(dest_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            print(
                f"Error: Existing suite manifest {dest_file} is not valid JSON: {exc}.\n"
                f"Fix the malformed JSON by hand, or remove the file and re-run.",
                file=sys.stderr,
            )
            sys.exit(1)
        created_new = False
    else:
        data = {
            "id": capstone_id,
            "name": suite_name or capstone_id.split("/", 1)[1].replace("-", " ").title(),
            "contributor": contributor,
            "description": suite_description or "",
            "version": "1.0.0",
            "capstone": capstone_id,
            "suites": [],
            "standalones": [],
            "createdAt": today,
        }
        created_new = True

    # Overwrite fields that this dev-fuse invocation owns.
    if suite_name:
        data["name"] = suite_name
    if suite_description:
        data["description"] = suite_description
    data["capstone"] = capstone_id
    # For the flat-suite shape (no sub-suites), members go into standalones.
    # Preserve any pre-existing sub-suite structure so mattpocock/skills-style
    # manifests can be augmented without losing their sub-suite grouping.
    if not data.get("suites"):
        data["standalones"] = sorted(set(components))
    else:
        # Manifest already has structured sub-suites — leave 'suites' alone and
        # only merge new components into standalones, preserving order.
        existing = list(data.get("standalones", []))
        for c in components:
            if c not in existing:
                existing.append(c)
        data["standalones"] = existing

    data["updatedAt"] = today
    _write_json(dest_file, data)
    return dest_file, created_new


def meta_dev_fuse_command(args) -> None:
    """Registry-level fusion / suite command. See module docstring."""
    registry_path = args.registry
    generic_id = args.generic_id.lstrip("/")
    # Yggdrasil II: `gaia dev fuse` always produces a fusion node. Type is
    # derived structurally (it carries prerequisites), not passed as a flag.
    skill_type = FUSE_NODE_TYPE
    name = getattr(args, "name", None)
    description = getattr(args, "description", None)

    prereqs = parseCommaSeparatedIds(args.prereqs, "prerequisite") if getattr(args, "prereqs", None) else []
    components = parseCommaSeparatedIds(args.suite_components, "suite component") if getattr(args, "suite_components", None) else []
    capstone_id = getattr(args, "named_capstone", None)

    _run_dev_preflights([
        lambda: _preflight_generic_id(generic_id),
        lambda: _preflight_type(skill_type),
        lambda: preflightFusionPath(registry_path, generic_id),
        lambda: _preflight_create_requirements(registry_path, generic_id, name, description),
        lambda: _preflight_prereqs_exist(registry_path, prereqs),
        lambda: preflightFusionDag(registry_path, generic_id, prereqs),
        lambda: _preflight_named_capstone(registry_path, capstone_id),
        lambda: capstone_id and preflightNamedSkillMutable(registry_path, capstone_id),
        lambda: _preflight_suite_components(registry_path, components),
    ])

    # ── 1) Upsert the generic fusion node.
    nodes_dir = Path(registry_nodes_dir(registry_path))
    node_file, node_data, created_new_node = _load_or_create_generic_node(
        nodes_dir, generic_id, skill_type, name, description
    )
    # Merge prerequisites (dedup while preserving existing order).
    existing_prereqs = list(node_data.get("prerequisites") or [])
    for p in prereqs:
        if p not in existing_prereqs:
            existing_prereqs.append(p)
    node_data["prerequisites"] = existing_prereqs
    # Repair the invalid legacy action emitted by earlier versions of this
    # command. Timeline actions are schema-constrained; `note` is not valid.
    for event in node_data.get("timeline") or []:
        if (
            event.get("action") == "note"
            and "via `gaia dev fuse`" in str(event.get("details", ""))
        ):
            event["action"] = "fuse"
    if name:
        node_data["name"] = name
    if description:
        node_data["description"] = description.strip()
    # Yggdrasil II: a fused node is structurally a fusion. Normalize the type
    # so pre-existing nodes touched by `gaia dev fuse` land on the collapsed enum.
    node_data["type"] = FUSE_NODE_TYPE
    node_data["updatedAt"] = datetime.date.today().isoformat()
    destination = nodes_dir / FUSE_NODE_TYPE / f"{generic_id}.json"
    writeFusionNode(node_file, destination, node_data)
    sourcePath = node_file
    node_file = destination
    if sourcePath != destination:
        append_skill_event(
            generic_id, "type_change", _get_contributor(),
            f"Reclassified as fusion and moved from {sourcePath.parent.name} via `gaia dev fuse`.",
            registry_path=registry_path,
        )
    if created_new_node:
        print(f"Created generic fusion node: {node_file}")
        append_skill_event(
            generic_id, "add", _get_contributor(),
            f"Created generic fusion node '{generic_id}' via `gaia dev fuse`.",
            registry_path=registry_path,
        )
    else:
        print(f"Updated generic fusion node: {node_file}")
    if prereqs:
        append_skill_event(
            generic_id, "fuse", _get_contributor(),
            f"Set prerequisites via `gaia dev fuse`: {', '.join(prereqs)}.",
            registry_path=registry_path,
        )

    # ── 2) If a named capstone is specified, write the suite manifest and
    #       stamp the named-capstone's frontmatter suiteRef / genericSkillRef.
    if capstone_id:
        named_dir = Path(named_skills_dir(registry_path))
        capstone_file = _find_named_file(named_dir, capstone_id)
        if not capstone_file:
            # Preflight should have caught this; guard defensively.
            print(f"Error: Named capstone '{capstone_id}' not found after preflight.", file=sys.stderr)
            sys.exit(1)
        cap_meta, cap_body = _parse_md(capstone_file)
        cap_changes = []
        if cap_meta.get("genericSkillRef") != generic_id:
            cap_meta["genericSkillRef"] = generic_id
            cap_changes.append(f"genericSkillRef={generic_id}")
        if not cap_meta.get("suiteRef"):
            # Only stamp suiteRef on first assignment. capstone_id is always
            # this same file's own id, so overwriting an existing value here
            # would clobber a meaningful parent-suite pointer (e.g.
            # mattpocock/engineering -> mattpocock/skills) with a
            # self-reference every time an existing suite capstone is
            # re-fused to add new components.
            cap_meta["suiteRef"] = capstone_id
            cap_changes.append(f"suiteRef={capstone_id}")
        if components:
            existing_comps = list(cap_meta.get("suiteComponents") or [])
            merged = list(existing_comps)
            for c in components:
                if c not in merged:
                    merged.append(c)
            if merged != existing_comps:
                cap_meta["suiteComponents"] = merged
                cap_changes.append(f"suiteComponents+={[c for c in components if c not in existing_comps]}")
        if cap_changes:
            cap_meta["updatedAt"] = datetime.date.today().isoformat()
            _write_md(capstone_file, cap_meta, cap_body)
            print(f"Updated capstone frontmatter: {capstone_file}")
            append_skill_event(
                capstone_id, "suite_ref_set", _get_contributor(),
                f"Updated via `gaia dev fuse`: {', '.join(cap_changes)}.",
                registry_path=registry_path,
            )

        # 3) Write the suite manifest.
        manifest_file, created_new_manifest = _upsert_suite_manifest(
            registry_path, capstone_id, components,
            name, description,
        )
        if created_new_manifest:
            print(f"Created suite manifest: {manifest_file}")
        else:
            print(f"Updated suite manifest: {manifest_file}")

    # ── 4) Regenerate docs unless --no-build.
    if not getattr(args, "no_build", False):
        print("Regenerating registry and documentation...")
        _run_docs_build(registry_path)
    else:
        print("Skipping documentation rebuild as requested (--no-build).")
