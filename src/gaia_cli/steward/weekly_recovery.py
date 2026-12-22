"""One-week, additive Class B proposal and proof boundary for #2680."""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
import tempfile
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Mapping

from gaia_cli.steward.models import stable_json
# The founder-gated policy module owns what this route is and where it may write.
from gaia_cli.steward.policy import WEEKLYDEBTKIND as KIND, WEEKLYFIRSTWEEK as FIRST_WEEK, WEEKLYRULE as RULE
from gaia_cli.steward.primitives.files import SensorUnavailable
from gaia_cli.steward.weekly_reports import (
    HTML_INDEX, JSON_INDEX, MAX_BLOB, OID, RUN_TIME, ArchiveTree,
    ReportHTML, WeeklyReportSensor, archive_links, archive_shell_valid, git, index_row_valid,
    instant, json_object, published_commit, read_index, read_report, report_html_valid, week_date, week_paths,
)
from gaia_cli.steward.workflowhistory import DEFAULT_REPOSITORY
from gaia_cli.steward.workflowproof import WorkflowProofError, apply_patch

if TYPE_CHECKING:
    from gaia_cli.steward.models import DispatchPacket
    from gaia_cli.steward.verification import ChangeSet, ProofTranscript

FINDINGS = ("missing-report-json", "missing-report-html", "missing-archive-json-row", "missing-archive-html-link")
INPUTS = tuple(f"docs/api/v1/trending/{name}.json" for name in ("7d", "ascended", "contested"))
GENERATOR = "scripts/contentEngine/generate_weekly_report.py"
TEMPLATES = "scripts/contentEngine/templates"
# Fixed, not whatever the local ``origin`` points at.
PUBLICATION = f"https://github.com/{DEFAULT_REPOSITORY}.git"
DIGEST = re.compile(r"[0-9a-f]{64}\Z")
# The Atlas prerender restamps this one registry date on <main>, which sits before the start marker.
SNAPSHOT = re.compile(r'(<main\b[^<>]*\bdata-atlas-page="reports"[^<>]*\bdata-snapshot=")[0-9]{4}-[0-9]{2}-[0-9]{2}(")')


class RecoveryRefused(ValueError):
    """A safe, fixed reason to refuse the candidate."""


def paths_for(week: object, state: Mapping) -> tuple[str, ...]:
    day = week_date(week)
    findings = state.get("findings")
    main = state.get("mainCommit")
    if (day is None or day < FIRST_WEEK or state.get("laneEligible") is not True
            or not isinstance(main, str) or not OID.fullmatch(main)
            or not isinstance(findings, list) or not findings
            or any(not isinstance(item, str) or item not in FINDINGS for item in findings)
            or len(set(findings)) != len(findings)):
        return ()
    return tuple(path for item, path in zip(FINDINGS, (*week_paths(week), JSON_INDEX, HTML_INDEX)) if item in findings)


def _source_oid(root: Path, commit: str, path: str, kind: str) -> str:
    result = git(root, "rev-parse", "--verify", "--quiet", f"{commit}:{path}")
    value = result.stdout.decode("ascii", errors="replace").strip()
    if result.returncode or not OID.fullmatch(value) or not _object_type(root, value, kind):
        raise RecoveryRefused("pinned source object is unavailable or the wrong type")
    return value


def _object_type(root: Path, oid: str, kind: str) -> bool:
    result = git(root, "cat-file", "-t", oid)
    return result.returncode == 0 and result.stdout.strip() == kind.encode("ascii")


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _askPublication() -> subprocess.CompletedProcess[bytes]:
    """``ls-remote`` where no local Git setting can redirect it: outside any checkout, with no system, user or
    environment configuration. Only the session's proxy variables and CA settings are kept."""
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_") or key.startswith("GIT_SSL_CA")}
    with tempfile.TemporaryDirectory(prefix="steward-ls-remote-") as outside:
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0",
                   GIT_CEILING_DIRECTORIES=str(Path(outside).resolve().parent))
        try:
            return subprocess.run(["git", "ls-remote", PUBLICATION], cwd=outside, env=env, capture_output=True, timeout=15)
        except (OSError, subprocess.SubprocessError) as exc:
            raise RecoveryRefused("GitHub could not be asked whether the exact source was ever published") from exc


def _requirePublished(root: Path, commit: str) -> None:
    """Any local ref can be written by a builder, so ask GitHub which tips the repository has now.

    Refuses, never passes, when GitHub cannot be asked. A pass shows only that the commit is there: anyone who may
    push a branch could have put it there, so the independent reviewer still has to check where it came from.
    """
    remote = _askPublication()
    if remote.returncode or not remote.stdout.strip():
        raise RecoveryRefused("GitHub could not be asked whether the exact source was ever published")
    local = git(root, "for-each-ref", "--contains", commit, "--format=%(objectname)")
    published = {line.split(b"\t", 1)[0] for line in remote.stdout.splitlines()}
    if local.returncode or not published & set(local.stdout.split()):
        raise RecoveryRefused("exact source is not on any fetched branch, pull request or tag that the repository has now")


def _require_source(root: Path, main: str, week: str, candidate: dict[str, str], proof: dict,
                    main_tree: ArchiveTree) -> None:
    """Bind candidate bytes to pins; provenance judgments/replay still require a verifier."""
    pair = week_paths(week)
    if proof.get("week") != week or proof.get("mainCommit") != main:
        raise RecoveryRefused("provenance must name the dispatched week and publication commit")
    if proof.get("sha256") != {path: _sha(candidate[path]) for path in pair}:
        raise RecoveryRefused("provenance must bind both candidate report files by SHA-256")
    mode = proof.get("mode")
    if mode == "archive-only":
        if any(main_tree.read(path) != candidate[path] for path in pair):
            raise RecoveryRefused("archive-only recovery must use both already-published report files")
        return
    for key in ("search", "limitations"):
        if not isinstance(proof.get(key), str) or not proof[key].strip():
            raise RecoveryRefused("provenance must document search scope and source limitations")
    if mode == "retained-artifact":
        if (type(proof.get("runId")) is not int or proof["runId"] <= 0
                or type(proof.get("artifactId")) is not int or proof["artifactId"] <= 0
                or not isinstance(proof.get("artifactSha256"), str) or not DIGEST.fullmatch(proof["artifactSha256"])):
            raise RecoveryRefused("retained artifacts require immutable run, artifact and archive digest pins")
        return  # Verified independently by downloading/replaying the pinned artifact, never by this local check.
    commit = proof.get("sourceCommit")
    if not isinstance(commit, str) or not OID.fullmatch(commit) or not _object_type(root, commit, "commit"):
        raise RecoveryRefused("source commit is not pinned or cannot be read")
    if mode == "exact-git":
        _requirePublished(root, commit)
        original = ArchiveTree(root, commit)
        if any(original.read(path) != candidate[path] for path in pair):
            raise RecoveryRefused("exact recovery does not match the original Git blobs")
        if proof.get("blobs") != {path: original.entries[path][1] for path in pair}:
            raise RecoveryRefused("exact recovery requires both original blob IDs")
        return
    if mode != "historical-projections":
        raise RecoveryRefused("unrecognized historical recovery source")
    history = git(root, "rev-list", "--first-parent", "--max-count=100000", main)
    if history.returncode or commit.encode("ascii") not in history.stdout.splitlines():
        raise RecoveryRefused("historical source is not proven on first-parent publication history")
    stamp = git(root, "show", "-s", "--format=%cI", commit)
    if stamp.returncode:
        raise RecoveryRefused("source commit timestamp unavailable")
    when = instant(stamp.stdout.decode("ascii").strip())
    due = datetime.combine(week_date(week), RUN_TIME)
    if not due - timedelta(days=7) <= when <= due:
        raise RecoveryRefused("historical commit is outside the week’s pre-run source window")
    if (proof.get("generatorBlob") != _source_oid(root, commit, GENERATOR, "blob")
            or proof.get("templateTree") != _source_oid(root, commit, TEMPLATES, "tree")):
        raise RecoveryRefused("historical generator or template pin does not match the source commit")
    inputs = {}
    for path, collection in zip(INPUTS, ("skills", "skills", "buckets")):
        blob = _source_oid(root, commit, path, "blob")
        size = git(root, "cat-file", "-s", blob)
        if size.returncode or int(size.stdout) > MAX_BLOB:
            raise RecoveryRefused("historical projection unavailable or above the read limit")
        result = git(root, "cat-file", "blob", blob)
        if result.returncode or len(result.stdout) != int(size.stdout):
            raise RecoveryRefused("historical projection unavailable")
        projection = json_object(result.stdout.decode("utf-8"))
        if not isinstance(projection.get(collection), list) or any(not isinstance(item, dict) for item in projection[collection]):
            raise RecoveryRefused("historical projection has the wrong collection shape")
        stamp = projection.get("generatedAt")
        if instant(stamp) > when:
            raise RecoveryRefused("historical projection postdates the pinned source commit")
        inputs[path] = {"blob": blob, "generatedAt": stamp}
    if proof.get("inputs") != inputs:
        raise RecoveryRefused("all three historical blob IDs and embedded dates must match")
    report = read_report(candidate[pair[0]], week)
    if report["salvageLayer"] != "L3" or instant(report["generatedAt"]) != when:
        raise RecoveryRefused("historical report must use deterministic L3 with the source commit timestamp")


def _shell(text: str) -> tuple[str, str]:
    start, end = "<!-- gaia:atlas-start -->", "<!-- gaia:atlas-end -->"
    if text.count(start) != 1 or text.count(end) != 1:
        raise RecoveryRefused("archive Atlas render markers missing or ambiguous")
    before, _, render = text.partition(start)
    if end in before:
        raise RecoveryRefused("archive Atlas render markers reversed")
    return SNAPSHOT.sub(r"\1\2", before), render.partition(end)[2]


def recovery_violations(root: Path, packet: DispatchPacket, changes: ChangeSet, diff: str,
                        proof: ProofTranscript, base: str | None, at: str) -> list[str] | None:
    if packet.rule != RULE:
        return None
    week = packet.debt.get("subject", {}).get("id")
    state = packet.debt.get("observedState", {})
    expected = paths_for(week, state)
    if (packet.debt.get("kind") != KIND or packet.debt.get("source") != WeeklyReportSensor.id
            or not expected or tuple(packet.allowed_paths) != expected or set(changes.paths) != set(expected)
            or not base or not OID.fullmatch(base)):
        return ["candidate or dispatch is not scoped to exactly the observed, missing surfaces of one week"]
    if re.search(r"^(?:old mode |new mode |new file mode (?!100644$)|deleted file mode |Binary files |GIT binary patch)", diff, re.M):
        return ["creation must be a regular 100644 text file; binary, deletion and mode changes are forbidden"]
    try:
        main = published_commit(root)
        fresh = next((obs for obs in WeeklyReportSensor().scan(root, at) if obs.subject.id == week), None)
        if (main != state["mainCommit"] or fresh is None or fresh.status != "drift"
                or fresh.observed_state != state):
            raise RecoveryRefused("publication tip or finding changed; rescan and redispatch")
        tree, baseline = ArchiveTree(root, main), ArchiveTree(root, base)
        pair = week_paths(week)
        before = {path: tree.read(path) for path in (*pair, JSON_INDEX, HTML_INDEX)}
        if any(baseline.read(path) != text for path, text in before.items()):
            raise RecoveryRefused("candidate base differs from the observed publication for the four scoped surfaces")
        patched = dict(before)
        hunks_by_path = dict(changes.report_patches)
        for change in changes.changes:
            path = change.path
            hunks = hunks_by_path.get(path)
            if not hunks or change.deleted_file or change.created_file != (before[path] is None):
                raise RecoveryRefused("only missing report files may be created; existing reports must not be overwritten")
            if change.created_file:
                start, length, lines = hunks[0]
                if len(hunks) != 1 or start or length or not lines or any(
                    marker != "+" or (no_newline and i != len(lines) - 1)
                    for i, (marker, _, no_newline) in enumerate(lines)
                ):
                    raise RecoveryRefused("new report is not a plain full-file addition")
                patched[path] = "\n".join(line[1] for line in lines) + ("" if lines[-1][2] else "\n")
            else:
                patched[path] = apply_patch(before[path], hunks)
        report = read_report(patched[pair[0]], week)
        if not report_html_valid(patched[pair[1]], week, report):
            raise RecoveryRefused("candidate permanent HTML is incomplete or does not match the canonical JSON")
        old_index, index = read_index(before[JSON_INDEX]), read_index(patched[JSON_INDEX])
        old_rows = [row for row in old_index["reports"] if row["reportId"] != week]
        new_rows = [row for row in index["reports"] if row["reportId"] != week]
        target = [row for row in index["reports"] if row["reportId"] == week]
        # Serialize rather than comparing Python bool/number coercions in old data.
        if (stable_json(old_rows) != stable_json(new_rows) or len(target) != 1
                or not index_row_valid(target[0], week, report)
                or {k: v for k, v in old_index.items() if k not in ("reports", "generatedAt")}
                != {k: v for k, v in index.items() if k not in ("reports", "generatedAt")}):
            raise RecoveryRefused("archive JSON must preserve all existing rows and add only the subject row")
        weeks = [row["reportId"] for row in index["reports"]]
        if weeks != sorted(weeks, reverse=True):
            raise RecoveryRefused("archive JSON must keep the publisher's newest-first order")
        old_page, page = ReportHTML(before[HTML_INDEX]), ReportHTML(patched[HTML_INDEX])
        old_links, old_wrong = archive_links(old_page)
        links, wrong = archive_links(page)
        old_links[week] = 1
        if (not archive_shell_valid(page) or _shell(before[HTML_INDEX]) != _shell(patched[HTML_INDEX])
                or old_page.structured != page.structured or links != old_links or wrong != old_wrong
                or Counter(href for href, _ in old_page.anchors) - Counter(href for href, _ in page.anchors)):
            raise RecoveryRefused("archive HTML must preserve its shell, structured data and existing report links")
        outputs = proof.outputs.get(1, ())
        if len(outputs) != 1:
            raise RecoveryRefused("proof item 1 must contain exactly one recovery provenance object")
        _require_source(root, main, week, patched, json_object(outputs[0]), tree)
    except RecoveryRefused as exc:
        return [f"weekly recovery proof failed: {exc}"]
    except (TypeError, ValueError, KeyError, OverflowError, SensorUnavailable, WorkflowProofError):
        return ["weekly recovery proof failed: invalid or unavailable input"]
    return []
