"""A version 3 repository envelope is judged finding by finding, or not at all."""
import json

import pytest

from gaia_cli.steward.issuehygiene.reconcile import payloadDigest
from scripts.upstream_watcher.approval import canonical_hash
from scripts.upstream_watcher.envelope import FORMAT, seal, title
from tests.steward.issuehygiene.test_b_reconcile import (
    censusOf, childRow, item, mkRow, policyFor, run, skill, umbrellaRow, writeNamed,
)

REPO = "acme/tools"
ONE = "acme/tools"
TWO = "acme/extras"


def finding(skillId=ONE, version="v2.0.0", **changes):
    return seal({
        "payloadVersion": 2, "skillId": skillId, "previousVersion": None, "newVersion": version,
        "releasedAt": "2026-11-17T12:26:44Z", "sourceUrl": f"https://github.com/Acme/Tools/releases/tag/{version}",
        "mode": "components", "componentAdds": [], "componentRemoves": [], "linkLiveness": [], "nameDrift": [],
        "candidates": [], "findingType": "update", **changes})


def candidate(slug="new-skill", **changes):
    return {"id": f"{REPO}:{slug}", "slug": slug, "suggestedId": f"acme/{slug}", "status": "new", "child": None, **changes}


def envelope(*findings, **changes):
    return seal({"format": FORMAT, "envelopeVersion": 2, "payloadVersion": 3, "repository": REPO,
                 "findings": list(findings), **changes})


def row(payload, number=50, titled=None, version="v2.0.0"):
    body = "## Upstream repository release findings\n\n<!-- gaia-upstream-payload\n" + json.dumps(payload) + "\n-->\n"
    return mkRow(number, titled or f"[upstream] {REPO} → {version}", body, labels=("upstream:release",))


def record(root, skillId=ONE, version="v2.0.0", components=("acme/hammer",), extra="", upstream="acme/tools"):
    writeNamed(root, skillId, skill(skillId, extra=(
        "suiteComponents:\n" + "".join(f"  - {name}\n" for name in components)
        + "upstream:\n" + (f"  repo: {upstream}\n" if upstream else "") + f"  version: {version}\n" + extra)))


def judged(root, payload, *others, **kwargs):
    return item(run(censusOf([row(payload, **kwargs), *others]), root, policyFor()), 50)


def refused(result, *reasons):
    assert (result["ruleId"], result["authority"], result["proposedTransition"]["action"]) == (None, "B", "keep")
    assert set(reasons) <= set(result["notProven"]), result["notProven"]


def test_an_unresolved_candidate_inside_a_finding_is_not_proven(tmp_path):
    """The fault: only the title's version was compared, so this umbrella was proven closable."""
    record(tmp_path)
    refused(judged(tmp_path, envelope(finding(candidates=[candidate()]))),
            "acme/tools:candidate-unresolved:acme/tools:new-skill")


def test_a_component_add_is_looked_up_in_the_findings_own_suite(tmp_path):
    record(tmp_path)
    record(tmp_path, TWO, components=("acme/saw",))
    refused(judged(tmp_path, envelope(finding(TWO, componentAdds=["hammer"]), finding())),
            "acme/extras:component-add-unresolved:hammer")


def test_every_finding_needs_its_own_record_at_its_own_version(tmp_path):
    record(tmp_path)
    payload = envelope(finding(TWO), finding())
    refused(judged(tmp_path, payload), "acme/extras:suite-record-missing")
    record(tmp_path, TWO, version="v1.0.0")
    refused(judged(tmp_path, payload), "acme/extras:registry-version-differs")
    record(tmp_path, TWO, extra="installable: false\n")
    refused(judged(tmp_path, payload), "acme/extras:suite-frozen")


def test_a_fully_resolved_envelope_is_proven(tmp_path):
    record(tmp_path)
    record(tmp_path, TWO, version="v3.0.0", components=("acme/saw",))
    payload = envelope(
        finding(TWO, "v3.0.0", componentAdds=["saw", "acme/extras"]),
        finding(componentAdds=["hammer"], candidates=[candidate("a", status="present"), candidate("b", status="rejected")]))
    result = judged(tmp_path, payload, titled=title(payload))
    assert (result["ruleId"], result["authority"], result["notProven"]) == ("A2-umbrella-synced", "A", [])
    assert result["original"]["candidate"]["findings"] == payload["findings"]


def without(payload, key):
    return seal({k: v for k, v in payload.items() if k != key})


@pytest.mark.parametrize("payload, reason", [
    (envelope(), "envelope-has-no-findings"),
    (envelope(findings={}), "envelope-malformed"),
    (envelope(envelopeVersion=3), "envelope-malformed"),
    (envelope(finding(), format="other"), "envelope-malformed"),
    (envelope(finding(), repository="Acme/Tools"), "envelope-malformed"),
    (envelope(finding(), componentAdds=5), "envelope-malformed"),
    (without(envelope(finding()), "payloadVersion"), "envelope-malformed"),
    (without(envelope(finding()), "envelopeVersion"), "envelope-malformed"),
    (envelope(finding(), candidateRecords={"chunks": 1, "rows": 1, "sha256": "0" * 64}), "envelope-rows-stored-elsewhere"),
    (envelope(finding(rowStorage="repository-records-v1")), "envelope-finding-1-rows-stored-elsewhere"),
    (envelope("text"), "envelope-finding-1-not-an-object"),
    (envelope(finding(payloadVersion=3)), "envelope-finding-1-unknown-version"),
    (envelope(finding(skillId=None)), "envelope-finding-1-skill-id-malformed"),
    (envelope(finding(newVersion="")), "envelope-finding-1-release-version-missing"),
    (envelope(finding(sourceUrl="https://github.com/other/tools/releases/tag/v2.0.0")), "envelope-finding-1-source-is-not-this-release"),
    (envelope(finding(sourceUrl="https://github.com/acme/tools/releases/tag/v1")), "envelope-finding-1-source-is-not-this-release"),
    (envelope(finding(componentAdds=None)), "envelope-finding-1-component-changes-malformed"),
    (envelope(finding(componentRemoves=[1])), "envelope-finding-1-component-changes-malformed"),
    (envelope(without(finding(), "candidates")), "envelope-finding-1-candidates-malformed"),
    (envelope(finding(candidates=[{"id": 1}])), "envelope-finding-1-candidates-malformed"),
    (envelope({**finding(), "releasedAt": "edited"}), "envelope-finding-1-digest-mismatch"),
    ({**envelope(finding()), "payloadSha256": "0" * 64}, "envelope-digest-mismatch"),
    (envelope(finding(), finding()), "envelope-names-a-skill-twice"),
    (envelope(finding(TWO), "text"), "envelope-finding-2-not-an-object"),
])
def test_an_envelope_that_cannot_be_read_in_full_is_not_proven(tmp_path, payload, reason):
    record(tmp_path)
    record(tmp_path, TWO)
    refused(judged(tmp_path, payload), reason)


@pytest.mark.parametrize("version", [0, 4, "2", "3", True, 2.0, [3]])
def test_an_unknown_payload_version_is_not_proven(tmp_path, version):
    record(tmp_path)
    payload = {"payloadVersion": version, "skillId": ONE, "newVersion": "v2.0.0", "componentAdds": [], "candidates": []}
    refused(judged(tmp_path, payload), "payload-version-unknown")


def test_the_title_must_name_the_envelope_repository(tmp_path):
    record(tmp_path)
    refused(judged(tmp_path, envelope(finding()), titled="[upstream] other/tools → v2.0.0"),
            "envelope-names-another-repository-than-the-title")


def test_an_unreadable_record_of_any_finding_is_not_evaluated(tmp_path):
    record(tmp_path)
    writeNamed(tmp_path, TWO, "---\nid: [\n---\n")
    result = judged(tmp_path, envelope(finding(TWO), finding()))
    assert (result["state"], result["unknowns"]) == ("not-evaluated", ["registry-unreadable:acme/extras"])


@pytest.mark.parametrize("payload", [envelope(finding(candidates=[candidate()])),
                                     {"payloadVersion": 9, "skillId": ONE, "newVersion": "v2.0.0", "findings": []}])
def test_supersession_never_covers_a_payload_it_cannot_compare(tmp_path, payload):
    record(tmp_path)
    newer = umbrellaRow(51, REPO, "v3.0.0")
    refused(judged(tmp_path, payload, newer), "component-adds-unknown")
    older = item(run(censusOf([umbrellaRow(49, REPO, "v1.0.0", adds=["saw"]), row(payload)]), tmp_path, policyFor()), 49)
    refused(older, "component-adds-unknown")


def test_an_envelope_never_counts_as_a_repeat_of_a_closed_batch(tmp_path):
    record(tmp_path)
    payload = envelope(finding(candidates=[candidate()]), componentAdds=[], candidates=[])
    closed = {**row(payload, number=40), "state": "closed", "stateReason": "completed", "closedAt": "2026-10-01T00:00:00Z"}
    result = item(run(censusOf([row(payload)], closed=[closed]), tmp_path, policyFor()), 50)
    refused(result, "envelope-malformed")
    assert not any(reason.startswith("closed-umbrella-duplicate") for reason in result["notProven"])


def test_a_child_of_an_envelope_keeps_it_open(tmp_path):
    record(tmp_path)
    child = childRow(60, "acme/new-skill", "https://github.com/acme/tools/blob/v2/new-skill/SKILL.md", parent=50)
    refused(judged(tmp_path, envelope(finding(candidates=[candidate(child=60)])), child),
            "open-children:1", "acme/tools:candidate-unresolved:acme/tools:new-skill")


def test_the_digest_is_the_watchers_own():
    payload = envelope(finding(candidates=[candidate(note="→ é")]))
    assert payloadDigest(payload) == canonical_hash(payload) == payload["payloadSha256"]


def test_a_finding_for_a_suite_of_another_repository_is_not_proven(tmp_path):
    record(tmp_path)
    record(tmp_path, "other/suite", upstream="other/suite")
    payload = envelope(finding("other/suite"))
    refused(judged(tmp_path, payload), "other/suite:suite-record-tracks-another-repository")
    # The title repository's own record is not needed for that verdict.
    (tmp_path / "registry/named/acme/tools.md").unlink()
    refused(judged(tmp_path, payload), "other/suite:suite-record-tracks-another-repository")


def test_a_suite_record_without_an_upstream_repository_is_not_proven(tmp_path):
    record(tmp_path, upstream=None)
    refused(judged(tmp_path, envelope(finding())), "acme/tools:suite-record-names-no-upstream-repository")
    record(tmp_path, upstream="Acme/Tools")
    assert judged(tmp_path, envelope(finding()))["ruleId"] == "A2-umbrella-synced"


@pytest.mark.parametrize("titled", ["v9.9.9", "repository-envelope-v2"])
def test_the_title_must_name_the_findings_release(tmp_path, titled):
    record(tmp_path)
    refused(judged(tmp_path, envelope(finding()), version=titled), "envelope-title-names-another-release")


def test_different_releases_need_the_watchers_label_in_the_title(tmp_path):
    record(tmp_path)
    record(tmp_path, TWO, version="v3.0.0")
    payload = envelope(finding(TWO, "v3.0.0"), finding())
    refused(judged(tmp_path, payload, version="v3.0.0"), "envelope-title-names-another-release")
    assert judged(tmp_path, payload, version="repository-envelope-v2")["ruleId"] == "A2-umbrella-synced"


@pytest.mark.parametrize("version", [1, 2])
@pytest.mark.parametrize("field", ["findings", "envelopeVersion"])
def test_an_envelope_relabelled_as_an_older_version_is_not_proven(tmp_path, version, field):
    record(tmp_path)
    whole = envelope(finding(candidates=[candidate()]), payloadVersion=version, candidates=[])
    refused(judged(tmp_path, whole), "payload-version-unknown")
    single = {"payloadVersion": version, "skillId": ONE, "newVersion": "v2.0.0", "candidates": [], field: whole[field]}
    refused(judged(tmp_path, single), "payload-version-unknown")


def oneRelease(version, removes):
    head = {} if version is None else {"payloadVersion": version}
    return {**head, "skillId": ONE, "newVersion": "v2.0.0", "componentAdds": [], "candidates": [], "componentRemoves": removes}


@pytest.mark.parametrize("version", [None, 1, 2])
def test_an_outstanding_removal_blocks_the_proof_in_the_older_versions(tmp_path, version):
    record(tmp_path, components=("acme/hammer", "acme/saw"))
    refused(judged(tmp_path, oneRelease(version, ["hammer", "acme/saw", "gone"])),
            "component-remove-outstanding:hammer", "component-remove-outstanding:acme/saw")
    refused(judged(tmp_path, oneRelease(version, "hammer")), "component-removes-malformed")
    assert judged(tmp_path, oneRelease(version, ["gone"]))["ruleId"] == "A2-umbrella-synced"


def test_an_outstanding_removal_blocks_an_envelope(tmp_path):
    record(tmp_path)
    for spelling in ("Acme/Hammer", "HAMMER", " hammer "):
        refused(judged(tmp_path, envelope(finding(componentRemoves=[spelling]))),
                f"acme/tools:component-remove-outstanding:{spelling.strip()}")
    for unreadable in ("acme:hammer", "skills/acme/hammer", "acme/", " "):
        assert judged(tmp_path, envelope(finding(componentRemoves=[unreadable])))["ruleId"] != "A2-umbrella-synced"
    refused(judged(tmp_path, envelope(finding(componentRemoves=["hammer"]))),
            "acme/tools:component-remove-outstanding:hammer")
    assert judged(tmp_path, envelope(finding(componentRemoves=["gone"])))["ruleId"] == "A2-umbrella-synced"


def test_supersession_keeps_an_outstanding_removal(tmp_path):
    record(tmp_path)

    def older(removes):
        newer = row({**oneRelease(2, removes), "newVersion": "v3.0.0"}, number=51, version="v3.0.0")
        return judged(tmp_path, oneRelease(2, ["hammer"]), newer)

    refused(older([]), "superseder-lacks-removes:hammer")
    assert older(["hammer"])["canonical"] == 51
