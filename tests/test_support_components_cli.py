"""`gaia dev support migrate|add|rm|list`, the `gaia dev rm` support cascade,
rename repointing, and the installer fixes for unranked support pieces (HOLD-047).

Network is never touched: pinned sources are shallow-fetched from a local git
repository served over file://, so the real shallow/sparse fetch path runs.
"""

import hashlib
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

import gaia_cli.commands.dev.supportCmd as supportCmd
import gaia_cli.support as support
from gaia_cli.commands.dev.build import meta_remove_command
from gaia_cli.commands.dev.renameSurfaces import rewriteJsonSurfaces
from gaia_cli.install import fetchPinnedCommit, pinnedCacheName
from gaia_cli.support import readSupportManifestRaw, validate_support_manifest

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLTEXT = "---\nname: upgrade-thing\n---\nKeep the thing current.\n"
MITTEXT = "MIT License\n\nCopyright (c) Example Author\n"
SKILLSHA = hashlib.sha256(SKILLTEXT.encode()).hexdigest()
MITSHA = hashlib.sha256(MITTEXT.encode()).hexdigest()


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def upstream(tmp_path):
    """A local 'example/tools' repository with a pinned SKILL.md, a licence and unrelated payload."""
    repo = tmp_path / "upstream" / "example" / "tools.git"
    (repo / "skills" / "upgrade-thing").mkdir(parents=True)
    (repo / "skills" / "upgrade-thing" / "SKILL.md").write_text(SKILLTEXT, encoding="utf-8")
    (repo / "LICENSE").write_text(MITTEXT, encoding="utf-8")
    (repo / "packages" / "huge").mkdir(parents=True)
    (repo / "packages" / "huge" / "blob.bin").write_bytes(b"x" * 4096)
    git("init", "-q", cwd=repo)
    git("config", "user.email", "t@example.com", cwd=repo)
    git("config", "user.name", "t", cwd=repo)
    git("config", "uploadpack.allowFilter", "true", cwd=repo)
    git("config", "uploadpack.allowAnySHA1InWant", "true", cwd=repo)
    git("add", ".", cwd=repo)
    git("commit", "-q", "-m", "first", cwd=repo)
    first = git("rev-parse", "HEAD", cwd=repo)
    (repo / "NOTES.md").write_text("later\n", encoding="utf-8")
    git("add", ".", cwd=repo)
    git("commit", "-q", "-m", "second", cwd=repo)
    return SimpleNamespace(repo=repo, commit=first, fileUrl=f"file://{repo.parent / 'tools'}")


@pytest.fixture
def redirect(monkeypatch, upstream):
    """Serve https://github.com/example/tools from the local upstream fixture."""
    real = fetchPinnedCommit

    def fake(repoUrl, commit, dest):
        assert repoUrl == "https://github.com/example/tools.git"
        return real(upstream.fileUrl, commit, dest)

    monkeypatch.setattr(supportCmd, "fetchPinnedCommit", fake)
    monkeypatch.setattr(support, "fetchPinnedCommit", fake)
    return upstream


def writeNamed(root: Path, skillId: str, **fields) -> Path:
    contributor, slug = skillId.split("/", 1)
    path = root / "registry" / "named" / contributor / f"{slug}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    meta = {"id": skillId, "name": slug.replace("-", " ").title(), "status": "named", "level": "2★",
            "contributor": contributor, "timeline": []}
    meta.update(fields)
    path.write_text("---\n" + yaml.safe_dump(meta, sort_keys=False) + "---\n\nBody.\n", encoding="utf-8")
    return path


def readMeta(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8").split("---", 2)[1])


@pytest.fixture
def registry(tmp_path, upstream):
    root = tmp_path / "repo"
    pin = f"https://github.com/example/tools/blob/{upstream.commit}/skills/upgrade-thing/SKILL.md"
    writeNamed(root, "example/suite", level="4★", suiteComponents=["example/member", "example/upgrade-thing"])
    writeNamed(root, "example/member", suiteRef="example/suite")
    writeNamed(root, "example/upgrade-thing", suiteRef="example/suite", links={"github": pin},
               trustMagnitude=49.9, overallTrustGrade="C")
    writeNamed(root, "example/other")
    writeNamed(root, "example/iced", frozen=True)
    suites = root / "registry" / "suites" / "example"
    suites.mkdir(parents=True)
    (suites / "suite.json").write_text(json.dumps(
        {"id": "example/suite", "capstone": "example/suite",
         "standalones": ["example/member", "example/upgrade-thing"]}, indent=2) + "\n", encoding="utf-8")
    return SimpleNamespace(root=root, pin=pin)


def migrateArgs(root, namedId="example/upgrade-thing", **kw):
    base = dict(registry=str(root), named_id=namedId, supports="example/suite", pin=None, piece_id=None,
                name=None, license_path=None, license=None, upstream_author=None,
                expect_skill_sha256=None, expect_license_sha256=None, reason="HOLD-047 test",
                dry_run=False, yes=True, no_build=True, support_command="migrate")
    base.update(kw)
    return SimpleNamespace(**base)


def addArgs(root, pieceId="upgrade-thing", **kw):
    base = dict(registry=str(root), piece_id=pieceId, name="Upgrade Thing", supports="example/suite",
                pin=None, license_path=None, license=None, upstream_author=None,
                expect_skill_sha256=None, expect_license_sha256=None, reason="HOLD-047 test",
                dry_run=False, yes=True, support_command="add")
    base.update(kw)
    return SimpleNamespace(**base)


def manifestPath(root: Path) -> Path:
    return root / "registry" / "support" / "components.json"


# ---------------------------------------------------------------------------
# migrate: pre-flight refusals write nothing
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("change, message", [
    (dict(supports=""), "must name the skill it supports"),
    (dict(supports="example/ghost"), "not a registered Named Skill"),
    (dict(supports="example/upgrade-thing"), "cannot support itself"),
    (dict(supports="example/iced"), "is frozen"),
    (dict(named_id="example/iced"), "is frozen"),
    (dict(named_id="example/suite", supports="example/other"), "suite capstone"),
    (dict(pin="https://github.com/example/tools/blob/main/skills/upgrade-thing/SKILL.md"), "not a commit-pinned"),
    (dict(pin="https://github.com/example/tools/blob/" + "c" * 40 + "/skills/upgrade-thing/README.md"), "not a commit-pinned"),
    (dict(expect_skill_sha256="0" * 64), "SKILL.md sha256"),
    (dict(expect_license_sha256="0" * 64), "Licence sha256"),
    (dict(license_path="COPYING"), "No licence file"),
    (dict(reason="  "), "--reason must not be empty"),
])
def test_migrate_preflight_refuses_and_writes_nothing(registry, redirect, capsys, change, message):
    target = registry.root / "registry" / "named" / "example" / "upgrade-thing.md"
    before = target.read_bytes()
    suiteBefore = (registry.root / "registry" / "named" / "example" / "suite.md").read_bytes()
    with pytest.raises(SystemExit):
        supportCmd.supportMigrateCommand(migrateArgs(registry.root, **change))
    assert message in capsys.readouterr().err
    assert not manifestPath(registry.root).exists()
    assert target.read_bytes() == before
    assert (registry.root / "registry" / "named" / "example" / "suite.md").read_bytes() == suiteBefore


def treeBytes(root: Path) -> dict[str, bytes]:
    return {str(path.relative_to(root)): path.read_bytes() for path in sorted(root.rglob("*")) if path.is_file()}


def test_migrate_refuses_when_a_named_parent_suite_is_frozen(registry, redirect, capsys):
    """S2: a parent suite listing the source in suiteComponents is frozen."""
    root = registry.root
    writeNamed(root, "example/suite", level="4★", frozen=True,
               suiteComponents=["example/member", "example/upgrade-thing"])
    before = treeBytes(root)
    with pytest.raises(SystemExit):
        supportCmd.supportMigrateCommand(migrateArgs(root, supports="example/other"))
    assert "frozen parent suite(s) example/suite" in capsys.readouterr().err
    assert treeBytes(root) == before


def test_migrate_refuses_when_a_manifest_only_parent_suite_is_frozen(registry, redirect, capsys):
    """S2: the frozen parent lists the source only in its suite manifest."""
    root = registry.root
    writeNamed(root, "example/bundle", frozen=True)
    (root / "registry" / "suites" / "example" / "bundle.json").write_text(json.dumps(
        {"id": "example/bundle", "capstone": "example/bundle",
         "components": ["example/upgrade-thing"]}, indent=2) + "\n", encoding="utf-8")
    before = treeBytes(root)
    with pytest.raises(SystemExit):
        supportCmd.supportMigrateCommand(migrateArgs(root))
    assert "frozen parent suite(s) example/bundle" in capsys.readouterr().err
    assert treeBytes(root) == before


def test_migrate_refuses_when_a_nested_fusion_parent_is_frozen(registry, redirect, capsys):
    root = registry.root
    writeNamed(root, "example/nest", frozen=True)
    (root / "registry" / "suites" / "example" / "grouped.json").write_text(json.dumps(
        {"id": "example/grouped", "suites": [{"fusion": "example/nest", "members": ["example/upgrade-thing"]}]},
        indent=2) + "\n", encoding="utf-8")
    before = treeBytes(root)
    with pytest.raises(SystemExit):
        supportCmd.supportMigrateCommand(migrateArgs(root))
    assert "example/nest" in capsys.readouterr().err
    assert treeBytes(root) == before


def test_migrate_refuses_duplicate_piece_id(registry, redirect, capsys):
    supportCmd.supportAddCommand(addArgs(registry.root, pieceId="upgrade-thing", pin=registry.pin,
                                         supports="example/other"))
    before = manifestPath(registry.root).read_bytes()
    with pytest.raises(SystemExit):
        supportCmd.supportMigrateCommand(migrateArgs(registry.root))
    assert "already exists" in capsys.readouterr().err
    assert manifestPath(registry.root).read_bytes() == before


def test_migrate_refuses_record_that_is_itself_supported(registry, redirect, capsys):
    supportCmd.supportAddCommand(addArgs(registry.root, pieceId="helper", pin=registry.pin,
                                         supports="example/upgrade-thing"))
    with pytest.raises(SystemExit):
        supportCmd.supportMigrateCommand(migrateArgs(registry.root))
    assert "would orphan them" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# migrate: success
# ---------------------------------------------------------------------------

def test_migrate_build_failure_keeps_the_committed_migration_and_exits_nonzero(registry, redirect, monkeypatch, capsys):
    """S4: --build runs after the transaction; its failure does not roll the migration back."""
    root = registry.root

    def failingBuild(_registryPath):
        raise subprocess.CalledProcessError(2, ["gaia", "dev", "docs"])

    monkeypatch.setattr(supportCmd, "_run_docs_build", failingBuild)
    assert supportCmd.supportMigrateCommand(migrateArgs(root, no_build=False)) == 1
    err = capsys.readouterr().err
    assert "the migration is committed" in err and "Run `gaia dev docs`" in err
    assert "every touched file was restored" not in err
    [piece] = readSupportManifestRaw(str(root))["components"]
    assert piece["formerNamedId"] == "example/upgrade-thing"
    assert not (root / "registry" / "named" / "example" / "upgrade-thing.md").exists()


def test_migrate_help_says_build_is_outside_the_transaction():
    import argparse
    parser = argparse.ArgumentParser()
    supportCmd.addSupportParser(parser.add_subparsers(dest="dev_command"))
    migrate = parser._subparsers._group_actions[0].choices["support"]._subparsers._group_actions[0].choices["migrate"]
    assert "not part of the transaction" in migrate.description
    assert "gaia dev docs" in migrate.description


def test_migrate_moves_record_to_unranked_support_piece(registry, redirect):
    root = registry.root
    assert supportCmd.supportMigrateCommand(migrateArgs(root)) == 0

    manifest = json.loads(manifestPath(root).read_text(encoding="utf-8"))
    [piece] = manifest["components"]
    assert piece["id"] == "upgrade-thing"
    assert piece["supports"] == ["example/suite"]
    assert piece["formerNamedId"] == "example/upgrade-thing"
    assert piece["license"] == "MIT"
    assert piece["source"] == {
        "repository": "https://github.com/example/tools",
        "commit": redirect.commit,
        "path": "skills/upgrade-thing",
        "pinnedBlobUrl": registry.pin,
        "skillSha256": SKILLSHA,
        "licensePath": "LICENSE",
        "licenseSha256": MITSHA,
    }
    for rankField in ("level", "trustMagnitude", "overallTrustGrade", "evidence"):
        assert rankField not in piece
    assert validate_support_manifest(manifest, REPO_ROOT / "registry/schema/supportComponent.schema.json") == []

    named = root / "registry" / "named" / "example"
    assert not (named / "upgrade-thing.md").exists()
    suite = readMeta(named / "suite.md")
    assert suite["suiteComponents"] == ["example/member"]
    notes = [event for event in suite["timeline"] if event["action"] == "note"]
    assert len(notes) == 1 and "Support piece 'upgrade-thing' attached" in notes[0]["details"]
    assert "formerly named skill example/upgrade-thing, last rank 2★" in notes[0]["details"]
    assert any("permanently removed (not frozen)" in event["details"] for event in suite["timeline"])
    standalones = json.loads((root / "registry/suites/example/suite.json").read_text())["standalones"]
    assert standalones == ["example/member"]

    record = json.loads((root / "registry/support/migrations/example/upgrade-thing.json").read_text())
    assert record["lastRank"] == "2★" and record["lastTrustMagnitude"] == 49.9
    assert record["lastOverallTrustGrade"] == "C" and record["supportId"] == "upgrade-thing"


def test_migrate_dry_run_writes_nothing(registry, redirect, capsys):
    assert supportCmd.supportMigrateCommand(migrateArgs(registry.root, dry_run=True)) == 0
    assert "Dry run" in capsys.readouterr().out
    assert not manifestPath(registry.root).exists()
    assert (registry.root / "registry/named/example/upgrade-thing.md").exists()


def test_migrate_restores_every_file_when_a_late_step_fails(registry, redirect, monkeypatch):
    root = registry.root
    suiteBefore = (root / "registry/named/example/suite.md").read_bytes()
    manifestBefore = (root / "registry/suites/example/suite.json").read_bytes()

    def boom(*_args, **_kwargs):
        raise RuntimeError("timeline write failed")

    monkeypatch.setattr(supportCmd, "append_skill_event", boom)
    with pytest.raises(RuntimeError):
        supportCmd.supportMigrateCommand(migrateArgs(root))
    assert (root / "registry/named/example/upgrade-thing.md").exists()
    assert (root / "registry/named/example/suite.md").read_bytes() == suiteBefore
    assert (root / "registry/suites/example/suite.json").read_bytes() == manifestBefore
    assert not manifestPath(root).exists()
    assert not (root / "registry/support/migrations/example/upgrade-thing.json").exists()


# ---------------------------------------------------------------------------
# add / rm / list
# ---------------------------------------------------------------------------

def test_add_list_and_rm_round_trip(registry, redirect, capsys):
    root = registry.root
    assert supportCmd.supportAddCommand(addArgs(root, pin=registry.pin, supports="example/suite,example/other")) == 0
    [piece] = readSupportManifestRaw(str(root))["components"]
    assert piece["supports"] == ["example/suite", "example/other"] and "formerNamedId" not in piece
    capsys.readouterr()
    supportCmd.supportListCommand(SimpleNamespace(registry=str(root), target="example/other", json=False))
    assert "upgrade-thing  supports example/suite, example/other" in capsys.readouterr().out

    rmArgs = SimpleNamespace(registry=str(root), piece_id="upgrade-thing", reason="retired", dry_run=False, yes=True)
    assert supportCmd.supportRmCommand(rmArgs) == 0
    assert readSupportManifestRaw(str(root))["components"] == []
    other = readMeta(root / "registry/named/example/other.md")
    assert [event["details"] for event in other["timeline"]][-1].startswith("Support piece 'upgrade-thing' detached")


def test_add_refuses_frozen_target_and_bad_id(registry, redirect, capsys):
    with pytest.raises(SystemExit):
        supportCmd.supportAddCommand(addArgs(registry.root, pieceId="Bad_Id", pin=registry.pin, supports="example/iced"))
    err = capsys.readouterr().err
    assert "is frozen" in err and "kebab-case" in err
    assert not manifestPath(registry.root).exists()


# ---------------------------------------------------------------------------
# gaia dev rm cascade
# ---------------------------------------------------------------------------

def rmArgs(root, skillId, **kw):
    base = dict(registry=str(root), skill_id=skillId, reason="gone", yes=True, no_build=True, with_support=False)
    base.update(kw)
    return SimpleNamespace(**base)


def test_rm_refuses_when_a_piece_supports_only_the_removed_skill(registry, redirect, capsys):
    root = registry.root
    supportCmd.supportAddCommand(addArgs(root, pin=registry.pin, supports="example/other"))
    with pytest.raises(SystemExit):
        meta_remove_command(rmArgs(root, "example/other"))
    assert "--with-support" in capsys.readouterr().err
    assert (root / "registry/named/example/other.md").exists()

    meta_remove_command(rmArgs(root, "example/other", with_support=True))
    assert not (root / "registry/named/example/other.md").exists()
    assert readSupportManifestRaw(str(root))["components"] == []


def test_rm_drops_target_from_multi_target_piece(registry, redirect):
    root = registry.root
    supportCmd.supportAddCommand(addArgs(root, pin=registry.pin, supports="example/suite,example/other"))
    meta_remove_command(rmArgs(root, "example/other"))
    [piece] = readSupportManifestRaw(str(root))["components"]
    assert piece["supports"] == ["example/suite"]


# ---------------------------------------------------------------------------
# rename repoint
# ---------------------------------------------------------------------------

def test_rename_repoints_supports_but_not_history_or_distribution(tmp_path):
    root = tmp_path
    manifest = {"schemaVersion": 1, "components": [{
        "id": "helper", "name": "Helper", "distribution": "example/suite",
        "source": {"repository": "https://github.com/example/suite", "commit": "a" * 40,
                   "path": "skills/helper",
                   "pinnedBlobUrl": "https://github.com/example/suite/blob/" + "a" * 40 + "/skills/helper/SKILL.md",
                   "skillSha256": "b" * 64, "licensePath": "LICENSE", "licenseSha256": "c" * 64},
        "upstreamAuthor": "example", "license": "MIT",
        "supports": ["example/suite", "example/other"], "formerNamedId": "example/suite",
    }]}
    manifestPath(root).parent.mkdir(parents=True)
    manifestPath(root).write_text(json.dumps(manifest), encoding="utf-8")
    messages = rewriteJsonSurfaces(str(root), "example/suite", "example/renamed")
    assert any("Repointed support piece(s) helper" in message for message in messages)
    [piece] = readSupportManifestRaw(str(root))["components"]
    assert piece["supports"] == ["example/renamed", "example/other"]
    assert piece["formerNamedId"] == "example/suite"
    assert piece["distribution"] == "example/suite"


# ---------------------------------------------------------------------------
# installer: shallow pinned fetch and linkless suite roots
# ---------------------------------------------------------------------------

def test_support_piece_fetches_into_the_named_pin_cache_folder(registry, redirect, tmp_path):
    """S1: a support piece uses the same <repo>@<sha12> folder a pinned named skill does."""
    supportCmd.supportMigrateCommand(migrateArgs(registry.root))
    [piece] = readSupportManifestRaw(str(registry.root))["components"]
    cacheRoot = tmp_path / "installcache"
    assert support._fetch_pinned_source(piece, cacheRoot) is not None
    dest = cacheRoot / "example" / pinnedCacheName("tools", redirect.commit)
    assert dest.name == f"tools@{redirect.commit[:12]}"
    assert git("rev-parse", "HEAD", cwd=dest) == redirect.commit
    assert git("rev-parse", "--is-shallow-repository", cwd=dest) == "true"
    assert not (cacheRoot / "example" / f"tools-{redirect.commit}").exists()
    assert not (cacheRoot / "example" / "tools").exists()  # the branch cache is never touched


def test_support_piece_reuses_a_complete_pin_cache_and_rebuilds_a_broken_one(registry, redirect, tmp_path, monkeypatch):
    supportCmd.supportMigrateCommand(migrateArgs(registry.root))
    [piece] = readSupportManifestRaw(str(registry.root))["components"]
    cacheRoot = tmp_path / "installcache"
    dest = cacheRoot / "example" / pinnedCacheName("tools", redirect.commit)
    assert fetchPinnedCommit(redirect.fileUrl, redirect.commit, str(dest))  # as a named install would
    fetches = []
    counting = support.fetchPinnedCommit
    monkeypatch.setattr(support, "fetchPinnedCommit", lambda *a: fetches.append(a) or counting(*a))
    assert support._fetch_pinned_source(piece, cacheRoot) is not None
    assert fetches == []
    (dest / piece["source"]["path"] / "SKILL.md").unlink()  # an incomplete checkout
    assert support._fetch_pinned_source(piece, cacheRoot) is not None
    assert len(fetches) == 1


def test_installer_verifies_a_migrated_piece_from_a_shallow_fetch(registry, redirect, tmp_path):
    supportCmd.supportMigrateCommand(migrateArgs(registry.root))
    [piece] = readSupportManifestRaw(str(registry.root))["components"]
    result = support._fetch_pinned_source(piece, tmp_path / "installcache")
    assert result is not None
    skillDir, licenseFile = result
    assert (skillDir / "SKILL.md").read_text(encoding="utf-8") == SKILLTEXT
    assert licenseFile.name == "LICENSE"


def test_suite_root_without_own_link_still_installs_its_support_pieces(tmp_path, monkeypatch):
    import gaia_cli.install as install

    calls = []
    monkeypatch.setattr(install, "resolve_named_skill_reference", lambda sid, _registry: (
        sid, {"suiteComponents": ["example/member"], "links": {}} if sid == "example/suite" else {"links": {}}))
    monkeypatch.setattr(install, "install_skill", lambda sid, *_args, **_kwargs: calls.append(("skill", sid)) or True)
    monkeypatch.setattr(install, "_install_single", lambda *_args, **_kwargs: pytest.fail("root has no link"))
    monkeypatch.setattr(support, "install_support_components",
                        lambda sid, *_args, **_kwargs: calls.append(("support", sid)) or True)
    assert install.install_suite("example/suite", str(tmp_path)) is True
    assert calls == [("skill", "example/member"), ("support", "example/suite")]


def test_formerNamedId_is_optional_and_pattern_checked():
    schema = REPO_ROOT / "registry/schema/supportComponent.schema.json"
    piece = {
        "id": "helper", "name": "Helper", "distribution": "example/tools",
        "source": {"repository": "https://github.com/example/tools", "commit": "a" * 40, "path": "skills/helper",
                   "pinnedBlobUrl": "https://github.com/example/tools/blob/" + "a" * 40 + "/skills/helper/SKILL.md",
                   "skillSha256": "b" * 64, "licensePath": "LICENSE", "licenseSha256": "c" * 64},
        "upstreamAuthor": "example", "license": "MIT", "supports": ["example/suite"],
    }
    assert validate_support_manifest({"schemaVersion": 1, "components": [piece]}, schema) == []
    piece["formerNamedId"] = "example/helper"
    assert validate_support_manifest({"schemaVersion": 1, "components": [piece]}, schema) == []
    piece["formerNamedId"] = "Not A Named Id"
    assert validate_support_manifest({"schemaVersion": 1, "components": [piece]}, schema)


def test_suite_root_whose_own_link_fails_still_installs_support_pieces(tmp_path, monkeypatch):
    import gaia_cli.install as install

    calls = []
    monkeypatch.setattr(install, "resolve_named_skill_reference", lambda sid, _registry: (
        sid, {"suiteComponents": ["example/member"],
              "links": {"github": "https://github.com/example/suite/blob/main/README.md"}}))
    monkeypatch.setattr(install, "install_skill", lambda *_args, **_kwargs: True)
    monkeypatch.setattr(install, "_install_single", lambda *_args, **_kwargs: False)
    monkeypatch.setattr(support, "install_support_components",
                        lambda sid, *_args, **_kwargs: calls.append(sid) or True)
    assert install.install_suite("example/suite", str(tmp_path)) is False  # the root failure is still reported
    assert calls == ["example/suite"]


def test_named_install_clone_accepts_a_commit_pinned_link(upstream, tmp_path):
    from gaia_cli.install import _clone_repo, isCommitPin

    assert isCommitPin(upstream.commit) and not isCommitPin("main") and not isCommitPin("v1.2.3")
    dest = tmp_path / "cache" / "example" / "tools"
    assert _clone_repo(f"file://{upstream.repo}", upstream.commit, str(dest))
    assert git("rev-parse", "HEAD", cwd=dest) == upstream.commit
    assert git("rev-parse", "--is-shallow-repository", cwd=dest) == "true"
    assert (dest / "skills/upgrade-thing/SKILL.md").is_file() and not (dest / "NOTES.md").exists()


def test_uninstalling_a_linkless_root_releases_its_support_pieces(tmp_path, monkeypatch):
    import gaia_cli.install as install

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("gaia_cli.support.get_gaia_home", lambda: str(tmp_path / "home"))
    monkeypatch.setattr("gaia_cli.install.get_gaia_home", lambda: str(tmp_path / "home"))
    root = Path(support._support_root("local"))
    piece = root / "helper"
    piece.mkdir(parents=True)
    (piece / ".gaia-support-component").write_text("support-only\n", encoding="utf-8")
    support._write_receipts("local", {"installed": [
        {"id": "helper", "localPath": str(piece.resolve()), "targets": ["example/suite"]}]})
    assert install.uninstall_skill("example/suite") is True
    assert not piece.exists()
    assert install.uninstall_skill("example/never") is False


def receiptsWith(tmp_path, monkeypatch, pieces):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("gaia_cli.support.get_gaia_home", lambda: str(tmp_path / "home"))
    monkeypatch.setattr("gaia_cli.install.get_gaia_home", lambda: str(tmp_path / "home"))
    root = Path(support._support_root("local"))
    rows = []
    for pieceId, targets in pieces:
        piece = root / pieceId
        piece.mkdir(parents=True)
        (piece / ".gaia-support-component").write_text("support-only\n", encoding="utf-8")
        rows.append({"id": pieceId, "localPath": str(piece.resolve()), "targets": targets})
    support._write_receipts("local", {"installed": rows})
    return root


def test_uninstalling_a_linkless_root_by_bare_slug_releases_its_support_pieces(tmp_path, monkeypatch):
    """S5: `gaia skills uninstall gbrain` for a root with no manifest entry of its own."""
    import gaia_cli.install as install

    root = receiptsWith(tmp_path, monkeypatch, [("helper", ["garrytan/gbrain"])])
    assert install.uninstall_skill("gbrain") is True
    assert not (root / "helper").exists()
    assert support._read_receipts("local")["installed"] == []


def test_bare_slug_matching_two_linkless_roots_is_ambiguous_and_releases_nothing(tmp_path, monkeypatch, capsys):
    import gaia_cli.install as install

    root = receiptsWith(tmp_path, monkeypatch, [("helper", ["alice/kit"]), ("other", ["bob/kit"])])
    assert install.uninstall_skill("kit") is False
    assert "Ambiguous bare slug 'kit'" in capsys.readouterr().err
    assert (root / "helper").exists() and (root / "other").exists()
    assert install.uninstall_skill("alice/kit") is True
    assert not (root / "helper").exists() and (root / "other").exists()


def test_bare_slug_matching_an_installed_skill_and_a_linkless_root_is_ambiguous(tmp_path, monkeypatch, capsys):
    import gaia_cli.install as install

    root = receiptsWith(tmp_path, monkeypatch, [("helper", ["bob/kit"])])
    installed = tmp_path / "skills" / "kit"
    installed.mkdir(parents=True)
    install.save_manifest({"installed": [{"id": "alice/kit", "localPath": str(installed), "location": "local"}]})
    assert install.uninstall_skill("kit") is False
    assert "Ambiguous bare slug 'kit'" in capsys.readouterr().err
    assert installed.exists() and (root / "helper").exists()


# ---------------------------------------------------------------------------
# migrate: a source record still unlocked in a user skill tree
# ---------------------------------------------------------------------------

def writeTree(root: Path, user: str, skillIds) -> Path:
    path = root / "skill-trees" / user / "skill-tree.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    unlocked = [{"skillId": sid, "level": "2★", "unlockedAt": "2026-05-18T00:00:00Z",
                 "unlockedIn": f"{user}/repo", "combinedFrom": [],
                 "levelHistory": [{"level": "2★", "achievedAt": "2026-05-18T00:00:00Z", "source": "promotion"}]}
                for sid in skillIds]
    path.write_text(json.dumps({"userId": user, "updatedAt": "2026-05-18T00:00:00Z", "unlockedSkills": unlocked,
                                "timeline": [], "stats": {"totalUnlocked": len(unlocked), "deepestLineage": 1},
                                "pendingCombinations": []}, indent=2) + "\n", encoding="utf-8")
    return path


def test_migrate_drops_the_unlocked_entry_and_logs_a_demote_event(registry, redirect):
    root = registry.root
    alice = writeTree(root, "alice", ["example/upgrade-thing", "example/member"])
    bob = writeTree(root, "bob", ["example/member"])
    bobBefore = bob.read_bytes()
    assert supportCmd.supportMigrateCommand(migrateArgs(root)) == 0

    tree = json.loads(alice.read_text(encoding="utf-8"))
    assert [entry["skillId"] for entry in tree["unlockedSkills"]] == ["example/member"]
    assert tree["stats"]["totalUnlocked"] == 1
    [event] = tree["timeline"]
    assert event["action"] == "demote" and event["skillId"] == "example/upgrade-thing"
    assert "support piece 'upgrade-thing'" in event["details"] and "HOLD-047 test" in event["details"]
    assert bob.read_bytes() == bobBefore
    assert not (root / "registry/named/example/upgrade-thing.md").exists()


def test_migrate_dry_run_names_the_trees_and_writes_nothing(registry, redirect, capsys):
    root = registry.root
    alice = writeTree(root, "alice", ["example/upgrade-thing"])
    before = alice.read_bytes()
    assert supportCmd.supportMigrateCommand(migrateArgs(root, dry_run=True)) == 0
    assert "skill-trees/alice/skill-tree.json" in capsys.readouterr().out
    assert alice.read_bytes() == before


@pytest.mark.parametrize("failing", ["append_skill_event", "append_skill_tree_event"])
def test_a_late_failure_leaves_the_user_tree_byte_identical(registry, redirect, monkeypatch, failing):
    root = registry.root
    alice = writeTree(root, "alice", ["example/upgrade-thing", "example/member"])
    before = treeBytes(root)

    def boom(*_args, **_kwargs):
        raise RuntimeError("late write failed")

    monkeypatch.setattr(supportCmd, failing, boom)
    with pytest.raises(RuntimeError):
        supportCmd.supportMigrateCommand(migrateArgs(root))
    assert alice.read_bytes() == before[str(alice.relative_to(root))]
    # Everything but the transaction lock file (gitignored .gaia/) is restored.
    after = treeBytes(root)
    assert {k: v for k, v in after.items() if not k.startswith(".gaia/")} == before


def test_frozen_parent_refusal_holds_for_an_unlocked_record_and_writes_nothing(registry, redirect, capsys):
    root = registry.root
    writeNamed(root, "example/suite", level="4★", frozen=True,
               suiteComponents=["example/member", "example/upgrade-thing"])
    writeTree(root, "alice", ["example/upgrade-thing"])
    before = treeBytes(root)
    with pytest.raises(SystemExit):
        supportCmd.supportMigrateCommand(migrateArgs(root, supports="example/other"))
    assert "frozen parent suite(s) example/suite" in capsys.readouterr().err
    assert treeBytes(root) == before


def test_an_unreadable_user_tree_refuses_before_writing(registry, redirect, capsys):
    root = registry.root
    broken = root / "skill-trees" / "alice" / "skill-tree.json"
    broken.parent.mkdir(parents=True)
    broken.write_text("{not json", encoding="utf-8")
    before = treeBytes(root)
    with pytest.raises(SystemExit):
        supportCmd.supportMigrateCommand(migrateArgs(root))
    assert "skill-trees/alice/skill-tree.json" in capsys.readouterr().err
    assert treeBytes(root) == before


# ---------------------------------------------------------------------------
# migrate: one canonical lock spans the authoritative scan, snapshot, writes and rollback
# ---------------------------------------------------------------------------

def lockHeld(root: Path) -> bool:
    import gaia_cli.canonicalTransaction as tx
    return str(tx._root(root)) in getattr(tx._heldLocks, "roots", set())


def test_a_tree_unlocked_after_the_preview_is_still_retired(registry, redirect, monkeypatch):
    # A concurrent writer unlocks the record after the advisory scan, before
    # the transaction: the authoritative scan inside the lock must see it.
    root = registry.root
    original = supportCmd._confirm_destructive

    def confirmThenRace(*a, **kw):
        original(*a, **kw)
        writeTree(root, "carol", ["example/upgrade-thing"])

    monkeypatch.setattr(supportCmd, "_confirm_destructive", confirmThenRace)
    assert supportCmd.supportMigrateCommand(migrateArgs(root)) == 0
    tree = json.loads((root / "skill-trees/carol/skill-tree.json").read_text(encoding="utf-8"))
    assert tree["unlockedSkills"] == []
    assert [e["action"] for e in tree["timeline"]] == ["demote"]


def test_the_canonical_lock_spans_the_tree_scan_snapshot_and_every_write(registry, redirect, monkeypatch):
    root = registry.root
    writeTree(root, "alice", ["example/upgrade-thing"])
    seen: dict[str, list[bool]] = {}
    import gaia_cli.commands.dev.build as build

    def spy(module, name):
        real = getattr(module, name)

        def wrapper(*a, **kw):
            seen.setdefault(name, []).append(lockHeld(root))
            return real(*a, **kw)
        monkeypatch.setattr(module, name, wrapper)

    for name in ["unlockedInTrees", "snapshotFiles", "writeSupportManifest", "dropUnlockedEntry",
                 "append_skill_event"]:
        spy(supportCmd, name)
    spy(build, "_remove_named_skill")
    assert supportCmd.supportMigrateCommand(migrateArgs(root)) == 0
    # The last tree scan is the authoritative one and runs under the lock.
    assert seen["unlockedInTrees"][-1] is True
    for name in ["snapshotFiles", "writeSupportManifest", "dropUnlockedEntry",
                 "_remove_named_skill", "append_skill_event"]:
        assert seen[name] and all(seen[name]), (name, seen)
    assert not lockHeld(root)


def test_rollback_runs_under_the_canonical_lock(registry, redirect, monkeypatch):
    root = registry.root
    writeTree(root, "alice", ["example/upgrade-thing"])
    held = []
    realRestore = supportCmd.restoreFiles

    def restore(snapshot):
        held.append(lockHeld(root))
        return realRestore(snapshot)

    def boom(*_a, **_kw):
        raise RuntimeError("late write failed")

    monkeypatch.setattr(supportCmd, "restoreFiles", restore)
    monkeypatch.setattr(supportCmd, "append_skill_event", boom)
    with pytest.raises(RuntimeError):
        supportCmd.supportMigrateCommand(migrateArgs(root))
    assert held == [True]


def test_a_record_removed_after_the_preview_refuses_inside_the_lock(registry, redirect, monkeypatch, capsys):
    root = registry.root
    original = supportCmd._confirm_destructive

    def confirmThenRace(*a, **kw):
        original(*a, **kw)
        (root / "registry/named/example/upgrade-thing.md").unlink()

    monkeypatch.setattr(supportCmd, "_confirm_destructive", confirmThenRace)
    before = treeBytes(root)
    with pytest.raises(SystemExit):
        supportCmd.supportMigrateCommand(migrateArgs(root))
    assert "not found" in capsys.readouterr().err
    # Only the concurrent removal itself shows; the migration wrote nothing.
    del before["registry/named/example/upgrade-thing.md"]
    after = treeBytes(root)
    assert {k: v for k, v in after.items() if not k.startswith(".gaia/")} == before
