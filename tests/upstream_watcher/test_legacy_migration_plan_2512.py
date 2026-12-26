"""The legacy migration plan is complete, bound to the exact issues, and cannot act (#2512).

The issues are byte-exact copies of the public ones. GitHub is in memory and nothing here
reaches the network.
"""
import copy
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import socket
import subprocess

import pytest

from scripts.upstream_watcher import approval, envelope as wire, legacy_migration_plan as lmp, repository_batch as rb
from scripts.upstream_watcher.approval import PayloadError, canonical_hash
from scripts.upstream_watcher.live import GhError
from upstream_fakes import FakeGh, RestGhRunner

LEGACY = json.loads((Path(__file__).parent / "fixtures/legacy_issues_2512.json").read_text(encoding="utf-8"))["issues"]
NOW = dt.datetime(2026, 12, 26, 12, 0, tzinfo=dt.timezone.utc)
BOT, PERSON = {"login": "github-actions[bot]", "type": "Bot"}, {"login": "a-curator", "type": "User"}


@pytest.fixture(autouse=True)
def noNetwork(monkeypatch):
    def deny(*args, **kwargs):
        raise AssertionError("offline plan test attempted network")
    monkeypatch.setattr(socket.socket, "connect", deny)
    monkeypatch.setattr(socket.socket, "connect_ex", deny)


@pytest.fixture(scope="module")
def realAuthority():
    return approval.named_authority()


@pytest.fixture
def authority(realAuthority, monkeypatch):
    monkeypatch.setattr(lmp, "named_authority", lambda: realAuthority)
    return realAuthority


def restIssue(row, **change):
    labels = [{"name": name} for name in row["labels"]]
    return {**copy.deepcopy(row), "labels": labels, "state_reason": None,
            "html_url": f"https://github.com/gaia-research/gaia-skill-tree/issues/{row['number']}", **change}


def commentsFor(issues):
    """As many comments as each issue reports. The last one on an open issue is by a person."""
    return {row["number"]: [
        {"id": row["number"] * 100 + n, "body": f"note {n}", "created_at": "2026-11-01T00:00:00Z",
         "updated_at": "2026-11-01T00:00:00Z",
         "user": PERSON if row["state"] == "open" and n == row["comments"] - 1 else BOT}
        for n in range(row["comments"])] for row in issues}


class Reads:
    """The two reads of ``ReadOnlyGh`` over a list of issues. It has no other method."""

    def __init__(self, issues=None):
        self.issues = [restIssue(row) for row in LEGACY] if issues is None else issues
        self.comments = commentsFor(self.issues)

    def labelled(self, label):
        return [copy.deepcopy(i) for i in self.issues if label in {v["name"] for v in i["labels"]}]

    def list_comments(self, number):
        return copy.deepcopy(self.comments.get(number, []))

    def issue(self, number):
        return next(row for row in self.issues if row["number"] == number)


def pastRecord(identifier):
    """AgentDB's release source when #1833 was opened, as the pinned commit records it."""
    if identifier != "ruvnet/agentdb":
        return {}
    return {identifier: {"id": identifier, "links": {"github": "https://github.com/ruvnet/ruflo"}}}


def plan(repo, gh, authority, **kwargs):
    return lmp.buildPacket(repo, lmp.readLegacy(gh), gh, authority, observedAt="2026-12-26T12:00:00Z",
                           historicalLoader=pastRecord, **kwargs)


def cli(argv, gh, capsys):
    code = lmp.main([str(value) for value in argv], gh=gh, now=NOW, historicalLoader=pastRecord)
    return code, capsys.readouterr()


# -- complete and bound -------------------------------------------------------

@pytest.mark.parametrize("repo,openIssues,closedIssues", [
    ("garrytan/gstack", [2203, 2226], [2168, 2169]), ("ruvnet/ruflo", [1833], [])])
def test_the_plan_names_every_held_issue_and_binds_its_exact_body(authority, repo, openIssues, closedIssues):
    gh = Reads()
    packet = plan(repo, gh, authority)
    assert (packet["openIssues"], packet["closedIssues"]) == (openIssues, closedIssues)
    assert packet["payloadSha256"] == canonical_hash(packet)
    for entry in packet["issues"]:
        ref, issue = entry["reference"], gh.issue(entry["reference"]["issue"])
        assert ref["bodySha256"] == hashlib.sha256(issue["body"].encode("utf-8")).hexdigest()
        assert ref["originalPayload"] == approval.extract_payload(issue["body"])[0]
        assert ref["originalTitle"] == issue["title"]
        assert entry["labels"] == sorted(label["name"] for label in issue["labels"])
        assert wire.verify_migration_reference(ref, issue)
        assert [c["bodySha256"] for c in entry["comments"]] == [
            hashlib.sha256(c["body"].encode("utf-8")).hexdigest() for c in gh.comments[issue["number"]]]


def test_the_plan_covers_exactly_what_the_writer_holds(authority):
    """Any other selection could leave the repository held after the migration, or touch too much."""
    gh = Reads()
    fake = FakeGh([restIssue(row) for row in LEGACY])
    live = rb.read_repository_live(fake)
    for repo in ("garrytan/gstack", "ruvnet/ruflo"):
        _found, holds, _native = rb.inspect_history(repo, live, fake, authority, rb.policy_record(), pastRecord)
        assert holds and [entry["reference"] for entry in plan(repo, gh, authority)["issues"]] == holds


def test_a_closed_release_umbrella_is_planned_as_closed(authority):
    """Most Ruflo holds are closed umbrellas. Leaving them out would leave the repository held."""
    gh = Reads()
    gh.issues.append({**copy.deepcopy(gh.issue(1833)), "number": 1034, "state": "closed", "comments": 0})
    packet = plan("ruvnet/ruflo", gh, authority)
    assert (packet["openIssues"], packet["closedIssues"]) == ([1833], [1034])
    assert packet["issues"][0]["proposal"] == {
        "disposition": "settle-by-reference", "contentEdits": "none", "stateChange": "none"}
    assert "Close #1833." in packet["steps"][6]["action"] and "#1034" not in packet["steps"][6]["action"]
    assert packet["rulingsNeeded"][1]["issues"] == [1034]


def test_the_plan_is_a_proposal_and_asks_for_each_ruling_separately(authority):
    packet = plan("garrytan/gstack", Reads(), authority)
    assert packet["status"] == "proposal-not-approval" and packet["writeReadiness"] is False
    assert all(entry["reference"]["writeReadiness"] is False for entry in packet["issues"])
    assert [(r["scope"], r["issues"]) for r in packet["rulingsNeeded"]] == [
        ("open", [2203, 2226]), ("closed", [2168, 2169])]
    assert [r["scope"] for r in plan("ruvnet/ruflo", Reads(), authority)["rulingsNeeded"]] == ["open"]


def test_the_steps_keep_the_ratified_order(authority):
    steps = plan("garrytan/gstack", Reads(), authority)["steps"]
    assert [s["order"] for s in steps] == list(range(1, len(steps) + 1))
    text = [s["action"] for s in steps]

    def at(words):
        found = [n for n, action in enumerate(text) if words in action]
        assert len(found) == 1, (words, found)
        return found[0]
    order = [at("Deploy readers"), at("Review this packet"), at("Approve this repository"), at("Write a reader change"),
             at("--verify right before merging"), at("comments people left"), at("Close #2203, #2226."),
             at("next scheduled run"), at("Check the result")]
    assert order == sorted(order) == list(range(len(steps)))
    assert steps[2]["needs"] == "the founder"


def test_an_agentdb_issue_also_names_the_repository_it_moved_to(authority):
    packet = plan("ruvnet/ruflo", Reads(), authority)
    assert packet["alsoHeldRepositories"] == ["ruvnet/agentdb"]
    assert packet["issues"][0]["registry"]["position"] == "source-moved"
    assert plan("garrytan/gstack", Reads(), authority)["alsoHeldRepositories"] == []


# -- nothing is dropped silently ----------------------------------------------

def test_comments_by_people_on_open_issues_are_called_out(authority):
    """A person's comment can hold work that closing the issue would hide."""
    packet = plan("garrytan/gstack", Reads(), authority)
    assert packet["openIssuesWithPeoplesComments"] == [2226]
    assert "comments people left on #2226 " in packet["steps"][5]["action"]
    quiet = Reads()
    for row in quiet.comments[2226]:
        row["user"] = BOT
    assert plan("garrytan/gstack", quiet, authority)["steps"][5]["action"].startswith("Nothing to move")


def test_open_facts_and_open_intake_issues_must_be_carried(authority):
    gh = Reads()
    issue = gh.issue(2226)
    payload = approval.extract_payload(issue["body"])[0]
    changed = {**payload, "componentAdds": ["new-part"]}
    if "payloadSha256" in changed:
        changed["payloadSha256"] = canonical_hash(changed)
    start, end = issue["body"].index("{"), issue["body"].index("\n-->")
    issue["body"] = issue["body"][:start] + json.dumps(changed) + issue["body"][end:]
    child = {"number": 9001, "title": "[intake] part", "state": "open", "body": "Umbrella: #2203\n", "comments": 0,
             "labels": [{"name": "upstream:child"}], "user": BOT}
    other = {**child, "number": 9002, "body": "Umbrella: #22030\n"}
    done = {**child, "number": 9003, "state": "closed"}
    gh.issues += [child, other, done]
    packet = plan("garrytan/gstack", gh, authority)
    assert packet["issuesWithOpenFacts"] == [2226]
    assert {e["reference"]["issue"]: e["openFacts"] for e in packet["issues"]}[2226] == {"componentAdds": ["new-part"]}
    assert packet["openChildren"] == [9001]
    assert [c["issue"] for e in packet["issues"] for c in e["children"]] == [9001, 9003]
    move = packet["steps"][5]["action"]
    assert "#9001" in move and "open facts of #2226" in move and "#9003" not in move


def test_the_markdown_shows_every_issue_digest_ruling_and_step(authority):
    packet = plan("garrytan/gstack", Reads(), authority)
    text = lmp.renderPacket(packet)
    assert "**Proposal, not an approval.**" in text and packet["payloadSha256"] in text
    for entry in packet["issues"]:
        assert f"| #{entry['reference']['issue']} | {entry['state']} |" in text
        assert entry["reference"]["bodySha256"] in text
    assert all(ruling["question"] in text for ruling in packet["rulingsNeeded"])
    assert all(step["action"] in text for step in packet["steps"])


# -- refusals -----------------------------------------------------------------

def refuse(gh, authority, repo="garrytan/gstack", match=None):
    with pytest.raises((PayloadError, GhError), match=match):
        plan(repo, gh, authority)


@pytest.mark.parametrize("repo,why", [
    ("example/unknown", "not the release source"), ("hikari9/auto-office", "no legacy issue"),
    ("https://github.com/garrytan/gstack", None), ("garrytan", None)])
def test_an_unknown_or_unheld_repository_is_refused(authority, repo, why):
    refuse(Reads(), authority, repo, why)


@pytest.mark.parametrize("change", [
    lambda issue: issue.update(body=None),
    lambda issue: issue.update(body="no payload here"),
    lambda issue: issue.update(body=issue["body"].replace('"newVersion": "v1.91.242.0"', '"newVersion": "v1.91.243.0"')),
    lambda issue: issue.update(body=issue["body"].replace('"skillId": "garrytan/gstack"', '"skillId": "garrytan/other"')),
    lambda issue: issue.update(title="[upstream:bootstrap] garrytan/gstack"),
    lambda issue: issue.update(comments=None),
    lambda issue: issue.update(comments=issue["comments"] + 1),
])
def test_an_unreadable_issue_refuses_the_whole_repository(authority, change):
    gh = Reads()
    before = copy.deepcopy(gh.issue(2226))
    change(gh.issue(2226))
    assert gh.issue(2226) != before
    refuse(gh, authority)


def test_a_missing_or_partial_history_is_refused(authority):
    refuse(Reads([]), authority, match="came back empty")
    refuse(Reads([restIssue(row) for row in LEGACY if row["number"] == 1833]), authority, match="came back empty")


def test_a_repository_that_already_has_an_envelope_is_refused(authority, monkeypatch):
    real = rb.inspect_history
    monkeypatch.setattr(rb, "inspect_history", lambda *args: (*real(*args)[:2], {70: {}}))
    refuse(Reads(), authority, match="already has repository umbrellas .#70.")


# -- the command --------------------------------------------------------------

def test_the_command_writes_one_plan_and_verifies_it(authority, capsys, tmp_path):
    saved, shown = tmp_path / "plan.json", tmp_path / "plan.md"
    code, out = cli(["--repository", "ruvnet/ruflo", "--repository", "garrytan/gstack",
                     "--output", saved, "--markdown", shown], Reads(), capsys)
    assert code == 0, out.err
    record = json.loads(saved.read_text(encoding="utf-8"))
    assert record["status"] == "proposal-not-approval"
    assert [p["repository"] for p in record["packets"]] == ["garrytan/gstack", "ruvnet/ruflo"]
    assert all(p["payloadSha256"] in shown.read_text(encoding="utf-8") for p in record["packets"])
    before = sorted(tmp_path.iterdir())
    code, out = cli(["--verify", saved], Reads(), capsys)
    assert code == 0 and "unchanged" in out.out
    assert sorted(tmp_path.iterdir()) == before


def edited(gh):
    issue = gh.issue(2203)
    issue["body"] = issue["body"] + "\n"


def closed(gh):
    gh.issue(2203)["state"] = "closed"


def relabelled(gh):
    gh.issue(2203)["labels"].append({"name": "upstream:rejected"})


def commented(gh):
    gh.comments[2226][0]["body"] += " edited"


def removed(gh):
    gh.issues.remove(gh.issue(2168))


def intake(gh):
    gh.issues.append({"number": 9001, "title": "t", "state": "open", "body": "Umbrella: #2203", "comments": 0,
                      "labels": [{"name": "upstream:child"}], "user": BOT})


@pytest.mark.parametrize("change,said", [
    (edited, "#2203 reference changed"), (closed, "#2203 state changed"), (relabelled, "#2203 labels changed"),
    (commented, "#2226 comments changed"), (removed, "#2168 is no longer held"), (intake, "#2203 children changed")])
def test_verify_reports_any_change_since_the_plan(authority, capsys, tmp_path, change, said):
    saved = tmp_path / "plan.json"
    assert cli(["--repository", "garrytan/gstack", "--output", saved], Reads(), capsys)[0] == 0
    gh = Reads()
    change(gh)
    code, out = cli(["--verify", saved], gh, capsys)
    assert code == 3 and said in out.err and "make a new plan" in out.out


@pytest.mark.parametrize("damage", [
    lambda record: record["packets"][0]["openIssues"].append(1),
    lambda record: record["packets"][0]["issues"][0]["reference"].update(bodySha256="0" * 64),
    lambda record: record["packets"][0].update(writeReadiness=True),
    lambda record: record["packets"][0].update(status="approved"),
    lambda record: record.update(packets=[]),
    lambda record: record.pop("packets"),
])
def test_verify_refuses_a_damaged_or_empty_plan(authority, capsys, tmp_path, damage):
    saved = tmp_path / "plan.json"
    assert cli(["--repository", "garrytan/gstack", "--output", saved], Reads(), capsys)[0] == 0
    record = json.loads(saved.read_text(encoding="utf-8"))
    damage(record)
    for packet in record.get("packets", []):  # a resealed edit is still not an intact proposal, or no longer matches
        packet["payloadSha256"] = canonical_hash(packet) if packet["status"] != "proposal-not-approval" \
            or packet["writeReadiness"] else packet["payloadSha256"]
    saved.write_text(json.dumps(record), encoding="utf-8")
    assert cli(["--verify", saved], Reads(), capsys)[0] == 3


def test_one_bad_repository_leaves_no_plan_at_all(authority, capsys, tmp_path):
    saved = tmp_path / "plan.json"
    code, out = cli(["--repository", "garrytan/gstack", "--repository", "example/unknown", "--output", saved],
                    Reads(), capsys)
    assert code == 3 and "refused" in out.err and not out.out and not saved.exists()


# -- it cannot act ------------------------------------------------------------

def test_the_command_offers_no_way_to_carry_out_a_plan(authority, capsys):
    for option in ("--apply", "--execute", "--migrate", "--approve", "--close", "--force", "--yes"):
        assert cli(["--repository", "garrytan/gstack", option], Reads(), capsys)[0] == 1
    assert cli(["--help"], Reads(), capsys)[0] == 0
    cli(["--help"], Reads(), capsys)
    source = Path(lmp.__file__).read_text(encoding="utf-8")
    options = set(re.findall(r'add_argument\("(--[a-z-]+)"', source))
    assert options == {"--repository", "--verify", "--output", "--markdown"}


def liveRunner():
    issues = [restIssue(row) for row in LEGACY]
    runner = RestGhRunner(issues)
    runner.comments = commentsFor(issues)
    return runner


def test_the_real_client_only_sends_get_requests_for_issues(authority, capsys):
    runner = liveRunner()
    code, out = cli(["--repository", "garrytan/gstack", "--repository", "ruvnet/ruflo"],
                    lmp.ReadOnlyGh(repo=runner.repo, runner=runner), capsys)
    assert code == 0, out.err
    assert runner.calls and not runner.writes
    for call in runner.calls:
        assert call[:4] == ["gh", "api", "--method", "GET"], call
        assert any(word.startswith(f"repos/{runner.repo}/issues") for word in call)


@pytest.mark.parametrize("act", [
    lambda live: live.create_issue("t", ["upstream:release"], "b"),
    lambda live: live.edit_issue(2203, "t", "b"),
    lambda live: live.edit_labels(2203, ["upstream:rejected"]),
    lambda live: live.comment(2203, "b"),
    lambda live: live.delete_comment(1),
    lambda live: live.edit_comment(1, "b"),
    lambda live: live._run(["gh", "issue", "close", "2203"]),
    lambda live: live._run(["gh", "api", "--method", "PATCH", "repos/gaia-research/gaia-skill-tree/issues/2203"]),
    lambda live: live._run(["gh", "api", "-f", "state=closed", "repos/gaia-research/gaia-skill-tree/issues/2203/comments"]),
    lambda live: live._run(["gh", "api", "repos/gaia-research/gaia-skill-tree/issues/2203/comments", "-f", "page=1"]),
    lambda live: live._run(["gh", "api", "-XPOST", "repos/gaia-research/gaia-skill-tree/issues/2203/comments"]),
    lambda live: live._run(["gh", "api", "--method", "GET", "repos/other/repo/issues?state=all"]),
    lambda live: live._run(["gh", "workflow", "run", "upstream-watcher.yml"]),
    lambda live: live._run(["gh", "api", "--method", "GET", "--include"]),
])
def test_the_client_refuses_every_other_request(act):
    sent = []

    def runner(args, **kwargs):
        sent.append(args)
        return subprocess.CompletedProcess(args, 0, stdout="[]", stderr="")
    gh = lmp.ReadOnlyGh(repo="gaia-research/gaia-skill-tree", runner=runner)
    with pytest.raises(GhError):
        act(gh._gh)
    assert sent == []
