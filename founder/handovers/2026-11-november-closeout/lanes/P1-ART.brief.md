# Lane P1-ART — A3 Observatory floor, and any image gap P1-WEB reports (#2482)

Read `_COMMON.md` in this folder first, **except its Git identity rule**: this lane commits in **gaia-research**, where only `mbtiongson1 <marco.tngsn@gmail.com>` commits and no AI-attribution trailer is allowed (gaia-research `CLAUDE.md` §Git commit authorship; the repo-local identity is already set — do not override it).

**Team:** Agy solo, Hydrogen High.
**Worktree:** `~/nov-wt/gr-art` (a gaia-research worktree), branch `assets/skill-tree-redesign-a3-2482`, based on PR #338's head `assets/skill-tree-redesign-2482` so the ledger stays one lineage.
**Write scope (gaia-research):** `assets/generated/skill-tree-redesign/st-redesign-a3-observatory-floor/**`, its ledger entry in `content/assets/asset-ledger.json`, the gitignored workbench. **Write scope (Skill Tree):** only your handoff `founder/handovers/2026-11-november-closeout/lanes/P1-ART.md`, committed on branch `docs/nov26-art-handoff` (create it from `origin/dev/november-2026-cosmetics` in a separate Skill Tree worktree `~/nov-wt/art-handoff`) and opened as a PR to `dev/november-2026-cosmetics`.

## Objective
Produce A3 exactly as `founder/handovers/2026-11-20-skill-tree-redesign/image-assets-codex-sol.md` §A3 specifies (prompt, format, beam angles, acceptance, Terra checks, and the packet-wide rules: no text, no lore, no figures). Then handle any further image request the Lead forwards from lane P1-WEB, the same way.

## Model route (hard gate)
Follow the canonical skill: `git -C ~/gaia-research show origin/main:.agents/skills/gaia-image-production/SKILL.md`, §"Authorized image-generation providers". Your route is **Nano Banana Pro via AGY**. Before generating, confirm the resolved model identifier your harness will call and record it. If the harness cannot confirm Nano Banana Pro, or reports any other model, **stop** with `BLOCKED: model route` and the verbatim output. Do not use any other model. Free deterministic tools first, as the skill says.

The ledger `credit` records the actual route and resolved model, e.g. `Hydrogen (AGY), Nano Banana Pro (<resolved id>), founder authorization 2026-11-26`.

## Delivery
- Ledger entry `status: "candidate"`. Run gaia-research `scripts/assets/sync-asset-ledger.ts` then `scripts/assets/check-asset-ledger.ts --strict`; both pass.
- PR in gaia-research, base `assets/skill-tree-redesign-2482`, title `assets(skill-tree-redesign): A3 Observatory floor candidate`, body `Refs gaia-research/gaia-skill-tree#2482`: id, master path and SHA-256 (master stays outside Git if that is the gaia-research rule for this asset type — follow the canonical skill), every derivative with path, size, dimensions and SHA-256, the verbatim prompt, every deterministic step in order, a contact sheet from `scripts/assets/generate-contact-sheet.ts`.
- Independent verification by the Pi `reviewer` seat: `pi --model openai-codex/gpt-6.1-terra --thinking high -p "<verification contract: the A3 Terra checks + acceptance, the exact SHA-256s>"`. Post its verdict as a PR comment headed `Independent review by GPT-6.1 Terra High` (same form as PR #338's). A FAIL goes back to you; fix and re-verify independently.
- No stamp: the founder's acceptance of the website preview is the stamp. Do not set `approved`.
- Ready, unmerged. Handoff with the common fields.
