"""Record readers split on whole '---' lines, so dashes inside a value stay data."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import auditApexAtG7  # noqa: E402
import check_product_attribution  # noqa: E402
import countApexSkills  # noqa: E402
import run_meta_sweep  # noqa: E402
import update_suite_instructions  # noqa: E402
import validate  # noqa: E402
import verify_evidence  # noqa: E402
from monthly_closeout import coverage  # noqa: E402

from gaia_cli import frontier  # noqa: E402
from gaia_cli.steward import sensors  # noqa: E402

# Everything after the dashed description is what a split on any '---' loses.
FRONTMATTER = (
    "id: owner/dashed\n"
    "genericSkillRef: tool\n"
    "description: fast --- and small\n"
    "level: 6★\n"
    "links:\n  github: https://github.com/owner/repo/blob/main/SKILL.md\n"
)
RECORD = f"---\n{FRONTMATTER}---\n## Installation\n\nRun it.\n"


@pytest.fixture
def record(tmp_path: Path) -> Path:
    path = tmp_path / "registry/named/owner/dashed.md"
    path.parent.mkdir(parents=True)
    path.write_text(RECORD, encoding="utf-8")
    return path


def test_parsers_keep_the_fields_after_a_dashed_value(record: Path) -> None:
    for fields in (
        validate._parse_named_frontmatter(RECORD),
        auditApexAtG7.parseFrontmatter(record),
        countApexSkills.parseFrontmatter(record),
        coverage._parse_named_frontmatter(record)[0],
    ):
        assert fields["description"] == "fast --- and small"
        assert fields["level"] == "6★"
    assert frontier._read_named_generic(record) == "tool"
    assert "level: 6★" in sensors._recordFrontmatter(record)


def test_registry_walkers_keep_the_fields_after_a_dashed_value(
    record: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = record.parents[3]
    named = str(record.parents[1])
    monkeypatch.setattr(verify_evidence, "NAMED_DIR", named)
    assert any(url.endswith("SKILL.md") for url, *_rest in verify_evidence.collect_named_urls())
    monkeypatch.setattr(check_product_attribution, "NAMED_DIR", named)
    monkeypatch.setattr(run_meta_sweep, "REPO_ROOT", str(root))
    for skills in (check_product_attribution.load_named_skills(), run_meta_sweep.load_registry()[1]):
        assert skills["owner/dashed"]["meta"]["level"] == "6★"
        assert skills["owner/dashed"]["body"].startswith("## Installation")


def test_install_section_rewrite_keeps_the_frontmatter_bytes(record: Path) -> None:
    update_suite_instructions.surgical_update(str(record), "New steps.")
    written = record.read_text(encoding="utf-8")
    assert written.startswith(f"---\n{FRONTMATTER}---\n")
    assert "New steps." in written and "Run it." not in written


@pytest.mark.parametrize("damaged", ["---\nid: a\n", "---\nid: a\n--- \nBody\n"])
def test_a_damaged_fence_is_refused_never_read_as_a_clean_record(tmp_path: Path, damaged: str) -> None:
    path = tmp_path / "a.md"
    path.write_text(damaged, encoding="utf-8")
    assert sensors._recordFrontmatter(path) is None  # a visible sensor skip
    fields, _body, error = coverage._parse_named_frontmatter(path)
    assert fields is None and "fence" in error  # a coverage error in the closeout ledger
    for reader in (validate._parse_named_frontmatter, lambda _text: countApexSkills.parseFrontmatter(path)):
        with pytest.raises(ValueError):
            reader(damaged)


@pytest.mark.parametrize("damaged", ["---\nid: a\n", "---\nid: a\n--- \nBody\n"])
def test_every_reader_that_refuses_a_record_names_it(
    record: Path, monkeypatch: pytest.MonkeyPatch, damaged: str
) -> None:
    record.write_text(damaged, encoding="utf-8")
    root = record.parents[3]
    named = str(record.parents[1])
    monkeypatch.setattr(verify_evidence, "NAMED_DIR", named)
    monkeypatch.setattr(check_product_attribution, "NAMED_DIR", named)
    monkeypatch.setattr(run_meta_sweep, "REPO_ROOT", str(root))
    monkeypatch.setattr(countApexSkills, "_NAMED_DIR", record.parents[1])
    for reader in (
        countApexSkills.countApexSkills,
        verify_evidence.collect_named_urls,
        check_product_attribution.load_named_skills,
        run_meta_sweep.load_registry,
        lambda: update_suite_instructions.surgical_update(str(record), "New steps."),
        lambda: auditApexAtG7.buildRegistryState(root),  # one apex fewer would open a slot
    ):
        with pytest.raises(ValueError, match=re.escape(str(record))):
            reader()
    assert record.read_text(encoding="utf-8") == damaged


def test_the_apex_audit_names_a_record_with_broken_yaml(record: Path) -> None:
    record.write_text("---\nlevel: [\n---\n", encoding="utf-8")
    with pytest.raises(ValueError, match=re.escape(str(record))):
        auditApexAtG7.buildRegistryState(record.parents[3])


def test_the_section_rewrite_reads_a_bom_and_says_when_it_skips(record: Path, capsys) -> None:
    record.write_bytes(b"\xef\xbb\xbf" + RECORD.encode("utf-8"))
    update_suite_instructions.surgical_update(str(record), "New steps.")
    assert "New steps." in record.read_text(encoding="utf-8")

    record.write_text("no frontmatter here\n", encoding="utf-8")
    update_suite_instructions.surgical_update(str(record), "New steps.")
    update_suite_instructions.surgical_update(str(record.with_name("absent.md")), "New steps.")
    output = capsys.readouterr().out
    assert f"Skipped {record}: it has no frontmatter" in output and "absent.md: no such file" in output


@pytest.mark.parametrize("prefix,newline", [(b"", b"\r\n"), (b"\xef\xbb\xbf", b"\n")])
def test_windows_bytes_still_name_the_record(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, prefix, newline) -> None:
    from gaia_cli import trustRestamp

    path = tmp_path / "registry/named/owner/dashed.md"
    path.parent.mkdir(parents=True)
    path.write_bytes(prefix + RECORD.encode("utf-8").replace(b"\n", newline))
    monkeypatch.setattr("gaia_cli.registry.named_skills_dir", lambda _registry: str(path.parents[1]))
    assert list(trustRestamp._recordDigests(str(tmp_path))) == ["owner/dashed"]
    assert "level: 6★" in sensors._recordFrontmatter(path)


def test_the_apex_count_refuses_what_it_cannot_read(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    named, nodes = tmp_path / "registry/named/owner", tmp_path / "registry/nodes/basic"
    named.mkdir(parents=True)
    nodes.mkdir(parents=True)
    monkeypatch.setattr(countApexSkills, "_NAMED_DIR", named.parent)
    monkeypatch.setattr(countApexSkills, "_NODES_DIR", nodes.parent)
    monkeypatch.setattr(sys, "argv", ["countApexSkills.py", "--json", "--check-cap"])
    for path, damaged in (
        (named / "broken.md", "---\nid: owner/broken\nlevel: [6★\n---\nBody\n"),
        (named / "list.md", "---\n- level: 6★\n---\nBody\n"),
        (nodes / "broken.json", '{"id": "broken", "level": "6'),
    ):
        path.write_text(damaged, encoding="utf-8")
        assert countApexSkills.main() == 2
        output = capsys.readouterr()
        assert output.out == "" and path.name in output.err
        path.unlink()
    (nodes / "broken.json").write_text("{", encoding="utf-8")
    with pytest.raises(ValueError, match="broken.json"):
        auditApexAtG7.buildRegistryState(tmp_path)
