"""An unreadable named record may be a frozen suite, so custody writes refuse.

Covers `gaia dev freeze` and `gaia dev calibrate-trust-magnitude --all`.
"""

from pathlib import Path
from types import SimpleNamespace

import pytest

from gaia_cli.commands.dev.calibrate import calibrate_trust_magnitude_command
from gaia_cli.commands.dev.freeze import freeze_command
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
