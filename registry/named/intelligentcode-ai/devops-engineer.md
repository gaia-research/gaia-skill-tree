---
id: intelligentcode-ai/devops-engineer
name: DevOps Engineer
contributor: intelligentcode-ai
origin: false
links:
  github: https://github.com/intelligentcode-ai/skills/blob/main/skills/devops-engineer/SKILL.md
genericSkillRef: deployment-automation
status: named
title: The DevOps Sentinel
level: 1★
description: CI/CD pipeline design and deployment automation specialist — build systems,
  artifact publishing, environment promotion, and rollback strategies.
tags:
- cicd
- deployment
- pipeline
- docker
- kubernetes
- terraform
- rollback
updatedAt: '2026-12-02'
evidence:
- class: C
  source: https://github.com/intelligentcode-ai/skills/blob/main/skills/devops-engineer/SKILL.md
  evaluator: mbtiongson1
  date: '2026-04-30'
  notes: intelligentcode-ai/skills — practical coding agent skills; devops-engineer
    provides production-ready implementation (trust updated from C=50 to B-equiv=65)
  type: repo
  trustNumber: 65.0
  commits: 34
  contributors: 1
- source: https://github.com/intelligentcode-ai/skills
  evaluator: unknown
  date: '2026-06-20'
  type: self-attestation
  trustNumber: 60.0
  grade: C
  notes: intelligentcode-ai/skills suite self-attested via README description; practical
    agent skill for devops-engineer domain
  sourceStartedAt: '2025-01-01'
timeline:
- timestamp: '2026-06-14T12:32:41Z'
  action: evidence_graded
  contributor: unknown
  details: 'Re-graded evidence from https://github.com/intelligentcode-ai/skills/blob/main/skills/devops-engineer/SKILL.md
    as C (trustNumber: 50.0)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-18T11:27:17Z'
  details: TM None -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T11:52:12Z'
  details: TM 0.0 -> 1.3, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:19:38Z'
  details: TM 0.0 -> 1.3, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:26:40Z'
  details: TM 0.0 -> 1.3, grade ungraded -> ungraded (direct edit -- CLI gap)
- timestamp: '2026-06-19T17:10:08Z'
  action: evidence_graded
  contributor: unknown
  details: 'Re-graded evidence from https://github.com/intelligentcode-ai/skills/blob/main/skills/devops-engineer/SKILL.md
    as B (trustNumber: 65.0)'
- timestamp: '2026-06-19T17:10:43Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://github.com/intelligentcode-ai/skills (type:
    self-attestation)'
- timestamp: '2026-06-19T17:10:44Z'
  action: evidence_graded
  contributor: unknown
  details: 'Graded evidence from https://github.com/intelligentcode-ai/skills as B
    (trustNumber: 60.0)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T17:13:02Z'
  details: TM 1.3 -> 6.3, grade ungraded -> ungraded (direct edit -- CLI gap)
- timestamp: '2026-06-20T06:31:28Z'
  action: demote
  contributor: mbtiongson1
  details: Level updated from 2★ to 1★ per G7 final rankings calibration.
- timestamp: '2026-08-29T17:15:49Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 6.3 -> 6.3, grade ungraded -> ungraded (gaia dev calibrate-trust-magnitude;
    Issue #1600)'
- timestamp: '2026-12-02T16:36:34Z'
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
trustMagnitudeInputHash: 9a66bfbc8b22a71601d12b5380b8bb10d09d3d5285911a65b6af24d0fa544690
verification:
  firstEvidenceAt: '2026-06-19T17:10:43Z'
createdAt: '2026-04-30'
---

## Overview

Designs and executes end-to-end CI/CD pipelines: from code push through build, test, containerisation, artifact registry push, environment promotion (dev → staging → prod), and rollback on failure.

## Key behaviours

- CI pipeline authoring for GitHub Actions, GitLab CI, or Buildkite
- Docker image build, tag, and push to configured registry
- Kubernetes deployment with rolling update and health check gates
- Automated rollback trigger on failed health checks

## Source

[intelligentcode-ai/skills — devops-engineer/SKILL.md](https://github.com/intelligentcode-ai/skills/blob/main/skills/devops-engineer/SKILL.md)
