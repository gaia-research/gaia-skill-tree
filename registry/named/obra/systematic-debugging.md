---
id: obra/systematic-debugging
name: Systematic Debugging
contributor: obra
origin: false
genericSkillRef: systematic-debugging
status: named
title: The Root Cause Hunter
level: 3★
description: Finds the root cause before attempting any fix — building a minimal reproduction,
  forming ranked hypotheses, and instrumenting to confirm before writing a single
  corrective line.
links:
  github: https://github.com/obra/superpowers/blob/main/skills/systematic-debugging/SKILL.md
tags:
- debugging
- root-cause
- hypothesis-driven
- instrumentation
- reproduction
createdAt: '2026-05-18'
updatedAt: '2026-11-28'
suiteRef: obra/superpowers
evidence:
- class: B
  source: https://github.com/obra/superpowers/blob/main/skills/systematic-debugging/SKILL.md
  evaluator: mbtiongson1
  date: '2026-05-18'
  notes: obra/superpowers — complete software development methodology for coding agents,
    196k+ stars, v5.1.0, adopted across Claude Code, Codex CLI, Gemini CLI, OpenCode,
    Cursor, GitHub Copilot CLI. (backfilled — class-to-type migration)
  type: repo
  trustNumber: 70.0
  commits: 609
  contributors: 36
  grade: B
- source: https://github.com/obra/superpowers/issues/1795
  evaluator: mbtiongson1
  date: '2026-06-19'
  type: social-signal
  class: A
  notes: Mentions systematic-debugging as candidate for nested subagents.
- source: https://www.youtube.com/watch?v=6YltXh12W-g
  evaluator: unknown
  date: '2026-06-19'
  type: social-signal
  class: A
  notes: 'Larridin podcast: Jesse Vincent explains obra/superpowers methodology covering
    brainstorming, plans, subagents, debugging, and git worktrees. 4,402 views (2026-06-19).'
  views: 4402
  grade: B
timeline:
- timestamp: '2026-06-02T23:33:00Z'
  action: demote
  contributor: unknown
  details: Origin status removed. Transferred to garrytan/investigate.
- timestamp: '2026-06-14T12:32:48Z'
  action: evidence_graded
  contributor: unknown
  details: 'Re-graded evidence from https://github.com/obra/superpowers/blob/main/skills/systematic-debugging/SKILL.md
    as B (trustNumber: 70.0)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-18T11:27:19Z'
  details: TM None -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T11:07:58Z'
  details: TM 0.0 -> 36.0, grade ungraded -> C (direct edit -- CLI gap)
- timestamp: '2026-06-19T12:47:17Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://github.com/obra/superpowers/issues/1795 (type:
    social-signal)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T12:53:51Z'
  details: TM 36.0 -> 36.0, grade C -> C (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:19:38Z'
  details: TM 0.0 -> 36.0, grade ungraded -> C (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:26:43Z'
  details: TM 0.0 -> 36.0, grade ungraded -> C (direct edit -- CLI gap)
- timestamp: '2026-06-19T14:26:03Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://www.youtube.com/watch?v=6YltXh12W-g (type:
    social-signal)'
- timestamp: '2026-06-19T14:27:53Z'
  action: evidence_added
  contributor: unknown
  details: Added evidence from https://www.youtube.com/watch?v=6YltXh12W-g
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T14:31:47Z'
  details: TM 36.0 -> 65.15, grade C -> B (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T14:32:19Z'
  details: TM 65.15 -> 65.15, grade B -> B (direct edit -- CLI gap)
- timestamp: '2026-08-29T17:15:56Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 65.15 -> 65.15, grade B -> B (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-11-27T20:46:12Z'
  action: evidence_removed
  contributor: mbtiongson1
  details: 'Removed dead/invalid evidence: https://www.youtube.com/watch?v=6YltXh12W-g'
- timestamp: '2026-11-27T20:46:24Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 65.15 -> 65.15, grade B -> B (gaia dev calibrate-trust-magnitude; Issue
    #1600; event-driven restamp after gaia dev rm-evidence, recomputation only, star
    level unchanged; Issue #1642)'
trustMagnitude: 65.15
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
  firstEvidenceAt: '2026-06-19T12:47:17Z'
trustMagnitudeInputHash: 517867ad5f9cd9089094c902de2f4cf6a9a6c7ea2ac142a2a1ee37a065f0d687
---

## Overview

Systematic Debugging by @obra prohibits speculative fixes. When a bug or test failure appears, the agent first confirms it can reproduce the issue deterministically, then minimises the reproduction to its essential form. It generates a ranked list of hypotheses, selects the most probable, instruments the code to test that hypothesis, and only writes a fix once the root cause is confirmed. Patches without a prior confirmed hypothesis are explicitly rejected.

## Origin

First published by @obra in the obra/superpowers skill library. This is the origin implementation for the `systematic-debugging` skill bucket.
