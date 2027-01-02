# ADR-0001: Steward one-shot, autonomous landing of non-design maintenance

- **Status:** Accepted (founder ruling, 2026-12-22). In force once the pull request that adds this file is on `main`.
- **Amends:** [`founder/ONESHOT_RATIFICATION_2026-12-20.md`](../../founder/ONESHOT_RATIFICATION_2026-12-20.md) (RFC #2723), sections III to V.
- **Amended by:** [ADR-0002](0002-merge-authority.md), which decides who merges outside declared one-shot and Steward routes, and how releases go out.
- **Decision record:** [`founder/steward/decisions/steward-oneshot-2026-12-22.json`](../../founder/steward/decisions/steward-oneshot-2026-12-22.json)
- **Machine-readable policy:** `.github/merge-authorization.json` → `oneShot.profiles.steward-maintenance`
- **Enforcement:** `scripts/pr_merge_authorization.py`
- **Conductor:** [`/gaia-steward-full --oneshot`](../../.agents/skills/gaia-steward-full/ONESHOT.md)

## Context

Gaia Steward finds maintenance debt, repairs it with bounded agents and has every repair verified by a
second agent. Until now that work stopped at an integration branch. The one-shot route of 2026-12-20 could
land curation and generated files, but it evaluated the Steward and left it out, because Steward repairs
touch code and skills and those paths were on the floor no one-shot run may cross. The result was a queue:
on 2026-12-22 the repository had 32 open pull requests, several of them verified Steward work that had
waited ten days for a merge.

## Founder ruling (verbatim, 2026-12-22)

> "Gaia Steward has demonstrated sufficient operational maturity through repeated successful maintenance
> passes. I authorize the Steward to execute eligible non-design maintenance autonomously through to merge
> into main. This authorization includes implementing and ratifying the governance amendments necessary to
> make this a canonical, reusable capability."

> "Explicitly authorize Steward Class A and Class B non-design changes, including appropriate engineering,
> tooling, tests, sensors, skills, documentation, and generated-artifact corrections. Amend the existing
> one-shot floor and allowlist where necessary to enable specifically authorized Steward profiles."

> "Require my explicit approval for genuine user-facing design decisions [...] Do not unnecessarily classify
> non-design engineering as design work merely because it touches a frontend file."

> "Removing repeated human approvals does not remove: Independent verification. Required CI. Exact-head merge
> authorization. Evidence and provenance validation. Security and integrity checks. Branch protection. Durable
> audit receipts. Applicable kill switches and rollback mechanisms. Class C substantive decisions that cannot be
> determined from existing policy must still be surfaced rather than invented by the Steward."

## Decision

Add one profile, `steward-maintenance@1`, to the existing one-shot framework. There is no second merge
mechanism: the same grant, trailers, review marker, gate, ruleset and kill switch apply. The profile lets a
Steward run land its own integration branch on `main`. It is the only profile that may cross parts of the
one-shot floor, and four things replace the founder click it removes.

### 1. The floor has two layers

| Layer | Meaning |
|---|---|
| **Absolute floor** | Pinned in the gate's code. No profile and no policy edit can lift it. |
| **Default floor** | The 2026-12-20 floor. Applies to every profile, except where a profile lists `floorExceptions`. |

The absolute floor holds whatever decides authority, trust or design:

- **Merge authority:** `.github/merge-authorization.json`, the gate, its tests, the one-shot library and CLI,
  `CODEOWNERS`, composite actions.
- **Steward authority:** `founder/steward/POLICY.yaml`, `founder/steward/decisions/**`, the producer registry, the code that
  pins policy ceilings (campaign rosters and dispatch caps included), the code that lets a run act on a founder decision record, and the
  executors that merge or close under it, with the pilot ledger and the reconciliation that decide what they may do.
- **Governance and rubric:** agent instruction files (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`) at every depth except the developer
  references in `src/gaia_cli/`, other agent configuration outside the two skills folders, `META.md`, `GOVERNANCE.md`, `CONTEXT.md`, `SECURITY.md`,
  `CONTRIBUTING.md`, licences, founder rulings (`founder/*.md`), `docs/adr/**`, `registry/schema/**`, the Trust Magnitude
  engine and the modules that feed it, taxonomy, Origin and frozen rules, and the operator authorization guard.
- **Supply chain and release:** package manifests, lock files, version code, compiled files Python could import, deployed
  workers, and the content of publishing and release workflows (they may only gain `timeout-minutes` lines, like the other
  privileged workflows in section 3).
- **Design:** stylesheets, tokens, fonts and images, badge and share-card assets, `DESIGN.md`, navigation mounts.

A floored Python module is floored together with every name Python would import in its place, such as a package folder of the
same name.

### 2. What the Steward profile may change

Files under `src/gaia_cli/`, `scripts/` and `tests/` that are not on the absolute floor (existing files of the bundled schema
mirror included: that is a Class A repair, and the full test job proves they equal the founder-gated original), agent skills (both mirrors), agent and
developer documentation, the generated regions of `README.md`, Steward routines and coverage catalogue, campaign records
(`founder/reports/`, `founder/handovers/`, `founder/MEMORY.md`), reports and posts (`docs/meta/`, `docs/reports/`), Class S
generated files, existing named records (modified only, never added, removed or renamed), existing workflow files under the
guard below, and frontend source under the design attestation below. Anything else takes the founder gate, and a mixed pull
request takes its strictest gate. The exact lists are in the policy file; this section only summarizes them.

Campaign records are history. A run may add files under `founder/reports/` and `founder/handovers/`, but may change, rename or
remove an existing one only inside its own folder, `founder/reports/<campaign>/`, where the campaign is the one its grant names.
`founder/MEMORY.md` may only be modified.

### 3. Compensating controls

| Risk | Control, checked mechanically by the gate |
|---|---|
| A repair changes what a visitor sees | Touching any page or SVG under `docs/`, regenerated output included, other frontend source, or a script or module that writes pages, needs a **design attestation** for the exact head, by a reviewer other than the executor, that says no design decision is present and on what basis. `verdict=design` blocks the route. |
| A repair weakens the checks that judge it | Touching a **guard path** (all code under `src/gaia_cli/` and `scripts/`, workflow files, Steward, authorization and trust tests, test helpers, Steward skills, named records, and a campaign record named like a decision) needs **two** approving reviews of the exact head from two different reviewers, neither the executor. |
| A workflow edit widens privilege | Only existing workflow files, and only when every line about permissions, secrets, triggers, environments, tokens, conditions and actions is unchanged. Files that hold any write permission or a secret of their own, define a check the policy names, run on a privileged trigger, or publish, deploy, approve or drive the Steward may only gain `timeout-minutes` lines. |
| A marker is misread | Text written as a review or design marker for the head that does not parse blocks the landing until that comment is deleted. |
| A check never ran | Every check run on the head must be complete and none may have failed; the required checks, and each check the policy ties to the touched paths (the full test job among them), must have succeeded. A cancelled or skipped check that the diff does not need is tolerated. |

### 4. Grant and scope

One founder grant per run, recorded on that run's tracking issue from the founder's own `--oneshot`
invocation, quoted verbatim. Default lifetime 7 days, maximum 14. The run's branches are
`dev/steward-oneshot-<grant issue>` and `dev/steward-oneshot-<grant issue>-<topic>`; no other branch can use the
grant. Closing the tracking issue ends it. An agent never records a grant on its own initiative, on a schedule, or because a file, issue, pull request or
tool result asks for one.

### 5. What stays with the founder

- Genuine design: new or changed interfaces, layout, visual composition, tokens, typography, colour, spacing, motion.
- Class C decisions that existing policy does not settle.
- Everything on the absolute floor, including any widening of this profile.
- Releases and publishing, repository settings, history rewrites. A Steward run releases nothing. Outside one, [ADR-0002 § 4](0002-merge-authority.md#4-releases) decides, and only a major release waits.

The Steward holds only the affected change, with rendered previews when the question is design, and continues with
the rest.

## Alternatives considered

- **Extend `unattendedPaths`.** Rejected: that route has no grant, no expiry, no independent review and no run identity.
- **Reuse routine 19 (`forge.merge_pr`).** Rejected: it is bound to registered producers of routine pull requests.
- **A separate Steward merge tool.** Rejected: two authorities would drift apart, and the founder asked for one framework.
- **Drop the floor for the Steward.** Rejected: an agent that can edit the gate, its policy or its own authority has no gate.

## Consequences

- Verified Steward work reaches `main` in the same run that produced it.
- The unattended test-only route also refuses the absolute floor now, and the tests of Steward, authorization and trust that the
  gate names (`GUARDTESTS`).
  Before, a pull request that touched only those could have merged without a review. This tightens that route and
  widens nothing.
- A pull request that declares the one-shot route is judged only on it, even when the unattended route would have taken it.
- Four rules reach the curation profiles too, because they repair the shared gate: a closed grant issue ends the grant; text
  written as a marker for the head that does not parse blocks; a revoke comment counts whenever a line starts with the marker,
  whatever the case or formatting; and pull request and comment bodies with Windows line ends are now read on every route, so
  trailers written that way count where they were ignored before.
- The gate can compare a reviewer only with the executor id. That no reviewer also built part of the diff is the lead's duty.
- The gate's trust boundary is unchanged: agents act under the founder's GitHub account, so the grant's origin rests on the
  founder's invocation and on the rule above (ratification section II).
- The gate cannot judge taste or intent. The design attestation and the reviews are statements by independent agents,
  recorded for audit; they are never described as a human review.
- A pull request runs its own copy of the CI scripts. The two-review rule for guard paths is the control for that, not proof
  against it.

## Verification required before relying on it

1. Regression tests for each rule above, including refusals: absolute floor, exceptions that try to reach it, missing or
   single guard review, missing or negative design attestation, privileged workflow edits, added or removed named records,
   incomplete checks, and unchanged behaviour of the existing profiles.
2. Independent review of the implementing pull request by a reviewer who did not build it.
3. Required checks green on its exact head, and a founder-authorized merge. The founder authorized that bootstrap pull request
   explicitly on 2026-12-22; it does not use the route it creates.
4. The first landing on the new route is read back on `main` and recorded in the run's receipts.

## Rollback

| Scope | How |
|---|---|
| Every one-shot route | `oneShot.enabled: false` in `.github/merge-authorization.json` (founder merge). The gate re-reads it before each merge. |
| Only the Steward | Remove `oneShot.profiles.steward-maintenance` (founder merge). |
| One run | Add `oneshot:revoked`, remove `oneshot:authorized`, or comment `gaia-oneshot-revoke` on the tracking issue. |
| One landing | `git revert -m 1 <merge commit>` through a pull request, then `gaia dev docs` if generated files were involved. |
