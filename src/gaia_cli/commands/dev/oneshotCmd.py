"""gaia dev oneshot: issue-first one-shot run support (RFC #2723, #2722).

Founder ratification: ``founder/ONESHOT_RATIFICATION_2026-12-20.md``.
Conductor: ``/gaia-full-pipeline --oneshot`` (``.agents/skills/gaia-full-pipeline/ONESHOT.md``).

Subcommands (none writes the registry):

  plan         declare sources, search existing intake/registry, create or reuse
               the intake issue (--apply), retrieve topology, forecast TM, write
               the run ledger
  decide       fix one candidate's early decision in the ledger
  forecast     advisory Trust Magnitude forecast for proposed evidence rows
  grant        render (and with --apply post) the founder run grant
  trailers     print the PR trailers that point the merge gate at the grant
  review-marker print an independent review marker for an exact head SHA
  merge-check  evaluate a PR with the default-branch merge gate, as the
               auto-merge workflow does (shadow mode unless you merge yourself)
  status       print the ledger state, candidate accounting and next command

GitHub writes happen only with --apply. Recording a grant is permitted only
from the founder's own --oneshot invocation (see the ratification).
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from gaia_cli import oneshot


def configureOneshot(parser) -> None:
    sub = parser.add_subparsers(dest="oneshot_command", required=True)

    plan = sub.add_parser("plan", help="Issue-first run plan: search, intake issue, topology, forecast, ledger")
    plan.add_argument("sources", nargs="+", help="GitHub repository URLs or owner/repo")
    plan.add_argument("--candidates", type=Path, help="JSON list of discovered SKILL.md candidates")
    plan.add_argument("--apply", action="store_true", help="create or reuse the intake issue on GitHub")
    plan.add_argument("--offline", action="store_true", help="skip the GitHub issue search")
    plan.add_argument("--issue", type=int, help="adopt this existing open intake issue as the run anchor")
    plan.add_argument("--root", default=".", help="repository root (ledger and registry)")

    dec = sub.add_parser("decide", help="Record one candidate's early decision")
    dec.add_argument("run_id")
    dec.add_argument("candidate_id")
    dec.add_argument("--decision", required=True, choices=sorted(oneshot.DECISIONS))
    dec.add_argument("--rationale", required=True)
    dec.add_argument("--generic", help="genericId for MAP")
    dec.add_argument("--proposal", help="JSON proposal for NEW_GENERIC/NEW_FUSION (id, name, prerequisites)")
    dec.add_argument("--root", default=".")

    fc = sub.add_parser("forecast", help="Advisory TM forecast (never canonical)")
    fc.add_argument("rows", type=Path, help="JSON list of evidence rows, each with claimStatus")
    fc.add_argument("--blob-verified", action="store_true", help="the candidate has a verified links.github blob URL")

    gr = sub.add_parser("grant", help="Render or post the founder run grant")
    gr.add_argument("run_id")
    gr.add_argument("--invocation", required=True, help="the founder's own --oneshot invocation, verbatim")
    gr.add_argument("--days", type=int, default=7)
    gr.add_argument("--apply", action="store_true", help="post the grant record and apply the grant label")
    gr.add_argument("--root", default=".")

    tr = sub.add_parser("trailers", help="Print the PR trailers for this run")
    tr.add_argument("run_id")
    tr.add_argument("--executor", required=True, help="executor id (distinct from the reviewer id)")
    tr.add_argument("--root", default=".")

    rm = sub.add_parser("review-marker", help="Print a review marker for an exact head SHA")
    rm.add_argument("head_sha")
    rm.add_argument("--verdict", required=True, choices=["approve", "changes"])
    rm.add_argument("--reviewer", required=True)

    mc = sub.add_parser("merge-check", help="Evaluate a PR with the default-branch merge gate")
    mc.add_argument("pr", type=int)
    mc.add_argument("--final", action="store_true", help="require the profile's checks to be green")
    mc.add_argument("--policy", type=Path, help="local policy file (default: read from the default branch)")

    st = sub.add_parser("status", help="Print ledger state and next command")
    st.add_argument("run_id")
    st.add_argument("--root", default=".")


def printJson(value) -> None:
    print(json.dumps(value, indent=2, ensure_ascii=False))


def oneshotCommand(args) -> int:
    try:
        return DISPATCH[args.oneshot_command](args)
    except (ValueError, FileNotFoundError, subprocess.CalledProcessError) as exc:
        print(f"gaia dev oneshot {args.oneshot_command}: {exc}", file=sys.stderr)
        return 1


def planCommand(args) -> int:
    root = Path(args.root)
    ledger = oneshot.newLedger(args.sources)
    path = oneshot.ledgerPath(ledger["runId"], root)
    if path.exists():
        previous = oneshot.loadLedger(ledger["runId"], root)
        # Idempotent resume: keep identity, issue, decisions, grant and receipts.
        for key in ("createdAt", "intakeIssue", "candidates", "grant", "receipts", "exceptions", "steps"):
            ledger[key] = previous.get(key, ledger[key])
    ledger["mode"] = "apply" if args.apply else "preview"

    def advance(step, note=None):
        current = next(s for s in ledger["steps"] if s["id"] == step)
        if current["state"] != "done":
            oneshot.markStep(ledger, step, "done", note)

    advance("declare", f"{len(ledger['sources'])} sources")
    registryHits = oneshot.searchRegistry(ledger["sources"], root)
    issues = {"byRun": [], "bySource": {}, "errors": ["offline: issue search skipped"]} if args.offline \
        else oneshot.searchIntakeIssues(ledger)
    ledger["existing"] = {"registry": registryHits, "issues": issues}
    advance("search", "registry and intake issues searched")

    current = ledger.get("intakeIssue") or {}
    if args.issue and current.get("number") and current["number"] != args.issue:
        raise ValueError(f"run is anchored on #{current['number']}; refusing to re-anchor on #{args.issue}")
    if not oneshot.issueSettled(current):
        if args.offline and args.apply and not args.issue:
            raise ValueError("--apply needs the issue search; drop --offline")
        if args.issue:
            issue = oneshot.adoptIntakeIssue(ledger, args.issue, apply=args.apply)
        else:
            issue = oneshot.ensureIntakeIssue(ledger, issues, apply=args.apply)
        ledger["intakeIssue"] = {k: issue.get(k) for k in ("action", "number", "title", "labels")}
        if issue.get("number") and not issue["action"].startswith("would"):
            advance("issue", f"intake issue #{issue['number']} ({issue['action']})")

    if args.candidates:
        generics = oneshot.loadGenerics(root)
        known = {c["candidateId"]: c for c in ledger["candidates"]}
        for raw in json.loads(args.candidates.read_text(encoding="utf-8")):
            cid = raw["candidateId"]
            candidate = known.get(cid, {"candidateId": cid})
            candidate.update({k: raw.get(k) for k in ("source", "path", "blobUrl", "name", "description",
                                                       "sha256", "revision", "category")})
            candidate["topology"] = oneshot.retrieveTopology(candidate, generics)
            candidate["existingRegistry"] = registryHits.get(raw.get("source") or "", [])
            if raw.get("evidence"):
                candidate["forecast"] = oneshot.forecast(raw["evidence"], blobVerified=bool(raw.get("blobVerified")))
            known[cid] = candidate
        ledger["candidates"] = sorted(known.values(), key=lambda c: c["candidateId"])
        # Shared-repository context: candidates from one repository share its
        # repository-level evidence. The engine has no repository-count divisor
        # (authority map §1); this flag only stops the lead reading identical
        # repository rows as independent, skill-specific validation.
        perSource: dict = {}
        for candidate in ledger["candidates"]:
            perSource.setdefault(candidate.get("source"), []).append(candidate["candidateId"])
        for candidate in ledger["candidates"]:
            siblings = [c for c in perSource.get(candidate.get("source"), []) if c != candidate["candidateId"]]
            candidate["sharedRepositoryWith"] = siblings
        if oneshot.issueSettled(ledger.get("intakeIssue")):
            advance("retrieve", f"{len(ledger['candidates'])} candidates, lexical topology top-5")
            if any(c.get("forecast") for c in ledger["candidates"]):
                advance("forecast", "advisory, scope named-own/proposal")
    ledger["nextCommand"] = nextCommand(ledger)
    saved = oneshot.saveLedger(ledger, root)
    printJson({"runId": ledger["runId"], "ledger": str(saved), "intakeIssue": ledger["intakeIssue"],
               "existingRegistry": {k: v for k, v in registryHits.items() if v},
               "issueSearch": issues, "accounting": oneshot.accounting(ledger),
               "nextCommand": ledger["nextCommand"]})
    return 0


def nextCommand(ledger) -> str:
    acct = oneshot.accounting(ledger)
    if not oneshot.issueSettled(ledger.get("intakeIssue")):
        return f"gaia dev oneshot plan {' '.join(ledger['sources'])} --apply"
    if not ledger["candidates"]:
        return f"gaia dev oneshot plan {' '.join(ledger['sources'])} --candidates <discovered.json>"
    if acct["undecided"]:
        return f"gaia dev oneshot decide {ledger['runId']} {acct['undecided'][0]} --decision <D> --rationale '...'"
    if not ledger.get("grant"):
        return f"gaia dev oneshot grant {ledger['runId']} --invocation '<founder invocation>' --apply"
    return "gaia dev prefill / gaia push --from-file for proceeding candidates (see ONESHOT.md step 7)"


def decideCommand(args) -> int:
    ledger = oneshot.loadLedger(args.run_id, args.root)
    proposal = json.loads(args.proposal) if args.proposal else None
    record = oneshot.decide(ledger, args.candidate_id, args.decision, args.rationale,
                            genericId=args.generic, proposal=proposal)
    acct = oneshot.accounting(ledger)
    issueStep = next(s for s in ledger["steps"] if s["id"] == "issue")
    if acct["complete"] and issueStep["state"] == "done":
        step = next(s for s in ledger["steps"] if s["id"] == "decide")
        if step["state"] != "done":
            forecastStep = next(s for s in ledger["steps"] if s["id"] == "forecast")
            if forecastStep["state"] == "pending":
                oneshot.markStep(ledger, "forecast", "skipped", "no evidence rows supplied")
            oneshot.markStep(ledger, "decide", "done", json.dumps(acct["counts"], sort_keys=True))
    ledger["nextCommand"] = nextCommand(ledger)
    oneshot.saveLedger(ledger, args.root)
    printJson({"decision": record, "accounting": acct, "nextCommand": ledger["nextCommand"]})
    return 0


def forecastCommand(args) -> int:
    rows = json.loads(args.rows.read_text(encoding="utf-8"))
    printJson(oneshot.forecast(rows, blobVerified=args.blob_verified))
    return 0


def grantCommand(args) -> int:
    ledger = oneshot.loadLedger(args.run_id, args.root)
    grant = oneshot.renderGrant(ledger, invocation=args.invocation, days=args.days)
    issue = (ledger.get("intakeIssue") or {}).get("number")
    if args.apply:
        if not oneshot.issueSettled(ledger.get("intakeIssue")):
            raise ValueError("create the intake issue first (plan --apply)")
        if ledger.get("grant"):
            raise ValueError(f"run already has a grant (comment {ledger['grant'].get('commentId')}); revoke it before granting again")
        posted = oneshot.postGrant(issue, grant)
        grant = {**grant, "commentId": posted["commentId"], "issue": issue}
        ledger["grant"] = grant
        oneshot.addReceipt(ledger, "grant", {"issue": issue, "commentId": posted["commentId"],
                                             "scopeSha256": grant["scopeSha256"], "expiresAt": grant["expiresAt"]})
        oneshot.saveLedger(ledger, args.root)
        printJson(grant)
    else:
        print(oneshot.grantComment(grant))
    return 0


def trailersCommand(args) -> int:
    print(oneshot.prTrailers(oneshot.loadLedger(args.run_id, args.root), args.executor), end="")
    return 0


def reviewMarkerCommand(args) -> int:
    print(oneshot.reviewMarker(args.head_sha, args.verdict, args.reviewer))
    return 0


def loadGateModule(path: Path):
    """Import a gate file by path. The module is registered in sys.modules
    before execution because its dataclasses resolve their own module."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("gaiaMainMergeGate", path)
    gate = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = gate
    try:
        spec.loader.exec_module(gate)
    except BaseException:
        sys.modules.pop(spec.name, None)
        raise
    return gate


def mergeCheckCommand(args) -> int:
    """Build the same snapshot the workflow builds and run the same gate."""
    import datetime

    repo = oneshot.REPOSITORY
    # The gate CODE comes from the default branch, like the workflow's: a
    # branch with a modified gate must not authorize its own merge.
    gateDir = Path(tempfile.mkdtemp(prefix="gaia-gate-"))
    gatePath = gateDir / "pr_merge_authorization.py"
    gatePath.write_text(oneshot.ghRun(["api", "-H", "Accept: application/vnd.github.raw+json",
                                       f"repos/{repo}/contents/scripts/pr_merge_authorization.py?ref=main"]),
                        encoding="utf-8")
    gate = loadGateModule(gatePath)
    buildSnapshot, evaluate, grantIssueOf = gate.buildSnapshot, gate.evaluate, gate.grantIssueOf

    def dump(target: Path, apiPath: str, paginate: bool = False) -> None:
        cmd = ["api"] + (["--paginate", "--slurp"] if paginate else []) + [apiPath]
        try:
            target.write_text(oneshot.ghRun(cmd), encoding="utf-8")
        except subprocess.CalledProcessError:
            target.write_text("", encoding="utf-8")

    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        if args.policy:
            policy = json.loads(args.policy.read_text(encoding="utf-8"))
        else:
            policy = json.loads(oneshot.ghRun(["api", "-H", "Accept: application/vnd.github.raw+json",
                                               f"repos/{repo}/contents/.github/merge-authorization.json?ref=main"]))
        dump(d / "pr.json", f"repos/{repo}/pulls/{args.pr}")
        pr = json.loads((d / "pr.json").read_text() or "{}")
        head, base = pr.get("head", {}).get("sha"), pr.get("base", {})
        dump(d / "compare.json", f"repos/{repo}/compare/{base.get('sha')}...{head}")
        dump(d / "pr-after.json", f"repos/{repo}/pulls/{args.pr}")
        dump(d / "rules.json", f"repos/{repo}/rules/branches/{base.get('ref')}", paginate=True)
        grant = grantIssueOf(d)
        if grant:
            dump(d / "grant-issue.json", f"repos/{repo}/issues/{grant}")
            dump(d / "grant-comments.json", f"repos/{repo}/issues/{grant}/comments?per_page=100", paginate=True)
            dump(d / "grant-events.json", f"repos/{repo}/issues/{grant}/events?per_page=100", paginate=True)
            dump(d / "pr-comments.json", f"repos/{repo}/issues/{args.pr}/comments?per_page=100", paginate=True)
            dump(d / "check-runs.json", f"repos/{repo}/commits/{head}/check-runs?per_page=100", paginate=True)
            changed = [f.get("filename") for f in json.loads((d / "compare.json").read_text() or "{}").get("files", [])]
            for key, path in gate.CONTENTPATHS.items():
                if path in changed:
                    for side, sha in (("base", base.get("sha")), ("head", head)):
                        try:
                            (d / f"content-{key}.{side}").write_text(oneshot.ghRun(
                                ["api", "-H", "Accept: application/vnd.github.raw+json",
                                 f"repos/{repo}/contents/{path}?ref={sha}"]), encoding="utf-8")
                        except subprocess.CalledProcessError:
                            pass
            logins = set()
            for name in ("grant-comments.json", "grant-events.json", "pr-comments.json"):
                text = (d / name).read_text() or "[]"
                for page in json.loads(text):
                    for item in page if isinstance(page, list) else [page]:
                        for key in ("user", "actor"):
                            login = (item.get(key) or {}).get("login") if isinstance(item, dict) else None
                            if login:
                                logins.add(login)
            perms = {}
            for login in sorted(logins):
                try:
                    perms[login] = json.loads(oneshot.ghRun(
                        ["api", f"repos/{repo}/collaborators/{login}/permission"])).get("permission")
                except subprocess.CalledProcessError:
                    perms[login] = "none"
            (d / "permissions.json").write_text(json.dumps(perms))
        snapshot = buildSnapshot(d)
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    decision = evaluate(snapshot, policy, now=now, final=args.final)
    print(decision.toJson())
    return 0 if decision.authorized else 1


def statusCommand(args) -> int:
    ledger = oneshot.loadLedger(args.run_id, args.root)
    printJson({"runId": ledger["runId"], "mode": ledger["mode"], "intakeIssue": ledger["intakeIssue"],
               "steps": [(s["id"], s["state"]) for s in ledger["steps"]],
               "accounting": oneshot.accounting(ledger), "grant": bool(ledger.get("grant")),
               "receiptChain": oneshot.verifyReceiptChain(ledger) or "intact",
               "exceptions": ledger.get("exceptions", []), "nextCommand": nextCommand(ledger)})
    return 0


DISPATCH = {
    "plan": planCommand, "decide": decideCommand, "forecast": forecastCommand,
    "grant": grantCommand, "trailers": trailersCommand, "review-marker": reviewMarkerCommand,
    "merge-check": mergeCheckCommand, "status": statusCommand,
}
