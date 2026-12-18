"""Regression tests for #2608: one malformed named record must not crash lookups."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from gaia_cli.commands.dev import helpers

REPO = Path(__file__).resolve().parents[1]


def writeRecord(root: Path, owner: str, slug: str, text: str) -> Path:
    path = root / owner / f"{slug}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def good(skill_id: str) -> str:
    return f"---\nid: {skill_id}\nstatus: named\n---\n# Body\n"


BROKEN = '---\nid: "acme/broken\ntitle: unclosed quote\n---\n# Body\n'


@pytest.fixture
def named(tmp_path: Path) -> Path:
    root = tmp_path / "named"
    writeRecord(root, "acme", "alpha", good("acme/alpha"))
    writeRecord(root, "acme", "broken", BROKEN)
    writeRecord(root, "zeta", "renamed-file", good("zeta/omega"))
    writeRecord(root, "zeta", "list", "---\n- not\n- a mapping\n---\n")
    writeRecord(root, "zeta", "one-fence", "---\nid: zeta/one-fence\n")
    return root


def test_other_ids_resolve_despite_malformed_records(named: Path):
    assert helpers._find_named_file(named, "acme/alpha") == named / "acme" / "alpha.md"
    # An id whose file name differs from its slug still needs the scan.
    assert helpers._find_named_file(named, "zeta/omega") == named / "zeta" / "renamed-file.md"


def test_missing_id_with_unreadable_records_warns_and_returns_none(named: Path, capsys):
    # Not found is also an existence probe (rename to a new id, timeline, fuse):
    # it must stay non-fatal and must not depend on unrelated records parsing.
    assert helpers._find_named_file(named, "acme/broken") is None
    err = capsys.readouterr().err
    assert "Warning: 3 named record(s) could not be parsed" in err
    assert str(named / "acme" / "broken.md") in err
    assert str(named / "zeta" / "list.md") in err
    assert str(named / "zeta" / "one-fence.md") in err
    assert "Fix: restore the listed file(s) from git" in err
    assert "Traceback" not in err


def test_found_id_prints_no_warning(named: Path, capsys):
    assert helpers._find_named_file(named, "acme/alpha") is not None
    assert capsys.readouterr().err == ""


def test_conventional_path_cannot_escape_named_dir(tmp_path: Path):
    root = tmp_path / "named"
    writeRecord(root, "acme", "alpha", good("acme/alpha"))
    outside = tmp_path / "outside.md"
    outside.write_text(good("../outside"), encoding="utf-8")
    assert helpers._find_named_file(root, "../outside") is None
    assert helpers._find_named_file(root, "") is None
    assert helpers._find_named_file(root, None) is None


def test_missing_id_without_unreadable_records_returns_none(tmp_path: Path):
    root = tmp_path / "named"
    writeRecord(root, "acme", "alpha", good("acme/alpha"))
    assert helpers._find_named_file(root, "acme/nope") is None


def runCli(tmp: Path, *argv: str) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONPATH=str(REPO / "src"), GAIA_OPERATOR_OVERRIDE="1")
    return subprocess.run(
        [sys.executable, "-m", "gaia_cli.main", "--registry", str(tmp), "dev", *argv],
        cwd=tmp, env=env, capture_output=True, text=True,
    )


def scratchRegistry(tmp: Path) -> Path:
    named = tmp / "registry" / "named"
    writeRecord(named, "acme", "alpha", good("acme/alpha"))
    writeRecord(named, "acme", "broken", BROKEN)
    return named


def test_cli_update_named_reports_file_instead_of_traceback(tmp_path: Path):
    """End-to-end repro from the issue on a scratch registry copy."""
    scratchRegistry(tmp_path)
    result = runCli(tmp_path, "update-named", "acme/missing", "--docs-link", "https://example.com")
    combined = result.stdout + result.stderr
    assert "Traceback" not in combined, combined
    assert result.returncode == 1, combined
    assert "broken.md" in combined, combined
    assert "'acme/missing' not found" in combined, combined


def test_cli_update_named_other_id_refuses_cleanly_while_custody_is_unprovable(tmp_path: Path):
    # The lookup finds acme/alpha, but frozen custody is suite-aware and cannot be
    # proven while a record is unreadable, so the write fails closed with a clean
    # pre-flight refusal that names the file, and nothing is written.
    named = scratchRegistry(tmp_path)
    before = (named / "acme" / "alpha.md").read_text(encoding="utf-8")
    result = runCli(tmp_path, "update-named", "acme/alpha", "--docs-link", "https://example.com")
    combined = result.stdout + result.stderr
    assert "Traceback" not in combined, combined
    assert result.returncode == 1, combined
    assert "Error: Frozen custody cannot be checked" in combined, combined
    assert "broken.md" in combined, combined
    assert "Bulk and calibration checks still require every named record to be readable" in combined, combined
    assert (named / "acme" / "alpha.md").read_text(encoding="utf-8") == before


def test_cli_update_named_other_id_succeeds_once_registry_is_readable(tmp_path: Path):
    named = scratchRegistry(tmp_path)
    (named / "acme" / "broken.md").unlink()
    result = runCli(tmp_path, "update-named", "acme/alpha", "--docs-link", "https://example.com")
    combined = result.stdout + result.stderr
    assert result.returncode == 0, combined
    meta, _ = helpers._parse_md(named / "acme" / "alpha.md")
    assert meta["links"]["docs"] == "https://example.com"


def test_named_frozen_ids_fails_closed_on_unreadable_record(tmp_path: Path):
    scratchRegistry(tmp_path)
    with pytest.raises(helpers.DevPreflightError) as errorInfo:
        helpers.namedFrozenIds(str(tmp_path))
    assert "broken.md" in errorInfo.value.message


def test_steward_gate_probe_treats_unprovable_custody_as_frozen(tmp_path: Path):
    from gaia_cli.steward.sensors import _CalibrationGateProbe

    class Skips:
        def __init__(self):
            self.rows = []

        def add(self, *row):
            self.rows.append(row)

    scratchRegistry(tmp_path)
    skips = Skips()
    probe = _CalibrationGateProbe(tmp_path, {}, skips)
    assert probe.frozen("acme/alpha") is True
    assert skips.rows and "unprovable" in skips.rows[0][2]
    unmet = probe.unmet("acme/alpha", {"id": "acme/alpha", "status": "named"}, "2★")
    assert any(row["gate"] == "named-skill-frozen" for row in unmet), unmet



def damagedBody(named: Path, owner: str, slug: str, header: str = "") -> Path:
    path = writeRecord(named, owner, slug, good(f"{owner}/{slug}"))
    path.write_bytes(
        f"---\nid: {owner}/{slug}\nstatus: named\n{header}---\n".encode() + b"\xff\n"
    )
    return path


def test_docs_link_isolates_unrelated_body_without_writing_it(tmp_path: Path):
    named = tmp_path / "registry" / "named"
    target = writeRecord(named, "acme", "alpha", good("acme/alpha"))
    bad = damagedBody(named, "zeta", "body")
    original = bad.read_bytes()
    run = runCli(tmp_path, "update-named", "acme/alpha", "--docs-link", "https://example.com", "--no-build")
    assert run.returncode == 0, run.stdout + run.stderr
    assert "skipped unreadable Markdown body for 'zeta/body'" in run.stderr
    meta, _ = helpers._parse_md(target)
    assert meta["links"]["docs"] == "https://example.com"
    assert [(event["action"], event["details"]) for event in meta["timeline"]] == [
        ("note", "Set documentation link (links.docs) to https://example.com."),
    ]
    assert bad.read_bytes() == original


def test_body_isolation_keeps_cross_record_frozen_suite_custody(tmp_path: Path):
    named = tmp_path / "registry" / "named"
    target = writeRecord(named, "acme", "alpha", good("acme/alpha"))
    damagedBody(named, "zeta", "suite", "frozen: true\nsuiteComponents:\n  - acme/alpha\n")
    original = target.read_bytes()
    run = runCli(tmp_path, "update-named", "acme/alpha", "--docs-link", "https://example.com", "--no-build")
    assert run.returncode == 1, run.stdout + run.stderr
    assert "frozen (directly or through a frozen suite)" in run.stdout + run.stderr
    assert target.read_bytes() == original


def test_body_isolation_holds_ambiguous_or_unreadable_target_and_names_skip(tmp_path: Path):
    named = tmp_path / "registry" / "named"
    target = writeRecord(named, "acme", "alpha", good("acme/alpha"))
    damagedBody(named, "zeta", "duplicate").write_bytes(b"---\nid: acme/alpha\n---\n\xff\n")
    original = target.read_bytes()
    run = runCli(tmp_path, "update-named", "acme/alpha", "--docs-link", "https://example.com", "--no-build")
    assert run.returncode == 1, run.stdout + run.stderr
    assert "duplicate.md" in run.stdout + run.stderr
    assert target.read_bytes() == original

    target.unlink()
    run = runCli(tmp_path, "update-named", "acme/alpha", "--docs-link", "https://example.com", "--no-build")
    assert run.returncode == 1, run.stdout + run.stderr
    assert "duplicate.md" in run.stderr and "Traceback" not in run.stderr


def test_custody_header_or_bulk_calibration_cannot_use_body_isolation(tmp_path: Path):
    from gaia_cli.steward.sensors import _CalibrationGateProbe

    class Skips:
        def __init__(self):
            self.rows = []

        def add(self, *row):
            self.rows.append(row)

    named = tmp_path / "registry" / "named"
    target = writeRecord(named, "acme", "alpha", good("acme/alpha"))
    bad = damagedBody(named, "zeta", "incomplete-custody")
    original = target.read_bytes()
    run = runCli(tmp_path, "update-named", "acme/alpha", "--title", "New title", "--no-build")
    assert run.returncode == 1, run.stdout + run.stderr
    assert target.read_bytes() == original
    skips = Skips()
    assert _CalibrationGateProbe(tmp_path, {}, skips).frozen("acme/alpha")
    assert any("incomplete-custody.md" in row[2] for row in skips.rows)

    bad.write_bytes(b"---\nid: \"zeta/incomplete-custody\n---\n\xff\n")
    run = runCli(tmp_path, "update-named", "acme/alpha", "--docs-link", "https://example.com", "--no-build")
    assert run.returncode == 1, run.stdout + run.stderr
    assert "incomplete-custody.md" in run.stdout + run.stderr
    assert target.read_bytes() == original
