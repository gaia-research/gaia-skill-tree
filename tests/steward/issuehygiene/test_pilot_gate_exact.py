"""An exact-ID pilot is authorized AT THE EXECUTOR (#2494 review): by a reviewed spec plus an approved founder record, not
by the emitter, a count, or a temporary ``writesEnabled``. Every closure here is by a fake forge; nothing touches GitHub."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from gaia_cli.steward.issuehygiene import executor
from gaia_cli.steward.issuehygiene.authority import DECISION_PATH as AUTHORITY_PATH
from gaia_cli.steward.issuehygiene.closure import ActionRefused, closureAction, planClosures
from gaia_cli.steward.issuehygiene.executor import PILOT_SPECS, authorizePilotAction, gateClosure, pilotEvidenceProblems
from gaia_cli.steward.issuehygiene.reconcile import reconcile
from gaia_cli.steward.issuehygiene.registryindex import buildRegistryIndex
from gaia_cli.steward.issuehygiene.sensor import observedDigest
from scripts import steward_issue_pilot_actions as emitter
from scripts.steward_issue_close import EXIT_OK, EXIT_REFUSED, main as closeMain
from tests.steward.issuehygiene.e_fakes import censusOf as censusOfDocument, makeCheckout
from tests.steward.issuehygiene.test_b5_closure_guard import Forge, receiptsOf
from tests.steward.issuehygiene.test_b_closure import liveOf
from tests.steward.issuehygiene.test_b_reconcile import BLOB, NOW, censusOf, childRow, policyFor, skill, umbrellaRow

REPO_ROOT = Path(__file__).resolve().parents[3]
REPO = "gaia-research/gaia-skill-tree"
PILOT = "test-pilot-exact"
RECEIPT = ".gaia/steward/issue-hygiene/receipts/pilot-exact.jsonl"
SECOND = "https://github.com/obra/superpowers/blob/main/skills/second-skill/SKILL.md"
THIRD = "https://github.com/obra/superpowers/blob/main/skills/third-skill/SKILL.md"
OWNER = ["--steward-owner", "Owner Name", "--worker", "Worker Name"]


def withEvidence(document: dict) -> dict:
    """The collector telemetry a real census carries beyond the fixture: open/closed completeness and the closed walk."""
    document = json.loads(json.dumps(document))
    document["completeness"]["open"] = {"complete": True}
    document["completeness"]["closed"] = {"complete": True}
    document["closedHistory"] = {
        "provider": "gh-api", "refusal": None, "pagination": {"pagesFetched": 4, "reason": None},
        "count": {"value": 733, "verified": True, "checked": True}, "baseline": {"problem": None, "state": "restored"},
    }
    return document


def build(tmp_path: Path, *, record: str | None = "approved", maxClosures: int = 2, evidence: bool = True,
          umbrellaLabels=("upstream:release",)):
    rows = [umbrellaRow(20, "obra/superpowers", "v7.0.0", labels=umbrellaLabels),
            childRow(10, "obra/writing-skills", BLOB), childRow(11, "obra/second-skill", SECOND),
            childRow(12, "obra/third-skill", THIRD)]
    document = censusOf(rows).document
    if evidence:
        document = withEvidence(document)
    root = makeCheckout(tmp_path, census=document, policy={"writesEnabled": False}, named={
        "obra/writing-skills": skill("obra/writing-skills", github=BLOB),
        "obra/second-skill": skill("obra/second-skill", github=SECOND),
        "obra/third-skill": skill("obra/third-skill", github=THIRD)})
    shutil.copy(REPO_ROOT / AUTHORITY_PATH, root / AUTHORITY_PATH)
    manifest = reconcile(censusOfDocument(document, NOW), buildRegistryIndex(root), policyFor(), NOW)
    plans = {plan["issue"]: plan for plan in planClosures(manifest, policyFor())}
    spec = {"rules": ("A1-child-curated",), "repo": REPO, "receiptPath": RECEIPT, "maxClosures": maxClosures,
            "pairs": tuple((plans[n]["key"], n) for n in (10, 11)), "refuseOpenApprovedUmbrella": True}
    PILOT_SPECS[PILOT] = spec
    if record is not None:
        target = root / "founder/steward/decisions" / f"{PILOT}.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps({
            "schemaVersion": "steward-decision-v1", "id": PILOT, "status": "decided" if record == "approved" else "open",
            **({"resolution": "approved"} if record == "approved" else {}),
            "decision": "d", "whyItMatters": "w", "evidence": ["e"], "recommended": "r", "alternative": "a",
            "unblocks": "u", "links": ["l"]}), encoding="utf-8")
    digest = observedDigest(manifest)
    actions = {n: closureAction(plans[n], RECEIPT, digest, REPO) for n in (10, 11, 12)}
    return root, document, actions


@pytest.fixture(autouse=True)
def cleanSpec():
    yield
    PILOT_SPECS.pop(PILOT, None)


def live(document: dict, **labelsOf) -> Forge:
    return Forge({row["number"]: liveOf(row) for row in document["issues"]})


def run(root: Path, action: dict, forge: Forge, *extra: str, pilot: str | None = PILOT) -> int:
    path = root / "action.json"
    path.write_text(json.dumps(action, sort_keys=True), encoding="utf-8")
    argv = ["--root", str(root), "--action", str(path), "--repo", REPO, "--run-id", "pilot-exact", *OWNER, *extra]
    if pilot:
        argv += ["--pilot-decision", pilot]
    return closeMain(argv, forgeFactory=lambda name, secret: forge)


def closes(forge: Forge) -> list[int]:
    return [call[1] for call in forge.writes() if call[0] == "close"]


def test_an_open_record_is_a_pending_authorization_and_closes_nothing(tmp_path, capsys):
    root, document, actions = build(tmp_path, record="open")
    forge = live(document)
    assert run(root, actions[10], forge) == EXIT_REFUSED
    assert "not a decided, approved record" in capsys.readouterr().err
    assert forge.writes() == [] and not (root / RECEIPT).exists()


def test_a_missing_record_closes_nothing(tmp_path, capsys):
    root, document, actions = build(tmp_path, record=None)
    forge = live(document)
    assert run(root, actions[10], forge) == EXIT_REFUSED
    assert forge.writes() == []
    capsys.readouterr()


def test_the_approved_pilot_closes_its_exact_issue_without_touching_policy(tmp_path, capsys):
    root, document, actions = build(tmp_path)
    policyBefore = (root / "founder/steward/POLICY.yaml").read_bytes()
    forge = live(document)
    assert run(root, actions[10], forge) == EXIT_OK, capsys.readouterr()
    assert closes(forge) == [10]
    assert (root / "founder/steward/POLICY.yaml").read_bytes() == policyBefore, "writesEnabled is never flipped"
    receipt = [r for r in receiptsOf(root / RECEIPT) if r["outcome"] == "closed"][0]
    assert receipt["pilotDecision"] == PILOT and receipt["stewardOwner"] == "Owner Name"
    shared = executor._sharedPilotBudgetPath(root, PILOT)
    assert shared.is_file() and PILOT in shared.read_text(), "the budget is mirrored where every checkout can see it"


def test_without_a_pilot_the_global_switch_still_refuses(tmp_path, capsys):
    root, document, actions = build(tmp_path)
    forge = live(document)
    assert run(root, actions[10], forge, pilot=None) == EXIT_REFUSED
    assert "writesEnabled is false" in capsys.readouterr().err and forge.writes() == []


def test_another_proven_eligible_issue_is_refused_whatever_the_cap_says(tmp_path, capsys):
    """#12 is proven A1 and the cap (2) has room, but it is not one of the pilot's exact pairs."""
    root, document, actions = build(tmp_path)
    forge = live(document)
    assert run(root, actions[12], forge) == EXIT_REFUSED
    assert "is not one of the 2 issues pilot" in capsys.readouterr().err
    assert forge.writes() == []


def test_a_rule_or_repository_outside_the_spec_is_refused():
    spec = PILOT_SPECS.setdefault(PILOT, {"rules": ("A1-child-curated",), "repo": REPO, "pairs": (("k", 1),)})
    base = {"key": "k", "issue": 1, "ruleId": "A1-child-curated", "repo": REPO}
    authorizePilotAction(base, PILOT)
    for bad in ({"ruleId": "A2-umbrella-synced"}, {"repo": "someone/else"}, {"issue": 2}, {"key": "other"}):
        with pytest.raises(ActionRefused) as raised:
            authorizePilotAction({**base, **bad}, PILOT)
        assert raised.value.code == "pilot-unauthorized"
    assert spec


def test_the_receipts_file_is_pinned(tmp_path, capsys):
    root, document, actions = build(tmp_path)
    forge = live(document)
    other = dict(actions[10], receiptPath=".gaia/steward/issue-hygiene/receipts/shared.jsonl")
    assert run(root, other, forge) == EXIT_REFUSED
    assert "requires receiptPath" in capsys.readouterr().err and forge.writes() == []


def test_the_pilot_budget_survives_a_fresh_receipts_store_and_checkout_copy(tmp_path, capsys):
    root, document, actions = build(tmp_path, maxClosures=1)
    forge = live(document)
    assert run(root, actions[10], forge) == EXIT_OK
    capsys.readouterr()
    shutil.rmtree(root / ".gaia/steward/issue-hygiene/receipts")   # a new checkout starts with no local receipts
    assert run(root, actions[11], forge) == EXIT_REFUSED
    assert "pilot cap (1) already exhausted" in capsys.readouterr().err
    assert closes(forge) == [10]


def test_a_closure_that_could_refire_the_approve_workflow_is_refused_before_any_write(tmp_path, capsys):
    root, document, actions = build(tmp_path, umbrellaLabels=("upstream:release", "upstream:approved"))
    forge = live(document)
    assert run(root, actions[10], forge) == EXIT_REFUSED
    assert "re-fire upstream-approve.yml" in capsys.readouterr().err
    assert forge.writes() == [] and not (root / RECEIPT).exists(), "no reservation, so no pilot budget was spent"


def test_an_unreadable_umbrella_is_a_refusal_not_a_pass(tmp_path, capsys):
    root, document, actions = build(tmp_path)
    forge = live(document)
    forge.failures[("get", 20)] = RuntimeError("503")
    assert run(root, actions[10], forge) == EXIT_REFUSED
    assert "could not be read for the downstream check" in capsys.readouterr().err and forge.writes() == []


@pytest.mark.parametrize("breakIt,reason", [
    (lambda d: d.pop("closedHistory"), "closed-history-telemetry-absent"),
    (lambda d: d["closedHistory"]["count"].update(verified=False), "closed-count-not-verified"),
    (lambda d: d["closedHistory"].update(refusal={"why": "x"}), "closed-history-refused"),
    (lambda d: d["closedHistory"]["pagination"].update(reason="short-page"), "closed-history-pagination-incomplete"),
    (lambda d: d["closedHistory"]["baseline"].update(problem="unreadable"), "closed-baseline-problem"),
    (lambda d: d["closedUmbrellas"].update(complete=False), "closed-umbrella-history-incomplete"),
    (lambda d: d["completeness"].pop("closed"), "completeness-closed-not-complete"),
])
def test_incomplete_collector_or_closed_history_evidence_is_refused(tmp_path, capsys, breakIt, reason):
    root, document, actions = build(tmp_path)
    broken = json.loads(json.dumps(document))
    breakIt(broken)
    assert any(reason in problem for problem in pilotEvidenceProblems(broken)), pilotEvidenceProblems(broken)
    (root / ".gaia/steward/inputs/github-issues.json").write_text(json.dumps(broken), encoding="utf-8")
    forge = live(document)
    assert run(root, actions[10], forge) == EXIT_REFUSED
    assert forge.writes() == []
    capsys.readouterr()
    assert pilotEvidenceProblems(document) == []


# --- emitter: exclusive, atomic batches that never delete -------------------------------------------------------------


def emit(root: Path, *issues: int, pilot: str | None = PILOT, receipts: str = "pilot-exact.jsonl") -> int:
    argv = ["--root", str(root), "--repo", REPO, "--receipts", receipts]
    for number in issues:
        argv += ["--issue", str(number)]
    if pilot:
        argv += ["--pilot-decision", pilot]
    return emitter.main(argv)


def test_the_emitter_writes_one_new_batch_and_never_reuses_or_deletes(tmp_path, capsys):
    root, _document, _actions = build(tmp_path)
    assert emit(root, 10, 11) == 0
    first = json.loads(capsys.readouterr().out)
    batch = Path(first["batch"])
    manifest = json.loads((batch / "BATCH.json").read_text())
    assert sorted(manifest["files"]) == ["ACTION-10.json", "ACTION-11.json"] and manifest["pilotDecision"] == PILOT
    import hashlib
    for name, digest in manifest["files"].items():
        assert hashlib.sha256((batch / name).read_bytes()).hexdigest() == digest
    marker = batch / "keep.txt"
    marker.write_text("evidence", encoding="utf-8")
    assert emit(root, 10, 11) == 2, "the same census and issues name the same batch: never overwritten"
    assert "already exists" in capsys.readouterr().err and marker.read_text() == "evidence"
    assert sorted(p.name for p in batch.parent.iterdir()) == [batch.name], "no temporary directory is left behind"


def test_an_interrupted_publication_leaves_no_batch(tmp_path, capsys, monkeypatch):
    root, _document, _actions = build(tmp_path)

    def boom(src, dst):
        raise OSError("disk went away")
    monkeypatch.setattr(emitter.os, "rename", boom)
    assert emit(root, 10) == 2
    assert "could not be published atomically" in capsys.readouterr().err
    assert list((root / ".gaia/steward/pilot").iterdir()) == [], "neither a partial batch nor its temporary directory"


def test_the_emitter_refuses_issues_outside_the_pilot_and_a_foreign_receipts_file(tmp_path, capsys):
    root, _document, _actions = build(tmp_path)
    assert emit(root, 10, 12) == 2
    assert "does not authorize #12" in capsys.readouterr().err
    assert emit(root, 10, receipts="other.jsonl") == 2
    assert "writes only" in capsys.readouterr().err
    receipts = root / RECEIPT
    receipts.parent.mkdir(parents=True, exist_ok=True)
    receipts.write_text(json.dumps({"outcome": "closed", "key": "k", "issue": 9, "pilotDecision": "earlier-pilot"}) + "\n")
    assert emit(root, 10) == 2
    assert "never shares or overwrites an earlier receipts identity" in capsys.readouterr().err
    assert not (root / ".gaia/steward/pilot").exists()


def test_the_emitter_refuses_an_incomplete_history(tmp_path, capsys):
    root, document, _actions = build(tmp_path)
    document["closedHistory"]["count"]["verified"] = False
    (root / ".gaia/steward/inputs/github-issues.json").write_text(json.dumps(document), encoding="utf-8")
    assert emit(root, 10) == 2
    assert "closed-count-not-verified" in capsys.readouterr().err
    assert not (root / ".gaia/steward/pilot").exists()


def test_gate_is_inert_for_an_unknown_pilot_id(tmp_path):
    root, _document, actions = build(tmp_path)
    with pytest.raises(ActionRefused) as raised:
        gateClosure(root, actions[10], root / RECEIPT, "r", NOW, REPO, pilotDecision="not-a-pilot")
    assert raised.value.code == "pilot-unauthorized"
    assert subprocess.run(["git", "-C", str(root), "status", "--porcelain"], capture_output=True).returncode == 0
