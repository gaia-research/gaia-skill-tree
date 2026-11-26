# Lane P1-DOCS Handoff — Website Design-Intent Documentation (#2484)

- **Umbrella:** [#2527](https://github.com/gaia-research/gaia-skill-tree/issues/2527)
- **Lane issue:** [#2484](https://github.com/gaia-research/gaia-skill-tree/issues/2484) (under epic [#2481](https://github.com/gaia-research/gaia-skill-tree/issues/2481))
- **Branch:** `docs/website-design-intent` → `dev/november-2026-cosmetics` (LR-5)
- **Status:** `IN PROGRESS` (Waves 1–2 pushed; Waves 3–7 remaining)
- **PR:** pending (will open after all deliverables and gates pass)
- **HEAD SHA:** updated after commit

## Progress Log

- **Wave 1 (Foundation):** `founder/website-design/README.md`, `founder/website-design/EXPERIENCE-MANIFESTS.md`, `founder/website-design/DESIGN-SYSTEM.md` — drafted by Hydrogen High, reviewed by Neon, committed & pushed (`2ca01c7d1`).
- **Wave 2 (Core Surfaces):** `founder/website-design/surfaces/{home,ascension-overdrive,navigation-and-footer,tree-explorer,skills,skill-dossier}.md` (`144`, `126`, `128`, `134`, `132`, `133` lines; all 12-heading template compliant and 120–300 bounds verified) — drafted by Hydrogen High, reviewed by Neon, committed & pushed.

## Verification Receipt (provisional)

- `npx -y tsx scripts/lexicon/check-lexicon.ts` — exit `0` (0 new findings)
- `python3 scripts/check_nav_mounts.py` — exit `0`
- Surface line bounds (`120–300`) & 12-heading template verified for Wave 2 (6/18 surface files).
- Independent Terra review (`pi --model openai-codex/gpt-6.1-terra --thinking high`) — pending full PR diff.

## Seats Used

| Seat | Agent / Model | Effort | Outcome |
|---|---|---|---|
| Orchestrator | Agy (`gemini-4-neon-medium`) | Medium | Active — Waves 1–2 reviewed |
| Implementer (Wave 1A) | Agy CLI (`gemini-4-hydrogen-high`) | High | Completed `README.md`, `EXPERIENCE-MANIFESTS.md` |
| Implementer (Wave 1B) | Agy CLI (`gemini-4-hydrogen-high`) | High | Completed `DESIGN-SYSTEM.md` |
| Implementer (Wave 2A) | Agy CLI (`gemini-4-hydrogen-high`) | High | Completed `home.md`, `ascension-overdrive.md`, `navigation-and-footer.md` |
| Implementer (Wave 2B) | Agy CLI (`gemini-4-hydrogen-high`) | High | Completed `tree-explorer.md`, `skills.md`, `skill-dossier.md` |
