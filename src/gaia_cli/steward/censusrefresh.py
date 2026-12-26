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
"""

from __future__ import annotations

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

    def read(self, root: Path, policy: StewardPolicy, now: datetime) -> tuple[str, str | None]:
        """(state, fetchedAt) of the census file as its sensor would judge it at ``now``."""

        census = self.load(root / self.path, now=now, maxAgeSeconds=self.maxAge(policy))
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
        self._failedAt: dict[str, datetime] = {}

    def ensure(self, source: CensusSource, policy: StewardPolicy, clock: Callable[[], datetime]) -> dict[str, str] | None:
        """Make one census fresh. None when nothing had to be done, or the last failed attempt is too recent."""

        now = clock()
        if source.staysFresh(self.root, policy, now):
            return None
        failedAt = self._failedAt.get(source.name)
        if failedAt is not None and timedelta(0) <= now - failedAt < RETRYAFTER:
            return None
        before = source.read(self.root, policy, now)
        script = self.root / source.script
        code = self.run([self.python, str(script), "--repo", self.repository, "--root", str(self.root),
                         "--out", str(self.root / source.path)], self.root) if script.is_file() else None
        now = clock()
        after = source.read(self.root, policy, now)
        renewed = after[1] is not None and after != before
        if renewed and after[0] in (USABLE, DEGRADED) and source.staysFresh(self.root, policy, now):
            self._failedAt.pop(source.name, None)
            state = "refreshed"
        else:
            self._failedAt[source.name] = now
            state = "incomplete" if renewed else "failed"
        how = "the collector did not run or did not finish" if code is None else f"the collector exited {code}"
        return {"census": source.name, "was": before[0], "now": after[0], "state": state, "detail": how}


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
