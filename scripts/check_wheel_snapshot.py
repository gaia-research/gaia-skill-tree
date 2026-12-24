#!/usr/bin/env python3
"""Refuse a gaia-cli wheel whose bundled registry snapshot is missing, empty or mixed (#2710).

The snapshot under ``src/gaia_cli/data/registry/`` is gitignored, so a wheel built
from a clean checkout has none unless ``publish-pypi.yml`` injects it. The index
(``named-skills.json``) comes from a release asset and the records (``named/``) from
the checkout. If they are from different releases, the wheel ships records that
``gaia skills search`` cannot find, so both sides must list the same skills.

Usage: python scripts/check_wheel_snapshot.py dist/*.whl
"""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

ROOT = "gaia_cli/data/registry/"
REQUIRED = ("gaia.json", "named-skills.json")


def _indexedIds(node: object) -> set[str]:
    """Every named-skill id (``contributor/name``) anywhere in the index."""
    if isinstance(node, dict):
        ids = {node["id"]} if isinstance(node.get("id"), str) and "/" in node["id"] else set()
        return ids.union(*(_indexedIds(value) for value in node.values()))
    if isinstance(node, list):
        return set().union(*(_indexedIds(value) for value in node))
    return set()


def snapshotProblems(wheel: str | Path) -> list[str]:
    """Return why ``wheel`` must not be published; an empty list means it is fine."""
    with zipfile.ZipFile(wheel) as archive:
        names = set(archive.namelist())
        missing = [name for name in REQUIRED if ROOT + name not in names]
        if missing:
            return [f"missing {', '.join(ROOT + name for name in missing)}"]
        try:
            graph, index = (json.loads(archive.read(ROOT + name)) for name in REQUIRED)
        except ValueError as error:
            return [f"unreadable snapshot JSON: {error}"]

    prefix = ROOT + "named/"
    records = {name[len(prefix):-3] for name in names if name.startswith(prefix) and name.endswith(".md")}
    indexed = _indexedIds(index)
    problems = []
    if not graph:
        problems.append("gaia.json is empty")
    if not indexed:
        problems.append("named-skills.json lists no skills")
    for label, ids in (
        ("records missing from named-skills.json", records - indexed),
        ("indexed skills with no record", indexed - records),
    ):
        if ids:
            sample = ", ".join(sorted(ids)[:5])
            problems.append(f"{len(ids)} {label} (for example {sample}); build from the release tag")
    return problems


def main(argv: list[str]) -> int:
    if not argv:
        print("::error::no wheel given")
        return 1
    failed = False
    for wheel in argv:
        problems = snapshotProblems(wheel)
        failed = failed or bool(problems)
        for problem in problems:
            print(f"::error::{wheel}: {problem}")
        if not problems:
            print(f"Wheel snapshot check passed: {wheel}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
