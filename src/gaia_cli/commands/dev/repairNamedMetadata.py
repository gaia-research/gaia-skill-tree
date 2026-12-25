"""Verifier-gated, provenance-preserving repairs for legacy named frontmatter."""
from __future__ import annotations

from datetime import date
import json
from pathlib import Path
import re
import subprocess

from gaia_cli.commands.dev.helpers import (
    DevPreflightError,
    _add_build_flags,
    _fail_dev_preflight,
    _find_named_file,
    _get_contributor,
    _parse_md,
    _run_dev_preflights,
    _run_docs_build,
    _write_md,
    preflightGithubLink,
    preflightNamedSkillMutable,
)
from gaia_cli.registry import named_skills_dir, registry_schema_dir
from gaia_cli.timeline import get_utc_now_iso


def configureRepairNamedMetadata(devSub) -> None:
    parser = devSub.add_parser("repair-named-metadata", help="Repair known legacy named schema defects without inventing provenance")
    parser.add_argument("skill_id", help="Existing named skill ID")
    repair = parser.add_mutually_exclusive_group(required=True)
    repair.add_argument("--created-at-from", metavar="FULL_COMMIT_SHA",
                        help="Backfill missing createdAt from the verified Git introduction of this record")
    repair.add_argument("--normalize-evidence-tenure-key", action="store_true",
                        help="Rename a stored source_started_at key to sourceStartedAt without changing its value")
    repair.add_argument("--normalize-origin-url", action="store_true",
                        help="Set a legacy URL-valued origin to false, moving the URL to links.github when "
                             "that link is unset (Origin itself is derived by the build, META.md §4.1)")
    parser.add_argument("--dry-run", action="store_true", help="Verify and print the repair without writing the record")
    _add_build_flags(parser, "repairing")


def creationDate(path: Path, expectedCommit: str) -> str:
    """Only accept an exact, unambiguous Git introduction, following file moves."""
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", expectedCommit):
        raise ValueError("--created-at-from requires the full, lowercase Git commit SHA.")

    def git(*argv: str) -> str:
        return subprocess.run(["git", "-C", str(path.parent), *argv], check=True,
                              capture_output=True, text=True, timeout=30).stdout.strip()

    if git("rev-parse", "--is-shallow-repository") != "false":
        raise ValueError("Cannot establish createdAt in a shallow checkout; fetch full history first.")
    history = git("log", "--follow", "--diff-filter=A", "--format=%H%x09%aI", "--", path.name).splitlines()
    if len(history) != 1:
        raise ValueError("No unique first Git addition found for this record; createdAt was not inferred.")
    found, authoredAt = history[0].split("\t", 1)
    if found != expectedCommit:
        raise ValueError(f"Expected Git introduction {expectedCommit}, but the file history identifies {found}.")
    return date.fromisoformat(authoredAt[:10]).isoformat()


def installerLink(url: str) -> str | None:
    """Return ``url`` as an installer blob link, or None when it cannot be one.

    Drops a query or fragment, and turns a ``tree/`` directory view directly
    after owner/repo into ``blob/`` (the installer convention); nothing else
    in the path is rewritten.
    """
    candidate = re.split(r"[?#]", url, maxsplit=1)[0]
    candidate = re.sub(r"^(https://github\.com/[^/]+/[^/]+)/tree/", r"\1/blob/", candidate)
    try:
        preflightGithubLink(candidate)
    except DevPreflightError:
        return None
    return candidate


def normalizeOriginUrl(sid: str, meta: dict) -> str:
    """Retire a legacy URL in ``origin`` without assigning or erasing provenance.

    ``origin`` is a historical boolean; a URL there is source attribution in the
    wrong key. The URL moves to ``links.github`` only when the record is an
    installable non-suite skill with no installer link; otherwise the existing
    links are kept. The URL is always quoted in the timeline note, so the record never
    loses it.
    """
    legacy = meta.get("origin")
    if isinstance(legacy, bool):
        _fail_dev_preflight(
            f"{sid} already has a boolean origin; this repair never sets Origin.",
            fix="Origin is automatic (META.md §4.1): change merit with `gaia dev evidence` or "
                "`gaia dev calibrate`, then run `gaia dev docs`.",
        )
    if not isinstance(legacy, str) or not re.match(r"^https?://\S+$", legacy.strip()):
        _fail_dev_preflight(f"{sid} has no URL-valued origin to normalize (found {legacy!r}).")
    legacy = legacy.strip()
    links = meta.get("links")
    if links is not None and not isinstance(links, dict):
        _fail_dev_preflight(f"{sid} has a malformed links block; refusing to choose provenance.")
    current = (links or {}).get("github")
    if current:
        detail = (f"Retired legacy URL-valued origin {legacy}; origin set to false. "
                  f"links.github {current} kept unchanged.")
    elif meta.get("installable") is False:
        # Registry-only records carry no installer link (CONTRIBUTING.md §12).
        detail = (f"Retired legacy URL-valued origin {legacy}; origin set to false. "
                  "The record is registry-only, so no links.github was added.")
    elif meta.get("suiteComponents"):
        # A suite capstone installs through its components and needs no link of its own.
        detail = (f"Retired legacy URL-valued origin {legacy}; origin set to false. "
                  "The record is a suite capstone, so no links.github was added.")
    else:
        candidate = installerLink(legacy)
        if candidate is None:
            _fail_dev_preflight(
                f"{sid} origin URL {legacy!r} is not a GitHub blob/<branch>/<subpath> link, so it "
                "cannot become links.github.",
                fix=f"Set the installer link first with `gaia dev update-named {sid} --github-link "
                    "<https://github.com/<owner>/<repo>/blob/<branch>/<subpath>>`, or mark the record "
                    f"registry-only with `gaia dev update-named {sid} --installable false`, then rerun "
                    "this repair; the origin URL is kept in the timeline either way.",
            )
        if not isinstance(links, dict):
            meta["links"] = {}
        meta["links"]["github"] = candidate
        detail = (f"Moved legacy URL-valued origin {legacy} to links.github {candidate}; "
                  "origin set to false.")
    meta["origin"] = False
    return detail + " Current Origin is derived by the build (META.md §4.1)."


def repairNamedMetadataCommand(args) -> int:
    import jsonschema

    sid = args.skill_id.lstrip("/")
    namedDir = Path(named_skills_dir(args.registry)).resolve()
    target = _find_named_file(namedDir, sid)

    def repair():
        preflightNamedSkillMutable(args.registry, sid)
        if target is None or target != namedDir / f"{sid}.md" or not target.is_relative_to(namedDir) or target.resolve() != target:
            _fail_dev_preflight(f"No regular canonical named record for {sid!r}.")
        meta, body = _parse_md(target)
        if getattr(args, "normalize_origin_url", False):
            detail = normalizeOriginUrl(sid, meta)
        elif args.created_at_from is not None:
            if "createdAt" in meta:
                _fail_dev_preflight(f"{sid} already has createdAt; this command never overwrites it.")
            try:
                meta["createdAt"] = creationDate(target, args.created_at_from)
            except (ValueError, OSError, subprocess.SubprocessError) as error:
                _fail_dev_preflight(f"Cannot recover createdAt for {sid}: {error}")
            detail = f"Backfilled createdAt={meta['createdAt']} from Git introduction {args.created_at_from}."
        else:
            rows = [row for row in (meta.get("evidence") or [])
                    if isinstance(row, dict) and "source_started_at" in row]
            if not rows:
                _fail_dev_preflight(f"{sid} has no legacy source_started_at evidence key.")
            if any("sourceStartedAt" in row for row in rows):
                _fail_dev_preflight(f"{sid} has both tenure keys on an evidence row; refusing to choose provenance.")
            for row in rows:
                row["sourceStartedAt"] = row.pop("source_started_at")
            detail = f"Normalized source_started_at to sourceStartedAt on {len(rows)} evidence row(s); stored dates unchanged."

        timestamp = get_utc_now_iso()
        meta["updatedAt"] = timestamp[:10]
        meta.setdefault("timeline", []).append({"timestamp": timestamp, "action": "note",
                                                "contributor": _get_contributor(), "details": detail})
        schemaPath = Path(registry_schema_dir(args.registry)) / "namedSkill.schema.json"
        try:
            schema = json.loads(schemaPath.read_text(encoding="utf-8"))
            jsonschema.Draft7Validator(schema, format_checker=jsonschema.FormatChecker()).validate(meta)
        except (OSError, ValueError, jsonschema.ValidationError) as error:
            _fail_dev_preflight(f"Repaired record must satisfy the canonical named schema: {getattr(error, 'message', str(error))}")
        if args.dry_run:
            print(f"Would repair {sid}: {detail}")
            return
        _write_md(target, meta, body)
        print(f"Repaired {sid}: {detail}")

    _run_dev_preflights([repair])
    if not args.dry_run and not args.no_build:
        _run_docs_build(args.registry)
    return 0
