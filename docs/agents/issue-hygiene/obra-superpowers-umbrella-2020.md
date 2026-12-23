# Issue-suite review proposal — `obra/superpowers` umbrella #2020

| | |
|---|---|
| **Routine** | `issue-hygiene`, policy rule `issue-suite-review` (Class B, proposal only) |
| **Debt** | `debt:issue_suite_review:obra-superpowers:dc92428120a70e04` |
| **Dispatch** | `dispatch-42b13186a8ba1fb856b2`, receipt `steward-20261212T175301Z-2915a2ac30212f67` |
| **Suite batch** | `upstream-release:obra/superpowers@v7.0.1` (umbrella #2020, exactly one batch) |
| **Census** | `.gaia/steward/inputs/github-issues.json`, fetched `2026-12-12T17:51:44Z`, `completeness` all true |
| **Registry state read** | integration branch `integration/steward-ultra-2026-12-13` at `5f6f54ac` |
| **Status** | Proposal. Nothing here closes, comments on, edits or accepts anything. A person decides. |

## Why the sensor flagged this batch

The umbrella payload is legacy-shaped (`mode: components`, a `componentAdds` list, no `payloadVersion: 2`
candidate rows). For legacy payloads the reconciler requires each add to appear in the capstone record's
`suiteComponents` (`src/gaia_cli/steward/issuehygiene/reconcile.py`, `evaluateUmbrella`). The capstone
`registry/named/obra/superpowers.md` lists 11 components and none of the four adds, so all four report
`legacy-component-add-unresolved:<slug>`. The packet's `notProven` shows only the first three because
`sensor.py` truncates the field to three entries sorted alphabetically; `writing-skills` is the fourth and is
in the same state. The only failure this proposal addresses is that one; the other A2 preconditions hold (see
[Umbrella checks](#umbrella-checks)).

## Batch rows

The umbrella's own comments (REST `issues/2020/comments`) list the child intakes as #2021, #2022, #2023
and #2024. They are all closed (`completed`) and so are **not present in the census file**: it carries open
issues plus a 30-day closed window, and these closed on 2026-10-27 and 2026-11-02. Each row below was read from
the REST issue record, so the census snapshot columns (`updatedAt`, `bodySha256`, labels) come from that read,
not from the census file.

| Row | Slug | Child | Child state | Child `closedAt` | Child `bodySha256` (REST body, informational) |
|---|---|---|---|---|---|
| 1 | `diagnosing-superpowers` | #2021 | closed / completed | 2026-11-02T22:16:55Z | `45cc005021ffe736c5202758f54785ac820218b8cf42b2919b08ae95a70012af` |
| 2 | `test-driven-development` | #2022 | closed / completed | 2026-10-27T21:47:34Z | `16be4abdb0d126db4124831bf47fe2123f2ecbe42492093c0d41f67c6df84818` |
| 3 | `using-superpowers` | #2023 | closed / completed | 2026-11-02T22:16:58Z | `b9c7996ed5e4eddd8e3639fa726189ebd92e27e419c54607cc23ebd606d7d11e` |
| 4 | `writing-skills` | #2024 | closed / completed | 2026-10-27T21:47:30Z | `ebcb9d185d83536c7370c20d15ce862a21fd79a3e8da65a2adb4eb6680214ea2` |

All four children carry labels `needs-triage`, `intake`, `upstream:child`, the suggested ID `obra/<slug>`,
attribution `attributed` / `upstream_author: obra`, evidence type `repo`, and an evidence URL of the form
`https://github.com/obra/superpowers/blob/main/skills/<slug>/SKILL.md`. Descriptions are the watcher's
placeholder text, so there is no payload beyond the ID and the URL.

### Row 1 — `obra/diagnosing-superpowers` (#2021): reject-candidate

- **Evidence URL:** `https://github.com/obra/superpowers/blob/main/skills/diagnosing-superpowers/SKILL.md`
- **Registry checks (all absent):**
  - `registry/named/obra/diagnosing-superpowers.md` — not present
  - `registry/nodes/**` — no record with this id or slug
  - `registry/support/components.json` — not present
  - same slug under another contributor handle — none (repository-wide search of `registry/`, only generated render and embeddings files are excluded)
  - merged sync pull request in the census — none for `obra/superpowers`
- **Existing decision the batch carries:** `docs/agents/upstream-integration-2026-09-23.md`, row for #1910
  (the same skill from the earlier #1909 umbrella): disposition `omitted`, "Lane 02B changed accepted → omitted: this
  gathers path:line session evidence for Superpowers maintainers, explicitly refuses to diagnose/fix, and depends on
  its proprietary transcript templates; not a standalone general debugger or benchmark implementation." The same
  record lists it among the 8 maintainer-ruled changed dispositions.
- **Disposition:** `reject-candidate`, reason as above. #2021 is a re-detection of the omitted candidate.
- **Confidence:** recorded decision, not registry-proven. Absence from the registry is consistent with `omitted`
  but is not itself proof of it; the decision lives in a docs record. A reviewer should confirm that the omission
  still stands for v7.0.1 (the omission was reasoned against the v6.4.1 file).

### Row 2 — `obra/test-driven-development` (#2022): accept-candidate

- **Evidence URL:** `https://github.com/obra/superpowers/blob/main/skills/test-driven-development/SKILL.md`
- **Registry checks:**
  - `registry/named/obra/test-driven-development.md` — **exact id present**, `status: named`, `level: 3★`,
    `genericSkillRef: test-driven-development` (node `registry/nodes/basic/test-driven-development.json` exists),
    `suiteRef: obra/superpowers`, file sha256 `11387aa5ebc27abceeb52895a705142f55f754ccf45b2af1eb0fdd8d002ba3d9`
  - `links.github`: `https://github.com/obra/superpowers/blob/v6.4.1/skills/test-driven-development/SKILL.md`
  - Same repository and same path as the candidate URL; only the ref differs (`main` against the pinned tag `v6.4.1`).
  - Other contributors hold the same slug (`addy-osmani/test-driven-development`, `mattpocock/tdd`). They are other
    records, not this id, and do not change this row.
- **Existing decision:** `upstream-integration-2026-09-23.md`, row #1571: `accepted`, 2★ then, "red-green-refactor
  implementation". The record was added at intake on 2026-09-23 and has since been graded (3★).
- **Disposition:** `accept-candidate`. The candidate is already curated, the child is a duplicate of preserved work.
- **Caveat for the reviewer:** the evidence URL matches by repository and path, not by ref. The registry pin is two
  releases behind the capstone's `upstream.version: v7.0.1`. That is a freshness question, not a preservation gap.

### Row 3 — `obra/using-superpowers` (#2023): alias-of-existing:obra/superpowers

- **Evidence URL:** `https://github.com/obra/superpowers/blob/main/skills/using-superpowers/SKILL.md`
- **Registry checks:**
  - `registry/named/obra/using-superpowers.md` — not present
  - `registry/nodes/**`, `registry/support/components.json` — not present
  - same slug under another contributor handle — none
  - `registry/named/obra/superpowers.md` — **exact id present**; its installation body (line 392) describes the
    `using-superpowers` bootstrap that the Pi package injects at session start. That is a text mention only.
- **Existing decision:** `upstream-integration-2026-09-23.md`, row #1572: `mapped` to `obra/superpowers`; `superpowers`
  — "Bootstrap skill router belongs to existing Superpowers suite, not a new named capability."
- **Disposition:** `alias-of-existing:obra/superpowers`, on the recorded mapping decision.
- **Confidence:** recorded decision plus a body mention, not a structured registry marker. The registry has no field
  that records "this candidate was folded into the capstone", so the sensor cannot prove it and neither can this
  proposal beyond the decision record. This is the weakest of the four rows; a reviewer should treat it as a
  recommendation. It does not escalate by itself because the prior decision was explicit and nothing contradicts it.

### Row 4 — `obra/writing-skills` (#2024): accept-candidate

- **Evidence URL:** `https://github.com/obra/superpowers/blob/main/skills/writing-skills/SKILL.md`
- **Registry checks:**
  - `registry/named/obra/writing-skills.md` — **exact id present**, `status: named`, `level: 2★`,
    `genericSkillRef: skill-authoring` (node `registry/nodes/fusion/skill-authoring.json` exists),
    `suiteRef: obra/superpowers`, file sha256 `fa0d589e4d35f91a9379f909a575798de45f3e861d0281c814bf9016af690e0b`
  - `links.github`: `https://github.com/obra/superpowers/blob/v6.4.1/skills/writing-skills/SKILL.md`
  - Same repository and path as the candidate URL; only the ref differs.
  - No other contributor holds this slug.
- **Existing decision:** `upstream-integration-2026-09-23.md`, row #1573: `accepted` to `skill-authoring`, 2★.
- **Disposition:** `accept-candidate`. Same caveat on the ref as row 2.

## Needs-founder question (one, batch level)

The sensor cannot reach a proven disposition for this umbrella for a reason that is not about any single child:
**`obra/test-driven-development` and `obra/writing-skills` are linked to the suite by their own `suiteRef`, but
the capstone's `suiteComponents` does not list them** (11 entries; 13 named records carry
`suiteRef: obra/superpowers`). The reconciler reads only `suiteComponents`, so accepted work reports as unresolved.

Question for the founder: is the intended model that capstone `suiteComponents` lists every `suiteRef` member
(so the two should be added through the appropriate `gaia dev` verb, which is a curation action touching a
Suite-branch record and not something this routine may do), or that `suiteRef` alone is the membership record
(so the legacy-adds check in `reconcile.py` is the thing to fix, and `legacy-component-add-unresolved` is a false
positive for these two)? Either answer settles rows 2 and 4. Rows 1 and 3 will still report unresolved after
either answer, because they are rejected or mapped rather than members; closing the umbrella is not this proposal's
call either way.

## Umbrella checks

- Identity: title and payload agree on suite `obra/superpowers`, version `v7.0.1`; payload `previousVersion v6.4.1`,
  `newVersion v7.0.1`, `releasedAt 2026-10-21T21:05:11Z`, no `componentRemoves`, link liveness and name drift empty.
- Census row: #2020 open, labels `needs-triage`, `upstream:release`, `updatedAt 2026-10-22T10:48:36Z`,
  `bodySha256 2a722ac6c484eafdd797b78415bd27362d34ee44c30db91ec522003ed8212ace` (recomputed from the census body, matches).
- Registry version: `registry/named/obra/superpowers.md` has `upstream.version: v7.0.1`, `syncedAt 2026-10-27T21:38:54Z`,
  so the version check passes without a merged sync pull request (none for this suite is in the census).
- Newest umbrella: #2020 is the only open umbrella for this suite in the census. All four children are closed, so there
  are no open children.

## What this proposal did not do

- It closed, commented on, labelled and edited nothing. Only read-only REST reads were made.
- It changed no registry record, no `suiteComponents`, no level or trust.
- It did not decide whether umbrella #2020 should close. A closure is the separate rule-bound
  `issue_closure_ready` forge path, which is switched off.

## Reproduction

All commands are read-only.

```bash
# Census row for the umbrella and its recomputed body hash
python3 - <<'PY'
import json, hashlib
d = json.load(open('.gaia/steward/inputs/github-issues.json'))
row = next(i for i in d['issues'] if i['number'] == 2020)
print(row['labels'], row['updatedAt'], row['bodySha256'], hashlib.sha256(row['body'].encode()).hexdigest())
PY

# Child intakes (closed, so not in the census file). `gh issue view` needs GraphQL and is refused in this
# environment; the equivalent read-only REST call returns the same fields.
gh api repos/gaia-research/gaia-skill-tree/issues/2020/comments --jq '.[].body'
for n in 2021 2022 2023 2024; do
  gh api repos/gaia-research/gaia-skill-tree/issues/$n \
    --jq '{number,title,state,state_reason,labels:[.labels[].name],closed_at,body}'
done

# Registry checks
ls registry/named/obra/ | grep -E 'diagnosing-superpowers|using-superpowers|test-driven-development|writing-skills'
grep -rIl -e diagnosing-superpowers -e using-superpowers registry/named registry/nodes registry/support
grep -n -A14 '^suiteComponents' registry/named/obra/superpowers.md
grep -n 'upstream:' -A6 registry/named/obra/superpowers.md
grep -ln 'suiteRef: obra/superpowers' registry/named/obra/*.md | wc -l
sha256sum registry/named/obra/{superpowers,test-driven-development,writing-skills}.md
grep -n '#1571\|#1572\|#1573\|#1910' docs/agents/upstream-integration-2026-09-23.md
```
