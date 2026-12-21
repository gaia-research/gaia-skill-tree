# December 2026 intake reconciliation and one-shot curation — founder report

**Date:** 2026-12-21 · **Run:** `oneshot-1882b00e5acf` · **Grant:** #2274, comment [7906480674](https://github.com/gaia-research/gaia-skill-tree/issues/2274#issuecomment-7906480674) (founder invocation, verbatim, 7-day lifetime) · **Profile:** `curation-full-pipeline@1`

The founder's invocation authorized one-shot execution for five previously L4-approved candidates, plus reconciliation and evidence gathering. This report is the record of what was done under that authority. Every delegated approval below is a **one-shot policy delegation under grant #2274**, not a human review. Machine-readable records live beside this file: [`CENSUS.json`](CENSUS.json) (one record per intake issue, with its independent verification) and [`L4_PACKET.json`](L4_PACKET.json) (Lane C evidence). The founder-facing decision list is [`L4_PACKET.md`](L4_PACKET.md), and the review surface is the private [December intake L4 decisions](https://claude.ai/artifact/7JzmPyWJpqWETVbnKBLQHE) artifact.

## Founder decisions taken today, and what remains

The founder decided all 15 cards on 2026-12-21, recorded verbatim in [`FOUNDER_DECISIONS_2026-12-21.md`](FOUNDER_DECISIONS_2026-12-21.md). Executed:
- #2736 merged.
- #2476 and #2521 rejected and closed.
- #2707: nutrition and navigator rejected; lab, medical-qa and maternal deferred. The issue stays open.
- L4 recorded on #2477 and #2438 (existing generics).
- #1984 declined and closed.
- #814 closed.
- #1996 closed after locating the upstream. The new founder review is #2740: 13 retired HyperFrames records, wider than the 5 on the card; HeyGen's widely adopted skills live in `heygen-com/skills`.
- The 22 path-only GBrain children were live-checked as equivalent: `plugin/skills/` is generated from `skills/`, adding one `when_to_use` line.
- The bounded Steward batch is PR #2741 (founder merge).

**Still yours to do or decide:**
1. Merge #2741, then run the Steward batch: at most 10 closures per run for the 43 exact A1 children, then revert the switch.
2. The 22 path-only GBrain children and #1957 are Class B, which A1 never closes even with writes on. Choose: hand closure on your say, or a code change teaching A1 about the generated plugin tree.
3. #2477: which repository is canonical for `links.github` (install mirror or source). Then build the batch and run evidence for #2477 and #2438 in standard mode.
4. #2740: the HyperFrames review.
5. Merge this report (#2742).

**All five approved candidates landed.**
- #2274 `mizchi/explainer`: 3★, TM 63.85 / B, Origin of the new fusion `verified-adaptive-explanation`.
- #2275 `timini/verify`: 1★ Awakened, TM 1.29.
- The three fahniazz `video-composition` skills: 3★, TM 105.80 / A, capped by the Origin gate.

They merged on the one-shot route as `f5a12f4d` (#2739) and `abc28258` (#2743), after #2736 (the #2730 fix) merged on your decision as `19238261`. Run closeout: [#2274 comment](https://github.com/gaia-research/gaia-skill-tree/issues/2274#issuecomment-7910471162).

## A. Reconciliation (Lane A)

### Counts

| | Baseline (Dec 21) | Observed | Note |
|---|---|---|---|
| Open issues carrying the `intake` label | 81 | **82** | 68 watcher children, 5 nonstandard records (#565, #814, #845, #1499, #1512) and 9 single or batch intakes. #845 is a standing call to contribute, not a proposal; without it the count is 81, which matches the baseline. |
| Individual proposed skills | 85 | 85 + nonstandard rows | The same 81 issues, with #2707 carrying 5 skills. #565 (7 rows) and #814 (router plus about 15 components) are multi-row records the baseline counted once. |
| Matching existing registry entries or suites | 71 | 43 exact-source children (39 GBrain, 4 Addy) + 22 GBrain children whose registry path differs (`plugin/skills/` vs `skills/`) + 6 already-admitted singles + 1 parking record | The baseline's 71 treated slug matches as matches. Source-path checking splits out the 22 path-differing records, which are **not** proven A1. |
| Source collisions | 1 | 1 | #1984 `garrytan/skillify`: gbrain's skillify (v2.0.0) vs the registry's gstack skillify (v1.0.0), two different skills sharing a slug. |
| Former named skill now support | 1 | 1 | #1957 `garrytan/gbrain-upgrade`, now an unranked support piece (`registry/support/components.json`, migration record `retiredAt 2026-12-02`). Not resurrected. |
| Approved topology pending evidence | 2 | 2 → **landed** | #2274, #2275 (§B) |
| Fresh L4 candidates | 9 | 9 | #2477, #2476, #2521, #2438, #2707 ×5 (§C) |
| Historical rejection recommendation | 1 | 1 | #1996: no binding rejection existed; the founder ruled on 2026-12-21 and it is now closed |

Method: five Sonnet census shards, each followed by an adversarial Sonnet verifier that re-read every close or collision claim. 80 of 81 records were upheld. One was corrected: #2135 is an A1 exact-path match, not a duplicate of #1981, which was an accidental closure (`steward-issue-1981-incident.json`). The lead re-verified each hand closure itself.

### Closed today (free records, hand closure under founder ruling 5)

Each closure comment cites the registry record, the source-identity proof (the record's `links.github` equals the issue's SKILL.md URL), the founder L4 row and the landing PR.

| Issue | Record | Comment |
|---|---|---|
| #1541 | `jpoutrin/create-plugin` (2★, `skill-authoring`) | [comment](https://github.com/gaia-research/gaia-skill-tree/issues/1541#issuecomment-7906759666) |
| #1832 | `yylo-dev/plan-ledger-tasks-yylo` (2★) | [comment](https://github.com/gaia-research/gaia-skill-tree/issues/1832#issuecomment-7906760601) |
| #2081 | `arcmira/find-quotes` (2★, mapped to existing `retrieve`) | [comment](https://github.com/gaia-research/gaia-skill-tree/issues/2081#issuecomment-7906761755) |
| #2082 | `theqtcompanyrnd/qt-qml-review` (3★; founder row "approve / accepted but", recorded verbatim) | [comment](https://github.com/gaia-research/gaia-skill-tree/issues/2082#issuecomment-7906762699) |
| #2083 | `cathrynlavery/diagram-design` (4★) | [comment](https://github.com/gaia-research/gaia-skill-tree/issues/2083#issuecomment-7906763557) |
| #2137 | `cis2042/product-design-harness` (1★, new generic `product-design-review`) | [comment](https://github.com/gaia-research/gaia-skill-tree/issues/2137#issuecomment-7906764850) |
| #565 | parking list, executed by the October L4 (6 of 7 admitted; `edge-model-compression` removed for a dead source, HOLD-086) | [comment](https://github.com/gaia-research/gaia-skill-tree/issues/565#issuecomment-7906765930) |

All seven were admitted by PR #2273 (merged 2026-11-02, `0aaddc21`, via `dev/yggdrasil-iv`) after the founder's 2026-10-30 L4 rulings.

### Closure-ready but held (not closed)

- **44 records:** GBrain children #1931–#1993, #1997 and #2135 (39), Addy #2008, #2013, #2014, #2015 (4), and #1957 (support). Founder rulings 2 and 3 (2026-11-15) released them for record closure with per-row proof. Ruling 5 sends held children to **Steward closure**, and `founder/steward/POLICY.yaml issueHygiene.writesEnabled` is `false`. Per-row proofs are in `CENSUS.json`. #1957's closing text must say "unranked support piece of garrytan/gbrain".
- **22 records #2204–#2225:** the skills are in the registry, but the registry links `plugin/skills/<x>/SKILL.md` while the issues cite `skills/<x>/SKILL.md`. Steward's reconciler classes path-only differences as B, not A1, and the upstream layout equivalence was not verified live. Founder decision.
- **Umbrellas #1835 (GBrain) and #2002 (Addy):** stay open. Version-only sync under existing identifiers needs a fresh human `upstream:approved` on a refreshed umbrella. GBrain new candidates and the breadth audit #2276 remain held. The Addy handle migration remains deferred, and no identifier changed.
- **#1512 Lark/Larksuite:** founder hold and investigation instructions stand (all `larksuite/cli` rows rejected for now; `open.feishu.cn` investigation only). Untouched.
- **#1984, #1996, #814:** decided by the founder on 2026-12-21 and closed: #1984 declined, #1996 superseded by upstream retirement (review #2740 opened), #814 closed with the router admitted.
- **#845** (contributor call to action) and **#1499** (one-line skills.sh automation idea) are not intake records. Left open.

Side finding (not acted on): the same upstream commit that retired `hyperframes-studio` (heygen-com/hyperframes `6882293`, PR #5651) also retired `hyperframes-core`, `-animation`, `-keyframes`, `-creative` and `-audio`. They are still registry records and `suiteComponents` of `heygen-com/hyperframes`. This is offered as an option on the #1996 card.

## B. Approved intake (Lane B, run `oneshot-1882b00e5acf`)

| Candidate | Disposition | Generic (prerequisites) | Verified evidence | TM / grade | Level | PR / merge | Published |
|---|---|---|---|---|---|---|---|
| `mizchi/explainer` (#2274) | **Accepted, landed** | new fusion `verified-adaptive-explanation` (`audience-model`, `code-explain`) | 477 stars; 100 commits, 2 human contributors | 63.85 / B | **3★**, Origin | promotion #2738, landing #2739, `f5a12f4d` | [API](https://gaiaskilltree.com/api/v1/skills/mizchi/explainer.json) · [profile](https://gaiaskilltree.com/u/mizchi/) live (3★, origin true) |
| `timini/verify` (#2275) | **Accepted, landed at the computed 1★** | new fusion `mutation-based-test-adequacy` (`automated-testing`, `verification-before-completion`) | 0 stars; 29 commits, 1 contributor | 1.29 / ungraded | **1★** Awakened (redacted, no Origin, no badge) | promotion #2737, landing #2739, `f5a12f4d` | redacted by design; generic live in `docs/graph/gaia.json` |
| `fahniazz/cartoon-3d-short` | **Accepted, landed** | existing `video-composition` (founder lock D4a) | shared host: 987 stars; 58 commits, 8 humans | 105.80 / A | **3★** (CLI refuses 4★: Origin is `heygen-com/hyperframes`, 4★, TM 171.92) | #2743, `abc28258` | live API 3★, TM 105.8, not Origin |
| `fahniazz/minecraft-shorts` | **Accepted, landed** | `video-composition` (D4b) | same host rows | 105.80 / A | **3★** | #2743, `abc28258` | live API 3★, TM 105.8, not Origin |
| `fahniazz/minecraft-story` | **Accepted, landed** | `video-composition` (D4c) | same host rows | 105.80 / A | **3★** | #2743, `abc28258` | live API 3★, TM 105.8, not Origin |

**How the run went**

1. The run was anchored on #2274 with `gaia dev oneshot plan --issue 2274 --apply`. The grant was recorded from the founder's verbatim invocation (`gaia dev oneshot grant --apply`, `oneshot:authorized`). The decision table ([comment 7906691686](https://github.com/gaia-research/gaia-skill-tree/issues/2274#issuecomment-7906691686)) makes **no new topology decision**: both fusions are the 2026-11-06 human L4 approvals, and the fahniazz mappings are the founder lock D4a–c of #2725.
2. **#2305 recovery.** The approved batches on `main` reproduce their approval digests (`6e042edf…`, `abe9620b…`) and the issue bodies are byte-unchanged. The 2026-11-06 artifacts had 30-day retention and are gone, and the evidence job's `materialize` requires an unexpired handoff. Under the grant the topology transition was re-dispatched for the unchanged body and batch (runs 50763628664, 50763632545), then the evidence transition (50764134135, 50764137831). The workflow opened the single promotion PRs #2738 and #2737 into `dev/oneshot-2274`. Nothing was fabricated and the original approvals remain the topology authority. #2305 (durable manual-mode receipts) stays open as tech debt.
3. Evidence: Stage-1 `github-stars-own` and `repo-own` rows at pinned HEADs, re-measured by an independent auditor that approved every row unchanged. The auditor could not test stargazer spikes with the allowed tools, so that is a stated limit.
4. Ingest was CLI only (`gaia dev add`, `link`, `add --named`, `evidence`, `calibrate`, `calibrate-trust-magnitude`), followed by `gaia dev docs` and the deterministic artifact set. Calibration is the computed grade ceiling. The canonical CLI refused 4★ for each fahniazz skill ("4★ Unique requires being the Origin of its own generic bucket"), so they stay at 3★.
5. Source pins: `mizchi/explainer@5ae3ddac` (`skills/explainer/SKILL.md`, sha256 `99e08996…`); `timini/agentic-verification@4efc8b9f` (`plugin/skills/verify/SKILL.md`, `c6fe8bd7…`); `fahniazz/claude-shorts-skills@e744eb1d` (cartoon `bd92d04d…`, minecraft-shorts `17b1b815…`, minecraft-story `336645c4…`).

**Evidence caveats, stated plainly**

- `timini/verify` has 0 stars and one contributor, so it lands at 1★ (Awakened): redacted, no Origin, no badge. Topology approval did not establish evidence sufficiency, and the record ranks on its evidence.
- `mizchi/explainer`: 63 of 100 commits are Claude Code co-author attribution (the `claude` account), excluded from contributors. The repository bundles five skills, so the rows are host-repository evidence.
- fahniazz: the four skills share one month-old host repository, so the rows are shared host evidence, not skill-specific validation (no divisor, per the authority map). `cartoon-3d-short` credits an MIT upstream by "Mr omi" and carries its own licence.

## C. Founder L4 decision packet (Lane C)

See [`L4_PACKET.md`](L4_PACKET.md) for one row per candidate (purpose, strongest evidence, counterevidence, overlap, mapping, advisory forecast, recommendation, exact decision), and the review page for choosing. Short version:

| Candidate | Recommendation |
|---|---|
| #2477 GoogleChrome/modern-web-guidance | Accept under existing `web-best-practices`, as a sibling of `emilkowalski/mobile-native` (4★). Confirm the canonical repository (install mirror vs source). |
| #2438 cloudflare/security-audit | Accept under existing `security-audit`, not the proposed new generic. Efficacy evidence is first-party only. |
| #2476 mcollina/fastify-best-practices | Defer: the trust case is an 11-skill host repository. If admitted, use a framework-neutral new basic generic. |
| #2521 sybil-solutions/inference-optimisation | Defer: single commit, one author, no independent hands-on evidence; the 5-week star count is a caution. |
| #2707 healthvietnam ×5 | Defer nutrition, lab-results and medical-qa; reject maternal-and-family-wellness and sea-multilingual-health-navigator. All five are thin interfaces to one proprietary MCP service, about 7 days old, with 6 stars and one human committer. The lab skill sends patient values to a third party and lacks urgent-escalation rules. Two intake descriptions overstate what the files do. No live medical service was called. |

The security research stayed within provenance, documentation and taxonomy; nothing was run against anything.

## D. Engineering and verification

| Item | PR | Status | Verification |
|---|---|---|---|
| #2730 drift sensor caps promotions that the Unique-branch Origin gate refuses (founder-gated code) | #2736 | **merged `19238261`** on the founder's decision `e-2736` (head `8dfad5cc` = reviewed `a5a4f6d6` plus a no-diff update from `main`; all checks green, including the full test job); #2730 closed | 10 new tests (4 fail without the fix, including the #2730 end-to-end repro); 4,805 steward and calibration tests pass; independent review of `2e725cc3` and of the final `a5a4f6d6` found no blocking issues. On the live registry it changes exactly two findings (`emilkowalski/apple-design`, `emil-design-eng`: a refused 2★→4★ becomes an executable 2★→3★). On the fahniazz tree, `main`'s sensor FAILS and the fix PASSES. |
| One-shot landing #2274/#2275 | #2739 | merged `f5a12f4d` | first review `changes` (missing TM stamps; required check failed), fixed with `gaia dev calibrate-trust-magnitude`; re-review `approve` on `3bc702ee` (marker 7907986595); every check green; `merge-check --final` `authorized: true`, route one-shot. `main` readback: `build_docs.py --check` up to date. |
| Bounded Steward closure batch (founder decision a-held-closures) | #2741 | open, founder merge | A1 only, cap 10 per run, decision record; test fixtures pin their own policy state; 1,054 issue-hygiene tests pass; independent review: no blocking findings, and a dry-run reconcile shows A1 would close exactly the 43 named issues. |
| This report and the founder decision record | #2742 | founder merge | — |

**Merge authorization receipts:** #2739: gate receipt `{"authorized": true, "route": "one-shot", "final": true, "headSha": "3bc702ee…", "grantIssue": 2274, "grantCommentId": 7906480674, "reviewer": "sonnet-reviewer-1882-a", "executor": "opus-lead-oneshot-1882b00e5acf", "evaluatedAt": "2026-12-21T09:59:15Z"}`. #2736 was merged on the founder's explicit decision `e-2736` at an independently reviewed head with green checks (no admin bypass).

**#2732 (`pull_request_target` startup failure):** still unresolved. The unattended auto-merge workflow did not run, so the documented `merge-check --final` route was used (§XIII).

**Evidence limitations:** stargazer-timeline spike checks were not possible with the read-only tools available. The fahniazz and mizchi rows are host-repository rows. Health and security candidates were researched within the stated restrictions.

**Rollback:** `git revert -m 1 f5a12f4d` (landing A), `git revert -m 1 19238261`, then `gaia dev docs`; for the fahniazz landing, revert its merge commit the same way.

## E. Execution economics

- **Lead (Opus):** governance reading, the #2305 and #2730 analysis, the #2730 fix, every registry write, closures, PRs and the report. Expensive reasoning was used where a wrong call is costly: authority boundaries (grant scope, ruling 5 versus the Steward switch, the floor) and the Origin-gate semantics of the fix.
- **Sonnet:** 5 census shards and 5 Lane C researchers, each followed by an independent adversarial verifier (20 workflow agents), one independent evidence auditor, and independent reviewers for #2736 and #2739.
- **Haiku:** not used. The mechanical work was either CLI calls the lead ran directly or required judgment about source identity, where a cheaper model was likely to cost a redo.
- **Usage data:** the census and research workflow reported 2,990,332 subagent tokens across 20 agents (349 tool uses, about 6 minutes wall time). Per-agent figures for the other subagents are in their task notifications and are not totalled here. No cost figure is given: none came from canonical `gaia-research/skill-cost`.
- **Efficiency next time:** the GBrain census shards could be one family-level check (the 22 path-differing records share one structure), and the TM stamping step (`calibrate-trust-magnitude`) belongs in the ingest playbook. Missing it cost one CI round and one re-review here.
