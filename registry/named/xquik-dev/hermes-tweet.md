---
id: xquik-dev/hermes-tweet
name: Hermes Tweet
contributor: xquik-dev
origin: true
genericSkillRef: x-twitter-automation
status: named
level: 2★
description: Installable Hermes Agent skill and plugin for X/Twitter search, reply
  reading, user lookup, monitoring, follower export, and approval-gated write actions.
links:
  github: https://github.com/Xquik-dev/hermes-tweet/blob/master/skills/hermes-tweet/SKILL.md
  docs: https://docs.xquik.com/guides/hermes-tweet
tags:
- x-twitter
- twitter
- social-automation
- hermes-agent
- monitoring
createdAt: '2026-05-15'
updatedAt: '2026-12-01'
evidence:
- class: B
  source: https://github.com/Xquik-dev/hermes-tweet
  evaluator: kriptoburak
  date: '2026-05-15'
  notes: 'Hermes Tweet provides an installable Hermes Agent X/Twitter skill and plugin
    for searching tweets, reading replies, looking up users, monitoring tweets, exporting
    followers, and gating post, reply, and DM actions. (backfilled — class-to-type
    migration) (CLI gap: commits+contributors not writable via gaia dev evidence)'
  type: repo
  commits: 439
  contributors: 2
  trustNumber: 70.0
- source: https://www.youtube.com/watch?v=8VJKkftUY3M
  evaluator: unknown
  date: '2026-06-20'
  type: social-signal
  trustNumber: 78.0
  grade: B
  notes: I Gave an AI Agent Full Control of My Twitter — Nick Puru AI Automation,
    35K views; covers Hermes Agent + Twitter/X automation using the hermes-tweet plugin
    pattern (verified 2026-06-20)
  views: 35000
  sourceStartedAt: '2025-01-01'
timeline:
- timestamp: '2026-06-14T12:33:03Z'
  action: evidence_graded
  contributor: unknown
  details: 'Re-graded evidence from https://github.com/Xquik-dev/hermes-tweet as B
    (trustNumber: 70.0)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-18T11:27:21Z'
  details: TM None -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T10:36:26Z'
  details: TM 0.0 -> 6.12, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:19:39Z'
  details: TM 0.0 -> 6.12, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:26:45Z'
  details: TM 0.0 -> 6.12, grade ungraded -> ungraded (direct edit -- CLI gap)
- timestamp: '2026-06-19T16:59:34Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://www.youtube.com/watch?v=8VJKkftUY3M (type:
    social-signal)'
- timestamp: '2026-06-19T16:59:34Z'
  action: evidence_graded
  contributor: unknown
  details: 'Graded evidence from https://www.youtube.com/watch?v=8VJKkftUY3M as B
    (trustNumber: 78.0)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T17:13:04Z'
  details: TM 6.12 -> 42.47, grade ungraded -> C (direct edit -- CLI gap)
- timestamp: '2026-06-20T06:31:38Z'
  action: demote
  contributor: mbtiongson1
  details: Level updated from 4★ to 3★ per G7 final rankings calibration.
- timestamp: '2026-09-05T00:00:00Z'
  action: demote
  author: mbtiongson1
  notes: 'Demoted from 3★ to 1★ Awakened (status is awakened; 2★+ requires status:
    named per CONTEXT.md) (#1699)'
  previousValue: 3★
  newValue: 1★
- timestamp: '2026-11-29T20:19:29Z'
  action: name
  contributor: mbtiongson1
  details: 'Promoted from awakened to named. Founder decision #2527 HOLD-022: restore
    the verified skill as Named with xquik-dev attribution; the prior demotion in
    #1699 corrected Awakened status, not upstream liveness.'
- timestamp: '2026-11-29T20:19:43Z'
  action: rank_up
  contributor: mbtiongson1
  details: Calibrated level from 1★ to 2★
- timestamp: '2026-12-01T10:13:00Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 42.47 -> 42.47, grade C -> C (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
trustMagnitude: 42.47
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
trustMagnitudeInputHash: b873e04eef3b482bc2d1c39f3b3f863180a499b52b53376318e2257786e98c87
verification:
  firstEvidenceAt: '2026-06-19T16:59:34Z'
title: Hermes Tweet
---

## Overview

Hermes Tweet gives Hermes Agent workflows a reusable X/Twitter automation route for searching tweets, reading replies, looking up users, monitoring tweets, exporting followers, and gating post, reply, or DM actions behind explicit approval.
