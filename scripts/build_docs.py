#!/usr/bin/env python3
"""Regenerate marker-owned Gaia documentation sections."""

from __future__ import annotations

import re
import argparse
import contextlib
import filecmp
import json
import os
import signal
import subprocess
import sys
import tempfile
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def _child_env() -> dict:
    """Environment for subprocess.run calls that invoke another repo script.

    build_docs.py bootstraps SRC onto its own sys.path above, but that
    in-process mutation is invisible to a spawned child — it never touches
    the actual PYTHONPATH environment variable. A child script with no
    bootstrap of its own (see #1789) then fails to import gaia_cli unless the
    *caller's shell* happened to export PYTHONPATH=src, which --check never
    required. Explicitly threading PYTHONPATH here makes every child see the
    same resolved src/ regardless of how build_docs.py itself was invoked.
    """
    env = dict(os.environ)
    if globals().get("_STRICT_REHEARSAL", False):
        env = {key: value for key, value in env.items() if not key.startswith("GIT_")}
    existing = env.get("PYTHONPATH", "")
    parts = [str(SRC)] + ([existing] if existing else [])
    env["PYTHONPATH"] = os.pathsep.join(parts)
    return env

from gaia_cli.main import PUBLIC_COMMANDS, get_parser  # noqa: E402
from gaia_cli.taxonomy import branchFor, levelNum  # noqa: E402
from gaia_cli.trustFreshness import (  # noqa: E402
    evaluateApiFreshness,
    evaluateInstallabilityFreshness,
    evaluateNamedIndexFreshness,
    evaluateTrustLedgerFreshness,
)

# Handles permanently exempted from redaction badge-dir violations.
# These contributors have ≤1★ skills but their _assets/ dirs are kept
# intentionally. Add a handle here to stop recurring CI noise; the canonical
# definition lives in scripts/validate_redaction.py::REDACTION_BADGE_DIR_EXEMPTIONS
# — keep both sets in sync.
_REDACTION_BADGE_DIR_EXEMPTIONS: frozenset[str] = frozenset({
    "0xdarkmatter",
    "Taoidle",
    "browserbase",
    "changkun",
    "glincker",
    "gooseworks",
    "intelligentcode-ai",
    "yonatangross",
})

# Auto-clean mode (opt-in via --auto-clean). Default False; when enabled the
# script will remove left-only generated files in safe places (okf bundle) when
# running in write mode (not --check). Use cautiously; CI should not enable it.
AUTO_CLEAN: bool = False

# Stage 1 — bring in the schema-driven CSS-token generator so --check can
# verify docs/css/tokens.css is in sync with registry/gaia.json.meta.
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
from generateCssTokens import build_tokens_css, load_gaia  # noqa: E402
from installability import (  # noqa: E402
    assert_no_symlink_components,
    build_installability_projection as _build_installability_projection,
    write_projection,
)


def _read_version() -> str:
    for line in (ROOT / "pyproject.toml").read_text(encoding="utf-8").splitlines():
        if line.startswith("version = "):
            return line.split("=", 1)[1].strip().strip('"')
    return "unknown"


def _replace_region(text: str, start: str, end: str, body: str) -> tuple[str, bool]:
    region = f"{start}\n{body.rstrip()}\n{end}"
    if start not in text or end not in text:
        return text.rstrip() + "\n\n" + region + "\n", True
    before, rest = text.split(start, 1)
    _old, after = rest.split(end, 1)
    updated = before + region + after
    return updated, updated != text


def _strip_ansi(text):
    # This regex identifies the standard ANSI escape sequences
    ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
    return ansi_escape.sub('', text)

def _cli_help() -> str:
    parser, _ = get_parser()
    parser.formatter_class = partial(argparse.RawDescriptionHelpFormatter, width=100)
    parser.usage = (
        "%(prog)s [-h] [--registry REGISTRY] [--global] [--version]\n"
        f"            {{{','.join(PUBLIC_COMMANDS)}}}\n"
        "            ..."
    )
    help_text = _strip_ansi(parser.format_help())
    return f"```text\n{help_text}\n```"


def _layout() -> str:
    return """```text
registry/                 curated registry data and public generated catalogs
registry-for-review/      pending skill batch intake records
skill-trees/              per-user skill-tree.json files
generated-output/         ignored local scan and render output
docs/                     docs site
src/gaia_cli/             Python CLI package
packages/cli-npm/         npm CLI wrapper
scripts/                  validation, rendering, docs, and release helpers
tests/                    Python test suite
```"""


def _versions() -> str:
    version = _read_version()
    return f"""Current Gaia CLI version: `{version}`.

```bash
curl -fsSL https://gaiaskilltree.com/install.sh | sh
```

Python installation alternative:

```bash
pip install gaia-cli
```"""


def _registry_tree() -> str:
    # 1. Get total skills
    graph_path = ROOT / "registry" / "gaia.json"
    if not graph_path.exists():
        return "```text\n(registry not found)\n```"
    graph = json.loads(graph_path.read_text(encoding="utf-8"))
    total_skills = len(graph.get("skills", []))

    # 2. Read docs/tree.md (should have been updated by build_tree_md)
    tree_path = ROOT / "docs" / "tree.md"
    if not tree_path.exists():
        # Try generated-output if docs/tree.md doesn't exist yet
        tree_path = ROOT / "generated-output" / "tree.md"
        
    if not tree_path.exists():
        return "```text\n(tree not yet generated)\n```"
    
    tree_text = tree_path.read_text(encoding="utf-8")
    
    # Extract from code block
    match = re.search(r'```\n(.*?)\n```', tree_text, re.DOTALL)
    if not match:
        return "```text\n(could not parse tree)\n```"
    
    tree_body = match.group(1)
    lines = tree_body.splitlines()
    
    # Skip header/legend
    content_start = -1
    for i, line in enumerate(lines):
        # Legend starts with ◆ but contains other symbols too. 
        # Real skills have a name/id usually containing a slash or starting with /
        if line.startswith("◆ ") and "/" in line and "[" in line and "★]" in line:
            content_start = i
            break
            
    if content_start == -1:
        return f"```text\n{tree_body}\n```"

    import re as _re

    def _extract_ultimate_block(lines: list, start_idx: int) -> tuple[list, int]:
        """Return (block_lines_up_to_15, next_top_level_idx) for a ◆ block."""
        block = [lines[start_idx]]
        i = start_idx + 1
        while i < len(lines) and not lines[i].startswith("◆ ") and not lines[i].startswith("═"):
            if lines[i].startswith("────"):
                i += 1
                continue
            if len(block) < 15:
                depth = lines[i].count("│") + lines[i].count(" ") // 2
                if depth <= 8:
                    block.append(lines[i])
            i += 1
        while block and not block[-1].strip():
            block.pop()
        return block, i

    def _nested_ultimates(lines: list, idx: int) -> set[str]:
        """Names of any ◆ that appear indented inside the block at idx."""
        found: set[str] = set()
        j = idx + 1
        while j < len(lines) and not lines[j].startswith("◆ ") and not lines[j].startswith("═"):
            m = _re.match(r"^\s+[│ ]*[├└]─ ◆ ([\w/.-]+)", lines[j])
            if m:
                found.add(m.group(1))
            j += 1
        return found

    # Preferred samples, in order. A candidate is skipped if it is already
    # nested (as a sub-◆) inside any previously selected sample.
    PREFERRED_SAMPLES = ["mattpocock/skills", "garrytan/gstack"]

    # Build index: name → line idx for top-level ◆ entries
    ultimate_idx: dict[str, int] = {}
    for i in range(content_start, len(lines)):
        m = _re.match(r"^◆ ([\w/.-]+)", lines[i])
        if m:
            ultimate_idx[m.group(1)] = i

    truncated_lines: list[str] = []
    nested_so_far: set[str] = set()

    for sample_name in PREFERRED_SAMPLES:
        if sample_name in nested_so_far:
            continue  # already represented inside a higher-star tree shown above
        idx = ultimate_idx.get(sample_name)
        if idx is None:
            continue
        block, _ = _extract_ultimate_block(lines, idx)
        truncated_lines.extend(block)
        truncated_lines.append("")
        nested_so_far |= _nested_ultimates(lines, idx)

    # Look for Uniques section
    uniques_start = -1
    for j in range(content_start, len(lines)):
        if "Uniques — " in lines[j]:
            uniques_start = j
            break
            
    if uniques_start != -1:
        if truncated_lines and truncated_lines[-1].strip():
            truncated_lines.append("")
        
        # Add Uniques header and first few items
        truncated_lines.append(lines[uniques_start])
        j = uniques_start + 1
        # Skip potential separators
        while j < len(lines) and lines[j].startswith("═"):
            j += 1
        
        count = 0
        while j < len(lines) and not lines[j].startswith("═") and count < 5:
            if lines[j].strip():
                truncated_lines.append(lines[j])
                count += 1
            j += 1
            
    # Clean up trailing empty lines
    while truncated_lines and not truncated_lines[-1].strip():
        truncated_lines.pop()
        
    final_body = "\n".join(truncated_lines)
    return f"```text\n{final_body}\n\n({total_skills} skills total — see docs/tree.md)\n```"


def build_readme(check: bool) -> bool:
    path = ROOT / "README.md"
    text = path.read_text(encoding="utf-8")
    changed = False
    for start, end, body in (
        ("<!-- gaia:version-start -->", "<!-- gaia:version-end -->", _versions()),
        ("<!-- gaia:registry-start -->", "<!-- gaia:registry-end -->", _registry_tree()),
        ("<!-- gaia:cli-start -->", "<!-- gaia:cli-end -->", _cli_help()),
        ("<!-- gaia:layout-start -->", "<!-- gaia:layout-end -->", _layout()),
    ):
        text, did_change = _replace_region(text, start, end, body)
        if did_change and check:
            print('diff', start, end, body)
        changed = changed or did_change
    if changed and not check:
        path.write_text(text, encoding="utf-8")
    return changed


def build_readme_version_only(check: bool) -> bool:
    """Refresh ONLY the README version region (`gaia:version-start/end`).

    Used by `gaia dev release --cache-bust-only` to fold the README version
    string into the release commit without regenerating the registry-tree,
    CLI-help, or layout regions — those depend on the gitignored
    `registry/gaia.json` (Class P) and pulling a stale snapshot into README at
    release time would either fail or manufacture drift. The version region
    depends only on `pyproject.toml`, which is always present, so it is the one
    region that is both version-derived and safe to refresh in a release
    context. Mirrors the HTML `?v=` rewrite done by `build_html_cache_busting`.
    """
    path = ROOT / "README.md"
    if not path.exists():
        return False
    text = path.read_text(encoding="utf-8")
    start, end = "<!-- gaia:version-start -->", "<!-- gaia:version-end -->"
    text, changed = _replace_region(text, start, end, _versions())
    if changed:
        if check:
            print('diff', start, end, "(README version region stale)")
        else:
            path.write_text(text, encoding="utf-8")
            print("cache-bust: updated README.md")
    return changed


def build_health_version_only(check: bool) -> bool:
    """Refresh ONLY `docs/api/v1/health.json` `version` from pyproject.toml.

    health.json is an API contract whose `version` is meaningful, but the
    full API regen masks version stamps in its drift check, so a release that
    skips the full pipeline left it frozen (8.26.10 vs 8.28.1). Version-derived
    and independent of Class P data, so safe in a release context.
    """
    path = ROOT / "docs" / "api" / "v1" / "health.json"
    if not path.exists():
        return False
    text = path.read_bytes().decode("utf-8")
    updated = _VERSION_STAMP_RE.sub(lambda m: f'{m.group(1)}"{_read_version()}"', text, count=1)
    if updated == text:
        return False
    if check:
        print("diff docs/api/v1/health.json (version stale)")
    else:
        path.write_bytes(updated.encode("utf-8"))
        print("cache-bust: updated docs/api/v1/health.json")
    return True


def build_docs_index(check: bool) -> bool:
    path = ROOT / "docs" / "index.html"
    if not path.exists():
        return False
    graph = json.loads((ROOT / "registry" / "gaia.json").read_text(encoding="utf-8"))
    named = json.loads((ROOT / "registry" / "named-skills.json").read_text(encoding="utf-8"))
    named_count = sum(len(entries) for entries in named.get("buckets", {}).values())
    # 'unique' is now a derived BRANCH, not a type value. A generic node's
    # effective rank is its highest named form (namedMaxLevel), which gaia.json
    # skills do not carry inline — derive it from the named-skills buckets and
    # let taxonomy.branchFor() resolve the branch (no suiteComponents + rank>=4
    # -> 'unique'). Counting type=='unique' was always 0 post-Yggdrasil II.
    named_max: dict[str, int] = {}
    for ref, entries in named.get("buckets", {}).items():
        for entry in entries:
            gref = entry.get("genericSkillRef") or ref
            named_max[gref] = max(named_max.get(gref, 0), levelNum(entry.get("level")))
    unique_count = sum(
        1 for s in graph.get("skills", [])
        if branchFor({**s, "namedMaxLevel": named_max.get(s.get("id"), 0)}) == "unique"
    )
    ultimate_count = sum(
        1
        for entries in named.get("buckets", {}).values()
        for entry in entries
        if levelNum(entry.get("level")) >= 5
    )
    body = (
        f"skills={len(graph.get('skills', []))}; namedSkills={named_count}; "
        f"uniqueSkills={unique_count}"
    )
    text = path.read_text(encoding="utf-8")
    changed = False
    regions = (
        ("<!-- gaia:stats-start -->", "<!-- gaia:stats-end -->", f"<!-- {body} -->"),
        (
            "<!-- gaia:homepage-named-start -->",
            "<!-- gaia:homepage-named-end -->",
            str(named_count),
        ),
        (
            "<!-- gaia:homepage-ultimates-start -->",
            "<!-- gaia:homepage-ultimates-end -->",
            str(ultimate_count),
        ),
    )
    for start, end, replacement in regions:
        text, region_changed = _replace_region(text, start, end, replacement)
        changed = changed or region_changed
    if changed and check:
        print('diff', body, f"homepage named={named_count}; ultimates={ultimate_count}")
    if changed and not check:
        path.write_text(text, encoding="utf-8")
    return changed


def build_atlas_pages(check: bool) -> bool:
    """Render the redesigned pages to real HTML from the current generated data.

    The page templates are the browser views themselves (docs/js/atlas-*.js);
    scripts/atlas/prerender.mjs runs them under Node and writes the markup into
    each page between its ``gaia:atlas`` markers, so a build ships complete pages
    and the browser only hydrates them. Runs last, after every data file it
    reads has been written.

    Node is the one requirement. Where it is absent the step is skipped with a
    warning rather than failing the build: the committed pages still carry the
    last render and the browser refreshes them from the live JSON.
    """
    import shutil
    import subprocess

    node = shutil.which("node")
    script = ROOT / "scripts" / "atlas" / "prerender.mjs"
    if not node:
        print(
            "::warning::atlas-pages skipped: Node.js not found. Install Node and "
            "re-run `gaia dev docs` to refresh the prerendered pages.",
            file=sys.stderr,
        )
        return False
    cmd = [node, str(script)] + (["--check"] if check else [])
    res = subprocess.run(
        cmd, cwd=ROOT, capture_output=True, text=True, check=False,
        encoding="utf-8", errors="replace",
    )
    if res.stdout.strip():
        print(res.stdout.strip())
    if res.returncode == 2:
        raise RuntimeError(res.stderr.strip() or "atlas prerender failed")
    if check:
        return res.returncode == 1
    return "0 updated" not in res.stdout


def build_about_stats(check: bool) -> bool:
    path = ROOT / "docs" / "about.html"
    if not path.exists():
        return False
    graph_path = ROOT / "registry" / "gaia.json"
    named_path = ROOT / "registry" / "named-skills.json"
    if not graph_path.exists() or not named_path.exists():
        return False

    graph = json.loads(graph_path.read_text(encoding="utf-8"))
    named = json.loads(named_path.read_text(encoding="utf-8"))
    skills = graph.get("skills", [])
    buckets = named.get("buckets", {})

    generic_refs = len(skills)
    origin_skills = sum(
        1 for entries in buckets.values()
        for e in entries
        if e.get("origin") is True
    )
    # One definition wherever a visitor reads "contributors": the people the
    # /u/ directory lists, i.e. those who hold at least one named skill (two
    # stars or more). A contributor whose skills are all awaiting a name is
    # not counted until one is named, the same rule the pages apply.
    contributors = len({
        entry.get("contributor")
        for entries in buckets.values()
        for entry in entries
        if entry.get("contributor") and levelNum(entry.get("level")) >= 2
    })
    evidence_entries = sum(len(s.get("evidence", [])) for s in skills)

    named_max: dict[str, int] = {}
    for ref, entries in buckets.items():
        for entry in entries:
            gref = entry.get("genericSkillRef") or ref
            named_max[gref] = max(named_max.get(gref, 0), levelNum(entry.get("level")))
    # "Ultimates" = all skills at the 5★ rung or above (Ultimate/Unique Ultimate/Apex/Unique Impossible)
    # branch-agnostic: "Ultimate" is the universal 5★ rank name across both suite and unique branches
    ultimates = sum(1 for s in skills if named_max.get(s.get("id"), 0) >= 5)

    version = _read_version()
    tally_html = f"""<dl class="ab-tally" aria-label="What is on the record today">
          <div class="ab-tally-cell">
            <dt class="ab-tally-label">Generic refs</dt>
            <dd class="ab-tally-num">{generic_refs}</dd>
          </div>
          <div class="ab-tally-cell">
            <dt class="ab-tally-label">Origin skills</dt>
            <dd class="ab-tally-num">{origin_skills}</dd>
          </div>
          <div class="ab-tally-cell">
            <dt class="ab-tally-label">Contributors</dt>
            <dd class="ab-tally-num">{contributors}</dd>
          </div>
          <div class="ab-tally-cell">
            <dt class="ab-tally-label">Ultimates</dt>
            <dd class="ab-tally-num is-apex">{ultimates}</dd>
          </div>
          <div class="ab-tally-cell">
            <dt class="ab-tally-label">Evidence entries</dt>
            <dd class="ab-tally-num">{evidence_entries}</dd>
          </div>
        </dl>
        <p class="ab-tally-note">Live from <a href="https://github.com/gaia-research/gaia-skill-tree/blob/main/registry/gaia.json" target="_blank" rel="noopener">registry/gaia.json</a> v{version}. Counts grow with the record.</p>"""

    text = path.read_text(encoding="utf-8")
    text, changed = _replace_region(
        text,
        "<!-- gaia:about-tally-start -->",
        "<!-- gaia:about-tally-end -->",
        tally_html,
    )
    if changed and check:
        print("diff docs/about.html (about-stats stale)")
    if changed and not check:
        path.write_text(text, encoding="utf-8")
    return changed


def build_okf_bundle(check: bool) -> bool:
    import subprocess
    import sys

    script_path = Path(__file__).resolve().parent / "build_okf_bundle.py"
    if not script_path.exists():
        return False

    if not check:
        if globals().get("_STRICT_REHEARSAL", False):
            rc, output = _run_script(script_path, [])
            return rc == 0
        res = subprocess.run(
            [sys.executable, str(script_path)], capture_output=True, text=True, env=_child_env(),
        )
        return res.returncode == 0

    # In --check mode, regenerate into a tempdir and diff only the `.md`
    # outputs (root index.md, per-type skills/{type}/index.md, per-skill
    # skills/{type}/{id}.md) against the committed docs/okf/.
    #
    # index.json is deliberately EXCLUDED from the comparison. Two scripts
    # write that same path in main(): build_okf_bundle (registry/gaia.json)
    # runs first, then build_skills_index (buildSkillsIndex.py, reads
    # docs/okf/skills/*.md) runs last and wins in write mode — so the committed
    # index.json is buildSkillsIndex's output. build_okf_bundle.py lists the
    # same skills but sorts them by name, not by id, so its output does not
    # match the committed file, making that comparison a permanent
    # false positive (`diff okf_dir diff_files: ['index.json']`).
    # build_skills_index (the authoritative writer) has its own --check step,
    # so genuine docs/okf/index.json drift is still caught there.
    #
    # Previously this branch returned False unconditionally, which silenced the
    # index.json false positive at the cost of every other OKF output: real
    # drift in any generated `.md` went undetected.
    committed = ROOT / "docs" / "okf"
    if not committed.is_dir():
        print("diff docs/okf/ (missing)")
        return True
    with tempfile.TemporaryDirectory() as tmp:
        out_dir = Path(tmp) / "okf"
        res = subprocess.run(
            [sys.executable, str(script_path), str(out_dir)],
            capture_output=True, text=True,
            env=_child_env(),
        )
        if res.returncode != 0:
            print(f"diff docs/okf/ (regen failed: rc={res.returncode})")
            print((res.stdout or "") + (res.stderr or ""))
            return True
        if not out_dir.is_dir():
            # The script exits 0 even when registry/gaia.json (Class P) is
            # missing, writing nothing at all. Report that rather than
            # mistaking an empty tempdir for "every committed file drifted".
            print("diff docs/okf/ (regen produced no output -- missing registry/gaia.json?)")
            return True
        drifts = _diff_md_generated(committed, out_dir)
        for d in drifts:
            print(f"diff docs/okf/{d}")
        return bool(drifts)


def _diff_md_generated(committed: Path, generated: Path) -> list[str]:
    """Return relative `.md` paths where `committed` disagrees with a fresh build.

    Scoped counterpart to `_diff_tree` for bundles where only the Markdown
    outputs are authoritative (see `build_okf_bundle`). Direction is deliberate:
    only files the generator currently EMITS are compared. A path is reported
    when the generated file is missing from the committed tree or its contents
    differ; comparison goes through `_equal_ignoring_dates` so volatile
    timestamps do not register as drift, matching the rest of this file.

    Committed-only files are ignored on purpose. `build_okf_bundle.py` writes in
    place and never deletes, so write mode cannot resolve that class of drift —
    reporting it would leave `--check` permanently red with no fix command to
    offer, which is the trap the previous unconditional `return False` fell
    into. Concretely, `docs/okf/skills/extra/` and `docs/okf/skills/ultimate/`
    are orphans of the Yggdrasil II taxonomy rename (those types folded into
    `fusion`); they are unreferenced by the regenerated index.md and want a
    deliberate cleanup commit, not a standing CI warning.
    """
    drifts: list[str] = []
    for gen_path in sorted(generated.rglob("*.md"), key=str):
        rel = gen_path.relative_to(generated)
        committed_path = committed / rel
        if not committed_path.is_file():
            drifts.append(str(rel))
            continue
        if not _equal_ignoring_dates(committed_path, gen_path):
            drifts.append(str(rel))
    return drifts


def build_skills_index(check: bool) -> bool:
    """Generate docs/okf/index.json via scripts/buildSkillsIndex.py. Returns True if drift."""
    import subprocess
    script_path = Path(__file__).resolve().parent / "buildSkillsIndex.py"
    if not script_path.exists():
        return False
    if check:
        res = subprocess.run(
            [sys.executable, str(script_path), "--check"],
            capture_output=True, text=True,
            env=_child_env(),
        )
        if res.returncode != 0:
            print("diff docs/okf/index.json (skills index stale -- run buildSkillsIndex.py)")
            return True
        return False
    else:
        if globals().get("_STRICT_REHEARSAL", False):
            rc, output = _run_script(script_path, [])
            return rc == 0
        res = subprocess.run(
            [sys.executable, str(script_path)],
            capture_output=True, text=True,
            env=_child_env(),
        )
        return res.returncode == 0


def _apply_cache_busting(text: str, version: str) -> str:
    # Injected lines follow the file's own newline style: some docs pages are
    # CRLF, and a bare-LF insert would leave the file with mixed endings.
    nl = "\r\n" if "\r\n" in text else "\n"

    # 1. Inject or update Cache-Control meta tags inside <head>
    cache_meta = (
        f'{nl}  <meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">{nl}'
        f'  <meta http-equiv="Pragma" content="no-cache">{nl}'
        '  <meta http-equiv="Expires" content="0">'
    )
    if 'http-equiv="Cache-Control"' not in text:
        text = text.replace("<head>", f"<head>{cache_meta}", 1)

    # 2. Inject or update window.GAIA_VERSION in <head>
    version_script = f'{nl}  <script>window.GAIA_VERSION = "{version}";</script>'
    if 'window.GAIA_VERSION = ' in text:
        text = re.sub(
            r'<script>\s*window\.GAIA_VERSION\s*=\s*"[^"]*";\s*</script>',
            f'<script>window.GAIA_VERSION = "{version}";</script>',
            text
        )
    else:
        text = text.replace("<head>", f"<head>{version_script}", 1)

    # 3. Append version query parameters (?v={version}) to local CSS and JS imports.
    # Matches: relative paths (../css/foo.css, css/foo.css) AND same-directory files
    # (styles.css, leaderboard.css) — but never absolute URLs (http://, https://).
    text = re.sub(
        r'href="((?!https?://)(?:(?:\.\./)*)(?:[a-zA-Z0-9_\-\.]+/)*[a-zA-Z0-9_\-\.]+\.css)(?:\?v=[^"]*)?"',
        fr'href="\1?v={version}"',
        text
    )
    text = re.sub(
        r'src="((?!https?://)(?:(?:\.\./)*)(?:[a-zA-Z0-9_\-\.]+/)*[a-zA-Z0-9_\-\.]+\.js)(?:\?v=[^"]*)?"',
        fr'src="\1?v={version}"',
        text
    )

    # 4. Update the human-readable footer version literal ("v3.x.x ·").
    text = re.sub(r'\bv\d+\.\d+\.\d+(?=\s+·)', f'v{version}', text)

    # 5. Stamp the static nav version chip (`<span class="nav-version">vX.Y.Z</span>`,
    # or `docs-nav-version`). The docs/en/* pages carry it as plain text with no JS
    # refresh, so without this stamp the chip silently drifts (#2042).
    text = re.sub(
        r'(<span class="(?:docs-)?nav-version"[^>]*>)v\d+\.\d+\.\d+(</span>)',
        lambda m: f'{m.group(1)}v{version}{m.group(2)}',
        text,
    )

    return text


def build_sitemap(check: bool) -> bool:
    """Regenerate docs/sitemap.xml via scripts/generateSitemap.py. Returns True if drift."""
    import subprocess
    script_path = Path(__file__).resolve().parent / "generateSitemap.py"
    if not script_path.exists():
        return False
    if check:
        res = subprocess.run(
            [sys.executable, str(script_path), "--check"],
            capture_output=True, text=True,
            env=_child_env(),
        )
        if res.returncode != 0:
            print("diff docs/sitemap.xml (sitemap stale — run generateSitemap.py)")
            return True
        return False
    else:
        if globals().get("_STRICT_REHEARSAL", False):
            rc, output = _run_script(script_path, [])
            return rc == 0
        res = subprocess.run(
            [sys.executable, str(script_path)],
            capture_output=True, text=True,
            env=_child_env(),
        )
        return res.returncode == 0


def build_html_cache_busting(check: bool) -> bool:
    version = _read_version()
    changed = False
    # Every docs/en/*.html page is globbed rather than listed, so a page added
    # under docs/en/ is covered the day it lands (#2042: 10 of 13 pages were
    # never registered and drifted for several releases without CI noticing).
    en_pages = [
        f"en/{path.name}"
        for path in sorted((ROOT / "docs" / "en").glob("*.html"))
    ]
    # Published weekly report pages have versioned local assets too. Discover
    # them by ISO week so new reports are covered without per-page registration.
    report_pages = [
        f"reports/{path.parent.name}/index.html"
        for path in sorted(
            (ROOT / "docs" / "reports").glob(
                "[0-9][0-9][0-9][0-9]-[0-9][0-9]/index.html"
            )
        )
    ]
    # Any other page that already carries a version stamp (`?v=X.Y.Z` asset
    # query or `window.GAIA_VERSION`) is discovered rather than listed, so a
    # stamped page that was never registered cannot silently freeze at an old
    # release (docs/evidence/index.html sat at 5.0.6 and
    # docs/benchmarks/alphaxiv-arxivqa/index.html at 7.3.6). docs/u/<handle>/
    # pages are handled separately below: their generator strips the no-cache
    # meta tags that this transform would re-inject.
    stamped_pages = []
    # Only asset stamps (`.css?v=` / `.js?v=`) and the GAIA_VERSION global count,
    # so prose or external URLs containing `?v=1.2.3` are never rewritten.
    stamp_re = re.compile(
        r'\.(?:css|js)\?v=\d+\.\d+\.\d+|window\.GAIA_VERSION\s*=\s*"'
    )
    for path in sorted((ROOT / "docs").rglob("*.html")):
        rel = path.relative_to(ROOT / "docs")
        if (rel.parts[0] in ("u", "og") or "DRAFT" in rel.parts
                or rel.parts[:2] == ("named", "records")):
            continue
        try:
            text = path.read_bytes().decode("utf-8")
        except UnicodeDecodeError:
            continue
        if stamp_re.search(text):
            stamped_pages.append(rel.as_posix())
    seen: set[str] = set()
    for filename in (
        "reports/index.html",
        "index.html",
        "about.html",
        "codex.html",
        "meta.html",
        "privacy.html",
        "starless.html",
        "badges/index.html",
        "evidence/index.html",
        "named/index.html",
        "named/report.html",
        "share/index.html",
        "trust/index.html",
        "trust/ledger/index.html",
        "trust/leaderboard/index.html",
        "trust/challenges/index.html",
        "codex/trust-methodology.html",
        "u/index.html",
        "api/index.html",  # pre-registered for Issue #850 (docs page not yet created)
        "trending/index.html",
        "heroes/index.html",
        "graph/index.html",
        "404.html",
        "observatory/index.html",
        "changelog/index.html",
        "benchmarks/index.html",
        "benchmarks/humaneval/index.html",
        "benchmarks/mmlu/index.html",
        "benchmarks/methodology/index.html",
        "benchmarks/humaneval-v1/index.html",
        "benchmarks/mmlu-v1/index.html",
        "skills/index.html",
    ) + tuple(en_pages) + tuple(report_pages) + tuple(stamped_pages):
        if filename in seen:
            continue
        seen.add(filename)
        path = ROOT / "docs" / filename
        if not path.exists():
            continue
        # Bytes in, bytes out: read_text()/write_text() would translate CRLF to LF
        # and rewrite every line of a CRLF page.
        original_text = path.read_bytes().decode("utf-8")
        updated_text = _apply_cache_busting(original_text, version)
        if original_text != updated_text:
            changed = True
            if check:
                print(f"diff docs/{filename} (cache busting / version stale)")
            else:
                path.write_bytes(updated_text.encode("utf-8"))
                print(f"cache-bust: updated docs/{filename}")
    # Static skill references are registered separately: their generator shares
    # this CSS-only transform, so --cache-bust-only never needs registry data
    # and does not inject JavaScript or no-cache meta into the no-JS pages.
    reference_pages = sorted((ROOT / "docs" / "named" / "records").rglob("*.html"))
    if reference_pages:
        from generateSkillDossiers import MARKER, cache_bust_styles
        for path in reference_pages:
            original_text = path.read_bytes().decode("utf-8")
            if MARKER not in original_text:
                raise RuntimeError(f"Unowned file in generated references: {path}")
            updated_text = cache_bust_styles(original_text, version)
            if original_text != updated_text:
                changed = True
                rel = path.relative_to(ROOT / "docs").as_posix()
                if check:
                    print(f"diff docs/{rel} (cache busting / version stale)")
                else:
                    path.write_bytes(updated_text.encode("utf-8"))
                    print(f"cache-bust: updated docs/{rel}")
    # Per-contributor profile pages: re-stamp with the generator's own transform
    # (version-only; it keeps the pages free of no-cache meta). build_profile_pages
    # compares trees ignoring version stamps, so without this step a regen never
    # rewrites a page whose only drift is the stamp and all 65 froze at 8.26.10.
    profile_pages = sorted((ROOT / "docs" / "u").glob("*/index.html"))
    if profile_pages:
        import importlib.util as _ilu
        spec = _ilu.spec_from_file_location("generateProfilePages", SCRIPTS / "generateProfilePages.py")
        gen = _ilu.module_from_spec(spec)  # type: ignore[arg-type]
        spec.loader.exec_module(gen)  # type: ignore[union-attr]
        for path in profile_pages:
            original_text = path.read_bytes().decode("utf-8")
            updated_text = gen._apply_cache_busting(original_text, version)
            if original_text != updated_text:
                changed = True
                rel = path.relative_to(ROOT / "docs").as_posix()
                if check:
                    print(f"diff docs/{rel} (cache busting / version stale)")
                else:
                    path.write_bytes(updated_text.encode("utf-8"))
                    # `gaia dev release` stages only the paths printed here.
                    print(f"cache-bust: updated docs/{rel}")
    return changed


def build_jsonld(check: bool) -> bool:
    """Inject JSON-LD blocks into docs/**/*.html via scripts/injectJsonLd.py. Returns True if drift."""
    import subprocess
    script_path = Path(__file__).resolve().parent / "injectJsonLd.py"
    if not script_path.exists():
        return False
    if check:
        res = subprocess.run(
            [sys.executable, str(script_path), "--check"],
            capture_output=True, text=True,
            env=_child_env(),
        )
        if res.returncode != 0:
            print("diff docs/**/*.html (JSON-LD blocks stale -- run injectJsonLd.py)")
            return True
        return False
    else:
        if globals().get("_STRICT_REHEARSAL", False):
            rc, output = _run_script(script_path, [])
            return rc == 0
        res = subprocess.run(
            [sys.executable, str(script_path)],
            capture_output=True, text=True,
            env=_child_env(),
        )
        return res.returncode == 0



def build_css_tokens(check: bool) -> bool:
    """Regenerate docs/css/tokens.css from registry/gaia.json. Returns True if drift."""
    gaia_path = ROOT / "registry" / "gaia.json"
    out_path = ROOT / "docs" / "css" / "tokens.css"
    if not gaia_path.exists():
        return False
    gaia = load_gaia(gaia_path)
    rendered = build_tokens_css(gaia)
    if not out_path.exists():
        if check:
            print(f"diff docs/css/tokens.css (missing)")
            return True
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered, encoding="utf-8")
        return True
    current = out_path.read_text(encoding="utf-8")
    if current == rendered:
        return False
    if check:
        print("diff docs/css/tokens.css")
        return True
    out_path.write_text(rendered, encoding="utf-8")
    return True


# ─────────────────────────────────────────────────────────────────────────────
# Stage 4 — extend --check to drive the full asset pipeline so any drift between
# the schema (registry/gaia.json + registry/named/*.md) and the committed docs/
# assets surfaces in one place. Each helper below regenerates into a tempdir
# and diffs the output against the committed copy.
#
# Stage 7 will add: ! grep -RnE 'levels?\\.sort\\(.*a\\s*-\\s*b|sortBy.*level.*asc' docs/js/ scripts/ | grep -v 'data-pattern.*journey'
# (directional lint guard — Ascension Cycle remains exempt). Don't add the
# actual lint here; Stage 7 owns the CI wiring.
# ─────────────────────────────────────────────────────────────────────────────


# Volatile release timestamps embedded in generated artifacts. assemble_gaia.py
# stamps registry/gaia.json's `generatedAt` with wall-clock now() on every build,
# and that date cascades into named-skills.json and docs/tree.md. Auto-Sync
# re-stamps it on every main merge, so a feature branch built on a later calendar
# day shows a date-only diff that is NOT real content drift. In --check mode we
# normalize these timestamps away so the integrity gate flags genuine changes
# only; write mode keeps the byte-exact comparison so Auto-Sync still freshens
# the committed date on main.
#
# Same applies to the live version string baked into HTML `?v=` cache-bust
# parameters and the `window.GAIA_VERSION` script tag — every release bumps the
# version, every profile page picks up the new stamp on regen, every PR opened
# after a release sees ~42 "drifted" docs/u/*/index.html files even though
# nothing about the content changed. This was the dominant source of CI churn
# since PR #780 — see CLAUDE.md "Decorative assets must NOT carry version
# metadata" (Issue #807) — extended here to normalize the version stamp during
# --check comparison.
_VOLATILE_DATE_PATTERNS = (
    # JSON: "generatedAt", "registryGeneratedAt", or trending "updatedAt": "2026-06-13" | "...T..Z" → value blanked
    (re.compile(r'("(?:\w+)?(?:g|G)eneratedAt"\s*:\s*)"[^"]*"'), r'\1"<normalized>"'),
    (re.compile(r'("updatedAt"\s*:\s*)"\d{4}-\d{2}-\d{2}T[^"]*Z"'), r'\1"<normalized>"'),
    # JSON: "version": "5.11.5" — bare semver stamp on generated API projections
    # (docs/api/v1/health.json, ledger/data.json). The value is deterministically
    # regenerated from pyproject.toml on every build; every PR opened between a
    # release and its next auto-sync commit tripped `--check` on this field
    # before this normalizer. Sibling patterns already cover the same drift in
    # ?v= cache-bust strings and window.GAIA_VERSION.
    (re.compile(r'("version"\s*:\s*)"\d+\.\d+\.\d+"'), r'\1"<normalized>"'),
    # docs/tree.md provenance lines, both forms:
    #   "GAIA SKILL TREE … · generated 2026-06-13"   (banner header)
    #   "Generated from gaia.json on 2026-06-13. …"  (footer)
    (re.compile(r'([Gg]enerated(?: from gaia\.json on)?\s+)'
                r'\d{4}-\d{2}-\d{2}(?:[T ][\d:.]+Z?)?'),
     r'\1<normalized>'),
    # HTML cache-bust query strings: ?v=5.1.6 → ?v=<normalized>
    (re.compile(r'\?v=\d+\.\d+\.\d+'), '?v=<normalized>'),
    # window.GAIA_VERSION = "5.1.6"; → "<normalized>"
    (re.compile(r'(window\.GAIA_VERSION\s*=\s*)"\d+\.\d+\.\d+"'),
     r'\1"<normalized>"'),
    # RSS feed timestamps and date-suffixed trending GUIDs are volatile on every regen.
    (re.compile(r'<(?:lastBuildDate|pubDate)>[^<]+</(?:lastBuildDate|pubDate)>'), '<rssDate><normalized></rssDate>'),
    (re.compile(r'(gaia-trending-[^<]+-)\d{4}-\d{2}-\d{2}'), r'\1<normalized>'),
    # Human-readable footer "v5.1.6 ·" → v<normalized> ·
    (re.compile(r'\bv\d+\.\d+\.\d+(?=\s+·)'), 'v<normalized>'),
)


def _normalize_dates(text: str) -> str:
    for pattern, repl in _VOLATILE_DATE_PATTERNS:
        text = pattern.sub(repl, text)
    return text


def _equal_ignoring_dates(a: Path, b: Path) -> bool:
    """Compare two text files ignoring volatile release timestamps.

    Falls back to a byte comparison if either file is not valid UTF-8.
    """
    try:
        return _normalize_dates(a.read_text(encoding="utf-8")) == _normalize_dates(
            b.read_text(encoding="utf-8")
        )
    except (OSError, UnicodeDecodeError):
        return filecmp.cmp(a, b, shallow=False)


def _diff_tree(reference: Path, candidate: Path) -> list[str]:
    """Return a list of relative path diffs between two directory trees.

    A path appears in the list if it's present in only one side or if the file
    bytes differ. Empty list → trees match.
    """
    drifts: list[str] = []

    def _walk(rel: Path) -> None:
        ref = reference / rel if rel.parts else reference
        cand = candidate / rel if rel.parts else candidate
        ref_names = {p.name for p in ref.iterdir()} if ref.is_dir() else set()
        cand_names = {p.name for p in cand.iterdir()} if cand.is_dir() else set()
        for name in sorted(ref_names | cand_names):
            sub = rel / name
            ref_path = reference / sub
            cand_path = candidate / sub
            if ref_path.is_dir() or cand_path.is_dir():
                if not (ref_path.is_dir() and cand_path.is_dir()):
                    drifts.append(str(sub))
                    continue
                _walk(sub)
                continue
            if not ref_path.exists() or not cand_path.exists():
                drifts.append(str(sub))
                continue
            # Text files: compare via _equal_ignoring_dates so volatile
            # timestamps AND version stamps (the dominant source of post-PR-#780
            # CI churn — every release bumps `?v=` query strings and
            # window.GAIA_VERSION in every regenerated page, making every PR
            # opened after a release show drift on ~42 unrelated docs/u/*
            # pages) are normalized to a sentinel before comparison.
            # _equal_ignoring_dates falls back to byte comparison if either
            # file is non-UTF-8, so binary assets still get byte-exact diff.
            if not _equal_ignoring_dates(ref_path, cand_path):
                drifts.append(str(sub))

    if not reference.exists() or not candidate.exists():
        return ["<tree missing>"]
    _walk(Path())
    return drifts


def _run_script(script: Path, args: list[str]) -> tuple[int, str]:
    """Run a helper script and return (returncode, stdout+stderr)."""
    command = [sys.executable, str(script), *args]
    if globals().get("_STRICT_REHEARSAL", False):
        # Preserve explicit worker intent across process boundaries without
        # treating inherited environment variables as rehearsal authority.
        context_path = ROOT / "publication-context.json"
        bootstrap = (
            "import runpy,sys; from pathlib import Path; "
            "from publication_context import load_context,activate_rehearsal_context; "
            "ctx=load_context(sys.argv[1]); root=Path(sys.argv[1]).parent; "
            "activate_rehearsal_context(ctx,root,verify_inputs=False,inherit_runtime_check=True); "
            "sys.argv=[sys.argv[2],*sys.argv[3:]]; runpy.run_path(sys.argv[0],run_name='__main__')"
        )
        command = [sys.executable, "-c", bootstrap, str(context_path), str(script), *args]
    proc = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=_child_env(),
    )
    output = (proc.stdout or "") + (proc.stderr or "")
    if globals().get("_STRICT_REHEARSAL", False):
        from publication_context import record_execution
        record_execution(script, args, proc.returncode, output)
    return proc.returncode, output


# Steps that shell out used to raise a bare "rc=1", and _run_step() collapses
# that into a one-line warning. The captured traceback was only printed under
# --check, so a plain `gaia dev docs` reported an unactionable "regen failed:
# rc=1" and hid the real cause. Always carry the tail of the output into the
# error, and translate the most common cause into the exact install command.
_MISSING_DOCS_DEPS = ("numpy", "scipy")


def _failure_detail(output: str, tail_lines: int = 12) -> str:
    """Build an actionable detail block from a failed helper script's output."""
    text = (output or "").strip()
    if not text:
        return "  (no output captured)"
    hint = ""
    for mod in _MISSING_DOCS_DEPS:
        if f"No module named '{mod}'" in text:
            hint = (
                f"\n  HINT: '{mod}' is missing. The docs pipeline needs the "
                "optional scientific stack.\n"
                "        Install it with:  pip install -e \".[docs]\""
            )
            break
    lines = text.splitlines()[-tail_lines:]
    return "\n".join("  " + line for line in lines) + hint


# Fresh Class P candidate shared by the named-index and arbor-projection steps
# (set by main() for the duration of one run; None outside it).
namedCandidate: Path | None = None


def build_named_index(check: bool) -> bool:
    """Generate a fresh Class P candidate for comparison and downstream builders.

    Inside main() the candidate lives at ``namedCandidate`` so the arbor step
    reads the same fresh bytes; called alone it uses a private temp directory.
    """
    if namedCandidate is not None:
        return generateNamedCandidate(check, namedCandidate)
    with tempfile.TemporaryDirectory() as tmp:
        return generateNamedCandidate(check, Path(tmp) / "named-skills.json")


def generateNamedCandidate(check: bool, outPath: Path) -> bool:
    script = SCRIPTS / "generateNamedIndex.py"
    if not script.exists():
        return False
    committed = ROOT / "registry" / "named-skills.json"
    rc, output = _run_script(script, ["--out", str(outPath)] + (["--no-frontmatter-sync"] if check else []))
    if rc != 0:
        if check:
            print(f"diff registry/named-skills.json (regen failed: rc={rc})")
            print(output)
        raise RuntimeError(
            f"named-skills.json regen failed: rc={rc}\n{_failure_detail(output)}"
        )
    if check:
        if not committed.exists():
            print("diff registry/named-skills.json (missing committed file)")
            return True
        if _equal_ignoring_dates(committed, outPath):
            return False
        print("diff registry/named-skills.json")
        return True
    if committed.exists() and filecmp.cmp(committed, outPath, shallow=False):
        return False
    # Bootstrap Class P in a fresh clone for downstream consumers of this path.
    committed.parent.mkdir(parents=True, exist_ok=True)
    committed.write_bytes(outPath.read_bytes())
    return True


# Threaded state: tracks whether the Trust Ledger was evaluated as routine (warn-only).
# Consumed by build_api_projection to ensure API drift exemptions require proven ledger routine status.
_TRUST_LEDGER_ROUTINE: bool = False


def build_docs_named_index(check: bool) -> bool:
    """Mirror registry/named-skills.json → docs/graph/named/index.json (sync step)."""
    src = ROOT / "registry" / "named-skills.json"
    dst = ROOT / "docs" / "graph" / "named" / "index.json"
    if not src.exists():
        return False
    if dst.exists() and filecmp.cmp(src, dst, shallow=False):
        return False
    if check:
        if dst.exists():
            try:
                s_json = json.loads(src.read_text(encoding="utf-8"))
                d_json = json.loads(dst.read_text(encoding="utf-8"))
                is_material, blocking, routine = evaluateNamedIndexFreshness(d_json, s_json)
                if not is_material:
                    print(
                        f"::warning::docs/graph/named/index.json has routine adoption evidence drift "
                        f"(warn-only: {len(routine)} skill(s) updated, no structural changes).",
                        file=sys.stderr,
                    )
                    return False
            except Exception:  # steward: best-effort: a failure while classifying drift as routine falls through to the strict hard-fail diff below (fail-closed)
                pass
        print("diff docs/graph/named/index.json")
        return True
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(src.read_bytes())
    return True


# Files that live in docs/api/v1/ but are hand-authored (not emitted by
# buildApiProjection.py).  They must be preserved across every regen cycle.
_API_HAND_AUTHORED = ["openapi.json", "trending", "benchmarks", "reports", "challenges"]


def build_trust_ledger(check: bool) -> bool:
    """Run generateLeaderboardData.py and compare against docs/graph/ledger/data.json."""
    script = SCRIPTS / "generateLeaderboardData.py"
    if not script.exists():
        return False
    committed = ROOT / "docs" / "graph" / "ledger" / "data.json"
    with tempfile.TemporaryDirectory() as tmp:
        out_path = Path(tmp) / "data.json"
        rc, output = _run_script(script, ["--out", str(out_path)])
        if rc != 0:
            if check:
                print(f"diff docs/graph/ledger/data.json (regen failed: rc={rc})")
                print(output)
            raise RuntimeError(f"docs/graph/ledger/data.json regen failed: rc={rc}")
        if not committed.exists():
            if check:
                print("diff docs/graph/ledger/data.json (missing committed file)")
            else:
                committed.parent.mkdir(parents=True, exist_ok=True)
                committed.write_bytes(out_path.read_bytes())
            return True
        if check:
            # Structural compare: normalize the volatile generation timestamp.
            try:
                import json
                a = json.loads(committed.read_text(encoding="utf-8"))
                b = json.loads(out_path.read_text(encoding="utf-8"))
                for payload in (a, b):
                    if "generatedAt" in payload:
                        payload["generatedAt"] = "<normalized>"
                if json.dumps(a, sort_keys=True, ensure_ascii=False) == json.dumps(b, sort_keys=True, ensure_ascii=False):
                    globals()["_TRUST_LEDGER_ROUTINE"] = True
                    return False
            except Exception:  # steward: best-effort: a failure in the normalized-equality check falls through to the materiality check and then the strict hard-fail diff (fail-closed)
                pass

            # Materiality check: distinguish routine adoption drift from material trust changes
            try:
                import json
                a = json.loads(committed.read_text(encoding="utf-8"))
                b = json.loads(out_path.read_text(encoding="utf-8"))
                is_material, blocking, routine = evaluateTrustLedgerFreshness(a, b, repo_root=ROOT)
                if not is_material:
                    globals()["_TRUST_LEDGER_ROUTINE"] = True
                    print(
                        f"::warning::docs/graph/ledger/data.json has routine Trust Magnitude drift "
                        f"(warn-only: {len(routine)} skill(s) drifted within tolerance, no grade or gate changes).",
                        file=sys.stderr,
                    )
                    return False
                else:
                    globals()["_TRUST_LEDGER_ROUTINE"] = False
            except Exception:
                globals()["_TRUST_LEDGER_ROUTINE"] = False

            # Emit a unified diff of the JSON payloads (with normalized timestamps).
            try:
                import json, difflib
                a = json.loads(committed.read_text(encoding="utf-8"))
                b = json.loads(out_path.read_text(encoding="utf-8"))
                if "generatedAt" in a:
                    a["generatedAt"] = "<normalized>"
                if "generatedAt" in b:
                    b["generatedAt"] = "<normalized>"
                if "version" in a:
                    a["version"] = "<normalized>"
                if "version" in b:
                    b["version"] = "<normalized>"
                fa = json.dumps(a, indent=2, ensure_ascii=False).splitlines(keepends=True)
                fb = json.dumps(b, indent=2, ensure_ascii=False).splitlines(keepends=True)
                # Repository paths: under --check, ROOT is a temporary copy.
                name = committed.relative_to(ROOT).as_posix()
                for line in difflib.unified_diff(fa, fb, fromfile=name, tofile=f"{name} (regenerated)"):
                    print(line.rstrip())
            except Exception:
                print("diff docs/graph/ledger/data.json")
            return True
        if filecmp.cmp(committed, out_path, shallow=False):
            return False
        committed.write_bytes(out_path.read_bytes())
        return True


def build_challenge_projection(check: bool) -> bool:
    """Write/compare gaia-challenge-projection/v1 and its byte-identical API mirror.

    `unavailable` is the truthful state until a challenge is admitted through the
    production resolver; the whole file fails closed (see challengeProjection.py).
    """
    sys.path.insert(0, str(ROOT / "src"))
    from gaia_cli import challengeProjection
    return challengeProjection.sync(ROOT, check=check)


def build_installability_projection(check: bool) -> bool:
    """Project committed bounded observations without running install parity."""
    committed = ROOT / "docs" / "graph" / "installability" / "index.json"
    assert_no_symlink_components(committed, anchor=ROOT)
    document = _build_installability_projection(ROOT)
    if check:
        encoded = json.dumps(document, ensure_ascii=False, indent=2) + "\n"
        if not committed.exists():
            print("diff docs/graph/installability/index.json (missing)")
            return True
        if committed.read_text(encoding="utf-8") != encoded:
            try:
                comm_doc = json.loads(committed.read_text(encoding="utf-8"))
                is_material, blocking, routine = evaluateInstallabilityFreshness(
                    comm_doc, document, repo_root=ROOT
                )
                if not is_material:
                    print(
                        f"::warning::docs/graph/installability/index.json has content digest drift from routine "
                        f"adoption evidence updates (warn-only: {len(routine)} skill(s) re-digested, no observation or route changes).",
                        file=sys.stderr,
                    )
                    return False
            except Exception:  # steward: best-effort: a failure while classifying drift as routine falls through to the strict hard-fail diff below (fail-closed)
                pass
            print("diff docs/graph/installability/index.json")
            return True
        return False
    return write_projection(document, committed, anchor=ROOT)


_VERSION_STAMP_RE = re.compile(r'("version"\s*:\s*)"\d+\.\d+\.\d+"')


def _refresh_version_only_drift(committed: Path, generated: Path) -> list[str]:
    """Copy generated files over committed ones that differ ONLY in `"version"`.

    Returns the relative paths refreshed. Files with any other difference are
    left to the caller's normal tree replacement.
    """
    refreshed: list[str] = []
    for gen_path in sorted(generated.rglob("*.json")):
        rel = gen_path.relative_to(generated)
        com_path = committed / rel
        if not com_path.is_file():
            continue
        try:
            gen_text = gen_path.read_bytes().decode("utf-8")
            com_text = com_path.read_bytes().decode("utf-8")
        except UnicodeDecodeError:
            continue
        if gen_text == com_text:
            continue
        mask = lambda t: _VERSION_STAMP_RE.sub(r'\1"<v>"', t)  # noqa: E731
        if mask(gen_text) == mask(com_text):
            com_path.write_bytes(gen_text.encode("utf-8"))
            refreshed.append(rel.as_posix())
            print(f"version-stamp: refreshed docs/api/v1/{rel.as_posix()}")
    return refreshed


def build_api_projection(check: bool) -> bool:
    """Run buildApiProjection.py to a tempdir and diff against docs/api/v1/."""
    script = SCRIPTS / "buildApiProjection.py"
    if not script.exists():
        return False
    committed = ROOT / "docs" / "api" / "v1"
    with tempfile.TemporaryDirectory() as tmp:
        out_dir = Path(tmp) / "v1"
        rc, output = _run_script(script, ["--out-dir", str(out_dir)])
        if rc != 0:
            if check:
                print(f"diff docs/api/v1/ (regen failed: rc={rc})")
                print(output)
            raise RuntimeError(f"docs/api/v1/ regen failed: rc={rc}")
        # Preserve hand-authored files that the generator does not emit.
        # Copy them from the committed tree into out_dir so the diff and
        # copytree round-trip keeps them intact.
        if committed.exists():
            import shutil as _shutil
            for fname in _API_HAND_AUTHORED:
                src = committed / fname
                dst = out_dir / fname
                if src.is_dir():
                    if dst.exists():
                        _shutil.rmtree(dst)
                    _shutil.copytree(src, dst)
                elif src.exists():
                    _shutil.copy2(src, dst)
        if not committed.exists():
            if check:
                print("diff docs/api/v1/ (missing)")
            else:
                committed.parent.mkdir(parents=True, exist_ok=True)
                import shutil
                shutil.copytree(out_dir, committed)
            return True
        drifts = _diff_tree(committed, out_dir)
        if not check:
            # `_diff_tree` normalizes `"version"` stamps (so --check does not
            # flap between a release and its next sync), which also meant a
            # regen never rewrote a file whose ONLY drift is that stamp:
            # health.json froze at 8.26.10 while pyproject moved to 8.28.1.
            # health.json is an API contract whose `version` is meaningful, so
            # heal it in write mode. Only files that are byte-different yet
            # identical once the version stamp is masked are refreshed, so this
            # never introduces timestamp churn.
            _refresh_version_only_drift(committed, out_dir)
        if not drifts:
            return False
        if check:
            try:
                ledger_ok = bool(globals().get("_TRUST_LEDGER_ROUTINE", False))
                is_material, blocking, routine = evaluateApiFreshness(
                    committed, out_dir, drifts, ledger_is_routine=ledger_ok
                )
                if not is_material:
                    print(
                        f"::warning::docs/api/v1/ has routine Trust projection drift "
                        f"(warn-only: {len(routine)} file(s) reflect routine Trust Magnitude movements).",
                        file=sys.stderr,
                    )
                    return False
            except Exception:  # steward: best-effort: a failure while classifying drift as routine falls through to the strict hard-fail diff below (fail-closed)
                pass
            for d in drifts:
                print(f"diff docs/api/v1/{d}")
            return True

        import shutil
        generated_n = sum(1 for _ in out_dir.rglob("*.json"))
        committed_n = sum(1 for _ in committed.rglob("*.json"))
        if committed_n > 0 and generated_n < committed_n * 0.7:
            raise RuntimeError(
                f"docs/api/v1/ regen aborted: generated {generated_n}/{committed_n} "
                "files — likely stale snapshot. Run `gaia pull` then retry."
            )
        shutil.rmtree(committed)
        shutil.copytree(out_dir, committed)
        return True


def build_benchmark_projection(check: bool) -> bool:
    """Run generateBenchmarkProjection.py and diff against docs/api/v1/benchmarks/."""
    script = SCRIPTS / "generateBenchmarkProjection.py"
    if not script.exists():
        return False
    committed = ROOT / "docs" / "api" / "v1" / "benchmarks"
    import subprocess as _sp
    if check:
        result = _sp.run(
            [sys.executable, str(script), "--check"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if result.returncode != 0:
            print(result.stdout.strip())
            return True
        return False
    else:
        if globals().get("_STRICT_REHEARSAL", False):
            rc, output = _run_script(script, ["--out-dir", str(committed)])
            return "nothing changed" not in output
        result = _sp.run(
            [sys.executable, str(script), "--out-dir", str(committed)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if result.returncode != 0:
            raise RuntimeError(f"generateBenchmarkProjection.py failed: {result.stderr.strip()}")
        return "nothing changed" not in result.stdout


# Published name of the retrieval index inside docs/graph/arbor/. A plain constant
# (asserted equal to buildArborSkillIndex.ARTIFACT by a test) so the Arbor step
# never imports the index builder: its import-time failure must not block Arbor.
ARBOR_INDEX_ARTIFACT = "skill-index.json"
# The Tree-owned identity artifact (gaia.arbor-identity/v1), published by the same
# step as the index (equal to buildArborSkillIndex.IDENTITY_ARTIFACT, asserted by a test).
ARBOR_IDENTITY_ARTIFACT = "identity.json"
# Sibling staging files the index step writes before its rename (equal to
# buildArborSkillIndex.STAGING_PREFIX, asserted by a test). A leftover from an
# interrupted write is the index step's, never stale Arbor output.
ARBOR_INDEX_STAGING_PREFIX = ".skill-index-"


def ownedByArborIndex(relative: Path) -> bool:
    """Whether a path under docs/graph/arbor/ belongs to the index step, not the projection."""
    return (
        str(relative) in (ARBOR_INDEX_ARTIFACT, ARBOR_IDENTITY_ARTIFACT)
        or relative.parts[0].startswith(ARBOR_INDEX_STAGING_PREFIX)
    )


def build_arbor_projection(check: bool) -> bool:
    """Project immutable Arbor sources into the owned Class S artifact directory."""

    from gaia_cli.arbor import (
        ArborError,
        assertManagedTree,
        buildArborProjection,
        checkStore,
        managedChild,
        managedPath,
        replay,
        serializeRecord,
    )

    # One operation keeps every tracked Arbor output coherent (#2441): the
    # registry projection (profiles, runtime, edges.json) and the published
    # docs/graph/arbor copy. --check never writes; it fails on either drift.
    registryStale = False
    try:
        checkStore(ROOT)
    except ArborError as exc:
        registryStale = True
        if check:
            print(f"diff registry/arbor ({exc})")
        else:
            replay(ROOT)
            try:
                checkStore(ROOT)
            except ArborError as remaining:
                # Replay cannot repair this (for example a missing pin). Fail
                # loudly instead of reporting a clean regeneration.
                raise RuntimeError(f"registry/arbor is invalid after replay: {remaining}") from remaining

    # --check must refuse an unsafe managed tree rather than inspect or clean
    # through a symlink. Write mode has the same refusal boundary.
    committed = managedPath(ROOT, "docs", "graph", "arbor")
    assertManagedTree(committed)
    projection = buildArborProjection(ROOT)
    expected = {
        relative: serializeRecord(record)
        for relative, record in projection.items()
    }
    # The retrieval index is published by its own step (build_arbor_skill_index)
    # so its failure never blocks Arbor replay; this publisher leaves it alone.
    actual = {}
    if committed.exists():
        actual = {
            str(path.relative_to(committed)): path.read_bytes()
            for path in committed.rglob("*")
            if (path.is_file() or path.is_symlink()) and not ownedByArborIndex(path.relative_to(committed))
        }
    if actual == expected:
        return registryStale
    if check:
        missing = sorted(set(expected) - set(actual))
        extra = sorted(set(actual) - set(expected))
        for relative in missing:
            print(f"diff docs/graph/arbor/{relative} (missing)")
        for relative in extra:
            print(f"diff docs/graph/arbor/{relative} (stale)")
        for relative in sorted(set(expected) & set(actual)):
            if expected[relative] != actual[relative]:
                print(f"diff docs/graph/arbor/{relative}")
        return True

    # Arbor owns this directory exclusively; stale cleanup cannot escape it.
    if committed.exists():
        for path in sorted(committed.rglob("*"), key=lambda item: len(item.parts), reverse=True):
            relative = path.relative_to(committed)
            if (
                str(relative) in (ARBOR_INDEX_ARTIFACT, ARBOR_IDENTITY_ARTIFACT)
                and path.is_file()
                and not path.is_symlink()
            ):
                continue
            if relative.parts[0].startswith(ARBOR_INDEX_STAGING_PREFIX) and not path.is_symlink():
                continue
            if path.is_file() or path.is_symlink():
                path.unlink()
            elif path.is_dir():
                path.rmdir()
    committed.mkdir(parents=True, exist_ok=True)
    for relative, content in expected.items():
        destination = managedChild(committed, *Path(relative).parts)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)
    return True


def publishArborIndex(check: bool) -> bool:
    """Publish docs/graph/arbor/skill-index.json from the run's fresh Class P input."""
    from buildArborSkillIndex import (
        ARTIFACT, CLASS_P, expectedSkillIndexBytes, futureDatedSkills, publishIndexBytes,
        renamedExpansionKeys,
    )
    from gaia_cli.arbor import assertManagedTree, managedChild, managedPath
    from gaia_cli.arborSkillIndex import evaluateSkillIndexFreshness

    source = namedCandidate if namedCandidate is not None else managedPath(ROOT, *Path(CLASS_P).parts)
    if not source.is_file():
        raise RuntimeError(
            "skill index input missing: the named-index step produced no candidate "
            "(see the named-index error)"
            if namedCandidate is not None
            else f"skill index input missing: {CLASS_P} (run `gaia dev docs`)"
        )
    expected = expectedSkillIndexBytes(ROOT, source)
    flagged = futureDatedSkills(json.loads(source.read_bytes()))
    if flagged:
        message = f"skill index: future-dated updatedAt: {', '.join(flagged)}"
        if check:
            raise RuntimeError(message)
        print(f"::warning::{message}", file=sys.stderr)
    # A key that is a renamed skill's old id means a refresh skipped the re-key
    # step: the skill's phrases are stranded under an id the index never reads.
    renamed = renamedExpansionKeys(
        json.loads(source.read_bytes()),
        json.loads(managedPath(ROOT, "registry", "arbor", "retrieval", "expansions.json").read_bytes()),
    )
    if renamed:
        message = ("skill index: registry/arbor/retrieval/expansions.json keyed by renamed id(s) "
                   f"(re-key with scripts/rekeyArborExpansions.py): {', '.join(renamed)}")
        if check:
            raise RuntimeError(message)
        print(f"::warning::{message}", file=sys.stderr)
    directory = managedPath(ROOT, "docs", "graph", "arbor")
    assertManagedTree(directory)
    destination = managedChild(directory, ARTIFACT)
    if destination.is_symlink():
        raise RuntimeError(f"skill index destination cannot be a symlink: docs/graph/arbor/{ARTIFACT}")
    if destination.exists() and not destination.is_file():
        # A directory (or other non-file) at this path is not a missing index.
        if check:
            print(f"diff docs/graph/arbor/{ARTIFACT} (not a regular file)")
            return True
        raise RuntimeError(f"skill index destination is not a regular file: docs/graph/arbor/{ARTIFACT}")
    actual = destination.read_bytes() if destination.is_file() else None
    if actual == expected:
        return False
    if check:
        if actual is None:
            print(f"diff docs/graph/arbor/{ARTIFACT} (missing)")
            return True
        # Same gating rule as docs-named-index: routine trust/adoption-evidence
        # and date drift is warn-only; structural drift stays a hard failure.
        try:
            material, blocking, routine = evaluateSkillIndexFreshness(
                json.loads(actual), json.loads(expected)
            )
        except ValueError:
            material, blocking, routine = True, ["committed skill index is not valid JSON"], []
        if material:
            print(f"diff docs/graph/arbor/{ARTIFACT}")
            for reason in blocking:
                print(f"  {reason}")
            return True
        print(
            f"::warning::docs/graph/arbor/{ARTIFACT} has routine trust/adoption-evidence "
            f"drift (warn-only: {len(routine)} change(s), no structural changes).",
            file=sys.stderr,
        )
        return False
    directory.mkdir(parents=True, exist_ok=True)
    # Sibling staging file, then rename: a reader never sees a partial index.
    publishIndexBytes(destination, expected)
    return True


def publishArborIdentity(check: bool) -> bool:
    """Publish docs/graph/arbor/identity.json (gaia.arbor-identity/v1) beside the index.

    Same input as the index (the run's fresh named candidate), so it carries the
    index's sourceRevision and generatedAt. --check hard-fails when it is missing,
    not valid JSON, or differs materially (a skill added or removed, a changed
    content hash, path or source route); only generatedAt/sourceDigest/sourceRevision
    moving with identical pins is warn-only, like the index's routine drift.
    """
    from buildArborSkillIndex import CLASS_P, IDENTITY_ARTIFACT, expectedIdentityBytes, publishIndexBytes
    from gaia_cli.arbor import assertManagedTree, managedChild, managedPath
    from gaia_cli.arborIdentity import evaluateIdentityFreshness

    source = namedCandidate if namedCandidate is not None else managedPath(ROOT, *Path(CLASS_P).parts)
    if not source.is_file():
        raise RuntimeError(
            "arbor identity input missing: the named-index step produced no candidate "
            "(see the named-index error)"
            if namedCandidate is not None
            else f"arbor identity input missing: {CLASS_P} (run `gaia dev docs`)"
        )
    expected = expectedIdentityBytes(ROOT, source)
    directory = managedPath(ROOT, "docs", "graph", "arbor")
    assertManagedTree(directory)
    destination = managedChild(directory, IDENTITY_ARTIFACT)
    if destination.is_symlink():
        raise RuntimeError(f"arbor identity destination cannot be a symlink: docs/graph/arbor/{IDENTITY_ARTIFACT}")
    if destination.exists() and not destination.is_file():
        if check:
            print(f"diff docs/graph/arbor/{IDENTITY_ARTIFACT} (not a regular file)")
            return True
        raise RuntimeError(
            f"arbor identity destination is not a regular file: docs/graph/arbor/{IDENTITY_ARTIFACT}"
        )
    actual = destination.read_bytes() if destination.is_file() else None
    if actual == expected:
        return False
    if check:
        if actual is None:
            print(f"diff docs/graph/arbor/{IDENTITY_ARTIFACT} (missing)")
            return True
        try:
            committed = json.loads(actual)
            if not isinstance(committed, dict):
                raise ValueError("not an object")
            material, blocking, routine = evaluateIdentityFreshness(committed, json.loads(expected))
        except ValueError:
            material, blocking, routine = True, ["committed arbor identity is not valid JSON"], []
        if material:
            print(f"diff docs/graph/arbor/{IDENTITY_ARTIFACT}")
            for reason in blocking:
                print(f"  {reason}")
            return True
        print(
            f"::warning::docs/graph/arbor/{IDENTITY_ARTIFACT} has routine envelope drift "
            f"(warn-only: {len(routine)} change(s), every content pin is unchanged).",
            file=sys.stderr,
        )
        return False
    directory.mkdir(parents=True, exist_ok=True)
    publishIndexBytes(destination, expected)
    return True


def build_arbor_skill_index(check: bool) -> bool:
    """Publish the retrieval index and the identity artifact from one fresh input.

    Its own step: a failure here is reported under its own name and never stops
    Arbor replay, edges or runtime publication. Both artifacts are attempted so a
    failure in one never hides drift in the other; the first failure is raised.
    """
    failure: Exception | None = None
    changed = False
    for publish in (publishArborIndex, publishArborIdentity):
        try:
            changed = publish(check) or changed
        except Exception as exc:
            failure = failure or exc
    if failure is not None:
        raise failure
    return changed


def build_trending_projection(check: bool) -> bool:
    """Run buildTrendingProjection.py to a tempdir and diff against docs/api/v1/trending/."""
    script = SCRIPTS / "buildTrendingProjection.py"
    if not script.exists():
        return False
    committed = ROOT / "docs" / "api" / "v1" / "trending"
    with tempfile.TemporaryDirectory() as tmp:
        out_dir = Path(tmp) / "v1"
        # Seed prior state so trending engine can compute real deltas
        if committed.exists():
            import shutil as _shutil
            trending_tmp = out_dir / "trending"
            trending_tmp.mkdir(parents=True, exist_ok=True)
            snapshot = committed / "snapshot.json"
            if snapshot.exists():
                _shutil.copy2(snapshot, trending_tmp / "snapshot.json")
            hist = committed / "history"
            if hist.exists():
                _shutil.copytree(hist, trending_tmp / "history")
        rc, output = _run_script(script, ["--out-dir", str(out_dir)])
        if rc != 0:
            if check:
                print(f"diff docs/api/v1/trending/ (regen failed: rc={rc})")
                print(output)
            raise RuntimeError(f"docs/api/v1/trending/ regen failed: rc={rc}")
        generated = out_dir / "trending"
        if not generated.exists():
            return False
        if check and committed.exists():
            # The trending script writes a date-keyed history snapshot on every run.
            # In --check mode that creates perpetual drift even when content is
            # unchanged, so compare the stable projection files while preserving
            # the committed history tree.
            import shutil as _shutil
            generated_history = generated / "history"
            committed_history = committed / "history"
            if generated_history.exists():
                _shutil.rmtree(generated_history)
            if committed_history.exists():
                _shutil.copytree(committed_history, generated_history)
        if not committed.exists():
            if check:
                print("diff docs/api/v1/trending/ (missing)")
            else:
                committed.parent.mkdir(parents=True, exist_ok=True)
                import shutil
                shutil.copytree(generated, committed)
            return True
        drifts = _diff_tree(committed, generated)
        if not drifts:
            return False
        if check:
            for d in drifts:
                print(f"diff docs/api/v1/trending/{d}")
        else:
            import shutil
            generated_n = sum(1 for _ in generated.rglob("*.json"))
            committed_n = sum(1 for _ in committed.rglob("*.json"))
            if committed_n > 0 and generated_n < committed_n * 0.7:
                raise RuntimeError(
                    f"docs/api/v1/trending/ regen aborted: generated {generated_n}/{committed_n} "
                    "files — likely stale snapshot. Run `gaia pull` then retry."
                )
            shutil.rmtree(committed)
            shutil.copytree(generated, committed)
        return True


def build_content_engine(check: bool) -> bool:
    """Run scripts/contentEngine/generate_weekly_report.py against docs/.

    Sprint D · W1 pipeline step. Always invoked with --publish 0 so that a
    routine `gaia dev docs` run writes only to the gitignored DRAFT/ dir —
    NEVER to the canonical /reports/YYYY-WW/ URL. Only the weekly cron
    workflow (.github/workflows/weekly-content-engine.yml) flips publish=1
    when GAIA_CONTENT_ENGINE_PUBLISH is set.

    In --check mode this is a no-op: the DRAFT output is gitignored, and the
    published artefacts (/reports/YYYY-WW/, /api/v1/reports/YYYY-WW.json,
    /reports/index.html, /api/v1/reports/index.json) only change on the cron
    runner. Local drift checks would produce false positives on any Monday
    boundary because ISO week rolls forward. Safer to skip — the cron job
    owns the truth.
    """
    script = SCRIPTS / "contentEngine" / "generate_weekly_report.py"
    if not script.exists():
        return False
    if check:
        # See docstring: content-engine artefacts live behind the cron gate.
        # A locally-computed diff always produces false positives on ISO week
        # rollover, so we intentionally skip --check for this step.
        return False

    # Write-mode: emit a DRAFT into docs/reports/DRAFT/ (gitignored) so agents
    # working on Content Engine iteration have a fresh sample after each
    # regen. Never touches the canonical /reports/YYYY-WW/ or index files.
    rc, output = _run_script(script, ["--out-dir", str(ROOT / "docs"), "--publish", "0"])
    if rc != 0:
        raise RuntimeError(f"content_engine regen failed: rc={rc}\n{output}")
    return False


def build_profile_pages(check: bool) -> bool:
    """Run generateProfilePages.py to a tempdir and diff against docs/u/."""
    script = SCRIPTS / "generateProfilePages.py"
    if not script.exists():
        return False
    committed = ROOT / "docs" / "u"
    with tempfile.TemporaryDirectory() as tmp:
        out_dir = Path(tmp) / "u"
        rc, output = _run_script(script, ["--out-dir", str(out_dir)])
        if rc != 0:
            if check:
                print(f"diff docs/u/ (regen failed: rc={rc})")
                print(output)
            raise RuntimeError(f"docs/u/ regen failed: rc={rc}")
        # The contributors directory page (u/index.html) has cache-busting
        # meta/version applied by build_html_cache_busting() in write mode, which
        # runs *after* this step. generateProfilePages.py strips the no-cache meta
        # tags, so the raw generated page never matches the post-processed committed
        # file. Apply the same transform here so --check compares like-for-like
        # instead of reporting perpetual drift on u/index.html.
        gen_index = out_dir / "index.html"
        if gen_index.exists():
            version = _read_version()
            gen_index.write_text(
                _apply_cache_busting(gen_index.read_text(encoding="utf-8"), version),
                encoding="utf-8",
            )
        # JSON-LD injection (scripts/injectJsonLd.py) runs in a separate
        # build_docs step AFTER profile pages are written to disk. In check
        # mode the tempdir pages lack JSON-LD blocks, causing perpetual drift
        # against the committed pages which have JSON-LD already injected.
        # Apply the same injection here so the comparison is like-for-like.
        # NOTE: out_dir = <tmp>/u  →  inject_file classifies relative to the
        # parent of out_dir so paths appear as u/<handle>/index.html (3 parts),
        # matching the _classify(parts[0] == "u") branch.
        try:
            import importlib.util as _ilu
            _spec = _ilu.spec_from_file_location(
                "injectJsonLd", SCRIPTS / "injectJsonLd.py"
            )
            _ild = _ilu.module_from_spec(_spec)  # type: ignore[arg-type]
            _spec.loader.exec_module(_ild)  # type: ignore[union-attr]
            _ild.DOCS_DIR = out_dir.parent  # parent so rel = u/<handle>/index.html
            for _hp in sorted(out_dir.rglob("*.html")):
                _ild.inject_file(_hp, check=False)
        except Exception:
            if globals().get("_STRICT_REHEARSAL", False):
                raise
            pass  # JSON-LD injection is best-effort in check mode
        if not committed.exists():
            if check:
                print("diff docs/u/ (missing)")
            else:
                import shutil
                shutil.copytree(out_dir, committed)
            return True
        drifts = _diff_tree(committed, out_dir)
        if not drifts:
            return False
        if check:
            for d in drifts:
                print(f"diff docs/u/{d}")
        else:
            import shutil
            generated_n = sum(1 for _ in out_dir.rglob("*.html"))
            committed_n = sum(1 for _ in committed.rglob("*.html"))
            if committed_n > 0 and generated_n < committed_n * 0.7:
                raise RuntimeError(
                    f"docs/u/ regen aborted: generated {generated_n}/{committed_n} "
                    "files — likely stale snapshot. Run `gaia pull` then retry."
                )
            shutil.rmtree(committed)
            shutil.copytree(out_dir, committed)
        return True


# The warn-only artifacts of CLAUDE.md § Curation PR. An error in one of these steps
# is printed but does not fail a write; --check still fails on any step error.
WARNONLYSTEPS = frozenset({"badges", "og-cards", "okf-bundle", "trending-projection"})


def build_badges(check: bool) -> bool:
    """Run generateBadges.py to a tempdir and diff against docs/badges/.

    Includes a post-write redaction backstop (Option B from issue #807): after
    the canonical regenerate-and-replace cycle, we walk the committed tree and
    forcibly remove any badge directory belonging to an entirely-pre-named
    contributor, plus strip the corresponding entry from registry.json. The
    generator's filter (`prenamed_contributor_handles()` in
    `scripts/generateBadges.py`) should make this a no-op — but if anything
    upstream leaks (parallel auto-sync race, partial regen, third-party patch),
    the backstop guarantees redaction holds on disk before we hand off to git.
    The single source of truth is the same `gaia_cli.redaction.is_redacted`
    predicate used by `scripts/validate_redaction.py` Section D.
    """
    script = SCRIPTS / "generateBadges.py"
    if not script.exists():
        return False
    committed = ROOT / "docs" / "badges"
    with tempfile.TemporaryDirectory() as tmp:
        out_dir = Path(tmp) / "badges"
        rc, output = _run_script(script, ["--out-dir", str(out_dir)])
        if rc != 0:
            if check:
                print(f"diff docs/badges/ (regen failed: rc={rc})")
                print(output)
            raise RuntimeError(f"docs/badges/ regen failed: rc={rc}")
        # Apply the redaction backstop to the tempdir BEFORE diffing/copying.
        # In --check mode this keeps the "drift" output focused on real
        # contributor changes rather than leaking redaction-noise into it.
        _apply_redaction_backstop(out_dir, check=False)
        # Preserve hand-authored docs/badges/index.html across regeneration
        # by copying it into the candidate tree before diffing.
        sampler = committed / "index.html"
        if sampler.exists():
            (out_dir / "index.html").write_bytes(sampler.read_bytes())
        if not committed.exists():
            if check:
                print("diff docs/badges/ (missing)")
            else:
                import shutil
                shutil.copytree(out_dir, committed)
            return True
        drifts = _diff_tree(committed, out_dir)
        # Even when the tempdir matches, the committed tree on disk may carry
        # stale pre-named contributor dirs from a prior bad release. Surface
        # those as drift so --check fails the CI gate (rather than auto-sync
        # quietly committing them again).
        stale = _committed_redaction_violations(committed)
        # Sanity guard: abort if regenerated output has far fewer contributors
        # than currently committed — indicates stale Class P snapshot in CI.
        # Third recurrence of this footgun (PRs around #808, v5.1.3, v5.1.4):
        # when `registry/named-skills.json` (Class P, gitignored) is stale on
        # the runner, `generateBadges.py` emits a near-empty tree. The
        # rmtree+copytree swap below then wipes the live ~30-contributor tree
        # down to a handful, blanking badges on the site. The 0.7 threshold
        # (>30% drop triggers abort) is conservative enough to survive normal
        # curation churn but catches the catastrophic wipe (0/31 = 0%).
        committed_count = _count_badge_contributors(committed)
        generated_count = _count_badge_contributors(out_dir)
        committed_registry = _count_registry_contributors(committed)
        generated_registry = _count_registry_contributors(out_dir)

        def _wipe(committed_n: int, generated_n: int) -> bool:
            return committed_n > 0 and generated_n < committed_n * 0.7

        assets_wipe = _wipe(committed_count, generated_count)
        # Registry contributor count uses a strictly narrower feed (named-skills
        # only) than asset dirs (named-skills + skill-trees). A stale
        # named-skills.json on the runner produces contributors:{} while _assets/
        # looks healthy — the exact v5.1.4 failure mode. Gate on BOTH axes.
        registry_wipe = _wipe(committed_registry, generated_registry)
        if assets_wipe or registry_wipe:
            axes = []
            if assets_wipe:
                axes.append(
                    f"_assets/ {generated_count}/{committed_count} dirs"
                )
            if registry_wipe:
                axes.append(
                    f"registry.json {generated_registry}/{committed_registry} contributors"
                )
            msg = (
                f"docs/badges/ regen aborted: catastrophic drop on "
                f"{', '.join(axes)}. Likely stale registry/named-skills.json "
                f"snapshot on the runner — run `gaia pull` then retry."
            )
            if check:
                print(f"diff docs/badges/ (sanity guard: {msg})")
                return True
            raise RuntimeError(msg)
        if not drifts and not stale:
            return False
        if check:
            for d in drifts:
                print(f"diff docs/badges/{d}")
            for d in stale:
                print(f"diff docs/badges/{d}  (redaction backstop)")
        else:
            import shutil
            shutil.rmtree(committed)
            shutil.copytree(out_dir, committed)
        return True


def _count_badge_contributors(badges_dir: Path) -> int:
    """Count contributor subdirectories under `badges_dir/_assets`.

    Each subdirectory of `_assets/` represents one contributor's badge bundle
    (OG card, per-skill SVGs, etc.). Used as the sanity-guard signal in
    `build_badges()` to detect a catastrophic regen wipe before it lands on
    disk. Returns 0 if the directory is missing.
    """
    assets = badges_dir / "_assets"
    if not assets.is_dir():
        return 0
    return sum(1 for p in assets.iterdir() if p.is_dir())


def _count_registry_contributors(badges_dir: Path) -> int:
    """Count `contributors` keys in `badges_dir/registry.json`.

    Independent from `_count_badge_contributors` (which counts `_assets/`):
    `registry.json::contributors` is built from a strictly narrower feed
    (named-skills only) than the asset-dir feed (named-skills + skill-trees).
    A stale `registry/named-skills.json` on the runner can produce
    `contributors: {}` while leaving `_assets/` populated by the scan path —
    that is the exact failure mode that took the site dark after v5.1.4.
    Returns 0 if the file is missing or malformed.
    """
    import json as _json
    registry = badges_dir / "registry.json"
    if not registry.is_file():
        return 0
    try:
        data = _json.loads(registry.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return 0
    contribs = data.get("contributors") if isinstance(data, dict) else None
    return len(contribs) if isinstance(contribs, dict) else 0


def _apply_redaction_backstop(badges_dir: Path, *, check: bool) -> None:
    """Strip entirely-pre-named contributor artifacts from `badges_dir`.

    Mirrors `scripts/validate_redaction.py` Section D. Called on the generator
    tempdir output AND used to compute committed-tree drift; both surfaces
    must agree on the invariant. Handles in `_REDACTION_BADGE_DIR_EXEMPTIONS`
    are skipped — their dirs are kept intentionally.
    """
    prenamed = _prenamed_handles()
    if not prenamed:
        return
    assets = badges_dir / "_assets"
    if assets.is_dir():
        for handle in prenamed:
            if handle in _REDACTION_BADGE_DIR_EXEMPTIONS:
                continue
            d = assets / handle
            if d.exists():
                if not check:
                    import shutil
                    shutil.rmtree(d)
    registry = badges_dir / "registry.json"
    if registry.exists():
        try:
            reg = json.loads(registry.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            return
        contribs = reg.get("contributors") if isinstance(reg, dict) else None
        if isinstance(contribs, dict):
            removed = [h for h in prenamed if h in contribs]
            if removed and not check:
                for h in removed:
                    contribs.pop(h, None)
                registry.write_text(
                    json.dumps(reg, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8",
                )


def _committed_redaction_violations(badges_dir: Path) -> list[str]:
    """Return paths relative to `docs/badges/` that violate redaction on disk.

    Handles in `_REDACTION_BADGE_DIR_EXEMPTIONS` are skipped — their dirs are
    kept intentionally to avoid recurring CI churn while their skills are
    pending promotion to 2★.
    """
    prenamed = _prenamed_handles()
    if not prenamed:
        return []
    out: list[str] = []
    assets = badges_dir / "_assets"
    if assets.is_dir():
        for handle in sorted(prenamed):
            if handle in _REDACTION_BADGE_DIR_EXEMPTIONS:
                continue
            d = assets / handle
            if d.exists():
                out.append(f"_assets/{handle}/")
    registry = badges_dir / "registry.json"
    if registry.exists():
        try:
            reg = json.loads(registry.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            return out
        contribs = reg.get("contributors") if isinstance(reg, dict) else None
        if isinstance(contribs, dict):
            for handle in sorted(prenamed):
                if handle in _REDACTION_BADGE_DIR_EXEMPTIONS:
                    continue
                if handle in contribs:
                    out.append(f"registry.json[{handle}]")
    return out


def _prenamed_handles() -> set[str]:
    """Load `generateBadges.prenamed_contributor_handles()` lazily.

    Import is dynamic because `scripts/` is not a package and we don't want
    `build_docs.py` to grow a hard import dependency on a sibling script that
    may be regenerated independently. Returns an empty set if the helper is
    unavailable so the backstop degrades to a no-op rather than crashing the
    docs build.
    """
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "_gen_badges_loader", SCRIPTS / "generateBadges.py"
        )
        if spec is None or spec.loader is None:
            return set()
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        helper = getattr(mod, "prenamed_contributor_handles", None)
        if helper is None:
            return set()
        return set(helper())
    except Exception:
        return set()


def build_og_cards(check: bool) -> bool:
    """Run generateOgCards.py to a tempdir and diff SVG outputs against docs/og/."""
    script = SCRIPTS / "generateOgCards.py"
    if not script.exists():
        return False
    committed = ROOT / "docs" / "og"
    with tempfile.TemporaryDirectory() as tmp:
        out_dir = Path(tmp) / "og"
        rc, output = _run_script(script, ["--out-dir", str(out_dir)])
        if rc != 0:
            if check:
                print(f"diff docs/og/ (regen failed: rc={rc})")
                print(output)
            raise RuntimeError(f"docs/og/ regen failed: rc={rc}")
        # A strict rehearsal requires a freshly rendered PNG for every SVG,
        # including cards that did not previously have a raster.
        strict = globals().get("_STRICT_REHEARSAL", False)
        if strict:
            candidate_pngs = {p.relative_to(out_dir) for p in out_dir.rglob("*.png")}
            expected_pngs = {p.relative_to(out_dir).with_suffix(".png") for p in out_dir.rglob("*.svg")}
            if candidate_pngs != expected_pngs:
                raise RuntimeError("rehearsal cannot certify incomplete OG PNG coverage; install a supported rasterizer: "
                                   + ", ".join(map(str, sorted(expected_pngs - candidate_pngs)[:5])))
        if not committed.exists():
            if check:
                print("diff docs/og/ (missing)")
            else:
                import shutil
                shutil.copytree(out_dir, committed)
            return True

        # Production retains its historical SVG-only behavior. In rehearsal,
        # replace all rasters and remove even orphan PNGs with no old SVG.
        removed_pngs = set()
        if strict:
            committed_pngs = {p.relative_to(committed) for p in committed.rglob("*.png")}
            removed_pngs = committed_pngs - candidate_pngs
            for rel in sorted(removed_pngs):
                (committed / rel).unlink()
            for rel in sorted(candidate_pngs):
                destination = committed / rel
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes((out_dir / rel).read_bytes())
        # Compare only SVG files in ordinary production mode.
        drifts = []
        committed_svgs = {p.relative_to(committed) for p in committed.rglob("*.svg")}
        candidate_svgs = {p.relative_to(out_dir) for p in out_dir.rglob("*.svg")}
        for rel in sorted(committed_svgs | candidate_svgs):
            c = committed / rel
            n = out_dir / rel
            if not c.exists() or not n.exists():
                drifts.append(str(rel))
            elif not filecmp.cmp(c, n, shallow=False):
                drifts.append(str(rel))
        if not drifts:
            return bool(removed_pngs)
        if check:
            for d in drifts:
                print(f"diff docs/og/{d}")
        else:
            import shutil
            # Non-destructive merge: update SVGs, preserve PNGs
            # 1. Copy all candidate SVGs into committed dir
            for svg_rel in candidate_svgs:
                src = out_dir / svg_rel
                dst = committed / svg_rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
            # 2. Remove committed SVGs and PNGs that are no longer generated
            for svg_rel in committed_svgs - candidate_svgs:
                stale = committed / svg_rel
                if stale.exists():
                    stale.unlink()
                stale_png = stale.with_suffix(".png")
                if stale_png.exists():
                    stale_png.unlink()
            # 3. Remove empty handle directories
            for handle_dir in committed.iterdir():
                if handle_dir.is_dir() and not any(handle_dir.iterdir()):
                    handle_dir.rmdir()
        return True



def build_tree_md(check: bool) -> bool:
    """Run generateProjections.py and compare generated-output/tree.md against docs/tree.md."""
    script = SCRIPTS / "generateProjections.py"
    if not script.exists():
        return False
    
    rc, output = _run_script(script, [])
    if rc != 0:
        if check:
            print(f"diff docs/tree.md (regen failed: rc={rc})")
            print(output)
        raise RuntimeError(
            f"docs/tree.md regen failed: rc={rc}\n{_failure_detail(output)}"
        )

    generated = ROOT / "generated-output" / "tree.md"
    committed = ROOT / "docs" / "tree.md"
    
    if not generated.exists():
        if check:
            print("diff docs/tree.md (regen did not produce output)")
        return True
        
    if not committed.exists():
        if check:
            print("diff docs/tree.md (missing committed file)")
        return True
        
    if check:
        if _equal_ignoring_dates(committed, generated):
            return False
        print("diff docs/tree.md")
        return True

    if filecmp.cmp(committed, generated, shallow=False):
        return False
    committed.write_bytes(generated.read_bytes())
    return True



def build_assembly(check: bool) -> bool:
    """Run assemble_gaia.py."""
    script = SCRIPTS / "assemble_gaia.py"
    if not script.exists():
        return False
    rc, output = _run_script(script, [])
    if rc != 0:
        if check:
            print(f"diff registry/gaia.json (assembly failed: rc={rc})")
            print(output)
        raise RuntimeError(f"assembly failed: rc={rc}")
    return False

def build_gexf(check: bool) -> bool:
    """Run exportGexf.py."""
    script = SCRIPTS / "exportGexf.py"
    if not script.exists():
        return False
    rc, output = _run_script(script, [])
    if rc != 0:
        raise RuntimeError(f"exportGexf.py failed: rc={rc}")
    return False

def build_docs_graph_assets(check: bool) -> bool:
    """Run syncDocsGraphAssets.py."""
    script = SCRIPTS / "syncDocsGraphAssets.py"
    if not script.exists():
        return False
    rc, output = _run_script(script, [])
    if rc != 0:
        # The sync now aborts loudly rather than writing a degraded Class S
        # gaia.json when its layout inputs are missing (issue #1275). Surface
        # that as a drift line in --check so the gate fails on the guard
        # instead of swallowing it into a _run_step warning.
        if check:
            print(f"diff docs/graph/ (sync aborted: rc={rc})")
            print(output)
            return True
        raise RuntimeError(f"syncDocsGraphAssets.py failed: rc={rc}")
    return False

# Directories that are never build inputs; copying them would only cost time.
_SCRATCHSKIP = frozenset({
    ".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache", ".ruff_cache", ".worktrees",
})


def _scratchIgnore(directory: str, names: list[str]) -> set[str]:
    """Skip caches, environments, nested checkouts (with their own .git), pipes and sockets."""
    parent = Path(directory)
    return {
        name for name in names
        if name in _SCRATCHSKIP or (parent / name / ".git").exists() or (parent / name / "pyvenv.cfg").is_file()
        or not ((parent / name).is_dir() or (parent / name).is_file())
    }


def _runWorker(command: list[str], cwd: Path, env: dict[str, str]) -> int:
    """Run the check worker in its own process group and leave none of it behind."""
    grouped = hasattr(os, "killpg")
    worker = subprocess.Popen(command, cwd=cwd, env=env, start_new_session=grouped)
    try:
        return worker.wait()
    finally:
        if worker.poll() is None:
            with contextlib.suppress(ProcessLookupError):
                if grouped:
                    os.killpg(worker.pid, signal.SIGKILL)
                else:
                    worker.kill()
            worker.wait()


def _exitOnSignal(signum: int, _frame: object) -> None:
    signal.signal(signum, signal.SIG_IGN)  # a second one must not cut the clean-up short
    raise SystemExit(128 + signum)


def _checkInScratchCopy() -> int:
    """Run --check on a throwaway copy of the tree, so it cannot change a file here.

    Check-mode steps regenerate artifacts in place and later steps read them, so
    the whole pipeline runs unchanged on the copy. Interrupting or terminating
    the run removes the copy and stops the worker. Returns 2 when the tree
    cannot be copied, so that is never read as drift.
    """
    import shutil

    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    gitDir = subprocess.run(
        ["git", "rev-parse", "--absolute-git-dir"],
        cwd=ROOT, env=env, capture_output=True, text=True, check=False, encoding="utf-8",
    )
    # The worker has its own group, so a hang-up or a kill of this process must reach it from here.
    previous = {
        signum: signal.signal(signum, _exitOnSignal)
        for signum in (getattr(signal, name, None) for name in ("SIGTERM", "SIGHUP"))
        if signum is not None and signal.getsignal(signum) is not signal.SIG_IGN
    }
    try:
        with tempfile.TemporaryDirectory(prefix="gaia-docs-check-") as tmp:
            scratch = Path(tmp) / "tree"
            try:
                shutil.copytree(ROOT, scratch, ignore=_scratchIgnore, ignore_dangling_symlinks=True)
            except (OSError, shutil.Error) as exc:
                failures = exc.args[0] if isinstance(exc, shutil.Error) else [(exc.filename, None, exc.strerror)]
                print("Error: --check could not copy the tree, so nothing was checked and nothing was changed:\n"
                      + "\n".join(f"  {source}: {why}" for source, _target, why in failures[:5]), file=sys.stderr)
                return 2
            if gitDir.returncode == 0:
                # Steps read history. A pointer file shares it without copying it.
                (scratch / ".git").write_text(f"gitdir: {gitDir.stdout.strip()}\n", encoding="utf-8")
            env["PYTHONPATH"] = os.pathsep.join(
                [str(scratch / "src")] + [p for p in env.get("PYTHONPATH", "").split(os.pathsep) if p]
            )
            # A killed worker cannot remove its own temporary folders, so they live inside this one.
            workerTmp = Path(tmp) / "tmp"
            workerTmp.mkdir()
            env.update(dict.fromkeys(("TMPDIR", "TEMP", "TMP"), str(workerTmp)))
            sys.stdout.flush()
            code = _runWorker(
                [sys.executable, str(scratch / "scripts" / "build_docs.py"), "--check", "--check-in-place"],
                scratch, env,
            )
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)
    if code != 0:
        print("Note: --check changed none of your files.")
    return code if code >= 0 else 128 - code


def main(argv: list[str] | None = None, isolate: bool = False) -> int:
    parser = argparse.ArgumentParser(description="Build generated Gaia docs regions.")
    parser.add_argument("--check", action="store_true", help="Fail (exit 1) if generated docs drift from source. Needs registry/named-skills.json. Run from the command line it works on a scratch copy and changes no file.")
    parser.add_argument("--check-in-place", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--auto-clean", action="store_true", help="(Opt-in) In write mode, remove left-only generated files in safe bundles (use cautiously)")
    parser.add_argument("--publication-rehearsal", metavar="OUTPUT_ROOT", help="Run the real docs builder in an isolated external scratch copy and stamp a rehearsal snapshot; never publishes approval.")
    parser.add_argument("--publication-rehearsal-worker", metavar="CONTEXT", help=argparse.SUPPRESS)
    parser.add_argument("--evaluation-at-utc", help="Pinned UTC evaluation instant for publication rehearsal.")
    parser.add_argument(
        "--cache-bust-only",
        action="store_true",
        help="Only rewrite HTML cache-bust/version strings (write mode). Used by "
             "`gaia dev release` to fold version-string drift into the release commit "
             "without regenerating badges or other Class S artifacts.",
    )
    args = parser.parse_args(argv)
    if args.check_in_place and not args.check:
        parser.error("--check-in-place is only valid with --check")
    strict_rehearsal = bool(args.publication_rehearsal_worker)
    globals()["_STRICT_REHEARSAL"] = strict_rehearsal
    rehearsal_context = None
    if os.environ.get("GAIA_PUBLICATION_CONTEXT") and not strict_rehearsal:
        parser.error("GAIA_PUBLICATION_CONTEXT is private to the explicit rehearsal worker")
    if (strict_rehearsal or args.publication_rehearsal) and (args.check or args.cache_bust_only):
        parser.error("rehearsal requires the complete write pipeline")
    if args.evaluation_at_utc and not args.publication_rehearsal:
        parser.error("--evaluation-at-utc requires --publication-rehearsal")
    if strict_rehearsal:
        try:
            from publication_context import load_context
            rehearsal_context = load_context(args.publication_rehearsal_worker)
            if Path(args.publication_rehearsal_worker).absolute() != ROOT / "publication-context.json":
                raise ValueError("worker context must belong to its scratch root")
            from publication_context import activate_rehearsal_context
            activate_rehearsal_context(rehearsal_context, ROOT)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            parser.error(f"invalid rehearsal context: {exc}")

    if args.publication_rehearsal and args.publication_rehearsal_worker:
        parser.error("choose either --publication-rehearsal or its internal worker mode")
    if args.publication_rehearsal:
        import shutil
        from publication_context import create_context, stamp_outputs, verify_outputs, verify_copied_inputs, publish_staging
        source_root = ROOT.resolve(strict=True)
        destination = Path(args.publication_rehearsal).expanduser().absolute()
        output_root = destination
        if output_root.exists() or output_root.is_symlink():
            parser.error("rehearsal output root must be a new, non-symlink path")
        try:
            source_links = [path for path in source_root.rglob("*") if path.is_symlink()]
            if source_links:
                raise ValueError(f"source tree contains symlinks; refusing to copy them into rehearsal: {source_links[0]}")
            context = create_context(source_root, output_root, args.evaluation_at_utc)
            destination.parent.mkdir(parents=True, exist_ok=True)
            output_root = Path(tempfile.mkdtemp(prefix=".publication-", dir=destination.parent))
            output_root.chmod(0o700)
            from publication_context import COPY_IGNORES
            ignore = shutil.ignore_patterns(*COPY_IGNORES)
            # Copy children, not root metadata: copytree(source, staging) would
            # temporarily replace the private 0700 staging-root permissions.
            for child in sorted(source_root.iterdir()):
                if child.name in COPY_IGNORES:
                    continue
                target = output_root / child.name
                if child.is_dir():
                    shutil.copytree(child, target, symlinks=False, ignore=ignore)
                else:
                    shutil.copy2(child, target)
            verify_copied_inputs(output_root, context)
            (output_root / "publication-context.json").write_text(
                json.dumps(context, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        except (OSError, ValueError) as exc:
            parser.error(f"cannot prepare safe rehearsal workspace: {exc}")
        worker = subprocess.run(
            [sys.executable, str(output_root / "scripts" / "build_docs.py"),
             "--publication-rehearsal-worker", str(output_root / "publication-context.json")],
            cwd=output_root, env={**{key: value for key, value in os.environ.items() if not key.startswith("GIT_")},
                                  "PYTHONPATH": os.pathsep.join((str(output_root), str(output_root / "src"), str(output_root / "scripts"))),
                                  "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1"},
            check=False,
        )
        if worker.returncode != 0:
            print(f"Rehearsal builder failed (exit {worker.returncode}); no artifact manifest emitted.", file=sys.stderr)
            return worker.returncode
        # Reject concurrent source mutation while the isolated worker ran.
        # This is detection, not a lock against a hostile filesystem writer.
        verify_copied_inputs(source_root, context)
        from publication_context import runtime_identity
        if runtime_identity() != context["runtimeIdentity"]:
            raise ValueError("runtime changed during rehearsal")
        from publication_context import source_revision
        if source_revision(source_root) != context["sourceRevision"]:
            raise ValueError("source HEAD changed during rehearsal")
        stage_report = json.loads((output_root / "publication-stages.json").read_text(encoding="utf-8"))
        manifest = stamp_outputs(output_root, context, stage_report)
        if not verify_outputs(output_root, expected_snapshot_id=context["snapshotId"]):
            print("Rehearsal output verification failed; refusing to report a coherent snapshot.", file=sys.stderr)
            return 1
        if destination.exists() or destination.is_symlink():
            raise ValueError("rehearsal destination appeared during build; private staging retained")
        publish_staging(output_root, destination)
        print(f"Rehearsal complete: {destination}")
        print(f"snapshotId={context['snapshotId']} artifacts={len(manifest['artifacts'])} mode=rehearsal approval=unavailable")
        return 0

    if args.cache_bust_only:
        # Refresh every version-derived surface that `gaia dev docs --check`
        # validates on a release commit: the HTML `?v=`/GAIA_VERSION strings AND
        # the README version region. Both derive solely from pyproject.toml, so
        # neither touches the gitignored Class P registry snapshot. Anything
        # else (badges, gaia.json, profiles) is intentionally left untouched to
        # avoid the 2026-06-24 stale-snapshot badge-wipe class of failure.
        html_changed = build_html_cache_busting(check=False)
        readme_changed = build_readme_version_only(check=False)
        health_changed = build_health_version_only(check=False)
        changed = html_changed or readme_changed or health_changed
        print("Cache-bust strings updated." if changed else "Cache-bust strings already current.")
        return 0

    # Without the (gitignored) named index, steps would work from partial input
    # (and, run in place, rewrite tracked files from it), so --check stops here.
    if args.check and not (ROOT / "registry" / "named-skills.json").is_file():
        print(
            "Error: registry/named-skills.json is missing, so --check cannot run; nothing was changed.\n"
            "Prepare it with `python scripts/assemble_gaia.py && python scripts/generateNamedIndex.py --no-frontmatter-sync`, then retry.",
            file=sys.stderr,
        )
        return 1

    if args.check and isolate and not args.check_in_place:
        return _checkInScratchCopy()

    # Set the global AUTO_CLEAN flag for helper functions to consult.
    globals()["AUTO_CLEAN"] = bool(getattr(args, "auto_clean", False))

    # Track steps that may have failed (subscript errors return True = "stale"
    # but swallow the root cause). We surface warnings so they aren't silent.
    warnings: list[str] = []

    stages = {}

    def _run_step(name: str, func, check: bool) -> bool:
        try:
            if strict_rehearsal:
                from publication_context import begin_stage, finish_stage
                begin_stage(name, ROOT)
            changed = func(check)
            if strict_rehearsal:
                stages[name] = finish_stage(name, ROOT)
            return changed
        except Exception as exc:
            warnings.append(f"{name}: {exc}")
            return False

    # Stage 0 — Core Graph Assembly
    assembly_changed = _run_step("assembly", build_assembly, args.check)

    # Stage 4 — full asset pipeline. Each step regenerates into a tempdir and
    # diffs against the committed copy.
    # syncDocsGraphAssets fans out gaia.json / tree.md / named-index — the
    # named-index drift specifically is the one most likely to land out of sync.
    global namedCandidate
    with tempfile.TemporaryDirectory() as tmp:
        namedCandidate = Path(tmp) / "named-skills.json"
        try:
            named_index_changed = _run_step("named-index", build_named_index, args.check)
            # Use the newly generated Class P input, not a possibly stale local
            # registry cache or public mirror (especially in --check mode).
            arbor_changed = _run_step("arbor-projection", build_arbor_projection, args.check)
            arbor_index_changed = _run_step("arbor-skill-index", build_arbor_skill_index, args.check)
        finally:
            namedCandidate = None
    docs_named_changed = _run_step("docs-named-index", build_docs_named_index, args.check)
    # Must run AFTER docs-named-index: the installability projection reads the
    # Class S mirror docs/graph/named/index.json (see installability.py
    # _load_current_index). Running it first projected the PREVIOUS registry in
    # write mode, so a single `gaia dev docs` left the artifact one run stale.
    installability_changed = _run_step(
        "installability-projection", build_installability_projection, args.check
    )
    trust_ledger_changed = _run_step("trust-ledger", build_trust_ledger, args.check)
    api_changed = _run_step("api-projection", build_api_projection, args.check)
    challenge_proj_changed = _run_step("challenge-projection", build_challenge_projection, args.check)
    benchmark_proj_changed = _run_step("benchmark-projection", build_benchmark_projection, args.check)
    trending_changed = _run_step("trending-projection", build_trending_projection, args.check)
    content_engine_changed = _run_step("content-engine", build_content_engine, args.check)
    profiles_changed = _run_step("profiles", build_profile_pages, args.check)
    # Badges step honors a `[skip-badge-check]` opt-in escape: if the most
    # recent commit's SUBJECT (first line, not body) contains that marker,
    # skip the badge regen/diff entirely. Mirrors `[skip-gen]` in
    # .github/workflows/sync-artifacts.yml. The subject-only match prevents
    # false-positives from commit-body prose that mentions the flag (this
    # very docstring would otherwise match).
    skip_badges = False
    try:
        _msg = subprocess.run(
            ["git", "log", "-1", "--format=%s"],
            cwd=ROOT, capture_output=True, text=True, check=False,
            encoding="utf-8", errors="replace",
        ).stdout or ""
        skip_badges = "[skip-badge-check]" in _msg
    except Exception:
        skip_badges = False
    if skip_badges:
        print("[skip-badge-check] detected — skipping badges regen/diff.")
        if strict_rehearsal:
            warnings.append("badges: required generator skipped by [skip-badge-check]")
        badges_changed = False
    else:
        badges_changed = _run_step("badges", build_badges, args.check)
    og_changed = _run_step("og-cards", build_og_cards, args.check)
    tree_changed = _run_step("tree-md", build_tree_md, args.check)

    # Extra artifacts. The registry/gaia.svg graph render was retired under
    # Yggdrasil II (the 3D World Tree superseded the static SVG atlas); only
    # the GEXF export survives alongside the Class S gaia.json.
    gexf_changed = _run_step("gexf", build_gexf, args.check)
    # Must run BEFORE docs-graph-assets: syncDocsGraphAssets.py rewrites tokens.css
    # in place, also under --check, and would hide a stale committed copy.
    css_tokens_changed = _run_step("css-tokens", build_css_tokens, args.check)
    sync_assets_changed = _run_step("docs-graph-assets", build_docs_graph_assets, args.check)

    # Local sections (README + index.html stats).
    # README depends on tree.md (build_tree_md)
    readme_changed = _run_step("readme", build_readme, args.check)
    docs_index_changed = _run_step("docs-index", build_docs_index, args.check)
    about_stats_changed = _run_step("about-stats", build_about_stats, args.check)
    okf_bundle_changed = _run_step("okf-bundle", build_okf_bundle, args.check)
    skills_index_changed = _run_step("skills-index", build_skills_index, args.check)
    sitemap_changed = _run_step("sitemap", build_sitemap, args.check)
    html_cache_busted = _run_step("html-cache-busting", build_html_cache_busting, args.check)
    jsonld_changed = _run_step("json-ld", build_jsonld, args.check)

    if warnings:
        print(f"\nWarning: {len(warnings)} build step(s) encountered errors:", file=sys.stderr)
        for w in warnings:
            print(f"  • {w}", file=sys.stderr)

    # Badge drift is warn-only by default — docs/badges/_assets/* and
    # registry.json are a Cloudflare-served reward artifact regenerated by
    # human-curated infra/badge-* PRs, NOT by the auto-sync runner (see
    # founder/CLAUDE.md, 2026-06-23 outage retro). Letting badge drift fail
    # `gaia dev docs --check` makes every unrelated PR trip a wire whenever
    # named-skills.json on the runner happens to disagree with the committed
    # badge tree. Badges still appear in the diff output for visibility.
    if badges_changed and args.check:
        print(
            "::warning::docs/badges/ is stale (warn-only — human-curated infra/badge-* "
            "artifact, not regenerated by the auto-sync runner). "
            "Run `python scripts/generateBadges.py` locally and commit the results.",
            file=sys.stderr,
        )
    if okf_bundle_changed and args.check:
        print(
            "::warning::docs/okf/ is stale (warn-only — decorative meta artifact, "
            "not structural schema change).",
            file=sys.stderr,
        )
    # Trending drift is warn-only. docs/api/v1/trending/{7d,30d}.json + feed.xml
    # are *rolling time-window* artifacts: the 7d/30d windows and RSS timestamps
    # recompute to different bytes the moment the UTC day advances past the last
    # release regen, so an unrelated PR that merely triggers validate.yml (e.g.
    # touches tests/** or scripts/**) trips `Schema + DAG + Integrity Checks` on
    # drift it did not cause. This mirrors the ISO-week rollover skip already in
    # build_content_engine and the okf/badges warn-only precedent above. The cron
    # still regenerates the real windows in production; the drift stays visible in
    # the diff output for inspection. See issue #1108.
    if trending_changed and args.check:
        print(
            "::warning::docs/api/v1/trending/ is stale (warn-only — rolling "
            "time-window artifact, recomputes on UTC-day rollover; see #1108).",
            file=sys.stderr,
        )
    # OG card drift is warn-only — SVG output from generateOgCards.py is
    # platform-sensitive (font metrics, float precision differ between Windows
    # and Linux), so a card committed on one OS will always diff on the other.
    # The cards are decorative share images; structural registry correctness is
    # enforced by the api/v1 and graph checks. Mirrors the okf/trending
    # warn-only precedent.
    if og_changed and args.check:
        print(
            "::warning::docs/og/ is stale (warn-only — decorative OG card artifact, "
            "platform-sensitive SVG rendering; run generateOgCards.py locally to update).",
            file=sys.stderr,
        )

    # Last: the redesigned pages are rendered from the data written above.
    atlas_pages_changed = _run_step("atlas-pages", build_atlas_pages, args.check)

    changed = (
        assembly_changed
        or readme_changed
        or docs_index_changed
        or about_stats_changed
        or sitemap_changed
        or skills_index_changed
        or html_cache_busted
        or jsonld_changed
        or css_tokens_changed
        or named_index_changed
        or installability_changed
        or docs_named_changed
        or arbor_changed
        or arbor_index_changed
        or trust_ledger_changed
        or api_changed
        or challenge_proj_changed
        or benchmark_proj_changed
        # trending_changed: intentionally omitted — see warn-only block above (#1108).
        or content_engine_changed
        or profiles_changed
        # badges_changed: intentionally omitted — see warn-only block above (human-curated
        # infra/badge-* artifact, not regenerated by the auto-sync runner).
        # og_changed: intentionally omitted — see warn-only block above (platform-sensitive SVG).
        or tree_changed
        or gexf_changed
        or sync_assets_changed
        or atlas_pages_changed
        # okf_bundle_changed: intentionally omitted — see warn-only block above.
    )
    # Name which hard-fail step(s) actually drifted (#1789) — `changed` above is
    # a flat `or` of every step's boolean, so a bare "stale" message previously
    # gave the operator no way to tell which step to re-run without bisecting
    # by hand. Warn-only steps (badges/og/okf/trending) are intentionally
    # excluded from `changed` above and stay excluded here.
    _drift_steps = [
        name
        for name, is_stale in (
            ("assembly", assembly_changed),
            ("readme", readme_changed),
            ("docs-index", docs_index_changed),
            ("about-stats", about_stats_changed),
            ("sitemap", sitemap_changed),
            ("skills-index", skills_index_changed),
            ("html-cache-busting", html_cache_busted),
            ("json-ld", jsonld_changed),
            ("css-tokens", css_tokens_changed),
            ("named-index", named_index_changed),
            ("installability", installability_changed),
            ("docs-named-index", docs_named_changed),
            ("arbor-projection", arbor_changed),
            ("arbor-skill-index", arbor_index_changed),
            ("trust-ledger", trust_ledger_changed),
            ("api-projection", api_changed),
            ("challenge-projection", challenge_proj_changed),
            ("benchmark-projection", benchmark_proj_changed),
            ("content-engine", content_engine_changed),
            ("profiles", profiles_changed),
            ("tree-md", tree_changed),
            ("gexf", gexf_changed),
            ("docs-graph-assets", sync_assets_changed),
            ("atlas-pages", atlas_pages_changed),
        )
        if is_stale
    ]
    if strict_rehearsal:
        from publication_context import GENERATED_OUTPUTS
        if warnings:
            print("Strict rehearsal failed: " + "; ".join(warnings), file=sys.stderr)
            return 1
        if any(not (ROOT / rel).is_file() for rel in GENERATED_OUTPUTS):
            print("Strict rehearsal failed: required generated output absent", file=sys.stderr)
            return 1
        (ROOT / "publication-stages.json").write_text(json.dumps(stages, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return 0

    if args.check:
        if changed or warnings:
            if warnings:
                print("\nError: Documentation build encountered errors in --check mode.", file=sys.stderr)
            if _drift_steps:
                print(f"Drifting steps: {', '.join(_drift_steps)}", file=sys.stderr)
            print("Generated documentation is stale (source changed but committed docs/graph/* did not).")
            print("Run `gaia dev docs` and commit the updated docs/graph/* files (see CLAUDE.md § Class P vs Class S).")
            return 1
        print("Documentation is up to date.")
        return 0
    else:
        # A step that raised was recorded as "not changed", so the rest of the
        # run looks complete. Fail like --check does so a caller that reads the
        # exit status (`gaia dev docs`, sync-artifacts.yml) cannot commit a
        # partial regeneration (#2498). The documented warn-only artifacts only
        # warn: sync-artifacts.yml restores docs/badges itself and must not stop
        # when the badge step refuses a stale snapshot.
        failed = [name for name in (w.split(":", 1)[0] for w in warnings) if name not in WARNONLYSTEPS]
        if failed:
            print(
                f"\nDocumentation build FAILED: {len(failed)} step(s) errored and "
                f"their artifacts were not regenerated. Failing steps: {', '.join(failed)}",
                file=sys.stderr,
            )
            return 1
        print("Documentation is up to date." if not changed else "Documentation regenerated.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main(isolate=True))
