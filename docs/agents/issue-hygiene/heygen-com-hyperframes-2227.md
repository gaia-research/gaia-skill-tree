# Issue-hygiene proposal: `heygen-com/hyperframes` (umbrella #2227)

| | |
|---|---|
| **Debt** | `debt:issue_suite_review:heygen-com-hyperframes:4a832384e4ec5b52` |
| **Routine / rule** | `issue-hygiene` / `issue-suite-review` (Class B, proposal only) |
| **Batch** | one suite: `heygen-com/hyperframes`, one umbrella: #2227 (`manifestDigest` `747876fd01cccec1d29dc7a2ea5ec0248a81cc211873860bf167d984f685cdc0`, `truncated: false`) |
| **Census** | `.gaia/steward/inputs/github-issues.json`, `fetchedAt` 2026-12-12T17:51:44Z, issues complete (293 items) |
| **Registry state read** | `integration/steward-ultra-2026-12-13` at `5f6f54ac7936283441b4a3b0ce59922793d4fb2f` |

This file is a proposal. It closes nothing, comments on nothing, accepts no candidate and edits no
registry record. A person decides what happens next.

## The umbrella row

| Field | Value |
|---|---|
| Issue | #2227 `[upstream] heygen-com/hyperframes → v0.8.216` |
| State / labels | open / `needs-triage`, `upstream:release` (no `upstream:approved`, no `upstream:rejected`) |
| Census snapshot | `updatedAt` 2026-10-29T11:56:10Z, `comments` 3, `bodySha256` `bb9b9e47fa6d622681b60b950acb59ab8676759592ebf1b87e017f966459651d` |
| Payload | legacy (no `payloadVersion`), `mode: components`, `previousVersion: v0.8.60`, `newVersion: v0.8.216`, `releasedAt` 2026-10-29T10:25:01Z |
| `componentAdds` | `hyperframes` (1) |
| `componentRemoves` | 12 (listed below) |
| Child intakes | none listed; census has no open child with `parent` #2227 |
| Sensor `notProven` | `legacy-component-add-unresolved:hyperframes`, `registry-version-differs` |

Not read: the 3 comments on #2227. The census carries a count only and the dispatch grants no
command that reads comments. Nothing below depends on them, but a reviewer should glance at them
before using this proposal.

## Registry checks and exact results

Registry paths and file hashes:

- `registry/named/heygen-com/hyperframes.md`, sha256 `1c6fe3b212502e9440a1823cb770caf7f42f95266111d71d50576c678bc09632`
- `registry/suites/heygen-com/hyperframes.json`, sha256 `a99989d4cc8e34e71b2b0f66f0f92159080d2e6a9afaecc69d475edd4ae1d026`

### Check A: version

- Registry `upstream.version` on `registry/named/heygen-com/hyperframes.md`: `v0.8.225`
  (`syncedAt` 2026-11-02T22:17:09Z, `releasedAt` 2026-10-31T21:24:31Z).
- Timeline `upstream_synced` chain: `v0.8.34` (2026-09-11), `v0.8.60` (2026-09-22), `v0.8.209`
  (2026-10-27), `v0.8.225` (2026-11-02). There is no `v0.8.216` step.
- Census: no merged pull request whose title names this suite and `v0.8.216` (merged PRs about
  upstream: #2468, #2467, #2466, #2487, #2657; none match). `mergedSyncFor` has nothing to find.
- Result: the registry is **ahead** of the umbrella target (`v0.8.225` is newer than `v0.8.216`),
  but equality is not met and no merged sync PR exists, so the sensor correctly reports
  `registry-version-differs`. The registry was advanced by the scripted October refresh
  (`founder/reports/yggdrasil-iv-october-2026/reconciliation/upstream-sync-commands.sh`, row
  `heygen-com/hyperframes|heygen-com/hyperframes|components|0`), not through umbrella approval.

### Check B: the one addition, `hyperframes`

- Registry `registry/named/heygen-com/hyperframes.md`: id `heygen-com/hyperframes`, `status: named`,
  `level: 4★`, `trustMagnitude: 171.92`, grade `A`, `installable` unset, not frozen.
- Exact id present (not an alias; same contributor handle `heygen-com`, same slug `hyperframes`).
- `links.github`: `https://github.com/heygen-com/hyperframes/blob/7a2a6917367e6dd7ce22f4c321c4a852dcf58dfd/skills/hyperframes/SKILL.md`.
  The payload carries no per-component blob URL (only the release URL
  `https://github.com/heygen-com/hyperframes/releases/tag/v0.8.216`), so URL equality cannot be
  shown. What can be shown: the registry path `skills/hyperframes/SKILL.md` is the upstream
  entry-skill path, and `description` reads "Suite orchestrator and router for HyperFrames".
- This record is the suite **capstone** (`registry/suites/heygen-com/hyperframes.json`,
  `capstone: heygen-com/hyperframes`). It does not list itself in its own `suiteComponents`
  (17 entries: `embedded-captions`, `faceless-explainer`, `figma`, `hyperframes-animation`,
  `hyperframes-audio`, `hyperframes-cli`, `hyperframes-core`, `hyperframes-creative`,
  `hyperframes-keyframes`, `hyperframes-registry`, `media-use`, `motion-graphics`,
  `music-to-video`, `pr-to-video`, `product-launch-video`, `slideshow`, `talking-head-recut`).
  `reconcile.py` (`evaluateUmbrella`, legacy `componentAdds` branch, lines 581 to 596) tests the add
  only against `suiteComponents`, so a legacy add that names the capstone itself can never resolve.
  That explains `legacy-component-add-unresolved:hyperframes`. It is a gap in the check, not a gap in
  the registry.

### Check C: the 12 removals

Every removed component has a `registry/named/heygen-com/<slug>.md` record. All 12 are frozen:
`installable: false`, an `upstream_deprecated` timeline event, and `isSelfFrozen` /
`frozenIds` (`src/gaia_cli/frozen.py`) returns frozen for each. Each event reads "founder ruling
2026-10-30 FD-8 (Freeze): removed from heygen-com/hyperframes skills/ at upstream v0.8.209;
links.github kept, installable false". Each keeps its SHA-pinned `links.github`
(`.../blob/7a2a6917367e.../skills/<slug>/SKILL.md`) and its 3★ level.

| Component | Level | `installable` | `upstream_deprecated` at | Result |
|---|---|---|---|---|
| `embedded-captions` | 3★ | false | 2026-10-29T16:33:17Z | frozen, preserved |
| `faceless-explainer` | 3★ | false | 2026-10-29T16:33:18Z | frozen, preserved |
| `hyperframes-animation` | 3★ | false | 2026-10-29T16:33:18Z | frozen, preserved |
| `hyperframes-audio` | 3★ | false | 2026-10-29T16:33:19Z | frozen, preserved |
| `hyperframes-core` | 3★ | false | 2026-10-29T16:33:20Z | frozen, preserved |
| `hyperframes-creative` | 3★ | false | 2026-10-29T16:33:21Z | frozen, preserved |
| `hyperframes-keyframes` | 3★ | false | 2026-10-29T16:33:22Z | frozen, preserved |
| `motion-graphics` | 3★ | false | 2026-10-29T16:33:22Z | frozen, preserved |
| `music-to-video` | 3★ | false | 2026-10-29T16:33:23Z | frozen, preserved |
| `pr-to-video` | 3★ | false | 2026-10-29T16:33:24Z | frozen, preserved |
| `product-launch-video` | 3★ | false | 2026-10-29T16:33:25Z | frozen, preserved |
| `talking-head-recut` | 3★ | false | 2026-10-29T16:33:26Z | frozen, preserved |

The freeze ruling (FD-8) is recorded at `founder/reports/yggdrasil-iv-october-2026/CAMPAIGN.md`
(pending-decisions list, and the decision ledger row `fd-8 | Freeze`). The sensor does not check
removals at all; this check is added evidence, not a sensor finding.

## Dispositions

Labels follow `founder/steward/routines/issue-hygiene.md`. "Class" is the dispatch's three-way
reading: proven, needs curation, or founder question.

| # | Item | Disposition | Class | Reason |
|---|---|---|---|---|
| 1 | Add `hyperframes` | **accept-candidate** (recommendation) | proven | Exact id `heygen-com/hyperframes` is present, named, 4★, grade A; it is the suite capstone. Evidence is path-level (`skills/hyperframes/SKILL.md`), not URL-equal, because the legacy payload has no per-component URL. |
| 2 to 13 | Remove the 12 listed components | **accept-candidate** (recommendation), one verdict for all 12 | proven | Each is already frozen through the CLI freeze path under the FD-8 ruling, with links kept. Nothing in the payload's "will be frozen on approval" promise is outstanding. |
| 14 | Version target `v0.8.216` | **needs-founder** | founder question | Registry is ahead (`v0.8.225`) and no sync PR for `v0.8.216` exists, so the sensor cannot prove the target synced. Whether to close #2227 as superseded is a closure decision, not a proof. |

There is nothing in this batch that **needs curation**: no add is absent, no removal is unfrozen,
and no alias is involved. No row is alias-suspect.

### Founder question for row 14

> Umbrella #2227 targets `v0.8.216`, but the registry record for `heygen-com/hyperframes` is already
> at `v0.8.225` and every payload item (1 add, 12 removals) is preserved in the registry. No merged
> sync PR exists for `v0.8.216`, and no newer open umbrella exists for this suite. How should #2227
> be resolved?
>
> - **Close as superseded**: the target is overtaken by the registry; treat the umbrella as a
>   completed epic (ruling #6 reading) and let the watcher open a new umbrella for any later
>   release.
> - **Hold for watcher update-in-place**: keep #2227 open so the watcher refreshes it for the next
>   upstream release (the upstream-backlog plan expects structural changes at `v0.9.52`).
> - **Reject**: apply `upstream:rejected` and close, treating the October scripted sync as the
>   sole record.
>
> Agent recommendation: close as superseded, after a person has read the 3 comments. This is a
> recommendation only; it is not applied here.

## Reproduction

- Census row: `gh issue view 2227 --json number,title,state,labels,body`. In this environment that
  porcelain was refused by the network proxy (GraphQL 403), so the equivalent read-only REST call
  `gh api repos/gaia-research/gaia-skill-tree/issues/2227` was used; its `body` (3135 characters)
  hashes to the census `bodySha256` `bb9b9e47...651d`, and its `updated_at`, labels, `comments` and
  title match the census row.
- Registry: read `registry/named/heygen-com/*.md` and `registry/suites/heygen-com/hyperframes.json`
  as listed above; frozen state from `gaia_cli.frozen.frozenIds`.
- Sensor logic that produced `notProven`: `src/gaia_cli/steward/issuehygiene/reconcile.py`
  (`evaluateUmbrella`).

## Out of this batch (noticed, not proposed)

- #1996 `[intake] heygen-com/hyperframes-studio` is a different debt
  (`debt:issue_suite_review:unbatched:0c31d5e5639bba08`). Its parent umbrella is #1823, which is
  closed (completed 2026-10-27). It is not part of this batch and is not dispositioned here.
- `registry/named/heygen-com/general-video.md` is also frozen (founder ruling 2026-10-30
  `r2-general-video`); it is not in this payload.
- Upstream latest is reported as `v0.9.52` in `founder/reports/upstream-backlog-2026-11/PLAN.md`;
  that was not re-read from the network here.
