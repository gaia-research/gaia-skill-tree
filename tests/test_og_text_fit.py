"""Every share-card text line stays 40 px inside the inner frame, in the runner's fallback fonts.

The CI runner (ubuntu, librsvg) has none of the card's design fonts and falls back to DejaVu, which
is wider than the design faces. This measures each generated line with the real DejaVu TTFs; the
test skips when they are not installed (set GAIA_DEJAVU_DIR to a directory holding them).
"""
import html
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

spec = importlib.util.spec_from_file_location("generate_og_cards_fit", ROOT / "scripts" / "generateOgCards.py")
cards = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cards)

NAMED = ROOT / "docs" / "graph" / "named" / "index.json"
LIMIT = cards.TEXT_RIGHT
FACES = {
    ("serif", True): "DejaVuSerif-Italic.ttf",
    ("serif", False): "DejaVuSerif.ttf",
    ("sans", False): "DejaVuSans-Bold.ttf",
    ("mono", False): "DejaVuSansMono.ttf",
}
TEXT_RE = re.compile(r"<text ([^>]*)>([^<]*)</text>")


def dejavuDir():
    candidates = [os.environ.get("GAIA_DEJAVU_DIR", ""), "/usr/share/fonts/truetype/dejavu",
                  "/tmp/dejavu-dl/dejavu-fonts-ttf-2.37/ttf"]
    try:
        import matplotlib
        candidates.append(os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data/fonts/ttf"))
    except ImportError:
        pass
    for path in candidates:
        if path and all((Path(path) / name).exists() for name in FACES.values()):
            return Path(path)
    return None


def allSkills():
    data = json.loads(NAMED.read_text(encoding="utf-8"))
    return [s for bucket in data["buckets"].values() for s in bucket
            if s.get("contributor") and s.get("id") and not cards.is_redacted(s.get("level", ""))]


def lines(svg):
    """Yield (x, anchor, size, spacing, face key, text) for every card text that can grow."""
    for attrs, text in TEXT_RE.findall(svg):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', attrs))
        family = a.get("font-family", "")
        kind = "serif" if family.startswith("'PT Serif'") else "sans" if "Bricolage" in family else "mono"
        yield (float(a["x"]), a.get("text-anchor", "start"), float(a["font-size"]),
               float(a.get("letter-spacing", 0)), (kind, a.get("font-style") == "italic"), html.unescape(text))


def widths(svg, fonts):
    out = []
    for x, anchor, size, spacing, key, text in lines(svg):
        if anchor == "end":
            continue  # right-anchored brand mark, not a growing line
        width = fonts[key].getlength(text) * size / 2048 + spacing * len(text)
        out.append((x + width, x, width, size, text))
    return out


@pytest.fixture(scope="module")
def fonts():
    path = dejavuDir()
    if path is None:
        pytest.skip("DejaVu TTFs not available (set GAIA_DEJAVU_DIR); needed to measure the CI runner's fallback fonts")
    from PIL import ImageFont
    return {key: ImageFont.truetype(str(path / name), 2048) for key, name in FACES.items()}


def test_every_card_line_fits_inside_the_frame_in_dejavu(fonts):
    over = []
    for skill in allSkills():
        for right, x, width, size, text in widths(cards.build_og_svg(skill), fonts):
            if right > LIMIT + 0.5:
                over.append((skill["id"], text, round(right, 1)))
    assert not over, f"lines cross the {LIMIT}px limit: {over[:5]}"


def test_builtin_metrics_agree_with_the_real_fonts(fonts):
    """The shipped width tables must never under-measure the real DejaVu faces."""
    for text, kind, key in [("/writing-plans", "serif", ("serif", True)),
                            ("Gstack — Garry Tan's Full-Stack Agent Skills", "serif", ("serif", False)),
                            ("@some-long-contributor-handle", "sans", ("sans", False)),
                            ("Generic Skill Name Value", "mono", ("mono", False))]:
        real = fonts[key].getlength(text) / 2048 * 30
        assert cards.measure(text, kind, 30) >= real - 0.5
