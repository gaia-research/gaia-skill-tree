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


class FakeGitHub:
    """An in-memory GitHub under the REAL issuer: open issues, creates, updates, and scripted child-create failures."""

    def __init__(self):
        self.issues = []
        self.next = 100
        self.failChild = {}      # title -> number of creates still to fail (None = always)
        self.failAfter = None    # raise on every snapshot after this many have been taken
        self.snapshots = 0
        self.timeoutAfterCreate = set()   # titles whose create SUCCEEDS remotely and then raises TimeoutExpired
        self.creates = []        # every create attempt, by title
        self.resets = []         # approval resets, (number, payload)
        self.comments = {}       # umbrella number -> child-reference comments
        self.dropComments = False
        self.updateComments = []  # (number, comment) for every body update
        self.lagOnCreate = set()  # titles a fresh LIST misses once, right after their create (eventual consistency)
        self.hidden = {}          # title -> intake snapshots still to miss it
        self.closedIssues = []    # closed issues (any labels), read by the repair's closed-child history
        self.failClosed = False   # the closed history read fails
        self.dropNext = 0         # drop the next N child-reference comments only (an issuer-swallowed failure)
        self.closedReads = 0

    def snapshot(self, labels=issuer.IDEMPOTENCY_LABELS):
        self.snapshots += 1
        if self.failAfter is not None and self.snapshots > self.failAfter:
            raise issuer.IdempotencyLookupError("open issue list failed (scripted)")
        out = {label: [dict(i) for i in self.issues if label in i["labels"] and not self.hidden.get(i["title"])]
               for label in labels}
        if "intake" in labels:
            self.hidden = {title: left - 1 for title, left in self.hidden.items() if left > 1}
        if "upstream:bootstrap" in labels:
            out[issuer.CLOSED_BOOTSTRAP_KEY] = []
        return out

    def create(self, title, labels, body, dry_run, verbose=False):
        if dry_run:
            return None
        self.creates.append(title)
        if title in self.failChild:
            left = self.failChild[title]
            if left is None or left > 0:
                if left is not None:
                    self.failChild[title] = left - 1
                return None
        self.next += 1
        self.issues.append({"number": self.next, "title": title, "labels": list(labels), "body": body})
        if title in self.lagOnCreate:
            self.hidden[title] = 1
        if title in self.timeoutAfterCreate:
            import subprocess
            raise subprocess.TimeoutExpired("gh issue create", 60)
        return self.next

    def edit(self, umbrella, children, dry_run):
        if not dry_run and children and self.dropNext:
            self.dropNext -= 1
            return
        if not dry_run and children and not self.dropComments:
            self.comments.setdefault(umbrella, []).append(children)

    def listComments(self, number):
        return [{"body": "Child intakes: " + ", ".join(f"#{n}" for n in numbers)} for numbers in self.comments.get(number, [])]

    def update(self, number, title, body, comment=None, dry_run=False, verbose=False, **kw):
        self.updateComments.append((number, comment))
        for issue in self.issues:
            if issue["number"] == number:
                issue.update(title=title, body=body)
        return True

    def listClosed(self, label):
        self.closedReads += 1
        if self.failClosed:
            from scripts.upstream_watcher.live import GhError
            raise GhError("closed issue list failed (scripted)")
        return [dict(i) for i in self.closedIssues if label in i["labels"]]

    def getIssue(self, number):
        from scripts.upstream_watcher.live import GhNotFound
        for issue in self.issues + self.closedIssues:
            if issue["number"] == number:
                return dict(issue)
        raise GhNotFound(f"#{number} not found")

    def titles(self, label):
        return sorted(i["title"] for i in self.issues if label in i["labels"])


class Spy:
    """Wraps the real ``issuer.create_issues``: records each call, can be told to fail before writing."""

    def __init__(self, real):
        self.real = real
        self.calls = []
        self.fail = None

    def __call__(self, findings, apply, verbose=False):
        self.calls.append([dict(f) for f in findings])
        if self.fail:
            raise self.fail
        return self.real(findings, apply=apply, verbose=verbose)

    @property
    def written(self):
        return [f["skillId"] for call in self.calls for f in call]


@pytest.fixture
def env(monkeypatch, tmp_path):
    spy = Spy(issuer.create_issues)
    gh = FakeGitHub()
    state = {"now": TUE, "findings": [finding()]}
    monkeypatch.setattr(issuer, "create_issues", spy)
    monkeypatch.setattr(issuer, "_open_snapshot", gh.snapshot)
    monkeypatch.setattr(issuer, "_create_issue", gh.create)
    monkeypatch.setattr(issuer, "_update_issue", gh.update)
    monkeypatch.setattr(issuer, "_live_issue", lambda number: {"labels": [], "body": ""})
    monkeypatch.setattr(issuer, "_fanout_approval_reset", lambda number, payload: gh.resets.append((number, payload)))
    monkeypatch.setattr(issuer, "_edit_umbrella_body", gh.edit)
    monkeypatch.setattr("scripts.upstream_watcher.staged_fanout._listComments", gh.listComments, raising=False)
    monkeypatch.setattr("scripts.upstream_watcher.staged_fanout._listClosed", gh.listClosed, raising=False)
    monkeypatch.setattr("scripts.upstream_watcher.staged_fanout._getIssue", gh.getIssue, raising=False)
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

    return type("Env", (), {"spy": spy, "gh": gh, "state": state, "journal": journal, "report": report, "run": staticmethod(run)})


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
    assert rep["staging"]["writerCalls"] == 1 and rep["issuesCreated"] == 1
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


def ruflo(skill="ruvnet/ruflo", **kwargs):
    return finding(skill, "ruvnet/ruflo", **kwargs)


def test_conflicting_sibling_identities_stop_the_run_before_any_write_even_when_one_is_held(env):
    """The deployed writer refuses two suite identities for one upstream repository over the WHOLE poll. The staged
    route must not narrow that to the flushed subset: an urgent sibling may not write while a conflicting one is held."""
    bootstrap(env)
    before = env.journal.read_bytes()
    env.state["findings"] = [ruflo(liveness=[dead(404)]), ruflo("ruvnet/reasoningbank")]
    code, rep = env.run()
    assert code == 3 and env.spy.calls == [] and env.gh.issues == []
    assert "identity conflicts for ruvnet/ruflo" in rep["unknownEvidence"][0]["detail"]
    assert env.journal.read_bytes() == before, "a refused run observes nothing and saves nothing"
    assert rep["staging"]["writerCalls"] == 0


def test_an_absent_sibling_keeps_its_pending_state_when_another_suite_of_the_repo_flushes(env):
    """Pending state of a suite that is not in today's poll is unresolved: it is never cleared by a sibling's flush."""
    bootstrap(env)
    env.state["findings"] = [ruflo("ruvnet/reasoningbank")]
    assert env.run()[0] == 0 and env.spy.calls == []           # Tuesday: reasoningbank pends in the repository bucket
    since = json.loads(env.journal.read_text())["repos"]["ruvnet/ruflo"]["pendingSince"]
    env.state["now"] = WED
    env.state["findings"] = [ruflo(liveness=[dead(404)])]       # reasoningbank is absent today; ruflo is urgent
    code, rep = env.run()
    assert code == 0 and env.spy.written == ["ruvnet/ruflo"]
    kept = json.loads(env.journal.read_text())["repos"]["ruvnet/ruflo"]
    assert kept["pendingSince"] == since and "ruvnet/reasoningbank" in kept["suites"], "the sibling's clock is intact"
    assert rep["staging"]["unresolvedSiblings"] == {"ruvnet/ruflo": ["ruvnet/reasoningbank"]}
    assert rep["staging"]["urgent"][0]["outcome"] == "flushed-sibling-unresolved"


def test_a_flushed_suite_is_rewritten_daily_while_a_sibling_stays_unresolved(env):
    """Documented limit: the repository leaves the journal only when every suite the journal holds for it is resolved."""
    bootstrap(env)
    env.state["findings"] = [ruflo("ruvnet/reasoningbank")]
    assert env.run()[0] == 0
    env.state["findings"] = [ruflo(liveness=[dead(404)])]
    for day in (WED, THU):
        env.state["now"] = day
        assert env.run()[0] == 0
    assert env.spy.written == ["ruvnet/ruflo", "ruvnet/ruflo"], "the urgent suite is rewritten each run, as documented"
    assert len(env.gh.titles("upstream:release")) == 1, "the real writer found the current umbrella and made no duplicate"


def test_siblings_resolve_together_once_the_other_suite_flushes_too(env):
    bootstrap(env)
    env.state["findings"] = [ruflo("ruvnet/reasoningbank")]
    assert env.run()[0] == 0
    env.state["now"] = WED
    env.state["findings"] = [ruflo(liveness=[dead(404)])]
    assert env.run()[0] == 0 and "ruvnet/ruflo" in json.loads(env.journal.read_text())["repos"]
    env.state["now"] = MON                                       # flush day: both suites present and flushed
    env.state["findings"] = [ruflo()]
    assert env.run()[0] == 0
    assert "ruvnet/ruflo" in json.loads(env.journal.read_text())["repos"], "reasoningbank is still absent"


# --- completion: a normal writer return is not a completed write -----------------------------------------------------


def flush_day(env, adds=("alpha", "beta")):
    bootstrap(env)
    env.state["now"] = MON
    env.state["findings"] = [finding(adds=adds)]


def test_a_child_create_the_issuer_swallowed_is_repaired_in_the_same_run(env):
    flush_day(env)
    env.gh.failChild["[intake] garrytan/beta"] = 1               # the issuer returns None and carries on
    code, rep = env.run()
    assert code == 0 and rep["staging"]["repairedChildren"] == {"garrytan/gbrain": ["beta"]}
    assert env.gh.titles("intake") == ["[intake] garrytan/alpha", "[intake] garrytan/beta"]
    assert json.loads(env.journal.read_text())["repos"] == {}


def test_an_unrepaired_partial_write_keeps_the_journal_and_the_next_flush_repairs_a_current_umbrella(env):
    flush_day(env)
    env.gh.failChild["[intake] garrytan/beta"] = None            # GitHub keeps refusing the child
    code, rep = env.run()
    assert code == 3 and rep["staging"]["incomplete"][0]["reason"] == "child-intake-missing"
    assert rep["staging"]["flushed"][0]["outcome"] == "incomplete"
    assert rep["unknownEvidence"][-1]["stopped"] is True
    assert "garrytan/gbrain" in json.loads(env.journal.read_text())["repos"], "nothing cleared on a partial write"
    umbrellas = env.gh.titles("upstream:release")
    assert umbrellas == ["[upstream] garrytan/gbrain → v1"] and env.gh.titles("intake") == ["[intake] garrytan/alpha"]

    env.gh.failChild.clear()                                      # GitHub recovers; the umbrella is already current
    env.state["now"] = MON + dt.timedelta(days=1)                 # window-elapsed: the pending clock is older than a week
    code, rep = env.run()
    assert code == 0, "the issuer skips the current umbrella; the staged repair still creates the missing child"
    assert rep["staging"]["repairedChildren"] == {"garrytan/gbrain": ["beta"]}
    assert env.gh.titles("upstream:release") == umbrellas and "[intake] garrytan/beta" in env.gh.titles("intake")
    assert json.loads(env.journal.read_text())["repos"] == {}


def test_a_failed_read_back_is_unverified_not_complete(env):
    flush_day(env)
    env.gh.failAfter = 1                                       # the writer's own snapshot works; the read back fails
    code, rep = env.run()
    assert code == 3 and "unverified" in rep["staging"]["incomplete"][0]["reason"]
    assert "garrytan/gbrain" in json.loads(env.journal.read_text())["repos"]


def test_a_complete_write_clears_only_after_the_read_back_shows_it(env):
    flush_day(env)
    code, rep = env.run()
    assert code == 0 and rep["staging"]["incomplete"] == [] and rep["staging"]["repairedChildren"] == {}
    assert env.gh.titles("intake") == ["[intake] garrytan/alpha", "[intake] garrytan/beta"]
    assert json.loads(env.journal.read_text())["repos"] == {}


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


# --- journal cache across rerun attempts ---------------------------------------------------------------------------


def _watcherSteps():
    import pathlib
    import yaml

    workflow = yaml.safe_load((pathlib.Path(__file__).resolve().parents[2] / ".github/workflows/upstream-watcher.yml").read_text())
    for job in workflow["jobs"].values():
        names = [step.get("name", "") for step in job.get("steps", [])]
        if "Restore staging journal" in names:
            return job["steps"], names
    raise AssertionError("no job restores the staging journal")


def test_journal_cache_is_attempt_unique_and_restored_before_the_run_and_saved_after_it():
    steps, names = _watcherSteps()
    restore, save = steps[names.index("Restore staging journal")], steps[names.index("Save staging journal")]
    assert names.index("Restore staging journal") < names.index("Run upstream watcher") < names.index("Save staging journal")
    unique = "upstream-staging-journal-${{ github.run_id }}-${{ github.run_attempt }}"
    assert restore["with"]["key"] == unique and save["with"]["key"] == unique, \
        "a rerun shares run_id; an immutable cache key must also carry the attempt"
    assert unique.startswith(restore["with"]["restore-keys"]), "the latest attempt's entry is the prefix match"
    assert restore["with"]["path"] == save["with"]["path"] == "generated-output/staging-journal.json"
    assert "always()" in save["if"], "the advanced journal is saved even when the writer step exits 3"


def test_rerun_attempts_never_collide_on_a_cache_key():
    """Simulates the cache service: keys are immutable, restore takes the newest prefix match."""
    cache = {}

    def attempt(run_id, number, advance):
        key = f"upstream-staging-journal-{run_id}-{number}"
        hit = next((v for k, v in reversed(list(cache.items())) if k.startswith("upstream-staging-journal-")), None)
        state = (hit or 0) + advance
        assert key not in cache, "save would be refused: the key exists"
        cache[key] = state
        return state

    assert attempt(7, 1, 1) == 1          # attempt 1 advanced the journal and saved it
    assert attempt(7, 2, 1) == 2          # the rerun restores attempt 1's state, advances it and can save under its own key
    assert attempt(8, 1, 1) == 3          # tomorrow's run restores the rerun's journal, not the first attempt's


# --- the pre-write checks are the deployed writer's, over the whole poll -------------------------------------------


@pytest.mark.parametrize("findings,conflict", [
    ([finding(), finding("ruvnet/ruflo", "ruvnet/ruflo")], False),
    ([finding("ruvnet/ruflo", "ruvnet/ruflo"), finding("ruvnet/reasoningbank", "ruvnet/ruflo")], True),
    ([finding(), finding("garrytan/gstack", "garrytan/gbrain", kind="bootstrap")], False),
    ([finding("A/x", "o/r"), finding("a/X", "O/R")], False),
])
def test_preflight_gives_the_same_verdict_as_the_deployed_writer(env, findings, conflict):
    from scripts.upstream_watcher import staged_fanout
    real = env.spy.real

    def verdict(call):
        try:
            call()
        except issuer.IdempotencyLookupError as exc:
            return str(exc)
        return None
    writer = verdict(lambda: real(findings, apply=False))
    staged = verdict(lambda: staged_fanout.preflightFindings(findings))
    assert (staged is not None) == conflict == ("identity conflicts" in (writer or ""))
    if conflict:
        assert staged == writer


# --- adversarial: ambiguity, duplicates and stale same-version content (Terra final review of 9ebfc47f) ---------------


def seedUmbrella(env, finding_, **overrides):
    """An open umbrella for the finding's version whose payload is built from *overrides* (stale content)."""
    stale = {**finding_, **overrides}
    body = issuer.render_umbrella_body(stale, stale["mode"], stale["componentAdds"], stale["componentRemoves"],
                                       stale["linkLiveness"], stale["nameDrift"])
    owner = issuer.parse_owner_repo(stale["sourceUrl"]) if hasattr(issuer, "parse_owner_repo") else None
    repo = "/".join(owner) if owner else stale["skillId"]
    env.gh.next += 1
    env.gh.issues.append({"number": env.gh.next, "title": f"[upstream] {repo} \u2192 {finding_['newVersion']}",
                          "labels": ["upstream:release"], "body": body})
    return env.gh.next


def test_two_repositories_needing_the_same_child_create_it_once(env):
    bootstrap(env)
    env.state["now"] = MON
    env.state["findings"] = [finding(adds=("alpha",)), finding("garrytan/gstack", "garrytan/gstack", adds=("alpha",))]
    env.gh.failChild["[intake] garrytan/alpha"] = 2           # both writer attempts are swallowed by the issuer
    code, rep = env.run()
    assert code == 0, rep["staging"]["incomplete"]
    assert env.gh.titles("intake") == ["[intake] garrytan/alpha"], "one intake, not one per repair loop"
    assert env.gh.creates.count("[intake] garrytan/alpha") == 3, "2 swallowed writer attempts + exactly 1 repair"


def test_an_ambiguous_create_is_reread_never_repeated_and_never_crashes_the_run(env):
    flush_day(env, adds=("alpha", "beta"))
    env.gh.failChild["[intake] garrytan/beta"] = 1            # the writer's create is swallowed
    env.gh.timeoutAfterCreate.add("[intake] garrytan/beta")   # the repair's create lands remotely, then times out
    code, rep = env.run()
    assert code == 0, (rep["staging"]["incomplete"], rep["unknownEvidence"])
    assert env.gh.titles("intake") == ["[intake] garrytan/alpha", "[intake] garrytan/beta"]
    assert env.gh.creates.count("[intake] garrytan/beta") == 2, "one swallowed + one ambiguous; the re-read prevented a third"
    assert json.loads(env.journal.read_text())["repos"] == {}


def test_an_ambiguous_create_that_cannot_be_verified_keeps_pending_state(env):
    flush_day(env, adds=("alpha", "beta"))
    env.gh.failChild["[intake] garrytan/beta"] = 1
    env.gh.timeoutAfterCreate.add("[intake] garrytan/beta")
    env.gh.failAfter = 2                                      # writer snapshot + the pre-create read work; the re-read fails
    code, rep = env.run()
    assert code == 3 and rep["staging"]["incomplete"], "an unverifiable repair is never settled"
    kept = json.loads(env.journal.read_text())["repos"]["garrytan/gbrain"]
    assert kept["candidates"], "today's observations and the pending state are persisted despite the exception"


def test_a_current_version_umbrella_with_a_stale_payload_is_reconciled_before_settlement(env):
    flush_day(env, adds=("alpha",))
    seedUmbrella(env, finding(adds=("old",)), componentAdds=["old"])   # same version v1, previous content
    code, rep = env.run()
    assert code == 0, rep["staging"]["incomplete"]
    umbrella = [i for i in env.gh.issues if "upstream:release" in i["labels"]]
    assert len(umbrella) == 1
    payload = issuer._payload_of_body(umbrella[0]["body"])
    assert payload["componentAdds"] == ["alpha"], "the stale same-version payload was not left behind"
    assert env.gh.resets and env.gh.resets[0][0] == umbrella[0]["number"], "approval reset runs before the body write, as in the issuer"
    assert json.loads(env.journal.read_text())["repos"] == {}


def test_a_stale_payload_that_cannot_be_reconciled_keeps_the_journal(env, monkeypatch):
    flush_day(env, adds=("alpha",))
    seedUmbrella(env, finding(adds=("old",)), componentAdds=["old"])
    updates = []
    monkeypatch.setattr(issuer, "_update_issue", lambda *a, **k: updates.append(a) or False)
    code, rep = env.run()
    assert code == 3 and rep["staging"]["incomplete"][0]["reason"] == "umbrella-payload-stale"
    assert "garrytan/gbrain" in json.loads(env.journal.read_text())["repos"]


def test_an_unexpected_writer_exception_after_remote_effects_still_persists_the_observations(env):
    flush_day(env)
    env.spy.fail = RuntimeError("TimeoutExpired after a possible remote write")
    code, rep = env.run()
    assert code == 3 and rep["unknownEvidence"][-1]["stopped"] is True
    kept = json.loads(env.journal.read_text())["repos"]["garrytan/gbrain"]
    assert kept["candidates"]["garrytan/gbrain:alpha"]["observationDays"] >= 2, "today's observation is on disk"


def test_observations_are_checkpointed_before_any_remote_write(env):
    flush_day(env)
    seen = {}

    def dies(findings, apply, verbose=False):
        seen["journal"] = json.loads(env.journal.read_text())["repos"]["garrytan/gbrain"]
        raise SystemExit("killed mid-write")
    env.spy.real = dies
    with pytest.raises(SystemExit):
        env.run()
    assert seen["journal"]["candidates"]["garrytan/gbrain:alpha"]["observationDays"] == 2, \
        "the journal already held Monday's observation (Sunday's bootstrap was day 1) when the write began"


def test_unverified_child_reference_comments_are_reported_not_assumed(env):
    flush_day(env, adds=("alpha", "beta"))
    env.gh.failChild["[intake] garrytan/beta"] = 1
    env.gh.dropComments = True                                 # the issuer-style swallowed comment failure
    code, rep = env.run()
    # Every current child is checked, not only the repaired one: the writer's own reference for alpha was dropped too.
    assert rep["staging"]["childRefsUnverified"] == {"garrytan/gbrain": ["alpha", "beta"]}
    # Round 2: an unconfirmed reference is not completion; the journal entry stays pending for the next flush.
    assert code == 3 and rep["staging"]["incomplete"][0]["reason"] == "child-refs-unverified"
    assert "garrytan/gbrain" in json.loads(env.journal.read_text())["repos"]


# --- code-review round 1 (/code-review medium of 9ebfc47f..643da4df) ------------------------------------------------


def umbrellaOf(env):
    found = [i for i in env.gh.issues if "upstream:release" in i["labels"]]
    assert len(found) == 1
    return found[0]


def test_a_transient_link_error_carries_the_recorded_state_and_never_reconciles_or_resets(env):
    """Finding 1: the watcher drops a network_error row (L2); the repair must settle liveness as the planner does."""
    flush_day(env, adds=("alpha",))
    number = seedUmbrella(env, finding(adds=("alpha",)), linkLiveness=[dead(403)])   # the recorded state
    flaky = finding(adds=("alpha",))
    flaky["linkLivenessUnknown"] = ["garrytan/alpha"]          # today's HEAD check hit a network error
    env.state["findings"] = [flaky]
    before = umbrellaOf(env)["body"]
    code, rep = env.run()
    assert code == 0, rep["staging"]["incomplete"]
    assert env.gh.resets == [] and rep["staging"]["reconciledPayloads"] == [], "a one-off network error is not a change"
    assert umbrellaOf(env)["body"] == before and not any(n == number for n, _c in env.gh.updateComments)
    assert json.loads(env.journal.read_text())["repos"] == {}


def test_a_batch_mode_payload_is_left_alone_and_reported_not_reconciled_every_flush(env):
    """Finding 2: a payload with batch keys is not the legacy writer's; never reset, rewritten or given fanout children."""
    flush_day(env, adds=("alpha",))
    number = seedUmbrella(env, finding(adds=("alpha",)))
    issue = umbrellaOf(env)
    legacy = issuer._payload_of_body(issue["body"])
    batchPayload = {**legacy, "payloadVersion": 2, "candidates": [{"id": "garrytan/gbrain:alpha", "status": "new"}],
                    "payloadSha256": "0" * 64}
    issue["body"] = issuer._payload_block(batchPayload)
    before = issue["body"]
    code, rep = env.run()
    assert code == 0, rep["staging"]["incomplete"]
    assert env.gh.resets == [] and env.gh.updateComments == [] and umbrellaOf(env)["body"] == before
    assert rep["staging"]["foreignPayloads"]["garrytan/gbrain"]["issue"] == number
    assert rep["staging"]["foreignPayloads"]["garrytan/gbrain"]["keys"] == ["candidates", "payloadVersion"]
    assert env.gh.titles("intake") == [] and env.gh.comments == {}, "batch children are escalation-only"


def test_a_legacy_payload_carrying_a_digest_compares_on_legacy_fields_only(env):
    """Finding 2, legacy half: payloadSha256 is outside the comparison, as approval.changed_fields drops it."""
    flush_day(env, adds=("alpha",))
    seedUmbrella(env, finding(adds=("alpha",)))
    issue = umbrellaOf(env)
    issue["body"] = issue["body"].replace('"skillId"', '"payloadSha256": "' + "1" * 64 + '",\n  "skillId"', 1)
    assert issuer._payload_of_body(issue["body"])["payloadSha256"] == "1" * 64
    code, rep = env.run()
    assert code == 0 and env.gh.resets == [] and rep["staging"]["reconciledPayloads"] == []


def test_children_landed_before_a_mid_loop_exception_keep_their_reference(env):
    """Finding 3: the repaired list and the reference comment are committed as each child lands, in a finally."""
    flush_day(env, adds=("alpha", "beta", "gamma"))
    env.gh.failChild["[intake] garrytan/beta"] = 1
    env.gh.failChild["[intake] garrytan/gamma"] = 1
    # writer snapshot, repair snapshot, beta pre-create read, beta post-create read; gamma's pre-create read fails.
    env.gh.failAfter = env.gh.snapshots + 4
    code, rep = env.run()
    assert code == 3 and rep["staging"]["incomplete"][0]["reason"].startswith("unverified")
    assert rep["staging"]["repairedChildren"] == {"garrytan/gbrain": ["beta"]}
    beta = next(i["number"] for i in env.gh.issues if i["title"] == "[intake] garrytan/beta")
    assert any(beta in refs for refs in env.gh.comments[umbrellaOf(env)["number"]]), "beta's reference was posted"
    assert "garrytan/gbrain" in json.loads(env.journal.read_text())["repos"]


def test_a_child_already_on_github_without_a_reference_gets_one(env):
    """Finding 3 / nit 9: every current child is checked for its reference, not only those created this run."""
    flush_day(env, adds=("alpha", "beta"))
    number = seedUmbrella(env, finding(adds=("alpha", "beta")))     # current umbrella: the issuer skips it
    env.gh.next += 1
    env.gh.issues.append({"number": env.gh.next, "title": "[intake] garrytan/alpha",
                          "labels": ["intake", "needs-triage", "upstream:child"], "body": ""})
    alpha = env.gh.next
    code, rep = env.run()
    assert code == 0 and rep["staging"]["childRefsUnverified"] == {}
    posted = [n for refs in env.gh.comments.get(number, []) for n in refs]
    beta = next(i["number"] for i in env.gh.issues if i["title"] == "[intake] garrytan/beta")
    assert sorted(posted) == sorted([alpha, beta]) and posted.count(beta) == 1, "one reference each, no repeats"


def test_reference_matching_is_whole_token(monkeypatch):
    """Nit 4: #12 is not satisfied by #123."""
    from scripts.upstream_watcher import staged_fanout

    monkeypatch.setattr(staged_fanout, "_listComments", lambda n: [{"body": "Child intakes: #123, #45"}])
    assert staged_fanout._refsMissing(7, [12, 123, 45, 4]) == [12, 4]
    monkeypatch.setattr(staged_fanout, "_listComments", lambda n: (_ for _ in ()).throw(RuntimeError("down")))
    assert staged_fanout._refsMissing(7, [12]) is None


def test_the_reconcile_comment_names_the_fields_that_changed(env):
    """Nit 5: the posted comment is worded from approval.changed_fields, not a fixed component/liveness blame."""
    flush_day(env, adds=("alpha",))
    number = seedUmbrella(env, finding(adds=("alpha",)), releasedAt="2026-10-01T00:00:00Z")
    code, rep = env.run()
    assert code == 0 and rep["staging"]["reconciledPayloads"] == ["garrytan/gbrain"]
    comment = next(c for n, c in env.gh.updateComments if n == number)
    assert "`releasedAt`" in comment and "componentAdds" not in comment and "link liveness" not in comment
    assert env.gh.resets and env.gh.resets[0][0] == number, "the reset semantics are unchanged"


def test_an_identity_conflict_stops_every_later_repair_write(env):
    """Nit 6: as issuer.create_issues stops the whole run, an identity conflict stops all further repair writes."""
    bootstrap(env)
    env.state["now"] = MON
    env.state["findings"] = [finding(adds=("alpha", "beta")), finding("garrytan/gstack", "garrytan/gstack", adds=("gamma",))]
    env.gh.failChild["[intake] garrytan/beta"] = 1
    env.gh.failChild["[intake] garrytan/gamma"] = 1
    real = env.spy.real

    def writerThenConcurrentEdit(findings, apply, verbose=False):
        out = real(findings, apply=apply, verbose=verbose)
        gbrain = next(i for i in env.gh.issues if i["title"].startswith("[upstream] garrytan/gbrain"))
        gbrain["body"] = gbrain["body"].replace('"skillId": "garrytan/gbrain"', '"skillId": "someone/else"')
        return out
    env.spy.real = writerThenConcurrentEdit
    code, rep = env.run()
    assert code == 3 and rep["staging"]["repairStopped"].startswith("unverified: identity conflict")
    reasons = {i["suite"]: i["reason"] for i in rep["staging"]["incomplete"]}
    assert reasons["garrytan/gstack"].startswith("repair-stopped: identity conflict on garrytan/gbrain")
    assert env.gh.creates.count("[intake] garrytan/gamma") == 1, "the writer's swallowed attempt only; no repair write"
    assert env.gh.creates.count("[intake] garrytan/beta") == 1
    kept = json.loads(env.journal.read_text())["repos"]
    assert "garrytan/gbrain" in kept and "garrytan/gstack" in kept


def test_a_refused_create_and_a_landed_timeout_are_reported_apart(env):
    """Nit 7: a landed ambiguous create is annotated, not left ambiguous; a definite refusal is its own category."""
    flush_day(env, adds=("alpha", "beta", "gamma"))
    env.gh.failChild["[intake] garrytan/beta"] = 1
    env.gh.timeoutAfterCreate.add("[intake] garrytan/beta")   # the repair's create lands, then times out
    env.gh.failChild["[intake] garrytan/gamma"] = None        # GitHub refuses every create
    code, rep = env.run()
    assert code == 3 and rep["staging"]["incomplete"][0]["reason"] == "child-intake-missing"
    beta = next(i["number"] for i in env.gh.issues if i["title"] == "[intake] garrytan/beta")
    assert rep["staging"]["ambiguousResolved"] == {"garrytan/gbrain": [f"beta: TimeoutExpired -> landed #{beta}"]}
    # Round 3 #4: no number and not (yet) listed is not a definite refusal; it stays ambiguous, labelled as such.
    assert rep["staging"]["ambiguousCreates"] == {"garrytan/gbrain": ["gamma: no-number (refused-or-unlisted)"]}
    assert "refusedCreates" not in rep["staging"]


def test_a_missing_umbrella_reports_every_added_component_as_missing(env):
    """Nit 8: an umbrella that is missing or not current never reports missing: []."""
    flush_day(env, adds=("alpha", "beta"))
    env.spy.real = lambda findings, apply, verbose=False: []   # a writer that returned without writing anything
    code, rep = env.run()
    assert code == 3
    incomplete = rep["staging"]["incomplete"][0]
    assert incomplete["reason"] == "umbrella-missing-or-not-current" and incomplete["missing"] == ["alpha", "beta"]


# --- code-review round 2 (/code-review medium of 643da4df..ec5c1c48) ------------------------------------------------


def deadFor(slug, status):
    return {"skillId": f"garrytan/{slug}", "url": f"https://github.com/garrytan/gbrain/blob/main/skills/{slug}/SKILL.md",
            "rawUrl": f"https://raw.githubusercontent.com/garrytan/gbrain/main/skills/{slug}/SKILL.md", "status": status}


def test_carried_liveness_in_another_order_is_not_a_change(env):
    """Round 2 #1: settle_liveness returns kept + carried, so the same rows can come back reordered."""
    flush_day(env, adds=("alpha",))
    number = seedUmbrella(env, finding(adds=("alpha",)), linkLiveness=[deadFor("alpha", 403), deadFor("beta", 403)])
    flaky = finding(adds=("alpha",), liveness=[deadFor("beta", 403)])
    flaky["linkLivenessUnknown"] = ["garrytan/alpha"]          # alpha is carried AFTER beta: [beta, alpha]
    env.state["findings"] = [flaky]
    before = umbrellaOf(env)["body"]
    code, rep = env.run()
    assert code == 0, rep["staging"]["incomplete"]
    assert env.gh.resets == [] and rep["staging"]["reconciledPayloads"] == []
    assert umbrellaOf(env)["body"] == before and not any(n == number for n, _c in env.gh.updateComments)


def test_a_reconciled_body_renders_liveness_in_one_canonical_order(env):
    """Round 2 #1: a body the repair writes is deterministic, so the next run in another poll order writes nothing."""
    flush_day(env, adds=("alpha",))
    seedUmbrella(env, finding(adds=("alpha",)), releasedAt="2026-10-01T00:00:00Z")
    env.state["findings"] = [finding(adds=("alpha",), liveness=[deadFor("beta", 403), deadFor("alpha", 403)])]
    code, rep = env.run()
    assert code == 0 and rep["staging"]["reconciledPayloads"] == ["garrytan/gbrain"]
    written = issuer._payload_of_body(umbrellaOf(env)["body"])["linkLiveness"]
    assert [r["skillId"] for r in written] == ["garrytan/alpha", "garrytan/beta"]
    resets = len(env.gh.resets)
    env.state["now"] = MON + dt.timedelta(days=8)             # a later flush, rows polled in the other order
    env.state["findings"] = [finding(adds=("alpha",), liveness=[deadFor("alpha", 403), deadFor("beta", 403)])]
    code, rep = env.run()
    assert code == 0 and rep["staging"]["reconciledPayloads"] == [] and len(env.gh.resets) == resets


def test_a_create_that_returned_its_number_counts_as_landed_when_the_list_lags(env):
    """Round 2 #2: landed = landed or number."""
    flush_day(env, adds=("alpha", "beta"))
    env.gh.failChild["[intake] garrytan/beta"] = 1            # the writer's create is swallowed
    env.gh.lagOnCreate.add("[intake] garrytan/beta")          # the repair's create works, the next LIST misses it once
    code, rep = env.run()
    assert code == 0, rep["staging"]["incomplete"]
    assert rep["staging"]["repairedChildren"] == {"garrytan/gbrain": ["beta"]}
    beta = next(i["number"] for i in env.gh.issues if i["title"] == "[intake] garrytan/beta")
    assert [n for refs in env.gh.comments[umbrellaOf(env)["number"]] for n in refs].count(beta) == 1
    assert env.gh.creates.count("[intake] garrytan/beta") == 2, "one swallowed + one repair; never repeated"


@pytest.mark.parametrize("payloadEdit", [
    {"envelopeVersion": 2},                                          # a repository envelope
    {"payloadVersion": 2, "candidates": [], "skillId": "someone/else"},  # batch keys naming another suite
])
def test_an_envelope_or_conflicting_foreign_payload_stops_the_repair_not_skipped(env, payloadEdit):
    """Round 2 #3: identity is checked BEFORE the foreign-payload skip, as the deployed writer checks it before its own
    skip, so neither an envelope nor a batch-keyed payload of another suite is settled over."""
    flush_day(env, adds=("alpha",))
    real = env.spy.real

    def writerThenConcurrentEdit(findings, apply, verbose=False):
        out = real(findings, apply=apply, verbose=verbose)
        issue = umbrellaOf(env)
        issue["body"] = issuer._payload_block({**issuer._payload_of_body(issue["body"]), **payloadEdit})
        return out
    env.spy.real = writerThenConcurrentEdit
    code, rep = env.run()
    assert code == 3 and rep["staging"]["repairStopped"].startswith("unverified: identity conflict")
    assert rep["staging"]["foreignPayloads"] == {} and env.gh.resets == [] and env.gh.updateComments == []
    assert "garrytan/gbrain" in json.loads(env.journal.read_text())["repos"]


def test_unconfirmed_references_keep_the_journal_until_a_later_flush_confirms_them(env):
    """Round 2 #4: refsUnverified blocks completion; once GitHub shows the reference the next flush settles."""
    flush_day(env, adds=("alpha",))
    env.gh.dropComments = True
    code, rep = env.run()
    assert code == 3 and rep["staging"]["incomplete"][0]["reason"] == "child-refs-unverified"
    assert "garrytan/gbrain" in json.loads(env.journal.read_text())["repos"]
    env.gh.dropComments = False
    env.state["now"] = MON + dt.timedelta(days=1)            # window-elapsed: the pending clock is over a week old
    code, rep = env.run()
    assert code == 0 and rep["staging"]["childRefsUnverified"] == {}
    assert json.loads(env.journal.read_text())["repos"] == {}


def test_a_lagging_comment_list_never_reposts_a_reference_and_an_unreadable_reread_keeps_the_list(env, monkeypatch):
    """Round 2 #5: no duplicate 'Child intakes:' for a child the writer referenced seconds earlier; a None re-read keeps
    the previous unreferenced list instead of marking every child unverified."""
    from scripts.upstream_watcher import staged_fanout

    flush_day(env, adds=("alpha", "beta"))
    reads = []

    def lagging(number):
        reads.append(number)
        if len(reads) > 1:
            raise RuntimeError("comment list unavailable")
        alpha = next(i["number"] for i in env.gh.issues if i["title"] == "[intake] garrytan/alpha")
        return [{"body": f"Child intakes: #{alpha}"}]          # beta's reference has not shown up yet
    monkeypatch.setattr(staged_fanout, "_listComments", lagging)
    code, rep = env.run()
    umbrella = umbrellaOf(env)["number"]
    beta = next(i["number"] for i in env.gh.issues if i["title"] == "[intake] garrytan/beta")
    # Round 3 #1: the writer's claim is trusted only once read back, so beta gets exactly ONE repair post (harmless if
    # the writer's comment did land); never a loop. The unreadable re-read keeps [beta] as the unverified list.
    assert env.gh.comments[umbrella] == [env.gh.comments[umbrella][0], [beta]], "the writer's comment + one repost"
    assert rep["staging"]["childRefsUnverified"] == {"garrytan/gbrain": ["beta"]}
    assert code == 3 and rep["staging"]["incomplete"][0]["reason"] == "child-refs-unverified"


# --- code-review round 3, final (/code-review medium of 643da4df..4a38c56d) -----------------------------------------


def test_a_writer_reference_the_issuer_swallowed_is_posted_once_and_settles(env):
    """Round 3 #1: a writer-claimed reference that never landed is reposted once by the repair, then confirmed."""
    flush_day(env, adds=("alpha", "beta"))
    env.gh.dropNext = 1                                        # the writer's 'Child intakes:' comment fails silently
    code, rep = env.run()
    assert code == 0, rep["staging"]["incomplete"]
    umbrella = umbrellaOf(env)["number"]
    children = sorted(i["number"] for i in env.gh.issues if "intake" in i["labels"])
    assert env.gh.comments[umbrella] == [children], "exactly one repair post naming both children"
    assert json.loads(env.journal.read_text())["repos"] == {}


def test_a_foreign_payload_that_does_not_cover_the_flushed_components_stays_pending(env):
    """Round 3 #2: a batch payload settles only when its candidate rows cover every flushed component."""
    flush_day(env, adds=("alpha", "beta"))
    seedUmbrella(env, finding(adds=("alpha", "beta")))
    issue = umbrellaOf(env)
    legacy = issuer._payload_of_body(issue["body"])
    issue["body"] = issuer._payload_block({**legacy, "payloadVersion": 2,
                                           "candidates": [{"id": "garrytan/gbrain:alpha", "status": "new"}]})
    before = issue["body"]
    code, rep = env.run()
    assert code == 3 and rep["staging"]["incomplete"][0]["reason"] == "foreign-payload-uncovered"
    assert rep["staging"]["incomplete"][0]["missing"] == ["beta"]
    assert rep["staging"]["foreignPayloads"]["garrytan/gbrain"]["uncovered"] == ["beta"]
    assert umbrellaOf(env)["body"] == before and env.gh.resets == [] and env.gh.titles("intake") == []
    assert "garrytan/gbrain" in json.loads(env.journal.read_text())["repos"], "the flushed adds are not lost"


@pytest.mark.parametrize("labels", [["intake", "upstream:child"], ["upstream:child"], ["intake"]])
def test_a_child_a_reviewer_closed_is_never_recreated(env, labels):
    """Round 3 #3: a closed child (either label kept) counts as existing; the repair creates only a never-seen child."""
    flush_day(env, adds=("alpha",))
    seedUmbrella(env, finding(adds=("alpha",)))               # current umbrella: the issuer skips it
    env.gh.closedIssues.append({"number": 7, "title": "[intake] garrytan/alpha", "labels": labels, "body": ""})
    code, rep = env.run()
    assert "[intake] garrytan/alpha" not in env.gh.creates, "closed child not recreated"
    assert rep["staging"]["repairedChildren"] == {} and env.gh.closedReads == 2, "closed history read once, per label"
    assert code == 0, rep["staging"]["incomplete"]


def test_a_closed_child_stripped_of_its_labels_is_found_through_the_umbrella_reference(env):
    """Round 3 #3: the umbrella's own 'Child intakes:' reference proves a child existed, labels or not."""
    flush_day(env, adds=("alpha",))
    number = seedUmbrella(env, finding(adds=("alpha",)))
    env.gh.closedIssues.append({"number": 7, "title": "[intake] garrytan/alpha", "labels": [], "body": ""})
    env.gh.comments[number] = [[7]]
    code, rep = env.run()
    assert code == 0 and "[intake] garrytan/alpha" not in env.gh.creates


def test_an_unreadable_closed_history_never_creates_a_child(env):
    """Round 3 #3: a child that cannot be proven never to have existed is not created; the suite stays pending."""
    flush_day(env, adds=("alpha",))
    seedUmbrella(env, finding(adds=("alpha",)))
    env.gh.failClosed = True
    code, rep = env.run()
    assert code == 3 and rep["staging"]["incomplete"][0]["reason"].startswith("unverified")
    assert "[intake] garrytan/alpha" not in env.gh.creates
    assert "garrytan/gbrain" in json.loads(env.journal.read_text())["repos"]


def test_liveness_is_carried_across_an_in_place_version_bump(env):
    """Round 3 #5: settled against the payload read BEFORE the writer, so the bump keeps the recorded row (one write)."""
    flush_day(env, adds=("alpha",))
    seedUmbrella(env, finding(version="v0", adds=("alpha",)), linkLiveness=[deadFor("alpha", 403)])
    flaky = finding(adds=("alpha",))                          # v1: the writer updates the v0 umbrella in place
    flaky["linkLivenessUnknown"] = ["garrytan/alpha"]
    env.state["findings"] = [flaky]
    code, rep = env.run()
    assert code == 0, rep["staging"]["incomplete"]
    payload = issuer._payload_of_body(umbrellaOf(env)["body"])
    assert payload["newVersion"] == "v1" and payload["linkLiveness"] == [deadFor("alpha", 403)]
    assert rep["staging"]["reconciledPayloads"] == [] and len(env.gh.updateComments) == 1, "the writer's one write"


def test_an_unreadable_pre_write_umbrella_stops_before_the_writer(env):
    """Round 3 #5: the pre-write read is fail closed; the writer is never called and nothing is settled."""
    flush_day(env, adds=("alpha",))
    flaky = finding(adds=("alpha",))
    flaky["linkLivenessUnknown"] = ["garrytan/alpha"]
    env.state["findings"] = [flaky]
    env.gh.failAfter = env.gh.snapshots                       # the very next list (the pre-write read) fails
    code, rep = env.run()
    assert code == 3 and env.spy.calls == [] and rep["staging"]["writerCalls"] == 0
    assert rep["unknownEvidence"][-1]["source"] == "github-list"
    assert "garrytan/gbrain" in json.loads(env.journal.read_text())["repos"]
