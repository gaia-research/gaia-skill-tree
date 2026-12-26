"""`gaia dev build --registry-only` refreshes the two gitignored catalogs and nothing else (#2454)."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gaia_cli.commands.dev import build, catalogRefresh
from gaia_cli.curation.errors import REFUSAL_REGISTRY_CATALOG_STALE, REFUSAL_SITE_CATALOG_STALE
from gaia_cli.curation.freshness import verifyPacketFreshness
from gaia_cli.intakeAdapter import _canonicalDigest
from test_curation_freshness import _fixture

pytestmark = [pytest.mark.integration]

SKIP = shutil.ignore_patterns("__pycache__", "node_modules")


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True).stdout


def commitAll(root: Path) -> None:
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "checkout")


def copyTools(root: Path) -> None:
    for name in ("scripts", "src"):
        shutil.copytree(ROOT / name, root / name, ignore=SKIP)
    for name in (".gitignore", "pyproject.toml"):
        shutil.copy2(ROOT / name, root / name)


def writeNamed(root: Path, slug: str, extra: str = "", level: str = "2★") -> Path:
    contributor, skill = slug.split("/")
    path = root / "registry" / "named" / contributor / f"{skill}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"---\nid: {slug}\nname: {skill}\ncontributor: {contributor}\norigin: false\n"
        f"genericSkillRef: generic\nstatus: named\ntitle: Title\nlevel: {level}\n"
        f"description: A named skill description.\n{extra}---\nBody\n", encoding="utf-8")
    return path


def runCli(root: Path, *args: str, **env: str) -> subprocess.CompletedProcess:
    clean = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "GAIA_", "GITHUB_"))}
    clean.update({"PYTHONPATH": str(root / "src"), "HOME": str(root), "GAIA_OPERATOR_OVERRIDE": "1", **env})
    return subprocess.run([sys.executable, "-m", "gaia_cli", "--registry", str(root), "dev", "build", *args],
                          cwd=root, env=clean, capture_output=True, text=True, encoding="utf-8", check=False)


def catalogs(root: Path) -> dict[str, bytes | None]:
    paths = {name: root / "registry" / name for name in catalogRefresh.CATALOGS}
    return {name: path.read_bytes() if path.exists() else None for name, path in paths.items()}


def leftovers(root: Path) -> list[str]:
    return [path.name for path in (root / ".gaia").glob("catalog-refresh-*")]


@pytest.fixture
def checkout(tmp_path):
    """A small checkout: one generic, two named skills, the real tools, both catalogs built."""
    root = tmp_path / "checkout"
    root.mkdir()
    _root, packet, content = _fixture(root)
    shutil.copytree(ROOT / "registry" / "schema", root / "registry" / "schema")
    writeNamed(root, "alice/one")
    writeNamed(root, "bob/two")
    copyTools(root)
    (root / "registry" / "gaia.json").unlink()
    result = runCli(root, "--registry-only")
    assert result.returncode == 0, result.stderr
    commitAll(root)
    return SimpleNamespace(root=root, packet=packet, content=content)


def editNode(root: Path, description: str) -> dict:
    path = root / "registry" / "nodes" / "basic" / "generic.json"
    node = json.loads(path.read_text(encoding="utf-8"))
    node["description"] = description
    path.write_text(json.dumps(node), encoding="utf-8")
    return node


def test_refresh_follows_the_sources_and_clears_the_freshness_refusal(checkout):
    root, packet = checkout.root, checkout.packet
    node = editNode(root, "A changed capability.")
    writeNamed(root, "carol/three")
    packet["genericSnapshot"]["semanticGenerics"] = {"generic": node}
    packet["genericSnapshot"]["semanticCatalogSha256"] = _canonicalDigest({"generic": node})

    def freshness():
        return verifyPacketFreshness(packet, root, fetcher=lambda _url: checkout.content)

    assert freshness() == [REFUSAL_REGISTRY_CATALOG_STALE]
    before = git(root, "status", "--porcelain", "-uall")
    assert before.split() == ["M", "registry/nodes/basic/generic.json", "??", "registry/named/carol/three.md"]

    result = runCli(root, "--registry-only")

    assert result.returncode == 0, result.stderr
    assert "Refreshed registry/gaia.json and registry/named-skills.json." in result.stdout
    graph, index = (json.loads(data) for data in catalogs(root).values())
    assert [skill["description"] for skill in graph["skills"]] == ["A changed capability."]
    assert sorted(entry["id"] for entry in index["buckets"]["generic"]) == ["alice/one", "bob/two", "carol/three"]
    assert git(root, "status", "--porcelain", "-uall") == before
    assert leftovers(root) == []
    assert freshness() == []


def test_a_second_run_changes_nothing(checkout):
    root = checkout.root
    paths = [root / "registry" / name for name in catalogRefresh.CATALOGS]
    before = [(path.read_bytes(), path.stat().st_mtime_ns, path.stat().st_ino) for path in paths]

    result = runCli(root, "--registry-only")

    assert result.returncode == 0, result.stderr
    assert "already up to date" in result.stdout
    assert [(path.read_bytes(), path.stat().st_mtime_ns, path.stat().st_ino) for path in paths] == before


@pytest.mark.parametrize("damaged", ["", '{"version": "9.9.9", "skills": [', "[]", "\xff"])
def test_a_damaged_graph_catalog_is_rebuilt(checkout, damaged):
    """An interrupted write must not need a manual delete first."""
    root = checkout.root
    before = catalogs(root)
    graph = root / "registry" / "gaia.json"
    graph.write_bytes(damaged.encode("latin-1"))

    result = runCli(root, "--registry-only")

    assert result.returncode == 0, result.stderr
    fresh, old = (json.loads(data) for data in (graph.read_bytes(), before["gaia.json"]))
    assert {**fresh, "generatedAt": ""} == {**old, "generatedAt": ""}
    assert leftovers(root) == []


def test_the_plain_generator_does_not_overwrite_a_damaged_graph(checkout):
    root = checkout.root
    graph = root / "registry" / "gaia.json"
    graph.write_text("{", encoding="utf-8")
    done = subprocess.run([sys.executable, str(root / "scripts" / "assemble_gaia.py")], cwd=root,
                          capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(root / "src")}, check=False)
    assert done.returncode != 0
    assert graph.read_text(encoding="utf-8") == "{"


@pytest.mark.parametrize("damage, script", [
    (lambda root: (root / "registry/nodes/basic/generic.json").write_text("{", encoding="utf-8"), "assemble_gaia.py"),
    (lambda root: writeNamed(root, "alice/one", level="9★"), "generateNamedIndex.py"),
])
def test_a_failed_generator_keeps_both_old_catalogs(checkout, damage, script):
    root = checkout.root
    editNode(root, "A changed capability.")
    damage(root)
    before = catalogs(root)

    result = runCli(root, "--registry-only")

    assert result.returncode == 1
    assert f"scripts/{script} failed" in result.stderr
    assert "were not changed" in result.stderr
    assert "Refreshed" not in result.stdout
    assert catalogs(root) == before
    assert leftovers(root) == []


@pytest.mark.parametrize("hadCatalogs", [True, False])
def test_a_failed_swap_puts_both_old_catalogs_back(checkout, monkeypatch, capsys, hadCatalogs):
    root = checkout.root
    editNode(root, "A changed capability.")
    if not hadCatalogs:
        for name in catalogRefresh.CATALOGS:
            (root / "registry" / name).unlink()
    before = catalogs(root)
    replace = os.replace

    def failOnIndex(source, target):
        if Path(source).name == catalogRefresh.INDEX:
            raise OSError("no space left on device")
        replace(source, target)

    monkeypatch.setattr(catalogRefresh.os, "replace", failOnIndex)
    assert build.meta_build_command(SimpleNamespace(registry=str(root), registryOnly=True)) == 1
    assert "no space left on device" in capsys.readouterr().err
    assert catalogs(root) == before
    assert leftovers(root) == []


def test_suite_fields_reach_the_index_but_not_the_named_files(checkout):
    """The full build may write suite fields into registry/named; this command may not."""
    root = checkout.root
    member = root / "registry" / "named" / "alice" / "one.md"
    manifest = root / "registry" / "suites" / "alice" / "suite.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({"id": "alice/suite", "capstone": "alice/suite", "suites": [
        {"id": "x", "name": "X", "fusion": None, "members": ["alice/one"]}], "standalones": ["alice/one"]}),
        encoding="utf-8")
    before = member.read_bytes()

    result = runCli(root, "--registry-only")

    assert result.returncode == 0, result.stderr
    assert member.read_bytes() == before
    entries = json.loads(catalogs(root)["named-skills.json"])["buckets"]["generic"]
    assert {entry["id"]: entry.get("suiteRef") for entry in entries} == {"alice/one": "alice/suite", "bob/two": None}

    # Same index as the default run, which does write the field.
    out = root / "registry" / "named-skills.json"
    quick = json.loads(out.read_text(encoding="utf-8"))
    subprocess.run([sys.executable, str(root / "scripts" / "generateNamedIndex.py")], cwd=root, check=True,
                   capture_output=True, env={**os.environ, "PYTHONPATH": str(root / "src")})
    assert json.loads(out.read_text(encoding="utf-8")) == quick
    assert 'suiteRef: "alice/suite"' in member.read_text(encoding="utf-8")


def test_the_verifier_check_still_applies(checkout):
    root = checkout.root
    path = root / "registry" / "named-skills.json"
    index = json.loads(path.read_text(encoding="utf-8"))
    index["buckets"]["generic"][0]["level"] = "4★"  # the registry now has a Verifier: someone else
    path.write_text(json.dumps(index), encoding="utf-8")
    editNode(root, "A changed capability.")
    before = catalogs(root)

    result = runCli(root, "--registry-only", GAIA_OPERATOR_OVERRIDE="")

    assert result.returncode == 1
    assert "`gaia dev build` requires Verifier authorization" in result.stderr
    assert catalogs(root) == before


def test_a_directory_without_the_tools_is_refused(tmp_path, capsys):
    (tmp_path / "registry" / "nodes").mkdir(parents=True)
    assert build.meta_build_command(SimpleNamespace(registry=str(tmp_path), registryOnly=True)) == 1
    assert "is not a gaia-skill-tree checkout" in capsys.readouterr().err
    assert not (tmp_path / ".gaia").exists()


def test_the_real_registry_changes_no_tracked_file(tmp_path):
    """Every tracked source record, plus the site copy that only `gaia dev docs` may rebuild."""
    root = tmp_path / "checkout"
    root.mkdir()
    copyTools(root)
    shutil.copytree(ROOT / "registry", root / "registry", ignore=shutil.ignore_patterns(
        "gaia.json", "named-skills.json", "gaia.gexf", "layouts_3d.json", "real-skills.md"))
    (root / "docs" / "graph").mkdir(parents=True)
    shutil.copy2(ROOT / "docs" / "graph" / "gaia.json", root / "docs" / "graph" / "gaia.json")
    commitAll(root)
    node = sorted((root / "registry" / "nodes" / "basic").glob("*.json"))[0]
    data = json.loads(node.read_text(encoding="utf-8"))
    data["description"] = "A changed description for this test."
    node.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    named = next(path for path in sorted((root / "registry" / "named").rglob("*.md"))
                 if re.search(r"^status: named$", path.read_text(encoding="utf-8"), re.MULTILINE))
    text = named.read_text(encoding="utf-8")
    named.write_text(re.sub(r"^title:.*$", "title: Changed Title", text, count=1, flags=re.MULTILINE), encoding="utf-8")
    before = git(root, "status", "--porcelain", "-uall")
    assert len(before.splitlines()) == 2

    result = runCli(root, "--registry-only")

    assert result.returncode == 0, result.stderr
    assert git(root, "status", "--porcelain", "-uall") == before
    graph, index = (json.loads(content) for content in catalogs(root).values())
    assert {skill["id"]: skill["description"] for skill in graph["skills"]}[data["id"]] == data["description"]
    skillId = re.search(r"^id: (\S+)$", text, re.MULTILINE).group(1).strip("\"'")
    entries = {entry["id"]: entry for bucket in index["buckets"].values() for entry in bucket}
    assert entries[skillId]["title"] == "Changed Title"
    errors = verifyPacketFreshness({"genericSnapshot": {}}, root)
    assert REFUSAL_REGISTRY_CATALOG_STALE not in errors
    assert REFUSAL_SITE_CATALOG_STALE in errors  # tracked, so it still needs `gaia dev docs`
