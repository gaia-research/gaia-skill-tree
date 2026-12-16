"""Regression tests for validator handlers that used to swallow failures silently."""

from __future__ import annotations

import json
from pathlib import Path

from scripts import syncDocsGraphAssets, validate, validate_skills


def test_orphan_search_warns_when_markdown_is_unreadable(tmp_path: Path):
    skill = tmp_path / "sample"
    skill.mkdir()
    (skill / "SKILL.md").write_text(
        "---\nname: sample\ndescription: A sample skill used for validator tests.\n---\n\n# Sample\n",
        encoding="utf-8",
    )
    (skill / "notes.md").write_bytes(b"\xff\xfe\x00 not valid utf-8 \xc3\x28")
    (skill / "extra.txt").write_text("asset", encoding="utf-8")

    errors, warnings = validate_skills.validate_skill(skill)

    assert any("Could not read markdown" in w and "notes.md" in w for w in warnings)


def test_orphan_search_clean_skill_has_no_read_warning(tmp_path: Path):
    skill = tmp_path / "sample"
    skill.mkdir()
    (skill / "SKILL.md").write_text(
        "---\nname: sample\ndescription: A sample skill used for validator tests.\n---\n\n# Sample\nSee extra.md\n",
        encoding="utf-8",
    )
    (skill / "extra.md").write_text("# Extra\n", encoding="utf-8")

    _errors, warnings = validate_skills.validate_skill(skill)

    assert not any("Could not read markdown" in w for w in warnings)


def test_validate_suites_tolerates_unparseable_named_file(tmp_path: Path):
    named = tmp_path / "named" / "someone"
    named.mkdir(parents=True)
    (named / "broken.md").write_text("no frontmatter here\n", encoding="utf-8")
    suites = tmp_path / "suites"
    suites.mkdir()
    (suites / "s.json").write_text(json.dumps({"id": "s"}), encoding="utf-8")

    errors = validate.validate_suites(
        {}, suites_dir=str(suites), named_dir=str(tmp_path / "named"), schema_dir=str(tmp_path / "schema")
    )

    # The unparseable named file is reported by validate_named_skills; here the
    # suite check must keep running and report the suite problems instead.
    assert isinstance(errors, list)


def test_sync_warns_when_gate_config_unreadable(tmp_path: Path, monkeypatch, capsys):
    registry = tmp_path / "registry"
    (registry / "schema").mkdir(parents=True)
    (registry / "gaia.json").write_text(json.dumps({"skills": []}), encoding="utf-8")
    (registry / "gaia.gexf").write_text("<gexf/>", encoding="utf-8")
    (registry / "layouts_3d.json").write_text(json.dumps({"nodes": {"a": {}}}), encoding="utf-8")
    (registry / "schema" / "meta.json").write_text("{not json", encoding="utf-8")
    (tmp_path / "generated-output").mkdir()
    (tmp_path / "generated-output" / "tree.md").write_text("# tree\n", encoding="utf-8")
    monkeypatch.setattr(syncDocsGraphAssets, "_regenerate_css_tokens", lambda root: None)
    monkeypatch.setattr(syncDocsGraphAssets, "_bucket_origins", lambda root: {})

    syncDocsGraphAssets.sync_docs_graph_assets(tmp_path)

    err = capsys.readouterr().err
    assert "could not load ultimate gate config" in err
    assert (tmp_path / "docs" / "graph" / "gaia.json").exists()


def test_sync_is_silent_when_gate_config_valid(tmp_path: Path, monkeypatch, capsys):
    registry = tmp_path / "registry"
    (registry / "schema").mkdir(parents=True)
    (registry / "gaia.json").write_text(json.dumps({"skills": []}), encoding="utf-8")
    (registry / "gaia.gexf").write_text("<gexf/>", encoding="utf-8")
    (registry / "layouts_3d.json").write_text(json.dumps({"nodes": {"a": {}}}), encoding="utf-8")
    (registry / "schema" / "meta.json").write_text(json.dumps({"evidence": {"ultimateGate": {}}}), encoding="utf-8")
    (tmp_path / "generated-output").mkdir()
    (tmp_path / "generated-output" / "tree.md").write_text("# tree\n", encoding="utf-8")
    monkeypatch.setattr(syncDocsGraphAssets, "_regenerate_css_tokens", lambda root: None)
    monkeypatch.setattr(syncDocsGraphAssets, "_bucket_origins", lambda root: {})

    syncDocsGraphAssets.sync_docs_graph_assets(tmp_path)

    assert "could not load ultimate gate config" not in capsys.readouterr().err
