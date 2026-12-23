"""Regression tests for the legacy changelog-sidebar HTML sink migration."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "docs" / "meta" / "reports"
LEGACY = (
    "          item.innerHTML = `<div style=\"font-family:'JetBrains Mono',monospace;font-size:0.7rem;"
    "color:#666;margin-bottom:0.3rem\">${new Date(ev.timestamp).toLocaleDateString()} · "
    "${ev.action.toUpperCase()}</div><div style=\"font-weight:500;font-size:0.9rem;color:#fff\">"
    "${ev.skillName}</div><div style=\"font-size:0.8rem;color:#aaa;margin-top:0.2rem\">"
    "${ev.details}</div>`;\n"
)
MULTILINE = """          item.innerHTML = `
            <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.7rem; color: #666; margin-bottom: 0.3rem;">
              ${new Date(ev.timestamp).toLocaleDateString()} · ${ev.action.toUpperCase()}
            </div>
            <div style="font-weight: 500; font-size: 0.9rem; color: #fff;">${ev.skillName}</div>
            <div style="font-size: 0.8rem; color: #aaa; margin-top: 0.2rem;">${ev.details}</div>
          `;
"""


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tool = load("migrate_meta_changelog_sink")
addPost = load("add_post")


def page(sink):
    return (
        "<script>\n        events.slice(0, 50).forEach(ev => {\n"
        "          const item = document.createElement('div');\n"
        "          item.style.cssText = 'margin-bottom:1rem';\n"
        f"{sink}          body.appendChild(item);\n        }});\n</script>\n"
    )


def test_migrated_block_is_contained_in_add_post_changelog_js():
    new, status = tool.migrate(page(LEGACY))
    assert status == "migrated"
    block = new.split("item.style.cssText = 'margin-bottom:1rem';\n")[1].split("          body.appendChild(item);")[0]
    assert block in addPost._CHANGELOG_JS
    assert "innerHTML" not in new
    assert new.count("          body.appendChild(item);") == 1


def test_multiline_variant_keeps_its_own_style_strings():
    new, status = tool.migrate(page(MULTILINE))
    assert status == "migrated"
    assert "innerHTML" not in new
    assert "header.style.cssText = \"font-family: 'JetBrains Mono', monospace; font-size: 0.7rem; color: #666; margin-bottom: 0.3rem;\";" in new
    assert "title.style.cssText = 'font-weight: 500; font-size: 0.9rem; color: #fff;';" in new
    assert "header.textContent = " in new and "details.textContent = ev.details || '';" in new


def test_migration_is_idempotent_and_touches_nothing_else():
    once, _ = tool.migrate(page(LEGACY))
    twice, status = tool.migrate(once)
    assert status == "already" and twice == once
    assert once.startswith(page("").split("          body.appendChild")[0])
    assert once.endswith("          body.appendChild(item);\n        });\n</script>\n")


@pytest.mark.parametrize(
    "text",
    [
        "<script>nothing here</script>",
        page(LEGACY) + page(LEGACY),
        page(LEGACY.replace("${ev.details}", "${ev.other}")),
        page("          item.innerHTML = `<b>${x}</b>`;\n"),
    ],
)
def test_refuses_absent_ambiguous_or_unknown_templates(text):
    with pytest.raises(ValueError):
        tool.migrate(text)


def test_cli_check_writes_nothing(tmp_path):
    target = tmp_path / "report.html"
    target.write_text(page(LEGACY), encoding="utf-8")
    assert tool.main(["--check", str(target)]) == 0
    assert "item.innerHTML" in target.read_text(encoding="utf-8")
    assert tool.main([str(target)]) == 0
    assert "item.innerHTML" not in target.read_text(encoding="utf-8")
    assert tool.main([str(tmp_path / "missing.html")]) == 1


def test_no_published_report_assigns_interpolated_template_to_innerhtml():
    pattern = re.compile(r"\.innerHTML\s*=\s*`[^`]*\$\{")
    offenders = [p.name for p in sorted(REPORTS.glob("*.html")) if pattern.search(p.read_text(encoding="utf-8"))]
    assert offenders == []


def test_yggdrasil_iv_figures_helper_has_no_dead_html_branch():
    fragment = ROOT / "docs" / "meta" / "2026-10-YGGDRASIL-IV" / "figures.frag"
    pages = [fragment, *sorted(REPORTS.glob("2026-10-31-yggdrasil-iv-*.html"))]
    assert len(pages) == 2
    for path in pages:
        assert "e.innerHTML=a[k]" not in path.read_text(encoding="utf-8"), path.name
