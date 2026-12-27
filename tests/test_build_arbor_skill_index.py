"""Tree-owned retrieval index: contract, drift gate, plan command, no invented facts."""

from __future__ import annotations

import copy
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest
from jsonschema import Draft7Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from gaia_cli.arborSkillIndex import expansionFingerprint  # noqa: E402


def loadBuilder():
    spec = importlib.util.spec_from_file_location(
        "buildArborSkillIndex", ROOT / "scripts" / "buildArborSkillIndex.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


builder = loadBuilder()
SCHEMA = json.loads((ROOT / "registry/arbor/contracts/skill-index.schema.json").read_text("utf-8"))
COMMITTED = json.loads((ROOT / "docs/graph/arbor/skill-index.json").read_text("utf-8"))


def sampleSkill(skillId: str, day: str = "2026-11-02", **extra) -> dict:
    return {"id": skillId, "contributor": skillId.split("/")[0],
            "name": skillId.split("/")[1].title(),
            "description": f"Does {skillId} things", "updatedAt": day, **extra}


def sampleProjection() -> dict:
    return {
        "buckets": {"testing": [sampleSkill("a/one", tags=["ci"], evidence=["noise"]),
                                sampleSkill("a/two", day="2026-11-05")]},
        "awaitingClassification": [sampleSkill("b/three")],
    }


def indexValidator() -> Draft7Validator:
    return Draft7Validator(SCHEMA, format_checker=FormatChecker())


@pytest.fixture
def repo(tmp_path, monkeypatch):
    shutil.copytree(ROOT / "registry/arbor/contracts", tmp_path / "registry/arbor/contracts")
    (tmp_path / "registry/arbor/retrieval").mkdir(parents=True)
    (tmp_path / "registry/arbor/identity").mkdir()
    (tmp_path / "registry/arbor/identity/skill-files.json").write_text(
        json.dumps({"schema": "gaia.arbor-skill-files/v1", "skills": {}}), encoding="utf-8")
    projection = tmp_path / "registry" / "named-skills.json"
    projection.write_text(json.dumps(sampleProjection()), encoding="utf-8")
    expansions = {}
    for skill in sampleProjection()["buckets"]["testing"]:
        expansions[skill["id"]] = {"expansions": ["a phrase"], "expandedBy": "test/0.0.0",
                                   "expandedFrom": expansionFingerprint(skill)}
    (tmp_path / "registry/arbor/retrieval/expansions.json").write_text(
        json.dumps(expansions), encoding="utf-8")
    for skillId in ("a/one", "a/two", "b/three"):
        canonical = tmp_path / "registry" / "named" / f"{skillId}.md"
        canonical.parent.mkdir(parents=True, exist_ok=True)
        canonical.write_bytes(f"# {skillId}\n".encode())
    monkeypatch.setattr(builder, "ROOT", tmp_path)

    def standIn(root, out):  # the fixture file plays the freshly generated projection
        out.write_bytes((root / "registry" / "named-skills.json").read_bytes())

    monkeypatch.setattr(builder, "generateCandidate", standIn)
    return tmp_path


def test_committed_artifact_satisfies_contract_and_omits_unowned_facts():
    indexValidator().validate(COMMITTED)
    assert COMMITTED["schema"] == "gaia.skill-index/v2"
    assert "floor" not in COMMITTED["stats"] and "floorCalibration" not in COMMITTED["stats"]
    for doc in COMMITTED["docs"]:
        assert "invocation" not in doc
        if doc["retrieval"].get("stale"):
            assert doc["retrieval"]["expansions"] == [] and doc["retrieval"]["terms"] == []
    assert COMMITTED["stats"]["staleExpansions"] == sum(
        bool(doc["retrieval"].get("stale")) for doc in COMMITTED["docs"])


def test_contract_is_closed_to_unknown_fields():
    for mutate in (
        lambda d: d.update(extra=1),
        lambda d: d["stats"].update(floor=0.3),
        lambda d: d["stats"].update(floorCalibration={}),
        lambda d: d["docs"][0].update(invocation="any"),
        lambda d: d["docs"][0]["trust"].update(extra=1),
        lambda d: d["docs"][0]["retrieval"].update(extra=1),
        lambda d: d["docs"][0]["links"].update(installable=False),
        lambda d: d["builder"].update(extra=1),
    ):
        broken = copy.deepcopy(COMMITTED)
        mutate(broken)
        assert not indexValidator().is_valid(broken)


def test_stale_expansion_cannot_carry_terms_under_the_contract():
    # The committed index may hold no stale doc (A4 cleaned both), so make one
    # from an expanded doc in the shape the builder publishes for stale rows.
    staled = copy.deepcopy(COMMITTED)
    doc = next(d for d in staled["docs"] if d["retrieval"].get("expandedBy"))
    doc["retrieval"].update(expansions=[], terms=[], stale=True)
    assert indexValidator().is_valid(staled)
    doc["retrieval"]["terms"] = ["leaked"]
    assert not indexValidator().is_valid(staled)


def test_build_is_deterministic_and_check_detects_drift(repo, capsys):
    assert builder.main(["check"]) == 1  # nothing published yet
    assert builder.main(["build"]) == 0
    artifact = repo / "docs/graph/arbor/skill-index.json"
    first = artifact.read_bytes()
    assert builder.main(["check"]) == 0
    assert builder.main(["build"]) == 0 and artifact.read_bytes() == first
    artifact.write_bytes(first.replace(b'"docs": 3', b'"docs": 4'))
    assert builder.main(["check"]) == 1
    index = json.loads(first)
    assert index["stats"]["docs"] == 3 and index["generatedAt"] == "2026-11-05T00:00:00.000Z"
    assert all("invocation" not in doc for doc in index["docs"])
    assert index["sourceRevision"] == index["sourceDigest"]


def test_revision_ignores_unconsumed_fields_but_follows_consumed_ones(repo):
    base = builder.expectedSkillIndexBytes(repo, repo / "registry/named-skills.json")
    noisy = sampleProjection()
    noisy["buckets"]["testing"][0]["evidence"] = ["other noise"]
    noisy["buckets"]["testing"][0]["links"] = {"other": "x"}
    path = repo / "noisy.json"
    path.write_text(json.dumps(noisy), encoding="utf-8")
    assert builder.expectedSkillIndexBytes(repo, path) == base
    noisy["buckets"]["testing"][0]["description"] = "Changed text"
    path.write_text(json.dumps(noisy), encoding="utf-8")
    changed = json.loads(builder.expectedSkillIndexBytes(repo, path))
    assert changed["sourceDigest"] != json.loads(base)["sourceDigest"]
    # The old expansion no longer matches its source text: published unenriched.
    one = next(d for d in changed["docs"] if d["id"] == "a/one")
    assert one["retrieval"]["stale"] is True
    assert one["retrieval"]["expansions"] == [] and one["retrieval"]["terms"] == []


def test_plan_reports_missing_stale_current_and_orphaned(repo):
    projection = sampleProjection()
    projection["buckets"]["testing"][0]["description"] = "Changed text"
    projection["awaitingClassification"].append(sampleSkill("c/four"))
    expansions = json.loads((repo / "registry/arbor/retrieval/expansions.json").read_text("utf-8"))
    expansions["gone/skill"] = expansions["a/two"]
    plan = builder.expansionPlan(projection, expansions)
    assert plan["counts"] == {"corpus": 4, "current": 1, "missing": 2, "stale": 1, "orphaned": 1}
    assert [row["id"] for row in plan["stale"]] == ["a/one"]
    assert plan["stale"][0]["expandedFrom"] != plan["stale"][0]["fingerprint"]
    assert [row["id"] for row in plan["missing"]] == ["b/three", "c/four"]
    assert plan["orphaned"] == ["gone/skill"]


def test_plan_cli_is_offline_and_changes_nothing(repo, capsys, monkeypatch):
    import socket

    def noNetwork(*args, **kwargs):
        raise AssertionError("network access attempted")

    monkeypatch.setattr(socket, "socket", noNetwork)
    monkeypatch.setattr(socket, "create_connection", noNetwork)
    (repo / "docs/graph/arbor").mkdir(parents=True)
    (repo / "docs/graph/arbor/skill-index.json").write_text("keep", encoding="utf-8")

    def snapshot():
        return {str(p.relative_to(repo)): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in repo.rglob("*") if p.is_file()}

    before = snapshot()
    assert builder.main(["plan"]) == 0
    captured = capsys.readouterr()
    plan = json.loads(captured.out)
    assert plan["counts"]["missing"] == 1
    assert plan["input"] == builder.GENERATED_LABEL
    assert f"Input: {builder.GENERATED_LABEL}" in captured.err
    assert snapshot() == before


@pytest.mark.parametrize("mode", ["build", "check", "plan"])
def test_standalone_commands_use_a_fresh_candidate_not_a_stale_class_p(repo, capsys, monkeypatch, mode):
    # A deleted record leaves no newer file for an mtime comparison to find, so the
    # cache is never trusted: the candidate is regenerated from registry/named.
    stale = sampleProjection()
    stale["awaitingClassification"].append(sampleSkill("gone/deleted"))
    (repo / "registry" / "named-skills.json").write_text(json.dumps(stale), encoding="utf-8")
    fresh = json.dumps(sampleProjection())

    def generate(root, out):
        out.write_text(fresh, encoding="utf-8")

    monkeypatch.setattr(builder, "generateCandidate", generate)
    if mode == "check":
        assert builder.main(["build"]) == 0
        capsys.readouterr()
    assert builder.main([mode]) == 0
    captured = capsys.readouterr()
    assert f"Input: {builder.GENERATED_LABEL}" in captured.err
    assert "gone/deleted" not in captured.out
    artifact = repo / "docs/graph/arbor/skill-index.json"
    if mode == "build":
        assert "gone/deleted" not in artifact.read_text(encoding="utf-8")


def test_generator_failure_is_reported_not_swallowed(repo, capsys, monkeypatch):
    def broken(root, out):
        raise ValueError("generateNamedIndex.py failed: boom")

    monkeypatch.setattr(builder, "generateCandidate", broken)
    assert builder.main(["build"]) == 1
    assert "boom" in capsys.readouterr().err
    assert not (repo / "docs/graph/arbor/skill-index.json").exists()


def test_explicit_projection_skips_the_generator_and_is_reported(repo, capsys, monkeypatch):
    def forbidden(root, out):
        raise AssertionError("generator must not run")

    monkeypatch.setattr(builder, "generateCandidate", forbidden)
    explicit = repo / "explicit.json"
    explicit.write_text(json.dumps(sampleProjection()), encoding="utf-8")
    assert builder.main(["build", "--projection", str(explicit)]) == 0
    assert f"Input: {explicit}" in capsys.readouterr().err


def test_malformed_projection_fails_closed(repo, capsys):
    bad = sampleProjection()
    del bad["buckets"]["testing"][0]["updatedAt"]
    (repo / "registry/named-skills.json").write_text(json.dumps(bad), encoding="utf-8")
    assert builder.main(["build"]) == 1
    assert not (repo / "docs/graph/arbor/skill-index.json").exists()
    assert "updatedAt" in capsys.readouterr().err


@pytest.mark.parametrize("path", ["scripts/buildArborSkillIndex.py", "src/gaia_cli/arborSkillIndex.py"])
def test_builder_makes_no_network_or_model_call(path):
    source = (ROOT / path).read_text("utf-8")
    needles = ["urllib", "requests", "http.client", "socket", "anthropic", "openai"]
    if path.startswith("src/"):  # the pure builder; the script runs the Tree's local generator
        needles.append("subprocess")
    for needle in needles:
        assert needle not in source


def test_future_dated_records_are_named_and_flagged(repo, capsys):
    future = sampleProjection()
    future["buckets"]["testing"][1]["updatedAt"] = "2999-01-01"
    assert builder.futureDatedSkills(future, latestDay=date(2026, 11, 22)) == ["a/two (updatedAt 2999-01-01)"]
    assert builder.futureDatedSkills(sampleProjection(), latestDay=date(2026, 11, 22)) == []
    (repo / "registry/named-skills.json").write_text(json.dumps(future), encoding="utf-8")
    assert builder.main(["build"]) == 0  # warns, still builds
    assert "a/two" in capsys.readouterr().err
    assert builder.main(["check"]) == 1  # a check fails and names the skill
    assert "a/two" in capsys.readouterr().err



# The calendar day turns over first at UTC+14: 10:00Z is midnight there.
BEFORE_TURNOVER = datetime(2026, 11, 24, 9, 59, 59, tzinfo=timezone.utc)
AT_TURNOVER = datetime(2026, 11, 24, 10, 0, tzinfo=timezone.utc)


def test_latest_calendar_day_is_the_furthest_ahead_time_zone():
    assert builder.latestCalendarDay(BEFORE_TURNOVER) == date(2026, 11, 24)
    assert builder.latestCalendarDay(AT_TURNOVER) == date(2026, 11, 25)
    assert builder.latestCalendarDay(datetime(2026, 11, 24, 23, 59, tzinfo=timezone.utc)) == date(2026, 11, 25)
    with pytest.raises(ValueError):
        builder.latestCalendarDay(datetime(2026, 11, 24, 12))  # naive: ambiguous


@pytest.mark.parametrize("clock, day, flagged", [
    (AT_TURNOVER, "2026-11-25", False),       # UTC+14's date: a curator there wrote it today
    (AT_TURNOVER, "2026-11-26", True),        # later than every time zone
    (BEFORE_TURNOVER, "2026-11-24", False),
    (BEFORE_TURNOVER, "2026-11-25", True),    # no time zone has reached it yet
])
def test_future_date_edges_follow_the_latest_time_zone(repo, capsys, monkeypatch, clock, day, flagged):
    real = builder.latestCalendarDay
    monkeypatch.setattr(builder, "latestCalendarDay", lambda now=None: real(clock))
    projection = sampleProjection()
    projection["buckets"]["testing"][1]["updatedAt"] = day
    assert builder.futureDatedSkills(projection) == ([f"a/two (updatedAt {day})"] if flagged else [])
    (repo / "registry/named-skills.json").write_text(json.dumps(projection), encoding="utf-8")
    assert builder.main(["build"]) == 0
    capsys.readouterr()
    assert builder.main(["check"]) == (1 if flagged else 0)
    assert ("future-dated" in capsys.readouterr().err) is flagged


def test_a_curator_east_of_utc_is_not_flagged_for_their_own_local_date(monkeypatch):
    # What `gaia dev calibrate` writes in UTC+13 just after local midnight.
    clock = datetime(2026, 11, 24, 11, 30, tzinfo=timezone.utc)
    local = (clock + timedelta(hours=13)).date().isoformat()
    assert local == "2026-11-25" and clock.date().isoformat() == "2026-11-24"
    real = builder.latestCalendarDay
    monkeypatch.setattr(builder, "latestCalendarDay", lambda now=None: real(clock))
    projection = sampleProjection()
    projection["buckets"]["testing"][0]["updatedAt"] = local
    assert builder.futureDatedSkills(projection) == []


@pytest.mark.parametrize("bad", ["2026-13-01", "24/11/2026", "2026-11-1", None])
def test_a_malformed_date_names_its_skill_before_the_future_check(repo, capsys, bad):
    projection = sampleProjection()
    projection["awaitingClassification"][0]["updatedAt"] = bad
    with pytest.raises(ValueError, match="b/three"):
        builder.futureDatedSkills(projection)
    (repo / "registry/named-skills.json").write_text(json.dumps(projection), encoding="utf-8")
    for mode in ("build", "check"):
        assert builder.main([mode]) == 1
        assert "b/three: expected a declared updatedAt" in capsys.readouterr().err


def test_standalone_reports_a_directory_at_the_index_path(repo, capsys):
    index = repo / "docs/graph/arbor/skill-index.json"
    index.mkdir(parents=True)
    assert builder.main(["check"]) == 1
    err = capsys.readouterr().err
    assert "not a regular file" in err and "Is a directory" not in err
    assert builder.main(["build"]) == 1
    assert "not a regular file" in capsys.readouterr().err
    assert index.is_dir()


def test_standalone_build_stages_a_sibling_file_and_cleans_up_on_failure(repo, monkeypatch):
    assert builder.main(["build"]) == 0
    index = repo / "docs/graph/arbor/skill-index.json"
    before = index.read_bytes()
    projection = json.loads((repo / "registry/named-skills.json").read_text("utf-8"))
    projection["awaitingClassification"][0]["description"] = "Changed fixture text"
    (repo / "registry/named-skills.json").write_text(json.dumps(projection), encoding="utf-8")
    staged = []

    def failingReplace(source, target):
        staged.append(Path(source))
        raise OSError("simulated rename failure")

    monkeypatch.setattr(builder.os, "replace", failingReplace)
    assert builder.main(["build"]) == 1
    assert staged and staged[0].parent == index.parent and staged[0].name.startswith(builder.STAGING_PREFIX)
    assert index.read_bytes() == before
    assert sorted(path.name for path in index.parent.iterdir()) == ["identity.json", "skill-index.json"]

BLOCK_NETWORK = '''
import socket

def blockedCall(*args, **kwargs):
    raise OSError("network access blocked by the test")

socket.socket.connect = blockedCall
socket.socket.connect_ex = blockedCall
socket.create_connection = blockedCall
socket.getaddrinfo = blockedCall

# Chain to any sitecustomize this shim shadows (environments configure site paths there).
import os
here = os.path.dirname(os.path.abspath(__file__))
import sys
for entry in sys.path:
    candidate = os.path.join(entry or ".", "sitecustomize.py")
    if os.path.abspath(entry or ".") != here and os.path.isfile(candidate):
        exec(compile(open(candidate).read(), candidate, "exec"), {"__name__": "sitecustomize", "__file__": candidate})
        break
'''


def networkBlockedEnv(tmp_path):
    """Environment whose Python processes (and their children) cannot open a socket."""
    shim = tmp_path / "shim"
    shim.mkdir()
    (shim / "sitecustomize.py").write_text(BLOCK_NETWORK, encoding="utf-8")
    return {**os.environ, "PYTHONPATH": os.pathsep.join(
        [str(shim)] + [p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p])}


def test_the_network_block_is_inherited_by_subprocesses(tmp_path):
    probe = [sys.executable, "-c", "import socket; socket.create_connection(('127.0.0.1', 9))"]
    result = subprocess.run(probe, capture_output=True, text=True, env=networkBlockedEnv(tmp_path))
    assert result.returncode != 0 and "blocked by the test" in result.stderr


@pytest.mark.skipif(not (ROOT / "registry" / "gaia.json").is_file(),
                    reason="needs the assembled registry/gaia.json (CI builds it first)")
@pytest.mark.timeout(180)
def test_real_plan_runs_offline_through_the_real_generator_and_changes_nothing(tmp_path):
    # Real CLI, real generateNamedIndex.py subprocess, every socket call failing in
    # both processes. Class P and the committed artifacts must stay byte-identical.
    watched = [ROOT / "docs/graph/arbor", ROOT / "registry/named-skills.json",
               ROOT / "docs/graph/named/index.json"]

    def snapshot():
        files = [f for w in watched for f in ([w] if w.is_file() else sorted(w.rglob("*"))) if f.is_file()]
        return {str(f.relative_to(ROOT)): (f.read_bytes(), f.stat().st_mtime_ns) for f in files}

    status = lambda: subprocess.run(["git", "status", "--porcelain", "--", "registry", "docs", "skill-trees"],
                                    cwd=ROOT, capture_output=True, text=True).stdout
    before, tracked = snapshot(), status()
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / "buildArborSkillIndex.py"), "plan"],
                            cwd=ROOT, capture_output=True, text=True, env=networkBlockedEnv(tmp_path))
    assert result.returncode == 0, result.stderr
    assert "blocked by the test" not in result.stderr
    plan = json.loads(result.stdout)
    assert plan["input"] == builder.GENERATED_LABEL and plan["counts"]["corpus"] > 0
    assert snapshot() == before and status() == tracked


def test_the_named_generator_makes_no_network_or_model_call():
    source = (ROOT / "scripts" / "generateNamedIndex.py").read_text("utf-8")
    for needle in ("urllib", "requests", "http.client", "socket", "anthropic", "openai"):
        assert needle not in source
