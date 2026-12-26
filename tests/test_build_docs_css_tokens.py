"""``build_docs.py --check`` must report a stale ``docs/css/tokens.css``.

``syncDocsGraphAssets.py`` rewrites that file in place, also under ``--check``. The
token step used to run after it, compared the fresh copy with itself and always passed.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "build_docs.py"
REALSTEPS = ("build_css_tokens", "build_docs_graph_assets", "build_tokens_css")


@pytest.fixture
def tree(tmp_path: Path, monkeypatch):
    """The smallest checkout in which the real graph asset and token steps both run."""
    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    monkeypatch.syspath_prepend(str(REPO_ROOT / "src"))
    spec = importlib.util.spec_from_file_location("build_docs_css_tokens", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    gaia = {"meta": {"typeColors": {"basic": {"hex": "#38bdf8"}}}, "skills": []}
    for name, text in {
        "registry/gaia.json": json.dumps(gaia),
        "registry/gaia.gexf": "<gexf/>",
        "registry/named-skills.json": "{}",
        "generated-output/tree.md": "tree\n",
        "docs/css/tokens.css": module.build_tokens_css(gaia),
    }.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text, encoding="utf-8")
    (tmp_path / "scripts").mkdir()
    for name in ("syncDocsGraphAssets.py", "generateCssTokens.py"):
        shutil.copy(REPO_ROOT / "scripts" / name, tmp_path / "scripts" / name)

    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.setattr(module, "SCRIPTS", tmp_path / "scripts")
    for name in dir(module):
        if name.startswith("build_") and name not in REALSTEPS and callable(getattr(module, name)):
            monkeypatch.setattr(module, name, lambda check=False: False)
    return module, tmp_path / "docs" / "css" / "tokens.css"


def test_check_reports_a_stale_tokens_css(tree, capsys) -> None:
    buildDocs, tokens = tree
    assert buildDocs.main(["--check"]) == 0, capsys.readouterr()

    tokens.write_text(tokens.read_text(encoding="utf-8").replace("#38bdf8", "#000000"), encoding="utf-8")

    assert buildDocs.main(["--check"]) == 1
    output = capsys.readouterr()
    assert "diff docs/css/tokens.css" in output.out
    assert "Drifting steps: css-tokens\n" in output.err
