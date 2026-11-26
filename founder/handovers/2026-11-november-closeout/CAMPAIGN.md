# November 2026 Closeout — campaign record

Umbrella: [#2527](https://github.com/gaia-research/gaia-skill-tree/issues/2527). Proof of work: [`founder/reports/november-closeout-2026-11/`](../../reports/november-closeout-2026-11/README.md).

Lead Orchestrator: Claude Opus 5.5 (High), local, Herdr session `w3F`. Opened 2026-11-26.

**Reporting timezone:** UTC. **Cutoff:** 2026-11-30T23:59:59Z. Everything recorded before the cutoff is **provisional**; the closeout claims full-month coverage only after a post-cutoff reconciliation pass.

This is a monthly closeout, not a new Yggdrasil generation.

## Mission (founder, 2026-11-26)

Three phases, in order:

1. **Website.** Implement the approved 20 Nov redesign as the live site experience.
2. **November Meta.** Whole-corpus 13-dimension appraisal; evidence-backed Meta changes through existing governance only.
3. **Publication.** An independently verified November closeout report and publication-ready deliverables.

Trust outranks throughput.

## Branches

| Branch | Role | Base | Lands in |
|---|---|---|---|
| `dev/november-2026-cosmetics` | Phase I integration | `main` @ `5eafdeb71` | `main` (founder gate) |
| `dev/november-2026-meta` | Phase II integration | `main` after Phase I lands (not yet created) | `main` (founder gate) |

`delete_branch_on_merge` is on: the cosmetics branch disappears on its merge to `main`. Create the meta branch from the post-merge `main` tip.

## Roster (temporary campaign authorization — not a playbook or memory change)

| Seat | Actual model (preflighted 2026-11-26) | Notes |
|---|---|---|
| Lead Orchestrator | Claude Opus 5.5, High | Campaign ownership; founder docs; no implementation |
| Pi lead | `openai-codex/gpt-6.2-sol`, xhigh | Owns Pi lanes; decides scouting, planning, execution and review depth |
| Pi `scout-luna` | `openai/gpt-6-luna:minimal` | Recon |
| Pi `worker-hydrogen` | `antigravity/gemini-4-hydrogen` | Main executor; supports low–xhigh per dispatch |
| Pi `worker-neon` | `antigravity/gemini-4-neon` | Executor |
| Pi `planner-sol-shared` | `openai-codex/gpt-6.2-sol:max` (frontmatter thinking xhigh) | Planning |
| Pi `advisor-astra` | `openai/gpt-6.2-astra:max` | One-round advice |
| Pi `reviewer` | `openai-codex/gpt-6.1-terra:high` | Independent review. **This is Terra**, the verifier the 20 Nov packet names for assets. |
| Agy team | `gemini-pro-orchestrator-neon` or `gemini-4-neon-medium` + `gemini-4-hydrogen-high` | One lane per team at a time |
| Agy solo | `gemini-4-hydrogen-high` | Simple lanes only |

Hydrogen capacity is shared between Pi and Agy. Concurrency ceiling for Phase I: one Pi team, two Agy lanes.

When **both** Pi and Agy are exhausted: stop dispatching, checkpoint here, pause for the founder. No substitution, no Opus implementation.

## Lead rulings (interpretations; founder may veto any)

| ID | Ruling | Why |
|---|---|---|
| LR-1 | **Wiring is authorized by the 26 Nov mission.** The 20 Nov packet deferred the wiring decision to the founder; the mission ("fully implement … not merely another prototype") is that decision. What stays gated: (a) only stamped, unvetoed assets are wired; each unstamped slot uses its handoff fallback; (b) the integration → `main` merge waits for founder acceptance of the preview. | Mission text vs packet README §"No wiring yet". The founder retains the veto at the integration PR. |
| LR-2 | **A1–A5 production is blocked by roster.** The 20 Nov ruling puts images on Sol in **Codex**, "not Pi"; Codex is not in this roster. Pi-hosted image generation would be an unauthorized substitution and would not be `gpt-image-2.6`-attested. | Packet README decision table; mission "no silent substitutions". |
| LR-3 | **R1–R3 Rive is blocked by roster.** Rive is ruled to the local Claude team (Opus medium lead, Sonnet/Opus implementers) with the Rive MCP. Neither that team nor the Rive MCP is in this roster, and Opus must not implement. R3 additionally needs the owner's approval. | `rive-claude-local.md`; mission roster. |
| LR-4 | **Stamp authority unconfirmed.** The packet names "Claude, the cloud design lead" as stamper. This local Lead Orchestrator does not assume that seat without the founder saying so. Moot until any asset is produced. | Packet README §stamp rule. |
| LR-5 | **#2484 docs PR targets `dev/november-2026-cosmetics`**, not `main` as its packet says. Same content, same review; it just travels with the campaign. | Mission branch rule. |
| LR-6 | **Founder review packets are local HTML on localhost**, never claude.ai Artifacts. | Founder rulings 2026-11-06 and 2026-11-08 (user memory) supersede `CLAUDE.md` §Founder review packets. |
| LR-7 | **Phase II read-only work waits** for the Phase I integration, per the mission. Capacity is the binding constraint, so no early baseline census. | Mission §Phase II. |

## Founder rulings (verbatim)

**2026-11-26, in session, answering the Lead's LR-1..LR-4 summary:**

> well this is still design gated, and art is done isn't it? are we still missing any art? the html should be there already... if you meant blender and rive, these will be follow ups. This is still founder gated in one dev pr forthe website phase.

Lead reading, applied:
- **LR-1 confirmed.** The website is built now; the founder gate is the single `dev/november-2026-cosmetics → main` PR.
- **LR-2 superseded.** The art exists: gaia-research PR #338 (head `bbc1f0afabdb7d671f9527c35a854be4df099d26`) carries A1 (`st-redesign-a1-arbor-plate`, `-hell`), A2 (`st-redesign-a2-hall-stage`) and A5 (`st-redesign-a5-keystone-ygg`, `-arbor`). Terra (GPT-6.1 Terra High) passed all five; `-hell` passes only under the copy-clearance composition in `assets/generated/skill-tree-redesign/A1-COPY-CONTRAST.md`. Ledger status is still `candidate` on all five: none is stamped. A3 (optional) and A4 (conditional) were not produced.
- **LR-3 resolved.** Rive (R1–R3) and the Blender canon (#2463) are founder-designated follow-ups, outside this sprint. Their slots ship the approved fallbacks.
- The Lead missed #338 at bootstrap because it searched only this repo. Lesson: an asset handoff that delivers into another repo must be scouted there.

## Lane ledger

Status: `queued` · `dispatched` · `ready-for-review` · `merged` · `blocked` · `waived`.

| Lane | Issue | Owner | Branch → base | Worktree | Status |
|---|---|---|---|---|---|
| C0 campaign record | #2527 | Lead | `docs/november-closeout-campaign` → cosmetics (PR #2529, kept open as the living record) | `~/nov-wt/campaign` | open |
| P1-WEB wiring | #2528 (+#2464, #2481) | Pi team (herdr `nov-pi-web`) | `design/nov26-web-*` (stacked as the Pi lead chooses) → cosmetics | `~/nov-wt/web` | dispatched |
| P1-DOCS design intent | #2484 | Agy team A (herdr `nov-agy-docs`; Neon orchestrator medium + Hydrogen high) | `docs/website-design-intent` → cosmetics | `~/nov-wt/docs` | dispatched |
| P1-SKILL drift | #2485 | Agy solo B (Hydrogen high) | `infra/image-production-skill-sync-2485` → cosmetics | removed | **merged** PR #2530 head `ddc67eaee`, Terra PASS, merge `cc3af2b2d` (issue closes when cosmetics reaches `main`) |
| P1-IMG A1–A5 | #2482 | Codex Sol (delivered 20 Nov) | gaia-research PR #338 | — | delivered, Terra PASS; **stamp pending** (LR-4); A3/A4 not produced |
| P1-RIVE R1–R3 | #2483 | — | — | — | follow-up by founder ruling 2026-11-26 |
| P1-3D Blender canon | #2463 | — | — | — | follow-up by founder ruling 2026-11-26 |
| E-COND conductor | #2194 | Agy team B (herdr `nov-agy-cond`; Neon orchestrator medium + one Hydrogen High) | `infra/gaia-monthly-closeout-2194` → cosmetics | `~/nov-wt/cond` | dispatched |
| P2 Meta | #2261 #2262 #2263 #2276 | Pi team | → meta | — | queued (LR-7) |
| P3 Publication | #2527 | Pi + Lead | → meta | — | queued |

PR #2524 (Steward continuation) is paused and stays in Steward custody: no Phase II lane takes over its execution, Class C decisions or watcher work.

## Handoff contract (every team, every handoff)

PR number and URL · exact HEAD SHA · durable handoff path under this folder · verification receipt · `READY FOR REVIEW` or `BLOCKED`.

Lane handoffs go to `lanes/<lane>.md` in this folder (the team writes them; the Lead reviews).

## Resumption

1. `/gaia-orchestrator`, then read this file top to bottom.
2. `git fetch && git worktree list` and `gh pr list --base dev/november-2026-cosmetics`.
3. `herdr agent list` — live lanes are named `nov-pi-web`, `nov-agy-docs`, `nov-agy-cond`.
4. Reconcile each lane's `lanes/<lane>.md` against its PR head before acting.

## Founder decisions requested

See the "Founder decisions requested" section of [`founder/reports/november-closeout-2026-11/README.md`](../../reports/november-closeout-2026-11/README.md).
