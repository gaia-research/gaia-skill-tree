# Blender Tree Canon: Art-to-Web Handoff Contract

**Status:** CANDIDATE contract for founder review. It is not ratified law.
**Lane:** P1-MOTION, closeout of November 2026.
**Tracking:** [#2463](https://github.com/gaia-research/gaia-skill-tree/issues/2463) (Blender Tree canon, web export and graph-anchor contract), under [#2462](https://github.com/gaia-research/gaia-skill-tree/issues/2462).
**Authorizes:** nothing beyond this text. It does not create the art repository, wire any asset into a page, or stamp any scene as gold.
**Precedence:** [`GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md`](../GAIA_MULTI_TREE_WEB_ENDGAME_2026-11-14.md) section 4 governs. [`ARBOR-DESIGN.md`](../ARBOR-DESIGN.md) owns Arbor visual law. This file owns only the art-to-web handoff: what crosses the boundary, in what shape, and who decides what. Where this file and either of those disagree, they win.

---

## 1. Authority Split

The art package and `gaia-skill-tree` each own a closed list. Nothing is shared.

| Art package owns | `gaia-skill-tree` owns |
|---|---|
| Geometry (the `.blend` source and the exported GLB) | The graph and every index behind it |
| Materials and lighting | The projection: which skill sits on which anchor |
| The reference camera | Every edge, with its stable ID and provenance |
| Anchors: positions, domains, capacities | The browser renderer and the fallback ladder |
| The gold frame and its receipt | URLs, deployment and release |

The art package never contains skill IDs, edges, rank, trust or stamps. The validator in section 4 rejects a listed set of graph keys in the anchors file and, when given the GLB, in every glTF `extras` object. It cannot see graph data encoded in other package files or inside permitted strings (a node name, a path), so a whole-package inspection for graph data is an explicit acceptance step done by a reviewer (section 13).

Endgame section 4 prefers a separate art repository, echoing `favorchurch/watershed-pathways-3d`, for large Blender source, textures, renders and receipts. That repository is **preferred, not created here**. Where it lives is an open question (section 14).

## 2. The Handoff Package

An art package is versioned. One package holds:

- **Source provenance:** the `.blend` file name and its SHA-256. The source file itself stays outside git.
- **GLB:** the runtime geometry, with its SHA-256 and byte length.
- **`anchors.json`:** the anchors file (section 4).
- **Gold frame and receipt:** section 11.
- **Posters:** web derivatives of the gold frame, used by the fallback ladder (section 7).

Masters (the `.blend`, the full-resolution gold frame, any PNG) live outside git. Only web-ready derivatives enter this repository: the GLB, `anchors.json`, and WebP posters. The proposed folder is `docs/assets/canon/<tree>/`. Files there are referenced by no page until the web lane wires them. A package is not a candidate for the site until its anchors file validates and its receipt exists.

## 3. Coordinates and Reference Camera

- glTF 2.0 conventions as exported: right-handed, +Y up, metres, the front of the scene facing +Z.
- The origin is the trunk base on the ground plane.
- The anchors file records the scene bounds and the reference camera: projection type, yaw, elevation, target, and exactly one size term. An `orthographic` camera carries `orthoScale` (greater than 0) and no `fovDegrees`; a `perspective` camera carries `fovDegrees` (greater than 0 and less than 180) and no `orthoScale`.
- Numbers are canonical at six decimal places (a micrometre grid): every value in `position`, `coordinates.bounds` and `camera.target` must be finite and equal itself rounded to six places. This lets `--previous` compare positions exactly.
- The reference camera defines the gold frame. It is the **starting view** in the browser, not a lock on the browser camera. Orbit, fly and keyboard paths ([`EXPLORER-3D.md`](EXPLORER-3D.md) section 5) remain free.

## 4. Anchors and Attachment Domains

An **anchor** is a named point in scene space where one node may be drawn. It carries no skill.

An **attachment domain** is a named group of anchors with an order and a capacity equal to the number of its slotted anchors and a `slotOrder` that says how its slots are meant to be filled (section 5). Each domain also has one reserved `overflow` anchor, which is not counted in the capacity and never carries a node. A domain has no meaning inside the art package. Binding a domain to a data dimension is the projection's job, declared in the projection or experience manifest, never in Blender. What a domain carries at runtime comes from the live Arbor projection (section 5), never from the package.

**Anchor ID:** `<domain-id>/<kind>-<two-or-more-digits>`, for example `plane-2/terminal-03`. IDs are lowercase `[a-z0-9-]` segments joined by one `/`, and an ID starts with its own domain id.

**Versioning.** An anchor set has an `anchorSet` name (for example `arbor-anchors`) and an integer `version`. The manifest ref is `<anchorSet>-v<version>`, the shape [`EXPERIENCE-MANIFESTS.md`](EXPERIENCE-MANIFESTS.md) already uses for `scene.geometryAnchorsRef` (its illustrative refs are `arbor-anchors-v1` and `yggdrasil-anchors-v4`).

**Append-only rule.** Within one `version` the set is append-only: an ID is never reused, renumbered, moved or removed. Adding anchors keeps the `version` and raises `revision` (integer, starts at 1). Moving or removing any anchor needs a new `version` and a fresh gold stamp. `status` is `candidate` or `gold`, and only the founder sets `gold`.

**Format v0.** All values are placeholders: the hashes stand for real 64-hex digests, and the byte count, bounds, positions and `orthoScale` stand for measured values.

```json
{
  "schema": "gaia.scene-anchors/v0",
  "tree": "arbor",
  "anchorSet": "arbor-anchors",
  "version": 1,
  "revision": 1,
  "status": "candidate",
  "source": {
    "blend": { "name": "arbor-reference.blend", "sha256": "<64 hex>", "blenderVersion": "4.3.2" },
    "exportedWith": "Blender 5.2.2 LTS",
    "glb": { "path": "arbor-canon.glb", "sha256": "<64 hex>", "bytes": 1 }
  },
  "coordinates": {
    "handedness": "right", "up": "+Y", "front": "+Z", "units": "metre",
    "origin": "trunk base on the ground plane",
    "bounds": { "min": [0, 0, 0], "max": [1, 1, 1] }
  },
  "camera": { "projection": "orthographic", "yawDegrees": 9, "elevationDegrees": 0, "orthoScale": 1, "target": [0, 0, 0] },
  "domains": [
    { "id": "plane-0", "kind": "depth-plane", "order": 0, "slotOrder": "trunk-outward", "capacity": 2, "overflowAnchor": "plane-0/overflow-00" }
  ],
  "anchors": [
    { "id": "plane-0/terminal-00", "domain": "plane-0", "slot": 0, "kind": "terminal", "position": [0, 0, 0], "node": "anchor.plane-0.terminal-00" },
    { "id": "plane-0/terminal-01", "domain": "plane-0", "slot": 1, "kind": "terminal", "position": [0.5, 0.5, 0], "node": "anchor.plane-0.terminal-01" },
    { "id": "plane-0/overflow-00", "domain": "plane-0", "kind": "overflow", "position": [1, 1, 0], "node": "anchor.plane-0.overflow-00" }
  ],
  "supportGeometry": [
    { "node": "trunk", "semantic": false }
  ]
}
```

| Field | Meaning |
|---|---|
| `schema`, `tree`, `anchorSet`, `version`, `revision`, `status` | Identity, versioning and candidate or gold state |
| `source.blend` | Source name, SHA-256 and Blender version. The file is not in git |
| `source.exportedWith` | The Blender build that wrote the GLB |
| `source.glb` | Path, SHA-256 and byte length of the exported GLB. Hash and byte length are both required |
| `coordinates` | Conventions (section 3) and the scene bounds |
| `camera` | The reference camera that defines the gold frame: `projection`, `yawDegrees`, `elevationDegrees`, `target`, and exactly one of `orthoScale` (orthographic) or `fovDegrees` (perspective) |
| `domains[]` | `id`, `kind`, `order`, `slotOrder` (required: `trunk-outward`, `base-upward` or `authored`), `capacity` (the count of slotted anchors), and `overflowAnchor`, the ID of the domain's single `overflow` anchor |
| `anchors[]` | `id`, `domain`, `kind`, `position`, and `node`, the GLB node that marks the point. Every anchor except `overflow` also has a `slot`; an `overflow` anchor has none |
| `supportGeometry[]` | Decorative GLB nodes, each with `semantic: false` (section 6) |

Anchor `kind` is one of `terminal`, `pad`, `junction`, `root`, `overflow`. Domain `kind` is one of `depth-plane`, `ground-plane`, `branch`, `canopy`, `root`.

The format is validated by `scripts/motion/check_scene_anchors.py` against `scripts/motion/scene-anchors.v0.schema.json`, both delivered in the same PR as this file. The Arbor candidate in `docs/assets/canon/arbor/` is the one real export it has been run against (exit 0). Exit 0 is clean, 1 is any failure, 2 is unreadable or unusable input, including an unreadable placement file. JSON is parsed strictly: `NaN` and `Infinity` are rejected. The rules:

1. The file is valid against the schema: no unknown keys at any level, `source.glb.sha256` and `bytes` required, `slotOrder` required on every domain, the camera size term bound to its projection, and `slot` required on every anchor except `overflow` and forbidden on it.
2. No forbidden graph key (`edges`, `edge`, `skills`, `skill`, `skillId`, `rank`, `level`, `trust`, `trustMagnitude`, `stamp`, `prerequisites`) at any depth, reported by name. With `--glb`, every `extras` object in the GLB is scanned the same way; the rest of the GLB is not.
3. Anchor IDs are unique, well-formed, and start with their own `domain` id.
4. Every anchor names a declared domain; every domain has at least one slotted anchor and exactly one `overflow` anchor.
5. Per domain, the `slot` values of the slotted anchors are exactly 0 to n-1, and `capacity` equals n.
6. Each domain's `overflowAnchor` names that domain's `overflow` anchor.
7. Every `position` lies inside `coordinates.bounds`, inclusive.
8. Every `supportGeometry` entry has `semantic` exactly `false`.
9. Anchor and domain `kind` values come from the lists above.
10. With `--glb`: the file is a glTF 2.0 binary whose header length equals the file length; the chunks tile the file exactly, each length is a multiple of 4, the first is `JSON`, and at most one more follows, `BIN\0`; `asset.version` is `"2.0"`; every anchor and support `node` names a node; each anchor node is listed directly in the default scene, has no parent, and has a translation within 1e-4 of its `position` (a node with no translation is at the origin); each support node is reachable from the default scene; and byte length and SHA-256 equal `source.glb`. The 1e-4 tolerance exists because GLB tooling may round-trip through 32-bit floats. A malformed GLB is reported as a failure, not a crash.
11. With `--previous` (same `anchorSet` and `version`): every previous anchor still exists with the same `domain`, `slot`, `kind` and `position`, compared exactly on the six-decimal grid. If anchors were added, `revision` must be strictly higher; if the anchor set is unchanged it must be equal or higher; lower always fails. A different `version` skips this check and says so.
12. With `--nodes <count>`: report total capacity against that count and how many nodes would overflow. A report line, not a failure.
13. Every number in `position`, `bounds` and `camera.target` is finite and canonical at six decimal places; each offender is reported by anchor ID or JSON path.
14. With `--placement FILE` (repeatable): the placement file fits the package. `schema` is `gaia.scene-placement/v0`; `tree` equals the package's `tree`; `anchorSetRef` equals `<anchorSet>-v<version>`; every key of `domains` is a declared domain id; every list item is a non-empty string; no skill appears twice anywhere in the file, across all domains and `unplaced`; unknown top-level keys fail. A domain absent from `domains` is empty. More skills than capacity is not a failure: one report line per domain gives drawn and overflow counts, and one gives the unplaced count.
15. With `--placement` and `tree` `arbor`: a domain list of five or more skills fails when it is exactly in ascending or descending order of skill ID, or of skill name (the part after the last `/`), compared as bytes and case-insensitively. The failure cites the founder ruling of 27 Nov 2026 (section 5). This is a guard against an accidental alphabetical placement, not a proof that an order is organic. The `unplaced` list is exempt because it is not spatial. Other Trees are not checked by this rule.

The anchors file is never modified by, and never needs to change for, any placement.

## 5. Binding, Capacity, Overflow and Growth

Founder ruling, 27 Nov 2026:

> "For blender -- alphabetical is not the way to go for arbor, there is a more organic way of ordering skills--not sure how relevant this is for blender team. ... Also note that skill tree updates skills all the time."

**What the package ships.** Attachment domains, capacity, stable domain and slot IDs, the slot order, one reserved `overflow` anchor per domain, and the growth rule (append-only, a new `revision`). It ships no skill and no per-skill position. Skills are added and removed all the time, and none of that may require a re-export or any change to the package.

**Slot order is a fill order.** Slots 0 to n-1 in a domain are a fill order chosen by the artist: slot 0 is filled first. Each domain declares what that order means in `slotOrder`: `trunk-outward` (slot 0 nearest the trunk), `base-upward` (slot 0 lowest), or `authored` (the artist's own sequence, no geometric rule claimed). Slot order says where the next node goes. It says nothing about which skill that is.

**Binding happens at runtime, from the live Arbor projection.** The projection decides which skills belong to which domain and in what order, from Arbor's own signals: behaviour profiles, declared interactions and edges, and depth plane. This contract does not define how the projection derives that order; that is the projection's work, tracked by [#1736](https://github.com/gaia-research/gaia-skill-tree/issues/1736). It defines only the interface:

1. For each domain, the projection supplies an ordered list of skills.
2. The runtime pairs the i-th skill with slot i.
3. Skills beyond the domain's capacity go behind that domain's `overflow` anchor.

The scene draws whatever the live projection holds, within capacity plus overflow.

**A slot is not identity.** A skill's slot is not part of its identity. When live data changes, the binding is recomputed and a skill may move. Identity is the canonical skill ID, which survives ([`ARBOR-DESIGN.md`](../ARBOR-DESIGN.md) INV-8: "Tree switching preserves Skill identity"). A Skill may occupy different positions in different Trees (INV-9: "A Skill is allowed to occupy radically different positions in different Trees"), and switching Trees will "move the selected capability to its Arbor position" (section 8, step 4).

**Unplaced is the honest neutral state.** No signal, no position. A skill for which the projection publishes no placement is **unplaced**: it sits on no slot. The renderer discloses the count of unplaced subjects in the scene's own chrome (for example "N subjects not yet placed") and lists them on request; that list is not a spatial placement. Unplaced is never replaced by ID order, name order, file order or any other invented order. File order in the registry is an accident of paths, not an Arbor signal, so it is excluded too.

This follows [`ARBOR-DESIGN.md`](../ARBOR-DESIGN.md) section 14, where node placement "must remain data-driven" and "The UI must not encode guessed semantics into layout logic", and INV-11: "Prototype topology must never silently become canonical Arbor semantics". The package therefore holds geometry and slots, and nothing that reads as a ranking of skills.

**Capacity** is the count of slotted anchors. The `overflow` anchor is reserved: it never carries a node and is not counted. If a domain is bound to more skills than its capacity, the first `capacity` skills in the projection's order are drawn on their slots, and the rest are not drawn at invented positions. The `overflow` anchor shows a marker "+N" that opens the list of the undrawn skills; N counts exactly those undrawn skills. The marker never displaces a drawn node. Overflow is disclosed and never silently dropped.

**Growth.** When overflow persists, the art side appends slotted anchors (a new `revision`) or issues a new `version`. The renderer never grows geometry procedurally and calls the result canon. Adding or removing skills never needs a re-export.

**Placement file (test input only).** The projection's output can be written as a placement file. It is projection-owned graph data, lives with the projection, and is never part of the art package. This v0 shape is illustrative, and the skill IDs are synthetic:

```json
{
  "schema": "gaia.scene-placement/v0",
  "tree": "arbor",
  "anchorSetRef": "arbor-anchors-v1",
  "domains": { "plane-0": ["contributor-a/skill-x", "contributor-b/skill-y"] },
  "unplaced": ["contributor-c/skill-z"]
}
```

The validator reads such files through `--placement` (rules 14 and 15 in section 4) to prove that one unchanged package survives changing skills: skills added, removed, moved between domains, all unplaced, or more than capacity.

## 6. Edges

Every drawn relationship comes from graph data and carries that record's stable ID and provenance: `registry/arbor/edges.json` for Arbor; prerequisites and suite data for Yggdrasil. The art package has no edge list.

- **Overlay rule.** Edges are a separate runtime overlay, routed between anchors by the Tree's routing grammar. A relationship with no graph record is never drawn.
- **Support geometry.** The mesh's own traces and branches are listed under `supportGeometry` with `semantic: false`. They render visibly quieter than the edge overlay, so a decorative trace is never read as a relationship. This is Endgame section 4: "a pretty branch is never proof of a prerequisite".
- **Arbor routing:** straight runs with hard 45 degree turns, with 30 and 60 degrees allowed by [`ARBOR-DESIGN.md`](../ARBOR-DESIGN.md) section 4; no Bezier softness. Cycles are allowed, because Arbor describes what capabilities do to one another during execution.
- **Yggdrasil routing:** organic, along the hierarchy. Its hierarchy is not imposed on Arbor (Endgame section 4).
- **Not by colour alone.** Different relationship kinds stay distinguishable without relying exclusively on colour ([`ARBOR-DESIGN.md`](../ARBOR-DESIGN.md) section 6; [`MOTION-AND-ACCESS.md`](MOTION-AND-ACCESS.md) section 6).

## 7. Detail Ladder and Fallback

The three density levels of [`ARBOR-DESIGN.md`](../ARBOR-DESIGN.md) section 13 (FAR, MID, NEAR) decide what the overlay shows. They are not separate art.

Fallback ladder, in order:

1. Full GLB scene.
2. Reduced scene: fewer support meshes, same anchors.
3. Static poster (the stamped plate), with no WebGL.

Low device memory and missing WebGL go straight to the poster (Endgame section 5). Reduced motion does not change the rung: per [`MOTION-AND-ACCESS.md`](MOTION-AND-ACCESS.md) section 2 the scene stops idle motion, shows a still frame and repaints on input only. **Anchor positions are identical at every rung**, so a node never changes place when detail drops. The poster rung is the per-Tree fallback in [`EXPERIENCE-MANIFESTS.md`](EXPERIENCE-MANIFESTS.md) section 5, which also requires that live counts are kept whenever the live fetch succeeds and that missing data is disclosed, never shown as zero or as fixture values.

## 8. Budgets

Budgets come from a measured baseline of the real export plus a real-device frame measurement. No budget is asserted before it is measured, and a Cycles scene is not assumed to be exportable.

**Method.** Measure the exported GLB, not the `.blend`, with `scripts/motion/measure_glb.py` (delivered in the same PR; standard library, brotli from the command-line tool at quality 11, no estimates). It does not measure frame time, GPU memory, texture decode size or world-space bounds. Record bytes raw, gzip and brotli; vertices; triangles; meshes as a draw-call proxy; materials; and textures. Record frames on a real phone and a real desktop with a GPU, not headless software rendering ([`EXPLORER-3D.md`](EXPLORER-3D.md) section 6 marks its own figures as software-rendered comparisons, not targets).

| Metric | Full scene | Reduced scene | Poster |
|---|---|---|---|
| Bytes: raw, gzip, brotli | 293,424 / 55,179 / 35,693 | not built | A1 plate candidates, raw: 59,152 (1600 × 1200) and 51,344 (900 × 1200), from `gaia-research` PR 338 |
| Vertices and triangles | 9,068 / 6,098 | not built | not applicable |
| Meshes (draw-call proxy) | 50 | not built | not applicable |
| Materials and textures | 21 materials, 0 textures, 0 images | not built | not applicable |
| Frame time, real phone | not measured (needs a runtime) | not built | not applicable |
| Frame time, real desktop GPU | not measured (needs a runtime) | not built | not applicable |

The full-scene column is the Arbor candidate `docs/assets/canon/arbor/arbor-canon.glb` (SHA-256 `30f9e0e7ad6a5cb89ab62071355a8441b8007e256adf36c99ae5fbcee2838f47`), measured on 27 Nov 2026. It has 131 nodes: 50 meshes and 81 anchor empties, and uses `KHR_materials_specular`. For comparison, the A1 trace export measures 247,616 / 43,093 / 27,536 bytes, 8,028 vertices, 5,310 triangles, 40 meshes and 10 materials; the candidate is larger because it adds the anchor nodes, the Hell-only meshes, the ground markings and one material per trunk trace. **Compression decision:** none. At 35 KB over brotli with no textures, Draco or meshopt would add a decoder that costs more than it saves. The posters are 68,516 (Heaven), 77,950 (Hell) and 64,438 (Ultra) bytes at 1600 × 1200.

## 9. Tree-Specific Rules: Arbor

Generic rules are sections 1 to 8. Sections 9 and 10 are the only Tree-specific text.

**What exists.** Only Arbor has a Blender source: the A1 scene (`gaia-research` PR 338), authored in Blender 4.3.2 by script. It has an eight-trace trunk that turns only at 45 degrees; five separate depth-plane collections; branches ending in ring terminals; secondary traces carrying small circle, square and diamond pads; and root traces on the ground plane. It is one geometry. A1 shipped two looks: a green standard plate and a Hell plate that changes materials and adds a Hell-only trunk filament, terminal rings and base shards. The green look is retired, and so are the A1 Hell colours; the Hell geometry stands (see Palette and states below). The reference render is orthographic at 9 degrees yaw, fixed elevation, EEVEE with 24 samples, Standard view transform. A GLB of the default trace geometry exists at 247,616 bytes.

**Candidate mapping.** Depth planes become attachment domains of kind `depth-plane`; the ground plane, if it carries root pads, becomes a `ground-plane` domain. Terminals and pads become anchors. The trunk and traces become support geometry.

**Live data** (counted in this branch on 27 Nov 2026). `registry/arbor/profiles/` holds behavioural profiles for 44 subjects from 13 contributors, `registry/arbor/pins/` holds 45 pinned subjects, and `registry/arbor/edges.json` holds 3 declared edges with `pairsEvaluated: 0`. Site copies are under `docs/graph/arbor/`. The doctrine in `registry/arbor/README.md` makes every canonical skill, generic or named, an Arbor subject; this lane has not counted that total. The figure 483 is the number of documents in the named-skill retrieval index (`docs/graph/arbor/skill-index.json`), not a count of Arbor subjects. Anchor counts are unmeasured, so no comparison with any population is made here. The scene draws whatever the live Arbor projection holds, within capacity plus overflow (section 5), and subjects with no published placement are unplaced.

**Palette and states.** Founder ruling, 27 Nov 2026: "Arbor was initially green. ... arbor uses heaven and hell colors (and ultra) ... This means hell is correct--standard (green) is wrong." So:

- Arbor has three states: **Heaven** (the default), **Hell** and **Ultra**. The green world palette is retired and no Arbor package may ship it. Yggdrasil is unchanged. The Gaia shell constants (rank ladder, evidence metals, Origin, Honor Red, challenge) are unchanged, and Arbor still shows no stars and no rank colour.
- A state is a material and lighting set on one geometry with one anchors file. Anchor positions are identical in every state. State-only support geometry (the Hell filament, rings and shards) is support geometry: it holds no anchor and is `semantic: false`.
- **Heaven:** the full prismatic spectrum on deep charcoal ground, used as split light (rules, rings, edges, emission lines). It is never a gradient fill across a surface.
- **Hell:** the inverted spectrum on paper: Heaven's palette under a full RGB inversion. It reads warm because inversion makes it so; no red is applied by hand. The A1 Hell plate is the reference for this state's geometry, not its colours.
- **Ultra:** Heaven lit with a gold highlight plus a red edge. It is not flat gold.
- Rose appears in the spectrum band only, never as an accent on its own.

The values come from `gaia-research/gaia-skill-heaven` at `39b6489` (`packages/site/DESIGN.md` and `packages/site/src/styles/system.css`), as read by the Lead and recorded in the campaign's `ARBOR-PALETTE.update.md`. This lane has not opened that repository itself. Blender materials take the linear values (sRGB transfer function removed, Rec. 709 primaries, six decimals); the web takes the same colours as named tokens, since no hex value may appear in `docs/**/*.{js,css}` outside the token file.

| Role | Source value | Linear R, G, B |
|---|---|---|
| Ground: void | `#1b1a1c` | 0.010960, 0.010330, 0.011612 |
| Ground: panel | `#211f21` | 0.015209, 0.013702, 0.015209 |
| Ground: card | `#272426` | 0.020289, 0.017642, 0.019382 |
| Ink: bone | `#eeebe6` | 0.854993, 0.830770, 0.791298 |
| Ink: dim | `#9a9691` | 0.323143, 0.304987, 0.283149 |
| Prism: violet | `#a58ae0` | 0.376262, 0.254152, 0.745404 |
| Prism: blue (Heaven surface) | `#6f96d8` | 0.158961, 0.304987, 0.686685 |
| Prism: cyan | `#5fc2d6` | 0.114435, 0.539479, 0.672443 |
| Prism: mint | `#71ccae` | 0.165132, 0.603827, 0.423268 |
| Prism: rose (band only) | `#e094c8` | 0.745404, 0.296138, 0.577580 |
| Prism: magenta (edge) | `#d478b0` | 0.658375, 0.187821, 0.434154 |
| Ultra: gold highlight | `#d9b25c` | 0.693872, 0.445201, 0.107023 |
| Ultra: red edge | `#c81e1e` | 0.577580, 0.012983, 0.012983 |
| Hell: amber surface | `#c89a3f` | 0.577580, 0.323143, 0.049707 |
| Hell: paper | `#efece7` | 0.863157, 0.838799, 0.799103 |
| Hell: ink | `#171618` | 0.008568, 0.008023, 0.009134 |

One source conflict is recorded, not resolved: for the Hell surface hue, `DESIGN.md` lists the rose value while `system.css`, the stylesheet the site imports, sets amber. This contract follows `system.css` (amber) for the surface hue and the inverted-spectrum rule for the band. The Hell band's hues are not listed as values in the reference; they are whatever inverting the Heaven frame produces.

**Arbor candidate package** (`docs/assets/canon/arbor/`, referenced by no page). One GLB in the Heaven state, one anchors file, and posters of all three states. Anchors are the branch-end rings (`terminal`) and the small pads on secondary traces (`pad`) on the five depth planes: 76 slots in all (14, 16, 7, 25 and 14 from back plane to front) plus one `overflow` anchor per plane, placed by the lane lead inside the top-right bracket corner as a candidate position. Slot order is `trunk-outward`, measured as horizontal distance from the trunk spine at the anchor's own height (the trunk meanders, so this is not distance from x = 0), ties by height. The trunk crown ring, roots, brackets and floor markings are support geometry. The Hell-only meshes ship in the same GLB as nodes named `state-hell.*`, which the runtime shows only in Hell.

**The look (third revision, 27 Nov 2026).** The founder rejected the first renders: the colours were right but the tree read as "a rainbow tree", not as Skill Heaven's prismatic light, and asked for an aura. A second attempt added Skill Heaven's own props (corona ring, glass shards, crown) and was rejected as a copy: "Only capture the identity, do not copy it." What the lane lead took from Skill Heaven's front page, its `DESIGN.md` and its atmosphere captures (`docs/lucy/atmosphere/evidence/` at `39b6489`) is the identity, stated here so the Atlas lane can match it:

1. **Light is the subject.** The ground falls to near-black at the frame edge; nothing is a flat coloured fill.
2. **White light first.** The lines that carry the silhouette (primary branches, terminal rings, terminal centres) are bone, drawn as light with a tight glow. Colour is not painted onto parts.
3. **Colour appears only where light splits.** In Arbor the tree itself is the prism, in two places. The trunk's eight rules carry the spectrum side by side. And each depth plane's halo takes one prism hue (violet, blue, cyan, mint, rose from the back plane to the front), so the white branches fringe into colour by depth and the fringe shifts as the camera moves. The trunk's own halo is printed slightly out of register (red channel one way, blue the other).
4. **An aura, not props.** One soft bloom sits behind the trunk in the state's hue. No ring, shard, shaft or crown is borrowed from Skill Heaven; the tree's own traces, pads, brackets and floor circuits are the room.
5. **Hell is the same frame inverted**, never recoloured by hand, with a sharp, faint second print out of register. No smoke and no halo.
6. **Ultra is Heaven lit gold**: a larger gold bloom, every halo gold, the trunk core gold, and red only on the leading side of the trunk's split halo and one hairline.

| Role | Heaven | Ultra |
|---|---|---|
| Trunk rules 0 to 7 | dim, violet, blue, cyan, mint, rose, magenta, dim | gold light: centre pair mixed 0.9 towards gold, the others 0.25 |
| Primary branches, rings, terminal centres | bone | branches mixed towards gold near the trunk; rings and centres gold |
| Companion, root | blue | as Heaven |
| Fine | dim | as Heaven |
| Ghost, fine root, bracket | faint (hairline use) | as Heaven |
| Floor circuit | card | as Heaven |
| Bloom behind the trunk | blue, with a cyan core | gold, taller and stronger |
| Depth-plane halos, back to front | violet, blue, cyan, mint, rose | all gold |
| Hairline along the trunk core (`state-hell.filament`) | hidden | red edge |

Hell has no column: it is authored in Heaven's colours, shows the A1 Hell-only geometry (filament, ring echoes, shards), and the finished frame is inverted.

**How the frames were made, and what that means for the web.** The GLB carries geometry, anchors and the Heaven role colours. The glow is not in the GLB. Each poster is a set of Blender renders on a transparent film (the bloom, then each depth plane, then the trunk group), combined by a small script: blur each pass for its halo, tint it, screen it on, and for Hell invert the result. A runtime gets the same result with a bloom pass per depth-plane layer; that is a wiring task for the web lane and is unproven in a browser. The bloom follows the camera (it is a room effect, not an object in the tree's space).

**Bloom recipe** (what the compositing script does, so the web lane can reproduce it; unproven in a browser). Passes, drawn back to front on the ground colour: the bloom, depth plane 5, plane 4, plane 3, the trunk group (trunk, roots, floor markings, state-only meshes), plane 2, plane 1. Every blur is a Gaussian whose radius is given as a share of frame width (the posters are 1,600 px wide, so 0.81% is 13 px). "Screen" is 1 − (1 − a)(1 − b).

| Step | Heaven | Ultra | Hell |
|---|---|---|---|
| Ground | void, darkened towards the frame edge by up to 60% | as Heaven | void, no darkening |
| Bloom pass, screened twice | radius 0.63% at strength 1.0, and 3.75% at 0.7 | as Heaven (the bloom mesh itself is gold, taller, stronger) | radius 0.63% at 0.10 only |
| Each layer | drawn over at full opacity | as Heaven | first a second print of the layer at 28% opacity, shifted 0.44% right and 0.25% up, unblurred; then the layer |
| Tight glow, every layer | radius 0.16%, strength 0.5, the layer's own colour | as Heaven | none |
| Depth-plane halo | radius 0.81% at 1.9 plus radius 0.31% at 0.8, both tinted with the plane's hue (planes 5 to 1: violet, blue, cyan, mint, rose) | radius 0.81% at 1.25, gold | none |
| Trunk-group halo | radius 0.81% at 0.9, red channel shifted 0.31% left and blue 0.31% right | radius 0.81%: gold at 1.2, plus a copy shifted 0.56% left in the red edge colour at 0.55 | none |
| Last step | none | none | invert the whole frame |

The Hell column is deliberately almost empty: on paper a soft halo reads as smudge, and Skill Heaven's rule is that Hell has no smoke.

**Pending.** The reduced scene (rung 2) is not built, and frame time is unmeasured. No Arbor domain is bound to a data dimension. No gold stamp exists. Arbor edges must still wait for [#1736](https://github.com/gaia-research/gaia-skill-tree/issues/1736) interaction semantics before any family gets a stroke pattern ([`ARBOR-DESIGN.md`](../ARBOR-DESIGN.md) section 6).

## 10. Tree-Specific Rules: Yggdrasil

No Yggdrasil Blender source is known to this lane: none is in this repository or in `gaia-research` PR 338. Producing one is a follow-up; this file does not authorize it. The generic rules apply unchanged: anchors are anonymous, the art package holds no graph data, edges are an overlay, and every fallback rung keeps positions.

Choices that belong to Yggdrasil's art and projection later, not decided here:

- Its domain kinds, likely `branch`, `canopy` and `root` from the allowed list, and what each is bound to.
- Its routing grammar, organic along the hierarchy, and how the layout in `docs/js/world-tree-layout.js` relates to anchors ([`EXPERIENCE-MANIFESTS.md`](EXPERIENCE-MANIFESTS.md) lists the live layout and raster backdrop as its current `canonRef`).
- How the Uniques-as-fruit rule ([`EXPLORER-3D.md`](EXPLORER-3D.md) section 4) maps to anchors, if at all.

Yggdrasil must not be a recolour of the Arbor mesh, and Arbor must not be a recolour of Yggdrasil (Endgame section 4).

## 11. Gold Frame and Receipt

A gold frame is one render from the reference camera. It is kept as an immutable master outside git with its SHA-256. Web posters are derivatives of it.

The receipt records: source `.blend` name and hash; Blender version; engine and samples; view transform; resolution; date; and who stamped.

Gold-stamped Blender output is **visual canon, not a promise of browser pixel identity**. The web proof and the parity review are separate acceptance steps (section 13). The gold stamp is the founder's alone, for each reference scene, and does not carry over automatically to the web reproduction.

## 12. Named Follow-ups

These #2463 deliverables are not specified by this contract. Each is named so it is not mistaken for covered.

- **Generative shape and branch grammar.** The A1 scene was script-authored; documenting that script's grammar waits on the source files reaching this lane. A reusable generator for future Trees is later work, after at least one grammar is documented.
- **Compressed-asset strategy.** Mesh and texture compression is chosen only after the export is measured (section 8). No codec is selected here.
- **Yggdrasil reference world.** Waits on a founder decision to commission a Yggdrasil Blender source (section 10).
- **Three.js web proof and parity review.** Waits on a stamped or candidate package that validates, and on the web lane (section 13).
- **Separate art repository.** Waits on the founder's answer to the location question (section 14, question 1).

## 13. Acceptance

**Candidate package checklist** (a reviewer ticks each):

- [ ] `check_scene_anchors.py` exits 0 on `anchors.json`, with `--glb` against the real GLB (hash and byte length both recorded and matching).
- [ ] For a revision, `--previous` passes against the prior file of the same `version`.
- [ ] A reviewer has inspected the whole package (every file, node names, paths and other strings) for graph data. The validator checks only the listed keys in the anchors file and GLB `extras`.
- [ ] The package validates unchanged against at least two different placements (skills added and removed), with `--placement`.
- [ ] No file in the package or its documents orders Arbor skills by ID or name.
- [ ] The camera carries the size term for its projection, and all numbers are on the six-decimal grid.
- [ ] Every support node is `semantic: false`.
- [ ] Source and GLB hashes are recorded; masters are outside git.
- [ ] The receipt has every field in section 11, and posters derive from the gold frame.
- [ ] The budget table (section 8) is filled from a real export.
- [ ] No hex colour values outside the palette table in section 9, and no banned vocabulary or invented numbers, in the package documents.
- [ ] An Arbor package ships Heaven as its default state and carries no green world palette; every state shares one anchors file.

**Separate later steps**, none of which this file performs:

1. Web proof: a real Three.js scene using the GLB and anchors, with measured frames.
2. Parity review: an independent comparison of the web scene against the gold frame.
3. Founder gold stamp. A frontend change is also founder-gated before merge (repository rule).

## 14. Open Questions for the Founder

1. **Art repository location:** where does the separate repository live, under which organization and licence, and who may stamp?
2. **States in one file or three:** should Heaven, Hell and Ultra ship as material variants of one GLB (smaller, shared anchors), or as separate GLBs (state-only geometry such as the Hell trunk filament, terminal rings and base shards stays separable)? Either way they share one anchors file.
3. **Domain binding:** which Arbor signal each depth plane carries is the projection's to define ([#1736](https://github.com/gaia-research/gaia-skill-tree/issues/1736)). Who ratifies it?
4. **Reduced scene:** which support meshes may be dropped at rung 2 without changing the silhouette the gold frame approved?
