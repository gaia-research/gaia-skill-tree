# Arbor I, phase 2: foundation repair and benchmark readiness

Campaign record for the phase the founder opened on 2026-12-03 at about 20:40 Asia/Manila. The
brief and the founder's later message are recorded verbatim in `FOUNDER-BRIEF.md` in this folder.
The earlier phase (the overnight research campaign) is `../arbor-i-research-2026-12-03/`.

**Lead:** Claude Opus 5.5 (took over from Fable 5.2 in the same Claude Code session,
`6b77da16-b57c-482c-ab66-369d047cd046`). **State: ready for founder review** (handoff `READINESS.md`; formal research blocked on B5).

## Founder rulings in force

- H1, H3 approved; S2 approved for proposal development; S3 approved as a working proposal; E1
  superseded by the Claude Zero Bench decision. Recorded in `../arbor-i-research-2026-12-03/`
  (`CAMPAIGN.md` § Founder rulings, `FOUNDER-REVIEW.md` § 10, `review-manifest.json`
  `founderRuling`, page rebuilt) in commit `e631aef23`, before any work acted on them.
- S1, L1–L4, E2, H2, P1, P2 stay open. Nothing is admitted, interpreted, published or merged.
- Claude Zero Bench (brief §3–§5) recorded as **B7** in gaia-research `founder/RATIFICATION.md`,
  with lexicon terms `benchmark launcher` and `claude-zero-bench` (gaia-research `9254b89`).
- "dont pin" (20:47): no Claude Code version pin and no auto-update suppression; version and binary
  hash recorded on every receipt; inventory and isolation verified on every launch.

## Starting state (reconciled 20:44)

| Repo | Branch | Head at start | PR |
|---|---|---|---|
| gaia-skill-tree | `dev/arbor-i-research-20261203` | `83ea61676` (main merged after close) | draft #2660 |
| gaia-research | `research/arbor-i-campaign-20261203` | `55a77ae` | draft #349 |
| gaia-skill-heaven | `feat/arbor-i-consumer-lane-steering` | `37ac4b6` (contains main `2d8530f`) | draft #307 |

Claude Code on this host: 2.1.335 (the campaign ran on 2.1.334; it updated itself).

## Workstreams

| Lane | Owner | Repo, worktree, branch | Deliverable |
|---|---|---|---|
| Launcher | agent (Opus) | heaven, `~/arbor-wt/heaven-bench`, `feat/claude-zero-bench` (new, from main) | `packages/claude-zero-bench`, installed; reuse audit; receipts; Herdr skill |
| Tree identity (H1) | agent (Sonnet) | tree, `~/arbor-wt/tree-identity`, `dev/arbor-identity-publication` | `docs/graph/arbor/identity.json` under `gaia.arbor-identity/v1` |
| Heaven identity (H1) and H3 | agent (Opus) | heaven, `~/arbor-wt/heaven`, `feat/arbor-i-consumer-lane-steering` (#307) | consume the Tree file on every path; four failure states; gate disclosure |
| Pipeline repair | agent (Opus) | research, `~/arbor-wt/research-lab`, `research/arbor-bench-integration` | arbor-lab through the launcher; defects; fixture suitability classes; skills |
| Rubric (S2) | agent (Opus) | research, `~/arbor-wt/research-rubric`, `research/arbor-rubric-boundaries` | boundary proposal, analysis, relabel method |
| Payload (S3) | agent (Opus) | research, `~/arbor-wt/research-payload`, `research/arbor-payload-contract` | reconciled contract proposal; #207 comment draft |
| Governance, integration, handoff | lead | campaign branches | B7, merges, readiness artifact |
| Qualification and acceptance | independent agents, after the launcher lands | — | B5 adversarial probes; the eight demonstrations; review |

Sub-branches are merged into the campaign branches by merge commit; the PRs stay drafts.

## Decision ledger (lead)

| When | Decision | Why |
|---|---|---|
| 20:50 | New decision id **B7**, not B6 | Open item 12 of the oracle reserves B6 for a downstream citation; reusing it would make that citation resolve to the wrong rule. |
| 20:50 | B7 status recorded as INVARIANT, flagged as the recorder's reading | It governs evidence credibility like B2–B5; the owner may reclassify. |
| 20:50 | Contract for the identity artifact fixed by the lead before dispatch | Tree and Heaven lanes run in parallel and must not invent two shapes. |
| ~21:40 | Identity entries carry `behavioralSha256`; consumers join content-pinned, behaviour-equivalent or stale | The first cut published raw bytes only; 7 of 11 byte-changed pins are behaviour-equivalent, and a raw-byte join would drop them on every curation edit (Tree #2441). |
| ~22:30 | Pipeline lane merged before the launcher lane finished | Tested against the launcher's committed v1 schemas with a fake backend and one live wiring run; follow-ups land after the launcher's final report. |
| ~22:30 | Arm asymmetry sent back to the launcher lane as must-fix | On 2.1.335 skill arms list bundled `design`, `doctor`, `plugin-authoring`; the doorless placebo lists none. A treatment contrast needs a route-matched placebo; the doorless floor stays the placebo-of-record for product-level comparisons. |
| ~00:40 | Launcher sent back for a hardening round; evidence class on this host capped at `smoke` with a separate `b5` block | The independent qualification found B5 unmet and two receipt checks asserted rather than measured; B5 says workstation runs are smoke and must say so. A higher class needs a backend the founder approves (dedicated trial user or per-trial VM), not a renamed label. |
| ~00:40 | No VM or dedicated-user backend built without approval | No VM tool is installed; a dedicated macOS user needs an admin step. Both are host changes for the founder to authorize. |

## Status log (newest first)

- 11:20 (12-04) Handoff written: `READINESS.md` and `readiness.html`.
- ~11:10 (12-04) Re-test of `956ab1a` merged (gaia-research `57531c9`):
  - R1–R4 fixed; all regression items hold; no new defect.
  - The README now names `/dev` listing under the metadata residual (Heaven `90af1cf`).
  - Claude Code updated itself to 2.1.336 between the two rounds; the launcher recorded the new
    version and every check passed.
- ~10:30 (12-04) Launcher fix round `956ab1a` installed. arbor-lab's spec env namespaces now match
  the launcher's (gaia-research `64e708c`).
- ~10:00 (12-04) Eight pipeline doc gaps fixed (gaia-research `dfe4998`). Qualification studies now
  write to a study-local ledger.

- 01:25 (12-04) Independent acceptance of `7de342d` merged (gaia-research `73a7ba2`):
  - **Passed:** items 1, 2, 4, 5, 6, 7 and 8 demonstrated. Item 3 (isolation between arms) is
    partial.
  - **Defects:** R1 notifyd cross-arm channel; R2 tty access; R3 skill-name path traversal writing
    outside the trial before refusal; R4 processes outliving the launch.
  - **Pipeline docs:** eight gaps.
  - **Fix round dispatched:** launcher R1–R4 plus the scan, env and residual docs, and the eight
    pipeline doc gaps. The verifier will re-test the new release.
- ~00:55 (12-04) Pipeline v2 adoption merged (gaia-research `f932b0c`): arbor-lab on receipt v2; live
  proof `bench-wiring-3`.
- ~00:30 (12-04) Tree ingest and audit playbooks follow B7 (`dbd6efcd6`); rubric boundary rules
  renamed BR1–BR9 (gaia-research `fbbbbbf`).

- ~00:40 Adversarial B5 qualification merged (gaia-research `6f34c11`): files, network, keychain and other arms' trial dirs held; system services (clipboard, screen, preferences, shared memory), placebo contamination by case variant, harness identity and receipt tamper detection failed. No credential found in any file.
- ~00:00 Launcher draft PR gaia-skill-heaven#311; contrast fix for per-arm triggers (`0780b30`).
- ~22:30 Pipeline repair merged (gaia-research `ee0031f`; 55 + 61 tests pass). Retrospective suitability labels put 27 of 31 Arbor I cells at saturated, including the passed gates (anchors at one bound).
- ~22:15 Heaven identity and H3 done on #307 (`41b0497`; 2226 tests pass; all four identity states disclosed).
- ~22:00 Tree identity merged (`cd30dddab`); `--check` passes.
- ~21:30 Rubric (S2) and payload (S3) proposals merged (gaia-research `5715b30`, `0b74b14`).
- 20:55 Six lanes dispatched; governance recorded (B7).
- 20:49 Rulings recorded verbatim and pushed (`e631aef23`).
- 20:44 State reconciled: three draft PRs open, worktrees clean, Claude Code 2.1.335.
