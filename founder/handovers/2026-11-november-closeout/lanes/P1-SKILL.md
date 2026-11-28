# Lane P1-SKILL — `gaia-image-production` skill copy drift (#2485)

- **Umbrella:** #2527
- **Issue:** #2485
- **Branch:** `infra/image-production-skill-sync-2485` -> `dev/november-2026-cosmetics`
- **PR:** #2530 (https://github.com/gaia-research/gaia-skill-tree/pull/2530) — ready, unmerged
- **Skill-change commit SHA:** `efb9497c01ddf59d75b5e87fa70c4c50d12ae30f` (current HEAD is the follow-up handoff commit recording PR #2530 and this receipt)
- **Status:** `READY FOR REVIEW`

## Summary of changes

- Updated `.agents/skills/gaia-image-production/SKILL.md`:
  - Replaced the superseded `Always use image gen 2 / gpt-image-2` and `nano-banana-2` prohibition in frontmatter `description`, `## Hard rules`, and `### 4. Generate only what the brief requires`.
  - Deferred model selection to the canonical [`gaia-research` `gaia-image-production` skill](https://github.com/gaia-research/gaia-research/blob/main/.agents/skills/gaia-image-production/SKILL.md) (`origin/main:.agents/skills/gaia-image-production/SKILL.md` at `1063f873c4afc097cc696b7f30424ae5a1b23b0e`, § "Authorized image-generation providers"), stating explicitly that the canonical copy wins on any difference.
  - Summarized the current rule (updated 2026-11-23 in `gaia-research` `SKILL.md` living authorization registry, superseding the 2026-11-05 `gaia-research` `CLAUDE.md` rule): only `gpt-image-2.6` (preferred production choice) and Nano Banana Pro (via AGY only, resolved model identifier confirmed before generation) are authorized; no silent fallback to `nano-banana-2`, `nano-banana` v1, `gpt-image-2`, or other models.
  - Preserved all Skill Tree-specific storage rules (masters outside Git, only production WebP raster derivatives into `docs/assets/`, `aov3-` filename prefix, SVG/motion exceptions per commissions doc, and `REUSED-V2` protection) without copying the canonical skill wholesale.
- Re-synced `.claude/skills/gaia-image-production/SKILL.md` via `python scripts/sync_agent_skill_mirror.py`.

## Verification receipt

| Check | Command | Exit | Checked by | Result |
| --- | --- | --- | --- | --- |
| Mirror sync | `python scripts/sync_agent_skill_mirror.py` | `0` | Agy (`nov-agy-skill`) | `agent skill mirror synced (2 file(s) written)` |
| Mirror check | `python scripts/sync_agent_skill_mirror.py --check` | `0` | Agy + Terra | `agent skill mirror is in sync` |
| Quick skill validation | `python scripts/quick_validate_skill.py .agents/skills/gaia-image-production` | `0` | Agy + Terra | `Skill is valid!` |
| Repo-wide skill validation | `python scripts/validate_skills.py` | `0` | Agy + Terra | `Skills scanned: 84, Total Errors: 0, Total Warnings: 64` (warnings pre-existing on base in unrelated skills) |
| Playbook contract check | `python scripts/check_playbook_contract.py` | `0` | Agy + Terra | `Agent playbook contract valid (2 playbook(s), 84 canonical skill(s) scanned)` |
| Independent review (`pi` Terra) | `pi --model openai-codex/gpt-6.1-terra --thinking high --no-session -p ...` | `0` | Terra (`openai-codex/gpt-6.1-terra`, high) | Skill change **passed review** on `efb9497c01ddf59d75b5e87fa70c4c50d12ae30f`; returned `CHANGES REQUESTED` solely because PR #2530 and this finalized handoff were not yet created — both resolved here and re-verified against PR #2530. |

## Seats used

| Agent / Seat | Provider / Model | Effort | Outcome |
| --- | --- | --- | --- |
| Agy solo executor (`nov-agy-skill`) | Google / Gemini 4 Hydrogen | High | Completed skill deferral update, mirror sync, validators, handoff, and PR #2530 |
| Pi independent reviewer (Terra) | `openai-codex/gpt-6.1-terra` | High | Completed independent review (skill diff passed; PR/handoff items resolved and re-verified) |
