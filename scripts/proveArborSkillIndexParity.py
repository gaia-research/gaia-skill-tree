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


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(message)


def _compare(label: str, actual: bytes, reference: bytes) -> None:
    print(f"{label}:\n  built    {_sha256(actual)}\n  baseline {_sha256(reference)}", flush=True)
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
    projection_digest = "sha256:" + _sha256(projection)
    print(f"Original named projection: {projection_digest}")
    _require(
        projection_digest == SOURCE_DIGEST, f"Expected the original Tree projection at {REVISION}"
    )
    expansions = args.expansions.read_bytes()
    raw_baseline = args.baseline.read_bytes()
    print(f"Reviewed expansions: {_sha256(expansions)}")
    print(f"Unfiltered baseline: {_sha256(raw_baseline)}")
    baseline = json.loads(raw_baseline)
    _require(
        {k: v for k, v in baseline.items() if k not in ("docs", "stats")} == ENVELOPE,
        "Unexpected historical baseline envelope",
    )
    stats = baseline["stats"]
    _require(stats["docs"] == len(baseline["docs"]) == DOCS, f"Expected {DOCS} baseline docs")
    _require(
        list(stats)[-2:] == ["floor", "floorCalibration"], "Missing historical floor fields/order"
    )
    for doc in baseline["docs"]:
        keys = list(doc)
        _require(
            doc.get("invocation") == "any" and keys[keys.index("links") + 1] == "invocation",
            f"Missing historical invocation placeholder/order for {doc['id']}",
        )

    # Independently remove the legacy fields from the raw baseline, keeping all
    # other bytes (no reserialization of the reference through Tree code).
    no_floors, count = re.subn(
        rb',\n    "floor": [^\n]+,\n    "floorCalibration": \{\n.*?\n    \}(?=\n  \},\n  "docs":)',
        b"",
        raw_baseline,
        flags=re.S,
    )
    _require(count == 1, "Expected exactly one raw floor block")
    del stats["floor"], stats["floorCalibration"]
    _require(json.loads(no_floors) == baseline, "Raw floor deletion changed other data")
    published_reference, count = re.subn(
        rb'^      "invocation": "any",\n', b"", no_floors, flags=re.M
    )
    _require(count == DOCS, f"Expected exactly {DOCS} raw invocation lines")
    for doc in baseline["docs"]:
        del doc["invocation"]
    _require(
        json.loads(published_reference) == baseline, "Raw invocation deletion changed other data"
    )

    index = buildSkillIndex(
        json.loads(projection),
        json.loads(expansions),
        sourceDigest=projection_digest,
        sourceRevision=REVISION,
        generatedAt=ENVELOPE["generatedAt"],
        sourceVersion=ENVELOPE["sourceVersion"],
        sourceWorkflow=ENVELOPE["sourceWorkflow"],
        builderVersion=ENVELOPE["builder"]["version"],
    )
    # Production output is checked directly. The following compatibility
    # view is only a test fixture, never an output of the Tree builder.
    _compare(
        "Published output (no floors or invocation)",
        serializeSkillIndex(index),
        published_reference,
    )
    legacy_docs = []
    for doc in index["docs"]:
        legacy_doc = {}
        for key, value in doc.items():
            legacy_doc[key] = value
            if key == "links":
                legacy_doc["invocation"] = "any"
        legacy_docs.append(legacy_doc)
    _compare(
        "Historical wire shape (no floors)",
        serializeSkillIndex({**index, "docs": legacy_docs}),
        no_floors,
    )
    print(f"PASS: both byte comparisons; all {DOCS} legacy invocation placeholders accounted for.")


if __name__ == "__main__":
    main()
