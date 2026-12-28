#!/usr/bin/env python3
"""Record the sha256 of each named skill's installed SKILL.md, read from its author's repository.

The files live in other people's repositories and change when Gaia does not, so
the offline docs build cannot compute these. This script is the only step that
goes to the network; it writes registry/arbor/identity/skill-files.json, and the
docs build copies the hashes into docs/graph/arbor/identity.json.

    python scripts/refreshSkillFiles.py          # fetch and rewrite the record
    python scripts/refreshSkillFiles.py --check  # fetch, report, exit 1 on a difference

A failed fetch proves nothing, so the recorded hash stays. A 404 removes it. One
repository can move all its skills at once, but when many repositories lose files
together the fault is more likely ours or GitHub's, so nothing is written.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from gaia_cli.arbor import ArborError, fetchInstruction, managedPath, writeAtomic  # noqa: E402
from gaia_cli.arborIdentity import SKILL_FILES_SCHEMA, readSkillFiles  # noqa: E402
from installability import canonical_source_route  # noqa: E402

RECORD = ("registry", "arbor", "identity", "skill-files.json")
NAMED_MIRROR = ("docs", "graph", "named", "index.json")
WORKERS = 8
ATTEMPTS = 3
# Largest share of repositories that may lose a recorded file in one run.
MAX_LOST = 0.25


def skillFile(url: str) -> tuple[str, str, str] | None:
    """Repository, ref and path of the SKILL.md that `gaia install` takes for this link."""
    try:
        route = canonical_source_route(url)
    except ValueError:
        return None
    folder = route["installSubpath"]
    return f"{route['owner']}/{route['repo']}", route["ref"] or "HEAD", f"{folder}/SKILL.md" if folder else "SKILL.md"


def links(root: Path) -> dict[str, str]:
    index = json.loads(managedPath(root, *NAMED_MIRROR).read_bytes())
    skills = [skill for bucket in index["buckets"].values() for skill in bucket] + index["awaitingClassification"]
    found = {skill["id"]: (skill.get("links") or {}).get("github") for skill in skills}
    return {skillId: url for skillId, url in found.items() if url}


def fetchHash(target: tuple[str, str, str], fetch, pause: float) -> tuple[str, str | None]:
    """`available` with a hash, `missing` (the file is not there) or `failed` with the error."""
    error = ""
    for attempt in range(ATTEMPTS):
        if attempt:
            time.sleep(pause * attempt)
        try:
            data = fetch(*target)
        except (ArborError, OSError) as exc:
            error = str(exc)
            continue
        return ("missing", None) if data is None else ("available", hashlib.sha256(data).hexdigest())
    return "failed", error


def refresh(current: dict[str, str], recorded: dict[str, dict], fetch=fetchInstruction, pause: float = 2.0):
    """The new record, and one report line for everything a reader should know."""
    targets = {skillId: skillFile(url) for skillId, url in current.items()}
    wanted = sorted({target for target in targets.values() if target})
    with ThreadPoolExecutor(WORKERS) as pool:
        results = dict(zip(wanted, pool.map(lambda target: fetchHash(target, fetch, pause), wanted)))

    skills: dict[str, dict] = {}
    report: list[str] = []
    read: set[str] = set()
    lost: set[str] = set()
    for skillId, url in sorted(current.items()):
        held = recorded.get(skillId)
        if held is not None and held["sourceUrl"] != url:
            held = None
        target = targets[skillId]
        state, detail = results[target] if target else ("missing", None)
        if held is not None and target:
            read.add(target[0])
            if state != "available":
                lost.add(target[0])
        if state == "available":
            skills[skillId] = {"sourceUrl": url, "sha256": detail}
            if held is None:
                report.append(f"added    {skillId}")
            elif held["sha256"] != detail:
                report.append(f"changed  {skillId}")
            continue
        if state == "failed":
            report.append(f"failed   {skillId}: {detail}")
            if held is not None:
                skills[skillId] = held
        elif held is not None:
            report.append(f"gone     {skillId}")
    report += [f"dropped  {skillId}" for skillId in sorted(recorded.keys() - current.keys())]
    if read and len(lost) / len(read) > MAX_LOST:
        raise ValueError(f"{len(lost)} of {len(read)} repositories lost files or could not be read; nothing written")
    return skills, report


def main(argv: list[str] | None = None, root: Path = ROOT, fetch=fetchInstruction, pause: float = 2.0) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="report differences without writing")
    args = parser.parse_args(argv)
    path = managedPath(root, *RECORD)
    try:
        recorded = readSkillFiles(path.read_bytes()) if path.exists() else {}
        skills, report = refresh(links(root), recorded, fetch, pause)
    except (ArborError, OSError, ValueError, KeyError) as exc:
        print(f"skill files: {exc}", file=sys.stderr)
        return 1
    print("\n".join(report + [f"{len(skills)} skill files recorded"]))
    if skills == recorded:
        return 0
    if args.check:
        return 1
    document = {"schema": SKILL_FILES_SCHEMA, "skills": skills}
    path.parent.mkdir(parents=True, exist_ok=True)
    writeAtomic(path, (json.dumps(document, indent=2) + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
