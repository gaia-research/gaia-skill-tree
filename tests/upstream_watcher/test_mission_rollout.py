"""Staging is not rollout: main's scheduled/default and event jobs stay active."""
import hashlib
import json
from pathlib import Path

import pytest
import yaml

from tests.upstream_watcher.test_watcher_workflows import _run_block_with

ROOT = Path(__file__).resolve().parents[2]


def load(name):
    return yaml.safe_load((ROOT / f".github/workflows/upstream-{name}.yml").read_text())


@pytest.mark.parametrize("name,digest", [
    # approve: digest re-pinned after merging dev/yggdrasil-iv, whose only change to the deployed steps is the
    # checkout `fetch-depth: 1 -> 0` that the docs build needs when a bundle claims an issuer receipt (cc3f7e3ca).
    ("approve", "3ebaa3240af257e89a32d172e812e71f3aa0fbb655ed9210d5eab42678d5947c"),
    ("reject", "18e30d1c75318486bddd8e9b08c58c7748f54697e773c1c43ab323fabdf77c8c"),
    ("close-children", "5d97163a06c49888c1e4752291e25f1fe5216909a0891ca716876daf4834b7d7"),
])
def test_deployed_main_job_steps_retained_verbatim_until_opt_in(name, digest):
    jobs = load(name)["jobs"]
    legacy = jobs[f"legacy-{name}"]
    assert "vars.STEWARD_ISSUE_HYGIENE_V2 != 'true'" in legacy["if"]
    assert hashlib.sha256(json.dumps(legacy["steps"], sort_keys=True).encode()).hexdigest() == digest
    for key, job in jobs.items():
        if not key.startswith("legacy-"):
            assert "vars.STEWARD_ISSUE_HYGIENE_V2 == 'true'" in job["if"]
    if name in ("reject", "close-children"):
        assert jobs[name]["permissions"] == {"issues": "write", "actions": "write", "contents": "read"}
    if name == "close-children":
        assert legacy["permissions"] == {"issues": "write"}


def test_schedule_uses_repo_envelope_and_manual_default_stays_fanout(tmp_path):
    leg_dir = tmp_path / "legacy"
    leg_dir.mkdir()
    leg_res, leg_calls = _run_block_with(leg_dir, "schedule", {"INPUT_CHILD_MODE": "fanout", "V2_ENABLED": ""})
    assert leg_res.returncode == 0 and "--child-mode fanout" in leg_calls[0] and "--scheduled-legacy-fanout" in leg_calls[0]
    v2_dir = tmp_path / "v2"
    v2_dir.mkdir()
    result, calls = _run_block_with(v2_dir, "schedule", {"INPUT_CHILD_MODE": "fanout", "V2_ENABLED": "true"})
    assert result.returncode == 0 and "--child-mode batch" in calls[0] and "--scheduled-repo-envelope" in calls[0]
    doc = load("watcher")
    triggers = doc.get("on", doc.get(True))
    assert triggers["schedule"] == [{"cron": "0 6 * * *"}]
    assert triggers["workflow_dispatch"]["inputs"]["child_mode"]["default"] == "fanout"
    assert doc["concurrency"] == "upstream-watcher"


def test_batch_apply_requires_explicit_opt_in_but_dry_run_is_available(tmp_path):
    result, calls = _run_block_with(tmp_path, "workflow_dispatch", {
        "INPUT_CHILD_MODE": "batch", "INPUT_APPLY": "true", "V2_ENABLED": ""})
    assert result.returncode == 1 and calls == []


def test_opted_in_manual_batch_keeps_no_implicit_closure(tmp_path):
    result, calls = _run_block_with(tmp_path, "workflow_dispatch", {
        "INPUT_CHILD_MODE": "batch", "INPUT_APPLY": "true", "V2_ENABLED": "true"})
    assert result.returncode == 0 and "--child-mode batch" in calls[0]
    assert "closure" not in calls[0]


def test_default_cli_invocation_is_legacy_not_batch(monkeypatch, tmp_path):
    import json
    from scripts.upstream_watcher import watcher
    from upstream_fakes import FakeGh

    gh = FakeGh()
    monkeypatch.setattr(watcher, "_build_registry_map", lambda: {})
    monkeypatch.setattr(watcher, "iter_suite_skills", lambda: [])
    monkeypatch.setattr(watcher, "LiveGh", lambda *a, **k: gh)
    report_path = tmp_path / "report.json"
    # Default --child-mode remains fanout (never implicit batch), fenced plan-only on --apply (exit 4, zero writes).
    assert watcher.main(["--apply", "--report", str(report_path)]) == 4
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["childMode"] == "fanout"
    assert report["writeReadiness"] is False and report["executionHold"]
    assert gh.writes == []
