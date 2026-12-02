"""Reference-surface updates for `gaia dev rename` (#1456).

Before this module, `gaia dev rename` moved the registry node / named `.md`
file and repointed a short frontmatter list, leaving suite manifests, user
trees, and prose to be patched by hand (PR #1452). Structural JSON edits
below are exact whole-string matches; prose edits are whole-token matches
that skip changelog/history sections; anything left over is printed as a
checklist rather than silently rewritten.
"""

import json
import re
from pathlib import Path

from gaia_cli.timeline import append_skill_tree_event

# Regenerated wholesale by `gaia dev docs` — reported as out of scope, not
# rewritten, since the next docs build overwrites any edit made here.
GENERATEDREFPREFIXES = (
    "docs/graph/", "docs/api/", "docs/og/", "docs/badges/", "docs/u/",
    "docs/tree.md", "registry/gaia.json", "registry/named-skills.json",
)

SCANROOTS = ("registry", "docs", "skill-trees")
SCANEXTRAFILES = ("README.md",)
SCANSKIPDIRS = frozenset(
    {".git", ".gaia", ".venv", "venv", "node_modules", "__pycache__", "generated-output", "graphify-out"}
)

CHANGELOGHEADING = re.compile(r"^#{1,6}\s+.*(changelog|history)", re.IGNORECASE)
MARKDOWNHEADING = re.compile(r"^(#{1,6})\s")

# (globRoot, glob, skipKeys, proseKeys, namedOnly)
JSONSURFACES = (
    ("registry/suites", "**/*.json", frozenset(), (), True),
    ("skill-trees", "*/skill-tree.json", frozenset({"unlockedIn"}), ("details",), False),
)


# A GitHub URL (any depth: owner, repo, blob path, query) is never a Gaia id,
# even when part of it spells one. Named ids routinely mirror the upstream
# owner/repo and generic slugs routinely equal a repo name, so a rename must not
# repoint evidence, install or link URLs at a repository that may not exist (#2592).
# The span covers the whole URL: balanced ( ) and [ ] inside the path, nested
# to any depth and in any mix (e.g. `docs/(v(2))/` or `docs/[v(2)]/`), belong
# to it, while an unbalanced or mismatched closer — the `)` of a markdown link
# `[x](https://github.com/...)` — ends it. A regex cannot express arbitrary
# nesting, so the start is matched here and the end found by `githubUrlEnd`.
GITHUBURLSTART = re.compile(
    r"(?:https?://)?(?:[A-Za-z0-9-]+\.)*(?:github\.com|githubusercontent\.com)/",
    re.IGNORECASE,
)
URLSTOPCHARS = frozenset("<>\"'`")
URLOPENERS = {"(": ")", "[": "]"}
URLCLOSERS = frozenset(URLOPENERS.values())


def githubUrlEnd(text: str, start: int) -> int:
    """Return the end of a GitHub URL whose path begins at `start`.

    Brackets nest on a stack; an unbalanced or mismatched closer stops the
    scan. The span never ends inside an open bracket: it ends at the last
    point where every opener was closed.
    """
    expected: list[str] = []
    end = start
    for index in range(start, len(text)):
        char = text[index]
        if char.isspace() or char in URLSTOPCHARS:
            break
        if char in URLOPENERS:
            expected.append(URLOPENERS[char])
        elif char in URLCLOSERS:
            if not expected or expected[-1] != char:
                break
            expected.pop()
        if not expected:
            end = index + 1
    return end


def githubUrlSpans(text: str):
    """Yield `(start, end)` for every GitHub URL span in `text`, in order."""
    position = 0
    while True:
        match = GITHUBURLSTART.search(text, position)
        if match is None:
            return
        end = githubUrlEnd(text, match.end())
        yield match.start(), end
        position = end


def idPattern(skillId: str) -> re.Pattern:
    """Whole-token matcher: `skill-old` must not match `skill-older`.

    Callers go through :func:`replaceIdRefs` / :func:`countIdRefs`, which skip
    GitHub URL spans entirely.
    """
    return re.compile(r"(?<![A-Za-z0-9_-])" + re.escape(skillId) + r"(?![A-Za-z0-9_-])")


def replaceIdRefs(text: str, oldId: str, newId: str, pattern: re.Pattern | None = None) -> tuple[str, int]:
    """Replace whole-token `oldId` references outside GitHub URL spans. Returns `(text, count)`."""
    pattern = pattern or idPattern(oldId)
    out, count, last = [], 0, 0
    for start, end in githubUrlSpans(text):
        segment, hits = pattern.subn(newId, text[last:start])
        out.extend((segment, text[start:end]))
        count += hits
        last = end
    segment, hits = pattern.subn(newId, text[last:])
    out.append(segment)
    return "".join(out), count + hits


def countIdRefs(text: str, oldId: str, pattern: re.Pattern | None = None) -> int:
    return replaceIdRefs(text, oldId, oldId, pattern)[1]


def replaceRefsDeep(node, oldId: str, newId: str, *, skipKeys=frozenset(), proseKeys=()):
    """Walk a JSON tree replacing references to `oldId`. Exact whole-string
    equality everywhere, except dict values under a key in `proseKeys` (a
    token-bounded substring replace instead — absorbs the old
    `rewriteTimelineDetails` helper) and keys in `skipKeys` (left untouched,
    e.g. `unlockedIn`, an owner/repo string that could equal a named id).
    Returns `(node, changed)`.
    """
    if isinstance(node, str):
        return (newId, True) if node == oldId else (node, False)
    if isinstance(node, list):
        changed = False
        out = []
        for item in node:
            value, itemChanged = replaceRefsDeep(item, oldId, newId, skipKeys=skipKeys, proseKeys=proseKeys)
            out.append(value)
            changed = changed or itemChanged
        return out, changed
    if isinstance(node, dict):
        changed = False
        out = {}
        pattern = None
        for key, value in node.items():
            if key in skipKeys:
                out[key] = value
            elif key in proseKeys and isinstance(value, str):
                pattern = pattern or idPattern(oldId)
                rewritten, _hits = replaceIdRefs(value, oldId, newId, pattern)
                out[key] = rewritten
                changed = changed or (rewritten != value)
            else:
                out[key], valueChanged = replaceRefsDeep(value, oldId, newId, skipKeys=skipKeys, proseKeys=proseKeys)
                changed = changed or valueChanged
        return out, changed
    return node, False


def rewriteProseRefs(text: str, oldId: str, newId: str):
    """Rewrite whole-token `oldId` references in markdown prose. Returns
    `(text, rewritten, changelogHits)` — changelog/history sections are left
    alone (they record what the skill was called at the time) and their hit
    count is disclosed rather than hidden.
    """
    pattern = idPattern(oldId)
    out, rewritten, changelogHits = [], 0, 0
    inChangelog, changelogDepth = False, 0

    for line in text.split("\n"):
        heading = MARKDOWNHEADING.match(line)
        if heading:
            depth = len(heading.group(1))
            if CHANGELOGHEADING.match(line):
                inChangelog, changelogDepth = True, depth
            elif inChangelog and depth <= changelogDepth:
                inChangelog = False
        hits = countIdRefs(line, oldId, pattern)
        if hits and inChangelog:
            changelogHits += hits
            out.append(line)
        elif hits:
            out.append(replaceIdRefs(line, oldId, newId, pattern)[0])
            rewritten += hits
        else:
            out.append(line)

    return "\n".join(out), rewritten, changelogHits


def rewriteJsonSurfaces(registryPath, oldId: str, newId: str) -> list[str]:
    """Repoint suite manifests and user trees, driven by `JSONSURFACES`.

    `registry/suites` only runs for named-skill renames (`"/" in oldId`) —
    a bare generic slug can collide with a suite manifest's own bare `id`.
    `skill-trees` logs a `rename` timeline event on every tree it touches —
    the point of the sibling schema PR that legalizes the action.
    """
    messages: list[str] = []
    rootPath = Path(registryPath)

    for globRoot, glob, skipKeys, proseKeys, namedOnly in JSONSURFACES:
        if namedOnly and "/" not in oldId:
            continue
        base = rootPath / globRoot
        if not base.exists():
            continue

        for path in sorted(base.glob(glob)):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            updated, changed = replaceRefsDeep(data, oldId, newId, skipKeys=skipKeys, proseKeys=proseKeys)
            if not changed:
                continue

            path.write_text(json.dumps(updated, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            messages.append(f"Updated references in {path}")

            if globRoot == "skill-trees":
                username = path.parent.name
                append_skill_tree_event(
                    username, newId, "rename", f"Renamed from {oldId} to {newId}", registry_path=registryPath,
                )
                messages.append(f"Logged rename timeline event for {username}")

    # Support pieces follow the skill they support (HOLD-047); formerNamedId is history.
    from gaia_cli.support import repointSupportTargets
    messages.extend(repointSupportTargets(registryPath, oldId, newId))
    return messages


def isGeneratedRefPath(relPath: str) -> bool:
    """True when a path is regenerated by `gaia dev docs`, not hand-edited."""
    normalized = relPath.replace("\\", "/")
    return normalized.endswith("skill-tree.md") or any(
        normalized.startswith(prefix) for prefix in GENERATEDREFPREFIXES
    )


def reportStaleRefs(registryPath, oldId: str, newId: str, *, limit: int = 40) -> int:
    """Print the post-rename stale-reference checklist. Never fatal; returns
    the hit count so callers/tests can assert on it.
    """
    rootPath = Path(registryPath)
    pattern = idPattern(oldId)
    hits: list[tuple[str, int, str]] = []
    generatedSkipped = 0

    candidates: list[Path] = []
    for name in SCANROOTS:
        root = rootPath / name
        if root.exists():
            candidates.extend(p for p in sorted(root.rglob("*")) if p.is_file())
    for name in SCANEXTRAFILES:
        extra = rootPath / name
        if extra.is_file():
            candidates.append(extra)

    for path in candidates:
        if any(part in SCANSKIPDIRS for part in path.parts):
            continue
        rel = str(path.relative_to(rootPath)).replace("\\", "/")
        if isGeneratedRefPath(rel):
            generatedSkipped += 1
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if oldId not in text:
            continue
        for lineNumber, line in enumerate(text.split("\n"), 1):
            if countIdRefs(line, oldId, pattern):
                hits.append((rel, lineNumber, line.strip()))

    print(f"\nStale-reference report for '{oldId}' (now '{newId}'):")
    if not hits:
        print("  clean — no remaining references in registry/, docs/, skill-trees/, README.md")
    else:
        byFile = len({rel for rel, _lineNumber, _line in hits})
        print(f"  {len(hits)} remaining reference(s) in {byFile} file(s) — review each; the rename did not rewrite these:")
        for rel, lineNumber, line in hits[:limit]:
            snippet = line if len(line) <= 110 else line[:107] + "..."
            print(f"  [ ] {rel}:{lineNumber}: {snippet}")
        if len(hits) > limit:
            print(f"  ... and {len(hits) - limit} more (showing first {limit})")
    if generatedSkipped:
        print(
            f"  Out of scope (regenerated, not hand-edited): {generatedSkipped} generated artifact(s) under "
            + ", ".join(GENERATEDREFPREFIXES[:4])
            + ", ... — run `gaia dev docs` to refresh them."
        )
    return len(hits)
