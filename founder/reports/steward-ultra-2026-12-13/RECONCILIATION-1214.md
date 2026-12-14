# Steward Ultra — reconciliation, 2026-12-14

## FD-01 — finding inventory, not a clearance

Observation base `69585f7c2`. The 52 file debts contain **101 matches**, not 52 tokens. 39 files had 71 occurrences inventoried under #2283 and now have 81. The other 13 files contain 20. All 71 historical pattern/fingerprint/occurrence identities persist. Of 30 additional occurrences, 18 reproduce on historical bytes with the current scanner; absence from the inventory does not date their introduction. The 39-file shape and byte check is not evidence that each match is safe.

Independent Terra Shared replay confirmed the counts and all debt identities: 7,770 files at the observation base with zero skips; 89 matches at d694986b8, 81 at 3f4c46fe1 and 101 at both e58ec0919 and 69585f7c2 with the current detector. Seven historical rows differed when matched by line number; line numbers are not identity keys. The 39-row security check and credential disposition tests passed. Scanner-proof provenance and issuer status were not established. No issuer probes were made.

Each row is held for exact verification, **not** closed. D1/D2/D3 identify historical evidence only. Changed context requires renewed review; extra occurrences have no inherited ruling. No credential material, raw evidence, source lines or reusable token excerpts are included. The existing disposition route accepts `credential_review`, not the observed Class C `credential_leak`. No broad downgrade, signature or mock receipt is authorized by this inventory. A verified record must bind exact identity, occurrence, current context, policy, author, separate verifier and content digest, followed by re-observation.

| Debt ID | Source | Prior ruling | Old | Current | Context changes | Outside prior inventory |
|---|---|---|---:|---:|---:|---:|
| `debt:credential_leak:agents-skills-firecrawl-skill-md:dd0fc386f410185b` | `.agents/skills/firecrawl/SKILL.md` | D1 | 2 | 2 | 0 | 0 |
| `debt:credential_leak:agents-skills-impeccable-scripts-detector-engine:7c8824c086679135` | `.agents/skills/impeccable/scripts/detector/engines/visual/screenshot-contrast.mjs` | D1 | 1 | 1 | 0 | 0 |
| `debt:credential_leak:agents-skills-impeccable-scripts-live-browser-js:5f45d00d7f30b9c6` | `.agents/skills/impeccable/scripts/live-browser.js` | D1 | 3 | 3 | 0 | 0 |
| `debt:credential_leak:agents-skills-impeccable-scripts-live-complete-m:0b64558129c498be` | `.agents/skills/impeccable/scripts/live-complete.mjs` | D1 | 1 | 1 | 0 | 0 |
| `debt:credential_leak:agents-skills-impeccable-scripts-live-poll-mjs:bd8dca1fcdf7945b` | `.agents/skills/impeccable/scripts/live-poll.mjs` | D1 | 2 | 2 | 0 | 0 |
| `debt:credential_leak:agents-skills-impeccable-scripts-live-server-mjs:a671be5f79c2a3ff` | `.agents/skills/impeccable/scripts/live-server.mjs` | D1 | 4 | 4 | 0 | 0 |
| `debt:credential_leak:agents-skills-impeccable-scripts-live-status-mjs:f32377b5380cfa3e` | `.agents/skills/impeccable/scripts/live-status.mjs` | D1 | 1 | 1 | 0 | 0 |
| `debt:credential_leak:agents-skills-impeccable-scripts-live-manual-edi:a972d25ee1973c95` | `.agents/skills/impeccable/scripts/live/manual-edit-routes.mjs` | D1 | 1 | 1 | 0 | 0 |
| `debt:credential_leak:claude-skills-firecrawl-skill-md:54ae5604e12e2a9b` | `.claude/skills/firecrawl/SKILL.md` | D1 | 2 | 2 | 0 | 0 |
| `debt:credential_leak:claude-skills-impeccable-scripts-detector-engine:1deecfb89c8de90c` | `.claude/skills/impeccable/scripts/detector/engines/visual/screenshot-contrast.mjs` | D1 | 1 | 1 | 0 | 0 |
| `debt:credential_leak:claude-skills-impeccable-scripts-live-browser-js:4560dad03a613faa` | `.claude/skills/impeccable/scripts/live-browser.js` | D1 | 3 | 3 | 0 | 0 |
| `debt:credential_leak:claude-skills-impeccable-scripts-live-complete-m:d8222ce8d9bd957f` | `.claude/skills/impeccable/scripts/live-complete.mjs` | D1 | 1 | 1 | 0 | 0 |
| `debt:credential_leak:claude-skills-impeccable-scripts-live-poll-mjs:f8f331ec1404ea92` | `.claude/skills/impeccable/scripts/live-poll.mjs` | D1 | 2 | 2 | 0 | 0 |
| `debt:credential_leak:claude-skills-impeccable-scripts-live-server-mjs:4df9c2b6ff80b3e6` | `.claude/skills/impeccable/scripts/live-server.mjs` | D1 | 4 | 4 | 0 | 0 |
| `debt:credential_leak:claude-skills-impeccable-scripts-live-status-mjs:04765e48ffb67e0b` | `.claude/skills/impeccable/scripts/live-status.mjs` | D1 | 1 | 1 | 0 | 0 |
| `debt:credential_leak:claude-skills-impeccable-scripts-live-manual-edi:0801364f7f0e77a3` | `.claude/skills/impeccable/scripts/live/manual-edit-routes.mjs` | D1 | 1 | 1 | 0 | 0 |
| `debt:credential_leak:tests-steward-issuehygiene-test-b5-identity-py:affc47d215e53abe` | `tests/steward/issuehygiene/test_b5_identity.py` | D2 | 1 | 1 | 0 | 0 |
| `debt:credential_leak:tests-steward-issuehygiene-test-b6-census-live-p:ec37ccfcb574c2d1` | `tests/steward/issuehygiene/test_b6_census_live.py` | D2 | 1 | 1 | 0 | 0 |
| `debt:credential_leak:tests-steward-issuehygiene-test-b7-scrub-py:c82313badc903f74` | `tests/steward/issuehygiene/test_b7_scrub.py` | D2 | 5 | 10 | 0 | 5 |
| `debt:credential_leak:tests-steward-issuehygiene-test-b8-census-py:055f6db7f83bf7eb` | `tests/steward/issuehygiene/test_b8_census.py` | D2 | 3 | 3 | 0 | 0 |
| `debt:credential_leak:tests-steward-issuehygiene-test-b8-refusal-py:100e8e97ff9a51ef` | `tests/steward/issuehygiene/test_b8_refusal.py` | D2 | 1 | 1 | 0 | 0 |
| `debt:credential_leak:tests-steward-issuehygiene-test-b-script-py:82d92c373e57e5b6` | `tests/steward/issuehygiene/test_b_script.py` | D2 | 2 | 2 | 0 | 0 |
| `debt:credential_leak:tests-steward-issuehygiene-test-e-steward-full-e:8dd6930a15057584` | `tests/steward/issuehygiene/test_e_steward_full_e2e.py` | D2 | 1 | 1 | 0 | 0 |
| `debt:credential_leak:tests-steward-test-desk-py:d1900b51970bdc61` | `tests/steward/test_desk.py` | D2 | 1 | 4 | 0 | 3 |
| `debt:credential_leak:tests-test-auth-py:edc1563abdfa70e4` | `tests/test_auth.py` | D2 | 4 | 4 | 0 | 0 |
| `debt:credential_leak:tests-test-badge-reconcile-py:062a191c5b535bb7` | `tests/test_badge_reconcile.py` | D2 | 1 | 1 | 0 | 0 |
| `debt:credential_leak:tests-test-curation-assessment-py:b8c7a3d24c6492cf` | `tests/test_curation_assessment.py` | D2 | 1 | 1 | 0 | 0 |
| `debt:credential_leak:tests-test-curation-error-contract-py:30a58d0ac04e28de` | `tests/test_curation_error_contract.py` | D2 | 1 | 3 | 1 | 2 |
| `debt:credential_leak:tests-test-installability-py:50a878d42ae01243` | `tests/test_installability.py` | D2 | 1 | 1 | 0 | 0 |
| `debt:credential_leak:tests-test-jev-py:29db1b7469907462` | `tests/test_jev.py` | D2 | 1 | 1 | 0 | 0 |
| `debt:credential_leak:github-workflows-sync-artifacts-yml:b526f075e4ecd1e6` | `.github/workflows/sync-artifacts.yml` | D3 | 1 | 1 | 1 | 0 |
| `debt:credential_leak:docs-samples-registry-3d-fonts-html:412fc74a40db779e` | `docs/samples/registry-3d-fonts.html` | D3 | 3 | 3 | 0 | 0 |
| `debt:credential_leak:founder-handovers-2026-10-21-steward-issue-hygie:e8be47c2eebc4b65` | `founder/handovers/2026-10-21-steward-issue-hygiene-architecture.md` | D3 | 3 | 3 | 0 | 0 |
| `debt:credential_leak:founder-issues-json:b132c45b86c3ebcb` | `founder/issues.json` | D3 | 2 | 2 | 0 | 0 |
| `debt:credential_leak:scripts-jev-ci-budget-py:86888e095876410e` | `scripts/jev_ci_budget.py` | D3 | 1 | 1 | 0 | 0 |
| `debt:credential_leak:scripts-upstream-watcher-live-py:2393fe51171e5834` | `scripts/upstream_watcher/live.py` | D3 | 1 | 1 | 0 | 0 |
| `debt:credential_leak:src-gaia-cli-auth-py:2ed435a394e19f87` | `src/gaia_cli/auth.py` | D3 | 4 | 4 | 0 | 0 |
| `debt:credential_leak:src-gaia-cli-jev-py:74fbb7100ac456ad` | `src/gaia_cli/jev.py` | D3 | 1 | 1 | 0 | 0 |
| `debt:credential_leak:src-gaia-cli-securityscanner-py:ba7fcb08fe3ef5c9` | `src/gaia_cli/securityScanner.py` | D3 | 1 | 1 | 0 | 0 |
| `debt:credential_leak:agents-skills-gaia-steward-pr-maintenance-skill-:754ea49b1c498e02` | `.agents/skills/gaia-steward-pr-maintenance/SKILL.md` | none | 0 | 1 | 0 | 1 |
| `debt:credential_leak:claude-skills-gaia-steward-pr-maintenance-skill-:471044354a9a98fd` | `.claude/skills/gaia-steward-pr-maintenance/SKILL.md` | none | 0 | 1 | 0 | 1 |
| `debt:credential_leak:src-gaia-cli-steward-prmaintenance-coordination-:f398b721dde8a3e9` | `src/gaia_cli/steward/prmaintenance/coordination.py` | none | 0 | 3 | 0 | 3 |
| `debt:credential_leak:src-gaia-cli-steward-prmaintenance-executor-py:bfd5e4eab3ccead8` | `src/gaia_cli/steward/prmaintenance/executor.py` | none | 0 | 1 | 0 | 1 |
| `debt:credential_leak:tests-fixtures-poisoned-skill-md:7e4ebd39915be232` | `tests/fixtures/poisoned-skill.md` | none | 0 | 1 | 0 | 1 |
| `debt:credential_leak:tests-steward-issuehygiene-test-pilot-replay-har:0c482a7dec2a45cf` | `tests/steward/issuehygiene/test_pilot_replay_hardening.py` | none | 0 | 1 | 0 | 1 |
| `debt:credential_leak:tests-steward-prmaintenance-test-coordination-py:ec72302cb701d71f` | `tests/steward/prmaintenance/test_coordination.py` | none | 0 | 1 | 0 | 1 |
| `debt:credential_leak:tests-steward-prmaintenance-test-coordination-pr:dc0369131ec2af02` | `tests/steward/prmaintenance/test_coordination_processes.py` | none | 0 | 1 | 0 | 1 |
| `debt:credential_leak:tests-steward-prmaintenance-test-readiness-safeg:209d89010236b210` | `tests/steward/prmaintenance/test_readiness_safeguards.py` | none | 0 | 1 | 0 | 1 |
| `debt:credential_leak:tests-steward-test-sensors-render-py:2951daf5cd4ff3de` | `tests/steward/test_sensors_render.py` | none | 0 | 1 | 0 | 1 |
| `debt:credential_leak:tests-test-curation-environment-py:dab549a937d6dc31` | `tests/test_curation_environment.py` | none | 0 | 2 | 0 | 2 |
| `debt:credential_leak:tests-test-security-scanner-py:9726a4ed71ea7075` | `tests/test_security_scanner.py` | none | 0 | 4 | 0 | 4 |
| `debt:credential_leak:tests-upstream-watcher-test-metadata-probe-py:264e7f53c38d470d` | `tests/upstream_watcher/test_metadata_probe.py` | none | 0 | 2 | 0 | 2 |

## FD-22 — no unsafe reapplication

The independent review rejected the original patch as a unit: an exception message could expose sensitive data and a keyring failure could interrupt fallback cleanup. Original protected bytes retained. The same human re-review requirement applies separately to the proposed release workflow in #2686. The pin guard is not a blanket approval of adjacent changes.

## FD-05 — issue decisions

- **#1796: intentional repository repointing.** Preserve the closed umbrella. The agentdb timeline records migration from ruvnet/ruflo at v3.67.0 to ruvnet/agentdb at v3.10.0. Do not compare the old v3.41.2 umbrella with the new repository's versions, roll back the record, or suppress other discrepancies.
- **#2020:** retain the [row dispositions](../../../docs/agents/issue-hygiene/obra-superpowers-umbrella-2020.md): #2021 reject per existing omission; #2022 and #2024 accept-candidate (existing named records, not new ingestion); #2023 alias of obra/superpowers. Do not silently change suite membership. The suiteRef versus suiteComponents authority question is distinct from disposition of those four rows.
- **#2227:** [the addition and twelve removals](../../../docs/agents/issue-hygiene/heygen-com-hyperframes-2227.md) are reflected at v0.8.225. This is not proof of a sync at v0.8.216 or a new pilot closure authorization. Keep the supersession question separate.
- **#1996:** held pending verified upstream identity, [proposal](../../../docs/agents/issue-hygiene/unbatched-heygen-com-hyperframes-2026-12-12.md). Keep #1823 closed; no admission by inference.

## FD-03 — four live candidates

Both emilkowalski records target 4★ under the grade rule; the canonical preflight refuses that target for lack of Origin. A standalone 3★ preflight is not a valid grade-target packet. No lower-target retry after refusal. jpoutrin/create-plugin would be a demotion; pexp13/sentiment-analysis has a prior governed demotion and failed preconditions. None qualifies under the current route. No restamp or calibration performed.

## FD-06 — obsolete release proposals, no publication

Closed [#2673](https://github.com/gaia-research/gaia-skill-tree/pull/2673#issuecomment-7695875961) at aa0de309c and [#2672](https://github.com/gaia-research/gaia-skill-tree/pull/2672#issuecomment-7695878341) at 8e8c22a2a without merging. Verified both remote branches retained. Their respective parents fae36119f and f4526cfb5 are ancestors of 8f73e9c83. Parent-relative changes are version stamps, manifests and projections only; a two-tip comparison misleadingly appeared to remove later Arbor changes. The earlier feature maps to minor/beta; the later docs-only patch proposal did not account for it. Preserve the minor intent when reviewing a fresh proposal, not a second redundant release. Latest published prerelease v10.0.1; GitHub Latest stable v10.0.0.

Main and #2673 have the same Dec 7 trending data apart from timestamps. #2672 has a distinct Dec 8 sample. All three snapshots give SHA-256 `7520feeec958fd2997912fc6dee1af3f67365bde860c053d2faec05d4574896e` for `jq -Sc '.skills|map_values(del(.updatedAt))'`. Both commits preserved in a verified incremental bundle (SHA-256 `77b17f30016ffe5d152fe6a5028589b3e024d155126564b28dbd7dd47128b02e`, prerequisites the two parents). No tag, merge, version change or publication.
