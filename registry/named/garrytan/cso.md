---
id: garrytan/cso
name: CSO
contributor: garrytan
origin: true
genericSkillRef: security-audit
status: named
title: Chief Security Officer Mode
catalogRef: garrytan-cso
level: 2★
description: Infrastructure-first security audit focusing on secrets archaeology,
  dependency supply chain, and CI/CD security. Includes OWASP Top 10, STRIDE threat
  modeling, and active verification with daily (zero-noise) and monthly (comprehensive)
  scan modes.
links:
  github: https://github.com/garrytan/gstack/blob/1bd2330350a6aa978f5c91de3c0be97004d0617b/cso/SKILL.md
tags:
- security
- infrastructure
- audit
- threat-modeling
- cso
createdAt: '2026-05-12'
updatedAt: '2026-11-30'
evidence:
- class: B
  source: https://github.com/garrytan/gstack/blob/main/cso/SKILL.md
  evaluator: mbtiongson1
  date: '2026-06-03'
  notes: 'Public SKILL.md in the garrytan/gstack suite repo (verified live). Infrastructure-first
    security audit focusing on secrets archaeology, dependency supply chain, and CI/CD
    security. Includes OWASP Top 10, STRIDE… (backfilled — class-to-type migration)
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
  notes: gstack suite repo — 110,930 GitHub stars; cso is 1 of 42 named skills (verified
    2026-06-20)
  stars: 134645
  skillCountInRepo: 42
  sourceStartedAt: '2024-01-01'
timeline:
- timestamp: '2026-06-03T05:51:31Z'
  action: evidence_added
  contributor: unknown
  details: Added B evidence from https://github.com/garrytan/gstack/blob/main/cso/SKILL.md
- timestamp: '2026-06-14T12:32:20Z'
  action: evidence_graded
  contributor: unknown
  details: 'Re-graded evidence from https://github.com/garrytan/gstack/blob/main/cso/SKILL.md
    as B (trustNumber: 70.0)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-18T11:27:14Z'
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
- timestamp: '2026-06-19T16:47:24Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://github.com/garrytan/gstack (type: github-stars-own)'
- timestamp: '2026-06-19T16:47:24Z'
  action: evidence_graded
  contributor: unknown
  details: 'Graded evidence from https://github.com/garrytan/gstack as A (trustNumber:
    85.0)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T17:13:00Z'
  details: TM 36.0 -> 63.73, grade C -> B (direct edit -- CLI gap)
- timestamp: '2026-06-20T06:31:21Z'
  action: demote
  contributor: mbtiongson1
  details: Level updated from 4★ to 3★ per G7 final rankings calibration.
- timestamp: '2026-08-25T13:17:09Z'
  action: recalibrate_trust_magnitude
  contributor: unknown
  details: 'TM 63.73 -> 67.4, grade B -> B (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-08-29T17:15:45Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 67.4 -> 286.0, grade B -> A (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-09-02T15:11:17Z'
  action: rank_up
  contributor: unknown
  details: Calibrated level from 3★ to 4★
- timestamp: '2026-09-04T10:58:44Z'
  action: recalibrate_trust_magnitude
  contributor: unknown
  details: 'TM 286.0 -> 50.0, grade A -> B (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-09-09T20:31:04Z'
  action: demote
  contributor: mbtiongson1
  details: Calibrated level from 4★ to 3★
- timestamp: '2026-10-30T04:58:32Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 50.0 -> 50.0, grade B -> B (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-11-08T09:25:04Z'
  action: demote
  contributor: mbtiongson1
  details: Calibrated level from 3★ to 2★
- timestamp: '2026-11-08T18:17:19Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 50.0 -> 49.9, grade B -> C (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-11-29T19:50:41Z'
  action: note
  contributor: mbtiongson1
  details: Updated GitHub link to https://github.com/garrytan/gstack/blob/1bd2330350a6aa978f5c91de3c0be97004d0617b/cso/SKILL.md
- timestamp: '2026-11-29T19:51:19Z'
  action: upstream_deprecated
  contributor: mbtiongson1
  previousValue: null
  newValue: null
  details: 'Founder decision #2527 HOLD-050: freeze at 2★ on the last verified upstream
    copy in gstack v1.91.318.0 (skill v3.0.0). The recorded main path is gone; retain
    https://github.com/garrytan/gstack/blob/1bd2330350a6aa978f5c91de3c0be97004d0617b/cso/SKILL.md
    as historical source.'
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
  firstEvidenceAt: '2026-06-03T05:51:31Z'
trustMagnitudeInputHash: 013c4e5c339b025ed9a231d74681222702be2cc28a9ef82d9b94335facb79ea7
suiteRef: garrytan/gstack
installable: false
---

## Overview

The CSO skill provides an opinionated security posture focused on the entire supply chain and infrastructure. It goes beyond simple code scanning to include secrets detection, dependency analysis, and active threat modeling, maintaining a persistent history of audit trends.
