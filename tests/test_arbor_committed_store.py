"""Doctrine invariants over the committed Arbor store.

`tests/test_arbor.py` proves the contracts on synthetic fixtures. This file
replays the real `registry/arbor` sources and asserts what the declaration-first
doctrine promises about them, so admitting declarations can never quietly turn
into claiming measurements:

* an un-interpreted claim or edge projects `expert-declared`, and nothing else;
* a declared edge is a hypothesis and never counts as evaluated coverage;
* the Hell-Heaven lens stays absent until an acceptance source exists;
* replay never alters an immutable source.

The store is copied to a temporary root first. Since #2441 the committed runtime
and edge projections follow only the behavioural identity of each pinned
subject, so they are compared byte-for-byte with a fresh replay as well, and
every seeded subject must carry a pin and a verified instruction baseline.
"""

from __future__ import annotations

import json
import hashlib
import shutil
from pathlib import Path

import pytest

from gaia_cli.arbor import (
    ArborError,
    DECLARATION_SCHEMA,
    EDGE_DECLARATION_SCHEMA,
    EDGE_INTERPRETATION_SCHEMA,
    EDGE_OBSERVATION_SCHEMA,
    HH_ACCEPTANCE_SCHEMA,
    INTERPRETATION_SCHEMA,
    allSourceRecords,
    behavioralDigest,
    canonicalSkillPath,
    pairKey,
    readJson,
    replay,
)

REPO = Path(__file__).parents[1]
GOVERNED_SUPPORT = {
    "benchmark-confirmed",
    "benchmark-qualified",
    "benchmark-revised",
    "inconclusive",
}


def subjects(sources: dict) -> set[str]:
    ids = {record["skill"]["id"] for record in sources[DECLARATION_SCHEMA].values()}
    for record in sources[EDGE_DECLARATION_SCHEMA].values():
        ids.update(endpoint["id"] for endpoint in record["pair"].values())
    ids.update(record["subject"]["id"] for record in sources[HH_ACCEPTANCE_SCHEMA].values())
    return ids


def fileDigests(root: Path) -> dict[str, str]:
    return {
        str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*.json"))
    }


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    """Replay the committed sources in an isolated copy of the store."""

    root = tmp_path_factory.mktemp("committed-arbor")
    shutil.copytree(REPO / "registry" / "arbor", root / "registry" / "arbor")
    committedGenerated = {
        **fileDigests(root / "registry" / "arbor" / "runtime"),
        "edges.json": hashlib.sha256(
            (root / "registry" / "arbor" / "edges.json").read_bytes()
        ).hexdigest(),
    }
    committed = allSourceRecords(REPO)
    for skillId in sorted(subjects(committed)):
        try:
            source = canonicalSkillPath(skillId, REPO)
        except ArborError:
            # A subject whose canonical record was later removed is immutable
            # history; replay must still succeed without it.
            continue
        target = root / source.relative_to(REPO)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)

    arbor = root / "registry" / "arbor"
    before = fileDigests(arbor / "sources")
    committedProfiles = fileDigests(arbor / "profiles")
    replay(root)
    return {
        "root": root,
        "arbor": arbor,
        "sources": allSourceRecords(root),
        "sourceDigestsBefore": before,
        "committedProfiles": committedProfiles,
        "committedGenerated": committedGenerated,
    }


def runtimes(store: dict) -> list[dict]:
    return [readJson(path) for path in sorted((store["arbor"] / "runtime").rglob("*.json"))]


def test_replay_leaves_every_immutable_source_untouched(store):
    assert store["sourceDigestsBefore"], "the committed Arbor store has no sources"
    assert fileDigests(store["arbor"] / "sources") == store["sourceDigestsBefore"]


def test_committed_profiles_match_a_fresh_replay(store):
    # Profiles are built from immutable sources only, so unlike the runtime and
    # edge projections they must be byte-identical to a fresh replay.
    assert fileDigests(store["arbor"] / "profiles") == store["committedProfiles"]


def test_claims_without_a_governed_interpretation_stay_expert_declared(store):
    interpreted = {
        (record["target"]["declarationSha256"], record["target"]["claimId"])
        for record in store["sources"][INTERPRETATION_SCHEMA].values()
    }
    seen = 0
    for path in sorted((store["arbor"] / "profiles").rglob("*.json")):
        for claim in readJson(path)["claims"]:
            seen += 1
            target = (claim["declarationSource"], claim["id"])
            if target in interpreted:
                assert claim["support"] in GOVERNED_SUPPORT
                assert claim["interpretationSource"] is not None
            else:
                assert claim["support"] == "expert-declared", claim["id"]
                assert claim["interpretationSource"] is None, claim["id"]
    declared = sum(len(record["claims"]) for record in store["sources"][DECLARATION_SCHEMA].values())
    assert seen == declared


def test_declared_edges_are_hypotheses_and_never_count_as_evaluated(store):
    index = readJson(store["arbor"] / "edges.json")
    observedPairs = {
        pairKey(record["pair"])
        for record in store["sources"][EDGE_OBSERVATION_SCHEMA].values()
    }
    interpreted = {
        (record["target"]["declarationSha256"], record["target"]["claimId"])
        for record in store["sources"][EDGE_INTERPRETATION_SCHEMA].values()
    }
    assert index["coverage"]["absenceMeaning"] == "not-evaluated"
    assert index["coverage"]["pairsEvaluated"] == len(observedPairs)
    declared = sum(
        len(record["claims"]) for record in store["sources"][EDGE_DECLARATION_SCHEMA].values()
    )
    assert len(index["edges"]) == declared
    for edge in index["edges"]:
        target = (edge["target"]["declarationSha256"], edge["target"]["claimId"])
        assert edge["structuralOverlap"] == "not-evaluated"
        if target not in interpreted:
            assert edge["support"] == "expert-declared", edge["edgeKey"]
            assert edge["interpretationSource"] is None, edge["edgeKey"]


def test_hell_heaven_lens_is_absent_without_an_acceptance_source(store):
    accepted = {
        (record["subject"]["id"], record["subject"]["contentSha256"])
        for record in store["sources"][HH_ACCEPTANCE_SCHEMA].values()
    }
    records = runtimes(store)
    assert records, "replay produced no runtime aggregate"
    for runtime in records:
        subject = (runtime["subject"]["id"], runtime["subject"]["contentSha256"])
        lens = runtime["lenses"]["hellHeaven"]
        # No accepted HH payload contract exists, so a result is never projected.
        assert lens["result"] is None
        if subject not in accepted:
            assert lens["status"] == "absent-no-accepted-record"
            assert lens["sourceDigest"] is None


APPLICABLE_INSTRUCTION = {"no-instruction-link", "immutable-ref", "baseline-observed"}


def expectedInstructionStatus(subject: dict, store: dict) -> str:
    """The instruction status the committed inputs call for, worked out here.

    Read from the same two inputs the projection reads and nothing it writes: the
    pin (the kind of instruction link) and the committed instruction observations
    for this subject version. The rule is the one in registry/arbor/README.md:
    no link; a link that cannot be observed; an observation that could not fetch
    the bytes; a drift check whose bytes differ from the baseline; a commit link;
    a mutable link with a baseline; a mutable link nobody has observed.
    """
    pinFile = store["arbor"] / "pins" / subject["id"] / f'{subject["contentSha256"]}.json'
    refKind = readJson(pinFile)["instruction"]["refKind"] if pinFile.exists() else "none"
    directory = store["arbor"] / "instruction-observations" / subject["id"] / subject["contentSha256"]
    observations = [readJson(path) for path in sorted(directory.glob("*.json"))] if directory.is_dir() else []
    baselines = [item["observed"]["sha256"] for item in observations if item["purpose"] == "baseline"]
    baseline = baselines[0] if baselines else None
    drift = [item for item in observations if item["purpose"] == "drift-check"]
    if refKind == "none":
        return "no-instruction-link"
    if refKind == "unobservable":
        return "instruction-unobservable"
    if any(item["observed"]["status"] == "unavailable" for item in drift):
        return "instruction-unavailable"
    if baseline is not None and any(item["observed"]["sha256"] != baseline for item in drift):
        return "instruction-changed"
    if refKind == "commit":
        return "immutable-ref"
    return "baseline-observed" if baseline is not None else "mutable-ref-unobserved"


def pinStillHolds(subject: dict, store: dict) -> bool:
    """Whether knowledge pinned to this subject still describes the current skill.

    The pinned ``contentSha256`` is the immutable hash of the whole canonical file at
    pin time. That file also carries prestige and history (evidence, timeline, level,
    trust), so the projection does not compare bytes: it compares the behavioural
    identity recorded in the pin with the same reduction of the current file
    (registry/arbor/README.md, #2441). A prestige-only edit therefore keeps the pin;
    a behavioural edit, a missing file or unknown instructions release it.

    Nothing here is read back from the runtime under test: the answer comes from the
    pin, the canonical file and the committed instruction observations.
    """
    try:
        current = canonicalSkillPath(subject["id"], store["root"]).read_bytes()
    except (ArborError, OSError):
        return False
    pinFile = store["arbor"] / "pins" / subject["id"] / f'{subject["contentSha256"]}.json'
    if pinFile.exists():
        same = behavioralDigest(subject["id"], current) == readJson(pinFile)["identity"]["behavioralSha256"]
    else:
        # Without a pin only the exact bytes can be trusted.
        same = hashlib.sha256(current).hexdigest() == subject["contentSha256"]
    return same and expectedInstructionStatus(subject, store) in APPLICABLE_INSTRUCTION


def test_runtime_reports_the_instruction_status_its_inputs_call_for(store):
    # The projection may not report an applicable instruction as unknown, nor the reverse:
    # its status and its applicable flag must equal what the pin, the canonical file and
    # the observations give when worked out independently.
    seen = set()
    for runtime in runtimes(store):
        subject = runtime["subject"]
        expected = expectedInstructionStatus(subject, store)
        seen.add(expected)
        assert runtime["applicability"]["instruction"]["status"] == expected, subject
        assert runtime["applicability"]["applicable"] is pinStillHolds(subject, store), subject
    assert seen & APPLICABLE_INSTRUCTION, "the committed store exercises an applicable instruction status"


def test_every_edge_endpoint_sees_its_interaction_and_no_other(store):
    index = readJson(store["arbor"] / "edges.json")
    expected: dict[tuple[str, str], set[str]] = {}
    for edge in index["edges"]:
        for endpoint in edge["pair"].values():
            expected.setdefault((endpoint["id"], endpoint["contentSha256"]), set()).add(edge["edgeKey"])
    bySubject = {
        (runtime["subject"]["id"], runtime["subject"]["contentSha256"]): runtime
        for runtime in runtimes(store)
    }
    # An endpoint with no runtime aggregate would hide its interactions entirely.
    assert set(expected) <= set(bySubject)
    for subject, runtime in bySubject.items():
        lens = runtime["lenses"]["interactions"]
        keys = {edge["edgeKey"] for edge in lens["edges"]}
        wanted = expected.get(subject, set())
        pinHolds = pinStillHolds(runtime["subject"], store)
        if wanted and pinHolds:
            # The lens may not silently drop a relation whose pin still holds.
            assert lens["status"] == "present", subject
            assert keys == wanted
        elif wanted:
            assert lens["status"] == "absent-subject-version-mismatch", subject
            assert keys == set()
        else:
            assert lens["status"] == "absent-no-accepted-record", subject
            assert keys == set()


def test_committed_runtime_and_edges_match_a_fresh_replay(store):
    fresh = {
        **fileDigests(store["arbor"] / "runtime"),
        "edges.json": hashlib.sha256((store["arbor"] / "edges.json").read_bytes()).hexdigest(),
    }
    assert fresh == store["committedGenerated"]


# Explicit exceptions to the strict "every pinned subject stays applicable" rule.
# Arbor fails closed (registry/arbor/README.md, "Behavioural identity and
# applicability"): a pinned subject whose canonical bytes changed behaviourally
# becomes inapplicable, and its claims return only through a future governed
# declaration. These changes were ruled in #2527 and are the honest state:
#   garrytan/cso                  HOLD-050: links.github pinned to a historical
#                                 blob and the skill frozen.
#   mattpocock/diagnosing-bugs    DEF-1: joined the engineering nested suite,
#                                 so the build injects suiteRef.
#   garrytan/gstack               HOLD-047 (founder ruling 2026-12-02): five
#                                 components became unranked support pieces, so
#                                 suiteComponents changed.
#   huggingface/huggingface-llm-trainer
#                                 HOLD-055 (founder card hold055 "cli-docs-link",
#                                 2026-12-01): the dead links.github was dropped,
#                                 links.docs points at the pinned Space SKILL.md
#                                 and the record became installable: false.
# Keyed on the old pinned contentSha256 so no other subject or version slips in.
BEHAVIOR_CHANGED_SUBJECTS = frozenset({
    ("garrytan/cso", "322f0a0f31931a7b6313b173c6ab5b779ed9a5ddfde9378a7f1559e6f9e19cfc"),
    ("mattpocock/diagnosing-bugs", "df77b1351da3886ab547a226d8d0b33a00842bca1e541b805b4e0169e7453972"),
    ("garrytan/gstack", "defd78bb88fda1f14e66274aab7a86361550bee540a57337d025bc1990a88694"),
    ("huggingface/huggingface-llm-trainer", "2049574b22c767a5f6e88cd7a669c6843cbcaf239deff3437b3a3b617d28ec7a"),
})

# Pinned subjects whose canonical record was removed by a founder ruling. The
# Arbor store is immutable history, so removal keeps the declaration, pin and
# observations; replay projects the subject as canonical "missing" and
# inapplicable. Nothing is deleted from the store.
#   gaiabot/gaia-triage           HOLD-082 (#2527): `gaia dev rm`, not a skill;
#                                 mbtiongson1/gaia-triage stays.
#   firecrawl/firecrawl-build-onboarding
#                                 HOLD-047 (#2527, founder ruling 2026-12-02):
#                                 migrated to an unranked support piece of
#                                 firecrawl/firecrawl-skills (`gaia dev support migrate`).
#   garrytan/gstack-upgrade       HOLD-047: same, support piece of garrytan/gstack.
#   gsd-build/gsd-ship            HOLD-037: `gaia dev rename` to open-gsd/gsd-ship.
#                                 Declarations bind the exact old id; carrying the
#                                 guidance needs a new declaration for the new id.
REMOVED_SUBJECTS = frozenset({
    ("gaiabot/gaia-triage", "81f6312190d3e35fdb73acd6343eafc20b0bb328f0d80917d858d549faf682c9"),
    ("firecrawl/firecrawl-build-onboarding", "5885e7a769f2e58afa971e67bf87378bfb08e382fbf358bac44f6fd83e146577"),
    ("garrytan/gstack-upgrade", "2d966a9b14f237b4a2e53c4cfd61e0f44b93a81d8460486fde0960894260aef6"),
    ("gsd-build/gsd-ship", "29c94c10d8bee5c32d9637fad9bb50b0a1ee874ce3d7a213b13990e6c7bf6be8"),
})


def test_every_subject_is_pinned_and_seeded_subjects_have_a_baseline(store):
    pins = {path.parent.relative_to(store["arbor"] / "pins").as_posix() for path in (store["arbor"] / "pins").rglob("*.json")}
    assert subjects(store["sources"]) <= pins
    seenChanged = set()
    seenRemoved = set()
    recordedDrift = {}
    for path in sorted((store["arbor"] / "instruction-observations").rglob("*.json")):
        observation = json.loads(path.read_text(encoding="utf-8"))
        if observation["purpose"] == "drift-check":
            gone = observation["observed"]["status"] == "unavailable"
            recordedDrift[observation["skill"]["id"], observation["skill"]["contentSha256"]] = (
                "instruction-unavailable" if gone else "instruction-changed"
            )
    for runtime in runtimes(store):
        applicability = runtime["applicability"]
        subject = (runtime["subject"]["id"], runtime["subject"]["contentSha256"])
        if subject in BEHAVIOR_CHANGED_SUBJECTS:
            seenChanged.add(subject)
            # The ruled changes have landed (#2580, #2581, HOLD-047): the old pins are
            # exactly inapplicable and behavior-changed. Nothing else passes.
            assert (applicability["applicable"], applicability["canonical"]) == (
                False,
                "behavior-changed",
            ), runtime["subject"]
        elif subject in REMOVED_SUBJECTS:
            seenRemoved.add(subject)
            with pytest.raises(ArborError):
                canonicalSkillPath(subject[0], REPO)
            assert (applicability["applicable"], applicability["canonical"]) == (
                False,
                "missing",
            ), runtime["subject"]
        elif subject in recordedDrift:
            # A maintainer recorded that upstream moved on (`upstream-check --record`, #2505).
            assert (applicability["applicable"], applicability["instruction"]["status"]) == (
                False,
                recordedDrift[subject],
            ), runtime["subject"]
        elif runtime["subject"]["id"] != "obra/receiving-code-review":
            assert applicability["applicable"] is True, runtime["subject"]
            expectedStatus = (
                "immutable-ref"
                if applicability["instruction"]["refKind"] == "commit"
                else "baseline-observed"
            )
            assert applicability["instruction"]["status"] == expectedStatus, runtime["subject"]
    assert seenChanged == BEHAVIOR_CHANGED_SUBJECTS
    assert seenRemoved == REMOVED_SUBJECTS
