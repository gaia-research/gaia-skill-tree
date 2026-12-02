"""Contributor pages and sitemap URLs follow effective rank, including demotion."""
import json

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
