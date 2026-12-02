"""Guard and verify the one-manifest nested membership writer."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from gaia_cli.commands.dev.nestedSuite import addNestedSuiteMembersCommand

ROOT = Path(__file__).resolve().parents[1]
PARENT = "alice/skills"
NESTED = "alice/engineering"
FROZEN = "alice/historic"


def _named(root, sid, **extra):
    path = root / "registry" / "named" / f"{sid}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("---\n" + yaml.safe_dump({"id": sid, "contributor": sid.split("/")[0], "status": "named", **extra}) + "---\n", encoding="utf-8")
    return path


def _manifest(root, sid, suites=(), standalones=()):
    path = root / "registry" / "suites" / f"{sid}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"id": sid, "name": "Skills", "contributor": sid.split("/")[0], "capstone": sid,
                                "suites": list(suites), "standalones": list(standalones), "createdAt": "2026-01-01"}, indent=2) + "\n")
    return path


@pytest.fixture
def registry(tmp_path):
    root = tmp_path
    schema = root / "registry/schema"
    schema.mkdir(parents=True)
    shutil.copyfile(ROOT / "registry/schema/skillSuite.schema.json", schema / "skillSuite.schema.json")
    for sid in [PARENT, NESTED, "alice/productivity", "alice/a", "alice/b", "alice/other", "bob/tool"]:
        _named(root, sid)
    _named(root, FROZEN, frozen=True)
    file = _manifest(root, PARENT, [
        {"id": "engineering", "name": "Engineering", "fusion": NESTED, "members": [FROZEN]},
        {"id": "productivity", "name": "Productivity", "fusion": "alice/productivity", "members": ["alice/other"]},
    ])
    return root, file


def _args(root, *members, nested=NESTED, dry_run=False):
    return SimpleNamespace(registry=root, parent_id=PARENT, nested_id=nested, members=list(members), dry_run=dry_run)


def _bytes(root):
    return {p.relative_to(root): p.read_bytes() for p in (root / "registry").rglob("*") if p.is_file()}


def test_dry_run_apply_and_replay_only_change_the_selected_manifest(registry, capsys):
    root, manifest = registry
    before = _bytes(root)
    initial_tree = sorted(root.rglob("*"))
    args = _args(root, "alice/b", "alice/a", dry_run=True)
    assert addNestedSuiteMembersCommand(args) == 0
    assert "would append alice/b, alice/a" in capsys.readouterr().out
    assert _bytes(root) == before
    assert sorted(root.rglob("*")) == initial_tree

    args.dry_run = False
    assert addNestedSuiteMembersCommand(args) == 0
    after = _bytes(root)
    rel = manifest.relative_to(root)
    assert set(before) == set(after)
    assert [k for k in before if before[k] != after[k]] == [rel]
    expected = json.loads(before[rel])
    expected["suites"][0]["members"] += ["alice/b", "alice/a"]
    document = json.loads(after[rel])
    assert document.pop("updatedAt")
    assert document == expected
    assert addNestedSuiteMembersCommand(args) == 0
    assert _bytes(root) == after


@pytest.mark.parametrize("members,nested", [
    (["alice/a", "alice/a"], NESTED), ([NESTED], NESTED), ([PARENT], NESTED),
    (["bob/tool"], NESTED), (["alice/../b"], NESTED), (["alice/missing"], NESTED),
    (["alice/other"], NESTED), ([FROZEN], NESTED), (["alice/a"], "alice/nonexistent"),
])
def test_invalid_frozen_or_elsewhere_memberships_leave_files_unchanged(registry, members, nested):
    root, _ = registry
    snapshot = _bytes(root)
    with pytest.raises(SystemExit):
        addNestedSuiteMembersCommand(_args(root, *members, nested=nested))
    assert _bytes(root) == snapshot


@pytest.mark.parametrize("protected", [PARENT, NESTED])
def test_refuses_frozen_parent_or_child(registry, protected):
    root, _ = registry
    _named(root, protected, frozen=True)
    snapshot = _bytes(root)
    with pytest.raises(SystemExit):
        addNestedSuiteMembersCommand(_args(root, "alice/a"))
    assert _bytes(root) == snapshot


def test_refuses_membership_in_other_manifest_even_when_frontmatter_lacks_suite_ref(registry):
    root, _ = registry
    _named(root, "alice/frozen-suite", frozen=True)
    other = _manifest(root, "alice/frozen-suite", standalones=["alice/a"])
    other.rename(other.with_name("legacy-filename.json"))
    assert addNestedSuiteMembersCommand(_args(root, "alice/b", dry_run=True)) == 0
    snapshot = _bytes(root)
    with pytest.raises(SystemExit):
        addNestedSuiteMembersCommand(_args(root, "alice/a"))
    assert _bytes(root) == snapshot


def test_refuses_competing_manifest_for_nested_fusion(registry):
    root, _ = registry
    _manifest(root, NESTED, standalones=[FROZEN])
    snapshot = _bytes(root)
    with pytest.raises(SystemExit):
        addNestedSuiteMembersCommand(_args(root, "alice/a"))
    assert _bytes(root) == snapshot


@pytest.mark.parametrize("protected", [PARENT, NESTED])
def test_manifest_edges_do_not_reclassify_a_self_frozen_record(registry, protected, capsys):
    root, _ = registry
    _named(root, protected, timeline=[{"action": "upstream_deprecated"}])
    snapshot = _bytes(root)
    with pytest.raises(SystemExit):
        addNestedSuiteMembersCommand(_args(root, "alice/a"))
    assert "Frozen named skills" in capsys.readouterr().err
    assert _bytes(root) == snapshot


def test_frozen_outer_capstone_propagates_over_manifest_only_edge(registry, capsys):
    root, _ = registry
    _named(root, "alice/outer", frozen=True)
    _manifest(root, "alice/outer", standalones=[PARENT])
    snapshot = _bytes(root)
    with pytest.raises(SystemExit):
        addNestedSuiteMembersCommand(_args(root, "alice/a"))
    assert "Frozen named skills" in capsys.readouterr().err
    assert _bytes(root) == snapshot


def test_all_custody_consumers_follow_the_legacy_manifest_path_owner(registry, capsys):
    from gaia_cli.commands.dev.supportCmd import frozenParentSuites, loadNamedRecords
    from gaia_cli.frozen import manifestCustodyEdges, registryFrozenIds

    root, _ = registry
    owner = "alice/legacy-owner"
    _named(root, owner, frozen=True)
    other = _manifest(root, "alice/declared-owner", standalones=[PARENT])
    other.rename(other.with_name("legacy-owner.json"))
    records = loadNamedRecords(root)
    assert manifestCustodyEdges(root)[owner] == {PARENT}
    assert {owner, PARENT, NESTED} <= registryFrozenIds((meta for _, meta in records.values()), root)
    assert frozenParentSuites(root, PARENT, records) == [owner]

    before = _bytes(root)
    with pytest.raises(SystemExit):
        addNestedSuiteMembersCommand(_args(root, "alice/a"))
    assert "Frozen named skills" in capsys.readouterr().err
    assert _bytes(root) == before


def test_frozen_custody_propagates_through_a_manifest_without_named_record(registry, capsys):
    root, _ = registry
    _named(root, "alice/outer", frozen=True)
    _manifest(root, "alice/outer", standalones=["alice/ghost"])
    _manifest(root, "alice/ghost", standalones=[PARENT])
    snapshot = _bytes(root)
    with pytest.raises(SystemExit):
        addNestedSuiteMembersCommand(_args(root, "alice/a"))
    assert "Frozen named skills" in capsys.readouterr().err
    assert _bytes(root) == snapshot


def test_frozen_custody_mixes_stored_and_manifest_edges_through_a_missing_record(registry, capsys):
    root, _ = registry
    _named(root, "alice/outer", frozen=True, suiteComponents=["alice/ghost"])
    _manifest(root, "alice/ghost", standalones=[PARENT])
    snapshot = _bytes(root)
    with pytest.raises(SystemExit):
        addNestedSuiteMembersCommand(_args(root, "alice/a"))
    assert "Frozen named skills" in capsys.readouterr().err
    assert _bytes(root) == snapshot


def test_active_capstone_removal_event_does_not_freeze_the_suite(registry):
    root, _ = registry
    _named(root, NESTED, suiteComponents=[FROZEN], timeline=[{"action": "upstream_deprecated"}])
    assert addNestedSuiteMembersCommand(_args(root, "alice/a", dry_run=True)) == 0


def test_refuses_existing_reverse_stored_membership(registry, capsys):
    root, _ = registry
    _named(root, "alice/other-capstone", suiteComponents=["alice/a"])
    snapshot = _bytes(root)
    with pytest.raises(SystemExit):
        addNestedSuiteMembersCommand(_args(root, "alice/a"))
    assert "Stored component refs" in capsys.readouterr().err
    assert _bytes(root) == snapshot


@pytest.mark.parametrize("alias", ["wrong-path", "symlink"])
def test_refuses_alias_named_record_paths(registry, alias, capsys):
    root, _ = registry
    canonical = root / "registry/named/alice/a.md"
    if alias == "wrong-path":
        canonical.rename(canonical.with_name("wrong-name.md"))
    else:
        outside = root / "a.md"
        canonical.rename(outside)
        try:
            canonical.symlink_to(outside)
        except OSError:
            pytest.skip("host cannot create symlinks")
    snapshot = _bytes(root)
    with pytest.raises(SystemExit):
        addNestedSuiteMembersCommand(_args(root, "alice/a"))
    assert "path" in capsys.readouterr().err
    assert _bytes(root) == snapshot


def test_refuses_stale_manifest_between_preflight_and_write(registry, monkeypatch):
    from gaia_cli.commands.dev import nestedSuite

    root, manifest = registry
    prepare = nestedSuite._stage
    replacement = manifest.read_bytes() + b"\n"

    def concurrent_edit(*args):
        staged = prepare(*args)
        manifest.write_bytes(replacement)
        return staged

    monkeypatch.setattr(nestedSuite, "_stage", concurrent_edit)
    with pytest.raises(SystemExit):
        addNestedSuiteMembersCommand(_args(root, "alice/a"))
    assert manifest.read_bytes() == replacement
    assert not list(manifest.parent.glob("*.tmp"))


@pytest.mark.parametrize("entrypoint", ["gaia_cli.main", "gaia_cli.impl"])
def test_both_entrypoints_require_verifier_and_dispatch(registry, monkeypatch, entrypoint):
    root, manifest = registry
    command = "add-nested-suite-members"
    monkeypatch.setattr(sys, "argv", ["gaia", "--registry", str(root), "dev", command, PARENT, NESTED, "alice/a"])
    main = import_module(entrypoint).main
    calls = []

    def deny(label, registry_path):
        assert label == f"dev {command}" and Path(registry_path) == root
        raise SystemExit(1)

    monkeypatch.setattr("gaia_cli.authz.require_operator", deny)
    snapshot = _bytes(root)
    with pytest.raises(SystemExit):
        main()
    assert _bytes(root) == snapshot

    monkeypatch.setattr("gaia_cli.authz.require_operator", lambda *args: calls.append(args))
    initial_tree = sorted(root.rglob("*"))
    monkeypatch.setattr(sys, "argv", [*sys.argv, "--dry-run"])
    main()
    assert sorted(root.rglob("*")) == initial_tree
    assert _bytes(root) == snapshot
    monkeypatch.setattr(sys, "argv", sys.argv[:-1])
    main()
    assert [call[0] for call in calls] == [f"dev {command}"] * 2
    assert json.loads(manifest.read_text())["suites"][0]["members"] == [FROZEN, "alice/a"]


def test_help_surface_imports_without_third_party_dependencies():
    # The wheel smoke test installs with --no-deps; command discovery imports every
    # module, so a top-level jsonschema/yaml import would break `gaia --help`.
    code = (
        "import sys; sys.modules['jsonschema'] = None; sys.modules['yaml'] = None\n"
        "import argparse\n"
        "from gaia_cli.commands.dev.nestedSuite import configureNestedSuiteMembers\n"
        "parser = argparse.ArgumentParser(); sub = parser.add_subparsers()\n"
        "configureNestedSuiteMembers(sub)\n"
        "print('ok')\n"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                            env={**os.environ, "PYTHONPATH": str(ROOT / "src")})
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "ok"
