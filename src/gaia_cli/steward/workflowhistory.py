"""One deterministic, read-only way to produce a job's raw history rows (workflow-timeout route).

The history and no-history rules in ``workflowproof`` recompute a timeout from one
job's raw rows. Before this module, nothing allowed in the packet produced that
rows file: the ``gh api ... --jq`` command emits one JSON line per job per run, the
jobs API keys jobs by display name rather than YAML key, and the route may not
write inside the repository. ``fetch`` closes that gap:

* it resolves the YAML job key to the display name(s) GitHub reports, from the
  workflow file itself (``name:``, matrix legs), and refuses anything it cannot
  resolve exactly (an expression other than ``${{ matrix.<key> }}``, ``include`` /
  ``exclude``, a float or boolean matrix value, an ambiguous name);
* it samples the same runs the route always sampled (the latest 50 completed runs
  of the workflow) and reads each run's jobs for the attempt that run list reported,
  so a later re-run never changes the bytes;
* it keeps only rows whose name is a current display name of this job: a job that
  was renamed contributes rows for its current name only;
* jobs that share a display name (a job and its legacy twin) are told apart by their
  literal step names at the revision that ran, since the jobs API reports no job key.
  A row with no steps is attributed only when the other rows leave it no other job,
  and a run where every such row was skipped records one skip with no times. Anything
  less certain is refused;
* it writes one canonical JSON document (sorted keys, no timestamps of its own) to
  an ``--out`` path that must lie outside the repository checkout, and prints its
  sha256 and the pinned ``--run-ids``;
* ``--run-ids`` plus ``--expect-sha256`` let the independent verifier refetch the
  same runs and prove byte-identical input before recomputing the value. The pins
  are first proven to be exactly the current latest completed sample (an independent
  run list); a builder may not pin runs at all.

It fails closed: an API failure, a truncated jobs page, no completed runs, or no
row for the job is "history cannot be read" (exit 3, nothing written), exactly the
existing stop condition. The rows file is accepted unchanged by
``workflowproof history|no-history --history`` (its ``jobs`` list).
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import itertools
import json
import os
import re
import shlex
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Mapping, Sequence

import yaml

SCHEMA = "steward-workflow-job-history-v1"
DEFAULT_REPOSITORY = "gaia-research/gaia-skill-tree"
RUN_SAMPLE = 50
JOBS_PAGE = 100
# GitHub's workflow-job conclusion enum (null while a job has no conclusion).
JOB_CONCLUSIONS = frozenset({
    "success", "failure", "neutral", "cancelled", "skipped", "timed_out", "action_required", "stale",
})
HISTORY_DIR_HINT = "${TMPDIR:-/tmp}/gaia-steward-history"
_MATRIX_EXPRESSION = re.compile(r"\$\{\{\s*matrix\.([A-Za-z0-9_-]+)\s*\}\}")
_FLAGGED = re.compile(r"^job (?P<job>.+) has no timeout-minutes$")
_SHA = re.compile(r"^sha256: ([0-9a-f]{64})$", re.MULTILINE)
_RUN_IDS = re.compile(r"^run-ids: ([0-9]+:[0-9]+(?:,[0-9]+:[0-9]+)*)$", re.MULTILINE)
_JOB_KEY = re.compile(r"^job-key: (.+)$", re.MULTILINE)
_WORKFLOW_LINE = re.compile(r"^workflow: (.+)$", re.MULTILINE)
_SAFE_KEY = re.compile(r"[A-Za-z_][A-Za-z0-9_-]{0,99}")
_SAFE_SHA = re.compile(r"[A-Za-z0-9_.-]+")
_SAFE_PATH = re.compile(r"\.github/workflows/[A-Za-z0-9._-]+\.yml")
_SHELL_BREAKS = {"&&", "||", ";", "|", ">", ">>", "2>&1", "<"}
# Steps the runner adds around a job's declared steps; a declared name like these cannot identify a job.
_RUNNER_STEPS = ("Set up job", "Complete job")
_HOOK_STEPS = ("Pre ", "Post ")

Gh = Callable[[Sequence[str]], str]


class HistoryRefused(ValueError):
    """The request itself is invalid or unresolvable (exit 2)."""


class HistoryUnavailable(RuntimeError):
    """History cannot be read for this job: the route stops (exit 3)."""


class SampleMismatch(RuntimeError):
    """Pinned runs are not provably the latest completed sample (exit 4, nothing written)."""


# --------------------------------------------------------------------------
# YAML job key -> display names
# --------------------------------------------------------------------------


def _matrix_value(value: Any, where: str) -> str:
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise HistoryRefused(
            f"{where}: matrix value {value!r} is not a string or integer; its display form is ambiguous"
        )
    return str(value)


def _job_display_names(key: str, job: Mapping[str, Any]) -> tuple[str, ...]:
    """Every display name GitHub reports for one job (one per matrix leg)."""

    name = job.get("name", key)
    if not isinstance(name, str) or not name:
        raise HistoryRefused(f"job {key!r}: name is not a non-empty string")
    strategy = job.get("strategy")
    matrix = strategy.get("matrix") if isinstance(strategy, dict) else None
    if matrix is None:
        if "${{" in name:
            raise HistoryRefused(f"job {key!r}: display name {name!r} contains an expression")
        return (name,)
    if not isinstance(matrix, dict) or not matrix:
        raise HistoryRefused(f"job {key!r}: matrix is not a literal mapping")
    if "include" in matrix or "exclude" in matrix:
        raise HistoryRefused(f"job {key!r}: matrix include/exclude is not resolved; stop")
    dims: list[tuple[str, list[str]]] = []
    for dim, values in matrix.items():
        if not isinstance(values, list) or not values:
            raise HistoryRefused(f"job {key!r}: matrix {dim!r} is not a literal non-empty list")
        dims.append((str(dim), [_matrix_value(v, f"job {key!r} matrix {dim!r}") for v in values]))
    names: list[str] = []
    for combo in itertools.product(*(values for _, values in dims)):
        bound = dict(zip((dim for dim, _ in dims), combo, strict=True))
        if _MATRIX_EXPRESSION.search(name):
            missing = [m for m in _MATRIX_EXPRESSION.findall(name) if m not in bound]
            if missing:
                raise HistoryRefused(f"job {key!r}: name refers to unknown matrix key(s) {missing}")
            rendered = _MATRIX_EXPRESSION.sub(lambda m, values=bound: values[m.group(1)], name)
        else:
            rendered = f"{name} ({', '.join(combo)})"
        if "${{" in rendered:
            raise HistoryRefused(f"job {key!r}: display name {name!r} contains an unresolvable expression")
        names.append(rendered)
    return tuple(names)


def _sibling_display_names(key: str, job: Mapping[str, Any]) -> tuple[str, ...]:
    """Resolve display names for a sibling job, refusing reusable-workflow calls."""

    if "uses" in job:
        raise HistoryRefused(
            f"job {key!r} is a reusable-workflow call whose emitted 'caller / ...' job display names cannot be verified"
        )
    return _job_display_names(key, job)


def _stepSignature(job: Mapping[str, Any]) -> tuple[str, ...] | None:
    """The literal step names that can identify one job's rows, or None when they cannot."""

    strategy = job.get("strategy")
    if "uses" in job or (isinstance(strategy, dict) and strategy.get("matrix") is not None):
        return None
    steps = job.get("steps")
    if not isinstance(steps, list) or not steps:
        return None
    names: list[str] = []
    for step in steps:
        name = step.get("name") if isinstance(step, dict) else None
        if not isinstance(name, str) or not name or "${{" in name:
            return None
        if name in _RUNNER_STEPS or name.startswith(_HOOK_STEPS):
            return None
        names.append(name)
    return tuple(names)


def _twinSignatures(key: str, jobs: Mapping[str, Any], twins: Sequence[str]) -> dict[str, tuple[str, ...]] | None:
    """Step signatures of ``key`` and the jobs sharing its display name, or None when they cannot separate rows.

    One signature that begins another (or equals it) cannot: a row of the longer
    job cut off before its last step reads exactly as the shorter job's row.
    """

    signatures = {name: _stepSignature(jobs[name]) for name in (key, *twins)}
    if None in signatures.values() or any(
        longer[: len(shorter)] == shorter for shorter, longer in itertools.permutations(signatures.values(), 2)
    ):
        return None
    return signatures


def _twinRemedy(key: str, twins: Sequence[str]) -> str:
    return (
        f"their steps cannot tell them apart. Give jobs {[key, *twins]} different `name:` values, "
        "or give every step a literal name so that neither job's step names begin the other's"
    )


def _matchesSteps(row: Mapping[str, Any], signature: Sequence[str]) -> bool:
    """Whether a row ran exactly these declared steps, between the runner's own set-up and clean-up steps."""

    steps = row.get("steps")
    if not isinstance(steps, list) or not all(
        isinstance(step, dict) and isinstance(step.get("name"), str) and type(step.get("number")) is int
        for step in steps
    ):
        return False
    ordered = sorted(steps, key=lambda step: step["number"])
    declared = len(signature) + 1
    if [(step["number"], step["name"]) for step in ordered[:declared]] != [(1, "Set up job"), *enumerate(signature, 2)]:
        return False
    return all(step["name"] == "Complete job" or step["name"].startswith("Post ") for step in ordered[declared:])


def _twinRow(
    rows: Sequence[Mapping[str, Any]], key: str, signatures: Mapping[str, Sequence[str]], where: str
) -> Mapping[str, Any] | None:
    """Job ``key``'s row among one run's rows of a shared display name; None when it certainly has none."""

    refusal = HistoryRefused(
        f"{where}: cannot tell which row of the shared display name belongs to job {key!r} and which to "
        f"{sorted(name for name in signatures if name != key)}; refusing to guess"
    )
    owners: dict[str, Mapping[str, Any]] = {}
    stepless: list[Mapping[str, Any]] = []
    for row in rows:
        if not row.get("steps"):
            stepless.append(row)
            continue
        found = [name for name, signature in signatures.items() if _matchesSteps(row, signature)]
        if len(found) != 1 or found[0] in owners:
            raise refusal
        owners[found[0]] = row
    if len(rows) > len(signatures):
        raise refusal
    if key in owners:
        return owners[key]
    if not stepless:
        return None
    # Each job has one row per run, so only a full set of rows allows elimination.
    if len(rows) == len(signatures):
        if len(stepless) == 1:
            return stepless[0]
        if all(row.get("conclusion") == "skipped" for row in stepless):
            # Skipped whichever it is; its times are not known to be this job's, so none are recorded.
            return {"name": stepless[0].get("name"), "conclusion": "skipped", "started_at": None, "completed_at": None}
    raise refusal


def resolve_job(workflow_text: str, job: str) -> tuple[str, tuple[str, ...]]:
    """``(yaml key, display names)`` for ``job``, given as a YAML key or a display name."""

    try:
        document = yaml.safe_load(workflow_text)
    except yaml.YAMLError as exc:
        raise HistoryRefused(f"workflow does not parse ({type(exc).__name__})") from exc
    jobs = document.get("jobs") if isinstance(document, dict) else None
    if not isinstance(jobs, dict) or not jobs:
        raise HistoryRefused("workflow has no jobs mapping")
    if job in jobs and isinstance(jobs[job], dict):
        key = job
    else:
        matches = []
        for candidate, body in jobs.items():
            if not isinstance(body, dict) or "uses" in body:
                continue
            try:
                if job in _job_display_names(str(candidate), body):
                    matches.append(str(candidate))
            except HistoryRefused:
                continue
        if len(matches) != 1:
            raise HistoryRefused(
                f"{job!r} is not a job key and matches {len(matches)} job display names; give the YAML job key"
            )
        key = matches[0]
    body = jobs[key]
    if "uses" in body:
        raise HistoryRefused(f"job {key!r} is a reusable-workflow call; it cannot take timeout-minutes")
    names = _job_display_names(key, body)
    twins: list[str] = []
    for other, other_body in jobs.items():
        if str(other) == key or not isinstance(other_body, dict):
            continue
        try:
            other_names = _sibling_display_names(str(other), other_body)
        except HistoryRefused as exc:
            raise HistoryRefused(
                f"cannot rule out display-name collision for job {key!r}: job {other!r} is unresolvable ({exc})"
            ) from exc
        if set(names) & set(other_names):
            twins.append(str(other))
    if twins and _twinSignatures(key, {str(name): value for name, value in jobs.items()}, twins) is None:
        raise HistoryRefused(
            f"job {key!r} shares display name(s) {sorted(names)} with job(s) {twins}; rows cannot be attributed: "
            f"{_twinRemedy(key, twins)}"
        )
    return key, names


# --------------------------------------------------------------------------
# The two GETs
# --------------------------------------------------------------------------


def run_gh(args: Sequence[str]) -> str:
    """Run ``gh`` read-only; any failure is unreadable history."""

    try:
        done = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=120, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise HistoryUnavailable(f"gh could not run: {exc}") from exc
    if done.returncode != 0:
        raise HistoryUnavailable(f"gh {' '.join(args[:2])} failed (exit {done.returncode}): {done.stderr.strip()[:200]}")
    return done.stdout


def _json(text: str, what: str) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise HistoryUnavailable(f"{what} is not JSON: {exc}") from exc


def parse_run_ids(value: str) -> list[tuple[int, int]]:
    pins: list[tuple[int, int]] = []
    for part in value.split(","):
        match = re.fullmatch(r"([1-9][0-9]*):([1-9][0-9]*)", part.strip())
        if not match:
            raise HistoryRefused(f"--run-ids entry {part!r} is not <run-id>:<attempt>")
        pins.append((int(match.group(1)), int(match.group(2))))
    if not pins or len(set(pins)) != len(pins):
        raise HistoryRefused("--run-ids must list distinct <run-id>:<attempt> pairs")
    return pins


def _validate_head_sha(head_sha: Any, context: str) -> str:
    if not isinstance(head_sha, str) or not head_sha or not _SAFE_SHA.fullmatch(head_sha) or ".." in head_sha:
        raise HistoryUnavailable(f"{context} has no usable headSha: {head_sha!r}")
    return head_sha


def sample_runs_with_sha(
    workflow: str, repository: str, gh: Gh, limit: int = RUN_SAMPLE
) -> list[tuple[int, int, str]]:
    """The latest completed runs of the workflow, as (run id, attempt, headSha), in API order (newest first)."""

    raw = _json(
        gh([
            "run", "list", "--repo", repository, "--workflow", PurePosixPath(workflow).name,
            "--status", "completed", "--limit", str(limit), "--json", "databaseId,attempt,headSha",
        ]),
        "gh run list output",
    )
    if not isinstance(raw, list):
        raise HistoryUnavailable("gh run list did not return a list")
    runs: list[tuple[int, int, str]] = []
    for item in raw:
        run_id = item.get("databaseId") if isinstance(item, dict) else None
        attempt = item.get("attempt") if isinstance(item, dict) else None
        head_sha = item.get("headSha") if isinstance(item, dict) else None
        if isinstance(run_id, bool) or not isinstance(run_id, int) or isinstance(attempt, bool) or not isinstance(attempt, int):
            raise HistoryUnavailable(f"gh run list returned an unusable row: {item!r}"[:200])
        runs.append((run_id, attempt, _validate_head_sha(head_sha, f"gh run list row for run {run_id}")))
    if len(runs) > limit or len({run_id for run_id, _, _ in runs}) != len(runs):
        raise HistoryUnavailable("gh run list returned more rows than requested or a repeated run")
    return runs


def sample_runs(workflow: str, repository: str, gh: Gh, limit: int = RUN_SAMPLE) -> list[tuple[int, int]]:
    """The latest completed runs of the workflow, as (run id, attempt), in API order (newest first)."""

    return [(run_id, attempt) for run_id, attempt, _ in sample_runs_with_sha(workflow, repository, gh, limit=limit)]


def _run_head_sha(run_id: int, repository: str, gh: Gh) -> str:
    data = _json(
        gh(["api", f"repos/{repository}/actions/runs/{run_id}"]),
        f"run {run_id}",
    )
    if not isinstance(data, dict):
        raise HistoryUnavailable(f"run {run_id} response is not an object")
    head_sha = data.get("head_sha") if data.get("head_sha") is not None else data.get("headSha")
    return _validate_head_sha(head_sha, f"run {run_id}")


def _workflow_revision_text(workflow: str, head_sha: str, repository: str, gh: Gh) -> str:
    """Fetch the workflow YAML text at ``head_sha`` read-only via ``gh api``."""

    data = _json(
        gh(["api", f"repos/{repository}/contents/{workflow}?ref={head_sha}"]),
        f"workflow {workflow} at {head_sha}",
    )
    if isinstance(data, str):
        if not data:
            raise HistoryUnavailable(f"workflow {workflow} at {head_sha} is empty")
        return data
    if not isinstance(data, dict):
        raise HistoryUnavailable(f"workflow {workflow} at {head_sha} response is not an object or string")
    if data.get("type") not in (None, "file"):
        raise HistoryUnavailable(f"workflow {workflow} at {head_sha} is not a file")
    content = data.get("content")
    if not isinstance(content, str) or not content:
        raise HistoryUnavailable(f"workflow {workflow} at {head_sha} has no readable content")
    encoding = data.get("encoding")
    if encoding == "base64":
        try:
            raw_bytes = base64.b64decode("".join(content.split()), validate=True)
            return raw_bytes.decode("utf-8")
        except (binascii.Error, UnicodeDecodeError) as exc:
            raise HistoryUnavailable(f"workflow {workflow} at {head_sha} has undecodable base64 content") from exc
    if encoding in (None, "utf-8", "none", "raw"):
        return content
    raise HistoryUnavailable(f"workflow {workflow} at {head_sha} uses unsupported encoding {encoding!r}")


def _historical_attribution_names(
    revision_text: str,
    *,
    key: str,
    wanted: set[str],
    run_id: int,
    head_sha: str,
) -> tuple[set[str], dict[str, tuple[str, ...]]]:
    """``key``'s display names at ``head_sha`` and, when siblings shared them there, everyone's step signature.

    A sibling that used a ``wanted`` name is refused unless ``key`` used it too at that revision
    and their step names tell them apart.
    """

    try:
        document = yaml.safe_load(revision_text)
    except yaml.YAMLError as exc:
        raise HistoryUnavailable(
            f"workflow at revision {head_sha} (run {run_id}) does not parse ({type(exc).__name__})"
        ) from exc
    jobs = document.get("jobs") if isinstance(document, dict) else None
    if not isinstance(jobs, dict) or not jobs:
        raise HistoryUnavailable(f"workflow at revision {head_sha} (run {run_id}) has no jobs mapping")
    key_body: dict[str, Any] | None = None
    twins: dict[str, list[str]] = {}
    for raw_other_key, other_body in jobs.items():
        other_key = str(raw_other_key)
        if other_key == key:
            if not isinstance(other_body, dict):
                raise HistoryUnavailable(
                    f"workflow at revision {head_sha} (run {run_id}): job {key!r} is not a mapping"
                )
            key_body = other_body
            continue
        if not isinstance(other_body, dict):
            raise HistoryUnavailable(
                f"workflow at revision {head_sha} (run {run_id}): job {other_key!r} is not a mapping"
            )
        try:
            other_names = _sibling_display_names(other_key, other_body)
        except HistoryRefused as exc:
            raise HistoryRefused(
                f"run {run_id} (revision {head_sha}): cannot rule out display-name collision for job {key!r}: "
                f"job {other_key!r} is unresolvable ({exc})"
            ) from exc
        clash = set(other_names) & wanted
        if clash:
            twins[other_key] = sorted(clash)
    names: set[str] = set()
    if key_body is not None and "uses" not in key_body:
        try:
            names = set(_job_display_names(key, key_body))
        except HistoryRefused as exc:
            raise HistoryRefused(
                f"run {run_id} (revision {head_sha}): cannot resolve historical display name(s) of job {key!r}: {exc}"
            ) from exc
    if not twins:
        return names, {}
    used = "; ".join(f"job {other!r} used display name(s) {clash}" for other, clash in twins.items())
    refusal = (
        f"run {run_id} (revision {head_sha}): {used} of current job {key!r}; historical rows cannot be attributed"
    )
    if not names & wanted:
        raise HistoryRefused(refusal)
    signatures = _twinSignatures(key, {str(name): value for name, value in jobs.items()}, list(twins))
    if signatures is None:
        raise HistoryRefused(f"{refusal}: {_twinRemedy(key, list(twins))}")
    return names, signatures


def verify_latest_sample(
    pins: Sequence[tuple[int, int]], workflow: str, repository: str, gh: Gh
) -> dict[tuple[int, int], str]:
    """Prove that the pinned runs are exactly the latest completed sample, now.

    The pins are never trusted as a sample. The current latest RUN_SAMPLE completed
    runs are listed independently, and the pins must equal that set at the attempts
    the list reports. Any difference (an older, skipped or foreign run, a re-run
    attempt, or a newer run that completed after the build sampled) raises
    SampleMismatch: the recompute stops rather than accept a sample it cannot prove
    is the latest, and a fresh build takes a fresh sample.

    Returns the headSha the same run list reported for each pinned (run id,
    attempt), so the pinned build needs no per-run lookup.
    """

    listed = sample_runs_with_sha(workflow, repository, gh, limit=RUN_SAMPLE)
    latest = [(run_id, attempt) for run_id, attempt, _ in listed]
    if not latest:
        raise HistoryUnavailable("the workflow has no completed runs; history cannot be read")
    if set(latest) != set(pins) or len(pins) != len(latest):
        newer = [run_id for run_id, _attempt in latest if run_id not in {r for r, _a in pins}]
        raise SampleMismatch(
            f"pinned runs are not the latest {RUN_SAMPLE} completed runs "
            f"({len(newer)} listed run(s) absent from the pins, e.g. {newer[:3]})"
        )
    return {(run_id, attempt): head_sha for run_id, attempt, head_sha in listed}


def run_jobs(run_id: int, attempt: int, repository: str, gh: Gh) -> list[dict[str, Any]]:
    data = _json(
        gh(["api", f"repos/{repository}/actions/runs/{run_id}/attempts/{attempt}/jobs?per_page={JOBS_PAGE}"]),
        f"jobs of run {run_id}",
    )
    jobs = data.get("jobs") if isinstance(data, dict) else None
    total = data.get("total_count") if isinstance(data, dict) else None
    if not isinstance(jobs, list) or isinstance(total, bool) or not isinstance(total, int):
        raise HistoryUnavailable(f"jobs of run {run_id} have no jobs list / integer total_count")
    if total < 0:
        raise HistoryUnavailable(f"jobs of run {run_id} report a negative total_count {total}")
    if total > len(jobs):
        raise HistoryUnavailable(f"run {run_id} has {total} jobs but one page returned {len(jobs)}; refusing a partial sample")
    if total != len(jobs):
        raise HistoryUnavailable(
            f"run {run_id} reports total_count {total} but returned {len(jobs)} jobs; refusing an inconsistent sample"
        )
    # Every row is validated before any is filtered by name: a row that cannot be
    # attributed to a job could be the flagged job, so it is never silently dropped.
    for index, job in enumerate(jobs):
        problem = _job_row_problem(job)
        if problem:
            raise HistoryUnavailable(f"run {run_id} job row {index} is unusable ({problem}): {job!r}"[:240])
    return list(jobs)


def _job_row_problem(job: Any) -> str | None:
    if not isinstance(job, dict):
        return "not an object"
    name = job.get("name")
    if not isinstance(name, str) or not name.strip():
        return "no usable name"
    for field in ("conclusion", "started_at", "completed_at"):
        if field not in job:
            return f"missing {field}"
        if job[field] is not None and not isinstance(job[field], str):
            return f"{field} is neither a string nor null"
    if job["conclusion"] is not None and job["conclusion"] not in JOB_CONCLUSIONS:
        return f"conclusion {job['conclusion']!r} is not a GitHub job conclusion"
    for field in ("started_at", "completed_at"):
        if job[field] is not None and not _iso_timestamp(job[field]):
            return f"{field} {job[field]!r} is not an ISO 8601 timestamp with a timezone"
    return None


def _iso_timestamp(value: str) -> bool:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})", value):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None


# --------------------------------------------------------------------------
# fetch
# --------------------------------------------------------------------------


def build_document(
    workflow: str,
    workflow_text: str,
    job: str,
    *,
    repository: str = DEFAULT_REPOSITORY,
    pins: Sequence[tuple[int, int]] | None = None,
    pinShas: Mapping[tuple[int, int], str] | None = None,
    gh: Gh = run_gh,
) -> dict[str, Any]:
    """The canonical rows document for one job, or raise.

    ``pinShas`` (from :func:`verify_latest_sample`) supplies the pinned runs' headSha;
    a pin without one is looked up per run.
    """

    key, names = resolve_job(workflow_text, job)
    sampled_with_sha: list[tuple[int, int, str | None]] = (
        [(run_id, attempt, (pinShas or {}).get((run_id, attempt))) for run_id, attempt in pins]
        if pins is not None
        else [(run_id, attempt, head_sha) for run_id, attempt, head_sha in sample_runs_with_sha(workflow, repository, gh)]
    )
    if not sampled_with_sha:
        raise HistoryUnavailable("the workflow has no completed runs; history cannot be read")
    sampled = [(run_id, attempt) for run_id, attempt, _ in sampled_with_sha]
    rows: list[dict[str, Any]] = []
    without: list[int] = []
    wanted = set(names)
    revision_cache: dict[str, tuple[set[str], dict[str, tuple[str, ...]]]] = {}
    for run_id, attempt, maybe_sha in sampled_with_sha:
        head_sha = maybe_sha if maybe_sha is not None else _run_head_sha(run_id, repository, gh)
        if head_sha not in revision_cache:
            revision_text = _workflow_revision_text(workflow, head_sha, repository, gh)
            revision_cache[head_sha] = _historical_attribution_names(
                revision_text, key=key, wanted=wanted, run_id=run_id, head_sha=head_sha
            )
        historical_key_names, signatures = revision_cache[head_sha]
        matched = [item for item in run_jobs(run_id, attempt, repository, gh) if item.get("name") in wanted]
        for item in matched:
            if item["name"] not in historical_key_names:
                raise HistoryRefused(
                    f"run {run_id} (revision {head_sha}): job row {item['name']!r} matches {key!r} display name(s) "
                    f"but {key!r} did not define that name in that workflow revision"
                )
        if signatures and matched:
            own = _twinRow(matched, key, signatures, f"run {run_id} (revision {head_sha})")
            matched = [own] if own is not None else []
        for item in matched:
            rows.append({
                "runId": run_id,
                "attempt": attempt,
                "name": item["name"],
                "conclusion": item.get("conclusion"),
                "started_at": item.get("started_at"),
                "completed_at": item.get("completed_at"),
            })
        if not matched:
            without.append(run_id)
    if not rows:
        raise HistoryUnavailable(
            f"none of the {len(sampled)} sampled runs has a job named {sorted(names)}; history cannot be read"
        )
    # Canonical order, so the bytes never depend on the order the API listed runs or jobs.
    rows.sort(key=_row_key)
    return {
        "schemaVersion": SCHEMA,
        "repository": repository,
        "workflow": workflow,
        "job": {"key": key, "displayNames": sorted(names)},
        "runs": [{"id": run_id, "attempt": attempt} for run_id, attempt in sorted(set(sampled))],
        "runsWithoutJob": sorted(set(without)),
        "jobs": rows,
    }


def _row_key(row: Mapping[str, Any]) -> tuple[Any, ...]:
    """A complete sort key: every field of a row, so equal keys mean identical rows."""

    return (
        row["runId"],
        row["attempt"],
        *(json.dumps(row.get(field), sort_keys=True) for field in ("name", "started_at", "completed_at", "conclusion")),
    )


def render(document: Mapping[str, Any]) -> bytes:
    return (json.dumps(document, indent=2, sort_keys=True, ensure_ascii=True) + "\n").encode("ascii")


def _checkout_root(cwd: Path) -> Path | None:
    done = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"], cwd=cwd, capture_output=True, text=True, check=False
    )
    return Path(done.stdout.strip()).resolve() if done.returncode == 0 and done.stdout.strip() else None


def check_out_path(out: Path, checkout: Path | None) -> Path:
    """``out`` resolved; refused when checkout is unknown, ``out`` is a symlink, or ``out`` lies inside it."""

    if checkout is None:
        raise HistoryRefused(
            "cannot verify repository checkout root (not inside a git checkout); refusing to write --out"
        )
    expanded = out.expanduser()
    if expanded.is_symlink():
        raise HistoryRefused(
            f"--out {out} is a symlink; refusing to write through a symlink"
        )
    checkout_root = checkout.expanduser().resolve()
    resolved = expanded.resolve()
    if resolved == checkout_root or checkout_root in resolved.parents:
        raise HistoryRefused(
            f"--out {out} is inside the repository checkout; the rows file must live outside it "
            f"(for example {HISTORY_DIR_HINT}/<dispatch-id>/build/<job-key>.json)"
        )
    return resolved


def fetch_main(args: Any, *, cwd: Path | None = None, gh: Gh = run_gh) -> int:
    """CLI body for ``workflowproof fetch``; returns the exit code."""

    cwd = (cwd or Path.cwd()).resolve()
    checkout = _checkout_root(cwd)
    try:
        if checkout is None:
            raise HistoryRefused(
                "cannot verify repository checkout root (not inside a git checkout); refusing to write --out"
            )
        workflow = str(PurePosixPath(args.workflow))
        if PurePosixPath(workflow).parent != PurePosixPath(".github/workflows") or not workflow.endswith(".yml"):
            raise HistoryRefused(f"--workflow {args.workflow!r} is not a direct-child .github/workflows/*.yml path")
        if workflow.endswith(".lock.yml"):
            raise HistoryRefused("--workflow is a gh-aw lock file; that route is founder-gated")
        path = checkout / workflow
        if not path.is_file():
            raise HistoryRefused(f"{workflow} does not exist in this checkout")
        out = check_out_path(Path(args.out), checkout)
        pins = parse_run_ids(args.run_ids) if args.run_ids else None
        pinShas = verify_latest_sample(pins, workflow, args.repo, gh) if pins is not None else None
        document = build_document(
            workflow, path.read_text(encoding="utf-8"), args.job, repository=args.repo, pins=pins,
            pinShas=pinShas, gh=gh,
        )
    except HistoryRefused as exc:
        print(f"refused: {exc}")
        return 2
    except HistoryUnavailable as exc:
        print(f"history unreadable: {exc}; stop")
        return 3
    except SampleMismatch as exc:
        print(f"MISMATCH: {exc}; stop")
        return 4
    payload = render(document)
    digest = hashlib.sha256(payload).hexdigest()
    # Compare in memory first: a mismatch creates, replaces and truncates nothing.
    if args.expect_sha256 and args.expect_sha256 != digest:
        print(f"MISMATCH: expected sha256 {args.expect_sha256}, recomputed {digest}; "
              "the recomputed rows differ; nothing written; stop")
        return 4
    try:
        _write_atomically(out, payload)
    except OSError as exc:
        print(f"refused: cannot write --out {out}: {exc}; nothing written")
        return 2
    run_ids = ",".join(f"{run['id']}:{run['attempt']}" for run in document["runs"])
    print(f"workflow: {document['workflow']}")
    print(f"job-key: {document['job']['key']}")
    print(f"display-names: {json.dumps(document['job']['displayNames'])}")
    print(f"runs: {len(document['runs'])} ({'pinned' if pins else f'latest {RUN_SAMPLE} completed'}); "
          f"rows: {len(document['jobs'])}; runs without this job: {len(document['runsWithoutJob'])}")
    print(f"out: {out}")
    print(f"sha256: {digest}")
    print(f"run-ids: {run_ids}")
    if args.expect_sha256:
        print("recompute: byte-identical")
    return 0


def _write_atomically(out: Path, payload: bytes) -> None:
    """Write ``payload`` to ``out`` through a temp file in the same directory and a rename.

    A reader sees either the previous file or the complete new one, never a partial
    write; on any failure the temp file is removed and ``out`` is untouched.
    """

    out.parent.mkdir(parents=True, exist_ok=True)
    handle, temp = tempfile.mkstemp(prefix=f".{out.name}.", suffix=".tmp", dir=out.parent)
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, out)
    except BaseException:
        Path(temp).unlink(missing_ok=True)
        raise


# --------------------------------------------------------------------------
# Provenance check (mechanical) and verifier recompute (rendered)
# --------------------------------------------------------------------------


def uses_fetch(allowed_commands: Sequence[str]) -> bool:
    """Whether a packet was commissioned under the envelope that includes ``fetch``."""

    return any("gaia_cli.steward.workflowproof fetch" in command for command in allowed_commands)


def _proof_command(command: str) -> tuple[str, Any] | None:
    """``(subcommand, parsed args)`` for a ``workflowproof`` invocation, else None."""

    from gaia_cli.steward.workflowproof import build_parser

    try:
        tokens = shlex.split(command)
    except ValueError:
        return None
    for index in range(len(tokens) - 1):
        if tokens[index] == "-m" and tokens[index + 1] == "gaia_cli.steward.workflowproof":
            rest: list[str] = []
            for token in tokens[index + 2:]:
                if token in _SHELL_BREAKS:
                    break
                rest.append(token)
            try:
                parsed = build_parser().parse_args(rest)
            except SystemExit:
                return None
            return parsed.rule, parsed
    return None


def _entries(transcript_text: str) -> list[dict[str, Any]]:
    try:
        data = json.loads(transcript_text)
    except json.JSONDecodeError:
        return []
    entries = data.get("entries") if isinstance(data, dict) else None
    return [e for e in entries if isinstance(e, dict)] if isinstance(entries, list) else []


def flagged_jobs(evidence: Mapping[str, Any]) -> list[str]:
    state = evidence.get("observedState", evidence)
    findings = state.get("findings") if isinstance(state, Mapping) else None
    jobs: list[str] = []
    for item in findings or []:
        if isinstance(item, Mapping) and item.get("rule") == "missing-timeout":
            match = _FLAGGED.match(str(item.get("detail", "")))
            if match:
                jobs.append(match.group("job"))
    return sorted(set(jobs))


@dataclass(frozen=True)
class FetchRecord:
    """One successful ``fetch`` proof entry, with every metadata field present exactly once."""

    workflow: str
    job: str
    out: str
    sha256: str
    run_ids: str


def _single(label: str, pattern: re.Pattern[str], output: str) -> str | None:
    """The field's value when exactly one line carries its label and that line is valid.

    Labels are counted before values are validated, so a valid line next to a
    malformed duplicate (``sha256: ABC...``, ``run-ids: invalid``) is refused
    rather than silently resolved to the valid one.
    """

    labelled = [line for line in output.splitlines() if line.startswith(f"{label}:")]
    if len(labelled) != 1:
        return None
    found = pattern.findall(labelled[0])
    return found[0].strip() if len(found) == 1 else None


def parse_provenance(transcript_text: str) -> tuple[list[FetchRecord], list[tuple[str, Any]], list[str]]:
    """Parse item-2 proof entries once: ``(fetch records, rule entries, problems)``.

    Metadata is read only from the captured output of a successful ``fetch`` entry,
    never from a history/no-history entry or a statement. A fetch entry whose output
    lacks, repeats or contradicts any field (``workflow``, ``job-key``, ``sha256``,
    ``run-ids``) is a problem, not a skipped record.
    """

    records: list[FetchRecord] = []
    rules: list[tuple[str, Any]] = []
    problems: list[str] = []
    for entry in _entries(transcript_text):
        if entry.get("contractIndex") != 2 or entry.get("exitCode") != 0:
            continue
        parsed = _proof_command(str(entry.get("command", "")))
        if parsed is None:
            continue
        rule, args = parsed
        if rule != "fetch":
            rules.append((rule, args))
            continue
        if args.run_ids or args.expect_sha256:
            # --run-ids / --expect-sha256 are the verifier's recompute flags. A builder
            # must sample the latest completed runs, never choose which runs count.
            problems.append(
                f"fetch entry for {str(args.job)[:60]!r} pins --run-ids/--expect-sha256; the builder "
                "must sample the latest completed runs"
            )
            continue
        output = str(entry.get("output", ""))
        fields = {
            "workflow": _single("workflow", _WORKFLOW_LINE, output),
            "job-key": _single("job-key", _JOB_KEY, output),
            "sha256": _single("sha256", _SHA, output),
            "run-ids": _single("run-ids", _RUN_IDS, output),
        }
        missing = sorted(name for name, value in fields.items() if value is None)
        if missing:
            problems.append(
                f"fetch entry for {str(args.job)[:60]!r} lacks exactly one {', '.join(missing)} line in its output"
            )
            continue
        if fields["workflow"] != args.workflow or fields["job-key"] != args.job:
            problems.append(
                f"fetch entry for {str(args.job)[:60]!r}: its output names {fields['workflow']!r} / "
                f"{fields['job-key']!r}, not the command's --workflow / --job"
            )
            continue
        records.append(FetchRecord(args.workflow, args.job, args.out, fields["sha256"], fields["run-ids"]))
    return records, rules, problems


def _path_pair(raw: str) -> tuple[str, str]:
    """Return ``(normalized_path, resolved_realpath)`` for provenance path matching."""

    if not raw:
        return raw, raw
    norm = os.path.normpath(raw)
    try:
        resolved = str(Path(raw).expanduser().resolve())
    except (OSError, RuntimeError) as exc:
        raise HistoryRefused(f"cannot resolve path {raw!r}: {exc}") from exc
    return norm, resolved


def history_provenance(
    *, evidence: Mapping[str, Any], subject: str | None, transcript_text: str, dispatch_id: str
) -> tuple[list[str], list[str]]:
    """``(violations, verifier recompute commands)`` from one parse of the transcript.

    Every flagged job needs exactly one complete fetch record for the subject
    workflow, and a history/no-history entry reading exactly that record's ``--out``.
    The recompute commands are rendered only from those records, with the subject
    and job names taken from the packet; any violation yields no commands, and the
    violations reject the build, so provenance is never silently omitted.
    """

    records, rules, problems = parse_provenance(transcript_text)
    flagged = flagged_jobs(evidence)
    if subject is None or _SAFE_PATH.fullmatch(subject) is None:
        problems.append(f"the packet subject {subject!r} is not a direct-child workflow path")
    by_job: dict[str, list[FetchRecord]] = {}
    by_out: dict[str, list[FetchRecord]] = {}
    by_resolved_out: dict[str, list[FetchRecord]] = {}
    record_pairs: list[tuple[FetchRecord, tuple[str, str]]] = []
    for record in records:
        by_job.setdefault(record.job, []).append(record)
        try:
            pair = _path_pair(record.out)
        except HistoryRefused as exc:
            problems.append(str(exc))
            continue
        record_pairs.append((record, pair))
        norm_out, resolved_out = pair
        by_out.setdefault(norm_out, []).append(record)
        by_resolved_out.setdefault(resolved_out, []).append(record)
    for out_path, out_records in sorted(by_out.items()):
        if len(out_records) > 1:
            jobs_sharing = ", ".join(repr(r.job) for r in out_records)
            problems.append(
                f"duplicate --out {out_path!r} shared by {len(out_records)} fetch entries ({jobs_sharing}); "
                "every fetch entry must use a distinct --out path"
            )
    for resolved_path, out_records in sorted(by_resolved_out.items()):
        if len(out_records) > 1:
            distinct_norms = {os.path.normpath(r.out) if r.out else r.out for r in out_records}
            if len(distinct_norms) > 1:
                jobs_sharing = ", ".join(repr(r.job) for r in out_records)
                raw_outs = ", ".join(repr(r.out) for r in out_records)
                problems.append(
                    f"duplicate --out alias {resolved_path!r} shared by {len(out_records)} fetch entries "
                    f"({jobs_sharing} via {raw_outs}); every fetch entry must use a distinct --out path"
                )
    outs = {pair for _, pair in record_pairs}
    rule_pairs: list[tuple[str, Any, tuple[str, str]]] = []
    for rule, args in rules:
        try:
            history_pair = _path_pair(args.history)
        except HistoryRefused as exc:
            problems.append(str(exc))
            continue
        rule_pairs.append((rule, args, history_pair))
        if history_pair not in outs:
            problems.append(f"{rule} --history {args.history} was not produced by a workflowproof fetch entry")
    for job in sorted(set(by_job) - set(flagged)):
        problems.append(f"fetch entry for unflagged job {job[:60]!r}; records must cover exactly the flagged jobs")
    chosen: dict[str, FetchRecord] = {}
    for job in flagged:
        found = by_job.get(job, [])
        if not _SAFE_KEY.fullmatch(job):
            problems.append(f"job {job[:60]!r} is not a plain YAML job key")
        elif not found:
            problems.append(f"job {job!r}: no successful workflowproof fetch entry under proof item 2")
        elif len(found) > 1:
            problems.append(f"job {job!r}: {len(found)} fetch entries; exactly one is allowed")
        elif found[0].workflow != subject:
            problems.append(f"job {job!r}: fetched {found[0].workflow}, not the subject {subject}")
        else:
            try:
                found_pair = _path_pair(found[0].out)
            except HistoryRefused as exc:
                problems.append(str(exc))
                continue
            if not any(history_pair == found_pair for _, _, history_pair in rule_pairs):
                problems.append(f"job {job!r}: no history or no-history entry reads its fetched rows file")
            else:
                chosen[job] = found[0]
    if problems or not flagged:
        return problems or ["the packet names no flagged job"], []
    commands: list[str] = []
    for job in flagged:
        record = chosen[job]
        rows = f"{HISTORY_DIR_HINT}/{dispatch_id}/verify/{job}.json"
        commands.append(
            f"python -m gaia_cli.steward.workflowproof fetch --workflow {subject} --job {job} "
            f"--run-ids {record.run_ids} --expect-sha256 {record.sha256} --out {rows}"
        )
        commands.append(f"python -m gaia_cli.steward.workflowproof history --history {rows}")
    return [], commands
