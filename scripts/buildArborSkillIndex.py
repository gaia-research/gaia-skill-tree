#!/usr/bin/env python3
"""Build, check, or plan the Tree-owned Arbor retrieval index offline."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from jsonschema import Draft7Validator, FormatChecker, ValidationError

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from gaia_cli.arbor import ArborError, managedPath  # noqa: E402
from gaia_cli.arborSkillIndex import (  # noqa: E402
    allProjectionSkills,
    buildSkillIndex,
    expansionFingerprint,
    expansionStatus,
    serializeSkillIndex,
)

ARTIFACT = "skill-index.json"
CLASS_P = "registry/named-skills.json"
NAMED_MIRROR = "docs/graph/named/index.json"
# The allowlist is the named metadata read by the V2 builder. In particular,
# evidence/clock fields and consumer-only policy must not enter this digest.
SKILL_FIELDS = (
    "id", "name", "title", "contributor", "genericSkillRef", "catalogRef",
    "description", "tags", "installable", "suiteComponents", "level",
    "overallTrustGrade", "trustMagnitude",
)


def _readObject(path: Path) -> dict:
    value = json.loads(path.read_bytes())
    if not isinstance(value, dict):
        raise ValueError(f"Not a JSON object: {path}")
    return value


def _loadInputs(root: Path, projectionPath: Path) -> tuple[dict, dict]:
    expansions = managedPath(root, "registry", "arbor", "retrieval", "expansions.json")
    return _readObject(projectionPath), _readObject(expansions)


def normalizeProjection(projection: dict) -> dict:
    """Project consumed fields, semantic classification, and one UTC as-of day."""
    buckets = projection.get("buckets")
    awaiting = projection.get("awaitingClassification")
    if not isinstance(buckets, dict) or not all(isinstance(b, list) for b in buckets.values()):
        raise ValueError("Named projection needs a buckets object of skill arrays")
    if not isinstance(awaiting, list):
        raise ValueError("Named projection needs an awaitingClassification array")
    bucketed = [skill for group in buckets.values() for skill in group]
    dates = []
    for skill in bucketed + awaiting:
        if not isinstance(skill, dict) or not isinstance(skill.get("id"), str):
            raise ValueError("Named projection has a skill without a string id")
        declared = skill.get("updatedAt")
        try:
            day = date.fromisoformat(declared)
            if day.isoformat() != declared:
                raise ValueError("Expected YYYY-MM-DD")
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{skill['id']}: expected a declared updatedAt (YYYY-MM-DD)") from exc
        dates.append(day)
    if not dates:
        raise ValueError("Named projection contains no skills")

    classified = {skill["id"] for skill in bucketed}
    normalized = {"asOf": max(dates).isoformat(), "buckets": {"classified": []},
                  "awaitingClassification": []}
    for skill in sorted(allProjectionSkills(projection), key=lambda row: row["id"]):
        row = {key: skill[key] for key in SKILL_FIELDS if key in skill}
        links = skill.get("links") or {}
        row["links"] = {key: links[key] for key in ("github", "installable") if key in links}
        group = normalized["buckets"]["classified"] if row["id"] in classified else normalized["awaitingClassification"]
        group.append(row)
    return normalized


def futureDatedSkills(projection: dict, today: date | None = None) -> list[str]:
    """Name every record whose updatedAt is later than today's UTC date.

    One such record would make `generatedAt` claim a future day. This is a
    validation only; it never changes the bytes.
    """
    today = today or datetime.now(timezone.utc).date()
    flagged = []
    for skill in allProjectionSkills(projection):
        declared = skill.get("updatedAt")
        if isinstance(declared, str) and date.fromisoformat(declared) > today:
            flagged.append(f"{skill['id']} (updatedAt {declared})")
    return sorted(flagged)


def expectedSkillIndexBytes(root: Path, projectionPath: Path) -> bytes:
    """Compute validated publication bytes without writes or ambient inputs."""
    projection, expansions = _loadInputs(root, projectionPath)
    normalized = normalizeProjection(projection)
    canonical = json.dumps(normalized, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=True, allow_nan=False).encode("utf-8")
    digest = "sha256:" + hashlib.sha256(canonical).hexdigest()
    payload = serializeSkillIndex(buildSkillIndex(
        normalized, expansions, sourceDigest=digest, sourceRevision=digest,
        generatedAt=normalized["asOf"] + "T00:00:00.000Z",
    ))
    schema = _readObject(managedPath(root, "registry", "arbor", "contracts", "skill-index.schema.json"))
    Draft7Validator.check_schema(schema)
    Draft7Validator(schema, format_checker=FormatChecker()).validate(json.loads(payload))
    return payload


def expansionPlan(projection: dict, expansions: dict) -> dict:
    """Report the same expansion states the publisher uses, without generation."""
    skills = sorted(allProjectionSkills(normalizeProjection(projection)), key=lambda row: row["id"])
    missing, stale = [], []
    current = 0
    for skill in skills:
        skillId = skill["id"]
        held = expansions.get(skillId)
        status = expansionStatus(skill, held)
        if status == "current":
            current += 1
            continue
        item = {"id": skillId, "fingerprint": expansionFingerprint(skill)}
        observed = held.get("expandedFrom") if isinstance(held, dict) else None
        if isinstance(observed, str):
            item["expandedFrom"] = observed
        (stale if status == "stale" else missing).append(item)
    orphaned = sorted(expansions.keys() - {skill["id"] for skill in skills})
    return {
        "counts": {"corpus": len(skills), "current": current, "missing": len(missing),
                   "stale": len(stale), "orphaned": len(orphaned)},
        "missing": missing,
        "stale": stale,
        "orphaned": orphaned,
    }


GENERATED_LABEL = "fresh generateNamedIndex.py candidate"


def generateCandidate(root: Path, out: Path) -> None:
    """Regenerate the named projection exactly as `gaia dev docs --check` does.

    No registry file is written (`--no-frontmatter-sync`) and nothing leaves the
    machine. The gitignored Class P cache is never trusted: an mtime comparison
    cannot see a deleted record, so the candidate is rebuilt from registry/named.
    """
    script = root / "scripts" / "generateNamedIndex.py"
    result = subprocess.run(
        [sys.executable, str(script), "--out", str(out), "--no-frontmatter-sync"],
        cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if result.returncode != 0 or not out.is_file():
        tail = "\n".join((result.stdout + result.stderr).strip().splitlines()[-6:])
        raise ValueError(f"generateNamedIndex.py failed (rc={result.returncode}); is registry/gaia.json "
                         f"built? run `gaia dev docs`:\n{tail}")


def resolveInput(root: Path, explicit: Path | None, scratch: Path) -> tuple[Path, str]:
    """Pick the named input and say which one: an explicit file, else a fresh candidate."""
    if explicit is not None:
        return explicit, str(explicit)
    candidate = scratch / "named-skills.json"
    generateCandidate(root, candidate)
    return candidate, GENERATED_LABEL


def _execute(args: argparse.Namespace, scratch: Path) -> int:
    projectionPath, label = resolveInput(ROOT, args.projection, scratch)
    digest = hashlib.sha256(projectionPath.read_bytes()).hexdigest()[:12]
    print(f"Input: {label} (sha256 {digest})", file=sys.stderr)
    if args.mode == "plan":
        plan = expansionPlan(*_loadInputs(ROOT, projectionPath))
        print(json.dumps({"input": label, **plan}, indent=2))
        return 0
    flagged = futureDatedSkills(_readObject(projectionPath))
    if flagged:
        print(f"Arbor skill index: future-dated updatedAt: {', '.join(flagged)}", file=sys.stderr)
        if args.mode == "check":
            return 1
    expected = expectedSkillIndexBytes(ROOT, projectionPath)
    destination = managedPath(ROOT, "docs", "graph", "arbor", ARTIFACT)
    if destination.exists() and destination.read_bytes() == expected:
        print("Arbor skill index is current.")
        return 0
    if args.mode == "check":
        print(f"diff {destination.relative_to(ROOT)}", file=sys.stderr)
        return 1
    # This scoped entry point replaces only the index, not other Arbor data.
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".skill-index-", dir=destination.parent) as temp:
        local = Path(temp) / ARTIFACT
        local.write_bytes(expected)
        os.replace(local, destination)
    print(f"Wrote {destination.relative_to(ROOT)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("build", "check", "plan"))
    parser.add_argument("--projection", type=Path,
                        help="Local named projection (default: regenerate a fresh candidate with generateNamedIndex.py)")
    args = parser.parse_args(argv)
    try:
        with TemporaryDirectory(prefix="skill-index-input-") as scratch:
            return _execute(args, Path(scratch))
    except (ArborError, OSError, ValueError, TypeError, KeyError, ValidationError) as exc:
        print(f"Arbor skill index: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
