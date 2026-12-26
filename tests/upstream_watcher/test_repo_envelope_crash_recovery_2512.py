"""A crash while the envelope writer creates a large umbrella (#2512).

A create that needs record comments has three stages: a placeholder issue, the record
comments, then the real body. These tests stop the writer after every stage and run it again.
The rerun must finish the same umbrella: never a second one, and never a run that stays stuck.
"""
import copy

import pytest

from scripts.upstream_watcher import batch, envelope as wire, records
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
    {"state": "closed"},
], ids=["human", "spoofed-login", "no-author", "extra-newline", "edited", "empty", "null", "closed"])
def test_anything_but_our_own_open_placeholder_still_stops_the_run(change):
    gh = FakeGh([placeholder(**change)])
    saved = copy.deepcopy(gh.issues)
    report, code = run(gh, apply=True)
    assert code == 3 and report["unknownEvidence"][0]["source"] == "repository-plan"
    assert gh.writes == [] and gh.issues == saved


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
