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


def validDoc():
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
            "glb": {"path": "synthetic.glb"},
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
             "overflowAnchor": "plane-0/terminal-00"},
            {"id": "plane-1", "kind": "depth-plane", "order": 1, "capacity": 2,
             "overflowAnchor": "plane-1/pad-00"},
        ],
        "anchors": [
            {"id": "plane-0/terminal-00", "domain": "plane-0", "slot": 0, "kind": "terminal",
             "position": [0, 1, 0], "node": "anchor.plane-0.terminal-00"},
            {"id": "plane-0/terminal-01", "domain": "plane-0", "slot": 1, "kind": "terminal",
             "position": [0.5, 1, 0], "node": "anchor.plane-0.terminal-01"},
            {"id": "plane-1/pad-00", "domain": "plane-1", "slot": 0, "kind": "pad",
             "position": [-0.5, 1, 0.25], "node": "anchor.plane-1.pad-00"},
            {"id": "plane-1/pad-01", "domain": "plane-1", "slot": 1, "kind": "pad",
             "position": [-0.25, 1.5, 0.25], "node": "anchor.plane-1.pad-01"},
        ],
        "supportGeometry": [{"node": "support-a", "semantic": False}],
    }


def buildGlb(nodes, version=2, magic=b"glTF", lengthDelta=0):
    body = json.dumps({"asset": {"version": "2.0"}, "nodes": nodes}).encode("utf-8")
    body += b" " * (-len(body) % 4)
    total = 12 + 8 + len(body)
    header = struct.pack("<4sII", magic, version, total + lengthDelta)
    return header + struct.pack("<I4s", len(body), b"JSON") + body


def validNodes(doc=None):
    doc = doc or validDoc()
    nodes = [
        {"name": a["node"], "translation": list(a["position"])} for a in doc["anchors"]
    ]
    nodes.append({"name": "support-a"})
    return nodes


def rules(failures):
    return {f.split(" ")[1] for f in failures}


def write(tmp_path, name, doc):
    path = tmp_path / name
    path.write_text(json.dumps(doc), encoding="utf-8")
    return str(path)


# Rule 1 and 2 ---------------------------------------------------------------------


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


def test_rule4_undeclared_domain_and_empty_domain():
    doc = validDoc()
    doc["anchors"][2]["domain"] = "plane-9"
    doc["anchors"][3]["domain"] = "plane-9"
    failures = csa.checkDomains(doc)
    assert any("rule 4 plane-1/pad-00: domain 'plane-9' is not declared" in f for f in failures)
    assert any("rule 4 plane-1: domain has no anchors" in f for f in failures)


def test_rule5_slot_gap_and_capacity_mismatch():
    doc = validDoc()
    doc["anchors"][1]["slot"] = 2
    doc["domains"][1]["capacity"] = 3
    failures = csa.checkSlots(doc)
    assert any("rule 5 plane-0: slots [0, 2]" in f for f in failures)
    assert any("rule 5 plane-1: capacity 3 != anchor count 2" in f for f in failures)


def test_rule5_repeated_slot():
    doc = validDoc()
    doc["anchors"][1]["slot"] = 0
    assert any("rule 5 plane-0" in f for f in csa.checkSlots(doc))


def test_rule6_overflow_anchor_missing_or_wrong_domain():
    doc = validDoc()
    doc["domains"][0]["overflowAnchor"] = "plane-0/terminal-09"
    doc["domains"][1]["overflowAnchor"] = "plane-0/terminal-00"
    failures = csa.checkOverflow(doc)
    assert any("rule 6 plane-0: overflowAnchor 'plane-0/terminal-09' is not" in f for f in failures)
    assert any("rule 6 plane-1: overflowAnchor 'plane-0/terminal-00' belongs" in f for f in failures)


def test_rule7_position_outside_bounds_and_inclusive_edge():
    doc = validDoc()
    doc["anchors"][0]["position"] = [1, 2, -1]  # exactly on the bounds: allowed
    assert csa.checkBounds(doc) == []
    doc["anchors"][0]["position"] = [1.01, 1, 0]
    assert any("rule 7 plane-0/terminal-00: position[0]=1.01" in f for f in csa.checkBounds(doc))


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


# Rule 10 --------------------------------------------------------------------------


def test_rule10_valid_glb_passes():
    doc = validDoc()
    assert csa.checkGlb(doc, buildGlb(validNodes(doc))) == []


def test_rule10_bad_magic():
    failures = csa.checkGlb(validDoc(), buildGlb(validNodes(), magic=b"nope"))
    assert any("bad magic" in f for f in failures)


def test_rule10_bad_version_and_length():
    failures = csa.checkGlb(validDoc(), buildGlb(validNodes(), version=1, lengthDelta=4))
    assert any("version 1" in f for f in failures)
    assert any("header length" in f for f in failures)


def test_rule10_missing_node():
    nodes = [n for n in validNodes() if n["name"] != "anchor.plane-1.pad-00"]
    nodes = [n for n in nodes if n["name"] != "support-a"]
    failures = csa.checkGlb(validDoc(), buildGlb(nodes))
    assert any("rule 10 plane-1/pad-00: node 'anchor.plane-1.pad-00' not in GLB" in f
               for f in failures)
    assert any("$.supportGeometry[0]" in f for f in failures)


def test_rule10_translation_mismatch_and_default_origin():
    nodes = validNodes()
    nodes[0]["translation"] = [0.001, 1, 0]
    del nodes[1]["translation"]  # no translation means the origin, which is not [0.5, 1, 0]
    failures = csa.checkGlb(validDoc(), buildGlb(nodes))
    assert any("rule 10 plane-0/terminal-00: node translation" in f for f in failures)
    assert any("rule 10 plane-0/terminal-01: node translation [0, 0, 0]" in f for f in failures)


def test_rule10_translation_within_tolerance():
    nodes = validNodes()
    nodes[0]["translation"] = [0.00005, 1, 0]
    assert csa.checkGlb(validDoc(), buildGlb(nodes)) == []


def test_rule10_anchor_node_with_parent():
    nodes = validNodes()
    nodes.append({"name": "group", "children": [0]})
    failures = csa.checkGlb(validDoc(), buildGlb(nodes))
    assert any("rule 10 plane-0/terminal-00" in f and "has a parent" in f for f in failures)


def test_rule10_anchor_node_with_matrix():
    nodes = validNodes()
    nodes[0]["matrix"] = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 1, 0, 1]
    failures = csa.checkGlb(validDoc(), buildGlb(nodes))
    assert any(
        "rule 10 plane-0/terminal-00" in f and "use translation, not matrix" in f
        for f in failures
    )


def test_rule10_duplicate_referenced_node_name():
    nodes = validNodes()
    nodes.append({"name": "anchor.plane-0.terminal-01", "translation": [0.5, 1, 0]})
    nodes.append({"name": "unreferenced-dup"})
    nodes.append({"name": "unreferenced-dup"})
    failures = csa.checkGlb(validDoc(), buildGlb(nodes))
    assert any("anchor.plane-0.terminal-01" in f and "2 times" in f for f in failures)
    assert not any("unreferenced-dup" in f for f in failures)


def test_rule10_byte_length_and_hash_mismatch():
    doc = validDoc()
    glb = buildGlb(validNodes(doc))
    doc["source"]["glb"]["bytes"] = len(glb) + 1
    doc["source"]["glb"]["sha256"] = hashB
    failures = csa.checkGlb(doc, glb)
    assert any("source.glb.bytes" in f for f in failures)
    assert any("source.glb.sha256" in f for f in failures)
    doc["source"]["glb"]["bytes"] = len(glb)
    doc["source"]["glb"]["sha256"] = hashlib.sha256(glb).hexdigest()
    assert csa.checkGlb(doc, glb) == []


# Rule 11 --------------------------------------------------------------------------


def olderAndNewer():
    older = validDoc()
    newer = copy.deepcopy(older)
    return older, newer


def test_rule11_appended_anchor_and_higher_revision_pass():
    older, newer = olderAndNewer()
    newer["revision"] = 3
    newer["domains"][1]["capacity"] = 3
    newer["anchors"].append(
        {"id": "plane-1/pad-02", "domain": "plane-1", "slot": 2, "kind": "pad",
         "position": [0, 1, 0], "node": "anchor.plane-1.pad-02"}
    )
    assert csa.checkPrevious(newer, older) == []


def test_rule11_moved_anchor():
    older, newer = olderAndNewer()
    newer["anchors"][0]["position"] = [0.1, 1, 0]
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
    assert any("rule 11 plane-1/pad-01: anchor removed" in f for f in failures)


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
    assert "6 nodes against total capacity 4 across 2 domains: 2 would overflow" in (
        csa.capacityReport(doc, 6)
    )
    assert ": 0 would overflow" in csa.capacityReport(doc, 3)


def test_main_exit0_ok_line_and_capacity_does_not_change_exit(tmp_path, capsys):
    path = write(tmp_path, "a.json", validDoc())
    assert csa.main([path, "--nodes", "10"]) == 0
    out = capsys.readouterr().out
    assert "OK: test-anchors-v1 (revision 2), 4 anchors, 2 domains, total capacity 4" in out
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
    glbPath.write_bytes(buildGlb(validNodes(doc)))
    older = copy.deepcopy(doc)
    older["version"] = 2  # different version: rule 11 is skipped with a note
    args = [write(tmp_path, "a.json", doc), "--glb", str(glbPath),
            "--previous", write(tmp_path, "p.json", older)]
    assert csa.main(args) == 0
    assert "NOTE: rule 11 skipped" in capsys.readouterr().out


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
