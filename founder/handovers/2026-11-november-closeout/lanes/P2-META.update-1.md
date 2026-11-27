# P2-META — update 1: Steward #2524 handover (2026-11-28)

Read `P2-META.brief.md` first; this update adds to it. Authority: founder, 2026-11-27 ~23:50 PST ("You will be picking it up and polishing it before handing it over to the Neon agy team") and 2026-11-28 ~01:20 PST (answers recorded in `CAMPAIGN.md` §Founder rulings).

## What changed under you

- **#2524 is merged into `dev/november-2026-meta`** by the Lead (see `CAMPAIGN.md` lane ledger for the merge SHA). It carries the Steward continuation (Waves 2A–2D work already integrated: workflow timeout repairs, #2405 sink repairs, eight refreshed non-frozen stamps, five governed rank changes, generated artifacts) and the Lead's fixes: `scripts/trace_timeline.py` placeholder supersession, now **opt-in per skill**.
- **Phase 2.3 is no longer on hold.** Merge the updated `origin/dev/november-2026-meta` into each of your branches (merge commit) before any registry mutation, rerun your read-only checks against it, and re-derive the 17 holds that overlapped #2524: some are now resolved by its contents, some remain. Say which in the holds file.
- The pickup record for #2524 is `founder/handovers/2026-11-27-steward-closeout-pickup.md` and `founder/handovers/2026-11-24-steward-campaign-continuation-handoff.md` (both now on your integration branch). Read them before touching anything Steward-related.

## Steward work you now own

1. **Timeline review queue.** `python3 scripts/trace_timeline.py --all` (dry run) lists 13 reconciliation placeholders across 11 skills as "Supersession candidates (needs review)". Supersession is opt-in because provenance cannot be inferred. For each skill, decide from the evidence whether the placeholder and its paired registry event are the same occurrence; only then run `--supersede <owner/skill> --apply`, regenerate, and commit the deterministic set. Inspect `ruvnet/dual-mode` with care: its rank_up placeholder pairs with a registry event a month earlier. Record each decision (kept or superseded, why) in your decision ledger. A Hydrogen high executor may prepare the evidence; you decide.
2. **Wave 2A (founder authority, 2026-11-28).** Roster: you (Neon orchestrator medium), Hydrogen executors, Pi Terra as the independent verifier. Scope: only `verify:cec3dbdfa8d9:2` in `run-20261125T010822Z-0f335ab2` (`pr-first-time-contributor`, attempt-2 head `18230e605`, preserved at `refs/heads/preserve/steward-november-2026/first-contributor-attempt-2`) and the queued `python-package` build. Cap: **2 dispatches in total.** Host: the original Termux host. **The route to that host is still open with the founder; do not start the runner until the Lead passes you the route.** No new run, no counter reset, no replay of the two pilot closures (#2229, #1925) or the three integrated builds, no force-update of `steward/b/*` refs, never write the ledger snapshot back; the live ref is `refs/heads/steward/ledger`.
3. **Held Steward items → your holds file** (new groups, same format): the three escalated builds (`pr-guards` attempt 1, `og-png-regen` attempt 2, `meta-guard` attempt 2) for governance disposition; the 2C credential dispositions (52 historical findings); held rank decisions from 2B; upstream-404 #1996. Do not apply old patches directly.

## Custody

The decrypted Steward custody (receipts, proofs, rendered prompts, the pending verifier prompt) is private on this Mac at `~/.gaia-private/steward-2524/recovery-20261128b/restored/` (191 files, all hashes verified). Read it in place when you need evidence. Never copy it, or the key beside it, into Git, a PR, an issue, CI logs or your handoff; cite file names and SHA-256 only.

## Unchanged

Everything in the brief: CLI only, playbooks, no frozen skills, Origin automatic, gated items held for the founder, previews through the Lead, two Hydrogen executors at most, decision ledger after every Terra review, no endless review loops.
