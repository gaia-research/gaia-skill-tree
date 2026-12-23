"""Unit tests for gaia dev update-named (#791)."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from gaia_cli.commands.dev.named import meta_update_named_command
pytestmark = [pytest.mark.integration]



# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _write_named(named_dir: Path, slug: str = "alice/test-skill",
                 level: str = "2★", status: str = "named",
                 title: str = "The Test Skill") -> Path:
    contributor, name = slug.split("/", 1)
    skill_dir = named_dir / contributor
    skill_dir.mkdir(parents=True, exist_ok=True)
    path = skill_dir / f"{name}.md"
    path.write_text(
        f"---\nid: {slug}\nname: Test Skill\ncontributor: {contributor}\n"
        f"origin: true\ngenericSkillRef: test-skill\nstatus: {status}\n"
        f"level: {level}\ntitle: {title}\n"
        f"description: A named skill for update-named tests.\n---\n",
        encoding="utf-8",
    )
    return path


def _make_registry(tmp_path: Path, **kwargs) -> str:
    named_dir = tmp_path / "registry" / "named"
    _write_named(named_dir, **kwargs)
    schema = tmp_path / "registry" / "schema"
    schema.mkdir(parents=True)
    (schema / "meta.json").write_text(json.dumps({}))
    return str(tmp_path)


def _args(root: str, skill_id: str = "alice/test-skill", **kw) -> SimpleNamespace:
    base = dict(
        registry=root,
        skill_id=skill_id,
        status=None,
        description=None,
        title=None,
        catalog_ref=None,
        generic_ref=None,
        suite_components=None,
        suite_ref=None,
        installation_file=None,
        origin=None,
        github_link=None,
        docs_link=None,
        installable=None,
        no_build=True,
    )
    base.update(kw)
    return SimpleNamespace(**base)


@pytest.fixture(autouse=True)
def _patches(monkeypatch):
    monkeypatch.setattr("gaia_cli.commands.dev.named._get_contributor", lambda: "tester")
    monkeypatch.setattr("gaia_cli.commands.dev.named._run_docs_build", lambda *a, **kw: None)
    monkeypatch.setattr("gaia_cli.commands.dev.named.append_skill_event", lambda *a, **kw: None)


# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("parser_module", ["gaia_cli.main", "gaia_cli.impl"])
def test_update_named_updates_description_once_with_rationale(tmp_path, monkeypatch, parser_module):
    from importlib import import_module

    from gaia_cli.commands.dev.helpers import _parse_md
    from gaia_cli.timeline import append_skill_event

    root = _make_registry(tmp_path)
    path = Path(root) / "registry/named/alice/test-skill.md"
    description = "Retained for historical reference; upstream now publishes a guide."
    monkeypatch.setattr("gaia_cli.commands.dev.named.append_skill_event", append_skill_event)
    parser, _ = import_module(parser_module).get_parser()
    args = parser.parse_args([
        "--registry", root, "dev", "update-named", "alice/test-skill",
        "--description", f"  {description}  ", "--notes", "Verified the upstream guide.", "--no-build",
    ])
    meta_update_named_command(args)
    meta, _ = _parse_md(path)
    assert meta["description"] == description
    event, = meta["timeline"]
    assert event["action"] == "note"
    assert event["contributor"] == "tester"
    assert event["details"] == "Updated the named skill description. Verified the upstream guide."
    snapshot = path.read_bytes()
    meta_update_named_command(args)
    assert path.read_bytes() == snapshot


@pytest.mark.parametrize("description", ["", "    short   "])
def test_update_named_rejects_invalid_description_before_other_writes(tmp_path, description):
    root = _make_registry(tmp_path)
    path = Path(root) / "registry/named/alice/test-skill.md"
    snapshot = path.read_bytes()
    with pytest.raises(SystemExit):
        meta_update_named_command(_args(root, description=description, title="Other Title"))
    assert path.read_bytes() == snapshot


def test_update_named_does_not_change_frozen_description(tmp_path):
    root = _make_registry(tmp_path)
    path = Path(root) / "registry/named/alice/test-skill.md"
    path.write_text(path.read_text(encoding="utf-8").replace(
        "origin: true\n", "origin: true\nfrozen: true\n",
    ), encoding="utf-8")
    snapshot = path.read_bytes()
    with pytest.raises(SystemExit):
        meta_update_named_command(_args(root, description="Some valid replacement description."))
    assert path.read_bytes() == snapshot


def test_update_named_sets_status(tmp_path):
    root = _make_registry(tmp_path)
    meta_update_named_command(_args(root, status="awakened"))
    md = (Path(root) / "registry" / "named" / "alice" / "test-skill.md").read_text(encoding="utf-8")
    assert "status: awakened" in md


def test_update_named_sets_generic_ref(tmp_path):
    root = _make_registry(tmp_path)
    meta_update_named_command(_args(root, generic_ref="other-skill"))
    md = (Path(root) / "registry" / "named" / "alice" / "test-skill.md").read_text(encoding="utf-8")
    assert "genericSkillRef: other-skill" in md


def test_update_named_sets_installable_false(tmp_path):
    root = _make_registry(tmp_path)
    meta_update_named_command(_args(root, installable="false"))
    md = (Path(root) / "registry" / "named" / "alice" / "test-skill.md").read_text(encoding="utf-8")
    assert "installable: false" in md


# ---------------------------------------------------------------------------
# Rejection paths
# ---------------------------------------------------------------------------


def test_update_named_missing_skill_exits(tmp_path):
    root = _make_registry(tmp_path)
    with pytest.raises(SystemExit) as exc:
        meta_update_named_command(_args(root, skill_id="alice/nonexistent"))
    assert exc.value.code != 0


def test_update_named_status_named_requires_title(tmp_path, capsys):
    """Setting status=named on a skill without a title/catalogRef must be rejected."""
    root = _make_registry(tmp_path, title="")
    # Remove title from the file
    path = Path(root) / "registry" / "named" / "alice" / "test-skill.md"
    content = path.read_text(encoding="utf-8").replace("title: \n", "").replace("title:\n", "")
    path.write_text(content, encoding="utf-8")
    before = path.read_text(encoding="utf-8")

    with pytest.raises(SystemExit) as exc:
        meta_update_named_command(_args(root, status="named"))

    assert exc.value.code != 0
    assert path.read_text(encoding="utf-8") == before
    err = capsys.readouterr().err
    assert "status='named' requires 'title' or 'catalogRef'" in err
    assert "--title" in err
    assert "--catalog-ref" in err


def test_update_named_suite_components_rejects_nonexistent(tmp_path, capsys):
    root = _make_registry(tmp_path)
    path = Path(root) / "registry" / "named" / "alice" / "test-skill.md"
    before = path.read_text(encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        meta_update_named_command(_args(root, suite_components="alice/nonexistent"))
    assert exc.value.code != 0
    assert path.read_text(encoding="utf-8") == before
    err = capsys.readouterr().err
    assert "Suite component 'alice/nonexistent' does not exist in the registry." in err


def test_update_named_suite_components_rejects_duplicates(tmp_path, capsys):
    root = _make_registry(tmp_path)
    _write_named(Path(root) / "registry" / "named", slug="alice/other-skill")
    path = Path(root) / "registry" / "named" / "alice" / "test-skill.md"
    before = path.read_text(encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        meta_update_named_command(_args(root, suite_components="alice/other-skill,alice/other-skill"))
    assert exc.value.code != 0
    assert path.read_text(encoding="utf-8") == before
    err = capsys.readouterr().err
    assert "Duplicate suite components are not allowed: alice/other-skill." in err


def test_update_named_suite_components_rejects_empty_entry_before_write(tmp_path, capsys):
    root = _make_registry(tmp_path)
    _write_named(Path(root) / "registry" / "named", slug="alice/other-skill")
    path = Path(root) / "registry" / "named" / "alice" / "test-skill.md"
    before = path.read_text(encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        meta_update_named_command(_args(root, suite_components="alice/other-skill,"))
    assert exc.value.code != 0
    assert path.read_text(encoding="utf-8") == before
    err = capsys.readouterr().err
    assert "Empty suite component entries are not allowed" in err


def test_update_named_suite_components_happy_path(tmp_path):
    root = _make_registry(tmp_path)
    _write_named(Path(root) / "registry" / "named", slug="alice/other-skill")
    path = Path(root) / "registry" / "named" / "alice" / "test-skill.md"
    meta_update_named_command(_args(root, suite_components="alice/other-skill"))
    from gaia_cli.commands.dev.helpers import _parse_md
    meta, _ = _parse_md(path)
    assert meta["suiteComponents"] == ["alice/other-skill"]


def test_update_named_github_link_rejects_tree(tmp_path, capsys):
    root = _make_registry(tmp_path)
    path = Path(root) / "registry" / "named" / "alice" / "test-skill.md"
    before = path.read_text(encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        meta_update_named_command(_args(root, github_link="https://github.com/alice/repo/tree/main/skills/test-skill"))
    assert exc.value.code != 0
    assert path.read_text(encoding="utf-8") == before
    err = capsys.readouterr().err
    assert "uses '/tree/' which is not supported" in err


def test_update_named_github_link_rejects_bare(tmp_path, capsys):
    root = _make_registry(tmp_path)
    path = Path(root) / "registry" / "named" / "alice" / "test-skill.md"
    before = path.read_text(encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        meta_update_named_command(_args(root, github_link="https://github.com/alice/repo"))
    assert exc.value.code != 0
    assert path.read_text(encoding="utf-8") == before
    err = capsys.readouterr().err
    assert "missing the '/blob/' segment" in err


def test_update_named_github_link_rejects_non_github_url(tmp_path, capsys):
    root = _make_registry(tmp_path)
    path = Path(root) / "registry" / "named" / "alice" / "test-skill.md"
    before = path.read_text(encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        meta_update_named_command(_args(root, github_link="https://example.com/alice/repo/blob/main/skill.md"))
    assert exc.value.code != 0
    assert path.read_text(encoding="utf-8") == before
    err = capsys.readouterr().err
    assert "GitHub link must start with 'https://github.com/'" in err


def test_update_named_github_link_happy_path(tmp_path):
    root = _make_registry(tmp_path)
    path = Path(root) / "registry" / "named" / "alice" / "test-skill.md"
    meta_update_named_command(_args(root, github_link="https://github.com/alice/repo/blob/main/skills/test-skill/SKILL.md"))
    from gaia_cli.commands.dev.helpers import _parse_md
    meta, _ = _parse_md(path)
    assert meta["links"]["github"] == "https://github.com/alice/repo/blob/main/skills/test-skill/SKILL.md"


# ---------------------------------------------------------------------------
# Empty-string clear (Issue #936)
# ---------------------------------------------------------------------------


def test_update_named_github_link_empty_clears_existing(tmp_path):
    """Empty string --github-link '' should clear an existing links.github entry."""
    root = _make_registry(tmp_path)
    path = Path(root) / "registry" / "named" / "alice" / "test-skill.md"
    # First set a link.
    meta_update_named_command(_args(root, github_link="https://github.com/alice/repo/blob/main/skills/test-skill/SKILL.md"))
    from gaia_cli.commands.dev.helpers import _parse_md
    meta, _ = _parse_md(path)
    assert meta["links"]["github"].endswith("SKILL.md")

    # Now clear it with an empty string.
    meta_update_named_command(_args(root, github_link=""))
    meta, _ = _parse_md(path)
    # links.github should be gone; links dict itself is pruned if empty.
    assert "github" not in meta.get("links", {})


def test_update_named_github_link_empty_no_op_when_absent(tmp_path):
    """Empty string --github-link '' on a skill with no link should be a no-op (still reports)."""
    root = _make_registry(tmp_path)
    path = Path(root) / "registry" / "named" / "alice" / "test-skill.md"
    before = path.read_text(encoding="utf-8")
    # Should not crash; may report "No changes specified." since nothing to remove.
    meta_update_named_command(_args(root, github_link=""))
    # File should be unchanged (no links.github to remove → no write).
    assert path.read_text(encoding="utf-8") == before


# ---------------------------------------------------------------------------
# --docs-link (links.docs) and --installable false keeping it (HOLD-055, #2593)
# ---------------------------------------------------------------------------

DOCS_URL = (
    "https://huggingface.co/spaces/hf-skills/llm-trainer/blob/"
    "020f3b46f46f3c8bb4a534ee33076a0b942cbd56/SKILL.md"
)
GITHUB_URL = "https://github.com/alice/repo/blob/main/skills/test-skill/SKILL.md"
REPO_SCHEMA = Path(__file__).resolve().parents[1] / "registry" / "schema" / "namedSkill.schema.json"


def _named_path(root: str) -> Path:
    return Path(root) / "registry" / "named" / "alice" / "test-skill.md"


def _real_timeline(monkeypatch):
    from gaia_cli.timeline import append_skill_event

    monkeypatch.setattr("gaia_cli.commands.dev.named.append_skill_event", append_skill_event)


@pytest.mark.parametrize("parser_module", ["gaia_cli.main", "gaia_cli.impl"])
def test_update_named_docs_link_sets_links_docs_and_logs_timeline(tmp_path, monkeypatch, parser_module):
    from importlib import import_module

    from gaia_cli.commands.dev.helpers import _parse_md

    root = _make_registry(tmp_path, level="1★", status="awakened")
    path = _named_path(root)
    _real_timeline(monkeypatch)
    parser, _ = import_module(parser_module).get_parser()
    args = parser.parse_args([
        "--registry", root, "dev", "update-named", "alice/test-skill",
        "--docs-link", DOCS_URL, "--notes", "Upstream landing page.", "--no-build",
    ])
    meta_update_named_command(args)
    meta, _ = _parse_md(path)
    assert meta["links"] == {"docs": DOCS_URL}
    assert "installable" not in meta  # links.docs never makes a record installable
    event, = meta["timeline"]
    assert event["action"] == "note"
    assert event["contributor"] == "tester"
    assert event["details"] == f"Set documentation link (links.docs) to {DOCS_URL}. Upstream landing page."

    snapshot = path.read_bytes()
    meta_update_named_command(args)  # same value again: no write, no second event
    assert path.read_bytes() == snapshot


def test_update_named_github_link_event_carries_notes(tmp_path, monkeypatch):
    from gaia_cli.commands.dev.helpers import _parse_md

    root = _make_registry(tmp_path)
    _real_timeline(monkeypatch)
    meta_update_named_command(_args(root, github_link=GITHUB_URL, notes="Pinned after upstream rename."))
    meta_update_named_command(_args(root, github_link="", notes="Link went dead."))
    meta, _ = _parse_md(_named_path(root))
    assert [event["details"] for event in meta["timeline"]] == [
        f"Updated GitHub link to {GITHUB_URL} Pinned after upstream rename.",
        "Cleared GitHub link. Link went dead.",
    ]


def test_update_named_github_link_event_without_notes_unchanged(tmp_path, monkeypatch):
    from gaia_cli.commands.dev.helpers import _parse_md

    root = _make_registry(tmp_path)
    _real_timeline(monkeypatch)
    meta_update_named_command(_args(root, github_link=GITHUB_URL))
    meta, _ = _parse_md(_named_path(root))
    assert [event["details"] for event in meta["timeline"]] == [f"Updated GitHub link to {GITHUB_URL}"]


@pytest.mark.parametrize("badLink", [
    "http://huggingface.co/spaces/hf-skills/llm-trainer",
    "ftp://example.com/skill.md",
    "huggingface.co/spaces/hf-skills/llm-trainer",
    "https://",
    "https://example.com/has space.md",
])
def test_update_named_docs_link_rejects_non_https_before_write(tmp_path, capsys, badLink):
    root = _make_registry(tmp_path)
    path = _named_path(root)
    before = path.read_bytes()
    with pytest.raises(SystemExit) as exc:
        meta_update_named_command(_args(root, docs_link=badLink, title="Other Title"))
    assert exc.value.code != 0
    assert path.read_bytes() == before
    assert "Documentation link" in capsys.readouterr().err


def test_update_named_docs_link_refuses_frozen_skill(tmp_path, monkeypatch):
    root = _make_registry(tmp_path)
    path = _named_path(root)
    path.write_text(path.read_text(encoding="utf-8").replace(
        "origin: true\n", "origin: true\nfrozen: true\n",
    ), encoding="utf-8")
    _real_timeline(monkeypatch)
    snapshot = path.read_bytes()
    with pytest.raises(SystemExit):
        meta_update_named_command(_args(root, docs_link=DOCS_URL))
    assert path.read_bytes() == snapshot


def test_update_named_docs_link_empty_clears_and_logs(tmp_path, monkeypatch):
    from gaia_cli.commands.dev.helpers import _parse_md

    root = _make_registry(tmp_path)
    path = _named_path(root)
    _real_timeline(monkeypatch)
    meta_update_named_command(_args(root, docs_link=DOCS_URL))
    meta_update_named_command(_args(root, docs_link=""))
    meta, _ = _parse_md(path)
    assert "links" not in meta  # emptied links block is pruned
    assert [event["details"] for event in meta["timeline"]] == [
        f"Set documentation link (links.docs) to {DOCS_URL}.",
        "Cleared documentation link (links.docs).",
    ]
    snapshot = path.read_bytes()
    meta_update_named_command(_args(root, docs_link=""))  # nothing to clear: no write
    assert path.read_bytes() == snapshot


def test_update_named_docs_link_keeps_github_link(tmp_path):
    from gaia_cli.commands.dev.helpers import _parse_md

    root = _make_registry(tmp_path)
    meta_update_named_command(_args(root, github_link=GITHUB_URL))
    meta_update_named_command(_args(root, docs_link=DOCS_URL))
    meta, _ = _parse_md(_named_path(root))
    assert meta["links"] == {"github": GITHUB_URL, "docs": DOCS_URL}


def test_update_named_installable_false_keeps_links_docs(tmp_path, monkeypatch):
    """#2593: registry-only drops the installer link but keeps provenance links."""
    from gaia_cli.commands.dev.helpers import _parse_md

    root = _make_registry(tmp_path, level="1★", status="awakened")
    path = _named_path(root)
    meta_update_named_command(_args(root, github_link=GITHUB_URL, docs_link=DOCS_URL))
    _real_timeline(monkeypatch)
    meta_update_named_command(_args(root, installable="false", notes="Source gone."))
    meta, _ = _parse_md(path)
    assert meta["installable"] is False
    assert meta["links"] == {"docs": DOCS_URL}
    event, = meta["timeline"]
    assert event["details"] == (
        f"Set installable to false. Removed links.github {GITHUB_URL} (registry-only records "
        "carry no installer link); other links are kept. Source gone."
    )


def test_update_named_installable_false_with_docs_link_in_one_call(tmp_path):
    from gaia_cli.commands.dev.helpers import _parse_md

    root = _make_registry(tmp_path, level="1★", status="awakened")
    meta_update_named_command(_args(root, github_link=GITHUB_URL))
    meta_update_named_command(_args(root, installable="false", docs_link=DOCS_URL))
    meta, _ = _parse_md(_named_path(root))
    assert meta["installable"] is False
    assert meta["links"] == {"docs": DOCS_URL}


def test_update_named_installable_false_drops_links_block_when_only_github(tmp_path):
    from gaia_cli.commands.dev.helpers import _parse_md

    root = _make_registry(tmp_path)
    meta_update_named_command(_args(root, github_link=GITHUB_URL))
    meta_update_named_command(_args(root, installable="false"))
    meta, _ = _parse_md(_named_path(root))
    assert meta["installable"] is False
    assert "links" not in meta


def test_update_named_installable_false_refuses_new_github_link(tmp_path, capsys):
    root = _make_registry(tmp_path)
    path = _named_path(root)
    before = path.read_bytes()
    with pytest.raises(SystemExit):
        meta_update_named_command(_args(root, installable="false", github_link=GITHUB_URL))
    assert path.read_bytes() == before
    assert "--installable false cannot be combined with a non-empty --github-link" in capsys.readouterr().err


def test_registry_only_record_with_links_docs_is_schema_valid(tmp_path):
    """installable: false + links.docs (the huggingface-llm-trainer shape) passes the real schema."""
    from jsonschema import Draft7Validator, FormatChecker

    from gaia_cli.commands.dev.helpers import _parse_md

    root = _make_registry(tmp_path, level="1★", status="awakened")
    path = _named_path(root)
    path.write_text(path.read_text(encoding="utf-8").replace(
        "title: The Test Skill\n",
        "title: The Test Skill\ncreatedAt: '2026-11-01'\nupdatedAt: '2026-11-01'\n",
    ), encoding="utf-8")
    meta_update_named_command(_args(root, github_link=GITHUB_URL))
    meta_update_named_command(_args(root, installable="false", docs_link=DOCS_URL))
    meta, _ = _parse_md(path)
    schema = json.loads(REPO_SCHEMA.read_text(encoding="utf-8"))
    errors = list(Draft7Validator(schema, format_checker=FormatChecker()).iter_errors(meta))
    assert errors == []
    assert meta["installable"] is False and meta["links"] == {"docs": DOCS_URL}


def test_installer_ignores_links_docs(tmp_path, capsys):
    """links.docs is provenance only: a docs-only record never installs."""
    from gaia_cli.install import _install_single

    meta = {"id": "alice/test-skill", "links": {"docs": DOCS_URL}}
    assert _install_single("alice/test-skill", meta, str(tmp_path), set()) is False
    assert "has no source repository link" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# Review round 2 (#2596): D1 always drop links.github, D2 Star Bar, D3 bad URL
# ---------------------------------------------------------------------------


def test_installable_false_removes_github_link_even_when_already_false(tmp_path, monkeypatch):
    """D1: a link added after the record went registry-only is removed by a repeat --installable false."""
    from gaia_cli.commands.dev.helpers import _parse_md

    root = _make_registry(tmp_path, level="1★", status="awakened")
    path = _named_path(root)
    meta_update_named_command(_args(root, installable="false"))
    meta_update_named_command(_args(root, github_link=GITHUB_URL))
    _real_timeline(monkeypatch)
    meta_update_named_command(_args(root, installable="false"))
    meta, _ = _parse_md(path)
    assert meta["installable"] is False
    assert "links" not in meta
    event, = meta["timeline"]
    assert event["details"] == (
        f"installable was already false. Removed links.github {GITHUB_URL} (registry-only records "
        "carry no installer link); other links are kept."
    )
    snapshot = path.read_bytes()
    meta_update_named_command(_args(root, installable="false"))  # nothing left to change: no write
    assert path.read_bytes() == snapshot


@pytest.mark.parametrize("level", ["3★", "4★", "5★"])
@pytest.mark.parametrize("removal", [{"installable": "false"}, {"github_link": ""}])
def test_removing_github_link_from_a_three_star_plus_non_suite_skill_is_refused(tmp_path, capsys, level, removal):
    """D2: the Star Bar (META §2.4) needs links.github at 3★+; refuse, file unchanged, point at calibration."""
    root = _make_registry(tmp_path, level=level)
    path = _named_path(root)
    path.write_text(path.read_text(encoding="utf-8").replace(
        "title: The Test Skill\n", f"title: The Test Skill\nlinks:\n  github: {GITHUB_URL}\n",
    ), encoding="utf-8")
    before = path.read_bytes()
    with pytest.raises(SystemExit) as exc:
        meta_update_named_command(_args(root, **removal))
    assert exc.value.code != 0
    assert path.read_bytes() == before
    err = capsys.readouterr().err
    assert "Star Bar" in err and "gaia dev calibrate alice/test-skill" in err and "dev-calibrate" in err


def test_star_bar_refusal_spares_suites_and_lower_ranks(tmp_path):
    """D2 scope: suite capstones (suiteComponents) and 2★ skills may still drop links.github."""
    from gaia_cli.commands.dev.helpers import _parse_md

    root = _make_registry(tmp_path, level="2★")
    meta_update_named_command(_args(root, github_link=GITHUB_URL))
    meta_update_named_command(_args(root, github_link=""))
    assert "links" not in _parse_md(_named_path(root))[0]

    suiteRoot = _make_registry(tmp_path / "suite", level="4★")
    path = _named_path(suiteRoot)
    path.write_text(path.read_text(encoding="utf-8").replace(
        "title: The Test Skill\n",
        f"title: The Test Skill\nsuiteComponents:\n- alice/a\n- alice/b\nlinks:\n  github: {GITHUB_URL}\n",
    ), encoding="utf-8")
    meta_update_named_command(_args(suiteRoot, installable="false"))
    meta, _ = _parse_md(path)
    assert meta["installable"] is False and "links" not in meta


@pytest.mark.parametrize("badLink", ["https://[bad", "https://[::1/skill.md"])
def test_update_named_docs_link_reports_malformed_url_as_preflight_error(tmp_path, capsys, badLink):
    """D3: urlparse ValueError becomes an actionable preflight error, not a traceback."""
    root = _make_registry(tmp_path)
    path = _named_path(root)
    before = path.read_bytes()
    with pytest.raises(SystemExit) as exc:
        meta_update_named_command(_args(root, docs_link=badLink))
    assert exc.value.code != 0
    assert path.read_bytes() == before
    assert "Documentation link is not a valid URL" in capsys.readouterr().err
