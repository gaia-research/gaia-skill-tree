# Arbor I foundation readiness

Handoff for the brief of 2026-12-03 ("ARBOR I — FOUNDATION REPAIR & BENCHMARK READINESS", verbatim in
`FOUNDER-BRIEF.md`). Lead: Claude Opus 5.5. Written 2026-12-04 (Asia/Manila). The review page is
`readiness.html` in this folder; this file is the record.

## Conclusion first

The conclusion the brief hoped for can be supported in part:

- **Supported.** The canonical benchmark launcher is installed and in use. Every Arbor pipeline route
  goes through it, and the pipeline has no fallback to native execution. The governance is recorded
  (B7). The remaining founder decisions are listed in one place (§10). A future agent can run a
  qualification study without rebuilding the infrastructure (§3, §6).
- **Not supported.** The launcher is qualified as a **smoke** instrument, not as a B5 instrument.
  On this workstation it cannot establish a clean sandboxed install, and every receipt says so
  (`b5.status: not-established`). No experiment can produce stamp-eligible evidence until the
  founder approves a B5 backend and it passes the same adversarial battery (§5, §11).

Status therefore: **READY FOR FOUNDER REVIEW**, with B5 as an explicit blocker for formal,
stamp-eligible research. Nothing in this phase claims B5.

## 1. Decision ledger

Founder rulings, recorded verbatim before any work acted on them (Tree `e631aef23`):

| Card | Ruling | Where it is acted on |
|---|---|---|
| H1 | Approved: the Tree publishes the canonical identity artifact; Heaven consumes it with no competing identity | §7 |
| H3 | Approved: disclose inapplicable human-led claims at the Ultra gate; keep explicit-invocation restrictions | §7 |
| S2 | Approved for proposal development; founder ratifies | §8 |
| S3 | Approved as a working proposal via gaia-research#207; no schema ratification | §9 |
| E1 | Superseded by the Claude Zero Bench decision | §2–§5 |
| "dont pin" (20:47) | No version pin, no auto-update suppression. The lead's reading is recorded in `FOUNDER-BRIEF.md` | §4 |
| S1, L1–L4, E2, H2, P1, P2 | Open | §10 |

The lead's own decisions, with reasons, are in `CAMPAIGN.md` § Decision ledger (B7 rather than B6;
identity behaviour digests; route-matched placebo; the evidence class capped at smoke; no VM or
dedicated-user backend built without approval; boundary rules renamed BR1–BR9).

## 2. Ratification record

gaia-research `founder/RATIFICATION.md` row **B7** (commit `9254b89`, branch
`research/arbor-i-campaign-20261203`) carries the governing principle verbatim:

> All approved Claude Code benchmark sandbox environments must originate from Claude Zero Bench.
> Research agents must not independently improvise alternative benchmark launch environments.

It also records:

- the arm kinds;
- customer and research separation;
- other harnesses needing their own approved launcher;
- documented test-specific scripts allowed inside the launcher;
- no shadow launchers, undocumented routes or silent native fallback;
- "B7 does not by itself satisfy B5";
- historical research kept under its original classification.

Lexicon terms `benchmark launcher` and `claude-zero-bench` were added to `founder/lexicon.gaia.zero.json`;
the gate is clean.

Two things for the owner to confirm:

- **The id.** B6 is reserved by open item 12, so this is B7.
- **The status.** INVARIANT is the recorder's reading, flagged in the row.

## 3. Install and invocation

Source: gaia-skill-heaven `packages/claude-zero-bench/` on `feat/claude-zero-bench` (draft #311).
Installed release: `claude-zero-bench 0.1.0 (7de342d198c6)`.

```bash
# install from a clean checkout of the branch (refuses a dirty tree); reversible
node packages/claude-zero-bench/scripts/install.mjs
claude-zero-bench --version
~/.local/share/claude-zero-bench/uninstall.sh

# one arm
claude-zero-bench plan  --spec arm.json      # compile only
claude-zero-bench probe --spec arm.json      # full envelope, killed at system:init
claude-zero-bench run   --spec arm.json --operator-config-dir "$CLAUDE_CONFIG_DIR"
claude-zero-bench verify-receipt <receipt.json>
claude-zero-bench contrast <receipt.json>...

# from a Herdr pane (panes do not inherit CLAUDE_CONFIG_DIR: pass it)
claude-zero-bench interactive --spec arm.json --operator-config-dir <dir>

# the Arbor pipeline, from the gaia-research root; every trial is a launcher call
scripts/arbor-lab/bin/lab-freeze    experiments/<exp>/protocol.json
scripts/arbor-lab/bin/lab-preflight experiments/<exp>/protocol.json --model <id> --operator-config-dir <dir>
scripts/arbor-lab/bin/lab-calibrate experiments/<exp>/protocol.json --model <id> --operator-config-dir <dir>
scripts/arbor-lab/bin/lab-run       experiments/<exp>/protocol.json --models <id> --operator-config-dir <dir>
scripts/arbor-lab/tools/lab-score-all experiments
scripts/arbor-lab/tools/lab-analyze … ; scripts/arbor-lab/tools/lab-receipts …
```

- **Output.** One JSON line. Exit codes: 0 completed, 2 usage, 3 refused, 4 failed, 5 timeout.
- **Arm kinds:**
  - `placebo` (doorless floor, placebo-of-record);
  - `route-matched-placebo`;
  - `sham-skill`;
  - `single-skill`, `skill-pair`, `ordered-composition`, `suite`;
  - `product-floor`, which is refused as a placebo.
- **Operator recipe.** `herdr-benchmark-pane` skill: the operator copy at
  `~/.agents/skills/herdr-benchmark-pane/` and the repo copy in Heaven
  `packages/core/skills/herdr-benchmark-pane/`.

**Why not reuse what existed.** The launcher reuses core's `compile()` for every route (plus
`materialize()`, `resolveSkill()`, `doseSummary()` and `resolveDoorMcpConfig()`) without changes.
What it adds did not exist anywhere:

- a trial envelope;
- an auth broker;
- OS confinement;
- a fail-closed inventory check;
- a launch receipt.

These are research-only concerns, so they are kept out of the customer `claude-zero`.

**Why Fable built its own launch path.** Nothing produced an isolated, verified trial at the time.
arbor-lab admitted skills by the superseded T9 route, kept the real HOME and config for the login,
and ran Bash unconfined, and its own README did not count those runs as B5.

Full audit: `packages/claude-zero-bench/REUSE-AUDIT.md`.

## 4. Architecture and ownership

```
Herdr pane ─► claude-zero-bench ─► one isolated arm ─► launch receipt (v2, sealed, ledger)
                 (Heaven)              (Seatbelt + proxy,       │
                                        fresh HOME/config/tmp)  ▼
                               arbor-lab trial record ─► lab-analyze ─► lab-receipts draft
                                    (Research)                          │ (founder L1/L2)
                                                                        ▼
                                        Tree registry/arbor sources ─► replay ─► identity, profiles, site
                                                (Tree)
```

| Owner | Owns | This phase |
|---|---|---|
| Gaia Research | Methodology, B-series governance, protocols, fixtures, evaluation, arbor-lab | B7 and lexicon; pipeline through the launcher; suitability classes; rubric and payload proposals; qualification and acceptance records |
| Gaia Skill Heaven | Launchers and composition (core `compile()`, `claude-zero`, `claude-zero-bench`) | `claude-zero-bench` package; identity consumption and H3 disclosure on #307 |
| Gaia Skill Tree | Arbor ledger, identity contract, projections, site | `gaia.arbor-identity/v1` at `/graph/arbor/identity.json`; ingest and audit playbooks follow B7 |

**"dont pin" as built.** The launcher accepts whatever Claude Code is installed. It records the
version and binary sha256 in every receipt and verifies the harness's Anthropic signature. It
verifies the live inventory and confinement on every launch, so a version that breaks the clean
route fails at launch instead of producing a mislabelled trial. `contrast` refuses to compare
receipts across harness versions, and the payload proposal keeps one version per result entry.

**Open tension for the founder.** The launcher README's description of a B5 backend asks for "a
pinned, hash-verified copy the launcher installs". That reads against "dont pin". The point of that
line is separation from the operator's own install, not freezing a version. If the founder approves
a B5 backend, the lead proposes a launcher-owned install that updates as Claude Code does and is
hash-recorded per trial, not a frozen version.

## 5. B5: qualification results and limits

**Two independent rounds on the workstation backend.**

- **Adversarial qualification of `948a54d`** (gaia-research
  `experiments/claude-zero-bench-qualification/b5-adversarial/REPORT.md`).
  - Held: files, network, keychain and other arms' trial directories.
  - Failed: system services (clipboard, screen capture, other apps' preferences), cfprefsd and
    POSIX shared memory as cross-arm and persistence channels, case-variant `.Claude` contamination
    of the doorless placebo, an unsigned harness accepted (and handed the token), 9 of 15 receipt
    tampers undetected, and spec env values not keyed.
  - No credential was found in any file. The probe's own host residue (a preferences plist and a
    shm segment) was removed by its cleanup step.
- **Hardening round, release `7de342d`.** Every finding above has a fix and a test:
  - deny-by-default Seatbelt;
  - case-folded contamination refusal;
  - a Seatbelt deny on settings names in the workspace;
  - a post-run rescan;
  - an Anthropic signature gate checked before auth;
  - sealed receipts tied to an append-only ledger;
  - env values keyed into the contrast;
  - a `b5` block on every receipt.
- **Independent acceptance of `7de342d`.** See §11.

**What remains and is structural.** These limits are why the class is `smoke`:

- the operator's workstation and login session (shared kernel, user, WindowServer, per-user
  services);
- the operator's auto-updating Claude Code install;
- account-delivered remote settings and policy, which are hashed but not controlled;
- file metadata visible;
- `CLAUDE_CODE_MESSAGING_TOKEN` visible to Bash (it reaches only the trial's own socket);
- the ledger is tamper-evident against others, not against the operator.

**What a B5 backend needs (founder decision).**

- A launcher-owned harness install (see §4 on pinning).
- A principal that is not the operator: either a dedicated non-login macOS user per trial or arm,
  which needs an admin step, or a per-trial VM; no VM tool is installed.
- A way for the subscription login to reach that principal without exposing the operator's
  credential.

Nothing was built toward this without approval.

**Two placebo questions** (launcher README):

- May the route-matched placebo be the B2 comparator for skill-effect contrasts? It matches the
  skill arms' route; the doorless floor stays the placebo-of-record for product-level comparisons.
- Does the floor (T9b) need `--setting-sources project` at all? That source was the
  case-variant contamination channel. It is now closed by the launcher, not by the route.

## 6. Herdr and the pipeline

- **Herdr.**
  - A fresh agent ran the end-to-end chain from a Herdr pane it created and then closed (gaia-research
    `experiments/czb-qualification-e2e/E2E-REPORT.md`).
  - It found 14 defects, all fixed. F2: panes do not inherit `CLAUDE_CONFIG_DIR`, so the launcher
    and lab now take `--operator-config-dir` and refuse rather than hint at a bare `claude`.
  - The acceptance verifier repeated a Herdr launch on `7de342d` (§11).
- **Pipeline.** arbor-lab launches only through `claude-zero-bench` (`lab/bench.py`), with
  ENVIRONMENT_UNAVAILABLE and AUTH refusals stopping the run. The defects the brief names are fixed:

  | Brief §8 item | Fix |
  |---|---|
  | Unstable per-model digests | deterministic seed hashing; contrast-key grouping (`analyze/contrastkey.py`) |
  | Shared temp | per-trial TMPDIR inside the launcher's envelope |
  | `lab-run` endpoint output | quiet by default; `--show-endpoints` |
  | Permission-denial confounds | protocols declare `instrumentCommands` and a `constructDenials` rule; posture denials are excluded |
  | Isolation verification | every trial carries its launch receipt; analysis groups by contrast key |
  | Calibration | classes `invalid`, `saturated`, `inconclusive`, `informative` (`lab/suitability.py`, Wilson 90% or seeded bootstrap); treatment refused unless informative, except a pre-registered negative control |

  The other changes:
  - **Schema and versions.** Trial schema v2 and the launch receipt v2, which carries the `smoke`
    and `b5` fields, the confinement verdict and the prompt as template plus trigger.
  - **Qualification.** `study` blocks, with a minimum of 4 trials per arm.
  - **v2 adoption** (gaia-research merge `f932b0c`):
    - **Receipts.** A completed launch must be `smoke` with `b5.status: not-established` and must
      pass `verify-receipt`. Asserted checks are disclosed, never counted as measured. The record
      class is copied verbatim from the receipt.
    - **Arms and env.** Every arm declares the frozen task as the template plus its trigger, and
      the launcher's contrast key is the main grouping. No spec env is set outside the allowlist.
    - **Live proof.** Tests at `tests/smoke/bench-wiring-3/` ran on release `7de342d`: three
      receipts verify, and `contrast` gives `ok` on placebo against single-skill. Tests: 68 + 73
      pass.
    - **Seed fix.** The first live attempt was refused `SEED_CONTAMINATED` because arbor-lab's own
      seed set `core.hooksPath`. The launcher caught the lab's own seed, and the seed is fixed.
  - **Change log.** `HARNESS-CHANGES.md`.
  - **Historical outputs.** They are unchanged; the tests pin them.
  - **Skills.** The nine research skills `gaia-arbor-*` in gaia-research and the Tree's ingest and
    audit playbooks follow B7; `gaia-arbor-publish` needed no change.

**What the new classes say about Arbor I.** Applied retrospectively:

- 27 of 31 cells are `saturated`, including the gates that passed, and 4 are `inconclusive`. None
  is informative.
- About 15 trials per arm are needed to detect a 0.3 difference on a 0/1 endpoint.
- This bears on L1 ("admit the 17 receipts from cells whose gate passed"). Those receipts remain
  historical, workstation smoke evidence predating B7, and the new classes would not call their
  cells informative.

## 7. Identity (H1) and restriction (H3)

- **Tree.**
  - `docs/graph/arbor/identity.json` (`gaia.arbor-identity/v1`, schema
    `registry/arbor/contracts/identity.schema.json`, 468 skills) is built by `gaia dev docs`.
  - `build_docs.py --check` hard-fails when it is stale.
  - Each entry carries `contentSha256` and `behavioralSha256`. The join rule is content-pinned,
    behaviour-equivalent, stale pin or retired; 7 of the 11 byte-changed pins are
    behaviour-equivalent.
  - Merged to the Tree campaign branch (`cd30dddab`). The live site serves it only after #2660
    merges.
- **Heaven #307.**
  - Every consumer path reads the Tree artifact; there is no competing identity.
  - The missing, malformed, stale and incompatible states are each disclosed and tested (2226
    tests pass).
  - H3: an inapplicable human-led claim is disclosed at the Ultra gate as not applied, and
    explicit-invocation restrictions stay enforced.
  - Known limits:
    - the bundled corpus must be re-vendored after the Tree merges, until then the live site reads
      MISSING;
    - composition edges match exact pins only;
    - STALE counts could mislead a casual reader.

## 8. Rubric proposal (S2)

gaia-research `experiments/arbor-i-campaign/stamp-rows/rubric-proposal/` contains:

- `PROPOSAL.md`: boundary rules BR1–BR9 for rows S1–S3;
- `ANALYSIS.md`;
- `RELABEL-METHOD.md`.

Proposal only; the R1 rubric is unchanged.

**Flip sensitivity:** S1 32, S2 16, S3 8, S4 4, S5 0. The decisive rows agree in 9 of 14.

**Defects found:**
- S5 is inert at R1;
- control #11 cannot be pinned;
- seed 03 is unpinned.

**Eight founder questions:**
- human approval gates (BR1);
- T10 probe patches;
- additive-only writes;
- griller cap;
- unattended applicability;
- control #11;
- relabel parameters;
- S5.

The illustrative tiers are not adopted.

## 9. Result payload proposal (S3)

gaia-research `docs/research/hh-result-payload-proposal.md` is at revision 2, with a lead note that
`b5.status: established` is the receipt field that shows a clean install. It was posted to
gaia-research#207 (comment 7385321129).

What it proposes:
- one payload per skill, with a `results[]` entry per recorded scope ("dont pin" in the record);
- no continuous numbers;
- integer-and-enum contrast citations, with n travelling with the word;
- calibration classes carried, never citing `invalid`;
- the Tree re-derives verdicts and fails closed.

It has eleven founder questions (§14 of the proposal). Not ratified.

## 10. Outstanding decisions and release gates

**Founder decisions still open:**

- Review cards S1, L1–L4, E2 (RFC #347), H2, P1 (merge order) and P2 (publish the report).
  - L1 should be read with §6: the new classes call no Arbor I cell informative.
- The B5 backend: dedicated user or VM, harness install, how the login reaches the trial (§5).
- Pinning wording for that backend (§4).
- The route-matched placebo as the B2 comparator; the floor's `--setting-sources project` (§5).
- B7's id and status as recorded (§2).
- Rubric questions (§8) and payload questions (§9).

**Release gates. Nothing is merged; all PRs are drafts.**

| Gate | State |
|---|---|
| Heaven #311 (launcher) and #307 (identity, H3) | CI green; founder merge |
| Tree #2660 | CI as of the handoff in `CAMPAIGN.md`; founder merge; then Heaven re-vendors identity |
| Research #349 | founder merge |
| Launcher release used for formal work | must be rebuilt from the merged `main` commit and reinstalled; the receipts record that commit |
| B5 backend | not built (founder) |

**Disclosures:**

- **Host changes.**
  - `~/.local/bin/claude-zero-bench` and `~/.local/share/claude-zero-bench/`, removable with
    `uninstall.sh`.
  - The operator copy of `~/.agents/skills/herdr-benchmark-pane/SKILL.md` was replaced; backups
    sit beside it.
  - Scratch lives under `~/arbor-wt/tmp/`.
- **Ledger entries.** The launcher's append-only ledger holds 76 entries from the build agent's
  first test run before tests were pointed at a temp ledger, plus the qualification and acceptance
  launches. They are not evidence and were left in place, because the ledger is append-only.
- **Probe residue.** Removed by the probe's cleanup step.

## 11. Independent verification

<!-- ACCEPTANCE -->

## 12. First formal experiments, after approval

No experiment can produce stamp-eligible evidence today. The reasons:

- **B5.** Every receipt is `smoke`.
- **The rubric (S2).** Not ratified.
- **The payload (S3).** A working proposal only.
- **Admission.** L1 and L2 are open.
- **Labelling.** A stamp needs two labelers with measured agreement.

The order below gets there with the least waste:

1. **B5 backend qualification.** Not a skill experiment. Build the approved backend and run the
   adversarial battery and the eight demonstrations on it. It unblocks every experiment below and
   needs only the backend ruling.
2. **Fixture calibration study.** Placebo arms only, plus a known-positive control per construct.
   The goal is fixtures that classify `informative`, to replace the saturated Arbor I fixtures.
   Smoke-class runs are useful even before B5. They are never stamp-eligible.
3. **Placebo comparator study.** The route-matched placebo against the doorless floor on the
   calibrated fixtures. It measures the route confound and informs the B2 comparator question.
4. **Single-skill contrasts on the Arbor I constructs** (design gate, plan stop, root-cause debug,
   verification before completion). Pre-registered, at least about 15 trials per arm, on
   informative fixtures, with sham-skill controls.
   - **Stamp-eligible when:** B5 is established on every receipt, the rubric pin is ratified, the
     payload schema is ratified, two labelers are on the load-bearing rows, and a curator interprets
     the result.
5. **Pair and ordered-composition edge observations.** Only for pairs whose singles came out
   informative.
   - **Stamp-eligible when:** the same gates as item 4 are met, plus edge-interpretation authority (L4).
6. **The S2 relabel study.** Human labelers run the BR1–BR9 method. It needs the relabel
   parameters approved. It produces no stamps itself but is a precondition for any.

Historical Arbor I evidence keeps its original classification (B7) and is not re-run.

## Canonical handoff

<!-- HANDOFF -->
