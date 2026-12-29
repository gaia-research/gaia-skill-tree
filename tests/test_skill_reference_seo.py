from pathlib import Path
import sys
import json
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import generateSkillDossiers as ref
import generateSitemap as sitemap

def entry(sid, level="2★", status="named", **kw):
    return dict(id=sid, contributor=sid.split("/")[0], level=level, status=status,
                title="A < B", description='Quoted "description"', **kw)

def test_public_only_and_awaiting_override():
    public = entry("a/public")
    hidden = entry("a/hidden", "1★")
    awaiting = entry("a/awaiting", "4★")
    index = {"buckets": {"test": [public, hidden, awaiting, entry("a/redacted", redacted=True), entry("../escape"), entry("a/unpublished", status="awakened")]},
             "awaitingClassification": [awaiting]}
    assert set(ref.public_entries(index)) == {"a/public"}

def test_html_escapes_input_and_safe_origin():
    e = entry("a/public", links={"github": "javascript:alert(1)"})
    result = ref.render("a/public", e)
    assert "A &lt; B" in result and "&quot;description&quot;" in result
    assert "javascript:" not in result
    assert '<link rel="canonical" href="https://gaiaskilltree.com/named/records/a/public.html">' in result
    assert "/named/report.html?id=a%2Fpublic" in result

def test_demoted_reference_removed_and_check_detects(tmp_path):
    named = tmp_path / "graph/named/index.json"
    named.parent.mkdir(parents=True)
    named.write_text(json.dumps({"buckets": {"test": [entry("a/public")]}}))
    assert ref.generate(tmp_path)
    page = tmp_path / "named/records/a/public.html"
    assert page.exists() and not ref.generate(tmp_path, check=True)
    named.write_text(json.dumps({"buckets": {"test": [entry("a/public", "1★")]}}))
    assert ref.generate(tmp_path, check=True) and page.exists()
    assert ref.generate(tmp_path) and not page.exists()
    assert not ref.generate(tmp_path, check=True)

def test_current_pages_and_sitemap_match_exact_public_snapshot():
    docs = ROOT / "docs"
    expected = ref.expected_pages(docs)
    assert len(expected) > 100
    assert not ref.generate(docs, check=True)
    urls = {el.text for el in ET.parse(docs / "sitemap.xml").iterfind(".//{*}loc")}
    for path in expected:
        url = ref.BASE + "/" + path.relative_to(docs).as_posix()
        if url.endswith("/index.html"):
            url = url[:-len("index.html")]
        assert url in urls
        assert f'<link rel="canonical" href="{url}">' in path.read_text()
