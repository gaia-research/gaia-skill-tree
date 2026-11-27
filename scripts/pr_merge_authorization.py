"""Unattended PR merge authorization gate (issue #2175).

Separates WHO/WHAT AUTHORED a pull request (provenance: bot body signatures,
provenance labels) from WHO AUTHORIZED THIS EXACT HEAD SHA TO LAND.

Provenance never authorizes. The only grants are made by a GitHub-authenticated
account listed in the base-branch policy file, bound to the PR's current head
SHA:

  * an APPROVED pull-request review whose ``commit_id`` equals the head SHA, or
  * a PR comment ``/merge-authorize <40-hex head sha>``.

A later ``/merge-revoke`` comment, a later CHANGES_REQUESTED review, or a
DISMISSED review from that approver withdraws their grant. Removing the
approver from the policy file withdraws every grant they made. A new commit
makes every grant stale, because grants name the SHA they cover.

Every unknown or missing input fails closed. The gate only decides; it never
merges, labels, edits or promotes a draft. Callers must re-run it on a fresh
snapshot immediately before the merge write and merge with
``--match-head-commit``.

Usage (CI)::

    python scripts/pr_merge_authorization.py --snapshot snapshot.json \
        --policy policy.json [--expect-head SHA]

Exit 0 = authorized (decision JSON on stdout); exit 1 = refused; exit 2 =
unusable input. All three print a single JSON decision line.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

SHAPATTERN = re.compile(r"^[0-9a-f]{40}$")
AUTHORIZECOMMAND = re.compile(r"^/merge-authorize[ \t]+([0-9a-fA-F]{40})[ \t]*$", re.MULTILINE)
REVOKECOMMAND = re.compile(r"^/merge-revoke\b", re.MULTILINE)

# Rules GitHub itself must enforce on the base branch before unattended
# landing is acceptable. If the active-rules API returns none of these (or
# cannot be read), the gate refuses: the workflow is not the only barrier.
REQUIREDRULETYPES = {"pull_request", "required_status_checks"}

DEFAULTPROTECTEDPATHS = (
    ".github/**",
    "registry/**",
    "src/gaia_cli/data/registry/**",
    "skill-trees/**",
    "founder/**",
    "docs/**",
    "scripts/**",
    "src/gaia_cli/**",
    "pyproject.toml",
    "**/package.json",
    "**/package-lock.json",
    "CLAUDE.md",
    "AGENTS.md",
    "SECURITY.md",
    "META.md",
    "GOVERNANCE.md",
)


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


def pathMatches(path: str, patterns: list[str]) -> bool:
    for pattern in patterns:
        if fnmatch.fnmatchcase(path, pattern):
            return True
        # "dir/**" also covers files directly in dir.
        if pattern.endswith("/**") and (path == pattern[:-3] or path.startswith(pattern[:-2])):
            return True
        # "**/name" also covers a top-level "name".
        if pattern.startswith("**/") and fnmatch.fnmatchcase(path, pattern[3:]):
            return True
    return False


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
    maxFiles = raw.get("maxChangedFiles", 20)
    if not isinstance(maxFiles, int) or isinstance(maxFiles, bool) or maxFiles < 1:
        problems.append("policy.maxChangedFiles must be a positive integer")
        maxFiles = 0
    protected = raw.get("protectedPaths", list(DEFAULTPROTECTEDPATHS))
    if not isinstance(protected, list) or not all(isinstance(p, str) and p for p in protected):
        problems.append("policy.protectedPaths must be a list of glob patterns")
        protected = list(DEFAULTPROTECTEDPATHS)
    # Never let a policy narrow the built-in protected surfaces.
    protected = sorted(set(protected) | set(DEFAULTPROTECTEDPATHS))
    if problems:
        return None, problems
    return {
        "authorizedApprovers": {a.strip().lower() for a in approvers},
        "allowedBaseBranches": set(bases),
        "maxChangedFiles": maxFiles,
        "protectedPaths": protected,
    }, []


def login(entity: Any) -> str | None:
    if isinstance(entity, Mapping):
        user = entity.get("user") if "user" in entity else entity.get("author")
        if isinstance(user, Mapping) and isinstance(user.get("login"), str):
            return user["login"].lower()
    return None


def collectGrants(snapshot: Mapping[str, Any], approvers: set[str], headSha: str) -> tuple[set[str], list[str]]:
    """Latest event per trusted approver decides; grants must name headSha."""
    reviews = snapshot.get("reviews")
    comments = snapshot.get("comments")
    if not isinstance(reviews, list) or not isinstance(comments, list):
        return set(), ["reviews or comments could not be read; authorization is unknown"]

    events: list[tuple[str, str, str]] = []  # (timestamp, approver, kind)
    for review in reviews:
        who = login(review)
        if who not in approvers:
            continue
        when = review.get("submitted_at") if isinstance(review, Mapping) else None
        state = review.get("state") if isinstance(review, Mapping) else None
        if not isinstance(when, str) or not isinstance(state, str):
            continue
        if state == "APPROVED":
            kind = "grant" if review.get("commit_id") == headSha else "stale"
        elif state in ("CHANGES_REQUESTED", "DISMISSED"):
            kind = "revoke"
        else:
            continue
        events.append((when, who, kind))

    for comment in comments:
        who = login(comment)
        if who not in approvers:
            continue
        when = comment.get("created_at") if isinstance(comment, Mapping) else None
        body = comment.get("body") if isinstance(comment, Mapping) else None
        if not isinstance(when, str) or not isinstance(body, str):
            continue
        if REVOKECOMMAND.search(body):
            events.append((when, who, "revoke"))
            continue
        shas = [m.lower() for m in AUTHORIZECOMMAND.findall(body)]
        if shas:
            events.append((when, who, "grant" if headSha in shas else "stale"))

    latest: dict[str, str] = {}
    for when, who, kind in sorted(events):
        latest[who] = kind
    granted = {who for who, kind in latest.items() if kind == "grant"}
    notes = [f"grant from {who} is stale (covers another commit)" for who, kind in sorted(latest.items()) if kind == "stale"]
    notes += [f"grant from {who} was withdrawn" for who, kind in sorted(latest.items()) if kind == "revoke"]
    return granted, notes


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
    changedFiles = pr.get("changedFiles")
    if not isinstance(files, list) or not all(isinstance(f, str) for f in files):
        reasons.append("changed-file list could not be read")
    elif not isinstance(changedFiles, int) or changedFiles != len(files):
        reasons.append("changed-file list is incomplete")
    else:
        if len(files) == 0:
            reasons.append("pull request changes no files")
        if len(files) > policy["maxChangedFiles"]:
            reasons.append(f"pull request changes {len(files)} files (limit {policy['maxChangedFiles']})")
        protected = sorted(f for f in files if pathMatches(f, policy["protectedPaths"]))
        if protected:
            reasons.append(f"pull request modifies protected surfaces ({len(protected)} files, e.g. {protected[0]})")

    rules = snapshot.get("baseRules")
    if not isinstance(rules, list):
        reasons.append("base-branch ruleset information is unavailable")
    else:
        ruleTypes = {r.get("type") for r in rules if isinstance(r, Mapping)}
        if not (ruleTypes & REQUIREDRULETYPES):
            reasons.append("base branch has no platform-enforced pull-request or status-check rule")

    notes: list[str] = []
    granted: set[str] = set()
    if not policy["authorizedApprovers"]:
        reasons.append("no approvers are authorized for unattended landing (policy list is empty)")
    else:
        granted, notes = collectGrants(snapshot, policy["authorizedApprovers"], headSha)
        if not granted:
            reasons.append("no current authorization from a trusted approver covers this head SHA")

    if reasons:
        return refuse(reasons, headSha, notes)
    return Decision(True, [], headSha, sorted(granted), notes)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--snapshot", required=True, type=Path)
    parser.add_argument("--policy", required=True, type=Path)
    parser.add_argument("--expect-head", dest="expectHead")
    args = parser.parse_args(argv)
    try:
        snapshot = json.loads(args.snapshot.read_text(encoding="utf-8"))
        policy = json.loads(args.policy.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(refuse([f"input could not be read: {type(exc).__name__}"]).toJson())
        return 2
    decision = evaluate(snapshot, policy, args.expectHead)
    print(decision.toJson())
    return 0 if decision.authorized else 1


if __name__ == "__main__":
    sys.exit(main())
