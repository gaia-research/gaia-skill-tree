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
