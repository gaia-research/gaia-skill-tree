"""The upstream removal check, on local repositories and without a network (#2836)."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
import yaml

from scripts import check_upstream_removals as cur

PIN = "a" * 40


def git(folder: Path, *argv: str) -> str:
    return subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *argv],
                          check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def upstream(tmp_path) -> Path:
    """`alice/skills`: `kept` stays, `gone` is deleted and `moved` changes folder in the last commit."""
    repo = tmp_path / "upstream/alice/skills"
    repo.mkdir(parents=True)
    git(repo, "init", "-q", "-b", "trunk")
    for name in ("kept", "gone", "moved"):
        (repo / name).mkdir()
        (repo / name / "SKILL.md").write_text(name, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "first")
    git(repo, "config", "uploadpack.allowFilter", "true")
    git(repo, "rm", "-qr", "gone")
    (repo / "more").mkdir()
    git(repo, "mv", "moved", "more/moved")
    git(repo, "commit", "-qm", "second")
    return tmp_path / "upstream"


def record(root: Path, sid: str, url: str | None, **extra) -> None:
    path = root / "registry/named" / f"{sid}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    meta = {"id": sid, "status": "named", "level": "2★", "links": {"github": url} if url else {}, **extra}
    path.write_text(f"---\n{yaml.safe_dump(meta, allow_unicode=True)}---\n\nBody.\n", encoding="utf-8")


def link(path: str, ref: str = "trunk", repo: str = "alice/skills", kind: str = "blob") -> str:
    return f"https://github.com/{repo}/{kind}/{ref}/{path}"


def run(root: Path, upstream: Path, *argv: str) -> int:
    return cur.main(list(argv), root, lambda repo, folder: cur.listFiles(repo, folder, upstream.as_uri() + "/"))


def test_a_deleted_file_is_found_behind_a_branch_link_and_a_pinned_one(tmp_path, upstream):
    record(tmp_path, "alice/kept", link("kept/SKILL.md"))
    record(tmp_path, "alice/folder", link("kept", kind="tree"))
    record(tmp_path, "alice/gone", link("gone/SKILL.md"))
    record(tmp_path, "alice/pinned", link("gone/SKILL.md", ref=PIN))
    record(tmp_path, "alice/moved", link("moved/SKILL.md"))
    record(tmp_path, "alice/unlinked", None)
    assert run(tmp_path, upstream, "--output", str(tmp_path / "out")) == 0
    report = json.loads((tmp_path / "out/upstream-removals.json").read_text(encoding="utf-8"))
    assert (report["skills"], report["repos"], report["unread"], report["unusable"]) == (5, 1, [], [])
    assert {row["skillId"]: (row["path"], row["pinned"], row["otherPlaces"]) for row in report["gone"]} == {
        "alice/gone": ("gone/SKILL.md", False, []),
        "alice/pinned": ("gone/SKILL.md", True, []),
        "alice/moved": ("moved/SKILL.md", False, ["more/moved/SKILL.md"]),
    }
    text = (tmp_path / "out/upstream-removals.md").read_text(encoding="utf-8")
    assert text.startswith("<!-- gaia-upstream-removals -->\n") and "**3** have no file" in text
    assert "fixed to a commit, still opens" in text and "`more/moved/SKILL.md`" in text


def test_frozen_skills_are_skipped_also_through_a_frozen_suite(tmp_path, upstream, capsys):
    event = [{"action": "upstream_deprecated", "timestamp": "2026-01-01T00:00:00Z"}]
    record(tmp_path, "alice/gone", link("gone/SKILL.md"), timeline=event, installable=False)
    record(tmp_path, "alice/suite", None, frozen=True, installable=False, suiteComponents=["alice/member"])
    record(tmp_path, "alice/member", link("gone/SKILL.md"))
    record(tmp_path, "alice/live", link("gone/SKILL.md"))
    assert run(tmp_path, upstream) == 0
    out = capsys.readouterr().out
    assert "alice/live" in out and "3 frozen skills were skipped" in out
    assert "alice/gone" not in out and "alice/member" not in out


def test_a_repository_that_cannot_be_cloned_is_not_called_gone(tmp_path, upstream):
    for n in range(3):
        record(tmp_path, f"alice/kept{n}", link("kept/SKILL.md", repo=f"ok{n}/skills"))
    record(tmp_path, "alice/lost", link("x/SKILL.md", repo="nobody/missing"))
    tried: list[str] = []

    def fetch(repo, folder):
        tried.append(repo)
        return cur.listFiles("alice/skills" if repo.startswith("ok") else repo, folder, upstream.as_uri() + "/")

    records = cur.readRecords(tmp_path)
    report = cur.check(records, set(), fetch)
    assert report.gone == [] and tried.count("nobody/missing") == cur.ATTEMPTS
    assert [(row["repo"], row["skills"]) for row in report.unread] == [("nobody/missing", ["alice/lost"])]
    assert "Couldn't check" in cur.toMarkdown(report)


def test_too_many_unreadable_repositories_stop_the_report(tmp_path, upstream, capsys):
    record(tmp_path, "alice/kept", link("kept/SKILL.md"))
    record(tmp_path, "alice/lost", link("x/SKILL.md", repo="nobody/missing"))
    assert run(tmp_path, upstream, "--output", str(tmp_path / "out")) == 1
    assert "1 of 2 repositories" in capsys.readouterr().err and not (tmp_path / "out").exists()


@pytest.mark.parametrize("url", [
    "https://github.com/--upload-pack=x/skills/blob/main/a/SKILL.md",
    "https://github.com/alice/../blob/main/a/SKILL.md",
    "https://github.com/ali ce/skills/blob/main/a/SKILL.md",
    "https://github.com/alice/sk;ills/blob/main/a/SKILL.md",
    "https://example.com/alice/skills/blob/main/a/SKILL.md",
    "https://user:pw@github.com/alice/skills/blob/main/a/SKILL.md",
    "https://github.com/alice/skills",
    "https://github.com/alice/skills/tree/main",
    7,
])
def test_an_unusable_link_never_reaches_git(url):
    def fetch(*_):
        raise AssertionError("cloned")

    report = cur.check([{"id": "alice/odd", "links": {"github": url}}], set(), fetch)
    assert report.unusable == ["alice/odd"] and report.repos == 0


def test_one_repository_is_cloned_once_whatever_the_case(tmp_path):
    seen: list[str] = []

    def fetch(repo, folder):
        seen.append(repo)
        return {"a": "1", "a/SKILL.md": "2"}

    records = [{"id": f"alice/{n}", "links": {"github": link("a/SKILL.md", repo=repo)}}
               for n, repo in enumerate(("alice/skills", "Alice/Skills"))]
    assert cur.check(records, set(), fetch).gone == [] and len(seen) == 1


def test_a_strange_upstream_path_is_not_printed():
    files = {"new/a|b`@x/SKILL.md": "1", "new/ok/SKILL.md": "2"}
    odd = cur.Link("alice/odd", "2★", "alice/skills", "a|b`@x/SKILL.md", "")
    assert cur.otherPlaces(odd, files) == []
    report = cur.Report(skills=1, repos=1, gone=[{"skillId": "alice/odd", "level": "2★", "repo": "alice/skills",
                                                  "path": odd.path, "pinned": False, "otherPlaces": []}])
    assert "a|b" not in cur.toMarkdown(report)


@pytest.fixture
def aged(upstream) -> tuple[Path, str]:
    """`alice/skills` again, with three skills recorded at a commit that the author has moved on from."""
    repo = upstream / "alice/skills"
    for name in ("same", "edited", "helped"):
        (repo / name).mkdir()
        (repo / name / "SKILL.md").write_text(name, encoding="utf-8")
        (repo / name / "help.md").write_text("one", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "recorded", "--date", "2026-03-04T12:00:00Z")
    commit = git(repo, "rev-parse", "HEAD")
    (repo / "edited/SKILL.md").write_text("new words", encoding="utf-8")
    (repo / "helped/help.md").write_text("two", encoding="utf-8")
    git(repo, "commit", "-qam", "later")
    git(repo, "config", "uploadpack.allowAnySHA1InWant", "true")
    return upstream, commit


def test_a_fixed_link_that_fell_behind_is_listed_with_what_changed(tmp_path, aged):
    upstream, commit = aged
    for name in ("same", "edited", "helped"):
        record(tmp_path, f"alice/{name}", link(f"{name}/SKILL.md", ref=commit))
        record(tmp_path, f"alice/{name}-folder", link(name, ref=commit, kind="tree"))
        record(tmp_path, f"alice/{name}-branch", link(f"{name}/SKILL.md"))
    record(tmp_path, "alice/frozen", link("edited/SKILL.md", ref=commit), frozen=True, installable=False)
    assert run(tmp_path, upstream, "--output", str(tmp_path / "out")) == 0
    report = json.loads((tmp_path / "out/upstream-removals.json").read_text(encoding="utf-8"))
    assert {row["skillId"]: row["changed"] for row in report["older"]} == {
        "alice/edited": "file", "alice/edited-folder": "file", "alice/helped": "folder", "alice/helped-folder": "folder"}
    assert (report["fixed"], report["gone"], report["unreadCommits"]) == (6, [], [])
    assert {row["commit"] for row in report["older"]} == {commit}
    text = (tmp_path / "out/upstream-removals.md").read_text(encoding="utf-8")
    assert "### Fixed to an older version" in text and "can be on purpose" in text and commit[:12] in text
    assert "alice/same" not in text and "alice/frozen" not in text


def test_a_commit_that_cannot_be_fetched_is_not_called_older(tmp_path, aged):
    upstream, commit = aged
    record(tmp_path, "alice/lost", link("same/SKILL.md", ref=PIN))
    record(tmp_path, "alice/other", link("more/moved/SKILL.md", ref=git(upstream / "alice/skills", "rev-list", "--max-parents=0", "HEAD")))
    assert run(tmp_path, upstream, "--output", str(tmp_path / "out")) == 0
    report = json.loads((tmp_path / "out/upstream-removals.json").read_text(encoding="utf-8"))
    assert [row["skillId"] for row in report["unreadCommits"]] == ["alice/lost", "alice/other"] and report["older"] == []
    assert "Couldn't check the recorded commit" in (tmp_path / "out/upstream-removals.md").read_text(encoding="utf-8")


def test_a_skill_at_the_top_of_a_repository_compares_its_file_only():
    top = cur.Link("alice/top", "2★", "alice/skills", "SKILL.md", PIN)
    assert cur.difference(top, {"SKILL.md": "1", "x": "2"}, {"SKILL.md": "1", "x": "3"}) == ""
    assert cur.difference(top, {"SKILL.md": "1"}, {"SKILL.md": "2"}) == "file"


def test_the_workflow_writes_issues_only_and_finds_its_issue_by_the_marker():
    text = (cur.ROOT / ".github/workflows/upstream-removals.yml").read_text(encoding="utf-8")
    flow = yaml.safe_load(text)
    assert flow["permissions"] == {"contents": "read"}
    assert flow["jobs"]["check"]["permissions"] == {"contents": "read", "issues": "write"}
    assert cur.toMarkdown(cur.Report()).splitlines()[0] in text
    assert flow[True]["schedule"][0]["cron"].split()[0] != "0"
