"""The scan lock names its holder, and only a provably dead holder is replaced (#2770)."""

from __future__ import annotations

import json
import multiprocessing
import os
import shutil
import signal
import subprocess
import sys
import textwrap
import time
from dataclasses import asdict, replace
from pathlib import Path

import pytest

from gaia_cli.steward import scanlock
from gaia_cli.steward.controller import local_inputs_fingerprint
from gaia_cli.steward.receipts import StateError
from gaia_cli.steward.scanlock import LOCKNAME, OWNERFILE, ScanLockHeld, currentOwner, exclusive_scan_lock, lockState

SRC = Path(__file__).resolve().parents[2] / "src"
linuxOnly = pytest.mark.skipif(not sys.platform.startswith("linux"), reason="reads /proc")


@pytest.fixture
def state(tmp_path: Path) -> Path:
    path = tmp_path / ".gaia/steward"
    path.mkdir(parents=True)
    return path


def _hold(state: Path):
    return exclusive_scan_lock(state / LOCKNAME, repo_root=state.parents[1], state_root=state)


def _plant(state: Path, owner: scanlock.Owner | None = None, raw: bytes | None = None) -> Path:
    lock = state / LOCKNAME
    lock.mkdir()
    if owner is not None:
        raw = json.dumps({"schemaVersion": scanlock.LOCKSCHEMA, **asdict(owner)}).encode()
    if raw is not None:
        (lock / OWNERFILE).write_bytes(raw)
    return lock


def _deadPid() -> int:
    done = subprocess.Popen([sys.executable, "-c", "pass"])
    done.wait()
    return done.pid


def _refuses(state: Path, *fragments: str) -> str:
    """The lock is refused, untouched, and the message gives the exact recovery."""

    lock = state / LOCKNAME
    before = {item.name: item.read_bytes() for item in lock.iterdir()}
    with pytest.raises(ScanLockHeld) as caught:
        with _hold(state):
            pytest.fail("the lock must not be taken")
    text = str(caught.value)
    assert isinstance(caught.value, StateError)
    assert f"rm -r {lock}" in text and "only after confirming no scan is running" in text
    for fragment in fragments:
        assert fragment in text
    assert {item.name: item.read_bytes() for item in lock.iterdir()} == before
    return text


def test_the_lock_records_its_owner_and_is_gone_afterwards(state: Path) -> None:
    with _hold(state):
        body = json.loads((state / LOCKNAME / OWNERFILE).read_text(encoding="utf-8"))
        assert body["pid"] == os.getpid() and body["host"] and body["acquiredAt"].endswith("Z")
        if sys.platform.startswith("linux"):
            assert body["boot"] and body["start"] and body["pidNamespace"]
    assert list(state.iterdir()) == []
    with pytest.raises(KeyboardInterrupt):
        with _hold(state):
            raise KeyboardInterrupt
    assert list(state.iterdir()) == []


@linuxOnly
def test_a_killed_scan_is_recovered_by_the_next_one(state: Path) -> None:
    script = textwrap.dedent(
        """
        import sys, time
        from pathlib import Path
        from gaia_cli.steward.scanlock import LOCKNAME, exclusive_scan_lock
        state = Path(sys.argv[1])
        with exclusive_scan_lock(state / LOCKNAME, repo_root=state.parents[1], state_root=state):
            print("held", flush=True)
            time.sleep(60)
        """
    )
    holder = subprocess.Popen(
        [sys.executable, "-c", script, str(state)], stdout=subprocess.PIPE, text=True,
        env={**os.environ, "PYTHONPATH": str(SRC)},
    )
    try:
        assert holder.stdout.readline() == "held\n"
        _refuses(state, f"process {holder.pid}", "still running")
        holder.send_signal(signal.SIGKILL)
        # Not reaped yet: the process is a zombie that still has its id, and it can no longer run.
        deadline = time.monotonic() + 10
        while not lockState(state / LOCKNAME).reclaimable and time.monotonic() < deadline:
            time.sleep(0.01)
        assert holder.returncode is None
        with _hold(state):
            assert lockState(state / LOCKNAME).owner.pid == os.getpid()
    finally:
        holder.kill()
        holder.wait()
        holder.stdout.close()
    assert list(state.iterdir()) == []


@linuxOnly
@pytest.mark.parametrize("case", ["gone", "reused", "rebooted"])
def test_each_proof_of_death_reclaims(state: Path, case: str) -> None:
    mine = currentOwner()
    owner = {
        "gone": replace(mine, pid=_deadPid()),
        # The id is in use, by this very test: only the start identity says it is another process.
        "reused": replace(mine, start="1"),
        "rebooted": replace(mine, boot="another-boot", machine="machine-1"),
    }[case]
    _plant(state, owner)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(scanlock, "machineId", lambda: "machine-1")
        with _hold(state):
            assert lockState(state / LOCKNAME).owner.token != owner.token
    assert list(state.iterdir()) == []


@linuxOnly
@pytest.mark.parametrize("case,fragment", [
    ("alive", "still running"),
    ("startUnknown", "still running"),
    ("otherHost", "which this host cannot check"),
    ("otherNamespace", "in another container"),
    ("namespaceUnknown", "in another container"),
    ("bootUnknown", "cannot prove"),
    ("otherBootOtherMachine", "nothing proves that it was this machine"),
    ("otherBootUnknownMachine", "nothing proves that it was this machine"),
])
def test_an_unprovable_holder_is_never_replaced(
    state: Path, monkeypatch: pytest.MonkeyPatch, case: str, fragment: str,
) -> None:
    mine, gone = currentOwner(), _deadPid()
    monkeypatch.setattr(scanlock, "machineId", lambda: "machine-1")
    owner = {
        "alive": mine,
        "startUnknown": replace(mine, start=None),
        "otherHost": replace(mine, pid=gone, host="elsewhere"),
        "otherNamespace": replace(mine, pid=gone, pidNamespace="pid:[1]"),
        "namespaceUnknown": replace(mine, pid=gone, pidNamespace=None),
        "bootUnknown": replace(mine, pid=gone, boot=None),
        "otherBootOtherMachine": replace(mine, pid=gone, boot="another-boot", machine="machine-2"),
        "otherBootUnknownMachine": replace(mine, pid=gone, boot="another-boot", machine=None),
    }[case]
    _plant(state, owner)
    _refuses(state, fragment)


@pytest.mark.parametrize("text,known", [
    ("86bc6de5ee66085fd19c8d780ef28d86\n", True), ("uninitialized\n", False), ("", False), ("0" * 32 + "\n", False),
    ("86BC6DE5EE66085FD19C8D780EF28D86\n", False), ("86bc6de5\n", False), ("86bc6de5ee66085fd19c8d780ef28d86 x\n", False),
])
def test_only_a_real_machine_id_identifies_a_machine(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, text: str, known: bool,
) -> None:
    """An image that never booted holds a placeholder, which every copy of it shares."""

    path = tmp_path / "machine-id"
    path.write_text(text, encoding="utf-8")
    read = scanlock._readLine
    monkeypatch.setattr(scanlock, "_readLine", lambda _path: read(str(path)))
    assert scanlock.machineId() == (text.strip() if known else None)


@linuxOnly
def test_two_unbooted_copies_of_one_image_are_not_the_same_machine(state: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    read = scanlock._readLine
    monkeypatch.setattr(scanlock, "_readLine", lambda path: "uninitialized" if path == "/etc/machine-id" else read(path))
    # Written by a holder that took the placeholder for an id, as an earlier version did.
    _plant(state, replace(currentOwner(), pid=_deadPid(), boot="another-boot", machine="uninitialized"))
    _refuses(state, "nothing proves that it was this machine")


def test_a_legacy_or_unreadable_lock_still_refuses(state: Path) -> None:
    lock = _plant(state)
    _refuses(state, "does not record who holds it")
    good = {"schemaVersion": scanlock.LOCKSCHEMA, **asdict(replace(currentOwner(), pid=_deadPid()))}
    for raw in (
        b"", b"{", b"[]", b"\xff\xfe", b"{}", b"x" * (scanlock.MAXOWNERBYTES + 1),
        json.dumps({**good, "pid": True}).encode(), json.dumps({**good, "pid": 0}).encode(),
        json.dumps({**good, "pid": str(good["pid"])}).encode(), json.dumps({**good, "token": "../x"}).encode(),
        json.dumps({**good, "boot": 7}).encode(), json.dumps({**good, "schemaVersion": "other"}).encode(),
    ):
        (lock / OWNERFILE).write_bytes(raw)
        _refuses(state, "owner record cannot be read")
    (lock / OWNERFILE).unlink()
    target = state / "elsewhere.json"
    target.write_text(json.dumps(good), encoding="utf-8")
    (lock / OWNERFILE).symlink_to(target)
    _refuses(state, "owner record cannot be read")


def test_a_message_never_repeats_raw_owner_text(state: Path) -> None:
    _plant(state, replace(currentOwner(), host="evil\n::error::host " + "x" * 200))
    text = _refuses(state)
    assert "\n" not in text and "::error::host" in text.replace("?", "") and "x" * 100 not in text


def test_a_platform_without_advisory_locks_never_reclaims(state: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _plant(state, replace(currentOwner(), pid=_deadPid()))
    monkeypatch.setattr(scanlock, "fcntl", None)
    _refuses(state)


def test_release_never_removes_a_lock_that_replaced_ours(state: Path) -> None:
    """An operator removed the lock by hand and another scan took it: our exit must leave that one alone."""

    other = currentOwner()
    with _hold(state):
        shutil.rmtree(state / LOCKNAME)
        _plant(state, other)
    assert lockState(state / LOCKNAME).owner.token == other.token


def test_a_second_reader_meets_the_new_owner_not_the_dead_one(state: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Both saw the dead holder. The one that waited reads again inside the guard and must not take a live lock."""

    dead = replace(currentOwner(), pid=_deadPid())
    lock = _plant(state, dead)
    stale = lockState(lock)
    if not stale.reclaimable:
        pytest.skip("this platform cannot prove that a process is gone")
    with _hold(state):  # the winner
        real, answers = scanlock.lockState, [stale]
        monkeypatch.setattr(scanlock, "lockState", lambda path: answers.pop() if answers else real(path))
        with pytest.raises(ScanLockHeld, match="still running"):
            with _hold(state):
                pytest.fail("two holders")
        assert lockState(lock).owner.pid == os.getpid()


def _race(root: str, start, results) -> None:
    state = Path(root)
    start.wait()
    try:
        with exclusive_scan_lock(state / LOCKNAME, repo_root=state.parents[1], state_root=state):
            marker = state / "receipts-holder"
            descriptor = os.open(marker, os.O_CREAT | os.O_EXCL)  # fails when two processes hold the lock at once
            time.sleep(0.05)
            os.close(descriptor)
            marker.unlink()
            results.put("held")
    except ScanLockHeld:
        results.put("refused")
    except BaseException as exc:  # noqa: BLE001 - reported to the parent
        results.put(f"error {type(exc).__name__}: {exc}")


@linuxOnly
def test_processes_racing_for_one_dead_lock_never_hold_it_together(state: Path) -> None:
    context = multiprocessing.get_context("spawn")
    workers = 6
    for _round in range(3):
        _plant(state, replace(currentOwner(), pid=_deadPid()))
        start, results = context.Barrier(workers), context.Queue()
        racers = [context.Process(target=_race, args=(str(state), start, results)) for _ in range(workers)]
        for racer in racers:
            racer.start()
        outcomes = [results.get(timeout=60) for _ in racers]
        for racer in racers:
            racer.join(timeout=60)
        assert not [item for item in outcomes if item.startswith("error")], outcomes
        assert "held" in outcomes
        assert not (state / LOCKNAME).exists()


def test_a_failed_owner_record_leaves_no_lock(state: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def full(*_args) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(scanlock, "_writeOwner", full)
    with pytest.raises(StateError, match="cannot record the owner"):
        with _hold(state):
            pytest.fail("unreachable")
    assert list(state.iterdir()) == []


def test_lock_files_are_not_a_sensor_input(state: Path) -> None:
    before = local_inputs_fingerprint(state)
    with _hold(state):
        (state / f"{scanlock.RETIREDPREFIX}abc").mkdir()
        assert local_inputs_fingerprint(state) == before
