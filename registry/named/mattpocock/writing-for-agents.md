---
id: mattpocock/writing-for-agents
name: Writing For Agents
contributor: mattpocock
origin: false
genericSkillRef: skill-authoring
status: named
links:
  github: https://github.com/mattpocock/skills/blob/main/skills/productivity/writing-for-agents/SKILL.md
level: 2★
description: Reference for writing and editing skills to be predictable — vocabulary
  and principles for deterministic skills.
createdAt: '2026-06-19'
updatedAt: '2026-11-28'
timeline:
- timestamp: '2026-06-19T13:03:02Z'
  action: add
  contributor: unknown
  details: Added named skill mattpocock/writing-great-skills
- timestamp: '2026-06-19T13:07:43Z'
  action: evidence_added
  contributor: unknown
  details: Added evidence from https://github.com/mattpocock/skills/blob/main/skills/productivity/writing-great-skills/SKILL.md
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:19:38Z'
  details: TM None -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:26:42Z'
  details: TM 0.0 -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- timestamp: '2026-06-19T18:37:54Z'
  action: evidence_added
  contributor: mbtiongson1
  details: 'Added evidence from https://github.com/mattpocock/skills/blob/main/skills/productivity/writing-great-skills/SKILL.md
    (type: repo-own)'
- timestamp: '2026-06-19T18:37:55Z'
  action: evidence_graded
  contributor: mbtiongson1
  details: 'Graded evidence from https://github.com/mattpocock/skills/blob/main/skills/productivity/writing-great-skills/SKILL.md
    as B (trustNumber: 65.0)'
- timestamp: '2026-06-19T18:37:56Z'
  action: evidence_added
  contributor: mbtiongson1
  details: 'Added evidence from https://github.com/mattpocock/skills/blob/main/skills/productivity/writing-great-skills
    (type: self-attestation)'
- timestamp: '2026-06-19T18:37:56Z'
  action: evidence_graded
  contributor: mbtiongson1
  details: 'Graded evidence from https://github.com/mattpocock/skills/blob/main/skills/productivity/writing-great-skills
    as C (trustNumber: 45.0)'
- timestamp: '2026-06-19T18:41:34Z'
  action: rank_up
  contributor: mbtiongson1
  details: 'I13 classify: status promoted from awakened to named (evidence floor met:
    repo-own B + self-attestation C)'
- timestamp: '2026-06-20T06:31:33Z'
  action: demote
  contributor: mbtiongson1
  details: Level updated from 2★ to 1★ per G7 final rankings calibration.
- timestamp: '2026-08-19T11:49:38Z'
  action: rename
  contributor: unknown
  details: Renamed named skill from mattpocock/writing-great-skills to mattpocock/writing-for-agents
- timestamp: '2026-08-19T11:49:38Z'
  action: note
  contributor: unknown
  details: Updated GitHub link to https://github.com/mattpocock/skills/blob/main/skills/productivity/writing-for-agents/SKILL.md
- timestamp: '2026-08-20T05:14:35Z'
  action: evidence_added
  contributor: mbtiongson1
  details: 'Added evidence from https://github.com/mattpocock/skills (type: repo-own)'
- timestamp: '2026-08-20T05:15:20Z'
  action: rank_up
  contributor: mbtiongson1
  details: Calibrated level from 1★ to 2★
- timestamp: '2026-08-29T17:15:54Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 0.0 -> 41.0, grade ungraded -> C (gaia dev calibrate-trust-magnitude;
    Issue #1600)'
- timestamp: '2026-09-04T10:58:45Z'
  action: recalibrate_trust_magnitude
  contributor: unknown
  details: 'TM 41.0 -> 41.0, grade C -> C (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-09-04T18:43:51Z'
  action: recalibrate_trust_magnitude
  contributor: unknown
  details: 'TM 41.0 -> 41.0, grade C -> C (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-11-27T20:44:04Z'
  action: evidence_removed
  contributor: mbtiongson1
  details: 'Removed dead/invalid evidence: https://github.com/mattpocock/skills/blob/main/skills/productivity/writing-great-skills/SKILL.md'
- timestamp: '2026-11-27T20:44:15Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 41.0 -> 41.0, grade C -> C (gaia dev calibrate-trust-magnitude; Issue
    #1600; event-driven restamp after gaia dev rm-evidence, recomputation only, star
    level unchanged; Issue #1642)'
evidence:
- source: https://github.com/mattpocock/skills/blob/main/skills/productivity/writing-great-skills/SKILL.md
  evaluator: mbtiongson1
  date: '2026-06-20'
  type: repo-own
  trustNumber: 65.0
  notes: 'I13 classify: repo-own evidence backfill (skill file)'
  skillCountInRepo: 34
  sourceStartedAt: '2026-06-19'
- source: https://github.com/mattpocock/skills/blob/main/skills/productivity/writing-great-skills
  evaluator: mbtiongson1
  date: '2026-06-20'
  type: self-attestation
  trustNumber: 45.0
  grade: C
  notes: 'I13 classify: contributor-owned skill directory evidence'
  sourceStartedAt: '2026-06-19'
- source: https://github.com/mattpocock/skills
  evaluator: mbtiongson1
  date: '2026-08-20'
  type: repo-own
  commits: 525
  contributors: 7
  grade: B
verification:
  firstEvidenceAt: '2026-06-19T13:07:43Z'
trustMagnitude: 41.0
overallTrustGrade: C
apexGateStatus:
  aGradedOriginsGte5: false
  sourceTenureDaysGte180AorS: false
  directNestedSuiteGte1: false
  depth2OnlyReachableGte1: false
  overallGradeS: false
  apexPromotionPrSigned: false
  crossOrgVerifier: null
  systemWideCap: null
trustMagnitudeInputHash: f2cce34a1969f436a2908cfa2af3cca7a6b4b5f2c99408a85e8a49a4d46285fe
title: Writing For Agents
---

## Installation

This skill is included in the Matt Pocock skills suite. It is highly recommended to install the full suite to enable cross-skill context sharing.

```bash
npx skills@latest add mattpocock/skills
```

No additional setup required beyond the main suite installation.
