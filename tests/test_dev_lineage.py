"""`gaia dev lineage`: the only writer of a declared repository lineage (#2527 HOLD-037)."""

from __future__ import annotations

import datetime
import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gaia_cli.commands.dev.lineageCmd import lineageCommand, normalizeRepo  # noqa: E402
from gaia_cli import trustMagnitude as tm  # noqa: E402

TODAY = datetime.date.today().isoformat()
# Resolved to "tomorrow" when the test body runs, not when pytest collects the parametrize list: a session that
# collects just before midnight and executes just after would otherwise hold a value that is already "today".
TOMORROW = "<tomorrow at execution time>"
COMPONENTS = ["gsd-build/gsd-ship", "gsd-build/gsd-plan-phase"]


def record(sid, *, extra="", suiteRef=None, components=None):
    lines = [f"id: {sid}", f"name: {sid.split('/')[1]}", f"contributor: {sid.split('/')[0]}",
             "genericSkillRef: some-generic", "status: named", "level: 2★",
             "description: A named skill used for lineage tests."]
    if suiteRef:
        lines.append(f"suiteRef: {suiteRef}")
    if components:
        lines.append("suiteComponents:")
        lines += [f"- {c}" for c in components]
    lines += ["evidence:", "- source: https://github.com/gsd-build/get-shit-done/stargazers",
              "  type: github-stars-own", "  stars: 64113"]
    return "---\n" + "\n".join(lines) + "\n" + extra + "---\n\n# Body\n"


@pytest.fixture
def registry(tmp_path):
    named = tmp_path / "registry" / "named" / "gsd-build"
    named.mkdir(parents=True)
    (named / "get-shit-done.md").write_text(record("gsd-build/get-shit-done", components=COMPONENTS), encoding="utf-8")
    for sid in COMPONENTS:
        (named / f"{sid.split('/')[1]}.md").write_text(record(sid, suiteRef="gsd-build/get-shit-done"), encoding="utf-8")
    schemaDir = tmp_path / "registry" / "schema"
    schemaDir.mkdir()
    shutil.copy(ROOT / "registry/schema/namedSkill.schema.json", schemaDir / "namedSkill.schema.json")
    return tmp_path


def args(root, skill="gsd-build/get-shit-done", **kw):
    base = dict(registry=str(root), skill_id=skill, lineageRepo="https://github.com/open-gsd/gsd-core",
                predecessorRepo="gsd-build/get-shit-done", reachableAt=TODAY,
                reachabilityRef="gh repo view gsd-build/get-shit-done: public, archived",
                removePredecessor=None, approvalRef="CAMPAIGN.md founder rulings 2026-12-01 HOLD-037",
                dryRun=False, no_restamp=True, user="tester")
    base.update(kw)
    return SimpleNamespace(**base)


def meta(root, sid):
    path = root / "registry" / "named" / f"{sid}.md"
    return yaml.safe_load(path.read_text(encoding="utf-8").split("---", 2)[1])


def snapshot(root):
    return {p: p.read_bytes() for p in sorted((root / "registry" / "named").rglob("*.md"))}


def test_normalize_repo_accepts_owner_repo_and_github_urls():
    assert normalizeRepo("open-gsd/gsd-core") == "open-gsd/gsd-core"
    assert normalizeRepo("https://github.com/open-gsd/gsd-core/blob/next/README.md") == "open-gsd/gsd-core"
    assert normalizeRepo("https://github.com/open-gsd/gsd-core.git") == "open-gsd/gsd-core"
    assert normalizeRepo("https://gitlab.com/a/b") is None
    assert normalizeRepo("not a repo") is None


def test_capstone_declaration_reaches_every_component_with_timeline_and_schema(registry):
    import jsonschema

    assert lineageCommand(args(registry)) == 0
    schema = json.loads((ROOT / "registry/schema/namedSkill.schema.json").read_text(encoding="utf-8"))
    for sid in ["gsd-build/get-shit-done", *COMPONENTS]:
        data = meta(registry, sid)
        lineage = data["repositoryLineage"]
        assert lineage["repo"] == "open-gsd/gsd-core"
        assert lineage["predecessors"] == [{
            "repo": "gsd-build/get-shit-done", "reachableAt": TODAY,
            "reachabilityRef": "gh repo view gsd-build/get-shit-done: public, archived"}]
        assert lineage["approvalRef"].endswith("HOLD-037")
        jsonschema.validate(lineage, schema["properties"]["repositoryLineage"])
        event = data["timeline"][-1]
        assert event["action"] == "note" and event["contributor"] == "tester"
        assert event["decisionRef"] == lineage["approvalRef"]
        jsonschema.validate(event, schema["definitions"]["timelineEvent"])
        assert tm.lineageRepositories(data) == {"open-gsd/gsd-core", "gsd-build/get-shit-done"}
    assert "declared on suite capstone" in meta(registry, COMPONENTS[0])["timeline"][-1]["details"]


def test_withdrawing_the_last_predecessor_removes_the_lineage(registry):
    lineageCommand(args(registry))
    lineageCommand(args(registry, lineageRepo=None, predecessorRepo=None,
                        removePredecessor="gsd-build/get-shit-done"))
    for sid in ["gsd-build/get-shit-done", *COMPONENTS]:
        data = meta(registry, sid)
        assert "repositoryLineage" not in data
        assert data["timeline"][-1]["details"].startswith("Withdrew repository lineage predecessor")


def test_dry_run_writes_nothing(registry, capsys):
    before = snapshot(registry)
    assert lineageCommand(args(registry, dryRun=True)) == 0
    assert snapshot(registry) == before
    assert "DRY RUN" in capsys.readouterr().out


@pytest.mark.parametrize("override,needle", [
    ({"approvalRef": "  "}, "--approval-ref is required"),
    ({"reachabilityRef": ""}, "--reachability-ref is required"),
    ({"reachableAt": "2026-13-01"}, "is not a YYYY-MM-DD date"),
    ({"reachableAt": TOMORROW}, "is in the future"),
    ({"reachableAt": (datetime.date.today() - datetime.timedelta(days=31)).isoformat()}, "more than 30 days old"),
    ({"predecessorRepo": "https://github.com/open-gsd/gsd-core"}, "name the same repository"),
    ({"lineageRepo": "not-a-repo"}, "--repo must be"),
    ({"removePredecessor": "gsd-build/get-shit-done"}, "cannot be combined"),
])
def test_preflight_refusals_write_nothing(registry, capsys, override, needle):
    if override.get("reachableAt") == TOMORROW:
        override = {**override, "reachableAt": (datetime.date.today() + datetime.timedelta(days=1)).isoformat()}
    before = snapshot(registry)
    with pytest.raises(SystemExit):
        lineageCommand(args(registry, **override))
    assert snapshot(registry) == before
    assert needle in capsys.readouterr().err


def freezeClock(monkeypatch, day):
    """Pin the date source lineageCmd reads (datetime.date.today) to ``day``."""
    class FrozenDate(datetime.date):
        @classmethod
        def today(cls):
            return day

    monkeypatch.setattr("gaia_cli.commands.dev.lineageCmd.datetime", SimpleNamespace(date=FrozenDate))


def test_future_boundary_survives_a_midnight_crossing(registry, capsys, monkeypatch):
    """Today is accepted and tomorrow refused on whichever day the command runs; a value fixed at collection time
    (the old parametrization) is no longer in the future once the clock has crossed midnight."""
    one = datetime.timedelta(days=1)
    day = datetime.date(2026, 12, 12)
    collectedTomorrow = (day + one).isoformat()  # what the old parametrization captured at collection time
    freezeClock(monkeypatch, day + one)  # the clock crosses midnight before the test executes
    assert lineageCommand(args(registry, dryRun=True, reachableAt=collectedTomorrow)) == 0  # old form: DID NOT RAISE
    capsys.readouterr()
    # Execution-time form: tomorrow (relative to the clock now in force) is still refused ...
    with pytest.raises(SystemExit):
        lineageCommand(args(registry, reachableAt=(day + 2 * one).isoformat()))
    assert "is in the future" in capsys.readouterr().err
    # ... and the boundary holds: the clock's own today is accepted.
    assert lineageCommand(args(registry, dryRun=True, reachableAt=(day + one).isoformat())) == 0


def test_component_targets_are_refused_with_the_capstone_route(registry, capsys):
    before = snapshot(registry)
    with pytest.raises(SystemExit):
        lineageCommand(args(registry, skill="gsd-build/gsd-ship"))
    assert snapshot(registry) == before
    assert "gaia dev lineage gsd-build/get-shit-done" in capsys.readouterr().err


def test_a_frozen_record_in_scope_refuses_the_whole_suite(registry, capsys):
    path = registry / "registry" / "named" / "gsd-build" / "gsd-ship.md"
    path.write_text(record("gsd-build/gsd-ship", suiteRef="gsd-build/get-shit-done", extra="frozen: true\n"),
                    encoding="utf-8")
    before = snapshot(registry)
    with pytest.raises(SystemExit):
        lineageCommand(args(registry))
    assert snapshot(registry) == before
    assert "Frozen record(s) in scope: gsd-build/gsd-ship" in capsys.readouterr().err


def test_one_lineage_per_record_and_no_duplicate_predecessor(registry, capsys):
    lineageCommand(args(registry))
    before = snapshot(registry)
    with pytest.raises(SystemExit):
        lineageCommand(args(registry))
    assert "already declares predecessor" in capsys.readouterr().err
    with pytest.raises(SystemExit):
        lineageCommand(args(registry, lineageRepo="someone/else", predecessorRepo="gsd-build/old"))
    assert "one lineage per record" in capsys.readouterr().err
    assert snapshot(registry) == before


def test_a_second_predecessor_appends(registry):
    lineageCommand(args(registry))
    lineageCommand(args(registry, predecessorRepo="glittercowboy/get-shit-done"))
    repos = [p["repo"] for p in meta(registry, "gsd-build/get-shit-done")["repositoryLineage"]["predecessors"]]
    assert repos == ["gsd-build/get-shit-done", "glittercowboy/get-shit-done"]


def test_dispatcher_gates_lineage_as_a_mutating_command():
    import inspect
    from gaia_cli.commands.dev import DevCommand

    assert '"lineage",' in inspect.getsource(DevCommand.execute)


def test_end_to_end_through_the_cli_with_restamp(registry, monkeypatch):
    """The real dispatcher: operator gate, canonical lock, write, and the event-driven restamp."""
    monkeypatch.setenv("GAIA_OPERATOR_OVERRIDE", "1")
    monkeypatch.setattr(sys, "argv", [
        "gaia", "--registry", str(registry), "dev", "lineage", "gsd-build/get-shit-done",
        "--repo", "open-gsd/gsd-core", "--predecessor", "gsd-build/get-shit-done",
        "--reachable-at", TODAY, "--reachability-ref", "receipt", "--approval-ref", "HOLD-037",
        "--user", "tester",
    ])
    from gaia_cli.main import main

    try:
        main()
    except SystemExit as exc:
        assert exc.code in (0, None)
    for sid in ["gsd-build/get-shit-done", *COMPONENTS]:
        assert meta(registry, sid)["repositoryLineage"]["repo"] == "open-gsd/gsd-core"


def test_a_capstone_listed_in_its_own_manifest_standalones_is_not_a_component(registry):
    """registry/suites/remotion-dev/remotion-best-practices.json shape (review finding)."""
    manifest = registry / "registry" / "suites" / "gsd-build" / "get-shit-done.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({
        "id": "gsd-build/get-shit-done", "capstone": "gsd-build/get-shit-done", "suites": [],
        "standalones": ["gsd-build/get-shit-done", *COMPONENTS],
    }), encoding="utf-8")
    assert lineageCommand(args(registry)) == 0
    for sid in ["gsd-build/get-shit-done", *COMPONENTS]:
        assert meta(registry, sid)["repositoryLineage"]["repo"] == "open-gsd/gsd-core"
    # The capstone still writes one event on itself, not a second one as its own component.
    events = [e for e in meta(registry, "gsd-build/get-shit-done")["timeline"] if e.get("decisionRef")]
    assert len(events) == 1
    # A real member of that manifest is still refused as a direct target.
    with pytest.raises(SystemExit):
        lineageCommand(args(registry, skill="gsd-build/gsd-ship", predecessorRepo="gsd-build/older"))


# ----------------------------------------------- review round 2 (#2601, L1, L2)

CAPSTONE = "gsd-build/get-shit-done"


def writeRecord(root, sid, **kw):
    path = root / "registry" / "named" / f"{sid}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(record(sid, **kw), encoding="utf-8")


def writeManifest(root, members):
    manifest = root / "registry" / "suites" / "gsd-build" / "get-shit-done.json"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps({"id": CAPSTONE, "capstone": CAPSTONE, "suites": [],
                                    "standalones": list(members)}), encoding="utf-8")


def test_a_capstone_whose_suiteref_is_itself_is_not_a_component(registry):
    """registry/named/t3dotgg/tstack.md shape: suiteRef equals the capstone's own id."""
    writeRecord(registry, CAPSTONE, components=COMPONENTS, suiteRef=CAPSTONE)
    assert lineageCommand(args(registry)) == 0
    for sid in [CAPSTONE, *COMPONENTS]:
        assert meta(registry, sid)["repositoryLineage"]["repo"] == "open-gsd/gsd-core"


def test_a_capstone_inside_a_different_suite_is_still_refused(registry, capsys):
    writeRecord(registry, CAPSTONE, components=COMPONENTS, suiteRef="gsd-build/umbrella")
    before = snapshot(registry)
    with pytest.raises(SystemExit):
        lineageCommand(args(registry))
    assert snapshot(registry) == before
    assert "is a component of suite 'gsd-build/umbrella'" in capsys.readouterr().err


def lineaged(root, sids):
    return all(meta(root, sid).get("repositoryLineage", {}).get("repo") == "open-gsd/gsd-core" for sid in sids)


def test_a_component_known_only_by_suiteref_propagates_with_a_note(registry, capsys):
    """addy-osmani/idea-refine shape: suiteRef points at the capstone, which does not list it."""
    writeRecord(registry, "gsd-build/gsd-extra", suiteRef=CAPSTONE)
    assert lineageCommand(args(registry)) == 0
    assert lineaged(registry, [CAPSTONE, *COMPONENTS, "gsd-build/gsd-extra"])
    err = capsys.readouterr().err
    assert "gsd-build/gsd-extra (missing from suiteComponents)" in err
    assert f"gaia dev update-named {CAPSTONE} --suite-components" in err


def test_a_manifest_member_missing_elsewhere_propagates_with_a_note(registry, capsys):
    writeManifest(registry, [*COMPONENTS, "gsd-build/gsd-extra"])
    writeRecord(registry, "gsd-build/gsd-extra")
    assert lineageCommand(args(registry)) == 0
    assert lineaged(registry, [CAPSTONE, *COMPONENTS, "gsd-build/gsd-extra"])
    assert "gsd-build/gsd-extra (missing from suiteComponents, suiteRef)" in capsys.readouterr().err


def test_a_listed_component_without_its_suiteref_propagates_with_a_note(registry, capsys):
    writeRecord(registry, COMPONENTS[0])
    assert lineageCommand(args(registry)) == 0
    assert lineaged(registry, [CAPSTONE, *COMPONENTS])
    assert f"{COMPONENTS[0]} (missing from suiteRef)" in capsys.readouterr().err


def test_a_member_whose_suiteref_names_another_suite_refuses(registry, capsys):
    """A genuine contradiction: listed by this capstone, but its suiteRef claims a different suite."""
    writeRecord(registry, COMPONENTS[0], suiteRef="gsd-build/other-suite")
    before = snapshot(registry)
    with pytest.raises(SystemExit):
        lineageCommand(args(registry))
    assert snapshot(registry) == before
    assert f"Component '{COMPONENTS[0]}' has suiteRef 'gsd-build/other-suite'" in capsys.readouterr().err


def test_unreadable_frontmatter_is_reported_by_the_topology_scan(registry):
    """An unreadable record leaves the topology unknown; checkScope refuses on this list."""
    from gaia_cli.commands.dev.lineageCmd import suiteTopology

    bad = registry / "registry" / "named" / "gsd-build" / "broken.md"
    bad.write_text("---\nid: [unclosed\n---\n", encoding="utf-8")
    *_sources, unreadable = suiteTopology(str(registry), registry / "registry" / "named", CAPSTONE,
                                          meta(registry, CAPSTONE))
    assert unreadable == [str(bad)]


def test_consistent_sources_propagate_to_every_component(registry):
    extra = "gsd-build/gsd-extra"
    writeRecord(registry, CAPSTONE, components=[*COMPONENTS, extra])
    writeRecord(registry, extra, suiteRef=CAPSTONE)
    writeManifest(registry, [CAPSTONE, *COMPONENTS, extra])
    assert lineageCommand(args(registry)) == 0
    for sid in [CAPSTONE, *COMPONENTS, extra]:
        assert meta(registry, sid)["repositoryLineage"]["repo"] == "open-gsd/gsd-core"
