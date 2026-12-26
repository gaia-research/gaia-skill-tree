"""Regression tests for #2608: one malformed named record must not crash lookups."""

import json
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
    assert "Fix: Every mutating `gaia dev` verb refuses until this is fixed" in combined, combined
    assert "The single exception is `gaia dev update-named <id> --docs-link <url> --no-build`" in combined, combined
    assert "Markdown body of another record" in combined, combined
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


# Every key the named schema requires beside the id, so that a damaged record is
# refused for the one defect a test gives it and never for a missing key.
REQUIRED = """\
name: Other
contributor: zeta
origin: false
genericSkillRef: other
status: named
level: 2★
description: A record with a complete header.
createdAt: 2026-01-01
updatedAt: '2026-01-01'
""".encode()


def damagedBody(named: Path, owner: str, slug: str, header: str = "") -> Path:
    path = writeRecord(named, owner, slug, good(f"{owner}/{slug}"))
    path.write_bytes(f"---\nid: {owner}/{slug}\n".encode() + REQUIRED + header.encode() + b"---\n\xff\n")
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
    twin = damagedBody(named, "zeta", "duplicate")
    twin.write_bytes(twin.read_bytes().replace(b"id: zeta/duplicate", b"id: acme/alpha"))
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

    bad.write_bytes(bad.read_bytes().replace(b"id: zeta", b'id: "zeta'))
    run = runCli(tmp_path, "update-named", "acme/alpha", "--docs-link", "https://example.com", "--no-build")
    assert run.returncode == 1, run.stdout + run.stderr
    assert "incomplete-custody.md" in run.stdout + run.stderr
    assert target.read_bytes() == original


# In-process driver for the wider matrix: same parser and command as the CLI.
DOCS = "https://example.com"


def updateNamed(root: Path, *argv: str) -> None:
    from gaia_cli.commands.dev.named import meta_update_named_command
    from gaia_cli.main import get_parser

    parser, _ = get_parser()
    meta_update_named_command(parser.parse_args(
        ["--registry", str(root), "dev", "update-named", "acme/alpha", *argv]
    ))


@pytest.fixture
def alpha(tmp_path: Path) -> Path:
    return writeRecord(tmp_path / "registry" / "named", "acme", "alpha", good("acme/alpha"))


def writeOther(alpha: Path, content: bytes, name: str = "other") -> Path:
    path = alpha.parents[1] / "zeta" / f"{name}.md"
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(content)
    return path


def assertRefused(root: Path, alpha: Path, capsys, *argv: str, expect: str = "Frozen custody cannot be checked") -> str:
    before = {path: path.read_bytes() for path in alpha.parents[1].rglob("*.md")}
    with pytest.raises(SystemExit) as refusal:
        updateNamed(root, *argv)
    assert refusal.value.code == 1
    assert {path: path.read_bytes() for path in alpha.parents[1].rglob("*.md")} == before
    error = capsys.readouterr().err
    assert expect in error, error
    return error


HEADER = b"id: zeta/other\n" + REQUIRED
DAMAGED = b"---\n" + HEADER + b"%s---\n# Body \xff\n"
FROZEN_SUITE = b"frozen: true\nsuiteComponents: [acme/alpha]\n"
EVENT = b"timeline:\n- timestamp: '2026-01-01T00:00:00Z'\n  action: upstream_deprecated\n  details: %s\n"
EDIT = ("--docs-link", DOCS, "--no-build")


@pytest.mark.parametrize("newline", [b"\n", b"\r\n"])
def test_docs_link_notes_are_recorded_once_beside_a_damaged_body(tmp_path: Path, alpha: Path, newline: bytes):
    bad = writeOther(alpha, (DAMAGED % b"title: Other\n").replace(b"\n", newline))
    original = bad.read_bytes()
    updateNamed(tmp_path, *EDIT, "--notes", "Vendor moved.")
    meta, _ = helpers._parse_md(alpha)
    assert meta["links"] == {"docs": DOCS}
    assert [event["details"] for event in meta["timeline"]] == [
        f"Set documentation link (links.docs) to {DOCS}. Vendor moved.",
    ]
    assert bad.read_bytes() == original


def test_docs_link_clear_follows_the_same_rule(tmp_path: Path, alpha: Path, capsys):
    updateNamed(tmp_path, *EDIT)
    bad = writeOther(alpha, DAMAGED % b"")
    assertRefused(tmp_path, alpha, capsys, "--docs-link", "")
    updateNamed(tmp_path, "--docs-link", "", "--no-build")
    meta, _ = helpers._parse_md(alpha)
    assert "links" not in meta
    assert meta["timeline"][-1]["details"] == "Cleared documentation link (links.docs)."
    bad.write_bytes(DAMAGED % b"frozen: true\nsuiteComponents: [acme/alpha]\n")
    assertRefused(tmp_path, alpha, capsys, "--docs-link", "", "--no-build", expect="is frozen")


@pytest.mark.parametrize("build", [(), ("--build",)])
def test_docs_link_needs_a_typed_no_build(tmp_path: Path, alpha: Path, capsys, build):
    # no_build defaults to True, so only the typed flag asks for the exception.
    writeOther(alpha, DAMAGED % b"")
    assertRefused(tmp_path, alpha, capsys, "--docs-link", DOCS, *build)


@pytest.mark.parametrize("notes", [(), ("--notes", "Why.")])
def test_a_typed_no_build_without_a_docs_link_refuses(tmp_path: Path, alpha: Path, capsys, notes):
    writeOther(alpha, DAMAGED % b"")
    assertRefused(tmp_path, alpha, capsys, "--no-build", *notes)


def test_the_targets_own_damaged_body_is_never_isolated(tmp_path: Path, alpha: Path):
    # The CLI lookup already reports such a target as not found, so ask the guard directly.
    alpha.write_bytes((DAMAGED % b"").replace(b"zeta/other", b"acme/alpha"))
    with pytest.raises(helpers.DevPreflightError) as refusal:
        helpers.namedFrozenIds(str(tmp_path), isolateBodyFor="acme/alpha")
    assert f"{alpha} (the target's own body is damaged)" in refusal.value.message


@pytest.mark.parametrize("build", [(), ("--no-build",)])
def test_a_readable_id_that_is_not_a_string_is_treated_alike_on_both_paths(
    tmp_path: Path, alpha: Path, capsys, build,
):
    other = writeOther(alpha, b"---\nid: 12345\n---\nbody\n")
    updateNamed(tmp_path, "--docs-link", DOCS, *build)
    assert helpers._parse_md(alpha)[0]["links"] == {"docs": DOCS}
    other.write_bytes(b"---\nid: [zeta/other]\n---\nbody\n")
    error = assertRefused(tmp_path, alpha, capsys, "--docs-link", "", *build)
    assert f"{other} (frontmatter id is not a string)" in error


def test_an_id_that_is_not_a_string_beside_a_damaged_body_refuses(tmp_path: Path, alpha: Path, capsys):
    writeOther(alpha, DAMAGED % b"")
    number = writeOther(alpha, b"---\nid: 12345\n---\nbody\n", "number")
    assert f"{number} (frontmatter id is not a string)" in assertRefused(tmp_path, alpha, capsys, *EDIT)


def updateNamedOptions(parserModule: str) -> dict:
    """``dest -> action`` for every update-named argument, read from the live parser."""
    import argparse
    from importlib import import_module

    parser, _ = import_module(parserModule).get_parser()
    for name in ("dev", "update-named"):
        parser = next(
            action.choices[name] for action in parser._actions if isinstance(action, argparse._SubParsersAction)
        )
    return {action.dest: action for action in parser._actions if action.dest != "help"}


@pytest.mark.parametrize("parserModule", ["gaia_cli.main", "gaia_cli.impl"])
def test_docs_link_only_condition_knows_every_update_named_option(parserModule: str):
    from gaia_cli.commands.dev.named import recordChangeArgs

    allowed = {"skill_id", "docs_link", "notes", "no_build"}
    unknown = set(updateNamedOptions(parserModule)) - allowed - set(recordChangeArgs)
    assert not unknown, f"add to recordChangeArgs (or prove harmless and allow): {sorted(unknown)}"


def test_docs_link_with_any_other_change_refuses(tmp_path: Path, alpha: Path, capsys):
    from gaia_cli.commands.dev.named import recordChangeArgs

    writeOther(alpha, DAMAGED % b"")
    options = updateNamedOptions("gaia_cli.main")
    for name in recordChangeArgs:
        flag = options[name].option_strings[0]
        for value in (*(options[name].choices or ("some value",)), *(() if options[name].choices else ("",))):
            assertRefused(tmp_path, alpha, capsys, *EDIT, f"{flag}={value}")


# The header is damaged, or cannot be told apart from the body.
UNPROVABLE = {
    "damaged-byte-in-header": b"---\n" + HEADER + b"title: \xff\n---\nbody\n",
    "damaged-yaml-and-body": (DAMAGED % b"").replace(b"id: zeta", b"id: 'zeta"),
    "dashes-in-value": DAMAGED % b"title: a --- b\n",
    "dashes-in-damaged-value": b"---\n" + HEADER + b"title: a --- b \xff\nfrozen: true\n---\nbody\n",
    "fence-inside-damaged-header": b"---\n" + HEADER + b"---\nfrozen: true\ntitle: \xff\n---\nbody\n",
    "damaged-closing-fence": b"---\n" + HEADER + b"---\xff\nbody\n",
    "damaged-second-fence": b"---\n" + HEADER + b"---\nfrozen: true\n--\xff\nbody\n",
    "damaged-break-before-second-fence": b"---\n" + HEADER + b"---\nfrozen: true\xff---\nbody\n",
    "loose-closing-fence": b"---\n" + HEADER + b"--- \n\xff\n",
    "loose-opening-fence": b"--- \n" + HEADER + b"---\n\xff\n",
    "no-closing-fence": b"---\n" + HEADER + b"\xff\n",
    "no-fence": HEADER + b"\xff\n",
    "not-a-mapping": b"---\n- id: zeta/other\n---\n\xff\n",
    # PyYAML keeps the last value of a repeated key without a warning.
    "repeated-id": DAMAGED % b"id: zeta/again\n",
    "repeated-frozen": DAMAGED % (FROZEN_SUITE + b"frozen: false\n"),
    "repeated-suite-components": DAMAGED % (FROZEN_SUITE + b"suiteComponents:\n"),
    "repeated-timeline-action": DAMAGED % (
        b"timeline:\n- timestamp: '2026-01-01T00:00:00Z'\n  action: upstream_deprecated\n  action: note\n"
    ),
    # PyYAML fails on these two with KeyError and RecursionError, not YAMLError.
    "invalid-tagged-value": DAMAGED % b"frozen: !!bool maybe\n",
    "nested-too-deeply": DAMAGED % (b"title: " + b"[" * 3000 + b"]" * 3000 + b"\n"),
    "utf-16": good("zeta/other").encode("utf-16"),
    # The BOM keeps the refusal: only a plain header earns the exception.
    "bom": b"\xef\xbb\xbf" + DAMAGED % b"",
    "bom-frozen-suite": b"\xef\xbb\xbf" + DAMAGED % FROZEN_SUITE,
    # Decodable damage: the named schema is closed, so a key it does not know is suspect.
    "misspelt-freeze-key": DAMAGED % FROZEN_SUITE.replace(b"frozen", b"frozdn"),
    "misspelt-freeze-key-not-ascii": DAMAGED % FROZEN_SUITE.replace(b"frozen", "fro\u00c0en".encode()),
    "misspelt-timeline-action": DAMAGED % (
        b"timeline:\n- timestamp: '2026-01-01T00:00:00Z'\n  action: upstream_deprecatad\n"
    ),
    "required-key-lost": (DAMAGED % b"").replace(b"status: named\n", b""),
    "no-id": (DAMAGED % FROZEN_SUITE).replace(b"id: zeta/other\n", b""),
    # An id or suite edge of another shape names no record, so its custody would reach nothing.
    **{
        f"id-{name}": (DAMAGED % FROZEN_SUITE).replace(b"id: zeta/other", b"id: " + value)
        for name, value in {
            "empty": b"''", "null": b"", "list": b"[zeta/other]", "trailing-space": b"'zeta/other '",
            "leading-slash": b"/zeta/other", "trailing-line-break": b'"zeta/other\\n"',
        }.items()
    },
    **{
        f"suite-component-{name}": DAMAGED % FROZEN_SUITE.replace(b"acme/alpha", value)
        for name, value in {
            "empty": b"''", "trailing-space": b"'acme/alpha '", "leading-slash": b"/acme/alpha",
            "trailing-line-break": b'"acme/alpha\\n"',
        }.items()
    },
    # A comment: one damaged byte turns a key, a line break or a list dash into "#".
    "commented-freeze-key": DAMAGED % FROZEN_SUITE.replace(b"frozen", b"#rozen"),
    "commented-installable": DAMAGED % (
        b"#nstallable: false\nsuiteComponents: [acme/alpha]\n" + EVENT % b"Gone upstream (not frozen)."
    ),
    "line-break-to-comment": DAMAGED % FROZEN_SUITE.replace(b"frozen", b"title: 'Other'#frozen"),
    "commented-suite-component": DAMAGED % b"frozen: true\nsuiteComponents:\n- zeta/other\n# acme/alpha\n",
    "comment-on-the-last-line": DAMAGED % b"suiteComponents: [acme/alpha]\n#rozen: true\n",
    # A value that swallows the next line: a block scalar without its line break, a
    # quote that never closed until a later apostrophe.
    "block-scalar-swallows-freeze-key": DAMAGED % (b"title: |-\n  Other_" + FROZEN_SUITE),
    "folded-scalar-swallows-freeze-key": DAMAGED % (b"title: >-\n  Other_" + FROZEN_SUITE),
    "open-quote-swallows-freeze-key": DAMAGED % (
        b"title: 'Other\nfrozen: true\ncatalogRef: agents'\nsuiteComponents: [acme/alpha]\n"
    ),
    "open-quote-swallows-freeze-event": DAMAGED % (
        b"suiteComponents: [acme/alpha]\ninstallable: false\ntimeline:\n"
        b"  - timestamp: 2026-01-01T00:00:00Z\n    action: note\n    details: 'Moved.\n"
        b"  - timestamp: 2026-01-02T00:00:00Z\n    action: upstream_deprecated\n    details: of the agents'\n"
    ),
    # The path is a second witness for the id. A freeze on another id reaches no member.
    "id-one-letter-off": (DAMAGED % FROZEN_SUITE).replace(b"id: zeta/other", b"id: zeta/othe"),
    "id-of-another-owner": (DAMAGED % FROZEN_SUITE).replace(b"id: zeta/other", b"id: beta/other"),
    # `gaia dev freeze` writes the event and installable: false together.
    "freeze-event-without-installable": DAMAGED % (b"suiteComponents: [acme/alpha]\n" + EVENT % b"Gone upstream."),
    "freeze-event-without-details": DAMAGED % (
        b"suiteComponents: [acme/alpha]\n" + (EVENT % b"").replace(b"  details: \n", b"")
    ),
    "suite-ref-trailing-space": DAMAGED % b"suiteRef: 'zeta/top '\nsuiteComponents: [acme/alpha]\n",
    "suite-ref-trailing-line-break": DAMAGED % b'suiteRef: "zeta/top\\n"\nsuiteComponents: [acme/alpha]\n',
}


@pytest.mark.parametrize("form", UNPROVABLE)
def test_docs_link_refuses_when_the_header_is_not_provably_intact(tmp_path: Path, alpha: Path, capsys, form: str):
    writeOther(alpha, UNPROVABLE[form])
    assert "other.md" in assertRefused(tmp_path, alpha, capsys, *EDIT)


@pytest.mark.parametrize("edges, strays", [
    (b"suiteComponents: [acme/alphb]\n", "'acme/alphb'"),
    (b"suiteComponents: [acme/alpha, acme/beta]\n", "'acme/beta'"),
    (b"suiteRef: zeta/tap\nsuiteComponents: [acme/alphb]\n", "'acme/alphb', 'zeta/tap'"),
])
@pytest.mark.parametrize("freeze", [b"", b"frozen: true\n"])
def test_a_damaged_suite_edge_that_names_no_record_refuses(
    tmp_path: Path, alpha: Path, capsys, edges: bytes, strays: str, freeze: bytes,
):
    bad = writeOther(alpha, DAMAGED % (freeze + edges))
    assert f"{bad} (its suite names no record: {strays})" in assertRefused(tmp_path, alpha, capsys, *EDIT)


def test_an_intact_active_suite_with_a_damaged_body_stays_isolated(tmp_path: Path, alpha: Path):
    # `gaia dev rm` logs a removed component with the freeze event and says it is not one.
    bad = writeOther(alpha, DAMAGED % (
        b"title: 'It''s # one: title'\nsuiteRef: zeta/other\nsuiteComponents:\n- acme/alpha\n- zeta/other\n"
        + EVENT % b"'Component zeta/gone permanently removed (not frozen)\n\n    from this suite: see #1\n    - and #2.'"
    ))
    original = bad.read_bytes()
    updateNamed(tmp_path, *EDIT)
    assert helpers._parse_md(alpha)[0]["links"] == {"docs": DOCS}
    assert bad.read_bytes() == original


def test_damaged_body_lines_that_cannot_be_a_fence_stay_isolated(tmp_path: Path, alpha: Path):
    writeOther(alpha, DAMAGED % b"" + b"\xff\xffa\n--\nb \xff--\n - - -\n")
    updateNamed(tmp_path, *EDIT)
    assert helpers._parse_md(alpha)[0]["links"] == {"docs": DOCS}


def test_readable_bom_record_does_not_block_docs_link(tmp_path: Path, alpha: Path):
    writeOther(alpha, good("zeta/other").encode("utf-8-sig"))
    writeOther(alpha, (DAMAGED % b"").replace(b"zeta/other", b"zeta/body"), "body")
    updateNamed(tmp_path, *EDIT)
    assert helpers._parse_md(alpha)[0]["links"] == {"docs": DOCS}


# Every way a damaged record's header can carry custody that reaches acme/alpha.
CUSTODY = {
    "frozen": b"frozen: true\nsuiteComponents: [acme/alpha]\n",
    "frozenAt-string": b"frozenAt: '2026-01-01T00:00:00Z'\nsuiteComponents: [acme/alpha]\n",
    "frozenAt-yaml-date": b"frozenAt: 2026-01-01\nsuiteComponents: [acme/alpha]\n",
    "timeline": b"installable: false\ntimeline:\n- action: upstream_deprecated\n"
                b"  timestamp: '2026-01-01T00:00:00Z'\nsuiteComponents: [acme/alpha]\n",
    "suiteRef": b"suiteRef: zeta/top\nsuiteComponents: [acme/alpha]\n",
}


@pytest.mark.parametrize("form", CUSTODY)
def test_custody_in_a_damaged_record_still_freezes_the_target(tmp_path: Path, alpha: Path, capsys, form: str):
    writeOther(alpha, b"---\nid: zeta/top\nfrozen: true\n---\n", "top")
    writeOther(alpha, DAMAGED % CUSTODY[form])
    assertRefused(tmp_path, alpha, capsys, *EDIT, expect="Named skill 'acme/alpha' is frozen")


def test_target_suite_ref_to_a_damaged_frozen_suite_refuses(tmp_path: Path, alpha: Path, capsys):
    alpha.write_text(good("acme/alpha").replace("status:", "suiteRef: zeta/other\nstatus:"), encoding="utf-8")
    writeOther(alpha, DAMAGED % b"frozenAt: '2026-01-01'\n")
    assertRefused(tmp_path, alpha, capsys, *EDIT, expect="Named skill 'acme/alpha' is frozen")


# Values gaia_cli.frozen would read as "not frozen", or as no suite edge. The test
# adds a null for every key: a present key without a value proves nothing.
MISTYPED = {
    "frozen": [b"'true'", b"1", b"[true]"],
    "frozenAt": [b"''", b"' '", b"false", b"0", b"20260101", b"[]"],
    "installable": [b"'false'", b"0"],
    "suiteRef": [b"[zeta/top]", b"1"],
    "suiteComponents": [b"acme/alpha", b"{acme/alpha: 1}", b"[1]", b"[[acme/alpha]]"],
    "timeline": [b"{action: upstream_deprecated}", b"[upstream_deprecated]",
                 b"[{timestamp: '2026-01-01T00:00:00Z', action: [upstream_deprecated]}]",
                 b"[{timestamp: '2026-01-01T00:00:00Z', details: x}]"],
}


@pytest.mark.parametrize("key", MISTYPED)
def test_mistyped_custody_in_a_damaged_record_refuses(tmp_path: Path, alpha: Path, capsys, key: str):
    for value in (*MISTYPED[key], b"", b"null"):
        writeOther(alpha, DAMAGED % (key.encode() + b": " + value + b"\n"))
        assert "other.md" in assertRefused(tmp_path, alpha, capsys, *EDIT)


def test_every_key_frozen_custody_reads_is_type_checked():
    from gaia_cli.frozen import frozenIds

    seen = set()

    class Recorder(dict):
        def get(self, key, default=None):
            seen.add(key)
            return super().get(key, default)

    event = {"action": "upstream_deprecated"}
    frozenIds([
        Recorder(id="a/suite", timeline=[event], suiteComponents=["a/member"]),
        Recorder(id="a/member", suiteRef="a/suite"),
    ])
    assert seen == {"id", *MISTYPED}
    # The named schema types these keys; helpers.freezeStampRules only the ones it does not declare.
    schema = json.loads((REPO / "registry" / "schema" / "namedSkill.schema.json").read_text(encoding="utf-8"))
    assert seen - set(schema["properties"]) <= set(helpers.freezeStampRules) <= seen


@pytest.mark.parametrize("schema", ["{}", '{"properties": {}}', "[]", "not json"])
def test_a_registry_schema_that_cannot_vouch_for_the_header_refuses(tmp_path: Path, alpha: Path, schema: str):
    bad = writeOther(alpha, DAMAGED % b"")
    assert helpers.namedFrozenIds(str(tmp_path), isolateBodyFor="acme/alpha") == frozenset()
    path = tmp_path / "registry" / "schema" / "namedSkill.schema.json"
    path.parent.mkdir()
    path.write_text(schema, encoding="utf-8")
    with pytest.raises(helpers.DevPreflightError) as refusal:
        helpers.namedFrozenIds(str(tmp_path), isolateBodyFor="acme/alpha")
    assert str(bad) in refusal.value.message


def test_a_readable_suite_with_dashes_in_a_value_keeps_its_custody(tmp_path: Path, alpha: Path, capsys):
    # Splitting on any "---" cut this header above its freeze markers.
    writeOther(alpha, b"---\nid: zeta/other\ntitle: a --- b\nfrozen: true\nsuiteComponents: [acme/alpha]\n---\nbody\n")
    assertRefused(tmp_path, alpha, capsys, *EDIT, expect="Named skill 'acme/alpha' is frozen")


@pytest.mark.parametrize("twin", ["acme/alpha", "zeta/other", "zeta/twin"])
def test_a_duplicate_id_beside_a_damaged_body_refuses(tmp_path: Path, alpha: Path, capsys, twin: str):
    # The twin shares the target's id, the damaged record's id, or that of a third record.
    writeOther(alpha, DAMAGED % b"")
    writeOther(alpha, good("zeta/twin").encode(), "twin")
    writeOther(alpha, good(twin).encode(), "zz-duplicate")
    error = assertRefused(tmp_path, alpha, capsys, *EDIT)
    assert "zz-duplicate.md" in error and f"id '{twin}' is not unique" in error


@pytest.mark.parametrize("argv", [
    ("calibrate", "acme/alpha", "2★"),
    ("calibrate-trust-magnitude", "--all", "--yes"),
    ("timeline", "acme/alpha", "--action", "note", "--notes", "x"),
])
def test_calibrate_bulk_and_timeline_still_refuse_beside_a_damaged_body(tmp_path: Path, alpha: Path, argv):
    writeOther(alpha, DAMAGED % b"")
    before = alpha.read_bytes()
    result = runCli(tmp_path, *argv)
    combined = result.stdout + result.stderr
    assert result.returncode == 1, combined
    assert "Frozen custody cannot be checked" in combined and "other.md" in combined, combined
    assert "Traceback" not in combined, combined
    assert alpha.read_bytes() == before


@pytest.mark.parametrize("link", [DOCS, ""])
def test_docs_link_writes_the_same_record_on_both_paths(tmp_path: Path, monkeypatch, link: str):
    """The one-write path and the append_skill_event path must not drift apart."""
    monkeypatch.setattr("gaia_cli.timeline.get_utc_now_iso", lambda: "2026-12-26T00:00:00Z")
    monkeypatch.setattr("gaia_cli.commands.dev.named._get_contributor", lambda: "tester")
    text = good("acme/alpha").replace("status: named\n", (
        "status: named\nlinks:\n  docs: https://old.example.com\ntimeline:\n"
        "- timestamp: '2027-01-01T00:00:00Z'\n  action: name\n"
    ))
    written = []
    for name, build in (("typed", ["--no-build"]), ("default", [])):
        path = writeRecord(tmp_path / name / "registry" / "named", "acme", "alpha", text)
        updateNamed(tmp_path / name, "--docs-link", link, "--notes", "Why.", *build)
        written.append(path.read_bytes())
    assert written[0] == written[1]
    events = helpers._parse_md(path)[0]["timeline"]
    assert len(events) == 2
    assert list(events[1]) == ["timestamp", "action", "contributor", "details"]


def test_steward_skip_reason_is_the_same_in_every_checkout(tmp_path: Path):
    from gaia_cli.steward.primitives.files import SkipLog
    from gaia_cli.steward.sensors import _CalibrationGateProbe

    def skipsFor(root: Path, manifest: bool) -> tuple:
        if manifest:
            path = root / "registry" / "suites" / "zeta" / "suite.json"
            path.parent.mkdir(parents=True)
            path.write_text("[]", encoding="utf-8")
        else:
            named = scratchRegistry(root)
            damagedBody(named, "zeta", "body")
        skips = SkipLog()
        assert _CalibrationGateProbe(root, {}, skips).frozen("acme/alpha") is True
        return skips.entries()

    for manifest, expected in ((False, "registry/named/acme/broken.md"), (True, "registry/suites/zeta/suite.json")):
        case = tmp_path / str(manifest)
        short = skipsFor(case / "a", manifest)
        assert short == skipsFor(case / ("deep-" * 20) / "checkout", manifest)
        (entry,) = short
        assert expected in entry["reason"] and str(tmp_path) not in entry["reason"], entry


def test_steward_skip_reason_hides_a_credential_shaped_file_name(tmp_path: Path):
    from gaia_cli.steward.primitives.files import SkipLog
    from gaia_cli.steward.sensors import _CalibrationGateProbe

    secret = "ghp_" + "a1" * 18
    writeRecord(scratchRegistry(tmp_path), "zeta", secret, BROKEN)
    skips = SkipLog()
    assert _CalibrationGateProbe(tmp_path, {}, skips).frozen("acme/alpha") is True
    (entry,) = skips.entries()
    assert "zeta/<github-token" in entry["reason"] and secret not in entry["reason"], entry
