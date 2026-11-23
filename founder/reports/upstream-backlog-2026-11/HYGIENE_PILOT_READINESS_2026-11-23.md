# Steward issue hygiene: fresh census and issue-bound pilot readiness (2026-11-23)

Read-only. No issue was commented on, closed or edited by this work. `issueHygiene.writesEnabled` is still `false` on `main`. This PR adds one read-only action emitter, an exact-ID pilot gate in the canonical executor (inert until the founder decides a record that is committed open), their tests and this report; it changes no policy, registry or workflow, and no production variable.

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

**Authorization is at the executor, not the emitter (Terra review of de8b59fe, BLOCKER).** A cap, an operator-supplied action list and a temporary `writesEnabled` are not an exact-ID gate. The executor now carries one (`PILOT_SPECS` in `src/gaia_cli/steward/issuehygiene/executor.py`, `--pilot-decision steward-issue-hygiene-pilot-b-2026-11-23`): it admits only the three `(key, issue)` pairs below, `A1-child-curated` only, repository `gaia-research/gaia-skill-tree` only, into the pinned receipts file `pilot-b-2026-11-23.jsonl`, and it needs the founder record `founder/steward/decisions/steward-issue-hygiene-pilot-b-2026-11-23.json` to be `decided` with resolution `approved`. That record is committed **open**, so every closure refuses until the founder decides it; `issueHygiene.writesEnabled` is never read for a pilot and never changed. The earlier two-closure pilot (`steward-issue-hygiene-pilot-2026-11-23`, on the unmerged `dev/steward-continuation-2026-11-23`) is not authority for these three.

| Issue | Key | Rule | `closureSha8` | `itemSha256` (prefix) |
|---|---|---|---|---|
| #1926 | `upstream-candidate:garrytan/gbrain:ask-user` | A1-child-curated, `completed` | `368ab342` | `c868e9071e6a855c` |
| #1929 | `upstream-candidate:garrytan/gbrain:brain-ingest-gate` | A1-child-curated, `completed` | `38ff0e0a` | `f8a08e21de73e40a` |
| #1930 | `upstream-candidate:garrytan/gbrain:brain-link-discipline` | A1-child-curated, `completed` | `3fee4c8d` | `a38ba9bb4956ed45` |

Both digests are independent of unrelated census churn, and were identical across my 08:28Z and 08:30Z emissions, so they can be compared at execution time. Proof is the exact repo and file match of the candidate evidence URL to `links.github` of `registry/named/garrytan/<slug>.md` (git ref differs: `main` vs release tag, which the rule tolerates, shown on each closing comment as `ref-differs`), under founder authority Q-bfd37238 (2026-11-15: close the baseline `garrytan/*` children whose skill is in the registry, each with per-row proof and a receipt; new candidates, #2276, skip-child-gate, trust/rank stay held).

**Evidence gathered now (no write to GitHub):**
- Fresh census 2026-11-23T08:30:57Z, complete (section 1).
- **Executor gate:** in a throwaway copy with `writesEnabled: true` and the fresh census, `executor.gateClosure` returned the re-derived plan (A1, `completed`) for all three actions, with no forge built. The gate itself re-checks the closure authority record, rule allowlist, per-run and hourly budgets, receipt path, census freshness and repository, and the item and closure/preserved digests. These digests are not a whole-manifest binding: unrelated census churn is tolerated, which is why the pilot's own exact-pair spec exists.
- **Live re-read, 08:31Z:** all three open, unlocked, `updatedAt` equal to the census (2026-09-23), 0 comments; timeline events are `labeled` plus `cross-referenced`. The cross-references come from this PR's text mentioning the numbers; I observed that they did **not** move `updatedAt`. Re-census immediately before execution regardless.

**Executor gate for a pilot (all fail closed; tested in `tests/steward/issuehygiene/test_pilot_gate_exact.py`):**
- **Scope is bound to the approval.** The approved record must carry the line `pilot-spec-sha256: <digest of PILOT_SPECS[id]>`, so approving the record authorizes exactly the reviewed pairs, rule, repository, cap and receipts file; changing any of them in code refuses until the founder decides again. The committed record is `open` and already carries today's digest.
- **Shared, durable, transactional accounting.** A checkout-local file or a git-common-dir file is not shared by independent clones or hosts, so neither is used. The ledger is the ref `steward/pilot-<id>` on the existing Steward evidence store (`GitEvidenceStore`: append-only, fast-forward-push compare-and-swap, no force, no lock service, writes read back). Per pair: `reserved-<n>.json` (taken before the forge is called, in the same compare-and-swap that checks the cap), `closed.json`, `abandoned-<n>.json`. A pair with `closed.json` is refused on every host (replay, reopened issue); the cap counts distinct pairs, so two hosts racing for the last slot cannot both win (tested with two clones and a barrier); the original `pilot-2026-11-23.jsonl` is untouched.
- **Ambiguous attempts recover without releasing a slot.** An attempt with no `closed` and no `abandoned` blocks a new attempt for that pair. `steward_issue_close.py --pilot-recover` resolves it from live GitHub only: closed with its marker, record `closed`; open with no marker, write `abandoned` so a retry is allowed (same pair, same slot); open with a marker, or anything unreadable, refuses (a founder decision).
- **Forge target is bound at the trusted boundary.** The forge must state `repo` equal to the pilot repository (a forge that states none is refused for a pilot, direct library calls included), and the live issue URL must agree.
- **Authenticated collection.** The census must say `closedHistory.auth == "token"`, `provider == "gh-api"` and `source == "rest"`, plus the complete closed-umbrella history, verified closed count and no refusal, pagination or baseline problem. A census file is still a local file: the executor cannot prove who wrote it, so the live re-read of each child and its umbrella is the cross-check.
- **Downstream effects, V2 and legacy.** Both `close-children` (V2) and `legacy-close-children` fire on `issues: closed` for `upstream:child` or `upstream:release` with the same Case 1 and Case 2 conditions, so the effective `STEWARD_ISSUE_HYGIENE_V2` value does not change the answer. A child carrying `upstream:release`, `upstream:bootstrap`, `upstream:rejected` or `upstream:approved` (the rejection cascade), or whose umbrella is open and `upstream:approved` or unreadable (Case 1 re-fires `upstream-approve.yml`), is refused. It is checked before any reservation and **again immediately before the close**; a refusal at the second check leaves a `failed` receipt, an unresolved attempt for `--pilot-recover`, and no close.
- **Replay without a ledger entry.** A closing marker for the key already on the issue (closed then reopened, or interrupted) refuses; it is never a second closure.

Residual limits (not closed by code): (1) labels or the umbrella can still change in the milliseconds between the second check and the close, so run the pilot in a quiet window and verify afterwards that no `upstream-approve.yml` run was dispatched; (2) the executing host needs push access to `steward/*` refs, as the Steward evidence custody already does, and a host that cannot reach the remote refuses (fail closed); (3) the census authenticity is the collector's own telemetry, as above; (4) an interrupted attempt that already posted its marker is always a founder decision.

**Emitter batches.** Each emission creates **one new** directory `.gaia/steward/pilot/batch-<census time>-<manifest sha8>-<issues>/` with the atomic no-replace `mkdir` (a check followed by a rename could replace a directory created in between), writes each action exclusively, and writes `BATCH.json` (each file's sha256) **last**; a batch without it is incomplete. An existing destination is refused untouched and nothing earlier is deleted. The batch is not authority: a stale batch only reaches the executor, which re-derives every proof and admits only the exact pairs.

**To run it (only after the founder decides the record above to `approved`, and after a clean independent review of the gate; the actions are bound to the census they were built from and go stale after 6 hours, so emit them immediately before):**

```
python scripts/steward_issue_census.py --repo gaia-research/gaia-skill-tree
python scripts/steward_issue_pilot_actions.py --issue 1926 --issue 1929 --issue 1930 \
    --repo gaia-research/gaia-skill-tree --receipts pilot-b-2026-11-23.jsonl \
    --pilot-decision steward-issue-hygiene-pilot-b-2026-11-23
# compare each printed itemSha256 and closureSha8 with the table above and the BATCH.json hashes; stop on any difference, then, per issue:
python scripts/steward_issue_close.py --action <printed batch dir>/ACTION-<N>.json \
    --repo gaia-research/gaia-skill-tree --run-id pilot-b-2026-11-23 \
    --pilot-decision steward-issue-hygiene-pilot-b-2026-11-23 \
    --steward-owner "<accountable Steward owner>" --worker "<this worker>"
```

Run one action at a time in a checkout of this repository (no `POLICY.yaml` edit is needed or allowed), stopping at the first outcome that is not `closed`. **Immediately before the first closure, read and record** the effective `STEWARD_ISSUE_HYGIENE_V2` value (repository and organization level), the live labels of umbrella #1835 and its open siblings, and that the three children are still open and unchanged. The original `pilot-2026-11-23.jsonl` receipts stay on the Steward host untouched: they are not needed for this pilot's budget (its own pinned file and the shared ledger are), and the founder should still copy them off that host and record their SHA-256. The executor refuses without both attribution values and reserves the closure budget before the forge is called.

**Before the first closure,** confirm the host can push `steward/pilot-steward-issue-hygiene-pilot-b-2026-11-23` (its first reservation creates the ref). **Verification after each closure:** the receipt in `pilot-b-2026-11-23.jsonl` has `outcome: closed`, `pilotDecision`, `stewardOwner` and `worker`, `before` open and `after` closed, the exact proof; the marker comment appears once; the issue is `completed`; the parent umbrella is untouched and no `upstream-approve.yml` run was dispatched. **Durable receipts:** copy `pilot-b-2026-11-23.jsonl` out of the checkout and record its SHA-256 and the ledger ref's tip commit here (the ledger itself is durable on the remote), and attach them to the pilot PR; `.gaia/` is gitignored and does not survive the container.

**Executor version.** This PR carries only the narrow pilot mechanisms of the hardened branch (pilot decision resolution, pinned receipt path, receipt `pilotDecision`, stop on any non-`closed` in a batch); its git-common-dir budget was replaced by the shared ledger above, because Terra showed it is not shared across hosts, plus the exact-pair spec, evidence and live checks above. It does not merge `dev/steward-continuation-2026-11-23`; the #2020 identity guard is irrelevant because #2020 can never be emitted or admitted here.

## 6. Authorization needed

The 2026-11-23 pilot decision capped live closures at two. This three-issue pilot needs its **own decision**: deciding `founder/steward/decisions/steward-issue-hygiene-pilot-b-2026-11-23.json` to `approved` (it is committed open, and the executor refuses until then). That is the only thing that authorizes these three closures, by the procedure above, with a named owner and worker, stopping on any failed proof or unexpected outcome. After a verified pilot, flipping `issueHygiene.writesEnabled` is a separate decision; it is not prepared as a PR.

## 7. Independent review

Terra High (`pi-reviewer`, `openai-codex/gpt-6.1-terra`) reviewed `de8b59fe` and found a BLOCKER and five IMPORTANT findings, all addressed in this revision: (BLOCKER) pilot authority enforced at the executor; (IMPORTANT) exclusive, atomic batches that never delete; a unique pinned receipt identity and a cross-checkout shared budget; complete closed-history and collector evidence; downstream workflow effects; narrow reuse of the hardened mechanisms. Reviewer packet for the follow-up Terra run: see the PR body (head SHA and focused test commands).
