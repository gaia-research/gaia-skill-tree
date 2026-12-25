---
id: ruvnet/v3-ddd-architecture
name: V3 DDD Architecture
contributor: ruvnet
origin: false
role: variant
genericSkillRef: ubiquitous-language
status: named
title: The Domain Sculptor
catalogRef: ruvnet-v3-ddd-architecture
level: 2★
description: Applies Domain-Driven Design principles to the Ruflo v3 architecture
  including bounded contexts, aggregate roots, domain events, and ubiquitous language.
links:
  github: https://github.com/ruvnet/ruflo/blob/main/.claude/skills/v3-ddd-architecture/SKILL.md
tags:
- ddd
- domain-driven-design
- bounded-contexts
- aggregate-roots
- v3-sprint
createdAt: '2026-05-19'
updatedAt: '2026-12-22'
evidence:
- class: B
  source: https://github.com/ruvnet/ruflo
  evaluator: mbtiongson1
  date: '2026-06-10'
  notes: Part of the Ruflo orchestration platform (public repo); DDD restructuring
    of the v3 codebase documented in the suite. (backfilled — class-to-type migration)
  type: repo
  trustNumber: 70.0
  commits: 6899
  contributors: 32
  grade: B
timeline:
- timestamp: '2026-06-10T05:38:18Z'
  action: evidence_added
  contributor: unknown
  details: Added B evidence from https://github.com/ruvnet/ruflo
- timestamp: '2026-06-14T12:33:01Z'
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
- timestamp: '2026-08-29T17:16:00Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 36.0 -> 36.0, grade C -> C (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-09-04T18:43:52Z'
  action: recalibrate_trust_magnitude
  contributor: unknown
  details: 'TM 36.0 -> 36.0, grade C -> C (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-12-22T02:41:50Z'
  action: note
  contributor: unknown
  details: Updated GitHub link to https://github.com/ruvnet/ruflo/blob/main/.claude/skills/v3-ddd-architecture/SKILL.md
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
verification:
  firstEvidenceAt: '2026-06-10T05:38:18Z'
trustMagnitudeInputHash: 8001549d76f985907a9e900310a21225fed430f9b55e5d7e46f8a0b368a6333f
suiteRef: ruvnet/ruflo
---

## Overview

V3 DDD Architecture applies Domain-Driven Design methodology to the Ruflo v3 codebase restructuring. It establishes bounded contexts for the core orchestration, memory, plugin, and agent domains. Aggregate roots encapsulate domain logic, domain events enable decoupled cross-context communication, and ubiquitous language ensures consistent terminology across code, docs, and team communication.

## Key Capabilities

- **Bounded context definition**: explicit separation of orchestration, memory, plugin, and agent domains
- **Aggregate root design**: domain logic encapsulation with clear ownership boundaries
- **Domain event modeling**: decoupled cross-context communication via typed domain events
- **Ubiquitous language establishment**: consistent terminology across code, documentation, and team communication

## Origin

Published by @ruvnet as a variant implementation for the `ubiquitous-language` skill bucket.

Sourced from the Ruflo platform (ruvnet/ruflo, 34k+ stars).

## Installation

This skill is part of the Ruflo orchestration platform.

```bash
npx ruflo@latest init
```

See the [Ruflo (ruvnet/ruflo)](../ruvnet/ruflo.md) capstone for full multi-topology installation options.
