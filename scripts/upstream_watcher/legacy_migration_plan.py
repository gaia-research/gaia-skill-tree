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
    python scripts/upstream_watcher/legacy_migration_plan.py --verify FILE [--expect-digest SHA256 ...]

The plan covers exactly the issues the writer holds, because the writer's own ``inspect_history``
selects them. Issues that a founder ruling settled (``legacy_settlement``) stay in the plan, so an
approved plan can still be verified after the ruling is in the code.

``--verify`` reads the same issues again, builds the plan afresh and fails when an issue changed or
the saved plan says something else. It prints the digest of each saved packet. Pass the approved
digest as ``--expect-digest`` to prove that the file is the approved one.

Exit codes: 0 plan written or verified, 1 bad arguments, 3 refused, changed or not the expected plan.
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

from scripts.upstream_watcher import batch, envelope, prechecks, records, repository_batch  # noqa: E402
from scripts.upstream_watcher.approval import PayloadError, canonical_hash, named_authority  # noqa: E402
from scripts.upstream_watcher.live import GhError, LiveGh, default_repo  # noqa: E402

KIND = "legacy-migration-proposal"
STATUS = "proposal-not-approval"
FACTS = ("componentAdds", "componentRemoves", "linkLiveness", "nameDrift", "candidates")
SAFEWORDS = re.compile(r"--method|GET|--include|-f|per_page=\d+|page=\d+")


PACKET_KEYS = frozenset({
    "packetVersion", "kind", "status", "writeReadiness", "repository", "observedAt", "bodyHashScheme", "heldSuites",
    "alsoHeld", "openIssues", "closedIssues", "issuesWithOpenFacts", "openChildren", "openIssuesWithPeoplesComments",
    "issuesNotOpenedByWatcher", "issues", "steps", "rulingsNeeded", "payloadSha256"})
# What --verify does not compare: the read time, and the two facts that move without a change to a legacy issue.
PACKET_MOVES = frozenset({"observedAt", "payloadSha256", "issues"})
ENTRY_MOVES = frozenset({"registry", "updatedAt"})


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
    """The snapshot ``inspect_history`` expects, without the unrelated issues."""
    releases, bootstraps = gh.labelled("upstream:release"), gh.labelled("upstream:bootstrap")
    if not releases or not bootstraps:
        raise PlanRefused("the watcher issue history came back empty; refusing to plan from it")
    children = gh.labelled("upstream:child")
    others = {row["number"]: row for row in children + bootstraps}
    for row in releases:
        others.pop(row["number"], None)
    return {"issues": [row for row in releases if row["state"] == "open"] + list(others.values()),
            "closedUmbrellas": [row for row in releases if row["state"] != "open"], "children": children}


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
    found = [{"issue": row["number"], "state": row["state"], "title": row.get("title")} for row in children
             if prechecks.umbrella_number_of(row.get("body")) == issue["number"]]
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
            "openedBy": (issue.get("user") or {}).get("login"), "openedByWatcher": records.is_watcher_comment(issue),
            "comments": comments, "commentsSha256": canonical_hash({"comments": comments}),
            "registry": registryPosition(payload, repo, authority), "openFacts": facts,
            "children": childRows(issue, live["children"]),
            "proposal": {"disposition": "settle-by-reference", "contentEdits": "none",
                         "stateChange": "close" if issue["state"] == "open" else "none"}}


def numbers(values) -> str:
    return ", ".join(f"#{value}" for value in values)


def named(values, kind: str = "") -> str:
    """``issue #1`` or ``closed legacy issues #1, #2``."""
    return f"{kind}{'issue' if len(values) == 1 else 'issues'} {numbers(values)}"


def alsoHeldRows(repo: str, holds: list[dict], inspect) -> list[dict]:
    """The other repositories these issues hold, and what else holds each.

    An issue holds the repository its release came from and the one its suite is in now. Only a row for the
    first kind has the ``movedFrom`` key, so a packet without such a row keeps its digest.
    """
    rows = []
    for key, mark in (("currentReleaseRepository", {}), ("repository", {"movedFrom": True})):
        for other in sorted({hold[key] for hold in holds} - {None, repo}):
            shared = [hold["issue"] for hold in holds if hold[key] == other]
            rest = sorted({hold["issue"] for hold in inspect(other)[1]} - set(shared))
            rows.append({"repository": other, "issues": shared, "otherLegacyIssues": rest, **mark})
    return rows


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
        ("Approve this repository, these issue numbers and this packet digest, in writing, under founder/. Answer "
         "each ruling in this packet.", "the founder", "withdraw the ruling"),
        ("Write a reader change that treats exactly the approved issues as settled history, only for the repositories "
         "the rulings name, and each only while its body still has the approved digest. An open issue keeps holding. "
         "This code does not exist yet.", "step 3", "none"),
        ("Run --verify right before merging that change, with the approved digest as --expect-digest, then merge it. "
         "If the digest or an issue differs, stop: a new packet and a new approval are needed.",
         "an independent review of step 4", "revert the pull request; the hold returns"),
        (" ".join(rehome) or "Nothing to move: no open fact, intake issue or comment by a person.", "step 5", "none"),
        (close, "step 6", "reopen them; the hold returns"),
        ("Let the next scheduled run create the one repository umbrella from a fresh poll.", "step 7",
         "close the new umbrella"),
        ("Check the result: one open umbrella, one finding per suite, every legacy body still at its digest in this "
         "packet, and a second run that writes nothing.", "step 8", "none"),
    ]
    return [{"order": order, "action": action, "needs": needs, "undo": undo}
            for order, (action, needs, undo) in enumerate(rows, 1)]


def rulingsNeeded(repo: str, openIssues: list[int], closedIssues: list[int], alsoHeld: list[dict]) -> list[dict]:
    """One question per thing the founder can answer separately. Each names the repository it would free."""
    rulings = []
    if openIssues:
        rulings.append({"scope": "open", "repository": repo, "issues": openIssues, "question":
                        f"May the {named(openIssues, 'open legacy ')} of {repo} be settled by reference at the body "
                        f"{'digest' if len(openIssues) == 1 else 'digests'} in this packet, and then closed without "
                        "any edit?"})
    if closedIssues:
        rulings.append({"scope": "closed", "repository": repo, "issues": closedIssues, "question":
                        f"May the {named(closedIssues, 'closed legacy ')} of {repo} stop holding {repo}, at the body "
                        f"{'digest' if len(closedIssues) == 1 else 'digests'} in this packet?"})
    for row in alsoHeld:
        rest = (f"Even then, {named(row['otherLegacyIssues'], 'legacy ')} would still hold it."
                if row["otherLegacyIssues"] else "No other legacy issue holds it.")
        rulings.append({"scope": "also-held", "repository": row["repository"], "issues": row["issues"], "question":
                        f"The suite named in {named(row['issues'])} has moved "
                        f"{'from' if row.get('movedFrom') else 'to'} {row['repository']}, so "
                        f"{'it holds' if len(row['issues']) == 1 else 'they hold'} that repository too. Once settled "
                        f"for {repo}, may {'it' if len(row['issues']) == 1 else 'they'} also stop holding "
                        f"{row['repository']}? {rest}"})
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

    def inspect(name):  # the last argument also lists the issues a ruling settled
        return repository_batch.inspect_history(name, live, gh, authority, policy, historicalLoader, True)
    found, holds, native = inspect(repo)
    if not holds:
        raise PlanRefused(f"{repo} has no legacy issue that holds it")
    if native:
        raise PlanRefused(f"{repo} already has repository umbrellas ({numbers(sorted(native))}) beside legacy issues")
    unfinished = [row["number"] for row in (found.canonical, *found.duplicates)
                  if row is not None and repository_batch.isPlaceholder(row)]
    if unfinished:
        raise PlanRefused(f"{repo} has a half-created repository umbrella ({numbers(unfinished)}) beside legacy issues")
    byNumber = {row["number"]: row for row in live["issues"] + live["closedUmbrellas"]}
    entries = [issueEntry(hold, byNumber[hold["issue"]], repo, live, gh, authority) for hold in holds]
    openIssues = [e["reference"]["issue"] for e in entries if e["state"] == "open"]
    closedIssues = [e["reference"]["issue"] for e in entries if e["state"] != "open"]
    carry = [e["reference"]["issue"] for e in entries if e["openFacts"]]
    notes = [e["reference"]["issue"] for e in entries
             if e["state"] == "open" and any(comment["byPerson"] for comment in e["comments"])]
    openChildren = sorted({c["issue"] for e in entries for c in e["children"] if c["state"] == "open"})
    alsoHeld = alsoHeldRows(repo, holds, inspect)
    return envelope.seal({
        "packetVersion": 1, "kind": KIND, "status": STATUS, "writeReadiness": False, "repository": repo,
        "observedAt": observedAt, "bodyHashScheme": "raw_api_utf8", "heldSuites": suites,
        "alsoHeld": alsoHeld, "openIssues": openIssues, "closedIssues": closedIssues,
        "issuesWithOpenFacts": carry, "openChildren": openChildren,
        "openIssuesWithPeoplesComments": notes,
        "issuesNotOpenedByWatcher": [e["reference"]["issue"] for e in entries if not e["openedByWatcher"]],
        "issues": entries,
        "steps": orderedSteps(openIssues, carry, openChildren, notes),
        "rulingsNeeded": rulingsNeeded(repo, openIssues, closedIssues, alsoHeld)})


def packetChanges(packet: dict, fresh: dict) -> list[str]:
    """Everything in which *packet* differs from a plan made now. Registry progress alone is not a change.

    The derived parts (steps, rulings, issue lists) are compared too. A saved plan that was edited and sealed again
    therefore fails here, even though its own digest is right.
    """
    old = {entry["reference"]["issue"]: entry for entry in packet["issues"]}
    new = {entry["reference"]["issue"]: entry for entry in fresh["issues"]}
    if len(old) != len(packet["issues"]):
        return ["an issue is listed twice"]
    changes = [f"#{number} is no longer held" for number in sorted(set(old) - set(new))]
    changes += [f"#{number} is new" for number in sorted(set(new) - set(old))]
    for number in sorted(set(old) & set(new)):
        keys = sorted((set(old[number]) | set(new[number])) - ENTRY_MOVES)
        changes += [f"#{number} {key} changed" for key in keys
                    if (key in old[number]) != (key in new[number]) or old[number][key] != new[number][key]]
    return changes + [f"{key} differs from a plan made now" for key in sorted(PACKET_KEYS - PACKET_MOVES)
                      if packet[key] != fresh[key]]


def registryNotes(packet: dict, fresh: dict) -> list[str]:
    """Where the registry's position against a legacy issue moved. Shown, because it can matter to the ruling."""
    was = {entry["reference"]["issue"]: entry.get("registry", {}).get("position") for entry in packet["issues"]}
    now = {entry["reference"]["issue"]: entry["registry"]["position"] for entry in fresh["issues"]}
    return [f"#{number} was {was[number]}, now {now[number]}" for number in sorted(set(was) & set(now))
            if was[number] != now[number]]


def checkPacket(packet) -> dict:
    if (not isinstance(packet, dict) or set(packet) != PACKET_KEYS
            or packet.get("kind") != KIND or packet.get("status") != STATUS
            or packet.get("packetVersion") != 1 or packet.get("writeReadiness") is not False
            or not isinstance(packet.get("issues"), list) or packet.get("payloadSha256") != canonical_hash(packet)):
        raise PlanRefused("not an intact legacy migration proposal")
    return packet


def readRecord(path: Path) -> list[dict]:
    """The packets of a saved plan. Anything the tool does not write itself is refused, not ignored."""
    record = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(record, dict) or set(record) != {"kind", "status", "packets"} or record["kind"] != KIND
            or record["status"] != STATUS or not isinstance(record["packets"], list) or not record["packets"]):
        raise PlanRefused("not a saved legacy migration proposal")
    return [checkPacket(packet) for packet in record["packets"]]


def cell(value) -> str:
    return str(value if value not in (None, "") else "none").replace("|", "\\|")


def renderPacket(packet: dict) -> str:
    """Markdown for one packet. The JSON stays the record; this only shows it."""
    checkPacket(packet)
    also = "".join(f" {len(row['issues'])} of them also {'hold' if len(row['issues']) > 1 else 'holds'} "
                   f"`{row['repository']}`, where their suite moved{' from' if row.get('movedFrom') else ''}."
                   for row in packet["alsoHeld"])
    foreign = packet["issuesNotOpenedByWatcher"]
    openers = sorted({str(e["openedBy"]) for e in packet["issues"] if not e["openedByWatcher"]})
    lines = [f"## `{packet['repository']}`", "",
             "**Proposal, not an approval.** Nothing in this section has been carried out.", "",
             f"- Packet digest: `{packet['payloadSha256']}`",
             f"- Read at: {packet['observedAt']}",
             f"- Suites that cannot get an umbrella: {', '.join(f'`{s}`' for s in packet['heldSuites'])}",
             f"- Legacy issues: {len(packet['openIssues'])} open, {len(packet['closedIssues'])} closed.{also}",
             f"- Legacy issues with open facts to carry over: {numbers(packet['issuesWithOpenFacts']) or 'none'}",
             f"- Open intake issues under them: {numbers(packet['openChildren']) or 'none'}",
             f"- Open legacy issues with comments by people: {numbers(packet['openIssuesWithPeoplesComments']) or 'none'}",
             "- Not opened by the watcher's own account: "
             + (f"{numbers(foreign)} (by {', '.join(f'`{name}`' for name in openers)})" if foreign else "none"), "",
             "### Rulings needed", ""]
    lines += [f"{order}. {ruling['question']}" for order, ruling in enumerate(packet["rulingsNeeded"], 1)]
    lines += ["", "### Steps, in order", "", "| Step | Action | Needs | Undo |", "|---|---|---|---|"]
    lines += [f"| {s['order']} | {cell(s['action'])} | {cell(s['needs'])} | {cell(s['undo'])} |" for s in packet["steps"]]
    lines += ["", "### Issues", "",
              "| Issue | State | Opened by | Suite | Proposed version | Registry today | Comments "
              "| Body SHA-256 (raw API bytes) |",
              "|---|---|---|---|---|---|---|---|"]
    for entry in packet["issues"]:
        ref, now = entry["reference"], entry["registry"]
        today = f"{cell(now.get('version'))} ({now['position'].replace('-', ' ')})"
        lines.append(f"| #{ref['issue']} | {entry['state']} | `{cell(entry['openedBy'])}` | `{cell(ref['legacyNamedId'])}` | "
                     f"{cell(ref['originalPayload']['newVersion'])} | {today} | {len(entry['comments'])} | "
                     f"`{ref['bodySha256']}` |")
    return "\n".join(lines) + "\n"


def digestArgument(value: str) -> str:
    if not envelope.SHA.fullmatch(value):
        raise argparse.ArgumentTypeError("a digest is 64 lower-case hexadecimal characters")
    return value


def verifySaved(saved: list[dict], fresh: list[dict], expected: list[str]) -> int:
    changes = [f"no packet in this file has the expected digest {digest}" for digest in expected
               if digest not in {packet["payloadSha256"] for packet in saved}]
    for old, new in zip(saved, fresh):
        checked = "is the expected digest" if old["payloadSha256"] in expected else "was not compared with an approved digest"
        print(f"{old['repository']}: {old['payloadSha256']} {checked}")
        for note in registryNotes(old, new):
            print(f"{old['repository']}: note: {note}")
        changes += [f"{old['repository']}: {change}" for change in packetChanges(old, new)]
    for change in changes:
        print(change, file=sys.stderr)
    print("changed since it was planned; make a new plan" if changes else "unchanged since it was planned")
    return 3 if changes else 0


def main(argv=None, *, gh=None, now=None, historicalLoader=repository_batch.historical_authority) -> int:
    parser = argparse.ArgumentParser(description="Plan a legacy umbrella migration. Never performs one.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--repository", action="append", metavar="OWNER/REPO")
    group.add_argument("--verify", type=Path, metavar="FILE", help="re-read the issues of a saved plan")
    parser.add_argument("--expect-digest", action="append", default=[], type=digestArgument, metavar="SHA256",
                        help="with --verify: fail unless the file holds a packet with this approved digest")
    parser.add_argument("--output", type=Path, metavar="FILE", help="write the JSON plan here instead of stdout")
    parser.add_argument("--markdown", type=Path, metavar="FILE", help="also write the plan as markdown")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 1
    if args.verify and (args.output or args.markdown):
        print("--verify writes no file", file=sys.stderr)
        return 1
    if args.expect_digest and not args.verify:
        print("--expect-digest needs --verify", file=sys.stderr)
        return 1
    observedAt = (now or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        saved = readRecord(args.verify) if args.verify else []
        wanted = [packet["repository"] for packet in saved] or sorted(set(args.repository or []))
        gh = gh or ReadOnlyGh()
        authority = named_authority()
        live = readLegacy(gh)
        packets = [buildPacket(repo, live, gh, authority, observedAt=observedAt, historicalLoader=historicalLoader)
                   for repo in wanted]
        if args.verify:
            return verifySaved(saved, packets, args.expect_digest)
    except (PayloadError, GhError, OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 3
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
