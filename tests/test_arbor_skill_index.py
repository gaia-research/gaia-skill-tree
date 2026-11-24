"""Offline builder contract; historical byte proof is a separate migration test."""

import copy
import json

import pytest

from gaia_cli.arborSkillIndex import (
    allProjectionSkills,
    buildSkillIndex,
    expansionFingerprint,
    expansionStatus,
    serializeSkillIndex,
)

OPTIONS = {
    "sourceDigest": "sha256:test",
    "sourceRevision": "tree-revision",
    "generatedAt": "2026-09-03T00:00:00.000Z",
}
HEALTH = {
    "id": "acme/health",
    "contributor": "acme",
    "name": "Health",
    "title": "Acme Health",
    "genericSkillRef": "automated-testing",
    "catalogRef": "acme-health",
    "description": "Executes the full automated test suite.\nVerbatim text, café included.",
    "tags": ["ci", "quality"],
    "level": "2★",
    "overallTrustGrade": "B",
    "trustMagnitude": 70.0,
    "links": {
        "github": "https://github.com/acme/repo/blob/main/health/SKILL.md",
        "other": "ignored",
    },
}
NO_SOURCE = {
    "id": "acme/no-source",
    "contributor": "acme",
    "name": "No Source",
    "description": "A skill whose repository link has no source file.",
    "links": {"github": "https://github.com/acme/repo"},
}
UNCLASSIFIED = {
    "id": "someone/unclassified",
    "contributor": "someone",
    "name": "Unclassified",
    "description": "A skill waiting for classification.",
    "genericSkillRef": "not-enough",
}
PROJECTION = {"buckets": {"testing": [NO_SOURCE, HEALTH]}, "awaitingClassification": [UNCLASSIFIED]}
EMPTY_RETRIEVAL = {"expansions": [], "terms": [], "vector": None}


def sampleExpansion(skill: dict, *phrases: str) -> dict:
    return {
        "expansions": list(phrases),
        "expandedBy": "test/0.0.0",
        "expandedFrom": expansionFingerprint(skill),
    }


def test_classification_trust_links_and_omissions():
    projection = copy.deepcopy(PROJECTION)
    projection["buckets"]["testing"][1].update(
        invocation="human",
        denyListClass="security",
        installability={"state": "not-materializable"},
    )
    index = buildSkillIndex(
        projection, None, **OPTIONS, sourceVersion="v8.4.1", builderVersion="test/0.0.0"
    )
    assert list(index) == [
        "schema",
        "generatedAt",
        "source",
        "sourceDigest",
        "sourceRevision",
        "sourceVersion",
        "sourceWorkflow",
        "builder",
        "stats",
        "docs",
    ]
    assert index["source"] == "https://gaiaskilltree.com"
    assert index["sourceRevision"] == "tree-revision"
    assert index["sourceVersion"] == "v8.4.1"
    assert (
        index["sourceWorkflow"]
        == "gaia-skill-tree/scripts/generateNamedIndex.py -> registry/named-skills.json"
    )
    assert index["builder"] == {"version": "test/0.0.0", "expansion": "none"}
    health, bare, awaiting = index["docs"]
    assert [doc["id"] for doc in index["docs"]] == [
        "acme/health",
        "acme/no-source",
        "someone/unclassified",
    ]
    assert [doc["classified"] for doc in index["docs"]] == [True, True, False]
    assert [doc["installable"] for doc in index["docs"]] == [True, False, False]
    assert health["links"] == {"github": HEALTH["links"]["github"]}
    assert health["description"] == HEALTH["description"]
    assert health["contributor"] == "acme"
    assert health["trust"] == {"level": "2★", "grade": "B", "trustNumber": 70}
    assert list(health["trust"]) == ["level", "grade", "trustNumber"]
    assert bare["trust"] == awaiting["trust"] == {}
    assert all(
        not {"invocation", "denyListClass", "installability"} & doc.keys() for doc in index["docs"]
    )
    assert "floor" not in index["stats"] and "floorCalibration" not in index["stats"]
    assert index["stats"]["awaitingClassification"] == 1
    assert index["stats"]["unreachable"] == index["stats"]["missingTags"] == 2


def test_merge_keeps_first_metadata_and_suite_reachability():
    suite = {"id": "a/suite", "contributor": "a", "name": "Suite",
             "description": "A suite of skills.", "suiteComponents": ["a/one"]}
    locked = {
        "id": "a/locked",
        "contributor": "a",
        "description": "A registry-only skill.",
        "name": "Locked",
        "suiteComponents": ["a/two"],
        "installable": False,
        "links": {"github": "https://raw.githubusercontent.com/a/b/main/sOmEtHiNg"},
    }
    projection = {
        # JS enumerates numeric object keys by number, before other keys.
        "buckets": {
            "10": [{**suite, "name": "Duplicate", "suiteComponents": ["a/two"]}],
            "2": [suite, locked],
        },
        "awaitingClassification": [
            {**suite, "name": "Awaiting", "suiteComponents": ["a/three", "a/one"]}
        ],
    }
    merged = {**suite, "suiteComponents": ["a/one", "a/two", "a/three"]}
    assert allProjectionSkills(projection) == [merged, locked]
    reviewed = sampleExpansion(merged, "collection of skills")
    index = buildSkillIndex(projection, {suite["id"]: reviewed}, **OPTIONS)
    lockedDoc, suiteDoc = index["docs"]
    assert suiteDoc["name"] == "Suite"
    assert (
        suiteDoc["classified"] and not suiteDoc["installable"] and not suiteDoc["registryOnly"]
    )
    assert suiteDoc["suiteComponents"] == merged["suiteComponents"]
    assert suiteDoc["retrieval"]["expansions"] == reviewed["expansions"]
    assert suite["suiteComponents"] == ["a/one"]
    assert lockedDoc["registryOnly"] and lockedDoc["installable"]
    assert index["stats"]["unreachable"] == 1


@pytest.mark.parametrize(
    ("links", "expected"),
    [
        ({"github": "https://github.com/a/b/blob/main/x/sKiLl.Md?raw=1"}, True),
        ({"github": "https://github.com/a/b/blob/main/SKILL.md#readme"}, True),
        ({"github": "https://raw.githubusercontent.com/a/b/main/x"}, True),
        ({"github": "https://github.com/a/b/blob/main/SKILL.md", "installable": False}, False),
        ({"github": "https://github.com/a/b/blob/main/SKILL.md\n"}, False),
        ({"github": "https://github.com/a/b"}, False),
        ({}, False),
    ],
)
def test_legacy_link_shape(links, expected):
    (doc,) = buildSkillIndex(
        {"awaitingClassification": [{**HEALTH, "links": links}]}, {}, **OPTIONS
    )["docs"]
    assert doc["installable"] is expected
    assert doc["registryOnly"] is False


def test_fresh_stale_missing_expansions_and_stats():
    fresh = sampleExpansion(HEALTH, "Did anything break in it? Health Health.")
    stale = sampleExpansion(NO_SOURCE, "leak-marker")
    changed = {**NO_SOURCE, "description": "A changed source field."}
    invalid = {"expandedBy": "test", "expansions": ["leak-marker"], "expandedFrom": "sha256:bad"}
    assert expansionStatus(HEALTH, fresh) == "current"
    assert expansionStatus(changed, stale) == "stale"
    assert expansionStatus(UNCLASSIFIED, invalid) == "missing"
    assert expansionStatus(UNCLASSIFIED, None) == "missing"
    projection = {**PROJECTION, "buckets": {"testing": [HEALTH, changed]}}
    index = buildSkillIndex(
        projection,
        {HEALTH["id"]: fresh, changed["id"]: stale, UNCLASSIFIED["id"]: invalid},
        **OPTIONS,
    )
    current, old, missing = [doc["retrieval"] for doc in index["docs"]]
    assert current["expansions"] == fresh["expansions"]
    assert current["terms"] == [
        "health",
        "acme",
        "quality",
        "automated",
        "testing",
        "executes",
        "the",
        "full",
        "test",
        "suite",
        "verbatim",
        "text",
        "cafe",
        "included",
        "did",
        "anything",
        "break",
    ]
    assert list(current) == ["expansions", "terms", "vector", "expandedBy", "expandedFrom"]
    assert (
        current["expandedFrom"] == fresh["expandedFrom"]
        and current["expandedBy"] == fresh["expandedBy"]
    )
    assert old == {
        **EMPTY_RETRIEVAL,
        "expandedBy": stale["expandedBy"],
        "expandedFrom": stale["expandedFrom"],
        "stale": True,
    }
    assert missing == EMPTY_RETRIEVAL
    assert index["builder"]["expansion"] == "generated"
    assert index["stats"]["expandedDocs"] == index["stats"]["staleExpansions"] == 1
    assert (
        index["stats"]["avgFieldLen"]["expansions"] == 2.3333
    )  # Includes repetition, divided by all docs.
    assert index["stats"]["avgFieldLen"]["terms"] == 5.6667
    assert b"leak-marker" not in serializeSkillIndex(index)
    noCurrent = buildSkillIndex(projection, {changed["id"]: stale}, **OPTIONS)
    assert noCurrent["builder"]["expansion"] == "none"
    assert (
        noCurrent["stats"]["avgFieldLen"]["expansions"]
        == noCurrent["stats"]["avgFieldLen"]["terms"]
        == 0
    )
    assert all(not doc["retrieval"]["terms"] for doc in noCurrent["docs"])


@pytest.mark.parametrize(
    "fingerprint", [None, 42, "", "sha256:", "sha256:DEADBEEFCAFE", "sha256:deadbeefcafe\n"]
)
def test_missing_or_malformed_fingerprint_never_enriches(fingerprint):
    expansion = {"expandedBy": "test", "expansions": ["never publish"]}
    if fingerprint is not None:
        expansion["expandedFrom"] = fingerprint
    assert expansionStatus(HEALTH, expansion) == "missing"
    index = buildSkillIndex(PROJECTION, {HEALTH["id"]: expansion}, **OPTIONS)
    assert index["docs"][0]["retrieval"] == EMPTY_RETRIEVAL
    assert index["stats"]["expandedDocs"] == index["stats"]["staleExpansions"] == 0


@pytest.mark.parametrize("phrases", [None, [], "not a list", [1]])
def test_valid_fingerprint_without_reviewed_phrases_needs_expansion(phrases):
    expansion = {**sampleExpansion(HEALTH), "expansions": phrases}
    assert expansionStatus(HEALTH, expansion) == "missing"
    index = buildSkillIndex(PROJECTION, {HEALTH["id"]: expansion}, **OPTIONS)
    assert index["docs"][0]["retrieval"] == EMPTY_RETRIEVAL


def test_fingerprint_and_lexical_js_unicode_semantics():
    skill = {
        "id": "acme/𐐀",
        "contributor": "acme",
        "name": "Café İ 𝔘",
        "title": "line\u2028end\u2029",
        "tags": ["\ue000", "𐐀", "É", "É", "a"],
        "description": 'quote " and slash \\ and \ud800',
        "genericSkillRef": "repo",
    }
    # Node JSON.stringify + SHA256: astral U+10400 sorts before BMP U+E000.
    assert expansionFingerprint(skill) == "sha256:eba46c7db771"
    assert expansionFingerprint(
        {**skill, "tags": skill["tags"][::-1], "level": "1★", "links": {}}
    ) == ("sha256:eba46c7db771")
    assert expansionFingerprint({**skill, "description": "changed"}) != expansionFingerprint(skill)
    lexical = {"id": "acme/\ue000", "contributor": "acme", "description": "xy",
               "name": "Café İ 𝔘 ＡＢＣ déjà-vu Straße ﬁle Ångström"}
    projection = {"awaitingClassification": [lexical, skill]}
    phrase = "CAFE Straße déjà x xy"
    index = buildSkillIndex(projection, {lexical["id"]: sampleExpansion(lexical, phrase)}, **OPTIONS)
    assert [doc["id"] for doc in index["docs"]] == [skill["id"], lexical["id"]]
    assert index["docs"][1]["retrieval"]["terms"] == ["cafe", "abc", "stra", "file", "ngstro"]
    data = serializeSkillIndex(index)
    assert "line\u2028end\u2029".encode() in data
    assert b"\\ud800" in data and "𐐀".encode() in data
    assert json.loads(data)["docs"][0]["description"] == skill["description"]


def test_deterministic_ordered_serialization():
    index = buildSkillIndex(PROJECTION, {}, **OPTIONS)
    data = serializeSkillIndex(index)
    reordered = {**PROJECTION, "buckets": {"testing": [HEALTH, NO_SOURCE]}}
    assert data == serializeSkillIndex(buildSkillIndex(reordered, None, **OPTIONS))
    assert b'"trustNumber": 70\n' in data
    assert b'"trustNumber": 70.0' not in data
    assert data.endswith(b"}\n")
    assert list(json.loads(data)["docs"][0]) == [
        "id",
        "name",
        "title",
        "contributor",
        "genericSkillRef",
        "catalogRef",
        "description",
        "tags",
        "links",
        "installable",
        "suiteComponents",
        "registryOnly",
        "classified",
        "level",
        "trust",
        "retrieval",
    ]
    assert serializeSkillIndex({"nums": [1e-6, 1e-7, 1e20, 1e21, -0.0]}) == (
        b'{\n  "nums": [\n    0.000001,\n    1e-7,\n    100000000000000000000,\n    1e+21,\n    0\n  ]\n}\n'
    )


def test_empty_and_rounding_half_up():
    index = buildSkillIndex({}, None, **OPTIONS)
    assert index["docs"] == []
    assert index["stats"] == {
        "docs": 0,
        "awaitingClassification": 0,
        "unreachable": 0,
        "missingTags": 0,
        "expandedDocs": 0,
        "staleExpansions": 0,
        "avgFieldLen": dict.fromkeys(
            (
                "name",
                "id",
                "title",
                "tags",
                "genericSkillRef",
                "expansions",
                "terms",
                "description",
            ),
            0,
        ),
    }
    docs = [
        {"id": f"a/{i}", "contributor": "a", "name": "A",
         "description": "one two" if i == 0 else "one"} for i in range(32)
    ]
    assert (
        buildSkillIndex({"awaitingClassification": docs}, {}, **OPTIONS)["stats"]["avgFieldLen"][
            "description"
        ]
        == 1.0313
    )


def test_freshness_classifies_routine_and_structural_drift():
    from gaia_cli.arborSkillIndex import evaluateSkillIndexFreshness

    base = buildSkillIndex(PROJECTION, None, **OPTIONS)
    moved = copy.deepcopy(base)
    moved["generatedAt"] = "2026-10-01T00:00:00.000Z"
    moved["docs"][0]["trust"].update(trustNumber=1, grade="C")
    material, blocking, routine = evaluateSkillIndexFreshness(base, moved)
    assert (material, blocking) == (False, []) and routine
    assert evaluateSkillIndexFreshness(base, base) == (False, [], [])

    edited = copy.deepcopy(base)
    edited["docs"][1]["description"] = "different"
    material, blocking, _ = evaluateSkillIndexFreshness(base, edited)
    assert material and any(row.startswith("acme/no-source") for row in blocking)
    removed = copy.deepcopy(base)
    removed["docs"].pop()
    assert evaluateSkillIndexFreshness(base, removed)[0] is True


@pytest.mark.parametrize("field,value", [
    ("description", None), ("description", ""), ("contributor", ""), ("contributor", None), ("name", ""),
])
def test_builder_refuses_records_the_named_schema_forbids(field, value):
    # registry/schema/namedSkill.schema.json requires name, contributor and a
    # description of at least 10 characters; nothing is invented for them here.
    bad = {**HEALTH, "contributor": "acme"}
    if value is None:
        bad.pop(field)
    else:
        bad[field] = value
    projection = {"buckets": {"testing": [bad]}, "awaitingClassification": []}
    with pytest.raises(ValueError, match="acme/health"):
        buildSkillIndex(projection, None, **OPTIONS)


def test_null_trust_magnitude_is_omitted_not_published_as_null():
    projection = {
        "buckets": {"testing": [{**NO_SOURCE, "trustMagnitude": None, "overallTrustGrade": "ungraded"}]},
        "awaitingClassification": [],
    }
    doc = buildSkillIndex(projection, None, **OPTIONS)["docs"][0]
    assert doc["trust"] == {"grade": "ungraded"}
    zero = {"buckets": {"testing": [{**NO_SOURCE, "trustMagnitude": 0}]}, "awaitingClassification": []}
    assert buildSkillIndex(zero, None, **OPTIONS)["docs"][0]["trust"] == {"trustNumber": 0}
