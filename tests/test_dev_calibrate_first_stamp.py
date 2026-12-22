"""`gaia dev calibrate` writes the first Trust Magnitude stamp (Issue #2744).

A new named record has no trustMagnitude/overallTrustGrade/trustMagnitudeInputHash, and
`gaia dev validate` rejects it. The verb that sets its star level must not leave that
state behind, and must not touch a stamp that already exists (#1642).
"""

from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from gaia_cli.commands.dev import calibrate as calibrateModule
from gaia_cli.commands.dev.calibrate import meta_calibrate_command
from gaia_cli.steward.sensors import _lastGovernedDemotion
from gaia_cli.trustMagnitude import computeTrustMagnitudeInputHash
from tests.authindex import writeBootstrapIndex

pytestmark = [pytest.mark.integration]

EVIDENCE = (
    "evidence:\n- type: github-stars-own\n  source: https://github.com/alice/repo\n"
    "  stars: 4000\n  grade: B\n  evaluator: alice\n  date: '2026-12-01'\n"
)


def _registry(tmp_path: Path, extra: str = "", *, level: str = "1★", index: bool = True) -> Path:
    folder = tmp_path / "registry" / "named" / "alice"
    folder.mkdir(parents=True)
    path = folder / "s.md"
    path.write_text(
        f"---\nid: alice/s\ncontributor: alice\nstatus: named\ngenericSkillRef: g\n"
        f"level: {level}\n{EVIDENCE}{extra}---\n## Installation\n",
        encoding="utf-8",
    )
    schema = tmp_path / "registry" / "schema"
    schema.mkdir(parents=True)
    (schema / "meta.json").write_text("{}", encoding="utf-8")
    if index:
        writeBootstrapIndex(tmp_path)
    return path


def _calibrate(tmp_path: Path, level: str = "2★") -> None:
    meta_calibrate_command(SimpleNamespace(registry=str(tmp_path), skill_id="alice/s", level=level, no_build=True))


def _frontmatter(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8").split("---", 2)[1])


def _actions(path: Path) -> list[str]:
    return [event["action"] for event in _frontmatter(path).get("timeline") or []]


@pytest.fixture(autouse=True)
def _operator(monkeypatch):
    monkeypatch.delenv("GAIA_OPERATOR_OVERRIDE", raising=False)
    monkeypatch.setattr(calibrateModule, "_get_contributor", lambda: "alice")


def test_first_calibration_writes_level_and_stamp(tmp_path):
    path = _registry(tmp_path)
    _calibrate(tmp_path)
    after = _frontmatter(path)
    assert after["level"] == "2★"
    assert after["trustMagnitude"] > 0
    assert after["overallTrustGrade"]
    assert after["trustMagnitudeInputHash"] == computeTrustMagnitudeInputHash(after)
    assert _actions(path) == ["rank_up", "recalibrate_trust_magnitude"]


def test_same_level_calibration_still_writes_the_first_stamp(tmp_path):
    path = _registry(tmp_path, level="2★")
    _calibrate(tmp_path)
    assert _frontmatter(path)["trustMagnitudeInputHash"]
    assert _actions(path) == ["recalibrate_trust_magnitude"]


@pytest.mark.parametrize(
    "stamp",
    [
        {"trustMagnitude": 12.5, "overallTrustGrade": "C", "trustMagnitudeInputHash": "stale"},
        {"trustMagnitude": 12.5},
        {"overallTrustGrade": "C"},
    ],
)
def test_an_existing_stamp_even_stale_or_partial_is_left_alone(tmp_path, stamp):
    path = _registry(tmp_path, "".join(f"{key}: {value}\n" for key, value in stamp.items()))
    _calibrate(tmp_path)
    after = _frontmatter(path)
    assert after["level"] == "2★"
    assert {key: after[key] for key in after if key in calibrateModule.STAMP_FIELDS} == stamp
    assert _actions(path) == ["rank_up"]


def test_a_stamp_that_cannot_be_computed_writes_nothing(tmp_path, monkeypatch):
    path = _registry(tmp_path)
    original = path.read_bytes()

    def broken(*_args, **_kwargs):
        raise ValueError("unreadable registry")

    monkeypatch.setattr("gaia_cli.registryMaps.buildMergedSkillMap", broken)
    with pytest.raises(ValueError):
        _calibrate(tmp_path)
    assert path.read_bytes() == original


def test_an_unauthorized_stamp_writes_nothing(tmp_path):
    path = _registry(tmp_path, index=False)  # no readable authorization index: denied
    original = path.read_bytes()
    with pytest.raises(SystemExit):
        _calibrate(tmp_path)
    assert path.read_bytes() == original


def _rankEvents(path: Path) -> list[tuple[str, str]]:
    return [
        (event["action"], event["details"]) for event in _frontmatter(path)["timeline"]
        if event["action"] != "recalibrate_trust_magnitude"
    ]


def test_first_calibration_below_the_placeholder_is_not_a_demotion(tmp_path):
    """#2745: the Steward drift sensor must not see a demotion that never happened."""
    path = _registry(tmp_path, level="2★")
    _calibrate(tmp_path, "1★")
    assert _frontmatter(path)["level"] == "1★"
    assert _rankEvents(path) == [
        ("note", "First calibration: level set to 1★ (unpublished placeholder was 2★)")
    ]
    assert _lastGovernedDemotion(_frontmatter(path)["timeline"]) is None


def test_the_next_lowering_is_a_real_demotion(tmp_path):
    path = _registry(tmp_path, level="3★")
    _calibrate(tmp_path, "2★")
    _calibrate(tmp_path, "1★")
    assert [action for action, _ in _rankEvents(path)] == ["note", "demote"]


def test_a_published_record_without_rank_history_is_still_demoted(tmp_path):
    stamp = "trustMagnitude: 12.5\noverallTrustGrade: C\ntrustMagnitudeInputHash: h\n"
    path = _registry(tmp_path, stamp, level="2★")
    _calibrate(tmp_path, "1★")
    assert _rankEvents(path) == [("demote", "Calibrated level from 2★ to 1★")]


def test_an_unstamped_record_with_rank_history_is_still_demoted(tmp_path):
    history = "timeline:\n- timestamp: '2026-12-01T00:00:00Z'\n  action: rank_up\n  details: earlier\n"
    path = _registry(tmp_path, history, level="2★")
    _calibrate(tmp_path, "1★")
    assert [action for action, _ in _rankEvents(path)] == ["rank_up", "demote"]
