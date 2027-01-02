#!/usr/bin/env python3
"""Attribute every December registry change to the main-line merge that made it,
and record Trust Magnitude and star movement between the month-start baseline
and the source tip.

Local git only (no GitHub API). Record deltas come from the conductor's own
inventory diff (reconciliation.inventoryDelta of a baseline-only dry run);
trust movement comes from the committed Trust Ledger projection
(docs/graph/ledger/data.json) at both commits.

Usage (repo root): build-attribution.py <dry-run closeout-ledger.json> <out.json>
"""
import json
import re
import subprocess
import sys
from pathlib import Path

BASE = "cdc9c32ad14ccac24b8ff75cbc970113d9ba6e89"
TIP = "1a8b762439ccf2b525ce9c51bcd97df207188932"


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def paths(kind, rid):
    if kind == "named":
        return [f"registry/named/{rid}.md"]
    return [f"registry/nodes/basic/{rid}.json", f"registry/nodes/fusion/{rid}.json"]


def merges(kind, rid):
    out = []
    for line in git("log", "--first-parent", "--format=%H\t%cI\t%s", f"{BASE}..{TIP}", "--", *paths(kind, rid)).splitlines():
        sha, when, subj = line.split("\t", 2)
        m = re.search(r"(?:pull request|PR) #(\d+)", subj) or re.search(r"#(\d+)", subj)
        out.append({"mainCommit": sha[:12], "committedAt": when, "pr": int(m.group(1)) if m else None, "subject": subj[:140]})
    return out


def ledgerRows(rev):
    data = json.loads(git("show", f"{rev}:docs/graph/ledger/data.json"))
    return {r["skillId"]: r for r in data["rows"]}, data["summary"]


def main(dry, outPath):
    delta = json.load(open(dry))["reconciliation"]["inventoryDelta"]
    records = []
    for kind, key, change in (("generic", "genericsAdded", "added"), ("generic", "genericsRemoved", "removed"),
                              ("named", "namedAdded", "added"), ("named", "namedRemoved", "removed")):
        for rid in delta[key]:
            records.append({"kind": kind, "id": rid, "change": change, "merges": merges(kind, rid)})
    for kind, key in (("generic", "genericsChanged"), ("named", "namedChanged")):
        for ent in delta[key]:
            records.append({"kind": kind, "id": ent["id"], "change": "changed", "fields": ent["changedFields"], "merges": merges(kind, ent["id"])})
    unattributed = [r["kind"] + ":" + r["id"] for r in records if not r["merges"]]
    before, sb = ledgerRows(BASE)
    after, sa = ledgerRows(TIP)
    tm = []
    for sid in sorted(set(before) | set(after)):
        b, a = before.get(sid), after.get(sid)
        bt, at = (b or {}).get("tm"), (a or {}).get("tm")
        bg, ag = (b or {}).get("grade"), (a or {}).get("grade")
        bs, as_ = (b or {}).get("currentStars"), (a or {}).get("currentStars")
        if (bt, bg, bs) != (at, ag, as_):
            tm.append({"skillId": sid, "tmBefore": bt, "tmAfter": at, "gradeBefore": bg, "gradeAfter": ag, "publishedStarsBefore": bs, "publishedStarsAfter": as_})
    prs = sorted({m["pr"] for r in records for m in r["merges"] if m["pr"]})
    doc = {
        "base": BASE, "tip": TIP,
        "method": "git log --first-parent BASE..TIP -- <record path>; PR number from the merge subject",
        "counts": {k: (len(v) if isinstance(v, list) else v) for k, v in delta.items()},
        "attributedPrs": prs, "unattributed": unattributed,
        "records": records,
        "trustLedger": {"summaryBefore": sb, "summaryAfter": sa,
                        "rowsBefore": len(before), "rowsAfter": len(after),
                        "movedCount": len(tm), "moved": tm},
        "rankChanges": delta["rankChanges"],
        "evidenceDeltas": delta["evidenceDeltas"],
    }
    Path(outPath).write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("records", len(records), "unattributed", len(unattributed), unattributed[:10])
    print("prs", len(prs), "tm moved", len(tm), "ledger", len(before), "->", len(after))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
