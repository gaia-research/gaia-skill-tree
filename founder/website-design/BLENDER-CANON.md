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

The art package never contains skill IDs, edges, rank, trust or stamps. The validator in section 4 rejects those keys by name, so graph data cannot enter through the art side.

Endgame section 4 prefers a separate art repository, echoing `favorchurch/watershed-pathways-3d`, for large Blender source, textures, renders and receipts. That repository is **preferred, not created here**. Where it lives is an open question (section 13).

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
- The anchors file records the scene bounds and the reference camera: projection type, yaw, elevation, scale or field of view, and target.
- The reference camera defines the gold frame. It is the **starting view** in the browser, not a lock on the browser camera. Orbit, fly and keyboard paths ([`EXPLORER-3D.md`](EXPLORER-3D.md) section 5) remain free.

## 4. Anchors and Attachment Domains

An **anchor** is a named point in scene space where one node may be drawn. It carries no skill.

An **attachment domain** is a named group of anchors with an order and a capacity equal to its anchor count. A domain has no meaning inside the art package. Binding a domain to a data dimension is the projection's job, declared in the projection or experience manifest, never in Blender. Until a binding is ratified, domains are filled by the neutral rule in section 5.

**Anchor ID:** `<domain-id>/<kind>-<two-or-more-digits>`, for example `plane-2/terminal-03`. IDs are lowercase `[a-z0-9-]` segments joined by one `/`, and an ID starts with its own domain id.

**Versioning.** An anchor set has an `anchorSet` name (for example `arbor-anchors`) and an integer `version`. The manifest ref is `<anchorSet>-v<version>`, the shape [`EXPERIENCE-MANIFESTS.md`](EXPERIENCE-MANIFESTS.md) already uses for `scene.geometryAnchorsRef` (its illustrative refs are `arbor-anchors-v1` and `yggdrasil-anchors-v4`).

**Append-only rule.** Within one `version` the set is append-only: an ID is never reused, renumbered, moved or removed. Adding anchors keeps the `version` and raises `revision` (integer, starts at 1). Moving or removing any anchor needs a new `version` and a fresh gold stamp. `status` is `candidate` or `gold`, and only the founder sets `gold`.

**Format v0** (values are placeholders):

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
    "glb": { "path": "arbor-canon.glb", "sha256": "<64 hex>", "bytes": 0 }
  },
  "coordinates": {
    "handedness": "right", "up": "+Y", "front": "+Z", "units": "metre",
    "origin": "trunk base on the ground plane",
    "bounds": { "min": [0, 0, 0], "max": [0, 0, 0] }
  },
  "camera": { "projection": "orthographic", "yawDegrees": 9, "elevationDegrees": 0, "orthoScale": 0, "target": [0, 0, 0] },
  "domains": [
    { "id": "plane-0", "kind": "depth-plane", "order": 0, "capacity": 2, "overflowAnchor": "plane-0/terminal-00" }
  ],
  "anchors": [
    { "id": "plane-0/terminal-00", "domain": "plane-0", "slot": 0, "kind": "terminal", "position": [0, 0, 0], "node": "anchor.plane-0.terminal-00" }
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
| `source.glb` | Path, SHA-256 and byte length of the exported GLB |
| `coordinates` | Conventions (section 3) and the scene bounds |
| `camera` | The reference camera that defines the gold frame |
| `domains[]` | `id`, `kind`, `order`, `capacity`, and exactly one `overflowAnchor` |
| `anchors[]` | `id`, `domain`, `slot` (0 to n-1 in the domain), `kind`, `position`, and `node`, the GLB node that marks the point |
| `supportGeometry[]` | Decorative GLB nodes, each with `semantic: false` (section 6) |

Anchor `kind` is one of `terminal`, `pad`, `junction`, `root`. Domain `kind` is one of `depth-plane`, `ground-plane`, `branch`, `canopy`, `root`.

The format is validated by `scripts/motion/check_scene_anchors.py` against `scripts/motion/scene-anchors.v0.schema.json`, both delivered in the same PR as this file and not yet exercised against a real export. The validator enforces: schema validity with no unknown keys; the forbidden graph keys (`edges`, `edge`, `skills`, `skill`, `skillId`, `rank`, `level`, `trust`, `trustMagnitude`, `stamp`, `prerequisites`) at any depth, reported by name; unique, well-formed IDs; declared domains each with at least one anchor; gap-free `slot` values with `capacity` equal to the anchor count; an in-domain `overflowAnchor`; positions inside the bounds; and `semantic: false` on every support entry. With `--glb` it checks that the file is a glTF 2.0 binary, that named nodes exist, that anchor nodes are root-level and sit at their `position`, and that bytes and hash match. With `--previous` it enforces append-only. With `--nodes <count>` it reports capacity against a node count and how many would overflow; this is a report line, not a failure.

## 5. Assignment, Capacity, Overflow and Growth

Assignment is computed by the web projection. It is not stored in the art package.

1. Take the nodes bound to a domain and sort them by canonical skill ID in byte order.
2. Sort that domain's anchors by `slot`.
3. Pair them in order. The same inputs give the same picture.

Because sorted assignment shifts neighbours when a skill is added, the projection may **pin** assignments once a layout is published. The pin file is graph data and lives with the projection, not with the art.

This follows [`ARBOR-DESIGN.md`](../ARBOR-DESIGN.md) section 14: node placement "must remain data-driven" and "the UI must not encode guessed semantics into layout logic". A domain has no meaning until a manifest binds it, and the neutral sort above is a tie-break, not a claim that position means anything.

**Capacity** is the anchor count. If a domain holds more nodes than anchors, the surplus is **not** drawn at invented positions. The domain's single `overflowAnchor` shows a count marker ("+N") that opens the full list. Overflow is disclosed and never silently dropped.

**Growth.** When overflow persists, the art side appends anchors (a new `revision`) or issues a new `version`. The renderer never grows geometry procedurally and calls the result canon.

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

**Method.** Measure the exported GLB, not the `.blend`. Record bytes raw, gzip and brotli; vertices; triangles; meshes as a draw-call proxy; materials; and textures. Record frames on a real phone and a real desktop with a GPU, not headless software rendering ([`EXPLORER-3D.md`](EXPLORER-3D.md) section 6 marks its own figures as software-rendered comparisons, not targets).

| Metric | Full scene | Reduced scene | Poster |
|---|---|---|---|
| Bytes: raw, gzip, brotli | pending export measurement | pending export measurement | A1 plate candidates, raw: 59,152 (1600 × 1200) and 51,344 (900 × 1200), from `gaia-research` PR 338 |
| Vertices and triangles | pending export measurement | pending export measurement | not applicable |
| Meshes (draw-call proxy) | pending export measurement | pending export measurement | not applicable |
| Materials and textures | pending export measurement | pending export measurement | not applicable |
| Frame time, real phone | pending export measurement | pending export measurement | not applicable |
| Frame time, real desktop GPU | pending export measurement | pending export measurement | not applicable |

## 9. Tree-Specific Rules: Arbor

Generic rules are sections 1 to 8. Sections 9 and 10 are the only Tree-specific text.

**What exists.** Only Arbor has a Blender source: the A1 scene (`gaia-research` PR 338), authored in Blender 4.3.2 by script. It has an eight-trace trunk that turns only at 45 degrees; five separate depth-plane collections; branches ending in ring terminals; secondary traces carrying small circle, square and diamond pads; and root traces on the ground plane. It is one geometry. The Hell variant changes materials and adds a Hell-only trunk filament, terminal rings and base shards. The reference render is orthographic at 9 degrees yaw, fixed elevation, EEVEE with 24 samples, Standard view transform. A GLB of the default trace geometry exists at 247,616 bytes.

**Candidate mapping.** Depth planes become attachment domains of kind `depth-plane`; the ground plane, if it carries root pads, becomes a `ground-plane` domain. Terminals and pads become anchors. The trunk and traces become support geometry.

**Live data** (counted in this branch on 27 Nov 2026). `registry/arbor/profiles/` holds behavioural profiles for 44 subjects from 13 contributors, `registry/arbor/pins/` holds 45 pinned subjects, and `registry/arbor/edges.json` holds 3 declared edges with `pairsEvaluated: 0`. Site copies are under `docs/graph/arbor/`. The doctrine in `registry/arbor/README.md` makes every canonical skill an Arbor subject, and the retrieval index lists 483. So the scene will hold fewer anchors than Arbor has subjects, and which population the scene draws is a projection decision (section 13, question 4). The overflow rule in section 5 is what keeps that honest.

**Pending.** The source files are not on this machine yet. Anchor counts, positions, triangle counts and byte budgets are pending export measurement. No Arbor domain is bound to a data dimension. No gold stamp exists. Arbor edges must still wait for [#1736](https://github.com/gaia-research/gaia-skill-tree/issues/1736) interaction semantics before any family gets a stroke pattern ([`ARBOR-DESIGN.md`](../ARBOR-DESIGN.md) section 6).

## 10. Tree-Specific Rules: Yggdrasil

No Blender source exists for Yggdrasil. Producing one is a follow-up; this file does not authorize it. The generic rules apply unchanged: anchors are anonymous, the art package holds no graph data, edges are an overlay, and every fallback rung keeps positions.

Choices that belong to Yggdrasil's art and projection later, not decided here:

- Its domain kinds, likely `branch`, `canopy` and `root` from the allowed list, and what each is bound to.
- Its routing grammar, organic along the hierarchy, and how the layout in `docs/js/world-tree-layout.js` relates to anchors ([`EXPERIENCE-MANIFESTS.md`](EXPERIENCE-MANIFESTS.md) lists the live layout and raster backdrop as its current `canonRef`).
- How the Uniques-as-fruit rule ([`EXPLORER-3D.md`](EXPLORER-3D.md) section 4) maps to anchors, if at all.

Yggdrasil must not be a recolour of the Arbor mesh, and Arbor must not be a recolour of Yggdrasil (Endgame section 4).

## 11. Gold Frame and Receipt

A gold frame is one render from the reference camera. It is kept as an immutable master outside git with its SHA-256. Web posters are derivatives of it.

The receipt records: source `.blend` name and hash; Blender version; engine and samples; view transform; resolution; date; and who stamped.

Gold-stamped Blender output is **visual canon, not a promise of browser pixel identity**. The web proof and the parity review are separate acceptance steps (section 12). The gold stamp is the founder's alone, for each reference scene, and does not carry over automatically to the web reproduction.

## 12. Acceptance

**Candidate package checklist** (a reviewer ticks each):

- [ ] `check_scene_anchors.py` exits 0 on `anchors.json`, with `--glb` against the real GLB.
- [ ] For a revision, `--previous` passes against the prior file of the same `version`.
- [ ] No graph keys in any file of the package.
- [ ] Every support node is `semantic: false`.
- [ ] Source and GLB hashes are recorded; masters are outside git.
- [ ] The receipt has every field in section 11, and posters derive from the gold frame.
- [ ] The budget table (section 8) is filled from a real export.
- [ ] No hex colour values, banned vocabulary or invented numbers in the package documents.

**Separate later steps**, none of which this file performs:

1. Web proof: a real Three.js scene using the GLB and anchors, with measured frames.
2. Parity review: an independent comparison of the web scene against the gold frame.
3. Founder gold stamp. A frontend change is also founder-gated before merge (repository rule).

## 13. Open Questions for the Founder

1. **Pinning:** once a layout is published, are assignments pinned in a projection-owned file (stable positions, more data to maintain), or left to the sorted rule (no pin file, but neighbours shift when a skill is added)?
2. **Art repository location:** where does the separate repository live, under which organization and licence, and who may stamp?
3. **Hell as a variant:** should Hell ship as a material variant of one GLB (smaller, shared anchors), or as a second GLB (Hell-only geometry such as the trunk filament, terminal rings and base shards stays separable)?
4. **Population and domain binding:** which Arbor subjects does the scene draw (pinned subjects, subjects with a declared edge, or every canonical skill behind overflow markers), which data dimension, if any, does each depth plane carry, and who ratifies both? Until then planes are filled by the neutral rule only.
5. **Reduced scene:** which support meshes may be dropped at rung 2 without changing the silhouette the gold frame approved?
