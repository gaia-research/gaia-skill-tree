---
id: intelligentcode-ai/release
name: Release
contributor: intelligentcode-ai
origin: false
links:
  github: https://github.com/intelligentcode-ai/skills/blob/main/skills/release/SKILL.md
genericSkillRef: release-automation
status: named
title: The Shipwright's Will
level: 1★
description: Automates the full release cycle — semantic version bump, CHANGELOG update,
  PR merge, git tag, and GitHub release creation with multiple verification gates.
tags:
- release
- semver
- changelog
- git-tag
- github-release
- automation
updatedAt: '2026-12-02'
evidence:
- class: C
  source: https://github.com/intelligentcode-ai/skills/blob/main/skills/release/SKILL.md
  evaluator: mbtiongson1
  date: '2026-04-30'
  notes: intelligentcode-ai/skills — practical coding agent skills; release provides
    production-ready implementation (trust updated from C=50 to B-equiv=65)
  type: repo
  commits: 34
  contributors: 1
  trustNumber: 65.0
- source: https://github.com/intelligentcode-ai/skills
  evaluator: unknown
  date: '2026-06-20'
  type: self-attestation
  trustNumber: 60.0
  grade: C
  notes: intelligentcode-ai/skills suite self-attested via README description; practical
    agent skill for release domain
  sourceStartedAt: '2025-01-01'
timeline:
- timestamp: '2026-06-14T12:32:41Z'
  action: evidence_graded
  contributor: unknown
  details: 'Re-graded evidence from https://github.com/intelligentcode-ai/skills/blob/main/skills/release/SKILL.md
    as C (trustNumber: 50.0)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-18T11:27:17Z'
  details: TM None -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T11:10:48Z'
  details: TM 0.0 -> 1.3, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:19:38Z'
  details: TM 0.0 -> 1.3, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:26:40Z'
  details: TM 0.0 -> 1.3, grade ungraded -> ungraded (direct edit -- CLI gap)
- timestamp: '2026-06-19T17:10:13Z'
  action: evidence_graded
  contributor: unknown
  details: 'Re-graded evidence from https://github.com/intelligentcode-ai/skills/blob/main/skills/release/SKILL.md
    as B (trustNumber: 65.0)'
- timestamp: '2026-06-19T17:10:48Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://github.com/intelligentcode-ai/skills (type:
    self-attestation)'
- timestamp: '2026-06-19T17:10:48Z'
  action: evidence_graded
  contributor: unknown
  details: 'Graded evidence from https://github.com/intelligentcode-ai/skills as B
    (trustNumber: 60.0)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T17:13:03Z'
  details: TM 1.3 -> 6.3, grade ungraded -> ungraded (direct edit -- CLI gap)
- timestamp: '2026-06-20T06:31:29Z'
  action: demote
  contributor: mbtiongson1
  details: Level updated from 2★ to 1★ per G7 final rankings calibration.
- timestamp: '2026-08-29T17:15:50Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 6.3 -> 6.3, grade ungraded -> ungraded (gaia dev calibrate-trust-magnitude;
    Issue #1600)'
- timestamp: '2026-12-02T16:36:43Z'
  action: note
  contributor: mbtiongson1
  details: Backfilled createdAt=2026-04-30 from Git introduction 502e37a5f05962e127226dd53fee3159d5c53eca.
trustMagnitude: 6.3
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
trustMagnitudeInputHash: 6a9748a01ee1441bfa7590e1497eb1cfc3c10fc3ddb2d262ba2d07ad56eab07f
verification:
  firstEvidenceAt: '2026-06-19T17:10:48Z'
createdAt: '2026-04-30'
---

## Overview

Drives a release from a merged feature branch to a published GitHub release. Determines the correct semantic version from commit messages (conventional commits), updates CHANGELOG.md, creates and pushes the tag, and publishes a release with auto-generated notes.

## Key behaviours

- Conventional commits parser to determine major/minor/patch bump
- CHANGELOG.md update following Keep-a-Changelog format
- Git tag creation with signed commits where configured
- GitHub Release API call with release notes derived from commit log

## Source

[intelligentcode-ai/skills — release/SKILL.md](https://github.com/intelligentcode-ai/skills/blob/main/skills/release/SKILL.md)
