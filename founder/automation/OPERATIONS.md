# Operating the Gaia cloud fleet

Start with the [offline directory](../teach/automation-fleet.html) or [registry](registry.yaml). Check [the handoff](CAPABILITIES.md) before the first cutover. **Desired is a target, never permission to run.** Observed is dated and limited to the selected account. Missing does not mean missing everywhere. A routine is blocked until its full path works. None of these files runs a job.

## Find a job

| Dashboard | Native path |
|---|---|
| [Claude Code](https://claude.ai/code/routines) | Verify the account and workspace. Scheduled tasks → Yours → exact ID → settings, pause/resume and history. Check [Scheduled](https://claude.ai/scheduled-task) too; don't create a second copy. |
| [Antigravity](https://antigravity.google.com/) | Verify the Google identity, select Remote Conversations → Automations. Use the row switch, open the title for trigger, prompt and model, then the project for conversations and resources. Do not use Remote Control or local timers. |
| [ChatGPT](https://chatgpt.com/scheduled) | Verify email and workspace in Account, then Scheduled → task → Edit task → Advanced. Pause or resume there. Check both recurring and monitoring entries, plus prior results. |

Look for `GAIA | Gnn | Name` and previous names, not just an exact title. Compare purpose, write targets, old prompts and receipts before declaring a duplicate. Keep the identity map private. Never use an organization seat for external work without documented authorization for the data involved. A connected repository is not sufficient. Never attach restricted repositories to another organization on the strength of a prompt.

## Change control

1. **Pause:** record a private rollback snapshot of prompt, trigger, account alias, grants, environment, model, state and next fire. Pause at the provider; reload, verify no next run and check in-flight work. Update observed state. Change desired state only if intended.
2. **Edit:** while paused, compare the full prompt and source revision. Use the standard doctrine below. Inventory inherited connectors, grants and secret scope. Recheck identity before each mutation. Keep one trigger, a fresh session, notifications and the Manila zone. Verify the saved day as well as the time.
3. **Resume:** prove entitlement, remaining included capacity, dependency freshness, custody, required reviewer and the write path. A provisioning hold is a hard stop. Remove it only after review, with the schedule paused. Read the release payload back before enabling. Verify active status and next fire in Manila. Record the first real scheduled receipt separately.
4. **Migrate:** inventory → provision disabled → validate → pause and drain old owner → enable new → read back. If the form auto-enables, do not create a replacement writer. Use disabled creation or a non-executing hold and immediately pause; never overlap live writers. For rollback pause and drain the replacement first, restore the saved owner and verify its next run.
5. **Retire:** record the successor, reason, last result and rollback decision before removal. Do not delete history or change unrelated jobs.

For a provider requiring enablement for Run Now, replace the held payload with a read-only canary while paused. Verify the saved canary, exclude any imminent fire, enable, reload to confirm the state, test once, pause, then restore and recheck the held payload. Never test the live writer merely to discover what it can access.

## Gates and collisions

- Where the merge wording below differs from [ADR-0002](../../docs/adr/0002-merge-authority.md), the ADR governs.
- The [canonical prompts](../CLOUD_ROUTINES.md) are the base, not grants. Use routine body + Common + **Merge rule (standard)** + Report, subject to the stricter provider limits in this section. G14 uses only a bounded maintenance replacement body: existing approved reports, lockfile consistency and package tests. Do not restore the broader sweep when migrating. The directory digest is always the canonical reference, not a deployed hash. The [copy page](../teach/cloud-routines.html) can default to bold or remember a prior choice. Verify standard explicitly. Keep provider-specific constraints stricter than the base and hash the deployed text separately in private. Do not submit the base unchanged where the limits below intervene.
- Follow the current repository rules, [merge policy](../../.github/merge-authorization.json) and [Steward policy](../steward/POLICY.yaml). Require independent review of exact final HEAD. Self-authored PRs receive a comment, not a self-review. At most three repair rounds, or a stricter local cap. Stop on uncertainty, missing provenance or authority; never escalate the model to escape a cap. No implicit permission for public visual changes, trust/rank, L4, schemas, migrations, releases, canon or security settings.
- **G01:** inventory the existing Actions pulse. Preserve its mirror-only route. The [custody addendum](../steward/CLOUD_DAILY_BRIEF.md) was installed externally after the founder confirmed final clearance and the live check passed. Its source still describes the pre-installation state. Never fall back to ephemeral Class B dispatch, build, acceptance or local evidence. Recheck `python3 scripts/check_steward_evidence_protection.py --live` before Class B. Stop on missing protection, shared ledger, proof or independent reviewer. Do not set the evidence switch from this document. Observation and authorized Class A only when coverage and proof permit. Class C goes to the founder. G02 defers registered producers to routine 19, with its dedicated coordination and verification requirements.
- **G07/G09:** the existing Skill Scout is the intake-issue writer (Tuesday 09:00 Manila; zero to three). Keep attribution, license, actual source bytes, independent evidence, adversarial checks, open/closed issue and named-skill dedupe. Frontier produces packets and hands off to Meta, never verifies its own lead. Trending handles the manifest, authorized catalog path and human L4 packet; neither creates duplicate intake issues. Keep the existing editorial and monitoring owners. No independent revival of retired English documentation jobs: G12 consumes Steward findings and addresses broader incident-driven lessons.
- **G15:** read real scan, lane and founder output plus published CI and routine records. Include missed expected runs, stale receipts, failures, quota pressure and decisions, labeling unobservable scheduler metadata unknown. Do not infer quiet from silence. Put only sanitized material in the public record; private choices and restricted content stay private. G19 uses an isolated authorized project and private working records only. No extra monitoring scheduler.

## Environments and cost

Use the [environment reference](../CLOUD_ROUTINES.md#cloud-environment). Verify fresh checkout paths and Python, Node, Git, GitHub CLI, skills, browser and per-repo tests. On Tree, install the editable dev dependencies in isolation. For authorized mutators only, narrow the operator override to the necessary commands, rebuild the generated index with `gaia dev docs` and check `gaia whoami`. Keep HQ, integration branch, actual owner and worker attribution accurate. No evidence or decision data may live only in ephemeral storage.

Required secrets are additional API keys, not repository credentials. None are mandatory for the base fleet. Leave optional advice and fetch integrations off unless justified. Use only host-restricted, proxy-injected Bearer headers for approved keys on `api.typesafe.ai` or `api.firecrawl.dev`; no key in agent-visible variables or prompts. Do not override existing repository settings. Restrict checkout and connector access, never accept a wildcard grant.

Planned ceiling: about **140 starts/month** (calendar averages; weekday in Daily, twice monthly in Monthly). All target one hosted scheduler, including about 13 discovery starts. G07 and G17 can coincide on Wednesdays falling on the 16th. Check for actual delays or contention before changing the clocks. This is not a token forecast. Use the least expensive proven full-path tier; do not substitute for mandatory roles. Reuse workflow evidence, exit early on no change, respect each row's scope cap and record unmeasured usage as unknown. No overage or account switching for quota relief.

## Active cloud configuration

All 19 target the hosted Code scheduler under the authorized primary alias. No default environment repositories; each schedule attaches only its listed scope. Use the GitHub REST interface, not GraphQL. Verify the intended login before writes. Remove all optional connectors, disable auto-fix, enable push only and never add an API or webhook trigger. The three held Remote copies remain disabled and must not be resumed alongside the active owner.

Engineering and discovery install Tree dev dependencies in a fresh home-directory virtual environment if Tree is attached. Use the setup script location and dependency checks in the [handoff](CAPABILITIES.md#engineering). The private environment has no install script. All use limited networking and the non-secret HQ variable. G01 sets owner, worker and integration branch within the run; no shared override. Never transfer raw private reports to public GitHub, even as a fallback. For specific model selections or rollback text, check the provider under the authorized identity and compare against the private receipt, not a public account map.

## Diagnose failures

Check in order: trigger, timezone and history → plan window, concurrency and credits → account, GitHub identity and repository selection → grants and approval waits → fresh checkout, install, tools and network → exact command failure → durable evidence and independent verdict. Correct only the failing layer. A successful trigger with missing evidence is not success. Preserve a redacted receipt and stop at the cap.

- **V1** saved configuration read back including account, trigger, prompt, model and environment. Confirm project binding through a distinct manual probe in the project if the edit screen omits it. Partial is not a pass.
- **V2** fresh hosted environment demonstrably runs the necessary tools on the required repositories.
- **V3** meaningful execution including authorized disposable writes and the required PR/validation path. A read, dry run or generic Git fixture alone is insufficient.
- **V4** scheduled invocation completed with durable proof. Use `AWAITING_FIRST_SCHEDULED_RUN` only for an enabled schedule with a verified next fire.

## Refresh the directory

The YAML is the declarative source. After a provider check, update dates, state, limitations and evidence there. Keep the snapshot date in the HTML masthead aligned. From the repository root, with Python and PyYAML, check hashes and refresh only the embedded data; inspect the diff. This is an editing aid, not a runtime dependency. Digests are SHA-256 of UTF-8 fenced contents without fence newlines, joined by two LF characters, no terminal LF.

```python
import hashlib, json, pathlib, re, yaml
root = pathlib.Path("founder")
data = yaml.safe_load((root / "automation/registry.yaml").read_text(encoding="utf-8"))
source = (root / "CLOUD_ROUTINES.md").read_text(encoding="utf-8").split("## Cloud environment")[0]
blocks = re.findall(r"`{3}text\n(.*?)\n`{3}", source, re.S)
assert len(blocks) == 23 and len(data["routines"]) == 19 and data["doctrine"] == "standard"
for i, job in enumerate(data["routines"], 1):
    assert job["id"] == f"G{i:02d}"
    prompt = "\n\n".join(blocks[j] for j in (i+3, 0, 2, 3))
    assert hashlib.sha256(prompt.encode()).hexdigest() == job["sha256"], job["id"]
page = root / "teach/automation-fleet.html"
before = page.read_text(encoding="utf-8")
payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
start = '<script type="application/json" id="snapshot">'
assert before.count(start) == 1
prefix, tail = before.split(start)
page.write_text(prefix + start + payload + "</script>" + tail.split("</script>", 1)[1], encoding="utf-8")
```

If an assertion fails, compare the pinned revision, current Markdown, HTML and deployed text. Review drift before changing the digest or ownership. Never publish account identifiers, private links, raw exports, billing details or private repository names.
