# P2-META relink and removal research

No canonical mutation from this dossier. Dates/revisions below came from the cached sources, not just URL guesses. The `b815c74ac` read run failed before network access because `read … path …` overwrote zsh's special `PATH` array; `b3960dd8e` corrected the variable and returned source files using the existing clones. A successful scrape tool exit is not HTTP success or implementation equivalence.

## HOLD-049 — Graft → Trail Code

`trailhq/Trail-Code` at `d8a59c17cf58abdbbaa2ba310c103b2fb38ca802`: README explicitly calls Trail-code the renamed Graft product and says the original map and commands are preserved; Learnings were added. The actual `src/bin/graft.ts` compatibility entry point sets the Graft brand and imports the shared CLI. `package.json` retains `@nanonets/graft` as the compatibility package at 0.30.5, while README documents Trail Code. The old `.claude/skills/graft/SKILL.md` path is absent in the current tree; test fixtures are not an installable replacement. Candidate public registry name/ID: `Trail Code (Graft Map)` / `trailhq/trail-code`, without broadening its generic ref to team learnings by default. Read `src/claude/skill-template.ts` at that pinned revision: it declares itself the source of truth and emits a brand-specific `SKILL.md` during CLI setup. That concrete implementation source is stronger than a fixture, but the TypeScript file is not itself an installable skill object. Confirm publisher/install-projection support for the CLI-generated artifact before changing a 4★ install link. Hold writes pending Lead interpretation of the verbatim `rename … research_case` wording and exact relink.

## HOLD-055 — Hugging Face model trainer

The specified Space landing page is live and explicitly advertises successor `model-trainer` v1.0.0, with same HF Jobs/TRL fine-tuning scope. However, its advertised static `skills/model-trainer/SKILL.md` returned an **Entry not found** page; landing-page liveness does not establish installability. The official Space Git repository does contain the actual `model-trainer` in root `SKILL.md` at `020f3b46f46f3c8bb4a534ee33076a0b942cbd56`; read its frontmatter and overview from that pinned object. Correct source: https://huggingface.co/spaces/hf-skills/llm-trainer/blob/020f3b46f46f3c8bb4a534ee33076a0b942cbd56/SKILL.md. Its description matches managed HF Jobs fine-tuning. `huggingface/skills` at `aafb3adfb80951cc90836cc6fd17bb345aa49eef` removed the original GitHub path. The live `skills/trl-training/SKILL.md` instead focuses on authoring/debugging TRL Python/CLI training; related, but not equivalent managed Jobs packaging. Recommend a non-GitHub documentation/source relink with the verified Space file while retaining 1★. `dev update-named --github-link` only accepts GitHub blobs, and does not support editing `links.docs`; held for a proper CLI route (or a Lead-approved documentation-only route), not a fabricated GitHub substitution.

## HOLD-083 — HyperFrames Studio

The HyperFrames repository at `02c5a3376e89c93a0bb856cb1f649c6fdaba0ee4` has nine root skill files and no standalone `skills/hyperframes-studio/SKILL.md`. The actual `skills/hyperframes/SKILL.md` contains editable project layout, per-track conventions, safe zones, preview and handoff guidance and now calls the product the HyperFrames desktop app. Separate Studio package docs exist, but are not a standalone agent skill. No canonical `heygen-com/hyperframes-studio` file exists in the base; `heygen-com/hyperframes` is curated. Recommend #1996 note consolidation into the parent skill, not a guessed one-to-one rename or intake. Research only; no issue close, relink, or registry write authorized.

## HOLD-048 — Dify frontend code review

`langgenius/dify` at `3358a6858e1220c50809f8bfbf4b85fbd01cb500`: enumerated the current `.agents/skills` and `.claude/skills` trees, plus likely frontend docs. Remaining agent skills are `backend-code-review`, `e2e-cucumber-playwright`, `frontend-testing`, and `how-to-write-component`. The actual frontend-testing frontmatter expressly forbids use for frontend code-review-only requests. Lint/testing docs and component authoring do not establish a replacement review skill. The target is Awakened 1★, TM 0.00 / ungraded, not already in the canonical frozen set. Draft [#2570](https://github.com/gaia-research/gaia-skill-tree/pull/2570) implements the 1★ freeze. Complete pinned-tree evidence distinguishes upstream RADAR GitHub review instructions, which contain frontend checks but exclude the coding agent and are not a drop-in skill. The 09:06 Lead ruling authorized proceeding; the unchanged head is under independent re-review. See `p2-meta-hold048-b6c874f1e/conditional-disposition.md`. Keep #2524 custody boundaries and do not relink to PR instructions or touch already-frozen draft bytes.

## HOLD-054 — Notte

The Gooseworks snapshot at `885edb542d6e4e526d4a9ad2844a3771be248810` no longer contains the recorded Gooseworks Notte path or any Notte/browser-automation path. Canonical Notte snapshot `d21402c0ccc23f6b128d985c2424d7a056f27490` documents the supported CLI, browser sessions, and removal of the older agent loop and local function execution in 1.10. It pins `nottelabs/notte-cli` (`9c5629dd6cebfab143fc9e06bf8bcc9958abbb02`) and `nottelabs/notte-skills` (`4c0fa658cf86d8907f9bf82ba631b93729e69cca`). Read the CLI README and actual `plugins/notte/skills/notte-browser/SKILL.md`: there is an active first-party browser-routing/CLI skill and separate Functions skills, not just a product README. It covers key browser tasks but provides no provenance of a transfer of the Gooseworks skill; old autonomous agent behavior is gone. The 09:06 Lead ruling confirms the first-party browser skill is a separate candidate, not a relink or provenance transfer. Freeze the Gooseworks record in place at **Named 1★** (the card incorrectly says Awakened), with no new intake.

## HOLD-058 — Reverse Skill

At `b972ad0e90f26d8f044828f004da22a4a585da12`, the current recorded root `skills/SKILL.md` exists and names itself `reverse-skill-router`; the internal name discrepancy is not removal evidence. The curated page body is a stub, which is a documentation finding distinct from source liveness or rank. No rank/custody change and no copying or expanding operational security content. Keep the #2524 record under its existing custody.

## HOLD-084 — Ruflo Dual Mode

`ruvnet/ruflo` snapshot `2d4180f662b44ccd9617fa7756e97e52afcc82bb` contains a dedicated `.claude/skills/dual-mode/README.md` explaining the combined orchestration and separate CLI and agent entries. It is concrete supporting documentation, not a verified single-file `SKILL.md` installer. Current 2★ / C / TM 36.00. The trace read-only comparison reproduced three supersession candidates; observed order gaps cannot be relabeled as identical events solely on matching from/to stars:

| Tree placeholder UTC | Registry event UTC | Delta |
|---|---|---|
| Jul 16 00:00:01, 4★ → 3★ | Sep 02 15:11:44, 4★ → 3★ | +48.6d |
| Jul 20 00:00:01, 3★ → 4★ | Jun 20 06:31:36, 3★ → 4★ | −29.7d |
| Sep 02 15:11:45, 3★ → 2★ | Sep 09 20:31:19, 3★ → 2★ | +7.2d |

Do not rewrite, supersede, or relink on a research-only card; verify chronology and custody in a dedicated proposal.
