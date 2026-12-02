"""The `supportSkill` mark is retired (#2527 HOLD-047, option A, plan step 6).

Support skills are no longer Named Skills: they are unranked pieces in
``registry/support/components.json`` (``gaia dev support``). Nothing reads or
writes a ``supportSkill`` field, and the schema rejects it.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gaia_cli.origin import deriveBucketOrigins, isOriginEligible  # noqa: E402

SCHEMAS = (
    ROOT / "registry/schema/namedSkill.schema.json",
    ROOT / "src/gaia_cli/data/registry/schema/namedSkill.schema.json",
    ROOT / "docs/schema/namedSkill.schema.json",
)


def test_all_three_named_schemas_drop_the_field_in_lockstep():
    texts = [path.read_text(encoding="utf-8") for path in SCHEMAS]
    assert texts[0] == texts[1] == texts[2]
    schema = json.loads(texts[0])
    assert schema["additionalProperties"] is False
    assert "supportSkill" not in schema["properties"]


def test_the_schema_rejects_a_record_that_still_carries_the_mark():
    import jsonschema

    schema = json.loads(SCHEMAS[0].read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema) if schema.get("$schema", "").endswith("2020-12/schema") \
        else jsonschema.validators.validator_for(schema)(schema)
    errors = [e for e in validator.iter_errors({"supportSkill": True}) if e.validator == "additionalProperties"]
    assert errors and "supportSkill" in errors[0].message


def test_no_named_record_carries_the_mark():
    offenders = [str(p.relative_to(ROOT)) for p in (ROOT / "registry/named").rglob("*.md")
                 if "\nsupportSkill:" in p.read_text(encoding="utf-8").split("\n---", 1)[0]]
    assert offenders == []


def test_origin_eligibility_is_status_and_published_level_only():
    assert isOriginEligible("named", 2)
    assert not isOriginEligible("named", 1)
    assert not isOriginEligible("awakened", 3)
    # A stray key is ignored rather than honoured: it can no longer vacate a bucket.
    assert deriveBucketOrigins([{"id": "a/x", "levelNumber": 2, "tm": 49.9, "supportSkill": True}]) == {"a/x"}


@pytest.mark.parametrize("argv", [
    ["dev", "update-named", "alice/helper", "--support-skill", "true"],
    ["dev", "list", "--named", "--support-skills"],
])
def test_both_parsers_refuse_the_retired_flags(argv, capsys):
    from gaia_cli.impl import get_parser as legacyParser
    from gaia_cli.main import get_parser as liveParser

    for factory in (liveParser, legacyParser):
        built = factory()
        parser = built[0] if isinstance(built, tuple) else built
        with pytest.raises(SystemExit):
            parser.parse_args(argv)


def test_a_new_named_skill_body_states_the_origin_eligibility_rule(tmp_path):
    from gaia_cli.name import promote_to_named

    skill = {"id": "framework-upgrade", "name": "Helper", "description": "Upgrades a framework in place."}
    text = Path(promote_to_named(skill, "alice", "helper", str(tmp_path))).read_text(encoding="utf-8")
    assert "highest-merit eligible implementation" in text and "has no Origin" in text
    assert "support skill" not in text


def test_claude_md_lists_the_gated_support_verbs():
    """S1-F3: dev/__init__ gates `support migrate|add|rm`; the Verifier list must name them."""
    import re

    text = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    match = re.search(r"All mutating `gaia dev` subcommands \((.*?)\) require", text, re.S)
    assert match, "CLAUDE.md lost its Verifier Guardrail list"
    listed = {item.strip() for item in " ".join(match.group(1).split()).split(",")}
    assert {"support migrate", "support add", "support rm"} <= listed
