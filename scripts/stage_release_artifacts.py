#!/usr/bin/env python3
"""Stage deterministic documentation outputs after the local release bump.

The release CLI has already committed the manifests and version-only surfaces.
Stage every generated file the site serves except the ones in OMITTED, and
nothing else. A regenerated file that is in neither list is named in a warning,
so a new output cannot silently stop being published.
"""
from __future__ import annotations

import subprocess
import sys

ARTIFACTS = (
    "README.md",
    "docs/about.html",
    "docs/index.html",
    "docs/tree.md",
    "docs/sitemap.xml",
    ":(glob)docs/named/records/**/*.html",
    "docs/css/tokens.css",
    "docs/graph/gaia.json",
    "docs/graph/gaia.gexf",
    "docs/graph/gaia.svg",
    "docs/graph/named/index.json",
    "docs/graph/installability/index.json",
    "docs/graph/ledger/data.json",
    "docs/graph/challenges/index.json",
    "docs/graph/challenges/reviews.json",
    ":(glob)docs/graph/arbor/**/*.json",
    "docs/api/v1/health.json",
    "docs/api/v1/evidence-types.json",
    "docs/api/v1/leaderboard.json",
    "docs/api/v1/search-index.json",
    ":(glob)docs/api/v1/benchmarks/*.json",
    # Releases are what refresh the public /trending/ page and its API.
    "docs/api/v1/trending",
    "docs/api/v1/challenges/index.json",
    "docs/api/v1/challenges/reviews.json",
    ":(glob)docs/api/v1/contributors/*.json",
    ":(glob)docs/api/v1/skills/**/*.json",
    ":(glob)docs/schema/**/*.json",
    "docs/u/index.html",
    ":(glob)docs/u/*/index.html",
    "registry/combinations.md",
    "registry/registry.md",
    "registry/arbor/edges.json",
    ":(glob)registry/arbor/profiles/**/*.json",
    ":(glob)registry/arbor/runtime/**/*.json",
    ":(glob)skill-trees/*/skill-tree.md",
)

# Share cards for a skill or contributor that has none yet; see OMITTED for the rest.
NEW_FILES = (":(glob)docs/og/*/*.svg", ":(glob)docs/og/*/*.png")

# Regenerated under docs/ but left out on purpose, each with its reason.
OMITTED = {
    "docs/badges": "badges change only in a reviewed badge pull request",
    "docs/og": "cards that already exist render differently per machine; they change in curation pull requests",
    "docs/okf": "decorative export; its index is checked against the committed pages, so both change together",
    "docs/experiments": "the experimental 3D layout is not reproducible",
    "docs/reports/DRAFT": "drafts are never published",
    "docs/samples": "hand-kept design samples",
}

# JSON-LD, Atlas prerender and cache-busting also update existing pages. New
# HTML is only allowed at the profile outputs listed above.
TRACKED_HTML = (
    ":(glob)docs/**/*.html",
    *(f":(exclude){path}" for path in OMITTED),
)


def git(*args: str, **kwargs) -> bytes:
    return subprocess.run(["git", *args], stdout=subprocess.PIPE, check=True, **kwargs).stdout


def main() -> int:
    if git("diff", "--cached", "--name-only", "-z"):
        print("::error::Refusing release staging with pre-existing staged changes.", file=sys.stderr)
        return 1
    paths = git("ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *ARTIFACTS)
    paths += git("ls-files", "-z", "--cached", "--", *TRACKED_HTML)
    paths += git("ls-files", "-z", "--others", "--exclude-standard", "--", *NEW_FILES)
    if paths:
        git("--literal-pathspecs", "add", "-A", "--pathspec-from-file=-", "--pathspec-file-nul", input=paths)
    left = git("ls-files", "-z", "--modified", "--deleted", "--others", "--exclude-standard", "--", "docs",
               *(f":(exclude){path}" for path in OMITTED))
    for path in sorted(set(left.decode("utf-8", "replace").split("\0")) - {""}):
        print(f"::warning::Regenerated file left out of the release proposal: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
