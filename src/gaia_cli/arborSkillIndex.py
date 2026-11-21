"""Pure Arbor retrieval projection: named records and reviewed expansions in, index out."""

import hashlib
import json
import math
import re
import unicodedata
from decimal import Decimal
from typing import Literal

INDEX_BUILDER_VERSION = "skill-index-builder/0.1.0"
SOURCE = "https://gaiaskilltree.com"
SOURCE_WORKFLOW = "gaia-skill-tree/scripts/generateNamedIndex.py -> docs/graph/named/index.json"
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
_FINGERPRINT = re.compile(r"sha256:[0-9a-f]{12}")
_INSTALLABLE_LINK = re.compile(
    r"(?:/SKILL\.md(?:\Z|[?#])|raw\.githubusercontent\.com)", re.I | re.ASCII
)
_NON_LEXICAL = re.compile(r"[^a-z0-9]+")
_SURROGATE = re.compile(r"[\ud800-\udfff]")


def _utf16(value: str) -> bytes:
    return value.encode("utf-16-be", errors="surrogatepass")


def _quote(value: str) -> str:
    # JSON.stringify preserves non-ASCII characters (including U+2028/U+2029)
    # but escapes lone surrogates, which cannot be written directly as UTF-8.
    value = _utf16(value).decode("utf-16-be", errors="surrogatepass")
    return _SURROGATE.sub(
        lambda match: f"\\u{ord(match[0]):04x}", json.dumps(value, ensure_ascii=False)
    )


def _number(value: int | float) -> str:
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


def _object_keys(obj: dict) -> list[str]:
    # Object.values / JSON.stringify enumerate canonical array-index keys first.
    indexed = [
        key for key in obj if re.fullmatch(r"0|[1-9][0-9]{0,9}", key) and int(key) < 2**32 - 1
    ]
    indexed_set = set(indexed)
    return sorted(indexed, key=int) + [key for key in obj if key not in indexed_set]


def _stringify(value, *, pretty: bool = False, depth: int = 0) -> str:
    if isinstance(value, str):
        return _quote(value)
    if value is None or isinstance(value, bool):
        return json.dumps(value)
    if isinstance(value, (int, float)):
        return _number(value)
    if isinstance(value, dict):
        left, right = "{", "}"
        colon = ": " if pretty else ":"
        items = [
            _quote(key) + colon + _stringify(value[key], pretty=pretty, depth=depth + 1)
            for key in _object_keys(value)
        ]
    elif isinstance(value, list):
        left, right = "[", "]"
        items = [_stringify(item, pretty=pretty, depth=depth + 1) for item in value]
    else:
        raise TypeError(f"Not a JSON value: {type(value).__name__}")
    if pretty and items:
        pad = "  " * (depth + 1)
        return left + "\n" + pad + (",\n" + pad).join(items) + "\n" + "  " * depth + right
    return left + ",".join(items) + right


def serializeSkillIndex(index: dict) -> bytes:
    """Serialize in wire order with two-space indentation and a final LF."""
    return (_stringify(index, pretty=True) + "\n").encode("utf-8")


def _bucketed_skills(projection: dict) -> list[dict]:
    buckets = projection.get("buckets") or {}
    return [skill for key in _object_keys(buckets) for skill in buckets[key]]


def allProjectionSkills(projection: dict) -> list[dict]:
    """Unify buckets and awaiting classification, preserving first-record metadata."""
    by_id = {}
    for skill in _bucketed_skills(projection) + (projection.get("awaitingClassification") or []):
        skill_id = skill["id"]
        if skill_id not in by_id:
            by_id[skill_id] = skill
            continue
        previous = by_id[skill_id]
        components = (previous.get("suiteComponents") or []) + (skill.get("suiteComponents") or [])
        if components:
            by_id[skill_id] = {**previous, "suiteComponents": list(dict.fromkeys(components))}
    return list(by_id.values())


def expansionFingerprint(skill: dict) -> str:
    """Hash only the source fields read by the expansion generator."""
    fields = [
        skill["id"],
        skill["name"],
        skill.get("title") or "",
        sorted(skill.get("tags") or [], key=_utf16),
        skill.get("description") or "",
        skill.get("genericSkillRef") or "",
    ]
    return "sha256:" + hashlib.sha256(_stringify(fields).encode("utf-8")).hexdigest()[:12]


def expansionStatus(skill: dict, expansion: dict | None) -> Literal["missing", "stale", "current"]:
    """Treat missing/malformed fingerprints as missing, never as current."""
    fingerprint = expansion.get("expandedFrom") if isinstance(expansion, dict) else None
    if not isinstance(fingerprint, str) or not _FINGERPRINT.fullmatch(fingerprint):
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


def _tokens(value: str) -> list[str]:
    if _SURROGATE.search(value):
        value = _utf16(value).decode("utf-16-be", errors="surrogatepass")
    normalized = _NON_LEXICAL.sub(" ", unicodedata.normalize("NFKD", value.lower()))
    return normalized.split()


def _field_text(doc: dict, field: str) -> str:
    if field in ("expansions", "terms"):
        return " ".join(doc["retrieval"][field])
    if field == "tags":
        return " ".join(doc[field])
    return doc.get(field, "")


def _indexed_skill(skill: dict, expansion: dict | None, classified: bool) -> dict:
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
        "contributor": skill["id"].split("/", 1)[0]
        if skill.get("contributor") is None
        else skill["contributor"],
        **({"genericSkillRef": skill["genericSkillRef"]} if skill.get("genericSkillRef") else {}),
        **({"catalogRef": skill["catalogRef"]} if skill.get("catalogRef") else {}),
        "description": skill.get("description") or "",
        "tags": list(skill.get("tags") or []),
        "links": {"github": github} if isinstance(github, str) else {},
        # A legacy link-shape hint, not an assessment or a fetch.
        "installable": links.get("installable") is not False
        and isinstance(github, str)
        and bool(_INSTALLABLE_LINK.search(github)),
        "suiteComponents": list(skill.get("suiteComponents") or []),
        "registryOnly": skill.get("installable") is False,
        "classified": classified,
        **({"level": level} if level else {}),
        "trust": {
            **({"level": level} if level else {}),
            **({"grade": grade} if grade else {}),
            **({"trustNumber": skill["trustMagnitude"]} if "trustMagnitude" in skill else {}),
        },
        "retrieval": retrieval,
    }
    if retrieval["expansions"]:
        source = " ".join(
            _field_text(doc, field)
            for field in ("name", "title", "tags", "genericSkillRef", "description", "expansions")
        )
        retrieval["terms"] = list(
            dict.fromkeys(token for token in _tokens(source) if len(token) > 2)
        )
    return doc


def _average_field_len(docs: list[dict], field: str) -> float | int:
    if not docs:
        return 0
    average = sum(len(_tokens(_field_text(doc, field))) for doc in docs) / len(docs)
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
    bucketed_ids = {skill["id"] for skill in _bucketed_skills(projection)}
    expansions = expansions or {}
    docs = [
        _indexed_skill(skill, expansions.get(skill["id"]), skill["id"] in bucketed_ids)
        for skill in sorted(allProjectionSkills(projection), key=lambda skill: _utf16(skill["id"]))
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
            "avgFieldLen": {field: _average_field_len(docs, field) for field in INDEX_FIELDS},
        },
        "docs": docs,
    }
