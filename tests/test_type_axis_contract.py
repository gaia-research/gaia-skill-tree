"""Every published statement of the skill `type` axis agrees with meta.json (#1230).

The registry's only live types are ``basic`` and ``fusion``. The OpenAPI file and
both API clients still promised the four Yggdrasil I types, so a client written
against them had no case for the value most skills are served with.
"""

import json
import re
from pathlib import Path

import pytest

from gaia_cli.main import get_parser

REPO = Path(__file__).resolve().parent.parent
LIVE_TYPES = json.loads((REPO / "registry/schema/meta.json").read_text(encoding="utf-8"))["types"]["order"]
SCHEMA_COPIES = ["registry/schema", "src/gaia_cli/data/registry/schema", "docs/schema"]


def summary_type():
    spec = json.loads((REPO / "docs/api/v1/openapi.json").read_text(encoding="utf-8"))
    return spec["components"]["schemas"]["SkillSummary"]["properties"]["type"]


def test_openapi_lists_the_live_types():
    assert summary_type()["enum"] == LIVE_TYPES
    assert summary_type()["example"] in LIVE_TYPES


def test_served_skills_stay_inside_the_openapi_enum():
    served = set()
    for path in (REPO / "docs/api/v1/skills").rglob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        for skill in data.get("skills", [data]):
            if skill.get("type"):
                served.add(skill["type"])
    assert served, "no served skill carries a type; this check no longer covers anything"
    assert served <= set(summary_type()["enum"])


def test_python_client_types_match():
    source = (REPO / "packages/api-client-py/src/gaia_registry_client/models.py").read_text(encoding="utf-8")
    [literal] = re.findall(r"^SkillType = Literal\[(.*)\]$", source, re.MULTILINE)
    assert re.findall(r'"(\w+)"', literal) == LIVE_TYPES


def test_typescript_client_types_match():
    source = (REPO / "packages/api-client-ts/src/types.ts").read_text(encoding="utf-8")
    [union] = re.findall(r"^export type SkillType = (.*);$", source, re.MULTILINE)
    assert re.findall(r'"(\w+)"', union) == LIVE_TYPES


def test_dev_guide_and_cli_offer_the_live_types_to_reclassify():
    [row] = [line for line in (REPO / "DEV.md").read_text(encoding="utf-8").splitlines()
             if line.startswith("| `reclassify ")]
    [offered] = re.findall(r"`type ∈ ([^`]+)`", row)
    assert offered.split("\\|") == LIVE_TYPES
    parser, _ = get_parser()
    for kind in LIVE_TYPES:
        assert parser.parse_args(["dev", "reclassify", "web-scrape", kind]).new_type == kind
    for kind in ["extra", "ultimate", "unique"]:
        with pytest.raises(SystemExit):
            parser.parse_args(["dev", "reclassify", "web-scrape", kind])


@pytest.mark.parametrize("folder", SCHEMA_COPIES)
def test_schema_text_does_not_offer_a_retired_type(folder):
    """Descriptions may explain that the old words are retired, not list them as types."""
    slashList = re.compile(r"\b(?:basic|fusion|extra|unique|ultimate)(?:/(?:basic|fusion|extra|unique|ultimate))+\b")
    offenders = []
    for path in sorted((REPO / folder).rglob("*.json")):
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            for match in slashList.findall(line):
                words = set(match.split("/"))
                if words - set(LIVE_TYPES) and "legacy values" not in line:
                    offenders.append(f"{path.name}:{lineno}: {match}")
            if re.search(r"\bultimate skills?\b", line):
                offenders.append(f"{path.name}:{lineno}: ultimate skill")
    assert not offenders
