"""Keep the GitHub censuses fresh for the length of a run (#2770).

A pull-request census is valid for one hour and an issue census for six
(``prMaintenance`` and ``issueHygiene`` in POLICY.yaml). A full run, or one long
verification queue, outlives the first. The sensors never touch the network: they
judge the file they are given and report coverage unknown when it is stale or
incomplete. This module sits on the other side of that line. It runs the two
collectors the driver has always used, and only when the run was started with
``--refresh-census``.

Fail closed. The file is judged by the same loaders the sensors use, never by the
collector's exit code alone, and a collection that did not work changes nothing
about how the file is read: a stale or incomplete census stays exactly that, and
the work that needs it is deferred by the sensors.

A collection starts before the held census expires, so it must not cost the run the
time that census has left. The collector writes beside the held file, and the result
takes its place only when it is worth at least as much right now. A census that was
kept still expires at its own time, and is then collected again however recent the
failed early attempt was.
"""

from __future__ import annotations

import contextlib
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from gaia_cli.steward.issuehygiene.census import closedOnlyIncomplete, loadCensus
from gaia_cli.steward.issuehygiene.sensor import CENSUS_INPUT as ISSUECENSUS
from gaia_cli.steward.policy import StewardPolicy
from gaia_cli.steward.prmaintenance.census import CENSUS_INPUT as PRCENSUS
from gaia_cli.steward.prmaintenance.census import loadPrCensus

COLLECTTIMEOUT = 900
RETRYAFTER = timedelta(seconds=300)
# A census must stay valid for this long, or a quarter of its life if that is shorter, to be worth starting a phase on.
MAXMARGIN = 900
USABLE = "complete"
DEGRADED = "closed-history-incomplete"
# What a census is worth to its sensor. Every other state is worth nothing: the sensor cannot evaluate at all.
WORTH = {USABLE: 2, DEGRADED: 1}
REPOSITORY = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9_.][A-Za-z0-9_.-]*\Z")


class CensusConfigError(ValueError):
    """The refresh cannot be configured (no usable repository name)."""


@dataclass(frozen=True)
class CensusSource:
    name: str
    script: str
    path: Path
    load: Callable[..., Any]
    maxAge: Callable[[StewardPolicy], int]

    def read(self, root: Path, policy: StewardPolicy, now: datetime, *, path: Path | None = None) -> tuple[str, str | None]:
        """(state, fetchedAt) of the census file, or of the one at ``path``, as its sensor would judge it at ``now``."""

        census = self.load(root / (path or self.path), now=now, maxAgeSeconds=self.maxAge(policy))
        document = census.document if isinstance(census.document, Mapping) else {}
        fetchedAt = document.get("fetchedAt")
        state = census.status.status
        if not census.status.complete and self.load is loadCensus and closedOnlyIncomplete(census):
            state = DEGRADED  # the sensor evaluates the open inventory; collecting again every phase would not help it
        return state, fetchedAt if isinstance(fetchedAt, str) else None

    def staysFresh(self, root: Path, policy: StewardPolicy, now: datetime) -> bool:
        """Usable now, and still usable once a phase or a verification has run."""

        margin = min(MAXMARGIN, self.maxAge(policy) // 4)
        return all(self.read(root, policy, at)[0] in (USABLE, DEGRADED)
                   for at in (now, now + timedelta(seconds=margin)))


SOURCES = (
    CensusSource("issues", "scripts/steward_issue_census.py", ISSUECENSUS, loadCensus,
                 lambda policy: policy.issue_hygiene.maxCensusAgeSeconds),
    CensusSource("pull-requests", "scripts/steward_pr_census.py", PRCENSUS, loadPrCensus,
                 lambda policy: policy.pr_maintenance.maxCensusAgeSeconds),
)


def censusStates(root: Path, policy: StewardPolicy, now: datetime) -> dict[str, list[str | None]]:
    """What each census file says at ``now``. Two equal results mean a scan of one would read the other the same way."""

    return {source.name: list(source.read(root, policy, now)) for source in SOURCES}


def _run(argv: Sequence[str], root: Path) -> int | None:
    """The collector's exit code, or None when it could not run or did not finish in time."""

    try:
        return subprocess.run(list(argv), cwd=str(root), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              stdin=subprocess.DEVNULL, timeout=COLLECTTIMEOUT, check=False).returncode
    except (OSError, subprocess.TimeoutExpired):
        return None


class CensusRefresher:
    """Collects a census again when it is missing, unusable or about to expire."""

    sources = SOURCES

    def __init__(self, root: Path, repository: str, *, run: Callable[[Sequence[str], Path], int | None] = _run,
                 python: str = sys.executable) -> None:
        if not isinstance(repository, str) or not REPOSITORY.match(repository):
            raise CensusConfigError("--refresh-census needs a repository as OWNER/NAME")
        self.root = Path(root)
        self.repository = repository
        self.run = run
        self.python = python
        # When the last attempt failed, and whether it was an early one: the held census was still usable when it began.
        self._failed: dict[str, tuple[datetime, bool]] = {}

    def ensure(self, source: CensusSource, policy: StewardPolicy, clock: Callable[[], datetime]) -> dict[str, str] | None:
        """Make one census fresh. None when nothing had to be done, or the last failed attempt is too recent.

        A failed early attempt holds back the next one only while the held census is usable. An attempt that failed
        without one always holds back the next, so a dead collector gets one more try at the expiry and then backs off.
        """

        now = clock()
        if source.staysFresh(self.root, policy, now):
            return None
        before = source.read(self.root, policy, now)
        held = before[0] in WORTH
        failedAt, early = self._failed.get(source.name, (None, False))
        if failedAt is not None and timedelta(0) <= now - failedAt < RETRYAFTER and (held or not early):
            return None
        offered = source.path.with_name(f"{source.path.stem}.collected{source.path.suffix}")
        code, renewed, adopted = None, False, False
        try:
            (self.root / offered).unlink(missing_ok=True)
            code = self._collect(source, offered)
            renewed, adopted = self._adopt(source, offered, policy, clock())
        except OSError:
            pass  # the inputs directory cannot be written: a failed collection, reported as one below
        finally:
            with contextlib.suppress(OSError):
                (self.root / offered).unlink(missing_ok=True)
        now = clock()
        after = source.read(self.root, policy, now)
        if adopted and after[0] in WORTH and source.staysFresh(self.root, policy, now):
            self._failed.pop(source.name, None)
            state = "refreshed"
        else:
            self._failed[source.name] = (now, held)
            state = "incomplete" if renewed else "failed"
        how = "the collector did not run or did not finish" if code is None else f"the collector exited {code}"
        if not adopted and after[0] in WORTH:
            how += "; the census already held was kept until it expires"
        return {"census": source.name, "was": before[0], "now": after[0], "state": state, "detail": how}

    def _collect(self, source: CensusSource, offered: Path) -> int | None:
        script = self.root / source.script
        if not script.is_file():
            return None
        return self.run([self.python, str(script), "--repo", self.repository, "--root", str(self.root),
                         "--out", str(self.root / offered)], self.root)

    def _adopt(self, source: CensusSource, offered: Path, policy: StewardPolicy, now: datetime) -> tuple[bool, bool]:
        """(the collector wrote a census, it is now the one the sensors read)."""

        state, fetchedAt = source.read(self.root, policy, now, path=offered)
        if fetchedAt is None:
            return False, False
        if WORTH.get(state, 0) < WORTH.get(source.read(self.root, policy, now)[0], 0):
            return True, False
        os.replace(self.root / offered, self.root / source.path)
        return True, True


def repositoryFor(root: Path, given: str | None) -> str:
    """The repository to collect from: the one given, else the checkout's origin, else the workflow's own."""

    from gaia_cli.steward.primitives.inputs import origin_repository

    repository = given or origin_repository(root) or os.environ.get("GITHUB_REPOSITORY") or ""
    if not REPOSITORY.match(repository):
        raise CensusConfigError(
            "--refresh-census cannot tell which repository to collect from; name it: --refresh-census OWNER/NAME")
    return repository


__all__ = ["COLLECTTIMEOUT", "RETRYAFTER", "SOURCES", "CensusConfigError", "CensusRefresher", "CensusSource", "censusStates",
           "repositoryFor"]
