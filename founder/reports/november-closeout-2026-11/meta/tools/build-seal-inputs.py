#!/usr/bin/env python3
"""Refresh the November closeout conductor inputs for the final seal.

Run from the worktree root.

  prepare: turn raw captures into committed receipts
    build-seal-inputs.py prepare --gh-pr <pr-list.json> --gh-issue <issue-list.json> \
        --gh-at <UTC> --sweep <scratch findings.json> --sweep-at <UTC>
  build: rewrite meta/inputs/inputs-2026-11.json from the tip copy plus the receipts
    build-seal-inputs.py build

Rules:
- The base inputs file is always read from TIP with `git show`, so a rerun is idempotent.
- Record changes are read from local git: first-parent commits BASE..TIP, `git diff -M`
  against the first parent, PR numbers from merge subjects. No GitHub API.
- Founder rulings and their execution come from the dispositions ledger
  (founder-decisions-2026-11-30-dispositions.json), which is regenerated at TIP first.
- Founder-gated items stay held. Nothing is marked approved without a recorded ruling.
"""
import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone

import yaml

TIP = "817f029a804f0d0f9245fc5a4707019b010bc873"
BASE = "3bc5241b1f0a1f0d53cb43f15c0a5a4a2c8c9dcd"  # provisional run sourceSha (checkpoint.json)
CUTOFF = "2026-12-02T09:30:00Z"
PREV_CHECK = "2026-11-27T21:40:29Z"  # activitySources.checkedAtUtc in the TIP inputs
FOUNDER = "founder (mbtiongson1)"

META = "founder/reports/november-closeout-2026-11/meta"
INPUTS = f"{META}/inputs/inputs-2026-11.json"
LEDGER = f"{META}/founder-decisions-2026-11-30-dispositions.json"
GH_SNAP = f"{META}/inputs/gh-snapshot-2026-12-02.json"
SWEEP_TIP = f"{META}/inputs/sweep-13d-tip-817f029a8.json"
SWEEP_PREV = f"{META}/inputs/sweep-13d-canonical.json"
RECEIPTS = f"{META}/inputs/seal-receipts-2026-12-02.json"
REKEY = f"{META}/inputs/seal-rekey-2026-12-02.json"
CAMPAIGN = "founder/handovers/2026-11-november-closeout/CAMPAIGN.md"
REPO_URL = "https://github.com/gaia-research/gaia-skill-tree"


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def gitShow(rev, path):
    res = subprocess.run(["git", "show", f"{rev}:{path}"], capture_output=True, text=True)
    return res.stdout if res.returncode == 0 else None


def utc(iso):
    return datetime.fromisoformat(iso).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def dump(path, obj):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


# ---------------------------------------------------------------- prepare

def prepare(args):
    prs = json.load(open(args.gh_pr))
    issues = json.load(open(args.gh_issue))
    snap = {
        "capturedAtUtc": args.gh_at,
        "calls": [
            "gh pr list --repo gaia-research/gaia-skill-tree --state all --limit 200 --json number,title,state,baseRefName,headRefName,createdAt,mergedAt,closedAt,mergeCommit,url,isDraft",
            "gh issue list --repo gaia-research/gaia-skill-tree --state all --limit 200 --json number,title,state,createdAt,closedAt,updatedAt,url,labels",
        ],
        "coverage": {
            "prs": {"count": len(prs), "minNumber": min(p["number"] for p in prs), "maxNumber": max(p["number"] for p in prs), "oldestCreatedAt": min(p["createdAt"] for p in prs)},
            "issues": {"count": len(issues), "minNumber": min(i["number"] for i in issues), "maxNumber": max(i["number"] for i in issues), "oldestCreatedAt": min(i["createdAt"] for i in issues)},
            "limit": "Capped at 200 each, newest first. PRs before #%d and issues before #%d are outside the snapshot." % (min(p["number"] for p in prs), min(i["number"] for i in issues)),
        },
        "prs": [
            {
                "number": p["number"], "title": p["title"], "state": p["state"], "base": p["baseRefName"],
                "head": p["headRefName"], "createdAt": p["createdAt"], "mergedAt": p.get("mergedAt"),
                "closedAt": p.get("closedAt"), "mergeCommit": (p.get("mergeCommit") or {}).get("oid"),
                "url": p["url"], "isDraft": p.get("isDraft"),
            }
            for p in sorted(prs, key=lambda x: x["number"])
        ],
        "issues": [
            {
                "number": i["number"], "title": i["title"], "state": i["state"], "createdAt": i["createdAt"],
                "closedAt": i.get("closedAt"), "url": i["url"], "labels": [l["name"] for l in i.get("labels", [])],
            }
            for i in sorted(issues, key=lambda x: x["number"])
        ],
    }
    dump(GH_SNAP, snap)

    raw = json.load(open(args.sweep))
    prev = json.load(open(SWEEP_PREV))
    dims = list(prev["dimensions"].keys())
    findings = {}
    for dim in dims:
        if dim == "liveness":
            findings[dim] = prev["findings"].get(dim, [])
        else:
            findings[dim] = raw["findings"].get(dim, {}).get("items", [])
    out = {
        "generator": "scripts/run_meta_sweep.py at %s, run in a scratch copy (git archive of registry/, src/, scripts/, docs/graph/named/) with check_liveness replaced by an empty result" % TIP[:9],
        "sourceSha": TIP,
        "runAtUtc": args.sweep_at,
        "linkProbing": "disabled (Lead ruling 2026-12-02: no burst to github.com)",
        "livenessCarriedFrom": {"file": SWEEP_PREV, "runAtUtc": "2026-11-27T15:57:00Z", "findings": len(findings["liveness"])},
        "frozenCount": None,
        "snapshot": raw.get("snapshot"),
        "dimensions": {dim: len(findings[dim]) for dim in dims},
        "dimensionSource": {dim: ("carried-2026-11-27" if dim == "liveness" else "tip-run") for dim in dims},
        "totalFindings": sum(len(v) for v in findings.values()),
        "findings": findings,
    }
    sys.path.insert(0, "src")
    from gaia_cli.frozen import frozenIds  # noqa: E402
    metas = []
    for path in git("ls-tree", "-r", "--name-only", TIP, "registry/named").split():
        if path.endswith(".md"):
            text = gitShow(TIP, path)
            if text and text.startswith("---"):
                fm = yaml.safe_load(text.split("---", 2)[1])
                if isinstance(fm, dict) and "id" in fm:
                    metas.append(fm)
    out["frozenCount"] = len(frozenIds(metas))
    dump(SWEEP_TIP, out)
    print(json.dumps({"gh": snap["coverage"], "sweep": out["dimensions"], "frozen": out["frozenCount"]}, indent=1))


# ---------------------------------------------------------------- rekey

def recordId(rev, path):
    text = gitShow(rev, path)
    if text is None:
        return None
    if path.startswith("registry/nodes/") and path.endswith(".json"):
        return "generic:" + json.loads(text)["id"]
    if path.startswith("registry/named/") and path.endswith(".md") and text.startswith("---"):
        fm = yaml.safe_load(text.split("---", 2)[1])
        if isinstance(fm, dict) and "id" in fm:
            return "named:" + fm["id"]
    return None


def rekey():
    commits = git("rev-list", "--first-parent", "--reverse", f"{BASE}..{TIP}").split()
    events = []
    for sha in commits:
        subject, when = git("show", "-s", "--format=%s%n%cI", sha).strip().split("\n")
        m = re.match(r"Merge pull request #(\d+)", subject)
        pr = int(m.group(1)) if m else None
        diff = git("diff", "--name-status", "-M", f"{sha}^1", sha, "--", "registry/nodes", "registry/named")
        for line in diff.splitlines():
            parts = line.split("\t")
            status = parts[0]
            if status.startswith("R"):
                oldPath, newPath = parts[1], parts[2]
            elif status == "D":
                oldPath, newPath = parts[1], None
            elif status == "A":
                oldPath, newPath = None, parts[1]
            else:
                oldPath = newPath = parts[1]
            oldId = recordId(f"{sha}^1", oldPath) if oldPath else None
            newId = recordId(sha, newPath) if newPath else None
            if oldId is None and newId is None:
                continue
            events.append({
                "commit": sha, "pr": pr, "subject": subject, "atUtc": utc(when), "status": status[0],
                "oldPath": oldPath, "newPath": newPath, "oldKey": oldId, "newKey": newId,
            })
    return commits, events


def eventLabel(ev):
    who = f"PR #{ev['pr']}" if ev["pr"] else f"commit {ev['commit'][:9]} ({ev['subject'][:60]})"
    verb = {"M": "modified", "A": "added", "D": "deleted", "R": "renamed"}[ev["status"]]
    extra = f" from {ev['oldKey']}" if ev["status"] == "R" and ev["oldKey"] != ev["newKey"] else ""
    return f"{verb}{extra} by {who}, merged {ev['atUtc']} ({ev['commit'][:9]})"


# ---------------------------------------------------------------- build

def rulingRef(entry):
    refs = []
    for r in entry.get("founderRulings", []):
        refs.append(f"{r.get('source')} [{r.get('recordedAt')}]")
    return "; ".join(refs)


def executionText(entry):
    parts = []
    for ex in entry.get("execution", []):
        if ex.get("pr"):
            parts.append(f"PR #{ex['pr']} merged {ex.get('mergedAtUtc')} ({str(ex.get('mergeSha'))[:9]}): {ex.get('effect')}")
        else:
            parts.append(str(ex.get("effect") or ex))
    return "; ".join(parts)


def build(args):
    base = json.loads(gitShow(TIP, INPUTS))
    ledger = json.load(open(LEDGER))
    assert ledger["sourceCommit"] == TIP, "regenerate the dispositions ledger at TIP first"
    snap = json.load(open(GH_SNAP))
    sweep = json.load(open(SWEEP_TIP))
    rec = json.load(open(RECEIPTS))
    tip9 = TIP[:9]

    # ---- dispositions
    commits, events = rekey()
    current = set()
    for path in git("ls-tree", "-r", "--name-only", TIP, "registry/nodes", "registry/named").split():
        key = recordId(TIP, path)
        if key:
            current.add(key)
    old = base["dispositions"]
    byNew, byOld = {}, {}
    for ev in events:
        if ev["newKey"]:
            byNew.setdefault(ev["newKey"], []).append(ev)
        if ev["oldKey"] and ev["status"] in "DR" and ev["oldKey"] != ev["newKey"]:
            byOld.setdefault(ev["oldKey"], []).append(ev)

    def lineage(key, seen=None):
        """Events for key, plus events of keys it was renamed from."""
        seen = seen or set()
        if key in seen:
            return []
        seen.add(key)
        evs = list(byNew.get(key, []))
        for ev in list(evs):
            if ev["status"] == "R" and ev["oldKey"] and ev["oldKey"] != key:
                evs = lineage(ev["oldKey"], seen) + evs
        return evs

    newDisp, changed = {}, {}
    for key in sorted(current):
        evs = lineage(key)
        if not evs:
            if key not in old:
                sys.exit(f"no disposition and no change event for {key}")
            newDisp[key] = old[key]
            continue
        origins = [ev["oldKey"] for ev in evs if ev["status"] == "R" and ev["oldKey"] != ev["newKey"]]
        priorKey = key if key in old else next((k for k in origins if k in old), None)
        prior = old.get(priorKey) if priorKey else None
        prs = []
        for ev in evs:
            tag = f"PR#{ev['pr']}@{ev['commit'][:9]}" if ev["pr"] else f"commit@{ev['commit'][:9]}"
            if tag not in prs:
                prs.append(tag)
        newDisp[key] = {
            "disposition": "proposed-change",
            "proof": f"seal-2026-12-02:{key}:changed-after-{BASE[:9]}:" + ",".join(prs),
            "notes": "Changed after the provisional run (%s): %s. Prior disposition%s: %s. Re-read at seal tip %s (13-D sweep, dispositions ledger)." % (
                BASE[:9], "; ".join(eventLabel(ev) for ev in evs),
                f" (as {priorKey})" if priorKey and priorKey != key else "",
                (prior or {}).get("disposition", "none") if prior else "none (new key)", tip9),
        }
        changed[key] = {"events": evs, "priorKey": priorKey, "priorDisposition": (prior or {}).get("disposition")}
    gone = {}
    for key in sorted(set(old) - current):
        evs = byOld.get(key, [])
        if not evs:
            sys.exit(f"disposition key {key} has no record at TIP and no delete/rename event")
        gone[key] = [eventLabel(ev) + (f" -> {ev['newKey']}" if ev["newKey"] else "") for ev in evs]
    dump(REKEY, {
        "base": BASE, "tip": TIP, "method": "git rev-list --first-parent BASE..TIP; git diff --name-status -M <commit>^1 <commit> -- registry/nodes registry/named; ids read from file content at each side",
        "firstParentCommits": len(commits), "currentRecords": len(current), "baseDispositionKeys": len(old),
        "unchangedCarried": len([k for k in current if k not in changed]), "changedRecords": len(changed), "goneKeys": gone,
        "changed": {k: {"priorKey": v["priorKey"], "priorDisposition": v["priorDisposition"], "events": [eventLabel(e) for e in v["events"]]} for k, v in changed.items()},
    })

    # ---- intakeQueue
    items = {e["id"]: e for e in ledger["items"]}
    queue = []
    seenIds = set()
    for item in base["intakeQueue"]:
        hid = re.search(r"HOLD-\d+", item["receipt"]).group(0)
        seenIds.add(hid)
        entry = items[hid]
        item = dict(item)
        if entry["disposition"] in ("executed", "no-op"):
            if not rulingRef(entry):
                sys.exit(f"{hid} is {entry['disposition']} but has no recorded founder ruling")
            item["approvedBy"] = FOUNDER
            item["approvalRef"] = rulingRef(entry)
            if entry["disposition"] == "executed":
                item["notes"] += f" | Executed: {executionText(entry)}."
            else:
                item["notes"] += f" | No-op by founder ruling: {entry.get('notes') or 'no write needed'}."
        else:
            item["notes"] += f" | Still founder-gated at seal tip {tip9}: {entry.get('founderGate') or entry.get('notes')}."
        item["notes"] += f" (dispositions ledger {LEDGER} #{hid})"
        queue.append(item)
    for entry in ledger["items"]:
        if entry["id"] in seenIds:
            continue
        item = {
            "kind": "founder-ruling",
            "targetId": entry["target"],
            "notes": f"{entry['id']}: {entry.get('notes') or ''}".strip(),
            "receipt": f"founder-ruling-2026-11-{entry['id']}",
        }
        if entry["disposition"] in ("executed", "no-op") and rulingRef(entry):
            item["stage"] = "approved-consequence"
            item["approvedBy"] = FOUNDER
            item["approvalRef"] = rulingRef(entry)
            item["notes"] += (f" | Executed: {executionText(entry)}." if entry["disposition"] == "executed"
                              else " | No-op by founder ruling.")
        elif entry["disposition"] in ("executed", "no-op"):
            # Resolved by a PR before the founder packet: no founder ruling exists, so no approval is claimed.
            item["stage"] = "observation"
            item["notes"] += f" | No founder ruling recorded (none was asked). Executed: {executionText(entry)}."
        else:
            item["boundary"] = "policy-change"
            item["notes"] += f" | Still founder-gated at seal tip {tip9}: {entry.get('founderGate')}."
        item["notes"] += f" (dispositions ledger {LEDGER} #{entry['id']})"
        queue.append(item)
    base["intakeQueue"] = queue

    # ---- issuesAndPrs
    prs = {p["number"]: p for p in snap["prs"]}
    iss = {i["number"]: i for i in snap["issues"]}
    snapAt = snap["capturedAtUtc"]
    out, present = [], set()
    for item in base["issuesAndPrs"]:
        item = dict(item)
        m = re.match(r"(PR|issue|Issue)#(\d+)", item["targetId"])
        num = int(m.group(2))
        isPr = m.group(1) == "PR"
        present.add(("pr" if isPr else "issue", num))
        row = (prs if isPr else iss).get(num)
        if row is None:
            item["notes"] += f" | Not in the capped gh snapshot ({snapAt}); state carried from 2026-11-27."
        elif isPr:
            if row["state"] == "MERGED" and item["kind"] != "merged-pr" and row["mergedAt"] < CUTOFF:
                item["kind"] = "merged-pr"
                item["notes"] += f" | gh snapshot {snapAt}: merged {row['mergedAt']} into {row['base']} ({(row['mergeCommit'] or '')[:9]})."
            elif row["state"] == "CLOSED" and item["kind"] == "open-pr":
                item["kind"] = "closed-pr"
                item["notes"] += f" | gh snapshot {snapAt}: closed unmerged {row['closedAt']}."
        else:
            if row["state"] == "CLOSED" and item["kind"] == "open-issue" and row["closedAt"] < CUTOFF:
                item["kind"] = "closed-issue"
                item["notes"] += f" | gh snapshot {snapAt}: closed {row['closedAt']}."
        out.append(item)

    def inWindow(*stamps):
        return any(s and PREV_CHECK <= s < CUTOFF for s in stamps)

    for p in snap["prs"]:
        if ("pr", p["number"]) in present or not inWindow(p["createdAt"], p["mergedAt"], p["closedAt"]):
            continue
        if p["state"] == "MERGED" and p["mergedAt"] < CUTOFF:
            kind, tail = "merged-pr", f"merged {p['mergedAt']} into {p['base']} ({(p['mergeCommit'] or '')[:9]})"
        elif p["state"] == "CLOSED" and p["closedAt"] and p["closedAt"] < CUTOFF:
            kind, tail = "closed-pr", f"closed unmerged {p['closedAt']} (base {p['base']})"
        else:
            kind, tail = "open-pr", f"open at {snapAt} (base {p['base']}{', draft' if p.get('isDraft') else ''})"
        out.append({"kind": kind, "targetId": f"PR#{p['number']}", "url": p["url"],
                    "notes": f"{p['title']} | {tail}.", "receipt": f"gh-pr-{p['number']}-seal-2026-12-02"})
    for i in snap["issues"]:
        if ("issue", i["number"]) in present or not inWindow(i["createdAt"], i["closedAt"]):
            continue
        closed = i["state"] == "CLOSED" and i["closedAt"] and i["closedAt"] < CUTOFF
        out.append({"kind": "closed-issue" if closed else "open-issue", "targetId": f"issue#{i['number']}", "url": i["url"],
                    "notes": f"{i['title']} | {'closed ' + i['closedAt'] if closed else 'open at ' + snapAt}; labels: {', '.join(i['labels']) or 'none'}.",
                    "receipt": f"gh-issue-{i['number']}-seal-2026-12-02"})
    out.append({
        "kind": "open-issue", "targetId": "issue#1957", "url": f"{REPO_URL}/issues/1957",
        "notes": ("OPEN ITEM FOR THE FOUNDER, not executed. Founder answer 2026-12-02 (Steward A1 and support pieces): keep rule A1; "
                  "#1957 stays Class B and is to be closed through the issue-hygiene playbook with a note that it was curated as a "
                  "support piece of garrytan/gbrain. Lead finding the same day: the playbook cannot do it, because "
                  "founder/steward/POLICY.yaml has issueHygiene.writesEnabled: false and the executor closes only census-proven Class A "
                  "items. #1957 stays open; closing it is a founder action (human-review close with the support-piece note), or it "
                  "waits for issue-hygiene writes to be enabled. State taken from the campaign record; #1957 is older than the capped "
                  "gh issue snapshot."),
        "receipt": f"{CAMPAIGN}#founder-answer-2026-12-02-steward-a1-and-support-pieces",
    })
    base["issuesAndPrs"] = out

    # ---- stewardReceipts / upstreamUpdates
    base["stewardReceipts"] = list(base["stewardReceipts"]) + [
        {"targetId": "steward-issue-hygiene-1957",
         "notes": "Issue hygiene could not close #1957 (writesEnabled false; Class B). Recorded as an open founder item under issuesAndPrs.",
         "receipt": f"{CAMPAIGN}#lead-finding-2026-12-02-1957"},
        {"targetId": "steward-routine-trust-calibration-drift",
         "notes": "founder/steward/routines/trust-calibration-drift.md gained the 4★+ live-usage gate (bbd97c053, PR #2612, merged 2026-12-02T02:55:47Z). No other founder/steward change in the window (git log).",
         "receipt": "git-log-founder-steward-2026-11-27..817f029a8"},
    ]
    base["upstreamUpdates"] = list(base["upstreamUpdates"]) + [
        {"targetId": "upstream-window-2026-11-28..2026-12-02",
         "notes": f"No upstream:* issue created or closed between {PREV_CHECK} and {CUTOFF} in the capped gh issue snapshot; no change under founder/reports/upstream-backlog-2026-11, scripts/upstream_watcher or upstream workflows, and no upstream: frontmatter edit in registry/named (git log). The hosted upstream census was not re-run.",
         "receipt": f"{GH_SNAP}; git-log-upstream-2026-11-27..{tip9}"},
    ]

    # ---- metaFindings / metaSweep
    newFindings = rec["newFindings"]
    base["metaFindings"] = list(base["metaFindings"]) + [
        {"findingId": f["findingId"], "targetId": f["targetId"], "stage": "observation", "verified": False,
         "notes": f["notes"], "receipt": f"meta-finding-{f['findingId']}"} for f in newFindings]
    ms = dict(base["metaSweep"])
    ms["dimensionsRun"] = 13
    ms["receipt"] = (
        f"seal-meta-sweep-13d-{tip9}-{sweep['runAtUtc']} (receipts: {SWEEP_TIP}, {RECEIPTS}). LIMITATION: link probing was "
        "switched off for this run (Lead ruling 2026-12-02, no burst to github.com); the liveness dimension carries the "
        f"2026-11-27 results ({sweep['livenessCarriedFrom']['findings']} findings, {SWEEP_PREV}). The other 12 dimensions ran at {tip9}. "
        "Earlier receipts: founder/reports/november-closeout-2026-11/meta/inputs/sweep-13d-canonical.json, "
        "founder/reports/november-closeout-2026-11/meta/inputs/phase2-2-independent-verification.json")
    ms["independentVerifications"] = list(ms["independentVerifications"]) + [
        {"findingId": f["findingId"], "targetId": f["targetId"], "verifier": f["verifier"], "outcome": f["outcome"],
         "receipt": f"iv-2026-11-{f['findingId']}"} for f in newFindings]
    base["metaSweep"] = ms

    # ---- publicSurfaceVerification
    pv = rec["preview"]
    base["publicSurfaceVerification"] = {
        "desktopCaptured": True, "mobileCaptured": True, "captureKind": "live-browser",
        "receipt": f"{META}/rendered-verification.md",
        "previewUrl": pv["url"],
        "limitation": pv["limitation"],
    }

    # ---- activitySources
    a = rec["activityCheckedAtUtc"]
    base["activitySources"] = {
        "upstreamUpdates": {"checked": True, "checkedAtUtc": a["upstreamUpdates"], "receipt": f"{GH_SNAP} (upstream:* labels); git log of upstream paths 2026-11-27..{tip9}"},
        "challengerLeads": {"checked": True, "checkedAtUtc": a["challengerLeads"], "receipt": f"git log founder/steward/decisions 2026-11-27..{tip9} (no new issue-question decisions); {GH_SNAP}"},
        "metaFindings": {"checked": True, "checkedAtUtc": a["metaFindings"], "receipt": f"{SWEEP_TIP}; {RECEIPTS}#newFindings"},
        "intakeQueue": {"checked": True, "checkedAtUtc": a["intakeQueue"], "receipt": LEDGER},
        "issuesAndPrs": {"checked": True, "checkedAtUtc": a["issuesAndPrs"], "receipt": GH_SNAP},
        "stewardReceipts": {"checked": True, "checkedAtUtc": a["stewardReceipts"], "receipt": f"git log founder/steward 2026-11-27..{tip9}; {CAMPAIGN}"},
    }

    base["dispositions"] = newDisp
    dump(INPUTS, base)
    from collections import Counter
    print(json.dumps({
        "dispositions": dict(Counter(v["disposition"] for v in newDisp.values())), "records": len(current),
        "changed": len(changed), "gone": len(gone),
        "intakeQueue": len(queue), "approved": sum(1 for q in queue if q.get("approvedBy")),
        "notApproved": sum(1 for q in queue if not q.get("approvedBy")),
        "issuesAndPrs": len(out), "metaFindings": len(base["metaFindings"]),
        "independentVerifications": len(ms["independentVerifications"]),
    }, indent=1))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--gh-pr", required=True)
    p.add_argument("--gh-issue", required=True)
    p.add_argument("--gh-at", required=True)
    p.add_argument("--sweep", required=True)
    p.add_argument("--sweep-at", required=True)
    sub.add_parser("build")
    args = ap.parse_args()
    prepare(args) if args.cmd == "prepare" else build(args)


if __name__ == "__main__":
    main()
