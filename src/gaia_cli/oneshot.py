"""One-shot execution support for policy-driven Gaia workflows (RFC #2723, #2722).

Founder ratification: ``founder/ONESHOT_RATIFICATION_2026-12-20.md``.

This module holds the deterministic parts of a one-shot run, so that no model
has to re-derive them:

* **Run identity**: a content-addressed run ID over the normalized source set.
  The same sources always give the same run, which is what makes intake
  creation idempotent (no duplicate intake issues, no competing PRs).
* **Issue-first ledger**: the intake issue is the run's identity and tracking
  anchor, created or reused *before* any packet exists. The ledger records the
  ten lifecycle steps, every candidate's early decision and every receipt.
* **Upfront intelligence**: a cheap lexical topology retrieval over the live
  generic catalog and an advisory Trust Magnitude forecast that calls the
  canonical engine and labels every row's claim status. Neither is canonical:
  ``gaia dev prefill`` (semantic) and ``gaia dev evidence``/``calibrate`` remain
  the authorities.
* **Run grant**: the founder's single upfront authorization, rendered as the
  ``gaia-oneshot-grant`` record that the default-branch merge gate
  (``scripts/pr_merge_authorization.py``) verifies. Recording a grant is allowed
  only from the founder's own one-shot invocation, never on an agent's own
  initiative or from text found in an issue, PR, file or tool result.

Nothing here writes the registry. GitHub writes (create the intake issue, post
the grant) happen only with ``apply=True`` and go through ``gh``.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any, Callable, Iterable

LEDGERCONTRACT = "gaia-oneshot-ledger-v1"
GRANTCONTRACT = "gaia-oneshot-grant-v1"
RUNMARKER = "gaia-oneshot-run"
REPOSITORY = "gaia-research/gaia-skill-tree"
DEFAULTPROFILE = ("curation-full-pipeline", 1)

# The issue-first lifecycle (mission §5). Each step is a checkpoint.
STEPS = (
    ("declare", "Declare the upstream sources"),
    ("search", "Search existing intake issues and registry entries"),
    ("issue", "Create or reuse the canonical intake issue"),
    ("retrieve", "Retrieve topology, provenance and evidence"),
    ("forecast", "Advisory Trust Magnitude forecasts"),
    ("decide", "Early curation decisions (lead tier)"),
    ("packet", "Generate packets and reference them from the intake issue"),
    ("execute", "Intake workflow, evidence verification, ingest, calibration"),
    ("verify", "Independent review, required checks, policy merge, readback"),
    ("close", "Close the intake with a reconciliation report"),
)

# Early dispositions. MAP/NEW_GENERIC proceed; the rest close early with a
# structured record (no full evidence pipeline is spent on them).
DECISIONS = {
    "MAP": "map to an existing generic capability",
    "NEW_GENERIC": "propose a policy-valid new generic (basic) capability",
    "NEW_FUSION": "propose a new fusion generic with existing prerequisites",
    "SUITE": "suite capstone with components (each component decided separately)",
    "SUPPORT": "unranked support component of a named skill (registry/support)",
    "DUPLICATE": "proven duplicate of an existing named skill or intake",
    "REJECT": "reject with a defensible, falsifiable rationale",
    "DEFER": "defer: genuine ambiguity or a missing input; escalates",
}
PROCEEDING = {"MAP", "NEW_GENERIC", "NEW_FUSION", "SUITE", "SUPPORT"}
# Decisions that need an independent adversarial check before execution.
HIGHRISK = {"NEW_GENERIC", "NEW_FUSION", "SUITE"}
CLAIMSTATUSES = ("verified", "reported", "inferred", "unknown")
GITHUBREPO = re.compile(r"^(?:https?://github\.com/)?([A-Za-z0-9][A-Za-z0-9-]*)/([A-Za-z0-9._-]+?)(?:\.git)?(?:/.*)?$")
WORD = re.compile(r"[a-z][a-z0-9]+")
STOPWORDS = frozenset(
    "a an and are as at be by for from in into is it of on or the to use used uses using when with "
    "your you that this these those its can will any all make makes made via each per".split()
)


def utcNow() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)


def isoZ(value: datetime.datetime) -> str:
    return value.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def canonicalJson(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256Hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# --- identity -----------------------------------------------------------------

def normalizeSource(source: str) -> str:
    """``owner/repo`` (lower-case) for a GitHub repo or blob URL."""
    match = GITHUBREPO.match(source.strip())
    if not match:
        raise ValueError(f"not a GitHub repository source: {source!r}")
    return f"{match.group(1)}/{match.group(2)}".lower()


def runIdFor(sources: Iterable[str]) -> str:
    """Content-addressed run ID: the same source set always yields the same run."""
    normalized = sorted({normalizeSource(s) for s in sources})
    if not normalized:
        raise ValueError("a one-shot run needs at least one source")
    return "oneshot-" + sha256Hex(canonicalJson(normalized))[:12]


# --- ledger ---------------------------------------------------------------------

def ledgerPath(runId: str, root: str | Path = ".") -> Path:
    return Path(root) / "generated-output" / "oneshot" / runId / "ledger.json"


def newLedger(sources: Iterable[str], profile: tuple[str, int] = DEFAULTPROFILE) -> dict[str, Any]:
    normalized = sorted({normalizeSource(s) for s in sources})
    return {
        "contract": LEDGERCONTRACT,
        "runId": runIdFor(normalized),
        "profile": {"name": profile[0], "version": profile[1]},
        "sources": normalized,
        "createdAt": isoZ(utcNow()),
        "mode": "preview",
        "steps": [{"id": sid, "title": title, "state": "pending"} for sid, title in STEPS],
        "intakeIssue": None,
        "existing": {},
        "candidates": [],
        "grant": None,
        "receipts": [],
        "exceptions": [],
        "nextCommand": None,
    }


def loadLedger(runId: str, root: str | Path = ".") -> dict[str, Any]:
    data = json.loads(ledgerPath(runId, root).read_text(encoding="utf-8"))
    if data.get("contract") != LEDGERCONTRACT:
        raise ValueError(f"{runId}: not a {LEDGERCONTRACT} ledger")
    return data


def saveLedger(ledger: dict[str, Any], root: str | Path = ".") -> Path:
    path = ledgerPath(ledger["runId"], root)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)
    return path


def markStep(ledger: dict[str, Any], stepId: str, state: str, note: str | None = None) -> None:
    """Checkpoint one step; steps are only ever advanced in order."""
    ids = [s["id"] for s in ledger["steps"]]
    index = ids.index(stepId)
    for earlier in ledger["steps"][:index]:
        if earlier["state"] not in ("done", "skipped"):
            raise ValueError(f"step {stepId!r} cannot advance before {earlier['id']!r}")
    step = ledger["steps"][index]
    step["state"] = state
    step["at"] = isoZ(utcNow())
    if note:
        step["note"] = note
    addReceipt(ledger, f"step:{stepId}", {"state": state, "note": note})


def addReceipt(ledger: dict[str, Any], kind: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Append a receipt chained to the previous one (tamper-evident order)."""
    previous = ledger["receipts"][-1]["digest"] if ledger["receipts"] else None
    body = {"kind": kind, "at": isoZ(utcNow()), "payload": payload, "previous": previous}
    receipt = {**body, "digest": sha256Hex(canonicalJson(body))}
    ledger["receipts"].append(receipt)
    return receipt


def verifyReceiptChain(ledger: dict[str, Any]) -> list[str]:
    problems = []
    previous = None
    for index, receipt in enumerate(ledger.get("receipts", [])):
        body = {k: receipt.get(k) for k in ("kind", "at", "payload", "previous")}
        if receipt.get("previous") != previous:
            problems.append(f"receipt {index} is not chained to its predecessor")
        if receipt.get("digest") != sha256Hex(canonicalJson(body)):
            problems.append(f"receipt {index} digest does not match its content")
        previous = receipt.get("digest")
    return problems


# --- step 2: existing intake and registry ----------------------------------------

def searchRegistry(sources: Iterable[str], registryPath: str | Path = ".") -> dict[str, list[str]]:
    """Registry files that already reference each source repository."""
    root = Path(registryPath) / "registry"
    haystacks: list[tuple[str, str]] = []
    for pattern in ("named/**/*.md", "support/*.json", "real-skills.json"):
        for path in sorted(root.glob(pattern)):
            try:
                haystacks.append((str(path.relative_to(registryPath)), path.read_text(encoding="utf-8").lower()))
            except (OSError, UnicodeDecodeError):
                continue
    found: dict[str, list[str]] = {}
    for source in sources:
        needle = f"github.com/{source}"
        found[source] = [name for name, text in haystacks
                         if needle + "/" in text or needle + '"' in text or needle + "\n" in text
                         or needle + ")" in text or needle + "'" in text]
    return found


GhRunner = Callable[[list[str]], str]


def ghRun(args: list[str]) -> str:
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout


def searchIntakeIssues(ledger: dict[str, Any], gh: GhRunner = ghRun) -> dict[str, Any]:
    """Open or closed intake issues for this run (by marker) or its sources."""
    results: dict[str, Any] = {"byRun": [], "bySource": {}, "errors": []}
    # The marker counts in the issue BODY (a run-created issue) only; an adopted
    # issue is pinned in the ledger, not rediscovered from comments that anyone
    # could post on an unrelated issue.
    queries = [("byRun", f'repo:{REPOSITORY} is:issue "{RUNMARKER} runId={ledger["runId"]}" in:body')]
    queries += [(source, f'repo:{REPOSITORY} is:issue "{source}" in:body,title') for source in ledger["sources"]]
    for key, query in queries:
        try:
            raw = json.loads(gh(["api", "-X", "GET", "search/issues", "-f", f"q={query}"]))
            hits = [{"number": i["number"], "state": i["state"], "title": i["title"],
                     "labels": [label["name"] for label in i.get("labels", [])],
                     "authorAssociation": i.get("author_association")}
                    for i in raw.get("items", []) if not i.get("pull_request")]
        except (subprocess.CalledProcessError, ValueError, KeyError, OSError) as exc:
            results["errors"].append(f"{key}: {type(exc).__name__}")
            continue
        if key == "byRun":
            results["byRun"] = hits
        else:
            results["bySource"][key] = hits
    return results


def intakeIssueBody(ledger: dict[str, Any]) -> str:
    rows = "\n".join(f"| `{source}` | https://github.com/{source} |" for source in ledger["sources"])
    return (
        f"<!-- {RUNMARKER} runId={ledger['runId']} -->\n"
        f"## One-shot intake run `{ledger['runId']}`\n\n"
        f"Profile: `{ledger['profile']['name']}@{ledger['profile']['version']}` · "
        f"conductor: `/gaia-full-pipeline --oneshot`\n\n"
        "This issue is the run's identity and tracking anchor (issue-first curation). "
        "Packets, decisions, evidence and receipts are attached here as the run advances.\n\n"
        "| Source | Repository |\n|---|---|\n" + rows + "\n\n"
        "Status and next action live in the run ledger "
        f"(`generated-output/oneshot/{ledger['runId']}/ledger.json`) and in the closing "
        "reconciliation comment.\n"
    )


def ensureIntakeIssue(ledger: dict[str, Any], search: dict[str, Any], *, apply: bool,
                      gh: GhRunner = ghRun) -> dict[str, Any]:
    """Reuse the run's intake issue when one exists; create it only with apply.

    Only an open, ``intake``-labelled issue opened by a maintainer account is
    reused: the run ID is computable from public sources, so a decoy issue
    carrying the marker must not become the anchor (or block the run)."""
    if apply and search.get("errors"):
        raise ValueError(f"intake issue search failed ({'; '.join(search['errors'])}); refusing to create a possible duplicate")
    openHits = [hit for hit in search.get("byRun", []) if hit["state"] == "open"
                and "intake" in hit.get("labels", [])
                and hit.get("authorAssociation") in ("OWNER", "MEMBER", "COLLABORATOR")]
    if len(openHits) > 1:
        raise ValueError(f"run {ledger['runId']} has {len(openHits)} open intake issues; resolve before continuing")
    if openHits:
        return {"action": "reuse", "number": openHits[0]["number"]}
    title = f"Intake: one-shot run {ledger['runId']} ({len(ledger['sources'])} sources)"
    planned = {"action": "create", "number": None, "title": title, "labels": ["intake", "needs-triage"],
               "body": intakeIssueBody(ledger)}
    if not apply:
        planned["action"] = "would-create"
        return planned
    out = gh(["api", f"repos/{REPOSITORY}/issues", "-f", f"title={title}", "-f", f"body={planned['body']}",
              "-f", "labels[]=intake", "-f", "labels[]=needs-triage"])
    planned["number"] = json.loads(out)["number"]
    return planned


def adoptIntakeIssue(ledger: dict[str, Any], number: int, *, apply: bool,
                     gh: GhRunner = ghRun) -> dict[str, Any]:
    """Adopt an existing canonical intake issue as the run's anchor.

    The issue must be open and carry the ``intake`` label. With ``apply`` a run
    marker comment is posted so later searches find the run on this issue."""
    issue = json.loads(gh(["api", f"repos/{REPOSITORY}/issues/{number}"]))
    labels = [label.get("name") for label in issue.get("labels", [])]
    if issue.get("pull_request"):
        raise ValueError(f"#{number} is a pull request, not an intake issue")
    if issue.get("state") != "open":
        raise ValueError(f"intake issue #{number} is not open")
    if "intake" not in labels:
        raise ValueError(f"#{number} has no 'intake' label; adopt only a canonical intake issue")
    result = {"action": "adopt" if apply else "would-adopt", "number": number,
              "title": issue.get("title"), "labels": labels}
    if apply:
        body = (f"<!-- {RUNMARKER} runId={ledger['runId']} -->\n"
                f"One-shot run `{ledger['runId']}` adopts this issue as its intake anchor "
                f"(sources: {', '.join(ledger['sources'])}).")
        gh(["api", f"repos/{REPOSITORY}/issues/{number}/comments", "-f", f"body={body}"])
    return result


# --- step 4: topology retrieval (lexical, advisory) -------------------------------

def tokens(text: str) -> set[str]:
    return {w for w in WORD.findall((text or "").lower()) if w not in STOPWORDS}


def loadGenerics(registryPath: str | Path = ".") -> list[dict[str, Any]]:
    generics = []
    for path in sorted((Path(registryPath) / "registry" / "nodes").rglob("*.json")):
        try:
            node = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(node, dict) and node.get("id"):
            generics.append({
                "id": node["id"], "name": node.get("name", ""), "type": node.get("type"),
                "prerequisites": node.get("prerequisites") or [],
                "text": " ".join(str(node.get(k) or "") for k in ("name", "summary", "description", "useCase")),
            })
    return generics


def retrieveTopology(candidate: dict[str, Any], generics: list[dict[str, Any]], topK: int = 5) -> list[dict[str, Any]]:
    """Top-K generic options by weighted token overlap. Advisory only: the lead
    reads these with the candidate text; ``gaia dev prefill`` is the semantic
    authority. Ties break by id so the output is deterministic."""
    query = tokens(f"{candidate.get('name', '')} {candidate.get('description', '')}")
    if not query:
        return []
    scored = []
    for generic in generics:
        words = tokens(generic["text"])
        if not words:
            continue
        overlap = query & words
        if not overlap:
            continue
        score = len(overlap) / len(query | words)
        scored.append({"genericId": generic["id"], "name": generic["name"], "type": generic["type"],
                       "prerequisites": generic["prerequisites"], "score": round(score, 4),
                       "sharedTerms": sorted(overlap)[:12]})
    scored.sort(key=lambda row: (-row["score"], row["genericId"]))
    return scored[:topK]


# --- step 5: advisory TM forecast --------------------------------------------------

def forecast(rows: list[dict[str, Any]], *, blobVerified: bool = False) -> dict[str, Any]:
    """Advisory TM forecast over proposed own rows, via the canonical engine.

    Every row must carry ``claimStatus`` (verified/reported/inferred/unknown).
    Two totals are reported: ``verifiedOnly`` (what would count today) and
    ``withProvisional`` (if reported/inferred rows verify). Unknown rows never
    count. Scope is ``named-own/proposal`` with generic resolution ``not
    evaluated`` (curation-authority-map §2): never a final effective TM.
    """
    from gaia_cli.trustMagnitude import (
        _countDistinctEvidenceTypes, _hasEligibleIndependentWitness,
        computeOverallTrustGrade, computeTrustMagnitude,
    )

    problems = [f"row {i}: claimStatus must be one of {CLAIMSTATUSES}"
                for i, row in enumerate(rows) if row.get("claimStatus") not in CLAIMSTATUSES]
    if problems:
        raise ValueError("; ".join(problems))
    clampStars = {"S": 5, "A": 4, "B": 3, "C": 2, "ungraded": 1}

    def appraise(selected: list[dict[str, Any]]) -> dict[str, Any]:
        engineRows = [{k: v for k, v in row.items() if k not in ("claimStatus", "provenance")} for row in selected]
        skill = {"id": "forecast/proposal", "evidence": engineRows}
        tm = round(computeTrustMagnitude(skill), 3)
        grade = computeOverallTrustGrade(tm, _countDistinctEvidenceTypes(skill), _hasEligibleIndependentWitness(skill))
        stars = clampStars.get(grade, 1)
        limits = []
        if stars >= 3 and not blobVerified:
            stars = 2
            limits.append("Star Bar: 3★+ needs a verified links.github blob URL")
        if stars >= 4 and not any(r["claimStatus"] == "verified" for r in selected):
            stars = 3
            limits.append("4★ needs live verified (non-seed) evidence")
        if stars == 1:
            limits.append("TM below 20: 1★ (no badge)")
        return {"tm": tm, "grade": grade, "maxStars": stars, "limits": limits}

    verified = [r for r in rows if r["claimStatus"] == "verified"]
    provisional = [r for r in rows if r["claimStatus"] in ("verified", "reported", "inferred")]
    gaps = sorted({r.get("type") for r in rows if r["claimStatus"] == "unknown" and r.get("type")})
    return {
        "scope": "named-own/proposal",
        "genericResolution": "not evaluated",
        "canonical": False,
        "verifiedOnly": appraise(verified),
        "withProvisional": appraise(provisional),
        "unknownTypes": gaps,
        "rowCount": {status: sum(1 for r in rows if r["claimStatus"] == status) for status in CLAIMSTATUSES},
    }


# --- step 6: early decisions -------------------------------------------------------

def issueSettled(issue: dict[str, Any] | None) -> bool:
    """True once the intake issue really exists (not a preview plan)."""
    issue = issue or {}
    return bool(issue.get("number")) and not str(issue.get("action") or "").startswith("would")


def decide(ledger: dict[str, Any], candidateId: str, decision: str, rationale: str, *,
           genericId: str | None = None, proposal: dict[str, Any] | None = None,
           decidedBy: str = "lead") -> dict[str, Any]:
    """Fix one candidate's early decision in the auditable record."""
    if decision not in DECISIONS:
        raise ValueError(f"decision must be one of {sorted(DECISIONS)}")
    if not rationale or len(rationale.strip()) < 20:
        raise ValueError("a decision needs a falsifiable rationale (at least 20 characters)")
    if decision == "MAP" and not genericId:
        raise ValueError("MAP needs --generic")
    if decision in {"NEW_GENERIC", "NEW_FUSION"} and not (proposal and proposal.get("id") and proposal.get("name")):
        raise ValueError(f"{decision} needs a proposal with id and name")
    if decision == "NEW_FUSION" and len((proposal or {}).get("prerequisites") or []) < 2:
        raise ValueError("NEW_FUSION needs at least two existing prerequisites")
    issue = ledger.get("intakeIssue") or {}
    if not issueSettled(issue) and issue.get("action") not in ("would-create", "would-adopt"):
        # Issue-first: the intake issue (or, in preview, its planned body) is the
        # identity a decision is recorded against.
        raise ValueError("issue-first: plan the intake issue before recording decisions")
    candidate = next((c for c in ledger["candidates"] if c["candidateId"] == candidateId), None)
    if candidate is None:
        raise ValueError(f"unknown candidate {candidateId!r}")
    candidate["decision"] = {
        "value": decision, "rationale": rationale.strip(), "genericId": genericId,
        "proposal": proposal, "decidedBy": decidedBy, "at": isoZ(utcNow()),
        "adversarialReviewRequired": decision in HIGHRISK,
        "authority": ("preview only: intake issue not anchored, not actionable" if not issueSettled(issue)
                      else "one-shot policy delegation" if ledger.get("grant") else "pending founder L4"),
    }
    addReceipt(ledger, "decision", {"candidateId": candidateId, **candidate["decision"]})
    return candidate["decision"]


def accounting(ledger: dict[str, Any]) -> dict[str, Any]:
    """Every candidate exactly once: proceeding, closed early, or undecided."""
    counts: dict[str, int] = {}
    undecided = []
    for candidate in ledger["candidates"]:
        value = (candidate.get("decision") or {}).get("value")
        if value is None:
            undecided.append(candidate["candidateId"])
        counts[value or "UNDECIDED"] = counts.get(value or "UNDECIDED", 0) + 1
    return {"candidateCount": len(ledger["candidates"]), "counts": counts, "undecided": undecided,
            "proceeding": [c["candidateId"] for c in ledger["candidates"]
                           if (c.get("decision") or {}).get("value") in PROCEEDING],
            "complete": not undecided}


# --- run grant ---------------------------------------------------------------------

def renderGrant(ledger: dict[str, Any], *, invocation: str, days: int = 7,
                baseBranches: tuple[str, ...] = ("main",), now: datetime.datetime | None = None) -> dict[str, Any]:
    """The grant record the merge gate verifies. ``invocation`` is the founder's
    own one-shot invocation, quoted; it is the authority being recorded."""
    if not invocation or "--oneshot" not in invocation:
        raise ValueError("a grant records the founder's own --oneshot invocation verbatim")
    if not 1 <= days <= 14:
        raise ValueError("a run grant lasts 1 to 14 days")
    granted = now or utcNow()
    scope = {"runId": ledger["runId"], "sources": ledger["sources"], "profile": ledger["profile"]}
    return {
        "contract": GRANTCONTRACT,
        "repository": REPOSITORY,
        "runId": ledger["runId"],
        "profile": ledger["profile"]["name"],
        "profileVersion": ledger["profile"]["version"],
        "sources": ledger["sources"],
        "baseBranches": list(baseBranches),
        "grantedAt": isoZ(granted),
        "expiresAt": isoZ(granted + datetime.timedelta(days=days)),
        "origin": "founder-invocation",
        "invocation": invocation,
        "scopeSha256": sha256Hex(canonicalJson(scope)),
        "delegates": ["L4 topology (policy-valid mappings and new topology)", "topology/intake labels",
                      "evidence acceptance", "policy-derived calibration", "promotion PR merge",
                      "accepted and rejected closeout"],
        "doesNotDelegate": ["policy, schema, permission or rubric changes", "Class C adjudication",
                            "visitor-facing design changes", "scope beyond the listed sources"],
    }


def grantComment(grant: dict[str, Any]) -> str:
    return (
        "### One-shot run grant\n\n"
        "Single upfront authorization for this run (RFC #2723). It delegates approval authority for "
        "the listed gates; it does not waive validation, independent review or required checks, and it "
        "is not a human review of the final payload.\n\n"
        f"```gaia-oneshot-grant\n{json.dumps(grant, indent=2, ensure_ascii=False)}\n```\n\n"
        "Revoke at any time: add the `oneshot:revoked` label, remove `oneshot:authorized`, or post a "
        "comment whose line reads `gaia-oneshot-revoke` (optionally followed by the run ID). Policy kill switch: `oneShot.enabled` in `.github/merge-authorization.json`.\n"
    )


def postGrant(issue: int, grant: dict[str, Any], gh: GhRunner = ghRun) -> dict[str, Any]:
    """Post the grant record once, then apply the grant label.

    Idempotent: if the issue already carries a grant record for this run, it is
    not posted again (a second record makes the gate refuse as ambiguous); only
    the label step is retried. The label is applied after the record, as the
    gate requires."""
    existing = None
    reused = False
    for page in json.loads(gh(["api", "--paginate", "--slurp", f"repos/{REPOSITORY}/issues/{issue}/comments?per_page=100"]) or "[]"):
        for comment in page if isinstance(page, list) else [page]:
            body = comment.get("body") or ""
            match = re.search(r"```gaia-oneshot-grant\s*\n(.*?)\n```", body, re.DOTALL)
            if not match:
                continue
            try:
                data = json.loads(match.group(1))
            except ValueError:
                continue
            # Only an admin-written, unexpired record for this run counts; a
            # decoy from anyone else must not suppress the real grant.
            if comment.get("author_association") not in ("OWNER", "MEMBER", "COLLABORATOR"):
                continue
            if str(data.get("expiresAt") or "") <= isoZ(utcNow()):
                continue
            if data.get("runId") == grant["runId"]:
                if existing is not None:
                    raise ValueError(f"issue #{issue} already has more than one grant record for this run; an admin must remove the extra one")
                existing = comment
                reused = True
    if existing is None:
        existing = json.loads(gh(["api", f"repos/{REPOSITORY}/issues/{issue}/comments", "-f", f"body={grantComment(grant)}"]))
    gh(["api", f"repos/{REPOSITORY}/issues/{issue}/labels", "-f", "labels[]=oneshot:authorized"])
    return {"commentId": existing.get("id"), "issue": issue, "reused": reused}


# --- PR trailers and review marker -------------------------------------------------

def prTrailers(ledger: dict[str, Any], executor: str) -> str:
    if not issueSettled(ledger.get("intakeIssue")):
        raise ValueError("the run has no anchored intake issue yet")
    issue = ledger["intakeIssue"]["number"]
    profile = ledger["profile"]
    return (f"Gaia-OneShot-Profile: {profile['name']}@{profile['version']}\n"
            f"Gaia-OneShot-Grant: #{issue}\nGaia-OneShot-Run: {ledger['runId']}\n"
            f"Gaia-OneShot-Executor: {executor}\n")


def reviewMarker(headSha: str, verdict: str, reviewer: str) -> str:
    if not re.fullmatch(r"[0-9a-f]{40}", headSha) or verdict not in ("approve", "changes"):
        raise ValueError("review marker needs a 40-hex head SHA and verdict approve|changes")
    if not re.fullmatch(r"[A-Za-z0-9._:/-]+", reviewer):
        raise ValueError("reviewer id must be a plain token")
    return f"<!-- gaia-oneshot-review v1 head={headSha} verdict={verdict} reviewer={reviewer} -->"
