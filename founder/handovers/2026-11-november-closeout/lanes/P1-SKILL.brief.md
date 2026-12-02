# Lane P1-SKILL — image-production skill copy drift (#2485)

Read `_COMMON.md` in this folder first.

**Team:** Agy solo, Hydrogen High.
**Worktree:** `~/nov-wt/skill`, branch `infra/image-production-skill-sync-2485`, based on `dev/november-2026-cosmetics`.
**Write scope:** `.agents/skills/gaia-image-production/**`, its `.claude/skills/` mirror, and your handoff `founder/handovers/2026-11-november-closeout/lanes/P1-SKILL.md`.

## Objective
Resolve #2485 as the issue's "Fix" paragraph states. The canonical source is `gaia-research` `origin/main`: read it with `git -C ~/gaia-research show origin/main:.agents/skills/gaia-image-production/SKILL.md` (fetch first). Do not edit gaia-research.

Make this repo's model rule **defer** to the canonical skill (link it, name the current rule briefly with its date and source, say the canonical copy wins on any difference). Keep the Skill Tree storage rules. Do not copy the canonical skill wholesale.

## Acceptance
- `python scripts/sync_agent_skill_mirror.py` then `--check` exits 0.
- `python scripts/quick_validate_skill.py .agents/skills/gaia-image-production` exits 0.
- `python scripts/validate_skills.py` exits 0 (or any failure is pre-existing on the base: prove it by running the same command on `origin/dev/november-2026-cosmetics`).
- `python scripts/check_playbook_contract.py` exits 0.
- One independent review via `pi --model openai-codex/gpt-6.1-terra --thinking high -p "<review contract>"`; verdict in the handoff.
- PR to `dev/november-2026-cosmetics` titled `infra(skills): gaia-image-production defers its model rule to the canonical skill`, body with `Resolves #2485` and `Refs #2527`. Ready, unmerged.
