"""Share-card medallion rasterization safeguards."""

import base64
import re

import pytest

PIL_Image = pytest.importorskip("PIL.Image")

from scripts import generateOgCards


def test_og_medallion_inliner_transcodes_webp_to_png_data_uri():
    href = "/assets/ascension-overdrive/aov4-c5-suite-ultimate-hero.webp"
    svg = f'<svg><image href="{href}" xlink:href="{href}"/></svg>'

    inlined = generateOgCards._inline_medallion_assets(svg)

    assert href not in inlined
    assert "data:application/octet-stream" not in inlined
    assert "data:image/png;base64," in inlined

    match = re.search(r"data:image/png;base64,([A-Za-z0-9+/=]+)", inlined)
    assert match, "expected an inlined PNG data URI"
    encoded = match.group(1)
    assert len(encoded) < 1_000_000
    assert base64.b64decode(encoded)[:8] == b"\x89PNG\r\n\x1a\n"


def _origin_skill():
    return {
        "id": "author/tool", "name": "Synthetic Tool", "contributor": "author", "origin": True,
        "genericSkillRef": "tool", "level": "4★", "branch": "suite", "title": "Synthetic Tool",
        "description": "A synthetic Origin holder for the share card.", "trustMagnitude": 120.0,
        "overallTrustGrade": "A", "rank": 4, "rankWord": "Extra", "medallion": "suite-4",
    }


def test_origin_card_carries_no_css_variables():
    # The wreath asset is styled by CSS variables on the site. A standalone card has no
    # stylesheet, so the copy inlined into it must carry plain colours.
    assert "var(" in (generateOgCards.DOCS_DIR / "assets" / "origin-wreath-gold.svg").read_text(encoding="utf-8")
    svg = generateOgCards.build_og_svg(_origin_skill())
    assert "var(" not in svg
    # The rank line's star goes through the raster-safe symbol font, or the PNG shows an empty box.
    assert f'<tspan font-family="{generateOgCards.SYMBOL_FONT}">★</tspan>' in svg
    resolved = generateOgCards._resolve_css_vars(
        '<stop stop-color="var(--tier-fusion, #000000)"/><stop stop-color="var(--no-such-token, #123456)"/><stop stop-color="var(--no-such-token)"/>'
    )
    assert "var(" not in resolved
    assert "#123456" in resolved, "an unknown token falls back to its own fallback"
    assert "#000000" not in resolved, "a token the tokens file defines wins over the fallback"


def test_origin_card_renders_to_png_through_cairosvg(tmp_path):
    # Regression (2026-11-28): cairosvg cannot parse var(), so every Origin holder's card
    # failed to rasterize ("invalid literal for int() with base 16") and shipped no PNG.
    cairosvg = pytest.importorskip("cairosvg")
    svg = generateOgCards._inline_medallion_assets(generateOgCards.build_og_svg(_origin_skill()))
    target = tmp_path / "card.png"
    cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=str(target),
                     output_width=generateOgCards.OG_W, output_height=generateOgCards.OG_H)
    assert target.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    with PIL_Image.open(target) as image:
        assert image.size == (generateOgCards.OG_W, generateOgCards.OG_H)
    assert generateOgCards.try_render_png(generateOgCards.build_og_svg(_origin_skill()), tmp_path / "again.png")


def test_origin_value_fits_inside_the_card_in_a_true_monospace_face():
    # librsvg (the PNG regeneration workflow) sets this value in a real monospace font, about
    # 0.6 em per character. A long capability name must still end before the right margin.
    import re as _re
    skill = dict(_origin_skill(), genericSkillRef="founder-mode-orchestration")
    svg = generateOgCards.build_og_svg(skill)
    match = _re.search(r'<text x="(\d+)" y="\d+" font-family="[^"]*" font-size="([\d.]+)" fill="[^"]*">Founder Mode Orchestration</text>', svg)
    assert match, "the Origin value is drawn"
    start, size = float(match.group(1)), float(match.group(2))
    assert start + len("Founder Mode Orchestration") * size * 0.6 <= 1130
    assert size >= 14, "still legible"
