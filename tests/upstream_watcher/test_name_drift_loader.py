"""The hosted-frontmatter loader keeps its duplicate-key and tag handling."""

from __future__ import annotations

import pytest

from scripts.upstream_watcher.name_drift import _parse_hosted_frontmatter

BAD = "malformed-frontmatter"


def test_plain_mapping_parses():
    parsed, err = _parse_hosted_frontmatter("name: demo\nversion: 1\nitems:\n  - a\n  - b: c\n")
    assert err is None
    assert parsed == {"name": "demo", "version": 1, "items": ["a", {"b": "c"}]}


@pytest.mark.parametrize(
    "text",
    [
        "name: a\nname: b\n",
        "outer:\n  k: 1\n  k: 2\n",
        "1: a\n",
        "? [a, b]\n: c\n",
        "base: &x {a: 1}\nother: *x\n",
        "name: !!str demo\n",
        "name: !!python/object/apply:os.system [echo]\n",
    ],
)
def test_duplicate_nonstring_anchor_and_tag_inputs_are_rejected(text):
    assert _parse_hosted_frontmatter(text) == (None, BAD)
