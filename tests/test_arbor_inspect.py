"""Tests for the read-only Arbor verbs `status` and `lint`.

Each section of the status report and each lint rule gets a passing and a failing
record. Neither verb may write a file or reach the operator gate.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path

import pytest

from gaia_cli.arbor import ArborError, importSource
from gaia_cli.arborInspect import (
    buildStatus,
    conclusionWords,
    lintExitCode,
    lintRecord,
    renderLint,
    renderStatus,
)
from gaia_cli.commands.dev.arborCmd import arborCommand

from test_arbor import (
    CANONICAL_BYTES,
    SKILL_HASH,
    declaration,
    edgeDeclaration,
    edgeInterpretation,
    edgeObservation,
    edgePair,
    interpretation,
    makeEdgeStore,
    receipt,
    writeRecord,
)

BASIS = "Read from owner/repo@" + "a" * 40 + ":skill/SKILL.md (sha256 " + "b" * 64 + ")."


def makeRoot(tmp_path: Path) -> Path:
    root = makeEdgeStore(tmp_path / "repo")
    source = root / "registry" / "nodes" / "basic" / "example-skill.json"
    source.write_bytes(CANONICAL_BYTES)
    return root


def recordsDir(tmp_path: Path) -> Path:
    directory = tmp_path / "records"
    directory.mkdir(exist_ok=True)
    return directory


def importRecord(root: Path, tmp_path: Path, name: str, record: dict) -> str:
    path, digest, created = importSource(writeRecord(recordsDir(tmp_path), name, record), root)
    assert created
    return digest


def snapshot(directory: Path) -> dict:
    return {
        str(path.relative_to(directory)): (
            hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "dir"
        )
        for path in sorted(directory.rglob("*"))
    }


def lint(tmp_path: Path, root: Path, record: dict, name: str = "candidate.json") -> dict:
    return lintRecord(writeRecord(recordsDir(tmp_path), name, record), root)


def rules(report: dict) -> list[str]:
    return [entry["rule"] for entry in report["warnings"]]


def populate(root: Path, tmp_path: Path) -> dict:
    """One claim with a receipt, one with none, one observed and interpreted edge, one bare edge."""

    declarationDigest = importRecord(root, tmp_path, "declaration.json", declaration())
    receiptDigest = importRecord(root, tmp_path, "receipt.json", receipt(declarationDigest))
    pairAB = edgePair(root, "edge-a", "edge-b")
    edgeDigest = importRecord(root, tmp_path, "edge.json", edgeDeclaration(root, pairAB))
    observationDigest = importRecord(
        root, tmp_path, "edge-obs.json", edgeObservation(edgeDigest, pairAB)
    )
    importRecord(
        root,
        tmp_path,
        "edge-int.json",
        edgeInterpretation(edgeDigest, pairAB, observationDigest, "inconclusive"),
    )
    pairCD = edgePair(root, "edge-c", "edge-d")
    importRecord(root, tmp_path, "edge-cd.json", edgeDeclaration(root, pairCD, "edge-declaration-cd"))
    return {
        "declaration": declarationDigest,
        "receipt": receiptDigest,
        "edge": edgeDigest,
        "observation": observationDigest,
    }


# status ----------------------------------------------------------------------------------


def testStatusOnAnEmptyStoreReportsZeros(tmp_path):
    root = makeRoot(tmp_path)
    report = buildStatus(root)
    assert report["report"] == "gaia.arbor-status/v1"
    assert report["subjects"]["pinned"] == 0
    assert report["declarations"]["count"] == 0
    assert report["edges"]["pairsEvaluated"] == 0
    assert report["awaitingCurator"] == []
    assert report["researchBacklog"]["count"] == 0
    assert "Arbor status" in renderStatus(report)


def testStatusTotalsCountEverySourceClass(tmp_path):
    root = makeRoot(tmp_path)
    populate(root, tmp_path)
    report = buildStatus(root)
    assert report["subjects"]["pinned"] == 5
    assert report["subjects"]["applicable"] == 5
    assert report["subjects"]["inapplicable"] == []
    assert report["declarations"] == {
        "count": 1,
        "claims": 2,
        "claimsByFacet": {"human-led": 1, "model-led": 1},
        "claimsBySupport": {"expert-declared": 2},
    }
    assert report["receipts"] == 1
    assert report["interpretations"] == 0
    assert report["edges"] == {
        "declarations": 2,
        "claims": 2,
        "byRelation": {"stabilizes": 2},
        "bySupport": {"expert-declared": 1, "inconclusive": 1},
        "observations": 1,
        "interpretations": 1,
        "pairsEvaluated": 1,
    }


def testAwaitingCuratorListsObservedClaimsWithoutAnActiveInterpretation(tmp_path):
    root = makeRoot(tmp_path)
    digests = populate(root, tmp_path)
    report = buildStatus(root)
    awaiting = report["awaitingCurator"]
    assert [(item["kind"], item["claimId"]) for item in awaiting] == [("claim", "human-review")]
    assert awaiting[0]["observationSources"] == [digests["receipt"]]
    # The interpreted edge is not awaiting; once its interpretation is absent it would be.
    assert all(item["kind"] != "edge" for item in awaiting)
    assert "observations " + digests["receipt"][:12] in renderStatus(report)


def testResearchBacklogListsClaimsAndEdgesWithoutObservations(tmp_path):
    root = makeRoot(tmp_path)
    populate(root, tmp_path)
    backlog = buildStatus(root)["researchBacklog"]
    assert backlog["count"] == 2
    labels = {(item["kind"], item["claimId"]) for item in backlog["items"]}
    assert labels == {("claim", "model-draft"), ("edge", "same-claim")}
    edge = next(item for item in backlog["items"] if item["kind"] == "edge")
    assert edge["pair"]["from"]["id"] == "edge-c"
    # The human table prints the count only unless a subject is named.
    assert "model-draft" not in renderStatus(buildStatus(root))
    assert "model-draft" in renderStatus(buildStatus(root, "example-skill"))


def testStaleOrInapplicableSplitsByObservations(tmp_path):
    root = makeRoot(tmp_path)
    populate(root, tmp_path)
    for skillId in ("edge-a", "edge-c"):
        path = root / "registry" / "nodes" / "basic" / f"{skillId}.json"
        path.write_bytes(
            json.dumps({"id": skillId, "type": "basic", "description": "changed behaviour"}).encode()
            + b"\n"
        )
    report = buildStatus(root)
    inapplicable = {entry["id"]: entry["reason"] for entry in report["subjects"]["inapplicable"]}
    assert inapplicable == {"edge-a": "behavior-changed", "edge-c": "behavior-changed"}
    stale = report["staleOrInapplicable"]
    withObservations = stale["withObservations"]
    withoutObservations = stale["withoutObservations"]
    assert [item["pair"]["from"]["id"] for item in withObservations] == ["edge-a"]
    assert withObservations[0]["inapplicableSubjects"][0]["reason"] == "behavior-changed"
    assert [item["pair"]["from"]["id"] for item in withoutObservations] == ["edge-c"]
    text = renderStatus(report)
    assert "1 with observations" in text and "1 without" in text


def testStatusPassingStoreHasNothingStale(tmp_path):
    root = makeRoot(tmp_path)
    populate(root, tmp_path)
    stale = buildStatus(root)["staleOrInapplicable"]
    assert stale == {"withObservations": [], "withoutObservations": []}


def testStatusSubjectViewAndUnknownSubject(tmp_path):
    root = makeRoot(tmp_path)
    digests = populate(root, tmp_path)
    report = buildStatus(root, "example-skill")
    detail = report["subject"]
    assert detail["id"] == "example-skill"
    assert detail["pins"][0]["contentSha256"] == SKILL_HASH
    assert detail["pins"][0]["applicability"]["applicable"] is True
    claims = {item["claimId"]: item for item in detail["claims"]}
    assert claims["human-review"]["observationSources"] == [digests["receipt"]]
    assert claims["model-draft"]["support"] == "expert-declared"
    assert detail["edges"] == []
    assert report["scope"] == {"subject": "example-skill"}
    edgeView = buildStatus(root, "edge-b")["subject"]
    assert [item["relation"] for item in edgeView["edges"]] == ["stabilizes"]
    with pytest.raises(ArborError, match="no Arbor records for subject"):
        buildStatus(root, "no-such-skill")


def testStatusCommandPrintsOneJsonObject(tmp_path, capsys):
    root = makeRoot(tmp_path)
    populate(root, tmp_path)
    args = argparse.Namespace(
        arbor_command="status", registry=str(root), json=True, subject=None
    )
    assert arborCommand(args) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["report"] == "gaia.arbor-status/v1"
    args.json = False
    assert arborCommand(args) == 0
    assert capsys.readouterr().out.startswith("Arbor status")


# lint: contract errors -------------------------------------------------------------------


def testLintReportsContractErrorsAndExitsOne(tmp_path):
    root = makeRoot(tmp_path)
    bad = receipt("1" * 64)
    del bad["provenance"]
    report = lint(tmp_path, root, bad)
    assert report["errors"] and report["errors"][0]["path"] == "$"
    assert "provenance" in report["errors"][0]["message"]
    assert lintExitCode(report, strict=False) == 1
    assert "error" in renderLint(report)


def testLintReportsUnreadableAndUnknownRecords(tmp_path):
    root = makeRoot(tmp_path)
    missing = lintRecord(tmp_path / "absent.json", root)
    assert missing["errors"] and lintExitCode(missing, False) == 1
    unknown = lint(tmp_path, root, {"schema": "gaia.not-arbor/v1"})
    assert "unsupported Arbor schema" in unknown["errors"][0]["message"]


def testLintCleanReceiptPassesWithoutWarnings(tmp_path):
    root = makeRoot(tmp_path)
    declarationDigest = importRecord(root, tmp_path, "declaration.json", declaration())
    report = lint(tmp_path, root, receipt(declarationDigest))
    assert report["errors"] == [] and report["warnings"] == []
    assert lintExitCode(report, strict=True) == 0


# lint: advisory rules --------------------------------------------------------------------


def testRuleADifferenceMustEqualTreatmentMinusControl(tmp_path):
    root = makeRoot(tmp_path)
    digest = importRecord(root, tmp_path, "declaration.json", declaration())
    bad = receipt(digest)
    bad["measurements"][0]["difference"] = 2.0  # treatment 2.0 - control 4.0 is -2.0
    report = lint(tmp_path, root, bad)
    assert rules(report) == ["a"]
    assert report["warnings"][0]["path"] == "$.measurements[0].difference"
    assert lintExitCode(report, strict=False) == 0
    assert lintExitCode(report, strict=True) == 1
    near = receipt(digest)
    near["measurements"][0]["difference"] = -2.0 + 1e-12
    assert lint(tmp_path, root, near)["warnings"] == []


def testRuleBCountOnOneArmOnly(tmp_path):
    root = makeRoot(tmp_path)
    digest = importRecord(root, tmp_path, "declaration.json", declaration())
    bad = receipt(digest)
    del bad["measurements"][0]["treatment"]["count"]
    report = lint(tmp_path, root, bad)
    assert rules(report) == ["b"]
    assert "control arm only" in report["warnings"][0]["message"]
    both = receipt(digest)
    del both["measurements"][0]["treatment"]["count"]
    del both["measurements"][0]["control"]["count"]
    assert lint(tmp_path, root, both)["warnings"] == []


def testRuleCObservationBeforeDeclarationAndMissingTarget(tmp_path):
    root = makeRoot(tmp_path)
    digest = importRecord(root, tmp_path, "declaration.json", declaration())
    early = receipt(digest)
    early["provenance"]["observedAt"] = "2026-08-24T09:59:59Z"  # declaredAt is 10:00:00Z
    report = lint(tmp_path, root, early)
    assert rules(report) == ["c"]
    assert report["warnings"][0]["path"] == "$.provenance.observedAt"
    unknownTarget = lint(tmp_path, root, receipt("9" * 64), "unknown.json")
    assert unknownTarget["warnings"] == []
    assert [note["message"] for note in unknownTarget["notes"]] == [
        "target declaration not in the store"
    ]


def testRuleCAppliesToEdgeObservations(tmp_path):
    root = makeRoot(tmp_path)
    pair = edgePair(root)
    digest = importRecord(root, tmp_path, "edge.json", edgeDeclaration(root, pair))
    early = edgeObservation(digest, pair)
    early["provenance"]["observedAt"] = "2026-08-31T00:00:00Z"  # declaredAt is 2026-09-01
    assert rules(lint(tmp_path, root, early)) == ["c"]
    assert lint(tmp_path, root, edgeObservation(digest, pair), "later.json")["warnings"] == []


def testRuleDConclusionWordsInAConclusionFreeRecord(tmp_path):
    root = makeRoot(tmp_path)
    digest = importRecord(root, tmp_path, "declaration.json", declaration())
    bad = receipt(digest)
    bad["control"]["definition"] = "The same tasks; the skill Improves review quality."
    bad["benchmark"]["id"] = "skill-shows-that-it-wins"
    bad["measurements"][0]["unit"] = "significantly fewer errors"
    bad["provenance"]["artifacts"][0]["uri"] = "fixture://run/better"
    report = lint(tmp_path, root, bad)
    found = {(entry["path"], entry["message"].split("'")[1].lower()) for entry in report["warnings"]}
    assert found == {
        ("$.control.definition", "improves"),
        ("$.benchmark.id", "wins"),  # "shows-that" is not the phrase "shows that"
        ("$.measurements[0].unit", "significantly"),
        ("$.provenance.artifacts[0].uri", "better"),
    }
    assert set(rules(report)) == {"d"}


def testRuleDMatchesPhrasesAndIgnoresPartialWords(tmp_path):
    root = makeRoot(tmp_path)
    digest = importRecord(root, tmp_path, "declaration.json", declaration())
    phrase = receipt(digest)
    phrase["treatment"]["definition"] = "Shows   that the capability fails to load."
    words = [entry["message"].split("'")[1].lower() for entry in lint(tmp_path, root, phrase)["warnings"]]
    assert words == ["shows   that", "fails to"]
    clean = receipt(digest)
    clean["treatment"]["definition"] = "Betterment, winsome, unimproved and showsthat are not whole words."
    assert lint(tmp_path, root, clean, "clean.json")["warnings"] == []
    assert "fails to" in conclusionWords and "shows that" in conclusionWords


def testRuleDDoesNotScanDeclarationsWhichMayStateHypotheses(tmp_path):
    root = makeRoot(tmp_path)
    record = declaration()
    record["claims"][0]["rationale"] = "The reviewer is better placed to decide."
    report = lint(tmp_path, root, record)
    assert "d" not in rules(report)


def testRuleEDuplicateArtifactUriOrSha(tmp_path):
    root = makeRoot(tmp_path)
    digest = importRecord(root, tmp_path, "declaration.json", declaration())
    bad = receipt(digest)
    artifact = bad["provenance"]["artifacts"][0]
    bad["provenance"]["artifacts"].append({"uri": artifact["uri"], "sha256": "8" * 64})
    bad["provenance"]["artifacts"].append({"uri": "fixture://other", "sha256": artifact["sha256"]})
    report = lint(tmp_path, root, bad)
    assert rules(report) == ["e", "e"]
    assert [entry["path"] for entry in report["warnings"]] == [
        "$.provenance.artifacts[1].uri",
        "$.provenance.artifacts[2].sha256",
    ]
    distinct = receipt(digest)
    distinct["provenance"]["artifacts"].append({"uri": "fixture://other", "sha256": "8" * 64})
    assert lint(tmp_path, root, distinct, "distinct.json")["warnings"] == []


def testRuleFClaimBasisNeedsACitedInstructionSource(tmp_path):
    root = makeRoot(tmp_path)
    report = lint(tmp_path, root, declaration())
    assert rules(report) == ["f", "f"]
    assert report["warnings"][0]["path"] == "$.claims[0].authority.basis"
    cited = declaration()
    for claim in cited["claims"]:
        claim["authority"]["basis"] = BASIS
    assert lint(tmp_path, root, cited, "cited.json")["warnings"] == []
    edge = edgeDeclaration(root)
    assert rules(lint(tmp_path, root, edge, "edge.json")) == ["f"]
    edge["claims"][0]["authority"]["basis"] = BASIS
    assert lint(tmp_path, root, edge, "edge-cited.json")["warnings"] == []


@pytest.mark.parametrize(
    "actor",
    ["Claude Sonnet 5.5", "codex-agent", "gaia-bot", "lead agent (opus)"],
)
def testRuleGAgentOnlyInterpretationActor(tmp_path, actor):
    root = makeRoot(tmp_path)
    record = interpretation("1" * 64, "2" * 64)
    record["authority"]["actor"] = actor
    report = lint(tmp_path, root, record)
    assert rules(report) == ["g"]
    assert "this actor reads as an agent" in report["warnings"][0]["message"]
    edge = edgeInterpretation("1" * 64, edgePair(root), "2" * 64)
    edge["authority"]["actor"] = actor
    assert rules(lint(tmp_path, root, edge, "edge.json")) == ["g"]


@pytest.mark.parametrize(
    "actor",
    ["project owner (some-handle)", "gaia-curator/alex", "human curator with Claude as drafter"],
)
def testRuleGNamedPersonPasses(tmp_path, actor):
    root = makeRoot(tmp_path)
    record = interpretation("1" * 64, "2" * 64)
    record["authority"]["actor"] = actor
    assert "g" not in rules(lint(tmp_path, root, record))


def testRuleHNoteWhenIdenticalBytesAreAlreadyStored(tmp_path):
    root = makeRoot(tmp_path)
    record = declaration()
    fresh = lint(tmp_path, root, record)
    assert not any("already stored" in note["message"] for note in fresh["notes"])
    importRecord(root, tmp_path, "declaration.json", record)
    stored = lint(tmp_path, root, copy.deepcopy(record), "again.json")
    assert any("identical bytes are already stored" in note["message"] for note in stored["notes"])
    assert lintExitCode(stored, strict=True) == 1  # the notes do not matter; rule f warnings do


# neither verb writes or reaches the gate ---------------------------------------------------


def testNeitherVerbWritesAnyFile(tmp_path):
    root = makeRoot(tmp_path)
    digests = populate(root, tmp_path)
    candidate = writeRecord(recordsDir(tmp_path), "candidate.json", receipt(digests["declaration"]))
    before = snapshot(tmp_path)
    buildStatus(root)
    buildStatus(root, "example-skill")
    lintRecord(candidate, root)
    lintRecord(tmp_path / "absent.json", root)
    for strict in (False, True):
        for emitJson in (False, True):
            arborCommand(
                argparse.Namespace(
                    arbor_command="lint", registry=str(root), input=str(candidate),
                    json=emitJson, strict=strict,
                )
            )
            arborCommand(
                argparse.Namespace(
                    arbor_command="status", registry=str(root), json=emitJson, subject=None
                )
            )
    assert snapshot(tmp_path) == before


def testNeitherVerbCallsTheOperatorGate(tmp_path, monkeypatch, capsys):
    import gaia_cli.authz
    import gaia_cli.canonicalTransaction
    from gaia_cli.main import get_parser
    from gaia_cli.commands import discover_commands

    def refuse(*args, **kwargs):
        raise AssertionError("the operator gate or canonical writer lock was called")

    monkeypatch.setattr(gaia_cli.authz, "require_operator", refuse)
    monkeypatch.setattr(gaia_cli.canonicalTransaction, "canonicalTransactionLock", refuse)
    root = makeRoot(tmp_path)
    digests = populate(root, tmp_path)
    candidate = writeRecord(recordsDir(tmp_path), "candidate.json", receipt(digests["declaration"]))
    parser, _ = get_parser()
    command = discover_commands()["dev"]
    before = snapshot(tmp_path)
    for argv in (
        ["dev", "arbor", "status"],
        ["dev", "arbor", "status", "--json", "--subject", "example-skill"],
        ["dev", "arbor", "lint", str(candidate)],
        ["dev", "arbor", "lint", str(candidate), "--json", "--strict"],
    ):
        args = parser.parse_args(["--registry", str(root), *argv])
        args.registry = str(root)
        assert command.execute(args) in (0, None)
    capsys.readouterr()
    assert snapshot(tmp_path) == before
    # Control: a mutating verb does reach the gate under the same patch.
    replayArgs = parser.parse_args(["--registry", str(root), "dev", "arbor", "replay"])
    replayArgs.registry = str(root)
    with pytest.raises(AssertionError, match="operator gate"):
        command.execute(replayArgs)
