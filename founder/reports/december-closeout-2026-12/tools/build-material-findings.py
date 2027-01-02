#!/usr/bin/env python3
"""Collect the material (P1/P2) findings of the December 2026 closeout sweep.

Sources, all committed under inputs/: the 13-D sweep findings at the source
tip, the calibration-drift scan (grade-mismatch dimension), the hosted Evidence
Health run (liveness; github.com is not reachable from the closeout sandbox),
and the November tip sweep (to mark carried findings). P3 placeholder-body
findings are counted, not listed here.
"""
import json
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, "src")
from gaia_cli.frozen import registryFrozenIds  # noqa: E402

D = "founder/reports/december-closeout-2026-12/inputs"
NOV = "founder/reports/november-closeout-2026-11/meta/inputs/sweep-13d-tip-817f029a8.json"


def items(v):
    return v.get("items", []) if isinstance(v, dict) else v


named = {}
for p in Path("registry/named").glob("*/*.md"):
    m = re.match(r"^---\n(.*?)\n---", p.read_text(), re.S)
    meta = yaml.safe_load(m.group(1)) if m else {}
    named[meta.get("id") or f"{p.parent.name}/{p.stem}"] = meta
frozen = registryFrozenIds(named.values(), Path("."))
sweep = json.load(open(f"{D}/sweep-13d-1a8b7624.findings.json"))
drift = json.load(open(f"{D}/calibration-drift-head-1a8b7624.json"))
nov = json.load(open(NOV))
novt = {(k, it.get("target")) for k, v in nov["findings"].items() for it in items(v)}
out = []


def add(dim, target, prio, reason, src):
    out.append({
        "findingId": f"DEC-2026-12-{len(out) + 1:03d}", "dimension": dim, "targetId": target,
        "priority": prio, "reason": reason, "sources": src,
        "carriedFromNovember": (dim, target) in novt or (dim == "grade-mismatch" and ("unbacked-star", target) in novt) or dim == "grade-mismatch",
        "frozen": target in frozen,
    })


for k, v in sweep["findings"].items():
    if k == "placeholder-bodies":
        continue
    for it in items(v):
        add(k, it["target"], it["priority"], it["reason"], it.get("sources", []))
for dd in drift["drift"]:
    add("grade-mismatch", dd["skillId"], "P2",
        f"stored {dd['storedLevel']}, computed grade {dd['trustGrade']} (TM {dd['trustMagnitude']}) publishes {dd['publishedTarget']} ({dd['direction']}); present at month start (tolerated drift)",
        ["registry/named/" + dd["skillId"] + ".md"])
for line in open(f"{D}/evidence-health-issue-2833-2026-12-28.md"):
    if not line.startswith("| `"):
        continue
    c = [x.strip() for x in line.strip().strip("|").split("|")]
    sid, typ, code, url = c[0].strip("`"), c[1], c[3], c[4]
    if typ == "links.github" and sid in named:
        add("liveness", sid, "P1", f"links.github HTTP {code} on {url} (hosted Evidence Health run 52324344693, 2026-12-28)", [url])
json.dump({"sourceSha": "1a8b762439ccf2b525ce9c51bcd97df207188932", "count": len(out), "findings": out},
          open(f"{D}/material-findings.json", "w"), indent=1, ensure_ascii=False)
for r in out:
    print(r["findingId"], r["dimension"], r["targetId"], "frozen" if r["frozen"] else "", "carried" if r["carriedFromNovember"] else "NEW")
