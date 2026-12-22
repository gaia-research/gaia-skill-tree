"""``build_docs.py --check`` without the named index must not rewrite tracked files.

``registry/named-skills.json`` is gitignored, so a fresh clone or worktree lacks
it, yet several check-mode steps regenerate their artifacts in place.
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "build_docs.py"

# Stands in for the real steps that write in place even under --check.
STUB = """
from pathlib import Path
(Path(__file__).resolve().parents[1] / "docs" / "graph" / "gaia.json").write_text("rewritten")
"""


def _load():
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    sys.path.insert(0, str(REPO_ROOT / "src"))
    spec = importlib.util.spec_from_file_location("build_docs_check_no_index", SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True).stdout


def test_check_without_the_index_stops_and_changes_nothing(tmp_path, monkeypatch, capsys) -> None:
    bd = _load()
    (tmp_path / "scripts").mkdir()
    for name in ("assemble_gaia.py", "exportGexf.py", "syncDocsGraphAssets.py"):
        (tmp_path / "scripts" / name).write_text(STUB, encoding="utf-8")
    (tmp_path / "docs" / "graph").mkdir(parents=True)
    (tmp_path / "docs" / "graph" / "gaia.json").write_text("committed", encoding="utf-8")
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", "-A")
    monkeypatch.setattr(bd, "ROOT", tmp_path)
    monkeypatch.setattr(bd, "SCRIPTS", tmp_path / "scripts")

    assert bd.main(["--check"]) == 1

    assert _git(tmp_path, "diff", "--name-only") == ""
    assert "`python scripts/assemble_gaia.py && python scripts/generateNamedIndex.py --no-frontmatter-sync`" in capsys.readouterr().err
