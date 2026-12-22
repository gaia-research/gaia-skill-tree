---
title: "Gaia Holiday Steward Marathon — Operation Pristine Gaia"
author: "Gaia Research"
summary: "December in pictures: ten new skills, four new capabilities, and two newcomers that took over the top spot."
abstract: |
  Gaia is a public tree of skills for AI agents, ranked by how much proof stands behind each one. Since the last report on 2 December, ten skills joined, four new capabilities opened, and two newcomers took over the top spot for their kind of work. A day of repairs on 22 December changed no star, no score and no top spot.
label: "Meta Report"
---

## Abstract

{{include: 2026-12-HOLIDAY-STEWARD-MARATHON/style.frag}}

## The tree today

{{include: 2026-12-HOLIDAY-STEWARD-MARATHON/map.frag}}

## New since the last report

{{include: 2026-12-HOLIDAY-STEWARD-MARATHON/newcomers.frag}}

{{include: 2026-12-HOLIDAY-STEWARD-MARATHON/capabilities.frag}}

## Who took the lead

{{include: 2026-12-HOLIDAY-STEWARD-MARATHON/origin.frag}}

{{include: 2026-12-HOLIDAY-STEWARD-MARATHON/score.frag}}

## The meta right now

{{include: 2026-12-HOLIDAY-STEWARD-MARATHON/leaders.frag}}

{{include: 2026-12-HOLIDAY-STEWARD-MARATHON/stars.frag}}

## The repair day

{{include: 2026-12-HOLIDAY-STEWARD-MARATHON/upkeep.frag}}

## What to watch

- **Do you use ruvnet skills?** `gaia skills install` currently gives you ruflo's main skill instead of the one you asked for, in 40 cases. A fix for 37 of them is ready and waits for approval ([#2761](https://github.com/gaia-research/gaia-skill-tree/pull/2761)). `dual-collect`, `dual-coordinate` and `dual-spawn` still need a decision.
- **Release 10.1.0** brings the new skills to the command-line tool. It is proposed and waits for approval ([#2764](https://github.com/gaia-research/gaia-skill-tree/pull/2764)).
- **Do you know a skill that belongs here?** [Propose it](https://gaiaskilltree.com/en/contributing.html).

{{include: 2026-12-HOLIDAY-STEWARD-MARATHON/script.frag}}

## References

[1] Registry data on 22 December 2026 (`fec5f8043`), compared with 2 December (`0f9042949`). The new skills came in through the normal review, not through the repair day.
[2] [Operations record](https://github.com/gaia-research/gaia-skill-tree/blob/main/founder/reports/steward-marathon-2026-12-22/OPERATIONS.md): every finding and repair of 22 December, and how the numbers were counted.
[3] [Rules for repairs without waiting](https://github.com/gaia-research/gaia-skill-tree/blob/main/docs/adr/0001-steward-one-shot.md).
[4] [The script that draws these figures](https://github.com/gaia-research/gaia-skill-tree/blob/main/founder/reports/steward-marathon-2026-12-22/build_report_figures.py).
