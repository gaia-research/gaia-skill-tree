# P2-META update 3: execute the founder's 2026-11-30 decisions

Lead → Pi lead (`nov-pi-meta`), 2026-11-30 ~03:35 PST.

## Objective

Carry out the founder's answers to the Phase II holds and deferred items, exactly as each
card states, and land them on `dev/november-2026-meta`. Nothing more.

- The ruling (verbatim, authoritative): `~/nov-wt/campaign/founder/handovers/2026-11-november-closeout/FOUNDER_DECISIONS_2026-11-30.md`
- The Lead's reading, and the 03:22 follow-up ruling: `CAMPAIGN.md` → "Founder rulings (verbatim)", the two 2026-11-30 entries.
- Hold data: `holds.json` at `dev/november-2026-meta` (`8a257fdff`).

Where the Lead's reading and the verbatim text differ, the verbatim text wins; tell the Lead.

## Roster and method (founder, 03:22)

One Pi lane: you (Sol high) with Sol, Terra and Luna subagents and the shared `reviewer` only.
No Hydrogen, Neon or Astra. Distribute work efficiently with **no ceremony**; solo it if that is
actually better. When the quota runs out, checkpoint, wait for the reset and continue; compact
as needed. No substitution.

## Hard rules

- Registry changes only through `gaia dev` verbs (and playbooks where one exists) on
  `review/meta/nov30-*` branches → PR into `dev/november-2026-meta`. Merge commits; never
  `--admin`; never push to `main`; do not land #2556 or merge #2554.
- **Never touch a frozen skill**, even if it "needs" recomputation (HOLD-082, DEF-1).
- **GitHub: one shallow clone per third-party repo, cached. No `gh api` sweeps, no looping
  `search/code`, no parallel agents hitting GitHub, serial requests only.** The founder's
  account was suspended on 2026-11-28 for exactly this. Non-GitHub pages (huggingface.co etc.)
  may be fetched normally, one at a time.
- No invented evidence. Every new evidence row has a URL you actually read.
- Independent review (Terra / `reviewer`) on each PR; the Lead makes the final merge call
  into `dev/november-2026-meta` unless the Lead tells you otherwise.
- After `gaia dev docs`, commit only the deterministic set (CLAUDE.md § Curation PR);
  `python scripts/build_docs.py --check` exits 0.
- Stage explicit paths; never `.claude/*`, `.pi/`, `.office/`.

## Work, in priority order

1. **Origin rules (founder-approved policy change):**
   - HOLD-086: Origin requires a **named skill (2★+)**. 1★ redacted / awakened records do not hold
     Origin. Change META.md §4.1 and `src/gaia_cli/origin.py` (+ tests) together; update
     CLAUDE.md's Origin line to match; regenerate; list every bucket whose Origin changes.
   - HOLD-047: recover **"support skill"**, which the founder says dropped during Yggdrasil IV.
     Leads: `src/gaia_cli/support.py` / `supportComponent.schema.json` (installer support-only
     components, 90bde9d40, 2026-10-14) and the October L4 packets (f1989823f, c525e97cb,
     90c1610f1, 2026-11-03). Find what the term meant and where it went. Document it in META
     and CONTEXT, close any CLI gap (a verb to mark a support skill, with pre-flight checks),
     and enforce "support skills cannot hold Origin". Then classify framework-upgrade per the
     card (Laravel frozen at 4★ → Origin; otherwise support skills). If the history shows the
     concept means something different from what the founder described, stop and report
     before changing code.
   - "Champion" (META §6.1) is not in CONTEXT.md: do not use the word in founder-facing text.
2. **HOLD-079 og-png-regen.yml research (founder: PRIORITIZE).** Dossier: why it escalated,
   whether it works today, the fix. Fix it if the fix is clear and Terra passes it (infra
   branch into the meta integration branch).
3. **Clear CLI changes**, one PR: HOLD-004 calibrate to 1★ (TM 9.76 ungraded); remove
   HOLD-051 `mbtiongson1/gaia-wiki-sync`, HOLD-052 `mbtiongson1/gaia-integrity` and
   `gaiabot/repo-docs-before-pr` (HOLD-082) from the registry; HOLD-050 `garrytan/cso` freeze
   at 2★ on its last known upstream version; HOLD-053 `mattpocock/resolving-merge-conflicts`
   freeze at 2★ with the definition updated (now an upstream document) and why it was frozen.
   HOLD-067: keep 49.9 (no change). If the CLI cannot do one of these without a hand edit, that
   is a CLI gap: fix the CLI first.
4. **Investigate, then act as each card states:**
   - HOLD-005 find solid evidence, then calibrate.
   - HOLD-009..016, HOLD-026..033: find the real upstream authors behind the K-Dense-AI
     collection; retain until found; then recalibrate on actual TM, with K-Dense-AI as proxy
     evidence or description attribution.
   - HOLD-017 / HOLD-047 Laravel history (rename? why frozen at 1★?); defer until known.
   - HOLD-022 hermes-tweet: history check, then 2★ (attribution is the contributor
     xquik-dev, not the repo).
   - HOLD-037: gsd → `open-gsd/get-shit-done` (https://github.com/open-gsd/gsd-core), full
     canonical meta-shift skill; **present TM and structural changes to the Lead before the
     rename lands**; keep historical attribution to gsd-build.
   - DEF-1 + HOLD-034..036: investigate and refresh the mattpocock engineering /
     productivity / misc suites against https://github.com/mattpocock/skills (one clone);
     frozen components untouched; uncurated upstream skills are not closeout work.
   - HOLD-049 graft rename, HOLD-055 huggingface llm-trainer (still up at
     https://huggingface.co/spaces/hf-skills/llm-trainer), HOLD-083 hyperframes-studio (check
     heygen-com/hyperframes `skills/`), HOLD-048 langgenius (alternative in dify, else freeze),
     HOLD-054 notte (CLI? else freeze at 1★), HOLD-058 reverse-skill, HOLD-084 dual-mode.
   - Dossiers only: HOLD-024/025, HOLD-039, 042, 045, 069..077, HOLD-080, HOLD-081, HOLD-082.
5. **Last:** HOLD-068 garrytan breadth (defer; its own founder doc later).

Not yours: DEF-2 sensor PR, DEF-3 Jev switch, the Yggdrasil V multi-repo RFC, DEF-4 and the
founder clarifications (HOLD-007/008, HOLD-066). The Lead handles those.

## Report

Per PR: branch, SHA, Terra verdict, before/after table (level, grade, TM, Origin) for every
touched skill, frozen-files-touched = 0. Checkpoint notes in the lane ledger as before. Ask
the Lead (not the founder) when something is ambiguous.
