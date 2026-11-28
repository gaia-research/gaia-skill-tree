"""Tests for scripts/motion/measure_glb.py (candidate tooling for #2463).

All GLBs here are synthetic, built in memory. They describe no real asset.
"""

import gzip
import json
import shutil
import struct
import subprocess

import pytest

from scripts.motion import measure_glb as mg


def buildGlb(gltf, binPayload=None, assetVersion="2.0"):
    document = dict(gltf)
    if assetVersion is not None:
        document["asset"] = {"version": assetVersion}
    body = json.dumps(document).encode("utf-8")
    body += b" " * (-len(body) % 4)
    tail = b""
    if binPayload is not None:
        tail = struct.pack("<I4s", len(binPayload), b"BIN\x00") + binPayload
    total = 12 + 8 + len(body) + len(tail)
    return (struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(body), b"JSON")
            + body + tail)


def accessor(count, **extra):
    return {"count": count, "componentType": 5126, "type": "VEC3", **extra}


def primGltf(primitives, accessors):
    return {
        "meshes": [{"primitives": primitives}],
        "accessors": accessors,
    }


def measure(gltf, **kwargs):
    report, failures = mg.measureGlb(buildGlb(gltf, **kwargs), "synthetic.glb")
    assert failures == []
    return report


def test_indexed_and_non_indexed_triangles_and_vertices():
    gltf = primGltf(
        [
            {"attributes": {"POSITION": 0}, "indices": 1},  # mode absent: triangles
            {"attributes": {"POSITION": 2}},  # non-indexed: from POSITION count
        ],
        [accessor(8), {"count": 36, "componentType": 5123, "type": "SCALAR"}, accessor(9)],
    )
    report = measure(gltf)
    assert report["primitives"] == 2
    assert report["vertices"] == 17
    assert report["triangles"] == 12 + 3
    assert all("lack min/max" in w for w in report["warnings"])


def test_strip_and_fan_triangles():
    gltf = primGltf(
        [
            {"attributes": {"POSITION": 0}, "mode": 5},
            {"attributes": {"POSITION": 0}, "mode": 6},
            {"attributes": {"POSITION": 1}, "mode": 5},  # 2 vertices: no triangle
        ],
        [accessor(6), accessor(2)],
    )
    report = measure(gltf)
    assert report["triangles"] == 4 + 4 + 0
    assert report["vertices"] == 14


def test_lines_and_points_counted_separately_with_no_triangles():
    gltf = primGltf(
        [
            {"attributes": {"POSITION": 0}, "mode": 0},
            {"attributes": {"POSITION": 0}, "mode": 1},
            {"attributes": {"POSITION": 0}, "mode": 2},
            {"attributes": {"POSITION": 0}, "mode": 3},
            {"attributes": {"POSITION": 0}, "mode": 4},
        ],
        [accessor(6)],
    )
    report = measure(gltf)
    assert report["pointsPrimitives"] == 1
    assert report["linesPrimitives"] == 3
    assert report["triangles"] == 2
    assert report["primitives"] == 5
    assert report["vertices"] == 30


def test_counts_of_each_object_type():
    gltf = {
        "nodes": [{}, {}, {}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}] * 2}, {"primitives": []}],
        "accessors": [accessor(3)],
        "materials": [{}, {}],
        "textures": [{}],
        "images": [{"uri": "a.png"}, {"uri": "b.png"}],
        "samplers": [{}],
        "animations": [{}, {}, {}, {}],
        "skins": [{}],
        "cameras": [{}, {}],
        "extensionsUsed": ["KHR_a", "KHR_b"],
        "extensionsRequired": ["KHR_a"],
    }
    report = measure(gltf)
    assert (report["nodes"], report["meshes"], report["primitives"]) == (3, 2, 2)
    assert (report["materials"], report["textures"], report["images"]) == (2, 1, 2)
    assert (report["samplers"], report["animations"], report["skins"], report["cameras"]) == (
        1, 4, 1, 2)
    assert report["extensionsUsed"] == ["KHR_a", "KHR_b"]
    assert report["extensionsRequired"] == ["KHR_a"]


def test_chunk_sizes_and_file_bytes_and_hash():
    data = buildGlb({}, binPayload=b"abcdefgh")
    report, failures = mg.measureGlb(data, "synthetic.glb")
    assert failures == []
    assert report["fileBytes"] == len(data)
    assert report["binChunkBytes"] == 8
    assert report["jsonChunkBytes"] % 4 == 0
    assert len(report["sha256"]) == 64
    assert measure({})["binChunkBytes"] == 0


def test_gzip_number_is_reproducible_and_real():
    data = buildGlb({"nodes": [{}] * 50}, binPayload=b"x" * 64)
    first, _ = mg.measureGlb(data, "a.glb")
    second, _ = mg.measureGlb(data, "a.glb")
    assert first["gzipBytes"] == second["gzipBytes"]
    assert first["gzipBytes"] == len(gzip.compress(data, compresslevel=9, mtime=0))


def test_brotli_absent_path(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: None)
    assert measure({})["brotliBytes"] == "not measured (brotli CLI absent)"


def test_brotli_present_path_with_fake_cli(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: "/fake/brotli")
    seen = {}

    def fakeRun(command, input, capture_output, check):
        seen["command"] = command
        return subprocess.CompletedProcess(command, 0, stdout=b"12345", stderr=b"")

    monkeypatch.setattr(subprocess, "run", fakeRun)
    assert measure({})["brotliBytes"] == 5
    assert seen["command"][:3] == ["brotli", "-q", "11"]


def test_brotli_cli_failure_is_a_warning_not_a_number(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: "/fake/brotli")
    monkeypatch.setattr(
        subprocess, "run",
        lambda *a, **k: subprocess.CompletedProcess(a, 3, stdout=b"", stderr=b""),
    )
    report = measure({})
    assert report["brotliBytes"] == "not measured (brotli CLI failed)"
    assert any("brotli CLI exited 3" in w for w in report["warnings"])


@pytest.mark.skipif(shutil.which("brotli") is None, reason="brotli CLI not installed")
def test_brotli_real_cli_gives_integer_not_larger_than_raw():
    data = buildGlb({"nodes": [{"name": "repeated-name"}] * 200}, binPayload=b"y" * 256)
    report, _ = mg.measureGlb(data, "a.glb")
    assert isinstance(report["brotliBytes"], int)
    assert report["brotliBytes"] <= len(data)


def test_embedded_versus_external_images():
    gltf = {
        "bufferViews": [{"byteLength": 100}, {"byteLength": 28}],
        "images": [
            {"bufferView": 0, "mimeType": "image/png"},
            {"bufferView": 1, "mimeType": "image/png"},
            {"uri": "external.png"},
            {"uri": "data:image/png;base64,AAAA"},
        ],
    }
    report = measure(gltf)
    assert report["imagesEmbedded"] == 2
    assert report["embeddedImageBytes"] == 128
    assert report["imagesExternal"] == 1
    assert report["imagesDataUri"] == 1
    assert report["warnings"] == []


def test_malformed_indices_yield_warnings_not_exceptions():
    gltf = {
        "meshes": [
            {"primitives": [
                {"attributes": {"POSITION": 99}},
                {"attributes": {"POSITION": 0}, "indices": "x"},
                {"attributes": {}},
                {"attributes": {"POSITION": 0}, "mode": 77},
                "not an object",
            ]},
            "not a mesh",
            {"primitives": "nope"},
        ],
        "accessors": [accessor(3), "bad", {"count": "many"}],
        "images": [{"bufferView": 9}, {}, 5],
        "bufferViews": [],
        "extensionsUsed": "KHR_a",
        "materials": {"a": 1},
    }
    report = measure(gltf)
    text = "\n".join(report["warnings"])
    assert "accessor index 99" in text
    assert "accessor index 'x'" in text
    assert "no POSITION attribute" in text
    assert "unknown mode 77" in text
    assert "not an object" in text
    assert "primitives missing or not a list" in text
    assert "bufferView 9" in text
    assert "extensionsUsed: not a list of strings" in text
    assert "materials: not a list" in text
    assert report["materials"] == 0
    assert report["triangles"] == 0


def test_bounds_are_accessor_local_union_with_note():
    gltf = primGltf(
        [{"attributes": {"POSITION": 0}}, {"attributes": {"POSITION": 1}}],
        [accessor(3, min=[-1, 0, 0], max=[1, 2, 1]), accessor(3, min=[0, -5, 0], max=[3, 1, 1])],
    )
    bounds = measure(gltf)["boundsAccessorLocal"]
    assert bounds["min"] == [-1, -5, 0]
    assert bounds["max"] == [3, 2, 1]
    assert "node transforms are not applied" in bounds["note"]


def test_bounds_absent_and_partial():
    plain = primGltf([{"attributes": {"POSITION": 0}}], [accessor(3)])
    report = measure(plain)
    assert report["boundsAccessorLocal"] is None
    assert any("lack min/max" in w for w in report["warnings"])


def test_not_measured_list_is_present():
    assert "frame time" in measure({})["notMeasured"]


# main() ---------------------------------------------------------------------------


def writeGlb(folder, name="scene.glb", **kwargs):
    path = folder / name
    path.write_bytes(buildGlb({"nodes": [{}], **kwargs}))
    return str(path)


def test_main_exit0_prints_table(tmp_path, capsys):
    path = writeGlb(tmp_path)
    assert mg.main([path, "--label", "synthetic"]) == 0
    out = capsys.readouterr().out
    assert "fileBytes" in out and "triangles" in out and "synthetic" in out
    assert str(tmp_path) not in out


def test_main_json_is_byte_identical_across_runs_and_has_no_absolute_path(tmp_path):
    path = writeGlb(tmp_path)
    first, second = tmp_path / "one.json", tmp_path / "two.json"
    assert mg.main([path, "--json", str(first), "--label", "x"]) == 0
    assert mg.main([path, "--json", str(second), "--label", "x"]) == 0
    assert first.read_bytes() == second.read_bytes()
    text = first.read_text(encoding="utf-8")
    assert str(tmp_path) not in text
    data = json.loads(text)
    assert data["file"] == "scene.glb"
    assert data["tool"] == "measure_glb.py"
    assert data["label"] == "x"
    assert set(data) >= {
        "fileBytes", "sha256", "gzipBytes", "brotliBytes", "jsonChunkBytes", "binChunkBytes",
        "nodes", "meshes", "primitives", "materials", "textures", "images", "samplers",
        "animations", "skins", "cameras", "vertices", "triangles", "linesPrimitives",
        "pointsPrimitives", "extensionsUsed", "extensionsRequired", "imagesEmbedded",
        "imagesExternal", "embeddedImageBytes", "boundsAccessorLocal", "notMeasured", "warnings",
    }


def test_main_exit1_when_glb_fails_parsing(tmp_path, capsys):
    path = tmp_path / "bad.glb"
    path.write_bytes(b"notaglbfile" * 4)
    assert mg.main([str(path)]) == 1
    assert "FAIL rule 10 glb: bad magic" in capsys.readouterr().out


def test_main_exit1_when_asset_version_wrong(tmp_path):
    path = tmp_path / "old.glb"
    path.write_bytes(buildGlb({}, assetVersion="1.0"))
    assert mg.main([str(path)]) == 1


def test_main_exit2_unreadable_and_usage(tmp_path, capsys):
    assert mg.main([str(tmp_path / "missing.glb")]) == 2
    with pytest.raises(SystemExit) as raised:
        mg.main([])
    assert raised.value.code == 2
    path = writeGlb(tmp_path)
    assert mg.main([path, "--json", str(tmp_path / "no-such-dir" / "o.json")]) == 2
    capsys.readouterr()
