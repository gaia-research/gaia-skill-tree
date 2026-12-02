---
id: browser-use/browser-harness
name: Browser Harness
contributor: browser-use
origin: true
genericSkillRef: browser-control
status: named
title: The Dom Whispering
level: 4★
description: Self-healing harness for direct browser control via CDP, enabling agents
  to write custom helpers at runtime.
links:
  github: https://github.com/browser-use/browser-harness/blob/main/SKILL.md
tags:
- browser
- cdp
- automation
createdAt: '2026-05-14'
updatedAt: '2026-11-28'
evidence:
- class: B
  source: https://github.com/browser-use/browser-harness
  evaluator: gemini-cli
  date: '2026-05-14'
  notes: 'Browser Harness -- self-healing harness connecting LLMs to browser via CDP.
    (backfilled — class-to-type migration) (CLI gap: commits+contributors not writable
    via gaia dev evidence)'
  type: repo
  commits: 400
  contributors: 59
  trustNumber: 70.0
  grade: B
- source: https://www.youtube.com/watch?v=XQn6yGq6oN8
  evaluator: mbtiongson1
  date: '2026-06-19'
  type: social-signal
  class: A
  notes: 'Codex Developer YouTube: demo of browser-use CDP library for AI agent browser
    automation. Third-party developer showcase (view count est. 50K+).'
  trustNumber: 80.0
  grade: B
  views: 50000
- source: https://scored.tools/blog/browser-harness-review-2026/
  evaluator: mbtiongson1
  date: '2026-10-30'
  type: peer-review
  notes: 'Independent written review (scored.tools, 2026-05-31, ~1,300 words): assesses
    the self-healing CDP loop, direct CDP integration, deployment modes, pricing and
    fit; verdict ''core idea is good, implementation genuinely lean, project too young
    to bet a production pipeline on''. Replaces the mislabelled repo-URL peer-review
    row (a repository URL is not a peer review; repo metrics stay in the repo-own
    row). Founder ruling 2026-10-30 (r4-peer-review-rows).'
  reviewers: 1
  sourceStartedAt: '2026-05-31'
  grade: C
- source: https://www.tensorlake.ai/blog/browser-harness-cdp-self-healing
  evaluator: mbtiongson1
  date: '2026-10-30'
  type: peer-review
  notes: 'Independent critical analysis (Tensorlake blog, published 2026-05-01): examines
    the self-healing CDP design and contrasts the team-reported 97% Online-Mind2Web
    score with the HAL Princeton leaderboard figure (about 40% for Browser-Use). Counted
    as one reviewer. Founder ruling 2026-10-30 (r4-peer-review-rows).'
  reviewers: 1
  sourceStartedAt: '2026-05-01'
  grade: C
timeline:
- timestamp: '2026-06-02T23:32:59Z'
  action: demote
  contributor: unknown
  details: Origin status removed. Transferred to garrytan/browse.
- timestamp: '2026-06-14T12:32:17Z'
  action: evidence_graded
  contributor: unknown
  details: 'Re-graded evidence from https://github.com/browser-use/browser-harness
    as B (trustNumber: 70.0)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-18T11:27:14Z'
  details: TM None -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T10:36:26Z'
  details: TM 0.0 -> 36.0, grade ungraded -> C (direct edit -- CLI gap)
- timestamp: '2026-06-19T10:39:17Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://browser-use.com/posts/online-mind2web-benchmark
    (type: benchmark-result)'
- timestamp: '2026-06-19T10:41:47Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://www.youtube.com/watch?v=XQn6yGq6oN8 (type:
    social-signal)'
- timestamp: '2026-06-19T10:47:25Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://github.com/browser-use/browser-harness (type:
    peer-review)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T10:52:24Z'
  details: TM 36.0 -> 36.0, grade C -> C (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:19:37Z'
  details: TM 0.0 -> 36.0, grade ungraded -> C (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:26:36Z'
  details: TM 0.0 -> 36.0, grade ungraded -> C (direct edit -- CLI gap)
- timestamp: '2026-06-19T17:01:43Z'
  action: evidence_graded
  contributor: unknown
  details: 'Re-graded evidence from https://browser-use.com/posts/online-mind2web-benchmark
    as A (trustNumber: 85.0)'
- timestamp: '2026-06-19T17:01:44Z'
  action: evidence_graded
  contributor: unknown
  details: 'Re-graded evidence from https://www.youtube.com/watch?v=XQn6yGq6oN8 as
    A (trustNumber: 80.0)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T17:13:00Z'
  details: TM 36.0 -> 73.59, grade C -> B (direct edit -- CLI gap)
- timestamp: '2026-06-20T06:31:20Z'
  action: rank_up
  contributor: mbtiongson1
  details: Level updated from 2★ to 3★ per G7 final rankings calibration.
- timestamp: '2026-07-16T08:36:42Z'
  action: type_change
  contributor: mbtiongson1
  details: 'Generic parent ''browser-control'' type: basic (unchanged; Yggdrasil II
    taxonomy migration #997)'
  metaEpoch: yggdrasil-ii
  migrationBatch: yggdrasil-ii@2026-07-16
- timestamp: '2026-07-16T08:36:42Z'
  action: demote
  contributor: mbtiongson1
  previousValue: 4★
  newValue: 3★
  details: 'Yggdrasil II recalibration: 4★ unique-branch gate failed (unique-branch
    origin=True TM=73.6 (< 100.0)) — demoted to 3★ Evolved'
  metaEpoch: yggdrasil-ii
  migrationBatch: yggdrasil-ii@2026-07-16
- timestamp: '2026-08-29T17:15:43Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 73.59 -> 73.59, grade B -> B (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-10-30T13:13:56Z'
  action: evidence_removed
  contributor: mbtiongson1
  details: 'Removed dead/invalid evidence: https://github.com/browser-use/browser-harness'
- timestamp: '2026-10-30T13:13:57Z'
  action: evidence_added
  contributor: mbtiongson1
  details: 'Added evidence from https://scored.tools/blog/browser-harness-review-2026/
    (type: peer-review)'
- timestamp: '2026-10-30T13:13:58Z'
  action: evidence_added
  contributor: mbtiongson1
  details: 'Added evidence from https://www.tensorlake.ai/blog/browser-harness-cdp-self-healing
    (type: peer-review)'
- timestamp: '2026-11-02T21:14:22Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 73.59 -> 118.59, grade B -> A (gaia dev calibrate-trust-magnitude;
    Issue #1600)'
- timestamp: '2026-11-24T10:30:10Z'
  action: rank_up
  contributor: mbtiongson1
  details: Calibrated level from 3★ to 4★
- timestamp: '2026-11-27T20:48:22Z'
  action: evidence_removed
  contributor: mbtiongson1
  details: 'Removed dead/invalid evidence: https://browser-use.com/posts/online-mind2web-benchmark'
- timestamp: '2026-11-27T20:48:34Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 118.59 -> 118.59, grade A -> A (gaia dev calibrate-trust-magnitude;
    Issue #1600; event-driven restamp after gaia dev rm-evidence, recomputation only,
    star level unchanged; Issue #1642)'
trustMagnitude: 118.59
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
  firstEvidenceAt: '2026-06-19T10:39:17Z'
trustMagnitudeInputHash: a9054d992ea6b9300583f2a8c186052c48b222265521fc3b95974ee371c7c156
provisional: true
---

## Overview

Browser Harness provides a low-level, resilient interface for web interaction. Unlike standard automation tools, it focuses on self-healing and runtime extensibility, allowing AI agents to dynamically adapt to UI changes by generating and executing their own browser scripts via the Chrome DevTools Protocol.
