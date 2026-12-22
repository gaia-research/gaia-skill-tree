import json
import os
from pathlib import Path

import pytest

from scripts import build_docs
pytestmark = [pytest.mark.integration, pytest.mark.slow]


REPO_ROOT = Path(__file__).parent.parent


def test_check_ignores_volatile_release_timestamps():
    """`docs build --check` must not flag date-only drift.

    assemble_gaia.py stamps gaia.json's generatedAt with wall-clock now(), which
    cascades into named-skills.json and docs/tree.md. Auto-Sync re-stamps it on
    every main merge, so a feature PR built a day later would otherwise fail the
    integrity gate on a pure date diff. Both tree.md provenance forms and the
    JSON generatedAt must normalize equal across differing dates.
    """
    header_a = "GAIA SKILL TREE  v4.7.12  ·  generated 2026-06-13"
    header_b = "GAIA SKILL TREE  v4.7.12  ·  generated 2026-06-14"
    footer_a = "*Generated from gaia.json on 2026-06-13. Do not edit directly.*"
    footer_b = "*Generated from gaia.json on 2026-06-14. Do not edit directly.*"
    json_a = '{\n  "generatedAt": "2026-06-13",\n  "x": 1\n}'
    json_b = '{\n  "generatedAt": "2026-06-14",\n  "x": 1\n}'

    assert build_docs._normalize_dates(header_a) == build_docs._normalize_dates(header_b)
    assert build_docs._normalize_dates(footer_a) == build_docs._normalize_dates(footer_b)
    assert build_docs._normalize_dates(json_a) == build_docs._normalize_dates(json_b)

    # Real content drift must still be caught.
    json_c = '{\n  "generatedAt": "2026-06-14",\n  "x": 2\n}'
    assert build_docs._normalize_dates(json_b) != build_docs._normalize_dates(json_c)


def test_badge_registry_generated_at_mirrors_source(tmp_path, monkeypatch):
    """The badge registry must stamp the source date, not wall-clock time.

    Using today's date made docs/badges/registry.json drift every calendar day,
    tripping `build_docs.py --check` on any CI run after the last regeneration.
    The regenerated date must equal registry/named-skills.json's own
    `generatedAt` so the artifact is reproducible regardless of when it runs.
    """
    from scripts import generateBadges

    mock_named_json = tmp_path / "named-skills.json"
    mock_named_json.write_text(json.dumps({
        "generatedAt": "2026-06-20",
        "buckets": {}
    }), encoding="utf-8")

    monkeypatch.setattr(generateBadges, "NAMED_JSON", mock_named_json)

    out_dir = tmp_path / "badges"
    assert generateBadges.main(["--out-dir", str(out_dir)]) == 0

    regenerated = json.loads((out_dir / "registry.json").read_text(encoding="utf-8"))
    assert regenerated["generatedAt"] == "2026-06-20"


def test_build_docs_check_message_uses_copyable_python_command(monkeypatch, capsys, tmp_path):
    # This test inspects stdout only — it has no reason to regenerate real
    # artifacts. Left unstubbed, `main(["--check"])` runs the whole pipeline
    # against the live tree and rewrites tracked Class S files (docs/graph/
    # gaia.json shrank 733533 -> 603305 bytes whenever this test ran, because
    # the gitignored layout input is absent). Stub every build step, then
    # re-stub the two the assertions depend on. See issue #1275.
    for name in dir(build_docs):
        if name.startswith("build_") and callable(getattr(build_docs, name)):
            monkeypatch.setattr(build_docs, name, lambda check=False: False)
    monkeypatch.setattr(build_docs, "build_readme", lambda check: True)
    monkeypatch.setattr(build_docs, "build_docs_index", lambda check: False)
    # --check stops early without the gitignored named index.
    (tmp_path / "registry").mkdir()
    (tmp_path / "registry" / "named-skills.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(build_docs, "ROOT", tmp_path)

    assert build_docs.main(["--check"]) == 1

    output = capsys.readouterr().out
    # On drift, the message must point to the FIX command (`gaia dev docs`,
    # write mode) and the Class S artifacts to commit — not the circular
    # "run --check again". `--check` is not read-only; it already regenerated.
    assert "gaia dev docs" in output
    assert "docs/graph" in output


