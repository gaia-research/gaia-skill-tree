---
id: ruvnet/reasoningbank-agentdb
name: ReasoningBank AgentDB
contributor: ruvnet
origin: false
genericSkillRef: agent-memory-learning
status: named
title: The Knowledge Crystallizer
catalogRef: ruvnet-reasoningbank-agentdb
level: 1★
description: Persists agent reasoning patterns in AgentDB vector memory and retrieves
  them semantically for continuous self-improvement across sessions.
links:
  github: https://github.com/ruvnet/ruflo/blob/main/.claude/skills/reasoningbank-agentdb/SKILL.md
tags:
- reasoning-persistence
- vector-memory
- agentdb
- self-improvement
createdAt: '2026-05-19'
updatedAt: '2026-12-22'
trustMagnitude: 0.0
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
timeline:
- action: migrate_trust_magnitude
  timestamp: '2026-06-18T11:27:20Z'
  details: TM None -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:19:39Z'
  details: TM 0.0 -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:26:44Z'
  details: TM 0.0 -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- timestamp: '2026-06-20T06:31:37Z'
  action: demote
  contributor: mbtiongson1
  details: Level updated from 2★ to 1★ per G7 final rankings calibration.
- timestamp: '2026-08-29T17:15:59Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 0.0 -> 0.0, grade ungraded -> ungraded (gaia dev calibrate-trust-magnitude;
    Issue #1600)'
- timestamp: '2026-09-04T18:43:51Z'
  action: recalibrate_trust_magnitude
  contributor: unknown
  details: 'TM 0.0 -> 0.0, grade ungraded -> ungraded (gaia dev calibrate-trust-magnitude;
    Issue #1600)'
- timestamp: '2026-12-22T02:41:08Z'
  action: note
  contributor: unknown
  details: Updated GitHub link to https://github.com/ruvnet/ruflo/blob/main/.claude/skills/reasoningbank-agentdb/SKILL.md
trustMagnitudeInputHash: c93c4b66638d2a738664a49c2e5598eb35b871b945ad195fb534411e0d2dd660
suiteRef: ruvnet/ruflo
---

## Overview

ReasoningBank AgentDB bridges the reasoning pattern bank with AgentDB vector storage. It serializes agent decision trajectories into vector-searchable formats, enabling future sessions to retrieve relevant past reasoning patterns via semantic similarity. This creates a persistent institutional memory that improves decision quality over time.

## Key Capabilities

- **Reasoning pattern serialization**: conversion of decision trajectories into vector-searchable representations
- **Vector storage persistence**: AgentDB-backed durable storage for cross-session memory
- **Semantic pattern retrieval**: similarity-based lookup of relevant past reasoning chains
- **Trajectory analysis**: decomposition and indexing of multi-step agent decision paths

## Origin

First published by @ruvnet as part of the Ruflo orchestration platform. This is the origin implementation for the `learned-memory-integration` skill bucket.

Sourced from the Ruflo platform (ruvnet/ruflo, 34k+ stars).
