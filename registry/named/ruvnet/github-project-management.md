---
id: ruvnet/github-project-management
name: GitHub Project Management
contributor: ruvnet
origin: false
role: variant
genericSkillRef: project-management
status: named
title: The Backlog Warden
catalogRef: ruvnet-github-project-management
level: 1★
description: Manages GitHub Projects boards, milestones, issue tracking, and sprint
  planning through automated workflow integration.
links:
  github: https://github.com/ruvnet/ruflo/blob/main/.claude/skills/github-project-management/SKILL.md
tags:
- github
- project-management
- issues
- milestones
- sprints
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
- timestamp: '2026-06-20T06:31:36Z'
  action: demote
  contributor: mbtiongson1
  details: Level updated from 2★ to 1★ per G7 final rankings calibration.
- timestamp: '2026-08-29T17:15:58Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 0.0 -> 0.0, grade ungraded -> ungraded (gaia dev calibrate-trust-magnitude;
    Issue #1600)'
- timestamp: '2026-09-04T18:43:51Z'
  action: recalibrate_trust_magnitude
  contributor: unknown
  details: 'TM 0.0 -> 0.0, grade ungraded -> ungraded (gaia dev calibrate-trust-magnitude;
    Issue #1600)'
- timestamp: '2026-12-22T02:40:38Z'
  action: note
  contributor: unknown
  details: Updated GitHub link to https://github.com/ruvnet/ruflo/blob/main/.claude/skills/github-project-management/SKILL.md
trustMagnitudeInputHash: 44e5fb454935c09198f7bb06aeeb6737e0a374bdec8c7c347741a8bc956914a7
suiteRef: ruvnet/ruflo
---

## Overview

GitHub Project Management automates GitHub Projects board operations including issue creation from templates, milestone tracking, sprint board management, and label-based workflow automation. It integrates with GitHub Actions for automated issue triage and status updates.

## Key Capabilities

- **GitHub Projects board automation**: automated card creation, movement, and status tracking
- **Milestone tracking**: progress monitoring and deadline management across milestones
- **Issue templating**: structured issue creation from reusable templates
- **Label-based triage**: automated issue classification and routing via label workflows

## Origin

Published by @ruvnet as a variant implementation for the `project-management` skill bucket.

Sourced from the Ruflo platform (ruvnet/ruflo, 34k+ stars).
