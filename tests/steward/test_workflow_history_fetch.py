"""workflowproof fetch: the one deterministic way to produce a job's history rows file.

Decision steward-workflow-timeout-history-fetch-2283. Covers key -> display-name
mapping, a renamed job, empty history, API failure, the outside-checkout rule, the
mechanical provenance check, and verifier recompute parity (pinned refetch is
byte-identical and the recomputed value matches).
"""

from __future__ import annotations

import base64
import json
import shlex
import subprocess
from pathlib import Path
from typing import Any, Sequence

import pytest

from gaia_cli.steward import workflowhistory as wh
from gaia_cli.steward.models import AuthorityClass, DispatchPacket, RoutingBudget
from gaia_cli.steward.policy import StewardPolicy
from gaia_cli.steward.prompt import render_tree_keeper_prompt, render_verifier_prompt
from gaia_cli.steward.verification import (
    PROOF_TRANSCRIPT_SCHEMA,
    evaluate,
    parse_proof_transcript,
    parse_unified_diff,
    workflow_history_check,
)
from gaia_cli.steward.workflowproof import _main as proof_main
from gaia_cli.steward.workflowproof import build_parser

REPO_ROOT = Path(__file__).resolve().parents[2]
RULE = "workflow-timeout-repair"
WF = ".github/workflows/backfill.yml"

WORKFLOW = """name: Backfill
on: workflow_dispatch
jobs:
  backfill:
    name: Create releases for all tags missing one
    runs-on: ubuntu-latest
    steps:
      - run: echo hi
  plain:
    runs-on: ubuntu-latest
    steps:
      - run: echo hi
"""


def _row(name: str, conclusion: str, start: str, end: str) -> dict[str, Any]:
    return {"name": name, "conclusion": conclusion, "started_at": start, "completed_at": end, "id": 9, "steps": []}


class FakeGh:
    """Answers the read-only GETs fetch makes; records every call."""

    def __init__(
        self,
        runs: list[tuple[int, int]],
        jobs: dict[int, list[dict[str, Any]]],
        *,
        total: dict[int, int] | None = None,
        run_shas: dict[int, Any] | None = None,
        workflows: dict[str, str] | None = None,
        default_workflow: str = WORKFLOW,
        raw_contents: dict[str, str] | None = None,
    ):
        self.runs = runs
        self.jobs = jobs
        self.total = total or {}
        self.run_shas = run_shas if run_shas is not None else {}
        self.workflows = workflows or {}
        self.default_workflow = default_workflow
        self.raw_contents = raw_contents or {}
        self.calls: list[list[str]] = []

    def _sha_for(self, run_id: int) -> Any:
        if run_id in self.run_shas:
            return self.run_shas[run_id]
        return f"sha-{run_id}"

    def __call__(self, args: Sequence[str]) -> str:
        self.calls.append(list(args))
        if args[0] == "run":
            assert "--status" in args and "completed" in args and "--limit" in args
            limit = int(args[args.index("--limit") + 1])
            assert limit == wh.RUN_SAMPLE
            payload = []
            for r, a in self.runs[:limit]:
                row: dict[str, Any] = {"databaseId": r, "attempt": a}
                sha = self._sha_for(r)
                if sha is not None:
                    row["headSha"] = sha
                payload.append(row)
            return json.dumps(payload)
        assert args[0] == "api"
        endpoint = args[1]
        if "/contents/" in endpoint:
            ref = endpoint.split("?ref=", 1)[1]
            if ref in self.raw_contents:
                return self.raw_contents[ref]
            text = self.workflows.get(ref, self.default_workflow)
            encoded = base64.b64encode(text.encode("utf-8")).decode("ascii")
            return json.dumps({"type": "file", "encoding": "base64", "content": encoded})
        if "/attempts/" in endpoint:
            run_id = int(endpoint.split("/runs/")[1].split("/")[0])
            listed = self.jobs.get(run_id, [])
            return json.dumps({"total_count": self.total.get(run_id, len(listed)), "jobs": listed})
        run_id = int(endpoint.split("/runs/")[1].split("?")[0])
        sha = self._sha_for(run_id)
        body: dict[str, Any] = {"id": run_id}
        if sha is not None:
            body["head_sha"] = sha
        return json.dumps(body)


CURRENT = "Create releases for all tags missing one"
OLD = "Create missing tags and releases"


def _renamed_gh() -> FakeGh:
    return FakeGh(
        [(30, 1), (20, 2), (10, 1)],
        {
            30: [_row(CURRENT, "success", "2026-11-01T00:00:00Z", "2026-11-01T00:00:40Z"),
                 _row("plain", "success", "2026-11-01T00:00:00Z", "2026-11-01T00:00:05Z")],
            20: [_row(CURRENT, "success", "2026-10-01T00:00:00Z", "2026-10-01T00:01:00Z")],
            10: [_row(OLD, "success", "2026-09-01T00:00:00Z", "2026-09-01T00:30:00Z")],
        },
        run_shas={30: "sha-new", 20: "sha-new", 10: "sha-old"},
        workflows={"sha-old": WORKFLOW.replace(CURRENT, OLD)},
    )


@pytest.fixture()
def checkout(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / ".github" / "workflows").mkdir(parents=True)
    (root / WF).write_text(WORKFLOW, encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    return root


def _fetch(checkout: Path, out: Path, gh: FakeGh, *extra: str, job: str = "backfill") -> int:
    args = build_parser().parse_args(["fetch", "--workflow", WF, "--job", job, "--out", str(out), *extra])
    return wh.fetch_main(args, cwd=checkout, gh=gh)


def _lines(text: str) -> dict[str, str]:
    return dict(line.split(": ", 1) for line in text.splitlines() if ": " in line)


# --- key -> display-name mapping ------------------------------------------------------


def test_key_maps_to_its_name_and_a_nameless_job_to_its_key() -> None:
    assert wh.resolve_job(WORKFLOW, "backfill") == ("backfill", (CURRENT,))
    assert wh.resolve_job(WORKFLOW, "plain") == ("plain", ("plain",))


def test_a_display_name_resolves_to_its_key() -> None:
    assert wh.resolve_job(WORKFLOW, CURRENT) == ("backfill", (CURRENT,))


def test_matrix_names_expand_per_leg() -> None:
    text = """jobs:
  py:
    name: Python SDK (Python ${{ matrix.python-version }})
    strategy:
      matrix:
        python-version: ['3.10', '3.12']
  node:
    strategy:
      matrix:
        node: [18, 20]
        os: [linux]
"""
    assert wh.resolve_job(text, "py")[1] == ("Python SDK (Python 3.10)", "Python SDK (Python 3.12)")
    assert wh.resolve_job(text, "node")[1] == ("node (18, linux)", "node (20, linux)")


@pytest.mark.parametrize(
    "job, why",
    [
        ("    name: Build ${{ github.ref }}\n", "expression"),
        ("    strategy:\n      matrix:\n        v: [1]\n        include: [{v: 2}]\n", "include/exclude"),
        ("    strategy:\n      matrix:\n        v: [3.10]\n", "ambiguous"),
        ("    strategy:\n      matrix: ${{ fromJSON(inputs.m) }}\n", "literal mapping"),
        ("    uses: ./.github/workflows/x.yml\n", "reusable-workflow call"),
    ],
)
def test_unresolvable_display_names_are_refused(job: str, why: str) -> None:
    with pytest.raises(wh.HistoryRefused, match=why):
        wh.resolve_job("jobs:\n  a:\n" + job + "    runs-on: x\n", "a")


def test_two_jobs_sharing_a_display_name_are_refused() -> None:
    text = "jobs:\n  a:\n    name: Same\n  b:\n    name: Same\n"
    with pytest.raises(wh.HistoryRefused, match="shares display name"):
        wh.resolve_job(text, "a")
    with pytest.raises(wh.HistoryRefused, match="matches 2"):
        wh.resolve_job(text, "Same")


@pytest.mark.parametrize(
    "sibling_block",
    [
        "  mystery:\n    name: Build ${{ github.ref }}\n    runs-on: ubuntu-latest\n",
        "  mystery:\n    strategy:\n      matrix: ${{ fromJSON(inputs.m) }}\n    runs-on: ubuntu-latest\n",
    ],
)
def test_sibling_with_unresolvable_display_name_or_matrix_is_refused(
    checkout: Path, tmp_path: Path, sibling_block: str
) -> None:
    workflow_text = WORKFLOW + sibling_block
    with pytest.raises(wh.HistoryRefused, match="mystery"):
        wh.resolve_job(workflow_text, "backfill")
    (checkout / WF).write_text(workflow_text, encoding="utf-8")
    out = tmp_path / "hist" / "backfill.json"
    assert _fetch(checkout, out, _renamed_gh(), job="backfill") == 2
    assert not out.exists()


# --- fetch ----------------------------------------------------------------------------


def test_a_renamed_job_yields_rows_for_its_current_display_name_only(checkout: Path, tmp_path: Path, capsys) -> None:
    out = tmp_path / "hist" / "backfill.json"
    assert _fetch(checkout, out, _renamed_gh()) == 0
    document = json.loads(out.read_text(encoding="utf-8"))
    assert {row["name"] for row in document["jobs"]} == {CURRENT}
    assert [row["runId"] for row in document["jobs"]] == [20, 30]  # canonical order, not API order
    assert document["runsWithoutJob"] == [10]
    assert document["runs"] == [{"id": 10, "attempt": 1}, {"id": 20, "attempt": 2}, {"id": 30, "attempt": 1}]
    printed = _lines(capsys.readouterr().out)
    assert printed["job-key"] == "backfill"
    assert printed["run-ids"] == "10:1,20:2,30:1"
    # The old name's 30-minute run never reaches the rule: max(2 x 60 s, 1.5 x 60 s) -> 5.
    assert proof_main(["history", "--history", str(out)]) == 0
    assert capsys.readouterr().out.strip().splitlines()[-1] == "5"


def test_fetch_reads_the_attempt_the_run_list_reported(checkout: Path, tmp_path: Path) -> None:
    gh = _renamed_gh()
    _fetch(checkout, tmp_path / "h.json", gh)
    assert ["api", "repos/gaia-research/gaia-skill-tree/actions/runs/20/attempts/2/jobs?per_page=100"] in gh.calls


def test_empty_history_stops_and_writes_nothing(checkout: Path, tmp_path: Path, capsys) -> None:
    out = tmp_path / "h.json"
    assert _fetch(checkout, out, FakeGh([], {})) == 3
    assert "no completed runs" in capsys.readouterr().out
    assert not out.exists()


def test_no_row_for_the_job_stops(checkout: Path, tmp_path: Path, capsys) -> None:
    gh = FakeGh([(1, 1)], {1: [_row(OLD, "success", "2026-09-01T00:00:00Z", "2026-09-01T00:01:00Z")]})
    out = tmp_path / "h.json"
    assert _fetch(checkout, out, gh) == 3
    assert "history cannot be read" in capsys.readouterr().out
    assert not out.exists()


def test_an_api_failure_stops_and_writes_nothing(checkout: Path, tmp_path: Path, monkeypatch, capsys) -> None:
    def failing(*_a, **_k):
        return subprocess.CompletedProcess(args=[], returncode=1, stdout="", stderr="HTTP 502")

    real = subprocess.run
    monkeypatch.setattr(wh.subprocess, "run", lambda cmd, **k: failing() if cmd[0] == "gh" else real(cmd, **k))
    out = tmp_path / "h.json"
    args = build_parser().parse_args(["fetch", "--workflow", WF, "--job", "backfill", "--out", str(out)])
    assert wh.fetch_main(args, cwd=checkout) == 3
    assert "history unreadable" in capsys.readouterr().out
    assert not out.exists()


def test_a_truncated_jobs_page_is_not_a_sample(checkout: Path, tmp_path: Path) -> None:
    gh = _renamed_gh()
    gh.total[30] = 150
    assert _fetch(checkout, tmp_path / "h.json", gh) == 3


_VALID = _row(CURRENT, "success", "2026-11-01T00:00:00Z", "2026-11-01T00:00:40Z")


@pytest.mark.parametrize("rows, total", [
    pytest.param([_VALID, None], None, id="null-row"),
    pytest.param([_VALID, "job"], None, id="string-row"),
    pytest.param([_VALID, {k: v for k, v in _VALID.items() if k != "name"}], None, id="nameless-row"),
    pytest.param([_VALID, {**_VALID, "name": "  "}], None, id="blank-name"),
    pytest.param([_VALID, {**_VALID, "name": 7}], None, id="non-string-name"),
    pytest.param([{k: v for k, v in _VALID.items() if k != "conclusion"}], None, id="missing-conclusion"),
    pytest.param([{**_VALID, "started_at": 1700000000}], None, id="numeric-timestamp"),
    pytest.param([_VALID], -1, id="negative-total"),
    pytest.param([_VALID], True, id="bool-total"),
    pytest.param([_VALID], False, id="bool-false-total"),
    pytest.param([_VALID, _VALID], 1, id="total-below-rows"),
    pytest.param([_VALID], "1", id="string-total"),
    pytest.param([{**_VALID, "conclusion": "nonsense"}], None, id="unknown-conclusion"),
    pytest.param([{**_VALID, "conclusion": "SUCCESS"}], None, id="wrong-case-conclusion"),
    pytest.param([{**_VALID, "started_at": "bad"}], None, id="bad-started-at"),
    pytest.param([{**_VALID, "completed_at": "2026-13-01T00:00:00Z"}], None, id="impossible-date"),
    pytest.param([{**_VALID, "started_at": "2026-11-01T00:00:00"}], None, id="naive-timestamp"),
    pytest.param([{**_VALID, "started_at": "2026-11-01"}], None, id="date-only"),
    pytest.param([_VALID, {**_row("plain", "nonsense", "2026-11-01T00:00:00Z", "2026-11-01T00:00:05Z")}],
                 None, id="unrelated-row-bad-conclusion"),
])
def test_malformed_jobs_response_stops_and_writes_nothing(
    checkout: Path, tmp_path: Path, capsys, rows: list[Any], total: Any
) -> None:
    """One valid matching row never makes a sample out of a response with an unusable part."""
    gh = FakeGh([(30, 1)], {30: rows})
    if total is not None:
        gh.total[30] = total
    out = tmp_path / "h.json"
    assert _fetch(checkout, out, gh) == 3
    assert "history unreadable" in capsys.readouterr().out
    assert not out.exists()


def test_non_json_api_output_stops(checkout: Path, tmp_path: Path) -> None:
    assert _fetch(checkout, tmp_path / "h.json", lambda args: "<html>") == 3


def test_out_inside_the_checkout_is_refused(checkout: Path) -> None:
    out = checkout / ".gaia" / "steward" / "h.json"
    assert _fetch(checkout, out, _renamed_gh()) == 2
    assert not out.exists()


def test_missing_checkout_root_is_refused(tmp_path: Path) -> None:
    with pytest.raises(wh.HistoryRefused, match="checkout root"):
        wh.check_out_path(tmp_path / "out.json", None)
    non_git = tmp_path / "non_git"
    (non_git / ".github" / "workflows").mkdir(parents=True)
    (non_git / WF).write_text(WORKFLOW, encoding="utf-8")
    out = tmp_path / "outside" / "h.json"
    args = build_parser().parse_args(["fetch", "--workflow", WF, "--job", "backfill", "--out", str(out)])
    assert wh.fetch_main(args, cwd=non_git, gh=_renamed_gh()) == 2
    assert not out.exists()
    assert not out.parent.exists()


def test_symlink_outside_checkout_resolving_inside_checkout_is_refused(checkout: Path, tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    file_link = outside / "file_link.json"
    file_link.symlink_to(checkout / "inside.json")
    assert _fetch(checkout, file_link, _renamed_gh()) == 2
    assert not (checkout / "inside.json").exists()

    dir_link = outside / "dir_link"
    dir_link.symlink_to(checkout)
    nested_out = dir_link / "sub" / "h.json"
    assert _fetch(checkout, nested_out, _renamed_gh()) == 2
    assert not (checkout / "sub").exists()


@pytest.mark.parametrize("workflow", [".github/workflows/x.lock.yml", ".github/workflows/shared/x.yml", "ci.yml"])
def test_only_direct_child_hand_written_workflows_are_fetched(checkout: Path, tmp_path: Path, workflow: str) -> None:
    args = build_parser().parse_args(["fetch", "--workflow", workflow, "--job", "a", "--out", str(tmp_path / "h.json")])
    assert wh.fetch_main(args, cwd=checkout, gh=_renamed_gh()) == 2


# --- verifier recompute parity --------------------------------------------------------


def test_pinned_refetch_is_byte_identical_and_proves_the_latest_sample(checkout: Path, tmp_path: Path, capsys) -> None:
    built = tmp_path / "build" / "backfill.json"
    assert _fetch(checkout, built, _renamed_gh()) == 0
    printed = _lines(capsys.readouterr().out)
    same = _renamed_gh()
    same.runs.reverse()  # API order never matters
    verified = tmp_path / "verify" / "backfill.json"
    code = _fetch(checkout, verified, same, "--run-ids", printed["run-ids"], "--expect-sha256", printed["sha256"])
    assert code == 0, capsys.readouterr().out
    assert verified.read_bytes() == built.read_bytes()
    # r2397 P1-2: the pins are checked against an independent latest-sample run list.
    assert sum(1 for call in same.calls if call[0] == "run") == 1


def test_pinned_refetch_reuses_the_run_list_head_shas(checkout: Path, tmp_path: Path, capsys) -> None:
    """Steward F3: the verifier's run list already carries headSha; no per-run lookup."""
    gh = _many(120)
    pins = gh.runs[:wh.RUN_SAMPLE]
    assert _fetch(checkout, tmp_path / "a.json", gh, "--run-ids", _pins(pins)) == 0, capsys.readouterr().out
    perRun = [call for call in gh.calls
              if call[0] == "api" and "/attempts/" not in call[1] and "/contents/" not in call[1]]
    assert perRun == []
    assert sum(1 for call in gh.calls if call[0] == "run") == 1
    # A build without the verified shas still looks each pinned run up, as before.
    direct = _many(3)
    wh.build_document(WF, WORKFLOW, "backfill", pins=direct.runs, gh=direct)
    assert sum(1 for call in direct.calls if call[0] == "api" and call[1].endswith(("/runs/1000", "/runs/999", "/runs/998"))) == 3


def test_a_newer_run_after_the_build_stops_the_recompute(checkout: Path, tmp_path: Path, capsys) -> None:
    """The pinned sample is no longer the latest one: stop and resample, never accept a stale set."""
    assert _fetch(checkout, tmp_path / "b.json", _renamed_gh()) == 0
    printed = _lines(capsys.readouterr().out)
    later = _renamed_gh()
    later.runs.insert(0, (40, 1))
    later.jobs[40] = [_row(CURRENT, "success", "2026-11-07T00:00:00Z", "2026-11-07T02:00:00Z")]
    out = tmp_path / "v.json"
    assert _fetch(checkout, out, later, "--run-ids", printed["run-ids"], "--expect-sha256", printed["sha256"]) == 4
    assert "MISMATCH" in capsys.readouterr().out
    assert not out.exists()


def _many(count: int) -> FakeGh:
    runs = [(1000 - i, 1) for i in range(count)]  # newest first
    return FakeGh(runs, {r: [_row(CURRENT, "success", "2026-11-01T00:00:00Z", "2026-11-01T00:00:40Z")] for r, _ in runs})


def _pins(runs) -> str:
    return ",".join(f"{r}:{a}" for r, a in runs)


@pytest.mark.parametrize("case", [
    "skip-one", "older-block", "skipped-run", "short-sample", "rerun-attempt", "foreign-run",
])
def test_pinned_runs_must_be_the_latest_sample(checkout: Path, tmp_path: Path, capsys, case: str) -> None:
    """r2397 P1-2: a builder-chosen run set never passes as the latest completed sample."""
    gh = _many(120)
    latest = gh.runs[:wh.RUN_SAMPLE]
    if case == "skip-one":
        pins = gh.runs[0:1] + gh.runs[2:wh.RUN_SAMPLE + 1]
    elif case == "older-block":
        pins = gh.runs[5:5 + wh.RUN_SAMPLE]
    elif case == "skipped-run":
        pins = latest[:-1] + [gh.runs[wh.RUN_SAMPLE]]
    elif case == "short-sample":
        pins = latest[:5]
    elif case == "rerun-attempt":
        pins = latest
        gh.runs[3] = (gh.runs[3][0], 2)
    else:
        pins = latest[:-1] + [(7, 1)]
    out = tmp_path / "v.json"
    assert _fetch(checkout, out, gh, "--run-ids", _pins(pins)) == 4
    assert "MISMATCH" in capsys.readouterr().out
    assert not out.exists()


def test_the_exact_latest_sample_and_a_short_history_pass(checkout: Path, tmp_path: Path) -> None:
    gh = _many(120)
    assert _fetch(checkout, tmp_path / "a.json", gh, "--run-ids", _pins(reversed(gh.runs[:wh.RUN_SAMPLE]))) == 0
    few = _many(7)
    assert _fetch(checkout, tmp_path / "b.json", few, "--run-ids", _pins(few.runs)) == 0


def test_changed_rows_fail_the_recompute(checkout: Path, tmp_path: Path, capsys) -> None:
    assert _fetch(checkout, tmp_path / "b.json", _renamed_gh()) == 0
    printed = _lines(capsys.readouterr().out)
    tampered = _renamed_gh()
    tampered.jobs[30][0]["completed_at"] = "2026-11-01T03:00:00Z"
    code = _fetch(checkout, tmp_path / "v.json", tampered, "--run-ids", printed["run-ids"], "--expect-sha256", printed["sha256"])
    assert code == 4
    assert "MISMATCH" in capsys.readouterr().out


def _packet(*, with_fetch: bool = True) -> DispatchPacket:
    rule = StewardPolicy.load(REPO_ROOT).dispatch_rules[RULE]
    commands = tuple(c for c in rule.allowed_commands if with_fetch or "workflowproof fetch" not in c)
    return DispatchPacket.create(
        debt={"id": "debt:workflow_hygiene:x", "kind": "workflow_hygiene", "subject": {"type": "workflow", "id": WF}},
        evidence={"observedState": {"findings": [{"rule": "missing-timeout", "detail": "job backfill has no timeout-minutes"}]},
                  "subject": {"type": "workflow", "id": WF}},
        authority=AuthorityClass.B, rule=rule.id, routine=rule.routine, objective=rule.objective,
        allowed_paths=rule.allowed_paths, allowed_commands=commands, forbidden_paths=rule.forbidden_paths,
        stop_conditions=rule.stop_conditions, proof=rule.proof,
        budget=RoutingBudget(model_calls=0, max_tokens=0, max_minutes=0), capability=rule.capability,
    )


def _builder_transcript(checkout: Path, out: Path, capsys) -> str:
    fetch_cmd = f"python -m gaia_cli.steward.workflowproof fetch --workflow {WF} --job backfill --out {out}"
    assert _fetch(checkout, out, _renamed_gh()) == 0
    fetch_out = capsys.readouterr().out
    history_cmd = f"python -m gaia_cli.steward.workflowproof history --history {out}"
    assert proof_main(shlex.split(history_cmd)[3:]) == 0
    history_out = capsys.readouterr().out
    entries = [{"contractIndex": i, "command": f"proof item {i}", "exitCode": 0, "output": "ok"} for i in (1, 3, 4, 5)]
    entries += [
        {"contractIndex": 2, "command": fetch_cmd, "exitCode": 0, "output": fetch_out},
        {"contractIndex": 2, "command": history_cmd, "exitCode": 0, "output": history_out},
    ]
    return json.dumps({"schemaVersion": PROOF_TRANSCRIPT_SCHEMA, "entries": entries})


DIFF = (
    f"diff --git a/{WF} b/{WF}\n--- a/{WF}\n+++ b/{WF}\n@@ -6,2 +6,3 @@\n"
    "     runs-on: ubuntu-latest\n+    timeout-minutes: 5\n     steps:\n"
)


def _evaluate(packet: DispatchPacket, text: str):
    return evaluate(
        packet=packet,
        change_set=parse_unified_diff(DIFF),
        transcript=parse_proof_transcript(text, proof_contract_length=len(packet.proof)),
        debt_source="ci-workflow", sensor_sources=["ci-workflow"], baseline_open_debt=[], current_open_debt=[],
        authority_still_class_b=True,
        workflow_baseline={WF: WORKFLOW},
        history_check=workflow_history_check(packet, text),
    )


class _Pending:
    decided = False

    def __init__(self, recompute=()):
        self.recompute = tuple(recompute)


def test_verifier_recompute_reproduces_the_builders_bytes_and_value(checkout: Path, tmp_path: Path, capsys, monkeypatch) -> None:
    built = tmp_path / "build" / "backfill.json"
    text = _builder_transcript(checkout, built, capsys)
    builder_value = json.loads(text)["entries"][-1]["output"].strip().splitlines()[-1]
    packet = _packet()
    verdict = _evaluate(packet, text)
    assert verdict.verdict == "pending", verdict.reasons
    commands = list(verdict.recompute)
    assert len(commands) == 2
    assert "--run-ids 10:1,20:2,30:1" in commands[0] and "--expect-sha256 " in commands[0]
    assert f"/{packet.dispatch_id}/verify/backfill.json" in commands[0]
    assert commands[1].startswith("python -m gaia_cli.steward.workflowproof history --history ")
    assert verdict.to_dict()["recompute"] == commands  # recorded with the machine verdict
    # Run them as the verifier would, with the shell's TMPDIR expansion done here.
    monkeypatch.setenv("TMPDIR", str(tmp_path / "vt"))
    expanded = [c.replace("${TMPDIR:-/tmp}", str(tmp_path / "vt")) for c in commands]
    later = _renamed_gh()
    args = build_parser().parse_args(shlex.split(expanded[0])[3:])
    assert wh.fetch_main(args, cwd=checkout, gh=later) == 0
    assert "recompute: byte-identical" in capsys.readouterr().out
    verified = Path(args.out)
    assert verified.read_bytes() == built.read_bytes()
    assert proof_main(shlex.split(expanded[1])[3:]) == 0
    assert capsys.readouterr().out.strip().splitlines()[-1] == builder_value


def test_verifier_prompt_lists_the_recompute_from_the_verdict(checkout: Path, tmp_path: Path, capsys) -> None:
    text = _builder_transcript(checkout, tmp_path / "b.json", capsys)
    packet = _packet()
    verdict = _evaluate(packet, text)
    prompt = render_verifier_prompt(packet, verdict, prompt_guide="g", diff_text="", proof_outputs={})
    assert "## Recompute the inputs yourself (required)" in prompt
    assert verdict.recompute[0] in prompt


def test_the_prompt_refuses_a_fetch_era_verdict_without_recompute() -> None:
    with pytest.raises(ValueError, match="no recompute commands"):
        render_verifier_prompt(_packet(), _Pending(), prompt_guide="g", diff_text="", proof_outputs={})
    old = _packet(with_fetch=False)
    assert "Recompute the inputs" not in render_verifier_prompt(old, _Pending(), prompt_guide="g", diff_text="", proof_outputs={})


# --- mechanical provenance check ------------------------------------------------------


def test_a_fetched_history_satisfies_the_provenance_check(checkout: Path, tmp_path: Path, capsys) -> None:
    text = _builder_transcript(checkout, tmp_path / "b.json", capsys)
    problems, commands = workflow_history_check(_packet(), text)
    assert problems == [] and len(commands) == 2


def _mutated(text: str, change) -> str:
    data = json.loads(text)
    change(data["entries"])
    return json.dumps(data)


def _drop_line(prefix):
    def change(entries):
        entries[-2]["output"] = "\n".join(l for l in entries[-2]["output"].splitlines() if not l.startswith(prefix))
    return change


@pytest.mark.parametrize(
    "change, why",
    [
        (lambda e: e.pop(-2), "no successful workflowproof fetch entry"),
        (lambda e: e[-1].update(command=e[-1]["command"].replace("--history ", "--history /tmp/hand-made-")),
         "was not produced by a workflowproof fetch entry"),
        (lambda e: e.pop(-1), "no history or no-history entry reads"),
        (lambda e: e[-2].update(output="ok"), "lacks exactly one"),
        (lambda e: e[-2].update(command=e[-2]["command"].replace(WF, ".github/workflows/other.yml")), "not the command's"),
        # Review r2397 P1-a: every metadata field is required; none may be omitted.
        (_drop_line("workflow: "), "lacks exactly one workflow"),
        (_drop_line("job-key: "), "lacks exactly one job-key"),
        (_drop_line("sha256: "), "lacks exactly one sha256"),
        (_drop_line("run-ids: "), "lacks exactly one run-ids"),
        (lambda e: e[-2].update(output=e[-2]["output"] + "sha256: " + "b" * 64 + "\n"), "lacks exactly one sha256"),
        (lambda e: e.insert(-1, dict(e[-2])), "2 fetch entries; exactly one is allowed"),
        # Review r2397 note 3: labels are counted before values are validated.
        (lambda e: e[-2].update(output=e[-2]["output"] + "sha256: " + "B" * 64 + "\n"), "lacks exactly one sha256"),
        (lambda e: e[-2].update(output=e[-2]["output"] + "sha256: " + "b" * 63 + "\n"), "lacks exactly one sha256"),
        (lambda e: e[-2].update(output=e[-2]["output"] + "run-ids: invalid\n"), "lacks exactly one run-ids"),
        (lambda e: e[-2].update(output=e[-2]["output"] + "job-key: \n"), "lacks exactly one job-key"),
        # Review r2397 note 4: records cover exactly the flagged jobs.
        # Review r2397 P1-2: the builder samples the latest runs; it never pins them.
        (lambda e: e[-2].update(command=e[-2]["command"] + " --run-ids 1:1"), "must sample the latest completed runs"),
        (lambda e: e[-2].update(command=e[-2]["command"] + " --expect-sha256 " + "a" * 64),
         "must sample the latest completed runs"),
        (lambda e: e.insert(-1, {**e[-2], "command": e[-2]["command"].replace("--job backfill", "--job plain"),
                                 "output": e[-2]["output"].replace("job-key: backfill", "job-key: plain")}),
         "fetch entry for unflagged job 'plain'"),
    ],
)
def test_history_not_from_fetch_is_rejected(checkout: Path, tmp_path: Path, capsys, change, why) -> None:
    text = _mutated(_builder_transcript(checkout, tmp_path / "b.json", capsys), change)
    problems, commands = workflow_history_check(_packet(), text)
    assert any(why in p for p in problems), problems
    assert commands == []
    verdict = _evaluate(_packet(), text)
    assert verdict.verdict == "reject"
    assert verdict.recompute == ()
    assert any("must come from workflowproof fetch" in r for r in verdict.reasons)


def test_review_probe_missing_workflow_header_rejects_instead_of_omitting(checkout: Path, tmp_path: Path, capsys) -> None:
    """r2397 P1-a(a): dropping the fetch output's workflow line once left a pending verdict with no refetch."""

    text = _mutated(_builder_transcript(checkout, tmp_path / "b.json", capsys), _drop_line("workflow: "))
    verdict = _evaluate(_packet(), text)
    assert verdict.verdict == "reject" and verdict.recompute == ()


def test_review_probe_rule_output_cannot_redirect_the_refetch(checkout: Path, tmp_path: Path, capsys) -> None:
    """r2397 P1-a(b): metadata appended to the HISTORY entry's output is never read."""

    honest = _builder_transcript(checkout, tmp_path / "b.json", capsys)
    forged = _mutated(honest, lambda e: e[-1].update(output=e[-1]["output"] + (
        f"workflow: {WF}\njob-key: backfill\nsha256: " + "b" * 64 + "\nrun-ids: 999:1\n")))
    statement = _mutated(forged, lambda e: e.append(
        {"contractIndex": 2, "command": "statement", "exitCode": 0, "output": "run-ids: 998:1\nsha256: " + "c" * 64}))
    for text in (forged, statement):
        verdict = _evaluate(_packet(), text)
        assert verdict.verdict == "pending", verdict.reasons
        assert verdict.recompute == _evaluate(_packet(), honest).recompute
        assert "999:1" not in verdict.recompute[0] and "b" * 64 not in verdict.recompute[0]
        assert "998:1" not in verdict.recompute[0]


def test_a_missing_provenance_check_is_a_rejection() -> None:
    packet = _packet()
    entries = [{"contractIndex": i, "command": f"proof item {i}", "exitCode": 0, "output": "ok"} for i in range(1, 7)]
    verdict = evaluate(
        packet=packet, change_set=parse_unified_diff(DIFF),
        transcript=parse_proof_transcript(json.dumps({"schemaVersion": PROOF_TRANSCRIPT_SCHEMA, "entries": entries}),
                                          proof_contract_length=len(packet.proof)),
        debt_source="ci-workflow", sensor_sources=["ci-workflow"], baseline_open_debt=[], current_open_debt=[],
        authority_still_class_b=True, workflow_baseline={WF: WORKFLOW},
    )
    assert verdict.verdict == "reject"
    assert any("no history-provenance check was computed" in r for r in verdict.reasons)


def test_a_packet_dispatched_before_fetch_keeps_its_envelope() -> None:
    old = _packet(with_fetch=False)
    assert workflow_history_check(old, "{}") is None


def test_shared_out_across_flagged_jobs_is_rejected(checkout: Path, tmp_path: Path, capsys) -> None:
    rule = StewardPolicy.load(REPO_ROOT).dispatch_rules[RULE]
    packet = DispatchPacket.create(
        debt={"id": "debt:workflow_hygiene:x", "kind": "workflow_hygiene", "subject": {"type": "workflow", "id": WF}},
        evidence={"observedState": {"findings": [
            {"rule": "missing-timeout", "detail": "job backfill has no timeout-minutes"},
            {"rule": "missing-timeout", "detail": "job plain has no timeout-minutes"},
        ]}, "subject": {"type": "workflow", "id": WF}},
        authority=AuthorityClass.B, rule=rule.id, routine=rule.routine, objective=rule.objective,
        allowed_paths=rule.allowed_paths, allowed_commands=rule.allowed_commands, forbidden_paths=rule.forbidden_paths,
        stop_conditions=rule.stop_conditions, proof=rule.proof,
        budget=RoutingBudget(model_calls=0, max_tokens=0, max_minutes=0), capability=rule.capability,
    )
    shared = tmp_path / "shared.json"
    other = tmp_path / "plain.json"
    assert _fetch(checkout, shared, _renamed_gh(), job="backfill") == 0
    fetch_backfill_out = capsys.readouterr().out
    assert _fetch(checkout, other, _renamed_gh(), job="plain") == 0
    fetch_plain_out = capsys.readouterr().out
    assert proof_main(["history", "--history", str(shared)]) == 0
    hist_shared_out = capsys.readouterr().out
    assert proof_main(["history", "--history", str(other)]) == 0
    hist_other_out = capsys.readouterr().out

    base_entries = [{"contractIndex": i, "command": f"proof item {i}", "exitCode": 0, "output": "ok"} for i in (1, 3, 4, 5)]
    distinct_text = json.dumps({"schemaVersion": PROOF_TRANSCRIPT_SCHEMA, "entries": [
        *base_entries,
        {"contractIndex": 2, "command": f"python -m gaia_cli.steward.workflowproof fetch --workflow {WF} --job backfill --out {shared}", "exitCode": 0, "output": fetch_backfill_out},
        {"contractIndex": 2, "command": f"python -m gaia_cli.steward.workflowproof fetch --workflow {WF} --job plain --out {other}", "exitCode": 0, "output": fetch_plain_out},
        {"contractIndex": 2, "command": f"python -m gaia_cli.steward.workflowproof history --history {shared}", "exitCode": 0, "output": hist_shared_out},
        {"contractIndex": 2, "command": f"python -m gaia_cli.steward.workflowproof history --history {other}", "exitCode": 0, "output": hist_other_out},
    ]})
    problems, commands = workflow_history_check(packet, distinct_text)
    assert problems == [] and len(commands) == 4

    shared_fetch_plain = {"contractIndex": 2, "command": f"python -m gaia_cli.steward.workflowproof fetch --workflow {WF} --job plain --out {shared}", "exitCode": 0, "output": fetch_plain_out}
    shared_hist = {"contractIndex": 2, "command": f"python -m gaia_cli.steward.workflowproof history --history {shared}", "exitCode": 0, "output": hist_shared_out}
    for hist_entries in ([shared_hist], [shared_hist, dict(shared_hist)]):
        text = json.dumps({"schemaVersion": PROOF_TRANSCRIPT_SCHEMA, "entries": [
            *base_entries,
            {"contractIndex": 2, "command": f"python -m gaia_cli.steward.workflowproof fetch --workflow {WF} --job backfill --out {shared}", "exitCode": 0, "output": fetch_backfill_out},
            shared_fetch_plain,
            *hist_entries,
        ]})
        problems, commands = workflow_history_check(packet, text)
        assert any("duplicate --out" in p for p in problems), problems
        assert commands == []
        verdict = _evaluate(packet, text)
        assert verdict.verdict == "reject"
        assert verdict.recompute == ()


# --- review r2397 P1-b: canonical bytes -----------------------------------------------


def test_review_probe_reordered_api_rows_hash_identically(checkout: Path, tmp_path: Path, capsys) -> None:
    matrix_wf = "jobs:\n  backfill:\n    strategy:\n      matrix:\n        os: [linux, macos]\n"
    (checkout / WF).write_text(matrix_wf, encoding="utf-8")
    rows = [_row("backfill (linux)", "success", "2026-11-01T00:00:00Z", "2026-11-01T00:00:40Z"),
            _row("backfill (macos)", "success", "2026-11-01T00:00:00Z", "2026-11-01T00:01:00Z")]
    assert _fetch(checkout, tmp_path / "a.json", FakeGh([(30, 1), (20, 1)], {30: rows, 20: rows}, default_workflow=matrix_wf)) == 0
    first = _lines(capsys.readouterr().out)
    reordered = FakeGh([(20, 1), (30, 1)], {30: list(reversed(rows)), 20: list(reversed(rows))}, default_workflow=matrix_wf)
    code = _fetch(checkout, tmp_path / "b.json", reordered, "--run-ids", "20:1,30:1", "--expect-sha256", first["sha256"])
    assert code == 0, capsys.readouterr().out
    assert (tmp_path / "a.json").read_bytes() == (tmp_path / "b.json").read_bytes()
    unpinned = FakeGh([(20, 1), (30, 1)], {30: list(reversed(rows)), 20: rows}, default_workflow=matrix_wf)
    assert _fetch(checkout, tmp_path / "c.json", unpinned) == 0
    assert _lines(capsys.readouterr().out)["sha256"] == first["sha256"]


# --- the packet itself ----------------------------------------------------------------


def test_a_freshly_rendered_packet_grants_fetch_and_names_the_location() -> None:
    packet = _packet()
    prompt = render_tree_keeper_prompt(packet, prompt_guide="founder/steward/routines/workflow-timeout.md")
    assert "python -m gaia_cli.steward.workflowproof fetch --workflow <workflow-file> --job <job-key> --out <history-dir>/<job-key>.json" in prompt
    assert "--history <history-dir>/<job-key>.json" in prompt
    assert "${TMPDIR:-/tmp}/gaia-steward-history/<dispatch-id>/build, outside the repository checkout" in prompt
    # The write envelope is unchanged: still exactly the direct-child workflow files.
    assert packet.allowed_paths == (".github/workflows/*.yml",)
    assert ".gaia/steward/**" in packet.forbidden_paths


def test_the_route_decision_records_independent_acceptance() -> None:
    """R4 route decision moved to decided/approved only after cited independent Terra review."""
    from gaia_cli.steward.desk import _check_record, _records_to_desk

    name = "steward-workflow-timeout-history-fetch-2283"
    record = json.loads((REPO_ROOT / "founder/steward/decisions" / f"{name}.json").read_text(encoding="utf-8"))
    record["_source"] = f"founder/steward/decisions/{name}.json"
    assert _check_record(record) is None
    assert record["status"] == "decided" and record["resolution"] == "approved"
    assert any("Independent acceptance" in item for item in record["evidence"])
    awaiting: list[Any] = []
    pending, invalid = _records_to_desk([record], awaiting)
    assert pending == [] and awaiting == [] and invalid == []


def test_the_route_decision_quotes_ruling_4_verbatim() -> None:
    """r2397 P1-3: claimed standing authority is quoted from the ruling file, not paraphrased."""
    name = "steward-workflow-timeout-history-fetch-2283"
    record = json.loads((REPO_ROOT / "founder/steward/decisions" / f"{name}.json").read_text(encoding="utf-8"))
    rulings = (REPO_ROOT / "founder/reports/steward-campaign-2026-11-05/FOUNDER_RULINGS_2026-11-08.md").read_text(
        encoding="utf-8")
    quoted = record["evidence"][0].split("\n", 1)[1]
    assert quoted.startswith("## Ruling 4: Standing Class B repair-route authority")
    assert quoted in rulings
    assert ("**Standing authorization:** Routine, demonstrably safe Class B routes may be activated after "
            "independent acceptance without requesting another founder ruling for each category.") in quoted


# --- r2397: no non-zero exit creates, replaces or truncates anything -----------------


def _snapshot(directory: Path) -> dict[str, bytes]:
    return {str(p.relative_to(directory)): p.read_bytes() for p in sorted(directory.rglob("*")) if p.is_file()} \
        if directory.exists() else {}


@pytest.mark.parametrize("existing", [False, True])
def test_a_byte_mismatch_writes_nothing(checkout: Path, tmp_path: Path, capsys, existing: bool) -> None:
    assert _fetch(checkout, tmp_path / "b.json", _renamed_gh()) == 0
    printed = _lines(capsys.readouterr().out)
    tampered = _renamed_gh()
    tampered.jobs[30][0]["completed_at"] = "2026-11-01T03:00:00Z"
    verify_dir = tmp_path / "verify"
    out = verify_dir / "backfill.json"
    if existing:
        verify_dir.mkdir()
        out.write_bytes(b"earlier verifier file\n")
    before = _snapshot(verify_dir)
    code = _fetch(checkout, out, tampered, "--run-ids", printed["run-ids"], "--expect-sha256", printed["sha256"])
    assert code == 4
    assert "nothing written" in capsys.readouterr().out
    assert _snapshot(verify_dir) == before  # not created, not replaced, no temp file left
    assert verify_dir.exists() is existing


def _sample_mismatch(checkout: Path, out: Path) -> int:
    gh = _renamed_gh()
    gh.runs[0] = (gh.runs[0][0], 2)
    return _fetch(checkout, out, gh, "--run-ids", "10:1,20:2,30:1")


@pytest.mark.parametrize("case, code", [
    ("refused-workflow", 2), ("unreadable", 3), ("malformed", 3), ("sample-mismatch", 4), ("unwritable", 2),
])
@pytest.mark.parametrize("existing", [False, True])
def test_every_non_zero_fetch_exit_writes_nothing(
    checkout: Path, tmp_path: Path, monkeypatch, case: str, code: int, existing: bool
) -> None:
    target_dir = tmp_path / "hist"
    out = target_dir / "backfill.json"
    if existing:
        target_dir.mkdir()
        out.write_bytes(b"earlier file\n")
    before = _snapshot(target_dir)
    if case == "refused-workflow":
        args = build_parser().parse_args(["fetch", "--workflow", ".github/workflows/missing.yml", "--job", "x",
                                          "--out", str(out)])
        result = wh.fetch_main(args, cwd=checkout, gh=_renamed_gh())
    elif case == "unreadable":
        result = _fetch(checkout, out, FakeGh([], {}))
    elif case == "malformed":
        result = _fetch(checkout, out, FakeGh([(30, 1)], {30: [{**_VALID, "conclusion": "nonsense"}]}))
    elif case == "sample-mismatch":
        result = _sample_mismatch(checkout, out)
    else:
        def failing_replace(src, dst):
            raise OSError("disk full")
        monkeypatch.setattr(wh.os, "replace", failing_replace)
        result = _fetch(checkout, out, _renamed_gh())
    assert result == code
    assert _snapshot(target_dir) == before
    if not existing and case != "unwritable":
        assert not target_dir.exists()


def test_a_successful_fetch_replaces_atomically(checkout: Path, tmp_path: Path) -> None:
    out = tmp_path / "hist" / "backfill.json"
    out.parent.mkdir()
    out.write_bytes(b"old\n")
    assert _fetch(checkout, out, _renamed_gh()) == 0
    assert json.loads(out.read_text(encoding="utf-8"))["schemaVersion"] == wh.SCHEMA
    assert [p.name for p in out.parent.iterdir()] == ["backfill.json"]


# --- Finding 1 & Finding 2 regressions ------------------------------------------------


def test_symlink_alias_out_is_refused_by_fetch_and_provenance(checkout: Path, tmp_path: Path, capsys) -> None:
    target = tmp_path / "real.json"
    alias = tmp_path / "alias.json"
    alias.symlink_to(target)

    with pytest.raises(wh.HistoryRefused, match="symlink"):
        wh.check_out_path(alias, checkout)
    assert _fetch(checkout, alias, _renamed_gh(), job="plain") == 2
    assert "symlink" in capsys.readouterr().out
    assert not target.exists()

    rule = StewardPolicy.load(REPO_ROOT).dispatch_rules[RULE]
    packet = DispatchPacket.create(
        debt={"id": "debt:workflow_hygiene:x", "kind": "workflow_hygiene", "subject": {"type": "workflow", "id": WF}},
        evidence={"observedState": {"findings": [
            {"rule": "missing-timeout", "detail": "job backfill has no timeout-minutes"},
            {"rule": "missing-timeout", "detail": "job plain has no timeout-minutes"},
        ]}, "subject": {"type": "workflow", "id": WF}},
        authority=AuthorityClass.B, rule=rule.id, routine=rule.routine, objective=rule.objective,
        allowed_paths=rule.allowed_paths, allowed_commands=rule.allowed_commands, forbidden_paths=rule.forbidden_paths,
        stop_conditions=rule.stop_conditions, proof=rule.proof,
        budget=RoutingBudget(model_calls=0, max_tokens=0, max_minutes=0), capability=rule.capability,
    )
    other = tmp_path / "plain.json"
    assert _fetch(checkout, target, _renamed_gh(), job="backfill") == 0
    fetch_backfill_out = capsys.readouterr().out
    assert _fetch(checkout, other, _renamed_gh(), job="plain") == 0
    fetch_plain_out = capsys.readouterr().out
    assert proof_main(["history", "--history", str(target)]) == 0
    hist_target_out = capsys.readouterr().out
    assert proof_main(["history", "--history", str(other)]) == 0
    hist_other_out = capsys.readouterr().out

    base_entries = [{"contractIndex": i, "command": f"proof item {i}", "exitCode": 0, "output": "ok"} for i in (1, 3, 4, 5)]
    alias_fetch_text = json.dumps({"schemaVersion": PROOF_TRANSCRIPT_SCHEMA, "entries": [
        *base_entries,
        {"contractIndex": 2, "command": f"python -m gaia_cli.steward.workflowproof fetch --workflow {WF} --job backfill --out {target}", "exitCode": 0, "output": fetch_backfill_out},
        {"contractIndex": 2, "command": f"python -m gaia_cli.steward.workflowproof fetch --workflow {WF} --job plain --out {alias}", "exitCode": 0, "output": fetch_plain_out},
        {"contractIndex": 2, "command": f"python -m gaia_cli.steward.workflowproof history --history {target}", "exitCode": 0, "output": hist_target_out},
        {"contractIndex": 2, "command": f"python -m gaia_cli.steward.workflowproof history --history {alias}", "exitCode": 0, "output": hist_other_out},
    ]})
    problems, commands = workflow_history_check(packet, alias_fetch_text)
    assert any("duplicate --out" in p and "alias" in p for p in problems), problems
    assert commands == []
    verdict = _evaluate(packet, alias_fetch_text)
    assert verdict.verdict == "reject"
    assert verdict.recompute == ()

    alias_history_text = json.dumps({"schemaVersion": PROOF_TRANSCRIPT_SCHEMA, "entries": [
        *base_entries,
        {"contractIndex": 2, "command": f"python -m gaia_cli.steward.workflowproof fetch --workflow {WF} --job backfill --out {target}", "exitCode": 0, "output": fetch_backfill_out},
        {"contractIndex": 2, "command": f"python -m gaia_cli.steward.workflowproof fetch --workflow {WF} --job plain --out {other}", "exitCode": 0, "output": fetch_plain_out},
        {"contractIndex": 2, "command": f"python -m gaia_cli.steward.workflowproof history --history {alias}", "exitCode": 0, "output": hist_target_out},
        {"contractIndex": 2, "command": f"python -m gaia_cli.steward.workflowproof history --history {other}", "exitCode": 0, "output": hist_other_out},
    ]})
    problems, commands = workflow_history_check(packet, alias_history_text)
    assert any("was not produced by a workflowproof fetch entry" in p for p in problems), problems
    assert commands == []
    assert _evaluate(packet, alias_history_text).verdict == "reject"


@pytest.mark.parametrize("backfill_present_at_old", [True, False])
def test_historical_reassigned_display_name_is_refused(
    checkout: Path, tmp_path: Path, capsys, backfill_present_at_old: bool
) -> None:
    old_wf = (
        "name: Backfill\non: workflow_dispatch\njobs:\n"
        f"  legacy_other:\n    name: {CURRENT}\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo old\n"
    )
    if backfill_present_at_old:
        old_wf += f"  backfill:\n    name: {OLD}\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo legacy\n"
    gh = FakeGh(
        [(30, 1), (10, 1)],
        {
            30: [_row(CURRENT, "success", "2026-11-01T00:00:00Z", "2026-11-01T00:00:40Z")],
            10: [_row(CURRENT, "success", "2026-09-01T00:00:00Z", "2026-09-01T00:30:00Z")],
        },
        run_shas={30: "sha_new", 10: "sha_old"},
        workflows={"sha_old": old_wf},
    )
    out = tmp_path / "hist" / "backfill.json"
    assert _fetch(checkout, out, gh) == 2
    printed = capsys.readouterr().out
    assert "run 10" in printed and "sha_old" in printed and "legacy_other" in printed
    assert not out.exists()
    assert _fetch(checkout, out, gh, "--run-ids", "10:1,30:1") == 2
    assert not out.exists()


@pytest.mark.parametrize("backfill_present_at_old", [True, False])
def test_historical_unattributed_row_is_refused(
    checkout: Path, tmp_path: Path, capsys, backfill_present_at_old: bool
) -> None:
    old_wf = "name: Backfill\non: workflow_dispatch\njobs:\n  plain:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo hi\n"
    if backfill_present_at_old:
        old_wf += f"  backfill:\n    name: {OLD}\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo old\n"
    gh = FakeGh(
        [(30, 1), (10, 1)],
        {
            30: [_row(CURRENT, "success", "2026-11-01T00:00:00Z", "2026-11-01T00:00:40Z")],
            10: [_row(CURRENT, "success", "2026-09-01T00:00:00Z", "2026-09-01T00:30:00Z")],
        },
        run_shas={30: "sha_new", 10: "sha_old"},
        workflows={"sha_old": old_wf},
    )
    out = tmp_path / "hist" / "backfill.json"
    assert _fetch(checkout, out, gh) == 2
    assert "sha_old" in capsys.readouterr().out
    assert not out.exists()


@pytest.mark.parametrize(
    "case",
    [
        "missing-head-sha",
        "empty-head-sha",
        "not-found-content",
        "non-json-content",
        "bad-base64-content",
        "malformed-yaml",
    ],
)
def test_missing_or_unreadable_historical_revision_fails_closed(
    checkout: Path, tmp_path: Path, capsys, case: str
) -> None:
    jobs = {
        30: [_row(CURRENT, "success", "2026-11-01T00:00:00Z", "2026-11-01T00:00:40Z")],
        10: [_row(CURRENT, "success", "2026-09-01T00:00:00Z", "2026-09-01T00:10:00Z")],
    }
    if case == "missing-head-sha":
        gh = FakeGh([(30, 1), (10, 1)], jobs, run_shas={30: "sha_new", 10: None})
    elif case == "empty-head-sha":
        gh = FakeGh([(30, 1), (10, 1)], jobs, run_shas={30: "sha_new", 10: ""})
    elif case == "not-found-content":
        gh = FakeGh([(30, 1), (10, 1)], jobs, run_shas={30: "sha_new", 10: "sha_old"},
                    raw_contents={"sha_old": json.dumps({"message": "Not Found", "status": "404"})})
    elif case == "non-json-content":
        gh = FakeGh([(30, 1), (10, 1)], jobs, run_shas={30: "sha_new", 10: "sha_old"},
                    raw_contents={"sha_old": "<html>502</html>"})
    elif case == "bad-base64-content":
        gh = FakeGh([(30, 1), (10, 1)], jobs, run_shas={30: "sha_new", 10: "sha_old"},
                    raw_contents={"sha_old": json.dumps({"type": "file", "encoding": "base64", "content": "!!!"})})
    else:
        gh = FakeGh([(30, 1), (10, 1)], jobs, run_shas={30: "sha_new", 10: "sha_old"},
                    workflows={"sha_old": "jobs: ["})
    out = tmp_path / "hist" / "backfill.json"
    assert _fetch(checkout, out, gh) == 3
    assert "history unreadable" in capsys.readouterr().out
    assert not out.exists()


@pytest.mark.parametrize(
    "sibling_block",
    [
        "  mystery:\n    name: Build ${{ github.ref }}\n    runs-on: ubuntu-latest\n",
        "  mystery:\n    strategy:\n      matrix: ${{ fromJSON(inputs.m) }}\n    runs-on: ubuntu-latest\n",
    ],
)
def test_historical_unresolvable_sibling_is_refused(
    checkout: Path, tmp_path: Path, capsys, sibling_block: str
) -> None:
    gh = FakeGh(
        [(30, 1), (10, 1)],
        {
            30: [_row(CURRENT, "success", "2026-11-01T00:00:00Z", "2026-11-01T00:00:40Z")],
            10: [_row(OLD, "success", "2026-09-01T00:00:00Z", "2026-09-01T00:10:00Z")],
        },
        run_shas={30: "sha_new", 10: "sha_old"},
        workflows={"sha_old": WORKFLOW.replace(CURRENT, OLD) + sibling_block},
    )
    out = tmp_path / "hist" / "backfill.json"
    assert _fetch(checkout, out, gh) == 2
    printed = capsys.readouterr().out
    assert "sha_old" in printed and "mystery" in printed
    assert not out.exists()


def test_historical_revision_check_caches_by_head_sha_and_accepts_raw_json(checkout: Path, tmp_path: Path) -> None:
    gh = FakeGh(
        [(30, 1), (20, 1), (10, 1)],
        {
            30: [_row(CURRENT, "success", "2026-11-01T00:00:00Z", "2026-11-01T00:00:40Z")],
            20: [_row(CURRENT, "success", "2026-10-01T00:00:00Z", "2026-10-01T00:00:50Z")],
            10: [_row(CURRENT, "success", "2026-09-01T00:00:00Z", "2026-09-01T00:01:00Z")],
        },
        run_shas={30: "sha_shared", 20: "sha_shared", 10: "sha_shared"},
        raw_contents={"sha_shared": json.dumps(WORKFLOW)},
    )
    out = tmp_path / "hist" / "backfill.json"
    assert _fetch(checkout, out, gh) == 0
    content_calls = [c for c in gh.calls if c[0] == "api" and "/contents/" in c[1]]
    assert len(content_calls) == 1


def test_current_reusable_workflow_sibling_is_refused(checkout: Path, tmp_path: Path, capsys) -> None:
    workflow_text = WORKFLOW + "  caller:\n    uses: ./.github/workflows/callee.yml\n"
    with pytest.raises(wh.HistoryRefused, match="caller") as exc_info:
        wh.resolve_job(workflow_text, "backfill")
    assert "reusable-workflow call" in str(exc_info.value)
    assert "caller / ..." in str(exc_info.value)

    (checkout / WF).write_text(workflow_text, encoding="utf-8")
    out = tmp_path / "hist" / "backfill.json"
    assert _fetch(checkout, out, _renamed_gh(), job="backfill") == 2
    printed = capsys.readouterr().out
    assert "refused:" in printed and "caller" in printed
    assert not out.exists()


def test_reusable_workflow_candidate_does_not_match_display_name_lookup() -> None:
    workflow_text = (
        "jobs:\n"
        "  caller:\n"
        "    name: Same\n"
        "    uses: ./.github/workflows/callee.yml\n"
        "  worker:\n"
        "    name: Same\n"
        "    runs-on: ubuntu-latest\n"
    )
    with pytest.raises(wh.HistoryRefused, match="reusable-workflow call"):
        wh.resolve_job(workflow_text, "Same")

    only_caller = "jobs:\n  caller:\n    name: Caller Display\n    uses: ./.github/workflows/callee.yml\n"
    with pytest.raises(wh.HistoryRefused, match="matches 0 job display names"):
        wh.resolve_job(only_caller, "Caller Display")


def test_historical_reusable_workflow_sibling_with_colliding_called_job_row_is_refused(
    checkout: Path, tmp_path: Path, capsys
) -> None:
    current_wf = (
        "name: Backfill\non: workflow_dispatch\njobs:\n"
        "  flagged:\n"
        "    name: caller / build\n"
        "    runs-on: ubuntu-latest\n"
        "    steps:\n"
        "      - run: echo current\n"
    )
    old_wf = (
        "name: Backfill\non: workflow_dispatch\njobs:\n"
        "  caller:\n"
        "    name: caller\n"
        "    uses: ./.github/workflows/callee.yml\n"
        "  flagged:\n"
        "    name: old-build\n"
        "    runs-on: ubuntu-latest\n"
        "    steps:\n"
        "      - run: echo old\n"
    )
    (checkout / WF).write_text(current_wf, encoding="utf-8")
    gh = FakeGh(
        [(30, 1), (10, 1)],
        {
            30: [_row("caller / build", "success", "2026-11-01T00:00:00Z", "2026-11-01T00:00:40Z")],
            10: [_row("caller / build", "success", "2026-09-01T00:00:00Z", "2026-09-01T00:30:00Z")],
        },
        run_shas={30: "sha_new", 10: "sha_old"},
        workflows={"sha_new": current_wf, "sha_old": old_wf},
    )
    out = tmp_path / "hist" / "flagged.json"
    assert _fetch(checkout, out, gh, job="flagged") == 2
    printed = capsys.readouterr().out
    assert "run 10" in printed and "sha_old" in printed and "caller" in printed and "reusable-workflow call" in printed
    assert not out.exists()
    assert _fetch(checkout, out, gh, "--run-ids", "10:1,30:1", job="flagged") == 2
    assert not out.exists()


# --- twin jobs that share a display name ---------------------------------------------
#
# The jobs API reports no YAML job key. A job that ran lists its step names, so a row
# is attributed only when those are exactly one twin's declared steps.

SHARED = "Handle events"
TWINS = f"""name: Close children
on: workflow_dispatch
jobs:
  close:
    name: {SHARED}
    runs-on: ubuntu-latest
    steps:
      - name: Checkout trusted main
        uses: actions/checkout@v4
      - name: Re-fire
        run: echo hi
  legacy-close:
    name: {SHARED}
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4
      - name: Re-fire
        run: echo hi
"""
NEW = ("Checkout trusted main", "Re-fire")
LEGACY = ("Checkout", "Re-fire")


def _ran(steps: tuple[str, ...], conclusion: str = "success", minute: int = 1) -> dict[str, Any]:
    names = ["Set up job", *steps, f"Post {steps[0]}", "Complete job"]
    numbers = [1, *range(2, 2 + len(steps)), 2 * len(steps) + 2, 2 * len(steps) + 3]
    return {
        "name": SHARED, "conclusion": conclusion,
        "started_at": "2026-11-01T00:00:00Z", "completed_at": f"2026-11-01T00:{minute:02d}:00Z",
        "steps": [{"name": n, "number": k} for n, k in zip(names, numbers)],
    }


def _idle(conclusion: str = "skipped", second: int = 0) -> dict[str, Any]:
    return {
        "name": SHARED, "conclusion": conclusion,
        "started_at": f"2026-11-01T00:00:{second:02d}Z", "completed_at": f"2026-11-01T00:00:{second:02d}Z",
        "steps": [],
    }


def _runTwins(checkout: Path, tmp_path: Path, jobs: dict[int, list], job: str = "close",
         workflow: str = TWINS, **extra: Any) -> tuple[int, Path]:
    (checkout / WF).write_text(workflow, encoding="utf-8")
    gh = FakeGh([(run, 1) for run in jobs], jobs, default_workflow=workflow, **extra)
    out = tmp_path / "hist" / f"{job}.json"
    return _fetch(checkout, out, gh, job=job), out


def _twinRows(out: Path) -> list[dict[str, Any]]:
    return json.loads(out.read_text(encoding="utf-8"))["jobs"]


@pytest.mark.parametrize(("job", "minute"), [("close", 2), ("legacy-close", 7)])
def test_each_twin_gets_only_the_rows_its_steps_identify(checkout, tmp_path, job, minute, capsys) -> None:
    jobs = {
        30: [_ran(NEW, minute=2), _idle()],
        20: [_idle(), _ran(LEGACY, minute=7)],
    }
    code, out = _runTwins(checkout, tmp_path, jobs, job)
    assert code == 0, capsys.readouterr().out
    ran = [row for row in _twinRows(out) if row["conclusion"] == "success"]
    assert [row["completed_at"] for row in ran] == [f"2026-11-01T00:{minute:02d}:00Z"]
    # The other run's row is this job's by elimination: the twin is identified, one row is left.
    assert [row["conclusion"] for row in _twinRows(out)].count("skipped") == 1
    assert proof_main(["history", "--history", str(out)]) == 0


def test_a_run_where_both_twins_were_skipped_records_a_skip_without_choosing_a_row(checkout, tmp_path) -> None:
    code, out = _runTwins(checkout, tmp_path, {30: [_idle(second=5), _idle(second=9)]})
    assert code == 0
    [row] = _twinRows(out)
    assert (row["conclusion"], row["started_at"], row["completed_at"]) == ("skipped", None, None)


def test_row_order_does_not_change_the_document(checkout, tmp_path) -> None:
    first = _runTwins(checkout, tmp_path, {30: [_ran(NEW), _idle()], 20: [_idle(second=3), _idle(second=4)]})[1].read_bytes()
    again = _runTwins(checkout, tmp_path, {30: [_idle(), _ran(NEW)], 20: [_idle(second=4), _idle(second=3)]})[1].read_bytes()
    assert first == again


@pytest.mark.parametrize(
    "rows",
    [
        # steps that are neither twin's
        [_ran(("Checkout trusted main", "Something else")), _idle()],
        # a partial step list is not a match
        [_ran(("Checkout trusted main",)), _idle()],
        # two rows claim the same job
        [_ran(NEW), _ran(NEW, minute=3)],
        # no steps on either and one of them was not skipped
        [_idle("cancelled"), _idle()],
        # one unidentifiable row: it could be either job
        [_idle()],
        # more rows than jobs with that name
        [_ran(NEW), _idle(), _idle()],
    ],
    ids=["foreign-steps", "partial-steps", "same-twin-twice", "no-steps-cancelled", "lone-row", "extra-row"],
)
def test_uncertain_rows_are_refused_and_nothing_is_written(checkout, tmp_path, rows, capsys) -> None:
    code, out = _runTwins(checkout, tmp_path, {30: rows})
    assert code == 2
    printed = capsys.readouterr().out
    assert "run 30" in printed and "legacy-close" in printed
    assert not out.exists()


@pytest.mark.parametrize(
    "workflow",
    [
        TWINS.replace("      - name: Checkout\n", "      - name: Checkout trusted main\n"),
        TWINS.replace("      - name: Checkout\n        uses:", "      - uses:"),
        TWINS.replace("      - name: Checkout\n", "      - name: Checkout ${{ github.ref }}\n"),
        TWINS.replace("      - name: Checkout\n", "      - name: Post results\n"),
    ],
    ids=["identical-steps", "unnamed-step", "expression-step", "reserved-step-name"],
)
def test_twins_without_distinct_literal_steps_are_refused_with_the_remedy(
    checkout, tmp_path, workflow, capsys
) -> None:
    code, out = _runTwins(checkout, tmp_path, {30: [_ran(NEW), _idle()]}, workflow=workflow)
    printed = capsys.readouterr().out
    assert code == 2 and not out.exists()
    assert "legacy-close" in printed and "name:" in printed and "step names" in printed


def test_twins_whose_steps_are_a_prefix_of_the_others_are_refused(checkout, tmp_path, capsys) -> None:
    # ``legacy-close`` declares ``close``'s steps plus one more, so its row cut off before
    # the last step would be read as ``close``'s.
    longer = TWINS.replace("      - name: Checkout\n", "      - name: Checkout trusted main\n")
    longer += "      - name: Report\n        run: echo done\n"
    truncated = _ran(NEW, "cancelled")
    truncated["steps"] = truncated["steps"][:3]
    code, out = _runTwins(checkout, tmp_path, {30: [truncated, _idle()]}, workflow=longer)
    printed = capsys.readouterr().out
    assert code == 2 and not out.exists()
    assert "legacy-close" in printed and "name:" in printed and "step names" in printed


def test_twins_are_attributed_by_the_steps_of_the_revision_that_ran(checkout, tmp_path, capsys) -> None:
    old = TWINS.replace("Re-fire", "Fire again")
    (checkout / WF).write_text(TWINS, encoding="utf-8")
    gh = FakeGh(
        [(10, 1)], {10: [_ran(("Checkout trusted main", "Fire again")), _idle()]},
        run_shas={10: "sha_old"}, workflows={"sha_old": old}, default_workflow=TWINS,
    )
    out = tmp_path / "hist" / "close.json"
    assert _fetch(checkout, out, gh, job="close") == 0, capsys.readouterr().out
    assert len(_twinRows(out)) == 1


def test_resolving_a_shared_display_name_still_needs_the_job_key(checkout, tmp_path) -> None:
    with pytest.raises(wh.HistoryRefused, match="matches 2"):
        wh.resolve_job(TWINS, SHARED)
    assert wh.resolve_job(TWINS, "close") == ("close", (SHARED,))
