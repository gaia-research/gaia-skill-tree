# Lane P1-MOTION — Blender canon candidates (#2463)

Lead: Claude Code `claude-fable-5-2`, High, Herdr tab `nov-blender` (founder ruling 2026-11-27, `P1-MOTION.update-1.md`).
Branch `design/nov26-motion` → `dev/november-2026-cosmetics`. Worktree `~/nov-wt/motion`.
Times are Philippine time (the machine's `PST`, UTC+8) unless marked UTC, and are taken from commit timestamps. *Correction: earlier versions of this file carried estimated times up to an hour ahead of the clock; they are replaced here.*

## In plain words

The Arbor view of the website is meant to show a 3D tree one day instead of a flat picture. That tree is modelled once in Blender. **Skills are not drawn in Blender.** The Blender file only marks empty spots where a skill can sit, grouped by layer (the five depth planes of the A1 scene). Each time the site loads, it decides which skill goes on which spot from Arbor's own live data, in Arbor's own order, never alphabetically. So adding or removing a skill never means going back to Blender. A skill Arbor has not placed yet sits on no spot and is counted as "not yet placed". If a layer has more skills than spots, the extras sit behind a "+N" marker.

This lane delivers three things, all as candidates for the founder to judge:

1. The written rules for handing a Blender tree to the website (`founder/website-design/BLENDER-CANON.md`).
2. A checker that refuses a Blender export that breaks those rules (`scripts/motion/check_scene_anchors.py`), with tests.
3. Once the A1 source files arrive: the Arbor tree exported for the web with its spots marked, its measured size, two posters and one short clip to look at.

Nothing here appears on the live site. Putting it there is the web lane's work, after the founder accepts it.

## Status

**2026-11-27 18:10 (10:10 UTC): deliverables 1 and 2 are READY FOR REVIEW by the Lead, on the lead's own judgment (Terra failed round 1, every finding is fixed, and both re-checks hung with no verdict). Deliverables 3 to 5 are BLOCKED on the A1 source files.**

| Field | Value |
|---|---|
| PR | [#2540](https://github.com/gaia-research/gaia-skill-tree/pull/2540), draft, base `dev/november-2026-cosmetics` |
| HEAD SHA | see Receipts for the SHA each check ran against |
| Verification receipt | see Receipts |
| Terra receipt | round 1 at `219d1c91a`: **FAIL**, 4 critical, 8 major, 1 minor; all fixed. Re-check 1 (at `901807d4a`) hung and was killed by the Lead; re-check 2 (at `09191eca0`, 10 minute cap) hung and was killed at 600 s. **No independent PASS exists for the contract and validator.** Round 4 (package data and test, capped, returned) at `c7549530e`: FAIL, 1 major, 1 minor; the major was a wording gap not a data defect, both closed at `1e793eb52` (ledger T4-F1, T4-F2), not re-sent. Visual work is not Terra's (FR-4). |
| State | Deliverables 1 and 2 and the measurement tool: `READY FOR REVIEW` (lead-judged, no independent PASS). Deliverable 3 (Arbor export, anchors, measurement) and the stills of deliverables 4 and 5: produced, lead visual stamp given, code not yet Terra-reviewed. Orbit clip: produced after the checkpoint, lead visual stamp given. Sources arrived 2026-11-27 about 20:49; all three hashes match `gaia-research` PR 338. |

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
- **Real Arbor projection today** (counted 2026-11-27): behavioural profiles for 44 subjects from 13 contributors, 45 pinned subjects, 3 declared edges with `pairsEvaluated: 0` (`registry/arbor/`). By doctrine every canonical skill is an Arbor subject (`registry/arbor/README.md`); the total has not been counted by this lane (the named-skill retrieval index holds 483 documents). Anchor counts are unmeasured; if the population bound to the scene exceeds its capacity, the overflow rule applies. *Correction: the first version of this plan said "13 behavioural profiles". That was the lead's miscount (13 is the number of contributor folders). Worker A caught the mismatch against `EXPERIENCE-MANIFESTS.md`.*
- **Tools:** Blender 5.2.2 LTS answers on `127.0.0.1:9876` (read-only query returned in under a second; glTF exporter and ffmpeg present; idle RSS 45 MB). The `blender` MCP server's tools did **not** load into this session, so workers drive the same add-on socket with a small client script. `ffmpeg` and `cwebp` are installed. `gltf-transform` and `gltfpack` are not; nothing gets installed unless a measurement calls for compression.

## Deliverables before the Phase II deadline

Everything is a **candidate**. Nothing is wired into the site (P1-WEB owns wiring). The gold stamp is the founder's.

| # | Deliverable | Where it lands | Needs the sources |
|---|---|---|---|
| 1 | **Art-to-web contract** for #2463: authority split; versioned handoff package layout; unit, axis and camera conventions; attachment domains, anchor IDs, capacity, bounded overflow and growth for new skills; edge-routing rules (edges come only from graph data, support geometry is marked non-semantic, Arbor may carry cycles); LOD ladder, phone and no-WebGL fallback; how budgets are measured; the gold-frame receipt format. Tree-generic rules are kept apart from Arbor-specific ones. | `founder/website-design/BLENDER-CANON.md`, next to `EXPLORER-3D.md` and `EXPERIENCE-MANIFESTS.md`, which both leave #2463 open | no (measured numbers are filled in after 3) |
| 2 | **Anchor file format and validator**: a v0 JSON Schema for the anchors file, a validator, and tests. It checks unique and stable IDs, declared domains, capacity against the live Arbor projection, and that the art package carries no edge or rank data. | `scripts/motion/` (schema, validator) and `tests/`. The schema stays out of `docs/` so an unratified format is not published by the site. | no |
| 3 | **Arbor web-export candidate**: the A1 scene opened in 5.2.2 and saved as a new file (the 4.3.2 master is never overwritten); exported GLB with anchor empties; `anchors.json` read from the scene's terminals and pads per depth plane; a measurement report (bytes raw, gzip and brotli; vertices, triangles, meshes, materials, textures). Compression is decided from the measurement and recorded either way. | `docs/assets/canon/arbor/` (declared derivative folder) | **yes** |
| 4 | **Review media** so the founder can judge without a runtime: a parity check against the A1 Hell plate for geometry (measured, recorded in the visual stamp; no poster shipped, see FR-5), an anchor-overlay poster, and one 20° orbit clip showing the depth planes. WebP posters, WebM under 2 MB. | same folder | **yes** |
| 5 | **Arbor states** on the same geometry (no second mesh): **Heaven** as the default (new materials from the contract's palette table), then **Hell** (the A1 Hell look, kept). The green A1 standard look is retired by founder ruling and is not exported or rendered as a candidate. Ultra if time allows, after 3 and 4 are done and reviewed. | same folder | **yes** |
| 6 | Independent Terra review of each deliverable, this handoff kept current, PR ready and unmerged. | PR | n/a |

Order: 1 and 2 start now, in parallel, on two workers. 3 then 4 then 5 run one at a time once the sources arrive, because only one worker may hold Blender.

## Follow-ups (not produced in this lane)

- **Yggdrasil Blender reference world** and its anchors. No source exists. The contract covers Yggdrasil's rules; the scene is new production.
- **Three.js runtime proof and parity review on a real GPU.** Endgame §4 makes this a separate acceptance step, and wiring belongs to P1-WEB. If RAM allows, a local headless load smoke is attempted as a measurement only and reported as such.
- **Separate 3D art repository.** Endgame §4 prefers it and does not create it. This lane proposes the package layout the repo would hold; it does not create the repo.
- **Generalised generative grammar** (a reusable trunk and branch generator). This lane documents the grammar the A1 scene actually uses.
- **Ultra state**, if time runs out after Heaven and Hell, and any texture pipeline (KTX2). A1 is believed to be texture-free; the measurement confirms it.
- **Gold stamp and immutable gold frame.** Founder-owned. This lane supplies the receipt format and a candidate frame.

## Render and RAM budget

Measured at the start (16:55): 8 GB RAM, about 57% free by `memory_pressure`; disk **2.0 GiB free (99% used)**. Disk is the tighter limit.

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
| Worker A | Claude `sonnet` (in-harness subagent) | medium | deliverable 1, contract draft from the lead's decisions | draft in one pass, then two resumed passes for the round 1 findings and the ordering ruling (about 143k tokens in total). Lead corrected three points in the draft (ledger L1 to L3). Commits `f13e08718`, `901807d4a`, `09191eca0` |
| Worker B | Claude `sonnet` (in-harness subagent) | medium | deliverable 2, schema, validator, tests | first pass, then four resumed passes: GLB hardening (L4), round 1 findings, the ordering ruling, rule 15 name order (L5). About 160k tokens in total. Commits `d6c78f86b`, `219d1c91a`, `901807d4a`, `09191eca0`, `52bba952a` |
| Reviewer | Pi `reviewer`, `pi --model openai-codex/gpt-6.1-terra --thinking high --no-session` | high | independent review | round 1: FAIL with 13 findings at `219d1c91a`, exit 0. Re-check 1 and capped re-check 2: hung, no output. Preflight (about 17:00) answered, exit 0. The reply named itself a different model; the founder confirmed on 2026-11-27 that the reviewer was Terra throughout, so that self-report was wrong and the earlier flag is withdrawn |

## Decision ledger

Founder ruling 2026-11-27, ~17:35 as the Lead's message gives it (relayed by the Lead mid-session, recorded in `CAMPAIGN.md`): after a Terra review the lane lead decides per finding whether to fix, fix and re-review, or accept with tolerance. No open-ended Terra loops. A critical correctness or canon/safety finding is fixed or escalated to the Lead, never silently tolerated. This replaces the brief's "never self-accept" line.

| # | Source | Finding | Decision | Reason |
|---|---|---|---|---|
| L1 | Lead review of Worker A's draft | Live Arbor count wrong ("13 profiles"), inherited from the lead's own spec | fixed | Real counts are 44 profiled subjects, 45 pins, 3 edges; corrected in the contract, the spec and this plan |
| L2 | Lead review of Worker A's draft | Decision D7 sent reduced motion to the poster, which disagrees with `MOTION-AND-ACCESS.md` §2 (still frame, repaint on input) | fixed | The existing document governs; reduced motion now keeps the rung |
| L4 | Lead review of Worker B's validator | An anchor node stored as a `matrix` was read as sitting at the origin; a duplicated node name resolved silently to its first occurrence | fixed | Both could let a wrong GLB pass or fail misleadingly. Now rule 10 failures with tests (`219d1c91a`) |
| T1-F1 | Terra round 1, critical | Contract asserted the scene "will hold fewer anchors" than subjects while anchor counts are unmeasured, and called the 483-document named-skill index a subject count | fix, re-check | The lead's own wording. A false certainty in a contract is a truthfulness defect |
| T1-F2 | Terra round 1, critical | GLB check stopped after the JSON chunk: a truncated BIN chunk passed; asset version and scene membership unchecked | fix, re-check | A malformed GLB must not pass a check the contract leans on |
| T1-F3 | Terra round 1, critical | `NaN` translation passed the position comparison | fix, re-check | Strict JSON parsing and finite-number guards |
| T1-F4 | Terra round 1, critical | Append-only check let an anchor move by 0.0000005 inside one version | fix, re-check | The lead's spec had set a 1e-6 tolerance; that contradicts "never moved". Numbers are now canonical at six decimals and compared exactly |
| T1-F5 | Terra round 1, major | `source.glb` hash and byte length were optional | fix | Both are now required and always compared with `--glb` |
| T1-F6 | Terra round 1, major | Appending an anchor without raising `revision` passed | fix | The versioning rule is now enforced |
| T1-F7 | Terra round 1, major | Malformed GLB JSON (`translation: "bad"`) raised `TypeError` | fix | Type guards; malformed input is a reported failure |
| T1-F8 | Terra round 1, major | Contract claimed graph data "cannot enter through the art side"; the validator only checks keys in the anchors file | fix | Claim narrowed; GLB `extras` now scanned; whole-package inspection becomes an explicit acceptance step |
| T1-F9 | Terra round 1, major | Camera scale or field of view not required by the schema | fix | Schema now ties `orthoScale` or `fovDegrees` to the projection |
| T1-F10 | Terra round 1, major | The "+N" overflow marker sat on an anchor that also carried a node | fix (design change), re-check | Each domain now reserves one `overflow` anchor that never carries a node; capacity counts slotted anchors only |
| T1-F11 | Terra round 1, major | Contract's validator paragraph overstated the guarantees | fix | Rewritten as the exact rule list after the code changes |
| T1-F12 | Terra round 1, major | Generative grammar and compressed-asset strategy from #2463 neither specified nor named as follow-ups | fix | Contract gains a named follow-ups section; the plan already listed the grammar |
| T1-F13 | Terra round 1, minor | Helper parameter named `tmp_path` in the tests | fix | Trivial rename |
| T1-N1 | Terra round 1, not checked | "No Yggdrasil Blender source exists" cannot be proven from this checkout | fix | Reworded to what the lane knows: none in this repository or in gaia-research PR 338 |
| T2-HUNG | Terra scoped re-check at `901807d4a` | The run produced no output and sat at 0% CPU waiting on the provider; the Lead killed it | re-run once with a hard 10 minute cap, on the tree that also carries the founder ordering ruling; if it hangs again the lead judges alone and says so here | Lead instruction of 2026-11-27; Terra is not a blocker loop |
| FR-1 | Founder ruling 2026-11-27 ~18:10 (verbatim in `CAMPAIGN.md`): "alphabetical is not the way to go for arbor, there is a more organic way of ordering skills ... skill tree updates skills all the time" | The lead's decision D4 paired skills with slots by sorted skill ID, and offered a pin file | fix, then include in the capped re-check | D4 and the pin idea are withdrawn. The package ships domains, capacity, slot order and growth rules only; the runtime binds live skills from the Arbor projection's own order; a skill with no published placement is unplaced, never ordered by ID, name or file order. The validator gains `--placement` with a test that one unchanged package validates while skills are added, removed and moved, and a guard that fails an alphabetical Arbor placement |
| FR-2 | Same ruling | The contract asked the founder which population the scene draws | closed | Answered: whatever the live Arbor projection holds, within capacity plus overflow. Question removed |
| T3-HUNG | Capped Terra re-check at `09191eca0` (10 minute cap, final-message instruction in the prompt) | Hung again: killed at 600 s with no output | **lead judges alone**, as the Lead instructed for a second hang | No independent verdict exists for the round 1 fixes or the ordering-ruling edits. The lead re-ran the reviewer's six bypass probes (F2 to F7) and wrote overflow and placement probes of its own; every bypass is now caught (Receipts). This is the lead's own check, not an independent one, and is labelled so |
| FR-3 | Founder palette ruling, 2026-11-27 evening (verbatim in CAMPAIGN.md; values in the campaign's `ARBOR-PALETTE.update.md`) | Arbor's green standard look is wrong; Arbor uses Heaven, Hell and Ultra | applied | Contract section 9 gains "Palette and states": Heaven is the default, green is retired, one anchors file for all states, linear values for Blender materials. Deliverable 5 becomes Heaven then Hell (Ultra if time). Open question 2 reworded. Loaded the `impeccable` skill as instructed; the change is contract text only, so no page or token file is touched here (P1-WEB owns the tokens). The parity poster (deliverable 4) now compares against the A1 Hell plate, since the green plate is no longer a valid reference. |
| FR-3a | Hell surface hue conflict in the reference (`DESIGN.md` rose against `system.css` amber) | Two sources disagree | **flagged, not resolved** | Followed the Lead's instruction: `system.css` amber for the surface hue, inverted-spectrum rule for the band. Recorded in the contract. Founder may overrule. |
| FR-3b | Same ruling | The Hell band hues (rust, umber, olive, amber, teal) have no values in the reference; the palette values were read by the Lead, not by this lane | open | No value invented. To be read from the A1 Hell materials once the source file arrives. |
| FR-4 | Founder ruling, 2026-11-27 evening: visual work is approved by the Claude lead's own eyes, not Terra | Terra reviews code only | applied | See "Visual stamp". No image is sent to Terra. |
| L6 | Arbor export design (lead) | Which points are anchors, and where overflow sits | decided as candidate | Branch-end rings and secondary-trace pads on the five depth planes are anchors (76 slots). The trunk crown ring is support geometry, not a slot: no domain kind fits a one-slot trunk group. Overflow anchors sit inside the top-right bracket corner at each plane's depth; A1 authored no such point, so this is a lead-chosen position the founder may move before a gold stamp. |
| L7 | Hell state against the band rule | A1 Hell uses hand-chosen red and grey; the palette rule says inverted spectrum, no red by hand | **flagged to founder, not changed** | The ruling says the Hell plate is correct, so it is kept exactly (parity measured). The contract records the tension. Closes FR-3b: the Hell values are the A1 script's, not invented. |
| L8 | One GLB or three | Open question 2 is still the founder's | candidate choice | One GLB in the Heaven state carrying the Hell-only meshes as `state-hell.*` nodes; other states are applied by material role at runtime (table in the contract). Smallest package, one anchors file. |
| L9 | Who rendered | Update 1 says workers implement | deviation, recorded | Worker C (Sonnet, medium) built the scene, anchors, export and the 400 x 300 renders. The lead ran the 800 and 1600 renders and assembled the posters directly: three short calls on the one Blender instance, and the ruling needs the lead looking at each frame anyway. |
| T4-F1 | Terra round 4 (capped, returned), FAIL at `c7549530e`, major: slot order does not rise with distance from x = 0 | Checked by the lead | **not a data defect; wording fixed** | The order is distance from the meandering trunk spine at the anchor's height; recomputed that way there are no reversals on any plane. The contract did not say so, which is the real gap: it now defines the measure, and a test asserts it. No anchor changed. |
| T4-F2 | Same review, minor: the package test was thin | Accepted | fixed | Tests added for per-plane capacities, trunk-outward order and no `extras` in the GLB. Not sent back to Terra: both fixes are small and the lead verified them (5 tests pass). |
| FR-5 | Founder, 2026-11-27 about 21:10, after seeing the Hell poster: "Update what is not consistent with Hell's concept." | The A1 Hell colours contradict the Hell band rule | **fixed; supersedes L7 and the "Hell plate is correct as is" reading** | Hell is now Heaven under a full RGB inversion, role by role; no red is chosen by hand (the rust is inverted cyan). The lead read `gaia-skill-heaven@39b6489` `DESIGN.md` and `system.css` directly for this. A1 Hell geometry kept. The parity poster is removed from the package because the A1 Hell plate is no longer the colour reference; the geometry parity numbers stay in the visual stamp. The GLB and anchors are unchanged (the GLB carries Heaven materials only). Deliverable 4's "parity poster" is therefore not shipped. |
| LV-1 | Campaign Lead visual stamp on `ddb10311d`: Heaven, Hell and overlay approved (overflow position included); Ultra REVISE, one pass | Gold must be the light source; red must be an edge of the light | fixed | Ultra rebuilt as a gold light falloff plus one red hairline (contract section 9). The hairline reuses the existing filament mesh so the GLB and anchors file are unchanged; the mesh name `state-hell.filament` is now a misnomer and is left for the next export. Visual only, so not sent to Terra. |
| FR-6 | Founder, 2026-11-27 about 21:05 and 21:12 | Renders not approved: right colours, wrong look ("just a rainbow tree"); wants the Skill Heaven prismatic identity with an aura, captured not copied; and one unified look with the Atlas lane, coordinated through the campaign Lead at a sensible time | **look rebuilt (third revision); coordination pending** | Supersedes LV-1 and the earlier stamps. The identity is written as six points in contract section 9. The GLB was re-exported (branches, rings and centres are now bone) and the anchors file re-issued with the new hash; no anchor moved (`--previous` passes). The glow is a compositing step, not GLB data, and is unproven in a browser. The lead will brief the campaign Lead and `nov-atlas` once the founder has seen this revision, so the Atlas lane is not pointed at a look that is then rejected. |
| LV-2 | Campaign Lead visual stamp on `3b0f1461b` | Hell halos read as smudge; fringe too subtle; recipe needed in the contract | fixed | Hell recipe has no halo and almost no bloom; Heaven plane halos strengthened; the bloom recipe table is in contract section 9 for `nov-atlas`. Recomposited from the existing passes; GLB and anchors untouched. |
| L5 | Lead probe after the ordering ruling | Rule 15 caught a placement sorted by full skill ID but let one sorted by skill name (after the `/`) pass | fixed | The ruling says alphabetical, not only ID order. Rule 15 now checks ID and name, as bytes and case-insensitively |
| L3 | Lead review of Worker A's draft | Status header said the contract moves no asset into `docs/assets/`, while this PR plans derivatives there | fixed | Reworded to "wires no asset into a page" |

## Visual stamp

Lead (Claude Fable 5.2), 2026-11-27 about 21:00, looking at the actual files with the Read tool. World: Arbor. All frames from the reference camera (orthographic, 9 degrees yaw).

| Looked at | Width | Verdict | Changed after looking |
|---|---|---|---|
| `heaven-400.png`, `heaven-800.png` (scratch), then `docs/assets/canon/arbor/arbor-heaven-1600x1200.webp` | 400, 800, 1600 | **approved as candidate.** The trunk reads as split light, eight thin rules in spectrum order on charcoal; violet branches and cyan rings carry the silhouette; nothing is a gradient fill. Weak point: the blue roots are the heaviest mass in the frame and the faint secondary traces sit close to the ground value at small sizes. | nothing |
| First Hell render in the A1 colours, beside the A1 Hell plate, plus a per-pixel difference image (scratch; not shipped) | 1600 | **geometry matches A1**: difference confined to line edges (mean 1.1 to 1.8 of 255 per channel; 0.59% of pixels differ by more than 24). Colours later rejected, see next row. | the founder directed a recolour |
| `hell2-800.png` (scratch), then `docs/assets/canon/arbor/arbor-hell-1600x1200.webp`, recoloured as Heaven inverted | 800, 1600 | **approved as candidate.** Olive branches, umber roots and companions, rust rings and filament, teal and green trunk rules, ink shards on paper: it reads as the same tree printed in the inverted spectrum, warm without any hand-picked red. | after the 800 look, the ground went from a cool grey-green centre (the literal inversion of the Heaven panel) to flat paper, because the grey haze looked dirty against the warm paper |
| `arbor-ultra-1600x1200.webp`, first version (gold rings, two red outer trunk traces) | 1600 | approved as candidate by the lane lead, marked weakest; **the campaign Lead's stamp said REVISE**: it read as Heaven with yellow dots, and the red strokes read as error marks. | revised, next row |
| `ultra2-800.png`, `ultra3-800.png` (scratch), then `docs/assets/canon/arbor/arbor-ultra-1600x1200.webp` at the revision | 800, 800, 1600 | **approved as candidate.** Gold now reads as the light source: the trunk's centre pair is a gold core from root to crown, the primary branches leave the trunk gold and return to violet towards their tips, terminals are gold, and a single red hairline rides the core's edge for its full height, so red reads as the edge of the light. Weak points: the outer trunk rules go pastel under the light, and the mid-branch blend passes through a tan between gold and violet. | pass 1 lit the whole trunk equally and it went flat gold; pass 2 halved it and the trunk washed out to beige; the final pass makes only the centre pair the gold core and lights the outer rules lightly so the prism stays. Branch falloff shortened so violet returns sooner. Two red trunk strokes replaced by the one hairline. |
| `arbor-anchors-overlay-1600x1200.webp` | 1600 | **approved as a review aid.** Every marker sits on its ring or pad; the five overflow squares stack in the top-right bracket. A few labels overlap where pads cluster. | nothing |
| `arbor-heaven-orbit-640x480.webm` (147,535 bytes, 72 frames, 24 fps, yaw 9 to 29 degrees and back), judged from frames 0, 18 and 36 side by side | 640 | **approved as candidate.** The five depth planes separate clearly as the camera turns and the trunk stays legible. The lead looked at three stills, not the moving clip. | nothing |

**Founder verdict on all of the above, 2026-11-27 about 21:05: not approved.** "The colors are correct, but it doesn't show the prismatic look of Skill Heaven ... it should have some sort of aura or smoke, especially on the Ultra ... rather than just a rainbow tree." The rows above are superseded by the rows below.

| Looked at | Width | Verdict | Changed after looking |
|---|---|---|---|
| Skill Heaven reference: the site's own atmosphere captures (`docs/lucy/atmosphere/evidence/02-atmosphere-only.jpg`, `08-transition-1` and `08-transition-3`, at `39b6489`) and `DESIGN.md`. A headless capture of the live front page only reached its loading gate, so the repository's captures are what the lead studied. | 1600 | Reference, not a deliverable. Read as: near-black ground, white light as the subject, colour only as split light, a soft bloom in the state hue, Hell as the inverted frame, Ultra as gold light with a red leading edge. | n/a |
| Second attempt (scratch `t-heaven.png`, `v-ultra.png`, `v-hell.png`): corona ring, glass shards, light shafts, gold crown blades and interference rings behind the tree | 800, 1000 | Lead thought it close to the register. **Founder, about 21:12: rejected as a copy** ("I did not mean the glass shards in the literal sense ... Only capture the identity, do not copy it."). Never committed. | every borrowed prop removed |
| Third revision: `docs/assets/canon/arbor/arbor-heaven-1600x1200.webp` | 1000 (scaled from 1600) | **approved as candidate by the lead; awaiting the founder.** White-light branches with a tight glow on a cool bloom; the trunk carries the spectrum as eight rules; each depth plane fringes into its own hue (rose and mint are visible on the left-hand branches, blue and cyan to the right). It reads as light through a prism, and nothing in it is Skill Heaven's own imagery. Weak point: the per-plane fringe is subtle at poster scale. | n/a |
| `arbor-ultra-1600x1200.webp` | 1000 | **approved as candidate by the lead; awaiting the founder.** A tall gold aura, gold-white branches, gold terminals, the trunk core gold with a red edge on its leading side. Roots and companions stay cool blue, which keeps it Heaven underneath. | n/a |
| `arbor-hell-1600x1200.webp` | 1000 | **approved as candidate by the lead; awaiting the founder.** The Heaven frame inverted: ink branches on paper, rust rings and filament, olive and umber rules, a faint second print out of register, ink shards from A1. Halos kept tight (no smoke). | n/a |
| `arbor-heaven-orbit-640x480.webm` (86,707 bytes, 48 frames, 24 fps), judged from frames 0, 12 and 24 side by side | 640 | **approved as candidate** after one fix. | first render: the bloom stayed at a fixed point in space and slid away from the trunk as the camera turned; it now follows the camera |
| `arbor-anchors-overlay-1600x1200.webp`, regenerated on the new Heaven frame | not re-inspected | same marker positions as before (anchors unchanged, validator `--previous` passes) | n/a |

**Campaign Lead stamp on `3b0f1461b`:** Heaven approved, Ultra approved, Hell one change (halos on paper read as smudge), fringe to be pushed moderately. Lane lead's follow-up look, about 21:40:

| Looked at | Width | Verdict | Changed after looking |
|---|---|---|---|
| `arbor-hell-1600x1200.webp`, recomposited | 1000 (scaled from 1600) | **approved as candidate.** Crisp ink lines on clean paper; the second print is sharp and reads as a registration slip; shards untouched. No haze left. | halos and bloom removed from the Hell recipe |
| `arbor-heaven-1600x1200.webp`, recomposited | 1000 | **approved as candidate.** The per-plane fringe now reads without hunting for it: rose, mint, cyan and violet edges on the white branches, still light rather than paint. | plane halo strength 1.25 to 1.9, plus a nearer band of the same hue |
| `arbor-ultra-1600x1200.webp` | n/a | unchanged, byte-identical to the approved frame | nothing |
| `arbor-heaven-orbit-640x480.webm` (83,503 bytes), re-rendered with the stronger fringe | not re-inspected | same camera path and bloom fix as the inspected clip; only the halo strength changed | n/a |

The founder has not yet given a verdict on the third revision.

The green A1 standard plate was not rendered or exported. The founder's preview is the final stamp.

## Receipts

Appended per milestone: commands, exit codes, who checked what, Terra verdict.

### Deliverables 1 and 2, at `219d1c91a` (2026-11-27 17:04)

| Check | Command | Result | Run by |
|---|---|---|---|
| Validator tests | `python -m pytest tests/test_scene_anchors.py -q` | exit 0, `51 passed` | Worker B, then the lead again before the commit |
| Lint gate | `python scripts/check_ruff.py --base origin/dev/november-2026-cosmetics` | exit 0, `PASSED: Ruff multi-tier gate passed`, 0 baseline additions | Worker B; the lead ran it at `d6c78f86b` |
| Schema is valid 2020-12 | `jsonschema.Draft202012Validator.check_schema` | passed | Worker B |
| Contract links, banned word, hex values | lead's link loop and greps on `BLENDER-CANON.md` | 0 broken links, no match | lead |
| Validator against a real export | not run | no real GLB or anchors file exists yet (sources blocked) | n/a |

Terra round 1 ran against this SHA and failed it (13 findings, Decision ledger rows T1-F1 to T1-N1). Re-check plan: after the fixes land, one scoped Terra re-check of the four critical findings and the overflow design change. No further rounds unless that re-check finds a critical defect.

### Round 1 fixes and the ordering ruling (2026-11-27 18:10)

| Check | Command | Result | Run by |
|---|---|---|---|
| Validator tests | `PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_scene_anchors.py -q -p no:cacheprovider` | exit 0, `142 passed` | Worker B, then the lead |
| Lint gate | `python scripts/check_ruff.py --base origin/dev/november-2026-cosmetics` | `PASSED: Ruff multi-tier gate passed` | Worker B, then the lead |
| Reviewer's six bypass probes (F2 truncated BIN chunk, F3 `NaN` translation, F4 0.0000005 move, F5 absent hash and bytes, F6 append without a revision bump, F7 `translation: "bad"`) | in-memory Python against the test fixtures | all six now return a rule failure; none raises | the lead, at `09191eca0` |
| Overflow design probes (slot on an overflow anchor; zero or two overflow anchors; `overflowAnchor` naming a slotted or foreign anchor; capacity counting the overflow anchor) | in-memory Python | all six caught (rules 1, 5, 6) | the lead |
| Ordering-ruling probes (ID-sorted five, ascending and descending; name-sorted five; an unsorted five; placements with skills added, removed, all unplaced; package unchanged afterwards) | in-memory Python | sorted lists fail rule 15; the rest pass; the package is byte-identical before and after | the lead |
| GLB measurement tool (`scripts/motion/measure_glb.py`, prepared for deliverable 3) | `PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_measure_glb.py tests/test_scene_anchors.py -q -p no:cacheprovider` | exit 0, `162 passed`; lint gate passed. Synthetic GLBs only | Worker B, then the lead |
| Contract examples against the validator | `checkDocument` on the anchors example, `checkPlacement` on the placement example | both return no failures | the lead |
| Contract links, banned word, hex values | lead's link loop and greps | 0 broken links, no match | the lead |
| Independent re-check | two Terra runs | both hung; no verdict | n/a |

Not run: the full test suite and `build_docs.py --check` (RAM; CI runs them on the PR). The review contract and Terra's raw output are kept outside git in `~/gaia-archive/november-closeout-2026-11/reviews/P1-MOTION/`.
