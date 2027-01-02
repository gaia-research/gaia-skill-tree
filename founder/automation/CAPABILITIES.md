# Cloud fleet handoff · 16 December 2026

> **Dated snapshot.** Everything below is what the author's session recorded on 2026-12-16 and has not been re-read since. No other file in this repository records the founder confirmations it mentions. Where its merge wording differs from [ADR-0002](../../docs/adr/0002-merge-authority.md), the ADR governs.

[Directory](../teach/automation-fleet.html) · [Registry](registry.yaml) · [Operations](OPERATIONS.md)

**19 active schedules on one hosted scheduler. No scheduled completion yet verified.** G14 is a maintenance subset; the other 18 carry the standard prompts with stricter execution limits. No V3 or V4 claim. The monthly estimates and next times are a dated snapshot, not telemetry. This handoff covers #2697; it grants no new authority.

## Engineering

**Claude primary** — the founder confirmed workspace authorization for this specific account. No other organization account is authorized by this confirmation. Find all 19 in [Claude Code scheduled tasks](https://claude.ai/code/routines) under Yours. [Scheduled](https://claude.ai/scheduled-task) is another entrypoint, not a second owner.

Started from an empty task list. Created the environments and schedules through the hosted Code form. Reopened each task, checked the saved instructions against the intended payload, and verified the scope, environment, tier, effort, active state, Manila cadence and next fire. All use a single schedule, push notifications, no optional task connectors, no automatic PR follow-up and no local runner. No extra API or event triggers. Four jobs (G03, G16–18) use the advanced tier. Others use the engineering tier. No credit-only route selected.

| Hosted environment | Scope and checks | Remaining limits |
|---|---|---|
| gaia-engineering | G02 checked all six attached repositories via REST, matched the intended identity, confirmed push flags, read PR counts and exercised an independent reviewer. A new disposable Tree branch was pushed without new commits, compared to its expected SHA and removed. G04 ran the CLI, Actions read and a local bare Git fixture. | GraphQL refused; use REST. No actual routine PR or production change tested. A reviewer answered, but exact child runtime attribution was not independently attested. |
| gaia-discovery | G06/G07/G09. G07 fetched an official changelog and raw skill file, validated the shipped Frontier fixture, found the three required skills and loaded prefill help. | Shallow-history caveat; real prefill, catalog maintenance, complete source coverage and packet PRs untested. |
| gaia-private | G19 only. Verified one restricted and one public checkout, identity, push flags and presence of six required private files by count. Public reference is read-only by instruction. | No writing, publication or canon ratification tested. |

G02, G04 and G07 reached V2 through direct Run Now environment probes. A fourth probe for G19 established checkout isolation and file presence only; it remains V1 pending the full private tool check. These were bounded checks, not production payloads. Replaced canaries with production instructions and compared saved text. The rest are V1, even when sharing the same environment. All 19 await actual scheduled evidence. The first expected invocation at the time of inspection is G01, 10:45 Manila on 16 December. Review unexpected connector or permission failures in the run transcript; no missing tool is grounds to widen access.

The setup script runs before the agent, checks the working directory and its Tree and organization subdirectories plus the hosted Tree checkout under the user home. If Tree is present it creates `$HOME/gaia-venv`, installs the editable dev extras there and runs Gaia help. The G04 session confirmed Python 3.13, Node 22, npm, Git, GitHub CLI, browser assets and Gaia/Steward help. The G02 check confirmed Playwright loads. No default repository attachments or secrets. No operator override for unrelated tasks. Limited networking with package managers; separate allowlists for discovery sources and private work.

The [scheduled tasks](https://code.claude.com/docs/en/routines) and [cloud environment](https://code.claude.com/docs/en/claude-code-on-the-web) references distinguish hosted and self-hosted runs. The documented 100 scheduled starts/account/hour is not included usage, concurrency or a guarantee. Expect fresh clones and reclaimable VMs. A notification is not custody; inspect results and approval waits.

## Remote

**Antigravity agy** — two Google-hosted projects were provisioned, with public resources only. G06/G07/G09 were staged with non-executing holds, then paused on the Remote dashboard. G07 and G09 manual checks worked after reloading the enabled state, but exposed an unrestricted preset and no way to guarantee the required reviewer and effort. G06's readiness check showed public repository access and dry-run pushes. The weekly form offered only whole hours. All three moved to Claude at their canonical minutes, with all three Remote switches rechecked off. Never resume the standby copies without a separate safe migration.

[Remote Agents](https://antigravity.google/docs/remote-agents/) · [Automation](https://antigravity.google/docs/commands/automation/) · [Unattended permissions](https://antigravity.google/docs/learn/permissions-and-unattended-runs/). The manual web form enabled new entries on creation, unlike the documented chat flow. Never rely on a default pause. No changes to global permission settings.

## Intelligence

**ChatGPT / favor** — [Scheduled](https://chatgpt.com/scheduled) showed an empty schedule and an organization-managed workspace. The form offered Manila time, a new-chat switch and selectable model and effort. No separately authorized, isolated shell and full G15 receipt path was established. G15 runs on Claude instead. **primary** has an active weekly Skill Scout with a history of intake issues and separate editorial, queue and frontier monitoring. None is the canonical weekly brief. Other permitted sessions were not verified. No existing ChatGPT owner changed.

[Tasks](https://help.openai.com/en/articles/10291617-scheduled-tasks-in-chatgpt) documents plan-specific ceilings, monitoring and recurring tasks; notifications and connected actions depend on settings. [Codex Cloud](https://help.openai.com/en/articles/20001545-using-codex-cloud) supports separate cloud workspaces, not proof a scheduled chat can target one. [Shared usage](https://help.openai.com/en/articles/20001625-understanding-chatgpt-and-codex-shared-usage-limits) can apply even to quiet runs. No account-specific headroom or concurrency inferred. Keep usage and billing observations private.

## Existing owners

- Tree Actions: daily Steward Class A pulse and upstream watcher; weekly stale, Arbor, evidence, advisory and content jobs; monthly source dry run and star heartbeat. The separate full driver is not an active replacement. G04 consumes results. G01 must not repeat a landed repair.
- Research: daily craft resync. Heaven: weekly harness compatibility and retrieval freshness. G02, G05 and G11 consume those outputs, not parallel producers. Security uses manual/reusable checks. No Actions schedules found in the remaining two repositories. Workflow definitions do not prove a recent successful fire.
- #2001 remains open; #2105 closed; #2281 merged the narrow registered-producer route, not general merge authority. #2658 remained open but #2661 merged its ownership changes. Do not restore retired documentation tasks. #2448 closed; the [cloud brief](../steward/CLOUD_DAILY_BRIEF.md) still says NOT INSTALLED. The live protection checker returned 0. The founder subsequently confirmed final clearance. The remote preflight also passed. The external G01 prompt now includes the full custody addendum and explicitly overrides the local fallback. Its presence was verified by prompt readback, not inferred from the repository. No Class B dispatch or evidence publication was tested.
- The provider census is incomplete. No confirmed duplicate was retired. Local checks found no matching Tree automation in the inspected desktop automation definitions, user cron or Gaia-named launch agents. This is not a global absence claim.

## Verification receipt

Tree default branch: `f4884fbe43b2136494bc43104236a49f74647fb8`. Playbook: `bbe85f45fdaed98863e83c9a5122bd9d2441dc01`. Other source pins and provider observations stay in the operator receipt dated 2026-12-16.

- Extracted 19 routine bodies and the shared blocks from Markdown; decoded the copy page's preformatted blocks and compared them byte-for-byte. Hash recipe and offline parity check: [Operations](OPERATIONS.md#refresh-the-directory).
- Browser check from a local file: 19 rows, daily/weekly/monthly counts 3/12/4, combined provider/account/repository/state filters, G07 search, prompt link, reset, expanded row and 375px width without horizontal overflow.
- `python3 scripts/check_steward_evidence_protection.py --live`: protected, exit 0. Inspected Actions names, not secret values. No GitHub setting changes. No scheduled execution success, CI pass, merge, grant, paid upgrade or complete fleet coverage claimed.
