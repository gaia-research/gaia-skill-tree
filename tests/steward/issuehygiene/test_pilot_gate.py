"""Bounded Class A 2-issue pilot gate tests (steward-issue-hygiene-pilot-2026-11-23)."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from gaia_cli.steward.issuehygiene.authority import DECISION_PATH as AUTHORITY_PATH
from gaia_cli.steward.issuehygiene.closure import (
    ActionRefused,
    closureAction,
    executeClosure,
    executeClosures,
    itemDigest,
    planClosures,
    receiptProblem,
)
from gaia_cli.steward.issuehygiene.executor import (
    PILOT_DECISION_ENV,
    PILOT_SPECS,
    _sharedPilotBudgetPath,
    gateClosure,
    loadEffectiveHygienePolicy,
    pilotClosureCount,
)
from gaia_cli.steward.issuehygiene.reconcile import reconcile, workflowProbesFor
from gaia_cli.steward.issuehygiene.registryindex import buildRegistryIndex
from gaia_cli.steward.issuehygiene.sensor import CENSUS_INPUT, observedDigest
from scripts.steward_issue_close import EXIT_OK, EXIT_REFUSED, main as closeMain
from scripts.steward_issue_reconcile import EXIT_BLOCKED, EXIT_FAILED, main as reconcileMain
from tests.steward.issuehygiene.e_fakes import FakeForge, FakeGitHub, censusOf as censusOfDocument, makeCheckout, seedFromDocument
from tests.steward.issuehygiene.test_b5_closure_guard import Forge, receiptsOf
from tests.steward.issuehygiene.test_b_closure import liveOf
from tests.steward.issuehygiene.test_b_reconcile import (
    BLOB,
    COPILOT_BODY,
    NOW,
    botRow,
    censusOf,
    childRow,
    dupRows,
    policyFor,
    skill,
    supersedeRows,
    umbrellaRow,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
PILOT_ID = "steward-issue-hygiene-pilot-2026-11-23"
REPO = "gaia-research/gaia-skill-tree"
RECEIPT = PILOT_SPECS[PILOT_ID]["receiptPath"]
SECOND = "https://github.com/obra/superpowers/blob/main/skills/second-skill/SKILL.md"
THIRD = "https://github.com/obra/superpowers/blob/main/skills/third-skill/SKILL.md"


def installAuthorityDecision(root: Path) -> Path:
    target = root / AUTHORITY_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(REPO_ROOT / AUTHORITY_PATH, target)
    return target


def installPilotDecision(root: Path, decisionId: str = PILOT_ID, overrides: dict | None = None) -> Path:
    src = REPO_ROOT / "founder" / "steward" / "decisions" / f"{PILOT_ID}.json"
    record = json.loads(src.read_text(encoding="utf-8"))
    if overrides:
        record.update(overrides)
    target = root / "founder" / "steward" / "decisions" / f"{decisionId}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(record, indent=2), encoding="utf-8")
    return target


def threeChildCheckout(tmp_path: Path, *, writesEnabled: bool = False, installPilot: bool = True) -> tuple[Path, dict]:
    rows = [
        umbrellaRow(20, "obra/superpowers", "v7.0.0"),
        childRow(10, "obra/writing-skills", BLOB),
        childRow(11, "obra/second-skill", SECOND),
        childRow(12, "obra/third-skill", THIRD),
    ]
    document = censusOf(rows).document
    root = makeCheckout(
        tmp_path,
        census=document,
        named={
            "obra/writing-skills": skill("obra/writing-skills", github=BLOB),
            "obra/second-skill": skill("obra/second-skill", github=SECOND),
            "obra/third-skill": skill("obra/third-skill", github=THIRD),
        },
        policy={"writesEnabled": writesEnabled},
    )
    installAuthorityDecision(root)
    if installPilot:
        installPilotDecision(root)
    return root, document


def actionsFor(root: Path, document: dict) -> tuple[dict, dict[int, dict], dict[int, dict]]:
    policy = policyFor()
    manifest = reconcile(censusOfDocument(document, NOW), buildRegistryIndex(root), policy, NOW)
    digest = observedDigest(manifest)
    plans = {plan["issue"]: plan for plan in planClosures(manifest, policy)}
    actions = {num: closureAction(plan, RECEIPT, digest, REPO) for num, plan in plans.items()}
    return manifest, plans, actions


def writeActionFile(root: Path, action: dict, name: str = "action.json") -> Path:
    path = root / name
    path.write_text(json.dumps(action, sort_keys=True), encoding="utf-8")
    return path


def liveIssuesFor(document: dict) -> dict[int, dict]:
    return {row["number"]: liveOf(row) for row in document["issues"]}


def test_global_default_without_pilot_still_refuses_writes_disabled(tmp_path: Path, capsys, monkeypatch) -> None:
    monkeypatch.delenv(PILOT_DECISION_ENV, raising=False)
    root, document = threeChildCheckout(tmp_path, writesEnabled=False, installPilot=True)
    _, _, actions = actionsFor(root, document)
    actionPath = writeActionFile(root, actions[10])
    forge = Forge(liveIssuesFor(document))

    policy = loadEffectiveHygienePolicy(root, None)
    assert policy.writesEnabled is False

    with pytest.raises(ActionRefused) as excInfo:
        gateClosure(root, actions[10], root / RECEIPT, "pilot", NOW, REPO)
    assert excInfo.value.code == "writes-disabled"

    codeClose = closeMain(
        ["--root", str(root), "--action", str(actionPath), "--repo", REPO],
        forgeFactory=lambda repo, token: forge,
    )
    closeOut = json.loads(capsys.readouterr().out.strip())
    assert codeClose == EXIT_REFUSED
    assert closeOut["outcome"] == "refused"
    assert closeOut["reason"] == "writes-disabled"

    codeReconcile = reconcileMain(
        ["--root", str(root), "--apply-closures", "--receipts", RECEIPT, "--i-understand-writes", "--repo", REPO],
        forgeFactory=lambda repo, token: forge,
    )
    capsys.readouterr()
    assert codeReconcile == 2
    assert forge.calls == []
    assert not (root / RECEIPT).exists()


@pytest.mark.parametrize("badId", ["", "unknown-pilot", "UpperCase", "../escape", "steward-issue-hygiene-pilot-other"])
def test_unknown_or_malformed_pilot_id_refuses_unauthorized(tmp_path: Path, capsys, badId: str) -> None:
    root, document = threeChildCheckout(tmp_path, writesEnabled=False, installPilot=True)
    if badId and "/" not in badId:
        installPilotDecision(root, decisionId=badId, overrides={"id": badId})
    _, _, actions = actionsFor(root, document)
    actionPath = writeActionFile(root, actions[10])
    forge = Forge(liveIssuesFor(document))

    with pytest.raises(ActionRefused) as excInfo:
        loadEffectiveHygienePolicy(root, badId)
    assert excInfo.value.code == "pilot-unauthorized"

    codeClose = closeMain(
        ["--root", str(root), "--action", str(actionPath), "--repo", REPO, "--pilot-decision", badId],
        forgeFactory=lambda repo, token: forge,
    )
    closeOut = json.loads(capsys.readouterr().out.strip())
    assert codeClose == EXIT_REFUSED
    assert closeOut["reason"] == "pilot-unauthorized"

    codeReconcile = reconcileMain(
        ["--root", str(root), "--apply-closures", "--receipts", RECEIPT, "--i-understand-writes",
         "--repo", REPO, "--pilot-decision", badId],
        forgeFactory=lambda repo, token: forge,
    )
    capsys.readouterr()
    assert codeReconcile == 2
    assert forge.calls == []
    assert not (root / RECEIPT).exists()


@pytest.mark.parametrize("overrides", [
    {"status": "open", "resolution": "approved"},
    {"status": "decided", "resolution": "rejected"},
    {"id": "wrong-id"},
    {"unknownKey": "bad"},
])
def test_open_rejected_or_invalid_pilot_record_refuses_unauthorized(tmp_path: Path, capsys, overrides: dict) -> None:
    root, document = threeChildCheckout(tmp_path, writesEnabled=False, installPilot=False)
    installPilotDecision(root, PILOT_ID, overrides=overrides)
    _, _, actions = actionsFor(root, document)
    actionPath = writeActionFile(root, actions[10])
    forge = Forge(liveIssuesFor(document))

    with pytest.raises(ActionRefused) as excInfo:
        loadEffectiveHygienePolicy(root, PILOT_ID)
    assert excInfo.value.code == "pilot-unauthorized"

    code = closeMain(
        ["--root", str(root), "--action", str(actionPath), "--repo", REPO, "--pilot-decision", PILOT_ID],
        forgeFactory=lambda repo, token: forge,
    )
    out = json.loads(capsys.readouterr().out.strip())
    assert code == EXIT_REFUSED
    assert out["reason"] == "pilot-unauthorized"
    assert forge.calls == []
    assert not (root / RECEIPT).exists()


def test_symlinked_or_unratified_authority_pilot_refuses_unauthorized(tmp_path: Path, capsys) -> None:
    root, document = threeChildCheckout(tmp_path, writesEnabled=False, installPilot=False)
    realFile = tmp_path / "external-pilot.json"
    shutil.copy(REPO_ROOT / "founder" / "steward" / "decisions" / f"{PILOT_ID}.json", realFile)
    linkPath = root / "founder" / "steward" / "decisions" / f"{PILOT_ID}.json"
    linkPath.parent.mkdir(parents=True, exist_ok=True)
    linkPath.symlink_to(realFile)

    _, _, actions = actionsFor(root, document)
    actionPath = writeActionFile(root, actions[10])
    forge = Forge(liveIssuesFor(document))

    with pytest.raises(ActionRefused) as excInfo:
        loadEffectiveHygienePolicy(root, PILOT_ID)
    assert excInfo.value.code == "pilot-unauthorized"

    code = closeMain(
        ["--root", str(root), "--action", str(actionPath), "--repo", REPO, "--pilot-decision", PILOT_ID],
        forgeFactory=lambda repo, token: forge,
    )
    out = json.loads(capsys.readouterr().out.strip())
    assert code == EXIT_REFUSED
    assert out["reason"] == "pilot-unauthorized"

    # Replace symlink with valid file, then break steward-issue-closure-authority.json
    linkPath.unlink()
    installPilotDecision(root)
    (root / AUTHORITY_PATH).unlink()
    with pytest.raises(ActionRefused) as authExc:
        loadEffectiveHygienePolicy(root, PILOT_ID)
    assert authExc.value.code == "pilot-unauthorized"
    assert forge.calls == []
    assert not (root / RECEIPT).exists()


def test_rules_outside_a1_a2_are_refused_under_valid_pilot(tmp_path: Path, capsys) -> None:
    dup = dupRows()
    dup[0] = umbrellaRow(60, "obra/other-suite", "v7.0.0")
    rows = [
        *supersedeRows(),
        *dup,
        botRow(2127, "[aw] Steward Build Copilot: hit billing error", COPILOT_BODY),
    ]
    document = censusOf(rows).document
    document["workflows"] = {
        "complete": True,
        "items": [{"path": ".github/workflows/steward-build-copilot.lock.yml", "state": "disabled_manually"}],
    }
    root = makeCheckout(
        tmp_path,
        census=document,
        policy={"writesEnabled": False, "a5Disabled": [".github/workflows/steward-build-copilot.lock.yml"]},
    )
    installAuthorityDecision(root)
    installPilotDecision(root)

    effective = loadEffectiveHygienePolicy(root, PILOT_ID)
    assert effective.writesEnabled is True
    assert effective.maxClosuresPerRun == 2
    assert effective.enabledRules == ("A1-child-curated", "A2-umbrella-synced")

    # Build actions with all rules enabled in-memory so we can attempt A3/A4/A5 against the pilot gate
    fullPolicy = policyFor(writesEnabled=True, a5Disabled=[".github/workflows/steward-build-copilot.lock.yml"])
    census = censusOfDocument(document, NOW)
    manifest = reconcile(
        census,
        buildRegistryIndex(root),
        fullPolicy,
        NOW,
        workflowDisabled=workflowProbesFor(census, fullPolicy),
    )
    digest = observedDigest(manifest)
    plans = planClosures(manifest, fullPolicy)
    byRule = {plan["ruleId"]: plan for plan in plans}
    assert {"A3-umbrella-superseded", "A4-duplicate-child", "A5-botreport-superseded"} <= set(byRule)

    forge = Forge(liveIssuesFor(document))
    for ruleId in ("A3-umbrella-superseded", "A4-duplicate-child", "A5-botreport-superseded"):
        plan = byRule[ruleId]
        action = closureAction(plan, RECEIPT, digest, REPO)
        with pytest.raises(ActionRefused) as excInfo:
            gateClosure(root, action, root / RECEIPT, "pilot", NOW, REPO, pilotDecision=PILOT_ID)
        assert excInfo.value.code == "rule-disabled"

        actionPath = writeActionFile(root, action, name=f"action-{ruleId}.json")
        code = closeMain(
            ["--root", str(root), "--action", str(actionPath), "--repo", REPO, "--pilot-decision", PILOT_ID],
            forgeFactory=lambda repo, token: forge,
        )
        out = json.loads(capsys.readouterr().out.strip())
        assert code == EXIT_REFUSED
        assert out["reason"] == "rule-disabled"

    # Reconcile --issue targeting an A4 issue must refuse as not-proven under the pilot
    a4Issue = byRule["A4-duplicate-child"]["issue"]
    codeRec = reconcileMain(
        ["--root", str(root), "--apply-closures", "--receipts", RECEIPT, "--i-understand-writes",
         "--repo", REPO, "--pilot-decision", PILOT_ID, "--issue", str(a4Issue)],
        forgeFactory=lambda repo, token: forge,
    )
    capsys.readouterr()
    assert codeRec == 2
    assert forge.calls == []
    assert not (root / RECEIPT).exists()


def test_close_script_pilot_allows_two_closures_and_refuses_third(tmp_path: Path, capsys, monkeypatch) -> None:
    root, document = threeChildCheckout(tmp_path, writesEnabled=False, installPilot=True)
    _, _, actions = actionsFor(root, document)
    forge = Forge(liveIssuesFor(document))

    # Run 1 via CLI flag
    p1 = writeActionFile(root, actions[10], "a10.json")
    code1 = closeMain(
        ["--root", str(root), "--action", str(p1), "--repo", REPO, "--pilot-decision", PILOT_ID],
        forgeFactory=lambda repo, token: forge,
    )
    out1 = json.loads(capsys.readouterr().out.strip())
    assert code1 == EXIT_OK
    assert out1["outcome"] == "closed"
    assert out1["pilotDecision"] == PILOT_ID

    # Run 2 via GAIA_STEWARD_ISSUE_HYGIENE_PILOT env var
    monkeypatch.setenv(PILOT_DECISION_ENV, PILOT_ID)
    p2 = writeActionFile(root, actions[11], "a11.json")
    code2 = closeMain(
        ["--root", str(root), "--action", str(p2), "--repo", REPO],
        forgeFactory=lambda repo, token: forge,
    )
    out2 = json.loads(capsys.readouterr().out.strip())
    assert code2 == EXIT_OK
    assert out2["outcome"] == "closed"
    assert out2["pilotDecision"] == PILOT_ID

    # Validate JSONL receipts and receiptProblem()
    receiptEntries = receiptsOf(root / RECEIPT)
    assert [entry["outcome"] for entry in receiptEntries] == ["reserved", "closed", "reserved", "closed"]
    assert all(entry.get("pilotDecision") == PILOT_ID for entry in receiptEntries)
    closedEntries = [entry for entry in receiptEntries if entry["outcome"] == "closed"]
    assert receiptProblem(closedEntries[0], actions[10]) is None
    assert receiptProblem(closedEntries[1], actions[11]) is None

    # Run 3 refuses pilot-cap, writes nothing, makes 0 forge calls
    callsBeforeThird = len(forge.calls)
    p3 = writeActionFile(root, actions[12], "a12.json")
    code3 = closeMain(
        ["--root", str(root), "--action", str(p3), "--repo", REPO, "--pilot-decision", PILOT_ID],
        forgeFactory=lambda repo, token: forge,
    )
    out3 = json.loads(capsys.readouterr().out.strip())
    assert code3 == EXIT_REFUSED
    assert out3["reason"] == "pilot-cap"
    assert len(forge.calls) == callsBeforeThird
    assert len(receiptsOf(root / RECEIPT)) == 4


def test_reconcile_apply_with_issue_filter_targets_exact_two_and_refuses_third(tmp_path: Path, capsys) -> None:
    root, document = threeChildCheckout(tmp_path, writesEnabled=False, installPilot=True)
    _, _, actions = actionsFor(root, document)
    forge = Forge(liveIssuesFor(document))

    # Non-proven issue is refused before any forge call
    codeBad = reconcileMain(
        ["--root", str(root), "--apply-closures", "--receipts", RECEIPT, "--i-understand-writes",
         "--repo", REPO, "--pilot-decision", PILOT_ID, "--issue", "9999"],
        forgeFactory=lambda repo, token: forge,
    )
    errBad = capsys.readouterr().err
    assert codeBad == 2
    assert "not-proven" in errBad
    assert forge.calls == []
    assert not (root / RECEIPT).exists()

    # Requesting 3 issues in one run exceeds pilot cap 2 and refuses before forge
    codeThree = reconcileMain(
        ["--root", str(root), "--apply-closures", "--receipts", RECEIPT, "--i-understand-writes",
         "--repo", REPO, "--pilot-decision", PILOT_ID, "--issue", "10", "--issue", "11", "--issue", "12"],
        forgeFactory=lambda repo, token: forge,
    )
    capsys.readouterr()
    assert codeThree == 2
    assert forge.calls == []
    assert not (root / RECEIPT).exists()

    # Target #11 and #12 specifically (leaving #10 open!)
    codeOk = reconcileMain(
        ["--root", str(root), "--apply-closures", "--receipts", RECEIPT, "--i-understand-writes",
         "--repo", REPO, "--pilot-decision", PILOT_ID, "--issue", "11", "--issue", "12"],
        forgeFactory=lambda repo, token: forge,
    )
    outOk = json.loads(capsys.readouterr().out.strip())
    assert codeOk == 0
    assert outOk["plans"] == 2
    assert outOk["outcomes"] == {"closed": 2}
    assert forge.issues[10]["state"] == "open"
    assert forge.issues[11]["state"] == "closed"
    assert forge.issues[12]["state"] == "closed"

    receiptEntries = receiptsOf(root / RECEIPT)
    closedEntries = [entry for entry in receiptEntries if entry["outcome"] == "closed"]
    assert [entry["issue"] for entry in closedEntries] == [11, 12]
    for entry in closedEntries:
        assert entry["pilotDecision"] == PILOT_ID
        assert receiptProblem(entry, actions[entry["issue"]]) is None

    # A second run targeting #10 must refuse pilot-cap and make 0 forge calls
    callsBefore = len(forge.calls)
    codeExhausted = reconcileMain(
        ["--root", str(root), "--apply-closures", "--receipts", RECEIPT, "--i-understand-writes",
         "--repo", REPO, "--pilot-decision", PILOT_ID, "--issue", "10"],
        forgeFactory=lambda repo, token: forge,
    )
    errExhausted = capsys.readouterr().err
    assert codeExhausted == 2
    assert "pilot cap" in errExhausted.lower()
    assert len(forge.calls) == callsBefore
    assert forge.issues[10]["state"] == "open"


def test_same_run_execute_closures_enforces_pilot_cap_of_two(tmp_path: Path) -> None:
    root, document = threeChildCheckout(tmp_path, writesEnabled=False, installPilot=True)
    fullPolicy = policyFor(writesEnabled=True)
    manifest = reconcile(censusOfDocument(document, NOW), buildRegistryIndex(root), fullPolicy, NOW)
    plans = planClosures(manifest, fullPolicy)
    assert len(plans) == 3
    forge = Forge(liveIssuesFor(document))

    with pytest.raises(ActionRefused) as excInfo:
        executeClosures(plans, forge, root / RECEIPT, NOW, "pilot", REPO, root=root, pilotDecision=PILOT_ID)
    assert excInfo.value.code == "pilot-cap"
    assert len(forge.writes()) == 4  # 2 comments + 2 closes
    assert forge.issues[10]["state"] == "closed"
    assert forge.issues[11]["state"] == "closed"
    assert forge.issues[12]["state"] == "open"


def test_already_closed_and_open_reservations_count_against_pilot_cap(tmp_path: Path) -> None:
    root, document = threeChildCheckout(tmp_path, writesEnabled=False, installPilot=True)
    receiptPath = root / RECEIPT
    receiptPath.parent.mkdir(parents=True, exist_ok=True)
    otherReceipt = receiptPath.with_name("earlier.jsonl")
    otherReceipt.write_text(
        json.dumps({"schemaVersion": "steward-issue-closure-receipt-v1", "outcome": "already-closed",
                    "key": "k1", "issue": 100, "pilotDecision": PILOT_ID}) + "\n"
        + json.dumps({"schemaVersion": "steward-issue-closure-receipt-v1", "outcome": "reserved",
                      "key": "k2", "issue": 101, "pilotDecision": PILOT_ID, "reservedAt": "2026-10-21T19:00:00Z"}) + "\n",
        encoding="utf-8",
    )

    with pytest.raises(ActionRefused) as excInfo:
        loadEffectiveHygienePolicy(root, PILOT_ID)
    assert excInfo.value.code == "pilot-cap"
    assert PILOT_SPECS[PILOT_ID]["maxClosures"] == 2


def test_receipt_problem_allows_valid_optional_pilot_decision_and_rejects_invalid() -> None:
    base = {
        "stewardOwner": "steward-owner-test",
        "worker": "steward-worker-test",
        "authority": {"decision": "steward-issue-closure-authority", "resolution": "approved"},
        "closureProof": {"ruleId": "A1-child-curated", "closureSha8": "abcd1234",
                         "itemSha256": "e" * 64, "preservedSha256": "f" * 64},
        "before": {"snapshot": {"state": "open"}},
        "after": {"state": "closed", "verified": True},
    }
    params = {"ruleId": "A1-child-curated", "closureSha8": "abcd1234",
              "itemSha256": "e" * 64, "preservedSha256": "f" * 64}
    assert receiptProblem(base, params) is None
    assert receiptProblem({**base, "pilotDecision": PILOT_ID}, params) is None
    assert receiptProblem({**base, "pilotDecision": "Bad Pilot!"}, params) is not None


# --- Worker 3 findings: strict pilot stop, authority schema/symlink, pinned receiptPath, cross-worktree budget ---


@pytest.mark.parametrize("scenario", ["stale-skip", "failed", "already-closed", "blocked-identity", "blocked"])
def test_pilot_reconcile_stops_immediately_on_non_closed_outcome(tmp_path: Path, capsys, scenario: str) -> None:
    from gaia_cli.steward.issuehygiene.closure import ForgeBlockedError, ForgeIdentityError, ForgeItemError

    root, document = threeChildCheckout(tmp_path, writesEnabled=False, installPilot=True)
    live = liveIssuesFor(document)
    failures: dict[tuple[str, int | None], Exception] = {}
    if scenario == "stale-skip":
        live[10]["title"] = "edited concurrently"
    elif scenario == "already-closed":
        live[10]["state"] = "closed"
    elif scenario == "failed":
        failures[("comment", 10)] = ForgeItemError("http-502")
    elif scenario == "blocked-identity":
        failures[("get", 10)] = ForgeIdentityError("locked")
    elif scenario == "blocked":
        failures[("get", 10)] = ForgeBlockedError("http-403")
    forge = Forge(live, failures=failures)

    code = reconcileMain(
        ["--root", str(root), "--apply-closures", "--receipts", RECEIPT, "--i-understand-writes",
         "--repo", REPO, "--pilot-decision", PILOT_ID, "--issue", "10", "--issue", "11"],
        forgeFactory=lambda repo, token: forge,
    )
    captured = capsys.readouterr()
    out = json.loads(captured.out.strip())

    expectedCode = EXIT_BLOCKED if scenario == "blocked" else EXIT_FAILED
    assert code == expectedCode
    assert "pilot stopped" in captured.err.lower()
    assert out["outcomes"] == {scenario: 1}
    # Never touched issue 11
    assert not any(len(call) >= 2 and call[1] == 11 for call in forge.calls)
    assert forge.issues[11]["state"] == "open"


def test_pilot_reconcile_stops_immediately_on_already_recorded_resumed_done(tmp_path: Path, capsys) -> None:
    root, document = threeChildCheckout(tmp_path, writesEnabled=False, installPilot=True)
    _, _, actions = actionsFor(root, document)
    outcomesPath = root / ".gaia" / "steward" / "issue-hygiene" / "outcomes.json"
    forge = Forge(liveIssuesFor(document))

    def racingForgeFactory(repo: str, token: str | None):
        # Simulate another closer completing issue 10 between planning and gateClosure
        outcomesPath.parent.mkdir(parents=True, exist_ok=True)
        outcomesPath.write_text(json.dumps({
            "schemaVersion": "steward-issue-closure-outcomes-v1",
            "entries": {
                f"{actions[10]['key']}#10": {
                    "key": actions[10]["key"],
                    "issue": 10,
                    "outcome": "closed",
                    "pilotDecision": PILOT_ID,
                }
            },
        }), encoding="utf-8")
        return forge

    code = reconcileMain(
        ["--root", str(root), "--apply-closures", "--receipts", RECEIPT, "--i-understand-writes",
         "--repo", REPO, "--pilot-decision", PILOT_ID, "--issue", "10", "--issue", "11"],
        forgeFactory=racingForgeFactory,
    )
    captured = capsys.readouterr()
    out = json.loads(captured.out.strip())
    assert code == EXIT_FAILED
    assert "resumed-done" in captured.err
    assert out["outcomes"] == {"resumed-done": 1}
    assert forge.calls == []


def test_malformed_or_symlinked_closure_authority_refuses_pilot_unauthorized(tmp_path: Path, capsys) -> None:
    root, document = threeChildCheckout(tmp_path, writesEnabled=False, installPilot=True)
    _, _, actions = actionsFor(root, document)
    actionPath = writeActionFile(root, actions[10])
    forge = Forge(liveIssuesFor(document))
    authPath = root / AUTHORITY_PATH

    # 1. Minimal/malformed authority record missing required _check_record fields
    authPath.write_text(json.dumps({
        "schemaVersion": "steward-decision-v1",
        "id": "steward-issue-closure-authority",
        "status": "decided",
        "resolution": "approved",
    }), encoding="utf-8")
    with pytest.raises(ActionRefused) as excMinimal:
        loadEffectiveHygienePolicy(root, PILOT_ID)
    assert excMinimal.value.code == "pilot-unauthorized"

    codeMinimal = closeMain(
        ["--root", str(root), "--action", str(actionPath), "--repo", REPO, "--pilot-decision", PILOT_ID],
        forgeFactory=lambda repo, token: forge,
    )
    outMinimal = json.loads(capsys.readouterr().out.strip())
    assert codeMinimal == EXIT_REFUSED
    assert outMinimal["reason"] == "pilot-unauthorized"

    # 2. Symlinked authority record
    realAuth = tmp_path / "real-authority.json"
    shutil.copy(REPO_ROOT / AUTHORITY_PATH, realAuth)
    authPath.unlink()
    authPath.symlink_to(realAuth)
    with pytest.raises(ActionRefused) as excSymlink:
        loadEffectiveHygienePolicy(root, PILOT_ID)
    assert excSymlink.value.code == "pilot-unauthorized"
    assert forge.calls == []


def test_wrong_receipt_path_under_pilot_refuses_unauthorized(tmp_path: Path, capsys) -> None:
    root, document = threeChildCheckout(tmp_path, writesEnabled=False, installPilot=True)
    policy = policyFor()
    manifest = reconcile(censusOfDocument(document, NOW), buildRegistryIndex(root), policy, NOW)
    digest = observedDigest(manifest)
    plans = {plan["issue"]: plan for plan in planClosures(manifest, policy)}
    wrongReceipt = ".gaia/steward/issue-hygiene/receipts/wrong.jsonl"
    wrongAction = closureAction(plans[10], wrongReceipt, digest, REPO)
    actionPath = writeActionFile(root, wrongAction, "wrong-action.json")
    forge = Forge(liveIssuesFor(document))

    with pytest.raises(ActionRefused) as excGate:
        gateClosure(root, wrongAction, root / wrongReceipt, "pilot", NOW, REPO, pilotDecision=PILOT_ID)
    assert excGate.value.code == "pilot-unauthorized"

    with pytest.raises(ActionRefused) as excExec:
        executeClosure(plans[10], forge, root / wrongReceipt, NOW, "pilot", REPO, root=root, pilotDecision=PILOT_ID)
    assert excExec.value.code == "pilot-unauthorized"

    codeClose = closeMain(
        ["--root", str(root), "--action", str(actionPath), "--repo", REPO, "--pilot-decision", PILOT_ID],
        forgeFactory=lambda repo, token: forge,
    )
    outClose = json.loads(capsys.readouterr().out.strip())
    assert codeClose == EXIT_REFUSED
    assert outClose["reason"] == "pilot-unauthorized"

    codeRec = reconcileMain(
        ["--root", str(root), "--apply-closures", "--receipts", wrongReceipt, "--i-understand-writes",
         "--repo", REPO, "--pilot-decision", PILOT_ID, "--issue", "10"],
        forgeFactory=lambda repo, token: forge,
    )
    capsys.readouterr()
    assert codeRec == EXIT_REFUSED
    assert forge.calls == []
    assert not (root / wrongReceipt).exists()


def test_cross_worktree_shared_pilot_budget_enforces_cap_of_two(tmp_path: Path, capsys) -> None:
    wt1, document = threeChildCheckout(tmp_path, writesEnabled=False, installPilot=True)
    # Create an initial commit in wt1 so git worktree add can create wt2 sharing the same git common dir
    subprocess.run(["git", "-C", str(wt1), "config", "user.email", "test@example.com"], check=True)
    subprocess.run(["git", "-C", str(wt1), "config", "user.name", "Test"], check=True)
    subprocess.run(["git", "-C", str(wt1), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(wt1), "commit", "-q", "-m", "init"], check=True)
    wt2 = tmp_path / "worktree2"
    subprocess.run(["git", "-C", str(wt1), "worktree", "add", "-q", "-b", "wt2-branch", str(wt2)], check=True)

    # Ensure wt2 has the census and untracked/gitignored decision files if needed
    shutil.copytree(wt1 / ".gaia", wt2 / ".gaia", dirs_exist_ok=True)
    installAuthorityDecision(wt2)
    installPilotDecision(wt2)

    gh = FakeGitHub(repo=REPO)
    seedFromDocument(gh, document)
    forge = FakeForge(gh)

    # Close 2 issues in wt1
    code1 = reconcileMain(
        ["--root", str(wt1), "--apply-closures", "--receipts", RECEIPT, "--i-understand-writes",
         "--repo", REPO, "--pilot-decision", PILOT_ID, "--issue", "10", "--issue", "11"],
        forgeFactory=lambda repo, token: forge,
    )
    out1 = json.loads(capsys.readouterr().out.strip())
    assert code1 == 0
    assert out1["outcomes"] == {"closed": 2}
    assert gh.issues[10]["state"] == "closed"
    assert gh.issues[11]["state"] == "closed"
    assert gh.issues[12]["state"] == "open"

    sharedPath = _sharedPilotBudgetPath(wt1, PILOT_ID)
    assert sharedPath is not None and sharedPath.is_file()
    assert sharedPath == _sharedPilotBudgetPath(wt2, PILOT_ID)
    assert pilotClosureCount(wt1, PILOT_ID) == 2
    assert pilotClosureCount(wt2, PILOT_ID) == 2

    # Worktree 2 must refuse a 3rd closure with pilot-cap and make zero forge writes
    writesBefore = len(forge.writes)
    with pytest.raises(ActionRefused) as excWt2:
        loadEffectiveHygienePolicy(wt2, PILOT_ID)
    assert excWt2.value.code == "pilot-cap"

    _, _, actions2 = actionsFor(wt2, document)
    action12Path = writeActionFile(wt2, actions2[12], "a12.json")
    code2 = closeMain(
        ["--root", str(wt2), "--action", str(action12Path), "--repo", REPO, "--pilot-decision", PILOT_ID],
        forgeFactory=lambda repo, token: forge,
    )
    out2 = json.loads(capsys.readouterr().out.strip())
    assert code2 == EXIT_REFUSED
    assert out2["reason"] == "pilot-cap"
    assert len(forge.writes) == writesBefore
    assert gh.issues[12]["state"] == "open"


@pytest.mark.parametrize(
    "scenario",
    ["stale-skip", "failed", "already-closed", "blocked-identity", "blocked", "resumed-done"],
)
def test_execute_closures_pilot_stops_immediately_on_non_closed_outcome(tmp_path: Path, scenario: str) -> None:
    from gaia_cli.steward.issuehygiene.closure import ForgeBlockedError, ForgeIdentityError, ForgeItemError

    root, document = threeChildCheckout(tmp_path, writesEnabled=False, installPilot=True)
    fullPolicy = policyFor(writesEnabled=True)
    manifest = reconcile(censusOfDocument(document, NOW), buildRegistryIndex(root), fullPolicy, NOW)
    plans = planClosures(manifest, fullPolicy)
    assert [plan["issue"] for plan in plans[:2]] == [10, 11]
    plan1, plan2 = plans[0], plans[1]

    live = liveIssuesFor(document)
    failures: dict[tuple[str, int | None], Exception] = {}
    if scenario == "stale-skip":
        live[10]["title"] = "edited concurrently"
    elif scenario == "already-closed":
        live[10]["state"] = "closed"
    elif scenario == "failed":
        failures[("comment", 10)] = ForgeItemError("http-502")
    elif scenario == "blocked-identity":
        failures[("get", 10)] = ForgeIdentityError("locked")
    elif scenario == "blocked":
        failures[("get", 10)] = ForgeBlockedError("http-403")
    elif scenario == "resumed-done":
        outcomesPath = root / ".gaia" / "steward" / "issue-hygiene" / "outcomes.json"
        outcomesPath.parent.mkdir(parents=True, exist_ok=True)
        outcomesPath.write_text(json.dumps({
            "schemaVersion": "steward-issue-closure-outcomes-v1",
            "entries": {
                f"{plan1['key']}#10": {
                    "key": plan1["key"],
                    "issue": 10,
                    "outcome": "closed",
                    "pilotDecision": PILOT_ID,
                }
            },
        }), encoding="utf-8")

    forge = Forge(live, failures=failures)
    results = executeClosures(
        [plan1, plan2],
        forge,
        root / RECEIPT,
        NOW,
        "pilot",
        REPO,
        root=root,
        pilotDecision=PILOT_ID,
    )
    assert len(results) == 1
    assert results[0]["issue"] == 10
    assert results[0]["outcome"] == scenario
    assert not any(len(call) >= 2 and call[1] == 11 for call in forge.calls)
    assert forge.issues[11]["state"] == "open"
    if scenario == "resumed-done":
        assert forge.calls == []


@pytest.mark.parametrize("mode", ["missing-git", "corrupt-git-file", "rev-parse-fails", "rev-parse-empty", "rev-parse-not-dir"])
def test_pilot_refuses_unauthorized_without_valid_git_common_dir(
    tmp_path: Path, capsys, monkeypatch, mode: str
) -> None:
    root, document = threeChildCheckout(tmp_path, writesEnabled=False, installPilot=True)
    _, _, actions = actionsFor(root, document)
    actionPath = writeActionFile(root, actions[10])
    forge = Forge(liveIssuesFor(document))

    if mode == "missing-git":
        shutil.rmtree(root / ".git")
    elif mode == "corrupt-git-file":
        shutil.rmtree(root / ".git")
        (root / ".git").write_text("gitdir: /nonexistent/steward-nowhere\n", encoding="utf-8")
    elif mode == "rev-parse-fails":
        def fakeRun(cmd, *args, **kwargs):
            if cmd[:1] == ["git"] and "rev-parse" in cmd:
                return subprocess.CompletedProcess(cmd, 128, stdout="", stderr="fatal: not a git repository")
            raise AssertionError(f"unexpected subprocess call: {cmd}")
        monkeypatch.setattr(subprocess, "run", fakeRun)
    elif mode == "rev-parse-empty":
        def fakeRun(cmd, *args, **kwargs):
            if cmd[:1] == ["git"] and "rev-parse" in cmd:
                return subprocess.CompletedProcess(cmd, 0, stdout="\n", stderr="")
            raise AssertionError(f"unexpected subprocess call: {cmd}")
        monkeypatch.setattr(subprocess, "run", fakeRun)
    elif mode == "rev-parse-not-dir":
        missingDir = tmp_path / "missing-common-dir"
        def fakeRun(cmd, *args, **kwargs):
            if cmd[:1] == ["git"] and "rev-parse" in cmd:
                return subprocess.CompletedProcess(cmd, 0, stdout=f"{missingDir}\n", stderr="")
            raise AssertionError(f"unexpected subprocess call: {cmd}")
        monkeypatch.setattr(subprocess, "run", fakeRun)

    with pytest.raises(ActionRefused) as excPath:
        _sharedPilotBudgetPath(root, PILOT_ID)
    assert excPath.value.code == "pilot-unauthorized"

    with pytest.raises(ActionRefused) as excCount:
        pilotClosureCount(root, PILOT_ID)
    assert excCount.value.code == "pilot-unauthorized"

    with pytest.raises(ActionRefused) as excPolicy:
        loadEffectiveHygienePolicy(root, PILOT_ID)
    assert excPolicy.value.code == "pilot-unauthorized"

    codeClose = closeMain(
        ["--root", str(root), "--action", str(actionPath), "--repo", REPO, "--pilot-decision", PILOT_ID],
        forgeFactory=lambda repo, token: forge,
    )
    outClose = json.loads(capsys.readouterr().out.strip())
    assert codeClose == EXIT_REFUSED
    assert outClose["reason"] == "pilot-unauthorized"

    codeRec = reconcileMain(
        ["--root", str(root), "--apply-closures", "--receipts", RECEIPT, "--i-understand-writes",
         "--repo", REPO, "--pilot-decision", PILOT_ID, "--issue", "10"],
        forgeFactory=lambda repo, token: forge,
    )
    capsys.readouterr()
    assert codeRec == EXIT_REFUSED
    assert forge.calls == []
    assert not (root / RECEIPT).exists()


def test_pilot_git_env_overrides_do_not_redirect_valid_checkout_budget(tmp_path: Path, monkeypatch) -> None:
    root, _ = threeChildCheckout(tmp_path / "target", writesEnabled=False, installPilot=True)
    otherRepo = tmp_path / "other-repo"
    otherRepo.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "-C", str(otherRepo), "init", "-q"], check=True)

    otherGitDir = otherRepo / ".git"
    monkeypatch.setenv("GIT_DIR", str(otherGitDir))
    monkeypatch.setenv("GIT_COMMON_DIR", str(otherGitDir))
    monkeypatch.setenv("GIT_WORK_TREE", str(otherRepo))

    budgetPath = _sharedPilotBudgetPath(root, PILOT_ID)
    assert budgetPath == (root / ".git").resolve() / "steward-pilot-budget" / f"{PILOT_ID}.jsonl"
    assert otherGitDir.resolve() not in budgetPath.parents


@pytest.mark.parametrize("mode", ["missing-git", "corrupt-git-file"])
def test_pilot_git_env_overrides_do_not_mask_missing_or_corrupt_git(
    tmp_path: Path, monkeypatch, mode: str
) -> None:
    root, _ = threeChildCheckout(tmp_path / "target", writesEnabled=False, installPilot=True)
    otherRepo = tmp_path / "other-repo"
    otherRepo.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "-C", str(otherRepo), "init", "-q"], check=True)

    if mode == "missing-git":
        shutil.rmtree(root / ".git")
    else:
        shutil.rmtree(root / ".git")
        (root / ".git").write_text("gitdir: /nonexistent/steward-nowhere\n", encoding="utf-8")

    otherGitDir = otherRepo / ".git"
    monkeypatch.setenv("GIT_DIR", str(otherGitDir))
    monkeypatch.setenv("GIT_COMMON_DIR", str(otherGitDir))
    monkeypatch.setenv("GIT_WORK_TREE", str(otherRepo))

    with pytest.raises(ActionRefused) as excInfo:
        _sharedPilotBudgetPath(root, PILOT_ID)
    assert excInfo.value.code == "pilot-unauthorized"

