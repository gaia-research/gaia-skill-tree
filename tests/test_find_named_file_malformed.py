"""#2608: one malformed named record must not crash every named-id lookup."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from gaia_cli.commands.dev.helpers import DevPreflightError, _find_named_file

pytestmark = [pytest.mark.integration]

REPO = Path(__file__).resolve().parents[1]


def _record(named: Path, slug: str, body: str | None = None) -> Path:
    owner, name = slug.split("/")
    path = named / owner / f"{name}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        body
        or (
            f"---\nid: {slug}\nname: Skill\ncontributor: {owner}\ngenericSkillRef: test-skill\n"
            f"status: named\nlevel: 2★\ntitle: Skill {name}\n"
            "description: A named skill for lookup tests.\n---\n"
        ),
        encoding="utf-8",
    )
    return path


@pytest.fixture
def named(tmp_path):
    root = tmp_path / "registry" / "named"
    _record(root, "alice/first")
    _record(root, "alice/second")
    _record(root, "bob/broken", '---\nid: "bob/broken\ntitle: oops\n---\n')
    return root


def test_existing_id_resolves_despite_a_broken_record(named):
    assert _find_named_file(named, "alice/second") == named / "alice" / "second.md"


def test_absent_id_with_unreadable_record_names_the_file(named):
    with pytest.raises(DevPreflightError) as raised:
        _find_named_file(named, "zzz/none")
    assert "bob/broken.md" in raised.value.message
    assert raised.value.fix and "frontmatter" in raised.value.fix


def test_absent_id_with_only_readable_records_is_none(tmp_path):
    root = tmp_path / "registry" / "named"
    _record(root, "alice/first")
    assert _find_named_file(root, "zzz/none") is None


def test_dev_dispatch_renders_the_refusal_without_a_traceback(named, tmp_path, capsys):
    from gaia_cli.commands.dev import DevCommand
    from gaia_cli.main import get_parser

    parser, _ = get_parser()
    args = parser.parse_args(
        ["--registry", str(tmp_path), "dev", "update-named", "zzz/none", "--docs-link", "https://example.com"]
    )
    assert DevCommand()._dispatch(args) == 1
    err = capsys.readouterr().err
    assert err.startswith("Error:") and "bob/broken.md" in err and "Fix:" in err
    assert "Traceback" not in err


def test_skills_info_helper_stays_silent_on_unreadable_record(named, tmp_path):
    from gaia_cli.impl import _load_skill_record_for_info

    assert _load_skill_record_for_info("zzz/none", str(tmp_path)) is None
    assert _load_skill_record_for_info("alice/first", str(tmp_path))["id"] == "alice/first"


def test_update_named_of_existing_id_completes_without_traceback(named, tmp_path):
    schema = tmp_path / "registry" / "schema"
    schema.mkdir(parents=True)
    (schema / "meta.json").write_text("{}", encoding="utf-8")
    env = {**os.environ, "GAIA_OPERATOR_OVERRIDE": "1", "PYTHONPATH": str(REPO / "src")}
    result = subprocess.run(
        [
            sys.executable, "-m", "gaia_cli.main", "--registry", str(tmp_path), "dev", "update-named",
            "alice/first", "--docs-link", "https://example.com/docs", "--no-build",
        ],
        capture_output=True, text=True, env=env, cwd=str(tmp_path),
    )
    assert "Traceback" not in result.stderr, result.stderr
    assert "ScannerError" not in result.stderr
    assert result.returncode == 0, result.stderr
