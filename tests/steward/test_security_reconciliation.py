"""#2283 evidence freshness is not suppression, authorization, or closure."""
from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import pytest

from scripts import steward_credential_disposition as helper
from scripts.check_security_dispositions import MATRIX, checkDispositions, checkMatrixText, checkRecords
from scripts.steward_credential_disposition import evidenceProblems, recordProblems
from gaia_cli.steward import credentialDispositions
from gaia_cli.steward.credentialDispositions import RECEIPTDIR, RECORDDIR
from gaia_cli.steward.desk import _check_record, load_decision_records
from gaia_cli.steward.sensors_security import SecretScanSensor, _SecretTally

from tests.steward.sensor_fixtures import commit_all, make_repo

ROOT = Path(__file__).resolve().parents[2]
NOW = "2026-12-26T00:00:00Z"


def matrix():
    return json.loads((ROOT / MATRIX).read_text(encoding="utf-8"))


def test_all_original_ids_groups_and_reviewed_bytes_are_preserved():
    document = matrix()
    assert checkDispositions(ROOT, document) == []
    assert Counter(row["group"] for row in document["rows"]) == {"D1": 16, "D2": 14, "D3": 9}
    assert Counter(row["status"] for row in document["rows"]) == {"harmless": 28, "fixture": 11}
    for row in document["rows"]:
        assert row["ledgerDisposition"] == "unchanged; parent-owned"
        assert row["originalAuthority"] == "C"
        if row["group"] == "D1":
            assert (ROOT / row["sourcePath"]).read_bytes() == (ROOT / row["canonicalSource"]).read_bytes()


def test_original_fingerprints_still_trigger_the_detector_not_an_allowlist():
    for row in matrix()["rows"]:
        findings = SecretScanSensor._findings(
            row["sourcePath"], (ROOT / row["sourcePath"]).read_text(encoding="utf-8"), _SecretTally()
        )
        actual = Counter((f["pattern"], f["fingerprint"]) for f in findings)
        expected = Counter((f["pattern"], f["fingerprint"]) for f in row["findings"])
        assert not (expected - actual), row["sourcePath"]


@pytest.mark.parametrize("field", ["sourcePath", "canonicalSource"])
def test_changed_reviewed_bytes_require_re_review(monkeypatch, field):
    document = matrix()
    row = next(row for row in document["rows"] if row["sourcePath"].startswith(".claude/"))
    target = ROOT / row[field]
    read = Path.read_bytes
    monkeypatch.setattr(Path, "read_bytes", lambda path: read(path) + b"\n// changed\n" if path == target else read(path))
    assert any("classification requires re-review" in item for item in checkDispositions(ROOT, document))


def test_new_credential_in_a_reviewed_file_is_not_blessed_by_the_matrix(monkeypatch):
    document = matrix()
    row = document["rows"][0]
    target = ROOT / row["sourcePath"]
    # Locally generated positive-test value; never obtained from an issuer.
    planted = "ghp" + "_" + hashlib.sha256(b"disposition-regression").hexdigest()
    changed = target.read_bytes() + f"\nvalue = '{planted}'\n".encode()
    findings = SecretScanSensor._findings(row["sourcePath"], changed.decode(), _SecretTally())
    assert any(f["pattern"] == "github-token" for f in findings)
    read = Path.read_bytes
    monkeypatch.setattr(Path, "read_bytes", lambda path: changed if path == target else read(path))
    assert any("classification requires re-review" in item for item in checkDispositions(ROOT, document))
    assert planted not in json.dumps(findings)


def test_guard_rejects_incomplete_inventory_unsafe_paths_and_missing_evidence():
    document = matrix()
    document["rows"].pop()
    document["rows"][0]["sourcePath"] = "../not-reviewed"
    document["rows"][1]["findings"] = []
    problems = checkDispositions(ROOT, document)
    assert "expected 39 unique credential finding ID strings" in problems
    assert "unsafe sourcePath" in problems
    assert any("invalid finding evidence" in item for item in problems)


def _planted() -> str:
    """Locally generated positive-test value; never obtained from an issuer."""
    return "ghp" + "_" + hashlib.sha256(b"evidence-regression").hexdigest()


def test_matrix_reason_that_quotes_a_credential_is_refused_without_echoing_it():
    document = matrix()
    document["rows"][3]["findings"][0]["reason"] = f"Fixture value {_planted()} in a test."
    (problem,) = checkDispositions(ROOT, document)
    assert f"{document['rows'][3]['debtId']}: findings[0].reason matches" in problem
    assert "github-token" in problem and _planted() not in problem


def test_checker_refuses_exactly_the_records_the_scanner_would_flag(tmp_path):
    texts = {
        "described": "A runtime header built from an environment reference; no literal value.",
        "issuer": f"The line assigns {_planted()} to a fixture.",
        "fragment": "The line reads " + "to" + "ken" + " = " + "abcdef123456" + " in a test.",
        "item": ["A synthetic value in a unit test.", f"It is {_planted()}."],
        # The scanner ignores this shape when it holds no digit, so the checker must too.
        "wordsonly": "An " + "sk-" + "a" * 45 + " run with no digit is not a finding.",
    }
    folder = tmp_path / RECORDDIR
    folder.mkdir(parents=True)
    for name, evidence in texts.items():
        (folder / f"{name}.json").write_text(json.dumps({"evidence": evidence}), encoding="utf-8")
    problems = checkRecords(tmp_path)
    refused = {name for name in texts if any(f"/{name}.json: evidence matches" in item for item in problems)}
    flagged = {
        name for name in texts
        if SecretScanSensor._findings(name, (folder / f"{name}.json").read_text(encoding="utf-8"), _SecretTally())
    }
    assert refused == flagged == {"issuer", "fragment", "item"}
    assert _planted() not in "\n".join(problems) and "abcdef123456" not in "\n".join(problems)


def test_evidence_is_checked_as_written_and_as_json_stores_it():
    def matches(text: str) -> bool:
        return bool(SecretScanSensor._findings("evidence", text, _SecretTally()))

    asWritten = "Bear" + "er\n" + "abcdefgh1234"  # the line break stops matching once JSON escapes it
    asStored = "sec" + "ret\n " + "A1" * 20  # the two sit on one line only once JSON escapes the break
    assert matches(asWritten) and not matches(json.dumps(asWritten))
    assert matches(json.dumps(asStored)) and not matches(asStored)
    assert evidenceProblems(asWritten, "evidence") and evidenceProblems(asStored, "evidence")


def test_checker_reports_an_unreadable_record_and_exits_nonzero(tmp_path):
    folder = tmp_path / RECORDDIR
    folder.mkdir(parents=True)
    (folder / "broken.json").write_text("{", encoding="utf-8")
    (folder / "list.json").write_text("[]", encoding="utf-8")
    assert checkRecords(tmp_path) == [
        f"unreadable or malformed record: {RECORDDIR}/{name}.json" for name in ("broken", "list")
    ]
    assert checkRecords(ROOT) == []


def _committedText() -> dict[str, str]:
    """The files this repository tracks in the dispositions tree, plus the reviewed matrix."""
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--", RECORDDIR, str(MATRIX)], cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout
    return {name: (ROOT / name).read_text(encoding="utf-8") for name in listed.split("\0") if name}


def _selfFindings(root: Path) -> list[str]:
    """What the real sensor reports inside the dispositions tree and the matrix, and nowhere else."""
    return sorted(
        f"{item.subject.id}:{item.kind}" for item in SecretScanSensor().scan(root, NOW)
        if item.status == "drift" and item.subject.id.startswith((RECORDDIR + "/", str(MATRIX)))
    )


def test_the_real_scanner_finds_nothing_in_the_committed_dispositions(tmp_path):
    """#2770: the evidence may never be a finding. The canary proves the same scan does see this tree."""
    files = _committedText()
    assert str(MATRIX) in files
    root = make_repo(tmp_path / "repo", files)
    assert _selfFindings(root) == []
    canary = root / RECEIPTDIR / "canary.json"
    canary.parent.mkdir(parents=True, exist_ok=True)
    canary.write_text(json.dumps({"builderAgentId": _planted()}), encoding="utf-8")
    commit_all(root)
    assert _selfFindings(root) == [f"{RECEIPTDIR}/canary.json:credential_leak"]


def test_records_and_receipts_written_by_the_tools_are_never_findings(tmp_path):
    """The whole path, for every shape the scanner knows: draft, describe, hash, receipt, stamp, then a real scan."""
    from tests.steward.test_sensors_security import _aws_key, _github_token, _private_key_header

    source = f"a = '{_github_token()}'\nb = '{_aws_key()}'\nc = '{_private_key_header()}'\n"
    root = make_repo(tmp_path / "repo", {"src/fixture.py": source})
    debt = next(item.debt_id for item in SecretScanSensor().scan(root, NOW))
    assert helper.main(["draft", debt, "--root", str(root), "--write"]) == 0
    drafted = sorted((root / RECORDDIR).glob("*.json"))
    assert len(drafted) == 3
    digests = []
    for path in drafted:
        body = json.loads(path.read_text(encoding="utf-8"))
        body.update(policy="D2", disposition="synthetic-fixture", author="builder-1",
                    evidence="Assembled at runtime by the test module; no issuer ever produced it.")
        path.write_text(json.dumps(body, indent=2), encoding="utf-8")
        assert helper.main(["hash", str(path)]) == 0
        digests.append(credentialDispositions.contentSha256(body))
        body.update(verifiedBy="verifier-1", verifiedAt=NOW, verificationReceipt="receipt-1")
        path.write_text(json.dumps(body, indent=2), encoding="utf-8")
    receipt = root / RECEIPTDIR / "receipt-1.json"
    receipt.parent.mkdir()
    receipt.write_text(json.dumps({
        "schemaVersion": credentialDispositions.RECEIPTSCHEMA, "receiptId": "receipt-1", "action": "agent.verify",
        "outcome": "verified", "dispatchRule": credentialDispositions.DISPATCHRULE,
        "reviewDebtId": credentialDispositions.reviewDebtId("src/fixture.py"), "builderAgentId": "builder-1",
        "verifierAgentId": "verifier-1", "recordedAt": NOW, "records": digests,
    }, indent=2), encoding="utf-8")
    commit_all(root)
    assert checkRecords(root) == []
    assert _selfFindings(root) == []


def test_checker_and_scanner_agree_on_every_file_and_field_of_the_tree(tmp_path):
    clean = "Assembled at runtime by a unit test, never issued."
    keyword = "to" + "ken"
    run = "a1/" * 13 + "b"  # 40 characters of the scanner's base64 alphabet
    files = {
        "clean.json": json.dumps({"evidence": clean, "author": "builder-1"}),
        "author.json": json.dumps({"evidence": clean, "author": _planted()}),
        "extra.json": json.dumps({"evidence": clean, "notes": f"saw {_planted()}"}),
        # No single field matches here: the key and its value do, together.
        "pair.json": json.dumps({"evidence": clean, keyword: "abcdef123456"}),
        # One line of compact JSON puts the pattern name next to a 40-character path.
        "compact.json": json.dumps({"evidence": clean, "pattern": "aws" + "-secret-access-key", "path": run}),
        "receipts/receipt-1.json": json.dumps({"verifierAgentId": _planted()}),
        "receipts/nested/receipt-2.json": json.dumps({"recordedAt": _planted()}),
        "notes.txt": f"copied {_planted()}\n",
    }
    root = make_repo(tmp_path / "repo", {f"{RECORDDIR}/{name}": text for name, text in files.items()})
    problems = checkRecords(root)
    refused = {name for name in files if any(item.startswith(f"{RECORDDIR}/{name}: ") for item in problems)}
    flagged = {item.removeprefix(f"{RECORDDIR}/").rsplit(":", 1)[0] for item in _selfFindings(root)}
    assert refused == flagged == set(files) - {"clean.json"}
    text = "\n".join(problems)
    assert "author.json: author matches" in text and "extra.json: an extra field matches" in text
    assert "pair.json: the file as written matches" in text and "compact.json: the file as written matches" in text
    assert _planted() not in text and "abcdef123456" not in text and run not in text


def test_hash_refuses_a_record_whose_other_fields_would_be_findings(tmp_path, capsys):
    record = tmp_path / "record.json"
    record.write_text(json.dumps({"evidence": "A described line, nothing quoted.", "author": _planted()}), encoding="utf-8")
    assert helper.main(["hash", str(record)]) == 1
    out = capsys.readouterr()
    assert out.out == "" and "author matches" in out.err and _planted() not in out.err


def test_a_finding_inside_a_disposition_file_is_never_dispositioned(tmp_path, capsys):
    root = make_repo(tmp_path / "repo", {f"{RECORDDIR}/record.json": json.dumps({"author": _planted()})})
    debt = next(item.debt_id for item in SecretScanSensor().scan(root, NOW))
    assert helper.main(["draft", debt, "--root", str(root), "--write"]) == 1
    assert "itself a disposition file" in capsys.readouterr().err
    assert [path.name for path in (root / RECORDDIR).iterdir()] == ["record.json"]


def test_draft_refuses_a_source_path_that_is_itself_credential_shaped(tmp_path, capsys):
    path = "src/" + "aws" + "-" + "a1/" * 13 + "b.py"
    root = make_repo(tmp_path / "repo", {path: f"value = '{_planted()}'\n"})
    debt = next(item.debt_id for item in SecretScanSensor().scan(root, NOW))
    assert helper.main(["draft", debt, "--root", str(root), "--write"]) == 1
    err = capsys.readouterr().err
    assert "path matches" in err and "no record was drafted" in err and path not in err
    assert not (root / RECORDDIR).exists()


def test_matrix_text_outside_the_reason_field_is_checked_too():
    document = matrix()
    document["reviewNote"] = f"see {_planted()}"
    problems = checkMatrixText(json.dumps(document).encode())
    assert problems and "an extra field" in problems[0] and _planted() not in "\n".join(problems)
    assert checkMatrixText((ROOT / MATRIX).read_bytes()) == []
    assert recordProblems(b"plain text", "note") == []


def test_guard_does_not_claim_authentic_identity_or_scanner_authority():
    document = matrix()
    document["rows"][0]["debtId"] = "debt:credential_leak:invented"
    assert checkDispositions(ROOT, document) == []  # No independent inventory is supplied.
    result = subprocess.run(
        ["python", "scripts/check_security_dispositions.py"],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "count, shape and reviewed-source-byte checks" in result.stdout
    assert "identity and scanner authority are not authenticated here" in result.stdout
    assert "scanner authority unchanged" not in result.stdout


def test_guard_refuses_symlinked_sources_before_reading(monkeypatch):
    document = matrix()
    target = ROOT / document["rows"][0]["sourcePath"]
    original = Path.is_symlink
    monkeypatch.setattr(Path, "is_symlink", lambda path: path == target or original(path))
    assert any("symlinked sourcePath" in item for item in checkDispositions(ROOT, document))


def test_group_rulings_are_existing_schema_history_not_finding_closure():
    records = load_decision_records(ROOT)
    group = [r for r in records if r.get("id", "").startswith("steward-security-")]
    assert len(group) == 3
    assert all(_check_record(record) is None and record["status"] == "decided" for record in group)
    for record in group:
        assert matrix()["authorityLink"] in record["links"]
        assert "not an adjudication" in record["whyItMatters"]
        assert "does not authorize ledger mutation" in record["unblocks"]
    evidence = {item for record in group for item in record["evidence"] if item.startswith("debt:")}
    assert evidence == {row["debtId"] for row in matrix()["rows"]}


@pytest.mark.skipif(shutil.which("node") is None, reason="Node required for bundled Impeccable compatibility")
def test_bundled_script_compatibility_and_refusals():
    result = subprocess.run(
        ["node", "--test", "tests/steward/impeccable_compatibility.test.mjs"],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
