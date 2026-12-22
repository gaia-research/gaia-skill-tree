"""A frontmatter fence is a whole line ``---``, for every mutating `gaia dev` reader.

Splitting on ``---`` anywhere truncates a record whose value contains it. The
truncated mapping still parses, so a suite silently loses its freeze markers.
"""

from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from gaia_cli.commands.dev.freeze import freeze_command
from gaia_cli.commands.dev.helpers import (
    DevPreflightError,
    _parse_md,
    _write_md,
    namedFrozenIds,
    serializeMarkdown,
)
from gaia_cli.timeline import append_skill_event
from tests.authindex import writeBootstrapIndex

pytestmark = [pytest.mark.integration]

MEMBER = (
    "---\nid: owner/member\ncontributor: owner\nstatus: named\nlevel: 2★\n"
    "trustMagnitude: 10.0\noverallTrustGrade: B\n---\n## Installation\n"
)


def suiteText(description: str) -> str:
    """A frozen suite whose freeze markers all sit below ``description``."""
    return (
        "---\nid: owner/suite\ncontributor: owner\nstatus: named\n"
        f"description: {description}\n"
        "frozen: true\ninstallable: false\ntrustMagnitude: 10.0\noverallTrustGrade: B\n"
        "timeline:\n- action: upstream_deprecated\n"
        "suiteComponents: [owner/member]\n---\nbody\n\n---\n\nmore\n"
    )


DASHED = {
    "unquoted": "fast --- and small",
    "single-quoted": "'healthy --- quoted'",
    "double-quoted": '"healthy --- quoted"',
    "trailing": "ends with ---",
    "block-scalar": "|\n  above\n  ---\n  below",
    "folded-quoted": "'first\n  ---\n  last'",
}


def buildRegistry(root: Path, suite: bytes) -> Path:
    namedDir = root / "registry" / "named" / "owner"
    namedDir.mkdir(parents=True)
    (namedDir / "member.md").write_text(MEMBER, encoding="utf-8")
    (namedDir / "suite.md").write_bytes(suite)
    writeBootstrapIndex(root)
    return namedDir / "member.md"


def freeze(root: Path, skillId: str = "owner/member") -> None:
    freeze_command(SimpleNamespace(
        registry=str(root), skill_id=skillId, reason="removed upstream", dry_run=False, user="tester",
    ))


def assertMemberRefused(root: Path, member: Path, capsys) -> None:
    before = member.read_bytes()
    with pytest.raises(SystemExit):
        freeze(root)
    assert "already frozen through a frozen suite" in capsys.readouterr().err
    assert member.read_bytes() == before


@pytest.mark.parametrize("form", DASHED)
@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig"])
@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_dashes_in_a_value_keep_suite_custody(tmp_path: Path, form: str, encoding: str, newline: str, capsys) -> None:
    text = suiteText(DASHED[form]).replace("\n", newline)
    member = buildRegistry(tmp_path, text.encode(encoding))
    assert namedFrozenIds(str(tmp_path)) == {"owner/suite", "owner/member"}
    assertMemberRefused(tmp_path, member, capsys)


LOOSE = {
    "loose-opening": suiteText("x").replace("---\n", "--- \n", 1),
    "opening-with-text": suiteText("x").replace("---\n", "--- # suite\n", 1),
    "loose-closing": suiteText("x").replace("[owner/member]\n---\n", "[owner/member]\n--- \n"),
    "closing-with-text": "---\nid: owner/suite\nsuiteComponents: [owner/member]\n---body\n",
    "no-closing": "---\nid: owner/suite\nsuiteComponents: [owner/member]\n",
    "no-fence": "id: owner/suite\nfrozen: true\nsuiteComponents: [owner/member]\n",
    "blank-line-first": "\n" + suiteText("x"),
    "double-bom": "\ufeff\ufeff" + suiteText("x"),
    "empty-list": "---\n[]\n---\nbody\n",
    "false": "---\nfalse\n---\nbody\n",
    "scalar": "---\nowner/suite\n---\nbody\n",
}


@pytest.mark.parametrize("form", LOOSE)
def test_unprovable_custody_is_refused(tmp_path: Path, form: str, capsys) -> None:
    member = buildRegistry(tmp_path, LOOSE[form].encode("utf-8"))
    before = member.read_bytes()
    with pytest.raises(DevPreflightError) as refusal:
        namedFrozenIds(str(tmp_path))
    assert "Frozen custody cannot be checked" in refusal.value.message
    with pytest.raises(SystemExit):
        freeze(tmp_path)
    assert member.read_bytes() == before


def test_a_bom_record_is_frozen_once_and_really_written(tmp_path: Path, capsys) -> None:
    member = buildRegistry(tmp_path, suiteText("x").encode("utf-8"))
    (member.parent / "suite.md").unlink()
    member.write_bytes(MEMBER.encode("utf-8-sig"))
    freeze(tmp_path)
    meta, body = _parse_md(member)
    assert meta["installable"] is False
    assert meta["timeline"][-1]["action"] == "upstream_deprecated"
    assert body == "\n## Installation\n"
    with pytest.raises(SystemExit):
        freeze(tmp_path)
    assert "already frozen" in capsys.readouterr().err


@pytest.mark.parametrize("value", [
    "a --- b", "---", "x\n---\ny", "--- leading", "word " * 30 + "--- " + "word " * 30, ["---", "a\n---"],
])
def test_written_records_read_back_and_round_trip(tmp_path: Path, value) -> None:
    path = tmp_path / "record.md"
    meta = {"id": "owner/x", "description": value, "installable": False}
    body = "\n## Body\n\n---\n\nrule above\n"
    _write_md(path, meta, body)
    assert _parse_md(path) == (meta, body)
    written = path.read_bytes()
    _write_md(path, *_parse_md(path))
    assert path.read_bytes() == written


def test_a_body_without_a_leading_newline_still_closes_the_fence() -> None:
    text = serializeMarkdown({"id": "owner/x"}, "Body")
    assert text == "---\nid: owner/x\n---\nBody"


def test_a_timeline_write_keeps_a_value_with_dashes_whole(tmp_path: Path) -> None:
    active = (
        "---\nid: owner/suite\ncontributor: owner\nstatus: named\n"
        "description: fast --- and small\nsuiteComponents: [owner/member]\n---\nbody\n"
    )
    buildRegistry(tmp_path, active.encode("utf-8"))
    append_skill_event("owner/suite", "note", "tester", "checked", registry_path=str(tmp_path))
    meta, _body = _parse_md(tmp_path / "registry/named/owner/suite.md")
    assert meta["description"] == "fast --- and small"
    assert meta["suiteComponents"] == ["owner/member"]
    assert meta["timeline"][-1]["action"] == "note"
    assert yaml.safe_dump(meta)
