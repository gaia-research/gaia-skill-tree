"""Profile pages carry an absolute og:image for the contributor's top public skill (#2555)."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def loadProfiles():
    spec = importlib.util.spec_from_file_location(
        "generate_profile_pages_og", ROOT / "scripts" / "generateProfilePages.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def head(profiles, skills):
    return profiles.build_profile_page("someone", skills).split("</head>")[0]


def test_absolute_url_and_top_skill_chosen():
    profiles = loadProfiles()
    skills = [
        {"id": "someone/low", "contributor": "someone", "level": "2★", "trustMagnitude": 500},
        {"id": "someone/top-tm", "contributor": "someone", "level": "4★", "trustMagnitude": 120},
        {"id": "someone/top-level", "contributor": "someone", "level": "4★", "trustMagnitude": 90},
        {"id": "someone/hidden", "contributor": "someone", "level": "1★", "trustMagnitude": 9999},
    ]
    markup = head(profiles, skills)
    url = "https://gaiaskilltree.com/og/someone/top-tm.png"
    assert f'<meta property="og:image" content="{url}">' in markup
    assert '<meta name="twitter:card" content="summary_large_image">' in markup
    assert f'<meta name="twitter:image" content="{url}">' in markup
    assert "../../og/" not in markup
    assert "hidden.png" not in markup


def test_no_tags_without_a_public_card():
    profiles = loadProfiles()
    markup = head(profiles, [{"id": "someone/pre", "contributor": "someone", "level": "1★"}])
    assert "og:image" not in markup
    assert "twitter:card" not in markup
    assert "twitter:image" not in markup
