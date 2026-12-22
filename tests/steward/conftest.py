"""Pin the Steward clock and attribution for the steward suites that need it (B8 H-2, #2508).

These fixtures used to live in ``tests/steward/issuehygiene/conftest.py`` and ``tests/steward/prmaintenance/conftest.py``.
``tests/steward/`` is not a package while those two subdirectories are, so pytest did not attach the subdirectory
conftest files to items collected after a ``tests/steward/test_*.py`` file on the command line. They live here, where
every steward item collects them, and each fixture returns early unless the test sits under its own subdirectory.

Issue-hygiene fixtures are a census fetched at 2026-10-21T19:00Z and the freshness gate is six hours, so every test
there runs at ``ISSUE_HYGIENE_NOW``. PR-maintenance fixtures are fetched at ``PR_MAINTENANCE_NOW`` and the freshness
gate is one hour. Production has no environment pin: the ``setClock`` seam is the only way to move the clock, and
only tests call it.
"""

from __future__ import annotations

import os
from collections.abc import Iterator

import pytest

from gaia_cli.steward.clock import parseInstant, setClock

ISSUE_HYGIENE_NOW = "2026-10-21T19:30:00Z"
PR_MAINTENANCE_NOW = "2026-11-04T18:30:00Z"


def clockFor(request: pytest.FixtureRequest) -> str | None:
    """The pinned instant for the steward subdirectory this test sits in, or None for any other steward test."""
    parts = request.node.path.parts
    if "issuehygiene" in parts:
        return ISSUE_HYGIENE_NOW
    if "prmaintenance" in parts:
        return PR_MAINTENANCE_NOW
    return None


@pytest.fixture(autouse=True)
def cleanStewardEnv(monkeypatch: pytest.MonkeyPatch) -> None:
    """Drop every ``GAIA_STEWARD_*`` variable the caller's shell exports (#2763). A test that needs one sets it itself."""
    for name in [name for name in os.environ if name.startswith("GAIA_STEWARD_")]:
        monkeypatch.delenv(name)


@pytest.fixture(autouse=True)
def pinnedSteward(request: pytest.FixtureRequest) -> Iterator[str | None]:
    pinned = clockFor(request)
    if pinned is None:
        yield None
        return
    previous = setClock(lambda: parseInstant(pinned))
    try:
        yield pinned
    finally:
        setClock(previous)


@pytest.fixture(autouse=True)
def attributableSteward(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch, cleanStewardEnv: None) -> None:
    """Founder ruling #10: issue-hygiene closures name the Steward owner and the worker. Tests act as this pair unless they unset it."""
    if "issuehygiene" not in request.node.path.parts:
        return
    monkeypatch.setenv("GAIA_STEWARD_OWNER", "steward-owner-test")
    monkeypatch.setenv("GAIA_STEWARD_WORKER", "steward-worker-test")
