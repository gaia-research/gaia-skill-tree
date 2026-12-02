# Tree install/installability tooling recon (gaia-skill-tree @ cdc9c32a) — READ-ONLY

All listed files exist. Verified = read/ran; Inferred marked.

## Install on disk (verified, src/gaia_cli/install.py)
- `gaia install` -> commands/install (wired impl.py:2390 install_command); `gaia skills install|update|uninstall` -> commands/skills.py. Bundle refs (.json/URL) route to share.py install_bundle.
- Dest: local = `.agents/skills/<slug>` if `.agents` exists, else `.claude/skills`, else creates `.agents/skills` (install.py:32-56); global = `$GAIA_HOME|~/.gaia/skills`. Only these two targets; no per-harness (codex/pi/etc.) routing.
- Mechanism (`_install_single` :328-528): validate links.github; `git clone --single-branch --depth 1` (or `git pull`) into `~/.gaia/skills/<owner>/<repo>` (_run_git :280 is the ONLY subprocess = git); confinement/symlink-escape checks; SKILL.md must exist; symlink (junction/copy fallback) into target; writes `.gaia/install-manifest.json` {id, installedAt, repoUrl, subpath, localPath, location}. Refuses `installable: false`.
- Never runs a package manager or upstream commands. Verified by grep: only git subprocess in install.py; support.py imports subprocess (git fetch of pinned source).
- Suites: install_suite :571 iterates `suiteComponents`. Support components: support.py installs pinned SKILL.md payloads (commit + sha256 pinned) from `registry/support/components.json` (dir does NOT exist in this checkout -> feature dormant), receipt `.gaia/support-install-manifest.json`, `.gaia-support-component` marker.
- Dry-run/plan: NONE (grep dry|plan|--yes in skills.py/share_cmd.py: no hits). Only prompt: interactive `--list` picker and share-bundle A/P/V/Q (share.py:352-498; non-TTY = view-only).
- Uninstall (:680): removes link/dir, deletes manifest entry, calls uninstall_target_support. The manifest is the receipt; no content hashes, no verification record. `update_skills` :650 = git pull of caches only.

## install_parity.py (scripts/install_parity.py, 1672 lines; docs/agents/install-parity.md)
- Standalone operator tool, not CI (no workflow references; pyproject testpaths=tests). Installs each named skill with `gaia install` and with `npx skills add` in a sandbox, compares file SHA256 trees + directory name. Categories STANDARD/REPO_ROOT/SUITE/NO_SOURCE (:283). require_tools (:976) checks git/node/npm only — the harness's own tools, NOT any skill's required executables. Never probes skill-declared binaries (verified).
- Observation schema (registry/installability/contracts/observation.schema.json): gaiaHealth enum materialized|refused|failed|not-observed; comparator dirname/content match|diff|not-observed; causeEvidence NOT_A_SKILL_DIR|NO_SKILL_MD|DANGLING_SYMLINK.

## Installability projection (scripts/installability.py; docs/graph/installability/index.json)
- Schema gaia.installability/v1. state enum: `materializable | not-materializable | unknown`. reason enum: gaia-materialized, no-source, intrinsic-content-failure, subject-changed, route-changed, not-observed, inaccessible-at-check, unclassified-install-failure, timeout, unexpected-refusal, contradictory-observation, suite-component-failed, ambiguous-observation.
- Committed: observations=[] ; skills=483; ALL 483 = (unknown, not-observed). 27 have currentSourceRoute null. Per-skill fields: current route/hash, observed route/hash, resolvedRevision, deliveredContentSha256. Built offline (reads docs/graph/named/index.json + observations/<sha>.json); never runs install_parity/network. Observation publication is human/evidence-gated (README).
- Wired in build_docs.py:1253 (build_installability_projection), ordered after named-index (:2336).

## Dependency data in canonical schema (verified)
- namedSkill.schema.json props: ... `links` (github "GitHub repository URL.", agentskills, docs, canonicalRepo), `suiteRef`, `suiteComponents` ("Explicit list of named skill IDs bundled by this suite. Supersedes generic prerequisite inference during installation."), `installations` ("Users who have adopted this named skill via gaia install."), `upstream` (repo/version/releasedAt/syncedAt... release tracking), `installable` ("Whether installation is enabled..." boolean), `verification` (tier), `tags`.
- skill.schema.json (generic): `prerequisites` ("parent skill IDs required to unlock this skill") — skill-graph only, not operational.
- pluginConfig.schema.json: installedNamedSkills [{id, installedAt, sourceRef, sha256}].
- supportComponent.schema.json: support SKILL.md payloads only (pinned git commit/sha, license, `supports`) — skills, not binaries/packages.
- NO typed field for CLI/runtime/package/credential/OS/env requirements anywhere (grep of schemas for require/depend/runtime/tool: none operational).
- Prose: registry/named has 483 .md. `## .*install` headings: 310 files; 186 contain placeholder "Add installation instructions here." (e.g. garrytan/gbrain.md:96). Requirement/dependency/prerequisite/setup headings: 70 (requirement|prerequisite|dependenc|setup|prereq), 67 (requirement|dependenc|prerequisite). Files containing install commands (npm i|pip install|brew install|npx|curl|sh|cargo/go install): 97. `installable: false`: 30.

## Arbor
- registry/arbor/contracts (15 schemas), `$id` convention `gaia.arbor-<name>/v1`: benchmark-receipt, edge-declaration, edge-index, edge-interpretation, edge-observation, edge, expert-declaration, instruction-observation, interpretation, pin, profile, runtime; plus `gaia.hh-acceptance/v1`, `gaia.hh-observation-ref/v1`, `gaia.skill-index/v2`.
- None models operational dependencies (grep for depend|requires|binary|credential|package|CLI: 0 hits). runtime.schema props: schema, subject, inputDigest, applicability, lenses = behavioral applicability, not environment.
- Flow: registry/arbor/{profiles,pins,runtime,edges.json,sources} -> build_docs.build_arbor_projection (:1439) replays + publishes docs/graph/arbor/{edges.json,runtime/}; build_arbor_skill_index (:1524) separately publishes docs/graph/arbor/skill-index.json (README :263-268). `--check` hard-fails on drift.

## Consumers
- docs/api/v1/skills/*: 33 files mention "installable" (boolean only); no deps. openapi.json: no installab. docs/graph/named/index.json: 101 hits. docs/js/skill-explorer.js:1129-1130 (showGaia from installable !== false). No JS reads dependencies/requires of skills (grep hits in other js are unrelated words, not inspected in depth - inference).
- Installability projection not surfaced in api/v1 (inference: no installability field in sampled skill JSON).

## Tests (ran)
- tests/test_installability.py (25 tests), test_share.py (17), test_dev_docs_installability_order.py (3): 55 passed. test_install.py + test_suite_install.py + test_support_components.py: 108 passed, 5 skipped. (test_canonical_cli collection error: unregistered pytest 'timeout' marker — unrelated.)

## Lifecycle mapping
| Stage | Owner | Status |
|---|---|---|
| Discover | commands/skills.py list/search, install.py list_available | implemented |
| Summon | none in Tree (Skill Heaven side) | missing here |
| Inspect requirements | namedSkill `installable`, links; prose ## Installation (186 placeholders) | missing (untyped) |
| Preflight | install.py validators (URL, SKILL.md, symlink confinement) | partial (source-only) |
| Propose preparation | none (no dry-run) | missing |
| Consent | share.py A/P/V/Q; --list picker | partial (selection, not preparation consent) |
| Prepare | install.py clone+link; support.py pinned payloads | partial (skill files only) |
| Verify | install_parity (offline operator), installability projection (0 observations) | partial |
| Execute | n/a | missing |
| Release/retain | uninstall_skill + manifest | partial (no receipts of hashes) |
| Observe drift | upstream watcher, installability route/content hash staleness, update_skills pull | partial |

## Top gaps
1. No typed operational dependency field (CLI/runtime/package/credential) in any schema or Arbor contract.
2. No plan/dry-run; install is clone+link only, never prepares external deps.
3. Installability projection empty: 483/483 unknown/not-observed.
4. 186 named skills carry placeholder install prose; requirements only in untyped markdown.
5. Receipts are minimal (manifest without digests); harness targets limited to .agents/.claude/global; support-components manifest absent.
