"""Replay safety of the shared pilot ledger, hardened after an adversarial review of #2494 (stacked PR).

Exact-ID binding held everywhere; three replay gaps did not, and each has a regression test here:

* R7  the ledger remote was whatever ``origin`` (or ``GAIA_STEWARD_PILOT_REMOTE``) named, so a host pointed elsewhere kept a
      private "shared" ledger. The remote is now bound to ``github.com/<spec repo>``.
* R6  authorization was read from each host's own checkout, so revoking the record on ``main`` did not stop a host with a
      stale checkout. The record bytes must now equal ``main`` of the bound remote, fetched afresh at every gate.
* R4  ``--pilot-recover`` on one host could abandon another host's live attempt; both then closed and GitHub got two
      closing-marker comments. Recovery now refuses a young attempt, ``abandon`` refuses closed, abandoned or superseded
      attempts, and a run re-reads its attempt immediately before posting the marker and before the close.

Every closure is by a fake forge; nothing touches GitHub. Hosts are independent clones sharing one bare remote.
"""

from __future__ import annotations

import json
import subprocess
from datetime import timedelta

import pytest

from gaia_cli.steward.clock import setClock
from gaia_cli.steward.issuehygiene.closure import MARKER_PREFIX, ActionRefused
from gaia_cli.steward.issuehygiene.executor import PILOT_SPECS, pilotLedger, pilotSpecDigest, recoverPilotPair
from gaia_cli.steward.issuehygiene.pilotledger import REMOTE_ENV, githubRepoOf
from scripts.steward_issue_close import EXIT_FAILED, EXIT_OK, EXIT_REFUSED
from tests.steward.issuehygiene.test_b5_closure_guard import receiptsOf
from tests.steward.issuehygiene.test_pilot_gate_exact import (  # noqa: F401 - the two fixtures are autouse
    PILOT,
    RECEIPT,
    REPO,
    build,
    cleanSpec,
    closes,
    live,
    localRemoteIsThePilotRepo,
    publishMain,
    remoteFor,
    run,
    second,
)
from tests.steward.issuehygiene.test_b_reconcile import NOW

RECORD = f"founder/steward/decisions/{PILOT}.json"


def rewriteRecord(root, **changes) -> None:
    """Edit this checkout's copy of the pilot record (``None`` drops a field)."""
    path = root / RECORD
    data = json.loads(path.read_text(encoding="utf-8"))
    for name, value in changes.items():
        if value is None:
            data.pop(name, None)
        else:
            data[name] = value
    path.write_text(json.dumps(data), encoding="utf-8")


def ledgerEntries(root) -> list[dict]:
    ledger = pilotLedger(root, PILOT)
    return list(ledger.state(ledger.tip()).values())

REAL = "steward-issue-hygiene-pilot-b-2026-11-23"
REAL_DIGEST = "13d2099ad90cfcfad6a32762f5a1510da404cceeb75e862abe2f76e46c55ef9e"


# --- R7: the ledger remote is bound to the pilot repository ------------------------------------------------------------


@pytest.mark.parametrize("url", [
    "https://github.com/gaia-research/gaia-skill-tree",
    "https://github.com/gaia-research/gaia-skill-tree.git",
    "https://github.com/gaia-research/gaia-skill-tree/",
    "https://x-access-token:redacted@github.com/gaia-research/gaia-skill-tree.git",
    "https://GitHub.com/Gaia-Research/Gaia-Skill-Tree.git",
    "git@github.com:gaia-research/gaia-skill-tree.git",
    "ssh://git@github.com/gaia-research/gaia-skill-tree.git",
    "ssh://git@github.com:22/gaia-research/gaia-skill-tree",
])
def test_github_remote_forms_name_the_pilot_repository(url):
    assert githubRepoOf(url) == REPO


@pytest.mark.parametrize("url", [
    "https://github.com/gaia-research/gaia-skill-tree-fork.git",
    "https://github.com/someone/gaia-skill-tree.git",
    "https://gitlab.com/gaia-research/gaia-skill-tree.git",
    "https://github.com.evil.example/gaia-research/gaia-skill-tree.git",
    "https://github.com@evil.example/gaia-research/gaia-skill-tree.git",
    "http://github.com/gaia-research/gaia-skill-tree.git",
    "file:///srv/git/gaia-skill-tree.git",
    "/srv/git/gaia-skill-tree.git",
    "https://github.com/gaia-research/gaia-skill-tree/extra",
    "",
    None,
])
def test_anything_else_is_not_the_pilot_repository(url):
    assert githubRepoOf(url) != REPO


def test_a_host_whose_origin_points_elsewhere_is_refused_and_cannot_spend_a_private_cap(tmp_path, capsys):
    """Probe R7: cap 1 is spent on the shared remote; host B's origin names another remote, so its ledger would be empty."""
    rootA, docA, actionsA = build(tmp_path, maxClosures=1)
    assert run(rootA, actionsA[10], live(docA)) == EXIT_OK
    rootB, docB, actionsB = second(tmp_path, maxClosures=1)
    other = tmp_path / "other.git"
    subprocess.run(["git", "init", "--bare", "-q", "-b", "main", str(other)], check=True)
    subprocess.run(["git", "-C", str(rootB), "remote", "set-url", "origin", str(other)], check=True)
    forgeB = live(docB)
    capsys.readouterr()
    assert run(rootB, actionsB[11], forgeB) == EXIT_REFUSED
    assert "does not resolve to github.com/gaia-research/gaia-skill-tree" in capsys.readouterr().err
    assert forgeB.writes() == [] and closes(forgeB) == []


def test_a_push_url_that_points_elsewhere_is_refused(tmp_path, capsys):
    root, document, actions = build(tmp_path)
    other = tmp_path / "other.git"
    subprocess.run(["git", "init", "--bare", "-q", "-b", "main", str(other)], check=True)
    subprocess.run(["git", "-C", str(root), "remote", "set-url", "--push", "origin", str(other)], check=True)
    forge = live(document)
    assert run(root, actions[10], forge) == EXIT_REFUSED
    assert "for both fetch and push" in capsys.readouterr().err and forge.writes() == []


def test_the_remote_override_must_also_name_the_pilot_repository(tmp_path, capsys, monkeypatch):
    root, document, actions = build(tmp_path)
    other = tmp_path / "other.git"
    subprocess.run(["git", "init", "--bare", "-q", "-b", "main", str(other)], check=True)
    subprocess.run(["git", "-C", str(root), "remote", "add", "mirror", str(other)], check=True)
    monkeypatch.setenv(REMOTE_ENV, "mirror")
    forge = live(document)
    assert run(root, actions[10], forge) == EXIT_REFUSED
    assert "remote 'mirror' does not resolve" in capsys.readouterr().err and forge.writes() == []
    monkeypatch.setenv(REMOTE_ENV, "no-such-remote")
    with pytest.raises(ActionRefused) as raised:
        pilotLedger(root, PILOT)
    assert raised.value.code == "pilot-ledger-remote"


def test_without_the_test_stand_in_a_local_remote_is_never_the_pilot_repository(tmp_path, monkeypatch):
    from gaia_cli.steward.issuehygiene import pilotledger

    root, _document, _actions = build(tmp_path)
    monkeypatch.setattr(pilotledger, "githubRepoOf", githubRepoOf)       # the real check, no stand-in
    with pytest.raises(ActionRefused) as raised:
        pilotLedger(root, PILOT)
    assert raised.value.code == "pilot-ledger-remote"


# --- R6: approval is the founder-merged record on main, fetched afresh -------------------------------------------------


def test_revoking_the_record_on_main_stops_a_host_whose_checkout_still_says_approved(tmp_path, capsys):
    """Probe R6: host B sees the revocation and it lands on main; host A's stale checkout still says approved."""
    rootA, docA, actionsA = build(tmp_path)
    rootB, _docB, actionsB = second(tmp_path)
    rewriteRecord(rootB, status="open", resolution=None)
    publishMain(tmp_path, rootB, RECORD)                          # the revocation is merged
    forgeB = live(docA)
    assert run(rootB, actionsB[11], forgeB) == EXIT_REFUSED
    forgeA = live(docA)
    capsys.readouterr()
    assert run(rootA, actionsA[11], forgeA) == EXIT_REFUSED      # A (stale) no longer closes
    assert "differs from main of github.com/gaia-research/gaia-skill-tree" in capsys.readouterr().err
    assert forgeA.writes() == [] and forgeB.writes() == [] and not (rootA / RECEIPT).exists()
    assert ledgerEntries(rootA) == [], "nothing was reserved"


def test_an_approval_that_exists_only_in_the_checkout_authorizes_nothing(tmp_path, capsys):
    """An approved record on a branch (or a local edit) is not the founder-merged record: main still says open."""
    root, document, actions = build(tmp_path, record="open")      # main carries the open record
    from gaia_cli.steward.issuehygiene.executor import pilotSpecDigest as digestOf
    rewriteRecord(root, status="decided", resolution="approved",
                  evidence=["e", f"pilot-spec-sha256: {digestOf(PILOT)}"])
    forge = live(document)
    assert run(root, actions[10], forge) == EXIT_REFUSED
    assert "differs from main" in capsys.readouterr().err and forge.writes() == []


def test_a_record_missing_from_main_authorizes_nothing(tmp_path, capsys):
    root, document, actions = build(tmp_path)
    subprocess.run(["git", "-C", str(remoteFor(tmp_path)), "update-ref", "-d", "refs/heads/main"], check=True)
    forge = live(document)
    assert run(root, actions[10], forge) == EXIT_REFUSED
    assert forge.writes() == []
    capsys.readouterr()
    publishMain(tmp_path, root, "founder/steward/decisions/steward-issue-closure-authority.json")   # main without the pilot record
    assert run(root, actions[10], forge) == EXIT_REFUSED
    assert "is not on main of github.com/gaia-research/gaia-skill-tree" in capsys.readouterr().err
    assert forge.writes() == []


def test_a_main_that_cannot_be_fetched_is_a_refusal(tmp_path, capsys):
    root, document, actions = build(tmp_path)
    remote = remoteFor(tmp_path)
    remote.rename(tmp_path / "unreachable.git")                    # the bound URL no longer answers
    forge = live(document)
    assert run(root, actions[10], forge) == EXIT_REFUSED
    out = capsys.readouterr()
    assert "pilot-authority-unverified" in out.out and forge.writes() == []


def test_a_revocation_merged_mid_closure_stops_it_before_the_close(tmp_path, capsys):
    """The published record is re-checked immediately before the close, after our marker comment exists."""
    root, document, actions = build(tmp_path)
    rootB, _docB, _actionsB = second(tmp_path)
    forge = live(document)
    real = forge.addComment

    def revokeAfterComment(number, body):
        url = real(number, body)
        rewriteRecord(rootB, status="open", resolution=None)
        publishMain(tmp_path, rootB, RECORD)
        return url
    forge.addComment = revokeAfterComment
    assert run(root, actions[10], forge) != EXIT_OK
    capsys.readouterr()
    assert closes(forge) == [], "the close was never sent"
    failed = [r for r in receiptsOf(root / RECEIPT) if r["outcome"] == "failed"]
    assert failed and "differs from main" in failed[0]["failure"]


def test_a_revocation_merged_before_the_marker_stops_it_before_any_github_write(tmp_path, capsys, monkeypatch):
    """The published record is re-checked immediately before the marker comment too: a revocation merged to main between
    the reservation and the marker stops the item with nothing posted to GitHub (not only before the close)."""
    from gaia_cli.steward.issuehygiene import closure as closureModule

    root, document, actions = build(tmp_path)
    rootB, _docB, _actionsB = second(tmp_path)
    forge = live(document)
    real = closureModule.closerIdentity
    seen: dict = {}

    def revokeThenIdentify(target):                                # after the reservation, before the marker
        if not seen:
            seen["attempts"] = [entry["attempts"] for entry in ledgerEntries(root)]
            rewriteRecord(rootB, status="open", resolution=None)
            publishMain(tmp_path, rootB, RECORD)                  # the revocation is merged inside the window
        return real(target)
    monkeypatch.setattr(closureModule, "closerIdentity", revokeThenIdentify)
    assert run(root, actions[10], forge) == EXIT_FAILED
    capsys.readouterr()
    assert seen == {"attempts": [[1]]}, "the revocation landed after the reservation"
    assert forge.writes() == [], "no marker, no close"
    assert forge.issues[10]["state"] == "open"
    outcomes = [r for r in receiptsOf(root / RECEIPT) if r["outcome"] != "reserved"]
    assert [r["outcome"] for r in outcomes] == ["failed"] and "differs from main" in outcomes[0]["failure"]
    [entry] = ledgerEntries(root)
    assert not entry["closed"] and entry["attempts"] == [1] and entry["abandoned"] == []


def test_a_record_changed_during_the_pilot_refuses_the_next_reservation(tmp_path, capsys):
    root, document, actions = build(tmp_path)
    forge = live(document)
    assert run(root, actions[10], forge) == EXIT_OK
    [entry] = ledgerEntries(root)
    stamped = entry["recordSha256"]
    import hashlib
    assert stamped == hashlib.sha256((root / RECORD).read_bytes()).hexdigest(), "the reservation names its approval"
    data = json.loads((root / RECORD).read_text(encoding="utf-8"))
    rewriteRecord(root, evidence=data["evidence"] + ["amended after the first closure"])
    publishMain(tmp_path, root, RECORD)                           # re-approved with different bytes, on main
    capsys.readouterr()
    assert run(root, actions[11], forge) == EXIT_REFUSED
    assert "approval record changed during this pilot" in capsys.readouterr().err
    assert closes(forge) == [10]
    assert len(ledgerEntries(root)) == 1, "no second reservation"


def test_an_earlier_reservation_without_a_record_digest_refuses_with_its_own_reason(tmp_path, capsys):
    """A reservation written before record stamping cannot be compared with today's approval: refuse, and say so."""
    from gaia_cli.steward.issuehygiene.pilotledger import PAIRS, canonical, pairHash

    root, document, actions = build(tmp_path)
    key10 = actions[10]["key"]
    unstamped = canonical({"schemaVersion": "steward-pilot-reservation-v1", "decision": PILOT, "key": key10, "issue": 10,
                           "attempt": 1, "runId": "x", "reservedAt": "2026-10-21T19:30:00Z", "host": "h"})
    pilotLedger(root, PILOT).append(lambda found: ({f"{PAIRS}/{pairHash(key10, 10)}/reserved-1.json": unstamped}, None),
                                    "a reservation from before record stamping")
    forge = live(document)
    capsys.readouterr()
    assert run(root, actions[11], forge) == EXIT_REFUSED
    out = capsys.readouterr()
    assert "predates record stamping" in out.err and "approval record changed" not in out.err
    assert "only clearing the pilot ledger ref with founder approval lifts this" in out.err
    assert "recover it" not in out.err, "recovery never stamps a digest, so it cannot lift this refusal"
    assert json.loads(out.out.strip().splitlines()[-1])["reason"] == "pilot-unauthorized"
    assert forge.writes() == []
    assert [entry["key"] for entry in ledgerEntries(root)] == [key10], "no reservation for #11"


# --- R4: an in-flight attempt is never abandoned under a live run, and an abandoned one never writes ---------------------


@pytest.fixture
def twoMachines(tmp_path, monkeypatch):
    """Per-host user lock directories, so the two hosts are not serialized by one machine's flock (as on real hosts)."""
    from gaia_cli.steward.issuehygiene import closure as closureModule

    host = {"name": "a"}
    monkeypatch.setattr(closureModule, "userLockDir", lambda: tmp_path / f"locks-{host['name']}")
    return host


def markersOn(forge, key: str, issue: int) -> list[dict]:
    return [c for c in forge.comments.get(issue, []) if f"{MARKER_PREFIX}{key}:" in c["body"]]


def test_a_concurrent_recover_refuses_a_fresh_reservation_and_only_one_marker_is_posted(tmp_path, capsys, twoMachines):
    """Probe R4: host A reserved and is posting its marker; host B runs --pilot-recover and then the same closure."""
    rootA, docA, actionsA = build(tmp_path)
    rootB, _docB, actionsB = second(tmp_path)
    forge = live(docA)                                             # one GitHub, two hosts
    key = actionsA[10]["key"]
    real = forge.addComment
    seen: dict = {}

    def raceThenComment(number, body):
        if not seen:
            twoMachines["name"] = "b"
            with pytest.raises(ActionRefused) as raised:
                recoverPilotPair(rootB, PILOT, key, 10, forge)
            seen["recover"] = raised.value.code
            seen["runB"] = run(rootB, actionsB[10], forge)
            twoMachines["name"] = "a"
        return real(number, body)
    forge.addComment = raceThenComment
    assert run(rootA, actionsA[10], forge) == EXIT_OK
    capsys.readouterr()
    assert seen == {"recover": "pilot-attempt-in-flight", "runB": EXIT_REFUSED}
    assert len(markersOn(forge, key, 10)) == 1 and closes(forge) == [10]
    [entry] = ledgerEntries(rootA)
    assert entry["closed"] and entry["attempts"] == [1] and entry["abandoned"] == []
    assert not (rootB / RECEIPT).exists(), "host B wrote nothing, not even a reservation"


def test_an_attempt_abandoned_while_in_flight_never_posts_its_marker(tmp_path, capsys, monkeypatch, twoMachines):
    """A hung run's attempt is old enough to abandon; when the run wakes it re-reads the ledger and writes nothing."""
    from gaia_cli.steward.issuehygiene import closure as closureModule

    rootA, docA, actionsA = build(tmp_path)
    rootB, _docB, actionsB = second(tmp_path)
    forge = live(docA)
    key = actionsA[10]["key"]
    real = closureModule.closerIdentity
    seen: dict = {}

    def hangThenIdentify(target):                                  # after A's reservation, before its marker
        if not seen:
            twoMachines["name"] = "b"
            setClock(lambda: NOW + timedelta(minutes=31))          # A has been stuck for 31 minutes
            seen["recover"] = recoverPilotPair(rootB, PILOT, key, 10, forge)["resolution"]
            twoMachines["name"] = "a"
        return real(target)
    monkeypatch.setattr(closureModule, "closerIdentity", hangThenIdentify)
    assert run(rootA, actionsA[10], forge) != EXIT_OK
    capsys.readouterr()
    assert seen == {"recover": "abandoned"}
    assert forge.writes() == [], "no marker, no close"
    failed = [r for r in receiptsOf(rootA / RECEIPT) if r["outcome"] == "failed"]
    assert failed and "abandoned by a recovery" in failed[0]["failure"]
    twoMachines["name"] = "b"
    assert run(rootB, actionsB[10], forge) == EXIT_OK, "the abandoned pair retries on another host with the same slot"
    assert len(markersOn(forge, key, 10)) == 1 and closes(forge) == [10]
    [entry] = ledgerEntries(rootA)
    assert entry["closed"] and entry["attempts"] == [1, 2] and entry["abandoned"] == [1]


def test_an_attempt_abandoned_after_its_marker_is_never_closed(tmp_path, capsys):
    root, document, actions = build(tmp_path)
    rootB, _docB, _actionsB = second(tmp_path)
    forge = live(document)
    key = actions[10]["key"]
    real = forge.addComment

    def abandonAfterComment(number, body):
        url = real(number, body)
        pilotLedger(rootB, PILOT).abandon(key, 10, 1, {"state": "open", "marker": False})   # another host, straight to the ledger
        return url
    forge.addComment = abandonAfterComment
    assert run(root, actions[10], forge) != EXIT_OK
    capsys.readouterr()
    assert closes(forge) == [], "the close was never sent"
    failed = [r for r in receiptsOf(root / RECEIPT) if r["outcome"] == "failed"]
    assert failed and "abandoned by a recovery" in failed[0]["failure"]


def test_recovery_still_refuses_a_reservation_from_the_future(tmp_path, capsys):
    root, document, actions = build(tmp_path)
    ledger = pilotLedger(root, PILOT)
    ledger.reserve(actions[10]["key"], 10, "r", 2, recordSha256="0" * 64)
    setClock(lambda: NOW - timedelta(hours=2))                     # this host's clock is behind the reserving host's
    with pytest.raises(ActionRefused) as raised:
        recoverPilotPair(root, PILOT, actions[10]["key"], 10, live(document))
    assert raised.value.code == "pilot-attempt-in-flight"


def test_the_recover_command_reports_an_in_flight_attempt_as_a_refusal(tmp_path, capsys):
    from scripts.steward_issue_close import main as closeMain

    root, document, actions = build(tmp_path)
    pilotLedger(root, PILOT).reserve(actions[10]["key"], 10, "r", 2, recordSha256="0" * 64)
    path = root / "action.json"
    path.write_text(json.dumps(actions[10]), encoding="utf-8")
    forge = live(document)
    assert closeMain(["--root", str(root), "--action", str(path), "--repo", REPO, "--pilot-decision", PILOT, "--pilot-recover"],
                     forgeFactory=lambda name, secret: forge) == EXIT_REFUSED
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1])["reason"] == "pilot-attempt-in-flight"
    assert forge.writes() == [] and ledgerEntries(root)[0]["abandoned"] == []


def test_abandon_refuses_a_closed_pair_an_abandoned_attempt_and_a_superseded_one(tmp_path):
    from gaia_cli.steward.issuehygiene.pilotledger import PAIRS, canonical, pairHash

    root, _document, actions = build(tmp_path)
    ledger = pilotLedger(root, PILOT)
    key10, key11 = actions[10]["key"], actions[11]["key"]
    assert ledger.reserve(key10, 10, "r", 2, recordSha256="0" * 64) == 1
    ledger.abandon(key10, 10, 1, {"why": "test"})
    with pytest.raises(ActionRefused, match="already abandoned"):
        ledger.abandon(key10, 10, 1, {"why": "again"})
    assert ledger.reserve(key10, 10, "r", 2, recordSha256="0" * 64) == 2
    ledger.close(key10, 10, {"outcome": "closed"})
    with pytest.raises(ActionRefused, match="is closed in the shared pilot ledger"):
        ledger.abandon(key10, 10, 2, {"why": "after close"})
    assert ledger.reserve(key11, 11, "r", 2, recordSha256="0" * 64) == 1
    later = canonical({"schemaVersion": "steward-pilot-reservation-v1", "decision": PILOT, "key": key11, "issue": 11,
                       "attempt": 2, "runId": "x", "reservedAt": "2026-10-21T19:30:00Z", "host": "h", "recordSha256": "0" * 64})
    ledger.append(lambda found: ({f"{PAIRS}/{pairHash(key11, 11)}/reserved-2.json": later}, None), "inconsistent on purpose")
    with pytest.raises(ActionRefused, match="not the latest attempt"):
        ledger.abandon(key11, 11, 1, {"why": "superseded"})
    with pytest.raises(ActionRefused) as raised:
        ledger.requireCurrentAttempt(key11, 11, 1)
    assert raised.value.code == "pilot-attempt-superseded"
    ledger.requireCurrentAttempt(key11, 11, 2)                     # the latest, unresolved attempt is live


def test_attempts_are_ordered_by_number_so_recovery_takes_attempt_10_not_attempt_2(tmp_path):
    """``ls-tree`` lists ``reserved-10`` before ``reserved-2``; state, admit and recovery must use the attempt number."""
    from gaia_cli.steward.issuehygiene.pilotledger import PAIRS, canonical, pairHash

    root, document, actions = build(tmp_path)
    ledger = pilotLedger(root, PILOT)
    key = actions[10]["key"]
    assert ledger.reserve(key, 10, "r", 2, recordSha256="0" * 64) == 1
    ledger.abandon(key, 10, 1, {"why": "test"})

    from gaia_cli.steward.issuehygiene.executor import stateEventsBaseline

    def reservation(number: int) -> bytes:
        return canonical({"schemaVersion": "steward-pilot-reservation-v1", "decision": PILOT, "key": key, "issue": 10,
                          "attempt": number, "runId": "x", "reservedAt": "2026-10-21T19:30:00Z", "host": "h",
                          "recordSha256": "0" * 64, "stateEventsBaseline": stateEventsBaseline([]),
                          "stateReason": "completed"})
    folder = f"{PAIRS}/{pairHash(key, 10)}"
    ledger.append(lambda found: ({f"{folder}/reserved-2.json": reservation(2), f"{folder}/reserved-10.json": reservation(10)},
                                 None), "attempts 2 and 10, inconsistent on purpose")
    [entry] = ledgerEntries(root)
    assert entry["attempts"] == [1, 2, 10] and entry["abandoned"] == [1]
    with pytest.raises(ActionRefused, match=r"unresolved attempt \(10\)"):
        ledger.check(key, 10, 2)
    setClock(lambda: NOW + timedelta(minutes=31))
    assert recoverPilotPair(root, PILOT, key, 10, live(document)) == {"resolution": "abandoned", "attempt": 10}
    [entry] = ledgerEntries(root)
    assert entry["abandoned"] == [1, 10]


# --- R3 (residual, documented): the marker is the backstop when the ledger ref is deleted ------------------------------


def test_a_deleted_ledger_ref_still_meets_the_closing_marker_backstop(tmp_path, capsys):
    """Deleting ``steward/evidence-pilot-<id>`` alone does not re-open a closed pair: the closing marker on the reopened issue
    refuses. On GitHub the ``steward/evidence-*`` ruleset forbids that deletion (founder decision S2); this test simulates it
    on a local bare remote, where no ruleset applies, to keep the marker backstop honest."""
    rootA, docA, actionsA = build(tmp_path)
    forge = live(docA)
    assert run(rootA, actionsA[10], forge) == EXIT_OK
    ledgerRef = f"refs/heads/steward/evidence-pilot-{PILOT}"
    subprocess.run(["git", "-C", str(remoteFor(tmp_path)), "rev-parse", "--verify", "--quiet", ledgerRef], check=True)
    subprocess.run(["git", "-C", str(remoteFor(tmp_path)), "update-ref", "-d", ledgerRef], check=True)
    forge.issues[10]["state"] = "open"                             # reopened; our marker comment stays on the issue
    rootB, _docB, actionsB = second(tmp_path)
    before = list(forge.writes())
    capsys.readouterr()
    assert run(rootB, actionsB[10], forge) == EXIT_REFUSED
    assert "already carries a closing marker" in capsys.readouterr().err
    assert forge.writes() == before


def test_the_ledger_ref_is_inside_the_protected_evidence_namespace(tmp_path):
    """S2 (founder, 2026-11-23): the pilot ledger lives under ``steward/evidence-*``, the namespace the append-only ruleset
    covers and ``check_steward_evidence_protection.py`` proves by containment, so it can be neither deleted nor rewritten."""
    from scripts.check_steward_evidence_protection import NAMESPACE_ROOTS, NAMESPACES, globMatch

    for decision in (PILOT, REAL):
        ref = "refs/heads/steward/evidence-pilot-" + decision
        assert any(globMatch(namespace, ref) for namespace in NAMESPACES), ref
        assert any(ref.startswith(root) for root in NAMESPACE_ROOTS), ref
    rootA, _docA, _actionsA = build(tmp_path)
    assert pilotLedger(rootA, PILOT).ref == f"steward/evidence-pilot-{PILOT}"


# --- pilot exit semantics: the stop signal is the exit code ------------------------------------------------------------


def test_a_pilot_stale_skip_exits_non_zero(tmp_path, capsys):
    from scripts.steward_issue_close import EXIT_PILOT_STOP

    root, document, actions = build(tmp_path)
    forge = live(document)
    forge.issues[10]["title"] = forge.issues[10]["title"] + " (edited)"     # the live issue drifted from the census
    assert run(root, actions[10], forge) == EXIT_PILOT_STOP
    out = capsys.readouterr()
    assert json.loads(out.out.strip().splitlines()[-1])["outcome"] == "stale-skip"
    assert "is not closed; stop the pilot here" in out.err and forge.writes() == []


def test_a_pilot_already_closed_exits_non_zero_and_only_closed_is_zero(tmp_path, capsys):
    from scripts.steward_issue_close import EXIT_PILOT_STOP

    root, document, actions = build(tmp_path)
    forge = live(document)
    forge.issues[10]["state"] = "closed"                                    # someone else closed it first
    assert run(root, actions[10], forge) == EXIT_PILOT_STOP
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1])["outcome"] == "already-closed"
    forge11 = live(document)
    assert run(root, actions[11], forge11) == EXIT_OK and closes(forge11) == [11]
    capsys.readouterr()


def test_without_a_pilot_a_stale_skip_still_exits_zero(tmp_path, capsys):
    from tests.steward.issuehygiene.test_pilot_gate_exact import OWNER, PilotForge
    from tests.steward.issuehygiene.test_b_closure import liveOf
    from scripts.steward_issue_close import main as closeMain

    root, document, actions = build(tmp_path)
    from tests.steward.issuehygiene.e_fakes import editPolicy
    editPolicy(root, {"writesEnabled": True})
    forge = PilotForge({row["number"]: liveOf(row) for row in document["issues"]})
    forge.issues[10]["title"] = forge.issues[10]["title"] + " (edited)"
    path = root / "general.json"
    path.write_text(json.dumps(dict(actions[10], receiptPath=".gaia/steward/issue-hygiene/receipts/general.jsonl")),
                    encoding="utf-8")
    code = closeMain(["--root", str(root), "--action", str(path), "--repo", REPO, "--run-id", "general", *OWNER],
                     forgeFactory=lambda name, secret: forge)
    assert code == EXIT_OK, capsys.readouterr()
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1])["outcome"] == "stale-skip"


# --- the founder-reviewed scope is untouched ---------------------------------------------------------------------------


def test_the_reviewed_spec_and_its_approved_record_are_unchanged():
    from tests.steward.issuehygiene.test_pilot_gate_exact import REPO_ROOT

    assert pilotSpecDigest(REAL) == REAL_DIGEST, "PILOT_SPECS changed: the founder record no longer names this scope"
    assert PILOT_SPECS[REAL]["repo"] == REPO
    record = json.loads((REPO_ROOT / "founder/steward/decisions" / f"{REAL}.json").read_text(encoding="utf-8"))
    assert record["status"] == "decided" and record["resolution"] == "approved"     # founder decision S3=A, 2026-11-23
    assert f"pilot-spec-sha256: {REAL_DIGEST}" in record["evidence"]


# --- /code-review round 1 (founder decisions X1/S1): recovery after the marker, record drift, URL, replay exit ----------


def recover(root, action, forge) -> int:
    from scripts.steward_issue_close import main as closeMain
    from tests.steward.issuehygiene.test_pilot_gate_exact import OWNER

    path = root / "action.json"
    path.write_text(json.dumps(action, sort_keys=True), encoding="utf-8")
    return closeMain(["--root", str(root), "--action", str(path), "--repo", REPO, "--run-id", "pilot-exact", *OWNER,
                      "--pilot-decision", PILOT, "--pilot-recover"], forgeFactory=lambda name, secret: forge)


def closingMarkers(forge, issue: int) -> list[dict]:
    return [row for row in forge.comments.get(issue, []) if MARKER_PREFIX in row["body"]]


class UmbrellaBlipAfterMarker:
    """Mixin: the first umbrella read AFTER our marker is posted fails transiently (a 503), as the second live check runs."""

    def getIssue(self, number):
        if number == 20 and self.comments.get(10) and not getattr(self, "tripped", False):
            self.tripped = True
            raise RuntimeError("503 from GitHub")
        return super().getIssue(number)


def test_a_transient_failure_after_the_marker_is_resumed_under_the_same_attempt(tmp_path, capsys):
    """Finding 1: the second live check runs after the marker. A transient read failure there used to strand the pair (a
    retry refused on the marker, recovery refused 'open with marker'). Recovery now resumes the SAME attempt: every check
    again, the existing marker reused, one close."""
    from tests.steward.issuehygiene.test_pilot_gate_exact import PilotForge
    from tests.steward.issuehygiene.test_b_closure import liveOf

    root, document, actions = build(tmp_path)
    forge = type("Blip", (UmbrellaBlipAfterMarker, PilotForge), {})({row["number"]: liveOf(row) for row in document["issues"]})
    assert run(root, actions[10], forge) == EXIT_FAILED
    assert closes(forge) == [] and len(closingMarkers(forge, 10)) == 1 and forge.issues[10]["state"] == "open"
    capsys.readouterr()
    assert run(root, actions[10], forge) == EXIT_REFUSED, "a fresh run still refuses: the attempt is unresolved"
    capsys.readouterr()
    assert recover(root, actions[10], forge) == EXIT_OK
    outcome = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert outcome["outcome"] == "closed" and outcome["pilotDecision"] == PILOT
    assert closes(forge) == [10] and len(closingMarkers(forge, 10)) == 1, "no second marker, exactly one close"
    entry = ledgerEntries(root)[0]
    assert entry["closed"] and entry["attempts"] == [1] and entry["abandoned"] == [], "the same attempt, no second slot"
    assert run(root, actions[10], forge) == EXIT_REFUSED                       # and now it is a replay
    assert "pilot-replay" in capsys.readouterr().out


def test_a_crash_after_the_marker_is_resumed_only_from_the_checkout_that_reserved_it(tmp_path, capsys):
    from tests.steward.issuehygiene.test_b5_closure_guard import SimulatedCrash
    from tests.steward.issuehygiene.test_pilot_gate_exact import PilotForge
    from tests.steward.issuehygiene.test_b_closure import liveOf

    rootA, docA, actionsA = build(tmp_path)
    forge = PilotForge({row["number"]: liveOf(row) for row in docA["issues"]}, crashAfter={("addComment", 10)})
    with pytest.raises(SimulatedCrash):
        run(rootA, actionsA[10], forge)
    rootB, _docB, actionsB = second(tmp_path)
    before = list(forge.writes())
    capsys.readouterr()
    assert recover(rootB, actionsB[10], forge) == EXIT_REFUSED, "another host holds neither the reservation nor the baseline"
    assert "pilot-ambiguous" in capsys.readouterr().out and forge.writes() == before
    assert recover(rootA, actionsA[10], forge) == EXIT_OK
    assert closes(forge) == [10] and len(closingMarkers(forge, 10)) == 1


def test_a_marker_from_another_closure_decision_is_never_resumed(tmp_path, capsys):
    from tests.steward.issuehygiene.test_b5_closure_guard import SimulatedCrash
    from tests.steward.issuehygiene.test_pilot_gate_exact import PilotForge
    from tests.steward.issuehygiene.test_b_closure import liveOf

    root, document, actions = build(tmp_path)
    forge = PilotForge({row["number"]: liveOf(row) for row in document["issues"]}, crashAfter={("addComment", 10)})
    with pytest.raises(SimulatedCrash):
        run(root, actions[10], forge)
    sha8 = actions[10]["closureSha8"]
    marker = closingMarkers(forge, 10)[0]
    marker["body"] = marker["body"].replace(f":{sha8} -->", ":0badc0de -->")    # an older or foreign decision's marker
    before = list(forge.writes())
    with pytest.raises(ActionRefused) as raised:
        recoverPilotPair(root, PILOT, actions[10]["key"], 10, forge)
    assert raised.value.code == "pilot-ambiguous"
    capsys.readouterr()
    assert recover(root, actions[10], forge) == EXIT_REFUSED and forge.writes() == before
    marker["author"] = "someone-else"                                            # and a foreign author with OUR marker
    marker["body"] = marker["body"].replace(":0badc0de -->", f":{sha8} -->")
    with pytest.raises(ActionRefused):
        recoverPilotPair(root, PILOT, actions[10]["key"], 10, forge)


def test_a_record_changed_after_the_reservation_stops_before_the_close(tmp_path, capsys):
    """Finding 2: the record's bytes are re-proven equal to main before the marker and the close; they must also still be
    the bytes the attempt was reserved under. Here main itself changes (still approved, still the same digest line)."""
    from tests.steward.issuehygiene.test_pilot_gate_exact import PilotForge
    from tests.steward.issuehygiene.test_b_closure import liveOf

    root, document, actions = build(tmp_path)

    class Amended(PilotForge):
        def addComment(self, number, body):
            url = super().addComment(number, body)
            rewriteRecord(root, recommended="amended after the reservation")
            publishMain(tmp_path, root, RECORD)
            return url

    forge = Amended({row["number"]: liveOf(row) for row in document["issues"]})
    assert run(root, actions[10], forge) == EXIT_FAILED
    assert closes(forge) == []
    assert "approval record changed after attempt 1" in json.dumps(receiptsOf(root / RECEIPT)[-1])


def test_the_live_issue_url_must_equal_the_pilot_issue_url():
    """Finding 3: equality after dropping a fragment and a trailing slash, never a substring."""
    from gaia_cli.steward.issuehygiene.executor import pilotLiveProblem

    class Tiny:
        repo = REPO

        def __init__(self, url):
            self.url = url

        def getIssue(self, number):
            return {"number": number, "htmlUrl": self.url, "labels": [], "body": "", "state": "open"}

        def listComments(self, number):
            return []

    plan = {"issue": 1926, "key": "upstream-candidate:garrytan/gbrain:ask-user", "closureSha8": "0" * 8}
    base = f"https://github.com/{REPO}/issues/1926"
    for good in (base, base + "/", base + "#issuecomment-1", base.upper()):
        assert pilotLiveProblem(plan, Tiny(good), REAL) is None, good
    for bad in (base + "0", f"https://github.com/{REPO}/issues/19260", f"https://evil.example/x/{base}",
                f"https://github.com/{REPO}-fork/issues/1926"):
        assert "is not in" in pilotLiveProblem(plan, Tiny(bad), REAL), bad


def test_a_replayed_receipt_never_exits_zero_under_a_pilot(tmp_path, capsys):
    """Finding 4: a repeat of a ledger-closed pair is refused first (exit 2, pilot-replay); a replay of this checkout's own
    receipt that reaches the report exits 4 under a pilot, even though the recorded outcome is closed."""
    from scripts.steward_issue_close import EXIT_PILOT_STOP, printRecorded

    root, document, actions = build(tmp_path)
    forge = live(document)
    assert run(root, actions[10], forge) == EXIT_OK
    capsys.readouterr()
    assert run(root, actions[10], forge) == EXIT_REFUSED
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1])["reason"] == "pilot-replay"
    closed = [entry for entry in receiptsOf(root / RECEIPT) if entry.get("outcome") == "closed"][-1]
    assert printRecorded(closed, 10, REPO, actions[10], pilotDecision=PILOT, replayed=True) == EXIT_PILOT_STOP
    assert printRecorded(closed, 10, REPO, actions[10], replayed=True) == EXIT_OK      # unchanged without a pilot


def test_recovery_stamps_its_observation_with_the_steward_clock(tmp_path, monkeypatch, capsys):
    """Finding 5: the recovered closed receipt uses the Steward clock, like every other ledger time."""
    from gaia_cli.steward.issuehygiene import closure as closureModule
    from gaia_cli.steward.issuehygiene import executor as executorModule
    from gaia_cli.steward.issuehygiene.closure import isoTime
    from gaia_cli.steward.issuehygiene.pilotledger import pairHash

    root, document, actions = build(tmp_path)
    forge = live(document)

    def lost(*a, **k):
        raise ActionRefused("ledger unreachable", code="pilot-ledger")
    with monkeypatch.context() as patched:
        patched.setattr(closureModule, "recordPilotReceipt", lost, raising=False)
        patched.setattr(executorModule, "recordPilotReceipt", lost)
        assert run(root, actions[10], forge) == EXIT_OK
    pinned = NOW + timedelta(minutes=7)
    setClock(lambda: pinned)
    assert recoverPilotPair(root, PILOT, actions[10]["key"], 10, forge)["resolution"] == "closed"
    ledger = pilotLedger(root, PILOT)
    raw = ledger.store.readFile(ledger.tip(), f"pairs/{pairHash(actions[10]['key'], 10)}/closed.json", limit=65536)
    assert json.loads(raw)["receipt"]["observedAt"] == isoTime(pinned)


# --- /code-review round 2: reopened issues, stranded-reservation budget, recovered-close marker, resume reporting --------


def crashedAfterMarker(tmp_path, issue=10, **kw):
    """A run that posted its marker on *issue* and died before the close: no terminal receipt, an unresolved attempt."""
    from tests.steward.issuehygiene.e_fakes import SimulatedCrash
    from tests.steward.issuehygiene.test_b_closure import liveOf
    from tests.steward.issuehygiene.test_pilot_gate_exact import PilotForge

    root, document, actions = build(tmp_path, **kw)
    forge = PilotForge({row["number"]: liveOf(row) for row in document["issues"]}, crashAfter={("addComment", issue)})
    return root, document, actions, forge, SimulatedCrash


def test_a_resume_never_recloses_an_issue_a_person_reopened(tmp_path, capsys):
    """Round 2 finding 1: crash after our close but before its receipt and ledger write, then a person reopens the issue
    without commenting. It looks like a stranded attempt (open, our marker only); the close/reopen history refuses it."""
    from tests.steward.issuehygiene.e_fakes import SimulatedCrash
    from tests.steward.issuehygiene.test_b_closure import liveOf
    from tests.steward.issuehygiene.test_pilot_gate_exact import PilotForge

    class CrashAfterClose(PilotForge):
        def closeIssue(self, number, stateReason, duplicateOf=None):
            super().closeIssue(number, stateReason, duplicateOf)
            raise SimulatedCrash(f"closeIssue #{number}")

    root, document, actions = build(tmp_path)
    forge = CrashAfterClose({row["number"]: liveOf(row) for row in document["issues"]})
    with pytest.raises(SimulatedCrash):
        run(root, actions[10], forge)
    assert closes(forge) == [10] and ledgerEntries(root)[0]["closed"] is False
    forge.reopen(10)
    before = list(forge.writes())
    with pytest.raises(ActionRefused) as raised:
        recoverPilotPair(root, PILOT, actions[10]["key"], 10, forge)
    assert raised.value.code == "pilot-ambiguous" and "reopened" in str(raised.value)
    capsys.readouterr()
    assert recover(root, actions[10], forge) == EXIT_REFUSED
    assert forge.writes() == before and forge.issues[10]["state"] == "open", "never closed again"
    assert ledgerEntries(root)[0]["closed"] is False


def test_a_resume_refuses_when_the_close_history_cannot_be_read(tmp_path, capsys):
    root, document, actions, forge, crash = crashedAfterMarker(tmp_path)
    with pytest.raises(crash):
        run(root, actions[10], forge)

    def unreadable(number):
        raise RuntimeError("502 from GitHub")
    forge.listStateEvents = unreadable
    with pytest.raises(ActionRefused) as raised:
        recoverPilotPair(root, PILOT, actions[10]["key"], 10, forge)
    assert raised.value.code == "pilot-ambiguous" and "could not be read" in str(raised.value)
    from gaia_cli.steward.issuehygiene.executor import readStateEvents

    class Bare:
        pass
    with pytest.raises(ActionRefused, match="cannot read"):
        readStateEvents(Bare(), 10)


def test_the_last_pair_of_a_three_pair_pilot_recovers_from_a_crash_after_its_marker(tmp_path, capsys):
    """Round 2 finding 2: the stranded reservation of the pair being resumed is replaced, not counted on top of the earlier
    closures; with cap 3 and two closures done, the third pair still resumes (run cap and hourly budget)."""
    root, document, actions, forge, crash = crashedAfterMarker(tmp_path, issue=12, maxClosures=3, issues=(10, 11, 12))
    assert run(root, actions[10], forge) == EXIT_OK
    assert run(root, actions[11], forge) == EXIT_OK
    with pytest.raises(crash):
        run(root, actions[12], forge)
    capsys.readouterr()
    assert recover(root, actions[12], forge) == EXIT_OK, capsys.readouterr().err
    assert closes(forge) == [10, 11, 12] and len(closingMarkers(forge, 12)) == 1
    assert all(entry["closed"] for entry in ledgerEntries(root)) and len(ledgerEntries(root)) == 3


def test_recovery_never_records_a_close_from_a_foreign_marker(tmp_path, capsys):
    """Round 2 finding 3: closed by a person, with a marker that is not this attempt's own (foreign author, or another
    closure decision), is never written to the permanent ledger as the pilot's closure."""
    root, document, actions, forge, crash = crashedAfterMarker(tmp_path)
    with pytest.raises(crash):
        run(root, actions[10], forge)
    marker = closingMarkers(forge, 10)[0]
    marker["author"] = "someone-else"
    forge.issues[10]["state"] = "closed"                                     # a person closed it
    with pytest.raises(ActionRefused) as raised:
        recoverPilotPair(root, PILOT, actions[10]["key"], 10, forge)
    assert raised.value.code == "pilot-ambiguous" and ledgerEntries(root)[0]["closed"] is False
    marker["author"] = forge.login
    marker["body"] = marker["body"].replace(f":{actions[10]['closureSha8']} -->", ":0badc0de -->")
    with pytest.raises(ActionRefused):
        recoverPilotPair(root, PILOT, actions[10]["key"], 10, forge)
    assert ledgerEntries(root)[0]["closed"] is False
    marker["body"] = marker["body"].replace(":0badc0de -->", f":{actions[10]['closureSha8']} -->")
    forge.issues[10]["state"] = "open"                                       # (the manual close above left no event)
    forge.closeIssue(10, actions[10]["stateReason"])                         # our closer closes it: one close event
    assert recoverPilotPair(root, PILOT, actions[10]["key"], 10, forge)["resolution"] == "closed"   # our own: recorded


def test_a_resume_that_finds_the_pair_done_is_refused_like_already_recorded(tmp_path, capsys, monkeypatch):
    """Round 2 finding 5: one answer for 'already done' on the resume path: refused, exit 2, reason already-recorded."""
    import scripts.steward_issue_close as closeScript

    root, document, actions, forge, crash = crashedAfterMarker(tmp_path)
    with pytest.raises(crash):
        run(root, actions[10], forge)
    monkeypatch.setattr(closeScript, "executeClosure",
                        lambda plan, *a, **k: {"key": plan["key"], "issue": plan["issue"], "outcome": "resumed-done"})
    capsys.readouterr()
    assert recover(root, actions[10], forge) == EXIT_REFUSED
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1])["reason"] == "already-recorded"


# --- /code-review round 3 (final): recovery reads GitHub's own close/reopen history, by position; recovery authority ----


class CrashAfterCloseMixin:
    def closeIssue(self, number, stateReason, duplicateOf=None):
        from tests.steward.issuehygiene.e_fakes import SimulatedCrash

        super().closeIssue(number, stateReason, duplicateOf)
        if getattr(self, "crashOnClose", True):
            self.crashOnClose = False
            raise SimulatedCrash(f"closeIssue #{number}")


def crashedAfterClose(tmp_path):
    """Our close went through, then the run died before its receipt and its ledger write: an unresolved attempt."""
    from tests.steward.issuehygiene.e_fakes import SimulatedCrash
    from tests.steward.issuehygiene.test_b_closure import liveOf
    from tests.steward.issuehygiene.test_pilot_gate_exact import PilotForge

    root, document, actions = build(tmp_path)
    forge = type("CrashAfterClose", (CrashAfterCloseMixin, PilotForge), {})(
        {row["number"]: liveOf(row) for row in document["issues"]})
    with pytest.raises(SimulatedCrash):
        run(root, actions[10], forge)
    assert closes(forge) == [10] and ledgerEntries(root)[0]["closed"] is False
    return root, document, actions, forge


def test_abandon_refuses_an_issue_closed_and_reopened_since_the_reservation(tmp_path, capsys):
    """Round 3 finding 1: close, crash, a person reopens AND our comment is deleted: open and unmarked, like an attempt that
    never wrote. The history since the reservation shows the close, so the attempt is never abandoned for a second close."""
    root, document, actions, forge = crashedAfterClose(tmp_path)
    forge.reopen(10)
    forge.comments[10] = []                                                  # the bot comment was deleted
    setClock(lambda: NOW + timedelta(minutes=31))
    with pytest.raises(ActionRefused) as raised:
        recoverPilotPair(root, PILOT, actions[10]["key"], 10, forge)
    assert raised.value.code == "pilot-ambiguous" and "not proof that nothing was closed" in str(raised.value)
    [entry] = ledgerEntries(root)
    assert entry["abandoned"] == [] and not entry["closed"]
    capsys.readouterr()
    assert run(root, actions[10], forge) == EXIT_REFUSED and closes(forge) == [10], "no second close"


def test_abandon_refuses_when_the_history_cannot_be_read(tmp_path):
    root, document, actions, forge, crash = crashedAfterMarker(tmp_path)
    with pytest.raises(crash):
        run(root, actions[10], forge)
    forge.comments[10] = []                                                  # open, unmarked
    setClock(lambda: NOW + timedelta(minutes=31))

    def unreadable(number):
        raise RuntimeError("502 from GitHub")
    forge.listStateEvents = unreadable
    with pytest.raises(ActionRefused) as raised:
        recoverPilotPair(root, PILOT, actions[10]["key"], 10, forge)
    assert raised.value.code == "pilot-ambiguous" and ledgerEntries(root)[0]["abandoned"] == []


def test_a_recovered_close_must_be_exactly_our_closers_close_with_the_planned_reason(tmp_path):
    """Round 3 finding 2: closed with our marker is recorded only when, since the reservation, the history holds exactly one
    close by the closer identity and the live state reason is the planned one."""
    root, document, actions, forge, crash = crashedAfterMarker(tmp_path)
    with pytest.raises(crash):
        run(root, actions[10], forge)
    key, reason = actions[10]["key"], actions[10]["stateReason"]
    events = forge.stateEvents().setdefault(10, [])

    forge.issues[10].update(state="closed", stateReason=reason)              # a person closed it (our marker is on it)
    events.append({"event": "closed", "createdAt": "2026-10-21T19:40:00Z", "actor": "a-person"})
    with pytest.raises(ActionRefused, match="not exactly one close by"):
        recoverPilotPair(root, PILOT, key, 10, forge)

    events[-1]["actor"] = forge.login                                        # our closer, but another reason
    forge.issues[10]["stateReason"] = "not_planned"
    with pytest.raises(ActionRefused, match="not as the planned"):
        recoverPilotPair(root, PILOT, key, 10, forge)

    forge.issues[10]["stateReason"] = reason                                 # close, reopen, close: more than one event
    events.extend([{"event": "reopened", "createdAt": "2026-10-21T19:41:00Z", "actor": "a-person"},
                   {"event": "closed", "createdAt": "2026-10-21T19:42:00Z", "actor": forge.login}])
    with pytest.raises(ActionRefused, match="not exactly one close by"):
        recoverPilotPair(root, PILOT, key, 10, forge)
    assert ledgerEntries(root)[0]["closed"] is False

    del events[-2:]                                                          # exactly our close, the planned reason
    assert recoverPilotPair(root, PILOT, key, 10, forge)["resolution"] == "closed"


def test_the_history_check_is_positional_not_clock_based(tmp_path):
    """Round 3 finding 3: a reopen stamped long before the reservation (a host clock far ahead of GitHub's) still refuses,
    and so does a history whose recorded part changed."""
    root, document, actions, forge, crash = crashedAfterMarker(tmp_path)
    with pytest.raises(crash):
        run(root, actions[10], forge)
    key = actions[10]["key"]
    events = forge.stateEvents().setdefault(10, [])
    events.extend([{"event": "closed", "createdAt": "2020-01-01T00:00:00Z", "actor": "a-person"},
                   {"event": "reopened", "createdAt": "2020-01-01T00:01:00Z", "actor": "a-person"}])
    with pytest.raises(ActionRefused, match="after attempt 1 was reserved"):
        recoverPilotPair(root, PILOT, key, 10, forge)
    del events[:]
    assert recoverPilotPair(root, PILOT, key, 10, forge)["resolution"] == "resume"


def test_a_rewritten_history_prefix_refuses(tmp_path):
    from tests.steward.issuehygiene.test_b_closure import liveOf
    from tests.steward.issuehygiene.test_pilot_gate_exact import PilotForge
    from tests.steward.issuehygiene.e_fakes import SimulatedCrash

    root, document, actions = build(tmp_path)
    forge = PilotForge({row["number"]: liveOf(row) for row in document["issues"]}, crashAfter={("addComment", 10)})
    forge.stateEvents()[10] = [{"event": "closed", "createdAt": "2025-01-01T00:00:00Z", "actor": "x"},
                               {"event": "reopened", "createdAt": "2025-01-02T00:00:00Z", "actor": "x"}]
    with pytest.raises(SimulatedCrash):
        run(root, actions[10], forge)                                        # the baseline holds those two events
    assert recoverPilotPair(root, PILOT, actions[10]["key"], 10, forge)["resolution"] == "resume"
    forge.stateEvents()[10][0]["actor"] = "someone-else"                    # the recorded part no longer matches
    with pytest.raises(ActionRefused, match="no longer matches the reservation's baseline"):
        recoverPilotPair(root, PILOT, actions[10]["key"], 10, forge)


def test_recover_reports_a_blocked_forge_as_blocked(tmp_path, capsys):
    """Round 3 finding 5: no token (or auth, rate, transport) during --pilot-recover is exit 3, never a traceback."""
    from gaia_cli.steward.issuehygiene.closure import ForgeBlockedError
    from scripts.steward_issue_close import EXIT_BLOCKED, main as closeMain

    root, document, actions = build(tmp_path)
    path = root / "action.json"
    path.write_text(json.dumps(actions[10]), encoding="utf-8")

    def blocked(name, secret):
        raise ForgeBlockedError("no-token: set GH_TOKEN or GITHUB_TOKEN")
    assert closeMain(["--root", str(root), "--action", str(path), "--repo", REPO, "--pilot-decision", PILOT,
                      "--pilot-recover"], forgeFactory=blocked) == EXIT_BLOCKED
    assert "blocked: no-token" in capsys.readouterr().err


def test_an_already_closed_outcome_is_never_mirrored_into_the_permanent_ledger(tmp_path, capsys):
    """Round 3 finding 6: an issue already closed when the run read it is not the pilot's closure; the attempt stays
    unresolved, and recovery refuses it unless the history shows our closer's close."""
    from gaia_cli.steward.issuehygiene.executor import recordPilotReceipt
    from scripts.steward_issue_close import EXIT_PILOT_STOP

    root, document, actions = build(tmp_path)
    forge = live(document)
    real = forge.getIssue

    def closedByAPerson(number):                         # closed by a person between the live check and the executor read
        if number == 10 and any(call == ("get", 20) for call in forge.calls) and forge.issues[10]["state"] == "open":
            forge.issues[10].update(state="closed", stateReason="completed")
            forge.stateEvents().setdefault(10, []).append(
                {"event": "closed", "createdAt": "2026-10-21T19:40:00Z", "actor": "a-person"})
        return real(number)
    forge.getIssue = closedByAPerson
    assert run(root, actions[10], forge) == EXIT_PILOT_STOP
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1])["outcome"] == "already-closed"
    [entry] = ledgerEntries(root)
    assert entry["closed"] is False and closes(forge) == []
    with pytest.raises(ActionRefused):
        recoverPilotPair(root, PILOT, actions[10]["key"], 10, forge)        # no marker, a person's close
    recordPilotReceipt(root, PILOT, REPO, {"outcome": "already-closed", "key": actions[10]["key"], "issue": 10})
    assert ledgerEntries(root)[0]["closed"] is False


def test_recovery_needs_the_pilot_authority_before_any_ledger_write(tmp_path):
    """Round 3 finding 7: a revoked record on main, a stale checkout copy, or a pair outside the spec refuses recovery."""
    root, document, actions, forge, crash = crashedAfterMarker(tmp_path)
    with pytest.raises(crash):
        run(root, actions[10], forge)
    key = actions[10]["key"]
    with pytest.raises(ActionRefused) as outside:
        recoverPilotPair(root, PILOT, actions[12]["key"], 12, forge)
    assert outside.value.code == "pilot-unauthorized"
    rewriteRecord(root, recommended="edited only in this checkout")          # stale / unmerged copy
    with pytest.raises(ActionRefused) as stale:
        recoverPilotPair(root, PILOT, key, 10, forge)
    assert stale.value.code == "pilot-unauthorized"
    rewriteRecord(root, status="open", resolution=None, recommended="r")     # revoked, and merged to main
    publishMain(tmp_path, root, RECORD)
    with pytest.raises(ActionRefused) as revoked:
        recoverPilotPair(root, PILOT, key, 10, forge)
    assert revoked.value.code == "pilot-unauthorized"
    [entry] = ledgerEntries(root)
    assert not entry["closed"] and entry["abandoned"] == []
