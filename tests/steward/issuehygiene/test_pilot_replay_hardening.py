"""Replay safety of the shared pilot ledger, hardened after an adversarial review of #2494 (stacked PR).

Exact-ID binding held everywhere; three replay gaps did not, and each has a regression test here:

* R7  the ledger remote was whatever ``origin`` (or ``GAIA_STEWARD_PILOT_REMOTE``) named, so a host pointed elsewhere kept a
      private "shared" ledger. The remote is now bound to ``github.com/<spec repo>``.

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
from tests.steward.issuehygiene.test_pilot_gate_exact import (  # noqa: F401 - the two fixtures are autouse
    PILOT,
    REPO,
    build,
    cleanSpec,
    closes,
    live,
    localRemoteIsThePilotRepo,
    run,
    second,
)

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


# --- the founder-reviewed scope is untouched ---------------------------------------------------------------------------


def test_the_reviewed_spec_and_its_open_record_are_unchanged():
    from tests.steward.issuehygiene.test_pilot_gate_exact import REPO_ROOT

    assert pilotSpecDigest(REAL) == REAL_DIGEST, "PILOT_SPECS changed: the founder record no longer names this scope"
    assert PILOT_SPECS[REAL]["repo"] == REPO
    record = json.loads((REPO_ROOT / "founder/steward/decisions" / f"{REAL}.json").read_text(encoding="utf-8"))
    assert record["status"] == "open" and "resolution" not in record
    assert f"pilot-spec-sha256: {REAL_DIGEST}" in record["evidence"]
