# G14 Security and Supply Chain Sweep: bounded maintenance receipt, 2026-12-26

Scope of this run: the bounded defensive subset of `founder/CLOUD_ROUTINES.md` section 14. It read existing CI status, existing Dependabot alert feeds and the dependency manifests and lockfiles. It ran no scans, probes or posture queries, and changed no setting, permission, disposition or governance file. Checked at these heads: gaia-security `859fdbb`, gaia-skill-tree `9f220f57e`, gaia-skill-heaven `2d4fab3`, gaia-research `2a65b308`.

## Verdict

No dependency or action-pin change could be shipped from this session within its scope and the approved pins (reasons below). Nothing here needs a code fix today. Four items need a founder decision (below).

## What was checked

| Check | Result |
|---|---|
| Open maintenance PRs, all four repos | No Dependabot or dependency PRs are open. Open bot PRs are release (#2764, #2696) and content-engine reports (#2746, #2694, #2674) in gaia-skill-tree and the craft resync (#355) in gaia-research. Release PRs are founder-gated; #2696 (v10.0.2) is dirty against main and appears superseded by #2764 (v10.1.0). |
| CI at default-branch head | gaia-skill-tree 28 success, 17 skipped, 0 failed. gaia-research 7 of 7 success. gaia-security Foundation checks success (head unchanged since 2026-12-06). gaia-skill-heaven 24 success, 1 cancelled (see below). |
| gaia-skill-heaven `Harness compat` run 51791132691 | The `real harnesses (macos-latest, pinned, blocking)` job was cancelled after about 15 minutes with no step recorded; every other job passed, and the earlier runs on other commits passed; it is the newest run, so no later run exists yet. The workflow run itself is red because that macOS job is blocking. Cause is inferred, not confirmed, to be runner-side. Not re-run; a re-run is the founder's call. |
| gaia-security local gates | 54 unit tests pass (1 skipped), `validate-configs` reports `all_valid`, `selftest` passes. |
| Lockfile consistency | `npm ci --dry-run` succeeds for gaia-research, gaia-skill-heaven, gaia-skill-tree (root, `packages/cli-npm`, `scripts/steward-browser`). gaia-research still pins `esbuild ^0.28.1`. gaia-security has no lockfile. |
| Dependabot alert feeds | Disabled on gaia-security, gaia-skill-tree, gaia-research (HTTP 403); enabling is already in `GITHUB_SETTINGS_APPROVAL_QUEUE.md`. gaia-skill-heaven has two open medium alerts, #165 and #166 (GHSA-rr9w-vmjp-9cg9, Pillow `<= 13.0.0`, ImageMath). The advisory lists no patched version, and `Pillow==13.0.0` in `scripts/assets/requirements-lucy-*.txt` is already the latest PyPI release, so there is nothing to bump. |
| `uv.lock` in gaia-skill-tree | `uv lock --check` reports it stale (root `gaia-cli` v8.26.10 against 10.0.1, `ruff` missing). No workflow reads it (CI uses `uv pip install`), and `.github/merge-authorization.json` lists it as a gated file. No change made. |

## Action pins: not changed

Floating refs remain in gaia-skill-tree (over 100, mostly `actions/checkout@v4`, `actions/setup-python@v5`, `actions/upload-artifact@v4`, `actions/github-script@v7`), gaia-skill-heaven (28) and gaia-research (18). The commit-pinned SHAs already in the repos are all on newer majors than the floating refs (checkout v7.0.1, setup-node v7.1.0, upload-artifact v7.0.2, github-script v9.0.0). Moving to them is a major bump that needs the upstream changelog, and third-party action repositories are outside this session's repository scope, so new tag SHAs could not be resolved. The one same-major pin available is `actions/setup-python` v5.6.0 (`a26af69b`). It was left alone because `tests/upstream_watcher/test_permission_ab_workflow.py` asserts the literal `actions/setup-python@v5`, the pin would reach governed Steward and upstream workflows, and pinning one action would leave the rest floating.

## Skipped, with reason

- Stage A and B scans (`gaia_security scan`): the run prompt forbids new scans.
- `inspect-posture --github-api` and scanner pin comparison (gitleaks, osv-scanner, trivy, semgrep): need live settings queries and upstream release reads, which this run excludes.
- Re-running the cancelled macOS job: not needed, no code failure.

## Decisions for the founder

1. Allow the maintenance routine to read the `actions/*` repositories (or approve one pinned-SHA set for all four repos) so floating action refs can be moved in one reviewed PR per repo. Recommend the second: pick the pin set once. Unblocks the action-pin work in routine 14.
2. Enable Dependabot vulnerability alerts on gaia-skill-tree, gaia-research and gaia-security (queued in `GITHUB_SETTINGS_APPROVAL_QUEUE.md`). Recommend yes, alerts only, no update PRs. Unblocks an alert feed for stage B.
3. Pillow alerts #165 and #166: leave open until upstream ships a fix, or dismiss as not reachable if the lucy matte and overkill scripts never call ImageMath. Dispositions are human-only.
4. Close #2696 (stale v10.0.2 release PR, superseded by #2764) when releasing v10.1.0.
