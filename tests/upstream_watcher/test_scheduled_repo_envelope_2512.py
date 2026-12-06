"""Offline regression suite for #2495 & Founder Decision U3=A (#2512).

Covers scheduled repo_envelope settlement, shared-source sibling reconciliation,
legacy holds (#1833, #2203, #2226) alongside native writes, nameDrift,
linkLiveness 404 / 410 unavailable / unexpected poll error, fail-closed identity
guards, CLI selector bounds, and workflow Bash step contracts.
"""
from __future__ import annotations

import copy
import json
import os
import socket
import subprocess
import urllib.request
from pathlib import Path

import pytest
import yaml

from scripts.lib import named_iterator
from scripts.lib.github_api import GitHubFetchError
from scripts.upstream_watcher import (
    approval,
    envelope as wire,
    issuer,
    repository_batch as rb,
    watcher,
)
from scripts.upstream_watcher.live import LiveGh
from test_count_2278 import ConnectionRunner, mixedRows
from upstream_fakes import FakeGh

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "upstream-watcher.yml"


@pytest.fixture(autouse=True)
def _offline(monkeypatch):
    def deny(*args, **kwargs):
        raise AssertionError("scheduled repo_envelope test attempted network")

    monkeypatch.setattr(socket.socket, "connect", deny)
    monkeypatch.setattr(socket.socket, "connect_ex", deny)
    monkeypatch.setattr(urllib.request, "urlopen", deny)


class StatefulConnectionRunner(ConnectionRunner):
    """ConnectionRunner that persists created/edited issues for 2x offline CLI runs."""

    def __call__(self, args, **kwargs):
        if args[1:3] == ["issue", "create"]:
            title = args[args.index("--title") + 1]
            body = Path(args[args.index("--body-file") + 1]).read_text(encoding="utf-8")
            labels_arg = args[args.index("--label") + 1]
            self.next_number += 1
            num = self.next_number
            self.issues.append({
                "number": num,
                "title": title,
                "state": "open",
                "body": body,
                "labels": [{"name": lbl} for lbl in labels_arg.split(",") if lbl],
                "updated_at": "2026-11-24T00:00:00Z",
            })
            if self.open_count is not None:
                self.open_count += 1
            self.counts = iter([(
                sum("pull_request" not in r and r["state"] == "open" for r in self.issues),
                sum("pull_request" in r and r["state"] == "open" for r in self.issues),
            )] * 20)
            self.writes.append(("create", num, title, body))
            url = f"https://github.com/{self.repo}/issues/{num}\n"
            return subprocess.CompletedProcess(args, 0, stdout=url, stderr="")
        if args[1:3] == ["issue", "edit"]:
            number = int(args[3])
            target = next(r for r in self.issues if r["number"] == number)
            if "--title" in args:
                target["title"] = args[args.index("--title") + 1]
            if "--body-file" in args:
                target["body"] = Path(args[args.index("--body-file") + 1]).read_text(encoding="utf-8")
            self.writes.append(("edit", number))
            return subprocess.CompletedProcess(args, 0, stdout="", stderr="")
        return super().__call__(args, **kwargs)


def _finding(skill_id: str, repo: str, version: str = "v2.0.0", *,
             finding_type: str = "update", adds: tuple[str, ...] = (),
             removes: tuple[str, ...] = (), liveness: list[dict] | None = None,
             name_drift: list[dict] | None = None) -> dict:
    return {
        "finding_type": finding_type,
        "skillId": skill_id,
        "currentVersion": None if finding_type == "bootstrap" else "v1.0.0",
        "newVersion": version,
        "sourceUrl": f"https://github.com/{repo}/releases/tag/{version}",
        "releasedAt": "2026-11-24T00:00:00Z",
        "mode": "components",
        "componentAdds": list(adds),
        "componentRemoves": list(removes),
        "linkLiveness": liveness or [],
        "nameDrift": name_drift or [],
    }


def _legacy_payload(skill_id: str, repo: str, version: str, *, mode: str = "components") -> dict:
    return {
        "skillId": skill_id,
        "previousVersion": None if mode == "bootstrap" else "v0.9.0",
        "newVersion": version,
        "releasedAt": "2026-10-28T11:00:00Z",
        "sourceUrl": f"https://github.com/{repo}/releases/tag/{version}",
        "mode": mode,
        "componentAdds": [],
        "componentRemoves": [],
        "linkLiveness": [],
    }


def _issue_from_payload(number: int, title: str, payload: dict, labels: list[str]) -> dict:
    return {
        "number": number,
        "title": title,
        "state": "open",
        "labels": [{"name": lbl} for lbl in labels],
        "body": "Legacy body\n<!-- gaia-upstream-payload\n" + json.dumps(payload, indent=2) + "\n-->",
        "updated_at": "2026-11-01T00:00:00Z",
    }


# 1) garrytan/gstack + garrytan/garrytan: legacy issuer error vs deterministic 1-umbrella repo_envelope
def test_gstack_and_garrytan_legacy_conflict_names_both_ids_vs_repo_envelope_reconciliation(monkeypatch):
    gstack = _finding("garrytan/gstack", "garrytan/gstack", "v1.92.0.0", adds=("alpha",))
    garrytan = _finding("garrytan/garrytan", "garrytan/gstack", "v1.92.0.0", adds=("beta",))

    with pytest.raises(issuer.IdempotencyLookupError) as exc_info:
        issuer.create_issues([gstack, garrytan], apply=True)
    msg = str(exc_info.value)
    assert msg == "same-run umbrella identity conflicts for garrytan/gstack (garrytan/gstack vs garrytan/garrytan); no writes made"

    authority = {
        "garrytan/gstack": {
            "id": "garrytan/gstack", "suiteRef": None,
            "links": {"github": "https://github.com/garrytan/gstack/blob/main/SKILL.md"},
            "suiteComponents": ["garrytan/browse"],
        },
        "garrytan/garrytan": {
            "id": "garrytan/garrytan", "suiteRef": "garrytan/gstack",
            "links": {"github": "https://github.com/garrytan/gstack/blob/main/autoplan/SKILL.md"},
            "suiteComponents": ["garrytan/browse"],
        },
    }
    gh = FakeGh()
    report, code = rb.run_repository_batch(
        [gstack, garrytan], gh, apply=True, authority=authority,
        index_loader=lambda: {"byId": {}, "bySlug": {}}, policy={}, plan_only=False,
    )
    assert code == 0
    assert report["actualIssuesCreated"] == 1
    assert len(report["repositories"]) == 1
    repo_row = report["repositories"][0]
    assert repo_row["repository"] == "garrytan/gstack"
    assert repo_row["outcome"] == "created"
    findings = repo_row["payload"]["findings"]
    assert [f["skillId"] for f in findings] == ["garrytan/garrytan", "garrytan/gstack"]
    assert findings[0]["payloadSha256"] != findings[1]["payloadSha256"]
    assert wire.scope_key("garrytan/gstack", "garrytan/gstack:alpha") != wire.scope_key("garrytan/garrytan", "garrytan/gstack:alpha")


# 2) 6-suite ruvnet/ruflo reconciliation + 2x idempotent re-run + single-sibling approval isolation
def test_six_ruflo_siblings_reconcile_2x_idempotent_and_single_approval_isolated(monkeypatch):
    siblings = [
        "ruvnet/dual-mode",
        "ruvnet/flow-nexus",
        "ruvnet/github-suite",
        "ruvnet/reasoningbank",
        "ruvnet/ruflo",
        "ruvnet/ruflo-v3",
    ]
    authority = {
        sid: {
            "id": sid,
            "suiteRef": None if sid == "ruvnet/ruflo" else "ruvnet/ruflo",
            "links": {"github": "https://github.com/ruvnet/ruflo"},
            "suiteComponents": [],
        }
        for sid in siblings
    }
    findings = [_finding(sid, "ruvnet/ruflo", "v3.68.0", adds=(f"cand-{sid.split('/')[1]}",)) for sid in siblings]
    gh = FakeGh()

    report1, code1 = rb.run_repository_batch(
        findings, gh, apply=True, authority=authority,
        index_loader=lambda: {"byId": {}, "bySlug": {}}, policy={}, plan_only=False,
    )
    assert code1 == 0
    assert report1["actualIssuesCreated"] == 1 and report1["actualIssuesUpdated"] == 0
    assert len(report1["repositories"]) == 1
    env = report1["repositories"][0]["payload"]
    assert [f["skillId"] for f in env["findings"]] == sorted(siblings)
    umbrella_num = report1["repositories"][0]["umbrella"]
    saved_issues = copy.deepcopy(gh.issues)

    gh.writes.clear()
    report2, code2 = rb.run_repository_batch(
        findings, gh, apply=True, authority=authority,
        index_loader=lambda: {"byId": {}, "bySlug": {}}, policy={}, plan_only=False,
    )
    assert code2 == 0
    assert report2["actualIssuesCreated"] == 0 and report2["actualIssuesUpdated"] == 0
    assert report2["repositories"][0]["outcome"] == "noop"
    assert gh.writes == [] and gh.issues == saved_issues

    # Single-sibling approval via workflow_payload binds ONLY the selected sibling.
    target = next(f for f in env["findings"] if f["skillId"] == "ruvnet/ruflo")
    other = next(f for f in env["findings"] if f["skillId"] == "ruvnet/dual-mode")
    body = gh.issues[umbrella_num]["body"]
    title = gh.issues[umbrella_num]["title"]
    monkeypatch.setenv("EVENT_NAME", "workflow_dispatch")
    monkeypatch.setenv("INPUT_REFIRE", "false")
    monkeypatch.setenv("NAMED_SKILL_ID", target["skillId"])
    monkeypatch.setenv("FINDING_SHA256", target["payloadSha256"])
    monkeypatch.setenv("APPROVED_SOURCE_URL", target["sourceUrl"])
    monkeypatch.setattr(approval, "named_authority", lambda: authority)

    selected, digest = approval.workflow_payload(body, title=title)
    assert selected["skillId"] == "ruvnet/ruflo"
    assert digest == target["payloadSha256"]

    # Approving target's digest does not authorize any other sibling.
    monkeypatch.setenv("NAMED_SKILL_ID", other["skillId"])
    with pytest.raises(approval.PayloadError, match="missing, stale or conflicting"):
        approval.workflow_payload(body, title=title)


# 3) Legacy holds (#1833, #2203, #2226) untouched alongside native repo creation via watcher CLI
def test_legacy_holds_1833_2203_2226_untouched_alongside_native_repo_creation(monkeypatch, tmp_path, capsys):
    named = tmp_path / "named"
    named.mkdir()
    suites = {
        "garrytan/gstack": ("garrytan/gstack", "v1.91.318.0", None),
        "garrytan/garrytan": ("garrytan/gstack", "v1.91.318.0", "garrytan/gstack"),
        "ruvnet/ruflo": ("ruvnet/ruflo", "v3.67.0", None),
        "ruvnet/dual-mode": ("ruvnet/ruflo", "v3.67.0", "ruvnet/ruflo"),
        "t3dotgg/tstack": ("t3dotgg/tstack", None, None),
    }
    for sid, (repo, ver, ref) in suites.items():
        up_block = f"upstream:\n  repo: {repo}\n  version: {ver}\n" if ver else ""
        ref_line = f"suiteRef: {ref}\n" if ref else ""
        (named / f"{sid.replace('/', '-')}.md").write_text(
            f'---\nid: {sid}\nname: Fixture\nlevel: "3★"\nsuiteComponents: [fixture/c]\n'
            f'{ref_line}links:\n  github: https://github.com/{repo}\n{up_block}---\n',
            encoding="utf-8",
        )
    monkeypatch.setattr(named_iterator, "_DEFAULT_NAMED_DIR", named)

    def poll_json(url, **kwargs):
        repo = url.removeprefix("https://api.github.com/repos/").removesuffix("/releases/latest")
        tag = {"garrytan/gstack": "v1.92.0.0", "ruvnet/ruflo": "v3.68.0", "t3dotgg/tstack": "v1.0.0"}[repo]
        return {"tag_name": tag, "published_at": "2026-11-24T00:00:00Z",
                "html_url": f"https://github.com/{repo}/releases/tag/{tag}"}

    monkeypatch.setattr(watcher, "fetch_json", poll_json)

    rows = mixedRows(n=10, p=2)
    rows[0].update(_issue_from_payload(1833, "[upstream] ruvnet/ruflo → v3.63.8",
                                      _legacy_payload("ruvnet/agentdb", "ruvnet/ruflo", "v3.63.8"),
                                      ["upstream:release", "upstream:needs-info"]))
    rows[1].update(_issue_from_payload(2203, "[upstream:bootstrap] garrytan/garrytan → baseline at v1.91.242.0",
                                      _legacy_payload("garrytan/garrytan", "garrytan/gstack", "v1.91.242.0", mode="bootstrap"),
                                      ["upstream:bootstrap", "upstream:approved"]))
    rows[2].update(_issue_from_payload(2226, "[upstream:bootstrap] garrytan/gstack → baseline at v1.91.242.0",
                                      _legacy_payload("garrytan/gstack", "garrytan/gstack", "v1.91.242.0", mode="bootstrap"),
                                      ["upstream:bootstrap", "upstream:approved"]))
    legacy_before = {r["number"]: copy.deepcopy(r) for r in rows[:3]}

    runner = StatefulConnectionRunner(rows, open_count=999)  # forces exact typed GraphQL confirmation
    real_run = subprocess.run

    def transport(args, **kwargs):
        if args[:2] == ["git", "show"] or args[:2] == ["git", "cat-file"]:
            return real_run(args, **kwargs)
        return runner(args, **kwargs)

    monkeypatch.setattr(subprocess, "run", transport)
    monkeypatch.setattr(watcher, "LiveGh", LiveGh)
    monkeypatch.setenv("GITHUB_EVENT_NAME", "schedule")
    monkeypatch.setenv("STEWARD_ISSUE_HYGIENE_V2", "true")
    monkeypatch.delenv("GAIA_CHALLENGE_WATCH_ENABLED", raising=False)

    report1_path = tmp_path / "r1.json"
    code1 = watcher.main(["--child-mode", "batch", "--apply", "--scheduled-repo-envelope", "--report", str(report1_path)])
    assert code1 == 0
    r1 = json.loads(report1_path.read_text(encoding="utf-8"))
    assert r1["actualIssuesCreated"] == 1 and r1["actualIssuesUpdated"] == 0
    by_repo = {row["repository"]: row for row in r1["repositories"]}
    assert by_repo["garrytan/gstack"]["outcome"] == "held"
    assert by_repo["ruvnet/ruflo"]["outcome"] == "held"
    assert by_repo["t3dotgg/tstack"]["outcome"] == "created"
    assert len(r1["knownLegacyHolds"]) == 3
    # Held repositories are surfaced, never silently dropped.
    warnings = [ln for ln in capsys.readouterr().out.splitlines()
                if ln.startswith("::warning title=upstream-watcher held repository::")]
    assert len(warnings) == 2
    gstack_warning = next(w for w in warnings if "garrytan/gstack" in w)
    ruflo_warning = next(w for w in warnings if "ruvnet/ruflo" in w)
    assert "#2203" in gstack_warning and "#2226" in gstack_warning
    assert "#1833" in ruflo_warning
    assert "@v1.92.0.0," in gstack_warning or "@v1.92.0.0;" in gstack_warning
    assert "@v3.68.0," in ruflo_warning or "@v3.68.0;" in ruflo_warning
    assert not any("t3dotgg/tstack" in w for w in warnings)
    for num, before in legacy_before.items():
        after = next(r for r in runner.issues if r["number"] == num)
        assert after == before

    # Run 2: idempotent noop on native repo, legacy holds still untouched
    runner.writes.clear()
    report2_path = tmp_path / "r2.json"
    code2 = watcher.main(["--child-mode", "batch", "--apply", "--scheduled-repo-envelope", "--report", str(report2_path)])
    assert code2 == 0
    r2 = json.loads(report2_path.read_text(encoding="utf-8"))
    assert r2["actualIssuesCreated"] == 0 and r2["actualIssuesUpdated"] == 0
    assert {row["repository"]: row["outcome"] for row in r2["repositories"]} == {
        "garrytan/gstack": "held",
        "ruvnet/ruflo": "held",
        "t3dotgg/tstack": "noop",
    }
    assert runner.writes == []

    # Manual (non-scheduled) apply stays plan-only and prints no held warnings.
    capsys.readouterr()
    monkeypatch.setenv("GITHUB_EVENT_NAME", "workflow_dispatch")
    code3 = watcher.main(["--child-mode", "batch", "--apply", "--report", str(tmp_path / "r3.json")])
    assert code3 == 4  # reached the plan-only apply hold
    assert "upstream-watcher held repository" not in capsys.readouterr().out
    assert runner.writes == []


# 4) Renamed upstream skills (nameDrift) & 5) missing upstream content (404 linkLiveness, 410 unavailable, unexpected error -> exit 3)
def test_namedrift_and_404_liveness_preserved_and_410_unavailable_nonblocking(monkeypatch, tmp_path):
    authority = {
        "owner/alpha": {
            "id": "owner/alpha", "suiteRef": None,
            "links": {"github": "https://github.com/owner/alpha"},
            "suiteComponents": ["owner/investigate", "owner/renamed"],
            "upstream": {"repo": "owner/alpha", "version": "v1.0.0"},
        },
        "owner/investigate": {
            "id": "owner/investigate", "suiteRef": "owner/alpha",
            "links": {"github": "https://github.com/owner/alpha/blob/main/investigate/SKILL.md"},
        },
        "owner/renamed": {
            "id": "owner/renamed", "suiteRef": "owner/alpha",
            "links": {"github": "https://github.com/owner/alpha/blob/main/renamed/SKILL.md"},
        },
        "owner/gone": {
            "id": "owner/gone", "suiteRef": None,
            "links": {"github": "https://github.com/owner/gone"},
            "suiteComponents": ["owner/gone-leaf"],
            "upstream": {"repo": "owner/gone", "version": "v1.0.0"},
        },
    }
    monkeypatch.setattr(watcher, "_build_registry_map", lambda: authority)
    monkeypatch.setattr(watcher, "iter_suite_skills", lambda: [
        (None, authority["owner/alpha"]),
        (None, authority["owner/gone"]),
    ])

    def fake_fetch_json(url, **kwargs):
        if "owner/gone" in url:
            raise GitHubFetchError("HTTP 410 Gone", status=410)
        if url.endswith("/releases/latest"):
            return {"tag_name": "v2.0.0", "published_at": "2026-11-24T00:00:00Z",
                    "html_url": "https://github.com/owner/alpha/releases/tag/v2.0.0"}
        raise AssertionError(f"unexpected fetch_json: {url}")

    monkeypatch.setattr(watcher, "fetch_json", fake_fetch_json)
    monkeypatch.setattr(watcher, "fetch_component_diff", lambda *a: ([], []))
    monkeypatch.setattr(
        watcher, "check_component_liveness",
        lambda comps, rm: [{
            "skillId": "owner/investigate",
            "url": "https://github.com/owner/alpha/blob/main/investigate/SKILL.md",
            "rawUrl": "https://raw.githubusercontent.com/owner/alpha/main/investigate/SKILL.md",
            "status": 404,
        }],
    )
    monkeypatch.setattr(
        watcher, "check_name_drift",
        lambda comps, rm: [{
            "skillId": "owner/renamed",
            "registrySlug": "renamed",
            "upstreamName": "renamed-new",
            "sanitizedName": "renamed-new",
            "fixCommand": "gaia dev rename owner/renamed owner/renamed-new",
        }],
    )

    gh = FakeGh()
    monkeypatch.setattr(watcher, "LiveGh", lambda: gh)
    monkeypatch.setenv("GITHUB_EVENT_NAME", "schedule")
    monkeypatch.setenv("STEWARD_ISSUE_HYGIENE_V2", "true")
    monkeypatch.delenv("GAIA_CHALLENGE_WATCH_ENABLED", raising=False)
    report_path = tmp_path / "r.json"
    code = watcher.main(["--child-mode", "batch", "--apply", "--scheduled-repo-envelope", "--report", str(report_path)])
    assert code == 0
    rep = json.loads(report_path.read_text(encoding="utf-8"))
    assert rep["actualIssuesCreated"] == 1
    assert len(rep["unavailable"]) == 1 and rep["unavailable"][0]["reason"] == "permanent"
    finding = rep["repositories"][0]["payload"]["findings"][0]
    assert finding["linkLiveness"][0]["status"] == 404
    assert finding["nameDrift"][0]["sanitizedName"] == "renamed-new"

    # Re-run with same observations -> noop
    gh.writes.clear()
    code2 = watcher.main(["--child-mode", "batch", "--apply", "--scheduled-repo-envelope", "--report", str(report_path)])
    assert code2 == 0 and gh.writes == []


def test_unexpected_poll_error_exits_3_zero_writes(monkeypatch, tmp_path):
    authority = {"owner/a": {"id": "owner/a", "links": {"github": "https://github.com/owner/a"}}}
    monkeypatch.setattr(watcher, "_build_registry_map", lambda: authority)
    monkeypatch.setattr(watcher, "iter_suite_skills", lambda: [(None, authority["owner/a"])])
    monkeypatch.setattr(watcher, "_poll_suite", lambda *a: (_ for _ in ()).throw(RuntimeError("unexpected parser crash")))
    gh = FakeGh()
    monkeypatch.setattr(watcher, "LiveGh", lambda: gh)
    monkeypatch.setenv("GITHUB_EVENT_NAME", "schedule")
    monkeypatch.setenv("STEWARD_ISSUE_HYGIENE_V2", "true")
    monkeypatch.delenv("GAIA_CHALLENGE_WATCH_ENABLED", raising=False)
    report_path = tmp_path / "err.json"
    code = watcher.main(["--child-mode", "batch", "--apply", "--scheduled-repo-envelope", "--report", str(report_path)])
    assert code == 3 and gh.writes == []
    rep = json.loads(report_path.read_text(encoding="utf-8"))
    assert rep["unknownEvidence"][0]["source"] == "github-poll"


# 6) Ambiguous/conflicting identities fail closed with exit 3 and zero writes
def test_ambiguous_or_conflicting_identities_fail_closed_exit_3_zero_writes():
    authority = {
        "owner/a": {"id": "owner/a", "links": {"github": "https://github.com/owner/repo"}},
        "owner/other": {"id": "owner/other", "links": {"github": "https://github.com/owner/other"}},
    }
    # 6a. sourceUrl mismatch vs registry authority
    bad_source = _finding("owner/a", "owner/other", "v2.0.0")
    gh = FakeGh()
    rep, code = rb.run_repository_batch([bad_source], gh, True, authority,
                                        index_loader=lambda: {"byId": {}, "bySlug": {}}, policy={}, plan_only=False)
    assert code == 3 and gh.writes == [] and rep["unknownEvidence"]

    # 6b. conflicting duplicate incoming findings
    f1 = _finding("owner/a", "owner/repo", "v2.0.0")
    f2 = _finding("owner/a", "owner/repo", "v2.1.0")
    rep, code = rb.run_repository_batch([f1, f2], FakeGh(), True, authority,
                                        index_loader=lambda: {"byId": {}, "bySlug": {}}, policy={}, plan_only=False)
    assert code == 3 and rep["unknownEvidence"]

    # 6c. out-of-scope skillId inside existing open envelope
    bad_env = {
        "format": wire.FORMAT, "envelopeVersion": wire.VERSION, "payloadVersion": 3,
        "repository": "owner/repo",
        "findings": [{
            "payloadVersion": 2, "skillId": "owner/other", "previousVersion": "v1", "newVersion": "v2.0.0",
            "releasedAt": "2026-11-24T00:00:00Z", "sourceUrl": "https://github.com/owner/repo/releases/tag/v2.0.0",
            "mode": "version-only", "componentAdds": [], "componentRemoves": [],
            "linkLiveness": [], "nameDrift": [], "candidates": [],
        }],
    }
    bad_env["findings"][0] = wire.seal(bad_env["findings"][0])
    bad_env = wire.seal(bad_env)
    gh_bad = FakeGh([{
        "number": 88, "state": "open", "title": "[upstream] owner/repo → v2.0.0",
        "body": "<!-- gaia-upstream-payload\n" + json.dumps(bad_env) + "\n-->",
        "labels": ["upstream:release"],
    }])
    rep, code = rb.run_repository_batch([f1], gh_bad, True, authority,
                                        index_loader=lambda: {"byId": {}, "bySlug": {}}, policy={}, plan_only=False)
    assert code == 3 and gh_bad.writes == []

    # 6d. ambiguous closed history (corrupt closed payload for same repo/version)
    gh_closed = FakeGh([{
        "number": 89, "state": "closed", "title": "[upstream] owner/repo → v2.0.0",
        "body": "corrupt closed body", "labels": ["upstream:release"],
    }])
    rep, code = rb.run_repository_batch([f1], gh_closed, True, authority,
                                        index_loader=lambda: {"byId": {}, "bySlug": {}}, policy={}, plan_only=False)
    assert code == 3 and gh_closed.writes == []

    # 6e. #2278 incomplete issue list
    bad_runner = ConnectionRunner(mixedRows(), counts=[(217, 6)] * 20, open_count=226)
    rep, code = rb.run_repository_batch([f1], LiveGh(runner=bad_runner), True, authority,
                                        index_loader=lambda: {"byId": {}, "bySlug": {}}, policy={}, plan_only=False)
    assert code == 3 and bad_runner.writes == []


def test_held_repository_warning_escapes_and_skips_noop(capsys):
    watcher.warnHeldRepositories({"repositories": [
        {"repository": "owner/a%b\nx", "outcome": "held", "action": "create",
         "knownLegacyHolds": [{"issue": 9}],
         "findings": [{"skillId": "owner/a", "newVersion": "v2", "action": "update"}]},
        {"repository": "owner/noop", "outcome": "held", "action": "noop", "knownLegacyHolds": [], "findings": []},
        {"repository": "owner/ok", "outcome": "created", "action": "create", "knownLegacyHolds": [], "findings": []},
    ]})
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1
    assert lines[0].startswith("::warning title=upstream-watcher held repository::owner/a%25b%0Ax is held")
    assert "#9" in lines[0] and "owner/a@v2;" in lines[0]


def test_held_repository_warning_omits_noop_member_versions(capsys):
    watcher.warnHeldRepositories({"repositories": [
        {"repository": "owner/r", "outcome": "held", "action": "create", "knownLegacyHolds": [],
         "findings": [{"skillId": "owner/old", "newVersion": "v1", "action": "noop"},
                      {"skillId": "owner/new", "newVersion": "v2", "action": "update"}]},
    ]})
    out = capsys.readouterr().out
    assert "owner/new@v2" in out and "owner/old@v1" not in out


# 7) CLI bounds & workflow Bash step contracts
@pytest.mark.parametrize("bad_args", [
    ["--scheduled-repo-envelope"],  # dry-run without --apply
    ["--scheduled-repo-envelope", "--apply"],  # default child-mode is fanout
    ["--scheduled-repo-envelope", "--child-mode", "fanout", "--apply"],
    ["--scheduled-repo-envelope", "--child-mode", "batch", "--apply", "--staging", "weekly", "--staging-journal", "j.json"],
    ["--scheduled-repo-envelope", "--child-mode", "batch", "--apply", "--reset-records", "owner/a"],
    ["--scheduled-repo-envelope", "--child-mode", "batch", "--apply", "--escalate", "owner/a:row"],
    ["--scheduled-repo-envelope", "--child-mode", "batch", "--apply", "--challenge-only"],
    ["--scheduled-repo-envelope", "--child-mode", "batch", "--apply", "--challenge-watch"],
    ["--scheduled-repo-envelope", "--child-mode", "batch", "--apply", "--scheduled-legacy-fanout"],
    ["--scheduled-repo-envelope", "--child-mode", "batch", "--apply", "--skill", "garrytan/gstack"],
])
def test_scheduled_repo_envelope_rejects_invalid_cli_combinations(monkeypatch, bad_args):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "schedule")
    monkeypatch.delenv("GAIA_CHALLENGE_WATCH_ENABLED", raising=False)
    monkeypatch.setenv("STEWARD_ISSUE_HYGIENE_V2", "true")
    monkeypatch.setattr(watcher, "_build_registry_map", lambda: (_ for _ in ()).throw(AssertionError("should not poll")))
    assert watcher.main(bad_args) == 1


@pytest.mark.parametrize("event_name", [None, "workflow_dispatch"])
def test_scheduled_repo_envelope_requires_schedule_event(monkeypatch, event_name):
    if event_name is None:
        monkeypatch.delenv("GITHUB_EVENT_NAME", raising=False)
    else:
        monkeypatch.setenv("GITHUB_EVENT_NAME", event_name)
    monkeypatch.setenv("STEWARD_ISSUE_HYGIENE_V2", "true")
    monkeypatch.delenv("GAIA_CHALLENGE_WATCH_ENABLED", raising=False)
    monkeypatch.setattr(watcher, "_build_registry_map", lambda: (_ for _ in ()).throw(AssertionError("should not poll")))
    assert watcher.main(["--child-mode", "batch", "--apply", "--scheduled-repo-envelope"]) == 1


@pytest.mark.parametrize("v2_val", [None, "", "false"])
def test_scheduled_repo_envelope_requires_v2_env_gate(monkeypatch, v2_val):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "schedule")
    if v2_val is None:
        monkeypatch.delenv("STEWARD_ISSUE_HYGIENE_V2", raising=False)
    else:
        monkeypatch.setenv("STEWARD_ISSUE_HYGIENE_V2", v2_val)
    monkeypatch.delenv("GAIA_CHALLENGE_WATCH_ENABLED", raising=False)
    monkeypatch.setattr(watcher, "_build_registry_map", lambda: (_ for _ in ()).throw(AssertionError("should not poll")))
    assert watcher.main(["--child-mode", "batch", "--apply", "--scheduled-repo-envelope"]) == 1


def test_scheduled_repo_envelope_rejects_challenge_watch_env_gate(monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "schedule")
    monkeypatch.setenv("STEWARD_ISSUE_HYGIENE_V2", "true")
    monkeypatch.setenv("GAIA_CHALLENGE_WATCH_ENABLED", "true")
    monkeypatch.setattr(watcher, "_build_registry_map", lambda: (_ for _ in ()).throw(AssertionError("should not poll")))
    assert watcher.main(["--child-mode", "batch", "--apply", "--scheduled-repo-envelope"]) == 1


def test_workflow_step_contracts_for_schedule_and_manual_dispatch(tmp_path):
    doc = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    steps = doc["jobs"]["watcher"]["steps"]
    fetch_step = next(s for s in steps if s.get("name") == "Fetch pinned historical authority commit")
    assert "if" not in fetch_step, "schedule runs need historicalAuthorityCommit for legacy holds"

    run_script = next(s for s in steps if s.get("name") == "Run upstream watcher")["run"]

    def invoke(event: str, extra_env: dict[str, str]):
        return subprocess.run(
            ["bash", "-c", 'python() { printf "%s\\n" "$@"; };\n' + run_script],
            cwd=tmp_path,
            env={
                "PATH": os.environ["PATH"],
                "EVENT_NAME": event,
                "INPUT_APPLY": "false",
                "INPUT_ESCALATE": "",
                "INPUT_SKILL_ID": "",
                "INPUT_CHILD_MODE": "fanout",
                "INPUT_STAGING": "inherit",
                "INPUT_STAGING_BOOTSTRAP": "false",
                "STAGING_VAR": "off",
                "STAGING_INITIALIZED": "",
                "V2_ENABLED": "",
                **extra_env,
            },
            capture_output=True, text=True, check=False,
        )

    # schedule without STEWARD_ISSUE_HYGIENE_V2 keeps deployed legacy fanout untouched
    sched_legacy = invoke("schedule", {"STAGING_VAR": "", "V2_ENABLED": ""})
    assert sched_legacy.returncode == 0, sched_legacy.stdout + sched_legacy.stderr
    assert sched_legacy.stdout.splitlines() == [
        "scripts/upstream_watcher/watcher.py", "--child-mode", "fanout", "--apply",
        "--report", "generated-output/upstream-watcher-report.json", "--scheduled-legacy-fanout",
    ]

    # schedule + staging=off + STEWARD_ISSUE_HYGIENE_V2=true activates repository-envelope mode
    sched_v2 = invoke("schedule", {"STAGING_VAR": "", "V2_ENABLED": "true"})
    assert sched_v2.returncode == 0, sched_v2.stdout + sched_v2.stderr
    assert sched_v2.stdout.splitlines() == [
        "scripts/upstream_watcher/watcher.py", "--child-mode", "batch", "--apply",
        "--report", "generated-output/upstream-watcher-report.json", "--scheduled-repo-envelope",
    ]

    # schedule + staging=weekly stays refused with exit 1
    sched_weekly = invoke("schedule", {"STAGING_VAR": "weekly", "V2_ENABLED": "true"})
    assert sched_weekly.returncode == 1

    # manual workflow_dispatch batch --apply without V2 stays refused with exit 1
    disp_no_v2 = invoke("workflow_dispatch", {"INPUT_CHILD_MODE": "batch", "INPUT_APPLY": "true"})
    assert disp_no_v2.returncode == 1

    # manual workflow_dispatch batch --apply with V2 never passes --scheduled-repo-envelope
    disp_v2 = invoke("workflow_dispatch", {"INPUT_CHILD_MODE": "batch", "INPUT_APPLY": "true", "V2_ENABLED": "true"})
    assert disp_v2.returncode == 0
    assert "--scheduled-repo-envelope" not in disp_v2.stdout
