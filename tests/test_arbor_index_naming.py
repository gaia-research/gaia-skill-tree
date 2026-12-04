"""Root CLAUDE.md: avoid underscores in new function and variable names.

That includes a leading underscore: only dunders and the throwaway `_` keep one. Upper-case module
constants follow the files' existing UPPER_SNAKE convention.
"""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "src/gaia_cli/arborSkillIndex.py",
    "src/gaia_cli/arborIdentity.py",
    "scripts/buildArborSkillIndex.py",
    "scripts/proveArborSkillIndexParity.py",
    "tests/test_arbor_skill_index.py",
    "tests/test_build_arbor_skill_index.py",
    "tests/test_arbor_identity_artifact.py",
    "tests/test_docs_cohesion_rarity_guard.py",
)
PYTEST_PROVIDED = {"tmp_path", "monkeypatch"}


def namingViolations(path: str) -> list[str]:
    names = set()
    for node in ast.walk(ast.parse((ROOT / path).read_text("utf-8"))):
        if isinstance(node, ast.FunctionDef) and not node.name.startswith("test_"):
            names.add(node.name)
        elif isinstance(node, ast.arg):
            names.add(node.arg)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            names.add(node.id)

    def violates(name: str) -> bool:
        if name == "_" or (name.startswith("__") and name.endswith("__")):
            return False  # the throwaway name and dunders
        return name.startswith("_") or ("_" in name and not name.isupper())

    return sorted(name for name in names - PYTEST_PROVIDED if violates(name))


def test_new_arbor_index_code_uses_camel_case_names():
    found = {path: namingViolations(path) for path in FILES}
    assert {path: names for path, names in found.items() if names} == {}
