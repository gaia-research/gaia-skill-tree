# November 2026 Closeout — proof of work

Campaign record: [`founder/handovers/2026-11-november-closeout/CAMPAIGN.md`](../../handovers/2026-11-november-closeout/CAMPAIGN.md). Umbrella: [#2527](https://github.com/gaia-research/gaia-skill-tree/issues/2527).

**Status: FINAL, verdict `held`.** Timezone UTC. The month cutoff was 2026-11-30T23:59:59Z. The founder extended it on 2026-12-01 ("Cutoff extended just so we can post cleanly"; CAMPAIGN.md, "Founder ruling 2026-12-01 ~12:30 PST — cutoff extended"). The `final` seal ran once, on the final integration tip `817f029a8` (commit time 2026-12-02T09:23:15Z), with `--cutoff 2026-12-02T09:30:00Z`. That instant was recorded at 09:23:40Z, before any seal input was refreshed. `held` means the month is sealed and 20 founder-gated items are still waiting on the founder; nothing was approved on their behalf.

**Note added 2026-12-02, after the seal:** `817f029a8` was the final integration tip at the time of the seal, and the sealed statement above is unchanged. The integration branch moved afterwards (three more merges, final head `8c271ab57`, the head of PR #2556). What changed after the seal, what was re-checked at the final head and what is still limited are recorded in [`POST-SEAL-ADDENDUM-2026-12-02.md`](POST-SEAL-ADDENDUM-2026-12-02.md). The sealed ledger, checkpoint, report and inputs were not edited.

## Layout

| Path | Holds |
|---|---|
| `phase-1-website/` | Browser evidence (1440/390, both worlds), preview URL, independent review receipts |
| `meta/` | Phase II: holds, rank dossiers, badge drift, Origin delta, conductor ledger/report/checkpoint, rendered verification |
| `meta/inputs/` | Conductor inputs: October baseline, November inputs, reconciliation and verification records |
| `meta/founder-decisions-2026-11-30-dispositions.json` | Each DEF-1..6 and HOLD-001..086 item: the founder ruling, cut verbatim, and its disposition (merge PR/SHA, no-op, or the gate that holds it) |
| `meta/dossiers/` | Case dossiers from the Phase II research (`P2-META-handoff.md`, `p2-meta-*`) and the 1 December founder packet (`dec01-packet/`) |
| `meta/support-unranked/` | Support-skill (option A) plan and records |
| `meta/inputs/seal-*.json`, `gh-snapshot-2026-12-02.json`, `sweep-13d-tip-817f029a8.json` | Seal inputs: cutoff record, GitHub calls, record re-key against the provisional run, the capped PR/issue snapshot, and the 13-D sweep at the tip |
| `meta/tools/` | Generators: `build-dispositions.py` (the dispositions ledger) and `build-seal-inputs.py` (the seal inputs) |
| `preflight-2026-11-26.md` | Roster and provider preflight |
| `POST-SEAL-ADDENDUM-2026-12-02.md` | What changed after the seal, the gates re-run at the final head, and the limits that remain (outside `meta/`; not a sealed artifact) |

## Distinctions this report keeps

Finding → proposal → approval → applied change → published change. Each item is labelled with the furthest stage it actually reached.

## Final seal (2 December)

| Field | Value |
|---|---|
| Source | `dev/november-2026-meta` at `817f029a804f0d0f9245fc5a4707019b010bc873` (commit 2026-12-02T09:23:15Z), clean `registry/` and `docs/` |
| Cutoff | `2026-12-02T09:30:00Z`, recorded at 09:23:40Z before the run |
| Run | 2026-12-02T09:37:14Z, `cutoffStatus: final`, `reconciledFromProvisional: true` (prior run: provisional at `3bc5241b1`) |
| Verdict | `held` (20 founder-gated holds) |
| Coverage | 468/468 named, 318/318 generic, 0 missing, 0 malformed evidence |
| Dispositions | 725 reviewed-no-change, 61 proposed-change; 39 records changed after `3bc5241b1` carry the PR and merge time that changed them; 22 keys left the registry (deletions and renames) with their PRs in `meta/inputs/seal-rekey-2026-12-02.json` |
| Founder rulings | 58 approved consequences, each dated by the merge that executed it (or marked no-op); 14 holds resolved by PRs before the founder packet are recorded as observations with no approval claimed; 20 still held |
| `validate-ledger` | `VALID` (exit 0) |
| Preview | `https://gaia-skill-tree.marco-tngsn.workers.dev/` at `817f029a8` (workflow run 46850572340); see `meta/rendered-verification.md` |

Command (the report's own reproduction line omits the last two flags):
`python3 -m scripts.monthly_closeout run --month 2026-11 --repo-root . --out-dir founder/reports/november-closeout-2026-11/meta --mode read-only --baseline founder/reports/november-closeout-2026-11/meta/inputs/baseline-2026-10.json --inputs founder/reports/november-closeout-2026-11/meta/inputs/inputs-2026-11.json --source-sha 817f029a804f0d0f9245fc5a4707019b010bc873 --resume --cutoff 2026-12-02T09:30:00Z`

**Limitations stated in the ledger and report:**

- The 13-D sweep ran at the tip with link probing switched off (Lead ruling 2026-12-02: no burst to github.com). The liveness dimension carries the 2026-11-27 results (17 findings). The other 12 dimensions ran at `817f029a8`.
- GitHub activity comes from two capped list calls at 09:27:44Z (200 PRs from #2358, 200 issues from #2019). A `git fetch` at 09:34:32Z found no commit after the tip on any branch. Issues opened or closed between 09:27:44Z and the cutoff are not covered.
- The hosted upstream census was not re-run; the upstream source was re-checked in the issue snapshot and local git only.

**For the founder:**

- **#1957 is open and not executed.** Your 2026-12-02 answer keeps rule A1 and closes #1957 through the issue-hygiene playbook. That route cannot run: `issueHygiene.writesEnabled` is false and #1957 is Class B. Closing it is a founder action (a human-review close with the support-piece note), or it waits for issue-hygiene writes.
- The 20 founder-gated holds are listed in the table above and in the report's "Held Human-Gated Boundaries".
- The tip sweep raised three new star-bar findings (`firecrawl/firecrawl-skills`, `garrytan/gbrain`, `open-gsd/get-shit-done`). An independent read-only check refuted all three: each is a suite capstone whose components all carry `blob/` links. The cause is a gap in `scripts/run_meta_sweep.py`: its missing-link branch does not apply the suite exemption.

## Phase II founder decisions (30 November packet and later rulings)

Counts come from `meta/founder-decisions-2026-11-30-dispositions.json` at the seal tip `817f029a8`. All 92 items are traced in local git or the record. No item is `unresolved`.

| Disposition | Count | Items |
|---|---|---|
| executed (merge SHA on `dev/november-2026-meta`) | 52 | DEF-1, DEF-4, DEF-6; HOLD-001, 002, 004, 005, 006, 009–020, 022, 023, 027–030, 032–034, 037, 047–057, 059–065, 079, 082, 085, 086 |
| no-op (no write needed: retain, keep, withdrawn, or dossier only) | 20 | DEF-2, DEF-5; HOLD-003, 007, 008, 021, 024, 025, 026, 031, 035, 036, 038, 040, 041, 043, 044, 046, 058, 067 |
| founder-gated (stays held) | 20 | DEF-3 (learnings phase, `GAIA_JEV_ENABLED`); HOLD-039, 042, 045, 069–077 (L4 review); HOLD-066 (next L4 page); HOLD-068 (own founder document); HOLD-078, 080, 081 (Steward/security custody); HOLD-083 (#1996 close); HOLD-084 (timeline proposal) |

DEF-6 has no PR. It was a local git configuration change, seen as the current state on 2026-12-02.

## Phase I founder decisions (26 November)

| ID | Decision | Answer |
|---|---|---|
| FD-N1 | Who produces A1–A5? | Answered 2026-11-26: the art already existed (gaia-research #338); image generation goes to Pi or AGY |
| FD-N2 | Who produces R1–R3? | Answered 2026-11-26: Rive is Opus-only and on hold; slots keep their approved fallbacks |
| FD-N3 | Who stamps? | Answered 2026-11-26: "The dev preview is the stamp." |
| FD-N4 | LR-1 wiring reading | Answered 2026-11-26: LR-1 confirmed |

Verbatim answers are in CAMPAIGN.md, "Founder rulings (verbatim)", entries of 2026-11-26.
