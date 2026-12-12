"""Registry-reading scripts warn on stderr instead of silently skipping bad files."""

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_trust_appraise_warns_on_bad_node(tmp_path, capsys):
    nodes = tmp_path / "registry" / "nodes"
    nodes.mkdir(parents=True)
    (nodes / "bad.json").write_text("{not json", encoding="utf-8")
    (nodes / "ok.json").write_text('{"id": "ok"}', encoding="utf-8")
    mod = _load("trust_appraise")
    generic, _ = mod._load_registry_maps(tmp_path)
    assert "ok" in generic
    assert "bad.json" in capsys.readouterr().err


def test_apex_audit_reuses_trustmagnitude_parseiso():
    mod = _load("auditApexAtG7")
    from gaia_cli.trustMagnitude import _parseIso

    assert mod._parseIso is _parseIso
    assert not hasattr(mod, "_parseIsoDate")


def test_trust_appraise_skips_unhashable_ids(tmp_path, capsys):
    nodes = tmp_path / "registry" / "nodes"
    nodes.mkdir(parents=True)
    (nodes / "listid.json").write_text('{"id": ["a"]}', encoding="utf-8")
    (nodes / "ok.json").write_text('{"id": "ok"}', encoding="utf-8")
    named = tmp_path / "registry" / "named" / "someone"
    named.mkdir(parents=True)
    (named / "listid.md").write_text("---\nid: [a]\n---\nbody\n", encoding="utf-8")
    (named / "dictid.md").write_text("---\nid: {a: b}\n---\nbody\n", encoding="utf-8")
    (named / "ok.md").write_text("---\nid: someone/ok\n---\nbody\n", encoding="utf-8")
    mod = _load("trust_appraise")
    generic, named_map = mod._load_registry_maps(tmp_path)
    assert list(generic) == ["ok"]
    assert list(named_map) == ["someone/ok"]
    err = capsys.readouterr().err
    assert "skipped 3 unreadable" in err
    assert "listid.json" in err and "listid.md" in err and "dictid.md" in err
