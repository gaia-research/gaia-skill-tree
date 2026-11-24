---
id: gaiabot/gaia-triage
name: Gaia Triage (Internal)
contributor: gaiabot
origin: false
genericSkillRef: issue-triage
status: awakened
level: 1★
description: Automates repository triage for the Gaia Skill Tree, including fixing
  documentation drift, managing build dependencies (build, setuptools, wheel), and
  synchronizing generated graph projections and GEXF exports.
links:
  github: https://github.com/gaia-research/gaia-skill-tree/blob/main/.agents/skills/gaia-triage/SKILL.md
tags:
- maintenance
- triage
- automation
- ci-fix
- packaging
createdAt: '2026-05-10'
updatedAt: '2026-11-24'
trustMagnitude: 0.0
overallTrustGrade: ungraded
apexGateStatus:
  aGradedOriginsGte5: false
  sourceTenureDaysGte180AorS: false
  directNestedSuiteGte1: false
  depth2OnlyReachableGte1: false
  overallGradeS: false
  apexPromotionPrSigned: false
  crossOrgVerifier: null
  systemWideCap: null
timeline:
- action: migrate_trust_magnitude
  timestamp: '2026-06-18T11:27:14Z'
  details: TM None -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:19:37Z'
  details: TM 0.0 -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:26:36Z'
  details: TM 0.0 -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- timestamp: '2026-06-20T06:31:20Z'
  action: demote
  contributor: mbtiongson1
  details: Level updated from 2★ to 1★ per G7 final rankings calibration.
- timestamp: '2026-11-24T10:28:24Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 0.0 -> 0.0, grade ungraded -> ungraded (gaia dev calibrate-trust-magnitude;
    Issue #1600)'
trustMagnitudeInputHash: e599302e8ef7fd2a0c5dfdef56dfc800803a521c7a39cead3b2d833cd35eccb3
---

## Overview

Gaia Triage is a project-specific implementation of the `/gaia-triage` skill. it focuses on the three most common causes of PR failure in the Gaia Skill Tree repository:

1.  **Documentation Drift:** Regenerating `docs/index.html` when skills are added.
2.  **Environment Readiness:** Ensuring build tools like `setuptools` and `wheel` are present.
3.  **Projections Sync:** Synchronizing `gaia.gexf` and registry indices.

## Implementation Details

The skill executes via a series of localized scripts:

### 1. Documentation Check
```bash
uv run python scripts/build_docs.py --check
# If stale:
uv run python scripts/build_docs.py
```

### 2. Dependency Management
Ensures the local environment can run packaging tests:
```bash
uv pip install pytest build setuptools wheel
```

### 3. Registry Projections
Synchronizes the visual and structural graph data:
```bash
uv run python scripts/generateProjections.py
uv run python scripts/exportGexf.py
```

## Guardrails
Always run the full test suite (`uv run pytest`) after these fixes to ensure no regressions were introduced by the environment or sync changes.
