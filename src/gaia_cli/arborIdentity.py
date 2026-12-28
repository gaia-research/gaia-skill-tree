"""Pure Arbor identity projection: the Tree-owned `gaia.arbor-identity/v1` artifact.

The artifact pins every named skill id to the content hash and the behavioural identity of its canonical file, so a
consumer can prove a retrieved candidate IS the subject a published Arbor record
describes. It is built from the same normalized named projection, in the same step, as
the retrieval index (`arborSkillIndex.py`) and carries that index's `sourceRevision` and
`generatedAt` verbatim. Nothing here touches the clock, the network or other state;
the caller supplies the canonical bytes and the recorded skill-file hashes.
"""

import hashlib
import json
import re
from typing import Callable

from gaia_cli.arbor import behavioralDigest
from gaia_cli.arborSkillIndex import allProjectionSkills, serializeSkillIndex, utf16Bytes

IDENTITY_SCHEMA = "gaia.arbor-identity/v1"
IDENTITY_CORPUS = "https://gaiaskilltree.com"
IDENTITY_DERIVATION = "contentSha256 = sha256 of the bytes of registry/named/<id>.md at sourceRevision"
# Written by scripts/refreshSkillFiles.py, the only step that reads authors' repositories.
SKILL_FILES_SCHEMA = "gaia.arbor-skill-files/v1"
SHA256 = re.compile(r"[0-9a-f]{64}")
SKILL_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9][A-Za-z0-9._-]*")

# Envelope fields that move with named records without changing any pin. With
# identical `skills` these differ only because `generatedAt`/`sourceRevision` follow
# `updatedAt` days and trust drift in the index build, which is warn-only there.
ROUTINE_IDENTITY_KEYS = ("generatedAt", "sourceDigest", "sourceRevision")


def canonicalPath(skillId: str) -> str:
    """The canonical Tree file for a skill id. Refuses ids that could leave registry/named/."""
    if not SKILL_ID.fullmatch(skillId) or any(part in (".", "..") for part in skillId.split("/")):
        raise ValueError(f"{skillId}: not a canonical <owner>/<slug> named skill id")
    return f"registry/named/{skillId}.md"


def skillsDigest(skills: dict) -> str:
    """`sha256:` plus the hash of the canonical, sorted, compact ASCII serialization of `skills`."""
    canonical = json.dumps(
        skills, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(canonical).hexdigest()


def readSkillFiles(data: bytes) -> dict[str, dict]:
    """The recorded `{sourceUrl, sha256}` of each skill's SKILL.md; refuses any other shape."""
    document = json.loads(data)
    if not isinstance(document, dict) or document.get("schema") != SKILL_FILES_SCHEMA:
        raise ValueError(f"skill files: expected {SKILL_FILES_SCHEMA}")
    skills = document.get("skills")
    if not isinstance(skills, dict):
        raise ValueError("skill files: skills is not an object")
    for skillId, entry in skills.items():
        if (
            not isinstance(entry, dict)
            or entry.keys() != {"sourceUrl", "sha256"}
            or not isinstance(entry["sourceUrl"], str)
            or not isinstance(entry["sha256"], str)
            or not SHA256.fullmatch(entry["sha256"])
        ):
            raise ValueError(f"skill files: {skillId} is not a sourceUrl and a sha256")
    return skills


def buildIdentity(
    projection: dict,
    readCanonical: Callable[[str], bytes],
    skillFiles: dict[str, dict],
    *,
    sourceRevision: str,
    generatedAt: str,
) -> dict:
    """Build the identity for every skill the retrieval index would carry.

    `readCanonical` maps a canonical path to its exact bytes and must raise when the
    file is absent: a skill whose file cannot be read is a hard error, never an
    omitted or invented entry.
    """
    skills = {}
    for skill in sorted(allProjectionSkills(projection), key=lambda row: utf16Bytes(row["id"])):
        skillId = skill["id"]
        path = canonicalPath(skillId)
        github = (skill.get("links") or {}).get("github")
        data = readCanonical(path)
        source = github if isinstance(github, str) and github else None
        # A hash read through another link describes another file.
        recorded = skillFiles.get(skillId)
        skillFile = recorded["sha256"] if recorded and recorded["sourceUrl"] == source else None
        skills[skillId] = {
            "contentSha256": hashlib.sha256(data).hexdigest(),
            # The Tree's own behavioural identity (the digest Arbor pins carry), so a
            # prestige-only edit does not strand knowledge pinned to older bytes.
            "behavioralSha256": behavioralDigest(skillId, data),
            "canonicalPath": path,
            "sourceUrl": source,
            "skillFileSha256": skillFile,
        }
    return {
        "schema": IDENTITY_SCHEMA,
        "sourceRevision": sourceRevision,
        "sourceDigest": skillsDigest(skills),
        "generatedAt": generatedAt,
        "corpus": IDENTITY_CORPUS,
        "derivation": IDENTITY_DERIVATION,
        "counts": {"skills": len(skills)},
        "skills": skills,
    }


def serializeIdentity(identity: dict) -> bytes:
    """Two-space indentation, wire key order, final LF: byte-stable for equal input."""
    return serializeSkillIndex(identity)


def evaluateIdentityFreshness(committed: dict, fresh: dict) -> tuple[bool, list[str], list[str]]:
    """Classify drift between a committed and a fresh identity as material or routine.

    Material: a skill added or removed, a changed content, behavioural or skill-file hash, path or source route,
    or any schema/corpus/derivation/count change. Routine: only the envelope's
    `generatedAt`, `sourceDigest` and `sourceRevision` moved with named records.
    """
    blocking: list[str] = []
    routine: list[str] = []
    for key in sorted((committed.keys() | fresh.keys()) - set(ROUTINE_IDENTITY_KEYS) - {"skills"}):
        if committed.get(key) != fresh.get(key):
            blocking.append(f"identity {key} changed")
    old = committed.get("skills") if isinstance(committed.get("skills"), dict) else {}
    new = fresh.get("skills") if isinstance(fresh.get("skills"), dict) else {}
    added, removed = sorted(new.keys() - old.keys()), sorted(old.keys() - new.keys())
    if added:
        blocking.append(f"skills added to identity: {added}")
    if removed:
        blocking.append(f"skills removed from identity: {removed}")
    for skillId in sorted(new.keys() & old.keys()):
        if old[skillId] != new[skillId]:
            changed = sorted(
                key for key in (old[skillId].keys() | new[skillId].keys())
                if old[skillId].get(key) != new[skillId].get(key)
            ) if isinstance(old[skillId], dict) and isinstance(new[skillId], dict) else ["entry"]
            blocking.append(f"{skillId}: identity fields changed: {changed}")
    if not isinstance(committed.get("skills"), dict):
        blocking.append("identity skills is not an object")
    if not blocking and any(committed.get(key) != fresh.get(key) for key in ROUTINE_IDENTITY_KEYS):
        routine.append("generatedAt/sourceDigest/sourceRevision moved with named records")
    return bool(blocking), blocking, routine
