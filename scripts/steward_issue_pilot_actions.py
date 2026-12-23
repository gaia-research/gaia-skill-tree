#!/usr/bin/env python3
"""Emit issue-bound ``forge.close_issue`` actions for an explicit list of issues (#2130 pilot).

    python scripts/steward_issue_pilot_actions.py --issue 1926 --issue 1929 --issue 1930 \
        --repo gaia-research/gaia-skill-tree --receipts pilot-b-2026-11-23.jsonl \
        --pilot-decision steward-issue-hygiene-pilot-b-2026-11-23

``steward_issue_reconcile.py --apply-closures --max-closures N`` is a CAP, not an allowlist: it closes the first N
proven plans in manifest order, so a new proven row with a lower number silently takes a pilot slot. This script
binds the pilot to named issues instead, using the same canonical builders and the same executor.

Read-only against GitHub: it reads the checkout census, reconciles it with the canonical ``reconcile``, plans with the
canonical ``planClosures`` (ignoring the policy switch, exactly as the reconcile dry-run's own count does) and writes one
``ACTION-<issue>.json`` per requested issue into ONE NEW batch directory under ``--out-dir`` (default
``.gaia/steward/pilot``), named from the census time and manifest digest, with a ``BATCH.json`` that lists each file's
sha256. Each action is the ``params`` of a ``forge.close_issue`` action, built by ``closure.closureAction``. A batch
directory is created with the atomic no-replace ``mkdir`` and ``BATCH.json`` is written last, so a partial batch has no manifest; an
existing destination is refused and nothing earlier is ever deleted or overwritten. It performs no closure; the existing executor
does, one action at a time. The emitter is NOT the authorization: a pilot is authorized at the executor
(``--pilot-decision``, ``PILOT_SPECS`` and an approved founder record), which admits only its exact issues whatever
files exist::

    python scripts/steward_issue_close.py --action <batch>/ACTION-1926.json \
        --repo gaia-research/gaia-skill-tree --run-id pilot-b-2026-11-23 \
        --pilot-decision steward-issue-hygiene-pilot-b-2026-11-23 --steward-owner "<owner>" --worker "<worker>"

That command is not current authorization: it refuses until the founder record is decided, approved and merged to
``main`` (the executor compares it with ``main`` before every write).

Only ``A1-child-curated`` closures can be bound: an A2 umbrella (for example #2020, which ``main`` proves as A2 but a hardened
identity guard on an unmerged branch fails closed) is refused here, never emitted.

Refuses (exit 2, nothing written) when the census is not complete and fresh, when ``--repo`` is not the census
repository, when an issue is repeated, when more issues are named than ``maxClosuresPerRun`` allows, or when ANY named
issue has no proven closure plan (the reason from the manifest is printed). Actions are bound to the census they were
built from: the executor re-derives the proof and refuses a stale one, so emit them just before running them.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from dataclasses import replace
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from gaia_cli.steward.clock import utcNow  # noqa: E402
from gaia_cli.steward.issuehygiene.census import loadCensus  # noqa: E402
from gaia_cli.steward.issuehygiene.closure import ActionRefused, closureAction, planClosures  # noqa: E402
from gaia_cli.steward.issuehygiene.executor import (  # noqa: E402
    PILOT_SPECS,
    PLAN_CEILING,
    RECEIPTDIR,
    authorizePilotAction,
    fileEntries,
    pilotEvidenceProblems,
    receiptFor,
    resolvePilotDecision,
    sameRepo,
)
from gaia_cli.steward.issuehygiene.outcomes import OutcomeStoreError, donePairs  # noqa: E402
from gaia_cli.steward.issuehygiene.questions import loadIssueDecisions, loadRepointDecisions  # noqa: E402
from gaia_cli.steward.issuehygiene.reconcile import reconcile, workflowProbesFor  # noqa: E402
from gaia_cli.steward.issuehygiene.registryindex import buildRegistryIndex  # noqa: E402
from gaia_cli.steward.issuehygiene.sensor import CENSUS_INPUT, observedDigest  # noqa: E402
from gaia_cli.steward.policy import PolicyError, StewardPolicy  # noqa: E402

EXIT_OK = 0
EXIT_REFUSED = 2
DEFAULT_OUT = Path(".gaia/steward/pilot")
PILOT_RULE = "A1-child-curated"


def refuse(message: str) -> int:
    print(f"refusing: {message}", file=sys.stderr)
    return EXIT_REFUSED


def parseArgs(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--issue", type=int, action="append", required=True, metavar="N",
                        help="an issue to bind an action to (repeat for each; every one must be proven)")
    parser.add_argument("--repo", required=True, help="owner/name; must be the census repository")
    parser.add_argument("--receipts", required=True, metavar="NAME.jsonl",
                        help="receipts file name under .gaia/steward/issue-hygiene/receipts/ (shared by the actions)")
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="repository checkout (default: this repo)")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT,
                        help="parent of the new batch directory that holds the ACTION-<issue>.json files")
    parser.add_argument("--pilot-decision", default=None,
                        help="bounded pilot id (default: $GAIA_STEWARD_ISSUE_HYGIENE_PILOT): emit only its exact issues, "
                             "into its pinned receipts file, from a census with complete closed-history evidence")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parseArgs(argv)
    root = args.root.resolve()
    issues = args.issue
    if len(set(issues)) != len(issues):
        return refuse("an issue is named twice")
    receiptRelative = (RECEIPTDIR / args.receipts).as_posix()
    try:
        receiptPath = receiptFor(root, receiptRelative)
    except ActionRefused as exc:
        return refuse(str(exc))
    pilot = resolvePilotDecision(args.pilot_decision)
    if pilot is not None:
        spec = PILOT_SPECS.get(pilot)
        if spec is None:
            return refuse(f"unauthorized pilot decision: {pilot!r}")
        if receiptRelative != spec["receiptPath"]:
            return refuse(f"pilot {pilot} writes only {spec['receiptPath']}; --receipts names {receiptRelative}")
        foreign = [entry for entry in (fileEntries(receiptPath) if receiptPath.is_file() else [])
                   if entry.get("pilotDecision") != pilot]
        if foreign:
            return refuse("the pinned pilot receipts file already holds entries from another run; a pilot never shares or "
                          "overwrites an earlier receipts identity")
        outsiders = [number for number in issues if number not in {issue for _key, issue in spec["pairs"]}]
        if outsiders:
            return refuse("pilot " + pilot + " does not authorize " + ", ".join(f"#{n}" for n in outsiders))
    try:
        policy = StewardPolicy.load(root).issue_hygiene
    except PolicyError as exc:
        return refuse(f"steward policy unreadable: {exc}")
    if len(issues) > policy.maxClosuresPerRun:
        return refuse(f"{len(issues)} issues named; issueHygiene.maxClosuresPerRun is {policy.maxClosuresPerRun}")
    now = utcNow()
    census = loadCensus(root / CENSUS_INPUT, now=now, maxAgeSeconds=policy.maxCensusAgeSeconds)
    if not census.status.complete:
        return refuse(f"census is {census.status.status}; nothing is proven")
    if not sameRepo((census.document or {}).get("repo"), args.repo):
        return refuse("--repo does not name the census repository")
    if pilot is not None:
        evidence = pilotEvidenceProblems(census.document)
        if evidence:
            return refuse("the census lacks the complete collector evidence a pilot closure needs: " + ", ".join(evidence))
    manifest = reconcile(census, buildRegistryIndex(root), policy, now, workflowDisabled=workflowProbesFor(census, policy),
                         decisionRecords=loadIssueDecisions(root), repointRecords=loadRepointDecisions(root))
    try:
        recorded = donePairs(root)
    except OutcomeStoreError as exc:
        return refuse(f"closure outcomes unreadable: {exc}")
    plans = {plan["issue"]: plan for plan in
             planClosures(manifest, replace(policy, writesEnabled=True, maxClosuresPerRun=PLAN_CEILING), done=recorded)}
    byIssue = {item["issue"]: item for item in manifest["items"]}
    missing = [number for number in issues if number not in plans]
    if missing:
        for number in missing:
            item = byIssue.get(number)
            if item is None:
                why = "not an open issue in this census (closed or absent)"
            elif item["authority"] == "A":
                why = (f"proven ({item['ruleId']}) but absent from the plan: already recorded as done in the closure "
                       "receipts or outcome store")
            else:
                why = f"authority={item['authority']} state={item['state']} rule={item['ruleId']} notProven={item.get('notProven')}"
            print(f"#{number}: no proven closure plan: {why}", file=sys.stderr)
        return refuse("a named issue is not proven; no action was written")
    wrongRule = [number for number in issues if plans[number]["ruleId"] != PILOT_RULE]
    if wrongRule:
        for number in wrongRule:
            print(f"#{number}: rule {plans[number]['ruleId']} is not {PILOT_RULE}; this pilot binds A1 child closures only",
                  file=sys.stderr)
        return refuse("a named issue is not an A1 child closure; no action was written")
    digest = observedDigest(manifest)
    actions = {number: closureAction(plans[number], receiptRelative, digest, args.repo) for number in issues}
    if pilot is not None:
        try:
            for action in actions.values():
                authorizePilotAction(action, pilot)
        except ActionRefused as exc:
            return refuse(str(exc))
    base = args.out_dir if args.out_dir.is_absolute() else root / args.out_dir
    stamp = "".join(ch for ch in str(manifest["censusFetchedAt"]) if ch.isdigit())
    batchId = f"batch-{stamp}-{digest[:8]}-{'-'.join(str(n) for n in issues)}"
    destination = base / batchId
    base.mkdir(parents=True, exist_ok=True)
    # ``mkdir`` is the atomic no-replace primitive: it creates the destination or fails, with no window between a check and
    # the creation (a rename onto a concurrently created empty directory would silently replace it). Only a directory this
    # call created is ever filled or removed. Files are written exclusively, and ``BATCH.json`` LAST: a batch without it, or
    # whose hashes differ, is incomplete and must not be used.
    try:
        destination.mkdir()
    except FileExistsError:
        return refuse(f"the batch destination {destination} already exists; a batch is never overwritten or reused")
    written = []
    try:
        files = {}
        for number, action in actions.items():
            text = json.dumps(action, sort_keys=True, indent=2) + "\n"
            with open(destination / f"ACTION-{number}.json", "x", encoding="utf-8") as handle:
                handle.write(text)
            files[f"ACTION-{number}.json"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
        with open(destination / "BATCH.json", "x", encoding="utf-8") as handle:
            handle.write(json.dumps({
                "batch": batchId, "pilotDecision": pilot, "repo": args.repo, "receiptPath": receiptRelative,
                "censusFetchedAt": manifest["censusFetchedAt"], "manifestSha256": digest, "files": files,
            }, sort_keys=True, indent=2) + "\n")
    except OSError as exc:
        shutil.rmtree(destination, ignore_errors=True)
        return refuse(f"the batch could not be written: {exc}")
    for number, action in actions.items():
        written.append({"issue": number, "key": action["key"], "ruleId": action["ruleId"],
                        "file": str(destination / f"ACTION-{number}.json"),
                        "itemSha256": action["itemSha256"], "closureSha8": action["closureSha8"]})
    print(json.dumps({"censusFetchedAt": manifest["censusFetchedAt"], "manifestSha256": digest, "batch": str(destination),
                      "pilotDecision": pilot, "receiptPath": receiptRelative, "actions": written}, sort_keys=True))
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
