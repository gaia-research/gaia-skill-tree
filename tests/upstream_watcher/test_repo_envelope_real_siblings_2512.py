"""Sibling suites of one upstream repository, using the real registry records (#2512, #2495).

The findings come from the real ``registry/named`` records of ``garrytan/gstack`` and
``ruvnet/ruflo`` through the real release comparison. GitHub is in memory and nothing here
reaches the network. The legacy issues are byte-exact copies of the public ones.
"""
import copy
import hashlib
import itertools
import json
import socket
from pathlib import Path

import pytest

from scripts.upstream_watcher import approval, batch, envelope as wire, records, repository_batch as rb
from scripts.upstream_watcher.finder import UnknownEvidenceError, compute_finding
from scripts.upstream_watcher.live import LiveGh
from test_count_2278 import ConnectionRunner, mixedRows
from upstream_fakes import FakeGh

LEGACY = json.loads((Path(__file__).parent / "fixtures/legacy_issues_2512.json").read_text(encoding="utf-8"))["issues"]
# The sibling sets named in #2512. If curation moves one of these suites to another
# repository or removes it, update this table; the rules below do not depend on the names.
SIBLINGS = {
    "garrytan/gstack": {"garrytan/garrytan", "garrytan/gstack"},
    "ruvnet/ruflo": {"ruvnet/dual-mode", "ruvnet/flow-nexus", "ruvnet/github-suite",
                     "ruvnet/reasoningbank", "ruvnet/ruflo", "ruvnet/ruflo-v3"},
}
REPOSITORIES = sorted(SIBLINGS)


@pytest.fixture(autouse=True)
def noNetwork(monkeypatch):
    def deny(*args, **kwargs):
        raise AssertionError("offline sibling test attempted network")
    monkeypatch.setattr(socket.socket, "connect", deny)
    monkeypatch.setattr(socket.socket, "connect_ex", deny)


@pytest.fixture(scope="module")
def realAuthority():
    return approval.named_authority()


@pytest.fixture
def authority(realAuthority, monkeypatch):
    """The real registry records, read once. The approval code reads the same copy."""
    monkeypatch.setattr(approval, "named_authority", lambda: realAuthority)
    return realAuthority


@pytest.fixture(scope="module")
def index():
    return rb.prechecks.load_registry_index()


def realFinding(authority, identifier, version="v99.0.0", repo=None, adds=("shared-new",)):
    """The finding the poll stage builds for one real record and one release."""
    repo = repo or wire.authority_repository(identifier, authority)
    found = compute_finding(authority[identifier], {
        "tag_name": version, "published_at": "2026-12-20T00:00:00Z",
        "html_url": f"https://github.com/{repo}/releases/tag/{version}"})
    return {**found, "mode": "components", "componentAdds": list(adds), "componentRemoves": [],
            "linkLiveness": [], "nameDrift": []}


def familyFindings(authority, repo, version="v99.0.0"):
    return [realFinding(authority, identifier, version) for identifier in sorted(SIBLINGS[repo])]


@pytest.fixture
def apply(authority, index):
    def run(gh, findings, **kwargs):
        return rb.run_repository_batch(copy.deepcopy(findings), gh, True, authority,
                                       index_loader=lambda: index, **kwargs)
    return run


def stored(gh, number, authority):
    row = gh.issues[number]
    payload = wire.read(row["body"], authority, title_text=row["title"], comments=gh.list_comments(number))
    return {f["skillId"]: f for f in payload["findings"]}


def dispatch(monkeypatch, finding, **change):
    values = {"EVENT_NAME": "workflow_dispatch", "INPUT_REFIRE": "false", "NAMED_SKILL_ID": finding["skillId"],
              "FINDING_SHA256": finding["payloadSha256"], "APPROVED_SOURCE_URL": finding["sourceUrl"], **change}
    for name, value in values.items():
        monkeypatch.setenv(name, value)


# The registry itself ------------------------------------------------------------------------

@pytest.mark.parametrize("repo", REPOSITORIES)
def test_registry_still_holds_the_siblings_named_in_the_issue(authority, repo):
    found = {identifier for identifier, meta in authority.items()
             if meta.get("suiteComponents") and rb._safe_authority_repo(identifier, authority) == repo}
    assert SIBLINGS[repo] <= found


# One umbrella, one scope per sibling ----------------------------------------------------------

@pytest.mark.parametrize("repo", REPOSITORIES)
def test_all_siblings_share_one_umbrella_and_a_rerun_writes_nothing(apply, authority, repo):
    findings = familyFindings(authority, repo)
    gh = FakeGh()
    report, code = apply(gh, findings)
    assert code == 0 and report["unknownEvidence"] == []
    assert report["actualIssuesCreated"] == 1 and len(gh.issues) == 1
    number = report["repositories"][0]["umbrella"]
    members = stored(gh, number, authority)
    assert set(members) == SIBLINGS[repo]
    # Same version, same source, same candidate slug: the digests still differ per suite.
    assert len({f["payloadSha256"] for f in members.values()}) == len(members)

    saved = copy.deepcopy(gh.issues)
    for order in (findings, findings[::-1]):
        gh.writes.clear()
        again, code = apply(gh, order)
        assert code == 0 and again["repositories"][0]["outcome"] == "noop"
        assert gh.writes == [] and gh.issues == saved


@pytest.mark.parametrize("repo", REPOSITORIES)
def test_approving_one_sibling_approves_no_other(apply, authority, monkeypatch, repo):
    gh = FakeGh()
    report, _code = apply(gh, familyFindings(authority, repo))
    row = gh.issues[report["repositories"][0]["umbrella"]]
    members = stored(gh, row["number"], authority)
    for approved, other in itertools.permutations(sorted(members), 2):
        dispatch(monkeypatch, members[approved])
        selected, digest = approval.workflow_payload(row["body"], title=row["title"])
        assert selected == members[approved] and digest == members[approved]["payloadSha256"]
        marker = [{"id": 1, "body": approval.approval_marker(digest),
                   "user": {"login": "github-actions[bot]", "type": "Bot"}}]
        assert approval.latest_approval_sha(marker) == members[approved]["payloadSha256"]
        assert approval.latest_approval_sha(marker) != members[other]["payloadSha256"]
        # The approved digest cannot be spent on a sibling, in either selector.
        for change in ({"NAMED_SKILL_ID": other}, {"FINDING_SHA256": members[other]["payloadSha256"]}):
            dispatch(monkeypatch, members[approved], **change)
            with pytest.raises(approval.PayloadError, match="named approval selector"):
                approval.workflow_payload(row["body"], title=row["title"])


@pytest.mark.parametrize("repo", REPOSITORIES)
def test_a_sibling_found_later_joins_the_umbrella_and_is_not_a_conflict(apply, authority, repo):
    findings = familyFindings(authority, repo)
    gh = FakeGh()
    report, code = apply(gh, findings[:1])
    number = report["repositories"][0]["umbrella"]
    first = stored(gh, number, authority)
    for count in range(2, len(findings) + 1):
        report, code = apply(gh, findings[:count])
        assert code == 0 and report["repositories"][0]["outcome"] == "updated"
        assert list(gh.issues) == [number]
        now = stored(gh, number, authority)
        assert len(now) == count
        assert now[findings[0]["skillId"]] == first[findings[0]["skillId"]]


@pytest.mark.parametrize("repo", REPOSITORIES)
def test_a_run_that_finds_only_one_sibling_keeps_the_others(apply, authority, repo):
    """A sibling can be up to date today while an older finding for another one still waits."""
    findings = familyFindings(authority, repo)
    gh = FakeGh()
    report, _code = apply(gh, findings)
    number = report["repositories"][0]["umbrella"]
    before = stored(gh, number, authority)
    gh.writes.clear()
    report, code = apply(gh, findings[-1:])
    assert code == 0 and report["repositories"][0]["outcome"] == "noop" and gh.writes == []
    name = findings[-1]["skillId"]
    report, code = apply(gh, [realFinding(authority, name, "v99.1.0")])
    assert code == 0 and report["repositories"][0]["outcome"] == "updated"
    after = stored(gh, number, authority)
    assert set(after) == set(before) and {n for n in after if after[n] != before[n]} == {name}


@pytest.mark.parametrize("repo", REPOSITORIES)
def test_a_new_version_for_one_sibling_drops_only_its_own_approval(apply, authority, monkeypatch, repo):
    findings = familyFindings(authority, repo)
    gh = FakeGh()
    report, _code = apply(gh, findings)
    number = report["repositories"][0]["umbrella"]
    old = stored(gh, number, authority)
    gh.edit_labels(number, add=["upstream:approved"])
    moved = findings[0]["skillId"]
    gh.comment(number, approval.approval_marker(old[moved]["payloadSha256"]))
    gh.writes.clear()

    findings[0] = realFinding(authority, moved, "v99.1.0")
    report, code = apply(gh, findings)
    assert code == 0 and report["repositories"][0]["outcome"] == "updated"
    # The repository label goes before the body changes, so no moment shows both.
    assert [write[0] for write in gh.writes] == ["labels", "edit"]
    labels = batch.label_names(gh.issues[number])
    assert "upstream:approved" not in labels and "upstream:needs-info" in labels

    new, row = stored(gh, number, authority), gh.issues[number]
    assert {name for name in new if new[name] != old[name]} == {moved}
    assert new[moved]["newVersion"] == "v99.1.0"
    assert approval.latest_approval_sha(gh.list_comments(number)) != new[moved]["payloadSha256"]
    dispatch(monkeypatch, old[moved])
    with pytest.raises(approval.PayloadError, match="missing, stale or conflicting"):
        approval.workflow_payload(row["body"], title=row["title"])
    for name in set(new) - {moved}:
        dispatch(monkeypatch, old[name])
        assert approval.workflow_payload(row["body"], title=row["title"])[1] == new[name]["payloadSha256"]

    gh.writes.clear()
    _report, code = apply(gh, findings)
    assert code == 0 and gh.writes == []


# Fail closed: nothing is written anywhere, including in a healthy repository -------------------

def healthy(authority):
    """A finding of an unrelated repository. Its create must not happen when the run refuses."""
    return realFinding(authority, "garrytan/gbrain")


def umbrella(payload, number=70):
    return {"number": number, "state": "open", "title": f"[upstream] {payload['repository']} → v99.0.0",
            "body": batch.payload_block(payload), "labels": ["upstream:release"]}


def envelopeOf(apply, authority, repo):
    gh = FakeGh()
    report, _code = apply(gh, familyFindings(authority, repo))
    return report["repositories"][0]["payload"]


def assertRefused(gh, saved, report, code, source="repository-plan"):
    assert code == 3 and report["unknownEvidence"][0]["source"] == source
    assert report["actualIssuesCreated"] == report["actualIssuesUpdated"] == 0
    assert gh.writes == [] and gh.issues == saved


def renameForeign(payload):
    payload["findings"][0]["skillId"] = "garrytan/gbrain"
    payload["findings"][0] = wire.seal(payload["findings"][0])


def renameUnknown(payload):
    payload["findings"][0]["skillId"] = "ruvnet/not-in-the-registry"
    payload["findings"][0] = wire.seal(payload["findings"][0])


def repeatSibling(payload):
    payload["findings"].insert(1, copy.deepcopy(payload["findings"][0]))


def conflictingSibling(payload):
    twin = copy.deepcopy(payload["findings"][0])
    twin["componentAdds"] = ["other"]
    payload["findings"].insert(1, wire.seal(twin))


def borrowDigest(payload):
    payload["findings"][0]["payloadSha256"] = payload["findings"][1]["payloadSha256"]


def editVersion(payload):
    payload["findings"][0]["newVersion"] = "v99.0.1"


@pytest.mark.parametrize("damage", [renameForeign, renameUnknown, repeatSibling, conflictingSibling, borrowDigest,
                                    editVersion], ids=lambda f: f.__name__)
@pytest.mark.parametrize("repo", REPOSITORIES)
def test_a_damaged_umbrella_refuses_the_whole_run(apply, authority, repo, damage):
    payload = envelopeOf(apply, authority, repo)
    damage(payload)
    gh = FakeGh([umbrella(wire.seal(payload))])  # the outer digest is valid, so only the inner rules can refuse
    saved = copy.deepcopy(gh.issues)
    report, code = apply(gh, [healthy(authority), *familyFindings(authority, repo)])
    assertRefused(gh, saved, report, code)


@pytest.mark.parametrize("repo", REPOSITORIES)
def test_an_edited_umbrella_body_refuses_the_whole_run(apply, authority, repo):
    gh = FakeGh([umbrella(envelopeOf(apply, authority, repo))])
    gh.issues[70]["body"] = gh.issues[70]["body"].replace('"previousVersion": "v', '"previousVersion": "w', 1)
    saved = copy.deepcopy(gh.issues)
    report, code = apply(gh, [healthy(authority), *familyFindings(authority, repo)])
    assertRefused(gh, saved, report, code)
    assert "does not match the payload" in report["unknownEvidence"][0]["detail"]


@pytest.mark.parametrize("identifier,repo", [
    ("garrytan/gbrain", "garrytan/gstack"),   # a real suite of another repository
    ("ruvnet/agentdb", "ruvnet/ruflo"),       # the old AgentDB source
    ("ruvnet/ruflo", "ruvnet/agentdb"),
    ("ruvnet/dual-mode", "garrytan/gstack"),
])
def test_a_finding_outside_the_sibling_set_refuses_the_whole_run(apply, authority, identifier, repo):
    foreign = {**realFinding(authority, identifier), "sourceUrl": f"https://github.com/{repo}/releases/tag/v99.0.0"}
    gh = FakeGh()
    report, code = apply(gh, [healthy(authority), foreign])
    assertRefused(gh, {}, report, code)
    assert "conflicts with registry release authority" in report["unknownEvidence"][0]["detail"]


@pytest.mark.parametrize("repo", REPOSITORIES)
def test_two_different_findings_for_one_sibling_refuse_the_whole_run(apply, authority, repo):
    findings = familyFindings(authority, repo)
    findings.append(realFinding(authority, findings[0]["skillId"], "v99.1.0"))
    gh = FakeGh()
    report, code = apply(gh, [healthy(authority), *findings])
    assertRefused(gh, {}, report, code)
    assert "conflicting duplicate" in report["unknownEvidence"][0]["detail"]


@pytest.mark.parametrize("repo", REPOSITORIES)
def test_an_unconfirmed_issue_inventory_stops_before_any_write(authority, index, repo):
    runner = ConnectionRunner(mixedRows(), counts=[(217, 6)] * 20, open_count=226)
    report, code = rb.run_repository_batch(familyFindings(authority, repo), LiveGh(runner=runner), True, authority,
                                           index_loader=lambda: index)
    assert code == 3 and "not confirmed" in report["unknownEvidence"][0]["detail"]
    assert runner.writes == []


# AgentDB has its own repository ----------------------------------------------------------------

def test_agentdb_never_takes_a_ruflo_release(apply, authority):
    with pytest.raises(UnknownEvidenceError, match="must be ruvnet/agentdb"):
        realFinding(authority, "ruvnet/agentdb", repo="ruvnet/ruflo")
    gh = FakeGh()
    report, code = apply(gh, [*familyFindings(authority, "ruvnet/ruflo"), realFinding(authority, "ruvnet/agentdb")])
    assert code == 0
    rows = {row["repository"]: row for row in report["repositories"]}
    assert set(rows) == {"ruvnet/agentdb", "ruvnet/ruflo"} and len(gh.issues) == 2
    assert set(stored(gh, rows["ruvnet/agentdb"]["umbrella"], authority)) == {"ruvnet/agentdb"}
    assert set(stored(gh, rows["ruvnet/ruflo"]["umbrella"], authority)) == SIBLINGS["ruvnet/ruflo"]


# A second writer between the plan and the write --------------------------------------------------

class RacingGh(FakeGh):
    """Another writer changes the umbrella just before the reads listed in *at*."""

    def __init__(self, issues, at, change):
        super().__init__(issues)
        self.at, self.change, self.reads = set(at), change, 0

    def get_issue(self, number):
        self.reads += 1
        if self.reads in self.at:
            self.change(self.issues[number])
            self.issues[number]["updated_at"] = self.stamp()
        return super().get_issue(number)


def raceSetup(apply, authority, at):
    """The umbrella holds one sibling. Its candidate is escalated while the run adds the second one."""
    findings = familyFindings(authority, "garrytan/gstack")
    seed = FakeGh()
    report, _code = apply(seed, findings[:1])
    row = seed.issues[report["repositories"][0]["umbrella"]]

    def escalate(issue):
        payload = wire.read(issue["body"], authority)
        payload["findings"][0]["candidates"][0].update(status="escalated", child=4321)
        payload["findings"][0] = wire.seal(payload["findings"][0])
        issue["body"] = wire.render(wire.seal(payload))
    return findings, RacingGh([row], at, escalate), row["number"]


@pytest.mark.parametrize("read", [1, 2], ids=["before-adoption", "at-the-write"])
def test_a_concurrent_edit_is_replanned_and_not_lost(apply, authority, read):
    findings, gh, number = raceSetup(apply, authority, [read])
    gh.add({"number": 4321, "title": "[intake] garrytan/shared-new", "labels": ["upstream:child"],
            "body": f"Umbrella: #{number}"})
    report, code = apply(gh, findings)
    assert code == 0 and report["repositories"][0]["outcome"] == "updated"
    members = stored(gh, number, authority)
    assert set(members) == SIBLINGS["garrytan/gstack"]
    row = members[findings[0]["skillId"]]["candidates"][0]
    assert (row["status"], row["child"]) == ("escalated", 4321)


def test_an_umbrella_that_keeps_changing_is_left_alone(apply, authority):
    findings, gh, _number = raceSetup(apply, authority, range(1, 50))
    report, code = apply(gh, findings)
    assert code == 0 and report["repositories"][0]["outcome"] == "raced-skip"
    assert gh.writes == [] and report["actualIssuesUpdated"] == 0


# The live legacy issues --------------------------------------------------------------------------

def test_legacy_fixture_is_the_ratified_1833_body():
    body = next(row["body"] for row in LEGACY if row["number"] == 1833)
    # The founder record hashed `gh --jq .body` output, which ends in one extra newline.
    assert hashlib.sha256((body + "\n").encode()).hexdigest() == (
        "9344b0c025eea552cd461bb892ef82e1b88d5530a495f347bfd71f1daac74cc6")


@pytest.mark.parametrize("present,held", [
    ((1833, 2168, 2169, 2203, 2226), {"garrytan/gstack", "ruvnet/agentdb", "ruvnet/ruflo"}),
    ((1833,), {"ruvnet/agentdb", "ruvnet/ruflo"}),
    ((2203,), {"garrytan/gstack"}),
    ((2226,), {"garrytan/gstack"}),
    ((2168, 2169), set()),  # closed, and settled by the founder on 2026-12-27 (card gstack-closed)
], ids=["all", "1833", "2203", "2226", "closed-only"])
def test_real_legacy_issues_hold_their_whole_repository_and_nothing_else(apply, authority, present, held):
    gh = FakeGh([row for row in LEGACY if row["number"] in present])
    saved = copy.deepcopy(gh.issues)
    findings = [healthy(authority), realFinding(authority, "ruvnet/agentdb"),
                *(f for repo in REPOSITORIES for f in familyFindings(authority, repo))]
    ruflo = {"ruvnet/agentdb": {"id": "ruvnet/agentdb", "links": {"github": "https://github.com/ruvnet/ruflo"}}}
    report, code = apply(gh, findings, historical_loader=lambda identifier: ruflo)
    assert code == 0, report["unknownEvidence"]
    outcomes = {row["repository"]: row["outcome"] for row in report["repositories"]}
    assert {repo for repo, outcome in outcomes.items() if outcome == "held"} == held
    assert {repo for repo, outcome in outcomes.items() if outcome == "created"} == set(outcomes) - held
    assert outcomes["garrytan/gbrain"] == "created"
    assert {number: gh.issues[number] for number in saved} == saved


@pytest.mark.parametrize("number,added", [(2999, ""), (2168, "\n")], ids=["not-approved", "edited"])
def test_closed_legacy_history_that_no_ruling_settled_holds_as_before(apply, authority, number, added):
    [row] = [row for row in LEGACY if row["number"] == 2168]
    gh = FakeGh([{**row, "number": number, "body": row["body"] + added}])
    report, code = apply(gh, [healthy(authority), *familyFindings(authority, "garrytan/gstack")])
    assert code == 0, report["unknownEvidence"]
    assert {r["repository"]: r["outcome"] for r in report["repositories"]} == {
        "garrytan/gbrain": "created", "garrytan/gstack": "held"}


def test_a_large_real_family_uses_records_and_stays_idempotent(apply, authority):
    findings = [realFinding(authority, name, adds=[f"candidate-{i:03d}" for i in range(60)])
                for name in sorted(SIBLINGS["ruvnet/ruflo"])]
    gh = FakeGh()
    report, code = apply(gh, findings)
    assert code == 0 and report["repositories"][0]["wirePayload"]["candidateRecords"]["rows"] == 360
    number = report["repositories"][0]["umbrella"]
    assert all(len(f["candidates"]) == 60 for f in stored(gh, number, authority).values())
    assert records.trusted_comments(gh.list_comments(number))
    gh.writes.clear()
    _report, code = apply(gh, findings)
    assert code == 0 and gh.writes == []
