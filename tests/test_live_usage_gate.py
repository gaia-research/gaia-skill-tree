"""The META.md 2.4 4★+ live-usage gate (founder ruling 2026-12-01).

    4★+ passes live-usage iff the named record has ≥1 OWN evidence row:
      type ∈ {github-stars-own, repo-own, social-signal,
               npm-downloads, proxy-containment, benchmark-result}
      AND source not in the Gaia repo
    Inherited (generic / suite) rows never count.
    Self-attestation, repo, peer-review, arxiv: don't count.

Covers the predicate (``gaia_cli.liveUsage``), the ``gaia dev calibrate`` and
``gaia dev add --named`` pre-flights, and the Steward
``TrustCalibrationDriftSensor`` target cap. Lowering is never gated; frozen
records are never gated or touched.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from gaia_cli.liveUsage import (
    isGaiaRepoSource,
    liveUsageEvidenceTypes,
    liveUsageRequired,
    passesLiveUsageGate,
)
from tests.authindex import writeBootstrapIndex

pytestmark = [pytest.mark.integration]

EXTERNAL = "https://github.com/alice/repo"
BLOB = "https://github.com/alice/repo/blob/main/skills/s/SKILL.md"


def _row(rowType: str, source: object = EXTERNAL, **extra: object) -> dict:
    return {"type": rowType, "source": source, **extra}


# --- the predicate ----------------------------------------------------------


def test_the_ruling_types_are_exactly_the_live_usage_set():
    assert liveUsageEvidenceTypes == {
        "github-stars-own", "repo-own", "social-signal",
        "npm-downloads", "proxy-containment", "benchmark-result",
    }


@pytest.mark.parametrize("rowType", sorted(liveUsageEvidenceTypes))
def test_each_live_usage_type_with_an_external_source_passes(rowType):
    assert passesLiveUsageGate({"evidence": [_row(rowType)]})


@pytest.mark.parametrize(
    "rowType", ["self-attestation", "repo", "peer-review", "arxiv", "github-stars", "unknown", None]
)
def test_excluded_and_unknown_types_never_count(rowType):
    assert not passesLiveUsageGate({"evidence": [_row(rowType)]})


@pytest.mark.parametrize(
    "source",
    [
        "https://github.com/gaia-research/gaia-skill-tree",
        "https://github.com/gaia-research/gaia-skill-tree/",
        "https://github.com/gaia-research/gaia-skill-tree.git",
        "http://github.com/gaia-research/gaia-skill-tree",
        "https://www.github.com/gaia-research/gaia-skill-tree",
        "https://GitHub.com/Gaia-Research/Gaia-Skill-Tree",
        "HTTPS://GITHUB.COM/GAIA-RESEARCH/GAIA-SKILL-TREE/BLOB/MAIN/README.md",
        "https://github.com/gaia-research/gaia-skill-tree/blob/main/.agents/skills/ci-churn/SKILL.md",
        "https://github.com/gaia-research/gaia-skill-tree/blob/84bd47aa0fa1/scripts/benchmarks/humaneval/run.py",
        "https://github.com/gaia-research/gaia-skill-tree/tree/main/registry/named",
        "https://github.com/gaia-research/gaia-skill-tree/pull/2607",
        "https://github.com/gaia-research/gaia-skill-tree/issues/2527#issuecomment-1",
        "https://github.com/gaia-research/gaia-skill-tree?tab=readme",
        "https://raw.githubusercontent.com/gaia-research/gaia-skill-tree/main/README.md",
        "https://raw.githubusercontent.com/Gaia-Research/Gaia-Skill-Tree/refs/heads/main/a/b/SKILL.md",
        "https://api.github.com/repos/gaia-research/gaia-skill-tree",
        "https://codeload.github.com/gaia-research/gaia-skill-tree/zip/refs/heads/main",
        "https://github.com/mbtiongson1/gaia-skill-tree/blob/main/.agents/skills/gaia-curate/SKILL.md",
        "https://gaiaskilltree.com/named/",
        "https://www.gaiaskilltree.com/badges/?u=alice",
        "  https://github.com/gaia-research/gaia-skill-tree  ",
    ],
)
def test_gaia_repo_sources_are_recognised_and_never_count(source):
    assert isGaiaRepoSource(source)
    assert not passesLiveUsageGate({"evidence": [_row("github-stars-own", source)]})


@pytest.mark.parametrize(
    "source",
    [
        "https://github.com.evil.example/gaia-research/gaia-skill-tree",
        "https://gaiaskilltree.com.evil.example/x",
        "https://github.com/gaia-research/skill-cost",
        "https://github.com/gaia-research/gaia-skill-tree-extras",
        "https://github.com/someone/gaia-skill-tree",
        "https://github.com/gaia-research",
        "https://research.gaiaskilltree.com/",
        "https://example.com/gaia-research/gaia-skill-tree",
        "https://www.npmjs.com/package/gaia-skill-tree",
        "https://x.com/alice/status/1",
    ],
)
def test_lookalikes_and_other_repositories_are_not_the_gaia_repo(source):
    assert not isGaiaRepoSource(source)
    assert passesLiveUsageGate({"evidence": [_row("social-signal", source)]})


@pytest.mark.parametrize("source", [None, "", "   ", 42, "github.com/alice/repo", "ftp://alice/repo", "not a url"])
def test_a_row_without_a_verifiable_source_does_not_count(source):
    assert not isGaiaRepoSource(source)
    assert not passesLiveUsageGate({"evidence": [_row("repo-own", source)]})


def test_one_qualifying_row_among_non_qualifying_rows_is_enough():
    skill = {"evidence": [
        _row("self-attestation"),
        _row("repo"),
        _row("github-stars-own", "https://github.com/gaia-research/gaia-skill-tree"),
        _row("npm-downloads", "https://www.npmjs.com/package/alice-skill"),
    ]}
    assert passesLiveUsageGate(skill)


@pytest.mark.parametrize("skill", [None, "x", {}, {"evidence": None}, {"evidence": "x"}, {"evidence": [None, "x"]}])
def test_malformed_records_fail_closed(skill):
    assert not passesLiveUsageGate(skill)


def test_auto_derived_rows_never_count():
    assert not passesLiveUsageGate({"evidence": [_row("repo-own", _autoDerived=True)]})


@pytest.mark.parametrize("level,expected", [("1★", False), ("3★", False), ("4★", True), ("5★", True), ("6★", True), (None, False), ("", False)])
def test_live_usage_is_required_from_4_stars(level, expected):
    assert liveUsageRequired(level) is expected


# --- gaia dev calibrate -----------------------------------------------------


def _registry(tmp_path: Path, slug: str, frontmatter: str) -> tuple[str, Path]:
    contributor, name = slug.split("/")
    directory = tmp_path / "registry" / "named" / contributor
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{name}.md"
    path.write_text(
        f"---\nid: {slug}\ncontributor: {contributor}\nstatus: named\ngenericSkillRef: g\n"
        f"links:\n  github: {BLOB}\n{frontmatter}---\n## Installation\n",
        encoding="utf-8",
    )
    schema = tmp_path / "registry" / "schema"
    schema.mkdir(parents=True, exist_ok=True)
    (schema / "meta.json").write_text("{}")
    writeBootstrapIndex(tmp_path)
    return str(tmp_path), path


def _calibrate(root: str, slug: str, level: str) -> None:
    from gaia_cli.commands.dev.calibrate import meta_calibrate_command

    meta_calibrate_command(SimpleNamespace(registry=root, skill_id=slug, level=level, no_build=True))


@pytest.fixture
def gradeA(monkeypatch):
    events: list = []
    monkeypatch.setattr("gaia_cli.commands.dev.calibrate._run_docs_build", lambda *a, **kw: None)
    monkeypatch.setattr("gaia_cli.commands.dev.calibrate.append_skill_event", lambda *a, **kw: events.append(a))
    monkeypatch.setattr("gaia_cli.commands.dev.calibrate._get_contributor", lambda: "op")
    monkeypatch.setattr("gaia_cli.trustMagnitude.computeTrustMagnitude", lambda *a, **kw: 150.0)
    monkeypatch.setattr("gaia_cli.trustMagnitude.computeOverallTrustGradeFromSkill", lambda *a, **kw: "A")
    return events


@pytest.mark.parametrize(
    "evidence",
    [
        "",
        "evidence:\n- type: repo\n  source: https://github.com/alice/repo\n",
        "evidence:\n- type: self-attestation\n  source: https://github.com/alice/repo\n",
        "evidence:\n- type: github-stars-own\n  source: https://github.com/gaia-research/gaia-skill-tree/blob/main/x/SKILL.md\n",
        "evidence:\n- type: benchmark-result\n  source: https://raw.githubusercontent.com/gaia-research/gaia-skill-tree/main/run.py\n",
    ],
)
def test_calibrate_refuses_a_4_star_raise_without_live_usage_and_leaves_bytes_unchanged(
    tmp_path, gradeA, capsys, evidence
):
    root, path = _registry(tmp_path, "alice/s", "level: 3★\n" + evidence)
    before = path.read_bytes()
    with pytest.raises(SystemExit):
        _calibrate(root, "alice/s", "4★")
    assert path.read_bytes() == before
    assert gradeA == []  # no timeline event either
    err = capsys.readouterr().err
    assert "live, verifiable usage evidence (META.md 2.4)" in err
    assert "gaia dev evidence alice/s" in err


def test_calibrate_refuses_5_star_without_live_usage(tmp_path, gradeA, monkeypatch, capsys):
    monkeypatch.setattr("gaia_cli.trustMagnitude.computeOverallTrustGradeFromSkill", lambda *a, **kw: "S")
    root, path = _registry(tmp_path, "alice/s", "level: 4★\n")
    before = path.read_bytes()
    with pytest.raises(SystemExit):
        _calibrate(root, "alice/s", "5★")
    assert path.read_bytes() == before
    assert "gaia dev evidence alice/s" in capsys.readouterr().err


def test_calibrate_allows_a_4_star_raise_with_an_own_live_usage_row(tmp_path, gradeA):
    root, path = _registry(tmp_path, "alice/s", f"level: 3★\nevidence:\n- type: github-stars-own\n  source: {EXTERNAL}\n")
    _calibrate(root, "alice/s", "4★")
    assert "level: 4★" in path.read_text(encoding="utf-8")


def test_inherited_generic_rows_never_count(tmp_path, gradeA, capsys):
    root, path = _registry(tmp_path, "alice/s", "level: 3★\nevidence:\n- type: repo\n  source: https://github.com/alice/repo\n")
    nodes = tmp_path / "registry" / "nodes" / "basic"
    nodes.mkdir(parents=True)
    (nodes / "g.json").write_text(json.dumps({
        "id": "g", "name": "G", "type": "basic", "description": "Generic parent with live evidence.",
        "evidence": [{"type": "github-stars-own", "source": "https://github.com/bob/popular", "stars": 9000}],
    }))
    before = path.read_bytes()
    with pytest.raises(SystemExit):
        _calibrate(root, "alice/s", "4★")
    assert path.read_bytes() == before
    assert "live, verifiable usage evidence" in capsys.readouterr().err


def test_inherited_suite_rows_never_count(monkeypatch):
    from gaia_cli.commands.dev.helpers import DevPreflightError, _preflight_star_gate

    component = {"id": "alice/c", "contributor": "alice", "status": "named", "level": "3★",
                 "suiteRef": "alice/suite", "evidence": []}
    suite = {"id": "alice/suite", "contributor": "alice", "status": "named", "level": "3★",
             "suiteComponents": ["alice/c"],
             "evidence": [{"type": "repo-own", "source": "https://github.com/alice/suite-repo"}]}
    pool = {"alice/c": component, "alice/suite": suite}
    monkeypatch.setattr("gaia_cli.trustMagnitude.computeTrustMagnitude", lambda *a, **kw: 150.0)
    monkeypatch.setattr("gaia_cli.trustMagnitude.computeOverallTrustGradeFromSkill", lambda *a, **kw: "A")
    with pytest.raises(DevPreflightError) as raised:
        _preflight_star_gate("alice/c", component, "4★", ".", mergedMap=pool, originPool=pool)
    assert "live, verifiable usage evidence" in raised.value.message


def test_lowering_is_never_gated(tmp_path, gradeA):
    root, path = _registry(tmp_path, "alice/s", "level: 4★\n")
    _calibrate(root, "alice/s", "3★")
    assert "level: 3★" in path.read_text(encoding="utf-8")


def test_reasserting_the_current_level_only_warns(tmp_path, gradeA, capsys):
    root, path = _registry(tmp_path, "alice/s", "level: 4★\n")
    _calibrate(root, "alice/s", "4★")
    assert "level: 4★" in path.read_text(encoding="utf-8")
    assert "live, verifiable usage evidence" in capsys.readouterr().err


def test_frozen_records_are_untouched(tmp_path, gradeA, capsys):
    root, path = _registry(tmp_path, "alice/s", "level: 3★\nfrozen: true\ntrustMagnitude: 150.0\noverallTrustGrade: A\n")
    before = path.read_bytes()
    with pytest.raises(SystemExit):
        _calibrate(root, "alice/s", "4★")
    assert path.read_bytes() == before
    assert "is frozen" in capsys.readouterr().err


# --- gaia dev add --named ---------------------------------------------------


def _addArgs(root: str, level: str, extra: dict | None = None) -> SimpleNamespace:
    return SimpleNamespace(
        registry=root, name="New Skill", id="new-skill", named=True, contributor="alice",
        description="A new named skill for the live-usage gate.", level=level, status="named",
        title="New Skill", generic_ref=None, extra_fields=json.dumps(extra) if extra else None, no_build=True,
    )


@pytest.mark.parametrize("level,extra", [("4★", {}), ("3★", {"level": "5★"}),
                                         ("4★", {"evidence": [{"type": "repo", "source": EXTERNAL}]})])
def test_add_refuses_a_new_4_star_record_without_live_usage(tmp_path, capsys, level, extra):
    from gaia_cli.commands.dev.build import meta_add_command

    root, _ = _registry(tmp_path, "bob/other", "level: 2★\n")
    with pytest.raises(SystemExit):
        meta_add_command(_addArgs(root, level, {"links": {"github": BLOB}, **extra}))
    assert not (tmp_path / "registry/named/alice/new-skill.md").exists()
    assert "live, verifiable usage evidence" in capsys.readouterr().err


@pytest.mark.parametrize("level,extra", [("3★", {"links": {"github": BLOB}}), ("2★", None)])
def test_add_accepts_valid_lower_levels(tmp_path, level, extra):
    from gaia_cli.commands.dev.helpers import preflightAddCommand

    root, _ = _registry(tmp_path, "bob/other", "level: 2★\n")
    preflightAddCommand(_addArgs(root, level, extra))


@pytest.mark.parametrize("level,overrides,grade,problem", [
    ("3★", {"links": {"github": EXTERNAL}}, "A", "missing or not a `blob/` URL"),
    ("3★", {"status": "awakened"}, "A", "must have status='named'"),
    ("4★", {}, "B", "below the required Grade A"),
    ("5★", {}, "A", "below the required Grade S"),
    ("4★", {"genericSkillRef": "g"}, "A", "Origin of its own generic bucket"),
    ("5★", {"suiteComponents": ["bob/other"]}, "S", "hold Origin on at least one suiteComponent"),
])
def test_add_and_calibrate_refuse_the_same_target(tmp_path, monkeypatch, capsys, level, overrides, grade, problem):
    from gaia_cli.commands.dev.build import meta_add_command
    from gaia_cli.commands.dev.helpers import _write_md

    root, _ = _registry(tmp_path, "bob/other", "level: 5★\n")
    nodes = tmp_path / "registry/nodes/basic"
    nodes.mkdir(parents=True)
    (nodes / "g.json").write_text('{"id":"g","type":"basic"}')
    monkeypatch.setattr("gaia_cli.trustMagnitude.computeTrustMagnitude",
                        lambda skill, *a, **kw: 320.0 if skill["id"] == "bob/other" else 260.0)
    monkeypatch.setattr("gaia_cli.trustMagnitude.computeOverallTrustGradeFromSkill",
                        lambda skill, *a, **kw: "S" if skill["id"] == "bob/other" else grade)
    extra = {"links": {"github": BLOB}, "evidence": [{"type": "repo-own", "source": EXTERNAL}], **overrides}
    path = tmp_path / "registry/named/alice/new-skill.md"
    with pytest.raises(SystemExit):
        meta_add_command(_addArgs(root, "2★", {**extra, "level": level}))
    assert not path.parent.exists()
    assert problem in capsys.readouterr().err

    path.parent.mkdir()
    _write_md(path, {"id": "alice/new-skill", "contributor": "alice", "status": "named",
                     "level": "2★", "genericSkillRef": "unknown", **extra}, "\n")
    before = path.read_bytes()
    with pytest.raises(SystemExit):
        _calibrate(root, "alice/new-skill", level)
    assert path.read_bytes() == before
    assert problem in capsys.readouterr().err


def test_add_writes_a_valid_prospective_origin(tmp_path, gradeA):
    from gaia_cli.commands.dev.build import meta_add_command
    from gaia_cli.commands.dev.helpers import _parse_md

    root, _ = _registry(tmp_path, "bob/other", "level: 2★\n")
    nodes = tmp_path / "registry/nodes/basic"
    nodes.mkdir(parents=True)
    (nodes / "g.json").write_text('{"id":"g","type":"basic"}')
    args = _addArgs(root, "2★", {"level": "4★", "links": {"github": BLOB}, "genericSkillRef": "g",
                                 "evidence": [{"type": "repo-own", "source": EXTERNAL}]})
    meta_add_command(args)

    record, _ = _parse_md(tmp_path / "registry/named/alice/new-skill.md")
    assert (record["level"], record["genericSkillRef"], record["origin"]) == ("4★", "g", False)


@pytest.mark.parametrize("extra,problem", [
    ({"frozen": True}, "frozen"), ({"frozenAt": "2026-01-01"}, "frozenAt"),
    ({"trustMagnitude": 300.0}, "trustMagnitude"), ({"overallTrustGrade": "S"}, "overallTrustGrade"),
    ({"trustMagnitudeInputHash": "lock"}, "trustMagnitudeInputHash"),
    ({"suiteComponents": ["alice/member"], "timeline": [{"action": "upstream_deprecated"}]}, "upstream_deprecated"),
    ({"id": "bob/other"}, "system-managed named fields"),
])
def test_add_refuses_prospective_frozen_state_at_any_level(tmp_path, capsys, extra, problem):
    from gaia_cli.commands.dev.build import meta_add_command

    root, _ = _registry(tmp_path, "bob/other", "level: 2★\n")
    with pytest.raises(SystemExit):
        meta_add_command(_addArgs(root, "2★", extra))
    assert not (tmp_path / "registry/named/alice").exists()
    assert problem in capsys.readouterr().err


def test_add_refuses_to_create_a_manifest_held_record(tmp_path, capsys):
    from gaia_cli.commands.dev.build import meta_add_command

    root, _ = _registry(tmp_path, "bob/other", "level: 2★\nfrozen: true\n")
    suites = tmp_path / "registry/suites/bob"
    suites.mkdir(parents=True)
    (suites / "other.json").write_text('{"id":"bob/other","standalones":["alice/new-skill"]}')
    with pytest.raises(SystemExit):
        meta_add_command(_addArgs(root, "2★"))
    assert not (tmp_path / "registry/named/alice").exists()
    assert "through a frozen suite" in capsys.readouterr().err


# --- Steward TrustCalibrationDriftSensor -------------------------------------


def _sensorRepo(tmp_path: Path, records: dict[str, dict], parentEvidence: list | None = None) -> Path:
    from tests.steward.sensor_fixtures import make_repo

    files = {
        "registry/nodes/basic/g.json": json.dumps({
            "id": "g", "name": "G", "type": "basic", "description": "Generic parent for sensor tests.",
            "evidence": parentEvidence or [],
        }),
    }
    for skillId, fields in records.items():
        skill = {"id": skillId, "name": skillId.split("/")[-1], "status": "named",
                 "genericSkillRef": "g", **fields}
        files[f"registry/named/{skillId}.md"] = "---\n" + yaml.safe_dump(skill, sort_keys=False, allow_unicode=True) + "---\n"
    return make_repo(tmp_path / "repo", files)


@pytest.fixture
def sensorGradeA(monkeypatch):
    import gaia_cli.steward.sensors as sensorsModule

    monkeypatch.setattr(sensorsModule, "computeTrustMagnitude", lambda *a, **kw: 150.0)
    monkeypatch.setattr(sensorsModule, "computeOverallTrustGradeFromSkill", lambda *a, **kw: "A")


def _drift(repo: Path) -> dict[str, dict]:
    from gaia_cli.steward.sensors import TrustCalibrationDriftSensor

    return {
        o.subject.id: o.observed_state
        for o in TrustCalibrationDriftSensor().scan(repo, "2026-12-01T00:00:00Z")
        if o.kind == "trust_calibration_drift"
    }


@pytest.fixture
def originHeld(monkeypatch):
    """Every record holds its bucket's Origin (#2730). sensorGradeA fakes grade A in
    the sensor only; the real Origin predicate would score these records near 0 TM
    and refuse 4★, which the sensor now honours. These tests are about live usage."""

    import gaia_cli.origin as originModule
    import gaia_cli.promotion as promotionModule

    monkeypatch.setattr(promotionModule, "checkUniqueBranchGate",
                        lambda *a, **kw: {"originPresent": True, "tmThresholdMet": True, "passed": True, "branch": "unique"})
    monkeypatch.setattr(originModule, "contenderPool", lambda *a, **kw: {})


def test_sensor_targets_3_stars_for_grade_a_without_live_usage(tmp_path, sensorGradeA, originHeld):
    gaiaRow = {"type": "github-stars-own", "source": "https://github.com/gaia-research/gaia-skill-tree", "stars": 5}
    repo = _sensorRepo(
        tmp_path,
        {
            # K-Dense shape: 3★, grade A, only non-live own rows -> aligned, not drift.
            "kd/deepchem": {"level": "3★", "evidence": [{"type": "repo", "source": EXTERNAL}]},
            "kd/gaia-hosted": {"level": "3★", "evidence": [gaiaRow]},
            "kd/low": {"level": "1★", "evidence": [{"type": "peer-review", "source": EXTERNAL}]},
            "kd/live": {"level": "3★", "evidence": [{"type": "github-stars-own", "source": EXTERNAL, "stars": 5}]},
        },
        # Inherited live rows on the generic never lift the cap.
        parentEvidence=[{"type": "github-stars-own", "source": "https://github.com/bob/popular", "stars": 9000}],
    )
    drift = _drift(repo)
    assert "kd/deepchem" not in drift
    assert "kd/gaia-hosted" not in drift
    assert drift["kd/low"]["targetLevel"] == "3★"
    assert drift["kd/low"]["liveUsageCapped"] is True
    assert drift["kd/low"]["calibrationCommand"] == "gaia dev calibrate kd/low 3★"
    assert drift["kd/live"]["targetLevel"] == "4★"
    assert "liveUsageCapped" not in drift["kd/live"]


def test_sensor_observe_one_agrees_with_the_scan(tmp_path, sensorGradeA):
    from gaia_cli.steward.sensors import TrustCalibrationDriftSensor

    repo = _sensorRepo(tmp_path, {
        "kd/deepchem": {"level": "3★", "evidence": [{"type": "repo", "source": EXTERNAL}]},
        "kd/low": {"level": "2★", "evidence": []},
    })
    assert TrustCalibrationDriftSensor.observeOne(repo, "kd/deepchem") == ("3★", None)
    level, state = TrustCalibrationDriftSensor.observeOne(repo, "kd/low")
    assert (level, state["targetLevel"], state["liveUsageCapped"]) == ("2★", "3★", True)


def test_sensor_never_gates_frozen_records(tmp_path, sensorGradeA):
    repo = _sensorRepo(tmp_path, {"kd/frozen": {"level": "3★", "frozen": True, "evidence": []}})
    drift = _drift(repo)
    assert drift["kd/frozen"]["targetLevel"] == "4★"
    assert drift["kd/frozen"]["frozen"] is True
    assert "liveUsageCapped" not in drift["kd/frozen"]


# Review finding G1 (#2612): the path is percent-decoded and its dot segments
# resolved, and one trailing host dot is stripped, before the repo is matched.
@pytest.mark.parametrize(
    "source",
    [
        "https://github.com/gaia-research/%67aia-skill-tree/blob/main/README.md",
        "https://github.com/%67aia-research/gaia-skill-tree",
        "https://github.com/gaia-research%2Fgaia-skill-tree/blob/main/README.md",
        "https://github.com/someone/../gaia-research/gaia-skill-tree",
        "https://github.com/./gaia-research/./gaia-skill-tree/",
        "https://github.com/../../gaia-research/gaia-skill-tree",
        "https://github.com./gaia-research/gaia-skill-tree",
        "https://raw.githubusercontent.com./gaia-research/gaia-skill-tree/main/README.md",
        "https://api.github.com./repos/gaia-research/gaia-skill-tree",
        "https://gaiaskilltree.com./named/",
    ],
)
def test_encoded_dotted_and_fully_qualified_gaia_urls_are_the_gaia_repo(source):
    assert isGaiaRepoSource(source)
    assert not passesLiveUsageGate({"evidence": [_row("github-stars-own", source)]})


@pytest.mark.parametrize(
    "source",
    [
        "https://github.com/gaia-research/gaia-skill-tree/../skill-cost",
        "https://github.com/gaia-research/gaia-skill-tree/%2E%2E/skill-cost",
        "https://github.com/gaia-research/gaia-skill-tree/../../alice/repo",
        "https://github.com/gaia-research/%73kill-cost",
        "https://github.com../gaia-research/gaia-skill-tree",
        "https://github.com.evil.example./gaia-research/gaia-skill-tree",
    ],
)
def test_dot_segments_that_leave_the_gaia_repo_are_not_the_gaia_repo(source):
    assert not isGaiaRepoSource(source)
    assert passesLiveUsageGate({"evidence": [_row("social-signal", source)]})
