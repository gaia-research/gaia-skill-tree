# Founder decisions, 2026-11-30 (verbatim)

Pasted by the founder into the Lead's session at about 03:10 PST on 2026-11-30, from the
phone decisions doc (https://claude.ai/artifact/CEFBdWbd7BnPUa1q14bSgj). Reproduced exactly
as pasted, including the doc's own text around each answer. The Lead's reading is in
CAMPAIGN.md, "Founder rulings (verbatim)", entry 2026-11-30.

---

November closeout — founder decisions (phone)
Nov 29, 2026 · @Marcus Rafael Tiongson
Why this exists: these are the founder-gated decisions left in the November 2026 closeout (#2527). Part A covers 6 deferred items. Part B covers the Phase II holds; each is a rank, taxonomy, link or policy question the team may not act on without you. Whatever you choose is recorded word for word in CAMPAIGN.md, and then only what that card states is carried out, through the CLI on review/meta/* branches, with an independent review. Blank or defer = nothing changes.
Source: dev/november-2026-meta at 8a257fdff · 71 held, 68 still open (HOLD-001..003 already answered: retain).
How to answer on your phone: type your pick after each Choice: (use an option id exactly, e.g. retain), and anything in your own words after Note:. Blank = stays held. When done, copy the whole doc (or just the parts you filled) and paste it to me; I record it verbatim before acting. Nothing is pre-selected; a choice approves only what its card states.
Part A — Deferred items (decide any time)
DEF-1 · mattpocock/engineering suite — freeze candidate?
4★ suite, TM 102.4 (A), Origin of engineering-discipline. Upstream skills/engineering/ is live (last commit 2026-11-27, release v1.3.2); the registry description "Removed from mattpocock/skills suite in v1.0.1" is stale. 14 components: 11 live upstream, 3 frozen (zoom-out: true removal; ubiquitous-language: replaced by domain-modeling, frozen, do not touch; diagnose: frozen, but upstream renamed it to diagnosing-bugs). Upstream engineering skills not in the suite: ask-matt, codebase-design, diagnosing-bugs, domain-modeling, implement, tdd (all already in the registry) and implement-spec, pr, retro (not in the registry). On the freeze policy the suite itself is not a freeze candidate, but its component list is stale. Options: keep — keep the suite live, no change · refresh — keep it live and refresh the description and component list through the CLI (frozen components untouched) · freeze — freeze the suite anyway · investigate — trace upstream further first (clone-based, no API sweeps) Choice: Note:
Investigate + Refresh. Here is the link upstream of the canonical skill list. Not all of them got curated in, which is fine--that one is a steward/upstream curation event, not a closeout. https://github.com/mattpocock/skills#engineering
Do not touch any frozen items.
DEF-2 · infra/upstream-change-sensor — land in the learnings phase?
Branch now pushed (no PR). Trace ledger, classes C0–C14, dispatch-only workflow. The review finding that retries could exceed the hard request limit is fixed (6f95a5f32: every attempt, including each retry, counts; test_retries_count_against_the_request_budget passes). It has never run live. Options: land — open a PR in the learnings phase · hold — keep branch only · drop — abandon Choice: Note:
land. Reviewer will decide if this is nowhere near terms of service of Github. If it is near, drop.
DEF-3 · Live Jev advice for upstream decisions
Paid, capped at $5/month; currently advisory/off. Options: allow — allow live Jev within the cap · no — keep off Choice: Note:
Allow with a switch to remove / fallback to normal route. Jev is incredibly cheap, i haven't reached the token limit. Also its not 5 dollars per month anymore. Remove that--just "use jev or dont". I care more about the answers.
DEF-4 · Issue #2562 (follow-up filed before the no-follow-ups ruling)
Filed by the Lead after merging #2561; conflicts with the epic rule. Options: close — close it, fold into learnings · keep — leave open Choice: Note:
No follow-ups by default. Its a rule for agents. Fine to leave, but preferably issue should stay within the same epic and will be added onto the same epic, and will close together with the whole closeout epic. Worst case scenario is to have it finish during the learning phase.
DEF-5 · Standby Cloudflare Worker gaia-skill-tree-backup
Routes removed; Worker kept (workers.dev only, frozen snapshot of main cdc9c32ad). Runbook: founder/SITE_FAILOVER_RUNBOOK.md. Options: keep — keep as standby · delete — remove it Choice: Note:
easy keep
DEF-6 · Repo git identity
Local repo identity is still milim-gaia (set during suspension); pushes go as mbtiongson1. Options: founder — switch back to your identity · keep — leave milim-gaia Choice: Note:
Bring back mbtiongson1. Milim-gaia is a bot identity for routine bot account pushes.
Part B — Phase II hold verdicts
Stored vs published rank discrepancies (5)
Group recommendation: individual_retain_or_defer — Retain stored 2★ or defer, each individually; published 1★ remains the existing grade-ceiling projection.
Proposed (all cards below): Retain stored 2★; do not execute the proposed 1★ rank change. Published 1★ remains the grade-ceiling projection; retaining stored 2★ does not change it. Why held (all cards below): No material defect establishes demotion; projection clamp is not stored-rank authority. Individual evidence and WHY review is required, not popularity-only inference. Options (all cards below): retain — Retain 2★ · defer — Defer

HOLD-001 · majiayu000/edge-model-compression ✅ answered: retain
Identity: real skill edge-model-compression · repo majiayu000/claude-skill-registry-data · ★31 · link HTTP 404 · upstream: path-missing, found-elsewhere
HOLD-002 · kishorkukreja/inventory-optimization ✅ answered: retain
Identity: real skill inventory-optimization · repo kishorkukreja/awesome-supply-chain · ★102 · upstream: ok
HOLD-003 · jpoutrin/create-plugin ✅ answered: retain
Identity: real skill create-plugin · repo jpoutrin/product-forge · ★16 · upstream: ok
HOLD-004 · cis2042/product-design-harness
Identity: real skill product-design-harness · repo cis2042/ux3-product-design-harness · ★19 · upstream: ok Now: 2★ stored (clamped 1★ published), TM 9.76 (ungraded); one evidence row, not frozen Team recommends: retain — Pinned own implementation probe returned 200; the only evidence row is own repository stars, with no independently verified degradation. Choice: Note: is TM 9 1 star? dev calibrate to 1 star if so. Otherwise retain.
HOLD-005 · yylo-dev/plan-ledger-tasks-yylo
Identity: real skill plan-ledger-tasks-yylo · repo yylo-dev/yylo-skills · ★1 · upstream: ok Now: 2★ stored (clamped 1★ published), TM 0.00 (ungraded); one evidence row, not frozen Team recommends: retain — Own implementation probe returned 200; the generic Hermes documentation is capability context, not direct proof of this implementation's usage or degradation. Choice: Find solid evidence. Then dev calibrate. Stored value is wrong.
Tolerated promotion candidates, not ready — individual verification required (8)
Group recommendation: individual_retain_or_defer — retain 1★ or defer, each individually. Options (all cards below): retain — Retain 1★ · defer — Defer
HOLD-009 · k-dense-ai/deepchem
Identity: real skill deepchem · repo K-Dense-AI/scientific-agent-skills · ★58746 · upstream: ok Now: 1★, TM 111.00 (A). Proposed: retain 1★, do not execute the proposed 4★. Why held: 4★ gates need attributable live usage, grade, live blob, derived Origin if Unique. Team recommends: retain — A-grade numeric TM and prospective Origin do not establish live attributable use or resolve the Tier 4 adjudication. Choice: Note: Find the real source of deepchem, not the k-dense-ai registry source. retain until found. If found, recalibrate based on actual TM, and make k-dense-ai a proxy or a different evidence altogether, or simply attributed on a description.
HOLD-010 · k-dense-ai/pymc
Identity: real skill pymc · repo K-Dense-AI/scientific-agent-skills · ★58746 · upstream: ok Now: 1★, TM 120.00 (A). Proposed: retain 1★, do not execute the proposed 4★. Why held: 4★ gates need attributable live usage, grade, live blob, derived Origin if Unique. Team recommends: retain — A-grade numeric TM and prospective Origin do not establish live attributable use or resolve the Tier 4 adjudication. Choice: Note: This is the same as HOLD-009. Find the real author.
HOLD-011 · k-dense-ai/pytorch-lightning
Identity: real skill pytorch-lightning · repo K-Dense-AI/scientific-agent-skills · ★58746 · upstream: ok Now: 1★, TM 41.00 (C). Proposed: retain 1★, do not execute the proposed 2★. Why held: 2★: no blob gate; verify status and evidence provenance. Team recommends: retain — Pending Tier 4 generalization and maker-attribution review; Grade C meets the numeric 2★ criteria but does not override the prior adjudication. Choice: Note: Same as HOLD-009. Find real author.
HOLD-012 · k-dense-ai/qiskit
Identity: real skill qiskit · repo K-Dense-AI/scientific-agent-skills · ★58746 · upstream: ok Now: 1★, TM 48.96 (C). Proposed: retain 1★, do not execute the proposed 2★. Why held: 2★: no blob gate; verify status and evidence provenance. Team recommends: retain — Pending Tier 4 generalization and maker-attribution review; Grade C meets the numeric 2★ criteria but does not override the prior adjudication. Choice: Note: Same as HOLD-009. Find real author.
HOLD-013 · k-dense-ai/scanpy
Identity: real skill scanpy · repo K-Dense-AI/scientific-agent-skills · ★58746 · upstream: ok Now: 1★, TM 50.00 (B). Proposed: retain 1★, do not execute the proposed 3★. Why held: 3★: verify concrete live blob and evidence provenance. Team recommends: retain — Grade B and reachable blob do not establish wrapper stability or reproducibility; Tier 4 review remains open. Choice: Note: Same as HOLD-009. Find real author.
HOLD-014 · k-dense-ai/stable-baselines3
Identity: real skill stable-baselines3 · repo K-Dense-AI/scientific-agent-skills · ★58746 · upstream: ok Now: 1★, TM 50.00 (B). Proposed: retain 1★, do not execute the proposed 3★. Why held: 3★: verify concrete live blob and evidence provenance. Team recommends: retain — Grade B and reachable blob do not establish wrapper stability or reproducibility; Tier 4 review remains open. Choice: Note: Same as HOLD-009. Find real author.
HOLD-015 · k-dense-ai/torch-geometric
Identity: real skill torch-geometric · repo K-Dense-AI/scientific-agent-skills · ★58746 · upstream: ok Now: 1★, TM 111.00 (A). Proposed: retain 1★, do not execute the proposed 4★. Why held: 4★ gates need attributable live usage, grade, live blob, derived Origin if Unique. Team recommends: retain — A-grade numeric TM and prospective Origin do not establish live attributable use or resolve the Tier 4 adjudication. Choice: Note: Same as HOLD-009. Find real author.
HOLD-016 · k-dense-ai/transformers
Identity: real skill transformers · repo K-Dense-AI/scientific-agent-skills · ★58746 · upstream: ok Now: 1★, TM 50.00 (B). Proposed: retain 1★, do not execute the proposed 3★. Why held: 3★: verify concrete live blob and evidence provenance. Team recommends: retain — Grade B and reachable blob do not establish wrapper stability or reproducibility; Tier 4 review remains open. Choice: Note: Same as HOLD-009. Find real author.
Tolerated promotion candidates blocked by preflight gates (5)
Group recommendation: individual_retain_or_defer — each candidate failed at least one mandatory gate; no rank change is executable.
HOLD-007 · emilkowalski/apple-design
Identity: real skill apple-design · repo emilkowalski/skills · ★60710 · upstream: ok Now: 2★, TM 129.67 (A). Proposed: retain 2★, do not execute the proposed 4★. Team recommends: retain — 4★ remains blocked by attributable usage and hypothetical Origin against stronger design-generation contenders. Options: retain — Retain 2★ · defer — Defer Choice: Note: Is it sharing the same values as the suite? or is it not a suite? defer until clarified.
HOLD-008 · emilkowalski/emil-design-eng
Identity: real skill emil-design-eng · repo emilkowalski/skills · ★60710 · upstream: ok Now: 2★, TM 129.67 (A). Proposed: retain 2★, do not execute the proposed 4★. Team recommends: retain — 4★ remains blocked by attributable usage and hypothetical Origin against stronger design-generation contenders. Options: retain — Retain 2★ · defer — Defer Choice: Note: Same as HOLD-008.
HOLD-017 · laravel/upgrade-laravel-v13
Identity: real skill upgrade-laravel-v13 · upstream: no-link (frozen, info only) Now: 1★, TM 159.24 (A). Proposed: retain 1★, do not execute the proposed 4★. Team recommends: retain — 4★ remains blocked by the absent configured blob link and unverified attributable usage. Options: retain — Retain 1★ · defer — Defer Choice: Note: Find the main link. Is it part of the frozen description? i remember these as one of the high ranking skills, so I'm thinking why is it "frozen at 1 star" and not in another rank. Find the history, if a new repo has been renamed, and calibrate appropriately. Otherwise, keep freeze at 1 star (sad, I do think this was 4 star or maybe even simply a support skill... find out the truth first, defer until we know what it is).
HOLD-021 · pexp13/sentiment-analysis
Identity: real skill sentiment-analysis · upstream: no-link (frozen, info only) Now: 1★, TM 126.07 (A). Proposed: retain 1★, do not execute the proposed 4★. Team recommends: retain — Remain Awakened: reviewer naming, configured implementation link and attributable usage are missing. Options: retain — Retain 1★ · defer — Defer Choice: Note: Problematic contributor skill. Retain. There is no upstream at all or became private.
HOLD-022 · xquik-dev/hermes-tweet
Identity: real skill hermes-tweet · repo Xquik-dev/hermes-tweet · ★41 · upstream: ok Now: 1★, TM 42.47 (C). Proposed: retain 1★, do not execute the proposed 2★. Team recommends: retain — Keep Awakened pending reviewer naming and provenance review; C-grade TM alone does not authorize 2★. Options: retain — Retain 1★ · defer — Defer Choice: Note: This is a real skill. calibrate to 2 star, find the history and why it became 1 star. Attribution is not the repo, hermes-tweet was added by another contributor called xquik-dev, so its one of the special cases.
Tier 4 product-coupled attribution and placeholder body holds (10)
Group recommendation: investigate_maker_credit_and_documentation — HOLD-024/025 have substantive bodies; investigate maker credit. HOLD-026–033 have 51-character registry stubs; investigate attribution and documentation, not automatic demotion. No rank change authorized. Why held (all cards below): Maker attribution requires individual verification; body length alone is not a demotion finding. Options (all cards below): prepare_individual_dossiers — Investigate maker credit and documentation case by case · defer_review — Defer pending case-specific review
HOLD-024 · google-deepmind/pymol
Identity: real skill pymol · repo google-deepmind/science-skills · ★3549 · upstream: ok Now: 1★ (awakened), TM 10.82, body 5728 chars (substantive) Choice: Note: prepare_individual_dossiers
HOLD-025 · google-deepmind/uniprot-database
Identity: real skill uniprot-database · repo google-deepmind/science-skills · ★3549 · upstream: ok Now: 1★ (awakened), TM 10.82, body 11918 chars (substantive) Choice: Note: prepare_individual_dossiers
HOLD-026 · k-dense-ai/rdkit
Identity: real skill rdkit · repo K-Dense-AI/scientific-agent-skills · upstream: ok Now: 1★ (named), TM 5.0, body 51 chars (stub) Choice: Note: Find author. K-Dense-AI is a registry I believe.
HOLD-027 · k-dense-ai/deepchem
Now: 1★ (named), TM 111.0, body 51 chars (stub) · upstream: ok Choice: Note: Same as HOLD-026.
HOLD-028 · k-dense-ai/pymc
Now: 1★ (named), TM 120.0, body 51 chars (stub) · upstream: ok Choice: Note: Same as HOLD-026.
HOLD-029 · k-dense-ai/pytorch-lightning
Now: 1★ (named), TM 41.0, body 51 chars (stub) · upstream: ok Choice: Note: Same as HOLD-026.
HOLD-030 · k-dense-ai/scanpy
Now: 1★ (named), TM 50.0, body 51 chars (stub) · upstream: ok Choice: Note: Same as HOLD-026.
HOLD-031 · k-dense-ai/scvi-tools
Now: 1★ (named), TM 5.0, body 51 chars (stub) · upstream: ok Choice: Note: Same as HOLD-026.
HOLD-032 · k-dense-ai/stable-baselines3
Now: 1★ (named), TM 50.0, body 51 chars (stub) · upstream: ok Choice: Note: Same as HOLD-026.
HOLD-033 · k-dense-ai/torch-geometric
Now: 1★ (named), TM 111.0, body 51 chars (stub) · upstream: ok Choice: Note: Same as HOLD-026.
Suite Star Bar link checks (4)
Group recommendation: retain_4_star_review_exemption_checklist — Retain 4★ pending a case-specific suite exemption checklist under META.md §2.4. URL shape is not fresh liveness proof. No watcher change authorized. Options (all cards below): prepare_individual_dossiers — Retain 4★ and review the suite exemption checklist · defer_review — Defer pending case-specific review
HOLD-034 · mattpocock/engineering
Now: 4★ suite capstone, 14 components: 12 concrete links and 2 directory links (review both). See DEF-1 for the upstream picture. Choice: Note: prepare_individual_dossiers
HOLD-035 · mattpocock/productivity
Now: 4★ suite capstone, 6 components; concrete URL shapes, not freshly probed. Choice: Note: Same as HOLD-034. https://github.com/mattpocock/skills#productivity prepare_individual_dossiers
HOLD-036 · mattpocock/misc
Now: 4★ suite capstone, 4 components; concrete URL shapes, not freshly probed. Choice: Note: Same as HOLD-034. https://github.com/mattpocock/skills/tree/main/skills/misc#misc prepare_individual_dossiers
HOLD-037 · gsd-build/get-shit-done
Now: 4★ suite capstone, 5 components; concrete URL shapes, not freshly probed. Choice: Note: Substantial rename for this one. gsd-build is depreciated, its the old version. I'm thinking of a full rename, the skill components as well probably needs new attribution, but TM might be improved and a 5 star candidate. Recalibrate through the full canonical meta shift skill. https://github.com/open-gsd/gsd-core -- present to me the trust magnitude and if there are any structural changes. New name will be open-gsd/get-shit-done for the skill. Add historical attribution in definitions of the old repo. New rule: MULTIPLE repo means MULTIPLE repo or stars evidence. Right now its additive, RFC (not a follow-up!) will be created and filed now for Yggdrasil V decisions (new) -> if multi-repo public archives will have full score added on top of the other one, or will it need to be saturated/maxed out as an evidence type somehow. Tell me your recommendations.
Individual taxonomy design questions (9)
Group recommendation: retain_holds_for_individual_review — assess children, evidence, Origin and history impact; Basic/Fusion changes require L4 review (META.md §§1.2, 2.1a, 4.1, 5; GOVERNANCE.md §2). META §1.2 defines node types, not a blanket ban on brands. Proposed (all cards below): Research and compare this taxonomy question; no creation, migration or ratification. Options (all cards below): research_case — Prepare case-specific evidence and design dossier · defer_case — Defer this case
HOLD-038 · firecrawl (generic, fusion)
Children: firecrawl-skills (firecrawl/firecrawl, upstream: path-missing) Team: paired with HOLD-073. Fusion has five prerequisites and one child; compare full scope including setup and literature. Choice: Note: This is fine. Keep as is.
HOLD-039 · postgres-best-practices (generic, basic)
Children: db-repair, postgres-adopt (garrytan/gbrain), supabase-postgres-best-practices Team: paired with HOLD-074. Three children span schema and security beyond optimization. Choice: Note: research_case
HOLD-040 · supabase (generic, basic)
Team: paired with HOLD-075. One child, insufficient alone to establish transferable scope. Choice: Note: This is fine.
HOLD-041 · react-performance-optimization (generic, basic)
Child: vercel-react-best-practices (vercel-labs/agent-skills) Team: paired with HOLD-076. Compare React performance scope with performance-tuning. Choice: Note: This is fine.
HOLD-042 · google-workspace-automation (generic, basic)
Child: google-loops (garrytan/gbrain) Team: compare the meaning with adjacent nodes, not merely the brand token. Choice: Note: research_case
HOLD-043 · mattpocock-misc (generic, fusion)
Team: paired with HOLD-077. Declared Fusion inside basic/ with guardrails, refactor-code and skill-authoring; misc does not establish a workflow. Choice: Note: This is a suite that is merely a folder of skills. Keep. Suite doesn't need to be a skill.md.
HOLD-044 · transactional-email-resend (generic, basic)
Child: resend-conference-emails-carefully-with-smtp (favorchurch/favor-skills) Team: the canonical description uses resend as a verb (ticket/confirmation); vendor coupling is unproved. Choice: Note: Keep.
HOLD-045 · x-twitter-automation (generic, fusion)
Team: includes approval-gated writes, not only retrieval. Choice: Note: research_case
HOLD-046 · agent-reach (generic, basic)
Child: agent-reach (Panniantong/Agent-Reach, ★115480), 4★ under #2524 custody Team: compare with competing HOLD-070, including read/write scope. Choice: Note: Keep.
Champion cluster review: framework-upgrade (1)
HOLD-047 · framework-upgrade
Now: Derived Champion garrytan/gbrain-upgrade (2★, TM 49.90, tied Origin with heygen-com/remotion-to-hyperframes) vs laravel/upgrade-laravel-v13 (1★, TM 159.24, Grade A, installable: false, frozen) Proposed: retain derived Champion and Origin; investigate the missing Laravel install link without calibration. Options: prepare_individual_dossiers — Investigate Laravel install link · defer_review — Defer pending case-specific review Choice: Note: What is Champion? I only know Origin. Do not use the term champion if not ratified in lexicon. Otherwise, depends on laravel. If laravel is frozen at 4 star, it is the origin. Otherwise, these are support skills. Support skills cannot have origin. Set as rule now if you haven't already, and set as support skills if you havent' yet.
Individual missing-path investigations (7)
Group recommendation: retain_holds_for_individual_review — verify source identity first; bounded re-probes (Yggdrasil IV §III); GOVERNANCE.md §4.3 for removal. No freeze, removal, relink or rank change without authority. Options (all cards below): research_case — Prepare case-specific evidence and design dossier · defer_case — Defer this case
HOLD-049 · trailhq/graft
Identity: real skill graft · repo trailhq/Trail-Code (Graft redirects there) · ★11532 · link HTTP 404 · upstream: repo-renamed, deleted, found-elsewhere Now: 4★ named; recorded link 404; successor equivalence unverified. At 4★, Star Bar investigation; no demotion without verified source. Choice: Note: what its renamed?? rename the same way. research_case
HOLD-050 · garrytan/cso
Identity: repo garrytan/gstack · ★142846 · link HTTP 404 · upstream: deleted Now: 2★ (suiteRef garrytan/gstack); main path 404; tag v1.91.318.0 path returned 200, identity unverified. Team: precise relink dossier only. Choice: Note: Freeze on last known upstream version at 2star.
HOLD-051 · mbtiongson1/gaia-wiki-sync
Now: 1★ named; link 404 (deleted locally in b91e933ba). Retention vs freeze needs your authority. Choice: Note: DELETE from registry. Should not have been curated.
HOLD-052 · mbtiongson1/gaia-integrity
Now: 1★ named; link 404 (deleted locally in b91e933ba). Retention vs freeze needs your authority. Choice: Note: Delete as well.
HOLD-053 · mattpocock/resolving-merge-conflicts
Identity: repo mattpocock/skills · link HTTP 404 · upstream: deleted Now: 2★ named; moved upstream to docs/engineering/resolving-merge-conflicts.md (200), which does not establish installability. Choice: Note: Freeze. Now a document. Update definition and why it was frozen. 2 star frozen.
HOLD-054 · gooseworks/browser-automation-notte
Identity: repo gooseworks-ai/goose-skills · link HTTP 404 · upstream: deleted Now: 1★ awakened; replacement unverified. Choice: Note: research-case. Maybe changed to a CLI for the automation / notte. otherwise, freeze at 1 star.
HOLD-055 · huggingface/huggingface-llm-trainer
Identity: repo huggingface/skills · link HTTP 404 · upstream: deleted Now: 1★ named; replacement unverified. Choice: Note: Still up. https://huggingface.co/spaces/hf-skills/llm-trainer
PR #2524 custody: individual active cases (2)
HOLD-048 · langgenius/frontend-code-review
Identity: repo langgenius/dify · link HTTP 404 · upstream: deleted Now: 1★ awakened (TM 0.0); #2524 custody. Proposed: investigate the missing path and source identity; preserve custody. Options: research_case — Prepare case-specific evidence and design dossier · defer_case — Defer this case Choice: Note: Deleted, research alternative here; https://github.com/langgenius/dify otherwise freeze.
HOLD-058 · zhaoxuya520/reverse-skill
Identity: real skill reverse-skill-router · repo zhaoxuya520/reverse-skill · ★45356 · upstream: skill-renamed Now: 4★ named (calibrated 2★→4★ in PR #2524), 51-char placeholder body. Proposed: check documentation and upstream source; no rank conclusion from body length. Options: prepare_individual_dossiers — Check documentation and upstream source · defer_review — Defer pending case-specific review Choice: Note: prepare_individual_dossiers - I still see it here https://github.com/zhaoxuya520/reverse-skill
Separate founder policy and suite design questions (3)
Proposed (all cards below): Preserve hold and custody; pursue case-specific evidence and governance review only. Options (all cards below): research_case — Prepare case-specific evidence and design dossier · defer_case — Defer this case
HOLD-066 · issue #2261 verified-contributor intake
Now: 46 awakened records on disk (35 google-deepmind, 5 langgenius, 3 sickn33, 1 gaiabot, 1 pexp13, 1 xquik-dev) + open intake backlog. Preserves L4 gaia dev ratify. Choice: Note: Clarify please. I don't get the foudner decision required. defer_case
HOLD-067 · issue #2263 suite cap audit
Now: META §2.1a cap 49.9 TM active; 292 suiteRef skills (21 frozen, 271 not); 128 components at the 49.9 cap. Raising to 50.0 would affect 128. Choice: Note: Answer: keep 49.9.
HOLD-068 · issue #2276 garrytan suite breadth pruning
Now: 117 garrytan/* skills across 61 generic buckets (30 multi-sibling; 70 placeholder stubs; 69 gbrain, 46 gstack). Choice: Note: Heavy. Might need its own founder decision docs. Low priority, do the others first. defer, but do so at the end.
Individual semantic fusion research questions (4)
Group recommendation: identify a concrete named implementation and reproducible composition, compare nearest existing generics, then L4 review. No ratification or rank effect authorized. Options (all cards below): research_case — Prepare case-specific evidence and design dossier · defer_case — Defer this case
HOLD-069 · visual-design-quality-loop
No fused generic for design-generation + ui-audit + ux-audit. Choice: Note: research_case
HOLD-070 · multi-platform-agent-research
No fused generic for web-search + web-scrape + browser-control + x-twitter-automation. Compare with HOLD-046 agent-reach (4★). Choice: Note: research_case
HOLD-071 · automated-pr-quality-gate
No fused generic for code-review-pipeline + automated-testing + e2e-testing + security-audit. Compare against pr-lifecycle-orchestration. Choice: Note:research_case
HOLD-072 · scientific-target-discovery
No fused generic for genomic + proteomic + clinical + scientific-literature retrieval. Compare against computational-biology-workflows. Choice: Note: research_case
Paired taxonomy design questions, not replacement approvals (5)
Each is the other half of a HOLD-038..043 question; one unresolved question per pair. Options (all cards below): research_case — Prepare case-specific evidence and design dossier · defer_case — Defer this case
HOLD-073 · agentic-web-extraction (pair of HOLD-038 firecrawl)
Choice: Note: research_case
HOLD-074 · relational-database-optimization (pair of HOLD-039 postgres-best-practices)
Choice: Note: research_case
HOLD-075 · managed-baas-platform (pair of HOLD-040 supabase)
Choice: Note: research_case
HOLD-076 · component-ui-performance (pair of HOLD-041 react-performance-optimization)
Choice: Note: research_case
HOLD-077 · developer-workflow-utilities (pair of HOLD-043 mattpocock-misc)
Choice: Note: research_case
Historical Wave 2A escalations under custody (3)
Historical escalations only, not the two runner steps you already dropped. No old patch or execution; fresh evidence and separate governance needed. Options (all cards below): research_case — Prepare case-specific evidence and design dossier · defer_case — Defer this case
HOLD-078 · .github/workflows/pr-guards.yml
Escalated (attempt 1, mechanical reject against Wave 2C #2405 baseline). Choice: Note: defer_case
HOLD-079 · .github/workflows/og-png-regen.yml
Escalated (attempt 2, attributionFailed after PR census TTL expiry). Choice: Note: research_case - PRIORITIZE. og pngs are VERY important.
HOLD-080 · .github/workflows/meta-guard.yml
Escalated (attempt 2, Terra: apex-gate has no history and uses mutable tags checkout@v4 / setup-python@v5). Choice: Note: research_case
Historical security dispositions under founder custody (1)
HOLD-081 · SecretScanSensor (52 historical credential_leak findings)
Now: 52 findings (39 in docs/agents/security/2283-dispositions.json + 13 newer), not reaudited; founder-only custody; no credential content here. Options: research_case — Prepare case-specific evidence and design dossier · defer_case — Defer this case Choice: Note: research_case
Steward Wave 2B held rank governance (1)
HOLD-082 · Wave 2B held rank governance and exceptional cases
Now: 0 1★ demotions executed; held 50.0→49.9 TM stamps; 5 frozen recomputation-only + 16 held stale stamps; preflight-refused candidates; gaiabot/repo-docs-before-pr non-skill ruling preserved. Proposed: keep Steward custody and held ranks pending individual WHY dossiers and lost-link reconciliation. Options: prepare_individual_dossiers — Prepare individual WHY and evidence dossiers · defer_review — Defer pending case-specific review Choice: Note: prepare_individual_dossiers, do not touch any frozen skills even if they "need" recomputation. DELETE gaiabot, not a skill. That was one of my tests
Open #1996 source investigation (1)
HOLD-083 · Issue #1996 (heygen-com/hyperframes-studio)
Now: OPEN child of closed umbrella #1823; upstream skills/hyperframes-studio/SKILL.md returned 404 (~2026-11-27 21:56Z). Path observation is not removal proof. Options: research_case — Prepare case-specific evidence and design dossier · defer_case — Defer this case Choice: research_case Note: most likely renamed. Check https://github.com/heygen-com/hyperframes/tree/main/skills 
Timeline occurrences requiring individual proof (1)
HOLD-084 · ruvnet/dual-mode
Identity: repo ruvnet/ruflo · upstream: link-too-broad Now: 2★ named (TM 36.00 C); 3 timeline placeholders, incl. 2026-07-20 rank_up 3★→4★ paired with 2026-06-20 (a month earlier). No batch supersede. Options: research_case — Prepare case-specific evidence and design dossier · defer_case — Defer this case Choice: Note: research_case
Awakened Origin contenders policy conflict (1)
HOLD-086 · src/gaia_cli/origin.py + META.md §4.1
Now: META §4.1 and the code disagree on whether awakened records compete for Origin (both from 80150fff8). 38 awakened holder rows across 14 buckets, none with a named contender. Neither option displaces a named skill. Options: A — Follow META §4.1: drop awakened from CONTENDER_STATUSES and regenerate (14 buckets lose a redacted Origin) · B — Keep the code: amend META §4.1 so awakened records compete (published redacted) · defer — Defer Choice: BNote: hmmm this supersedes most 1 star choices. Make sure to listen: you cannot. name "origin" something that is 1 star since they are "redacted" (meaning it is "not yet named" so it cannot be origin).
Done? Copy this doc (or just the filled cards) and paste it back to the Lead.
