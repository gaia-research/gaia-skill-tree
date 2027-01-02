# ADR-0002: Merge authority, only Class C and visible design wait for the founder

- **Status:** Accepted (founder ruling, 2026-12-26). In force once the pull request that adds this file is on `main`. One point is
  open and waits for the founder's answer: [the floor](#open-point-the-floor-and-guard-code).
- **Amends:** every text in [Older texts this amends](#older-texts-this-amends).
- **Builds on:** [ADR-0001](0001-steward-one-shot.md) and
  [`founder/ONESHOT_RATIFICATION_2026-12-20.md`](../../founder/ONESHOT_RATIFICATION_2026-12-20.md) (RFC #2723). Their routes stay as they are.
- **Enforcement:** none is added or changed here. [Gates that still differ](#enforced-gates-that-still-differ) lists what the code still holds back.

## Context

GitHub does not ask for a founder click. The ruleset on `main` blocks deletions and force pushes and requires status checks; it has no
review rule (read on 2026-12-26). The click lives in words. [`CLAUDE.md`](../../CLAUDE.md) calls the integration merge "founder-gated like
any other", skills say "Standard: the founder merges", and the scheduled PR Shepherd may merge only where machine policy such as
[`.github/merge-authorization.json`](../../.github/merge-authorization.json) already allows it. Outside a one-shot run or a registered
producer's pull request, that means test files. So a reviewed change to a report script and its skill text is labelled "Founder merge" and waits.

## Founder ruling (verbatim, 2026-12-26)

> "also why are merges waiting for me? only class C and design gates need to wait for me"

> "releases are also automated"

> "adr, some automation routines might feel like all merges are founder gated. Dispatch a merge adr docs only, and hunt for these
> automations that say they are founder gated when they arent anymore. Gaia has matured a lot and need to lessen these manual gates"

## Decision

### 1. Who may merge what into `main`

| Change | Who merges |
|---|---|
| **Class C** (section 2) | The founder decides. The pull request is prepared and waits. |
| **Visible design** (section 3) | The founder looks first. The pull request is prepared and waits. |
| **Releases** | They follow their automation (section 4). |
| **Everything else** | An agent or a maintainer, once every condition in section 5 holds. No founder click. |

A mixed pull request takes its strictest row. Split it when the rest should not wait.

Until the [open point](#open-point-the-floor-and-guard-code) is answered, its holding rule limits every row: a pull request that touches the
absolute floor waits, and guard code takes two independent reviewers.

This applies to pull requests whose branch is in this repository. It changes nothing for pull requests from forks.

**A Class C decision already made.** This is a reading of the ruling, for the founder to strike if it is wrong. When the founder has already decided
exactly this change (for example a topology or a calibration they approved), the merge that carries it out needs no second click, on two conditions:
the pull request quotes their words and links to them, and the independent reviewer confirms that the diff does that and nothing more. It
never stretches to a neighbouring change. It does not apply to visible design, where the founder looks at the pull request itself, and it
does not lift the holding rule on the floor or an approval count in `GOVERNANCE.md` § 2.

### 2. What Class C is

This ADR adds no definition. Class C is what these texts already say:

- [`founder/STEWARD.md` § 6, "Class C — Governance Decision"](../../founder/STEWARD.md#class-c--governance-decision): changes "whose correctness depends on product, ontology,
  prestige, or irreversible interpretation", with examples (new generic capability, ambiguous mapping, fusion topology, suite semantics,
  Origin changes, promotions and demotions, prestige rules, Trust Magnitude policy, schema or meta shifts, irreversible provenance rulings, major
  release decisions, meaningful public visual direction).
- [Yggdrasil IV ratification § V](../../founder/YGGDRASIL_IV_RATIFICATION_2026-10-25.md): ambiguous superiority, semantic replacement,
  inconsistent benchmarks or provenance, canonical evidence assertion changes, score, grade or rank mutation, policy or schema change, and
  uncertain or urgent security or fraud judgments. Its note on Origin stands: Origin is derived from merit, so nobody sets it.
- [`GOVERNANCE.md` § 3](../../GOVERNANCE.md#3-dispute-resolution), item 4: adjudication of challenges and their canonical consequences.
- [`founder/steward/POLICY.yaml`](../../founder/steward/POLICY.yaml) → `authority`: every debt kind marked `C`. `routine_pr_founder_decision` is one of
  them, but it also collects procedural holds such as a draft. A procedural hold stops routine 19; it does not make a change Class C.

The texts above are the source, not this summary of them.

If it is unclear whether a change is Class C, it waits, and the pull request says which text made it unclear.

### 3. What visible design is

[`CLAUDE.md` § Frontend changes are HUMAN-GATED](../../CLAUDE.md#frontend-changes-are-human-gated--founder-review-before-merge), unchanged, with both of its lists: what is gated, and what ships on
green. Touching a frontend file is not by itself a design change.

### 4. Releases

[`sync-artifacts.yml`](../../.github/workflows/sync-artifacts.yml) opens the release pull request, then tags and creates the GitHub Release once
it is merged. Only a major release goes on to PyPI ([release and rollback plan](../agents/release-and-rollback.md)). Nobody tags, publishes or changes a channel by hand on the strength of
this ADR. Two things are not automated today:

- **Merging the release pull request.** No workflow does it, and it edits version files on the floor. Under the holding position below it still
  waits for the founder, against the plain sense of "releases are also automated". That is the first thing the open point settles.
- **A major release** is a Class C decision (section 2). The workflow reads every commit since the last tag, not only the merge message, so a pull
  request waits when its merge message or any commit it brings in has a `!:` type, or a
  `BREAKING CHANGE:` or `BREAKING-CHANGE:` line. The plan linked above still says the bump comes from the merge message; the workflow wins.

### 5. Checks that stay, because they are not founder clicks

1. **CI on the exact head.** Every check run has finished and none has failed. The required checks succeeded, and so did each check that
   ADR-0001 ties to the touched paths, the full test job among them. A skipped or cancelled check that the diff does not need is tolerated.
2. **Independent review of that exact head.** The reviewer wrote none of the change. The verdict is on the pull request, with the full commit SHA,
   the reviewer, the row of section 1 it falls in, and whether it touches the floor or guard code. The author does not classify their own change. A
   push after the review makes it stale. It is never described as a human or founder review.
3. **Merge commit only**, pinned to the reviewed head (`gh pr merge --merge --match-head-commit <sha>`). No squash, no force push, no
   direct push to `main`, no admin bypass.
4. **A way to undo**, written in the pull request before the merge: normally `git revert -m 1 <merge commit>` and what must be rebuilt after it.
   A pull request that cannot say how to undo it is not ready to merge.
5. **Read back.** The merger confirms the result on `main`, and reverts first if the merge turned `main` red.
6. **Stops.** A draft, a `hold`, `do-not-merge` or `founder-hold` label, an unresolved change request, or the founder's word stops a merge.
   The switches in code stay: `oneShot.enabled` for one-shot runs and `prMaintenance.killSwitch` for routine 19. An ordinary merge has no
   switch in code.
7. **No way round a gate.** A failed check, a missing review or a stop is fixed or reported, never worked around.

One-shot runs and routine 19 keep their own routes, grants and limits. A change that one of them refused cannot use this section, in the same or
a new pull request, until the reason is fixed. A Steward integration pull request that declares neither route follows section 1. The Steward
itself still merges only by its two routes.

## Open point: the floor and guard code

The rules in force are wider than the ruling. [ADR-0001 § 1](0001-steward-one-shot.md#1-the-floor-has-two-layers) names an **absolute floor**
that stays with the founder: merge authority, Steward policy, governance text and `docs/adr/**`, schemas, the trust engine, supply chain,
publishing workflows and design assets. For the Steward profile, its [§ 3](0001-steward-one-shot.md#3-compensating-controls) asks for **two** independent reviewers on **guard code**, which includes all of
`src/gaia_cli/` and `scripts/`. The founder's words name only Class C and design. Both readings below are possible, and this ADR does not choose.

The question for the founder: **do floor changes that are neither Class C nor visible design still wait for you, and does guard code
outside Steward runs need one independent reviewer or two?** The release pull request is the first one the answer decides.

| | Reading A: the ruling replaces the floor | Reading B: the floor stands beside the ruling |
|---|---|---|
| What waits for the founder | Class C and visible design, nothing else | Class C, visible design, and any pull request that touches a floor path |
| Policy, schema and Trust Magnitude rule changes | Still wait: they are Class C | Still wait |
| A bug fix in the merge gate or in Steward's executors that changes no rule | Merges after section 5 | Waits |
| A factual correction in `CLAUDE.md`, `GOVERNANCE.md` or an ADR | Merges after section 5 | Waits |
| A dependency bump, or a fix in a publishing workflow | Merges after section 5 | Waits |
| The release pull request, which edits version files on the floor | Can merge without the founder | Waits, although its other steps are automated |
| Guard code | One independent review | Two independent reviews |
| What it takes | New words in ADR-0001 § 1 and § 5, `CLAUDE.md` § One-shot execution and `GOVERNANCE.md` § 2. The gate's pinned list also changes if the unattended or one-shot route should follow | Only the wider two-reviewer rule, recorded here |
| Main risk | An agent could change the code that decides what agents may merge, with no person looking. ADR-0001 rejected that for the Steward | Small corrections and releases keep waiting |

**Until the founder answers,** the stricter rule holds: a pull request that touches the absolute floor waits for the founder, and guard code takes two
independent reviewers. ADR-0001 asks for two only in Steward runs. Using it for every guard-code pull request is new here, because the founder's click
was the second look until now. This is a holding position, not an answer.

## Older texts this amends

Where one of these says that every merge to `main` needs the founder, or stops at the merge for that reason alone, this ADR governs. The files
are not edited here; a separate pull request brings their words into line.

| Text | Words | Now |
|---|---|---|
| `CLAUDE.md` § Multi-PR work | the integration merge "is founder-gated like any other" | Section 1 |
| `GOVERNANCE.md` § 2 | "Most PRs require one Maintainer approval" | An independent review under section 5 serves for the ordinary row. Schema, 5★ and 6★ approvals are Class C and stay |
| `docs/adr/0001-steward-one-shot.md` § 5 | "Releases and publishing" stay with the founder | Section 4. Its other lines, and the founder gate for whatever a Steward run may not land, stay |
| `CONTRIBUTING.md` § 1B | "Final merge requires founder authorization; green CI is not merge permission." | Section 1. CI alone is still not enough: section 5 |
| `founder/steward/PLAYBOOKS.md` § Change discipline | "Final integration-to-`main` merges remain human decisions" | Section 1 |
| `docs/agents/model-family-guidance.md` § 4 | "Final merge to `main`" listed as a true boundary | A boundary only for section 1's waiting rows |
| `docs/agents/upstream-watcher.md` | "Auto-merge to `main` (never — human review is invariant)" | The approval of an upstream change stays human; the merge that carries it out follows section 1 |
| `founder/GIT.md` § 3.2 and § 3.3, `founder/CLAUDE.md` § Hard Boundaries | "Marco merges the consolidation PR"; "the merge itself still routes through Marco" | Section 1 |
| `founder/CLOUD_ROUTINES.md` § Merge rule (standard variant) and its copy page | everything outside the machine policy goes under "Ready for your merge" | Section 1, for this repository |
| `founder/ROUTINES.md` routine 14 | never "merge to `main`" without "the human gate" | Section 4 for releases. Dependency changes are on the floor (open point) |
| `founder/CLOUD_ROUTINES.md` short list and merge grant (bold variant) | "tags, releases, PyPI or npm publishes" wait for the founder; a merge needs only the required checks | Section 4; section 5. Both for this repository only |
| `CLAUDE.md` § One-shot execution and `GOVERNANCE.md` § 2 | "releases" stay with the founder | Section 4 |
| Skill `gaia-steward-full` | merging into `main` has "two ratified routes and no other" | True of the Steward itself. Another agent may merge its integration pull request under section 1 |
| Skill `feature-pipeline` | stops before the final merge | Section 1 |
| Skills `epic-close`, `gaia-review-meta-close`, `gaia-quick-curate`, `gaia-full-pipeline` (standard mode), `gaia-monthly-closeout` | a founder or human gate at the final merge | Section 1. Their other human gates (L4, evidence, calibration, naming, major releases) stay |

## Enforced gates that still differ

Changing words does not open these. Each stays exactly as it is until a separate change lands.

| Gate | What it still holds |
|---|---|
| `.github/merge-authorization.json` → `unattendedPaths`, with the built-in list in `scripts/pr_merge_authorization.py` and `auto-merge-small-prs.yml` | Outside a one-shot run, the workflow merges only pull requests made of test modules. The ratification § XIII reports that it has not started at all since December; not rechecked here |
| `ABSOLUTEFLOOR` in the gate | Refuses floor paths on the unattended and one-shot routes, whatever the policy file says |
| `oneShot.profiles` and `ONESHOTFLOOR` | A one-shot landing needs a founder grant per run; the two curation profiles cannot land code, skills or `founder/**` |
| `steward-maintenance` profile → `guardPaths` | Two reviewers for guard code, a design attestation for frontend source |
| `src/gaia_cli/steward/landing.py`, `scripts/steward_drive.py` | The Steward's own landing code and driver always refuse `main` |
| `founder/steward/pr-producers.json` and `src/gaia_cli/steward/prmaintenance/evaluate.py` | Routine 19 merges registered producers only, and sends every draft or unapproved `docs/routines/*` pull request to the founder |
| `scripts/monthly_closeout/schema.py` → `HUMAN_GATED_BOUNDARIES` | `final-merge` is a held boundary of every monthly closeout |
| `tests/test_curate_command.py` | Fails unless the `gaia-quick-curate` skill says the final merge "must remain founder-gated" |
| `sync-artifacts.yml` | Publishes only after the release pull request is merged, and no workflow merges it |

## Alternatives considered

- **Widen `unattendedPaths` instead of writing a rule.** Rejected here: that route has no independent review, and the policy file is on the floor. It
  can follow as its own change.
- **Edit the outdated texts in this pull request.** Rejected: skills, workflows and policy need their own review and tests.
- **Settle the floor from the ruling's wording.** Rejected: two readings are possible and one of them loosens who may change the gate.

## Consequences

- Reviewed, green, reversible work reaches `main` without waiting for the founder.
- Agents read `CLAUDE.md` and their skills before they read an ADR. Until those texts change, some runs will still stop at the merge.
- Agents act under the founder's GitHub account, so GitHub cannot tell a founder merge from an agent's. That limit is the one
  [ratification § II](../../founder/ONESHOT_RATIFICATION_2026-12-20.md) already states. The record on the pull request is what shows who decided.
- This ADR gives no authority to tag, publish, change repository settings, rewrite history or widen a gate.

## Verification required before relying on it

1. An independent review of this text against the sources it cites.
2. The founder merges the pull request that adds it, or says to. It touches `docs/adr/**`, which is on the floor today, so it does not use the rule it writes down.
3. The founder's answer to the open point, recorded here with its date before anyone acts on Reading A.

## Rollback

| Scope | How |
|---|---|
| This ruling | `git revert -m 1 <merge commit>` through a pull request. The older texts govern again. Nothing needs rebuilding |
| One merge made under it | `git revert -m 1 <merge commit>` through a pull request, then `gaia dev docs` if registry sources or generated files were involved. A published release is not undone this way: see the [release and rollback plan](../agents/release-and-rollback.md) |
| One pull request | Add `founder-hold`, or turn it back into a draft |
