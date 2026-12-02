---
id: gooseworks/browser-automation-notte
name: Browser Automation Notte
contributor: gooseworks
origin: false
genericSkillRef: browser-automation
status: named
title: The Digital Navigator
catalogRef: gooseworks-notte-browser
level: 1★
description: AI-first browser automation using the Notte Browser API to control browser
  sessions, scrape pages, fill forms, take screenshots, and run autonomous web agents
  with managed credential handling.
links:
  github: https://github.com/gooseworks-ai/goose-skills/blob/main/skills/research-tools/capabilities/browser-automation-notte/SKILL.md
tags:
- browser
- automation
- web-agent
- scraping
- notte
createdAt: '2026-04-30'
updatedAt: '2026-10-30'
timeline:
- timestamp: '2026-06-02T23:48:17Z'
  action: demote
  contributor: unknown
  details: Calibrated level from 3★ to 1★
- action: migrate_trust_magnitude
  timestamp: '2026-06-18T11:27:17Z'
  details: TM None -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:19:38Z'
  details: TM 0.0 -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:26:40Z'
  details: TM 0.0 -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- timestamp: '2026-08-29T17:15:48Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 0.0 -> 0.0, grade ungraded -> ungraded (gaia dev calibrate-trust-magnitude;
    Issue #1600)'
- timestamp: '2026-10-08T20:42:29Z'
  action: rename
  contributor: unknown
  details: Renamed named skill from gooseworks/notte-browser to gooseworks/browser-automation-notte
- timestamp: '2026-10-08T20:42:34Z'
  action: note
  contributor: unknown
  details: Updated GitHub link to https://github.com/gooseworks-ai/goose-skills/blob/main/skills/research-tools/capabilities/browser-automation-notte/SKILL.md
- timestamp: '2026-10-30T04:58:33Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 0.0 -> 0.0, grade ungraded -> ungraded (gaia dev calibrate-trust-magnitude;
    Issue #1600)'
- timestamp: '2026-11-30T01:12:32Z'
  action: upstream_deprecated
  contributor: mbtiongson1
  previousValue: null
  newValue: null
  details: 'Founder #2527 HOLD-054 and 09:06 Lead ruling: the Gooseworks skill is
    absent from gooseworks-ai/goose-skills@885edb542d6e4e526d4a9ad2844a3771be248810.
    The first-party nottelabs/notte-skills browser skill (4c0fa658cf86d8907f9bf82ba631b93729e69cca)
    is a separate candidate, not a proven successor; no relink, attribution transfer,
    or intake. Preserve the historical Named 1-star record.'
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
trustMagnitudeInputHash: 2a4de103a125897d09e882caed4ab8453d4a50dfb4d498fe342adccaccbb7ae7
installable: false
---

## Overview

Notte Browser is an AI-first browser automation skill that wraps the Notte Browser API. It manages authenticated browser sessions, navigates pages, extracts structured data, fills forms, and captures screenshots. Unlike raw Playwright scripting, it exposes a high-level agentic interface suited for autonomous task execution in web environments.

## Key Capabilities

- **Session management**: create, monitor, and terminate browser sessions via REST API
- **Page interaction**: click, type, scroll, and fill forms with element targeting
- **Content extraction**: scrape structured data and take screenshots
- **Autonomous agents**: run AI agent tasks inside managed browser contexts

## Setup

Requires `~/.gooseworks/credentials.json` with an API key from `npx gooseworks login`.

## Origin

First published by @gooseworks as part of the goose-skills GTM toolkit. This is the origin implementation for the `browser-automation` skill bucket.

Sourced from the SkillsMP marketplace entry for `browser-automation-notte` (goose-skills, 625 stars).
