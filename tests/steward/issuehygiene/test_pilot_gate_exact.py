"""An exact-ID pilot is authorized AT THE EXECUTOR (#2494 review): by a reviewed spec plus an approved founder record, not
by the emitter, a count, or a temporary ``writesEnabled``. Every closure here is by a fake forge; nothing touches GitHub."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from gaia_cli.steward.issuehygiene.authority import DECISION_PATH as AUTHORITY_PATH
from gaia_cli.steward.issuehygiene.closure import ActionRefused, closureAction, planClosures
from gaia_cli.steward.issuehygiene.executor import (
    PILOT_SPECS,
    authorizePilotAction,
    enforcePilotReceiptPath,
    gateClosure,
    loadEffectiveHygienePolicy,
    pilotEvidenceProblems,
    pilotLedger,
    pilotSpecDigest,
    recoverPilotPair,
    validateDecisionRecordFile,
)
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
PILOT_C = "steward-issue-hygiene-pilot-c-2026-12-14"
PILOT_C_RECEIPT = ".gaia/steward/issue-hygiene/receipts/pilot-c-2026-12-14.jsonl"


def withEvidence(document: dict) -> dict:
    """The collector telemetry a real census carries beyond the fixture: open/closed completeness and the closed walk."""
    document = json.loads(json.dumps(document))
    document["completeness"]["open"] = {"complete": True}
    document["completeness"]["closed"] = {"complete": True}
    document["closedHistory"] = {
        "provider": "gh-api", "auth": "token", "refusal": None, "pagination": {"pagesFetched": 4, "reason": None},
        "count": {"value": 733, "verified": True, "checked": True}, "baseline": {"problem": None, "state": "restored"},
    }
    return document


class PilotForge(Forge):
    """The fake forge, stating the repository it targets (a pilot refuses a forge that does not). It also keeps each
    issue's close/reopen events, stamped with the Steward clock, as ``GhForge.listStateEvents`` returns them."""

    repo = REPO

    def stateEvents(self) -> dict:
        if not hasattr(self, "events"):
            self.events = {}
        return self.events

    def closeIssue(self, number, stateReason, duplicateOf=None):
        from gaia_cli.steward.clock import utcNow
        from gaia_cli.steward.issuehygiene.closure import isoTime

        super().closeIssue(number, stateReason, duplicateOf)
        self.stateEvents().setdefault(number, []).append({"event": "closed", "createdAt": isoTime(utcNow()), "actor": self.login})

    def reopen(self, number, actor="a-person"):
        """A person reopens the issue (no comment)."""
        from gaia_cli.steward.clock import utcNow
        from gaia_cli.steward.issuehygiene.closure import isoTime

        self.issues[number]["state"] = "open"
        self.issues[number]["stateReason"] = "reopened"
        self.stateEvents().setdefault(number, []).append({"event": "reopened", "createdAt": isoTime(utcNow()), "actor": actor})

    def listStateEvents(self, number):
        self.calls.append(("events", number))
        return [dict(event) for event in self.stateEvents().get(number, [])]


def remoteFor(tmp_path: Path) -> Path:
    remote = tmp_path / "remote.git"
    if not remote.exists():
        subprocess.run(["git", "init", "--bare", "-q", "-b", "main", str(remote)], check=True)
    return remote


def publishMain(tmp_path: Path, source: Path, *relPaths: str | Path) -> str:
    """Merge-to-main stand-in: commit these files, with their bytes in ``source``, on top of the shared remote's ``main`` and
    fast-forward push it. A pilot's approval is the record on ``main`` (R6), so every approved fixture publishes it."""
    import uuid

    remote = remoteFor(tmp_path)
    work = tmp_path / f"main-{uuid.uuid4().hex[:8]}"
    subprocess.run(["git", "clone", "-q", str(remote), str(work)], check=True, capture_output=True)
    for rel in relPaths:
        target = work / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((source / rel).read_bytes())
    identity = ["-c", "user.name=Founder", "-c", "user.email=founder@example.invalid", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "-C", str(work), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(work), *identity, "commit", "-q", "--allow-empty", "-m", "decide"], check=True)
    subprocess.run(["git", "-C", str(work), "push", "-q", "origin", "HEAD:refs/heads/main"], check=True, capture_output=True)
    head = subprocess.run(["git", "-C", str(work), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    shutil.rmtree(work)
    return head


def remoteHasMain(tmp_path: Path) -> bool:
    return subprocess.run(["git", "-C", str(remoteFor(tmp_path)), "rev-parse", "--verify", "-q", "refs/heads/main"],
                          capture_output=True).returncode == 0


def build(tmp_path: Path, *, record: str | None = "approved", maxClosures: int = 2, evidence: bool = True,
          umbrellaLabels=("upstream:release",), name: str = "a", digest: bool = True, issues=(10, 11)):
    rows = [umbrellaRow(20, "obra/superpowers", "v7.0.0", labels=umbrellaLabels),
            childRow(10, "obra/writing-skills", BLOB), childRow(11, "obra/second-skill", SECOND),
            childRow(12, "obra/third-skill", THIRD)]
    document = censusOf(rows).document
    if evidence:
        document = withEvidence(document)
    root = makeCheckout(tmp_path / name, census=document, policy={"writesEnabled": False}, named={
        "obra/writing-skills": skill("obra/writing-skills", github=BLOB),
        "obra/second-skill": skill("obra/second-skill", github=SECOND),
        "obra/third-skill": skill("obra/third-skill", github=THIRD)})
    shutil.copy(REPO_ROOT / AUTHORITY_PATH, root / AUTHORITY_PATH)
    subprocess.run(["git", "-C", str(root), "remote", "add", "origin", str(remoteFor(tmp_path))], check=True)
    manifest = reconcile(censusOfDocument(document, NOW), buildRegistryIndex(root), policyFor(), NOW)
    plans = {plan["issue"]: plan for plan in planClosures(manifest, policyFor())}
    spec = {"rules": ("A1-child-curated",), "repo": REPO, "receiptPath": RECEIPT, "maxClosures": maxClosures,
            "pairs": tuple((plans[n]["key"], n) for n in issues), "refuseOpenApprovedUmbrella": True}
    PILOT_SPECS[PILOT] = spec
    if record is not None:
        target = root / "founder/steward/decisions" / f"{PILOT}.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps({
            "schemaVersion": "steward-decision-v1", "id": PILOT, "status": "decided" if record == "approved" else "open",
            **({"resolution": "approved"} if record == "approved" else {}),
            "decision": "d", "whyItMatters": "w", "recommended": "r", "alternative": "a",
            "evidence": ["e"] + ([f"pilot-spec-sha256: {pilotSpecDigest(PILOT)}"] if digest else []),
            "unblocks": "u", "links": ["l"]}), encoding="utf-8")
        if not remoteHasMain(tmp_path):            # the first host's records are the founder-merged ones on main
            publishMain(tmp_path, root, AUTHORITY_PATH, f"founder/steward/decisions/{PILOT}.json")
    digest = observedDigest(manifest)
    actions = {n: closureAction(plans[n], RECEIPT, digest, REPO) for n in (10, 11, 12)}
    return root, document, actions


@pytest.fixture(autouse=True)
def cleanSpec():
    yield
    PILOT_SPECS.pop(PILOT, None)


@pytest.fixture(autouse=True)
def localRemoteIsThePilotRepo(tmp_path, monkeypatch):
    """The fixtures share a local bare remote instead of github.com. Only that exact path stands in for the pilot repository;
    every other URL goes through the real binding check (R7), which refuses it."""
    from gaia_cli.steward.issuehygiene import pilotledger

    real = pilotledger.githubRepoOf
    shared = str(tmp_path / "remote.git")
    monkeypatch.setattr(pilotledger, "githubRepoOf", lambda url: REPO if url == shared else real(url))


def live(document: dict, **labelsOf) -> Forge:
    return PilotForge({row["number"]: liveOf(row) for row in document["issues"]})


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
    ledger = pilotLedger(root, PILOT)
    state = ledger.state(ledger.tip())
    assert [(v["key"], v["issue"], v["closed"]) for v in state.values()] == [(actions[10]["key"], 10, True)], \
        "the closure is recorded on the shared remote ref, where every host can see it"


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
    (lambda d: d["closedHistory"].update(auth="anonymous"), "closed-history-not-authenticated-collection"),
    (lambda d: d["closedHistory"].update(provider="hand-written"), "closed-history-not-authenticated-collection"),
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


def test_an_interrupted_publication_leaves_no_batch_and_a_raced_destination_is_never_replaced(tmp_path, capsys, monkeypatch):
    import builtins

    root, _document, _actions = build(tmp_path)
    real = builtins.open

    def failing(path, mode="r", *a, **k):
        if str(path).endswith("BATCH.json") and "x" in mode:
            raise OSError("disk went away")
        return real(path, mode, *a, **k)
    monkeypatch.setattr(builtins, "open", failing)
    assert emit(root, 10) == 2
    monkeypatch.setattr(builtins, "open", real)
    assert "could not be written" in capsys.readouterr().err
    assert list((root / ".gaia/steward/pilot").iterdir()) == [], "no partial batch, and nothing without its manifest"
    # A concurrent writer created the (empty) destination between any check and our creation: mkdir fails, nothing is replaced.
    assert emit(root, 10) == 0
    batch = Path(json.loads(capsys.readouterr().out)["batch"])
    for child in batch.iterdir():
        child.unlink()
    assert emit(root, 10) == 2 and batch.is_dir() and list(batch.iterdir()) == [], "an empty raced directory is not replaced"
    assert "already exists" in capsys.readouterr().err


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


# --- shared, cross-host accounting; replay; scope; forge target; recovery (Terra final review of 6e1a1cac) ---------------


def second(tmp_path, **kw):
    """An independent clone ("another host"): its own checkout and receipts, sharing only the git remote."""
    return build(tmp_path, name="b", **kw)


def test_a_closed_pair_cannot_be_closed_again_from_another_host_even_after_a_reopen(tmp_path, capsys):
    rootA, docA, actionsA = build(tmp_path)
    forgeA = live(docA)
    assert run(rootA, actionsA[10], forgeA) == EXIT_OK
    capsys.readouterr()
    rootB, docB, actionsB = second(tmp_path)
    forgeB = live(docB)                       # GitHub shows #10 open again (reopened), and no marker the new host can see
    assert run(rootB, actionsB[10], forgeB) == EXIT_REFUSED
    assert "already closed in the shared pilot ledger" in capsys.readouterr().err
    assert forgeB.writes() == [] and not (rootB / RECEIPT).exists()


def test_the_pilot_cap_is_shared_by_every_host(tmp_path, capsys):
    rootA, docA, actionsA = build(tmp_path, maxClosures=1)
    assert run(rootA, actionsA[10], live(docA)) == EXIT_OK
    capsys.readouterr()
    rootB, docB, actionsB = second(tmp_path, maxClosures=1)
    forgeB = live(docB)
    assert run(rootB, actionsB[11], forgeB) == EXIT_REFUSED
    assert "pilot cap (1) already exhausted in the shared pilot ledger" in capsys.readouterr().err
    assert forgeB.writes() == []


def test_two_hosts_racing_for_the_last_slot_cannot_both_have_it(tmp_path):
    import threading

    rootA, docA, actionsA = build(tmp_path, maxClosures=1)
    rootB, _docB, actionsB = second(tmp_path, maxClosures=1)
    barrier, results = threading.Barrier(2), {}

    def take(name, root, action):
        barrier.wait()
        try:
            results[name] = pilotLedger(root, PILOT).reserve(action["key"], action["issue"], f"run-{name}", 1,
                                                             recordSha256="0" * 64)
        except ActionRefused as exc:
            results[name] = exc.code
    threads = [threading.Thread(target=take, args=("a", rootA, actionsA[10])), threading.Thread(target=take, args=("b", rootB, actionsB[11]))]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(map(str, results.values())) == ["1", "pilot-cap"], results


def test_a_reopened_pair_with_a_closing_marker_is_refused_by_the_live_check(tmp_path, capsys):
    root, document, actions = build(tmp_path)
    forge = live(document)
    from gaia_cli.steward.issuehygiene.closure import MARKER_PREFIX
    forge.comments[10] = [{"body": f"{MARKER_PREFIX}{actions[10]['key']}:deadbeef -->", "url": "u", "author": "someone"}]
    assert run(root, actions[10], forge) == EXIT_REFUSED
    assert "already carries a closing marker" in capsys.readouterr().err and forge.writes() == []


def test_an_approval_without_this_exact_scope_digest_authorizes_nothing(tmp_path, capsys):
    root, document, actions = build(tmp_path, digest=False)
    forge = live(document)
    assert run(root, actions[10], forge) == EXIT_REFUSED
    assert "exact scope digest" in capsys.readouterr().err and forge.writes() == []


def test_changing_the_reviewed_spec_after_approval_invalidates_the_approval(tmp_path, capsys):
    root, document, actions = build(tmp_path)
    PILOT_SPECS[PILOT]["maxClosures"] = 3        # a code change the founder never saw
    forge = live(document)
    assert run(root, actions[10], forge) == EXIT_REFUSED
    assert "exact scope digest" in capsys.readouterr().err and forge.writes() == []


def test_a_forge_aimed_elsewhere_is_refused_even_with_the_allowed_repo_string(tmp_path, capsys):
    from gaia_cli.steward.issuehygiene.closure import executeClosure, planClosures

    root, document, actions = build(tmp_path)
    forge = live(document)
    forge.repo = "someone/else"
    assert run(root, actions[10], forge) == EXIT_REFUSED
    assert "forge targets 'someone/else'" in capsys.readouterr().err and forge.writes() == []
    # the direct library call, which has no CLI in front of it
    manifest = reconcile(censusOfDocument(document, NOW), buildRegistryIndex(root), policyFor(), NOW)
    plan = [p for p in planClosures(manifest, policyFor()) if p["issue"] == 10][0]
    with pytest.raises(ActionRefused) as raised:
        executeClosure(plan, forge, root / RECEIPT, NOW, "r", REPO, root=root,
                       attribution={"stewardOwner": "O", "worker": "W"}, pilotDecision=PILOT)
    assert raised.value.code in ("pilot-live", "pilot-unauthorized") and forge.writes() == []
    bare = Forge({row["number"]: liveOf(row) for row in document["issues"]})   # states no target at all
    assert run(root, actions[10], bare) == EXIT_REFUSED, "a forge that states no target is refused for a pilot"
    assert bare.writes() == []


def test_a_forbidden_label_on_the_child_is_refused(tmp_path, capsys):
    root, document, actions = build(tmp_path)
    forge = live(document)
    forge.issues[10]["labels"] = ["upstream:child", "upstream:release", "upstream:rejected"]
    assert run(root, actions[10], forge) == EXIT_REFUSED
    assert "upstream:rejected" in capsys.readouterr().err and forge.writes() == []


def test_the_downstream_state_is_checked_again_immediately_before_the_close(tmp_path, capsys):
    root, document, actions = build(tmp_path)
    forge = live(document)
    real = forge.addComment

    def approveAfterComment(number, body):
        url = real(number, body)
        forge.issues[20]["labels"] = ["upstream:release", "upstream:approved"]   # the umbrella is approved mid-closure
        return url
    forge.addComment = approveAfterComment
    assert run(root, actions[10], forge) != EXIT_OK
    assert closes(forge) == [], "the close was never sent"
    failed = [r for r in receiptsOf(root / RECEIPT) if r["outcome"] == "failed"]
    assert failed and "re-fire upstream-approve.yml" in failed[0]["failure"], "refused by the second check, after our marker comment"
    capsys.readouterr()
    ledger = pilotLedger(root, PILOT)
    assert [v["closed"] for v in ledger.state(ledger.tip()).values()] == [False], "the attempt stays unresolved for recover"


class FlakyForge(PilotForge):
    """Raises on chosen getIssue call numbers, after possible remote effects (ambiguity)."""

    failOn: set = set()

    def getIssue(self, number):
        self.reads = getattr(self, "reads", 0) + 1
        if self.reads in self.failOn:
            raise RuntimeError("503 from GitHub")
        return super().getIssue(number)


def test_an_attempt_that_died_before_any_write_recovers_without_a_second_slot(tmp_path, capsys):
    root, document, actions = build(tmp_path, maxClosures=1)
    forge = FlakyForge({row["number"]: liveOf(row) for row in document["issues"]})
    forge.failOn = {4}                                  # reads: live check child, umbrella, comments?, then the executor's own read
    code = run(root, actions[10], forge)
    assert code != EXIT_OK and closes(forge) == [] and forge.writes() == []
    capsys.readouterr()
    ledger = pilotLedger(root, PILOT)
    assert any(v["attempts"] and not v["abandoned"] for v in ledger.state(ledger.tip()).values()), "the slot is held, uncertain"
    assert run(root, actions[10], live(document)) == EXIT_REFUSED, "a retry is refused while the attempt is unresolved"
    assert "unresolved attempt" in capsys.readouterr().err
    fresh = live(document)
    with pytest.raises(ActionRefused) as young:                    # R4: a fresh attempt may still be in flight elsewhere
        recoverPilotPair(root, PILOT, actions[10]["key"], 10, fresh)
    assert young.value.code == "pilot-attempt-in-flight"
    from datetime import timedelta

    from gaia_cli.steward.clock import setClock
    setClock(lambda: NOW + timedelta(minutes=31))                  # the conftest fixture restores the clock afterwards
    assert recoverPilotPair(root, PILOT, actions[10]["key"], 10, fresh)["resolution"] == "abandoned"
    assert run(root, actions[10], fresh) == EXIT_OK, "the same pair retries without needing a second slot (cap is 1)"
    assert closes(fresh) == [10]


def test_an_attempt_that_closed_but_lost_its_ledger_write_is_adopted_not_repeated(tmp_path, capsys, monkeypatch):
    root, document, actions = build(tmp_path)
    forge = live(document)
    from gaia_cli.steward.issuehygiene import closure as closureModule

    def lost(*a, **k):
        raise ActionRefused("ledger unreachable", code="pilot-ledger")
    import gaia_cli.steward.issuehygiene.executor as executorModule
    with monkeypatch.context() as patched:          # undo only these two, not the autouse remote binding
        patched.setattr(closureModule, "recordPilotReceipt", lost, raising=False)
        patched.setattr(executorModule, "recordPilotReceipt", lost)
        assert run(root, actions[10], forge) == EXIT_OK
    assert "PILOT LEDGER WRITE FAILED" in capsys.readouterr().err and closes(forge) == [10]
    path = root / "action.json"
    path.write_text(json.dumps(actions[10]), encoding="utf-8")
    assert closeMain(["--root", str(root), "--action", str(path), "--repo", REPO, "--pilot-decision", PILOT, "--pilot-recover"],
                     forgeFactory=lambda name, secret: forge) == EXIT_OK
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1])["resolution"] == "closed"
    ledger = pilotLedger(root, PILOT)
    assert [v["closed"] for v in ledger.state(ledger.tip()).values()] == [True]


def test_an_interrupted_marker_attempt_is_resumable_but_never_released(tmp_path, capsys):
    """Open with only this attempt's own marker: recovery reports ``resume`` and writes nothing itself; the slot is never
    released (no ``abandoned``). The CLI resume and its refusals are in test_pilot_replay_hardening.py."""
    from tests.steward.issuehygiene.test_b5_closure_guard import SimulatedCrash

    root, document, actions = build(tmp_path)
    forge = PilotForge({row["number"]: liveOf(row) for row in document["issues"]}, crashAfter={("addComment", 10)})
    with pytest.raises(SimulatedCrash):
        run(root, actions[10], forge)
    capsys.readouterr()
    before = list(forge.writes())
    resolved = recoverPilotPair(root, PILOT, actions[10]["key"], 10, forge)   # open, and our own marker is on it
    assert resolved == {"resolution": "resume", "attempt": 1, "closureSha8": actions[10]["closureSha8"]}
    assert forge.writes() == before
    ledger = pilotLedger(root, PILOT)
    assert any(v["attempts"] and not v["abandoned"] and not v["closed"] for v in ledger.state(ledger.tip()).values())


def test_the_committed_record_is_approved_and_names_the_committed_spec():
    real = "steward-issue-hygiene-pilot-b-2026-11-23"
    record = json.loads((REPO_ROOT / "founder/steward/decisions" / f"{real}.json").read_text())
    # Founder decision S3=A (2026-11-23): approved. It authorizes only once merged to main (R6), and only this spec.
    assert record["status"] == "decided" and record["resolution"] == "approved"
    assert f"pilot-spec-sha256: {pilotSpecDigest(real)}" in record["evidence"], "the record and the spec have drifted apart"
    spec = PILOT_SPECS[real]
    assert spec["maxClosures"] == 3 and [issue for _key, issue in spec["pairs"]] == [1926, 1929, 1930]
    assert spec["rules"] == ("A1-child-curated",)


def test_pilot_c_committed_scope_matches_the_exact_fd04_approval():
    pairs = tuple((f"upstream-candidate:garrytan/gbrain:{slug}", issue) for slug, issue in (
        ("brain-pdf", 1931), ("brain-taxonomist", 1932), ("briefing", 1933), ("chat-connectors", 1935),
        ("citation-fixer", 1936), ("cold-start", 1938), ("company-brainify", 1939), ("correction-pipeline", 1942),
        ("cron-scheduler", 1943), ("cross-modal-review", 1944),
    ))
    assert PILOT_SPECS[PILOT_C] == {
        "rules": ("A1-child-curated",), "repo": REPO, "pairs": pairs, "maxClosures": 10,
        "receiptPath": PILOT_C_RECEIPT, "refuseOpenApprovedUmbrella": True,
    }
    record = validateDecisionRecordFile(REPO_ROOT, PILOT_C)
    assert f"pilot-spec-sha256: {pilotSpecDigest(PILOT_C)}" in record["evidence"]
    assert [entry for entry in record["evidence"] if entry.startswith("#")] == [
        f"#{issue} {key}" for key, issue in pairs
    ]
    assert loadEffectiveHygienePolicy(REPO_ROOT).writesEnabled is False
    enforcePilotReceiptPath(REPO_ROOT, PILOT_C_RECEIPT, PILOT_C)
    for key, issue in pairs:
        authorizePilotAction({"key": key, "issue": issue, "ruleId": "A1-child-curated", "repo": REPO}, PILOT_C)


def test_pilot_c_refuses_substitutions_and_pilot_b_receipts():
    action = {"key": "upstream-candidate:garrytan/gbrain:brain-pdf", "issue": 1931,
              "ruleId": "A1-child-curated", "repo": REPO}
    for substitution in (
        {"issue": 1932},  # approved issue paired with a different approved key
        {"issue": 1945},  # next issue is not authorized
        {"issue": 1926, "key": "upstream-candidate:garrytan/gbrain:ask-user"},  # pilot-b authority is separate
        {"ruleId": "A2-umbrella-synced"},
        {"repo": "someone/else"},
    ):
        with pytest.raises(ActionRefused) as raised:
            authorizePilotAction({**action, **substitution}, PILOT_C)
        assert raised.value.code == "pilot-unauthorized"
    with pytest.raises(ActionRefused, match="requires receiptPath"):
        enforcePilotReceiptPath(REPO_ROOT, ".gaia/steward/issue-hygiene/receipts/pilot-b-2026-11-23.jsonl", PILOT_C)
