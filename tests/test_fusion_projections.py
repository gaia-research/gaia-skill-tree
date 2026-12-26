"""The generated registry tables list the registry's fusion skills (#1230, slice 1).

The registry's only live types are ``basic`` and ``fusion``. The generator used
to keep only the retired ``extra`` and ``ultimate`` types, so
``registry/combinations.md`` shipped as a header with no rows and nothing failed.
"""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"


def load_script(name):
    """Load ``scripts/<name>.py`` as its own module, siblings importable while it loads."""
    sys.path.insert(0, str(SCRIPTS))
    try:
        spec = importlib.util.spec_from_file_location(f"{name}_1230", SCRIPTS / f"{name}.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(str(SCRIPTS))


def table_rows(text):
    """Skill rows of every table in ``text`` (header and separator lines dropped)."""
    return [line for line in text.splitlines()
            if line.startswith("| ") and not line.startswith(("| Skill |", "| Name |"))]


GRAPH = {
    "version": "0.0.0",
    "generatedAt": "2026-01-01T00:00:00Z",
    "meta": {"typeLabels": {"basic": "Basic", "fusion": "Fusion"}},
    "skills": [
        {"id": "alpha", "name": "Alpha", "type": "basic", "prerequisites": [], "derivatives": ["combo"]},
        {"id": "beta", "name": "Beta", "type": "basic", "prerequisites": [], "derivatives": ["combo"]},
        {"id": "combo", "name": "Combo", "type": "fusion", "prerequisites": ["alpha", "beta"],
         "derivatives": [], "conditions": "Both on one task."},
    ],
}


@pytest.fixture
def generated(tmp_path, monkeypatch):
    """Run the real generator over a three-skill registry in a scratch folder."""
    module = load_script("generateProjections")
    (tmp_path / "registry").mkdir()
    (tmp_path / "docs").mkdir()
    (tmp_path / "generated-output").mkdir()
    (tmp_path / "registry" / "gaia.json").write_text(json.dumps(GRAPH), encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    # Both write into the checkout rather than the working directory.
    monkeypatch.setattr(module, "generate_layouts", lambda: None)
    monkeypatch.setattr(module, "_run_generate_named_index", lambda: None)
    monkeypatch.setenv("GAIA_GENERATE_SKILL_PAGES", "1")
    module.main()
    return tmp_path


def test_every_fusion_gets_a_combinations_row(generated):
    text = (generated / "registry" / "combinations.md").read_text(encoding="utf-8")
    assert table_rows(text) == ["| ◇ /combo | Fusion | Alpha, Beta | — | Both on one task. |"]


def test_registry_table_shows_the_fusion_glyph(generated):
    text = (generated / "registry" / "registry.md").read_text(encoding="utf-8")
    assert "| ◇ /combo | Fusion | — | `/combo` |" in table_rows(text)


def test_skill_pages_cover_fusions_and_state_their_condition(generated):
    pages = generated / "registry" / "skills"
    fusion = (pages / "fusion" / "combo.md").read_text(encoding="utf-8")
    assert "## Fusion Condition\nBoth on one task.\n" in fusion
    assert "## Fusion Condition" not in (pages / "basic" / "alpha.md").read_text(encoding="utf-8")


def test_tree_drawing_keeps_the_dot_its_legend_defines():
    """The legend on docs/tree.md says "· = fusion"; the drawing must match it."""
    module = load_script("generateProjections")
    legend = load_script("_tree_renderer")._LEGEND
    skill_map = {s["id"]: s for s in GRAPH["skills"]}
    [first, *_] = module._render_subtree("combo", skill_map, {}, "", True, set())
    assert f"{module.TREE_FUSION_GLYPH} = fusion" in legend
    assert first == f"└─ {module.TREE_FUSION_GLYPH} /combo"


def test_committed_combinations_page_is_not_empty():
    """The defect itself: fusions in the registry, no rows on the committed page."""
    fusions = list((REPO / "registry" / "nodes" / "fusion").glob("*.json"))
    assert fusions, "registry/nodes/fusion is empty; this guard no longer checks anything"
    text = (REPO / "registry" / "combinations.md").read_text(encoding="utf-8")
    assert table_rows(text), (
        f"registry has {len(fusions)} fusion skills but registry/combinations.md has no rows; "
        "run `python scripts/generateProjections.py`")
