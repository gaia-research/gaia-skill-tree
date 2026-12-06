"""Suite roots must not link a non-SKILL.md source (five-rule audit F1, #2668).

`gaia skills install` installs a suite root whenever its links.github is set and
reports the whole suite as failed when that source has no SKILL.md. Two suite
roots were fixed by hand with no check (4c4e8e32, 4e78f81a) and the same defect
stayed live on others; scripts/validate.py now catches it offline.
"""

import os
import sys

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

from scripts.validate import knownSuiteRootFileLinks, validate_named_skills  # noqa: E402

GRAPH = {"skills": [{"id": "web-search"}]}


def writeNamed(namedDir, slug, github=None, suite=True):
    authorDir = namedDir / "fake_author"
    authorDir.mkdir(parents=True, exist_ok=True)
    lines = [
        "---",
        f"id: fake_author/{slug}",
        f"name: {slug}",
        "contributor: fake_author",
        "origin: true",
        "genericSkillRef: web-search",
        "status: named",
        "level: 4★",
        f"title: {slug}",
        "description: Synthetic fixture for the suite-root link check.",
    ]
    if github is not None:
        lines += ["links:", f"  github: {github}"]
    if suite:
        lines += ["suiteComponents:", "  - fake_author/component-a", "  - fake_author/component-b"]
    lines += ["createdAt: '2026-12-06'", "updatedAt: '2026-12-06'", "---", ""]
    (authorDir / f"{slug}.md").write_text("\n".join(lines), encoding="utf-8")


def run(tmp_path, capsys):
    errors = validate_named_skills(GRAPH, named_dir=str(tmp_path))
    return [e for e in errors if "suite root" in e], [
        line for line in capsys.readouterr().out.splitlines() if "suite root" in line
    ]


@pytest.mark.parametrize("path", ["README.md", "docs/guide.md", "skills/x/skill.json"])
def test_suite_root_linking_a_non_skill_file_is_an_error(tmp_path, capsys, path):
    writeNamed(tmp_path, "readme-suite", f"https://github.com/o/r/blob/0123abc/{path}")
    errors, warnings = run(tmp_path, capsys)
    assert len(errors) == 1 and warnings == []
    assert "fake_author/readme-suite" in errors[0]
    assert 'gaia dev update-named fake_author/readme-suite --github-link ""' in errors[0]


@pytest.mark.parametrize("url", ["https://github.com/o/r", "https://github.com/o/r/"])
def test_suite_root_linking_a_bare_repo_is_a_warning(tmp_path, capsys, url):
    writeNamed(tmp_path, "bare-suite", url)
    errors, warnings = run(tmp_path, capsys)
    assert errors == []
    assert len(warnings) == 1 and "[WARN]" in warnings[0] and "fake_author/bare-suite" in warnings[0]


def test_suite_root_without_link_and_skill_md_links_are_clean(tmp_path, capsys):
    writeNamed(tmp_path, "no-link-suite")
    writeNamed(tmp_path, "skill-md-suite", "https://github.com/o/r/blob/main/skills/x/SKILL.md")
    writeNamed(tmp_path, "plain-skill", "https://github.com/o/r/blob/main/skills/x/SKILL.md", suite=False)
    writeNamed(tmp_path, "plain-readme", "https://github.com/o/r/blob/main/README.md", suite=False)
    writeNamed(tmp_path, "plain-bare", "https://github.com/o/r", suite=False)
    # A blob link to a directory (no "." in the last segment) can install, so it is not flagged.
    writeNamed(tmp_path, "dir-suite", "https://github.com/o/r/blob/main/skills/x")
    assert run(tmp_path, capsys) == ([], [])


def test_lowercase_skill_md_is_left_to_the_casing_check(tmp_path, capsys):
    writeNamed(tmp_path, "case-suite", "https://github.com/o/r/blob/main/skill.md")
    errors = validate_named_skills(GRAPH, named_dir=str(tmp_path))
    assert [e for e in errors if "suite root" in e] == []
    assert any("invalid casing" in e for e in errors)


def test_known_offender_baseline_is_exactly_the_four_live_records():
    # The baseline only shrinks: entries leave with the founder-approved data fix.
    assert knownSuiteRootFileLinks == {
        "addy-osmani/agent-skills",
        "disler/agent-fusion",
        "ruvnet/agentdb",
        "t3dotgg/tstack",
    }


def test_known_offender_is_downgraded_to_a_warning(tmp_path, capsys, monkeypatch):
    import scripts.validate as validate

    writeNamed(tmp_path, "readme-suite", "https://github.com/o/r/blob/main/README.md")
    monkeypatch.setattr(validate, "knownSuiteRootFileLinks", frozenset({"fake_author/readme-suite"}))
    errors, warnings = run(tmp_path, capsys)
    assert errors == []
    assert len(warnings) == 1 and "known offender" in warnings[0]
