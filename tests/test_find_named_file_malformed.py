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


def test_missing_id_with_unreadable_records_is_a_preflight_error(named: Path, capsys):
    with pytest.raises(SystemExit) as exit_info:
        helpers._find_named_file(named, "acme/broken")
    assert exit_info.value.code == 1
    err = capsys.readouterr().err
    assert "Error: Named skill 'acme/broken' was not found among readable records" in err
    assert str(named / "acme" / "broken.md") in err
    assert str(named / "zeta" / "list.md") in err
    assert str(named / "zeta" / "one-fence.md") in err
    assert "Fix: Repair the YAML frontmatter" in err
    assert "Traceback" not in err


def test_missing_id_without_unreadable_records_returns_none(tmp_path: Path):
    root = tmp_path / "named"
    writeRecord(root, "acme", "alpha", good("acme/alpha"))
    assert helpers._find_named_file(root, "acme/nope") is None


def test_cli_update_named_reports_file_instead_of_traceback(tmp_path: Path):
    """End-to-end repro from the issue on a scratch registry copy."""
    registry = tmp_path / "registry"
    named = registry / "named"
    writeRecord(named, "acme", "alpha", good("acme/alpha"))
    writeRecord(named, "acme", "broken", BROKEN)
    env = dict(os.environ, PYTHONPATH=str(REPO / "src"), GAIA_OPERATOR_OVERRIDE="1")
    result = subprocess.run(
        [sys.executable, "-m", "gaia_cli.main", "--registry", str(tmp_path), "dev", "update-named",
         "acme/missing", "--docs-link", "https://example.com"],
        cwd=tmp_path, env=env, capture_output=True, text=True,
    )
    combined = result.stdout + result.stderr
    assert "Traceback" not in combined, combined
    assert result.returncode == 1, combined
    assert "broken.md" in combined, combined
