#!/usr/bin/env python3
"""
generateSitemap.py — deterministic sitemap generator for gaiaskilltree.com.

Usage:
    python scripts/generateSitemap.py          # write docs/sitemap.xml
    python scripts/generateSitemap.py --check  # exit 0 if up-to-date, 1 if stale
    python scripts/generateSitemap.py --out /path/to/sitemap.xml
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# ── constants ────────────────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from gaia_cli.redaction import publicProfileHandles  # noqa: E402
from generateSkillDossiers import generate, path_for, public_entries  # noqa: E402

DOCS_DIR = ROOT / "docs"
BASE_URL = "https://gaiaskilltree.com"
# Frozen canonical date — avoids timestamp drift on unrelated PRs (CLAUDE.md §Decorative).
LAST_MOD = "2026-07-05"

# ── URL catalogue ─────────────────────────────────────────────────────────────

def _static_urls() -> list[tuple[str, float]]:
    """Hard-coded high-priority pages."""
    return [
        # (path, priority)
        ("/",              1.0),
        ("/about.html",    0.6),
        ("/codex.html",    0.7),
        ("/starless.html", 0.5),
        ("/meta.html",     0.6),
    ]


def _directory_landings() -> list[tuple[str, float]]:
    """Known top-level directory landing pages."""
    return [
        ("/named/",      0.9),
        ("/badges/",     0.8),
        ("/u/",          0.7),
        ("/graph/",      0.6),
        ("/evidence/",   0.7),
        ("/trust/",      0.7),
        ("/share/",      0.6),
        ("/api/",        0.7),
        ("/trending/",   0.7),
        ("/heroes/",     0.7),
        ("/reports/",    0.7),
        ("/benchmarks/", 0.7),
        ("/skills/",     0.8),  # NEW — W5
        ("/en/",         0.7),
    ]


def _en_docs_urls() -> list[tuple[str, float]]:
    """Enumerate all docs/en/*.html pages."""
    en_dir = DOCS_DIR / "en"
    if not en_dir.is_dir():
        return []
    urls: list[tuple[str, float]] = []
    for html_path in sorted(en_dir.glob("*.html"), key=lambda p: p.name):
        # Skip index.html — already covered by /en/ landing
        if html_path.name == "index.html":
            continue
        urls.append((f"/en/{html_path.name}", 0.6))
    return urls


def _contributor_profile_urls() -> list[tuple[str, float]]:
    """docs/u/<handle>/index.html — one entry per contributor."""
    u_dir = DOCS_DIR / "u"
    if not u_dir.is_dir():
        return []
    urls: list[tuple[str, float]] = []
    # A stale profile file must not produce a URL after its holder is demoted.
    named = DOCS_DIR / "graph" / "named" / "index.json"
    if not named.is_file():
        return []
    handles = publicProfileHandles(json.loads(named.read_text(encoding="utf-8")))
    for handle in sorted(handles):
        if (u_dir / handle / "index.html").is_file():
            urls.append((f"/u/{handle}/", 0.7))
    return urls


def _named_skill_urls() -> list[tuple[str, float]]:
    """Derive reference routes from the current public named snapshot, never stale files."""
    named = DOCS_DIR / "graph" / "named" / "index.json"
    if not named.is_file():
        return []
    entries = public_entries(json.loads(named.read_text(encoding="utf-8")))
    return [("/named/records/", 0.8), *((path_for(sid), 0.7) for sid in entries)]


# ── assembly ──────────────────────────────────────────────────────────────────

def collect_urls() -> list[tuple[str, float]]:
    """Return a deduplicated, sorted list of (path, priority) pairs."""
    seen: set[str] = set()
    result: list[tuple[str, float]] = []
    for path, priority in (
        _static_urls()
        + _directory_landings()
        + _en_docs_urls()
        + _contributor_profile_urls()
        + _named_skill_urls()
    ):
        if path not in seen:
            seen.add(path)
            result.append((path, priority))
    return result


def render_sitemap(urls: list[tuple[str, float]]) -> str:
    """Render a well-formed sitemap XML string."""
    lines: list[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for path, priority in urls:
        loc = BASE_URL + path
        lines += [
            "  <url>",
            f"    <loc>{loc}</loc>",
            f"    <lastmod>{LAST_MOD}</lastmod>",
            f"    <priority>{priority:.1f}</priority>",
            "  </url>",
        ]
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


# ── CLI ───────────────────────────────────────────────────────────────────────

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate docs/sitemap.xml")
    parser.add_argument("--check", action="store_true", help="Exit 1 if sitemap is stale")
    parser.add_argument("--out", default=str(DOCS_DIR / "sitemap.xml"), help="Output path")
    args = parser.parse_args(argv)

    pages_changed = generate(DOCS_DIR, check=args.check)
    urls = collect_urls()
    rendered = render_sitemap(urls)
    out_path = Path(args.out)

    if args.check:
        if not out_path.exists():
            print("docs/sitemap.xml missing — run generateSitemap.py to create it")
            return 1
        existing = out_path.read_text(encoding="utf-8")
        # Normalize line endings when comparing to avoid Windows CRLF vs Linux LF
        # false positives across platforms.
        if existing.replace("\r\n", "\n") == rendered.replace("\r\n", "\n"):
            return int(pages_changed)
        print("docs/sitemap.xml is stale — run generateSitemap.py to regenerate")
        # Print a small unified diff so future CI failures are debuggable.
        import difflib
        diff = list(difflib.unified_diff(
            existing.splitlines(keepends=False)[:100],
            rendered.splitlines(keepends=False)[:100],
            lineterm="",
            fromfile="committed",
            tofile="regenerated",
            n=1,
        ))
        for line in diff[:40]:
            print(line)
        return 1

    # Write mode
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(rendered, encoding="utf-8")
    print(f"[OK] Sitemap written -> {out_path} ({len(urls)} URLs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
