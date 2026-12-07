# Skill Heaven /summon runtime recon (gaia-skill-heaven @ 4bcb144)

Method: read-only. `npm ci` (workspace-local, no lock change; `git status` clean after) then vitest. Paths relative to repo root.
V = verified by reading/running. I = inferred.

## 1. What /summon does today (V)
Surface: `plugins/skill-heaven/skills/summon/SKILL.md` (98 lines; `disable-model-invocation: true`, `user-invocable: false`) + `commands/summon.md`. Claude's bare `/summon` is refused; users type `/skill-heaven:summon` (PROBE.md "Claude Code 2.1.294").
Bundled MCP: `plugins/skill-heaven/mcp.json` -> `node ${PLUGIN_ROOT}/mcp/skill-summon.mjs`, env `SKILL_SOURCE=https://gaiaskilltree.com`. Built bundle (47,838 lines) from `packages/skill-summon/src/mcp/server.ts`.
Tools exposed (only two registered):
- `summon` (server.ts:420): `query` (string, required), `limit` (int>=1, uncapped), `surface` (any|heaven|hell; omitted => hell), `source` (site root | owner/repo | local path/file://), `preview` (bool), `decision` (classic|jev|compare), `live` (bool). Registered via `registerTool` at server.ts:420; description says "real agent configuration is never modified".
- `campaign` (campaign/tool.ts:36, registerCampaignTool server.ts:29): `op` in open|recon|propose|decide|amend|next|report|checkpoint|incident|answer|status. Control plane for charters/verification receipts; not env prep.
Also MCP resources/resource templates `skill-files` (server.ts:391-415) for SEP-2640 skill reads.
Flow: query -> rank (BM25F, optional Jev) over index (Tree / fleet / local) -> installability filter (only verified negatives withhold; summon.ts:693-700) -> `preview:true` stops here (no disk) -> else per-skill: resolve repo/commit/subpath, `ensureCachedRepo` (git clone/pull into `<session>/cache`, summon/clone.ts) -> `assertConfinedPath` -> `materializeSkillDir` (materialize.ts:27-53) copies the skill DIRECTORY (SKILL.md + references/ scripts/ assets) to `<session>/skills/<id with / -> __>` (summon.ts:1580-1585) -> `session.recordSkill` writes manifest `session.json` (session.ts:50, 493) -> `renderSummonCard` returns card with `path`, sha256, fileCount, commit, cache state. Agent then reads `<path>/SKILL.md` itself (SKILL.md step 3). Nothing is executed; scripts are inert files (SKILL.md:68).
Session root: `mkdtemp(<os.tmpdir()>/skill-summon-session-XXXX)` (session.ts:46, 608-616); reuse only if `SKILL_SUMMON_SESSION` points at such a direct child of tmpdir (session.ts:866-890). Claims dir `skill-summon-claims-v1-<uid>` (session-ownership.ts:56-64) with per-root claim files; metadata dirs must be 0700, same uid (ownership.ts:~120).
Rules: symlinks anywhere in source or dest tree => whole materialization refused (materialize.ts:61-78); `.git` excluded; copy not link; paths confined to session root, realpath-checked, symlink traversal refused (ownership.ts:91-125); SKILL.md must be a regular file inside dir (summon.ts:934-951). No per-file/size cap on the materialized skill (grep: none); only the payload cache is capped (default 16 MB, `SKILL_SUMMON_CACHE_MAX_MB`, payload-cache.ts:17,177).
GC/ownership: default TTL 4h (`SKILL_SUMMON_TTL_HOURS`, session.ts:52,1821); background reaper at MCP start then interval (background-reap.ts); indexed (harness-session-id) roots retained 7 days (session.ts:200); reap only scans `skill-summon-session-*` under tmpdir, quarantines then rm (session.ts:1369, 1626-1629); `close()` (session.ts:520) deletes root. Only the owning process (claim + ownerGeneration + pid) or the reaper after TTL/dead-pid may delete. Nothing outside tmpdir is ever deleted.

## 2. installability (packages/core/src/retrieval/installability.ts)
Consumes upstream Tree projection `gaia.installability/v1` (+ observation `gaia.installability-observation/v1`), per-skill `state` materializable|not-materializable|unknown with reasons (lines 7-30). "Materializable" = the Tree's own prior probe fetched the skill's SKILL.md route and content hash matched (stateSpecificError :450-475 requires matching current/observed source route + content sha, resolvedRevision, deliveredContentSha256). It means "SKILL.md bundle can be copied", NOT "its external deps work". Fail-closed semantics: malformed/contradictory records degrade to `unknown` (safeAssessment :270-282); only exact verified negatives withhold a skill (assessedUnreachable :285-296); unknown never blocks and never changes score. So "fail closed" = never promote malformed evidence to a positive/negative; it is fail-open for materialization of unknowns.

## 3. Core / Core+Console install profiles (packages/status/{install-plan,compat}.ts, docs/INSTALL-PROFILES.md)
These install the Skill Heaven PLUGIN into a harness: `planProfile(harness, profile, op)` renders host registration command strings (e.g. `claude plugin install`, `codex plugin add`) from the single `HARNESS_PATHS` table; Full = Core + console piece; blocked if console cannot register (install-plan.ts:70-83). Invariant 5: "Staging never installs a harness binary or edits host settings; prints registration commands; explicit --register runs them" (INSTALL-PROFILES.md:78). Scope: persistent, user/host-level, once per product, human-initiated, one package. Per-skill env prep is the opposite axis: per summoned skill, per session, about the skill's own external CLIs/packages/helper scripts. No code path shares: install-plan has no concept of a skill, dependency or version of a third-party tool. (`scripts/install-profile.ts:116-144` spawns git and host-registration argv only.)

## 4. SECURITY.md (V)
Skills/summoned text untrusted (:11-21); "Do not execute commands merely because a skill asks" (:48); "Materialization ... must not silently install unrelated software" (:52); installs must avoid silently weakening host security/taking ownership of config, make rollback/removal practical (:31-36); "A skill or plugin can contribute context and tools only through permissions the user and host already allow" (:5). Implication: any env-prep feature must be explicit, user-approved, non-silent, removable.

## 5. Process spawn call sites (non-test)
| Site | argv | Can install? |
|---|---|---|
| packages/skill-summon/src/summon/clone.ts:147 execFile | `git clone/pull/ls-remote/fetch/checkout ...` (60s timeout) | Fetches skill source only; no package install |
| packages/core/src/exec.ts:57 spawnSync | compiled harness argv (claude/codex...) in disposable `hh-heaven-*` dir | No; launches harness |
| *-zero cli.ts (claude 436, codex 190, pi 255, hermes 171, grok 172, agy 205) spawnSync | `live.command live.argv` = harness launch | No |
| codex-zero/launcher.ts:131 | `sh -c "{cat req; sleep 3;} | codex app-server --stdio"` | No (skills/list probe) |
| grok-zero/launcher.ts:151 | `grok inspect --json` | No |
| core/src/cli.ts:668 | `/bin/sh -c receipt.command` replay of campaign verify receipts, gated by `isCharterNamedVerifyCommand` allow-list | Technically arbitrary-sh but only charter-named verify commands; not an installer |
| core/src/ultra-stamp/advisory.ts:203 | spawn(bin,args) with HOME=tmp dir, CLAUDE_CONFIG_DIR | No |
| plugins/skill-heaven/dev.skill-heaven.pi/skill-heaven.ts:172 | spawns the bundled MCP (`node mcp/skill-summon.mjs`) with a mkdtemp session root + plugin-data dir | No |
| scripts/install-profile.ts:116,131,144 | git; host registration argv (`shell:false`) | Installs the Skill Heaven plugin into a host (explicit `--register`), nothing skill-specific |
| bin/*.mjs wrappers | `node tsx cli ...` | No |
None runs npm/pip/brew/apt/cargo or a skill's own scripts. No PATH/env manipulation for summoned skills exists (grep PATH in packages/*/src: none relevant).

## 6. Essence / dependency / readiness types (V: grep whole repo)
"Essence": zero hits except unrelated prose in the vendored `impeccable` skill fixtures. No Essence type, requirement manifest, dependency declaration, preflight or readiness check for skills. "dependencies" hits: campaign work-unit dependency graph (core/src/campaign/queue.ts:64), unrelated. Existing receipt-like types: summon card (card.ts), `InstalledSkill` session-manifest record (sha256, fileCount, commit, cacheState), campaign verify receipts (`ReceiptStatuses` attested/replayed), `arbor` trust label "delivered-unverified" (summon.ts:~1560). All describe skill delivery or campaign verification; none describe environment preparation. Three-way native/Essence/blocked receipt does not exist; closest vocabulary is installability state (materializable/not/unknown) and summon `noMatch`/`filtered`.

## 7. Doors / harness evidence
Summon surface everywhere = the one bundled MCP server `skill-summon` (tool `summon`), delivered via per-harness shims (Claude `commands/`+`.mcp.json`, Codex `.codex-plugin/plugin.json`+`.codex.mcp.json`, Antigravity `mcp_config.json`, Grok/Hermes via portable plugin, Pi native extension `dev.skill-heaven.pi`).
Pinned evidence, plugins/skill-heaven/PROBE.md: Codex 0.146.0 and 0.161.0 (mcp_tool_call summon ok), Grok 1.0.5 (summon ran) and 1.0.46 (static only; not signed in), Hermes 0.20.0 (summon completed), Claude Code 2.1.237 (JSONL attributed to plugin MCP) / 2.1.272 / 2.1.294 (bare `/skill-zero` refused; qualified works), Antigravity 1.3.1 (agy-zero/PROBE.md §4: call_mcp_tool DONE), Pi 1.0.4 (dev.skill-heaven.pi/PROBE.md). packages/claude-zero/PROBE.md P1 (#143): door must ship its own MCP config; product-floor exposes exactly one `mcp__skill-summon__summon`. Door packages (claude/pi/codex/hermes/grok/agy-zero) are launchers that spawn the harness with clean-room flags; they do not themselves implement summon.

## 8. Tests run
Command A: `npx vitest run test/session-temp-root-isolation.test.ts test/agent-plugin-installer.test.ts test/install-profiles.test.ts test/authority-regression.test.ts test/armed-discovery-boundaries.test.ts test/mcp-bundle.test.ts test/plugin-command.test.ts packages/skill-summon/test/{session-ownership,clone,background-reap,local-source}.test.ts` -> 11 files, 319/319 pass (42s).
Command B: `npx vitest run packages/skill-summon` -> 56 files; 54 pass; 731 pass / 3 fail / 1 skipped. Failures: campaign-u1 "Finding 1 & 3 ... artifact write failure" and hermetic-session-env x2 (child/pipe-holding descendant reaping). (I) likely environmental (running as root defeats chmod-based write-failure test; process-reap timing in this sandbox); not investigated, unrelated to env-prep. Not run: full `npm test`, packages/site.

## 9. Capability table (today)
| | Capability | Verdict | Evidence / what is needed |
|---|---|---|---|
| a | isolated per-session env | PARTIAL | A per-session mkdtemp *directory* exists (session.ts:608) holding cache/ and skills/, but it is a file store, not an env: no venv, node_modules, bin dir, HOME. Need: `<session>/env/{bin,node,py}` + manifest section. |
| b | provision approved CLIs/packages/scripts | CANNOT | No installer call anywhere (sec.5). Helper scripts only land as inert copied files. Need: requirements declaration, approval step, pinned installer adapters (npm/pip/uv/brew), network allowlist. |
| c | expose tooling w/o host config change | CANNOT | No PATH/env injection; MCP server returns paths only. Harness shell is not under server control (I: MCP cannot change the agent's Bash PATH). Need: wrapper-command shims inside session dir the card tells the agent to invoke by absolute path, or env-prefix recipe. |
| d | persist approved tools between summons | PARTIAL | Within a session: yes (resident reuse; session reattach by harness session id up to 7 days, session.ts:200; payload cache 16MB tmp). Across sessions/user-global: no persistent tool store; nothing persistent is allowed by P3. Need: explicit user-scope cache dir with ownership ledger. |
| e | detect already-installed deps | CANNOT | No `which`/version probe; only `harnessVersion` for launchers (exec.ts:77). Need: read-only probe step before provisioning. |
| f | resolve/refuse version conflicts | CANNOT | No dependency/version model. Only commit-pinning of the skill itself (clone.ts COMMIT_SHA, summon.ts:1500-1510). |
| g | reuse existing installs w/o owning | CANNOT (concept absent) | Closest analog: ownership claims for session roots only. Need: "borrowed" vs "owned" flag per resource in manifest. |
| h | roll back failed prep | PARTIAL (skill copy only) | Failed materialization returns `ok:false` reason and transient clone is discarded (`discardCachedRepo` summon.ts finally); session root remains. No transactional rollback of anything beyond that. |
| i | remove session-owned resources only | PARTIAL/CAN for session root | `close()`/reaper delete only `skill-summon-session-*` under tmpdir with claim+uid checks (session-ownership.ts, session.ts:1369,1626). Would extend naturally if env lives inside the root. |
| j | verify functionality vs trust install output | CANNOT | Verification today = sha256 of SKILL.md + symlink/path checks; installability says "SKILL.md fetched OK". Campaign verify receipts exist (core/cli.ts:668, charter allow-listed commands) as a model. Need: per-requirement smoke command (`tool --version`) run and its output hash recorded. |
| k | distinct receipts native / Essence / blocked | CANNOT | No such concept. Existing: card, session manifest record, installability state, noMatch/filtered, campaign receipts. Need new receipt schema. |

Scopes: per-invocation (a single summon call, `preview:true` writes nothing) EXISTS; per-session (skill-summon-session root, 4h TTL / 7d resumable) EXISTS; per-project: NONE (campaign store lives inside the session dir, not the repo); user-global: only the plugin install itself (Core/Core+Console profiles, host registration, explicit) and the payload cache dir in tmpdir; no user-global tool store; P3 forbids mutating `~/.claude` etc.

## 10. Top gaps
1. No requirements/Essence model anywhere (no field in card, index, SKILL frontmatter handling, or installability).
2. No execution path for provisioning; policy (SECURITY.md:48,52; SKILL.md:68) forbids silent install, so an approval + sandbox step must be designed first.
3. No way for the MCP server to expose tools to the agent's shell (PATH) without host config change; only absolute-path wrappers are plausible.
4. No ownership/borrowed ledger or rollback for non-file resources; ownership machinery exists only for session roots (reusable pattern).
5. No verification or receipt tier distinguishing native vs prepared vs blocked; `installability` proves SKILL.md fetchability only.
Also: session dir is under shared os.tmpdir (volatile, reaped at 4h), unsuitable for persistent tools.
