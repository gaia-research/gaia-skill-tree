#!/usr/bin/env python3
"""Perform one ``forge.close_issue`` action and print its outcome (#2130, lane D2, gated in B5, one gate in B7).

    python scripts/steward_issue_close.py --action .gaia/steward/drive/closures/RUN--STEP.json

The action file is the ``params`` object of a ``forge.close_issue`` action. It carries identifiers and digests,
not the closing comments: the executor rebuilds those from the census. This script does not trust the action.
Before any forge object is built it runs ``gaia_cli.steward.issuehygiene.executor.gateClosure``, which re-derives
the proof from the checkout:

1. ``founder/steward/POLICY.yaml`` must set ``issueHygiene.writesEnabled: true``.
2. The action's rule must be in ``enabledRules``. An A5 closure also needs a non-empty ``a5Disabled`` list that
   covers every workflow its evidence names.
3. This run may not exceed ``maxClosuresPerRun``, and the hourly budget (every run's receipts) must not be spent.
4. The receipt path must sit under ``.gaia/steward/issue-hygiene/receipts/`` with no symlink on the way.
5. The census the sensor reads must be complete and fresh, and name the repository the action and ``--repo`` name.
6. Reconciliation of that census must reproduce the action's ``manifestSha256``, and the closure's digests
   (``closureSha8``, ``preservedSha256``) must match the re-derived closure.

With ``--pilot-decision`` (or ``GAIA_STEWARD_ISSUE_HYGIENE_PILOT``) item 1 is replaced, never relaxed, by the bounded
pilot gate: the exact (key, issue) pair, rule and repository of the reviewed spec in ``executor.PILOT_SPECS``, the
pinned receipts file, a decided and approved founder record carrying the spec digest and byte-identical to ``main`` of
the pilot repository, complete collector evidence, the live downstream checks, and the shared ledger on
``steward/evidence-pilot-<id>`` (cap, replay and in-flight attempts; permanent and append-only under the
``steward/evidence-*`` ruleset). ``writesEnabled`` is neither read nor changed for a pilot.

Only then does ``closure.executeClosure`` re-read the live issue, post or find the marked comments, close
the issue and append one receipt. Nothing is deleted and no registry file is touched. The plan that runs
is the re-derived one, never the action file's copy. ``--now`` is not accepted for writes: freshness is checked
against the real clock, so an old instant cannot make a stale census look current.

Stdout is one JSON outcome line for ``gaia steward full record`` (exactly one proof field: ``commentUrl``,
``commentId`` or ``markerVerified``). A closure this checkout already performed is printed again from its
receipt, with its recorded outcome. Stderr carries refusal reasons only; the token is never printed.

Exit codes
  0  closed, already-closed, stale-skip, or resumed-done (a repeat of a closure already recorded; the outcome says which)
  1  failed (this item only; retryable, counted by the runner). Includes blocked-identity: the live
     issue is locked, a pull request, renumbered, or transferred, so nothing was written.
  2  refused: the action cannot be performed as written, or the checkout no longer proves it. No forge is
     built and nothing is written. Stdout then carries one ``refused`` outcome line with a machine-readable
     ``reason`` code (B8 H-3a): the driver records it, which settles the step, and a later run may emit the pair again.
  3  blocked: auth, rate or transport failure, or no token. The batch stops.
  4  pilot stop (``--pilot-decision`` or ``GAIA_STEWARD_ISSUE_HYGIENE_PILOT`` only): the outcome is not a fresh
     ``closed`` (already-closed or stale-skip, each an exit 0 without a pilot). The outcome line is still printed and says
     which. A pilot stops at its first non-closed outcome, so this is never 0. A repeat of a pair the shared pilot ledger
     records as closed is refused before anything else with exit 2 (reason ``pilot-replay``), never reported as
     resumed-done; a replay of this checkout's own receipt that does reach the report also exits 4, never 0.
     ``--pilot-recover`` exits 0 for a ledger-only resolution (``closed`` or ``abandoned``), 2 for a refusal and 3 for a
     blocked forge; when it resumes an attempt whose own marker is on the issue, it exits as a closure does (0 only for a
     fresh ``closed``).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Callable

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from gaia_cli.steward.clock import utcNow  # noqa: E402
from gaia_cli.steward.issuehygiene.closure import (  # noqa: E402
    ActionRefused,
    ForgeBlockedError,
    closureProven,
    executeClosure,
    receiptProblem,
    resolveAttribution,
)
from gaia_cli.steward.issuehygiene.executor import (  # noqa: E402
    AlreadyRecorded,
    enforcePilotReceiptPath,
    gateClosure,
    loadActionFile,
    receiptFor,
    recordedReceipt,
    resolvePilotDecision,
)
from steward_issue_census import DEFAULT_REPO  # noqa: E402
from steward_issue_reconcile import GhForge  # noqa: E402

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_REFUSED = 2
EXIT_BLOCKED = 3
EXIT_PILOT_STOP = 4
EXIT_BY_OUTCOME = {
    "closed": EXIT_OK, "already-closed": EXIT_OK, "stale-skip": EXIT_OK, "resumed-done": EXIT_OK,
    "blocked-identity": EXIT_FAILED, "failed": EXIT_FAILED, "blocked": EXIT_BLOCKED,
}


def outcomeFrom(receipt: dict[str, Any]) -> dict[str, Any]:
    """The payload ``gaia steward full record`` validates for a forge.close_issue step: one proof field only."""

    outcome: dict[str, Any] = {
        "outcome": receipt["outcome"], "key": receipt["key"], "issue": receipt["issue"],
        "closedAt": receipt.get("closedAt"), "failure": receipt.get("failure"),
        "preservedSha256": receipt.get("preservedSha256"),
    }
    if receipt.get("commentUrl"):
        outcome["commentUrl"] = receipt["commentUrl"]
    elif receipt.get("commentId"):
        outcome["commentId"] = receipt["commentId"]
    elif receipt.get("markerVerified") is True:
        outcome["markerVerified"] = True
    for field in ("stewardOwner", "worker", "pilotDecision"):
        if isinstance(receipt.get(field), str):
            outcome[field] = receipt[field]
    return outcome


def refusal(exc: ActionRefused, action: dict[str, Any] | None) -> int:
    """Refuse with exit 2. The reason is printed on stderr, and one ``refused`` outcome line goes to stdout (B8 H-3a),
    so the driver can record the refusal and settle the step. The reason ``code`` is machine-readable."""

    print(f"steward issue close refused: {exc}", file=sys.stderr)
    if action is not None and isinstance(action.get("key"), str) and isinstance(action.get("issue"), int):
        line = {"outcome": "refused", "reason": exc.code, "key": action["key"], "issue": action["issue"],
                "failure": str(exc)[:300], "closedAt": None}
        print(json.dumps(line, sort_keys=True))
    return EXIT_REFUSED


def parseArgs(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--action", type=Path, required=True, help="the forge.close_issue params as a JSON file")
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="repository checkout (default: this repo)")
    parser.add_argument("--repo", default=None, help=f"owner/name (default: $GITHUB_REPOSITORY or {DEFAULT_REPO})")
    parser.add_argument("--run-id", default=None, help="receipt run id (default: the receipt file stem)")
    parser.add_argument("--steward-owner", default=None,
                        help="the accountable Steward owner recorded in the receipt (default: $GAIA_STEWARD_OWNER)")
    parser.add_argument("--worker", default=None,
                        help="the worker performing the closure, recorded in the receipt (default: $GAIA_STEWARD_WORKER)")
    parser.add_argument("--pilot-decision", default=None,
                        help="bounded pilot decision id (default: $GAIA_STEWARD_ISSUE_HYGIENE_PILOT); admits only that "
                             "pilot's exact issues and does not change issueHygiene.writesEnabled")
    parser.add_argument("--pilot-recover", action="store_true",
                        help="resolve an AMBIGUOUS pilot attempt for this action's pair from live GitHub evidence (closed with "
                             "its marker -> recorded closed; open with no marker -> abandoned so a retry is allowed; open with "
                             "this checkout's own marker for the same closure decision, not closed or reopened since the "
                             "reservation -> resumed under the same attempt, through every gate and live check, needing "
                             "--steward-owner and --worker); never releases the pilot slot and never posts a second marker")
    parser.add_argument("--now", default=None,
                        help="accepted for compatibility and IGNORED: freshness uses the real clock")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None, forgeFactory: Callable[[str, str | None], Any] | None = None) -> int:
    args = parseArgs(argv)
    root = args.root.resolve()
    actionPath = args.action if args.action.is_absolute() else root / args.action
    if args.now is not None:
        print("note: --now is ignored by the closure executor; freshness uses the real clock", file=sys.stderr)
    now = utcNow()
    repo = args.repo or os.environ.get("GITHUB_REPOSITORY") or DEFAULT_REPO
    pilotDecision = resolvePilotDecision(args.pilot_decision)
    action: dict[str, Any] | None = None
    receipt: Path | None = None
    if args.pilot_recover:
        return recoverMain(args, actionPath, root, repo, pilotDecision, forgeFactory)
    try:
        action = loadActionFile(actionPath)
        receipt = receiptFor(root, action["receiptPath"])
        enforcePilotReceiptPath(root, receipt, pilotDecision)
        runId = args.run_id or receipt.stem
        plan = gateClosure(root, action, receipt, runId, now, repo, pilotDecision=pilotDecision)
    except AlreadyRecorded as exc:
        # A repeat of a closure this checkout already recorded: report the recorded outcome. Recorded elsewhere: refuse.
        done = recordedReceipt(receipt, action["key"], action["issue"]) if receipt is not None and action else None
        if done is None:
            return refusal(exc, action)
        return printRecorded(done, action["issue"], repo, action, pilotDecision=pilotDecision, replayed=True)
    except ActionRefused as exc:
        return refusal(exc, action)
    try:
        # Founder ruling #10: no attributable owner and worker, no closure. Checked before any forge is built.
        attribution = resolveAttribution({"stewardOwner": args.steward_owner, "worker": args.worker})
    except ActionRefused as exc:
        return refusal(exc, action)
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    try:
        forge = (forgeFactory or GhForge)(repo, token)
        executed = executeClosure(
            plan, forge, receipt, now, runId, repo,
            root=root, attribution=attribution, pilotDecision=pilotDecision,
        )
    except ActionRefused as exc:  # the budget reservation, or the policy, refused: nothing was written
        return refusal(exc, action)
    except ValueError as exc:  # executeClosure: not authority A, or an unregistered rule
        return refusal(ActionRefused(str(exc)), action)
    except ForgeBlockedError as exc:
        print(f"steward issue close blocked: {exc}", file=sys.stderr)
        return EXIT_BLOCKED
    replayed = executed["outcome"] == "resumed-done"
    if replayed:
        done = recordedReceipt(receipt, plan["key"], plan["issue"])
        if done is None:
            return refusal(ActionRefused("the pair is recorded as done elsewhere in the receipts store", code="already-recorded"), action)
        executed = done
    return printRecorded(executed, plan["issue"], repo, action, pilotDecision=pilotDecision, replayed=replayed)


def recoverMain(args: argparse.Namespace, actionPath: Path, root: Path, repo: str, pilotDecision: str | None,
                forgeFactory: Callable[[str, str | None], Any] | None) -> int:
    """``--pilot-recover``: resolve an unresolved pilot attempt from live GitHub evidence.

    ``closed`` and ``abandoned`` write only to the shared pilot ledger, never to an issue. ``resume`` (open, carrying only
    this attempt's own marker, and neither closed nor reopened since the reservation) re-enters the same attempt through
    the full closure path: the gate, the record on ``main``, the live checks, the attempt re-reads and the comment-history
    baseline of the checkout that reserved it. No second marker is posted; missing payload parts and the close are written.
    Its outcome is reported like a closure (exit 0 only for a fresh ``closed``)."""

    from gaia_cli.steward.issuehygiene.executor import recoverPilotPair

    action: dict[str, Any] | None = None
    try:
        if pilotDecision is None:
            raise ActionRefused("--pilot-recover needs --pilot-decision", code="pilot-unauthorized")
        action = loadActionFile(actionPath)
        forge = (forgeFactory or GhForge)(repo, os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN"))
        resolved = recoverPilotPair(root, pilotDecision, action["key"], action["issue"], forge)
    except ActionRefused as exc:
        return refusal(exc, action)
    except ForgeBlockedError as exc:            # no token, auth, rate or transport: blocked, as for a closure
        print(f"steward issue close blocked: {exc}", file=sys.stderr)
        return EXIT_BLOCKED
    if resolved.get("resolution") == "resume":
        return resumeMain(args, action, root, repo, pilotDecision, forge, resolved["attempt"])
    print(json.dumps({"outcome": "pilot-recovered", "key": action["key"], "issue": action["issue"], **resolved}, sort_keys=True))
    return EXIT_OK


def resumeMain(args: argparse.Namespace, action: dict[str, Any], root: Path, repo: str, pilotDecision: str,
               forge: Any, attempt: int) -> int:
    """Close an open issue that carries only this attempt's own marker, under that same ledger attempt."""

    print(f"pilot {pilotDecision}: resuming attempt {attempt} for #{action['issue']} (its own marker is on the issue)",
          file=sys.stderr)
    try:
        receipt = receiptFor(root, action["receiptPath"])
        enforcePilotReceiptPath(root, receipt, pilotDecision)
        runId = args.run_id or receipt.stem
        plan = gateClosure(root, action, receipt, runId, utcNow(), repo, pilotDecision=pilotDecision, resumeAttempt=attempt)
        attribution = resolveAttribution({"stewardOwner": args.steward_owner, "worker": args.worker})
        executed = executeClosure(plan, forge, receipt, utcNow(), runId, repo, root=root, attribution=attribution,
                                  pilotDecision=pilotDecision, resumeAttempt=attempt)
    except ActionRefused as exc:       # AlreadyRecorded included: a resume never reports an earlier closure as its own
        return refusal(exc, action)
    except ValueError as exc:
        return refusal(ActionRefused(str(exc)), action)
    except ForgeBlockedError as exc:
        print(f"steward issue close blocked: {exc}", file=sys.stderr)
        return EXIT_BLOCKED
    if executed.get("outcome") == "resumed-done":
        # The same answer as the gate's AlreadyRecorded refusal: a resume never reports an earlier closure as its own.
        return refusal(AlreadyRecorded("the pair is already recorded as done; a resume closes nothing"), action)
    return printRecorded(executed, plan["issue"], repo, action, pilotDecision=pilotDecision)


def printRecorded(executed: dict[str, Any], issue: int, repo: str, action: dict[str, Any] | None = None, *,
                  pilotDecision: str | None = None, replayed: bool = False) -> int:
    """Print the outcome of a fresh or replayed closure. A terminal outcome (closed or already-closed) is reported
    only if its receipt passes the same ``receiptProblem`` check the full-run record step applies: attribution,
    approved authority, the proof matching the action, an open before state and a consistent after state. A legacy,
    malformed or contradictory receipt is refused, never reported as a close. Nothing is re-closed either way.

    Under a pilot, an outcome that would exit 0 but is not ``closed`` exits ``EXIT_PILOT_STOP``: the stop signal is the
    exit code, not only the JSON line. A replayed receipt (``replayed``: a repeat of a closure already recorded) exits
    ``EXIT_PILOT_STOP`` under a pilot too, even when the recorded outcome is ``closed``: this run closed nothing."""
    outcome = outcomeFrom(executed)
    if outcome["outcome"] == "closed" and not closureProven(outcome, issue, repo):
        print("steward issue close refused: the outcome carries no single valid proof", file=sys.stderr)
        return EXIT_REFUSED
    if outcome["outcome"] in ("closed", "already-closed"):
        problem = receiptProblem(executed, action or {})
        if problem is not None:
            return refusal(ActionRefused(f"the recorded receipt does not prove the closure: {problem}", code="receipt-invalid"), action)
    print(json.dumps(outcome, sort_keys=True))
    code = EXIT_BY_OUTCOME[outcome["outcome"]]
    if pilotDecision is not None and code == EXIT_OK and (replayed or outcome["outcome"] != "closed"):
        what = "a replay of a recorded closure is not a fresh close" if replayed else f"outcome {outcome['outcome']} is not closed"
        print(f"pilot {pilotDecision}: {what}; stop the pilot here", file=sys.stderr)
        return EXIT_PILOT_STOP
    return code


if __name__ == "__main__":
    raise SystemExit(main())
