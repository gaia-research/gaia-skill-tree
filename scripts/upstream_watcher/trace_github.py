"""
scripts.upstream_watcher.trace_github: read-only GitHub access for the upstream trace ledger (F9).

The trace reads seven kinds of fact, every one through a GET:

- ``repo``: ``GET /repos/{o}/{r}`` (follows a rename or transfer redirect; the returned ``id`` is the stable key)
- ``tree``: one recursive ``git/trees/{ref}`` listing (blob paths and SHAs)
- ``commits_for_path``: the newest commits that touched a path (``commits?path=&sha=``)
- ``commit``: a commit detail with its ``files[]`` (``status``, ``previous_filename``, ``patch``), following
  file pagination (300 files a page, 3000 in all)
- ``blob``: one blob's text by SHA (immutable, so the ledger caches it forever)
- ``owner_repos``: the owner's other repositories (cross-repo move candidates)
- ``code_search``: owner-scoped code search (candidates only, never proof)

plus ``contents`` for one path at a ref, used when a recursive tree comes back truncated.

Two transports share the endpoint logic. :class:`LiveTraceTransport` reads GitHub through
``scripts.lib.github_api.fetch_json`` (strict) and ``live.retry_transient``; :class:`FixtureTraceTransport` reads
recorded JSON keyed by endpoint, so tests never touch the network.

Failure classes, the same ones the watcher uses:

- HTTP 404 raises :class:`GhNotFound` (definitive absence; one 404 is still only a t0 probe step)
- a permanent refusal (451, 410, a repository-refusal 403) raises :class:`SuiteUnavailable`
- everything else (429, 5xx, a rate-limited 403, a timeout, an unparseable body) raises
  :class:`UnknownEvidenceError`: the trace marks the rows ``unobserved`` and never counts it as a 404
- a spent ``max_requests`` budget raises :class:`TraceBudgetExhausted` (an ``UnknownEvidenceError``)

Nothing here writes to GitHub.
"""

from __future__ import annotations

import base64
import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Protocol
from urllib.parse import quote

from scripts.lib.github_api import (
    GitHubFetchError,
    GitHubNotFound,
    fetch_json,
    is_permanent_unavailable,
)
from scripts.upstream_watcher.live import (
    GhNotFound,
    SuiteUnavailable,
    UnknownEvidenceError,
    retry_transient,
)

DEFAULT_MAX_REQUESTS = 800
COMMIT_FILES_PAGE = 300
COMMIT_FILES_MAX_PAGES = 10  # GitHub lists at most 3000 files for one commit
CODE_SEARCH_LIMIT = 10
CODE_SEARCH_SPACING_SECONDS = 7.0
COMMITS_PER_PATH = 100


class TraceBudgetExhausted(UnknownEvidenceError):
    """The run's ``max_requests`` budget is spent. Unfinished rows become ``unobserved``, never ``ok``."""


@dataclass
class TreeListing:
    """The blob entries of one recursive tree read. ``entries`` maps a path to its blob SHA."""

    sha: str | None
    truncated: bool
    entries: dict[str, str] = field(default_factory=dict)

    def skillPaths(self) -> list[str]:
        return sorted(p for p in self.entries if p == "SKILL.md" or p.endswith("/SKILL.md"))


class TraceTransport(Protocol):
    """What the trace runner needs from GitHub. Every method is a read."""

    requests: int
    budgetExhausted: bool

    def repo(self, owner: str, repo: str) -> dict: ...

    def tree(self, owner: str, repo: str, ref: str) -> TreeListing: ...

    def commits_for_path(self, owner: str, repo: str, path: str, ref: str, since: str | None = None) -> list[dict]: ...

    def commit(self, owner: str, repo: str, sha: str, stopAt: str | None = None, maxPages: int = ...) -> dict: ...

    def blob(self, owner: str, repo: str, sha: str) -> str: ...

    def contents(self, owner: str, repo: str, path: str, ref: str | None) -> dict: ...

    def owner_repos(self, owner: str) -> list[dict]: ...

    def code_search(self, q: str) -> list[dict]: ...


def treeEndpoint(owner: str, repo: str, ref: str) -> str:
    return f"repos/{owner}/{repo}/git/trees/{quote(ref, safe='')}?recursive=1"


def commitsEndpoint(owner: str, repo: str, path: str, ref: str, since: str | None = None) -> str:
    endpoint = f"repos/{owner}/{repo}/commits?path={quote(path, safe='/')}&sha={quote(ref, safe='')}&per_page={COMMITS_PER_PATH}"
    return endpoint + (f"&since={quote(since, safe='')}" if since else "")


def commitEndpoint(owner: str, repo: str, sha: str, page: int = 1) -> str:
    base = f"repos/{owner}/{repo}/commits/{sha}"
    return base if page == 1 else f"{base}?page={page}"


def decodeBlob(data: Any) -> str:
    """Return the text of a blob or contents response (base64 or utf-8 encoded)."""
    if not isinstance(data, dict):
        raise UnknownEvidenceError("blob response is not an object")
    content = data.get("content")
    if not isinstance(content, str):
        raise UnknownEvidenceError("blob response carries no content")
    if data.get("encoding") == "base64":
        try:
            return base64.b64decode(content).decode("utf-8", errors="replace")
        except ValueError as exc:
            raise UnknownEvidenceError(f"blob content is not valid base64: {exc}") from exc
    return content


class EndpointTransport:
    """The seven trace reads, written once over an abstract ``get(endpoint)``."""

    def __init__(self, maxRequests: int = DEFAULT_MAX_REQUESTS) -> None:
        if maxRequests < 1:
            raise ValueError("max_requests must be at least 1")
        self.maxRequests = maxRequests
        self.requests = 0
        self.budgetExhausted = False
        self.searches = 0

    # Subclasses implement one logical GET and call ``spend`` before every HTTP attempt it makes (retries included).
    def fetch(self, endpoint: str, allowList: bool) -> Any:  # pragma: no cover - abstract
        raise NotImplementedError

    def spend(self, endpoint: str) -> None:
        """Count one HTTP attempt against ``max_requests``; raise :class:`TraceBudgetExhausted` once it is spent."""
        if self.requests >= self.maxRequests:
            self.budgetExhausted = True
            raise TraceBudgetExhausted(f"request budget of {self.maxRequests} spent before {endpoint}")
        self.requests += 1

    def get(self, endpoint: str, allowList: bool = False) -> Any:
        return self.fetch(endpoint, allowList)

    def repo(self, owner: str, repo: str) -> dict:
        data = self.get(f"repos/{owner}/{repo}")
        if not isinstance(data, dict) or not data.get("full_name"):
            raise UnknownEvidenceError(f"repos/{owner}/{repo} returned no full_name")
        return data

    def tree(self, owner: str, repo: str, ref: str) -> TreeListing:
        data = self.get(treeEndpoint(owner, repo, ref))
        items = data.get("tree") if isinstance(data, dict) else None
        if not isinstance(items, list):
            raise UnknownEvidenceError(f"tree of {owner}/{repo}@{ref} returned no tree list")
        entries = {
            item["path"]: item.get("sha") or ""
            for item in items
            if isinstance(item, dict) and item.get("type") == "blob" and isinstance(item.get("path"), str)
        }
        return TreeListing(sha=data.get("sha"), truncated=bool(data.get("truncated")), entries=entries)

    def commits_for_path(self, owner: str, repo: str, path: str, ref: str, since: str | None = None) -> list[dict]:
        data = self.get(commitsEndpoint(owner, repo, path, ref, since), allowList=True)
        if not isinstance(data, list):
            raise UnknownEvidenceError(f"commit list for {owner}/{repo}:{path} is not a list")
        return [item for item in data if isinstance(item, dict)]

    def commit(self, owner: str, repo: str, sha: str, stopAt: str | None = None,
               maxPages: int = COMMIT_FILES_MAX_PAGES) -> dict:
        """A commit with its ``files[]``, following pagination. With ``stopAt``, pages stop once that path appears
        (as ``filename`` or ``previous_filename``); ``filesComplete`` says whether every page was read."""
        data = self.get(commitEndpoint(owner, repo, sha))
        if not isinstance(data, dict):
            raise UnknownEvidenceError(f"commit {owner}/{repo}@{sha} is not an object")
        files = list(data.get("files") or [])
        page = 1
        last = files

        def found() -> bool:
            return bool(stopAt) and any(
                isinstance(f, dict) and stopAt in (f.get("filename"), f.get("previous_filename")) for f in files
            )

        while len(last) >= COMMIT_FILES_PAGE and page < min(maxPages, COMMIT_FILES_MAX_PAGES) and not found():
            page += 1
            more = self.get(commitEndpoint(owner, repo, sha, page))
            last = list((more or {}).get("files") or []) if isinstance(more, dict) else []
            files.extend(last)
        merged = dict(data)
        merged["files"] = files
        merged["filesPaginated"] = page > 1
        merged["filesComplete"] = len(last) < COMMIT_FILES_PAGE
        return merged

    def blob(self, owner: str, repo: str, sha: str) -> str:
        return decodeBlob(self.get(f"repos/{owner}/{repo}/git/blobs/{sha}"))

    def contents(self, owner: str, repo: str, path: str, ref: str | None) -> dict:
        endpoint = f"repos/{owner}/{repo}/contents/{quote(path, safe='/')}"
        data = self.get(endpoint + (f"?ref={quote(ref, safe='')}" if ref else ""))
        if not isinstance(data, dict):
            raise UnknownEvidenceError(f"contents of {owner}/{repo}:{path} is not a file")
        return data

    def owner_repos(self, owner: str) -> list[dict]:
        data = self.get(f"users/{owner}/repos?per_page=100&sort=pushed", allowList=True)
        if not isinstance(data, list):
            raise UnknownEvidenceError(f"repository list of {owner} is not a list")
        return [item for item in data if isinstance(item, dict)]

    def code_search(self, q: str) -> list[dict]:
        if self.searches >= CODE_SEARCH_LIMIT:
            # An unavailable search is unknown evidence, never "no candidate" (a removal must not rest on it).
            raise UnknownEvidenceError(f"code search limit of {CODE_SEARCH_LIMIT} per run reached before {q!r}")
        self.searches += 1
        self.pace()
        data = self.get(f"search/code?q={quote(q, safe='')}&per_page=20")
        items = data.get("items") if isinstance(data, dict) else None
        return [item for item in items if isinstance(item, dict)] if isinstance(items, list) else []

    def pace(self) -> None:
        """Hook for code-search spacing; the fixture transport never sleeps."""


class LiveTraceTransport(EndpointTransport):
    """GET-only GitHub transport with the watcher's retry and fail-closed classification."""

    def __init__(
        self,
        token: str | None = None,
        maxRequests: int = DEFAULT_MAX_REQUESTS,
        *,
        fetcher: Callable[..., Any] | None = None,
        sleeper: Callable[[float], None] = time.sleep,
    ) -> None:
        super().__init__(maxRequests)
        self.token = token
        self.fetcher = fetcher or fetch_json
        self.sleeper = sleeper
        self.lastSearchAt: float | None = None

    def fetch(self, endpoint: str, allowList: bool) -> Any:
        def once() -> Any:
            self.spend(endpoint)  # every attempt, including each transient retry, counts against the budget
            return self.fetcher(endpoint, self.token, 20, strict=True, allow_list=allowList)

        try:
            return retry_transient(once)
        except GitHubNotFound as exc:
            raise GhNotFound(str(exc), "404") from exc
        except GitHubFetchError as exc:
            if is_permanent_unavailable(exc):
                raise SuiteUnavailable(str(exc), reason="permanent") from exc
            raise UnknownEvidenceError(f"{endpoint}: {exc}") from exc

    def pace(self) -> None:
        now = time.monotonic()
        if self.lastSearchAt is not None:
            wait = CODE_SEARCH_SPACING_SECONDS - (now - self.lastSearchAt)
            if wait > 0:
                self.sleeper(wait)
        self.lastSearchAt = time.monotonic()

    def rateLimitRemaining(self) -> int | None:
        """``GET /rate_limit`` does not count against the core quota. ``None`` when it cannot be read."""
        try:
            data = self.fetcher("rate_limit", self.token, 10, strict=True)
        except GitHubFetchError:
            return None
        core = ((data or {}).get("resources") or {}).get("core") or {}
        remaining = core.get("remaining")
        return remaining if isinstance(remaining, int) else None


class FixtureTraceTransport(EndpointTransport):
    """Recorded responses keyed by endpoint. A value ``{"__status__": N}`` replays an HTTP failure.

    ``root`` is one case directory or a parent of several; every ``endpoints.json`` below it is merged. An endpoint
    with no recording is unknown evidence (never a 404), so a missing fixture can only make a row ``unobserved``.
    """

    def __init__(self, root: str | Path, maxRequests: int = DEFAULT_MAX_REQUESTS, *, extra: dict | None = None) -> None:
        super().__init__(maxRequests)
        self.responses: dict[str, Any] = {}
        base = Path(root)
        files = [base] if base.is_file() else sorted(base.rglob("endpoints.json"))
        for path in files:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError(f"{path}: endpoints fixture must be an object")
            self.responses.update(data)
        if extra:
            self.responses.update(extra)
        self.calls: list[str] = []

    def fetch(self, endpoint: str, allowList: bool) -> Any:
        self.spend(endpoint)
        self.calls.append(endpoint)
        if endpoint not in self.responses:
            raise UnknownEvidenceError(f"no recorded response for {endpoint}")
        value = self.responses[endpoint]
        if isinstance(value, dict) and "__status__" in value:
            status = int(value["__status__"])
            if status == 404:
                raise GhNotFound(f"recorded HTTP 404 for {endpoint}", "404")
            exc = GitHubFetchError(
                f"recorded HTTP {status} for {endpoint}", status=status,
                headers=value.get("headers"), body=str(value.get("body", "")),
            )
            if is_permanent_unavailable(exc):
                raise SuiteUnavailable(str(exc), reason="permanent")
            raise UnknownEvidenceError(str(exc))
        return value

    def rateLimitRemaining(self) -> int | None:
        return None
