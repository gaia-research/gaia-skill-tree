"""Guard B skips Arbor where founder decision A2 (#2490) says so, and nothing else.

The rarity ban covers the Yggdrasil taxonomy, not Arbor (CONTEXT.md § Rarity),
so the rarity grep filters docs/graph/arbor/. The banned-synonym grep exempts
only the exact generated retrieval index, whose `terms` are lower-cased tokens
of skill descriptions.
"""

import os
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
# Built from parts so this file does not itself trip the guard it tests.
WORD = "rar" + "ity"
SYNONYM = "myth" + "ic"
INDEX = "docs/graph/arbor/skill-index.json"


def guardScript() -> str:
    workflow = yaml.safe_load((ROOT / ".github/workflows/docs-cohesion.yml").read_text("utf-8"))
    steps = [s for job in workflow["jobs"].values() for s in job["steps"] if s.get("id") == "banned-synonyms"]
    assert len(steps) == 1
    return steps[0]["run"]


def runGuard(tmp_path, *files, word=WORD):
    for rel in files:
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f'{{\n  "terms": [\n    "{word}",\n    "other"\n  ]\n}}\n', encoding="utf-8")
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
    # Scanned roots only: docs/ is scanned, so this exercises the filter itself.
    arbor = ("docs/graph/arbor/edges.json", "docs/graph/arbor/runtime/owner/skill/abc.json",
             "docs/graph/arbor/profiles/owner/skill.json")
    assert "found=false" in runGuard(tmp_path, *arbor)


def test_registry_arbor_is_outside_every_scanned_root(tmp_path):
    # registry/arbor/ needs no filter: of registry/, only registry/schema/ is scanned.
    result = runGuard(tmp_path, "registry/arbor/retrieval/expansions.json", "registry/schema/x.json")
    assert "registry/schema/x.json" in result and "registry/arbor" not in result


def test_the_generated_index_is_exempt_from_the_synonym_grep(tmp_path):
    assert "found=false" in runGuard(tmp_path, INDEX, word=SYNONYM)


def test_the_synonym_exemption_is_the_exact_index_path_only(tmp_path):
    for rel in ("docs/graph/arbor/edges.json", "docs/graph/arbor/runtime/owner/skill/abc.json",
                "docs/graph/arbor/skill-index.json.bak", "docs/graph/skill-index.json",
                "docs/other/skill-index.json"):
        result = runGuard(tmp_path, rel, word=SYNONYM)
        assert "found=true" in result and rel in result
        (tmp_path / rel).unlink()
    result = runGuard(tmp_path, INDEX, "docs/graph/gaia.json", word=SYNONYM)
    assert "found=true" in result and "docs/graph/gaia.json" in result and INDEX not in result


def test_a_lookalike_of_an_arbor_path_is_still_scanned(tmp_path):
    for rel in ("docs/graph/arbor-old/edges.json", "docs/arbor/edges.json", "scripts/arbor/edges.json"):
        result = runGuard(tmp_path, rel)
        assert "found=true" in result and rel in result
        (tmp_path / rel).unlink()
