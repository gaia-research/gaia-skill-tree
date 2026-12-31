from pathlib import Path, PureWindowsPath
import sys
import json
import tomllib
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import generateSkillDossiers as ref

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
    assert "Original source link is not available" in result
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
        content = path.read_text()
        assert f'<link rel="canonical" href="{url}">' in content
        version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
        assert f'/css/styles.css?v={version}' in content
        assert f'/css/atlas.css?v={version}' in content
        assert "window.GAIA_VERSION" not in content
        assert "http-equiv" not in content

def test_repo_source_label_is_not_a_skill_file_claim():
    for source in ("https://github.com/a/repo", "https://github.com/a/repo/blob/main/SKILL.md"):
        result = ref.render("a/public", entry("a/public", links={"github": source}))
        assert f'href="{source}">Original source on GitHub' in result
        assert "Read the original skill instructions" not in result

def test_json_ld_paths_use_posix_separators_even_on_windows(tmp_path, monkeypatch):
    named = tmp_path / "graph/named/index.json"
    named.parent.mkdir(parents=True)
    named.write_text(json.dumps({"buckets": {"test": [entry("a/public")]}}))
    # Model a Windows relative path in the generator without needing Windows I/O.
    original = type(tmp_path).relative_to
    def windows_relative(self, *args, **kwargs):
        return PureWindowsPath(original(self, *args, **kwargs))
    monkeypatch.setattr(type(tmp_path), "relative_to", windows_relative)
    for path, content in ref.expected_pages(tmp_path).items():
        url = ref.BASE + "/" + path.relative_to(tmp_path).as_posix()
        if url.endswith("/index.html"):
            url = url[:-len("index.html")]
        assert f'"url": "{url}"' in content
