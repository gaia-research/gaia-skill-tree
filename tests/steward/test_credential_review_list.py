"""FD-01: the founder's pinned list sends exact findings to Class B review and settles none of them.

Fake credentials are assembled at runtime so this file contains no credential literal.
"""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

import pytest

from gaia_cli.steward import credentialDispositions as records
from gaia_cli.steward.controller import StewardController
from gaia_cli.steward.desk import _check_record
from gaia_cli.steward.models import AuthorityClass
from gaia_cli.steward.policy import POLICY_RELATIVE_PATH
from gaia_cli.steward.routing import RoutingError, render_dispatch
from gaia_cli.steward.sensors_security import SecretScanSensor
from scripts import steward_credential_disposition as helper
from tests.steward.sensor_fixtures import commit_all
from tests.steward.test_credential_dispositions import (
    NOW, RULE, SOURCE, _decide, _decision, _github_token, _kinds, _live, _repo, _targets,
)

ROOT = Path(__file__).resolve().parents[2]
LIST = f"{records.DECISIONSDIR}/{records.REVIEWLISTID}.json"
TEXT = f"def load():\n    first = 1\n    k = '{_github_token('one')}'\n    last = 2\n    return k\n"


def rows(root: Path, rel: str = SOURCE) -> list[dict]:
    return [
        {"path": rel, "pattern": item.finding["pattern"], "fingerprint": item.finding["fingerprint"],
         "occurrence": index, "contextSha256": item.contextHash}
        for item, index in _targets(root, rel)
    ]


def publish(root: Path, monkeypatch: pytest.MonkeyPatch, findings: list[dict] | None = None, **changes) -> dict:
    """Commit a review list and pin it, as the founder-merged change does."""

    body = json.loads(_decision(records.REVIEWLISTID, **{"credentialFindings": findings or rows(root), **changes}))
    (root / LIST).write_text(json.dumps(body), encoding="utf-8")
    commit_all(root)
    monkeypatch.setattr(records, "REVIEWLISTSHA256", records.reviewListSha256(body))
    return body


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = _repo(tmp_path, TEXT)
    publish(root, monkeypatch)
    return root


def edit(root: Path, text: str, rel: str = SOURCE) -> None:
    (root / rel).write_text(text, encoding="utf-8")
    commit_all(root)


def test_a_listed_finding_is_open_class_b_and_not_settled(repo: Path) -> None:
    assert _kinds(repo) == {"credential_leak": "healthy", "credential_review": "drift"}
    review, leak = _live(repo, kind="credential_review"), _live(repo)
    assert review.observed_state["findingCount"] == 1
    assert review.observed_state["reviewList"] == LIST
    assert "decidedDisposition" not in review.observed_state and "decidedDisposition" not in leak.observed_state
    # The ledger records a move, never a recovery.
    assert leak.observed_state["reclassifiedTo"] == "credential_review"
    assert leak.observed_state["reviewDebtId"] == review.debt_id


def test_only_a_verified_disposition_settles_it(repo: Path) -> None:
    _decide(repo)
    assert _kinds(repo) == {"credential_leak": "healthy", "credential_review": "healthy"}
    assert _live(repo).observed_state["decidedDisposition"] is True


def test_unrelated_edits_elsewhere_do_not_matter(repo: Path) -> None:
    edit(repo, "import os\n\n\nOTHER = os.sep\n\n\n" + TEXT)
    assert _kinds(repo)["credential_review"] == "drift"


@pytest.mark.parametrize("change", ["token", "line", "window", "scope", "moved"])
def test_a_changed_or_moved_finding_returns_to_class_c(repo: Path, change: str) -> None:
    line = TEXT.splitlines(keepends=True)[2]
    text = {
        "token": TEXT.replace(_github_token("one"), _github_token("two")),
        "line": TEXT.replace("    k = ", "    k  = "),
        "window": TEXT.replace("first = 1", "first = 9"),
        "scope": TEXT.replace("def load()", "def loadAgain()"),
        "moved": TEXT.replace(line, "") + "\n\ndef elsewhere():\n" + line + "    return k\n",
    }[change]
    assert text != TEXT
    edit(repo, text)
    assert _kinds(repo) == {"credential_leak": "drift"}


def test_an_extra_occurrence_stays_class_c_beside_the_listed_one(repo: Path) -> None:
    edit(repo, TEXT + f"\n\ndef other():\n    return '{_github_token('one')}'\n")
    assert _kinds(repo) == {"credential_leak": "drift", "credential_review": "drift"}
    leak, review = _live(repo), _live(repo, kind="credential_review")
    assert leak.observed_state["findingCount"] == review.observed_state["findingCount"] == 1
    assert leak.observed_state["findings"][0]["line"] > review.observed_state["findings"][0]["line"]


def test_an_indistinguishable_copy_keeps_both_class_c(repo: Path) -> None:
    edit(repo, TEXT.replace(f"'{_github_token('one')}'", f"'{_github_token('one')}', '{_github_token('one')}'"))
    assert _kinds(repo) == {"credential_leak": "drift"}


def test_a_new_finding_in_a_listed_file_stays_class_c(repo: Path) -> None:
    edit(repo, TEXT + f"\n\ndef other():\n    return '{_github_token('new')}'\n")
    assert _kinds(repo) == {"credential_leak": "drift", "credential_review": "drift"}


def test_the_same_content_in_an_unlisted_file_stays_class_c(repo: Path) -> None:
    edit(repo, TEXT, "src/copy.py")
    assert _kinds(repo, "src/copy.py") == {"credential_leak": "drift"}


@pytest.mark.parametrize("change", ["added", "reworded", "open", "malformed", "duplicate", "unpinned", "untracked", "missing"])
def test_anything_but_the_approved_record_lists_nothing(repo: Path, monkeypatch: pytest.MonkeyPatch, change: str) -> None:
    body = json.loads((repo / LIST).read_text(encoding="utf-8"))
    if change == "added":
        edit(repo, TEXT, "src/copy.py")
        body["credentialFindings"] += rows(repo, "src/copy.py")
    elif change == "reworded":
        body["evidence"] = ["another ruling"]
    elif change in ("open", "malformed", "duplicate"):
        body.update({"open": {"status": "open"}, "malformed": {"unknown": 1},
                     "duplicate": {"credentialFindings": body["credentialFindings"] * 2}}[change])
        # Even a matching pin does not make an undecided or malformed record count.
        monkeypatch.setattr(records, "REVIEWLISTSHA256", records.reviewListSha256(body))
    elif change == "unpinned":
        monkeypatch.setattr(records, "REVIEWLISTSHA256", "0" * 64)
    (repo / LIST).write_text(json.dumps(body), encoding="utf-8")
    if change == "missing":
        (repo / LIST).unlink()
    commit_all(repo)
    if change == "untracked":
        (repo / LIST).rename(repo / "kept.json")
        commit_all(repo)
        (repo / "kept.json").rename(repo / LIST)
    assert _kinds(repo) == {"credential_leak": "drift"}


def test_the_list_needs_the_2283_ruling_and_survives_only_its_landing_stamp(repo: Path) -> None:
    body = json.loads((repo / LIST).read_text(encoding="utf-8"))
    (repo / LIST).write_text(json.dumps({**body, "landedIn": "a pull request"}), encoding="utf-8")
    commit_all(repo)
    assert _kinds(repo)["credential_review"] == "drift"
    ruling = f"{records.DECISIONSDIR}/{records.RULINGID}.json"
    (repo / ruling).write_text(_decision(records.RULINGID, status="open"), encoding="utf-8")
    commit_all(repo)
    assert _kinds(repo) == {"credential_leak": "drift"}


@pytest.mark.parametrize("bad", [
    [], {}, [{}], ["x"],
    [{"path": "a", "pattern": "p", "fingerprint": "0" * 12, "occurrence": 0}],
    [{"path": "a", "pattern": "p", "fingerprint": "0" * 12, "occurrence": True, "contextSha256": "0" * 64}],
    [{"path": "a", "pattern": "p", "fingerprint": "0" * 12, "occurrence": 0, "contextSha256": "0" * 64, "value": "v"}],
])
def test_the_desk_refuses_an_inexact_identity(bad) -> None:
    assert "credentialFindings" in _check_record(json.loads(_decision("x", credentialFindings=bad)))


def test_the_review_debt_is_dispatched_and_its_draft_covers_listed_findings_only(repo: Path) -> None:
    edit(repo, TEXT + f"\n\ndef other():\n    return '{_github_token('new')}'\n")
    (repo / POLICY_RELATIVE_PATH).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / POLICY_RELATIVE_PATH, repo / POLICY_RELATIVE_PATH)
    commit_all(repo)
    controller = StewardController(
        sensors=[SecretScanSensor()], clock=lambda: datetime.fromisoformat(NOW).astimezone(timezone.utc))
    debts = {item.kind: item for item in controller.scan(repo).open_debts}
    assert debts["credential_review"].authority is AuthorityClass.B
    assert debts["credential_leak"].authority is AuthorityClass.C
    assert render_dispatch(repo, debts["credential_review"].id, controller=controller).artifact.rule == RULE
    with pytest.raises(RoutingError):
        render_dispatch(repo, debts["credential_leak"].id, controller=controller)
    (draft,) = helper.draftRecords(repo, debts["credential_review"].id)
    assert draft["fingerprint"] == rows(repo)[0]["fingerprint"]
    assert draft["debtId"] == debts["credential_leak"].id


def test_the_draft_helper_works_when_every_finding_is_under_review(repo: Path) -> None:
    review = _live(repo, kind="credential_review")
    (draft,) = helper.draftRecords(repo, review.debt_id)
    assert draft["debtId"] == _live(repo).debt_id


def test_the_committed_list_is_the_pinned_ruling() -> None:
    # The founder may take the ruling back by reopening or deleting the record; it then lists nothing.
    if not (ROOT / LIST).exists():
        return
    body = json.loads((ROOT / LIST).read_text(encoding="utf-8"))
    assert _check_record({**body, "_source": LIST}) is None
    if body["status"] != "decided":
        return
    assert records.reviewListSha256(body) == records.REVIEWLISTSHA256
    assert len(body["credentialFindings"]) == 101
    assert len({item["path"] for item in body["credentialFindings"]}) == 52
    assert any("Extend reconciliation to all 52 credential-shaped findings." in item for item in body["evidence"])
