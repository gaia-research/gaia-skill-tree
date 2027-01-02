"""``gaia dev move-evidence``: correct the address of one evidence row in place (#2837).

An author moves or renames a file and the evidence row still names the old place.
``gaia dev evidence --index`` keeps a row's ``source``, and removing and re-adding
the row loses its date. This verb changes the ``source`` of exactly one row and
nothing else in it, and logs both addresses in the timeline.

It never changes a score. META.md counts rows of one type at one address once, so an
address can matter: moving a row onto, or away from, another row's address could add
or drop a source. The command works out every named skill's Trust Magnitude and grade
for the new address first, and refuses, before writing, when any of them would differ.
"""

from __future__ import annotations

import argparse
import datetime
import json
from pathlib import Path
from urllib.parse import urlsplit

from gaia_cli.commands.dev.evidence import _restampAfter, _restampSnapshot
from gaia_cli.commands.dev.helpers import (
    _add_build_flags,
    _add_restamp_flag,
    _fail_dev_preflight,
    _find_named_file,
    _get_contributor,
    _parse_md,
    _preflight_url,
    _run_dev_preflights,
    _run_docs_build,
    _write_md,
    preflightNamedSkillMutable,
)
from gaia_cli.evidence import evidenceDedupKey, evidenceTypeOf
from gaia_cli.registry import named_skills_dir, registry_nodes_dir
from gaia_cli.timeline import append_skill_event


def configureMoveEvidence(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("skill_id", help="Skill ID (bare id = generic; contributor/skill = named)")
    parser.add_argument("--from", dest="oldSource", required=True, metavar="URL",
                        help="The row's address today, exactly as recorded")
    parser.add_argument("--to", dest="newSource", required=True, metavar="URL",
                        help="The address of the same source now")
    parser.add_argument("--type", dest="evidenceType", metavar="TYPE",
                        help="Evidence type of the row, when rows of several types share the address")
    parser.add_argument("--notes", required=True, help="Why the address changed (for example the upstream commit)")
    parser.add_argument("--dry-run", dest="dryRun", action="store_true", help="Run every check and write nothing")
    _add_build_flags(parser, "moving evidence")
    _add_restamp_flag(parser)


def _origin(url: str) -> tuple[str, ...]:
    """The repository of a GitHub address, otherwise its site."""
    parts = urlsplit(url.lower())
    host = parts.netloc.removeprefix("www.")
    return (host, *parts.path.strip("/").split("/")[:2]) if host == "github.com" else (host,)


def _findNode(registryPath: str, skillId: str) -> Path | None:
    for path in sorted(Path(registry_nodes_dir(registryPath)).glob("**/*.json")):
        try:
            if json.loads(path.read_text(encoding="utf-8")).get("id") == skillId:
                return path
        except json.JSONDecodeError:
            continue
    return None


def _matchingRow(skillId: str, rows: list, source: str, evidenceType: str | None) -> int:
    """The position of the one row at ``source``, or a refusal that says how to name it."""
    at = [n for n, row in enumerate(rows) if isinstance(row, dict) and row.get("source") == source]
    if evidenceType is not None:
        wanted = evidenceTypeOf({"type": evidenceType})
        at = [n for n in at if evidenceTypeOf(rows[n]) == wanted]
    if len(at) == 1:
        return at[0]
    if not at:
        _fail_dev_preflight(
            f"{skillId} has no evidence row at {source}" + (f" of type {evidenceType}." if evidenceType else "."),
            fix="Pass --from exactly as the record has it.",
        )
    found = ", ".join(f"#{n} {rows[n].get('type') or 'untyped'}" for n in at)
    _fail_dev_preflight(
        f"{skillId} has {len(at)} evidence rows at {source} ({found}); one is needed.",
        fix="Pass --type to name the row, and run the command once per row."
        if len({evidenceTypeOf(rows[n]) for n in at}) == len(at)
        else "Rows of one type at one address count once. Remove the duplicate with `gaia dev rm-evidence --index` first.",
    )
    raise AssertionError("unreachable")


def _scoreChanges(registryPath: str, skillId: str, index: int, newSource: str) -> list[str]:
    """Named skills whose score or grade the new address would change, worked out in memory."""
    from gaia_cli.registryMaps import buildMergedSkillMap
    from gaia_cli.trustRestamp import _fingerprints

    skillMap = buildMergedSkillMap(registryPath)
    before, unknownBefore = _fingerprints(skillMap)
    if skillId not in skillMap:  # a record that is not `status: named` has no score
        return []
    skillMap[skillId]["evidence"][index]["source"] = newSource
    after, unknownAfter = _fingerprints(skillMap)
    changes = [
        f"{sid}: {before[sid].tm:.2f} {before[sid].grade} -> {after[sid].tm:.2f} {after[sid].grade}"
        for sid in sorted(before.keys() & after.keys())
        if (before[sid].tm, before[sid].grade) != (after[sid].tm, after[sid].grade)
    ]
    return changes + [f"{sid}: cannot be scored" for sid in sorted(set(unknownBefore) ^ set(unknownAfter))]


def _checkMove(args, skillId: str, record: dict, index: int) -> None:
    from gaia_cli.liveUsage import liveUsageRequired, passesLiveUsageGate

    rows = record["evidence"]
    moved = {**rows[index], "source": args.newSource}
    others = [row for n, row in enumerate(rows) if n != index and isinstance(row, dict)]
    if any(evidenceDedupKey(row) == evidenceDedupKey(moved) for row in others):
        _fail_dev_preflight(
            f"{skillId} already has a row of this type at {args.newSource}; the two would count as one source.",
            fix="Check whether the old row is a duplicate. This command does not merge rows.",
        )
    after = {**record, "evidence": [moved if n == index else row for n, row in enumerate(rows)]}
    if liveUsageRequired(record.get("level")) and passesLiveUsageGate(record) and not passesLiveUsageGate(after):
        _fail_dev_preflight(f"{skillId} is {record['level']} and the new address would leave it no live-usage evidence.")
    changes = _scoreChanges(args.registry, skillId, index, args.newSource)
    if changes:
        _fail_dev_preflight(
            f"The new address would change {len(changes)} score(s): {'; '.join(changes[:5])}.",
            fix="A move keeps every score. A change that moves one is an evidence decision: use evidence / rm-evidence.",
        )


def moveEvidenceCommand(args) -> int:
    registryPath = args.registry
    skillId = args.skill_id.lstrip("/")
    notes = args.notes.strip()

    def checkArguments() -> None:
        _preflight_url(args.newSource, "--to")
        if any(ch.isspace() for ch in args.newSource) or not args.newSource:
            _fail_dev_preflight("--to must be one address without spaces.")
        if args.newSource == args.oldSource:
            _fail_dev_preflight("--from and --to are the same address.")
        if not notes:
            _fail_dev_preflight("--notes must say why the address changed.")

    _run_dev_preflights([checkArguments])
    named = "/" in skillId
    path = _find_named_file(Path(named_skills_dir(registryPath)), skillId) if named else _findNode(registryPath, skillId)
    if not path:
        _fail_dev_preflight(f"Skill '{skillId}' not found.")
    if named:
        _run_dev_preflights([lambda: preflightNamedSkillMutable(registryPath, skillId)])
        record, body = _parse_md(path)
    else:
        record, body = json.loads(path.read_text(encoding="utf-8")), None
    index = _matchingRow(skillId, record.get("evidence") or [], args.oldSource, args.evidenceType)
    _run_dev_preflights([lambda: _checkMove(args, skillId, record, index)])

    row = record["evidence"][index]
    label = f"evidence #{index} ({row.get('type') or 'untyped'}) of {skillId}"
    if _origin(args.oldSource) != _origin(args.newSource):
        print("Note: the new address is in another repository or on another site. Move the row only if it is the same source.")
    if args.dryRun:
        print(f"[dry-run] Would move {label}\n  from {args.oldSource}\n  to   {args.newSource}\nNo score changes. Nothing was written.")
        return 0

    restampBefore = _restampSnapshot(args)
    row["source"] = args.newSource
    record["updatedAt"] = datetime.date.today().isoformat()
    if named:
        _write_md(path, record, body)
    else:
        path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    append_skill_event(
        skillId,
        "evidence_graded",
        _get_contributor(),
        f"Moved evidence #{index} from {args.oldSource} to {args.newSource}; changed source only. {notes}",
        registry_path=registryPath,
    )
    print(f"Moved {label}\n  from {args.oldSource}\n  to   {args.newSource}")
    _restampAfter(args, restampBefore, "gaia dev move-evidence", skillId)
    if getattr(args, "no_build", False):
        print("Skipping documentation rebuild as requested (--no-build).")
    else:
        print("Regenerating registry and documentation...")
        _run_docs_build(registryPath)
    return 0
