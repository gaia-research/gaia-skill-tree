---
id: firecrawl/firecrawl-skills
name: Firecrawl Skills
contributor: firecrawl
origin: true
genericSkillRef: firecrawl
status: named
title: The Web Infuser
catalogRef: firecrawl-firecrawl
level: 3★
description: 'Suite of Firecrawl skills for web scraping, search, browser interaction,
  environment setup, and research. Install all skills: `npx -y firecrawl-cli@latest
  init --all --browser`'
links:
  docs: https://docs.firecrawl.dev/sdks/cli
tags:
- web-scrape
- search
- extraction
- crawler
createdAt: '2026-05-17'
updatedAt: '2026-12-02'
timeline:
- timestamp: '2026-06-02T23:33:01Z'
  action: demote
  contributor: unknown
  details: Origin status removed. Transferred to garrytan/scrape.
- timestamp: '2026-06-10T05:38:16Z'
  action: evidence_added
  contributor: unknown
  details: Added B evidence from https://github.com/firecrawl/firecrawl
- timestamp: '2026-06-14T12:32:18Z'
  action: evidence_graded
  contributor: unknown
  details: 'Re-graded evidence from https://github.com/firecrawl/firecrawl as B (trustNumber:
    70.0)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-18T11:27:14Z'
  details: TM None -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T10:36:26Z'
  details: TM 0.0 -> 36.0, grade ungraded -> C (direct edit -- CLI gap)
- timestamp: '2026-06-19T10:40:05Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://github.com/firecrawl/firecrawl (type: benchmark-result)'
- timestamp: '2026-06-19T10:42:24Z'
  action: evidence_added
  contributor: unknown
  details: 'Added evidence from https://www.youtube.com/watch?v=kY0hN5-xK8U (type:
    social-signal)'
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T10:52:24Z'
  details: TM 36.0 -> 36.0, grade C -> C (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:19:37Z'
  details: TM 0.0 -> 36.0, grade ungraded -> C (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:26:36Z'
  details: TM 0.0 -> 36.0, grade ungraded -> C (direct edit -- CLI gap)
- timestamp: '2026-07-13T06:22:34Z'
  action: suite_ref_set
  contributor: unknown
  details: Set suiteRef=firecrawl/firecrawl, genericSkillRef=firecrawl via `gaia dev
    fuse`.
- timestamp: '2026-07-13T06:22:37Z'
  action: note
  contributor: unknown
  details: Updated GitHub link to https://github.com/firecrawl/firecrawl/blob/main/README.md
- timestamp: '2026-07-13T06:22:38Z'
  action: rank_up
  contributor: unknown
  details: Calibrated level from 2★ to 4★
- timestamp: '2026-07-13T06:24:28Z'
  action: suite_ref_set
  contributor: unknown
  details: Set suiteRef=firecrawl/firecrawl, genericSkillRef=firecrawl via `gaia dev
    fuse`.
- action: migrate_trust_magnitude
  timestamp: '2026-07-13T11:46:14Z'
  details: TM 36.0 -> 223.52, grade C -> A (direct edit -- CLI gap)
- timestamp: '2026-07-20T18:17:10Z'
  action: type_change
  contributor: mbtiongson1
  details: 'Generic parent ''firecrawl'' type: extra/ultimate → fusion (Yggdrasil
    II taxonomy migration #997)'
  metaEpoch: yggdrasil-ii
  migrationBatch: yggdrasil-ii@2026-07-20
- timestamp: '2026-08-29T17:15:45Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 223.52 -> 286.0, grade A -> A (gaia dev calibrate-trust-magnitude;
    Issue #1600)'
- timestamp: '2026-09-09T20:31:03Z'
  action: demote
  contributor: mbtiongson1
  details: Calibrated level from 4★ to 3★
- timestamp: '2026-09-11T16:35:18Z'
  action: upstream_synced
  contributor: github-actions[bot]
  previousValue: null
  newValue: v2.11.0
  details: first-run baseline
- timestamp: '2026-10-24T04:37:55Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 70.69 -> 72.86, grade B -> B (gaia dev calibrate-trust-magnitude; Issue
    #1600)'
- timestamp: '2026-11-27T20:47:56Z'
  action: evidence_removed
  contributor: mbtiongson1
  details: 'Removed dead/invalid evidence: https://github.com/firecrawl/firecrawl'
- timestamp: '2026-11-27T20:48:07Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 72.86 -> 72.86, grade B -> B (gaia dev calibrate-trust-magnitude; Issue
    #1600; event-driven restamp after gaia dev rm-evidence, recomputation only, star
    level unchanged; Issue #1642)'
- timestamp: '2026-12-02T03:22:55Z'
  action: upstream_deprecated
  contributor: mbtiongson1
  details: 'Component firecrawl/firecrawl-build-onboarding permanently removed (not
    frozen) from this suite: migrated to unranked support piece ''firecrawl-build-onboarding''.
    Founder ruling 2026-12-01 HOLD-047 option A (support skills are unranked) + founder
    ruling 2026-12-02 support candidates'
- timestamp: '2026-12-02T03:22:58Z'
  action: note
  contributor: mbtiongson1
  details: Support piece 'firecrawl-build-onboarding' attached (unranked; formerly
    named skill firecrawl/firecrawl-build-onboarding, last rank 2★). Founder ruling
    2026-12-01 HOLD-047 option A (support skills are unranked) + founder ruling 2026-12-02
    support candidates
- timestamp: '2026-12-02T05:29:27Z'
  action: note
  contributor: mbtiongson1
  details: Cleared GitHub link.
evidence:
- class: B
  source: https://github.com/firecrawl/firecrawl
  evaluator: mbtiongson1
  date: '2026-06-10'
  notes: 'Origin repository — open-source web search/scrape/crawl API for LLM agents;
    reproducible public implementation with documented usage. (backfilled — class-to-type
    migration) (CLI gap: commits+contributors not writable via gaia dev evidence)'
  type: repo
  commits: 5679
  contributors: 150
  trustNumber: 70.0
  grade: B
- type: github-stars-own
  updatedAt: '2026-10-01'
  source: https://github.com/firecrawl/skills/stargazers
  stars: 113
  skillCountInRepo: 6
  grade: B
  evaluator: mbtiongson1
  date: '2026-07-13'
trustMagnitude: 72.86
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
  firstEvidenceAt: '2026-06-10T05:38:16Z'
trustMagnitudeInputHash: 934c14b135d9169f0c6fe060e1e0bcdefda3e80220a5b07f4fe270f25223ed5e
suiteComponents:
- firecrawl/firecrawl-build-interact
- firecrawl/firecrawl-build-scrape
- firecrawl/firecrawl-build-search
- firecrawl/firecrawl-research-index
upstream:
  mode: components
  releasedAt: '2026-06-19T15:09:30Z'
  repo: firecrawl/firecrawl
  sourceUrl: https://github.com/firecrawl/firecrawl/releases/tag/v2.11.0
  syncedAt: '2026-09-11T16:35:18Z'
  version: v2.11.0
---
## Overview

Firecrawl is an API to search, scrape, and interact with the web for AI. It converts websites into LLM-ready markdown or structured data.

## Origin

Developed by the Firecrawl team as a foundational tool for agentic web interaction.
