#!/usr/bin/env python3
"""Build, check, or plan the Tree-owned Arbor retrieval index and identity artifact offline."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory, mkstemp

from jsonschema import Draft7Validator, FormatChecker, ValidationError

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from gaia_cli.arbor import ArborError, managedPath  # noqa: E402
from gaia_cli.arborIdentity import buildIdentity, readSkillFiles, serializeIdentity  # noqa: E402
from gaia_cli.arborSkillIndex import (  # noqa: E402
    allProjectionSkills,
    buildSkillIndex,
    expansionFingerprint,
    expansionStatus,
    serializeSkillIndex,
)

ARTIFACT = "skill-index.json"
# The Tree-owned identity artifact, built in the same step from the same input.
IDENTITY_ARTIFACT = "identity.json"
# Staging files are siblings of the index named with this prefix; the Arbor
# projection ignores it (build_docs.ARBOR_INDEX_STAGING_PREFIX, kept equal by a test).
# The identity artifact stages through the same prefix.
STAGING_PREFIX = ".skill-index-"
CLASS_P = "registry/named-skills.json"
NAMED_MIRROR = "docs/graph/named/index.json"
# The allowlist is the named metadata read by the V2 builder. In particular,
# evidence/clock fields and consumer-only policy must not enter this digest.
SKILL_FIELDS = (
    "id", "name", "title", "contributor", "genericSkillRef", "catalogRef",
    "description", "tags", "installable", "suiteComponents", "level",
    "overallTrustGrade", "trustMagnitude",
)


def readObject(path: Path) -> dict:
    value = json.loads(path.read_bytes())
    if not isinstance(value, dict):
        raise ValueError(f"Not a JSON object: {path}")
    return value


def loadInputs(root: Path, projectionPath: Path) -> tuple[dict, dict]:
    expansions = managedPath(root, "registry", "arbor", "retrieval", "expansions.json")
    return readObject(projectionPath), readObject(expansions)


def declaredDay(skill: dict) -> date:
    """Parse a record's declared `updatedAt` day, naming the skill when it is malformed."""
    declared = skill.get("updatedAt")
    try:
        day = date.fromisoformat(declared)
        if day.isoformat() != declared:
            raise ValueError("Expected YYYY-MM-DD")
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{skill.get('id')}: expected a declared updatedAt (YYYY-MM-DD)") from exc
    return day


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
        dates.append(declaredDay(skill))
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


# The furthest-ahead civil time zone (UTC+14, the Line Islands). The CLI stamps
# `updatedAt` with the curator's local date (`datetime.date.today()`), so an
# honest record can be a day ahead of UTC but never later than the calendar day
# there.
LATEST_UTC_OFFSET = timedelta(hours=14)


def latestCalendarDay(now: datetime | None = None) -> date:
    """Return the calendar day in the furthest-ahead time zone at `now` (default: the clock)."""
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("latestCalendarDay needs an aware datetime")
    return (now.astimezone(timezone.utc) + LATEST_UTC_OFFSET).date()


def futureDatedSkills(projection: dict, latestDay: date | None = None) -> list[str]:
    """Name every record whose updatedAt is later than any time zone's current date.

    One such record would make `generatedAt` claim a future day. A date that is
    already today somewhere (up to UTC+14) is not flagged, so a curator east of
    UTC never gets a red check for a date their own CLI wrote. Every date is
    validated first, so a malformed one names its skill. This is a validation
    only; it never changes the bytes.
    """
    latestDay = latestDay or latestCalendarDay()
    flagged = []
    for skill in allProjectionSkills(projection):
        day = declaredDay(skill)
        if day > latestDay:
            flagged.append(f"{skill['id']} (updatedAt {day.isoformat()})")
    return sorted(flagged)


def derivedInput(root: Path, projectionPath: Path) -> tuple[dict, dict, str, str]:
    """Normalize one named input once: (projection, expansions, revision, generatedAt).

    The index and the identity both start here, so they carry exactly the same
    `sourceRevision` and `generatedAt` for the same input.
    """
    projection, expansions = loadInputs(root, projectionPath)
    normalized = normalizeProjection(projection)
    canonical = json.dumps(normalized, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=True, allow_nan=False).encode("utf-8")
    digest = "sha256:" + hashlib.sha256(canonical).hexdigest()
    return normalized, expansions, digest, normalized["asOf"] + "T00:00:00.000Z"


def validateAgainst(root: Path, schemaName: str, payload: bytes) -> None:
    schema = readObject(managedPath(root, "registry", "arbor", "contracts", schemaName))
    Draft7Validator.check_schema(schema)
    Draft7Validator(schema, format_checker=FormatChecker()).validate(json.loads(payload))


def expectedSkillIndexBytes(root: Path, projectionPath: Path) -> bytes:
    """Compute validated publication bytes without writes or ambient inputs.

    `generatedAt` is midnight UTC of the latest declared `updatedAt` day: a
    calendar-day stamp, not a build time. Because a curator's local date is
    accepted up to UTC+14 (see `futureDatedSkills`), it may be up to one UTC
    day ahead of the wall clock by design.
    """
    normalized, expansions, digest, generatedAt = derivedInput(root, projectionPath)
    payload = serializeSkillIndex(buildSkillIndex(
        normalized, expansions, sourceDigest=digest, sourceRevision=digest,
        generatedAt=generatedAt,
    ))
    validateAgainst(root, "skill-index.schema.json", payload)
    return payload


def expectedIdentityBytes(root: Path, projectionPath: Path) -> bytes:
    """Compute the validated `gaia.arbor-identity/v1` bytes from the index's input.

    Reads `registry/named/<id>.md` under `root` for every skill the index carries;
    a missing file is an error, never an omitted entry.
    """
    normalized, _, digest, generatedAt = derivedInput(root, projectionPath)

    def readCanonical(path: str) -> bytes:
        return managedPath(root, *Path(path).parts).read_bytes()

    skillFiles = managedPath(root, "registry", "arbor", "identity", "skill-files.json")
    payload = serializeIdentity(buildIdentity(
        normalized, readCanonical, readSkillFiles(skillFiles.read_bytes()), sourceRevision=digest, generatedAt=generatedAt,
    ))
    validateAgainst(root, "identity.schema.json", payload)
    return payload


def renamedExpansionKeys(projection: dict, expansions: dict) -> list[str]:
    """`expansions.json` keys that are a renamed skill's old id, as `old -> current`.

    The projection's `aliases` (`gaia_cli.identityAliases.buildAliases`, published by
    generateNamedIndex.py) names every old id. A key there means a refresh skipped
    the re-key step (`scripts/rekeyArborExpansions.py`): the filter drops unknown
    ids, so the skill silently loses its phrases. Sorted.
    """
    aliases = projection.get("aliases")
    if not isinstance(aliases, dict):
        return []
    return [f"{key} -> {aliases[key]}" for key in sorted(expansions) if key in aliases]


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


def execute(args: argparse.Namespace, scratch: Path) -> int:
    projectionPath, label = resolveInput(ROOT, args.projection, scratch)
    digest = hashlib.sha256(projectionPath.read_bytes()).hexdigest()[:12]
    print(f"Input: {label} (sha256 {digest})", file=sys.stderr)
    if args.mode == "plan":
        plan = expansionPlan(*loadInputs(ROOT, projectionPath))
        print(json.dumps({"input": label, **plan}, indent=2))
        return 0
    # Full validation first, so a malformed record is reported with its skill id.
    expected = expectedSkillIndexBytes(ROOT, projectionPath)
    flagged = futureDatedSkills(readObject(projectionPath))
    if flagged:
        print(f"Arbor skill index: future-dated updatedAt: {', '.join(flagged)}", file=sys.stderr)
        if args.mode == "check":
            return 1
    renamed = renamedExpansionKeys(*loadInputs(ROOT, projectionPath))
    if renamed:
        print(f"Arbor skill index: expansions.json keyed by renamed id(s), re-key with "
              f"scripts/rekeyArborExpansions.py: {', '.join(renamed)}", file=sys.stderr)
        if args.mode == "check":
            return 1
    # Identity is built from the same input; a missing canonical file fails here,
    # before either artifact is written.
    outputs = ((ARTIFACT, expected, "skill index"),
               (IDENTITY_ARTIFACT, expectedIdentityBytes(ROOT, projectionPath), "Arbor identity"))
    pending = []
    for name, payload, label in outputs:
        destination = managedPath(ROOT, "docs", "graph", "arbor", name)
        if destination.exists() and not destination.is_file():
            # A directory (or other non-file) at this path is not a missing artifact.
            if args.mode == "check":
                print(f"diff {destination.relative_to(ROOT)} (not a regular file)", file=sys.stderr)
                return 1
            raise ValueError(f"destination is not a regular file: {destination.relative_to(ROOT)}")
        if destination.exists() and destination.read_bytes() == payload:
            print(f"Arbor {label} is current.")
            continue
        if args.mode == "check":
            print(f"diff {destination.relative_to(ROOT)}", file=sys.stderr)
            return 1
        pending.append((destination, payload))
    # This scoped entry point replaces only the index and identity, not other Arbor data.
    for destination, payload in pending:
        destination.parent.mkdir(parents=True, exist_ok=True)
        publishIndexBytes(destination, payload)
        print(f"Wrote {destination.relative_to(ROOT)}")
    return 0


def publishIndexBytes(destination: Path, data: bytes) -> None:
    """Replace the index atomically through a sibling staging file.

    The staging file (STAGING_PREFIX) sits next to the index, so the rename
    stays on one filesystem; it is removed if anything fails before the rename.
    """
    descriptor, staged = mkstemp(dir=destination.parent, prefix=STAGING_PREFIX)
    stagedPath = Path(staged)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
        os.chmod(stagedPath, 0o644)  # mkstemp creates 0600; publish like write_bytes
        os.replace(stagedPath, destination)
    except BaseException:
        stagedPath.unlink(missing_ok=True)
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("build", "check", "plan"))
    parser.add_argument("--projection", type=Path,
                        help="Local named projection (default: regenerate a fresh candidate with generateNamedIndex.py)")
    args = parser.parse_args(argv)
    try:
        with TemporaryDirectory(prefix="skill-index-input-") as scratch:
            return execute(args, Path(scratch))
    except (ArborError, OSError, ValueError, TypeError, KeyError, ValidationError) as exc:
        print(f"Arbor skill index: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
