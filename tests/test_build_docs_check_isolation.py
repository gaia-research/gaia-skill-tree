"""``build_docs.py --check`` from the command line leaves the tree it judges untouched."""

from __future__ import annotations

import importlib.util
import os
import shutil
import signal
import subprocess
import sys
import time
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

    os.mkfifo(checkout / "pipe.txt")  # not copyable, and not an input

    assert buildDocs._checkInScratchCopy() == 7

    assert _tree(checkout) == before
    output = capfd.readouterr().out
    assert "Note: --check changed none of your files." in output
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
    with pytest.raises(SystemExit) as refused:  # alone it would be a write run
        buildDocs.main(["--check-in-place"])
    assert refused.value.code == 2
    assert "raise SystemExit(main(isolate=True))" in SCRIPT.read_text(encoding="utf-8")


def test_a_tree_that_cannot_be_copied_is_exit_2_not_drift(buildDocs, checkout: Path, monkeypatch, capfd) -> None:
    def refuse(source, target, **_kwargs):
        raise shutil.Error([(str(checkout / "tracked.txt"), str(target), "[Errno 13] Permission denied")])

    monkeypatch.setattr(buildDocs, "ROOT", checkout)
    monkeypatch.setattr(shutil, "copytree", refuse)

    assert buildDocs._checkInScratchCopy() == 2

    error = capfd.readouterr().err
    assert "could not copy the tree" in error and "tracked.txt: [Errno 13] Permission denied" in error


SLEEPER = """
import os, subprocess, sys, tempfile, time
tempfile.mkdtemp()
child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
with open(os.environ["PIDS"] + ".part", "w") as handle:
    handle.write(f"{os.getpid()} {child.pid}")
os.replace(os.environ["PIDS"] + ".part", os.environ["PIDS"])
time.sleep(60)
"""

DRIVER = """
import importlib.util, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("driven", sys.argv[1])
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module.ROOT = Path(sys.argv[2])
raise SystemExit(module._checkInScratchCopy())
"""


def _running(pid: int) -> bool:
    try:
        state = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8").rsplit(")", 1)[1].split()[0]
    except OSError:
        return False
    return state != "Z"


@pytest.mark.skipif(not Path("/proc/self/stat").exists(), reason="needs /proc to see the worker")
def test_a_terminated_check_leaves_no_copy_and_no_worker(checkout: Path, tmp_path: Path) -> None:
    (checkout / "scripts" / "build_docs.py").write_text(SLEEPER, encoding="utf-8")
    scratch, pids = tmp_path / "scratch", tmp_path / "pids"
    scratch.mkdir()
    driver = subprocess.Popen(
        [sys.executable, "-c", DRIVER, str(SCRIPT), str(checkout)],
        env={**os.environ, "TMPDIR": str(scratch), "PIDS": str(pids)},
    )
    try:
        for _ in range(600):
            if pids.exists() or driver.poll() is not None:
                break
            time.sleep(0.05)
        started = [int(pid) for pid in pids.read_text(encoding="utf-8").split()]
        assert list(scratch.glob("gaia-docs-check-*"))

        driver.send_signal(signal.SIGTERM)

        assert driver.wait(timeout=30) == 128 + signal.SIGTERM
    finally:
        driver.kill()
    assert list(scratch.iterdir()) == []  # neither the copy nor the worker's own temporary folders
    for _ in range(100):
        if not any(_running(pid) for pid in started):
            break
        time.sleep(0.05)
    assert [pid for pid in started if _running(pid)] == []
