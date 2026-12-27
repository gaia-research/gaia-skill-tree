---
name: gaia-arbor-audit
description: >-
  Read-only health report for the Arbor ledger and the retest queue it implies.
  Runs the full store check (with history where a full clone exists), the status
  summary as JSON, the advisory lint over a proposal folder, and the report-only
  upstream drift check, then maps each section of the output to the next action
  and the skill that owns it. Use when: asked how healthy the Arbor ledger is,
  which claims await a curator, which subjects are stale, what needs a retest,
  or whether upstream instructions drifted. Triggers: "arbor audit", "arbor
  status", "what needs a retest", "is the arbor store consistent", "which
  arbor claims are stale". Writes nothing: it never imports, replays, pins or
  records.
---

# gaia-arbor-audit

Reports the state of the Arbor ledger and produces the retest queue. It is
read-only. It does not import, replay, pin, observe an instruction, or run
`upstream-check --record`, and it does not edit the registry. Any action it
names is done by the skill or person named next to it.

Everything measured in this campaign is workstation smoke evidence (B5), not a
benchmark result. No Hell-Heaven stamp exists or can be issued from this report.
Trials launched after B7 (gaia-research `founder/RATIFICATION.md`, 2026-12-03)
come from `claude-zero-bench`; when the queue lists a retest, name that launcher
as the route, never a native `claude` run.

## Run order

Run from the repository root with the checkout's own source
(`PYTHONPATH=src python3 -m gaia_cli ...` when `gaia` is not the checkout's).

1. `gaia dev arbor check --require-history` on a full clone. It re-derives every
   historical pin from git history and fails when one cannot be re-derived. On a
   shallow clone or a worktree without older history it cannot answer; say so and
   run plain `gaia dev arbor check` instead, and mark the history result "not
   evaluated". Quote the literal last line either way.
2. `gaia dev arbor status --json`. Read the sections listed below. Add
   `--subject <skill-id>` for one skill. The table form (no `--json`) is fine
   for a person reading.
3. `gaia dev arbor lint <file> --json` for each draft in a proposal folder, when
   there is one (for example a folder under `founder/reports/*/arbor-proposal/`).
   Warnings are advisory. Errors are contract failures. Add `--strict` only when
   the question is whether any warning remains.
4. `gaia dev arbor upstream-check`, report-only. It uses the network and exits 1
   on drift or fetch errors. Never add `--record`: recording makes a subject
   inapplicable and is a reviewed maintainer action. If the network is not
   available, say so and skip this section; do not guess.

## Reading the status sections

| Section | What it means | Next action | Owner |
|---|---|---|---|
| subjects pinned / applicable / not applicable | Pins whose canonical bytes and baseline still match. A not-applicable subject carries a reason such as `mutable-ref-unobserved` or a drift state | A subject that is not applicable cannot take new observations. Fix is a reviewed maintainer step, not an agent one | maintainer |
| declarations and claims (human-led, model-led) | Authored hypotheses. Their support is `expert-declared` until an interpretation says otherwise | none by itself | none |
| awaiting a curator | Observed claims with no active interpretation | Put the claim and its receipt or observation digests in front of the curator. An agent never writes the interpretation | curator |
| research backlog | Claims with no observation | These are the candidates for a first measurement. Hand them to `gaia-arbor-candidates` (in gaia-research) to rank and plan | gaia-arbor-candidates, then the experiment-plan stage |
| stale with observations | A claim whose subject is no longer applicable but already has observations | Its evidence is about older bytes. Retest on the current bytes: `gaia-arbor-candidates` picks it up as a retest; the curator decides what happens to the old observations | gaia-arbor-candidates, curator |
| stale without observations | Inapplicable subject, nothing measured | No retest value until the subject is applicable again; list it, do not queue it | maintainer |
| edges: declarations, observations, pairsEvaluated | `pairsEvaluated` counts distinct pairs with at least one observation. Absence of an edge means "not evaluated", not "no relation" | Pairs with a declaration and no observation are the pair backlog; hand to `gaia-arbor-pair` in gaia-research | gaia-arbor-pair |
| upstream-check: drifted | The mutable link now serves different bytes than the observed baseline | Report the subject ids and the open drift issue if any. Recording the drift (`upstream-check --record`) is a reviewed maintainer action that makes the subject inapplicable, so it is not done here | maintainer |

## Retest queue

Build it from `status --json`, in this order, and keep the reason beside each
entry:

1. Stale with observations (the evidence is about bytes that no longer apply).
2. Drifted upstream subjects that also have observations.
3. The research backlog, ranked by the candidates stage, not by this skill.

State the count of each and name the source section. Do not rank by any score of
your own, and do not call an entry "failed" or "confirmed"; those are
interpretation words and belong to a curator.

## Report

Give the literal tail of the store check, the status counts, the retest queue
with owners, any lint results, the upstream result or "not run", and the
commands that were not run and why. Keep it short; findings go in the report,
not in the registry.

## Reference

- `registry/arbor/README.md` — record tiers, verbs, and what status and lint report.
- Ledger writers are the playbooks `gaia-arbor-ingest` (admit drafts) and
  `gaia-arbor-publish` (regenerate and verify the projection).
