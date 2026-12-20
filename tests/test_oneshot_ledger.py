"""Issue-first one-shot ledger, forecast and grant (RFC #2722 / #2723).

Fixtures only: no GitHub writes and no registry mutation. The grant rendered
by the CLI module must be the exact shape the merge gate accepts.
"""
from __future__ import annotations

import datetime
import json
from pathlib import Path

import pytest

from gaia_cli import oneshot
from scripts.pr_merge_authorization import evaluate

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ["https://github.com/Example/Skill", "other/repo"]


def ledger():
    return oneshot.newLedger(SOURCES)


def testRunIdIsContentAddressedAndOrderIndependent():
    a = oneshot.runIdFor(["https://github.com/Example/Skill/blob/main/SKILL.md", "other/repo"])
    b = oneshot.runIdFor(["other/repo.git", "example/skill"])
    assert a == b and a.startswith("oneshot-")
    assert oneshot.runIdFor(["other/repo"]) != a
    with pytest.raises(ValueError):
        oneshot.normalizeSource("https://gitlab.com/x")


def testStepsAdvanceOnlyInOrderAndReceiptsChain():
    run = ledger()
    oneshot.markStep(run, "declare", "done")
    with pytest.raises(ValueError):
        oneshot.markStep(run, "issue", "done")
    oneshot.markStep(run, "search", "done")
    assert oneshot.verifyReceiptChain(run) == []
    run["receipts"][0]["payload"]["state"] = "forged"
    assert oneshot.verifyReceiptChain(run)


def withCandidates():
    run = ledger()
    run["intakeIssue"] = {"action": "reuse", "number": 12}
    run["candidates"] = [{"candidateId": "example/skill"}, {"candidateId": "other/repo"}]
    return run


def testDecisionsNeedRationaleAndValidTopology():
    run = withCandidates()
    with pytest.raises(ValueError):
        oneshot.decide(run, "example/skill", "MAP", "short")
    with pytest.raises(ValueError):
        oneshot.decide(run, "example/skill", "MAP", "maps cleanly onto the existing capability")
    with pytest.raises(ValueError):
        oneshot.decide(run, "example/skill", "NEW_FUSION", "fuses two existing capabilities into one",
                       proposal={"id": "x", "name": "X", "prerequisites": ["a"]})
    record = oneshot.decide(run, "example/skill", "NEW_GENERIC", "no existing generic covers this capability",
                            proposal={"id": "sprite-stacking", "name": "Sprite Stacking"})
    assert record["adversarialReviewRequired"] is True and record["authority"] == "pending founder L4"
    acct = oneshot.accounting(run)
    assert acct["undecided"] == ["other/repo"] and not acct["complete"]
    oneshot.decide(run, "other/repo", "REJECT", "product-coupled wrapper without generalization")
    acct = oneshot.accounting(run)
    assert acct["complete"] and acct["proceeding"] == ["example/skill"]


def testForecastSeparatesVerifiedFromProvisionalAndIsNeverCanonical():
    rows = [
        {"type": "github-stars-own", "source": "https://github.com/e/s", "stars": 1000, "claimStatus": "verified"},
        {"type": "repo-own", "source": "https://github.com/e/s", "commits": 816, "contributors": 2,
         "claimStatus": "inferred"},
        {"type": "social-signal", "source": "https://youtu.be/x", "views": 0, "claimStatus": "unknown"},
    ]
    result = oneshot.forecast(rows, blobVerified=True)
    assert result["canonical"] is False and result["scope"] == "named-own/proposal"
    assert result["genericResolution"] == "not evaluated"
    assert result["verifiedOnly"]["tm"] == pytest.approx(70.0)
    assert result["withProvisional"]["tm"] == pytest.approx(77.248)
    assert result["verifiedOnly"]["grade"] == "B" and result["verifiedOnly"]["maxStars"] == 3
    assert result["unknownTypes"] == ["social-signal"]
    unblobbed = oneshot.forecast(rows)
    assert unblobbed["verifiedOnly"]["maxStars"] == 2 and "Star Bar" in unblobbed["verifiedOnly"]["limits"][0]
    with pytest.raises(ValueError):
        oneshot.forecast([{"type": "repo-own"}])


def testTopologyRetrievalIsDeterministic():
    generics = [
        {"id": "pixel-art", "name": "Pixel Art", "type": "basic", "prerequisites": [],
         "text": "Pixel Art create pixel art sprites for games"},
        {"id": "video-editing", "name": "Video Editing", "type": "basic", "prerequisites": [],
         "text": "Video Editing edit short video clips captions"},
    ]
    cand = {"name": "sprite-stacking", "description": "Makes fake-3D rotatable pixel art sprites for games"}
    first = oneshot.retrieveTopology(cand, generics)
    assert first[0]["genericId"] == "pixel-art" and first == oneshot.retrieveTopology(cand, generics)


def testIntakeIssueReuseCreateAndAmbiguity():
    run = ledger()
    owned = {"number": 5, "state": "open", "labels": ["intake"], "authorAssociation": "OWNER"}
    assert oneshot.ensureIntakeIssue(run, {"byRun": [owned]}, apply=False) == {"action": "reuse", "number": 5}
    decoy = {"number": 6, "state": "open", "labels": ["intake"], "authorAssociation": "NONE"}
    assert oneshot.ensureIntakeIssue(run, {"byRun": [decoy, dict(decoy, number=7)]}, apply=False)["action"] == "would-create"
    with pytest.raises(ValueError, match="search failed"):
        oneshot.ensureIntakeIssue(run, {"byRun": [], "errors": ["byRun: CalledProcessError"]}, apply=True)
    planned = oneshot.ensureIntakeIssue(run, {"byRun": [{"number": 4, "state": "closed"}]}, apply=False)
    assert planned["action"] == "would-create" and f"runId={run['runId']}" in planned["body"]
    with pytest.raises(ValueError):
        oneshot.ensureIntakeIssue(run, {"byRun": [dict(owned, number=1), dict(owned, number=2)]}, apply=False)
    calls = []

    def fakeGh(args):
        calls.append(args)
        return json.dumps({"number": 99})

    created = oneshot.ensureIntakeIssue(run, {"byRun": []}, apply=True, gh=fakeGh)
    assert created["number"] == 99 and calls[0][1].endswith("/issues")


def testSearchRegistryFindsExistingRepository(tmp_path):
    named = tmp_path / "registry" / "named" / "example"
    named.mkdir(parents=True)
    (named / "skill.md").write_text("links:\n  github: https://github.com/example/skill/blob/main/SKILL.md\n")
    hits = oneshot.searchRegistry(["example/skill", "other/repo"], tmp_path)
    assert hits == {"example/skill": ["registry/named/example/skill.md"], "other/repo": []}


def testGrantRequiresInvocationAndBoundedLifetime():
    run = ledger()
    with pytest.raises(ValueError):
        oneshot.renderGrant(run, invocation="please merge")
    with pytest.raises(ValueError):
        oneshot.renderGrant(run, invocation="/gaia-full-pipeline --oneshot a/b", days=30)


def testRenderedGrantIsAcceptedByTheMergeGate():
    run = ledger()
    run["intakeIssue"] = {"action": "adopt", "number": 77}
    granted = datetime.datetime(2026, 12, 20, tzinfo=datetime.timezone.utc)
    grant = oneshot.renderGrant(run, invocation="/gaia-full-pipeline --oneshot example/skill other/repo",
                                now=granted)
    head = "a" * 40
    body = "Promotion\n\n" + oneshot.prTrailers(run, "executor-1")
    snap = {
        "pullRequest": {"state": "open", "isDraft": False, "headSha": head, "baseSha": "c" * 40,
                        "headRepo": oneshot.REPOSITORY, "baseRepo": oneshot.REPOSITORY, "baseRef": "main",
                        "changedFiles": 1, "body": body, "headRef": "review/meta/intake-77", "author": "founder"},
        "files": ["registry/named/example/skill.md"], "previousFiles": [], "filePatches": {},
        "diffRange": {"baseSha": "c" * 40, "headSha": head},
        "recheck": {"headSha": head, "baseSha": "c" * 40, "baseRef": "main"},
        "baseRules": [{"type": "required_status_checks"}],
        "grantIssue": {"number": 77, "labels": ["oneshot:authorized"],
                       "comments": [{"id": 1, "author": "founder", "body": oneshot.grantComment(grant),
                                     "createdAt": "2026-12-20T00:00:30Z", "updatedAt": "2026-12-20T00:00:30Z"}],
                       "labelEvents": [{"event": "labeled", "label": "oneshot:authorized", "actor": "founder",
                                        "createdAt": "2026-12-20T00:01:00Z"}]},
        "prComments": [{"id": 2, "author": "founder", "createdAt": "2026-12-20T01:00:00Z",
                        "updatedAt": "2026-12-20T01:00:00Z",
                        "body": oneshot.reviewMarker(head, "approve", "reviewer-1")}],
        "checkRuns": [{"name": "Schema + DAG + Integrity Checks", "headSha": head, "conclusion": "success", "appId": 15368},
                      {"name": "Verify branch scope matches changed files", "headSha": head, "conclusion": "success",
                       "appId": 15368}],
        "permissions": {"founder": "admin"},
    }
    policy = json.loads((ROOT / ".github" / "merge-authorization.json").read_text())
    decision = evaluate(snap, policy, now="2026-12-21T00:00:00Z", final=True)
    assert decision.authorized, decision.reasons
    assert decision.receipt["runId"] == run["runId"]


def testCliPlanDecideStatusRoundTrip(tmp_path, capsys):
    from gaia_cli.commands.dev import oneshotCmd

    nodes = tmp_path / "registry" / "nodes" / "basic"
    nodes.mkdir(parents=True)
    (nodes / "pixel-art.json").write_text(json.dumps({"id": "pixel-art", "name": "Pixel Art", "type": "basic",
                                                      "description": "Create pixel art sprites for games"}))
    cands = tmp_path / "cands.json"
    cands.write_text(json.dumps([{"candidateId": "danielwh2/sprite-stacking", "source": "danielwh2/ply2d",
                                  "name": "sprite-stacking", "description": "rotatable pixel art sprites"}]))

    class A:
        pass

    args = A()
    args.oneshot_command, args.sources, args.candidates = "plan", ["danielwh2/ply2d"], cands
    args.apply, args.offline, args.root, args.issue = False, True, str(tmp_path), None
    assert oneshotCmd.oneshotCommand(args) == 0
    out = json.loads(capsys.readouterr().out)
    run = out["runId"]
    assert out["intakeIssue"]["action"] == "would-create"
    stored = oneshot.loadLedger(run, tmp_path)
    assert stored["candidates"][0]["topology"][0]["genericId"] == "pixel-art"
    # Issue step stays pending in preview: nothing downstream is checkpointed as done.
    assert [s["state"] for s in stored["steps"][:4]] == ["done", "done", "pending", "pending"]
    dec = A()
    dec.oneshot_command, dec.run_id, dec.candidate_id = "decide", run, "danielwh2/sprite-stacking"
    dec.decision, dec.rationale, dec.generic, dec.proposal, dec.root = (
        "MAP", "maps onto the existing pixel-art capability", "pixel-art", None, str(tmp_path))
    assert oneshotCmd.oneshotCommand(dec) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["decision"]["authority"].startswith("preview only")
    assert out["accounting"]["complete"] is True


def testDecisionRefusedWithoutAnyIntakeIssue():
    run = ledger()
    run["candidates"] = [{"candidateId": "x"}]
    with pytest.raises(ValueError, match="issue-first"):
        oneshot.decide(run, "x", "REJECT", "not a skill: marketing page only, no SKILL.md")


def testAdoptIntakeIssueValidatesAndMarks():
    run = ledger()
    calls = []

    def fakeGh(args):
        calls.append(args)
        if args[1].endswith("/issues/2725"):
            return json.dumps({"number": 2725, "state": "open", "title": "[intake] pilot",
                               "labels": [{"name": "intake"}]})
        return json.dumps({"id": 1})

    preview = oneshot.adoptIntakeIssue(run, 2725, apply=False, gh=fakeGh)
    assert preview["action"] == "would-adopt" and not oneshot.issueSettled(preview)
    applied = oneshot.adoptIntakeIssue(run, 2725, apply=True, gh=fakeGh)
    assert applied["action"] == "adopt" and oneshot.issueSettled(applied)
    assert f"runId={run['runId']}" in calls[-1][-1]

    def closedGh(args):
        return json.dumps({"number": 5, "state": "closed", "labels": [{"name": "intake"}]})

    with pytest.raises(ValueError, match="not open"):
        oneshot.adoptIntakeIssue(run, 5, apply=False, gh=closedGh)

    def unlabeledGh(args):
        return json.dumps({"number": 6, "state": "open", "labels": []})

    with pytest.raises(ValueError, match="intake"):
        oneshot.adoptIntakeIssue(run, 6, apply=False, gh=unlabeledGh)


def testPostGrantIsIdempotent():
    run = ledger()
    grant = oneshot.renderGrant(run, invocation="/gaia-full-pipeline --oneshot example/skill")
    calls = []
    existing = [[{"id": 40, "body": oneshot.grantComment(grant), "author_association": "NONE"},
                 {"id": 41, "body": oneshot.grantComment(grant), "author_association": "OWNER"}]]

    def fakeGh(args):
        calls.append(args)
        if "--paginate" in args:
            return json.dumps(existing)
        return json.dumps({"id": 42})

    result = oneshot.postGrant(9, grant, gh=fakeGh)
    assert result == {"commentId": 41, "issue": 9, "reused": True}
    assert not any(a[1].endswith("/comments") and "-f" in a for a in calls)  # no second record
    assert calls[-1][1].endswith("/labels")


def testMergeCheckLoadsTheGateFileByPath():
    """Post-merge readback regression: the downloaded gate must import by path."""
    from gaia_cli.commands.dev import oneshotCmd

    gate = oneshotCmd.loadGateModule(ROOT / "scripts" / "pr_merge_authorization.py")
    decision = gate.evaluate({}, json.loads((ROOT / ".github" / "merge-authorization.json").read_text()))
    assert decision.authorized is False and decision.reasons == ["pull request data is missing"]
