"""`gaia trust explain` end to end against a fixture registry (#2516, #2618).

The command used to import a `load_registry` that `gaia_cli.registry` never
defined, so it raised ImportError before printing anything. It now reads the
canonical merged map (`gaia_cli.registryMaps.buildMergedSkillMap`) from the
registry the CLI resolved. These tests run the real CLI in a subprocess so the
import path, the dispatcher and the exit code are all exercised.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def _writeGeneric(root: Path, skillId: str, **fields) -> None:
    nodesDir = root / "registry" / "nodes" / "basic"
    nodesDir.mkdir(parents=True, exist_ok=True)
    node = {"id": skillId, "name": skillId, "type": "basic", "evidence": [], **fields}
    (nodesDir / f"{skillId}.json").write_text(json.dumps(node), encoding="utf-8")


def _writeNamed(root: Path, skillId: str, **fields) -> None:
    contributor, slug = skillId.split("/", 1)
    namedDir = root / "registry" / "named" / contributor
    namedDir.mkdir(parents=True, exist_ok=True)
    frontmatter = {
        "id": skillId,
        "contributor": contributor,
        "status": "named",
        "level": "2★",
        "genericSkillRef": "research",
        **fields,
    }
    body = "\n".join(f"{k}: {json.dumps(v)}" for k, v in frontmatter.items())
    (namedDir / f"{slug}.md").write_text(f"---\n{body}\n---\n## Installation\n", encoding="utf-8")


def _fixture(root: Path) -> Path:
    _writeGeneric(root, "research")
    _writeNamed(
        root,
        "alice/research-deep",
        evidence=[
            {
                "type": "self-attestation",
                "source": "https://github.com/alice/research-deep",
                "date": "2026-11-01",
            }
        ],
    )
    _writeNamed(
        root,
        "bob/frozen-skill",
        frozen=True,
        trustMagnitude=12.5,
        overallTrustGrade="C",
    )
    return root


def _explain(registry: Path, skillId: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")}
    return subprocess.run(
        [sys.executable, "-m", "gaia_cli.main", "--registry", str(registry), "trust", "explain", skillId],
        capture_output=True,
        text=True,
        env=env,
        cwd=registry,
        timeout=120,
    )


def test_explainNamedSkillPrintsBreakdown(tmp_path):
    result = _explain(_fixture(tmp_path), "alice/research-deep")

    assert result.returncode == 0, result.stderr
    assert "ImportError" not in result.stderr
    assert "Trust Magnitude:" in result.stdout
    assert "self-attestation" in result.stdout
    assert "Fusion Score:" in result.stdout
    assert "Frozen:" not in result.stdout


def test_explainGenericSkillPrintsBreakdown(tmp_path):
    result = _explain(_fixture(tmp_path), "research")

    assert result.returncode == 0, result.stderr
    assert "Trust Magnitude:" in result.stdout
    assert "Fusion Score:" in result.stdout


def test_explainUnknownSkillExitsNonZero(tmp_path):
    result = _explain(_fixture(tmp_path), "nobody/missing")

    assert result.returncode == 1
    assert "not found" in result.stderr
    assert "Trust Magnitude:" not in result.stdout


def test_explainFrozenSkillDisclosesLockedStanding(tmp_path):
    result = _explain(_fixture(tmp_path), "bob/frozen-skill")

    assert result.returncode == 0, result.stderr
    assert "locked Trust Magnitude 12.5 (grade C)" in result.stdout
    assert "fresh recomputation" in result.stdout
    # The disclosure comes before the recomputed breakdown.
    assert result.stdout.index("Frozen:") < result.stdout.index("Trust Magnitude:")


def test_explainFrozenSkillWithoutLockFailsClosed(tmp_path):
    root = _fixture(tmp_path)
    _writeNamed(root, "carol/broken-freeze", frozen=True)

    result = _explain(root, "carol/broken-freeze")

    assert result.returncode == 1
    assert "lacks a valid" in result.stderr


def test_explainAwakenedNamedSkillIsNotReportedMissing(tmp_path):
    # The merged map keeps only `status: named` records; an awakened record
    # still has evidence and trust_appraise scores it, so explain must too.
    root = _fixture(tmp_path)
    _writeNamed(
        root,
        "dana/awakened-skill",
        status="awakened",
        evidence=[
            {
                "type": "self-attestation",
                "source": "https://github.com/dana/awakened-skill",
                "date": "2026-11-01",
            }
        ],
    )

    result = _explain(root, "dana/awakened-skill")

    assert result.returncode == 0, result.stderr
    assert "self-attestation" in result.stdout


def test_explainAgainstEmptyRegistryPointsAtPull(tmp_path):
    result = _explain(tmp_path, "alice/research-deep")

    assert result.returncode == 1
    assert "gaia pull" in result.stderr
