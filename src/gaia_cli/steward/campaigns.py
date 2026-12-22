"""Who may build and verify, and the campaign ceilings a founder decision raised.

These tables are Steward authority, not runner logic: an entry here admits another
agent or lets a run dispatch more work. They live apart from ``fullrun.py`` so the
merge gate can keep them on its absolute floor (docs/adr/0001-steward-one-shot.md)
while the runner itself stays ordinary guarded code.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

# Agent *families*, never version identifiers: the runner constrains who may
# build and verify, not which release of a model answers. For Claude these are
# model families (haiku, sonnet); for other agents the token is the engine name
# (copilot, codex, pi). Campaign-scoped roster decisions may extend these sets
# when backed by an approved decision record in founder/steward/decisions/.
# `outcome.model` is matched against these tokens exactly.
# Independence (verifier agentId != builder agentId, forbiddenAgentIds) is
# enforced separately from the family check, so the family set is not a
# separation mechanism.
BUILDERMODELS = ("haiku", "sonnet", "copilot", "codex", "pi")
VERIFIERMODELS = ("sonnet", "copilot", "codex", "pi")
BADEFFORTS = frozenset({"", "default", "inherit"})
ROSTER_DECISION_ENV = "GAIA_STEWARD_ROSTER_DECISION"
ROSTER_DECISION_PATTERN = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
CAMPAIGN_ROSTER_MODELS: dict[str, dict[str, Any]] = {
    "steward-agy-hydrogen-roster-2026-11-22": {
        "builder": ("gemini-4-hydrogen",),
        "verifier": ("gemini-4-hydrogen",),
        "triggers": ("manual",),
        "integrationBranches": ("dev/steward-integration",),
        "notBefore": datetime(2026, 11, 22, 0, 0, 0, tzinfo=timezone.utc),
        "expiresAt": datetime(2026, 11, 25, 0, 0, 0, tzinfo=timezone.utc),
    },
    "steward-agy-hydrogen-roster-2026-11-23": {
        "builder": ("gemini-4-hydrogen",),
        "verifier": ("gemini-4-hydrogen",),
        "triggers": ("manual",),
        "integrationBranches": ("dev/steward-continuation-2026-11-23",),
        "notBefore": datetime(2026, 11, 23, 0, 0, 0, tzinfo=timezone.utc),
        "expiresAt": datetime(2026, 11, 26, 0, 0, 0, tzinfo=timezone.utc),
    },
}
DISPATCH_CAP_DECISION_ENV = "GAIA_STEWARD_DISPATCH_CAP_DECISION"
CAMPAIGN_DISPATCH_CAPS: dict[str, dict[str, Any]] = {
    "steward-class-b-cap-10-campaign-2026-11-23": {
        "maxDispatchesPerRun": 10,
        "maxInFlight": 10,
        "triggers": ("manual",),
        "integrationBranches": ("dev/steward-continuation-2026-11-23",),
        "notBefore": datetime(2026, 11, 23, 0, 0, 0, tzinfo=timezone.utc),
        "expiresAt": datetime(2026, 11, 26, 0, 0, 0, tzinfo=timezone.utc),
    },
}
