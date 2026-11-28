"""
scripts.upstream_watcher.trace_ledger: the upstream trace ledger (F9): memory, digest, packets and Steward manifest.

Correctness is stateless: every proven verdict comes from evidence read in the same run. The previous ledger is
optional memory, used only for the blob-name cache, the content-changed delta, first-seen repository ids and the
availability probe clock. Losing it is conservative: probe clocks restart at t0 (escalation is delayed, never
sped up), the cache is rebuilt and deltas read "first observation".

The probe clock is the existing ``challenge_watch.process_availability_probe`` (t0, +24h, +72h). A single 404 is
never degradation; only three failed probes across 72 hours make a ``hold``. A transient read (429, 5xx,
rate-limited 403) makes a row ``unobserved`` and counts no probe step.
"""

from __future__ import annotations

import hashlib
import html
import json
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

from scripts.upstream_watcher.challenge_watch import (
    ChallengeComparator,
    ChallengeTarget,
    ValidatedChallenge,
    WatchLedger,
    process_availability_probe,
)
from scripts.upstream_watcher.prechecks import normalize_blob
from scripts.upstream_watcher.trace_classify import AUTO, HOLD, INFO, rowDigest, settle, storedRepoId
from scripts.upstream_watcher.transport import Clock, Response

SCHEMA_VERSION = "gaia-upstream-trace/v1"
MANIFEST_SCHEMA = "gaia-upstream-trace-steward/v1"
AUTONOMY_ORDER = (AUTO, HOLD, INFO)
PROBED_CLASSES = ("repo-unreachable", "path-vanished-unexplained")


def probeChallenge(row: dict, now: str) -> ValidatedChallenge:
    link = row.get("link") or {}
    skillId = row["skillId"]
    return ValidatedChallenge(
        challenge_id=f"trace:{skillId}", claim_id="upstream-trace", subject_id=skillId,
        contributor_id=skillId.split("/", 1)[0], behavior_id="availability", status="open",
        material_to_origin=False,
        target=ChallengeTarget(subject_id=skillId, owner=link.get("owner") or "", repo=link.get("repo") or ""),
        comparator=ChallengeComparator(comparator_id="none"), verification_receipt=None,
        is_verified=False, is_shadow=True, created_at_utc=now,
    )


def probeState(priorProbe: dict | None) -> dict:
    probe = priorProbe or {}
    return {
        "status": probe.get("status"),
        "failed_probes": int(probe.get("failedProbes") or 0),
        "t0_utc": probe.get("t0"),
        "t24_utc": probe.get("t24"),
        "t72_utc": probe.get("t72"),
    }


def probeView(state: dict, key: dict | None = None) -> dict:
    view = {"status": state.get("status"), "failedProbes": int(state.get("failed_probes") or 0),
            "t0": state.get("t0_utc"), "t24": state.get("t24_utc"), "t72": state.get("t72_utc")}
    if key:
        view.update(key)
    return view


def probeKey(row: dict) -> dict:
    """What one probe clock is about: the normalized source link and the failure kind (``repo`` for a repository
    that does not answer, ``path`` for a path absent with no history). The skill id is the row itself."""
    url = (row.get("link") or {}).get("url")
    kind = "repo" if row.get("class") == "repo-unreachable" else "path"
    return {"source": normalize_blob(url) if url else None, "failureKind": kind}


def sameClock(priorProbe: dict | None, key: dict) -> bool:
    """True only when a prior clock was kept for the same source and the same failure kind. A clock written before
    the key existed matches nothing, so it restarts at t0 (conservative: escalation is delayed, never sped up)."""
    if not isinstance(priorProbe, dict) or not key.get("source"):
        return False
    return priorProbe.get("source") == key["source"] and priorProbe.get("failureKind") == key["failureKind"]


def merge_prior(rows: list[dict], prior_ledger: dict | None, clock: Clock) -> dict:
    """Fold the previous ledger into this run's rows, in place. Returns the merged blob-name cache.

    - ``firstObservedAt`` carries forward; the first-seen repository id is stored only from a read where the recorded
      ``owner/repo`` resolved without a redirect (a redirect destination's id is never stored as first-seen);
    - an ``unobserved`` row keeps its prior probe clock untouched and records ``lastKnown``;
    - a C14 row advances its clock through ``process_availability_probe`` (404), but only a clock kept for the same
      normalized source link and the same failure kind (repo or path); otherwise it starts fresh at t0;
    - any other observed row with a failed clock is probed as a success, which clears it (recovery).
    """
    now = clock.now_utc()
    priorRows = {}
    cache: dict[str, Any] = {}
    if isinstance(prior_ledger, dict):
        for item in prior_ledger.get("rows") or []:
            if isinstance(item, dict) and isinstance(item.get("skillId"), str):
                priorRows[(item.get("kind") or "named-skill", item["skillId"])] = item
        if isinstance(prior_ledger.get("blobCache"), dict):
            cache.update(prior_ledger["blobCache"])
    with tempfile.TemporaryDirectory(prefix="gaia-trace-probe-") as scratch:
        watch = WatchLedger(Path(scratch) / "unused-ledger.json")
        for row in rows:
            prior = priorRows.get((row.get("kind") or "named-skill", row["skillId"]))
            if prior:
                row["firstObservedAt"] = prior.get("firstObservedAt") or now
            repo = row.get("repo")
            if isinstance(repo, dict) and repo.get("id") is not None:
                link = row.get("link") or {}
                linked = f"{link.get('owner') or ''}/{link.get('repo') or ''}"
                carried = storedRepoId(prior, linked)
                if carried is not None:
                    repo["firstSeenId"], repo["firstSeenFor"] = carried, linked.lower()
                elif (repo.get("fullName") or "").lower() == linked.lower():
                    # Only an unredirected read of the recorded name establishes its identity (C4).
                    repo["firstSeenId"], repo["firstSeenFor"] = repo["id"], linked.lower()
            observed = row.get("observed") or {}
            if observed.get("blobSha") and observed.get("upstreamName") is not None:
                cache[observed["blobSha"]] = observed["upstreamName"]
            priorProbe = (prior or {}).get("probe")
            if row["class"] == "unobserved":
                if prior:
                    row["lastKnown"] = {"class": prior.get("class"), "autonomy": prior.get("autonomy"),
                                        "observedAt": prior.get("lastObservedAt")}
                    row["firstObservedAt"] = prior.get("firstObservedAt") or now
                    row["lastObservedAt"] = prior.get("lastObservedAt")
                row["probe"] = priorProbe
                settle(row)
                continue
            if row["class"] in PROBED_CLASSES and (row.get("probe") or {}).get("status") != "permanent":
                # Probe clocks are keyed by (skill id, source link, failure kind): a changed link or a different
                # failure (repository vs path) is a new fact and starts a fresh clock at t0.
                key = probeKey(row)
                state = probeState(priorProbe if sameClock(priorProbe, key) else None)
                process_availability_probe(probeChallenge(row, now), Response(status_code=404), state, clock, watch)
                row["probe"] = probeView(state, key)
                if row["probe"]["status"] == "unavailability_review_pending":
                    row["evidence"].append({"kind": "G1", "url": None, "sha": None,
                                            "detail": "unavailable across t0, +24h and +72h probes"})
            elif isinstance(priorProbe, dict) and int(priorProbe.get("failedProbes") or 0) > 0 and row["class"] not in PROBED_CLASSES:
                state = probeState(priorProbe)
                process_availability_probe(probeChallenge(row, now), Response(status_code=200), state, clock, watch)
                row["probe"] = probeView(state)
                row["evidence"].append({"kind": "G1", "url": None, "sha": None, "detail": "recovered; probe clock cleared"})
            settle(row)
    return cache


def canonical(data: Any) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def ledger_digest(ledger: dict) -> str:
    """SHA-256 of the ledger's decision content (its own digest and ``generatedAt`` excluded)."""
    body = {k: v for k, v in ledger.items() if k not in ("ledgerSha256", "generatedAt")}
    return hashlib.sha256(canonical(body).encode("utf-8")).hexdigest()


def build_ledger(rows: list[dict], header: dict, blobCache: dict | None = None) -> dict:
    """Assemble the ledger: header, counts, sorted rows with digests, blob cache, self-digest."""
    ordered = sorted(rows, key=lambda r: (r.get("kind") != "named-skill", r["skillId"]))
    for row in ordered:
        row["rowDigest"] = rowDigest(row)
    ledger = {
        "schemaVersion": SCHEMA_VERSION,
        "generatedAt": header.get("generatedAt"),
        "registryRef": header.get("registryRef"),
        "registrySha": header.get("registrySha"),
        "previousLedgerSha256": header.get("previousLedgerSha256"),
        "transport": header.get("transport"),
        "requests": header.get("requests", 0),
        "rateLimitRemaining": header.get("rateLimitRemaining"),
        "budgetExhausted": bool(header.get("budgetExhausted")),
        "jev": header.get("jev", "off"),
        "countsByClass": dict(sorted(Counter(r["class"] for r in ordered).items())),
        "countsByAutonomy": {a: sum(1 for r in ordered if r["autonomy"] == a) for a in AUTONOMY_ORDER},
        "rows": ordered,
        "blobCache": dict(sorted((blobCache or {}).items())),
    }
    ledger["ledgerSha256"] = ledger_digest(ledger)
    return ledger


def dumpLedger(ledger: dict) -> str:
    return json.dumps(ledger, sort_keys=True, indent=1, ensure_ascii=False) + "\n"


def describeProposal(row: dict) -> str:
    proposal = row.get("proposal") or {}
    if proposal.get("argv"):
        return " ".join(proposal["argv"])
    if proposal.get("verb") == "intake":
        return "intake candidate (form or gaia push --from-file)"
    return ""


def rowSummary(row: dict) -> str:
    details = [e["detail"] for e in row.get("evidence") or []][:3]
    return "; ".join(details)


def groupedRows(ledger: dict) -> list[tuple[str, list[tuple[str, list[dict]]]]]:
    groups = []
    for autonomy in AUTONOMY_ORDER:
        rows = [r for r in ledger["rows"] if r["autonomy"] == autonomy]
        byClass: dict[str, list[dict]] = {}
        for row in rows:
            byClass.setdefault(row["class"], []).append(row)
        groups.append((autonomy, sorted(byClass.items())))
    return groups


def render_markdown(ledger: dict) -> str:
    """The closeout packet as Markdown: header, counts, then rows grouped by autonomy and class."""
    out = [
        "# Upstream trace ledger",
        "",
        f"- Registry: `{ledger.get('registryRef')}` at `{ledger.get('registrySha')}`",
        f"- Generated: {ledger.get('generatedAt')} (transport {ledger.get('transport')}, {ledger.get('requests')} requests, "
        f"budget exhausted: {ledger.get('budgetExhausted')})",
        f"- Ledger SHA-256: `{ledger.get('ledgerSha256')}`; previous: `{ledger.get('previousLedgerSha256')}`",
        "- Read-only: no registry writes, no issue writes. Proposals are CLI argv for a Verifier on a `review/meta/` branch.",
        "",
        "| Autonomy | Rows |",
        "|---|---|",
    ]
    out += [f"| {a} | {n} |" for a, n in ledger["countsByAutonomy"].items()]
    out += ["", "| Class | Rows |", "|---|---|"]
    out += [f"| {c} | {n} |" for c, n in ledger["countsByClass"].items()]
    for autonomy, classes in groupedRows(ledger):
        out += ["", f"## {autonomy}"]
        for cls, rows in classes:
            out += ["", f"### {cls} ({len(rows)})", ""]
            if autonomy == INFO and len(rows) > 12:
                out.append(", ".join(f"`{r['skillId']}`" for r in rows))
                continue
            out += ["| Skill | Tier | Evidence | Prepared command |", "|---|---|---|---|"]
            for row in rows:
                flags = " ".join(f"[{f}]" for f in row.get("flags") or [])
                if row.get("frozenConflict"):
                    flags += " [frozenConflict]"
                cmd = describeProposal(row)
                out.append(
                    f"| `{row['skillId']}` {flags} | {row['tier']} {row['confidence']} | "
                    f"{rowSummary(row).replace('|', '/')} | {('`' + cmd + '`') if cmd else ''} |"
                )
    return "\n".join(out) + "\n"


HTML_STYLE = """
:root { color-scheme: light dark; --trace-fg: CanvasText; --trace-bg: Canvas; --trace-muted: GrayText;
  --trace-accent: LinkText; --trace-mark: Mark; }
body { font: 14px/1.45 system-ui, sans-serif; color: var(--trace-fg); background: var(--trace-bg);
  margin: 0 auto; max-width: 72rem; padding: 2rem 1rem; }
h1, h2, h3 { line-height: 1.2; }
table { border-collapse: collapse; width: 100%; margin: .5rem 0 1.5rem; }
th, td { border-bottom: 1px solid var(--trace-muted); padding: .35rem .5rem; text-align: left; vertical-align: top; }
code { font-size: 12px; overflow-wrap: anywhere; }
.flag { color: var(--trace-muted); font-size: 12px; }
.conflict { background: var(--trace-mark); }
a { color: var(--trace-accent); }
"""


def render_html(ledger: dict) -> str:
    """The closeout packet as a self-contained local HTML page (system colours only, no hex values)."""
    esc = html.escape
    parts = [
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">",
        "<title>Upstream trace ledger</title>",
        f"<style>{HTML_STYLE}</style></head><body>",
        "<h1>Upstream trace ledger</h1>",
        f"<p>Registry <code>{esc(str(ledger.get('registryRef')))}</code> at <code>{esc(str(ledger.get('registrySha')))}</code>. "
        f"Generated {esc(str(ledger.get('generatedAt')))}; {esc(str(ledger.get('requests')))} requests; "
        f"budget exhausted: {esc(str(ledger.get('budgetExhausted')))}.</p>",
        "<p>Read-only. No registry writes, no issue writes. Prepared commands run only by a Verifier on a "
        "<code>review/meta/</code> branch, then a human merges.</p>",
        "<table><tr><th>Autonomy</th><th>Rows</th></tr>",
    ]
    parts += [f"<tr><td>{esc(a)}</td><td>{n}</td></tr>" for a, n in ledger["countsByAutonomy"].items()]
    parts.append("</table>")
    for autonomy, classes in groupedRows(ledger):
        parts.append(f"<h2>{esc(autonomy)}</h2>")
        for cls, rows in classes:
            body = ["<table><tr><th>Skill</th><th>Tier</th><th>Evidence</th><th>Prepared command</th></tr>"]
            for row in rows:
                flags = " ".join(row.get("flags") or [])
                css = " class=\"conflict\"" if row.get("frozenConflict") else ""
                links = " ".join(
                    f"<a href=\"{esc(e['url'])}\">{esc(e['kind'])}</a>" for e in row.get("evidence") or [] if e.get("url")
                )
                body.append(
                    f"<tr{css}><td><code>{esc(row['skillId'])}</code> <span class=\"flag\">{esc(flags)}</span></td>"
                    f"<td>{esc(row['tier'])} {row['confidence']}</td><td>{esc(rowSummary(row))} {links}</td>"
                    f"<td><code>{esc(describeProposal(row))}</code></td></tr>"
                )
            body.append("</table>")
            if autonomy == INFO:
                parts.append(f"<details><summary>{esc(cls)} ({len(rows)})</summary>{''.join(body)}</details>")
            else:
                parts.append(f"<h3>{esc(cls)} ({len(rows)})</h3>{''.join(body)}")
    parts.append("</body></html>")
    return "\n".join(parts) + "\n"


def steward_manifest(ledger: dict) -> dict:
    """The manifest Steward's ``UpstreamWatcherSensor`` reads from ``.gaia/upstream-watcher/*.json``.

    Hold and auto-propose rows are ``unresolved`` (``upstream_drift`` debt); info rows are ``up_to_date``.
    """
    findings = []
    for row in ledger["rows"]:
        findings.append({
            "skillId": row["skillId"],
            "findingType": f"trace:{row['class']}",
            "status": "unresolved" if row["autonomy"] in (AUTO, HOLD) else "up_to_date",
            "detail": f"{row['autonomy']}: {rowSummary(row)}"[:500],
        })
    return {"schemaVersion": MANIFEST_SCHEMA, "generatedAt": ledger.get("generatedAt"),
            "ledgerSha256": ledger.get("ledgerSha256"), "findings": findings}
