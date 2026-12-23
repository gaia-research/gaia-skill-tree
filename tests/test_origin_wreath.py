"""Golden wreaths identify only skills that hold Origin."""

import json
import subprocess
from pathlib import Path

from scripts.generateProfilePages import _field_avatar


ROOT = Path(__file__).resolve().parents[1]
WREATH = "plaque__avatar-wreath"


def _js_avatar(skill: dict) -> str:
    program = """
const fs = require('fs');
global.window = {};
eval(fs.readFileSync('docs/js/plaque.js', 'utf8'));
process.stdout.write(window.plaque._fields.avatar(JSON.parse(process.argv[1])));
"""
    result = subprocess.run(
        ["node", "-e", program, json.dumps(skill)],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def _skill(origin: bool) -> dict:
    return {
        "id": "alice/example",
        "contributor": "alice",
        "level": "2★",
        "origin": origin,
        "links": {"github": "https://github.com/alice/example"},
    }


def test_client_avatar_wreath_requires_origin_true():
    assert WREATH not in _js_avatar(_skill(False))
    assert WREATH in _js_avatar(_skill(True))


def test_profile_avatar_wreath_requires_origin_true():
    assert WREATH not in _field_avatar(_skill(False))
    assert WREATH in _field_avatar(_skill(True))


# Renders the live Hall of Heroes and Leaderboard views the way the build does:
# bare context, no DOM, the registry and projection served from a fixture.
ATLAS_PROGRAM = """
const fs = require('fs');
const vm = require('vm');
const origin = process.argv[1] === 'true';
const files = {
  'graph/gaia.json': { skills: [{ id: 'one', name: 'One' }] },
  'graph/named/index.json': { buckets: { one: [{ id: 'alice/example', contributor: 'alice', level: '4★',
    branch: 'unique', genericSkillRef: 'one', overallTrustGrade: 'A', trustMagnitude: 120, origin: origin }] } },
  'api/v1/leaderboard.json': { rows: [{ id: 'alice/example', trustMagnitude: 120, grade: 'A', level: '4★',
    origin: origin, branch: 'unique', typeBreakdown: {} }] },
  'meta/posts.json': { posts: [] },
};
const sandbox = { console, URL, URLSearchParams, Promise, Math, JSON, Date, setTimeout };
sandbox.window = sandbox;
sandbox.fetch = (resource) => {
  const clean = String(resource).split('?')[0].replace(/^(\\.\\.\\/)+/, '');
  const found = Object.prototype.hasOwnProperty.call(files, clean);
  return Promise.resolve({ ok: found, status: found ? 200 : 404, json: () => Promise.resolve(files[clean]) });
};
vm.createContext(sandbox);
for (const name of ['atlas-core.js', 'atlas-leaderboard.js', 'atlas-heroes.js']) {
  vm.runInContext(fs.readFileSync('docs/js/' + name, 'utf8'), sandbox, { filename: name });
}
const A = sandbox.GaiaAtlas;
Promise.all([A.renderStatic('leaderboard', ''), A.renderStatic('heroes', '')])
  .then(([leaderboard, heroes]) => process.stdout.write(JSON.stringify({ leaderboard, heroes })));
"""


def _atlas_pages(origin: bool) -> dict:
    result = subprocess.run(
        ["node", "-e", ATLAS_PROGRAM, "true" if origin else "false"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return json.loads(result.stdout)


def test_leaderboard_wreaths_require_origin():
    # One on the bar and one in the ranked list. The contributor picker draws no
    # avatar, so it has no wreath to gate.
    assert _atlas_pages(True)["leaderboard"].count('class="wr"') == 2
    plain = _atlas_pages(False)["leaderboard"]
    assert "alice/example" in plain and 'class="wr"' not in plain


def test_hero_wreaths_require_origin():
    assert _atlas_pages(True)["heroes"].count('class="av-wreath"') == 1
    plain = _atlas_pages(False)["heroes"]
    assert "/example" in plain and 'class="av-wreath"' not in plain
