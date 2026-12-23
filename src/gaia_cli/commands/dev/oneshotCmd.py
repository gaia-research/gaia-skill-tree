"""gaia dev oneshot: issue-first one-shot run support (RFC #2723, #2722).

Founder ratification: ``founder/ONESHOT_RATIFICATION_2026-12-20.md``; Steward
profile: ``docs/adr/0001-steward-one-shot.md``.
Conductors: ``/gaia-full-pipeline --oneshot`` (``.agents/skills/gaia-full-pipeline/ONESHOT.md``)
and ``/gaia-steward-full --oneshot`` (``.agents/skills/gaia-steward-full/ONESHOT.md``).

Subcommands (none writes the registry):

  plan         curation: declare sources, search existing intake/registry,
               create or reuse the intake issue (--apply), retrieve topology,
               forecast TM, write the run ledger
  steward-plan Steward: declare a maintenance campaign, find, adopt or create
               its one tracking issue (--apply), write the run ledger
  decide       fix one candidate's early decision in the ledger
  forecast     advisory Trust Magnitude forecast for proposed evidence rows
  grant        render (and with --apply post) the founder run grant
  branch       print the branch names the run's grant covers
  step         checkpoint one lifecycle step in the ledger
  trailers     print the PR trailers that point the merge gate at the grant
  review-marker print an independent review marker for an exact head SHA
  design-marker print a design attestation for an exact head SHA
  merge-check  evaluate a PR with the default-branch merge gate, as the
               auto-merge workflow does (never merges)
  land         the same final evaluation, then with --apply the merge itself,
               pinned to the evaluated head, read back from main and recorded
               on the grant issue
  status       print the ledger state, candidate accounting and next command

GitHub writes happen only with --apply. Recording a grant is permitted only
from the founder's own --oneshot invocation (see the ratification).
"""
from __future__ import annotations

import json
import re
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

    sp = sub.add_parser("steward-plan", help="Steward campaign plan: one tracking issue and the run ledger")
    sp.add_argument("--campaign", required=True, metavar="SLUG",
                    help="campaign slug; the same slug is always the same run")
    sp.add_argument("--issue", type=int, help="adopt this existing open issue as the tracking issue")
    sp.add_argument("--apply", action="store_true", help="create, adopt or reuse the tracking issue on GitHub")
    sp.add_argument("--root", default=".", help="repository root (ledger)")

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

    br = sub.add_parser("branch", help="Print the branch names the run's grant covers")
    br.add_argument("run_id")
    br.add_argument("--topic", help="print the branch for one topic instead of the standing branches")
    br.add_argument("--root", default=".")

    sg = sub.add_parser("step", help="Checkpoint one lifecycle step in the run ledger")
    sg.add_argument("run_id")
    sg.add_argument("step_id")
    sg.add_argument("--state", choices=["done", "skipped"], default="done")
    sg.add_argument("--note", help="what was done, or why it was skipped")
    sg.add_argument("--root", default=".")

    tr = sub.add_parser("trailers", help="Print the PR trailers for this run")
    tr.add_argument("run_id")
    tr.add_argument("--executor", required=True, help="executor id (distinct from the reviewer id)")
    tr.add_argument("--root", default=".")

    rm = sub.add_parser("review-marker", help="Print a review marker for an exact head SHA")
    rm.add_argument("head_sha")
    rm.add_argument("--verdict", required=True, choices=["approve", "changes"])
    rm.add_argument("--reviewer", required=True)

    dm = sub.add_parser("design-marker", help="Print a design attestation for an exact head SHA")
    dm.add_argument("head_sha")
    dm.add_argument("--verdict", required=True, choices=["none", "design"],
                    help="none: no design decision in the change; design: there is one (blocks the route)")
    dm.add_argument("--basis", help="for verdict none, one or more of "
                                    f"{', '.join(oneshot.DESIGNBASES)}, comma-separated")
    dm.add_argument("--reviewer", required=True)

    mc = sub.add_parser("merge-check", help="Evaluate a PR with the default-branch merge gate")
    mc.add_argument("pr", type=int)
    mc.add_argument("--final", action="store_true", help="require the profile's checks to be green")
    mc.add_argument("--policy", type=Path, help="local policy file for a what-if evaluation; the result never authorizes")

    ld = sub.add_parser("land", help="Merge a PR the default-branch gate authorizes, and read it back")
    ld.add_argument("pr", type=int)
    ld.add_argument("--apply", action="store_true", help="merge when, and only when, the final evaluation authorizes")
    ld.add_argument("--root", default=".", help="repository root holding the run ledger, when there is one")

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


def campaignFolderInUse(root: Path, campaign: str) -> bool:
    """True when founder/reports/<campaign>/ exists in this checkout or in the fetched origin/main."""
    folder = f"founder/reports/{campaign}"
    if (root / folder).exists():
        return True
    tree = subprocess.run(["git", "-C", str(root), "ls-tree", "--full-tree", "origin/main", "--", folder],
                          capture_output=True, text=True, check=False)
    if tree.returncode != 0:
        print("gaia dev oneshot steward-plan: origin/main could not be read; only this checkout was checked for "
              f"{folder}/", file=sys.stderr)
    return tree.returncode == 0 and bool(tree.stdout.strip())


def stewardPlanCommand(args) -> int:
    root = Path(args.root)
    ledger = oneshot.newStewardLedger(args.campaign)
    if oneshot.ledgerPath(ledger["runId"], root).exists():
        previous = oneshot.loadLedger(ledger["runId"], root)
        # Idempotent resume: keep identity, issue, grant and receipts.
        for key in ("createdAt", "intakeIssue", "grant", "receipts", "exceptions", "steps"):
            ledger[key] = previous.get(key, ledger[key])
    ledger["mode"] = "apply" if args.apply else "preview"

    def advance(step, note=None):
        if next(s for s in ledger["steps"] if s["id"] == step)["state"] != "done":
            oneshot.markStep(ledger, step, "done", note)

    advance("declare", f"campaign {args.campaign}")
    current = ledger.get("intakeIssue") or {}
    settled = oneshot.issueSettled(current)
    if args.issue and settled and current["number"] != args.issue:
        raise ValueError(f"run is anchored on #{current['number']}; refusing to re-anchor on #{args.issue}")
    planned = None
    if not settled:
        search = oneshot.searchTrackingIssues(ledger)
        ledger["existing"] = {"issues": search}
        if not search["errors"]:
            advance("search", "tracking issues searched")
        others = [hit["number"] for hit in search["byRun"] if hit["number"] != args.issue]
        if args.issue and (others or (args.apply and search["errors"])):
            raise ValueError(f"run {ledger['runId']} already has tracking issue(s) {others}; refusing a second" if others
                             else f"tracking issue search failed ({'; '.join(search['errors'])}); refusing to adopt")
        if not search["byRun"] and campaignFolderInUse(root, args.campaign):
            # The grant opens this folder for changes, so a new run must not inherit an old one's.
            raise ValueError(f"founder/reports/{args.campaign}/ already exists and this run has no tracking issue of its own; "
                             "choose a campaign slug that is not in use")
        if args.issue and not search["byRun"]:
            planned = oneshot.adoptIntakeIssue(ledger, args.issue, apply=args.apply)
        else:
            planned = oneshot.ensureTrackingIssue(ledger, search, apply=args.apply)
        ledger["intakeIssue"] = {k: planned.get(k) for k in ("action", "number", "title", "labels")}
        if oneshot.issueSettled(planned):
            advance("issue", f"tracking issue #{planned['number']} ({planned['action']})")
    ledger["nextCommand"] = nextCommand(ledger)
    saved = oneshot.saveLedger(ledger, root)
    out = {"runId": ledger["runId"], "campaign": ledger["campaign"], "mode": ledger["mode"], "ledger": str(saved),
           "trackingIssue": ledger["intakeIssue"], "existing": ledger["existing"], "nextCommand": ledger["nextCommand"]}
    if planned and planned.get("action") == "would-create":
        out["plannedBody"] = planned["body"]
    printJson(out)
    return 0


def stewardNextCommand(ledger) -> str:
    runId = ledger["runId"]
    if not oneshot.issueSettled(ledger.get("intakeIssue")):
        return f"gaia dev oneshot steward-plan --campaign {ledger['campaign']} --apply"
    if not ledger.get("grant"):
        return f"gaia dev oneshot grant {runId} --invocation '<founder invocation>' --apply"
    pending = next((s["id"] for s in ledger["steps"] if s["state"] not in ("done", "skipped")), None)
    if pending is None:
        return "nothing: every step is recorded"
    record = f"gaia dev oneshot step {runId} {pending}"
    if pending in ("reconcile", "observe", "execute"):
        return f"gaia steward full run --oneshot {runId} --integration-branch {oneshot.runBranches(ledger)[0]}, then {record}"
    if pending in ("verify", "land"):
        return ("gaia dev oneshot land <PR>, then again with --apply once it prints \"authorized\": true "
                "(it records verify and land)")
    return record


def nextCommand(ledger) -> str:
    if ledger.get("campaign"):
        return stewardNextCommand(ledger)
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
        if ledger.get("campaign"):
            oneshot.markStep(ledger, "grant", "done", f"grant comment {posted['commentId']} on #{issue}")
        oneshot.addReceipt(ledger, "grant", {"issue": issue, "commentId": posted["commentId"],
                                             "scopeSha256": grant["scopeSha256"], "expiresAt": grant["expiresAt"]})
        oneshot.saveLedger(ledger, args.root)
        printJson(grant)
    else:
        print(oneshot.grantComment(grant))
    return 0


def branchCommand(args) -> int:
    print("\n".join(oneshot.runBranches(oneshot.loadLedger(args.run_id, args.root), args.topic)))
    return 0


def stepCommand(args) -> int:
    ledger = oneshot.loadLedger(args.run_id, args.root)
    steps = {s["id"]: s["state"] for s in ledger["steps"]}
    if args.step_id not in steps:
        raise ValueError(f"unknown step {args.step_id!r}; this run has {', '.join(steps)}")
    if args.step_id in ("issue", "grant"):
        raise ValueError(f"step {args.step_id!r} is recorded by the command that performs it")
    if args.step_id == "land" and not args.note and not oneshot.landedPullRequests(ledger):
        # Normally `land --apply` records it. A merge made another way (the auto-merge workflow, or one whose
        # answer was lost) is recorded by hand, with what was read back.
        raise ValueError("no landing is recorded; give --note with the pull request, its merge commit and how it was read back")
    if args.state == "skipped" and not args.note:
        raise ValueError("a skipped step needs a --note saying why")
    oneshot.markStep(ledger, args.step_id, args.state, args.note)
    ledger["nextCommand"] = nextCommand(ledger)
    oneshot.saveLedger(ledger, args.root)
    printJson({"runId": ledger["runId"], "step": args.step_id, "state": args.state, "nextCommand": ledger["nextCommand"]})
    return 0


def trailersCommand(args) -> int:
    print(oneshot.prTrailers(oneshot.loadLedger(args.run_id, args.root), args.executor), end="")
    return 0


def reviewMarkerCommand(args) -> int:
    print(oneshot.reviewMarker(args.head_sha, args.verdict, args.reviewer))
    return 0


def designMarkerCommand(args) -> int:
    print(oneshot.designMarker(args.head_sha, args.verdict, args.basis, args.reviewer))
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


def evaluatePullRequest(number: int, final: bool, policyPath: Path | None = None):
    """Build the same snapshot the workflow builds and run the same gate.

    merge-check and land share this one path. Gate code and policy come from the
    default branch; ``policyPath`` replaces the policy for a what-if evaluation
    whose result must not be acted on (land never passes it)."""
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
        if policyPath:
            policy = json.loads(policyPath.read_text(encoding="utf-8"))
        else:
            policy = json.loads(oneshot.ghRun(["api", "-H", "Accept: application/vnd.github.raw+json",
                                               f"repos/{repo}/contents/.github/merge-authorization.json?ref=main"]))
        dump(d / "pr.json", f"repos/{repo}/pulls/{number}")
        pr = json.loads((d / "pr.json").read_text() or "{}")
        head, base = pr.get("head", {}).get("sha"), pr.get("base", {})
        dump(d / "compare.json", f"repos/{repo}/compare/{base.get('sha')}...{head}")
        dump(d / "pr-after.json", f"repos/{repo}/pulls/{number}")
        dump(d / "rules.json", f"repos/{repo}/rules/branches/{base.get('ref')}", paginate=True)
        grant = grantIssueOf(d)
        if grant:
            dump(d / "grant-issue.json", f"repos/{repo}/issues/{grant}")
            dump(d / "grant-comments.json", f"repos/{repo}/issues/{grant}/comments?per_page=100", paginate=True)
            dump(d / "grant-events.json", f"repos/{repo}/issues/{grant}/events?per_page=100", paginate=True)
            dump(d / "pr-comments.json", f"repos/{repo}/issues/{number}/comments?per_page=100", paginate=True)
            dump(d / "check-runs.json", f"repos/{repo}/commits/{head}/check-runs?per_page=100", paginate=True)
            for path in gate.contentPathsFor(d, policy):
                if not re.fullmatch(r"[A-Za-z0-9._/-]+", path):
                    continue  # never let a file name rewrite the URL; missing contents refuse
                key = gate.contentKey(path)
                (d / f"content-{key}.path").write_text(path, encoding="utf-8")
                for side, sha in (("base", base.get("sha")), ("head", head)):
                    try:
                        (d / f"content-{key}.{side}").write_text(oneshot.ghRun(
                            ["api", "-H", "Accept: application/vnd.github.raw+json",
                             f"repos/{repo}/contents/{path}?ref={sha}"]), encoding="utf-8")
                    except subprocess.CalledProcessError:
                        pass
            logins = set()
            # Grant author and labeler, reviewers and design attesters.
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
    return evaluate(snapshot, policy, now=now, final=final)


def mergeCheckCommand(args) -> int:
    decision = evaluatePullRequest(args.pr, args.final, args.policy)
    if args.policy is None:
        print(decision.toJson())
        return 0 if decision.authorized else 1
    # Only the default branch's policy is an authority, so a local one can show
    # what would happen but never prints or exits as an authorization.
    out = json.loads(decision.toJson())
    out.update(authorized=False, wouldAuthorize=decision.authorized, policySource=str(args.policy))
    out["reasons"] = [*out["reasons"], "evaluated with a local policy file; only the default-branch policy authorizes"]
    print(json.dumps(out, sort_keys=True))
    return 1


def landCommand(args) -> int:
    """Exit 0: authorized (preview) or landed and verified. 1: refused, nothing
    merged. 3: the merge happened or may have, and something needs a person."""
    if args.apply:
        # Like every other mutating dev verb. It adds a check, never an authority.
        from gaia_cli.authz import require_operator

        require_operator("dev oneshot land --apply", args.root)
    decision = json.loads(evaluatePullRequest(args.pr, True).toJson())
    oneShot = decision["authorized"] and decision.get("route") == "one-shot"
    out = {"decision": decision, "applied": False}
    if decision["authorized"] and not oneShot:
        out["detail"] = "land serves the one-shot route only; this pull request qualifies for the unattended one"
    if not args.apply or not oneShot:
        printJson(out)
        return 0 if oneShot else 1
    landing = oneshot.landPullRequest(args.pr, decision)
    out.update(applied=landing["status"] != "refused", landing=landing)
    printJson(out)
    try:
        recordLanding(decision, landing, args.root)
    except (OSError, ValueError) as exc:
        # The merge is done and on the grant issue; a broken local ledger must not read as a refusal.
        print(f"gaia dev oneshot land: local ledger not updated: {exc}", file=sys.stderr)
    if landing["status"] == "refused":
        return 1
    return 0 if landing["status"] == "landed" and landing.get("receiptComment") else 3


def recordLanding(decision, landing, root) -> None:
    """Add the landing to the run's local ledger, when this checkout has it."""
    runId = decision["receipt"]["runId"]
    if not oneshot.ledgerPath(runId, root).exists():
        return
    ledger = oneshot.loadLedger(runId, root)
    oneshot.addReceipt(ledger, "landing", {"receipt": decision["receipt"],
                                           **{k: v for k, v in landing.items() if k != "receiptBody"}})
    if landing["status"] == "landed":
        # The gate just checked the reviews and the checks of that head, which is what verify records.
        notes = {"verify": f"gate decision for head {landing['headSha']}",
                 "land": f"#{landing['pullRequest']} as {landing['mergeCommit']}"}
        states = {s["id"]: s["state"] for s in ledger["steps"]}
        early = [sid for sid in list(states)[:list(states).index("land")] if sid != "verify" and states[sid] == "pending"] \
            if "land" in states else []
        if early:
            print(f"gaia dev oneshot land: landed, but steps {', '.join(early)} are not recorded yet; record them, then "
                  "`step verify` and `step land`", file=sys.stderr)
        else:
            for sid, note in notes.items():
                if states.get(sid) == "pending":
                    oneshot.markStep(ledger, sid, "done", note)
    ledger["nextCommand"] = nextCommand(ledger)
    oneshot.saveLedger(ledger, root)


def statusCommand(args) -> int:
    ledger = oneshot.loadLedger(args.run_id, args.root)
    identity = {"campaign": ledger["campaign"], "profile": ledger["profile"]} if ledger.get("campaign") else {}
    printJson({"runId": ledger["runId"], **identity, "mode": ledger["mode"], "intakeIssue": ledger["intakeIssue"],
               "steps": [(s["id"], s["state"]) for s in ledger["steps"]],
               "accounting": oneshot.accounting(ledger), "grant": bool(ledger.get("grant")),
               "receiptChain": oneshot.verifyReceiptChain(ledger) or "intact",
               "exceptions": ledger.get("exceptions", []), "nextCommand": nextCommand(ledger)})
    return 0


DISPATCH = {
    "plan": planCommand, "steward-plan": stewardPlanCommand, "decide": decideCommand, "forecast": forecastCommand,
    "grant": grantCommand, "branch": branchCommand, "step": stepCommand,
    "trailers": trailersCommand, "review-marker": reviewMarkerCommand, "design-marker": designMarkerCommand,
    "merge-check": mergeCheckCommand, "land": landCommand, "status": statusCommand,
}
