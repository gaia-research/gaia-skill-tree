---
id: ruvnet/github-multi-repo
name: GitHub Multi-Repo
contributor: ruvnet
origin: true
genericSkillRef: multi-repo-coordination
status: named
title: The Repository Conductor
catalogRef: ruvnet-github-multi-repo
level: 2★
description: Manages synchronized operations across multiple GitHub repositories including
  cross-repo PRs, dependency tracking, and bulk workflow automation.
links:
  github: https://github.com/ruvnet/ruflo/blob/main/.claude/skills/github-multi-repo/SKILL.md
tags:
- github
- multi-repo
- cross-repo
- dependency-tracking
- bulk-operations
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
- timestamp: '2026-06-14T12:32:56Z'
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
- timestamp: '2026-12-22T02:40:32Z'
  action: note
  contributor: unknown
  details: Updated GitHub link to https://github.com/ruvnet/ruflo/blob/main/.claude/skills/github-multi-repo/SKILL.md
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
trustMagnitudeInputHash: e292a86f292547c02afa6123ae9ddfbc73899f4caa786e1f67b2ccc15cdbdefa
suiteRef: ruvnet/ruflo
---

## Overview

GitHub Multi-Repo provides coordination across multiple repositories simultaneously. It handles cross-repository pull requests, dependency version tracking, bulk issue operations, and coordinated workflow triggers across repository sets. Useful for monorepo migrations and microservice fleet management.

## Key Capabilities

- **Cross-repo PR management**: coordinated pull requests spanning multiple repositories
- **Dependency tracking**: version synchronization and dependency graph management across repos
- **Bulk workflow triggers**: coordinated GitHub Actions execution across repository sets
- **Coordinated tagging and releases**: synchronized version tagging and release publishing

## Origin

First published by @ruvnet as part of the Ruflo orchestration platform. This is the origin implementation for the `multi-repo-coordination` skill bucket.

Sourced from the Ruflo platform (ruvnet/ruflo, 34k+ stars).
