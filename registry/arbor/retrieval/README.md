# Arbor retrieval index

The Tree publishes [`gaia.skill-index/v2`](../contracts/skill-index.schema.json)
at `docs/graph/arbor/skill-index.json` (public path `/graph/arbor/skill-index.json`).
`gaia dev docs` builds it from a freshly generated `registry/named-skills.json`
(Class P) and this directory's `expansions.json`, as its own build step
(`arbor-skill-index`), so a failure there never blocks Arbor replay, edges or
runtime publication. This artifact contains no `invocation`, deny list, consumer
installability assessments, relevance floor, or floor calibration. The legacy
`installable`/`unreachable` fields reflect link shape and registry metadata, not
verified installability. Missing or stale expansions leave a skill indexed on
its original fields; stale rows have `retrieval.stale: true` and no expansion
phrases or terms.

`sourceRevision` is a content-addressed named-corpus revision, not a Git commit.
It equals `sourceDigest`: `sha256:` plus the SHA-256 of the same normalized input.
The input is compact, ASCII-escaped JSON sorted by object key, containing the
latest declared `updatedAt` day and the deduplicated named rows sorted by ID in
their classified or unclassified group. Only builder-consumed skill fields and
the two consumed link fields are included. The projection generation clock,
other fields, and the expansions themselves are excluded from this **named**
revision. Changes to used expansions still change the artifact and are checked
byte for byte. `generatedAt` is midnight UTC of that latest declared day, not
build, publication, or consumer acquisition time. It is a calendar-day stamp,
so by design it can be up to one UTC day ahead of the wall clock: a curator
east of UTC writes their local date, which the future-date rule below accepts
up to UTC+14. Consumers must not read it as a build time.

**Required named fields.** `registry/schema/namedSkill.schema.json` requires
`name`, `contributor` and a `description` of at least 10 characters, so the
contract keeps them required and non-empty. The builder never invents a value:
a record missing or emptying one of them stops the build with an error naming
the skill id.

**Future dates.** A record whose `updatedAt` is later than the current date in
every time zone would make `generatedAt` claim a future day. The CLI stamps
`updatedAt` with the curator's local date, so the comparison is against the
date in the furthest-ahead zone (UTC+14), not UTC: a curator east of UTC is
never flagged for a date their own CLI wrote. Such a record is flagged by name:
`gaia dev docs --check` and the standalone `check` fail, and `build` / `gaia dev
docs` warn. Dates are validated first, so a malformed one is reported with its
skill id. The flag never changes the bytes.

**Drift gating.** `gaia dev docs --check` treats the index like the named mirror
(`docs/graph/named/index.json`, `evaluateNamedIndexFreshness`). Routine drift is
warn-only: only per-skill `trust.trustNumber` / `trust.grade` and the values
derived from named records (`generatedAt`, `sourceDigest`, `sourceRevision`)
moved. Structural drift is a hard failure: a skill added or removed, any change
to text, tags, links, level, expansions, terms, stats or the schema envelope.
`gaia dev docs` (write mode) always republishes the exact bytes.

**Identity artifact.** The same step and the same normalized input also publish
`docs/graph/arbor/identity.json` (`gaia.arbor-identity/v1`), whose `sourceRevision`
and `generatedAt` equal this index's. See the identity section of
[`../README.md`](../README.md#identity-artifact); `build` and `check` below cover
both files.

```sh
python scripts/buildArborSkillIndex.py plan
python scripts/buildArborSkillIndex.py plan --projection /path/to/named-skills.json
python scripts/buildArborSkillIndex.py build
python scripts/buildArborSkillIndex.py check                          # read-only, exact bytes
```

All three print `Input: <label> (sha256 <12 hex>)` on stderr. Without
`--projection` they regenerate a fresh candidate with the Tree's own
`generateNamedIndex.py` (`--no-frontmatter-sync`, scratch directory, about
seven seconds, needs the assembled `registry/gaia.json`; run `gaia dev docs` if
it is missing), exactly the input `gaia dev docs` uses. They never trust the
gitignored Class P cache: an mtime comparison cannot see a deleted record.

**Which check gates CI.** The standalone `check` is strict: it compares exact
bytes and fails on any drift, routine trust/date drift included, which makes
it the tool for confirming a regeneration landed. The CI gate is `gaia dev docs
--check` (`python scripts/build_docs.py --check`), which applies the
routine/structural gating above, so routine drift that fails the standalone
`check` only warns in CI.

`plan` lists missing and stale IDs with expected fingerprints (and stored
fingerprints when present), counts current expansions, and lists orphan IDs.
It does not generate data. Expansion changes remain reviewed data changes; the
builder and CI do not contact a model or the network.

## Refresh procedure

`expansions.raw.jsonl` keeps the ids its phrases were generated under, and
Skill Heaven's `packages/core/scripts/filter-expansions.ts` skips every id it
does not find in the named projection. A skill renamed since generation
(`gaia dev rename`) would therefore lose its phrases on every refresh. Step 2,
the re-key, is **required** before the filter runs, even when no rename is
expected: it is a no-op when no raw id is an old id.

```sh
# 1. Fresh named candidate: the same input `gaia dev docs` uses.
mkdir -p /tmp/arbor-refresh
python scripts/generateNamedIndex.py --no-frontmatter-sync \
  --out /tmp/arbor-refresh/named-skills.json

# 2. Required: rewrite renamed ids to their current ids (phrases unchanged).
python scripts/rekeyArborExpansions.py \
  --in registry/arbor/retrieval/expansions.raw.jsonl \
  --out /tmp/arbor-refresh/expansions.rekeyed.jsonl \
  --projection /tmp/arbor-refresh/named-skills.json

# 3. In the Skill Heaven checkout, with its named-projection.json replaced by
#    /tmp/arbor-refresh/named-skills.json under the original snapshot header:
npx tsx@4.23.1 packages/core/scripts/filter-expansions.ts --rank-cutoff none \
  --in /tmp/arbor-refresh/expansions.rekeyed.jsonl
```

The re-key reads the old → current map from the projection's `aliases`, which
`generateNamedIndex.py` derives from `rename` timeline events
(`gaia_cli.identityAliases.buildAliases`), and follows rename chains. It prints
each re-keyed row with its phrase count, copies every other row verbatim, never
writes inside `registry/`, and exits non-zero without writing when an old id and
its current id both have rows (decide which phrases to keep first). Without
`--projection` it reads the committed mirror `docs/graph/named/index.json`.

Then review the filter output row by row as in the refresh records below, write
the taken rows to `expansions.json`, and run `python scripts/buildArborSkillIndex.py
plan` and `gaia dev docs`. A missed re-key is caught: `gaia dev docs --check`
(the `arbor-skill-index` step) and the standalone `check` fail when an
`expansions.json` key is an old id in the projection's `aliases`, naming each
`old -> current` pair; `build` and `gaia dev docs` only warn.

`expansions.raw.jsonl` itself is not re-keyed: it stays the unfiltered
generator record under the ids its phrases were generated for.

## Expansion provenance

The three expansion files were imported as byte-for-byte copies of
`packages/core/bench/corpus/` in the Skill Heaven repository; since the
2026-11-24 refresh below, only `expansions.raw.jsonl` and
`expansions.rejected.json` still are. Upstream commit
`75a7c0d1f3762391e48ecc5810140faa0bee5e07` credits Gemini 4 Argon for the
refresh: its diff adds terms for 53 skills, restamps five with unchanged texts,
drops seven, and leaves 342 rows unchanged. The raw data has 400 metadata-only
IDs and 2,835 phrases; the rejected list is empty and the cutoff is none.

The predecessor `59e21fa122efcfe0f3624e1a525b4e7eb96bdc41` contains mixed
credited authors. Individual legacy generation identities are unknown unless
explicitly sourced; the refresh credit is not attribution for every row.

**Refresh, 2026-11-24 (founder decision A4 = B on #2490).** `expansions.json`
was regenerated with Skill Heaven's own
`packages/core/scripts/filter-expansions.ts --rank-cutoff none` (Skill Heaven
`cc8888d5`, run with `tsx@4.19.2`), with its `named-projection.json` replaced by
the Tree's fresh `generateNamedIndex.py` candidate (Tree `5e9e12d7`). Run
against its original snapshot, the same command reproduces the 75a7c0d bytes
exactly. Against the current Tree it changes three rows and nothing else:

- `google-deepmind/workflow-skill-creator` (a title was added) and
  `mattpocock/grill-me` (`genericSkillRef` moved from `grill-me` to
  `interview-me`) get their `expandedFrom` re-stamped. Their phrasings were
  reviewed against the current text and kept; none was added, removed or edited.
- `gaiabot/repo-docs-before-pr` is dropped, because its named record was
  removed from the Tree (`58ce323de`). The filter skips it as an unknown ID. Its
  row stays in `expansions.raw.jsonl`, the unfiltered generator record.

`expansions.json` now holds 399 skills and 2,827 phrases. `plan` reports corpus
482, current 399, missing 83, stale 0, orphaned 0. The 83 skills with no
expansion are out of this sprint by founder decision A4 = B (2026-11-23: "no its
not, file backlog"). They are backlog, tracked in #2517; until then they stay
indexed on their original fields only.

**Refresh, 2026-12-01 (#2527, December 1 packet).** The same command (Skill
Heaven `cc8888d5` `filter-expansions.ts --rank-cutoff none`, run with
`tsx@4.23.1`, `named-projection.json` replaced by the Tree's fresh
`generateNamedIndex.py` candidate under the original snapshot header) changes:

- `mattpocock/engineering`: `expandedFrom` re-stamped after its DEF-1
  description refresh. The six phrasings were reviewed against the new text
  (the Engineering suite of mattpocock/skills, for code work) and kept.
- Five rows dropped because their named records are gone:
  `gaiabot/gaia-triage`, `laravel/upgrade-laravel-v13` and
  `remotion-dev/remotion-upgrade` (removed by founder rulings on 2026-12-01), and
  `mbtiongson1/gaia-integrity` and `mbtiongson1/gaia-wiki-sync` (removed
  earlier; the filter skips every unknown ID). Their rows stay in
  `expansions.raw.jsonl`.
- The tool also re-stamps `mattpocock/resolving-merge-conflicts` (a frozen
  skill) and `xquik-dev/hermes-tweet`. Both were already stale before this
  packet and their phrasings were not reviewed, so those two rows were kept as
  committed and stay stale.

`expansions.json` now holds 394 skills. `plan` reports corpus 477, current 392,
missing 83, stale 2, orphaned 0.

**Re-stamp, 2026-12-01 (#2527, `xquik-dev/hermes-tweet`).** The same command
(Skill Heaven `cc8888d5` `filter-expansions.ts --rank-cutoff none`, run with
`tsx@4.23.1` against the Tree's fresh `generateNamedIndex.py` candidate under
the original snapshot header) was rerun. Its output differs from the committed
file in exactly two `expandedFrom` values and no phrasings. Only
`xquik-dev/hermes-tweet` is taken (`sha256:08c082d6b357` → `sha256:cd83b8360dcf`;
stale since its HOLD-022 restore to Named 2★, 09ccf4f64). Its eight phrasings
were reviewed against the current description (X/Twitter search, reply reading,
user lookup, monitoring, follower export and approval-gated write actions) and
kept. `mattpocock/resolving-merge-conflicts` is frozen and stays stale. `plan`
reports corpus 477, current 393, missing 83, stale 1, orphaned 0.

**Re-key and prune, 2026-12-02 (founder ruling, November closeout).** Founder
ruling, recorded in `founder/handovers/2026-11-november-closeout/CAMPAIGN.md`:
"This sprint: re-key the 7 renamed skills' existing phrases to their new ids and
fingerprints (the phrases themselves unchanged) and prune the 8 orphans". The
same command (Skill Heaven `cc8888d5` `filter-expansions.ts --rank-cutoff none`,
run with `tsx@4.23.1`, `named-projection.json` replaced by the Tree's fresh
`generateNamedIndex.py` candidate under the original snapshot header) was run
with `--in` pointing at a scratch copy of `expansions.raw.jsonl` in which only
the seven renamed IDs were rewritten to their new IDs; every phrase is
byte-identical. (That hand rewrite is now step 2 of the refresh procedure above;
`scripts/rekeyArborExpansions.py` reproduces it: 7 rows, 47 phrases.) Its output
was taken except for one row:

- Re-keyed, `expandedFrom` stamped by the tool for the new record:
  `trailhq/graft` → `trailhq/trail-code` (`sha256:e699a00cec66` →
  `sha256:6036204ee715`), and `gsd-build/{get-shit-done, gsd-discuss-phase,
  gsd-execute-phase, gsd-plan-phase, gsd-ship, gsd-verify-work}` →
  `open-gsd/…` with the same slugs. 47 phrases move unchanged.
- Pruned, because their named records were support-migrated away (the filter
  skips every unknown ID): `firecrawl/firecrawl-build-onboarding`,
  `garrytan/{gstack-upgrade, setup-browser-cookies, setup-deploy, setup-gbrain,
  sync-gbrain}`, `heygen-com/remotion-to-hyperframes` and
  `mattpocock/setup-matt-pocock-skills` (57 phrases). `garrytan/gbrain-upgrade`
  never had an expansion row.
- `mattpocock/resolving-merge-conflicts` is frozen; the tool's re-stamp of it
  was not taken and the row stays stale.

`expansions.raw.jsonl` is unchanged: it stays the unfiltered generator record
under the original IDs. `expansions.json` now holds 386 skills and 2,733
phrases. `plan` reports corpus 468, current 385, missing 82, stale 1,
orphaned 0.
