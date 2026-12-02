---
id: garrytan/browse
name: Browse
contributor: garrytan
origin: false
genericSkillRef: browser-control
status: named
title: Gstack Browse — Directed Browser Navigation
catalogRef: garrytan-browse
level: 3★
description: Drives a browser to a target URL, navigates multi-step user journeys,
  and captures screenshots or structured observations for downstream verification
  or reporting.
links:
  github: https://github.com/garrytan/gstack/blob/main/browse/SKILL.md
tags:
- browser-control
- navigation
- qa
createdAt: '2026-05-18'
updatedAt: '2026-09-05'
timeline:
- timestamp: '2026-06-02T23:32:59Z'
  action: rank_up
  contributor: unknown
  details: Origin status set to true.
- timestamp: '2026-06-02T23:45:09Z'
  action: demote
  contributor: unknown
  details: Calibrated level from 3★ to 2★
- timestamp: '2026-06-03T05:51:28Z'
  action: evidence_added
  contributor: unknown
  details: Added B evidence from https://github.com/garrytan/gstack/blob/main/browse/SKILL.md
- timestamp: '2026-06-03T05:51:38Z'
  action: rank_up
  contributor: unknown
  details: Calibrated level from 2★ to 3★
- timestamp: '2026-06-14T12:32:19Z'
  action: evidence_graded
  contributor: unknown
  details: 'Re-graded evidence from https://github.com/garrytan/gstack/blob/main/browse/SKILL.md
    as B (trustNumber: 70.0)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-18T11:27:14Z'
  details: TM None -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T10:36:26Z'
  details: TM 0.0 -> 36.0, grade ungraded -> C (direct edit -- CLI gap)
- timestamp: '2026-06-19T12:39:00Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://github.com/garrytan/gstack/issues/2055 (type:
    peer-review)'
- timestamp: '2026-06-19T12:39:16Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://github.com/garrytan/gstack/issues/2048 (type:
    peer-review)'
- timestamp: '2026-06-19T12:39:31Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://github.com/garrytan/gstack/issues/1989 (type:
    peer-review)'
- timestamp: '2026-06-19T12:39:48Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://github.com/garrytan/gstack/issues/1953 (type:
    peer-review)'
- timestamp: '2026-06-19T12:40:03Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://github.com/garrytan/gstack/issues/1784 (type:
    peer-review)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T12:53:50Z'
  details: TM 36.0 -> 88.5, grade C -> B (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:19:37Z'
  details: TM 0.0 -> 88.5, grade ungraded -> B (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:26:37Z'
  details: TM 0.0 -> 88.5, grade ungraded -> B (direct edit -- CLI gap)
- timestamp: '2026-08-29T17:15:45Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 88.5 -> 88.5, grade B -> B (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-09-04T18:43:50Z'
  action: recalibrate_trust_magnitude
  contributor: unknown
  details: 'TM 88.5 -> 88.5, grade B -> B (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-12-02T04:38:17Z'
  action: note
  contributor: mbtiongson1
  details: Support piece 'setup-browser-cookies' attached (unranked; formerly named
    skill garrytan/setup-browser-cookies, last rank 2★). Founder ruling 2026-12-01
    HOLD-047 option A (support skills are unranked) + founder ruling 2026-12-02 support
    candidates
evidence:
- class: B
  source: https://github.com/garrytan/gstack/blob/main/browse/SKILL.md
  evaluator: mbtiongson1
  date: '2026-06-03'
  notes: 'Public SKILL.md in the garrytan/gstack suite repo (verified live). Drives
    a browser to a target URL, navigates multi-step user journeys, and captures screenshots
    or structured observations for downstream… (backfilled — class-to-type migration)
    (CLI gap: commits+contributors not writable via gaia dev evidence)'
  type: repo
  commits: 323
  contributors: 9
  trustNumber: 70.0
  grade: B
- source: https://github.com/garrytan/gstack/issues/2055
  evaluator: mbtiongson1
  date: '2026-06-19'
  type: peer-review
  class: A
  notes: Bug report for /browse
  grade: C
- source: https://github.com/garrytan/gstack/issues/2048
  evaluator: mbtiongson1
  date: '2026-06-19'
  type: peer-review
  class: A
  notes: Bug report for /browse
  grade: C
- source: https://github.com/garrytan/gstack/issues/1989
  evaluator: mbtiongson1
  date: '2026-06-19'
  type: peer-review
  class: A
  notes: Bug report for /browse
- source: https://github.com/garrytan/gstack/issues/1953
  evaluator: mbtiongson1
  date: '2026-06-19'
  type: peer-review
  class: A
  notes: Bug report for /browse
- source: https://github.com/garrytan/gstack/issues/1784
  evaluator: mbtiongson1
  date: '2026-06-19'
  type: peer-review
  class: A
  notes: Bug report for /browse
trustMagnitude: 88.5
overallTrustGrade: B
apexGateStatus:
  aGradedOriginsGte5: false
  sourceTenureDaysGte180AorS: false
  directNestedSuiteGte1: false
  depth2OnlyReachableGte1: false
  overallGradeS: false
  apexPromotionPrSigned: false
  crossOrgVerifier: null
  systemWideCap: null
verification:
  firstEvidenceAt: '2026-06-03T05:51:28Z'
trustMagnitudeInputHash: 63c67813bd921c61fbf5f8e5c982875fa300f6209af1d1d4911d88eab887a1d7
suiteRef: garrytan/gstack
---

## Overview

Drives a browser to a target URL, navigates multi-step user journeys, and captures screenshots or structured observations for downstream verification or reporting.
