# Steward issue hygiene: fresh census and pilot readiness (2026-11-23)

Read-only. No issue was commented on, closed or edited by this work. `issueHygiene.writesEnabled` is still `false` on `main`; this PR changes no policy, registry or workflow. The Steward policy (A1-A5, ruling #10) is ratified. Ratification is not the deployment gate, and nothing here turns writes on.

## 1. Fresh census (canonical collector, unmodified)

`python scripts/steward_issue_census.py --repo gaia-research/gaia-skill-tree --out .gaia/steward/inputs/github-issues.json --baseline-state empty-store`, run 2026-11-23T07:13:35Z, 13 s, exit 0, authenticated (`auth: token`). The census file is gitignored; its SHA-256 is `4d0979b5ca064eaf…`.

| Evidence | Result |
|---|---|
| Open issues | **259 listed = 259 expected** (`openIssuesCount` metadata equals `listedItems`); 7 pull requests excluded, so **252 open issues** in the reconciliation. Paginated 7/7 pages, plus 3 confirm pages (the second walk agrees). |
| Closed history | all-time closed-issue count **733, verified** by the independent `search/issues` cross-check; `completeness.closed.complete = true`; 84 rows in the 30-day window. |
| Closed umbrellas | read **by label** (`upstream:release`, `upstream:bootstrap`), 2 pages, **no age window**, `complete = true`. This is not the 30-day substitute. |
| Identity and freshness | `repo = gaia-research/gaia-skill-tree`; `fetchedAt` is the run time; reconcile accepted it as `complete` with 0 not-evaluated items. |
| Registry and workflows | local checkout at `main` 5e9e12d7; workflow listing `complete`; `a5Disabled: []` so A5 stays Class B/C. |

The closed-issue baseline was seeded (`empty-store`: no prior artifact is retrievable in this Cloud environment). It is a diagnostic written only after the whole census proved complete, and it gates no write. It is not proof of completeness; the live count cross-check above is.

Reconciliation: `scripts/steward_issue_reconcile.py` against that census, manifest `f00822a63781`: `census complete`, **48 proven closures held as debt** (`issueHygiene.writesEnabled is false`), 0 plans, 0 founder questions.

## 2. Against the 81-record baseline and the 48 prepared rows (no reclassification)

| Question | Answer |
|---|---|
| Of the 48 prepared A1 rows, how many now qualify for an executable A1 action? | **47.** All 47 are still open, byte-identical to their prepared snapshot (body SHA and `updatedAt` match), and the canonical reconciler independently re-proves each as `A1-child-curated` (`confidence: proven`). |
| Held? | **1: #1925** is no longer open. It was closed by the A1 rule at 2026-11-23T01:28:12Z (see §3). |
| A new executable row outside the 48? | **1: #2020**, A2 (`obra/superpowers`, umbrella for **v7.0.1**, registry is at v7.0.1). The baseline had it as "requires approved version synchronization" for v7.0.2. Not in the pilot: the rule proves the umbrella's own version is synced, but closing it is a Superpowers decision tied to the unapproved v7.0.2. It stays with the founder, and I did not reclassify it. |
| Baseline rows already changed or closed | **2 of 81 closed since the 2026-11-21 verification: #1925 (A1) and #2229 (Matt Pocock umbrella, A2).** The other 79 are open with body digests unchanged. |
| Held rows | The 26 explicitly held, 4 registry-reconciled, 1 structural, 1 founder-decision rows are unchanged: #1833 / #1835 / #2002 / #2227 still held (founder locks Q-08ecd62d and Q-bfd37238, `upstream-needs-info-hold`, `registry-version-differs`). |
| Newly detected contradictions | **None new.** Both HIGH-PRIORITY `closeout-discrepancy` items are the known ones and are preserved, not reconciled: closed umbrella #1796 `ruvnet/agentdb` v3.41.2 (`registry-behind-closure`, registry v3.10.0) and #1823 `heygen-com/hyperframes` v0.8.207 (`unfinished-children:1`). |

## 3. Finding to acknowledge: two closures already happened

Two baseline issues were closed about six hours before the census, by the founder's own account, using the Steward closure marker:

| Issue | Rule | Closed (UTC) | Evidence on GitHub |
|---|---|---|---|
| #2229 `mattpocock/skills → v1.3.2` | A2-umbrella-synced | 2026-11-23T01:27:51Z | marker comment `gaia-steward-closure:upstream-release:mattpocock/skills@v1.3.2:2b0e0834`, `state_reason: completed` |
| #1925 `[intake] garrytan/article-enrichment` | A1-child-curated | 2026-11-23T01:28:12Z | marker comment `gaia-steward-closure:upstream-candidate:garrytan/gbrain:article-enrichment:99279ff9`, cites manifest `d36e6eff`, Q-bfd37238, the registry record and a preserved-payload digest |

- Neither appears in any commit or PR on `main`, so the work was done outside the repo (consistent with the documented throwaway-checkout pilot procedure). I did not perform or request them.
- **Independently verifiable from GitHub:** marker, closing event, `completed` reason, closer identity (`mbtiongson1`), no reopen.
- **Not independently verifiable from the repo:** the receipts (`.gaia/steward/issue-hygiene/receipts/*.jsonl`) are gitignored and local, and the closing comment does not carry `stewardOwner` or `worker`, which the policy requires on every receipt. **The attribution requirement can currently be checked only by whoever holds that checkout.** Before any further closure, the pilot receipts should be preserved somewhere reviewable (for example attached to the pilot PR or report) and the `stewardOwner` / `worker` values recorded verbatim.
- Net effect: these two closures are consistent with the A1/A2 allowlist (the census re-proves the same class of rows). Whether they count as "the pilot" is the founder's call; this report treats them as already-executed live closures and gives a new, disjoint set below.

## 4. Pilot readiness: exact IDs

Recommended first pilot, **3 A1 closures**, all `garrytan/gbrain` children under umbrella #1835, covered by the 2026-11-15 ruling for the 67 baseline `garrytan/*` children (Q-bfd37238: "Close the children whose skill is in the registry, each with per-row proof and a receipt"):

| Issue | Candidate | Registry record | Proof |
|---|---|---|---|
| #1926 | `garrytan/ask-user` | `registry/named/garrytan/ask-user.md` (`status: named`, 2★) | evidence `…/gbrain/blob/main/skills/ask-user/SKILL.md`; record `links.github` = `…/blob/v0.60.474.0/skills/ask-user/SKILL.md` |
| #1929 | `garrytan/brain-ingest-gate` | `registry/named/garrytan/brain-ingest-gate.md` | same pattern |
| #1930 | `garrytan/brain-link-discipline` | `registry/named/garrytan/brain-link-discipline.md` | same pattern |

**Independent proof (re-derived without the reconcile code, over all 47):** parsed each issue body (suggested id and evidence URL) and each registry file's `links.github`. The repo, owner and file path are an exact match for **47 / 47**. The git ref differs for 47 / 47 (`main` vs a release tag or version): the rule explicitly tolerates this, and it is shown on every closing comment (`ref-differs`). All 47 registry records have `status: named`, and none of the 47 is a pull request. The three pilot records (and `garrytan/gbrain`) contain no `frozen` marker; I did not grep the other 44. **Live re-read at 2026-11-23T07:29Z** of all 47 plus #1926/#1929/#1930 again: open, not locked, `updatedAt` equal to the census, 0 comments, timeline events limited to `labeled` (reactions were not inspected); no reopen or objection history.

**Not in the pilot, and why:** the 4 `addyosmani/agent-skills` A1 rows (#2008, #2013, #2014, #2015) are proven but sit under Q-2568173e ("migration of published addy-osmani/* identities is deferred"), so they follow after the gbrain pilot. #2020 per §2.

### How to run it (existing procedure, no new tooling)

Authorization lives with the founder. This is the documented throwaway-checkout pilot from the `gaia-steward-issue-hygiene` skill, not a new procedure:

1. Copy the checkout to a throwaway directory. In that copy only, set `issueHygiene.writesEnabled: true` and `maxClosuresPerRun: 3`. Do not commit the edit.
2. Refresh the census (so every re-read gate is fresh), then:
   ```
   python scripts/steward_issue_reconcile.py --apply-closures \
     --receipts .gaia/steward/issue-hygiene/receipts/pilot-2026-11-23.jsonl --i-understand-writes \
     --repo gaia-research/gaia-skill-tree --max-closures 3 \
     --steward-owner "<accountable Steward owner>" --worker "<this worker>"
   ```
3. Verify each closure: the receipt names `stewardOwner` and `worker`, `before: open`, `after: closed`, the exact proof; the closing comment's marker is present once; the issue is `completed`. The executor re-reads the live issue and refuses with `stale-skip` on any change. Then **preserve the receipts file**.

The executor already enforces the A1-A5 allowlist, attribution (exit 2 / `attribution-missing`), at most 10 closures a run and 25 an hour, live re-read with `expectedSnapshot`, reopened-issue respect, and a record-before-call budget. No code change was needed or made.

## 5. After a successful pilot

To let the existing bounded Steward executor continue passes without a decision per issue, the only change is the committed policy switch: `founder/steward/POLICY.yaml` `issueHygiene.writesEnabled: false → true` (the ratified record already exists, and `maxClosuresPerRun` stays 10). That edit is **not prepared as a PR here**: merging it is itself the activation, so it should be opened by the founder, or by the lead on explicit instruction, once the pilot receipts are verified. The remaining A1 backlog at that point is 44 gbrain/agent-skills children, plus #2020 and the held rows, which stay held by their own locks.

## 6. Limits of this evidence

- The census, reconciliation and independent re-derivation were run in an ephemeral Cloud container; the artifacts under `.gaia/` and the scratchpad are not committed. They can be reproduced with the commands above; the census SHA-256 and manifest `f00822a63781` identify this run.
- Independent review by `pi-reviewer` (Terra) was not available in Cloud; none was substituted.
