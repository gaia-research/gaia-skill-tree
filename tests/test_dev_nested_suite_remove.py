"""Guard and verify the nested membership remover, the inverse of add-nested-suite-members."""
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

from gaia_cli.commands.dev.nestedSuite import addNestedSuiteMembersCommand, removeNestedSuiteMembersCommand

ROOT = Path(__file__).resolve().parents[1]
PARENT = "alice/skills"
NESTED = "alice/engineering"
FROZEN = "alice/historic"


def writeNamed(root, sid, **extra):
    path = root / "registry" / "named" / f"{sid}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("---\n" + yaml.safe_dump({"id": sid, "contributor": sid.split("/")[0], "status": "named", **extra})
                    + "---\nBody text.\n", encoding="utf-8")
    return path


def writeManifest(root, sid, suites=(), standalones=()):
    path = root / "registry" / "suites" / f"{sid}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"id": sid, "name": "Skills", "contributor": sid.split("/")[0], "capstone": sid,
                                "suites": list(suites), "standalones": list(standalones), "createdAt": "2026-01-01"},
                               indent=2) + "\n")
    return path


@pytest.fixture
def registry(tmp_path):
    root = tmp_path
    schema = root / "registry/schema"
    schema.mkdir(parents=True)
    shutil.copyfile(ROOT / "registry/schema/skillSuite.schema.json", schema / "skillSuite.schema.json")
    for sid in [PARENT, NESTED, "alice/productivity", "alice/a", "alice/b", "alice/c", "alice/other", "bob/tool"]:
        writeNamed(root, sid)
    writeNamed(root, FROZEN, frozen=True)
    file = writeManifest(root, PARENT, [
        {"id": "engineering", "name": "Engineering", "fusion": NESTED, "members": [FROZEN, "alice/a", "alice/b"]},
        {"id": "productivity", "name": "Productivity", "fusion": "alice/productivity", "members": ["alice/other"]},
    ])
    return root, file


def removeArgs(root, *members, nested=NESTED, dryRun=False):
    return SimpleNamespace(registry=root, parent_id=PARENT, nested_id=nested, members=list(members), dry_run=dryRun)


def snapshotBytes(root):
    return {p.relative_to(root): p.read_bytes() for p in (root / "registry").rglob("*") if p.is_file()}


def test_dry_run_apply_and_replay_only_change_the_selected_manifest(registry, capsys):
    root, manifest = registry
    before = snapshotBytes(root)
    initialTree = sorted(root.rglob("*"))
    args = removeArgs(root, "alice/b", "alice/a", dryRun=True)
    assert removeNestedSuiteMembersCommand(args) == 0
    assert "would remove alice/b, alice/a" in capsys.readouterr().out
    assert snapshotBytes(root) == before
    assert sorted(root.rglob("*")) == initialTree

    args.dry_run = False
    assert removeNestedSuiteMembersCommand(args) == 0
    after = snapshotBytes(root)
    rel = manifest.relative_to(root)
    assert set(before) == set(after)
    assert [k for k in before if before[k] != after[k]] == [rel]
    expected = json.loads(before[rel])
    expected["suites"][0]["members"] = [FROZEN]
    document = json.loads(after[rel])
    assert document.pop("updatedAt")
    assert document == expected

    capsys.readouterr()
    with pytest.raises(SystemExit):
        removeNestedSuiteMembersCommand(args)
    assert "Not current members" in capsys.readouterr().err
    assert snapshotBytes(root) == after


def test_add_then_remove_restores_the_manifest_members(registry):
    root, manifest = registry
    before = json.loads(manifest.read_text())
    assert addNestedSuiteMembersCommand(SimpleNamespace(registry=root, parent_id=PARENT, nested_id=NESTED,
                                                        members=["alice/c"], dry_run=False)) == 0
    assert json.loads(manifest.read_text())["suites"][0]["members"][-1] == "alice/c"
    assert removeNestedSuiteMembersCommand(removeArgs(root, "alice/c")) == 0
    after = json.loads(manifest.read_text())
    after.pop("updatedAt")
    assert after == before


@pytest.mark.parametrize("members,nested", [
    (["alice/a", "alice/a"], NESTED), ([NESTED], NESTED), ([PARENT], NESTED),
    (["bob/tool"], NESTED), (["alice/../b"], NESTED), (["alice/missing"], NESTED),
    (["alice/other"], NESTED), (["alice/c"], NESTED), ([FROZEN], NESTED), (["alice/a"], "alice/nonexistent"),
])
def test_invalid_absent_or_frozen_memberships_leave_files_unchanged(registry, members, nested):
    root, _ = registry
    snapshot = snapshotBytes(root)
    with pytest.raises(SystemExit):
        removeNestedSuiteMembersCommand(removeArgs(root, *members, nested=nested))
    assert snapshotBytes(root) == snapshot


def test_absent_member_names_every_missing_id_and_removes_nothing(registry, capsys):
    root, _ = registry
    snapshot = snapshotBytes(root)
    with pytest.raises(SystemExit):
        removeNestedSuiteMembersCommand(removeArgs(root, "alice/a", "alice/c", "alice/other"))
    err = capsys.readouterr().err
    assert "Not current members of 'alice/engineering' in 'alice/skills': alice/c, alice/other." in err
    assert "Nothing was removed." in err
    assert snapshotBytes(root) == snapshot


def test_refuses_to_empty_a_nested_suite(registry, capsys):
    root, manifest = registry
    manifest.write_text(manifest.read_text().replace(f'"{FROZEN}",', ""))
    snapshot = snapshotBytes(root)
    with pytest.raises(SystemExit):
        removeNestedSuiteMembersCommand(removeArgs(root, "alice/a", "alice/b"))
    assert "Refusing to empty" in capsys.readouterr().err
    assert snapshotBytes(root) == snapshot


@pytest.mark.parametrize("protected", [PARENT, NESTED])
def test_refuses_frozen_parent_or_child(registry, protected):
    root, _ = registry
    writeNamed(root, protected, frozen=True)
    snapshot = snapshotBytes(root)
    with pytest.raises(SystemExit):
        removeNestedSuiteMembersCommand(removeArgs(root, "alice/a"))
    assert snapshotBytes(root) == snapshot


def test_refuses_a_self_frozen_member_even_by_timeline(registry, capsys):
    root, _ = registry
    writeNamed(root, "alice/a", timeline=[{"action": "upstream_deprecated"}])
    snapshot = snapshotBytes(root)
    with pytest.raises(SystemExit):
        removeNestedSuiteMembersCommand(removeArgs(root, "alice/a"))
    assert "Frozen named skills" in capsys.readouterr().err
    assert snapshotBytes(root) == snapshot


def test_refuses_competing_manifest_for_nested_fusion(registry):
    root, _ = registry
    writeManifest(root, NESTED, standalones=[FROZEN])
    snapshot = snapshotBytes(root)
    with pytest.raises(SystemExit):
        removeNestedSuiteMembersCommand(removeArgs(root, "alice/a"))
    assert snapshotBytes(root) == snapshot


@pytest.mark.parametrize("protected", [PARENT, NESTED])
def test_manifest_edges_do_not_reclassify_a_self_frozen_record(registry, protected, capsys):
    root, _ = registry
    writeNamed(root, protected, timeline=[{"action": "upstream_deprecated"}])
    snapshot = snapshotBytes(root)
    with pytest.raises(SystemExit):
        removeNestedSuiteMembersCommand(removeArgs(root, "alice/a"))
    assert "Frozen named skills" in capsys.readouterr().err
    assert snapshotBytes(root) == snapshot


def test_frozen_outer_capstone_propagates_over_manifest_only_edge(registry, capsys):
    root, _ = registry
    writeNamed(root, "alice/outer", frozen=True)
    writeManifest(root, "alice/outer", standalones=[PARENT])
    snapshot = snapshotBytes(root)
    with pytest.raises(SystemExit):
        removeNestedSuiteMembersCommand(removeArgs(root, "alice/a"))
    assert "Frozen named skills" in capsys.readouterr().err
    assert snapshotBytes(root) == snapshot


def test_frozen_custody_propagates_through_a_manifest_without_named_record(registry, capsys):
    root, _ = registry
    writeNamed(root, "alice/outer", frozen=True)
    writeManifest(root, "alice/outer", standalones=["alice/ghost"])
    writeManifest(root, "alice/ghost", standalones=[PARENT])
    snapshot = snapshotBytes(root)
    with pytest.raises(SystemExit):
        removeNestedSuiteMembersCommand(removeArgs(root, "alice/a"))
    assert "Frozen named skills" in capsys.readouterr().err
    assert snapshotBytes(root) == snapshot


def test_frozen_custody_mixes_stored_and_manifest_edges_through_a_missing_record(registry, capsys):
    root, _ = registry
    writeNamed(root, "alice/outer", frozen=True, suiteComponents=["alice/ghost"])
    writeManifest(root, "alice/ghost", standalones=[PARENT])
    snapshot = snapshotBytes(root)
    with pytest.raises(SystemExit):
        removeNestedSuiteMembersCommand(removeArgs(root, "alice/a"))
    assert "Frozen named skills" in capsys.readouterr().err
    assert snapshotBytes(root) == snapshot


def test_active_capstone_removal_event_does_not_freeze_the_suite(registry):
    root, _ = registry
    writeNamed(root, NESTED, suiteComponents=[FROZEN], timeline=[{"action": "upstream_deprecated"}])
    assert removeNestedSuiteMembersCommand(removeArgs(root, "alice/a", dryRun=True)) == 0


def test_clears_a_synced_suite_ref_with_a_timeline_note(registry, capsys):
    root, manifest = registry
    record = writeNamed(root, "alice/a", suiteRef=PARENT)
    untouched = writeNamed(root, "alice/b", suiteRef=PARENT)
    before = snapshotBytes(root)

    assert removeNestedSuiteMembersCommand(removeArgs(root, "alice/a", dryRun=True)) == 0
    assert "would clear stored suiteRef alice/skills on alice/a" in capsys.readouterr().out
    assert snapshotBytes(root) == before

    assert removeNestedSuiteMembersCommand(removeArgs(root, "alice/a")) == 0
    assert "Cleared stored suiteRef alice/skills on alice/a" in capsys.readouterr().out
    after = snapshotBytes(root)
    changed = sorted(str(k) for k in before if before[k] != after[k])
    assert changed == sorted([str(manifest.relative_to(root)), str(record.relative_to(root))])
    assert untouched.read_bytes() == before[untouched.relative_to(root)]
    text = record.read_text(encoding="utf-8")
    meta = yaml.safe_load(text.split("---", 2)[1])
    assert "suiteRef" not in meta and meta["updatedAt"]
    event = meta["timeline"][-1]
    assert event["action"] == "note" and event["timestamp"] and "contributor" in event
    assert event["details"] == ("Removed from nested suite alice/engineering in alice/skills "
                                "(gaia dev remove-nested-suite-members); cleared stored suiteRef alice/skills.")
    assert text.endswith("---\nBody text.\n")


@pytest.mark.parametrize("failAt", [2, 3])
def test_write_failure_restores_every_file_and_leaves_no_timeline_note(registry, monkeypatch, failAt):
    from gaia_cli.commands.dev import nestedSuite

    root, manifest = registry
    first = writeNamed(root, "alice/a", suiteRef=PARENT)
    second = writeNamed(root, "alice/b", suiteRef=PARENT)
    before = snapshotBytes(root)
    real = nestedSuite._replace_manifest
    calls = []

    def flaky(path, payload):
        calls.append(path)
        if len(calls) == failAt:
            raise OSError("injected write failure")
        real(path, payload)

    monkeypatch.setattr(nestedSuite, "_replace_manifest", flaky)
    with pytest.raises(SystemExit):
        removeNestedSuiteMembersCommand(removeArgs(root, "alice/a", "alice/b"))
    # failAt 2 fails the second record; failAt 3 fails the manifest after both records landed.
    assert calls[:failAt] == ([first, second] if failAt == 2 else [first, second, manifest])
    assert snapshotBytes(root) == before
    assert b"cleared stored suiteRef" not in first.read_bytes() + second.read_bytes()
    assert not list(root.rglob("*.tmp"))


def test_incomplete_rollback_is_reported_with_every_unrestored_path(registry, monkeypatch, capsys):
    from gaia_cli.commands.dev import nestedSuite

    root, manifest = registry
    first = writeNamed(root, "alice/a", suiteRef=PARENT)
    second = writeNamed(root, "alice/b", suiteRef=PARENT)
    real = nestedSuite._replace_manifest
    calls = []

    def flaky(path, payload):
        calls.append(path)
        if len(calls) >= 3:  # the manifest write and every later atomic restore fail
            raise OSError("injected write failure")
        real(path, payload)

    monkeypatch.setattr(nestedSuite, "_replace_manifest", flaky)
    realWrite = Path.write_bytes

    def stuck(self, data):
        if self == first:
            raise OSError("disk full")
        return realWrite(self, data)

    monkeypatch.setattr(Path, "write_bytes", stuck)
    with pytest.raises(SystemExit):
        removeNestedSuiteMembersCommand(removeArgs(root, "alice/a", "alice/b"))
    out = capsys.readouterr()
    report = out.out + out.err
    assert "rollback is INCOMPLETE" in report
    assert str(first) in report and "git checkout --" in report
    # The second record was restored in place; only the first is reported.
    assert str(second) not in report.split("INCOMPLETE for:")[1].split("These files")[0]
    assert b"cleared stored suiteRef" not in second.read_bytes()


def test_happy_path_writes_records_before_the_manifest(registry, monkeypatch):
    from gaia_cli.commands.dev import nestedSuite

    root, manifest = registry
    first = writeNamed(root, "alice/a", suiteRef=PARENT)
    second = writeNamed(root, "alice/b", suiteRef=PARENT)
    real = nestedSuite._replace_manifest
    calls = []
    monkeypatch.setattr(nestedSuite, "_replace_manifest", lambda path, payload: (calls.append(path), real(path, payload))[1])
    assert removeNestedSuiteMembersCommand(removeArgs(root, "alice/a", "alice/b")) == 0
    assert calls == [first, second, manifest]
    for record in (first, second):
        assert "suiteRef" not in yaml.safe_load(record.read_text(encoding="utf-8").split("---", 2)[1])
        assert record.read_text(encoding="utf-8").count("cleared stored suiteRef") == 1
    assert json.loads(manifest.read_text())["suites"][0]["members"] == [FROZEN]


def test_keeps_suite_ref_when_another_manifest_still_lists_the_member(registry, capsys):
    root, _ = registry
    writeNamed(root, "alice/a", suiteRef=PARENT)
    writeNamed(root, "alice/bundle")
    writeManifest(root, "alice/bundle", standalones=["alice/a"])
    assert removeNestedSuiteMembersCommand(removeArgs(root, "alice/a", dryRun=True)) == 0
    assert "suiteRef" not in capsys.readouterr().out


def test_refuses_member_with_a_different_stored_suite_ref(registry, capsys):
    root, _ = registry
    writeNamed(root, "alice/a", suiteRef="alice/productivity")
    snapshot = snapshotBytes(root)
    with pytest.raises(SystemExit):
        removeNestedSuiteMembersCommand(removeArgs(root, "alice/a"))
    assert "different stored suiteRef" in capsys.readouterr().err
    assert snapshotBytes(root) == snapshot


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
    snapshot = snapshotBytes(root)
    with pytest.raises(SystemExit):
        removeNestedSuiteMembersCommand(removeArgs(root, "alice/a"))
    assert "path" in capsys.readouterr().err
    assert snapshotBytes(root) == snapshot


@pytest.mark.parametrize("target", ["manifest", "record"])
def test_refuses_stale_state_between_preflight_and_write(registry, monkeypatch, target):
    from gaia_cli.commands.dev import nestedSuite

    root, manifest = registry
    record = writeNamed(root, "alice/a", suiteRef=PARENT)
    edited = manifest if target == "manifest" else record
    prepare = nestedSuite.stageRemoval
    replacement = edited.read_bytes() + b"\n"

    def concurrentEdit(*args):
        staged = prepare(*args)
        edited.write_bytes(replacement)
        return staged

    monkeypatch.setattr(nestedSuite, "stageRemoval", concurrentEdit)
    snapshot = snapshotBytes(root)
    with pytest.raises(SystemExit):
        removeNestedSuiteMembersCommand(removeArgs(root, "alice/a"))
    assert edited.read_bytes() == replacement
    snapshot[edited.relative_to(root)] = replacement
    assert snapshotBytes(root) == snapshot
    assert not list(root.rglob("*.tmp"))


@pytest.mark.parametrize("entrypoint", ["gaia_cli.main", "gaia_cli.impl"])
def test_both_entrypoints_require_verifier_and_dispatch(registry, monkeypatch, entrypoint):
    root, manifest = registry
    command = "remove-nested-suite-members"
    monkeypatch.setattr(sys, "argv", ["gaia", "--registry", str(root), "dev", command, PARENT, NESTED, "alice/a"])
    main = import_module(entrypoint).main
    calls = []

    def deny(label, registryPath):
        assert label == f"dev {command}" and Path(registryPath) == root
        raise SystemExit(1)

    monkeypatch.setattr("gaia_cli.authz.require_operator", deny)
    snapshot = snapshotBytes(root)
    with pytest.raises(SystemExit):
        main()
    assert snapshotBytes(root) == snapshot

    monkeypatch.setattr("gaia_cli.authz.require_operator", lambda *args: calls.append(args))
    initialTree = sorted(root.rglob("*"))
    monkeypatch.setattr(sys, "argv", [*sys.argv, "--dry-run"])
    main()
    assert sorted(root.rglob("*")) == initialTree
    assert snapshotBytes(root) == snapshot
    monkeypatch.setattr(sys, "argv", sys.argv[:-1])
    main()
    assert [call[0] for call in calls] == [f"dev {command}"] * 2
    assert json.loads(manifest.read_text())["suites"][0]["members"] == [FROZEN, "alice/b"]


def test_help_surface_registers_both_verbs_without_third_party_dependencies():
    # The wheel smoke test installs with --no-deps; command discovery imports every
    # module, so a top-level jsonschema/yaml import would break `gaia --help`.
    code = (
        "import sys; sys.modules['jsonschema'] = None; sys.modules['yaml'] = None\n"
        "import argparse\n"
        "from gaia_cli.commands.dev.nestedSuite import configureNestedSuiteMembers\n"
        "parser = argparse.ArgumentParser(); sub = parser.add_subparsers(dest='cmd')\n"
        "configureNestedSuiteMembers(sub)\n"
        "args = parser.parse_args(['remove-nested-suite-members', 'a/p', 'a/n', 'a/m', '--dry-run'])\n"
        "print(args.cmd, args.members, args.dry_run)\n"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                            env={**os.environ, "PYTHONPATH": str(ROOT / "src")})
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "remove-nested-suite-members ['a/m'] True"
