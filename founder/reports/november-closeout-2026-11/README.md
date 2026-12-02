# November 2026 Closeout — proof of work

Campaign record: [`founder/handovers/2026-11-november-closeout/CAMPAIGN.md`](../../handovers/2026-11-november-closeout/CAMPAIGN.md). Umbrella: [#2527](https://github.com/gaia-research/gaia-skill-tree/issues/2527).

**Status: PROVISIONAL.** Timezone UTC. The month cutoff was 2026-11-30T23:59:59Z. The founder extended it on 2026-12-01 ("Cutoff extended just so we can post cleanly"). The `final` seal runs once, on the final integration tip, with a late `--cutoff` recorded at that time (CAMPAIGN.md, "Founder ruling 2026-12-01 ~12:30 PST — cutoff extended").

## Layout

| Path | Holds |
|---|---|
| `phase-1-website/` | Browser evidence (1440/390, both worlds), preview URL, independent review receipts |
| `meta/` | Phase II: holds, rank dossiers, badge drift, Origin delta, conductor ledger/report/checkpoint, rendered verification |
| `meta/inputs/` | Conductor inputs: October baseline, November inputs, reconciliation and verification records |
| `meta/founder-decisions-2026-11-30-dispositions.json` | Each DEF-1..6 and HOLD-001..086 item: the founder ruling, cut verbatim, and its disposition (merge PR/SHA, no-op, or the gate that holds it) |
| `meta/dossiers/` | Case dossiers from the Phase II research (`P2-META-handoff.md`, `p2-meta-*`) and the 1 December founder packet (`dec01-packet/`) |
| `meta/support-unranked/` | Support-skill (option A) plan and records |
| `preflight-2026-11-26.md` | Roster and provider preflight |

## Distinctions this report keeps

Finding → proposal → approval → applied change → published change. Each item is labelled with the furthest stage it actually reached.

## Phase II founder decisions (30 November packet and later rulings)

Counts come from `meta/founder-decisions-2026-11-30-dispositions.json` at integration `cf493d06f`. All 92 items are traced in local git or the record. No item is `unresolved`.

| Disposition | Count | Items |
|---|---|---|
| executed (merge SHA on `dev/november-2026-meta`) | 51 | DEF-1, DEF-4, DEF-6; HOLD-001, 002, 004, 005, 006, 009–020, 022, 023, 027–030, 032–034, 037, 047–054, 056, 057, 059–065, 079, 082, 085, 086 |
| no-op (no write needed: retain, keep, withdrawn, or dossier only) | 20 | DEF-2, DEF-5; HOLD-003, 007, 008, 021, 024, 025, 026, 031, 035, 036, 038, 040, 041, 043, 044, 046, 058, 067 |
| founder-gated (stays held) | 20 | DEF-3 (learnings phase, `GAIA_JEV_ENABLED`); HOLD-039, 042, 045, 069–077 (L4 review); HOLD-066 (next L4 page); HOLD-068 (own founder document); HOLD-078, 080, 081 (Steward/security custody); HOLD-083 (#1996 close); HOLD-084 (timeline proposal) |
| approved, not yet executed | 1 | HOLD-055: the `cli/` half landed (#2596); the `review/meta/` data step (`update-named --installable false --docs-link <pinned Space SKILL.md>`) has not |

DEF-6 has no PR. It was a local git configuration change, seen as the current state on 2026-12-02.

## Phase I founder decisions (26 November)

| ID | Decision | Answer |
|---|---|---|
| FD-N1 | Who produces A1–A5? | Answered 2026-11-26: the art already existed (gaia-research #338); image generation goes to Pi or AGY |
| FD-N2 | Who produces R1–R3? | Answered 2026-11-26: Rive is Opus-only and on hold; slots keep their approved fallbacks |
| FD-N3 | Who stamps? | Answered 2026-11-26: "The dev preview is the stamp." |
| FD-N4 | LR-1 wiring reading | Answered 2026-11-26: LR-1 confirmed |

Verbatim answers are in CAMPAIGN.md, "Founder rulings (verbatim)", entries of 2026-11-26.
