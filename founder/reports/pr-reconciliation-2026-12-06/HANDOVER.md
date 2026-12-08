# GAIA PR Reconciliation — Continuation Handover (`20261206-gaia-pr-reconciliation`)

**Timestamp:** `2026-12-08T14:15:00Z`  
**Base Reconciliation Packet:** `origin/docs/pr-reconciliation-2026-12-06` (`090bb0bfcf09bfe1d911f17c0d9ee3fe3b7230f4`)

## 1. Executed Verdicts & Merged PRs
- **`FD-01 = C` (`gaia-research#352`):** Retained Cloudflare Workers & Pages Git integration as sole production deployer; extracted `/api/version`, `next.config.mjs` SHA wiring, and Vitest + OpenNext CI build verification without redundant Cloudflare credentials (`pi-reviewer` v2 `clean`). **Merged** at `7ab8b00e9f910378e773decc4dbaea349b33b1c9`. Live `https://research.gaiaskilltree.com/api/version` verified `HTTP/2 200` (`cache-control: no-store, no-cache, must-revalidate`, `x-opennext: 1`), rolling forward cleanly to `{"commitSha":"676f20770533e29c8743a30dffa4b0f1b21c4b7a","status":"ok"}`.
- **`FD-03 = A` (`gaia-skill-tree#2661`):** Established documentation inheritance only (`pi-reviewer` v11 `clean`, rerun `47717772649` passed). **Merged** (`--merge`) at `fae36119fe32ddb84573b3a901f4d86fa5adcc21`.
- **`FD-04 = A, amended` (`gaia-research#353`):** Excluded outdated green Arbor assets (`a1-arbor-plate`, `a5-keystone-arbor`), shipped reconciled non-green WebP/SVG assets (`a1-arbor-plate-hell`, `a2-hall-stage`, `a3-observatory-floor`, `a5-keystone-ygg`), reconciled profile (`/u/` atlas + `a2-hall-stage`) and triple-bar UI (`.nav-menu-toggle`, Home `.threshold`/`.slit`, Observatory 3-slit SVG dome), and passed `check-asset-ledger.ts --strict` + `pi-reviewer` v2 `clean`. **Merged** at `676f20770533e29c8743a30dffa4b0f1b21c4b7a`.
- **`FD-05 = A` (`gaia-operator#9`):** Verified `PolicyEngine` (`ENABLE_PUBLIC_WRITE=false`), `queue-commands.ts`, `publish.stub.ts`, `marketing-tasks` boundary, `81/81` Vitest + `tsc --noEmit`, and `pi-reviewer` v1 `clean`. **Merged** at `2eb69e1b6ca8ca772e2ea7bb479db5cbe227bef5`.
- **`FD-06 = A` (`gaia-skill-tree#2566`):** Rebased onto post-`#2661` `main` (`fae36119f`), applied only the remaining verified `mattpocock/prototype` relink (`.../SKILL.md`), regenerated `gaia dev docs` projections (`build_docs.py --check` exit 0, `sync_agent_skill_mirror.py --check` + `sync_bundled_schemas.py --check` OK, 66 targeted pytest pass), recorded `Q1`–`Q9`, passed `pi-reviewer` v2 `clean` at `d5465b89499ae56b8e797161c105db93af9a84fa`, passed 16 CI checks (+2 `SKIPPED`), and **merged** (`--merge`) at `aafcc7452f73ab03624fac8f1f91421b095eb7f1` with zero premature installer or Steward activation.
- **`FD-08 = A` (`gaia-skill-heaven#311`):** Hardened across 4 `pi-reviewer` rounds (`5522546f46`, `Status: clean`), passed 16/16 PR CI checks, **squash-merged** at `41b42679ea8ce4622cb6938bb41693cb57d6b7c7`, and verified 4 post-merge `main` workflows (`smoke`-only, `b5.status: not-established`, customer `claude-zero` unaffected).

## 2. Closed Superseded PRs & Successor Mapping
- `gaia-research#326` -> **CLOSED** (`2026-12-07T00:24:56Z`), superseded by `gaia-research#352` (`7ab8b00e`).
- `gaia-research#338` (`2026-12-07T00:22:02Z`) & `gaia-research#343` (`2026-12-07T00:22:05Z`) -> **CLOSED**, superseded by `gaia-research#353` (`676f2077`).

## 3. Non-Merge Rulings & Operational Audits Recorded
- **`FD-02 = B`:** PyPI `gaia-cli` remains `10.0.0`; GitHub release `v10.0.1` remains a canary prerelease; `GAIA_JEV_ENABLED=true` is already active and resolved in `jev-advisory.yml`.
- **`OPS-R3` (`RELEASE_PAT` vs PyPI OIDC):** `publish-pypi.yml` already uses OIDC (`id-token: write`); `sync-artifacts.yml` uses `secrets.RELEASE_PAT` (with `GITHUB_TOKEN` fallback) solely to push `chore/auto-release-v*` branch/tag triggers.
- **Section 3 (`Q1`–`Q9`):** Recorded in `founder/reports/arbor-dependency-2026-11-29/DECISIONS.md` and `REPORT.md` (§7) on `main`, including `Q4` scoped `gaia.arbor-consent/v1` design for review, `Q7` `Claude Code + Pi + Agy` × `Linux + macOS + Windows` matrix, and amended `Q9` preserving Class B calibration (`POLICY.yaml` unchanged).

## 4. Held & Modernized Arbor I PRs (`FD-07 = DEFER`) + Unchanged Holds
All three Arbor I PRs remain **OPEN and Draft** (no merges, no unapproved ledger drafts/stamps, no published held report):
- **`gaia-skill-tree#2660` (`dev/arbor-i-research-20261203`):** Modernized onto post-`#2566` `main` (`6a51827d8`), refreshed `docs/graph/arbor/identity.json` + `docs/graph/gaia.json` + `docs/graph/ledger/data.json` for `mattpocock/prototype` (`2d446b28d1031e532557a1728622255a0b4c98c4`), 20 `SUCCESS` + 1 `SKIPPED` CI (incl. 42m6s `Python Package :: Test, Build, and Smoke Test` run `47893199124`), `pi-reviewer` v3 `clean`.
- **`gaia-skill-heaven#307` (`feat/arbor-i-consumer-lane-steering`):** Merged `origin/main` (post-`#311`), tightened `assertArborIdentityContext` schema constants/strict checks + rebuilt `plugins/skill-heaven/mcp/skill-summon.mjs` at `07f4a7ae83e92e0a4208f5c63b764b7c1786dfd4`, 16/16 CI `SUCCESS`, `pi-reviewer` v3 `clean`.
- **`gaia-research#349` (`research/arbor-i-campaign-20261203`):** Merged `origin/main` (`676f2077`), resolved `founder/lexicon.gaia.zero.json` + `founder/LEXICON.md`, added `CONTINUATION-METHODOLOGY-NOTES.md` and `B5-NON-VM-SANDBOX-EVALUATION.md` at `8507faf5a11d29d4847c8099ac9ff486e0b536ce`, 2/2 CI `SUCCESS`, `pi-reviewer` v2 `clean`.
- **Unchanged Holds & Exclusions:** `gaia-research#342` preserved OPEN/Draft; `STEWARD_ISSUE_HYGIENE_V2` unset; `DEF-2` (`#2586`) undisturbed; all 7 Dec 6 five-rule governance PRs (`gaia-security#3`, `gaia-skill-tree#2669`, `gaia-operator#12`, `gaia-research#351`, `agent-playbook#9`, `skill-cost#17`, `marketing-tasks#321`) untouched.

## 5. Section 5 Non-VM B5 Host Evaluation Outcome
- Documented in `gaia-research#349` (`experiments/arbor-i-campaign/B5-NON-VM-SANDBOX-EVALUATION.md`): `tower-box` `agent-box` container rejected (`CapEff=0`, `NoNewPrivs=1`, `Seccomp=2`, `unshare -Ur -> EPERM`, shared `/tmp` and live credentials); macOS Docker/VMs excluded by the no-VM rule; **Unraid `Tower` native Linux Docker sibling containers** (`Docker 29.8.2` `btrfs` observed read-only) is recommended as an **unqualified Design target** pending owner infrastructure setup + `PROBES.md` Probes 1–7 (`b5.status` remains `not-established`).

## 6. Remaining Genuine Founder Decisions
1. **`FD-B5-INFRA`:** Authorize Unraid `Tower` native Linux Docker sibling-container + egress-proxy B5 qualification rig so Probes 1–7 can be executed.
2. **`FD-Q9`:** Review and ratify the amended four-tier `Q9` Steward calibration/sensor model before any `POLICY.yaml` update or `S1` implementation.
3. **`FD-Q4`:** Review the `gaia.arbor-consent/v1` scoped consent, revocation, and teardown schema staged in `DECISIONS.md` before `T2`–`T3` / `H2`.
4. **`FD-OPS-R3`:** Owner/admin action to rotate `RELEASE_PAT` or migrate `sync-artifacts.yml` push auth to a scoped GitHub App / fine-grained PAT (`publish-pypi.yml` already uses OIDC).
5. **`FD-ARBOR-I`:** Eventual go/no-go authorization for the held Arbor I release (`Tree #2660` -> `Heaven #307` -> `Research #349`) once calibrated experiments and B5 qualification finish.
