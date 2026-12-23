# Founder decisions — 2026-12-21

Fifteen choices, saved by the founder on the [December intake L4 decisions](https://claude.ai/artifact/7JzmPyWJpqWETVbnKBLQHE) page between 17:39:53 and 17:44:54 (founder local time, UTC+8), and also pasted into the campaign session as the page's copy-as-JSON output. The 15 saved `choices/*` documents (read back with `db_list`) and the pasted JSON agree card for card. Recorded verbatim below before any action is taken on them. A choice approves only what its card states.

```json
{
 "page": "December intake L4 decisions",
 "snapshot": "2026-12-21",
 "choices": [
  {"id": "l4-2477", "decision": "L4 for #2477: topology and which repository is canonical (install mirror vs source).", "choice": "Accept: map to web-best-practices (sibling)", "note": "", "savedAt": "12/21/2026, 5:39:53 PM"},
  {"id": "l4-2476", "decision": "L4 for #2476: admit now (and generic id) or defer.", "choice": "Reject", "note": "", "savedAt": "12/21/2026, 5:40:51 PM"},
  {"id": "l4-2521", "decision": "L4 for #2521: admit now as a new basic generic, map under performance-tuning, or defer.", "choice": "Reject", "note": "", "savedAt": "12/21/2026, 5:41:10 PM"},
  {"id": "l4-2438", "decision": "L4 for #2438: confirm mapping to security-audit (vs the proposed new generic) and pin.", "choice": "Accept: map to existing security-audit", "note": "", "savedAt": "12/21/2026, 5:41:21 PM"},
  {"id": "l4-2707-nutrition-and-diet-planner", "decision": "Founder decision: defer #2707 candidate nutrition-and-diet-planner (no registry write, no new generic) pending independent adoption and validation evidence, or reject outright as a vendor funnel? Agent recommends defer; no admission option is recommended.", "choice": "Reject", "note": "", "savedAt": "12/21/2026, 5:41:36 PM"},
  {"id": "l4-2707-lab-result-interpreter", "decision": "Founder decision: defer lab-result-interpreter (no registry write) pending independent clinical validation, privacy terms and a corrected description, or reject outright? Agent recommends defer; if the founder prefers a hard line on patient-data-to-third-party skills, reject is defensible.", "choice": "Defer", "note": "", "savedAt": "12/21/2026, 5:42:50 PM"},
  {"id": "l4-2707-medical-qa-research", "decision": "Founder decision: defer medical-qa-research pending independent evidence (and, if it later qualifies, map to existing generic question-answer) or reject? Agent recommends defer; no new generic requested.", "choice": "Defer (later map to question-answer)", "note": "", "savedAt": "12/21/2026, 5:42:54 PM"},
  {"id": "l4-2707-maternal-and-family-wellness", "decision": "Founder decision: reject maternal-and-family-wellness (no registry write) or defer with the others? Agent recommends reject on scope/accuracy grounds; founder may downgrade to defer for a uniform pack decision.", "choice": "Defer with the pack", "note": "", "savedAt": "12/21/2026, 5:43:00 PM"},
  {"id": "l4-2707-sea-multilingual-health-navigator", "decision": "Founder decision: reject sea-multilingual-health-navigator (no registry write). Agent recommends reject; also confirm whether the whole #2707 pack is handled uniformly (agent recommendation: defer nutrition, lab and medical-qa; reject maternal and navigator;", "choice": "Reject", "note": "", "savedAt": "12/21/2026, 5:43:06 PM"},
  {"id": "a-1984", "decision": "How to dispose of the gbrain skillify candidate.", "choice": "B: decline gbrain skillify; close #1984 with rationale", "note": "", "savedAt": "12/21/2026, 5:43:27 PM"},
  {"id": "a-1996", "decision": "Ruling on HOLD-083 for #1996, and whether to open a separate review of the five retired hyperframes components.", "choice": "A + open a separate founder review of the five retired components", "note": "where are the skills? heygen is widely adopted. May be a renamed repo or something else. find thhe upstream first.", "savedAt": "12/21/2026, 5:44:16 PM"},
  {"id": "a-gbrain-wave", "decision": "Whether a path-only layout difference counts as the same source for these 22.", "choice": "Accept equivalence (after a live layout check) and close via Steward", "note": "", "savedAt": "12/21/2026, 5:44:16 PM"},
  {"id": "a-held-closures", "decision": "How the 44 closure-ready held records get closed.", "choice": "Turn on issueHygiene writes for a bounded batch (founder .github/founder change)", "note": "", "savedAt": "12/21/2026, 5:44:31 PM"},
  {"id": "a-814", "decision": "Close #814 or keep it for component/suite intake.", "choice": "Close (router admitted; components not pursued)", "note": "", "savedAt": "12/21/2026, 5:44:45 PM"},
  {"id": "e-2736", "decision": "Merge #2736.", "choice": "Merge #2736", "note": "", "savedAt": "12/21/2026, 5:44:54 PM"}
 ]
}
```

## What each choice authorizes, and what it does not

| Card | Executed by the campaign | Not authorized by this choice |
|---|---|---|
| l4-2477 | L4 topology recorded on #2477: named `GoogleChrome/modern-web-guidance` under existing `web-best-practices`, sibling of `emilkowalski/mobile-native`. | Choosing the canonical repository (install mirror vs source) was part of the question but not answered: it stays open. Evidence approval, ingest, rank. |
| l4-2438 | L4 topology recorded on #2438: named `cloudflare/security-audit` under existing `security-audit`, no new generic. | Evidence approval, ingest, rank, pin choice beyond the recorded SHA. |
| l4-2476, l4-2521 | Rejected; intake issues closed as not planned with the rationale. | — |
| #2707 (5 cards) | Recorded per candidate on #2707: reject nutrition-and-diet-planner and sea-multilingual-health-navigator; defer lab-result-interpreter, medical-qa-research (later question-answer) and maternal-and-family-wellness (with the pack). The issue stays open for the three deferred candidates. | Any registry write. |
| a-1984 | gbrain `skillify` declined; #1984 closed with the rationale. The registry's gstack `garrytan/skillify` is unchanged. | Any change to the gstack record or its description. |
| a-1996 | Before closing, find the upstream as the note asks (renamed repository or new location); then close #1996 as superseded and open a separate founder review issue for the five retired components. | Freezing, demoting or removing any hyperframes record. |
| a-gbrain-wave | Live layout check of `garrytan/gbrain` (`skills/` vs `plugin/skills/`); if equivalent, the 22 join the Steward closure batch. | Hand closure; new GBrain candidates; #2276. |
| a-held-closures | A founder-gated PR that turns `issueHygiene.writesEnabled` on for a bounded batch (the 44 plus the 22 if equivalence holds). Closures run through `gaia-steward-issue-hygiene` only after the founder merges it. | Merging the policy PR; any closure before it merges. |
| a-814 | #814 closed: router admitted, components not pursued. | — |
| e-2736 | Merge #2736 with a merge commit, at a head that passed independent review and required checks. | — |
