---
id: timini/verify
name: Verify
contributor: timini
origin: false
genericSkillRef: mutation-based-test-adequacy
status: named
level: 1★
description: 'Proves that a code change in a Python/pytest project is actually checked
  by its tests: defines the check before coding, runs every mutant of the changed
  lines in a disposable copy, writes tests until they catch the mutants, and hands
  back replayable evidence instead of a diff to read.'
createdAt: '2026-12-21'
updatedAt: '2026-12-21'
title: Verify
links:
  github: https://github.com/timini/agentic-verification/blob/main/plugin/skills/verify/SKILL.md
timeline:
- timestamp: '2026-12-21T09:10:22Z'
  action: add
  contributor: mbtiongson1
  details: Added named skill timini/verify
- timestamp: '2026-12-21T09:10:33Z'
  action: evidence_added
  contributor: mbtiongson1
  details: 'Added evidence from https://github.com/timini/agentic-verification (type:
    github-stars-own)'
- timestamp: '2026-12-21T09:10:46Z'
  action: evidence_added
  contributor: mbtiongson1
  details: 'Added evidence from https://github.com/timini/agentic-verification (type:
    repo-own)'
- timestamp: '2026-12-21T09:21:13Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM (none) -> 1.29, grade (none) -> ungraded (gaia dev calibrate-trust-magnitude;
    Issue #1600)'
evidence:
- source: https://github.com/timini/agentic-verification
  evaluator: mbtiongson1
  date: '2026-12-21'
  type: github-stars-own
  notes: 0 stars verified 2026-12-21 via GitHub REST repos/{owner}/{repo} (Composio
    GitHub connector), re-measured by an independent auditor. Host repository created
    2026-10-15; it holds two skills (verify, audit).
  stars: 0
  sourceStartedAt: '2026-10-15'
- source: https://github.com/timini/agentic-verification
  evaluator: mbtiongson1
  date: '2026-12-21'
  type: repo-own
  notes: 'Full git history at pinned commit 4efc8b9f2a976d7a05c2515b41588ba20aca9f5f:
    commits=29; contributors=1 (timini). Last push 2026-10-16. Host repository evidence,
    not component-specific. README study results are first-party and not counted.'
  commits: 29
  contributors: 1
  sourceStartedAt: '2026-10-15'
verification:
  firstEvidenceAt: '2026-12-21T09:10:32Z'
trustMagnitude: 1.29
overallTrustGrade: ungraded
trustMagnitudeInputHash: 3d6db6bf05dd1b2ff81c190635f675b344e6b8d412694b26a88fbc69b40ae3a1
---

## Installation
Add installation instructions here.
