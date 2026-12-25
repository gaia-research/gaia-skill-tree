---
id: ruvnet/skill-builder
name: Skill Builder
contributor: ruvnet
origin: false
genericSkillRef: skill-authoring
status: named
title: The Skill Forger
catalogRef: ruvnet-skill-builder
level: 1★
description: Guides creation of new Ruflo skills through templating, testing, and
  publishing workflows.
links:
  github: https://github.com/ruvnet/ruflo/blob/main/.claude/skills/skill-builder/SKILL.md
tags:
- skill-authoring
- templating
- publishing
- skill-development
- testing
createdAt: '2026-05-19'
updatedAt: '2026-12-22'
suiteRef: ruvnet/ruflo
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
  timestamp: '2026-06-18T11:27:21Z'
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
- timestamp: '2026-12-22T02:41:17Z'
  action: note
  contributor: unknown
  details: Updated GitHub link to https://github.com/ruvnet/ruflo/blob/main/.claude/skills/skill-builder/SKILL.md
trustMagnitudeInputHash: 98822c4bf2fc7a027d4dca7f6ab2a8b2c81f7f31573ee183d28ffbde59070031
---

## Overview

Skill Builder provides a complete guided workflow for creating, testing, and publishing new Ruflo skills. It generates opinionated skill templates, scaffolds SKILL.md documentation, creates test fixtures, and walks through the marketplace publishing process step by step. Both first-time skill authors and experienced contributors benefit from the standardized structure it enforces.

## Key Capabilities

- **Skill template generation**: scaffolds new skills from standardized Ruflo skill templates
- **SKILL.md authoring**: guides structured documentation of capabilities, inputs, and outputs
- **Test scaffolding**: generates test fixtures and harness code for new skills
- **Marketplace publishing workflow**: step-by-step publishing to the Ruflo skill marketplace

## Origin

Published by @ruvnet as a variant implementation for the `skill-authoring` skill bucket.

Sourced from the Ruflo platform (ruvnet/ruflo, 34k+ stars).

## Installation

This skill is part of the Ruflo orchestration platform.

```bash
npx ruflo@latest init
```

See the [Ruflo (ruvnet/ruflo)](../ruvnet/ruflo.md) capstone for full multi-topology installation options.
