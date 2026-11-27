#!/usr/bin/env python3
"""
scripts/motion/check_scene_anchors.py — validator for the "scene anchors" file.

A Blender art package hands the website one small JSON file that lists where a node
may be drawn in the scene (anonymous anchor slots grouped into attachment domains),
plus the scene bounds, reference camera and support geometry. This script checks
that file against the fifteen v0 rules below.

CANDIDATE TOOLING for gaia-skill-tree issue #2463. The format and this checker are
not a ratified registry schema.

Rules:
  1. The document is valid against scene-anchors.v0.schema.json (no unknown keys, typed fields).
  2. No graph-data key (edges, edge, skills, skill, skillId, rank, level, trust, trustMagnitude, stamp,
     prerequisites) at any depth of the anchors file, nor inside any GLB extras when --glb is given.
  3. Anchor IDs are unique, match <domain-id>/<kind>-<two or more digits>, and start with their own domain.
  4. Every anchor's domain is declared, and every domain has at least one slotted (non-overflow) anchor.
  5. Per domain, slots of the non-overflow anchors are exactly 0..n-1 and capacity equals n.
  6. Each domain has exactly one overflow anchor, and its overflowAnchor names it.
  7. Every anchor position lies inside coordinates.bounds (inclusive).
  8. Every supportGeometry entry has semantic exactly false.
  9. Anchor kind is terminal, pad, junction, root or overflow; domain kind is depth-plane, ground-plane, branch, canopy or root.
 10. With --glb: valid glTF 2.0 binary with well-formed chunks and asset.version "2.0"; anchor and support
     nodes exist with unique names; anchor nodes are in the default scene, parentless, use translation (not
     matrix) and sit within 1e-4 of the anchor position; support nodes are reachable from the default
     scene; byte length and SHA-256 equal source.glb.
 11. With --previous (same anchorSet and version): no anchor removed or changed (domain, slot, kind, exact
     position), and revision is higher if anchors were appended, else not lower; a different version is skipped.
 12. With --nodes N: report total slotted capacity against N and how many nodes would overflow (never a failure).
 13. Every number in anchor positions, coordinates.bounds and camera.target is finite and on the 6-decimal grid.
 14. With --placement: the placement file fits the package (schema, tree, anchorSetRef, known domains,
     non-empty string items, no skill listed twice); reports per-domain drawn and overflow counts and the
     unplaced count. More skills than capacity is a report, never a failure.
 15. With --placement and tree arbor: a domain list of five or more skills in ascending or descending order
     of skill ID or skill name (the part after the last /), compared as bytes and case-insensitively,
     fails (founder ruling 2026-11-27); the unplaced list is exempt.

Usage:
    python scripts/motion/check_scene_anchors.py <anchors.json> [--glb FILE]
        [--previous FILE] [--nodes N] [--placement FILE ...]

Exit 0 if clean; exit 1 if any rule fails (one failure per line, naming the rule and
the offending anchor ID or JSON path); exit 2 on a usage error or unreadable or
unparseable input (including NaN or Infinity in the JSON). If the JSON Schema fails,
only the schema errors are reported, because later rules assume the shape.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import struct
import sys
from pathlib import Path
from typing import Any

schemaPath = Path(__file__).resolve().with_name("scene-anchors.v0.schema.json")

forbiddenKeys = frozenset(
    {
        "edges", "edge", "skills", "skill", "skillId", "rank", "level",
        "trust", "trustMagnitude", "stamp", "prerequisites",
    }
)
anchorIdPattern = re.compile(r"^[a-z0-9-]+/[a-z0-9-]+-[0-9]{2,}$")
anchorKinds = ("terminal", "pad", "junction", "root", "overflow")
domainKinds = ("depth-plane", "ground-plane", "branch", "canopy", "root")
glbPositionTolerance = 1e-4
canonicalDecimals = 6


class InputError(Exception):
    """Unreadable or unparseable input (exit code 2)."""


def rejectConstant(token: str) -> Any:
    raise ValueError(f"non-standard JSON number {token}")


def parseStrict(text: str) -> Any:
    return json.loads(text, parse_constant=rejectConstant)


def formatPath(parts: Any, root: str = "$") -> str:
    out = root
    for part in parts:
        out += f"[{part}]" if isinstance(part, int) else f".{part}"
    return out


def loadJson(path: Path | str) -> Any:
    try:
        return parseStrict(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        raise InputError(f"cannot read JSON from {path}: {err}") from err


def isReal(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def isCanonical(value: Any) -> bool:
    return isReal(value) and math.isfinite(value) and round(value, canonicalDecimals) == value


def isIndex(value: Any, size: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value < size


def anchorSetRef(doc: dict) -> str:
    return f"{doc['anchorSet']}-v{doc['version']} (revision {doc['revision']})"


def slotted(doc: dict) -> list[dict]:
    return [anchor for anchor in doc["anchors"] if anchor["kind"] != "overflow"]


def totalCapacity(doc: dict) -> int:
    return len(slotted(doc))


# Rule 2 -----------------------------------------------------------------------------


def checkForbiddenKeys(node: Any, path: tuple = (), root: str = "$") -> list[str]:
    failures: list[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            here = path + (key,)
            if key in forbiddenKeys:
                failures.append(
                    f"rule 2 {formatPath(here, root)}: key '{key}' is graph data and does not "
                    "belong in an art package"
                )
            failures.extend(checkForbiddenKeys(value, here, root))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            failures.extend(checkForbiddenKeys(value, path + (index,), root))
    return failures


def checkGlbExtras(node: Any, path: tuple = ()) -> list[str]:
    """Rule 2 over every `extras` object in the GLB JSON; nothing else is policed."""
    failures: list[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            here = path + (key,)
            if key == "extras":
                failures.extend(checkForbiddenKeys(value, here, "glb:$"))
            else:
                failures.extend(checkGlbExtras(value, here))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            failures.extend(checkGlbExtras(value, path + (index,)))
    return failures


# Rule 1 -----------------------------------------------------------------------------


def checkSchema(doc: Any) -> list[str]:
    """Rule 1. Schema errors that are rule 2 duplicates are dropped; pattern and enum
    errors on anchor IDs and kinds are labelled with their own rule (3 and 9)."""
    import jsonschema

    schema = json.loads(schemaPath.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    failures: list[str] = []
    for err in sorted(validator.iter_errors(doc), key=lambda e: [str(p) for p in e.absolute_path]):
        parts = list(err.absolute_path)
        if err.validator == "additionalProperties" and isinstance(err.instance, dict):
            extras = set(err.instance) - set(err.schema.get("properties", {}))
            if extras and extras <= forbiddenKeys:
                continue
        rule = 1
        if parts and parts[-1] == "kind" and err.validator == "enum":
            rule = 9
        elif len(parts) == 3 and parts[0] == "anchors" and parts[2] == "id" and (
            err.validator == "pattern"
        ):
            rule = 3
        failures.append(f"rule {rule} {formatPath(parts)}: {err.message}")
    return failures


# Rules 3 to 9, 13 -------------------------------------------------------------------


def checkAnchorIds(doc: dict) -> list[str]:
    failures: list[str] = []
    seen: set[str] = set()
    for anchor in doc["anchors"]:
        anchorId = anchor["id"]
        if anchorId in seen:
            failures.append(f"rule 3 {anchorId}: duplicate anchor ID")
        seen.add(anchorId)
        if not anchorIdPattern.match(anchorId):
            failures.append(
                f"rule 3 {anchorId}: does not match <domain-id>/<kind>-<two or more digits>"
            )
        if not anchorId.startswith(anchor["domain"] + "/"):
            failures.append(
                f"rule 3 {anchorId}: does not start with its own domain id '{anchor['domain']}/'"
            )
    return failures


def checkDomains(doc: dict) -> list[str]:
    failures: list[str] = []
    declared: set[str] = set()
    for domain in doc["domains"]:
        if domain["id"] in declared:
            failures.append(f"rule 4 {domain['id']}: domain declared more than once")
        declared.add(domain["id"])
    used = {anchor["domain"] for anchor in slotted(doc)}
    for anchor in doc["anchors"]:
        if anchor["domain"] not in declared:
            failures.append(f"rule 4 {anchor['id']}: domain '{anchor['domain']}' is not declared")
    for domainId in sorted(declared - used):
        failures.append(f"rule 4 {domainId}: domain has no slotted (non-overflow) anchors")
    return failures


def checkSlots(doc: dict) -> list[str]:
    failures: list[str] = []
    slotsByDomain: dict[str, list[Any]] = {}
    for anchor in slotted(doc):
        slotsByDomain.setdefault(anchor["domain"], []).append(anchor.get("slot"))
    for domain in doc["domains"]:
        slots = slotsByDomain.get(domain["id"])
        if not slots:
            continue  # rule 4 reports a domain with no slotted anchors
        count = len(slots)
        ints = [slot for slot in slots if isinstance(slot, int) and not isinstance(slot, bool)]
        if len(ints) != count or sorted(ints) != list(range(count)):
            failures.append(
                f"rule 5 {domain['id']}: slots {sorted(slots, key=str)} are not exactly "
                f"0..{count - 1}"
            )
        if domain["capacity"] != count:
            failures.append(
                f"rule 5 {domain['id']}: capacity {domain['capacity']} != slotted anchor "
                f"count {count} (overflow anchors do not count)"
            )
    return failures


def checkOverflow(doc: dict) -> list[str]:
    failures: list[str] = []
    for domain in doc["domains"]:
        overflows = [
            a["id"] for a in doc["anchors"] if a["domain"] == domain["id"] and a["kind"] == "overflow"
        ]
        if len(overflows) != 1:
            failures.append(
                f"rule 6 {domain['id']}: needs exactly one overflow anchor, found {len(overflows)}"
            )
        target = domain["overflowAnchor"]
        if overflows and target not in overflows:
            failures.append(
                f"rule 6 {domain['id']}: overflowAnchor '{target}' is not this domain's "
                f"overflow anchor ({overflows[0] if len(overflows) == 1 else overflows})"
            )
        elif not overflows:
            known = {a["id"] for a in doc["anchors"]}
            if target not in known:
                failures.append(f"rule 6 {domain['id']}: overflowAnchor '{target}' is not an anchor")
    return failures


def checkBounds(doc: dict) -> list[str]:
    failures: list[str] = []
    low = doc["coordinates"]["bounds"]["min"]
    high = doc["coordinates"]["bounds"]["max"]
    for anchor in doc["anchors"]:
        for axis, value in enumerate(anchor["position"]):
            if not low[axis] <= value <= high[axis]:
                failures.append(
                    f"rule 7 {anchor['id']}: position[{axis}]={value} outside bounds "
                    f"[{low[axis]}, {high[axis]}]"
                )
    return failures


def checkSupport(doc: dict) -> list[str]:
    return [
        f"rule 8 $.supportGeometry[{index}] ({entry['node']}): semantic must be exactly false"
        for index, entry in enumerate(doc["supportGeometry"])
        if entry["semantic"] is not False
    ]


def checkKinds(doc: dict) -> list[str]:
    failures = [
        f"rule 9 {anchor['id']}: anchor kind '{anchor['kind']}' not in {list(anchorKinds)}"
        for anchor in doc["anchors"]
        if anchor["kind"] not in anchorKinds
    ]
    failures += [
        f"rule 9 {domain['id']}: domain kind '{domain['kind']}' not in {list(domainKinds)}"
        for domain in doc["domains"]
        if domain["kind"] not in domainKinds
    ]
    return failures


def checkCanonicalNumbers(doc: dict) -> list[str]:
    failures: list[str] = []

    def scan(values: Any, label: str) -> None:
        for axis, value in enumerate(values):
            if not isCanonical(value):
                failures.append(
                    f"rule 13 {label}[{axis}]: {value!r} is not finite and on the "
                    f"{canonicalDecimals}-decimal grid"
                )

    for anchor in doc["anchors"]:
        scan(anchor["position"], f"{anchor['id']} position")
    scan(doc["coordinates"]["bounds"]["min"], "$.coordinates.bounds.min")
    scan(doc["coordinates"]["bounds"]["max"], "$.coordinates.bounds.max")
    scan(doc["camera"]["target"], "$.camera.target")
    return failures


# Rule 10 ----------------------------------------------------------------------------


def parseGlb(data: bytes) -> tuple[dict | None, list[str]]:
    """Walk the whole GLB. Return (json chunk or None, failures). Standard library only."""
    failures: list[str] = []
    if len(data) < 12:
        return None, [f"rule 10 glb: file too short ({len(data)} bytes) for a GLB header"]
    magic, version, length = struct.unpack("<4sII", data[:12])
    if magic != b"glTF":
        return None, [f"rule 10 glb: bad magic {magic!r}, expected b'glTF'"]
    if version != 2:
        failures.append(f"rule 10 glb: version {version}, expected 2")
    if length != len(data):
        failures.append(f"rule 10 glb: header length {length} != file length {len(data)}")
    chunks: list[tuple[bytes, bytes]] = []
    offset = 12
    while offset < len(data):
        if len(data) - offset < 8:
            failures.append(f"rule 10 glb: {len(data) - offset} stray bytes after the last chunk")
            break
        chunkLength, chunkType = struct.unpack("<I4s", data[offset : offset + 8])
        if chunkLength % 4:
            failures.append(
                f"rule 10 glb: chunk {len(chunks)} length {chunkLength} is not a multiple of 4"
            )
        if offset + 8 + chunkLength > len(data):
            failures.append(
                f"rule 10 glb: chunk {len(chunks)} declares {chunkLength} bytes but only "
                f"{len(data) - offset - 8} remain"
            )
            break
        chunks.append((chunkType, data[offset + 8 : offset + 8 + chunkLength]))
        offset += 8 + chunkLength
    if not chunks:
        return None, failures + ["rule 10 glb: no chunks"]
    if chunks[0][0] != b"JSON":
        return None, failures + [f"rule 10 glb: first chunk is {chunks[0][0]!r}, expected b'JSON'"]
    if len(chunks) > 2:
        failures.append(f"rule 10 glb: {len(chunks)} chunks, at most JSON plus one BIN allowed")
    if len(chunks) > 1 and chunks[1][0] != b"BIN\x00":
        failures.append(f"rule 10 glb: second chunk is {chunks[1][0]!r}, expected b'BIN\\x00'")
    try:
        parsed = parseStrict(chunks[0][1].decode("utf-8"))
    except ValueError as err:
        return None, failures + [f"rule 10 glb: JSON chunk is not valid JSON: {err}"]
    if not isinstance(parsed, dict):
        return None, failures + ["rule 10 glb: JSON chunk is not an object"]
    asset = parsed.get("asset")
    if not isinstance(asset, dict) or asset.get("version") != "2.0":
        failures.append('rule 10 glb: asset.version must be the string "2.0"')
    return parsed, failures


def checkGltfShapes(gltf: dict) -> list[str]:
    """Type guards. Returns failures; non-empty means later checks must not run."""
    failures: list[str] = []
    nodes = gltf.get("nodes")
    if not isinstance(nodes, list):
        return ["rule 10 glb:nodes: must be a list"]
    for index, entry in enumerate(nodes):
        here = f"glb:nodes[{index}]"
        if not isinstance(entry, dict):
            failures.append(f"rule 10 {here}: must be an object")
            continue
        if "name" in entry and not isinstance(entry["name"], str):
            failures.append(f"rule 10 {here}.name: must be a string")
        children = entry.get("children", [])
        if not isinstance(children, list) or not all(isIndex(c, len(nodes)) for c in children):
            failures.append(f"rule 10 {here}.children: must be a list of in-range integers")
    scenes = gltf.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        failures.append("rule 10 glb:scenes: GLB must have at least one scene")
        return failures
    for index, scene in enumerate(scenes):
        here = f"glb:scenes[{index}]"
        if not isinstance(scene, dict):
            failures.append(f"rule 10 {here}: must be an object")
            continue
        members = scene.get("nodes", [])
        if not isinstance(members, list) or not all(isIndex(n, len(nodes)) for n in members):
            failures.append(f"rule 10 {here}.nodes: must be a list of in-range integers")
    if "scene" in gltf and not isIndex(gltf["scene"], len(scenes)):
        failures.append("rule 10 glb:scene: must be an in-range scene index")
    return failures


def reachable(nodes: list, roots: list) -> set[int]:
    seen: set[int] = set()
    stack = list(roots)
    while stack:
        index = stack.pop()
        if index in seen:
            continue
        seen.add(index)
        stack.extend(nodes[index].get("children", []))
    return seen


def checkGlb(doc: dict, data: bytes) -> list[str]:
    gltf, failures = parseGlb(data)
    glb = doc["source"]["glb"]
    if glb.get("bytes") != len(data):
        failures.append(f"rule 10 source.glb.bytes: {glb.get('bytes')} != actual {len(data)}")
    actual = hashlib.sha256(data).hexdigest()
    if glb.get("sha256") != actual:
        failures.append(f"rule 10 source.glb.sha256: {glb.get('sha256')} != actual {actual}")
    if gltf is None:
        return failures
    failures.extend(checkGlbExtras(gltf))
    shapeFailures = checkGltfShapes(gltf)
    if shapeFailures:
        return failures + shapeFailures
    nodes = gltf["nodes"]
    scenes = gltf["scenes"]
    defaultScene = scenes[gltf.get("scene", 0)].get("nodes", [])
    indexByName: dict[str, int] = {}
    nameCounts: dict[str, int] = {}
    for index, entry in enumerate(nodes):
        if "name" in entry:
            indexByName.setdefault(entry["name"], index)
            nameCounts[entry["name"]] = nameCounts.get(entry["name"], 0) + 1
    hasParent = {child for entry in nodes for child in entry.get("children", [])}
    referenced = {a["node"] for a in doc["anchors"]} | {e["node"] for e in doc["supportGeometry"]}
    for name in sorted(referenced):
        if nameCounts.get(name, 0) > 1:
            failures.append(
                f"rule 10 node '{name}': name occurs {nameCounts[name]} times in the GLB; "
                "referenced node names must be unique"
            )
    for anchor in doc["anchors"]:
        index = indexByName.get(anchor["node"])
        if index is None:
            failures.append(f"rule 10 {anchor['id']}: node '{anchor['node']}' not in GLB")
            continue
        if index in hasParent:
            failures.append(
                f"rule 10 {anchor['id']}: node '{anchor['node']}' has a parent; anchor nodes "
                "must be root-level"
            )
            continue
        if index not in defaultScene:
            failures.append(
                f"rule 10 {anchor['id']}: node '{anchor['node']}' is not listed in the default "
                "scene's nodes"
            )
            continue
        if "matrix" in nodes[index]:
            failures.append(
                f"rule 10 {anchor['id']}: node '{anchor['node']}' carries a matrix; anchor "
                "nodes must use translation, not matrix"
            )
            continue
        translation = nodes[index].get("translation", [0, 0, 0])
        if not (
            isinstance(translation, list)
            and len(translation) == 3
            and all(isReal(v) and math.isfinite(v) for v in translation)
        ):
            failures.append(
                f"rule 10 {anchor['id']}: node '{anchor['node']}' translation must be three "
                "finite numbers"
            )
        elif any(abs(a - b) > glbPositionTolerance for a, b in zip(translation, anchor["position"])):
            failures.append(
                f"rule 10 {anchor['id']}: node translation {translation} != position "
                f"{anchor['position']}"
            )
    inScene = reachable(nodes, defaultScene)
    for index, entry in enumerate(doc["supportGeometry"]):
        support = indexByName.get(entry["node"])
        if support is None:
            failures.append(
                f"rule 10 $.supportGeometry[{index}]: node '{entry['node']}' not in GLB"
            )
        elif support not in inScene:
            failures.append(
                f"rule 10 $.supportGeometry[{index}]: node '{entry['node']}' is not reachable "
                "from the default scene"
            )
    return failures


# Rule 11 ----------------------------------------------------------------------------


def previousSkipNote(doc: dict, previous: dict) -> str | None:
    if doc["anchorSet"] == previous["anchorSet"] and doc["version"] != previous["version"]:
        return (
            f"rule 11 skipped: version {doc['version']} differs from previous version "
            f"{previous['version']} (a new version may move or remove anchors)"
        )
    return None


def checkPrevious(doc: dict, previous: dict) -> list[str]:
    if doc["anchorSet"] != previous["anchorSet"]:
        return [
            f"rule 11 $.anchorSet: '{doc['anchorSet']}' != previous '{previous['anchorSet']}'"
        ]
    if doc["version"] != previous["version"]:
        return []
    failures: list[str] = []
    current = {anchor["id"]: anchor for anchor in doc["anchors"]}
    previousIds = {anchor["id"] for anchor in previous["anchors"]}
    appended = set(current) != previousIds
    if doc["revision"] < previous["revision"]:
        failures.append(
            f"rule 11 $.revision: {doc['revision']} is lower than previous {previous['revision']}"
        )
    elif appended and doc["revision"] == previous["revision"]:
        failures.append(
            f"rule 11 $.revision: anchors differ from previous but revision is still "
            f"{doc['revision']}; appending anchors needs a higher revision"
        )
    for old in previous["anchors"]:
        new = current.get(old["id"])
        if new is None:
            failures.append(f"rule 11 {old['id']}: anchor removed within version {doc['version']}")
            continue
        for field in ("domain", "slot", "kind"):
            if new.get(field) != old.get(field):
                failures.append(
                    f"rule 11 {old['id']}: {field} changed {old.get(field)!r} -> "
                    f"{new.get(field)!r}"
                )
        if new["position"] != old["position"]:
            failures.append(
                f"rule 11 {old['id']}: position moved {old['position']} -> {new['position']}"
            )
    return failures


# Rule 12 ----------------------------------------------------------------------------


def capacityReport(doc: dict, nodeCount: int) -> str:
    total = totalCapacity(doc)
    overflow = max(0, nodeCount - total)
    return (
        f"CAPACITY: {nodeCount} nodes against total capacity {total} (slotted anchors only) "
        f"across {len(doc['domains'])} domains: {overflow} would overflow "
        "(total-capacity bound; per-domain overflow depends on the domain binding)"
    )


# Rules 14 and 15 -------------------------------------------------------------------

placementSchema = "gaia.scene-placement/v0"
placementKeys = frozenset({"schema", "tree", "anchorSetRef", "domains", "unplaced"})
minimumAlphabeticalRun = 5


def isMonotone(keys: list) -> bool:
    """Non-decreasing or non-increasing, with at least two distinct values."""
    if len(set(keys)) < 2:
        return False
    return keys == sorted(keys) or keys == sorted(keys, reverse=True)


def alphabeticalKey(items: list[str]) -> str | None:
    """Return 'ID' or 'name' if the list is ordered under that key (as UTF-8 bytes or
    casefolded), else None. The name is the part after the last slash."""
    for label, pick in (("ID", lambda item: item), ("name", lambda item: item.rsplit("/", 1)[-1])):
        for fold in (False, True):
            keys = [
                (pick(item).casefold() if fold else pick(item)).encode("utf-8") for item in items
            ]
            if isMonotone(keys):
                return label
    return None


def checkPlacement(doc: dict, placement: dict, label: str = "placement") -> list[str]:
    """Rules 14 and 15. Reads both arguments, changes neither. The placement is graph data
    owned by the projection; it is only used here to test that the package can take it."""
    failures: list[str] = []
    for key in sorted(set(placement) - placementKeys):
        failures.append(f"rule 14 {label}:$.{key}: unknown top-level key")
    if placement.get("schema") != placementSchema:
        failures.append(f"rule 14 {label}:$.schema: must be '{placementSchema}'")
    if placement.get("tree") != doc["tree"]:
        failures.append(
            f"rule 14 {label}:$.tree: {placement.get('tree')!r} != package tree {doc['tree']!r}"
        )
    expectedRef = f"{doc['anchorSet']}-v{doc['version']}"
    if placement.get("anchorSetRef") != expectedRef:
        failures.append(
            f"rule 14 {label}:$.anchorSetRef: {placement.get('anchorSetRef')!r} != '{expectedRef}'"
        )
    domains = placement.get("domains")
    unplaced = placement.get("unplaced")
    lists: dict[str, list] = {}
    if not isinstance(domains, dict):
        failures.append(f"rule 14 {label}:$.domains: must be an object of domain id to list")
    else:
        declared = {domain["id"] for domain in doc["domains"]}
        for domainId, items in domains.items():
            if domainId not in declared:
                failures.append(f"rule 14 {label}:$.domains.{domainId}: not a declared domain")
            if not isinstance(items, list):
                failures.append(f"rule 14 {label}:$.domains.{domainId}: must be a list")
            else:
                lists[f"domains.{domainId}"] = items
    if not isinstance(unplaced, list):
        failures.append(f"rule 14 {label}:$.unplaced: must be a list")
    else:
        lists["unplaced"] = unplaced
    seen: dict[str, str] = {}
    for where, items in lists.items():
        for index, item in enumerate(items):
            if not isinstance(item, str) or not item:
                failures.append(f"rule 14 {label}:$.{where}[{index}]: must be a non-empty string")
            elif item in seen:
                failures.append(
                    f"rule 14 {label}:$.{where}[{index}]: '{item}' already listed at $.{seen[item]}"
                )
            else:
                seen[item] = where
    if placement.get("tree") == "arbor":
        for where, items in lists.items():
            if where == "unplaced" or len(items) < minimumAlphabeticalRun:
                continue
            if not all(isinstance(item, str) for item in items):
                continue
            matched = alphabeticalKey(items)
            if matched:
                failures.append(
                    f"rule 15 {label}:$.{where}: {len(items)} skills in exact ascending or "
                    f"descending skill {matched} order; founder ruling 2026-11-27: Arbor skills "
                    "are never ordered alphabetically or by ID or name, Arbor order must come "
                    "from the projection"
                )
    return failures


def placementReport(doc: dict, placement: dict, label: str = "placement") -> list[str]:
    """Report lines for a placement that passed rule 14: drawn and overflow per domain."""
    lines: list[str] = []
    domains = placement["domains"]
    for domain in doc["domains"]:
        count = len(domains.get(domain["id"], []))
        drawn = min(count, domain["capacity"])
        lines.append(
            f"PLACEMENT {label}: domain {domain['id']}: {count} skills, capacity "
            f"{domain['capacity']}, {drawn} drawn, {count - drawn} overflow"
        )
    lines.append(f"PLACEMENT {label}: {len(placement['unplaced'])} unplaced")
    return lines


# Orchestration ----------------------------------------------------------------------


def checkDocument(doc: Any) -> list[str]:
    """Rules 1 to 9 and 13. Stops after the schema if it fails."""
    schemaFailures = checkSchema(doc)
    forbidden = checkForbiddenKeys(doc)
    if schemaFailures:
        return forbidden + schemaFailures
    failures = forbidden
    for check in (
        checkAnchorIds, checkDomains, checkSlots, checkOverflow,
        checkBounds, checkSupport, checkKinds, checkCanonicalNumbers,
    ):
        failures.extend(check(doc))
    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate a scene anchors file (candidate format for #2463)."
    )
    parser.add_argument("anchors", help="anchors JSON file")
    parser.add_argument("--glb", help="GLB file to cross-check (rule 10)")
    parser.add_argument("--previous", help="older anchors file, same anchorSet (rule 11)")
    parser.add_argument(
        "--placement", action="append", default=[],
        help="projection placement file to test against the package (rules 14 and 15); repeatable",
    )
    parser.add_argument("--nodes", type=int, help="node count for the capacity report (rule 12)")
    args = parser.parse_args(argv)
    if args.nodes is not None and args.nodes < 0:
        parser.error("--nodes must be 0 or more")

    try:
        doc = loadJson(args.anchors)
        glbData = None
        if args.glb:
            try:
                glbData = Path(args.glb).read_bytes()
            except OSError as err:
                raise InputError(f"cannot read GLB {args.glb}: {err}") from err
        previous = loadJson(args.previous) if args.previous else None
        placements = [(path, loadJson(path)) for path in args.placement]
        for path, content in placements:
            if not isinstance(content, dict):
                raise InputError(f"placement file {path} is not a JSON object")
    except InputError as err:
        print(f"ERROR: {err}")
        return 2

    schemaValid = not checkSchema(doc)
    failures = checkDocument(doc)
    notes: list[str] = []
    if schemaValid:
        if glbData is not None:
            failures.extend(checkGlb(doc, glbData))
        if previous is not None:
            previousFailures = checkSchema(previous)
            if previousFailures:
                failures.extend(f"rule 11 previous file: {line}" for line in previousFailures)
            else:
                failures.extend(checkPrevious(doc, previous))
                note = previousSkipNote(doc, previous)
                if note:
                    notes.append(note)

    reports: list[str] = []
    if schemaValid:
        for path, content in placements:
            label = Path(path).name
            placementFailures = checkPlacement(doc, content, label)
            failures.extend(placementFailures)
            if not any(f.startswith("rule 14 ") for f in placementFailures):
                reports.extend(placementReport(doc, content, label))

    for note in notes:
        print(f"NOTE: {note}")
    for failure in failures:
        print(f"FAIL {failure}")
    if failures:
        print(f"{len(failures)} failure(s)")
    else:
        print(
            f"OK: {anchorSetRef(doc)}, {len(doc['anchors'])} anchors, "
            f"{len(doc['domains'])} domains, total capacity {totalCapacity(doc)}"
        )
    for line in reports:
        print(line)
    if args.nodes is not None and schemaValid:
        print(capacityReport(doc, args.nodes))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
