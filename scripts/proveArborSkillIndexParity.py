"""Offline, one-time migration proof against Skill Heaven's historical index.

Pass the original Tree projection bytes, reviewed expansions, and committed
Skill Heaven baseline as local files. This writes and publishes nothing.
"""

import argparse
import hashlib
import json
import re
from pathlib import Path

from gaia_cli.arborSkillIndex import buildSkillIndex, serializeSkillIndex

REVISION = "dc07528884a759dbd3668d4a0007469265ab396f"
SOURCE_DIGEST = "sha256:6e6d6513428c6f7654e2098712cd4939c2a4cc7c5c3ccfb3394b984a75b55b10"
ENVELOPE = {
    "schema": "gaia.skill-index/v2",
    "generatedAt": "2026-10-30T16:08:17.792Z",
    "source": "https://gaiaskilltree.com",
    "sourceDigest": SOURCE_DIGEST,
    "sourceRevision": REVISION,
    "sourceVersion": "v8.29.1",
    "sourceWorkflow": "gaia-skill-tree/scripts/generateNamedIndex.py -> docs/graph/named/index.json",
    "builder": {"version": "skill-index-builder/0.1.0", "expansion": "generated"},
}
DOCS = 400


def sha256Hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def requireThat(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(message)


def compareBytes(label: str, actual: bytes, reference: bytes) -> None:
    print(f"{label}:\n  built    {sha256Hex(actual)}\n  baseline {sha256Hex(reference)}", flush=True)
    if actual != reference:
        offset = next(
            (i for i, pair in enumerate(zip(actual, reference)) if pair[0] != pair[1]),
            min(len(actual), len(reference)),
        )
        line = reference[:offset].count(b"\n") + 1
        raise SystemExit(f"First differing byte at offset {offset} (baseline line {line})")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("projection", type=Path)
    parser.add_argument("expansions", type=Path)
    parser.add_argument("baseline", type=Path)
    args = parser.parse_args()

    projection = args.projection.read_bytes()
    projectionDigest = "sha256:" + sha256Hex(projection)
    print(f"Original named projection: {projectionDigest}")
    requireThat(
        projectionDigest == SOURCE_DIGEST, f"Expected the original Tree projection at {REVISION}"
    )
    expansions = args.expansions.read_bytes()
    rawBaseline = args.baseline.read_bytes()
    print(f"Reviewed expansions: {sha256Hex(expansions)}")
    print(f"Unfiltered baseline: {sha256Hex(rawBaseline)}")
    baseline = json.loads(rawBaseline)
    requireThat(
        {k: v for k, v in baseline.items() if k not in ("docs", "stats")} == ENVELOPE,
        "Unexpected historical baseline envelope",
    )
    stats = baseline["stats"]
    requireThat(stats["docs"] == len(baseline["docs"]) == DOCS, f"Expected {DOCS} baseline docs")
    requireThat(
        list(stats)[-2:] == ["floor", "floorCalibration"], "Missing historical floor fields/order"
    )
    for doc in baseline["docs"]:
        keys = list(doc)
        requireThat(
            doc.get("invocation") == "any" and keys[keys.index("links") + 1] == "invocation",
            f"Missing historical invocation placeholder/order for {doc['id']}",
        )

    # Independently remove the legacy fields from the raw baseline, keeping all
    # other bytes (no reserialization of the reference through Tree code).
    noFloors, count = re.subn(
        rb',\n    "floor": [^\n]+,\n    "floorCalibration": \{\n.*?\n    \}(?=\n  \},\n  "docs":)',
        b"",
        rawBaseline,
        flags=re.S,
    )
    requireThat(count == 1, "Expected exactly one raw floor block")
    del stats["floor"], stats["floorCalibration"]
    requireThat(json.loads(noFloors) == baseline, "Raw floor deletion changed other data")
    publishedReference, count = re.subn(
        rb'^      "invocation": "any",\n', b"", noFloors, flags=re.M
    )
    requireThat(count == DOCS, f"Expected exactly {DOCS} raw invocation lines")
    for doc in baseline["docs"]:
        del doc["invocation"]
    requireThat(
        json.loads(publishedReference) == baseline, "Raw invocation deletion changed other data"
    )

    index = buildSkillIndex(
        json.loads(projection),
        json.loads(expansions),
        sourceDigest=projectionDigest,
        sourceRevision=REVISION,
        generatedAt=ENVELOPE["generatedAt"],
        sourceVersion=ENVELOPE["sourceVersion"],
        sourceWorkflow=ENVELOPE["sourceWorkflow"],
        builderVersion=ENVELOPE["builder"]["version"],
    )
    # Production output is checked directly. The following compatibility
    # view is only a test fixture, never an output of the Tree builder.
    compareBytes(
        "Published output (no floors or invocation)",
        serializeSkillIndex(index),
        publishedReference,
    )
    legacyDocs = []
    for doc in index["docs"]:
        legacyDoc = {}
        for key, value in doc.items():
            legacyDoc[key] = value
            if key == "links":
                legacyDoc["invocation"] = "any"
        legacyDocs.append(legacyDoc)
    compareBytes(
        "Historical wire shape (no floors)",
        serializeSkillIndex({**index, "docs": legacyDocs}),
        noFloors,
    )
    print(f"PASS: both byte comparisons; all {DOCS} legacy invocation placeholders accounted for.")


if __name__ == "__main__":
    main()
