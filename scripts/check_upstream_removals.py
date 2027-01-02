#!/usr/bin/env python3
"""Find named skills whose file is gone from the author's default branch (#2836).

A link fixed to a commit still opens after the author deletes the skill, and the
upstream watcher follows only suites with GitHub releases. This check clones every
linked repository once, without file contents and without the GitHub API, and looks for
each recorded path in the default branch.

A link fixed to a commit can also fall behind: the file is still there, but the author
has changed it since. For those links the recorded commit is fetched too, and the Git
object ids of the file and its folder are compared. A fixed link can be on purpose.

It reads and reports. It changes no record and freezes nothing: what happened to a
skill (moved, renamed, merged, deleted) is for a steward to find out. Frozen skills are
skipped, because their dead links are expected. A repository that cannot be cloned is
"couldn't check", never "gone", and when too many cannot be cloned there is no report.

Usage: python3 scripts/check_upstream_removals.py [--output DIR]
Exit codes: 0 checked, 1 too many repositories could not be read (no report written).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

import yaml  # noqa: E402

from gaia_cli.frontmatter import splitRecordFences  # noqa: E402
from gaia_cli.frozen import registryFrozenIds  # noqa: E402
from installability import canonical_source_route  # noqa: E402

WORKERS = 8
ATTEMPTS = 2
CLONE_SECONDS = 120
# Largest share of repositories that may be unreadable before the run says nothing.
MAX_UNREAD = 0.25
MAX_PLACES = 3
OWNER = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})")
REPO = re.compile(r"[A-Za-z0-9._-]{1,100}")
COMMIT = re.compile(r"[0-9a-f]{40}")
# Paths come from other people's repositories and are printed in an issue.
PRINTABLE = re.compile(r"[A-Za-z0-9 ._/+@()-]{1,200}")


@dataclass(frozen=True)
class Link:
    skillId: str
    level: str
    repo: str
    path: str
    commit: str  # empty when the link follows a branch

    @property
    def pinned(self) -> bool:
        return bool(self.commit)


@dataclass
class Report:
    skills: int = 0
    repos: int = 0
    frozen: int = 0
    fixed: int = 0
    gone: list[dict] = field(default_factory=list)
    older: list[dict] = field(default_factory=list)
    unread: list[dict] = field(default_factory=list)
    unreadCommits: list[dict] = field(default_factory=list)
    unusable: list[str] = field(default_factory=list)


def readLink(meta: dict) -> Link | None:
    """The repository and path a record links to; None when the link names no path in one."""
    url = (meta.get("links") or {}).get("github")
    if not isinstance(url, str):
        return None
    try:
        route = canonical_source_route(url)
    except ValueError:
        return None
    owner, repo, path = route["owner"], route["repo"], route["entrypoint"].strip("/")
    if not OWNER.fullmatch(owner) or not REPO.fullmatch(repo) or repo in {".", ".."} or not path:
        return None
    ref = route["ref"] or ""
    return Link(str(meta["id"]), str(meta.get("level") or ""), f"{owner}/{repo}", path, ref if COMMIT.fullmatch(ref) else "")


def readRecords(root: Path) -> list[dict]:
    records = []
    for path in sorted((root / "registry" / "named").rglob("*.md")):
        frontmatter = splitRecordFences(path.read_text(encoding="utf-8-sig"))[0]
        meta = yaml.safe_load(frontmatter) if frontmatter is not None else None
        if isinstance(meta, dict) and meta.get("id"):
            records.append(meta)
    return records


def git(*argv: str) -> bytes:
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_LFS_SKIP_SMUDGE": "1"}
    return subprocess.run(["git", *argv], check=True, capture_output=True, timeout=CLONE_SECONDS, env=env).stdout


def listTree(folder: Path, ref: str) -> dict[str, str]:
    """Every file and folder at ``ref`` with its Git object id."""
    rows = git("-C", str(folder), "ls-tree", "-r", "-t", "-z", ref).decode("utf-8", "replace").split("\0")
    return {path: head.split(" ")[2] for head, _, path in (row.partition("\t") for row in rows if row)}


def listFiles(repo: str, folder: Path, base: str = "https://github.com/") -> dict[str, str]:
    """The tree of the repository's default branch, from one light clone."""
    git("clone", "--quiet", "--bare", "--depth", "1", "--filter=blob:none", "--no-tags", "--", base + repo, str(folder))
    return listTree(folder, "HEAD")


def listCommit(folder: Path, commit: str) -> tuple[dict[str, str], str]:
    """The tree and date of one recorded commit, fetched into the light clone."""
    git("-C", str(folder), "fetch", "--quiet", "--depth", "1", "--filter=blob:none", "--no-tags", "origin", commit)
    return listTree(folder, commit), git("-C", str(folder), "log", "-1", "--format=%cs", commit).decode().strip()


def attempt(work):
    """The result of ``work``, tried ATTEMPTS times, or None and the last error."""
    error = ""
    for _ in range(ATTEMPTS):
        try:
            result = work()
        except subprocess.CalledProcessError as exc:
            error = ((exc.stderr or b"").decode("utf-8", "replace").strip().splitlines() or ["git failed"])[-1]
        except (subprocess.TimeoutExpired, OSError) as exc:
            error = type(exc).__name__
        else:
            if result:
                return result, ""
            error = "the default branch is empty"
    return None, error


def readRepository(repo: str, links: list[Link], fetch) -> tuple[dict[str, str] | None, str, dict]:
    """The default branch, why it could not be read, and the recorded commits (None: could not be read)."""
    with tempfile.TemporaryDirectory(prefix="gaia-upstream-") as scratch:
        folders = (Path(scratch) / str(n) for n in range(ATTEMPTS))
        clone = [Path(scratch)]

        def cloneOnce() -> dict[str, str]:
            clone[0] = next(folders)
            return fetch(repo, clone[0])

        files, error = attempt(cloneOnce)
        commits = {}
        for commit in sorted({link.commit for link in links if files and link.pinned and link.path in files}):
            commits[commit] = attempt(lambda: listCommit(clone[0], commit))[0]
    return files, error, commits


def difference(link: Link, now: dict[str, str], then: dict[str, str]) -> str | None:
    """"file", "folder" or "" for what differs from the recorded commit; None when that commit lacks the path."""
    if link.path not in then:
        return None
    file = link.path
    inside = f"{link.path}/SKILL.md"
    if inside in now or inside in then:  # the link names the skill's folder
        file = inside
    if now.get(file) != then.get(file):
        return "file"
    folder = file.rpartition("/")[0]  # empty at the top of a repository, where everything else is another matter
    return "folder" if folder and now.get(folder) != then.get(folder) else ""


def otherPlaces(link: Link, files: dict[str, str]) -> list[str]:
    """Files with the skill's folder and file name elsewhere: a move to look at first."""
    parts = link.path.split("/")
    if len(parts) < 2:
        return []
    tail = "/" + "/".join(parts[-2:]).lower()
    return sorted(name for name in files if ("/" + name.lower()).endswith(tail) and PRINTABLE.fullmatch(name))[:MAX_PLACES]


def check(records: list[dict], frozen: set[str], fetch=listFiles) -> Report:
    report = Report()
    byRepo: dict[str, list[Link]] = {}
    for meta in records:
        if meta["id"] in frozen:
            report.frozen += 1
            continue
        if not (meta.get("links") or {}).get("github"):
            continue
        link = readLink(meta)
        if link is None:
            report.unusable.append(str(meta["id"]))
            continue
        byRepo.setdefault(link.repo.lower(), []).append(link)
    names = [links[0].repo for _, links in sorted(byRepo.items())]
    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(lambda name: readRepository(name, byRepo[name.lower()], fetch), names))
    for name, (files, error, commits) in zip(names, results):
        links = byRepo[name.lower()]
        report.repos += 1
        report.skills += len(links)
        if files is None:
            report.unread.append({"repo": name, "skills": sorted(link.skillId for link in links), "error": error[:200]})
            continue
        for link in sorted(links, key=lambda item: item.skillId):
            if link.path not in files:
                report.gone.append({**asdict(link), "pinned": link.pinned, "otherPlaces": otherPlaces(link, files)})
            elif link.pinned:
                report.fixed += 1
                then = commits.get(link.commit)
                changed = difference(link, files, then[0]) if then else None
                if changed is None:
                    report.unreadCommits.append(asdict(link))
                elif changed:
                    report.older.append({**asdict(link), "date": then[1], "changed": changed})
    if report.repos and len(report.unread) / report.repos > MAX_UNREAD:
        raise RuntimeError(f"{len(report.unread)} of {report.repos} repositories could not be read; no report written")
    return report


def cell(text: str) -> str:
    return f"`{text}`" if PRINTABLE.fullmatch(text) else "(name not shown)"


def toMarkdown(report: Report) -> str:
    lines = [
        "<!-- gaia-upstream-removals -->",
        f"Checked {report.skills} linked skills in {report.repos} repositories. "
        f"**{len(report.gone)}** have no file at the recorded path on the author's default branch. "
        f"{report.frozen} frozen skills were skipped.",
        "",
        "A missing file means something changed upstream, not that the record is wrong. Look in the repository's Git "
        "history before acting: a move or a rename gets a new link, and a freeze or a removal is the founder's call.",
    ]
    if report.gone:
        lines += ["", "| Skill | Level | Repository | Recorded path | Link | Same name elsewhere |", "|---|---|---|---|---|---|"]
        for row in report.gone:
            places = ", ".join(cell(place) for place in row["otherPlaces"]) or "none found"
            link = "fixed to a commit, still opens" if row["pinned"] else "follows a branch"
            lines.append(f"| {cell(row['skillId'])} | {row['level']} | {cell(row['repo'])} | {cell(row['path'])} | {link} | {places} |")
    if report.older:
        lines += [
            "", "### Fixed to an older version", "",
            f"{report.fixed} links are fixed to a commit and their file is still there. In **{len(report.older)}** of them "
            "the author's default branch differs from the recorded commit. A fixed link can be on purpose, so this is only "
            "a list: nothing here says that a link or a rating should change.",
            "", "| Skill | Level | Recorded commit | Date | What differs today |", "|---|---|---|---|---|",
        ]
        for row in report.older:
            changed = "the skill's file" if row["changed"] == "file" else "only other files in its folder"
            lines.append(f"| {cell(row['skillId'])} | {row['level']} | {cell(row['commit'][:12])} | {row['date']} | {changed} |")
    if report.unreadCommits:
        lines += ["", "### Couldn't check the recorded commit", "", "The commit could not be fetched, or does not hold the recorded path.", ""]
        lines += [f"- {cell(row['skillId'])}: {cell(row['commit'][:12])} in {cell(row['repo'])}" for row in report.unreadCommits]
    if report.unread:
        lines += ["", "### Couldn't check", "", "These repositories could not be cloned in this run, so nothing is known about their skills.", ""]
        lines += [f"- {cell(row['repo'])}: {', '.join(cell(sid) for sid in row['skills'])}" for row in report.unread]
    if report.unusable:
        lines += ["", "### Links without a path in a repository", "", ", ".join(cell(sid) for sid in sorted(report.unusable))]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None, root: Path = ROOT, fetch=listFiles) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, help="folder for upstream-removals.json and upstream-removals.md")
    args = parser.parse_args(argv)
    records = readRecords(root)
    try:
        report = check(records, registryFrozenIds(records, str(root)), fetch)
    except RuntimeError as exc:
        print(f"upstream removals: {exc}", file=sys.stderr)
        return 1
    text = toMarkdown(report)
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)
        (args.output / "upstream-removals.json").write_text(json.dumps(asdict(report), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (args.output / "upstream-removals.md").write_text(text, encoding="utf-8")
    print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
