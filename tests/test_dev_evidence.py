"""Unit tests for gaia dev evidence (#791).

Also covers the benchmark-result percentile pre-flight from #789 and
the --class removal from #790.
"""

import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.authindex import writeBootstrapIndex
from gaia_cli.commands.dev.evidence import meta_evidence_command, _preflight_benchmark_percentile
pytestmark = [pytest.mark.integration]



# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_registry(tmp_path: Path, evidence: list | None = None) -> str:
    nodes = tmp_path / "registry" / "nodes" / "basic"
    nodes.mkdir(parents=True)
    schema = tmp_path / "registry" / "schema"
    schema.mkdir(parents=True)
    (schema / "meta.json").write_text(
        json.dumps({
            "evidence": {
                "gradeThresholds": {"S": 250, "A": 100, "B": 50, "C": 20},
                "types": [
                    {"id": "repo-own", "gradeCeiling": "S"},
                    {"id": "peer-review", "gradeCeiling": "S"},
                    {"id": "benchmark-result", "gradeCeiling": "A"},
                    {"id": "github-stars-own", "gradeCeiling": "B"},
                    {"id": "social-signal", "gradeCeiling": "A"},
                    {"id": "npm-downloads", "gradeCeiling": "B"},
                    {"id": "engagement", "gradeCeiling": "A"},
                ],
                "perRowGradeThresholds": {},
            }
        })
    )
    node = {
        "id": "demo-skill",
        "name": "Demo Skill",
        "type": "basic",
        "description": "A demo skill for evidence tests.",
        "evidence": evidence or [],
        "timeline": [],
    }
    (nodes / "demo-skill.json").write_text(json.dumps(node, indent=2))
    writeBootstrapIndex(tmp_path)
    return str(tmp_path)


def _load_node(root: str) -> dict:
    p = os.path.join(root, "registry", "nodes", "basic", "demo-skill.json")
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _make_named_skill(root: str, evidence: list | None = None) -> Path:
    named = Path(root) / "registry" / "named" / "tester"
    named.mkdir(parents=True, exist_ok=True)
    path = named / "demo.md"
    path.write_text(
        "---\n"
        "id: tester/demo\n"
        "title: Demo\n"
        "status: named\n"
        "evidence:\n"
        + "".join(
            "  - source: {source}\n".format(source=row.get("source", "https://example.com/named"))
            + (
                "    sourceStartedAt: {sourceStartedAt}\n".format(
                    sourceStartedAt=row["sourceStartedAt"]
                )
                if "sourceStartedAt" in row
                else ""
            )
            for row in (evidence or [])
        )
        + "---\n\n# Demo\n",
        encoding="utf-8",
    )
    return path


def _args(root: str, *, skill_id: str = "demo-skill", source: str = "https://example.com/ev",
          **overrides) -> SimpleNamespace:
    base = dict(
        registry=root,
        skill_id=skill_id,
        source=source,
        index=None,
        evidence_type=None,
        trust=None,
        evaluator=None,
        date=None,
        notes=None,
        stars=None,
        views=None,
        citations=None,
        reviewers=None,
        commits=None,
        contributors=None,
        skill_count_in_repo=None,
        percentile=None,
        source_started_at=None,
        downloads=None,
        likes=None,
        comments=None,
        creator=None,
        creator_relation=None,
        relevance_note=None,
        no_build=True,
    )
    base.update(overrides)
    return SimpleNamespace(**base)


@pytest.fixture(autouse=True)
def _patch_contributor(monkeypatch):
    monkeypatch.setattr("gaia_cli.commands.dev.evidence._get_contributor", lambda: "tester")
    monkeypatch.setattr("gaia_cli.commands.dev.evidence.append_skill_event", lambda *a, **kw: None)


# ---------------------------------------------------------------------------
# Happy path — append
# ---------------------------------------------------------------------------


def test_append_adds_evidence(tmp_path):
    root = _make_registry(tmp_path)
    meta_evidence_command(_args(root, trust=60.0))
    ev = _load_node(root)["evidence"]
    assert len(ev) == 1
    assert ev[0]["source"] == "https://example.com/ev"
    assert ev[0]["trustNumber"] == 60.0


def test_append_with_type(tmp_path):
    root = _make_registry(tmp_path)
    meta_evidence_command(_args(root, evidence_type="repo-own", trust=120.0, commits=50, contributors=2))
    ev = _load_node(root)["evidence"]
    assert ev[0]["type"] == "repo-own"


def test_append_with_notes(tmp_path):
    root = _make_registry(tmp_path)
    meta_evidence_command(_args(root, trust=30.0, notes="Solid reference"))
    ev = _load_node(root)["evidence"]
    assert ev[0]["notes"] == "Solid reference"


def test_timeline_event_fired(tmp_path, monkeypatch):
    root = _make_registry(tmp_path)
    events = []
    monkeypatch.setattr(
        "gaia_cli.commands.dev.evidence.append_skill_event",
        lambda *a, **kw: events.append(a),
    )
    meta_evidence_command(_args(root, trust=40.0))
    assert any("evidence_added" in str(e) for e in events)


# ---------------------------------------------------------------------------
# In-place re-grade (--index)
# ---------------------------------------------------------------------------


def test_index_updates_trust(tmp_path):
    root = _make_registry(tmp_path, [{"source": "https://x", "trustNumber": 10}])
    meta_evidence_command(_args(root, source="https://x", index=0, trust=120.0))
    entry = _load_node(root)["evidence"][0]
    assert entry["trustNumber"] == 120.0
    assert len(_load_node(root)["evidence"]) == 1


STARS_URL = "https://github.com/acme/demo"


def _stars_row(**extra) -> dict:
    return {"type": "github-stars-own", "source": STARS_URL, "stars": 10, **extra}


def test_index_in_place_refresh_does_not_warn_as_duplicate(tmp_path, capsys):
    """#2594: re-stamping a row at its own (type, url) is not a same-source duplicate."""
    root = _make_registry(tmp_path, [_stars_row()])
    meta_evidence_command(
        _args(root, source=STARS_URL, evidence_type="github-stars-own", index=0, stars=42, date="2026-12-01")
    )
    assert "already has" not in capsys.readouterr().err
    assert _load_node(root)["evidence"][0]["stars"] == 42


def test_append_same_type_and_url_still_warns(tmp_path, capsys):
    root = _make_registry(tmp_path, [_stars_row()])
    meta_evidence_command(
        _args(root, source=STARS_URL, evidence_type="github-stars-own", stars=42, date="2026-12-01")
    )
    assert "already has 1 evidence entry at " + STARS_URL in capsys.readouterr().err


def test_index_in_place_still_warns_when_another_row_shares_type_and_url(tmp_path, capsys):
    root = _make_registry(tmp_path, [_stars_row(), _stars_row(stars=11)])
    meta_evidence_command(
        _args(root, source=STARS_URL, evidence_type="github-stars-own", index=0, stars=42, date="2026-12-01")
    )
    assert "already has 1 evidence entry at " + STARS_URL in capsys.readouterr().err


def test_duplicate_preflight_excludeindex_unit(capsys):
    from gaia_cli.commands.dev.helpers import _preflight_duplicate_evidence_source

    rows = [_stars_row()]
    _preflight_duplicate_evidence_source("demo", rows, STARS_URL, "github-stars-own", excludeIndex=0)
    assert capsys.readouterr().err == ""
    _preflight_duplicate_evidence_source("demo", rows, STARS_URL, "github-stars-own")
    assert "already has" in capsys.readouterr().err


def test_index_source_started_at_emits_audit_event_without_trust(tmp_path, monkeypatch):
    root = _make_registry(tmp_path, [{"source": "https://example.com/ev"}])
    events = []
    monkeypatch.setattr(
        "gaia_cli.commands.dev.evidence.append_skill_event",
        lambda *a, **kw: events.append({"args": a, "kwargs": kw}),
    )

    meta_evidence_command(_args(root, index=0, source_started_at="2026-01-01"))

    entry = _load_node(root)["evidence"][0]
    assert entry["sourceStartedAt"] == "2026-01-01"
    assert len(events) == 1
    assert events[0]["args"][0] == "demo-skill"
    assert events[0]["args"][1] == "evidence_graded"
    assert "Updated evidence #0 metadata" in events[0]["args"][3]
    assert "sourceStartedAt" in events[0]["args"][3]
    assert "trustNumber" not in events[0]["args"][3]


def test_named_index_source_started_at_emits_audit_event_without_trust(tmp_path, monkeypatch):
    root = _make_registry(tmp_path)
    _make_named_skill(root, [{"source": "https://example.com/named"}])
    events = []
    monkeypatch.setattr(
        "gaia_cli.commands.dev.evidence.append_skill_event",
        lambda *a, **kw: events.append({"args": a, "kwargs": kw}),
    )

    meta_evidence_command(
        _args(
            root,
            skill_id="tester/demo",
            source="https://example.com/named",
            index=0,
            source_started_at="2026-01-01",
        )
    )

    assert len(events) == 1
    assert events[0]["args"][0] == "tester/demo"
    assert events[0]["args"][1] == "evidence_graded"
    assert "sourceStartedAt" in events[0]["args"][3]


def test_index_same_source_started_at_adds_no_audit_event(tmp_path, monkeypatch):
    root = _make_registry(
        tmp_path,
        [{"source": "https://example.com/ev", "sourceStartedAt": "2026-01-01"}],
    )
    before = _load_node(root)
    events = []
    monkeypatch.setattr(
        "gaia_cli.commands.dev.evidence.append_skill_event",
        lambda *a, **kw: events.append(a),
    )

    meta_evidence_command(_args(root, index=0, source_started_at="2026-01-01"))

    assert events == []
    assert _load_node(root) == before


def test_index_out_of_range_exits_before_write(tmp_path, capsys):
    root = _make_registry(tmp_path, [{"source": "https://x"}])
    before = _load_node(root)

    with pytest.raises(SystemExit) as exc:
        meta_evidence_command(_args(root, index=5, trust=80.0))

    assert exc.value.code != 0
    assert _load_node(root) == before
    err = capsys.readouterr().err
    assert "Evidence index 5 out of range" in err
    assert "--index" in err


def test_index_with_no_update_field_exits_before_write(tmp_path, capsys):
    root = _make_registry(tmp_path, [{"source": "https://x"}])
    before = _load_node(root)

    with pytest.raises(SystemExit) as exc:
        meta_evidence_command(_args(root, index=0))

    assert exc.value.code != 0
    assert _load_node(root) == before
    err = capsys.readouterr().err
    assert "--index requires at least one update field" in err
    assert "--trust" in err


# ---------------------------------------------------------------------------
# Pre-flight: benchmark-result reproducibility fingerprint (Sprint D W2a, #904)
#
# Post-W2a, --percentile is OPTIONAL for benchmark-result (additive magnitude
# contribution). The mandatory-field enforcement moved to the 8 fingerprint
# fields (benchmarkId, score, unit, runAt, provenance, attestor, datasetHash,
# benchmarkInputHash) — exercised in detail by tests/cli/test_dev_evidence_benchmark.py.
# The three tests below are retained here for backward-compat coverage of the
# meta_evidence_command entry point.
# ---------------------------------------------------------------------------


def test_benchmark_without_fingerprint_exits_before_write(tmp_path, capsys):
    root = _make_registry(tmp_path)
    before = _load_node(root)

    with pytest.raises(SystemExit) as exc:
        meta_evidence_command(_args(root, evidence_type="benchmark-result", trust=80.0))

    assert exc.value.code != 0
    assert _load_node(root) == before
    err = capsys.readouterr().err
    # Post-W2a: the required-fields error names the reproducibility fingerprint
    # (benchmarkId, datasetHash, benchmarkInputHash …) rather than --percentile.
    assert "--type benchmark-result" in err
    assert "benchmarkId" in err


def test_benchmark_with_percentile_only_still_fails_without_fingerprint(tmp_path, capsys):
    root = _make_registry(tmp_path)
    before = _load_node(root)
    # --percentile alone no longer satisfies the benchmark-result contract:
    # W2a requires the 8 fingerprint fields for the row to be citable.
    with pytest.raises(SystemExit):
        meta_evidence_command(
            _args(root, evidence_type="benchmark-result", trust=80.0, percentile=92)
        )
    assert _load_node(root) == before, "row must not be written when fingerprint is missing"


def test_percentile_out_of_range_exits(tmp_path):
    root = _make_registry(tmp_path)
    with pytest.raises(SystemExit) as exc:
        meta_evidence_command(
            _args(root, evidence_type="benchmark-result", trust=80.0, percentile=101)
        )
    assert exc.value.code != 0


def test_non_benchmark_type_no_percentile_required(tmp_path):
    """Other types do not require --percentile."""
    root = _make_registry(tmp_path)
    meta_evidence_command(_args(root, evidence_type="peer-review", trust=80.0, reviewers=2))
    ev = _load_node(root)["evidence"]
    assert len(ev) == 1


def test_peer_review_requires_reviewers_before_write(tmp_path, capsys):
    root = _make_registry(tmp_path)
    before = _load_node(root)

    with pytest.raises(SystemExit) as exc:
        meta_evidence_command(_args(root, evidence_type="peer-review", trust=80.0))

    assert exc.value.code != 0
    assert _load_node(root) == before
    err = capsys.readouterr().err
    assert "--type peer-review" in err
    assert "--reviewers" in err


def test_negative_numeric_payload_rejected_before_write(tmp_path, capsys):
    root = _make_registry(tmp_path)
    before = _load_node(root)

    with pytest.raises(SystemExit) as exc:
        meta_evidence_command(_args(root, evidence_type="social-signal", views=-1))

    assert exc.value.code != 0
    assert _load_node(root) == before
    assert "--views must be >= 0" in capsys.readouterr().err


def test_invalid_source_url_rejected_before_write(tmp_path, capsys):
    root = _make_registry(tmp_path)
    before = _load_node(root)

    with pytest.raises(SystemExit) as exc:
        meta_evidence_command(_args(root, source="not-a-url", trust=20.0))

    assert exc.value.code != 0
    assert _load_node(root) == before
    assert "absolute http(s) URL" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# npm-downloads / engagement CLI flags (#1787)
# ---------------------------------------------------------------------------


def test_downloads_written_for_npm_downloads_type(tmp_path):
    root = _make_registry(tmp_path)
    meta_evidence_command(_args(root, evidence_type="npm-downloads", trust=50.0, downloads=5000))
    ev = _load_node(root)["evidence"]
    assert ev[0]["downloads"] == 5000


def test_likes_and_comments_written_for_engagement_type(tmp_path):
    root = _make_registry(tmp_path)
    meta_evidence_command(
        _args(root, evidence_type="engagement", trust=20.0, likes=70, comments=10)
    )
    ev = _load_node(root)["evidence"]
    assert ev[0]["likes"] == 70
    assert ev[0]["comments"] == 10


def test_likes_and_comments_written_for_social_signal_type(tmp_path):
    root = _make_registry(tmp_path)
    meta_evidence_command(
        _args(root, evidence_type="social-signal", trust=20.0, views=5000, likes=30, comments=5)
    )
    ev = _load_node(root)["evidence"]
    assert ev[0]["likes"] == 30
    assert ev[0]["comments"] == 5


def test_downloads_rejected_for_wrong_type_before_write(tmp_path, capsys):
    root = _make_registry(tmp_path)
    before = _load_node(root)

    with pytest.raises(SystemExit) as exc:
        meta_evidence_command(_args(root, evidence_type="social-signal", views=5000, downloads=5000))

    assert exc.value.code != 0
    assert _load_node(root) == before
    err = capsys.readouterr().err
    assert "--downloads" in err
    assert "npm-downloads" in err


def test_likes_rejected_for_wrong_type_before_write(tmp_path, capsys):
    root = _make_registry(tmp_path)
    before = _load_node(root)

    with pytest.raises(SystemExit) as exc:
        meta_evidence_command(_args(root, evidence_type="repo-own", commits=10, contributors=1, likes=30))

    assert exc.value.code != 0
    assert _load_node(root) == before
    err = capsys.readouterr().err
    assert "--likes" in err
    assert "engagement" in err


def test_comments_rejected_for_wrong_type_before_write(tmp_path, capsys):
    root = _make_registry(tmp_path)
    before = _load_node(root)

    with pytest.raises(SystemExit) as exc:
        meta_evidence_command(_args(root, evidence_type="repo-own", commits=10, contributors=1, comments=5))

    assert exc.value.code != 0
    assert _load_node(root) == before
    err = capsys.readouterr().err
    assert "--comments" in err
    assert "engagement" in err


def test_negative_downloads_rejected_before_write(tmp_path, capsys):
    root = _make_registry(tmp_path)
    before = _load_node(root)

    with pytest.raises(SystemExit) as exc:
        meta_evidence_command(_args(root, evidence_type="npm-downloads", downloads=-1))

    assert exc.value.code != 0
    assert _load_node(root) == before
    assert "--downloads must be >= 0" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# Class flag is removed (#790)
# ---------------------------------------------------------------------------


def test_no_class_field_written(tmp_path):
    """New entries must not write a 'class' field even if the namespace carries one."""
    root = _make_registry(tmp_path)
    meta_evidence_command(_args(root, trust=60.0))
    ev = _load_node(root)["evidence"]
    assert "class" not in ev[0]


def test_existing_class_field_preserved_on_regrade(tmp_path):
    """Pre-existing 'class' in evidence data is not wiped by --index regrade."""
    root = _make_registry(tmp_path, [{"source": "https://x", "class": "B", "trustNumber": 10}])
    meta_evidence_command(_args(root, source="https://x", index=0, trust=70.0))
    entry = _load_node(root)["evidence"][0]
    assert entry["class"] == "B"


# ---------------------------------------------------------------------------
# Invalid type rejected
# ---------------------------------------------------------------------------


def test_invalid_type_exits_before_write(tmp_path, capsys):
    root = _make_registry(tmp_path)
    before = _load_node(root)

    with pytest.raises(SystemExit) as exc:
        meta_evidence_command(_args(root, evidence_type="not-a-real-type", trust=50.0))

    assert exc.value.code != 0
    assert _load_node(root) == before
    err = capsys.readouterr().err
    assert "unknown evidence type 'not-a-real-type'" in err
    assert "repo-own" in err


def test_invalid_date_exits_before_write(tmp_path, capsys):
    root = _make_registry(tmp_path)
    before = _load_node(root)

    with pytest.raises(SystemExit) as exc:
        meta_evidence_command(_args(root, trust=50.0, date="2026/07/01"))

    assert exc.value.code != 0
    assert _load_node(root) == before
    err = capsys.readouterr().err
    assert "--date must be ISO YYYY-MM-DD" in err


def test_invalid_source_started_at_exits_before_write(tmp_path, capsys):
    root = _make_registry(tmp_path)
    before = _load_node(root)

    with pytest.raises(SystemExit) as exc:
        meta_evidence_command(_args(root, trust=50.0, source_started_at="July 1"))

    assert exc.value.code != 0
    assert _load_node(root) == before
    err = capsys.readouterr().err
    assert "--source-started-at must be ISO YYYY-MM-DD" in err


# ---------------------------------------------------------------------------
# Unit test for _preflight_benchmark_percentile directly
#
# Post-W2a (#904), --percentile is optional for benchmark-result, so the
# wrapper no longer raises when it is absent. We keep the direct-call
# coverage as a smoke test that the wrapper still exists and is safe to call.
# ---------------------------------------------------------------------------


def test_preflight_benchmark_no_percentile_direct():
    ns = SimpleNamespace(evidence_type="benchmark-result", percentile=None)
    # Post-W2a: no longer raises on missing --percentile (fingerprint fields
    # carry the required-payload contract now).
    _preflight_benchmark_percentile(ns)


def test_preflight_benchmark_with_percentile_passes():
    ns = SimpleNamespace(evidence_type="benchmark-result", percentile=85)
    _preflight_benchmark_percentile(ns)  # must not raise


def test_preflight_non_benchmark_passes():
    ns = SimpleNamespace(evidence_type="repo-own", percentile=None, commits=1, contributors=1)
    _preflight_benchmark_percentile(ns)  # must not raise


# ---------------------------------------------------------------------------
# Social-signal provenance flags (#2473)
# ---------------------------------------------------------------------------


def test_social_signal_persists_creator_and_provenance_on_append(tmp_path):
    root = _make_registry(tmp_path)
    meta_evidence_command(
        _args(
            root,
            evidence_type="social-signal",
            source="https://www.youtube.com/watch?v=demo1",
            views=10000,
            creator="theo",
            creator_relation="third-party",
            relevance_note="Detailed walkthrough of demo-skill",
        )
    )
    entry = _load_node(root)["evidence"][0]
    assert entry["creator"] == "theo"
    assert entry["creatorRelation"] == "third-party"
    assert entry["relevanceNote"] == "Detailed walkthrough of demo-skill"


def test_social_signal_persists_creator_and_provenance_on_index_update(tmp_path):
    root = _make_registry(
        tmp_path,
        [
            {
                "type": "social-signal",
                "source": "https://www.youtube.com/watch?v=demo2",
                "views": 10000,
                "evaluator": "tester",
                "date": "2026-11-17",
            }
        ],
    )
    meta_evidence_command(
        _args(
            root,
            source="https://www.youtube.com/watch?v=demo2",
            index=0,
            creator="alice",
            creator_relation="first-party",
            relevance_note="Author demonstration of core workflow",
        )
    )
    entry = _load_node(root)["evidence"][0]
    assert entry["creator"] == "alice"
    assert entry["creatorRelation"] == "first-party"
    assert entry["relevanceNote"] == "Author demonstration of core workflow"


def test_creator_relation_rejected_on_non_social_signal_append(tmp_path, capsys):
    root = _make_registry(tmp_path)
    before = _load_node(root)

    with pytest.raises(SystemExit) as exc:
        meta_evidence_command(
            _args(
                root,
                evidence_type="repo-own",
                commits=10,
                contributors=1,
                creator_relation="first-party",
            )
        )

    assert exc.value.code != 0
    assert _load_node(root) == before
    assert "--creator-relation" in capsys.readouterr().err


def test_social_provenance_rejected_on_non_social_signal_index_update(tmp_path, capsys):
    root = _make_registry(
        tmp_path,
        [
            {
                "type": "repo-own",
                "source": "https://github.com/acme/demo",
                "commits": 10,
                "contributors": 1,
            }
        ],
    )
    before = _load_node(root)

    with pytest.raises(SystemExit) as exc:
        meta_evidence_command(
            _args(
                root,
                source="https://github.com/acme/demo",
                index=0,
                creator_relation="first-party",
            )
        )
    assert exc.value.code != 0
    assert _load_node(root) == before
    assert "--creator-relation" in capsys.readouterr().err

    with pytest.raises(SystemExit) as exc:
        meta_evidence_command(
            _args(
                root,
                source="https://github.com/acme/demo",
                index=0,
                relevance_note="Not a social-signal row",
            )
        )
    assert exc.value.code != 0
    assert _load_node(root) == before
    assert "--relevance-note" in capsys.readouterr().err
