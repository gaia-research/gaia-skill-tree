"""No `gaia dev` verb may change or delete a frozen named record (#2804).

Every mutating verb is run through the real command line against a small registry
with four frozen records: one frozen itself, and a frozen suite with two members. The test
compares bytes. A verb added to the dispatcher without a row here fails the last test.
"""
from __future__ import annotations

import ast
import json
import shutil
import sys
from datetime import date
from pathlib import Path

import pytest
import yaml

import gaia_cli.commands.dev as dev
from gaia_cli import main as cli

EVIDENCE = [{"source": "https://github.com/alice/old", "type": "repo-own", "evaluator": "alice",
             "date": "2026-01-01", "commits": 5, "contributors": 2, "grade": "A"}]
TIMELINE = [{"timestamp": "2026-03-01T00:00:00Z", "action": "note", "contributor": "alice", "details": "later"},
            {"timestamp": "2026-02-01T00:00:00Z", "action": "propose", "contributor": "alice", "details": "earlier"}]
LOCK = {"trustMagnitude": 60.0, "overallTrustGrade": "B"}
SELF, SUITE, NESTED, MEMBER, LIVE = "alice/old", "alice/suite", "alice/nested", "alice/member", "bob/live"
FROZEN = {SELF, SUITE, NESTED, MEMBER}
PIN = f"https://github.com/bob/piece/blob/{'a' * 40}/SKILL.md"


def record(sid: str, ref: str, **extra) -> str:
    owner, slug = sid.split("/")
    meta = {"id": sid, "name": slug.title(), "contributor": owner, "origin": False, "genericSkillRef": ref,
            "status": "named", "level": "2★", "description": f"The {slug} skill of the frozen record test.",
            "links": {"github": f"https://github.com/{owner}/{slug}/blob/{'b' * 40}/SKILL.md"},
            "evidence": [{**row, "source": f"https://github.com/{sid}"} for row in EVIDENCE],
            "timeline": TIMELINE, "updatedAt": "2026-03-01", **extra}
    return f"---\n{yaml.safe_dump(meta, sort_keys=False, allow_unicode=True)}---\n\nBody of {sid}.\n"


@pytest.fixture
def root(tmp_path, monkeypatch) -> Path:
    repo = tmp_path / "repo"
    named = repo / "registry/named"
    for sid, text in {
        SELF: record(SELF, "gen-self", frozen=True, installable=False, **LOCK),
        SUITE: record(SUITE, "gen-suite", frozen=True, installable=False, suiteComponents=[NESTED, MEMBER], **LOCK),
        MEMBER: record(MEMBER, "gen-member", **LOCK),
        NESTED: record(NESTED, "gen-suite", suiteComponents=[MEMBER], **LOCK),
        "alice/leaf": record("alice/leaf", "gen-live"),
        LIVE: record(LIVE, "gen-live", createdAt="2026-01-01"),
        "bob/other": record("bob/other", "gen-live", createdAt="2026-01-01"),
    }.items():
        path = named / f"{sid}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    nodes = repo / "registry/nodes/basic"
    nodes.mkdir(parents=True)
    for gid in ("gen-self", "gen-suite", "gen-member", "gen-live", "gen-spare"):
        (nodes / f"{gid}.json").write_text(json.dumps({
            "id": gid, "name": gid, "type": "basic", "description": f"Generic {gid} for the test.",
            "prerequisites": [], "derivatives": [], "evidence": [], "status": "validated"}), encoding="utf-8")
    manifest = repo / f"registry/suites/{SUITE}.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({
        "id": SUITE, "name": "Suite", "contributor": "alice", "description": "The frozen suite of the test.",
        "version": "1.0.0", "capstone": SUITE, "standalones": [], "suites": [{"id": "nested", "name": "Nested", "fusion": NESTED, "members": [MEMBER]}],
        "createdAt": "2026-01-01", "updatedAt": "2026-01-01"}), encoding="utf-8")
    schema = Path(__file__).resolve().parents[1] / "registry/schema"
    shutil.copytree(schema, repo / "registry/schema")
    (repo / "registry/named-skills.json").write_text(json.dumps(
        {"buckets": {"gen-live": [{"id": LIVE, "contributor": "carol", "level": "4★"}]}}), encoding="utf-8")
    (repo / "registry/gaia.json").write_text(json.dumps({"version": "1.0.0", "skills": []}), encoding="utf-8")
    monkeypatch.chdir(repo)
    monkeypatch.setenv("GAIA_OPERATOR_OVERRIDE", "1")
    monkeypatch.setenv("GITHUB_ACTOR", "carol")
    monkeypatch.setattr(dev, "_run_docs_build", lambda *_a, **_k: None)
    return repo


def snapshot(repo: Path) -> dict[str, bytes]:
    return {path.relative_to(repo).as_posix(): path.read_bytes()
            for area in ("registry", "skill-trees") for path in sorted((repo / area).rglob("*")) if path.is_file()}


def run(repo: Path, monkeypatch, *argv: str) -> int:
    monkeypatch.setattr(sys, "argv", ["gaia", "--registry", str(repo), "dev", *argv])
    try:
        return cli.main() or 0
    except SystemExit as stop:
        return stop.code if isinstance(stop.code, int) else int(stop.code is not None)


# Verbs aimed at a frozen record. Each must exit non-zero, say why and write nothing at all.
REFUSED = {
    "merge into": ("merge", SELF, LIVE, "--named", "--yes"),
    "merge from": ("merge", LIVE, SELF, "--named", "--yes"),
    "merge last source": ("merge", LIVE, "bob/other", MEMBER, "--named", "--yes"),
    "merge generic": ("merge", "gen-spare", "gen-self", "--yes"),
    "split generic": ("split", "gen-self", "gen-a", "gen-b", "--yes"),
    "rename": ("rename", SELF, "alice/new"),
    "rename generic": ("rename", "gen-self", "gen-new"),
    "rm": ("rm", SELF, "--yes", "--reason", "test"),
    "rm member": ("rm", MEMBER, "--yes", "--reason", "test"),
    "verify": ("verify", SELF, "--index", "0"),
    "verify dispute": ("verify", MEMBER, "--index", "0", "--dispute"),
    "verify-tier": ("verify-tier", SELF),
    "verify-tier member": ("verify-tier", MEMBER),
    "calibrate": ("calibrate", SELF, "3★"),
    "calibrate-trust-magnitude": ("calibrate-trust-magnitude", "--skill", SELF, "--yes"),
    "evidence": ("evidence", SELF, "https://github.com/alice/more", "--type", "repo-own", "--commits", "3",
                 "--contributors", "1"),
    "rm-evidence": ("rm-evidence", SELF, "--index", "0", "--yes"),
    "move-evidence": ("move-evidence", SELF, "--from", f"https://github.com/{SELF}", "--to",
                      "https://github.com/alice/new", "--notes", "test"),
    "move-evidence member": ("move-evidence", MEMBER, "--from", f"https://github.com/{MEMBER}", "--to",
                             "https://github.com/alice/new", "--notes", "test", "--dry-run"),
    "update-named": ("update-named", SELF, "--description", "A new description that is long enough."),
    "repair-named-metadata": ("repair-named-metadata", SELF, "--normalize-origin-url"),
    "timeline": ("timeline", SELF, "--action", "note", "--notes", "test"),
    "timeline-resort": ("timeline-resort", SELF),
    "sync-upstream": ("sync-upstream", SELF, "--tag", "v1.0.0", "--source-url",
                      "https://github.com/alice/old/releases/tag/v1.0.0"),
    "freeze": ("freeze", SELF, "--reason", "test"),
    "freeze member": ("freeze", MEMBER, "--reason", "test"),
    "lineage": ("lineage", SELF, "--repo", "alice/old", "--predecessor", "alice/older", "--reachable-at",
                date.today().isoformat(), "--reachability-ref", "receipt", "--approval-ref", "ruling"),
    "fuse": ("fuse", "gen-new", "--name", "New", "--description", "A new fusion of two skills.", "--prereqs",
             "gen-live,gen-spare", "--named-capstone", SELF, "--suite-components", LIVE),
    "support migrate": ("support", "migrate", SELF, "--supports", LIVE, "--reason", "test", "--yes"),
    "support add": ("support", "add", "alice/piece", "--name", "Piece", "--supports", SELF, "--pin", PIN,
                    "--reason", "test", "--yes"),
    "add-nested-suite-members": ("add-nested-suite-members", SUITE, NESTED, "alice/leaf"),
    "remove-nested-suite-members": ("remove-nested-suite-members", SUITE, NESTED, MEMBER),
}
# Verbs that may succeed, because they write somewhere else or skip frozen records.
KEEPS = {
    "add generic": ("add", "Fresh", "--description", "A fresh generic for the test."),
    "add named": ("add", "Fresh", "--named", "--contributor", "bob", "--generic-ref", "gen-self", "--title", "The Fresh One",
                  "--description", "A fresh named skill for the test."),
    "link": ("link", "gen-self", "gen-live"),
    "reclassify": ("reclassify", "gen-self", "fusion"),
    "evidence generic": ("evidence", "gen-self", "https://github.com/alice/more", "--type", "repo-own",
                         "--commits", "3", "--contributors", "1"),
    "calibrate-evidence-grades": ("calibrate-evidence-grades",),
    "calibrate-evidence-grades one": ("calibrate-evidence-grades", "--skill", SELF),
    "calibrate-trust-magnitude all": ("calibrate-trust-magnitude", "--all", "--yes"),
    "provenance": ("provenance", SELF, "--status", "discovered"),
    "evidence-seed": ("evidence-seed", SELF, "--source", "https://github.com/alice/more::repo-own", "--no-collectors"),
}
# Mutating verbs that are not run here, each with the reason.
NOTRUN = {
    "build": "runs `gaia dev docs`; its suite-field sync skips frozen files (scripts/generateNamedIndex.py)",
    "release": "changes version numbers only",
    "embed": "writes the embeddings artifact only",
    "ratify": "creates a generic node and a new record, refused when the id exists",
    "challenge": "writes inside a challenge case directory only",
    "arbor": "writes registry/arbor only",
}


def test_the_fixture_freezes_what_the_tests_assume(root):
    from gaia_cli.commands.dev.helpers import namedFrozenIds
    assert namedFrozenIds(str(root)) == FROZEN


@pytest.mark.parametrize("case", REFUSED)
def test_a_verb_aimed_at_a_frozen_record_refuses_and_writes_nothing(root, monkeypatch, capsys, case):
    before = snapshot(root)
    code = run(root, monkeypatch, *REFUSED[case])
    out = capsys.readouterr()
    assert snapshot(root) == before
    assert code != 0, out.out + out.err
    assert "frozen" in (out.out + out.err).lower(), out.out + out.err


def test_a_refused_removal_never_asks_for_confirmation(root, monkeypatch, capsys):
    import gaia_cli.commands.dev.build as build
    import gaia_cli.commands.dev.merge as merge

    def asked(*_args):
        raise AssertionError("asked to confirm a change that must be refused")

    monkeypatch.setattr(build, "_confirm_destructive", asked)
    monkeypatch.setattr(merge, "_confirm_destructive", asked)
    assert run(root, monkeypatch, "rm", SELF) != 0
    assert run(root, monkeypatch, "merge", LIVE, SELF, "--named") != 0
    assert run(root, monkeypatch, "split", "gen-self", "gen-a") != 0


@pytest.mark.parametrize("case", KEEPS)
def test_a_verb_that_works_near_a_frozen_record_keeps_its_bytes(root, monkeypatch, capsys, case):
    frozen = {f"registry/named/{sid}.md" for sid in FROZEN}
    before = {path: data for path, data in snapshot(root).items() if path in frozen}
    code = run(root, monkeypatch, *KEEPS[case])
    out = capsys.readouterr()
    assert {path: data for path, data in snapshot(root).items() if path in frozen} == before
    assert code == 0, out.out + out.err


@pytest.mark.parametrize("argv", [
    ("merge", LIVE, "bob/other", "--named", "--yes"),
    ("merge", "gen-spare", "gen-live", "--yes"),
    ("split", "gen-live", "gen-a", "gen-b", "--yes"),
    ("rename", "gen-live", "gen-new"),
    ("rm", "bob/other", "--yes", "--reason", "test"),
    ("verify", LIVE, "--index", "0"),
    ("verify-tier", LIVE),
], ids=lambda argv: " ".join(argv[:2]))
def test_records_that_are_not_frozen_still_change(root, monkeypatch, capsys, argv):
    before = snapshot(root)
    code = run(root, monkeypatch, *argv)
    out = capsys.readouterr()
    assert code == 0, out.out + out.err
    assert snapshot(root) != before


def test_every_mutating_verb_has_a_row_here():
    tree = ast.parse(Path(dev.__file__).read_text(encoding="utf-8"))
    listed = [node.value for node in ast.walk(tree) if isinstance(node, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == "MUTATING_DEV_COMMANDS" for t in node.targets)]
    assert len(listed) == 1
    mutating = ast.literal_eval(listed[0]) | {"support", "arbor"}
    covered = {argv[0] for argv in [*REFUSED.values(), *KEEPS.values()]} | set(NOTRUN)
    assert mutating - covered == set()
