#!/usr/bin/env python3
"""
scripts/motion/check_scene_anchors.py — validator for the "scene anchors" file.

A Blender art package hands the website one small JSON file that lists where a node
may be drawn in the scene (anonymous anchor slots grouped into attachment domains),
plus the scene bounds, reference camera and support geometry. This script checks
that file against the twelve v0 rules: JSON Schema, forbidden graph keys, anchor ID
format, domain and slot integrity, overflow anchors, bounds, support geometry, kind
enums, optional GLB cross-checks, optional append-only comparison with an older file,
and an optional capacity report.

CANDIDATE TOOLING for gaia-skill-tree issue #2463. The format and this checker are
not a ratified registry schema.

Usage:
    python scripts/motion/check_scene_anchors.py <anchors.json> [--glb FILE]
        [--previous FILE] [--nodes N]

Exit 0 if clean; exit 1 if any rule fails (one failure per line, naming the rule and
the offending anchor ID or JSON path); exit 2 on a usage error or unreadable or
unparseable input. If the JSON Schema fails, only the schema errors are reported,
because later rules assume the shape.
"""

from __future__ import annotations

import argparse
import hashlib
import json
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
anchorKinds = ("terminal", "pad", "junction", "root")
domainKinds = ("depth-plane", "ground-plane", "branch", "canopy", "root")
glbPositionTolerance = 1e-4
previousPositionTolerance = 1e-6


class InputError(Exception):
    """Unreadable or unparseable input (exit code 2)."""


def formatPath(parts: Any) -> str:
    out = "$"
    for part in parts:
        out += f"[{part}]" if isinstance(part, int) else f".{part}"
    return out


def loadJson(path: Path | str) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        raise InputError(f"cannot read JSON from {path}: {err}") from err


def anchorSetRef(doc: dict) -> str:
    return f"{doc['anchorSet']}-v{doc['version']} (revision {doc['revision']})"


# Rule 2 -----------------------------------------------------------------------------


def checkForbiddenKeys(node: Any, path: tuple = ()) -> list[str]:
    failures: list[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            here = path + (key,)
            if key in forbiddenKeys:
                failures.append(
                    f"rule 2 {formatPath(here)}: key '{key}' is graph data and does not "
                    "belong in an art package"
                )
            failures.extend(checkForbiddenKeys(value, here))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            failures.extend(checkForbiddenKeys(value, path + (index,)))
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


# Rules 3 to 9 -----------------------------------------------------------------------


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
    used = {anchor["domain"] for anchor in doc["anchors"]}
    for anchor in doc["anchors"]:
        if anchor["domain"] not in declared:
            failures.append(f"rule 4 {anchor['id']}: domain '{anchor['domain']}' is not declared")
    for domainId in sorted(declared - used):
        failures.append(f"rule 4 {domainId}: domain has no anchors")
    return failures


def checkSlots(doc: dict) -> list[str]:
    failures: list[str] = []
    slotsByDomain: dict[str, list[int]] = {}
    for anchor in doc["anchors"]:
        slotsByDomain.setdefault(anchor["domain"], []).append(anchor["slot"])
    for domain in doc["domains"]:
        slots = slotsByDomain.get(domain["id"])
        if not slots:
            continue  # rule 4 reports a domain with no anchors
        count = len(slots)
        if sorted(slots) != list(range(count)):
            failures.append(
                f"rule 5 {domain['id']}: slots {sorted(slots)} are not exactly 0..{count - 1}"
            )
        if domain["capacity"] != count:
            failures.append(
                f"rule 5 {domain['id']}: capacity {domain['capacity']} != anchor count {count}"
            )
    return failures


def checkOverflow(doc: dict) -> list[str]:
    failures: list[str] = []
    domainOf = {anchor["id"]: anchor["domain"] for anchor in doc["anchors"]}
    for domain in doc["domains"]:
        target = domain["overflowAnchor"]
        if target not in domainOf:
            failures.append(f"rule 6 {domain['id']}: overflowAnchor '{target}' is not an anchor")
        elif domainOf[target] != domain["id"]:
            failures.append(
                f"rule 6 {domain['id']}: overflowAnchor '{target}' belongs to domain "
                f"'{domainOf[target]}'"
            )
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


# Rule 10 ----------------------------------------------------------------------------


def parseGlb(data: bytes) -> tuple[dict | None, list[str]]:
    """Return (json chunk, failures). Standard library only."""
    if len(data) < 20:
        return None, [f"rule 10 glb: file too short ({len(data)} bytes) for a GLB"]
    magic, version, length = struct.unpack("<4sII", data[:12])
    failures: list[str] = []
    if magic != b"glTF":
        return None, [f"rule 10 glb: bad magic {magic!r}, expected b'glTF'"]
    if version != 2:
        failures.append(f"rule 10 glb: version {version}, expected 2")
    if length != len(data):
        failures.append(f"rule 10 glb: header length {length} != file length {len(data)}")
    chunkLength, chunkType = struct.unpack("<I4s", data[12:20])
    if chunkType != b"JSON":
        return None, failures + [f"rule 10 glb: first chunk is {chunkType!r}, expected b'JSON'"]
    body = data[20 : 20 + chunkLength]
    if len(body) != chunkLength:
        return None, failures + ["rule 10 glb: JSON chunk runs past end of file"]
    try:
        parsed = json.loads(body.decode("utf-8"))
    except ValueError as err:
        return None, failures + [f"rule 10 glb: JSON chunk is not valid JSON: {err}"]
    if not isinstance(parsed, dict):
        return None, failures + ["rule 10 glb: JSON chunk is not an object"]
    return parsed, failures


def checkGlb(doc: dict, data: bytes) -> list[str]:
    gltf, failures = parseGlb(data)
    glb = doc["source"]["glb"]
    if "bytes" in glb and glb["bytes"] != len(data):
        failures.append(f"rule 10 source.glb.bytes: {glb['bytes']} != actual {len(data)}")
    if "sha256" in glb:
        actual = hashlib.sha256(data).hexdigest()
        if glb["sha256"] != actual:
            failures.append(f"rule 10 source.glb.sha256: {glb['sha256']} != actual {actual}")
    if gltf is None:
        return failures
    nodes = gltf.get("nodes", [])
    indexByName: dict[str, int] = {}
    nameCounts: dict[str, int] = {}
    for index, entry in enumerate(nodes):
        if isinstance(entry, dict) and "name" in entry:
            indexByName.setdefault(entry["name"], index)
            nameCounts[entry["name"]] = nameCounts.get(entry["name"], 0) + 1
    hasParent = {
        child
        for entry in nodes
        if isinstance(entry, dict)
        for child in entry.get("children", [])
    }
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
        if "matrix" in nodes[index]:
            failures.append(
                f"rule 10 {anchor['id']}: node '{anchor['node']}' carries a matrix; anchor "
                "nodes must use translation, not matrix"
            )
            continue
        translation = nodes[index].get("translation", [0, 0, 0])
        if len(translation) != 3 or any(
            abs(a - b) > glbPositionTolerance for a, b in zip(translation, anchor["position"])
        ):
            failures.append(
                f"rule 10 {anchor['id']}: node translation {translation} != position "
                f"{anchor['position']}"
            )
    for index, entry in enumerate(doc["supportGeometry"]):
        if entry["node"] not in indexByName:
            failures.append(
                f"rule 10 $.supportGeometry[{index}]: node '{entry['node']}' not in GLB"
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
    if doc["revision"] < previous["revision"]:
        failures.append(
            f"rule 11 $.revision: {doc['revision']} is lower than previous {previous['revision']}"
        )
    current = {anchor["id"]: anchor for anchor in doc["anchors"]}
    for old in previous["anchors"]:
        new = current.get(old["id"])
        if new is None:
            failures.append(f"rule 11 {old['id']}: anchor removed within version {doc['version']}")
            continue
        for field in ("domain", "slot", "kind"):
            if new[field] != old[field]:
                failures.append(
                    f"rule 11 {old['id']}: {field} changed {old[field]!r} -> {new[field]!r}"
                )
        if any(
            abs(a - b) > previousPositionTolerance for a, b in zip(new["position"], old["position"])
        ):
            failures.append(
                f"rule 11 {old['id']}: position moved {old['position']} -> {new['position']}"
            )
    return failures


# Rule 12 ----------------------------------------------------------------------------


def capacityReport(doc: dict, nodeCount: int) -> str:
    total = sum(domain["capacity"] for domain in doc["domains"])
    overflow = max(0, nodeCount - total)
    return (
        f"CAPACITY: {nodeCount} nodes against total capacity {total} across "
        f"{len(doc['domains'])} domains: {overflow} would overflow "
        "(total-capacity bound; per-domain overflow depends on the domain binding)"
    )


# Orchestration ----------------------------------------------------------------------


def checkDocument(doc: Any) -> list[str]:
    """Rules 1 to 9. Stops after the schema if it fails."""
    schemaFailures = checkSchema(doc)
    forbidden = checkForbiddenKeys(doc)
    if schemaFailures:
        return forbidden + schemaFailures
    failures = forbidden
    for check in (
        checkAnchorIds, checkDomains, checkSlots, checkOverflow,
        checkBounds, checkSupport, checkKinds,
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
    parser.add_argument("--nodes", type=int, help="node count for the capacity report (rule 12)")
    args = parser.parse_args(argv)
    if args.nodes is not None and args.nodes < 0:
        parser.error("--nodes must be 0 or more")

    try:
        doc = loadJson(args.anchors)
        glbData = Path(args.glb).read_bytes() if args.glb else None
        previous = loadJson(args.previous) if args.previous else None
    except OSError as err:
        print(f"ERROR: {err}")
        return 2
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

    for note in notes:
        print(f"NOTE: {note}")
    for failure in failures:
        print(f"FAIL {failure}")
    if failures:
        print(f"{len(failures)} failure(s)")
    else:
        total = sum(domain["capacity"] for domain in doc["domains"])
        print(
            f"OK: {anchorSetRef(doc)}, {len(doc['anchors'])} anchors, "
            f"{len(doc['domains'])} domains, total capacity {total}"
        )
    if args.nodes is not None and schemaValid:
        print(capacityReport(doc, args.nodes))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
