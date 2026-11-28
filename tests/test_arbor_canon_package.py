"""The committed Arbor canon candidate validates against its own anchors file."""
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
package = root / 'docs' / 'assets' / 'canon' / 'arbor'
checker = root / 'scripts' / 'motion' / 'check_scene_anchors.py'


def runChecker(*extra):
    return subprocess.run(
        [sys.executable, str(checker), str(package / 'anchors.json'), *extra],
        capture_output=True, text=True, check=False)


def test_package_validates_against_its_glb():
    done = runChecker('--glb', str(package / 'arbor-canon.glb'))
    assert done.returncode == 0, done.stdout + done.stderr


def test_package_holds_five_depth_planes_and_no_skill():
    doc = json.loads((package / 'anchors.json').read_text())
    assert [d['kind'] for d in doc['domains']] == ['depth-plane'] * 5
    assert sum(d['capacity'] for d in doc['domains']) == 76
    assert sum(1 for a in doc['anchors'] if a['kind'] == 'overflow') == 5
    assert doc['status'] == 'candidate'


# The A1 trunk spine (x, height) from the authoring script; the trunk meanders,
# so "trunk-outward" is measured from the spine at the anchor's own height.
trunkSpine = [(0, 0), (0, .20), (.056, .256), (.056, .51), (-.020, .586),
              (-.020, .87), (.034, .924), (.034, 1.45)]


def trunkX(height):
    for (xa, za), (xb, zb) in zip(trunkSpine, trunkSpine[1:]):
        if height <= zb:
            return xa + (xb - xa) * (height - za) / (zb - za)
    return trunkSpine[-1][0]


def test_package_capacities_per_plane():
    doc = json.loads((package / 'anchors.json').read_text())
    assert [d['capacity'] for d in doc['domains']] == [14, 16, 7, 25, 14]


def test_package_slots_run_trunk_outward():
    doc = json.loads((package / 'anchors.json').read_text())
    for domain in doc['domains']:
        slotted = sorted((a for a in doc['anchors']
                          if a['domain'] == domain['id'] and 'slot' in a),
                         key=lambda a: a['slot'])
        reach = [round(abs(a['position'][0] - trunkX(a['position'][1])), 6)
                 for a in slotted]
        assert reach == sorted(reach), domain['id']


def test_package_glb_carries_no_extras():
    blob = (package / 'arbor-canon.glb').read_bytes()
    size = int.from_bytes(blob[12:16], 'little')
    assert b'"extras"' not in blob[20:20 + size]
