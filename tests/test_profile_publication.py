"""Contributor pages and sitemap URLs follow effective rank, including demotion."""
import json
import shutil

import pytest

from scripts import generateProfilePages as profiles
from scripts import generateSitemap as sitemap
from scripts.validate_redaction import profileRedactionViolations


def test_profile_generation_and_sitemap_withhold_a_demoted_contributor(tmp_path, monkeypatch):
    docs = tmp_path / "docs"
    index = docs / "graph/named/index.json"
    index.parent.mkdir(parents=True)
    data = {"buckets": {"test": [
        {"id": "alice/public", "contributor": "alice", "level": "2★"},
        {"id": "alice/private", "contributor": "alice", "level": "1★"},
        {"id": "bob/demoted", "contributor": "bob", "level": "1★", "storedLevel": "2★"},
    ]}, "awaitingClassification": [{"id": "carol/pending", "contributor": "carol", "level": "1★"}]}
    index.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(profiles, "prerender_pages", lambda *_: True)
    monkeypatch.setattr(sitemap, "DOCS_DIR", docs)
    stale = docs / "u/bob/index.html"
    stale.parent.mkdir(parents=True)
    stale.write_text("Previously public.", encoding="utf-8")
    assert sitemap._contributor_profile_urls() == []  # stale file alone confers no visibility

    assert profiles.generate_pages(index, docs / "u") == 1
    assert not stale.exists()
    assert not (docs / "u/carol/index.html").exists()
    public = docs / "u/alice/index.html"
    assert public.is_file()
    assert "@alice" in public.read_text(encoding="utf-8")
    assert sitemap._contributor_profile_urls() == [("/u/alice/", 0.7)]

    urls = sitemap._contributor_profile_urls()
    output = docs / "sitemap.xml"
    output.write_text(sitemap.render_sitemap(urls), encoding="utf-8")
    assert profileRedactionViolations(docs, {"alice"}) == []
    stale.parent.mkdir()
    stale.write_text("Unexpected stale output.", encoding="utf-8")
    output.write_text(sitemap.render_sitemap([*urls, ("/u/bob/", 0.7)]), encoding="utf-8")
    assert profileRedactionViolations(docs, {"alice"}) == [
        "[profile] non-public contributor @bob has a generated page",
        "[sitemap] non-public contributor @bob has a profile URL",
    ]

    # A disappeared handle must not survive even if the next snapshot is empty.
    index.write_text('{"buckets": {}}', encoding="utf-8")
    assert profiles.generate_pages(index, docs / "u") == 0
    assert not public.parent.exists()
    assert not stale.parent.exists()


@pytest.mark.skipif(not shutil.which("node"), reason="atlas prerender requires Node.js")
def test_real_prerender_uses_empty_named_snapshot_not_stale_docs_index(tmp_path, monkeypatch):
    docs = tmp_path / "stale-docs"
    oldIndex = docs / "graph/named/index.json"
    oldIndex.parent.mkdir(parents=True)
    oldIndex.write_text(json.dumps({"buckets": {"test": [
        {"id": "alice/public", "contributor": "alice", "level": "2★", "name": "Public Skill"},
    ]}}), encoding="utf-8")
    (docs / "graph/gaia.json").write_text('{"skills": []}', encoding="utf-8")
    index = tmp_path / "empty-index.json"
    index.write_text('{"buckets": {}}', encoding="utf-8")
    monkeypatch.setattr(profiles, "DOCS_DIR", docs)
    out = tmp_path / "output/u"

    assert profiles.generate_pages(index, out) == 0
    landing = (out / "index.html").read_text(encoding="utf-8")
    # Assert against the prerendered view, not only the fallback shell.
    assert "Contributors</h1>" in landing
    assert "0 on the record" in landing
    assert "@alice" not in landing


def test_no_node_keeps_fresh_shells_for_the_changed_default_snapshot(tmp_path, monkeypatch):
    defaultIndex = tmp_path / "docs/graph/named/index.json"
    defaultIndex.parent.mkdir(parents=True)
    public = {"id": "alice/active", "contributor": "alice", "level": "2★"}
    demoted = {"id": "bob/demoted", "contributor": "bob", "level": "1★"}
    defaultIndex.write_text(json.dumps({"buckets": {"test": [public, demoted]}}))
    committed = tmp_path / "docs/u"
    committed.mkdir()
    (committed / "index.html").write_text(profiles.build_directory_page({
        "alice": [public], "bob": [{**demoted, "level": "2★"}],
    }), encoding="utf-8")
    monkeypatch.setattr(profiles, "NAMED_JSON", defaultIndex)
    monkeypatch.setattr(profiles, "OUT_DIR", committed)
    monkeypatch.setattr(shutil, "which", lambda *_: None)
    out = tmp_path / "staging/u"

    assert profiles.generate_pages(defaultIndex, out) == 1
    assert (out / "alice/index.html").is_file()
    assert not (out / "bob/index.html").exists()
    landing = (out / "index.html").read_text(encoding="utf-8")
    assert "@alice" in landing
    assert "@bob" not in landing
