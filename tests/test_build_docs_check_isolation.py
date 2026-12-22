"""``build_docs.py --check`` from the command line leaves the tree it judges untouched."""

from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "build_docs.py"

# Stands in for the pipeline: rewrite a tracked file, report what it can see.
WORKER = """
import subprocess, sys
from pathlib import Path
root = Path(__file__).resolve().parents[1]
(root / "tracked.txt").write_text("rewritten")
(root / "added.txt").write_text("new")
head = subprocess.run(["git", "log", "-1", "--format=%s"], cwd=root, capture_output=True, text=True).stdout.strip()
seen = sorted(p.relative_to(root).as_posix() for p in root.rglob("*.txt"))
(root.parents[0] / "report").write_text("")
print(sys.argv[1:], head, seen)
raise SystemExit(7)
"""


@pytest.fixture
def buildDocs():
    spec = importlib.util.spec_from_file_location("build_docs_check_isolation", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _git(root: Path, *args: str) -> str:
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
    return subprocess.run(["git", *identity, *args], cwd=root, check=True, capture_output=True, text=True).stdout


def _tree(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    root = tmp_path / "checkout"
    for name, text in {
        "scripts/build_docs.py": WORKER,
        "tracked.txt": "committed",
        ".gitignore": "ignored.txt\n.venv/\n",
        "ignored.txt": "a generated input",
        ".venv/lib.txt": "environment",
        "nested/.git": "gitdir: /nowhere\n",
        "nested/other.txt": "another checkout",
    }.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
    _git(root, "init", "-q")
    _git(root, "add", "scripts", "tracked.txt", ".gitignore")
    _git(root, "commit", "-q", "-m", "fixture head")
    return root


def test_the_scratch_check_passes_on_the_exit_code_and_writes_nothing_here(
    buildDocs, checkout: Path, monkeypatch, capfd
) -> None:
    monkeypatch.setattr(buildDocs, "ROOT", checkout)
    before = _tree(checkout)

    assert buildDocs._checkInScratchCopy() == 7

    assert _tree(checkout) == before
    output = capfd.readouterr().out
    assert "['--check', '--check-in-place'] fixture head" in output
    # Ignored inputs travel; environments and nested checkouts do not.
    assert "ignored.txt" in output
    assert "lib.txt" not in output and "other.txt" not in output


def test_only_the_command_line_entry_isolates(buildDocs, tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "registry").mkdir()
    (tmp_path / "registry" / "named-skills.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(buildDocs, "ROOT", tmp_path)
    monkeypatch.setattr(buildDocs, "_checkInScratchCopy", lambda: 42)
    for name in dir(buildDocs):
        if name.startswith("build_") and callable(getattr(buildDocs, name)):
            monkeypatch.setattr(buildDocs, name, lambda check=False: False)

    assert buildDocs.main(["--check"], isolate=True) == 42
    assert buildDocs.main(["--check"]) == 0
    assert buildDocs.main(["--check", "--check-in-place"], isolate=True) == 0
    assert "raise SystemExit(main(isolate=True))" in SCRIPT.read_text(encoding="utf-8")
