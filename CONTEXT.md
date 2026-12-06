# Gaia

Gaia Skill Tree is an open, evidence-backed skill registry for agents. Capabilities are catalogued in a graph, awakened by real usage, and named to the contributor who first demonstrates them.

_See also: `PRODUCT.md` for audience, product purpose, and the design-principle / anti-reference / accessibility baseline. `DESIGN.md` for visual tokens and motion specs._

> **Resuming Yggdrasil IV after the 2026-10-27 graceful pause?** Read
> [`founder/handovers/archive/yggdrasil-iv/YGGDRASIL_IV_HANDOVER_2026-10-27.md`](founder/handovers/archive/yggdrasil-iv/YGGDRASIL_IV_HANDOVER_2026-10-27.md)
> first. It is written for a fresh orchestrator on any roster: original scope,
> binding doctrine, verified lane state with exact SHAs, open review findings,
> held human gates, evidence map, and ordered next steps. Nothing was merged to
> `main`, deployed, adopted or approved during the pause.

## Ecosystem intelligence responsibilities

Founder ruling (2026-10-26): **Gaia Frontier discovers. Gaia Meta evaluates. Gaia Steward maintains. Governance decides.** Frontier owns bounded external ecosystem discovery and challenger leads; Meta owns internal triage, appraisal and focused independent verification; Steward reacts to tree observations, independently verified challenges and authorized maintenance. Steward's targeted two-sided D8 monitoring remains valid, but it is not a general ecosystem crawler. Discovery and semantic matching never establish supersession or authorize canonical changes. Native capabilities without `SKILL.md` use a separate challenger-lead contract, not weakened skill intake. Authority: [locked founder ruling](founder/GAIA_FRONTIER_RULING_2026-10-26.md).

## Language

### Skill taxonomy (the categories)

**Basic (○)**:
A primitive, indivisible capability — the genome of every agent. In catalog section headers, write **Basics** verbatim.
_Avoid_: primitive, atomic skill, Atomic Basics, Unwired Basics, Pure / Undeveloped (as a section label — conflates the tier and stars axes).

**Extra Skill (◇)** _(legacy — Yggdrasil I taxonomy word; superseded under Yggdrasil II by **Fusion**)_:
A capability that emerged when two or more lower-tier skills fused. Under **Yggdrasil II** (2026-07-07), `Extra` retires as a taxonomy word; the structural role collapses into `type=fusion`. The 4★ Suite-branch rank is also named **Extra** (rank sense only, not taxonomy). In legacy catalog section headers, **Extras** verbatim.
_Avoid_: using "Extra Skill" as a taxonomy category (post-Yggdrasil II); composite skill, compound skill.

**Unique Skill (◉)**:
A 4★+ named skill on the **Unique branch** — a Named Skill that carries no `suiteComponents`, reaching high mastery through depth alone. Under **Yggdrasil II**, "Unique" is a valid **branch** word (progression path) rather than a `type` value; the Yggdrasil I structural meaning (`type=unique`) is retired. In catalog section headers, write **Uniques** verbatim.
_Avoid_: standalone skill, solo skill, graph-isolated singularities; treating "Unique" as a `type` value (post-Yggdrasil II).

**Ultimate Skill (◆)** _(legacy — Yggdrasil I taxonomy word; retiring under Yggdrasil II)_:
A high-complexity emergent capability. Historically the taxonomy word for `type=ultimate` starless nodes (0.5-prereq structural rule). Under **Yggdrasil II** (2026-07-07), `Ultimate` retires as a taxonomy word and becomes the **5★ rank name**; the structural role collapses into `type=fusion`. See § Taxonomy v6 (Yggdrasil II) below.
_Avoid_: legendary skill, top-tier skill, mythic, "Ultimate skill" in the taxonomy sense (post-Yggdrasil II).

**Fusion**:
The act of combining two or more skills into a single higher-complexity skill, formalised in the registry via `gaia fuse`. Under Yggdrasil II, every non-Basic starless node carries `type=fusion`; a fusion is any skill with ≥1 prerequisite.
_Avoid_: combination, merge, composition.

**Fusion (◇)** _(Yggdrasil II canonical — replaces Extra Skill and taxonomy-Ultimate)_:
The unified taxonomy label for starless nodes with `type=fusion` (any skill with ≥1 prerequisite). Replaces the Yggdrasil I trio `Extra` + `Ultimate` (taxonomy sense) + `Unique` (structural sense) with a single structural category. Ranks and branches live on named skills, not on the starless taxonomy. In catalog section headers, write **Fusions** verbatim (Yggdrasil II) or **Extras** verbatim (legacy Yggdrasil I copy).
_Avoid_: composite skill, compound skill, extra skill (post-Yggdrasil II).

### Taxonomy v6 (Yggdrasil II)

Ratified 2026-07-07 (`founder/handovers/archive/YGGDRASIL_II_RATIFICATION_2026-07-07.md`). Splits the single legacy `type` axis into two orthogonal axes.

**Type axis** (structural — starless only):
Values: `basic` (0 prerequisites) or `fusion` (≥1 prerequisite). Lives on starless nodes only. **Named skills have no `type` field** — they inherit via `genericSkillRef` walk (**Option D**). Simplifies both axes: starless is purely structural, named is purely progression.
_Avoid_: writing `type` on a named-skill frontmatter; using the legacy values `extra`, `ultimate`, `unique` on new nodes (bulk rewrite: `extra`→`fusion`, `ultimate`→`fusion`, `unique`→`basic`).

**Nomenclature — the "Skill" suffix** (Yggdrasil II): the proper-noun suffix "Skill" attaches to **rank** names only — **Extra Skill**, **Unique Skill**, **Ultimate Skill**, **Apex Skill** (e.g. "Ultimate Skill: garrytan/gsstack"). **Type** words stand bare: **Basic** and **Fusion** — never "Basic Skill" or "Fusion Skill". Types are structural categories, not ranks. The 1★–3★ shared-ladder rank words (**Awakened** 1★, **Named** 2★, **Evolved** 3★) are always written **star-qualified** as ranks ("2★ Named", "the Named rank") and never take a bare "X Skill" form — so **Named Skill** unambiguously denotes the claimed-skill entity (a contributor's implementation), never "a 2★ skill". Only the 4★+ branch ranks take the "Skill" suffix as rank phrasings.

**Branch axis** (progression — named only):
Values: `standard`, `unique`, `suite`. Derived at read-time by `computeBranch(named)` — **suiteComponents-presence decides membership first, then rank**: a Named Skill carrying `suiteComponents` is `suite` at **any rank** (from its 2★ push floor up); a Named Skill without `suiteComponents` is `standard` at 1–3★ and `unique` at 4–6★. `suiteComponents` is a **Named-Skill-only field, never present on the starless generic parent**. **Never declared on nodes; always computed.** *(The 4★ suite/unique ladder words + glyphs are a separate **decoration** gate — see Suite/Unique branch below — not a membership gate.)*
_Avoid_: writing a `branch` field to a node; treating branch as user-editable.

**Standard branch**:
1★ Awakened → 2★ Named → 3★ Evolved. The branch for skills **without** `suiteComponents` below 4★. A skill *with* `suiteComponents` is **Suite-branch from 2★** (see below), even while it shows these shared words below 4★.

**Unique branch**:
4★ Unique → 5★ Unique Ultimate → 6★ Unique Impossible. For skills that reach 4★+ **without** being a suite (the Named Skill carries no `suiteComponents`). `suiteRef` membership does NOT disqualify — a "world-renowned handoff skill" that happens to live inside a suite is still Unique. Standalone-prestige track. Impeccable is the archetype. Gates: 4★ = bucket Origin + TM ≥ 100 (A); 5★ = bucket Origin + TM ≥ 250 (S). "Bucket Origin" means the skill is the automatic, highest-merit Origin of its own generic bucket (META §4.1); there is no Origin requirement on fusion prerequisites (founder ruling 2026-10-30). 6★ Unique Impossible = provisional 5-predicate gate (Apex minus `directNestedSuiteGte1`).
_Avoid_: treating suite membership as automatically disqualifying from Unique.

**Suite branch**:
For Named Skills that carry `suiteComponents` — **branch = `suite` from the 2★ push floor upward, at any rank.** A suite is a suite the moment it's pushed (2★); evidence climbs it toward 4★. The **custom suite ladder (4★ Extra → 5★ Ultimate → 6★ Apex) and suite glyph (◆) render only at 4★+** — a suite-branch skill at 2★/3★ shows the shared rank word (Named / Evolved) and the plain glyph (◇). Membership is structural (`suiteComponents` present); the 4★ fork is a **decoration** gate earned by evidence, not a membership gate. Group-prestige track. 5★ gate preserved per #935 (Origin in `suiteComponents` + 5 A-graded origins in `suiteComponents` + TM ≥ 250). 6★ Apex Gate = the 6-predicate G7 set (preserved). *(2★/3★ suites gate on the normal per-star evidence progression; suite-specific gates begin at 4★.)*

**Ultimate** _(5★ rank name — Yggdrasil II)_:
The rank name for **every 5★ skill** across branches. Suite branch: **Ultimate**. Unique branch: **Unique Ultimate**. Intentional gacha-anchor collision — devs should associate "Ultimate" with "5★" universally. Replaces the Yggdrasil I rank name "Transcendent". Deprecates the Yggdrasil I taxonomy usage of "Ultimate" (see `Ultimate Skill` entry above).
_Avoid_: using "Ultimate" as a taxonomy word (post-Yggdrasil II); using "Transcendent" as a rank name (deprecated).

**Unique Ultimate** _(5★ rank name, Unique branch — Yggdrasil II)_:
The rank name for a 5★ Unique-branch skill. Renders alongside "Ultimate" in Suite branch copy; both are 5★.
_Avoid_: dropping the "Unique" qualifier in copy that references the Unique branch.

**Unique Impossible** _(6★ rank name, Unique branch — Yggdrasil II)_:
The rank name for a 6★ Unique-branch skill. Provisional 5-predicate gate; the branch distinction is ratified under Yggdrasil III (META.md §4.4); the 5-predicate gate itself stays provisional pending a follow-up RFC. Expected to be extraordinarily rare.
_Avoid_: using "Apex" for a Unique-branch 6★ (Apex is Suite-branch only, post-Yggdrasil II).

**Fusion structure**:
The `prerequisites` graph of a starless node — the fusion-recipe origin edges that produce a `type=fusion` skill. Distinct from `suiteComponents` (co-located sibling components of a Suite). Suite gates count origins in `suiteComponents`; Unique gates need only bucket Origin (no fusion-structure Origin).
_Avoid_: conflating fusion structure with suite components.

**`computeBranch(named)`**:
The read-time helper that reads the Named Skill's own `suiteComponents` (a **Named-Skill-only field**) and returns the branch label given the named skill's current level. It does **not** walk to the generic parent for branch — `suiteComponents` never lives on the starless node. (`generic.type` is accessed by the separate type-inheritance walk — **Option D** — not by branch derivation.) Lives in `src/gaia_cli/trustMagnitude.py`.
_Avoid_: reading `branch` from a node; caching the result across level changes.

**Option D** _(Yggdrasil II design choice)_:
The named-skill-type-by-inheritance rule: starless nodes carry `type`, named skills do not. Named skills inherit type via `genericSkillRef` walk. Named `suiteRef` does not affect branch derivation — branch is shaped by the Named Skill's own `suiteComponents` + rank/level. (`type` governs type-inheritance: named skills inherit the generic's `type` via this walk; it does not feed into branch computation.)
_Avoid_: adding a `type` field to `namedSkill.schema.json`.

**Meta Schema RFC** _(Series A — Yggdrasil)_:
The naming series for schema-type Meta Shifts that reshape the skill tree's structure or vocabulary. Yggdrasil I = original taxonomy establishment (2025, retroactive). Yggdrasil II = this ratification (2026-07-07). Future entries: Yggdrasil III, IV, ….
_Avoid_: inventing parallel schema-RFC names.

**TM Index** _(Series B — Trust Magnitude cadence)_:
The public-facing name for the Trust Magnitude scoring engine, versioned by calendar quarter. **TM Index (2026 Q2)** = the G7 Trust Taxonomy RFC (ratified 2026-06-16). **TM Index (2026 Q3)** = branch-aware formula rebuild; the Yggdrasil II dependency cleared at that ratification (2026-07-07), and Yggdrasil III subsequently ratified the branch-aware rank split (META.md §4.4). The G-series (G7, G8, …) is the internal engineering codename; **TM Index (YYYY QN)** is the public label.
_Avoid_: using the G-series codename in external docs or changelogs.

**Meta Shift**:
The umbrella term for any ratified change to the registry's meta-rules. Encompasses both Meta Schema RFCs (Yggdrasil series) and TM Index revisions.
_Avoid_: using "Meta Shift" for a non-ratified proposal; using it interchangeably with "PR" or "commit".

### Maturity (the level)

**Stars**:
A skill's verified maturity on a 0★ to 6★ axis, derived from evidence — never declared. Use "stars" for the axis itself.
_Avoid_: rank (the axis), level (the axis), tier (tier means the taxonomy above).

**Rank**:
The named label for a specific star value, valid only when paired with the name. Examples: "the Evolved rank", "the Apex rank". Never used as the axis name.
_Avoid_: using "rank" alone to mean stars; using "rank" as a verb (the verb is rank up).

The rank names, in order (Yggdrasil II, 2026-07-07): **Unawakened** (0★), **Awakened** (1★), **Named** (2★), **Evolved** (3★), **Extra** (4★ Suite) / **Unique** (4★ Unique branch), **Ultimate** (5★ Suite) / **Unique Ultimate** (5★ Unique branch), **Apex** (6★ Suite) / **Unique Impossible** (6★ Unique branch). The Yggdrasil I labels "Hardened" (4★), "Transcendent" (5★), and "Transcendent ★" (6★) are deprecated — Extra/Unique replace Hardened at 4★; Ultimate replaces Transcendent at 5★; Apex remains for 6★ Suite; Unique Impossible is the new 6★ Unique label. See § Taxonomy v6 (Yggdrasil II).

**Apex**:
Brand-voice shorthand for the **6★ Suite-branch** rank (post-Yggdrasil II, 2026-07-07). Pair with the rank symbol on first mention on a surface (e.g. `6★ Apex`); the bare word is reserved for hero / ceremonial copy and section endpoints (e.g. the Ascension Cycle terminus). Long-form documentation uses **Apex** in full. Under Yggdrasil II, Apex is Suite-branch-only — the 6★ Unique-branch rank is **Unique Impossible**.
_Avoid_: using "Apex" for any rank below 6★; using "Apex" for a Unique-branch 6★ (Yggdrasil II); "apex tier" as a synonym for the retired taxonomy word "Ultimate".

**Pure**:
Alternative descriptor for the Unawakened (0★) rank — used as a per-skill pill (e.g. `[0★ · Pure]` in tree renders) where a 0★ skill needs a one-word label distinct from "Unawakened." Strictly a stars-axis term; never used as a section header or as a tier synonym.
_Avoid_: "Pure skill" to mean a Basic-tier skill; "Pure / Undeveloped" as a section header (conflates the tier and stars axes).

**Rank up / Level up**:
Equivalent verbs for ascending one or more stars; both valid in copy. There is no self-promote CLI verb under Yggdrasil II — rank is assigned by canon curation, not by the contributor.
_Avoid_: upgrade, promote-up.

**Demote**:
The verb for dropping a skill back one or more stars when a demerit lands or evidence is retracted.
_Avoid_: downgrade, demote-down.

**Evidence Class** _(deprecated — see Evidence Type + Evidence Grade)_:
The legacy single axis that conflated *provenance* and *quality* into one letter: Class C (first sighting), Class B (reproducible, documented), Class A (battle-tested, peer-reviewed). Superseded under the #646 trust model by **Evidence Type** (where a demonstration came from) plus **Evidence Grade** (how strong it is). The field stays valid in the schema until the next major release, then is removed; new evidence should carry a Type and a Grade instead. **Warning:** Class A/B are *not* Grade A/B — never read one axis as the other.
_Avoid_: proof level, evidence tier; using Class for new evidence; equating Class letters with Grade letters.

### Evidence and trust (the trust model)

The #646 trust model splits the old single `class` letter into two orthogonal axes — **Evidence Type** (provenance) and **Evidence Grade** (quality) — and adds the skill-level **Overall Trust Grade**. These materialise in generated catalogs; they are computed by the build pipeline, never declared.

**Evidence Type**:
The provenance of one demonstration — *where* it comes from, not how good it is. Values are kebab-case and list-driven from `meta.json` `evidence.types` (initially `arxiv`, `repo`, `github-stars`), so new sources extend the list without a schema change. Always write the full phrase "Evidence Type"; never the bare word "type", which names the basic / fusion taxonomy field.
_Avoid_: reusing **Evidence Class** for provenance; "source class"; the bare "type" for provenance.

**Evidence Grade**:
The quality of one demonstration on an **S / A / B / C** axis — Platinum (S), Gold (A), Silver (B), Bronze (C) — derived from its **trust number**. A demonstration whose trust number falls below the C threshold is **ungraded**: on the record but counting toward no gate. The grade letters are deliberately distinct from the deprecated **Evidence Class** letters — Grade A ≠ Class A.
_Avoid_: equating Grade A/B with Class A/B; "evidence tier"; "proof grade".

**trust number**:
The internal score a grade derives from. It sits on the **Trust Magnitude** scale, which is unbounded (no 0–100 cap), and is graded via `meta.json` `evidence.gradeThresholds` (S ≥ 250, A ≥ 100, B ≥ 50, C ≥ 20, ungraded < 20; ratified 2026-06-18, TM Index (2026 Q2)). A single row's **Evidence Grade** uses the per-**Evidence Type** floors in `evidence.perRowGradeThresholds`. `meta.json` is the source of truth; this entry only mirrors it. An input to grading, **not user-facing** — surfaces show the grade it yields, never the raw number.
_Avoid_: showing the trust number in copy; "trust score" (the term is "trust number").

**Overall Trust Grade**:
A skill's *aggregate* standing — the accumulation of its individual **Evidence Grades** that establishes the capability "beyond reasonable doubt." Computed from the effective evidence inventory, including eligible generic-layer evidence inherited by a named skill; it materialises in generated catalogs (`named-skills.json`, `docs/graph/gaia.json`). Named frontmatter may also carry a hash-signed Trust Magnitude / Overall Trust Grade cache written only by `gaia dev calibrate-trust-magnitude`; generated catalogs reuse it only while the input hash matches, otherwise they recompute. Distinct from a single demonstration's **Evidence Grade**.
_Avoid_: hand-writing the cache or treating it as authoritative after its input hash changes; conflating it with one entry's Evidence Grade; "trust rating".

**Fusion Score**:
A skill's *structural* reading — how much distinct capability it composes, derived from canonical prerequisites, suite components, and origin structure. Ratified by Yggdrasil III as a **second, independent** scalar alongside **Trust Magnitude**: TM answers "how much evidence corroborates this?", Fusion Score answers "how much structure does this compose?". Informational in V1 — it gates no rank, no star, and no Trust Grade. Computed at build time in one Python authority and materialised only in generated projections; **never stored on a node** and never written to Named Skill frontmatter.
_Avoid_: calling it a trust number, a second grade, or a capability score; describing a high Fusion Score as "stronger evidence"; mixing it into a **Trust Magnitude** breakdown or the Trust Ledger; treating it as an **Evidence Type**, an **Evidence Grade**, a rank input, or an Apex predicate; storing it in a registry node.

**Fusion Score on the Hall of Heroes** _(ruling, 2026-09-03, supersedes the prior blanket exclusion)_: a clearly labeled Fusion Score readout — separate from the Trust Magnitude/grade display, never blended into it — is permitted on the Hall of Heroes. The original "or the Hall of Heroes" clause above was written at ratification time before any concrete design existed for the page; it was a placeholder caution, not a considered ban. The constraint that still applies is the one already stated: never presented as a trust number, second grade, or Apex predicate, and never merged into the Trust Magnitude breakdown itself.

**Repository Adoption Curve & S-Witness Quality** _(ruling, Issue #1705, 2026-09-03)_:
Under Yggdrasil III recalibration (#1705), `github-stars-own` scales via a logarithmic diminishing-returns curve: $\min(175, 35 \times \log_{10}(\max(1, \text{stars} / 10)))$, capped at 175 TM (below the 250 Grade S floor). Adoption alone can never satisfy Grade S without meaningful corroborating evidence. Additionally, the S-witness gate is hardened: an independent witness from `peer-review` must carry at least Grade A evidence quality (score ≥ 60.0 or effective grade S/A); weak Grade C community sentiment summaries or issue threads do not qualify.
_Rejected Alternative_: The Star Authority Multiplier proposed in #1665 was rejected because adoption must not multiply unrelated evidence channels; Trust Magnitude remains strictly additive across independent evidence rows.

**the Yggdrasil III number movement** (transitional copy rule):
Under Yggdrasil II, `fusion-recipe` structure was scored *inside* Trust Magnitude, so suites and fusions carried a large TM. Yggdrasil III fixed that row at 0 TM and reports the structure as **Fusion Score** instead — which is why published TM values fell for those skills while **no evidence row, star count, or rank was edited**. Any surface that shows a Fusion Score must say this plainly, so a returning reader cannot read the movement as a demotion.
_Avoid_: reporting the drop without the cause; the words "downgrade", "penalty", or "lost trust" for this movement; implying a skill became less capable; presenting Fusion Score as compensation or as points restored.

**rank tenure**:
How long a skill has held its current stars, derived from its timeline `rank_up` / `demote` events and rendered as "held the *[rank name]* rank since *[date]*." Computed, never stored. In copy always pair the word "rank" with the rank name (e.g. "the Evolved rank since 2026-03-01"); never write "rank" alone to mean the stars axis.
_Avoid_: "rank since" with no rank name; storing tenure on a node; "rank age".

**Verification levels**:
The states an evidence entry passes through, orthogonal to its grade: **unverified** (default), **verified** (confirmed by a 4★+ **Verifier**; `evidence.verified: true`), and **disputed** (`evidence.disputed: true`). Verification attests that a demonstration is *real*; grading measures how *strong* it is — the two never substitute for each other.
_Avoid_: treating "verified" as a grade; "verification stars" (verification is not on the stars axis).

### Rarity (the third axis — REMOVED)

**Rarity** was a legacy schema-defined axis on a scale of **common → uncommon → rare → epic → legendary**. It was originally intended as a third orthogonal axis alongside **tier** (Basic / Extra / Unique / Ultimate) and **stars** (0★–6★), but in practice it duplicated signal already carried by the other two axes and was never surfaced to users.

**Status: removed.** The field is gone from the schemas (`skill.schema.json`, `skillTree.schema.json`, `meta.json`), from every registry node and skill tree, from the generated mirrors, and from all CLI/MCP code paths (issue #356). Historical references survive only in `docs/archive/`, dated meta reports, and this notice. CI (`docs-cohesion.yml` Guard B) fails any new code-level rarity reference outside Arbor.

**Scope: Yggdrasil only.** The removal and the ban apply to the Yggdrasil skill-tree taxonomy: the registry schemas, nodes, named skills and skill trees, the site copy, agent skills, curation workflows and the CLI. They do not apply to Arbor (`registry/arbor/**`, `docs/graph/arbor/**`). Arbor projections are data, and they may carry the English word, for example a retrieval term taken from a skill description. Guard B does not scan Arbor paths for rarity (founder decision A2 on #2490, 2026-11-23).

_Avoid_: introducing **any** new reference to rarity in the Yggdrasil taxonomy: CLI output, docs, agent skills, review tables, or curation workflows. If you find yourself reaching for the word, you almost certainly want **tier** or **stars** instead.

### Contribution

**Named Skill**:
A canonical skill that has been claimed by a real contributor with Class C evidence or better; reaches 2★ at the moment of naming. Contributor names render in **honor red**.
_Avoid_: claimed skill, owned skill.

**Origin Contributor**:
The contributor whose qualified Named Skill holds current Origin in a generic bucket. Origin is **automatic** (`META.md` §4.1): only Named Skills published at **2★+** compete, by published level then Trust Magnitude, never by chronology or by hand (`gaia dev update-named --origin` refuses). Every eligible contender tied at the top holds Origin; if none qualifies the bucket has no Origin. Frozen skills use their stored level and locked Trust Magnitude and grade without bypassing eligibility. A challenge alone never transfers or vacates Origin; eligibility or merit must change. Historical attribution remains permanent as **source attribution**: frontmatter `origin` is historical, non-authoritative attribution of where a skill came from, and builds never rewrite it to assign current Origin. No change log of past Origin holders is kept.
_Avoid_: owner, author, creator.

**Support Skill**:
A skill that exists to support other skills (for example an installer, setup or framework-upgrade helper). It is not a Named Skill and holds no rank: it is an unranked **support piece** in `registry/support/components.json`, pinned to a commit, that must name at least one registered skill it supports, or it is removed (`META.md` §4.1, founder rulings 2026-11-30 and 2026-12-01, #2527 HOLD-047). It installs with the skill it supports and never competes for Origin. Written only by `gaia dev support migrate|add|rm`; `gaia dev support list` lists them. The earlier `supportSkill: true` mark on Named Skills is retired.

**Named Contributors**:
The collective noun for contributors who hold one or more Named Skills — used as a page-level heading (e.g. on the Hunter's Atlas) and in product copy when referring to the cohort. Per-skill attribution remains **Origin Contributor**; one Origin Contributor per skill, many Named Contributors across the registry.
_Avoid_: claimers, owners list, top namers, leaderboard.

**Promote**:
The brand-voice concept of a skill ranking up on the verified-maturity axis, gated by evidence. **Rank up** or **level up** are the visitor-facing verbs. Under Yggdrasil II there is **no self-promote CLI verb** — rank is assigned by canon curation (dev-gated), not by the contributor. (`gaia promote` was retired in the Ygg II CLI alignment.)
_Avoid_: lift, advance, self-promote.

**Propose**:
The CLI action (`gaia propose`) that submits an implementation of a canonical skill as a named PR for review.
_Avoid_: submit, request, claim.

### Registry mechanics

**Starless**:
The collective term for generic skill references — rank-less taxonomy nodes that carry no stars of their own. Stars belong only to a starless ref's named-skill implementations (its "children"); a starless ref's *effective rank* is the top star among its named variants. A starless ref also holds the shared, capability-level (Class A / academic) evidence pool that every named child inherits; named skills add their own implementation-specific evidence on top. Whenever a starless reference is shown in UI or copy it renders as *generic* in italic, greyed-out styling — "generic" is retained as the technical descriptor, "starless" is the brand / collective noun.
_Avoid_: giving a generic skill reference its own stars, level, or tier; "leveled generic", "ranked reference".

**Registry**:
The canonical, maintainer-reviewed graph of all skills (`registry/gaia.json`). Public, versioned, evidence-backed.
_Avoid_: database, catalog, index.

**Intake**:
Draft skill batches submitted by `gaia push` and held in `registry-for-review/` until reviewed.
_Avoid_: queue, draft pool.

**Skill Tree**:
A user's personal projection of the registry, showing which skills they have demonstrated, at what stars, in which repository.
_Avoid_: profile, dashboard, scorecard.

**Possessive naming:** `My Skill Tree`, `Your Skill Tree`, and a person's named `Skill Tree` are natural references to this same personal projection, not distinct brands. Prefer the complete **Skill Tree** noun over an abbreviated `My Tree` in new UI copy; existing `Your Tree` nav copy can be reviewed at its own design gate. This terminology does not change the registry or its evidence/rank rules.

### Registry Management

**Programmatic-First Policy**:
The registry is programmatically managed. Manual edits to JSON files in `registry/nodes/` are deprecated for all meta-shifts. AI agents and human contributors must use the Gaia CLI to ensure timeline logging, timestamping, and schema integrity.

- **Merge**: Use `gaia dev merge` to fuse canonical nodes.
- **Split**: Use `gaia dev split` to divide capabilities.
- **Add**: Use `gaia dev add` to create new canonical or named skills.
- **Evidence**: Use `gaia dev evidence` to support rank-up claims.
- **Assemble**: The `registry/gaia.json` file is a generated artifact; never edit it.

_Avoid_: manual JSON patching, direct `gaia.json` edits, untracked schema shifts.

**Transparency Mandate** (the other half of Programmatic-First):
**Every event is on the record.** No rank change — demotion, promotion, fusion,
or evidence update — may be untracked; each must leave an auditable **timeline
event** so a skill's history tells the whole truth. A demotion that silently
lowers a star without a `demote` event is a transparency failure, not a cosmetic
one. This is a *mindset*, not just a rule: prefer the CLI precisely because it
logs the event for you, and never hand-lower a level without recording why. The
**Transparency Gate** (`scripts/validate_timelines.py`, run in `gaia dev validate`
and release CI) enforces it — every user-tree timeline must explain its skill's
current rank, or the build fails.

## Relationships

_Yggdrasil II (2026-07-07) updates these relationships. Legacy Yggdrasil I copy retained where still accurate._

- A **Basic** (`type=basic`, 0 prerequisites) fuses with other Basics to produce a **Fusion** (`type=fusion`, ≥1 prerequisite). Legacy Yggdrasil I called these "Extras".
- A **Fusion** can fuse with other Fusions to produce a more complex Fusion.
- A named skill lives on one of three **branches** (derived, never declared): **Suite** (carries `suiteComponents`, from 2★ up — suite ladder words appear at 4★+), **Unique** (4★+ non-suite; the Yggdrasil I "Unique" tier now lives here as a *progression path*), or **Standard** (no suite, below 4★). Every named skill starts at 2★ — on **Suite** if it carries `suiteComponents`, else **Standard**.
- A skill becomes a **Named Skill** at 2★, attaching it to its **Origin Contributor**.
- Every star above 1★ requires graded evidence — an **Evidence Grade** (the deprecated **Evidence Class** axis it replaces). Ranking up gates on **Trust Magnitude** (TM Index (2026 Q2)); the legacy per-star **Evidence Floor** column is retired under Yggdrasil II.
- The **Registry** is the canonical graph; a **Skill Tree** is one user's view of that graph.

## Example dialogue

> **Dev:** "Karpathy demonstrated `/autoresearch` — does that make it a Named Skill?"
> **Maintainer:** "It does, but only after `gaia propose` lands with Class C evidence or stronger. Until then it sits in **Intake**. Once accepted, Karpathy becomes the **Origin Contributor** and the skill ranks up to **Named** (2★)."
> **Dev:** "And if `/autoresearch` climbs to Ultimate rank, the same contributor stays attached as it climbs?"
> **Maintainer:** "The source attribution stays attached, even at 6★. Current Origin is automatic: if another implementation reaches higher merit (level, then Trust Magnitude), the build gives Origin to it, and tied top contenders share it. A challenge alone cannot remove it."
> **Dev:** "Can two fusion skills fuse into a new fusion?"
> **Maintainer:** "They can. Fusion isn't restricted to basics-only; a `fusion`-type skill can compose with another and the result is still `fusion` by **type**. Where it lands on the star axis — 4★ **Extra**, 5★ **Ultimate**, 6★ **Apex** (Suite branch) — is a **rank** question, decided by Trust Magnitude at curation, not by the type."

## Flagged ambiguities

- "Rank" was used loosely as both the axis name and the label name. Resolved: **stars** is the axis (0★–6★); **rank** is only valid as a noun paired with the rank name (e.g. "the Apex rank").
- "Level" was used loosely for both stars and the taxonomic categories (Basic/Extra/Unique/Ultimate). Resolved: stars is the maturity axis; **type** (`basic` / `fusion`) is the structural taxonomy (Yggdrasil II); named-skill progression is captured by the derived **branch** axis (`standard` / `suite` / `unique`). "Level up" as a verb is fine and is synonymous with **rank up**.
- "Claim" is retired brand voice. Starless (generic) skills no longer carry a rank, so there is no "unclaimed Ultimate" to claim — everything is simply a **skill**. The canonical CLI action for submitting an implementation is `gaia propose`.

---

## Brand voice

> _Evidence. Permanence. Craft._

These terms govern public surface copy and visual nomenclature on the Hunter's Atlas redesign. They sit on top of the domain glossary above — never replacing canonical terms, only adding fantasy-register synonyms where they carry voice.

### Lane and stance

**Hunter's Atlas**:
The working name for the Gaia visual design lane — a sacred-atlas × Solo-Leveling guild-registry stance. Carries ledger-faithful seriousness in typography and ceremoniousness in motion; carries main-character-energy through verbs around honors.
_Avoid_: Pokédex, RPG site, game UI, anime UI.

**Half-Merged Voice**:
The brand-voice register chosen for Hunter's Atlas — truthful primary labels (Registry, Skill Tree, Contributors) carry the page; fantasy verbs (claim, ascend, name, fuse, bond) and ornamental section titles (Hall of Heroes, Initiate's Rite, Ascension Cycle, The Codex) carry the swagger.
_Avoid_: Overt guild voice (over-commits to fantasy), Atlas-mostly voice (under-commits).

### Brand-color roles (sit on top of DESIGN.md tier/rank tokens)

**Honor Red**:
The role token for contributor handles wherever they appear (`#ef4444`). The single most load-bearing brand-accent color besides apex gold. Never used decoratively.
_Avoid_: contributor red, name red.

**Apex Gold**:
The role token for the 6★ Apex tier, Ultimate accent moments, the Diamond Seal mark, and other apex affordances (`#fbbf24`, deepening to `hsl(45,100%,45%)` at fringes per `drawNodeVI`). Never used as a decorative accent on lower tiers.
_Avoid_: Ultimate gold, accent gold.

### Nomenclature decisions

**Registry vs. HUD**:
"Registry" is the canonical user-facing label for the public skill graph and any view of it (nav anchor, dialog title, copy). "HUD" is **internal-only** — retained as a synonym in code (`hud-toggle.js`, `hud-trigger` CSS class, internal docs) but never surfaced in UI copy. When the visitor flips the hero into the immersive constellation/canvas mode, the toggle is labelled **Field view** (chip: `⇄ Field view`), not "HUD". The two terms are interchangeable in commit messages and source comments; only "Registry" / "Field view" appear in user-visible copy.
_Avoid_: "View as HUD", "HUD mode", "Heads-up display" in user-facing text.

### Surfaces

**The Diamond Seal**:
The brand mark — a diamond outline framing a serif "G". Used in nav, favicon, OG cards, and at the centre of every plaque. Distinct from the apex tier glyph ◆ (the seal is rotated to square-on-point and contains a letterform).
_Avoid_: the logo, the icon (use "the mark" or "the Diamond Seal").

**Hall of Heroes**:
The public-facing section showcasing the top contributors and their named skills. Ranks contributors by stars then origin date. Renders one plaque per featured contributor.
_Avoid_: Top contributors, Named contributors section.

**The Initiate's Rite**:
The three-command setup flow (`pip install gaia-cli` → `gaia init` → `gaia scan`) styled as a ceremonial inscription rather than a how-to. Lives in Path A of the Two Doors home.
_Avoid_: Get started, Quickstart, Onboarding.

**Bond your agent**:
The brand-voice label for the MCP-install moment, where a contributor's AI agent links to the registry.
_Avoid_: Connect MCP, Add Gaia to your agent.

**Browse named skills**:
The catalog of named skills reachable from the home page (and via `Browse named skills →`). Rows carry the rank glow on hover and open the skill's plaque. Starless (generic) skills are unranked, so there is no "claim" action and no "Ultimate" as a claimable noun — every row is simply a skill.
_Avoid_: Available Ultimates, unclaimed Ultimates, Open Ultimates, Ultimate marketplace, Claim →.

**Ascension Cycle**:
The lifecycle diagram showing how a contributor's skill travels from Register → Scan → Rank up → Name → Fuse → Apex. Replaces the old "Skill Lifecycle" arrow flow.
_Avoid_: Skill lifecycle, Progression flow, Workflow.

**The Codex**:
The renamed `how-we-do-things.html` companion page — long-form documentation of governance, evidence policy, and contribution rules. Reskinned in Scholar's Plate.
_Avoid_: How We Work, How we do things, Documentation.

**Your Tree**:
The visitor's personal skill-tree projection (canonical term **Skill Tree**; "Your Tree" is its second-person label in nav and dialogs).
_Avoid_: My Tree, Profile, Dashboard.

### Render-artifact names (exact spelling and capitalisation)

These are the user-facing names for every render output. Copy must match verbatim; the `## Banned synonyms` section below lists every drift to avoid.

| Artifact | Canonical name | Definition |
|---|---|---|
| Public registry surface as a whole | **Hunter's Atlas** | The whole site experience. Short form "Atlas" only in nav / subheaders. |
| Canonical 3D view (button + data) | **Registry** | The button label that opens the 3D canvas, and the data layer (`registry/gaia.json`). Not a synonym for Atlas. |
| Full-viewport overlay of the Registry | **Field view** | The toggle label (`⇄ Field view` / `⇄ Exit field`). "HUD" is internal-only (code class names like `.hud-trigger`, files like `hud-toggle.js`) and never surfaces in copy. |
| Markdown projection of the graph | **Tree** | The downloadable `tree.md` and per-user `skill-tree.md`. The DAG view inside the Named Skills Explorer is qualified as **"Tree view"** to avoid collision. |
| Home-page top-contributor track | **Hall of Heroes** | Horizontal scroller of plaques. |
| Home-page 0★→6★ journey diagram | **Ascension Cycle** | The one catalog-shaped surface that intentionally reads ascending (low-to-high). Carries `data-pattern="journey"` so future linters don't auto-flip its direction. |
| Long-form reference page | **The Codex** | `/codex.html`. |
| Browse-all named-skills section | **Named Skills Explorer** | Filterable surface on the home page with three view modes: **Tile / List / Tree**. |
| Card-shaped skill render | **Plaque** | Variants: `--mini` (HoH track), `--tile` (explorer grid), `--row` (explorer list), `--detail` (modal hero), `--settled` (profile trophy), `--og` (1200×630 social card). |
| Personal projection of the Registry | **Skill Tree** (or **Your Tree** in second-person copy) | Already defined above; cross-listed here for completeness. |

### Artifacts

**The Plaque**:
The evidence-based visual artifact a contributor earns when a skill is named. Renders in three priority modes — **Priority D** the animated naming reveal (plays once when a skill is named, settles into a static plate), **Priority B** the contributor profile page surface, **Priority C** the OG share card. All three are one design language at different resolutions and motion states.
_Avoid_: badge (specifically misleading — README badges were dropped from scope), card, trophy.

**The Naming Reveal**:
Priority D of the plaque — the moment of being named, rendered as a Solo-Leveling-style ascension cinematic: graph zooms to the node, gold ink pours into engraving, contributor handle resolves in honor red, stars ignite one at a time, settles into a static plate.
_Avoid_: Award animation, Level-up animation.

**Two Doors**:
The home-page IA pattern — a forked path pair (**Path A — Human**: connect a repo and browse; **Path B — Agent**: delegate to an AI agent) that splits the page into two parallel columns reconverging at Hall of Heroes. The visitor picks a door within 10 seconds; both lead to the canonical registry.
_Avoid_: Dual CTA, A/B paths, "Claim an Ultimate".

### Verbs (use in copy)

| Verb | Brand-voice gloss | CLI equivalent |
|---|---|---|
| **Rank up · Level up** | Ascend one or more stars on the verified-maturity axis | (no CLI verb — rank is assigned by canon curation, not self-promoted) |
| **Demote** | Drop a skill back one or more stars (demerit or retracted evidence) | (no CLI verb yet) |
| **Name · Be named** | The 2★ moment a skill claims its Origin Contributor; uses honor red | `gaia push` (when accepted) |
| **Fuse** | Combine two or more skills into a higher-complexity skill | `gaia fuse` |
| **Propose** | Submit an implementation of a canonical skill as a named PR | `gaia propose` |
| **Ascend** | Reach Apex (6★, Suite branch) or Unique Impossible (6★, Unique branch) | (no CLI verb — assigned by curation when the 6★ gate passes) |
| **Bond** | Link an AI agent to Gaia via MCP | `gaia dev mcp` install flow |
| **Register** | First connect a repo to Gaia | `gaia init` |
| **Scan** | Detect demonstrated skills in a repo | `gaia scan` |
| **Install** | Add a Named Skill to a local skills directory | `gaia install` / `gaia skills install` |
| **Open** | Reveal an artifact (the Registry, the Tree, a Plaque) | (UI-only verb; no CLI equivalent) |

## Codebase Architecture

The codebase is structured as a polyglot monorepo containing multiple key contexts, separating core database operations (Registry and Python CLI) from client integrations (npm CLI wrapper and the stdio Model Context Protocol server).

For a detailed folder-by-folder mapping of components, boundaries, and scopes, refer to the [CONTEXT-MAP.md](file:///Users/marcotiongson/Documents/gaia-skill-tree/CONTEXT-MAP.md) at the root of the project.

### Core CLI Design
The Python core CLI (`gaia`) leverages a dynamic command discovery system. Instead of maintaining a monolithic dispatch file, individual subcommands (like `init`, `scan`, `install`, and `dev`) are isolated modules inheriting from a shared `Command` contract.

Mutating registry operations are grouped within the developer subpackage `gaia_cli.commands.dev/` (`evidence`, `verify`, `merge`, `rename`, `calibrate`, `list`, `build`, `audit`, `timeline`, `named`).

### Generated Artifacts (Class P / Class S)

The codebase produces two categorically different classes of generated files; the distinction governs storage policy.

**Class P (pipeline-internal artifacts):**
Regenerated from `registry/nodes/` + `registry/named/` by `gaia dev docs`. Consumed by Python tooling and the wheel-build pipeline; never served to a browser at runtime. Members: `registry/gaia.json`, `registry/named-skills.json`, `registry/gaia.gexf`, `registry/gaia.svg`, `registry/layouts_3d.json`, `registry/real-skills.{json,md}`, `base_gaia.json`, and the bundled snapshot under `src/gaia_cli/data/registry/`. Storage: **gitignored**. Bundled into PyPI wheels at vX.Y.0 minor releases via the "Bundle fresh registry snapshot" step in `publish-pypi.yml`.

_Avoid_: tracking Class P in git (manufactures merge conflicts on every PR touching source); editing Class P by hand (always derived).

**Class S (site-served artifacts):**
Files inside `docs/` that browsers fetch at runtime or that GitHub Pages serves as downloads. Members include the four graph mirrors under `docs/graph/` (`gaia.json`, `named/index.json`, `gaia.gexf`, `gaia.svg`) alongside the regular content files (`docs/**/*.html`, `docs/css/*`, `docs/js/*`, `docs/og/*`). Storage: **tracked in git.** The deploy substrate is git → GitHub Pages → `gaiaskilltree.com` from `main:/docs`; whatever lives there at any moment IS the live website.

_Avoid_: gitignoring Class S (deletes the live site at next Pages publish); editing the graph mirrors by hand (regenerated; hand-edits get overwritten on next `gaia dev docs`).

**Rule of thumb:** if browsers fetch the file at runtime, it's Class S. If only `gaia` tooling reads it, it's Class P.

### Badge Artifacts (Class S — recurring footgun history)

`docs/badges/` is Class S: `docs/badges/_assets/<handle>/` SVG trees and `docs/badges/registry.json` are tracked in git and served by the site. `scripts/generateBadges.py` regenerates them; `scripts/build_docs.py::build_badges()` does the committed rmtree+copytree swap.

**Redaction invariant:** 2★+ contributors get badge directories; 1★ (Awakened/pre-named/demoted) contributors do NOT — no `_assets/<handle>/` dir, no `registry.json` entry. Single source of truth: `src/gaia_cli/redaction.py::is_redacted()`. Enforced by `scripts/validate_redaction.py` and the post-write backstop in `build_docs.py`.

**Sanity guard (PR #818, 2026-06-24):** `build_badges()` aborts with `RuntimeError` when the regenerated contributor count drops below 70% of the committed count (`generated < committed * 0.7`). This prevents the recurring auto-sync wipe where a stale Class P snapshot in CI produces ~0 contributors and `rmtree+copytree` replaces 31 real contributors with nothing. The guard fires in `--check` mode too (surfaces as drift rather than silently passing).

**Recurrence history (do not repeat):** the wipe occurred three times (v5.1.2, merge of PR #815, v5.1.4) — each triggered by `sync-artifacts.yml` running `build_docs.py` on a push to main where CI's `registry/named-skills.json` (Class P, gitignored) was stale. The sanity guard is the permanent fix; do not remove the 0.7 threshold without a replacement guard.

_Avoid_: removing or lowering the contributor-count sanity guard; running `build_badges()` against a freshly-checked-out repo without first running `generateNamedIndex.py` (which regenerates Class P).

### MCP Server Management
The Model Context Protocol (MCP) server enables AI agents (such as Claude Code and Cursor) to interact with the registry. It supports:
- **Daemonization:** Running in the background detached via a lightweight Node.js daemon process manager (`daemon.ts`) controlled via `~/.gaia/mcp.pid`.
- **Configuration Merger:** Gracefully merging system-wide configuration (`~/.mcp.json`) and local directory config (`./.mcp.json`) with local overrides.

---

## Release Channels

Gaia ships on three channels, derived automatically from the Conventional-Commit
type of each merge to `main`. The version bump determines the channel:

| Channel | Bump | Trigger (merge commit) | Where it lands |
|---|---|---|---|
| **Production** | major | `feat!:` / `fix!:` / `BREAKING CHANGE` | GitHub Release (marked **latest**) **and published to PyPI** |
| **Beta** | minor | `feat:` | GitHub **pre-release** only |
| **Canary** | patch | anything else (`fix:`, `chore:`, `docs:`, …) | GitHub **pre-release** only |

- **PyPI is production-only.** `pip install gaia-cli` always resolves to the
  latest **Production** (major) release. Beta and canary are installable from
  their git tag/source but never reach PyPI by default.
- The channel is decided in `.github/workflows/sync-artifacts.yml` (every merge
  to `main` bumps, tags, and creates a channel-labelled GitHub Release). Production
  merges additionally dispatch `publish-pypi.yml`.
- **Manual publish:** Actions → *Publish gaia-cli to PyPI* → Run workflow, picking
  a `v*` **tag** to build from (publishes whatever version is in `pyproject.toml`
  at that tag; idempotent via `skip-existing`). A branch ref is refused.
- **Publish gates:** `publish-pypi.yml` uploads only from a `refs/tags/v*` ref, and
  only after its own full Python test job (mirroring `release.yml`) passes. Events
  that can reach it: the major-bump dispatch above, a manual tag dispatch, and the
  legacy push of a `v*` tag by a human or PAT. While that legacy trigger stays, a
  hand-pushed Beta or Canary tag can still reach PyPI once its tests pass;
  whether to keep it is an owner decision.
- Because the channel keys off the **merge commit message**, only a breaking-change
  commit (`!:` or `BREAKING CHANGE`) cuts a Production/PyPI release. Use `feat:` for
  Beta and ordinary types for Canary.

Copy rules: write the channel names capitalised — **Production**, **Beta**,
**Canary**. Do not coin synonyms (`stable`, `nightly`, `edge`, `RC`).

---

## Banned synonyms

Single source of truth for CI grep. Any term below appearing in user-facing copy (`docs/**.html`, `docs/js/`, `docs/css/`, generated artifacts under `docs/`, `scripts/generate*.py`, `src/gaia_cli/`) fails the lint. Alphabetised.

- `apex tier` (as taxonomy-Ultimate synonym) — the old "Apex is stars-axis, Ultimate is taxonomy-axis" rule retires under Yggdrasil II. **Ultimate is now the 5★ rank name; Apex is the 6★ Suite-branch rank name.** Never use "apex tier" as a taxonomy synonym.
- `Atomic Basics` — section label; use **Basics**
- `Atomic skill` / `atomic skill` — tier synonym; use **Basic**
- `Basic Skill` (as a type term) — the "Skill" suffix is a rank-word convention; the `type=basic` label stands bare. Use **Basic**.
- `card` — for plaque; use **Plaque**
- `claimers` — collective noun for contributors; use **Named Contributors**
- `claimed skill` — use **Named Skill**
- `common` — never a **tier** or **rank** name (it was a rarity-axis value; see Rarity section above — never surfaced in user-facing copy)
- `composite skill` / `compound skill` — for Fusion; use **Fusion** (Yggdrasil II) or **Extra Skill** (legacy)
- `Connect MCP` / `Add Gaia to your agent` — MCP install copy; use **Bond your agent**
- `dashboard` / `profile` (as skill-tree synonym) — use **Skill Tree** or **Your Tree**
- `database` / `catalog` / `index` — for Registry; use **Registry**
- `Gaia Registry` / `Gaia registry` / `Gaia Skill Registry` (any `Gaia` + `registry` construction, any capitalization) — "Gaia" + "registry" together always reads as a proper noun and none of these are the product name; the product is **Gaia Skill Tree**, the org is **Gaia Research**. `registry` alone (no "Gaia" prefix, e.g. "the registry", "a registry", "registry schema") is fine — it is the plain data-layer common noun. Use **Gaia Skill Tree** for headline/title/OG copy, **the registry** for the data-layer descriptive sense, **the Gaia Skill Tree registry** where the proper noun genuinely needs naming (there "Gaia Skill Tree" is the proper noun and "registry" is the common noun following it). (Issue #1258)
- `Documentation` / `How we do things` / `How We Work` — page name; use **The Codex**
- `Extra skill` / `type=extra` — legacy Yggdrasil I taxonomy word; use **Fusion** / `type=fusion` (Yggdrasil II)
- `Field view` is the **only** user-facing label for the immersive canvas toggle — banned alternatives: `View as HUD`, `HUD mode`, `Heads-up display`, `Open HUD`, `Constellation view`
- `Fusion Skill` (as a type term) — the "Skill" suffix is a rank-word convention; the `type=fusion` label stands bare. Use **Fusion**.
- `fusion magnitude` / `composition score` / `structure score` — for the Yggdrasil III structural scalar; use **Fusion Score**. `fusion magnitude` in particular names the *retired* Yggdrasil II term for the same structure scored inside Trust Magnitude — reusing it re-implies the coupling Yggdrasil III removed.
- `fusion trust` / `structural trust` / `second trust score` — Fusion Score is not trust in any sense; use **Fusion Score** and say **structural** where the contrast is needed
- `G7` / `G8` (in external / public docs) — use **TM Index (2026 Q2)** / **TM Index (2026 Q3)**; the G-series is internal engineering codename only
- `Get started` / `Quickstart` / `Onboarding` — setup copy; use **The Initiate's Rite**
- `graph-isolated singularities` — for Unique section; use **Uniques**
- `Highest Tier: common` — broken stat label; emit the rank name or `—`
- `legendary` / `legendary skill` — banned synonym for **Ultimate** rank (it was a rarity-axis value; the axis is removed)
- `leaderboard` (as Hall-of-Heroes synonym) — use **Hall of Heroes**
- `Level lifecycle` / `Progression flow` / `Workflow` — diagram name; use **Ascension Cycle**
- `mythic` — banned synonym for Ultimate
- `owners list` — collective; use **Named Contributors**
- `owner` / `author` / `creator` — for Origin Contributor; use **Origin Contributor**
- `Pokédex` / `RPG site` / `game UI` / `anime UI` — brand-stance violations
- `primitive` — for Basic; use **Basic**
- `Pure / Undeveloped` — section label that conflates tier and stars axes; section header is **Basics**, and a 0★ skill can carry the **Pure** pill inline
- `Pure skill` — as tier synonym; "Pure" is only a 0★ stars-axis descriptor
- `rank` / `level` / `tier` — when used alone to mean the **stars axis** (these are reserved for the rank-name label, the verbs, and the tier taxonomy respectively)
- `rarity` / `Rarity` / `rare` / `epic` / `uncommon` — the rarity axis is removed (see Rarity section above). Do not introduce new references in CLI copy, docs, agent skills, or curation workflows. The ban covers the Yggdrasil taxonomy, not Arbor (`registry/arbor/**`, `docs/graph/arbor/**`).
- `Skill lifecycle` — diagram name; use **Ascension Cycle**
- `standalone skill` / `solo skill` — for Unique; use **Unique Skill**
- `Top contributors` / `Named contributors section` — section; use **Hall of Heroes**
- `top namers` — collective; use **Named Contributors**
- `top-tier skill` — banned synonym for Ultimate
- `Transcendent` (as rank name) — deprecated under Yggdrasil II; use **Ultimate** (5★ Suite) / **Unique Ultimate** (5★ Unique)
- `Transcendent ★` (as rank name) — deprecated under Yggdrasil II; use **Apex** (6★ Suite) / **Unique Impossible** (6★ Unique)
- `trophy` (as plaque synonym in copy) — use **Plaque**
- `Ultimate skill` (in the taxonomy sense — post-Yggdrasil II) — "Ultimate" is now a 5★ rank name only; the taxonomy word retires. Use **Fusion** for the structural role.
- `Undeveloped` — pejorative; not in vocabulary
- `Unwired Basics` — section label; use **Basics**
- `upgrade` / `promote-up` — for rank-up verb; use **Rank up** or **Level up**
