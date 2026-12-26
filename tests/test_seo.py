"""
tests/test_seo.py — W5 SEO surface smoke tests.

Covers:
  - sitemap contains all required routes
  - JSON-LD injection is idempotent
  - docs/okf/index.json is deterministic (same inputs → same JSON)
  - robots.txt allows /skills/ and /benchmarks/
"""
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = REPO_ROOT / "docs"
SCRIPTS_DIR = REPO_ROOT / "scripts"


# ── helpers ───────────────────────────────────────────────────────────────────

def _run(script: str, *args) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / script), *args],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )


# ── sitemap tests ─────────────────────────────────────────────────────────────

def test_sitemap_contains_all_known_routes():
    """docs/sitemap.xml must contain all six required W5 routes."""
    sitemap_path = DOCS_DIR / "sitemap.xml"
    assert sitemap_path.exists(), "docs/sitemap.xml missing"
    content = sitemap_path.read_text(encoding="utf-8")
    required = [
        "https://gaiaskilltree.com/skills/",
        "https://gaiaskilltree.com/benchmarks/",
        "https://gaiaskilltree.com/reports/",
        "https://gaiaskilltree.com/api/",
        "https://gaiaskilltree.com/heroes/",
        "https://gaiaskilltree.com/trending/",
    ]
    for url in required:
        assert url in content, f"sitemap.xml missing expected URL: {url}"


def test_sitemap_script_check_passes():
    """generateSitemap.py --check should exit 0 (sitemap is up to date)."""
    result = _run("generateSitemap.py", "--check")
    assert result.returncode == 0, (
        f"generateSitemap.py --check failed:\n{result.stdout}\n{result.stderr}"
    )


def test_sitemap_has_skills_priority():
    """The /skills/ entry should carry priority 0.8."""
    sitemap_path = DOCS_DIR / "sitemap.xml"
    content = sitemap_path.read_text(encoding="utf-8")
    # Find the skills url block
    m = re.search(
        r"<url>\s*<loc>https://gaiaskilltree\.com/skills/</loc>.*?</url>",
        content,
        re.DOTALL,
    )
    assert m, "/skills/ not found in sitemap"
    assert "<priority>0.8</priority>" in m.group(0), "/skills/ priority should be 0.8"


# ── JSON-LD tests ─────────────────────────────────────────────────────────────

def test_jsonld_check_passes():
    """injectJsonLd.py --check should pass after the injection pass already ran."""
    result = _run("injectJsonLd.py", "--check")
    assert result.returncode == 0, (
        f"injectJsonLd.py --check failed:\n{result.stdout}\n{result.stderr}"
    )


def test_jsonld_idempotent():
    """Running injectJsonLd.py twice produces the same output (idempotent)."""
    import tempfile, shutil

    # Copy docs to a temp dir, inject once, inject again, compare
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_docs = Path(tmpdir) / "docs"
        shutil.copytree(str(DOCS_DIR), str(tmp_docs))

        # Helper: inject into the temp docs dir via direct module call
        def _inject_dir(docs_path: Path):
            import importlib.util, types
            spec = importlib.util.spec_from_file_location(
                "injectJsonLd", str(SCRIPTS_DIR / "injectJsonLd.py")
            )
            mod = importlib.util.module_from_spec(spec)
            # Override DOCS_DIR in the module
            spec.loader.exec_module(mod)
            # Patch the module's DOCS_DIR and re-run main
            orig = mod.DOCS_DIR
            mod.DOCS_DIR = docs_path
            mod.main([])
            mod.DOCS_DIR = orig

        _inject_dir(tmp_docs)
        # Capture state after first injection
        state1 = {
            str(p.relative_to(tmp_docs)): p.read_text(encoding="utf-8")
            for p in sorted(tmp_docs.rglob("*.html"))
            if "data-injector=\"gaia-json-ld\"" in p.read_text(encoding="utf-8")
        }

        _inject_dir(tmp_docs)
        # Capture state after second injection
        state2 = {
            str(p.relative_to(tmp_docs)): p.read_text(encoding="utf-8")
            for p in sorted(tmp_docs.rglob("*.html"))
            if "data-injector=\"gaia-json-ld\"" in p.read_text(encoding="utf-8")
        }

    assert state1 == state2, "JSON-LD injection is NOT idempotent (second pass changed output)"
    assert len(state1) > 0, "Expected at least one HTML file with JSON-LD after injection"


def test_jsonld_home_has_website_type():
    """docs/index.html should contain a WebSite JSON-LD block."""
    home = DOCS_DIR / "index.html"
    assert home.exists()
    content = home.read_text(encoding="utf-8")
    assert "data-injector=\"gaia-json-ld\"" in content, "docs/index.html missing JSON-LD block"
    assert '"@type": "WebSite"' in content, "docs/index.html should have WebSite schema type"


# ── OKF index tests ───────────────────────────────────────────────────────────

def test_okf_index_exists():
    """docs/okf/index.json should exist after buildSkillsIndex.py ran."""
    assert (DOCS_DIR / "okf" / "index.json").exists(), "docs/okf/index.json missing"


def test_okf_index_deterministic():
    """buildSkillsIndex.py --check exits 0 (index matches what would be generated)."""
    result = _run("buildSkillsIndex.py", "--check")
    assert result.returncode == 0, (
        f"buildSkillsIndex.py --check failed:\n{result.stdout}\n{result.stderr}"
    )


def test_okf_index_shape():
    """docs/okf/index.json matches expected schema shape."""
    index_path = DOCS_DIR / "okf" / "index.json"
    data = json.loads(index_path.read_text(encoding="utf-8"))
    assert data.get("schemaVersion") == "1.0.0", "schemaVersion should be '1.0.0'"
    assert data.get("generatedAt") is None, "generatedAt should be null (frozen)"
    assert isinstance(data.get("families"), list), "families should be a list"
    family_ids = [f["id"] for f in data["families"]]
    # extra/ultimate are retired types, kept as empty entries for outside readers.
    for required_id in ["basic", "extra", "ultimate", "fusion"]:
        assert required_id in family_ids, f"Expected family '{required_id}' in index.json"
    for family in data["families"]:
        assert "count" in family
        assert "skills" in family
        assert family["count"] == len(family["skills"])


def test_okf_index_lists_fusion_skills():
    """The index used to know only the retired types, so it listed no fusions (#1230, slice 2).

    It is compared with the committed pages, not with the registry: a curation PR
    leaves docs/okf/ alone, so the bundle may lag behind registry/nodes/."""
    fusions = [
        path for path in (REPO_ROOT / "registry" / "nodes").rglob("*.json")
        if json.loads(path.read_text(encoding="utf-8"))["type"] == "fusion"
    ]
    assert fusions, "no fusions in registry/nodes; this test no longer checks anything"

    okf = DOCS_DIR / "okf"
    data = json.loads((okf / "index.json").read_text(encoding="utf-8"))
    listed = {s["id"] for f in data["families"] if f["id"] == "fusion" for s in f["skills"]}
    assert listed, f"registry has {len(fusions)} fusions but docs/okf/index.json lists none"
    pages = {p.stem for p in (okf / "skills" / "fusion").glob("*.md")} - {"index"}
    assert listed == pages


def test_okf_index_reads_escaped_frontmatter(tmp_path):
    """Page values are JSON strings: escapes are decoded and inner quotes don't cut the text."""
    spec = importlib.util.spec_from_file_location(
        "buildSkillsIndex_1230", SCRIPTS_DIR / "buildSkillsIndex.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    page = tmp_path / "combo.md"
    page.write_text(
        '---\ntitle: "The \\"Combo\\" skill"\ndescription: "Build \\u2014 then test."\n---\n\n# Combo\n',
        encoding="utf-8")
    assert module._parse_skill(page) == {
        "id": "combo", "name": 'The "Combo" skill', "summary": "Build \u2014 then test."}


def test_okf_index_pages_link_fusions_to_real_pages():
    """The bundle's root and folder index pages list fusions, and each link resolves."""
    okf = DOCS_DIR / "okf"
    for index in (okf / "index.md", okf / "skills" / "fusion" / "index.md"):
        links = re.findall(r"\]\((/skills/[^)]+)\)", index.read_text(encoding="utf-8"))
        assert any(link.startswith("/skills/fusion/") for link in links), index
        assert [link for link in links if not (okf / link.lstrip("/")).is_file()] == [], index


# ── robots.txt tests ──────────────────────────────────────────────────────────

def test_robots_allows_skills():
    """docs/robots.txt must allow /skills/."""
    robots = (DOCS_DIR / "robots.txt").read_text(encoding="utf-8")
    assert "Allow: /skills/" in robots, "robots.txt missing 'Allow: /skills/'"


def test_robots_allows_benchmarks():
    """docs/robots.txt must allow /benchmarks/."""
    robots = (DOCS_DIR / "robots.txt").read_text(encoding="utf-8")
    assert "Allow: /benchmarks/" in robots, "robots.txt missing 'Allow: /benchmarks/'"


def test_robots_skills_not_disallowed():
    """robots.txt must not disallow /skills/."""
    robots = (DOCS_DIR / "robots.txt").read_text(encoding="utf-8")
    assert "Disallow: /skills/" not in robots, "robots.txt has 'Disallow: /skills/'"
