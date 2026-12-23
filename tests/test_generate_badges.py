"""Tests for ``scripts/generateBadges.py`` data-assembly redaction.

Pins the invariant that entirely pre-named/demoted contributors (every named
entry ≤1★, including ``awaitingClassification`` rows) never reach the public
badge pipeline. See ``scripts/validate_redaction.py`` Section D and CLAUDE.md
"Known Badges Issues" for the broader rule.

The 2026-06-22 regen loop (PRs #800, #802) traced to ``collect_contributors``
silently importing 1★ awaiting entries; this guard breaks the loop at the
collection layer rather than relying on the per-call short-circuit inside
``write_user_badges``.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "generateBadges.py"


def _load() -> object:
    """Import ``generateBadges`` by path (the script is not in a package)."""
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    sys.path.insert(0, str(REPO_ROOT / "src"))
    spec = importlib.util.spec_from_file_location("generateBadges", SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture()
def gb(tmp_path, monkeypatch):
    """Load the generator and re-point ``NAMED_JSON`` at a per-test fixture."""
    mod = _load()
    fixture = tmp_path / "named-skills.json"
    monkeypatch.setattr(mod, "NAMED_JSON", fixture)
    return mod, fixture


def _write(fixture: Path, payload: dict) -> None:
    fixture.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


# ── collect_contributors() ───────────────────────────────────────────────────

def test_collect_contributors_drops_prenamed_only_handles(gb):
    """A contributor whose every entry is ≤1★ — including awaiting rows — is
    excluded from the returned mapping. A contributor with a 2★+ entry is kept,
    even if they also have a 1★ sibling."""
    mod, fixture = gb
    _write(fixture, {
        "buckets": {
            "automated-testing": [
                # entirely-prenamed (only entry is 1★)
                {"id": "prenamed/foo", "contributor": "prenamed",
                 "level": "1★", "type": "basic"},
                # mixed — has a 2★ here and (below) a 1★ as well; kept
                {"id": "mixed/bar", "contributor": "mixed",
                 "level": "2★", "type": "basic"},
            ],
            "browser-automation": [
                {"id": "mixed/baz", "contributor": "mixed",
                 "level": "1★", "type": "basic"},
                # fully-named
                {"id": "named/qux", "contributor": "named",
                 "level": "3★", "type": "basic"},
            ],
        },
        "awaitingClassification": [
            # awaiting-only — must NOT lift the handle out of redaction
            {"id": "awaiting/only", "contributor": "awaitingOnly",
             "level": "1★", "type": "basic"},
        ],
    })

    out = mod.collect_contributors()

    assert set(out) == {"mixed", "named"}, (
        "prenamed-only and awaitingClassification-only contributors must be "
        "filtered out of collect_contributors()"
    )
    assert out["mixed"]["top_rank"] == 2
    assert out["named"]["top_rank"] == 3
    # Mixed retains both its 1★ and 2★ entries for per-skill rendering — only
    # the contributor-level gate fires here.
    assert {s["id"] for s in out["mixed"]["named_skills"]} == {
        "mixed/bar", "mixed/baz"
    }


def test_collect_contributors_handles_empty_payload(gb):
    """Missing ``buckets`` / ``awaitingClassification`` keys do not crash."""
    mod, fixture = gb
    _write(fixture, {})
    assert mod.collect_contributors() == {}


def test_collect_contributors_missing_file(gb):
    """Missing fixture file is tolerated (mirrors a fresh registry)."""
    mod, fixture = gb
    # do not create fixture
    assert not fixture.exists()
    assert mod.collect_contributors() == {}


# ── prenamed_contributor_handles() ────────────────────────────────────────────

def test_prenamed_contributor_handles_covers_awaiting_only(gb):
    """The helper is the gate the ``main()`` scan-only loop consults — it must
    include both bucket-only-≤1★ and awaitingClassification-only contributors."""
    mod, fixture = gb
    _write(fixture, {
        "buckets": {
            "auto": [
                {"id": "prenamed/foo", "contributor": "prenamed", "level": "1★"},
                {"id": "named/foo", "contributor": "named", "level": "4★"},
            ],
        },
        "awaitingClassification": [
            {"id": "awaiting/only", "contributor": "awaitingOnly", "level": "1★"},
        ],
    })
    assert mod.prenamed_contributor_handles() == {"prenamed", "awaitingOnly"}


def test_prenamed_contributor_handles_max_rank_wins(gb):
    """A 2★ entry in any bucket lifts the contributor out of redaction even when
    other entries are 1★ — matches ``validate_redaction.py`` Section D."""
    mod, fixture = gb
    _write(fixture, {
        "buckets": {
            "a": [{"id": "mixed/a", "contributor": "mixed", "level": "1★"}],
            "b": [{"id": "mixed/b", "contributor": "mixed", "level": "2★"}],
        },
        "awaitingClassification": [
            {"id": "mixed/c", "contributor": "mixed", "level": "1★"},
        ],
    })
    assert mod.prenamed_contributor_handles() == set()


# ── text_width() ─────────────────────────────────────────────────────────────

def test_text_width_uses_measured_widths():
    """Verify that text_width uses the updated CHAR_WIDTH dictionary and handles
    uppercase/lowercase defaults correctly, ensuring wide characters like 'm'
    and 'w' are estimated with realistic/larger widths."""
    mod = _load()
    # 'm' should be 12px (previously fell back to DEFAULT_LOWER=6)
    assert mod.text_width("m") == 12
    # 'w' should be 11px (previously fell back to DEFAULT_LOWER=6)
    assert mod.text_width("w") == 11
    # 'M' should be 11px (previously fell back to DEFAULT_UPPER=8)
    assert mod.text_width("M") == 11
    # 'W' should be 13px (previously fell back to DEFAULT_UPPER=8)
    assert mod.text_width("W") == 13

    # Check fallback defaults for unknown/non-ASCII characters
    # Cyrillic character should fall back to DEFAULT_LOWER=8 (previously 6)
    assert mod.text_width("я") == 8
    # Cyrillic uppercase should fall back to DEFAULT_UPPER=10 (previously 8)
    assert mod.text_width("Я") == 10



# ── stale-asset pruning (#2625) ───────────────────────────────────────────────

def _skill(handle: str, slug: str, level: str = "3★") -> dict:
    return {"id": f"{handle}/{slug}", "contributor": handle, "level": level,
            "type": "basic", "branch": "standard", "rankWord": "Named",
            "title": slug,
            "catalogRef": slug}


def _payload(*entries: dict) -> dict:
    return {"buckets": {"bucket": list(entries)}}


def _seed(out: Path, handle: str, *names: str) -> None:
    d = out / "_assets" / handle
    d.mkdir(parents=True, exist_ok=True)
    for n in names:
        (d / n).write_text("<svg/>", encoding="utf-8")


def test_main_prunes_retired_skill_svgs_but_keeps_current(gb, tmp_path):
    mod, fixture = gb
    _write(fixture, _payload(_skill("alice", "keeper"), _skill("bob", "other")))
    out = tmp_path / "out"
    assert mod.main(["--out-dir", str(out)]) == 0
    live = {p.name for p in (out / "_assets" / "alice").glob("*.svg")}
    assert "keeper.svg" in live and "keeper-seal.svg" in live

    # A skill retires: its per-skill SVGs are left behind in the tree.
    _seed(out, "alice", "old-skill.svg", "old-skill-seal.svg")
    assert mod.main(["--out-dir", str(out)]) == 0
    after = {p.name for p in (out / "_assets" / "alice").glob("*.svg")}
    assert "old-skill.svg" not in after and "old-skill-seal.svg" not in after
    assert live <= after


def test_main_removes_dir_of_handle_absent_from_registry(gb, tmp_path):
    mod, fixture = gb
    people = [_skill(f"user{i}", "s") for i in range(5)]
    _write(fixture, _payload(*people))
    out = tmp_path / "out"
    _seed(out, "gone", "rank.svg", "retired-seal.svg")
    (out / "_assets" / "gone" / "notes.txt").write_text("keep", encoding="utf-8")
    _seed(out, "gone2", "rank.svg")
    assert mod.main(["--out-dir", str(out)]) == 0
    # Only SVGs go; a dir still holding a non-SVG file survives with it.
    assert not list((out / "_assets" / "gone").glob("*.svg"))
    assert (out / "_assets" / "gone" / "notes.txt").exists()
    assert not (out / "_assets" / "gone2").exists()
    # Static and sample badges and the registry are untouched.
    assert (out / "powered-by-gaia.svg").exists()
    assert (out / "not-found.svg").exists()
    assert (out / "samples" / "rank-1.svg").exists()
    assert (out / "registry.json").exists()


def test_prenamed_handle_gets_no_assets_dir(gb, tmp_path):
    mod, fixture = gb
    _write(fixture, _payload(*[_skill(f"user{i}", "s") for i in range(5)],
                             _skill("pre", "p", "1★")))
    out = tmp_path / "out"
    _seed(out, "pre", "rank.svg")
    assert mod.main(["--out-dir", str(out)]) == 0
    assert not (out / "_assets" / "pre").exists()
    assert (out / "_assets" / "user0").is_dir()


def test_prune_spares_redaction_exempt_handle(gb, tmp_path):
    mod, fixture = gb
    _write(fixture, _payload(*[_skill(f"user{i}", "s") for i in range(5)]))
    out = tmp_path / "out"
    _seed(out, "browserbase", "rank.svg")
    assert mod.main(["--out-dir", str(out)]) == 0
    assert (out / "_assets" / "browserbase" / "rank.svg").exists()


def test_empty_input_does_not_prune(gb, tmp_path):
    """An empty or missing snapshot must never wipe a healthy tree."""
    mod, fixture = gb
    out = tmp_path / "out"
    _seed(out, "alice", "rank.svg", "keeper.svg")
    _write(fixture, {})
    assert mod.main(["--out-dir", str(out)]) == 0
    assert (out / "_assets" / "alice" / "keeper.svg").exists()
    fixture.unlink()
    assert mod.main(["--out-dir", str(out)]) == 0
    assert (out / "_assets" / "alice" / "keeper.svg").exists()


def test_starved_snapshot_refuses_and_keeps_tree(gb, tmp_path):
    """Inputs present but every contributor redacted: exit 1, nothing pruned."""
    mod, fixture = gb
    _write(fixture, _payload(_skill("pre", "p", "1★")))
    out = tmp_path / "out"
    _seed(out, "alice", "rank.svg")
    assert mod.main(["--out-dir", str(out)]) == 1
    assert (out / "_assets" / "alice" / "rank.svg").exists()


def test_truncated_snapshot_refuses_mass_prune(gb, tmp_path):
    """A snapshot that would retire most of the tree is treated as stale."""
    mod, fixture = gb
    _write(fixture, _payload(_skill("alice", "a")))
    out = tmp_path / "out"
    for i in range(6):
        _seed(out, f"healthy{i}", "rank.svg")
    assert mod.main(["--out-dir", str(out)]) == 1
    for i in range(6):
        assert (out / "_assets" / f"healthy{i}" / "rank.svg").exists()
