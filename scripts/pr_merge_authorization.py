"""Unattended PR merge authorization gate (issue #2175).

Provenance (bot body signatures, provenance labels, the PR author) never
authorizes a merge, and there are no approver grants: founder ruling
2026-11-27 ("I dont like the idea of having approvers as I'm the only
maintainer"). Unattended merge authority comes ONLY from the default-branch
policy file the founder controls:

  * every changed path, including the old path of a rename, matches the
    policy's unattended allowlist (default: ``test_*.py`` modules under
    tests/) and none matches the protected list (built-in list always added);
  * at most ``maxChangedFiles`` files, at least one;
  * the base branch is listed in ``allowedBaseBranches`` and carries a
    platform-enforced required-status-checks rule (repository ruleset);
  * the PR is open, not a draft, and from this repository (no forks).

Everything else is simply not auto-merged; it waits for the founder's manual
merge. Every unknown or missing input fails closed. The gate only decides; it
never merges, labels, edits or promotes a draft. Callers must re-run it on a
fresh snapshot (with the policy re-read from the default branch) immediately
before the merge write, pass ``--expect-head``/``--expect-base`` from the first
evaluation, and merge with ``--match-head-commit``.

Usage (CI)::

    python scripts/pr_merge_authorization.py --api-dir DUMPS \
        --policy policy.json [--expect-head SHA] [--expect-base BRANCH]

where DUMPS holds raw ``gh api`` responses (pr.json, compare.json for the
PR's exact base...head SHAs, pr-after.json, rules.json; see buildSnapshot).
``--snapshot FILE`` accepts an already-assembled snapshot instead.

Exit 0 = authorized (decision JSON on stdout); exit 1 = refused; exit 2 =
unusable input. All three print a single JSON decision line.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

SHAPATTERN = re.compile(r"^[0-9a-f]{40}$")
# The compare API lists at most this many files; a list that reaches the cap
# may be truncated, so it is never treated as complete.
COMPAREFILECAP = 300
# File-list statuses that must carry `previous_filename`.
RENAMESTATUSES = ("renamed", "copied")

# GitHub itself must enforce status checks on the base branch, through a
# repository RULESET (classic branch protection is not visible to the rules
# API, so it reads as missing and the gate refuses), before unattended
# landing is acceptable (the workflow's own wait loop treats
# cancelled/skipped checks as neutral). If the active-rules API does not show a
# required_status_checks rule (or cannot be read), the gate refuses.
REQUIREDRULETYPE = "required_status_checks"

# Deny list: never lands unattended, even if a policy allowlists it.
DEFAULTPROTECTEDPATHS = (
    ".github/**",
    ".githooks/**",
    ".claude/**",
    ".agents/**",
    ".mcp.json",
    "registry/**",
    "src/gaia_cli/data/registry/**",
    "skill-trees/**",
    "founder/**",
    "docs/**",
    "scripts/**",
    "src/**",
    "packages/**",
    "worker/**",
    "workers/**",
    "**/wrangler.toml",
    "pyproject.toml",
    "uv.lock",
    "Taskfile.yml",
    "**/package.json",
    "**/package-lock.json",
    "**/CLAUDE.md",
    "**/AGENTS.md",
    "SECURITY.md",
    "META.md",
    "GOVERNANCE.md",
    "tests/conftest.py",
    "**/conftest.py",
    # Test-runner configuration and import shadowing ("tests/yaml.py").
    "**/pytest.ini",
    "**/tox.ini",
    "**/setup.cfg",
    "**/pyproject.toml",
    "**/__init__.py",
)

# Allow list: every changed path (old and new name) must match one of these.
# New top-level folders therefore fail closed until someone allowlists them.
# Test modules only (a non-test module under tests/ could shadow a dependency).
DEFAULTUNATTENDEDPATHS = ("tests/test_*.py", "tests/**/test_*.py")


@dataclass
class Decision:
    authorized: bool
    reasons: list[str] = field(default_factory=list)  # blocking reasons
    headSha: str | None = None
    notes: list[str] = field(default_factory=list)  # informational only

    def toJson(self) -> str:
        return json.dumps({
            "authorized": self.authorized,
            "headSha": self.headSha,
            "reasons": self.reasons,
            "notes": self.notes,
        }, sort_keys=True)


def refuse(reasons: list[str], headSha: str | None = None, notes: list[str] | None = None) -> Decision:
    return Decision(False, reasons, headSha, notes or [])


def globRegex(pattern: str) -> re.Pattern[str]:
    """Segment-aware glob: `*` and `?` never cross "/", `**` spans segments.

    "dir/**" covers dir itself and everything below it; "**/name" covers
    "name" at any depth, including the top level.
    """
    out = ""
    i = 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pattern.startswith("/**", i) and i + 3 == len(pattern):
            out += "(?:/.*)?"
            i += 3
        elif pattern.startswith("**", i):
            out += ".*"
            i += 2
        elif pattern[i] == "*":
            out += "[^/]*"
            i += 1
        elif pattern[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(pattern[i])
            i += 1
    return re.compile(out + r"\Z")


def pathMatches(path: str, patterns: list[str]) -> bool:
    return any(globRegex(pattern).match(path) for pattern in patterns)


def loadPolicy(raw: Any) -> tuple[dict[str, Any] | None, list[str]]:
    """Validate the base-branch policy. Unknown shapes fail closed."""
    if not isinstance(raw, Mapping):
        return None, ["policy is missing or not an object"]
    problems: list[str] = []
    if "authorizedApprovers" in raw:
        # Retired by founder ruling 2026-11-27: a policy that still names
        # approvers was written for a different contract; refuse it.
        problems.append("policy.authorizedApprovers is retired; there are no approver grants")
    bases = raw.get("allowedBaseBranches", ["main"])
    if not isinstance(bases, list) or not all(isinstance(b, str) and b for b in bases):
        problems.append("policy.allowedBaseBranches must be a list of branch names")
        bases = []
    maxFiles = raw.get("maxChangedFiles", 19)
    if not isinstance(maxFiles, int) or isinstance(maxFiles, bool) or maxFiles < 1:
        problems.append("policy.maxChangedFiles must be a positive integer")
        maxFiles = 0
    protected = raw.get("protectedPaths", list(DEFAULTPROTECTEDPATHS))
    if not isinstance(protected, list) or not all(isinstance(p, str) and p for p in protected):
        problems.append("policy.protectedPaths must be a list of glob patterns")
        protected = list(DEFAULTPROTECTEDPATHS)
    # Never let a policy narrow the built-in protected surfaces.
    protected = sorted(set(protected) | set(DEFAULTPROTECTEDPATHS))
    unattended = raw.get("unattendedPaths", list(DEFAULTUNATTENDEDPATHS))
    if not isinstance(unattended, list) or not all(isinstance(p, str) and p for p in unattended):
        problems.append("policy.unattendedPaths must be a list of glob patterns")
        unattended = []
    if problems:
        return None, problems
    return {
        "allowedBaseBranches": set(bases),
        "maxChangedFiles": maxFiles,
        "protectedPaths": protected,
        "unattendedPaths": unattended,
    }, []


def evaluate(snapshot: Any, rawPolicy: Any, expectHead: str | None = None,
             expectBase: str | None = None) -> Decision:
    policy, problems = loadPolicy(rawPolicy)
    if policy is None:
        return refuse(problems)
    if not isinstance(snapshot, Mapping):
        return refuse(["snapshot is missing or not an object"])

    pr = snapshot.get("pullRequest")
    if not isinstance(pr, Mapping):
        return refuse(["pull request data is missing"])
    headSha = pr.get("headSha")
    if not isinstance(headSha, str) or not SHAPATTERN.match(headSha):
        return refuse(["head SHA is missing or malformed"])

    reasons: list[str] = []
    if expectHead is not None and expectHead != headSha:
        reasons.append("head SHA changed since the previous evaluation; re-evaluate from the start")
    if expectBase is not None and expectBase != pr.get("baseRef"):
        reasons.append("base branch changed since the previous evaluation; re-evaluate from the start")

    # Snapshot consistency (PR #2539 review round 2): the file list must be
    # the diff between the exact base and head SHAs read from the PR, and a
    # second metadata read after the diff must show the same head, base SHA
    # and base branch. Otherwise the files may belong to another head.
    baseSha = pr.get("baseSha")
    diffRange = snapshot.get("diffRange")
    recheck = snapshot.get("recheck")
    if not isinstance(baseSha, str) or not SHAPATTERN.match(baseSha):
        reasons.append("base SHA is missing or malformed")
    elif (not isinstance(diffRange, Mapping) or diffRange.get("baseSha") != baseSha
            or diffRange.get("headSha") != headSha):
        reasons.append("changed-file list is not bound to the evaluated base and head SHAs")
    if (not isinstance(recheck, Mapping) or recheck.get("headSha") != headSha
            or recheck.get("baseSha") != baseSha or recheck.get("baseRef") != pr.get("baseRef")):
        reasons.append("pull request head or base changed while the snapshot was taken; re-evaluate")

    if pr.get("state") != "open":
        reasons.append("pull request is not open")
    if pr.get("isDraft") is not False:
        # Drafts are never promoted or merged as a side effect.
        reasons.append("pull request is a draft (or draft state is unknown)")
    if pr.get("headRepo") != pr.get("baseRepo") or not pr.get("baseRepo"):
        reasons.append("pull request comes from a fork or its repository is unknown")
    if pr.get("baseRef") not in policy["allowedBaseBranches"]:
        reasons.append("base branch is not eligible for unattended landing")

    files = snapshot.get("files")
    previousFiles = snapshot.get("previousFiles")
    changedFiles = pr.get("changedFiles")
    if not isinstance(files, list) or not all(isinstance(f, str) for f in files):
        reasons.append("changed-file list could not be read")
    elif not isinstance(previousFiles, list) or not all(isinstance(f, str) for f in previousFiles):
        reasons.append("renamed-file sources could not be read")
    elif not isinstance(changedFiles, int) or changedFiles != len(files):
        reasons.append("changed-file list is incomplete")
    else:
        if len(files) == 0:
            reasons.append("pull request changes no files")
        if len(files) > policy["maxChangedFiles"]:
            reasons.append(f"pull request changes {len(files)} files (limit {policy['maxChangedFiles']})")
        # A rename touches both its old and its new path.
        touched = sorted(set(files) | set(previousFiles))
        protected = [f for f in touched if pathMatches(f, policy["protectedPaths"])]
        if protected:
            reasons.append(f"pull request touches protected surfaces ({len(protected)} paths, e.g. {protected[0]})")
        outside = [f for f in touched if not pathMatches(f, policy["unattendedPaths"])]
        if outside:
            reasons.append(f"pull request touches paths outside the unattended allowlist ({len(outside)} paths, e.g. {outside[0]})")

    rules = snapshot.get("baseRules")
    if not isinstance(rules, list):
        reasons.append("base-branch ruleset information is unavailable")
    else:
        ruleTypes = {r.get("type") for r in rules if isinstance(r, Mapping)}
        if REQUIREDRULETYPE not in ruleTypes:
            reasons.append("base branch has no platform-enforced required-status-checks rule")

    if reasons:
        return refuse(reasons, headSha)
    return Decision(True, [], headSha)


def readApiDump(path: Path) -> Any:
    """Read a `gh api` response. `--paginate --slurp` yields a list of pages,
    which is flattened. Missing or unparsable files return None (fail closed)."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if isinstance(data, list) and data and all(isinstance(page, list) for page in data):
        return [item for page in data for item in page]
    return data


def compareHead(compare: Mapping[str, Any]) -> str | None:
    """Head SHA of a compare response, only when its commit list is complete."""
    commits = compare.get("commits")
    total = compare.get("total_commits")
    if not isinstance(commits, list) or not commits or total != len(commits):
        return None
    last = commits[-1]
    return last.get("sha") if isinstance(last, Mapping) else None


def prIdentity(pr: Any) -> dict[str, Any]:
    if not isinstance(pr, Mapping):
        return {}
    head = pr.get("head") if isinstance(pr.get("head"), Mapping) else {}
    base = pr.get("base") if isinstance(pr.get("base"), Mapping) else {}
    return {"headSha": head.get("sha"), "baseSha": base.get("sha"), "baseRef": base.get("ref")}


def buildSnapshot(apiDir: Path) -> dict[str, Any]:
    """Assemble the gate snapshot from raw API dumps written by the workflow.

    Files, in the order the workflow reads them: pr.json (metadata), then
    compare.json (``compare/<base.sha>...<head.sha>`` built from pr.json's
    SHAs, so the file list belongs to those immutable commits), then
    pr-after.json (metadata again, to detect a push or retarget during the
    snapshot), and rules.json. Built here, not with `jq --argjson`, so large
    responses cannot exceed the kernel argument-size limit.
    """
    pr = readApiDump(apiDir / "pr.json")
    compare = readApiDump(apiDir / "compare.json")
    snapshot: dict[str, Any] = {
        "pullRequest": None,
        "files": None,
        "previousFiles": None,
        "diffRange": None,
        "recheck": prIdentity(readApiDump(apiDir / "pr-after.json")) or None,
        "baseRules": readApiDump(apiDir / "rules.json"),
    }
    if isinstance(pr, Mapping):
        head = pr.get("head") if isinstance(pr.get("head"), Mapping) else {}
        base = pr.get("base") if isinstance(pr.get("base"), Mapping) else {}
        headRepo = head.get("repo") if isinstance(head.get("repo"), Mapping) else {}
        baseRepo = base.get("repo") if isinstance(base.get("repo"), Mapping) else {}
        snapshot["pullRequest"] = {
            "state": pr.get("state"),
            "isDraft": pr.get("draft"),
            "headSha": head.get("sha"),
            "baseSha": base.get("sha"),
            "headRepo": headRepo.get("full_name"),
            "baseRepo": baseRepo.get("full_name"),
            "baseRef": base.get("ref"),
            "changedFiles": pr.get("changed_files"),
        }
    if not isinstance(compare, Mapping):
        return snapshot
    baseCommit = compare.get("base_commit") if isinstance(compare.get("base_commit"), Mapping) else {}
    snapshot["diffRange"] = {"baseSha": baseCommit.get("sha"), "headSha": compareHead(compare)}
    files = compare.get("files")
    if (isinstance(files, list) and len(files) < COMPAREFILECAP
            and all(isinstance(f, Mapping) and isinstance(f.get("filename"), str) for f in files)):
        snapshot["files"] = [f["filename"] for f in files]
        # A renamed (or copied) entry without its source path cannot be
        # checked against the protected list: leave previousFiles unknown so
        # the gate refuses instead of treating the list as complete.
        if not any(f.get("status") in RENAMESTATUSES and not isinstance(f.get("previous_filename"), str) for f in files):
            snapshot["previousFiles"] = [f["previous_filename"] for f in files if isinstance(f.get("previous_filename"), str)]
    return snapshot


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--snapshot", type=Path, help="assembled snapshot JSON")
    source.add_argument("--api-dir", dest="apiDir", type=Path, help="directory of raw gh api dumps")
    parser.add_argument("--policy", required=True, type=Path)
    parser.add_argument("--expect-head", dest="expectHead")
    parser.add_argument("--expect-base", dest="expectBase")
    args = parser.parse_args(argv)
    try:
        policy = json.loads(args.policy.read_text(encoding="utf-8"))
        snapshot = buildSnapshot(args.apiDir) if args.apiDir else json.loads(args.snapshot.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(refuse([f"input could not be read: {type(exc).__name__}"]).toJson())
        return 2
    decision = evaluate(snapshot, policy, args.expectHead, args.expectBase)
    print(decision.toJson())
    return 0 if decision.authorized else 1


if __name__ == "__main__":
    sys.exit(main())
