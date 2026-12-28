"""The real upstream-approve.yml steps, run offline on real sibling suites (#2512).

Each test copies the real records of one sibling family into a temporary checkout, plans the shared
umbrella with the real planner, then runs the workflow's own step scripts with a fake gh. The
question is always the same: does approving one named suite touch or approve another one?
Every suite is approved once and checked against the next sibling. All ordered pairs are covered
without a shell in tests/upstream_watcher/test_repo_envelope_real_siblings_2512.py.
"""
import json
import os
from pathlib import Path
import shutil

import pytest

from scripts.upstream_watcher import approval, envelope, repository_batch
from scripts.upstream_watcher.finder import compute_finding
from test_repository_envelope_workflow import _approve_step, fixture_tree, phase
from test_upstream_approve_workflow import run_step, world

ROOT = Path(__file__).resolve().parents[1]
LEGACY = json.loads((ROOT / "tests/upstream_watcher/fixtures/legacy_issues_2512.json").read_text())["issues"]
FAMILIES = {
    "garrytan/gstack": ("garrytan/garrytan", "garrytan/gstack"),
    "ruvnet/ruflo": ("ruvnet/dual-mode", "ruvnet/flow-nexus", "ruvnet/github-suite",
                     "ruvnet/reasoningbank", "ruvnet/ruflo", "ruvnet/ruflo-v3"),
}
VERSION = "v99.0.0"
NUMBER = 100


class NoIssues:
    child_state = None  # the planner only passes it on; with no rows it is never called

    def list_issues(self, *args, **kwargs):
        return []


@pytest.fixture(scope="module")
def authority():
    return approval.named_authority()


@pytest.fixture(scope="module")
def registryIndex():
    return repository_batch.prechecks.load_registry_index()


@pytest.fixture
def checkout(tmp_path, authority, registryIndex):
    """``checkout(repo)`` returns the temporary root, the umbrella issue and its findings by suite."""
    def make(repo):
        root = fixture_tree(tmp_path)[0]
        shutil.rmtree(root / "registry/named/fixture")
        for name in (*FAMILIES[repo], "garrytan/gbrain"):  # gbrain: a real suite of neither family
            target = root / f"registry/named/{name}.md"
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / f"registry/named/{name}.md", target)
        findings = [{**compute_finding(authority[name], {
            "tag_name": VERSION, "published_at": "2026-12-20T00:00:00Z",
            "html_url": f"https://github.com/{repo}/releases/tag/{VERSION}"}),
            "mode": "version-only", "componentAdds": [], "componentRemoves": [], "linkLiveness": [], "nameDrift": []}
            for name in FAMILIES[repo]]
        report, code = repository_batch.run_repository_batch(
            findings, NoIssues(), False, authority, index_loader=lambda: registryIndex)
        assert code == 0
        payload = report["repositories"][0]["payload"]
        issue = {"number": NUMBER, "state": "open", "title": envelope.title(payload), "body": envelope.render(payload),
                 "labels": [{"name": "upstream:release"}, {"name": "upstream:approved"}]}
        return root, issue, {f["skillId"]: f for f in payload["findings"]}
    return make


def selectors(root, finding):
    return {"EVENT_NAME": "workflow_dispatch", "INPUT_REFIRE": "false", "ISSUE_NUMBER": str(NUMBER),
            "NAMED_SKILL_ID": finding["skillId"], "FINDING_SHA256": finding["payloadSha256"],
            "APPROVED_SOURCE_URL": finding["sourceUrl"], "REPO": "gaia-research/gaia-skill-tree",
            "PYTHONPATH": os.pathsep.join([str(root), str(ROOT / "src")]), "GAIA_OPERATOR_OVERRIDE": "1"}


def approvalComments(digest):
    return {str(NUMBER): [{"id": 1, "body": approval.approval_marker(digest),
                           "user": {"login": "github-actions[bot]", "type": "Bot"}}]}


def step(tmp_path, tag, name, root, worldData, env):
    return run_step(phase(tmp_path, tag), _approve_step(name), worldData, env, cwd=root)


def recordBytes(root):
    return {path.relative_to(root / "registry/named").with_suffix("").as_posix(): path.read_bytes()
            for path in (root / "registry/named").rglob("*.md")}


@pytest.mark.parametrize("repo,approved", [(repo, name) for repo, names in FAMILIES.items() for name in names])
def test_the_workflow_syncs_only_the_approved_suite_and_refuses_its_sibling(tmp_path, checkout, repo, approved):
    root, issue, findings = checkout(repo)
    assert set(findings) == set(FAMILIES[repo])
    env = selectors(root, findings[approved])
    before = recordBytes(root)

    chosen = step(tmp_path, "extract", "Extract payload from issue body", root, world(issue), env)
    assert chosen.code == 0, chosen.output
    assert chosen.outputs["skill_id"] == approved and chosen.outputs["envelope_findings"] == str(len(findings))
    digest = chosen.outputs["payload_sha256"]
    assert digest == findings[approved]["payloadSha256"]

    recorded = step(tmp_path, "approve", "Check approval covers this payload", root, world(issue),
                    {**env, "PAYLOAD_SHA": digest, "IS_ENVELOPE": "true", "EVENT_BODY": ""})
    assert recorded.code == 0, recorded.output
    written = [" ".join(call) for call in recorded.calls if call[:2] == ["issue", "comment"]]
    assert len(written) == 1 and digest in written[0]
    assert not any(f["payloadSha256"] in written[0] for name, f in findings.items() if name != approved)

    comments = approvalComments(digest)
    again = step(tmp_path, "reverify", "Re-verify approval before sync", root, world(issue, comment_rows=comments),
                 {**env, "IS_ENVELOPE": "true", "PAYLOAD_SHA": digest})
    assert again.code == 0, again.output
    names = FAMILIES[repo]
    sibling = findings[names[(names.index(approved) + 1) % len(names)]]
    refused = step(tmp_path, "sibling", "Re-verify approval before sync", root, world(issue, comment_rows=comments),
                   {**selectors(root, sibling), "IS_ENVELOPE": "true", "PAYLOAD_SHA": sibling["payloadSha256"]})
    assert refused.code != 0 and "Traceback" not in refused.output
    assert "no approval record covers this payload" in refused.output

    synced = step(tmp_path, "sync", "Run gaia dev sync-upstream", root, world(issue),
                  {**env, "SKILL_ID": chosen.outputs["skill_id"], "NEW_VERSION": chosen.outputs["new_version"],
                   "SOURCE_URL": chosen.outputs["source_url"], "RELEASED_AT": chosen.outputs["released_at"],
                   "MODE": chosen.outputs["mode"]})
    assert synced.code == 0, synced.output
    after = recordBytes(root)
    assert {name for name in after if after[name] != before.get(name)} == {approved}
    assert VERSION in after[approved].decode()


@pytest.mark.parametrize("repo", sorted(FAMILIES))
def test_the_workflow_refuses_a_digest_borrowed_from_a_sibling(tmp_path, checkout, repo):
    root, issue, findings = checkout(repo)
    first, second = (findings[name] for name in FAMILIES[repo][:2])
    for tag, env in (("id", {**selectors(root, first), "NAMED_SKILL_ID": second["skillId"]}),
                     ("digest", {**selectors(root, first), "FINDING_SHA256": second["payloadSha256"]}),
                     ("none", {**selectors(root, first), "NAMED_SKILL_ID": ""}),
                     ("label", {**selectors(root, first), "EVENT_NAME": "issues"})):
        refused = step(tmp_path, f"borrow-{tag}", "Extract payload from issue body", root, world(issue), env)
        assert refused.code != 0 and "skill_id" not in refused.outputs, tag
        assert "Traceback" not in refused.output


@pytest.mark.parametrize("repo,number", [("garrytan/gstack", 2203), ("garrytan/gstack", 2226),
                                         ("garrytan/gstack", 2168), ("garrytan/gstack", 2169)])
def test_the_workflow_refuses_while_a_real_legacy_issue_is_there(tmp_path, checkout, repo, number):
    root, issue, findings = checkout(repo)
    approved = findings[repo]
    legacy = next(row for row in LEGACY if row["number"] == number)
    legacy = {**legacy, "labels": [{"name": name} for name in legacy["labels"]]}
    refused = step(tmp_path, "held", "Re-verify approval before sync", root,
                   world(issue, legacy, comment_rows=approvalComments(approved["payloadSha256"])),
                   {**selectors(root, approved), "IS_ENVELOPE": "true", "PAYLOAD_SHA": approved["payloadSha256"]})
    assert refused.code != 0 and "migration hold" in refused.output and "Traceback" not in refused.output
