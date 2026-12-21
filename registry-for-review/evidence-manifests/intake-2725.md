# Evidence Manifest — Intake #2725

Status: human evidence-approved. This manifest is the single-PR handoff for the batch. Add only verified Stage-1 and Phase-0 sources here before CLI ingestion.

## Verified evidence rows (one-shot run oneshot-009d5d56b4bc, grant comment 7873985902)

Collected 2026-12-19; upstream HEADs pinned and re-verified at ingest. Host-repository rows only; no component-specific or synthetic rows. The four fahniazz skills carry identical host rows (same-source dedup within type per skill; no divisor).

| Skill | github-stars-own | repo-own (commits / human contributors) | Pinned SHA |
|---|---|---|---|
| mankidev/antialgorithm | 1890 | 94 / 7 | c40b60225b07eae3b720c716f393820caae36bd6 |
| scrolltide/scrolltide-ai-studio | 1642 | 4 / 1 | c8f31ea93ee21ffc1531f7acdcc9a76d9775f062 |
| aaryan1524/visualize | 2332 | 259 / 1 | b4811cfd3c1b7ebb3907979a22be6879c86052d2 |
| fahniazz/{cartoon-3d-short,minecraft-shorts,minecraft-story,captions} | 935 | 58 / 8 | e744eb1d06f87517d308531440c524c904ce0b24 |
| danielwh2/sprite-stacking | 2882 | 52 / 1 | d375859b6950fd9b33c91dbf69a991bbf1e4a784 |

Licence note (scrolltide): SKILL.md, patterns, scripts MIT; library/*.md builds and downloaded assets all-rights-reserved. Only the MIT SKILL.md is linked.

## Deferred from this landing
`fahniazz/cartoon-3d-short`, `fahniazz/minecraft-shorts`, `fahniazz/minecraft-story` (locked → `video-composition`) were ingested and appraised (TM 104.98, grade A) but removed from the landing (`gaia dev rm`) because the required Calibration Drift Gate demands 4★ while the Unique-branch Origin gate (Origin: heygen-com/hyperframes) forbids it. Tracking: #2730. Mapping decision unchanged; they re-enter once the gate conflict is fixed.
