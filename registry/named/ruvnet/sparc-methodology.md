---
id: ruvnet/sparc-methodology
name: SPARC Methodology
contributor: ruvnet
origin: false
genericSkillRef: agentic-workflow-design
status: named
title: The Five-Phase Maestro
catalogRef: ruvnet-sparc-methodology
level: 1★
description: Systematic 5-phase AI development methodology (Specification, Pseudocode,
  Architecture, Refinement, Completion) with 17 agent modes.
links:
  github: https://github.com/ruvnet/ruflo/blob/main/.claude/skills/sparc-methodology/SKILL.md
tags:
- sparc
- methodology
- workflow-design
- multi-agent
- tdd
createdAt: '2026-05-19'
updatedAt: '2026-12-22'
suiteRef: ruvnet/ruflo
timeline:
- timestamp: '2026-06-02T23:48:22Z'
  action: demote
  contributor: unknown
  details: Calibrated level from 3★ to 1★
- action: migrate_trust_magnitude
  timestamp: '2026-06-18T11:27:21Z'
  details: TM None -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:19:39Z'
  details: TM 0.0 -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:26:44Z'
  details: TM 0.0 -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- timestamp: '2026-08-29T17:15:59Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 0.0 -> 0.0, grade ungraded -> ungraded (gaia dev calibrate-trust-magnitude;
    Issue #1600)'
- timestamp: '2026-12-22T02:41:21Z'
  action: note
  contributor: unknown
  details: Updated GitHub link to https://github.com/ruvnet/ruflo/blob/main/.claude/skills/sparc-methodology/SKILL.md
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
trustMagnitudeInputHash: 9af5d91a32a379af25bbe04b210d48e804a47fffdf9147328813b2367fa2df2b
---

## Overview

SPARC Methodology formalizes AI-assisted software development into five deterministic phases: Specification, Pseudocode, Architecture, Refinement, and Completion. Each phase activates specialized agent modes drawn from a library of 17 specialists, ensuring the right expertise is applied at each development stage. Parallel topology execution delivers 2.8–4.4x speed improvements over sequential approaches, with TDD principles woven throughout.

## Key Capabilities

- **5-phase SPARC framework**: Specification → Pseudocode → Architecture → Refinement → Completion phases
- **17 specialist agent modes**: dedicated agents for each development sub-discipline activated by phase
- **Parallel topology execution**: 2.8–4.4x speed improvements through concurrent phase workstreams
- **TDD integration**: test-driven development principles enforced at every SPARC phase boundary

## Origin

Published by @ruvnet as a variant implementation for the `agentic-workflow-design` skill bucket.

Sourced from the Ruflo platform (ruvnet/ruflo, 34k+ stars).

## Installation

This skill is part of the Ruflo orchestration platform.

```bash
npx ruflo@latest init
```

See the [Ruflo (ruvnet/ruflo)](../ruvnet/ruflo.md) capstone for full multi-topology installation options.
