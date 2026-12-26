"""`gaia dev ratify` names a stale generated catalog and its remedy (#2454).

Kept apart from test_curation_error_contract.py, whose bytes a credential
review pins (founder/steward/security-dispositions/).
"""

import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from gaia_cli.commands.dev.ratify import ratifyCommand
from gaia_cli.curation.errors import (
    CATEGORY_FRESHNESS,
    REFUSAL_REGISTRY_CATALOG_STALE,
    REFUSAL_SITE_CATALOG_STALE,
    public_refusal_lines,
)
from gaia_cli.curation.freshness import verifyPacketFreshness
from gaia_cli.intakeAdapter import _canonicalDigest

from test_dev_ratify import _LIVE_REGISTRY_SKILLS, _makeDeferredMappedPacket, _makeRatifyArgs, _makeRegistryDir


def test_stale_catalog_refusals_name_the_file_and_the_command():
    lines = public_refusal_lines(
        [REFUSAL_REGISTRY_CATALOG_STALE, REFUSAL_SITE_CATALOG_STALE], CATEGORY_FRESHNESS
    )
    assert len(lines) == 2
    assert all(line.startswith(f"{CATEGORY_FRESHNESS}: ") for line in lines)
    assert "registry/gaia.json" in lines[0] and "python scripts/assemble_gaia.py" in lines[0]
    assert "docs/graph/gaia.json" in lines[1] and "gaia dev docs" in lines[1]
    assert "withheld" not in "".join(lines)


def test_stale_catalog_refusal_with_extra_text_stays_withheld():
    """Only the exact constant is published; anything appended to it is not."""
    lines = public_refusal_lines([f"{REFUSAL_REGISTRY_CATALOG_STALE} upstream text"], CATEGORY_FRESHNESS)
    assert len(lines) == 1
    assert "upstream text" not in lines[0]
    assert "[1 withheld]" in lines[0]


@pytest.fixture
def realFreshnessGateOffline(monkeypatch):
    """The real freshness gate, with the source fetch unavailable."""
    monkeypatch.setattr("gaia_cli.commands.dev.ratify.verifyFreshness",
                        lambda packet, registryPath=".": verifyPacketFreshness(packet, registryPath))
    monkeypatch.setattr("gaia_cli.prefill.fetchCandidateSource", lambda url, fetcher=None: (None, None, None, None))


def test_ratify_names_a_stale_registry_catalog_and_its_command(tmp_path, realFreshnessGateOffline, capsys):
    """Current nodes beside an older registry/gaia.json."""
    registry = _makeRegistryDir(tmp_path, skills=[
        dict(_LIVE_REGISTRY_SKILLS[0], description="An older description."), *_LIVE_REGISTRY_SKILLS[1:]
    ])
    nodes = Path(registry) / "registry" / "nodes" / "basic"
    nodes.mkdir(parents=True)
    for skill in _LIVE_REGISTRY_SKILLS:
        (nodes / f"{skill['id']}.json").write_text(json.dumps(skill), encoding="utf-8")
    packet = _makeDeferredMappedPacket()
    # The live snapshot is built from the nodes, sorted by id.
    snapshot = packet["genericSnapshot"]
    snapshot["generics"].sort(key=lambda generic: generic["id"])
    snapshot["contentSha256"] = _canonicalDigest(snapshot["generics"])
    packetPath = tmp_path / "packet.json"
    packetPath.write_text(json.dumps(packet), encoding="utf-8")
    before = packetPath.read_bytes()

    assert ratifyCommand(_makeRatifyArgs(tmp_path, packet, packetPath, registry=registry)) == 1

    err = capsys.readouterr().err
    assert "registry/gaia.json is out of date" in err
    assert "python scripts/assemble_gaia.py" in err
    assert "withheld]" in err  # the unavailable source check is refused too, and stays withheld
    assert packetPath.read_bytes() == before
