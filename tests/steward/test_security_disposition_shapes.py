"""#2854: the disposition checker applies the consumer's own record and receipt checks."""
from __future__ import annotations

import json
import re
from pathlib import Path

from gaia_cli.steward import credentialDispositions as records
from scripts import steward_credential_disposition as helper
from scripts.check_security_dispositions import checkShapes, recordShapeProblem
from tests.steward.test_credential_dispositions import _live, _receipt, _record, _repo, _targets
from tests.steward.test_sensors_security import _github_token

ROOT = Path(__file__).resolve().parents[2]
GUIDE = ROOT / "founder/steward/routines/credential-review.md"


def _drafted(tmp_path: Path) -> tuple[Path, Path]:
    root = _repo(tmp_path, f"k = '{_github_token()}'\n")
    assert helper.main(["draft", _live(root).debt_id, "--root", str(root), "--write"]) == 0
    (written,) = list((root / records.RECORDDIR).glob("*.json"))
    return root, written


def _fill(written: Path, **fields) -> None:
    body = json.loads(written.read_text(encoding="utf-8"))
    body.update({
        "policy": "D2",
        "disposition": "synthetic-fixture",
        "evidence": "Runtime-assembled positive-test value, never issued by any provider.",
        "author": "builder-agent",
        **fields,
    })
    written.write_text(json.dumps(body, indent=2), encoding="utf-8")


def test_unknown_disposition_fails_the_checker_and_names_the_allowed_slugs(tmp_path):
    root, written = _drafted(tmp_path)
    _fill(written, disposition="synthetic-test-fixture")
    (problem,) = checkShapes(root)
    assert problem.startswith(f"{records.RECORDDIR}/{written.name}: disposition must be one of: ")
    assert all(slug in problem for slug in records.DISPOSITIONS)
    assert "synthetic-test-fixture" not in problem  # names the rule, never echoes the value


def test_unknown_policy_names_the_allowed_policies(tmp_path):
    root, written = _drafted(tmp_path)
    _fill(written, policy="D4")
    (problem,) = checkShapes(root)
    assert problem.endswith("policy must be one of: D1, D2, D3")


def test_a_filled_unstamped_draft_passes_and_an_unfilled_skeleton_does_not(tmp_path):
    root, written = _drafted(tmp_path)
    (problem,) = checkShapes(root)
    assert problem.endswith("policy must be a non-empty string")
    _fill(written)
    assert checkShapes(root) == []
    body = json.loads(written.read_text(encoding="utf-8"))
    assert all(body[key] == "" for key in ("verifiedBy", "verifiedAt", "verificationReceipt"))


def test_a_partial_stamp_is_checked_as_written(tmp_path):
    root, written = _drafted(tmp_path)
    _fill(written, verifiedBy="verifier-agent")
    (problem,) = checkShapes(root)
    assert problem.endswith("verifiedAt must be a non-empty string")


def test_a_draft_cannot_borrow_the_stand_in_stamp_to_pass_independence(tmp_path):
    root, written = _drafted(tmp_path)
    _fill(written, author="unverified-draft-check")
    (problem,) = checkShapes(root)
    assert problem.endswith("verifiedBy must be independent of author")


def test_a_stamped_record_and_its_receipt_pass_and_a_bad_receipt_fails(tmp_path):
    root = _repo(tmp_path, f"k = '{_github_token()}'\n")
    live = _live(root)
    (item, index), = _targets(root)
    body = _record(item, index, live.debt_id)
    folder = root / records.RECORDDIR
    (folder / "receipts").mkdir(parents=True)
    (folder / "record.json").write_text(json.dumps(body), encoding="utf-8")
    receipt = _receipt(body)
    (folder / "receipts" / f"{receipt['receiptId']}.json").write_text(json.dumps(receipt), encoding="utf-8")
    assert checkShapes(root) == []
    receipt["outcome"] = "rejected"
    (folder / "receipts" / f"{receipt['receiptId']}.json").write_text(json.dumps(receipt), encoding="utf-8")
    assert checkShapes(root) == [
        f"{records.RECEIPTDIR}/{receipt['receiptId']}.json: receipt does not record a verified agent.verify outcome"
    ]


def test_the_committed_tree_passes_the_consumer_shape_checks():
    assert checkShapes(ROOT) == []


def test_shape_check_matches_the_consumer_on_a_stamped_record():
    assert recordShapeProblem({"schemaVersion": records.RECORDSCHEMA}) == records.validateRecord(
        {"schemaVersion": records.RECORDSCHEMA}
    )


def test_draft_write_prints_the_fill_path_and_the_allowed_values(tmp_path, capsys):
    capsys.readouterr()
    _drafted(tmp_path)
    err = capsys.readouterr().err
    assert "by editing each file above" in err
    assert f"disposition: one of {', '.join(records.DISPOSITIONS)}" in err
    assert "builderAgentId" in err and "check_security_dispositions.py" in err


def test_the_routine_guide_lists_exactly_the_consumer_dispositions():
    text = GUIDE.read_text(encoding="utf-8")
    listing = text.split("`disposition` is one of", 1)[1].split("(the helper", 1)[0]
    assert re.findall(r"`([a-z-]+)`", listing) == list(records.DISPOSITIONS)
