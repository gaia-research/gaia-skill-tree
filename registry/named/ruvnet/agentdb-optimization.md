---
id: ruvnet/agentdb-optimization
name: AgentDB Optimization
contributor: ruvnet
origin: true
genericSkillRef: vector-db-optimization
status: named
title: The Index Tuner
catalogRef: ruvnet-agentdb-optimization
level: 2★
description: Tunes AgentDB vector indices, implements database sharding, and monitors
  production performance for large-scale distributed agent memory.
links:
  github: https://github.com/ruvnet/ruflo/blob/main/.claude/skills/agentdb-optimization/SKILL.md
tags:
- vector-optimization
- sharding
- performance
- production
createdAt: '2026-05-19'
updatedAt: '2026-12-22'
evidence:
- class: B
  source: https://github.com/ruvnet/ruflo
  evaluator: mbtiongson1
  date: '2026-05-19'
  notes: 'Ruflo orchestration platform — 34k+ GitHub stars. (backfilled — class-to-type"
    migration) (CLI gap: --commits/--contributors not supported by gaia dev evidence)'
  type: repo
  trustNumber: 70.0
  commits: 6899
  contributors: 32
  grade: B
timeline:
- timestamp: '2026-06-14T12:32:51Z'
  action: evidence_graded
  contributor: unknown
  details: 'Re-graded evidence from https://github.com/ruvnet/ruflo as B (trustNumber:
    70.0)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-18T11:27:20Z'
  details: TM None -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T11:52:12Z'
  details: TM 0.0 -> 36.0, grade ungraded -> C (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:19:38Z'
  details: TM 0.0 -> 36.0, grade ungraded -> C (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:26:43Z'
  details: TM 0.0 -> 36.0, grade ungraded -> C (direct edit -- CLI gap)
- timestamp: '2026-08-29T17:15:58Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 36.0 -> 36.0, grade C -> C (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-09-04T18:43:51Z'
  action: recalibrate_trust_magnitude
  contributor: unknown
  details: 'TM 36.0 -> 36.0, grade C -> C (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-12-22T02:39:52Z'
  action: note
  contributor: unknown
  details: Updated GitHub link to https://github.com/ruvnet/ruflo/blob/main/.claude/skills/agentdb-optimization/SKILL.md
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
trustMagnitudeInputHash: 6afa7592b33fc328348917ca017886b8b76b902cfcece20193bf19e7f791cfae
suiteRef: ruvnet/ruflo
---

## Overview

AgentDB Optimization covers production-grade performance tuning for vector databases used by AI agents. This includes HNSW index tuning for 150x–12,500x faster search versus brute force, database sharding for horizontal scaling, connection pooling via singleton patterns, and comprehensive error handling for dimension mismatches and database locks.

## Key Capabilities

- **HNSW index tuning**: 150x–12,500x faster search performance compared to brute force
- **Database sharding**: horizontal scaling strategies for large vector stores
- **Connection pooling**: singleton patterns for efficient connection reuse
- **Production error handling**: dimension mismatch recovery and database lock resolution

## Origin

First published by @ruvnet as part of the Ruflo orchestration platform. This is the origin implementation for the `vector-db-optimization` skill bucket.

Sourced from the Ruflo platform (ruvnet/ruflo, 34k+ stars).
