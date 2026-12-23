#!/usr/bin/env python3
"""migrate_meta_changelog_sink.py - retire the legacy changelog-sidebar HTML sink.

Early docs/meta/reports pages shipped a changelog sidebar that built each event
row with one template literal assigned to ``item.innerHTML`` and interpolated
``ev.skillName`` / ``ev.details`` straight into markup. ``add_post._CHANGELOG_JS``
now builds the same row with createElement + textContent. This tool swaps the
single legacy statement in an already-rendered page for that safe block, and
touches nothing else (no re-render, no cache-bust or JSON-LD changes).

For each file the tool:
  * requires exactly one ``item.innerHTML = `...`;`` statement and refuses the
    file when it is absent (unless the safe block is already present, which is
    an idempotent no-op) or ambiguous;
  * refuses a template that is not the known three-div row with the known four
    interpolations, so a hand-edited variant is never silently rewritten;
  * keeps the page's own indentation and inline style strings, so the sidebar
    looks identical.

Usage:
    python scripts/migrate_meta_changelog_sink.py FILE [FILE ...]
    python scripts/migrate_meta_changelog_sink.py --check FILE [FILE ...]
"""
from __future__ import annotations

import argparse
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

LEGACY = re.compile(r"^(?P<indent>[ \t]*)item\.innerHTML = `(?P<tpl>[^`]*)`;[ \t]*\n", re.M)
ROW = re.compile(
    r'\s*<div style="(?P<s1>[^"]*)">\s*(?P<t1>.*?)\s*</div>'
    r'\s*<div style="(?P<s2>[^"]*)">\s*(?P<t2>.*?)\s*</div>'
    r'\s*<div style="(?P<s3>[^"]*)">\s*(?P<t3>.*?)\s*</div>\s*',
    re.S,
)
EXPECTED = (
    "${new Date(ev.timestamp).toLocaleDateString()} · ${ev.action.toUpperCase()}",
    "${ev.skillName}",
    "${ev.details}",
)
CSS = re.compile(r"^(?P<lead>\s*(?:header|title|details)\.style\.cssText = )(?:'[^']*'|\"[^\"]*\");$")


def loadSafeBlock() -> list:
    """The header/title/details lines of add_post._CHANGELOG_JS, dedented."""
    spec = importlib.util.spec_from_file_location("add_post", ROOT / "scripts" / "add_post.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    lines = module._CHANGELOG_JS.splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.lstrip().startswith("const header = "))
    end = next(i for i, ln in enumerate(lines) if ln.strip() == "item.appendChild(details);")
    block = lines[start:end + 1]
    base = len(block[0]) - len(block[0].lstrip())
    return [ln[base:] for ln in block]


def quote(style: str) -> str:
    if "\\" in style or ("'" in style and '"' in style):
        raise ValueError("inline style contains characters that cannot be re-quoted safely")
    return f'"{style}"' if "'" in style else f"'{style}'"


def migrate(text: str) -> tuple:
    """Return (new text, 'migrated' | 'already')."""
    count = text.count("item.innerHTML")
    if count == 0:
        if "header.textContent = " in text and "item.appendChild(details);" in text:
            return text, "already"
        raise ValueError("no legacy item.innerHTML statement and no safe block")
    matches = list(LEGACY.finditer(text))
    if count != 1 or len(matches) != 1:
        raise ValueError(f"ambiguous: {count} item.innerHTML occurrence(s), {len(matches)} migratable")
    match = matches[0]
    row = ROW.fullmatch(match.group("tpl"))
    if not row or tuple(row.group(k) for k in ("t1", "t2", "t3")) != EXPECTED:
        raise ValueError("template is not the known three-div changelog row")
    styles = iter(row.group(k) for k in ("s1", "s2", "s3"))
    out = []
    for line in loadSafeBlock():
        css = CSS.match(line)
        if css:
            line = f"{css.group('lead')}{quote(next(styles))};"
        out.append(match.group("indent") + line if line else line)
    return text[:match.start()] + "\n".join(out) + "\n" + text[match.end():], "migrated"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--check", action="store_true", help="report what would change; write nothing")
    args = parser.parse_args(argv)
    failed = 0
    for path in args.files:
        try:
            with open(path, encoding="utf-8", newline="") as handle:
                text = handle.read()
            new, status = migrate(text)
        except (OSError, ValueError) as exc:
            print(f"[REFUSED] {path}: {exc}", file=sys.stderr)
            failed += 1
            continue
        if status == "migrated" and not args.check:
            with open(path, "w", encoding="utf-8", newline="") as handle:
                handle.write(new)
        print(f"[{status.upper()}] {path}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
