"""Focused regression and dry-run routing tests for #2658 (inherited docs/en/ routines)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import shutil

import pytest

import gaia_cli.steward.knowledge_contracts as knowledge_contracts
from gaia_cli.steward.controller import StewardController
from gaia_cli.steward.knowledge_contracts import (
    AUTHORITY_MAP,
    MAP_LINK,
    TRUST_SURFACES,
    check_english_docs,
)
from gaia_cli.steward.policy import POLICY_RELATIVE_PATH
from gaia_cli.steward.routing import render_lane_next
from gaia_cli.steward.sensors import KnowledgeContradictionSensor
from gaia_cli.steward.verification import (
    PROOF_TRANSCRIPT_SCHEMA,
    evaluate,
    parse_proof_transcript,
    parse_unified_diff,
)
from scripts.check_steward_coverage import validate as validate_steward_coverage


REPO_ROOT = Path(__file__).resolve().parents[2]
NOW = "2026-12-03T00:00:00Z"
FROZEN = datetime(2026, 12, 3, 0, 0, tzinfo=timezone.utc)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _make_steward_docs_fixture(tmp_path: Path, *, version: str = "9.5.1") -> Path:
    """Create a clean minimal repository fixture with active trust + docs/en/ surfaces."""
    shutil.copyfile(REPO_ROOT / POLICY_RELATIVE_PATH, _ensure_parent(tmp_path / POLICY_RELATIVE_PATH))
    _write(tmp_path / "pyproject.toml", f'[project]\nname = "gaia-skill-tree"\nversion = "{version}"\n')
    _write(tmp_path / AUTHORITY_MAP, "# Authority Map\n\nActive guidance.\n\n## Banned claims\n- retired\n")
    for surface in TRUST_SURFACES:
        _write(tmp_path / surface, f"# Trust surface\n\nSee `{MAP_LINK}`.\n")
    _write(
        tmp_path / "docs/en/DOCS.md",
        "# DOCS.md\n\n| # | File | Title | Status | Routine |\n"
        "|---|------|--------|--------|---------|\n"
        "| 1 | `index.html` | Docs Home | Current | 001 |\n"
        "| 2 | `evidence-classes.html` | Evidence & Trust | Current | 004 |\n",
    )
    _write(
        tmp_path / "docs/en/index.html",
        '<!doctype html><html lang="en"><head>'
        f'<link rel="stylesheet" href="../css/tokens.css?v={version}">'
        '<link rel="stylesheet" href="https://cdn.example.invalid/font.css?v=1.0.0">'
        f'<script src="../js/ui.js?v={version}"></script>'
        "</head><body>"
        f'<span class="nav-version"><strong>v{version}</strong></span>'
        '<h1 id="top">Docs Home</h1>'
        '<a href="#top">Top</a>'
        '<a href="evidence-classes.html#grades">Evidence</a>'
        '<a href="../index.html">Atlas</a>'
        '<a href="https://example.invalid/foo#missing">External</a>'
        '<p>There is no <code>gaia promote</code> command; Hardened is retired.</p>'
        '<script>const link = `<a href="#${e.target.id}">x</a>`;</script>'
        "</body></html>\n",
    )
    _write(
        tmp_path / "docs/en/evidence-classes.html",
        '<!doctype html><html lang="en"><head>'
        f'<link rel="stylesheet" href="../css/tokens.css?v={version}">'
        "</head><body>"
        f'<h1 id="grades">Evidence &amp; Trust</h1><p>Canonical source: {MAP_LINK}.</p>'
        "</body></html>\n",
    )
    return tmp_path


def _ensure_parent(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def test_real_repo_english_docs_are_healthy_under_knowledge_contradiction_sensor() -> None:
    assert check_english_docs(REPO_ROOT) == []
    observations = KnowledgeContradictionSensor().scan(REPO_ROOT, NOW)
    assert len(observations) == 1
    obs = observations[0]
    assert obs.status == "healthy"
    assert obs.observed_state["violations"] == []
    assert obs.provenance["docsEnPath"] == "docs/en/DOCS.md"


def test_clean_fixture_has_no_false_positives_for_scripts_external_links_or_denials(tmp_path: Path) -> None:
    root = _make_steward_docs_fixture(tmp_path)
    assert check_english_docs(root) == []
    obs = KnowledgeContradictionSensor().scan(root, NOW)[0]
    assert obs.status == "healthy"


def test_detects_docs_en_page_map_drift_and_missing_page_map(tmp_path: Path) -> None:
    root = _make_steward_docs_fixture(tmp_path)
    _write(root / "docs/en/orphan.html", '<html lang="en"><body><h1>Orphan</h1></body></html>')
    _write(
        root / "docs/en/DOCS.md",
        "# DOCS.md\n\n| # | File | Title | Status | Routine |\n"
        "|---|------|--------|--------|---------|\n"
        "| 1 | `index.html` | Docs Home | Current | 001 |\n"
        "| 2 | `index.html` | Duplicate | Current | 001 |\n"
        "| 3 | `evidence-classes.html` | Evidence | Current | 004 |\n"
        "| 4 | `ghost.html` | Missing | Current | 009 |\n",
    )

    violations = check_english_docs(root)
    assert any(v["source"] == "docs/en/orphan.html" and v["rule"] == "docs-en-page-map-drift" for v in violations)
    assert any(v["source"] == "docs/en/DOCS.md" and "ghost.html" in v["detail"] for v in violations)
    assert any(v["source"] == "docs/en/DOCS.md" and "more than once" in v["detail"] for v in violations)

    (root / "docs/en/DOCS.md").unlink()
    missing = check_english_docs(root)
    assert any(v["source"] == "docs/en/DOCS.md" and v["rule"] == "docs-en-page-map-missing" for v in missing)


def test_detects_broken_internal_links_and_anchors(tmp_path: Path) -> None:
    root = _make_steward_docs_fixture(tmp_path)
    _write(
        root / "docs/en/index.html",
        '<html lang="en"><body>'
        '<a href="#missing-self">Bad self</a>'
        '<a href="missing-page.html">Bad page</a>'
        '<a href="evidence-classes.html#no-such-anchor">Bad cross anchor</a>'
        "</body></html>",
    )

    violations = check_english_docs(root)
    rules = {(v["rule"], v["detail"]) for v in violations}
    assert ("docs-en-broken-anchor", "broken self-anchor #missing-self") in rules
    assert ("docs-en-broken-link", "broken internal docs/en link to missing-page.html") in rules
    assert ("docs-en-broken-anchor", "broken anchor evidence-classes.html#no-such-anchor") in rules


def test_detects_local_asset_and_nav_version_drift(tmp_path: Path) -> None:
    root = _make_steward_docs_fixture(tmp_path, version="9.5.1")
    _write(
        root / "docs/en/index.html",
        '<html lang="en"><head>'
        '<link rel="stylesheet" href="../css/tokens.css?v=9.4.0">'
        '<link rel="stylesheet" href="../css/extra.css?v=old">'
        '<script src="../js/other.js?x=1&v=9.4.0"></script>'
        '<script src="../js/ui.js?v=9.5.1"></script>'
        '</head><body>'
        '<span class="nav-version"><strong>v9.4.0</strong></span>'
        '<span class="nav-version">v9.4</span>'
        '<span class="nav-version"></span>'
        "</body></html>",
    )

    violations = check_english_docs(root)
    details = [v["detail"] for v in violations if v["rule"] == "docs-en-version-drift"]
    assert any("?v=9.4.0" in d and "9.5.1" in d for d in details)
    assert any("?v=old" in d and "9.5.1" in d for d in details)
    assert any("nav-version v9.4.0" in d and "v9.5.1" in d for d in details)
    assert any("nav-version 'v9.4'" in d and "v9.5.1" in d for d in details)
    assert any("nav-version ''" in d and "v9.5.1" in d for d in details)


def test_python310_pyproject_fallback_and_unavailable_inputs_fail_unknown(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    import importlib

    try:
        py310_tomli = importlib.import_module("tomli")
    except ModuleNotFoundError:
        py310_tomli = knowledge_contracts.tomllib
    assert py310_tomli is not None

    root = _make_steward_docs_fixture(tmp_path, version="9.5.1")
    # Simulate Python 3.10 environment using the real tomli/TOML parser fallback.
    monkeypatch.setattr(knowledge_contracts, "tomllib", py310_tomli)
    assert check_english_docs(root) == []
    try:
        vendored_tomli = importlib.import_module("pip._vendor.tomli")
    except ModuleNotFoundError:
        vendored_tomli = None
    if vendored_tomli is not None:
        monkeypatch.setattr(knowledge_contracts, "tomllib", vendored_tomli)
        assert check_english_docs(root) == []
        monkeypatch.setattr(knowledge_contracts, "tomllib", py310_tomli)

    # Valid version followed by corrupt TOML must fail closed to unknown coverage, not parse partially.
    controller = StewardController(sensors=[KnowledgeContradictionSensor()], clock=lambda: FROZEN)
    _write(root / "docs/en/index.html", '<html lang="en"><body><a href="missing.html">x</a></body></html>')
    seeded = controller.scan(root)
    assert len(seeded.open_debts) == 1

    _write(root / "pyproject.toml", '[project]\nversion = "9.5.1"\ninvalid = [\n')
    with pytest.raises(OSError, match="invalid TOML"):
        check_english_docs(root)
    corrupt_scan = StewardController(sensors=[KnowledgeContradictionSensor()], clock=lambda: FROZEN + timedelta(days=1)).scan(root)
    assert "knowledge-contradiction" in corrupt_scan.receipt.coverage_unknown
    assert seeded.open_debts[0].id in {d.id for d in corrupt_scan.open_debts}
    assert any(d.kind == "sensor_coverage_unknown" for d in corrupt_scan.open_debts)

    # Missing parser or missing project.version also fail to unknown coverage.
    monkeypatch.setattr(knowledge_contracts, "tomllib", None)
    with pytest.raises(OSError, match="TOML parser"):
        check_english_docs(root)
    monkeypatch.setattr(knowledge_contracts, "tomllib", py310_tomli)

    _write(root / "pyproject.toml", '[project]\nname = "gaia-skill-tree"\n')
    with pytest.raises(OSError, match="pyproject.toml"):
        check_english_docs(root)

    # Restore valid pyproject.toml, then verify empty docs/en and missing docs/en raise OSError
    # and surface coverageUnknown in StewardController instead of resolving existing debt.
    _write(root / "pyproject.toml", '[project]\nname = "gaia-skill-tree"\nversion = "9.5.1"\n')
    shutil.rmtree(root / "docs/en")
    with pytest.raises(OSError, match="docs/en"):
        check_english_docs(root)
    missing_scan = StewardController(sensors=[KnowledgeContradictionSensor()], clock=lambda: FROZEN + timedelta(days=2)).scan(root)
    assert "knowledge-contradiction" in missing_scan.receipt.coverage_unknown
    assert seeded.open_debts[0].id in {d.id for d in missing_scan.open_debts}
    assert any(d.kind == "sensor_coverage_unknown" for d in missing_scan.open_debts)

    (root / "docs/en").mkdir(parents=True)
    with pytest.raises(OSError, match="empty docs/en"):
        check_english_docs(root)

    # For empty corpus (with empty DOCS.md), empty DOCS.md (with valid HTML), rowless DOCS.md,
    # empty HTML page, invalid UTF-8 DOCS.md, and invalid UTF-8 / symlinked HTML page:
    # seed real debt first on isolated fixtures, then confirm each raises OSError,
    # records coverage_unknown, opens sensor_coverage_unknown, and retains the seeded open debt.
    def _break_utf8(path: Path) -> None:
        path.write_bytes(b"\xff\xfe\xfd")

    def _replace_with_symlink(path: Path) -> None:
        target = path.with_suffix(".target")
        target.write_text("<html lang='en'><body>ok</body></html>", encoding="utf-8")
        path.unlink()
        path.symlink_to(target)

    def _dangling_map_symlink(root_dir: Path) -> None:
        map_path = root_dir / "docs/en/DOCS.md"
        map_path.unlink()
        map_path.symlink_to(root_dir / "docs/en/does-not-exist.md")

    for case_idx, (case_name, match_re, mutator) in enumerate((
        ("zero_html_empty_map", "without HTML pages", lambda r: (
            (r / "docs/en/index.html").unlink(),
            (r / "docs/en/evidence-classes.html").unlink(),
            _write(r / "docs/en/DOCS.md", ""),
        )),
        ("empty_map_with_html", "no Page Map rows", lambda r: _write(r / "docs/en/DOCS.md", "")),
        ("rowless_map_with_html", "no Page Map rows", lambda r: _write(r / "docs/en/DOCS.md", "# DOCS.md\n\n(no table rows)\n")),
        ("empty_html_page", "is empty", lambda r: _write(r / "docs/en/index.html", "   \n")),
        ("invalid_utf8_map", "not valid UTF-8", lambda r: _break_utf8(r / "docs/en/DOCS.md")),
        ("invalid_utf8_html", "not valid UTF-8", lambda r: _break_utf8(r / "docs/en/index.html")),
        ("symlink_html_page", "is a symlink", lambda r: _replace_with_symlink(r / "docs/en/index.html")),
        ("dangling_symlink_map", "is a symlink", _dangling_map_symlink),
    ), start=1):
        case_root = _make_steward_docs_fixture(tmp_path / case_name, version="9.5.1")
        _write(case_root / "docs/en/index.html", '<html lang="en"><body><a href="missing.html">x</a></body></html>')
        case_seeded = StewardController(sensors=[KnowledgeContradictionSensor()], clock=lambda: FROZEN).scan(case_root)
        assert len(case_seeded.open_debts) == 1
        mutator(case_root)
        with pytest.raises(OSError, match=match_re):
            check_english_docs(case_root)
        failed_scan = StewardController(
            sensors=[KnowledgeContradictionSensor()],
            clock=lambda idx=case_idx: FROZEN + timedelta(days=idx),
        ).scan(case_root)
        assert "knowledge-contradiction" in failed_scan.receipt.coverage_unknown
        assert case_seeded.open_debts[0].id in {d.id for d in failed_scan.open_debts}
        assert any(d.kind == "sensor_coverage_unknown" for d in failed_scan.open_debts)


def test_detects_retired_guidance_and_evidence_policy_contradictions(tmp_path: Path) -> None:
    root = _make_steward_docs_fixture(tmp_path)
    _write(
        root / "docs/en/index.html",
        '<html lang="en"><body>'
        "<p>Run <code>gaia promote</code> to reach Hardened tier.</p>"
        "</body></html>",
    )
    _write(
        root / "docs/en/evidence-classes.html",
        '<html lang="en"><body><p>The mothership discount reduces score.</p></body></html>',
    )

    violations = check_english_docs(root)
    assert any(v["source"] == "docs/en/index.html" and v["rule"] == "docs-en-retired-guidance" and "retired-cli-promote" in v["detail"] for v in violations)
    assert any(v["source"] == "docs/en/index.html" and v["rule"] == "docs-en-retired-guidance" and "retired-yggdrasil-i-rank" in v["detail"] for v in violations)
    assert any(v["source"] == "docs/en/evidence-classes.html" and v["rule"] == "trust-authority-map-link" for v in violations)
    assert any(v["source"] == "docs/en/evidence-classes.html" and v["rule"] == "retired-trust-claim" and "mothership discount" in v["detail"] for v in violations)


def test_dry_run_steward_pickup_dedup_routing_and_envelope_refusal(tmp_path: Path) -> None:
    """Demonstrate end-to-end dry-run pickup, dedup, prompt routing, and preserved mutation boundary."""
    root = _make_steward_docs_fixture(tmp_path, version="9.5.1")
    # Introduce a real retired-docs finding: broken internal link + stale version stamp.
    _write(
        root / "docs/en/index.html",
        '<html lang="en"><head>'
        '<link rel="stylesheet" href="../css/tokens.css?v=9.4.0">'
        '</head><body><a href="missing-page.html">Broken</a></body></html>',
    )

    tick = [FROZEN]
    controller = StewardController(sensors=[KnowledgeContradictionSensor()], clock=lambda: tick[0])

    # 1. Scan across two consecutive wakes: Steward creates one deduplicated Class B debt and never duplicates it.
    first_scan = controller.scan(root)
    tick[0] = FROZEN + timedelta(days=1)
    second_scan = controller.scan(root)
    assert len(first_scan.open_debts) == 1
    assert len(second_scan.open_debts) == 1
    debt = second_scan.open_debts[0]
    assert debt.id == first_scan.open_debts[0].id
    assert debt.kind == "knowledge_contradiction"
    assert debt.authority.value == "B"
    assert debt.observation_count == 2
    assert second_scan.receipt.debt_created == ()
    assert debt.id in second_scan.receipt.debt_updated

    # 2. Dry-run pickup through Steward's existing Class B lane (`lane next --prompt`).
    routing_result, prompt = render_lane_next(root, controller=controller, prompt=True)
    packet = routing_result.artifact
    assert packet.rule == "knowledge-contradiction"
    assert packet.debt["id"] == debt.id
    assert packet.allowed_paths == ("docs/agents/**", "tests/steward/**")
    assert packet.budget.to_dict() == {"modelCalls": 0, "maxTokens": 0, "maxMinutes": 0}
    assert prompt is not None
    assert "# Tree Keeper dispatch" in prompt
    assert "docs-en-broken-link" in prompt
    assert "docs-en-version-drift" in prompt
    assert "founder/steward/routines/knowledge-contradiction.md" in prompt

    # 3. Verify existing authority boundary: a builder diff attempting to mutate docs/en/ directly is rejected.
    disallowed_diff = parse_unified_diff(
        "diff --git a/docs/en/index.html b/docs/en/index.html\n"
        "--- a/docs/en/index.html\n"
        "+++ b/docs/en/index.html\n"
        "@@ -1 +1 @@\n"
        "-<a href=\"missing-page.html\">Broken</a>\n"
        "+<a href=\"evidence-classes.html\">Fixed</a>\n"
    )
    transcript = parse_proof_transcript(
        json.dumps({
            "schemaVersion": PROOF_TRANSCRIPT_SCHEMA,
            "entries": [
                {"contractIndex": i, "command": "statement", "exitCode": 0, "output": "ok"}
                for i in range(1, len(packet.proof))
            ],
        }),
        proof_contract_length=len(packet.proof),
    )
    verdict = evaluate(
        packet=packet,
        change_set=disallowed_diff,
        transcript=transcript,
        debt_source=debt.source,
        sensor_sources=[KnowledgeContradictionSensor.id],
        baseline_open_debt=[debt.id],
        current_open_debt=[debt.id],
        authority_still_class_b=True,
    )
    assert verdict.verdict == "reject"
    assert verdict.scope_valid is False
    assert any("docs/en/index.html" in reason for reason in verdict.reasons)

    # 4. Once repaired via the proper review/sync path, Steward resolves the debt cleanly.
    _make_steward_docs_fixture(tmp_path, version="9.5.1")
    tick[0] = FROZEN + timedelta(days=2)
    repaired_scan = controller.scan(root)
    assert repaired_scan.open_debts == ()
    assert debt.id in repaired_scan.receipt.debt_resolved


def test_coverage_catalog_and_retired_docs_bindings_are_consistent() -> None:
    result = validate_steward_coverage(REPO_ROOT)
    assert result["ok"], result["errors"]
    assert result["routineCount"] == 19
    assert result["registeredSensorCount"] == result["accountedSensorCount"] == 33

    producers = json.loads((REPO_ROOT / "founder/steward/pr-producers.json").read_text(encoding="utf-8"))
    docs_producer = next(p for p in producers["producers"] if p["id"] == "scheduled-docs-routine")
    assert docs_producer["enabled"] is True
    assert docs_producer["draftPolicy"] == "hold"
    assert docs_producer["requiredApprovals"] == 1
    assert docs_producer["validator"] == "docs-routine"
    assert docs_producer["allowedFiles"] == ["docs/en/**"]
    assert "retired" in docs_producer["workflow"].lower()

    prompt_text = (REPO_ROOT / "docs/en/ROUTINE_PROMPT.md").read_text(encoding="utf-8")
    assert "Retired standalone schedule" in prompt_text
    assert "Routine 17" in prompt_text
    assert "Routine 19" in prompt_text
