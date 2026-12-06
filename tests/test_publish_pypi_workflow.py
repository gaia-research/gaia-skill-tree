"""PyPI publish is gated on tests and on a v* tag ref (five-rule audit F2, #2668).

v9.5.0 reached PyPI although release.yml's Python Tests failed, and branch
dispatches from main published too. These tests pin the wiring that prevents
both, in the same style as test_auto_merge_workflow.py.
"""

import pathlib

import yaml

WORKFLOWS = pathlib.Path(__file__).resolve().parents[1] / ".github" / "workflows"
TAG_GUARD = "startsWith(github.ref, 'refs/tags/v')"


def workflowDoc(name: str) -> dict:
    return yaml.load((WORKFLOWS / name).read_text(encoding="utf-8"), Loader=yaml.BaseLoader)


def jobs() -> dict:
    return workflowDoc("publish-pypi.yml")["jobs"]


def stepRuns(job: dict) -> list:
    return [s.get("run", "") for s in job["steps"]]


def needs(job: dict) -> list:
    value = job.get("needs", [])
    return [value] if isinstance(value, str) else value


def test_publish_needs_the_test_job():
    assert "test" in needs(jobs()["publish"])


def test_test_job_runs_the_python_suite_like_release():
    test = jobs()["test"]
    release = workflowDoc("release.yml")["jobs"]["test-python"]
    assert "python -m pytest tests/" in stepRuns(test)
    assert 'python -m pip install -e ".[dev]"' in stepRuns(test)
    # Mirrors release.yml's test-python, so both gates test the same thing.
    assert [r for r in stepRuns(test) if r][-2:] == [r for r in stepRuns(release) if r][-2:]


def test_test_jobs_build_class_p_before_the_suite():
    # Five repository tests read gitignored Class P files; without this build
    # step the gate fails on every fresh checkout (F2 review round 1).
    release = workflowDoc("release.yml")["jobs"]["test-python"]
    for job in (jobs()["test"], release):
        runs = stepRuns(job)
        pytestAt = runs.index("python -m pytest tests/")
        build = [i for i, r in enumerate(runs) if "scripts/assemble_gaia.py" in r and "scripts/generateNamedIndex.py" in r]
        assert build and build[0] < pytestAt


def test_test_jobs_check_out_full_history():
    # Adjudication and upstream_watcher tests read past revisions with git;
    # a shallow checkout fails them, as python-package.yml already accounts for.
    release = workflowDoc("release.yml")["jobs"]["test-python"]
    for job in (jobs()["test"], release):
        checkouts = [s for s in job["steps"] if s.get("uses", "").startswith("actions/checkout@")]
        assert checkouts and checkouts[0].get("with", {}).get("fetch-depth") == "0"


def test_publish_job_only_runs_on_a_v_tag_ref():
    condition = jobs()["publish"].get("if", "")
    assert TAG_GUARD in condition and "!" not in condition
    # No status function: GitHub keeps the implicit success() of needs.
    for escape in ("always()", "failure()", "cancelled()"):
        assert escape not in condition


def test_branch_dispatch_fails_loudly_before_any_test_or_upload():
    first = jobs()["test"]["steps"][0]
    assert first["if"].replace(" ", "") == "${{!" + TAG_GUARD.replace(" ", "") + "}}"
    assert "exit 1" in first["run"]


def test_legacy_tag_push_trigger_is_kept():
    # Dropping the legacy trigger is an owner decision, not part of this gate.
    on = workflowDoc("publish-pypi.yml")["on"]
    assert "workflow_dispatch" in on
    assert on["push"]["tags"] == ["v*"]


def test_production_dispatch_targets_the_release_tag():
    sync = (WORKFLOWS / "sync-artifacts.yml").read_text(encoding="utf-8")
    assert 'gh workflow run publish-pypi.yml --ref "v${GAIA_VERSION}"' in sync
