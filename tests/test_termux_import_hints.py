"""The sentence-transformers ImportError messages carry the Termux/aarch64 hint (#1482).

Each site keeps its existing install text and adds the Termux route, so a
Termux user is pointed at the documented system-python-torch path.
"""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

TERMUX_HINT = "pkg install python-torch"
CURATION_DOC = "docs/agents/curation-environment.md"
INSTALL_TEXT = "pip install sentence-transformers"


@pytest.fixture
def blockSentenceTransformers(monkeypatch):
    # A None entry in sys.modules makes `from sentence_transformers import ...` raise ImportError.
    monkeypatch.setitem(sys.modules, "sentence_transformers", None)
    yield


def test_retrieval_import_error_carries_termux_hint(blockSentenceTransformers):
    from gaia_cli.curation import retrieval

    retrieval.clearModelCache()
    try:
        with pytest.raises(ImportError) as info:
            retrieval.getSentenceTransformer(modelName="all-MiniLM-L6-v2")
    finally:
        retrieval.clearModelCache()

    message = str(info.value)
    assert INSTALL_TEXT in message
    assert TERMUX_HINT in message
    assert CURATION_DOC in message


def test_embeddings_import_error_carries_termux_hint(monkeypatch, capsys, tmp_path):
    from gaia_cli import embeddings

    def failEmbed(*args, **kwargs):
        raise ImportError("No module named 'sentence_transformers'")

    monkeypatch.setattr(embeddings, "load_skills", lambda registry_path=".": [{"id": "x"}])
    monkeypatch.setattr(embeddings, "embeddingStatus", lambda **kwargs: {"status": "missing"})
    monkeypatch.setattr(embeddings, "embed_skills", failEmbed)

    result = embeddings.generate_embeddings(
        registry_path=str(tmp_path),
        config={"modelId": "all-MiniLM-L6-v2"},
        output_path=str(tmp_path / "embeddings.json"),
    )

    assert result is None
    output = capsys.readouterr().out
    assert INSTALL_TEXT in output
    assert TERMUX_HINT in output
    assert CURATION_DOC in output


def test_prefill_import_error_carries_termux_hint(monkeypatch, capsys, tmp_path):
    from gaia_cli import prefill

    def failBuild(*args, **kwargs):
        raise ImportError("No module named 'sentence_transformers'")

    monkeypatch.setattr(prefill, "loadPrefillThresholds", lambda registryPath: {})
    monkeypatch.setattr(prefill, "embeddingStatus", lambda **kwargs: {"status": "fresh"})
    monkeypatch.setattr(
        prefill,
        "load_embeddings",
        lambda path: {"model": "all-MiniLM-L6-v2", "dimensions": 384, "entries": []},
    )
    monkeypatch.setattr(prefill, "buildPrefillPacket", failBuild)

    args = SimpleNamespace(
        candidate_id="smoke/termux",
        registry=str(tmp_path),
        name="Browser Session Controller",
        description="Low-level browser DOM, cookie and navigation operations.",
        url="https://example.com/browser-session-controller",
        source_lane="source-repository",
        vector=None,
        allow_stale=False,
        suite_role=None,
        suite_id=None,
        component_ids=None,
        fetcher=None,
    )

    assert prefill.prefillCommand(args) == 1
    stderr = capsys.readouterr().err
    assert INSTALL_TEXT in stderr
    assert TERMUX_HINT in stderr
    assert CURATION_DOC in stderr


def test_dev_guide_points_termux_users_at_curation_environment():
    from pathlib import Path

    devGuide = (Path(__file__).resolve().parents[1] / "DEV.md").read_text(encoding="utf-8")
    assert CURATION_DOC in devGuide
    assert "Termux" in devGuide
