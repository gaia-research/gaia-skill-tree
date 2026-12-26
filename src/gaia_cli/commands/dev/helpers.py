import argparse
import sys
import os
import json
import datetime
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable
from urllib.parse import urlparse

from gaia_cli.registry import (
    named_skills_index_path,
    registry_nodes_dir,
    named_skills_dir,
)
from gaia_cli.scanner import load_config
from gaia_cli.namedIdentity import (
    COLLISION_FIX,
    NAMED_SLUG_RE,
    identityProblem,
    validateContributor,
)


_GENERATED_PREFIXES = (
    "docs/",
    "skill-trees/",
    "registry/gaia.gexf",
    "registry/named-skills.json",
    "registry/combinations.md",
    "registry/registry.md",
    "registry/skill-sources.md",
)
_GENERATED_SUFFIXES = (
    ".gexf",
    ".svg",
    ".html",
)
_GENERATED_EXACT = {
    "uv.lock",
    "docs/css/tokens.css",
    "docs/tree.md",
}
_VERSION_FILES = {
    "pyproject.toml",
    "packages/cli-npm/package.json",
    "registry/gaia.json",
    "docs/graph/gaia.json",
}


# Not ``frozen=True``: Python assigns ``__traceback__`` on an exception that leaves a
# ``with`` block, which a frozen dataclass refuses, hiding the refusal. ``eq=False``
# keeps exceptions hashable and compared by identity.
@dataclass(eq=False)
class DevPreflightError(Exception):
    """A mutating `gaia dev` command would violate an invariant before writing."""

    message: str
    fix: str | None = None


def _format_dev_preflight_error(error: DevPreflightError) -> str:
    lines = [f"Error: {error.message}"]
    if error.fix:
        lines.append(f"Fix: {error.fix}")
    return "\n".join(lines)


def _fail_dev_preflight(message: str, *, fix: str | None = None) -> None:
    raise DevPreflightError(message=message, fix=fix)


def _run_dev_preflights(checks: Iterable[Callable[[], None]]) -> None:
    """Run all invariant checks and abort before any write if any fail."""
    failures = []
    for check in checks:
        try:
            check()
        except DevPreflightError as error:
            failures.append(error)

    for error in failures:
        print(_format_dev_preflight_error(error), file=sys.stderr)

    if failures:
        sys.exit(1)


def _preflight_named_status_identity(skill_id: str, meta: dict, args) -> None:
    new_status = getattr(args, "status", None)
    if new_status != "named":
        return
    if (
        meta.get("title")
        or meta.get("catalogRef")
        or getattr(args, "title", None)
        or getattr(args, "catalog_ref", None)
    ):
        return
    _fail_dev_preflight(
        f"status='named' requires 'title' or 'catalogRef' on {skill_id}.",
        fix=(
            f"Re-run `gaia dev update-named {skill_id} --status named "
            f"--title \"<lore title>\"` (or `--catalog-ref <slug>`) to satisfy "
            f"the schema constraint."
        ),
    )


def _preflight_starbar_blob_link(skill_id: str, skill_data: dict, level: str) -> None:
    three_star_plus = {"3★", "4★", "5★", "6★"}
    if level not in three_star_plus:
        return
    if skill_data.get("suiteComponents"):
        # Suite/fusion skills derive trust from their component skills, not a
        # personal repo (Curation Guidelines: "Skills with suiteComponents need
        # NO links.github of their own"). `gaia dev fuse` already creates such
        # skills at 3★+ without one; calibrate must accept the same shape on
        # recalibration (e.g. after a suiteComponents change shifts the grade).
        return
    github_url = (skill_data.get("links") or {}).get("github", "")
    if github_url and "/blob/" in github_url:
        return
    _fail_dev_preflight(
        f"Cannot calibrate {skill_id} to {level}: `links.github` is missing or not a `blob/` URL.",
        fix=(
            "The Star Bar (META.md §2.4) requires a verified GitHub blob URL for 3★+ skills. "
            f"Current value: {github_url!r}. Re-run `gaia dev update-named {skill_id} "
            "--github-link https://github.com/<owner>/<repo>/blob/<branch>/<path-to-skill>`."
        ),
    )


def _preflight_calibrate_status(skill_id: str, skill_data: dict, level: str) -> None:
    if level != "1★" and skill_data.get("status") == "awakened":
        _fail_dev_preflight(
            f"Cannot calibrate {skill_id} to {level}: skill has status='awakened'. "
            "Skills at 2★+ must have status='named'.",
            fix=(
                f"Promote the skill to 'named' first via `gaia dev update-named {skill_id} "
                "--status named --title '<title>'`."
            ),
        )


_STAR_GRADE_ORDER = {"ungraded": 0, "C": 1, "B": 2, "A": 3, "S": 4}


def _starNumber(level) -> int:
    if isinstance(level, str) and level[:1].isdigit():
        return int(level[0])
    return 0


def _preflight_star_gate(
    skill_id: str,
    skill_data: dict,
    level: str,
    registry_path,
    *,
    mergedMap: dict | None = None,
    originPool=None,
    creating: bool = False,
) -> None:
    """Refuse to set a level (4★+) whose Trust Magnitude / branch gate fails.

    A strict raise to a gated level is checked against live Trust Magnitude (never
    the cached frontmatter) and refused on failure. Re-asserting the current level
    only warns (evidence-only re-calibration stays possible). Lowering is
    unconditional.
    Unique branch (no ``suiteComponents``): 4★/5★ use
    ``promotion.checkUniqueBranchGate``. Suite branch: 4★ Extra needs Grade A
    (TM >= 100), 5★+ Ultimate needs Grade S (TM >= 250) plus the derived Origin on >=1
    ``suiteComponents`` (META.md section 4.2), held by the proposing contributor; no bucket-level
    Origin is required. Unique 4★/5★ need only to be their bucket's derived Origin. Every 4★+
    target, on either branch, also needs the META.md 2.4 live-usage evidence
    (``gaia_cli.liveUsage.passesLiveUsageGate``, founder ruling 2026-12-01): at least one
    OWN evidence row of a live-usage type whose source is outside the Gaia repo.
    Scope: 4★/5★ are fully gated; a 6★ target only enforces the Grade S floor and the
    live-usage gate -- `checkUniqueImpossibleGate` / `passesSuiteApexGate`
    are NOT enforced here.

    ``mergedMap`` / ``originPool`` let a read-only caller that already built the
    same ``buildMergedSkillMap(registry_path)`` context (the Steward trust sensor)
    reuse it; when omitted they are built here exactly as before.
    """
    target = _starNumber(level)
    # A prospective record carries its requested level, but does not yet hold it.
    current = 0 if creating else _starNumber(skill_data.get("level"))
    if target < 4 or target < current:
        return

    from gaia_cli.promotion import checkUniqueBranchGate
    from gaia_cli.registryMaps import buildMergedSkillMap
    from gaia_cli.trustMagnitude import computeTrustMagnitude, computeOverallTrustGradeFromSkill

    if mergedMap is None:
        mergedMap = buildMergedSkillMap(registry_path)
    tm = round(float(computeTrustMagnitude(skill_data, mergedMap)), 2)
    grade = computeOverallTrustGradeFromSkill(skill_data, mergedMap) or "ungraded"
    required = "A" if target == 4 else "S"
    problems = []
    if _STAR_GRADE_ORDER.get(grade, 0) < _STAR_GRADE_ORDER[required]:
        problems.append(f"Overall Trust Grade {grade} (TM {tm}) is below the required Grade {required}")

    # META.md 2.4 live-usage gate (founder ruling 2026-12-01): >=1 OWN evidence row of a
    # live-usage type whose source is outside the Gaia repo. Own rows only; inherited
    # generic/suite rows never count. One predicate: gaia_cli.liveUsage.
    from gaia_cli.liveUsage import liveUsageFix, passesLiveUsageGate

    liveUsageMissing = not passesLiveUsageGate(skill_data)
    if liveUsageMissing:
        problems.append(
            f"{level} requires live, verifiable usage evidence (META.md 2.4): {skill_id} has no own "
            "github-stars-own / repo-own / social-signal / npm-downloads / proxy-containment / "
            "benchmark-result evidence row whose source is outside the Gaia repo"
        )

    if originPool is None:
        from gaia_cli.origin import contenderPool
        originPool = contenderPool(registry_path, mergedMap)

    components = skill_data.get("suiteComponents") or []
    if components:
        branch = "Suite"
        if target >= 5:
            from gaia_cli.origin import contributorHoldsOriginIn
            # Origin is derived (highest merit per bucket, gaia_cli.origin): a
            # named component counts when it belongs to the proposer and is its
            # bucket's Origin; a generic component counts when the proposer's
            # skill is that bucket's Origin.
            holdsOrigin = contributorHoldsOriginIn(skill_data.get("contributor"), components, originPool)
            if not holdsOrigin:
                problems.append("5★+ Suite Ultimate requires the proposing contributor to hold Origin on at "
                                "least one suiteComponent (META.md 4.2)")
    else:
        branch = "Unique"
        if target in (4, 5):
            result = checkUniqueBranchGate(skill_data, level, mergedMap, mergedMap, originPool=originPool)
            if not result.get("originPresent"):
                problems.append(
                    f"{level} Unique requires being the Origin of its own generic bucket "
                    "(the highest-merit implementation by level, then TM; Origin is automatic)"
                )
            if result.get("branch") not in (None, "unique") and not problems:
                problems.append(f"skill resolves to branch '{result.get('branch')}' at {level}, not Unique")

    if problems and target == current:
        print(
            f"Warning: {skill_id} no longer satisfies the {level} gate ({branch} branch): "
            + "; ".join(problems) + ". Re-calibrating at the same level anyway.",
            file=sys.stderr,
        )
        return
    if problems:
        fix = (
            "Add the missing evidence through the matching `gaia dev` verb (Origin follows merit "
            "automatically), or calibrate to a level the gate allows. Lowering a level is always permitted."
        )
        if liveUsageMissing and len(problems) == 1:
            fix = liveUsageFix(skill_id)
        elif liveUsageMissing:
            fix += " Live-usage gate: " + liveUsageFix(skill_id)
        _fail_dev_preflight(
            f"Cannot set {skill_id} to {level} ({branch} branch): " + "; ".join(problems) + ".",
            fix=fix,
        )


def _preflight_url(value: str | None, flag: str) -> None:
    if not value:
        return
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        _fail_dev_preflight(
            f"{flag} must be an absolute http(s) URL; got {value!r}.",
            fix="Pass a full evidence URL such as https://example.com/path.",
        )


def _preflight_iso_timestamp(value: str | None, flag: str = "--timestamp") -> None:
    if value is None:
        return
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.datetime.fromisoformat(normalized)
    except ValueError:
        _fail_dev_preflight(
            f"{flag} must be ISO 8601 (for example 2026-03-01T00:00:00Z); got {value!r}."
        )
    if parsed.tzinfo is None:
        _fail_dev_preflight(
            f"{flag} must include a timezone (use Z for UTC); got {value!r}."
        )


def _preflight_non_negative(value, flag: str, *, allow_zero: bool = True) -> None:
    if value is None:
        return
    if value < 0 or (value == 0 and not allow_zero):
        comparator = ">= 0" if allow_zero else "> 0"
        _fail_dev_preflight(f"{flag} must be {comparator}; got {value!r}.")


def _preflight_evidence_static(args, valid_types: set[str] | list[str] | tuple[str, ...]) -> None:
    evidence_type = getattr(args, "evidence_type", None)
    valid_type_set = set(valid_types)
    if evidence_type is not None and evidence_type not in valid_type_set:
        valid_list = ", ".join(sorted(valid_type_set))
        _fail_dev_preflight(
            f"unknown evidence type '{evidence_type}'.",
            fix=f"Use one of: {valid_list}",
        )

    _preflight_url(getattr(args, "source", None), "source")

    trust_number = getattr(args, "trust", None)
    _preflight_non_negative(trust_number, "--trust")

    numeric_fields = (
        ("stars", "--stars", True),
        ("views", "--views", True),
        ("citations", "--citations", True),
        ("reviewers", "--reviewers", False),
        ("commits", "--commits", True),
        ("contributors", "--contributors", True),
        ("skill_count_in_repo", "--skill-count-in-repo", False),
        ("downloads", "--downloads", True),
        ("likes", "--likes", True),
        ("comments", "--comments", True),
        ("external_stars", "--external-stars", True),
    )
    for attr, flag, allow_zero in numeric_fields:
        _preflight_non_negative(getattr(args, attr, None), flag, allow_zero=allow_zero)

    # #1787: --downloads only makes sense for npm-downloads rows (its magnitude
    # driver); --likes/--comments only for social-signal or engagement rows.
    # Passing them against an unrelated type silently writes a dead field the
    # scoring formula never reads — surface that at write time, not later.
    if getattr(args, "downloads", None) is not None and evidence_type not in (None, "npm-downloads"):
        _fail_dev_preflight(
            f"`--downloads` is only valid with `--type npm-downloads`; got `--type {evidence_type}`.",
            fix="Use `--type npm-downloads`, or drop `--downloads` if this row is a different evidence type.",
        )
    for attr, flag in (("likes", "--likes"), ("comments", "--comments")):
        if getattr(args, attr, None) is not None and evidence_type not in (None, "social-signal", "engagement"):
            _fail_dev_preflight(
                f"`{flag}` is only valid with `--type social-signal` or `--type engagement`; got `--type {evidence_type}`.",
                fix=f"Use `--type social-signal` or `--type engagement`, or drop `{flag}` if this row is a different evidence type.",
            )
    for attr, flag in (("creator_relation", "--creator-relation"), ("relevance_note", "--relevance-note")):
        if getattr(args, attr, None) is not None and evidence_type not in (None, "social-signal"):
            _fail_dev_preflight(
                f"`{flag}` is only valid with `--type social-signal`; got `--type {evidence_type}`.",
                fix=f"Use `--type social-signal`, or drop `{flag}` if this row is a different evidence type.",
            )
    for attr, flag in (("creator", "--creator"), ("relevance_note", "--relevance-note")):
        val = getattr(args, attr, None)
        if val is not None and not str(val).strip():
            _fail_dev_preflight(
                f"`{flag}` must be a non-empty string.",
                fix=f"Provide a non-empty value for `{flag}`.",
            )
    ext_stars = getattr(args, "external_stars", None)
    if ext_stars is not None:
        if evidence_type not in (None, "proxy-containment"):
            _fail_dev_preflight(
                f"`--external-stars` is only valid with `--type proxy-containment`; got `--type {evidence_type}`.",
                fix="Use `--type proxy-containment`, or drop `--external-stars` if this row is a different evidence type.",
            )
        if int(ext_stars) < 10_000:
            _fail_dev_preflight(
                f"`--external-stars` must be >= 10000 for proxy-containment; got {ext_stars!r}.",
                fix="Proxy-containment requires an external container repository with at least 10,000 stars.",
            )

    percentile = getattr(args, "percentile", None)
    if percentile is not None and not (0 <= int(percentile) <= 100):
        _fail_dev_preflight(f"`--percentile` must be in range 0-100; got {percentile!r}.")

    required_payloads = {
        # Sprint D W2a (#904): --percentile is optional for benchmark-result
        # post-hardening. The 8 reproducibility-fingerprint fields (enforced
        # by _preflight_benchmark_row in evidence.py) drive the credibility
        # of the row; percentile only feeds the magnitude formula and is now
        # additive.
        "peer-review": (("reviewers", "--reviewers <count>"),),
    }
    if evidence_type in required_payloads:
        missing = [flag for attr, flag in required_payloads[evidence_type] if getattr(args, attr, None) is None]
        if missing:
            _fail_dev_preflight(
                f"`--type {evidence_type}` requires {', '.join(missing)}.",
                fix="Provide the required numeric payload so the evidence row can produce a non-zero artifact score.",
            )

    index = getattr(args, "index", None)
    if evidence_type == "proxy-containment" and index is None and getattr(args, "external_stars", None) is None:
        _fail_dev_preflight(
            "`--type proxy-containment` requires --external-stars <count>.",
            fix="Provide the external repository star count via --external-stars <count>.",
        )

    for attr, flag in (("date", "--date"), ("source_started_at", "--source-started-at")):
        value = getattr(args, attr, None)
        if value is None:
            continue
        try:
            datetime.date.fromisoformat(value)
        except ValueError:
            _fail_dev_preflight(f"{flag} must be ISO YYYY-MM-DD; got '{value}'.")

    patch_fields = (
        "trust",
        "evidence_type",
        "notes",
        "evaluator",
        "date",
        "stars",
        "views",
        "downloads",
        "likes",
        "comments",
        "creator",
        "creator_relation",
        "relevance_note",
        "external_stars",
        "citations",
        "reviewers",
        "commits",
        "contributors",
        "skill_count_in_repo",
        "percentile",
        "source_started_at",
    )
    if index is not None and not any(getattr(args, field, None) is not None for field in patch_fields):
        _fail_dev_preflight(
            "--index requires at least one update field.",
            fix="Pass one of --trust, --type, --notes, --date, --source-started-at, or a numeric payload flag.",
        )


# ---------------------------------------------------------------------------
# Sprint D W2a (#904) — benchmark-result CLI Pre-Flight.
#
# Enforces the invariants that registry/schema/evidence/benchmark-result.schema.json
# would otherwise only catch at `gaia validate` time. Following the CLI Pre-Flight
# Rule (root CLAUDE.md): the CLI is the canonical mutation interface — if it lets
# a bad state through, the gap is the bug.
# ---------------------------------------------------------------------------

_BENCHMARK_ID_PATTERN = re.compile(
    r"^[a-z][a-z0-9\-_/]*@v?\d+(\.\d+)?(\.\d+)?(-[a-z0-9\-_.]+)?$"
)
_HASH_PATTERN = re.compile(r"^[0-9a-f]{64}$")
_ALLOWED_PROVENANCE = (
    "verified",
    "reported",
    "rejected",
    "verifier-attested",
    "ci-reproduced",
    "mirrored",
    "pending",
)
_ALLOWED_UNITS = ("pct", "pass@1", "pass@10", "bleu", "f1", "accuracy", "elo", "raw")
_VERIFIED_BENCHMARK_PROVENANCE = {"verified", "ci-reproduced", "verifier-attested"}
_REPORTED_BENCHMARK_PROVENANCE = {"reported", "mirrored"}


def _findBenchmarkResultSchema() -> Path | None:
    """Locate registry/schema/evidence/benchmark-result.schema.json.

    Mirrors the repo-root-or-bundled lookup pattern used by leveling.py and
    promotion.py. Returns None if neither location has the file so the caller
    can fall back to the in-file semantic checks (which cover the same
    invariants — the JSON Schema pass is a belt-and-braces layer).
    """
    candidates = [
        Path(__file__).resolve().parents[3] / "registry" / "schema" / "evidence" / "benchmark-result.schema.json",
        Path(__file__).resolve().parents[2] / "data" / "registry" / "schema" / "evidence" / "benchmark-result.schema.json",
    ]
    for path in candidates:
        if path.is_file():
            return path
    return None


def _preflight_benchmark_row(evidence: dict) -> None:
    """Validate a fully-assembled benchmark-result evidence dict before write.

    Fires ONLY when ``evidence['type'] == 'benchmark-result'``; caller is
    responsible for the discriminator check. Runs three layers:

    1. JSON Schema validation against the standalone sub-schema (if the
       bundled copy is reachable), which catches shape, required fields,
       and pattern violations wholesale.
    2. Semantic checks the schema cannot express as a single error message:
       provenance must not be `self-attested`; benchmarkId and unit are always
       checked; verified-lane rows additionally require runAt, datasetHash, and
       benchmarkInputHash with actionable field-specific errors.
    3. Existence-of-required-fields fallback for the case where the schema
       file cannot be located (defensive; keeps the CLI safe even when the
       bundled snapshot is stale).
    """
    if evidence.get("type") != "benchmark-result":
        return

    common_required = (
        "benchmarkId",
        "score",
        "unit",
        "provenance",
    )
    missing = [name for name in common_required if name not in evidence]
    provenance = evidence.get("provenance")
    if provenance in _VERIFIED_BENCHMARK_PROVENANCE:
        missing.extend(name for name in ("runAt", "attestor", "datasetHash", "benchmarkInputHash") if name not in evidence)
    elif provenance in _REPORTED_BENCHMARK_PROVENANCE:
        missing.extend(name for name in ("attestor",) if name not in evidence)
    if missing:
        flag_hints = {
            "benchmarkId": "--benchmark-id humaneval@v1.0",
            "score": "--score <number>",
            "unit": "--unit pass@1",
            "runAt": "--run-at 2026-07-05T12:00:00Z",
            "provenance": "--provenance ci-reproduced",
            "attestor": "--attestor <handle-or-workflow-url>",
            "datasetHash": "--dataset-hash <64-char-sha256>",
            "benchmarkInputHash": "--benchmark-input-hash <64-char-sha256>",
        }
        hint_list = " ".join(flag_hints[name] for name in missing)
        _fail_dev_preflight(
            f"`--type benchmark-result` requires: {', '.join(missing)}.",
            fix=(
                "Provide benchmarkId, score, unit, and provenance. Verified rows also need\n"
                "    the reproducibility fingerprint; reported rows need only an attestor/source.\n"
                f"    Example flags: {hint_list}"
            ),
        )

    provenance = evidence["provenance"]
    if provenance == "self-attested":
        _fail_dev_preflight(
            "provenance='self-attested' is FOREVER rejected for benchmark-result rows.",
            fix=(
                "Use --provenance verified (CI-reproduced or verifier-attested),\n"
                "    --provenance reported (public claim approved by the human gate),\n"
                "    or --provenance rejected for blacklisted/disputed rows. Legacy aliases\n"
                "    ci-reproduced, verifier-attested, mirrored, and pending are accepted."
            ),
        )
    if provenance not in _ALLOWED_PROVENANCE:
        _fail_dev_preflight(
            f"--provenance {provenance!r} is not a recognised value.",
            fix=f"Use one of: {', '.join(_ALLOWED_PROVENANCE)}.",
        )

    benchmark_id = evidence["benchmarkId"]
    if not _BENCHMARK_ID_PATTERN.match(benchmark_id):
        _fail_dev_preflight(
            f"--benchmark-id {benchmark_id!r} does not match the semver-ish pattern.",
            fix=(
                "Expected form '<name>@<version>' or '<name>/<subset>@<version>' —\n"
                "    for example humaneval@v1.0, humaneval/python@v1.0,\n"
                "    swe-bench_verified@1.0, or mmlu-5shot@2024-03."
            ),
        )

    unit = evidence["unit"]
    if unit not in _ALLOWED_UNITS:
        _fail_dev_preflight(
            f"--unit {unit!r} is not in the frozen unit enum.",
            fix=f"Use one of: {', '.join(_ALLOWED_UNITS)}. Extending this list is a major schema bump.",
        )

    for field, flag in (("datasetHash", "--dataset-hash"), ("benchmarkInputHash", "--benchmark-input-hash")):
        value = evidence.get(field)
        if value is None and provenance not in _VERIFIED_BENCHMARK_PROVENANCE:
            continue
        if not isinstance(value, str) or not _HASH_PATTERN.match(value):
            _fail_dev_preflight(
                f"{flag} must be a 64-char lowercase hex SHA-256 digest; got {value!r}.",
                fix=(
                    f"Compute the digest of the raw dataset (for {flag}) or of\n"
                    "    (dataset + prompt template + harness config) for --benchmark-input-hash.\n"
                    "    Example: python -c \"import hashlib; print(hashlib.sha256(open('data.jsonl','rb').read()).hexdigest())\"."
                ),
            )

    run_at = evidence.get("runAt")
    if run_at is None and provenance not in _VERIFIED_BENCHMARK_PROVENANCE:
        pass
    else:
        if not isinstance(run_at, str):
            _fail_dev_preflight(
                f"--run-at must be an ISO 8601 date-time string; got {type(run_at).__name__}."
            )
        normalized = run_at[:-1] + "+00:00" if run_at.endswith("Z") else run_at
        try:
            parsed = datetime.datetime.fromisoformat(normalized)
        except ValueError:
            _fail_dev_preflight(
                f"--run-at {run_at!r} is not a valid ISO 8601 date-time.",
                fix="Use the form 2026-07-05T12:00:00Z (Z or explicit timezone required).",
            )
        else:
            if parsed.tzinfo is None:
                _fail_dev_preflight(
                    f"--run-at {run_at!r} is missing a timezone offset.",
                    fix="Append Z for UTC or an explicit +HH:MM offset.",
                )

    attestor = evidence.get("attestor")
    if provenance in (_VERIFIED_BENCHMARK_PROVENANCE | _REPORTED_BENCHMARK_PROVENANCE):
        if not isinstance(attestor, str) or not attestor.strip():
            _fail_dev_preflight(
                "--attestor must be a non-empty string for verified/reported benchmark rows.",
                fix=(
                    "For verified: pass the verifier username or workflow run URL + commit SHA.\n"
                    "    For reported: pass the public claim or leaderboard URL."
                ),
            )

    schema_path = _findBenchmarkResultSchema()
    if schema_path is None:
        return
    try:
        import jsonschema  # type: ignore
    except ImportError:
        return
    with open(schema_path, "r", encoding="utf-8") as f:
        sub_schema = json.load(f)
    validator = jsonschema.Draft7Validator(sub_schema)
    errors = sorted(validator.iter_errors(evidence), key=lambda e: e.path)
    if errors:
        first = errors[0]
        location = ".".join(str(p) for p in first.path) or "<root>"
        _fail_dev_preflight(
            f"benchmark-result schema violation at {location}: {first.message}",
            fix=(
                "See registry/schema/evidence/benchmark-result.schema.json for the\n"
                "    full field contract. Every field is documented inline."
            ),
        )


def _preflight_evidence_index_bounds(skill_id: str, ev_list: list, index: int | None) -> None:
    if index is None:
        return
    if index < 0 or index >= len(ev_list):
        _fail_dev_preflight(
            f"Evidence index {index} out of range for skill '{skill_id}' ({len(ev_list)} entries).",
            fix="Use a valid zero-based --index value or omit --index to append new evidence.",
        )


def _preflight_duplicate_evidence_source(
    skill_id: str,
    ev_list: list,
    source: str | None,
    evidence_type: str | None = None,
    index: int | None = None,
) -> None:
    """Warn when the new entry's (type, url) key already exists.

    Same-source dedup (trustMagnitude.py::_dedupeSameSource) is (type, url)-keyed —
    cross-type rows at the same URL never collapse into each other, only two rows
    of the SAME type at the SAME url do. Only warn when both match; a same-URL
    different-type entry (e.g. repo-own + github-stars-own at one repo) is normal
    and does not risk dedup collapse.

    ``index`` is the row an ``--index N`` call rewrites in place. That row is
    the one being refreshed, not a second copy, so it is left out (#2594).
    """
    if not source:
        return
    sameUrl = [
        entry
        for position, entry in enumerate(ev_list or [])
        if entry.get("source") == source and position != index
    ]
    if evidence_type is not None:
        duplicates = [entry for entry in sameUrl if entry.get("type") == evidence_type]
    else:
        # Type unknown at call site — fall back to same-URL as a conservative signal.
        duplicates = sameUrl
    if duplicates:
        plural = "entry" if len(duplicates) == 1 else "entries"
        print(
            f"Warning: {skill_id} already has {len(duplicates)} evidence {plural} at {source} "
            f"of the same type{f' ({evidence_type})' if evidence_type else ''}; "
            "same-source dedup ((type, url)-keyed) will collapse to the higher-scoring entry.",
            file=sys.stderr,
        )


def _preflight_verify_evidence(skill_id: str, ev_list: list, index: int, *, is_dispute: bool, source: str | None) -> None:
    _preflight_evidence_index_bounds(skill_id, ev_list, index)
    _preflight_url(source, "--source")
    entry = ev_list[index]
    if is_dispute:
        if entry.get("disputed") is True:
            _fail_dev_preflight(
                f"Evidence index {index} for '{skill_id}' is already disputed.",
                fix="Choose a different evidence index or omit duplicate dispute attempts.",
            )
    elif entry.get("verified") is True and entry.get("disputed") is not True:
        _fail_dev_preflight(
            f"Evidence index {index} for '{skill_id}' is already verified.",
            fix="Use --dispute to change the status, or choose an unverified evidence row.",
        )


def _run_docs_build(registry_path) -> None:
    import gaia_cli.commands.dev as dev
    patched = getattr(dev, "_run_docs_build", None)
    if patched and patched is not _run_docs_build:
        patched(registry_path)
        return

    cmd = [sys.executable, "-m", "gaia_cli"]
    if registry_path:
        cmd += ["--registry", str(registry_path)]
    cmd += ["dev", "docs"]
    try:
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as exc:
        # The mutation that asked for this rebuild is already on disk. Say so
        # and keep the non-zero status instead of surfacing a traceback; the
        # failing steps were printed by the build above (#2498).
        print(
            "Error: the registry change was written, but regenerating the docs failed "
            "(failing steps are listed above). Fix the cause, then run `gaia dev docs`.",
            file=sys.stderr,
        )
        raise SystemExit(exc.returncode or 1) from exc


def _add_restamp_flag(parser) -> None:
    """Attach the opt-out for the event-driven Trust Magnitude restamp (#1642).

    An evidence mutation restamps only the derived trust stamp of the skills it
    affected, and only when that is a pure recomputation (the computed grade
    still agrees with the stored star level). ``--no-restamp`` leaves the stamps
    stale for the periodic reconciliation to report; it never weakens a gate.
    """
    parser.add_argument(
        "--no-restamp",
        dest="no_restamp",
        action="store_true",
        help="Do not restamp the derived trustMagnitude stamps of the skills this evidence change affects "
             "(default: restamp them when the refresh is recomputation-only; the star level is never written)",
    )


class TypedNoBuild(argparse.Action):
    """``--no-build``, remembering that it was typed: ``no_build`` is also the default."""

    def __init__(self, option_strings, dest, **kwargs):
        super().__init__(option_strings, dest, nargs=0, **kwargs)

    def __call__(self, parser, namespace, values, option_string=None):
        setattr(namespace, self.dest, True)
        namespace.noBuildTyped = True


def _add_build_flags(parser, verb: str) -> None:
    """Attach the standard docs-rebuild opt-in/opt-out flags to a mutating dev parser.

    Docs rebuild is now OPT-IN: ``no_build`` defaults to True so a mutating
    ``gaia dev`` subcommand writes without triggering the (slow) ``gaia dev docs``
    regeneration unless the caller passes ``--build``.  ``--no-build`` spells out that
    default.  Only ``update-named`` looks at whether it was typed: see
    ``isDocsLinkOnly`` in ``named.py``.

    ``verb`` is a short present-tense phrase (e.g. "adding") for the help text.
    """
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--build",
        dest="no_build",
        action="store_false",
        help=f"Rebuild docs and graph assets after {verb} (opt-in; slower)",
    )
    group.add_argument(
        "--no-build",
        dest="no_build",
        action=TypedNoBuild,
        help=f"Skip rebuilding docs and graph assets after {verb} (default)",
    )
    parser.set_defaults(no_build=True)



def _get_contributor():
    """Resolve the acting operator for timeline events.

    Order: `.gaia/config.json` (`gaiaUser` / `username`), then ``GITHUB_ACTOR``
    (CI; ``*[bot]`` actors kept as-is), then the GitHub login in a noreply
    ``git config user.email``, then ``"unknown"``. The git remote owner is never
    used: it names the org, not the actor.
    """
    config = load_config() or {}
    configured = config.get("gaiaUser") or config.get("username")
    if configured:
        return configured
    actor = (os.environ.get("GITHUB_ACTOR") or "").strip()
    if actor:
        return actor
    try:
        result = subprocess.run(
            ["git", "config", "user.email"], capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            match = re.match(
                r"^(?:\d+\+)?([^@]+)@users\.noreply\.github\.com$", result.stdout.strip()
            )
            if match:
                return match.group(1)
    except (OSError, subprocess.SubprocessError, UnicodeDecodeError):
        pass
    return "unknown"


def _is_verifier(username, registry_path=".") -> bool:
    """Check if the user holds at least one 4★ skill implementation."""
    index_path = named_skills_index_path(registry_path)
    if not os.path.exists(index_path):
        return False
    try:
        with open(index_path, "r", encoding="utf-8") as f:
            index = json.load(f)
        for entries in index.get("buckets", {}).values():
            for e in entries:
                if e.get("contributor") == username:
                    level = e.get("level", "2★")
                    if level and level[0].isdigit() and int(level[0]) >= 4:
                        return True
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return False


def _confirm_destructive(message: str, args) -> None:
    """Prompt for confirmation before a destructive operation.

    Skipped when ``args.yes`` is True.  In non-interactive contexts (CI, piped
    stdin) ``confirm()`` returns the default value (False), so automation MUST
    pass ``--yes`` explicitly to avoid an implicit abort.
    """
    if getattr(args, "yes", False):
        return
    from gaia_cli.interactive import confirm
    if not confirm(message, default=False):
        print("Aborted.")
        sys.exit(0)


def _parse_md(path):
    import yaml
    from gaia_cli.frontmatter import splitRecordFences

    # utf-8-sig: a BOM record is the record it is, never an unfenced empty one.
    frontmatter, body = splitRecordFences(path.read_text(encoding="utf-8-sig"))
    if frontmatter is None:
        return {}, body
    meta = yaml.safe_load(frontmatter)
    # Only empty frontmatter is an empty mapping; [] or false stays visibly wrong.
    return ({} if meta is None else meta), body


def serializeMarkdown(meta, body) -> str:
    """Shared legacy/transaction serializer; no canonical write side effects."""
    import yaml
    if body and not body.startswith("\n"):
        body = "\n" + body  # the closing fence must be a whole line
    return "---\n" + yaml.dump(meta, sort_keys=False, allow_unicode=True) + "---" + body


def _write_md(path, meta, body) -> None:
    from gaia_cli.canonicalTransaction import guardCanonicalPath
    with guardCanonicalPath(path):
        path.write_text(serializeMarkdown(meta, body), encoding="utf-8")


def readNamedId(path):
    """Return a named record's ``id``, or raise ``ValueError`` when unreadable."""
    import yaml

    try:
        meta, _ = _parse_md(path)
    except (OSError, UnicodeDecodeError, ValueError, yaml.YAMLError) as error:
        raise ValueError(f"{type(error).__name__}: {error}".splitlines()[0]) from error
    if not isinstance(meta, dict):
        raise ValueError("frontmatter is not a YAML mapping")
    return meta.get("id")


def _find_named_file(named_dir, skill_id):
    """Locate the named record whose frontmatter ``id`` is ``skill_id``.

    One malformed record must not stop lookups of other ids (#2608). The
    conventional ``<owner>/<slug>.md`` path is tried first, and unreadable
    records are skipped during the scan. The lookup never exits: it returns
    ``None`` when the id is not among the readable records, so existence probes
    (rename to a new id, timeline, fuse) keep working. When records were
    skipped, a stderr warning names each one, because the target may be among
    them and the caller's own "not found" message would otherwise mislead.
    """
    named_dir = Path(named_dir)
    if not isinstance(skill_id, str) or not skill_id:
        return None
    root = named_dir.resolve()
    conventional = named_dir / f"{skill_id}.md"
    if conventional.resolve().is_relative_to(root) and conventional.is_file():
        try:
            if readNamedId(conventional) == skill_id:
                return conventional
        except ValueError:
            pass  # the scan below records it as unreadable
    unreadable = []
    for p in sorted(named_dir.glob("**/*.md")):
        try:
            if readNamedId(p) == skill_id:
                return p
        except ValueError as error:
            unreadable.append((p, str(error)))
    if unreadable:
        print(
            f"Warning: {len(unreadable)} named record(s) could not be parsed and were "
            f"skipped while looking up '{skill_id}':",
            file=sys.stderr,
        )
        for path, reason in unreadable:
            print(f"  {path}: {reason}", file=sys.stderr)
        print(
            "Fix: restore the listed file(s) from git (`git restore <path>`) or repair "
            "the YAML frontmatter (a mapping between '---' fences), then rerun the command.",
            file=sys.stderr,
        )
    return None


# The freeze stamps gaia_cli.frozen reads although the named schema does not declare them.
freezeStampRules = {"frozen": {"type": "boolean"}, "frozenAt": {"type": "string", "pattern": r"\S"}}


def headerHidesText(header: str) -> bool:
    """True when YAML would skip or swallow a line of ``header`` that may have been a key.

    That is a comment, a block scalar, or a quoted value that runs on over a line at
    the left margin or the start of a timeline event. A damaged byte can make each of
    them, and the key is then gone without a trace. ``gaia dev`` writes no comments
    and no block scalars, and it indents every line that continues a value.
    """
    import yaml

    position = 0
    for token in yaml.scan(header):
        start, end = token.start_mark.index, token.end_mark.index
        if header[position:start].strip():
            return True  # only a comment stands between two tokens
        if isinstance(token, yaml.ScalarToken) and (
            token.style in ("|", ">") or re.search(r"\n(?:\S| *- \w+:)", header[start:end])
        ):
            return True
        position = end
    return False


def _namedCustodyWithBodyIsolation(path: Path, registryPath) -> tuple[dict, bool]:
    """Read one record's custody metadata; ``True`` means only its Markdown body is damaged.

    A readable record goes through the canonical reader, so ``---`` inside a
    value never truncates its custody. A record that is not valid UTF-8 counts
    only when the same fence splitter finds one plain, intact header above the
    damage. A damaged byte or ``---`` in the header, a line below it that is or
    may have been another fence, a byte order mark, text that YAML would not show
    (:func:`headerHidesText`), YAML that the strict loader refuses (a repeated key,
    an anchor, a tag), a header that breaks the named schema (a key it does not
    know, a null), an id that is not the one its path names, or a freeze event on a
    suite without ``installable: false`` raises ``ValueError``: a freeze or a suite
    edge could be hidden.
    """
    from jsonschema import Draft7Validator

    from gaia_cli.commands.dev.renamePlan import loadSchema
    from gaia_cli.frontmatter import splitRecordFences
    from gaia_cli.frozen import isSelfFrozen
    from gaia_cli.steward.workflowproof import strict_load

    try:
        return _parse_md(path)[0], False
    except UnicodeDecodeError:
        pass
    # Each damaged byte becomes a lone surrogate, which cannot be encoded again.
    text = path.read_text(encoding="utf-8", errors="surrogateescape")
    frontmatter, body = splitRecordFences(text)
    # Any damaged byte may have been a dash or a line break.
    if frontmatter is None or "---" in frontmatter or re.search(
        r"(?:^|[\udc80-\udcff])[-\udc80-\udcff]{3}", body, re.MULTILINE
    ):
        raise ValueError("cannot tell the frontmatter from the damaged body")
    frontmatter.encode("utf-8")  # UnicodeEncodeError is a ValueError
    try:
        if headerHidesText(frontmatter):
            raise ValueError("the header has text that YAML does not show")
        meta = strict_load(frontmatter)
        schema = loadSchema(registryPath, "namedSkill.schema.json")
        rules = {**schema, "additionalProperties": False,
                 "properties": {**schema["properties"], **freezeStampRules}}
        # Through JSON, so an unquoted YAML date is the string the schema expects.
        Draft7Validator(rules).validate(json.loads(json.dumps(meta, default=str)))
        if meta["id"] != path.relative_to(named_skills_dir(registryPath)).with_suffix("").as_posix():
            raise ValueError("the id is not the one the path names")
        # `gaia dev rm` logs the event `gaia dev freeze` logs, but says "(not frozen)" in it.
        if not isSelfFrozen(meta) and any(
            event["action"] == "upstream_deprecated" and "(not frozen)" not in event.get("details", "")
            for event in meta.get("timeline", [])
        ):
            raise ValueError("a freeze event without installable: false")
    except Exception as error:  # noqa: BLE001 - whatever is raised here, the header is unproven
        raise ValueError("a record with a damaged body has no provable header") from error
    return meta, True


def namedFrozenIds(registry_path, *, prospective: dict | None = None,
                   isolateBodyFor: str | None = None) -> frozenset[str]:
    """Every frozen named skill id, by the one suite-aware frozen definition.

    Frozen custody includes the suite manifest edges (``registryFrozenIds``), so
    a member frozen only through a manifest is refused here too (S1-F2). An
    unreadable manifest refuses like an unreadable record.

    ``isolateBodyFor`` names the target of the one edit that may proceed past
    another record's damaged Markdown body: a links.docs change alone. The
    damaged record's intact custody metadata still counts. Bulk and calibration
    callers never pass it.
    """
    from gaia_cli.frozen import FrozenCustodyError, registryFrozenIds

    import yaml

    named_dir = Path(named_skills_dir(registry_path))
    metas = []
    unreadable = []
    isolated = {}
    identified = []
    for path in sorted(named_dir.rglob("*.md")):
        try:
            if isolateBodyFor is None:
                meta, damagedBody = _parse_md(path)[0], False
            else:
                meta, damagedBody = _namedCustodyWithBodyIsolation(path, registry_path)
            fenced = damagedBody or path.read_text(encoding="utf-8-sig").startswith("---")
        except (OSError, UnicodeDecodeError, ValueError, yaml.YAMLError) as error:
            unreadable.append(f"{path} ({type(error).__name__})")
            continue
        if not fenced:
            unreadable.append(f"{path} (no frontmatter fence)")
            continue
        if not isinstance(meta, dict):
            unreadable.append(f"{path} (frontmatter is not a YAML mapping)")
            continue
        if isinstance(meta.get("id"), (list, dict)):
            unreadable.append(f"{path} (frontmatter id is not a string)")
            continue
        if meta.get("id"):
            metas.append(meta)
            identified.append((meta["id"], path))
            if damagedBody:
                isolated[meta["id"]] = (path, meta)
    if isolated:
        # A damaged record may stand aside only when every id names one record, and
        # each of its own suite edges names a record: a wrong letter frees a member.
        pathsById: dict[str, list[Path]] = {}
        for recordId, path in identified:
            if isinstance(recordId, str):
                pathsById.setdefault(recordId, []).append(path)
            else:
                unreadable.append(f"{path} (frontmatter id is not a string)")
        for recordId, paths in sorted(pathsById.items()):
            if len(paths) > 1:
                unreadable.extend(f"{path} (id '{recordId}' is not unique)" for path in paths)
            elif recordId in isolated:
                path, meta = isolated[recordId]
                strays = {meta.get("suiteRef", recordId), *meta.get("suiteComponents", [])} - pathsById.keys()
                if recordId == isolateBodyFor:
                    unreadable.append(f"{path} (the target's own body is damaged)")
                elif strays:
                    unreadable.append(f"{path} (its suite names no record: {', '.join(map(repr, sorted(strays)))})")
    if unreadable:
        # Fail closed (#2608): an unreadable record may be a frozen suite whose
        # members must stay immutable, so custody cannot be proven without it.
        _fail_dev_preflight(
            f"Frozen custody cannot be checked: {len(unreadable)} named record(s) "
            f"could not be parsed or identified: {'; '.join(unreadable)}.",
            fix=(
                "Every mutating `gaia dev` verb refuses until this is fixed, whenever it "
                "has to check frozen custody. The single exception is `gaia dev update-named "
                "<id> --docs-link <url> --no-build` with no other field change, and only while "
                "the damage is in the Markdown body of another record whose frontmatter is "
                "provably intact. Restore the listed file(s) from git (`git restore <path>`), "
                "or repair the YAML frontmatter (a mapping between '---' fences) or the UTF-8 "
                "body, then rerun the command."
            ),
        )
    if prospective is not None:
        metas.append(prospective)
    try:
        frozen = frozenset(registryFrozenIds(metas, registry_path))
    except FrozenCustodyError as error:
        _fail_dev_preflight(str(error), fix=error.fix)
    for recordId, (path, _) in isolated.items():
        print(f"Warning: skipped unreadable Markdown body for '{recordId}' ({path}); its custody was retained.",
              file=sys.stderr)
    return frozen


def preflightNamedSkillMutable(registry_path, skill_id: str, *, knownFrozen: frozenset[str] | None = None,
                               isolateOtherBodies: bool = False) -> None:
    """Refuse a named-record mutation when the target is frozen.

    The lookup uses the one suite-aware frozen definition. Command handlers run
    this before writing either a record or its timeline so frozen canonical
    bytes remain exact historical bytes. A read-only caller checking many skills
    may pass ``knownFrozen`` (from :func:`namedFrozenIds`) to avoid rescanning.
    ``isolateOtherBodies`` is for the links.docs-only edit alone (see there).
    """
    frozen = knownFrozen if knownFrozen is not None else namedFrozenIds(
        registry_path, isolateBodyFor=skill_id if isolateOtherBodies else None,
    )
    if skill_id in frozen:
        _fail_dev_preflight(
            f"Named skill '{skill_id}' is frozen (directly or through a frozen suite). Nothing was written.",
            fix="Frozen records preserve their historical bytes and cannot be changed by this command.",
        )


def _replace_section(body: str, section_heading: str, new_content: str) -> str:
    """Replace (or append) a top-level markdown section in the body text.

    Matches ``## {section_heading}`` through the next ``##``-level heading
    or end-of-string, then substitutes new_content.  If the section is not
    found it is appended.
    """
    import re

    pattern = rf"(##\s+{re.escape(section_heading)}\s*\n)(.*?)(?=\n##\s|\Z)"
    replacement = rf"\g<1>{new_content}\n"
    result, n = re.subn(pattern, replacement, body, flags=re.DOTALL)
    if n == 0:
        result = body.rstrip("\n") + f"\n\n## {section_heading}\n\n{new_content}\n"
    return result


def _update_named_skill_ref(md_path: Path, old_ref: str, new_ref: str):
    """Update genericSkillRef in a named skill markdown file."""
    meta, body = _parse_md(md_path)
    if meta.get("genericSkillRef") == old_ref:
        meta["genericSkillRef"] = new_ref
        _write_md(md_path, meta, body)
        return True
    return False


def _is_generated(path):
    if path in _GENERATED_EXACT:
        return True
    for prefix in _GENERATED_PREFIXES:
        if path.startswith(prefix):
            return True
    for suffix in _GENERATED_SUFFIXES:
        if path.endswith(suffix):
            return True
    return False


def _parse_named_frontmatter(content):
    """Extract key/value pairs from YAML frontmatter in a named skill file."""
    if not content.startswith("---"):
        return {}
    lines = content.split("\n")
    end = None
    for i, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            end = i
            break
    if end is None:
        return {}
    meta = {}
    for line in lines[1:end]:
        if ":" in line:
            key, _, val = line.partition(":")
            meta[key.strip()] = val.strip().strip("'\"")
    return meta


def genericSkillExists(registryPath: str, skillId: str) -> bool:
    """Check if a generic skill with the given ID exists."""
    from gaia_cli.registry import registry_nodes_dir
    nodesDir = Path(registry_nodes_dir(registryPath))
    for p in nodesDir.glob("**/*.json"):
        if p.stem == skillId:
            return True
    return False


def loadGenericNodes(registryPath: str) -> list[tuple[Path, dict]]:
    """Load all parseable generic registry nodes once for dev preflights."""
    nodesDir = Path(registry_nodes_dir(registryPath))
    nodes = []
    for p in nodesDir.glob("**/*.json"):
        with open(p, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError:
                continue
        nodes.append((p, data))
    return nodes


def indexGenericNodes(nodes: list[tuple[Path, dict]]) -> dict[str, list[tuple[Path, dict]]]:
    """Return node rows grouped by id so callers can detect collisions."""
    byId: dict[str, list[tuple[Path, dict]]] = {}
    for path, data in nodes:
        nodeId = data.get("id")
        if nodeId:
            byId.setdefault(nodeId, []).append((path, data))
    return byId


def _require_single_generic(byId: dict[str, list[tuple[Path, dict]]], skillId: str, label: str) -> tuple[Path, dict]:
    matches = byId.get(skillId, [])
    if not matches:
        _fail_dev_preflight(f"{label} skill '{skillId}' does not exist.")
    if len(matches) > 1:
        locations = ", ".join(str(path) for path, _ in matches)
        _fail_dev_preflight(
            f"{label} skill '{skillId}' is duplicated in registry nodes.",
            fix=f"Resolve the ID collision before mutating it. Matches: {locations}",
        )
    return matches[0]


def _reject_duplicate_values(values: list[str], label: str) -> None:
    seen = set()
    duplicates = []
    for value in values:
        if value in seen and value not in duplicates:
            duplicates.append(value)
        seen.add(value)
    if duplicates:
        _fail_dev_preflight(
            f"Duplicate {label} IDs are not allowed: {', '.join(duplicates)}.",
            fix=f"Remove duplicate IDs from the {label} list.",
        )


def _valid_generic_id(skillId: str) -> bool:
    import re
    return bool(re.match(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$", skillId))


def _valid_named_id(skillId: str) -> bool:
    """A named-skill id is `contributor/slug`: a lowercase handle and slug."""
    contributor, separator, slug = skillId.partition("/")
    return bool(
        separator
        and validateContributor(contributor) is None
        and NAMED_SLUG_RE.fullmatch(slug)
    )


def preflightMergeCommand(args) -> None:
    registryPath = args.registry
    targetId = args.target.lstrip("/")
    sources = [source.lstrip("/") for source in args.sources]
    if not sources:
        _fail_dev_preflight("Merge requires at least one source skill.")
    _reject_duplicate_values(sources, "source")
    if targetId in sources:
        _fail_dev_preflight(
            f"Target skill '{targetId}' cannot also be a source skill.",
            fix="Remove the target from the source list or choose a different target.",
        )

    if "/" in targetId:
        namedDir = Path(named_skills_dir(registryPath))
        if not _find_named_file(namedDir, targetId):
            _fail_dev_preflight(f"Target named skill '{targetId}' does not exist.")
        for sourceId in sources:
            if "/" not in sourceId:
                _fail_dev_preflight(
                    f"Cannot merge generic source '{sourceId}' into named target '{targetId}'.",
                    fix="Use all named IDs or all generic IDs in one merge.",
                )
            if not _find_named_file(namedDir, sourceId):
                _fail_dev_preflight(f"Source named skill '{sourceId}' does not exist.")
        return

    for sourceId in sources:
        if "/" in sourceId:
            _fail_dev_preflight(
                f"Cannot merge named source '{sourceId}' into generic target '{targetId}'.",
                fix="Use all named IDs or all generic IDs in one merge.",
            )
    nodes = loadGenericNodes(registryPath)
    byId = indexGenericNodes(nodes)
    _require_single_generic(byId, targetId, "Target")
    for sourceId in sources:
        _require_single_generic(byId, sourceId, "Source")


def preflightSplitCommand(args) -> None:
    registryPath = args.registry
    sourceId = args.source.lstrip("/")
    targets = [target.lstrip("/") for target in args.targets]
    if not targets:
        _fail_dev_preflight("Split requires at least one target skill ID.")
    _reject_duplicate_values(targets, "split target")
    if sourceId in targets:
        _fail_dev_preflight(
            f"Split source '{sourceId}' cannot also be a target.",
            fix="Choose new target IDs that do not match the source.",
        )
    for targetId in targets:
        if not _valid_generic_id(targetId):
            _fail_dev_preflight(
                f"Split target ID '{targetId}' is invalid.",
                fix="Use a valid lowercase, hyphenated generic skill slug.",
            )

    nodes = loadGenericNodes(registryPath)
    byId = indexGenericNodes(nodes)
    sourcePath, _ = _require_single_generic(byId, sourceId, "Source")
    for targetId in targets:
        if targetId in byId:
            _fail_dev_preflight(f"Split target '{targetId}' already exists in registry.")
        targetPath = sourcePath.parent / f"{targetId}.json"
        if targetPath.exists():
            _fail_dev_preflight(
                f"Split target '{targetId}' already exists on disk at {targetPath}.",
                fix="Choose a new target ID or remove the stale file first.",
            )


def preflightNamedRenamePair(registryPath, oldId: str, newId: str) -> None:
    """Refuse one named-skill rename pair whose target is invalid or taken.

    Shared by the single rename and every pair of a suite rename (#2592).
    """
    if oldId == newId:
        _fail_dev_preflight(
            f"Cannot rename skill '{oldId}' to itself.",
            fix="Choose a distinct new ID.",
        )
    contributorError = validateContributor(newId.partition("/")[0])
    if contributorError:
        _fail_dev_preflight(contributorError)
    if not _valid_named_id(newId):
        _fail_dev_preflight(
            f"New named skill ID '{newId}' is invalid.",
            fix="Use a valid 'contributor/slug' id (contributor and slug must be lowercase).",
        )
    namedDir = Path(named_skills_dir(registryPath))
    if _find_named_file(namedDir, oldId) is None:
        _fail_dev_preflight(f"Named skill '{oldId}' not found.")
    if _find_named_file(namedDir, newId) is not None:
        _fail_dev_preflight(
            f"Named skill with id '{newId}' already exists in registry."
        )
    newContributor, newSlug = newId.split("/", 1)
    # Exclude only the exact source; legacy directory-case collisions remain
    # protected and cannot be bypassed by a rename.
    collision = identityProblem(registryPath, newContributor, newSlug, ignoreIds=(oldId,))
    if collision:
        _fail_dev_preflight(
            f"New named skill ID '{newId}' collides with an existing identity: {collision}.",
            fix=COLLISION_FIX,
        )
    newPath = namedDir / newContributor / f"{newSlug}.md"
    if newPath.exists():
        _fail_dev_preflight(
            f"'{newId}' already exists on disk at {newPath}.",
            fix="Choose a new ID or remove the stale file before renaming.",
        )


def preflightRenameCommand(args) -> None:
    registryPath = args.registry
    oldId = args.old_id.lstrip("/")
    newId = args.new_id.lstrip("/")
    if oldId == newId:
        _fail_dev_preflight(
            f"Cannot rename skill '{oldId}' to itself.",
            fix="Choose a distinct new ID.",
        )

    # Named-skill rename (contributor/slug). Named skills live as .md files in
    # registry/named/; the generic-node walk below does not apply to them.
    if "/" in oldId:
        preflightNamedRenamePair(registryPath, oldId, newId)
        return

    if not _valid_generic_id(newId):
        _fail_dev_preflight(
            f"New skill ID '{newId}' is invalid.",
            fix="Use a valid lowercase, hyphenated generic skill slug.",
        )
    nodes = loadGenericNodes(registryPath)
    byId = indexGenericNodes(nodes)
    oldPath, _ = _require_single_generic(byId, oldId, "Source")
    if newId in byId:
        _fail_dev_preflight(f"Skill with id '{newId}' already exists in registry.")
    newPath = oldPath.parent / f"{newId}.json"
    if newPath.exists():
        _fail_dev_preflight(
            f"'{newId}' already exists on disk at {newPath}.",
            fix="Choose a new ID or remove the stale file before renaming.",
        )


def preflightRemoveCommand(args) -> None:
    registryPath = args.registry
    skillId = args.skill_id.lstrip("/")
    nodes = loadGenericNodes(registryPath)
    byId = indexGenericNodes(nodes)
    _require_single_generic(byId, skillId, "Generic")

    namedDir = Path(named_skills_dir(registryPath))
    genericRefUsers = []
    suiteRefUsers = []
    for p in namedDir.glob("**/*.md"):
        meta, _ = _parse_md(p)
        namedId = meta.get("id") or str(p)
        if meta.get("genericSkillRef") == skillId:
            genericRefUsers.append(namedId)
        if meta.get("suiteRef") == skillId:
            suiteRefUsers.append(namedId)
    if genericRefUsers:
        _fail_dev_preflight(
            f"Cannot remove generic skill '{skillId}' while named skills reference it as genericSkillRef: {', '.join(genericRefUsers)}.",
            fix="Repoint those named skills with `gaia dev update-named --generic-ref` before removing the generic skill.",
        )
    if suiteRefUsers:
        _fail_dev_preflight(
            f"Cannot remove skill '{skillId}' while named skills reference it as suiteRef: {', '.join(suiteRefUsers)}.",
            fix="Clear or repoint those suiteRef values before removing the skill.",
        )


def preflightRemoveNamedCommand(args) -> None:
    """Preflight for removing a named skill (contributor/slug).

    Unlike generic-node removal, named skills have no dedicated CLI verb
    today -- this closes that gap (see CLAUDE.md Programmatic-First Policy /
    "close the gap" philosophy in src/gaia_cli/CLAUDE.md). Reuses the
    documented skill-tree workaround (CLAUDE.md "Known CLI gap") as a hard
    precondition: a skill still unlocked in a user's tree must be cleaned up
    there first, so the removal never orphans a user's progression record.
    """
    registryPath = args.registry
    skillId = args.skill_id.lstrip("/")

    namedDir = Path(named_skills_dir(registryPath))
    namedFile = _find_named_file(namedDir, skillId)
    if namedFile is None:
        _fail_dev_preflight(
            f"Named skill '{skillId}' not found in registry/named/.",
            fix="Check the skill ID with `gaia dev list --named`.",
        )

    treesDir = Path(registryPath) / "skill-trees"
    referencingUsers = []
    if treesDir.exists():
        for treeFile in treesDir.glob("*/skill-tree.json"):
            try:
                treeData = json.loads(treeFile.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            unlocked = treeData.get("unlockedSkills") or []
            if any(entry.get("skillId") == skillId for entry in unlocked):
                referencingUsers.append(treeFile.parent.name)
    if referencingUsers:
        _fail_dev_preflight(
            f"Cannot remove named skill '{skillId}' while it is still unlocked in: "
            f"{', '.join(sorted(referencingUsers))}.",
            fix=(
                "Remove the entry from unlockedSkills in each user's "
                "skill-trees/<user>/skill-tree.json, then log it with "
                f"`gaia dev timeline {skillId} --user <user> --action demote "
                '--notes "..."` (CLAUDE.md\'s documented skill-tree-removal '
                "workaround) before retrying `gaia dev rm`."
            ),
        )


def preflightReclassifyCommand(args) -> None:
    registryPath = args.registry
    skillId = args.skill_id.lstrip("/")
    newType = args.new_type
    validTypes = {"basic", "fusion"}
    if newType not in validTypes:
        _fail_dev_preflight(
            f"Type '{newType}' is invalid.",
            fix=f"Type must be one of: {', '.join(sorted(validTypes))}",
        )
    nodes = loadGenericNodes(registryPath)
    byId = indexGenericNodes(nodes)
    nodePath, data = _require_single_generic(byId, skillId, "Skill")
    oldType = data.get("type", "basic")
    if oldType == newType:
        return
    nodesDir = Path(registry_nodes_dir(registryPath))
    newPath = nodesDir / newType / f"{skillId}.json"
    if newPath.exists() and newPath != nodePath:
        _fail_dev_preflight(
            f"Cannot reclassify '{skillId}' to {newType}: destination file already exists at {newPath}.",
            fix="Resolve the destination collision before reclassifying.",
        )


def namedSkillExists(registryPath: str, contributor: str, skillId: str) -> bool:
    """Check if a named skill with the given ID exists."""
    from gaia_cli.registry import named_skills_dir
    namedDir = Path(named_skills_dir(registryPath))
    destFile = namedDir / contributor / f"{skillId}.md"
    return destFile.exists()


def parseCommaSeparatedIds(rawValue: str | None, label: str) -> list[str]:
    """Parse a comma-separated ID list and reject empty entries."""
    if rawValue is None or rawValue == "":
        return []
    entries = [entry.strip() for entry in rawValue.split(",")]
    emptyPositions = [str(index + 1) for index, entry in enumerate(entries) if not entry]
    if emptyPositions:
        _fail_dev_preflight(
            f"Empty {label} entries are not allowed at position(s): {', '.join(emptyPositions)}.",
            fix=f"Remove extra commas from the {label} list."
        )
    return entries


def preflightSuiteComponents(registryPath: str, suiteComponentsStr: str | None) -> None:
    """Validate suite components exist and have no duplicates."""
    components = parseCommaSeparatedIds(suiteComponentsStr, "suite component")
    if not components:
        return
    seen = set()
    duplicates = []
    for comp in components:
        if comp in seen:
            duplicates.append(comp)
        else:
            seen.add(comp)
    if duplicates:
        duplicateList = ", ".join(duplicates)
        _fail_dev_preflight(
            f"Duplicate suite components are not allowed: {duplicateList}.",
            fix="Remove the duplicates from the --suite-components list."
        )
    from gaia_cli.registry import named_skills_dir
    namedDir = Path(named_skills_dir(registryPath))
    for comp in components:
        if not _find_named_file(namedDir, comp):
            _fail_dev_preflight(
                f"Suite component '{comp}' does not exist in the registry.",
                fix=f"Ensure the named skill '{comp}' is added to the registry before referencing it as a suite component."
            )


def preflightGithubLink(githubLink: str | None) -> None:
    """Validate GitHub link uses the blob/<branch>/<subpath> format."""
    import re
    if not githubLink:
        return
    if not githubLink.startswith("https://github.com/"):
        _fail_dev_preflight(
            f"GitHub link must start with 'https://github.com/'; got {githubLink!r}.",
            fix="Use https://github.com/<owner>/<repo>/blob/<branch>/<subpath>."
        )
    if "/tree/" in githubLink:
        _fail_dev_preflight(
            f"GitHub URL uses '/tree/' which is not supported: {githubLink!r}.",
            fix="Convert the '/tree/' segment to '/blob/' and specify the path to the skill file/directory."
        )
    if "/blob/" not in githubLink:
        _fail_dev_preflight(
            f"GitHub URL is missing the '/blob/' segment: {githubLink!r}.",
            fix="Ensure the URL uses the 'blob/<branch>/<subpath>' format rather than a bare repository URL."
        )
    match = re.match(r"^https://github\.com/([^/]+)/([^/]+)/blob/([^/]+)/(.+)$", githubLink)
    if not match:
        _fail_dev_preflight(
            f"GitHub URL must match 'https://github.com/<owner>/<repo>/blob/<branch>/<subpath>'; got {githubLink!r}.",
            fix="Provide a complete URL including the owner, repo, branch, and subpath."
        )


def namedAddExtraFields(raw: str | None) -> dict:
    """Decode named add extras without allowing caller-supplied locks or identity."""
    from gaia_cli.frozen import hasUpstreamDeprecated

    if not raw:
        return {}
    try:
        extra = json.loads(raw)
    except json.JSONDecodeError:
        extra = None
    if not isinstance(extra, dict):
        _fail_dev_preflight("--extra-fields must be a JSON object.", fix="Pass a JSON object or omit --extra-fields.")
    if "origin" in extra:
        _fail_dev_preflight(
            "--extra-fields cannot set 'origin' on a named skill: Origin is automatic.",
            fix="Omit origin; projections derive Origin from merit.",
        )
    reserved = {"id", "contributor", "frozen", "frozenAt", "trustMagnitude",
                "overallTrustGrade", "trustMagnitudeInputHash"}
    if protected := sorted(reserved.intersection(extra)):
        _fail_dev_preflight(
            f"--extra-fields cannot set system-managed named fields: {', '.join(protected)}.",
            fix="Omit these fields; named add cannot import identity overrides, freeze state, or Trust Magnitude caches.",
        )
    if hasUpstreamDeprecated(extra):
        _fail_dev_preflight(
            "--extra-fields cannot supply an upstream_deprecated event for a new named skill.",
            fix="Omit the event; only the upstream lifecycle can record a deprecation.",
        )
    return {key: value for key, value in extra.items() if value is not None}


def namedSkillLinksSchema(registryPath) -> dict:
    """Return the ``links`` sub-schema of namedSkill.schema.json.

    Reads the registry's own schema when present, else the bundled copy that
    ships in the wheel (schema/ PRs keep the two byte-identical).
    """
    from gaia_cli.registry import registry_schema_dir
    candidates = [
        Path(registry_schema_dir(registryPath)) / "namedSkill.schema.json",
        Path(__file__).resolve().parents[2] / "data" / "registry" / "schema" / "namedSkill.schema.json",
    ]
    for schemaPath in candidates:
        if schemaPath.is_file():
            schema = json.loads(schemaPath.read_text(encoding="utf-8"))
            return schema.get("properties", {}).get("links", {})
    return {}


def preflightDocsLink(registryPath, docsLink: str | None) -> None:
    """Validate a ``links.docs`` value before update-named writes it.

    ``links.docs`` is a documentation or landing-page URL kept for provenance.
    The installer never reads it, so it never makes a record installable. An
    empty string is the explicit clear (same convention as ``--github-link ''``).
    """
    if docsLink is None or docsLink == "":
        return
    if any(ch.isspace() or ord(ch) < 32 for ch in docsLink):
        _fail_dev_preflight(
            f"Documentation link must not contain whitespace or control characters; got {docsLink!r}.",
            fix="Pass a single https:// URL with no spaces (percent-encode them as %20).",
        )
    try:
        parsed = urlparse(docsLink)
        host = parsed.hostname
    except ValueError as error:
        _fail_dev_preflight(
            f"Documentation link is not a valid URL ({error}): {docsLink!r}.",
            fix="Pass a complete https:// URL; check brackets around any IPv6 host.",
        )
        return
    if parsed.scheme != "https":
        _fail_dev_preflight(
            f"Documentation link must be an https:// URL; got {docsLink!r}.",
            fix="Use the https:// form of the documentation or landing page URL.",
        )
    if not host:
        _fail_dev_preflight(
            f"Documentation link has no host: {docsLink!r}.",
            fix="Use a complete URL such as https://example.com/docs/skill.",
        )
    linksSchema = namedSkillLinksSchema(registryPath)
    if "docs" not in linksSchema.get("properties", {}):
        _fail_dev_preflight(
            "The named skill schema does not declare links.docs. Nothing was written.",
            fix="links.docs must exist in registry/schema/namedSkill.schema.json before it can be set.",
        )
    from jsonschema import Draft7Validator, FormatChecker
    validator = Draft7Validator(linksSchema, format_checker=FormatChecker())
    errors = list(validator.iter_errors({"docs": docsLink}))
    if errors:
        _fail_dev_preflight(
            f"Documentation link fails the named skill schema: {errors[0].message}",
            fix="Provide a valid absolute https:// URL.",
        )


def preflightInstallableLinks(installable: str | None, githubLink: str | None) -> None:
    """Refuse ``--installable false`` together with a new ``--github-link``.

    Registry-only records (CONTRIBUTING.md §12) carry no installer link, so
    setting both would write a link that the same command then removes.
    """
    if installable is None or installable.lower() != "false" or not githubLink:
        return
    _fail_dev_preflight(
        "--installable false cannot be combined with a non-empty --github-link: "
        "registry-only records carry no links.github. Nothing was written.",
        fix="Drop --github-link, or use --docs-link to keep a documentation or landing page URL.",
    )


def preflightStarBarLinkRemoval(skillId: str, meta: dict, installable: str | None,
                                githubLink: str | None) -> None:
    """Refuse removing ``links.github`` from a non-suite named skill at 3★+.

    The Star Bar (META.md §2.4) requires a verified GitHub blob URL for 3★+
    skills; suite capstones (``suiteComponents``) are exempt, as in
    ``_preflight_starbar_blob_link``. ``--installable false`` and
    ``--github-link ''`` both remove the link, so either is refused until the
    rank itself is changed through the calibration workflow.
    """
    links = meta.get("links") if isinstance(meta.get("links"), dict) else {}
    if not links.get("github"):
        return
    removing = (installable is not None and installable.lower() == "false") or githubLink == ""
    level = meta.get("level")
    if not removing or level not in {"3★", "4★", "5★", "6★"} or meta.get("suiteComponents"):
        return
    flag = "--installable false" if installable is not None and installable.lower() == "false" else "--github-link ''"
    _fail_dev_preflight(
        f"{flag} would remove links.github from {skillId}, a {level} non-suite named skill. The Star Bar "
        "(META.md §2.4) requires a verified GitHub blob URL at 3★+. Nothing was written.",
        fix=(
            "Change the rank first through the calibration workflow (the dev-calibrate playbook, "
            f"`gaia dev calibrate {skillId} <level>` to 2★ or below), then remove the link; or keep the "
            "link and add --docs-link for a documentation page."
        ),
    )


def preflightAddCommand(args) -> dict | None:
    """Validate an add; for named adds return the exact preflighted record to write."""
    import re
    from datetime import date
    registryPath = args.registry
    skillName = args.name
    isNamed = getattr(args, "named", False)
    skillId = args.id or skillName.lower().replace(" ", "-")
    descriptionText = (getattr(args, "description", None) or "").strip()
    if len(descriptionText) < 10:
        _fail_dev_preflight(
            f"Skill description must be at least 10 characters; got {len(descriptionText)}.",
            fix="Provide a longer, more descriptive --description."
        )
    if isNamed:
        contributorVal = getattr(args, "contributor", "gaiabot")
        if contributorVal is None:
            contributorVal = "gaiabot"
        contributorError = validateContributor(contributorVal)
        if contributorError:
            _fail_dev_preflight(
                f"Contributor username '{contributorVal}' is invalid: {contributorError}.",
                fix="Use a lowercase contributor handle; identities are never normalized silently."
            )
        fullId = f"{contributorVal}/{skillId}"
        if not NAMED_SLUG_RE.fullmatch(skillId):
            _fail_dev_preflight(
                f"Named skill ID '{fullId}' is invalid.",
                fix="The contributor handle and skill ID must be lowercase."
            )
        if namedSkillExists(registryPath, contributorVal, skillId):
            _fail_dev_preflight(
                f"Named skill '{fullId}' already exists.",
                fix="Use a different ID or update the existing skill using `gaia dev update-named`."
            )
        collision = identityProblem(registryPath, contributorVal, skillId)
        if collision:
            _fail_dev_preflight(
                f"Named skill '{fullId}' collides with an existing identity: {collision}.",
                fix=COLLISION_FIX
            )
        today = date.today().isoformat()
        prospective = {
            "id": fullId,
            "name": skillName,
            "contributor": contributorVal,
            "origin": False,
            "genericSkillRef": getattr(args, "generic_ref", None) or "unknown",
            "status": getattr(args, "status", None) or "named",
            "level": getattr(args, "level", None) or "2★",
            "description": descriptionText,
            "createdAt": today,
            "updatedAt": today,
        }
        if title := getattr(args, "title", None):
            prospective["title"] = title
        prospective.update(namedAddExtraFields(getattr(args, "extra_fields", None)))
        levelVal = prospective["level"]
        validLevels = ("1★", "2★", "3★", "4★", "5★", "6★")
        if levelVal not in validLevels:
            _fail_dev_preflight(
                f"Level '{levelVal}' is invalid.",
                fix=f"Level must be one of: {', '.join(validLevels)}",
            )
        statusVal = prospective["status"]
        if statusVal not in ("awakened", "named"):
            _fail_dev_preflight(
                f"Status '{statusVal}' is invalid for named skill.",
                fix="Status must be 'awakened' or 'named'.",
            )
        if statusVal == "named" and not (prospective.get("title") or prospective.get("catalogRef")):
            _fail_dev_preflight(
                f"status='named' requires 'title' or 'catalogRef' on {fullId}.",
                fix="Pass --title '<lore title>' or include catalogRef in --extra-fields.",
            )
        genericRef = prospective["genericSkillRef"]
        if genericRef != "unknown":
            if not isinstance(genericRef, str) or not re.fullmatch(r"[a-z][a-z0-9]*(-[a-z0-9]+)*", genericRef):
                _fail_dev_preflight(
                    f"Generic skill reference '{genericRef}' has an invalid ID pattern.",
                    fix="Use a valid lowercase, hyphenated slug pattern."
                )
            if not genericSkillExists(registryPath, genericRef):
                _fail_dev_preflight(
                    f"Referenced generic skill '{genericRef}' does not exist.",
                    fix="Ensure the generic skill exists before referencing it as genericSkillRef."
                )
        preflightNamedSkillMutable(registryPath, fullId, knownFrozen=namedFrozenIds(registryPath, prospective=prospective))
        if _starNumber(levelVal) >= 3:
            _preflight_starbar_blob_link(fullId, prospective, levelVal)
            _preflight_calibrate_status(fullId, prospective, levelVal)
            _preflight_star_gate(fullId, prospective, levelVal, registryPath, creating=True)
        return prospective
    else:
        if not re.match(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$", skillId):
            _fail_dev_preflight(
                f"Generic skill ID '{skillId}' is invalid.",
                fix="Use a valid lowercase, hyphenated slug pattern matching '^[a-z][a-z0-9]*(-[a-z0-9]+)*$'."
            )
        if genericSkillExists(registryPath, skillId):
            _fail_dev_preflight(
                f"Generic skill '{skillId}' already exists.",
                fix="Use a different ID or edit the existing skill file directly."
            )
        typeVal = getattr(args, "type", "basic")
        if typeVal is None:
            typeVal = "basic"
        validTypes = {"basic", "fusion"}
        if typeVal not in validTypes:
            _fail_dev_preflight(
                f"Type '{typeVal}' is invalid.",
                fix=f"Type must be one of: {', '.join(sorted(validTypes))}"
            )
        statusVal = getattr(args, "status", "provisional")
        if statusVal is None:
            statusVal = "provisional"
        validStatuses = {"provisional", "validated", "disputed", "deprecated"}
        if statusVal not in validStatuses:
            _fail_dev_preflight(
                f"Status '{statusVal}' is invalid for generic skill.",
                fix=f"Status must be one of: {', '.join(sorted(validStatuses))}"
            )


def preflightLinkCommand(args) -> None:
    """Validate arguments for the link command."""
    import json
    registryPath = args.registry
    targetId = args.target.lstrip("/")
    prereqsList = parseCommaSeparatedIds(args.prereqs, "prerequisite")
    if not prereqsList:
        _fail_dev_preflight(
            "No prerequisite skills specified.",
            fix="Provide a comma-separated list of prerequisite skill IDs."
        )
    if not genericSkillExists(registryPath, targetId):
        _fail_dev_preflight(
            f"Target skill '{targetId}' does not exist.",
            fix="Ensure the target skill exists before adding prerequisites to it."
        )
    for prereqId in prereqsList:
        if not genericSkillExists(registryPath, prereqId):
            _fail_dev_preflight(
                f"Prerequisite skill '{prereqId}' does not exist.",
                fix=f"Ensure the prerequisite skill '{prereqId}' exists in the registry first."
            )
    for prereqId in prereqsList:
        if prereqId == targetId:
            _fail_dev_preflight(
                f"Cannot link skill '{targetId}' to itself.",
                fix="Remove the target skill ID from the prerequisite list."
            )
    seen = set()
    duplicatesInList = []
    for prereqId in prereqsList:
        if prereqId in seen:
            duplicatesInList.append(prereqId)
        else:
            seen.add(prereqId)
    if duplicatesInList:
        dupListStr = ", ".join(duplicatesInList)
        _fail_dev_preflight(
            f"Duplicate prerequisite IDs are not allowed in the link list: {dupListStr}.",
            fix="Remove duplicate IDs from the prerequisite list."
        )
    if not getattr(args, "reset", False):
        from gaia_cli.registry import registry_nodes_dir
        nodesDir = Path(registry_nodes_dir(registryPath))
        targetPrereqs = []
        for p in nodesDir.glob("**/*.json"):
            if p.stem == targetId:
                with open(p, "r", encoding="utf-8") as f:
                    try:
                        data = json.load(f)
                        targetPrereqs = data.get("prerequisites", [])
                    except (OSError, ValueError, AttributeError):
                        pass
                break
        existingDups = [p for p in prereqsList if p in targetPrereqs]
        if existingDups:
            dupRelStr = ", ".join(existingDups)
            _fail_dev_preflight(
                f"Relationship already exists: {targetId} is already linked to prerequisite(s): {dupRelStr}.",
                fix="Remove the already-linked prerequisite(s) from the list, or use --reset to overwrite them."
            )
