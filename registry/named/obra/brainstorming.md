---
id: obra/brainstorming
name: Brainstorming
contributor: obra
origin: true
genericSkillRef: brainstorming
status: named
title: The Collaborative Blueprint
level: 4★
description: Explores user intent, requirements, and design before implementation.
  Turns ideas into fully formed designs and specs through natural collaborative dialogue.
links:
  github: https://github.com/obra/superpowers/blob/main/skills/brainstorming/SKILL.md
tags:
- brainstorming
- requirements
- design
- collaboration
- pre-implementation
createdAt: '2026-05-18'
updatedAt: '2026-11-28'
suiteRef: obra/superpowers
evidence:
- class: B
  source: https://github.com/obra/superpowers/blob/main/skills/brainstorming/SKILL.md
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
- source: https://github.com/obra/superpowers/issues/1773
  evaluator: mbtiongson1
  date: '2026-06-19'
  type: peer-review
  class: A
  notes: 'v6.0.0 regression: brainstorming uses AskUserQuestion instead of conversational
    text.'
  grade: C
- source: https://github.com/obra/superpowers/issues/1690
  evaluator: mbtiongson1
  date: '2026-06-19'
  type: social-signal
  class: A
  notes: Shows brainstorming as part of workflow producing plans in default location.
- source: https://www.youtube.com/watch?v=6YltXh12W-g
  evaluator: unknown
  date: '2026-06-19'
  type: social-signal
  class: A
  notes: 'Larridin podcast: Jesse Vincent explains obra/superpowers methodology covering
    brainstorming, plans, subagents, debugging, and git worktrees. 4,402 views (2026-06-19).'
  views: 4402
  grade: B
- source: https://blog.agentailor.com/posts/top-agent-skills-for-agentic-engineering-2026
  evaluator: unknown
  date: '2026-07-31'
  type: peer-review
  notes: Agentailor peer review recommends brainstorming for pre-code design refinement,
    clarifying questions, and hard approval before implementation.
  reviewers: 1
  sourceStartedAt: '2026-06-19'
  grade: C
timeline:
- timestamp: '2026-06-14T12:32:46Z'
  action: evidence_graded
  contributor: unknown
  details: 'Re-graded evidence from https://github.com/obra/superpowers/blob/main/skills/brainstorming/SKILL.md
    as B (trustNumber: 70.0)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-18T11:27:19Z'
  details: TM None -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T11:07:58Z'
  details: TM 0.0 -> 36.0, grade ungraded -> C (direct edit -- CLI gap)
- timestamp: '2026-06-19T12:48:14Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://github.com/obra/superpowers/issues/1773 (type:
    peer-review)'
- timestamp: '2026-06-19T12:48:31Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://github.com/obra/superpowers/issues/1690 (type:
    social-signal)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T12:53:50Z'
  details: TM 36.0 -> 66.0, grade C -> B (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:19:38Z'
  details: TM 0.0 -> 66.0, grade ungraded -> B (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:26:42Z'
  details: TM 0.0 -> 66.0, grade ungraded -> B (direct edit -- CLI gap)
- timestamp: '2026-06-19T14:25:58Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://www.youtube.com/watch?v=6YltXh12W-g (type:
    social-signal)'
- timestamp: '2026-06-19T14:27:02Z'
  action: evidence_added
  contributor: unknown
  details: Added evidence from https://www.youtube.com/watch?v=6YltXh12W-g
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T14:31:47Z'
  details: TM 66.0 -> 95.15, grade B -> B (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T14:32:18Z'
  details: TM 95.15 -> 95.15, grade B -> B (direct edit -- CLI gap)
- timestamp: '2026-06-20T06:31:34Z'
  action: rank_up
  contributor: mbtiongson1
  details: Level updated from 2★ to 3★ per G7 final rankings calibration.
- timestamp: '2026-07-31T13:21:11Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://blog.agentailor.com/posts/top-agent-skills-for-agentic-engineering-2026
    (type: peer-review)'
- timestamp: '2026-08-29T17:15:55Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 95.15 -> 110.15, grade B -> A (gaia dev calibrate-trust-magnitude;
    Issue #1600)'
- timestamp: '2026-09-02T15:11:41Z'
  action: rank_up
  contributor: unknown
  details: Calibrated level from 3★ to 4★
- timestamp: '2026-11-27T20:44:55Z'
  action: evidence_removed
  contributor: mbtiongson1
  details: 'Removed dead/invalid evidence: https://www.youtube.com/watch?v=6YltXh12W-g'
- timestamp: '2026-11-27T20:45:06Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 110.15 -> 110.15, grade A -> A (gaia dev calibrate-trust-magnitude;
    Issue #1600; event-driven restamp after gaia dev rm-evidence, recomputation only,
    star level unchanged; Issue #1642)'
trustMagnitude: 110.15
overallTrustGrade: A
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
  firstEvidenceAt: '2026-06-19T12:48:14Z'
trustMagnitudeInputHash: f4d3aae18b07e07e3d7955dccb4d7481f6fd499e2de037befa80bc4b7406923d
---

## Overview

Brainstorming by @obra drives a structured collaborative session that surfaces user intent, uncovers unstated requirements, and produces a coherent design spec before any code is written. Rather than leaping to implementation, the agent asks clarifying questions, maps constraints, and iterates on options with the user until the idea is fully formed.

## Origin

First published by @obra in the obra/superpowers skill library. This is the origin implementation for the `brainstorming` skill bucket.
