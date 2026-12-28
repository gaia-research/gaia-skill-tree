"""Named skill install, sync, and uninstall logic.

Fetches skills directly from source repositories (GitHub) and installs them
into agent-accessible directories (.agents/skills or .claude/skills).
Supports explicit suite dependencies and recursive installation.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from urllib.parse import unquote

from gaia_cli.registry import named_skills_dir, named_skills_index_path
from gaia_cli.formatting import _fg, _reset, get_harness_color
from gaia_cli.windowsLinks import makeLink, isLinkOrJunction


def get_gaia_home():
    return os.path.abspath(
        os.path.expanduser(os.environ.get("GAIA_HOME", os.path.join("~", ".gaia")))
    )


def get_global_cache_dir():
    return os.path.join(get_gaia_home(), "skills")


def get_repo_skills_dir(location: str = "local") -> str:
    """Return the target agent skills directory.

    Args:
        location: "local" (project-relative .agents/.claude) or "global" (~/.gaia/skills)

    Returns:
        Absolute path to the skills directory.

    Raises:
        ValueError: If location is not "local" or "global"
    """
    if location not in ("local", "global"):
        raise ValueError(f"Invalid location '{location}'; must be 'local' or 'global'")

    if location == "global":
        return os.path.join(get_gaia_home(), "skills")

    # Local: project-relative (.agents/.claude)
    if os.path.isdir(".agents"):
        return os.path.abspath(".agents/skills")
    if os.path.isdir(".claude"):
        return os.path.abspath(".claude/skills")
    # Default to .agents/skills if neither exist (will be created)
    return os.path.abspath(".agents/skills")


def get_manifest_path():
    return os.path.join(".gaia", "install-manifest.json")


def load_manifest():
    path = get_manifest_path()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            pass
    return {"installed": []}


def save_manifest(manifest):
    path = get_manifest_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)


def _decode_until_stable(value: str) -> str:
    """Percent-decode repeatedly until the string stops changing (bounded)."""
    for _ in range(16):
        decoded = unquote(value)
        if decoded == value:
            break
        value = decoded
    return value


def _check_url_component(label: str, value: str | None) -> None:
    """Reject traversal-capable owner/repo/branch/subpath components.

    Raises ValueError on "."/".." segments (raw or percent-decoded, repeatedly),
    backslashes, NUL, absolute paths and drive-letter prefixes.
    """
    if not value:
        return
    for form in (value, _decode_until_stable(value)):
        if "\\" in form or "\x00" in form:
            raise ValueError(f"unsafe {label} in source link: backslash or NUL not allowed")
        if form.startswith("/") or re.match(r"^[A-Za-z]:", form):
            raise ValueError(f"unsafe {label} in source link: absolute path not allowed")
        if any(seg in (".", "..") for seg in form.split("/")):
            raise ValueError(f"unsafe {label} in source link: '.' and '..' segments not allowed")


def _confine_to_root(root: str, path: str) -> bool:
    """True when realpath(path) is realpath(root) or inside it."""
    real_root = os.path.realpath(root)
    real_path = os.path.realpath(path)
    try:
        return os.path.commonpath([real_root, real_path]) == real_root
    except ValueError:
        return False


def _find_escaping_symlink(clone_root: str, skill_dir: str) -> str | None:
    """Return the first symlink under skill_dir whose target leaves clone_root."""
    for current, dirs, files in os.walk(skill_dir, followlinks=False):
        for name in dirs + files:
            entry = os.path.join(current, name)
            if os.path.islink(entry) and not _confine_to_root(clone_root, entry):
                return entry
    return None


def _parse_github_url(url: str) -> tuple[str, str, str]:
    """Parse a GitHub URL (raises ValueError on traversal-capable components)

    Wraps the raw parser and validates owner, repo, branch and subpath.
    Original documentation of the raw parser follows.

    Parse a GitHub URL into (repo_url, branch, subpath).

    Examples:
    - https://github.com/owner/repo -> (https://github.com/owner/repo.git, None, "")
    - https://github.com/owner/repo.git -> (https://github.com/owner/repo.git, None, "")
    - https://github.com/owner/repo/blob/main/path/to/skill.md -> (https://github.com/owner/repo.git, main, path/to)
    - https://github.com/owner/repo/tree/main/path/to/skill -> (https://github.com/owner/repo.git, main, path/to/skill)
    - github.com/owner/repo -> (https://github.com/owner/repo.git, None, "")
    - git@github.com:owner/repo.git -> (https://github.com/owner/repo.git, None, "")
    - owner/repo -> (https://github.com/owner/repo.git, None, "")
    - owner/repo@branch -> (https://github.com/owner/repo.git, branch, "")
    """
    repo_url, branch, subpath = _parse_github_url_raw(url)
    match = re.match(r"^https://github\.com/([^/]+)/([^/]+?)(?:\.git)?$", repo_url)
    if match:
        _check_url_component("owner", match.group(1))
        _check_url_component("repo", match.group(2))
    _check_url_component("branch", branch)
    _check_url_component("subpath", subpath)
    return repo_url, branch, subpath


def _parse_github_url_raw(url: str) -> tuple[str, str, str]:
    url = url.strip().rstrip("/")

    # Pattern for git@github.com:owner/repo(.git)?
    ssh_match = re.match(r"^git@github\.com:([^/]+)/([^/]+?)(?:\.git)?$", url)
    if ssh_match:
        owner, repo = ssh_match.groups()
        return f"https://github.com/{owner}/{repo}.git", None, ""

    # Normalize github.com/... -> https://github.com/...
    if re.match(r"^github\.com/", url):
        url = "https://" + url

    # Pattern for blob URLs: https?://github.com/owner/repo/blob/branch/path
    blob_match = re.match(r"https?://github\.com/([^/]+)/([^/]+)/blob/([^/]+)/(.*)", url)
    if blob_match:
        owner, repo, branch, path = blob_match.groups()
        repo = repo.removesuffix(".git")
        repo_url = f"https://github.com/{owner}/{repo}.git"
        # If path is to a file, take the directory
        if path.endswith(".md"):
            subpath = os.path.dirname(path)
        else:
            subpath = path
        return repo_url, branch, subpath

    # Pattern for tree URLs: https?://github.com/owner/repo/tree/branch[/path]
    # tree/ paths always refer to directories — use the path verbatim (no dirname step).
    # This is a common curator copy-paste mistake; handle it correctly rather than
    # silently falling through to the bare-repo pattern and dropping the subpath.
    tree_match = re.match(r"https?://github\.com/([^/]+)/([^/]+)/tree/([^/]+)(.*)", url)
    if tree_match:
        owner, repo, branch, path = tree_match.groups()
        repo = repo.removesuffix(".git")
        repo_url = f"https://github.com/{owner}/{repo}.git"
        subpath = path.lstrip("/")  # strip leading slash; empty string = repo root
        return repo_url, branch, subpath

    # Pattern for base repo: https?://github.com/owner/repo
    repo_match = re.match(r"https?://github\.com/([^/]+)/([^/]+)", url)
    if repo_match:
        owner, repo = repo_match.groups()
        repo = repo.removesuffix(".git")
        repo_url = f"https://github.com/{owner}/{repo}.git"
        return repo_url, None, ""

    # Shorthand owner/repo or owner/repo@branch (branch must not start with a hyphen)
    shorthand_match = re.match(
        r"^([a-zA-Z0-9_.-]+)/([a-zA-Z0-9_.-]+?)(?:\.git)?(?:@([a-zA-Z0-9_][a-zA-Z0-9_./-]*))?$",
        url,
    )
    if shorthand_match:
        owner, repo, branch = shorthand_match.groups()
        repo_url = f"https://github.com/{owner}/{repo}.git"
        return repo_url, branch, ""

    return url, None, ""


def _is_direct_skill_ref(skill_ref: str) -> bool:
    """Check if skill_ref looks like a direct URL or repository reference."""
    skill_ref = skill_ref.strip().lstrip("/")
    if (
        skill_ref.startswith("https://")
        or skill_ref.startswith("http://")
        or skill_ref.startswith("git@")
        or re.match(r"^github\.com/", skill_ref)
    ):
        return True
    if re.match(r"^[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+(?:\.git)?(?:@[a-zA-Z0-9_][\w./-]*)?$", skill_ref):
        return True
    return False


def _resolve_direct_reference(skill_ref: str) -> tuple[str, dict] | tuple[None, None]:
    """Resolve an unindexed/direct GitHub URL or shorthand to (sid, meta)."""
    clean_ref = skill_ref.strip().lstrip("/")
    if not _is_direct_skill_ref(clean_ref):
        return None, None

    try:
        repo_url, branch, subpath = _parse_github_url(clean_ref)
    except ValueError:
        return None, None
    if not repo_url or not (
        repo_url.startswith("http://")
        or repo_url.startswith("https://")
        or repo_url.startswith("git@")
    ):
        return None, None

    # Extract owner and repo name from repo_url (supports https://host/owner/repo or git@host:owner/repo)
    match = re.match(r"(?:https?://[^/]+(?:/|:)|git@[^:]+:)(?:/)?([^/]+)/([^/]+?)(?:\.git)?$", repo_url)
    if not match:
        return None, None

    owner, repo_name = match.groups()

    # Determine initial slug:
    # 1. If subpath is specified (e.g. tree/main/path/to/skill), use the last directory segment
    # 2. If subpath is empty and repo_name starts with 'skill-', strip 'skill-' prefix
    # 3. Otherwise use repo_name
    if subpath:
        slug = subpath.rstrip("/").split("/")[-1]
    elif repo_name.startswith("skill-") and len(repo_name) > 6:
        slug = repo_name[6:]
    else:
        slug = repo_name

    sid = f"{owner}/{slug}"
    meta = {
        "id": sid,
        "name": slug,
        "links": {
            "github": clean_ref
            if (clean_ref.startswith("http://") or clean_ref.startswith("https://"))
            else f"https://github.com/{owner}/{repo_name}"
        },
        "unindexed": True,
        "status": "unindexed",
    }
    return sid, meta


def _run_git(args: list[str], cwd: str | None = None) -> bool:
    """Run a git command and stream output to stdout."""
    try:
        subprocess.run(["git"] + args, cwd=cwd, check=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"Git error: {e}", file=sys.stderr)
        return False


def isCommitPin(ref: str | None) -> bool:
    """True when a links.github ref is a full 40-hex commit, not a branch or tag."""
    return bool(ref) and re.fullmatch(r"[0-9a-f]{40}", ref) is not None


def pinnedCacheName(repoName: str, commit: str) -> str:
    """Cache folder for one pinned commit, kept apart from the repo's branch checkout."""
    return f"{repoName}@{commit[:12]}"


def refCacheName(repoName: str, ref: str) -> str:
    """Cache folder for a tag or branch the repo's shared checkout does not hold."""
    readable = re.sub(r"[^A-Za-z0-9._-]", "-", ref)[:40]
    # The digest keeps refs apart that read the same once unsafe characters are replaced.
    return f"{repoName}@{readable}-{hashlib.sha256(ref.encode('utf-8')).hexdigest()[:8]}"


def checkoutHoldsRef(path: str, ref: str | None) -> bool:
    """True when the checkout at ``path`` is on ``ref``, a branch or a tag (#2827).

    ``None`` means the repository's default branch, so any branch checkout will do
    and a detached (tag) checkout will not. A checkout git cannot read counts as
    holding the ref: the caller's pull then fails and rebuilds it.
    """
    def read(*args: str) -> str | None:
        try:
            done = subprocess.run(["git", "-C", path, *args], check=True, capture_output=True, text=True)
        except (OSError, subprocess.CalledProcessError):
            return None
        return done.stdout.strip()

    head = read("rev-parse", "--verify", "-q", "HEAD")
    if not head:
        return True
    current = read("symbolic-ref", "--short", "-q", "HEAD")
    if ref is None:
        return bool(current)
    if current:
        return current == ref
    return read("rev-parse", "--verify", "-q", f"refs/tags/{ref}^{{commit}}") == head


def pinnedCacheReady(path: str, commit: str) -> bool:
    """True when a pinned cache folder is a complete checkout of exactly ``commit``.

    An interrupted fetch can leave a ``.git`` folder with no commit, another
    commit, or a half-written work tree; none of those may be trusted as the pin.
    """
    if not os.path.isdir(os.path.join(path, ".git")):
        return False
    try:
        head = subprocess.run(
            ["git", "-C", path, "rev-parse", "--verify", "-q", "HEAD"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "-C", path, "status", "--porcelain", "--untracked-files=no"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return False
    return head == commit and not dirty


def fetchPinnedCommit(repo_url: str, commit: str, dest: str) -> bool:
    """Shallow-fetch exactly ``commit`` into dest (`git clone -b` accepts only branches and tags).

    The fetch runs in a temporary sibling folder that is renamed into place only
    once the checkout is complete, so a failure never exposes a half-built cache.
    """
    parent = os.path.dirname(os.path.abspath(dest))
    os.makedirs(parent, exist_ok=True)
    staging = tempfile.mkdtemp(prefix=f".{os.path.basename(dest)}.partial-", dir=parent)
    steps = (
        ["init", "-q", staging],
        ["-C", staging, "remote", "add", "origin", repo_url],
        ["-C", staging, "fetch", "-q", "--depth", "1", "origin", commit],
        ["-C", staging, "-c", "advice.detachedHead=false", "checkout", "-q", "--detach", commit],
    )
    for step in steps:
        if not _run_git(list(step)):
            shutil.rmtree(staging, ignore_errors=True)
            return False
    if not pinnedCacheReady(staging, commit):
        shutil.rmtree(staging, ignore_errors=True)
        return False
    if os.path.lexists(dest):
        shutil.rmtree(dest, ignore_errors=True)
    try:
        os.rename(staging, dest)
    except OSError:
        shutil.rmtree(staging, ignore_errors=True)
        # Another install may have placed the same pin first.
        return pinnedCacheReady(dest, commit)
    return True


def _clone_repo(repo_url: str, branch: str | None, dest: str) -> bool:
    """Clone repo_url into dest, creating parent dirs as needed."""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if isCommitPin(branch):
        return fetchPinnedCommit(repo_url, branch, dest)
    args = ["clone", "--single-branch", "--depth", "1"]
    if branch:
        if branch.startswith("-"):
            print(f"Error: Invalid branch name '{branch}'.", file=sys.stderr)
            return False
        args += ["-b", branch]
    args += ["--", repo_url, dest]
    return _run_git(args)


class SupportPieceIdError(ValueError):
    """The id of a retired Named Skill that now ships only as a support piece."""


def namedAliases(registry_path) -> dict[str, str]:
    """The published ``aliases`` map (old named id -> current id) of the named index.

    The compiled index (``registry/named-skills.json``, Class P) is absent in a
    source checkout until ``gaia dev docs`` runs, while current ids still resolve
    from ``registry/named/``; the tracked site copy of the same index
    (``docs/graph/named/index.json``, Class S) keeps old ids resolving there too.
    """
    candidates = [
        os.path.join(registry_path, "registry", "named-skills.json"),
        named_skills_index_path(registry_path),
        os.path.join(registry_path, "docs", "graph", "named", "index.json"),
    ]
    for candidate in dict.fromkeys(candidates):
        if not os.path.isfile(candidate):
            continue
        try:
            with open(candidate, "r", encoding="utf-8") as f:
                aliases = json.load(f).get("aliases")
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(aliases, dict):
            return {old: new for old, new in aliases.items() if isinstance(old, str) and isinstance(new, str)}
        return {}
    return {}


def supportFormerIds(registry_path) -> dict[str, list[str]]:
    """``formerNamedId`` -> supported skill ids, for every support piece migrated from a Named Skill."""
    from gaia_cli.support import readSupportManifestRaw
    try:
        components = readSupportManifestRaw(registry_path)["components"]
    except (OSError, ValueError):
        return {}
    former: dict[str, list[str]] = {}
    for component in components:
        if isinstance(component, dict) and isinstance(component.get("formerNamedId"), str):
            supports = component.get("supports") if isinstance(component.get("supports"), list) else []
            former[component["formerNamedId"]] = sorted(item for item in supports if isinstance(item, str))
    return former


def resolve_named_skill_reference(skill_ref, registry_path):
    """Resolve an install reference to (canonical_id, meta_dict).

    Raises SupportPieceIdError for the old id of a Named Skill that is now a
    support piece, so it is never cloned from github.com/<old id>.
    """
    skill_ref = skill_ref.lstrip("/")
    available = list_available(registry_path)
    
    # 1. Exact ID match (contributor/skill-name)
    for sid, meta in available:
        if sid == skill_ref:
            return sid, meta

    # 1b. An old id renamed by `gaia dev rename` (the published aliases map).
    if "/" in skill_ref:
        current = namedAliases(registry_path).get(skill_ref)
        currentMeta = next((meta for sid, meta in available if sid == current), None) if current else None
        if currentMeta is not None:
            print(f"Note: {skill_ref} was renamed to {current}.", file=sys.stderr)
            return current, currentMeta
        supports = supportFormerIds(registry_path).get(skill_ref)
        if supports is not None:
            owners = ", ".join(supports) if supports else "no current skill"
            raise SupportPieceIdError(
                f"'{skill_ref}' is now a support piece of {owners}; install one of those "
                "(the piece is installed with them)."
            )

    # 2. catalogRef match
    catalog_matches = [(sid, meta) for sid, meta in available if meta.get("catalogRef") == skill_ref]
    if len(catalog_matches) == 1: return catalog_matches[0]
    if len(catalog_matches) > 1:
        raise ValueError(f"Ambiguous slug '{skill_ref}' matches multiple skills.")

    # 3. Bare skill-name match
    bare_matches = [(sid, meta) for sid, meta in available if sid.split("/", 1)[1] == skill_ref]
    if len(bare_matches) == 1: return bare_matches[0]
    if len(bare_matches) > 1:
        raise ValueError(f"Ambiguous bare name '{skill_ref}' matches multiple skills.")

    return None, None


def supportPieceRefusal(localPath: str, location: str) -> str | None:
    """Why ``localPath`` must not be replaced, when it holds an installed support piece.

    A support piece is a pinned, hash-checked copy owned by the support install
    receipt, not a named install, so a named or direct install at the same slug
    must not delete it. Ownership is decided without following a link at
    ``localPath``: a receipt names the path lexically (its parent resolved), and
    the marker file is only read inside a real directory.
    """
    from gaia_cli.support import _read_receipts, _support_receipt_path

    pieceId = os.path.basename(localPath)
    candidate = os.path.normcase(os.path.join(os.path.realpath(os.path.dirname(localPath)), pieceId))
    isLink = os.path.islink(localPath) or isLinkOrJunction(localPath)
    receipt = None
    try:
        if _support_receipt_path(location).exists():
            receipt = next(
                (entry for entry in _read_receipts(location)["installed"]
                 if os.path.normcase(os.path.abspath(entry["localPath"])) == candidate),
                None,
            )
    except (OSError, ValueError) as exc:
        print(f"Warning: could not read support receipts ({location}): {exc}", file=sys.stderr)
    if receipt is not None:
        pieceId = receipt["id"]
        targets = sorted(receipt.get("targets", []))
        owner = ", ".join(targets) if targets else "no skill (stale receipt)"
        commit = receipt.get("commit")
        pin = f" pinned to {commit[:12]}" if isinstance(commit, str) and commit else ""
        remedy = (
            f" Uninstall {owner} first (`gaia skills uninstall <id>`) to release it."
            if targets else ""
        )
        return (
            f"refusing to replace {localPath}: it is the support piece '{pieceId}'{pin}, "
            f"installed for {owner}.{remedy}"
        )
    if not isLink and os.path.isdir(localPath) and os.path.isfile(os.path.join(localPath, ".gaia-support-component")):
        return (
            f"refusing to replace {localPath}: it is the support piece '{pieceId}' "
            "(marked .gaia-support-component), managed by the support install of the skill it supports."
        )
    return None


def _install_single(sid: str, meta: dict, registry_path: str, visited: set[str], location: str = "local") -> bool:
    """Clone/symlink a single skill entry, bypassing suite-component detection.

    Called by both install_skill (for non-suite skills) and install_suite (for
    the optional suite-root artifact that has its own links.github). Using this
    helper in install_suite avoids infinite recursion that would arise if we
    called install_skill(sid) there — install_skill would detect suiteComponents
    and re-enter install_suite.

    Before linking, validates that the resolved source_skill_path actually
    exists, is a directory, and contains a SKILL.md — otherwise returns False
    with a stderr message rather than reporting a successful install for a
    stale/malformed links.github (issue #1441).

    Args:
        location: "local" (default, .agents/.claude) or "global" (~/.gaia/skills)
    """
    if isinstance(meta, dict) and meta.get("installable") is False:
        print(
            f"Error: Skill '{sid}' is marked registry-only (installable: false).",
            file=sys.stderr,
        )
        return False

    links = meta.get("links", {}) if isinstance(meta, dict) else {}
    github_url = links.get("github") if isinstance(links, dict) else None
    if not github_url:
        print(f"Error: Skill '{sid}' has no source repository link.", file=sys.stderr)
        return False

    try:
        repo_url, branch, subpath = _parse_github_url(github_url)
    except ValueError as e:
        print(f"Error: Skill '{sid}' has an unsafe source link: {e}", file=sys.stderr)
        return False
    owner = sid.split("/", 1)[0]
    repo_name = repo_url.split("/")[-1].replace(".git", "")
    try:
        _check_url_component("skill owner", owner)
        _check_url_component("repo", repo_name)
    except ValueError as e:
        print(f"Error: Skill '{sid}' has an unsafe source link: {e}", file=sys.stderr)
        return False

    # 1. Clone/Fetch to global cache. A commit-pinned link gets its own folder
    # (never pulled: a pin does not move), so it cannot detach the branch checkout
    # that other skills from the same repository share.
    pinned = isCommitPin(branch)
    cacheName = pinnedCacheName(repo_name, branch) if pinned else repo_name
    global_cache = os.path.join(get_global_cache_dir(), owner, cacheName)
    # The shared checkout keeps the tag or branch it was first cloned at. A link to
    # another one gets its own folder: read from the shared one it would deliver the
    # wrong version, or fail on a path only its own ref has (#2827).
    ownRefCache = (
        not pinned
        and os.path.isdir(os.path.join(global_cache, ".git"))
        and not checkoutHoldsRef(global_cache, branch)
    )
    if ownRefCache:
        global_cache = os.path.join(
            get_global_cache_dir(), owner, refCacheName(repo_name, branch or "default-branch")
        )
    if pinned:
        if os.path.lexists(global_cache) and not pinnedCacheReady(global_cache, branch):
            print(
                f"Warning: {global_cache} is not a complete checkout of commit {branch[:12]} "
                "(likely an interrupted fetch); rebuilding it...",
                file=sys.stderr,
            )
            shutil.rmtree(global_cache, ignore_errors=True)
    elif os.path.exists(global_cache) and not os.path.isdir(os.path.join(global_cache, ".git")):
        print(
            f"Warning: {global_cache} exists but is not a git repo (likely a partial "
            "clone); removing and re-cloning...",
            file=sys.stderr,
        )
        shutil.rmtree(global_cache, ignore_errors=True)

    if not os.path.exists(global_cache):
        print(f"Cloning {repo_url}...")
        if not _clone_repo(repo_url, branch, global_cache):
            return False
    elif pinned:
        print(f"Using {repo_name} at pinned commit {branch[:12]}.")
    else:
        print(f"Updating {repo_name}...")
        if not _run_git(["pull"], cwd=global_cache):
            print(f"Pull failed for {repo_name}; re-cloning from scratch...", file=sys.stderr)
            shutil.rmtree(global_cache, ignore_errors=True)
            if not _clone_repo(repo_url, branch, global_cache):
                return False

    # 2. Symlink to target agent directory
    target_dir = get_repo_skills_dir(location=location)
    os.makedirs(target_dir, exist_ok=True)

    skill_slug = sid.split("/", 1)[1]
    source_skill_path = os.path.join(global_cache, subpath)

    # Validate the resolved source before linking/copying it in — a stale or
    # malformed links.github (renamed/moved/deleted subpath, a file instead
    # of a directory, or a directory with no SKILL.md) must not be reported
    # as a successful install (issue #1441).
    if not os.path.exists(source_skill_path):
        print(
            f"Error: subpath '{subpath}' not found in {repo_url}; "
            "the link may be stale.",
            file=sys.stderr,
        )
        return False
    skill_md_candidate = os.path.join(source_skill_path, "SKILL.md")
    if not _confine_to_root(global_cache, source_skill_path) or (
        os.path.lexists(skill_md_candidate) and not _confine_to_root(global_cache, skill_md_candidate)
    ):
        print(
            f"Error: source path for '{sid}' resolves outside the cloned repository; refusing to install.",
            file=sys.stderr,
        )
        return False
    if not os.path.isdir(source_skill_path):
        print(
            f"Error: links.github for '{sid}' points at a file, not a skill directory "
            f"({source_skill_path}).",
            file=sys.stderr,
        )
        return False
    if not os.path.exists(os.path.join(source_skill_path, "SKILL.md")):
        print(
            f"Error: no SKILL.md at {source_skill_path}.",
            file=sys.stderr,
        )
        return False

    escaping = _find_escaping_symlink(global_cache, source_skill_path)
    if escaping:
        print(
            f"Error: '{sid}' contains a symlink that resolves outside the cloned repository "
            f"({os.path.relpath(escaping, source_skill_path)}); refusing to install.",
            file=sys.stderr,
        )
        return False

    # For unindexed direct installations, inspect SKILL.md for declared name
    if isinstance(meta, dict) and meta.get("unindexed"):
        skill_md_path = os.path.join(source_skill_path, "SKILL.md")
        fm = _parse_frontmatter(skill_md_path)
        if isinstance(fm, dict) and fm.get("name"):
            declared_name = str(fm["name"]).strip()
            # Strict slug validation: alphanumeric, dash, underscore only, no path traversal
            if declared_name and re.match(r"^[a-zA-Z0-9_-]+$", declared_name):
                skill_slug = declared_name
                sid = f"{owner}/{skill_slug}"

    target_dir_abs = os.path.abspath(target_dir)
    local_skill_path = os.path.abspath(os.path.join(target_dir_abs, skill_slug))
    if not local_skill_path.startswith(target_dir_abs + os.sep):
        print(f"Error: Invalid skill slug '{skill_slug}' escapes target directory.", file=sys.stderr)
        return False

    if os.path.exists(local_skill_path) or os.path.islink(local_skill_path) or isLinkOrJunction(local_skill_path):
        refusal = supportPieceRefusal(local_skill_path, location)
        if refusal:
            print(f"Error: {refusal}", file=sys.stderr)
            return False
        if os.path.islink(local_skill_path) or isLinkOrJunction(local_skill_path):
            try:
                os.remove(local_skill_path)
            except OSError:
                # Junction removal on Windows may need rmdir-style handling
                os.rmdir(local_skill_path)
        else:
            shutil.rmtree(local_skill_path)

    h_color = get_harness_color(local_skill_path)
    print(f"Installing {sid} to {_fg(*h_color)}{local_skill_path}{_reset()}...")
    try:
        mechanism = makeLink(source_skill_path, local_skill_path)
        if mechanism != "symlink":
            print(f"  (used {mechanism} fallback on this platform)")
    except OSError as e:
        # Last-resort: copy. Preserves Windows behavior from before this
        # module existed, so a totally locked-down host still installs.
        print(
            f"  Link creation failed ({e}); falling back to copy.",
            file=sys.stderr,
        )
        if os.path.isdir(source_skill_path):
            # symlinks=True copies in-clone links as links (never their targets'
            # contents); escaping links were already refused above.
            shutil.copytree(source_skill_path, local_skill_path, symlinks=True)
        else:
            shutil.copy2(source_skill_path, local_skill_path)

    # 3. Update manifest and clean up old installation if location changed
    manifest = load_manifest()
    existing = next((s for s in manifest["installed"] if s["id"] == sid), None)
    entry = {
        "id": sid,
        "installedAt": datetime.now(timezone.utc).isoformat(),
        "repoUrl": repo_url,
        "subpath": subpath,
        "localPath": local_skill_path,
        "location": location,
    }
    if isinstance(meta, dict) and meta.get("unindexed"):
        entry["unindexed"] = True
    if pinned:
        # `gaia update` must never pull a pin, nor the branch cache it is not using.
        entry["pinnedCommit"] = branch
        entry["cachePath"] = global_cache
    elif ownRefCache:
        # `gaia update` must pull the folder this skill reads, not the shared one.
        entry["cachePath"] = global_cache
    if existing:
        existing.pop("pinnedCommit", None)
        existing.pop("cachePath", None)
        # If reinstalling with different location, clean up old path
        old_path = existing.get("localPath")
        old_location = existing.get("location", "local")
        if old_path and old_location != location and (os.path.exists(old_path) or os.path.islink(old_path) or isLinkOrJunction(old_path)):
            try:
                if os.path.islink(old_path) or isLinkOrJunction(old_path):
                    try:
                        os.remove(old_path)
                    except OSError:
                        os.rmdir(old_path)
                elif os.path.isdir(old_path):
                    shutil.rmtree(old_path)
                else:
                    os.remove(old_path)
            except Exception as e:
                print(f"Warning: could not remove old installation at {old_path}: {e}", file=sys.stderr)
        existing.update(entry)
    else:
        manifest["installed"].append(entry)
    save_manifest(manifest)

    print(f"✓ Installed: {sid}")
    return True


def install_skill(skill_id: str, registry_path: str, visited: set[str] | None = None, location: str = "local") -> bool:
    """Install a skill by fetching from source and linking to agent directory.

    Args:
        location: "local" (default, .agents/.claude) or "global" (~/.gaia/skills)
    """
    if visited is None:
        visited = set()
    if skill_id in visited:
        return True
    visited.add(skill_id)

    sid, meta = resolve_named_skill_reference(skill_id, registry_path)
    if not sid:
        # Fall back to direct repository/URL reference for unindexed skills
        direct_sid, direct_meta = _resolve_direct_reference(skill_id)
        if direct_sid and direct_meta:
            return _install_single(direct_sid, direct_meta, registry_path, visited, location=location)

        print(f"Error: Skill '{skill_id}' not found in registry.", file=sys.stderr)
        return False

    # Check for suite components
    suite_components = meta.get("suiteComponents", [])
    if suite_components:
        return install_suite(sid, registry_path, visited, location=location)

    installed = _install_single(sid, meta, registry_path, visited, location=location)
    if not installed:
        return False
    from gaia_cli.support import install_support_components
    return install_support_components(sid, registry_path, location=location)


def install_suite(suite_id: str, registry_path: str, visited: set[str] | None = None, location: str = "local") -> bool:
    """Recursive installation of a skill suite and its components.

    Returns True only when every component (and the suite root, if it has its
    own links.github) installs successfully. Partial or total failures cause
    a False return and a summary listing the failed component IDs.

    Args:
        location: "local" (default, .agents/.claude) or "global" (~/.gaia/skills)
    """
    if visited is None:
        visited = set()

    sid, meta = resolve_named_skill_reference(suite_id, registry_path)
    if not sid:
        return False

    components = meta.get("suiteComponents", [])
    if not components:
        # If no explicit components, treat it as a regular skill
        github_url = meta.get("links", {}).get("github")
        if github_url:
            return install_skill(sid, registry_path, visited, location=location)
        return False

    print(f"\nInstalling suite: {sid} ({len(components)} components)...")
    success_count = 0
    failed: list[str] = []
    has_nested_suite_failure = False
    for comp_id in components:
        # Check if the component is itself a suite so we can annotate failures clearly.
        _, comp_meta = resolve_named_skill_reference(comp_id, registry_path)
        comp_is_suite = bool(
            comp_meta and comp_meta.get("suiteComponents")
        ) if comp_meta else False

        if install_skill(comp_id, registry_path, visited, location=location):
            success_count += 1
        else:
            if comp_is_suite:
                failed.append(f"{comp_id} (nested suite — see above)")
                has_nested_suite_failure = True
            else:
                failed.append(comp_id)

    # Install the suite root itself if it has its own github source.
    # Use _install_single directly to bypass suite-component detection and
    # avoid re-entering install_suite (which would cause infinite recursion).
    root_ok = True
    root_attempted = False
    if meta.get("links", {}).get("github"):
        root_attempted = True
        root_ok = _install_single(sid, meta, registry_path, visited, location=location)
        if not root_ok:
            failed.append(sid)
    # Support pieces attach to the suite itself (HOLD-047), so they install even
    # when the capstone has no installable source of its own (no links.github, or
    # one that is not a SKILL.md directory); a root failure is still reported.
    from gaia_cli.support import install_support_components
    if not install_support_components(sid, registry_path, location=location):
        failed.append(f"{sid} (support pieces)")

    total = len(components) + (1 if root_attempted else 0)
    achieved = success_count + (1 if root_attempted and root_ok else 0)

    if failed:
        print(
            f"\n⚠ Suite {sid}: {achieved}/{total} installed. "
            f"Failed: {', '.join(failed)}",
            file=sys.stderr,
        )
        if has_nested_suite_failure:
            print(
                "  (nested-suite failures listed their own component summaries above.)",
                file=sys.stderr,
            )
        return False

    print(f"\n✓ Suite {sid} complete: {achieved}/{total} component(s) installed.")
    return True


def tagCheckoutName(path: str) -> str | None:
    """The tag a checkout sits at, or None when it is on a branch (or git cannot read it)."""
    def read(*args: str) -> str | None:
        try:
            done = subprocess.run(["git", "-C", path, *args], check=True, capture_output=True, text=True)
        except (OSError, subprocess.CalledProcessError):
            return None
        return done.stdout.strip()

    head = read("rev-parse", "--verify", "-q", "HEAD")
    if not head or read("symbolic-ref", "-q", "HEAD"):
        return None
    return read("describe", "--tags", "--exact-match", "HEAD") or head[:12]


def brokenInstallReason(entry: dict, cache: str) -> str | None:
    """Why an installed skill has no readable SKILL.md, with the way out. None when it is fine."""
    sid = entry["id"]
    source = os.path.join(cache, entry.get("subpath") or "")
    installed = entry.get("localPath") or source
    if os.path.isfile(os.path.join(installed, "SKILL.md")):
        return None
    if not os.path.isdir(cache):
        return f"its downloaded copy is missing. Install it again: gaia skills install {sid}"
    if not os.path.isfile(os.path.join(source, "SKILL.md")):
        return (
            "it is no longer in its repository; its author removed or moved it. "
            f"To clear it: gaia skills uninstall {sid}"
        )
    return f"nothing usable is left at {installed}. Install it again: gaia skills install {sid}"


def update_skills(registry_path: str) -> bool:
    """Update all installed skills by pulling from remote sources.

    Reports only: a skill that broke is named and left as it is, never deleted or
    replaced. Returns False when a repository could not be updated or an installed
    skill has no SKILL.md afterwards.
    """
    manifest = load_manifest()
    if not manifest["installed"]:
        print("No skills installed.")
        return True

    # Group by repo to avoid redundant pulls
    repos: dict[str, str] = {}
    members: dict[str, list[dict]] = {}
    for entry in manifest["installed"]:
        repo_url = entry.get("repoUrl")
        if not repo_url: continue

        # Determine global cache path for this repo
        owner = entry["id"].split("/", 1)[0]
        repo_name = repo_url.split("/")[-1].replace(".git", "")
        global_cache = entry.get("cachePath") or os.path.join(get_global_cache_dir(), owner, repo_name)
        members.setdefault(global_cache, []).append(entry)

        pin = entry.get("pinnedCommit")
        if pin:
            print(f"Skipping {entry['id']}: pinned to commit {pin[:12]}; a pin is never pulled.")
            continue
        repos[global_cache] = repo_name

    print(f"Checking for updates in {len(repos)} repositories...")
    checked = 0
    problems: list[str] = []
    for path, name in repos.items():
        if not os.path.isdir(path):
            continue  # each of its skills is reported below
        tag = tagCheckoutName(path)
        if tag:
            print(f"{name} stays at {tag}: a tag is not updated.")
            checked += 1
            continue
        print(f"Pulling {name}...")
        if _run_git(["pull"], cwd=path):
            checked += 1
        else:
            ids = ", ".join(entry["id"] for entry in members[path])
            problems.append(
                f"{name} could not be updated, so these stay at the version you have: {ids}. "
                "Try again; if it keeps failing, install them again with: gaia skills install <id>"
            )

    for path, entries in members.items():
        for entry in entries:
            reason = brokenInstallReason(entry, path)
            if reason:
                problems.append(f"{entry['id']} does not work: {reason}")

    if problems:
        print(f"\nUpdate finished with {len(problems)} problem(s):", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return False
    print(f"\nUpdate complete. {checked} repository/repositories checked.")
    return True


def uninstall_skill(skill_id):
    skill_id = skill_id.lstrip("/")
    manifest = load_manifest()
    matches = [
        s for s in manifest["installed"]
        if s["id"] == skill_id or s["id"].split("/", 1)[-1] == skill_id
    ]

    # A suite root with no source of its own has no manifest entry, but its
    # support pieces (HOLD-047) still hold a receipt naming it as a target, so a
    # bare slug resolves against those targets too, under the same ambiguity rule.
    supportOnly = sorted(
        target for target in supportTargetIds()
        if (target == skill_id or ("/" not in skill_id and target.split("/", 1)[-1] == skill_id))
        and target not in {s["id"] for s in matches}
    )
    candidates = sorted({s["id"] for s in matches} | set(supportOnly))

    if len(candidates) > 1:
        matched_ids = ", ".join(candidates)
        print(
            f"Error: Ambiguous bare slug '{skill_id}' matches multiple installed skills: {matched_ids}. "
            "Please specify the full ID (owner/slug) to uninstall.",
            file=sys.stderr,
        )
        return False

    if not matches:
        if supportOnly and releaseSupportOnly(supportOnly[0]):
            print(f"Uninstalled support pieces for: {supportOnly[0]}")
            return True
        print(f"Skill {skill_id} is not installed.")
        return False

    if len(matches) > 1:
        matched_ids = ", ".join(s["id"] for s in matches)
        print(
            f"Error: Ambiguous bare slug '{skill_id}' matches multiple installed skills: {matched_ids}. "
            "Please specify the full ID (owner/slug) to uninstall.",
            file=sys.stderr,
        )
        return False

    entry = matches[0]
    target_id = entry["id"]
    if "localPath" in entry:
        lp = entry["localPath"]
        present = os.path.exists(lp) or os.path.islink(lp) or isLinkOrJunction(lp)
        # A stale entry (for example a former Named Skill whose folder a support
        # migration took over) must never delete a support piece.
        refusal = supportPieceRefusal(lp, entry.get("location", "local")) if present else None
        if refusal:
            print(f"Note: kept {lp}; {refusal.split(': ', 1)[-1]}", file=sys.stderr)
        elif present:
            if os.path.islink(lp) or isLinkOrJunction(lp):
                try:
                    os.remove(lp)
                except OSError:
                    os.rmdir(lp)
            elif os.path.isdir(lp):
                shutil.rmtree(lp)
            else:
                os.remove(lp)

    manifest["installed"] = [s for s in manifest["installed"] if s["id"] != target_id]
    save_manifest(manifest)
    from gaia_cli.support import uninstall_target_support
    try:
        uninstall_target_support(target_id, location=entry.get("location", "local"))
    except (OSError, ValueError) as exc:
        print(f"Warning: could not clean up support components for {target_id}: {exc}", file=sys.stderr)
    print(f"Uninstalled: {target_id}")
    return True


def supportTargetIds() -> set[str]:
    """Every skill id a support receipt (local or global) names as a target."""
    from gaia_cli.support import _read_receipts, _support_receipt_path
    targets: set[str] = set()
    for location in ("local", "global"):
        try:
            if not _support_receipt_path(location).exists():
                continue
            for entry in _read_receipts(location)["installed"]:
                targets.update(item for item in entry.get("targets", []) if isinstance(item, str))
        except (OSError, ValueError) as exc:
            print(f"Warning: could not read support receipts ({location}): {exc}", file=sys.stderr)
    return targets


def releaseSupportOnly(targetId: str) -> bool:
    """Release ``targetId``'s support receipts in every location; True if any held it."""
    from gaia_cli.support import _read_receipts, _support_receipt_path, uninstall_target_support
    released = False
    for location in ("local", "global"):
        try:
            if not _support_receipt_path(location).exists():
                continue
            if any(targetId in entry.get("targets", []) for entry in _read_receipts(location)["installed"]):
                uninstall_target_support(targetId, location=location)
                released = True
        except (OSError, ValueError) as exc:
            print(f"Warning: could not clean up support components for {targetId}: {exc}", file=sys.stderr)
    return released


def list_available(registry_path):
    """Return a sorted list of (skill_id, meta_dict) for all named skills."""
    # 1. Try to load from pre-compiled index first (fast path & contains compiled suiteRef/suiteComponents)
    named_index_path = os.path.join(registry_path, "registry", "named-skills.json")
    if os.path.isfile(named_index_path):
        try:
            with open(named_index_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            skills = []
            # Merge buckets (named skills)
            for bucket in data.get("buckets", {}).values():
                for entry in bucket:
                    skills.append((entry["id"], entry))
            # Merge awaiting classification (awakened skills)
            for entry in data.get("awaitingClassification", []):
                skills.append((entry["id"], entry))
            # Sort by ID
            skills.sort(key=lambda x: x[0])
            return skills
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass  # Fallback to scanning if index is malformed or read fails

    # 2. Scanning fallback (slow path)
    named_dir = named_skills_dir(registry_path)
    if not os.path.isdir(named_dir):
        return []
    skills = []
    for contributor in sorted(os.listdir(named_dir)):
        contrib_dir = os.path.join(named_dir, contributor)
        if not os.path.isdir(contrib_dir):
            continue
        for fname in sorted(os.listdir(contrib_dir)):
            if not fname.endswith(".md"):
                continue
            skill_name = fname[:-3]
            skill_id = f"{contributor}/{skill_name}"
            meta = _parse_frontmatter(os.path.join(contrib_dir, fname))
            skills.append((skill_id, meta))
    return skills


def _parse_frontmatter(path):
    """Return the YAML frontmatter dict from a .md file, or {}.

    Uses pyyaml when available. The pure-Python fallback handles simple
    key: value pairs and one level of nesting (e.g. links.github), but
    does not support list syntax or deeper nesting — install pyyaml for
    full YAML support.
    """
    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
        m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
        if not m:
            return {}
        try:
            import yaml
            loaded = yaml.safe_load(m.group(1))
            return loaded if isinstance(loaded, dict) else {}
        except ImportError:
            res: dict = {}
            current_key: str | None = None
            for line in m.group(1).split('\n'):
                if not line.strip() or line.strip().startswith('#'):
                    continue
                stripped = line.lstrip()
                indent = len(line) - len(stripped)
                if ':' not in stripped:
                    continue
                k, _, v = stripped.partition(':')
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if v.lower() == 'true': v = True  # type: ignore[assignment]
                elif v.lower() == 'false': v = False  # type: ignore[assignment]
                if indent == 0:
                    current_key = k
                    res[k] = v if v else {}
                elif current_key and isinstance(res.get(current_key), dict):
                    res[current_key][k] = v
            return res
    except Exception:
        return {}


def list_installed():
    manifest = load_manifest()
    if not manifest["installed"]:
        print("No skills installed.")
        return

    print(f"{'ID':<35} {'Installed':<25} {'Location'}")
    print("-" * 85)
    for entry in manifest["installed"]:
        loc = entry.get("localPath", "unknown")
        # Relative path for display
        try:
            rel_loc = os.path.relpath(loc)
        except Exception:
            rel_loc = loc
        h_color = get_harness_color(rel_loc)
        colored_loc = f"{_fg(*h_color)}{rel_loc}{_reset()}"
        print(f"{entry['id']:<35} {entry['installedAt'][:19]:<25} {colored_loc}")


def interactive_install(registry_path, location: str = "local"):
    """Display all available named skills and let the user pick which to install.

    Args:
        location: "local" (default, .agents/.claude) or "global" (~/.gaia/skills)
    """
    skills = list_available(registry_path)
    if not skills:
        print("No named skills found in registry.")
        return

    installed_ids = {e["id"] for e in load_manifest()["installed"]}

    print(f"\n{'#':<4} {'ID':<40} {'Name':<30} Lvl")
    print("─" * 85)
    for i, (sid, meta) in enumerate(skills, 1):
        name = meta.get("name") or sid.split("/", 1)[-1]
        level = meta.get("level", "?")
        marker = " ✓" if sid in installed_ids else "  "
        print(f"{i:<4}{marker} {sid:<38} {name:<30} {level}")

    print("\n✓ = already installed")
    loc_hint = "(global)" if location == "global" else "(local)"
    print(f"Enter numbers to install {loc_hint} (space or comma separated), or press Enter to cancel:")
    try:
        raw = input("> ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nCancelled.")
        return

    if not raw:
        print("Cancelled.")
        return

    tokens = re.split(r"[\s,]+", raw)
    selected = []
    for tok in tokens:
        if not tok:
            continue
        try:
            idx = int(tok) - 1
            if 0 <= idx < len(skills):
                selected.append(skills[idx][0])
            else:
                print(f"  Skipping out-of-range: {tok}")
        except ValueError:
            print(f"  Skipping invalid input: {tok}")

    if not selected:
        print("Nothing selected.")
        return

    print()
    for sid in selected:
        install_skill(sid, registry_path, location=location)
