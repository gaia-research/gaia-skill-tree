"""RFC #2723 shadow proofs for the one-shot merge route.

Founder ratification 2026-12-20 (founder/ONESHOT_RATIFICATION_2026-12-20.md).
Every scenario the RFC lists is exercised against fixtures; nothing here
touches GitHub, permissions, branch protection or the registry. All logins,
SHAs and times are synthetic.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
import yaml

from scripts.pr_merge_authorization import ONESHOTFLOOR, buildSnapshot, evaluate, grantIssueOf, main

ROOT = Path(__file__).resolve().parents[1]
HEAD = "a" * 40
OLDHEAD = "b" * 40
BASE = "c" * 40
NOW = "2026-12-21T00:00:00Z"
POLICY = json.loads((ROOT / ".github" / "merge-authorization.json").read_text(encoding="utf-8"))
RUN = "oneshot-0123456789ab"
GRANT = {
    "contract": "gaia-oneshot-grant-v1",
    "repository": "gaia-research/gaia-skill-tree",
    "runId": RUN,
    "profile": "curation-full-pipeline",
    "profileVersion": 1,
    "sources": ["example/skill"],
    "baseBranches": ["main"],
    "grantedAt": "2026-12-20T00:00:00Z",
    "expiresAt": "2026-12-27T00:00:00Z",
    "origin": "founder-invocation",
}
TRAILERS = (f"Gaia-OneShot-Profile: curation-full-pipeline@1\nGaia-OneShot-Grant: #77\n"
            f"Gaia-OneShot-Run: {RUN}\nGaia-OneShot-Executor: executor-1\n")
FILES = ["registry/named/example/skill.md", "docs/graph/gaia.json", "docs/api/v1/skills/example/skill.json",
         "registry-for-review/skill-batches/example.json"]


def grantBody(grant=None) -> str:
    return "### One-shot run grant\n\n```gaia-oneshot-grant\n" + json.dumps(grant or GRANT, indent=2) + "\n```\n"


def review(head=HEAD, verdict="approve", reviewer="reviewer-1", author="founder", at="2026-12-20T02:00:00Z"):
    return {"id": 9, "author": author, "createdAt": at, "updatedAt": at,
            "body": f"Review.\n<!-- gaia-oneshot-review v1 head={head} verdict={verdict} reviewer={reviewer} -->"}


def checks(conclusion="success", **overrides):
    runs = [{"name": "Schema + DAG + Integrity Checks", "headSha": HEAD, "conclusion": conclusion, "startedAt": "1", "appId": 15368},
            {"name": "Verify branch scope matches changed files", "headSha": HEAD, "conclusion": "success", "startedAt": "1", "appId": 15368},
            {"name": "Auto-merge if eligible", "headSha": HEAD, "conclusion": None, "startedAt": "1", "appId": 15368}]
    for name, value in overrides.items():
        runs.append({"name": name, "headSha": HEAD, "conclusion": value, "startedAt": "2", "appId": 15368})
    return runs


def snapshot(files=None, body=TRAILERS, headRef="review/meta/intake-77", **overrides) -> dict:
    files = list(FILES if files is None else files)
    snap = {
        "pullRequest": {"state": "open", "isDraft": False, "headSha": HEAD, "baseSha": BASE,
                        "headRepo": "gaia-research/gaia-skill-tree", "baseRepo": "gaia-research/gaia-skill-tree",
                        "baseRef": "main", "changedFiles": len(files), "body": "Promotion PR.\n\n" + body,
                        "headRef": headRef, "author": "founder"},
        "files": files, "previousFiles": [], "filePatches": {},
        "diffRange": {"baseSha": BASE, "headSha": HEAD},
        "recheck": {"headSha": HEAD, "baseSha": BASE, "baseRef": "main"},
        "baseRules": [{"type": "required_status_checks"}],
        "grantIssue": {
            "number": 77, "state": "open", "labels": ["intake", "oneshot:authorized"],
            "comments": [{"id": 1, "author": "founder", "body": grantBody(),
                          "createdAt": "2026-12-20T00:01:00Z", "updatedAt": "2026-12-20T00:01:00Z"}],
            "labelEvents": [{"event": "labeled", "label": "oneshot:authorized", "actor": "founder",
                             "createdAt": "2026-12-20T00:02:00Z"}],
        },
        "prComments": [review()],
        "checkRuns": checks(),
        "permissions": {"founder": "admin", "outsider": "read", "writer": "write"},
    }
    for key, value in overrides.items():
        snap[key] = value
    return snap


def decide(snap, policy=None, final=True, **kw):
    policy = snap.pop("_policy", None) or policy
    return evaluate(snap, POLICY if policy is None else policy, now=kw.pop("now", NOW), final=final, **kw)


# The numbers-only guard is exercised on docs/index.html through a policy
# variant; the live policy region-guards that page instead.
NUMERICPOLICY = copy.deepcopy(POLICY)
NUMERICPOLICY["oneShot"]["profiles"]["curation-full-pipeline"]["numericOnlyPaths"] = ["docs/index.html"]
NUMERICPOLICY["oneShot"]["profiles"]["curation-full-pipeline"]["regionOnlyPaths"] = ["README.md"]


def refusedWith(decision, fragment):
    assert not decision.authorized, decision.toJson()
    assert any(fragment in reason for reason in decision.reasons), decision.reasons


# --- authorized routes ------------------------------------------------------------

def testEligibleOneShotGrantAuthorizesWithReceipt():
    decision = decide(snapshot())
    assert decision.authorized, decision.reasons
    assert decision.route == "one-shot"
    receipt = decision.receipt
    assert receipt["profile"] == "curation-full-pipeline" and receipt["runId"] == RUN
    assert receipt["reviewer"] == "reviewer-1" and receipt["executor"] == "executor-1"
    assert receipt["headSha"] == HEAD and receipt["grantIssue"] == 77 and receipt["final"] is True


def testInitialEvaluationToleratesPendingChecksButFinalDoesNot():
    pending = snapshot(checkRuns=[r for r in checks() if r["name"] != "Schema + DAG + Integrity Checks"])
    assert decide(pending, final=False).authorized
    refusedWith(decide(pending, final=True), "required checks are not green")


def testBoundedMaintenanceProfileAuthorizes():
    grant = {**GRANT, "profile": "generated-artifact-sync"}
    body = TRAILERS.replace("curation-full-pipeline@1", "generated-artifact-sync@1")
    snap = snapshot(files=["docs/graph/gaia.json", "docs/api/v1/leaderboard.json", "registry/registry.md"], body=body,
                    headRef="review/meta/oneshot-77-sync")
    snap["grantIssue"]["comments"][0]["body"] = grantBody(grant)
    assert decide(snap).authorized


def testStandardUnattendedRouteIsUnchanged():
    snap = snapshot(files=["tests/test_example.py"], body="no trailers")
    decision = decide(snap)
    assert decision.authorized and decision.route == "unattended"


# --- scope and allowlist ----------------------------------------------------------

def testUnauthorizedSkillProfileRefused():
    refusedWith(decide(snapshot(body=TRAILERS.replace("curation-full-pipeline@1", "gaia-steward-full@1"))),
                "not on the one-shot allowlist")


def testProfileVersionMismatchRefused():
    refusedWith(decide(snapshot(body=TRAILERS.replace("@1", "@2"))), "allows version 1")


def testMixedDiffTakesStrictestGate():
    refusedWith(decide(snapshot(files=FILES + ["src/gaia_cli/promotion.py"])), "one-shot floor")


def testPolicyEditSelfEscalationRefused():
    refusedWith(decide(snapshot(files=FILES + [".github/merge-authorization.json"])), "one-shot floor")


def testDesignSurfaceRefused():
    refusedWith(decide(snapshot(files=FILES + ["docs/css/atlas.css"])), "one-shot floor")


def testPathOutsideProfileRefused():
    refusedWith(decide(snapshot(files=FILES + ["registry/schema/namedSkill.schema.json"])), "one-shot floor")
    refusedWith(decide(snapshot(files=FILES + ["notes/new-folder.md"])), "outside profile")


def testPolicyCannotWidenProfileOntoFloor():
    policy = copy.deepcopy(POLICY)
    policy["oneShot"]["profiles"]["curation-full-pipeline"]["paths"].append(".github/**")
    policy["oneShot"]["floorPaths"] = []
    refusedWith(decide(snapshot(files=FILES + [".github/workflows/x.yml"]), policy=policy), "one-shot floor")


def testRenameSourceOnFloorRefused():
    snap = snapshot()
    snap["previousFiles"] = ["scripts/old.py"]
    refusedWith(decide(snap), "one-shot floor")


def testNumericOnlyPageAllowsStatRestampOnly():
    stat = ("@@ -1 +1 @@\n-<span><b>318</b>capabilities</span><span>Ledger 2 Dec 2026</span>\n"
            "+<span><b>321</b>capabilities</span><span>Ledger 7 Dec 2026</span>\n")
    assert decide(statSnap(stat)).authorized
    refusedWith(decide(statSnap(stat + "+<section class=\"new-hero\">Hello</section>\n")),
                "changes more than numbers and dates")
    snap = statSnap(stat)
    snap["filePatches"] = {}
    refusedWith(decide(snap), "patch is unavailable")


# --- grant validity -----------------------------------------------------------------

def testExpiredGrantRefused():
    refusedWith(decide(snapshot(), now="2026-12-28T00:00:00Z"), "grant has expired")


def testMissingEvaluationTimeRefused():
    refusedWith(evaluate(snapshot(), POLICY, final=True), "evaluation time is missing")


def testGrantLifetimeBeyondPolicyRefused():
    snap = snapshot()
    snap["grantIssue"]["comments"][0]["body"] = grantBody({**GRANT, "expiresAt": "2027-02-01T00:00:00Z"})
    refusedWith(decide(snap), "grant lifetime exceeds")


@pytest.mark.parametrize("mutate,fragment", [
    (lambda s: s["grantIssue"]["labels"].append("oneshot:revoked"), "revoke label"),
    (lambda s: s["grantIssue"]["labelEvents"].append(
        {"event": "unlabeled", "label": "oneshot:authorized", "actor": "founder", "createdAt": "2026-12-20T03:00:00Z"}),
     "no standing 'labeled' event"),
    (lambda s: s["grantIssue"]["comments"].append(
        {"id": 2, "author": "founder", "body": "gaia-oneshot-revoke", "createdAt": "x", "updatedAt": "x"}),
     "admin revoke marker"),
])
def testRevokedGrantRefused(mutate, fragment):
    snap = snapshot()
    mutate(snap)
    refusedWith(decide(snap), fragment)


def testLabelSyncKeepsTheGrantAndItsRevocation():
    """labels-sync.yml deletes every label that labels.yml does not declare. Losing the grant label ends a
    running grant; losing only the revoke label would let a revoked run merge again."""
    declared = {label["name"] for label in yaml.safe_load((ROOT / ".github" / "labels.yml").read_text(encoding="utf-8"))}
    oneShot = POLICY["oneShot"]
    assert {oneShot["grantLabel"], oneShot["revokeLabel"]} <= declared
    snap = snapshot()
    labels = snap["grantIssue"]["labels"] + [oneShot["revokeLabel"]]
    snap["grantIssue"]["labels"] = [name for name in labels if name in declared]
    refusedWith(decide(snap), "revoke label")


def testLabelAndPolicyChangesStartTheTestJob():
    """The check above only helps when a pull request that changes nothing but these files runs it."""
    workflow = (ROOT / ".github" / "workflows" / "python-package.yml").read_text(encoding="utf-8")
    paths = yaml.load(workflow, Loader=yaml.BaseLoader)["on"]["pull_request"]["paths"]
    assert {".github/labels.yml", ".github/merge-authorization.json"} <= set(paths)


def testKillSwitchRefusesEveryRun():
    policy = copy.deepcopy(POLICY)
    policy["oneShot"]["enabled"] = False
    refusedWith(decide(snapshot(), policy=policy), "switched off")


def testGrantWrittenByNonAdminRefused():
    snap = snapshot()
    snap["grantIssue"]["comments"][0]["author"] = "writer"
    refusedWith(decide(snap), "not written by an admin")


def testEditedGrantRefused():
    snap = snapshot()
    snap["grantIssue"]["comments"][0]["updatedAt"] = "2026-12-20T05:00:00Z"
    refusedWith(decide(snap), "edited after it was written")


def testLabelBeforeGrantRefused():
    snap = snapshot()
    snap["grantIssue"]["labelEvents"][0]["createdAt"] = "2026-12-19T00:00:00Z"
    refusedWith(decide(snap), "predates the grant record")


def testGrantForOtherRunOrProfileRefused():
    refusedWith(decide(snapshot(body=TRAILERS.replace(RUN, "oneshot-ffffffffffff"))), "no gaia-oneshot-grant record")
    snap = snapshot()
    snap["grantIssue"]["comments"][0]["body"] = grantBody({**GRANT, "profile": "generated-artifact-sync"})
    refusedWith(decide(snap), "different profile")


def testDuplicateGrantRecordsRefused():
    snap = snapshot()
    snap["grantIssue"]["comments"].append(dict(snap["grantIssue"]["comments"][0], id=3))
    refusedWith(decide(snap), "ambiguous grants")


def testDuplicateTrailerRefused():
    refusedWith(decide(snapshot(body=TRAILERS + "Gaia-OneShot-Run: other\n")), "more than once")


def testMissingTrailerRefused():
    refusedWith(decide(snapshot(body="Gaia-OneShot-Profile: curation-full-pipeline@1\n")), "trailers missing")


# --- review and checks --------------------------------------------------------------

def testStaleReviewOfOldHeadRefused():
    refusedWith(decide(snapshot(prComments=[review(head=OLDHEAD)])), "stale or missing review")


def testHeadChangedSincePreviousEvaluationRefused():
    refusedWith(evaluate(snapshot(), POLICY, expectHead=OLDHEAD, now=NOW, final=True), "head SHA changed")


def testNewestReviewRequestingChangesRefused():
    later = review(verdict="changes", at="2026-12-20T03:00:00Z")
    refusedWith(decide(snapshot(prComments=[review(), later])), "requests changes")


def testSelfReviewRefused():
    refusedWith(decide(snapshot(prComments=[review(reviewer="executor-1")])), "self-review")


def testOutsiderReviewIgnored():
    refusedWith(decide(snapshot(prComments=[review(author="outsider")])), "stale or missing review")


def testEditedReviewBlocks():
    edited = review()
    edited["updatedAt"] = "2026-12-20T09:00:00Z"
    refusedWith(decide(snapshot(prComments=[edited])), "was edited")
    # S4: an edited changes-request cannot be dodged by an older approval.
    later = review(verdict="changes", at="2026-12-20T03:00:00Z")
    later["updatedAt"] = "2026-12-20T04:00:00Z"
    refusedWith(decide(snapshot(prComments=[review(), later])), "was edited")


def testFailedCiRefused():
    refusedWith(decide(snapshot(checkRuns=checks(conclusion="failure"))), "checks failed")
    refusedWith(decide(snapshot(checkRuns=checks(**{"Docs Cohesion": "failure"})), final=False), "checks failed")


def testDraftAndForkRefusedOnOneShotRouteToo():
    snap = snapshot()
    snap["pullRequest"]["isDraft"] = True
    refusedWith(decide(snap), "draft")
    snap = snapshot()
    snap["pullRequest"]["headRepo"] = "fork/gaia-skill-tree"
    refusedWith(decide(snap), "fork")


def testNoRulesetRefused():
    refusedWith(decide(snapshot(baseRules=[])), "required-status-checks")


def testFloorCoversCoreSurfaces():
    from scripts.pr_merge_authorization import pathMatches
    for path in (".github/merge-authorization.json", "founder/X.md", "src/gaia_cli/a.py", "registry/schema/x.json",
                 "docs/js/site-nav.js", ".agents/skills/x/SKILL.md", "META.md", "GOVERNANCE.md", "CLAUDE.md"):
        assert pathMatches(path, list(ONESHOTFLOOR)), path


# --- end to end from raw API dumps ----------------------------------------------------

def writeDumps(d: Path) -> None:
    pr = {"state": "open", "draft": False, "changed_files": 2, "body": "x\n" + TRAILERS, "user": {"login": "founder"},
          "head": {"sha": HEAD, "ref": "review/meta/intake-77", "repo": {"full_name": "gaia-research/gaia-skill-tree"}},
          "base": {"ref": "main", "sha": BASE, "repo": {"full_name": "gaia-research/gaia-skill-tree"}}}
    (d / "pr.json").write_text(json.dumps(pr))
    (d / "pr-after.json").write_text(json.dumps(pr))
    (d / "compare.json").write_text(json.dumps({
        "base_commit": {"sha": BASE}, "total_commits": 1, "commits": [{"sha": HEAD}],
        "files": [{"filename": "registry/named/example/skill.md", "status": "modified"},
                  {"filename": "docs/graph/gaia.json", "status": "modified"}]}))
    (d / "rules.json").write_text(json.dumps([[{"type": "required_status_checks"}]]))
    (d / "grant-issue.json").write_text(json.dumps({"number": 77, "state": "open",
                                                    "labels": [{"name": "oneshot:authorized"}]}))
    (d / "grant-comments.json").write_text(json.dumps([[{"id": 1, "user": {"login": "founder"}, "body": grantBody(),
                                                         "created_at": "2026-12-20T00:01:00Z",
                                                         "updated_at": "2026-12-20T00:01:00Z"}]]))
    (d / "grant-events.json").write_text(json.dumps([[{"event": "labeled", "label": {"name": "oneshot:authorized"},
                                                       "actor": {"login": "founder"},
                                                       "created_at": "2026-12-20T00:02:00Z"}]]))
    rv = review()
    (d / "pr-comments.json").write_text(json.dumps([[{"id": 9, "user": {"login": "founder"}, "body": rv["body"],
                                                      "created_at": rv["createdAt"], "updated_at": rv["updatedAt"]}]]))
    (d / "check-runs.json").write_text(json.dumps([{"total_count": 2, "check_runs": [
        {"name": "Schema + DAG + Integrity Checks", "head_sha": HEAD, "conclusion": "success", "started_at": "1",
         "app": {"id": 15368}},
        {"name": "Verify branch scope matches changed files", "head_sha": HEAD, "conclusion": "success",
         "started_at": "1", "app": {"id": 15368}}]}]))
    (d / "permissions.json").write_text(json.dumps({"founder": "admin"}))
    (d / "policy.json").write_text(json.dumps(POLICY))


def testEndToEndFromApiDumps(tmp_path, capsys):
    writeDumps(tmp_path)
    assert grantIssueOf(tmp_path) == "77"
    decision = evaluate(buildSnapshot(tmp_path), POLICY, now=NOW, final=True)
    assert decision.authorized, decision.reasons
    code = main(["--api-dir", str(tmp_path), "--policy", str(tmp_path / "policy.json"), "--now", NOW, "--final"])
    out = json.loads(capsys.readouterr().out)
    assert code == 0 and out["route"] == "one-shot"


def testEndToEndMissingGrantDumpsFailClosed(tmp_path):
    writeDumps(tmp_path)
    for name in ("grant-issue.json", "permissions.json"):
        (tmp_path / name).unlink()
    assert not evaluate(buildSnapshot(tmp_path), POLICY, now=NOW, final=True).authorized


# --- independent review findings (regressions) ---------------------------------

def statSnap(patch):
    snap = snapshot(files=FILES + ["docs/index.html"])
    snap["filePatches"] = {"docs/index.html": patch}
    snap["_policy"] = NUMERICPOLICY
    return snap


def testNumericGuardCountsPlusPlusLines():  # B1
    patch = "@@ -1 +1,2 @@\n-<b>9</b>\n+<b>10</b>\n+++<script src=//evil.example/x.js></script>\n"
    refusedWith(decide(statSnap(patch)), "more than numbers")


@pytest.mark.parametrize("old,new", [
    ("<span>Marketplace</span>", "<span>Margarine</span>"),  # S1 month prefix
    ('<script src="lib1.js"></script>', '<script src="lib2.js"></script>'),  # S1 asset version
    ('<a href="/v1/x">1</a>', '<a href="/v2/x">1</a>'),
])
def testNumericGuardRejectsNonStatEdits(old, new):
    refusedWith(decide(statSnap(f"@@ -1 +1 @@\n-{old}\n+{new}\n")), "more than numbers")


def testNumericGuardAcceptsFullMonthAndThousands():
    patch = "@@ -1 +1 @@\n-<p><b>1,204</b><span>Updated 30 November 2026</span></p>\n+<p><b>1,311</b><span>Updated 2 December 2026</span></p>\n"
    assert decide(statSnap(patch)).authorized


def testPrMustBelongToTheGrantRun():  # S2
    refusedWith(decide(snapshot(headRef="feature/anything")), "not a branch of grant issue #77")
    refusedWith(decide(snapshot(headRef="review/meta/intake-78")), "not a branch of grant issue #77")
    assert decide(snapshot(headRef="review/meta/oneshot-77-part2")).authorized


def testNonAdminAuthorCannotReviewOwnPr():  # S3
    snap = snapshot(prComments=[review(author="writer", reviewer="someone-else")])
    snap["pullRequest"]["author"] = "writer"
    refusedWith(decide(snap), "posted by the pull request's author")


def testReviewerExecutorCompareCaseInsensitively():  # S3
    refusedWith(decide(snapshot(prComments=[review(reviewer="EXECUTOR-1")])), "self-review")


def testSpoofedLaterCheckCannotHideFailure():  # S5
    runs = checks(conclusion="failure")
    runs.append({"name": "Schema + DAG + Integrity Checks", "headSha": HEAD, "conclusion": "success",
                 "startedAt": "9", "appId": 15368})
    refusedWith(decide(snapshot(checkRuns=runs)), "checks failed")


def testRequiredCheckFromOtherAppDoesNotCount():  # S5
    runs = [dict(r, appId=999) if r["name"] == "Schema + DAG + Integrity Checks" else r for r in checks()]
    refusedWith(decide(snapshot(checkRuns=runs)), "required checks are not green")


@pytest.mark.parametrize("path", [  # S6
    "docs/graph/evil.html", "docs/graph/x.svg", "docs/graph/evil.JS", "registry/named/x/.gitattributes",
    "evidence/Makefile", "skill-trees/x/hook.sh", "docs/graph/../js/x.json", "registry/real-skills.html",
])
def testProfilePathsRefuseUnexpectedTypes(path):
    assert not decide(snapshot(files=FILES + [path])).authorized


def testGeneratedPagesStillAllowed():
    assert decide(snapshot(files=FILES + ["docs/u/newperson/index.html", "docs/graph/gaia.svg"])).authorized


def testIntegrationBranchOfTheRunIsAccepted():
    assert decide(snapshot(headRef="dev/oneshot-77")).authorized
    refusedWith(decide(snapshot(headRef="dev/oneshot-78")), "not a branch of grant issue #77")



@pytest.mark.parametrize("old,new", [
    ('<div style="opacity: 1">x</div>', '<div style="opacity: 0">x</div>'),
    ('<img width=100 src=a.png>', '<img width=0 src=a.png>'),
])
def testNumericGuardIgnoresNumbersInsideTags(old, new):
    refusedWith(decide(statSnap(f"@@ -1 +1 @@\n-{old}\n+{new}\n")), "more than numbers")


def testNumericGuardRefusesMovedLines():
    patch = "@@ -1,3 +1,2 @@\n-<script src=a.js></script>\n <p>x</p>\n@@ -9,1 +8,2 @@\n <p>y</p>\n+<script src=a.js></script>\n"
    refusedWith(decide(statSnap(patch)), "more than numbers")


def testNumericGuardAcceptsMultiLineInPlaceRestamp():
    patch = ("@@ -1,3 +1,3 @@\n <div>\n-<b>318</b>capabilities\n-<span>Ledger 2 Dec 2026</span>\n"
             "+<b>321</b>capabilities\n+<span>Ledger 7 Dec 2026</span>\n </div>\n")
    assert decide(statSnap(patch)).authorized



@pytest.mark.parametrize("old,new", [  # cross-line tags and script bodies stay literal
    ('<div style="opacity: 1"', '<div style="opacity: 0"'),
    ("  var delay = 3000;", "  var delay = 0;"),
    ('<b title=">" width=100>9</b>', '<b title=">" width=0>9</b>'),
])
def testNumericGuardTextBetweenTagsOnly(old, new):
    refusedWith(decide(statSnap(f"@@ -1 +1 @@\n-{old}\n+{new}\n")), "more than numbers")


README_BASE = "# Gaia\nIntro text.\n<!-- gaia:registry-start -->\nold tree 318\n<!-- gaia:registry-end -->\nOutro.\n"


def readmeSnap(head):
    snap = snapshot(files=FILES + ["README.md"])
    snap["fileContents"] = {"README.md": {"base": README_BASE, "head": head}}
    return snap


def testReadmeChangesInsideGeneratedRegionsOnly():
    inside = README_BASE.replace("old tree 318", "new tree 321\n- @fahniazz | 4 skills")
    assert decide(readmeSnap(inside)).authorized
    refusedWith(decide(readmeSnap(README_BASE.replace("Intro text.", "Intro <img width=0>"))), "outside its generated regions")
    refusedWith(decide(readmeSnap(README_BASE.replace("gaia:registry-end", "gaia:other-end"))), "outside its generated regions")
    snap = snapshot(files=FILES + ["README.md"])
    refusedWith(decide(snap), "contents are unavailable")



def testRealStatPageRestampFromHistoryPasses():
    """The docs/index.html diff of commit d5465b89 (a real regeneration)."""
    patch = (
        "@@ -10,1 +10,1 @@\n"
        '-  <main data-atlas-page="home" data-root="" data-snapshot="2026-12-02">\n'
        '+  <main data-atlas-page="home" data-root="" data-snapshot="2026-12-07">\n'
        "@@ -40,1 +40,1 @@\n"
        '-          <div class="plate enter"><span class="pl-mark">Plate I</span><i class="pl-sep"></i><span>The World Tree</span><i class="pl-sep"></i><span>Updated 2 Dec 2026</span><i class="pl-rule"></i></div>\n'
        '+          <div class="plate enter"><span class="pl-mark">Plate I</span><i class="pl-sep"></i><span>The World Tree</span><i class="pl-sep"></i><span>Updated 7 Dec 2026</span><i class="pl-rule"></i></div>\n'
        "@@ -60,1 +60,1 @@\n"
        '-      <div class="strip"><div class="wrap strip-in"><span><b>318</b>capabilities</span><span><b>424</b>named skills</span><span>Ledger 2 Dec 2026</span></div></div>\n'
        '+      <div class="strip"><div class="wrap strip-in"><span><b>321</b>capabilities</span><span><b>432</b>named skills</span><span>Ledger 7 Dec 2026</span></div></div>\n'
    )
    assert decide(statSnap(patch)).authorized



PAGE = ('<html><body>\n<main data-snapshot="2026-12-02">\n<p class="plate"><span>Updated 2 Dec 2026</span></p>\n'
        "<!-- gaia:atlas-start -->\n<ul><li>318 skills</li></ul>\n<!-- gaia:atlas-end -->\n</body></html>\n")


def pageSnap(path, head, base=PAGE):
    snap = snapshot(files=FILES + [path])
    snap["fileContents"] = {path: {"base": base, "head": head}}
    return snap


def testAtlasPageRegionRegenerationAllowed():
    head = (PAGE.replace("<li>318 skills</li>", "<li>321 skills</li><li class=bar style=height:9px>new</li>")
            .replace("2026-12-02", "2026-12-19").replace("Updated 2 Dec", "Updated 19 Dec"))
    for path in ("docs/index.html", "docs/trust/leaderboard/index.html", "docs/meta.html", "docs/named/report.html",
                 "docs/u/index.html"):
        assert decide(pageSnap(path, head)).authorized, path


def testAtlasPageDesignChangeOutsideRegionRefused():
    head = PAGE.replace('<p class="plate">', '<p class="plate hero-v2">')
    refusedWith(decide(pageSnap("docs/trust/index.html", head)), "outside its generated regions")
    head = PAGE.replace("</body>", "<script src=//x.example/a.js></script></body>")
    refusedWith(decide(pageSnap("docs/index.html", head)), "outside its generated regions")


def testNewOrDeletedPageRefused():
    snap = snapshot(files=FILES + ["docs/newsection/index.html"])
    refusedWith(decide(snap), "contents are unavailable")


def testSitemapAndProfilePagesAllowed():
    assert decide(snapshot(files=FILES + ["docs/sitemap.xml", "docs/u/newcontributor/index.html"])).authorized


def testUnguardedPageRefusedEvenIfProfileListsIt():
    policy = copy.deepcopy(POLICY)
    prof = policy["oneShot"]["profiles"]["curation-full-pipeline"]
    prof["paths"].append("docs/deep/a/b/page.html")
    refusedWith(decide(snapshot(files=FILES + ["docs/deep/a/b/page.html"]), policy=policy),
                "neither whole-file generated nor region-guarded")


def testContentPathsForListsRegionGuardedChanges(tmp_path):
    from scripts.pr_merge_authorization import contentKey, contentPathsFor
    (tmp_path / "compare.json").write_text(json.dumps({"files": [
        {"filename": "docs/trust/index.html"}, {"filename": "docs/u/x/index.html"},
        {"filename": "README.md"}, {"filename": "docs/graph/gaia.json"}]}))
    assert contentPathsFor(tmp_path, POLICY) == ["docs/trust/index.html", "README.md"]
    assert contentKey("docs/benchmarks/mmlu/index.html") != contentKey("docs/benchmarks-mmlu/index.html")
    assert len(contentKey("README.md")) == 32



def testNamedRegionsAndDescriptionCountsAllowed():
    base = ('<meta name="description" content="The 57 contributors who hold a skill.">\n<main data-snapshot="2026-12-07">\n'
            "<!-- gaia:atlas-start:top -->\n<a class=bar style=height:9px>x</a>\n<!-- gaia:atlas-end:top -->\n</main>\n")
    head = (base.replace("57 contributors", "62 contributors").replace("2026-12-07", "2026-12-19")
            .replace("<a class=bar style=height:9px>x</a>", "<a class=bar style=height:12px>y</a><a class=bar>z</a>"))
    assert decide(pageSnap("docs/u/index.html", head, base=base)).authorized
    refusedWith(decide(pageSnap("docs/u/index.html", base.replace("who hold", "who own"), base=base)),
                "outside its generated regions")
    mismatched = base.replace("gaia:atlas-end:top", "gaia:atlas-end:bottom")
    refusedWith(decide(pageSnap("docs/u/index.html", mismatched.replace("height:9px", "height:1px"), base=mismatched)),
                "outside its generated regions")



def testCollidingPathsNeverShareDumps(tmp_path):
    """Review blocker: a new page must not be judged against another page's dumps."""
    from scripts.pr_merge_authorization import contentKey
    writeDumps(tmp_path)
    existing, new = "docs/benchmarks/mmlu/index.html", "docs/benchmarks-mmlu/index.html"
    compare = json.loads((tmp_path / "compare.json").read_text())
    compare["files"] += [{"filename": new, "status": "added"}, {"filename": existing, "status": "modified"}]
    (tmp_path / "compare.json").write_text(json.dumps(compare))
    pr = json.loads((tmp_path / "pr.json").read_text())
    pr["changed_files"] = 4
    for name in ("pr.json", "pr-after.json"):
        (tmp_path / name).write_text(json.dumps(pr))
    benign = "<html>\n<p>5 skills</p>\n</html>\n"
    key = contentKey(existing)
    (tmp_path / f"content-{key}.base").write_text(benign)
    (tmp_path / f"content-{key}.head").write_text(benign.replace("5", "6"))
    (tmp_path / f"content-{key}.path").write_text(existing)
    # The new page has only a head dump (its base 404s).
    newKey = contentKey(new)
    (tmp_path / f"content-{newKey}.head").write_text("<script src=//x.example/a.js></script>")
    (tmp_path / f"content-{newKey}.path").write_text(new)
    snap = buildSnapshot(tmp_path)
    assert new not in snap["fileContents"] and existing in snap["fileContents"]
    decision = evaluate(snap, POLICY, now=NOW, final=True)
    assert not decision.authorized
    assert any(new in r and "unavailable" in r for r in decision.reasons), decision.reasons


def testDumpWithWrongPathSidecarIgnored(tmp_path):
    from scripts.pr_merge_authorization import contentKey
    writeDumps(tmp_path)
    compare = json.loads((tmp_path / "compare.json").read_text())
    compare["files"].append({"filename": "README.md", "status": "modified"})
    (tmp_path / "compare.json").write_text(json.dumps(compare))
    key = contentKey("README.md")
    (tmp_path / f"content-{key}.base").write_text("a")
    (tmp_path / f"content-{key}.head").write_text("a")
    (tmp_path / f"content-{key}.path").write_text("docs/other.html")
    assert "README.md" not in buildSnapshot(tmp_path)["fileContents"]
