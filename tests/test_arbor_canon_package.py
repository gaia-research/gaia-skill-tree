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
