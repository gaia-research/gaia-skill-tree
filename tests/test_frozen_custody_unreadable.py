"""An unreadable named record or suite manifest may hold frozen custody, so writes refuse.

Covers `gaia dev freeze` and `gaia dev calibrate-trust-magnitude --all`.
"""

from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest

from gaia_cli.commands.dev.calibrate import calibrate_trust_magnitude_command
from gaia_cli.commands.dev.freeze import freeze_command
from gaia_cli.commands.dev.helpers import DevPreflightError, namedFrozenIds
from gaia_cli.frozen import FrozenCustodyError, manifestCustodyEdges, registryFrozenIds
from tests.authindex import writeBootstrapIndex

pytestmark = [pytest.mark.integration]

# A frozen suite holding the member, in forms custody cannot be read from.
UNREADABLE = {
    "not-utf8": b"---\nid: owner/suite\nfrozen: true\nsuiteComponents: [owner/member]\nnote: \xff\n---\nbody\n",
    "bad-yaml": b"---\nid: owner/suite\nfrozen: true\nsuiteComponents: [owner/member]\nbroken: [\n---\nbody\n",
    "not-a-mapping": b"---\n- id: owner/suite\n- suiteComponents: [owner/member]\n---\nbody\n",
    # The space after the opening fence hides the record from the skill-map
    # reader, so nothing downstream trips over it.
    "not-a-mapping-loose-fence": b"--- \n- id: owner/suite\n- suiteComponents: [owner/member]\n---\nbody\n",
}


def buildRegistry(root: Path, suite: bytes) -> Path:
    namedDir = root / "registry" / "named" / "owner"
    namedDir.mkdir(parents=True)
    member = namedDir / "member.md"
    member.write_text(
        "---\nid: owner/member\ncontributor: owner\nstatus: named\nlevel: 2★\n"
        "trustMagnitude: 999.0\noverallTrustGrade: B\ntrustMagnitudeInputHash: stale\n---\n## Installation\n",
        encoding="utf-8",
    )
    (namedDir / "suite.md").write_bytes(suite)
    writeBootstrapIndex(root)
    return member


@pytest.mark.parametrize("form", UNREADABLE)
def test_freeze_refuses_while_a_record_is_unreadable(tmp_path: Path, form: str, capsys) -> None:
    member = buildRegistry(tmp_path, UNREADABLE[form])
    before = member.read_bytes()
    with pytest.raises(SystemExit):
        freeze_command(SimpleNamespace(
            registry=str(tmp_path), skill_id="owner/member", reason="removed upstream",
            dry_run=False, user="tester",
        ))
    assert "Frozen custody cannot be checked" in capsys.readouterr().err
    assert member.read_bytes() == before


@pytest.mark.parametrize("form", UNREADABLE)
def test_restamp_all_refuses_while_a_record_is_unreadable(tmp_path: Path, form: str, capsys) -> None:
    member = buildRegistry(tmp_path, UNREADABLE[form])
    before = member.read_bytes()
    with pytest.raises(SystemExit):
        calibrate_trust_magnitude_command(SimpleNamespace(
            registry=str(tmp_path), skill=[], all=True, dry_run=False, yes=True, no_build=True,
        ))
    assert "Frozen custody cannot be checked" in capsys.readouterr().err
    assert member.read_bytes() == before


# The frozen suite is readable; the manifest that alone names its member is not.
FROZENSUITE = b"---\nid: owner/suite\nfrozen: true\n---\nbody\n"
MANIFEST = '{"id": "owner/suite", "suites": [{"id": "x", "name": "X", "fusion": null, "members": ["owner/member"]}]}'
BROKENMANIFESTS = {
    "not-utf8": b'{"id": "\xff"}',
    "bad-json": MANIFEST[:-1].encode(),
    "not-an-object": b"[]",
    "members-not-a-list": MANIFEST.replace('["owner/member"]', '"owner/member"').encode(),
    "member-not-an-id": MANIFEST.replace('["owner/member"]', '[{"id": "owner/member"}]').encode(),
    "suites-empty-object": b'{"id": "owner/suite", "suites": {}}',
    "suites-null": b'{"id": "owner/suite", "suites": null}',
    "no-id": MANIFEST.replace('"id": "owner/suite", ', "", 1).encode(),
    "id-not-a-string": MANIFEST.replace('"id": "owner/suite"', '"id": ["owner/suite"]').encode(),
    "id-empty": MANIFEST.replace('"id": "owner/suite"', '"id": ""').encode(),
    "capstone-not-a-string": MANIFEST.replace('"suites"', '"capstone": 1, "suites"', 1).encode(),
    "capstone-null": MANIFEST.replace('"suites"', '"capstone": null, "suites"', 1).encode(),
    "suites-not-a-list": b'{"id": "owner/suite", "suites": {"members": ["owner/member"]}}',
}


def writeManifest(root: Path, content: bytes) -> None:
    path = root / "registry" / "suites" / "owner" / "suite.json"
    path.parent.mkdir(parents=True)
    path.write_bytes(content)


def test_a_member_frozen_only_by_its_manifest_is_frozen(tmp_path: Path) -> None:
    buildRegistry(tmp_path, FROZENSUITE)
    writeManifest(tmp_path, MANIFEST.encode())
    assert namedFrozenIds(tmp_path) == {"owner/suite", "owner/member"}


@pytest.mark.parametrize("form", BROKENMANIFESTS)
def test_custody_refuses_while_a_manifest_is_unreadable(tmp_path: Path, form: str, capsys) -> None:
    member = buildRegistry(tmp_path, FROZENSUITE)
    writeManifest(tmp_path, BROKENMANIFESTS[form])
    before = member.read_bytes()
    with pytest.raises(FrozenCustodyError, match="suite.json"):
        registryFrozenIds([], tmp_path)
    with pytest.raises(DevPreflightError):
        namedFrozenIds(tmp_path)
    with pytest.raises(SystemExit):
        freeze_command(SimpleNamespace(
            registry=str(tmp_path), skill_id="owner/member", reason="removed upstream",
            dry_run=False, user="tester",
        ))
    error = capsys.readouterr().err
    assert "Frozen custody cannot be checked: 1 suite manifest(s)" in error and "Fix: " in error
    assert member.read_bytes() == before


def test_a_refusal_raised_inside_a_with_block_is_still_the_refusal() -> None:
    @contextmanager
    def held():
        yield

    with pytest.raises(DevPreflightError) as caught, held():
        raise DevPreflightError("refused", "do this")
    assert (caught.value.message, caught.value.fix) == ("refused", "do this")
    assert len({caught.value}) == 1  # still hashable


def test_every_committed_manifest_can_be_read() -> None:
    assert manifestCustodyEdges(Path(__file__).resolve().parents[1])
