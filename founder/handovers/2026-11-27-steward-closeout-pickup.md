# November closeout pickup: Steward PR #2524 — BLOCKED

**Continue [PR #2524](https://github.com/gaia-research/gaia-skill-tree/pull/2524); do not start a replacement campaign.** Its branch is `dev/steward-continuation-2026-11-23`, base `main`. The November closeout Orchestrator owns the remaining work and merge sequencing. No merge, release, policy extension, pilot, dispatch, or ledger write was part of this checkpoint.

## What is actually on the branch

The original assignment was one independently reviewed, validated PR covering Waves 2A–2D, preserving the original runs, caps, eight candidates, two completed Class A closures and all founder rulings. The Nov 24 follow-up authorized **reverification of exactly eight targets**; decision `steward-wave2a-reverify-2026-11-24` is **decided/approved and was used**, not a fresh dispatch authorization. The Nov 23 roster and cap-of-ten window ended **2026-11-26 00:00 UTC**. An expired lease or a now-available model does not renew it.

- At pickup: remote PR head `ccc84758c29760df4a92f2e340a22703290a7b99`; local worktree clean, three unpublished commits: `166dcbb33` (five obsolete workflow baseline entries), `dd28cd11a` (timeline backfill and regenerated output), `0caa6811443426546db35019016666966e45f833` (handoff). This checkpoint preserves all three, in order; only documentation follows them. Base `5eafdeb71ae1b706afd5e83035eb6ac5f5c626df` was already an ancestor; no redundant merge or rebase. If `main` advances, reconcile by merge commit and repeat the safety checks. #2436 **was merged** at `2547c166e`, already in this history; the old handoff's unmerged label is stale.
- Phase 0: #2494/#2507 closure/reconciliation safety files still byte-identical to that base. #2229 and #1925 already closed by the pilot: do not replay either. Keep issue-write controls off.
- 2B: eight non-frozen stamps refreshed, five governed rank changes; historical timeline correctness still needs repair below. No new 1-star demotion or change to the `gaiabot/repo-docs-before-pr` non-skill ruling. 2C: #2405 browser-sink repairs present; credential dispositions (52 historical findings), held rank decisions and upstream-404 #1996 not resolved by this checkpoint. 2D: generated artifacts present, not fully approved. See the [issue-by-issue log and validation history](2026-11-24-steward-campaign-continuation-handoff.md), especially §6 for individual attempt dispositions.

## Shared ledger and Wave 2A

Authoritative ref `refs/heads/steward/ledger` at `3811dd3f8f313d690ec9cd8bfda7cf5004062d4d`, generation 2328. Read the live ref before acting; never write the snapshot back. Original runs `run-20261123T020733Z-02002a51` and `run-20261123T041231Z-5d4ed4e6` are `abandoned` in the ledger, not invitations to relaunch them. All eight original builds are accounted for:

| State | Workflow(s) | Next owner/action |
|---|---|---|
| Closed, integrated into this PR (3) | `publish-pypi`, `release`, `pr-author-identity` | No replay. Author-identity attempt 2 `12194e257` is in PR history. |
| Escalated, not integrated (3) | `pr-guards` (attempt 1, changed baseline); `og-png-regen` (attempt 2, attribution/census TTL); `meta-guard` (attempt 2, no-history/pinning) | Governance disposition. Do not apply old patches directly. |
| Awaiting independent verification (1) | `pr-first-time-contributor`, built attempt 2 `18230e605` | Run `run-20261125T010822Z-0f335ab2`, phase `verify`, `build:cec3dbdfa8d9:2` done; **`verify:cec3dbdfa8d9:2` pending**. No accept receipt. Recorded lease expired Nov 25 08:21:59Z. |
| Queued (1) | `python-package`, attempt 1 rejected | No attempt 2 build or verdict. Do not redispatch outside a valid window. |

Remote `steward/b/workflow-hygiene-*` refs for the retried candidates still point to **attempt 1**. No force-updates: fetch these separate preservation branches under `refs/heads/preserve/steward-november-2026/` for the unmerged attempt-2 heads. These are backups, not merge recommendations or new runner assignments.

| Ref suffix | Head |
|---|---|
| `first-contributor-attempt-2` | `18230e60589c894d2768c502cad47f297dee4278` |
| `og-regen-attempt-2` | `a676263380979c46d5de137fb8eab0f7da082c7d` |
| `meta-guard-attempt-2` | `fd8f210486e00348ea4ec08813fb6bfa15e5cd3b` |

## Verification result the prior session never handed back

The last canonical Terra Shared high review, `3da9c3e2f..0caa68114`, concluded **`issues_found`**. Exact receipt in private recovery packet: `review/final-terra-review.txt`, SHA-256 `82b00db95b95714f0b3c9d4a7ec0fffdd03338512e6f43cbf168c8fda56fd607`. It is a branch review, **not** the pending Class B verification. Four warnings:

1. `skill-trees/martin-stepanoski/skill-tree.json`: the new backfill duplicates a September 3-to-1 transition, leaving chronology and `levelHistory` inconsistent despite a passing timeline validator. Reconcile to a single sourced transition under timeline policy; regenerate profile output. Do not recalibrate the current rank as a shortcut.
2. `docs/experiments/ml-graph-viz/layouts_3d.json`: `dd28cd11a` added/deleted 2,516 lines each of unrelated layout noise. Remove only that delta and verify it stays out after regeneration.
3. The old handoff requested the already-approved eight-target ruling again. Its historical section is now labelled; the approval stands.
4. The old handoff cited moving `HEAD` with no verdict. This checkpoint pins the exact result and corrects the status. Items 3–4 are documentation changes **after** review, not independently signed off.

The session reported 748 targeted tests passing and a successful docs check locally. Terra independently passed workflow hygiene, timeline and HTML-sink checks but its docs check timed out at 120s; it did not repeat full pytest or hosted CI. At `ccc84758c` hosted package, hygiene and schema/integrity checks failed. Inspect the **new SHA's** checks, run docs with adequate time, review the actual diff for drift, and obtain a new independent Terra review at the resulting exact SHA. Green CI alone does not resolve warning 1.

## Cross-host recovery (read-only first)

A checkout alone lacks the ignored receipts, proofs and pending verifier prompt. A separate **encrypted** custody ref (not the ledger, not to be merged) preserves the campaign worktree's `.gaia/steward/` and the available independent verdict outputs. It includes the original scan/dispatch receipts, diffs, proofs, rendered prompts, pilot receipt and point-in-time input snapshots. No Antigravity login, transcript, or original tab is required. Obtain the 32-byte `recovery.key` privately from the checkpoint owner; never put it or decrypted files in Git, an issue, CI logs or the PR. Without it you can fix the branch, but cannot claim custody restored.

From a clean clone with Node, Git, tar and `sha256sum` (Linux), using a private scratch directory:

```sh
set -eu
umask 077
git fetch origin main dev/steward-continuation-2026-11-23 steward/ledger \
  'refs/heads/preserve/steward-november-2026/*:refs/remotes/origin/preserve/steward-november-2026/*'
C=284fc9b8f5e623c98233d1ef32c48eb99329c92f
R=$(mktemp -d)
git show "$C:decrypt.cjs" > "$R/decrypt.cjs"
git show "$C:steward.tar.gz.gcm" > "$R/capsule"
(cd "$R" && echo '853d1549df8952db9b000603eb3b05cec99d9160519ac6b5a379d13387f83193  capsule' | sha256sum -c -)
node "$R/decrypt.cjs" /secure/path/to/recovery.key "$R/capsule" "$R/recovered.tar.gz"
mkdir "$R/restored"; tar -xzf "$R/recovered.tar.gz" -C "$R/restored"
(cd "$R/restored" && echo '1b3434cf8c0f4a362c46b67f640dff4289103203f12f4b3fd017d76219a86fba  SHA256SUMS' | sha256sum -c - && sha256sum -c SHA256SUMS)
```

Recovery drill: fetched the custody and ledger objects from GitHub into an empty Git repository, authenticated and decrypted the capsule, matched all **191** manifest entries, found both files for **17** ledger build-artifact pairs, all **100** receipts with **38** scan links intact, and the pending verifier prompt. **File recovery was tested; execution on the destination host was not.**

Use a dedicated clean clone/isolated mount for operational pickup. The ledger's absolute build paths start at `/data/data/com.termux/files/home/.gaia-worktrees/steward-campaign-2026-11-22`. In an isolated Linux container, map the fresh campaign checkout at that exact path, with the verified `.gaia/steward/` tree at its original location; never overlay a populated operator checkout. Otherwise use the original host or an explicitly supported migration. Do not rewrite path strings or hashes in proofs/ledger. Set `PYTHONPATH="$PWD/src"` from that checkout and `GAIA_STEWARD_LEDGER_MAX_BYTES=67108864`. The cached census files are history, not current attribution; refresh both by canonical tooling only when starting authorized work. Use the shared Git ledger, not a local fallback. Missing path, receipt, route or authority means **stop** that lane.

## Next actions in order

1. Take ownership of #2524; fetch and compare live PR, main, ledger and preservation refs. Work the two implementation findings and PR CI independently of the paused runner. Do not use obsolete Termux scratch paths as a work queue.
2. If finishing 2A is required, establish current, recorded authority covering the pending step/queued build and the actual receiving roster **before** any runner mutation. The old roster was Neon Medium lead, Hydrogen High first, Neon High/XHigh escalation, Terra Shared High via `pi-reviewer` independently; Carbon requires explicit approval (zero uses). Max four workers and proof-fetch concurrency two; narrower runner limits prevail. No silent model substitution, renewal, counter reset, or new run to evade the cap. If authorized, restore custody, inspect the current runner's resume/record contract for the existing run, and let it emit the next action. Preserve escalations and held Class C work separately.
3. Reconcile latest `main` by merge if needed, revalidate safety files and generated outputs, and obtain passing applicable CI and independent sign-off at the final SHA. The Orchestrator controls timing; follow the governing merge gates. Do not call deferred work complete just because the PR is merged.
