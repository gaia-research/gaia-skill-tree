#!/usr/bin/env python3
"""Re-key an Arbor expansions JSONL from renamed named-skill ids to their current ids.

Skill Heaven's `packages/core/scripts/filter-expansions.ts` skips every id it does
not find in the named projection, so a raw expansions file still keyed by a
renamed skill's old id silently loses that skill's phrases on refresh. Run this
first and pass its output to `filter-expansions.ts --in`.

The old -> current map is the named index's `aliases` (built from `rename`
timeline events by `gaia_cli.identityAliases.buildAliases`, published by
`generateNamedIndex.py`). Nothing else is a source of truth for renames.

Only each row's `id` changes; every other field and phrase is kept byte for
byte. Rows whose id is not an old id are copied verbatim. The script refuses to
write when a re-keyed row would share its id with another row (an old id and its
new id both have rows), and it never writes inside `registry/`.

    python scripts/rekeyArborExpansions.py \\
        --in registry/arbor/retrieval/expansions.raw.jsonl \\
        --out /tmp/expansions.rekeyed.jsonl \\
        --projection /path/to/fresh/named-skills.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULTPROJECTION = ROOT / "docs" / "graph" / "named" / "index.json"


class RekeyError(Exception):
    """A condition under which no re-keyed file may be written."""


def loadAliases(projectionPath: Path) -> dict[str, str]:
    """The `aliases` map of a named projection (`named-skills.json` or its docs mirror)."""
    projection = json.loads(projectionPath.read_text(encoding="utf-8"))
    if not isinstance(projection, dict):
        raise RekeyError(f"not a JSON object: {projectionPath}")
    aliases = projection.get("aliases") or {}
    if not isinstance(aliases, dict) or not all(
        isinstance(key, str) and isinstance(value, str) for key, value in aliases.items()
    ):
        raise RekeyError(f"`aliases` in {projectionPath} is not a map of id -> id")
    return aliases


def currentId(skillId: str, aliases: dict[str, str]) -> str:
    """Follow the alias chain from `skillId` to an id that is not itself an old id."""
    seen = [skillId]
    while seen[-1] in aliases:
        target = aliases[seen[-1]]
        if target in seen:
            raise RekeyError("alias cycle: " + " -> ".join(seen + [target]))
        seen.append(target)
    return seen[-1]


def rekeyLines(lines: list[str], aliases: dict[str, str]) -> tuple[list[str], list[dict]]:
    """Return the re-keyed lines and one record per re-keyed row.

    Raises RekeyError on a malformed row or when two rows would share an id after
    re-keying and at least one of them was re-keyed.
    """
    output: list[str] = []
    moved: list[dict] = []
    owners: dict[str, list[str]] = {}
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise RekeyError(f"line {number}: not JSON ({exc.msg})") from exc
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            raise RekeyError(f"line {number}: row has no string `id`")
        oldId = row["id"]
        newId = currentId(oldId, aliases)
        owners.setdefault(newId, []).append(oldId)
        if newId == oldId:
            output.append(line)
            continue
        row["id"] = newId
        output.append(json.dumps(row, separators=(",", ":"), ensure_ascii=False))
        phrases = row.get("expansions")
        moved.append({"from": oldId, "to": newId,
                      "phrases": len(phrases) if isinstance(phrases, list) else 0})
    collisions = {
        newId: sources for newId, sources in owners.items()
        if len(sources) > 1 and any(source != newId for source in sources)
    }
    if collisions:
        detail = "; ".join(f"{newId} <- {', '.join(sources)}" for newId, sources in sorted(collisions.items()))
        raise RekeyError(
            "collision: an old id and its current id both have rows, so re-keying would "
            f"duplicate them ({detail}). Resolve which phrases to keep before refreshing."
        )
    return output, moved


def isInside(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--in", dest="source", type=Path, required=True,
                        help="Raw expansions JSONL (for example registry/arbor/retrieval/expansions.raw.jsonl)")
    parser.add_argument("--out", type=Path, required=True,
                        help="Where to write the re-keyed copy (outside registry/)")
    parser.add_argument("--projection", type=Path, default=DEFAULTPROJECTION,
                        help="Named projection carrying `aliases` (default: docs/graph/named/index.json)")
    args = parser.parse_args(argv)
    try:
        if isInside(args.out, ROOT / "registry") or (args.out.exists() and args.out.resolve() == args.source.resolve()):
            raise RekeyError(f"refusing to write {args.out}: registry data is read-only here; "
                             "write the re-keyed copy to a scratch path")
        aliases = loadAliases(args.projection)
        lines = args.source.read_text(encoding="utf-8").split("\n")
        output, moved = rekeyLines(lines, aliases)
    except (RekeyError, OSError, ValueError) as exc:
        print(f"rekeyArborExpansions: {exc}", file=sys.stderr)
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("".join(line + "\n" for line in output), encoding="utf-8")
    print(f"Aliases: {len(aliases)} from {args.projection}")
    for item in moved:
        print(f"  {item['from']} -> {item['to']} ({item['phrases']} phrase(s))")
    phraseCount = sum(item["phrases"] for item in moved)
    print(f"Re-keyed {len(moved)} row(s), {phraseCount} phrase(s); "
          f"{len(output) - len(moved)} row(s) unchanged. Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
