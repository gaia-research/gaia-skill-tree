"""`gaia dev rename` for re-attribution, suites, display names, notes and TM stamps (#2592)."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from tests.authindex import writeBootstrapIndex
from gaia_cli.commands.dev.helpers import DevPreflightError
from gaia_cli.commands.dev.rename import meta_rename_command
from gaia_cli.commands.dev.renamePlan import (
    NamedRenamePlan,
    RecordPlan,
    preflightSchemas,
)
from gaia_cli.commands.dev.renameSurfaces import replaceIdRefs
from gaia_cli.registryMaps import buildMergedSkillMap
from gaia_cli.trustMagnitude import (
    computeOverallTrustGradeFromSkill,
    computeTrustMagnitude,
    computeTrustMagnitudeInputHash,
)

pytestmark = [pytest.mark.integration]

# Evidence on a repository no suite owner matches: its score does not depend on
# the skill's id or suiteRef, so a rename leaves its Trust Magnitude unchanged.
NEUTRALEVIDENCE = [
    {"type": "repo-own", "source": "https://github.com/upstream/kit-tools", "grade": "B",
     "commits": 900, "contributors": 40},
    {"type": "github-stars-own", "source": "https://github.com/upstream/kit-tools/stargazers",
     "grade": "B", "stars": 20000},
]
# Evidence on the suite owner's own repository: the suite-component cap applies
# only while the suiteRef owner matches it, so a cross-namespace move lifts TM.
OWNEREVIDENCE = [
    {"type": "repo-own", "source": "https://github.com/acme/kit", "grade": "B",
     "commits": 900, "contributors": 40},
    {"type": "github-stars-own", "source": "https://github.com/acme/kit", "grade": "B", "stars": 20000},
]


@pytest.fixture(autouse=True)
def quietActors(monkeypatch):
    monkeypatch.setattr("gaia_cli.commands.dev.rename._get_contributor", lambda: "tester")
    monkeypatch.setattr("gaia_cli.commands.dev.rename._run_docs_build", lambda *a, **kw: None)
    monkeypatch.setattr("gaia_cli.commands.dev.calibrate._get_contributor", lambda: "tester")


def registryRoot(tmp_path: Path) -> Path:
    (tmp_path / "registry" / "named").mkdir(parents=True, exist_ok=True)
    writeBootstrapIndex(tmp_path)
    return tmp_path


def writeNamed(root: Path, skillId: str, *, body: str = "", **fields) -> Path:
    contributor, slug = skillId.split("/", 1)
    meta = {
        "id": skillId,
        "name": fields.pop("name", slug.replace("-", " ").title()),
        "contributor": contributor,
        "status": "named",
        "level": fields.pop("level", "2★"),
        "description": f"Description of {skillId} for tests.",
        "createdAt": "2026-06-01",
        "updatedAt": "2026-06-01",
        "timeline": [],
        **fields,
    }
    path = root / "registry" / "named" / contributor / f"{slug}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("---\n" + yaml.safe_dump(meta, sort_keys=False, allow_unicode=True) + "---\n" + body,
                    encoding="utf-8")
    return path


def stampAll(root: Path) -> None:
    """Write a current stamp on every named record, the way calibrate does."""
    skillMap = buildMergedSkillMap(str(root))
    for path in (root / "registry" / "named").rglob("*.md"):
        meta = frontmatter(path)
        meta["trustMagnitude"] = round(computeTrustMagnitude(meta, skillMap), 2)
        meta["overallTrustGrade"] = computeOverallTrustGradeFromSkill(meta, skillMap)
        meta["trustMagnitudeInputHash"] = computeTrustMagnitudeInputHash(meta)
        body = path.read_text(encoding="utf-8").split("---", 2)[2]
        path.write_text("---\n" + yaml.safe_dump(meta, sort_keys=False, allow_unicode=True) + "---" + body,
                        encoding="utf-8")


def frontmatter(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8").split("---", 2)[1])


def namedPath(root: Path, skillId: str) -> Path:
    contributor, slug = skillId.split("/", 1)
    return root / "registry" / "named" / contributor / f"{slug}.md"


def args(root: Path, oldId: str, newId: str, **kw) -> SimpleNamespace:
    return SimpleNamespace(registry=str(root), old_id=oldId, new_id=newId, no_build=True, **kw)


def snapshot(root: Path) -> dict[str, str]:
    return {
        str(p.relative_to(root)): p.read_text(encoding="utf-8")
        for p in sorted(root.rglob("*")) if p.is_file()
    }


def registryState(root: Path) -> dict[str, str]:
    """Every file except the canonical writers' operational lock state (.gaia/canonical-transactions/)."""
    return {k: v for k, v in snapshot(root).items() if not k.startswith(".gaia/canonical-transactions/")}


def refuses(root: Path, capsys, renameArgs, needle: str) -> str:
    before = registryState(root)
    with pytest.raises(SystemExit) as exc:
        meta_rename_command(renameArgs)
    assert exc.value.code != 0
    assert registryState(root) == before, "a refused rename must write nothing"
    err = capsys.readouterr().err
    assert needle in err
    return err


def suiteRegistry(tmp_path: Path, evidence=NEUTRALEVIDENCE, *, stamp: bool = True) -> Path:
    root = registryRoot(tmp_path)
    writeNamed(root, "acme/kit", level="3★", title="Kit",
               suiteComponents=["acme/kit-a", "acme/kit-b"], evidence=list(evidence),
               body="\n## Installation\n\n`gaia install acme/kit`\n\n- `acme/kit-a`\n- `acme/kit-b`\n")
    for slug in ("kit-a", "kit-b"):
        writeNamed(root, f"acme/{slug}", suiteRef="acme/kit", evidence=list(evidence),
                   body=f"\n## Installation\n\n`gaia install acme/{slug}`\n")
    manifest = root / "registry" / "suites" / "acme" / "kit.json"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps({
        "id": "acme/kit", "name": "Kit", "contributor": "acme", "description": "Kit suite.",
        "version": "1.0.0", "capstone": "acme/kit", "suites": [],
        "standalones": ["acme/kit-a", "acme/kit-b"], "createdAt": "2026-06-01", "updatedAt": "2026-06-01",
    }, indent=2) + "\n", encoding="utf-8")
    if stamp:
        stampAll(root)
    return root


# ---------------------------------------------------------------------------
# 1. contributor follows the namespace
# ---------------------------------------------------------------------------


def test_cross_namespace_rename_rewrites_contributor(tmp_path):
    root = registryRoot(tmp_path)
    writeNamed(root, "alice/x-tool")

    meta_rename_command(args(root, "alice/x-tool", "bob/x-tool"))

    meta = frontmatter(namedPath(root, "bob/x-tool"))
    assert meta["id"] == "bob/x-tool"
    assert meta["contributor"] == "bob"
    assert not namedPath(root, "alice/x-tool").exists()
    assert not (root / "registry" / "named" / "alice").exists(), "the emptied contributor dir is removed"


def test_same_namespace_rename_keeps_contributor(tmp_path):
    root = registryRoot(tmp_path)
    writeNamed(root, "jpoutrin/create-plugin")

    meta_rename_command(args(root, "jpoutrin/create-plugin", "jpoutrin/product-forge"))

    meta = frontmatter(namedPath(root, "jpoutrin/product-forge"))
    assert meta["contributor"] == "jpoutrin"
    assert meta["id"] == "jpoutrin/product-forge"


# ---------------------------------------------------------------------------
# 3. display name
# ---------------------------------------------------------------------------


def test_slug_change_follows_the_slug_by_default(tmp_path):
    root = registryRoot(tmp_path)
    writeNamed(root, "jpoutrin/create-plugin", title="Create Plugin")

    meta_rename_command(args(root, "jpoutrin/create-plugin", "jpoutrin/product-forge"))

    meta = frontmatter(namedPath(root, "jpoutrin/product-forge"))
    assert (meta["name"], meta["title"]) == ("Product Forge", "Product Forge")


def test_keep_name_preserves_name_and_title(tmp_path):
    root = registryRoot(tmp_path)
    writeNamed(root, "trailhq/graft", name="graft", title="Graft")

    meta_rename_command(args(root, "trailhq/graft", "trailhq/trail-code", keep_name=True))

    meta = frontmatter(namedPath(root, "trailhq/trail-code"))
    assert (meta["name"], meta["title"]) == ("graft", "Graft")


def test_same_slug_cross_namespace_never_changes_display_name(tmp_path):
    """Even a name that mirrors the raw slug is not re-titled when the slug is unchanged."""
    root = registryRoot(tmp_path)
    writeNamed(root, "gsd-build/get-shit-done", name="get-shit-done", title="get-shit-done")

    meta_rename_command(args(root, "gsd-build/get-shit-done", "open-gsd/get-shit-done"))

    meta = frontmatter(namedPath(root, "open-gsd/get-shit-done"))
    assert (meta["name"], meta["title"]) == ("get-shit-done", "get-shit-done")


# ---------------------------------------------------------------------------
# 4. --notes
# ---------------------------------------------------------------------------


def test_notes_land_in_the_rename_timeline_event(tmp_path):
    root = registryRoot(tmp_path)
    writeNamed(root, "trailhq/graft")

    meta_rename_command(args(root, "trailhq/graft", "trailhq/trail-code",
                             notes="Founder-approved rename (#2527)."))

    events = [e for e in frontmatter(namedPath(root, "trailhq/trail-code"))["timeline"] if e["action"] == "rename"]
    assert len(events) == 1
    assert events[0]["details"] == (
        "Renamed named skill from trailhq/graft to trailhq/trail-code. Founder-approved rename (#2527)."
    )


def test_generic_rename_carries_notes_and_refuses_named_only_flags(tmp_path, monkeypatch, capsys):
    nodes = tmp_path / "registry" / "nodes" / "basic"
    nodes.mkdir(parents=True)
    (nodes / "skill-old.json").write_text(json.dumps({
        "id": "skill-old", "name": "Skill Old", "type": "basic", "level": "1★", "status": "provisional",
        "description": "Old generic skill.", "prerequisites": [], "derivatives": [], "evidence": [],
        "timeline": [],
    }), encoding="utf-8")
    events = []
    monkeypatch.setattr("gaia_cli.commands.dev.rename.append_skill_event", lambda *a, **kw: events.append(a))

    refuses(tmp_path, capsys, args(tmp_path, "skill-old", "skill-new", keep_name=True), "named skills")
    meta_rename_command(args(tmp_path, "skill-old", "skill-new", notes="Clearer bucket name."))

    assert events[0][3] == "Renamed from skill-old to skill-new. Clearer bucket name."


# ---------------------------------------------------------------------------
# 5. Trust Magnitude stamp
# ---------------------------------------------------------------------------


def test_rename_restamps_without_moving_trust_magnitude(tmp_path):
    root = registryRoot(tmp_path)
    writeNamed(root, "trailhq/graft", evidence=list(NEUTRALEVIDENCE))
    stampAll(root)
    before = frontmatter(namedPath(root, "trailhq/graft"))
    assert before["trustMagnitude"] > 0

    meta_rename_command(args(root, "trailhq/graft", "trailhq/trail-code"))

    after = frontmatter(namedPath(root, "trailhq/trail-code"))
    assert after["trustMagnitude"] == before["trustMagnitude"], "a rename alone must not move TM"
    assert after["overallTrustGrade"] == before["overallTrustGrade"]
    assert after["trustMagnitudeInputHash"] == computeTrustMagnitudeInputHash(after)
    assert after["trustMagnitudeInputHash"] != before["trustMagnitudeInputHash"]
    actions = [e["action"] for e in after["timeline"]]
    assert actions[-2:] == ["rename", "recalibrate_trust_magnitude"]


def test_unstamped_record_gets_no_stamp(tmp_path):
    root = registryRoot(tmp_path)
    writeNamed(root, "trailhq/graft", evidence=list(NEUTRALEVIDENCE))

    meta_rename_command(args(root, "trailhq/graft", "trailhq/trail-code"))

    after = frontmatter(namedPath(root, "trailhq/trail-code"))
    assert "trustMagnitude" not in after and "trustMagnitudeInputHash" not in after


def test_already_stale_stamp_is_refused(tmp_path, capsys):
    root = registryRoot(tmp_path)
    writeNamed(root, "trailhq/graft", evidence=list(NEUTRALEVIDENCE),
               trustMagnitude=999.0, overallTrustGrade="S", trustMagnitudeInputHash="stale")

    err = refuses(root, capsys, args(root, "trailhq/graft", "trailhq/trail-code"), "already stale")
    assert "gaia dev calibrate-trust-magnitude --skill trailhq/graft" in err


def test_rename_that_would_move_trust_magnitude_is_refused(tmp_path, capsys):
    """The suite-component cap reads the suiteRef owner: moving the suite lifts component TM."""
    root = suiteRegistry(tmp_path, evidence=OWNEREVIDENCE)

    err = refuses(root, capsys, args(root, "acme/kit", "newco/kit", with_suite=True),
                  "would change computed Trust Magnitude")
    assert "acme/kit-a: TM 49.9 grade C" in err


# ---------------------------------------------------------------------------
# 6. preflight: frozen, existing target
# ---------------------------------------------------------------------------


def test_frozen_record_is_refused(tmp_path, capsys):
    root = registryRoot(tmp_path)
    writeNamed(root, "trailhq/graft", frozen=True)
    refuses(root, capsys, args(root, "trailhq/graft", "trailhq/trail-code"), "is frozen")


def test_member_of_frozen_suite_is_refused(tmp_path, capsys):
    root = suiteRegistry(tmp_path, stamp=False)
    capstone = namedPath(root, "acme/kit")
    meta = frontmatter(capstone)
    meta["frozen"] = True
    capstone.write_text("---\n" + yaml.safe_dump(meta, sort_keys=False) + "---\n", encoding="utf-8")

    refuses(root, capsys, args(root, "acme/kit-a", "acme/kit-alpha"), "'acme/kit-a' is frozen")


def test_existing_target_is_refused(tmp_path, capsys):
    root = registryRoot(tmp_path)
    writeNamed(root, "trailhq/graft")
    writeNamed(root, "trailhq/trail-code")
    refuses(root, capsys, args(root, "trailhq/graft", "trailhq/trail-code"), "already exists")


def test_schema_violation_in_planned_record_is_refused(tmp_path):
    root = registryRoot(tmp_path)
    path = writeNamed(root, "trailhq/graft")
    before = frontmatter(path)
    after = {**before, "id": "Not A Valid Id"}
    plan = NamedRenamePlan(renames={"trailhq/graft": "Not A Valid Id"})
    plan.records["trailhq/graft"] = RecordPlan(path=path, newPath=path, before=before, after=after, body="")

    with pytest.raises(DevPreflightError) as exc:
        preflightSchemas(str(root), plan)
    assert "pattern at /id" in exc.value.message


# ---------------------------------------------------------------------------
# 2. suites
# ---------------------------------------------------------------------------


def test_with_suite_moves_capstone_components_and_manifest(tmp_path):
    root = suiteRegistry(tmp_path)
    tmBefore = {sid: frontmatter(namedPath(root, sid))["trustMagnitude"]
                for sid in ("acme/kit", "acme/kit-a", "acme/kit-b")}

    meta_rename_command(args(root, "acme/kit", "newco/kit", with_suite=True,
                             notes="Upstream moved to the newco org."))

    capstone = frontmatter(namedPath(root, "newco/kit"))
    assert capstone["contributor"] == "newco"
    assert capstone["suiteComponents"] == ["newco/kit-a", "newco/kit-b"]
    for slug in ("kit-a", "kit-b"):
        component = frontmatter(namedPath(root, f"newco/{slug}"))
        assert component["contributor"] == "newco"
        assert component["suiteRef"] == "newco/kit"
        assert component["trustMagnitude"] == tmBefore[f"acme/{slug}"]
        assert component["trustMagnitudeInputHash"] == computeTrustMagnitudeInputHash(component)
        rename = [e for e in component["timeline"] if e["action"] == "rename"][0]
        assert rename["details"].endswith("Upstream moved to the newco org.")
    assert capstone["trustMagnitude"] == tmBefore["acme/kit"]
    assert not (root / "registry" / "named" / "acme").exists()

    manifestPath = root / "registry" / "suites" / "newco" / "kit.json"
    manifest = json.loads(manifestPath.read_text(encoding="utf-8"))
    assert (manifest["id"], manifest["capstone"], manifest["contributor"]) == ("newco/kit", "newco/kit", "newco")
    assert manifest["standalones"] == ["newco/kit-a", "newco/kit-b"]
    assert not (root / "registry" / "suites" / "acme").exists()

    body = namedPath(root, "newco/kit").read_text(encoding="utf-8")
    assert "`gaia install newco/kit`" in body and "- `newco/kit-b`" in body

    from scripts.validate import validate_suites

    assert validate_suites(
        None,
        suites_dir=str(root / "registry" / "suites"),
        named_dir=str(root / "registry" / "named"),
        schema_dir=str(Path(__file__).resolve().parents[1] / "registry" / "schema"),
    ) == []


def test_capstone_cannot_leave_its_suite_behind(tmp_path, capsys):
    root = suiteRegistry(tmp_path, stamp=False)
    refuses(root, capsys, args(root, "acme/kit", "newco/kit"), "split a single-contributor suite")


def test_component_cannot_leave_its_suite_namespace(tmp_path, capsys):
    root = suiteRegistry(tmp_path, stamp=False)
    refuses(root, capsys, args(root, "acme/kit-a", "newco/kit-a"), "split a single-contributor suite")


def test_same_namespace_capstone_rename_moves_manifest_to_canonical_path(tmp_path):
    root = suiteRegistry(tmp_path)

    meta_rename_command(args(root, "acme/kit", "acme/toolkit"))

    manifest = json.loads((root / "registry" / "suites" / "acme" / "toolkit.json").read_text(encoding="utf-8"))
    assert (manifest["id"], manifest["capstone"], manifest["contributor"]) == ("acme/toolkit", "acme/toolkit", "acme")
    assert frontmatter(namedPath(root, "acme/kit-a"))["suiteRef"] == "acme/toolkit"
    assert frontmatter(namedPath(root, "acme/kit-a"))["contributor"] == "acme"


def test_with_suite_needs_a_new_namespace_and_a_suite(tmp_path, capsys):
    root = suiteRegistry(tmp_path, stamp=False)
    refuses(root, capsys, args(root, "acme/kit", "acme/toolkit", with_suite=True), "contributor is unchanged")
    refuses(root, capsys, args(root, "acme/kit-a", "newco/kit-a", with_suite=True), "no same-namespace suite")


# ---------------------------------------------------------------------------
# Surfaces the verb does not rewrite
# ---------------------------------------------------------------------------


def test_github_urls_are_not_treated_as_ids(tmp_path):
    root = registryRoot(tmp_path)
    writeNamed(root, "gsd-build/get-shit-done",
               body="\nSee https://github.com/gsd-build/get-shit-done and `gaia install gsd-build/get-shit-done`.\n")

    meta_rename_command(args(root, "gsd-build/get-shit-done", "open-gsd/get-shit-done"))

    body = namedPath(root, "open-gsd/get-shit-done").read_text(encoding="utf-8")
    assert "https://github.com/gsd-build/get-shit-done" in body
    assert "`gaia install open-gsd/get-shit-done`" in body


def test_embeddings_and_user_tree_follow_ups_are_printed(tmp_path, capsys):
    root = registryRoot(tmp_path)
    writeNamed(root, "alice/x-tool")
    (root / "registry" / "embeddings.json").write_text(
        json.dumps({"entries": [{"id": "alice/x-tool", "vector": [0.1]}]}), encoding="utf-8")
    tree = root / "skill-trees" / "alice" / "skill-tree.json"
    tree.parent.mkdir(parents=True)
    tree.write_text(json.dumps({
        "userId": "alice", "updatedAt": "2026-06-01", "timeline": [], "stats": {}, "pendingCombinations": [],
        "unlockedSkills": [{"skillId": "alice/x-tool", "level": "2★", "unlockedAt": "2026-06-01T00:00:00Z",
                            "unlockedIn": "alice/repo", "combinedFrom": []}],
    }), encoding="utf-8")

    meta_rename_command(args(root, "alice/x-tool", "bob/x-tool"))

    out = capsys.readouterr().out
    assert "Run `gaia dev embed` to regenerate it" in out
    # The unlock follows the skill to its new owner's tree (review N5); nothing is left behind.
    assert "Moved the unlock of alice/x-tool from skill-trees/alice/ to skill-trees/bob/ as bob/x-tool" in out
    assert "belongs to user 'alice'" not in out
    assert json.loads(tree.read_text(encoding="utf-8"))["unlockedSkills"] == []
    moved = json.loads((root / "skill-trees" / "bob" / "skill-tree.json").read_text(encoding="utf-8"))
    assert moved["unlockedSkills"][0]["skillId"] == "bob/x-tool"


# ---------------------------------------------------------------------------
# Review round 1 (#2600): plan collisions, suiteRef ownership, rollback, URL spans
# ---------------------------------------------------------------------------


def stateOf(root: Path) -> tuple[dict[str, str], list[str]]:
    """Every file's text and every directory, ignoring the canonical writer's lock state."""
    files = {k: v for k, v in snapshot(root).items() if not k.startswith(".gaia")}
    dirs = sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_dir() and ".gaia" not in p.parts)
    return files, dirs


def test_with_suite_refuses_a_capstone_target_that_a_component_also_takes(tmp_path, capsys):
    """acme/kit -> newco/kit-a would also map acme/kit-a -> newco/kit-a: one write would delete the other."""
    root = suiteRegistry(tmp_path)
    before = stateOf(root)
    with pytest.raises(SystemExit) as exc:
        meta_rename_command(args(root, "acme/kit", "newco/kit-a", with_suite=True))
    assert exc.value.code != 0
    assert stateOf(root) == before
    err = capsys.readouterr().err
    assert "collides with itself" in err and "both map to newco/kit-a" in err


def suiteRefOnlyRegistry(tmp_path: Path) -> Path:
    """A capstone that does not list its components; only their suiteRef links them. No manifest."""
    root = registryRoot(tmp_path)
    writeNamed(root, "acme/kit", level="3★")
    writeNamed(root, "acme/kit-a", suiteRef="acme/kit")
    return root


def test_component_with_only_a_suiteref_cannot_leave_its_capstone(tmp_path, capsys):
    root = suiteRefOnlyRegistry(tmp_path)
    err = refuses(root, capsys, args(root, "acme/kit-a", "newco/kit-a"), "split a single-contributor suite")
    assert "acme/kit-a" in err


def test_capstone_referenced_only_by_suiteref_cannot_leave_its_component(tmp_path, capsys):
    root = suiteRefOnlyRegistry(tmp_path)
    err = refuses(root, capsys, args(root, "acme/kit", "newco/kit"), "split a single-contributor suite")
    assert "acme/kit-a" in err


def test_restamp_failure_rolls_back_every_write(tmp_path, monkeypatch, capsys):
    root = suiteRegistry(tmp_path)
    before = stateOf(root)

    def failingCalibrate(calibrateArgs):
        # Write one stamp first, so the failure lands mid-restamp.
        target = namedPath(root, calibrateArgs.skill[0])
        target.write_text(target.read_text(encoding="utf-8") + "\npartial\n", encoding="utf-8")
        raise RuntimeError("injected restamp failure")

    monkeypatch.setattr("gaia_cli.commands.dev.calibrate.calibrate_trust_magnitude_command", failingCalibrate)
    with pytest.raises(SystemExit) as exc:
        meta_rename_command(args(root, "acme/kit", "newco/kit", with_suite=True, notes="Moving."))

    assert exc.value.code != 0
    assert stateOf(root) == before, "records, manifest, timeline and new directories are all rolled back"
    err = capsys.readouterr().err
    assert "injected restamp failure" in err and "every touched file was restored" in err


def test_restamp_that_moves_stored_trust_is_rolled_back(tmp_path, monkeypatch, capsys):
    root = registryRoot(tmp_path)
    writeNamed(root, "trailhq/graft", evidence=list(NEUTRALEVIDENCE))
    stampAll(root)
    before = stateOf(root)

    def driftingCalibrate(calibrateArgs):
        for skillId in calibrateArgs.skill:
            path = namedPath(root, skillId)
            meta = frontmatter(path)
            meta["trustMagnitude"] = 1.0
            path.write_text("---\n" + yaml.safe_dump(meta, sort_keys=False) + "---\n", encoding="utf-8")

    monkeypatch.setattr("gaia_cli.commands.dev.calibrate.calibrate_trust_magnitude_command", driftingCalibrate)
    with pytest.raises(SystemExit):
        meta_rename_command(args(root, "trailhq/graft", "trailhq/trail-code"))

    assert stateOf(root) == before
    assert "stored TM/grade" in capsys.readouterr().err


def test_named_rename_keeps_github_urls_at_any_depth(tmp_path):
    root = registryRoot(tmp_path)
    writeNamed(root, "acme/x-tool", body=(
        "\nSource: https://github.com/org/repo/blob/main/acme/x-tool/SKILL.md\n"
        "Raw: https://raw.githubusercontent.com/org/repo/main/acme/x-tool/SKILL.md\n"
        "Install: `gaia install acme/x-tool`\n"
    ))

    meta_rename_command(args(root, "acme/x-tool", "acme/y-tool"))

    body = namedPath(root, "acme/y-tool").read_text(encoding="utf-8")
    assert "https://github.com/org/repo/blob/main/acme/x-tool/SKILL.md" in body
    assert "https://raw.githubusercontent.com/org/repo/main/acme/x-tool/SKILL.md" in body
    assert "`gaia install acme/y-tool`" in body


def test_generic_rename_keeps_github_repo_paths(tmp_path, monkeypatch):
    monkeypatch.setattr("gaia_cli.commands.dev.rename.append_skill_event", lambda *a, **kw: None)
    nodes = tmp_path / "registry" / "nodes" / "basic"
    nodes.mkdir(parents=True)
    (nodes / "kit.json").write_text(json.dumps({
        "id": "kit", "name": "Kit", "type": "basic", "level": "1★", "status": "provisional",
        "description": "Generic kit skill.", "prerequisites": [], "derivatives": [], "evidence": [],
        "timeline": [],
    }), encoding="utf-8")
    writeNamed(tmp_path, "acme/kit-impl", genericSkillRef="kit", body=(
        "\nImplements the `kit` bucket. Repo: https://github.com/acme/kit and "
        "[docs](https://github.com/acme/tools/tree/main/kit).\n"
    ))

    meta_rename_command(args(tmp_path, "kit", "toolkit"))

    path = namedPath(tmp_path, "acme/kit-impl")
    assert frontmatter(path)["genericSkillRef"] == "toolkit"
    body = path.read_text(encoding="utf-8")
    assert "the `toolkit` bucket" in body
    assert "https://github.com/acme/kit and" in body
    assert "(https://github.com/acme/tools/tree/main/kit)" in body


# ---------------------------------------------------------------------------
# Review round 2 (#2600): one canonical lock, full URL spans, rollback contract
# ---------------------------------------------------------------------------


def writeUserTree(root: Path, user: str) -> Path:
    tree = root / "skill-trees" / user / "skill-tree.json"
    tree.parent.mkdir(parents=True, exist_ok=True)
    tree.write_text(json.dumps({
        "userId": user, "updatedAt": "2026-06-01", "timeline": [], "stats": {}, "pendingCombinations": [],
        "unlockedSkills": [],
    }, indent=2) + "\n", encoding="utf-8")
    return tree


def test_concurrent_writer_waits_for_the_rename_and_survives_its_rollback(tmp_path, monkeypatch, capsys):
    """A cooperating writer that starts mid-rename is blocked, then lands; the rollback never undoes it."""
    import threading
    import time

    from gaia_cli.timeline import append_skill_tree_event

    root = suiteRegistry(tmp_path)
    tree = writeUserTree(root, "carol")
    seen = {}

    def concurrentWriter():
        append_skill_tree_event("carol", "carol/notes", "note", "written while a rename was running",
                                registry_path=str(root))
        seen["finishedAt"] = time.monotonic()

    def failingCalibrate(calibrateArgs):
        writer = threading.Thread(target=concurrentWriter)
        writer.start()
        seen["writer"] = writer
        writer.join(timeout=0.5)
        seen["blocked"] = writer.is_alive()
        seen["failedAt"] = time.monotonic()
        raise RuntimeError("injected restamp failure")

    monkeypatch.setattr("gaia_cli.commands.dev.calibrate.calibrate_trust_magnitude_command", failingCalibrate)
    with pytest.raises(SystemExit):
        meta_rename_command(args(root, "acme/kit", "newco/kit", with_suite=True))
    seen["writer"].join(timeout=10)

    assert seen["blocked"], "the concurrent writer must wait for the rename's lock"
    assert seen["finishedAt"] > seen["failedAt"], "the writer lands only after the rollback finished"
    events = json.loads(tree.read_text(encoding="utf-8"))["timeline"]
    assert [e.get("details") for e in events] == ["written while a rename was running"], \
        "the rollback must not overwrite the concurrent writer's update"
    assert "every touched file was restored" in capsys.readouterr().err


def bytesOf(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def test_rollback_is_byte_identical_except_the_lock_state_which_it_keeps(tmp_path, monkeypatch, capsys):
    """Rollback contract: everything but .gaia/canonical-transactions/ is byte-identical; the lock stays."""
    root = suiteRegistry(tmp_path)
    writeUserTree(root, "carol")
    lockFile = root / ".gaia" / "canonical-transactions" / ".lock"
    assert not lockFile.exists(), "fresh registry: no transaction state yet"
    before = bytesOf(root)
    beforeDirs = sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_dir())

    def failingCalibrate(calibrateArgs):
        raise RuntimeError("injected restamp failure")

    monkeypatch.setattr("gaia_cli.commands.dev.calibrate.calibrate_trust_magnitude_command", failingCalibrate)
    with pytest.raises(SystemExit):
        meta_rename_command(args(root, "acme/kit", "newco/kit", with_suite=True, notes="Moving."))

    excluded = ".gaia/canonical-transactions"
    after = {k: v for k, v in bytesOf(root).items() if not k.startswith(excluded)}
    afterDirs = sorted(str(p.relative_to(root)) for p in root.rglob("*")
                       if p.is_dir() and not str(p.relative_to(root)).startswith((".gaia",)))
    assert after == before
    assert afterDirs == beforeDirs
    assert lockFile.is_file(), "the shared lock file is never removed by a rollback"
    assert {p.name for p in lockFile.parent.iterdir()} == {".lock"}, "no other transaction state is left"


def test_named_rename_keeps_github_urls_with_brackets_in_the_path(tmp_path):
    root = registryRoot(tmp_path)
    writeNamed(root, "acme/x-tool", body=(
        "\nSource: https://github.com/org/repo/blob/main/docs/(acme/x-tool)/SKILL.md\n"
        "Kit: [kit](https://github.com/org/repo/blob/main/[acme/x-tool]/SKILL.md) for acme/x-tool\n"
    ))

    meta_rename_command(args(root, "acme/x-tool", "acme/y-tool"))

    body = namedPath(root, "acme/y-tool").read_text(encoding="utf-8")
    assert "https://github.com/org/repo/blob/main/docs/(acme/x-tool)/SKILL.md" in body
    assert "(https://github.com/org/repo/blob/main/[acme/x-tool]/SKILL.md) for acme/y-tool" in body


def test_generic_rename_keeps_github_urls_with_brackets_in_the_path(tmp_path, monkeypatch):
    monkeypatch.setattr("gaia_cli.commands.dev.rename.append_skill_event", lambda *a, **kw: None)
    nodes = tmp_path / "registry" / "nodes" / "basic"
    nodes.mkdir(parents=True)
    (nodes / "kit.json").write_text(json.dumps({
        "id": "kit", "name": "Kit", "type": "basic", "level": "1★", "status": "provisional",
        "description": "Generic kit skill.", "prerequisites": [], "derivatives": [], "evidence": [],
        "timeline": [],
    }), encoding="utf-8")
    writeNamed(tmp_path, "acme/kit-impl", genericSkillRef="kit", body=(
        "\nSee https://github.com/acme/repo/blob/main/docs/(kit)/SKILL.md and "
        "[docs](https://github.com/acme/repo/blob/main/[kit]/README.md) for kit.\n"
    ))

    meta_rename_command(args(tmp_path, "kit", "toolkit"))

    body = namedPath(tmp_path, "acme/kit-impl").read_text(encoding="utf-8")
    assert "https://github.com/acme/repo/blob/main/docs/(kit)/SKILL.md and" in body
    assert "(https://github.com/acme/repo/blob/main/[kit]/README.md) for toolkit." in body


@pytest.mark.parametrize("text, expected", [
    # Nested parentheses inside a markdown link target; the link's own `)` ends the URL.
    ("[link](https://github.com/acme/repo/blob/main/docs/(v(2))/alice/tool/SKILL.md) alice/tool",
     "[link](https://github.com/acme/repo/blob/main/docs/(v(2))/alice/tool/SKILL.md) bob/tool"),
    # Mixed nesting: parentheses inside square brackets.
    ("See https://github.com/acme/repo/blob/main/[v(2)]/alice/tool/SKILL.md for alice/tool.",
     "See https://github.com/acme/repo/blob/main/[v(2)]/alice/tool/SKILL.md for bob/tool."),
    # Mixed nesting the other way round, deeper, inside a markdown link.
    ("[x](https://github.com/acme/repo/blob/main/([v(2)])/alice/tool/SKILL.md)alice/tool",
     "[x](https://github.com/acme/repo/blob/main/([v(2)])/alice/tool/SKILL.md)bob/tool"),
    # A markdown link whose URL ends straight after a nested group still ends at its `)`.
    ("[x](https://github.com/acme/repo/tree/main/(a(b)))(alice/tool)",
     "[x](https://github.com/acme/repo/tree/main/(a(b)))(bob/tool)"),
    # A mismatched closer ends the URL; the id after it is prose.
    ("(https://github.com/acme/repo/blob/main/(v]alice/tool)",
     "(https://github.com/acme/repo/blob/main/(v]bob/tool)"),
])
def test_github_url_span_handles_nested_and_mixed_delimiters(text, expected):
    rewritten, count = replaceIdRefs(text, "alice/tool", "bob/tool")
    assert rewritten == expected
    assert count == expected.count("bob/tool")


def test_named_rename_keeps_github_urls_with_nested_brackets(tmp_path):
    root = registryRoot(tmp_path)
    writeNamed(root, "alice/tool", body=(
        "\n[link](https://github.com/acme/repo/blob/main/docs/(v(2))/alice/tool/SKILL.md) alice/tool\n"
        "Also https://github.com/acme/repo/blob/main/[v(2)]/alice/tool/SKILL.md for alice/tool.\n"
    ))

    meta_rename_command(args(root, "alice/tool", "bob/tool"))

    body = namedPath(root, "bob/tool").read_text(encoding="utf-8")
    assert "[link](https://github.com/acme/repo/blob/main/docs/(v(2))/alice/tool/SKILL.md) bob/tool" in body
    assert "https://github.com/acme/repo/blob/main/[v(2)]/alice/tool/SKILL.md for bob/tool." in body
