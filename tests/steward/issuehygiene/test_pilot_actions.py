"""scripts/steward_issue_pilot_actions.py: a pilot bound to named issues, not to a cap (#2130).

``--apply-closures --max-closures N`` takes the first N proven plans in manifest order. These tests pin that the emitter
binds to exactly the issues named, that an unproven or repeated issue writes nothing, and that the emitted action runs
through the EXISTING executor and closes only that issue, with attribution on the receipt. The forge is a fake.
"""

from __future__ import annotations

import json
from pathlib import Path

from scripts.steward_issue_close import main as closeMain
from scripts.steward_issue_pilot_actions import main as emitMain
from tests.steward.issuehygiene.test_b5_closure_guard import receiptsOf
from tests.steward.issuehygiene.test_b5_closure_guard import Forge
from tests.steward.issuehygiene.test_b5_pilot import SECOND, pilotReceipts, twoChildCheckout
from tests.steward.issuehygiene.test_b_closure import liveOf
from tests.steward.issuehygiene.test_b_reconcile import censusOf, childRow, umbrellaRow

REPO = censusOf([umbrellaRow(20, "obra/superpowers", "v7.0.0")]).document["repo"]


def emit(root: Path, *issues: int, receipts: str = "pilot.jsonl") -> int:
    argv = ["--root", str(root), "--repo", REPO, "--receipts", receipts]
    for number in issues:
        argv += ["--issue", str(number)]
    return emitMain(argv)


def batchOf(capsys) -> Path:
    """The batch directory the last successful emission printed."""
    return Path(json.loads(capsys.readouterr().out)["batch"])


def test_only_the_named_issue_gets_an_action_even_when_a_lower_numbered_one_is_proven(tmp_path: Path, capsys) -> None:
    root = twoChildCheckout(tmp_path, policy={"writesEnabled": False})
    assert emit(root, 11) == 0
    batch = batchOf(capsys)
    files = sorted(path.name for path in batch.iterdir())
    assert files == ["ACTION-11.json", "BATCH.json"], "#10 is proven and lower, and must not be bound"
    action = json.loads((batch / "ACTION-11.json").read_text())
    assert action["issue"] == 11 and action["ruleId"] == "A1-child-curated" and action["repo"] == REPO
    assert action["receiptPath"] == ".gaia/steward/issue-hygiene/receipts/pilot.jsonl"


def test_the_emitted_action_runs_through_the_existing_executor_and_closes_only_that_issue(tmp_path: Path, capsys) -> None:
    root = twoChildCheckout(tmp_path, policy={"writesEnabled": True})
    assert emit(root, 11) == 0
    batch = batchOf(capsys)
    # The live issue is the census row itself: any drift would be a stale-skip, never a close.
    forge = Forge({11: liveOf(childRow(11, "obra/other-skill", SECOND))})
    code = closeMain(
        ["--root", str(root), "--action", str(batch / "ACTION-11.json"), "--repo", REPO,
         "--run-id", "pilot", "--steward-owner", "Owner Name", "--worker", "Worker Name"],
        forgeFactory=lambda name, secret: forge,
    )
    out = capsys.readouterr()
    assert code == 0, out
    closes = [call for call in forge.writes() if call[0] == "close"]
    assert [call[1] for call in closes] == [11], (out, forge.writes())
    receipts = [r for r in receiptsOf(pilotReceipts(root)) if r["outcome"] == "closed"]
    assert [r["issue"] for r in receipts] == [11]
    assert receipts[0]["stewardOwner"] == "Owner Name" and receipts[0]["worker"] == "Worker Name"


def test_an_unproven_or_closed_issue_refuses_everything_and_writes_no_action(tmp_path: Path, capsys) -> None:
    root = twoChildCheckout(tmp_path, policy={"writesEnabled": False})
    assert emit(root, 11, 999) == 2
    assert "#999: no proven closure plan" in capsys.readouterr().err
    assert not (root / ".gaia/steward/pilot").exists(), "all or nothing: #11 was not written either"
    assert emit(root, 20) == 2, "an umbrella that is not proven is refused too"
    capsys.readouterr()


def test_repeated_issues_over_cap_and_foreign_repo_are_refused(tmp_path: Path, capsys) -> None:
    root = twoChildCheckout(tmp_path, policy={"writesEnabled": False, "maxClosuresPerRun": 1})
    assert emit(root, 10, 10) == 2
    assert emit(root, 10, 11) == 2, "two issues named against maxClosuresPerRun 1"
    assert emitMain(["--root", str(root), "--repo", "someone/else", "--receipts", "p.jsonl", "--issue", "10"]) == 2
    assert emitMain(["--root", str(root), "--repo", REPO, "--receipts", "../escape.jsonl", "--issue", "10"]) == 2
    capsys.readouterr()
    assert not (root / ".gaia/steward/pilot").exists()


def test_two_actions_from_one_emission_close_in_order_through_the_executor(tmp_path: Path, capsys) -> None:
    from tests.steward.issuehygiene.test_b_closure import scenarioRow
    root = twoChildCheckout(tmp_path, policy={"writesEnabled": True})
    assert emit(root, 10, 11) == 0
    batch = batchOf(capsys)
    forge = Forge({10: liveOf(scenarioRow(10)), 11: liveOf(childRow(11, "obra/other-skill", SECOND))})
    codes = [closeMain(["--root", str(root), "--action", str(batch / f"ACTION-{n}.json"), "--repo", REPO,
                        "--run-id", "pilot", "--steward-owner", "Owner", "--worker", "Worker"],
                       forgeFactory=lambda name, secret: forge) for n in (10, 11)]
    capsys.readouterr()
    assert codes == [0, 0]
    assert sorted(call[1] for call in forge.writes() if call[0] == "close") == [10, 11]
    assert sorted(r["issue"] for r in receiptsOf(pilotReceipts(root)) if r["outcome"] == "closed") == [10, 11]


def test_an_earlier_batch_is_never_deleted_and_a_refused_emission_writes_nothing(tmp_path: Path, capsys) -> None:
    root = twoChildCheckout(tmp_path, policy={"writesEnabled": False})
    assert emit(root, 10) == 0
    first = batchOf(capsys)
    assert emit(root, 11) == 0
    second = batchOf(capsys)
    assert first != second and (first / "ACTION-10.json").is_file(), "emitting another batch deletes nothing"
    assert emit(root, 999) == 2
    capsys.readouterr()
    assert sorted(p.name for p in first.parent.iterdir()) == sorted([first.name, second.name])


def test_an_a2_umbrella_plan_is_refused_even_when_it_is_proven(tmp_path: Path, capsys, monkeypatch) -> None:
    import scripts.steward_issue_pilot_actions as module
    real = module.planClosures
    monkeypatch.setattr(module, "planClosures", lambda *a, **k: [dict(p, ruleId="A2-umbrella-synced") for p in real(*a, **k)])
    root = twoChildCheckout(tmp_path, policy={"writesEnabled": False})
    assert emit(root, 10) == 2
    assert "binds A1 child closures only" in capsys.readouterr().err
    assert not (root / ".gaia/steward/pilot").exists()
