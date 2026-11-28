"""
scripts.upstream_watcher.trace_classify: the matching pattern of the upstream trace ledger (F9). Pure: no I/O.

Every named skill gets one row. The row's class is decided in a fixed precedence, and removal is concluded only
after every identity and rename probe is negative (lesson a of the November closeout, where a rename was frozen
as a removal):

    repo identity (G1) -> ref (G1/G2) -> path present at HEAD (G2)
     -> history chain: renamed or moved, up to 5 hops (G3)
     -> same-commit add with the same name (G3+G4)
     -> explicit replacement wording (T1, positive and non-negated)
     -> same-owner cross-repo match (T2+G2+G4)
     -> removal (G3) -> unexplained absence (probe clock)

Evidence kinds: G1 repo identity, G2 tree fact, G3 file history, G4 frontmatter name, T1 text, T2 search,
A1 advisory. Only G1 to G4 can make a verdict ``proven``.

The runner (``trace.py``) gathers a :class:`RepoObservation` and a :class:`PathHistory` per subject through a
transport; this module only reads them. It never proposes a rank, level, Trust Magnitude, Origin or evidence
change, and it never proposes anything for a frozen skill.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from typing import Any, Iterable

from scripts.lib.frontmatter import split_frontmatter
from scripts.upstream_watcher.name_drift import sanitize_name
from scripts.upstream_watcher.prechecks import normalize_blob, registry_state

# --------------------------------------------------------------------------------------------------------------
# Vocabulary
# --------------------------------------------------------------------------------------------------------------

CLASS_CODES = {
    "ok": "C0",
    "content-changed": "C1",
    "path-moved": "C2",
    "skill-renamed": "C3",
    "repo-transferred": "C4",
    "cross-repo-move": "C5",
    "removed-replaced": "C6",
    "removed": "C7",
    "repo-archived": "C8",
    "new-upstream-component": "C9",
    "link-too-broad": "C10",
    "name-mismatch-static": "C11",
    "untracked": "C12",
    "ref-missing": "C13",
    "repo-unreachable": "C14",
    "path-vanished-unexplained": "C14",
    "stale-pin": "C0",
    "unobserved": "--",
}

AUTO = "auto-propose"
HOLD = "hold"
INFO = "info"

TIER_SCORES = {"proven": 0.97, "strong": 0.88, "candidate": 0.7, "weak": 0.4, "fact": 1.0}

# Classes whose relink may be auto-proposed when proven (§4 of the design).
AUTO_CLASSES = frozenset({"path-moved", "skill-renamed", "repo-transferred", "link-too-broad"})
HOLD_CLASSES = frozenset({
    "cross-repo-move", "removed-replaced", "removed", "new-upstream-component", "ref-missing",
})
INFO_CLASSES = frozenset({
    "ok", "content-changed", "repo-archived", "name-mismatch-static", "untracked", "stale-pin", "unobserved",
})

# The one verb a plan may carry (lesson: no rank, TM, Origin or evidence change ever rides the trace).
ALLOWED_PLAN_ARGV_PREFIX = ("gaia", "dev", "update-named")
ALLOWED_PLAN_FLAG = "--github-link"

TRAP_SEGMENTS = frozenset({
    "test", "tests", "fixtures", "__fixtures__", "examples", "example", "vendor", "node_modules",
    "in-progress", "deprecated", "archive", "archived", "experimental",
})
RETIRED_SEGMENTS = frozenset({"deprecated", "archive", "archived", "in-progress", "experimental"})

SUCCESSION_RE = re.compile(
    r"(→|->|=>|\breplaced (?:by|with)\b|\babsorbed (?:by|into)\b|\bsuperseded by\b|\bmerged into\b|"
    r"\brenamed to\b|\bmoved to\b|\buse\b(?=[^.;]*\binstead\b))",
    re.IGNORECASE,
)
NEGATION_RE = re.compile(
    r"\bnothing replaces\b|\bno replacement\b|\bnot replaced\b|\bwithout (?:a )?replacement\b|"
    r"\bno successor\b|\bno longer needed\b|\bnothing (?:else )?(?:takes|took) (?:its|their) place\b|"
    r"\bnever (?:\w+ )?replaced\b|\bnot (?:\w+ )?replaced\b",
    re.IGNORECASE,
)
# Any negator word between the old name and the first target voids the claim ("was never replaced by",
# "was not actually replaced by", "is no longer moved to"). False negatives are preferred over false positives.
NEGATOR_RE = re.compile(
    r"\b(?:not|never|no|nothing|none|nobody|neither|nor|without|cannot)\b|n't\b|\bno longer\b",
    re.IGNORECASE,
)
TARGET_RE = re.compile(r"`/?([a-z0-9][a-z0-9._-]*)`|\*\*/?([a-z0-9][a-z0-9._-]*)\*\*|(?<![\w/])/([a-z0-9][a-z0-9-]*)\b")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z*`\[])")
NAME_LINE_RE = re.compile(r"^\s*name:\s*['\"]?([^'\"\n#]+?)['\"]?\s*$", re.MULTILINE)
LINK_RE = re.compile(r"^https?://(?:www\.)?github\.com/([^/\s]+)/([^/\s#?]+?)(?:\.git)?(?:/(blob|tree)/([^/\s]+)(?:/(.*?))?)?/?$")


# --------------------------------------------------------------------------------------------------------------
# Inputs
# --------------------------------------------------------------------------------------------------------------


def parseLink(url: str | None) -> dict | None:
    """Split a GitHub link into owner, repo, ref and path. ``path`` is "" for a repo root or a bare ref."""
    if not isinstance(url, str):
        return None
    match = LINK_RE.match(url.strip())
    if not match:
        return None
    owner, repo, _kind, ref, path = match.groups()
    return {"owner": owner, "repo": repo, "ref": ref, "path": (path or "").strip("/")}


def skillFile(path: str) -> str | None:
    """The file a link points at: the path itself when it names a file, else ``<dir>/SKILL.md``. None for a root."""
    if not path:
        return None
    last = path.rsplit("/", 1)[-1]
    return path if "." in last else f"{path}/SKILL.md"


def blobUrl(fullName: str, ref: str, path: str) -> str:
    return f"https://github.com/{fullName}/blob/{ref}/{path}"


def frontmatterName(text: str | None) -> str | None:
    """The ``name:`` of a SKILL.md frontmatter (G4), or None."""
    if not text:
        return None
    _, raw, _ = split_frontmatter(text)
    if not raw:
        return None
    match = NAME_LINE_RE.search(raw)
    return match.group(1).strip() if match else None


def sameName(left: str | None, right: str | None) -> bool:
    return bool(left) and bool(right) and sanitize_name(left) == sanitize_name(right)


def is_trap_path(path: str) -> bool:
    """True for a path a candidate must never come from: tests, fixtures, examples, vendored or retired buckets."""
    return any(segment.lower() in TRAP_SEGMENTS for segment in (path or "").split("/")[:-1])


def isRetiredPath(path: str) -> bool:
    return any(segment.lower() in RETIRED_SEGMENTS for segment in (path or "").split("/")[:-1])


def skillDirName(path: str) -> str:
    """``skills/engineering/tdd/SKILL.md`` -> ``tdd``; a bare ``SKILL.md`` -> ""."""
    parts = (path or "").split("/")
    return parts[-2] if len(parts) >= 2 else ""


@dataclass(frozen=True)
class TraceSubject:
    """One named skill, as the trace sees it (a registry frontmatter subset plus the frozen definition)."""

    skillId: str
    level: str | None = None
    frozen: bool = False
    suiteRole: str = "standalone"
    suiteComponents: tuple[str, ...] = ()
    suiteRef: str | None = None
    installable: Any = None
    linkUrl: str | None = None
    upstreamRepo: str | None = None
    sharedWith: tuple[str, ...] = ()
    description: str = ""

    @property
    def slug(self) -> str:
        return self.skillId.split("/", 1)[-1]

    @property
    def contributor(self) -> str:
        return self.skillId.split("/", 1)[0]

    @property
    def link(self) -> dict | None:
        return parseLink(self.linkUrl)

    @property
    def isSuite(self) -> bool:
        return bool(self.suiteComponents)


def buildSubjects(metas: Iterable[dict], frozen: set[str]) -> list[TraceSubject]:
    """Make one :class:`TraceSubject` per registry record. ``frozen`` must come from ``gaia_cli.frozen.frozenIds``.

    ``installable: false`` is never read as frozen (the November stand-in over-counted six registry-only skills).
    """
    records = [m for m in metas if isinstance(m, dict) and isinstance(m.get("id"), str) and m.get("id")]
    componentOf: set[str] = set()
    for meta in records:
        for component in meta.get("suiteComponents") or []:
            if isinstance(component, str):
                componentOf.add(component)
    byPath: dict[str, list[str]] = {}
    for meta in records:
        url = (meta.get("links") or {}).get("github") if isinstance(meta.get("links"), dict) else None
        parsed = parseLink(url)
        if parsed and parsed["path"]:
            byPath.setdefault(normalize_blob(url, ignore_ref=True), []).append(meta["id"])
    subjects = []
    for meta in sorted(records, key=lambda m: m["id"]):
        links = meta.get("links") if isinstance(meta.get("links"), dict) else {}
        url = links.get("github") if isinstance(links.get("github"), str) else None
        components = tuple(c for c in meta.get("suiteComponents") or [] if isinstance(c, str))
        if components:
            role = "sub-suite" if meta.get("suiteRef") or meta["id"] in componentOf else "capstone"
        elif meta.get("suiteRef") or meta["id"] in componentOf:
            role = "component"
        else:
            role = "standalone"
        parsed = parseLink(url)
        shared: tuple[str, ...] = ()
        if parsed and parsed["path"]:
            shared = tuple(sorted(i for i in byPath.get(normalize_blob(url, ignore_ref=True), []) if i != meta["id"]))
        upstream = meta.get("upstream") if isinstance(meta.get("upstream"), dict) else {}
        subjects.append(TraceSubject(
            skillId=meta["id"],
            level=meta.get("level") if isinstance(meta.get("level"), str) else None,
            frozen=meta["id"] in frozen,
            suiteRole=role,
            suiteComponents=components,
            suiteRef=meta.get("suiteRef") if isinstance(meta.get("suiteRef"), str) else None,
            installable=meta.get("installable"),
            linkUrl=url,
            upstreamRepo=upstream.get("repo") if isinstance(upstream.get("repo"), str) else None,
            sharedWith=shared,
            description=str(meta.get("description") or "")[:400],
        ))
    return subjects


@dataclass
class RepoObservation:
    """What one repository read returned. ``status``: ok, notfound, permanent, unknown or budget."""

    owner: str
    repo: str
    status: str = "ok"
    detail: str = ""
    info: dict | None = None
    trees: dict[str, Any] = field(default_factory=dict)  # ref -> TreeListing-like (entries, truncated)
    treeStatus: dict[str, str] = field(default_factory=dict)  # ref -> ok, notfound, unknown
    names: dict[str, str | None] = field(default_factory=dict)  # blob sha -> G4 name
    contents: dict[str, str] = field(default_factory=dict)  # "ref:path" -> blob sha, or "" for a checked absence

    @property
    def fullName(self) -> str:
        return (self.info or {}).get("full_name") or f"{self.owner}/{self.repo}"

    @property
    def defaultBranch(self) -> str | None:
        return (self.info or {}).get("default_branch")

    def pathSha(self, ref: str, path: str) -> str | None | bool:
        """The blob SHA of ``path`` at ``ref``; False when proven absent; None when it could not be read."""
        if self.treeStatus.get(ref) != "ok":
            return None
        tree = self.trees.get(ref)
        entries = getattr(tree, "entries", None) or {}
        if path in entries:
            return entries[path]
        key = f"{ref}:{path}"
        if key in self.contents:
            return self.contents[key] or False
        if getattr(tree, "truncated", False):
            return None
        return False

    def skillPaths(self, ref: str) -> list[str]:
        tree = self.trees.get(ref)
        entries = getattr(tree, "entries", None) or {}
        return sorted(p for p in entries if p == "SKILL.md" or p.endswith("/SKILL.md"))


@dataclass
class PathHistory:
    """The G3 reads gathered for one subject.

    ``hops``: ``[{"path": <path the commit list was read for>, "commit": <commit detail>}]`` newest first per hop.
    ``nameCommits``: commit details for a present path whose name differs from the slug (rename-in-place check).
    ``addedNames``: G4 names of SKILL.md files added in the removal commit.
    ``crossRepo``: verified same-owner candidates (``fullName``, ``path``, ``name``, ``owner``, ``fork``, ``id``).
    ``searchHits``: raw owner-scoped code-search hits (``repo``, ``path``), before trap filtering.
    ``moveNames``: G4 names of every other non-trap HEAD ``SKILL.md`` (the C7 pre-check for a split move).
    ``moveStatus`` / ``searchStatus``: ``ok`` only when every name was read / the search ran and every matching
    hit was read; ``unknown`` otherwise (``skipped`` for a search a move or replacement made unnecessary).
    """

    path: str = ""
    status: str = "none"  # none, ok, empty, unknown
    hops: list[dict] = field(default_factory=list)
    nameStatus: str = "none"
    nameCommits: list[dict] = field(default_factory=list)
    addedNames: dict[str, str | None] = field(default_factory=dict)
    crossRepo: list[dict] = field(default_factory=list)
    searchHits: list[dict] = field(default_factory=list)
    candidateNames: dict[str, str | None] = field(default_factory=dict)  # same-repo HEAD candidates: path -> name
    moveNames: dict[str, str | None] = field(default_factory=dict)
    moveStatus: str = "none"  # none, ok, unknown
    searchStatus: str = "none"  # none, ok, unknown, skipped


# --------------------------------------------------------------------------------------------------------------
# History helpers (shared with the runner so gathering and judging follow one rule)
# --------------------------------------------------------------------------------------------------------------


def nextHop(commit: dict, path: str) -> dict:
    """What ``commit`` did to ``path``: renamed (G3 proof), folder-moved (inferred), removed, or touched."""
    files = [f for f in (commit or {}).get("files") or [] if isinstance(f, dict)]
    for entry in files:
        if entry.get("previous_filename") == path and entry.get("status") == "renamed":
            return {"kind": "renamed", "newPath": entry.get("filename"), "entry": entry}
    for entry in files:
        if entry.get("filename") == path and entry.get("status") == "removed":
            folder = path.rsplit("/", 1)[0] if "/" in path else ""
            moved = [
                f for f in files
                if folder and f.get("status") == "renamed" and (f.get("previous_filename") or "").startswith(folder + "/")
            ]
            if moved:
                newFolder = rebaseFolder(moved[0], folder)
                if newFolder:
                    return {"kind": "folder-moved", "newPath": f"{newFolder}/{path.rsplit('/', 1)[1]}", "entry": entry}
            return {"kind": "removed", "newPath": None, "entry": entry}
    if not any(f.get("filename") == path or f.get("previous_filename") == path for f in files):
        # The newest commit that touched a path now absent at HEAD must have removed or moved it, but GitHub
        # omitted the file list (a very large diff). A removal is inferred, never proven.
        return {"kind": "removed", "newPath": None, "entry": None, "inferred": True}
    return {"kind": "touched", "newPath": None, "entry": None}


def rebaseFolder(movedEntry: dict, folder: str) -> str | None:
    """The new folder of ``folder`` given one sibling file's rename (prefix substitution)."""
    previous = movedEntry.get("previous_filename") or ""
    current = movedEntry.get("filename") or ""
    suffix = previous[len(folder):]
    if suffix and current.endswith(suffix):
        return current[: len(current) - len(suffix)]
    return None


def follow_renames(history: PathHistory, path: str, hops: int = 5) -> dict:
    """Walk the gathered hops from ``path``. Returns the final path, the chain and how it ended.

    ``end``: ``moved`` (a rename chain ended on a path), ``removed`` (the last hop removed the file), ``empty`` (no
    commit ever touched the path) or ``unexplained`` (the last commit neither renamed nor removed it).
    ``inferred`` is True when any hop was a folder move without a file-level rename (drops the tier to strong).
    """
    chain: list[dict] = []
    current = path
    inferred = False
    removal = None
    byPath = {hop.get("path"): hop for hop in history.hops}
    if not history.hops:
        return {"finalPath": None, "chain": chain, "end": "empty", "inferred": False, "removalCommit": None}
    for _ in range(hops):
        hop = byPath.get(current)
        if hop is None:
            break
        commit = hop.get("commit") or {}
        step = nextHop(commit, current)
        sha = commit.get("sha", "")
        if step["kind"] in ("renamed", "folder-moved"):
            inferred = inferred or step["kind"] == "folder-moved"
            chain.append({"sha": sha, "from": current, "to": step["newPath"], "kind": step["kind"]})
            current = step["newPath"]
            continue
        if step["kind"] == "removed":
            removal = commit
            inferred = inferred or bool(step.get("inferred"))
            chain.append({"sha": sha, "from": current, "to": None, "kind": "removed-inferred" if step.get("inferred") else "removed"})
            return {"finalPath": None, "chain": chain, "end": "removed", "inferred": inferred, "removalCommit": removal}
        chain.append({"sha": sha, "from": current, "to": None, "kind": "touched"})
        return {"finalPath": current if len(chain) > 1 else None, "chain": chain,
                "end": "moved" if len(chain) > 1 else "unexplained", "inferred": inferred, "removalCommit": None}
    moved = any(link["kind"] in ("renamed", "folder-moved") for link in chain)
    return {"finalPath": current if moved else None, "chain": chain, "end": "moved" if moved else "unexplained",
            "inferred": inferred, "removalCommit": None}


def nameChange(commits: list[dict], path: str, slug: str) -> dict | None:
    """The commit whose patch changed ``name:`` of ``path`` away from the slug (C3 second route), or None."""
    for commit in commits:
        for entry in commit.get("files") or []:
            if not isinstance(entry, dict) or entry.get("filename") != path:
                continue
            patch = entry.get("patch") or ""
            removed = re.findall(r"^-\s*name:\s*['\"]?([^'\"\n]+?)['\"]?\s*$", patch, re.MULTILINE)
            added = re.findall(r"^\+\s*name:\s*['\"]?([^'\"\n]+?)['\"]?\s*$", patch, re.MULTILINE)
            if removed and added and any(sameName(old, slug) for old in removed) and not any(sameName(new, slug) for new in added):
                return {"sha": commit.get("sha", ""), "oldName": removed[0], "newName": added[0]}
    return None


def changesetLines(commit: dict) -> list[str]:
    """The commit message lines plus every line of an added or modified ``.changeset/*.md`` patch (T1)."""
    lines = [line for line in ((commit or {}).get("commit") or {}).get("message", "").splitlines()]
    for entry in (commit or {}).get("files") or []:
        if not isinstance(entry, dict):
            continue
        name = entry.get("filename") or ""
        if name.startswith(".changeset/") and name.endswith(".md") and entry.get("status") in ("added", "modified"):
            for line in (entry.get("patch") or "").splitlines():
                if line.startswith("+") and not line.startswith("+++"):
                    lines.append(line[1:])
    return lines


def mentionsSlug(text: str, slug: str) -> re.Match | None:
    return re.search(r"(?<![a-z0-9-])" + re.escape(slug) + r"(?![a-z0-9-])", text, re.IGNORECASE)


def succession_claims(lines: Iterable[str], slug: str) -> list[dict]:
    """Positive succession claims for ``slug`` (T1). A claim needs, in one sentence:

    the slug, then a succession phrase after it, then the target after the phrase. A negation anywhere in that
    sentence (``nothing replaces``, ``no replacement``, ``not replaced``, ``never replaced``, ``without
    replacement``, ``no successor``, ``no longer needed``) drops the claim, and so does any negator word (``not``,
    ``never``, ``no``, ``no longer``, ``nothing``, ``without``, ``n't``) between the slug and the first target
    ("was not actually replaced by"). A slug named only before the phrase, or only after a negation, is never a
    target (``daa01d8aa`` names ``ask-matt`` after "nothing replaces it"). False negatives are preferred.
    """
    claims: list[dict] = []
    for line in lines:
        for sentence in SENTENCE_SPLIT_RE.split(line or ""):
            hit = mentionsSlug(sentence, slug)
            if not hit:
                continue
            rest = sentence[hit.end():]
            phrase = SUCCESSION_RE.search(rest)
            if NEGATION_RE.search(sentence):
                claims.append({"line": line.strip(), "targets": [], "negated": True, "phrase": None})
                continue
            if not phrase:
                continue
            after = rest[phrase.end():]
            targets: list[str] = []
            firstTarget = None
            for match in TARGET_RE.finditer(after):
                token = next(group for group in match.groups() if group)
                token = token.strip("/").lower()
                if token and token != slug.lower() and token not in targets:
                    targets.append(token)
                    firstTarget = match.start() if firstTarget is None else firstTarget
            if targets and NEGATOR_RE.search(rest[: phrase.end() + firstTarget]):
                claims.append({"line": line.strip(), "targets": [], "negated": True, "phrase": phrase.group(1)})
                continue
            if targets:
                claims.append({"line": line.strip(), "targets": targets, "negated": False, "phrase": phrase.group(1)})
    return claims


def derive_component_root(component_paths: Iterable[str]) -> str:
    """The deepest common parent of the components' skill directories, skipping retired and trap paths.

    ``skills/engineering/tdd/SKILL.md`` and ``skills/engineering/triage/SKILL.md`` -> ``skills/engineering``.
    """
    parents = []
    for path in component_paths:
        if not path or is_trap_path(path):
            continue
        parts = path.split("/")
        if parts[-1].endswith(".md"):
            parts = parts[:-1]
        if len(parts) < 2:
            continue
        parents.append(parts[:-1])
    if not parents:
        return ""
    common = parents[0]
    for other in parents[1:]:
        size = 0
        while size < min(len(common), len(other)) and common[size] == other[size]:
            size += 1
        common = common[:size]
    return "/".join(common)


def new_components(
    skillPaths: Iterable[str],
    root: str,
    registryIndex: dict,
    *,
    contributor: str,
    componentSlugs: Iterable[str],
    fullName: str,
    ref: str,
    deeperRoots: Iterable[str] = (),
) -> dict:
    """C9: SKILL.md folders under ``root`` that match no component and no registry record.

    Returns ``{"candidates": [...], "suppressed": [...]}``. Trap and retired buckets (``in-progress/``,
    ``deprecated/``, fixtures) are never candidates. A slug already registered (``prechecks.registry_state`` gives
    ``present`` or ``alias-suspect``) or a path any record already links is suppressed, not proposed.
    """
    known = {sanitize_name(c.split("/", 1)[-1]) for c in componentSlugs}
    linked = {v["links"] for v in (registryIndex.get("byId") or {}).values() if v.get("links")}
    prefix = f"{root}/" if root else ""
    deeper = [d for d in deeperRoots if d and d != root and d.startswith(prefix)]
    candidates, suppressed = [], []
    for path in sorted(skillPaths):
        if not path.startswith(prefix) or path == f"{prefix}SKILL.md":
            continue
        if any(path.startswith(d + "/") for d in deeper):
            continue
        slug = skillDirName(path)
        if not slug:
            continue
        url = blobUrl(fullName, ref, path)
        if is_trap_path(path):
            suppressed.append({"slug": slug, "path": path, "reason": "trap-path"})
            continue
        if sanitize_name(slug) in known:
            continue
        if normalize_blob(url, ignore_ref=True) in linked:
            suppressed.append({"slug": slug, "path": path, "reason": "registry-linked"})
            continue
        state = registry_state({"suggestedId": f"{contributor}/{slug}", "slug": slug, "evidenceUrl": url}, registryIndex)
        if state != "absent":
            suppressed.append({"slug": slug, "path": path, "reason": f"registry-{state}"})
            continue
        candidates.append({"slug": slug, "path": path, "url": url, "suggestedId": f"{contributor}/{slug}"})
    return {"candidates": candidates, "suppressed": suppressed}


# --------------------------------------------------------------------------------------------------------------
# Classification
# --------------------------------------------------------------------------------------------------------------


def evidence(kind: str, detail: str, url: str | None = None, sha: str | None = None) -> dict:
    return {"kind": kind, "url": url, "sha": sha, "detail": detail}


def baseRow(subject: TraceSubject, now: str) -> dict:
    link = subject.link
    return {
        "skillId": subject.skillId,
        "kind": "named-skill",
        "level": subject.level,
        "frozen": subject.frozen,
        "suiteRole": subject.suiteRole,
        "link": {"url": subject.linkUrl, **(link or {"owner": None, "repo": None, "ref": None, "path": None})},
        "repo": None,
        "observed": {"path": None, "blobSha": None, "upstreamName": None},
        "class": "unobserved",
        "classCode": CLASS_CODES["unobserved"],
        "confidence": 0.0,
        "tier": "weak",
        "flags": [],
        "evidence": [],
        "trapsChecked": [],
        "trapsFired": [],
        "candidates": [],
        "probe": None,
        "autonomy": INFO,
        "proposal": None,
        "heldSuggestions": [],
        "advisory": None,
        "handoff": None,
        "lineage": None,
        "frozenConflict": False,
        "attributionNote": None,
        "firstObservedAt": now,
        "lastObservedAt": now,
        "rowDigest": None,
    }


def setClass(row: dict, name: str, tier: str, confidence: float | None = None) -> dict:
    row["class"] = name
    row["classCode"] = CLASS_CODES[name]
    row["tier"] = tier
    row["confidence"] = round(TIER_SCORES[tier] if confidence is None else confidence, 3)
    return row


def storedRepoId(prior: dict | None, linkedName: str):
    """The pre-redirect id a prior ledger stored for the recorded ``owner/repo``, or None.

    Only an observation where ``linkedName`` resolved WITHOUT a redirect (``full_name`` equal to it) establishes the
    original repository's identity: ``firstSeenId`` kept for ``firstSeenFor == linkedName``, or (an older row) its
    observed ``id`` when its ``fullName`` equals ``linkedName``. A redirect destination's id never counts, however
    often it is observed.
    """
    repo = (prior or {}).get("repo") or {}
    name = linkedName.lower()
    if repo.get("firstSeenId") is not None and (repo.get("firstSeenFor") or "").lower() == name:
        return repo["firstSeenId"]
    if repo.get("id") is not None and (repo.get("fullName") or "").lower() == name:
        return repo["id"]
    return None


def classify(subject: TraceSubject, obs: RepoObservation | None, history: PathHistory | None,
             prior: dict | None, now: str) -> dict:
    """Classify one named skill. ``prior`` is its row in the previous ledger (optional memory, never proof)."""
    row = baseRow(subject, now)
    history = history or PathHistory()
    link = subject.link
    if not subject.linkUrl or link is None:
        row["trapsChecked"].append("no-source-guess")
        detail = "suite traced through its components" if subject.isSuite else "no links.github; no source is guessed"
        row["evidence"].append(evidence("G1", detail))
        setClass(row, "untracked", "fact")
        return settle(row)
    if obs is None or obs.status in ("unknown", "budget"):
        row["evidence"].append(evidence("G1", f"repository not observed: {obs.detail if obs else 'no read'}"))
        row["flags"].append("budget-exhausted" if obs is not None and obs.status == "budget" else "unknown-read")
        setClass(row, "unobserved", "weak", 0.0)
        return settle(row)
    if obs.status in ("notfound", "permanent"):
        row["evidence"].append(evidence("G1", f"GET repos/{obs.owner}/{obs.repo}: {obs.detail or obs.status}"))
        row["trapsChecked"].append("single-404-is-not-degradation")
        if obs.status == "permanent":
            row["flags"].append("permanent-refusal")
        setClass(row, "repo-unreachable", "strong")
        row["probe"] = {"status": "permanent" if obs.status == "permanent" else "pending", "failed": True}
        return settle(row)

    info = obs.info or {}
    fullName = obs.fullName
    row["repo"] = {"id": info.get("id"), "fullName": fullName, "archived": bool(info.get("archived")),
                   "fork": bool(info.get("fork")), "defaultBranch": info.get("default_branch")}
    linkedName = f"{link['owner']}/{link['repo']}"
    priorId = storedRepoId(prior, linkedName)
    transferred = False
    row["trapsChecked"].append("repo-id-stable")
    if fullName.lower() != linkedName.lower():
        if info.get("fork"):
            row["trapsFired"].append("redirect-to-fork")
        elif priorId is not None and priorId != info.get("id"):
            row["trapsFired"].append("repo-id-changed")
        else:
            transferred = True
            row["flags"].append("repo-transferred")
            row["evidence"].append(evidence("G1", f"{linkedName} redirects to {fullName} (id {info.get('id')})",
                                            url=f"https://github.com/{fullName}"))
            if priorId is None or info.get("id") is None:
                # C4 needs the destination's id to equal an id stored when the recorded name resolved without a
                # redirect. Without one the transfer stays likely (hold); observing the destination again proves
                # nothing about the original repository, so it is never promoted by repetition.
                row["flags"].append("repo-id-unverified")
                row["evidence"].append(evidence("G1", f"no pre-redirect id of {linkedName} to compare with "
                                                      f"id {info.get('id')}"))
            else:
                row["evidence"].append(evidence("G1", f"id {info.get('id')} equals the pre-redirect id of {linkedName}"))
            if fullName.split("/")[0].lower() != link["owner"].lower():
                row["attributionNote"] = (f"owner changed {link['owner']} -> {fullName.split('/')[0]}; contributor "
                                          f"attribution ({subject.contributor}) is not changed by a transfer")
    elif priorId is not None and priorId != info.get("id"):
        row["trapsFired"].append("repo-id-changed")
        row["evidence"].append(evidence("G1", f"{fullName} id changed {priorId} -> {info.get('id')}: not a transfer"))
    if info.get("archived"):
        row["flags"].append("archived")
        row["evidence"].append(evidence("G1", f"{fullName} is archived (still readable)"))

    ref = link["ref"] or obs.defaultBranch or "HEAD"
    path = link["path"]
    target = skillFile(path) if path else None

    # C10: a repo-root link. (A shared SKILL.md path is judged after its name is read, in classifyPresent.)
    if target is None:
        return classifyBroad(row, subject, obs, history, ref, transferred)

    state = obs.treeStatus.get(ref)
    if state == "notfound":
        return classifyRefMissing(row, subject, obs, ref, target)
    if state != "ok":
        row["flags"].append("unknown-read")
        row["evidence"].append(evidence("G2", f"tree of {fullName}@{ref} not read"))
        setClass(row, "unobserved", "weak", 0.0)
        return settle(row)

    sha = obs.pathSha(ref, target)
    if sha is None:
        row["flags"].append("unknown-read")
        row["evidence"].append(evidence("G2", f"{target} unreadable in a truncated tree of {fullName}@{ref}"))
        setClass(row, "unobserved", "weak", 0.0)
        return settle(row)
    if sha:
        return classifyPresent(row, subject, obs, history, prior, ref, target, sha, transferred)
    return classifyVanished(row, subject, obs, history, ref, target, transferred)


def classifyPresent(row, subject, obs, history, prior, ref, target, sha, transferred) -> dict:
    fullName = obs.fullName
    if target.endswith(".md") and sha not in obs.names:
        row["flags"].append("unknown-read")
        row["evidence"].append(evidence("G4", f"name of {target} not read", sha=sha))
        setClass(row, "unobserved", "weak", 0.0)
        return settle(row)
    name = obs.names.get(sha)
    row["observed"] = {"path": target, "blobSha": sha, "upstreamName": name}
    row["evidence"].append(evidence("G2", f"{target} present at {fullName}@{ref}", url=blobUrl(fullName, ref, target), sha=sha))
    if name is not None:
        row["evidence"].append(evidence("G4", f"name: {name}", sha=sha))
    if ref != obs.defaultBranch and obs.defaultBranch and obs.treeStatus.get(obs.defaultBranch) == "ok":
        if obs.pathSha(obs.defaultBranch, target) is False:
            row["trapsChecked"].append("tag-pin-immutable")
            row["evidence"].append(evidence("G2", f"absent at {obs.defaultBranch}; the pin {ref} still serves it"))
            setClass(row, "stale-pin", "fact")
            return settle(row)
    if transferred:
        if "repo-id-unverified" in row["flags"]:
            setClass(row, "repo-transferred", "strong", 0.85)
        else:
            setClass(row, "repo-transferred", "proven", 0.98)
        row["newUrl"] = blobUrl(fullName, ref, target)
        return settle(row)
    if target.endswith(".md") and name is not None and not sameName(name, subject.slug):
        row["trapsChecked"].append("static-name-mismatch")
        change = nameChange(history.nameCommits, target, subject.slug) if history.nameStatus == "ok" else None
        if change:
            row["evidence"].append(evidence("G3", f"name changed {change['oldName']} -> {change['newName']}",
                                            url=f"https://github.com/{fullName}/commit/{change['sha']}", sha=change["sha"]))
            setClass(row, "skill-renamed", "proven")
            row["heldSuggestions"].append(renameSuggestion(subject, change["newName"]))
            return settle(row)
        if history.nameStatus not in ("ok", "empty"):
            row["flags"].append("unknown-read")
            row["evidence"].append(evidence("G3", "name history not read"))
            setClass(row, "unobserved", "weak", 0.0)
            return settle(row)
        row["evidence"].append(evidence("G3", f"no commit in the read history changed name from {subject.slug}"))
        if subject.sharedWith:
            return classifyBroad(row, subject, obs, history, ref, transferred)
        setClass(row, "name-mismatch-static", "fact")
        return settle(row)
    if subject.sharedWith:
        row["flags"].append("shared-path")
    priorSha = ((prior or {}).get("observed") or {}).get("blobSha")
    if priorSha and priorSha != sha and ((prior or {}).get("observed") or {}).get("path") == target:
        row["evidence"].append(evidence("G2", f"blob {priorSha[:12]} -> {sha[:12]}"))
        setClass(row, "content-changed", "fact")
    elif "archived" in row["flags"]:
        setClass(row, "repo-archived", "fact")
    else:
        setClass(row, "ok", "fact")
    return settle(row)


def classifyVanished(row, subject, obs, history, ref, target, transferred) -> dict:
    fullName = obs.fullName
    row["observed"] = {"path": None, "blobSha": None, "upstreamName": None}
    row["evidence"].append(evidence("G2", f"{target} absent at {fullName}@{ref}"))
    row["trapsChecked"].append("rename-before-removal")
    if history.status in ("none", "unknown"):
        row["flags"].append("unknown-read")
        row["evidence"].append(evidence("G3", "file history not read"))
        setClass(row, "unobserved", "weak", 0.0)
        return settle(row)
    walk = follow_renames(history, target)
    for link in walk["chain"]:
        if link["kind"] in ("renamed", "folder-moved"):
            row["evidence"].append(evidence(
                "G3", f"{link['kind']} {link['from']} -> {link['to']}",
                url=f"https://github.com/{fullName}/commit/{link['sha']}", sha=link["sha"]))
        elif link["kind"] in ("removed", "removed-inferred"):
            note = " (inferred: the commit's file list was omitted)" if link["kind"] == "removed-inferred" else ""
            row["evidence"].append(evidence(
                "G3", f"removed {link['from']}{note}", url=f"https://github.com/{fullName}/commit/{link['sha']}", sha=link["sha"]))
            if note:
                row["flags"].append("removal-inferred")
    if walk["end"] == "empty":
        row["evidence"].append(evidence("G3", "no commit ever touched this path"))
        setClass(row, "path-vanished-unexplained", "strong")
        row["probe"] = {"status": "pending", "failed": True}
        return settle(row)

    final = walk["finalPath"]
    if final:
        newSha = obs.pathSha(ref, final)
        if newSha:
            name = obs.names.get(newSha)
            row["observed"] = {"path": final, "blobSha": newSha, "upstreamName": name}
            row["newUrl"] = blobUrl(fullName, ref, final)
            if name is not None:
                row["evidence"].append(evidence("G4", f"name at {final}: {name}", sha=newSha))
            row["trapsChecked"].append("move-into-retired-bucket")
            if is_trap_path(final):
                row["trapsFired"].append("moved-into-retired-bucket")
                row["lineage"] = lineageInputs(subject, target, walk, history, obs, ref, [])
                setClass(row, "removed", "strong", 0.85)
                row["flags"].append("moved-into-retired-bucket")
                return settle(row)
            tier = "strong" if walk["inferred"] or name is None else "proven"
            renamed = name is not None and not sameName(name, subject.slug)
            setClass(row, "skill-renamed" if renamed else "path-moved", tier)
            if renamed:
                row["heldSuggestions"].append(renameSuggestion(subject, name))
            if transferred:
                row["flags"].append("relink-crosses-transfer")
            return settle(row)
        row["evidence"].append(evidence("G3", f"rename chain ended at {final}, which is absent at HEAD"))

    removal = walk["removalCommit"]
    if removal is None:
        setClass(row, "path-vanished-unexplained", "strong")
        row["probe"] = {"status": "pending", "failed": True}
        return settle(row)

    oldDir = skillDirName(target) or subject.slug
    row["trapsChecked"].extend(["same-commit-add", "negation-guard", "target-after-phrase", "fixture-paths",
                                "split-rename-dirname"])
    if removal.get("filesPaginated"):
        row["flags"].append("files-paginated")
    # Same-commit add with the same name (G3 + G4).
    for addedPath, addedName in sorted(history.addedNames.items()):
        if sameName(addedName, subject.slug) and obs.pathSha(ref, addedPath) and not is_trap_path(addedPath):
            row["observed"] = {"path": addedPath, "blobSha": obs.pathSha(ref, addedPath), "upstreamName": addedName}
            row["newUrl"] = blobUrl(fullName, ref, addedPath)
            row["evidence"].append(evidence("G4", f"same commit added {addedPath} with name {addedName}"))
            setClass(row, "path-moved", "strong")
            return settle(row)
    # Same directory name elsewhere at HEAD in this repo (a split rename or an undetected move).
    heads = [p for p in obs.skillPaths(ref) if skillDirName(p) == oldDir and p != target]
    trapped = [p for p in heads if is_trap_path(p)]
    if trapped:
        row["trapsFired"].append("fixture-or-retired-path")
        row["evidence"].append(evidence("G2", f"excluded trap paths: {', '.join(trapped)}"))
    clean = [p for p in heads if not is_trap_path(p)]
    if clean:
        row["candidates"] = [{"path": p, "blobSha": obs.pathSha(ref, p), "name": history.candidateNames.get(p)} for p in clean]
    # The same G4 name anywhere else at HEAD in this repo, any directory (a remove/add split across commits).
    row["trapsChecked"].append("split-move-same-name")
    named = [p for p, name in sorted(history.moveNames.items())
             if p != target and not is_trap_path(p) and (sameName(name, subject.slug) or sameName(name, oldDir))]
    if len(named) == 1 and history.moveStatus == "ok":
        moved = named[0]
        row["candidates"] = [{"path": moved, "blobSha": obs.pathSha(ref, moved), "name": history.moveNames[moved]}]
        row["observed"] = {"path": moved, "blobSha": obs.pathSha(ref, moved), "upstreamName": history.moveNames[moved]}
        row["newUrl"] = blobUrl(fullName, ref, moved)
        row["evidence"].append(evidence("G4", f"{moved} carries the same name; move inferred across commits"))
        setClass(row, "path-moved", "strong")
        return settle(row)
    if named:
        # Several matches, or one match while other names went unread: an ambiguous candidate, never a destination.
        row["candidates"] = [{"path": p, "blobSha": obs.pathSha(ref, p), "name": history.moveNames[p]} for p in named]
        row["evidence"].append(evidence("G4", f"{len(named)} HEAD path(s) carry the same name: {', '.join(named)}"))
        if history.moveStatus != "ok":
            row["flags"].append("move-scan-incomplete")
            row["evidence"].append(evidence("G4", "not every same-repo SKILL.md name was read; another match may exist"))
        setClass(row, "path-moved", "candidate")
        return settle(row)

    # Explicit replacement wording (T1).
    lines = changesetLines(removal)
    claims = succession_claims(lines, oldDir)
    presentDirs = {skillDirName(p): p for p in obs.skillPaths(ref) if not is_trap_path(p)}
    replacements = []
    for claim in claims:
        if claim["negated"]:
            row["trapsFired"].append("negated-succession")
            row["evidence"].append(evidence("T1", f"negated: {claim['line'][:200]}", sha=removal.get("sha")))
            continue
        for token in claim["targets"]:
            if token in presentDirs and token not in [r["slug"] for r in replacements]:
                replacements.append({"slug": token, "path": presentDirs[token], "line": claim["line"][:300]})
    if replacements:
        row["replacements"] = replacements
        for item in replacements:
            row["evidence"].append(evidence("T1", f"{item['line']}", sha=removal.get("sha")))
            row["evidence"].append(evidence("G2", f"replacement {item['path']} present at HEAD"))
        row["lineage"] = lineageInputs(subject, target, walk, history, obs, ref, [r["path"] for r in replacements])
        setClass(row, "removed-replaced", "strong", 0.85)
        return settle(row)

    # Same-owner cross-repo match (T2 + G2 + G4). Candidates only, never proven.
    cross = []
    for hit in history.searchHits:
        hitPath = hit.get("path") or ""
        if is_trap_path(hitPath):
            row["trapsFired"].append("fixture-or-retired-path")
            row["evidence"].append(evidence("T2", f"excluded trap path {hit.get('repo')}/{hitPath}"))
    for item in history.crossRepo:
        if item.get("fork"):
            row["trapsFired"].append("fork-candidate")
            continue
        if is_trap_path(item.get("path", "")):
            continue
        if (item.get("owner") or "").lower() != fullName.split("/")[0].lower():
            row["trapsFired"].append("aggregator-or-other-owner")
            continue
        if item.get("fullName", "").lower() == fullName.lower():
            continue
        if item.get("name") is not None and not sameName(item.get("name"), oldDir) and not sameName(item.get("name"), subject.slug):
            continue
        cross.append(item)
    if cross:
        row["candidates"] = [{"repo": c["fullName"], "path": c["path"], "name": c.get("name"),
                              "url": blobUrl(c["fullName"], c.get("ref") or "main", c["path"])} for c in cross]
        for item in cross:
            row["evidence"].append(evidence("T2", f"same-owner candidate {item['fullName']}/{item['path']}"))
        row["lineage"] = lineageInputs(subject, target, walk, history, obs, ref, [f"{c['fullName']}/{c['path']}" for c in cross])
        verified = all(c.get("name") is not None for c in cross)
        if not verified:
            row["flags"].append("candidate-name-unverified")  # no frontmatter name: could be a stub or redirect page
        setClass(row, "cross-repo-move", "candidate", 0.7 if verified else 0.6)
        return settle(row)

    # C7 only after the move checks are negative, not merely unread (a failed read or search is unknown).
    row["trapsChecked"].append("move-checks-complete")
    gaps = []
    if history.moveStatus != "ok":
        gaps.append("not every same-repo SKILL.md name was read")
    if history.searchStatus != "ok":
        gaps.append("the same-owner search did not complete")
    if gaps:
        row["flags"].append("unknown-read")
        row["evidence"].append(evidence("G4", "removal not concluded: " + "; ".join(gaps)))
        setClass(row, "unobserved", "weak", 0.0)
        return settle(row)
    row["lineage"] = lineageInputs(subject, target, walk, history, obs, ref, [])
    setClass(row, "removed", "strong", 0.8 if walk["inferred"] else 0.9)
    return settle(row)


def classifyBroad(row, subject, obs, history, ref, transferred) -> dict:
    fullName = obs.fullName
    reason = "repo-root link" if not subject.link["path"] else f"path shared with {', '.join(subject.sharedWith)}"
    row["observed"] = {"path": None, "blobSha": None, "upstreamName": None}
    row["evidence"].append(evidence("G2", reason))
    row["trapsChecked"].extend(["suite-star-bar-exemption", "divergent-mirrors"])
    if transferred:
        row["flags"].append("relink-crosses-transfer")
    if subject.isSuite:
        row["flags"].append("suite-exempt")
        setClass(row, "link-too-broad", "fact")
        return settle(row)
    if obs.treeStatus.get(ref) != "ok":
        row["flags"].append("unknown-read")
        setClass(row, "unobserved", "weak", 0.0)
        return settle(row)
    paths = [p for p in obs.skillPaths(ref) if sameName(skillDirName(p), subject.slug)]
    trapped = [p for p in paths if is_trap_path(p)]
    if trapped:
        row["trapsFired"].append("fixture-or-retired-path")
    clean = [p for p in paths if not is_trap_path(p)]
    shas = {obs.pathSha(ref, p) for p in clean}
    row["candidates"] = [{"path": p, "blobSha": obs.pathSha(ref, p), "name": obs.names.get(obs.pathSha(ref, p))} for p in clean]
    if len(clean) > 1:
        row["flags"].append("divergent-mirrors" if len(shas) > 1 else "identical-mirrors")
        setClass(row, "link-too-broad", "fact")
        return settle(row)
    if len(clean) == 1:
        name = obs.names.get(obs.pathSha(ref, clean[0]))
        if sameName(name, subject.slug):
            row["observed"] = {"path": clean[0], "blobSha": obs.pathSha(ref, clean[0]), "upstreamName": name}
            row["newUrl"] = blobUrl(fullName, ref, clean[0])
            row["evidence"].append(evidence("G4", f"single candidate {clean[0]} with name {name}"))
            setClass(row, "link-too-broad", "proven")
            row["flags"].append("single-candidate")
            return settle(row)
    setClass(row, "link-too-broad", "fact")
    return settle(row)


def classifyRefMissing(row, subject, obs, ref, target) -> dict:
    fullName = obs.fullName
    default = obs.defaultBranch
    row["evidence"].append(evidence("G1", f"ref {ref} returns 404 on {fullName}; default branch {default}"))
    row["trapsChecked"].append("deliberate-pin")
    if default and obs.treeStatus.get(default) == "ok":
        sha = obs.pathSha(default, target)
        if sha:
            row["candidates"] = [{"path": target, "ref": default, "blobSha": sha, "url": blobUrl(fullName, default, target)}]
            row["newUrl"] = blobUrl(fullName, default, target)
            row["evidence"].append(evidence("G2", f"{target} present on {default}"))
    setClass(row, "ref-missing", "strong")
    return settle(row)


def renameSuggestion(subject: TraceSubject, newName: str) -> dict:
    newId = f"{subject.contributor}/{sanitize_name(newName)}"
    return {"verb": "rename", "argv": ["gaia", "dev", "rename", subject.skillId, newId], "held": True,
            "reason": "the registry slug stays authoritative (#1446 Option A); a rename is a human decision"}


def lineageInputs(subject, oldPath, walk, history, obs, ref, candidatePaths) -> dict:
    removal = walk.get("removalCommit") or {}
    oldDir = skillDirName(oldPath) or subject.slug
    lines = [line for line in changesetLines(removal) if mentionsSlug(line, oldDir)] if removal else []
    return {
        "oldPath": oldPath,
        "oldName": subject.slug,
        "oldDescription": subject.description,
        "removalCommit": {"sha": removal.get("sha", ""), "message": ((removal.get("commit") or {}).get("message") or "")} if removal else None,
        "changesetLines": lines,
        "candidates": [{"path": p, "name": skillDirName(p) or p} for p in candidatePaths],
    }


# --------------------------------------------------------------------------------------------------------------
# Autonomy and proposals (§4)
# --------------------------------------------------------------------------------------------------------------


def proposal_for(row: dict) -> dict | None:
    """The prepared CLI route for a row, or None. Frozen rows never get one (founder ruling FD-7)."""
    if row.get("frozen"):
        return None
    cls = row["class"]
    skillId = row["skillId"]
    newUrl = row.get("newUrl")
    oldUrl = (row.get("link") or {}).get("url")
    if cls in ("path-moved", "skill-renamed", "repo-transferred", "link-too-broad", "ref-missing", "cross-repo-move"):
        if cls == "cross-repo-move":
            candidates = row.get("candidates") or []
            newUrl = candidates[0]["url"] if len(candidates) == 1 else None
        if not newUrl or newUrl == oldUrl:
            return None
        observed = row.get("observed") or {}
        return {
            "verb": "update-named",
            "argv": ["gaia", "dev", "update-named", skillId, "--github-link", newUrl],
            "preconditions": {
                "skillId": skillId,
                "oldUrl": oldUrl,
                "newUrl": newUrl,
                "path": observed.get("path"),
                "blobSha": observed.get("blobSha"),
                "notFrozen": True,
            },
        }
    if cls in ("removed", "removed-replaced"):
        if any(e["kind"] == "G3" and e["detail"].startswith(("renamed", "folder-moved")) for e in row.get("evidence") or []):
            return None  # lesson a: rename evidence never yields a freeze
        commit = next((e for e in row.get("evidence") or [] if e["kind"] == "G3" and e["detail"].startswith("removed")), None)
        sha = (commit or {}).get("sha") or ""
        reason = f"upstream removed in {sha[:9]}"
        if row.get("replacements"):
            reason += "; replaced by " + ", ".join(r["slug"] for r in row["replacements"])
        return {"verb": "freeze", "argv": ["gaia", "dev", "freeze", skillId, "--reason", reason], "preconditions": None}
    if cls == "new-upstream-component":
        return {"verb": "intake", "argv": None, "intake": row.get("intake"), "preconditions": None}
    return None


def autonomy_for(row: dict) -> str:
    """Apply the §4 hard gates first (frozen, tier, unknown read or spent budget), then the class table."""
    cls = row["class"]
    flags = set(row.get("flags") or [])
    if row.get("frozen"):
        return INFO
    if cls == "unobserved" or "unknown-read" in flags or "budget-exhausted" in flags:
        return INFO
    if cls in ("repo-unreachable", "path-vanished-unexplained"):
        status = (row.get("probe") or {}).get("status")
        return HOLD if status in ("unavailability_review_pending", "permanent") else INFO
    if cls in INFO_CLASSES:
        return INFO
    if cls == "link-too-broad":
        if "suite-exempt" in flags:
            return INFO
        if row.get("tier") == "proven" and "single-candidate" in flags and (row.get("proposal") or {}).get("verb") == "update-named":
            return gateAuto(row)
        return HOLD if row.get("candidates") else INFO
    if cls in AUTO_CLASSES:
        proposal = row.get("proposal") or {}
        if proposal.get("verb") != "update-named":
            return INFO if row.get("tier") == "proven" else HOLD
        if row.get("tier") != "proven":
            return HOLD
        return gateAuto(row)
    if "partial-mirror" in flags:
        return INFO
    if cls in HOLD_CLASSES:
        return HOLD
    return HOLD


def gateAuto(row: dict) -> str:
    if row.get("trapsFired") or row.get("advisoryLowered"):
        return HOLD
    if "repo-id-unverified" in (row.get("flags") or []):
        return HOLD  # a relink onto a redirected repository whose id was never compared
    return AUTO


def settle(row: dict) -> dict:
    """Attach the proposal, the autonomy and the frozen-conflict flag. Re-run after anything changes a row."""
    if row.get("frozen"):
        row["heldSuggestions"] = []  # frozen skills are never touched, not even by a held suggestion (FD-7)
        if row["class"] in ("path-moved", "skill-renamed", "repo-transferred"):
            row["frozenConflict"] = True
    for key in ("trapsChecked", "trapsFired", "flags"):
        row[key] = list(dict.fromkeys(row.get(key) or []))
    row["proposal"] = proposal_for(row)
    row["autonomy"] = autonomy_for(row)
    if row["proposal"] is not None:
        row["proposal"]["held"] = row["autonomy"] != AUTO
    return row


def componentRow(suite: TraceSubject, candidate: dict, now: str, treeSha: str | None) -> dict:
    """A C9 row: an upstream component the suite does not list. An intake candidate, never a registry write."""
    row = baseRow(suite, now)
    row["skillId"] = candidate["suggestedId"]
    row["kind"] = "component-candidate"
    row["parentSuite"] = suite.skillId
    row["frozen"] = False
    row["suiteRole"] = "component"
    row["level"] = None
    row["link"] = {"url": candidate["url"], **(parseLink(candidate["url"]) or {})}
    row["observed"] = {"path": candidate["path"], "blobSha": candidate.get("blobSha"), "upstreamName": candidate.get("name")}
    row["evidence"].append(evidence("G2", f"{candidate['path']} under the derived component root of {suite.skillId}",
                                    url=candidate["url"], sha=treeSha))
    row["trapsChecked"].extend(["retired-buckets", "registry-present", "alias-suspect"])
    row["intake"] = {
        "id": candidate["slug"],
        "name": candidate.get("name") or candidate["slug"],
        "attribution": {"upstream_author": suite.contributor, "skill_file_url": candidate["url"], "type": "self-made"},
        "suite": suite.skillId,
    }
    setClass(row, "new-upstream-component", "fact", 0.95)
    return settle(row)


def componentSummaryRow(suite: TraceSubject, candidates: list[dict], plan: dict, now: str, treeSha: str | None) -> dict:
    """One C9 info row for a partial-mirror suite: it lists fewer than half of the folders under its root."""
    row = baseRow(suite, now)
    row["kind"] = "component-summary"
    row["frozen"] = suite.frozen
    row["candidates"] = [{"path": c["path"], "url": c["url"], "suggestedId": c["suggestedId"]} for c in candidates]
    row["evidence"].append(evidence(
        "G2", f"{len(candidates)} folders under {plan['root'] or '/'} are not listed; the suite lists {plan['listed']}",
        sha=treeSha))
    row["flags"].append("partial-mirror")
    if plan.get("also"):
        row["alsoSuites"] = sorted(plan["also"])
    setClass(row, "new-upstream-component", "fact", 0.95)
    return settle(row)


def rowDigest(row: dict) -> str:
    """A stable digest of a row's decision content (timestamps and the digest itself excluded)."""
    body = {k: v for k, v in row.items() if k not in ("rowDigest", "firstObservedAt", "lastObservedAt")}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
