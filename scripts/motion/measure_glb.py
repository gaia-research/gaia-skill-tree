#!/usr/bin/env python3
"""
scripts/motion/measure_glb.py — measure an exported GLB for the contract's budget section.

BLENDER-CANON.md section 8 sets budgets from a measured baseline of the real export. This
script produces that baseline: file bytes, SHA-256, gzip and brotli bytes, chunk sizes, object
counts (nodes, meshes, primitives as the draw-call proxy, materials, textures, images, samplers,
animations, skins, cameras), total vertices and triangles, lines and points primitives,
extensions, embedded versus external images, and accessor-local POSITION bounds.

CANDIDATE TOOLING for gaia-skill-tree issue #2463. Standard library only; the optional brotli
number comes from the `brotli` command-line tool at quality 11 and is never estimated.

It does NOT measure frame time, GPU memory, texture decode size or world-space bounds (bounds
are accessor-local: node transforms are not applied; vertices and triangles are counted per
primitive, not multiplied by node instancing).

Usage:
    python scripts/motion/measure_glb.py <file.glb> [--json OUT.json] [--label NAME]

Exit 0 on a measured file; exit 1 if the GLB fails the chunk and header checks of
check_scene_anchors.parseGlb (the failures are printed); exit 2 on a usage error or an
unreadable file. The JSON output has no timestamps and no absolute paths, so measuring the
same file twice gives byte-identical output.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import shutil
import struct
import subprocess
import sys
from pathlib import Path
from typing import Any

try:
    from scripts.motion.check_scene_anchors import isIndex, isReal, parseGlb
except ImportError:  # run as a script: only this folder is on sys.path
    from check_scene_anchors import isIndex, isReal, parseGlb  # type: ignore[no-redef]

toolName = "measure_glb.py"
brotliAbsent = "not measured (brotli CLI absent)"
objectKeys = (
    "nodes", "meshes", "materials", "textures", "images", "samplers",
    "animations", "skins", "cameras",
)
notMeasured = ["frame time", "GPU memory", "texture decode size", "world-space bounds"]
boundsNote = "accessor-local POSITION min/max; node transforms are not applied"


def brotliBytes(data: bytes, warnings: list[str]) -> int | str:
    if shutil.which("brotli") is None:
        return brotliAbsent
    try:
        done = subprocess.run(
            ["brotli", "-q", "11", "-c"], input=data, capture_output=True, check=False
        )
    except OSError as err:
        warnings.append(f"brotli CLI could not run: {err}")
        return "not measured (brotli CLI failed)"
    if done.returncode != 0:
        warnings.append(f"brotli CLI exited {done.returncode}")
        return "not measured (brotli CLI failed)"
    return len(done.stdout)


def chunkSizes(data: bytes) -> tuple[int, int]:
    """JSON and BIN chunk data bytes. Call only after parseGlb accepted the file."""
    jsonLength = struct.unpack("<I", data[12:16])[0]
    nextOffset = 20 + jsonLength
    binLength = struct.unpack("<I", data[nextOffset : nextOffset + 4])[0] if (
        len(data) >= nextOffset + 8
    ) else 0
    return jsonLength, binLength


def listOf(gltf: dict, key: str, warnings: list[str]) -> list:
    value = gltf.get(key, [])
    if not isinstance(value, list):
        warnings.append(f"{key}: not a list, counted as 0")
        return []
    return value


def stringList(gltf: dict, key: str, warnings: list[str]) -> list[str]:
    value = gltf.get(key, [])
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        warnings.append(f"{key}: not a list of strings, reported as empty")
        return []
    return list(value)


def measureGltf(gltf: dict, warnings: list[str]) -> dict:
    counts = {key: len(listOf(gltf, key, warnings)) for key in objectKeys}
    accessors = listOf(gltf, "accessors", warnings)
    bufferViews = listOf(gltf, "bufferViews", warnings)

    def accessorCount(index: Any, where: str) -> int | None:
        if not isIndex(index, len(accessors)) or not isinstance(accessors[index], dict):
            warnings.append(f"{where}: accessor index {index!r} is missing or malformed")
            return None
        count = accessors[index].get("count")
        if not isinstance(count, int) or isinstance(count, bool) or count < 0:
            warnings.append(f"{where}: accessor {index} has no valid count")
            return None
        return count

    primitives = vertices = triangles = linesPrimitives = pointsPrimitives = 0
    boundsLow: list[float] | None = None
    boundsHigh: list[float] | None = None
    positionAccessors = withBounds = 0
    for meshIndex, mesh in enumerate(listOf(gltf, "meshes", warnings)):
        meshPrimitives = mesh.get("primitives", []) if isinstance(mesh, dict) else None
        if not isinstance(meshPrimitives, list):
            warnings.append(f"meshes[{meshIndex}]: primitives missing or not a list")
            continue
        for primIndex, prim in enumerate(meshPrimitives):
            where = f"meshes[{meshIndex}].primitives[{primIndex}]"
            primitives += 1
            if not isinstance(prim, dict):
                warnings.append(f"{where}: not an object")
                continue
            attributes = prim.get("attributes")
            positionIndex = attributes.get("POSITION") if isinstance(attributes, dict) else None
            if positionIndex is None:
                warnings.append(f"{where}: no POSITION attribute")
                positionCount = None
            else:
                positionCount = accessorCount(positionIndex, f"{where}.POSITION")
                if positionCount is not None:
                    vertices += positionCount
                    positionAccessors += 1
                    accessor = accessors[positionIndex]
                    low, high = accessor.get("min"), accessor.get("max")
                    if all(
                        isinstance(v, list) and len(v) == 3
                        and all(isReal(x) and math.isfinite(x) for x in v)
                        for v in (low, high)
                    ):
                        withBounds += 1
                        boundsLow = low if boundsLow is None else [
                            min(a, b) for a, b in zip(boundsLow, low)]
                        boundsHigh = high if boundsHigh is None else [
                            max(a, b) for a, b in zip(boundsHigh, high)]
            mode = prim.get("mode", 4)
            if mode in (0,) and not isinstance(mode, bool):
                pointsPrimitives += 1
                continue
            if mode in (1, 2, 3) and not isinstance(mode, bool):
                linesPrimitives += 1
                continue
            if mode not in (4, 5, 6) or isinstance(mode, bool):
                warnings.append(f"{where}: unknown mode {mode!r}, no triangles counted")
                continue
            if "indices" in prim:
                elements = accessorCount(prim["indices"], f"{where}.indices")
            else:
                elements = positionCount
            if elements is None:
                warnings.append(f"{where}: element count unknown, no triangles counted")
            elif mode == 4:
                triangles += elements // 3
            else:
                triangles += max(elements - 2, 0)

    embedded = external = dataUri = embeddedBytes = 0
    for index, image in enumerate(listOf(gltf, "images", warnings)):
        if not isinstance(image, dict):
            warnings.append(f"images[{index}]: not an object")
        elif "bufferView" in image:
            embedded += 1
            view = image["bufferView"]
            length = bufferViews[view].get("byteLength") if (
                isIndex(view, len(bufferViews)) and isinstance(bufferViews[view], dict)
            ) else None
            if isinstance(length, int) and not isinstance(length, bool):
                embeddedBytes += length
            else:
                warnings.append(f"images[{index}]: bufferView {view!r} missing or malformed")
        elif isinstance(image.get("uri"), str):
            if image["uri"].startswith("data:"):
                dataUri += 1
            else:
                external += 1
        else:
            warnings.append(f"images[{index}]: neither bufferView nor uri")
    if positionAccessors and withBounds < positionAccessors:
        warnings.append(
            f"{positionAccessors - withBounds} POSITION accessor(s) lack min/max; bounds are partial"
        )
    bounds = None
    if boundsLow is not None and boundsHigh is not None:
        bounds = {"min": boundsLow, "max": boundsHigh, "note": boundsNote}
    return {
        **counts,
        "primitives": primitives,
        "vertices": vertices,
        "triangles": triangles,
        "linesPrimitives": linesPrimitives,
        "pointsPrimitives": pointsPrimitives,
        "extensionsUsed": stringList(gltf, "extensionsUsed", warnings),
        "extensionsRequired": stringList(gltf, "extensionsRequired", warnings),
        "imagesEmbedded": embedded,
        "imagesExternal": external,
        "imagesDataUri": dataUri,
        "embeddedImageBytes": embeddedBytes,
        "boundsAccessorLocal": bounds,
    }


def measureGlb(data: bytes, fileName: str, label: str | None = None) -> tuple[dict | None, list[str]]:
    """Return (measurement or None, parse failures)."""
    gltf, failures = parseGlb(data)
    if gltf is None or failures:
        return None, failures
    warnings: list[str] = []
    jsonBytes, binBytes = chunkSizes(data)
    report = {
        "label": label,
        "file": fileName,
        "tool": toolName,
        "fileBytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "gzipBytes": len(gzip.compress(data, compresslevel=9, mtime=0)),
        "brotliBytes": brotliBytes(data, warnings),
        "jsonChunkBytes": jsonBytes,
        "binChunkBytes": binBytes,
        **measureGltf(gltf, warnings),
        "notMeasured": notMeasured,
        "warnings": warnings,
    }
    return report, []


def formatValue(value: Any) -> str:
    if isinstance(value, list):
        return ", ".join(str(v) for v in value) if value else "none"
    if isinstance(value, dict):
        return f"min {value['min']} max {value['max']} ({value['note']})"
    return "none" if value is None else str(value)


def formatTable(report: dict) -> str:
    rows = [(key, formatValue(value)) for key, value in report.items() if key != "warnings"]
    width = max(len(key) for key, _ in rows)
    lines = [f"{key.ljust(width)}  {value}" for key, value in rows]
    lines += [f"{'warning'.ljust(width)}  {w}" for w in report["warnings"]]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Measure a GLB for the budget baseline (candidate tooling for #2463)."
    )
    parser.add_argument("glb", help="GLB file to measure")
    parser.add_argument("--json", dest="jsonOut", help="also write the measurement as JSON")
    parser.add_argument("--label", help="free-text label stored in the output")
    args = parser.parse_args(argv)
    try:
        data = Path(args.glb).read_bytes()
    except OSError as err:
        print(f"ERROR: cannot read {args.glb}: {err}")
        return 2
    report, failures = measureGlb(data, Path(args.glb).name, args.label)
    if report is None:
        for failure in failures:
            print(f"FAIL {failure}")
        return 1
    if args.jsonOut:
        try:
            Path(args.jsonOut).write_text(
                json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
        except OSError as err:
            print(f"ERROR: cannot write {args.jsonOut}: {err}")
            return 2
    print(formatTable(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
