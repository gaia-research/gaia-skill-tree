# Lane P1-MOTION — Blender canon candidates (#2463)

Lead: Claude Code `claude-fable-5-2`, High, Herdr tab `nov-blender` (founder ruling 2026-11-27, `P1-MOTION.update-1.md`).
Branch `design/nov26-motion` → `dev/november-2026-cosmetics`. Worktree `~/nov-wt/motion`.
Times are Philippine time (the machine's `PST`, UTC+8) unless marked UTC.

## Status

**PLAN WRITTEN, 2026-11-27 17:00 (09:00 UTC). Export work BLOCKED on one founder action; contract work continues.**

| Field | Value |
|---|---|
| PR | [#2540](https://github.com/gaia-research/gaia-skill-tree/pull/2540), draft, base `dev/november-2026-cosmetics` |
| HEAD SHA | plan `5da4c5aba`; later milestones under Receipts |
| Verification receipt | none yet (nothing to verify) |
| Terra receipt | none yet |
| State | `BLOCKED: drive sources` for deliverables 3 to 5. Deliverables 1 and 2 are in progress. |

**The blocker, precisely.** The A1 Blender sources exist only in the founder's Drive archive (gaia-research PR #338, "Editable sources"). No copy is on this machine (searched Spotlight and the worktrees, archive, Documents and Downloads for `*.blend`, `*.glb`, `*.gltf`: none). `rclone lsd Gdrive:` still fails with `invalid_grant` at 16:55. Per update 1, I do not work around it. Either of these unblocks the lane:

1. the founder runs `rclone config reconnect Gdrive:`, or
2. the founder drops these four files (under 1 MB together) into `~/gaia-archive/november-closeout-2026-11/motion/sources/`.

| File | Bytes | SHA-256 (from #338) |
|---|---:|---|
| `arbor-reference.blend` | 163,996 | `83a6d7d913a372681bccf0c4de6cc251fc3f672d3ed8ad04eb9bfeb9bc26bd14` |
| `arbor-reference-hell.blend` | 164,484 | `665091a831fde56f010fde7475661e80226eb3d6208e708f81be9eabe07a172f` |
| `arbor-traces.glb` | 247,616 | `df00ea10f566135daf9e6b9b01ce0b5c20c32ae7c9bb308b1fa898b8106d1bc6` |
| A1 "Scene source" (the authoring script linked in #338's production record) | not stated | not stated in #338; I record it on receipt |

I verify each hash against #338 before opening anything. `hall-stage.blend` (A2) is not a Tree world and is not needed.

## What exists, and what that limits

- **Only Arbor has a Blender source.** A1 was authored in Blender 4.3.2: an eight-trace trunk, five depth-plane collections, terminal pads, angled ground traces; one geometry with a Hell material variant plus Hell-only filament, rings and shards; a GLB of the default trace geometry.
- **Yggdrasil has no Blender source.** The brief scopes this lane to "the web export and the graph-anchor contract, built from those sources". Authoring a Yggdrasil world would be new production, so it is a follow-up.
- **Real Arbor projection today** (counted 2026-11-27): behavioural profiles for 44 subjects from 13 contributors, 45 pinned subjects, 3 declared edges with `pairsEvaluated: 0` (`registry/arbor/`). By doctrine every canonical skill is an Arbor subject (`registry/arbor/README.md`); the retrieval index lists 483. The scene will have fewer anchors than subjects, so the overflow rule carries real weight. *Correction: the first version of this plan said "13 behavioural profiles". That was the lead's miscount (13 is the number of contributor folders). Worker A caught the mismatch against `EXPERIENCE-MANIFESTS.md`.*
- **Tools:** Blender 5.2.2 LTS answers on `127.0.0.1:9876` (read-only query returned in under a second; glTF exporter and ffmpeg present; idle RSS 45 MB). The `blender` MCP server's tools did **not** load into this session, so workers drive the same add-on socket with a small client script. `ffmpeg` and `cwebp` are installed. `gltf-transform` and `gltfpack` are not; nothing gets installed unless a measurement calls for compression.

## Deliverables before the Phase II deadline

Everything is a **candidate**. Nothing is wired into the site (P1-WEB owns wiring). The gold stamp is the founder's.

| # | Deliverable | Where it lands | Needs the sources |
|---|---|---|---|
| 1 | **Art-to-web contract** for #2463: authority split; versioned handoff package layout; unit, axis and camera conventions; attachment domains, anchor IDs, capacity, bounded overflow and growth for new skills; edge-routing rules (edges come only from graph data, support geometry is marked non-semantic, Arbor may carry cycles); LOD ladder, phone and no-WebGL fallback; how budgets are measured; the gold-frame receipt format. Tree-generic rules are kept apart from Arbor-specific ones. | `founder/website-design/BLENDER-CANON.md`, next to `EXPLORER-3D.md` and `EXPERIENCE-MANIFESTS.md`, which both leave #2463 open | no (measured numbers are filled in after 3) |
| 2 | **Anchor file format and validator**: a v0 JSON Schema for the anchors file, a validator, and tests. It checks unique and stable IDs, declared domains, capacity against the live Arbor projection, and that the art package carries no edge or rank data. | `scripts/motion/` (schema, validator) and `tests/`. The schema stays out of `docs/` so an unratified format is not published by the site. | no |
| 3 | **Arbor web-export candidate**: the A1 scene opened in 5.2.2 and saved as a new file (the 4.3.2 master is never overwritten); exported GLB with anchor empties; `anchors.json` read from the scene's terminals and pads per depth plane; a measurement report (bytes raw, gzip and brotli; vertices, triangles, meshes, materials, textures). Compression is decided from the measurement and recorded either way. | `docs/assets/canon/arbor/` (declared derivative folder) | **yes** |
| 4 | **Review media** so the founder can judge without a runtime: a parity poster (5.2.2 re-render beside the stamped-candidate A1 plate), an anchor-overlay poster, and one 20° orbit clip showing the depth planes. WebP posters, WebM under 2 MB. | same folder | **yes** |
| 5 | **Hell variant** as a material and weather variant of the same geometry (no second mesh), if 3 and 4 are done and reviewed. | same folder | **yes** |
| 6 | Independent Terra review of each deliverable, this handoff kept current, PR ready and unmerged. | PR | n/a |

Order: 1 and 2 start now, in parallel, on two workers. 3 then 4 then 5 run one at a time once the sources arrive, because only one worker may hold Blender.

## Follow-ups (not produced in this lane)

- **Yggdrasil Blender reference world** and its anchors. No source exists. The contract covers Yggdrasil's rules; the scene is new production.
- **Three.js runtime proof and parity review on a real GPU.** Endgame §4 makes this a separate acceptance step, and wiring belongs to P1-WEB. If RAM allows, a local headless load smoke is attempted as a measurement only and reported as such.
- **Separate 3D art repository.** Endgame §4 prefers it and does not create it. This lane proposes the package layout the repo would hold; it does not create the repo.
- **Generalised generative grammar** (a reusable trunk and branch generator). This lane documents the grammar the A1 scene actually uses.
- **Heaven and Ultra weather**, and any texture pipeline (KTX2). A1 is believed to be texture-free; the measurement confirms it.
- **Gold stamp and immutable gold frame.** Founder-owned. This lane supplies the receipt format and a candidate frame.

## Render and RAM budget

Measured at the start: 8 GB RAM, about 57% free by `memory_pressure`; disk **2.0 GiB free (99% used)**. Disk is the tighter limit.

- **One Blender instance** (pid 72492, already open). One scene loaded at a time; the scene is closed back to factory default after each step. EEVEE only (A1's own engine and 24 samples). No Cycles.
- **Render ladder, smallest first:** 400 × 300 smoke frame, then 800 × 600 review posters, then a single 1600 × 1200 frame only if the parity comparison against the A1 plate needs it. The orbit clip is 640 × 480, 24 fps, at most 96 frames (4 s): frames to scratch, encoded once with `ffmpeg` VP9, frames deleted straight after.
- **One heavy process at a time.** No render while another worker runs a test suite or a browser. At most two workers, and only one of them may touch Blender.
- **Stop rules:** Blender RSS above 1.5 GB, system free memory under 15%, or free disk under 1 GiB. Then stop the step, clean scratch, step down a size, and if disk is the cause move masters to Unraid through `unraid-ssh` (scoped identity) with every path and SHA-256 recorded here.
- **Disk caps:** scratch `/tmp/nov-motion/` at most 150 MB and emptied after each step; masters `~/gaia-archive/november-closeout-2026-11/motion/` at most 50 MB. **Git:** derivatives at most 3 MB in total (WebM under 2 MB, each WebP under 180 KB, GLB as measured).
- I checkpoint to the Lead before the orbit clip, the only step that renders more than one frame.

## Seats

Default is Sonnet at medium effort. Anything else is recorded here with its reason.

| Seat | Model | Effort | Task | Outcome |
|---|---|---|---|---|
| Lead | `claude-fable-5-2` | high | plan, briefs, review, integration, handoff | this plan |
| Worker A | Claude `sonnet` (in-harness subagent) | medium | deliverable 1, contract draft from the lead's decisions | dispatched 17:10 |
| Worker B | Claude `sonnet` (in-harness subagent) | medium | deliverable 2, schema, validator, tests | dispatched 17:10 |

## Decision ledger

Founder ruling 2026-11-27 ~17:35 (relayed by the Lead, recorded in `CAMPAIGN.md`): after a Terra review the lane lead decides per finding whether to fix, fix and re-review, or accept with tolerance. No open-ended Terra loops. A critical correctness or canon/safety finding is fixed or escalated to the Lead, never silently tolerated. This replaces the brief's "never self-accept" line.

| # | Source | Finding | Decision | Reason |
|---|---|---|---|---|
| L1 | Lead review of Worker A's draft | Live Arbor count wrong ("13 profiles"), inherited from the lead's own spec | fixed | Real counts are 44 profiled subjects, 45 pins, 3 edges; corrected in the contract, the spec and this plan |
| L2 | Lead review of Worker A's draft | Decision D7 sent reduced motion to the poster, which disagrees with `MOTION-AND-ACCESS.md` §2 (still frame, repaint on input) | fixed | The existing document governs; reduced motion now keeps the rung |
| L3 | Lead review of Worker A's draft | Status header said the contract moves no asset into `docs/assets/`, while this PR plans derivatives there | fixed | Reworded to "wires no asset into a page" |

## Receipts

Appended per milestone: commands, exit codes, who checked what, Terra verdict.
