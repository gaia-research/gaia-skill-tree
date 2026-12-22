"""ADR-0001: Steward campaign planning, markers and the landing command.

A fake ``gh`` stands in for GitHub everywhere: nothing here makes a network call.
The gate code the landing command runs is this checkout's file, served by the fake
as if it were ``main``'s copy.
"""
from __future__ import annotations

import datetime
import json
import subprocess
from pathlib import Path

import pytest

from gaia_cli import oneshot
from gaia_cli.commands.dev import oneshotCmd
from gaia_cli.main import get_parser
from scripts import pr_merge_authorization as gate

ROOT = Path(__file__).resolve().parents[1]
REPO = oneshot.REPOSITORY
HEAD, BASE, MERGE = "a" * 40, "c" * 40, "d" * 40
POLICY = json.loads((ROOT / ".github" / "merge-authorization.json").read_text(encoding="utf-8"))
INVOCATION = "/gaia-steward-full --oneshot"
NOW = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)


def stamp(minutes):
    return oneshot.isoZ(NOW - datetime.timedelta(minutes=minutes))


def cli(*argv):
    parser, _ = get_parser()
    args = parser.parse_args(["dev", "oneshot", *argv])
    return oneshotCmd.oneshotCommand(args)


def ghError(status=None, text="gh: failed"):
    return subprocess.CalledProcessError(1, ["gh"], stderr=f"{text} (HTTP {status})" if status else text)


# --- identity, ledger and plan -------------------------------------------------------

def testCampaignRunIdIsContentAddressed():
    first = oneshot.stewardRunId("december-sweep")
    assert first == oneshot.stewardRunId("december-sweep") and first.startswith("oneshot-") and len(first) == 20
    assert first != oneshot.stewardRunId("december-sweep-2") and first != oneshot.runIdFor([REPO])
    assert first != oneshot.stewardRunId("december-sweep", ("steward-maintenance", 2))
    for bad in ("", "Dec", "a", "x y z", "-ab", "ab-", "a" * 61, "a/b/c"):
        with pytest.raises(ValueError, match="slug"):
            oneshot.stewardRunId(bad)


def testProfilesTableMatchesTheShippedPolicy():
    for name, profile in oneshot.PROFILES.items():
        shipped = POLICY["oneShot"]["profiles"][name]
        assert shipped["version"] == profile["version"]
        for template in (*profile["branches"], profile["topicBranch"]):
            head = template.format(issue=77, topic="ci")
            assert gate.pathMatches(head, [h.replace("{grantIssue}", "77") for h in shipped["headBranches"]]), head
    assert [s for s, _ in oneshot.STEWARDSTEPS] == [
        "declare", "search", "issue", "grant", "reconcile", "observe", "execute", "verify", "land", "close"]
    assert oneshot.newStewardLedger("december-sweep")["sources"] == [REPO]


class PlanGh:
    """Issues and comments only; records every write."""

    def __init__(self, issues=(), searchHits=(), comments=None, fail=False):
        self.issues, self.searchHits, self.comments, self.fail = list(issues), list(searchHits), comments or {}, fail
        self.writes = []

    def __call__(self, args):
        if self.fail:
            raise ghError()
        path = next(a for a in args if a.startswith(("repos/", "search/")))
        if any(a.startswith(("body=", "title=", "labels[]=")) for a in args):
            self.writes.append(args)
            return json.dumps({"number": 501, "id": 9001})
        if path == "search/issues":
            return json.dumps({"items": self.searchHits})
        if "/issues?state=open" in path:
            return json.dumps(self.issues)
        number = int(path.split("/issues/")[1].split("/")[0])
        if "/comments" in path:
            return json.dumps([self.comments.get(number, [])])
        return json.dumps(next(i for i in self.issues + self.searchHits if i["number"] == number))


def issue(number, body="", association="OWNER", state="open", **extra):
    return {"number": number, "title": f"issue {number}", "body": body, "state": state, "labels": [],
            "author_association": association, **extra}


@pytest.fixture
def fakeGh(monkeypatch):
    def install(fake):
        # oneshot's functions bind ghRun as a default argument, so replace what it calls. Git stays real.
        real = subprocess.run
        monkeypatch.setattr(oneshot.subprocess, "run", lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, fake(cmd[1:]), "")
                            if cmd[0] == "gh" else real(cmd, **kw))
        return fake
    return install


def plan(tmp_path, capsys, *extra):
    code = cli("steward-plan", "--campaign", "december-sweep", "--root", str(tmp_path), *extra)
    captured = capsys.readouterr()
    return code, json.loads(captured.out) if code == 0 else captured.err


RUNID = oneshot.stewardRunId("december-sweep")
MARKER = f"<!-- gaia-oneshot-run runId={RUNID} -->"


def testPlanPreviewWritesNothingAndApplyCreatesExactlyOneIssue(tmp_path, capsys, fakeGh):
    fake = fakeGh(PlanGh())
    code, out = plan(tmp_path, capsys)
    assert code == 0 and fake.writes == []
    assert out["trackingIssue"]["action"] == "would-create" and out["nextCommand"].endswith("--apply")
    assert MARKER in out["plannedBody"] and "oneshot:revoked" in out["plannedBody"]
    code, out = plan(tmp_path, capsys, "--apply")
    [write] = fake.writes
    assert "title=[steward one-shot] december-sweep" in write
    assert out["trackingIssue"]["number"] == 501 and "grant " + RUNID in out["nextCommand"]
    code, out = plan(tmp_path, capsys, "--apply")  # resume: anchored, nothing written again
    assert code == 0 and len(fake.writes) == 1 and out["trackingIssue"]["number"] == 501
    # The body neither carries a grant nor reads as a revocation.
    assert not gate.GRANTBLOCK.search(write[-1]) and not gate.revokes(write[-1], RUNID)


@pytest.mark.parametrize("fake", [
    PlanGh(issues=[issue(77, MARKER)]),  # too new for the search index
    PlanGh(searchHits=[issue(77, MARKER)]),
    PlanGh(searchHits=[issue(77)], comments={77: [{"body": MARKER, "author_association": "MEMBER"}]}),
])
def testPlanReusesTheRunsOpenIssue(tmp_path, capsys, fakeGh, fake):
    fakeGh(fake)
    code, out = plan(tmp_path, capsys, "--apply")
    assert code == 0 and fake.writes == [] and out["trackingIssue"]["number"] == 77


def testDecoysClosedIssuesAndPullRequestsAreNotReused(tmp_path, capsys, fakeGh):
    fake = fakeGh(PlanGh(
        issues=[issue(1, MARKER, association="NONE"), issue(2, MARKER, pull_request={"url": "x"})],
        searchHits=[issue(3, MARKER, state="closed"), issue(4)],
        comments={4: [{"body": MARKER, "author_association": "NONE"}]}))
    _, out = plan(tmp_path, capsys, "--apply")
    assert out["trackingIssue"]["action"] == "create" and len(fake.writes) == 1


def testPlanRefusesAmbiguityFailedSearchAndReanchoring(tmp_path, capsys, fakeGh):
    fake = fakeGh(PlanGh(issues=[issue(77, MARKER), issue(78, MARKER)]))
    code, err = plan(tmp_path, capsys, "--apply")
    assert code == 1 and "2 open tracking issues" in err
    code, err = plan(tmp_path, capsys, "--apply", "--issue", "79")
    assert code == 1 and "already has tracking issue(s)" in err
    fakeGh(PlanGh(fail=True))
    code, err = plan(tmp_path, capsys, "--apply")
    assert code == 1 and "refusing to create a possible duplicate" in err
    code, out = plan(tmp_path, capsys)  # preview still works offline
    assert code == 0 and out["existing"]["issues"]["errors"]
    fakeGh(PlanGh(issues=[issue(77, MARKER)]))
    assert plan(tmp_path, capsys, "--apply")[0] == 0
    code, err = plan(tmp_path, capsys, "--apply", "--issue", "79")
    assert code == 1 and "refusing to re-anchor" in err and fake.writes == []


def testAdoptingAnIssueMarksIt(tmp_path, capsys, fakeGh):
    fake = fakeGh(PlanGh(issues=[issue(80), issue(81, pull_request={"url": "x"})]))
    code, out = plan(tmp_path, capsys, "--issue", "80")
    assert code == 0 and out["trackingIssue"]["action"] == "would-adopt" and fake.writes == []
    assert "pull request" in plan(tmp_path, capsys, "--issue", "81")[1]
    code, out = plan(tmp_path, capsys, "--issue", "80", "--apply")
    assert out["trackingIssue"]["number"] == 80 and MARKER in fake.writes[0][-1]


# --- grant, trailers, branches, steps, markers -------------------------------------------------

@pytest.fixture
def anchored(tmp_path):
    ledger = oneshot.newStewardLedger("december-sweep")
    ledger["intakeIssue"] = {"action": "create", "number": 77}
    for step in ("declare", "search", "issue"):
        oneshot.markStep(ledger, step, "done")
    oneshot.saveLedger(ledger, tmp_path)
    return tmp_path


def testGrantForAStewardRun(anchored, capsys, fakeGh):
    assert cli("grant", RUNID, "--invocation", INVOCATION, "--root", str(anchored)) == 0
    text = capsys.readouterr().out
    grant = json.loads(gate.GRANTBLOCK.search(text).group(1))
    assert grant["profile"] == "steward-maintenance" and grant["campaign"] == "december-sweep"
    assert grant["invocation"] == INVOCATION and grant["sources"] == [REPO]
    assert any("absolute floor" in item for item in grant["doesNotDelegate"])
    assert cli("grant", RUNID, "--invocation", "please land it", "--root", str(anchored)) == 1
    assert cli("grant", RUNID, "--invocation", INVOCATION, "--days", "15", "--root", str(anchored)) == 1
    fake = fakeGh(PlanGh())
    assert cli("grant", RUNID, "--invocation", INVOCATION, "--root", str(anchored), "--apply") == 0
    assert len(fake.writes) == 2 and "labels[]=oneshot:authorized" in fake.writes[1]
    stored = oneshot.loadLedger(RUNID, anchored)
    assert [s["state"] for s in stored["steps"][:4]] == ["done"] * 4 and not oneshot.verifyReceiptChain(stored)
    capsys.readouterr()
    assert cli("status", RUNID, "--root", str(anchored)) == 0
    status = json.loads(capsys.readouterr().out)
    assert status["campaign"] == "december-sweep"
    assert "steward full run --oneshot " + RUNID in status["nextCommand"]
    assert "--integration-branch dev/steward-oneshot-77" in status["nextCommand"]


def testTheGrantCarriesTheCampaignInItsScope():
    ledger = oneshot.newStewardLedger("december-sweep")
    grant = oneshot.renderGrant(ledger, invocation=INVOCATION, now=NOW)
    other = oneshot.renderGrant({**ledger, "campaign": "january-sweep"}, invocation=INVOCATION, now=NOW)
    assert grant["campaign"] == "december-sweep" and gate.CAMPAIGNSLUG.fullmatch(grant["campaign"])
    assert grant["scopeSha256"] != other["scopeSha256"]
    assert gate.CAMPAIGNSLUG.pattern == oneshot.CAMPAIGNSLUG.pattern
    assert not gate.revokes(oneshot.grantComment(grant), RUNID), "the grant explains the marker without using it"


@pytest.mark.parametrize("where", ["checkout", "origin/main"])
def testANewCampaignMayNotReuseAnOldFolder(tmp_path, capsys, fakeGh, where):
    record = tmp_path / "founder" / "reports" / "december-sweep" / "CAMPAIGN.md"
    record.parent.mkdir(parents=True)
    record.write_text("founder rulings\n")
    if where == "origin/main":  # a stale checkout: only the fetched main has the folder
        def git(*args):
            subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                           check=True, capture_output=True)
        git("init", "-q")
        git("add", "-A")
        git("commit", "-qm", "x")
        git("update-ref", "refs/remotes/origin/main", "HEAD")
        record.unlink()
        record.parent.rmdir()
    fake = fakeGh(PlanGh(issues=[issue(80)]))
    for extra in ((), ("--apply",), ("--issue", "80"), ("--issue", "80", "--apply")):
        code, err = plan(tmp_path, capsys, *extra)
        assert code == 1 and "already exists" in err and fake.writes == [], extra
    fakeGh(PlanGh(issues=[issue(77, MARKER)]))  # the same run, resumed: its folder is its own
    assert plan(tmp_path, capsys, "--apply")[0] == 0


def testCurationGrantIsUnchanged():
    """The bytes the 2026-12-20 CLI produced for the same input."""
    granted = datetime.datetime(2026, 12, 20, tzinfo=datetime.timezone.utc)
    grant = oneshot.renderGrant(oneshot.newLedger(["example/skill"]), invocation="/gaia-full-pipeline --oneshot x", now=granted)
    assert list(grant) == ["contract", "repository", "runId", "profile", "profileVersion", "sources", "baseBranches",
                           "grantedAt", "expiresAt", "origin", "invocation", "scopeSha256", "delegates", "doesNotDelegate"]
    assert oneshot.sha256Hex(oneshot.grantComment(grant)) == "6e91cca101e11c4a4ec1a6966630fe902850171fefb6bba2d845604471b6d5f4"


def testBranchTrailersAndSteps(anchored, capsys):
    root = ("--root", str(anchored))
    assert cli("branch", RUNID, *root) == 0 and capsys.readouterr().out == "dev/steward-oneshot-77\n"
    assert cli("branch", RUNID, "--topic", "ci", *root) == 0 and capsys.readouterr().out == "dev/steward-oneshot-77-ci\n"
    assert cli("branch", RUNID, "--topic", "../main", *root) == 1
    assert cli("trailers", RUNID, "--executor", "steward-lead", *root) == 0
    assert gate.parseTrailers(capsys.readouterr().out) == {
        "profile": "steward-maintenance@1", "grant": "#77", "run": RUNID, "executor": "steward-lead"}
    for refused in (("reconcile",), ("grant",), ("land",), ("land", "--note", "early"), ("nope",)):
        assert cli("step", RUNID, *refused, *root) == 1
    unanchored = oneshot.newStewardLedger("december-sweep")
    with pytest.raises(ValueError, match="no anchored issue"):
        oneshot.runBranches(unanchored)


def testDesignMarkerIsWhatTheGateReads(capsys):
    assert cli("design-marker", HEAD, "--verdict", "none", "--basis", "equivalent,factual", "--reviewer", "designer-1") == 0
    assert gate.DESIGNMARKER.findall(capsys.readouterr().out) == [(HEAD, "none", "equivalent,factual", "designer-1")]
    assert cli("design-marker", HEAD, "--verdict", "design", "--reviewer", "designer-1") == 0
    assert gate.DESIGNMARKER.findall(capsys.readouterr().out) == [(HEAD, "design", "", "designer-1")]
    assert oneshot.DESIGNBASES == gate.DESIGNBASES
    for bad in (("a" * 39, "none", "equivalent", "x"), (HEAD, "none", None, "x"), (HEAD, "none", "taste", "x"),
                (HEAD, "none", "factual,factual", "x"), (HEAD, "none", "equivalent", "x y"), (HEAD, "maybe", "factual", "x")):
        with pytest.raises(ValueError):
            oneshot.designMarker(*bad)


# --- landing ----------------------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def operator(monkeypatch):
    monkeypatch.setenv("GAIA_OPERATOR_OVERRIDE", "1")


class LandGh:
    """GitHub as the landing command sees it, with one switch per failure."""

    def __init__(self, merge="ok", checks="success", reviewer="reviewer-1", commentFails=False, landsAnyway=False,
                 parents=(BASE, HEAD), mainStatus="ahead", files=("docs/agents/domain.md", "tests/test_graph.py"), readFails=False,
                 mergedBase="main"):
        self.merge, self.checks, self.reviewer, self.commentFails = merge, checks, reviewer, commentFails
        self.landsAnyway, self.parents, self.mainStatus, self.files = landsAnyway, parents, mainStatus, files
        self.readFails, self.mergedBase = readFails, mergedBase
        self.merged = False
        self.merges, self.comments, self.reads = [], [], []
        ledger = oneshot.newStewardLedger("december-sweep")
        ledger["intakeIssue"] = {"action": "create", "number": 77}
        self.trailers = oneshot.prTrailers(ledger, "executor-1")
        self.grant = oneshot.grantComment(oneshot.renderGrant(ledger, invocation=INVOCATION, now=NOW - datetime.timedelta(minutes=60)))

    def __call__(self, args):
        path = next(a for a in args if a.startswith("repos/")).removeprefix(f"repos/{REPO}/")
        if "PUT" in args:
            self.merges.append(args)
            assert path == "pulls/9/merge"
            if self.merge == "ok" or self.landsAnyway:
                self.merged = True
            if isinstance(self.merge, Exception):
                raise self.merge
            return self.merge if self.merge != "ok" else json.dumps({"merged": True, "sha": MERGE})
        if any(a.startswith("body=") for a in args):
            if self.commentFails:
                raise ghError(502)
            self.comments.append((path, next(a for a in args if a.startswith("body="))[5:]))
            return json.dumps({"id": 4242})
        self.reads.append(path)
        return self.read(path)

    def read(self, path):
        when = {"created_at": stamp(30), "updated_at": stamp(30), "user": {"login": "founder"}}
        if path == "contents/scripts/pr_merge_authorization.py?ref=main":
            return (ROOT / "scripts" / "pr_merge_authorization.py").read_text(encoding="utf-8")
        if path == "contents/.github/merge-authorization.json?ref=main":
            return json.dumps(POLICY)
        if path == "pulls/9":
            if self.merges and self.readFails:
                raise ghError(503)
            repo = {"full_name": REPO}
            return json.dumps({
                "state": "closed" if self.merged else "open", "draft": False, "changed_files": len(self.files),
                "body": self.trailers, "user": {"login": "founder"}, "merged": self.merged,
                "merge_commit_sha": MERGE if self.merged else "e" * 40,
                "head": {"sha": HEAD, "ref": "dev/steward-oneshot-77", "repo": repo},
                "base": {"ref": self.mergedBase if self.merged else "main", "sha": BASE, "repo": repo}})
        if path == f"compare/{BASE}...{HEAD}":
            return json.dumps({"base_commit": {"sha": BASE}, "total_commits": 1, "commits": [{"sha": HEAD}],
                               "files": [{"filename": f, "status": "modified"} for f in self.files]})
        if path == "rules/branches/main":
            return json.dumps([[{"type": "required_status_checks"}]])
        if path == "issues/77":
            return json.dumps({"number": 77, "state": "open", "labels": [{"name": "oneshot:authorized"}]})
        if path.startswith("issues/77/comments"):
            return json.dumps([[{"id": 1, "body": self.grant, **when, "created_at": stamp(59), "updated_at": stamp(59)}]])
        if path.startswith("issues/77/events"):
            return json.dumps([[{"event": "labeled", "label": {"name": "oneshot:authorized"},
                                 "actor": {"login": "founder"}, "created_at": stamp(58)}]])
        if path.startswith("issues/9/comments"):
            return json.dumps([[{"id": 2, "body": oneshot.reviewMarker(HEAD, "approve", self.reviewer), **when}]])
        if path.startswith(f"commits/{HEAD}/check-runs"):
            names = {n for e in POLICY["oneShot"]["profiles"]["steward-maintenance"]["conditionalChecks"] for n in e["checks"]}
            names |= set(POLICY["oneShot"]["profiles"]["steward-maintenance"]["requiredChecks"])
            return json.dumps([{"check_runs": [{"name": n, "head_sha": HEAD, "status": "completed", "conclusion": self.checks,
                                                "started_at": "1", "app": {"id": 15368}} for n in sorted(names)]}])
        if path == "collaborators/founder/permission":
            return json.dumps({"permission": "admin"})
        if path == f"commits/{MERGE}":
            return json.dumps({"sha": MERGE, "parents": [{"sha": p} for p in self.parents]})
        if path == f"compare/{MERGE}...main":
            return json.dumps({"status": self.mainStatus})
        raise AssertionError(f"unexpected read {path}")


def land(capsys, root, *extra):
    code = cli("land", "9", "--root", str(root), *extra)
    captured = capsys.readouterr()
    return code, json.loads(captured.out)


def testLandApplyNeedsAnAuthorizedOperator(tmp_path, capsys, fakeGh, monkeypatch):
    monkeypatch.delenv("GAIA_OPERATOR_OVERRIDE")
    fake = fakeGh(LandGh())
    with pytest.raises(SystemExit) as stopped:  # no readable named index here, so nobody is a Verifier
        cli("land", "9", "--root", str(tmp_path), "--apply")
    assert stopped.value.code == 1 and fake.merges == [] and fake.reads == []
    assert "dev oneshot land --apply" in capsys.readouterr().err
    assert land(capsys, tmp_path)[0] == 0  # the preview is read-only and open to all


def testLandPreviewNeverWrites(tmp_path, capsys, fakeGh):
    fake = fakeGh(LandGh())
    code, out = land(capsys, tmp_path)
    assert code == 0 and out["decision"]["authorized"] is True and out["applied"] is False
    assert out["decision"]["receipt"]["final"] is True and fake.merges == [] and fake.comments == []


def testLandMergesPinnedReadsBackAndPostsOneReceipt(anchored, capsys, fakeGh):
    fake = fakeGh(LandGh())
    code, out = land(capsys, anchored, "--apply")
    assert code == 0 and out["landing"]["status"] == "landed" and out["landing"]["mergeCommit"] == MERGE
    [merge] = fake.merges
    assert "merge_method=merge" in merge and f"sha={HEAD}" in merge
    [(where, body)] = fake.comments
    receipt = json.loads(body.split("```gaia-oneshot-landing\n")[1].split("\n```")[0])
    assert where == "issues/77/comments" and receipt["mergeCommit"] == MERGE and receipt["readBack"] is True
    assert receipt["decision"] == out["decision"]["receipt"]
    assert not gate.GRANTBLOCK.search(body) and not gate.revokes(body, RUNID)
    kinds = [r["kind"] for r in oneshot.loadLedger(RUNID, anchored)["receipts"]]
    assert kinds.count("landing") == 1
    # Earlier steps were never recorded here, so landing says which instead of skipping them.
    assert next(s for s in oneshot.loadLedger(RUNID, anchored)["steps"] if s["id"] == "land")["state"] == "pending"


@pytest.mark.parametrize("fake", [
    dict(checks="failure"), dict(reviewer="executor-1"), dict(files=("founder/steward/POLICY.yaml",)),
    dict(files=("scripts/check_ruff.py",)),
])
def testLandRefusesWhatTheGateRefuses(tmp_path, capsys, fakeGh, fake):
    fake = fakeGh(LandGh(**fake))
    code, out = land(capsys, tmp_path, "--apply")
    assert code == 1 and out["decision"]["authorized"] is False and fake.merges == [] and fake.comments == []


@pytest.mark.parametrize("status", [405, 409, 403, 422])
def testLandReportsAGitHubRefusalWithoutRetrying(tmp_path, capsys, fakeGh, status):
    fake = fakeGh(LandGh(merge=ghError(status)))
    code, out = land(capsys, tmp_path, "--apply")
    assert code == 1 and out["landing"]["status"] == "refused" and out["applied"] is False
    assert str(status) in out["landing"]["detail"] and len(fake.merges) == 1 and fake.comments == []
    assert ("head moved" in out["landing"]["detail"]) is (status == 409)


@pytest.mark.parametrize("failure", [
    ghError(502), ghError(), ghError(408), subprocess.TimeoutExpired("gh", 60), OSError("reset"), "", "{}", "[]"])
def testUnknownMergeOutcomeIsReportedAndNeverRetried(tmp_path, capsys, fakeGh, failure):
    fake = fakeGh(LandGh(merge=failure))
    code, out = land(capsys, tmp_path, "--apply")
    assert code == 3 and out["landing"]["status"] == "unknown" and len(fake.merges) == 1 and fake.comments == []
    assert "Do not merge again" in out["landing"]["readBack"] and "pulls/9" in out["landing"]["readBack"]


def testUnknownOutcomeThatReadsAsMergedIsRecorded(tmp_path, capsys, fakeGh):
    fake = fakeGh(LandGh(merge=ghError(502), landsAnyway=True))
    code, out = land(capsys, tmp_path, "--apply")
    assert code == 0 and out["landing"]["status"] == "landed" and len(fake.merges) == 1 and len(fake.comments) == 1
    fake = fakeGh(LandGh(readFails=True))
    code, out = land(capsys, tmp_path, "--apply")
    assert code == 3 and out["landing"]["status"] == "unknown" and len(fake.merges) == 1


@pytest.mark.parametrize("switch,fragment", [
    (dict(parents=(BASE, "f" * 40)), "evaluated head"), (dict(parents=(HEAD,)), "evaluated head"),
    (dict(mainStatus="diverged"), "not on main"), (dict(mergedBase="dev/x"), "merged into"),
])
def testReadBackProblemsAreNotReportedAsLanded(tmp_path, capsys, fakeGh, switch, fragment):
    fakeGh(LandGh(**switch))
    code, out = land(capsys, tmp_path, "--apply")
    assert code == 3 and out["landing"]["status"] == "landed-unverified"
    assert any(fragment in p for p in out["landing"]["problems"])


def testReceiptFailureLeavesTheBodyToPost(tmp_path, capsys, fakeGh):
    fakeGh(LandGh(commentFails=True))
    code, out = land(capsys, tmp_path, "--apply")
    assert code == 3 and out["landing"]["status"] == "landed" and "gaia-oneshot-landing" in out["landing"]["receiptBody"]


@pytest.mark.parametrize("decision", [
    {}, {"authorized": True, "route": "unattended", "headSha": HEAD},
    {"authorized": True, "route": "one-shot", "headSha": HEAD, "receipt": {"final": False, "headSha": HEAD, "baseRef": "main"}},
    {"authorized": True, "route": "one-shot", "headSha": HEAD, "receipt": {"final": True, "headSha": BASE, "baseRef": "main"}},
    {"authorized": False, "route": "one-shot", "headSha": HEAD, "receipt": {"final": True, "headSha": HEAD, "baseRef": "main"}},
])
def testLandingNeedsAFinalOneShotDecision(decision):
    def never(args):
        raise AssertionError(args)

    with pytest.raises(ValueError, match="final one-shot authorization"):
        oneshot.landPullRequest(9, decision, gh=never)


def testLocalPolicyNeverAuthorizesAndLandDoesNotTakeOne(tmp_path, capsys, fakeGh):
    fakeGh(LandGh())
    assert cli("merge-check", "9", "--final") == 0
    assert json.loads(capsys.readouterr().out)["authorized"] is True
    local = tmp_path / "policy.json"
    local.write_text(json.dumps(POLICY))
    assert cli("merge-check", "9", "--final", "--policy", str(local)) == 1
    out = json.loads(capsys.readouterr().out)
    assert out["authorized"] is False and out["wouldAuthorize"] is True and out["policySource"] == str(local)
    with pytest.raises(SystemExit):
        cli("land", "9", "--policy", str(local))


def testMergeCheckDumpsWorkflowContentsAndIgnoresPathsThatRewriteTheUrl(capsys, fakeGh):
    seen = []

    class Workflows(LandGh):
        def read(self, path):
            if path.startswith("contents/.github/workflows/"):
                seen.append(path)
                return "name: x\n"
            return super().read(path)

    fakeGh(Workflows(files=(".github/workflows/sdk-tests.yml", "docs/a?ref=main#/index.html")))
    assert cli("merge-check", "9", "--final") == 1
    assert seen == [f"contents/.github/workflows/sdk-tests.yml?ref={BASE}", f"contents/.github/workflows/sdk-tests.yml?ref={HEAD}"]
    out = json.loads(capsys.readouterr().out)
    assert any("identical contents" in r for r in out["reasons"])


# --- the whole run, by following the CLI's own next command -----------------------------------

class RunGh(PlanGh):
    """Planning until the merge, then GitHub as the landing command sees it."""

    def __init__(self, **landing):
        super().__init__()
        self.landing = LandGh(**landing)

    def __call__(self, args):
        path = next(a for a in args if a.startswith(("repos/", "search/")))
        planning = path == "search/issues" or "/issues?state=open" in path or path.endswith("/issues") or path.endswith("/labels") \
            or (path.endswith("/issues/77/comments") and not self.landing.merged)
        if planning:
            answer = super().__call__(args)
            return answer.replace("501", "77")
        if "--paginate" in args and "/issues/77/comments" in path and not self.grantPosted():
            return "[]"
        return self.landing(args)

    def grantPosted(self):
        return any("gaia-oneshot-grant" in str(w) for w in self.writes)


def nextOf(capsys, root):
    assert cli("status", RUNID, "--root", str(root)) == 0
    return json.loads(capsys.readouterr().out)["nextCommand"]


@pytest.mark.parametrize("answer", ["ok", "lost"])
def testFollowingTheNextCommandReachesClose(tmp_path, capsys, fakeGh, answer):
    fake = fakeGh(RunGh(**({} if answer == "ok" else {"merge": ghError(502), "landsAnyway": True})))
    root = ("--root", str(tmp_path))
    code, out = plan(tmp_path, capsys)
    assert code == 0 and out["nextCommand"] == "gaia dev oneshot steward-plan --campaign december-sweep --apply"
    assert plan(tmp_path, capsys, "--apply")[0] == 0
    assert nextOf(capsys, tmp_path) == f"gaia dev oneshot grant {RUNID} --invocation '<founder invocation>' --apply"
    assert cli("grant", RUNID, "--invocation", INVOCATION, "--apply", *root) == 0
    capsys.readouterr()
    for step in ("reconcile", "observe", "execute"):
        command = nextOf(capsys, tmp_path)
        assert f"gaia steward full run --oneshot {RUNID}" in command and command.endswith(f"gaia dev oneshot step {RUNID} {step}")
        assert cli("step", RUNID, step, *root) == 0
        capsys.readouterr()
    assert nextOf(capsys, tmp_path).startswith("gaia dev oneshot land <PR>")
    assert land(capsys, tmp_path)[0] == 0
    assert land(capsys, tmp_path, "--apply")[0] == 0
    assert nextOf(capsys, tmp_path) == f"gaia dev oneshot step {RUNID} close"
    assert cli("step", RUNID, "close", *root) == 0
    capsys.readouterr()
    assert nextOf(capsys, tmp_path) == "nothing: every step is recorded"
    ledger = oneshot.loadLedger(RUNID, tmp_path)
    assert [s["state"] for s in ledger["steps"]] == ["done"] * 10 and not oneshot.verifyReceiptChain(ledger)
    assert oneshot.landedPullRequests(ledger) == [9] and len(fake.landing.merges) == 1


def testAMergeMadeAnotherWayCanStillBeRecorded(anchored, capsys):
    root = ("--root", str(anchored))
    ledger = oneshot.loadLedger(RUNID, anchored)
    for step in ("grant", "reconcile", "observe", "execute", "verify"):
        oneshot.markStep(ledger, step, "done")
    ledger["grant"] = {"commentId": 1}
    oneshot.saveLedger(ledger, anchored)
    assert cli("step", RUNID, "land", *root) == 1
    assert "how it was read back" in capsys.readouterr().err
    assert cli("step", RUNID, "land", "--note", f"#9 merged by the workflow as {MERGE}; read back on main", *root) == 0
    assert cli("step", RUNID, "close", *root) == 0


def testLandingBeforeTheEarlierStepsAreRecordedIsRecoverable(anchored, capsys, fakeGh):
    fakeGh(LandGh())
    assert cli("land", "9", "--apply", "--root", str(anchored)) == 0
    assert "steps grant, reconcile, observe, execute are not recorded yet" in capsys.readouterr().err
    ledger = oneshot.loadLedger(RUNID, anchored)
    oneshot.markStep(ledger, "grant", "done")
    oneshot.saveLedger(ledger, anchored)
    for step in ("reconcile", "observe", "execute", "verify", "land", "close"):
        assert cli("step", RUNID, step, "--root", str(anchored)) == 0, step
