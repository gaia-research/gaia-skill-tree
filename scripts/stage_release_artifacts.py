#!/usr/bin/env python3
"""Stage deterministic documentation outputs after the local release bump.

The release CLI has already committed the manifests and version-only surfaces.
Leave rolling/decorative data, badge assets and everything else out of the
proposal. In particular, keep the committed OKF Markdown and its dependent
index together; the index's hard check reads the committed Markdown.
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

# JSON-LD, Atlas prerender and cache-busting also update existing pages. New
# HTML is only allowed at the profile outputs listed above.
TRACKED_HTML = (
    ":(glob)docs/**/*.html",
    ":(exclude)docs/badges",
    ":(exclude)docs/experiments",
    ":(exclude)docs/og",
    ":(exclude)docs/reports/DRAFT",
    ":(exclude)docs/samples",
)


def git(*args: str, **kwargs) -> bytes:
    return subprocess.run(["git", *args], stdout=subprocess.PIPE, check=True, **kwargs).stdout


def main() -> int:
    if git("diff", "--cached", "--name-only", "-z"):
        print("::error::Refusing release staging with pre-existing staged changes.", file=sys.stderr)
        return 1
    paths = git("ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *ARTIFACTS)
    paths += git("ls-files", "-z", "--cached", "--", *TRACKED_HTML)
    if paths:
        git("--literal-pathspecs", "add", "-A", "--pathspec-from-file=-", "--pathspec-file-nul", input=paths)
    return 0


if __name__ == "__main__":
    sys.exit(main())
