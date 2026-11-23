"""Replay safety of the shared pilot ledger, hardened after an adversarial review of #2494 (stacked PR).

Exact-ID binding held everywhere; three replay gaps did not, and each has a regression test here:

* R7  the ledger remote was whatever ``origin`` (or ``GAIA_STEWARD_PILOT_REMOTE``) named, so a host pointed elsewhere kept a
      private "shared" ledger. The remote is now bound to ``github.com/<spec repo>``.
* R6  authorization was read from each host's own checkout, so revoking the record on ``main`` did not stop a host with a
      stale checkout. The record bytes must now equal ``main`` of the bound remote, fetched afresh at every gate.

Every closure is by a fake forge; nothing touches GitHub. Hosts are independent clones sharing one bare remote.
"""

from __future__ import annotations

import json
import subprocess

import pytest

from gaia_cli.steward.issuehygiene.closure import ActionRefused
from gaia_cli.steward.issuehygiene.executor import PILOT_SPECS, pilotLedger, pilotSpecDigest
from gaia_cli.steward.issuehygiene.pilotledger import REMOTE_ENV, githubRepoOf
from scripts.steward_issue_close import EXIT_OK, EXIT_REFUSED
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


# --- the founder-reviewed scope is untouched ---------------------------------------------------------------------------


def test_the_reviewed_spec_and_its_open_record_are_unchanged():
    from tests.steward.issuehygiene.test_pilot_gate_exact import REPO_ROOT

    assert pilotSpecDigest(REAL) == REAL_DIGEST, "PILOT_SPECS changed: the founder record no longer names this scope"
    assert PILOT_SPECS[REAL]["repo"] == REPO
    record = json.loads((REPO_ROOT / "founder/steward/decisions" / f"{REAL}.json").read_text(encoding="utf-8"))
    assert record["status"] == "open" and "resolution" not in record
    assert f"pilot-spec-sha256: {REAL_DIGEST}" in record["evidence"]
