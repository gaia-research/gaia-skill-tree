"""
scripts.upstream_watcher.trace: the upstream trace ledger CLI (F9). Read-only.

    python -m scripts.upstream_watcher.trace --ref origin/main --out <dir> [--previous <ledger.json>]
        [--skill <id> ...] [--transport live|fixture:DIR] [--max-requests 800] [--jev off|live]
        [--steward-manifest [PATH]] [--as-of ISO]

Reads every named skill at a git ref (or the working tree), groups the linked records by repository (one repo
read, one recursive tree, blob reads only for SHAs the previous ledger has not cached, history only for vanished
paths), classifies each row and writes:

- ``upstream-trace-ledger.json``  every row with class, evidence, confidence, autonomy and prepared command
- ``upstream-trace-plan.json``    the auto-propose rows only, as argv lists with execution-time preconditions
- ``upstream-trace.md`` / ``.html``  the closeout packet (local files)
- optional Steward manifest under ``.gaia/upstream-watcher/`` (``upstream_drift`` debt, zero model)

Exit codes: 0 ledger written; 1 bad arguments; 3 registry unreadable. A repository whose reads are unknown
(429, 5xx, a spent budget) does not fail the run: its rows are ``unobserved``. Nothing writes to GitHub or to the
registry.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from scripts.lib.named_iterator import iter_named_skills
from scripts.upstream_watcher.live import GhNotFound, SuiteUnavailable, UnknownEvidenceError
from scripts.upstream_watcher.prechecks import RegistryUnreadable, load_registry_index
from scripts.upstream_watcher.trace_classify import (
    PathHistory,
    RepoObservation,
    TraceSubject,
    buildSubjects,
    changesetLines,
    classify,
    componentRow,
    componentSummaryRow,
    derive_component_root,
    follow_renames,
    frontmatterName,
    is_trap_path,
    new_components,
    nextHop,
    sameName,
    skillDirName,
    skillFile,
    succession_claims,
)
from scripts.upstream_watcher.trace_github import (
    DEFAULT_MAX_REQUESTS,
    FixtureTraceTransport,
    LiveTraceTransport,
    TraceBudgetExhausted,
    decodeBlob,
)
from scripts.upstream_watcher.trace_ledger import (
    build_ledger,
    dumpLedger,
    merge_prior,
    render_html,
    render_markdown,
    steward_manifest,
)
from scripts.upstream_watcher.trace_lineage import advise
from scripts.upstream_watcher.trace_propose import build_plan
from scripts.upstream_watcher.transport import SystemClock, VirtualClock

EXIT_OK = 0
EXIT_ARGS = 1
EXIT_REGISTRY = 3
HOPS = 5
NAME_HISTORY_COMMITS = 3
ADDED_NAME_READS = 5
MOVE_NAME_READS = 80  # per repository, shared by its subjects; cached blob names cost nothing
CROSS_REPO_READS = 3
SUITE_NEW_NAME_READS = 10


class UsageError(ValueError):
    """Bad command-line input (exit 1)."""


# --------------------------------------------------------------------------------------------------------------
# Registry
# --------------------------------------------------------------------------------------------------------------


def readRegistry(registryRoot: Path, ref: str | None, scratch: Path) -> tuple[Path, str | None]:
    """Return the ``registry/named`` directory to read and the registry commit SHA.

    With ``ref``, ``git archive <ref> registry/named`` is unpacked into ``scratch``; otherwise the working tree is
    read. Any failure raises :class:`RegistryUnreadable` (exit 3).
    """
    if ref:
        try:
            sha = subprocess.run(["git", "-C", str(registryRoot), "rev-parse", f"{ref}^{{commit}}"],
                                 capture_output=True, text=True, check=True).stdout.strip()
            archive = subprocess.run(["git", "-C", str(registryRoot), "archive", sha, "registry/named"],
                                     capture_output=True, check=True).stdout
            subprocess.run(["tar", "-x", "-C", str(scratch)], input=archive, capture_output=True, check=True)
        except (OSError, subprocess.CalledProcessError) as exc:
            raise RegistryUnreadable(f"cannot read registry/named at {ref}: {exc}") from exc
        return scratch / "registry" / "named", sha
    named = registryRoot / "registry" / "named"
    if not named.is_dir():
        raise RegistryUnreadable(f"{named} is not a directory")
    try:
        sha = subprocess.run(["git", "-C", str(registryRoot), "rev-parse", "HEAD"],
                             capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        sha = None
    return named, sha


def loadSubjects(named: Path) -> tuple[list[TraceSubject], dict]:
    from gaia_cli.frozen import frozenIds

    try:
        metas = [fm for _, fm in iter_named_skills(root=named)]
    except Exception as exc:  # noqa: BLE001 - any read failure fails closed
        raise RegistryUnreadable(f"registry read failed: {exc}") from exc
    if not metas:
        raise RegistryUnreadable("registry/named yielded no records")
    index = load_registry_index(named)
    return buildSubjects(metas, frozenIds(metas)), index


# --------------------------------------------------------------------------------------------------------------
# Observation (the only module part that calls the transport)
# --------------------------------------------------------------------------------------------------------------


class Observer:
    """Gathers one repository's facts and each subject's history. Unknown reads stay unknown."""

    def __init__(self, transport, blobCache: dict | None = None, priorRows: dict | None = None) -> None:
        self.transport = transport
        self.blobCache = dict(blobCache or {})
        self.priorRows = priorRows or {}
        self.moveReads: dict[str, int] = {}

    def repo(self, owner: str, repo: str) -> RepoObservation:
        obs = RepoObservation(owner=owner, repo=repo)
        try:
            obs.info = self.transport.repo(owner, repo)
        except GhNotFound as exc:
            obs.status, obs.detail = "notfound", f"HTTP 404 ({exc})"
        except SuiteUnavailable as exc:
            obs.status, obs.detail = "permanent", str(exc)
        except TraceBudgetExhausted as exc:
            obs.status, obs.detail = "budget", str(exc)
        except UnknownEvidenceError as exc:
            obs.status, obs.detail = "unknown", str(exc)
        return obs

    def splitName(self, obs: RepoObservation) -> tuple[str, str]:
        owner, _, repo = obs.fullName.partition("/")
        return owner, repo

    def tree(self, obs: RepoObservation, ref: str) -> None:
        if not ref or ref in obs.treeStatus:
            return
        owner, repo = self.splitName(obs)
        try:
            obs.trees[ref] = self.transport.tree(owner, repo, ref)
            obs.treeStatus[ref] = "ok"
        except GhNotFound:
            obs.treeStatus[ref] = "notfound"
        except (UnknownEvidenceError, SuiteUnavailable):
            obs.treeStatus[ref] = "unknown"

    def present(self, obs: RepoObservation, ref: str, path: str):
        sha = obs.pathSha(ref, path)
        if sha is None and obs.treeStatus.get(ref) == "ok":
            owner, repo = self.splitName(obs)
            try:
                data = self.transport.contents(owner, repo, path, ref)
                obs.contents[f"{ref}:{path}"] = data.get("sha") or ""
            except GhNotFound:
                obs.contents[f"{ref}:{path}"] = ""
            except (UnknownEvidenceError, SuiteUnavailable):
                return None
            sha = obs.pathSha(ref, path)
        return sha

    def name(self, obs: RepoObservation, sha: str | None) -> None:
        if not sha or sha in obs.names:
            return
        if sha in self.blobCache:
            obs.names[sha] = self.blobCache[sha]
            return
        owner, repo = self.splitName(obs)
        try:
            obs.names[sha] = frontmatterName(self.transport.blob(owner, repo, sha))
        except (GhNotFound, UnknownEvidenceError, SuiteUnavailable):
            return

    def subject(self, obs: RepoObservation, subject: TraceSubject) -> PathHistory:
        history = PathHistory()
        link = subject.link
        if obs.status != "ok" or not link:
            return history
        ref = link["ref"] or obs.defaultBranch
        self.tree(obs, ref)
        if obs.treeStatus.get(ref) == "notfound":
            self.tree(obs, obs.defaultBranch)
            return history
        target = skillFile(link["path"]) if link["path"] else None
        if target is None:
            self.broadCandidates(obs, subject, ref)
            return history
        if obs.treeStatus.get(ref) != "ok":
            return history
        sha = self.present(obs, ref, target)
        if sha:
            if target.endswith(".md"):
                self.name(obs, sha)
                name = obs.names.get(sha)
                if name is not None and not sameName(name, subject.slug):
                    self.nameHistory(obs, subject, history, ref, target, sha)
                    if subject.sharedWith:
                        self.broadCandidates(obs, subject, ref)
            if ref != obs.defaultBranch:
                self.tree(obs, obs.defaultBranch)
            return history
        if sha is False:
            self.pathHistory(obs, subject, history, ref, target)
        return history

    def broadCandidates(self, obs: RepoObservation, subject: TraceSubject, ref: str) -> None:
        """C10: read the name of the single slug-named candidate (several candidates are a hold without reads)."""
        if subject.isSuite or obs.treeStatus.get(ref) != "ok":
            return
        paths = [p for p in obs.skillPaths(ref) if sameName(skillDirName(p), subject.slug) and not is_trap_path(p)]
        if len(paths) == 1:
            self.name(obs, obs.pathSha(ref, paths[0]))

    def nameHistory(self, obs, subject, history, ref, target, sha) -> None:
        prior = self.priorRows.get(subject.skillId) or {}
        if prior.get("class") == "name-mismatch-static" and (prior.get("observed") or {}).get("blobSha") == sha:
            history.nameStatus = "ok"  # unchanged blob: the previous run already read this history
            return
        owner, repo = self.splitName(obs)
        try:
            commits = [c for c in self.transport.commits_for_path(owner, repo, target, ref) if c.get("sha")]
            # The oldest listed commit (often the add or rename that set the name) plus the newest ones.
            picked = commits[: NAME_HISTORY_COMMITS - 1] + ([commits[-1]] if len(commits) >= NAME_HISTORY_COMMITS else [])
            history.nameCommits = [self.transport.commit(owner, repo, c["sha"], stopAt=target, maxPages=2) for c in picked]
            history.nameStatus = "ok" if commits else "empty"
        except (GhNotFound, UnknownEvidenceError, SuiteUnavailable):
            history.nameStatus = "unknown"

    def pathHistory(self, obs, subject, history, ref, target) -> None:
        owner, repo = self.splitName(obs)
        history.path = target
        current = target
        try:
            for _ in range(HOPS):
                commits = self.transport.commits_for_path(owner, repo, current, ref)
                if not commits:
                    break
                detail = self.transport.commit(owner, repo, commits[0]["sha"], stopAt=current)
                history.hops.append({"path": current, "commit": detail})
                step = nextHop(detail, current)
                if step["kind"] not in ("renamed", "folder-moved") or not step["newPath"]:
                    break
                current = step["newPath"]
                found = self.present(obs, ref, current)
                if found:
                    self.name(obs, found)
                    break
            history.status = "ok" if history.hops else "empty"
        except (GhNotFound, UnknownEvidenceError, SuiteUnavailable):
            history.status = "unknown"
            return
        walk = follow_renames(history, target, HOPS)
        removal = walk.get("removalCommit")
        if walk["end"] != "removed" or not removal:
            return
        try:
            self.removalContext(obs, subject, history, ref, target, removal)
        except (GhNotFound, UnknownEvidenceError, SuiteUnavailable):
            history.status = "unknown"

    def removalContext(self, obs, subject, history, ref, target, removal) -> None:
        """Gather what rules a move in or out before a removal is concluded (C2, C5, C6, the C7 pre-check)."""
        owner, _ = self.splitName(obs)
        added = [f for f in removal.get("files") or [] if f.get("status") == "added" and (f.get("filename") or "").endswith("SKILL.md")]
        for entry in added[:ADDED_NAME_READS]:
            sha = obs.pathSha(ref, entry["filename"]) or entry.get("sha")
            if sha:
                self.name(obs, sha)
                history.addedNames[entry["filename"]] = obs.names.get(sha)
        oldDir = skillDirName(target) or subject.slug
        self.moveScan(obs, history, ref, target)
        for path in obs.skillPaths(ref):
            if skillDirName(path) == oldDir and path != target and not is_trap_path(path):
                history.candidateNames[path] = history.moveNames.get(path)
        present = {skillDirName(p) for p in obs.skillPaths(ref) if not is_trap_path(p)}
        claims = succession_claims(changesetLines(removal), oldDir)
        moved = any(sameName(name, subject.slug) or sameName(name, oldDir) for name in history.moveNames.values())
        if moved or any(t in present for c in claims if not c["negated"] for t in c["targets"]):
            history.searchStatus = "skipped"  # a same-repo move (C2) or a replacement (C6) decides before C5
            return
        self.crossRepo(obs, history, owner, oldDir)

    def moveScan(self, obs, history, ref, target) -> None:
        """C7 pre-check: the G4 name of every other HEAD ``SKILL.md`` in this repository, so a remove/add split across
        commits into a differently named folder is caught. Any name left unread makes ``moveStatus`` unknown."""
        tree = obs.trees.get(ref)
        if obs.treeStatus.get(ref) != "ok" or getattr(tree, "truncated", False):
            history.moveStatus = "unknown"
            return
        complete = True
        for path in obs.skillPaths(ref):
            if path == target or is_trap_path(path):
                continue
            sha = obs.pathSha(ref, path)
            if not sha:
                complete = False
                continue
            if sha not in obs.names and sha not in self.blobCache:
                spent = self.moveReads.get(obs.fullName, 0)
                if spent >= MOVE_NAME_READS:
                    complete = False
                    continue
                self.moveReads[obs.fullName] = spent + 1
            self.name(obs, sha)
            if sha in obs.names:
                history.moveNames[path] = obs.names[sha]
            else:
                complete = False
        history.moveStatus = "ok" if complete else "unknown"

    def crossRepo(self, obs, history, owner, oldDir) -> None:
        """C5 candidates from owner-scoped code search. A failed or unavailable search, or a matching hit left unread,
        sets ``searchStatus`` unknown: it is never read as "no candidate"."""
        try:
            hits = self.transport.code_search(f"{oldDir} filename:SKILL.md user:{owner}")
        except TraceBudgetExhausted:
            history.searchStatus = "unknown"
            raise
        except (GhNotFound, UnknownEvidenceError, SuiteUnavailable):
            history.searchStatus = "unknown"
            return
        complete = True
        for item in hits:
            repo = (item.get("repository") or {})
            path = item.get("path") or ""
            if not (path.endswith(f"/{oldDir}/SKILL.md") or path == f"{oldDir}/SKILL.md"):
                continue
            history.searchHits.append({"repo": repo.get("full_name"), "path": path})
        reads = 0
        for item in hits:
            repo = item.get("repository") or {}
            path = item.get("path") or ""
            fullName = repo.get("full_name") or ""
            if is_trap_path(path) or not fullName or fullName.lower() == obs.fullName.lower():
                continue
            if not (path.endswith(f"/{oldDir}/SKILL.md") or path == f"{oldDir}/SKILL.md"):
                continue
            hostOwner, _, hostRepo = fullName.partition("/")
            entry = {"fullName": fullName, "path": path, "ref": None, "id": repo.get("id"),
                     "owner": (repo.get("owner") or {}).get("login") or hostOwner, "fork": bool(repo.get("fork")),
                     "name": None}
            if entry["fork"]:
                history.crossRepo.append(entry)  # a fork is never a candidate; no read is spent on it
                continue
            if reads >= CROSS_REPO_READS:
                complete = False
                continue
            reads += 1
            try:
                data = self.transport.contents(hostOwner, hostRepo, path, None)
            except TraceBudgetExhausted:
                history.searchStatus = "unknown"
                raise
            except GhNotFound:
                continue  # the indexed file is gone: definitively not a candidate
            except (UnknownEvidenceError, SuiteUnavailable):
                complete = False
                continue
            htmlUrl = data.get("html_url") or ""
            entry["ref"] = htmlUrl.split("/blob/", 1)[1].split("/", 1)[0] if "/blob/" in htmlUrl else None
            entry["name"] = frontmatterName(decodeBlob(data)) if data.get("content") else None
            history.crossRepo.append(entry)
        history.searchStatus = "ok" if complete else "unknown"


def suiteRows(subjects: list[TraceSubject], observations: dict, index: dict, now: str, observer: Observer) -> list[dict]:
    """C9 rows: for each suite whose components share one repository, upstream folders the suite does not list.

    Suites that derive the same root in the same repository are traced once. A suite that lists fewer than half of
    the folders under its root is a partial mirror (a curated subset of a larger upstream): it gets one ``info``
    summary row carrying every candidate, not one hold per folder.
    """
    byId = {s.skillId: s for s in subjects}
    plans: dict[tuple, dict] = {}
    for suite in subjects:
        if not suite.isSuite:
            continue
        links = [byId[c].link for c in suite.suiteComponents if c in byId and byId[c].link and byId[c].link["path"]]
        repos = {(lk["owner"].lower(), lk["repo"].lower()) for lk in links}
        if len(repos) != 1:
            continue
        key = repos.pop()
        obs = observations.get(key)
        if obs is None or obs.status != "ok":
            continue
        ref = links[0]["ref"] or obs.defaultBranch
        if obs.treeStatus.get(ref) != "ok":
            continue
        root = derive_component_root(skillFile(lk["path"]) for lk in links)
        listed = sum(1 for lk in links if not root or (skillFile(lk["path"]) or "").startswith(root + "/"))
        plan = plans.setdefault((key, ref, root), {"suite": suite, "obs": obs, "ref": ref, "root": root,
                                                   "listed": 0, "components": set(), "also": []})
        if plan["suite"] is not suite:
            plan["also"].append(suite.skillId)
        plan["listed"] = max(plan["listed"], listed)
        plan["components"].update(suite.suiteComponents)
    rows = []
    for (key, ref, root), plan in sorted(plans.items(), key=lambda item: (item[0][0], item[0][2])):
        suite, obs = plan["suite"], plan["obs"]
        deeper = [r for (k, rf, r) in plans if k == key and rf == ref]
        found = new_components(
            obs.skillPaths(ref), root, index, contributor=suite.contributor,
            componentSlugs=sorted(plan["components"]), fullName=obs.fullName, ref=ref, deeperRoots=deeper,
        )
        candidates = found["candidates"]
        if not candidates:
            continue
        tree = obs.trees.get(ref)
        for candidate in candidates:
            candidate["blobSha"] = obs.pathSha(ref, candidate["path"])
        if plan["listed"] < len(candidates):
            rows.append(componentSummaryRow(suite, candidates, plan, now, getattr(tree, "sha", None)))
            continue
        for candidate in candidates:
            if len(candidates) <= SUITE_NEW_NAME_READS:
                try:
                    observer.name(obs, candidate["blobSha"])
                except TraceBudgetExhausted:
                    pass
            candidate["name"] = obs.names.get(candidate["blobSha"])
            row = componentRow(suite, candidate, now, getattr(tree, "sha", None))
            row["suppressed"] = found["suppressed"]
            if plan["also"]:
                row["alsoSuites"] = sorted(plan["also"])
            rows.append(row)
    return rows


def runTrace(subjects: list[TraceSubject], index: dict, transport, prior: dict | None, clock) -> tuple[list[dict], dict]:
    """Observe and classify every subject. Returns the rows (before ``merge_prior``) and the blob cache seed."""
    now = clock.now_utc()
    priorRows = {r["skillId"]: r for r in (prior or {}).get("rows") or [] if isinstance(r, dict) and r.get("kind", "named-skill") == "named-skill"}
    observer = Observer(transport, (prior or {}).get("blobCache"), priorRows)
    groups: dict[tuple[str, str], list[TraceSubject]] = {}
    rows = []
    for subject in subjects:
        link = subject.link
        if not link:
            rows.append(classify(subject, None, None, priorRows.get(subject.skillId), now))
            continue
        groups.setdefault((link["owner"].lower(), link["repo"].lower()), []).append(subject)
    observations: dict[tuple[str, str], RepoObservation] = {}
    for key in sorted(groups):
        members = groups[key]
        first = members[0].link
        obs = observer.repo(first["owner"], first["repo"])
        observations[key] = obs
        for subject in members:
            try:
                history = observer.subject(obs, subject)
            except TraceBudgetExhausted:
                history = PathHistory(status="unknown", nameStatus="unknown")
                if obs.status == "ok":
                    obs.status, obs.detail = "budget", "request budget spent during this repository"
            rows.append(classify(subject, obs, history, priorRows.get(subject.skillId), now))
    rows.extend(suiteRows(subjects, observations, index, now, observer))
    cache = dict(observer.blobCache)
    for obs in observations.values():
        cache.update({sha: name for sha, name in obs.names.items() if name is not None})
    return rows, cache


# --------------------------------------------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------------------------------------------


def parseArgs(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m scripts.upstream_watcher.trace", description=__doc__.split("\n\n")[0])
    parser.add_argument("--ref", help="git ref to read registry/named from (default: the working tree)")
    parser.add_argument("--registry-root", default=".", help="repository root holding registry/named (default: .)")
    parser.add_argument("--out", required=True, help="output directory for the ledger, plan and packet")
    parser.add_argument("--previous", help="previous upstream-trace-ledger.json (optional memory)")
    parser.add_argument("--skill", action="append", default=[], help="trace only this skill id (repeatable)")
    parser.add_argument("--transport", default="live", help="live, or fixture:DIR for recorded responses")
    parser.add_argument("--max-requests", type=int, default=DEFAULT_MAX_REQUESTS)
    parser.add_argument("--jev", choices=("off", "live"), default="off", help="lineage advisory (default off)")
    parser.add_argument("--jev-state-dir", default=str(Path.home() / ".gaia" / "jev"))
    parser.add_argument("--steward-manifest", nargs="?", const="", default=None,
                        help="also write a Steward manifest (default .gaia/upstream-watcher/trace-<date>.json)")
    parser.add_argument("--as-of", help="ISO-8601 UTC time for a deterministic run (virtual clock)")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        raise UsageError(str(exc)) from exc
    if args.max_requests < 1:
        raise UsageError("--max-requests must be at least 1")
    if args.transport != "live" and not (args.transport.startswith("fixture:") and len(args.transport) > len("fixture:")):
        raise UsageError("--transport must be live or fixture:DIR")
    if args.transport.startswith("fixture:") and not Path(args.transport.split(":", 1)[1]).exists():
        raise UsageError(f"fixture directory not found: {args.transport.split(':', 1)[1]}")
    if args.as_of:
        try:
            datetime.fromisoformat(args.as_of.replace("Z", "+00:00"))
        except ValueError as exc:
            raise UsageError(f"--as-of is not ISO-8601: {args.as_of}") from exc
    return args


def githubToken() -> str | None:
    for key in ("GH_TOKEN", "GITHUB_TOKEN"):
        if os.environ.get(key):
            return os.environ[key]
    try:
        out = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=10)
        return out.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def loadPrevious(path: str | None) -> tuple[dict | None, str | None]:
    if not path:
        return None, None
    file = Path(path)
    if not file.is_file():
        print(f"[trace] previous ledger {path} not found: first observation (conservative)", file=sys.stderr)
        return None, None
    raw = file.read_bytes()
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        print(f"[trace] previous ledger {path} unreadable: first observation (conservative)", file=sys.stderr)
        return None, None
    return (data if isinstance(data, dict) else None), hashlib.sha256(raw).hexdigest()


def jevClient(mode: str, stateDir: str, scratch: Path):
    from gaia_cli.jev import JevClient

    if mode == "live":
        return JevClient(Path(stateDir).expanduser(), live=True, maxCalls=20, monthlyLimitUsd=0.5)
    return JevClient(scratch / "jev-offline", live=False)


def main(argv: list[str] | None = None) -> int:
    try:
        args = parseArgs(argv)
    except UsageError as exc:
        print(f"[trace] {exc}", file=sys.stderr)
        return EXIT_ARGS
    clock = VirtualClock(args.as_of) if args.as_of else SystemClock()
    root = Path(args.registry_root).resolve()
    with tempfile.TemporaryDirectory(prefix="gaia-trace-") as tmp:
        scratch = Path(tmp)
        try:
            named, sha = readRegistry(root, args.ref, scratch)
            subjects, index = loadSubjects(named)
        except RegistryUnreadable as exc:
            print(f"[trace] registry unreadable: {exc}", file=sys.stderr)
            return EXIT_REGISTRY
        if args.skill:
            known = {s.skillId for s in subjects}
            missing = [s for s in args.skill if s not in known]
            if missing:
                print(f"[trace] unknown skill id(s): {', '.join(missing)}", file=sys.stderr)
                return EXIT_ARGS
            wanted = set(args.skill)
            subjects = [s for s in subjects if s.skillId in wanted]
        prior, priorSha = loadPrevious(args.previous)
        if args.transport == "live":
            transport = LiveTraceTransport(githubToken(), args.max_requests)
        else:
            transport = FixtureTraceTransport(args.transport.split(":", 1)[1], args.max_requests)
        rows, cache = runTrace(subjects, index, transport, prior, clock)
        cache = {**cache, **merge_prior(rows, prior, clock)}
        advise(rows, jevClient(args.jev, args.jev_state_dir, scratch))
        header = {
            "generatedAt": clock.now_utc(),
            "registryRef": args.ref or "working-tree",
            "registrySha": sha,
            "previousLedgerSha256": priorSha,
            "transport": "live" if args.transport == "live" else "fixture",
            "requests": transport.requests,
            "rateLimitRemaining": transport.rateLimitRemaining(),
            "budgetExhausted": transport.budgetExhausted,
            "jev": args.jev,
        }
        ledger = build_ledger(rows, header, cache)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "upstream-trace-ledger.json").write_text(dumpLedger(ledger), encoding="utf-8")
    (out / "upstream-trace-plan.json").write_text(json.dumps(build_plan(ledger), indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (out / "upstream-trace.md").write_text(render_markdown(ledger), encoding="utf-8")
    (out / "upstream-trace.html").write_text(render_html(ledger), encoding="utf-8")
    if args.steward_manifest is not None:
        target = Path(args.steward_manifest) if args.steward_manifest else (
            root / ".gaia" / "upstream-watcher" / f"trace-{clock.now_datetime().strftime('%Y-%m-%d')}.json")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(steward_manifest(ledger), indent=1, sort_keys=True) + "\n", encoding="utf-8")
    counts = ", ".join(f"{k}={v}" for k, v in ledger["countsByClass"].items())
    print(f"[trace] {len(ledger['rows'])} rows; {ledger['requests']} requests; budget exhausted: "
          f"{ledger['budgetExhausted']}; autonomy {ledger['countsByAutonomy']}; classes {counts}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
