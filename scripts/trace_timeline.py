#!/usr/bin/env python3
"""Trace a skill's rank history and backfill missing user-tree timeline events.

Rank changes (especially demotions) are frequently applied on the **registry
node** (``registry/named/<contrib>/<skill>.md`` ``timeline:``) without being
mirrored onto the contributor's **user tree**
(``skill-trees/<owner>/skill-tree.json``) — which is what the profile's Hero's
Journey and rank chart actually read. The result: a skill silently charts at its
old rank (e.g. a 3★→1★ demotion that never shows).

This tool reconciles the two. For a given skill (or every drifting skill) it:

  1. Reads the authoritative level-change events from the registry ``.md``
     timeline (``demote`` / ``rank_up``, parsing "from X★ to Y★").
  2. Appends any that are missing from the user tree (matched by
     ``skillId`` + ``timestamp`` + ``action``) — with ``previousValue`` /
     ``newValue`` so the rank chart plots them.
  3. Sets ``unlockedSkills[].level`` to the current registry level and rebuilds
     its ``levelHistory`` from the register event + level changes.

Use ``gaia dev timeline`` for one-off appends; this is the bulk auditor/fixer
behind the ``/gaia-trace-timeline`` skill and the ``validate_timelines`` gate.

Placeholder supersession is OPT-IN, per skill. When a registry node carries no
event explaining a rank, this tool synthesizes a "Reconciled to current registry
level ..." placeholder. Later the registry may document that transition, and
the placeholder may then be redundant -- but provenance cannot be inferred from
chronology and chain continuity alone (an undocumented real transition can look
identical to a stale placeholder). So default runs, including ``--all``, NEVER
remove a placeholder: they keep it, hold back the paired registry event so no
duplicate is written, and list the pair under "supersession candidates (needs
review)". A human reviews the pair and then names the skill with
``--supersede <owner/skill>[,...]`` (plus ``--apply`` to write). Removal still
requires the same-slot / one-to-one / whole-chain guard to agree; the flag is
the provenance decision, the guard only refuses unsafe ones.

Usage:
    python scripts/trace_timeline.py <handle/slug>      # dry-run trace
    python scripts/trace_timeline.py <handle/slug> --apply
    python scripts/trace_timeline.py --all              # dry-run every drift (+ candidates)
    python scripts/trace_timeline.py --all --apply      # fix every drift (never supersedes)
    python scripts/trace_timeline.py --supersede <owner/skill>[,...]          # dry-run
    python scripts/trace_timeline.py --supersede <owner/skill>[,...] --apply  # reviewed removal
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from gaia_cli.canonicalTransaction import guardCanonicalPath  # noqa: E402  pending-transaction guard

REPO_ROOT = Path(__file__).resolve().parent.parent
NAMED_JSON = REPO_ROOT / "registry" / "named-skills.json"
NAMED_DIR = REPO_ROOT / "registry" / "named"
TREES_DIR = REPO_ROOT / "skill-trees"

_FROM_TO = re.compile(r"from\s*(\d+)\D*\s*to\s*(\d+)", re.I)

# Exact details text of the placeholder this script synthesizes when the
# registry node carries no event explaining a rank. Matching it exactly keeps
# supersession from ever touching an event this script did not write.
_SYNTH_DETAILS = re.compile(
    r"^Reconciled to current registry level \d+★ "
    r"\(registry-side recalibration; no source event recorded\)\.$")


def _after(iso_ts: str) -> str:
    """Return an ISO-8601 timestamp one second after ``iso_ts`` (UTC 'Z')."""
    from datetime import datetime, timedelta, timezone
    s = (iso_ts or "").strip().strip("'\"").replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        dt = datetime(2026, 6, 2, tzinfo=timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return (dt + timedelta(seconds=1)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _norm(level) -> str:
    digits = "".join(c for c in str(level or "") if c.isdigit())
    return f"{digits}★" if digits else ""


def registry_levels() -> dict[str, str]:
    data = json.loads(NAMED_JSON.read_text(encoding="utf-8"))
    entries = [e for arr in (data.get("buckets") or {}).values() for e in arr]
    entries += data.get("awaitingClassification") or []
    return {e["id"]: _norm(e.get("level")) for e in entries if e.get("id")}


def _frontmatter(md_path: Path) -> str:
    m = re.search(r"^---\n(.*?)\n---", md_path.read_text(encoding="utf-8"), re.S)
    return m.group(1) if m else ""


def md_updated_at(skill_id: str) -> str:
    """Best-available timestamp for a registry node (its updatedAt), used to
    date a synthesized reconciliation event. Falls back to a fixed audit date."""
    md = find_md(skill_id)
    if md:
        m = re.search(r"^updatedAt:\s*(.+)$", _frontmatter(md), re.M)
        if m:
            ts = m.group(1).strip().strip("'\"")
            return ts if "T" in ts else ts + "T00:00:00Z"
    return "2026-06-02T00:00:00Z"


def find_md(skill_id: str) -> Path | None:
    """Locate the registry .md whose frontmatter id == skill_id."""
    handle = skill_id.split("/", 1)[0]
    d = NAMED_DIR / handle
    if not d.is_dir():
        return None
    for md in sorted(d.glob("*.md")):
        if re.search(rf"^id:\s*{re.escape(skill_id)}\s*$", _frontmatter(md), re.M):
            return md
    return None


def md_level_events(skill_id: str) -> list[dict]:
    """Return the registry node's level-change events for a skill, oldest first:
    [{timestamp, action, previousValue, newValue, details}]."""
    md = find_md(skill_id)
    if not md:
        return []
    fm = _frontmatter(md)
    block = re.search(r"\ntimeline:\n(.*?)(?:\n[A-Za-z_][\w-]*:\s|\Z)", fm, re.S)
    if not block:
        return []
    out: list[dict] = []
    # Split into "- timestamp:" records.
    for rec in re.split(r"\n(?=- timestamp:)", block.group(1)):
        ts = re.search(r"timestamp:\s*'?([^'\n]+)'?", rec)
        action = re.search(r"action:\s*(\w+)", rec)
        details = re.search(r"details:\s*(.+)", rec)
        if not (ts and action):
            continue
        act = action.group(1)
        if act not in ("demote", "rank_up"):
            continue
        det = (details.group(1).strip() if details else "")
        ft = _FROM_TO.search(det)
        if not ft:
            continue  # a demote/rank_up with no parseable "from X to Y" (e.g.
                      # "Origin status set to true") is not a real level change.
        out.append({"timestamp": ts.group(1).strip(), "action": act,
                    "previousValue": f"{ft.group(1)}★", "newValue": f"{ft.group(2)}★",
                    "details": det})
    out.sort(key=lambda e: e["timestamp"])
    return out


def _levelEvents(skill_id: str, timeline: list) -> list[dict]:
    """The skill's level-bearing events on the tree, chronologically sorted."""
    return sorted((e for e in timeline
                   if e.get("skillId") == skill_id and e.get("newValue")),
                  key=lambda e: str(e.get("timestamp", "")))


def _chainHolds(events: list[dict], current: str) -> bool:
    """True when every event after the first states a previousValue equal to the
    previous event's newValue and the run finishes at ``current``. A missing
    previousValue is a gap, never a pass. The first event (e.g. register) is
    unconstrained."""
    for prior, nxt in zip(events, events[1:]):
        start = _norm(nxt.get("previousValue"))
        if not start or start != _norm(prior.get("newValue")):
            return False
    return bool(events) and _norm(events[-1].get("newValue")) == current


def _evKey(ev: dict) -> tuple:
    return (str(ev.get("timestamp", "")), ev.get("action"))


def supersessionPairs(skill_id: str, timeline: list, current: str) -> list[tuple[dict, dict]]:
    """(placeholder, registry event) pairs the guard considers safe to supersede.

    These are CANDIDATES for human review, never removed automatically: see the
    module docstring. A reconciliation placeholder is paired with ONE specific
    registry-node event in the same chronological slot.

    A reconciliation placeholder (see ``_SYNTH_DETAILS``) stands in for a
    transition the registry did not yet document. A skill may legitimately
    repeat a transition, so a matching pair elsewhere in the registry timeline
    proves nothing. A placeholder P is removed only when ALL hold:

      * exactly one registry-node event D has P's identical prev->new pair AND
        lies strictly between the nearest non-placeholder level events before
        and after P (neighbours are tree or registry-node events other than D;
        a neighbour sharing P's timestamp, or no preceding neighbour, keeps P);
      * the links relied on are explicit and unbroken: preceding neighbour's
        newValue == D.previousValue, and D.newValue == the following neighbour's
        previousValue (or the current registry level when nothing follows);
      * D is claimed by no other placeholder (one-to-one);
      * the resulting timeline, as a whole, is an unbroken chain with every
        previousValue present that ends at the current registry level.

    Anything ambiguous yields no pair. The guard cannot prove provenance (an
    undocumented real transition can look identical to a stale placeholder);
    that decision belongs to the reviewer who passes ``--supersede``.
    """
    placeholders = [e for e in _levelEvents(skill_id, timeline)
                    if _SYNTH_DETAILS.match(str(e.get("details") or ""))]
    if not placeholders:
        return []
    documented = md_level_events(skill_id)
    dropIds = {id(e) for e in placeholders}
    pool: dict[tuple, dict] = {}
    for e in [x for x in _levelEvents(skill_id, timeline) if id(x) not in dropIds] + documented:
        pool.setdefault(_evKey(e), e)

    claims: dict[int, tuple] = {}
    for ph in placeholders:
        pts = str(ph.get("timestamp", ""))
        pair = (_norm(ph.get("previousValue")), _norm(ph.get("newValue")))
        if not pair[0] or not pair[1]:
            continue
        cands = []
        for d in documented:
            if (d["previousValue"], d["newValue"]) != pair:
                continue
            others = [e for k, e in pool.items() if k != _evKey(d)]
            if any(str(e.get("timestamp", "")) == pts for e in others):
                continue
            before = [e for e in others if str(e.get("timestamp", "")) < pts]
            after = [e for e in others if str(e.get("timestamp", "")) > pts]
            if not before:
                continue
            a = max(before, key=lambda e: str(e.get("timestamp", "")))
            b = min(after, key=lambda e: str(e.get("timestamp", ""))) if after else None
            if not str(a.get("timestamp", "")) < d["timestamp"]:
                continue
            if b is not None and not d["timestamp"] < str(b.get("timestamp", "")):
                continue
            if not _norm(a.get("newValue")) or _norm(a.get("newValue")) != d["previousValue"]:
                continue
            if b is not None:
                if not _norm(b.get("previousValue")) or _norm(b.get("previousValue")) != d["newValue"]:
                    continue
            elif d["newValue"] != current:
                continue
            cands.append(d)
        if len(cands) == 1:
            claims[id(ph)] = cands[0]

    used = [_evKey(d) for d in claims.values()]
    accepted = [ph for ph in placeholders
                if id(ph) in claims and used.count(_evKey(claims[id(ph)])) == 1]
    if not accepted:
        return []
    acceptedIds = {id(e) for e in accepted}
    retained = [e for e in _levelEvents(skill_id, timeline) if id(e) not in acceptedIds]
    haveKeys = {_evKey(e) for e in retained}
    combined = sorted(retained + [d for d in documented if _evKey(d) not in haveKeys],
                      key=lambda e: str(e.get("timestamp", "")))
    if not _chainHolds(combined, current):
        return []
    return [(ph, claims[id(ph)]) for ph in accepted]


def supersededSynth(skill_id: str, timeline: list, current: str) -> list[dict]:
    """The placeholders from ``supersessionPairs`` (guard-approved candidates)."""
    return [ph for ph, _ in supersessionPairs(skill_id, timeline, current)]


def _fmt(ev: dict) -> str:
    return (f"{ev.get('timestamp')}  {str(ev.get('action')):7} "
            f"{ev.get('previousValue')}→{ev.get('newValue')}")


def supersessionCandidates() -> list[tuple[str, dict, dict]]:
    """Every (skillId, placeholder, registry event) pair awaiting review."""
    reg = registry_levels()
    out: list[tuple[str, dict, dict]] = []
    for tree_path in sorted(TREES_DIR.glob("*/skill-tree.json")):
        tree = json.loads(tree_path.read_text(encoding="utf-8"))
        owner = tree.get("userId") or tree_path.parent.name
        timeline = tree.get("timeline", []) or []
        for entry in tree.get("unlockedSkills", []) or []:
            sid = entry.get("skillId", "")
            if "/" not in sid or sid.split("/", 1)[0] != owner or sid not in reg:
                continue
            out += [(sid, ph, d) for ph, d in supersessionPairs(sid, timeline, reg[sid])]
    return out


def reconcile(skill_id: str, apply: bool, supersede: bool = False) -> tuple[int, list[str]]:
    """Backfill one skill. Returns (events_changed, log_lines).

    Placeholders are never removed unless ``supersede`` is True (explicit,
    per-skill, human-reviewed). Otherwise guard-approved candidates are kept,
    their paired registry events are held back (no duplicate is written), and
    both are listed in the log for review."""
    owner = skill_id.split("/", 1)[0]
    tree_path = TREES_DIR / owner / "skill-tree.json"
    log: list[str] = []
    if not tree_path.exists():
        return 0, [f"  no user tree at {tree_path.relative_to(REPO_ROOT)}"]
    reg = registry_levels()
    current = reg.get(skill_id)
    if current is None:
        return 0, [f"  {skill_id} not in registry (removed/fused) — skipping"]

    tree = json.loads(tree_path.read_text(encoding="utf-8"))
    timeline = tree.setdefault("timeline", [])
    pairs = supersessionPairs(skill_id, timeline, current)
    superseded: list[dict] = []
    heldKeys: set[tuple] = set()
    approvedKeys: set[tuple] = set()  # registry events replacing a placeholder removed in THIS run
    if supersede:
        superseded = [ph for ph, _ in pairs]
        approvedKeys = {_evKey(d) for _, d in pairs}
        for ph, d in pairs:
            log.append(f"  {_fmt(ph)}  (superseded by reviewed --supersede; removing, "
                       f"paired with registry event {_fmt(d)})")
        if not pairs:
            log.append("  --supersede requested but the guard approved no pair; "
                       "placeholders kept")
        dropIds = {id(e) for e in superseded}
        if dropIds:
            timeline = [e for e in timeline if id(e) not in dropIds]
    else:
        for ph, d in pairs:
            heldKeys.add(_evKey(d))
            log.append(f"  supersession candidate (needs review): {_fmt(ph)}  <->  "
                       f"registry event {_fmt(d)}; kept. Re-run with "
                       f"--supersede {skill_id} to remove.")
    # Dedup against what is RETAINED: a superseded placeholder sharing
    # timestamp+action with its registry event must not suppress that event.
    have = {(e.get("skillId"), e.get("timestamp"), e.get("action")) for e in timeline}

    # Loose twin hold, independent of the full guard: while a placeholder
    # remains, any registry event with the same prev->new pair that is not yet
    # on the tree could be that placeholder's twin. Appending it would write the
    # duplicate under review, so it is held back even if the guard disagrees
    # (e.g. the registry level later changed). The placeholder stands in for it.
    # Exempt: an event that is the guard-approved replacement for a placeholder
    # removed in this run (another retained placeholder with the same pair must
    # not hold it back, or the placeholder would merely move).
    keptPlaceholders = [e for e in _levelEvents(skill_id, timeline)
                        if _SYNTH_DETAILS.match(str(e.get("details") or ""))]
    for ev in md_level_events(skill_id):
        if (skill_id, ev["timestamp"], ev["action"]) in have or _evKey(ev) in approvedKeys:
            continue
        for ph in keptPlaceholders:
            if (_norm(ph.get("previousValue")), _norm(ph.get("newValue"))) == (
                    ev["previousValue"], ev["newValue"]):
                heldKeys.add(_evKey(ev))
                if _evKey(ev) not in {_evKey(d) for _, d in pairs}:
                    log.append(f"  held: possible duplicate of placeholder {_fmt(ph)}: "
                               f"registry event {_fmt(ev)} not appended while the "
                               f"placeholder remains")
                break

    # Level events already on the tree (e.g. the register event) → starting point.
    tree_evs = _levelEvents(skill_id, timeline)
    tree_last = _norm(tree_evs[-1]["newValue"]) if tree_evs else None

    # Documented registry-node level changes, deduped against the tree.
    # A registry event paired with a kept candidate is held back: backfilling it
    # beside its placeholder would write the very duplicate under review.
    to_add = [ev for ev in md_level_events(skill_id)
              if (skill_id, ev["timestamp"], ev["action"]) not in have
              and _evKey(ev) not in heldKeys]

    # Does the documented record reach the current level? If not (an
    # undocumented registry-side recalibration), synthesize ONE clearly-labeled
    # reconciliation event so the timeline explains the rank.
    # Judge that against the combined, chronologically sorted run (tree events
    # plus backfill), not just the newest backfilled event: an older missing
    # event must not hide a later event already on the tree.
    combined = sorted(tree_evs + to_add, key=lambda e: str(e.get("timestamp", "")))
    reached = _norm(combined[-1]["newValue"]) if combined else None
    if reached != current:
        prev = reached or tree_last or "0★"
        act = "rank_up" if int(_norm(current).rstrip("★") or 0) > int(prev.rstrip("★") or 0) else "demote"
        # Date the reconciliation strictly AFTER every existing/added event for
        # this skill so it is the latest level the timeline records.
        prior_ts = ([e.get("timestamp", "") for e in tree_evs]
                    + [e["timestamp"] for e in to_add] + [md_updated_at(skill_id)])
        to_add.append({
            "timestamp": _after(max(prior_ts)), "action": act,
            "previousValue": prev, "newValue": current,
            "details": (f"Reconciled to current registry level {current} "
                        f"(registry-side recalibration; no source event recorded)."),
            "_synth": True,
        })

    for ev in to_add:
        log.append(f"  {ev['timestamp']}  {ev['action']:7} "
                   f"{ev['previousValue']}→{ev['newValue']}"
                   f"{'  (reconciled)' if ev.get('_synth') else '  (from registry node)'}")

    if apply and (to_add or superseded):
        tree["timeline"] = timeline
        for ev in to_add:
            timeline.append({k: v for k, v in ev.items() if k != "_synth"} | {"skillId": skill_id})
        timeline.sort(key=lambda e: str(e.get("timestamp", "")))
        # Rebuild the owned skill's level + levelHistory from its full event run.
        runs = sorted((e for e in timeline
                       if e.get("skillId") == skill_id and e.get("newValue")),
                      key=lambda e: str(e.get("timestamp", "")))
        for entry in tree.get("unlockedSkills", []):
            if entry.get("skillId") != skill_id:
                continue
            entry["level"] = current
            entry["levelHistory"] = [
                {"level": _norm(e["newValue"]),
                 "achievedAt": e["timestamp"],
                 "source": "demote" if e.get("action") == "demote" else "promotion"}
                for e in runs
            ]
        with guardCanonicalPath(tree_path):
            tree_path.write_text(json.dumps(tree, indent=2, ensure_ascii=False) + "\n",
                                 encoding="utf-8")
    return len(to_add) + len(superseded), log


def drifting_skills() -> list[str]:
    """Owned named skills whose tree level or timeline disagrees with registry."""
    reg = registry_levels()
    out: list[str] = []
    for tree_path in sorted(TREES_DIR.glob("*/skill-tree.json")):
        tree = json.loads(tree_path.read_text(encoding="utf-8"))
        owner = tree.get("userId") or tree_path.parent.name
        timeline = tree.get("timeline", []) or []
        for entry in tree.get("unlockedSkills", []) or []:
            sid = entry.get("skillId", "")
            if "/" not in sid or sid.split("/", 1)[0] != owner or sid not in reg:
                continue
            evs = sorted((e for e in timeline
                          if e.get("skillId") == sid and e.get("newValue")),
                         key=lambda e: str(e.get("timestamp", "")))
            tl = _norm(evs[-1]["newValue"]) if evs else None
            if _norm(entry.get("level")) != reg[sid] or tl != reg[sid]:
                out.append(sid)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("skill_id", nargs="?", help="handle/slug to trace")
    ap.add_argument("--all", action="store_true", help="trace every drifting skill")
    ap.add_argument("--apply", action="store_true", help="write the backfill (else dry-run)")
    ap.add_argument("--supersede", action="append", default=[], metavar="OWNER/SKILL[,...]",
                    help="opt in, per named skill, to removing a guard-approved "
                         "reconciliation placeholder its registry event replaces. "
                         "Provenance cannot be inferred, so default and --all "
                         "runs never remove placeholders.")
    args = ap.parse_args()
    supersede = [x.strip() for chunk in args.supersede for x in chunk.split(",") if x.strip()]

    if not args.skill_id and not args.all and not supersede:
        ap.error("provide a <handle/slug>, --all, or --supersede <owner/skill>")

    targets = drifting_skills() if args.all else ([args.skill_id] if args.skill_id else [])
    for sid in supersede:
        if sid not in targets:
            targets.append(sid)

    total = 0
    for sid in targets:
        print(f"\n● {sid}  (current registry level: {registry_levels().get(sid, '?')})")
        added, log = reconcile(sid, args.apply, supersede=sid in supersede)
        for line in log:
            print(line)
        total += added
    if not targets:
        print("No drifting skills — every timeline already explains its rank.")
    else:
        verb = "Changed" if args.apply else "Would change"
        print(f"\n{verb} {total} timeline event(s) (appended or superseded) across {len(targets)} skill(s).")
        if not args.apply and total:
            print("Re-run with --apply to write them, then `gaia docs build`.")

    if args.all:
        cands = [c for c in supersessionCandidates() if c[0] not in supersede]
        if cands:
            print(f"\nSupersession candidates (needs review): {len(cands)} placeholder(s) "
                  f"across {len({c[0] for c in cands})} skill(s). Never removed by default.")
            for sid, ph, d in cands:
                print(f"  {sid}\n    placeholder:    {_fmt(ph)}\n    registry event: {_fmt(d)}")
            print("Review each pair, then: python scripts/trace_timeline.py "
                  "--supersede <owner/skill> --apply")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
