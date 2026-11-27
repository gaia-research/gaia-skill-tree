# P1-WEB — founder review, pass 3 (2026-11-28)

On the preview deployed from `design/nov26-atlas-pass2` @ `3f97f584b` (run 46072729865; merged as cosmetics `e71022dab`). The founder's three screenshots could not be saved (macOS had already removed its temporary capture files); they are described in the triage.

## Founder's words (verbatim)

> [Image #2] -> issue found. "Trust Methodology" goes to Codex. The path should be split, Codex goes to codex, and Trust Methodology goes to Trust methodology page straight with all the math. Also [Image #3] I do think we had a "zoomed in" view and a "zoomed out" view supposedly, and its lost somehow. Also, mouse drag seems inverted? Am I tripping? Lastly, there is the interaction with the graph that is "lost" . Also black hole for 5 star too big, other 5 stars should be as big (the suites) and as impressive. Balance them out. [Image #4] -> inverted drag again? I do think that "previous" yggdrasil tree had magnificent linking hover and clicking, and a "random" button that zoomes in to the skill node is cool--hope we can bring that back.  Right now the tree is magnificent but 3d view serves no purpose if the linked items are not showing. Same logic from previous tree should apply here. Check for performance though if impacted--optimize thoughtfully.

> Also skill names should be showing in the 3d tree with the author+slash skill first... like before thanks

## Screenshots (described)

- **Image #2:** the nav's More menu at 1440. Columns REGISTRY (Skill Tree (outline), Contributors, Hall of Heroes, Starless index) and PROOF (Evidence Library; **Trust Methodology — "The Codex and Trust Magnitude rules"**; Challenges; Benchmarks).
- **Image #3:** a skill dossier (`garrytan` "Gstack Context Restore — Session State Recovery", Named 2★, TM 36.00, Grade C) with the small Yggdrasil tree panel on the right, label "Context Compression".
- **Image #4:** the 3D explorer, a dense field of labelled nodes (labels are generic names: "Refactor Code", "Writing Plans", "Knowledge Graph Construction" beside the black hole, "Merge-Ready PR Delivery" …), purple and teal nodes, the Unique Ultimate black hole at left.

## Triage (Lead)

| # | Item | Surface | Reading |
|---|---|---|---|
| 1 | Split Trust Methodology from the Codex | Nav More menu (Proof), footer, any other link | "The Codex" goes to `/codex/`; "Trust Methodology" goes straight to the methodology page (`/trust/`) and that page carries all the math: the Trust Magnitude formula, type weights, layers and caps, grade thresholds and the star gates, read from the live config (`docs/js/tm-config.js` and the canonical sources it mirrors), never hand-copied numbers. |
| 2 | Dossier tree panel: zoomed-in and zoomed-out views are gone | Dossier (`/named/report.html?id=`), the small tree panel | Restore the two views: zoomed in on this skill's node with its neighbours, and zoomed out to the whole tree, with a clear toggle. |
| 3 | Drag feels inverted | Dossier panel and the 3D explorer | Check the drag direction against the previous tree on `main` and the usual orbit convention (drag right turns the scene so its front moves right); fix it in every canvas that orbits. |
| 4 | Graph interaction is lost | Dossier panel and 3D explorer | Bring back the previous tree's hover and click behaviour (`main`: `docs/js/skill-graph.js`, e.g. `directNeighborsById`, hover/label/click handling): hovering a node lights its linked nodes and edges and dims the rest; clicking focuses it. Linked items must show, or the 3D view has no purpose. |
| 5 | Random button | 3D explorer (and the panel if it fits) | Bring back the previous tree's random button (`main`: `docs/js/skill-graph.js` ~L2910, `graph-random-btn`), which flies in to a random skill node. Only public records (the same registry resolution as Share and Skill Heaven). |
| 6 | Balance the 5★ | 3D explorer | The Unique Ultimate black hole is too big. Suite Ultimates (5★) are as big and as impressive in their own idiom; balance the two so neither dominates. |
| 7 | Labels: author + slash skill first | 3D explorer (and the panel) | Node labels lead with the named skill as before (`author/skill` or `@author /skill`, per the previous tree on `main`), the generic capability second. |
| 8 | Performance | 3D explorer, panel | Hover highlighting and labels must not cost frame rate: measure before and after on the lite tier and at phone size, optimise thoughtfully (neighbour maps precomputed, no per-frame allocation), record the numbers. |

## Addendum (same pass, founder, verbatim)

> [Image #5] Named skills filter is not showing 6 stars. We do have 6 stars, just none as of the moment. I like the empty "Apex" /var/folders/lx/k6kw155s56d7l_crqplcn8nw0000gn/T/TemporaryItems/NSIRD_screencaptureui_oWujR5/Screenshot\ 2026-11-28\ at\ 6.08.52 AM.png before.

Screenshots saved: `~/gaia-archive/november-closeout-2026-11/founder-review/2026-11-28-pass3/` — `Screenshot 2026-11-28 at 6.08.23 AM.png` (Image #5: `/named/` header, filter chips `5★ · 4★ · 3★ · 2★ and below · Suite branch · Unique branch · Origin holders`, no 6★) and `Screenshot 2026-11-28 at 6.08.52 AM.png` (the earlier design's empty Apex plate: a grey seal, "Apex · 6★", "Unclaimed", "Six predicates, all at once").

| # | Item | Surface | Reading |
|---|---|---|---|
| 9 | 6★ filter with the empty Apex state | Named skills (`/named/`) filter chips | Add a 6★ chip. 6★ exists as a rank (Apex on the Suite branch, Impossible on the Unique branch) though no skill holds it today. Selecting it shows the empty state the founder liked: the unclaimed Apex plate ("Apex · 6★ · Unclaimed · Six predicates, all at once"), drawn in the stamped system and live (it fills itself if a 6★ ever lands). Rank names per `CONTEXT.md`. |
