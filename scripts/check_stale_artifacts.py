#!/usr/bin/env python3
"""Fail a branch that would put back an old copy of a generated file (#2500).

`build_docs.py --check` does not fail on every generated file. For badges, share
cards, the OKF bundle and trending it only warns. The graph files, the 3D layout,
the weekly reports, the published schemas and the registry and skill-tree pages it
does not compare at all. In the named index, the ledger and the API files it forgives
routine drift. And CI does not run it for most pull requests that change only docs/.
So a merge that keeps the branch's old copy can pass CI and roll the published site
back. This guard compares git history and never rebuilds anything.

Two rules, used by CI (.github/workflows/stale-artifact-guard.yml) and by
`scripts/review_meta_close.py check`:

  1. No branch may restore a state that the base already replaced. A guarded file
     that differs between base and head fails when
       - its bytes equal an earlier published version (this includes bringing
         back a file the base removed), or
       - a merge kept the branch's side of something the base had changed, added
         or removed since that side diverged, and the head still has it.
  2. A review/meta/* branch may not change docs/api/v1/trending/** at all. A copy
     that equals the base's or main's current one is not a change.

A new regeneration passes rule 1, and so does removing a file that was already
published when the branch started. A file whose bytes differ only because the
branch is behind its base passes too: merging keeps the base's copy.

A merge that kept the branch's side is judged by content, because a correct rebuild
can give the same bytes the branch had before the merge. JSON is compared value by
value and other text line by line. Everything the base changed must be in the kept
copy; only a build date or release version may be newer instead. Trending, the 3D
layout and images cannot be judged that way, so there the kept copy always fails.

One case is only reported and left to `--check`: a file where everything that goes
back is something `--check` never forgives. That is any part of a contributor page,
the sitemap, or an Arbor or challenge file, and in docs/api/v1 for example the Origin
flag, or the file itself. It then fails unless that is a correct build of the
branch's own sources, for example when a new skill takes Origin and another skill's
file returns to earlier bytes. Trust numbers, counters, notes and dates in
docs/api/v1 are not left to it, and neither are the design tokens. This applies only
if the branch changed the sources, because otherwise CI may not run `--check`.

Limits. When both sides changed the same value and the branch's value is right, the
guard cannot tell and fails. A maintainer then adds the `allow-artifact-rollback`
label, which turns rule 1 findings into warnings; the same label covers an old state
that is intended, for example a badge after a rank correction is undone. Rule 2 has
no such switch in CI. A merge that combined both sides of one file is judged only
while the file is still the merge's own result and has no value that neither side had,
because anything else is a rebuild. A rebase, a squash or a plain commit can put the
branch's own regeneration, never published before, over a newer copy from the base.
Without a merge that had both copies this looks like a new build, so it passes. Two
kinds of output are not covered: pages written by hand that hold generated parts, such
as docs/index.html, because going back to an earlier page can be an edit; and
registry/arbor/, because `--check` compares it and always runs in CI when it changes.

Automated release branches (chore/auto-release-* in this repository, never in a fork)
rebuild every file from the base's own sources, so an earlier version is a warning
there; a merge that kept an old copy still fails.

Usage:
  python scripts/check_stale_artifacts.py                        # HEAD vs origin/main
  python scripts/check_stale_artifacts.py --base REF --head REF

CI passes the branch, repositories and labels through HEAD_BRANCH, HEAD_REPO,
BASE_REPO and PR_LABELS.

Exit codes: 0 clean / 1 stale files found / 2 could not check (fails closed).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

TRENDING_PREFIX = "docs/api/v1/trending/"
API_PREFIX = "docs/api/v1/"
STRICT_BRANCH_PREFIX = "review/meta/"
RELEASE_BRANCH_PREFIX = "chore/auto-release-"
ROLLBACK_LABEL = "allow-artifact-rollback"

# Generated paths that build_docs.py --check never fails on: the steps in
# WARNONLYSTEPS, and outputs it does not compare. One is easy to miss: the benchmark step
# skips files that no current evidence row produces. SKILL_TREE_PAGE below belongs here
# too. docs/css/tokens.css is the exception: --check compares it, but it stays here so
# that an old copy is never left to that check.
WARN_ONLY = (
    "docs/api/v1/benchmarks/",
    "docs/api/v1/reports/",
    "docs/api/v1/trending/",
    "docs/badges/",
    "docs/css/tokens.css",
    "docs/experiments/ml-graph-viz/layouts_3d.json",
    "docs/graph/gaia.gexf",
    "docs/graph/gaia.json",
    "docs/graph/gaia.svg",
    "docs/og/",
    "docs/okf/",
    "docs/reports/",
    "docs/schema/",
    "registry/combinations.md",
    "registry/real-skills.html",
    "registry/real-skills.md",
    "registry/registry.md",
)
# The page beside each contributor's skill-tree.json, which is source data.
SKILL_TREES = "skill-trees/"
SKILL_TREE_PAGE = re.compile(rf"{SKILL_TREES}[^/]+/skill-tree\.md")
# A warning or nothing for routine drift (dates, trust numbers, version stamps), an
# error otherwise.
ROUTINE_DRIFT = (
    "docs/api/v1/",
    "docs/graph/arbor/identity.json",
    "docs/graph/arbor/skill-index.json",
    "docs/graph/installability/index.json",
    "docs/graph/ledger/data.json",
    "docs/graph/named/index.json",
    "docs/tree.md",
)
# Any difference is an error, but only where CI runs --check: see API_SOURCES.
COMPARED = (
    "docs/api/v1/challenges/",
    "docs/graph/arbor/edges.json",
    "docs/graph/arbor/runtime/",
    "docs/graph/challenges/",
    "docs/sitemap.xml",
    "docs/named/records/",
    "docs/u/",
)
GUARDED = WARN_ONLY + ROUTINE_DRIFT + COMPARED
# Written by hand.
NOT_GUARDED = ("docs/badges/index.html", "docs/api/v1/openapi.json")
# A rolling window, a layout that differs on every run, and images: the content does
# not show whether the base's change is in there.
NOT_COMPARABLE = (TRENDING_PREFIX, "docs/experiments/ml-graph-viz/layouts_3d.json")
IMAGES = (".png", ".jpg", ".webp")

# Sources of docs/api/v1 and COMPARED. validate.yml runs --check on every pull request
# that changes one of them.
API_SOURCES = ("registry", "scripts", "src/gaia_cli")
# Everything --check can forgive in an API file (gaia_cli/trustFreshness.py). It fails
# on any other difference between the file and a fresh build.
FORGIVEN_KEYS = frozenset({
    "comments", "downloads", "generatedAt", "likes", "notes", "prestigeScore",
    "registryGeneratedAt", "stars", "topSkill", "trustMagnitude", "trustNumber",
    "typeBreakdown", "updatedAt", "version", "views",
})
# Skills move between these pages when their order changes, and --check forgives that.
API_PAGE = re.compile(r"docs/api/v1/skills/(index|page-\d+)\.json")
# What tells the rows of a list apart, best first.
ROW_NAMES = (("id",), ("handle",), ("skillId",), ("type", "source"))

BUILD_DATE = r"\d{4}-\d{2}-\d{2}(?:T[\d:.]+Z)?"
RELEASE = r"\d+\.\d+\.\d+"
STAMP = re.compile(rf"{BUILD_DATE}|{RELEASE}")
TEXT_STAMP = re.compile(
    rf'(?:(?<=lastmodifieddate=")|(?<=data-snapshot=")|(?<=generated )|(?<=gaia\.json on )'
    rf'|(?<=\*\*Last Updated:\*\* )){BUILD_DATE}'
    rf'|(?:(?<=\?v=)|(?<=GAIA_VERSION = ")){RELEASE}')

# Where something stands in a file: the keys that lead to a JSON value, or a line with
# the lines above it.
Place = tuple[str, ...]
WHOLE_FILE: Place = ("the whole file",)
UNKNOWN: Place = ("not comparable",)
UNNAMED_ROW = "a row"

OLD_VERSION = "earlier version"
KEPT_IN_MERGE = "kept in a merge"
LEFT_TO_CHECK = "left to --check"


class CannotCheck(Exception):
    """The answer needs history, a ref or a file version that is not available."""


@dataclass(frozen=True)
class Finding:
    path: str
    kind: str
    reason: str


@dataclass(frozen=True)
class Suspect:
    """A merge result that may lack a change of the base. Blob ids, None = no file."""
    path: str
    reason: str
    byContent: bool       # False: the blob ids alone settle it
    side: str | None      # the branch's side of the merge
    started: str | None   # where that side and the base diverged
    onBase: str | None    # the base's copy that was merged


def run(repo: Path, *args: str, stdin: str = "") -> bytes:
    done = subprocess.run(["git", *args], cwd=repo, input=stdin.encode(), capture_output=True, check=False)
    if done.returncode != 0:
        detail = done.stderr.decode("utf-8", "replace").strip() or f"exit {done.returncode}"
        raise CannotCheck(f"git {' '.join(args[:2])} failed: {detail}")
    return done.stdout


def git(repo: Path, *args: str) -> str:
    return run(repo, *args).decode("utf-8", "surrogateescape")


def isGuarded(path: str) -> bool:
    if path.startswith(SKILL_TREES):
        return SKILL_TREE_PAGE.fullmatch(path) is not None
    return path.startswith(GUARDED) and not path.startswith(NOT_GUARDED)


def pathspecs() -> list[str]:
    return [p.rstrip("/") for p in (*GUARDED, SKILL_TREES)]


def resolveCommit(repo: Path, ref: str) -> str:
    """Commit id of `ref`. `origin/x` means the remote branch, never a tag of that name."""
    names = [f"refs/remotes/{ref}", ref] if ref.startswith("origin/") else [ref]
    for name in names:
        try:
            return git(repo, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{name}^{{commit}}").strip()
        except CannotCheck:
            pass
    raise CannotCheck(f"there is no commit named {shown(ref)}")


def shown(ref: str) -> str:
    return ref.removeprefix("refs/remotes/")


@lru_cache(maxsize=512)
def commitFiles(repo: Path, commit: str, specs: tuple[str, ...]) -> dict[str, str]:
    """Path -> blob id of the files under `specs` in one commit."""
    files = {}
    for entry in git(repo, "ls-tree", "-r", "-z", commit, "--", *specs).split("\0"):
        if entry:
            meta, path = entry.split("\t", 1)
            files[path] = meta.split()[2]
    return files


def indexFiles(repo: Path, specs: tuple[str, ...]) -> dict[str, str]:
    """The same for the index, i.e. for what the next commit will hold."""
    files = {}
    for entry in git(repo, "ls-files", "--stage", "-z", "--", *specs).split("\0"):
        if entry:
            meta, path = entry.split("\t", 1)
            blob, stage = meta.split()[1:3]
            if stage != "0":
                raise CannotCheck(f"unresolved merge conflict in {path}")
            files[path] = blob
    return files


@lru_cache(maxsize=512)
def commitState(repo: Path, commit: str) -> dict[str, str]:
    """Guarded path -> blob id in one commit."""
    return {p: b for p, b in commitFiles(repo, commit, tuple(pathspecs())).items() if isGuarded(p)}


@dataclass(frozen=True)
class Proposal:
    """What the branch wants to publish: a commit, or the commit the index would make now."""
    tips: tuple[str, ...]      # the commit itself, or the parents of the pending one
    state: dict[str, str]      # guarded path -> blob id
    sources: dict[str, str]    # the same for API_SOURCES


def proposedCommit(repo: Path, commit: str) -> Proposal:
    return Proposal((commit,), commitState(repo, commit), commitFiles(repo, commit, API_SOURCES))


def pendingCommit(repo: Path) -> Proposal:
    """During a merge the parents are HEAD and MERGE_HEAD, so files that merely
    arrive from the base are not counted as the branch's own."""
    tips = [resolveCommit(repo, "HEAD")]
    pending = repo / git(repo, "rev-parse", "--git-path", "MERGE_HEAD").strip()
    if pending.is_file():
        tips += pending.read_text(encoding="utf-8").split()
    state = {p: b for p, b in indexFiles(repo, tuple(pathspecs())).items() if isGuarded(p)}
    return Proposal(tuple(tips), state, indexFiles(repo, API_SOURCES))


def differing(left: dict, right: dict) -> set:
    return {p for p in left.keys() | right.keys() if left.get(p) != right.get(p)}


@lru_cache(maxsize=512)
def mergeBases(repo: Path, base: str, *tips: str) -> tuple[str, ...]:
    """Newest base commits the tips already contain. Several tips are treated as
    the parents of one merge commit, which is what an unfinished merge is."""
    done = subprocess.run(
        ["git", "merge-base", "--all", base, *tips], cwd=repo,
        capture_output=True, text=True, check=False,
    )
    if done.returncode != 0 or not done.stdout.split():
        raise CannotCheck(f"no common history between {base[:12]} and {tips[0][:12]}")
    return tuple(done.stdout.split())


def requireFullHistory(repo: Path) -> None:
    if git(repo, "rev-parse", "--is-shallow-repository").strip() != "false":
        raise CannotCheck(
            "this clone is shallow, so earlier versions cannot be seen. "
            "Run `git fetch --unshallow --filter=blob:none origin` and try again"
        )


def publishedBlobs(repo: Path, base: str, paths: set[str]) -> dict[str, dict[str, str]]:
    """Path -> {blob id: newest commit that replaced it} along the base's own line."""
    earlier: dict[str, dict[str, str]] = {}
    out = git(repo, "log", "--first-parent", "-m", "--raw", "--no-renames", "--no-abbrev",
              "-z", "--format=%x01%H", base, "--", *pathspecs())
    for block in out.split("\x01")[1:]:
        commit, _, rest = block.partition("\0")
        fields = rest.lstrip("\n\0").split("\0")
        for meta, path in zip(fields[::2], fields[1::2]):
            before = meta.split()[2]
            if path in paths and before.strip("0"):
                earlier.setdefault(path, {}).setdefault(before, commit[:12])
    return earlier


def staleFindings(repo: Path, base: str, proposal: Proposal) -> list[Finding]:
    """Rule 1. A finding of kind LEFT_TO_CHECK is information, not a failure."""
    baseState, state = commitState(repo, base), proposal.state
    changed = differing(baseState, state)
    if not changed:
        return []
    requireFullHistory(repo)
    bases = mergeBases(repo, base, *proposal.tips)
    # Same bytes as the common ancestor: the branch is only behind, and merging
    # takes the base's copy.
    changed = {p for p in changed if any(state.get(p) != commitState(repo, m).get(p) for m in bases)}
    if not changed:
        return []

    suspects = keptInMerges(repo, base, proposal, changed)
    earlier = publishedBlobs(repo, base, {p for p in changed if p in state})
    returned = {p: earlier[p][state[p]] for p in earlier if state[p] in earlier[p]}

    ownSources = all(differing(commitFiles(repo, m, API_SOURCES), proposal.sources) for m in bases)

    def leftToCheck(path: str, lost: set[Place]) -> bool:
        return ownSources and checkFails(path, lost)

    # Read every file version the verdict needs in one go.
    comparable = {p for p in returned if leftToCheck(p, {WHOLE_FILE})}
    wanted = {files[p] for p in comparable for files in (baseState, state) if p in files}
    for s in suspects:
        if s.byContent:
            wanted |= {blob for blob in (state.get(s.path), s.side, s.started, s.onBase) if blob}
    content = readBlobs(repo, wanted)

    def read(blob: str | None) -> bytes | None:
        return content[blob] if blob else None

    findings: dict[str, Finding] = {}
    for s in suspects:
        if s.path in findings and findings[s.path].kind != LEFT_TO_CHECK:
            continue
        lost = {UNKNOWN}
        if s.byContent:
            lost = lostInMerge(s.path, *map(read, (s.started, s.onBase, s.side, state.get(s.path))))
        if lost:
            kind = LEFT_TO_CHECK if leftToCheck(s.path, lost) else KEPT_IN_MERGE
            findings[s.path] = Finding(s.path, kind, s.reason)
    for path in returned.keys() - findings.keys():
        lost = {UNKNOWN}
        if path in comparable:
            lost = contradicted(path, read(baseState.get(path)), read(state[path]))
        what = "replaced" if path in baseState else "removed"
        findings[path] = Finding(path, LEFT_TO_CHECK if leftToCheck(path, lost) else OLD_VERSION,
                                 f"same bytes as an earlier version the base {what} in {returned[path]}")
    return sorted(findings.values(), key=lambda f: f.path)


def keptInMerges(repo: Path, base: str, proposal: Proposal, changed: set[str]) -> list[Suspect]:
    """Changed paths that a merge decided although the base had moved, found by blob id."""
    tips, state = proposal.tips, proposal.state
    merges: list[tuple[dict[str, str], tuple[str, ...]]] = [(state, tips)] if len(tips) > 1 else []
    for line in git(repo, "rev-list", "--merges", "--parents", *tips, f"^{base}").splitlines():
        merge, *sides = line.split()
        merges.append((commitState(repo, merge), tuple(sides)))
    known = [commitState(repo, m) for m in mergeBases(repo, base, *tips)]

    suspects: dict[Suspect, None] = {}
    for result, sides in merges:
        states = [commitState(repo, side) for side in sides]
        for side, sideState in zip(sides, states):
            # The whole file is this side's. A file missing now but present right
            # after the merge was removed later, on purpose.
            held = {p for p in changed if sideState.get(p) == state.get(p) and (p in state or p not in result)}
            # Or the merge combined the sides, and nothing rebuilt the file since.
            mixed = {p for p in changed if p in state and p in sideState and result.get(p) == state[p]
                     and not p.endswith(IMAGES) and all(s.get(p) != state[p] for s in states)}
            for origin in mergeBases(repo, base, side) if held or mixed else ():
                started = commitState(repo, origin)
                for path in held | mixed:
                    if path not in state and path in started:
                        continue  # already published when this side started: a real removal
                    for onBase in known:
                        if onBase.get(path) in (started.get(path), state.get(path)):
                            continue
                        verb = ("removed" if path not in onBase else "changed" if path in started else "added")
                        reason = (f"a merge kept the branch's side although the base had {verb} the file"
                                  if path in held else
                                  "a merge kept part of the branch's side although the base had changed it")
                        byContent = path in mixed or not (
                            path.startswith(NOT_COMPARABLE) or path.endswith(IMAGES))
                        suspects[Suspect(path, reason, byContent, sideState.get(path), started.get(path),
                                         onBase.get(path))] = None
    return list(suspects)


# ---- file contents -----------------------------------------------------------

def readBlobs(repo: Path, blobs: set[str]) -> dict[str, bytes]:
    """Contents by blob id. A partial clone gets all missing ones in one request."""
    if not blobs:
        return {}
    fetchMissing(repo, blobs)
    out, contents = run(repo, "cat-file", "--batch", stdin=oneALine(blobs)), {}
    at = 0
    while at < len(out):
        start = out.index(b"\n", at) + 1
        header = out[at:start].decode()
        fields = header.split()
        if len(fields) != 3 or fields[1] != "blob":
            raise CannotCheck(f"cannot read file version {header.strip()}")
        end = start + int(fields[2])
        contents[fields[0]], at = out[start:end], end + 1
    return contents


def oneALine(names: set[str]) -> str:
    return "".join(f"{name}\n" for name in sorted(names))


def fetchMissing(repo: Path, blobs: set[str]) -> None:
    """The request git makes for a missing object, but for all of them together. A
    failure is not fatal here: `cat-file` then asks again and reports the error."""
    remotes = subprocess.run(["git", "config", "--get-regexp", r"^remote\..*\.promisor$"],
                             cwd=repo, capture_output=True, text=True, check=False).stdout.split()
    if not remotes:
        return  # not a partial clone
    present = git(repo, "cat-file", "--batch-all-objects", "--unordered", "--batch-check=%(objectname)")
    missing = blobs.difference(present.split())
    if missing:
        remote = remotes[0].removeprefix("remote.").removesuffix(".promisor")
        subprocess.run(["git", "-c", "fetch.negotiationAlgorithm=noop", "fetch", remote, "--no-tags",
                        "--no-write-fetch-head", "--recurse-submodules=no", "--filter=blob:none", "--stdin"],
                       cwd=repo, input=oneALine(missing).encode(), capture_output=True, check=False)


def lostInMerge(path: str, started: bytes | None, onBase: bytes | None, side: bytes | None,
                now: bytes | None) -> set[Place]:
    """What the base changed since `started` and `now` does not have. If the merge
    combined the sides, a value that neither side had shows a rebuild, which is fine."""
    if onBase is None or now is None:
        return {WHOLE_FILE}
    try:
        before, base, kept, result = (facts(path, c) for c in (started, onBase, side, now))
    except ValueError:  # binary or broken: nothing to compare
        return {UNKNOWN}
    moved = differing(before, base)
    lost = {key for key in moved if not covers(result.get(key), base.get(key))}
    if side != now:
        return lost if all(result[key] in (kept.get(key), base.get(key)) for key in result) else set()
    return lost if moved else {UNKNOWN}


def contradicted(path: str, onBase: bytes | None, now: bytes) -> set[Place]:
    """Where an earlier version differs from the base's current one."""
    if onBase is None:
        return {WHOLE_FILE}
    try:
        return differing(facts(path, onBase), facts(path, now)) or {UNKNOWN}
    except ValueError:
        return {UNKNOWN}


def checkFails(path: str, lost: set[Place]) -> bool:
    """True when --check fails if any of these places is wrong in the file."""
    if path.startswith(COMPARED):
        return True
    if not path.startswith(API_PREFIX) or path.startswith(WARN_ONLY):
        return False
    if WHOLE_FILE in lost:
        return True
    unsure = FORGIVEN_KEYS | {*UNKNOWN, UNNAMED_ROW}
    return not API_PAGE.fullmatch(path) and all(unsure.isdisjoint(place) for place in lost)


def covers(mine: tuple[str, ...] | None, theirs: tuple[str, ...] | None) -> bool:
    """Same fact, or the same one with newer build stamps."""
    if mine is None or theirs is None:
        return mine is theirs
    return len(mine) == len(theirs) and all(map(notOlder, mine, theirs))


def notOlder(mine: str, theirs: str) -> bool:
    """Equal, or a later build date or release version."""
    if re.fullmatch(RELEASE, mine) and re.fullmatch(RELEASE, theirs):
        return [int(n) for n in mine.split(".")] >= [int(n) for n in theirs.split(".")]
    if re.fullmatch(BUILD_DATE, mine) and re.fullmatch(BUILD_DATE, theirs):
        return mine >= theirs
    return mine == theirs


def facts(path: str, content: bytes | None) -> dict[Place, tuple[str, ...]]:
    """What a file says, whatever the order: place -> value for JSON, and line -> the
    build stamps in it for other text."""
    if content is None:
        return {}
    text = content.decode("utf-8")
    return dict(jsonFacts(json.loads(text), ())) if path.endswith(".json") else textFacts(text)


def jsonFacts(node: object, where: tuple[str, ...]):
    if isinstance(node, dict):
        for key, value in node.items():
            if (key == "version" or key.lower().endswith("generatedat")) and STAMP.fullmatch(str(value)):
                yield (*where, key), (str(value),)
            else:
                yield from jsonFacts(value, (*where, key))
    elif isinstance(node, list):
        # Rows with a name are compared value by value, others as a whole.
        names = rowNames(node)
        for name, item in zip(names, node):
            yield from jsonFacts(item, (*where, name))
        rows = [] if names else node
        for item, count in Counter(json.dumps(row, sort_keys=True) for row in rows).items():
            yield (*where, UNNAMED_ROW if item[0] in "[{" else "", item), (str(count),)
    else:
        yield where, (json.dumps(node),)


def rowNames(rows: list) -> list[str]:
    """One distinct name per row, or nothing if there is no such name."""
    for keys in ROW_NAMES:
        if all(isinstance(row, dict) and row.keys() >= set(keys) for row in rows):
            names = [" ".join(f"{key}={row[key]}" for key in keys) for row in rows]
            if len(set(names)) == len(rows):
                return names
    return []


def textFacts(text: str) -> dict[Place, tuple[str, ...]]:
    """A line counts together with the less indented lines above it."""
    found: dict[Place, tuple[str, ...]] = {}
    above: list[tuple[int, str]] = []
    for line in text.splitlines():
        words = line.strip()
        if not words:
            continue
        indent = len(line) - len(line.lstrip())
        while above and above[-1][0] >= indent:
            above.pop()
        above.append((indent, TEXT_STAMP.sub("*", words)))
        key = tuple(part for _, part in above)
        found[key] = found.get(key, ()) + tuple(TEXT_STAMP.findall(words))
    return found


# ---- rule 2 --------------------------------------------------------------------

def trendingFindings(repo: Path, base: str, proposal: Proposal, main: str | None = None) -> list[str]:
    """Trending files the branch itself changes, adds or removes. With `main`, a copy
    that main published is fine: a branch may be ahead of its integration base."""
    paths = ownChanges(repo, base, proposal)
    if paths and main and main != base:
        paths &= ownChanges(repo, main, proposal)
    return sorted(p for p in paths if p.startswith(TRENDING_PREFIX))


def ownChanges(repo: Path, base: str, proposal: Proposal) -> set[str]:
    """Paths that differ from where the branch started and from the base's current copy."""
    since = (commitState(repo, m) for m in mergeBases(repo, base, *proposal.tips))
    return differing(commitState(repo, base), proposal.state) & set().union(
        *(differing(started, proposal.state) for started in since))


# ---- report --------------------------------------------------------------------

def restoreCommand(baseRef: str, paths: list[str]) -> str:
    """One command that gives every path the base's state again. `git restore`
    also removes a tracked file the source does not have."""
    return " \\\n      ".join([f"git restore --source={quoted(baseRef)} --staged --worktree --", *map(quoted, paths)])


def quoted(path: str) -> str:
    """Safe to paste, and always one line: a file name is not trusted text."""
    return shlex.quote(path) if path.isprintable() else ascii(path)


def isReleaseBranch(branch: str, headRepo: str, baseRepo: str) -> bool:
    return branch.startswith(RELEASE_BRANCH_PREFIX) and bool(headRepo) and headRepo == baseRepo


def report(repo: Path, baseRef: str, headRef: str, mainRef: str, branch: str,
           releaseBranch: bool, rollbackAllowed: bool) -> int:
    base, proposal = resolveCommit(repo, baseRef), proposedCommit(repo, resolveCommit(repo, headRef))
    found = staleFindings(repo, base, proposal)
    leftToCheck = [f for f in found if f.kind == LEFT_TO_CHECK]
    findings = [f for f in found if f.kind != LEFT_TO_CHECK]
    tolerated = [f for f in findings if rollbackAllowed or (releaseBranch and f.kind == OLD_VERSION)]
    failing = [f for f in findings if f not in tolerated]
    trending: list[str] = []
    if branch.startswith(STRICT_BRANCH_PREFIX):
        main = resolveCommit(repo, mainRef)
        listed = {f.path for f in failing}
        trending = [p for p in trendingFindings(repo, base, proposal, main) if p not in listed]

    if leftToCheck:
        print(f"{len(leftToCheck)} file(s) go back to an old state, but the branch changed their sources. "
              "`gaia dev docs --check` decides if they are right:")
        for f in leftToCheck:
            print(f"  {quoted(f.path)}: {f.reason}")
    if tolerated:
        why = f"label {ROLLBACK_LABEL}" if rollbackAllowed else "release branch"
        print(f"::warning::{len(tolerated)} generated file(s) go back to an old state ({why})")
        for f in tolerated:
            print(f"  {quoted(f.path)}: {f.reason}")
    if failing:
        print(f"::error::{len(failing)} generated file(s) would undo what {shown(baseRef)} already published (#2500)")
        for f in failing:
            print(f"  {quoted(f.path)}: {f.reason}")
        print(f"  fix: {restoreCommand(shown(baseRef), [f.path for f in failing])}")
        print("  If the branch changes registry sources, run `gaia dev docs` after that and commit the rebuilt files.")
        print(f"  If the old state is intended, a maintainer can add the label {ROLLBACK_LABEL}.")
    if trending:
        print(f"::error::{STRICT_BRANCH_PREFIX}* branches must keep main's copy of {TRENDING_PREFIX}** "
              f"({len(trending)} file(s) changed)")
        for path in trending:
            print(f"  {quoted(path)}")
        print(f"  fix: {restoreCommand(shown(mainRef), [TRENDING_PREFIX.rstrip('/')])}")
    if failing or trending:
        print("Run `git fetch origin` first, then commit the restored files with the merge or as a new commit.")
        return 1
    other = "other " if leftToCheck or tolerated else ""
    print(f"No {other}generated file goes back to a state {shown(baseRef)} replaced.")
    return 0


def labelsFromEnv() -> list[str]:
    raw = os.environ.get("PR_LABELS", "").strip()
    if not raw:
        return []
    try:
        labels = json.loads(raw)
    except ValueError as exc:
        raise CannotCheck(f"PR_LABELS is not JSON: {exc}") from exc
    if not isinstance(labels, list):
        raise CannotCheck("PR_LABELS is not a JSON list")
    return [x for x in labels if isinstance(x, str)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Refuse stale copies of generated files")
    parser.add_argument("--base", default="origin/main", help="base tip (default origin/main)")
    parser.add_argument("--head", default="HEAD", help="branch tip (default HEAD)")
    parser.add_argument("--main", default="origin/main", help="branch the site is published from")
    args = parser.parse_args(argv)
    try:
        branch = os.environ.get("HEAD_BRANCH") or git(
            REPO_ROOT, "rev-parse", "--abbrev-ref", args.head).strip()
        return report(
            REPO_ROOT, args.base, args.head, args.main, branch,
            releaseBranch=isReleaseBranch(
                branch, os.environ.get("HEAD_REPO", ""), os.environ.get("BASE_REPO", "")),
            rollbackAllowed=ROLLBACK_LABEL in labelsFromEnv(),
        )
    except CannotCheck as exc:
        print(f"::error::stale artifact check could not run: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
