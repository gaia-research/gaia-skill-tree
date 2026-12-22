"""Deterministic reconciliation of the GitHub census (contract sections 3.3 and 3.4, lane B).

``reconcile`` is a pure function of (census, registry index, policy, now, workflow probes).
It names every open issue, decides what each item is entitled to (authority A, B, C or
none), and assembles the manifest. It never writes and never reads the wall clock:
the manifest carries no timestamp except ``censusFetchedAt``.

Authority is downgraded, never upgraded. A closure rule applies only when its hard proof
holds, the rule is enabled in policy, the census is complete and the item has no
unknowns. Everything else is B (actionable batch) or C (one founder question per
distinct question).
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any, Mapping
from urllib.parse import quote

from gaia_cli.steward.issuehygiene.census import closedOnlyIncomplete, COMPLETE, Census, validateCensus
from gaia_cli.steward.issuehygiene.hygienepolicy import HygienePolicy
from gaia_cli.steward.issuehygiene.questions import (
    AMENDED_RESOLUTIONS, BASELINE_CHILDREN, BINDINGS, REPOINT_EVENT_SHA256, REPOINT_REPO, decidedBindings, repointDecided,
)
from gaia_cli.steward.primitives.redact import scrub
from gaia_cli.steward.issuehygiene.identity import (
    Graph, Identity, buildGraph, classify, compareVersions, labelNames,
)
from gaia_cli.steward.issuehygiene.registryindex import (
    GithubRef,
    NamedRecord,
    RegistryIndex,
    normalizeHandle,
    parseGithubUrl,
    refSplitTrusted,
    splitId,
)

SCHEMA_VERSION = "steward-issue-reconciliation-v1"
WORKFLOW_DIR = ".github/workflows"

RULE_A1 = "A1-child-curated"
RULE_A2 = "A2-umbrella-synced"
RULE_A3 = "A3-umbrella-superseded"
RULE_A4 = "A4-duplicate-child"
RULE_A5 = "A5-botreport-superseded"
RULE_STATE_REASON = {
    RULE_A1: "completed",
    RULE_A2: "completed",
    RULE_A3: "not_planned",
    RULE_A4: "duplicate",
    RULE_A5: "not_planned",
}

AUTH_A = "A"
AUTH_B = "B"
AUTH_C = "C"
AUTH_NONE = "none"

STATE_RESOLVED = "resolved"
STATE_SUPERSEDED = "superseded"
STATE_DUPLICATE = "duplicate"
STATE_ACTIONABLE = "actionable"
STATE_AMBIGUOUS = "ambiguous"
STATE_AWAITING = "awaiting-founder"
STATE_HELD = "held"
STATE_NOT_EVALUATED = "not-evaluated"
CLOSABLE_STATES = (STATE_RESOLVED, STATE_SUPERSEDED, STATE_DUPLICATE)
RULE_STATE = {RULE_A1: STATE_RESOLVED, RULE_A2: STATE_RESOLVED, RULE_A3: STATE_SUPERSEDED, RULE_A4: STATE_DUPLICATE, RULE_A5: STATE_RESOLVED}

# Founder ruling #6 (steward-closed-umbrella-disposition): a closed upstream umbrella is a completed epic.
PRIORITY_HIGH = "high"
CLOSEOUT_OPTIONS = ("reconcile-missed-work", "record-intentional-disposition", "defer")
CLOSEOUT_DISPOSITION = "preserve-closure-investigate-reconcile"
CLOSEOUT_RECOMMENDATION = "reconcile-missed-work"
CLOSEOUT_BASIS = (
    "a closed umbrella is a completed epic; a follow-up or a contradiction is a signal that something was missed, "
    "so the closure is preserved and the gap is reconciled explicitly, never papered over"
)

ORPHAN_REASONS = frozenset({"no-parent-reference", "parent-closed", "parent-not-open", "parent-not-umbrella"})
SUITE_PREFIX = "upstream-suite:"
MISMATCH_PREFIX = "title-payload-suite-mismatch:"
# A child is listed only by a markdown list or checklist item line: "- ", "* ", "- [ ] " or "- [x] ".
LIST_ITEM_RE = re.compile(
    r"^[ \t]{0,3}[-*](?:[ \t]+\[[ xX]\])?[ \t]+`?(?:\+[ \t]+)?([A-Za-z][A-Za-z0-9._-]*)`?(?=$|[\s:(,.;])",
    re.MULTILINE,
)
# "[upstream sync] <owner>/<repo> -> <version>" (the workflow form), with the arrow optional for older titles.
# A component as the watcher writes it: a bare slug or contributor/slug.
COMPONENT_RE = re.compile(r"(?:[\w.-]+/)?[\w.-]+")
SYNC_TITLE_RE = re.compile(
    r"\[upstream sync\][ \t]+([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)[ \t]+(?:(?:->|\u2192)[ \t]+)?([A-Za-z0-9][A-Za-z0-9._+-]*)",
)
TITLE_CAP = 200
WORKFLOW_REF_RE = re.compile(r"\.github/workflows/([A-Za-z0-9._-]+\.(?:md|ya?ml))")
SECURITY_RE = re.compile(r"\bsecurity\b|\bthreat\b|prompt injection|secret leak", re.IGNORECASE)
GH_AW_TRACKER = "detection runs"

QUESTION_GH_AW = (
    "The gh-aw bot reports are open while the workflows they report on are still enabled in the "
    "repository, so policy cannot close them. Disable or delete the gh-aw steward-build and "
    "steward-verify workflows, then close the reports?"
)
QUESTION_GH_AW_OPTIONS = ("disable-then-close", "keep-open", "defer")
GATE_OPTIONS = ("accept", "reject", "defer")
MISMATCH_OPTIONS = ("title-suite", "payload-suite", "defer")
ALIAS_OPTIONS = ("same-skill", "different-skill", "defer")


def sha256Text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def questionId(text: str) -> str:
    return "Q-" + sha256Text(text)[:8]


def manifestDigest(manifest: Mapping[str, Any]) -> str:
    body = {key: value for key, value in manifest.items() if key != "manifestSha256"}
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256Text(canonical)


def ev(kind: str, ref: str, sha: str | None, detail: str) -> dict:
    return {"type": kind, "ref": ref, "sha256": sha, "detail": detail}


def suiteRepo(suite: str | None) -> str | None:
    if suite is None:
        return None
    return suite[len(SUITE_PREFIX):] if suite.startswith(SUITE_PREFIX) else suite


def workflowProbesFor(census: Census, policy: HygienePolicy) -> dict[str, dict]:
    """Decide the A5 workflow facts from the census workflow listing (GitHub API state), never the checkout.

    Each workflow file that policy or an open gh-aw report names gets one probe. ``proven`` is true only
    when the complete census listing reports that exact file in a ``disabled_*`` state. A missing entry,
    an incomplete listing or any other state is unproven. The checkout's workflow files are not read.
    """

    names = {entry.rsplit("/", 1)[-1] for entry in policy.a5Disabled}
    for row in census.openIssues():
        if isinstance(row.get("title"), str) and row["title"].startswith("[aw]"):
            names.update(workflowRunnables(row.get("body") or ""))
    section = census.document.get("workflows") if isinstance(census.document, dict) else None
    complete = isinstance(section, dict) and section.get("complete") is True
    states: dict[str, str] = {}
    if complete:
        prefix = WORKFLOW_DIR + "/"
        for item in section.get("items") or []:
            if not isinstance(item, dict) or not isinstance(item.get("path"), str) or not isinstance(item.get("state"), str):
                continue
            path = item["path"]
            if path.startswith(prefix) and "/" not in path[len(prefix):]:
                states[path[len(prefix):]] = item["state"]
    probes: dict[str, dict] = {}
    for name in sorted(names):
        state = states.get(name) if complete else None
        if not complete:
            reasons = ["census-workflows-incomplete"]
        elif name not in states:
            reasons = ["workflow-not-in-census"]
        else:
            reasons = [f"census-state:{state}"]
        probes[name] = {
            "path": f"{WORKFLOW_DIR}/{name}",
            "sha256": None,
            "state": state,
            "proven": state is not None and state.startswith("disabled_"),
            "reasons": reasons,
        }
    return probes


def workflowRunnables(body: str) -> list[str]:
    """Runnable workflow files named by a report body. A gh-aw ``.md`` source maps to its ``.lock.yml``."""
    names = set()
    for name in WORKFLOW_REF_RE.findall(body or ""):
        names.add(name[:-3] + ".lock.yml" if name.endswith(".md") else name)
    return sorted(names)


class Draft:
    """Working state for one census item before it becomes a manifest entry."""

    def __init__(self, identity: Identity, row: dict):
        self.identity = identity
        self.number = identity.number
        self.kind = identity.kind
        self.key = identity.key
        self.suite = identity.suite
        self.parent = identity.parent if identity.kind == "child" else None
        self.row = row
        self.canonical: int | None = None
        self.state = STATE_ACTIONABLE
        self.authority = AUTH_NONE
        self.ruleId: str | None = None
        self.stateReason: str | None = None
        self.duplicateOf: int | None = None
        self.evidence: list[dict] = []
        self.unknowns: list[str] = []
        self.notProven: list[str] = []
        self.dependencies: list[int] = []
        self.confidence = "high"
        self.questions: list[str] = []
        self.proofRule: str | None = None
        self.forcedC = False
        self.a1Ok = False
        self.exact: NamedRecord | None = None
        # Evidence for an A3 proof. It joins ``evidence`` only if the superseder stays open after the pass.
        self.pendingEvidence: list[dict] = []


class Context:
    def __init__(self, census: Census, registry: RegistryIndex, policy: HygienePolicy, workflowDisabled: Mapping[str, dict] | None):
        self.census = census
        self.registry = registry
        self.policy = policy
        self.workflowDisabled = dict(workflowDisabled or {})
        self.drafts: dict[int, Draft] = {}
        self.questions: dict[str, dict] = {}
        self.graph: Graph | None = None
        self.closedSuite: dict[int, str] = {}
        self.mergedSyncs: list[dict] = []
        self.closedNumbers: set[int] = set()
        self.closedUmbrellas: dict[int, "ClosedUmbrella"] = {}
        # open umbrella number -> closed umbrella number whose batch it repeats
        self.closedBatchOf: dict[int, int] = {}
        # closed umbrella number -> (candidate id, evidence repo, slug) of its closed child intakes, lower-cased. This is
        # the authoritative full identity a legacy slug-only batch row lacks, when the census still holds that child.
        self.closedChildren: dict[int, list[tuple[str, str, str]]] = {}
        self.closeoutEvaluation: dict[str, Any] = {"status": "evaluated", "reasons": []}
        # True when closed history is unavailable: nothing may be proven closable, everything else still reconciles.
        self.closedUnavailable = False


def snapshot(row: dict) -> dict:
    """The live fields a closure compares against. The title is stored scrubbed and capped; drift is judged on its sha256."""
    title = row.get("title") if isinstance(row.get("title"), str) else ""
    return {
        "state": row.get("state"),
        "title": scrub(title)[:TITLE_CAP],
        "titleSha256": sha256Text(title),
        "updatedAt": row.get("updatedAt"),
        "bodySha256": row.get("bodySha256"),
        "labels": sorted(labelNames(row)),
    }


def scrubbedJson(value: Any) -> Any:
    """The value with credential-shaped substrings replaced, as the JSON a closing comment will quote."""
    return json.loads(scrub(json.dumps(value, sort_keys=True, ensure_ascii=False)))


def original(identity: Identity, row: dict) -> dict:
    """What a closure must preserve: title, labels, body digest and the full candidate information.

    The candidate keeps the full original body and, for a v2 batch umbrella, every candidate row
    (every finding, for a repository envelope). Text
    is scrubbed of credential-shaped substrings and the title is capped, so nothing secret is posted or stored.
    """
    body = row.get("body") if isinstance(row.get("body"), str) else ""
    candidate: dict[str, Any] = {}
    if identity.kind == "child":
        candidate = {"suggestedId": identity.candidateId, "evidenceUrl": identity.evidenceUrl,
                     "umbrella": identity.parent, "body": body}
    elif identity.kind in ("umbrella", "bootstrap"):
        payload = identity.payload or {}
        layout = payloadKind(payload)
        candidate = {
            "skillId": suiteRepo(identity.suite),
            "newVersion": identity.version,
            "componentAdds": list(payload.get("componentAdds") or []) if layout in (LEGACY, BATCH) else [],
            "payloadVersion": payload.get("payloadVersion"),
            "candidates": list(payload.get("candidates") or []) if layout == BATCH else [],
            "body": body,
        }
        if layout == ENVELOPE:
            candidate["findings"] = payload.get("findings")
    elif identity.kind == "botreport":
        candidate = {"titleHash": identity.titleHash, "body": body}
    title = row.get("title") if isinstance(row.get("title"), str) else ""
    preserved = scrubbedJson({"title": title, "labels": sorted(labelNames(row)), "bodySha256": row.get("bodySha256"),
                              "candidate": candidate})
    preserved["title"] = preserved["title"][:TITLE_CAP]
    return preserved


def addQuestion(ctx: Context, draft: Draft, text: str, options: tuple[str, ...], recommendation: str | None = None, basis: str = "no basis for an opinion", kind: str = "generic", urlEqual: bool = False) -> None:
    meta = ctx.questions.setdefault(text, {"options": list(options), "affected": set(), "kind": kind, "allUrlEqual": True, "recommendation": recommendation, "basis": basis})
    meta["affected"].add(draft.number)
    meta["allUrlEqual"] = meta["allUrlEqual"] and urlEqual
    draft.questions.append(text)


# ----------------------------------------------------------------- children

def linkDifferences(record: NamedRecord, intake: GithubRef) -> list[str]:
    """Which parts of the registry claim differ from the intake evidence. The git ref is ignored.

    The repo the registry claims is ``upstream.repo`` when declared (a declared upstream must
    agree with the evidence, so a contradiction is never proof), otherwise the ``links.github``
    repo. The path always comes from ``links.github``. Repo and path are compared exactly once
    ``parseGithubUrl`` has folded ``tree/`` to ``blob/`` and dropped a trailing slash, query and
    fragment. An empty list means the same repo and path at any ref. It does not mean the same
    file: the ref/path split must also pass ``refSplitTrusted``, which the caller checks.
    """
    claimedRepo = record.upstreamRepo if record.upstreamRepo is not None else record.github.repo
    found: list[str] = []
    if claimedRepo != intake.repo:
        found.append("registry-repo-differs")
    if record.github.path != intake.path:
        found.append("registry-path-differs")
    return found


def linkProofDetail(record: NamedRecord, intake: GithubRef) -> str:
    """Evidence detail for a proven A1 link. Called only when the A1 proof holds (no differences, trusted ref split)."""
    if record.github.blobUrl() == intake.blobUrl():
        return "links.github equals the evidence URL"
    parts: list[str] = []
    if record.github.repo != intake.repo:
        parts.append("upstream repo and path match the evidence URL")
    if record.github.ref != intake.ref:
        parts.append(f"ref-differs: registry={record.github.ref} intake={intake.ref}")
    return "; ".join(parts)


def evaluateChild(ctx: Context, draft: Draft) -> None:
    """Rule A1 (``A1-child-curated``): the exact suggested-id record curates the same file as the intake.

    Proof needs a readable, non-draft record under the same contributor handle whose registry
    claim names the same repo and the same path as the intake evidence URL. The git ref is not
    part of the match, so a pinned tag or commit against ``main`` still proves A1 and is recorded
    as ``ref-differs``. That ref-free match is sound only when both ref/path splits are trusted
    (``refSplitTrusted``): a slash-containing branch ref on either side leaves ``ref-split-ambiguous``
    and the child falls to B. Any other difference, a draft or missing status, or an unreadable
    record keeps the child out of A (B, or C for an alias candidate).
    """
    identity = draft.identity
    unknownReasons = [reason for reason in identity.reasons if reason not in ORPHAN_REASONS]
    orphanReasons = [reason for reason in identity.reasons if reason in ORPHAN_REASONS]
    draft.unknowns.extend(sorted(unknownReasons))
    draft.notProven.extend(f"orphan:{reason}" for reason in orphanReasons)
    candidate = identity.candidateId
    parts = splitId(candidate) if candidate else None
    if parts is None:
        draft.unknowns.append("candidate-id-malformed")
        draft.state = STATE_AMBIGUOUS
        return
    if ctx.registry.unreadableNear(candidate):
        draft.state = STATE_NOT_EVALUATED
        draft.unknowns.append("registry-unreadable:" + candidate)
        return

    owner, slug = parts
    record = ctx.registry.byId(candidate)
    draft.exact = record
    evidenceRef = parseGithubUrl(identity.evidenceUrl)
    failures: list[str] = []
    if identity.evidenceUrl is None:
        failures.append("evidence-url-missing")
    elif evidenceRef is None:
        failures.append("evidence-url-not-github-file")
    if record is None:
        failures.append("no-exact-registry-record")
    else:
        draft.evidence.append(ev("registry", record.path, record.sha256, "exact suggested-id record"))
        if record.status is None:
            failures.append("registry-status-missing")
        elif ctx.registry.statusAllowed is None or record.status not in ctx.registry.statusAllowed:
            # An allowlist of the schema's values, never a blocklist: archived and any future value are not A (B7 M4).
            failures.append("registry-status-not-allowed")
        if record.contributor != owner:
            failures.append("contributor-handle-differs")
        if record.upstreamRepoInvalid:
            failures.append("registry-upstream-repo-invalid")
        if record.upstreamRepo is not None and record.github is not None \
                and record.upstreamRepo.strip().lower() != record.github.repo.strip().lower():
            # links.github must not name another repository than the declared upstream (B7 L1).
            failures.append("links-repo-contradicts-upstream")
        if record.github is None:
            failures.append("registry-link-missing")
        elif evidenceRef is not None:
            differences = linkDifferences(record, evidenceRef)
            if differences:
                failures.append("registry-link-differs")
                failures.extend(differences)
            if not refSplitTrusted(record.github, evidenceRef):
                failures.append("ref-split-ambiguous")
                draft.evidence.append(ev("registry", record.github.blobUrl(), None, f"ref split ambiguous against evidence {identity.evidenceUrl}"))
                draft.evidence.append(ev("issue", f"#{draft.number}", None, f"evidence {identity.evidenceUrl}"))
    if draft.unknowns:
        failures.append("unknown-facts")
    if orphanReasons:
        failures.append("orphan-child")

    if record is not None and not failures:
        draft.a1Ok = True
        draft.proofRule = RULE_A1
        for entry in draft.evidence:
            if entry["type"] == "registry" and entry["ref"] == record.path:
                entry["detail"] = linkProofDetail(record, evidenceRef)
        if record.github.blobUrl() != evidenceRef.blobUrl():
            draft.evidence.append(ev("registry", record.github.blobUrl(), None, f"links.github of {record.path}"))
        if identity.evidenceUrl:
            draft.evidence.append(ev("issue", f"#{draft.number}", None, f"evidence {identity.evidenceUrl}"))
        return
    draft.notProven.extend(failures)
    if record is not None:
        draft.state = STATE_AMBIGUOUS
        draft.confidence = "medium"
        return
    aliases = ctx.registry.aliasCandidates(candidate)
    if aliases:
        draft.state = STATE_AWAITING
        draft.authority = AUTH_C
        draft.confidence = "medium"
        for alias in aliases:
            draft.evidence.append(ev("registry", alias.path, alias.sha256, "alias candidate: same slug under another handle"))
            sameHandle = normalizeHandle(alias.contributor) == normalizeHandle(owner)
            aliasRef = alias.github
            urlMatch = bool(aliasRef and evidenceRef and aliasRef.blobUrl() == evidenceRef.blobUrl())
            if sameHandle:
                text = (
                    f'Do child intakes under the contributor handle "{owner}" name the same skills as the registry '
                    f'records under the handle "{alias.contributor}"? Rule on this handle pair.'
                )
                addQuestion(ctx, draft, text, ALIAS_OPTIONS, kind="alias", urlEqual=urlMatch)
            else:
                text = f"Is the registry record {alias.id} the same skill as the child intake candidate {candidate}?"
                addQuestion(ctx, draft, text, ALIAS_OPTIONS, kind="alias", urlEqual=urlMatch)
        return
    draft.state = STATE_ACTIONABLE


def handleAliasDuplicate(ctx: Context, member: Draft, canonical: Draft) -> None:
    """Same skill key under different contributor handles is never A4 (contract 3.2 and 3.4).

    When the handles differ only by punctuation or case, the pair is alias-suspect: one Class C question.
    Any other handle difference is simply not proven.
    """
    memberParts = splitId(member.identity.candidateId or "")
    canonicalParts = splitId(canonical.identity.candidateId or "")
    member.notProven.append("candidate-id-differs")
    if memberParts is None or canonicalParts is None or memberParts[1] != canonicalParts[1]:
        return
    if normalizeHandle(memberParts[0]) != normalizeHandle(canonicalParts[0]):
        return
    text = (
        f'The child intakes "{canonical.identity.candidateId}" and "{member.identity.candidateId}" differ only by '
        "contributor handle punctuation or case. Are they the same skill? Rule on this handle pair."
    )
    addQuestion(ctx, member, text, ALIAS_OPTIONS, kind="alias", urlEqual=False)
    member.state = STATE_AWAITING
    member.authority = AUTH_C
    member.forcedC = True
    member.confidence = "medium"


def resolveDuplicates(ctx: Context) -> None:
    for key, numbers in sorted(ctx.graph.duplicates.items()):
        members = [ctx.drafts[number] for number in numbers if number in ctx.drafts and ctx.drafts[number].kind == "child"]
        if len(members) < 2:
            continue
        canonical = members[0]
        canonicalClosable = canonical.a1Ok and ctx.policy.ruleEnabled(RULE_A1)
        for member in members[1:]:
            orphan = any(item.startswith("orphan") for item in member.notProven)
            if member.a1Ok or member.unknowns or orphan:
                continue
            if canonical.unknowns or canonicalClosable:
                member.notProven.append("canonical-not-stable")
                continue
            if member.identity.candidateId != canonical.identity.candidateId:
                handleAliasDuplicate(ctx, member, canonical)
                continue
            evidenceMember = parseGithubUrl(member.identity.evidenceUrl)
            evidenceCanon = parseGithubUrl(canonical.identity.evidenceUrl)
            if evidenceMember is None or evidenceCanon is None or evidenceMember.blobUrl() != evidenceCanon.blobUrl():
                member.notProven.append("evidence-url-differs-from-canonical")
                continue
            member.state = STATE_DUPLICATE
            member.proofRule = RULE_A4
            member.canonical = canonical.number
            member.duplicateOf = canonical.number
            member.evidence.append(ev("issue", f"#{canonical.number}", None, "lower-numbered open child with the same key and evidence URL stays canonical"))
            member.confidence = "proven"


# ----------------------------------------------------------------- umbrellas and bootstrap

def syncTokens(title: Any) -> tuple[str, str] | None:
    """The ``(repoId, version)`` a sync PR title names, or None. The whole title must match, exactly."""
    if not isinstance(title, str):
        return None
    match = SYNC_TITLE_RE.fullmatch(title.strip())
    return (match.group(1), match.group(2)) if match else None


def mergedSyncFor(ctx: Context, repoId: str, version: str) -> dict | None:
    """A merged sync PR for exactly this suite and version. Substrings never match (v1.2 is not v1.2.3)."""
    for row in ctx.mergedSyncs:
        if syncTokens(row.get("title")) == (repoId, version):
            return row
    return None


def candidateResolved(ctx: Context, row: dict) -> bool:
    """A v2 batch row is resolved when it is present or rejected, or when its child intake is closed (D4)."""
    if row.get("status") in ("present", "rejected"):
        return True
    child = row.get("child")
    return isinstance(child, int) and not isinstance(child, bool) and child in ctx.closedNumbers and child not in ctx.graph.items


def suiteFailures(ctx: Context, draft: Draft, repoId: str | None, version: str | None) -> tuple[NamedRecord | None, list[str]]:
    """The suite record and why it does not prove this release: missing, frozen, or neither at the version nor synced."""
    record = ctx.registry.byId(repoId) if repoId else None
    if record is None:
        return None, ["suite-record-missing"]
    failures = []
    draft.evidence.append(ev("registry", record.path, record.sha256, "suite record"))
    if record.installable is False:
        failures.append("suite-frozen")
    versionMatch = record.upstreamVersion is not None and record.upstreamVersion == version
    sync = mergedSyncFor(ctx, repoId, version) if version else None
    if sync is not None:
        draft.evidence.append(ev("pr", f"#{sync['number']}", sync.get("bodySha256"), "merged upstream sync PR for this version"))
    if not (versionMatch or sync is not None):
        failures.append("registry-version-differs")
    return record, failures


# ----------------------------------------------------------- upstream payloads
# How a payload is read decides what counts as proven, so it lives in this founder-gated file.

LEGACY = "legacy"
BATCH = "batch"
ENVELOPE = "envelope"
ENVELOPE_LABEL = "repository-envelope-v2"  # the title version when the findings name different releases
ENVELOPE_KEYS = frozenset({"format", "envelopeVersion", "payloadVersion", "repository", "findings", "payloadSha256"})
SKILL_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9][A-Za-z0-9._-]*")


def payloadKind(payload: dict) -> str | None:
    """Which layout an upstream payload uses, or None when this code does not know it.

    No version (or 1) is one release with its adds; 2 is one release with candidate rows; 3 is a repository
    envelope whose named findings each carry their own. An unknown layout proves nothing, and so does an older
    version number on a payload that carries an envelope's fields.
    """
    version = payload.get("payloadVersion")
    wrapped = "envelopeVersion" in payload or "findings" in payload
    if version is None:
        return ENVELOPE if wrapped else LEGACY
    layout = {1: LEGACY, 2: BATCH, 3: ENVELOPE}.get(version) if type(version) is int else None
    return None if wrapped and layout != ENVELOPE else layout


def payloadDigest(payload: dict) -> str:
    """The digest the upstream watcher seals a payload with (``approval.canonical_hash``)."""
    data = {key: value for key, value in payload.items() if key != "payloadSha256"}
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8", errors="replace")).hexdigest()


def textList(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) and item.strip() for item in value)


def findingProblem(finding: Any, repository: str) -> str | None:
    """Why one named finding of an envelope cannot be judged, or None."""
    if not isinstance(finding, dict):
        return "not-an-object"
    if "rowStorage" in finding or "candidateRecords" in finding:
        return "rows-stored-elsewhere"
    if type(finding.get("payloadVersion")) is not int or finding["payloadVersion"] != 2:
        return "unknown-version"
    if not isinstance(finding.get("skillId"), str) or not SKILL_ID_RE.fullmatch(finding["skillId"]):
        return "skill-id-malformed"
    if not isinstance(finding.get("newVersion"), str) or not finding["newVersion"].strip():
        return "release-version-missing"
    source = finding.get("sourceUrl")
    base, _, tag = source.rpartition("/") if isinstance(source, str) else ("", "", "")
    if base.lower() != f"https://github.com/{repository}/releases/tag" or tag != quote(finding["newVersion"], safe=""):
        return "source-is-not-this-release"
    if not textList(finding.get("componentAdds")) or not textList(finding.get("componentRemoves")):
        return "component-changes-malformed"
    rows = finding.get("candidates")
    if not isinstance(rows, list) or not all(
        isinstance(row, dict) and isinstance(row.get("id"), str) and row["id"].strip()
        and isinstance(row.get("status"), str) for row in rows
    ):
        return "candidates-malformed"
    if finding.get("payloadSha256") != payloadDigest(finding):
        return "digest-mismatch"
    return None


def envelopeFindings(payload: dict) -> tuple[list[dict], list[str]]:
    """``(findings, problems)`` of a version 3 repository envelope. Any problem means none of it may be judged."""
    if "candidateRecords" in payload:
        return [], ["envelope-rows-stored-elsewhere"]
    repository = payload.get("repository")
    if set(payload) != ENVELOPE_KEYS or payload.get("format") != "gaia-upstream-repository" \
            or type(payload.get("envelopeVersion")) is not int or payload["envelopeVersion"] != 2 \
            or not isinstance(repository, str) or not SKILL_ID_RE.fullmatch(repository) \
            or repository != repository.lower() or not isinstance(payload.get("findings"), list):
        return [], ["envelope-malformed"]
    findings = payload["findings"]
    if not findings:
        return [], ["envelope-has-no-findings"]
    problems = []
    for index, finding in enumerate(findings, 1):
        problem = findingProblem(finding, repository)
        if problem is not None:
            problems.append(f"envelope-finding-{index}-{problem}")
    if not problems and len({finding["skillId"] for finding in findings}) != len(findings):
        problems.append("envelope-names-a-skill-twice")
    if not problems and payload.get("payloadSha256") != payloadDigest(payload):
        problems.append("envelope-digest-mismatch")
    return ([], problems) if problems else (findings, [])


def componentId(repoId: str | None, slug: str) -> str | None:
    """The named id a payload's component means: itself when full, else under the suite's contributor."""
    contributor = repoId.split("/", 1)[0] if repoId and "/" in repoId else ""
    return slug if "/" in slug else f"{contributor}/{slug}" if contributor else None


def unresolvedAdds(record: NamedRecord | None, repoId: str | None, adds: list[str]) -> list[str]:
    """The component adds that the suite's own record does not list."""
    suiteIds = set(record.suiteComponents) if record is not None else set()
    if suiteIds:
        # A suite never lists itself, so an add naming the capstone resolves to the record just read.
        suiteIds.add(record.id)
    return [slug for slug in (item.strip() for item in adds) if componentId(repoId, slug) not in suiteIds]


def removalFailures(record: NamedRecord | None, repoId: str | None, removes: Any) -> list[str]:
    """The component removals the suite's own record has not made. One the founder rejects stays outstanding here."""
    if removes is None:
        return []
    if not isinstance(removes, list) or not all(isinstance(slug, str) and COMPONENT_RE.fullmatch(slug.strip()) for slug in removes):
        return ["component-removes-malformed"]
    # Compared without regard to case: a spelling difference must not make an outstanding removal look done.
    listed = {component.casefold() for component in record.suiteComponents} if record is not None else set()
    return [f"component-remove-outstanding:{slug}" for slug in (item.strip() for item in removes)
            if (componentId(repoId, slug) or "").casefold() in listed]


def componentAddsOf(identity: Identity) -> list | None:
    """The adds of a one-release payload, or None when they are unknown: no payload, or a layout that keeps them
    elsewhere. A repository envelope is judged finding by finding, never through another umbrella."""
    if not identity.payload or payloadKind(identity.payload) not in (LEGACY, BATCH):
        return None
    return list(identity.payload.get("componentAdds") or [])


def evaluateUmbrella(ctx: Context, draft: Draft) -> None:
    identity = draft.identity
    draft.dependencies = sorted(ctx.graph.children.get(draft.number, ()))
    draft.unknowns.extend(sorted(identity.reasons))
    for reason in identity.reasons:
        if reason.startswith(MISMATCH_PREFIX):
            titled, payloaded = reason[len(MISMATCH_PREFIX):].split("!=", 1)
            text = (
                f'The umbrella title names suite "{titled}" but its payload names suite "{payloaded}". '
                "Which suite key is canonical for this umbrella?"
            )
            addQuestion(ctx, draft, text, MISMATCH_OPTIONS)
            draft.forcedC = True
    labels = labelNames(draft.row)
    if "skip-child-gate" in labels and draft.dependencies:
        repo = suiteRepo(identity.suite) or "unknown"
        text = (
            f'An umbrella for suite "{repo}" was approved with skip-child-gate while child intakes remain open. '
            "Accept that approval as recorded, reject it, or defer?"
        )
        addQuestion(ctx, draft, text, GATE_OPTIONS)
        draft.forcedC = True
    if draft.forcedC:
        draft.state = STATE_AWAITING
        draft.authority = AUTH_C
        draft.confidence = "medium"
        return

    umbrellas = ctx.graph.suites.get(identity.suite or "", ())
    newest = umbrellas[-1] if umbrellas else None
    repoId = suiteRepo(identity.suite)
    failures: list[str] = []
    if draft.unknowns:
        failures.append("unknown-facts")
    if draft.dependencies:
        failures.append(f"open-children:{len(draft.dependencies)}")
    if newest != draft.number:
        failures.append("newer-umbrella-open")
    if identity.version is None or repoId is None:
        failures.append("version-or-suite-unknown")
    for childNumber in draft.dependencies:
        if ctx.graph.items[childNumber].parent != draft.number:
            failures.append(f"listed-child-owned-elsewhere:{childNumber}")
    payload = identity.payload if isinstance(identity.payload, dict) else None
    layout = payloadKind(payload) if payload is not None else LEGACY
    if layout == ENVELOPE:
        findings, problems = envelopeFindings(payload)
        failures.extend(problems)
        if findings and (repoId is None or payload["repository"] != repoId.lower()):
            failures.append("envelope-names-another-repository-than-the-title")
        versions = {finding["newVersion"] for finding in findings}
        if findings and identity.version != (versions.pop() if len(versions) == 1 else ENVELOPE_LABEL):
            failures.append("envelope-title-names-another-release")
        for finding in findings:
            if ctx.registry.unreadableNear(finding["skillId"]):
                draft.state = STATE_NOT_EVALUATED
                draft.unknowns.append("registry-unreadable:" + finding["skillId"])
                return
        for finding in findings:
            named = finding["skillId"]
            record, unmet = suiteFailures(ctx, draft, named, finding["newVersion"])
            unmet.extend(f"candidate-unresolved:{row['id']}" for row in finding["candidates"] if not candidateResolved(ctx, row))
            unmet.extend(f"component-add-unresolved:{slug}" for slug in unresolvedAdds(record, named, finding["componentAdds"]))
            unmet.extend(removalFailures(record, named, finding["componentRemoves"]))
            if record is not None and record.upstreamRepo is None:
                unmet.append("suite-record-names-no-upstream-repository")
            elif record is not None and record.upstreamRepo.strip().lower() != payload["repository"]:
                unmet.append("suite-record-tracks-another-repository")
            failures.extend(f"{named}:{reason}" for reason in unmet)
    else:
        if layout is None:
            failures.append("payload-version-unknown")
        if layout == BATCH:
            rows = payload.get("candidates")
            if not isinstance(rows, list) or not all(isinstance(row, dict) and isinstance(row.get("id"), str) for row in rows):
                failures.append("candidates-malformed")
            else:
                failures.extend(f"candidate-unresolved:{row['id']}" for row in rows if not candidateResolved(ctx, row))
        if repoId and ctx.registry.unreadableNear(repoId):
            draft.state = STATE_NOT_EVALUATED
            draft.unknowns.append("registry-unreadable:" + repoId)
            return
        record, unmet = suiteFailures(ctx, draft, repoId, identity.version)
        failures.extend(unmet)
        if payload is not None and layout is not None:
            failures.extend(removalFailures(record, repoId, payload.get("componentRemoves")))
        legacyAdds = payload.get("componentAdds") if payload is not None and layout == LEGACY else None
        if legacyAdds is not None:
            if not isinstance(legacyAdds, list) or not all(isinstance(slug, str) and slug.strip() for slug in legacyAdds):
                failures.append("legacy-component-adds-malformed")
            else:
                failures.extend(f"legacy-component-add-unresolved:{slug}" for slug in unresolvedAdds(record, repoId, legacyAdds))

    if not failures:
        draft.proofRule = RULE_A2
        draft.confidence = "proven"
        return
    draft.notProven.extend(failures)

    if newest is not None and newest != draft.number and a3Ok(ctx, draft, umbrellas):
        draft.proofRule = RULE_A3
        draft.canonical = newest
        draft.confidence = "proven"
        draft.pendingEvidence.append(ev("policy", "founder/steward/POLICY.yaml", None, "issueHygiene.enabledRules"))
        draft.pendingEvidence.append(ev("issue", f"#{newest}", ctx.drafts[newest].row.get("bodySha256"), "newer open umbrella of the same suite lists every open child"))
        return
    draft.state = STATE_AMBIGUOUS if draft.unknowns else STATE_ACTIONABLE
    draft.confidence = "medium" if draft.unknowns else "high"


def a3Ok(ctx: Context, draft: Draft, umbrellas: tuple[int, ...]) -> bool:
    newestNumber = umbrellas[-1]
    newer = ctx.drafts[newestNumber]
    reasons: list[str] = []
    # Identity reasons are read directly: a higher-numbered superseder has not been evaluated yet.
    if newer.unknowns or newer.identity.reasons:
        reasons.append("superseder-unknown-facts")
    if draft.identity.version is None or newer.identity.version is None:
        reasons.append("version-unknown")
    elif compareVersions(newer.identity.version, draft.identity.version) <= 0:
        reasons.append("superseder-not-newer")
    adds = componentAddsOf(draft.identity)
    newerAdds = componentAddsOf(newer.identity)
    if adds is None or newerAdds is None:
        reasons.append("component-adds-unknown")
    children = [ctx.drafts[number] for number in ctx.graph.children.get(draft.number, ())]
    resolvedSlugs = {child.identity.slug for child in children if child.a1Ok}
    if adds is not None and newerAdds is not None:
        unresolved = [slug for slug in adds if slug not in resolvedSlugs]
        missing = sorted(set(unresolved) - set(newerAdds))
        if missing:
            reasons.append("superseder-lacks-adds:" + ",".join(missing))
        # An outstanding removal must live on in the superseder, like an add. Known adds mean both layouts are known.
        repoId = suiteRepo(draft.identity.suite)
        outstanding = removalFailures(ctx.registry.byId(repoId or ""), repoId, draft.identity.payload.get("componentRemoves"))
        carried = newer.identity.payload.get("componentRemoves")
        carried = {slug.strip() for slug in carried if isinstance(slug, str)} if isinstance(carried, list) else set()
        dropped = sorted(slug for slug in (reason.rpartition(":")[2] for reason in outstanding) if slug not in carried)
        if dropped:
            reasons.append("superseder-lacks-removes:" + ",".join(dropped))
    listed = set(LIST_ITEM_RE.findall(newer.row.get("body") or ""))
    refs = set(newer.identity.childRefs)
    for child in children:
        if child.a1Ok:
            continue
        if child.identity.slug not in listed and child.number not in refs:
            reasons.append(f"not-listed-in-superseder:{child.number}")
    if reasons:
        draft.notProven.extend(reasons)
        return False
    return True


def evaluateBootstrap(ctx: Context, draft: Draft) -> None:
    draft.unknowns.extend(sorted(draft.identity.reasons))
    draft.state = STATE_AMBIGUOUS if draft.unknowns else STATE_ACTIONABLE
    draft.authority = AUTH_NONE
    draft.confidence = "medium" if draft.unknowns else "high"


# ----------------------------------------------------------------- bot reports

def evaluateBot(ctx: Context, draft: Draft) -> None:
    row = draft.row
    title = row.get("title") if isinstance(row.get("title"), str) else ""
    body = row.get("body") if isinstance(row.get("body"), str) else ""
    labels = labelNames(row)
    normal = re.sub(r"^\[aw\]\s*", "", title, flags=re.IGNORECASE).strip().lower()
    failures: list[str] = []
    if normal == GH_AW_TRACKER:
        failures.append("detection-runs-tracker")
    if any("security" in label.lower() for label in labels) or "security" in title.lower():
        failures.append("security-label-or-title")
    if SECURITY_RE.search(body):
        failures.append("security-finding-markers")
    runnables = workflowRunnables(body)
    if not runnables:
        failures.append("no-workflow-reference")
    for runnable in runnables:
        if f"{WORKFLOW_DIR}/{runnable}" not in ctx.policy.a5Disabled:
            failures.append(f"workflow-not-listed:{runnable}")
        probe = ctx.workflowDisabled.get(runnable)
        if probe is None or not probe.get("proven"):
            failures.append(f"workflow-not-proven-disabled:{runnable}")
        else:
            draft.evidence.append(ev("workflow", f"{WORKFLOW_DIR}/{runnable}", probe.get("sha256"), ",".join(probe.get("reasons", []))))
    if draft.unknowns:
        failures.append("unknown-facts")
    if not failures:
        draft.proofRule = RULE_A5
        draft.confidence = "proven"
        return
    draft.notProven.extend(failures)
    draft.forcedC = True
    draft.state = STATE_AWAITING
    draft.authority = AUTH_C
    draft.confidence = "medium"
    addQuestion(ctx, draft, QUESTION_GH_AW, QUESTION_GH_AW_OPTIONS)


# ----------------------------------------------------------------- closed umbrellas (founder ruling #6)

@dataclass(frozen=True)
class ClosedUmbrella:
    """A recently closed upstream umbrella: a completed epic, with the facts needed to detect a missed follow-up."""

    number: int
    kind: str
    key: str
    suite: str | None
    version: str | None
    stateReason: str | None
    closedAt: str | None
    candidateIds: frozenset | None
    childRefs: tuple[int, ...]
    identityReasons: tuple[str, ...]
    title: str | None
    # Normalized identities of the candidates this closed batch carried, and the child issues its rows name.
    candidateForms: frozenset = frozenset()
    rowChildren: frozenset = frozenset()


def candidateIdsOf(identity: Identity) -> frozenset | None:
    """Every candidate id an umbrella payload names (v2 candidate rows and component adds), or None when unreadable.

    None means the batch cannot be compared: it is then never treated as a repeat of a closed batch. That includes a
    repository envelope and any layout this code does not know.
    """
    payload = identity.payload
    if not isinstance(payload, dict) or payloadKind(payload) not in (LEGACY, BATCH):
        return None
    found: set[str] = set()
    known = False
    rows = payload.get("candidates")
    if rows is not None:
        if not isinstance(rows, list) or not all(isinstance(row, dict) and isinstance(row.get("id"), str) for row in rows):
            return None
        known = True
        found.update(row["id"] for row in rows)
    adds = payload.get("componentAdds")
    if adds is not None:
        if not isinstance(adds, list) or not all(isinstance(item, str) for item in adds):
            return None
        known = True
        found.update(adds)
    return frozenset(found) if known else None


def candidateForms(identity: Identity) -> tuple[frozenset, frozenset]:
    """Canonical candidate identities of an umbrella payload, plus the child issue numbers its v2 rows name.

    Every entry is a tuple and none is a bare slug that could belong to anyone:

    - ``("full", suggestedId, repo)``: a v2 row's contributor/slug id with the repository its row id names;
    - ``("repo-slug", repo, slug)``: a v2 row whose suggested id is unknown, still bound to its repository;
    - ``("suite-slug", slug)``: a legacy component add, which is only meaningful inside the umbrella's own suite
      repository, so it matches only a child whose evidence repository is that suite.
    """
    payload = identity.payload if isinstance(identity.payload, dict) else {}
    if payloadKind(payload) not in (LEGACY, BATCH):
        return frozenset(), frozenset()  # never compared: candidateIdsOf is None for the same umbrella
    entries: set[tuple] = set()
    children: set[int] = set()
    for row in payload.get("candidates") or []:
        if not isinstance(row, dict):
            continue
        rowId = row.get("id").strip().lower() if isinstance(row.get("id"), str) else ""
        repo = rowId.rsplit(":", 1)[0] if ":" in rowId else None
        slug = (row.get("slug").strip().lower() if isinstance(row.get("slug"), str) and row["slug"].strip()
                else (rowId.rsplit(":", 1)[-1] if rowId else ""))
        suggested = row.get("suggestedId").strip().lower() if isinstance(row.get("suggestedId"), str) else ""
        if repo and suggested:
            entries.add(("full", suggested, repo))
        if repo and slug:
            entries.add(("repo-slug", repo, slug))
        child = row.get("child")
        if isinstance(child, int) and not isinstance(child, bool):
            children.add(child)
    for slug in payload.get("componentAdds") or []:
        if isinstance(slug, str) and slug.strip():
            entries.add(("suite-slug", slug.strip().lower()))
    return frozenset(entries), frozenset(children)


MATCH = "match"
NEW = "new"
AMBIGUOUS = "ambiguous"


def childVerdict(ctx: Context, draft: Draft, closed: ClosedUmbrella) -> str:
    """Whether this child is a candidate of the closed batch: ``match``, ``new`` or ``ambiguous``.

    ``match`` needs a full candidate identity: the child number a closed row names, or the child's candidate id and
    evidence repository equal to a v2 row's suggested id and repository. A legacy component add carries only a slug,
    so its full identity is taken from the closed batch's own closed child intake when the census still holds it and
    names exactly this child. Where the identity cannot be established, including when only a differently named
    closed child is known, the child is ``ambiguous`` and the caller fails closed (not-evaluated); it is never
    matched on a slug, and never silently treated as new. ``new`` is a candidate whose slug or repository the closed
    batch does not carry at all.
    """
    if draft.number in closed.rowChildren:
        return MATCH
    identity = draft.identity
    repo = identity.evidenceRepo.strip().lower() if identity.evidenceRepo else None
    slug = identity.slug.strip().lower() if identity.slug else None
    candidate = identity.candidateId.strip().lower() if identity.candidateId else None
    if repo is None or slug is None or candidate is None:
        return AMBIGUOUS
    if ("full", candidate, repo) in closed.candidateForms:
        return MATCH
    if ("repo-slug", repo, slug) in closed.candidateForms:
        return AMBIGUOUS  # a v2 row whose suggested id is unknown: same repository and slug, identity unproven
    suite = suiteRepo(closed.suite)
    if ("suite-slug", slug) in closed.candidateForms and suite is not None and repo == suite.strip().lower():
        known = [entry for entry in ctx.closedChildren.get(closed.number, ()) if entry[2] == slug]
        if any(entry[0] == candidate and entry[1] == repo for entry in known):
            return MATCH
        # Finding a closed child with another identity does not exclude older or additional closed children for the
        # same slug (the census only holds a window of closed issues), so it never proves this child is new.
        return AMBIGUOUS
    return NEW


def closedUmbrellaOf(identity: Identity, row: dict) -> ClosedUmbrella:
    reason = row.get("stateReason")
    closedAt = row.get("closedAt")
    title = row.get("title")
    forms, rowChildren = candidateForms(identity)
    return ClosedUmbrella(
        number=identity.number, kind=identity.kind, key=identity.key, suite=identity.suite, version=identity.version,
        stateReason=reason if isinstance(reason, str) else None,
        closedAt=closedAt if isinstance(closedAt, str) else None,
        candidateIds=candidateIdsOf(identity), childRefs=identity.childRefs, identityReasons=identity.reasons,
        title=title if isinstance(title, str) else None, candidateForms=forms, rowChildren=rowChildren,
    )


def closedBatchRepeatOf(ctx: Context, draft: Draft) -> int | None:
    """The closed umbrella whose batch this open umbrella repeats, or None when it is (or might be) new work.

    Same suite, same version and no candidate the closed batch did not already carry. A new version, a new
    candidate, or any unreadable payload on either side is new work: suppression needs positive proof.
    """
    identity = draft.identity
    if identity.kind != "umbrella" or identity.suite is None or identity.version is None or identity.reasons:
        return None
    openIds = candidateIdsOf(identity)
    if openIds is None:
        return None
    repeats = [
        closed for closed in ctx.closedUmbrellas.values()
        if closed.kind == "umbrella" and closed.suite == identity.suite and closed.version is not None
        and closed.candidateIds is not None and not closed.identityReasons
        and compareVersions(closed.version, identity.version) == 0 and openIds <= closed.candidateIds
    ]
    return max(closed.number for closed in repeats) if repeats else None


def isIntentionalRepoint(ctx: Context, closed: ClosedUmbrella, record: NamedRecord) -> bool:
    """FD-05: recognize only the pinned historical Ruflo release and proven AgentDB repoint."""
    return (
        ctx.census.document is not None and ctx.census.document.get("repo") == REPOINT_REPO
        and closed.number == 1796 and closed.number not in ctx.drafts
        and closed.stateReason == "completed" and closed.closedAt == "2026-09-12T12:30:12Z"
        and closed.title == "[upstream] ruvnet/ruflo → v3.41.2"
        and closed.suite == "upstream-suite:ruvnet/agentdb" and closed.version == "v3.41.2"
        and closed.identityReasons == ("title-payload-suite-mismatch:ruvnet/ruflo!=ruvnet/agentdb",)
        and record.path == "registry/named/ruvnet/agentdb.md"
        and record.upstreamRepo == "ruvnet/agentdb" and record.upstreamVersion == "v3.10.0"
        and record.upstreamSourceUrl == "https://github.com/ruvnet/agentdb/releases/tag/v3.10.0"
        and record.github is not None and record.github.repo == "ruvnet/agentdb"
        and record.upstreamSyncSha256 == REPOINT_EVENT_SHA256
    )


def evaluateClosedUmbrellas(ctx: Context, repointAuthorized: bool) -> list[dict]:
    """Founder ruling #6. A closed umbrella is a completed epic: the closure is preserved and never reversed here.

    Two consequences. A repeat of that exact batch (same suite and version, no new candidate) is duplicate
    processing, so it is suppressed. A closure that leaves unfinished children, or that the registry contradicts, is a
    HIGH-PRIORITY closeout discrepancy: the manifest raises it, it is never repaired or declared complete here.
    The closed umbrella history has no age window (the census's label-scoped ``closedUmbrellas`` section). When it
    cannot be read in full, ``reconcile`` never calls this: the umbrella-dependent decisions are not evaluated.
    """
    for draft in ctx.drafts.values():
        if draft.kind == "umbrella":
            repeatOf = closedBatchRepeatOf(ctx, draft)
            if repeatOf is not None:
                ctx.closedBatchOf[draft.number] = repeatOf
    found: list[dict] = []
    openChildren = [draft for draft in ctx.drafts.values() if draft.kind == "child"]
    for number in sorted(ctx.closedUmbrellas):
        closed = ctx.closedUmbrellas[number]
        reasons: list[str] = []
        evidence: list[dict] = []
        children = sorted(
            draft.number for draft in openChildren
            if draft.identity.parent == number or draft.number in closed.childRefs
        )
        if children:
            reasons.append(f"unfinished-children:{len(children)}")
            evidence.append(ev("issue", f"#{number}", None, "closed umbrella still has open child intakes: "
                               + ", ".join(f"#{child}" for child in children[:20])))
        repoId = suiteRepo(closed.suite)
        if closed.kind == "umbrella" and closed.stateReason in (None, "completed") and closed.version and repoId \
                and not ctx.registry.unreadableNear(repoId):
            record = ctx.registry.byId(repoId)
            if record is not None and record.upstreamVersion is not None \
                    and compareVersions(closed.version, record.upstreamVersion) > 0 \
                    and mergedSyncFor(ctx, repoId, closed.version) is None \
                    and not (repointAuthorized and isIntentionalRepoint(ctx, closed, record)):
                reasons.append(f"registry-behind-closure:registry={record.upstreamVersion},umbrella={closed.version}")
                evidence.append(ev("registry", record.path, record.sha256,
                                   f"suite record carries upstream version {record.upstreamVersion}; the closed umbrella claims {closed.version} and no merged sync pull request names it"))
        if not reasons:
            continue
        for child in children:
            ctx.drafts[child].notProven.append(f"closeout-discrepancy:#{number}")
        found.append({
            "key": closed.key,
            "umbrella": number,
            "suite": repoId,
            "version": closed.version,
            "closedAt": closed.closedAt,
            "stateReason": closed.stateReason,
            "priority": PRIORITY_HIGH,
            "reasons": sorted(reasons),
            "openChildren": children,
            "evidence": sorted(evidence, key=lambda item: (item["type"], item["ref"], item["detail"])),
            "disposition": CLOSEOUT_DISPOSITION,
        })
    return found


def dependsOnClosedHistory(draft: Draft) -> bool:
    """Whether this item's disposition depends on closed umbrellas: an umbrella (it may repeat a closed batch) or a
    child that names an umbrella parent (it may belong to a repeated, or to a closed, batch)."""
    return draft.kind == "umbrella" or (draft.kind == "child" and draft.parent is not None)


def closedBatchVerdict(ctx: Context, draft: Draft) -> tuple[str | None, int | None]:
    """How this item relates to a closed batch it may repeat: ``(None, None)`` when it does not.

    An open repeat umbrella is a ``match`` itself. A child of a repeat umbrella is a ``match`` only on a full
    candidate identity, ``ambiguous`` when that identity cannot be established, and ``new`` otherwise.
    """
    if draft.kind == "umbrella":
        closedNumber = ctx.closedBatchOf.get(draft.number)
        return (MATCH, closedNumber) if closedNumber is not None else (None, None)
    if draft.kind == "child" and draft.parent is not None:
        closedNumber = ctx.closedBatchOf.get(draft.parent)
        if closedNumber is not None:
            return childVerdict(ctx, draft, ctx.closedUmbrellas[closedNumber]), closedNumber
    return None, None


def dropDisposition(ctx: Context, draft: Draft) -> None:
    """Withdraw every actionable disposition of an item: proof, rule, lock, question and transition."""
    for text in draft.questions:
        if text in ctx.questions:
            ctx.questions[text]["affected"].discard(draft.number)
    draft.questions = []
    draft.authority = AUTH_NONE
    draft.proofRule = None
    draft.ruleId = None
    draft.canonical = None
    draft.duplicateOf = None
    draft.pendingEvidence = []
    draft.forcedC = False


def holdForMissingHistory(ctx: Context, draft: Draft) -> None:
    """Fail closed: without the closed umbrella history this item could repeat a completed epic.

    It is neither dispatched, closed, accepted nor asked about: every proof, lock, question and transition is dropped,
    and it is reported not-evaluated. Runs before every other disposition so no early return can bypass it.
    """
    dropDisposition(ctx, draft)
    draft.state = STATE_NOT_EVALUATED
    draft.confidence = "low"
    draft.unknowns.append("closed-umbrella-history-not-evaluated")


def holdClosedDuplicate(ctx: Context, draft: Draft, repeatOf: int) -> None:
    """Founder ruling #6: a closed umbrella is a completed epic, so a repeat of its batch is not processed again.

    Only a closure the registry already proves under an enabled rule is left to proceed.
    """
    dropDisposition(ctx, draft)
    draft.state = STATE_HELD
    draft.notProven.append(f"closed-umbrella-duplicate:#{repeatOf}")
    draft.evidence.append(ev("issue", f"#{repeatOf}", None, "closed umbrella of the same suite and version already covers this batch"))


def provenClosable(ctx: Context, draft: Draft) -> bool:
    """An item the registry already proves closable under an enabled rule: closing it is cleanup, not reprocessing."""
    return draft.proofRule is not None and not draft.unknowns and not draft.forcedC and not ctx.closedUnavailable and ctx.policy.ruleEnabled(draft.proofRule)


# ----------------------------------------------------------------- finalize

def _normRepo(value: str | None) -> str | None:
    if not value:
        return None
    cleaned = value.strip().lower()
    if cleaned.endswith(".git"):
        cleaned = cleaned[:-4]
    return cleaned or None


def applyFounderLocks(ctx: Context, records: tuple[Mapping[str, Any], ...]) -> None:
    """Apply only the locked family dispositions, preserving bytes and unrelated questions."""
    for qid, record in decidedBindings(records).items():
        _, _, numbers, suites = BINDINGS[qid]
        resolution = str(record["resolution"])
        baseline = BASELINE_CHILDREN.get(qid)
        suitesNorm = {norm for item in suites if (norm := _normRepo(item)) is not None}
        affected = set(numbers)
        for draft in ctx.drafts.values():
            repo = _normRepo(suiteRepo(draft.suite))
            evidenceRepo = _normRepo(draft.identity.evidenceRepo)
            exactUpstream = _normRepo(draft.exact.upstreamRepo) if draft.exact else None
            exactGithub = _normRepo(draft.exact.github.repo) if draft.exact and draft.exact.github else None
            candidate = draft.identity.candidateId or ""
            # C2 covers the published contributor namespace, not unrelated similar handles.
            contributorHeld = qid == "q-2568173e" and candidate.split("/", 1)[0].strip().lower() in ("addy-osmani", "addyosmani")
            provenanceMatch = any(r in suitesNorm for r in (repo, evidenceRepo, exactUpstream, exactGithub) if r is not None)
            baselineMatch = baseline is not None and draft.number in baseline
            if draft.number in affected or provenanceMatch or contributorHeld or baselineMatch:
                affected.add(draft.number)
        # Include descendants even when their suite cannot be derived from the payload.
        changed = True
        while changed:
            previous = len(affected)
            affected.update(draft.number for draft in ctx.drafts.values() if draft.parent in affected)
            changed = len(affected) != previous
        amended = resolution == AMENDED_RESOLUTIONS.get(qid)
        for number in sorted(affected & ctx.drafts.keys()):
            draft = ctx.drafts[number]
            if draft.state == STATE_NOT_EVALUATED:
                continue
            locked = [text for text in draft.questions if questionId(text).lower() == qid]
            for text in locked:
                ctx.questions[text]["affected"].discard(number)
            draft.questions = [text for text in draft.questions if text not in locked]
            draft.evidence.append(ev("founder-decision", f"founder/steward/decisions/{record['id']}.json", None,
                                     f"Q-{qid[2:]}: {resolution}; founder authority linked in record"))
            candidateKey = (draft.identity.candidateId or "").strip().lower()
            if (
                amended
                and baseline is not None
                and draft.kind == "child"
                and baseline.get(draft.number) == candidateKey
                and draft.proofRule == RULE_A1
                and not draft.unknowns
                and not draft.questions
                and draft.authority != AUTH_C
                and "upstream:needs-info" not in labelNames(draft.row)
            ):
                # Narrowly enumerated baseline child with an exact A1 registry/source proof proceeds
                # to finalize() under the 2026-11-15 ruling; all other family items remain held.
                continue
            draft.notProven.append(f"founder-lock:{qid}:{resolution}")
            # No lock grants closure, intake or release acceptance, even if an A proof existed.
            draft.proofRule = None
            draft.ruleId = None
            draft.pendingEvidence = []
            draft.canonical = None
            draft.duplicateOf = None
            if draft.questions:
                draft.forcedC = True  # a genuinely different question is not answered by this ruling
                draft.authority = AUTH_C
                draft.state = STATE_AWAITING
            elif resolution == "technical-reconciliation-only" and number in numbers:
                if "upstream:needs-info" in labelNames(draft.row):
                    draft.forcedC = True
                    draft.authority = AUTH_NONE
                    draft.state = STATE_HELD
                    draft.notProven.append("upstream-needs-info-hold")
                else:
                    draft.forcedC = True  # preserve this bounded B classification through finalize
                    draft.authority = AUTH_B
                    draft.state = STATE_ACTIONABLE
            else:
                draft.forcedC = True
                draft.authority = AUTH_NONE
                draft.state = STATE_HELD
    ctx.questions = {text: meta for text, meta in ctx.questions.items() if meta["affected"]}


def finalize(ctx: Context, draft: Draft) -> None:
    if draft.state == STATE_NOT_EVALUATED:
        draft.authority = AUTH_NONE
        return
    inert = draft.state == STATE_HELD and draft.authority == AUTH_NONE
    if ctx.closeoutEvaluation["status"] == "not-evaluated" and dependsOnClosedHistory(draft) and not inert:
        holdForMissingHistory(ctx, draft)
        return
    # The closed-batch verdict also precedes proofs, locks and questions (founder ruling #6): an item that may repeat a
    # completed epic is not dispatched, asked about or closed on a proof until its identity against that batch is known.
    verdict, repeatOf = closedBatchVerdict(ctx, draft)
    if verdict == AMBIGUOUS and not inert:
        # The child may repeat the closed batch but its full identity cannot be established from the closed batch:
        # fail closed (not-evaluated) rather than match loosely, dispatch it or close it on a proof.
        dropDisposition(ctx, draft)
        draft.state = STATE_NOT_EVALUATED
        draft.unknowns.append(f"closed-batch-candidate-identity-ambiguous:#{repeatOf}")
        draft.confidence = "low"
        return
    if verdict == MATCH and not inert and not provenClosable(ctx, draft):
        # Founder ruling #6: a closed umbrella is a completed epic, so a repeat of its batch is not processed again.
        # Only a closure the registry already proves under an enabled rule is left to proceed.
        holdClosedDuplicate(ctx, draft, repeatOf)
        return
    if draft.forcedC:
        return
    if "upstream:needs-info" in labelNames(draft.row):
        draft.state = STATE_HELD
        draft.authority = AUTH_NONE
        draft.proofRule = None
        draft.notProven.append("upstream-needs-info-hold")
        return
    if draft.proofRule == RULE_A3 and not draft.unknowns:
        superseder = ctx.drafts[draft.canonical]
        if superseder.authority == AUTH_A:
            # A3 needs its superseder open after the pass. A superseder A-closed in this same pass
            # would leave the older umbrella superseded by a closed item, so the older one is downgraded.
            draft.notProven.append(f"superseder-closed-in-pass:#{superseder.number}")
            draft.proofRule = None
            draft.canonical = None
            draft.state = STATE_ACTIONABLE
            draft.confidence = "high"
            draft.pendingEvidence = []
        else:
            draft.evidence.extend(draft.pendingEvidence)
    if draft.proofRule is not None and not draft.unknowns:
        rule = draft.proofRule
        draft.ruleId = rule
        draft.state = RULE_STATE[rule]
        if ctx.closedUnavailable:
            # A closure proof reads closed history, which this census does not have. Nothing becomes closable.
            draft.authority = AUTH_B
            draft.ruleId = None
            draft.notProven.append("closed-history-unavailable")
            draft.confidence = "high"
        elif ctx.policy.ruleEnabled(rule):
            draft.authority = AUTH_A
            draft.confidence = "proven"
        else:
            draft.authority = AUTH_B
            draft.ruleId = None
            draft.notProven.append(f"rule-disabled:{rule}")
            draft.confidence = "high"
        if rule == RULE_A4:
            draft.duplicateOf = draft.canonical
        return
    if verdict == MATCH and not inert and not provenClosable(ctx, draft):
        # When an initially eligible proof is cleared during finalization, re-apply the duplicate hold so the item is
        # held rather than routed to Class B review.
        holdClosedDuplicate(ctx, draft, repeatOf)
        return
    if draft.kind == "child" and draft.authority == AUTH_NONE:
        draft.authority = AUTH_B
    elif draft.kind == "umbrella" and draft.authority == AUTH_NONE:
        draft.authority = AUTH_B


# ----------------------------------------------------------------- batches and questions

def batches(ctx: Context) -> list[dict]:
    bySuite: dict[str, list[str]] = {}
    unbatched: list[str] = []
    for number in sorted(ctx.drafts):
        draft = ctx.drafts[number]
        if draft.kind == "child" and draft.authority == AUTH_B:
            suite = draft.suite or ctx.closedSuite.get(draft.parent)
            if suite is None:
                unbatched.append(draft.key)
            else:
                bySuite.setdefault(suite, []).append(draft.key)
        elif draft.kind == "umbrella" and draft.authority == AUTH_B and draft.suite:
            bySuite.setdefault(draft.suite, [])
    batches = []
    for suite in sorted(bySuite):
        umbrellas = ctx.graph.suites.get(suite, ())
        classB = sorted(bySuite[suite])
        batches.append({"suite": suiteRepo(suite), "umbrella": umbrellas[-1] if umbrellas else None, "classB": classB, "size": len(classB)})
    if unbatched:
        classB = sorted(unbatched)
        batches.append({"suite": None, "umbrella": None, "classB": classB, "size": len(classB)})
    return batches


def questionList(ctx: Context) -> list[dict]:
    out = []
    for text, meta in ctx.questions.items():
        recommendation = meta["recommendation"]
        basis = meta["basis"]
        if meta["kind"] == "alias" and meta["allUrlEqual"] and meta["affected"]:
            recommendation = "same-skill"
            basis = "registry links.github equals each child evidence URL; only the contributor handle differs"
        out.append({
            "id": questionId(text),
            "question": text,
            "affected": sorted(meta["affected"]),
            "options": meta["options"],
            "recommendation": recommendation,
            "basis": basis,
        })
    return sorted(out, key=lambda item: (item["id"], item["question"]))


def itemOut(ctx: Context, draft: Draft) -> dict:
    closable = draft.state in CLOSABLE_STATES and draft.proofRule is not None
    stateReason = RULE_STATE_REASON[draft.proofRule] if closable else None
    action = "close" if closable else "keep"
    evidence = sorted(draft.evidence, key=lambda item: (item["type"], item["ref"], item["detail"]))
    return {
        "key": draft.key,
        "issue": draft.number,
        "kind": draft.kind,
        "state": draft.state,
        "parent": draft.parent,
        "canonical": draft.canonical if draft.proofRule in (RULE_A3, RULE_A4) else None,
        "authority": draft.authority,
        "ruleId": draft.ruleId,
        "evidence": evidence,
        "proposedTransition": {
            "action": action,
            "stateReason": stateReason if action == "close" else None,
            "duplicateOf": draft.duplicateOf if action == "close" and draft.proofRule == RULE_A4 else None,
        },
        "confidence": draft.confidence,
        "unknowns": sorted(set(draft.unknowns)),
        "notProven": sorted(set(draft.notProven)),
        "dependencies": sorted(draft.dependencies) if draft.kind == "umbrella" else ([draft.parent] if draft.parent is not None else []),
        "suite": suiteRepo(draft.suite),
        "questions": sorted(questionId(text) for text in set(draft.questions)),
        "snapshot": snapshot(draft.row),
        "original": original(draft.identity, draft.row),
    }


def unevaluatedDraft(identity: Identity, row: dict, reasons: list[str]) -> Draft:
    draft = Draft(identity, row)
    draft.state = STATE_NOT_EVALUATED
    draft.authority = AUTH_NONE
    draft.unknowns.extend(reasons)
    draft.confidence = "low"
    return draft


def reconcile(
    census: Census,
    registryIndex: RegistryIndex,
    policy: HygienePolicy,
    now: Any,
    workflowDisabled: Mapping[str, dict] | None = None,
    decisionRecords: tuple[Mapping[str, Any], ...] = (),
    repointRecords: tuple[Mapping[str, Any], ...] = (),
    closedHistoryUnavailable: bool = False,
) -> dict:
    """Build the reconciliation manifest. Deterministic: same inputs give the same bytes.

    ``closedHistoryUnavailable`` is for a census whose open inventory is complete and whose closed history is not
    (``census.closedOnlyIncomplete``). The open inventory is reconciled as usual with no closed rows, and no item can be
    proven closable, so every operation that needs closed history fails closed while the rest keeps its observations.
    """
    document = census.document if isinstance(census.document, dict) else None
    if document is not None:
        status = validateCensus(document, now, policy.maxCensusAgeSeconds)
    else:
        status = census.status
    fetchedAt = document.get("fetchedAt") if document is not None else None
    degraded = closedHistoryUnavailable and closedOnlyIncomplete(census)
    complete = status.status == COMPLETE or degraded

    rowsOpen = [row for row in census.openIssues() if isinstance(row.get("number"), int)] if document is not None else []
    rowsClosed = census.rows("recentlyClosed") if document is not None and not degraded else []
    ctx = Context(census, registryIndex, policy, workflowDisabled)
    ctx.closedUnavailable = degraded
    ctx.closedNumbers = {row["number"] for row in rowsClosed if isinstance(row.get("number"), int) and not row.get("isPullRequest")}
    openPulls = census.openPulls() if document is not None else []
    ctx.mergedSyncs = (
        [row for row in census.mergedPulls() if isinstance(row.get("number"), int)] if document is not None and not degraded else []
    )
    # Closed umbrella history has no age window (founder ruling #6). When that history cannot be trusted, only the
    # umbrella-dependent decisions are not evaluated; every other decision proceeds on the windowed rows as before.
    historyRows, historyReasons = census.closedUmbrellaHistory() if document is not None else (None, ())
    if document is not None and historyRows is None:
        ctx.closeoutEvaluation = {"status": "not-evaluated", "reasons": sorted(historyReasons)}
    historyClosed = list(historyRows or [])
    ctx.graph = buildGraph(rowsOpen, rowsClosed + historyClosed, openPulls)
    for row in rowsClosed:
        if isinstance(row.get("number"), int) and not row.get("isPullRequest"):
            closed = classify(row)
            if closed.kind == "umbrella" and closed.suite and closed.suite != SUITE_PREFIX + "unknown":
                ctx.closedSuite[closed.number] = closed.suite
    if historyRows is not None:
        for row in historyClosed + [row for row in rowsClosed if isinstance(row.get("number"), int) and not row.get("isPullRequest")]:
            closed = classify(row)
            if closed.kind in ("umbrella", "bootstrap") and closed.number not in ctx.closedUmbrellas:
                ctx.closedUmbrellas[closed.number] = closedUmbrellaOf(closed, row)
        for row in rowsClosed:
            if isinstance(row.get("number"), int) and not row.get("isPullRequest"):
                child = classify(row)
                if child.kind == "child" and child.parent in ctx.closedUmbrellas and child.candidateId \
                        and child.evidenceRepo and child.slug:
                    ctx.closedChildren.setdefault(child.parent, []).append(
                        (child.candidateId.strip().lower(), child.evidenceRepo.strip().lower(), child.slug.strip().lower()))

    rowByNumber = {row["number"]: row for row in rowsOpen}
    discrepancies: list[dict] = []
    if not complete:
        reasons = [f"census:{status.status}"] + list(status.reasons)
        ctx.drafts = {
            number: unevaluatedDraft(identity, rowByNumber.get(number, {}), reasons)
            for number, identity in ctx.graph.items.items()
        }
    else:
        ctx.drafts = {number: Draft(identity, rowByNumber.get(number, {})) for number, identity in ctx.graph.items.items()}
        for number in sorted(ctx.drafts):
            draft = ctx.drafts[number]
            if draft.kind == "child":
                evaluateChild(ctx, draft)
            elif draft.kind == "bootstrap":
                evaluateBootstrap(ctx, draft)
            elif draft.kind == "botreport":
                evaluateBot(ctx, draft)
        resolveDuplicates(ctx)
        for number in sorted(ctx.drafts):
            draft = ctx.drafts[number]
            if draft.kind == "umbrella":
                evaluateUmbrella(ctx, draft)
        discrepancies = evaluateClosedUmbrellas(ctx, repointAuthorized=not degraded and repointDecided(repointRecords))
        applyFounderLocks(ctx, decisionRecords)
        # A3 reads its superseder's final authority, so superseded umbrellas are finalized after all others.
        for number in sorted(ctx.drafts):
            if ctx.drafts[number].proofRule != RULE_A3:
                finalize(ctx, ctx.drafts[number])
        for number in sorted(ctx.drafts):
            if ctx.drafts[number].proofRule == RULE_A3:
                finalize(ctx, ctx.drafts[number])

    ctx.questions = {text: meta for text, meta in ctx.questions.items() if meta["affected"]}
    items = [itemOut(ctx, ctx.drafts[number]) for number in sorted(ctx.drafts)]
    unknownCoverage = [f"census:{status.status}"] + list(status.reasons) if not complete else []
    unknownCoverage += [f"registry-unreadable:{entry.path}:{entry.reason}" for entry in registryIndex.unreadable]
    counts = {"A": 0, "B": 0, "C": 0}
    for item in items:
        if item["authority"] in counts:
            counts[item["authority"]] += 1
    kinds = [item["kind"] for item in items]
    stats = {
        "openIssues": len(rowsOpen),
        "botOpen": kinds.count("botreport"),
        "upstreamChildOpen": kinds.count("child"),
        "umbrellaOpen": kinds.count("umbrella"),
        "bootstrapOpen": kinds.count("bootstrap"),
        "classA": counts["A"],
        "classB": counts["B"],
        "classC": counts["C"],
        "untracked": kinds.count("untracked"),
        "notEvaluated": sum(1 for item in items if item["state"] == STATE_NOT_EVALUATED),
        "closeoutDiscrepancies": len(discrepancies),
    }
    manifest: dict[str, Any] = {
        "schemaVersion": SCHEMA_VERSION,
        "censusFetchedAt": fetchedAt,
        "censusStatus": status.status,
        "coverage": {
            "known": ["botreport", "bootstrap", "child", "umbrella", "untracked"] if complete else [],
            "unknown": sorted(set(unknownCoverage)),
            "notEvaluated": sorted(item["issue"] for item in items if item["state"] == STATE_NOT_EVALUATED),
        },
        "policy": {
            "enabledRules": list(policy.enabledRules),
            "writesEnabled": policy.writesEnabled,
            "maxClosuresPerRun": policy.maxClosuresPerRun,
            "a5Disabled": list(policy.a5Disabled),
        },
        "stats": stats,
        "items": items,
        "batches": batches(ctx) if complete else [],
        "founderQuestions": questionList(ctx) if complete else [],
        "closeoutDiscrepancies": discrepancies,
        "closeoutEvaluation": dict(ctx.closeoutEvaluation) if complete else {"status": "not-evaluated", "reasons": [f"census:{status.status}"]},
    }
    if degraded:
        manifest["closedHistory"] = "unavailable"  # only present when true, so a normal manifest is byte-identical
    manifest["manifestSha256"] = manifestDigest(manifest)
    return manifest


__all__ = [
    "AUTH_A",
    "AUTH_B",
    "AUTH_C",
    "CLOSABLE_STATES",
    "CLOSEOUT_BASIS",
    "CLOSEOUT_OPTIONS",
    "CLOSEOUT_RECOMMENDATION",
    "PRIORITY_HIGH",
    "RULE_A1",
    "RULE_A2",
    "RULE_A3",
    "RULE_A4",
    "RULE_A5",
    "SCHEMA_VERSION",
    "WORKFLOW_DIR",
    "manifestDigest",
    "questionId",
    "reconcile",
    "syncTokens",
    "workflowProbesFor",
    "workflowRunnables",
]
