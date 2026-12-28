"""Tree-published Arbor identity (`gaia.arbor-identity/v1`): contract, build, drift gate.

The fixture repo is synthetic: a tiny named projection with real bytes for each skill's
canonical file. The committed artifact is checked against the committed index and the
committed runtime index.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path

import pytest
from jsonschema import Draft7Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from gaia_cli.arbor import behavioralDigest, identityState, subjectApplicability  # noqa: E402
from gaia_cli.arborIdentity import (  # noqa: E402
    IDENTITY_SCHEMA,
    SKILL_FILES_SCHEMA,
    buildIdentity,
    canonicalPath,
    evaluateIdentityFreshness,
    readSkillFiles,
    serializeIdentity,
    skillsDigest,
)


def loadScript(name: str, module: str):
    spec = importlib.util.spec_from_file_location(module, ROOT / "scripts" / name)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


builder = loadScript("buildArborSkillIndex.py", "buildArborSkillIndexIdentityTest")
SCHEMA = json.loads((ROOT / "registry/arbor/contracts/identity.schema.json").read_text("utf-8"))
COMMITTED = json.loads((ROOT / "docs/graph/arbor/identity.json").read_text("utf-8"))
COMMITTED_INDEX = json.loads((ROOT / "docs/graph/arbor/skill-index.json").read_text("utf-8"))
SKILLS = {
    "a/one": b"# one\nbody\n",
    "a/two": b"# two\r\nwindows endings stay exact\r\n",
    "b/three": "# three ☃\n".encode("utf-8"),
}


ONE_URL = "https://github.com/a/one/blob/main/SKILL.md"


def recordSkillFiles(root: Path, skills: dict) -> None:
    path = root / "registry/arbor/identity/skill-files.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"schema": SKILL_FILES_SCHEMA, "skills": skills}), encoding="utf-8")


def validator() -> Draft7Validator:
    return Draft7Validator(SCHEMA, format_checker=FormatChecker())


def sampleSkill(skillId: str, day: str = "2026-11-02", **extra) -> dict:
    return {"id": skillId, "contributor": skillId.split("/")[0], "name": skillId.split("/")[1].title(),
            "description": f"Does {skillId} things", "updatedAt": day, **extra}


def sampleProjection() -> dict:
    return {
        "buckets": {"testing": [
            sampleSkill("a/one", links={"github": "https://github.com/a/one/blob/main/SKILL.md"}),
            sampleSkill("a/two", day="2026-11-05", links={"github": ""}),
        ]},
        "awaitingClassification": [sampleSkill("b/three")],
    }


@pytest.fixture
def repo(tmp_path, monkeypatch):
    shutil.copytree(ROOT / "registry/arbor/contracts", tmp_path / "registry/arbor/contracts")
    (tmp_path / "registry/arbor/retrieval").mkdir(parents=True)
    (tmp_path / "registry/arbor/retrieval/expansions.json").write_text("{}", encoding="utf-8")
    (tmp_path / "registry/named-skills.json").write_text(json.dumps(sampleProjection()), encoding="utf-8")
    for skillId, content in SKILLS.items():
        canonical = tmp_path / canonicalPath(skillId)
        canonical.parent.mkdir(parents=True, exist_ok=True)
        canonical.write_bytes(content)
    recordSkillFiles(tmp_path, {"a/one": {"sourceUrl": ONE_URL, "sha256": "1" * 64}})
    monkeypatch.setattr(builder, "ROOT", tmp_path)

    def standIn(root, out):
        out.write_bytes((root / "registry" / "named-skills.json").read_bytes())

    monkeypatch.setattr(builder, "generateCandidate", standIn)
    return tmp_path


def identityOf(root: Path) -> dict:
    return json.loads(builder.expectedIdentityBytes(root, root / "registry/named-skills.json"))


def test_committed_artifact_satisfies_the_contract_and_pairs_with_the_index():
    validator().validate(COMMITTED)
    assert COMMITTED["schema"] == IDENTITY_SCHEMA == "gaia.arbor-identity/v1"
    assert COMMITTED["sourceRevision"] == COMMITTED_INDEX["sourceRevision"]
    assert COMMITTED["generatedAt"] == COMMITTED_INDEX["generatedAt"]
    assert COMMITTED["counts"] == {"skills": len(COMMITTED["skills"])}
    assert list(COMMITTED["skills"]) == sorted(COMMITTED["skills"])
    assert set(COMMITTED["skills"]) == {doc["id"] for doc in COMMITTED_INDEX["docs"]}
    assert COMMITTED["sourceDigest"] == skillsDigest(COMMITTED["skills"])


def test_committed_pins_equal_the_bytes_of_the_canonical_files_and_the_index_routes():
    docs = {doc["id"]: doc for doc in COMMITTED_INDEX["docs"]}
    for skillId, entry in COMMITTED["skills"].items():
        assert entry["canonicalPath"] == f"registry/named/{skillId}.md"
        data = (ROOT / entry["canonicalPath"]).read_bytes()
        assert entry["contentSha256"] == hashlib.sha256(data).hexdigest()
        assert entry["behavioralSha256"] == behavioralDigest(skillId, data)
        assert entry["sourceUrl"] == docs[skillId]["links"].get("github")
        assert entry["skillFileSha256"] is None or entry["sourceUrl"]
    assert any(entry["skillFileSha256"] for entry in COMMITTED["skills"].values())


def test_runtime_subjects_join_the_identity_on_current_canonical_bytes():
    """A runtime pin joins the identity exactly when it still names the current bytes.

    Published runtime subjects pin the bytes they were interpreted at, so a later
    edit to the canonical file (prestige-only edits included) leaves the old pin
    behind: the identity then carries the NEW hash and the join is a mismatch, not
    an error. A subject whose canonical file no longer exists (retired from the named
    corpus) is absent. What must never happen is a subject whose file exists being
    omitted, or an entry that is not the file's hash.
    """
    runtime = json.loads((ROOT / "docs/graph/arbor/runtime/index.json").read_text("utf-8"))
    assert runtime["subjects"]
    joined = 0
    for subject in runtime["subjects"]:
        canonical = ROOT / "registry" / "named" / f"{subject['id']}.md"
        if not canonical.is_file():
            assert subject["id"] not in COMMITTED["skills"], subject["id"]
            continue
        entry = COMMITTED["skills"][subject["id"]]
        current = hashlib.sha256(canonical.read_bytes()).hexdigest()
        assert entry["contentSha256"] == current, subject["id"]
        joined += subject["contentSha256"] == current
    assert joined > 0  # the pinned subjects the pathway exists for do join


def test_behavioral_hash_matches_runtime_exactly_when_the_tree_calls_the_behaviour_equivalent():
    """Reproduce the Tree's own equivalence (`subjectApplicability`) against the identity.

    For every runtime subject whose canonical file exists, the identity's
    `behavioralSha256` equals the subject's pinned `behavioralSha256` exactly when
    the Tree's canonical status is behavior-equivalent. Of the subjects whose bytes
    changed since the pin, the behaviour-equivalent ones are the #2441 case a raw
    `contentSha256` join would wrongly drop.
    """
    runtime = json.loads((ROOT / "docs/graph/arbor/runtime/index.json").read_text("utf-8"))
    state = identityState(ROOT)
    byteChanged = equivalentAmongChanged = 0
    for subject in runtime["subjects"]:
        if subject["id"] not in COMMITTED["skills"]:
            continue
        entry = COMMITTED["skills"][subject["id"]]
        status = subjectApplicability(
            {"id": subject["id"], "contentSha256": subject["contentSha256"]}, state, ROOT
        )
        equivalent = status["canonical"] == "behavior-equivalent"
        assert (entry["behavioralSha256"] == subject["behavioralSha256"]) is equivalent, subject["id"]
        if entry["contentSha256"] == subject["contentSha256"]:
            assert equivalent, subject["id"]  # identical bytes are always equivalent
        else:
            byteChanged += 1
            equivalentAmongChanged += equivalent
    assert 0 <= equivalentAmongChanged <= byteChanged


FRONTMATTER = "---\nname: One\nlevel: 2★\nevidence: []\ndescription: Does the thing\n---\nBody text\n"


def test_prestige_edits_move_content_but_not_behaviour_and_behaviour_edits_move_both(repo):
    canonical = repo / canonicalPath("a/one")
    canonical.write_text(FRONTMATTER, encoding="utf-8")
    base = identityOf(repo)["skills"]["a/one"]
    canonical.write_text(FRONTMATTER.replace("level: 2★", "level: 3★").replace("evidence: []", "evidence: [x]"),
                         encoding="utf-8")
    prestige = identityOf(repo)["skills"]["a/one"]
    assert prestige["contentSha256"] != base["contentSha256"]
    assert prestige["behavioralSha256"] == base["behavioralSha256"]
    canonical.write_text(FRONTMATTER.replace("Does the thing", "Does another thing"), encoding="utf-8")
    behaviour = identityOf(repo)["skills"]["a/one"]
    assert behaviour["contentSha256"] != base["contentSha256"]
    assert behaviour["behavioralSha256"] != base["behavioralSha256"]


def test_a_behavioural_hash_change_alone_is_a_hard_freshness_failure(repo, docsRepo, capsys):
    assert runStep(docsRepo, check=False) is True
    rewriteIdentity(repo, lambda d: d["skills"]["a/two"].update(behavioralSha256="0" * 64))
    assert runStep(docsRepo, check=True) is True
    assert "a/two: identity fields changed: ['behavioralSha256']" in capsys.readouterr().out


def test_the_skill_file_hash_is_published_only_for_the_link_it_was_read_through(repo):
    skills = identityOf(repo)["skills"]
    assert skills["a/one"]["skillFileSha256"] == "1" * 64
    assert skills["a/two"]["skillFileSha256"] is None and skills["b/three"]["skillFileSha256"] is None
    recordSkillFiles(repo, {"a/one": {"sourceUrl": ONE_URL.replace("main", "v2"), "sha256": "1" * 64}})
    assert identityOf(repo)["skills"]["a/one"]["skillFileSha256"] is None


def test_a_new_skill_file_hash_must_reach_the_published_identity(repo, docsRepo, capsys):
    assert runStep(docsRepo, check=False) is True
    recordSkillFiles(repo, {"a/one": {"sourceUrl": ONE_URL, "sha256": "2" * 64}})
    assert runStep(docsRepo, check=True) is True
    assert "a/one: identity fields changed: ['skillFileSha256']" in capsys.readouterr().out


@pytest.mark.parametrize("document", [
    [], {"schema": "other", "skills": {}}, {"schema": SKILL_FILES_SCHEMA, "skills": []},
    {"schema": SKILL_FILES_SCHEMA, "skills": {"a/one": {"sourceUrl": ONE_URL}}},
    {"schema": SKILL_FILES_SCHEMA, "skills": {"a/one": {"sourceUrl": ONE_URL, "sha256": "XYZ"}}},
])
def test_a_malformed_skill_file_record_is_refused(document):
    with pytest.raises(ValueError, match="skill files"):
        readSkillFiles(json.dumps(document).encode())


def test_a_runtime_pin_equals_its_identity_entry_while_the_bytes_are_unchanged(repo):
    identity = identityOf(repo)
    pin = hashlib.sha256(SKILLS["a/one"]).hexdigest()
    assert identity["skills"]["a/one"]["contentSha256"] == pin
    (repo / canonicalPath("a/one")).write_bytes(SKILLS["a/one"] + b"timeline event\n")
    assert identityOf(repo)["skills"]["a/one"]["contentSha256"] != pin  # the old pin no longer joins


def test_contract_is_closed_to_unknown_and_malformed_fields():
    first = next(iter(COMMITTED["skills"]))
    for mutate in (
        lambda d: d.update(extra=1),
        lambda d: d.update(schema="gaia.arbor-identity/v2"),
        lambda d: d.update(sourceRevision="abc"),
        lambda d: d.update(generatedAt="2026-12-02T10:00:00.000Z"),
        lambda d: d.update(corpus="https://example.com"),
        lambda d: d.pop("derivation"),
        lambda d: d["counts"].update(extra=1),
        lambda d: d["skills"][first].update(extra=1),
        lambda d: d["skills"][first].update(contentSha256="ABC"),
        lambda d: d["skills"][first].pop("sourceUrl"),
        lambda d: d["skills"][first].pop("behavioralSha256"),
        lambda d: d["skills"][first].update(behavioralSha256="ABC"),
        lambda d: d["skills"][first].pop("skillFileSha256"),
        lambda d: d["skills"][first].update(skillFileSha256="ABC"),
        lambda d: d["skills"][first].update(canonicalPath="registry/named/../x.md"),
        lambda d: d["skills"].update({"no-slash": d["skills"][first]}),
        lambda d: d["skills"].clear(),
    ):
        broken = copy.deepcopy(COMMITTED)
        mutate(broken)
        assert not validator().is_valid(broken)
    nullRoute = copy.deepcopy(COMMITTED)
    nullRoute["skills"][first]["sourceUrl"] = None
    assert validator().is_valid(nullRoute)


def test_built_file_validates_and_carries_the_indexs_revision_and_day(repo):
    index = json.loads(builder.expectedSkillIndexBytes(repo, repo / "registry/named-skills.json"))
    identity = identityOf(repo)
    validator().validate(identity)
    assert identity["sourceRevision"] == index["sourceRevision"]
    assert identity["generatedAt"] == index["generatedAt"] == "2026-11-05T00:00:00.000Z"
    assert set(identity["skills"]) == {doc["id"] for doc in index["docs"]} == set(SKILLS)
    assert identity["counts"] == {"skills": 3}
    for skillId, content in SKILLS.items():
        assert identity["skills"][skillId]["contentSha256"] == hashlib.sha256(content).hexdigest()
        assert identity["skills"][skillId]["behavioralSha256"] == behavioralDigest(skillId, content)
    assert identity["skills"]["a/one"]["sourceUrl"] == "https://github.com/a/one/blob/main/SKILL.md"
    assert identity["skills"]["a/two"]["sourceUrl"] is None  # an empty route is no route
    assert identity["skills"]["b/three"]["sourceUrl"] is None


def test_build_is_byte_deterministic_and_check_detects_drift(repo):
    assert builder.main(["check"]) == 1  # nothing published yet
    assert builder.main(["build"]) == 0
    path = repo / "docs/graph/arbor/identity.json"
    first = path.read_bytes()
    assert first.endswith(b"}\n") and builder.main(["check"]) == 0
    assert builder.main(["build"]) == 0 and path.read_bytes() == first
    # Equal input in a different key order and a rebuilt object serialize identically.
    rebuilt = serializeIdentity(json.loads(first))
    assert rebuilt == first
    path.unlink()
    assert builder.main(["check"]) == 1
    assert builder.main(["build"]) == 0 and path.read_bytes() == first


def test_build_refuses_a_missing_canonical_file_instead_of_omitting_it(repo):
    (repo / canonicalPath("a/two")).unlink()
    with pytest.raises(FileNotFoundError):
        identityOf(repo)
    assert builder.main(["build"]) == 1
    assert not (repo / "docs/graph/arbor/identity.json").exists()
    assert not (repo / "docs/graph/arbor/skill-index.json").exists()  # nothing half-published


@pytest.mark.parametrize("skillId", ["../x/y", "a/../b", "a", "a/b/c", "/etc/passwd", "a/.."])
def test_ids_that_could_leave_registry_named_are_refused(skillId):
    with pytest.raises(ValueError, match="canonical"):
        canonicalPath(skillId)


def test_pins_follow_content_not_formatting_of_other_fields(repo):
    base = identityOf(repo)
    (repo / canonicalPath("a/one")).write_bytes(SKILLS["a/one"] + b"one more line\n")
    changed = identityOf(repo)
    assert changed["skills"]["a/one"]["contentSha256"] != base["skills"]["a/one"]["contentSha256"]
    assert changed["skills"]["a/two"] == base["skills"]["a/two"]
    assert changed["sourceDigest"] != base["sourceDigest"]
    assert changed["sourceRevision"] == base["sourceRevision"]  # the named projection did not change


def freshness(committed: dict, fresh: dict):
    return evaluateIdentityFreshness(committed, fresh)


def test_freshness_splits_routine_envelope_drift_from_material_drift(repo):
    fresh = identityOf(repo)
    assert freshness(fresh, fresh) == (False, [], [])
    routine = copy.deepcopy(fresh)
    routine.update(generatedAt="2026-10-01T00:00:00.000Z", sourceRevision="sha256:" + "0" * 64,
                   sourceDigest="sha256:" + "1" * 64)
    material, blocking, notes = freshness(routine, fresh)
    assert (material, blocking) == (False, []) and notes

    def mutated(change):
        broken = copy.deepcopy(fresh)
        change(broken)
        return freshness(broken, fresh)

    for change in (
        lambda d: d["skills"].pop("a/one"),
        lambda d: d["skills"].update({"z/extra": copy.deepcopy(d["skills"]["a/one"])}),
        lambda d: d["skills"]["a/one"].update(contentSha256="0" * 64),
        lambda d: d["skills"]["a/one"].update(behavioralSha256="0" * 64),
        lambda d: d["skills"]["a/one"].update(sourceUrl="https://example.com/x"),
        lambda d: d["skills"]["a/one"].update(canonicalPath="registry/named/a/other.md"),
        lambda d: d.update(schema="gaia.arbor-identity/v2"),
        lambda d: d.update(derivation="something else"),
        lambda d: d["counts"].update(skills=99),
        lambda d: d.update(skills=[]),
    ):
        material, blocking, _ = mutated(change)
        assert material is True and blocking


def runStep(buildDocs, check: bool):
    return buildDocs.build_arbor_skill_index(check=check)


@pytest.fixture
def docsRepo(repo, monkeypatch):
    sys.path.insert(0, str(ROOT / "scripts"))
    buildDocs = loadScript("build_docs.py", "build_docs_identity_test")
    monkeypatch.setattr(buildDocs, "ROOT", repo)
    return buildDocs


def rewriteIdentity(root: Path, mutate) -> None:
    path = root / "docs/graph/arbor/identity.json"
    value = json.loads(path.read_bytes())
    mutate(value)
    path.write_bytes(serializeIdentity(value))


def test_docs_check_hard_fails_when_identity_is_missing(repo, docsRepo, capsys):
    assert runStep(docsRepo, check=False) is True
    (repo / "docs/graph/arbor/identity.json").unlink()
    assert runStep(docsRepo, check=True) is True
    assert "diff docs/graph/arbor/identity.json (missing)" in capsys.readouterr().out
    assert runStep(docsRepo, check=False) is True  # write mode republishes it
    assert runStep(docsRepo, check=True) is False


@pytest.mark.parametrize("content", [b"", b"not json", b"[]", b'"x"', b"{"])
def test_docs_check_hard_fails_when_identity_is_malformed(repo, docsRepo, capsys, content):
    assert runStep(docsRepo, check=False) is True
    (repo / "docs/graph/arbor/identity.json").write_bytes(content)
    assert runStep(docsRepo, check=True) is True
    assert "diff docs/graph/arbor/identity.json" in capsys.readouterr().out


@pytest.mark.parametrize("change", [
    lambda d: d["skills"]["a/one"].update(contentSha256="0" * 64),
    lambda d: d["skills"]["a/one"].update(behavioralSha256="0" * 64),
    lambda d: d["skills"].pop("b/three"),
    lambda d: d["skills"].update({"z/extra": copy.deepcopy(d["skills"]["a/one"])}),
    lambda d: d["skills"]["a/one"].update(sourceUrl=None),
    lambda d: d.update(schema="gaia.arbor-identity/v2"),
])
def test_docs_check_hard_fails_when_identity_is_stale(repo, docsRepo, change):
    assert runStep(docsRepo, check=False) is True
    rewriteIdentity(repo, change)
    assert runStep(docsRepo, check=True) is True


def test_docs_check_hard_fails_when_a_canonical_file_changes_after_publication(repo, docsRepo, capsys):
    assert runStep(docsRepo, check=False) is True
    (repo / canonicalPath("a/two")).write_bytes(b"edited\n")
    assert runStep(docsRepo, check=True) is True
    assert "a/two: identity fields changed: ['behavioralSha256', 'contentSha256']" in capsys.readouterr().out


def test_docs_check_treats_envelope_only_drift_as_warn_only(repo, docsRepo, capsys):
    assert runStep(docsRepo, check=False) is True

    def routine(identity):
        identity["generatedAt"] = "2026-10-01T00:00:00.000Z"
        identity["sourceRevision"] = identity["sourceDigest"] = "sha256:" + "0" * 64

    rewriteIdentity(repo, routine)
    assert runStep(docsRepo, check=True) is False
    assert "routine envelope drift" in capsys.readouterr().err


def test_a_missing_canonical_file_fails_the_step_by_name_but_still_checks_the_index(repo, docsRepo):
    assert runStep(docsRepo, check=False) is True
    (repo / canonicalPath("a/one")).unlink()
    with pytest.raises(FileNotFoundError, match="a/one"):
        runStep(docsRepo, check=True)


def test_arbor_projection_neither_flags_nor_deletes_the_identity(repo, docsRepo):
    assert docsRepo.build_arbor_projection(check=False) is True
    assert runStep(docsRepo, check=False) is True
    identity = repo / "docs/graph/arbor/identity.json"
    published = identity.read_bytes()
    assert docsRepo.build_arbor_projection(check=True) is False
    assert docsRepo.build_arbor_projection(check=False) is False
    assert identity.read_bytes() == published


def test_pure_builder_reads_only_through_the_supplied_reader():
    seen = []

    def reader(path):
        seen.append(path)
        return b"x"

    identity = buildIdentity(
        {"buckets": {"g": [{"id": "o/s", "links": {"github": "https://example.com/r"}}]}},
        reader, {}, sourceRevision="sha256:" + "a" * 64, generatedAt="2026-01-01T00:00:00.000Z",
    )
    assert seen == ["registry/named/o/s.md"]
    assert identity["skills"]["o/s"]["contentSha256"] == hashlib.sha256(b"x").hexdigest()
