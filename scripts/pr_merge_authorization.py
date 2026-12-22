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
    one-shot floor. The floor has two layers (docs/adr/0001-steward-one-shot.md):
    ``ABSOLUTEFLOOR`` is pinned here and nothing lifts it; ``ONESHOTFLOOR`` is
    the default, which a policy can extend for every profile and a single
    profile can narrow for itself (``floorExceptions``);
  * an independent review marker for the EXACT head SHA, by a write-capable
    account, from a reviewer other than the executor, has the last word;
  * on the final evaluation (``--final``) every profile-required check has
    succeeded on that head and no check on it has failed.

A profile that narrows the default floor states what replaces the founder
click, and the gate checks it (all optional, all fail closed):

  * ``guardPaths``: two approving reviewers for code, for the tests and helpers
    that judge it (guardTest) and for a campaign record named like a decision;
  * ``frontendPaths``: a design attestation for the exact head, saying that the
    change to a page or SVG, or to the code that writes one, carries no design
    decision. Regenerated output needs it too, on the basis ``generated``;
  * an existing file in RECORDFOLDERS never changes outside the run's own campaign
    folder, which the grant names;
  * ``workflowPaths``: existing workflow files only, compared structurally. One
    that holds a write permission or a secret may only gain timeouts; in the rest
    permissions, triggers, conditions and actions cannot move;
  * ``modifyOnlyPaths``: records that may be edited, never added or removed;
  * ``conditionalChecks`` and ``requireAllChecksComplete``: checks that must be
    green when the diff could affect them, and no check left unfinished.

Provenance still never authorizes: the trailers are pointers, the authority is
the default-branch policy plus the grant record they point to. Every unknown or
missing input fails closed. The gate only decides; it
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
import functools
import hashlib
import json
import re
import sys
import unicodedata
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
# Revocation is a stop control, so it is read generously: any line that STARTS with
# the marker after nothing but symbols, a list number or simple tags, in any case. A
# mention in the middle of a sentence is not one.
REVOKEMARKER = re.compile(r"gaia-oneshot-revoke(?![a-z0-9-])", re.IGNORECASE)
SIMPLETAG = re.compile(r"</?[a-z][a-z0-9]*(?:\s[^<>]*)?>", re.IGNORECASE)
LISTNUMBER = re.compile(r"\d+[.)]")
RUNID = re.compile(r"oneshot-[0-9a-f]{12}(?![0-9a-z])", re.IGNORECASE)
REVIEWMARKER = re.compile(
    r"<!--\s*gaia-oneshot-review\s+v1\s+head=([0-9a-f]{40})\s+verdict=(approve|changes)\s+reviewer=([A-Za-z0-9._:/-]+)\s*-->")
# The design attestation (ADR-0001 section 3): an independent agent states that a
# change to a frontend file carries no design decision, and on what basis. A
# "design" verdict needs no basis; it always refuses.
DESIGNMARKER = re.compile(
    r"<!--\s*gaia-oneshot-design\s+v1\s+head=([0-9a-f]{40})\s+verdict=(none|design)"
    r"(?:\s+basis=([A-Za-z0-9,._-]+))?\s+reviewer=([A-Za-z0-9._:/-]+)\s*-->")
DESIGNBASES = ("equivalent", "factual", "accessibility", "generated")
# Text written as a marker (an HTML comment, or "v1 ... head=") that names this head,
# or no commit at all, but does not parse is a verdict nobody can read (markersFor).
LOOSEMARKER = r"(<!--\s*)?gaia-oneshot-{kind}\b((?:(?!-->|gaia-oneshot-).){{0,600}})"
MARKERFIELD = re.compile(r"^\s*v\d+\b.*?\bhead\s*=|^\s*head\s*=", re.DOTALL)
HEXTOKEN = re.compile(r"(?<![0-9a-z])[0-9a-f]{7,40}(?![0-9a-z])")
TRAILER = re.compile(r"^Gaia-OneShot-(Profile|Grant|Run|Executor):[ \t]*(\S+)[ \t]*$", re.MULTILINE)
GRANTFENCE = "```" + GRANTMARKER
# GitHub's own limit on a comment. A longer body did not come from GitHub, and it
# is refused instead of read. Every pattern applied to a comment, a page or a
# workflow must also take time linear in its input: anyone can post one.
MAXCOMMENTCHARS = 65536
WRITEPERMISSIONS = ("admin", "maintain", "write")
# Conclusions that block a one-shot merge when they are the newest run of a check.
FAILEDCONCLUSIONS = ("failure", "timed_out", "action_required", "startup_failure", "stale")
# This gate's own job never counts as a check of the PR.
SELFCHECKNAMES = ("Auto-merge if eligible",)
# Required checks count only when GitHub Actions created them (the app the
# ruleset's required checks name, integration 15368); any app's failure blocks.
ACTIONSAPPID = 15368

# The absolute floor (ADR-0001 section 1): whatever decides authority, trust or
# design. Evaluated on its own, before and apart from the policy: no profile, no
# floorExceptions entry and no policy edit can lift it. Matching ignores case and
# Unicode compatibility forms, and an odd path always matches.
ABSOLUTEFLOOR = (
    # Merge authority: the policy, this gate and its tests, the one-shot ledger
    # and CLI, ownership, composite actions, compiled agent workflows and their
    # sources, and workflow files GitHub runs under any other name.
    ".github/merge-authorization.json", "**/CODEOWNERS", ".github/actions/**", ".github/aw/**",
    ".github/workflows/*.lock.yml", ".github/workflows/**/*.md", ".github/workflows/**/*.yaml",
    "scripts/pr_merge_authorization.py", "src/gaia_cli/oneshot.py",
    "src/gaia_cli/commands/dev/oneshotCmd.py",
    "tests/test_pr_merge_authorization.py", "tests/test_oneshot_merge_gate.py",
    "tests/test_steward_oneshot_gate.py", "tests/test_auto_merge_workflow.py",
    "tests/test_oneshot_ledger.py", "tests/test_steward_oneshot_land.py",
    # What proves the bundled schema mirror (an exception below) equals its original.
    "tests/test_validate.py", "scripts/sync_bundled_schemas.py",
    # Steward authority: policy, decisions, producers, the code that pins their
    # ceilings or reads the founder's ratification records, and the executors that
    # merge or close under that authority.
    "founder/steward/POLICY.yaml", "founder/steward/decisions/**", "founder/steward/pr-producers.json",
    "src/gaia_cli/steward/policy.py", "src/gaia_cli/steward/campaigns.py",
    "src/gaia_cli/steward/calibrationroute.py",
    "src/gaia_cli/steward/issuehygiene/hygienepolicy.py", "src/gaia_cli/steward/issuehygiene/authority.py",
    "src/gaia_cli/steward/issuehygiene/executor.py", "src/gaia_cli/steward/issuehygiene/closure.py",
    "src/gaia_cli/steward/issuehygiene/questions.py", "src/gaia_cli/steward/issuehygiene/pilotledger.py",
    "src/gaia_cli/steward/issuehygiene/reconcile.py", "src/gaia_cli/steward/decisionrecords.py",
    "src/gaia_cli/steward/prmaintenance/policy.py", "src/gaia_cli/steward/prmaintenance/producers.py",
    "src/gaia_cli/steward/prmaintenance/gate.py", "src/gaia_cli/steward/prmaintenance/executor.py",
    "src/gaia_cli/steward/prmaintenance/coordination.py", "src/gaia_cli/steward/prmaintenance/cli.py",
    "src/gaia_cli/steward/prmaintenance/evaluate.py",
    # Governance and founder rulings. Agent instruction files at any depth.
    "founder/*.md", "docs/adr/**", "**/CLAUDE.md", "**/AGENTS.md", "**/GEMINI.md",
    "**/CLAUDE.local.md", "**/AGENTS.override.md",
    "META.md", "GOVERNANCE.md", "CONTEXT.md", "SECURITY.md", "CONTRIBUTING.md",
    "LICENSE", "PATENTS.md", "PRIVACY.md", "PRODUCT.md",
    # Schema and rubric: canonical and mirrored schemas, bundled trust roots and
    # principles, the Trust Magnitude engine and everything that turns evidence
    # into a grade, a level, an Origin or an operator's permission. What these
    # modules import is on this floor, or named with a reason in the gate's tests.
    "registry/schema/**", "docs/schema/**", "src/gaia_cli/data/**",
    "src/gaia_cli/trustMagnitude.py", "src/gaia_cli/grading.py", "src/gaia_cli/fusionScore.py",
    "src/gaia_cli/leveling.py", "src/gaia_cli/promotion.py", "src/gaia_cli/evidence.py",
    "src/gaia_cli/evidenceLifecycle.py", "src/gaia_cli/taxonomy.py", "src/gaia_cli/origin.py",
    "src/gaia_cli/frozen.py", "src/gaia_cli/authz.py", "src/gaia_cli/curation/authorization.py",
    "src/gaia_cli/benchmarkCatalog.py", "src/gaia_cli/structuralGraph.py", "src/gaia_cli/suiteMembership.py",
    "src/gaia_cli/registryMaps.py", "src/gaia_cli/redaction.py", "scripts/generateNamedIndex.py",
    # Supply chain, release and deployment. Publishing workflows are in
    # TIMEOUTONLYWORKFLOWS below. Compiled files Python would import are refused
    # anywhere: nobody can review them.
    "src/gaia_cli/versioning.py", "**/*.so", "**/*.pyd", "**/*.pyc", "**/*.pyo", "**/*.pth",
    "**/sitecustomize.py", "**/usercustomize.py",
    "**/pyproject.toml", "**/uv.lock", "**/package.json", "**/package-lock.json", "**/npm-shrinkwrap.json",
    "**/yarn.lock", "**/pnpm-lock.yaml", "**/.npmrc", "**/*requirements*.txt", "**/setup.py",
    "**/wrangler.toml", "worker/**", "workers/**", ".githooks/**", "**/.mcp.json",
    "**/.gitattributes", "**/.gitmodules", "**/pytest.ini", "**/tox.ini", "**/setup.cfg",
    "**/ruff.toml", "**/.ruff.toml",
    # Design: styles, tokens, fonts, images, badge and share-card assets, the
    # navigation mounts.
    "**/*.css", "docs/og/**", "docs/assets/**", "docs/badges/**", "DESIGN.md",
    "docs/js/mounts.js", "docs/js/site-nav.js", "**/*.svg",
    "**/*.woff", "**/*.woff2", "**/*.ttf", "**/*.otf", "**/*.png", "**/*.jpg", "**/*.jpeg",
    "**/*.gif", "**/*.webp", "**/*.avif", "**/*.ico",
)
# Python prefers `X/` (a package) and `X.<abi>.so` over `X.py`, so a floored module
# is only floored together with every name that would be imported in its place. A
# gaia_cli package beside a script or a test is found before the real one.
SHADOWFORMS = tuple(form for pattern in ABSOLUTEFLOOR if pattern.endswith(".py") and "*" not in pattern
                    for form in (pattern[:-3] + "/**", pattern[:-3] + ".*")) + (
    "scripts/gaia_cli/**", "scripts/gaia_cli.*", "tests/**/gaia_cli/**", "tests/**/gaia_cli.*")
# Agent configuration lives in these folders; only the two skills roots are work.
AGENTFOLDERS = (".claude", ".agents", ".codex")
AGENTSKILLROOTS = (".claude/skills/", ".agents/skills/")

# The only holes in the patterns above, matched case-sensitively: the founder's
# session memory is a running log, the graph SVG is regenerated and diffed, the
# badge builder is hand-written frontend source (design attestation), the two
# nested developer references describe the CLI rather than govern agents, and the
# bundled schema mirror (a Class A repair) is a copy of registry/schema, which
# stays on this floor; tests/test_validate.py, also on it, fails when a copy differs.
ABSOLUTEFLOOREXCEPTIONS = (
    "founder/MEMORY.md", "docs/graph/gaia.svg", "docs/badges/index.html",
    "src/gaia_cli/CLAUDE.md", "src/gaia_cli/GEMINI.md", "src/gaia_cli/data/registry/schema/**/*.json",
)
# Tests that judge Steward, authorization and trust. With every test helper
# (guardTest) they are guard code on the one-shot route, and the unattended route,
# which needs no review, refuses them.
GUARDTESTS = (
    "tests/steward/**", "tests/test_authz.py", "tests/test_trust*.py", "tests/test_curation_authorization.py",
    "tests/test_grading.py", "tests/test_origin_rule.py", "tests/test_frozen_skills.py", "tests/test_meta_guard.py",
)

# Campaign records. A file that is already in one of these folders is history: no
# list says which ones hold a founder ruling, so none may change except inside the
# run's own campaign folder. A new file whose name reads like a decision is guard code.
RECORDFOLDERS = ("founder/reports/", "founder/handovers/")
CAMPAIGNSLUG = re.compile(r"[a-z0-9](?:[a-z0-9-]{1,58}[a-z0-9])")
DECISIONNAME = re.compile(
    r"ruling|ratif|decision|choice|approv|authori[sz]|authority|directive|(?<![a-z])lock(?:s|ed)?(?![a-z])")

# Workflows that merge, gate, publish, deploy, attest, approve or drive Steward.
# Under any profile they may only gain timeout-minutes lines (workflowProblem). The
# same applies to every workflow that holds a write permission or a secret of its
# own, runs on a privileged trigger, or defines a check the policy or the ruleset
# requires; this list only adds to that rule.
TIMEOUTONLYWORKFLOWS = (
    "auto-merge-small-prs.yml", "auto-triage.yml", "pr-first-time-contributor.yml",
    "branch-scope.yml", "validate.yml", "meta-guard.yml",
    "publish-pypi.yml", "release.yml", "sync-artifacts.yml", "backfill-releases.yml",
    "cf-pr-preview.yml", "challenge-receipt-issuer.yml",
    "intake-approval.yml", "upstream-approve.yml", "steward.yml", "steward-full.yml",
)
PRIVILEGEDTRIGGERS = ("pull_request_target", "workflow_run")

# The default one-shot floor. Policy, permissions, schema, code,
# skills/governance, founder records and visitor-facing design surfaces
# (CLAUDE.md frontend gate). A policy may ADD to it for every profile
# (oneShot.floorPaths); only a profile's own floorExceptions narrow it, for that
# profile alone, and never past ABSOLUTEFLOOR or a policy-added path.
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
# Hand-written or rendered files a browser loads from docs/.
PAGESUFFIXES = (".html", ".htm", ".xhtml")
FRONTENDSUFFIXES = PAGESUFFIXES + (".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".frag")
# Every key a profile may carry. An unknown key is refused: a misspelled control
# would otherwise switch itself off silently.
PROFILEKEYS = frozenset({
    "$comment", "version", "skill", "allowedBaseBranches", "maxChangedFiles", "paths", "requiredChecks",
    "headBranches", "regionOnlyPaths", "numericOnlyPaths", "requireIndependentReview",
    "floorExceptions", "guardPaths", "frontendPaths", "workflowPaths", "modifyOnlyPaths",
    "conditionalChecks", "requireAllChecksComplete",
})
# The controls that came with ADR-0001. A profile that uses none of them is
# evaluated, and its receipt written, exactly as before.
CONTROLKEYS = ("floorExceptions", "guardPaths", "frontendPaths", "workflowPaths", "modifyOnlyPaths",
               "conditionalChecks", "requireAllChecksComplete")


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


@functools.lru_cache(maxsize=None)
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


def pathMatches(path: str, patterns: Any) -> bool:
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


def pathForms(path: str) -> set[str]:
    """The spellings a path is compared under: lower case, and Unicode
    compatibility-folded, so a look-alike cannot stand in for a pinned path."""
    return {path.lower(), unicodedata.normalize("NFKC", path).casefold()}


def strictMatches(path: str, patterns: Any) -> bool:
    """Case- and form-insensitive match for patterns that only ever ADD a demand."""
    return any(globRegex(p.lower()).match(form) for form in pathForms(path) for p in patterns)


def oddPath(path: str) -> bool:
    """A path no ordinary commit produces: absolute or dotted segments,
    backslashes, control, invisible or line-breaking characters."""
    return (path.startswith(("/", "./")) or "\\" in path or path != path.strip()
            or any(segment in ("", ".", "..") for segment in path.split("/"))
            or any(unicodedata.category(ch) in ("Cc", "Cf", "Co", "Cn", "Cs", "Zl", "Zp") for ch in path))


def agentConfiguration(path: str) -> bool:
    """True for anything in an agent folder other than a file of the two skills roots."""
    root = next((r for r in AGENTSKILLROOTS if path.startswith(r)), "")
    return any(segment in AGENTFOLDERS for segment in path[len(root):].casefold().split("/"))


def guardTest(path: str) -> bool:
    """True for a test in GUARDTESTS, and for any Python file under tests/ that is
    not a test module: a helper or conftest can change what every test proves."""
    return strictMatches(path, GUARDTESTS) or (not path.rsplit("/", 1)[-1].startswith("test_") and any(
        form.startswith("tests/") and form.endswith(".py") for form in pathForms(path)))


def decisionRecord(path: str) -> bool:
    """True for a campaign record whose name says it holds a decision."""
    return any(form.startswith(RECORDFOLDERS) and DECISIONNAME.search(form.rsplit("/", 1)[-1]) for form in pathForms(path))


def absoluteFloorMatches(path: str) -> bool:
    """True when ``path`` may never land on the one-shot route, whatever the policy says."""
    if oddPath(path) or agentConfiguration(path) or strictMatches(path, SHADOWFORMS):
        return True
    return not pathMatches(path, ABSOLUTEFLOOREXCEPTIONS) and strictMatches(path, ABSOLUTEFLOOR)


def profileFloorMatches(path: str, oneShot: Mapping[str, Any], profile: Mapping[str, Any]) -> bool:
    """The whole floor as one profile meets it: absolute, policy-added, and the
    default floor minus the profile's own exceptions (matched case-sensitively,
    so an odd spelling of an excepted path stays floored)."""
    if absoluteFloorMatches(path):
        return True
    if not profile["floorExceptions"]:
        return floorMatches(path, oneShot["floorPaths"])
    if strictMatches(path, oneShot["addedFloorPaths"]):
        return True
    return floorMatches(path, list(ONESHOTFLOOR)) and not pathMatches(path, profile["floorExceptions"])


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
        unknown = sorted(str(k) for k in prof if k not in PROFILEKEYS)
        if unknown:
            problems.append(f"{where} has unknown keys: {', '.join(unknown)}")
        controls: dict[str, list[str]] = {}
        for key in ("floorExceptions", "guardPaths", "frontendPaths", "workflowPaths", "modifyOnlyPaths"):
            value = prof.get(key, [])
            if not isPatternList(value) or (key in prof and not value):
                problems.append(f"{where}.{key} must be a non-empty list of glob patterns")
                value = []
            controls[key] = list(value)
        conditional = loadConditionalChecks(prof.get("conditionalChecks", []))
        if conditional is None:
            problems.append(f"{where}.conditionalChecks must be a list of {{paths, checks}} objects")
            conditional = []
        allComplete = prof.get("requireAllChecksComplete", False)
        if not isinstance(allComplete, bool):
            problems.append(f"{where}.requireAllChecksComplete must be true or false")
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
            **controls,
            "conditionalChecks": conditional,
            "requireAllChecksComplete": allComplete is True,
            "hasControls": any(key in prof for key in CONTROLKEYS),
        }
    if problems:
        return None, problems
    return {
        "enabled": enabled,
        "grantLabel": labels["grantLabel"],
        "revokeLabel": labels["revokeLabel"],
        "grantMaxAgeDays": maxAge,
        "floorPaths": sorted(set(floor) | set(ONESHOTFLOOR)),
        "addedFloorPaths": sorted(set(floor)),
        "profiles": profiles,
    }, []


def loadConditionalChecks(raw: Any) -> list[dict[str, list[str]]] | None:
    """Validated ``conditionalChecks``, or None when any entry has another shape."""
    if not isinstance(raw, list):
        return None
    out = []
    for entry in raw:
        if not isinstance(entry, Mapping) or set(entry) - {"$comment", "paths", "checks"}:
            return None
        paths, checks = entry.get("paths"), entry.get("checks")
        if not (isPatternList(paths) and paths and isPatternList(checks) and checks):
            return None
        out.append({"paths": list(paths), "checks": list(checks)})
    return out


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
    # The unattended route needs no review at all, so neither the gate's own test
    # files nor the tests that judge Steward, authorization and trust land there
    # (ADR-0001 sections 1 and 3).
    judging = [f for f in touched if guardTest(f)]
    if judging:
        reasons.append(f"pull request touches tests that need independent review ({len(judging)} paths, e.g. {judging[0]})")
    absolute = [f for f in touched if absoluteFloorMatches(f)]
    if absolute:
        reasons.append(f"pull request touches the absolute floor ({len(absolute)} paths, e.g. {absolute[0]})")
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
    trailers = parseTrailers(pr.get("body"))
    if not trailers:
        if common or standard:
            return refuse(common + standard, headSha)
        return Decision(True, [], headSha, route="unattended")
    # A PR that declares the one-shot route is judged ONLY on that route, even when
    # the unattended one would take it: an objection or a revocation must count.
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
    for key, value in TRAILER.findall(plainLines(body)):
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


def plainLines(text: str) -> str:
    """GitHub's web form stores CRLF, and ``$`` does not match before a CR."""
    return text.replace("\r\n", "\n").replace("\r", "\n")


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
    floored = [f for f in touched if profileFloorMatches(f, oneShot, profile)]
    if floored:
        reasons.append(f"pull request touches the one-shot floor ({len(floored)} paths, e.g. {floored[0]}); a mixed diff takes the founder gate")
    absolute = [f for f in touched if absoluteFloorMatches(f)]
    if absolute:
        reasons.append(f"pull request touches the absolute floor, which no profile can lift ({len(absolute)} paths, e.g. {absolute[0]})")
    outside = [f for f in touched if not pathMatches(f, profile["paths"])]
    if outside:
        reasons.append(f"pull request touches paths outside profile {name} ({len(outside)} paths, e.g. {outside[0]})")

    # Hand-maintained pages that the build only restamps (stat strips, dates):
    # their diff may change digits and dates and nothing else.
    needsDesign: list[str] = []  # what a visitor sees, or what writes it: someone must attest
    for path in touched:
        lowered = path.lower()
        numeric = pathMatches(path, profile["numericOnlyPaths"])
        regional = pathMatches(path, profile["regionOnlyPaths"])
        frontend = pathMatches(path, profile["frontendPaths"])
        wholeFile = pathMatches(path, list(WHOLEFILEGENERATED))
        # Generated output included: nothing here can tell a regenerated page from an
        # edited one, and a docs-only diff does not run the check that could.
        rendered = lowered.startswith("docs/") and lowered.endswith(PAGESUFFIXES + (".svg",))
        if profile["frontendPaths"] and (rendered or strictMatches(path, profile["frontendPaths"])):
            needsDesign.append(path)
        if not (numeric or regional or frontend or wholeFile):
            page = lowered.endswith((".html", ".htm", ".svg")) and not pathMatches(path, profile["floorExceptions"])
            if page or (lowered.startswith("docs/") and lowered.endswith(FRONTENDSUFFIXES)):
                reasons.append(f"{path} is a page that is neither whole-file generated nor region-guarded (founder gate)")
        if wholeFile:
            continue
        if numeric:
            problem = numericOnlyProblem(snapshot, path)
            if problem:
                reasons.append(problem)
        if regional:
            problem = regionOnlyProblem(snapshot, path)
            if problem:
                reasons.append(problem)

    # --- records that may be edited, never added, removed or renamed ----------
    statuses = snapshot.get("fileStatuses")
    statuses = statuses if isinstance(statuses, Mapping) else {}
    notModified = [f for f in touched if strictMatches(f, profile["modifyOnlyPaths"]) and statuses.get(f) != "modified"]
    if notModified:
        reasons.append(f"profile {name} may only modify existing files here, not add, remove or rename them "
                       f"({len(notModified)} paths, e.g. {notModified[0]})")

    # --- workflow files -------------------------------------------------------
    for path in touched:
        if not path.lower().startswith(".github/workflows/") or absoluteFloorMatches(path):
            continue
        if pathMatches(path, profile["workflowPaths"]):
            problem = workflowProblem(snapshot, path, statuses.get(path), requiredCheckNames(oneShot, snapshot))
            if problem:
                reasons.append(problem)
        elif not floored:
            reasons.append(f"{path} is a workflow file outside the profile's workflowPaths (founder gate)")

    # --- grant ---------------------------------------------------------------
    grantData = snapshot.get("grantIssue")
    grant: dict[str, Any] | None = None
    nowTime = parseIso(now) if now else None
    if nowTime is None:
        reasons.append("evaluation time is missing; grant expiry cannot be checked")
    if not isinstance(grantData, Mapping) or str(grantData.get("number")) != grantRef:
        grantReasons = [f"grant issue #{grantRef} could not be read"]
        reasons.extend(grantReasons)
    else:
        grant, grantReasons = verifyGrant(snapshot, grantData, oneShot, name, profile, runId, pr, nowTime)
        reasons.extend(grantReasons)

    # --- campaign records: history does not change -----------------------------
    # The run's own folder is named by its grant, so only a grant that verified opens it.
    campaign = grant.get("campaign") if grant and not grantReasons else None
    ownFolder = f"founder/reports/{campaign}/" if isinstance(campaign, str) and CAMPAIGNSLUG.fullmatch(campaign) else None
    history = [f for f in touched if any(form.startswith(RECORDFOLDERS) for form in pathForms(f))
               and statuses.get(f) != "added" and not (ownFolder and f.startswith(ownFolder))]
    if history:
        reasons.append(f"an existing campaign record may not be changed, renamed or removed outside the run's own "
                       f"folder {ownFolder or '(the grant names no campaign)'} (founder gate; {len(history)} paths, e.g. {history[0]})")

    # --- independent review of the exact head --------------------------------
    guarded = [f for f in touched if strictMatches(f, profile["guardPaths"])
               or (profile["guardPaths"] and (guardTest(f) or decisionRecord(f)))]
    if profile["guardPaths"]:
        reviewReasons, reviewers = verifyReviewers(snapshot, headSha, executor, pr.get("author"), 2 if guarded else 1)
        if reviewReasons and guarded:
            reviewReasons.append(f"guard paths need two independent reviewers ({len(guarded)} paths, e.g. {guarded[0]})")
        reviewer = reviewers[-1] if reviewers else None
    else:
        reviewReasons, reviewer = verifyReview(snapshot, headSha, executor, pr.get("author"))
        reviewers = [reviewer] if reviewer else []
    reasons.extend(reviewReasons)

    # --- design attestation -----------------------------------------------------
    design = None
    if profile["frontendPaths"]:
        movedPages = [f for f in needsDesign if f.lower().endswith(PAGESUFFIXES) and statuses.get(f) != "modified"]
        designReasons, design = verifyDesign(snapshot, headSha, executor, pr.get("author"), needsDesign, movedPages)
        reasons.extend(designReasons)

    # --- checks ---------------------------------------------------------------
    applied = [n for entry in profile["conditionalChecks"] if any(strictMatches(f, entry["paths"]) for f in touched)
               for n in entry["checks"]]
    applied = list(dict.fromkeys(applied))
    checkReasons = verifyChecks(snapshot, list(dict.fromkeys(profile["requiredChecks"] + applied)), headSha, final,
                                profile["requireAllChecksComplete"])
    reasons.extend(checkReasons)

    if reasons:
        return reasons, None
    receipt = {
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
    if profile["hasControls"]:
        receipt.update({
            "reviewers": reviewers,
            "design": design,
            "frontendPaths": needsDesign,
            "guardPaths": guarded,
            "conditionalChecks": applied,
        })
    return [], receipt


# Whole month words only (S1: a prefix match let "Marketplace" -> "Margarine"
# pass), and only free-standing numbers: a digit run touching a letter, dot,
# slash, hyphen or underscore (an asset version such as lib1.js, a URL path)
# is left as is, so changing it changes the normalized line.
MONTHS = re.compile(
    r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|"
    r"Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\b")
FREENUMBER = re.compile(r"(?<![A-Za-z0-9_./\-])\d[\d,]*(?![A-Za-z0-9_/\-]|\.[A-Za-z0-9])")


def splitTags(line: str) -> list[str]:
    """Text and tags in turn (text, tag, text, ...); a tag runs from "<" to the next ">"."""
    parts, at = [], 0
    while (start := line.find("<", at)) != -1 and (end := line.find(">", start)) != -1:
        parts += [line[at:start], line[start:end + 1]]
        at = end + 1
    return [*parts, line[at:]]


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
    parts = splitTags(line)
    return "".join(part if (index % 2 or index in (0, len(parts) - 1))
                   else FREENUMBER.sub("#", MONTHS.sub("@", part))
                   for index, part in enumerate(parts))


# The one attribute the build restamps on every regeneration of the stat pages.
SNAPSHOTATTR = re.compile(r'data-snapshot="\d{4}-\d{2}-\d{2}"')


# Generated regions, optionally named (prerender.mjs writes
# "<!-- gaia:atlas-start:top -->" ... "<!-- gaia:atlas-end:top -->").
REGIONMARK = re.compile(r"<!-- gaia:([a-z0-9-]+)(:[a-z0-9-]+)? -->")
# Count restamps in page descriptions (SEO text inside a tag attribute).
DESCRIPTIONATTR = re.compile(r'(<meta (?:name|property)="(?:description|og:description|twitter:description)" content=")([^"<>]*)(")')


def outsideRegions(text: str) -> str:
    """``text`` with the content of every generated region taken out: from a start
    mark to the next end mark of the same name, the marks themselves kept."""
    marks = [(m.start(), m.end(), m.group(1), m.group(2) or "") for m in REGIONMARK.finditer(text)]
    ends: dict[tuple[str, str], list[int]] = {}
    for index in range(len(marks) - 1, -1, -1):  # popped from the back, so nearest first
        ends.setdefault(marks[index][2:], []).append(index)
    out, at, skipTo = [], 0, 0
    for index, (_, markEnd, name, suffix) in enumerate(marks):
        if index < skipTo or not name.endswith("-start") or name == "-start":
            continue
        waiting = ends.get((name[:-len("-start")] + "-end", suffix), [])
        while waiting and waiting[-1] <= index:
            waiting.pop()
        if waiting:
            skipTo = waiting[-1] + 1
            out.append(text[at:markEnd])
            at = marks[waiting[-1]][0]
    return "".join(out) + text[at:]


def regionOnlyProblem(snapshot: Mapping[str, Any], path: str) -> str | None:
    """None when ``path`` changed only inside build-generated
    ``<!-- gaia:<name>-start -->`` ... ``-end -->`` regions. Outside them an HTML
    page may only restamp numbers and dates in text between tags, line for line
    (the same rule as numericOnlyPaths); any other file must be identical."""
    contents = snapshot.get("fileContents")
    pair = contents.get(path) if isinstance(contents, Mapping) else None
    if not isinstance(pair, Mapping) or not isinstance(pair.get("base"), str) or not isinstance(pair.get("head"), str):
        return f"{path} may change only inside generated regions, but its base/head contents are unavailable"

    base, head = outsideRegions(pair["base"]), outsideRegions(pair["head"])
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


# --- workflow files (ADR-0001 section 3) ---------------------------------------
# The gate runs with the standard library only, so it reads workflow files with a
# deliberately small YAML reader: block mappings and sequences with plain keys,
# one-line scalars, flat flow lists, and block scalars. Anything else (tabs outside
# a block scalar, anchors, aliases, tags, flow mappings, quoted or spaced keys,
# escapes, multi-line scalars, duplicate keys, several documents) raises, and a
# file the reader cannot read is a file the route cannot land.
TIMEOUTLINE = re.compile(r"\s+timeout-minutes:\s*(\d{1,3})\s*")
YAMLKEY = re.compile(r"([A-Za-z_][A-Za-z0-9_.-]*):(?: +(.*))?")
BLOCKSCALAR = re.compile(r"[|>][+-]?(?: +#.*)?")
SINGLEQUOTED = re.compile(r"'((?:[^']|'')*)'(?: +#.*)?")
DOUBLEQUOTED = re.compile(r'"([^"\\]*)"(?: +#.*)?')
FLOWLIST = re.compile(r"\[([^\[\]{}]*)\](?: +#.*)?")
FLOWITEM = re.compile(r"""'[^'"]*'|"[^'"\\]*"|(?!- )[A-Za-z0-9_./$-][^'"#&!|>%@`:]*""")
HOSTEDRUNNER = re.compile(r"(?:ubuntu|windows|macos)-[A-Za-z0-9.-]+")
# Keys whose whole value is privilege, wherever they appear.
PRIVILEGEKEYS = ("permissions", "environment", "secrets", "id-token", "persist-credentials", "container", "services")
# Text that names a credential, in any scalar, script line or key.
PRIVILEGETEXT = re.compile(
    r"\bsecrets\b|github_token|gh_token|github\s*\.\s*(?:token|\*)|github\s*\[|tojson\s*\(|"
    r"id-token|persist-credentials|actions_id_token|actions_runtime", re.IGNORECASE)


REPOSITORYTOKEN = re.compile(r"\bsecrets\s*\.\s*GITHUB_TOKEN\b", re.IGNORECASE)
ANYSECRET = re.compile(r"\bsecrets\b", re.IGNORECASE)


class WorkflowUnreadable(ValueError):
    """The workflow uses YAML this gate does not read with confidence."""


class WorkflowReader:
    """One workflow file as nested dicts, lists and strings, or an error."""

    def __init__(self, text: str) -> None:
        if any(unicodedata.category(ch) in ("Cc", "Cf", "Zl", "Zp") and ch not in "\n\t" for ch in text):
            raise WorkflowUnreadable("control or invisible characters")
        self.lines = text.split("\n")
        self.at = 0

    def read(self) -> dict[str, Any]:
        first = self.peek()
        if first is None or first[0] != 0 or self.isItem(first[1]):
            raise WorkflowUnreadable("no top-level mapping")
        document = self.mapping(0)
        if self.peek() is not None:
            raise self.problem("unexpected indentation")
        return document

    def problem(self, why: str) -> WorkflowUnreadable:
        return WorkflowUnreadable(f"line {self.at + 1}: {why}")

    @staticmethod
    def isItem(content: str) -> bool:
        return content == "-" or content.startswith("- ")

    def peek(self) -> tuple[int, str] | None:
        """Indent and text of the next line that is neither blank nor a comment."""
        while self.at < len(self.lines):
            content = self.lines[self.at].lstrip(" ")
            if content and not content.startswith("#"):
                if "\t" in content:
                    raise self.problem("a tab outside a block scalar")
                return len(self.lines[self.at]) - len(content), content.rstrip(" ")
            self.at += 1
        return None

    def mapping(self, indent: int) -> dict[str, Any]:
        if indent > 100:  # every nested level is indented further: this bounds the recursion too
            raise self.problem("nesting too deep")
        out: dict[str, Any] = {}
        seen: set[str] = set()
        while (line := self.peek()) is not None and line[0] >= indent:
            match = YAMLKEY.fullmatch(line[1])
            if line[0] > indent or match is None:
                raise self.problem("not a plain 'key: value' line at the expected indentation")
            key = match.group(1)
            if key.casefold() in seen:
                raise self.problem(f"duplicate key {key}")
            seen.add(key.casefold())
            self.at += 1
            out[key] = self.value(match.group(2) or "", indent, True)
        return out

    def sequence(self, indent: int) -> list[Any]:
        out: list[Any] = []
        while (line := self.peek()) is not None and line[0] >= indent and self.isItem(line[1]):
            if line[0] > indent:
                raise self.problem("unexpected indentation")
            rest = line[1][1:].lstrip(" ")
            inner = indent + len(line[1]) - len(rest)
            if self.isItem(rest):
                raise self.problem("a sequence inside a sequence")
            if YAMLKEY.fullmatch(rest):
                self.lines[self.at] = " " * inner + rest
                out.append(self.mapping(inner))
            else:
                self.at += 1
                out.append(self.value(rest, indent, False))
        return out

    def value(self, rest: str, indent: int, inMapping: bool) -> Any:
        if not rest or rest.startswith("#"):
            line = self.peek()
            if line is not None and line[0] > indent:
                return self.sequence(line[0]) if self.isItem(line[1]) else self.mapping(line[0])
            if inMapping and line is not None and line[0] == indent and self.isItem(line[1]):
                return self.sequence(indent)
            return ""
        if BLOCKSCALAR.fullmatch(rest):
            return self.blockScalar(indent)
        parsed = self.scalar(rest)
        line = self.peek()
        if line is not None and line[0] > indent:
            raise self.problem("a value continued on the next line")
        return parsed

    def scalar(self, rest: str) -> Any:
        if match := SINGLEQUOTED.fullmatch(rest):
            return match.group(1).replace("''", "'")
        if match := DOUBLEQUOTED.fullmatch(rest):
            return match.group(1)
        if re.fullmatch(r"\{ *\}(?: +#.*)?", rest):
            return {}
        if match := FLOWLIST.fullmatch(rest):
            items = [item.strip(" ") for item in match.group(1).split(",")] if match.group(1).strip(" ") else []
            if not all(FLOWITEM.fullmatch(item) for item in items):
                raise self.problem("a flow list this gate does not read")
            return [item.strip("'\"") for item in items]
        plain = rest.split(" #", 1)[0].rstrip(" ")
        if plain[:1] in "[]{}&*!|>%@`\"'#," or plain[:2] in ("- ", "? ", ": ") or re.search(r": |:$", plain):
            raise self.problem("a value this gate does not read")
        return plain

    def blockScalar(self, indent: int) -> str:
        """Raw text of a `|` or `>` scalar; its first line sets the indentation."""
        body: list[str] = []
        depth: int | None = None
        while self.at < len(self.lines):
            line = self.lines[self.at]
            content = line.lstrip(" ")
            width = len(line) - len(content)
            if content:
                if width <= indent:
                    break
                if depth is None:
                    depth = width
                    if content.startswith("\t") or any(len(blank) > depth for blank in body):
                        raise self.problem("a block scalar with ambiguous indentation")
                if width < depth:
                    raise self.problem("a block scalar with uneven indentation")
            body.append(line)
            self.at += 1
        return "\n".join(line[depth or 0:] for line in body).rstrip("\n")


def leavesOf(node: Any, trail: tuple[str, ...] = ()) -> list[tuple[tuple[str, ...], str, str]]:
    """``(keys above, key, scalar)`` in document order; list positions are left out
    so that inserting a step does not look like changing every later one."""
    if isinstance(node, dict):
        out = []
        for key, value in node.items():
            out += leavesOf(value, trail + (key,)) if value not in ({}, []) else [(trail, key, json.dumps(value))]
        return out
    if isinstance(node, list):
        return [leaf for item in node for leaf in leavesOf(item, trail)]
    return [(trail[:-1], trail[-1] if trail else "", str(node))]


def collapse(text: str) -> str:
    return " ".join(text.split())


def checkNamesOf(document: Mapping[str, Any]) -> list[str]:
    """The check name each job reports under (its name, or its id)."""
    jobs = document.get("jobs")
    return [collapse(str(job.get("name") or key)) if isinstance(job, dict) else key
            for key, job in jobs.items()] if isinstance(jobs, dict) else []


def triggersOf(document: Mapping[str, Any]) -> list[str]:
    on = document.get("on")
    return [on] if isinstance(on, str) else [str(name) for name in on or []]


def privilegeFacts(document: Mapping[str, Any]) -> list[Any]:
    """Everything about a workflow that must not move: the whole ``on:`` block,
    and, in order, each permission, environment, secret, token, container,
    condition, action and non-hosted runner line with the keys that lead to it."""
    facts: list[Any] = [("on", json.dumps(document.get("on")))]
    for trail, key, value in leavesOf(document):
        keys = [k.casefold() for k in trail + (key,)]
        if any(k in PRIVILEGEKEYS for k in keys) or keys[-1] in ("if", "uses"):
            facts.append((trail, key, collapse(value)))
            continue
        if "runs-on" in keys and not HOSTEDRUNNER.fullmatch(value):
            facts.append((trail, key, value))
        if key.casefold() == "name" and "${{" in value:
            facts.append((trail, key, collapse(value)))  # could compute to a required check's name
        facts += [(trail, key, collapse(line)) for line in f"{key}: {value}".split("\n") if PRIVILEGETEXT.search(line)]
    return facts


def holdsPrivilege(document: Mapping[str, Any]) -> bool:
    """True when a run of this workflow holds a write token or a secret of its own.

    Any ``write`` (or ``write-all``) below any ``permissions``, any ``id-token``,
    any mention of ``secrets`` other than ``secrets.GITHUB_TOKEN``, and a job that
    declares no permissions at any level, which takes the repository's default."""
    for trail, key, value in leavesOf(document):
        keys = [k.casefold() for k in trail + (key,)]
        if "secrets" in keys or "id-token" in keys or ("permissions" in keys and "write" in value.casefold()):
            return True
        if ANYSECRET.search(REPOSITORYTOKEN.sub("", value)):
            return True
    jobs = document.get("jobs")
    return "permissions" not in document and not (
        isinstance(jobs, dict) and all(isinstance(job, dict) and "permissions" in job for job in jobs.values()))


def withoutNewTimeouts(head: dict[str, Any], base: Mapping[str, Any]) -> dict[str, Any]:
    """``head`` minus each ``timeout-minutes`` that ``base`` lacks on the same job or step."""
    def strip(new: Any, old: Any) -> Any:
        if isinstance(new, dict) and isinstance(old, dict) and "timeout-minutes" not in old:
            return {k: v for k, v in new.items() if k != "timeout-minutes"}
        return new

    oldJobs, newJobs = base.get("jobs"), head.get("jobs")
    if not isinstance(oldJobs, dict) or not isinstance(newJobs, dict):
        return head
    jobs = {}
    for key, job in newJobs.items():
        old = oldJobs.get(key)
        job = strip(job, old)
        if isinstance(job, dict) and isinstance(old, dict):
            newSteps, oldSteps = job.get("steps"), old.get("steps")
            if isinstance(newSteps, list) and isinstance(oldSteps, list) and len(newSteps) == len(oldSteps):
                job = {**job, "steps": [strip(n, o) for n, o in zip(newSteps, oldSteps)]}
        jobs[key] = job
    return {**head, "jobs": jobs}


def onlyTimeoutsInserted(base: str, head: str) -> bool:
    """Every base line is still there, in order, and each other line is a
    ``timeout-minutes`` of 1 to 360 minutes."""
    baseLines, position = base.split("\n"), 0
    for line in head.split("\n"):
        if position < len(baseLines) and line == baseLines[position]:
            position += 1
            continue
        match = TIMEOUTLINE.fullmatch(line)
        if match is None or not 1 <= int(match.group(1)) <= 360:
            return False
    return position == len(baseLines)


def requiredCheckNames(oneShot: Mapping[str, Any], snapshot: Mapping[str, Any]) -> set[str]:
    """Every check name that this policy or the base branch's ruleset relies on."""
    names: set[str] = set()
    for profile in oneShot["profiles"].values():
        names.update(profile["requiredChecks"])
        names.update(n for entry in profile["conditionalChecks"] for n in entry["checks"])
    names.update(SELFCHECKNAMES)  # ignored by verifyChecks, so nothing else may take the name
    for rule in snapshot.get("baseRules") or []:
        parameters = rule.get("parameters") if isinstance(rule, Mapping) else None
        listed = parameters.get("required_status_checks") if isinstance(parameters, Mapping) else None
        names.update(c["context"] for c in (listed if isinstance(listed, list) else [])
                     if isinstance(c, Mapping) and isinstance(c.get("context"), str))
    return {collapse(n).casefold() for n in names}


def definesRequiredCheck(document: Mapping[str, Any], required: set[str]) -> bool:
    """True when a job reports, or as a matrix job could report ("name (a, b)"), a required check."""
    names = [name.casefold() for name in checkNamesOf(document)]
    return any(check == name or check.startswith(name + " (") for name in names for check in required)


def workflowProblem(snapshot: Mapping[str, Any], path: str, status: Any, required: set[str]) -> str | None:
    """None when an existing workflow file changed without moving any privilege.

    Workflows on the pinned list, on a privileged trigger, holding a privilege, or
    defining a check the gate relies on may only gain ``timeout-minutes``. The
    read-only rest keeps its ``privilegeFacts``."""
    if status != "modified":
        return f"{path}: a workflow file may only be modified, not added, removed or renamed (founder gate)"
    contents = snapshot.get("fileContents")
    pair = contents.get(path) if isinstance(contents, Mapping) else None
    if not isinstance(pair, Mapping) or not isinstance(pair.get("base"), str) or not isinstance(pair.get("head"), str):
        return f"{path}: the workflow's base/head contents are unavailable"
    base, head = pair["base"], pair["head"]
    if base == head:
        return f"{path}: listed as changed with identical contents (a file mode or type change; founder gate)"
    try:
        old, new = WorkflowReader(base).read(), WorkflowReader(head).read()
    except WorkflowUnreadable as exc:
        return f"{path}: the workflow uses YAML this gate does not read ({exc}); founder gate"
    if (path.rsplit("/", 1)[-1].lower() in TIMEOUTONLYWORKFLOWS
            or holdsPrivilege(old) or holdsPrivilege(new)
            or definesRequiredCheck(old, required) or definesRequiredCheck(new, required)
            or set(triggersOf(old) + triggersOf(new)) & set(PRIVILEGEDTRIGGERS)):
        if not onlyTimeoutsInserted(base, head) or withoutNewTimeouts(new, old) != old:
            return f"{path}: a gate-defining or privileged workflow may only gain timeout-minutes lines (founder gate)"
        return None
    if privilegeFacts(old) != privilegeFacts(new):
        return f"{path}: changes a permission, secret, token, trigger, environment, condition, action or runner line (founder gate)"
    return None


def afterFormatting(line: str) -> int:
    """Index of the first thing in ``line`` that is not a symbol, a simple tag, a
    checkbox or a list number. One pass, so a hostile line costs no more than its length."""
    at = 0
    while at < len(line):
        ch = line[at]
        token = SIMPLETAG.match(line, at) if ch == "<" else LISTNUMBER.match(line, at) if ch.isdigit() else None
        if token:
            at = token.end()
        elif line[at:at + 3].lower() == "[x]":
            at += 3
        elif not ch.isalnum():
            at += 1
        else:
            break
    return at


def grantText(body: str) -> str | None:
    """The text of the first fenced ``gaia-oneshot-grant`` block, or None."""
    at = body.find(GRANTFENCE)
    while at != -1:
        start = at + len(GRANTFENCE)
        while start < len(body) and body[start].isspace():
            start += 1
        opened = body.rfind("\n", at, start)
        if opened != -1:
            end = body.find("\n```", opened + 1)
            return None if end == -1 else body[opened + 1:end]
        at = body.find(GRANTFENCE, start)
    return None


def revokes(body: str, runId: str) -> bool:
    """True when a line of ``body`` starts with the revoke marker, unless it names only other runs."""
    for line in "".join(ch for ch in body if unicodedata.category(ch) != "Cf").splitlines():
        match = REVOKEMARKER.match(line, afterFormatting(line))
        if match:
            named = [run.lower() for run in RUNID.findall(line, match.end())]
            if not named or runId.lower() in named:
                return True
    return False


def verifyGrant(snapshot: Mapping[str, Any], issue: Mapping[str, Any], oneShot: Mapping[str, Any],
                name: str, profile: Mapping[str, Any], runId: str, pr: Mapping[str, Any],
                nowTime: datetime.datetime | None) -> tuple[dict[str, Any] | None, list[str]]:
    reasons: list[str] = []
    # Closing the tracking issue ends the run. (GitHub always reports a state; an
    # unknown one refuses too, except for the profiles that predate ADR-0001.)
    state = issue.get("state")
    if state != "open" and (state is not None or profile["hasControls"]):
        reasons.append("the grant issue is not open; closing it ends the run's grant")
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
        if len(comment["body"]) > MAXCOMMENTCHARS:
            reasons.append(f"comment {comment.get('id')} on the grant issue is longer than GitHub allows")
            continue
        body = plainLines(comment["body"])
        if permissionOf(snapshot, comment.get("author")) == "admin" and revokes(body, runId):
            reasons.append("grant is revoked (admin revoke marker on the grant issue)")
        text = grantText(body)
        if text is None:
            continue
        try:
            data = json.loads(text)
        except (ValueError, RecursionError):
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
    verdicts, reasons = markersFor(snapshot, headSha, REVIEWMARKER, prAuthor, "review")
    if reasons:
        return reasons, None
    if not verdicts:
        return ["no independent review marker for the exact head SHA (stale or missing review)"], None
    _, verdict, reviewer = max((at, verdict, reviewer) for at, (verdict, reviewer) in verdicts)
    if verdict != "approve":
        return ["the newest review of the exact head requests changes"], reviewer
    if reviewer.lower() == executor.lower():
        return ["the reviewer is the executor; self-review never authorizes"], reviewer
    return [], reviewer


def markersFor(snapshot: Mapping[str, Any], headSha: str, pattern: re.Pattern[str], prAuthor: Any,
               kind: str) -> tuple[list[tuple[str, tuple[str, ...]]], list[str]]:
    """``(createdAt, fields after the head)`` of every marker for this exact head
    by a write-capable account. An edited marker, or one a non-admin posted on
    their own pull request, blocks instead of being skipped."""
    comments = snapshot.get("prComments")
    if not isinstance(comments, list):
        return [], ["pull request comments could not be read"]
    loose = re.compile(LOOSEMARKER.format(kind=kind), re.DOTALL)

    def unreadable(text: str) -> bool:
        # Read without caring about case, spelling or a shortened SHA.
        return any((opener or MARKERFIELD.search(rest)) and any(
                       headSha.startswith(token) for token in HEXTOKEN.findall(rest) or [headSha])
                   for opener, rest in loose.findall(text.lower()))

    markers: list[tuple[str, tuple[str, ...]]] = []
    for comment in comments:
        if not isinstance(comment, Mapping) or not isinstance(comment.get("body"), str):
            continue
        if len(comment["body"]) > MAXCOMMENTCHARS:
            return [], [f"comment {comment.get('id')} is longer than GitHub allows"]
        body = plainLines(comment["body"])
        # What is left once the well-formed markers are gone.
        if permissionOf(snapshot, comment.get("author")) in WRITEPERMISSIONS and unreadable(pattern.sub(" ", body)):
            return [], [f"unreadable {kind} marker for this head in comment {comment.get('id')} by "
                        f"{comment.get('author')}; delete that comment and post a well-formed marker (a later one does not clear it)"]
        for head, *fields in pattern.findall(body):
            if head != headSha:
                continue
            permission = permissionOf(snapshot, comment.get("author"))
            if permission not in WRITEPERMISSIONS:
                continue  # outsiders cannot review on a public repository
            if not unedited(comment):
                return [], [f"a {kind} marker for the exact head was edited; review again"]
            if comment.get("author") == prAuthor and permission != "admin":
                return [], [f"a {kind} marker was posted by the pull request's author"]
            markers.append((comment.get("createdAt") or "", tuple(fields)))
    return markers, []


def verifyReviewers(snapshot: Mapping[str, Any], headSha: str, executor: str, prAuthor: Any,
                    needed: int) -> tuple[list[str], list[str]]:
    """``needed`` different reviewers approve this exact head and none objects.

    The newest verdict of EACH reviewer counts, so one reviewer's approval never
    overrides another's open request for changes. Reviewer ids compare
    case-insensitively; the executor's own approval never counts."""
    markers, reasons = markersFor(snapshot, headSha, REVIEWMARKER, prAuthor, "review")
    if reasons:
        return reasons, []
    newest: dict[str, tuple[str, str, str]] = {}
    for at, (verdict, reviewer) in markers:
        key = reviewer.lower()
        # "changes" sorts after "approve": two verdicts at one instant refuse.
        if key not in newest or (at, verdict) >= newest[key][:2]:
            newest[key] = (at, verdict, reviewer)
    objecting = sorted(r for _, verdict, r in newest.values() if verdict != "approve")
    if objecting:
        return [f"the newest review of the exact head by {', '.join(objecting)} requests changes"], []
    approving = [r for _, _, r in sorted(newest.values()) if r.lower() != executor.lower()]
    if len(approving) >= needed:
        return [], approving
    if not newest:
        return ["no independent review marker for the exact head SHA (stale or missing review)"], []
    if not approving:
        return ["the reviewer is the executor; self-review never authorizes"], []
    return [f"only {len(approving)} of {needed} independent reviewers approved the exact head"], approving


def verifyDesign(snapshot: Mapping[str, Any], headSha: str, executor: str, prAuthor: Any,
                 needsDesign: list[str], movedPages: list[str]) -> tuple[list[str], dict[str, Any] | None]:
    """The design attestation for this exact head (ADR-0001 section 3).

    Any reviewer whose newest verdict is "design" blocks, whether or not the gate
    found a frontend file. When it did, someone other than the executor must
    attest "none" with a known basis. A page that was added, removed or renamed
    is a new or moved surface, which only basis "generated" can explain."""
    markers, reasons = markersFor(snapshot, headSha, DESIGNMARKER, prAuthor, "design")
    if reasons:
        return reasons, None
    newest: dict[str, tuple[str, bool, str, str]] = {}
    for at, (verdict, basis, reviewer) in markers:
        key, row = reviewer.lower(), (at, verdict == "design", basis, reviewer)
        if key not in newest or row[:2] >= newest[key][:2]:
            newest[key] = row
    if any(isDesign for _, isDesign, _, _ in newest.values()):
        return ["a design attestation says this change carries a design decision (founder gate)"], None
    if not needsDesign:
        return [], None
    where = f"({len(needsDesign)} frontend paths, e.g. {needsDesign[0]})"
    attested = [row for key, row in newest.items() if key != executor.lower()]
    if not attested:
        if newest:
            return [f"the design attestation is the executor's own; someone else must attest {where}"], None
        return [f"no design attestation for the exact head SHA {where}"], None
    _, _, basisText, reviewer = max(attested)
    basis = basisText.split(",") if basisText else []
    if not basis or len(set(basis)) != len(basis) or any(b not in DESIGNBASES for b in basis):
        return [f"the design attestation's basis must be one or more of {', '.join(DESIGNBASES)}"], None
    if movedPages and "generated" not in basis:
        return [f"{movedPages[0]} is an added, removed or renamed page; only a generated page may be "
                "one-shot (founder gate)"], None
    return [], {"verdict": "none", "basis": basis, "reviewer": reviewer}


def verifyChecks(snapshot: Mapping[str, Any], required: list[str], headSha: str,
                 final: bool, allComplete: bool = False) -> list[str]:
    """Failures from any app block; a required check counts only from GitHub Actions.

    Checks are matched by name and app, as the branch ruleset matches them: which
    workflow file reported a name is not visible here, so a job of the same name in
    another workflow on the head would count. No profile can add a workflow file."""
    runs = snapshot.get("checkRuns")
    if not isinstance(runs, list):
        return ["check runs could not be read"] if final else []
    reasons: list[str] = []
    failed = set()
    unfinished = set()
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
        if run.get("status") != "completed":
            unfinished.add(runName)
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
        if allComplete and unfinished:
            reasons.append(f"checks are not complete on the head SHA: {', '.join(sorted(unfinished))}")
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
        snapshot["fileStatuses"] = {f["filename"]: f.get("status") for f in files}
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
    """Changed paths whose contents a one-shot region or workflow guard needs."""
    compare = readApiDump(apiDir / "compare.json")
    files = [f.get("filename") for f in (compare.get("files") or [])] if isinstance(compare, Mapping) else []
    patterns: set[str] = set()
    profiles = ((policy or {}).get("oneShot") or {}).get("profiles") or {}
    for prof in profiles.values():
        if isinstance(prof, Mapping):
            for key in ("regionOnlyPaths", "workflowPaths"):
                patterns.update(p for p in prof.get(key) or [] if isinstance(p, str))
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
                        help="print 'key<TAB>path' for changed files the region and workflow guards need, then exit")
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
