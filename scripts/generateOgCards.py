#!/usr/bin/env python3
"""Gaia Skill Tree — share card (OG image) generator.

For each named skill, writes its share card at:
  docs/og/{handle}/{skillId}.svg   — the card (always generated)
  docs/og/{handle}/{skillId}.png   — raster render (if cairosvg or pillow available)

The card is the Share board's composition (prototype Share.dc.html), the same one the site's
share view draws: the crest, the rank in its own colour, the slash-slug, the title, the
holder in Honor Red and the Trust Magnitude, inside a gold frame. Every value comes from the
named index the build just wrote, so a link shared today previews the skill as it stands
today. Rank word, branch and level are the build's emitted fields, never a stored type; a
skill at one star or below gets no card.

Usage:
    python scripts/generateOgCards.py [--named PATH] [--out-dir PATH]

Exit codes:
    0 — Cards generated successfully
    1 — Fatal error
"""

import argparse
import base64
import html
import json
import math
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
from gaia_cli.redaction import REDACTED_HANDLE, is_redacted  # noqa: E402  single source of truth
NAMED_JSON = REPO_ROOT / "docs" / "graph" / "named" / "index.json"
GAIA_JSON = REPO_ROOT / "registry" / "gaia.json"
DOCS_DIR = REPO_ROOT / "docs"
OUT_DIR = DOCS_DIR / "og"

# Plate dimensions (logical px at 1x). Read by every helper.
OG_W = 1200
OG_H = 630
MARGIN = 48                # outer plate margin (top, left, right)
RULE_Y = 558               # y of the engraved rule above the marginal band
SIG_Y = 538                # baseline of the discoverer's signature line
TICK_Y = 38                # baseline of the RA/Dec tick row at the top
PLATE_NO_Y = 38            # baseline of the plate-class label

# ─── Two-column engraved-leaf geometry ────────────────────────────────────────
# The card is one catalogue leaf split into a type column (left) and a subject
# column (right). The medallion — the skill's own AOV4 stamp — fills the former
# dead zone on the right; the slug + signature keep the left. A hairline gutter
# rule separates them, echoing a real atlas plate's central fold.
COL_SPLIT_X = 720          # x of the vertical gutter rule between columns
MEDALLION_CX = 930         # centre-x of the medallion in the right column
MEDALLION_CY = 300         # centre-y of the medallion (optically above the rule)
MEDALLION_R = 206          # clip radius of the embedded medallion disc
MEDALLION_INLINE_PX = 560     # display-sized PNG data URI for rasterizers
# The AOV4 hero art is a 2048² image whose ornate ring disc spans ~77.7% of the
# frame, centred at (1024,1024). Placing the image at 2×MEDALLION_R/0.777 wide
# and offsetting so its centre lands on (MEDALLION_CX, MEDALLION_CY) fits the
# full ring inside the clip circle with the black corners cropped away.
_AOV_DISC_FRAC = 0.777

# ─── Atlas palette ────────────────────────────────────────────────────────────
# These two pigments are the entire ground+ink of every plate. They are SEALED
# to this generator — they do NOT propagate into tokens.css. The plates are a
# sub-surface inside the broader Gaia design system.
INK_NIGHT = "#0e0d20"          # OKLCH ~ oklch(13% 0.025 275); printed night-sky ground
CREAM_ENGRAVED = "#ebe5d4"     # OKLCH ~ oklch(92% 0.015  80); warm cream ink/linework

# ─── Brand voice tokens (resolved from DESIGN.md / styles.css) ────────────────
# Yggdrasil II rubric E4: the deprecated honor-red origin mark is replaced by
# gold. The discoverer's signature + `· ORIGIN ·` token now render in the same
# gold as the wreath / apex accent — no red anywhere.
SIGNATURE_GOLD = "#fbbf24"     # discoverer's signature + origin mark (was honor-red)
APEX_GOLD = "#fbbf24"          # suite plate-class accent + gutter tint (gold-leaning)
VIOLET_HALO = "#7c3aed"        # unique plate-class accent + gutter tint (darker register)
# E2/E7 contrast fix (Ygg-II W3c): VIOLET_HALO is ~3.1:1 on INK_NIGHT — fails WCAG AA.
# VIOLET_KICKER is the lighter text-safe violet used only for kicker/label fills;
# VIOLET_HALO stays for decorative strokes (gutter rule, halo ring) where contrast
# is not a readability requirement. oklch(68% 0.22 285) ≈ #a78bfa → 7.2:1 on INK_NIGHT.
VIOLET_KICKER = "#a78bfa"      # unique branch kicker text — WCAG AA+ on INK_NIGHT
SYMBOL_FONT = "'Apple Symbols','Arial Unicode MS','Noto Sans Symbols 2',sans-serif"
# Cairo/fontconfig on macOS resolves Georgia and a missing EB Garamond to
# Hiragino Sans. PT Serif is available to Cairo and macOS SVG viewers; the
# DejaVu fallback keeps Linux builds in the same serif register.
DISPLAY_FONT = "'PT Serif','DejaVu Serif','Times New Roman',serif"


def _svg_text(value: object) -> str:
    """Escape text and route Gaia/star symbols through a raster-safe font."""
    escaped = html.escape(str(value))
    for glyph in ("★", "⊘", "◉", "◆", "◇"):
        escaped = escaped.replace(
            glyph, f'<tspan font-family="{SYMBOL_FONT}">{glyph}</tspan>'
        )
    return escaped

# ─── AOV4 medallion lookup (mirrors docs/js/plaque.js `_aovStamp`) ────────────
# The subject art IS the skill's Ascension-Overdrive V4 stamp — the exact
# medallion its rank + branch earned across the graph. Suite/standard branches
# draw from the C family (c1..c6); the Unique branch from the D family (d4..d6).
# OG is a large surface, so every plate uses the `-hero` size tier.
AOV_SUITE_STEM = {
    1: "c1-suite-awakened", 2: "c2-suite-named", 3: "c3-suite-evolved",
    4: "c4-suite-extra", 5: "c5-suite-ultimate", 6: "c6-suite-apex",
}
AOV_UNIQUE_STEM = {
    4: "d4-unique", 5: "d5-unique-ultimate", 6: "d6-unique-impossible",
}


def aov_medallion_path(branch: str, rank: int) -> Path:
    """Repository path to the AOV4 `-hero` stamp for branch+rank."""
    if branch == "unique":
        stem = AOV_UNIQUE_STEM[max(4, min(6, rank))]
    else:
        stem = AOV_SUITE_STEM[max(1, min(6, rank))]
    return DOCS_DIR / "assets" / "ascension-overdrive" / f"aov4-{stem}-hero.webp"


def aov_medallion_href(branch: str, rank: int) -> str:
    """Same-origin relative href to the AOV4 `-hero` stamp for branch+rank.

    Root-relative (`/assets/…`) so the medallion resolves identically whether
    the SVG is served standalone at `/og/<handle>/<slug>.svg`, inlined into the
    share modal via innerHTML, or opened from a locally-served `docs/` root.
    """
    return "/" + aov_medallion_path(branch, rank).relative_to(DOCS_DIR).as_posix()


def _asset_data_uri(path: Path) -> str:
    """Return a raster-safe data URI for an embedded OG image asset.

    CairoSVG/librsvg environments frequently fail one of the two things our
    share cards need: resolving a root-relative `/assets/...webp` from a file
    render, or decoding WebP from inside SVG.  Prefer a PNG data URI when
    Pillow is available; fall back to a correctly-typed WebP data URI so
    browser SVG rendering still works.
    """
    try:
        from PIL import Image
        from io import BytesIO

        with Image.open(path) as img:
            img.thumbnail((MEDALLION_INLINE_PX, MEDALLION_INLINE_PX), Image.Resampling.LANCZOS)
            buf = BytesIO()
            img.save(buf, format="PNG", optimize=True)
        encoded = base64.b64encode(buf.getvalue()).decode("ascii")
        return f"data:image/png;base64,{encoded}"
    except Exception:
        mime = "image/webp" if path.suffix.lower() == ".webp" else "application/octet-stream"
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"data:{mime};base64,{encoded}"


def _inline_medallion_assets(svg_content: str) -> str:
    """Inline AOV art for standalone SVG downloads and raster rendering.

    The public SVG intentionally references same-origin `/assets/...webp` so it
    stays small and renders in browsers.  PNG generation must be self-contained:
    batch rasterizers run from the filesystem and/or Cairo builds without WebP
    loaders otherwise silently drop the medallion while still producing a PNG.
    """
    for path in sorted((DOCS_DIR / "assets" / "ascension-overdrive").glob("aov4-*-hero.webp")):
        href = "/" + path.relative_to(DOCS_DIR).as_posix()
        if href not in svg_content:
            continue
        svg_content = svg_content.replace(href, _asset_data_uri(path))
    return svg_content


# ─── Branch / rank readers (Yggdrasil II — build-first) ───────────────────────
# Taxonomy is resolved once by the named-index build. OG generation is a strict,
# read-only consumer of its emitted `branch` and `rankWord` fields: this module
# must never call a taxonomy resolver or derive a branch from `type`.


def og_branch(entry: dict) -> str:
    """Read the build-emitted branch, failing on stale/unbuilt input."""
    branch = str(entry.get("branch") or "").strip().lower()
    if branch not in {"standard", "suite", "unique"}:
        skill_id = entry.get("id") or entry.get("name") or "<unknown>"
        raise ValueError(
            f"{skill_id}: missing/invalid emitted branch {branch!r}; "
            "rebuild docs/graph/named/index.json first"
        )
    return branch


def og_rank_word(entry: dict) -> str:
    """Read the build-emitted rank word, failing on stale/unbuilt input."""
    word = str(entry.get("rankWord") or "").strip()
    if not word:
        skill_id = entry.get("id") or entry.get("name") or "<unknown>"
        raise ValueError(
            f"{skill_id}: missing emitted rankWord; "
            "rebuild docs/graph/named/index.json first"
        )
    return word


def og_rank_label(rank: int, emitted_word: str) -> str:
    """Top-right plate label from the build-emitted rank vocabulary."""
    return f"{emitted_word} · {rank}★" if rank > 0 else "Basic"


# Plate-class word — the atlas classification for the card's SUBJECT column,
# keyed on the build-emitted branch + rank (never a stored type). Reads in the
# top-left kicker above the plate-class rule; the celestial noun tells the
# reader what kind of body the medallion depicts.
def og_plate_class(rank: int, branch: str) -> str:
    if branch == "unique":
        return "SINGULARITY"
    if rank >= 6:
        return "APEX · SUPERNOVA"
    if rank >= 4:
        return "STELLAR"
    return "FIELD BODY"


def level_num(level: str) -> int:
    if not level:
        return 0
    try:
        return int("".join(c for c in level if c.isdigit()))
    except ValueError:
        return 0


def resolveTrustData(skill: dict, fallbackMag: str) -> tuple[str, str]:
    tm = skill.get("trustMagnitude")
    if tm is not None:
        try:
            tmVal = float(tm)
            magStr = f"{tmVal:.1f}" if tmVal > 0 else fallbackMag
        except (ValueError, TypeError):
            magStr = fallbackMag
    else:
        magStr = fallbackMag

    grade = skill.get("overallTrustGrade", "")
    if grade and grade.lower() != "ungraded":
        gradeStr = f"GRADE {grade.upper()}"
    else:
        gradeStr = ""
    return magStr, gradeStr


def truncate(text: str, max_len: int) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 1] + "…"


# ─── Cataloguing helpers ──────────────────────────────────────────────────────

_ROMAN = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]


def to_roman(n: int) -> str:
    if n < 0 or n >= len(_ROMAN):
        return str(n)
    return _ROMAN[n]


def slug_after_slash(skill: dict) -> str:
    raw_id = skill.get("id", "") or ""
    if "/" in raw_id:
        return raw_id.split("/", 1)[1]
    ref = skill.get("genericSkillRef") or raw_id
    return ref or ""


def designation_year(skill: dict) -> str:
    """Return the catalogue year — uses createdAt if available, else 2026."""
    created = skill.get("createdAt") or skill.get("updatedAt") or ""
    if isinstance(created, str) and len(created) >= 4 and created[:4].isdigit():
        return created[:4]
    return "2026"


def autoscale_font(text: str, default_px: int, available_w: float, avg_glyph_ratio: float = 0.46) -> int:
    """Roughly fit `text` into `available_w` by shrinking the font size.

    PT Serif at weight 600 averages ~0.46× the font-size per glyph at the
    sizes we render. This is approximate but good enough for the slug — long
    skill slugs (e.g. /agent-systems-architecture-toolkit) need to drop from
    88px down toward 56px to clear the right margin.
    """
    if not text:
        return default_px
    needed = len(text) * default_px * avg_glyph_ratio
    if needed <= available_w:
        return default_px
    return max(40, int(default_px * available_w / needed))


# ─── Shared atlas grammar (every plate uses these) ────────────────────────────

def _radec_ticks() -> str:
    """Top RA/Dec tick row — cream Departure Mono labels at 28% alpha.

    Confined to the type column (left of the gutter) so they never collide with
    the top-right rank label that lives in the subject column."""
    labels = ["+20°", "+10°", "0°", "−10°"]
    inner_w = COL_SPLIT_X - MARGIN - 40   # stay left of the gutter
    step = inner_w / (len(labels) - 1)
    parts = []
    for i, lab in enumerate(labels):
        x = MARGIN + i * step
        parts.append(
            f'<text x="{x:.1f}" y="{TICK_Y}" font-family="\'Departure Mono\',\'JetBrains Mono\',ui-monospace,monospace" '
            f'font-size="11" letter-spacing="1.6" fill="{CREAM_ENGRAVED}" fill-opacity="0.28" '
            f'dominant-baseline="middle">— {lab}</text>'
        )
        # tiny vertical tick mark above the label
        parts.append(
            f'<line x1="{x:.1f}" y1="{TICK_Y - 16}" x2="{x:.1f}" y2="{TICK_Y - 8}" '
            f'stroke="{CREAM_ENGRAVED}" stroke-opacity="0.22" stroke-width="0.8"/>'
        )
    return "\n  ".join(parts)


def _plate_number(label: str) -> str:
    """Top-right skill-type label, mono caps tracked +0.18em."""
    has_star = label.rstrip().endswith("★")
    text_label = label.rstrip()[:-1].rstrip() if has_star else label
    star_cx = OG_W - MARGIN - 8
    text_x = star_cx - 13 if has_star else OG_W - MARGIN
    star = ""
    if has_star:
        points = []
        for i in range(10):
            radius = 7.5 if i % 2 == 0 else 3.2
            angle = math.radians(-90 + i * 36)
            points.append(
                f"{star_cx + radius * math.cos(angle):.2f},"
                f"{PLATE_NO_Y + radius * math.sin(angle):.2f}"
            )
        star = (
            f'<polygon points="{" ".join(points)}" fill="{CREAM_ENGRAVED}" '
            f'fill-opacity="0.7"/>'
        )
    return (
        f'<text x="{text_x}" y="{PLATE_NO_Y}" '
        f'font-family="\'Departure Mono\',\'JetBrains Mono\',ui-monospace,monospace" '
        f'font-size="18" letter-spacing="3.2" fill="{CREAM_ENGRAVED}" fill-opacity="0.7" '
        f'text-anchor="end" dominant-baseline="middle">{_svg_text(text_label)}</text>'
        f'{star}'
    )


def _engraved_rule() -> str:
    """Heavy hairline rule above the magnitude band."""
    return (
        f'<line x1="{MARGIN}" y1="{RULE_Y}" x2="{OG_W - MARGIN}" y2="{RULE_Y}" '
        f'stroke="{CREAM_ENGRAVED}" stroke-opacity="0.35" stroke-width="1"/>'
    )


def _magnitude_band(magnitude: str, ev_class: str, stars_or_word: str, designation: str) -> str:
    """Marginal mono data band: MAG · GRADE · STARS-OR-WORD · DESIGNATION."""
    y = RULE_Y + 28
    sep = '<tspan fill-opacity="0.35"> · · · </tspan>'
    cells = []
    if magnitude and magnitude != "·":
        cells.append(f'<tspan>MAG {_svg_text(magnitude)}</tspan>')
    if ev_class:
        cells.append(f'<tspan>{_svg_text(ev_class)}</tspan>')
    if stars_or_word:
        cells.append(f'<tspan>{_svg_text(stars_or_word)}</tspan>')
    if designation:
        cells.append(f'<tspan>{_svg_text(designation)}</tspan>')
    inner = sep.join(cells)
    return (
        f'<text x="{MARGIN}" y="{y}" '
        f'font-family="\'Departure Mono\',\'JetBrains Mono\',ui-monospace,monospace" '
        f'font-size="13" letter-spacing="1.5" fill="{CREAM_ENGRAVED}" fill-opacity="0.7">'
        f'{inner}</text>'
    )


def _catalog_signature(contributor: str, is_origin: bool, year: str) -> str:
    """Discoverer's signature in gold (E4: was honor-red), PT Serif italic 22px.

    Atlas convention: the literal word "Cataloged", then the @handle, then —
    if origin is set — an inline `· ORIGIN ·` token, then the year.
    """
    handle = html.escape(contributor or "")
    parts = [
        '<tspan font-style="normal" fill-opacity="0.82">Cataloged by </tspan>',
        f'<tspan font-weight="600">@{handle}</tspan>',
    ]
    if is_origin:
        parts.append(
            ' <tspan font-style="normal" letter-spacing="2.2" font-size="18" '
            'fill-opacity="0.9">· ORIGIN ·</tspan>'
        )
    else:
        parts.append(' <tspan font-style="normal" fill-opacity="0.5">·</tspan> ')
    parts.append(f'<tspan font-style="normal" fill-opacity="0.7"> {html.escape(year)}</tspan>')
    body = "".join(parts)
    return (
        f'<text x="{MARGIN}" y="{SIG_Y}" font-family="{DISPLAY_FONT}" '
        f'font-size="22" font-style="italic" fill="{SIGNATURE_GOLD}" '
        f'dominant-baseline="middle">{body}</text>'
    )


def _diamond_seal(x: float, y: float, size: float = 28.0) -> str:
    """Atlas publisher's mark — Diamond Seal in cream. Apex plates only."""
    half = size / 2
    return (
        f'<svg x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" viewBox="0 0 64 64">'
        f'<path d="M 32 4 L 60 32 L 32 60 L 4 32 Z" fill="none" '
        f'stroke="{CREAM_ENGRAVED}" stroke-width="2.4" stroke-linejoin="miter" opacity="0.78"/>'
        f'<text x="32" y="34" font-family="{DISPLAY_FONT}" font-weight="600" '
        f'font-size="28" fill="{CREAM_ENGRAVED}" text-anchor="middle" dominant-baseline="central" '
        f'opacity="0.8">G</text>'
        f'</svg>'
    )


def _brand_lockup() -> str:
    """Gaia logo + wordmark, top-left corner of every plate."""
    seal = _diamond_seal(MARGIN, MARGIN - 6, size=26)
    word_x = MARGIN + 36
    word_y = MARGIN + 7
    wordmark = (
        f'<text x="{word_x}" y="{word_y}" text-anchor="start" '
        f'font-family="\'Departure Mono\',\'JetBrains Mono\',ui-monospace,monospace" '
        f'font-size="13" letter-spacing="2.4" fill="{CREAM_ENGRAVED}" fill-opacity="0.60" '
        f'dominant-baseline="middle">GAIA SKILL TREE</text>'
    )
    return f'<g class="plate-brand" aria-hidden="true">{seal}{wordmark}</g>'


def _shared_frame(plate_label: str) -> str:
    """The four pieces every plate shares: ground, RA/Dec ticks, plate label,
    engraved rule. Caller is responsible for the magnitude band + signature
    (because their text varies per plate)."""
    return (
        f'<rect width="{OG_W}" height="{OG_H}" fill="{INK_NIGHT}"/>\n'
        + _radec_ticks() + "\n"
        + _plate_number(plate_label) + "\n"
        + _engraved_rule()
    )


def _gutter_rule(accent: str) -> str:
    """Vertical fold rule separating the type column (left) from the subject
    column (right). A cream hairline overlaid by a short accent-tinted segment
    at the medallion's latitude — the atlas's central-fold convention."""
    top = TICK_Y + 20
    bot = RULE_Y - 8
    seg_top = MEDALLION_CY - 70
    seg_bot = MEDALLION_CY + 70
    return (
        f'<line x1="{COL_SPLIT_X}" y1="{top}" x2="{COL_SPLIT_X}" y2="{bot}" '
        f'stroke="{CREAM_ENGRAVED}" stroke-opacity="0.16" stroke-width="1"/>'
        f'<line x1="{COL_SPLIT_X}" y1="{seg_top}" x2="{COL_SPLIT_X}" y2="{seg_bot}" '
        f'stroke="{accent}" stroke-opacity="0.55" stroke-width="1.6"/>'
    )


def _plate_class_kicker(plate_class: str, accent: str) -> str:
    """Subject-column eyebrow: the celestial classification of the medallion,
    mono caps in the branch accent, sitting just above the medallion disc."""
    y = MEDALLION_CY - MEDALLION_R - 22
    return (
        f'<text x="{MEDALLION_CX}" y="{y}" '
        f'font-family="\'Departure Mono\',\'JetBrains Mono\',ui-monospace,monospace" '
        f'font-size="15" letter-spacing="4.0" fill="{accent}" fill-opacity="0.92" '
        f'text-anchor="middle" dominant-baseline="middle">{html.escape(plate_class)}</text>'
    )


def _medallion(branch: str, rank: int, sid: str, accent: str) -> str:
    """Embed the skill's AOV4 `-hero` medallion as the subject art.

    The 2048² hero art (ornate ring disc spanning ~77.7% of the frame, centred
    at 1024,1024) is drawn at a width that maps that disc to a 2×MEDALLION_R
    circle, positioned so the disc centre lands on (MEDALLION_CX, MEDALLION_CY),
    and clipped to a circle so the black corners are cropped. A faint accent
    halo + cream hairline ring seat the disc into the engraved ground.
    """
    href = aov_medallion_href(branch, rank)
    img_w = 2 * MEDALLION_R / _AOV_DISC_FRAC
    img_x = MEDALLION_CX - img_w / 2
    img_y = MEDALLION_CY - img_w / 2
    clip_id = f"med-clip-{sid}"
    halo_id = f"med-halo-{sid}"
    return (
        f'<defs>'
        f'<clipPath id="{clip_id}"><circle cx="{MEDALLION_CX}" cy="{MEDALLION_CY}" '
        f'r="{MEDALLION_R}"/></clipPath>'
        f'<radialGradient id="{halo_id}" cx="50%" cy="50%" r="50%">'
        f'<stop offset="60%" stop-color="{accent}" stop-opacity="0"/>'
        f'<stop offset="100%" stop-color="{accent}" stop-opacity="0.22"/>'
        f'</radialGradient>'
        f'</defs>'
        # accent halo bloom behind the disc
        f'<circle cx="{MEDALLION_CX}" cy="{MEDALLION_CY}" r="{MEDALLION_R + 26}" '
        f'fill="url(#{halo_id})"/>'
        # the medallion art, clipped to the disc
        f'<image x="{img_x:.1f}" y="{img_y:.1f}" width="{img_w:.1f}" height="{img_w:.1f}" '
        f'href="{href}" xlink:href="{href}" preserveAspectRatio="xMidYMid slice" '
        f'clip-path="url(#{clip_id})"/>'
        # cream hairline ring seating the disc into the plate
        f'<circle cx="{MEDALLION_CX}" cy="{MEDALLION_CY}" r="{MEDALLION_R}" fill="none" '
        f'stroke="{CREAM_ENGRAVED}" stroke-opacity="0.30" stroke-width="1"/>'
        f'<circle cx="{MEDALLION_CX}" cy="{MEDALLION_CY}" r="{MEDALLION_R + 8}" fill="none" '
        f'stroke="{accent}" stroke-opacity="0.35" stroke-width="1.2"/>'
    )


# ─── Unified atlas plate ──────────────────────────────────────────────────────

# The share card (prototype board Share.dc.html). The site's share view draws the same
# composition in the browser with the holder's portrait in the crest; a card written at build
# cannot fetch a portrait, so the skill's own medallion stands in the crest instead.
CARD_GROUND_A = "#1c1915"   # oklch(0.19 0.01 75)
CARD_GROUND_B = "#0d0b09"   # oklch(0.13 0.008 75)
CARD_GOLD = "#e2b55f"       # oklch(0.80 0.115 82), the frame and crest ring
CARD_INK = "#ece8df"        # oklch(0.93 0.012 85)
CARD_INK_2 = "#c8c1b5"      # oklch(0.80 0.014 82)
CARD_INK_3 = "#a59e92"      # oklch(0.68 0.016 80)
CARD_HONOR_RED = "#ef4444"
CARD_MONO = "'Departure Mono','JetBrains Mono','DejaVu Sans Mono',ui-monospace,monospace"
CARD_SANS = "'Bricolage Grotesque','DejaVu Sans','Helvetica Neue',Arial,sans-serif"
CREST_CX, CREST_CY, CREST_R = 300, 315, 170
TEXT_X = 560
TEXT_W = OG_W - TEXT_X - 70

# Text must stay 40 px inside the inner frame (its right edge is x = 1167.5).
TEXT_RIGHT = 1127

# Advance widths (1/2048 em, printable ASCII 32..126) of the DejaVu faces. The CI runner has none
# of the card's design fonts, so librsvg falls back to DejaVu, which is wider; lines are sized
# against the wider of DejaVu and the design face. Measured from DejaVu 2.37. DejaVu Serif and its
# Italic share these advances here (the upright table is the conservative one).
_DV_SERIF = [int(w, 16) for w in (
    "28b 337 3ae 6b4 517 79a 71f 233 31f 31f 400 6b4 28b 2b4 28b 2b2 517 517 517 517 517 517 517 "
    "517 517 517 2b2 2b2 6b4 6b4 6b4 44a 800 5c7 5e1 61f 66a 5d7 58d 664 6fa 329 335 5fa 550 831 "
    "700 68f 562 68f 606 57b 556 6be 5c7 839 5b2 548 58f 31f 2b2 31f 6b4 400 400 4c5 51f 47b 51f "
    "4bc 2f6 51f 527 28f 27b 4d9 28f 796 527 4d1 51f 51f 3d3 41b 337 527 485 6d9 483 485 437 517 "
    "2b2 517 6b4").split()]
_DV_SANS_BOLD = [int(w, 16) for w in (
    "2c9 3a6 42b 6b4 591 804 6fa 273 3a8 3a8 42f 6b4 30a 352 30a 2ec 591 591 591 591 591 591 591 "
    "591 591 591 333 333 6b4 6b4 6b4 4a4 800 631 619 5df 6a4 577 577 691 6b2 2fa 2fa 633 519 7f6 "
    "6b2 6cd 5dd 6cd 629 5c3 575 67f 631 8d3 62b 5cb 5cd 3a8 2ec 3a8 6b4 400 400 566 5ba 4be 5ba "
    "56d 37b 5ba 5b2 2be 2be 552 2be 856 5b2 57f 5ba 5ba 3f2 4c3 3d3 5b2 537 764 529 537 4a8 5b2 "
    "2ec 5b2 6b4").split()]
_DV_MONO = 1233 / 2048
# Design faces, as a generous average advance per em for each kind (PT Serif, Bricolage, Departure).
_DESIGN_AVG = {"serif": 0.5, "sans": 0.58, "mono": 0.62}


def measure(text: str, kind: str, size: float, spacing: float = 0.0) -> float:
    """Width in px of `text` in the wider of DejaVu and the design face (kind: serif/sans/mono)."""
    table = _DV_SANS_BOLD if kind == "sans" else _DV_SERIF
    if kind == "mono":
        dejavu = len(text) * _DV_MONO
    else:
        dejavu = sum((table[ord(c) - 32] if 32 <= ord(c) < 127 else 2300) for c in text) / 2048
    design = len(text) * _DESIGN_AVG[kind]
    return max(dejavu, design) * size + spacing * len(text)


def fit_size(text: str, kind: str, size: int, avail: float, floor: int) -> int:
    """Largest size <= `size` (not below `floor`) at which `text` fits `avail` px."""
    while size > floor and measure(text, kind, size) > avail:
        size -= 1
    return size


def fit_text(text: str, kind: str, size: float, avail: float) -> str:
    """Truncate `text` with an ellipsis until it fits `avail` px at `size`."""
    if measure(text, kind, size) <= avail:
        return text
    while text and measure(text + "…", kind, size) > avail:
        text = text[:-1]
    return text.rstrip() + "…"

_TOKEN_RE = re.compile(r"^\s*--(rank-[0-6](?:-unique)?):\s*(#[0-9a-fA-F]{6});", re.M)
_rank_colours: dict | None = None


def card_rank_colour(rank: int, branch: str) -> str:
    """The rank's own colour, read from the generated tokens (docs/css/tokens.css)."""
    global _rank_colours
    if _rank_colours is None:
        tokens = (DOCS_DIR / "css" / "tokens.css").read_text(encoding="utf-8")
        _rank_colours = dict(_TOKEN_RE.findall(tokens))
    if rank <= 1:
        return CARD_INK_3
    if branch == "unique" and rank >= 4:
        # The Unique ladder's fills are dark; lift them so the label reads on the card ground.
        return {4: "#a78bfa", 5: "#d98a55", 6: "#f0a065"}[min(6, rank)]
    return _rank_colours.get(f"rank-{min(6, rank)}", CARD_INK)


_CSS_VAR_RE = re.compile(r"var\(\s*--([A-Za-z0-9_-]+)\s*(?:,\s*([^()]*?)\s*)?\)")
_ANY_TOKEN_RE = re.compile(r"^\s*--([A-Za-z0-9_-]+):\s*(#[0-9a-fA-F]{3,8});", re.M)
_token_colours: dict | None = None


def _resolve_css_vars(svg: str) -> str:
    """Replace every ``var(--name, fallback)`` with a plain colour.

    A share card is a standalone file: nothing defines CSS variables for it, and
    rasterizers (cairosvg) cannot parse ``var()`` at all, so a card that carries one
    fails to render to PNG. Each variable becomes the token's value from
    docs/css/tokens.css when the tokens define it as a hex colour, else its own
    fallback, else the card's gold.
    """
    global _token_colours
    if "var(" not in svg:
        return svg
    if _token_colours is None:
        try:
            _token_colours = dict(_ANY_TOKEN_RE.findall((DOCS_DIR / "css" / "tokens.css").read_text(encoding="utf-8")))
        except OSError:
            _token_colours = {}

    def swap(match: re.Match) -> str:
        return _token_colours.get(match.group(1)) or (match.group(2) or "").strip() or CARD_GOLD

    return _CSS_VAR_RE.sub(swap, svg)


def _origin_wreath() -> str:
    """The Origin wreath, inlined around the crest so the card stands alone.

    The asset itself keeps its CSS variables (the site styles it); the copy inlined
    here has them resolved, because the card has no stylesheet.
    """
    source = _resolve_css_vars((DOCS_DIR / "assets" / "origin-wreath-gold.svg").read_text(encoding="utf-8"))
    inner = source[source.index(">", source.index("<svg")) + 1: source.rindex("</svg>")]
    size = 436
    return (f'<svg x="{CREST_CX - size / 2:.0f}" y="{CREST_CY - size / 2:.0f}" width="{size}" height="{size}" '
            f'viewBox="0 0 100 100">{inner}</svg>')


def _crest(branch: str, rank: int, sid: str) -> str:
    href = aov_medallion_href(branch, rank)
    width = 2 * CREST_R / _AOV_DISC_FRAC
    clip = f"crest-clip-{sid}"
    return (
        f'<defs><clipPath id="{clip}"><circle cx="{CREST_CX}" cy="{CREST_CY}" r="{CREST_R}"/></clipPath></defs>'
        f'<image x="{CREST_CX - width / 2:.1f}" y="{CREST_CY - width / 2:.1f}" width="{width:.1f}" height="{width:.1f}" '
        f'href="{href}" xlink:href="{href}" preserveAspectRatio="xMidYMid slice" clip-path="url(#{clip})"/>'
        f'<circle cx="{CREST_CX}" cy="{CREST_CY}" r="{CREST_R + 12}" fill="none" stroke="{CARD_GOLD}" '
        f'stroke-opacity="0.6" stroke-width="2"/>'
    )


def build_plate(skill: dict) -> str:
    """Render the share card for one named skill, any branch and rank.

    The composition is the Share board's: the crest on the left, then the kicker, the rank in
    its own colour, the slash-slug, the title, the holder in Honor Red and the Trust Magnitude,
    inside a gold frame. Rank word, branch and level are the named-index build's emitted
    fields, never a stored type; Trust Magnitude and grade are the record's own.
    """
    contributor = skill.get("contributor", "")
    title_raw = fit_text(truncate(skill.get("title") or "", 40), "serif", 30, TEXT_RIGHT - TEXT_X)
    slug_raw = slug_after_slash(skill)
    is_origin = bool(skill.get("origin"))
    rank = level_num(skill.get("level", ""))
    sid = (skill.get("id") or "unknown").replace("/", "-").replace(" ", "-")
    branch = og_branch(skill)
    rank_label = og_rank_label(rank, og_rank_word(skill))
    magnitude, grade = resolveTrustData(skill, "—")
    trust = fit_text(magnitude + (" · " + grade.title() if grade else ""), "mono", 22, TEXT_RIGHT - TEXT_X)
    kicker = "GAIA SKILL TREE · HALL OF HEROES" if rank >= 4 else "GAIA SKILL TREE · NAMED SKILL"
    slug_size = fit_size("/" + slug_raw, "serif", 92, TEXT_RIGHT - (TEXT_X - 4), 24)
    generic = truncate(str(skill.get("genericSkillRef") or "").replace("-", " ").title(), 26)

    y = 236
    rows = []
    if title_raw:
        y += 50
        rows.append(f'<text x="{TEXT_X}" y="{y}" font-family="{DISPLAY_FONT}" font-size="30" fill="{CARD_INK_2}">{html.escape(title_raw)}</text>')
    y += 52
    handle_text = "@" + contributor
    handle_size = fit_size(handle_text, "sans", 28, TEXT_RIGHT - TEXT_X, 18)
    handle_text = fit_text(handle_text, "sans", handle_size, TEXT_RIGHT - TEXT_X)
    rows.append(f'<text x="{TEXT_X}" y="{y}" font-family="{CARD_SANS}" font-weight="600" font-size="{handle_size}" fill="{CARD_HONOR_RED}">{html.escape(handle_text)}</text>')
    y += 62
    rows.append(f'<text x="{TEXT_X}" y="{y}" font-family="{CARD_MONO}" font-size="15" letter-spacing="1" fill="{CARD_INK_3}">TRUST MAGNITUDE</text>')
    rows.append(f'<text x="{TEXT_X}" y="{y + 30}" font-family="{CARD_MONO}" font-size="22" fill="{CARD_INK}">{html.escape(trust)}</text>')
    if is_origin and generic:
        rows.append(f'<text x="{TEXT_X + 290}" y="{y}" font-family="{CARD_MONO}" font-size="15" letter-spacing="1" fill="{CARD_INK_3}">ORIGIN OF</text>')
        # The value is set in a monospace face whose width differs by renderer and machine. Size
        # it for a true monospace advance (0.6 em) so it stays inside the card's right margin.
        generic_avail = TEXT_RIGHT - (TEXT_X + 290)
        generic_size = fit_size(generic, "mono", 22, generic_avail, 14)
        generic = fit_text(generic, "mono", generic_size, generic_avail)
        rows.append(f'<text x="{TEXT_X + 290}" y="{y + 30}" font-family="{CARD_MONO}" font-size="{generic_size}" fill="{CARD_INK}">{html.escape(generic)}</text>')
    body = "\n  ".join(rows)

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
  width="{OG_W}" height="{OG_H}" viewBox="0 0 {OG_W} {OG_H}"
  class="plate plate--{branch}" data-branch="{branch}" data-level="{rank}"
  aria-label="Share card: /{html.escape(slug_raw)} by @{html.escape(contributor)}, {html.escape(rank_label)}, Trust Magnitude {html.escape(magnitude)}">
  <defs>
    <linearGradient id="card-ground-{sid}" x2="1" y2="1"><stop offset="0" stop-color="{CARD_GROUND_A}"/><stop offset="1" stop-color="{CARD_GROUND_B}"/></linearGradient>
    <radialGradient id="card-glow-{sid}" cx="{CREST_CX}" cy="{CREST_CY}" r="460" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{CARD_GOLD}" stop-opacity="0.16"/><stop offset="1" stop-color="{CARD_GOLD}" stop-opacity="0"/></radialGradient>
  </defs>
  <rect width="{OG_W}" height="{OG_H}" fill="url(#card-ground-{sid})"/>
  <rect width="{OG_W}" height="{OG_H}" fill="url(#card-glow-{sid})"/>
  <rect x="24.5" y="24.5" width="1151" height="581" rx="6" fill="none" stroke="{CARD_GOLD}" stroke-opacity="0.5" stroke-width="1.5"/>
  <rect x="32.5" y="32.5" width="1135" height="565" rx="3" fill="none" stroke="{CARD_GOLD}" stroke-opacity="0.16" stroke-width="1"/>
  {_crest(branch, rank, sid)}
  {_origin_wreath() if is_origin else ""}
  <text x="{TEXT_X}" y="112" font-family="{CARD_MONO}" font-size="18" letter-spacing="1.4" fill="{CARD_INK_3}">{kicker}</text>
  <text x="{TEXT_X}" y="150" font-family="{CARD_MONO}" font-size="20" letter-spacing="1" fill="{card_rank_colour(rank, branch)}">{_svg_text(rank_label)}</text>
  <text x="{TEXT_X - 4}" y="236" font-family="{DISPLAY_FONT}" font-style="italic" font-weight="500" font-size="{slug_size}" fill="{CARD_INK}">/{html.escape(slug_raw)}</text>
  {body}
  <text x="70" y="574" font-family="{CARD_MONO}" font-size="18" fill="{CARD_INK_3}">gaiaskilltree.com/u/{html.escape(contributor)}</text>
  <text x="1130" y="574" text-anchor="end" font-family="{DISPLAY_FONT}" font-weight="600" font-size="24" fill="{CARD_GOLD}">Gaia</text>
</svg>
"""


# ─── Dispatcher ───────────────────────────────────────────────────────────────


def build_og_svg(skill: dict) -> str:
    """Render the Hall Plate for a skill via the unified branch+rank builder.

    Build-emitted branch + star rank drive the whole composition
    (Ygg-II E1) — never a stored type enum. That enum once sent every named
    skill (type is only ever basic/fusion) to a barren fallback plate;
    `build_plate` now classes the subject medallion, the plate-class word, the
    rank label, and the gutter tint off that branch+rank instead.
    """
    level = skill.get("level", "")

    # Defence-in-depth: pre-named/demoted skills get no OG card path at all
    # (the main loop skips them), but if a preview/sample ever renders one,
    # withhold the handle and origin mark via the shared gate.
    if is_redacted(level):
        skill = dict(skill)
        skill["contributor"] = REDACTED_HANDLE
        skill["origin"] = False

    return build_plate(skill)



# ─── Raster fallback (optional cairosvg / wand pipeline) ──────────────────────

def try_render_png(svg_content: str, out_path: Path) -> bool:
    """Try to render SVG to PNG using cairosvg or pillow. Returns True on success."""
    raster_svg = _inline_medallion_assets(svg_content)
    try:
        import cairosvg
        cairosvg.svg2png(
            bytestring=raster_svg.encode("utf-8"),
            write_to=str(out_path),
            output_width=OG_W,
            output_height=OG_H,
        )
        return True
    except ImportError:
        pass
    except Exception as e:
        print(f"    cairosvg render failed: {e}", file=sys.stderr)

    try:
        from wand.image import Image as WandImage
        with WandImage(blob=raster_svg.encode("utf-8"), format="svg") as img:
            img.format = "png"
            img.save(filename=str(out_path))
        return True
    except ImportError:
        pass
    except Exception as e:
        print(f"    wand render failed: {e}", file=sys.stderr)

    return False


# ─── Pipeline ─────────────────────────────────────────────────────────────────

def load_named_data(path: Path) -> dict:
    if not path.exists():
        print(f"ERROR: {path} not found", file=sys.stderr)
        sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def collect_all_skills(data: dict) -> list:
    skills = []
    for bucket_skills in data.get("buckets", {}).values():
        skills.extend(bucket_skills)
    return skills


def generate_og_cards(named_path: Path, out_dir: Path) -> int:
    """Generate Hall Plate SVGs (and PNGs if possible). Returns total count."""
    data = load_named_data(named_path)
    skills = collect_all_skills(data)

    if not skills:
        print("No named skills found — no plates generated.")
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    svg_count = 0
    png_count = 0

    for skill in skills:
        handle = skill.get("contributor", "")
        skill_id_full = skill.get("id", "")
        if not handle or not skill_id_full:
            continue

        # Path-level redaction: a pre-named/demoted (≤1★) skill is not yet
        # publicly named — emit no OG card so the handle never appears in a
        # /og/<handle>/<slug>.svg path.
        if is_redacted(skill.get("level", "")):
            continue

        skill_slug = skill_id_full.split("/")[-1]

        handle_dir = out_dir / handle
        handle_dir.mkdir(parents=True, exist_ok=True)

        svg_path = handle_dir / f"{skill_slug}.svg"
        svg_content = build_og_svg(skill)
        with open(svg_path, "w", encoding="utf-8") as f:
            f.write(svg_content)
        svg_count += 1

        png_path = handle_dir / f"{skill_slug}.png"
        if try_render_png(svg_content, png_path):
            png_count += 1
            print(f"  SVG+PNG: docs/og/{handle}/{skill_slug}.{{svg,png}}")
        else:
            print(f"  SVG:     docs/og/{handle}/{skill_slug}.svg")

    print(f"\nGenerated {svg_count} SVG plate(s), {png_count} PNG render(s).")
    if png_count == 0:
        print(
            "  Note: Install cairosvg (`pip install cairosvg`) to enable PNG rendering."
        )
    return svg_count


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate Hall Plate share cards from the built named index"
    )
    parser.add_argument("--named", default=str(NAMED_JSON),
                        help="Path to the built named index "
                             "(default: docs/graph/named/index.json)")
    parser.add_argument("--out-dir", default=str(OUT_DIR),
                        help="Output directory for plates (default: docs/og/)")
    args = parser.parse_args()

    named_path = Path(args.named)
    out_dir = Path(args.out_dir)

    print(f"Loading named skills from: {named_path}")
    generate_og_cards(named_path, out_dir)


if __name__ == "__main__":
    main()
