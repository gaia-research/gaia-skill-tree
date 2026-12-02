import sys
import datetime
import json
from pathlib import Path

from gaia_cli.registry import named_skills_dir, registry_nodes_dir
from gaia_cli.timeline import append_skill_event
from gaia_cli.commands.dev.helpers import (
    _find_named_file,
    _parse_md,
    _write_md,
    _confirm_destructive,
    _get_contributor,
    _run_docs_build,
    _run_dev_preflights,
    preflightAddCommand,
    preflightLinkCommand,
    preflightRemoveCommand,
    preflightRemoveNamedCommand,
    preflightReclassifyCommand,
    parseCommaSeparatedIds,
)


def meta_build_command(args):
    """Explicitly rebuild registry artifacts and documentation."""
    print("Regenerating registry and documentation...")
    _run_docs_build(args.registry)
    print("Build complete.")


def meta_add_command(args):
    _run_dev_preflights([
        lambda: preflightAddCommand(args),
    ])
    registry_path = args.registry
    skill_name = args.name
    skill_id = args.id or skill_name.lower().replace(" ", "-")

    if getattr(args, "named", False):
        contributor = getattr(args, "contributor", "gaiabot")
        dest_dir = Path(named_skills_dir(registry_path)) / contributor
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_file = dest_dir / f"{skill_id}.md"

        desc = (getattr(args, "description", None) or "").strip()
        if len(desc) < 10:
            print(
                "Error: --description must be at least 10 characters (schema requirement)."
            )
            sys.exit(1)

        meta = {
            "id": f"{contributor}/{skill_id}",
            "name": skill_name,
            "contributor": contributor,
            "origin": False,
            "genericSkillRef": getattr(args, "generic_ref", "unknown"),
            "status": getattr(args, "status", None) or "named",
            "level": getattr(args, "level", None) or "2★",
            "description": desc,
            "createdAt": datetime.date.today().isoformat(),
            "updatedAt": datetime.date.today().isoformat(),
        }

        # Apply --title if provided
        title = getattr(args, "title", None)
        if title:
            meta["title"] = title

        # Apply --extra-fields for named skills (links, tags, catalogRef, etc.; origin is automatic)
        if getattr(args, "extra_fields", None):
            try:
                extra = json.loads(args.extra_fields)
                if isinstance(extra, dict):
                    meta.update({k: v for k, v in extra.items() if v is not None and k != "origin"})
                else:
                    print("Warning: --extra-fields must be a JSON object. Skipping.")
            except json.JSONDecodeError:
                print("Warning: Could not parse extra-fields JSON. Skipping.")

        body = "\n\n## Installation\nAdd installation instructions here.\n"
        _write_md(dest_file, meta, body)
        print(f"Created named skill: {dest_file}")
        append_skill_event(
            f"{contributor}/{skill_id}",
            "add",
            _get_contributor(),
            f"Added named skill {contributor}/{skill_id}",
            registry_path=registry_path,
        )
    else:
        skill_type = getattr(args, "type", "basic")
        dest_dir = Path(registry_nodes_dir(registry_path)) / skill_type
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_file = dest_dir / f"{skill_id}.json"

        desc = (getattr(args, "description", None) or "").strip()
        if len(desc) < 10:
            print(
                "Error: --description must be at least 10 characters (schema requirement)."
            )
            sys.exit(1)

        # Generic skill refs are rank-less — no level/demerits. They keep an
        # (optional) evidence pool inherited by their named implementations.
        data = {
            "id": skill_id,
            "name": skill_name,
            "type": skill_type,
            "description": desc,
            "prerequisites": [],
            "derivatives": [],
            "evidence": [],
            "knownAgents": [],
            "status": "provisional",
            "createdAt": datetime.date.today().isoformat(),
            "updatedAt": datetime.date.today().isoformat(),
            "version": "0.1.0",
        }

        # Add any extra fields passed
        if getattr(args, "extra_fields", None):
            try:
                extra = json.loads(args.extra_fields)
                if isinstance(extra, dict):
                    data.update({k: v for k, v in extra.items() if v is not None})
                else:
                    print("Warning: --extra-fields must be a JSON object. Skipping.")
            except json.JSONDecodeError:
                print("Warning: Could not parse extra-fields JSON. Skipping.")

        with open(dest_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
        print(f"Created generic skill: {dest_file}")
        append_skill_event(
            skill_id,
            "add",
            _get_contributor(),
            f"Added generic skill {skill_id}",
            registry_path=registry_path,
        )

    if not getattr(args, "no_build", False):
        print("Regenerating registry and documentation...")
        _run_docs_build(args.registry)
    else:
        print("Skipping documentation rebuild as requested (--no-build).")


def _remove_named_skill(args) -> None:
    """Remove a named skill (contributor/slug): delete the .md, strip every
    suiteComponents / suite-manifest ``members`` reference, and log a
    timeline note on each affected parent suite.

    Named skills carry their own identity/evidence in frontmatter and have
    no dedicated removal verb -- this path closes that gap (Programmatic-
    First Policy / "close the gap" philosophy in src/gaia_cli/CLAUDE.md),
    reusing the reference-repointing pattern already established by
    ``_rename_named_skill`` (commands/dev/rename.py), but stripping the
    reference instead of repointing it.
    """
    registry_path = args.registry
    skill_id = args.skill_id.lstrip("/")
    reason = getattr(args, "reason", None) or "Removed from the registry."

    named_dir = Path(named_skills_dir(registry_path))
    named_file = _find_named_file(named_dir, skill_id)
    if named_file is None:
        print(f"Error: Named skill '{skill_id}' not found.")
        sys.exit(1)

    _confirm_destructive(
        f"Remove named skill '{skill_id}' and all references? This cannot be undone.",
        args,
    )

    named_file.unlink()
    print(f"Removed named skill file: {named_file}")

    timestamp = (
        datetime.datetime.now(datetime.timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )
    # No dedicated "component_removed" action exists in the timelineEvent
    # schema enum; upstream_deprecated is the closest sanctioned value and
    # `details` spells out that this was a full removal, not a freeze.
    parent_event = {
        "timestamp": timestamp,
        "action": "upstream_deprecated",
        "contributor": _get_contributor(),
        "details": (
            f"Component {skill_id} permanently removed (not frozen) from this "
            f"suite: {reason}"
        ),
    }

    # Strip suiteComponents references in sibling named files.
    for p in named_dir.glob("**/*.md"):
        pm, pb = _parse_md(p)
        comps = pm.get("suiteComponents")
        if isinstance(comps, list) and skill_id in comps:
            pm["suiteComponents"] = [c for c in comps if c != skill_id]
            pm.setdefault("timeline", [])
            pm["timeline"].append(dict(parent_event))
            pm["updatedAt"] = datetime.date.today().isoformat()
            _write_md(p, pm, pb)
            print(f"Removed suiteComponents reference in {p}")

    # Strip references from suite manifests (registry/suites/**/*.json):
    # flat id lists ("standalones", "components") and nested group members
    # ("suites"[].members).
    suites_dir = named_dir.parent / "suites"
    if suites_dir.exists():
        for p in suites_dir.glob("**/*.json"):
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            changed = False
            for key in ("standalones", "components"):
                lst = data.get(key)
                if isinstance(lst, list) and skill_id in lst:
                    data[key] = [x for x in lst if x != skill_id]
                    changed = True
            groups = data.get("suites")
            if isinstance(groups, list):
                for group in groups:
                    if not isinstance(group, dict):
                        continue
                    members = group.get("members")
                    if isinstance(members, list) and skill_id in members:
                        group["members"] = [m for m in members if m != skill_id]
                        changed = True
            if changed:
                p.write_text(
                    json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8",
                )
                print(f"Removed suite manifest reference in {p}")

    # Support pieces (registry/support/components.json) must name a skill they
    # support (HOLD-047): drop this id from shared pieces; sole-target pieces were
    # refused by preflightRemoveSupportTargets unless --with-support was passed.
    from gaia_cli.support import dropSupportTarget
    for message in dropSupportTarget(
        registry_path, skill_id, removeSole=bool(getattr(args, "with_support", False))
    ):
        print(message)

    if not getattr(args, "no_build", False):
        print("Regenerating registry and documentation...")
        _run_docs_build(args.registry)
    else:
        print("Skipping documentation rebuild as requested (--no-build).")

    print(f"Successfully removed named skill '{skill_id}'.")


def meta_remove_command(args):
    registry_path = args.registry
    skill_id = args.skill_id.lstrip("/")

    # Named skills (contributor/slug) live in registry/named/ and have their
    # own removal path -- the generic-node walk below only ever looks at
    # registry/nodes/, so it can never find (or safely remove) one.
    if "/" in skill_id:
        from gaia_cli.commands.dev.supportCmd import preflightRemoveSupportTargets
        _run_dev_preflights([
            lambda: preflightRemoveNamedCommand(args),
            lambda: preflightRemoveSupportTargets(args),
        ])
        _remove_named_skill(args)
        return

    _run_dev_preflights([
        lambda: preflightRemoveCommand(args),
    ])
    registry_path = args.registry
    skill_id = args.skill_id.lstrip("/")

    _confirm_destructive(
        f"Remove skill '{skill_id}' and all references? This cannot be undone.",
        args,
    )

    nodes_dir = Path(registry_nodes_dir(registry_path))
    node_file = None

    # ⚡ Bolt: Single pass read of all nodes
    all_nodes = []

    for p in nodes_dir.glob("**/*.json"):
        with open(p, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError:
                continue

        all_nodes.append((p, data))

        if data.get("id") == skill_id:
            node_file = p

    if not node_file:
        print(f"Error: Generic skill '{skill_id}' not found.")
        sys.exit(1)

    node_file.unlink()
    print(f"Removed generic skill file: {node_file}")

    # Remove references in other skills
    for p, data in all_nodes:
        # Skip processing node_file as it has been deleted
        if p.name == node_file.name and p.parent == node_file.parent:
            continue

        changed = False
        if "prerequisites" in data and skill_id in data["prerequisites"]:
            data["prerequisites"].remove(skill_id)
            changed = True
        if "derivatives" in data and skill_id in data["derivatives"]:
            data["derivatives"].remove(skill_id)
            changed = True

        if changed:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.write("\n")
            print(f"Removed references to {skill_id} in {p}")

    if not getattr(args, "no_build", False):
        print("Regenerating registry and documentation...")
        _run_docs_build(args.registry)
    else:
        print("Skipping documentation rebuild as requested (--no-build).")


def meta_link_command(args):
    _run_dev_preflights([
        lambda: preflightLinkCommand(args),
    ])
    registry_path = args.registry
    target_id = args.target.lstrip("/")
    prereqs = parseCommaSeparatedIds(args.prereqs, "prerequisite")

    nodes_dir = Path(registry_nodes_dir(registry_path))
    target_file = None

    for p in nodes_dir.glob("**/*.json"):
        with open(p, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
                if data.get("id") == target_id:
                    target_file = p
                    target_data = data
                    break
            except json.JSONDecodeError:
                continue

    if not target_file:
        print(f"Error: Target skill '{target_id}' not found.")
        sys.exit(1)

    with open(target_file, "r", encoding="utf-8") as f:
        target_data = json.load(f)

    if getattr(args, "reset", False):
        merged = prereqs
    else:
        merged = list(set(target_data.get("prerequisites", []) + prereqs))
    target_data["prerequisites"] = sorted(merged)
    target_data["updatedAt"] = datetime.date.today().isoformat()

    with open(target_file, "w", encoding="utf-8") as f:
        json.dump(target_data, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print(f"Updated prerequisites for {target_id}: {target_data['prerequisites']}")

    if not getattr(args, "no_build", False):
        print("Regenerating registry and documentation...")
        _run_docs_build(args.registry)
    else:
        print("Skipping documentation rebuild as requested (--no-build).")


def meta_reclassify_command(args):
    _run_dev_preflights([
        lambda: preflightReclassifyCommand(args),
    ])
    registry_path = args.registry
    skill_id = args.skill_id.lstrip("/")
    new_type = args.new_type

    nodes_dir = Path(registry_nodes_dir(registry_path))
    node_file = None
    skill_data = None

    for p in nodes_dir.glob("**/*.json"):
        with open(p, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
                if data.get("id") == skill_id:
                    node_file = p
                    skill_data = data
                    break
            except json.JSONDecodeError:
                continue

    if not node_file:
        print(f"Error: Skill '{skill_id}' not found.")
        sys.exit(1)

    old_type = skill_data.get("type", "basic")
    if old_type == new_type:
        print(f"Skill '{skill_id}' is already of type '{new_type}'.")
        return

    skill_data["type"] = new_type
    skill_data["updatedAt"] = datetime.date.today().isoformat()

    # Move file to the correct type directory
    new_dir = nodes_dir / new_type
    new_dir.mkdir(parents=True, exist_ok=True)
    new_file = new_dir / f"{skill_id}.json"

    with open(new_file, "w", encoding="utf-8") as f:
        json.dump(skill_data, f, indent=2, ensure_ascii=False)
        f.write("\n")

    node_file.unlink()
    print(
        f"Reclassified '{skill_id}' from {old_type} to {new_type} and moved to {new_file}"
    )

    append_skill_event(
        skill_id,
        "type_change",
        _get_contributor(),
        f"Reclassified from {old_type} to {new_type}",
        registry_path=registry_path,
    )

    if not getattr(args, "no_build", False):
        print("Regenerating registry and documentation...")
        _run_docs_build(args.registry)
    else:
        print("Skipping documentation rebuild as requested (--no-build).")
