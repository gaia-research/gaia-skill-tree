"""Support skills keep their rank but never hold Origin (#2527 HOLD-047, META.md §4.1)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gaia_cli.commands.dev.list import meta_list_command  # noqa: E402
from gaia_cli.commands.dev.named import meta_update_named_command  # noqa: E402
from gaia_cli.origin import (  # noqa: E402
    bucketHolders,
    deriveBucketOrigins,
    holdsBucketOrigin,
    isOriginEligible,
    isSupportSkill,
    publicOriginStandings,
)


def c(sid, level, tm, **extra):
    return {"id": sid, "levelNumber": level, "tm": tm, **extra}


# ------------------------------------------------------------------ the rule


def test_support_skill_is_never_origin_eligible():
    assert isOriginEligible("named", 3)
    assert not isOriginEligible("named", 3, supportSkill=True)
    assert isSupportSkill({"supportSkill": True})
    assert not isSupportSkill({"supportSkill": "true"})
    assert not isSupportSkill({})


def test_support_skills_drop_out_and_can_vacate_a_bucket():
    tied = [c("a/x", 2, 49.9, supportSkill=True), c("b/y", 2, 49.9, supportSkill=True)]
    assert deriveBucketOrigins(tied) == frozenset()
    # A weaker non-support contender inherits Origin once the support skills drop out.
    assert deriveBucketOrigins([*tied, c("c/z", 2, 10.0)]) == {"c/z"}


def _named(sid, bucket, level, tm, grade, **extra):
    return {"id": sid, "contributor": sid.split("/", 1)[0], "genericSkillRef": bucket,
            "status": "named", "level": level, "trustMagnitude": tm,
            "overallTrustGrade": grade, **extra}


def test_registry_holders_skip_support_skills_at_any_hypothetical_level(monkeypatch):
    import gaia_cli.trustMagnitude as tmm

    monkeypatch.setattr(tmm, "computeTrustMagnitude", lambda s, *a, **k: s["trustMagnitude"])
    monkeypatch.setattr(tmm, "computeOverallTrustGradeFromSkill", lambda s, *a, **k: s["overallTrustGrade"])
    support = _named("a/x", "g", "3★", 80.0, "B", supportSkill=True)
    plain = _named("b/y", "g", "2★", 30.0, "C")
    pool = {s["id"]: s for s in (support, plain)}
    assert bucketHolders("g", pool) == {"b/y"}
    assert not holdsBucketOrigin(support, pool, level="4★")
    assert bucketHolders("g", {"a/x": support}) == frozenset()


def test_public_standings_never_list_a_support_skill():
    buckets = {"g": [
        {"id": "a/x", "level": "2★", "status": "named", "origin": True, "supportSkill": True},
        {"id": "b/y", "level": "2★", "status": "named", "origin": True},
    ]}
    assert [row["id"] for row in publicOriginStandings(buckets)["g"]] == ["b/y"]


# ------------------------------------------------------------- the CLI writer


def _registry(tmp_path: Path, extra: str = "") -> Path:
    path = tmp_path / "registry" / "named" / "alice" / "helper.md"
    path.parent.mkdir(parents=True)
    path.write_text(
        "---\nid: alice/helper\nname: Helper\ncontributor: alice\norigin: false\n"
        "genericSkillRef: framework-upgrade\nstatus: named\nlevel: 2★\ntitle: The Helper\n"
        f"description: A named skill used for support skill tests.\n{extra}---\n\n# Helper\n",
        encoding="utf-8",
    )
    return path


def _args(root, **kw):
    base = dict(registry=str(root), skill_id="alice/helper", status=None, name=None, title=None,
                catalog_ref=None, generic_ref=None, suite_components=None, suite_ref=None,
                installation_file=None, origin=None, github_link=None, installable=None,
                support_skill=None, notes=None, no_build=True)
    base.update(kw)
    return SimpleNamespace(**base)


def _meta(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8").split("---", 2)[1])


@pytest.fixture
def events(monkeypatch):
    log = []
    monkeypatch.setattr("gaia_cli.commands.dev.named._get_contributor", lambda: "tester")
    monkeypatch.setattr("gaia_cli.commands.dev.named._run_docs_build", lambda *a, **k: None)
    monkeypatch.setattr("gaia_cli.commands.dev.named.append_skill_event",
                        lambda sid, action, who, details, **k: log.append((sid, action, details)))
    return log


def test_mark_and_clear_keep_rank_and_log_timeline_events(tmp_path, events):
    path = _registry(tmp_path)
    meta_update_named_command(_args(tmp_path, support_skill="true", notes="HOLD-047"))
    meta = _meta(path)
    assert meta["supportSkill"] is True
    assert meta["level"] == "2★"
    assert events[-1][:2] == ("alice/helper", "note")
    assert "can no longer hold Origin in framework-upgrade" in events[-1][2]
    assert events[-1][2].endswith("HOLD-047")

    meta_update_named_command(_args(tmp_path, support_skill="false"))
    meta = _meta(path)
    assert "supportSkill" not in meta
    assert meta["level"] == "2★"
    assert "competes for Origin" in events[-1][2]


def test_repeating_the_current_mark_writes_nothing(tmp_path, events):
    path = _registry(tmp_path, extra="supportSkill: true\n")
    before = path.read_bytes()
    meta_update_named_command(_args(tmp_path, support_skill="true"))
    assert path.read_bytes() == before
    assert events == []


def test_frozen_records_refuse_the_mark_before_writing(tmp_path, events):
    path = _registry(tmp_path, extra="frozen: true\n")
    before = path.read_bytes()
    with pytest.raises(SystemExit):
        meta_update_named_command(_args(tmp_path, support_skill="true"))
    assert path.read_bytes() == before
    assert events == []


def test_written_mark_validates_against_the_bundled_schema(tmp_path, events):
    import jsonschema

    path = _registry(tmp_path)
    meta_update_named_command(_args(tmp_path, support_skill="true"))
    for schemaPath in (ROOT / "registry/schema/namedSkill.schema.json",
                       ROOT / "src/gaia_cli/data/registry/schema/namedSkill.schema.json"):
        schema = json.loads(schemaPath.read_text(encoding="utf-8"))
        # additionalProperties is false, so the key must be declared, and only as a boolean.
        assert schema["additionalProperties"] is False
        jsonschema.validate(_meta(path)["supportSkill"], schema["properties"]["supportSkill"])
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate("true", schema["properties"]["supportSkill"])


def test_both_parsers_accept_the_flag():
    from gaia_cli.impl import get_parser as legacyParser
    from gaia_cli.main import get_parser as liveParser

    for factory in (liveParser, legacyParser):
        built = factory()
        parser = built[0] if isinstance(built, tuple) else built
        args = parser.parse_args(["dev", "update-named", "alice/helper", "--support-skill", "true"])
        assert args.support_skill == "true"
        assert parser.parse_args(["dev", "list", "--named", "--support-skills"]).support_skills


# --------------------------------------------------------------- the reader


def test_list_support_skills_reads_the_named_index(tmp_path, capsys):
    index = tmp_path / "registry" / "named-skills.json"
    index.parent.mkdir(parents=True)
    index.write_text(json.dumps({"buckets": {"g": [
        {"id": "a/x", "name": "X", "level": "2★", "supportSkill": True},
        {"id": "b/y", "name": "Y", "level": "2★"},
    ]}}), encoding="utf-8")
    args = SimpleNamespace(registry=str(tmp_path), named=True, generic=False, support_skills=True,
                           json=True, description=False, level=True, contributor=False,
                           evidence=False, extra=None)
    meta_list_command(args)
    rows = json.loads(capsys.readouterr().out)
    assert [(r["id"], r["supportSkill"]) for r in rows] == [("a/x", True)]


# ----------------------------------------------------------- the calibrate gate


def _gatePool(monkeypatch, support):
    import gaia_cli.trustMagnitude as tmm

    monkeypatch.setattr(tmm, "computeTrustMagnitude", lambda s, *a, **k: 150.0)
    monkeypatch.setattr(tmm, "computeOverallTrustGradeFromSkill", lambda s, *a, **k: "A")
    extra = {"supportSkill": True} if support else {}
    # META.md 2.4 live-usage gate (founder ruling 2026-12-01) satisfied, so only the
    # support/Origin behaviour is under test.
    extra["evidence"] = [{"type": "repo-own", "source": "https://github.com/alice/helper"}]
    skill = _named("alice/helper", "g", "3★", 150.0, "A", **extra)
    return skill, {"alice/helper": skill}


def test_unique_gate_names_the_support_mark_instead_of_asking_for_evidence(monkeypatch):
    from gaia_cli.commands.dev.helpers import DevPreflightError, _preflight_star_gate

    skill, pool = _gatePool(monkeypatch, support=False)
    _preflight_star_gate("alice/helper", skill, "4★", ".", mergedMap=pool, originPool=pool)

    skill, pool = _gatePool(monkeypatch, support=True)
    with pytest.raises(DevPreflightError) as raised:
        _preflight_star_gate("alice/helper", skill, "4★", ".", mergedMap=pool, originPool=pool)
    error = raised.value
    assert "support skill" in error.message
    assert "support skills never hold Origin" in error.message
    assert "Unique 4★+ path is closed" in error.message
    assert "Add the missing evidence" not in error.fix
    assert "Evidence cannot change this" in error.fix
    assert "--support-skill false" in error.fix


def test_a_support_skill_already_at_4_stars_keeps_its_rank_with_a_warning(monkeypatch, capsys):
    from gaia_cli.commands.dev.helpers import _preflight_star_gate

    skill, pool = _gatePool(monkeypatch, support=True)
    skill["level"] = "4★"
    _preflight_star_gate("alice/helper", skill, "4★", ".", mergedMap=pool, originPool=pool)
    err = capsys.readouterr().err
    assert "Re-calibrating at the same level anyway" in err
    assert "support skills never hold Origin" in err


def test_support_skills_filter_implies_named_and_lists_every_status(tmp_path, capsys):
    registry = tmp_path / "registry"
    (registry / "nodes").mkdir(parents=True)
    (registry / "nodes" / "g.json").write_text(json.dumps({"id": "g", "name": "G"}), encoding="utf-8")
    (registry / "named-skills.json").write_text(json.dumps({
        "buckets": {"g": [
            {"id": "a/x", "name": "X", "level": "2★", "status": "named", "supportSkill": True},
            {"id": "b/y", "name": "Y", "level": "2★", "status": "named"},
        ]},
        "awaitingClassification": [
            {"id": "c/z", "name": "Z", "level": "1★", "status": "awakened",
             "genericSkillRef": "g", "supportSkill": True},
            {"id": "d/w", "name": "W", "level": "1★", "status": "awakened", "genericSkillRef": "g"},
        ],
    }), encoding="utf-8")

    def listed(**kw):
        base = dict(registry=str(tmp_path), named=False, generic=False, support_skills=True,
                    json=True, description=False, level=False, contributor=False,
                    evidence=False, extra=None)
        base.update(kw)
        meta_list_command(SimpleNamespace(**base))
        return json.loads(capsys.readouterr().out)

    expected = [("a/x", "named", "g"), ("c/z", "awakened", "g")]
    # Without --named the filter used to fall through to the whole generic catalog.
    for kw in ({}, {"named": True}, {"generic": True}):
        rows = listed(**kw)
        assert [(r["id"], r["status"], r["genericSkillRef"]) for r in rows] == expected, kw
        assert all(r["kind"] == "named" and r["supportSkill"] is True for r in rows)

    meta_list_command(SimpleNamespace(registry=str(tmp_path), named=False, generic=False,
                                      support_skills=True, json=False, description=False,
                                      level=False, contributor=False, evidence=False, extra=None))
    out = capsys.readouterr().out
    assert "/c/z - Z [support skill: never Origin] [awakened]" in out

    # Without the filter, --named keeps listing only the bucketed records.
    rows = listed(named=True, support_skills=False)
    assert [r["id"] for r in rows] == ["a/x", "b/y"]


def test_a_new_named_skill_body_states_the_origin_eligibility_rule(tmp_path):
    from gaia_cli.name import promote_to_named

    skill = {"id": "framework-upgrade", "name": "Helper", "description": "Upgrades a framework in place."}
    text = Path(promote_to_named(skill, "alice", "helper", str(tmp_path))).read_text(encoding="utf-8")
    assert "highest-merit eligible implementation" in text
    assert "not a support skill" in text and "has no Origin" in text


def _suitePool(monkeypatch, *records):
    import gaia_cli.trustMagnitude as tmm

    monkeypatch.setattr(tmm, "computeTrustMagnitude", lambda s, *a, **k: s.get("trustMagnitude", 0.0))
    monkeypatch.setattr(tmm, "computeOverallTrustGradeFromSkill", lambda s, *a, **k: s.get("overallTrustGrade"))
    suite = _named("alice/suite", "suite-g", "4★", 300.0, "S", suiteComponents=["alice/helper", "g2"],
                   evidence=[{"type": "repo-own", "source": "https://github.com/alice/suite"}])
    pool = {r["id"]: r for r in (suite, *records)}
    return suite, pool


def test_suite_ultimate_gate_says_support_components_never_hold_origin(monkeypatch):
    from gaia_cli.commands.dev.helpers import DevPreflightError, _preflight_star_gate

    helper = _named("alice/helper", "g", "3★", 80.0, "B")
    suite, pool = _suitePool(monkeypatch, helper)
    # Unmarked, alice/helper holds Origin in g and the 5★ Ultimate gate passes.
    _preflight_star_gate("alice/suite", suite, "5★", ".", mergedMap=pool, originPool=pool)

    helper["supportSkill"] = True
    with pytest.raises(DevPreflightError) as raised:
        _preflight_star_gate("alice/suite", suite, "5★", ".", mergedMap=pool, originPool=pool)
    error = raised.value
    assert "alice/helper is a support component" in error.message
    assert "support components never hold Origin, so they cannot satisfy this requirement" in error.message
    assert "only a non-support suiteComponent of the proposer that holds its bucket's Origin can" in error.message
    assert "Add the missing evidence" not in error.fix
    assert "Evidence on a support component cannot meet the component-Origin requirement" in error.fix
    assert "--support-skill false" in error.fix


def test_suite_gate_with_a_non_support_candidate_points_at_it(monkeypatch):
    from gaia_cli.commands.dev.helpers import DevPreflightError, _preflight_star_gate

    helper = _named("alice/helper", "g", "3★", 80.0, "B", supportSkill=True)
    # alice's implementation of generic component g2 is not support, but bob outranks it.
    other = _named("alice/other", "g2", "2★", 30.0, "C")
    rival = _named("bob/better", "g2", "3★", 90.0, "B")
    suite, pool = _suitePool(monkeypatch, helper, other, rival)
    with pytest.raises(DevPreflightError) as raised:
        _preflight_star_gate("alice/suite", suite, "5★", ".", mergedMap=pool, originPool=pool)
    error = raised.value
    assert "alice/helper is a support component" in error.message
    assert error.fix.startswith("Support components never count.")
    assert "non-support suiteComponents" in error.fix
