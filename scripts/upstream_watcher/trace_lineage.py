"""
scripts.upstream_watcher.trace_lineage: Jev as a lineage tie-breaker for the upstream trace (F9). Advisory only.

Jev sees only the bounded state sent here (12,000 UTF-8 bytes at most, checked against the client's own limit). It
cannot read the repository and cannot verify anything, so its authority is asymmetric:

- it can only **lower** autonomy: a confident disagreement with a proven rename or move drops the row to ``hold``;
- it never raises a hold, never chooses a freeze, and never names a successor outside the deterministic candidates;
- below the 0.75 threshold, on ``uncertain``, offline (``dry_run``) or with the budget spent, the row gets a
  worker-luna handoff packet instead (``worker-luna-high`` for lineage, ``worker-luna-xhigh`` for cross-repo
  attribution) and no advisory is recorded.

Offline is the default. The client (``gaia_cli.jev.JevClient``) owns the budget reservation, the response cache and
the fallback; this module never makes a network call of its own.
"""

from __future__ import annotations

import json
from typing import Any

from gaia_cli.jev import MAX_REQUEST_BYTES, PINNED_MODEL
from scripts.upstream_watcher.trace_classify import AUTO, settle

THRESHOLD = 0.75
LINEAGE_CHOICES = {
    "same_skill_moved_or_renamed": "The removed or moved skill continues as the candidate under a new path or name.",
    "replaced_by_candidate": "A different skill replaces it; the candidate does the job, but it is not the same skill.",
    "retired_no_successor": "The skill was retired and nothing continues it.",
    "merged_or_split": "Its behaviour was merged into, or split across, other skills.",
    "uncertain": "The state does not support a lineage decision.",
}
LINEAGE_CLASSES = frozenset({"removed", "removed-replaced", "cross-repo-move", "ref-missing"})
RENAME_CLASSES = frozenset({"path-moved", "skill-renamed", "repo-transferred"})
LIMITS = {"description": 400, "message": 500, "changeset": 1200, "candidateDescription": 300, "candidates": 5}


def requestBytes(state: Any, questions: dict) -> int:
    payload = {"model": PINNED_MODEL, "state": state, "questions": questions}
    return len(json.dumps(payload, separators=(",", ":"), allow_nan=False).encode("utf-8"))


def clipLines(lines: list[str], budget: int) -> list[str]:
    out, used = [], 0
    for line in lines:
        if used >= budget:
            break
        piece = line[: budget - used]
        out.append(piece)
        used += len(piece)
    return out


def eligible(row: dict) -> bool:
    """Lineage-eligible: a removal-family row below proven, or an auto-proposed rename the Lead may want checked."""
    if row.get("frozen"):
        return False
    if row["class"] in LINEAGE_CLASSES and row.get("tier") != "proven":
        return True
    return row["class"] in RENAME_CLASSES and row.get("autonomy") == AUTO


def lineageSource(row: dict) -> dict:
    """The lineage inputs of a row; built from the row's own evidence when the classifier recorded none."""
    if row.get("lineage"):
        return row["lineage"]
    observed = row.get("observed") or {}
    first = next((e for e in row.get("evidence") or [] if e.get("kind") == "G3"), None)
    candidates = [{"path": observed["path"], "name": observed.get("upstreamName") or ""}] if observed.get("path") else []
    candidates += [{"path": c.get("path"), "name": c.get("name") or ""} for c in row.get("candidates") or [] if c.get("path")]
    return {
        "oldPath": (row.get("link") or {}).get("path"),
        "oldName": row["skillId"].split("/", 1)[-1],
        "oldDescription": "",
        "removalCommit": {"sha": (first or {}).get("sha") or "", "message": (first or {}).get("detail") or ""} if first else None,
        "changesetLines": [],
        "candidates": candidates,
    }


def lineage_packet(row: dict) -> tuple[dict, dict]:
    """The Jev state and questions for one row, truncated until the request fits 12,000 UTF-8 bytes."""
    source = lineageSource(row)
    seen, candidates = set(), []
    for item in source.get("candidates") or []:
        path = item.get("path")
        if path and path not in seen:
            seen.add(path)
            candidates.append({
                "path": path,
                "name": str(item.get("name") or "")[:120],
                "description": str(item.get("description") or "")[: LIMITS["candidateDescription"]],
                "addedInSameCommit": bool(item.get("addedInSameCommit")),
                "daysAfterRemoval": item.get("daysAfterRemoval"),
            })
    candidates = candidates[: LIMITS["candidates"]]
    commit = source.get("removalCommit")
    state = {
        "skillId": row["skillId"],
        "deterministicClass": row["class"],
        "oldPath": source.get("oldPath"),
        "oldName": source.get("oldName"),
        "oldDescription": str(source.get("oldDescription") or "")[: LIMITS["description"]],
        "removalCommit": {"sha": commit.get("sha", ""), "message": str(commit.get("message") or "")[: LIMITS["message"]]} if commit else None,
        "changesetLines": clipLines([str(x) for x in source.get("changesetLines") or []], LIMITS["changeset"]),
        "candidates": candidates,
    }

    def questionsFor(cands: list[dict]) -> dict:
        questions = {
            "lineage": {
                "type": "choice",
                "instructions": (
                    f"Upstream, the skill '{state['oldName']}' at '{state['oldPath']}' changed. Using only this state, "
                    "decide its lineage. Prefer 'uncertain' over a guess."
                ),
                "criteria": dict(LINEAGE_CHOICES),
            }
        }
        if cands:
            criteria = {c["path"]: f"{c['name'] or c['path']} continues or replaces it" for c in cands}
            criteria["none"] = "No listed candidate continues or replaces it."
            questions["successor"] = {
                "type": "choice",
                "instructions": "Which listed candidate, if any, is its successor? Only the listed paths are allowed.",
                "criteria": criteria,
            }
        return questions

    questions = questionsFor(candidates)
    while requestBytes(state, questions) > MAX_REQUEST_BYTES:
        if state["changesetLines"]:
            state["changesetLines"] = state["changesetLines"][:-1]
        elif len(state["candidates"]) > 1:
            state["candidates"] = state["candidates"][:-1]
            questions = questionsFor(state["candidates"])
        elif state["oldDescription"]:
            state["oldDescription"] = state["oldDescription"][: len(state["oldDescription"]) // 2]
        elif state["removalCommit"] and state["removalCommit"]["message"]:
            state["removalCommit"]["message"] = state["removalCommit"]["message"][: len(state["removalCommit"]["message"]) // 2]
        else:
            break
    return state, questions


def lunaAgent(row: dict) -> str:
    return "worker-luna-xhigh" if row["class"] == "cross-repo-move" else "worker-luna-high"


def handoff(row: dict, state: dict, questions: dict, reason: str, instruction: str) -> dict:
    return {"agent": lunaAgent(row), "reason": reason, "instruction": instruction, "context": state, "questions": questions}


def advise(rows: list[dict], client, threshold: float = THRESHOLD) -> list[dict]:
    """Consult Jev on the eligible rows, in place. Jev may only lower autonomy; otherwise the row gets a Luna packet."""
    for row in rows:
        if not eligible(row):
            continue
        state, questions = lineage_packet(row)
        result = client.evaluate(state, questions)
        if not isinstance(result, dict) or result.get("status") != "advisory":
            fallback = (result or {}).get("fallback") or {}
            row["handoff"] = handoff(row, state, questions, (result or {}).get("reason") or "fallback",
                                     fallback.get("instruction") or "Evaluate lineage with worker-luna reasoning.")
            continue
        answer = (result.get("answers") or {}).get("lineage") or {}
        choice, confidence = answer.get("choice"), float(answer.get("confidence") or 0.0)
        if choice not in LINEAGE_CHOICES or choice == "uncertain" or confidence < threshold:
            row["handoff"] = handoff(row, state, questions, "low_confidence" if choice != "uncertain" else "uncertain",
                                     f"Jev answered {choice!r} at {confidence:.2f} (threshold {threshold}); decide lineage.")
            continue
        successor = (result.get("answers") or {}).get("successor") or {}
        allowed = {c["path"] for c in state["candidates"]}
        named = successor.get("choice") if successor.get("choice") in allowed and float(successor.get("confidence") or 0) >= threshold else None
        row["advisory"] = {"source": result.get("model") or PINNED_MODEL, "choice": choice, "confidence": confidence,
                           "successor": named, "reason": result.get("reason"), "cached": bool(result.get("cached"))}
        if row.get("autonomy") == AUTO and choice != "same_skill_moved_or_renamed":
            row["advisoryLowered"] = True
            settle(row)
    return rows
