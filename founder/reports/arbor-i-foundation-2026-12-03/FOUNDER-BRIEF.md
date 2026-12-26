# Founder brief: Arbor I foundation repair and benchmark readiness (verbatim)

Received 2026-12-03 at about 20:40 Asia/Manila in the Arbor I campaign session (Claude Code
session `6b77da16-b57c-482c-ab66-369d047cd046`), pasted by the founder as the whole message.
Recorded here verbatim before anything acts on it. A later founder message in the same session
(20:47) is recorded after the brief.

---

# ARBOR I — FOUNDATION REPAIR & BENCHMARK READINESS

**Lead:** Claude Opus 5.5 High  
**Session:** Continue the existing compacted Fable campaign session  
**Orchestration:** Autonomous subagent delegation at your discretion  
**Mission:** Repair, establish, standardize and verify the foundations necessary for formal Arbor benchmarks.

## 1. Resume the existing campaign

You are taking over from Fable as the accountable lead of Arbor I.

Do not restart the campaign. Recover its durable state, founder review, evidence, outstanding decisions, branches and implementation context.

Existing receipts:

- Primary PR: gaia-research/gaia-skill-tree#2660
- Research: gaia-research/gaia-research#349
- Skill Heaven: gaia-research/gaia-skill-heaven#307
- Proof of work: gaia-skill-tree#2659
- Founder review: `founder/reports/arbor-i-research-2026-12-03/FOUNDER-REVIEW.md`
- Interactive review: `review.html`
- Campaign handoff: `CAMPAIGN.md`

Read the current agent playbook, my profile, applicable Opus prompting guidance, repository instructions and canonical founder ratification documents.

Reconcile current branches and HEADs before making changes.

## 2. Founder decisions

Record the following decisions in the existing founder review and its machine-readable companion. Preserve all undecided cards.

### H1 — Approved

Gaia Skill Tree shall publish the canonical Arbor identity artifact under its own versioned schema.

Skill Heaven consumes this artifact. It must not independently reconstruct or maintain competing canonical skill identities.

Repair the missing `/graph/arbor/identity.json` publication pathway.

Verify the actual publication and consumption contract, including missing, malformed, stale and incompatible identity data.

### H3 — Approved

Disclose inapplicable human-led claims at the Skill Ultra gate.

Do not silently discard applicable safety information or imply that a restriction has been enforced when it has not.

Preserve existing explicit invocation restrictions.

### S2 — Approved for proposal development

Delegate the development of precise rubric boundary cases resolving the disagreements between the independent labelers.

Investigate why agreement on individual rows did not translate into agreement on final verdicts.

Produce examples, counterexamples, deterministic decision rules where appropriate, and a relabeling methodology.

The revised rubric remains subject to founder ratification. Do not manufacture agreement or adopt new classifications autonomously.

### S3 — Approved as a working proposal

Advance the result payload proposal through gaia-research#207.

Reconcile the Research-to-Arbor contract, including evidence provenance, model and harness applicability, uncertainty, versioning, validation, replay and projection.

This authorizes development and review of the proposal, not final schema ratification.

### E1 — Superseded by the Claude Zero Bench founder decision

Do not assume Docker, cloud infrastructure or a remote server is necessary.

We already invested in Skill Zero launchers, benchmark floors and reproducible sandbox tooling.

The founder directs that these existing foundations be consolidated into a canonical benchmark launcher, beginning with Claude Code.

See section 3.

### All other founder decisions

Leave S1, L1–L4, E2, H2, P1 and P2 open.

Preserve current governed behavior while these decisions remain outstanding.

Do not admit pending evidence, adopt interpretations, publish research, ratify RFC #347, change H2 policy or assume merge authorization.

Update the decision artifact accordingly.

## 3. New canonical founder decision: Claude Zero Bench

The product and research surfaces shall be deliberately separate.

**Claude Zero (`claude-zero`) is the customer product.**

It provides the clean product-floor experience while retaining Skill Heaven's summon door and supported customer controls.

**Claude Zero Bench (`claude-zero-bench`) is the canonical Claude Code research launcher.**

It provides the clean, controlled and reproducible execution environments necessary for formal Gaia Research benchmarks.

It is not a customer-facing Skill Heaven rung. It is not merely another alias for Claude Zero.

Create and install Claude Zero Bench as an actual executable launcher, available to research agents through their ordinary terminal environment.

Reuse existing engineering wherever appropriate.

Investigate:

- `gaia-skill-heaven/packages/claude-zero/`
- `gaia-skill-heaven/packages/core/`
- Existing doorless benchmark-floor implementation.
- Existing own-placebo enforcement.
- `gaia-research/scripts/hell-heaven-bench/`
- `gaia-research/scripts/hell-heaven-bench/harness-probes/`
- Existing sandbox generators and isolation receipts.
- `herdr-benchmark-pane` and associated orchestration skills.
- Arbor I's new `scripts/arbor-lab/` implementation.
- Existing Codex Zero, Pi Zero, AGY Zero and other harness implementations as architectural precedents.

Determine why Fable's campaign did not reuse the existing benchmark infrastructure.

Do not build a parallel system without establishing why reuse is insufficient.

## 4. Benchmark launcher architecture

Claude Zero Bench shall be the single canonical entry point for approved Claude Code benchmark environments.

Every benchmark arm must originate from this launcher.

The launcher must support controlled composition of:

- Doorless, no-skill placebo.
- Sham-skill controls.
- Individual skill treatments.
- Skill-pair treatments.
- Ordered compositions.
- Skill suites.
- Explicit product-floor comparisons where the product itself is the subject of research.
- Approved harness and permission variants.

The benchmark launcher must not impose one fixed experimental configuration on every research question.

It establishes the controlled environment; the experimental protocol determines what is admitted into that environment.

A product-floor comparison must never be mislabeled as the doorless placebo.

### Isolation requirements

Establish and verify:

- Disposable per-trial project directories.
- Fresh, isolated harness configuration.
- Pinned Claude Code version.
- Explicit model, effort and permission settings.
- No unintended inherited skills, hooks, plugins, MCP servers or instructions.
- No inherited conversation history.
- Explicitly admitted experimental dependencies.
- Private temporary directories.
- Controlled environment variables.
- Supported subscription authentication without exposing credentials.
- No unintended mutation of the operator's host environment.
- Appropriate filesystem, network and execution restrictions.

Distinguish harness-composition isolation from operating-system sandboxing.

A temporary configuration directory alone is not sufficient evidence of security isolation.

Determine through adversarial probes whether the existing local clean-room mechanisms satisfy B5 and the necessary execution safety requirements.

If stronger isolation is necessary, Claude Zero Bench should orchestrate that backend rather than forcing research agents to adopt a separate entry point.

Do not silently weaken B5 to make the launcher pass.

### Evidence requirements

Each invocation must produce a reproducible launch receipt containing, where applicable:

- Launcher version and commit.
- Harness version.
- Model and effort.
- Experimental arm.
- Effective skill and tool inventory.
- Explicit configuration and permission posture.
- Fixture and protocol hashes.
- Skill content hashes.
- Isolation and contamination checks.
- Execution result.
- Artifact and transcript references.

Never include credentials or secret values in evidence.

Fail closed when mandatory isolation or provenance checks cannot be satisfied.

## 5. Canonical research governance

Record the founder's decision in Gaia Research's canonical ratification system.

Inspect the existing decision numbering, lexicon, B5 invariant and associated founder documentation before choosing the appropriate new decision identifier.

The governing principle is:

> All approved Claude Code benchmark sandbox environments must originate from Claude Zero Bench. Research agents must not independently improvise alternative benchmark launch environments.

Claude Zero Bench is the first implementation of this canonical benchmark-launcher architecture.

Future harness-specific research launchers, such as Codex Zero Bench or Pi Zero Bench, must follow the same architectural and evidence principles and receive appropriate approval before becoming alternative benchmark entry points.

Do not require Claude Code to impersonate or execute other harnesses.

Existing test-specific scripts remain permissible when genuinely necessary for the experimental construct, provided their use is explicitly documented and their execution remains within the approved benchmark environment.

An exception that requires bypassing the canonical launcher must receive separate approval.

No shadow launchers. No undocumented alternate routes. No silent fallback to native workstation execution.

Existing historical research remains preserved under its original evidence classification.

## 6. Herdr as the standard execution surface

The normal benchmark workflow shall be:

Herdr split → Claude Zero Bench → isolated experimental arm → evidence receipt → evaluation → Arbor research pipeline.

Integrate the existing Herdr benchmark orchestration skill rather than inventing a competing multiplexer workflow.

Research agents should be able to provision and observe benchmark sessions from Herdr with explicit working directories and independently identifiable panes.

Support both interactive observation and automated repeated trials through the same canonical launcher.

Automated orchestration may create multiple trials, but it must not bypass launcher validation.

Preserve the controlling agent's session and prevent cross-arm contamination.

Document the actual installation and invocation commands.

## 7. Ownership boundaries

Maintain the established architecture.

**Gaia Research**

Owns benchmark methodology, research governance, experimental protocols, fixtures, evaluation, results and research publication.

Owns the canonical research policy requiring approved benchmark launchers.

**Gaia Skill Heaven**

Owns the harness launcher implementations and shared composition machinery.

Maintain a clear distinction between Claude Zero as the customer product and Claude Zero Bench as research infrastructure.

Do not introduce research instrumentation or experimental behavior into ordinary customer sessions.

**Gaia Skill Tree**

Owns Arbor's canonical behavioral ledger, identity contracts, deterministic projections and presentation surfaces.

It consumes properly governed research records.

Avoid duplicated ownership, competing schemas and circular dependencies.

## 8. Repair the Arbor research pipeline

Update Fable's twelve pipeline skills and supporting tools to use the canonical benchmark launcher.

The existing `/gaia-arbor-full-pipeline` and atomic research skills should remain the research-facing orchestration layer.

They should delegate environment creation to Claude Zero Bench rather than independently constructing their own environments.

Repair the known harness defects:

- Unstable per-model evidence digests.
- Shared temporary directories.
- Unnecessary endpoint output from `lab-run`.
- Permission-denial confounds.
- Inadequate verification of environmental isolation.
- Any additional material defects found during the infrastructure audit.

Address calibration methodology as well.

Fable demonstrated that most current fixtures saturate the baseline. A clean sandbox does not solve that methodological problem.

Ensure the pipeline rejects unsuitable fixtures before treatment expenditure and accurately distinguishes invalid, saturated, inconclusive and informative experiments.

## 9. Orchestration authority

You may delegate to available subagents at your discretion.

Select appropriate models, effort and concurrency according to the current agent playbook.

You are responsible for architectural coherence, integration and final verification.

Suggested parallel workstreams:

- Benchmark launcher architecture and implementation.
- B5 isolation and adversarial qualification.
- Skill Heaven identity and restriction repairs.
- Arbor pipeline integration and harness defect repairs.
- Rubric and payload contract development.
- Independent review and acceptance testing.

Use non-overlapping ownership and isolated worktrees as appropriate.

Preflight actual model routes, permissions and tools. Do not silently substitute unavailable resources.

Autonomously make routine implementation decisions within this mission.

Preserve founder approval boundaries for unresolved decisions, protected merges, production publication and research adoption.

## 10. Qualification, not another benchmark campaign

Do not rerun Fable's 548 trials.

Do not launch a broad candidate matrix.

Do not attempt to fill Heaven or Hell stamps during this continuation.

Run only the minimum meaningful experiments necessary to qualify the infrastructure.

Demonstrate:

1. A clean, doorless placebo session.
2. A clean treatment session with exactly the intended skill admitted.
3. Isolation between independently launched arms.
4. Reproducible launch receipts.
5. Detection and refusal of deliberate contamination.
6. A Herdr-orchestrated benchmark invocation.
7. An end-to-end Arbor pipeline run producing a valid research receipt.
8. Safe failure when required configuration or isolation cannot be established.

Independently verify these results.

This is infrastructure qualification, not sufficient empirical evidence for a stamp.

Once the infrastructure is ready, stop expanding the experimental workload.

## 11. Founder handoff

Return a concise but substantive foundation-readiness artifact.

Include:

- Updated founder decision ledger.
- Canonical ratification proposal or recorded decision.
- Claude Zero Bench installation and exact invocation examples.
- Architecture and ownership map.
- B5 qualification results and remaining limitations.
- Herdr integration demonstration.
- Skill Heaven identity and restriction repair status.
- Arbor pipeline compatibility and repaired defects.
- Revised rubric proposal.
- Result payload contract proposal.
- Independent verification receipts.
- Outstanding decisions and remaining release gates.

Provide a prioritized list of the first formal research experiments we should commission after the foundations are approved.

Explain which experiments are now capable of producing stamp-eligible evidence, and what additional evidence or governance each would require.

Do not claim readiness where a required gate remains unverified.

The desired conclusion is:

"The Arbor research foundations are ready, the canonical benchmark launcher is installed and qualified, the remaining governance decisions are explicit, and future agents can conduct formal research without reconstructing their experimental infrastructure."

If that conclusion cannot yet be supported, identify the exact remaining blockers.

Finish with the canonical handoff:

PR: [Primary and companion PRs]  
Commit: [Exact HEAD SHAs]  
Handoff: [Foundation-readiness artifact]  
Status: READY FOR FOUNDER REVIEW / BLOCKED

Begin from the existing campaign state.

---

## Later founder message in the same session (2026-12-03 20:47 Asia/Manila), verbatim

A side agent noted that Claude Code had updated itself from 2.1.334 (the campaign's version) to
2.1.335 overnight, that the brief asks for a pinned version, that the Skill Heaven clean route rests
on an undocumented setting to be re-checked after each update, and asked whether the launcher
should refuse an unchecked version or whether automatic updates should be turned off for benchmark
runs. The founder's reply, in full:

> dont pin

The lead's reading, recorded so it can be corrected: this replaces the "Pinned Claude Code version"
line of section 4. Claude Zero Bench does not refuse a Claude Code version it has not seen and does
not turn off automatic updates. Instead it records the exact version and binary hash in every
receipt, verifies the effective inventory and isolation on every launch (so a version that breaks
the clean route fails that check rather than passing silently), and experiment analysis compares
arms only within one recorded version or reports the mix.
