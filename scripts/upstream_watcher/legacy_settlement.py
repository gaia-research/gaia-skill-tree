"""The legacy watcher issues that the founder settled on 2026-12-27, and nothing else (#2512).

A legacy single-suite issue holds its whole repository. The founder answered yes to five cards about
36 issues of ``garrytan/gstack`` and ``ruvnet/ruflo``. ``RULINGS`` lists exactly those answers. There
is no general rule here: every other legacy issue, closed or open, holds as before.

An issue stops holding a repository only while all of this is true:

- a ruling below names this issue and this repository;
- if that is not the packet's own repository, the issue is settled for the packet's own one too;
- the issue is closed (an open one holds, whatever was approved);
- its raw body still has the digest recorded in the approved packet.

Three places must agree before anything is settled: the list below, the sealed packet in ``PLAN`` and
the founder's recorded answer in ``ANSWERS``. An edit to one of them can therefore only bring holds
back, never add a settled issue. When a file is missing, malformed or says something else, nothing is
settled at all. To withdraw one ruling, delete its row here. Changing a recorded answer instead
brings all 36 holds back.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import NamedTuple

from scripts.upstream_watcher.approval import PayloadError, canonical_hash

RECORDS = Path(__file__).resolve().parents[2] / "founder/reports/fast-ship-2026-12-27"
PLAN = RECORDS / "UPSTREAM_LEGACY_MIGRATION_PLAN.json"
ANSWERS = RECORDS / "founder-decisions.json"

GSTACK = "223f19c49fbedc855f42889accd1aaa689a3ef8da8f3103d07e1b3f1be1bebc6"
RUFLO = "20a75cbe33d3f0b3f6e14207c8ee301356261e9d8db4b76e6691182bb833ffd8"


class Ruling(NamedTuple):
    card: str                 # the card the founder answered
    packet: str               # digest of the packet the card names
    planned: str              # repository of that packet
    decision: int             # number of the question in that packet
    frees: str                # the one repository these issues stop holding
    issues: tuple[int, ...]


RULINGS = (
    Ruling("gstack-open", GSTACK, "garrytan/gstack", 1, "garrytan/gstack", (2203, 2226)),
    Ruling("gstack-closed", GSTACK, "garrytan/gstack", 2, "garrytan/gstack", (2168, 2169)),
    Ruling("ruflo-open", RUFLO, "ruvnet/ruflo", 1, "ruvnet/ruflo", (1833,)),
    Ruling("ruflo-closed", RUFLO, "ruvnet/ruflo", 2, "ruvnet/ruflo", (
        1034, 1035, 1036, 1037, 1038, 1039, 1040, 1574, 1575, 1576, 1577, 1578, 1602, 1603, 1604, 1605,
        1606, 1614, 1615, 1616, 1617, 1630, 1631, 1632, 1707, 1708, 1709, 1710, 1760, 1775, 1796)),
    Ruling("ruflo-agentdb", RUFLO, "ruvnet/ruflo", 3, "ruvnet/agentdb", (
        1034, 1574, 1602, 1614, 1630, 1707, 1760, 1775, 1796, 1833)),
)


def only(rows: list, what: str) -> dict:
    if len(rows) != 1:
        raise PayloadError(f"{what} was found {len(rows)} times")
    return rows[0]


def provenDigests() -> dict[str, dict[int, str]]:
    """The approved body digest per freed repository and issue. Raises unless every ruling is proven."""
    packets = json.loads(PLAN.read_text(encoding="utf-8"))["packets"]
    answers = json.loads(ANSWERS.read_text(encoding="utf-8"))["decisions"]
    proven: dict[str, dict[int, str]] = {}
    for ruling in sorted(RULINGS, key=lambda row: row.frees != row.planned):  # the packet's own repository first
        answer = only([row for row in answers if row["id"] == ruling.card], f"the answer to card {ruling.card}")
        scope = f"{ruling.planned} decision {ruling.decision}, packet {ruling.packet}"
        if answer["choice"] != "yes" or answer["appliesTo"] != scope:
            raise PayloadError(f"the recorded answer to card {ruling.card} does not approve {scope}")
        packet = only([row for row in packets if canonical_hash(row) == ruling.packet], f"packet {ruling.packet}")
        question = packet["rulingsNeeded"][ruling.decision - 1]
        if (packet["repository"], question["repository"], question["issues"]) != (
                ruling.planned, ruling.frees, list(ruling.issues)):
            raise PayloadError(f"card {ruling.card} names other issues than its packet")
        bodies = {entry["reference"]["issue"]: entry["reference"]["bodySha256"] for entry in packet["issues"]}
        digests = {number: bodies[number] for number in ruling.issues}
        if ruling.frees != ruling.planned:  # the question reads "Once settled for" the packet's own repository
            own = proven.get(ruling.planned, {})
            digests = {number: digest for number, digest in digests.items() if own.get(number) == digest}
        proven.setdefault(ruling.frees, {}).update(digests)
    return proven


def approvedDigests(repo: str) -> dict[int, str]:
    """The body digest at which each settled issue stops holding *repo*. Empty means that everything holds.

    A repository that no ruling names is answered without reading a file.
    """
    if repo not in {ruling.frees for ruling in RULINGS}:
        return {}
    try:
        return provenDigests()[repo]
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, RecursionError) as exc:
        print(f"::warning::the settled legacy issues of {repo} cannot be proven, so they hold it: {exc!r}",
              file=sys.stderr)
        return {}


def isSettled(issue: dict, hold: dict, approved: dict[int, str]) -> bool:
    """True when *issue* is closed and *hold*, the reference just read from it, has the approved body."""
    return issue.get("state") == "closed" and approved.get(hold["issue"], "") == hold["bodySha256"]
