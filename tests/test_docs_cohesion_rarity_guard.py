"""Guard B's rarity grep skips Arbor paths and nothing else.

The rarity ban covers the Yggdrasil taxonomy, not Arbor (CONTEXT.md § Rarity,
founder decision A2 on #2490). The approved exemption for the generated
retrieval index stays covered as part of that Arbor scope.
"""

import os
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
# Built from parts so this file does not itself trip the guard it tests.
WORD = "rar" + "ity"


def guardScript() -> str:
    workflow = yaml.safe_load((ROOT / ".github/workflows/docs-cohesion.yml").read_text("utf-8"))
    steps = [s for job in workflow["jobs"].values() for s in job["steps"] if s.get("id") == "banned-synonyms"]
    assert len(steps) == 1
    return steps[0]["run"]


def runGuard(tmp_path, *files):
    for rel in files:
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f'{{\n  "terms": [\n    "{WORD}",\n    "other"\n  ]\n}}\n', encoding="utf-8")
    for directory in ("docs", "scripts", "src/gaia_cli", "packages", "tests", "registry/schema"):
        (tmp_path / directory).mkdir(parents=True, exist_ok=True)
    output = tmp_path / "github-output"
    output.write_text("", encoding="utf-8")
    subprocess.run(["bash", "-c", guardScript()], cwd=tmp_path, check=True,
                   env={**os.environ, "GITHUB_OUTPUT": str(output)})
    return output.read_text("utf-8")


def test_the_generated_index_is_exempt(tmp_path):
    assert "found=false" in runGuard(tmp_path, "docs/graph/arbor/skill-index.json")


def test_a_same_named_file_elsewhere_is_still_scanned(tmp_path):
    for rel in ("docs/other/skill-index.json", "scripts/skill-index.json", "docs/graph/skill-index.json"):
        result = runGuard(tmp_path, rel)
        assert "found=true" in result and rel in result
        (tmp_path / rel).unlink()


def test_other_rarity_references_are_still_scanned(tmp_path):
    result = runGuard(tmp_path, "docs/graph/arbor/skill-index.json", "docs/graph/gaia.json")
    assert "found=true" in result and "docs/graph/gaia.json" in result
    assert "docs/graph/arbor/skill-index.json" not in result


def test_arbor_paths_are_not_flagged(tmp_path):
    arbor = ("docs/graph/arbor/edges.json", "docs/graph/arbor/runtime/owner/skill/abc.json",
             "registry/arbor/retrieval/expansions.json")
    assert "found=false" in runGuard(tmp_path, *arbor)


def test_a_lookalike_of_an_arbor_path_is_still_scanned(tmp_path):
    for rel in ("docs/graph/arbor-old/edges.json", "docs/arbor/edges.json", "scripts/arbor/edges.json"):
        result = runGuard(tmp_path, rel)
        assert "found=true" in result and rel in result
        (tmp_path / rel).unlink()
