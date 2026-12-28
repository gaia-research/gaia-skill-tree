"""Regression guard for the retired 6★ rank word on the src/gaia_cli surfaces (#1230).

scripts/check_rank_vocabulary.py does not scan src/, so the agent guides and the
colour-role comment in formatting.py could keep the banned word unnoticed. The
6★ rank is Apex on the Suite branch and Unique Impossible on the Unique branch
(CONTEXT.md § Rank names). 'Transcendent' is retired under Yggdrasil II.
"""

import re
from pathlib import Path

import pytest


REPO = Path(__file__).resolve().parents[1]
AGENT_GUIDES = [
    REPO / "src" / "gaia_cli" / "CLAUDE.md",
    REPO / "src" / "gaia_cli" / "GEMINI.md",
]
SURFACES = AGENT_GUIDES + [REPO / "src" / "gaia_cli" / "formatting.py"]
BANNED = re.compile(r"\bTranscendent\b", re.IGNORECASE)
# scripts/inspectTrustMagnitude.py fills these in to make its HTML reports.
TEMPLATES = sorted((REPO / "scripts").glob("*.html"))


@pytest.mark.parametrize("path", SURFACES, ids=lambda p: p.name)
def test_surface_has_no_banned_six_star_word(path):
    text = path.read_text(encoding="utf-8")
    assert not BANNED.search(text), f"banned 6★ rank word in {path.relative_to(REPO)}"


@pytest.mark.parametrize("path", TEMPLATES, ids=lambda p: p.name)
def test_report_template_has_no_retired_rank_word(path):
    found = re.findall(r"\b(?:Transcendent|Hardened)\b", path.read_text(encoding="utf-8"))
    assert not found, f"retired rank word in {path.relative_to(REPO)}"


def test_the_report_templates_are_still_there():
    assert {"inspect_skill.html", "leaderboard.html"} <= {path.name for path in TEMPLATES}


@pytest.mark.parametrize("path", AGENT_GUIDES, ids=lambda p: p.name)
def test_six_star_bullet_names_canonical_ranks(path):
    bullets = [
        line for line in path.read_text(encoding="utf-8").splitlines()
        if line.startswith("- `6★`")
    ]
    assert len(bullets) == 1, f"expected one 6★ rank bullet in {path.name}"
    assert "Apex" in bullets[0]
    assert "Unique Impossible" in bullets[0]
