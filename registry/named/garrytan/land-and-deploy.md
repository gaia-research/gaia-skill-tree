---
id: garrytan/land-and-deploy
name: Land and Deploy
contributor: garrytan
origin: false
genericSkillRef: deployment-automation
status: named
title: Land and Deploy
catalogRef: garrytan-land-and-deploy
level: 2★
description: Automates the final production shipping stages — merging a PR, monitoring
  CI/deploy completion, and verifying live site health through canary checks — picking
  up where /ship leaves off with safety gates at each step to prevent broken deployments
  reaching users.
links:
  github: https://github.com/garrytan/gstack/blob/main/land-and-deploy/SKILL.md
tags:
- deployment
- production
- merge
- canary
createdAt: '2026-05-18'
updatedAt: '2026-11-09'
suiteRef: garrytan/gstack
evidence:
- class: B
  source: https://github.com/garrytan/gstack/blob/main/land-and-deploy/SKILL.md
  evaluator: mbtiongson1
  date: '2026-06-03'
  notes: 'Public SKILL.md in the garrytan/gstack suite repo (verified live). Automates
    the final production shipping stages — merging a PR, monitoring CI/deploy completion,
    and verifying live site health through canary… (backfilled — class-to-type migration)
    (CLI gap: commits+contributors not writable via gaia dev evidence)'
  type: repo
  commits: 323
  contributors: 9
  trustNumber: 70.0
  grade: B
- source: https://github.com/garrytan/gstack
  evaluator: unknown
  updatedAt: '2026-10-01'
  date: '2026-06-20'
  type: github-stars-own
  trustNumber: 85.0
  grade: C
  notes: gstack suite repo — 110,930 GitHub stars; land-and-deploy is 1 of 42 named
    skills (verified 2026-06-20)
  stars: 134645
  skillCountInRepo: 42
  sourceStartedAt: '2024-01-01'
timeline:
- timestamp: '2026-06-03T05:51:34Z'
  action: evidence_added
  contributor: unknown
  details: Added B evidence from https://github.com/garrytan/gstack/blob/main/land-and-deploy/SKILL.md
- timestamp: '2026-06-14T12:32:22Z'
  action: evidence_graded
  contributor: unknown
  details: 'Re-graded evidence from https://github.com/garrytan/gstack/blob/main/land-and-deploy/SKILL.md
    as B (trustNumber: 70.0)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-18T11:27:15Z'
  details: TM None -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T10:36:26Z'
  details: TM 0.0 -> 36.0, grade ungraded -> C (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:19:37Z'
  details: TM 0.0 -> 36.0, grade ungraded -> C (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:26:37Z'
  details: TM 0.0 -> 36.0, grade ungraded -> C (direct edit -- CLI gap)
- timestamp: '2026-06-19T16:47:42Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://github.com/garrytan/gstack (type: github-stars-own)'
- timestamp: '2026-06-19T16:47:43Z'
  action: evidence_graded
  contributor: unknown
  details: 'Graded evidence from https://github.com/garrytan/gstack as A (trustNumber:
    85.0)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T17:13:01Z'
  details: TM 36.0 -> 63.73, grade C -> B (direct edit -- CLI gap)
- timestamp: '2026-06-20T06:31:22Z'
  action: demote
  contributor: mbtiongson1
  details: Level updated from 4★ to 3★ per G7 final rankings calibration.
- timestamp: '2026-08-25T13:17:09Z'
  action: recalibrate_trust_magnitude
  contributor: unknown
  details: 'TM 63.73 -> 67.4, grade B -> B (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-08-29T17:15:46Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 67.4 -> 50.0, grade B -> B (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-09-04T10:58:44Z'
  action: recalibrate_trust_magnitude
  contributor: unknown
  details: 'TM 50.0 -> 50.0, grade B -> B (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-10-30T04:58:32Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 50.0 -> 50.0, grade B -> B (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-11-08T09:25:43Z'
  action: demote
  contributor: mbtiongson1
  details: Calibrated level from 3★ to 2★
- timestamp: '2026-11-08T18:17:50Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 50.0 -> 49.9, grade B -> C (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-12-02T04:38:57Z'
  action: note
  contributor: mbtiongson1
  details: Support piece 'setup-deploy' attached (unranked; formerly named skill garrytan/setup-deploy,
    last rank 2★). Founder ruling 2026-12-01 HOLD-047 option A (support skills are
    unranked) + founder ruling 2026-12-02 support candidates
trustMagnitude: 49.9
overallTrustGrade: C
apexGateStatus:
  aGradedOriginsGte5: false
  sourceTenureDaysGte180AorS: true
  directNestedSuiteGte1: false
  depth2OnlyReachableGte1: false
  overallGradeS: false
  apexPromotionPrSigned: false
  crossOrgVerifier: null
  systemWideCap: null
verification:
  firstEvidenceAt: '2026-06-03T05:51:34Z'
trustMagnitudeInputHash: 18dc551f710017d44596f00a3a40cec9a2853d38012037c254e8c4bf8df6cb92
---

## Overview

Land and Deploy handles the production handoff that /ship leaves at the PR stage. It makes the merge decision, monitors CI pipeline completion, waits for the deploy to propagate, then runs canary health checks against the live site — with safety gates throughout to halt and alert rather than silently shipping a broken build.
