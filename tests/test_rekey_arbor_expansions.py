"""Renamed skills keep their Arbor phrases through a refresh (#2527, re-key step).

Skill Heaven's filter-expansions.ts skips every id missing from the named
projection, so a raw expansions file keyed by a renamed skill's old id loses that
skill's phrases. rekeyArborExpansions.py rewrites old ids to current ones from the
named index's `aliases`; the index step fails when expansions.json still holds one.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))


def loadScript(name: str, label: str):
    spec = importlib.util.spec_from_file_location(label, ROOT / "scripts" / name)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


rekey = loadScript("rekeyArborExpansions.py", "rekeyArborExpansions")

ALIASES = {"oldowner/old-skill": "newowner/new-skill"}
OLDPHRASES = ["how do I do the old thing", "café — unicode stays byte-identical"]


def rawLine(skillId: str, phrases: list[str]) -> str:
    return json.dumps({"id": skillId, "expansions": phrases, "fromMetadataOnly": False},
                      separators=(",", ":"), ensure_ascii=False)


@pytest.fixture
def fixtureFiles(tmp_path):
    raw = tmp_path / "expansions.raw.jsonl"
    raw.write_text(rawLine("keep/skill", ["kept phrase"]) + "\n"
                   + rawLine("oldowner/old-skill", OLDPHRASES) + "\n", encoding="utf-8")
    projection = tmp_path / "named-skills.json"
    projection.write_text(json.dumps({"aliases": ALIASES}), encoding="utf-8")
    return raw, projection


def filterLikeHeaven(path: Path, liveIds: set[str]) -> dict[str, list[str]]:
    """What filter-expansions.ts keeps: rows whose id is a live named skill."""
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    return {row["id"]: row["expansions"] for row in rows if row["id"] in liveIds}


def test_without_the_rekey_the_renamed_skill_loses_its_phrases(fixtureFiles):
    raw, _ = fixtureFiles
    kept = filterLikeHeaven(raw, {"keep/skill", "newowner/new-skill"})
    assert "newowner/new-skill" not in kept


def test_rekey_moves_the_phrases_to_the_current_id_unchanged(fixtureFiles, tmp_path, capsys):
    raw, projection = fixtureFiles
    out = tmp_path / "out" / "rekeyed.jsonl"
    assert rekey.main(["--in", str(raw), "--out", str(out), "--projection", str(projection)]) == 0
    kept = filterLikeHeaven(out, {"keep/skill", "newowner/new-skill"})
    assert kept == {"keep/skill": ["kept phrase"], "newowner/new-skill": OLDPHRASES}
    sourceLines = raw.read_text(encoding="utf-8").splitlines()
    outLines = out.read_text(encoding="utf-8").splitlines()
    assert outLines[0] == sourceLines[0]  # untouched rows are copied verbatim
    assert outLines[1] == sourceLines[1].replace("oldowner/old-skill", "newowner/new-skill")
    report = capsys.readouterr().out
    assert "oldowner/old-skill -> newowner/new-skill (2 phrase(s))" in report
    assert "Re-keyed 1 row(s), 2 phrase(s); 1 row(s) unchanged" in report


def test_rekey_follows_alias_chains():
    lines, moved = rekey.rekeyLines([rawLine("a/one", ["p"])], {"a/one": "a/two", "a/two": "a/three"})
    assert json.loads(lines[0])["id"] == "a/three"
    assert moved == [{"from": "a/one", "to": "a/three", "phrases": 1}]


def test_rekey_refuses_alias_cycles():
    with pytest.raises(rekey.RekeyError, match="cycle"):
        rekey.rekeyLines([rawLine("a/one", ["p"])], {"a/one": "a/two", "a/two": "a/one"})


def test_rekey_refuses_when_old_and_new_ids_both_have_rows(fixtureFiles, tmp_path, capsys):
    raw, projection = fixtureFiles
    with raw.open("a", encoding="utf-8") as handle:
        handle.write(rawLine("newowner/new-skill", ["already re-keyed"]) + "\n")
    out = tmp_path / "rekeyed.jsonl"
    assert rekey.main(["--in", str(raw), "--out", str(out), "--projection", str(projection)]) == 1
    assert not out.exists()
    error = capsys.readouterr().err
    assert "collision" in error and "newowner/new-skill <- oldowner/old-skill, newowner/new-skill" in error


def test_rekey_never_writes_inside_registry(fixtureFiles, capsys):
    raw, projection = fixtureFiles
    target = ROOT / "registry" / "arbor" / "retrieval" / "rekeyed-test-output.jsonl"
    assert rekey.main(["--in", str(raw), "--out", str(target), "--projection", str(projection)]) == 1
    assert not target.exists()
    assert "read-only" in capsys.readouterr().err


# --- The guard: a missed re-key fails the index check -------------------------------------


def test_renamed_expansion_keys_names_old_ids():
    builder = loadScript("buildArborSkillIndex.py", "buildArborSkillIndexRekeyTest")
    projection = {"aliases": ALIASES}
    assert builder.renamedExpansionKeys(projection, {"oldowner/old-skill": {}, "keep/skill": {}}) == [
        "oldowner/old-skill -> newowner/new-skill"
    ]
    assert builder.renamedExpansionKeys(projection, {"newowner/new-skill": {}}) == []
    assert builder.renamedExpansionKeys({}, {"oldowner/old-skill": {}}) == []


@pytest.fixture
def docsRepo(tmp_path, monkeypatch):
    skillFiles = tmp_path / "registry/arbor/identity/skill-files.json"
    skillFiles.parent.mkdir(parents=True)
    skillFiles.write_text('{"schema": "gaia.arbor-skill-files/v1", "skills": {}}', encoding="utf-8")
    buildDocs = loadScript("build_docs.py", "build_docs_rekey_test")
    monkeypatch.setattr(buildDocs, "ROOT", tmp_path)
    registry = tmp_path / "registry"
    shutil.copytree(ROOT / "registry" / "arbor" / "contracts", registry / "arbor" / "contracts")
    (registry / "arbor" / "retrieval").mkdir()
    (registry / "named-skills.json").write_text(json.dumps({
        "buckets": {},
        "awaitingClassification": [{"id": "newowner/new-skill", "name": "Skill", "contributor": "newowner",
                                    "description": "A fixture skill", "updatedAt": "2026-11-02"}],
        "aliases": ALIASES,
    }), encoding="utf-8")
    canonical = registry / "named" / "newowner" / "new-skill.md"
    canonical.parent.mkdir(parents=True)
    canonical.write_bytes(b"A fixture skill\n")
    return buildDocs


@pytest.mark.parametrize("key, fails", [("oldowner/old-skill", True), ("newowner/new-skill", False)])
def test_docs_check_fails_on_an_expansion_keyed_by_an_old_id(tmp_path, docsRepo, capsys, key, fails):
    buildDocs = docsRepo
    expansions = tmp_path / "registry" / "arbor" / "retrieval" / "expansions.json"
    expansions.write_text(json.dumps({key: {"expandedFrom": "sha256:0", "expansions": OLDPHRASES}}),
                          encoding="utf-8")
    assert buildDocs.build_arbor_skill_index(check=False) is True  # write mode only warns
    warned = "oldowner/old-skill -> newowner/new-skill" in capsys.readouterr().err
    assert warned is fails
    if fails:
        with pytest.raises(RuntimeError, match="rekeyArborExpansions"):
            buildDocs.build_arbor_skill_index(check=True)
    else:
        assert buildDocs.build_arbor_skill_index(check=True) is False
