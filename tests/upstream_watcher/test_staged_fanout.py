"""Weekly cutover (#2283 rulings #12 and 2026-11-08): daily journaled observation, weekly write through the deployed
legacy writer. End to end through ``watcher.main`` with a stubbed poll and a spy in place of ``issuer.create_issues``.

Proves: disabled-state legacy behaviour, enabled-state weekly routing (hold, flush, urgent, window-elapsed), journal
bootstrap and fail-closed recovery, deduplication, no double writes, writer-failure retry, and rollback."""

import datetime as dt
import json

import pytest

from scripts.upstream_watcher import issuer, staging as st, watcher

UTC = dt.timezone.utc
TUE = dt.datetime(2026, 11, 3, 6, 0, tzinfo=UTC)
WED = TUE + dt.timedelta(days=1)
THU = TUE + dt.timedelta(days=2)
MON = dt.datetime(2026, 11, 9, 6, 0, tzinfo=UTC)
NEXT_TUE = TUE + dt.timedelta(days=7)


def finding(skill="garrytan/gbrain", repo="garrytan/gbrain", version="v1", adds=("alpha",), liveness=(), kind="update"):
    return {
        "finding_type": kind, "skillId": skill, "currentVersion": "v0", "newVersion": version,
        "releasedAt": "2026-11-03T01:00:00Z", "sourceUrl": f"https://github.com/{repo}/releases/tag/{version}",
        "mode": "components", "componentAdds": list(adds), "componentRemoves": [], "linkLiveness": list(liveness),
        "nameDrift": [],
    }


def dead(status):
    return {"skillId": "garrytan/alpha", "url": "https://github.com/garrytan/gbrain/blob/main/skills/alpha/SKILL.md",
            "rawUrl": "https://raw.githubusercontent.com/garrytan/gbrain/main/skills/alpha/SKILL.md", "status": status}


class Spy:
    """Stands in for issuer.create_issues. Records every call; can be told to fail."""

    def __init__(self):
        self.calls = []
        self.fail = None

    def __call__(self, findings, apply, verbose=False):
        self.calls.append([dict(f) for f in findings])
        if self.fail:
            raise self.fail
        return [{"suite": f["skillId"], "umbrella": 100 + i, "updated": True} for i, f in enumerate(findings)]

    @property
    def written(self):
        return [f["skillId"] for call in self.calls for f in call]


@pytest.fixture
def env(monkeypatch, tmp_path):
    spy = Spy()
    state = {"now": TUE, "findings": [finding()]}
    monkeypatch.setattr(issuer, "create_issues", spy)
    monkeypatch.setattr(watcher, "_build_registry_map", lambda: {})
    monkeypatch.setattr(watcher, "iter_suite_skills",
                        lambda: [(None, {"id": f["skillId"]}) for f in state["findings"]])
    monkeypatch.setattr(watcher, "_poll_suite", lambda fm, reg, verbose: next(
        (dict(f) for f in state["findings"] if f["skillId"] == fm["id"]), None))
    monkeypatch.setattr(st.StagingConfig, "asOf", lambda self: state["now"])
    monkeypatch.setenv("GITHUB_EVENT_NAME", "schedule")
    monkeypatch.setenv("STEWARD_ISSUE_HYGIENE_V2", "true")
    monkeypatch.delenv("GAIA_CHALLENGE_WATCH_ENABLED", raising=False)
    journal = tmp_path / "journal.json"
    report = tmp_path / "report.json"

    def run(*extra, apply=True, initialized=True, bootstrap=False, staged=True):
        argv = ["--child-mode", "fanout", "--report", str(report)]
        argv += ["--apply"] if apply else ["--dry-run"]
        if staged:
            argv += ["--staged-fanout", "--staging", "weekly", "--staging-journal", str(journal)]
            if initialized:
                argv.append("--staging-initialized")
            if bootstrap:
                argv.append("--staging-bootstrap")
        argv += list(extra)
        code = watcher.main(argv)
        return code, (json.loads(report.read_text()) if report.exists() else None)

    return type("Env", (), {"spy": spy, "state": state, "journal": journal, "report": report, "run": staticmethod(run)})


def bootstrap(env):
    """The documented first step: a no-write dispatch observation that creates the journal."""
    env.state["now"] = TUE - dt.timedelta(days=2)  # Sunday: the first observation
    code, rep = env.run(apply=False, bootstrap=True, initialized=False)
    assert code == 0 and env.journal.is_file() and env.spy.calls == []
    env.state["now"] = TUE
    return rep


# --- disabled state: the deployed legacy behaviour is untouched ---------------------------------------------------


def test_disabled_state_is_the_unstaged_legacy_writer_with_no_journal(env, monkeypatch):
    env.state["findings"] = [finding(), finding("ruvnet/ruflo", "ruvnet/ruflo")]
    code, _ = env.run("--scheduled-legacy-fanout", staged=False)
    assert code == 0
    assert env.spy.written == ["garrytan/gbrain", "ruvnet/ruflo"], "every finding written daily, as deployed"
    assert len(env.spy.calls) == 1 and not env.journal.exists()


def test_staged_fanout_flag_with_staging_off_is_refused_before_any_poll(env, capsys):
    code, _ = env.run("--staged-fanout", staged=False)
    assert code == 1 and "requires --staging weekly" in capsys.readouterr().err and env.spy.calls == []


# --- enabled state: hold, flush, urgent, window ------------------------------------------------------------------


def test_weekly_holds_daily_and_writes_once_on_the_flush_day(env):
    bootstrap(env)
    for day in (TUE, WED, THU):
        env.state["now"] = day
        code, rep = env.run()
        assert code == 0 and env.spy.calls == [], f"{day:%a}: observed, not written"
        assert rep["staging"]["heldSuites"] == ["garrytan/gbrain"] and rep["staging"]["writerCalls"] == 0
    env.state["now"] = MON
    code, rep = env.run()
    assert code == 0 and env.spy.written == ["garrytan/gbrain"] and len(env.spy.calls) == 1
    assert rep["staging"]["flushDay"] and rep["staging"]["flushedSuites"] == ["garrytan/gbrain"]
    assert rep["staging"]["writerCalls"] == 1 and rep["issuesUpdated"] == 1
    assert json.loads(env.journal.read_text())["repos"] == {}, "the flush settled the pending observations"


def test_observations_are_deduplicated_and_provenance_is_kept_until_the_flush(env):
    bootstrap(env)
    for day, version, adds in [(TUE, "v1", ("alpha",)), (WED, "v1", ("alpha",)), (THU, "v2", ("alpha", "beta"))]:
        env.state["now"] = day
        env.state["findings"] = [finding(version=version, adds=adds)]
        assert env.run()[0] == 0
    bucket = json.loads(env.journal.read_text())["repos"]["garrytan/gbrain"]
    assert [row["version"] for row in bucket["versions"]] == ["v1", "v2"], "one entry per version, never per day"
    assert bucket["candidates"]["garrytan/gbrain:alpha"]["firstSeenVersion"] == "v1"
    assert bucket["candidates"]["garrytan/gbrain:beta"]["firstSeenVersion"] == "v2"
    assert bucket["candidates"]["garrytan/gbrain:alpha"]["observationDays"] == 4, "Sun (bootstrap) + Tue + Wed + Thu"
    assert bucket["pendingSince"].startswith("2026-11-01"), "the window clock starts at the first observation, never slides"
    assert env.spy.calls == []


def test_urgent_dead_link_bypasses_the_hold_and_only_404_410_count(env):
    bootstrap(env)
    env.state["findings"] = [finding(liveness=[dead(500)])]
    code, rep = env.run()
    assert code == 0 and env.spy.calls == [], "a 5xx is not urgent"
    env.state["findings"] = [finding(liveness=[dead(404)])]
    code, rep = env.run()
    assert code == 0 and env.spy.written == ["garrytan/gbrain"]
    assert rep["staging"]["urgent"][0]["reasons"] == ["dead-link:garrytan/alpha:404"]


def test_window_elapsed_flushes_a_non_flush_day_after_a_week_of_observation(env):
    bootstrap(env)
    assert env.run()[0] == 0 and env.spy.calls == []  # Tuesday: still inside the window opened on Sunday
    env.state["now"] = NEXT_TUE
    code, rep = env.run()
    assert code == 0 and env.spy.written == ["garrytan/gbrain"]
    assert rep["staging"]["flushed"][0]["reasons"] == ["window-elapsed"]


def test_bootstrap_baselines_are_not_staged_and_pass_through_on_a_hold_day(env):
    bootstrap(env)
    env.state["findings"] = [finding(), finding("garrytan/gstack", "garrytan/gstack", kind="bootstrap")]
    code, rep = env.run()
    assert code == 0 and env.spy.written == ["garrytan/gstack"], "the one-time baseline is written; the update is held"
    assert rep["staging"]["passthroughBootstrap"] == ["garrytan/gstack"] and rep["staging"]["heldSuites"] == ["garrytan/gbrain"]


# --- no double writes ---------------------------------------------------------------------------------------------


def test_one_writer_per_observation_across_a_mixed_run(env):
    bootstrap(env)
    env.state["findings"] = [finding(), finding("ruvnet/ruflo", "ruvnet/ruflo", liveness=[dead(410)]),
                             finding("obra/superpowers", "obra/superpowers")]
    code, rep = env.run()
    assert code == 0 and len(env.spy.calls) == 1, "exactly one writer call"
    assert env.spy.written == ["ruvnet/ruflo"]
    assert set(env.spy.written).isdisjoint(rep["staging"]["heldSuites"])
    assert sorted(rep["staging"]["heldSuites"]) == ["garrytan/gbrain", "obra/superpowers"]


def test_both_writer_selectors_together_are_refused_before_polling(env, capsys):
    code, _ = env.run("--scheduled-legacy-fanout")
    assert code == 1 and env.spy.calls == []
    assert "scheduled legacy writer requires" in capsys.readouterr().err


def test_staged_apply_writes_only_on_the_schedule_event_and_never_with_a_replay_clock(env, monkeypatch, capsys):
    bootstrap(env)
    monkeypatch.setenv("GITHUB_EVENT_NAME", "workflow_dispatch")
    assert env.run()[0] == 1 and "writes only on the schedule event" in capsys.readouterr().err
    monkeypatch.setenv("GITHUB_EVENT_NAME", "schedule")
    assert env.run("--staging-as-of", "2026-11-09T06:00:00Z")[0] == 1
    assert env.spy.calls == []


@pytest.mark.parametrize("value", [None, "", "false", "TRUE"])
def test_staged_apply_without_the_v2_gate_is_refused_before_any_poll(env, monkeypatch, capsys, value):
    bootstrap(env)
    monkeypatch.setattr(watcher, "_build_registry_map", lambda: pytest.fail("polled before the V2 gate"))
    if value is None:
        monkeypatch.delenv("STEWARD_ISSUE_HYGIENE_V2")
    else:
        monkeypatch.setenv("STEWARD_ISSUE_HYGIENE_V2", value)
    assert env.run()[0] == 1 and "STEWARD_ISSUE_HYGIENE_V2=true" in capsys.readouterr().err


def test_scoped_and_escalation_runs_cannot_be_staged_fanout(env):
    assert env.run("--skill", "garrytan/gbrain")[0] == 1
    assert env.run("--escalate", "garrytan/gbrain:alpha")[0] == 1
    assert env.spy.calls == []


def test_the_envelope_writer_is_never_reached(env, monkeypatch):
    from scripts.upstream_watcher import repository_batch
    monkeypatch.setattr(repository_batch, "run_repository_batch", lambda *a, **k: pytest.fail("envelope route ran"))
    bootstrap(env)
    env.state["now"] = MON
    assert env.run()[0] == 0 and env.spy.written == ["garrytan/gbrain"]


# --- journal: bootstrap, recovery, fail closed ----------------------------------------------------------------------


def test_bootstrap_dry_run_creates_the_journal_without_any_write(env):
    rep = bootstrap(env)
    assert rep["staging"]["journal"]["status"] == "bootstrap" and rep["dryRun"] is True
    assert "garrytan/gbrain" in json.loads(env.journal.read_text())["repos"]


@pytest.mark.parametrize("initialized,expected", [(False, "missing"), (True, "lost")])
def test_missing_or_lost_journal_stops_before_any_write_and_saves_nothing(env, initialized, expected):
    code, rep = env.run(initialized=initialized)
    assert code == 3 and env.spy.calls == [] and not env.journal.exists()
    assert rep["unknownEvidence"][0]["source"] == "staging-journal" and expected in rep["unknownEvidence"][0]["detail"]


def test_corrupt_journal_is_never_overwritten_even_with_bootstrap(env):
    bootstrap(env)
    env.journal.write_text('{"schemaVersion": 2, "repos": {}, "digest": "tampered"}')
    before = env.journal.read_bytes()
    for kwargs in ({}, {"apply": False, "bootstrap": True}):
        code, rep = env.run(**kwargs)
        assert code == 3 and rep["unknownEvidence"][0]["source"] == "staging-journal"
    assert env.journal.read_bytes() == before and env.spy.calls == []


def test_explicit_recovery_re_observes_and_marks_provenance_reset(env):
    env.state["now"] = MON
    code, rep = env.run(apply=False, bootstrap=True, initialized=True)  # marker set + no journal + bootstrap = recovery
    assert code == 0 and rep["staging"]["journal"]["status"] == "recovery" and env.spy.calls == []
    row = json.loads(env.journal.read_text())["repos"]["garrytan/gbrain"]["candidates"]["garrytan/gbrain:alpha"]
    assert row["provenanceReset"] is True


def test_unknown_poll_evidence_writes_nothing_and_leaves_the_journal_untouched(env, monkeypatch):
    bootstrap(env)
    before = env.journal.read_bytes()
    from scripts.upstream_watcher.live import UnknownEvidenceError

    def boom(*a):
        raise UnknownEvidenceError("offline")
    monkeypatch.setattr(watcher, "_poll_suite", boom)
    env.state["now"] = MON
    code, rep = env.run()
    assert code == 3 and env.spy.calls == [] and env.journal.read_bytes() == before


# --- writer failure: pending state survives and the next run retries ----------------------------------------------


@pytest.mark.parametrize("failure", [issuer.IdempotencyLookupError("list"), issuer.UmbrellaWriteError("write")])
def test_writer_failure_keeps_pending_observations_and_the_next_flush_retries(env, failure):
    bootstrap(env)
    env.state["now"] = MON
    env.spy.fail = failure
    code, rep = env.run()
    assert code == 3 and rep["unknownEvidence"][-1]["stopped"] is True
    kept = json.loads(env.journal.read_text())["repos"]["garrytan/gbrain"]
    assert kept["candidates"]["garrytan/gbrain:alpha"], "nothing cleared after a failed write"
    env.spy.fail = None
    env.state["now"] = TUE + dt.timedelta(days=8)  # a later flush: the first observation is still older than a week
    code, rep = env.run()
    assert code == 0 and env.spy.written.count("garrytan/gbrain") == 2, "failed attempt + successful retry"
    assert json.loads(env.journal.read_text())["repos"] == {}


# --- sibling suites in one repository (Ruflo) ----------------------------------------------------------------------


def test_a_held_sibling_keeps_its_pending_clock_when_another_suite_of_the_repo_flushes(env):
    bootstrap(env)
    env.state["findings"] = [
        finding("ruvnet/ruflo", "ruvnet/ruflo", liveness=[dead(404)]),
        finding("ruvnet/reasoningbank", "ruvnet/ruflo"),
    ]
    code, rep = env.run()
    assert code == 0 and env.spy.written == ["ruvnet/ruflo"]
    assert rep["staging"]["heldSuites"] == ["ruvnet/reasoningbank"]
    assert "ruvnet/ruflo" in json.loads(env.journal.read_text())["repos"], "the held sibling's observation is not cleared"


# --- rollback ------------------------------------------------------------------------------------------------------


def test_rollback_to_off_restores_daily_unstaged_writes_and_leaves_the_journal_alone(env):
    bootstrap(env)
    assert env.run()[0] == 0 and env.spy.calls == []
    before = env.journal.read_bytes()
    code, _ = env.run("--scheduled-legacy-fanout", staged=False)  # UPSTREAM_BATCH_STAGING unset: the deployed selector
    assert code == 0 and env.spy.written == ["garrytan/gbrain"], "written the same day, no hold"
    assert env.journal.read_bytes() == before, "the journal is not read, written or reset by the unstaged path"
    # Re-enabling resumes from the same journal.
    env.spy.calls.clear()
    code, rep = env.run()
    assert code == 0 and rep["staging"]["journal"]["status"] == "ok" and env.spy.calls == []


def test_scheduled_apply_never_bootstraps(env, monkeypatch, capsys):
    """A local caller can set GITHUB_EVENT_NAME, so the guard must also refuse a bootstrap on a write."""
    assert env.run(bootstrap=True, initialized=False)[0] == 1
    assert "never bootstraps on a write" in capsys.readouterr().err
    assert env.spy.calls == [] and not env.journal.exists()


def test_a_sibling_flush_without_the_other_suite_rewrites_daily_until_the_sibling_flushes(env):
    """Documented limit: the repository leaves the journal only when every suite of it flushed."""
    bootstrap(env)
    env.state["findings"] = [finding("ruvnet/ruflo", "ruvnet/ruflo", liveness=[dead(404)]),
                             finding("ruvnet/reasoningbank", "ruvnet/ruflo")]
    for day in (TUE, WED):
        env.state["now"] = day
        assert env.run()[0] == 0
    assert env.spy.written == ["ruvnet/ruflo", "ruvnet/ruflo"], "the urgent suite is rewritten each run, as documented"
