"""A Class C kind with no founder rule is listed, not asked, and never hides the rest (#2733)."""

from __future__ import annotations

import argparse
import json
import shutil
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import pytest

import gaia_cli.steward.routing as routing
from gaia_cli.commands.steward import StewardCommand
from gaia_cli.steward.controller import StewardController
from gaia_cli.steward.digest import digest_payload, render_founder_digest
from gaia_cli.steward.lane import Lane
from gaia_cli.steward.models import UNROUTEDNOTE, AuthorityClass, Observation, Subject
from gaia_cli.steward.policy import POLICY_RELATIVE_PATH, StewardPolicy


REPO_ROOT = Path(__file__).resolve().parents[2]
FROZEN = datetime(2026, 8, 9, tzinfo=timezone.utc)
EMPTYCLAIM = "Nothing requires a decision."


class Sensor:
    id = "unrouted-fixture"

    def __init__(self, routed: int, leaks: int, stamps: int) -> None:
        self.counts = {"generic_mapping": routed, "credential_leak": leaks, "trust_stamp_stale": stamps}

    def scan(self, root: Path, observed_at: str) -> list[Observation]:
        return [
            Observation(
                kind=kind, subject=Subject("named-skill", f"{kind}-{number}"), observed_at=observed_at,
                source=self.id, status="drift", current_state={"clean": False},
                observed_state={"decisionTarget": "generic-mapping/x", "number": number},
            )
            for kind, count in self.counts.items()
            for number in range(count)
        ]


@pytest.fixture
def render(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    """Run `gaia steward founder` over one fixture scan; return (exit code, stdout, stderr)."""
    policy = tmp_path / POLICY_RELATIVE_PATH
    policy.parent.mkdir(parents=True)
    shutil.copyfile(REPO_ROOT / POLICY_RELATIVE_PATH, policy)

    def run(routed: int, leaks: int, stamps: int, *, asJson: bool = False):
        sensor = Sensor(routed, leaks, stamps)
        monkeypatch.setattr(
            routing, "StewardController", lambda: StewardController(sensors=[sensor], clock=lambda: FROZEN)
        )
        args = argparse.Namespace(steward_command="founder", registry=str(tmp_path), json=asJson)
        code = StewardCommand().execute(args)
        out = capsys.readouterr()
        return code, out.out, out.err

    return run


def test_unrouted_kinds_are_listed_once_beside_the_routed_decision(render) -> None:
    code, text, error = render(2, 3, 1)
    assert code == 2 and "credential_leak, trust_stamp_stale" in error
    assert "generic-mapping/x" in text and "Blocks  2 debt item(s)" in text and "Question" in text
    assert "THIS QUEUE IS INCOMPLETE (2 kind(s))" in text
    assert text.count("  credential_leak  (3 open item(s))") == 1
    assert text.count("  trust_stamp_stale  (1 open item(s))") == 1
    assert " ".join(text.split()).count(UNROUTEDNOTE) == 2
    assert "Without a founder rule   4   (queue incomplete)" in text


def test_only_unrouted_debt_never_reads_as_nothing_to_decide(render) -> None:
    code, text, _error = render(0, 3, 0)
    assert code == 2
    assert EMPTYCLAIM not in text
    assert "This queue is incomplete" in text and "credential_leak  (3 open item(s))" in text
    assert "Question" not in text and "recommendation" not in text.lower()


def test_json_marks_the_queue_incomplete_and_asks_nothing_for_unrouted_kinds(render) -> None:
    code, text, _error = render(1, 3, 0, asJson=True)
    artifact = json.loads(text)["artifact"]
    assert code == 2 and artifact["complete"] is False
    assert artifact["unrouted"] == [{"kind": "credential_leak", "openDebts": 3, "note": UNROUTEDNOTE}]
    assert [decision["rule"] for decision in artifact["decisions"]] == ["generic-mapping-decision"]
    assert json.loads(text)["receipt"]["artifact"] == artifact


@pytest.mark.parametrize("routed", [0, 1])
def test_a_fully_routed_queue_is_unchanged(render, routed: int) -> None:
    code, text, error = render(routed, 0, 0)
    assert code == 0 and error == ""
    assert "INCOMPLETE" not in text.upper()
    assert (EMPTYCLAIM in text) is (routed == 0)
    code, text, _error = render(routed, 0, 0, asJson=True)
    assert code == 0 and set(json.loads(text)["artifact"]) == {"schemaVersion", "queueId", "decisions"}


def test_the_payload_form_marks_an_incomplete_queue(tmp_path: Path, render) -> None:
    render(0, 1, 0)
    controller = routing.StewardController()
    queue = routing.render_founder_queue(tmp_path, controller=controller)
    lane = Lane(entries=(), policy=StewardPolicy.load(tmp_path).lane)
    payload = digest_payload(queue.scan, queue.artifact, lane)
    assert payload["complete"] is False and payload["decisions"] == []
    assert EMPTYCLAIM not in render_founder_digest(queue.scan, queue.artifact, lane)


def test_an_authority_mismatch_still_fails_closed(render, monkeypatch: pytest.MonkeyPatch) -> None:
    ruleFor = StewardPolicy.founder_rule_for

    def mismatched(policy, kind):
        rule = ruleFor(policy, kind)
        return rule and replace(rule, authority=AuthorityClass.B)

    monkeypatch.setattr(StewardPolicy, "founder_rule_for", mismatched)
    code, text, error = render(1, 1, 0)
    assert code == 2 and text == "" and "authority mismatch" in error
