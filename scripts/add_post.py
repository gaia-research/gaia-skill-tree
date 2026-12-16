#!/usr/bin/env python3
"""add_post.py — Programmatic post creation for the Gaia Skill Tree site.

Usage:
  python scripts/add_post.py announcement "Title" "Summary text" [options]
  python scripts/add_post.py link "Title" "Summary text" --url URL [options]
  python scripts/add_post.py report "Title" "Summary text" --source PATH [options]

Options:
  --date YYYY-MM-DD   Publication date (default: today)
  --label TEXT        Badge label shown in the queue card
                        default: "New" | "Link" | "Audit"
  --author NAME       Author for reports (default: Marcus Rafael Tiongson)
  --url URL           Required for link type; optional override for report
  --source PATH       Markdown source file (required for report type)
  --chart PATH        JSON chart-data file relative to docs/meta/reports/
                        (report type only; triggers Chart.js section)
  --hero / --no-hero  Legacy hero-audit-btn zone. Only patched on a page that
                        still carries the gaia-hero-post markers; the
                        redesigned homepage has none (its hero is rendered
                        from posts.json), so the flag is accepted and does
                        nothing there.

After posts.json is written, the pages that list posts are refreshed by the
atlas prerender (node scripts/atlas/prerender.mjs), the same step
`gaia dev docs` runs. Node is required; without it the post is still saved and
the script exits 1 telling you to run `gaia dev docs`.
"""

import argparse
import html
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).parent.parent
POSTS_FILE = ROOT / "docs" / "meta" / "posts.json"
INDEX_FILE = ROOT / "docs" / "index.html"
META_FILE = ROOT / "docs" / "meta.html"
REPORTS_DIR = ROOT / "docs" / "meta" / "reports"
PRERENDER_SCRIPT = ROOT / "scripts" / "atlas" / "prerender.mjs"

MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

DEFAULT_AUTHOR = "Marcus Rafael Tiongson"
DEFAULT_LABELS = {"announcement": "New", "link": "Link", "report": "Audit"}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _is_safe_url(url: str) -> bool:
    if not url:
        return False
    # Strip whitespace and ASCII control characters before inspecting
    cleaned = re.sub(r"[\s\x00-\x1f\x7f]", "", url)
    if not cleaned:
        return False
    # Scheme allowlist: http, https, mailto, relative paths, anchor
    if cleaned.startswith("#"):
        return True
    if "\\" in cleaned or cleaned.startswith("//"):
        return False  # protocol-relative // and backslash host smuggling disallowed
    if cleaned.startswith(("/", "./", "../")):
        return True
    scheme_match = re.match(r"^([A-Za-z][A-Za-z0-9+.-]*):", cleaned)
    if scheme_match:
        return scheme_match.group(1).lower() in {"http", "https", "mailto"}
    # No scheme colon -> relative path
    return ":" not in cleaned


def _safe_url(url: str, default: str = "#") -> str:
    if not url:
        return default
    return url if _is_safe_url(url) else default


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    return re.sub(r"-+", "-", text)


def fmt_date_display(iso: str) -> str:
    """'2026-05-25' → 'May 25, 2026'"""
    try:
        y, m, d = iso.split("-")
        return f"{MONTHS[int(m) - 1]} {int(d)}, {y}"
    except Exception:
        return iso


def load_posts() -> list:
    if POSTS_FILE.exists():
        with open(POSTS_FILE, encoding="utf-8") as f:
            return json.load(f).get("posts", [])
    return []


def save_posts(posts: list) -> None:
    POSTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(POSTS_FILE, "w", encoding="utf-8") as f:
        json.dump({"posts": posts}, f, indent=2, ensure_ascii=False)
    print(f"  [ok] Updated {POSTS_FILE.relative_to(ROOT)}")


class PrerenderError(RuntimeError):
    """The page prerender could not run; posts.json is already saved."""


def isPrerendered(content: str) -> bool:
    """True when a page is rendered by the atlas prerender (it carries its markers)."""
    return "<!-- gaia:atlas-start" in content


def runPrerender(extraArgs: list[str]) -> subprocess.CompletedProcess:
    node = shutil.which("node")
    if not node:
        raise PrerenderError(
            "Node.js not found, so the pages that list posts were not refreshed. "
            "The post and posts.json are saved; install Node and run `gaia dev docs`."
        )
    res = subprocess.run(
        [node, str(PRERENDER_SCRIPT)] + extraArgs,
        cwd=ROOT, capture_output=True, text=True, check=False,
        encoding="utf-8", errors="replace",
    )
    if res.returncode not in (0, 1):
        detail = (res.stderr or res.stdout).strip()
        raise PrerenderError(
            "atlas prerender failed"
            + (f": {detail}" if detail else "")
            + ". The post and posts.json are saved; fix it and run `gaia dev docs`."
        )
    return res


def refreshPages() -> list[str]:
    """Re-render the prerendered pages from posts.json; return the pages that changed.

    Runs the same prerender as scripts/build_docs.py (build_atlas_pages). A
    --check pass first names the stale pages, then the write pass refreshes them.
    """
    stale = [
        line.split()[1]
        for line in runPrerender(["--check"]).stdout.splitlines()
        if line.startswith("diff ")
    ]
    if stale:
        runPrerender([])
    print(
        f"  [ok] Refreshed {len(stale)} prerendered page(s)"
        + (f": {', '.join(stale)}" if stale else " (already current)")
    )
    return stale


def injectStructuredData(pages: list[Path]) -> list[str]:
    """Add or refresh the JSON-LD block on the given docs pages; return those that changed.

    Uses the same injector as scripts/build_docs.py (build_jsonld), limited to the
    pages this post wrote or refreshed, so a new report never ships without its
    structured data (tests/test_seo.py, `build_docs.py --check`).
    """
    spec = importlib.util.spec_from_file_location(
        "injectJsonLd", Path(__file__).resolve().parent / "injectJsonLd.py"
    )
    injector = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(injector)
    docs = (ROOT / "docs").resolve()
    injector.DOCS_DIR = docs
    changed = []
    for page in pages:
        resolved = page.resolve()
        if page.is_symlink() or not resolved.is_relative_to(docs) or not resolved.is_file():
            if page.exists() or page.is_symlink():
                print(f"  [warn] JSON-LD skipped for {page}: not a regular file under docs/", file=sys.stderr)
            continue
        if injector.inject_file(resolved, check=False):
            changed.append(resolved.relative_to(docs.parent).as_posix())
    print(
        f"  [ok] JSON-LD refreshed on {len(changed)} page(s)"
        + (f": {', '.join(changed)}" if changed else " (already current)")
    )
    return changed


# ---------------------------------------------------------------------------
# index.html patching
# ---------------------------------------------------------------------------

def _pmq_card(post: dict) -> str:
    label = html.escape(post.get("label", "Post"))
    title = html.escape(post.get("title", ""))
    summary = html.escape(post.get("summary", ""))
    url = _safe_url(post.get("url", "#"))
    esc_url = html.escape(url, quote=True)
    target = ' target="_blank"' if url.startswith("http") else ""
    return (
        f'          <a href="{esc_url}" class="pmq-post"{target}>\n'
        f'            <span class="pmq-label">{label}</span>\n'
        f'            <h4 class="pmq-title">{title}'
        f' <span class="meta-peek-arrow" style="float: right;">↗</span></h4>\n'
        f'            <p class="pmq-summary">{summary}</p>\n'
        f'          </a>'
    )


def patch_index(posts: list, hero_url: str | None, hero_label: str | None) -> None:
    content = INDEX_FILE.read_text(encoding="utf-8")

    # --- path-meta-queue posts ---
    cards = "\n".join(_pmq_card(p) for p in posts[:3])
    zone = (
        "<!-- gaia-posts-start -->\n"
        + cards
        + "\n          <!-- gaia-posts-end -->"
    )
    content, n = re.subn(
        r"<!-- gaia-posts-start -->.*?<!-- gaia-posts-end -->",
        lambda _: zone,
        content,
        flags=re.DOTALL,
    )
    if n:
        print("  [ok] Patched path-meta-queue in index.html")
    elif not isPrerendered(content):
        print("  [warn] gaia-posts markers not found in index.html -- skipping queue patch")

    # --- hero-audit-btn ---
    if hero_url:
        hero_url = _safe_url(hero_url)
        esc_hero_url = html.escape(hero_url, quote=True)
        esc_hero_label = html.escape(hero_label or "")
        esc_hero_label_attr = html.escape(hero_label or "", quote=True)
        btn = (
            "<!-- gaia-hero-post-start -->\n"
            f'    <a href="{esc_hero_url}" class="hero-audit-btn" target="_blank"'
            f' aria-label="View {esc_hero_label_attr}">\n'
            f'      <svg class="ico" width="14" height="14" aria-hidden="true">'
            f'<use href="assets/icons.svg#info"/></svg>\n'
            f'      <span>{esc_hero_label}</span>\n'
            f'      <span class="hero-audit-btn-arrow">↗</span>\n'
            f'    </a>\n'
            f'    <!-- gaia-hero-post-end -->'
        )
        content, n = re.subn(
            r"<!-- gaia-hero-post-start -->.*?<!-- gaia-hero-post-end -->",
            lambda _: btn,
            content,
            flags=re.DOTALL,
        )
        if n:
            print("  [ok] Patched hero-audit-btn in index.html")
        elif not isPrerendered(content):
            print("  [warn] gaia-hero-post markers not found in index.html -- skipping hero patch")

    INDEX_FILE.write_text(content, encoding="utf-8")


def _meta_card(post: dict) -> str:
    raw_title = post.get("title", "")
    raw_summary = post.get("summary", "")
    url = _safe_url(post.get("url", "#"))
    fname = url.rsplit("/", 1)[-1]
    date_disp = html.escape(fmt_date_display(post.get("date", "")))

    title = html.escape(raw_title)
    title_attr = html.escape(raw_title, quote=True)
    summary = html.escape(raw_summary)
    esc_url = html.escape(url, quote=True)
    fname_attr = html.escape(fname, quote=True)

    return (
        f'      <article class="meta-report-card">\n'
        f'        <div class="meta-report-date">{date_disp}</div>\n'
        f'        <h3 class="meta-report-title">{title}</h3>\n'
        f'        <p class="meta-report-summary">{summary}</p>\n'
        f'        <div class="meta-report-footer">\n'
        f'          <a href="{esc_url}" class="btn btn-ghost meta-report-link">Read Full Report →</a>\n'
        f'          <button type="button" class="meta-report-action" aria-label="Share report"'
        f' data-report-url="{esc_url}" data-report-title="{title_attr}" onclick="metaReportShare(this)">'
        f'<svg class="ico" width="16" height="16" aria-hidden="true"><use href="assets/icons.svg#share"/></svg></button>\n'
        f'          <a href="{esc_url}" download="{fname_attr}" class="meta-report-action" aria-label="Download report">'
        f'<svg class="ico" width="16" height="16" aria-hidden="true"><use href="assets/icons.svg#download"/></svg></a>\n'
        f'          <button type="button" class="meta-report-action" aria-label="Copy link"'
        f' data-report-url="{esc_url}" onclick="metaReportCopyLink(this)">'
        f'<svg class="ico" width="16" height="16" aria-hidden="true"><use href="assets/icons.svg#link"/></svg></button>\n'
        f'        </div>\n'
        f'      </article>'
    )


def patch_meta_html(posts: list) -> None:
    if not META_FILE.exists():
        print("  [warn] meta.html not found -- skipping meta cards patch")
        return
    html_content = META_FILE.read_text(encoding="utf-8")
    reports = [p for p in posts if p.get("type") == "report"]
    cards = "\n".join(_meta_card(p) for p in reports)
    zone = "<!-- gaia-meta-cards-start -->\n" + cards + "\n      <!-- gaia-meta-cards-end -->"
    html_content, n = re.subn(
        r"<!-- gaia-meta-cards-start -->.*?<!-- gaia-meta-cards-end -->",
        lambda _: zone,
        html_content,
        flags=re.DOTALL,
    )
    if n:
        print("  [ok] Patched meta-report cards in meta.html")
    elif not isPrerendered(html_content):
        print("  [warn] gaia-meta-cards markers not found in meta.html -- skipping")
    META_FILE.write_text(html_content, encoding="utf-8")


# ---------------------------------------------------------------------------
# Markdown → HTML (for academic report template)
# ---------------------------------------------------------------------------

INCLUDE_BASE = Path(".")


def _esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _inline(text: str, _outer_codes: Optional[list[str]] = None) -> str:
    """Render inline markdown while treating all source text as untrusted."""
    if _outer_codes is None:
        text = text.replace("\x00", "")
    # First protect inline code spans so literal markdown syntax (such as
    # [label](href) or underscores/asterisks) inside backticks stays literal.
    codes: list[str] = list(_outer_codes or ())

    def save_code(m: re.Match) -> str:
        codes.append(m.group(1))
        return f"\x00GAIACODE{len(codes) - 1}END\x00"

    text = re.sub(r"`([^`]+)`", save_code, text)

    # Next protect markdown links so URLs containing underscores/asterisks
    # do not have emphasis formatting mistakenly applied inside their targets.
    links: list[tuple[str, str]] = []

    def restore_raw_code(raw: str) -> str:
        return re.sub(
            r"\x00GAIACODE(\d+)END\x00",
            lambda km: f"`{codes[int(km.group(1))]}`" if int(km.group(1)) < len(codes) else km.group(0),
            raw,
        )

    def save_link(m: re.Match) -> str:
        # Backticks inside a URL target are literal destination characters, never
        # code spans, so restore them before link validation and HTML escaping.
        label, raw_href = m.group(1), restore_raw_code(m.group(2))
        links.append((label, raw_href))
        return f"\x00GAIALINK{len(links) - 1}END\x00"

    # Match [label](href) with optional nested parens before inline emphasis
    text = re.sub(r"\[([^\]]+)\]\(([^)]*?(?:\([^)]*\)[^)]*?)*)\)", save_link, text)

    # Escape plain text so HTML tags in markdown body do not execute
    text = _esc(text)
    text = re.sub(r"\*\*(.+?)\*\*|__(.+?)__",
                  lambda m: f"<strong>{m.group(1) or m.group(2)}</strong>", text)
    text = re.sub(r"\*(.+?)\*|_(.+?)_",
                  lambda m: f"<em>{m.group(1) or m.group(2)}</em>", text)

    # Restore code spans only in text contexts before links generate attributes
    def restore_code(m: re.Match) -> str:
        idx = int(m.group(1))
        if idx >= len(codes):
            return m.group(0)
        return f"<code>{_esc(codes[idx])}</code>"

    text = re.sub(r"\x00GAIACODE(\d+)END\x00", restore_code, text)

    # Restore links with scheme validation, label formatting, and attribute escaping
    def restore_link(m: re.Match) -> str:
        idx = int(m.group(1))
        label, raw_href = links[idx]
        href = html.unescape(raw_href)
        safe_href = href if _is_safe_url(href) else "#"
        esc_href = html.escape(safe_href, quote=True)
        # Label undergoes inline formatting recursively
        esc_label = _inline(label, _outer_codes=codes)
        return f'<a href="{esc_href}">{esc_label}</a>'

    text = re.sub(r"\x00GAIALINK(\d+)END\x00", restore_link, text)
    return text


def _sanitize_figure_block(figure_lines: list[str]) -> Optional[str]:
    """Render a strict SVG/figure block safely, or return None to fail closed."""
    block = "\n".join(line.strip() for line in figure_lines).strip()
    fig_match = re.fullmatch(
        r'<figure(?:\s+id="([A-Za-z0-9_-]+)")?\s*>\s*(.*?)\s*</figure>',
        block,
        flags=re.DOTALL,
    )
    if not fig_match:
        return None
    fig_id, body = fig_match.group(1), fig_match.group(2)
    body_match = re.fullmatch(
        r'<img\s+([^>]+?)\s*/?>\s*(?:<figcaption>(.*?)</figcaption>)?',
        body,
        flags=re.DOTALL,
    )
    if not body_match:
        return None
    img_attr_str, raw_cap = body_match.group(1), body_match.group(2)
    leftover = re.sub(r'[a-zA-Z][a-zA-Z0-9_-]*\s*=\s*"[^"]*"', "", img_attr_str).strip()
    if leftover:
        return None
    attr_pairs = re.findall(r'([a-zA-Z][a-zA-Z0-9_-]*)\s*=\s*"([^"]*)"', img_attr_str)
    attr_map = {k.lower(): v for k, v in attr_pairs}
    if len(attr_map) != len(attr_pairs):
        return None
    if not set(attr_map).issubset({"src", "alt", "style"}):
        return None
    raw_src = html.unescape(attr_map.get("src", "").strip())
    if not raw_src or not _is_safe_url(raw_src):
        return None
    # Source markdown under docs/meta/ references reports/assets/... so GitHub
    # resolves images cleanly; generated HTML lives inside docs/meta/reports/.
    html_src = raw_src[len("reports/"):] if raw_src.startswith("reports/assets/") else raw_src
    safe_style = "display:block;max-width:100%;height:auto;margin:auto"
    if "style" in attr_map and attr_map["style"].strip() != safe_style:
        return None

    esc_alt = html.escape(html.unescape(attr_map.get("alt", "")), quote=True)
    esc_src = html.escape(html_src, quote=True)
    fig_open = f'<figure id="{html.escape(fig_id, quote=True)}">' if fig_id else "<figure>"
    style_attr = f' style="{safe_style}"' if "style" in attr_map else ""
    img_tag = f'  <img src="{esc_src}" alt="{esc_alt}"{style_attr} />'
    if raw_cap is None:
        return f"{fig_open}\n{img_tag}\n</figure>"
    cap_md = re.sub(r"<strong>([^<]*)</strong>", lambda cm: f"**{cm.group(1)}**", raw_cap.strip())
    return f"{fig_open}\n{img_tag}\n  <figcaption>{_inline(cap_md)}</figcaption>\n</figure>"


def md_to_html(md: str) -> str:
    """Convert a maintainer-authored Markdown body to report HTML.

    ``{{include: path}}`` is a trusted-only directive: it inlines the fragment
    verbatim (including scripts) without HTML sanitization. Both the source and
    its fragments must be trusted. Path confinement is not content validation.
    """
    lines = md.splitlines()
    out: list[str] = []
    i = 0
    in_list = False

    def flush_list() -> None:
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    def open_list() -> None:
        nonlocal in_list
        if not in_list:
            out.append("<ul>")
            in_list = True

    while i < len(lines):
        line = lines[i]

        # Fenced code block
        if line.strip().startswith("```"):
            flush_list()
            lang = line.strip()[3:].strip()
            lang = re.sub(r"[^A-Za-z0-9_+-]", "", lang)
            lang = html.escape(lang, quote=True)
            code_lines: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(_esc(lines[i]))
                i += 1
            i += 1  # consume closing ```
            out.append(f'<pre><code class="language-{lang}">' + "\n".join(code_lines) + "</code></pre>")
            continue

        # Raw include: `{{include: path}}` inlines a trusted HTML fragment
        # (interactive figures). Path is relative to the Markdown source and must
        # stay inside its directory: an include can never read an outside file.
        m = re.match(r"^\{\{include:\s*(\S+?)\s*\}\}$", line.strip())
        if m:
            flush_list()
            base = INCLUDE_BASE.resolve()
            target = (base / m.group(1)).resolve()
            if base not in target.parents:
                raise ValueError("include path escapes the source directory: " + m.group(1))
            out.append(target.read_text(encoding="utf-8"))
            i += 1
            continue

        # Figure mount: `{{fig: name}}` emits a container an included script fills.
        m = re.match(r"^\{\{fig:\s*([\w-]+)\s*\}\}$", line.strip())
        if m:
            flush_list()
            out.append(f'<div class="ygg-fig" data-fig="{m.group(1)}"></div>')
            i += 1
            continue

        # H1-H6 headings. Match the complete level range so unsupported
        # or empty levels are consumed instead of leaving the paragraph parser stuck.
        m = re.match(r"^(#{1,6})(?:\s+(.*))?$", line)
        if m:
            flush_list()
            level = len(m.group(1))
            title = (m.group(2) or "").strip()
            lower = title.lower()
            if level == 2 and lower == "abstract":
                # Abstract section is injected from frontmatter; skip body abstract heading
                i += 1
                continue
            if level == 2 and lower in ("references", "references & contributions"):
                # References get the .references / .ref-item treatment
                out.append('<div class="references">')
                out.append(
                    f'  <div class="abstract-title" style="text-align: left; margin-bottom: 1.5rem;">'
                    f"{_inline(title)}</div>"
                )
                i += 1
                while i < len(lines):
                    ref = lines[i].strip()
                    i += 1
                    if not ref:
                        continue
                    if re.match(r"^#{1,6}(?:\s|$)", ref):
                        i -= 1  # rewind so outer loop handles it
                        break
                    out.append(f'  <div class="ref-item">{_inline(ref)}</div>')
                out.append("</div>")
                continue
            out.append(f"<h{level}>{_inline(title)}</h{level}>")
            i += 1
            continue

        # Horizontal rule
        if re.match(r"^-{3,}$", line.strip()):
            flush_list()
            out.append("<hr>")
            i += 1
            continue

        # Table parsing
        if line.strip().startswith("|"):
            flush_list()
            table_lines: list[str] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i].strip())
                i += 1
            
            if len(table_lines) >= 1:
                def split_row(row: str) -> list[str]:
                    cells = row.split("|")
                    if len(cells) > 0 and not cells[0].strip():
                        cells = cells[1:]
                    if len(cells) > 0 and not cells[-1].strip():
                        cells = cells[:-1]
                    return [c.strip() for c in cells]

                header_cells = split_row(table_lines[0])
                
                # Check if second line is a separator row
                is_separator = False
                if len(table_lines) > 1:
                    second_row = split_row(table_lines[1])
                    is_separator = all(re.match(r"^:?-+:?$", cell) for cell in second_row) if second_row else False
                
                start_row_idx = 2 if is_separator else 1
                
                thead = "<thead><tr>" + "".join(f"<th>{_inline(c)}</th>" for c in header_cells) + "</tr></thead>"
                
                tbody_rows = []
                for row_line in table_lines[start_row_idx:]:
                    cells = split_row(row_line)
                    while len(cells) < len(header_cells):
                        cells.append("")
                    tbody_rows.append("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in cells[:len(header_cells)]) + "</tr>")
                
                tbody = "<tbody>" + "".join(tbody_rows) + "</tbody>"
                out.append(
                    '<div class="report-table-scroll" role="region" '
                    'aria-label="Scrollable report table" tabindex="0">'
                    f"<table>{thead}{tbody}</table>"
                    "</div>"
                )
            continue

        # Blockquote parsing
        if line.strip().startswith(">"):
            flush_list()
            bq_lines: list[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                l = lines[i].strip()
                if l.startswith("> "):
                    bq_lines.append(l[2:])
                else:
                    bq_lines.append(l[1:])
                i += 1
            bq_content = " ".join(bq_lines)
            out.append(f"<blockquote><p>{_inline(bq_content)}</p></blockquote>")
            continue

        # List item
        m = re.match(r"^[-*] (.+)$", line)
        if m:
            open_list()
            out.append(f"  <li>{_inline(m.group(1))}</li>")
            i += 1
            continue

        # Blank line — ends a list or paragraph
        if not line.strip():
            flush_list()
            i += 1
            continue

        # Narrowly sanitized standalone <figure> blocks for existing Markdown reports.
        # Only exact <figure[ id="..."]> + one safe <img src alt [style]> + optional
        # <figcaption> is rendered; any unexpected markup fails closed as escaped text.
        if line.strip().startswith("<figure"):
            flush_list()
            fig_lines = [line]
            j = i + 1
            closed = line.strip().endswith("</figure>")
            while j < len(lines) and not closed:
                fig_lines.append(lines[j])
                if lines[j].strip().endswith("</figure>"):
                    closed = True
                    j += 1
                    break
                j += 1
            sanitized_fig = _sanitize_figure_block(fig_lines) if closed else None
            if sanitized_fig is not None:
                out.append(sanitized_fig)
                i = j
                continue

        # Paragraph (consume until blank line or block-level marker)
        flush_list()
        para: list[str] = []
        while i < len(lines):
            l = lines[i]
            if not l.strip():
                break
            if re.match(r"^#{1,6}(?:\s|$)", l) or re.match(r"^[-*] ", l):
                break
            if l.strip().startswith("```") or l.strip().startswith("|") or l.strip().startswith(">"):
                break
            if re.match(r"^-{3,}$", l.strip()):
                break
            para.append(_inline(l))
            i += 1
        if para:
            out.append(f'<p>{" ".join(para)}</p>')

    flush_list()
    return "\n".join(out)


def parse_frontmatter(text: str) -> tuple[dict, str]:
    opening = re.match(r"\A---[ \t]*(?:\r?\n|\Z)", text)
    if opening is None:
        return {}, text
    remaining = text[opening.end():]
    closing = re.search(r"^---[ \t]*(?:\r?\n|\Z)", remaining, re.MULTILINE)
    if closing is None:
        raise ValueError("missing closing --- delimiter")
    try:
        import yaml
    except ImportError as exc:
        raise ValueError("PyYAML is required to parse report frontmatter") from exc

    class ReportLoader(yaml.SafeLoader):
        # Preserve the input spelling: the report date validator checks both
        # ISO format and calendar validity (including impossible dates).
        def construct_object(self, node, deep=False):
            if node.tag == "tag:yaml.org,2002:timestamp":
                return self.construct_scalar(node)
            return super().construct_object(node, deep=deep)

    try:
        meta = yaml.load(remaining[:closing.start()], Loader=ReportLoader)
    except (yaml.YAMLError, ValueError) as exc:
        raise ValueError("invalid YAML") from exc
    if meta is not None and not isinstance(meta, dict):
        raise ValueError("expected a YAML mapping")
    return meta or {}, remaining[closing.end():].strip()


# ---------------------------------------------------------------------------
# Report HTML template
# ---------------------------------------------------------------------------

# CSS is extracted once so the template stays readable.
_REPORT_CSS = """\
    :root {
      --paper-bg: #ffffff;
      --paper-text: #111111;
      --paper-muted: #666666;
      --paper-accent: #ef4444;
      --font-serif: 'EB Garamond', Georgia, serif;
      --font-sans: 'Bricolage Grotesque', sans-serif;
      --font-mono: 'JetBrains Mono', monospace;
    }
    * { box-sizing: border-box; }
    body {
      background: #f4f4f2;
      color: var(--paper-text);
      font-family: var(--font-serif);
      font-variant-numeric: oldstyle-nums;
      line-height: 1.6;
      margin: 0;
      padding: 6rem 1rem;
      -webkit-font-smoothing: antialiased;
      overflow-wrap: break-word;
    }
    .paper {
      background: var(--paper-bg);
      max-width: 820px;
      margin: 0 auto;
      padding: 6rem 7rem;
      box-shadow: 0 1px 3px rgba(0,0,0,0.05), 0 10px 40px rgba(0,0,0,0.02);
      position: relative;
      counter-reset: section;
      overflow-wrap: break-word;
    }
    header { text-align: center; margin-bottom: 5rem; }
    .paper-journal-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding-bottom: 1.5rem;
      margin-bottom: 3rem;
      border-bottom: 1px solid #e0e0dc;
    }
    .paper-journal-logo {
      display: flex;
      align-items: center;
      gap: 0.5rem;
      text-decoration: none;
      color: #c8a84b;
      font-family: var(--font-sans);
      font-weight: 600;
      font-size: 0.9rem;
      letter-spacing: 0.04em;
    }
    .paper-journal-logo img {
      filter: invert(72%) sepia(40%) saturate(600%) hue-rotate(5deg) brightness(95%);
    }
    .paper-journal-series {
      font-family: var(--font-sans);
      font-size: 0.75rem;
      letter-spacing: 0.1em;
      text-transform: uppercase;
      color: #999;
    }
    h1 {
      font-family: var(--font-serif);
      font-size: 2.6rem;
      font-weight: 500;
      margin-bottom: 1.5rem;
      line-height: 1.1;
      letter-spacing: -0.01em;
    }
    .authors {
      font-family: var(--font-serif);
      font-variant-caps: small-caps;
      font-size: 1.2rem;
      margin-bottom: 0.5rem;
      letter-spacing: 0.02em;
    }
    .date { font-family: var(--font-serif); font-size: 1.1rem; color: var(--paper-text); }
    .abstract { margin: 4rem 0; padding: 0 3rem; }
    .abstract-title {
      font-family: var(--font-sans);
      font-weight: 700;
      text-align: center;
      margin-bottom: 0.8rem;
      text-transform: uppercase;
      letter-spacing: 0.12em;
      font-size: 0.75rem;
      color: var(--paper-muted);
    }
    .abstract-content { font-style: italic; text-align: justify; hyphens: auto; font-size: 1.05rem; line-height: 1.5; }
    h2 {
      font-family: var(--font-sans);
      font-size: 0.9rem;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.1em;
      margin-top: 4rem;
      margin-bottom: 1.5rem;
      counter-increment: section;
      display: flex;
      align-items: baseline;
      gap: 0.5rem;
    }
    h2::before { content: counter(section) ". "; }
    h3 { font-family: var(--font-serif); font-size: 1.3rem; font-weight: 600; margin-top: 2.5rem; margin-bottom: 1rem; }
    p { text-align: justify; margin-bottom: 1.5rem; hyphens: auto; overflow-wrap: break-word; }
    .two-column { display: grid; grid-template-columns: 1fr 1fr; gap: 3rem; margin: 2.5rem 0; }
    ul { padding-left: 1.2rem; list-style-type: square; }
    li { margin-bottom: 0.6rem; }
    code { font-family: var(--font-mono); background: #f7f7f7; padding: 0.15rem 0.35rem; font-size: 0.85em; border: 1px solid #eee; word-break: break-word; }
    pre { background: #f7f7f7; border: 1px solid #eee; padding: 1.2rem 1.5rem; overflow-x: auto; margin: 2rem 0; }
    pre code { background: none; border: none; padding: 0; font-size: 0.85rem; }
    blockquote { border-left: 3px solid #c8a84b; margin: 2rem 0; padding: 1rem 1.5rem; background: #fafaf8; color: #444; font-style: italic; }
    .report-table-scroll { max-width: 100%; overflow-x: auto; overscroll-behavior-inline: contain; -webkit-overflow-scrolling: touch; }
    .report-table-scroll:focus-visible { outline: 2px solid var(--paper-accent); outline-offset: 3px; }
    table { width: max-content; min-width: 100%; border-collapse: collapse; margin: 3rem 0; font-family: var(--font-serif); font-size: 1rem; }
    thead tr { border-top: 2px solid var(--paper-text); border-bottom: 1px solid var(--paper-text); }
    th { font-weight: 600; text-align: left; padding: 0.8rem 0.5rem; font-variant-caps: small-caps; }
    td { padding: 0.8rem 0.5rem; border-bottom: 0.5px solid #eee; vertical-align: top; }
    tbody tr:last-child { border-bottom: 2px solid var(--paper-text); }
    .chart-container { margin: 4.5rem -2rem; padding: 2.5rem; background: #ffffff; border: 1px solid #eee; }
    .chart-caption { text-align: center; font-size: 0.85rem; color: var(--paper-muted); margin-top: 1.5rem; line-height: 1.4; }
    .references { margin-top: 6rem; padding-top: 3rem; border-top: 1px solid #eee; }
    .ref-item { font-size: 0.9rem; margin-bottom: 1.2rem; text-indent: -1.8rem; padding-left: 1.8rem; text-align: left; }
    .footer-nav { margin-top: 5rem; text-align: center; font-family: var(--font-sans); font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.1em; }
    .footer-nav a { color: var(--paper-text); text-decoration: none; border-bottom: 1px solid #ddd; padding-bottom: 2px; transition: border-color 0.2s; }
    .footer-nav a:hover { border-color: var(--paper-accent); }
    .floating-cluster {
      position: fixed; top: 2rem; right: 2rem; z-index: 1000;
      display: flex; align-items: center; gap: 0.5rem;
    }
    .pja-btn {
      background: #fff; border: 1px solid #d0d0cc; border-radius: 0; color: #888;
      cursor: pointer; display: inline-flex; align-items: center; justify-content: center;
      width: 2rem; height: 2rem; padding: 0; text-decoration: none;
      transition: color 0.15s, border-color 0.15s; flex-shrink: 0;
    }
    .pja-btn:hover { color: #111; border-color: #111; }
    .pja-btn.copied { color: #16a34a; border-color: #16a34a; }
    .pja-btn svg { width: 15px; height: 15px; display: block; }
    .floating-changelog-btn {
      background: #000; color: #fff; border: none;
      padding: 0.8rem 1.4rem;
      font-family: var(--font-sans); font-weight: 700; font-size: 0.7rem;
      text-transform: uppercase; letter-spacing: 0.15em; cursor: pointer;
      box-shadow: 0 10px 30px rgba(0,0,0,0.15);
      transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
    }
    .floating-changelog-btn:hover { transform: translateY(-2px); box-shadow: 0 15px 40px rgba(0,0,0,0.2); background: #111; }
    .meta-sidebar {
      position: fixed; top: 0; right: 0; bottom: 0; width: 400px;
      background: #000; color: #fff; z-index: 2000;
      transform: translateX(100%); transition: transform 0.4s cubic-bezier(0.16, 1, 0.3, 1);
      display: flex; flex-direction: column; border-left: 1px solid #222;
    }
    .meta-sidebar.open { transform: translateX(0); }
    .ms-header { padding: 1.5rem; border-bottom: 1px solid #222; display: flex; justify-content: space-between; align-items: center; }
    .ms-header h2 { margin: 0 !important; border: none !important; font-size: 1.2rem !important; font-family: 'EB Garamond', serif !important; counter-reset: none !important; }
    .ms-header h2::before { content: none !important; }
    .ms-body { flex: 1; overflow-y: auto; padding: 1.5rem; font-family: 'Bricolage Grotesque', sans-serif; }
    .ms-close { background: none; border: none; color: #666; font-size: 1.5rem; cursor: pointer; }
    @media (max-width: 768px) {
      .paper { padding: 3rem 2rem; }
      body { padding: 1rem 0; }
      .floating-cluster { top: 0.75rem; right: 0.75rem; }
      .floating-changelog-btn { padding: 0.4rem 0.8rem; font-size: 0.7rem; }
      .meta-sidebar { width: 100%; }
    }"""

_CHANGELOG_JS = """\
    const sidebar = document.getElementById('metaSidebar');
    const openBtn = document.getElementById('viewChangelogBtn');
    const closeBtn = document.getElementById('closeChangelogBtn');
    if (openBtn) openBtn.addEventListener('click', () => sidebar.classList.add('open'));
    if (closeBtn) closeBtn.addEventListener('click', () => sidebar.classList.remove('open'));
    async function loadChangelog() {
      try {
        const res = await fetch('../../graph/gaia.json');
        const gaia = await res.json();
        const body = document.getElementById('changelogBody');
        body.innerHTML = '';
        let events = [];
        gaia.skills.forEach(s => {
          if (s.timeline) s.timeline.forEach(e => events.push({ ...e, skillName: s.name }));
        });
        events.sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp));
        events.slice(0, 50).forEach(ev => {
          const item = document.createElement('div');
          item.style.cssText = 'margin-bottom:1rem;padding-bottom:1rem;border-bottom:1px solid #111';
          const header = document.createElement('div');
          header.style.cssText = "font-family:'JetBrains Mono',monospace;font-size:0.7rem;color:#666;margin-bottom:0.3rem";
          header.textContent = `${new Date(ev.timestamp).toLocaleDateString()} · ${(ev.action || '').toUpperCase()}`;
          const title = document.createElement('div');
          title.style.cssText = 'font-weight:500;font-size:0.9rem;color:#fff';
          title.textContent = ev.skillName || '';
          const details = document.createElement('div');
          details.style.cssText = 'font-size:0.8rem;color:#aaa;margin-top:0.2rem';
          details.textContent = ev.details || '';
          item.appendChild(header);
          item.appendChild(title);
          item.appendChild(details);
          body.appendChild(item);
        });
      } catch (e) { console.error('Failed to load changelog', e); }
    }
    loadChangelog();

    (function() {
      var shareBtn = document.getElementById('reportShareBtn');
      var copyBtn = document.getElementById('reportCopyLinkBtn');
      function flashBtn(b) { b.classList.add('copied'); setTimeout(function() { b.classList.remove('copied'); }, 1500); }
      if (shareBtn) shareBtn.addEventListener('click', function() {
        var url = location.href, title = document.title;
        if (navigator.share) { navigator.share({ title: title, url: url }).catch(function() {}); }
        else if (navigator.clipboard) { navigator.clipboard.writeText(url).then(function() { flashBtn(shareBtn); }); }
      });
      if (copyBtn) copyBtn.addEventListener('click', function() {
        if (navigator.clipboard) navigator.clipboard.writeText(location.href).then(function() { flashBtn(copyBtn); });
      });
    })();"""


def render_report_html(
    title: str,
    author: str,
    display_date: str,
    abstract: str,
    body_html: str,
    back_href: str = "../../index.html",
    chart_data_file: str | None = None,
    download_name: str = "",
) -> str:
    chart_script_tag = '<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>' if chart_data_file else ""

    esc_title = html.escape(title)
    esc_author = html.escape(author)
    esc_abstract = html.escape(abstract)
    display_date_esc = html.escape(display_date)
    esc_download_name = html.escape(download_name, quote=True)
    download_href = _safe_url(download_name, default="#")
    esc_download_href = html.escape(download_href, quote=True)
    back_href = _safe_url(back_href, default="../../index.html")
    esc_back_href = html.escape(back_href, quote=True)

    chart_section = ""
    chart_init = ""
    if chart_data_file:
        chart_url_js = json.dumps(chart_data_file).replace("<", "\\u003c")
        chart_section = (
            '<div class="chart-container">'
            '<canvas id="timelineChart"></canvas>'
            '<div class="chart-caption" id="chartCaption">Figure 1</div>'
            "</div>"
        )
        chart_init = f"""\
    async function initChart() {{
      try {{
        const res = await fetch({chart_url_js});
        const data = await res.json();
        const ctx = document.getElementById('timelineChart').getContext('2d');
        if (data.caption) {{
          const cap = document.getElementById('chartCaption');
          if (cap) cap.textContent = data.caption;
        }}
        new Chart(ctx, {{
          type: data.type || 'line',
          data: {{
            labels: data.labels,
            datasets: data.datasets.map(ds => {{
              const isDoughnut = (data.type === 'doughnut');
              return {{
                label: ds.label,
                data: ds.data,
                borderColor: isDoughnut ? '#ffffff' : ds.color,
                backgroundColor: isDoughnut ? ds.color : (ds.color + '22'),
                borderWidth: 2,
                fill: !isDoughnut,
                tension: 0.3,
                pointRadius: isDoughnut ? undefined : 0,
                pointHoverRadius: isDoughnut ? undefined : 5
              }};
            }})
          }},
          options: {{
            responsive: true,
            plugins: {{
              legend: {{
                position: (data.type === 'doughnut') ? 'right' : 'bottom',
                labels: {{ font: {{ family: 'JetBrains Mono', size: 10 }} }}
              }},
              tooltip: {{
                mode: (data.type === 'doughnut') ? 'average' : 'index',
                intersect: (data.type === 'doughnut')
              }}
            }},
            scales: (data.type === 'doughnut') ? {{}} : {{
              x: {{ grid: {{ display: false }}, ticks: {{ font: {{ family: 'JetBrains Mono', size: 9 }} }} }},
              y: {{ beginAtZero: true, grid: {{ color: '#eee' }}, ticks: {{ font: {{ family: 'JetBrains Mono', size: 9 }} }} }}
            }}
          }}
        }});
      }} catch (e) {{ console.error('Chart failed', e); }}
    }}
    initChart();"""

    abstract_html = (
        f'    <section class="abstract">\n'
        f'      <div class="abstract-title">Abstract</div>\n'
        f'      <div class="abstract-content">{esc_abstract}</div>\n'
        f'    </section>'
        if abstract
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc_title} — Gaia</title>
  <link rel="icon" type="image/svg+xml" href="../../assets/marks/diamond-seal.svg">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400;0,500;0,600;1,400&family=Bricolage+Grotesque:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap">
{chart_script_tag}
  <link rel="stylesheet" href="../../css/tokens.css">
  <link rel="stylesheet" href="../../css/shell-lens.css">
  <link rel="stylesheet" href="../../css/paper-shell.css">
  <style>
{_REPORT_CSS}
  </style>
</head>
<body class="paper-page">
  <nav id="site-nav"></nav>
  <script src="../../js/mounts.js"></script>
  <script src="../../js/site-nav.js"></script>

  <div class="floating-cluster">
    <button type="button" class="pja-btn" id="reportShareBtn" aria-label="Share report">
      <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <circle cx="15" cy="5" r="2"/><circle cx="5" cy="10" r="2"/><circle cx="15" cy="15" r="2"/>
        <line x1="7" y1="9" x2="13" y2="6"/><line x1="7" y1="11" x2="13" y2="14"/>
      </svg>
    </button>
    <a href="{esc_download_href}" download="{esc_download_name}" class="pja-btn" aria-label="Download report">
      <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M10 3v9m0 0l-3.5-3.5M10 12l3.5-3.5"/><path d="M4 15h12"/>
      </svg>
    </a>
    <button type="button" class="pja-btn" id="reportCopyLinkBtn" aria-label="Copy link">
      <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M8.5 11.5a4.5 4.5 0 006.364 0l2-2a4.5 4.5 0 00-6.364-6.364L9 4.636"/>
        <path d="M11.5 8.5a4.5 4.5 0 00-6.364 0l-2 2a4.5 4.5 0 006.364 6.364L11 15.364"/>
      </svg>
    </button>
    <button type="button" class="floating-changelog-btn" id="viewChangelogBtn">View Changelog</button>
  </div>

  <aside id="metaSidebar" class="meta-sidebar">
    <div class="ms-header">
      <h2>Meta Changelog</h2>
      <button type="button" class="ms-close" id="closeChangelogBtn">✕</button>
    </div>
    <div class="ms-body" id="changelogBody">
      <div style="color:#666;font-size:0.9rem">Loading Skill Tree history…</div>
    </div>
  </aside>

  <article class="paper">
    <div class="paper-journal-header">
      <a href="../../index.html" class="paper-journal-logo" aria-label="Gaia Skill Tree">
        <img src="../../assets/marks/diamond-seal.svg" alt="Gaia" width="28" height="28">
        <span>Gaia Skill Tree</span>
      </a>
      <span class="paper-journal-series">Meta Audit Series</span>
    </div>
    <header>
      <h1>{esc_title}</h1>
      <div class="authors">{esc_author}</div>
      <div class="date">{display_date_esc}</div>
    </header>

{abstract_html}
{chart_section}
    {body_html}

    <div class="footer-nav">
      <a href="{esc_back_href}">← Back to Gaia</a>
    </div>
  </article>

  <script>
{_CHANGELOG_JS}
{chart_init}
  </script>
  <div id="site-footer-mount"></div>
  <script src="../../js/site-footer.js"></script>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Post creation logic
# ---------------------------------------------------------------------------

def create_announcement(args) -> dict:
    post_date = args.date or str(date.today())
    label = args.label or DEFAULT_LABELS["announcement"]
    post_id = f"{post_date}-{slugify(args.title)}"
    return {
        "id": post_id,
        "type": "announcement",
        "date": post_date,
        "title": args.title,
        "summary": args.summary,
        "label": label,
        "url": args.url or "#",
    }


def create_link(args) -> dict:
    if not args.url:
        sys.exit("error: --url is required for link type")
    post_date = args.date or str(date.today())
    label = args.label or DEFAULT_LABELS["link"]
    post_id = f"{post_date}-{slugify(args.title)}"
    return {
        "id": post_id,
        "type": "link",
        "date": post_date,
        "title": args.title,
        "summary": args.summary,
        "label": label,
        "url": args.url,
    }


def create_report(args) -> dict:
    if not args.source:
        sys.exit("error: --source is required for report type")

    source_path = Path(args.source)
    if not source_path.is_absolute():
        source_path = ROOT / source_path
    if not source_path.exists():
        sys.exit(f"error: source file not found: {source_path}")

    raw = source_path.read_text(encoding="utf-8")
    try:
        fm, body_md = parse_frontmatter(raw)
    except ValueError as exc:
        sys.exit(f"error: invalid report frontmatter: {exc}")

    post_date = args.date if args.date is not None else fm.get("date", date.today().isoformat())
    if not isinstance(post_date, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", post_date):
        sys.exit("error: report date must be a valid YYYY-MM-DD date")
    try:
        date.fromisoformat(post_date)
    except ValueError:
        sys.exit("error: report date must be a valid YYYY-MM-DD date")

    title = args.title or fm.get("title", "Untitled Report")
    summary = args.summary or fm.get("summary", "")
    label = args.label or fm.get("label") or DEFAULT_LABELS["report"]
    author = args.author or fm.get("author") or DEFAULT_AUTHOR
    abstract = fm.get("abstract") or summary
    chart_file = args.chart or fm.get("chart")

    slug = slugify(title)
    filename = f"{post_date}-{slug}.html"
    out_path = REPORTS_DIR / filename
    expectedReports = ROOT.resolve() / "docs" / "meta" / "reports"
    reportPaths = (expectedReports.parent.parent, expectedReports.parent, expectedReports, out_path)
    if (any(path.is_symlink() for path in reportPaths)
            or out_path.resolve().parent != expectedReports):
        sys.exit("error: report output must be a direct file inside the reports directory (no symlinks)")
    rel_url = f"meta/reports/{filename}"

    global INCLUDE_BASE
    INCLUDE_BASE = source_path.parent
    body_html = md_to_html(body_md)
    html = render_report_html(
        title=title,
        author=author,
        display_date=fmt_date_display(post_date),
        abstract=abstract,
        body_html=body_html,
        chart_data_file=chart_file,
        download_name=filename,
    )

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    print(f"  [ok] Rendered report -> {out_path.relative_to(ROOT)}")

    return {
        "id": f"{post_date}-{slug}",
        "type": "report",
        "date": post_date,
        "title": title,
        "summary": summary,
        "label": label,
        "url": rel_url,
        "author": author,
        "source": str(source_path.relative_to(ROOT)).replace("\\", "/"),
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Add a new post (announcement / link / report) to the Gaia site.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("type", choices=["announcement", "link", "report"],
                        help="Post type")
    parser.add_argument("title", help="Post title")
    parser.add_argument("summary", help="Short summary shown in the queue card")
    parser.add_argument("--date", metavar="YYYY-MM-DD", help="Publication date (default: today)")
    parser.add_argument("--label", metavar="TEXT", help="Badge label")
    parser.add_argument("--author", metavar="NAME", help="Author name (reports only)")
    parser.add_argument("--url", metavar="URL", help="URL (required for link; optional for report)")
    parser.add_argument("--source", metavar="PATH", help="Markdown source file (reports only)")
    parser.add_argument("--chart", metavar="PATH", help="Chart JSON file path relative to reports/ dir")
    hero_grp = parser.add_mutually_exclusive_group()
    hero_grp.add_argument("--hero", action="store_true", default=None,
                          help="Legacy: update the hero-audit-btn zone, only on a page that still "
                               "has gaia-hero-post markers (the redesigned homepage has none; no-op there)")
    hero_grp.add_argument("--no-hero", dest="hero", action="store_false",
                          help="Legacy: skip the hero-audit-btn zone update (accepted; no-op on the redesigned homepage)")
    args = parser.parse_args()

    print(f"\n> Creating {args.type} post: {args.title!r}")

    creators = {
        "announcement": create_announcement,
        "link": create_link,
        "report": create_report,
    }
    post = creators[args.type](args)

    # Prepend (newest first)
    posts = load_posts()
    posts = [p for p in posts if p.get("id") != post["id"]]  # replace if same id
    posts.insert(0, post)
    save_posts(posts)

    # Decide whether to update hero button
    update_hero = args.hero
    if update_hero is None:
        update_hero = args.type == "report"

    hero_url = post.get("url") if update_hero else None
    hero_label = post.get("label") if update_hero else None

    patch_index(posts, hero_url=hero_url, hero_label=hero_label)
    patch_meta_html(posts)
    try:
        stale = refreshPages()
    except PrerenderError as err:
        print(f"  [error] {err}", file=sys.stderr)
        sys.exit(1)
    pages = [ROOT / rel for rel in stale]
    url = post.get("url", "")
    if url.endswith(".html") and not url.startswith(("http://", "https://")):
        pages.insert(0, ROOT / "docs" / url)
    injectStructuredData(pages)
    print(f"\n[done] Post id: {post['id']}\n")


if __name__ == "__main__":
    main()
