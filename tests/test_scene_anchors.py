"""Tests for scripts/motion/check_scene_anchors.py (candidate tooling for #2463).

All fixtures here are synthetic test data: invented tree, domain and anchor names, and
a GLB built in memory. They do not describe any real asset or any real skill.
"""

import copy
import hashlib
import json
import struct

import pytest

from scripts.motion import check_scene_anchors as csa

hashA = "a" * 64
hashB = "b" * 64
nan = float("nan")


def nodeName(anchorId):
    return "anchor." + anchorId.replace("/", ".")


def baseDoc():
    return {
        "schema": "gaia.scene-anchors/v0",
        "tree": "testtree",
        "anchorSet": "test-anchors",
        "version": 1,
        "revision": 2,
        "status": "candidate",
        "source": {
            "blend": {"name": "synthetic.blend", "sha256": hashA, "blenderVersion": "4.3.2"},
            "exportedWith": "Synthetic exporter 1.0",
            "glb": {"path": "synthetic.glb", "sha256": hashA, "bytes": 1},
        },
        "coordinates": {
            "handedness": "right",
            "up": "+Y",
            "front": "+Z",
            "units": "metre",
            "origin": "synthetic origin",
            "bounds": {"min": [-1, 0, -1], "max": [1, 2, 1]},
        },
        "camera": {
            "projection": "orthographic",
            "yawDegrees": 9,
            "elevationDegrees": 0,
            "orthoScale": 4,
            "target": [0, 1, 0],
        },
        "domains": [
            {"id": "plane-0", "kind": "depth-plane", "order": 0, "capacity": 2,
             "slotOrder": "trunk-outward",
             "overflowAnchor": "plane-0/overflow-00"},
            {"id": "plane-1", "kind": "depth-plane", "order": 1, "capacity": 2,
             "slotOrder": "base-upward",
             "overflowAnchor": "plane-1/overflow-00"},
        ],
        "anchors": [
            {"id": "plane-0/terminal-00", "domain": "plane-0", "slot": 0, "kind": "terminal",
             "position": [0, 1, 0], "node": "anchor.plane-0.terminal-00"},
            {"id": "plane-0/terminal-01", "domain": "plane-0", "slot": 1, "kind": "terminal",
             "position": [0.5, 1, 0], "node": "anchor.plane-0.terminal-01"},
            {"id": "plane-0/overflow-00", "domain": "plane-0", "kind": "overflow",
             "position": [0.75, 1, 0], "node": "anchor.plane-0.overflow-00"},
            {"id": "plane-1/pad-00", "domain": "plane-1", "slot": 0, "kind": "pad",
             "position": [-0.5, 1, 0.25], "node": "anchor.plane-1.pad-00"},
            {"id": "plane-1/pad-01", "domain": "plane-1", "slot": 1, "kind": "pad",
             "position": [-0.25, 1.5, 0.25], "node": "anchor.plane-1.pad-01"},
            {"id": "plane-1/overflow-00", "domain": "plane-1", "kind": "overflow",
             "position": [-0.75, 1, 0.25], "node": "anchor.plane-1.overflow-00"},
        ],
        "supportGeometry": [{"node": "support-a", "semantic": False}],
    }


def buildGlb(nodes, version=2, magic=b"glTF", lengthDelta=0, scenes="default", top=None,
             assetVersion="2.0", extraChunks=b""):
    gltf = {"nodes": nodes}
    if assetVersion is not None:
        gltf["asset"] = {"version": assetVersion}
    if scenes == "default":
        children = {c for n in nodes if isinstance(n, dict) for c in n.get("children", [])}
        scenes = [{"nodes": [i for i in range(len(nodes)) if i not in children]}]
    if scenes is not None:
        gltf["scenes"] = scenes
    gltf.update(top or {})
    body = json.dumps(gltf).encode("utf-8")
    body += b" " * (-len(body) % 4)
    total = 12 + 8 + len(body) + len(extraChunks)
    header = struct.pack("<4sII", magic, version, total + lengthDelta)
    return header + struct.pack("<I4s", len(body), b"JSON") + body + extraChunks


def chunk(kind, payload, declared=None):
    return struct.pack("<I4s", len(payload) if declared is None else declared, kind) + payload


def validNodes(doc):
    nodes = [{"name": a["node"], "translation": list(a["position"])} for a in doc["anchors"]]
    nodes.append({"name": "support-a"})
    return nodes


def bindGlb(doc, glb):
    doc["source"]["glb"]["sha256"] = hashlib.sha256(glb).hexdigest()
    doc["source"]["glb"]["bytes"] = len(glb)
    return doc


def validDoc():
    doc = baseDoc()
    return bindGlb(doc, buildGlb(validNodes(doc)))


def validGlb():
    return buildGlb(validNodes(baseDoc()))


def rules(failures):
    return {f.split(" ")[1] for f in failures}


def write(folder, name, doc):
    path = folder / name
    path.write_text(json.dumps(doc), encoding="utf-8")
    return str(path)


def glbFailures(nodes=None, **kwargs):
    """Failures from checkGlb for a doc bound to the GLB built from `nodes`."""
    doc = baseDoc()
    glb = buildGlb(validNodes(doc) if nodes is None else nodes, **kwargs)
    return csa.checkGlb(bindGlb(doc, glb), glb)


# Rules 1 and 2 --------------------------------------------------------------------


def test_valid_document_passes():
    assert csa.checkDocument(validDoc()) == []


def test_schema_file_is_valid_2020_12():
    import jsonschema

    jsonschema.Draft202012Validator.check_schema(
        json.loads(csa.schemaPath.read_text(encoding="utf-8"))
    )


def test_rule1_missing_required_field():
    doc = validDoc()
    del doc["camera"]
    failures = csa.checkDocument(doc)
    assert any(f.startswith("rule 1 ") and "camera" in f for f in failures)


def test_rule1_wrong_schema_const():
    doc = validDoc()
    doc["schema"] = "gaia.scene-anchors/v1"
    assert any(f.startswith("rule 1 $.schema") for f in csa.checkDocument(doc))


def test_rule1_extra_unknown_key():
    doc = validDoc()
    doc["surprise"] = 1
    assert any(f.startswith("rule 1 ") and "surprise" in f for f in csa.checkDocument(doc))


def test_rule1_bad_hash_and_vector():
    doc = validDoc()
    doc["source"]["blend"]["sha256"] = "xyz"
    doc["anchors"][0]["position"] = [0, 1]
    failures = csa.checkDocument(doc)
    assert any("source.blend.sha256" in f for f in failures)
    assert any("anchors[0].position" in f for f in failures)


def test_rule1_glb_hash_and_bytes_are_required():
    doc = validDoc()
    del doc["source"]["glb"]["sha256"]
    del doc["source"]["glb"]["bytes"]
    failures = csa.checkDocument(doc)
    assert any("rule 1 $.source.glb" in f and "sha256" in f for f in failures)
    assert any("rule 1 $.source.glb" in f and "bytes" in f for f in failures)


@pytest.mark.parametrize("key", sorted(csa.forbiddenKeys))
def test_rule2_forbidden_key_named_once(key):
    doc = validDoc()
    doc["anchors"][1][key] = "x"
    failures = csa.checkDocument(doc)
    assert [f for f in failures if f.startswith("rule 2 ")] == [
        f"rule 2 $.anchors[1].{key}: key '{key}' is graph data and does not belong in an "
        "art package"
    ]
    assert rules(failures) == {"2"}


def test_rule2_forbidden_key_inside_glb_extras():
    nodes = validNodes(baseDoc())
    nodes[0]["extras"] = {"deep": [{"skill": "x"}]}
    failures = glbFailures(nodes)
    assert [f for f in failures if f.startswith("rule 2 ")] == [
        "rule 2 glb:$.nodes[0].extras.deep[0].skill: key 'skill' is graph data and does not "
        "belong in an art package"
    ]


def test_rule2_glb_key_outside_extras_is_not_reported():
    nodes = validNodes(baseDoc())
    nodes[0]["skill"] = "gltf vocabulary is not ours to police"
    assert glbFailures(nodes) == []


# Rules 3 to 9 ---------------------------------------------------------------------


def test_rule3_duplicate_id():
    doc = validDoc()
    doc["anchors"][1]["id"] = "plane-0/terminal-00"
    assert any("rule 3 plane-0/terminal-00: duplicate" in f for f in csa.checkAnchorIds(doc))


def test_rule3_bad_format_via_schema():
    doc = validDoc()
    doc["anchors"][0]["id"] = "plane-0/terminal-0"
    failures = csa.checkDocument(doc)
    assert any(f.startswith("rule 3 $.anchors[0].id") for f in failures)
    assert any("rule 3 plane-0/terminal-0:" in f for f in csa.checkAnchorIds(doc))


def test_rule3_id_not_starting_with_own_domain():
    doc = validDoc()
    doc["anchors"][0]["domain"] = "plane-1"
    failures = csa.checkAnchorIds(doc)
    assert any("does not start with its own domain" in f for f in failures)


def test_rule4_undeclared_domain_and_domain_without_slotted_anchors():
    doc = validDoc()
    doc["anchors"][3]["domain"] = "plane-9"
    doc["anchors"][4]["domain"] = "plane-9"
    failures = csa.checkDomains(doc)
    assert any("rule 4 plane-1/pad-00: domain 'plane-9' is not declared" in f for f in failures)
    assert any("rule 4 plane-1: domain has no slotted" in f for f in failures)


def test_rule4_domain_with_only_an_overflow_anchor():
    doc = validDoc()
    doc["anchors"] = [a for a in doc["anchors"] if a["id"] not in ("plane-0/terminal-00",
                                                                  "plane-0/terminal-01")]
    assert any("rule 4 plane-0: domain has no slotted" in f for f in csa.checkDomains(doc))


def test_rule5_slot_gap_and_capacity_mismatch():
    doc = validDoc()
    doc["anchors"][1]["slot"] = 2
    doc["domains"][1]["capacity"] = 3
    failures = csa.checkSlots(doc)
    assert any("rule 5 plane-0: slots [0, 2]" in f for f in failures)
    assert any("rule 5 plane-1: capacity 3 != slotted anchor count 2" in f for f in failures)


def test_rule5_repeated_slot():
    doc = validDoc()
    doc["anchors"][1]["slot"] = 0
    assert any("rule 5 plane-0" in f for f in csa.checkSlots(doc))


def test_rule5_capacity_counts_only_slotted_anchors():
    doc = validDoc()
    assert csa.checkSlots(doc) == []
    doc["domains"][0]["capacity"] = 3  # 2 slotted + 1 overflow anchor must not make 3
    assert any("rule 5 plane-0: capacity 3 != slotted anchor count 2" in f
               for f in csa.checkSlots(doc))
    assert csa.totalCapacity(doc) == 4


def test_c1_overflow_anchor_may_not_carry_a_slot():
    doc = validDoc()
    doc["anchors"][2]["slot"] = 2
    assert any(f.startswith("rule 1 $.anchors[2]") for f in csa.checkDocument(doc))


def test_c1_slotted_anchor_must_carry_a_slot():
    doc = validDoc()
    del doc["anchors"][0]["slot"]
    assert any(f.startswith("rule 1 $.anchors[0]") and "slot" in f
               for f in csa.checkDocument(doc))


def test_rule6_two_overflow_anchors_in_a_domain():
    doc = validDoc()
    doc["anchors"].append(
        {"id": "plane-0/overflow-01", "domain": "plane-0", "kind": "overflow",
         "position": [0, 1, 0], "node": "anchor.plane-0.overflow-01"}
    )
    assert any("rule 6 plane-0: needs exactly one overflow anchor, found 2" in f
               for f in csa.checkOverflow(doc))


def test_rule6_domain_without_an_overflow_anchor():
    doc = validDoc()
    doc["anchors"] = [a for a in doc["anchors"] if a["id"] != "plane-0/overflow-00"]
    failures = csa.checkOverflow(doc)
    assert any("rule 6 plane-0: needs exactly one overflow anchor, found 0" in f
               for f in failures)
    assert any("rule 6 plane-0: overflowAnchor 'plane-0/overflow-00' is not an anchor" in f
               for f in failures)


def test_rule6_overflow_anchor_naming_a_slotted_anchor():
    doc = validDoc()
    doc["domains"][0]["overflowAnchor"] = "plane-0/terminal-00"
    assert any("rule 6 plane-0: overflowAnchor 'plane-0/terminal-00' is not this domain's" in f
               for f in csa.checkOverflow(doc))


def test_rule6_overflow_anchor_in_another_domain():
    doc = validDoc()
    doc["domains"][1]["overflowAnchor"] = "plane-0/overflow-00"
    assert any("rule 6 plane-1: overflowAnchor 'plane-0/overflow-00'" in f
               for f in csa.checkOverflow(doc))


def test_rule7_position_outside_bounds_and_inclusive_edge():
    doc = validDoc()
    doc["anchors"][0]["position"] = [1, 2, -1]  # exactly on the bounds: allowed
    assert csa.checkBounds(doc) == []
    doc["anchors"][0]["position"] = [1.01, 1, 0]
    assert any("rule 7 plane-0/terminal-00: position[0]=1.01" in f for f in csa.checkBounds(doc))


def test_rule7_applies_to_overflow_anchors():
    doc = validDoc()
    doc["anchors"][2]["position"] = [5, 1, 0]
    assert any("rule 7 plane-0/overflow-00" in f for f in csa.checkBounds(doc))


def test_rule8_semantic_must_be_false():
    doc = validDoc()
    doc["supportGeometry"][0]["semantic"] = True
    assert any("rule 8 $.supportGeometry[0]" in f for f in csa.checkSupport(doc))
    assert any("rule 8" in f for f in csa.checkDocument(doc))


def test_rule9_kinds_via_schema_and_function():
    doc = validDoc()
    doc["anchors"][0]["kind"] = "leaf"
    doc["domains"][0]["kind"] = "sky"
    failures = csa.checkDocument(doc)
    assert any(f.startswith("rule 9 $.anchors[0].kind") for f in failures)
    assert any(f.startswith("rule 9 $.domains[0].kind") for f in failures)
    direct = csa.checkKinds(doc)
    assert any("rule 9 plane-0/terminal-00: anchor kind 'leaf'" in f for f in direct)
    assert any("rule 9 plane-0: domain kind 'sky'" in f for f in direct)


def test_failures_are_collected_not_first_only():
    doc = validDoc()
    doc["anchors"][0]["position"] = [9, 9, 9]
    doc["supportGeometry"][0]["semantic"] = True
    assert rules(csa.checkDocument(doc)) == {"7", "8"}


# Camera (C5) ----------------------------------------------------------------------


def cameraFailures(**camera):
    doc = validDoc()
    doc["camera"] = {"yawDegrees": 9, "elevationDegrees": 0, "target": [0, 1, 0], **camera}
    return [f for f in csa.checkSchema(doc) if "camera" in f]


def test_camera_orthographic_requires_orthoScale():
    assert cameraFailures(projection="orthographic")


def test_camera_perspective_requires_fovDegrees():
    assert cameraFailures(projection="perspective")


def test_camera_both_scale_and_fov_rejected():
    assert cameraFailures(projection="orthographic", orthoScale=4, fovDegrees=40)
    assert cameraFailures(projection="perspective", orthoScale=4, fovDegrees=40)


def test_camera_valid_forms_and_ranges():
    assert cameraFailures(projection="orthographic", orthoScale=4) == []
    assert cameraFailures(projection="perspective", fovDegrees=40) == []
    assert cameraFailures(projection="perspective", fovDegrees=180)
    assert cameraFailures(projection="orthographic", orthoScale=0)


# Rule 13 (C2) ---------------------------------------------------------------------


def test_rule13_seven_decimal_position():
    doc = validDoc()
    doc["anchors"][0]["position"] = [0.0000005, 1, 0]
    failures = csa.checkDocument(doc)
    assert any(f.startswith("rule 13 plane-0/terminal-00 position[0]") for f in failures)


def test_rule13_non_canonical_bound_and_target():
    doc = validDoc()
    doc["coordinates"]["bounds"]["max"] = [1, 2.1234567, 1]
    doc["camera"]["target"] = [0, 1.0000001, 0]
    failures = csa.checkCanonicalNumbers(doc)
    assert any("rule 13 $.coordinates.bounds.max[1]" in f for f in failures)
    assert any("rule 13 $.camera.target[1]" in f for f in failures)


def test_rule13_nan_in_memory_is_not_canonical():
    doc = validDoc()
    doc["anchors"][0]["position"] = [nan, 1, 0]
    assert any(f.startswith("rule 13 plane-0/terminal-00") for f in csa.checkCanonicalNumbers(doc))


def test_rule13_six_decimals_pass():
    doc = validDoc()
    doc["anchors"][0]["position"] = [0.123456, 1, 0]
    assert csa.checkCanonicalNumbers(doc) == []


# Rule 10 --------------------------------------------------------------------------


def test_rule10_valid_glb_passes():
    assert csa.checkGlb(validDoc(), validGlb()) == []


def test_rule10_bad_magic():
    assert any("bad magic" in f for f in glbFailures(magic=b"nope"))


def test_rule10_bad_version_and_length():
    failures = glbFailures(version=1, lengthDelta=4)
    assert any("version 1" in f for f in failures)
    assert any("header length" in f for f in failures)


def test_rule10_missing_node():
    nodes = [n for n in validNodes(baseDoc()) if n["name"] not in
             ("anchor.plane-1.pad-00", "support-a")]
    failures = glbFailures(nodes)
    assert any("rule 10 plane-1/pad-00: node 'anchor.plane-1.pad-00' not in GLB" in f
               for f in failures)
    assert any("$.supportGeometry[0]" in f for f in failures)


def test_rule10_translation_mismatch_and_default_origin():
    nodes = validNodes(baseDoc())
    nodes[0]["translation"] = [0.001, 1, 0]
    del nodes[1]["translation"]  # no translation means the origin, which is not [0.5, 1, 0]
    failures = glbFailures(nodes)
    assert any("rule 10 plane-0/terminal-00: node translation" in f for f in failures)
    assert any("rule 10 plane-0/terminal-01: node translation [0, 0, 0]" in f for f in failures)


def test_rule10_translation_within_tolerance():
    nodes = validNodes(baseDoc())
    nodes[0]["translation"] = [0.00005, 1, 0]
    assert glbFailures(nodes) == []


def test_rule10_anchor_node_with_parent():
    nodes = validNodes(baseDoc())
    nodes.append({"name": "group", "children": [0]})
    failures = glbFailures(nodes)
    assert any("rule 10 plane-0/terminal-00" in f and "has a parent" in f for f in failures)


def test_rule10_anchor_node_with_matrix():
    nodes = validNodes(baseDoc())
    nodes[0]["matrix"] = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 1, 0, 1]
    assert any(
        "rule 10 plane-0/terminal-00" in f and "use translation, not matrix" in f
        for f in glbFailures(nodes)
    )


def test_rule10_duplicate_referenced_node_name():
    nodes = validNodes(baseDoc())
    nodes.append({"name": "anchor.plane-0.terminal-01", "translation": [0.5, 1, 0]})
    nodes.append({"name": "unreferenced-dup"})
    nodes.append({"name": "unreferenced-dup"})
    failures = glbFailures(nodes)
    assert any("anchor.plane-0.terminal-01" in f and "2 times" in f for f in failures)
    assert not any("unreferenced-dup" in f for f in failures)


def test_rule10_byte_length_and_hash_mismatch():
    doc = validDoc()
    glb = validGlb()
    doc["source"]["glb"]["bytes"] = len(glb) + 1
    doc["source"]["glb"]["sha256"] = hashB
    failures = csa.checkGlb(doc, glb)
    assert any("source.glb.bytes" in f for f in failures)
    assert any("source.glb.sha256" in f for f in failures)


def test_rule10_absent_hash_and_bytes_are_failures_not_skips():
    doc = validDoc()
    del doc["source"]["glb"]["sha256"]
    del doc["source"]["glb"]["bytes"]
    failures = csa.checkGlb(doc, validGlb())
    assert any("source.glb.bytes" in f for f in failures)
    assert any("source.glb.sha256" in f for f in failures)


def test_rule10_nan_translation_probe():
    nodes = validNodes(baseDoc())
    nodes[0]["translation"] = [nan, 1, 0]
    failures = glbFailures(nodes)
    assert any("rule 10 glb: JSON chunk is not valid JSON" in f and "NaN" in f for f in failures)


def test_rule10_non_finite_translation_in_memory_guard():
    nodes = validNodes(baseDoc())
    nodes[0]["translation"] = [1e999, 1, 0]  # json.dumps writes Infinity
    assert any("rule 10" in f for f in glbFailures(nodes))


def test_rule10_translation_string_returns_failure_instead_of_typeerror():
    nodes = validNodes(baseDoc())
    nodes[0]["translation"] = "bad"
    failures = glbFailures(nodes)
    assert any("rule 10 plane-0/terminal-00" in f and "three finite numbers" in f
               for f in failures)


@pytest.mark.parametrize("translation", [[0, 1], [True, 1, 0], ["0", 1, 0], None, [0, 1, 0, 0]])
def test_rule10_malformed_translation_shapes(translation):
    nodes = validNodes(baseDoc())
    nodes[0]["translation"] = translation
    assert any("three finite numbers" in f for f in glbFailures(nodes))


def test_rule10_truncated_bin_chunk_probe():
    failures = glbFailures(extraChunks=chunk(b"BIN\x00", b"x", declared=8))
    assert any("declares 8 bytes but only 1 remain" in f for f in failures)


def test_rule10_valid_bin_chunk_passes():
    assert glbFailures(extraChunks=chunk(b"BIN\x00", b"abcd")) == []


def test_rule10_bad_chunk_padding():
    failures = glbFailures(extraChunks=chunk(b"BIN\x00", b"abc"))
    assert any("not a multiple of 4" in f for f in failures)


def test_rule10_third_chunk():
    extra = chunk(b"BIN\x00", b"abcd") + chunk(b"BIN\x00", b"abcd")
    assert any("3 chunks" in f for f in glbFailures(extraChunks=extra))


def test_rule10_wrong_second_chunk_type():
    failures = glbFailures(extraChunks=chunk(b"JSON", b"abcd"))
    assert any("second chunk is" in f for f in failures)


def test_rule10_stray_bytes_after_last_chunk():
    assert any("stray bytes" in f for f in glbFailures(extraChunks=b"abc"))


@pytest.mark.parametrize("assetVersion", [None, "2.1", 2])
def test_rule10_asset_version_must_be_2_0(assetVersion):
    assert any("asset.version" in f for f in glbFailures(assetVersion=assetVersion))


def test_rule10_anchor_node_not_in_default_scene():
    nodes = validNodes(baseDoc())
    scenes = [{"nodes": list(range(1, len(nodes)))}]
    failures = glbFailures(nodes, scenes=scenes)
    assert any("rule 10 plane-0/terminal-00" in f and "default scene" in f for f in failures)


def test_rule10_default_scene_index_is_honoured():
    nodes = validNodes(baseDoc())
    everything = list(range(len(nodes)))
    scenes = [{"nodes": []}, {"nodes": everything}]
    assert glbFailures(nodes, scenes=scenes, top={"scene": 1}) == []
    assert any("default scene" in f for f in glbFailures(nodes, scenes=scenes))


def test_rule10_support_node_unreachable_from_default_scene():
    nodes = validNodes(baseDoc())
    scenes = [{"nodes": list(range(len(nodes) - 1))}]  # support-a is last
    failures = glbFailures(nodes, scenes=scenes)
    assert any("$.supportGeometry[0]" in f and "not reachable" in f for f in failures)


def test_rule10_support_node_reachable_as_descendant():
    nodes = validNodes(baseDoc())
    nodes.append({"name": "holder", "children": [len(nodes) - 1]})
    assert glbFailures(nodes) == []


def test_rule10_no_scenes():
    assert any("at least one scene" in f for f in glbFailures(scenes=None))
    assert any("at least one scene" in f for f in glbFailures(scenes=[]))


def test_rule10_malformed_shapes_return_failures_without_raising():
    nodes = validNodes(baseDoc())
    cases = {
        "nodes not a list": dict(nodes={"a": 1}, scenes=[{"nodes": []}]),
        "node not an object": dict(nodes=nodes + [7]),
        "name not a string": dict(nodes=[{"name": 5}] + nodes),
        "children not integers": dict(nodes=nodes + [{"name": "g", "children": ["a"]}]),
        "children out of range": dict(nodes=nodes + [{"name": "g", "children": [99]}]),
        "scenes not objects": dict(nodes=nodes, scenes=["x"]),
        "scene nodes not a list": dict(nodes=nodes, scenes=[{"nodes": "x"}]),
        "scene nodes out of range": dict(nodes=nodes, scenes=[{"nodes": [99]}]),
        "scene index out of range": dict(nodes=nodes, top={"scene": 5}),
    }
    for label, kwargs in cases.items():
        nodesArg = kwargs.pop("nodes")
        failures = glbFailures(nodesArg, **kwargs)
        assert any(f.startswith("rule 10 glb") for f in failures), label


def test_rule10_json_chunk_not_an_object():
    body = b"[1, 2]"
    body += b" " * (-len(body) % 4)
    glb = struct.pack("<4sII", b"glTF", 2, 20 + len(body)) + chunk(b"JSON", body)
    assert any("not an object" in f for f in csa.checkGlb(validDoc(), glb))


# Rule 11 --------------------------------------------------------------------------


def olderAndNewer():
    older = validDoc()
    newer = copy.deepcopy(older)
    return older, newer


def appendPad(doc, revision):
    doc["revision"] = revision
    doc["domains"][1]["capacity"] = 3
    doc["anchors"].append(
        {"id": "plane-1/pad-02", "domain": "plane-1", "slot": 2, "kind": "pad",
         "position": [0, 1, 0], "node": "anchor.plane-1.pad-02"}
    )


def test_rule11_appended_anchor_with_higher_revision_passes():
    older, newer = olderAndNewer()
    appendPad(newer, 3)
    assert csa.checkPrevious(newer, older) == []


def test_rule11_same_revision_append_probe():
    older, newer = olderAndNewer()
    appendPad(newer, older["revision"])
    assert csa.checkDocument(newer) == []  # the document alone is fine
    failures = csa.checkPrevious(newer, older)
    assert any("rule 11 $.revision" in f and "higher revision" in f for f in failures)


def test_rule11_identical_anchors_equal_revision_passes():
    older, newer = olderAndNewer()
    assert csa.checkPrevious(newer, older) == []


def test_rule11_moved_anchor():
    older, newer = olderAndNewer()
    newer["anchors"][0]["position"] = [0.1, 1, 0]
    failures = csa.checkPrevious(newer, older)
    assert any("rule 11 plane-0/terminal-00: position moved" in f for f in failures)


def test_rule11_micro_move_is_a_move_probe():
    older, newer = olderAndNewer()
    newer["anchors"][0]["position"] = [0.0000005, 1, 0]
    failures = csa.checkPrevious(newer, older)
    assert any("rule 11 plane-0/terminal-00: position moved" in f for f in failures)


def test_rule11_changed_slot_domain_kind():
    older, newer = olderAndNewer()
    newer["anchors"][0]["slot"] = 5
    newer["anchors"][0]["kind"] = "junction"
    failures = csa.checkPrevious(newer, older)
    assert any("slot changed" in f for f in failures)
    assert any("kind changed" in f for f in failures)


def test_rule11_removed_anchor():
    older, newer = olderAndNewer()
    newer["anchors"].pop()
    failures = csa.checkPrevious(newer, older)
    assert any("rule 11 plane-1/overflow-00: anchor removed" in f for f in failures)


def test_rule11_lower_revision():
    older, newer = olderAndNewer()
    newer["revision"] = 1
    assert any("rule 11 $.revision" in f for f in csa.checkPrevious(newer, older))


def test_rule11_different_version_skips_and_notes():
    older, newer = olderAndNewer()
    newer["version"] = 2
    newer["anchors"].pop()
    assert csa.checkPrevious(newer, older) == []
    assert "rule 11 skipped" in csa.previousSkipNote(newer, older)


def test_rule11_different_anchor_set_fails():
    older, newer = olderAndNewer()
    newer["anchorSet"] = "other-anchors"
    assert any("rule 11 $.anchorSet" in f for f in csa.checkPrevious(newer, older))


# Rule 12 and exit codes -----------------------------------------------------------


def test_rule12_report_line_fits_and_overflows():
    doc = validDoc()
    line = csa.capacityReport(doc, 6)
    assert "6 nodes against total capacity 4 (slotted anchors only) across 2 domains" in line
    assert ": 2 would overflow" in line
    assert ": 0 would overflow" in csa.capacityReport(doc, 3)


def test_main_exit0_ok_line_and_capacity_does_not_change_exit(tmp_path, capsys):
    path = write(tmp_path, "a.json", validDoc())
    assert csa.main([path, "--nodes", "10"]) == 0
    out = capsys.readouterr().out
    assert "OK: test-anchors-v1 (revision 2), 6 anchors, 2 domains, total capacity 4" in out
    assert "CAPACITY: 10 nodes against total capacity 4" in out
    assert "6 would overflow" in out


def test_main_exit1_lists_failures_with_rule(tmp_path, capsys):
    doc = validDoc()
    doc["anchors"][0]["position"] = [9, 9, 9]
    assert csa.main([write(tmp_path, "a.json", doc)]) == 1
    out = capsys.readouterr().out
    assert "FAIL rule 7 plane-0/terminal-00" in out
    assert "OK:" not in out


def test_main_schema_failure_stops_and_exit1(tmp_path, capsys):
    doc = validDoc()
    del doc["camera"]
    doc["supportGeometry"][0]["semantic"] = True
    assert csa.main([write(tmp_path, "a.json", doc)]) == 1
    out = capsys.readouterr().out
    assert "rule 1" in out
    assert "rule 8" not in out


def test_main_with_glb_and_previous(tmp_path, capsys):
    doc = validDoc()
    glbPath = tmp_path / "s.glb"
    glbPath.write_bytes(validGlb())
    older = copy.deepcopy(doc)
    older["version"] = 2  # different version: rule 11 is skipped with a note
    args = [write(tmp_path, "a.json", doc), "--glb", str(glbPath),
            "--previous", write(tmp_path, "p.json", older)]
    assert csa.main(args) == 0
    assert "NOTE: rule 11 skipped" in capsys.readouterr().out


def test_main_glb_failure_exit1(tmp_path, capsys):
    glbPath = tmp_path / "s.glb"
    glbPath.write_bytes(validGlb() + b"abc")
    assert csa.main([write(tmp_path, "a.json", validDoc()), "--glb", str(glbPath)]) == 1
    assert "FAIL rule 10" in capsys.readouterr().out


def test_main_exit2_unreadable_and_usage(tmp_path, capsys):
    assert csa.main([str(tmp_path / "missing.json")]) == 2
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    assert csa.main([str(bad)]) == 2
    good = write(tmp_path, "a.json", validDoc())
    assert csa.main([good, "--glb", str(tmp_path / "missing.glb")]) == 2
    with pytest.raises(SystemExit) as raised:
        csa.main([])
    assert raised.value.code == 2


@pytest.mark.parametrize("token", ["NaN", "Infinity", "-Infinity"])
def test_main_exit2_for_non_standard_json_numbers(tmp_path, capsys, token):
    text = json.dumps(validDoc()).replace('"position": [0, 1, 0]', f'"position": [{token}, 1, 0]', 1)
    assert token in text
    path = tmp_path / "nan.json"
    path.write_text(text, encoding="utf-8")
    assert csa.main([str(path)]) == 2
    assert "ERROR:" in capsys.readouterr().out


def test_main_exit2_for_nan_in_previous_file(tmp_path):
    older = tmp_path / "p.json"
    older.write_text(json.dumps(validDoc()).replace("[0, 1, 0]", "[NaN, 1, 0]", 1),
                     encoding="utf-8")
    assert csa.main([write(tmp_path, "a.json", validDoc()), "--previous", str(older)]) == 2


# slotOrder (R2) -------------------------------------------------------------------


def test_slotOrder_missing_fails_rule1():
    doc = validDoc()
    del doc["domains"][0]["slotOrder"]
    assert any(f.startswith("rule 1 $.domains[0]") and "slotOrder" in f
               for f in csa.checkDocument(doc))


def test_slotOrder_unknown_value_fails():
    doc = validDoc()
    doc["domains"][1]["slotOrder"] = "by-skill-id"
    assert any("$.domains[1].slotOrder" in f for f in csa.checkDocument(doc))


@pytest.mark.parametrize("value", ["trunk-outward", "base-upward", "authored"])
def test_slotOrder_accepts_the_three_meanings(value):
    doc = validDoc()
    doc["domains"][0]["slotOrder"] = value
    assert csa.checkDocument(doc) == []


# Placement (rules 14 and 15) ------------------------------------------------------
# Synthetic skill IDs only. Happy-path lists are deliberately not in sorted order.

skillBase = {
    "schema": "gaia.scene-placement/v0",
    "tree": "testtree",
    "anchorSetRef": "test-anchors-v1",
    "domains": {
        "plane-0": ["contributor-c/skill-m", "contributor-a/skill-x"],
        "plane-1": ["contributor-b/skill-q", "contributor-d/skill-e", "contributor-a/skill-b"],
    },
    "unplaced": ["contributor-e/skill-z"],
}


def placement(**changes):
    result = copy.deepcopy(skillBase)
    result.update(copy.deepcopy(changes))
    return result


def digest(doc):
    return hashlib.sha256(json.dumps(doc, sort_keys=True).encode("utf-8")).hexdigest()


def r14(failures):
    return [f for f in failures if f.startswith("rule 14 ")]


def r15(failures):
    return [f for f in failures if f.startswith("rule 15 ")]


def test_placement_variants_validate_against_one_unchanged_package(tmp_path, capsys):
    package = validDoc()
    packagePath = tmp_path / "package.json"
    packagePath.write_text(json.dumps(package), encoding="utf-8")
    bytesBefore = packagePath.read_bytes()
    hashBefore = digest(package)
    variants = {
        "base": placement(),
        "added": placement(domains={
            "plane-0": ["contributor-c/skill-m", "contributor-a/skill-x"],
            "plane-1": ["contributor-b/skill-q", "contributor-d/skill-e",
                        "contributor-a/skill-b", "contributor-f/skill-n"]}),
        "removed": placement(domains={"plane-0": ["contributor-a/skill-x"], "plane-1": []}),
        "moved": placement(domains={
            "plane-0": ["contributor-c/skill-m", "contributor-d/skill-e"],
            "plane-1": ["contributor-b/skill-q", "contributor-a/skill-x",
                        "contributor-a/skill-b"]}),
        "all unplaced": placement(domains={}, unplaced=[
            "contributor-c/skill-m", "contributor-a/skill-x", "contributor-b/skill-q"]),
        "over capacity": placement(domains={
            "plane-0": ["contributor-c/skill-m", "contributor-a/skill-x",
                        "contributor-g/skill-k", "contributor-h/skill-c"]}),
    }
    for label, variant in variants.items():
        assert csa.checkPlacement(package, variant, label) == [], label
        path = write(tmp_path, f"{label.replace(' ', '-')}.json", variant)
        assert csa.main([str(packagePath), "--placement", path]) == 0, label
        assert digest(package) == hashBefore, label
        assert packagePath.read_bytes() == bytesBefore, label
    capsys.readouterr()


def test_placement_is_not_mutated_by_the_check():
    package, variant = validDoc(), placement()
    before = digest(variant)
    csa.checkPlacement(package, variant)
    csa.placementReport(package, variant)
    assert digest(variant) == before


def test_placement_report_counts_overflow_exactly(tmp_path, capsys):
    over = placement(domains={"plane-0": ["contributor-c/skill-m", "contributor-a/skill-x",
                                           "contributor-g/skill-k", "contributor-h/skill-c",
                                           "contributor-i/skill-d"]})
    packagePath = write(tmp_path, "package.json", validDoc())
    assert csa.main([packagePath, "--placement", write(tmp_path, "over.json", over)]) == 0
    out = capsys.readouterr().out
    assert "PLACEMENT over.json: domain plane-0: 5 skills, capacity 2, 2 drawn, 3 overflow" in out
    assert "PLACEMENT over.json: domain plane-1: 0 skills, capacity 2, 0 drawn, 0 overflow" in out
    assert "PLACEMENT over.json: 1 unplaced" in out


def test_placement_all_unplaced_reports_the_count(tmp_path, capsys):
    allOut = placement(domains={}, unplaced=["contributor-c/skill-m", "contributor-a/skill-x"])
    packagePath = write(tmp_path, "package.json", validDoc())
    assert csa.main([packagePath, "--placement", write(tmp_path, "none.json", allOut)]) == 0
    assert "PLACEMENT none.json: 2 unplaced" in capsys.readouterr().out


def test_placement_option_is_repeatable(tmp_path, capsys):
    args = [write(tmp_path, "package.json", validDoc())]
    for name in ("one.json", "two.json"):
        args += ["--placement", write(tmp_path, name, placement())]
    assert csa.main(args) == 0
    out = capsys.readouterr().out
    assert "PLACEMENT one.json:" in out and "PLACEMENT two.json:" in out


def test_rule14_unknown_domain():
    bad = placement(domains={"plane-9": ["contributor-a/skill-x"]})
    assert any("$.domains.plane-9: not a declared domain" in f
               for f in r14(csa.checkPlacement(validDoc(), bad)))


def test_rule14_duplicate_within_a_domain():
    bad = placement(domains={"plane-0": ["contributor-a/skill-x", "contributor-a/skill-x"]})
    assert any("already listed at $.domains.plane-0" in f
               for f in r14(csa.checkPlacement(validDoc(), bad)))


def test_rule14_duplicate_across_domains():
    bad = placement(domains={"plane-0": ["contributor-a/skill-x"],
                             "plane-1": ["contributor-a/skill-x"]})
    assert any("already listed at $.domains.plane-0" in f
               for f in r14(csa.checkPlacement(validDoc(), bad)))


def test_rule14_duplicate_between_domain_and_unplaced():
    bad = placement(domains={"plane-0": ["contributor-a/skill-x"]},
                    unplaced=["contributor-a/skill-x"])
    assert any("$.unplaced[0]" in f and "already listed at $.domains.plane-0" in f
               for f in r14(csa.checkPlacement(validDoc(), bad)))


def test_rule14_wrong_tree():
    assert any("$.tree" in f for f in r14(csa.checkPlacement(validDoc(), placement(tree="other"))))


def test_rule14_wrong_anchorSetRef():
    bad = placement(anchorSetRef="test-anchors-v2")
    assert any("$.anchorSetRef" in f for f in r14(csa.checkPlacement(validDoc(), bad)))


def test_rule14_wrong_schema_const():
    bad = placement(schema="gaia.scene-placement/v1")
    assert any("$.schema" in f for f in r14(csa.checkPlacement(validDoc(), bad)))


def test_rule14_unknown_top_level_key():
    bad = placement(pins={"a": 1})
    assert any("$.pins: unknown top-level key" in f
               for f in r14(csa.checkPlacement(validDoc(), bad)))


@pytest.mark.parametrize("item", [5, None, "", ["x"]])
def test_rule14_non_string_or_empty_item(item):
    bad = placement(domains={"plane-0": [item]})
    assert any("$.domains.plane-0[0]: must be a non-empty string" in f
               for f in r14(csa.checkPlacement(validDoc(), bad)))


def test_rule14_malformed_domains_and_unplaced_types_do_not_raise():
    package = validDoc()
    assert r14(csa.checkPlacement(package, placement(domains=["x"])))
    assert r14(csa.checkPlacement(package, placement(unplaced="x")))
    assert r14(csa.checkPlacement(package, placement(domains={"plane-0": "x"})))


def test_rule14_failure_exits_1_and_prints_no_report(tmp_path, capsys):
    bad = placement(tree="other")
    packagePath = write(tmp_path, "package.json", validDoc())
    assert csa.main([packagePath, "--placement", write(tmp_path, "bad.json", bad)]) == 1
    out = capsys.readouterr().out
    assert "FAIL rule 14 bad.json:$.tree" in out
    assert "PLACEMENT" not in out


def sortedFive():
    return [f"contributor-{c}/skill-{c}" for c in "abcde"]


def arborPackage():
    doc = validDoc()
    doc["tree"] = "arbor"
    return doc


def arborPlacement(items, unplaced=None):
    return placement(tree="arbor", domains={"plane-0": items}, unplaced=unplaced or [])


def test_rule15_five_ascending_fails():
    failures = csa.checkPlacement(arborPackage(), arborPlacement(sortedFive()))
    assert len(r15(failures)) == 1
    assert "2026-11-27" in failures[-1] and "projection" in failures[-1]


def test_rule15_five_descending_fails():
    failures = csa.checkPlacement(arborPackage(), arborPlacement(sortedFive()[::-1]))
    assert len(r15(failures)) == 1


def test_rule15_four_ascending_passes():
    assert r15(csa.checkPlacement(arborPackage(), arborPlacement(sortedFive()[:4]))) == []


def test_rule15_five_in_non_sorted_order_passes():
    five = sortedFive()
    five[1], five[3] = five[3], five[1]
    assert csa.checkPlacement(arborPackage(), arborPlacement(five)) == []


def test_rule15_same_sorted_five_under_another_tree_passes():
    assert csa.checkPlacement(validDoc(), placement(domains={"plane-0": sortedFive()})) == []


def test_rule15_sorted_unplaced_list_passes():
    ids = sortedFive() + ["contributor-f/skill-f"]
    assert csa.checkPlacement(arborPackage(), arborPlacement([], unplaced=ids)) == []


nameSorted = ["contributor-e/skill-a", "contributor-b/skill-b", "contributor-d/skill-c",
              "contributor-a/skill-d", "contributor-c/skill-e"]


def test_rule15_name_sorted_five_with_scrambled_contributors_fails():
    failures = r15(csa.checkPlacement(arborPackage(), arborPlacement(nameSorted)))
    assert len(failures) == 1 and "skill name order" in failures[0]


def test_rule15_name_sorted_five_reversed_fails():
    failures = r15(csa.checkPlacement(arborPackage(), arborPlacement(nameSorted[::-1])))
    assert len(failures) == 1 and "skill name order" in failures[0]


def test_rule15_mixed_case_id_sorted_five_fails():
    mixed = ["Contributor-a/skill-a", "contributor-b/Skill-b", "CONTRIBUTOR-c/skill-c",
             "contributor-d/skill-d", "Contributor-e/skill-e"]
    assert len(r15(csa.checkPlacement(arborPackage(), arborPlacement(mixed)))) == 1


def test_rule15_one_distinct_name_is_not_an_ordering():
    same = ["contributor-d/skill-k", "contributor-a/skill-k", "contributor-e/skill-k",
            "contributor-b/skill-k", "contributor-c/skill-k"]
    assert csa.checkPlacement(arborPackage(), arborPlacement(same)) == []


def test_rule15_repeated_names_non_decreasing_with_two_values_fails():
    names = ["contributor-d/skill-a", "contributor-a/skill-a", "contributor-e/skill-b",
             "contributor-b/skill-b", "contributor-c/skill-c"]
    assert len(r15(csa.checkPlacement(arborPackage(), arborPlacement(names)))) == 1


def test_rule15_four_name_sorted_pass():
    assert r15(csa.checkPlacement(arborPackage(), arborPlacement(nameSorted[:4]))) == []


def test_rule15_name_without_slash_is_the_whole_string():
    bare = ["a-skill", "b-skill", "c-skill", "d-skill", "e-skill"]
    assert len(r15(csa.checkPlacement(arborPackage(), arborPlacement(bare)))) == 1


def test_rule15_exits_1_through_main(tmp_path, capsys):
    packagePath = write(tmp_path, "package.json", arborPackage())
    path = write(tmp_path, "alpha.json", arborPlacement(sortedFive()))
    assert csa.main([packagePath, "--placement", path]) == 1
    assert "FAIL rule 15 alpha.json:$.domains.plane-0" in capsys.readouterr().out


def test_placement_unreadable_or_malformed_is_exit_2(tmp_path, capsys):
    packagePath = write(tmp_path, "package.json", validDoc())
    assert csa.main([packagePath, "--placement", str(tmp_path / "missing.json")]) == 2
    notJson = tmp_path / "bad.json"
    notJson.write_text("{nope", encoding="utf-8")
    assert csa.main([packagePath, "--placement", str(notJson)]) == 2
    assert csa.main([packagePath, "--placement", write(tmp_path, "list.json", [1])]) == 2
    nanFile = tmp_path / "nan.json"
    nanFile.write_text('{"unplaced": [NaN]}', encoding="utf-8")
    assert csa.main([packagePath, "--placement", str(nanFile)]) == 2
    capsys.readouterr()
