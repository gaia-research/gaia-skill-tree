---
id: ruvnet/reasoningbank-intelligence
name: ReasoningBank Intelligence
contributor: ruvnet
origin: true
genericSkillRef: adaptive-pattern-learning
status: named
title: The Strategy Optimizer
catalogRef: ruvnet-reasoningbank-intelligence
level: 2★
description: Implements adaptive learning through pattern recognition, strategy optimization,
  and meta-learning that improves agent decision quality from cumulative experience.
links:
  github: https://github.com/ruvnet/ruflo/blob/main/.claude/skills/reasoningbank-intelligence/SKILL.md
tags:
- adaptive-learning
- pattern-recognition
- meta-learning
- strategy-optimization
createdAt: '2026-05-19'
updatedAt: '2026-12-22'
evidence:
- class: B
  source: https://github.com/ruvnet/ruflo
  evaluator: mbtiongson1
  date: '2026-05-19'
  notes: Ruflo orchestration platform — 34k+ GitHub stars. (backfilled — class-to-type
    migration)
  type: repo
  trustNumber: 70.0
  commits: 6899
  contributors: 32
  grade: B
timeline:
- timestamp: '2026-06-02T23:48:22Z'
  action: demote
  contributor: unknown
  details: Calibrated level from 3★ to 1★
- timestamp: '2026-06-14T12:32:57Z'
  action: evidence_graded
  contributor: unknown
  details: 'Re-graded evidence from https://github.com/ruvnet/ruflo as B (trustNumber:
    70.0)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-18T11:27:20Z'
  details: TM None -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T11:07:58Z'
  details: TM 0.0 -> 36.0, grade ungraded -> C (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:19:39Z'
  details: TM 0.0 -> 36.0, grade ungraded -> C (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:26:44Z'
  details: TM 0.0 -> 36.0, grade ungraded -> C (direct edit -- CLI gap)
- timestamp: '2026-06-20T06:31:37Z'
  action: rank_up
  contributor: mbtiongson1
  details: Level updated from 1★ to 2★ per G7 final rankings calibration.
- timestamp: '2026-08-29T17:15:59Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 36.0 -> 36.0, grade C -> C (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-09-04T18:43:51Z'
  action: recalibrate_trust_magnitude
  contributor: unknown
  details: 'TM 36.0 -> 36.0, grade C -> C (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-12-22T02:41:12Z'
  action: note
  contributor: unknown
  details: Updated GitHub link to https://github.com/ruvnet/ruflo/blob/main/.claude/skills/reasoningbank-intelligence/SKILL.md
trustMagnitude: 36.0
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
trustMagnitudeInputHash: f8cf37946c899b3f60aa9b3e96a45a8c7ea225f099af1797e6e5204b2f7fa040
suiteRef: ruvnet/ruflo
---

## Overview

ReasoningBank Intelligence enables AI agents to develop genuine self-improvement through a feedback learning loop. Each task outcome is recorded with metrics and success indicators. The system identifies optimal strategies per scenario type, ranks approaches by historical performance, and builds meta-learning insights about effective learning approaches themselves. Knowledge transfers across related domains via vector similarity.

## Key Capabilities

- **Experience recording**: task outcomes logged with metrics and success indicators for analysis
- **Pattern matching**: scenario identification and optimal strategy association
- **Strategy ranking**: historical performance-based prioritization across approach types
- **Meta-learning**: learning about learning — insights about which learning strategies work best
- **Cross-domain knowledge transfer**: domain generalization via vector similarity matching

## Origin

First published by @ruvnet as part of the Ruflo orchestration platform. This is the origin implementation for the `adaptive-pattern-learning` skill bucket.

Sourced from the Ruflo platform (ruvnet/ruflo, 34k+ stars).
