"""
scripts.upstream_watcher.legacy_migration_plan — plan, never perform, a legacy migration (#2512).

The envelope writer holds a whole repository while one of its old single-suite issues exists. The
founder ruling behind that hold asks for a lossless, payload-hash-bound, deployment-ordered plan
before any migration is approved. This tool writes that plan. It cannot carry it out: it has no
option, function or GitHub call that changes an issue, and its transport refuses anything but a GET
of this repository's issues.

Usage
-----
    python scripts/upstream_watcher/legacy_migration_plan.py --repository OWNER/REPO
        [--repository ...] [--output FILE] [--markdown FILE]
    python scripts/upstream_watcher/legacy_migration_plan.py --verify FILE

The plan covers exactly the issues the writer holds, because the writer's own ``inspect_history``
selects them. ``--verify`` reads the same issues again and fails when any of them changed.

Exit codes: 0 plan written or verified, 1 bad arguments, 3 refused (nothing was planned).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.upstream_watcher import batch, envelope, records, repository_batch  # noqa: E402
from scripts.upstream_watcher.approval import PayloadError, canonical_hash, named_authority  # noqa: E402
from scripts.upstream_watcher.live import GhError, LiveGh, default_repo  # noqa: E402

KIND = "legacy-migration-proposal"
STATUS = "proposal-not-approval"
FACTS = ("componentAdds", "componentRemoves", "linkLiveness", "nameDrift", "candidates")
PARENT = re.compile(r"Umbrella:\s*#(\d+)")  # how upstream-close-children.yml links a child to its umbrella
SAFEWORDS = re.compile(r"--method|GET|--include|-f|per_page=\d+|page=\d+")


class PlanRefused(PayloadError):
    """The request cannot be planned from complete, unambiguous evidence."""


class ReadOnlyGh:
    """The reads a plan needs, over a transport that can only GET this repository's issues."""

    def __init__(self, repo: str | None = None, runner=None):
        self.repo = repo or default_repo()
        send = runner or subprocess.run
        path = re.compile(rf"repos/{re.escape(self.repo)}/issues(\?[^\s]*|/\d+/comments)")

        def guarded(args, **kwargs):
            words = list(args)[2:]
            targets = [word for word in words if path.fullmatch(word)]
            fields = "-f" in words
            if (list(args)[:2] != ["gh", "api"] or len(targets) != 1
                    or not all(word in targets or SAFEWORDS.fullmatch(word) for word in words)
                    or (fields and ["--method", "GET"] != words[:2])):
                raise GhError("a migration plan may only read this repository's issues")
            return send(args, **kwargs)

        self._gh = LiveGh(repo=self.repo, runner=guarded)

    def labelled(self, label: str) -> list[dict]:
        """Every issue with *label*, open and closed. An unproven end of the list raises GhError."""
        return [row for row in self._gh.list_issues("all", labels=label) if not row.get("pull_request")]

    def list_comments(self, number: int) -> list[dict]:
        return self._gh.list_comments(number)


def readLegacy(gh) -> dict:
    """The snapshot ``inspect_history`` expects, without the unrelated open issues."""
    releases, bootstraps = gh.labelled("upstream:release"), gh.labelled("upstream:bootstrap")
    if not releases or not bootstraps:
        raise PlanRefused("the watcher issue history came back empty; refusing to plan from it")
    known = {row["number"] for row in releases}
    bootstraps = [row for row in bootstraps if row["number"] not in known]
    return {"issues": [row for row in releases if row["state"] == "open"] + bootstraps,
            "closedUmbrellas": [row for row in releases if row["state"] != "open"],
            "children": gh.labelled("upstream:child")}


def textDigest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def commentRows(issue: dict, gh) -> list[dict]:
    """One bound line per comment. The text stays on GitHub and is referenced by its digest."""
    expected = issue.get("comments")
    if type(expected) is not int or expected < 0:
        raise PlanRefused(f"issue #{issue['number']} reports no comment count")
    rows = gh.list_comments(issue["number"]) if expected else []
    if len(rows) != expected:
        raise PlanRefused(f"issue #{issue['number']} reports {expected} comments but {len(rows)} were read")
    return [{"id": row["id"], "author": (row.get("user") or {}).get("login"),
             "byPerson": (row.get("user") or {}).get("type") != "Bot", "createdAt": row.get("created_at"),
             "updatedAt": row.get("updated_at"), "bodySha256": textDigest(row.get("body") or "")} for row in rows]


def registryPosition(payload: dict, repo: str, authority: dict) -> dict:
    """Where the registry stands today against the release this legacy issue proposed."""
    meta = authority.get(payload["skillId"])
    if meta is None:
        return {"position": "suite-not-in-registry"}
    upstream = meta.get("upstream") or {}
    now = {"version": upstream.get("version"), "releasedAt": upstream.get("releasedAt"),
           "repository": repository_batch._safe_authority_repo(payload["skillId"], authority)}
    if now["repository"] != repo:
        return {"position": "source-moved", **now}
    recorded = str(now["releasedAt"] or "")
    passed = now["version"] == payload["newVersion"] or recorded > str(payload.get("releasedAt") or "~")
    return {"position": "registry-is-past-it" if passed else "registry-is-behind-it", **now}


def childRows(issue: dict, children: list[dict]) -> list[dict]:
    """The intake issues that name this issue as their umbrella."""
    found = []
    for row in children:
        parent = PARENT.search(row.get("body") or "")
        if parent and int(parent.group(1)) == issue["number"]:
            found.append({"issue": row["number"], "state": row["state"], "title": row.get("title")})
    return sorted(found, key=lambda row: row["issue"])


def issueEntry(hold: dict, issue: dict, repo: str, live: dict, gh, authority: dict) -> dict:
    payload = hold["originalPayload"]
    facts = {key: payload[key] for key in FACTS if payload.get(key)}
    if "originalRecordRows" in hold:
        facts["candidates"] = hold["originalRecordRows"]
    comments = commentRows(issue, gh)
    return {"reference": hold, "url": issue.get("html_url"), "state": issue["state"],
            "stateReason": issue.get("state_reason"), "closedAt": issue.get("closed_at"),
            "updatedAt": issue.get("updated_at"), "labels": sorted(batch.label_names(issue)),
            "openedByWatcher": records.is_watcher_comment(issue),
            "comments": comments, "commentsSha256": canonical_hash({"comments": comments}),
            "registry": registryPosition(payload, repo, authority), "openFacts": facts,
            "children": childRows(issue, live["children"]),
            "proposal": {"disposition": "settle-by-reference", "contentEdits": "none",
                         "stateChange": "close" if issue["state"] == "open" else "none"}}


def numbers(values) -> str:
    return ", ".join(f"#{value}" for value in values)


def orderedSteps(openIssues: list[int], carry: list[int], openChildren: list[int], notes: list[int]) -> list[dict]:
    """The deployment order of ``envelope.migration_plan``, split into steps a person can check."""
    rehome = []
    if notes:
        rehome.append(f"Read the comments people left on {numbers(notes)} and move any open work to its own issue.")
    if openChildren:
        rehome.append(f"Settle the open intake issues {numbers(openChildren)}, which name a legacy umbrella.")
    if carry:
        rehome.append(f"Carry over the open facts of {numbers(carry)} listed in this packet.")
    close = (f"Close {numbers(openIssues)}. Change the state only. Do not edit a title, body, label or comment."
             if openIssues else "No legacy issue is open, so there is nothing to close.")
    rows = [
        ("Deploy readers that understand repository envelopes and hold legacy issues.", "nothing further", "none"),
        ("Review this packet and run --verify on it. The reviewer must not be its author.",
         "an independent reviewer", "none"),
        ("Approve this repository, these issue numbers and this packet digest, in writing, under founder/.",
         "the founder", "withdraw the ruling"),
        ("Write a reader change that treats exactly the approved issues as settled history, each only while its body "
         "still has the approved digest. An open issue keeps holding. This code does not exist yet.",
         "step 3", "none"),
        ("Run --verify right before merging that change, then merge it. If an issue changed, stop: a new packet and "
         "a new approval are needed.", "an independent review of step 4", "revert the pull request; the hold returns"),
        (" ".join(rehome) or "Nothing to move: no open fact, intake issue or comment by a person.", "step 5", "none"),
        (close, "step 6", "reopen them; the hold returns"),
        ("Let the next scheduled run create the one repository umbrella from a fresh poll.", "step 7",
         "close the new umbrella"),
        ("Check the result: one open umbrella, one finding per suite, every legacy body still at its digest in this "
         "packet, and a second run that writes nothing.", "step 8", "none"),
    ]
    return [{"order": order, "action": action, "needs": needs, "undo": undo}
            for order, (action, needs, undo) in enumerate(rows, 1)]


def rulingsNeeded(repo: str, openIssues: list[int], closedIssues: list[int]) -> list[dict]:
    rulings = []
    if openIssues:
        rulings.append({"scope": "open", "issues": openIssues, "question":
                        f"May the open legacy issues {numbers(openIssues)} of {repo} be settled by reference at the "
                        "body digests in this packet, and then closed without editing them?"})
    if closedIssues:
        rulings.append({"scope": "closed", "issues": closedIssues, "question":
                        f"May the closed legacy issues {numbers(closedIssues)} of {repo} stop holding the repository, "
                        "at the body digests in this packet?"})
    return rulings


def buildPacket(repo: str, live: dict, gh, authority: dict, *, observedAt: str, policy: dict | None = None,
                historicalLoader=repository_batch.historical_authority) -> dict:
    """One sealed proposal for *repo*. Raises instead of returning a partial plan."""
    repo = envelope.repository(repo)
    suites = sorted(name for name, meta in authority.items() if meta.get("suiteComponents")
                    and repository_batch._safe_authority_repo(name, authority) == repo)
    if not suites:
        raise PlanRefused(f"{repo} is not the release source of any suite in the registry")
    policy = repository_batch.policy_record() if policy is None else policy
    _found, holds, native = repository_batch.inspect_history(repo, live, gh, authority, policy, historicalLoader)
    if not holds:
        raise PlanRefused(f"{repo} has no legacy issue that holds it")
    if native:
        raise PlanRefused(f"{repo} already has repository umbrellas ({numbers(sorted(native))}) beside legacy issues")
    byNumber = {row["number"]: row for row in live["issues"] + live["closedUmbrellas"]}
    entries = [issueEntry(hold, byNumber[hold["issue"]], repo, live, gh, authority) for hold in holds]
    openIssues = [e["reference"]["issue"] for e in entries if e["state"] == "open"]
    closedIssues = [e["reference"]["issue"] for e in entries if e["state"] != "open"]
    carry = [e["reference"]["issue"] for e in entries if e["openFacts"]]
    notes = [e["reference"]["issue"] for e in entries
             if e["state"] == "open" and any(comment["byPerson"] for comment in e["comments"])]
    openChildren = sorted({c["issue"] for e in entries for c in e["children"] if c["state"] == "open"})
    alsoHeld = sorted({e["reference"]["currentReleaseRepository"] for e in entries
                       if e["reference"]["currentReleaseRepository"] not in (None, repo)})
    return envelope.seal({
        "packetVersion": 1, "kind": KIND, "status": STATUS, "writeReadiness": False, "repository": repo,
        "observedAt": observedAt, "bodyHashScheme": "raw_api_utf8", "heldSuites": suites,
        "alsoHeldRepositories": alsoHeld, "openIssues": openIssues, "closedIssues": closedIssues,
        "issuesWithOpenFacts": carry, "openChildren": openChildren,
        "openIssuesWithPeoplesComments": notes, "issues": entries,
        "steps": orderedSteps(openIssues, carry, openChildren, notes),
        "rulingsNeeded": rulingsNeeded(repo, openIssues, closedIssues)})


BOUND = ("reference", "state", "stateReason", "labels", "comments", "openFacts", "children")


def packetChanges(packet: dict, fresh: dict) -> list[str]:
    """What moved on the issues since *packet* was read. Registry progress alone is not a change."""
    old = {entry["reference"]["issue"]: entry for entry in packet["issues"]}
    new = {entry["reference"]["issue"]: entry for entry in fresh["issues"]}
    changes = [f"#{number} is no longer held" for number in sorted(set(old) - set(new))]
    changes += [f"#{number} is new" for number in sorted(set(new) - set(old))]
    for number in sorted(set(old) & set(new)):
        changes += [f"#{number} {key} changed" for key in BOUND if old[number][key] != new[number][key]]
    return changes


def checkPacket(packet) -> dict:
    if (not isinstance(packet, dict) or packet.get("kind") != KIND or packet.get("status") != STATUS
            or packet.get("packetVersion") != 1 or packet.get("writeReadiness") is not False
            or not isinstance(packet.get("issues"), list) or packet.get("payloadSha256") != canonical_hash(packet)):
        raise PlanRefused("not an intact legacy migration proposal")
    return packet


def cell(value) -> str:
    return str(value if value not in (None, "") else "none").replace("|", "\\|")


def renderPacket(packet: dict) -> str:
    """Markdown for one packet. The JSON stays the record; this only shows it."""
    checkPacket(packet)
    also = (f" A suite named in them has moved, so they also hold {', '.join(f'`{r}`' for r in packet['alsoHeldRepositories'])}."
            if packet["alsoHeldRepositories"] else "")
    lines = [f"## `{packet['repository']}`", "",
             "**Proposal, not an approval.** Nothing in this section has been carried out.", "",
             f"- Packet digest: `{packet['payloadSha256']}`",
             f"- Read at: {packet['observedAt']}",
             f"- Suites that cannot get an umbrella: {', '.join(f'`{s}`' for s in packet['heldSuites'])}",
             f"- Legacy issues: {len(packet['openIssues'])} open, {len(packet['closedIssues'])} closed.{also}",
             f"- Legacy issues with open facts to carry over: {numbers(packet['issuesWithOpenFacts']) or 'none'}",
             f"- Open intake issues under them: {numbers(packet['openChildren']) or 'none'}",
             f"- Open legacy issues with comments by people: {numbers(packet['openIssuesWithPeoplesComments']) or 'none'}", "",
             "### Rulings needed", ""]
    lines += [f"{order}. {ruling['question']}" for order, ruling in enumerate(packet["rulingsNeeded"], 1)]
    lines += ["", "### Steps, in order", "", "| Step | Action | Needs | Undo |", "|---|---|---|---|"]
    lines += [f"| {s['order']} | {cell(s['action'])} | {cell(s['needs'])} | {cell(s['undo'])} |" for s in packet["steps"]]
    lines += ["", "### Issues", "",
              "| Issue | State | Suite | Proposed version | Registry today | Comments | Body SHA-256 (raw API bytes) |",
              "|---|---|---|---|---|---|---|"]
    for entry in packet["issues"]:
        ref, now = entry["reference"], entry["registry"]
        today = f"{cell(now.get('version'))} ({now['position'].replace('-', ' ')})"
        lines.append(f"| #{ref['issue']} | {entry['state']} | `{cell(ref['legacyNamedId'])}` | "
                     f"{cell(ref['originalPayload']['newVersion'])} | {today} | {len(entry['comments'])} | "
                     f"`{ref['bodySha256']}` |")
    return "\n".join(lines) + "\n"


def main(argv=None, *, gh=None, now=None, historicalLoader=repository_batch.historical_authority) -> int:
    parser = argparse.ArgumentParser(description="Plan a legacy umbrella migration. Never performs one.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--repository", action="append", metavar="OWNER/REPO")
    group.add_argument("--verify", type=Path, metavar="FILE", help="re-read the issues of a saved plan")
    parser.add_argument("--output", type=Path, metavar="FILE", help="write the JSON plan here instead of stdout")
    parser.add_argument("--markdown", type=Path, metavar="FILE", help="also write the plan as markdown")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 1
    if args.verify and (args.output or args.markdown):
        print("--verify writes no file", file=sys.stderr)
        return 1
    observedAt = (now or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        saved = [checkPacket(p) for p in json.loads(args.verify.read_text(encoding="utf-8"))["packets"]] if args.verify else []
        if args.verify and not saved:
            raise PlanRefused("the saved plan has no packet to verify")
        wanted = [packet["repository"] for packet in saved] or sorted(set(args.repository or []))
        gh = gh or ReadOnlyGh()
        authority = named_authority()
        live = readLegacy(gh)
        packets = [buildPacket(repo, live, gh, authority, observedAt=observedAt, historicalLoader=historicalLoader)
                   for repo in wanted]
    except (PayloadError, GhError, OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 3
    if args.verify:
        changes = [f"{old['repository']}: {change}" for old, new in zip(saved, packets)
                   for change in packetChanges(old, new)]
        for change in changes:
            print(change, file=sys.stderr)
        print("changed since it was planned; make a new plan" if changes else "unchanged since it was planned")
        return 3 if changes else 0
    text = json.dumps({"kind": KIND, "status": STATUS, "packets": packets}, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    if args.markdown:
        args.markdown.write_text("\n".join(renderPacket(packet) for packet in packets), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
