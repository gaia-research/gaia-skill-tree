# P1-RIVE handoff — Rive deliverables R1–R3 (#2483)

**Status: BLOCKED** (two founder steps below). PR #2535 is a draft against `dev/november-2026-cosmetics` and is not merged.

- PR: #2535 https://github.com/gaia-research/gaia-skill-tree/pull/2535
- Branch: `design/skill-tree-redesign-rive`; HEAD is the commit that carries this file (see `git log -1`).
- Receipt: `founder/handovers/2026-11-20-skill-tree-redesign/deliverables/rive/RECEIPT.md`
- Terra: `founder/handovers/2026-11-20-skill-tree-redesign/deliverables/rive/TERRA-R1-run1.md`

## Founder steps
1. **R1 export:** the Rive MCP runtime export writes only the first artboard (`lens-glyph-48`) plus Rive's watermark artboards. `lens-glyph-24`, `lens-glyph-18` and a freshly created probe artboard were all left out, and the export hash did not change. In the Rive desktop app, open file id 2756381 ("Untitled") and use Export → For Runtime, or say whether the account plan limits the export. After that: replace `lens-glyph.riv`, re-render, run a fresh Terra review.
2. **Masters:** `~/.rive/bin/rive update` worked (1.11.0), but `rive whoami` reports `Not logged in`. I did not log in, as instructed. Run `~/.rive/bin/rive login` so the lane can check the Milim master (R2 final verdict) and pull the Lucy master (R3).

## Per deliverable
- **R1:** built and committed (`lens-glyph.riv`, six WebP posters, two WebM recordings, overlay and mono proofs). Overlay ≤ 0.125 px at 48 px (Ygg), 0 px (Arbor). State machine `lens` checked by simulation. Gold and green defaults removed: both colour slots default to neutral black and are bound at runtime. Terra run 1: **FAIL**. Blocking findings: 18 and 24 artboards missing from the export; types and bindings not verifiable from strings alone. Not self-accepted.
- **R2:** local Milim exports (`milim-webp.riv`, `milim-5aea2675a1.riv`) have gaze inputs (`lookX`/`lookY`, `HeadLook`) but no glance one-shot. Nothing drawn. The master check waits on login.
- **R3:** the go was received (CAMPAIGN.md @ fe5fa35e7). Not started: it is sequenced after R1, the master is behind login, and the Lead asked for cost restraint.

## Verification receipt
- Rive MCP: `simulateStateMachine` traces (Entry → ygg_idle → to_arbor 36 f → arbor_idle → to_ygg 36 f → ygg_idle; Entry with isArbor=true → arbor_idle). `validate_structure` valid.
- Runtime render: `@rive-app/canvas-advanced` in Chrome via a local harness (`/tmp/rive-r1/rt`, outside git). Overlay metric with numpy/scipy against Canvas `Path2D` renders of the prototype paths.
- `shasum -a 256` of every deliverable, listed in the receipt. Terra re-hashed all 11 files: all match.
- Terra run 1: `pi --model openai-codex/gpt-6.1-terra --thinking high -p …`, exit 0, verdict FAIL (see file).

## Seats used
- Lead / implementer: Claude Code, `claude-opus-5-5`, medium effort. Built R1, ran the R2 recheck, wrote the handoff.
- Verifier: Terra, `openai-codex/gpt-6.1-terra`, thinking high. One run on R1: FAIL.
- No subagents.
