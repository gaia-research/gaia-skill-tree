# HOLD-079 — OG PNG workflow dossier

**Disposition: research complete; no patch, dispatch, or custody change.** The founder chose `research_case - PRIORITIZE`; the card defines `research_case` as research only. The update mentions patching a clear fix, but the governing brief says the verbatim answer controls where they differ. Request a Lead disposition before changing the workflow or its deployment model.

## Why the Steward item escalated

`debt:workflow_hygiene:github-workflows-og-png-regen-yml:6a4f58e5855fcb87` was the missing-job-timeout repair, not a failed conversion. The original `c1c1c5fdf` added a five-minute timeout; the >24-hour pause escalated its build before verification (`founder/steward/decisions/steward-wave2a-reverify-2026-11-24.json`). The later preserved attempt, `a67626338`, adds the same timeout; `holds.json` records mechanical `attributionFailed` after the PR census TTL expired. Neither attempt changes how PNGs publish; neither was replayed.

## Does it work now?

Targeted serial observations: `gh run list --workflow og-png-regen.yml --limit 4`, then the named run logs. No dispatch or write.

| Path | Verified result |
|---|---|
| [Changed PNGs on main, run 46086524595](https://github.com/gaia-research/gaia-skill-tree/actions/runs/46086524595) | 348/348 PNGs generated; `Commit PNGs` rejected with GH013 on `refs/heads/main`. |
| [Changed PNGs on a feature branch, run 46091956849](https://github.com/gaia-research/gaia-skill-tree/actions/runs/46091956849) | 348/348 generated; pushed `ab7e7f6..fe9c79d` to `design/share-cards-refresh` (254 changed files). Then normal PR #2559 landed the PNGs. |
| [Latest main run, 46096267622](https://github.com/gaia-research/gaia-skill-tree/actions/runs/46096267622) | 348/348 generated, `Everything up-to-date`. Success was a no-op for publication, not proof of write access. |
| Local sample, `gaia-research/ci-churn.svg` | Actual checked-in Node renderer, sharp 0.35.5, scratch tree: 1/1 PNG, 1200 × 630 RGBA. No repo bytes touched. |

At meta base `8a257fdff`, `.github/workflows/og-png-regen.yml` directly pushes the checked-out branch with `contents: write`; its automatic entry point is a path-filtered `main` push. This can render then fail to publish if PNGs are not already in the PR. A timeout alone cannot fix that. The render ran in roughly 27 seconds in the latest no-op.

## Recommendation

Retain the proven normal-PR path: rasterize and commit on the authorized feature branch **before** it merges, with explicit changed-path verification. Convert the automatic main path to a read-only parity check with clear instructions (and optional artifact output) on differences, rather than attempt a protected-branch push. Keep feature-branch manual dispatch as the write route, scope staging to generated PNG files, and add a bounded job timeout. Do not relax rulesets or grant bypass credentials. Before coding, confirm whether unattended PNG publication is a hard requirement: if so, a separately authorized bot-PR path and explicit token/CI permission proof are needed; no current evidence establishes that path.
