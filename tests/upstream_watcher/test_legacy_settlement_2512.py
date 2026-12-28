"""Exactly the legacy issues the founder settled stop holding, and only while closed and unchanged (#2512).

The 36 issues are byte-exact copies of the public ones and the suites are the real registry records.
GitHub is in memory and nothing here reaches the network.
"""
import copy
import json
from pathlib import Path
import shutil

import pytest

from scripts.upstream_watcher import approval, batch, envelope as wire, legacy_settlement as settlement
from scripts.upstream_watcher import repository_batch as rb
from scripts.upstream_watcher.approval import canonical_hash
import test_repo_envelope_real_siblings_2512 as siblings
from upstream_fakes import FakeGh

noNetwork, realAuthority, authority = siblings.noNetwork, siblings.realAuthority, siblings.authority
index, apply = siblings.index, siblings.apply

FIXTURES = Path(__file__).parent / "fixtures"
ISSUES = {row["number"]: row for name in ("legacy_issues_2512.json", "legacy_ruflo_closed_2512.json")
          for row in json.loads((FIXTURES / name).read_text(encoding="utf-8"))["issues"]}
GSTACK, RUFLO, AGENTDB = "garrytan/gstack", "ruvnet/ruflo", "ruvnet/agentdb"
# Written out a second time on purpose: a wider list in the code must fail here.
APPROVED = {
    GSTACK: {2168, 2169, 2203, 2226},
    RUFLO: {1034, 1035, 1036, 1037, 1038, 1039, 1040, 1574, 1575, 1576, 1577, 1578, 1602, 1603, 1604, 1605, 1606,
            1614, 1615, 1616, 1617, 1630, 1631, 1632, 1707, 1708, 1709, 1710, 1760, 1775, 1796, 1833},
    AGENTDB: {1034, 1574, 1602, 1614, 1630, 1707, 1760, 1775, 1796, 1833},
}
CASES = [(repo, number) for repo in APPROVED for number in sorted(APPROVED[repo])]


def pastRecord(identifier):
    """AgentDB's release source before it moved, as the pinned commit records it."""
    if identifier != AGENTDB:
        return {}
    return {identifier: {"id": identifier, "links": {"github": "https://github.com/ruvnet/ruflo"}}}


def closed(number, /, **change):
    return {**copy.deepcopy(ISSUES[number]), "state": "closed", "closed_at": "2026-12-27T00:00:00Z", **change}


def held(repo, issues, authority, *extra):
    gh = FakeGh(issues)
    _found, holds, _stored = rb.inspect_history(repo, rb.read_repository_live(gh), gh, authority, rb.policy_record(),
                                                pastRecord, *extra)
    assert gh.writes == []
    return [hold["issue"] for hold in holds]


def withPayload(row, **change):
    """The same issue with another valid payload in its body."""
    payload = {**approval.extract_payload(row["body"])[0], **change}
    if "payloadSha256" in payload:
        payload["payloadSha256"] = canonical_hash(payload)
    start, end = row["body"].index("{"), row["body"].index("\n-->")
    return {**row, "body": row["body"][:start] + json.dumps(payload) + row["body"][end:]}


# -- each approved issue, and nothing about it changed ------------------------------------------

def test_the_code_settles_exactly_the_issues_the_founder_approved():
    proven = settlement.provenDigests()
    assert {repo: set(digests) for repo, digests in proven.items()} == APPROVED
    assert {ruling.packet for ruling in settlement.RULINGS} == {
        "223f19c49fbedc855f42889accd1aaa689a3ef8da8f3103d07e1b3f1be1bebc6",
        "20a75cbe33d3f0b3f6e14207c8ee301356261e9d8db4b76e6691182bb833ffd8"}
    assert set(ISSUES) == APPROVED[GSTACK] | APPROVED[RUFLO]


@pytest.mark.parametrize("repo,number", CASES)
def test_an_approved_issue_settles_only_when_it_is_closed_and_unchanged(authority, repo, number):
    assert held(repo, [closed(number)], authority) == []
    for change in ({"state": "open", "closed_at": None}, {"body": ISSUES[number]["body"] + " "},
                   {"body": "." + ISSUES[number]["body"]}):
        assert held(repo, [closed(number, **change)], authority) == [number], change
    assert held(repo, [withPayload(closed(number), componentAdds=["new-part"])], authority) == [number]
    assert held(repo, [withPayload(closed(number), releasedAt="2026-01-01T00:00:00Z")], authority) == [number]


def test_an_issue_without_a_clear_state_holds(authority):
    issue = closed(2168)
    [hold] = [wire.migration_plan(issue, approval.extract_payload(issue["body"])[0], authority, {}, rb.policy_record())]
    approved = settlement.approvedDigests(GSTACK)
    assert settlement.isSettled(issue, hold, approved)
    for state in (None, "", "CLOSED", "locked", True):
        assert not settlement.isSettled({**issue, "state": state}, hold, approved)
    del issue["state"]
    assert not settlement.isSettled(issue, hold, approved)


# -- nothing else ------------------------------------------------------------------------------

@pytest.mark.parametrize("repo,number", [(GSTACK, 2168), (RUFLO, 1575), (AGENTDB, 1833)])
def test_an_issue_outside_the_packet_holds_even_with_an_approved_body(authority, repo, number):
    """There is no rule for closed issues as such. The number counts as well as the body."""
    assert held(repo, [closed(number), closed(number, number=2999)], authority) == [2999]


def test_the_body_of_one_approved_issue_does_not_settle_another(authority):
    assert held(RUFLO, [closed(1575, number=1576)], authority) == [1576]
    # #2168 and #2203 have the same approved body, so only a swap with another body can show it here.
    assert held(GSTACK, [closed(2169, number=2168)], authority) == [2168]


def moveSuite(authority, identifier, repo):
    """The registry after *identifier* moved to *repo*. The other records stay as they are."""
    moved = {"id": identifier, "links": {"github": f"https://github.com/{repo}"}}
    return {**authority, identifier: {**moved, "suiteComponents": []}}


def test_the_agentdb_answer_covers_only_its_ten_issues(authority):
    """If another Ruflo suite moved there too, its settled issues would still hold AgentDB."""
    moved = moveSuite(authority, "ruvnet/dual-mode", AGENTDB)
    past = {"id": "ruvnet/dual-mode", "links": {"github": "https://github.com/ruvnet/ruflo"}}
    gh = FakeGh([closed(number) for number in APPROVED[RUFLO]])
    _found, holds, _stored = rb.inspect_history(
        AGENTDB, rb.read_repository_live(gh), gh, moved, rb.policy_record(),
        lambda name: {name: past} if name == "ruvnet/dual-mode" else pastRecord(name))
    dualMode = [n for n in sorted(APPROVED[RUFLO]) if '"skillId": "ruvnet/dual-mode"' in ISSUES[n]["body"]]
    assert dualMode == [1035, 1575, 1603, 1615, 1631, 1708] == [hold["issue"] for hold in holds]


def test_a_settled_issue_still_holds_a_repository_no_ruling_names(authority):
    moved = moveSuite(authority, "ruvnet/flow-nexus", "ruvnet/elsewhere")
    past = {"ruvnet/flow-nexus": {"id": "ruvnet/flow-nexus", "links": {"github": "https://github.com/ruvnet/ruflo"}}}
    gh = FakeGh([closed(1036)])
    live = rb.read_repository_live(gh)
    for repo, expected in (("ruvnet/elsewhere", [1036]), (RUFLO, [])):
        _found, holds, _stored = rb.inspect_history(repo, live, gh, moved, rb.policy_record(), lambda name: past)
        assert [hold["issue"] for hold in holds] == expected


def gbrainLegacy(number=2168):
    """A closed legacy issue of another held repository, under a number that is approved for gstack."""
    row = closed(number, title="[upstream:bootstrap] garrytan/gbrain → baseline at v1.91.242.0")
    return withPayload(row, skillId="garrytan/gbrain",
                       sourceUrl="https://github.com/garrytan/gbrain/releases/tag/v1.91.242.0")


def test_other_repositories_hold_as_before_and_read_no_approval(authority, monkeypatch, capsys, tmp_path):
    assert held("garrytan/gbrain", [gbrainLegacy()], authority) == [2168]
    monkeypatch.setattr(settlement, "PLAN", tmp_path / "missing.json")
    monkeypatch.setattr(settlement, "ANSWERS", tmp_path / "missing.json")
    capsys.readouterr()
    others = ["garrytan/gbrain", "addyosmani/agent-skills", "firecrawl/firecrawl", "gsd-build/get-shit-done",
              "heygen-com/hyperframes", "leonxlnx/taste-skill", "mattpocock/skills", "obra/superpowers"]
    assert [settlement.approvedDigests(repo) for repo in others] == [{}] * len(others)
    assert held("garrytan/gbrain", [gbrainLegacy()], authority) == [2168]
    assert capsys.readouterr().err == ""


# -- the approval data must be whole --------------------------------------------------------------

@pytest.fixture
def records(tmp_path, monkeypatch):
    """Editable copies of the plan and of the recorded answers."""
    for name in ("PLAN", "ANSWERS"):
        shutil.copy(getattr(settlement, name), tmp_path / name)
        monkeypatch.setattr(settlement, name, tmp_path / name)
    return tmp_path


def edit(path, change):
    record = json.loads(path.read_text(encoding="utf-8"))
    change(record)
    path.write_text(json.dumps(record), encoding="utf-8")


def answer(record, card="gstack-closed"):
    return next(row for row in record["decisions"] if row["id"] == card)


def widen(record):
    """Add one more issue to the packet and seal it again."""
    packet = record["packets"][0]
    packet["rulingsNeeded"][1]["issues"].append(2999)
    packet["issues"].append(copy.deepcopy(packet["issues"][0]))
    packet["issues"][-1]["reference"]["issue"] = 2999
    packet["payloadSha256"] = canonical_hash(packet)


BROKEN_TEXT = ["", "{", "null", "[]", "{}", '{"packets": 1, "decisions": 1}', '{"packets": [], "decisions": []}',
               '{"packets": [1], "decisions": [1]}', "[" * 100_000, "\x00"]
BROKEN_PLANS = [
    widen,
    lambda record: record["packets"].pop(),
    lambda record: record["packets"].append(copy.deepcopy(record["packets"][0])),
    lambda record: record["packets"][1]["issues"][0]["reference"].update(bodySha256="0" * 64),
    lambda record: record["packets"][1]["rulingsNeeded"].pop(),
    lambda record: record["packets"][0].update(status="approved"),
]
BROKEN_ANSWERS = [
    lambda record: record["decisions"].remove(answer(record)),
    lambda record: record["decisions"].append(copy.deepcopy(answer(record))),
    lambda record: answer(record).update(choice="no"),
    lambda record: answer(record).update(choice=None),
    lambda record: answer(record).pop("choice"),
    lambda record: answer(record).update(appliesTo=answer(record, "gstack-open")["appliesTo"]),
    lambda record: answer(record).update(appliesTo=answer(record)["appliesTo"].replace("223f", "223e")),
    lambda record: answer(record, "ruflo-agentdb").update(choice="no"),
]


def assertNothingSettled(authority, capsys):
    capsys.readouterr()
    for repo, numbers in APPROVED.items():
        assert held(repo, [closed(number) for number in numbers], authority) == sorted(numbers)
        assert f"::warning::the settled legacy issues of {repo} cannot be proven" in capsys.readouterr().err


@pytest.mark.parametrize("name", ["PLAN", "ANSWERS"])
@pytest.mark.parametrize("text", [None, *BROKEN_TEXT], ids=lambda text: repr(text)[:24])
def test_a_missing_or_malformed_record_settles_nothing(authority, records, capsys, name, text):
    if text is None:
        (records / name).unlink()
    else:
        (records / name).write_text(text, encoding="utf-8")
    assertNothingSettled(authority, capsys)


@pytest.mark.parametrize("name,change", [("PLAN", c) for c in BROKEN_PLANS] + [("ANSWERS", c) for c in BROKEN_ANSWERS])
def test_an_edited_record_settles_nothing(authority, records, capsys, name, change):
    edit(records / name, change)
    assertNothingSettled(authority, capsys)


TEN = tuple(sorted(APPROVED[AGENTDB]))


@pytest.mark.parametrize("card,change", [
    ("gstack-closed", {"issues": (2168, 2169, 2999)}),        # an issue that is in no packet
    ("ruflo-agentdb", {"issues": (*TEN, 1035)}),              # an issue of the packet, but not of this question
    ("ruflo-agentdb", {"issues": TEN[:-1]}),                  # a shorter list is not what the card said either
    ("gstack-closed", {"frees": "garrytan/gbrain"}),          # another repository
    ("gstack-closed", {"packet": settlement.RUFLO}),          # another approved packet
    ("gstack-closed", {"packet": "a" * 64}),                  # a packet nobody approved
    ("gstack-closed", {"card": "no-such-card"}),              # an answer nobody gave
    ("gstack-closed", {"card": "gstack-open"}),               # the answer to another question
    ("gstack-closed", {"decision": 1}),
])
def test_an_edit_of_the_list_in_the_code_alone_settles_nothing(authority, monkeypatch, capsys, card, change):
    monkeypatch.setattr(settlement, "RULINGS", tuple(
        ruling._replace(**change) if ruling.card == card else ruling for ruling in settlement.RULINGS))
    assertNothingSettled(authority, capsys)
    assert settlement.approvedDigests("garrytan/gbrain") == {}


def test_deleting_a_row_withdraws_only_that_ruling(authority, monkeypatch):
    monkeypatch.setattr(settlement, "RULINGS", tuple(r for r in settlement.RULINGS if r.card != "ruflo-agentdb"))
    issues = [closed(number) for number in TEN]
    assert held(AGENTDB, issues, authority) == list(TEN) and held(RUFLO, issues, authority) == []


@pytest.mark.parametrize("withdrawn", [("ruflo-closed",), ("ruflo-open",), ("ruflo-closed", "ruflo-open")], ids="+".join)
@pytest.mark.parametrize("order", [1, -1], ids=["as-listed", "reversed"])
def test_an_issue_no_longer_settled_for_ruflo_holds_agentdb_again(authority, monkeypatch, capsys, withdrawn, order):
    """The founder was asked: "Once settled for ruvnet/ruflo, may they also stop holding ruvnet/agentdb?"."""
    back = {number for ruling in settlement.RULINGS if ruling.card in withdrawn for number in ruling.issues}
    monkeypatch.setattr(settlement, "RULINGS", tuple(r for r in settlement.RULINGS if r.card not in withdrawn)[::order])
    for repo, expected in ((RUFLO, back), (AGENTDB, back & APPROVED[AGENTDB]), (GSTACK, set())):
        assert held(repo, [closed(number) for number in APPROVED[repo]], authority) == sorted(expected)
    assert "cannot be proven" not in capsys.readouterr().err  # a withdrawal, not damaged records


def test_the_order_of_the_rows_does_not_matter(monkeypatch):
    before = settlement.provenDigests()
    monkeypatch.setattr(settlement, "RULINGS", settlement.RULINGS[::-1])
    assert settlement.provenDigests() == before


def test_a_new_packet_in_the_plan_and_the_code_still_needs_an_answer(authority, records, monkeypatch, capsys):
    edit(records / "PLAN", widen)
    digest = json.loads((records / "PLAN").read_text(encoding="utf-8"))["packets"][0]["payloadSha256"]
    monkeypatch.setattr(settlement, "RULINGS", tuple(
        ruling._replace(packet=digest, issues=(*ruling.issues, 2999)) if ruling.card == "gstack-closed" else
        ruling._replace(packet=digest) if ruling.planned == GSTACK else ruling for ruling in settlement.RULINGS))
    assertNothingSettled(authority, capsys)


# -- the scheduled run -------------------------------------------------------------------------------

def findings(authority):
    return [siblings.healthy(authority), siblings.realFinding(authority, AGENTDB),
            *siblings.familyFindings(authority, GSTACK), *siblings.familyFindings(authority, RUFLO)]


def outcomes(report):
    return {row["repository"]: row["outcome"] for row in report["repositories"]}


def test_nothing_is_written_while_the_approved_open_issues_are_still_open(apply, authority):
    """The state of 2026-12-27. Merging the reader change alone must not create an umbrella."""
    gh = FakeGh(ISSUES.values())
    before = copy.deepcopy(gh.issues)
    report, code = apply(gh, findings(authority), historical_loader=pastRecord)
    assert code == 0, report["unknownEvidence"]
    assert outcomes(report) == {GSTACK: "held", RUFLO: "held", AGENTDB: "held", "garrytan/gbrain": "created"}
    assert {hold["issue"] for hold in report["knownLegacyHolds"]} == {1833, 2203, 2226}
    assert {number: gh.issues[number] for number in before} == before


def test_the_umbrellas_are_created_once_when_every_approved_issue_is_closed(apply, authority, capsys):
    gh = FakeGh([closed(number) for number in ISSUES])
    before = copy.deepcopy(gh.issues)
    report, code = apply(gh, findings(authority), historical_loader=pastRecord)
    assert code == 0, report["unknownEvidence"]
    assert report["knownLegacyHolds"] == [] and set(outcomes(report).values()) == {"created"}
    assert "::notice::garrytan/gstack: closed legacy issues settled by founder ruling, not holding: " \
           "#2168, #2169, #2203, #2226" in capsys.readouterr().err
    umbrellas = {row["repository"]: row["umbrella"] for row in report["repositories"]}
    for repo, suites in {**siblings.SIBLINGS, AGENTDB: {AGENTDB}}.items():
        assert set(siblings.stored(gh, umbrellas[repo], authority)) == suites
    assert {number: gh.issues[number] for number in before} == before  # settled by reference, never edited
    gh.writes.clear()
    report, code = apply(gh, findings(authority), historical_loader=pastRecord)
    assert code == 0 and set(outcomes(report).values()) == {"noop"} and gh.writes == []


@pytest.mark.parametrize("spoil,stillHeld", [
    ({2203: {"state": "open"}}, {GSTACK}),
    ({1035: {"state": "open"}}, {RUFLO}),
    ({1833: {"state": "open"}}, {RUFLO, AGENTDB}),
    ({1796: {"body": ISSUES[1796]["body"] + "\n"}}, {RUFLO, AGENTDB}),
    ({2169: {"body": ISSUES[2169]["body"].replace("\n", "\r\n", 1)}}, {GSTACK}),
], ids=["gstack-open", "ruflo-reopened", "1833-open", "agentdb-changed", "gstack-line-ending"])
def test_one_open_or_changed_issue_keeps_only_its_own_repositories_held(apply, authority, spoil, stillHeld):
    gh = FakeGh([closed(number, **spoil.get(number, {})) for number in ISSUES])
    report, code = apply(gh, findings(authority), historical_loader=pastRecord)
    assert code == 0, report["unknownEvidence"]
    assert {repo for repo, outcome in outcomes(report).items() if outcome == "held"} == stillHeld
    assert {hold["issue"] for hold in report["knownLegacyHolds"]} == set(spoil)


def test_an_issue_reopened_after_the_plan_stops_the_write(apply, authority):
    class Reopened(FakeGh):
        """#2203 is reopened between the first read of the run and the read before the write."""

        def list_issues(self, state, since=None, labels=None):
            if state == "open" and any(call[0] == "open" for call in self.list_calls):
                self.issues[2203]["state"] = "open"
            return super().list_issues(state, since=since, labels=labels)
    gh = Reopened([closed(number) for number in APPROVED[GSTACK]])
    report, code = apply(gh, siblings.familyFindings(authority, GSTACK))
    assert code == 0 and outcomes(report) == {GSTACK: "held"} and gh.writes == []


def test_a_broken_record_holds_the_two_families_but_does_not_stop_the_run(apply, authority, records):
    (records / "PLAN").write_text("{", encoding="utf-8")
    gh = FakeGh([closed(number) for number in ISSUES])
    report, code = apply(gh, findings(authority), historical_loader=pastRecord)
    assert code == 0, report["unknownEvidence"]
    assert outcomes(report) == {GSTACK: "held", RUFLO: "held", AGENTDB: "held", "garrytan/gbrain": "created"}


# -- the other readers ---------------------------------------------------------------------------------

def test_the_approval_gate_follows_the_same_settlement(apply, authority, monkeypatch):
    gh = FakeGh([closed(number) for number in APPROVED[GSTACK]])
    report, _code = apply(gh, siblings.familyFindings(authority, GSTACK))
    number = report["repositories"][0]["umbrella"]
    gh.edit_labels(number, add=["upstream:approved"])
    monkeypatch.setattr("scripts.upstream_watcher.live.LiveGh", lambda repo=None: gh)
    assert approval.verify_repository_target(gh.issues[number], require_selection=False)
    gh.issues[2169]["body"] += " "
    with pytest.raises(approval.PayloadError, match="unresolved migration hold"):
        approval.verify_repository_target(gh.issues[number], require_selection=False)


def test_the_plan_tool_still_sees_the_settled_issues(authority):
    """Step 5 of the plan verifies the packets with this change in place."""
    for repo, numbers in APPROVED.items():
        issues = [closed(number) for number in numbers]
        assert held(repo, issues, authority) == [] and held(repo, issues, authority, True) == sorted(numbers)


def test_a_settled_issue_is_still_validated(authority):
    """Settling skips the hold, not the checks. A title that names another release is unknown evidence."""
    with pytest.raises(approval.PayloadError, match="issue #2168: legacy source/title disagreement"):
        held(GSTACK, [closed(2168, title="[upstream:bootstrap] garrytan/garrytan → baseline at v0.0.1")], authority)
    assert batch.parse_payload(ISSUES[2168]["body"])["skillId"] == "garrytan/garrytan"
