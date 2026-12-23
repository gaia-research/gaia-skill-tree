# Founder L4 decision packet — December 2026 intake

Advisory only. No L4 disposition, admission, rejection, registry write or closure was made for any row below. Each row states the exact decision requested; the review page is the [December intake L4 decisions](https://claude.ai/artifact/7JzmPyWJpqWETVbnKBLQHE) artifact (private to the founder, choices saved with owner-only writes). Choices are recorded verbatim in this directory before any action.

Evidence detail per candidate (verified facts, reported claims, inference and unknowns kept separate, sources, forecast rows, independent reviewer verdicts): [`L4_PACKET.json`](L4_PACKET.json). Forecasts are `gaia dev oneshot forecast` output over verified rows only, scope `named-own/proposal`: never canonical TM or rank.

## Quick read

| # | Candidate | Recommendation | Mapping if admitted | Decision requested |
|---|---|---|---|---|
| 1 | [GoogleChrome/modern-web-guidance](https://github.com/GoogleChrome/modern-web-guidance) (#2477) | **Accept under an existing generic** | Named GoogleChrome/modern-web-guidance under existing web-best-practices (sibling of mobile-native); pin the SKILL.md blob. | L4 for #2477: topology and which repository is canonical (install mirror vs source). |
| 2 | [mcollina/fastify-best-practices](https://github.com/mcollina/skills/blob/main/skills/fastify/SKILL.md) (#2476) | **Defer pending evidence** | If admitted: new basic generic with a framework-neutral id (e.g. http-api-development) and this as its named implementation. | L4 for #2476: admit now (and generic id) or defer. |
| 3 | [sybil-solutions/inference-optimisation](https://github.com/sybil-solutions/inference-optimisation-skill) (#2521) | **Defer pending evidence** | If admitted: new basic generic model-serving-performance-tuning; named sybil-solutions/inference-optimisation pinned to fda968e. | L4 for #2521: admit now as a new basic generic, map under performance-tuning, or defer. |
| 4 | [cloudflare/security-audit](https://github.com/cloudflare/security-audit-skill) (#2438) | **Accept under an existing generic** | Named cloudflare/security-audit under existing security-audit; do not create adversarial-security-audit-verification. | L4 for #2438: confirm mapping to security-audit (vs the proposed new generic) and pin. |
| 5 | [healthvietnam/nutrition-and-diet-planner](https://github.com/healthvietnam/healthvietnam.com/blob/cb384e8cb3a7a889f04489cb3bb5f943768b107b/skills/nutrition-and-diet-planner/SKILL.md) (#2707) | **Defer pending evidence** | None now. If evidence later matures, the least-bad mapping is a new basic generic for health-metric calculation (nutrition/energy-requirement planning), not a fusion or suite, with this as a 1-2★ named implementation. | Founder decision: defer #2707 candidate nutrition-and-diet-planner (no registry write, no new generic) pending independent adoption and validation evidence, or reject outright as a vendor funnel? Agent recommends defer; no admission option is recommended. |
| 6 | [healthvietnam/lab-result-interpreter](https://github.com/healthvietnam/healthvietnam.com/blob/cb384e8cb3a7a889f04489cb3bb5f943768b107b/skills/lab-result-interpreter/SKILL.md) (#2707) | **Defer pending evidence (reject also defensible)** | None now. Do not register under the intake's proposed id/description because they misstate coverage. | Founder decision: defer lab-result-interpreter (no registry write) pending independent clinical validation, privacy terms and a corrected description, or reject outright? Agent recommends defer; if the founder prefers a hard line on patient-data-to-third-party skills, reject is defensible. |
| 7 | [healthvietnam/medical-qa-research](https://github.com/healthvietnam/healthvietnam.com/blob/cb384e8cb3a7a889f04489cb3bb5f943768b107b/skills/medical-qa-research/SKILL.md) (#2707) | **Defer pending evidence** | Only if later accepted: named implementation healthvietnam/medical-qa-research with genericSkillRef question-answer (existing generic); not before independent evidence exists. | Founder decision: defer medical-qa-research pending independent evidence (and, if it later qualifies, map to existing generic question-answer) or reject? Agent recommends defer; no new generic requested. |
| 8 | [healthvietnam/maternal-and-family-wellness](https://github.com/healthvietnam/healthvietnam.com/blob/cb384e8cb3a7a889f04489cb3bb5f943768b107b/skills/maternal-and-family-wellness/SKILL.md) (#2707) | **Reject** | None. Not mappable as a single falsifiable capability. | Founder decision: reject maternal-and-family-wellness (no registry write) or defer with the others? Agent recommends reject on scope/accuracy grounds; founder may downgrade to defer for a uniform pack decision. |
| 9 | [healthvietnam/sea-multilingual-health-navigator](https://github.com/healthvietnam/healthvietnam.com/blob/cb384e8cb3a7a889f04489cb3bb5f943768b107b/skills/sea-multilingual-health-navigator/SKILL.md) (#2707) | **Reject** | None. | Founder decision: reject sea-multilingual-health-navigator (no registry write). Agent recommends reject; also confirm whether the whole #2707 pack is handled uniformly (agent recommendation: defer nutrition, lab and medical-qa; reject maternal and navigator; |

## Candidates in detail

### GoogleChrome/modern-web-guidance — #2477

- **Purpose:** Before HTML/CSS/client-JS work, the agent searches and loads current web-platform guides from a 217-guide corpus through the modern-web-guidance npm CLI.
- **Strongest verified evidence:** Official Chrome publisher, Apache-2.0, weekly releases since March 2026, 31,314 stars on the install repo, 82 human contributors on the source repo.
- **Strongest counterevidence:** Every efficacy number is first-party; the skill is a thin loader for an npm package (`@latest`, network); two repositories (install mirror vs source) complicate source identity.
- **Existing topology overlap:** Existing fusion generic web-best-practices already has emilkowalski/mobile-native at 4★ (likely its Origin). The packet originally missed this; reviewer corrected it.
- **Recommended mapping:** Named GoogleChrome/modern-web-guidance under existing web-best-practices (sibling of mobile-native); pin the SKILL.md blob.
- **Advisory forecast (verified rows):** Scenario 1 as printed: scope named-own/proposal, canonical false, verifiedOnly tm 133.814 grade A maxStars 4 limits [];
- **Recommendation:** Accept under an existing generic. Credible, maintained, high adoption; capability is already a Gaia generic, so a new generic would fragment it.
- **Decision requested:** L4 for #2477: topology and which repository is canonical (install mirror vs source).
- **Options:** Accept: map to web-best-practices (sibling); Accept: new basic generic modern-web-platform-guidance; Defer until independent (non-Google) evaluation; Reject
- **Independent reviewer:** Core topology fact is wrong. The packet says web-best-practices has zero named implementations and that this skill would be the first named implementation and Origin-eligible. In fact registry/named/emilkowalski/mobile-native.md (status: named, level 4★, genericSkillRef: web-best-practices) already maps to it, and it likely holds the bucket Origin as a 4★.

### mcollina/fastify-best-practices — #2476

- **Purpose:** Router skill plus 19 rule files for building, configuring and debugging Fastify servers and REST APIs.
- **Strongest verified evidence:** Expert author (Fastify lead maintainer), MIT, active; skills.sh lists large install counts.
- **Strongest counterevidence:** Stars and commits belong to an 11-skill host repo (mcollina/skills); no skill-specific independent evidence. Reviewer: the Grade A forecast leans on the host repo-own contributor term (stars alone ≈80.6 TM, below A).
- **Existing topology overlap:** No existing generic covers server-side HTTP API development.
- **Recommended mapping:** If admitted: new basic generic with a framework-neutral id (e.g. http-api-development) and this as its named implementation.
- **Advisory forecast (verified rows):** tm 116.551, grade A, maxStars 2 with limit 'Star Bar: 3★+ needs a verified links.github blob URL';
- **Recommendation:** Defer pending evidence. Real skill with a clean topology gap, but the trust case is shared host-repo popularity, not this skill.
- **Decision requested:** L4 for #2476: admit now (and generic id) or defer.
- **Options:** Accept: new basic generic http-api-development; Accept: new basic generic fastify-api-development (issue's id); Defer pending skill-specific evidence; Reject
- **Independent reviewer:** The defer-pending-evidence recommendation holds. Two parts of the strongest-evidence claim need correcting before the founder sees it.

(1) The Grade A claim is weaker than the packet presents it. Under the authority-map formulas, github-stars-own at 2,002 stars gives min(175, 35*log10(200.2)), about 80.6 TM, which is below the A floor of 100. The A grade therefore depends on the repo-own row.

### sybil-solutions/inference-optimisation — #2521

- **Purpose:** Procedure for hill-climbing local LLM serving speed (decode tok/s, speculative decoding, prefill, KV, TTFT) with measured ceilings and stop rules.
- **Strongest verified evidence:** 3,815 stars and 350 forks in five weeks on a single-skill MIT repo; coherent, safety-minded procedure.
- **Strongest counterevidence:** main is one commit by one human; all performance numbers are author-reported on author-controlled repos; no independent hands-on run found; star velocity on a 5-week single-commit repo is itself a caution.
- **Existing topology overlap:** No inference or serving generic; nearest are performance-tuning, gpu-dataframe-acceleration.
- **Recommended mapping:** If admitted: new basic generic model-serving-performance-tuning; named sybil-solutions/inference-optimisation pinned to fda968e.
- **Advisory forecast (verified rows):** scope named-own/proposal, canonical false, tm 91.555, grade B, maxStars 3, limits [] (with --blob-verified).
- **Recommendation:** Defer pending evidence. Distinct capability Gaia lacks, but nothing that would carry trust is independent yet.
- **Decision requested:** L4 for #2521: admit now as a new basic generic, map under performance-tuning, or defer.
- **Options:** Accept: new basic generic model-serving-performance-tuning; Accept: map under existing performance-tuning; Defer pending independent hands-on evidence; Reject
- **Independent reviewer:** The recommendation holds. I re-checked these points. The SKILL.md at the pinned SHA fda968e returns HTTP 200 on raw.githubusercontent.com. `git ls-remote` shows fda968e is still HEAD. The registry has no inference, serving or vLLM generic or named skill. Only performance-tuning, react-performance-optimization and gpu-dataframe-acceleration are near it.

### cloudflare/security-audit — #2438

- **Purpose:** Defensive, source-first security audit: per-unit read-only reviews, then an independent second check of each finding (research limited to provenance and documentation).
- **Strongest verified evidence:** Cloudflare-owned, MIT, 89,272 stars, 102 commits from 28 contributors, active.
- **Strongest counterevidence:** Efficacy unproven: precision/recall figures are first-party; an independent write-up reports a missed dependency CVE and 150K+ token cost; skill changes fast.
- **Existing topology overlap:** Existing fusion generic security-audit (prereqs code-review-pipeline, evaluate-output) matches; adversarial-review already covers the verification motif. zhaoxuya520/reverse-skill (4★) also sits under security-audit.
- **Recommended mapping:** Named cloudflare/security-audit under existing security-audit; do not create adversarial-security-audit-verification.
- **Advisory forecast (verified rows):** With --blob-verified: tm 174.275, grade A, maxStars 4, limits []. Without --blob-verified: tm 174.275, grade A, maxStars 2, limits ['Star Bar: 3★+ needs a…
- **Recommendation:** Accept under an existing generic. Clears the ordinary named-skill bar; a new generic would split an existing bucket.
- **Decision requested:** L4 for #2438: confirm mapping to security-audit (vs the proposed new generic) and pin.
- **Options:** Accept: map to existing security-audit; Accept: new basic generic adversarial-security-audit-verification; Defer pending independent efficacy evidence; Reject
- **Independent reviewer:** The core recommendation holds. Checked: the pinned raw SKILL.md URL returns 200. The registry fusion generic security-audit exists (provisional; prerequisites code-review-pipeline and evaluate-output) and matches the skill's capability, so a new basic generic with prerequisites [] would fragment that bucket.

### healthvietnam/nutrition-and-diet-planner — #2707

- **Purpose:** 36-line SKILL.md that tells an agent to call the hosted healthvietnam.com MCP tools (calculate_health_metric: bmi, waist-body-fat, protein, macro; search_medical_guides) for WHO Asia-Pacific BMI/BMR/TDEE, protein and macro targets, then cite healthvietnam.com URLs.
- **Strongest verified evidence:** The SKILL.md is a clean, specific, well-scoped workflow (input check, calculation order, WHO Asia-Pacific rationale, explicit exceptions, citation rule) under a permissive CC BY 4.0 license, with a 1.1.0 Claude Code plugin manifest and marketplace.json.
- **Strongest counterevidence:** Repo is 7 days old with 6 stars, 10 commits (8 by an AI account) and one human identity; zero independent adoption or validation; skill is a thin wrapper that depends entirely on an unauthenticated proprietary third-party endpoint that I did not verify; promotional spam pattern across awesome-lists;
- **Existing topology overlap:** api-call (basic): remote HTTP API invocation, mcp-integration (basic): invoke tools on MCP servers, retrieve (basic), clinical-data-retrieval (basic): clinical trial/FDA/variant databases, not…
- **Recommended mapping:** None now. If evidence later matures, the least-bad mapping is a new basic generic for health-metric calculation (nutrition/energy-requirement planning), not a fusion or suite, with this as a 1-2★ named implementation.
- **Advisory forecast (verified rows):** tm 1.23, grade ungraded, maxStars 1, limits ['TM below 20: 1★ (no badge)'] (the provisional file's verifiedOnly was tm 0.0 because the repo-own row was…
- **Recommendation:** Defer pending evidence. Nothing here earns admission today: no independent adoption, no clinical validation, TM ~1, and the skill is an interface to a proprietary service rather than a portable method. It is not clearly worthless, so defer rather than reject;
- **Decision requested:** Founder decision: defer #2707 candidate nutrition-and-diet-planner (no registry write, no new generic) pending independent adoption and validation evidence, or reject outright as a vendor funnel? Agent recommends defer; no admission option is recommended.
- **Options:** Defer; Reject
- **Independent reviewer:** Pinned SKILL.md fetched from raw.githubusercontent at cb384e8: HTTP 200, SHA-256 matches the packet. Registry has no health or nutrition generic or named skill. question-answer, api-call, mcp-integration and clinical-data-retrieval exist as basic nodes.

### healthvietnam/lab-result-interpreter — #2707

- **Purpose:** 43-line SKILL.md for interpreting routine blood-test values (HbA1c/eAG, lipids with Friedewald LDL, CKD-EPI 2021 eGFR, FIB-4, HOMA-IR/TyG, SI vs mg/dL units) by calling calculate_health_metric, get_clinical_methodology and search_medical_guides on the hosted healthvietnam.com MCP, then presenting a…
- **Strongest verified evidence:** Of the five, the most concrete and most pitfall-aware SKILL.md: it names specific formulas, unit traps and exclusion conditions and defers to the lab report's own reference ranges.
- **Strongest counterevidence:** Same host-repo weakness (7 days, 6 stars, 1 human, 8/10 AI commits, no independent use); proprietary endpoint dependency; sends patient lab values to a third party; no emergency escalation;
- **Existing topology overlap:** api-call, mcp-integration, clinical-data-retrieval (different: databases of trials/drugs/variants), statistical-analysis (loosely, calculation)
- **Recommended mapping:** None now. Do not register under the intake's proposed id/description because they misstate coverage.
- **Advisory forecast (verified rows):** tm 1.23, grade ungraded, maxStars 1, limits ['TM below 20: 1★ (no…
- **Recommendation:** Defer pending evidence (reject also defensible). Same evidentiary shortfall as the rest of the pack plus higher harm potential: consumes real patient lab values, lacks urgent-escalation rules and has an inaccurate intake description. Deferring (not auto-rejecting)
- **Decision requested:** Founder decision: defer lab-result-interpreter (no registry write) pending independent clinical validation, privacy terms and a corrected description, or reject outright? Agent recommends defer; if the founder prefers a hard line on patient-data-to-third-party skills, reject is defensible.
- **Options:** Defer; Reject
- **Independent reviewer:** SKILL.md hash matches. grep finds no Wells, CURB-65 or CHA2DS2-VASc, so the intake description misstates the skill. A grep for emergency, urgent or critical in this file returned no hits, which supports the missing-escalation claim. Defer is defensible.

### healthvietnam/medical-qa-research — #2707

- **Purpose:** 39-line SKILL.md for answering medical, symptom, drug and preventive-care questions in 8 languages by calling search_medical_guides and get_medical_knowledge_graph on the hosted MCP, with red-flag screening first, a BLUF answer format and mandatory healthvietnam.com citations.
- **Strongest verified evidence:** Well-formed safety-first workflow with explicit emergency triage and anti-fabrication guardrails; maps cleanly to an existing generic (question-answer) without needing a new node.
- **Strongest counterevidence:** Single-vendor retrieval wrapper with mandatory self-citation, no independent adoption or review, 7-day-old repo with 6 stars and one human account, TM 1.23 verified-only; domain-specific grounding is the proprietary corpus, not the skill; medical risk if corpus quality is unverified.
- **Existing topology overlap:** question-answer (basic): 'accurate, context-grounded answers ... handling unanswerable cases', retrieve (basic), literature-search (basic): academic literature databases, not consumer guides…
- **Recommended mapping:** Only if later accepted: named implementation healthvietnam/medical-qa-research with genericSkillRef question-answer (existing generic); not before independent evidence exists.
- **Advisory forecast (verified rows):** tm 1.23, grade ungraded, maxStars 1, limits ['TM below 20: 1★ (no…
- **Recommendation:** Defer pending evidence. The most defensible of the five on design and safety, and the only one with a natural existing-generic home, but current evidence is a 7-day-old promotional repo with no independent validation. Defer; accepting would also add a skill whose value is routing users to one vendor site.
- **Decision requested:** Founder decision: defer medical-qa-research pending independent evidence (and, if it later qualifies, map to existing generic question-answer) or reject? Agent recommends defer; no new generic requested.
- **Options:** Defer (later map to question-answer); Reject
- **Independent reviewer:** Hash matches. question-answer exists as a basic node, so mapping to an existing generic holds. The independent-adoption shortfall stands. Defer is fine.

### healthvietnam/maternal-and-family-wellness — #2707

- **Purpose:** 33-line SKILL.md that bundles four unrelated hosted calculators (due-date, blood-pressure/MAP, sleep and hydration, exercise-calories and heart-rate zones) under a 'maternal, cardiovascular, sleep & fitness' label, plus search_medical_guides for context and safety notes.
- **Strongest verified evidence:** Includes real safety caveats (BP crisis, ACOG dating guidance, contraception warning) and clear tool-to-calculator mapping.
- **Strongest counterevidence:** Not a single capability (four unrelated calculators), intake description claims pediatric/family coverage absent from the file, missing pregnancy red-flag escalation, depends on a proprietary endpoint, and has the same 7-day, 6-star, one-human, AI-committed provenance. Verified-only TM 1.23.
- **Existing topology overlap:** api-call, mcp-integration, question-answer (via search_medical_guides)
- **Recommended mapping:** None. Not mappable as a single falsifiable capability.
- **Advisory forecast (verified rows):** tm 1.23, grade ungraded, maxStars 1, limits ['TM below 20: 1★ (no…
- **Recommendation:** Reject. Fails the single-capability and accuracy tests: four unrelated calculator hooks under a label that promises prenatal, pediatric and family care that the file does not deliver, with missing pregnancy red-flag handling, all behind a proprietary endpoint and with no independent evidence.
- **Decision requested:** Founder decision: reject maternal-and-family-wellness (no registry write) or defer with the others? Agent recommends reject on scope/accuracy grounds; founder may downgrade to defer for a uniform pack decision.
- **Options:** Reject; Defer with the pack
- **Independent reviewer:** Hash matches. The file has no pediatric or child content (grep count 0), so the intake description overstates scope. The only emergency language is the BP >= 180/120 flag, with no prenatal red flags. Reject on scope and accuracy is supportable.

### healthvietnam/sea-multilingual-health-navigator — #2707

- **Purpose:** 26-line SKILL.md that tells an agent to call list_health_topics, search_medical_guides and get_medical_knowledge_graph to map healthvietnam.com specialties and A-Z hubs in 8 languages and link users to the localized canonical pages, with a bilingual comparison table.
- **Strongest verified evidence:** Clean, small, honest workflow for cross-language health-topic navigation with localized-URL discipline ('never guess localized slugs').
- **Strongest counterevidence:** Pure single-vendor directory router with no method of its own, intake description overstates scope (15 languages, job discovery, clinical thresholds), 7-day-old repo with 6 stars, 1 human, no independent adoption; the least portable of the five. Verified-only TM 1.23.
- **Existing topology overlap:** translate (basic): language conversion, different, retrieve (basic), api-call / mcp-integration (transport), web-search (basic)
- **Recommended mapping:** None.
- **Advisory forecast (verified rows):** tm 1.23, grade ungraded, maxStars 1, limits ['TM below 20: 1★ (no…
- **Recommendation:** Reject. It is an interface to one proprietary portal's directory, with no portable method, an intake description that claims functionality (15 languages, job discovery, clinical thresholds) absent from the file, and no independent evidence.
- **Decision requested:** Founder decision: reject sea-multilingual-health-navigator (no registry write). Agent recommends reject; also confirm whether the whole #2707 pack is handled uniformly (agent recommendation: defer nutrition, lab and medical-qa; reject maternal and navigator;
- **Options:** Reject; Defer with the pack
- **Independent reviewer:** Hash matches. Reject as a single-vendor directory router with an overstated description holds. I did not re-verify the 8-versus-15 language claim, but it is consistent with the README gateway table as the packet describes it.

## Reconciliation and engineering decisions

These are also on the review page. Context is in [`REPORT.md`](REPORT.md) §A and §D.

### #1984 garrytan/skillify: identity collision

- **Context:** Watcher child of the GBrain umbrella proposing gbrain's skills/skillify (v2.0.0, 'turn any raw feature into a properly-skilled, tested unit'). Registry garrytan/skillify links to gstack's skillify/SKILL.md (v1.0.0, 'codify the last successful /scrape flow into a browser-skill'): a different skill that only shares the slug.
- **Caveat:** The registry description of garrytan/skillify does not match the gstack SKILL.md it links (may need a separate correction).
- **Recommendation:** Keep open under hold (C). The gbrain skill is a new GBrain candidate, which C3 still holds; closing now would lose it.
- **Decision requested:** How to dispose of the gbrain skillify candidate.
- **Options:** A: new distinct candidate (founder picks id), held under C3 until lifted; B: decline gbrain skillify; close #1984 with rationale; C: keep #1984 open under hold pending #2276

### #1996 heygen-com/hyperframes-studio: retired upstream

- **Context:** Watcher child for the hyperframes-studio skill. Upstream removed skills/hyperframes-studio in heygen-com/hyperframes commit 6882293 (PR #5651, 2026-10-21) and folded it into a GUIDE.md; no registry record; umbrella #1823 closed.
- **Caveat:** No binding rejection exists, only an October triage recommendation (HOLD-083 founder-gated).
- **Recommendation:** Close as superseded (A). Verified upstream retirement; nothing left to admit.
- **Decision requested:** Ruling on HOLD-083 for #1996, and whether to open a separate review of the five retired hyperframes components.
- **Options:** A: close #1996 as superseded by upstream retirement; B: keep open; A + open a separate founder review of the five retired components

### #2204–#2225: 22 GBrain children with a path difference

- **Context:** 22 watcher children (2026-10-28) whose skills ARE in the registry (historical admissions), but the registry links plugin/skills/<x>/SKILL.md while the issues cite skills/<x>/SKILL.md. Same repo and skill name; twins of several were already closed (e.g. #1836, #1923). Steward's own reconciler classes path-only differences as B, not A1.
- **Caveat:** Upstream layout equivalence (skills/ vs plugin/skills/) not verified live.
- **Recommendation:** Accept path-only equivalence once verified, then Steward-close. They are not new candidates; leaving them open misstates the backlog.
- **Decision requested:** Whether a path-only layout difference counts as the same source for these 22.
- **Options:** Accept equivalence (after a live layout check) and close via Steward; Keep open until the GBrain breadth audit #2276; Treat as new candidates

### 44 held records are closure-ready (GBrain 39, Addy 4, #1957 support)

- **Context:** Rulings 2 and 3 (2026-11-15) released these for record closure with per-row proof; ruling 5 routes held children to Steward closure. Each has an exact A1 source-path proof (registry path + landing PR #2273 or support migration) in CENSUS.json; adversarial verifier upheld all (one framing corrected: #2135 is A1, not a duplicate).
- **Caveat:** founder/steward/POLICY.yaml issueHygiene.writesEnabled is false, so Steward cannot close them; this run did not hand-close them.
- **Recommendation:** Authorize a bounded Steward closure batch. Proof is ready; the only blocker is the writes switch.
- **Decision requested:** How the 44 closure-ready held records get closed.
- **Options:** Turn on issueHygiene writes for a bounded batch (founder .github/founder change); Authorize hand closure of these 44 with the prepared proof; Keep them open

### #814 zhaoxuya520/reverse-skill: router admitted, ~15 components not

- **Context:** Suite intake: the router SKILL.md is admitted (4★, TM 127.37, security-audit) via PR #2273 after founder approval 2026-10-30. Router source matches the issue exactly.
- **Caveat:** About 15 components (apk-reverse, pwn-chain, edr-bypass-re …) are not admitted; the October packet flagged dual-use content and anomalous star growth (4.6k → 43.5k).
- **Recommendation:** Close as resolved for the router; open a separate suite intake only if wanted. The admitted part is done; components are a different decision.
- **Decision requested:** Close #814 or keep it for component/suite intake.
- **Options:** Close (router admitted; components not pursued); Keep open for a component suite intake; Close and file a fresh component intake

### PR #2736: #2730 drift-sensor fix (founder merge)

- **Context:** Caps a promotion target the Unique-branch Origin gate refuses, so the Calibration Drift Gate never demands a calibration `gaia dev calibrate` rejects. 4,804 tests pass; independent review: no blocking findings; on the live registry it changes only two findings (emilkowalski/apple-design, emil-design-eng: refused 4★ → executable 3★). Proven on the fahniazz tree: main fails, fix passes.
- **Caveat:** Touches src/scripts/tests, so it is on the one-shot floor: founder merge only.
- **Recommendation:** Merge. Narrow, tested, reviewed; required for three locked candidates.
- **Decision requested:** Merge #2736.
- **Options:** Merge #2736; Request changes

