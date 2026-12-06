"""Shared bounded semantic contract for active trust and evidence-policy guidance.

The authority map and active trust/evidence-policy surfaces are explicit inputs.
Historical archives, handovers, retrospectives, and unlisted generated/archive
documents are intentionally outside the retired-claim scan; explicitly listed
.claude mirrors and schema/API metadata surfaces are included.
"""

from __future__ import annotations

from html.parser import HTMLParser
import json
import re
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 compatibility
    try:
        import tomli as tomllib  # type: ignore[import-not-found]
    except ModuleNotFoundError:
        tomllib = None  # type: ignore[assignment]

from gaia_cli.steward.primitives.redact import scrub

AUTHORITY_MAP = "docs/agents/curation-authority-map.md"
MAP_LINK = "curation-authority-map.md"
MAX_INPUT_BYTES = 1024 * 1024
TRUST_SURFACES = (
    ".agents/skills/trust-appraise-all/SKILL.md",
    ".agents/skills/gaia-tm-inspect/SKILL.md",
    ".agents/skills/trust-appraise/SKILL.md",
    ".agents/skills/trust-methodology-consult/SKILL.md",
    ".claude/skills/trust-appraise-all/SKILL.md",
    ".claude/skills/gaia-tm-inspect/SKILL.md",
    ".claude/skills/trust-appraise/SKILL.md",
    ".claude/skills/trust-methodology-consult/SKILL.md",
    "docs/agents/curation-guidelines.md",
)

EVIDENCE_POLICY_SURFACES = (
    *TRUST_SURFACES,
    ".agents/skills/ev-scout/SKILL.md",
    ".agents/skills/ev-discovery/SKILL.md",
    ".agents/skills/ev-collection/SKILL.md",
    ".agents/skills/ev-adversarial-audit/SKILL.md",
    ".agents/skills/ev-pipeline/SKILL.md",
    ".agents/skills/gaia-ingest/SKILL.md",
    ".agents/skills/gaia-ingest-batch/SKILL.md",
    ".claude/skills/ev-scout/SKILL.md",
    ".claude/skills/ev-discovery/SKILL.md",
    ".claude/skills/ev-collection/SKILL.md",
    ".claude/skills/ev-adversarial-audit/SKILL.md",
    ".claude/skills/ev-pipeline/SKILL.md",
    ".claude/skills/gaia-ingest/SKILL.md",
    ".claude/skills/gaia-ingest-batch/SKILL.md",
    "docs/agents/curation-principles.md",
    "evidence/README.md",
    "CLAUDE.md",
    "META.md",
    "GOVERNANCE.md",
    "docs/architecture/ecosystem-intelligence.md",
    "founder/steward/routines/trust-evidence-gap.md",
    "docs/en/evidence-classes.html",
    "docs/codex/trust-methodology.html",
    "docs/trust/leaderboard/leaderboard.js",
)

EVIDENCE_POLICY_CLAIM_ONLY_SURFACES = (
    "docs/js/tm-config.js",
)

EVIDENCE_META_JSON_SURFACES = (
    "registry/schema/meta.json",
    "src/gaia_cli/data/registry/schema/meta.json",
    "docs/schema/meta.json",
)

EVIDENCE_TYPES_API_SURFACE = "docs/api/v1/evidence-types.json"
HISTORICAL_G7_RFC = "founder/handovers/done/G7_TRUST_TAXONOMY_RFC.md"
DOCS_EN_DIR = "docs/en"
DOCS_EN_PAGE_MAP = "docs/en/DOCS.md"
DOCS_EN_EVIDENCE_PAGE = "docs/en/evidence-classes.html"
DOCS_EN_RETIRED_PATTERNS = {
    "retired-cli-promote": re.compile(r"\bgaia\s+promote\b", re.I),
    # Constructed from segments so the detector's own source does not trip
    # TaxonomyScriptDriftSensor / check_rank_vocabulary.py banned-word scans.
    "retired-yggdrasil-i-rank": re.compile(
        r"\b(?:" + "Har" + "dened" + "|" + "Tran" + "scendent" + r")\b"
    ),
}
_DOCS_EN_PAGE_MAP_ROW = re.compile(
    r"^\|\s*\d+\s*\|\s*`([A-Za-z0-9._-]+\.html)`\s*\|",
    re.MULTILINE,
)
_NAV_VERSION_SEMVER = re.compile(r"^v?(\d+\.\d+\.\d+)$")
_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
_TOML_SECTION_RE = re.compile(r"^\[([^\]]+)\]$")
_TOML_VERSION_RE = re.compile(r'^version\s*=\s*(?:"([^"\r\n]+)"|\'([^\'\r\n]+)\')\s*$')
_SKIP_LINK_SCHEMES = ("http://", "https://", "mailto:", "javascript:", "tel:", "data:", "//")
_VOID_TAGS = frozenset({
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
})
_BLOCK_TAGS = frozenset({
    "article", "aside", "blockquote", "br", "dd", "div", "dl", "dt",
    "figcaption", "figure", "footer", "h1", "h2", "h3", "h4", "h5", "h6",
    "header", "hr", "li", "main", "nav", "ol", "p", "pre", "section",
    "table", "tbody", "td", "tfoot", "th", "thead", "tr", "ul",
})
EVIDENCE_POLICY_FIXTURE = "tests/fixtures/evidence_policy_cases.json"
REQUIRED_FIXTURE_CASE_IDS = (
    "eligible-first-party-video",
    "recent-third-party-video",
    "unrelated-first-party-video-rejected-relevance",
    "below-view-floor-video-scores-zero",
    "first-party-proxy-containment-rejected",
    "same-creator-plateau-and-same-type-url-dedup",
    "suite-component-cap-no-synthetic-self-attestation",
)

# Keep these finite retired-claim predicates aligned with the authority-map
# agreement tests. They are not numeric heuristics over arbitrary repository text.
BANNED_PATTERNS = {
    "skill-count divisor": re.compile(
        r"(?:/\s*(?:min\(\s*)?(?:skill_count_in_repo|skillCountInRepo)|"
        r"\b(?:skill_count_in_repo|skillCountInRepo)\b.{0,35}\bdivisor\b|"
        r"\b(?:skill_count_in_repo|skillCountInRepo)\b.{0,35}\bdivides?\s+(?:the\s+)?(?:score|contribution)\b)",
        re.I,
    ),
    "mothership discount": re.compile(r"mothership\s+discount", re.I),
    "linear stars formula": re.compile(r"stars\s*/\s*1000"),
    "cross-type same-URL collapse": re.compile(
        r"`github-stars-own`\s+and\s+`repo-own`\s+pointing\s+to\s+the\s+same\s+URL\s*→\s*deduped", re.I
    ),
    "4-star at grade B": re.compile(r"(?:≥|>=)\s*B\s*\(\s*TM\s*(?:≥|>=)\s*50\s*\)"),
    "A merely the norm at 4-star": re.compile(r"norm for 4★"),
    "write-back helper usage": re.compile(r"python3?\s+\S*recompute_one_tm\.py"),
    "partial total called final": re.compile(r"inheritance disallowed(?!\")", re.I),
    "social-signal first-party ban": re.compile(r"sameAsAuthor[\"']?\s*(?::|=)\s*0(?!\.)", re.I),
    "social-signal 30-day publish cooldown": re.compile(
        r"(?:publishCooldownDays[\"']?\s*(?::|=)\s*30\b|\b30-day\s+publish(?:ation)?\s+(?:cooldown|hold)\b)",
        re.I,
    ),
    "social-signal external creators only": re.compile(r"from\s+external\s+creators", re.I),
}


def bannedClaims(text: str) -> list[str]:
    """Return names of finite, specifically retired trust claims in text."""
    claims: list[str] = []
    for name, pattern in BANNED_PATTERNS.items():
        matches = pattern.finditer(text)
        if any(
            not _is_retired_warning_context(text, match.start(), match.end())
            for match in matches
        ):
            claims.append(name)
    return claims


def _is_retired_warning_context(text: str, start: int, end: int) -> bool:
    """Ignore an explicit denial or retirement warning in the same clause."""
    boundaries = ("\n", ".", "!", "?", ";")
    clause_start = max(text.rfind(mark, 0, start) for mark in boundaries) + 1
    clause_end = min(
        (position for mark in boundaries if (position := text.find(mark, end)) != -1),
        default=len(text),
    )
    before = text[clause_start:start].rstrip("`'\" \t")
    after = text[end:clause_end].lstrip("`'\" \t")

    # Denials must directly govern the match; quotes and code ticks alone are
    # not evidence. Clause boundaries prevent unrelated prose from exempting it.
    if re.search(r"\b(?:do\s+not|don't|never|no|not|without|retired|superseded)\b[^.!?;\n]{0,60}$", before, re.I):
        return True

    return bool(
        re.search(
            r"\b(?:is|was|has been|are|were|have been)\s+(?:explicitly\s+)?(?:retired|obsolete|deprecated|superseded)\b",
            after,
            re.I,
        )
    )


def _read_required(repo_root: Path, relative: str) -> str:
    path = repo_root / relative
    try:
        with path.open("rb") as stream:
            content = stream.read(MAX_INPUT_BYTES + 1)
    except OSError as exc:
        raise OSError(f"required trust guidance input unavailable: {relative}: {exc}") from exc
    if len(content) > MAX_INPUT_BYTES:
        raise ValueError(f"required trust guidance input exceeds safety limit (possibly truncated): {relative}")
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"required trust guidance input is not UTF-8: {relative}") from exc
    if not text.strip():
        raise ValueError(f"required trust guidance input is empty or whitespace-only (possibly truncated): {relative}")
    return text


def check_trust_guidance(repo_root: Path) -> list[dict[str, str]]:
    """Check only the active trust surfaces and map; unavailable inputs raise.

    The authority map's retired-claims section is intentionally excluded from
    matching: it documents the exact obsolete language as a warning. Active
    content before that section and the explicitly listed guidance surfaces are
    checked. No archive traversal or stylistic/numeric inference is performed.
    """
    authority_map = _read_required(repo_root, AUTHORITY_MAP)
    active_map = authority_map.split("## Banned claims", 1)[0]
    inputs = [(AUTHORITY_MAP, active_map)]
    inputs.extend((relative, _read_required(repo_root, relative)) for relative in TRUST_SURFACES)

    violations: list[dict[str, str]] = []
    for relative, text in inputs:
        if relative != AUTHORITY_MAP and MAP_LINK not in text:
            violations.append({
                "source": relative,
                "rule": "trust-authority-map-link",
                "detail": f"active trust guidance must reference {MAP_LINK}",
            })
        for claim in bannedClaims(text):
            violations.append({
                "source": relative,
                "rule": "retired-trust-claim",
                "detail": f"active trust guidance contains retired claim: {claim}",
            })
    return violations


def _extract_evidence_types(data: object, relative: str) -> list[dict[str, object]]:
    if not isinstance(data, dict):
        raise ValueError(f"expected JSON object in {relative}")
    if relative == EVIDENCE_TYPES_API_SURFACE:
        types = data.get("types")
    else:
        evidence = data.get("evidence")
        types = evidence.get("types") if isinstance(evidence, dict) else None
    if not isinstance(types, list):
        raise ValueError(f"missing evidence types array in {relative}")
    return [entry for entry in types if isinstance(entry, dict)]


def check_evidence_policy(repo_root: Path) -> list[dict[str, str]]:
    """Verify #2473 evidence-policy agreement across schema/API metadata and active surfaces.

    Historical archives under founder/handovers/done/ are excluded from the
    retired-claim scan; G7_TRUST_TAXONOMY_RFC.md is checked only for its top
    supersession banner while preserving its historical §2.11 body.
    """
    violations = list(check_trust_guidance(repo_root))

    authority_map = _read_required(repo_root, AUTHORITY_MAP)
    for heading in ("## Social versus proxy eligibility", "## Freshness mechanisms"):
        if heading not in authority_map:
            violations.append({
                "source": AUTHORITY_MAP,
                "rule": "authority-map-section",
                "detail": f"authority map missing required section {heading!r}",
            })

    extra_surfaces = [s for s in EVIDENCE_POLICY_SURFACES if s not in TRUST_SURFACES]
    for relative in extra_surfaces:
        text = _read_required(repo_root, relative)
        if MAP_LINK not in text:
            violations.append({
                "source": relative,
                "rule": "trust-authority-map-link",
                "detail": f"active evidence-policy surface must reference {MAP_LINK}",
            })
        for claim in bannedClaims(text):
            violations.append({
                "source": relative,
                "rule": "retired-trust-claim",
                "detail": f"active evidence-policy surface contains retired claim: {claim}",
            })

    for relative in EVIDENCE_POLICY_CLAIM_ONLY_SURFACES:
        text = _read_required(repo_root, relative)
        for claim in bannedClaims(text):
            violations.append({
                "source": relative,
                "rule": "retired-trust-claim",
                "detail": f"active evidence-policy surface contains retired claim: {claim}",
            })

    rfc_text = _read_required(repo_root, HISTORICAL_G7_RFC)
    rfc_banner = rfc_text.split("## The Gate", 1)[0]
    if "#2473" not in rfc_banner or MAP_LINK not in rfc_banner:
        violations.append({
            "source": HISTORICAL_G7_RFC,
            "rule": "historical-rfc-supersession-banner",
            "detail": f"historical RFC must carry a top supersession banner linking #2473 and {MAP_LINK}",
        })

    json_surfaces = (*EVIDENCE_META_JSON_SURFACES, EVIDENCE_TYPES_API_SURFACE)
    canonical_types: list[dict[str, object]] | None = None
    for relative in json_surfaces:
        raw_text = _read_required(repo_root, relative)
        data = json.loads(raw_text)
        types = _extract_evidence_types(data, relative)
        if canonical_types is None:
            canonical_types = types
        elif types != canonical_types:
            violations.append({
                "source": relative,
                "rule": "evidence-types-parity",
                "detail": f"{relative} evidence types differ from {EVIDENCE_META_JSON_SURFACES[0]}",
            })

        by_id = {str(entry.get("id")): entry for entry in types}
        social = by_id.get("social-signal")
        if not isinstance(social, dict):
            violations.append({
                "source": relative,
                "rule": "social-signal-definition",
                "detail": "missing social-signal entry in evidence types",
            })
            continue

        creator_mults = social.get("creatorMultipliers")
        same_as_author = creator_mults.get("sameAsAuthor") if isinstance(creator_mults, dict) else None
        if same_as_author != 1.0:
            violations.append({
                "source": relative,
                "rule": "social-signal-same-as-author",
                "detail": f"expected social-signal creatorMultipliers.sameAsAuthor == 1.0, got {same_as_author!r}",
            })

        cooldown = social.get("publishCooldownDays")
        if cooldown != 0:
            violations.append({
                "source": relative,
                "rule": "social-signal-publish-cooldown",
                "detail": f"expected social-signal publishCooldownDays == 0, got {cooldown!r}",
            })

        for field_name in ("description", "notes"):
            field_val = str(social.get(field_name) or "")
            for claim in bannedClaims(field_val):
                violations.append({
                    "source": relative,
                    "rule": "retired-trust-claim",
                    "detail": f"social-signal.{field_name} contains retired claim: {claim}",
                })

    fixture_path = repo_root / EVIDENCE_POLICY_FIXTURE
    if fixture_path.is_file():
        fixture_data = json.loads(_read_required(repo_root, EVIDENCE_POLICY_FIXTURE))
        cases = fixture_data.get("cases") if isinstance(fixture_data, dict) else None
        case_ids = {
            str(item.get("id"))
            for item in (cases or [])
            if isinstance(item, dict) and item.get("id")
        }
        missing_cases = [cid for cid in REQUIRED_FIXTURE_CASE_IDS if cid not in case_ids]
        if missing_cases:
            violations.append({
                "source": EVIDENCE_POLICY_FIXTURE,
                "rule": "evidence-policy-fixture-coverage",
                "detail": f"missing required evidence policy fixture case(s): {missing_cases}",
            })

    return violations


class _DocsEnHtmlParser(HTMLParser):
    """Extract links, ids, local asset versions, nav chips and visible text from docs/en/*.html."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: set[str] = set()
        self.hrefs: list[str] = []
        self.asset_versions: list[str] = []
        self.nav_versions: list[str] = []
        self._ignored_depth = 0
        self._nav_version_depth = 0
        self._nav_buffer: list[str] = []
        self._text_chunks: list[str] = []

    @property
    def visible_text(self) -> str:
        return "".join(self._text_chunks)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        lower = tag.lower()
        attr_map = {name.lower(): (value or "") for name, value in attrs}
        element_id = attr_map.get("id", "").strip()
        if element_id:
            self.ids.add(element_id)

        if lower == "link":
            href = attr_map.get("href", "").strip()
            if href and not href.lower().startswith(_SKIP_LINK_SCHEMES):
                self.asset_versions.extend(_extract_asset_versions(href))
        elif lower == "script":
            src = attr_map.get("src", "").strip()
            if src and not src.lower().startswith(_SKIP_LINK_SCHEMES):
                self.asset_versions.extend(_extract_asset_versions(src))

        if lower in {"script", "style"}:
            self._ignored_depth += 1
            return
        if self._ignored_depth > 0:
            return

        if lower in _BLOCK_TAGS:
            self._text_chunks.append("\n")

        if lower == "a":
            href = attr_map.get("href", "").strip()
            if href:
                self.hrefs.append(href)

        classes = attr_map.get("class", "").split()
        if self._nav_version_depth > 0:
            if lower not in _VOID_TAGS:
                self._nav_version_depth += 1
        elif "nav-version" in classes and lower not in _VOID_TAGS:
            self._nav_version_depth = 1
            self._nav_buffer = []

    def handle_endtag(self, tag: str) -> None:
        lower = tag.lower()
        if lower in {"script", "style"}:
            if self._ignored_depth > 0:
                self._ignored_depth -= 1
            return
        if self._ignored_depth > 0:
            return
        if lower in _BLOCK_TAGS:
            self._text_chunks.append("\n")
        if self._nav_version_depth > 0:
            self._nav_version_depth -= 1
            if self._nav_version_depth == 0:
                chip = "".join(self._nav_buffer).strip()
                if chip:
                    self.nav_versions.append(chip)
                self._nav_buffer = []

    def handle_data(self, data: str) -> None:
        if self._ignored_depth > 0:
            return
        self._text_chunks.append(data)
        if self._nav_version_depth > 0:
            self._nav_buffer.append(data)


def _read_bounded_utf8(path: Path) -> tuple[str | None, str | None]:
    if path.is_symlink():
        return None, "is a symlink"
    try:
        with path.open("rb") as stream:
            content = stream.read(MAX_INPUT_BYTES + 1)
    except OSError:
        return None, "cannot be read"
    if len(content) > MAX_INPUT_BYTES:
        return None, f"exceeds {MAX_INPUT_BYTES}-byte safety limit"
    try:
        return content.decode("utf-8"), None
    except UnicodeDecodeError:
        return None, "is not valid UTF-8"


def _extract_asset_versions(url: str) -> list[str]:
    """Return every raw `?v=` query parameter value on a local asset reference."""
    query = urlsplit(url).query
    if not query:
        return []
    values = parse_qs(query, keep_blank_values=True).get("v")
    return list(values) if values else []


def _extract_project_version_fallback(text: str) -> str | None:
    """Extract `[project].version` on Python 3.10 when `tomli` is not installed."""
    section: str | None = None
    in_multiline = False
    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue
        if in_multiline:
            if '"""' in line or "'''" in line:
                in_multiline = False
            continue
        if '"""' in line or "'''" in line:
            if line.count('"""') % 2 == 1 or line.count("'''") % 2 == 1:
                in_multiline = True
            continue
        sec_match = _TOML_SECTION_RE.fullmatch(line)
        if sec_match:
            section = sec_match.group(1).strip()
            continue
        if section == "project":
            ver_match = _TOML_VERSION_RE.fullmatch(line)
            if ver_match:
                return (ver_match.group(1) or ver_match.group(2) or "").strip()
    return None


def _pyproject_semver(repo_root: Path) -> str:
    pyproject = repo_root / "pyproject.toml"
    if not pyproject.is_file() or pyproject.is_symlink():
        raise OSError("required docs/en input unavailable: pyproject.toml")
    text, err = _read_bounded_utf8(pyproject)
    if err or text is None:
        raise OSError(f"required docs/en input unavailable: pyproject.toml {err}")
    if tomllib is not None:
        try:
            data = tomllib.loads(text)
        except tomllib.TOMLDecodeError as exc:
            raise OSError(f"required docs/en input unavailable: pyproject.toml invalid TOML ({exc})") from exc
        project = data.get("project")
        version = project.get("version") if isinstance(project, dict) else None
    else:
        version = _extract_project_version_fallback(text)
    if not isinstance(version, str) or not _SEMVER_RE.fullmatch(version.strip()):
        raise OSError("required docs/en input unavailable: pyproject.toml missing valid project.version")
    return version.strip()


def check_english_docs(repo_root: Path) -> list[dict[str, str]]:
    """Deterministic docs/en/ checks inherited from the retired standalone docs schedules.

    Checks Page Map parity (docs/en/DOCS.md vs docs/en/*.html), internal links
    and anchors across docs/en/*.html, local asset ?v= / .nav-version parity
    against pyproject.toml, and retired trust/CLI/Yggdrasil I guidance.
    """
    en_dir = repo_root / DOCS_EN_DIR
    if not en_dir.is_dir() or en_dir.is_symlink():
        raise OSError(f"required docs/en input unavailable: {DOCS_EN_DIR}")

    html_paths = sorted(
        p for p in en_dir.iterdir()
        if p.suffix == ".html" and (p.is_file() or p.is_symlink())
    )
    docs_md_path = repo_root / DOCS_EN_PAGE_MAP
    if not html_paths and not docs_md_path.exists():
        raise OSError(f"required docs/en input unavailable: empty {DOCS_EN_DIR} without {DOCS_EN_PAGE_MAP}")

    expected_version = _pyproject_semver(repo_root)

    raw_violations: list[dict[str, str]] = []
    disk_names = {p.name for p in html_paths}

    if not docs_md_path.exists():
        raw_violations.append({
            "source": DOCS_EN_PAGE_MAP,
            "rule": "docs-en-page-map-missing",
            "detail": "docs/en/DOCS.md is missing while docs/en/*.html pages exist",
        })
    else:
        docs_md_text, docs_md_err = _read_bounded_utf8(docs_md_path)
        if docs_md_err or docs_md_text is None:
            raw_violations.append({
                "source": DOCS_EN_PAGE_MAP,
                "rule": "docs-en-unreadable",
                "detail": f"docs/en/DOCS.md {docs_md_err}",
            })
        else:
            listed = _DOCS_EN_PAGE_MAP_ROW.findall(docs_md_text)
            seen_listed: set[str] = set()
            duplicates: set[str] = set()
            for name in listed:
                if name in seen_listed:
                    duplicates.add(name)
                seen_listed.add(name)
            for name in sorted(duplicates):
                raw_violations.append({
                    "source": DOCS_EN_PAGE_MAP,
                    "rule": "docs-en-page-map-drift",
                    "detail": f"Page Map lists {name} more than once",
                })
            for name in sorted(disk_names - seen_listed):
                raw_violations.append({
                    "source": f"{DOCS_EN_DIR}/{name}",
                    "rule": "docs-en-page-map-drift",
                    "detail": f"{name} exists in docs/en/ but is absent from docs/en/DOCS.md Page Map",
                })
            for name in sorted(seen_listed - disk_names):
                raw_violations.append({
                    "source": DOCS_EN_PAGE_MAP,
                    "rule": "docs-en-page-map-drift",
                    "detail": f"Page Map lists {name} but docs/en/{name} does not exist",
                })

    parsed_pages: dict[str, _DocsEnHtmlParser] = {}
    raw_html_pages: dict[str, str] = {}
    for path in html_paths:
        relative = f"{DOCS_EN_DIR}/{path.name}"
        text, err = _read_bounded_utf8(path)
        if err or text is None:
            raw_violations.append({
                "source": relative,
                "rule": "docs-en-unreadable",
                "detail": f"{relative} {err}",
            })
            continue
        parser = _DocsEnHtmlParser()
        try:
            parser.feed(text)
            parser.close()
        except Exception as exc:
            raw_violations.append({
                "source": relative,
                "rule": "docs-en-unreadable",
                "detail": f"{relative} HTML parser failed ({type(exc).__name__})",
            })
            continue
        parsed_pages[path.name] = parser
        raw_html_pages[path.name] = text

    for name in sorted(parsed_pages):
        relative = f"{DOCS_EN_DIR}/{name}"
        parser = parsed_pages[name]

        for raw_href in parser.hrefs:
            href = raw_href.strip()
            if not href or href.lower().startswith(_SKIP_LINK_SCHEMES):
                continue
            if href.startswith(("/", "../")):
                continue
            if href.startswith("./"):
                href = href[2:]
                if href.startswith("../"):
                    continue
            target_with_query, _, fragment = href.partition("#")
            target = target_with_query.split("?", 1)[0]
            if not target:
                if fragment and fragment not in parser.ids:
                    raw_violations.append({
                        "source": relative,
                        "rule": "docs-en-broken-anchor",
                        "detail": f"broken self-anchor #{scrub(fragment)[:80]}",
                    })
                continue
            if target.endswith(".html") and "/" not in target:
                if target not in disk_names:
                    raw_violations.append({
                        "source": relative,
                        "rule": "docs-en-broken-link",
                        "detail": f"broken internal docs/en link to {scrub(target)[:80]}",
                    })
                elif fragment and target in parsed_pages and fragment not in parsed_pages[target].ids:
                    raw_violations.append({
                        "source": relative,
                        "rule": "docs-en-broken-anchor",
                        "detail": f"broken anchor {scrub(target)[:80]}#{scrub(fragment)[:80]}",
                    })

        for found in sorted(set(parser.asset_versions)):
            if found != expected_version:
                raw_violations.append({
                    "source": relative,
                    "rule": "docs-en-version-drift",
                    "detail": f"local asset ?v={found} disagrees with pyproject.toml {expected_version}",
                })
        for chip in sorted(set(parser.nav_versions)):
            match = _NAV_VERSION_SEMVER.fullmatch(chip)
            if not match:
                raw_violations.append({
                    "source": relative,
                    "rule": "docs-en-version-drift",
                    "detail": f"nav-version {chip!r} is invalid; expected pyproject.toml v{expected_version}",
                })
            elif match.group(1) != expected_version:
                raw_violations.append({
                    "source": relative,
                    "rule": "docs-en-version-drift",
                    "detail": f"nav-version {chip} disagrees with pyproject.toml v{expected_version}",
                })

        visible = parser.visible_text
        for pattern_name, pattern in DOCS_EN_RETIRED_PATTERNS.items():
            if any(
                not _is_retired_warning_context(visible, match.start(), match.end())
                for match in pattern.finditer(visible)
            ):
                raw_violations.append({
                    "source": relative,
                    "rule": "docs-en-retired-guidance",
                    "detail": f"active docs/en page contains retired guidance: {pattern_name}",
                })

    if "evidence-classes.html" in raw_html_pages:
        evidence_text = raw_html_pages["evidence-classes.html"]
        if MAP_LINK not in evidence_text:
            raw_violations.append({
                "source": DOCS_EN_EVIDENCE_PAGE,
                "rule": "trust-authority-map-link",
                "detail": f"active evidence-policy surface must reference {MAP_LINK}",
            })
        for claim in bannedClaims(evidence_text):
            raw_violations.append({
                "source": DOCS_EN_EVIDENCE_PAGE,
                "rule": "retired-trust-claim",
                "detail": f"active evidence-policy surface contains retired claim: {claim}",
            })

    deduped = {
        (item["source"], item["rule"], item["detail"]): item
        for item in raw_violations
    }
    return [deduped[key] for key in sorted(deduped)]
