from __future__ import annotations

import importlib.util
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


def loadBuildDocs():
    sys.path.insert(0, str(ROOT / "scripts"))
    sys.path.insert(0, str(ROOT / "src"))
    spec = importlib.util.spec_from_file_location("build_docs_arbor_test", ROOT / "scripts" / "build_docs.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def arborRepo(tmp_path, monkeypatch):
    skillFiles = tmp_path / "registry/arbor/identity/skill-files.json"
    skillFiles.parent.mkdir(parents=True)
    skillFiles.write_text('{"schema": "gaia.arbor-skill-files/v1", "skills": {}}', encoding="utf-8")
    buildDocs = loadBuildDocs()
    monkeypatch.setattr(buildDocs, "ROOT", tmp_path)
    registry = tmp_path / "registry"
    shutil.copytree(ROOT / "registry" / "arbor" / "contracts", registry / "arbor" / "contracts")
    expansions = registry / "arbor" / "retrieval" / "expansions.json"
    expansions.parent.mkdir()
    expansions.write_text("{}", encoding="utf-8")
    named = registry / "named-skills.json"
    named.write_text(json.dumps({
        "buckets": {},
        "awaitingClassification": [{"id": "tester/skill", "name": "Skill", "contributor": "tester",
                                    "description": "A fixture skill", "updatedAt": "2026-11-02"}],
    }), encoding="utf-8")
    # The identity artifact hashes the canonical file of every indexed skill.
    canonical = registry / "named" / "tester" / "skill.md"
    canonical.parent.mkdir(parents=True)
    canonical.write_bytes(b"---\nname: Skill\n---\nA fixture skill\n")
    return buildDocs


def test_arbor_projection_is_offline_scoped_and_deterministic(tmp_path, arborRepo):
    buildDocs = arborRepo
    outside = tmp_path / "docs" / "graph" / "untouched.json"
    outside.parent.mkdir(parents=True)
    outside.write_text("keep", encoding="utf-8")

    assert buildDocs.build_arbor_projection(check=True) is True
    assert not (tmp_path / "docs" / "graph" / "arbor").exists()
    assert buildDocs.build_arbor_projection(check=False) is True
    assert buildDocs.build_arbor_skill_index(check=True) is True
    assert buildDocs.build_arbor_skill_index(check=False) is True
    first = {
        path.relative_to(tmp_path / "docs" / "graph" / "arbor"): path.read_bytes()
        for path in (tmp_path / "docs" / "graph" / "arbor").rglob("*")
        if path.is_file()
    }
    index = json.loads(first[Path("skill-index.json")])
    assert index["stats"]["docs"] == 1
    assert index["docs"][0]["id"] == "tester/skill"
    assert buildDocs.build_arbor_projection(check=True) is False
    assert buildDocs.build_arbor_skill_index(check=True) is False
    stale = tmp_path / "docs" / "graph" / "arbor" / "stale.txt"
    stale.write_text("stale", encoding="utf-8")
    assert buildDocs.build_arbor_projection(check=True) is True
    assert stale.exists()
    assert buildDocs.build_arbor_projection(check=False) is True
    assert buildDocs.build_arbor_skill_index(check=True) is False  # preserved, not pruned
    second = {
        path.relative_to(tmp_path / "docs" / "graph" / "arbor"): path.read_bytes()
        for path in (tmp_path / "docs" / "graph" / "arbor").rglob("*")
        if path.is_file()
    }
    assert first == second
    assert outside.read_text(encoding="utf-8") == "keep"
    sources = tmp_path / "registry" / "arbor" / "sources"
    assert not sources.exists() or not list(sources.rglob("*.json"))


@pytest.mark.parametrize("shape", ["root", "parent", "nested", "leaf"])
def test_arbor_publisher_rejects_symlinked_managed_paths_without_deleting_target(
    tmp_path, arborRepo, shape
):
    buildDocs = arborRepo
    buildDocs.build_arbor_projection(check=False)

    outside = tmp_path / "outside"
    outside.mkdir()
    marker = outside / "marker.txt"
    marker.write_text("must survive", encoding="utf-8")
    committed = tmp_path / "docs" / "graph" / "arbor"
    if shape == "root":
        shutil.rmtree(committed)
        os.symlink(outside, committed)
    elif shape == "parent":
        shutil.rmtree(committed)
        shutil.rmtree(tmp_path / "docs" / "graph")
        os.symlink(outside, tmp_path / "docs" / "graph")
    elif shape == "nested":
        runtime = committed / "runtime"
        shutil.rmtree(runtime)
        os.symlink(outside, runtime)
    else:
        edges = committed / "edges.json"
        edges.unlink()
        os.symlink(marker, edges)

    from gaia_cli.arbor import ArborError

    with pytest.raises(ArborError, match="Arbor managed path"):
        buildDocs.build_arbor_projection(check=True)
    assert marker.read_text(encoding="utf-8") == "must survive"


def publishedIndex(root):
    return root / "docs" / "graph" / "arbor" / "skill-index.json"


def rewriteIndex(root, mutate):
    from gaia_cli.arborSkillIndex import serializeSkillIndex

    path = publishedIndex(root)
    index = json.loads(path.read_bytes())
    mutate(index)
    path.write_bytes(serializeSkillIndex(index))


def test_routine_trust_and_date_drift_in_the_index_is_warn_only(tmp_path, arborRepo, capsys):
    buildDocs = arborRepo
    assert buildDocs.build_arbor_skill_index(check=False) is True

    def routine(index):
        index["generatedAt"] = "2026-10-01T00:00:00.000Z"
        index["sourceDigest"] = index["sourceRevision"] = "sha256:" + "0" * 64
        index["docs"][0]["trust"].update(trustNumber=12.5, grade="B")

    rewriteIndex(tmp_path, routine)
    assert buildDocs.build_arbor_skill_index(check=True) is False
    assert "routine" in capsys.readouterr().err


@pytest.mark.parametrize("mutate", [
    lambda index: index["docs"][0].update(description="Edited text"),
    lambda index: index["docs"][0]["retrieval"].update(terms=["edited"]),
    lambda index: index["docs"].append({**index["docs"][0], "id": "tester/other"}),
    lambda index: index["docs"].clear(),
    lambda index: index.update(schema="gaia.skill-index/v3"),
    lambda index: index["docs"][0]["trust"].update(level="5★"),
])
def test_structural_index_drift_still_hard_fails(tmp_path, arborRepo, mutate):
    buildDocs = arborRepo
    assert buildDocs.build_arbor_skill_index(check=False) is True
    rewriteIndex(tmp_path, mutate)
    assert buildDocs.build_arbor_skill_index(check=True) is True


def test_index_failure_never_blocks_arbor_publication(tmp_path, arborRepo):
    buildDocs = arborRepo
    (tmp_path / "registry" / "named-skills.json").write_text("not json", encoding="utf-8")
    assert buildDocs.build_arbor_projection(check=False) is True
    assert (tmp_path / "docs" / "graph" / "arbor" / "edges.json").is_file()
    with pytest.raises(Exception) as failure:
        buildDocs.build_arbor_skill_index(check=False)
    assert not isinstance(failure.value, FileNotFoundError)
    assert not (tmp_path / "docs" / "graph" / "arbor" / "skill-index.json").exists()


def test_index_step_names_a_missing_candidate_instead_of_a_temp_path(tmp_path, arborRepo, monkeypatch):
    buildDocs = arborRepo
    monkeypatch.setattr(buildDocs, "namedCandidate", tmp_path / "gone" / "named-skills.json")
    with pytest.raises(RuntimeError) as failure:
        buildDocs.build_arbor_skill_index(check=True)
    message = str(failure.value)
    assert "named-index" in message and "gone" not in message


def test_index_step_flags_future_dated_records(tmp_path, arborRepo, capsys):
    buildDocs = arborRepo
    named = tmp_path / "registry" / "named-skills.json"
    projection = json.loads(named.read_text(encoding="utf-8"))
    projection["awaitingClassification"][0]["updatedAt"] = "2999-01-01"
    named.write_text(json.dumps(projection), encoding="utf-8")
    with pytest.raises(RuntimeError, match="tester/skill"):
        buildDocs.build_arbor_skill_index(check=True)
    assert buildDocs.build_arbor_skill_index(check=False) is True  # write mode warns
    assert "tester/skill" in capsys.readouterr().err


@pytest.mark.parametrize("hour, day, flagged", [
    (10, "2026-11-25", False),  # 10:00Z is already 2026-11-25 at UTC+14
    (10, "2026-11-26", True),
    (9, "2026-11-25", True),    # 09:00Z: no time zone has reached 2026-11-25 yet
])
def test_index_check_accepts_any_time_zones_current_date(tmp_path, arborRepo, monkeypatch, hour, day, flagged):
    import buildArborSkillIndex as builder

    real = builder.latestCalendarDay
    clock = datetime(2026, 11, 24, hour, tzinfo=timezone.utc)
    monkeypatch.setattr(builder, "latestCalendarDay", lambda now=None: real(clock))
    buildDocs = arborRepo
    named = tmp_path / "registry" / "named-skills.json"
    projection = json.loads(named.read_text(encoding="utf-8"))
    projection["awaitingClassification"][0]["updatedAt"] = day
    named.write_text(json.dumps(projection), encoding="utf-8")
    assert buildDocs.build_arbor_skill_index(check=False) is True
    if flagged:
        with pytest.raises(RuntimeError, match="future-dated"):
            buildDocs.build_arbor_skill_index(check=True)
    else:
        assert buildDocs.build_arbor_skill_index(check=True) is False


def test_index_write_is_atomic_and_leaves_no_staging_files(tmp_path, arborRepo, monkeypatch):
    buildDocs = arborRepo
    replaced = []
    realReplace = os.replace

    def recordReplace(source, destination):
        replaced.append((Path(source).name, Path(destination)))
        realReplace(source, destination)

    monkeypatch.setattr(os, "replace", recordReplace)
    assert buildDocs.build_arbor_skill_index(check=False) is True
    destination = publishedIndex(tmp_path)
    # One atomic rename per artifact: the index and the identity, each from a sibling staging file.
    assert sorted(target.name for _, target in replaced) == ["identity.json", "skill-index.json"]
    assert destination in [target for _, target in replaced]
    assert all(target.parent == destination.parent for _, target in replaced)
    assert all(name.startswith(buildDocs.ARBOR_INDEX_STAGING_PREFIX) for name, _ in replaced)  # siblings, not subdirectories
    assert sorted(path.name for path in destination.parent.iterdir()) == ["identity.json", "skill-index.json"]
    assert destination.stat().st_mode & 0o777 == 0o644


def test_a_failed_index_write_removes_its_staging_file(tmp_path, arborRepo, monkeypatch):
    buildDocs = arborRepo
    assert buildDocs.build_arbor_skill_index(check=False) is True
    destination = publishedIndex(tmp_path)
    before = destination.read_bytes()
    named = tmp_path / "registry" / "named-skills.json"
    projection = json.loads(named.read_text(encoding="utf-8"))
    projection["awaitingClassification"][0]["description"] = "A changed fixture skill"
    named.write_text(json.dumps(projection), encoding="utf-8")

    def failingReplace(source, target):
        raise OSError("simulated rename failure")

    monkeypatch.setattr(os, "replace", failingReplace)
    with pytest.raises(OSError, match="simulated"):
        buildDocs.build_arbor_skill_index(check=False)
    assert destination.read_bytes() == before
    assert sorted(path.name for path in destination.parent.iterdir()) == ["identity.json", "skill-index.json"]


def test_a_leftover_staging_file_is_not_arbor_output(tmp_path, arborRepo):
    buildDocs = arborRepo
    assert buildDocs.build_arbor_projection(check=False) is True
    assert buildDocs.build_arbor_skill_index(check=False) is True
    arbor = tmp_path / "docs" / "graph" / "arbor"
    prefix = buildDocs.ARBOR_INDEX_STAGING_PREFIX
    leftovers = [arbor / f"{prefix}abc123", arbor / f"{prefix}olddir" / "skill-index.json"]
    for leftover in leftovers:
        leftover.parent.mkdir(parents=True, exist_ok=True)
        leftover.write_text("partial", encoding="utf-8")
    # Neither flagged stale by --check nor deleted by a write-mode run.
    assert buildDocs.build_arbor_projection(check=True) is False
    assert buildDocs.build_arbor_projection(check=False) is False
    assert all(leftover.read_text(encoding="utf-8") == "partial" for leftover in leftovers)
    assert buildDocs.build_arbor_skill_index(check=True) is False
    # A lookalike that is not a staging name is still stale Arbor output.
    stray = arbor / "skill-index-abc"
    stray.write_text("stray", encoding="utf-8")
    assert buildDocs.build_arbor_projection(check=True) is True
    assert buildDocs.build_arbor_projection(check=False) is True
    assert not stray.exists() and all(leftover.exists() for leftover in leftovers)


def test_staging_prefix_constant_matches_the_builder():
    sys.path.insert(0, str(ROOT / "scripts"))
    from buildArborSkillIndex import STAGING_PREFIX

    assert loadBuildDocs().ARBOR_INDEX_STAGING_PREFIX == STAGING_PREFIX


def test_a_directory_at_the_index_path_is_reported_as_such(tmp_path, arborRepo, capsys):
    buildDocs = arborRepo
    publishedIndex(tmp_path).mkdir(parents=True)
    assert buildDocs.build_arbor_skill_index(check=True) is True
    out = capsys.readouterr().out
    assert "skill-index.json (not a regular file)" in out and "skill-index.json (missing)" not in out
    with pytest.raises(RuntimeError, match="not a regular file"):
        buildDocs.build_arbor_skill_index(check=False)
    assert publishedIndex(tmp_path).is_dir()


def stubEveryStep(buildDocs, monkeypatch):
    for name in buildDocs.main.__code__.co_names:
        if name.startswith("build_"):
            monkeypatch.setattr(buildDocs, name, lambda check: False)
    index = buildDocs.ROOT / "registry" / "named-skills.json"
    index.parent.mkdir(parents=True, exist_ok=True)
    index.write_text("{}", encoding="utf-8")  # --check stops without it


@pytest.mark.parametrize("failing", ["arbor-skill-index", "arbor-projection"])
def test_docs_pipeline_runs_both_arbor_steps_even_when_one_fails(tmp_path, monkeypatch, capsys, failing):
    buildDocs = loadBuildDocs()
    monkeypatch.setattr(buildDocs, "ROOT", tmp_path / "scratch")
    monkeypatch.setattr(buildDocs, "_STRICT_REHEARSAL", False, raising=False)
    stubEveryStep(buildDocs, monkeypatch)
    ran = []

    def step(name):
        def run(check):
            ran.append(name)
            if name == failing:
                raise RuntimeError(f"{name} exploded")
            return False
        return run

    monkeypatch.setattr(buildDocs, "build_arbor_projection", step("arbor-projection"))
    monkeypatch.setattr(buildDocs, "build_arbor_skill_index", step("arbor-skill-index"))
    # Write mode: the real orchestration keeps going, reports the failure by
    # step name, and exits non-zero so a caller cannot commit a partial run (#2498).
    assert buildDocs.main([]) == 1
    assert ran == ["arbor-projection", "arbor-skill-index"]
    assert f"{failing}: {failing} exploded" in capsys.readouterr().err
    # Check mode: fails, still after having run both.
    ran.clear()
    assert buildDocs.main(["--check"]) == 1
    assert ran == ["arbor-projection", "arbor-skill-index"]
    assert f"{failing} exploded" in capsys.readouterr().err


def test_arbor_projection_does_not_import_the_index_builder(tmp_path, arborRepo, monkeypatch):
    # An import-time failure in the index builder must not block Arbor publication.
    for module in ("buildArborSkillIndex", "gaia_cli.arborSkillIndex"):
        monkeypatch.setitem(sys.modules, module, None)  # any import now raises ImportError
    assert arborRepo.build_arbor_projection(check=False) is True
    assert (tmp_path / "docs" / "graph" / "arbor" / "edges.json").is_file()
    with pytest.raises(ImportError):
        arborRepo.build_arbor_skill_index(check=False)


def test_arbor_index_artifact_constant_matches_the_builder():
    sys.path.insert(0, str(ROOT / "scripts"))
    from buildArborSkillIndex import ARTIFACT

    assert loadBuildDocs().ARBOR_INDEX_ARTIFACT == ARTIFACT


def test_arbor_identity_artifact_constant_matches_the_builder():
    sys.path.insert(0, str(ROOT / "scripts"))
    from buildArborSkillIndex import IDENTITY_ARTIFACT

    assert loadBuildDocs().ARBOR_IDENTITY_ARTIFACT == IDENTITY_ARTIFACT
