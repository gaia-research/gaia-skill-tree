# Lane E-COND — `/gaia-monthly-closeout` conductor (#2194)

Read `_COMMON.md` in this folder first.

**Team:** Agy team B. Neon orchestrates (this session); at most **one** Hydrogen High worker at a time (`agy -p --model gemini-4-hydrogen-high --dangerously-skip-permissions "<contract>"`), because two other lanes share Hydrogen quota.
**Worktree:** `~/nov-wt/cond`, branch `infra/gaia-monthly-closeout-2194`, based on `dev/november-2026-cosmetics`.
**Write scope:** `.agents/skills/gaia-monthly-closeout/**` and its `.claude/skills/` mirror, new helper scripts under `scripts/monthly_closeout/` (or an existing audit module if one already fits), their tests under `tests/`, fixtures under `tests/fixtures/monthly_closeout/`, and your handoff `founder/handovers/2026-11-november-closeout/lanes/E-COND.md`.

## Objective
Issue #2194 is the contract (`gh issue view 2194`): its operating contract, composition table, harness neutrality, implementation and tests sections, and definition of done. Build exactly that: one concise conductor skill that **composes** the canonical skills by reference and adds only the small programmatic primitives the existing CLI and audit builders lack.

## Why now, and the boundary
The November closeout's Phase II (whole-corpus Meta appraisal) will run through this conductor once it lands, so build for that use. It must not block Phase II: if a primitive is not ready, the conductor says how to run the underlying skill directly.

- Read every skill the composition table names, under `.agents/skills/`, before writing. Resolve real names (`meta-post` is `gaia-post` in frontmatter). Never copy a skill's logic into the conductor.
- No new TM scoring engine, no policy, schema or threshold change, no automation of a human gate, no Steward watcher work.
- Do not hardcode any roster. Follow `docs/agents/model-family-guidance.md`.
- If the skill is a playbook (`playbookVersion: 1`), it must satisfy `founder/steward/PLAYBOOKS.md`; decide deliberately and say why in the handoff.

## Acceptance
- The four skill gates in `CLAUDE.md` §Agent Skills all exit 0 (prove any failure is pre-existing on the base branch).
- Tests for the scenarios #2194 lists (quiet month, routine month, contested challenger without penalty, approved rank correction, provisional-to-final cutoff, malformed evidence, inconsistent website/leaderboard data, human-gated change), including explicit no-false-pass tests. Run them and record the command and result.
- One non-production sample report produced from a fixture month, with coverage counts and the commands that made it.
- Independent review by the Pi `reviewer` seat: `pi --model openai-codex/gpt-6.1-terra --thinking high -p "<review contract>"`; findings fixed and re-reviewed independently.
- PR to `dev/november-2026-cosmetics`, title `feat(skills): /gaia-monthly-closeout conductor`, body `Resolves #2194` and `Refs #2527`. Ready, unmerged.
