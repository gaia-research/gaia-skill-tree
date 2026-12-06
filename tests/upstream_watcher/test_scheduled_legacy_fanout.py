"""Compare the scheduled lane to the exact production base, without forge access."""
import json
import os
from pathlib import Path
import re
import socket
import subprocess
from types import ModuleType
import urllib.request

import pytest
import yaml

from scripts.lib.frontmatter import load_yaml_simple, split_frontmatter
from scripts.upstream_watcher import issuer, repository_batch, watcher
from scripts.upstream_watcher.live import UnknownEvidenceError

MAIN = "153f6db67bd9aca817ab1c5d8c746c784898b753"
ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ".github/workflows/upstream-watcher.yml"
AGENTDB = "registry/named/ruvnet/agentdb.md"
SELECTOR = "--scheduled-legacy-fanout"


def main_blob(path):
    return subprocess.check_output(["git", "show", f"{MAIN}:{path}"], cwd=ROOT, text=True)


@pytest.fixture
def production():
    path = "scripts/upstream_watcher/watcher.py"
    module = ModuleType("production_watcher")
    module.__file__ = str(ROOT / path)
    exec(compile(main_blob(path), f"{MAIN}:{path}", "exec"), module.__dict__)
    expected_issuer = main_blob("scripts/upstream_watcher/issuer.py").replace(
        'raise IdempotencyLookupError(f"same-run umbrella identity conflicts for {key}; no writes made")',
        'raise IdempotencyLookupError(\n'
        '                    f"same-run umbrella identity conflicts for {key} ({identities[key]} vs {identity}); no writes made"\n'
        '                )',
        1,
    )
    assert expected_issuer == (ROOT / "scripts/upstream_watcher/issuer.py").read_text()
    return module


@pytest.fixture
def offline(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("scheduled regression attempted a non-fixture effect")

    monkeypatch.setattr(socket.socket, "connect", deny)
    monkeypatch.setattr(socket.socket, "connect_ex", deny)
    monkeypatch.setattr(urllib.request, "urlopen", deny)
    monkeypatch.setattr(subprocess, "run", deny)
    monkeypatch.setattr(repository_batch, "run_repository_batch", deny)
    monkeypatch.delenv("GAIA_CHALLENGE_WATCH_ENABLED", raising=False)
    monkeypatch.setenv("GITHUB_EVENT_NAME", "schedule")
    return deny


def schedule_args(step, tmp_path, staging):
    # Run the actual Bash argument builder, intercepting every Python invocation.
    return subprocess.run(
        ["bash", "-c", 'python() { printf "%s\\n" "$@"; };\n' + step], cwd=tmp_path,
        env={"PATH": os.environ["PATH"], "EVENT_NAME": "schedule", "INPUT_APPLY": "",
             "INPUT_ESCALATE": "", "INPUT_SKILL_ID": "", "STAGING_VAR": staging,
             "STAGING_INITIALIZED": "true", "V2_ENABLED": "true"},
        capture_output=True, text=True, check=False,
    )


def watcher_step(doc):
    return next(step["run"] for step in doc["jobs"]["watcher"]["steps"] if step["name"] == "Run upstream watcher")


@pytest.mark.parametrize("staging", ["", "off"])
def test_schedule_routes_to_repo_envelope_batch_apply(staging, tmp_path):
    main = yaml.load(main_blob(WORKFLOW), Loader=yaml.BaseLoader)
    current = yaml.load((ROOT / WORKFLOW).read_text(), Loader=yaml.BaseLoader)
    assert current["on"]["schedule"] == main["on"]["schedule"]
    base_call = schedule_args(watcher_step(main), tmp_path, staging)
    new_call = schedule_args(watcher_step(current), tmp_path, staging)
    assert base_call.returncode == new_call.returncode == 0
    assert base_call.stdout.splitlines() == [
        "scripts/upstream_watcher/watcher.py", "--child-mode", "fanout", "--apply",
        "--report", "generated-output/upstream-watcher-report.json",
    ]
    assert new_call.stdout.splitlines() == [
        "scripts/upstream_watcher/watcher.py", "--child-mode", "batch", "--apply",
        "--report", "generated-output/upstream-watcher-report.json", "--scheduled-repo-envelope",
    ]


def test_schedule_refuses_weekly_even_with_old_rollout_flags(tmp_path):
    main = yaml.safe_load(main_blob(WORKFLOW))
    current = yaml.safe_load((ROOT / WORKFLOW).read_text())
    base_call = schedule_args(watcher_step(main), tmp_path, "weekly")
    new_call = schedule_args(watcher_step(current), tmp_path, "weekly")
    assert base_call.returncode == 0 and "--staging\nweekly\n" in base_call.stdout
    assert new_call.returncode == 1 and "separate rollout" in new_call.stdout
    assert "watcher.py" not in new_call.stdout


FINDING = {
    "finding_type": "update", "skillId": "ruvnet/ruflo", "currentVersion": "v1", "newVersion": "v2",
    "sourceUrl": "https://github.com/ruvnet/ruflo/releases/tag/v2", "releasedAt": "2026-11-20T00:00:00Z",
    "mode": "version-only", "componentAdds": [], "componentRemoves": [], "linkLiveness": [], "nameDrift": [],
}


@pytest.mark.parametrize("case", [
    "create", "update", "poll-unknown", "list-unknown", "identity-conflict", "write-failed", "update-failed",
])
def test_scheduled_cli_matches_production_legacy_writer(production, offline, monkeypatch, tmp_path, case):
    events = []

    def poll(*args):
        if case == "poll-unknown":
            raise UnknownEvidenceError("offline poll evidence unavailable")
        return FINDING.copy()

    def snapshot():
        events.append("snapshot")
        if case == "list-unknown":
            raise issuer.IdempotencyLookupError("offline issue list incomplete")
        if case in {"update", "update-failed", "identity-conflict"}:
            legacy = {**FINDING, "skillId": "ruvnet/agentdb" if case == "identity-conflict" else "ruvnet/ruflo"}
            number = 1833 if case == "identity-conflict" else 99
            return {"upstream:release": [{"number": number, "title": "[upstream] ruvnet/ruflo → v1",
                "body": "<!-- gaia-upstream-payload\n" + json.dumps(legacy) + "\n-->"}]}
        return {"upstream:release": []}

    def create(title, labels, body, *, dry_run, verbose):
        assert not dry_run and "upstream:release" in labels and "gaia-upstream-payload" in body
        events.append(("create", title))
        return None if case == "write-failed" else 456

    def update(number, title, body, **kw):
        assert case in {"update", "update-failed"} and "gaia-upstream-payload" in body
        events.append(("update", number, title))
        return case == "update"

    monkeypatch.setattr(issuer, "_open_snapshot", snapshot)
    monkeypatch.setattr(issuer, "_create_issue", create)
    monkeypatch.setattr(issuer, "_update_issue", update)
    # Model a successful approval reset followed by a failed umbrella update.
    monkeypatch.setattr(issuer, "_fanout_approval_reset", lambda number, payload: events.append(("approval-reset", number)))
    monkeypatch.setattr(issuer, "_edit_umbrella_body", lambda number, *a, **k: events.append(("payload", number)))
    # Concurrent-lookups use the same offline snapshot in both programs.
    listed_open = issuer._listed_open
    monkeypatch.setattr(issuer, "_listed_open", lambda label, snapshot: [] if snapshot is None else listed_open(label, snapshot))
    result = []
    for module, extra in ((production, []), (watcher, [SELECTOR])):
        events.clear()
        monkeypatch.setattr(module, "_build_registry_map", lambda: {})
        monkeypatch.setattr(module, "iter_suite_skills", lambda: [(None, {"id": "ruvnet/ruflo"})])
        monkeypatch.setattr(module, "_poll_suite", poll)
        report = tmp_path / f"{module.__name__}.json"
        code = module.main(["--child-mode", "fanout", "--apply", "--report", str(report), *extra])
        written = json.loads(report.read_text())
        # generatedAt is the wall clock at second resolution, so the two runs differ
        # whenever they straddle a second boundary (#2562). Check its shape, then
        # compare every other field.
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", written.pop("generatedAt"))
        result.append((code, written, list(events)))
    assert result[0] == result[1]
    code, report, effects = result[1]
    assert code == (0 if case in {"create", "update"} else 3)
    assert report["childMode"] == "fanout" and report["dryRun"] is False
    assert (report["issuesCreated"], report["issuesUpdated"]) == (int(case == "create"), int(case == "update"))
    assert effects == {
        "create": ["snapshot", ("create", "[upstream] ruvnet/ruflo → v2"), ("payload", 456)],
        "update": ["snapshot", ("approval-reset", 99), ("update", 99, "[upstream] ruvnet/ruflo → v2"), ("payload", 99)],
        "update-failed": ["snapshot", ("approval-reset", 99), ("update", 99, "[upstream] ruvnet/ruflo → v2")],
        "poll-unknown": [], "list-unknown": ["snapshot"], "identity-conflict": ["snapshot"],
        "write-failed": ["snapshot", ("create", "[upstream] ruvnet/ruflo → v2")],
    }[case]


@pytest.mark.parametrize("args,event", [
    (["--apply"], "workflow_dispatch"), ([], "schedule"),
    (["--apply", "--child-mode", "batch"], "schedule"),
    (["--apply", "--staging", "weekly", "--staging-journal", "journal.json"], "schedule"),
    (["--apply", "--skill", "ruvnet/ruflo"], "schedule"),
    (["--apply", "--reset-records", "ruvnet/ruflo"], "schedule"),
    (["--apply", "--escalate", "ruvnet/ruflo:item"], "schedule"),
    (["--apply", "--challenge-only"], "schedule"),
])
def test_schedule_selector_refuses_other_modes_before_poll(offline, monkeypatch, args, event):
    monkeypatch.setenv("GITHUB_EVENT_NAME", event)
    monkeypatch.setattr(watcher, "_build_registry_map", offline)
    monkeypatch.setattr(issuer, "create_issues", offline)
    assert watcher.main([SELECTOR, *args]) == 1


def test_corrected_agentdb_source_reaches_own_release_without_loosening_checks(production, monkeypatch):
    old, current = [load_yaml_simple(split_frontmatter(text)[1]) for text in (
        main_blob(AGENTDB), (ROOT / AGENTDB).read_text(),
    )]
    assert old["suiteRef"] == current["suiteRef"] == "ruvnet/ruflo"
    assert current["upstream"]["repo"] == "ruvnet/agentdb"
    reads = []

    def own_release(url, *, strict):
        reads.append(url)
        assert strict and url == "https://api.github.com/repos/ruvnet/agentdb/releases/latest"
        return {"tag_name": current["upstream"]["version"], "html_url": current["upstream"]["sourceUrl"]}

    for module in (production, watcher):
        reads.clear()
        monkeypatch.setattr(module, "fetch_json", own_release)
        with pytest.raises(UnknownEvidenceError, match="release source for ruvnet/agentdb must be ruvnet/agentdb"):
            module._poll_suite(old, {}, False)
        assert not reads
        assert module._poll_suite(current, {}, False) is None
        assert reads == ["https://api.github.com/repos/ruvnet/agentdb/releases/latest"]
        monkeypatch.setattr(module, "fetch_json", lambda *a, **kw: {
            "tag_name": current["upstream"]["version"],
            "html_url": "https://github.com/ruvnet/ruflo/releases/tag/v3.10.0",
        })
        with pytest.raises(UnknownEvidenceError, match="release source"):
            module._poll_suite(current, {}, False)
