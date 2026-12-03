# Upstream Watcher — Design

**Status:** V1 design (2026-07-08). Behaviour below is current as of the founder canonical-issue correction (PR #2133, 2026-10-22), which supersedes the closed-umbrella suppression of C9 (H-A) and the closed-bootstrap suppression of H3. Before it, the #2131 round-5 remediation (C9, 2026-10-22) closed the round-5 verifier findings H-A, H-B, M-1 to M-4 (and documents the low items L-1 to L-5 in [Known limits](#known-limits)) on top of the round-4 remediation (C8, 2026-10-22), which closes the round-4 verifier findings H1-H2, M1-M4, M6, L1, L3-L5 and L9 on top of the round-3 remediation (2026-10-22, which closed D1-D12 and I3) and the round-2 remediation (H1-H4, M1-M7, L1-L6) and the 2026-10-21 fail-closed remediation (H1-H2, M1-M10, L1-L7). Where a later item supersedes an earlier one, the text says so (for example D4 replaces the in-place chunk edits of M7). Where this document and the live workflow disagree, the disagreement is named explicitly (see [Runtime](#runtime--trigger-cadence-notifications) and [Open questions](#open-questions-curation-policy-not-infra)).
**Owner:** infra.
**Related:** [issue-tracker.md](issue-tracker.md), [triage-labels.md](triage-labels.md), [domain.md](domain.md).

> **Current runtime boundary:** Only the daily schedule writes issues, through the deployed legacy fanout writer. By default (`UPSTREAM_BATCH_STAGING` unset or `off`) that is the unstaged writer, unchanged. With `UPSTREAM_BATCH_STAGING=weekly` the same schedule instead runs the **weekly-gated legacy fanout** (`--staged-fanout`, see [F3b](#f3b-weekly-gated-legacy-fanout-the-activation-path)): daily journaled observation, writes only on the flush day or for an urgent finding, still through that legacy writer. This change sets no variable; activation is founder-gated. Manual and local envelope runs are detection and plan-only; `--apply` exits `4` when it reaches the guard, and escalation remains held at exit `3`. No repository-envelope write rollout is enabled. See [Runtime](#runtime--trigger-cadence-notifications) for the behavior and exit codes of each path.
>
> The envelope-route staging material (F3a) and any record-reset (`--reset-records`) instructions in this document are **historical / deployed-legacy reference only — never actionable on the envelope route**; the actionable weekly activation, bootstrap/recovery and rollback procedure is F3b, and do not claim that `main`'s optional configuration (`UPSTREAM_BATCH_STAGING`, `UPSTREAM_STAGING_INITIALIZED`, `STEWARD_ISSUE_HYGIENE_V2`, or `GAIA_CHALLENGE_WATCH_ENABLED`) is activated. All FOUNDER decisions and actual deployment, permissions, and exception gates documented below remain preserved and in force.

The upstream watcher is a background agent that polls the source repositories of curated Gaia skills for new releases and opens **GitHub issues** (not PRs, not branches) proposing version bumps, component adds/removes, and structural link liveness. Approved issues fire a small workflow that opens a draft `review/meta/` PR against the registry, keeping every registry mutation behind the standard human-merge boundary.

The watcher is deliberately narrow: it tracks known-existing skills; it does not discover new ones. Skill discovery remains the job of the `scripts/crawlers/` infrastructure and the `bot/*` branch flow. The two systems share no runtime code path and should not be conflated.

---

## Table of contents

1. [Motivation](#motivation)
2. [Scope — V1](#scope--v1)
3. [Design forks — settled](#design-forks--settled)
4. [Data model](#data-model)
5. [Issue shape](#issue-shape)
6. [Labels](#labels)
7. [Approval mechanics](#approval-mechanics)
8. [Runtime — trigger, cadence, notifications](#runtime--trigger-cadence-notifications)
9. [Shared plumbing (`scripts/lib/`)](#shared-plumbing-scriptslib)
10. [CLI — new verbs](#cli--new-verbs)
11. [Bootstrap protocol](#bootstrap-protocol)
12. [Deprecation policy — freeze, don't delete](#deprecation-policy--freeze-dont-delete)
13. [Open questions (curation-policy, not infra)](#open-questions-curation-policy-not-infra)
14. [Phased rollout — PR plan](#phased-rollout--pr-plan)
15. [Non-goals](#non-goals)
16. [Known limits](#known-limits)

---

## Motivation

**The pain.** When a curated suite ships a new release upstream (e.g. `mattpocock/skills v1.1.0`), our registry has no mechanism to notice. Version drift accumulates silently. Component adds/removes are missed. Broken `links.github` pointers surface only when a user's `gaia install` fails.

**The current gap.** The existing `scripts/crawlers/` infrastructure discovers *new* skills and proposes them via `bot/*` branches. It does not track *existing* skills for version updates. `scripts/stargazerHeartbeat.py` refreshes star counts monthly on evidence rows but touches nothing else.

**The desired shape.** A background agent that watches known-curated suites, opens issues for detected changes, and — on maintainer approval — opens a draft PR that atomically bumps `upstream.version` and appends the corresponding timeline event. Never mutates the registry outside a human-merged PR.

---

## Scope — V1

**In scope:**

- All named skills with `suiteComponents` (i.e. **suites**). ~15–20 skills today.
- Release-tag detection via `GET /repos/{owner}/{repo}/releases/latest`.
- Component-delta detection (adds / removes) between the previous synced release and the newly detected release.
- Link liveness check (HEAD request on each component's `links.github` URL).
- Deprecation of components dropped upstream via **freeze** (not delete).

**Out of scope — V1:**

- Non-suite skills (deferred to V1.1 once volume proves manageable).
- Skills with "custom installation instructions" (deferred to V1.1 — see [Non-goals](#non-goals)).
- Description drift detection (dropped entirely — see design forks below).
- README parsing (dropped — brittle, high-noise).
- Auto-merge to `main` (never — human review is invariant).

**Auto-derived scope adjustments:**

- **Version-only mode**: if a suite's upstream repo has no `skills/`-shaped component layout (e.g. a general-purpose framework/product repo), the watcher falls back to version-only tracking — no component diff, no link liveness on components (only the umbrella). Detected automatically; documented in the umbrella issue body.
- **Opt-out**: skills carrying `watchUpstream: false` in frontmatter are skipped. Not implemented in V1 (no known need); documented here for schema-forward compat.

---

## Design forks — settled

Every fork was walked in a grill pass on 2026-07-08. This section captures the decisions and the rejected alternatives, so future changes have context.

### F1. Upstream signal source

**Decision: GitHub Releases only.** `GET /repos/{owner}/{repo}/releases/latest`.

**Rejected:**
- *SHA-based content drift* — high noise (typo fixes, formatting churn). Fires on every push, most events have no semantic content.
- *Both (releases + drift)* — approval fatigue; duplicate events on release day (release + its own SKILL.md diff fire simultaneously); suite-root SKILL.md false positives from unrelated component commits.

Skills whose upstream never tags releases fall through V1's net. This is acceptable — the vast majority of curated suites tag. Content-drift channel is a documented V1.1 opt-in if the gap is felt.

### F2. Scope — which skills are watched

**Decision: suites only.** V1.1 expands to skills with custom installation instructions.

**Rationale.** Suites are the highest-leverage target: a single upstream release can add or remove multiple components. `mattpocock/skills` is the canonical example. Non-suite named skills at 3★+ are numerous (~100+), but most have stable single-repo tracking where a manual bump is fine. Custom-install skills, on the other hand, carry prose that goes stale when upstream changes — that's the real V1.1 pain, and it deserves its own design pass (comparing installation instructions is a distinct problem from tracking versions).

**Rejected:**
- *All named skills with `links.github`* — noisy at ≤2★ (provisional entries).
- *All 3★+* — too broad without clear leverage justification.
- *Opt-in via `watchUpstream: true`* — over-engineered; requires backfill on every existing suite.

### F3. Issue shape — one issue vs fan-out

**Deployed decision: umbrella + fan-out only for genuinely new components.** The CLI default and daily scheduled invocation remain `fanout`. The `0 6 * * *` schedule is unchanged.

**Staged F3 amendment proposal (#2131), not a ratified default:** umbrella + lossless batch record, with children only on explicit escalation. Earlier campaign prose inferred authorization from the brief; that inference is not authority. The founder correction recorded on PR #2133 concerning canonical suite identity is retained as evidence, but does not settle F3 rollout or the separate closed-umbrella ruling.

`--child-mode batch` is explicit CLI opt-in. Manual workflow runs default to `fanout`; batch apply/escalation requires repository variable `STEWARD_ISSUE_HYGIENE_V2=true`. That variable also selects the hardened approve/reject/close-children jobs; with it unset, the exact main job bodies remain the active fallback. No variable is set by this change. The new skip-label guard and the newly effective `actions: write` refire permission are confined to the opt-in jobs. These are rollout controls, not founder ratification and not Steward closure authority.

**Fallback boundary:** the `legacy-*` job step bodies are retained verbatim from merged main, pinned by regression hashes. Their preexisting bootstrap/actor, interpolation and rejection-event limitations are not claimed repaired by the staged jobs. In particular, a close performed using `GITHUB_TOKEN` does not trigger another `issues.closed` workflow. The v2 reject job explicitly dispatches `upstream-close-children.yml`; its target re-reads a closed, rejected, payload/title-matching upstream family before touching children. Approval and cascade child lists use the complete-list transport (independent open count, pagination and terminal probes); an unreadable, empty-but-nonzero or truncated list cannot clear the gate or close children. No dispatch, variable edit or live runner test is performed by this implementation mission.

The following describes the staged implementation, not the currently scheduled contract:

- *Proposed replacement:* the original F3 decision is "umbrella + fan-out only for genuinely new components": one `[intake]` child per new component, cross-linked by `Child intakes: #…` on the umbrella and `Umbrella: #N` on each child, with a reject cascade. That default remains active until the founder approves rollout of the batch record below. Its rejection of a consolidated issue still stands for the reason it was given: the batch rows carry the full intake fields (suggested ID, contributor, attribution, evidence URL, description stub), so any row can be escalated to a full child on the standard template at any time. Changing emission semantics is not authorized by merging this implementation.
- *Not rewritten:* existing `upstream:child` issues remain valid. Adoption requires both the suggested id and the normalized GitHub blob source identity (owner/repo/path; ref normalization is allowed). A matching suggested id alone is not evidence that two repositories describe the same candidate. Unsupported source identity cannot prove adoption or prior rejection. An adopted row gets `child: #N`; existing children are not migrated.
- *Consequence for the approve gate:* an umbrella in batch mode has no children, so the child-resolution gate in `upstream-approve.yml` passes for it. Approving it confirms the version bump. It does **not** accept candidate rows. A row needs its own escalated child, and that child gates approval while it is open.

Staged batch design behaviour (historical reference only — not active write behaviour on this plan-only P1 candidate):

- One `[upstream:release]` umbrella per suite, keyed `upstream-suite:{owner}/{repo}`. A new version updates that umbrella in place (title and payload) instead of opening a second one.
- The umbrella payload is `payloadVersion: 2` with a `candidates[]` batch record. Rows are keyed by candidate id `{owner}/{repo}:{slug}` and carry `firstSeenVersion`, `lastSeenVersion`, `precheck`, `status` and `child`. Rows are never removed; a component dropped upstream stays visible.
- Prechecks run before any write. They cover registry presence, alias suspicion, open children (read from a LIST snapshot, not search) and prior rejection. Rows that are `present`, `tracked` or `rejected` are suppressed from new work but retained.
- **Rejection settles childless rows (M3).** When the newest closed umbrella carries `upstream:rejected`, each of its unresolved rows with no child intake becomes status `rejected`, with `rejectedBy: "#N"` naming the umbrella that settled it. Such a row is suppressed in later umbrellas, stays visible in the record, and never reappears as new work. A settled rejection survives an umbrella that closes later as completed. Only an explicit human `--escalate` gives it a child. A rejection recorded by a child is still re-derived from the closed-child history on every run.
- **A closed child without a disposition does not resolve its row (M6).** A row is resolved when it is registry-present or rejected, when its child is closed with `upstream:rejected`, or when its child is closed without a disposition and the candidate is registry-present. Any other row whose child is closed without `upstream:rejected` stays unresolved, carries the note `child closed without a disposition`, and is carried forward (closing an umbrella never drops it). The note is recomputed on every plan.
- **Rejection memory does not expire (M6).** The closed `upstream:child` history is read in full, with list pagination and no 30-day window, so a candidate rejected months ago is still suppressed. A failed page is unknown evidence.
- **Canonical backlog issue per suite (founder correction, PR #2133).** Identity is the suite parsed from the umbrella title (`[upstream] <owner>/<repo> → <version>`), compared case-insensitively. A title is never matched as a substring, so `obra/superpowers` does not claim `obra/superpowers-extra`. At most one OPEN canonical umbrella exists per suite, and it is the lowest-numbered exact match. A new finding updates that issue in place. When no OPEN umbrella exists, a new one is created even if closed umbrellas exist for the suite. The closed issues are never edited, commented on, relabelled or reopened, and they are preserved with their receipts. The closed history is still read in full (no window), because carry-forward takes the unresolved rows of the newest closed umbrella. Other open exact matches are listed under `duplicateOpenUmbrellas` in the run report and left untouched for Steward to reconcile. An open title that names the suite but does not parse is ambiguous: the suite gets zero writes and the run exits 3. Before a create, the open list is read again, so a run that a concurrent run beat to the create adopts that umbrella instead of making a second one. Workflow `concurrency: upstream-watcher` (queued, never cancelling) serialises the runs themselves. **Closed history is evidence (hardening, PR #2133).** A closed umbrella or bootstrap records the finding it processed in its payload: the suite, the proposed version, and the candidate ids it adds (`owner/repo:slug`). Before a create, the planner classifies the finding against that closed history (`scripts/upstream_watcher/evidence.py`):
- **processed**: a closed issue of the same suite records the same version, every candidate id, and coverage of the current component removals, link-liveness and name-drift findings. Nothing is created, and the run report lists it under `suppressedProcessed`. This closes the daily re-creation loop, including a closed umbrella whose rows were left unresolved.
- **new**: a new version, a candidate the closed finding did not record, or a newly observed removal, broken link or name drift that the closed payload did not cover. A new open issue is created.
- **ambiguous**: a closed issue names this suite and version but its payload is missing, tampered or contradicts its own title. The suite is blocked: no write, exit 3, reported under `unknownEvidence`.
Identity comes from the payload, not from a title or an issue number. A title only selects which closed issues to read. Closure classification is unchanged, and the watcher never closes or reopens an issue.
- **Body limit (M5).** GitHub caps an issue body at 65,536 characters. A suite whose full inline payload renders above 60,000 characters is written in **records mode**: the body keeps a compact index (`id`, `status`, `child`) in `candidates[]` and `candidateRecords: {chunks, rows, sha256}`, and the full rows live in numbered `<!-- gaia-upstream-record gen=… chunk=i of=N sha256=… -->` comments, 50 rows each. `sha256` is the **generation**: the SHA-256 of the full ordered row set. Every chunk header names it (D4), and the body commits to the ordered rows by that digest. Rows are never dropped.

- **Record trust (H2, I3).** A record comment counts only when the watcher identity authored it: login `github-actions[bot]` (`WATCHER_LOGIN` in `records.py`) **and** user type `Bot` (I3). Anyone else's record-looking comment is ignored and counted in a `::notice::`, so no outside comment can wedge a run. For the named generation only (D4), every chunk 1..N must be present exactly once, each trusted chunk must match its own header digest, and the concatenated rows must match the generation digest. Two trusted copies of one chunk fail closed even when identical. The same comment listed twice by pagination is one copy. A trusted comment of another generation, or whose `of=` is not the current count, is never read and cannot fail a run.

- **Records ceiling (measured, D12).** Two GitHub limits apply, and the smaller one binds. (1) The **body**: the index repeats every slug in `componentAdds`, so each candidate row costs about `len(id) + len(slug) + 45` characters of the body. (2) The **65,536-character limit on each record comment**: a full 50-row chunk carries `suggestedId` and `evidenceUrl` as well, so its size grows with the id length. The figures below are measured with the real planner (`batch.layout` for the body) on unescalated rows with fixed-length synthetic slugs:

  | Candidate id length | Body ceiling, slug 8 chars | Body ceiling, slug 22 chars |
  |---|---|---|
  | 26 | 844 rows | 711 rows |
  | 46 | 666 rows | 580 rows |
  | 76 | 505 rows | 455 rows |
  | 106 | 407 rows | 373 rows |
  | 129 | 354 rows | 328 rows |
  | 200 | 252 rows | 239 rows |
  | 270 | 196 rows | 188 rows |
  | 290 | 185 rows | 177 rows |

  From about 298 characters of id (slug 8) or 284 characters (slug 22) the **65,536-character limit on each record comment** binds first: one full 50-row chunk is over the limit, so any suite with 50 or more rows fails closed. The planner renders every chunk before the first write, so a suite that cannot be written costs no writes. The earlier figures (about 900 rows, and 822, 541, 357 and 267 rows) were not reproduced by the measurement and are withdrawn. A suite over either limit stops with exit 3 for that suite and writes nothing for it. Its error names the suite, the row count and the limit, and says that a curation decision is needed. The watcher never drops rows, so the decision is to reject or escalate some rows, or to split the suite.

- **Generations and writes (D4, replaces the in-place edits of M7).** A change to the rows is a new generation. The writer (1) creates the new generation's missing chunks as NEW comments, (2) switches the umbrella body to name the new generation (`candidateRecords.sha256`), and (3) deletes the superseded comments, best effort: a failed delete is a `::warning::`, and a later run deletes it again. No chunk is ever edited in place. A crash at any step leaves the body naming a complete generation whose comments all still exist, so a reader never sees a mix of two generations. Recovery converges: a create that landed before its error is reused by the next run, because the planner finds the chunk by generation and index. A rerun with no change writes nothing, and a converged 600-row suite writes nothing on rerun either. Two trusted copies of a target chunk fail closed for a maintainer to delete one, as before. Before this change, M7 edited chunks in place, and a write that failed part way left a mix that no run could read: a permanent wedge.

- **Recovery: `--reset-records SUITE` (M4 — historical / non-actionable on this P1 candidate).** **P1 candidate scope:** This candidate does **not** rebuild records, even if historical help or exit-3 error messages still name `--reset-records <suite>`. Invalid CLI/rollout combinations exit `1`, earlier unknown/poll errors exit `3`, and `--apply --reset-records <suite>` reaching the plan-only apply hold exits `4` with zero GitHub writes. The M4 rebuild design below is historical / deployed-legacy reference only, never actionable on this candidate: a deleted, edited or otherwise damaged record comment fails its suite closed, with zero writes for it, and the exit-3 message names this flag and the suite. `watcher.py --child-mode batch --apply --reset-records <suite>` requires explicit batch and apply opt-in (a reset in default fanout is refused, not silently ignored): it rebuilds the suite's rows from the fresh poll, keeping every fresh row. A target-generation chunk that is present once and intact is kept, and a missing, damaged or duplicated chunk is rewritten. Every comment of another generation is deleted. A converged reset writes nothing, and a later run without the flag writes nothing. Per-row status and child links stored only in the lost comments are not recovered: an open child intake is re-adopted by the list lookup, a closed rejected child stays rejected, and a closed child without a disposition reverts to `new` with no link. Other suites are unaffected. **C9 (M-2):** the reset also reads the newest closed umbrella's rows, exactly as carry-forward does, so a rejection that closed umbrella settled (M3) survives the reset. That read is the same fail-closed read: if the closed umbrella's records cannot be read, the suite stops with exit 3 and nothing is written.
- **Approval reset before body (H1, L3).** While an umbrella carries `upstream:approved`, **any** change to its hashed payload resets the approval, before the body changes: one reviewer note, then the `upstream:approved` to `upstream:needs-info` label change (retried three times). The hash covers every payload field: versions, `componentAdds`, `componentRemoves`, `linkLiveness`, `nameDrift`, every candidate row and its precheck, and the records digest. Only metadata outside the hash (for example an `updated_at` timestamp) is exempt, and a timestamp-only change writes nothing. The note names the approved version, the new version and each changed field. It carries a marker per payload hash, so a retried reset does not post the note again. If the reset still fails, the body is left alone and the next run is non-noop and tries again.
  - **Representation-only exemption (decision for the lead).** A legacy (pre-v2) umbrella converted to v2 is exempt when every approved legacy field is unchanged (`representation_only` in `batch.py`). The conversion only adds `payloadVersion`, the candidate index and the digests, and the components it lists were already approved as `componentAdds`. Without this, the first run would de-approve the live approved umbrellas (`garrytan/gbrain`, `heygen-com/hyperframes`), which are legacy payloads today. Any changed legacy field still resets. Removing the exemption is a one-line change in `representation_only`.
  - An escalation (`--escalate`) of a row on an approved umbrella applies the same reset, because it changes a row's status.
- **Digest checked on every read (D1a).** The watcher recomputes the canonical digest of the body payload on every read and compares it with the stored `payloadSha256`. A mismatch means the body was edited after approval. The approval is reset (one reviewer note, the H1 reset) and the body is repaired from the fresh plan. The repaired rows keep no child link from the edited body: the fresh prechecks re-adopt open children, so a forged link can only make a row unresolved, never resolved. A payload with no stored digest is a legacy payload and is compared by content as before, so the live legacy umbrellas are unaffected. **C9 (M-3):** an **open** umbrella whose payload block is missing or does not parse (a body edited by hand, or a create that stopped before its body was written) is tampered as well. Its body is repaired from the fresh plan, an approved umbrella is reset (one note, then the labels), and every open child intake is re-adopted by the live list lookup (matched by suggested id), never duplicated. `--escalate` on the same row then reports `already-child`.
- **The reset note is suppressed only by the watcher's own comment (D9).** A note is skipped when a comment written by the watcher (login and `Bot` type) already carries the marker for that payload hash. A human who quotes the marker does not suppress it.
- **Fanout reset (D10).** The legacy `--child-mode fanout` update path applies the same reset: for an approved umbrella whose payload changed, one note per payload, then the labels move to `upstream:needs-info`, then the body is written. A failed read, note or label edit stops the run before the body is written.
- **Create race (L1).** A create that lands on an identical umbrella written by a racing run is a noop with zero writes.
- **Transient link errors (L2).** A component whose HEAD check hits a network error is not a broken link. It is left out of the hashed `linkLiveness`, and its previous recorded state, if any, is carried forward.
- A rerun with an unchanged payload hash performs zero writes. A changed approved umbrella loses `upstream:approved`, gains `upstream:needs-info`, and receives one comment (see Labels).
- Carry-forward: a new umbrella for a suite starts from the unresolved rows of the newest closed umbrella. That umbrella is found in the full closed `upstream:release` history (a labels-filtered LIST with no `since`, every page read), not the 30-day window that the prechecks use, so an umbrella closed months ago still carries its rows. A carried row keeps its `status`, `child` and `firstSeenVersion` and records `carriedFrom: "#N"`. A row is unresolved unless it is `present`, `rejected`, or linked to a closed child intake. Closing an umbrella therefore never drops candidates. A failed or incomplete history read is unknown evidence: zero writes, exit 3.
- Dead child links: a `candidates[].child` that GitHub answers with HTTP 301 (transferred), 404 or 410 is absent. The planner clears the link and returns the row to `new`, so it is visible as unresolved again. A `::notice::` names the number. Any other lookup failure (5xx, 403, timeout, parse) is unknown evidence: zero writes, exit 3, and the link is kept.
- Legacy fanout (`--child-mode fanout`): every duplicate check (umbrella, bootstrap and intake) reads one paginated open-issue snapshot taken before the first write. A failed list raises and the run exits 3 with `unknownEvidence` and zero writes. A failed lookup is never read as "no existing issue". A failed umbrella create or update writes no child intake for that suite and exits 3 (M10).
- `--escalate` on a row whose child is adopted marks the row `tracked` at once. A child it creates marks the row `escalated`. An absent child is replaced rather than reported as `already-child`.
- `--child-mode fanout` keeps the legacy one-child-per-component path for emergencies.
- `--escalate <candidate-id>` (CLI, or the `escalate_candidate` input of `upstream-watcher.yml`) creates one `[intake]` child from a row on the standard template, or adopts the open child that already exists.

### F3b. Weekly-gated legacy fanout (the activation path)

**Status: implemented and tested; NOT activated. Interim mechanism.** Founder direction: retain the staged legacy fanout as an **interim weekly noise-reduction mechanism**, not as full repository-envelope batching, which remains the target (see [Disclosed limits](#f3b-weekly-gated-legacy-fanout-the-activation-path) below). This change sets no repository variable; `UPSTREAM_BATCH_STAGING` and `UPSTREAM_STAGING_INITIALIZED` stay unset, and activation needs separate founder authorization (founder rulings #12 of 2026-11-06 and the 2026-11-08 activation ruling, `steward-upstream-batch-activation-2283`).

**What it is.** Daily observation, weekly write, through the deployed writer. The schedule still polls every suite. With `UPSTREAM_BATCH_STAGING=weekly` it runs `watcher.py --child-mode fanout --staged-fanout --staging weekly --staging-journal ... --apply` (`scripts/upstream_watcher/staged_fanout.py`). Each update finding is folded into the durable pending-observation journal (`staging.Journal`: the same required state, self-digest, bootstrap and fail-closed recovery as F3a) and `staging.decide` returns hold, flush or urgent. Only flushed and urgent findings, plus one-time bootstrap baselines (never staged), are passed to `issuer.create_issues` in **one** writer call. Held findings are written by nobody. Flush rules are F3a's: the flush weekday (Monday UTC), a first pending observation a week old, or an urgent finding (HTTP 404/410 on a tracked component).

**Why the legacy writer, not the envelope writer.** The repository-envelope weekly writer has no live settlement yet (`weekly_binding` "Next-Slice Seam" and `weekly_effect` "Later-Slice Requirements" are explicitly unbuilt), and every live umbrella (#1833, #1835, #2002, #2020, #2227) is a legacy umbrella that the P1 `preserve_plan` record holds. Routing weekly writes through the envelope writer would hold every repository and silence the queue. F3b changes only **when** the deployed writer runs for a finding, never **what** it writes (one exception: rule L2, below, settles a transient link error against the umbrella's recorded state before the write), so its identity, release-authority, closed-epic, Ruflo/AgentDB and C1/#1833 handling is the deployed one.

**No double writes.** One workflow decision chooses exactly one writer selector: `--staged-fanout` when staging is weekly, otherwise the unstaged `--scheduled-legacy-fanout`. The watcher refuses both together, refuses `--staged-fanout` with staging off, with `--skill`, `--escalate`, `--reset-records` or the challenge watch, and refuses a staged `--apply` outside the schedule event or with a replay clock (`--staging-as-of`). Within a run each finding is either held or in the single writer batch; the envelope writer is never reached. A repository leaves the journal only when every suite the journal holds for it, present in today's poll or not, was flushed and verified complete, so a held or absent sibling (Ruflo has six suites in one repository) keeps its first-observation clock and candidates.

**Gates, all fail-closed before any write.** `STEWARD_ISSUE_HYGIENE_V2=true` (workflow and CLI); the durable marker `UPSTREAM_STAGING_INITIALIZED=true` for a scheduled staged run (a missing journal is then a *lost* journal, never a first run); a missing, lost or corrupt journal stops the run with exit `3` before the writer (bootstrap findings included), saves nothing and never overwrites damage; an unknown poll stops with exit `3` and leaves the journal untouched; the deployed pre-write checks (release authority, one suite identity per upstream repository) run over the **whole** poll before any finding is filtered, so an urgent suite cannot write while a conflicting sibling is held (a refusal observes nothing and leaves the journal untouched). A writer failure (`IdempotencyLookupError`, `UmbrellaWriteError`) exits `3`, clears nothing, still saves today's observations, and the next run retries (the legacy writer is idempotent against the live umbrella).

**A writer return is not completion.** The legacy issuer records a failed child create without raising, and skips an umbrella that is already current without reconciling its children, so a retry alone would leave a missing child while the journal had been cleared. After the writer, each flushed suite is read back from a fresh GitHub snapshot: its umbrella must carry the flushed version and every added component must have its child intake. A missing child is created by one idempotent repair step (`staging.repairedChildren`) and read back again. A child counts as existing when it is open, or closed in the full `intake` or `upstream:child` history, or referenced by number in the umbrella's own `Child intakes:` comments, so a child a reviewer closed is never recreated; those reads are fail closed, and a child that cannot be proven never to have existed is not created (a closed listing whose size is an exact multiple of the page size cannot be confirmed by the shared reader and also fails closed). The deployed issuer itself still checks only open children when it writes a new or bumped umbrella; that pre-existing behaviour is unchanged. The read-back also compares the umbrella's payload with the one the flush intends, because the issuer skips a same-version umbrella without looking: a stale payload is reconciled the way the issuer's own update branch does (identity check, approval reset on any payload change, then the body write, with a comment naming the changed fields from `approval.changed_fields`) and re-read (`staging.reconciledPayloads`). The comparison settles link liveness first exactly as the planner does (L2: a component whose HEAD check hit a network error carries its recorded state), so a transient error never resets an approval. Across an in-place version bump the issuer would drop that state, so when a flushed finding has an unknown link the umbrella's payload is read **before** the writer runs (one extra open-list read, fail closed with no write) and the finding is settled against it; the writer then renders the carried rows in its one write. The comparison it compares only the legacy fields (`payloadSha256` dropped), with `linkLiveness` rows in one canonical order (component id, then the whole row), and a body the repair writes uses that same order, so row order alone never resets an approval or flip-flops a body. A same-version umbrella whose payload carries fields outside the legacy set (a batch `payloadVersion`/`candidates` payload) is not the legacy writer's: after the same identity check the deployed writer runs before its own skip (so a repository-envelope payload, or a batch payload naming another suite, stops the repair as an identity conflict instead), it is left alone (no reset, no body write, no child create, no reference comment) and reported under `staging.foreignPayloads`. It settles only when its own candidate rows (`owner/repo:slug`) cover every flushed component; otherwise the suite stays pending as `foreign-payload-uncovered` so the flushed adds are not lost with the journal entry. Each child is created at most once per run, after a fresh re-read; a create that raises, times out or returns no number is **ambiguous** and is resolved by reading GitHub, never by repeating it: a create that returned its number counts as landed even if the next LIST lags; one the re-read shows landed moves to `staging.ambiguousResolved` (annotated with its number); everything else stays in `staging.ambiguousCreates`, an exception by its type and a create that returned no number as `no-number (refused-or-unlisted)`, because the byte-pinned issuer hides the exit code and a list that does not show the child yet cannot tell a refusal from lag. An identity or release-source conflict met during the repair stops every further repair write of the run, as the issuer stops the whole run before any write (`staging.repairStopped`; later suites are `repair-stopped` and keep their journal entries). A repaired child is recorded as it lands and its reference comment is posted in a `finally`, so a later exception cannot orphan it. The child-reference comment is posted by the issuer without checking, so after the repair every current child of the umbrella (not only those created in this run) is checked for a whole-token `#N` reference, a missing one is posted once per run by the repair (a reference the writer claimed counts only once read back, because the issuer swallows a failed comment; if the writer's comment did land and the list lags, the one repeat is harmless; a reference the repair itself posted is never posted again in the run; an unreadable first read posts nothing, and an unreadable re-read keeps the list it had), and one still unconfirmed is reported (`staging.childRefsUnverified`) and blocks completion (`child-refs-unverified`): the journal entry stays pending and the next flush re-checks it. Today's observations are checkpointed to the journal **before** the first remote write, and an unexpected writer exception is an unsettled failure, so no exception can lose them. A suite that still cannot be verified keeps its journal entry, is reported under `staging.incomplete`, and the run exits `3`; the next flush repeats the same repair, which is what makes the retry reliable against a current umbrella. The issuer itself is unchanged and byte-pinned to production.

**Journal cache across reruns.** The journal cache key is `upstream-staging-journal-<run_id>-<run_attempt>`: `run_id` is shared by every rerun attempt and a cache key is immutable, so an attempt-less key would let a rerun advance the journal without being able to save it, and a later run would restore the stale entry. Restore takes the most recently created entry by prefix, which is the latest attempt's (`test_journal_cache_is_attempt_unique_and_restored_before_the_run_and_saved_after_it`).

**Activation runbook (founder-gated; the lead runs it after the founder authorizes):**

1. Set `STEWARD_ISSUE_HYGIENE_V2=true` (the hardened approve/reject/close-children jobs) if it is not already the intended state.
2. Bootstrap the journal with no GitHub write: dispatch `Upstream Watcher` with `child_mode=fanout`, `staging=weekly`, `staging_bootstrap=true`, `apply=false`. In `upstream-watcher-report`, `staging.journal.status` is `bootstrap`, `staging.writerCalls` is `0`. The journal is saved to the cache. Then repeat it without `staging_bootstrap` (marker still unset): the report must show `staging.journal.status` = `ok`, which proves the cache round-trips. `missing` (exit 3) means the save/restore did not work: **do not set the marker or the variable** until it reports `ok`.
3. Set `UPSTREAM_STAGING_INITIALIZED=true`, then `UPSTREAM_BATCH_STAGING=weekly`. The next 06:00 UTC run restores the journal, observes and holds; the first flush day (Monday) writes through the legacy writer once per flushed suite.
4. A red run with `staging-journal` in `unknownEvidence` wrote nothing and reset nothing. `lost` (cache eviction): dispatch with `staging_bootstrap=true` (explicit recovery re-observes current upstream state; candidates no longer upstream are gone and first-seen provenance restarts, marked `provenanceReset: true`). `corrupt`: delete the damaged journal and its cache entries, then recover the same way.
5. Monitor two weekly windows: issue creates and edits per week, `staging.urgent` (each names a real 404/410), `staging.held` and `maxHoldUntil`, `staging.absent`, `staging.writerCalls` (at most `1`), and journal failures.

**Rollback (instant, no code change):** unset or set `UPSTREAM_BATCH_STAGING=off`. The next scheduled run selects the unstaged `--scheduled-legacy-fanout` writer, byte-for-byte the deployed path; it neither reads nor writes the journal. Held observations lose nothing (they were derived from the same polls the unstaged writer rewrites daily), umbrellas already written stay valid, and re-enabling resumes from the same journal if it is still cached.

**Preserved fallback.** With `UPSTREAM_BATCH_STAGING` unset or `off` the schedule runs exactly the deployed unstaged `--scheduled-legacy-fanout` writer: the argument list is pinned byte-for-byte to the pre-change workflow by `test_schedule_matches_main_fanout_apply`, and nothing in F3b is reached.

**Both paths share one fail-closed gate, and today it blocks writes.** The M1 rule applies before either writer: if any suite's poll is unknown, the run exits `3` with zero writes. The scheduled runs of 2026-11-17 to 2026-11-22 all ended this way, on `ruvnet/agentdb` ("release source for ruvnet/agentdb must be ruvnet/agentdb; reconcile registry source/version metadata via canonical CLI", the C1/#1833 mismatch), so the unstaged writer has written nothing for those days. Weekly staging does not change this: until that registry metadata is reconciled through the canonical CLI, neither path writes issues. This change does not touch it.

**Disclosed limits.** (1) The legacy writer does not read the journal's per-candidate first-seen pins or transient candidates, so a candidate that appeared and disappeared inside a week is kept in the journal and the report (`staging.held`, `staging.absent`) but is not replayed into the legacy issue. (2) The unit is the suite the legacy writer already uses; repository-level single-umbrella batching across sibling suites belongs to the envelope writer once its settlement exists and a legacy-migration authorization lands. (3) An urgent finding that stays unchanged is rewritten daily by the legacy writer, exactly as today; the same holds for any suite that flushes while a sibling suite of the same repository is still held or absent, because the repository leaves the journal only when every suite it holds is resolved (pinned by `test_a_flushed_suite_is_rewritten_daily_while_a_sibling_stays_unresolved`). (4) It is an interim noise reducer, not envelope batching: legacy umbrellas stay per suite and per-candidate children are still created by the legacy writer. These limits are the price of not building a second live writer; the envelope slice removes them.

### F3a. Staged batching by review window (founder ruling #12, #2283)

> **P1 Candidate Scope (Historical Reference Only — Not Authorized):** Weekly staging activation, journal bootstrap/recovery dispatches, and rollback procedures in this section are **historical reference only — NOT authorized and NOT actionable on this P1 candidate**. Nothing here claims that `main`'s optional staging or hygiene configuration (`UPSTREAM_BATCH_STAGING`, `UPSTREAM_STAGING_INITIALIZED`, `STEWARD_ISSUE_HYGIENE_V2`) is activated. On this candidate branch, ordinary watcher runs are plan-only (`--staging weekly --apply` is fenced at exit `4` with zero writes after passing CLI/rollout checks; invalid invocations/rollout checks exit `1`; earlier unknown/poll/journal errors exit `3`). The historical design below is preserved verbatim for reference.

**Status: built, dry-run parity proven, review-rejected findings fixed, NOT activated by this change.** Founder ruling #12 (`founder/steward/decisions/steward-upstream-batch-rollout.json`) approves staged batching: upstream skills now change almost daily, the founder runs about one Class B pass a day or one batch a week, and the issue noise must drop. Default behaviour is unchanged: the daily schedule stays `fanout` and every code path below is inert while staging is `off`. Activation is the repo variable `UPSTREAM_BATCH_STAGING=weekly` (see the runbook).

What it does (`scripts/upstream_watcher/staging.py`, wired through `batch.run_batch(staging=...)`):

- **Observe daily, write weekly.** Every run still polls every suite and plans against live GitHub (reads only). A finding whose plan would write (create or update) is **held** unless one of three conditions releases it:
  - `flush-day`: today (UTC) is the flush weekday, Monday by default.
  - `window-elapsed`: the **first pending observation** of the change is already 7 days old. The clock is `pendingSince` in the journal, set when the watcher first observed the pending change and never moved by later observations, so daily releases cannot starve a flush and a missed flush day delays a write by at most one window. **Release age plays no part**: an old release plus a new non-urgent change observed on a Tuesday holds until Monday.
  - `urgent` (below).

  A hold makes zero GitHub writes: no umbrella edit, no approval reset, no comment, no label.
- **By upstream repository.** The unit is the existing one canonical open umbrella per `{owner}/{repo}`. A flush updates that umbrella in place (never a new issue per commit or per update). A held suite is reported under `report.staging.held` with `suite`, `version`, `pendingSince`, `candidateIds`, `nextFlush` and `maxHoldUntil`.
- **Closed umbrella = completed epic (ruling #6).** Staging never edits, comments on, labels or reopens a closed umbrella and never treats one as a hold target. A finding it already processed stays `suppressed-processed`. New changes wait for the window, then start a new batch, carrying the unresolved rows forward exactly as before. **Closure during a staged write:** immediately before EACH mutation of an existing umbrella (comment, label edit, body edit, record comment, comment delete) a staged run re-reads the issue (`batch.ClosureGuard`). If it is closed, that suite's remaining writes are aborted, the suite is re-planned as a new batch (or found already processed), and the event is reported under `staging.closedDuringWrite` with a `::warning::`. The same guard covers a records-mode create: after the placeholder umbrella exists, every record comment and the body switch re-reads it first. If it was closed, the remaining writes are aborted, the record comments already written stay on the closed issue (recoverable), and the re-plan sees that closed placeholder as ambiguous evidence and stops the suite (exit 3, `blocked-identity`) instead of opening a second umbrella. GitHub has no atomic "write only if still open", so a human closing the issue in the sub-second gap between the guard's read and the mutation that follows it can still receive that one write. That residual race is accepted and cannot be closed from the client.
- **Pending observations are durable and feed the flush; they are never dropped.** The journal (`--staging-journal`) is required state. Per repository it keeps `pendingSince`, each version seen, and each candidate row seen (the full unchecked row with first and last seen version), deduplicated: a same-day rerun changes nothing, a later day bumps `observationDays` and `lastObserved`. Before planning, the stager annotates the finding from the journal: a candidate keeps the version it was **first** seen at (not the flush version), and candidates seen during the window but gone from the fresh poll are replayed as ordinary rows, so the umbrella ends up with exactly the rows daily unstaged runs would have accumulated (rows are never dropped). Escalated, tracked and rejected dispositions and child links live on the umbrella rows and are merged by the planner as before; a hold writes nothing, so they cannot be disturbed. **Pending rows are cleared only when demonstrably incorporated:** the umbrella write that carried them succeeded; or the plan is a no-op because the umbrella already holds them; or a closed umbrella that suppresses the finding already carries them **with their provenance**: every journaled candidate, still present or vanished, must be in the closed umbrella's full rows (read from its record comments in records mode) with the same first-seen version and, for a vanished one, the same last-seen version. Identity alone is not a handoff. If no covering closed umbrella carries that state, the finding is not treated as processed: a new batch is started and the rows ride in it, and the closed issue is never edited. **Still-present candidates: the umbrella wins.** A row already on an umbrella (open or carried forward from a closed one) for a candidate that is still present upstream keeps that umbrella's provenance; the journal postdates it in staged operation. **Vanished candidates carried from a closed umbrella keep their exact journal provenance:** a row carried forward from a closed umbrella has no other true record of a candidate that vanished upstream, so when the replay meets it (inline or records mode) the new batch gets the journal's `firstSeenVersion` and `lastSeenVersion`, while the row's disposition, status and child link are preserved and the closed umbrella is not edited. **A row already on the OPEN umbrella is never overwritten:** it keeps its own older first-seen (earliest true observation wins), whatever the journal holds. A suite with no finding stays pending and is listed under `staging.absent` on every run until a finding returns; it never expires. A failed registry, list, get or precheck read leaves the journal exactly as it was (and a run that stopped on a failed read reports no absence). Vanished candidates are also listed as `transientCandidates` in the report, including when the fresh plan is a no-op or suppressed (`staging.settled`).
- **A missing or corrupt journal fails closed and stops the run before ANY GitHub write.** The run records `staging-journal` as stopped unknown evidence, so neither the suite writes nor the bootstrap-findings pass (`create_issues`) runs; every suite is held, urgent findings are listed under `staging.urgentBlocked`, the run exits 3. Nothing resets silently. Corrupt means unreadable, a wrong schema version, or a failed self-digest (any hand edit, such as moving `pendingSince`). A corrupt journal is never overwritten and `staging_bootstrap` does not cure it: delete it (and its cache entries) first. **First-ever bootstrap versus loss:** a durable `initialized` marker outside the cache, the repo variable `UPSTREAM_STAGING_INITIALIZED=true` (the workflow reads it and passes `--staging-initialized`), tells them apart. Without the marker a missing journal is a first run, allowed only with the explicit `--staging-bootstrap` (dispatch input `staging_bootstrap`; the schedule never bootstraps). With the marker a missing journal is a **lost** journal (cache eviction): the run fails closed until an explicit recovery dispatch with `staging_bootstrap=true`. **Recovery re-observes the current upstream state and nothing else: nothing is reconstructed from anywhere else.** The permitted loss is exactly two things: (1) observations of candidates that are no longer present upstream; (2) for candidates still present upstream, their first-seen provenance (version and time) restarts at the recovery observation, as does the first-observation clock. Every candidate still present upstream reappears as a row. **Every row first observed during a recovery carries `provenanceReset: true`** (shown as "(provenance reset)" in the batch table and listed on the report's staging row) so the loss is auditable; rows already on an umbrella keep their provenance and are not marked. Nothing else is lost. A scheduled staged run refuses to start at all unless the marker is set, so an eviction after activation is always recognised as a loss.
- **Urgent is narrow.** Only a `linkLiveness` row with HTTP status **404 or 410** on a registry-tracked component, in a check that actually ran. Liveness is checked only when a release finding is computed (deployed behaviour, **unchanged by staging**), so "urgent" never means "a link died that nothing checked". Not urgent: a new version, a component add or remove, name drift, 403/429/5xx (rate limit or transient, see L-4), a network error (never hashed), or any non-integer status. Urgent bypasses only the delay. The write is still the one umbrella update, and an unchanged payload is still a no-op, so an unchanged dead link never causes a second write the next day.
- **Bootstrap findings are not staged, but they are stopped by a journal failure** (see above). **`--escalate`, `--challenge-watch` and `--challenge-only` cannot be combined with `--staging`** (and neither can `GAIA_CHALLENGE_WATCH_ENABLED`): they are separate write paths that never load the journal, so the CLI rejects the combination (exit 1) before anything runs. Run them without `--staging`; the workflow already does (its escalation branch and the challenge-watch job never pass staging flags). `--reset-records` is refused with staging on.

Switch (all default off):

| Control | Meaning |
|---|---|
| CLI `--staging off\|weekly` | Default `off`. `weekly` requires `--child-mode batch` and `--staging-journal FILE`. Also `--staging-bootstrap`, `--staging-flush-day`, `--staging-as-of ISO` (replays). |
| CLI V2 gate | A staged `--apply` refuses to start unless the environment has `STEWARD_ISSUE_HYGIENE_V2=true` (exact), before the registry poll and before any write. A dry run never needs it. The workflow passes the repo variable of the same name and also checks it. |
| Repo variable `UPSTREAM_BATCH_STAGING` | Unset or `off`: deployed behaviour. `weekly`: the **scheduled** run moves to `--child-mode batch --staging weekly`. Still needs `STEWARD_ISSUE_HYGIENE_V2=true` for apply and fails closed without it. |
| Dispatch input `staging` | `inherit` (default, follow the variable), `off`, or `weekly` (requires `child_mode=batch`). Use `weekly` with `apply=false` for a dry run on the runner. |
| Dispatch input `staging_bootstrap` | Allow a missing journal once: a first-ever bootstrap, or (marker set) an explicit recovery. Never for a corrupt journal. Dispatch only. |
| Repo variable `UPSTREAM_STAGING_INITIALIZED` | The durable initialized marker (set by the lead after the first bootstrap; the watcher cannot set repo variables). Required for scheduled staged runs; makes a missing journal a recognised loss. |

**Journal persistence (historical reference — NOT authorized or actionable on this P1 candidate):** only when staging is on, two gated steps restore and save `generated-output/staging-journal.json` through `actions/cache` (a new key per run, newest prefix match restored). The journal is written on `--apply`, or on an explicit bootstrap (so a bootstrap dry run creates it without any GitHub write). Caches can be evicted, which is why a missing journal fails closed instead of resetting.

**Activation runbook (historical reference only — NOT authorized or actionable on this P1 candidate; does not claim `main`'s optional configuration is activated; lead, after independent verification of the parity report):**

1. Confirm `STEWARD_ISSUE_HYGIENE_V2=true` (the hardened approve/reject/close-children jobs) is the intended state.
2. Bootstrap the journal with no GitHub write: dispatch `Upstream Watcher` with `child_mode=batch`, `staging=weekly`, `staging_bootstrap=true`, `apply=false`. Read `upstream-watcher-report`: `staging.journal.status` is `bootstrap` and nothing was written. The journal is saved to the cache.
3. Set the repo variable `UPSTREAM_STAGING_INITIALIZED=true` (the durable marker), then `UPSTREAM_BATCH_STAGING=weekly`. The next 06:00 UTC run restores the journal, observes and holds; the first flush day writes one umbrella update per upstream repository.
4. If a run goes red with `staging-journal` in `unknownEvidence`, **nothing was written** (not even bootstrap findings) and no state was reset. `lost` (cache eviction): re-dispatch with `staging_bootstrap=true`; that recovery re-observes the current upstream state, every candidate still present upstream reappears. `corrupt`: delete the damaged journal and its cache entries (`gh cache delete`), then recover the same way. **Recovery loss, stated plainly:** observations of candidates no longer present upstream are gone, and for candidates still present their first-seen provenance (version and time) restarts at the recovery run; those rows carry `provenanceReset: true`. Nothing else is lost.
5. Monitor two windows: issue creates and edits per week (at most one per repository per flush plus urgent), `report.staging.urgent` entries (each names a real 404/410), `staging.closedDuringWrite`, `staging.absent`, and that no suite is held past `maxHoldUntil`.

**Rollback (historical reference only — NOT authorized or actionable on this P1 candidate; instant, no code change):** delete or set `UPSTREAM_BATCH_STAGING` to `off`. The schedule returns to deployed `fanout` on its next run. Held observations need no cleanup because nothing was written for them; the journal cache is inert while staging is off and expires on its own (the marker variable can stay or be deleted). Umbrellas already written stay valid under either contract (the batch umbrella is the same one that `--child-mode batch` writes today). To also leave the batch contract, unset `STEWARD_ISSUE_HYGIENE_V2`, which restores the exact legacy job bodies. Rolling back does not need the journal (and does not undo a recovery: rows marked `provenanceReset: true` keep the marker): the next unstaged run recomputes the finding from the live release and registry. Pending rows that were never flushed are not written by an unstaged run, so a candidate that vanished upstream before the rollback is not recovered; it remains in the journal cache and in the uploaded run reports. **Recovery loss survives a rollback:** if a journal recovery happened before the rollback, the permitted loss stands (observations of candidates no longer present upstream are gone, and first-seen provenance of candidates still present restarted at the recovery run); the affected rows keep `provenanceReset: true`, so it stays auditable. Nothing else is lost.

**Known limits.**

- Link liveness is computed only when a release finding exists (an unchanged release skips it). This predates staging and is not changed here, so a link that dies between releases is found at the next release, not immediately. "Urgent" means a 404/410 observed in a liveness check that ran.
- The closure guard narrows, but cannot eliminate, the race between its read and the mutation that follows it (see above).
- A missing or corrupt journal blocks every write, urgent ones and bootstrap findings included, until it is restored or explicitly recovered. Recovery loses observations of candidates no longer present upstream and restarts first-seen provenance for those still present (marked `provenanceReset: true`).

**Dry-run parity.** `tests/upstream_watcher/parity_2283.py` replays recorded findings through legacy fanout, unstaged batch and staged batch (hold day, then flush day) against the 2026-10-21 live-family census (`tests/upstream_watcher/fixtures/live_families.json`) and a synthetic daily-release week; `test_staging_parity_2283.py` pins the results. Run `python tests/upstream_watcher/parity_2283.py` for the JSON report. Parity means every candidate the legacy fanout would file or adopt is a retained row in the batch record with its disposition intact, and that the staged flush rows equal, field for field, the rows that daily unstaged batch runs accumulate (including a candidate that appeared and vanished within the window, retained with its first and last seen version).

### F4. State storage — where does `upstream.version` live

**Decision: frontmatter `upstream:` block AND timeline events. Both. Same pattern as `level` today.**

Frontmatter answers "current version." Timeline answers "how did we get here." No orphan state files (rejected: `registry/upstream-state.json` would create a new file class outside Class P / Class S, invitation to drift).

See [Data model](#data-model) for exact schema.

### F5. Cadence & trigger

**Decision: `workflow_dispatch` manual only for V1. Daily cron block written but commented out with V1.1 sunset TODO.** *Not the live state: the schedule is uncommented in `upstream-watcher.yml`. See [Runtime](#runtime--trigger-cadence-notifications) and [Open questions](#open-questions-curation-policy-not-infra).*

Why manual first: control, verify outputs are useful before making it ambient. Enabling cron is a one-line change once trusted.

**Notifications-inbox hybrid.** The bot account (`nova-gaia` or equivalent) watches each suite's upstream repo at "Releases only." The watcher's cheap wake-up signal is `GET /notifications` (one API call, aggregated across all watched repos). Authoritative version comparison is still `GET /releases/latest` per matched repo. Watch subscription state is synced from registry via `scripts/upstream_watcher/sync_watches.py` (separate `workflow_dispatch` invocation, not on the hot path).

**Rejected:**
- *Daily cron V1* — fine, but no reason to enable before manual runs prove outputs.
- *Weekly cron* — loses currency for no material CI savings.
- *Webhooks* — requires upstream repo owner consent (non-starter).
- *Manual-only permanently* — quiet rot. Sunset condition documented in workflow YAML.

### F6. Approval mechanics

**Decision: label-driven, gated on child intake resolution.**

- Maintainer applies `upstream:approved` to the umbrella issue.
- Workflow fires on `issues.labeled`, checks that all child intake issues are closed (accepted or rejected), then runs `gaia dev sync-upstream <skill-id> --tag <tag>` on a fresh `review/meta/upstream-<skill>-<version>` branch and opens a **draft PR**.
- If child issues are still open, workflow comments back: `Cannot sync yet — 2 child intakes still open: #123, #124.` No PR opened. Reapply label after children close (or a re-trigger workflow fires automatically on the last child's `issues.closed`).
- `skip-child-gate` label bypasses the check (documented, auditable, follows existing `skip-*` convention).

Draft PR is human-merged as normal. Auto-merge is never enabled.

**Rejected:**
- *Comment-command grammar (`/approve`)* — over-engineered for V1.
- *Issue-close as intent* — conflates intent-to-act with action-took-effect.
- *Checkbox-driven partial approval* — good V1.1 refinement; ship all-or-nothing first.

### F7. Description drift

**Decision: dropped from V1. Replaced with link liveness check.**

Rationale: the registry's `description` field is a **curatorial artifact** (our editorial voice), not a mirror of upstream text. Chasing upstream description changes is chasing noise. Suite-root `SKILL.md` presence is not a stable invariant across upstream repos (verified: `mattpocock/skills` has none at root; `garrytan/gstack` does). README parsing is brittle.

What we actually care about on release day:

- ✅ Version tag advanced
- ✅ Component list changed (adds / removes)
- ✅ Pointers still work (`links.github` HEAD-check)

Description staleness, if a maintainer feels it, is refreshed via a normal `review/meta/` PR. The watcher stays out of the editorial layer.

### F8. Deprecation of dropped components

**Decision: freeze, don't delete.** Set `installable: false`, append `timeline.action: upstream_deprecated`, keep the record. History, badges, TM leaderboard entries survive.

See [Deprecation policy](#deprecation-policy--freeze-dont-delete).

---

## Data model

New optional frontmatter block on `registry/named/<contributor>/<skill>.md`:

```yaml
upstream:
  repo: mattpocock/skills                          # derived from links.github; stored to catch config drift
  version: v1.0.3                                  # last synced release tag
  releasedAt: '2026-06-14T00:00:00Z'               # from GitHub release.published_at
  syncedAt: '2026-06-14T08:12:04Z'                 # when the sync commit landed on main
  sourceUrl: https://github.com/mattpocock/skills/releases/tag/v1.0.3
  mode: components                                 # "components" | "version-only" (auto-detected)
```

Timeline gains two new `action` values (add to enum in `registry/schema/namedSkill.schema.json`):

- `upstream_synced` — a new upstream release was recorded. `previousValue` = old version tag, `newValue` = new tag. Details includes bot-signed provenance.
- `upstream_deprecated` — a component was frozen because upstream dropped it from a suite. Details includes umbrella + version that removed it.

**Schema changes.** `registry/schema/namedSkill.schema.json`:
- Add `upstream` object property (optional).
- Extend `timelineEvent.action` enum with the two new values.

Both changes must ship on a `schema/` branch per `CLAUDE.md` branch-scope rules. Schema and its bundled snapshot in `src/gaia_cli/data/registry/schema/` move in lockstep.

---

## Issue shape

### Umbrella issue (`[upstream:release]`)

Structural mirror of `.github/ISSUE_TEMPLATE/new_skill_intake.yml`: markdown intro → machine-readable payload → human summary → label vocab → reviewer actions.

**Title:** `[upstream] mattpocock/skills → v1.1.0`

**Labels applied by crawler at creation:** `upstream:release`, `needs-triage`.

**Body sections** (in order):

1. **Intro** (static markdown block explaining what an upstream issue is).
2. **Machine-readable payload** — a JSON block inside `<!-- gaia-upstream-payload ... -->` HTML comments. Contains: `payloadVersion` (2), `skillId`, `previousVersion`, `newVersion`, `releasedAt`, `sourceUrl`, `componentAdds[]`, `componentRemoves[]`, `linkLiveness[]` (component id → HTTP status), `nameDrift[]`, `candidates[]` (the batch record, one row per added component) and `payloadSha256` (SHA-256 of the canonical payload without that field; equal hash = nothing changed). This is what the approval workflow reads to determine what to sync. Never edited by hand.
3. **Version** — human-readable "was v1.0.3 → is v1.1.0; released 2026-07-05."
4. **Batch review** — a table with one addressable row per candidate: `cand:<id>`, suggested ID, status (`new`, `tracked`, `present`, `rejected`, `escalated`), registry / tracked / prior-disposition prechecks, child link and seen versions. Removed components are listed as `- removed-old-component (freeze)`. Each row carries the full intake fields in the payload, so escalation needs no re-crawl.
5. **Link liveness** — human-readable table of any 4xx/5xx responses with the specific broken paths.
6. **Label vocab** — the [Labels](#labels) table copy-pasted verbatim into the body. Rationale: maintainers unfamiliar with the flow learn it in-context, not via a hunt for docs.
7. **Reviewer actions** — 4-row action table (apply `upstream:approved`, `upstream:rejected`, `upstream:needs-info`, or `skip-child-gate` + `upstream:approved`).

### Child intake issue (`[intake]`)

Created by the watcher **only when a batch row is escalated** (`--escalate <candidate-id>` or the `escalate_candidate` workflow input), or in `--child-mode fanout`. An open child that already carries the suggested id is adopted, never duplicated. Populated from the crawler's best guess (id from upstream path, name from SKILL.md title if present, `links.github` blob URL, upstream author from repo owner, evidence entry pointing at the SKILL.md).

Uses the existing intake template. Header note: `Auto-populated by upstream watcher. Umbrella: #122.` Labels: `intake`, `needs-triage`, `upstream:child`.

Reviewed via the standard intake protocol. Acceptance triggers a `gaia dev add` mutation on the same `review/meta/upstream-<umbrella>` branch (or a sibling branch — implementer's call, but simpler if shared).

### Bootstrap issue (`[upstream:bootstrap]`)

Fired once per suite on the crawler's first ever run. Body: "We've never tracked this suite. Approve to baseline at current upstream version `v1.0.3`." No component diff, no proposal — just a one-time human confirmation that the derived `owner/repo` is correct before the crawler starts baselining. Applying `upstream:approved` writes the initial `upstream:` frontmatter block via `gaia dev sync-upstream --bootstrap`.

**The watcher never applies `upstream:approved` to a bootstrap (M3).** It creates the issue with `upstream:bootstrap` only and never dispatches `upstream-approve.yml`, in either mode. A human reads the proposed baseline and applies the label. The body says so (M4): it does not claim the baseline is approved. When an open bootstrap moves to a newer version while a human holds `upstream:approved`, the approval is removed and `upstream:needs-info` applied, with one note (H1: approval never survives a version change). The reset reads the issue's labels live at reset time, not from the run-start snapshot, so an approval applied after the snapshot is seen (D8). A failed read stops the run before the body is written. The watcher does not re-approve it.

**Canonical bootstrap per skill (founder correction, PR #2133).** A bootstrap is identified by its skill, parsed from the title, and at most one is open per skill. A closed `upstream:bootstrap` never blocks a new one: when none is open, a new one is created and the closed issue is left alone. The open list is read again right before a create, so a concurrent baseline is adopted. A bootstrap update that GitHub refuses is unknown evidence (L4): the run exits 3.

Alternative implementation: a single consolidated bootstrap issue listing all suites. Faster to close, less audit granularity — implementer's call.

---

## Labels

Add to `.github/labels.yml` (create the file — repo currently has none; use `github-labeler`-compatible format) or a one-time `scripts/setup-labels.sh` if preferred.

| Label | Applied by | When | Effect |
|---|---|---|---|
| `intake` | crawler / human | new-skill intake issue creation | **Note: missing on repo today (latent bug); create alongside upstream labels.** |
| `upstream:release` | crawler | umbrella creation | categorization |
| `upstream:child` | crawler | escalation of a batch row, or fanout child creation | links to umbrella (`Umbrella: #N`) |
| `upstream:bootstrap` | crawler | first-poll baselining | one-time; distinct workflow trigger |
| `needs-triage` | crawler | any issue creation | standard triage flow |
| `upstream:approved` | maintainer (never the watcher) | after review | fires sync workflow (gated on child resolution). Required on an open issue; the workflow refuses a closed or unapproved one (L3). A labeler the Verifier guard denies loses it (L1) |
| `upstream:rejected` | maintainer | after review | closes the issue as not planned. On an umbrella, the cascade closes each open child whose body names it, labelling each child `upstream:rejected` first (L5). A rejected umbrella also settles its childless rows as `rejected` for the next umbrella (M3). A closed `upstream:rejected` bootstrap is never recreated for its version (H3) |
| `upstream:needs-info` | maintainer; watcher on approved reset | after review, or when an approved umbrella's hashed payload changes (H1: a new version, a removed component, a changed liveness or name-drift row, a changed candidate row) | holds; no automation fires. The watcher removes `upstream:approved`, adds this label and posts one comment (once per payload) naming the approved version, the new version and the changed fields |
| `skip-child-gate` | maintainer (rare) | with `upstream:approved` | bypasses the child-resolution gate only; never closes, accepts or rejects a child or the umbrella. Honoured only from a Verifier or an allowlisted actor (L5); any other labeler loses the label |

Cross-link this table into `docs/agents/triage-labels.md`.

---

## Approval mechanics

### Workflow: `.github/workflows/upstream-approve.yml`

**Trigger:** `issues.labeled` filtered to `upstream:approved`. Issue numbers from `workflow_dispatch` must be digits and reach the shell only through `env:` (M9). No workflow input is interpolated into a `run:` block.

**Steps:**

0. Build the base `registry/named-skills.json` index (`scripts/assemble_gaia.py`, `scripts/generateNamedIndex.py`). The file is gitignored, so it is absent from a fresh checkout (H1, same fix as #1815 in `meta-guard.yml`).
1. Guard: the labeler must be a Verifier, or allowlisted. `approval.verifier_status` decides against the freshly built index. A missing, unparseable, empty or non-list-bucket index is a denial. There is **no bootstrap grant** (M1): an index with no authorised Verifier denies every actor, and only the allowlist can authorize one. Star levels are normalised (int `4`, `'4'`, `'4★'` and `'★★★★'` are all 4-star), and handles match case-insensitively (L9). The subject is the **labeler of the approval** (D3). The allowlist (`approval.allowlisted`) is the lockout escape hatch, and it needs the sender's user type (M2). The bot logins `github-actions[bot]`, `github-actions`, `codex`, `jules`, `claude-bot` and `gemini-bot` are trusted only for a `Bot` sender. **C9 (M-1):** no other `[bot]` login is trusted, whatever its suffix. Any GitHub App can carry that suffix, so `dependabot[bot]`, `renovate[bot]` and an arbitrary app are not allowlisted and are denied unless the Verifier index authorises the labeler. The human handle `mbtiongson1` is trusted only for a `User` sender with id `153011150`. A human account named `codex` is refused. On a labeled or opened event the sender is the labeler. On a `workflow_dispatch` by a Bot (`github-actions[bot]`, which is how `upstream-close-children` re-fires), the run is accepted only when `refire=true` **and** the most recent `labeled` event for `upstream:approved` (paginated issue events, fail closed) was applied by an allowlisted actor or a Verifier. Otherwise it is denied. A human dispatch still needs a Verifier actor. **Every denial posts a comment and removes `upstream:approved` (L1)**, as the reject guard removes `upstream:rejected`. The reject guard applies the same rules. The allowlist is the only way to authorize an index that names no Verifier, so keep it short.
1a. Verify the issue is open and still carries `upstream:approved`, on every trigger including `workflow_dispatch` (L3). A closed issue or one whose approval was withdrawn syncs nothing.
2. Parse and verify the payload. The digest is recomputed from the extracted payload. A stored `payloadSha256` that does not match fails closed with a comment: the body was edited after its digest was written (D1b). The payload block ends at its own `\n-->` line, so `-->` inside a JSON string cannot end it early (D7). A legacy payload with no stored digest is accepted.
2a. **Approval covers this payload (D1b).** The approval marker `<!-- gaia-upstream-approval payload=<sha256> -->` is a comment written by the watcher's own login and `Bot` type, and it names the digest a reviewer approved. On a labeled event the guard has just authorized the labeling, so the job records the digest it sees as the approval, once. On a dispatch (a re-fire or a manual re-run), the payload syncs only when the latest watcher-authored marker names the same digest. Otherwise the run refuses with a comment. A marker written by a human is not an approval. An umbrella approved before this change has no marker, so its `upstream:approved` is re-applied once. **H1, the labelled body:** on an `issues` event the digest is also recomputed from `github.event.issue.body`, the snapshot the Verifier labelled. If it differs from the digest of the body re-read at extract time, the job refuses with `payload changed after approval; re-apply the label`. No marker is minted and nothing is synced, so an edit between the label and the run is never approved by that label.
3. Child gate. Find open child intakes with a paginated REST LIST of open `upstream:child` issues, keeping those whose body has the `Umbrella: #N` line for this umbrella (exact number match). For a `payloadVersion: 2` umbrella, also verify each `candidates[].child` number live by GET and count any that is open. The gate never uses `gh issue list --search`, because search lags issue creation and can hide a child. Batch rows without a child do not gate. If any child is open AND `skip-child-gate` is not applied, comment on the umbrella and exit 0 (no failure — this is expected state). A candidate child that answers HTTP 404 or 410 is absent: it does not block, and the job prints a notice naming the number. If a list or any other get fails, or a candidate child link is malformed, comment on the umbrella and exit 1: the gate fails closed, so no sync branch or PR is created. Once the gate blocks, every later step is skipped. Each step after the gate is guarded by `success() && steps.child_gate.outputs.gate_passed == 'true'` (H4): a step that declares its own `if:` drops the implicit `success()`, so the gate output alone would let a failed sync step be followed by a freeze, a commit or a PR. A test asserts this for every post-gate step. `skip-child-gate` bypasses this gate only. It never closes, accepts or rejects a child or the umbrella. **L5:** the bypass is honoured only when the most recent `skip-child-gate` labeling was by an allowlisted actor or a Verifier (`approval.skip_label_authorized`, read from the issue events). Any other labeler's label is ignored here, with a `::notice::`, and the gate applies. A lookup that fails is fail closed.
3a. Count unresolved candidate rows (same rule as carry-forward). When the count is above zero, the draft PR body uses `Refs #<umbrella>` and states `Umbrella stays open: N unresolved candidate row(s).` When it is zero, the body uses `Fixes #<umbrella>`. A v1 payload has no rows and keeps `Fixes`.
3b. **Re-verify before the sync (D6).** Immediately before the branch and the sync, the job re-reads the umbrella. It must still be open, still carry `upstream:approved`, hash to the digest that was verified in step 2, and have a marker for that digest. Any mismatch refuses the sync before the branch is touched.
4. Checkout `main`, create branch `review/meta/upstream-<skill>-<version>`. A remote branch is replaced only when every listed commit has the bot as its GitHub author **and** committer, so a null author or a name-only `github-actions[bot]` refuses the reuse (D5). If that branch already exists on origin (a re-run for the same version, M5), its commits are compared with `main` through the GitHub compare API. The remote branch is replaced only when the comparison lists every commit and all of them are authored by `github-actions[bot]`. Any other commit, or a truncated list, is refused before any sync, with a comment on the umbrella. The commit step then pushes with `--force-with-lease` against the exact sha that was read, so a racing push fails rather than gets overwritten. The draft PR lookup and the umbrella comment lookup both fail closed: a failed lookup stops the job rather than opening a duplicate PR or comment.
5. Run `gaia dev sync-upstream <skill-id> --tag <tag> --source-url <url>` (writes frontmatter block + appends timeline event atomically).
6. For each `componentRemoves[]`: run `gaia dev freeze <component-id> --reason "removed from <umbrella>@<version>"` (writes `installable: false` + timeline `upstream_deprecated`). A failed freeze fails the job, comments on the umbrella and opens no PR (L4).
7. Run `gaia dev docs` to regen Class S artifacts (per docs-cohesion Guard E). A failure fails the job and opens no PR (L4).
8. Commit, push, open **draft** PR titled `[upstream sync] <skill-id> → <version>`, body links back to umbrella and lists changes. The body states the freeze count that actually happened (L4). The body's Scope section states that approval confirms the version bump only. It does not accept any batch row, and rows not escalated to a child stay open candidates in the umbrella. The closing line is `Fixes #<umbrella>` only when no row is unresolved (step 3a); otherwise it is `Refs #<umbrella>` with the `Umbrella stays open` line.
9. Comment on umbrella: `Draft PR #999 opened: <url> -- Approval confirms the version bump to <version> only. Batch rows not escalated to a child intake stay open candidates here and are not accepted. Auto-closes this umbrella on merge (Fixes #<umbrella>).` When rows are unresolved, the last sentence reads `Umbrella stays open: N unresolved candidate row(s)` instead.

### Workflow: `skip-child-gate-guard` job (L5)

`upstream-approve.yml` runs a second job on `issues.labeled` for `skip-child-gate` only. It applies the step 1 rules to the labeler (a Verifier, or an allowlisted actor by sender type and id). A labeler who is not authorized loses the label, with a comment, and the job fails. The child gate above also ignores an unauthorized label, so a removal that lags an approval cannot bypass the gate.

**Concurrency (L4).** The approve workflow sets `cancel-in-progress: false`. A denied or superseded run never cancels a Verifier sync already in flight. A second approve run queues behind it in the same group.

**The shared payload block (L3).** Every reader of an umbrella body imports `PAYLOAD_RE` from `scripts/upstream_watcher/markers.py`: `approval.py`, `batch.py`, `records.py`, and the inline scripts in `upstream-approve.yml` and `upstream-close-children.yml`. A parity test fails if any copy reappears.

### Workflow: `.github/workflows/upstream-close-children.yml`

**Trigger:** `issues.closed`.

Filters to issues labeled `upstream:child`, finds the umbrella (from body reference), checks if all siblings are now closed, and if the umbrella already has `upstream:approved` applied, re-fires the approve workflow via `gh workflow run upstream-approve.yml` targeting the umbrella. Small; ~30 lines.

Both the sibling check and the reject cascade use the same paginated LIST and `payloadVersion: 2` candidate verification as the approve gate, never search. A failed lookup fails the job. The sibling check then does not re-fire approve, and the cascade closes nothing.

Also handles the reject cascade: if an umbrella is closed as `upstream:rejected`, auto-closes any still-open `upstream:child` issues that reference it, and comments the batch row ids (`cand:<id>`) that the rejection covers. Rows are retained in the payload and never removed.

**Lookups fail closed (M2).** The umbrella state read (Case 1) and the rejected-label read (Case 2) are errors when they fail, never read as "no action". Nothing is re-fired and nothing is closed on a failed lookup.

**Closed children keep their rejection (L5).** Before the cascade closes a child, it labels the child `upstream:rejected` (`gh issue edit --add-label`), then closes it with `not planned`. A closed child carrying that label is rejection memory: the prechecks suppress its row in later runs. The cascade acts with `GITHUB_TOKEN`, so its label and close events do not start new workflow runs, and `upstream-reject.yml` is not re-entered for these children.

**Ownership proof (M7).** A candidate row's `child` link can point at a child that another umbrella now owns. The cascade therefore closes a child only when that child's own body names `Umbrella: #<this umbrella>`. Any other child is skipped and logged, and a child whose body cannot be read is not closed and fails the job.

**Re-fire (M8, D3).** The re-fire passes `-f refire=true`. The approve guard accepts a bot re-fire only when the labeler of the approval is a Verifier (see step 1). The job holds `actions: write` (job scope only) so `gh workflow run` can re-fire approve. A failed dispatch is an `::error::`, a marker comment on the umbrella, and a failed job. It is never a silent warning.

---

## Runtime — trigger, cadence, notifications

### Trigger and inputs

`.github/workflows/upstream-watcher.yml` runs on manual dispatch and on a daily schedule (06:00 UTC, `--apply`). Dispatch inputs:

- `skill_id` — poll one suite only.
- `apply` — default `false` (dry-run). On separately deployed pinned `main`, selects issue creation/updates; on this candidate branch, ordinary watcher `--apply` routes are deliberately plan-only (`exit 4`, zero issue effects if planning reaches the apply hold; `exit 1` on invalid/rollout checks; `exit 3` on genuine earlier unknown/poll errors).
- `escalate_candidate` — batch-row selector (for example `garrytan/gbrain:foo`, paired with `apply`). On separately deployed pinned `main`, creates or adopts one intake child then exits; on this candidate branch, `--escalate` is held read-only at the watcher CLI (`exit 3`, zero writes) until exact named-selector escalation is qualified.
- `staging` — `inherit` (default), `off` or `weekly`: staged weekly batching (see [F3a](#f3a-staged-batching-by-review-window-founder-ruling-12-2283)). `staging_bootstrap` allows a missing journal once (first bootstrap, or an explicit recovery after a loss). `weekly` with `child_mode=fanout` is the weekly-gated legacy fanout ([F3b](#f3b-weekly-gated-legacy-fanout-the-activation-path)): a dispatched run is an observation only and never writes; `weekly` with `child_mode=batch` stays the plan-only envelope route. Not activated; the repository variable `UPSTREAM_BATCH_STAGING` is unset.

The workflow uploads `generated-output/upstream-watcher-report.json` as `upstream-watcher-report`. The daily `06:00 UTC` schedule explicitly retains `main`'s unstaged legacy `fanout --apply` path through `issuer.create_issues`, after the full poll succeeds. With `UPSTREAM_BATCH_STAGING=weekly` it instead selects the weekly-gated legacy fanout (F3b), restores and saves the journal, and requires `UPSTREAM_STAGING_INITIALIZED=true` and `STEWARD_ISSUE_HYGIENE_V2=true`; with staging unset or `off` it does not load or save the journal. Manual dispatch and local CLI runs route through the `run_repository_batch` (`gaia-upstream-repository` v2) planner with writes disabled:

- **Safe ordinary read-only invocation:** `--child-mode batch --dry-run` (`apply=false`, staging `off`) polls and plans repository envelopes (`exit 0` on a clean plan with `outcome: "planned"` for valid unheld repositories and `outcome: "held"` for explicit known legacy holds, reporting `writeReadiness: false` and `executionHold: "watcher-plan-only-guard-blocks-envelope-apply"` while the entry-point plan-only fence is active, with zero actual mutators; `exit 3` on unresolved `unknownEvidence`).
- **Exit-code precedence:** CLI/argument validation and staging rollout gates can exit **`1`** before polling; poll errors, inventory mismatches, blocked staging journals, or unresolved `unknownEvidence` exit **`3`** (do not generalize `exit 3` as "zero writes" if an error occurs partway through an apply); all non-scheduled envelope CLI `--apply` routes (including unstaged `--child-mode batch --apply`, `--child-mode fanout --apply`, `--staging weekly --apply`, and `--reset-records ... --apply`) are fenced plan-only (`plan_only=True`) and exit **`4`** *when planning reaches that hold* with zero actual issue mutations (`actualIssuesCreated: 0`, `actualIssuesUpdated: 0`), while direct offline calls to `run_repository_batch(..., apply=True)` remain testable against fake transport.
- **Held escalation and consumer workflow isolation:** `--escalate` is held read-only at the watcher CLI (`exit 3`, zero writes) until exact named-selector escalation is qualified; it is not an active child-creation service on this branch. Likewise, `.github/workflows/upstream-approve.yml`, `.github/workflows/upstream-reject.yml`, and `.github/workflows/upstream-close-children.yml` remain identical to pinned `main` (preserving the verbatim-active v2-off fallback outside this acceptance slice). The native per-named approval/sync contract (`approval.workflow_payload`, `approval.verify_repository_target`, `gaia dev sync-upstream`) is retained and verified offline without exposing new callable dispatch/write paths in the deployed consumer workflows.
- **Legacy `#1833` raw writer hold & deployment order:** The scheduled legacy writer retains its existing identity checks and refuses a conflicting #1833 payload; this PR authorizes no migration. `envelope.migration_plan` emits a lossless `preserve-legacy-reference` v1 plan bound to `raw_api_utf8` body bytes (distinct from CLI stdout LF framing; neither digest grants migration execution authority). Deployment order: (1) deploy envelope-aware readers with legacy writes held, (2) independently review lossless body/records/journal migration plan, (3) obtain separate issue/scope/hash-bound migration approval, (4) execute separately authorized migration and revalidate all readers.
- **Rollout blocker:** Switching the `06:00 UTC` `schedule` from `fanout` to `batch` requires an explicit founder rollout decision; until then, `schedule` is not silently rewritten.

The workflow builds its arguments as a bash array, so nothing is word-split (L1). Before any run, `skill_id` must match `^[A-Za-z0-9._/-]+$` and `escalate_candidate` must match `^[A-Za-z0-9._/:-]+$`. A value with other characters fails the job without running the watcher.

The workflow-level token scope remains `issues: write` and `contents: read` (L5).
The ordinary inventory job **`watcher`** explicitly declares exactly those grants
plus **`pull-requests: read`** (metadata read is implicit). The separate founder
authorization permits this one job-scoped read bit for mixed issue/PR inventory,
not PR writes or a relaxed combined-count proof. Explicit job permissions replace
inheritance, so both old grants are retained. `apply=false` still selects
`--dry-run` and makes no issue writes despite the retained issue-write capability.
The watcher never pushes, opens PRs or dispatches workflows. Independent Terra
review, parent full regression and ONE designated-operator normal read-only P1
run remain pending; this change is not P1 acceptance or merge/release authority.
See [`P1_ORDINARY_PERMISSION.md`](../../founder/reports/upstream-backlog-2026-11/P1_ORDINARY_PERMISSION.md).

> **Current schedule (M4, founder decision on #2487).** The historical manual-only note in [F5](#f5-cadence--trigger) is superseded by the decision to preserve the deployed daily legacy path. An unresolved poll still exits `3` before issue writes; the legacy writer retains its own evidence checks. The repository-envelope writer rollout is not enabled; the weekly cutover (F3b) is implemented behind `UPSTREAM_BATCH_STAGING=weekly`, which is unset. Neither the cron time nor production settings change here.

### Opt-in metadata-only runner diagnosis (#2278)

`metadata_probe=true` (with `permission_ab=false`) on this existing workflow selects **only** the separate
`metadata-probe` job. The entire `watcher` job is skipped; its dependent
`challenge-watch` job is consequently skipped by the existing success dependency.
The boolean defaults to false. Scheduled runs and ordinary manual runs retain
all existing step bodies, inputs and write gates. The separately authorized
ordinary-job permission delta is documented above; standalone probe inheritance
is unchanged.

The probe inherits the existing workflow `issues: write`, `contents: read`
`GITHUB_TOKEN` context, with **no** additional grant (in particular no
`pull-requests: read`). It uses only fixed repository GETs and read-only GraphQL
queries, never watcher planning, upstream polling, issue writes or ledger code.
Do not replace its token to make an observation succeed. Permission failures are
observations, not permission-change authorization.

After independent review, the designated operator may select the feature ref of
`upstream-watcher.yml` with `metadata_probe=true`, `apply=false`, and all other
inputs at defaults. This is probe preparation, not a dispatch or merge approval.
No new workflow/default-branch merge is required by this diagnostic surface.

Output: artifact **`DIAGNOSTIC-upstream-metadata-probe`**, containing only
`diagnostic-upstream-metadata.json` (seven-day retention). It is **not** the normal
watcher report, a frozen P2 census, or P1 acceptance. It declares
`diagnosticOnly: true`, `acceptanceEligible: false`, `p1Pass: false` and
`causality: not-established`. It records repository counts before/after, typed
GraphQL counts/connection walks before REST and count samples after REST, minimal
positive unique number/type/open-state projections, REST typed counts, sanitized
request status/error classes, Link-presence flags and validated request IDs. Cursors are
used only in memory; pageInfo records cursor presence, not cursor contents.
Titles, bodies, comments, authors, raw responses, exceptions and auth are never
written or printed. REST issue responses necessarily arrive transiently before
projection; only the allowlisted metadata reaches the artifact.

Diagnostic pagination accepts the exact named repository issues path or its
numeric alias **only** when the positive integer ID and matching `full_name`
were obtained from the fixed repository GET, never learned from a Link. Every
relation must use HTTPS on exactly `api.github.com`, without userinfo, port,
fragment or path encoding/traversal. A bounded read-only adapter delegates the
walk to the **unchanged** `scripts.steward_issue_census.listAll` using real
`Response` objects. The adapter uses the canonical RFC Link parser to validate
all target bindings; `listAll` selects/follows server continuations, preserves query/cursor bytes,
applies its existing numeric-to-named path projection, rejects incomplete/looping
walks, and performs the independent cursor-free terminal offset probe. The probe
no longer selects next pages or reconstructs continuation queries. A server page
marker need not be the next offset number; opaque cursor values are not URLs or
authority and are never interpreted/rebuilt by the diagnostic.

The adapter additionally enforces this repository's trusted numeric ID on EVERY
Link target before canonical code can learn an alias, the fixed unfiltered
`state=open`/`per_page=100` inventory, singleton bounded pagination fields
(`page`, `after`/`before`), no extra filters, and nonrepeating requested cursors.
It uses the canonical parser, not a second Link grammar. Malformed queries,
foreign bindings and unsafe encodings fail closed. Like `LiveGh._walk`, it
refuses short nonfinal pages and malformed/duplicate positive identities. No
`list_issues`, `_verified_open`, planning or write path is called. Canonical
rejection is never suppressed, and raw canonical diagnostics/exception text are
mapped to fixed safe reason classes, never serialized. Artifact headers now
record only Link presence, not reconstructed Link URLs or cursors.

`comparisons` labels identity/aggregate observations `agree`, `disagree`, or
`unknown` with a fixed reason. Incomplete REST walks cannot establish either
disagreement; incomplete before GraphQL walks cannot establish typed identity
disagreement, and unknown repository counts cannot establish aggregate
disagreement. Unknown comparisons remain nonhealthy. Partial nodes remain
partial, REST typed totals remain null until transport completion (complete
empty walks legitimately yield zero). GraphQL `collectionMode=count-sample`
after REST is explicitly partial, not a second census; only the complete before
walk participates in identity comparison.

Limits: ten REST fetches per walk **including** the canonical end probe (and ten
pages per GraphQL walk), 100 items/page, 40 requests total, no retries,
30 seconds/request, 240-second collection budget, four-MiB response cap and a
six-minute job timeout. Redirects and foreign/noncanonical continuations are
refused. Missing counts, denial/partial/error responses, duplicates, loops,
unstable counts and identity/count disagreement remain `nonhealthy` (exit 3).
Even `observations-agree-not-acceptance` (exit 0) is not a completeness waiver,
an atomic snapshot, causal proof or permission to resume writes. The strict
combined issue/PR production guard is unchanged.

### Opt-in diagnostic-only permission A/B (#2278)

`permission_ab=true` on the **existing** workflow selects two independent jobs:
`permission-ab-control` and `permission-ab-treatment`. It overrides all other
inputs for routing: watcher and its challenge dependent are skipped even with
`metadata_probe=false`, `apply=true`, escalation or challenge flags selected.
Standalone `metadata-probe` is also skipped. Default false leaves scheduled,
ordinary manual and standalone metadata-probe behavior unchanged. Native boolean
true is required for the arms; malformed nonempty string selections fail closed
without selecting an ordinary job. No event-string truthiness is used.

Both arms check out `${{ github.repository }}` at `${{ github.sha }}`, run exactly
`python -m scripts.upstream_watcher.metadata_probe`, and use their own job-scoped
`GITHUB_TOKEN`. Control explicitly declares `issues: write`, `contents: read`;
treatment declares exactly those plus **`pull-requests: read`**. This is solely a
diagnostic treatment, **not itself** a production permission grant. Global
permissions remain unchanged; the separate later ordinary-job authorization
above adds the same read bit only to `watcher`. No token is shared, minted or replaced; neither
arm invokes planning or writes. The collector and its limits/schema are unchanged.

Artifacts are **`DIAGNOSTIC-upstream-metadata-permission-ab-CONTROL`** and
**`DIAGNOSTIC-upstream-metadata-permission-ab-TREATMENT`**, each containing
`diagnostic-upstream-metadata.json`, seven-day retention, upload `always()` even
after exit 3. Separate jobs have no success dependency or fail-fast matrix; a
nonhealthy control cannot prevent treatment. They are eligible concurrently but
runner scheduling does not guarantee simultaneous observations or artifact delivery
after infrastructure failure. No automated winner, P1 acceptance or causal verdict.
Each report remains diagnostic-only, acceptance-ineligible, P1-false, causality
not established. Compare only complete commensurate observations; time churn can
make the pair INCONCLUSIVE. No automatic rerun.

The founder's relayed literal `proceed` authorized this ONE bounded diagnostic A/B
proposal only. Independent Terra review and parent full regression are required
before the designated operator's one paired run. That diagnostic authorization
alone grants no normal watcher run, issue write, production permission expansion,
P2 or merge. The separate later ordinary read-scope grant and pending single normal
read-only acceptance run are documented above. Technical
preparation receipt: [`P1_PERMISSION_AB.md`](../../founder/reports/upstream-backlog-2026-11/P1_PERMISSION_AB.md).
P1 remains BLOCKED pending separately authorized normal acceptance.

### Run report and exit codes

`--report FILE` writes JSON: `issuesCreated`, `issuesUpdated`, `suppressedDuplicates` (candidate rows suppressed as present, tracked or rejected), `duplicateOpenUmbrellas` (other open umbrellas per suite, listed for Steward and never written), `suppressedProcessed` (findings a closed issue already records, so nothing was created), `retainedCandidates` (total rows kept across touched umbrellas), `unknownEvidence`, `unavailable` (H2 and C9 H-B: suites skipped for the run, each with its `reason`, `permanent` with its HTTP status, or `tree-truncated`), `recordsReset` (M4: historical/deployed-legacy field for suites rebuilt by `--reset-records`; on this P1 candidate `--reset-records` does **not** rebuild records) and `suites[]` (`suite`, `umbrella`, `newRows`, `totalRows`, `outcome`, where an ambiguous identity's outcome is `blocked-identity`). It is also written in dry-run.

> **Envelope planner report & exit context (outside scheduled legacy fanout):** Manual dispatch and local watcher runs are detection/plan-only (`writeReadiness: false`, `actualIssuesCreated: 0`, `actualIssuesUpdated: 0`, and the plan-only `executionHold`). Valid ordinary `--dry-run` may exit `0` with planned reports; invalid invocation/rollout checks may exit `1`; unknown/poll/inventory errors may exit `3`; ordinary `--apply` routes (including `--reset-records ... --apply` and `--staging weekly --apply`) reaching the apply hold exit `4` with zero issue effects; and `--escalate` is separately held read-only at `exit 3`. The write-stage and `--escalate` exit-`2` semantics in the table below describe historical / deployed-legacy behavior.

| Exit | Meaning |
|---|---|
| 0 | Success, including no findings and no-op reruns. On this P1 candidate, a valid ordinary `--dry-run` may exit `0` with planned reports (`outcome: "planned"` / `"held"`) and `writeReadiness: false`. |
| 1 | Hard failure (import error, unrecoverable exception) or, on this P1 candidate, invalid CLI invocation / staging rollout-gate failure before polling. |
| 2 | Historical / deployed-legacy only: `--escalate` target not found in any open umbrella (on this P1 candidate, `--escalate` is held read-only at `exit 3` with zero writes). |
| 3 | Unknown evidence, poll/inventory failure, or (on this P1 candidate) `--escalate` held read-only with zero writes. Historically (deployed legacy), also an incomplete write stage. The report lists the failing source (`unknownEvidence`). **Poll-stage** failures (a release or tree read, M1-M3) and registry failures make **zero writes for the whole run**. **Write-stage** failures (a list, a get, an umbrella write, a record write, M5-M10; deployed legacy only) stop the run at that point. Suites written earlier in that run are complete and idempotent, so a rerun is a noop for them. **Record-level** failures (H2: a suite's record comments fail verification) are different: that suite gets zero writes, the other suites are still processed, the bootstrap pass still runs, and the run exits 3 at the end. Each entry carries `"stopped": true` when it halted the run, so a reader can tell the two apart. |
| 4 | **Current P1 candidate apply hold:** an ordinary `--apply` route (including `--child-mode batch --apply`, `--child-mode fanout --apply`, `--staging weekly --apply`, and `--reset-records ... --apply`) reached the plan-only apply fence and stopped with zero GitHub issue effects (`actualIssuesCreated: 0`, `actualIssuesUpdated: 0`). |

**Retries (C9 H-B).** A transient read (no response, 5xx, 429, or a rate-limited 403) is attempted three times in all, with a wait of 1s after the first failure and 2s after the second. Only a failure that survives all three attempts is unknown evidence. A 404, a permanent refusal and a permission failure are never retried. The wait is injectable (`live.RETRY_SLEEP`) so the tests run without it.

Fail closed is absolute: no source of unknown evidence is treated as "absent". Pagination follows explicit pages and refuses to truncate. Searches are never used to decide whether something is already tracked, because the search index lags creation.

### Fail-closed reads (#2131 remediation)

| Read | Failure | Result |
|---|---|---|
| `GET /releases/latest` (M1) | HTTP 404 | "no releases tagged": the suite is skipped |
| `GET /releases/latest` (M1, C9 H-B) | a 403 (other than a repository refusal or a rate limit, see below), 5xx, 429, network, unparseable, or no tag | unknown evidence: zero writes for the run, exit 3, after the three attempts of the retry rule (see [Retries](#fail-closed-reads-2131-remediation)). Never "skipped, exit 0" |
| Component tree (M2, C9 H-B) | any failure after its retries, or a 404 on the tag | unknown evidence: no `componentRemoves` derived, exit 3. A missing `skills/` root is a legitimate version-only layout, not unknown |
| Component tree, truncated (C9 H-B) | the recursive listing is truncated | **not** a whole-run stop. The component root is walked one directory at a time (`GET git/trees/<sha>`), within **200 requests per suite**. The diff is the same as the full recursive read. If the budget runs out, or any sub-call still fails after its retries, the suite is `unavailable: tree-truncated`: a `::notice::`, an entry under `unavailable` with `reason: "tree-truncated"`, no finding, no removals, and the other suites proceed. The exit is unaffected |
| Component tree shape (M3) | `{}`, no `tree` list, a non-object entry, or an empty list without the tree's `sha` | unknown evidence, exit 3. An empty list is version-only only when the response identifies a resolved tree |
| Open `upstream:bootstrap` list | any page failure | unknown evidence (`IdempotencyLookupError`), zero writes. A closed bootstrap is not read and never blocks a create |
| Umbrella state, labels and candidate lookups in close-children and the approve PR steps (M2, M5) | any failed `gh` read | `::error::` and a failed job. Nothing is re-fired, closed, commented or created |
| Head check (L2) | network error | not a broken link: left out of the hash, previous state carried forward |
| Closed `upstream:child` history (M6) | any page failure | unknown evidence (`GhError`), zero writes |
| Record comments (M5, H2, D4) | a trusted (watcher-authored, `Bot`) comment of the named generation that is missing, duplicated, edited or unlisted | unknown evidence for that suite, zero writes to it, other suites still processed, exit 3 (`RecordError` is a `GhError`). A record-looking comment by any other user is ignored, not an error. Comments of other generations are never read |
| Stored payload digest (D1a) | the stored `payloadSha256` does not match the body payload | not trusted: the approval resets with one note and the body is repaired from the fresh plan. The repaired rows keep no child link |
| Umbrella payload at approval (D1b, D6) | the body was edited after its digest was written, or no approval marker covers the digest | the approve job refuses with a comment before any branch or sync |
| Labeling history for a bot re-fire (D3) | the issue events cannot be read, hold no `upstream:approved` labeling, or name a labeler who is not a Verifier | the re-fire is denied with a comment and nothing is synced |
| Tag in the tree URL (D11) | a tag with `#`, `?`, `/` or a space | percent-encoded whole, so `recursive=1` always reaches the request |
| Poll: release or tree, permanent refusal (H2, M-4): HTTP 451, 410, or a 403 whose body is the repository's own refusal (a DMCA takedown, a blocked or disabled repository) | **the suite is skipped.** A `::notice::` names it, it is listed under `unavailable` with `reason: "permanent"`, it has no finding, so it cannot produce a removal or an approval change. Its exit is unaffected and other suites proceed. An operator removes or repairs the suite's `links.github` or its entry. A bare 403 is **not** a refusal (M-4) |
| Poll: release or tree, transient (H2, C9 H-B): 5xx, 429, a rate-limited 403, a timeout, a network error, an unparseable body | unknown evidence, zero writes, exit 3, **after three attempts** (the retry rule below). A 403 is rate limited when it carries `X-RateLimit-Remaining: 0`, a `Retry-After`, or a rate-limit message |
| 403 naming a permission problem (C9 M-4): `Resource not accessible by integration` | unknown evidence, exit 3, **not retried**. The message names the permission problem and the fix (grant the watcher token or App read access to the repository, then re-run). It is never a skip. A bare 403 with no repository message is handled the same way |
| Closed `upstream:release` history (C9 H-A) | any page failure, including the second page of a full first page | unknown evidence (`GhError`), exit 3, zero writes. The history is never read as "no closed umbrella" |
| Record comments of a suite (M4) | exit 3 for that suite, zero writes for it, other suites still processed. Historical / deployed-legacy behavior: the message names `--reset-records <suite>` and the flag rebuilds the suite from the fresh poll. **On this P1 candidate**, `--reset-records` does **not** rebuild records even if historical help or error text suggests the flag (invalid invocation/rollout exits `1`; earlier unknown errors exit `3`; `--apply` reaching the plan-only hold exits `4` with zero writes) |
| Closed child without `upstream:rejected` (M6) | the row stays unresolved with the note `child closed without a disposition`, unless the candidate is registry-present |

### Notifications inbox as wake-up signal (optional cost optimization)

The bot account watches each suite's upstream repo at "Releases only." The watcher runs:

1. `GET /notifications?participating=false&all=false&since=<lastRun>` — one API call, returns aggregated release events across all watched repos.
2. Filter `subject.type === "Release"`, extract `repository.full_name`.
3. For each matched repo, cross-reference against registry: is any named skill's `links.github` pointing here?
4. For each match, `GET /repos/{owner}/{repo}/releases/latest` (authoritative comparator).
5. Compare against stored `upstream.version` in frontmatter.
6. Compute component diff, run link liveness HEAD checks.
7. Open umbrella + child issues via `gh issue create --body-file <path>`.

**Never marks notifications as read.** Notifications are treated as a pure wake-up signal, not a state store. Idempotency comes from comparing against frontmatter `upstream.version`.

**Fallback**: if the notifications API call fails or returns nothing, the watcher iterates the full suite list and does per-repo release lookups. Correctness identical; API cost higher (~15–20 requests vs ~2–3). Acceptable degradation.

### Subscription sync

`scripts/upstream_watcher/sync_watches.py` reads registry frontmatter, computes the set of `owner/repo` for all in-scope suites, and calls `PUT /repos/{owner}/{repo}/subscription` on the bot's token for each. `DELETE` for repos no longer in scope. Runs via separate `workflow_dispatch`. Not on the watcher's hot path.

---

## Shared plumbing (`scripts/lib/`)

New top-level shared module. Motivating overlap: `stargazerHeartbeat.py` already has ~30–40% of the primitives we need. Extracting prevents drift (two scripts parsing frontmatter slightly differently is a real 6-month-later bug).

**Structure:**

```
scripts/lib/
├── __init__.py
├── frontmatter.py       # _split_frontmatter, _load_yaml_simple, update_block_in_frontmatter
├── github_api.py        # parse_owner_repo, fetch_json, head_check
└── named_iterator.py    # walk registry/named/**/*.md → yield (path, parsed_frontmatter)
```

**Migration plan:**

- **PR 1** (this design): introduce `scripts/lib/` as new files. Heartbeat unchanged. No behavior change.
- **PR 2**: rewrite `stargazerHeartbeat.py` to import from `lib/`. Verify no regression against known-good monthly outputs. No new functionality.
- **PR 3**: implement watcher, importing from `lib/`. Watcher is the first "greenfield" client of `lib/`.

**Contract for future additions to `scripts/lib/`:** infrastructure primitives used by **≥2 scripts**. Not a dumping ground for one-script helpers. New primitives require justification in PR body.

---

## CLI — new verbs

Follows `CLAUDE.md`'s Programmatic-First Policy and CLI Pre-Flight Rule: every registry mutation atomic, every mutation logs to timeline, no hand-edits.

### `gaia dev sync-upstream <skill-id> --tag <tag> --source-url <url>`

Mutates `registry/named/<contributor>/<skill>.md`:

- Writes/updates the `upstream:` frontmatter block.
- Appends `timeline.action: upstream_synced` with `previousValue`, `newValue`, `details`.
- Atomic: both writes or neither.

**Flags:**
- `--repo <owner>/<repo>` — explicitly repoint `upstream.repo` to `<owner>/<repo>` (must match `--source-url` owner/repo). Records old+new repo and source/version provenance in the `upstream_synced` timeline event; allows syncing the same tag when the repository changes.
- `--bootstrap` — first-time write. `previousValue` is null. Timeline event details reads `"first-run baseline"`.
- `--dry-run` — prints the diff without writing.
- `--user <handle>` — same as other `gaia dev timeline` verbs (uses actor identity for signed provenance in timeline `details`).

**Pre-flight validation** (per CLI Pre-Flight Rule):

- `--tag` must match a valid GitHub release tag pattern (`v?\d+\.\d+\.\d+.*`) and pass `git check-ref-format refs/tags/<tag>` (failing closed if `git` is unavailable).
- `--source-url` must be a `github.com/{owner}/{repo}/releases/tag/{tag}` URL whose decoded tag passes Git ref validation and matches `--tag`, and whose owner/repo matches `--repo` (when provided), existing `upstream.repo` (when present without `--repo`), or `links.github` (when `upstream.repo` is absent).
- The entire composed proposed frontmatter and timeline is validated before any write against `namedSkill.schema.json` resolved from the same active canonical registry (`registry_schema_dir`), failing closed on missing, unreadable, or invalid schema. No historical fields are stripped or exempted. The named persistence contract includes the CLI-written SHA-256 `trustMagnitudeInputHash` cache (authority map §4), boolean/null engine Apex cache keys, historical sign-off attribution, canonical named-writer and migration events, installation state, intake source attribution, and the stargazer heartbeat's evidence-row `updatedAt` date. These are bounded persistence shapes, not new trust inputs, freshness verification, promotion predicates or approval grants. Timeline provenance permits the exact `github-actions[bot]` login in addition to existing human-handle syntax; it does not authorize an operator or labeler. A null timeline `newValue` is permitted only for `upstream_deprecated` (no successor), not for a new sync event. Ordinary 2★+ named skills remain eligible; this is not a suites-only command. Named root `role: origin|variant` retains the existing RFC C-2 structural input consumed by `registryMaps`/`structuralGraph`, not an evidence field or automatic Origin assignment. Legacy demotion events may retain paired `author`/`notes` with string `previousValue`/`newValue`, without mixed `contributor`/`details`; author syntax is a human handle, not authenticated identity or approval. These fields are preserved verbatim, never normalized into canonical contributor claims, and do not bypass prospective timestamp, actor, action, field or metric validation.
- When `links.github` is empty or missing in watcher polling, `resolve_suite_source` falls back to canonical `upstream.repo` (for example `gsd-build/get-shit-done`); non-empty invalid `links.github`, invalid `upstream.repo`, and contradictory identities remain fail-closed (`UnknownEvidenceError`).
- Refuses to write if the previous `upstream.version` equals the target (already synced) unless `--repo` changes the repository (or `--force`).
- Refuses to write if the skill is not currently 2★+ (below the reward-artifact threshold).

### `gaia dev freeze <skill-id> --reason <text>`

Mutates a named skill:

- Sets `installable: false` in frontmatter.
- Appends `timeline.action: upstream_deprecated` with `details: <reason>`.
- Does NOT delete the file, strip `links.github`, or otherwise remove history.

**Pre-flight validation:**

- Refuses if `installable: false` is already set (no-op).
- Warns (does not refuse) if the skill is 3★+ — 3★+ frozen skills fail META.md §2.4 Star Bar and need a curation-policy decision (see [Open questions](#open-questions-curation-policy-not-infra)).

### `gaia dev relink <skill-id> --new-url <url>`

Mutates `links.github`, appends a timeline event. Used when link liveness detects an upstream file was renamed/moved and the maintainer wants to point at the new location without opening a full-scale review.

**Not V1 core**, but the watcher will surface cases that need it. Implement alongside the watcher if trivial; defer to V1.1 if not.

---

## Bootstrap protocol

On the crawler's first ever run, no suite has an `upstream:` frontmatter block. Naive comparison (`null → v1.0.3`) would fire spurious "new version detected" issues on day one for every suite even though nothing changed.

**Fix.** First-run detects missing `upstream:` block and opens **one `[upstream:bootstrap]` issue per suite** (alternative: one consolidated issue listing all suites — implementer's call). Body: "we've never tracked this suite. Approve to baseline at current upstream version `v1.0.3`. No description or component diff proposed." Approving = `gaia dev sync-upstream --bootstrap` writes the initial frontmatter block.

Purpose: gives you a human-audited moment to verify the crawler correctly derived `owner/repo` from `links.github` before it starts producing real diff issues.

One-time cost: ~15–20 issues, closable in a day.

---

## Deprecation policy — freeze, don't delete

When a suite drops a component in a new release, the crawler proposes freezing (not deleting) the affected component.

On umbrella approval:

1. `gaia dev freeze <component-id> --reason "removed from <umbrella>@<version>"` runs on each dropped component.
2. Sets `installable: false` in the component's frontmatter.
3. Appends `timeline.action: upstream_deprecated`.
4. Does NOT strip `links.github` (per CLAUDE.md CONTRIBUTING.md §12 — the pattern already used for 2★-and-below skills with no public repo is `installable: false`, keep the link).

The component's badge, TM leaderboard entry, and `gaia tree` display all survive. Only new `gaia install` requests are blocked.

**Star Bar wrinkle:** META.md §2.4 requires 3★+ skills to carry a verified `links.github` blob URL. A frozen 3★+ component technically still has `links.github` — but its target has been deleted upstream. This is a curation-policy question, not an infra one. See [Open questions](#open-questions-curation-policy-not-infra).

---

## Open questions (curation-policy, not infra)

0. **Daily schedule (M4, founder decision).** The live workflow runs daily at 06:00 UTC with `--apply`, which contradicts the F5 decision above. Options: keep it live, or comment out the `schedule` block as F5 describes. Disabling it is a founder call. This remediation changed no schedule.

These deliberately do NOT block V1 implementation. They are questions the maintainer team resolves through curation practice, not infra design.

1. **Frozen 3★+ components and Star Bar.** When upstream deletes a component that we track at 3★+, freezing keeps the record but the `links.github` target 404s. Two policy options:
   - (a) Add a `frozen: true` flag that bypasses Star Bar validation.
   - (b) Auto-demote frozen skills to 2★.
   - Neither is picked by V1. Watcher flags the case in the umbrella issue and lets the maintainer decide per instance.

2. **Custom installation instructions drift.** V1.1 scope. `.claude/skills/update-suite-instructions/` handles this manually today. A future design pass will define what "installation-instructions drift" means (structured field? prose section? line-diff threshold?) and how the watcher surfaces it. Deferred entirely.

3. **Non-suite skills at 3★+.** V1 does not watch them. If maintainer pain accumulates ("suite X's non-suite children ship independently and we miss releases"), expand scope in V1.2 with a `watchUpstream: true` opt-in flag. Not scoped now.

---

## Phased rollout — PR plan

Each PR is scoped to be independently mergeable. CI must be green on each before the next merges.

| PR | Branch prefix | Content | Notes |
|---|---|---|---|
| 1 | `infra/` | `.github/labels.yml` (or `scripts/setup-labels.sh`); create missing labels including `intake`; add `.github/ISSUE_TEMPLATE/upstream_release.yml` (skeleton) | No behavior change; label metadata + template only |
| 2 | `infra/` | Extract `scripts/lib/{frontmatter,github_api,named_iterator}.py` from heartbeat, no changes to heartbeat behavior | Preparatory refactor; heartbeat unchanged |
| 3 | `infra/` | Rewrite `stargazerHeartbeat.py` to import from `lib/`; add tests confirming identical output on a known input set | Verify no monthly-heartbeat regression |
| 4 | `schema/` | Extend `namedSkill.schema.json` — add `upstream` object property, extend `timelineEvent.action` enum with `upstream_synced` + `upstream_deprecated`; mirror to `src/gaia_cli/data/registry/schema/` | Two schema dirs must move in lockstep (branch-scope rule) |
| 5 | `cli/` | New verbs: `gaia dev sync-upstream`, `gaia dev freeze`. Includes CLI pre-flight validation, `--dry-run`, `--bootstrap`, `--user` flags | Registry mutation atomic; no hand-edits |
| 6 | `infra/` | `scripts/upstream_watcher/watcher.py`; `.github/workflows/upstream-watcher.yml` (manual dispatch plus daily schedule; see Runtime); `.github/workflows/upstream-approve.yml`; `.github/workflows/upstream-close-children.yml`; `scripts/upstream_watcher/README.md` | The functional core |
| 7 | `infra/` | Run watcher in dry-run mode against all suites; produce & commit the initial bootstrap issue list; open bootstrap issues | First real-world exercise; produces the intake/version list the maintainer requested |

**PR cap on CI retries.** If a PR requires more than 2 rounds of "push a fix, wait for CI" iterations, stop and investigate — there is likely an underlying design issue, a broken test the PR didn't cause, or a schema-lockstep problem. Do not grind. Escalate.

**V1.1 (deferred to a later cycle):**
- Uncomment the cron schedule in `upstream-watcher.yml`.
- Add non-suite skill support.
- Add custom-installation-instructions drift (`upstream:instructions` label already reserved).

---

## Non-goals

The watcher explicitly does not:

- Discover new skills from GitHub search / trending / topics. That's `scripts/crawlers/`.
- Mutate the registry outside a human-merged PR. Every registry write goes through `gaia dev` verbs on a `review/meta/` branch.
- Track descriptions, README prose, or any editorial text. Description staleness is a human-refresh concern.
- Auto-merge PRs. Human review is invariant.
- Handle upstream repos that never tag releases (V1). They fall through the net silently. A `upstream:untracked` label might surface these in V1.1.
- Alter the star count / evidence refresh path. That remains `scripts/stargazerHeartbeat.py`'s job.
- Replace `.claude/skills/update-suite-instructions/`. That skill's automation is V1.1 scope.

---

## Known limits

Recorded in the round-5 remediation (C9, 2026-10-22). None of these is coded in that change.

- **List reads are complete or refused (PR #2133).** `LiveGh.list_issues` uses the census walk (`scripts/steward_issue_census.py: listAll`): it follows `rel="next"`, refuses a short page before the last, and refuses an empty linked page unless a count confirms it. The open listing first requires an exact repository `open_issues_count` match before and after the walk. On disagreement (#2278), it requires non-search GraphQL `issues(states: OPEN).totalCount` and `pullRequests(states: OPEN).totalCount` bracketing a second complete REST walk: both typed counts must remain unchanged and match the respective issue/PR row counts, and both walks must return the same ordered unique issue numbers. No offset tolerance is used. A missing/partial/error count or inconsistent walk stays unknown and is retried, then refused. Duplicate/malformed row identities are refused even if the total length matches. A labelled open list is taken from that verified listing (no search index). A closed listing has no count, so a listing that ends on a full page is refused. Residuals: an empty first closed page is accepted as an empty history, because nothing on the listing can tell it from a false one; a partial last page with its link dropped cannot be detected without a count. `tests/upstream_watcher/test_list_truncation.py` covers the boundary cases.

- **L-1. The child gate counts only open children that carry `upstream:child`.** `upstream-approve.yml` step 3 lists open `upstream:child` issues and checks the candidate children that rows link to. An intake child without that label does not hold the umbrella's approval. The watcher and `--escalate` always apply the label, so this matters only for a child a human created by hand.
- **L-2. A name-drift check skips a component it cannot read, and does so silently.** `check_name_drift` skips a component whose SKILL.md cannot be fetched, or whose frontmatter has no `name`, because absence of a signal is not evidence of drift. Drift in that component is then missed for this release. The check runs only on an update finding, so it is not revisited until the next release.
- **L-3. A tag that moves backwards is proposed as an update.** `compute_finding` reports any stored version that differs from the live tag as an update, so a re-pointed or older tag opens an umbrella for a version below the one recorded. The approval is human-gated, so nothing is applied automatically.
- **L-4. A rate-limited link check is recorded as a broken link.** `check_component_liveness` records every non-2xx HEAD status, so a 429 or a 403 from `raw.githubusercontent.com` becomes a hashed `linkLiveness` row. Only a network error is excluded (L2). The umbrella then changes, and an approval resets, until the row clears. The status is visible in the row.
- **L-5. A child closed without a disposition leaves its row unresolved.** M6 keeps such a row unresolved and carried forward, with the note `child closed without a disposition`. The umbrella therefore stays open, and its approval PR says `Refs`, not `Fixes`, until a human labels the child `upstream:rejected` or the candidate becomes registry-present.

## Founder lock reconciliation (#2283 C1–C4)

The four canonical decision records under `founder/steward/decisions/issue-question-q-*.json`
are consumed by issue hygiene; they are not release approvals. GBrain and Addy
migration remain held, preserving all existing children and L4 gates. C1 permits
only technical reconciliation. Ruflo is the capstone and AgentDB its distinct
nested suite, not a release alias. The watcher refuses a release whose source
contradicts either locked repository, and refuses to replace an existing readable
umbrella payload with a different `skillId`, including a same-version fanout noop.
`links.github` contradicting stored `upstream.repo` is unknown before polling.

At this patch's base, `registry/named/ruvnet/agentdb.md` points at Ruflo and carries
Ruflo version history. That is an explicit registry/source reconciliation gate,
not permission to copy a Ruflo version to AgentDB. Repair must use reviewed
canonical CLI operations and independently verified AgentDB source/version
metadata; retain the nested topology and all historical provenance. No registry
change or live #1833 body/title edit is included here.

The #2278 historical log proves a 215/218 mismatch, not which three records were
missing or whether the aggregate was stale. Current read-only REST and GraphQL
comparisons agree; the historical runner-token discrepancy is not reproduced.
The stronger confirmation path is a tested engineering repair, **not proof that
#2278 can be closed**. A fresh independently reviewed read-only comparison in the
actual runner's visibility context remains necessary; never activate live writes
as a diagnostic shortcut.

## References

- `CLAUDE.md` — Programmatic-First Policy, CLI Pre-Flight Rule, branch-scope rules, Class P vs Class S artifacts.
- `CONTRIBUTING.md` §12 — `installable: false` convention for non-installable named skills.
- `META.md` §2.4 — Star Bar (`links.github` requirement at 3★+).
- `META.md` §5 — Timeline transparency mandate.
- `.github/workflows/stargazer-heartbeat.yml` — CI pattern precedent.
- `.github/ISSUE_TEMPLATE/new_skill_intake.yml` — issue-shape precedent.
- `docs/agents/issue-tracker.md` — issue lifecycle docs.
- `docs/agents/triage-labels.md` — label registry (extended by this design).
