#!/usr/bin/env python3
"""Search-readable skill references sourced exclusively from the published named index."""
from __future__ import annotations

import html
import json
import re
import sys
import tomllib
from pathlib import Path
from urllib.parse import quote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from gaia_cli.redaction import is_redacted  # noqa: E402

BASE = "https://gaiaskilltree.com"
DOCS_DIR = ROOT / "docs"
MARKER = '<!-- generated: gaia-public-skill-reference -->'
ID = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*/[A-Za-z0-9_-][A-Za-z0-9_.-]*")
def public_entries(index):
    withheld = {e.get("id") for e in index.get("awaitingClassification", [])}
    eligible = {}
    for entries in index.get("buckets", {}).values():
        for entry in entries:
            sid = entry.get("id", "")
            if (not isinstance(sid, str) or not ID.fullmatch(sid) or sid in withheld or
                    entry.get("status") != "named" or is_redacted(entry.get("level")) or
                    entry.get("redacted") or entry.get("contributor") != sid.split("/")[0]):
                continue
            # Conflicting duplicate identities must not become search pages.
            if sid in eligible:
                withheld.add(sid)
            eligible[sid] = entry
    return dict(sorted((sid, entry) for sid, entry in eligible.items() if sid not in withheld))

def path_for(sid):
    return f"/named/records/{sid}.html"

def esc(value):
    return html.escape(str(value or ""), quote=True)

def upstream(entry):
    url = (entry.get("links") or {}).get("github", "")
    try:
        p = urlsplit(url)
        return url if p.scheme == "https" and p.hostname == "github.com" and not p.username and not p.password else ""
    except (ValueError, TypeError):
        return ""

def render(sid, entry):
    owner, slug = sid.split("/")
    title = entry.get("title") or entry.get("name") or slug
    description = " ".join((entry.get("description") or "").split())
    summary = f"{title} by @{owner}: {description}"
    meta = summary if len(summary) <= 320 else summary[:317].rsplit(" ", 1)[0] + "…"
    canonical = BASE + path_for(sid)
    original = upstream(entry)
    link = f'<p><a href="{esc(original)}">Original source on GitHub</a>.</p>' if original else '<p>Original source link is not available in this public record.</p>'
    return f"""<!doctype html>
<html lang="en">
<head>
{MARKER}
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} by @{esc(owner)} | Gaia Skill Tree</title>
<meta name="description" content="{esc(meta)}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website">
<meta property="og:title" content="{esc(title)} by @{esc(owner)} | Gaia Skill Tree">
<meta property="og:description" content="{esc(meta)}">
<meta property="og:url" content="{canonical}">
<meta name="twitter:card" content="summary">
<link rel="icon" href="/assets/marks/diamond-seal.svg" type="image/svg+xml">
<link rel="stylesheet" href="/css/styles.css">
<link rel="stylesheet" href="/css/atlas.css">
</head>
<body class="atlas-page">
<main class="atlas"><div class="wrap stack gap-3">
<nav aria-label="Breadcrumb"><a href="/">Gaia Skill Tree</a> / <a href="/named/">Named skills</a> / <a href="/named/records/">Skill references</a></nav>
<h1 class="h1">{esc(title)}</h1>
<p>/{esc(slug)} by <a href="/u/{esc(owner)}/">@{esc(owner)}</a></p>
<p class="lede">{esc(description)}</p>
<dl><dt>Capability</dt><dd>{esc(entry.get("genericSkillRef"))}</dd><dt>Gaia registry standing</dt><dd>{esc(entry.get("rankWord"))} {esc(entry.get("level"))}</dd></dl>
<p>Gaia registry standing records trust evidence, not a guarantee of performance.</p>
{link}
<p><a href="/named/report.html?id={quote(sid, safe='')}">Open the full interactive dossier with evidence and timeline</a>.</p>
</div></main>
</body>
</html>
"""

def render_index(entries):
    links = "\n".join(f'<li><a href="{path_for(sid)}">{esc(e.get("title") or e.get("name") or sid.split("/")[1])} by @{esc(e["contributor"])}</a></li>' for sid,e in entries.items())
    return f"""<!doctype html>
<html lang="en"><head>
{MARKER}
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>AI agent skill references | Gaia Skill Tree</title>
<meta name="description" content="Browse public AI agent skill references, authors, capabilities and source links in Gaia Skill Tree.">
<link rel="canonical" href="{BASE}/named/records/">
<link rel="stylesheet" href="/css/styles.css">
<link rel="stylesheet" href="/css/atlas.css">
</head><body class="atlas-page"><main class="atlas"><div class="wrap stack gap-3"><nav><a href="/">Gaia Skill Tree</a> / <a href="/named/">Named skills</a></nav>
<h1 class="h1">AI agent skill references</h1><p>Public named skills, with author attribution and source links where available and links to the full interactive dossiers.</p>
<ul>{links}</ul></div></main></body></html>
"""

def cache_bust_styles(content, version):
    """Version only this static reference's local stylesheet links; no JS or cache meta."""
    return re.sub(
        r'(<link rel="stylesheet" href="/css/[A-Za-z0-9_./-]+\.css)(?:\?v=[^"]*)?(")',
        lambda match: f"{match[1]}?v={version}{match[2]}",
        content,
    )

def expected_pages(docs):
    from injectJsonLd import _render_block, _ld_webpage
    index = json.loads((docs / "graph/named/index.json").read_text(encoding="utf-8"))
    entries = public_entries(index)
    pages = {docs / path_for(sid).lstrip("/"): render(sid, e) for sid,e in entries.items()}
    pages[docs / "named/records/index.html"] = render_index(entries)
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    # The same stable metadata contract as the repository JSON-LD injector.
    for path, content in pages.items():
        rel = path.relative_to(docs)
        url = "/" + rel.as_posix()
        if url.endswith("/index.html"):
            url = url[:-len("index.html")]
        title = path.stem.replace("-", " ").title()
        pages[path] = cache_bust_styles(
            content.replace("</head>", _render_block(_ld_webpage(title, url)) + "\n</head>"), version
        )
    return pages

def generate(docs=DOCS_DIR, check=False):
    pages = expected_pages(docs)
    existing = set((docs / "named/records").rglob("*.html"))
    stale = existing - set(pages)
    # Reserved subtree: never delete manually maintained or unknown content.
    for path in stale:
        if MARKER not in path.read_text(encoding="utf-8"):
            raise RuntimeError(f"Unowned file in generated references: {path}")
    changed = [p for p,c in pages.items() if not p.is_file() or p.read_text(encoding="utf-8") != c]
    if not check:
        for p in changed:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(pages[p], encoding="utf-8")
        for p in stale:
            p.unlink()
    return bool(changed or stale)

if __name__ == "__main__":
    sys.exit(int(generate(check="--check" in sys.argv) and "--check" in sys.argv))
