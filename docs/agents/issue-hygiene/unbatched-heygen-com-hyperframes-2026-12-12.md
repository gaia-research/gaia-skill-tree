# Issue-hygiene disposition proposal: `unbatched` (heygen-com/hyperframes, child #1996)

| | |
|---|---|
| **Routine** | `issue-hygiene` (#18), policy rule `issue-suite-review`, Class B, proposal only |
| **Debt** | `debt:issue_suite_review:unbatched:0c31d5e5639bba08` |
| **Dispatch** | `dispatch-4d38e276e757a0fb13c4` (Steward receipt `steward-20261212T175301Z-1090c6e15ca15720`) |
| **Batch** | suite `unbatched`, umbrella `null`, 1 row, `truncated: false`, manifest digest `747876fd01cccec1d29dc7a2ea5ec0248a81cc211873860bf167d984f685cdc0` |
| **Census** | `.gaia/steward/inputs/github-issues.json`, `fetchedAt` 2026-12-12T17:51:44Z, source `rest`, issues pagination complete |
| **Repository state** | branch base `integration/steward-ultra-2026-12-13` at `5f6f54ac` |

This file is a reviewable proposal. It closes nothing, comments on nothing, accepts no candidate
and edits no registry record. A person decides what to do with it.

## Summary

| Issue | Candidate key | Proposed disposition |
|---|---|---|
| #1996 | `upstream-candidate:heygen-com/hyperframes:hyperframes-studio` | **needs-founder** |

The packet's three `notProven` reasons all reproduce from current state, and no registry
record preserves this payload. The row cannot be proven duplicate, alias or out of scope, so
it stays with the founder. It is already a held founder item (HOLD-083).

## #1996 `[intake] heygen-com/hyperframes-studio`

### Census snapshot

| Field | Value |
|---|---|
| state | `open`, `stateReason` null |
| labels | `needs-triage`, `intake`, `upstream:child` |
| author | `github-actions[bot]` |
| createdAt / updatedAt | 2026-09-23T10:28:15Z / 2026-09-23T10:28:15Z (no change since creation) |
| comments | 0 |
| `bodySha256` | `c5401330409def5915126dbf3ebc01f685f72152666596e3896420fe3418b89c` |
| Umbrella named in body | #1823 |

### Candidate payload block (from the issue body)

- Suggested ID: `heygen-com/hyperframes-studio`; contributor `heygen-com`; attribution `attributed`
  (`upstream_author: heygen-com`).
- Evidence type `repo`, URL
  `https://github.com/heygen-com/hyperframes/blob/main/skills/hyperframes-studio/SKILL.md`.
- Description is the auto-detect placeholder (no canonical title or description was ever filled in).
- Every intake checklist box is unchecked.

### Registry checks and exact results

| # | Check | Result |
|---|---|---|
| 1 | `registry/named/heygen-com/hyperframes-studio.md` exists | **absent** (`ls` exits 2, No such file) |
| 2 | same slug under any other contributor, `registry/named/*/hyperframes-studio.md` | **absent**, no alias-suspect by slug |
| 3 | any path containing `hyperframes-studio` under `registry/` (`find -iname`) | none |
| 4 | any registry or `docs/graph` file containing the text `hyperframes-studio` (`grep -rl`) | none |
| 5 | `registry/nodes/**` generic node for the slug | none |
| 6 | `registry/support/components.json` entry for `hyperframes-studio` or "studio" under `heygen-com` | none (the only `heygen-com` entry is the former named `remotion-to-hyperframes`) |
| 7 | any `links.github` in `registry/named/heygen-com/*.md` pointing at `skills/hyperframes-studio/` | none. All 19 records point at `heygen-com/hyperframes` blobs of other skill directories |
| 8 | merged pull request in `.gaia/steward/inputs/github-prs.json` naming hyperframes, heygen, #1996 or #1823 | none (the two open PRs are release PRs #2672 and #2673) |

Verdict on the registry: **no exact record, no alias-suspect, no preserved payload.**
The heygen-com suite record `registry/suites/heygen-com/hyperframes.json` lists 17 standalones and none is
a studio component.

### Evidence URL check

The evidence URL points at `blob/main/skills/hyperframes-studio/SKILL.md`, an unpinned branch URL.
The registry pins every heygen-com record to a commit blob
(`7a2a6917367e6dd7ce22f4c321c4a852dcf58dfd`, or tag `v0.8.60` for `general-video`).
No registry record carries the candidate's evidence URL, so it cannot be matched to preserved work.

This routine may not fetch upstream, so the live state of that URL was not re-read here. The
founder record for HOLD-083 states that the path returned 404 at about 2026-11-27 21:56Z and
adds "path observation is not removal proof" (`FOUNDER_DECISIONS_2026-11-30.md`).
The founder's note on that card is "most likely renamed. Check
https://github.com/heygen-com/hyperframes/tree/main/skills".

### Umbrella #1823, closeout discrepancy

- #1823 `[upstream] heygen-com/hyperframes → v0.8.207` is `closed`, `completed`, closed 2026-10-27T23:42:57Z, labels
  include `upstream:approved` and `skip-child-gate` (the child gate was bypassed on purpose).
- Its payload `componentAdds` is exactly `["hyperframes"]`. `hyperframes-studio` is not a component the
  umbrella announced. #1996 was created 2026-09-23, after the umbrella (created 2026-09-12) and before
  it closed (2026-10-27), yet its component is absent from the umbrella's recorded component diff. This
  is consistent with the `orphan-child` reason.
- The named add `hyperframes` is present in the registry as `registry/named/heygen-com/hyperframes.md`
  (4★, `genericSkillRef: video-composition`). The founder handoff of 2026-11-24 records
  that sibling children #1994 and #1995 are closed `completed` and #1996 alone stayed open (those two
  rows are outside the 30-day closed window of the census, so this is cited, not re-read).
- The later umbrella #2227 (`v0.8.216`, open) carries the same component diff and also does not
  mention `hyperframes-studio`.
- Per issue-hygiene founder note (ruling #6), a closed umbrella with an open child is a high-priority
  `closeout-discrepancy`. The closure is preserved, the discrepancy is investigated, and nothing
  is reconciled by fabrication. This proposal does neither close #1996 nor treat #1823 as incomplete.

### Why not the other dispositions

- **accept-candidate**: requires the candidate to be already curated with the same evidence URL. There is no
  record (checks 1 to 7).
- **alias-of-existing**: requires a named existing record and proof of identity. The only plausible targets are
  the `heygen-com/hyperframes` suite orchestrator and its standalones, but nothing ties "studio" to any of
  them, and a rename theory is a guess. Reporting an alias would be reporting an unproven claim.
- **reject-candidate**: the batch carries no stated out-of-scope reason. The only rejection signal is the
  historical `VERIFIED_DISPOSITION.csv` recommendation, which that file marks "no authorized live outcome
  established".

### Proposed disposition: **needs-founder**

Stop condition 4 of this routine applies (payload preservation proof incomplete).

Founder question, one line: *Does `hyperframes-studio` exist upstream under a different directory name?
If so, which registry record (if any) preserves it; if not, should #1996 be closed as not applicable
under the closed-umbrella rule?*

What a person needs to settle it:

1. Read `https://github.com/heygen-com/hyperframes/tree/main/skills` (the founder's own HOLD-083 instruction)
   to see whether `hyperframes-studio` was renamed, merged into `hyperframes`, or removed.
2. If renamed or merged into an existing record, the issue is an alias and closure proof comes from the
   `issue_closure_ready` forge path, not from this routine.
3. If it is a new standalone skill, it enters the normal candidate path (`gaia dev add` or the
   `dev-ingest-named` playbook), not a hand edit.
4. If it is gone, closing needs an explicit founder ruling (D-07, `record-intentional-disposition`
   versus `reconcile-missed-work`). The Steward orchestrator handoff of 2026-12-12 couples final
   resolution of #1996 to D-07 on #1823.

Authority note: nothing here is closure-ready. `issue_closure_ready` requires a proven preserved
payload, which this row does not have.

## Reproduction

Every result above reproduces from the census and the local registry. The census row read uses the
census file. The one live read used the REST equivalent of the allowed `gh issue view` call because
GraphQL is refused in this environment:

```
gh api repos/gaia-research/gaia-skill-tree/issues/1996 --jq '{number,title,state,labels:[.labels[].name],updated_at,comments}'
```

Registry checks, run from the repository root:

```
ls registry/named/heygen-com/hyperframes-studio.md
ls registry/named/*/hyperframes-studio.md
find registry -iname '*hyperframes-studio*'
grep -rl "hyperframes-studio" registry docs/graph
grep -rn "skills/hyperframes-studio" registry --include=*.md --include=*.json
```

## Not done here

- Nothing was closed, commented on, labelled or edited on GitHub. No registry file was touched.
- Upstream was not fetched, so the rename question is open, not answered.
- The 12 components that the #1823 and #2227 payloads list as removed upstream are still present
  in `registry/named/heygen-com/`. That is the umbrella sync work (`upstream:approved` freeze), outside this
  one-row batch, and is noted here only so the reviewer does not read it as part of #1996.
