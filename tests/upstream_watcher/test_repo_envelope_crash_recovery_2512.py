"""A crash while the envelope writer creates a large umbrella (#2512).

A create that needs record comments has three stages: a placeholder issue, the record
comments, then the real body. These tests stop the writer after every stage and run it again.
The rerun must finish the same umbrella: never a second one, and never a run that stays stuck.
Closing the half-created issue is the other way out. It must work too, and lose nothing.
"""
import copy

import pytest

from scripts.upstream_watcher import approval, batch, envelope as wire, records
from scripts.upstream_watcher.live import GhError
from upstream_fakes import FakeGh
from test_repository_envelope import authority, finding, issue, legacy_issue, no_network, payloads, run  # noqa: F401
from test_repository_envelope_records import large_findings

BOT = {"login": "github-actions[bot]", "type": "Bot"}


class CrashingGh(FakeGh):
    """Fails exactly one mutation, counted from 1. ``after`` persists it first, like a lost response."""

    def __init__(self, at, after=False):
        super().__init__()
        self.at, self.after, self.mutations = at, after, 0

    def mutate(self, call, *args):
        self.mutations += 1
        if self.mutations != self.at:
            return call(*args)
        if self.after:
            call(*args)
        raise GhError(f"writer stopped at mutation {self.at}")

    def create_issue(self, *args):
        return self.mutate(super().create_issue, *args)

    def comment(self, *args):
        return self.mutate(super().comment, *args)

    def edit_issue(self, *args):
        # The writer retries a body write in place, so a stopped writer keeps failing it.
        if self.mutations + 1 == self.at and not self.after:
            raise GhError(f"writer stopped at mutation {self.at}")
        return self.mutate(super().edit_issue, *args)

    def restart(self):
        self.at = 0
        self.writes.clear()


def placeholder(number=10, **change):
    return {"number": number, "state": "open", "title": "[upstream] owner/repo → v1", "user": dict(BOT),
            "body": batch.PLACEHOLDER_BODY, "labels": ["upstream:release", "needs-triage"], **change}


def expanded(gh, number):
    row = gh.issues[number]
    return wire.read(row["body"], authority(), title_text=row["title"], comments=gh.list_comments(number))


def cleanRun(findings=None):
    gh = FakeGh()
    report, code = run(gh, findings or large_findings(), apply=True)
    assert code == 0
    number = report["repositories"][0]["umbrella"]
    return expanded(gh, number), len([w for w in gh.writes if w[0] == "comment"])


@pytest.mark.parametrize("after", [False, True], ids=["request-lost", "response-lost"])
@pytest.mark.parametrize("stage", range(1, 8))
def test_a_stopped_create_is_finished_in_place_and_then_idempotent(stage, after):
    wanted, chunks = cleanRun()
    assert chunks == 5  # stage 1 creates, stages 2 to 6 attach records, stage 7 writes the body
    gh = CrashingGh(stage, after)
    report, code = run(gh, large_findings(), apply=True)
    if (stage, after) == (7, True):
        assert code == 0  # the writer repeats the body write, which is safe to repeat
    else:
        assert code == 3 and report["unknownEvidence"][0]["source"] == "repository-write"
    before = set(gh.issues)
    assert len(before) == (0 if (stage, after) == (1, False) else 1)

    gh.restart()
    report, code = run(gh, large_findings(), apply=True)
    assert code == 0, report["unknownEvidence"]
    assert len(gh.issues) == 1 and before <= set(gh.issues)
    number = report["repositories"][0]["umbrella"]
    assert expanded(gh, number) == wanted
    # Record comments that already landed are kept, not posted twice.
    assert len(records.trusted_comments(gh.list_comments(number))) == chunks

    gh.writes.clear()
    report, code = run(gh, large_findings(), apply=True)
    assert code == 0 and report["repositories"][0]["outcome"] == "noop" and gh.writes == []


def test_a_lost_create_response_for_a_small_umbrella_does_not_open_a_second_one():
    gh = CrashingGh(1, after=True)
    _report, code = run(gh, apply=True)
    assert code == 3 and len(gh.issues) == 1
    gh.restart()
    report, code = run(gh, apply=True)
    assert code == 0 and report["repositories"][0]["outcome"] == "noop" and gh.writes == []


def test_unfinished_create_picks_up_the_newer_release_and_drops_only_its_own_partial_records():
    gh = CrashingGh(4)
    run(gh, large_findings(), apply=True)
    gh.restart()
    newer = [finding(name, "v2", ["only"]) for name in ("owner/a", "owner/b")]
    report, code = run(gh, newer, apply=True)
    assert code == 0 and len(gh.issues) == 1
    row = report["repositories"][0]
    assert row["completesCreate"] is True and row["action"] == "update"
    stored = expanded(gh, row["umbrella"])
    assert [f["newVersion"] for f in stored["findings"]] == ["v2", "v2"]
    assert gh.list_comments(row["umbrella"]) == []


def test_unfinished_create_still_carries_unresolved_rows_of_the_closed_batch():
    old = payloads()
    gh = FakeGh([issue(wire.build("owner/repo", old, authority()), number=4, state="closed"), placeholder()])
    report, code = run(gh, [finding("owner/a", "v2", ["fresh"])], apply=True)
    assert code == 0, report["unknownEvidence"]
    stored = expanded(gh, 10)
    rows = {f["skillId"]: {r["slug"] for r in f["candidates"]} for f in stored["findings"]}
    assert rows == {"owner/a": {"same", "fresh"}, "owner/b": {"same"}}
    assert gh.issues[4]["body"] == issue(wire.build("owner/repo", old, authority()))["body"]


def test_unfinished_create_never_keeps_a_label_only_approval():
    gh = FakeGh([placeholder(labels=["upstream:release", "upstream:approved"])])
    _report, code = run(gh, apply=True)
    assert code == 0
    labels = batch.label_names(gh.issues[10])
    assert "upstream:approved" not in labels and "upstream:needs-info" in labels
    assert [write[0] for write in gh.writes] == ["labels", "edit"]


@pytest.mark.parametrize("change", [
    {"user": {"login": "someone", "type": "User"}},
    {"user": {"login": "github-actions[bot]", "type": "User"}},
    {"user": None},
    {"body": batch.PLACEHOLDER_BODY + "\n"},
    {"body": batch.PLACEHOLDER_BODY.replace("batch", "Batch")},
    {"body": ""},
    {"body": None},
], ids=["human", "spoofed-login", "no-author", "extra-newline", "edited", "empty", "null"])
@pytest.mark.parametrize("state", ["open", "closed"])
def test_anything_but_our_own_placeholder_still_stops_the_run_and_names_the_issue(change, state):
    gh = FakeGh([placeholder(state=state, **change)])
    saved = copy.deepcopy(gh.issues)
    report, code = run(gh, apply=True)
    assert code == 3 and report["unknownEvidence"][0]["source"] == "repository-plan"
    assert report["unknownEvidence"][0]["detail"].startswith("issue #10: ")
    assert gh.writes == [] and gh.issues == saved


# -- closing the half-created issue -------------------------------------------

def openUmbrellas(gh):
    return [number for number, row in gh.issues.items()
            if row["state"] == "open" and "upstream:release" in batch.label_names(row)]


def assertSettled(gh, wanted, findings=None):
    """One complete open umbrella, and a further run that writes nothing."""
    [number] = openUmbrellas(gh)
    assert expanded(gh, number) == wanted
    gh.writes.clear()
    report, code = run(gh, findings or large_findings(), apply=True)
    assert code == 0 and report["repositories"][0]["outcome"] == "noop" and gh.writes == []


@pytest.mark.parametrize("stage", range(2, 8))
def test_after_a_person_closes_the_half_created_issue_the_next_run_opens_one_new_umbrella(stage):
    wanted, _chunks = cleanRun()
    gh = CrashingGh(stage)
    assert run(gh, large_findings(), apply=True)[1] == 3
    [stuck] = gh.issues
    gh.issues[stuck]["state"] = "closed"
    kept, notes = copy.deepcopy(gh.issues[stuck]), copy.deepcopy(gh.list_comments(stuck))
    gh.restart()
    report, code = run(gh, large_findings(), apply=True)
    assert code == 0, report["unknownEvidence"]
    assert report["repositories"][0]["outcome"] == "created" and len(gh.issues) == 2
    assert gh.issues[stuck] == kept and gh.list_comments(stuck) == notes
    assertSettled(gh, wanted)


@pytest.mark.parametrize("completing", [False, True], ids=["first-create", "completion"])
def test_closing_the_issue_while_its_records_are_written_replans_a_new_umbrella_in_the_same_run(completing):
    class ClosesMidway(CrashingGh):
        chunks = None

        def comment(self, number, body):
            super().comment(number, body)
            if self.chunks is not None:
                self.chunks += 1
                if self.chunks == 2:
                    self.issues[number]["state"] = "closed"

    wanted, _chunks = cleanRun()
    gh = ClosesMidway(3 if completing else 0)
    if completing:
        assert run(gh, large_findings(), apply=True)[1] == 3
        gh.restart()
    gh.chunks = 0
    report, code = run(gh, large_findings(), apply=True)
    assert code == 0, report["unknownEvidence"]
    assert report["repositories"][0]["outcome"] == "created"
    assert sorted(row["state"] for row in gh.issues.values()) == ["closed", "open"]
    assertSettled(gh, wanted)


@pytest.mark.parametrize("read", [1, 2, 3])
def test_closing_the_issue_right_before_it_is_completed_replans_a_new_umbrella(read):
    """Read 1 re-checks the plan, read 2 opens the write, and read 3 guards the first change."""
    class ClosesOnRead(FakeGh):
        reads = 0

        def get_issue(self, number):
            self.reads += 1
            if self.reads == read:
                self.issues[number].update(state="closed", updated_at=self.stamp())
            return super().get_issue(number)

    wanted, _chunks = cleanRun()
    gh = ClosesOnRead([placeholder()])
    report, code = run(gh, large_findings(), apply=True)
    assert code == 0, report["unknownEvidence"]
    assert gh.issues[10]["state"] == "closed" and gh.issues[10]["body"] == batch.PLACEHOLDER_BODY
    assert gh.list_comments(10) == [] and openUmbrellas(gh) != [10]
    assertSettled(gh, wanted)


@pytest.mark.parametrize("complete", [9, 11], ids=["leftover-above", "leftover-below"])
def test_closing_a_leftover_placeholder_beside_the_complete_umbrella_is_safe(complete):
    payload = wire.build("owner/repo", payloads(), authority())
    gh = FakeGh([issue(payload, number=complete), placeholder()])
    gh.issues[10]["state"] = "closed"
    report, code = run(gh, apply=True)
    assert code == 0, report["unknownEvidence"]
    assert report["repositories"][0]["outcome"] == "noop" and gh.writes == []
    assert report["repositories"][0]["umbrella"] == complete and report["duplicateOpenUmbrellas"] == []


def test_a_closed_placeholder_never_hides_unresolved_rows_of_the_older_closed_umbrella():
    """It is the newest closed umbrella by number, so a careless reader would carry its (missing) rows instead."""
    old = issue(wire.build("owner/repo", payloads(), authority()), number=4, state="closed")
    gh = FakeGh([old, placeholder(state="closed")])
    report, code = run(gh, [finding("owner/a", "v2", ["fresh"])], apply=True)
    assert code == 0, report["unknownEvidence"]
    [number] = openUmbrellas(gh)
    rows = {f["skillId"]: {r["slug"] for r in f["candidates"]} for f in expanded(gh, number)["findings"]}
    assert rows == {"owner/a": {"same", "fresh"}, "owner/b": {"same"}}


# -- a finished umbrella is never taken for an unfinished one -----------------

def recordComment(name="owner/a", **change):
    row = {"id": wire.scope_key(name, "owner/repo:old"), "namedSkillId": name, "candidateId": "owner/repo:old",
           "slug": "old", "suggestedId": "owner/old", "status": "escalated", "child": 4321, **change}
    return records.render_chunk(records.rows_digest([row]), 1, 1, [row])


def intakeIssue(**change):
    return {"number": 4321, "state": "closed", "title": "[intake] owner/old", "body": "> Umbrella: #10\n",
            "labels": ["upstream:child"], "user": dict(BOT), **change}


def replaced(state, proof):
    """Umbrella #10 was complete, and somebody then replaced its body with the exact placeholder."""
    gh = FakeGh([placeholder(state=state)] + ([intakeIssue()] if proof == "intake" else []))
    text = {"intake": None, "approval": approval.approval_marker("a" * 64),
            "reset": f"Approval reset.\n\n{approval.reset_marker('a' * 64)}", "escalated": recordComment()}[proof]
    if text:
        gh.comments[10] = [{"id": 1, "body": text, "user": dict(BOT)}]
    return gh


@pytest.mark.parametrize("proof", ["intake", "approval", "reset", "escalated"])
@pytest.mark.parametrize("state", ["open", "closed"])
def test_a_finished_umbrella_whose_body_was_replaced_stops_the_run_and_loses_nothing(state, proof):
    gh = replaced(state, proof)
    issues, comments = copy.deepcopy(gh.issues), copy.deepcopy(gh.comments)
    report, code = run(gh, large_findings(), apply=True)
    detail = report["unknownEvidence"][0]["detail"]
    assert code == 3 and detail.startswith("issue #10: ") and "after the umbrella was complete" in detail
    assert gh.writes == [] and gh.issues == issues and gh.comments == comments


def damaged(how, **row):
    """An edited record comment. Its header is whole, so the watcher still knows it as a record."""
    text = recordComment(**row)
    return {"edited": text.replace("owner/old", "owner/new"), "cut": text[:text.index("<!-- gaia-upstream-rows")],
            "emptied": text.splitlines()[0], "header": text.replace(" -->\n###", " --> ###", 1)}[how]


HOW = pytest.mark.parametrize("how", ["edited", "cut", "emptied", "header"])


@HOW
def test_a_damaged_record_on_a_closed_half_created_issue_stops_no_repository(how, capsys):
    gh = FakeGh([placeholder(state="closed")])
    gh.comments[10] = [{"id": 1, "body": damaged(how, status="tracked"), "user": dict(BOT)}]
    kept, notes = copy.deepcopy(gh.issues[10]), copy.deepcopy(gh.comments[10])
    report, code = run(gh, [finding("owner/nested", repo="owner/nested"), *large_findings()], apply=True)
    assert code == 0, report["unknownEvidence"]
    assert {row["repository"]: row["outcome"] for row in report["repositories"]} == {
        "owner/nested": "created", "owner/repo": "created"}
    assert gh.issues[10] == kept and gh.comments[10] == notes
    assert "::notice::closed half-created umbrella #10 skipped" in capsys.readouterr().err


@HOW
def test_a_damaged_record_on_an_open_half_created_issue_still_stops_the_run(how):
    gh = FakeGh([placeholder()])
    gh.comments[10] = [{"id": 1, "body": damaged(how, status="tracked"), "user": dict(BOT)}]
    report, code = run(gh, large_findings(), apply=True)
    assert code == 3 and report["unknownEvidence"][0]["detail"].startswith("issue #10: record chunk 1")
    assert gh.writes == []


@pytest.mark.parametrize("how", ["edited", "cut", "header"])
@pytest.mark.parametrize("row", [{}, {"carriedFrom": "#4"}], ids=["escalated-here", "carried"])
def test_a_damaged_record_that_names_an_escalated_row_stops_the_run_on_a_closed_issue_too(how, row):
    """Damaged text cannot prove that the row was only carried here, so both cases stop."""
    gh = FakeGh([placeholder(state="closed")])
    gh.comments[10] = [{"id": 1, "body": damaged(how, **row), "user": dict(BOT)}]
    issues, comments = copy.deepcopy(gh.issues), copy.deepcopy(gh.comments)
    report, code = run(gh, large_findings(), apply=True)
    detail = report["unknownEvidence"][0]["detail"]
    assert code == 3 and detail.startswith("issue #10: ") and "restore the comment from its edit history" in detail
    assert gh.writes == [] and gh.issues == issues and gh.comments == comments


def headerless(how, **row):
    """An edited record comment whose first line no longer reads as a record header."""
    text = recordComment(**row)
    return {"line-above": f"Edited by hand.\n{text}", "space": f" {text}", "gen": text.replace("gen=", "gen=x", 1),
            "marker": text.replace("gaia-upstream-record", "gaia-record", 1),
            "deleted": text.split("\n", 1)[1]}[how]


HEADERLESS = pytest.mark.parametrize("how", ["line-above", "space", "gen", "marker", "deleted"])


@HEADERLESS
@pytest.mark.parametrize("state", ["open", "closed"])
def test_a_record_without_a_readable_header_that_names_an_escalated_row_stops_the_run(state, how):
    gh = FakeGh([placeholder(state=state)])
    gh.comments[10] = [{"id": 1, "body": headerless(how), "user": dict(BOT)}]
    issues, comments = copy.deepcopy(gh.issues), copy.deepcopy(gh.comments)
    report, code = run(gh, large_findings(), apply=True)
    assert code == 3 and report["unknownEvidence"][0]["source"] == "repository-plan"
    detail = report["unknownEvidence"][0]["detail"]
    assert detail.startswith("issue #10: a record comment has no readable header")
    assert ("restore the comment from its edit history" in detail) is (state == "closed")
    assert gh.writes == [] and gh.issues == issues and gh.comments == comments


@HEADERLESS
@pytest.mark.parametrize("state", ["open", "closed"])
def test_a_record_without_a_readable_header_and_without_an_escalated_row_is_handled_like_other_damage(
        state, how, capsys):
    gh = FakeGh([placeholder(state=state)])
    gh.comments[10] = [{"id": 1, "body": headerless(how, status="tracked"), "user": dict(BOT)}]
    kept, notes = copy.deepcopy(gh.issues[10]), copy.deepcopy(gh.comments[10])
    report, code = run(gh, large_findings(), apply=True)
    assert gh.issues[10] == kept and gh.comments[10] == notes
    skipped = "::notice::closed half-created umbrella #10 skipped" in capsys.readouterr().err
    if state == "open":
        assert code == 3 and gh.writes == [] and not skipped
        assert report["unknownEvidence"][0]["detail"].startswith("issue #10: a record comment has no readable header")
    else:
        assert code == 0 and skipped, report["unknownEvidence"]
        assert report["repositories"][0]["outcome"] == "created"


@pytest.mark.parametrize("state", ["open", "closed"])
@pytest.mark.parametrize("author", [{"login": "someone", "type": "User"}, {"login": BOT["login"], "type": "User"},
                                    {"login": "other[bot]", "type": "Bot"}, None],
                         ids=["human", "spoofed-login", "other-bot", "no-author"])
def test_an_outside_account_that_quotes_a_record_cannot_stop_the_run(author, state, capsys):
    """Nor can an ordinary comment of the watcher that only talks about an escalated row."""
    gh = FakeGh([placeholder(state=state)])
    quotes = [headerless(how) for how in ("line-above", "space", "gen", "marker", "deleted")]
    quotes += ["".join(f"> {line}\n" for line in recordComment().splitlines()), "What is gaia-upstream-record?"]
    gh.comments[10] = [{"id": number, "body": text, "user": author} for number, text in enumerate(quotes, start=1)]
    gh.comments[10].append({"id": 90, "body": "An escalated row needs a reviewer.", "user": dict(BOT)})
    notes = copy.deepcopy(gh.comments[10])
    report, code = run(gh, large_findings(), apply=True)
    assert code == 0, report["unknownEvidence"]
    assert "skipped despite damage" not in capsys.readouterr().err
    [number] = openUmbrellas(gh)
    assert (number == 10) is (state == "open") and expanded(gh, number)["repository"] == "owner/repo"
    assert gh.comments[10][:len(notes)] == notes


@HEADERLESS
def test_a_header_that_breaks_right_before_the_create_is_completed_stops_the_run_too(how):
    """The history check reads an intact record, and the read that plans the completion finds it damaged."""
    class BreaksLater(FakeGh):
        reads = 0

        def list_comments(self, number):
            self.reads += 1
            if self.reads == 2:
                self.comments[number][0]["body"] = headerless(how, status="tracked")
            return super().list_comments(number)

    gh = BreaksLater([placeholder()])
    gh.comments[10] = [{"id": 1, "body": recordComment(status="tracked"), "user": dict(BOT)}]
    report, code = run(gh, large_findings(), apply=True)
    assert code == 3 and gh.reads == 2 and gh.writes == []
    assert "a record comment has no readable header" in report["unknownEvidence"][0]["detail"]


@pytest.mark.parametrize("order", [1, -1], ids=["damage-first", "damage-last"])
@pytest.mark.parametrize("proof", ["intake", "approval", "reset", "escalated"])
def test_damage_never_hides_another_proof_that_the_umbrella_was_complete(proof, order):
    """The intake case is an escalated row whose record lost the word: its intake issue still names #10."""
    gh = replaced("closed", proof)
    gh.comments[10] = [*gh.comments.get(10, []),
                       {"id": 2, "body": damaged("emptied"), "user": dict(BOT)}][::-order]
    report, code = run(gh, large_findings(), apply=True)
    assert code == 3 and "after the umbrella was complete" in report["unknownEvidence"][0]["detail"]
    assert gh.writes == []


@pytest.mark.parametrize("state", ["open", "closed"])
def test_neither_an_outside_account_nor_a_carried_row_can_make_an_unfinished_create_look_finished(state):
    outsider = {"login": "someone", "type": "User"}
    gh = FakeGh([placeholder(state=state), intakeIssue(state="open", labels=[], user=outsider),
                 intakeIssue(number=4322, body="> Umbrella: #100\n")])
    gh.comments[10] = [
        {"id": 1, "body": approval.approval_marker("a" * 64), "user": outsider},
        {"id": 2, "body": recordComment(), "user": outsider},
        {"id": 3, "body": recordComment(carriedFrom="#4"), "user": dict(BOT)}]
    report, code = run(gh, large_findings(), apply=True)
    assert code == 0, report["unknownEvidence"]
    [number] = openUmbrellas(gh)
    assert (number == 10) is (state == "open") and expanded(gh, number)["repository"] == "owner/repo"


def test_a_half_created_umbrella_is_not_an_approval_target(monkeypatch):
    """The event saw the complete umbrella, but the live issue is a placeholder. No mode may accept it."""
    whole = {**issue(wire.build("owner/repo", payloads(), authority())), "user": dict(BOT)}
    gh = FakeGh([placeholder(labels=["upstream:release", "upstream:approved"])])
    monkeypatch.setattr("scripts.upstream_watcher.live.LiveGh", lambda repo=None: gh)
    monkeypatch.setattr(approval, "named_authority", authority)
    for selection in (True, False):
        with pytest.raises(approval.PayloadError, match="no complete repository envelope"):
            approval.verify_repository_target(whole, require_selection=selection)


def test_unfinished_create_with_a_complete_duplicate_is_refused():
    gh = FakeGh([placeholder(), issue(wire.build("owner/repo", payloads(), authority()), number=11)])
    report, code = run(gh, apply=True)
    assert code == 3 and "complete open duplicate" in report["unknownEvidence"][0]["detail"]
    assert gh.writes == []


def test_a_leftover_placeholder_above_the_canonical_umbrella_is_reported_and_left_alone():
    gh = FakeGh([issue(wire.build("owner/repo", payloads(), authority()), number=9), placeholder()])
    report, code = run(gh, apply=True)
    assert code == 0 and gh.writes == []
    assert report["repositories"][0]["outcome"] == "noop"
    assert [d["number"] for d in report["repositories"][0]["duplicates"]] == [10]


def test_a_legacy_hold_beats_an_unfinished_create():
    gh = FakeGh([placeholder(), legacy_issue()])
    report, code = run(gh, apply=True)
    assert code == 0 and gh.writes == []
    assert report["repositories"][0]["outcome"] == "held"


@pytest.mark.parametrize("kind", ["older-writer", "damaged"])
def test_unfinished_create_never_deletes_records_it_cannot_prove_are_its_own(kind):
    rows = [{"id": "owner/repo:old", "slug": "old", "suggestedId": "owner/old", "status": "tracked", "child": 7}]
    if kind == "damaged":
        rows[0]["namedSkillId"] = "owner/a"
    text = records.render_chunk(records.rows_digest(rows), 1, 1, rows)
    if kind == "damaged":
        text = text.replace("tracked", "present")
    gh = FakeGh([placeholder()])
    gh.comments[10] = [{"id": 1, "body": text, "user": dict(BOT)}]
    report, code = run(gh, apply=True)
    assert code == 3 and report["unknownEvidence"][0]["source"] == "repository-plan"
    assert gh.writes == [] and len(gh.comments[10]) == 1
    if kind == "older-writer":
        assert "close it" in report["unknownEvidence"][0]["detail"]
    gh.issues[10]["state"] = "closed"  # closing it must be enough
    report, code = run(gh, apply=True)
    assert code == 0 and report["repositories"][0]["outcome"] == "created" and len(gh.comments[10]) == 1


def test_body_changed_between_plan_and_completion_is_not_overwritten():
    class Racing(FakeGh):
        reads = 0

        def get_issue(self, number):
            self.reads += 1
            self.issues[number].update(body=f"a person is writing here ({self.reads})", updated_at=self.stamp())
            return super().get_issue(number)

    gh = Racing([placeholder()])
    _report, code = run(gh, apply=True)
    assert code == 3 and gh.writes == []
    assert gh.issues[10]["body"].startswith("a person is writing here")
