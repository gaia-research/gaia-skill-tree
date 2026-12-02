"""The 4★+ live-usage gate (META.md section 2.4, founder ruling 2026-12-01).

META.md section 2.4 says "4★+ skills MUST have live, verifiable usage evidence";
seed evidence such as placeholder files in the Gaia repo is insufficient. The
founder ruling of 2026-12-01 makes that executable::

    4★+ passes live-usage iff the named record has ≥1 OWN evidence row:
      type ∈ {github-stars-own, repo-own, social-signal,
               npm-downloads, proxy-containment, benchmark-result}
      AND source not in the Gaia repo
    Inherited (generic / suite) rows never count.
    Self-attestation, repo, peer-review, arxiv: don't count.

This module is the single predicate every 4★+ raise path consults
(``gaia dev calibrate`` through ``_preflight_star_gate``) and that the Steward
``TrustCalibrationDriftSensor`` uses to cap its target level. It reads only the
record's own ``evidence`` list as written in its frontmatter; it never looks at
the merged (generic / suite) evidence context, so inherited rows cannot count.

"Source in the Gaia repo" means the source URL points at the Gaia repository
itself, in any of the forms GitHub serves it:

* host ``github.com`` / ``www.github.com`` (any path under the repo: root,
  ``blob/``, ``tree/``, ``raw/``, ``pull/``, ``issues/``, ``commit/`` ...);
* host ``raw.githubusercontent.com`` (``/<owner>/<repo>/<ref>/<path>``);
* host ``api.github.com`` (``/repos/<owner>/<repo>...``);
* host ``codeload.github.com`` (``/<owner>/<repo>/...``);
* the site GitHub Pages publishes from the repo's ``docs/``:
  ``gaiaskilltree.com`` and ``www.gaiaskilltree.com``.

The repository is matched as ``gaia-research/gaia-skill-tree`` or its former
name ``mbtiongson1/gaia-skill-tree`` (GitHub redirects the old name to the same
repository). Host, owner and repository compare case-insensitively; a trailing
``.git`` on the repository segment, a trailing slash, query and fragment are
ignored. Before matching, one trailing dot is stripped from the host
(``github.com.`` is ``github.com``), and the path is percent-decoded and its
dot segments resolved as a rooted POSIX path, so ``/gaia-research/%67aia-skill-tree``
is the Gaia repo and ``/gaia-research/gaia-skill-tree/../skill-cost`` is not. Lookalike hosts (``github.com.evil.example``) and other repositories
(``gaia-research/skill-cost``, a fork such as ``someone/gaia-skill-tree``, other
``*.gaiaskilltree.com`` sites published from other repositories) are not the
Gaia repo. A fork is a different repository and is judged as one.

A row with no usable source (missing, empty, not a string, or not an http(s)
URL) cannot be verified and does not count.
"""

from __future__ import annotations

import posixpath
from typing import Any
from urllib.parse import unquote, urlsplit

liveUsageEvidenceTypes = frozenset({
    "github-stars-own",
    "repo-own",
    "social-signal",
    "npm-downloads",
    "proxy-containment",
    "benchmark-result",
})

gaiaRepoSlugs = frozenset({
    "gaia-research/gaia-skill-tree",
    "mbtiongson1/gaia-skill-tree",
})

gaiaSiteHosts = frozenset({"gaiaskilltree.com", "www.gaiaskilltree.com"})

githubOwnerRepoHosts = frozenset({
    "github.com",
    "www.github.com",
    "raw.githubusercontent.com",
    "codeload.github.com",
})

liveUsageMinimumStars = 4


def normalisedHost(host: str) -> str:
    """Lower-case host with one trailing dot (a fully qualified name) removed."""

    host = host.lower()
    return host[:-1] if host.endswith(".") else host


def normalisedPathSegments(path: str) -> list[str]:
    """Path segments after percent-decoding and resolving ``.``/``..`` as a rooted path."""

    resolved = posixpath.normpath("/" + unquote(path))
    return [segment for segment in resolved.split("/") if segment]


def isGaiaRepoSource(source: Any) -> bool:
    """True when ``source`` is a URL inside the Gaia repository (see module doc)."""

    if not isinstance(source, str):
        return False
    try:
        parts = urlsplit(source.strip())
        host = normalisedHost(parts.hostname or "")
    except ValueError:
        return False
    if parts.scheme.lower() not in ("http", "https"):
        return False
    if host in gaiaSiteHosts:
        return True
    segments = normalisedPathSegments(parts.path)
    if host == "api.github.com":
        if len(segments) < 3 or segments[0].lower() != "repos":
            return False
        segments = segments[1:]
    elif host not in githubOwnerRepoHosts:
        return False
    if len(segments) < 2:
        return False
    owner = segments[0].lower()
    repo = segments[1].lower()
    if repo.endswith(".git"):
        repo = repo[: -len(".git")]
    return f"{owner}/{repo}" in gaiaRepoSlugs


def isVerifiableSource(source: Any) -> bool:
    """True when ``source`` is a non-empty http(s) URL with a host."""

    if not isinstance(source, str) or not source.strip():
        return False
    try:
        parts = urlsplit(source.strip())
        return parts.scheme.lower() in ("http", "https") and bool(parts.hostname)
    except ValueError:
        return False


def liveUsageRows(skill: Any) -> list[dict]:
    """The record's OWN evidence rows that satisfy the live-usage rule."""

    if not isinstance(skill, dict):
        return []
    rows = skill.get("evidence")
    if not isinstance(rows, list):
        return []
    return [
        row
        for row in rows
        if isinstance(row, dict)
        and not row.get("_autoDerived")
        and row.get("type") in liveUsageEvidenceTypes
        and isVerifiableSource(row.get("source"))
        and not isGaiaRepoSource(row.get("source"))
    ]


def passesLiveUsageGate(skill: Any) -> bool:
    """True when the named record carries at least one live-usage evidence row."""

    return bool(liveUsageRows(skill))


def liveUsageRequired(level: Any) -> bool:
    """True for a 4★+ level string (the levels the live-usage gate guards)."""

    return isinstance(level, str) and level[:1].isdigit() and int(level[0]) >= liveUsageMinimumStars


def liveUsageFix(skillId: str) -> str:
    """The actionable remediation printed when the gate refuses a raise."""

    return (
        "META.md §2.4 (founder ruling 2026-12-01) requires ≥1 own evidence row of type "
        + ", ".join(sorted(liveUsageEvidenceTypes))
        + " whose source is outside the Gaia repo (inherited generic/suite rows, self-attestation, "
        "repo, peer-review and arxiv do not count). Add one with "
        f"`gaia dev evidence {skillId} <url-outside-gaia-repo> --type repo-own --commits N --contributors N` "
        "(or the matching --type, e.g. github-stars-own / social-signal / npm-downloads), "
        "or calibrate to 3★ or lower. Lowering a level is always permitted."
    )
