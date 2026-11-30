---
id: langgenius/frontend-code-review
name: Frontend Code Review
contributor: langgenius
origin: false
genericSkillRef: code-review-pipeline
status: awakened
level: 1★
description: Trigger when the user requests a review of frontend files.
createdAt: '2026-05-31'
updatedAt: '2026-11-24'
links:
  github: https://github.com/langgenius/dify/blob/main/.agents/skills/frontend-code-review/SKILL.md
timeline:
- timestamp: '2026-05-31T02:06:56Z'
  action: add
  contributor: unknown
  details: Added named skill langgenius/frontend-code-review
- action: migrate_trust_magnitude
  timestamp: '2026-06-18T11:27:18Z'
  details: TM None -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:19:38Z'
  details: TM 0.0 -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- action: migrate_trust_magnitude
  timestamp: '2026-06-19T13:26:40Z'
  details: TM 0.0 -> 0.0, grade ungraded -> ungraded (direct edit -- CLI gap)
- timestamp: '2026-06-20T06:31:30Z'
  action: demote
  contributor: mbtiongson1
  details: Level updated from 2★ to 1★ per G7 final rankings calibration.
- timestamp: '2026-11-24T10:28:39Z'
  action: recalibrate_trust_magnitude
  contributor: mbtiongson1
  details: 'TM 0.0 -> 0.0, grade ungraded -> ungraded (gaia dev calibrate-trust-magnitude;
    Issue #1600)'
- timestamp: '2026-11-29T20:44:21Z'
  action: upstream_deprecated
  contributor: mbtiongson1
  previousValue: null
  newValue: null
  details: 'Founder decision #2527 HOLD-048: freeze at the current 1★. The recorded
    frontend code-review skill is absent in current upstream (langgenius/dify at 3358a6858e1220c50809f8bfbf4b85fbd01cb500).
    No equivalent agent skill was found; frontend-testing explicitly excludes frontend
    code-review-only requests. Preserve the historical link and existing evidence;
    do not relabel the other Dify skills.'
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
trustMagnitudeInputHash: 19b2b0358e953a9af5dc11a7d3c17310cb6aa4cb3112e57888bcf515a8226d00
installable: false
---

## Installation

No additional setup required. This skill integrates with Dify's review framework.

### Prerequisites

- Access to frontend source files (`.tsx`, `.ts`, `.js`)
- Reference documentation at `references/code-quality.md`, `references/performance.md`, and `references/business-logic.md`
- A code editor or repository with staged/working changes visible

### How to Use

**Request a frontend code review:**

```
"Review my frontend code"
"Check this .tsx file for issues"
"Review my pending changes"
```

### Review Modes

1. **Pending-change review** — Analyze staged or working-tree files ready for commit
2. **File-targeted review** — Review specific files you name

### What Gets Checked

The agent examines:
- Component/module structure and class names
- React hooks and prop memoization
- Styling consistency and organization
- Cross-referenced against three categories:
  - **Code Quality** — best practices, readability
  - **Performance** — bundle size, rendering efficiency
  - **Business Logic** — requirements compliance

### Output Format

Issues are organized by:
1. **Urgency** (critical, suggestions, nits)
2. **Category** (quality, performance, business logic)
3. **Details** (code snippets and fix suggestions)

Maximum 10 findings per category; excess results summarize as "10+"
