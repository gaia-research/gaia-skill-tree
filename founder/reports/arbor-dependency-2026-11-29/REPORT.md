# Arbor-owned dependency intelligence and Skill Heaven summon preparation

**Date:** 2026-11-29 (reconciled 2026-12-06 under `FD-06 = A`; 2026-12-08 verdicts recorded) · **Status:** evidence report + D1 `mattpocock/prototype` relink + recorded `Q1`–`Q9` & `FD-Q4`/`FD-Q9`/`FD-B5-INFRA`/`FD-OPS-R3`/`FD-ARBOR-I` rulings (`DECISIONS.md`). Approved architectural direction (`Q1`–`Q9`, `FD-Q4` consent/ownership/cleanup design, `FD-Q9` four-tier Steward direction) stays separated from gated implementation slices (`T1` contract schema ratification; `T2`–`T3`, `H1`–`H2`, `S1`, `W1` PRs & conformance tests); `founder/steward/POLICY.yaml` remains unchanged.
**Coordination:** Tree [#2563](https://github.com/gaia-research/gaia-skill-tree/issues/2563) (owner map) · Heaven [#301](https://github.com/gaia-research/gaia-skill-heaven/issues/301) (summon audit) · reuses Tree #2063, #1712, #2084 and Heaven #199, #210, #211.
**Pinned state read:** `gaia-skill-tree@cdc9c32a` · `gaia-skill-heaven@4bcb144` (both equal to `origin/main` at read time).
**Founder decisions:** recorded verbatim in [`DECISIONS.md`](DECISIONS.md). The review surface is the claude.ai Artifact "Arbor Dependency & Installation Decision Board" (https://claude.ai/artifact/1gQXmVbkSyGVuzTYpmLo13, private to the owner). The repo stays the record.

The founder directive (2026-11-29) makes Arbor the owner of operational dependency intelligence and install planning. Skill Heaven summons and prepares environments from Arbor's contract and does not grow its own installer. This report measures what exists against that directive. It proposes the smallest contract that fits, and lists the decisions that block implementation.

---

## 1. Verified inventory

Status words: **implemented**, **partial**, **missing**. Each claim was read or run by a reconnaissance agent and spot-checked by the lead. The spot-checks are listed in §9. Full agent reports are under [`evidence/`](evidence/).

### 1.1 Tree (gaia-skill-tree)

| Surface | What it actually does | Gap |
|---|---|---|
| `gaia install` / `gaia skills install` (`src/gaia_cli/install.py`) | `git clone --depth 1` into `~/.gaia/skills/<owner>/<repo>`. It confines the source path, requires a file named exactly `SKILL.md`, then symlinks into `.agents/skills`, `.claude/skills`, or `$GAIA_HOME` (global). It refuses `installable: false` and writes `.gaia/install-manifest.json`. **git is the only subprocess.** | No plan/dry-run mode. No dependency step. Receipts carry no digests. No per-harness targets beyond `.agents`/`.claude`. |
| `uninstall_skill` (`install.py:680`) | Removes the link and the manifest entry. | No removal receipt. Never touches anything beyond the skill link. |
| `support.py` | Pinned suite support-component installer with its own receipt (#2084 lane). | Dormant: `registry/support/components.json` is absent. |
| `scripts/install_parity.py` | Operator diagnostic. Compares `gaia install` and `npx skills add` file trees by SHA-256. Checks only `git`, `node` and `npm` on the host. | Never probes a skill's own executables. Deliberately not a CI gate. |
| `gaia.installability/v1` (`registry/installability/`, `docs/graph/installability/index.json`) | Offline projection with states `materializable`, `not-materializable` and `unknown` (13 reasons). | **0 observations. 483/483 skills are `unknown/not-observed`.** "Materializable" means skill files were copied, not that the skill can run. |
| Canonical schema (`registry/schema/namedSkill.schema.json`) | `installable` (bool), `links.github`, `suiteComponents`/`suiteRef`, `upstream`, `installations` (adoption log: `userId`, `installedAt`). Generic nodes carry `prerequisites` (skill-graph). | **No typed field for CLI, runtime, package, service, credential or harness feature.** |
| Arbor (`registry/arbor/`) | 15 behavioural contracts (`gaia.arbor-*/v1`): declarations, receipts, interpretations, pairwise edges, HH envelopes, pins, instruction observations, runtime, skill index. Projected to `docs/graph/arbor/` by `build_docs.py`. | No contract models operational dependencies. |
| Public API / website | 33 `docs/api/v1/skills/*.json` files expose `installable`. `skill-explorer.js:1130` reads it. | No dependency fields. The installability projection is not exposed in the API (inferred from sampling). |

Tests run: `test_installability`, `test_share` and `test_dev_docs_installability_order` (55 passed); `test_install`, `test_suite_install` and `test_support_components` (108 passed, 5 skipped).

### 1.2 Heaven (gaia-skill-heaven)

Summon data flow:

1. `/summon` calls the bundled MCP `skill-summon`. It exposes two tools, `summon` and `campaign`.
2. Ranking uses BM25F, optionally with Jev.
3. Installability is applied: only exact verified negatives withhold a skill, and unknown never blocks (`summon.ts:693-700`).
4. `preview: true` writes nothing.
5. Otherwise the source is git-cloned into `<session>/cache` (`clone.ts:147`, the only skill-path spawn). The skill directory is then copied into `<tmpdir>/skill-summon-session-XXXX/skills/<id>`. Symlinks are refused, paths are realpath-confined, `.git` is excluded, and `session.json` records sha256, file count and commit.
6. The card returns a path. The agent reads `SKILL.md` itself, and scripts stay inert.
7. Cleanup: a 4 h TTL (7 d when resumable), plus a background reaper with claim/uid ownership checks.

| Capability (Heaven #301 list) | Today |
|---|---|
| a. Isolated per-session environment | **partial**: a session directory exists, with no `bin/`, venv or `node_modules` |
| b. Provision CLIs, packages or helper scripts | **cannot**: no installer call anywhere |
| c. Expose tools without host config change | **cannot**: no mechanism. The pilot (§4) shows absolute-path invocation works. |
| d. Persist approved tools | **partial**: only within a session/resume. P3 forbids host mutation. |
| e. Detect already-installed dependencies | **cannot** |
| f. Resolve or refuse version conflicts | **cannot**: no dependency model |
| g. Reuse without owning | **cannot**: concept absent |
| h. Roll back failed preparation | **partial**: a failed copy returns `ok:false` and the transient clone is discarded |
| i. Remove session-owned resources only | **can**, for the session root (claims, uid checks, quarantine): a reusable pattern |
| j. Verify function rather than trust install output | **cannot**: only SKILL.md hash and path checks |
| k. Distinct native / Essence / blocked receipts | **cannot**: no Essence or readiness type anywhere |

**Core and Core + Console** (`packages/status/src/install-plan.ts`, `docs/INSTALL-PROFILES.md`) register the *Skill Heaven plugin itself* into a harness. They are persistent, human-initiated and host-level, and know nothing about a summoned skill's dependencies. They must not be renamed or reused as per-skill preparation.

Pinned summon evidence exists in `plugins/skill-heaven/PROBE.md` for:

- Codex 0.146.0 and 0.161.0
- Hermes 0.20.0
- Claude Code 2.1.237, 2.1.272 and 2.1.294
- Antigravity 1.3.1
- Pi 1.0.4
- Grok 1.0.5 (runtime) and 1.0.46 (static only)

None of these probes covers dependency preparation.

Tests run: 11 summon/installer/authority files, 319/319 passed. The full `packages/skill-summon` suite had 731 passed, 3 failed and 1 skipped. The failures are `campaign-u1` and `hermetic-session-env` ×2 (artifact write and descendant reaping). The sandbox ran as uid 0, which plausibly explains them, but they were not investigated and are not claimed as product defects.

### 1.3 Lifecycle map

| Stage | Tree today | Heaven today | Owner after the directive | Gap |
|---|---|---|---|---|
| Discover | `gaia skills list/search` (implemented) | `summon` ranking (implemented) | unchanged | none |
| Summon | — | session materialization (implemented) | Heaven | none |
| Inspect requirements | untyped prose (186 placeholders) | nothing | **Arbor** contract; Heaven reads it | **missing contract and data** |
| Preflight | source-only validators | installability negatives only | Arbor plan (pure); Heaven renders it | **missing** |
| Propose preparation | — | — | Arbor plan; Heaven offers the four options | **missing** |
| Consent | share-bundle picker; `--list` picker | `/skill-hell` arms *discovery* only (#210/#211) | Heaven asks, per plan and per scope | **missing**. Arming ≠ install consent. |
| Prepare | clone + symlink of skill files | copy into session root | executor (decision Q3) | **missing** for dependencies |
| Verify | `install_parity` (0 published observations) | SKILL.md hash | Arbor probe definitions; observation receipts | **missing** functional probes |
| Execute | — | agent reads the body | Heaven (receipt: native / reduced / blocked) | **missing** receipts |
| Release / retain | uninstall link + manifest | session reaper | executor owns its own writes only | **missing** owned/borrowed ledger |
| Observe drift | upstream watcher, Arbor instruction drift, route/hash staleness | weekly `harness-compat`, `retrieval-freshness` | Steward sensors (observations only) | **partial** (§6) |

---

## 2. Ownership reconciliation

Five existing graphs or ledgers must stay distinct. The directive adds a sixth and must not blur the others.

| Layer | Owns | Must never |
|---|---|---|
| **Yggdrasil** (canonical `registry/nodes`, `registry/named`) | skill identity, generic/named, suites, fusion prerequisites, rank, trust, Origin. Also suite-scoped **support skills** (#2084, ruled 2026-10-13). | carry install recipes or imply that a prerequisite edge is an install dependency |
| **Arbor behavioural** (existing 15 contracts) | expert declarations, focused receipts, governed interpretations, pairwise interaction edges (`stabilizes`, `unlocks`, …) | read structural fields, or let `unlocks` imply a dependency |
| **Arbor operational** (proposed, this report) | dependency entities, skill→dependency requirements, install methods, probe definitions, environment observations, plan contract | change rank, trust, behavioural support or HH stamps |
| **Research HH / benchmark** (gaia-research) | Hell/Heaven outcomes and stamps, cost via `gaia-research/skill-cost` | be inferred from installability or readiness |
| **Heaven runtime** | session lifecycle, consent UX, Essence adaptation, run receipts | install from its own manifest, or treat arming as consent |
| **Steward** | observations, debt, freshness scheduling | install, change trust or rank, or upgrade authority |

**Reconciling #2063 with the directive.** On 2026-10-10 #2063 asked for "typed dependency fields in canonical skill metadata". The 2026-11-29 directive puts that data under Arbor. Both are satisfied if the Arbor operational sidecar is canonical Tree registry data (`registry/arbor/…`, validated, Verifier-gated, projected by `gaia dev docs`). It is not frontmatter on the named skill. Two facts make the sidecar the safer home:

1. **Behavioural identity.** Arbor pins hash every non-prestige frontmatter field (`gaia.arbor-behavioral-identity/v1`, new fields fail closed). Adding dependency fields to named-skill frontmatter would change the behavioural digest of every annotated skill. That would make every applicable Arbor claim on it inapplicable. A sidecar leaves canonical bytes untouched.
2. **Many-to-many.** One CLI (`graphify`, `firecrawl`, `gh`) is shared by several skills. Per-skill frontmatter would duplicate dependency identity and invite drift. A dependency catalog keyed by stable IDs avoids it.

**#2084 is not reopened.** Support skills are Yggdrasil suite components. A support skill another skill needs at runtime is a *skill* relation and stays in Yggdrasil. The operational graph covers non-skill dependencies only.

---

## 3. Proposed Arbor operational contract (draft, not ratified)

This is the smallest extension that fits existing Arbor machinery. It is offered so the founder decisions have something concrete to approve or reject. Every name is provisional.

### 3.1 Records

| Contract | Purpose | Store |
|---|---|---|
| `gaia.arbor-dependency/v1` | One dependency entity. `dependencyId` (e.g. `executable:graphify`, `credential:FIRECRAWL_API_KEY`, `service:firecrawl-hosted`, `harness-feature:subagent-tool`). `kind` ∈ executable · runtime · package · helper-script · service · credential · harness-feature. Identity (package ecosystem + name), `provides`, `conflictsWith`, licence, cost class (`none`, `metered`, `paid`, `unknown`). | `registry/arbor/operational/dependencies/<sha256>.json` (immutable, import-gated like declarations) |
| `gaia.arbor-install-method/v1` (embedded or separate) | Allowlisted ecosystem (`pypi-venv`, `npm-prefix`, `uv-tool`, …). Argv **template** with typed slots and no shell. Scopes it supports (`session`, `project`, `user`). Privilege (`none` only in v1), network hosts, persistence, rollback (`remove-prefix`, …). Source provenance. | inside the dependency record |
| `gaia.arbor-requirement-declaration/v1` | Skill → dependencies. Each requirement has `role` (required · optional · alternative, with `group` · native-only), `versionConstraint`, `surface` (which part of the skill needs it, e.g. CLI vs API integration), applicability (`os`, `arch`, `harnesses`) and credentials. `authority.tier` ∈ `upstream-declared` (must cite `<owner>/<repo>@<commit>:<path> (sha256 …)`, re-verified offline like today's baselines) · `curator-asserted`. An explicit `declaresNone` is allowed only as `upstream-declared`. | `registry/arbor/operational/requirements/<sha256>.json` |
| `gaia.arbor-environment-observation/v1` | A conclusion-free probe receipt, like `benchmark-receipt`. Environment fingerprint (os, arch, harness + version, runtime versions), dependency, probe id, raw outcome (`absent`, `present`, `version-mismatch`, `probe-passed`, `probe-failed`, `error`), tool versions and timestamps. | `registry/arbor/operational/observations/<sha256>.json` |
| `gaia.arbor-operational/v1` (projection) | Per skill: the requirements with status. Coverage is one of `not-evaluated` (default for all 483 today), `declared-partial`, `declared-complete`, `declares-none`. Probes and the latest observation per environment class. `absenceMeaning: "not-evaluated"`. | `registry/arbor/operational/index.json` → `docs/graph/arbor/operational/index.json` |
| `gaia.arbor-prep-plan/v1` + `gaia.arbor-prep-receipt/v1` | A pure, deterministic plan for (skill, environment fingerprint, requested scope). Steps carry resolved argv arrays and their effects. The plan digest is what consent approves. The receipt records each step outcome, ownership (`owned`, `borrowed-preexisting`), probe results and the final readiness. | plans are runtime-only; receipts are written where the executor ran |

### 3.2 Rules carried over from Arbor (no new doctrine)

- **Unknown stays unknown.** Absence of a requirement record is `not-evaluated`, never "no dependencies". No consumer may render it as ready, safe or none.
- **Applicability reuses pins and instruction observations.** A requirement declaration pins the skill's `contentSha256` and cites upstream bytes. When the upstream instructions drift (`instruction-changed`), the requirements become inapplicable and project as `stale`. Nothing new is invented for freshness.
- **Observations never classify.** As with receipts, a governed interpretation (or a founder-set readiness rule, see Q5) turns observations into "ready"; a probe receipt alone does not.
- **Fields rejected recursively:** stars, rank, Trust Magnitude, grade, prerequisites, fusion, suiteComponents, HH stamps.
- **One contract, many readers.** Tree CLI, Python models, public JSON, the website and Heaven all read `gaia.arbor-operational/v1`. Unsupported versions fail closed to `unknown`. Heaven vendors a pure reader plus a parity fixture (the D6 pattern), not Tree code.

### 3.3 Readiness ladder (independent facts, never collapsed)

`skill-summoned` → `artifact-available` → `dependencies-present` → `environment-configured` → `functional-probe-passed`, then one execution outcome:

- **native**: all required dependencies probe-passed in this environment.
- **essence-reduced**: running with what is present. The receipt lists every missing requirement and its consequence.
- **blocked**: a native-only requirement is missing, or a policy refusal.
- **declined**: the user chose not to proceed.

### 3.4 Worked example (data are upstream-declared where cited, otherwise unknown)

- `executable:graphify` (PyPI `graphifyy`; pilot observed 0.9.123). Required by `safishamsi/graphify` and `mbtiongson1/graphify-triage`. That is the shared-CLI case: preparing for one must detect an existing install and must not uninstall it under the other.
- `credential:FIRECRAWL_API_KEY`. Declared `required: true` upstream in the `inputs:` block of five Firecrawl skills, for the **API-integration surface**. The pilot ran the Firecrawl CLI 1.30.0 `scrape` with no key and it succeeded, making one outbound request to Firecrawl's hosted service for `https://example.com`. The CLI's keyless cost, rate limits and egress terms are therefore `unknown`, not "free". This is why `surface` is a required field.

---

## 4. Skill Heaven preparation feasibility

### 4.1 Pilot (disposable, real HOME untouched)

Script: [`evidence/pilot/session-prep-pilot.sh`](evidence/pilot/session-prep-pilot.sh). The log was produced by the as-run version (sha256 `703a1f8c…51fed42`, committed in `36194537`). The current revision, after `/code-review`:
- checks venv creation
- scans the caller's real `$HOME` instead of assuming `/root`
- takes the CA bundle from the environment
- runs the keyless Firecrawl scrape only with `PILOT_ALLOW_EGRESS=1`

Log: [`evidence/pilot/pilot.log`](evidence/pilot/pilot.log). Host temp-file names and Firecrawl scrape IDs are redacted.

Environment: Ubuntu 24.04.5, Linux 6.18 x86_64, Python 3.13.18, Node 22.23.5, npm 10.9.9, run from a Claude Code 2.1.332 Bash tool. Every write went to a `mktemp` root with `HOME` redirected to a fake home inside it.

| Observation | Variant A: caches default | Variant B: caches pinned to session |
|---|---|---|
| `pip install graphifyy` into session venv | ok, 10 s | ok, 14 s |
| `npm install --prefix <session> firecrawl-cli` | ok, 3 s | ok, 4 s |
| `graphify --version` by **absolute path**, no venv activation, no PATH change | `graphify 0.9.123` | same |
| `firecrawl --version` by absolute path | `1.30.0` | same |
| Writes into (fake) HOME | **63 MB**: `~/.cache/pip`, `~/.npm` cache and logs, `~/.config/firecrawl-cli/` | **16 KB**: `~/.config/firecrawl-cli/interact-session.json` still written. The CLI ignored `XDG_CONFIG_HOME` and only a redirected `HOME` contained it. |
| Session size | 196 MB | 286 MB |
| Cleanup by removing the session root | complete | complete |
| Writes to real HOME, `/usr/local`, `/etc` | none | none |

What the pilot establishes:

1. Session-only preparation of user-space CLIs is **feasible** on POSIX without touching host PATH or config. Tools are exposed by absolute path in the summon card.
2. **Confinement needs more than install flags.** Package-manager caches and the tools' own config writes escape unless `HOME` (and XDG and cache variables) are redirected for both install *and* invocation. Running with a redirected HOME also hides the user's existing tool auth. That is safer, but it is a behaviour change the receipt must disclose.
3. Session preparation costs real time and disk (about 15 s and 200–290 MB for two CLIs). The 4 h session TTL means repeated summons re-pay it. This bears on Q4.
4. Install exit 0 says nothing about function. Only the probe step established the versions.

### 4.2 Scope verdicts

| Scope / Target | Verdict | Basis |
|---|---|---|
| Per-invocation (preview) | **supported today** | `preview: true`, no writes |
| Per-session, skill files | **supported today** | session materialization + reaper |
| Per-session, user-space CLI/package (pip venv, npm prefix) | **feasible, not implemented** | pilot §4.1, POSIX only, network required |
| Per-session, credentials | **unsupported by design**: never stored; the user supplies them per run (Q6) | SECURITY.md, #199 non-goals |
| Per-session, daemons / system packages / privileged installs / restarts | **unsupported in v1**: must project `blocked` or `essence-reduced` (Q6, Q8) | no unauthorized elevation in v1 |
| Per-project / user-global persistent | **approved in Q3 (`Tree`-owned), not yet implemented**; gated on `T1`–`T3` & explicit consent | P3; #2063 |
| Agent runtimes (`Q7` initial target) | **Claude Code + Pi + Agy** across **Linux + macOS + Windows** via environment-specific adapters | Q7 ruling 2026-12-06; support claimed only to verified extent |
| Windows | **in-scope per Q7 (not excluded); currently unverified/unprobed** — disclose as `reduced` / unverified until Windows adapters and probes pass CI | Q7 ruling 2026-12-06; not yet tested |
| Harness exposure | **verified only for a Bash-tool harness** (Claude Code 2.1.332); Pi and Agy adapters remain to be probed and verified under Q7 | `PROBE.md` lacks dependency probes |

---

## 5. Coverage denominators and gap ledger

Denominators (verified by command at the historical 2026-11-29 baseline `cdc9c32a`, prior to subsequent `main` updates and PR modernization). Of the 3 originally identified D1 link fixes, `yonatangross/rag-retrieval` and `mattpocock/setup-matt-pocock-skills` were already resolved/consolidated on `main` (`docs/api/v1/health.json` now records 351 named skills); this modernized PR applies only the remaining verified `mattpocock/prototype` directory-to-`SKILL.md` relink (§8.1).

| Measure | Value |
|---|---|
| Named skills | 483 |
| Generic nodes | 318 (159 basic, 159 fusion) |
| Suites / component entries | 25 / 262 |
| `installable:` key | true 15 · false 30 · absent 438 |
| `links.github` | 456 present: 393 → `SKILL.md`, 63 → other (51 repo-root, 8 README/.md, 1 `.py`, 3 directory) |
| Raw link liveness | 386 return 200, 19 return 404 |
| Typed dependency data | **0 / 483** |
| Body is the placeholder "Add installation instructions here." | 186 (38%) |
| Body mentions install-ish commands (regex union; overstates) | 108 |
| Installability observations | 0. 483/483 `unknown/not-observed`. |

About 15 representative records were audited against fetched upstream bytes. Upstream commit SHAs were not available in the sandbox; branch HEAD bytes were hashed instead. The full ledger is in [`evidence/recon-coverage-ledger.md`](evidence/recon-coverage-ledger.md). Prioritized remediation:

| # | Gap | Class | Route |
|---|---|---|---|
| 1 | No typed operational-dependency contract (483/483) | schema | **Q1–Q2** then slice T1 |
| 2 | Installability projection 100% unobserved | infra | observation-only sensor (§6), after Q6 |
| 3 | 186 placeholder install bodies | data, backfill only from upstream-declared text | after T1; never by guess |
| 4 | `trailhq/graft`: link 404; upstream renamed (Trail-code, CLI `trail`, npm `@trailhq/trail-code`); no SKILL.md found | identity + data | curation decision; link fix only once a live entrypoint exists |
| 5 | `safishamsi/graphify`: links to `graphify/__init__.py`. The skill body is `graphify/skill.md` (lowercase) shipped in PyPI `graphifyy` and registered by `graphify install` (CLI-managed). Owner `Graphify-Labs` vs id `safishamsi`. | identity + modelling | decision: how a **CLI-managed skill** is represented. Relinking alone would still fail `gaia install` (it requires an exact `SKILL.md`). |
| 6 | 19 links return 404 (in the `cdc9c32a` baseline), including two Tree-hosted skills (`mbtiongson1/gaia-integrity`, `gaia-wiki-sync`) whose `.agents/skills/` dirs no longer exist | data / curation | Triaged in [`evidence/recon-deadlinks.md`](evidence/recon-deadlinks.md): 1 moved, 2 directory links, 7 renamed or deprecated upstream, 9 removed. **Two of the 3 verified fixes were subsequently resolved/consolidated on `main`, and this PR applies the remaining verified `mattpocock/prototype` relink (§8.1).** The other 16 need curation decisions (freeze, retire or successor), not link edits. |
| 7 | 63 non-SKILL link targets | mixed | triage; suites legitimately lack their own link |
| 8 | Firecrawl ×6 + suite: credential and cost-bearing service declared upstream, absent in registry | schema-dependent | T1 data seeding (first pilot subject) |
| 9 | `firecrawl/research-index`: credential need unknown | observe | stays `unknown`; never "none" |
| 10 | `anthropic/pptx`: registry body names `markitdown`; upstream uses pptxgenjs + `scripts/*.py` + LibreOffice | data | curator body correction via CLI |
| 11 | Office: `docx`/`xlsx`/`pdf` have no registry record | intake | out of scope here; a normal intake |
| 12 | `skill-creator` requires `claude -p` (Claude Code only) | harness-feature dependency | T1 data seeding |

---

## 6. Steward sensor matrix

*(Historical baseline matrix from the initial 2026-11-29 proposal; the blanket Class A-only sensor restriction drafted below was revisited on 2026-12-06 and replaced by the amended four-tier Steward model approved under `FD-Q9` on 2026-12-08 — see §7 and [`DECISIONS.md`](DECISIONS.md#q9--2026-12-06-approved-2026-12-08-fd-q9), while `founder/steward/POLICY.yaml` remains unchanged pending `S1`.)*

Governing rules (`founder/STEWARD-OPERATING-MODEL.md`):

- "Every sensor emits observations, not commands."
- Freshness schedules observation and is not trust decay. Defaults: installability 7 d, dependency state 7 d or event-driven, upstream release 24 h.
- Authority can be downgraded automatically but never upgraded.
- Benchmark receipts are environment-versioned and never silently reinterpreted.

| Sensor class | Status | Where | Proposal |
|---|---|---|---|
| Upstream skill version drift | **exists** | `scripts/upstream_watcher/`, `upstream-watcher.yml` (daily, opens issues), `arbor-upstream-check.yml` (weekly, fails) | reuse; requirement declarations inherit applicability from it |
| Broken install source (dead `links.github`) | **exists** | `upstream_watcher/liveness.py`, `run_meta_sweep.py` | reuse |
| Stale generated projections | **exists** | `generated-projections` sensor, Guard E, `arbor --check`, Heaven `retrieval-freshness.yml` | extend to `docs/graph/arbor/operational/` with T1 |
| Harness-version drift for doors | **exists** | Heaven `harness-compat.yml`, `compat-matrix.test.ts` | reuse |
| Stale dependency evidence | **partial** (URL liveness only) | `evidence-link-health`, `verify-evidence.yml` | after T1: requirement-declaration staleness via instruction drift (no new probe) |
| Claimed vs observed capability | **partial** (manual) | `install_parity.py` (unwired), `name_drift.py` | **proposed**: observation-only installability/probe sweep, 7 d, Class A debt only, never a gate, never trust-bearing |
| Undeclared secrets or privilege | **partial** (keyword) | `run_meta_sweep` heavy-deps | **proposed**: flag upstream `inputs:`/env declarations absent from Arbor requirements |
| Missing CLI on host | **missing** | — | Heaven-side preflight observation only (per run, not a Steward sensor) |
| Incompatible runtime version | **missing** | no field exists | after T1 (`versionConstraint`) |
| Shared-dependency conflict | **missing** | — | after T1: static conflict check over `conflictsWith` and constraints in the catalog |
| Rollback failure | **missing** | — | after T3: receipt-based; report-only |
| Benchmark/HH invalidation on environment change | **partial** (policy text; `benchmark_source_drift`) | `benchmark-freshness` | **proposed**: flag benchmark receipts whose environment fingerprint predates a dependency version change. Research-owned; observation only. |
| `run_meta_sweep.py` (13 dimensions) | exists, unscheduled | — | leave unscheduled; route through Steward instead |

---

## 7. Founder decisions & reconciliation boundaries (2026-12-06; updated 2026-12-08)

Authoritative rulings are recorded in [`DECISIONS.md`](DECISIONS.md). Per founder verdicts **FD-06 = A** (2026-12-06) and the **2026-12-08 Continuation Verdicts** (`FD-Q4`, `FD-Q9`, `FD-B5-INFRA`, `FD-OPS-R3`, `FD-ARBOR-I`), this section cleanly separates (a) verified registry corrections landed in #2566, (b) approved architectural direction (`Q1`–`Q9`, `FD-Q4`, `FD-Q9`), (c) explicit non-VM/Unraid rejection and deferred ops (`FD-B5-INFRA`, `FD-OPS-R3`), and (d) held Arbor I release work (`FD-ARBOR-I`). No new installer or Steward enforcement is activated by this report, and `founder/steward/POLICY.yaml` remains unchanged pending dedicated `S1` implementation.

### 7.1 Recorded Q1–Q9 & 2026-12-08 Verdicts

1. **Q1 (`approved with changes`, retained):** Arbor owns operational dependency intelligence and dedicated projection (`registry/arbor/operational/`); Yggdrasil retains identity, structure, and support skills; extend existing website projection with per-skill dependencies UI (`W1`, frontend-gated).
2. **Q2 (`approved`):** Accept both `upstream-declared` and `curator-asserted` requirement declarations with explicit provenance labels; only cited upstream evidence may establish `declaresNone`; never present curator inference as upstream declaration.
3. **Q3 (`approved with condition`, option B):** Tree owns persistent dependency installations; Heaven may operate a minimal session-confined executor consuming Arbor-published plans **only when user-authorized**, with shared conformance tests and explicit scope boundaries.
4. **Q4 (`approved`, `FD-Q4` 2026-12-08):** Permit automatic dependency preparation when the user selected a skill-specific *"Do not ask again"* grant; reuse existing probe-passing installs as `borrowed` without re-prompting; keep grants strictly scoped to `(skillId, scope)` and invalidate on material requirement/permission/scope changes; default session dependencies to cleanup on exit with optional one-time retention prompt (skipped if preference already supplied). The `gaia.arbor-consent/v1` consent-record, concurrency, ownership, revocation, and cleanup design in [`DECISIONS.md`](DECISIONS.md#q4-consent-record-revocation--lifecycle-design--approved-fd-q4-2026-12-08) is approved, with `T2`/`T3`/`H2` implementation gated on dedicated PRs and shared conformance tests.
5. **Q5 (`approved`):** Maintain dependency ownership records; never automatically upgrade, uninstall, or clean up `borrowed` dependencies Gaia does not own.
6. **Q6 (`approved`):** Retain restrictive v1 authorization boundaries (no unauthorized elevation, no unauthorized credential persistence, user-controlled credential supply, explicit acknowledgement for cost-bearing services); remembered consent (`Q4`) never bypasses these.
7. **Q7 (`approved with expanded coverage`):** Target **Claude Code, Pi, and Agy** across **Linux, macOS, and Windows** using environment-specific adapters without excluding Windows from the initial plan. Support is claimed only to the extent verified; unverified combinations/limitations must be explicitly disclosed.
8. **Q8 (`approved`):** `native` readiness requires passing dependency probes in the current execution environment; otherwise disclose `essence-reduced` or `blocked` honestly without silent substitution.
9. **Q9 (`approved`, `FD-Q9` 2026-12-08):** Original blanket proposal restricting new Steward sensors to advisory/Class A only remains withdrawn. Existing Class B calibration capabilities (`POLICY.yaml` `trust_calibration_drift` → `calibrationroute.py` / `gaia dev calibrate`, bounded maintenance, objective technical challenge closure in `GOVERNANCE.md:83`) and the amended four-tier Observation / Calibration / Remediation / Governance model in [`DECISIONS.md`](DECISIONS.md#q9--2026-12-06-approved-2026-12-08-fd-q9) are approved (`POLICY.yaml` untouched until `S1`).
10. **`FD-B5-INFRA` (`rejected`, 2026-12-08):** Unraid sandbox provisioning (`Tower`, `tower-box`, sibling containers) is explicitly rejected; B5 qualification pivots to portable non-VM candidate qualification in `gaia-research`.
11. **`FD-OPS-R3` (`deferred`, 2026-12-08):** Release credential (`RELEASE_PAT`) migration is deferred.
12. **`FD-ARBOR-I` (`hold retained`, 2026-12-08):** Coordinated release hold on `gaia-skill-tree#2660`, `gaia-skill-heaven#307`, and `gaia-research#349` remains active as Arbor transitions into a continuing R&D campaign.

## 8. Implementation slices (reconciled status; gated as noted)

| Slice | Repo | Content | Gate / Status |
|---|---|---|---|
| D1 | Tree (`#2566`, see §8.1) | Relink only the remaining verified moved link (`mattpocock/prototype`) via canonical CLI, then `gaia dev docs`; reconcile `yonatangross/rag-retrieval` & `mattpocock/setup-matt-pocock-skills` as already landed on `v10.0.0` `main` | Normal curation review; **merged in `#2566`** |
| T1 | Tree | Contracts §3.1 (`gaia.arbor-dependency/v1`, requirements, observations, operational projection, `--check`), Python reader, fixture | Approved Q1–Q2 direction; **unresolved** schema ratification required |
| T2 | Tree | `gaia install --plan` (pure, read-only preflight + environment fingerprint across Linux/macOS/Windows) | Gated on `T1` + Q7 adapters |
| T3 | Tree | `gaia install --apply <plan-digest>` for project/user scope; ownership ledger; receipts; rollback | Gated on `T1`–`T2`, Q3–Q6 (`FD-Q4` approved) & conformance tests |
| H1 | Heaven | Vendored `gaia.arbor-operational/v1` reader + parity fixture; card shows requirements, provenance & readiness | Gated on `T1` + Q2/Q8 |
| H2 | Heaven | Scoped Q4 consent/revocation store + session-root-confined executor across Claude Code/Pi/Agy + Win/macOS/Linux adapters | Gated on `T1`, Q3–Q8 (`FD-Q4` approved) & conformance tests |
| S1 | Tree | Observation-only probe/installability sweep & Arbor operational calibration integration (`FD-Q9` approved four-tier model) | Approved via `FD-Q9`; dedicated `S1` implementation PR & CI review required before `POLICY.yaml` edit |
| W1 | Tree | Small dependencies section on existing Arbor per-skill dossier (`docs/js/atlas-dossier.js`) | Rescoped by Q1; gated on `T1` + founder visual review |

### 8.1 Slice D1: modernized against `main`

When PR #2566 was re-reconciled against `main` on 2026-12-06:
- `yonatangross/rag-retrieval` was **already updated** on `main` to `…/plugins/ork-extras/skills/rag-retrieval/SKILL.md`.
- `mattpocock/setup-matt-pocock-skills` was **already migrated/superseded** during the `v10.0.0` `HOLD-047` support-component consolidation (`registry/named/mattpocock/setup-matt-pocock-skills.md` removed).
- `mattpocock/prototype` remained on the bare directory link (`…/skills/engineering/prototype`) and was recovered cleanly via `GITHUB_ACTOR=mbtiongson1 GAIA_OPERATOR_OVERRIDE=1 gaia dev update-named mattpocock/prototype --github-link https://github.com/mattpocock/skills/blob/main/skills/engineering/prototype/SKILL.md`:

| Skill | Old link on `main` | New link | Verification |
|---|---|---|---|
| `mattpocock/prototype` | `…/skills/engineering/prototype` | `…/skills/engineering/prototype/SKILL.md` | Raw HTTP 200, `name: prototype`, timeline recorded with `contributor: mbtiongson1`; `gaia dev docs` regenerated projections cleanly (`scripts/build_docs.py --check` exit 0) |

Neither `yonatangross/rag-retrieval` nor `mattpocock/prototype` has an Arbor pin or behavioral claim whose applicability changes.

## 9. Verification notes and limits

Lead spot-checks:

- the installability projection recount (483/483 `unknown/not-observed`)
- the `installations` field is an adoption log, not dependencies
- `summon.ts:693-700` (unknown never blocks)
- `clone.ts:147` is the only skill-path spawn
- the Graphify and Graft registry links
- the two Tree-hosted dead links are absent from `.agents/skills`
- the Firecrawl `inputs:` block text

Not verified:

- upstream commit SHAs (sandbox API limits)
- upstream `scripts/` package needs for the Office skills
- the remaining ~465 skills' real requirements
- Windows behaviour
- dependency preparation on any door other than a Bash-tool harness
- the cause of the 3 Heaven test failures under uid 0

The evidence under `evidence/recon-*.md` is agent-generated reconnaissance: it was spot-checked as above, not line-by-line verified.
