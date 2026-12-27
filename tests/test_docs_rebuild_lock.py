"""A locked `gaia dev` verb must not wait for its own docs rebuild (#2807).

The rebuild runs in a child process that writes registry/named/ under the canonical
lock. The parent used to hold that lock while waiting for the child, so both waited
forever. Every process started here has a time limit: a regression fails, never hangs.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

import gaia_cli.canonicalTransaction as tx
from gaia_cli.commands.dev import helpers

pytest.importorskip("fcntl")  # the lock probe below is POSIX only

SRC = Path(__file__).resolve().parents[1] / "src"
LIMIT = 30

# Stands in for scripts/build_docs.py: one canonical write through the shared guard.
BUILD_DOCS = '''\
import sys
from pathlib import Path
from gaia_cli.canonicalTransaction import guardCanonicalPath

target = Path(__file__).resolve().parents[1] / "registry/named/alice/tool.md"
with guardCanonicalPath(target):
    target.write_text("synced\\n", encoding="utf-8")
sys.exit(EXITCODE)
'''

PROBE = '''\
import fcntl, sys
with open(sys.argv[1], "r+") as f:
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit("busy")
'''


@pytest.fixture
def root(tmp_path) -> Path:
    repo = tmp_path / "repo"
    (repo / "registry/named/alice").mkdir(parents=True)
    (repo / "registry/nodes").mkdir()
    (repo / "scripts").mkdir()
    (repo / "registry/named/alice/tool.md").write_text("before\n", encoding="utf-8")
    writeBuild(repo, 0)
    return repo


def writeBuild(repo: Path, exitCode: int) -> None:
    (repo / "scripts/build_docs.py").write_text(BUILD_DOCS.replace("EXITCODE", str(exitCode)), encoding="utf-8")


def record(repo: Path) -> str:
    return (repo / "registry/named/alice/tool.md").read_text(encoding="utf-8")


def lockIsFree(repo: Path) -> bool:
    lockFile = repo / tx.STATE_DIR / ".lock"
    return subprocess.run([sys.executable, "-c", PROBE, str(lockFile)],
                          capture_output=True, timeout=LIMIT).returncode == 0


@pytest.fixture
def limitedRun(monkeypatch):
    """Give the rebuild a time limit, and make it import this checkout."""
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join([str(SRC), os.environ.get("PYTHONPATH", "")]))
    real = subprocess.run
    monkeypatch.setattr(helpers.subprocess, "run", lambda *a, **kw: real(*a, **{"timeout": LIMIT, **kw}))


def test_dev_build_finishes_when_the_rebuild_writes_a_named_record(root):
    env = {**os.environ, "GAIA_OPERATOR_OVERRIDE": "1",
           "PYTHONPATH": os.pathsep.join([str(SRC), os.environ.get("PYTHONPATH", "")])}
    done = subprocess.run([sys.executable, "-m", "gaia_cli", "--registry", str(root), "dev", "build"],
                          env=env, cwd=root, capture_output=True, text=True, timeout=LIMIT)
    assert done.returncode == 0, done.stdout + done.stderr
    assert record(root) == "synced\n"


def test_rebuild_finishes_under_nested_locks_and_the_lock_is_held_again_afterwards(root, limitedRun):
    # calibrate-trust-magnitude takes the re-entrant lock a second time around the rebuild.
    with tx.canonicalTransactionLock(root), tx.canonicalTransactionLock(root):
        helpers._run_docs_build(root)
        assert record(root) == "synced\n"
        assert str(root.resolve()) in tx._heldLocks.roots
        assert not lockIsFree(root)
    assert lockIsFree(root)


def test_a_failed_rebuild_still_takes_the_lock_back(root, limitedRun, capsys):
    writeBuild(root, 3)
    with tx.canonicalTransactionLock(root):
        with pytest.raises(SystemExit) as raised:
            helpers._run_docs_build(root)
        assert raised.value.code == 3
        assert not lockIsFree(root)
    assert lockIsFree(root)
    assert "registry change was written" in capsys.readouterr().err


def test_a_guarded_write_while_released_takes_the_real_lock(root):
    with tx.canonicalTransactionLock(root):
        with tx.canonicalLocksReleased():
            assert lockIsFree(root)
            with tx.guardCanonicalPath(root / "registry/named/alice/tool.md"):
                assert not lockIsFree(root)
            assert lockIsFree(root)
        assert not lockIsFree(root)


def test_releasing_is_a_no_op_when_nothing_is_held(root):
    with tx.canonicalLocksReleased():
        with tx.canonicalTransactionLock(root):
            pass
    assert not getattr(tx._heldLocks, "roots", set())
