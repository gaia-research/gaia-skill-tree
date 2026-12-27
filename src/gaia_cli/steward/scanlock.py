"""One checkout's scan lock: who holds it, and when a dead holder may be replaced (#2770).

The lock is a directory, because ``mkdir`` is atomic everywhere. The holder writes
``owner.json`` into it: process id, host, machine id, boot id, process-id namespace,
process start identity, time, and a random token.

A killed process leaves the directory behind. The next scan takes it over ONLY when
the record proves that the holder is gone:

- same host and same boot, same process-id namespace, and that process id no longer
  exists, is a zombie, or now belongs to a process with a different start identity;
- or same host with the same machine id, but the machine has booted since.

(Machines cloned from one image that also share one network checkout can break the
second rule. Give each its own checkout, as every other part of this local state needs.)

Everything else refuses and names the recovery: a live holder, another host, another
container on the same kernel, a lock without an owner record (older versions, or a
process killed in the instant between creating the directory and writing the record),
an unreadable record, or a platform where these facts cannot be read.

Two processes that find the same dead holder are serialized by an advisory file lock
on the state directory, which the kernel drops if its holder dies. Inside it the
record is read again, so only the first takes over and the second meets a live owner.
"""

from __future__ import annotations

import json
import os
import re
import secrets
import shlex
import shutil
import socket
import stat
import subprocess
import sys
import time
from contextlib import contextmanager
from dataclasses import asdict, dataclass, fields
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from gaia_cli.steward.receipts import StateError, ensure_local_state_path

try:
    import fcntl
except ImportError:  # pragma: no cover - Windows: a dead holder cannot be proven, so nothing is reclaimed
    fcntl = None  # type: ignore[assignment]

LOCKSCHEMA = "steward-scan-lock-v1"
LOCKNAME = ".scan.lock"
OWNERFILE = "owner.json"
# A reclaimed or released lock is renamed to this prefix before it is deleted, so a kill never leaves a half lock.
RETIREDPREFIX = f"{LOCKNAME}.retired-"
MAXOWNERBYTES = 4096
GUARDATTEMPTS = 100
GUARDWAITSECONDS = 0.05
MESSAGEPREFIX = "Steward scan lock exists at "
_TOKEN = re.compile(r"[0-9a-f]{32}")
_MACHINEID = re.compile(r"[0-9a-f]{32}")


class ScanLockHeld(StateError):
    """The scan lock is held, or its holder cannot be proven dead. Nothing was scanned or changed."""


@dataclass(frozen=True)
class Owner:
    """The facts that identify one holder. ``None`` means the platform could not say, which never proves anything."""

    pid: int
    host: str
    machine: str | None
    boot: str | None
    pidNamespace: str | None
    start: str | None
    token: str
    acquiredAt: str


@dataclass(frozen=True)
class LockState:
    """What the lock directory says right now. ``reclaimable`` is true only for a proven dead holder."""

    present: bool
    owner: Owner | None = None
    reclaimable: bool = False
    reason: str = ""


def _readLine(path: str) -> str | None:
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read(512).strip() or None
    except OSError:
        return None


def _run(*command: str) -> str | None:
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=10, env={**os.environ, "LC_ALL": "C"})
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() or None if done.returncode == 0 else None


def machineId() -> str | None:
    """The id systemd gave this installation. The placeholder of an image that never booted names no machine."""

    text = _readLine("/etc/machine-id")
    return text if text is not None and _MACHINEID.fullmatch(text) and set(text) != {"0"} else None


def bootId() -> str | None:
    if sys.platform == "darwin":
        return _run("sysctl", "-n", "kern.bootsessionuuid")
    return _readLine("/proc/sys/kernel/random/boot_id")


def pidNamespace() -> str | None:
    """The process-id namespace on Linux. Other systems have a single one per boot."""

    if not sys.platform.startswith("linux"):
        return "host"
    try:
        return os.readlink("/proc/self/ns/pid")
    except OSError:
        return None


def _statFields(path: str) -> list[str] | None:
    """The fields of a Linux ``stat`` file after the command name, which may itself hold spaces and brackets."""

    text = _readLine(path)
    return text.rpartition(")")[2].split() if text and ")" in text else None


def startIdentity(pid: int) -> str | None:
    """When the process with this id started. Two processes that reuse one id have different values."""

    if sys.platform.startswith("linux"):
        found = _statFields(f"/proc/{pid}/stat")
        return found[19] if found and len(found) > 19 else None
    if os.name == "posix":
        return _run("ps", "-o", "lstart=", "-p", str(pid))
    return None


def processGone(pid: int) -> bool:
    """True only when no process with this id can still run. An error of any other kind is not a proof."""

    if os.name != "posix":
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    except (OSError, OverflowError):
        return False
    if not sys.platform.startswith("linux"):
        return False
    try:
        threads = os.listdir(f"/proc/{pid}/task")
    except OSError:
        return False
    # A killed process stays listed until its parent reaps it. It is over when every thread is a zombie.
    states = [_statFields(f"/proc/{pid}/task/{thread}/stat") for thread in threads]
    return bool(states) and all(found is not None and found[:1] in (["Z"], ["X"]) for found in states)


def currentOwner() -> Owner:
    pid = os.getpid()
    return Owner(
        pid=pid, host=socket.gethostname(), machine=machineId(), boot=bootId(), pidNamespace=pidNamespace(),
        start=startIdentity(pid), token=secrets.token_hex(16),
        acquiredAt=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    )


def _parseOwner(raw: bytes) -> Owner | None:
    try:
        body = json.loads(raw.decode("utf-8"))
    except ValueError:
        return None
    if not isinstance(body, dict) or body.get("schemaVersion") != LOCKSCHEMA:
        return None
    values = {item.name: body.get(item.name) for item in fields(Owner)}
    pid = values["pid"]
    if not isinstance(pid, int) or isinstance(pid, bool) or pid < 1:
        return None
    if any(values[name] is not None and not isinstance(values[name], str)
           for name in ("machine", "boot", "pidNamespace", "start")):
        return None
    if any(not isinstance(values[name], str) or not values[name] for name in ("host", "token", "acquiredAt")):
        return None
    return Owner(**values) if _TOKEN.fullmatch(values["token"]) else None


def _readOwner(lock: Path) -> tuple[Owner | None, str]:
    """The owner record, or None with the reason it cannot be used."""

    path = lock / OWNERFILE
    try:
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    except FileNotFoundError:
        return None, "it does not record who holds it"
    except OSError:
        return None, "its owner record cannot be read"
    with os.fdopen(descriptor, "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            return None, "its owner record cannot be read"
        raw = handle.read(MAXOWNERBYTES + 1)
    owner = _parseOwner(raw) if len(raw) <= MAXOWNERBYTES else None
    return owner, "" if owner is not None else "its owner record cannot be read"


def _holderIsDead(owner: Owner) -> tuple[bool, str]:
    """Whether the recorded holder is provably gone, and the reason in words when it is not."""

    held = f"process {owner.pid} took it at {_plain(owner.acquiredAt)}"
    here = socket.gethostname()
    if owner.host != here:
        return False, f"{held} on host {_plain(owner.host)}, which this host cannot check"
    boot = bootId()
    if owner.boot is None or boot is None:
        return False, f"{held} and this system cannot prove whether that process is gone"
    if owner.boot != boot:
        if owner.machine is not None and owner.machine == machineId():
            return True, "the machine has booted since"
        return False, f"{held} under another boot, and nothing proves that it was this machine"
    if owner.pidNamespace is None or owner.pidNamespace != pidNamespace():
        return False, f"{held} in another container or process namespace, which this process cannot check"
    if processGone(owner.pid):
        return True, "that process is gone"
    start = startIdentity(owner.pid)
    if owner.start is not None and start is not None and start != owner.start:
        return True, "that process id now belongs to another process"
    return False, f"{held} and it is still running"


def _plain(value: str) -> str:
    """Owner text in a message: short and printable, because the file is only as good as whoever wrote it."""

    return re.sub(r"[^A-Za-z0-9:._-]", "?", value)[:64]


def lockState(lock: Path) -> LockState:
    """Read the lock without changing anything."""

    try:
        mode = lock.lstat().st_mode
    except FileNotFoundError:
        return LockState(present=False)
    except OSError:
        return LockState(present=True, reason="it cannot be read")
    if not stat.S_ISDIR(mode):
        return LockState(present=True, reason="it is not a directory")
    owner, problem = _readOwner(lock)
    if owner is None:
        return LockState(present=True, reason=problem)
    dead, reason = _holderIsDead(owner)
    return LockState(present=True, owner=owner, reclaimable=dead and fcntl is not None, reason=reason)


def refusal(lock: Path, state: LockState) -> str:
    return (
        f"{MESSAGEPREFIX}{lock}: {state.reason or 'another scan just took it'}. Either another scan is active or a "
        "prior process crashed. Refusing to continue; let a running scan finish, or remove the lock only after "
        f"confirming no scan is running: `rm -r {shlex.quote(str(lock))}`. Then run the same command again."
    )


def _retire(lock: Path, token: str) -> bool:
    """Take the lock directory away in one step if it still belongs to ``token``; False when it does not."""

    owner, _problem = _readOwner(lock)
    # Not `!=`: a line ending in the bare name and a colon reads as a credential assignment to the secret scan.
    if owner is None or not (owner.token == token):
        return False
    retired = lock.with_name(f"{RETIREDPREFIX}{token}")
    try:
        os.rename(lock, retired)
    except OSError:
        return False
    shutil.rmtree(retired, ignore_errors=True)
    return True


@contextmanager
def _reclaimGuard(stateRoot: Path) -> Iterator[None]:
    """Only one process at a time may take over a dead lock. The kernel releases this guard if its holder dies.

    Raises ``OSError`` when the filesystem has no such lock, or when it stays busy.
    """

    assert fcntl is not None
    descriptor = os.open(stateRoot, os.O_RDONLY)
    try:
        for attempt in range(GUARDATTEMPTS):
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if attempt + 1 == GUARDATTEMPTS:
                    raise
                time.sleep(GUARDWAITSECONDS)
        yield
    finally:
        os.close(descriptor)


def _takeOver(lock: Path, stateRoot: Path) -> LockState | None:
    """Replace a lock whose holder is proven dead. None means the new lock is ours; otherwise why it is not."""

    try:
        with _reclaimGuard(stateRoot):
            # Read again: another process may have taken it over while this one waited.
            state = lockState(lock)
            if state.present and not (state.reclaimable and state.owner is not None and _retire(lock, state.owner.token)):
                return state
            for leftover in stateRoot.glob(f"{RETIREDPREFIX}*"):
                shutil.rmtree(leftover, ignore_errors=True)
            try:
                lock.mkdir()
            except FileExistsError:
                return lockState(lock)
            return None
    except OSError as exc:
        reason = f"its holder is gone, but this checkout cannot be locked to take it over ({type(exc).__name__})"
        return LockState(present=True, reason=reason)


def _writeOwner(lock: Path, owner: Owner) -> None:
    descriptor = os.open(lock / OWNERFILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(json.dumps({"schemaVersion": LOCKSCHEMA, **asdict(owner)}, sort_keys=True).encode("utf-8") + b"\n")


def _acquire(lock: Path, stateRoot: Path) -> None:
    for _attempt in range(2):
        try:
            lock.mkdir()
            return
        except FileExistsError:
            state: LockState | None = lockState(lock)
        if state is not None and state.present:
            break
        # It was released between the two calls. Try once more; whoever wins that is a live holder.
    if state is not None and state.reclaimable:
        state = _takeOver(lock, stateRoot)
        if state is None:
            return
    raise ScanLockHeld(refusal(lock, state))


@contextmanager
def exclusive_scan_lock(lock_directory: Path, *, repo_root: Path, state_root: Path) -> Iterator[None]:
    """Serialize one checkout's debt transaction.

    Normal exceptions and ``BaseException`` paths release the lock in ``finally``.
    A killed process leaves it behind; see the module text for when it is reclaimed.
    The release removes only this holder's lock, never one that replaced it.
    """

    ensure_local_state_path(repo_root, state_root, lock_directory)
    state_root.mkdir(parents=True, exist_ok=True)
    ensure_local_state_path(repo_root, state_root, lock_directory)
    owner = currentOwner()
    _acquire(lock_directory, state_root)
    try:
        _writeOwner(lock_directory, owner)
    except BaseException as exc:
        shutil.rmtree(lock_directory, ignore_errors=True)
        if isinstance(exc, OSError):
            raise StateError(f"cannot record the owner of the scan lock at {lock_directory}: {exc}") from exc
        raise
    try:
        yield
    finally:
        _retire(lock_directory, owner.token)
