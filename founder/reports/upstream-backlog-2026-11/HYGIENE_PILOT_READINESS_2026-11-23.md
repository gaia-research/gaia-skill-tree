# Steward issue hygiene: fresh census and issue-bound pilot readiness (2026-11-23)

Read-only. No issue was commented on, closed or edited by this work. `issueHygiene.writesEnabled` is still `false` on `main`. This PR adds one read-only action emitter, its tests and this report; it changes no policy, registry or workflow.

**Corrections to the first revision of this report (the earlier text was wrong on these):**

1. `--max-closures 3` is a **cap, not an issue-ID allowlist**: `steward_issue_reconcile.py --apply-closures` closes the first N proven plans in manifest order. A pilot is now bound to named issues (section 5).
2. The four `addyosmani/agent-skills` children are **released for exact-proof closure** by the 2026-11-15 Ruling 3 (section 4). I wrongly said they waited on the identity hold.
3. #1925 and #2229 were not unexplained: they were an **authorized 2-issue pilot** (section 3).
4. #2020 (A2 on `main`) is not executable (section 2).

## 1. Fresh census (canonical collector, unmodified)

`python scripts/steward_issue_census.py --repo gaia-research/gaia-skill-tree --out .gaia/steward/inputs/github-issues.json`, last run **2026-11-23T08:30:57Z**, exit 0, authenticated. The census file is gitignored.

| Evidence | Result |
|---|---|
| Open issues | **252 open issues** (261 listed items less 9 pull requests, the two newest being #2493 and #2494). The listing count equals the expected `openIssuesCount`; paginated plus a confirm walk. |
| Closed history | all-time closed count **733, verified** by the independent `search/issues` cross-check; `completeness.closed.complete = true`. |
| Closed umbrellas | read **by label** (`upstream:release`, `upstream:bootstrap`), **no age window**, `complete = true`. |
| Identity and freshness | `repo = gaia-research/gaia-skill-tree`; reconcile accepted it as `complete`, 0 not-evaluated. |
| Reconciliation | manifest `30ce46cd47fa`: **48 proven closures held as debt** (47 `A1-child-curated` + 1 `A2-umbrella-synced`, see #2020 below). |

## 2. The 81-record baseline and the 48 prepared rows (no reclassification)

- **47 of the 48 prepared A1 rows are executable** and byte-identical to their prepared snapshot. The 48th, #1925, was closed by the pilot in section 3.
- 2 of the 81 baseline rows have closed since the 2026-11-21 verification: #1925 (A1) and #2229 (A2). The other 79 are open with unchanged body digests, and the held, reconciled, structural and decision rows keep their status and locks.
- **#2020 is not executable, despite `main` reconciling it as A2.** `main`'s reconcile treats the Superpowers umbrella (v7.0.1) as synced, but the hardened pilot gate on the unmerged `dev/steward-continuation-2026-11-23` (commit `2e7087d76`) reports it fails closed as class B `legacy-component-add-unresolved` (a legacy `componentAdds` identity guard that `main` lacks). It is also tied to the unapproved v7.0.2. **Do not close #2020 with `main`'s executor.** This is a false-positive A2 on `main` that the dev branch fixes.
- No new contradictions. The two known HIGH-PRIORITY closed-umbrella discrepancies (#1796 `ruvnet/agentdb`, #1823 `heygen-com/hyperframes`) are preserved, not reconciled.

## 3. Existing closures #1925 and #2229: authorized, receipts not recoverable from here

- **Authority:** `founder/steward/decisions/steward-issue-hygiene-pilot-2026-11-23.json` (on `dev/steward-continuation-2026-11-23`, not yet on `main`) records the founder directive on PR #2491 (comment 7086954155): *"Authorize a live pilot of up to two A1/A2 issue closures after independent Terra verification. Stop on any failed proof or unexpected outcome. Broader activation requires separate authorization."* `writesEnabled` stays false globally.
- **Execution:** the handover `founder/handovers/2026-11-23-steward-continuation-checkpoint.md` (same branch) records one canonical run of `steward_issue_reconcile.py --apply-closures`: #2229 (A2-umbrella-synced) closed `completed`, comment 7089159651; #1925 (A1-child-curated) closed `completed`, comment 7089164073. It records `receiptProblem(rec, action) == None` for both rows in `.gaia/steward/issue-hygiene/receipts/pilot-2026-11-23.jsonl`, a shared pilot budget count of 2, and `POLICY.yaml` untouched. Both slots are consumed.
- **Receipts, recoverability:** the receipts file lives in `.gaia/` on the Steward host named in the handover ("Termux host"). I looked for it everywhere reachable from Cloud: the repository (no tracked receipts), the `steward/ledger` and `dev/steward-continuation-2026-11-23` branches, and Actions artifacts (`steward-receipts` artifacts exist only for 2026-11-21 and 2026-11-22, before the closures; none after). **It is not recoverable from GitHub or CI.** What GitHub does preserve and anyone can verify: the marker comments, the `completed` close events, the closer identity (`mbtiongson1`), no reopen, and umbrella #1835 untouched. **Action for the founder: copy `pilot-2026-11-23.jsonl` off that host and keep it (record its SHA-256 here) before any further run on it.** The new pilot below uses a different receipts name so the two cannot collide.
- Closing a child fires `Upstream Close Children`. For #1925 and #2229 it ran and concluded success (it was gated on `vars.STEWARD_ISSUE_HYGIENE_V2 == 'true'`, so that variable appears to be set now; repository variables are not readable from Cloud, so this is an inference). I did not inspect its steps beyond the conclusion; #1835 shows no activity from it.

## 4. The Addy Osmani ruling

`issue-question-q-2568173e.json`, Ruling 3 (2026-11-15, B. Records and version sync, migration still deferred): *"Close the four children with proof, sync the version under the existing identifiers."* The released scope is exactly #2008, #2013, #2014, #2015 for **A1 proof-based reconciliation only**, plus version-only sync under existing identifiers with fresh human umbrella approval. **Handle migration (`addy-osmani` to `addyosmani`) and published-ID renames remain held.**

Consequences: the four children are eligible (they are among the 47). Closing one changes no identifier, registry, user-tree or published surface. They are not in this pilot only to keep it to one family; a later authorization may include them without any identity step. #2002 (the umbrella) stays open and held.

## 5. Pilot: three exact issue-bound actions

**Why not `--max-closures 3`:** it takes the first three proven plans in manifest order, so any newly proven lower-numbered row would take a slot silently. `scripts/steward_issue_pilot_actions.py` (new, read-only) builds the actions with the canonical `reconcile`, `planClosures` and `closureAction` for **exactly the named issues**. It binds **A1 child closures only** (an A2 umbrella such as #2020 is refused even if `main` proves it), and refuses, writing nothing, if any named issue has no proven plan, an issue repeats, more are named than `maxClosuresPerRun`, `--repo` is not the census repository, or the census is not complete and fresh. The existing executor then performs each action: `steward_issue_close.py` closes exactly `params.issue` and nothing else.

| Issue | Key | Rule | `closureSha8` | `itemSha256` (prefix) |
|---|---|---|---|---|
| #1926 | `upstream-candidate:garrytan/gbrain:ask-user` | A1-child-curated, `completed` | `368ab342` | `c868e9071e6a855c` |
| #1929 | `upstream-candidate:garrytan/gbrain:brain-ingest-gate` | A1-child-curated, `completed` | `38ff0e0a` | `f8a08e21de73e40a` |
| #1930 | `upstream-candidate:garrytan/gbrain:brain-link-discipline` | A1-child-curated, `completed` | `3fee4c8d` | `a38ba9bb4956ed45` |

Both digests are independent of unrelated census churn, and were identical across my 08:28Z and 08:30Z emissions, so they can be compared at execution time. Proof is the exact repo and file match of the candidate evidence URL to `links.github` of `registry/named/garrytan/<slug>.md` (git ref differs: `main` vs release tag, which the rule tolerates, shown on each closing comment as `ref-differs`), under founder authority Q-bfd37238 (2026-11-15: close the baseline `garrytan/*` children whose skill is in the registry, each with per-row proof and a receipt; new candidates, #2276, skip-child-gate, trust/rank stay held).

**Evidence gathered now (no write to GitHub):**
- Fresh census 2026-11-23T08:30:57Z, complete (section 1).
- **Executor gate:** in a throwaway copy with `writesEnabled: true` and the fresh census, `executor.gateClosure` returned the re-derived plan (A1, `completed`) for all three actions, with no forge built. The gate itself re-checks the closure authority record, rule allowlist, per-run and hourly budgets, receipt path, census freshness and repository, and the manifest, closure and item digests.
- **Live re-read, 08:31Z:** all three open, unlocked, `updatedAt` equal to the census (2026-09-23), 0 comments; timeline events are `labeled` plus `cross-referenced`. The cross-references come from this PR's text mentioning the numbers; I observed that they did **not** move `updatedAt`. Re-census immediately before execution regardless.

**To run it (founder-authorized, at execution time; the actions are bound to the census they were built from and go stale after 6 hours, so emit them immediately before):**

```
python scripts/steward_issue_census.py --repo gaia-research/gaia-skill-tree
python scripts/steward_issue_pilot_actions.py --issue 1926 --issue 1929 --issue 1930 \
    --repo gaia-research/gaia-skill-tree --receipts pilot-b-2026-11-23.jsonl
# compare each printed itemSha256 and closureSha8 with the table above; stop on any difference, then, per issue:
python scripts/steward_issue_close.py --action .gaia/steward/pilot/ACTION-<N>.json \
    --repo gaia-research/gaia-skill-tree --run-id pilot-b-2026-11-23 \
    --steward-owner "<accountable Steward owner>" --worker "<this worker>"
```

Run in a throwaway checkout whose copy of `POLICY.yaml` has `issueHygiene.writesEnabled: true` (never committed), one action at a time, stopping at the first outcome that is not `closed`. **Before the first closure, copy the original `pilot-2026-11-23.jsonl` into that checkout's `.gaia/steward/issue-hygiene/receipts/`:** `main`'s executor has no `--pilot-decision` gate and a fresh checkout has an empty budget, so the earlier 2-closure cap is not enforced by tooling here. The new cap is the authorization itself (exactly these three issue-bound actions); carrying the old receipts makes the hourly budget and the already-recorded check see #1925 and #2229. The executor refuses without both attribution values (exit 2, `attribution-missing`) and reserves the closure budget before the forge is called.

**Verification after each closure:** the receipt in `pilot-b-2026-11-23.jsonl` has `outcome: closed`, `stewardOwner` and `worker`, `before` open and `after` closed, the exact proof; the marker comment appears once; the issue is `completed`; the parent umbrella #1835 is untouched. **Durable receipts:** copy `pilot-b-2026-11-23.jsonl` (and `pilot-2026-11-23.jsonl`) out of the throwaway checkout, record both SHA-256 values in this report's record, and attach the files to the pilot PR or commit them verbatim; `.gaia/` is gitignored and does not survive the container.

**Executor version.** The commands above use `main`'s executor. The earlier pilot ran from the hardened, unmerged `dev/steward-continuation-2026-11-23` (a `--pilot-decision` gate, a git-common-dir shared budget, strict stop on any non-`closed` outcome, the #2020 identity guard). I have not run my emitter against that branch's `gateClosure`; if the founder prefers the hardened path, merge it first and re-validate the emitter's output there.

## 6. Authorization needed

The 2026-11-23 pilot decision capped live closures at two and states broader activation needs separate authorization. Running these three therefore needs a **new, separate authorization**: closures #1926, #1929, #1930 only, by the procedure above, stopping on any failed proof or unexpected outcome, with a named owner and worker. After a verified pilot, flipping `issueHygiene.writesEnabled` is a separate decision; it is not prepared as a PR (merging it is the activation).

## 7. Independent review

Independent Terra review through the central `pi-reviewer` route could not be obtained: that route is not reachable from this Cloud environment (no `pi` binary, no credentials), and a Claude reviewer would be a self-review. Nothing was substituted. Reviewer packet for the external Terra run: head `ec1ca3d8…` plus the commit that carries this revision; check (1) `steward_issue_pilot_actions.py` binds only to the named issues and refuses all-or-nothing, (2) it composes `reconcile`/`planClosures`/`closureAction` unchanged and never builds a forge, (3) `tests/steward/issuehygiene/test_pilot_actions.py` (4 tests; run with `PYTHONPATH=src:. python -m pytest tests/steward/issuehygiene/test_pilot_actions.py`), (4) every claim in this report against the census, executor docs and decision records cited.
