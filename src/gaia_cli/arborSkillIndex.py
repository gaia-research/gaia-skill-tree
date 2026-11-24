"""Pure Arbor retrieval projection: named records and reviewed expansions in, index out."""

import hashlib
import json
import math
import re
import unicodedata
from decimal import Decimal
from typing import Literal

INDEX_BUILDER_VERSION = "skill-index-builder/0.2.0"
SOURCE = "https://gaiaskilltree.com"
SOURCE_WORKFLOW = "gaia-skill-tree/scripts/generateNamedIndex.py -> registry/named-skills.json"
INDEX_FIELDS = (
    "name",
    "id",
    "title",
    "tags",
    "genericSkillRef",
    "expansions",
    "terms",
    "description",
)
FINGERPRINT = re.compile(r"sha256:[0-9a-f]{12}")
INSTALLABLE_LINK = re.compile(
    r"(?:/SKILL\.md(?:\Z|[?#])|raw\.githubusercontent\.com)", re.I | re.ASCII
)
NON_LEXICAL = re.compile(r"[^a-z0-9]+")
SURROGATE = re.compile(r"[\ud800-\udfff]")


def utf16Bytes(value: str) -> bytes:
    return value.encode("utf-16-be", errors="surrogatepass")


def jsonQuote(value: str) -> str:
    # JSON.stringify preserves non-ASCII characters (including U+2028/U+2029)
    # but escapes lone surrogates, which cannot be written directly as UTF-8.
    value = utf16Bytes(value).decode("utf-16-be", errors="surrogatepass")
    return SURROGATE.sub(
        lambda match: f"\\u{ord(match[0]):04x}", json.dumps(value, ensure_ascii=False)
    )


def jsonNumber(value: int | float) -> str:
    # JS numbers are binary64. Use decimal notation in JSON.stringify's range,
    # including integral doubles without .0, and normalize exponent padding.
    try:
        number = float(value)
    except OverflowError:
        return "null"
    if not math.isfinite(number):
        return "null"
    if number == 0:
        return "0"
    digits, separator, exponent = repr(number).partition("e")
    digits = digits.removesuffix(".0")
    if 1e-6 <= abs(number) < 1e21:
        return format(Decimal(digits + separator + exponent), "f")
    return f"{digits}e{int(exponent):+d}"


def objectKeys(obj: dict) -> list[str]:
    # Object.values / JSON.stringify enumerate canonical array-index keys first.
    indexed = [
        key for key in obj if re.fullmatch(r"0|[1-9][0-9]{0,9}", key) and int(key) < 2**32 - 1
    ]
    indexedSet = set(indexed)
    return sorted(indexed, key=int) + [key for key in obj if key not in indexedSet]


def jsonStringify(value, *, pretty: bool = False, depth: int = 0) -> str:
    if isinstance(value, str):
        return jsonQuote(value)
    if value is None or isinstance(value, bool):
        return json.dumps(value)
    if isinstance(value, (int, float)):
        return jsonNumber(value)
    if isinstance(value, dict):
        left, right = "{", "}"
        colon = ": " if pretty else ":"
        items = [
            jsonQuote(key) + colon + jsonStringify(value[key], pretty=pretty, depth=depth + 1)
            for key in objectKeys(value)
        ]
    elif isinstance(value, list):
        left, right = "[", "]"
        items = [jsonStringify(item, pretty=pretty, depth=depth + 1) for item in value]
    else:
        raise TypeError(f"Not a JSON value: {type(value).__name__}")
    if pretty and items:
        pad = "  " * (depth + 1)
        return left + "\n" + pad + (",\n" + pad).join(items) + "\n" + "  " * depth + right
    return left + ",".join(items) + right


def serializeSkillIndex(index: dict) -> bytes:
    """Serialize in wire order with two-space indentation and a final LF."""
    return (jsonStringify(index, pretty=True) + "\n").encode("utf-8")


def requireNamedFields(skill: dict) -> None:
    """Refuse records the named-skill schema forbids; never invent a value for them."""
    for field in ("name", "contributor", "description"):
        value = skill.get(field)
        if not isinstance(value, str) or not value:
            raise ValueError(
                f"{skill['id']}: named record has no {field} "
                "(registry/schema/namedSkill.schema.json requires it)"
            )


def bucketedSkills(projection: dict) -> list[dict]:
    buckets = projection.get("buckets") or {}
    return [skill for key in objectKeys(buckets) for skill in buckets[key]]


def allProjectionSkills(projection: dict) -> list[dict]:
    """Unify buckets and awaiting classification, preserving first-record metadata."""
    byId = {}
    for skill in bucketedSkills(projection) + (projection.get("awaitingClassification") or []):
        skillId = skill["id"]
        if skillId not in byId:
            byId[skillId] = skill
            continue
        previous = byId[skillId]
        components = (previous.get("suiteComponents") or []) + (skill.get("suiteComponents") or [])
        if components:
            byId[skillId] = {**previous, "suiteComponents": list(dict.fromkeys(components))}
    return list(byId.values())


def expansionFingerprint(skill: dict) -> str:
    """Hash only the source fields read by the expansion generator."""
    fields = [
        skill["id"],
        skill["name"],
        skill.get("title") or "",
        sorted(skill.get("tags") or [], key=utf16Bytes),
        skill.get("description") or "",
        skill.get("genericSkillRef") or "",
    ]
    return "sha256:" + hashlib.sha256(jsonStringify(fields).encode("utf-8")).hexdigest()[:12]


def expansionStatus(skill: dict, expansion: dict | None) -> Literal["missing", "stale", "current"]:
    """Treat missing/malformed fingerprints as missing, never as current."""
    fingerprint = expansion.get("expandedFrom") if isinstance(expansion, dict) else None
    if not isinstance(fingerprint, str) or not FINGERPRINT.fullmatch(fingerprint):
        return "missing"
    if fingerprint != expansionFingerprint(skill):
        return "stale"
    phrases = expansion.get("expansions")
    if (
        not isinstance(phrases, list)
        or not phrases
        or not all(isinstance(phrase, str) for phrase in phrases)
    ):
        return "missing"
    if not isinstance(expansion.get("expandedBy"), str) or not expansion["expandedBy"]:
        return "missing"
    return "current"


def lexicalTokens(value: str) -> list[str]:
    if SURROGATE.search(value):
        value = utf16Bytes(value).decode("utf-16-be", errors="surrogatepass")
    normalized = NON_LEXICAL.sub(" ", unicodedata.normalize("NFKD", value.lower()))
    return normalized.split()


def fieldText(doc: dict, field: str) -> str:
    if field in ("expansions", "terms"):
        return " ".join(doc["retrieval"][field])
    if field == "tags":
        return " ".join(doc[field])
    return doc.get(field, "")


def indexedSkill(skill: dict, expansion: dict | None, classified: bool) -> dict:
    requireNamedFields(skill)
    status = expansionStatus(skill, expansion)
    links = skill.get("links") or {}
    github = links.get("github")
    level = skill.get("level")
    grade = skill.get("overallTrustGrade")
    retrieval = {
        "expansions": list(expansion["expansions"]) if status == "current" else [],
        "terms": [],
        "vector": None,
    }
    if status != "missing":
        if isinstance(expansion.get("expandedBy"), str) and expansion["expandedBy"]:
            retrieval["expandedBy"] = expansion["expandedBy"]
        retrieval["expandedFrom"] = expansion["expandedFrom"]
        if status == "stale":
            retrieval["stale"] = True

    doc = {
        "id": skill["id"],
        "name": skill["name"],
        **({"title": skill["title"]} if skill.get("title") else {}),
        "contributor": skill["contributor"],
        **({"genericSkillRef": skill["genericSkillRef"]} if skill.get("genericSkillRef") else {}),
        **({"catalogRef": skill["catalogRef"]} if skill.get("catalogRef") else {}),
        "description": skill["description"],
        "tags": list(skill.get("tags") or []),
        "links": {"github": github} if isinstance(github, str) else {},
        # A legacy link-shape hint, not an assessment or a fetch.
        "installable": links.get("installable") is not False
        and isinstance(github, str)
        and bool(INSTALLABLE_LINK.search(github)),
        "suiteComponents": list(skill.get("suiteComponents") or []),
        "registryOnly": skill.get("installable") is False,
        "classified": classified,
        **({"level": level} if level else {}),
        "trust": {
            **({"level": level} if level else {}),
            **({"grade": grade} if grade else {}),
            **({"trustNumber": skill["trustMagnitude"]} if skill.get("trustMagnitude") is not None else {}),
        },
        "retrieval": retrieval,
    }
    if retrieval["expansions"]:
        source = " ".join(
            fieldText(doc, field)
            for field in ("name", "title", "tags", "genericSkillRef", "description", "expansions")
        )
        retrieval["terms"] = list(
            dict.fromkeys(token for token in lexicalTokens(source) if len(token) > 2)
        )
    return doc


def averageFieldLen(docs: list[dict], field: str) -> float | int:
    if not docs:
        return 0
    average = sum(len(lexicalTokens(fieldText(doc, field))) for doc in docs) / len(docs)
    # Math.round rounds ties upward, unlike Python round().
    whole, fraction = divmod(average * 10_000, 1)
    return (whole + (fraction >= 0.5)) / 10_000


def buildSkillIndex(
    projection: dict,
    expansions: dict | None,
    *,
    sourceDigest: str,
    sourceRevision: str,
    generatedAt: str,
    builderVersion: str = INDEX_BUILDER_VERSION,
    sourceVersion: str | None = None,
    sourceWorkflow: str = SOURCE_WORKFLOW,
) -> dict:
    """Build the deterministic index without touching disk, network or clock."""
    bucketedIds = {skill["id"] for skill in bucketedSkills(projection)}
    expansions = expansions or {}
    docs = [
        indexedSkill(skill, expansions.get(skill["id"]), skill["id"] in bucketedIds)
        for skill in sorted(allProjectionSkills(projection), key=lambda skill: utf16Bytes(skill["id"]))
    ]
    expanded = sum(bool(doc["retrieval"]["expansions"]) for doc in docs)
    return {
        "schema": "gaia.skill-index/v2",
        "generatedAt": generatedAt,
        "source": SOURCE,
        "sourceDigest": sourceDigest,
        **({"sourceRevision": sourceRevision} if sourceRevision else {}),
        **({"sourceVersion": sourceVersion} if sourceVersion else {}),
        **({"sourceWorkflow": sourceWorkflow} if sourceWorkflow else {}),
        "builder": {"version": builderVersion, "expansion": "generated" if expanded else "none"},
        "stats": {
            "docs": len(docs),
            "awaitingClassification": sum(not doc["classified"] for doc in docs),
            "unreachable": sum(
                doc["registryOnly"] or not (doc["installable"] or doc["suiteComponents"])
                for doc in docs
            ),
            "missingTags": sum(not doc["tags"] for doc in docs),
            "expandedDocs": expanded,
            "staleExpansions": sum(doc["retrieval"].get("stale", False) for doc in docs),
            "avgFieldLen": {field: averageFieldLen(docs, field) for field in INDEX_FIELDS},
        },
        "docs": docs,
    }


# Fields that move with routine adoption-evidence refreshes and dated named
# records, mirroring what evaluateNamedIndexFreshness treats as warn-only for
# the named mirror: per-skill trust magnitude and grade, and the values derived
# from them (the named-input digest/revision) and from `updatedAt` days.
ROUTINE_ENVELOPE_KEYS = ("generatedAt", "sourceDigest", "sourceRevision")
ROUTINE_TRUST_KEYS = ("trustNumber", "grade")


def withoutRoutine(index: dict) -> dict:
    stripped = {key: value for key, value in index.items() if key not in ROUTINE_ENVELOPE_KEYS}
    docs = []
    for doc in index.get("docs") or []:
        trust = {k: v for k, v in (doc.get("trust") or {}).items() if k not in ROUTINE_TRUST_KEYS}
        docs.append({**doc, "trust": trust})
    stripped["docs"] = docs
    return stripped


def evaluateSkillIndexFreshness(committed: dict, fresh: dict) -> tuple[bool, list[str], list[str]]:
    """Classify drift between a committed and a fresh index as material or routine.

    Routine: only trust number/grade and the dates/digests derived from named
    records changed. Material: skills added or removed, any text, tag, link,
    level, expansion or term change, or an envelope/schema change.
    """
    blocking: list[str] = []
    routine: list[str] = []
    old, new = withoutRoutine(committed), withoutRoutine(fresh)
    if old == new:
        before = {doc["id"]: doc.get("trust") or {} for doc in committed.get("docs") or []}
        for doc in fresh.get("docs") or []:
            if before.get(doc["id"]) != (doc.get("trust") or {}):
                routine.append(f"{doc['id']}: trust changed")
        if any(committed.get(key) != fresh.get(key) for key in ROUTINE_ENVELOPE_KEYS):
            routine.append("generatedAt/sourceDigest/sourceRevision moved with named records")
        return False, blocking, routine

    oldDocs = {doc["id"]: doc for doc in old["docs"]}
    newDocs = {doc["id"]: doc for doc in new["docs"]}
    added, removed = sorted(newDocs.keys() - oldDocs.keys()), sorted(oldDocs.keys() - newDocs.keys())
    if added:
        blocking.append(f"skills added to skill index: {added}")
    if removed:
        blocking.append(f"skills removed from skill index: {removed}")
    for skillId in sorted(newDocs.keys() & oldDocs.keys()):
        changed = sorted(
            key for key in oldDocs[skillId].keys() | newDocs[skillId].keys()
            if oldDocs[skillId].get(key) != newDocs[skillId].get(key)
        )
        if changed:
            blocking.append(f"{skillId}: skill index fields changed: {changed}")
    for key in sorted(old.keys() | new.keys()):
        if key != "docs" and old.get(key) != new.get(key):
            blocking.append(f"skill index {key} changed")
    if not blocking:  # Same ids and docs: ordering or another structural difference.
        blocking.append("skill index docs changed")
    return True, blocking, routine
