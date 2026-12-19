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
merge, unless it qualifies for the ONE-SHOT route (founder ratification
2026-12-20, RFC #2723, ``founder/ONESHOT_RATIFICATION_2026-12-20.md``):

  * the PR declares ``Gaia-OneShot-Profile``/``-Grant``/``-Run``/``-Executor``
    trailers naming a profile on the policy's versioned positive allowlist
    (``oneShot.profiles``) and the run grant's intake issue;
  * that issue carries exactly one unedited ``gaia-oneshot-grant`` comment for
    the run, written by an admin, bound to this repository, profile version,
    base branch and run, unexpired, followed by the grant label applied by an
    admin, with no revocation (revoke label, grant label removed, revoke
    marker) and the policy kill switch (``oneShot.enabled``) on;
  * every touched path is inside the profile's paths and outside the
    one-shot floor (``ONESHOTFLOOR``, which a policy can only extend);
  * an independent review marker for the EXACT head SHA, by a write-capable
    account, from a reviewer other than the executor, has the last word;
  * on the final evaluation (``--final``) every profile-required check has
    succeeded on that head and no check on it has failed.

Provenance still never authorizes: the trailers are pointers, the authority is
the default-branch policy plus the grant record they point to. Every unknown or missing input fails closed. The gate only decides; it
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
import datetime
import hashlib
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

# ---------------------------------------------------------------------------
# One-shot route (RFC #2723). Contract identifiers are versioned; a profile
# names its own version and a PR must declare the same one.
ONESHOTCONTRACT = "gaia-oneshot-v1"
GRANTCONTRACT = "gaia-oneshot-grant-v1"
GRANTMARKER = "gaia-oneshot-grant"
# A revocation is a comment line that is exactly the marker (optionally with
# the run ID), so prose that merely mentions the marker never revokes.
REVOKELINE = re.compile(r"^[ \t]*gaia-oneshot-revoke(?:[ \t]+(\S+))?[ \t]*$", re.MULTILINE)
REVIEWMARKER = re.compile(
    r"<!--\s*gaia-oneshot-review\s+v1\s+head=([0-9a-f]{40})\s+verdict=(approve|changes)\s+reviewer=([A-Za-z0-9._:/-]+)\s*-->")
TRAILER = re.compile(r"^Gaia-OneShot-(Profile|Grant|Run|Executor):[ \t]*(\S+)[ \t]*$", re.MULTILINE)
GRANTBLOCK = re.compile(r"```" + GRANTMARKER + r"\s*\n(.*?)\n```", re.DOTALL)
WRITEPERMISSIONS = ("admin", "maintain", "write")
# Conclusions that block a one-shot merge when they are the newest run of a check.
FAILEDCONCLUSIONS = ("failure", "timed_out", "action_required", "startup_failure", "stale")
# This gate's own job never counts as a check of the PR.
SELFCHECKNAMES = ("Auto-merge if eligible",)
# Required checks count only when GitHub Actions created them (the app the
# ruleset's required checks name, integration 15368); any app's failure blocks.
ACTIONSAPPID = 15368

# The one-shot floor: no profile can ever make these land without the founder.
# Policy, permissions, schema, code, skills/governance, founder records and
# visitor-facing design surfaces (CLAUDE.md frontend gate). A policy may ADD
# to this list (oneShot.floorPaths); it can never remove from it.
ONESHOTFLOOR = (
    ".github/**", ".githooks/**", ".claude/**", ".agents/**", ".mcp.json",
    "founder/**", "src/**", "scripts/**", "packages/**", "tests/**",
    "worker/**", "workers/**", "**/wrangler.toml",
    "registry/schema/**", "docs/schema/**",
    "docs/js/**", "docs/css/**", "docs/badges/**", "docs/og/**", "docs/assets/**",
    "**/*.js", "**/*.mjs", "**/*.css", "**/*.py", "**/*.sh", "**/*.toml",
    "**/*.yml", "**/*.yaml", "**/package.json", "**/package-lock.json", "uv.lock",
    "**/CLAUDE.md", "**/AGENTS.md", "**/GEMINI.md", "SECURITY.md", "META.md",
    "GOVERNANCE.md", "CONTEXT.md", "CONTRIBUTING.md", "DEV.md",
    "**/pytest.ini", "**/tox.ini", "**/setup.cfg", "**/.gitattributes", "**/.gitignore",
    "**/.gitmodules", "**/*.html", "**/*.htm", "**/*.svg",
)
# Exceptions the floor allows ONLY when a profile also lists them: generated,
# whole-file-checked pages (docs/u profile pages are regenerated and diffed by
# the required check) and the graph SVG; stat pages are numbers-only guarded.
ONESHOTFLOOREXCEPTIONS = ("docs/**/*.html", "docs/graph/gaia.svg")
# Pages regenerated as WHOLE files and diffed by the required check
# (build_docs.py --check, profiles step). Every other docs page a profile lists
# must be region-guarded or numbers-only guarded, so a hand-made design change
# outside the build's generated regions can never ride a one-shot PR.
WHOLEFILEGENERATED = ("docs/u/*/index.html", "docs/graph/gaia.svg", "docs/sitemap.xml")


@dataclass
class Decision:
    authorized: bool
    reasons: list[str] = field(default_factory=list)  # blocking reasons
    headSha: str | None = None
    notes: list[str] = field(default_factory=list)  # informational only
    route: str | None = None  # "unattended" or "one-shot" when authorized
    receipt: dict[str, Any] | None = None  # one-shot decision receipt

    def toJson(self) -> str:
        out = {
            "authorized": self.authorized,
            "headSha": self.headSha,
            "reasons": self.reasons,
            "notes": self.notes,
        }
        if self.route is not None:
            out["route"] = self.route
        if self.receipt is not None:
            out["receipt"] = self.receipt
        return json.dumps(out, sort_keys=True)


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


def floorMatches(path: str, patterns: list[str]) -> bool:
    """Floor matching is case-insensitive (S6: "evil.JS" must not dodge "**/*.js")
    and refuses odd path segments outright."""
    if path.startswith(("/", "./")) or "/../" in f"/{path}/" or "\\" in path:
        return True
    lowered = path.lower()
    if any(globRegex(p).match(lowered) for p in ONESHOTFLOOREXCEPTIONS):
        return any(globRegex(p.lower()).match(lowered) for p in patterns
                   if p not in ("**/*.html", "**/*.htm", "**/*.svg"))
    return any(globRegex(p.lower()).match(lowered) for p in patterns)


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
    oneShot, oneShotProblems = loadOneShot(raw.get("oneShot"))
    problems.extend(oneShotProblems)
    if problems:
        return None, problems
    return {
        "allowedBaseBranches": set(bases),
        "maxChangedFiles": maxFiles,
        "protectedPaths": protected,
        "unattendedPaths": unattended,
        "oneShot": oneShot,
    }, []


def isPatternList(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(p, str) and p for p in value)


def loadOneShot(raw: Any) -> tuple[dict[str, Any] | None, list[str]]:
    """Validate the optional ``oneShot`` section. Absent means the route is off."""
    if raw is None:
        return None, []
    if not isinstance(raw, Mapping):
        return None, ["policy.oneShot must be an object"]
    problems: list[str] = []
    if raw.get("contract") != ONESHOTCONTRACT:
        problems.append(f"policy.oneShot.contract must be {ONESHOTCONTRACT}")
    enabled = raw.get("enabled")
    if not isinstance(enabled, bool):
        problems.append("policy.oneShot.enabled must be true or false")
    labels = {}
    for key in ("grantLabel", "revokeLabel"):
        value = raw.get(key)
        if not isinstance(value, str) or not value:
            problems.append(f"policy.oneShot.{key} must be a label name")
        labels[key] = value
    maxAge = raw.get("grantMaxAgeDays")
    if not isinstance(maxAge, int) or isinstance(maxAge, bool) or not 1 <= maxAge <= 30:
        problems.append("policy.oneShot.grantMaxAgeDays must be an integer from 1 to 30")
    floor = raw.get("floorPaths", [])
    if not isPatternList(floor):
        problems.append("policy.oneShot.floorPaths must be a list of glob patterns")
        floor = []
    profiles: dict[str, dict[str, Any]] = {}
    rawProfiles = raw.get("profiles")
    if not isinstance(rawProfiles, Mapping) or not rawProfiles:
        problems.append("policy.oneShot.profiles must be a non-empty object")
        rawProfiles = {}
    for name, prof in rawProfiles.items():
        where = f"policy.oneShot.profiles.{name}"
        if not isinstance(prof, Mapping):
            problems.append(f"{where} must be an object")
            continue
        version = prof.get("version")
        if not isinstance(version, int) or isinstance(version, bool) or version < 1:
            problems.append(f"{where}.version must be a positive integer")
        if not isinstance(prof.get("skill"), str) or not prof.get("skill"):
            problems.append(f"{where}.skill must name the conducting skill")
        bases = prof.get("allowedBaseBranches")
        if not isPatternList(bases):
            problems.append(f"{where}.allowedBaseBranches must be a list of branch names")
        maxFiles = prof.get("maxChangedFiles")
        if not isinstance(maxFiles, int) or isinstance(maxFiles, bool) or not 1 <= maxFiles < COMPAREFILECAP:
            problems.append(f"{where}.maxChangedFiles must be an integer from 1 to {COMPAREFILECAP - 1}")
        if not isPatternList(prof.get("paths")) or not prof.get("paths"):
            problems.append(f"{where}.paths must be a non-empty list of glob patterns")
        checks = prof.get("requiredChecks")
        if not isPatternList(checks) or not checks:
            problems.append(f"{where}.requiredChecks must name at least one check")
        headPatterns = prof.get("headBranches")
        if not isPatternList(headPatterns) or not headPatterns or not all("{grantIssue}" in h for h in headPatterns):
            problems.append(f"{where}.headBranches must list branch patterns containing {{grantIssue}}")
            headPatterns = []
        regionOnly = prof.get("regionOnlyPaths", [])
        if not isPatternList(regionOnly):
            problems.append(f"{where}.regionOnlyPaths must be a list of glob patterns")
            regionOnly = []
        numericOnly = prof.get("numericOnlyPaths", [])
        if not isPatternList(numericOnly):
            problems.append(f"{where}.numericOnlyPaths must be a list of glob patterns")
            numericOnly = []
        if prof.get("requireIndependentReview") is not True:
            # Independent review is never waived by a profile (RFC #2723).
            problems.append(f"{where}.requireIndependentReview must be true")
        profiles[str(name)] = {
            "version": version,
            "skill": prof.get("skill"),
            "allowedBaseBranches": set(bases) if isPatternList(bases) else set(),
            "maxChangedFiles": maxFiles,
            "paths": list(prof.get("paths") or []),
            "requiredChecks": list(checks or []),
            "numericOnlyPaths": list(numericOnly),
            "headBranches": list(headPatterns or []),
            "regionOnlyPaths": list(regionOnly),
        }
    if problems:
        return None, problems
    return {
        "enabled": enabled,
        "grantLabel": labels["grantLabel"],
        "revokeLabel": labels["revokeLabel"],
        "grantMaxAgeDays": maxAge,
        "floorPaths": sorted(set(floor) | set(ONESHOTFLOOR)),
        "profiles": profiles,
    }, []


def commonReasons(snapshot: Mapping[str, Any], pr: Mapping[str, Any], headSha: str,
                  expectHead: str | None, expectBase: str | None) -> list[str]:
    """Checks every route shares: snapshot consistency, PR state, ruleset."""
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

    rules = snapshot.get("baseRules")
    if not isinstance(rules, list):
        reasons.append("base-branch ruleset information is unavailable")
    else:
        ruleTypes = {r.get("type") for r in rules if isinstance(r, Mapping)}
        if REQUIREDRULETYPE not in ruleTypes:
            reasons.append("base branch has no platform-enforced required-status-checks rule")
    return reasons


def touchedPaths(snapshot: Mapping[str, Any], pr: Mapping[str, Any]) -> tuple[list[str] | None, str | None]:
    """Every touched path (both sides of a rename), or a reason it is unknown."""
    files = snapshot.get("files")
    previousFiles = snapshot.get("previousFiles")
    changedFiles = pr.get("changedFiles")
    if not isinstance(files, list) or not all(isinstance(f, str) for f in files):
        return None, "changed-file list could not be read"
    if not isinstance(previousFiles, list) or not all(isinstance(f, str) for f in previousFiles):
        return None, "renamed-file sources could not be read"
    if not isinstance(changedFiles, int) or changedFiles != len(files):
        return None, "changed-file list is incomplete"
    if not files:
        return None, "pull request changes no files"
    return sorted(set(files) | set(previousFiles)), None


def unattendedReasons(policy: Mapping[str, Any], pr: Mapping[str, Any], touched: list[str],
                      fileCount: int) -> list[str]:
    reasons: list[str] = []
    if pr.get("baseRef") not in policy["allowedBaseBranches"]:
        reasons.append("base branch is not eligible for unattended landing")
    if fileCount > policy["maxChangedFiles"]:
        reasons.append(f"pull request changes {fileCount} files (limit {policy['maxChangedFiles']})")
    protected = [f for f in touched if pathMatches(f, policy["protectedPaths"])]
    if protected:
        reasons.append(f"pull request touches protected surfaces ({len(protected)} paths, e.g. {protected[0]})")
    outside = [f for f in touched if not pathMatches(f, policy["unattendedPaths"])]
    if outside:
        reasons.append(f"pull request touches paths outside the unattended allowlist ({len(outside)} paths, e.g. {outside[0]})")
    return reasons


def evaluate(snapshot: Any, rawPolicy: Any, expectHead: str | None = None,
             expectBase: str | None = None, now: str | None = None,
             final: bool = False) -> Decision:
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

    common = commonReasons(snapshot, pr, headSha, expectHead, expectBase)
    touched, unknown = touchedPaths(snapshot, pr)
    fileCount = len(snapshot.get("files") or [])
    if touched is None:
        return refuse(common + [unknown], headSha)

    standard = unattendedReasons(policy, pr, touched, fileCount)
    if not common and not standard:
        return Decision(True, [], headSha, route="unattended")

    trailers = parseTrailers(pr.get("body"))
    if not trailers:
        return refuse(common + standard, headSha)
    # A PR that declares the one-shot route is judged ONLY on that route: the
    # standard refusals are context, never a second path to authority.
    oneShotReasons, receipt = evaluateOneShot(snapshot, policy, pr, headSha, touched,
                                              fileCount, trailers, now, final)
    reasons = common + oneShotReasons
    if reasons:
        return refuse(reasons, headSha, notes=[f"unattended route: {r}" for r in standard])
    return Decision(True, [], headSha, route="one-shot", receipt=receipt)


def parseTrailers(body: Any) -> dict[str, str] | None:
    """The four one-shot trailers, or None when the PR declares none.

    A duplicated trailer is kept as ambiguous so the route refuses."""
    if not isinstance(body, str):
        return None
    found: dict[str, str] = {}
    for key, value in TRAILER.findall(body):
        key = key.lower()
        found[key] = value if key not in found else "\x00ambiguous"
    return found or None


def parseIso(value: Any) -> datetime.datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else None


def permissionOf(snapshot: Mapping[str, Any], login: Any) -> str | None:
    perms = snapshot.get("permissions")
    if not isinstance(perms, Mapping) or not isinstance(login, str):
        return None
    value = perms.get(login)
    return value if isinstance(value, str) else None


def unedited(item: Mapping[str, Any]) -> bool:
    created = item.get("createdAt")
    return isinstance(created, str) and item.get("updatedAt") == created


def evaluateOneShot(snapshot: Mapping[str, Any], policy: Mapping[str, Any], pr: Mapping[str, Any],
                    headSha: str, touched: list[str], fileCount: int, trailers: Mapping[str, str],
                    now: str | None, final: bool) -> tuple[list[str], dict[str, Any] | None]:
    reasons: list[str] = []
    oneShot = policy.get("oneShot")
    if oneShot is None:
        return ["one-shot route is not configured in the default-branch policy"], None
    if oneShot["enabled"] is not True:
        return ["one-shot route is switched off (policy.oneShot.enabled is false)"], None
    missing = [k for k in ("profile", "grant", "run", "executor") if k not in trailers]
    if missing:
        return [f"one-shot trailers missing: {', '.join('Gaia-OneShot-' + m.title() for m in missing)}"], None
    if any(v == "\x00ambiguous" for v in trailers.values()):
        return ["a one-shot trailer is declared more than once"], None

    profileRef = trailers["profile"]
    name, _, versionText = profileRef.partition("@")
    profile = oneShot["profiles"].get(name)
    if profile is None:
        return [f"profile {name!r} is not on the one-shot allowlist"], None
    if versionText != str(profile["version"]):
        return [f"profile {name} declares version {versionText or '?'}; the policy allows version {profile['version']}"], None
    grantRef = trailers["grant"].lstrip("#")
    if not grantRef.isdigit():
        return ["Gaia-OneShot-Grant must be an issue number"], None
    runId = trailers["run"]
    executor = trailers["executor"]

    # --- the PR belongs to this run: its head branch names the grant issue ---
    headRef = pr.get("headRef")
    allowedHeads = [h.replace("{grantIssue}", grantRef) for h in profile["headBranches"]]
    if not isinstance(headRef, str) or not pathMatches(headRef, allowedHeads):
        reasons.append(f"head branch {headRef!r} is not a branch of grant issue #{grantRef} for profile {name}")

    # --- paths: profile allowlist, never the floor ---------------------------
    if pr.get("baseRef") not in profile["allowedBaseBranches"]:
        reasons.append(f"base branch is not allowed for profile {name}")
    if fileCount > profile["maxChangedFiles"]:
        reasons.append(f"pull request changes {fileCount} files (profile limit {profile['maxChangedFiles']})")
    floored = [f for f in touched if floorMatches(f, oneShot["floorPaths"])]
    if floored:
        reasons.append(f"pull request touches the one-shot floor ({len(floored)} paths, e.g. {floored[0]}); a mixed diff takes the founder gate")
    outside = [f for f in touched if not pathMatches(f, profile["paths"])]
    if outside:
        reasons.append(f"pull request touches paths outside profile {name} ({len(outside)} paths, e.g. {outside[0]})")

    # Hand-maintained pages that the build only restamps (stat strips, dates):
    # their diff may change digits and dates and nothing else.
    for path in touched:
        lowered = path.lower()
        guarded = (pathMatches(path, profile["numericOnlyPaths"]) or pathMatches(path, profile["regionOnlyPaths"]))
        wholeFile = pathMatches(path, list(WHOLEFILEGENERATED))
        if lowered.endswith((".html", ".htm", ".svg")) and not guarded and not wholeFile:
            reasons.append(f"{path} is a page that is neither whole-file generated nor region-guarded (founder gate)")
        if wholeFile:
            continue
        if pathMatches(path, profile["numericOnlyPaths"]):
            problem = numericOnlyProblem(snapshot, path)
            if problem:
                reasons.append(problem)
        if pathMatches(path, profile["regionOnlyPaths"]):
            problem = regionOnlyProblem(snapshot, path)
            if problem:
                reasons.append(problem)

    # --- grant ---------------------------------------------------------------
    grantData = snapshot.get("grantIssue")
    grant: dict[str, Any] | None = None
    nowTime = parseIso(now) if now else None
    if nowTime is None:
        reasons.append("evaluation time is missing; grant expiry cannot be checked")
    if not isinstance(grantData, Mapping) or str(grantData.get("number")) != grantRef:
        reasons.append(f"grant issue #{grantRef} could not be read")
    else:
        grant, grantReasons = verifyGrant(snapshot, grantData, oneShot, name, profile, runId, pr, nowTime)
        reasons.extend(grantReasons)

    # --- independent review of the exact head --------------------------------
    reviewReasons, reviewer = verifyReview(snapshot, headSha, executor, pr.get("author"))
    reasons.extend(reviewReasons)

    # --- checks ---------------------------------------------------------------
    checkReasons = verifyChecks(snapshot, profile["requiredChecks"], headSha, final)
    reasons.extend(checkReasons)

    if reasons:
        return reasons, None
    return [], {
        "contract": ONESHOTCONTRACT,
        "profile": name,
        "profileVersion": profile["version"],
        "runId": runId,
        "grantIssue": int(grantRef),
        "grantCommentId": grant.get("commentId") if grant else None,
        "executor": executor,
        "reviewer": reviewer,
        "headSha": headSha,
        "baseRef": pr.get("baseRef"),
        "requiredChecks": profile["requiredChecks"],
        "final": final,
        "evaluatedAt": now,
    }


# Whole month words only (S1: a prefix match let "Marketplace" -> "Margarine"
# pass), and only free-standing numbers: a digit run touching a letter, dot,
# slash, hyphen or underscore (an asset version such as lib1.js, a URL path)
# is left as is, so changing it changes the normalized line.
MONTHS = re.compile(
    r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|"
    r"Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\b")
FREENUMBER = re.compile(r"(?<![A-Za-z0-9_./\-])\d[\d,]*(?![A-Za-z0-9_/\-]|\.[A-Za-z0-9])")


TAG = re.compile(r"(<[^>]*>)")


def normalizeNumeric(line: str, html: bool = False) -> str:
    if not html:
        return FREENUMBER.sub("#", MONTHS.sub("@", line))
    # In HTML only text strictly BETWEEN two tags on a line with balanced
    # brackets may change. Text before the first or after the last tag is
    # literal, so a tag continuing onto another line, a script or style body
    # line, or an attribute (opacity:1, width=100) cannot change.
    line = SNAPSHOTATTR.sub('data-snapshot="@"', line)
    line = DESCRIPTIONATTR.sub(lambda m: m.group(1) + FREENUMBER.sub("#", m.group(2)) + m.group(3), line)
    if line.count("<") != line.count(">"):
        return line
    parts = TAG.split(line)
    return "".join(part if (TAG.fullmatch(part) or index in (0, len(parts) - 1))
                   else FREENUMBER.sub("#", MONTHS.sub("@", part))
                   for index, part in enumerate(parts))


# The one attribute the build restamps on every regeneration of the stat pages.
SNAPSHOTATTR = re.compile(r'data-snapshot="\d{4}-\d{2}-\d{2}"')


# Generated regions, optionally named (prerender.mjs writes
# "<!-- gaia:atlas-start:top -->" ... "<!-- gaia:atlas-end:top -->"). The name
# group always participates (possibly empty) so the end backreference matches.
REGION = re.compile(r"(<!-- gaia:([a-z0-9-]+)-start(:[a-z0-9-]+|) -->)(.*?)(<!-- gaia:\2-end\3 -->)", re.DOTALL)
# Count restamps in page descriptions (SEO text inside a tag attribute).
DESCRIPTIONATTR = re.compile(r'(<meta (?:name|property)="(?:description|og:description|twitter:description)" content=")([^"<>]*)(")')


def regionOnlyProblem(snapshot: Mapping[str, Any], path: str) -> str | None:
    """None when ``path`` changed only inside build-generated
    ``<!-- gaia:<name>-start -->`` ... ``-end -->`` regions. Outside them an HTML
    page may only restamp numbers and dates in text between tags, line for line
    (the same rule as numericOnlyPaths); any other file must be identical."""
    contents = snapshot.get("fileContents")
    pair = contents.get(path) if isinstance(contents, Mapping) else None
    if not isinstance(pair, Mapping) or not isinstance(pair.get("base"), str) or not isinstance(pair.get("head"), str):
        return f"{path} may change only inside generated regions, but its base/head contents are unavailable"

    def outside(text: str) -> str:
        return REGION.sub(lambda m: m.group(1) + m.group(5), text)

    base, head = outside(pair["base"]), outside(pair["head"])
    if path.lower().endswith((".html", ".htm")):
        baseLines, headLines = base.split("\n"), head.split("\n")
        same = len(baseLines) == len(headLines) and all(
            normalizeNumeric(a, True) == normalizeNumeric(b, True) for a, b in zip(baseLines, headLines))
    else:
        same = base == head
    if not same:
        return f"{path} changes text outside its generated regions (founder gate)"
    return None


def numericOnlyProblem(snapshot: Mapping[str, Any], path: str) -> str | None:
    """None when the file's patch only rewrites lines in place, changing only
    free-standing numbers and month names (in HTML: only in text, not tags)."""
    patches = snapshot.get("filePatches")
    patch = patches.get(path) if isinstance(patches, Mapping) else None
    if not isinstance(patch, str):
        return f"{path} may change only numbers and dates, but its patch is unavailable"
    html = path.lower().endswith((".html", ".htm"))
    problem = f"{path} changes more than numbers and dates (design surface; founder gate)"
    removed: list[str] = []
    added: list[str] = []

    def flush() -> bool:
        # Each run of removed lines must be followed by exactly as many added
        # lines, equal pairwise after normalization: an in-place restamp. A
        # moved, inserted or deleted line breaks the pairing.
        ok = len(removed) == len(added) and all(
            normalizeNumeric(a, html) == normalizeNumeric(b, html) for a, b in zip(removed, added))
        removed.clear()
        added.clear()
        return ok

    # Compare patches carry no file headers: every "+"/"-" line is content
    # (a "+++" line is an added line starting "++"). Only hunk headers and the
    # no-newline marker are structure.
    for line in patch.splitlines():
        if line.startswith("\\"):
            continue
        if line.startswith("-"):
            if added and not flush():
                return problem
            removed.append(line[1:])
        elif line.startswith("+"):
            added.append(line[1:])
        else:  # context line or hunk header ends a change run
            if (removed or added) and not flush():
                return problem
    if (removed or added) and not flush():
        return problem
    return None


def verifyGrant(snapshot: Mapping[str, Any], issue: Mapping[str, Any], oneShot: Mapping[str, Any],
                name: str, profile: Mapping[str, Any], runId: str, pr: Mapping[str, Any],
                nowTime: datetime.datetime | None) -> tuple[dict[str, Any] | None, list[str]]:
    reasons: list[str] = []
    labels = issue.get("labels")
    labels = labels if isinstance(labels, list) else []
    if oneShot["revokeLabel"] in labels:
        reasons.append("grant is revoked (revoke label present)")
    if oneShot["grantLabel"] not in labels:
        reasons.append("grant label is not on the grant issue")

    comments = issue.get("comments")
    comments = comments if isinstance(comments, list) else []
    candidates = []
    for comment in comments:
        if not isinstance(comment, Mapping) or not isinstance(comment.get("body"), str):
            continue
        body = comment["body"]
        if permissionOf(snapshot, comment.get("author")) == "admin" and any(
                target in ("", runId) for target in REVOKELINE.findall(body)):
            reasons.append("grant is revoked (admin revoke marker on the grant issue)")
        match = GRANTBLOCK.search(body)
        if not match:
            continue
        try:
            data = json.loads(match.group(1))
        except ValueError:
            continue
        if isinstance(data, Mapping) and data.get("runId") == runId:
            candidates.append((comment, data))
    if not candidates:
        reasons.append(f"no gaia-oneshot-grant record for run {runId} on the grant issue")
        return None, reasons
    if len(candidates) > 1:
        reasons.append(f"more than one grant record for run {runId}; ambiguous grants never authorize")
        return None, reasons
    comment, data = candidates[0]
    if permissionOf(snapshot, comment.get("author")) != "admin":
        reasons.append("grant record was not written by an admin")
    if not unedited(comment):
        reasons.append("grant record was edited after it was written")
    if data.get("contract") != GRANTCONTRACT:
        reasons.append(f"grant record contract is not {GRANTCONTRACT}")
    if (data.get("profile") != name or type(data.get("profileVersion")) is not int
            or data.get("profileVersion") != profile["version"]):
        reasons.append("grant record names a different profile or version")
    if data.get("repository") != pr.get("baseRepo"):
        reasons.append("grant record is bound to a different repository")
    baseBranches = data.get("baseBranches")
    if not isinstance(baseBranches, list) or pr.get("baseRef") not in baseBranches:
        reasons.append("grant record does not cover this base branch")
    granted = parseIso(data.get("grantedAt"))
    expires = parseIso(data.get("expiresAt"))
    commentTime = parseIso(comment.get("createdAt"))
    if granted is None or expires is None or commentTime is None:
        reasons.append("grant record times are missing or malformed")
    else:
        if expires <= granted:
            reasons.append("grant record expires before it was granted")
        elif (expires - granted).total_seconds() > oneShot["grantMaxAgeDays"] * 86400:
            reasons.append(f"grant lifetime exceeds {oneShot['grantMaxAgeDays']} days")
        if granted > commentTime + datetime.timedelta(minutes=5):
            reasons.append("grant record is dated after the comment that carries it")
        if nowTime is not None and nowTime >= expires:
            reasons.append("grant has expired")

    # The grant label must be applied by an admin AFTER the grant record, and
    # must not have been removed since (removal revokes).
    events = issue.get("labelEvents")
    events = events if isinstance(events, list) else []
    applied = None
    for event in events:
        if not isinstance(event, Mapping) or event.get("label") != oneShot["grantLabel"]:
            continue
        if event.get("event") == "labeled":
            applied = event
        elif event.get("event") == "unlabeled":
            applied = None
    if applied is None:
        reasons.append("grant label has no standing 'labeled' event (removed, or events unreadable)")
    else:
        labelTime = parseIso(applied.get("createdAt"))
        if permissionOf(snapshot, applied.get("actor")) != "admin":
            reasons.append("grant label was not applied by an admin")
        if labelTime is None or commentTime is None or labelTime < commentTime:
            reasons.append("grant label predates the grant record it confirms")
    return {"commentId": comment.get("id"), **dict(data)}, reasons


def verifyReview(snapshot: Mapping[str, Any], headSha: str, executor: str,
                 prAuthor: Any = None) -> tuple[list[str], str | None]:
    """The newest review marker for this exact head must approve.

    An edited marker for this head blocks (S4). A write-capable account other
    than an admin cannot review a PR it authored (S3); admins are exempt only
    because founder-launched agents share the founder's account (ratification
    §II identity limitation). Reviewer and executor ids compare case-insensitively.
    """
    comments = snapshot.get("prComments")
    if not isinstance(comments, list):
        return ["pull request comments could not be read"], None
    verdicts = []
    for comment in comments:
        if not isinstance(comment, Mapping) or not isinstance(comment.get("body"), str):
            continue
        for head, verdict, reviewer in REVIEWMARKER.findall(comment["body"]):
            if head != headSha:
                continue
            permission = permissionOf(snapshot, comment.get("author"))
            if permission not in WRITEPERMISSIONS:
                continue  # outsiders cannot review on a public repository
            if not unedited(comment):
                return ["a review marker for the exact head was edited; review again"], None
            if comment.get("author") == prAuthor and permission != "admin":
                return ["a review marker was posted by the pull request's author"], None
            verdicts.append((comment.get("createdAt") or "", verdict, reviewer))
    if not verdicts:
        return ["no independent review marker for the exact head SHA (stale or missing review)"], None
    verdicts.sort()
    _, verdict, reviewer = verdicts[-1]
    if verdict != "approve":
        return ["the newest review of the exact head requests changes"], reviewer
    if reviewer.lower() == executor.lower():
        return ["the reviewer is the executor; self-review never authorizes"], reviewer
    return [], reviewer


def verifyChecks(snapshot: Mapping[str, Any], required: list[str], headSha: str,
                 final: bool) -> list[str]:
    runs = snapshot.get("checkRuns")
    if not isinstance(runs, list):
        return ["check runs could not be read"] if final else []
    reasons: list[str] = []
    failed = set()
    newestActions: dict[str, Mapping[str, Any]] = {}
    for run in runs:
        if not isinstance(run, Mapping) or run.get("headSha") != headSha:
            continue
        runName = run.get("name")
        if not isinstance(runName, str) or runName in SELFCHECKNAMES:
            continue
        # S5: a failure from ANY run blocks, so a later same-named run (from
        # any app or branch) cannot hide it.
        if run.get("conclusion") in FAILEDCONCLUSIONS:
            failed.add(runName)
        if run.get("appId") != ACTIONSAPPID:
            continue
        if runName not in newestActions or str(run.get("startedAt") or "") >= str(newestActions[runName].get("startedAt") or ""):
            newestActions[runName] = run
    if failed:
        reasons.append(f"checks failed on the head SHA: {', '.join(sorted(failed))}")
    if final:
        notGreen = [n for n in required if newestActions.get(n, {}).get("conclusion") != "success"]
        if notGreen:
            reasons.append(f"required checks are not green (from GitHub Actions) on the head SHA: {', '.join(notGreen)}")
    return reasons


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
            "body": pr.get("body"),
            "headRef": head.get("ref"),
            "author": (pr.get("user") or {}).get("login") if isinstance(pr.get("user"), Mapping) else None,
        }
    addOneShotData(snapshot, apiDir)
    if not isinstance(compare, Mapping):
        return snapshot
    baseCommit = compare.get("base_commit") if isinstance(compare.get("base_commit"), Mapping) else {}
    snapshot["diffRange"] = {"baseSha": baseCommit.get("sha"), "headSha": compareHead(compare)}
    files = compare.get("files")
    if (isinstance(files, list) and len(files) < COMPAREFILECAP
            and all(isinstance(f, Mapping) and isinstance(f.get("filename"), str) for f in files)):
        snapshot["files"] = [f["filename"] for f in files]
        snapshot["filePatches"] = {f["filename"]: f.get("patch") for f in files if isinstance(f.get("patch"), str)}
        # A renamed (or copied) entry without its source path cannot be
        # checked against the protected list: leave previousFiles unknown so
        # the gate refuses instead of treating the list as complete.
        if not any(f.get("status") in RENAMESTATUSES and not isinstance(f.get("previous_filename"), str) for f in files):
            snapshot["previousFiles"] = [f["previous_filename"] for f in files if isinstance(f.get("previous_filename"), str)]
    return snapshot


def commentRows(raw: Any) -> list[dict[str, Any]] | None:
    if not isinstance(raw, list):
        return None
    rows = []
    for item in raw:
        if not isinstance(item, Mapping):
            continue
        user = item.get("user") if isinstance(item.get("user"), Mapping) else {}
        rows.append({"id": item.get("id"), "author": user.get("login"), "body": item.get("body"),
                     "createdAt": item.get("created_at"), "updatedAt": item.get("updated_at")})
    return rows


def addOneShotData(snapshot: dict[str, Any], apiDir: Path) -> None:
    """Optional one-shot dumps: grant issue, its comments and label events,
    PR comments, check runs for the head SHA, and collaborator permissions.
    Missing files leave the fields unknown, and the one-shot route refuses."""
    issue = readApiDump(apiDir / "grant-issue.json")
    if isinstance(issue, Mapping):
        labels = [l.get("name") for l in issue.get("labels") or [] if isinstance(l, Mapping)]
        events = readApiDump(apiDir / "grant-events.json")
        snapshot["grantIssue"] = {
            "number": issue.get("number"),
            "state": issue.get("state"),
            "labels": labels,
            "comments": commentRows(readApiDump(apiDir / "grant-comments.json")),
            "labelEvents": [
                {"event": e.get("event"), "label": (e.get("label") or {}).get("name"),
                 "actor": (e.get("actor") or {}).get("login"), "createdAt": e.get("created_at")}
                for e in events if isinstance(e, Mapping) and e.get("event") in ("labeled", "unlabeled")
            ] if isinstance(events, list) else None,
        }
    snapshot["prComments"] = commentRows(readApiDump(apiDir / "pr-comments.json"))
    checks = readApiDump(apiDir / "check-runs.json")
    if isinstance(checks, list) and checks and all(isinstance(c, Mapping) for c in checks) and "check_runs" in checks[0]:
        checks = [run for page in checks for run in page.get("check_runs") or []]
    elif isinstance(checks, Mapping):
        checks = checks.get("check_runs")
    snapshot["checkRuns"] = [
        {"name": c.get("name"), "headSha": c.get("head_sha"), "status": c.get("status"),
         "conclusion": c.get("conclusion"), "startedAt": c.get("started_at"),
         "appId": (c.get("app") or {}).get("id") if isinstance(c.get("app"), Mapping) else None}
        for c in checks if isinstance(c, Mapping)
    ] if isinstance(checks, list) else None
    contents: dict[str, Any] = {}
    compare = readApiDump(apiDir / "compare.json")
    changed = [f.get("filename") for f in (compare.get("files") or [])] if isinstance(compare, Mapping) else []
    for path in changed:
        if not isinstance(path, str):
            continue
        key = contentKey(path)
        baseDump, headDump = apiDir / f"content-{key}.base", apiDir / f"content-{key}.head"
        sidecar = apiDir / f"content-{key}.path"
        # The dumps must say which path they hold; otherwise they are ignored
        # and the region guard refuses for missing contents.
        try:
            owner = sidecar.read_text(encoding="utf-8").strip()
        except OSError:
            owner = None
        if owner == path and baseDump.exists() and headDump.exists():
            contents[path] = {"base": baseDump.read_text(encoding="utf-8"), "head": headDump.read_text(encoding="utf-8")}
    snapshot["fileContents"] = contents
    perms = readApiDump(apiDir / "permissions.json")
    snapshot["permissions"] = dict(perms) if isinstance(perms, Mapping) else None


def contentKey(path: str) -> str:
    """Injective dump-file key for a path's base/head contents
    (content-<key>.base/.head, with the path itself in content-<key>.path).
    A digest, not a slug: "docs/a/b" and "docs/a-b" must never share dumps."""
    return hashlib.sha256(path.encode("utf-8")).hexdigest()[:32]


def contentPathsFor(apiDir: Path, policy: Any) -> list[str]:
    """Changed paths whose contents a one-shot region guard needs."""
    compare = readApiDump(apiDir / "compare.json")
    files = [f.get("filename") for f in (compare.get("files") or [])] if isinstance(compare, Mapping) else []
    patterns: set[str] = set()
    profiles = ((policy or {}).get("oneShot") or {}).get("profiles") or {}
    for prof in profiles.values():
        if isinstance(prof, Mapping):
            patterns.update(p for p in prof.get("regionOnlyPaths") or [] if isinstance(p, str))
    return [f for f in files if isinstance(f, str) and pathMatches(f, sorted(patterns))
            and not pathMatches(f, list(WHOLEFILEGENERATED))]


def grantIssueOf(apiDir: Path) -> str:
    """The grant issue number a PR declares (for the workflow's fetch), or ''."""
    pr = readApiDump(apiDir / "pr.json")
    trailers = parseTrailers(pr.get("body") if isinstance(pr, Mapping) else None) or {}
    ref = trailers.get("grant", "").lstrip("#")
    return ref if ref.isdigit() else ""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--snapshot", type=Path, help="assembled snapshot JSON")
    source.add_argument("--api-dir", dest="apiDir", type=Path, help="directory of raw gh api dumps")
    parser.add_argument("--policy", type=Path)
    parser.add_argument("--expect-head", dest="expectHead")
    parser.add_argument("--expect-base", dest="expectBase")
    parser.add_argument("--now", help="evaluation time (ISO 8601 UTC); required for the one-shot route")
    parser.add_argument("--final", action="store_true",
                        help="final pre-merge evaluation: one-shot required checks must be green")
    parser.add_argument("--print-content-paths", dest="printContentPaths", action="store_true",
                        help="print 'key<TAB>path' for changed files the region guard needs, then exit")
    parser.add_argument("--print-grant-issue", dest="printGrantIssue", action="store_true",
                        help="print the grant issue number declared by pr.json in --api-dir and exit")
    args = parser.parse_args(argv)
    if args.printContentPaths:
        try:
            policy = json.loads(args.policy.read_text(encoding="utf-8")) if args.policy else None
        except (OSError, ValueError):
            policy = None
        for path in contentPathsFor(args.apiDir, policy) if args.apiDir else []:
            print(f"{contentKey(path)}\t{path}")
        return 0
    if args.printGrantIssue:
        print(grantIssueOf(args.apiDir) if args.apiDir else "")
        return 0
    if args.policy is None:
        parser.error("--policy is required")
    try:
        policy = json.loads(args.policy.read_text(encoding="utf-8"))
        snapshot = buildSnapshot(args.apiDir) if args.apiDir else json.loads(args.snapshot.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(refuse([f"input could not be read: {type(exc).__name__}"]).toJson())
        return 2
    decision = evaluate(snapshot, policy, args.expectHead, args.expectBase, args.now, args.final)
    print(decision.toJson())
    return 0 if decision.authorized else 1


if __name__ == "__main__":
    sys.exit(main())
