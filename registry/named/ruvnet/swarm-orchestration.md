---
id: ruvnet/swarm-orchestration
name: Swarm Orchestration
contributor: ruvnet
origin: true
genericSkillRef: swarm-topology-management
status: named
title: The Topology Architect
catalogRef: ruvnet-swarm-orchestration
level: 2★
description: Initializes and manages multi-agent swarm network topologies (hierarchical,
  mesh, ring, star) with automatic load balancing, fault tolerance, and shared memory
  coordination.
links:
  github: https://github.com/ruvnet/ruflo/blob/main/.claude/skills/swarm-orchestration/SKILL.md
tags:
- swarm
- topology
- multi-agent
- load-balancing
- fault-tolerance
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
- timestamp: '2026-06-02T23:48:23Z'
  action: demote
  contributor: unknown
  details: Calibrated level from 3★ to 1★
- timestamp: '2026-06-14T12:33:00Z'
  action: evidence_graded
  contributor: unknown
  details: 'Re-graded evidence from https://github.com/ruvnet/ruflo as B (trustNumber:
    70.0)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-18T11:27:21Z'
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
- timestamp: '2026-09-04T18:43:52Z'
  action: recalibrate_trust_magnitude
  contributor: unknown
  details: 'TM 36.0 -> 36.0, grade C -> C (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-12-22T02:41:35Z'
  action: note
  contributor: unknown
  details: Updated GitHub link to https://github.com/ruvnet/ruflo/blob/main/.claude/skills/swarm-orchestration/SKILL.md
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
trustMagnitudeInputHash: a2d710db7d9aa58c981056e73a368f2b7e246ab9e7ee40efaeefa3bc8af7c752
suiteRef: ruvnet/ruflo
---

## Overview

Swarm Orchestration provides foundational swarm network topology management for multi-agent systems. It supports four topology patterns: hierarchical for centralized coordination, mesh for peer-to-peer equality, ring for sequential processing, and star for delegation. The system handles load balancing through performance-based agent selection and provides built-in fault tolerance with retry logic and task reassignment.

## Key Capabilities

- **4 topology patterns**: hierarchical, mesh, ring, and star agent network configurations
- **Load balancing**: performance-based agent selection and dynamic work distribution
- **Fault tolerance**: retry logic and automatic task reassignment on agent failure
- **Shared memory coordination**: cross-agent context sharing for coherent swarm behavior
- **Real-time performance monitoring**: live agent health and throughput metrics

## Origin

First published by @ruvnet as part of the Ruflo orchestration platform. This is the origin implementation for the `swarm-topology-management` skill bucket.

Sourced from the Ruflo platform (ruvnet/ruflo, 34k+ stars).

## Installation

This skill is part of the Ruflo orchestration platform.

```bash
npx ruflo@latest init
```

See the [Ruflo (ruvnet/ruflo)](../ruvnet/ruflo.md) capstone for full multi-topology installation options.
