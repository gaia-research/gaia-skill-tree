#!/usr/bin/env python3
"""
buildSkillsIndex.py — generate docs/okf/index.json from existing OKF markdown files.

Reads docs/okf/skills/<family>/*.md and emits docs/okf/index.json, a public
machine-readable summary of the generic skills. The site page that read it
(docs/skills/) was removed in 59ee5a960, so any reader is outside this repo.

Deterministic: generatedAt is null (avoids timestamp drift on unrelated PRs).

Usage:
    python scripts/buildSkillsIndex.py            # write docs/okf/index.json
    python scripts/buildSkillsIndex.py --check    # exit 1 if stale
    python scripts/buildSkillsIndex.py --out <p>  # custom output path
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OKF_DIR = ROOT / "docs" / "okf"
# "basic" and "fusion" are the live types. "extra" and "ultimate" were folded
# into "fusion" (#997); they stay as empty families, in their old positions, so
# an outside reader of the file that looks them up doesn't break.
FAMILIES = ["basic", "extra", "ultimate", "fusion"]



def _frontmatter_value(fm: str, key: str) -> str:
    """Return one frontmatter value. build_okf_bundle.py writes them as JSON strings."""
    match = re.search(rf"^{key}:[ \t]*(.*)$", fm, re.MULTILINE)
    raw = match.group(1).strip() if match else ""
    return json.loads(raw).strip() if raw.startswith('"') else raw


def _parse_skill(md_path: Path) -> dict:
    """Extract id, name, summary from an OKF markdown file."""
    skill_id = md_path.stem  # filename without .md
    text = md_path.read_text(encoding="utf-8")

    # Frontmatter window
    fm_match = re.match(r'^---\n(.*?)\n---', text, re.DOTALL)
    fm = fm_match.group(1) if fm_match else ""

    name = _frontmatter_value(fm, "title") or skill_id.replace("-", " ").title()
    summary = _frontmatter_value(fm, "description")

    return {"id": skill_id, "name": name, "summary": summary}


def build_index() -> dict:
    """Read OKF markdown files and assemble the index payload."""
    families = []
    for family_id in FAMILIES:
        skill_dir = OKF_DIR / "skills" / family_id
        if not skill_dir.is_dir():
            families.append({"id": family_id, "count": 0, "skills": []})
            continue
        skill_files = sorted(
            [p for p in skill_dir.glob("*.md") if p.name != "index.md"]
        )
        skills = [_parse_skill(p) for p in skill_files]
        families.append({"id": family_id, "count": len(skills), "skills": skills})

    return {
        "schemaVersion": "1.0.0",
        "generatedAt": None,  # frozen null — avoids timestamp drift (CLAUDE.md §Decorative)
        "families": families,
    }


def render(payload: dict) -> str:
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate docs/okf/index.json")
    parser.add_argument("--check", action="store_true", help="Exit 1 if file is stale")
    parser.add_argument("--out", default=str(OKF_DIR / "index.json"), help="Output path")
    args = parser.parse_args(argv)

    payload = build_index()
    rendered = render(payload)
    out_path = Path(args.out)

    if args.check:
        if not out_path.exists():
            print("docs/okf/index.json missing -- run buildSkillsIndex.py to create it")
            return 1
        existing = out_path.read_text(encoding="utf-8")
        if existing == rendered:
            return 0
        print("docs/okf/index.json is stale -- run buildSkillsIndex.py to regenerate")
        return 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(rendered, encoding="utf-8")
    total = sum(f["count"] for f in payload["families"])
    print(f"[OK] docs/okf/index.json written ({total} skills across {len(payload['families'])} families)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
