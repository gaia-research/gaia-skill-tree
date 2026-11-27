---
id: obra/subagent-driven-development
name: Subagent-Driven Development
contributor: obra
origin: true
genericSkillRef: subagent-driven-development
status: named
title: The Swarm Architect
level: 4★
description: Executes plans by dispatching a fresh subagent per task with a two-stage
  review (spec compliance then code quality), keeping the orchestrator context clean
  throughout.
links:
  github: https://github.com/obra/superpowers/blob/main/skills/subagent-driven-development/SKILL.md
tags:
- subagent
- orchestration
- plan-execution
- two-stage-review
- multi-agent
createdAt: '2026-05-18'
updatedAt: '2026-11-28'
suiteRef: obra/superpowers
evidence:
- class: B
  source: https://github.com/obra/superpowers/blob/main/skills/subagent-driven-development/SKILL.md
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
- source: https://github.com/obra/superpowers/issues/1809
  evaluator: mbtiongson1
  date: '2026-06-19'
  type: peer-review
  class: A
  notes: 'Fixes #1799 by adding -C DIR flag to review-package script to allow better
    harness allowlisting.'
  grade: C
- source: https://github.com/obra/superpowers/issues/1804
  evaluator: mbtiongson1
  date: '2026-06-19'
  type: peer-review
  class: A
  notes: 'SDD: treatment arm 3/3 correct, control arm 0/3.'
  grade: C
- source: https://github.com/obra/superpowers/issues/1799
  evaluator: mbtiongson1
  date: '2026-06-19'
  type: peer-review
  class: A
  notes: SDD review-package friction with worktree workflows, resolved by -C DIR flag.
- source: https://github.com/obra/superpowers/issues/1772
  evaluator: mbtiongson1
  date: '2026-06-19'
  type: peer-review
  class: A
  notes: Fixes task-brief path collision in SDD; repeated runs overwrite previous
    briefs.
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
  notes: Agentailor peer review recommends subagent-driven-development for per-task
    isolation with spec-compliance and code-quality review.
  reviewers: 1
  sourceStartedAt: '2026-06-19'
  grade: C
timeline:
- timestamp: '2026-06-14T12:32:48Z'
  action: evidence_graded
  contributor: unknown
  details: 'Re-graded evidence from https://github.com/obra/superpowers/blob/main/skills/subagent-driven-development/SKILL.md
    as B (trustNumber: 70.0)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-18T11:27:19Z'
  details: TM None -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T11:07:58Z'
  details: TM 0.0 -> 36.0, grade ungraded -> C (direct edit -- CLI gap)
- timestamp: '2026-06-19T12:41:59Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://github.com/obra/superpowers/issues/1809 (type:
    peer-review)'
- timestamp: '2026-06-19T12:42:16Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://github.com/obra/superpowers/issues/1804 (type:
    peer-review)'
- timestamp: '2026-06-19T12:42:32Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://github.com/obra/superpowers/issues/1799 (type:
    peer-review)'
- timestamp: '2026-06-19T12:42:48Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://github.com/obra/superpowers/issues/1772 (type:
    peer-review)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T12:53:50Z'
  details: TM 36.0 -> 88.5, grade C -> B (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:19:38Z'
  details: TM 0.0 -> 88.5, grade ungraded -> B (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:26:43Z'
  details: TM 0.0 -> 88.5, grade ungraded -> B (direct edit -- CLI gap)
- timestamp: '2026-06-19T14:25:53Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://www.youtube.com/watch?v=6YltXh12W-g (type:
    social-signal)'
- timestamp: '2026-06-19T14:26:11Z'
  action: evidence_added
  contributor: unknown
  details: Added evidence from https://www.youtube.com/watch?v=6YltXh12W-g
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T14:31:47Z'
  details: TM 88.5 -> 117.65, grade B -> A (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T14:32:19Z'
  details: TM 117.65 -> 117.65, grade A -> A (direct edit -- CLI gap)
- timestamp: '2026-07-16T08:36:44Z'
  action: type_change
  contributor: mbtiongson1
  details: 'Generic parent ''subagent-driven-development'' type: extra/ultimate →
    fusion (Yggdrasil II taxonomy migration #997)'
  metaEpoch: yggdrasil-ii
  migrationBatch: yggdrasil-ii@2026-07-16
- timestamp: '2026-07-20T18:16:45Z'
  action: type_change
  contributor: mbtiongson1
  details: 'Generic parent ''subagent-driven-development'' type: extra/ultimate →
    fusion (Yggdrasil II taxonomy migration #997)'
  metaEpoch: yggdrasil-ii
  migrationBatch: yggdrasil-ii@2026-07-20
- timestamp: '2026-07-31T13:21:13Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://blog.agentailor.com/posts/top-agent-skills-for-agentic-engineering-2026
    (type: peer-review)'
- timestamp: '2026-08-29T17:15:56Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 117.65 -> 117.65, grade A -> A (gaia dev calibrate-trust-magnitude;
    Issue #1600)'
- timestamp: '2026-11-27T20:45:46Z'
  action: evidence_removed
  contributor: mbtiongson1
  details: 'Removed dead/invalid evidence: https://www.youtube.com/watch?v=6YltXh12W-g'
- timestamp: '2026-11-27T20:45:58Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 117.65 -> 117.65, grade A -> A (gaia dev calibrate-trust-magnitude;
    Issue #1600; event-driven restamp after gaia dev rm-evidence, recomputation only,
    star level unchanged; Issue #1642)'
trustMagnitude: 117.65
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
  firstEvidenceAt: '2026-06-19T12:41:58Z'
trustMagnitudeInputHash: 37546e933a79b89b5b7ed1179afcfe6c20e14f0224be37e14d1e18ed58e5afb3
---

## Overview

Subagent-Driven Development by @obra is the high-autonomy execution pattern: rather than carrying out plan tasks itself and accumulating context debt, the orchestrating agent spawns a dedicated subagent for every task. Each subagent gets a clean context window, executes its task, and returns results. A two-stage review then checks spec compliance first and code quality second before the result is accepted. This architecture allows multi-step projects to run at scale without the orchestrator's reasoning degrading.

## Origin

First published by @obra in the obra/superpowers skill library. This is the origin implementation for the `subagent-driven-development` skill bucket.
