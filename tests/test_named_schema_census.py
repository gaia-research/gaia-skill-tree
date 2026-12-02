"""Every named record validates against namedSkill.schema.json (#2645).

The schema's only id exception is the frozen record Manavarya09/design-extract
(founder ruling 2026-12-03: "yep leave it frozen as is. add an exception").
"""

import datetime
import json
from pathlib import Path

import jsonschema
import pytest
import yaml

from gaia_cli import frozen

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "registry" / "schema" / "namedSkill.schema.json"
NAMED = ROOT / "registry" / "named"
EXCEPTION_ID = "Manavarya09/design-extract"


def jsonable(value):
    if isinstance(value, dict):
        return {key: jsonable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [jsonable(item) for item in value]
    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()
    return value


def loadRecords():
    records = []
    for path in sorted(NAMED.rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        front = text.split("---", 2)[1]
        records.append((path.relative_to(ROOT).as_posix(), jsonable(yaml.safe_load(front))))
    return records


def validator():
    return jsonschema.Draft7Validator(json.loads(SCHEMA.read_text(encoding="utf-8")))


def testEveryNamedRecordMatchesTheSchema():
    check = validator()
    failures = []
    for rel, meta in loadRecords():
        for error in check.iter_errors(meta):
            failures.append(f"{rel}: {'/'.join(map(str, error.path))}: {error.message}")
    assert not failures, "\n".join(failures)


def testIdExceptionIsTheFrozenRecordOnly():
    records = dict((meta.get("id"), meta) for _, meta in loadRecords())
    assert EXCEPTION_ID in records
    assert frozen.isFrozen(records[EXCEPTION_ID], records.values())
    uppercase = sorted(i for i in records if isinstance(i, str) and i != i.lower())
    assert uppercase == [EXCEPTION_ID]


@pytest.mark.parametrize("candidate", ["Manavarya09/other-skill", "SomeUser/design-extract", "manavarya09/Design-Extract"])
def testOtherUppercaseIdsAreRejected(candidate):
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    idCheck = jsonschema.Draft7Validator(schema["properties"]["id"])
    assert list(idCheck.iter_errors(candidate))
    assert not list(idCheck.iter_errors(EXCEPTION_ID))
    assert not list(idCheck.iter_errors("manavarya09/design-extract"))
