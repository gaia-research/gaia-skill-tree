"""Unattended PR merge authorization gate (issue #2175).

Separates WHO/WHAT AUTHORED a pull request (provenance: bot body signatures,
provenance labels) from WHO AUTHORIZED THIS EXACT HEAD SHA TO LAND.

Provenance never authorizes. The only grants are made by a GitHub-authenticated
account listed in the base-branch policy file, bound to the PR's current head
SHA:

  * an APPROVED pull-request review whose ``commit_id`` equals the head SHA, or
  * a PR comment ``/merge-authorize <40-hex head sha>``.

Commands count only as the first line of a comment, and a comment grant from
the PR's own author is ignored (agents act as that account). A later ``/merge-revoke``
comment or CHANGES_REQUESTED review withdraws that approver's grant, and any
approver's withdrawal vetoes the merge. A DISMISSED review on the head SHA is a
sticky veto (its dismissal time is not exposed). Removing the approver from the
policy file withdraws every grant they made. A new commit makes every grant
stale, because grants name the SHA they cover.

Every changed path, including the old path of a rename, must be inside the
policy's unattended allowlist (default: ``test_*.py`` modules under tests/) and outside the built-in
protected list. Every unknown or missing input fails closed. The gate only
decides; it never merges, labels, edits or promotes a draft. Callers must
re-run it on a fresh snapshot immediately before the merge write and merge
with ``--match-head-commit``.

Usage (CI)::

    python scripts/pr_merge_authorization.py --api-dir DUMPS \
        --policy policy.json [--expect-head SHA]

where DUMPS holds raw ``gh api`` responses (pr.json, files.json,
reviews.json, comments.json, rules.json). ``--snapshot FILE`` accepts an
already-assembled snapshot instead.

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
# Commands count only as the FIRST line of a comment, matching the workflow
# trigger (`startsWith(body, '/merge-authorize')`); quoting or documenting the
# syntax further down a comment, or in a code block, is not a command.
# Case-insensitive, like the workflow's startsWith(); revocation must never be
# lost to autocapitalisation.
AUTHORIZECOMMAND = re.compile(r"^/merge-authorize[ \t]+([0-9a-fA-F]{40})[ \t]*$", re.IGNORECASE)
REVOKECOMMAND = re.compile(r"^/merge-revoke\b", re.IGNORECASE)

# Same-timestamp events: a withdrawal always sorts last, so it wins a tie.
KINDRANK = {"grant": 0, "stale": 1, "revoke": 2}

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
    approvedBy: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)  # informational only

    def toJson(self) -> str:
        return json.dumps({
            "authorized": self.authorized,
            "headSha": self.headSha,
            "approvedBy": self.approvedBy,
            "reasons": self.reasons,
            "notes": self.notes,
        }, sort_keys=True)


def refuse(reasons: list[str], headSha: str | None = None, notes: list[str] | None = None) -> Decision:
    return Decision(False, reasons, headSha, [], notes or [])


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
    approvers = raw.get("authorizedApprovers")
    if not isinstance(approvers, list) or not all(isinstance(a, str) and a.strip() for a in approvers):
        problems.append("policy.authorizedApprovers must be a list of GitHub logins")
        approvers = []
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
        "authorizedApprovers": {a.strip().lower() for a in approvers},
        "allowedBaseBranches": set(bases),
        "maxChangedFiles": maxFiles,
        "protectedPaths": protected,
        "unattendedPaths": unattended,
    }, []


def login(entity: Any) -> str | None:
    if isinstance(entity, Mapping):
        user = entity.get("user") if "user" in entity else entity.get("author")
        if isinstance(user, Mapping) and isinstance(user.get("login"), str):
            return user["login"].lower()
    return None


def firstLine(body: str) -> str:
    return body.replace("\r\n", "\n").replace("\r", "\n").split("\n", 1)[0]


def collectGrants(snapshot: Mapping[str, Any], approvers: set[str], headSha: str,
                  prAuthor: str | None = None) -> tuple[set[str], list[str], list[str]]:
    """Return (granted approvers, blocking vetoes, notes).

    The latest event per trusted approver decides that approver's position.
    Any approver whose latest position is a withdrawal vetoes the merge, so one
    approver cannot override another's objection. A DISMISSED review on the
    current head is a sticky veto: GitHub keeps the review's original
    submitted_at, so its dismissal time cannot be ordered against later
    events; re-authorizing needs a new commit.
    """
    reviews = snapshot.get("reviews")
    comments = snapshot.get("comments")
    if not isinstance(reviews, list) or not isinstance(comments, list):
        return set(), ["reviews or comments could not be read; authorization is unknown"], []

    events: list[tuple[str, str, str]] = []  # (timestamp, approver, kind)
    vetoes: list[str] = []
    notes: list[str] = []
    for review in reviews:
        who = login(review)
        if who not in approvers or not isinstance(review, Mapping):
            continue
        when = review.get("submitted_at")
        state = review.get("state")
        if not isinstance(when, str) or not isinstance(state, str):
            continue
        onHead = review.get("commit_id") == headSha
        body = review.get("body")
        # "/merge-revoke" as the first line of any review (including a
        # comment-only review) withdraws, like the issue-comment form.
        if isinstance(body, str) and REVOKECOMMAND.match(firstLine(body)):
            events.append((when, who, "revoke"))
            continue
        if state == "APPROVED":
            kind = "grant" if onHead else "stale"
        elif state == "CHANGES_REQUESTED":
            kind = "revoke"
        elif state == "DISMISSED":
            # Off-head dismissals are usually GitHub's own "dismiss stale
            # approvals on push": the approval was stale, not an objection.
            if not onHead:
                kind = "stale"
            else:
                vetoes.append(f"a review by {who} on this head SHA was dismissed")
                kind = "revoke"
        else:
            continue
        events.append((when, who, kind))

    for comment in comments:
        who = login(comment)
        if who not in approvers or not isinstance(comment, Mapping):
            continue
        when = comment.get("created_at")
        body = comment.get("body")
        if not isinstance(when, str) or not isinstance(body, str):
            continue
        line = firstLine(body)
        # Revocations count however they were made: honouring one fails safe.
        if REVOKECOMMAND.match(line):
            events.append((when, who, "revoke"))
            continue
        # Any edited comment by an approver is treated as a withdrawal at its
        # creation time: an edit could have erased a revocation (it keeps the
        # approver's login and created_at). Deleted comments cannot be seen;
        # see the handoff.
        if comment.get("updated_at") != when:
            events.append((when, who, "revoke"))
            notes.append(f"an edited comment by {who} is treated as a withdrawal")
            continue
        match = AUTHORIZECOMMAND.match(line)
        if not match:
            continue
        # Not a grant if posted through a GitHub App on the approver's behalf.
        if comment.get("performed_via_github_app") is not None:
            notes.append(f"ignored a /merge-authorize comment posted through an app for {who}")
            continue
        # The account that opened the PR (including agents acting as that
        # account) cannot authorize it; GitHub already forbids self-approval
        # by review, and the comment path must not reopen that door.
        if prAuthor is None or who == prAuthor:
            notes.append(f"ignored a /merge-authorize comment by the pull request's own author ({who})" if who == prAuthor
                         else "ignored a /merge-authorize comment: pull request author is unknown")
            continue
        events.append((when, who, "grant" if match.group(1).lower() == headSha else "stale"))

    latest: dict[str, str] = {}
    for when, who, kind in sorted(events, key=lambda e: (e[0], KINDRANK[e[2]])):
        latest[who] = kind
    granted = {who for who, kind in latest.items() if kind == "grant"}
    vetoes += [f"{who} withdrew authorization" for who, kind in sorted(latest.items()) if kind == "revoke"]
    notes += [f"grant from {who} is stale (covers another commit)" for who, kind in sorted(latest.items()) if kind == "stale"]
    return granted, vetoes, notes


def evaluate(snapshot: Any, rawPolicy: Any, expectHead: str | None = None) -> Decision:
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

    notes: list[str] = []
    granted: set[str] = set()
    if not policy["authorizedApprovers"]:
        reasons.append("no approvers are authorized for unattended landing (policy list is empty)")
    else:
        author = pr.get("author")
        author = author.lower() if isinstance(author, str) and author else None
        granted, vetoes, notes = collectGrants(snapshot, policy["authorizedApprovers"], headSha, author)
        reasons.extend(vetoes)
        if not granted:
            reasons.append("no current authorization from a trusted approver covers this head SHA")

    if reasons:
        return refuse(reasons, headSha, notes)
    return Decision(True, [], headSha, sorted(granted), notes)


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


def buildSnapshot(apiDir: Path) -> dict[str, Any]:
    """Assemble the gate snapshot from raw API dumps written by the workflow.

    Files: pr.json, files.json, reviews.json, comments.json, rules.json. Built
    here, not with `jq --argjson`, so large comment threads cannot exceed the
    kernel argument-size limit, and rename sources are kept.
    """
    pr = readApiDump(apiDir / "pr.json")
    files = readApiDump(apiDir / "files.json")
    snapshot: dict[str, Any] = {
        "pullRequest": None,
        "files": None,
        "previousFiles": None,
        "reviews": readApiDump(apiDir / "reviews.json"),
        "comments": readApiDump(apiDir / "comments.json"),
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
            "headRepo": headRepo.get("full_name"),
            "baseRepo": baseRepo.get("full_name"),
            "baseRef": base.get("ref"),
            "changedFiles": pr.get("changed_files"),
            "author": (pr.get("user") or {}).get("login") if isinstance(pr.get("user"), Mapping) else None,
        }
    if isinstance(files, list) and all(isinstance(f, Mapping) and isinstance(f.get("filename"), str) for f in files):
        snapshot["files"] = [f["filename"] for f in files]
        snapshot["previousFiles"] = [f["previous_filename"] for f in files if isinstance(f.get("previous_filename"), str)]
    return snapshot


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--snapshot", type=Path, help="assembled snapshot JSON")
    source.add_argument("--api-dir", dest="apiDir", type=Path, help="directory of raw gh api dumps")
    parser.add_argument("--policy", required=True, type=Path)
    parser.add_argument("--expect-head", dest="expectHead")
    args = parser.parse_args(argv)
    try:
        policy = json.loads(args.policy.read_text(encoding="utf-8"))
        snapshot = buildSnapshot(args.apiDir) if args.apiDir else json.loads(args.snapshot.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(refuse([f"input could not be read: {type(exc).__name__}"]).toJson())
        return 2
    decision = evaluate(snapshot, policy, args.expectHead)
    print(decision.toJson())
    return 0 if decision.authorized else 1


if __name__ == "__main__":
    sys.exit(main())
