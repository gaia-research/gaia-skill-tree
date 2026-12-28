"""One observation for the verifications of one pass (#2770).

Verifying an item takes three full scans: the checkout, the tree the patch was
built on, and that tree with the patch. For a queue of N items the first two see
the same thing N times. This object lets the items of one pass share them. The
scan of the patched tree is never shared.

A scan is shared only when a new one would read the same things:

- the same clean commit, with the same ignored files and driver inputs,
- the same sensors with the same configuration, and the same policy (a tracked file),
- the same censuses, none of which has expired since,
- the same Git refs, on the same UTC day, within the shortest census lifetime,
- and no gap: a scan with unknown or partial coverage is never shared.

Anything else means a new scan. A shared baseline can clear a patch, never convict
it: when it and the patched tree differ in any way, the item is judged again on
new trees and new scans of its own, exactly as without sharing.
"""

from __future__ import annotations

import hashlib
import logging
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from gaia_cli.steward.controller import ScanResult, StewardController
from gaia_cli.steward.ledger import LOCAL_TRACKING_PREFIX
from gaia_cli.steward.policy import StewardPolicy

LOGGER = logging.getLogger(__name__)

MAXBASES = 4


def treeInputs(directory: Path) -> str:
    """Identity of the driver inputs in a scratch tree: names and bytes, not times."""

    digest = hashlib.sha256()
    if directory.is_dir():
        for current, directories, files in os.walk(directory):
            directories.sort()
            for name in sorted(files):
                path = Path(current) / name
                content = hashlib.sha256(path.read_bytes()).hexdigest()
                digest.update(f"{path.relative_to(directory).as_posix()}\0{content}\n".encode("utf-8"))
    return digest.hexdigest()


def refsOf(root: Path) -> str | None:
    """Identity of every Git ref a sensor could read, or None when it cannot be told.

    The local copies of the ledger and evidence refs are left out: they move with every ledger write of the pass itself.
    """

    result = subprocess.run(["git", "-C", str(root), "for-each-ref", "--format=%(refname) %(objectname)"],
                            capture_output=True, text=True, check=False)
    if result.returncode != 0:
        return None
    lines = [line for line in result.stdout.splitlines() if not line.startswith(LOCAL_TRACKING_PREFIX)]
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()


@dataclass
class SharedBase:
    """The unpatched tree at one commit, and the scan of it."""

    tree: Path
    inputs: str
    scan: ScanResult
    refs: str | None


class SharedObservation:
    """What the verifications of one pass may share. Use as a context manager: closing removes the scratch trees."""

    def __init__(self, root: Path, controller: StewardController) -> None:
        self.root = Path(root).resolve()
        self.controller = controller
        self.rootReused = 0
        self.baseReused = 0
        self._scan: ScanResult | None = None
        self._refs: str | None = None
        self._refsBefore: str | None = None
        self._baseRefs: str | None = None
        self._bases: dict[str, SharedBase] = {}
        self._directory: Path | None = None

    def __enter__(self) -> "SharedObservation":
        return self

    def __exit__(self, *_exc: Any) -> None:
        self.close()

    @staticmethod
    def maxAge(policy: StewardPolicy) -> int:
        return min(policy.pr_maintenance.maxCensusAgeSeconds, policy.issue_hygiene.maxCensusAgeSeconds)

    def _reusable(self, scan: ScanResult, tree: Path, policy: StewardPolicy, refs: str | None) -> bool:
        from gaia_cli.steward.routing import _is_scan_fresh

        if refs is None or refs != refsOf(self.root) or scan.receipt.partial_coverage:
            return False
        now = self.controller.clock()
        started = datetime.fromisoformat(scan.receipt.started_at.replace("Z", "+00:00"))
        if started.astimezone(timezone.utc).date() != now.astimezone(timezone.utc).date():
            return False
        return _is_scan_fresh(scan, tree, policy=policy, controller=self.controller, max_age_seconds=self.maxAge(policy))

    # -- the checkout ----------------------------------------------------

    def rootScan(self, policy: StewardPolicy) -> ScanResult | None:
        """The scan an earlier item of this pass took, when a new one would read the same things."""

        # A scan that starts now is bound to the refs from before it, not after it.
        self._refsBefore = refsOf(self.root)
        if self._scan is None or not self._reusable(self._scan, self.root, policy, self._refs):
            return None
        return self._scan

    def keepRoot(self, scan: ScanResult) -> None:
        if scan is self._scan:
            self.rootReused += 1
            return
        self._scan = scan
        self._refs = self._refsBefore

    # -- the unpatched tree ----------------------------------------------

    def place(self) -> Path:
        """Where to put a new unpatched tree, so that it can outlive the item it was made for."""

        if self._directory is None:
            self._directory = Path(tempfile.mkdtemp(prefix="gaia-steward-shared-")).resolve()
        return Path(tempfile.mkdtemp(prefix="base-", dir=self._directory)) / "tree"

    def base(self, commit: str, inputs: str, policy: StewardPolicy) -> SharedBase | None:
        """The unpatched tree at ``commit``, when it holds these very inputs and its scan is still good."""

        held = self._bases.get(commit)
        reusable = held is not None and held.inputs == inputs and self._reusable(held.scan, held.tree, policy, held.refs)
        self._baseRefs = refsOf(self.root)
        if held is None:
            return None
        if reusable:
            self.baseReused += 1
            return held
        self._drop(commit)
        return None

    def keepBase(self, commit: str, tree: Path, inputs: str, scan: ScanResult) -> bool:
        """Keep a new tree and its first scan for the next item. False when the caller still owns the tree."""

        if scan.receipt.coverage_unknown or scan.receipt.partial_coverage:
            return False
        self._drop(commit)
        self._bases[commit] = SharedBase(tree, inputs, scan, self._baseRefs)
        for oldest in list(self._bases)[:-MAXBASES]:
            self._drop(oldest)
        return True

    def distrust(self, commit: str) -> None:
        """The scan of this tree was not enough to clear an item, so that item does not count as having used it."""

        self.baseReused -= 1
        self._drop(commit)

    def _drop(self, commit: str) -> None:
        held = self._bases.pop(commit, None)
        if held is not None:
            self._git("worktree", "remove", "--force", str(held.tree))

    def _git(self, *args: str) -> None:
        try:
            subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, check=False)
        except OSError as exc:
            # A scratch tree that stays behind must not change a verdict, but it is not hidden either.
            LOGGER.warning("shared scratch tree cleanup failed (git %s): %s", args[1], exc)

    def close(self) -> None:
        self._scan = None
        for commit in list(self._bases):
            self._drop(commit)
        if self._directory is not None:
            shutil.rmtree(self._directory, ignore_errors=True)
            self._git("worktree", "prune")
            self._directory = None


__all__ = ["MAXBASES", "SharedBase", "SharedObservation", "refsOf", "treeInputs"]
