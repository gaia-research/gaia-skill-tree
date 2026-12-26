import sys
import datetime
from pathlib import Path

from gaia_cli.registry import named_skills_dir
from gaia_cli.timeline import append_skill_event, get_utc_now_iso
from gaia_cli.commands.dev.helpers import (
    _find_named_file,
    _parse_md,
    _write_md,
    _replace_section,
    _get_contributor,
    _run_docs_build,
    _run_dev_preflights,
    _preflight_named_status_identity,
    _fail_dev_preflight,
    preflightNamedSkillMutable,
    preflightSuiteComponents,
    preflightGithubLink,
    preflightDocsLink,
    preflightInstallableLinks,
    preflightStarBarLinkRemoval,
    parseCommaSeparatedIds,
)


def _preflight_no_manual_origin(args) -> None:
    """Origin is automatic (META §4.1); refuse a manual flag."""
    if getattr(args, "origin", None) is None:
        return
    from gaia_cli.commands.dev.helpers import _fail_dev_preflight

    _fail_dev_preflight(
        "--origin is retired: Origin is automatic. Each generic bucket's Origin is its "
        "highest-merit eligible named implementation (published 2★ or above; "
        "published level, then Trust Magnitude). All ties at the top hold it; "
        "a bucket without an eligible implementation has no Origin. Nothing was written.",
        fix=(
            "Change the skill's merit instead (evidence via `gaia dev evidence`, level via "
            "`gaia dev calibrate`), then run `gaia dev docs`; the build derives Origin. "
            "See META.md §4.1 and src/gaia_cli/origin.py."
        ),
    )


# Every update-named option that changes the record beyond links.docs. A test reads
# the parser, so an option that is missing here fails there.
recordChangeArgs = (
    "status", "description", "name", "title", "catalog_ref", "generic_ref", "suite_components",
    "suite_ref", "installation_file", "origin", "github_link", "installable",
)


def isDocsLinkOnly(args) -> bool:
    """True for the one edit that may proceed past another record's damaged body (#2608).

    It changes links.docs alone and ``--no-build`` was typed, so it recalculates no
    trust, touches no suite or status field, and needs no other record's body.
    """
    return (
        getattr(args, "docs_link", None) is not None
        and getattr(args, "no_build", False) is True
        and getattr(args, "noBuildTyped", False) is True
        and all(getattr(args, name, None) is None for name in recordChangeArgs)
    )


def meta_update_named_command(args):
    registry_path = args.registry
    skill_id = args.skill_id.lstrip("/")

    named_dir = Path(named_skills_dir(registry_path))
    target_file = _find_named_file(named_dir, skill_id)

    if not target_file:
        print(f"Error: Named skill '{skill_id}' not found.")
        sys.exit(1)

    meta, body = _parse_md(target_file)
    prior_status = meta.get("status")
    changed = False
    status_promoted_to_named = False
    description = getattr(args, "description", None)
    if description is not None:
        description = description.strip()

    def check_description():
        if description is not None and len(description) < 10:
            _fail_dev_preflight(
                "--description must be at least 10 characters (named skill schema requirement).",
                fix="Provide a fuller description or omit --description.",
            )

    docsLinkOnly = isDocsLinkOnly(args)
    _run_dev_preflights([
        lambda: preflightNamedSkillMutable(registry_path, skill_id, isolateUnrelatedBodies=docsLinkOnly),
        lambda: _preflight_no_manual_origin(args),
        lambda: _preflight_named_status_identity(skill_id, meta, args),
        check_description,
        lambda: preflightSuiteComponents(registry_path, getattr(args, "suite_components", None)),
        lambda: preflightGithubLink(getattr(args, "github_link", None)),
        lambda: preflightDocsLink(registry_path, getattr(args, "docs_link", None)),
        lambda: preflightInstallableLinks(getattr(args, "installable", None), getattr(args, "github_link", None)),
        lambda: preflightStarBarLinkRemoval(skill_id, meta, getattr(args, "installable", None),
                                            getattr(args, "github_link", None)),
    ])

    if getattr(args, "status", None):
        new_status = args.status
        if prior_status != "named" and new_status == "named":
            status_promoted_to_named = True
        meta["status"] = new_status
        changed = True

    if getattr(args, "name", None):
        meta["name"] = args.name
        changed = True

    description_changed = description is not None and description != meta.get("description")
    if description_changed:
        meta["description"] = description
        changed = True

    if getattr(args, "title", None):
        meta["title"] = args.title
        changed = True

    if getattr(args, "catalog_ref", None):
        meta["catalogRef"] = args.catalog_ref
        changed = True

    if getattr(args, "generic_ref", None):
        meta["genericSkillRef"] = args.generic_ref
        changed = True

    if getattr(args, "suite_components", None):
        meta["suiteComponents"] = parseCommaSeparatedIds(args.suite_components, "suite component")
        changed = True

    if getattr(args, "suite_ref", None):
        meta["suiteRef"] = args.suite_ref
        changed = True

    if getattr(args, "installation_file", None):
        install_path = Path(args.installation_file)
        if not install_path.exists():
            print(f"Error: Installation file '{install_path}' not found.")
            sys.exit(1)
        new_content = install_path.read_text(encoding="utf-8").strip()
        body = _replace_section(body, "Installation", new_content)
        changed = True

    if getattr(args, "github_link", None) is not None:
        if args.github_link == "":
            # Empty string is an explicit clear.
            if "links" in meta and "github" in meta["links"]:
                del meta["links"]["github"]
                if not meta["links"]:
                    del meta["links"]
                changed = True
        else:
            meta.setdefault("links", {})["github"] = args.github_link
            changed = True

    # links.docs: documentation or landing page URL (provenance only; the
    # installer reads links.github alone). Empty string is an explicit clear.
    docsLink = getattr(args, "docs_link", None)
    docsChanged = False
    if docsLink is not None:
        links = meta.get("links") if isinstance(meta.get("links"), dict) else None
        if docsLink == "":
            if links is not None and "docs" in links:
                del links["docs"]
                if not links:
                    del meta["links"]
                docsChanged = True
        elif (links or {}).get("docs") != docsLink:
            meta.setdefault("links", {})["docs"] = docsLink
            docsChanged = True
        changed = changed or docsChanged

    installable_val = getattr(args, "installable", None)
    installableChanged = False
    installableValueChanged = False
    droppedGithubLink = None
    if installable_val is not None:
        target_val = (installable_val.lower() == "true")
        if meta.get("installable") != target_val:
            meta["installable"] = target_val
            changed = True
            installableChanged = True
            installableValueChanged = True
        # Registry-only (CONTRIBUTING.md §12) drops only the installer-read
        # links.github; provenance links (docs, agentskills, canonicalRepo)
        # stay so the record still points at its source (#2593). Applied on
        # every `--installable false`, even when the flag was already false,
        # so a link added later by --github-link is removed too.
        links = meta.get("links")
        if not target_val and isinstance(links, dict) and "github" in links:
            droppedGithubLink = links.pop("github")
            if not links:
                meta.pop("links")
            changed = True
            installableChanged = True

    notesText = (getattr(args, "notes", None) or "").strip()
    notesSuffix = f" {notesText}" if notesText else ""

    if changed:
        meta["updatedAt"] = datetime.date.today().isoformat()
        docsDetail = ("Cleared documentation link (links.docs)." if docsLink == ""
                      else f"Set documentation link (links.docs) to {docsLink}.")
        if docsChanged and docsLinkOnly:
            # This record is already locked and proven mutable. Keep the link
            # and its audit note in one write. The general timeline helper
            # intentionally rechecks the whole registry and may need a lookup.
            event = {"timestamp": get_utc_now_iso(), "action": "note", "details": docsDetail + notesSuffix}
            actor = _get_contributor()
            if actor:
                event["contributor"] = actor
            meta.setdefault("timeline", []).append(event)
        _write_md(target_file, meta, body)
        print(f"Updated named skill frontmatter: {target_file}")

        # Record timeline events for mutations that affect suite topology or content.
        registry_path = args.registry
        contributor = _get_contributor()

        if status_promoted_to_named:
            append_skill_event(
                skill_id,
                "name",
                contributor,
                f"Promoted from {prior_status or 'unknown'} to named." + notesSuffix,
                registry_path=registry_path,
            )
        if description_changed:
            append_skill_event(
                skill_id,
                "note",
                contributor,
                "Updated the named skill description." + notesSuffix,
                registry_path=registry_path,
            )
        if getattr(args, "suite_ref", None):
            append_skill_event(
                skill_id,
                "suite_ref_set",
                contributor,
                f"Set suiteRef to {args.suite_ref}" + notesSuffix,
                registry_path=registry_path,
            )
        if getattr(args, "installation_file", None):
            append_skill_event(
                skill_id,
                "installation_updated",
                contributor,
                f"Replaced ## Installation section from {args.installation_file}" + notesSuffix,
                registry_path=registry_path,
            )
        if getattr(args, "github_link", None) is not None:
            if args.github_link == "":
                append_skill_event(
                    skill_id,
                    "note",
                    contributor,
                    "Cleared GitHub link." + notesSuffix,
                    registry_path=registry_path,
                )
            else:
                append_skill_event(
                    skill_id,
                    "note",
                    contributor,
                    f"Updated GitHub link to {args.github_link}" + notesSuffix,
                    registry_path=registry_path,
                )
        if docsChanged and not docsLinkOnly:
            append_skill_event(
                skill_id,
                "note",
                contributor,
                docsDetail + notesSuffix,
                registry_path=registry_path,
            )
        if installableChanged:
            installableDetail = (f"Set installable to {args.installable}" if installableValueChanged
                                 else f"installable was already {args.installable}")
            if droppedGithubLink:
                installableDetail += (
                    f". Removed links.github {droppedGithubLink} (registry-only records carry no "
                    "installer link); other links are kept."
                )
            append_skill_event(
                skill_id,
                "note",
                contributor,
                installableDetail + notesSuffix,
                registry_path=registry_path,
            )

        if not getattr(args, "no_build", False):
            print("Regenerating registry and documentation...")
            _run_docs_build(args.registry)
        else:
            print("Skipping documentation rebuild as requested (--no-build).")
    else:
        print("No changes specified.")
