"""A driver input refreshed while a scan runs is not "from the future".

``observed_at`` is fixed when a scan starts and is what staleness is measured from. Whether a stamp
lies in the future is judged against the clock when the input is read.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from gaia_cli.steward.clock import parseInstant, setClock
from gaia_cli.steward.issuehygiene import census as issueCensus
from gaia_cli.steward.primitives.files import SensorNotEvaluated
from gaia_cli.steward.primitives.inputs import require_fresh
from gaia_cli.steward.prmaintenance import census as pullCensus

SCANSTART = "2026-11-04T18:00:00Z"
READTIME = "2026-11-04T18:30:00Z"


@pytest.fixture(autouse=True)
def readClock() -> Iterator[None]:
    previous = setClock(lambda: parseInstant(READTIME))
    try:
        yield
    finally:
        setClock(previous)


def pulls(fetchedAt: str) -> dict:
    listing = {"complete": True, "pagesFetched": 1, "expectedPages": 1, "itemCount": 0}
    return {
        "schemaVersion": pullCensus.SCHEMA_VERSION, "repo": "owner/name", "fetchedAt": fetchedAt, "pulls": [],
        "completeness": {"pulls": listing, "details": {"complete": True, "expected": 0, "fetched": 0}},
        "baseTips": {"main": "a" * 40}, "protection": {"complete": True, "requiredChecks": []},
    }


def issues(fetchedAt: str) -> dict:
    listing = {"complete": True, "pagesFetched": 1, "expectedPages": 1, "itemCount": 0}
    return {
        "schemaVersion": issueCensus.SCHEMA_VERSION, "repo": "owner/name", "fetchedAt": fetchedAt,
        "completeness": {section: dict(listing) for section in issueCensus.SECTIONS},
        "issues": [], "recentlyClosed": [],
    }


CENSUSES = [
    pytest.param(pullCensus.validateCensus, pulls, id="pull-requests"),
    pytest.param(issueCensus.validateCensus, issues, id="issues"),
]


@pytest.mark.parametrize("validate,document", CENSUSES)
@pytest.mark.parametrize("fetchedAt", ["2026-11-04T18:20:00Z", READTIME])
def test_census_refreshed_after_the_scan_started_is_accepted(validate, document, fetchedAt: str) -> None:
    status = validate(document(fetchedAt), parseInstant(SCANSTART), 3600)
    assert status.status == issueCensus.COMPLETE, status.reasons


@pytest.mark.parametrize("validate,document", CENSUSES)
def test_census_ahead_of_the_read_clock_is_still_refused(validate, document) -> None:
    status = validate(document("2026-11-04T18:30:01Z"), parseInstant(SCANSTART), 3600)
    assert status.status == issueCensus.INCOMPLETE
    assert "fetchedAt-in-future" in status.reasons


@pytest.mark.parametrize("validate,document", CENSUSES)
def test_census_age_limit_is_still_measured_from_the_scan(validate, document) -> None:
    status = validate(document("2026-11-04T16:59:59Z"), parseInstant(SCANSTART), 3600)
    assert status.status == issueCensus.STALE, status.reasons


def freshness(collectedAt: str) -> dict:
    return require_fresh({"collectedAt": collectedAt}, Path("ci-runs.json"), SCANSTART, label="ci-runs")


@pytest.mark.parametrize("collectedAt", ["2026-11-04T18:20:00Z", "2026-11-04T18:35:00Z"])
def test_driver_input_refreshed_mid_scan_is_fresh_within_the_skew_tolerance(collectedAt: str) -> None:
    assert freshness(collectedAt)["collectedAt"] == collectedAt


@pytest.mark.parametrize("collectedAt,why", [("2026-11-04T18:35:01Z", "future"), ("2026-10-28T17:59:59Z", "older")])
def test_driver_input_ahead_of_the_clock_or_too_old_is_still_refused(collectedAt: str, why: str) -> None:
    with pytest.raises(SensorNotEvaluated, match=why):
        freshness(collectedAt)
