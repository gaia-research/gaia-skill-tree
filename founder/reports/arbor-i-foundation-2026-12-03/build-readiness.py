#!/usr/bin/env python3
"""Render READINESS.md in this folder to readiness.html: a local, offline review page for the founder.

Usage: python3 build-readiness.py   (from anywhere; reads and writes beside this file)
Handles the Markdown READINESS.md uses: headings, paragraphs, nested lists, tables, fenced code,
block quotes and HTML comments (dropped). Nothing is fetched; the page has no script.
"""
import html
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIST_RE = re.compile(r"^(\s*)([-*]|\d+\.)\s+(.*)$")


def esc(text):
    return html.escape(text, quote=True)


def inline(text):
    codes = []

    def stash(m):
        codes.append("<code>%s</code>" % esc(m.group(1)))
        return "\x00%d\x00" % (len(codes) - 1)

    text = re.sub(r"`([^`]+)`", stash, text)
    text = esc(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"<em>\1</em>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', text)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)


def is_sep(line):
    return bool(re.match(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$", line))


def cells(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def render_list(lines, i):
    """Render the list starting at lines[i]; returns (html, next index). Nesting follows indentation."""
    base = len(LIST_RE.match(lines[i]).group(1))
    ordered = LIST_RE.match(lines[i]).group(2)[0].isdigit()
    items = []
    while i < len(lines):
        m = LIST_RE.match(lines[i])
        if not m or len(m.group(1)) != base:
            if m and len(m.group(1)) > base and items:
                sub, i = render_list(lines, i)
                items[-1] += sub
                continue
            if not lines[i].strip() and i + 1 < len(lines):
                nxt = LIST_RE.match(lines[i + 1])
                if nxt and len(nxt.group(1)) >= base:
                    i += 1
                    continue
            if lines[i].strip() and not m and items and (len(lines[i]) - len(lines[i].lstrip())) > base:
                items[-1] += " " + inline(lines[i].strip())
                i += 1
                continue
            break
        items.append(inline(m.group(3)))
        i += 1
    tag = "ol" if ordered else "ul"
    return "<%s>%s</%s>" % (tag, "".join("<li>%s</li>" % it for it in items), tag), i


def render(source):
    source = re.sub(r"<!--.*?-->", "", source, flags=re.S)
    lines = source.splitlines()
    out, i, n = [], 0, len(lines)
    title = "Arbor I foundation readiness"
    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("```"):
            j = i + 1
            while j < n and not lines[j].startswith("```"):
                j += 1
            out.append("<pre><code>%s</code></pre>" % esc("\n".join(lines[i + 1:j])))
            i = j + 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            level, text = len(m.group(1)), m.group(2).strip()
            if level == 1:
                title = text
            slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
            out.append('<h%d id="%s">%s</h%d>' % (level, slug, inline(text), level))
            i += 1
            continue
        if line.startswith(">"):
            buf = []
            while i < n and lines[i].startswith(">"):
                buf.append(lines[i].lstrip(">").strip())
                i += 1
            out.append("<blockquote><p>%s</p></blockquote>" % inline(" ".join(buf)))
            continue
        if line.lstrip().startswith("|") and i + 1 < n and is_sep(lines[i + 1]):
            head = cells(line)
            i += 2
            rows = []
            while i < n and lines[i].lstrip().startswith("|"):
                rows.append(cells(lines[i]))
                i += 1
            th = "".join("<th>%s</th>" % inline(c) for c in head)
            tb = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in r) for r in rows)
            out.append("<table><thead><tr>%s</tr></thead><tbody>%s</tbody></table>" % (th, tb))
            continue
        if LIST_RE.match(line):
            block, i = render_list(lines, i)
            out.append(block)
            continue
        buf = [line.strip()]
        i += 1
        while i < n and lines[i].strip() and not re.match(r"^(#{1,6}\s|```|>|\s*\|)", lines[i]) and not LIST_RE.match(lines[i]):
            buf.append(lines[i].strip())
            i += 1
        out.append("<p>%s</p>" % inline(" ".join(buf)))
    return title, "\n".join(out)


CSS = """
:root { color-scheme: light dark; --ink: CanvasText; --bg: Canvas; --rule: color-mix(in srgb, CanvasText 18%, transparent);
        --soft: color-mix(in srgb, CanvasText 6%, transparent); --accent: LinkText; }
body { margin: 0; background: var(--bg); color: var(--ink); font: 16px/1.55 ui-sans-serif, system-ui, sans-serif; }
main { max-width: 52rem; margin: 0 auto; padding: 3rem 1.5rem 6rem; }
h1 { font-size: 1.9rem; line-height: 1.2; margin: 0 0 .25rem; }
h2 { font-size: 1.3rem; margin: 2.6rem 0 .6rem; padding-top: 1rem; border-top: 1px solid var(--rule); }
h3 { font-size: 1.05rem; margin: 1.6rem 0 .4rem; }
p, li { max-width: 46rem; }
ul, ol { padding-left: 1.4rem; } li { margin: .2rem 0; }
code { font: .88em ui-monospace, SFMono-Regular, Menlo, monospace; background: var(--soft); padding: .05em .3em; border-radius: 3px; }
pre { background: var(--soft); padding: .9rem 1rem; overflow-x: auto; border-radius: 6px; }
pre code { background: none; padding: 0; font-size: .82rem; line-height: 1.45; }
blockquote { margin: 1rem 0; padding: .2rem 1rem; border-left: 3px solid var(--accent); }
table { border-collapse: collapse; width: 100%; margin: 1rem 0; font-size: .92rem; }
th, td { text-align: left; vertical-align: top; padding: .45rem .6rem; border-bottom: 1px solid var(--rule); }
th { font-weight: 600; }
a { color: var(--accent); }
.meta { color: color-mix(in srgb, CanvasText 60%, transparent); font-size: .9rem; margin-bottom: 2rem; }
"""


def main():
    title, body = render((HERE / "READINESS.md").read_text())
    page = ("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>%s</title><style>%s</style></head><body><main>"
            "<p class=\"meta\">Local review page, rendered from READINESS.md in this folder. "
            "The Markdown file is the record.</p>%s</main></body></html>\n") % (esc(title), CSS, body)
    (HERE / "readiness.html").write_text(page)
    print("wrote", HERE / "readiness.html")


if __name__ == "__main__":
    main()
