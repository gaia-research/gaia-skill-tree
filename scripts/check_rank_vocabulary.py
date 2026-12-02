#!/usr/bin/env python3
"""
check_rank_vocabulary.py — Yggdrasil II banned-synonym CI guard  (Refs #999)

Scans the canonical content surface for banned rank/taxonomy vocabulary that
was valid under Yggdrasil I but must not appear in new canonical content under
Yggdrasil II (ratified 2026-07-07).

EXIT CODES
  0  — clean (zero hard violations outside the documented allowlist)
  1  — one or more hard violations found in non-allowlisted files

BANNED PATTERNS  (applied to full scan scope — all case-sensitive unless noted)
  \\bTranscendent\\b      — old 5★ rank name; now "Ultimate" (Suite) / "Unique Ultimate" (Unique)
  \\bHardened\\b          — old 4★ rank name; now "Extra" (Suite) / "Unique" (Unique branch)
  \\bFusion\\s+Skill\\b   — type words stand bare; use "Fusion"  (CONTEXT.md §Banned synonyms)
  \\bBasic\\s+Skill\\b    — type words stand bare; use "Basic"   (CONTEXT.md §Banned synonyms)
  \\bExtra skill\\b        — lowercase-s taxonomy form (Yggdrasil I type word); use "Fusion" / type=fusion
                            CONTEXT.md §Banned synonyms; capital-S "Extra Skill" rank phrasing is VALID.
  \\bUltimate skill\\b     — lowercase-s taxonomy form; "Ultimate" is now the 5★ rank name only;
                            CONTEXT.md §Banned synonyms; capital-S "Ultimate Skill" rank phrasing is VALID.
  type\\s*[=:]\\s*extra    — legacy Yggdrasil I taxonomy field value  (CONTEXT.md §Banned synonyms)
  type\\s*[=:]\\s*ultimate — legacy Yggdrasil I taxonomy field value  (CONTEXT.md §Banned synonyms)
  \\bapex\\s+tier\\b       — CASE-INSENSITIVE taxonomy-Ultimate synonym; CONTEXT.md §Banned synonyms:
                            "Ultimate is now the 5★ rank name; Apex is the 6★ Suite rank name.
                            Never use 'apex tier' as a taxonomy synonym."
                            scripts/** hard-excluded; generateBadges.py/generateOgCards.py use
                            it as a legitimate 6★-rank descriptor — confirmed excluded.
                            Stale positive assertions in other guards/tests should be removed.
  \\bfusion\\s+magnitude\\b, \\bcomposition\\s+score\\b, \\bstructure\\s+score\\b
                            — CASE-INSENSITIVE Fusion Score synonyms (Yggdrasil III structural
                            scalar); CONTEXT.md §Banned synonyms: use "Fusion Score" for all
                            three. Added 2026-09-03 to close a gap: these were banned in
                            CONTEXT.md with no enforcing pattern.

DOCS-ONLY BANNED PATTERNS  (root *.md and docs/**/*.md only; added #999 Step 2)
  \\bG7\\b  — internal engineering codename; use "TM Index (2026 Q2)" in public docs
  \\bG8\\b  — internal engineering codename; use "TM Index (2026 Q3)" in public docs
  founder/handovers/** and registry/** are exempt: internal specs where the G-series is primary.

  NOTE: The "Skill" suffix attaches to RANK words only — "Extra Skill", "Unique Skill",
  "Ultimate Skill", "Apex Skill" are all VALID rank phrasings (capital S). TYPE words stand bare:
  "Basic" and "Fusion" (never "Basic Skill" / "Fusion Skill"). Bare "Extra"/"Ultimate"
  as rank names are valid too (word-boundary matching).

ALLOWED (v2 vocabulary — never flagged)
  1★ Awakened · 2★ Named · 3★ Evolved
  Suite: 4★ Extra · 5★ Ultimate · 6★ Apex
  Unique: 4★ Unique · 5★ Unique Ultimate · 6★ Unique Impossible
  Types (field value): basic · fusion
  Rank phrasings with "Skill" suffix: Extra Skill · Ultimate Skill · Apex Skill · Unique Skill

SCAN SCOPE  (content surface only)
  registry/**              — registry data files
  *.md                     — root-level canonical prose docs
  docs/**/*.md             — site docs
  founder/handovers/**/*.md — handover docs

HARD EXCLUSIONS  (never scanned — see inline comments for each)
  scripts/**               — blocked; scripts need #996 CLI branch-awareness first
  docs/assets/**           — generated image/data artifacts; out of scope
  docs/badges/**           — generated badge SVGs; out of scope
  **/*.html                — HTML files; out of scope per task spec
  registry/schema/**       — schema definitions; require coordinated #996 CLI work
  registry/render/**       — generated render artifacts
  registry/real-skills.*   — curated catalog and its rendered views
  registry/similarity.json — generated similarity index

PRE-EXISTING VIOLATIONS (allowlist — warn, do NOT fail CI)
  All files listed in ALLOWLIST_PATHS below are confirmed to contain old
  vocabulary as of 2026-07-14.  They are tracked for cleanup under issue #994.
  The guard REPORTS them but does NOT fail CI on them, so the guard is green
  today while still catching any NEW violations introduced on future PRs.
"""

import re
import sys
import os
import fnmatch
from pathlib import Path

# Force UTF-8 output on Windows so unicode chars in print() don't crash
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ('utf-8', 'utf8'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')  # type: ignore[attr-defined]
if sys.stderr.encoding and sys.stderr.encoding.lower() not in ('utf-8', 'utf8'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')  # type: ignore[attr-defined]

# ---------------------------------------------------------------------------
# Banned patterns (compiled once)
# ---------------------------------------------------------------------------

BANNED_PATTERNS = [
    # Pattern,  human label,  rationale
    (re.compile(r'\bTranscendent\b'),       'Transcendent',    'old 5★ rank name — use Ultimate / Unique Ultimate  (CONTEXT.md §Banned synonyms)'),
    (re.compile(r'\bHardened\b'),           'Hardened',        'old 4★ rank name — use Extra (Suite) / Unique (Unique branch)  (CONTEXT.md §Banned synonyms)'),
    (re.compile(r'\bFusion\s+Skill\b'),     'Fusion Skill',    'type words stand bare — "Skill" suffix is reserved for rank words; use "Fusion"  (CONTEXT.md §Banned synonyms)'),
    (re.compile(r'\bBasic\s+Skill\b'),      'Basic Skill',     'type words stand bare — "Skill" suffix is reserved for rank words; use "Basic"  (CONTEXT.md §Banned synonyms)'),
    # Case-sensitive patterns — lowercase-s taxonomy forms only (#999 Step 1)
    # Capital-S "Extra Skill" / "Ultimate Skill" rank phrasings remain VALID and will NOT match.
    (re.compile(r'\bExtra skill\b'),        'Extra skill',     'taxonomy-sense Yggdrasil I type word (CONTEXT.md §Banned synonyms); use "Fusion" / type=fusion. "Extra Skill" (capital S) rank phrasing is valid.'),
    (re.compile(r'\bUltimate skill\b'),     'Ultimate skill',  'taxonomy-sense Yggdrasil I type word (CONTEXT.md §Banned synonyms); "Ultimate" is the 5★ rank name only; structural role → Fusion. "Ultimate Skill" (capital S) rank phrasing is valid.'),
    (re.compile(r'type\s*[=:]\s*extra'),    'type=extra',      'legacy Yggdrasil I taxonomy field value (CONTEXT.md §Banned synonyms); use type=fusion'),
    (re.compile(r'type\s*[=:]\s*ultimate'), 'type=ultimate',   'legacy Yggdrasil I taxonomy field value (CONTEXT.md §Banned synonyms); use type=fusion'),
    # Case-insensitive pattern (#999 Step 3)
    # CONTEXT.md §Banned synonyms: "apex tier" (as taxonomy-Ultimate synonym) is banned.
    # "Ultimate is now the 5★ rank name; Apex is the 6★ Suite rank name.
    #  Never use 'apex tier' as a taxonomy synonym."
    # scripts/** hard-excluded: generateBadges.py + generateOgCards.py use 'apex tier' as
    # a legitimate 6★-rank descriptor — confirmed excluded via HARD_EXCLUDE_GLOBS.
    (re.compile(r'\bapex\s+tier\b', re.IGNORECASE), 'apex tier', 'taxonomy-Ultimate synonym — CONTEXT.md §Banned synonyms; Ultimate=5★ rank name, Apex=6★ Suite rank name; never use "apex tier" as a taxonomy synonym. scripts/** hard-excluded.'),
    # Fusion Score synonyms (Yggdrasil III structural scalar) — CONTEXT.md §Banned synonyms:
    # "fusion magnitude / composition score / structure score — for the Yggdrasil III
    #  structural scalar; use Fusion Score." Full scope (like Transcendent/Hardened/Fusion
    # Skill above), not docs-only: these are retired/incorrect terms that must never surface
    # anywhere in canonical content, not internal codenames with a legitimate broad internal
    # audience the way G7/G8 are. Case-insensitive: plain-English phrases can appear in any
    # casing in prose.
    (re.compile(r'\bfusion\s+magnitude\b', re.IGNORECASE), 'fusion magnitude', 'retired Yggdrasil II term for structure scored INSIDE Trust Magnitude — CONTEXT.md §Banned synonyms; use "Fusion Score" (the Yggdrasil III structural scalar, never an input to TM).'),
    (re.compile(r'\bcomposition\s+score\b', re.IGNORECASE), 'composition score', 'synonym for the Yggdrasil III structural scalar — CONTEXT.md §Banned synonyms; use "Fusion Score".'),
    (re.compile(r'\bstructure\s+score\b', re.IGNORECASE), 'structure score', 'synonym for the Yggdrasil III structural scalar — CONTEXT.md §Banned synonyms; use "Fusion Score".'),
]

# ---------------------------------------------------------------------------
# Hard exclusions — globs relative to repo root; matching files are NEVER scanned
# ---------------------------------------------------------------------------

HARD_EXCLUDE_GLOBS = [
    # Scripts: require #996 CLI branch-awareness before vocabulary clean-up
    'scripts/**',
    # Generated image / data artifacts
    'docs/assets/**',
    'docs/badges/**',
    # HTML files (*.html at any depth)
    '**/*.html',
    # Schema definitions — coordinated with #996 CLI work
    'registry/schema/**',
    # Generated render artifacts
    'registry/render/**',
    # Generated catalog dumps (root-level)
    'registry/real-skills.*',
    'registry/similarity.json',
]

# ---------------------------------------------------------------------------
# Pre-existing violation allowlist
# Paths (relative to repo root) that are known to contain old vocabulary as of
# the initial guard deploy (2026-07-14).  Tracked for cleanup under #994.
# The guard WARNS on these but does NOT fail CI.
# ---------------------------------------------------------------------------

ALLOWLIST_PATHS = {
    # ── Guard reference doc (documents the banned terms by definition) ─────
    'docs/rank-vocabulary-guard.md',  # This IS the guard ref doc; must name the banned terms
    'docs/guard-topology.md',         # Guard topology reference; names banned terms by definition

    # ── Root canonical docs (pre-Yggdrasil-II prose still in flight) ────────
    'CONTEXT.md',           # Lexicon entries explicitly documenting deprecated terms
    # DESIGN.md — REMOVED from allowlist: cleaned to v2 by #994; guard now enforces it
    'GOVERNANCE.md',        # Old "4★ Hardened" threshold + Ultimate/Extra Skill tier names
    # META.md — REMOVED from allowlist: cleaned to v2 by #994 (PR #1170); guard now enforces it
    'PRODUCT.md',           # Product copy referencing old 6★ "Transcendent ★" label

    # ── Registry data (cannot modify schema/data; tracked under #994) ────────
    'registry/combinations.md',   # 124 "Extra Skill" taxonomy labels in combination rows
    'registry/registry.md',       # Mirror of combinations.md

    # ── docs/** pre-Yggdrasil-II docs ────────────────────────────────────────
    # docs/agent.md — REMOVED from allowlist: cleaned to v2 by #994; guard now enforces it
    'docs/agents/frontend-known-issues.md',                  # Historical "Transcendent ★" ref
    'docs/archive/CONTEXT.2026-05-16.md',                    # Frozen snapshot
    'docs/archive/DESIGN.2026-05-16.md',                     # Frozen snapshot
    'docs/archive/META_AUDIT_HANDOVER.md',                   # Frozen handover
    'docs/archive/PLAN.2026-05-18.md',                       # Frozen plan
    'docs/archive/SPEC.md',                                   # Frozen spec
    'docs/archive/TIMELINE_HANDOVER.md',                     # Frozen handover
    'docs/audits/2026-05-07-openai-named-and-level-iv-plus.md',  # Pre-Yggdrasil-II audit
    'docs/audits/2026-05-17-meta-audit.md',                  # Pre-Yggdrasil-II audit
    'docs/en/DOCS.md',                                        # Legacy taxonomy table
    'docs/en/MEMORY.md',                                      # Historical session memory
    'docs/en/ROUTINE_PROMPT.md',                              # Old-vocabulary prompt
    'docs/examples/example_extra_skill.md',                   # Legacy example doc
    'docs/meta/2026-05-31-starless-skills-update.md',         # Pre-Yggdrasil-II meta post
    'docs/meta/2026-06-curate-chain-starless.md',             # Pre-Yggdrasil-II curate post
    # docs/meta/2026-06-trust-methodology.md — REMOVED from allowlist: cleaned to v2 by #994 (PR #1170)
    'docs/meta/2026-06-17-g7-trust-magnitude-supersession.md',  # G7 supersession post; uses G7 codename + "apex tier" as 6★ descriptor  # #994
    'docs/architecture/benchmark-framework.md',                  # Benchmark RFC; uses G7 codename + "apex tier" as 6★ descriptor  # #994
    'docs/okf/index.md',                                      # OKF index: old tier section headers
    'docs/okf/skills/extra/index.md',                         # OKF "Extra Skills" index
    'docs/okf/skills/ultimate/index.md',                      # OKF "Ultimate Skills" index
    'docs/plans/firecrawl-skills-suite.md',                   # Plan doc pre-Yggdrasil-II
    'docs/superpowers/plans/2026-05-14-hunters-atlas-redesign.md',  # Design plan with old labels

    # ── founder/handovers/** ─────────────────────────────────────────────────
    # AOV/ascension-overdrive design docs (design-v6.1.1-*) were MOVED into
    # founder/handovers/archive/ (commit 552c044e2). They are frozen, archived
    # design docs — exempted via the founder/handovers/archive/ subtree entry in
    # ALLOWLIST_SUBTREES below (a directory prefix survives future renames/moves,
    # unlike the brittle per-file paths this replaces).
    'founder/handovers/YGGDRASIL_II_RATIFICATION_2026-07-07.md',  # Ratification doc references both old and new terms
    'founder/handovers/YGGDRASIL_II_TAXONOMY_AUTHORITY.md',  # Authority doc; names old terms as banned negative examples + bug descriptions
    'founder/handovers/done/TRUST_METHODOLOGY_REPORT.md',         # Historical report
    'founder/handovers/done/G7_TRUST_TAXONOMY_RFC.md',            # G7 RFC; pre-Yggdrasil-II naming ("Ultimate skill") in engineering spec  # #994
    'founder/handovers/done/g7-mattpocock-audit/_workflow_notes.md',   # Historical workflow notes
    'founder/handovers/done/g7-mattpocock-audit/_issue_comment.md',    # Historical issue comment; "apex tier" as 6★ descriptor  # #994
    'founder/handovers/done/g7-mattpocock-audit/_issue_comment_v2.md', # Historical issue comment; names retired "fusion magnitude"  # 2026-09-03 Fusion Score sweep
    'founder/handovers/YGGDRASIL_III_FUSION_SCORE_PLAN.md',        # Fusion Score design doc; names the retired "fusion magnitude" term it replaces  # 2026-09-03 Fusion Score sweep
    'founder/handovers/phase-1.5/issues/I8.md',                   # Historical issue doc

    # ── registry/named/** migration provenance notes (#997 Yggdrasil II migration) ────
    # All contain "type: extra/ultimate → fusion" in evidence.details strings —
    # legitimate provenance records of the taxonomy migration, not actual type=extra fields.
    'registry/named-skills.json',                                       # Generated catalog; migration provenance notes  # #994
    'registry/named/addy-osmani/agent-skills.md',                      # #994
    'registry/named/firecrawl/firecrawl-build-scrape.md',              # #994
    'registry/named/firecrawl/firecrawl-skills.md',                    # #994
    'registry/named/garrytan/garrytan.md',                             # #994
    'registry/named/garrytan/gstack.md',                               # #994
    'registry/named/google-deepmind/alphafold-database-fetch-and-analyze.md',  # #994
    'registry/named/google-deepmind/alphagenome-single-variant-analysis.md',   # #994
    'registry/named/google-deepmind/workflow-skill-creator.md',        # #994
    'registry/named/open-gsd/get-shit-done.md',                        # #994 (renamed from gsd-build/, HOLD-037)
    'registry/named/mattpocock/engineering.md',                        # #994
    'registry/named/mattpocock/productivity.md',                       # #994
    'registry/named/mattpocock/skills.md',                             # #994
    'registry/named/obra/subagent-driven-development.md',              # #994
    'registry/named/obra/superpowers.md',                              # #994
    'registry/named/obra/using-git-worktrees.md',                      # #994
    'registry/named/obra/writing-plans.md',                            # #994
    'registry/named/ruvnet/agentdb.md',                                # #994
    'registry/named/ruvnet/dual-mode.md',                              # #994
    'registry/named/ruvnet/reasoningbank.md',                          # #994
    'registry/named/ruvnet/ruflo-v3.md',                               # #994
    'registry/named/ruvnet/ruflo.md',                                  # #994
    'registry/named/safishamsi/graphify.md',                           # #994
    'registry/named/stanfordnlp/dspy.md',                              # #994
}

# Also allowlist entire docs/archive/ subtree (all are frozen pre-Yggdrasil snapshots)
ALLOWLIST_SUBTREES = [
    'docs/archive/',
    # Frozen archived founder design docs (design-v6.1.1-* moved here in 552c044e2).
    # Directory prefix is move/rename-robust — supersedes the per-file entries that
    # broke when the docs were relocated out of founder/handovers/ into archive/.
    'founder/handovers/archive/',
]

# ---------------------------------------------------------------------------
# Docs-only banned patterns — applied ONLY to root *.md and docs/**/*.md
# (external/public documentation surface).  founder/handovers/** and
# registry/** are EXEMPT: those paths are internal engineering specs where
# the G-series codename is the primary reference.  (#999 Step 2)
# ---------------------------------------------------------------------------

DOCS_ONLY_BANNED_PATTERNS = [
    # Pattern,  human label,  rationale
    (re.compile(r'\bG7\b'), 'G7', 'internal engineering codename (CONTEXT.md §Banned synonyms); use "TM Index (2026 Q2)" in public docs; founder/handovers/** and registry/** are exempt'),
    (re.compile(r'\bG8\b'), 'G8', 'internal engineering codename (CONTEXT.md §Banned synonyms); use "TM Index (2026 Q3)" in public docs; founder/handovers/** and registry/** are exempt'),
]

# Allowlist for docs-only patterns (pre-existing G7/G8 external-doc references).
# These files are exempted ONLY for DOCS_ONLY_BANNED_PATTERNS.  Files already in
# ALLOWLIST_PATHS inherit that exemption automatically (is_allowlisted() returns True)
# and need not be repeated here.  #994
DOCS_ONLY_ALLOWLIST_PATHS = {
    'CHANGELOG.md',           # Release notes reference "G7 Trust Infrastructure" phase name  # #994
    'CONTRIBUTING.md',        # Contribution guide: "Add evidence with G7 dual-axis fields"  # #994
    'DESIGN.md',              # Design doc references the G7 Trust Taxonomy RFC  # #994
    'META.md',                # Evidence-methodology summary references G7 RFC directly  # #994
    'README.md',              # Readme mentions G7 Trust Taxonomy RFC  # #994
    'docs/meta/2026-06-FULL-recap.md',      # G7 retrospective document  # #994
    'docs/meta/JUN_2026_TRUST_REGRADE.md',  # G7 cutover stamp document  # #994
    # Note: docs/meta/2026-06-17-g7-trust-magnitude-supersession.md and
    # docs/architecture/benchmark-framework.md are in the main ALLOWLIST_PATHS
    # (pre-existing G7 + apex-tier references); is_allowlisted() covers them.
}

# ---------------------------------------------------------------------------
# File collection helpers
# ---------------------------------------------------------------------------

def is_hard_excluded(rel_path: str) -> bool:
    """Return True if this path matches any hard-exclude glob."""
    for pattern in HARD_EXCLUDE_GLOBS:
        if fnmatch.fnmatch(rel_path, pattern):
            return True
        # Also check against the path with forward slashes normalised
        if fnmatch.fnmatch(rel_path.replace('\\', '/'), pattern):
            return True
    return False


def is_allowlisted(rel_path: str) -> bool:
    """Return True if this path is in the documented pre-existing allowlist."""
    norm = rel_path.replace('\\', '/')
    if norm in ALLOWLIST_PATHS:
        return True
    for subtree in ALLOWLIST_SUBTREES:
        if norm.startswith(subtree):
            return True
    return False


def is_docs_scope(rel_path: str) -> bool:
    """Return True for root *.md and docs/**/*.md — the external/public doc surface.

    G7/G8 docs-only banned patterns apply only to this scope.  Files in
    founder/handovers/** and registry/** are NOT docs-scope for this check.
    """
    norm = rel_path.replace('\\', '/')
    if norm.endswith('.md') and '/' not in norm:
        return True
    if norm.startswith('docs/') and norm.endswith('.md'):
        return True
    return False


def is_docs_only_allowlisted(rel_path: str) -> bool:
    """Return True if this path is exempt from DOCS_ONLY_BANNED_PATTERNS.

    A file is exempt if it is either in the main ALLOWLIST_PATHS (which covers
    all patterns) or in DOCS_ONLY_ALLOWLIST_PATHS (which covers only
    DOCS_ONLY_BANNED_PATTERNS).  This lets us exempt files like CHANGELOG.md
    from the G7/G8 check without granting them blanket immunity from all guards.
    """
    return is_allowlisted(rel_path) or rel_path.replace('\\', '/') in DOCS_ONLY_ALLOWLIST_PATHS


def collect_files(repo_root: Path):
    """Yield (Path, rel_path_str) for every file in the scan scope."""

    def _yield(pattern_iter):
        for p in pattern_iter:
            if not p.is_file():
                continue
            rel = p.relative_to(repo_root).as_posix()
            if is_hard_excluded(rel):
                continue
            yield p, rel

    # 1. registry/** — all files
    yield from _yield(repo_root.glob('registry/**/*'))

    # 2. *.md at root
    yield from _yield(repo_root.glob('*.md'))

    # 3. docs/**/*.md
    yield from _yield(repo_root.glob('docs/**/*.md'))

    # 4. founder/handovers/**/*.md
    yield from _yield(repo_root.glob('founder/handovers/**/*.md'))


# ---------------------------------------------------------------------------
# Main scan logic
# ---------------------------------------------------------------------------

def scan(repo_root: Path):
    hard_violations: list[tuple[str, int, str, str, str]] = []  # (rel_path, lineno, match, label, rationale)
    soft_violations: list[tuple[str, int, str, str, str]] = []  # same, but in allowlist

    seen_files: set[str] = set()

    for file_path, rel_path in collect_files(repo_root):
        if rel_path in seen_files:
            continue
        seen_files.add(rel_path)

        try:
            text = file_path.read_text(encoding='utf-8', errors='replace')
        except (OSError, PermissionError) as exc:
            print(f'  [SKIP] {rel_path}: {exc}', file=sys.stderr)
            continue

        # Determine which pattern sets apply to this file
        check_docs_only = is_docs_scope(rel_path)

        for lineno, line in enumerate(text.splitlines(), start=1):
            # Full-scope banned patterns (apply to all scanned files)
            for pattern, label, rationale in BANNED_PATTERNS:
                if pattern.search(line):
                    entry = (rel_path, lineno, line.strip()[:120], label, rationale)
                    if is_allowlisted(rel_path):
                        soft_violations.append(entry)
                    else:
                        hard_violations.append(entry)

            # Docs-only banned patterns (G7/G8 — external/public doc surface only)
            if check_docs_only:
                for pattern, label, rationale in DOCS_ONLY_BANNED_PATTERNS:
                    if pattern.search(line):
                        entry = (rel_path, lineno, line.strip()[:120], label, rationale)
                        if is_docs_only_allowlisted(rel_path):
                            soft_violations.append(entry)
                        else:
                            hard_violations.append(entry)

    return hard_violations, soft_violations


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------

def print_violations(violations, *, severity: str):
    for rel_path, lineno, snippet, label, rationale in violations:
        print(f'  [{severity}] {rel_path}:{lineno}  [{label}]  {snippet!r}')
        print(f'           → {rationale}')


def main():
    repo_root = Path(__file__).resolve().parent.parent

    print('=== Yggdrasil II Rank Vocabulary Guard  (Refs #999) ===')
    print(f'Repo root : {repo_root}')
    print(f'Banned    : Transcendent, Hardened, "Basic Skill", "Fusion Skill", "Extra skill", "Ultimate skill", type=extra, type=ultimate, "apex tier" (case-insensitive), "fusion magnitude" / "composition score" / "structure score" (case-insensitive)')
    print(f'Docs-only : G7, G8 (external/public docs only; founder/handovers/** and registry/** exempt)')
    print(f'Allowed   : Extra Skill / Ultimate Skill (capital-S rank phrasings); Extra/Ultimate bare; Basic, Fusion (bare types)')
    print()

    hard, soft = scan(repo_root)

    # ── Allowlisted / pre-existing violations (warn) ─────────────────────────
    if soft:
        # Group by file for readability
        from itertools import groupby
        print(f'-- PRE-EXISTING VIOLATIONS (allowlisted, pending #994 cleanup) --')
        by_file = {}
        for entry in soft:
            by_file.setdefault(entry[0], []).append(entry)
        for path, entries in sorted(by_file.items()):
            print(f'  [WARN] {path}  ({len(entries)} hit(s))')
        print(f'  Total pre-existing: {len(soft)} hit(s) across {len(by_file)} file(s)')
        print()

    # ── Hard violations ───────────────────────────────────────────────────────
    if hard:
        print(f'-- HARD VIOLATIONS (must fix before merging) --')
        print_violations(hard, severity='FAIL')
        print()
        print(f'RESULT: FAIL — {len(hard)} hard violation(s) in {len({h[0] for h in hard})} file(s)')
        return 1

    print(f'RESULT: PASS — 0 hard violations.')
    if soft:
        print(f'         ({len(soft)} pre-existing allowlisted hits in {len({s[0] for s in soft})} file(s) — tracked under #994)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
