# Developer Guide (DEV.md)

This document provides a quick reference for setting up the local development environment, running common `gaia` commands, and executing/troubleshooting `pytest` suites to resolve CI failures.

---

## 0. Hosting Architecture (Read This First — Agents Often Get This Wrong)

Understanding how the site is hosted prevents wrong assumptions about CORS, headers, and deploys.

### Production: GitHub Pages + Cloudflare CDN

```
Browser → Cloudflare (DNS proxy + CDN) → GitHub Pages → docs/ on main branch
```

- **GitHub Pages** is the origin host. When `main` gets a new commit, GitHub automatically serves the updated `docs/` folder at `gaiaskilltree.com`. This is configured via `docs/CNAME`.
- **Cloudflare** sits in front as a CDN/DNS proxy (`Server: cloudflare` in response headers). It caches and accelerates pages but does NOT host them.
- **`_headers` files do NOT work here.** That is a Cloudflare Pages-only feature. This site is GitHub Pages — a `_headers` file in `docs/` would be served as a plain text download.
- **CORS** (`Access-Control-Allow-Origin: *`) is already applied site-wide by Cloudflare — verified by checking response headers. All `docs/api/v1/` JSON files inherit this automatically.
- **To deploy to production:** merge to `main`. GitHub Pages does the rest. There is no manual deploy step.

### PR Previews: Cloudflare Worker with Static Assets

- The `.github/workflows/cf-pr-preview.yml` workflow (`workflow_dispatch` only) deploys the branch as a Cloudflare Worker with Static Assets to a `gaia-skill-tree.<account>.workers.dev` preview URL.
- The Worker (`worker/index.js`) handles badge `?repo=` validation. This is the *only* thing the Worker does.
- `wrangler.toml` configures this preview Worker — it is **not** used by the production site.
- Despite the `run_worker_first = true` setting in `wrangler.toml`, this only affects the Worker preview environment. Production has no Worker in the request path.

### What this means for new features

| Feature | Where it lives | Deploy path |
|---|---|---|
| New HTML/JS/CSS page | `docs/<section>/` | Merge to `main` → auto-served |
| New static JSON (e.g. API) | `docs/api/v1/` | Merge to `main` → auto-served |
| CORS headers | Already on all responses (Cloudflare) | No action needed |
| `_headers` file | ❌ Not supported (GitHub Pages) | Use Cloudflare Dashboard Transform Rules instead |
| Badge validation logic | `worker/index.js` | `cf-pr-preview.yml` dispatch |

---

## 1. Local Environment Setup

Since this repository contains a pre-configured Python virtual environment (`.venv`), you should run commands within it to avoid "externally managed environment" errors or missing executable errors (e.g., `command not found: pip` or `command not found: gaia`).

### Activating the Virtual Environment
Activate the environment in your shell:
```bash
source .venv/bin/activate
```

Once activated, your standard `pip`, `pytest`, and `gaia` commands will resolve to the virtual environment.

### Alternative (Direct Invocation)
If you prefer not to activate the shell environment, call the binaries directly:
```bash
.venv/bin/pip install -e ".[dev,embeddings]"
.venv/bin/gaia dev validate
.venv/bin/pytest
```

### Alternative (Using `pipx`)
If you want to install and run the `gaia` CLI tool globally (isolated in its own virtual environment) while still tracking local code changes:
```bash
pipx install --editable .
# Or to include optional dependencies like dev/docs:
pipx install --editable ".[dev,embeddings]"
```


### Installing Dependencies
To install the full suite of dev and docs dependencies (including `numpy` and `scipy` required for 3D layout solving during docs generation):
```bash
pip install -e ".[dev,embeddings]"
```
Or the slim alternative for docs/validation only:
```bash
pip install -e ".[docs]"
```

On Termux (aarch64), `pip install torch` is not available. For the Termux route (system `python-torch` reused through a `--system-site-packages` venv), see [docs/agents/curation-environment.md](docs/agents/curation-environment.md).

---

## 2. Common Gaia Commands

| Command | Purpose |
|---|---|
| `gaia dev validate` | Validate schema, identifiers, DAG cycles, and timelines (top-level `gaia validate` was retired in v7.0.0) |
| `gaia dev docs` | Regenerate documentation and assets locally (top-level `gaia docs build` was retired in v7.0.0) |
| `gaia dev build --registry-only` | Refresh only the gitignored `registry/gaia.json` and `registry/named-skills.json`, for example when `gaia dev ratify` says the first is out of date. Changes no tracked file. Needs Verifier authorization, like `gaia dev build` |
| `gaia dev docs --check` | Regenerate + compare generated docs on a scratch copy; fails (exit 1) on drift and changes no file (runs in CI) |
| `gaia init --user <username>` | Initialize your local Gaia user profile |
| `gaia scan` | Scan configured paths for skill evidence and detect fusions you can propose |
| `gaia fuse <skillId>` | Confirm a detected combination or declare a custom fusion locally, then `gaia push` to propose it to canon |
| `gaia tree` | View your local-first user skill tree |
| `gaia dev list --generic --named` | List generic and named skills |
| `gaia dev evidence <skillId> <url> --type <type> <typed numeric flags>` | Add an evidence row. Typed magnitude inputs (for example `--stars`, `--citations`, or `--commits`/`--contributors`) drive its Evidence Grade; `--trust <number>` is only the legacy/fallback `trustNumber` path when no typed magnitude can be computed. |
| `gaia dev evidence ... --stars N` | GitHub star count (for `github-stars-own` / `github-stars-proxy`) |
| `gaia dev evidence ... --views N` | View count (for `social-signal`) |
| `gaia dev evidence ... --citations N` | Citation count (for `arxiv` / `peer-review`) |
| `gaia dev evidence ... --reviewers N` | Peer reviewer count (for `peer-review`; highest-impact type for science skills) |
| `gaia dev evidence ... --commits N` | Commit count (for `repo` / `repo-own`) |
| `gaia dev evidence ... --contributors N` | Contributor count (for `repo` / `repo-own`) |
| `gaia dev evidence ... --skill-count-in-repo N` | Mothership discount divisor for `github-stars-own` (per-skill star contribution) |
| `gaia dev evidence ... --source-started-at YYYY-MM-DD` | ISO date the source content first existed; populates `evidence[].sourceStartedAt` for the apex tenure predicate (RFC §11.12.7) |
| `gaia dev evidence ... --index N` | Patch an existing evidence row in place (combine with any of the numeric flags above or `--source-started-at` to amend without re-adding) |

> Numeric payload flags above (added during Phase 1.5) close the long-standing CLI gap that previously forced direct YAML edits for fields like `magnitude`, `reviewers`, and `views`. Always prefer the CLI so the timeline records the change.

---

## 2A. `gaia dev` → `python -m gaia_cli dev` (Blocked-Environment Fallback)

**Use this when the `gaia` shim is unavailable** — e.g. enterprise Windows that blocks unknown executables on `PATH`, sandboxes that strip `~/.local/bin`, or a worktree where `gaia` resolves to the wrong (system-installed) copy.

### The universal rule (1:1, mechanical)

The console script `gaia` is defined in `pyproject.toml` as `gaia = "gaia_cli.main:main"`. The module entry `python -m gaia_cli` runs `src/gaia_cli/__main__.py`, which calls the **same** `gaia_cli.main:main`. They share one argv/dispatch path, so:

```
gaia <anything>   ≡   python -m gaia_cli <anything>
```

There is nothing to memorize per command — **prefix any `gaia …` invocation with `python -m gaia_cli` instead of `gaia`.** This holds for every top-level command (`scan`, `tree`, `fuse`, `skills …`) and every `gaia dev` subcommand. Global flags (`--registry`, `--global/-g`, `--canon`, `--version/-v`) work identically because they live on the root parser.

```bash
# Blocked:            gaia dev validate
python -m gaia_cli dev validate

# Blocked:            gaia dev list --generic --named
python -m gaia_cli dev list --generic --named
```

### Three environment knobs for enterprise/worktree runs

| Situation | Knob | Why |
|---|---|---|
| Running inside a `.claude/worktrees/<branch>/` checkout, or testing branch-new flags | `PYTHONPATH="$(pwd)/src" python -m gaia_cli …` | Forces import from the branch source instead of the installed wheel (same fix as §4.D). Or `pip install -e .` from the worktree. |
| Any **mutating** `dev` verb outside a Verifier context (CI, bots, non-4★ actors) | `GAIA_OPERATOR_OVERRIDE=1 python -m gaia_cli dev …` | Satisfies `authz.require_operator`. Not needed on a bootstrap (zero-verifier) registry, nor if the config user holds a 4★ named skill. **Exception:** `dev verify` has a second in-command `_is_verifier()` gate that *ignores* the override — it still requires a real 4★ verifier even in CI. |
| Any command that triggers a **docs rebuild**, or running `build_docs.py` directly, on Windows | `PYTHONUTF8=1 PYTHONIOENCODING=utf-8 python -m gaia_cli dev …` | `main()` reconfigures the parent process's stdout/stderr to UTF-8 on win32, but the spawned `scripts/build_docs.py` subprocess does **not** inherit that and prints non-ASCII glyphs (`— • ★`). The CLI's own registry writes are already `encoding="utf-8"`, so this knob is about the child process's console output, not file integrity. |

### Per-command mapping

Every row's universal fallback is `python -m gaia_cli dev <cmd> …`. The **Direct script** column lists a `python scripts/*.py` alternative *only where one truly reproduces the effect* — most mutating registry verbs have **no** script equivalent and **must** route through the CLI (that's the Programmatic-First guarantee: they append timeline events the CLI owns). "Mut?" = mutates registry/timeline/git state → needs authorization.

| `gaia dev` command | Mut? | Direct `scripts/*.py` alternative | Notes |
|---|---|---|---|
| `list` | – | — | Read-only, ungated. Default (no `--generic`/`--named`) lists generic only. Support skills are not named records; list them with `support list`. |
| `audit` | – | — | Read-only linter over `registry/nodes/`. Optional `--level N` threshold. |
| `diff [ref]` | – | — | Read-only; shells out to **git** (needs git on PATH). `git fetch origin` first; bare `diff` on `main`/HEAD errors — pass a branch ref. |
| `validate` | – | `python scripts/validate_intake.py` (for `--intake` only) | Default chains `validate.py` + `validate_redaction.py` + `validate_timelines.py` and OR's their exit codes — **prefer the CLI** to preserve the combined exit code; no single-script equivalent. |
| `test <meta\|all>` | – | `meta`→`python -m pytest tests/test_meta_ops.py tests/test_authz.py` · `all`→`python -m pytest tests/` | Thin pytest wrapper (cwd = repo root). Needs a source checkout with `tests/` (absent from wheels). |
| `docs [--check]` | – | `python scripts/build_docs.py [--check]` | Not authz-gated. On Windows set the UTF-8 knob for **both** paths (the `build_docs.py` child never inherits the parent's UTF-8 reconfigure). |
| `hook [--event T]` | – | — | Internal Claude Code editor hook; fully in-process, not for manual runs. |
| `mcp` | – | — | Prints install instructions for the Skill Heaven plugin and bundled summon MCP server (standalone `@gaia-research/mcp` is decommissioned). Read-only; nothing is built or spawned locally. Not authz-gated. |
| `build` | ✓ | `python scripts/build_docs.py` | Thin wrapper (`→ python -m gaia_cli docs build → build_docs.py`). The **direct script bypasses authz**. Regenerates Class P + Class S; no git commit/push (only a read-only `git log`). No `--no-build` flag. `--registry-only` rebuilds only `registry/gaia.json` and `registry/named-skills.json` with the checkout's own generators (about 10 seconds). It swaps both in after both are good, keeps the old files and exits 1 if a step fails, and leaves them alone when nothing but the build time would change. The script equivalent for a fresh clone without an index is `python scripts/assemble_gaia.py && python scripts/generateNamedIndex.py --no-frontmatter-sync`. |
| `add <name> …` | ✓ | — | Writes `registry/nodes/…` or `registry/named/…` + `add` timeline event, then rebuilds docs unless `--no-build`. `--description` ≥10 chars. |
| `rm <id> [--yes]` | ✓ | — | Deletes node + strips it from all prereqs/derivatives. Non-TTY must pass `--yes`. For a named id (`contributor/slug`), refuses while a support piece in `registry/support/components.json` names it as its **only** supported skill; `--with-support` removes those pieces too, and a piece with other targets just drops this one. Rebuilds unless `--no-build`. |
| `merge <target> <src…>` | ✓ | — | Named-vs-generic chosen by whether target id contains `/` (the `--named` flag is a **no-op**). Prompts unless `--yes`. Always rebuilds docs (no `--no-build`). |
| `split <src> <t1> <t2…>` | ✓ | — | Clones source into each target (evidence/timeline cleared); refs + `split` event go to the **first** target only. Prompts unless `--yes`. Always rebuilds docs. |
| `rename <old> <new>` | ✓ | — | Renames node file + rewrites all refs and named `genericSkillRef` + `rename` event. Repoints support pieces' `supports` (never `formerNamedId`). Rewrites id fields only (`unlockedSkills`, `pendingCombinations`, suite lists); never free-text history: past timeline events and details in named records and user trees keep the id they were written with. A cross-namespace named rename moves the unlock to `skill-trees/<new owner>/skill-tree.json` (created if missing), logging a `rename` event in both trees, inside the same rolled-back transaction. Old ids resolve through the named index `aliases` map (derived from `rename` events) for challenge reviews and published links. Arbor retrieval expansions stay keyed by the old id (their fingerprint covers the id). Docs rebuild only with `--build`. |
| `reclassify <id> <type>` | ✓ | — | Rewrites node into `nodes/<new_type>/`, `type_change` event. `type ∈ basic\|fusion`. Rebuilds unless `--no-build`. |
| `link <target> <a,b,c>` | ✓ | — | Merges (or `--reset` overwrites) prereqs. Rebuilds unless `--no-build`. |
| `calibrate <id> <N★>` | ✓ | — | Named skills only (generics rejected); enforces a **3★+ `links.github` blob-URL** preflight; `rank_up`/`demote` event, or a `note` when a never-published record first goes below its placeholder level. Rebuilds unless `--no-build`. |
| `calibrate-evidence-grades` | ✓ | — | Backfills per-row `grade` fields. `--dry-run` is read-only; prompts unless `--dry-run`/`--yes`. Rebuilds unless `--no-build`. |
| `evidence <id> <url> …` | ✓ | — | Adds an evidence row + `evidence_added`/`evidence_graded` event. `--type benchmark-result` requires all 8 fingerprint flags (preflight-enforced). Rebuilds unless `--no-build`. |
| `rm-evidence <id>` | ✓ | — | Requires `--index N` **or** `--source URL` (`--source` removes **all** rows at that exact URL). Prompts unless `--yes`. Rebuilds unless `--no-build`. |
| `verify <id> --index N` | ✓ | — | `--index` **required**; `[--dispute]`. **Double-gated** — the in-command `_is_verifier()` check ignores `GAIA_OPERATOR_OVERRIDE` and requires a real 4★ verifier. Rebuilds unless `--no-build`. |
| `verify-tier <id>` | ✓ | — | Recomputes + persists `verification.tier`. Positional only; no docs rebuild, no timeline event, no subprocess. Honors `GAIA_OPERATOR_OVERRIDE` (no extra verifier gate). |
| `update-named <id> …` | ✓ | — | Rewrites named `.md` frontmatter + timeline. Preflights reject `status=named` without `--title`/`--catalog-ref`, a `--description` under 10 chars, and github links not in `/blob/` form. `--docs-link <https-url>` sets `links.docs` (provenance only, never read by the installer; `''` clears it). `--installable false` removes only `links.github` (even when already false) and keeps `links.docs`; removing `links.github` from a non-suite 3★+ skill (via `--installable false` or `--github-link ''`) is refused by the Star Bar (META.md §2.4) until its rank is changed with `gaia dev calibrate`. `--notes` appends a rationale to the logged timeline events. `--origin` is retired and refuses (Origin is automatic). Rebuilds unless `--no-build`. |
| `lineage <id> --repo … --predecessor … --reachable-at … --reachability-ref … --approval-ref …` | ✓ | — | Declares a founder-approved repository lineage (rename/successor; META.md §2.1c, HOLD-037). On a suite capstone it writes `repositoryLineage` to the capstone and every direct component, each with a `note` timeline event carrying `decisionRef`. Refuses components (declare on the capstone), nested suites, frozen records in scope, a missing approval or reachability receipt, a `--reachable-at` that is in the future or over 30 days old, a second lineage and a duplicate predecessor; schema-validates before writing. `--remove-predecessor` withdraws one. Restamps affected trust stamps (recomputation only) unless `--no-restamp`. `--dry-run` writes nothing. No docs rebuild. |
| `move-evidence <id> --from URL --to URL --notes "…" [--type TYPE]` | ✓ | — | Corrects the address of ONE evidence row in place (#2837), keeping its type, counts, dates and verification. Names the row by its current address (add `--type` when rows of several types share it). Checks run before any write: refuses frozen skills, an ambiguous or duplicate row, a move that would leave a 4★ or higher skill without a live-usage row, and any change that would move a named skill's score or grade. It cannot tell whether the new address is the same source, so it prints a note when the repository or site differs. Logs both addresses on the timeline. `--dry-run` writes nothing. |
| `add-nested-suite-members <parent> <nested> <members…>` | ✓ | — | Appends existing Named leaves to one nested fusion in `registry/suites/<parent>.json`; never creates a manifest. Refuses frozen suites or members, members assigned elsewhere and suites as members; schema-validates before an atomic write. Writes only the manifest (no timeline event); `gaia dev docs` then syncs `suiteRef`/`suiteComponents`. `--dry-run` writes nothing. No docs rebuild. |
| `remove-nested-suite-members <parent> <nested> <members…>` | ✓ | — | Inverse of `add-nested-suite-members`. Errors on a member not currently in the nested fusion; refuses frozen suites or members and emptying the group; schema-validates before writing. Clears a removed leaf's stored `suiteRef` when it names the parent (the build cannot unset it), with a `note` timeline event. `--dry-run` writes nothing. No docs rebuild; run `gaia dev docs`. |
| `support migrate <named_id> --supports a,b --reason …` | ✓ | — | Founder ruling HOLD-047 (option A): support skills hold no rank. Atomically turns a Named Skill into an unranked support piece: writes the `registry/support/components.json` entry (with `formerNamedId`) and a migration record under `registry/support/migrations/`, removes the record through the `gaia dev rm` path (suite references stripped, parent suites logged), and logs a `note` on each supported skill. A record still unlocked in a user tree is dropped from that `skill-trees/<user>/skill-tree.json` (`unlockedSkills` and `stats.totalUnlocked`) with a `demote` event written by the same writer as `gaia dev timeline --user`; the tree is part of the restore set. Unlike `gaia dev rm`, it does not refuse on an unlocked entry; it refuses on an unreadable tree. Pre-flight refuses: no `--supports`, an unregistered/self/frozen target, a frozen or capstone record, a record listed by a frozen parent suite (named `suiteComponents` or a `registry/suites/` manifest), a record that other pieces support, a pin that is not `https://github.com/<o>/<r>/blob/<40-hex>/<dir>/SKILL.md` (`--pin`, default the record's `links.github`), no licence at the repo root (`--license-path`, default LICENSE/LICENSE.md/LICENSE.txt/COPYING), a hash differing from `--expect-skill-sha256`/`--expect-license-sha256`, an unrecognised licence without `--license`, and a duplicate piece id. Fetches the one pinned commit shallowly and re-runs the installer's verification. Any failure restores every touched file. One canonical transaction lock spans the authoritative re-check and user-tree scan, the snapshot, every write and the rollback; the preview before the confirmation prompt is advisory. `--dry-run` prints the plan. Rebuilds only with `--build`, which is not part of the transaction: the migration is committed first, and if the rebuild fails the command exits non-zero with "the migration is committed … Run `gaia dev docs`". |
| `support add <piece_id> --name … --supports a,b --pin URL --reason …` | ✓ | — | Same pre-flight as `migrate` for a new piece with no Named Skill record; logs a `note` on each supported skill. No docs rebuild. |
| `support rm <piece_id> --reason …` | ✓ | — | Removes a piece; logs a `note` on each supported skill (refuses if one is frozen). |
| `support list [--target <id>] [--json]` | – | — | Read-only list of support pieces. `gaia skills install <supported skill>` installs its pieces (pinned, marker `.gaia-support-component`), also when a suite root has no `links.github` or its own install fails; uninstalling the skill releases them. Upgrades: `gaia skills install|info` (also `--suite` and share bundles) resolve a renamed id through the named index `aliases` map with a stderr note, and refuse a piece's `formerNamedId` (naming the skills it now supports) instead of cloning `github.com/<old id>`; a pre-upgrade install recorded under `formerNamedId` at the piece's path is replaced by the pinned piece, any other occupant is refused with the command that removes it, and a named or direct install never replaces an installed piece. Commit-pinned `links.github` (`blob/<40-hex>/…`) installs by shallow-fetching that commit. |
| `timeline <id> …` | ✓ | — | No `--user` → registry node timeline; `--user <name>` → `skill-trees/<name>/skill-tree.json`; `--timestamp` valid only with `--user`. Rebuilds unless `--no-build`. |
| `fuse <generic_id> …` | ✓ | — | Upserts a generic fusion node + optional suite manifest (`registry/nodes\|named\|suites`) + timeline. The prerequisite/fusion timeline event appended when prereqs are set uses action `fuse`; legacy `note` events whose details contain `via 'gaia dev fuse'` are repaired to `fuse` on rerun. No git. Rebuilds unless `--no-build`. |
| `sync-upstream <id> --tag …` | ✓ | — | In-process frontmatter+timeline writer; **no** docs/git side effects. Flag is `--tag` (the module docstring's `--version` is stale). `--dry-run` needs `pyyaml`. |
| `freeze <id> --reason …` | ✓ | — | Sets `installable:false` + `upstream_deprecated` event. `--reason` required, ≤500 chars; refuses if already frozen; **no** docs/git side effects. |
| `release <patch\|minor\|major>` | ✓ | — | Bumps version in-process, then **git add/commit/tag** and (unless `--no-push`) **git push**. `[--sync]` aligns manifests first. Shells out to git. |

> **Rule of thumb:** if a command has no Direct-script cell, its effect (registry mutation + owned timeline event) is only reproducible through `python -m gaia_cli dev <cmd>`. Do **not** hand-edit `registry/` frontmatter to work around a blocked `gaia` binary — use the module invocation, which is the identical code path.

---

## 3. Running and Troubleshooting Tests

We use `pytest` for the Python codebase and `npm test` for npm/MCP packages.

### Run Python Tests
```bash
pytest                               # Run all tests
pytest tests/test_packaging.py       # Run a specific test file
pytest -k "test_docs_build"          # Run tests matching a name pattern
```

### Run Node/MCP Tests
```bash
cd packages/cli-npm && npm test
cd ../mcp && npm run build && npm test
```

### Node suites run inside the Python unit gate
`tests/test_node_suites.py` runs the `node --test` suites under `tests/` (atlas pages, safety, share bundle and the others it lists), so a JavaScript failure fails the Fast tests (unit gate) with a TAP dump. A new `*.test.js` file must be added to its `SUITES` tuple, or have a pytest wrapper of its own; the wrapper fails when a JavaScript file under `tests/` is run by neither (helpers go in `tests/fixtures/`). To run one locally: `node --test tests/atlas-pages.test.js`.

### Run the PR guards before pushing
The vocabulary, lexicon, taxonomy-authority, version-stamp, HTML-sink, and license guards run in
CI as one job (`.github/workflows/pr-guards.yml`). The same runner works locally and picks the
guards your branch touches, so a failure costs seconds instead of a push round:
```bash
python scripts/pr_guards.py              # guards touched since origin/main (incl. uncommitted edits)
python scripts/pr_guards.py --all        # every guard
python scripts/pr_guards.py --dry-run    # list what would run
```
The lexicon and license guards need Node (`npx`); without it they are skipped locally and still run in CI.

### Run Ruff Linting and Multi-Tier Gate
You can run ruff linting locally using either the raw ruff CLI or the multi-tier gate:
```bash
python3 scripts/check_ruff.py --base origin/main # Run the multi-tier gate against the branch you target
ruff check                                       # Run raw ruff check directly against pyproject.toml
python3 scripts/check_ruff.py --update-baseline  # Update scripts/lint/ruff-baseline.json with current counts
python3 scripts/check_ruff.py --prune-baseline   # Prune stale baseline entries after paying down tech debt
python3 scripts/check_ruff.py --stale fail       # Fail gate if changed files resolve debt without pruning baseline
```

#### Why Ratchet vs. Blocking Rules
The Ruff lint gate enforces three distinct tiers:
- **Blocking (`F821`, `F811`, `F63`, `F7`)**: Correctness rules block at zero across the entire codebase to prevent syntax and runtime errors. Any introduced violation fails immediately.
- **Ratchet (`F401`, `S110`, `S112`, `E722`)**: Git diff identifies changed files; the committed `scripts/lint/ruff-baseline.json` sets the allowed baseline violations. Untouched files pass. Unlike blocking rules, existing debt is permitted.
- **Advisory (`BLE001`)**: Blind exception handling (`except Exception:`) outputs an advisory warning but does not fail the gate (exit code 0).

#### Monotonic Ratchet and Baseline Maintenance
- **Monotonic Ratchet Behavior**: Ratchet violations match on an exact, stable fingerprint `(file, code, normalized_message)` rather than a loose per-file count. Resolving an existing baseline violation never frees up capacity or leaves room for a different new violation in that file. Any unbaselined violation in a changed file immediately fails the ratchet gate.
- **Baseline Monotonicity Against Base Ref (Shrink-Only)**: The gate resolves exactly one base: `--base-baseline <ref_or_file>`, else `--base <ref>`, else `origin/$GITHUB_BASE_REF` in a pull request, else the push's `before` commit (its parent for a new branch). There is no search across other refs: when that base cannot be resolved, the gate fails closed with exit code 2 (locally, pass `--base <the branch you target>`). If any entry is added to `scripts/lint/ruff-baseline.json` compared to the base's baseline, the gate fails with exit code 1 (`[BASELINE]`). The baseline may only shrink, never grow.
- **First Adoption**: When the base has no baseline yet, the gate exports the base tree, scans it with this checkout's ruff config, and treats those ratchet findings as the base baseline. An entry is allowed only if the base itself already has that finding; a new violation recorded together with its own baseline entry fails as `[BASELINE]`.
- **`--update-baseline` Prohibited in CI**: `--update-baseline` is strictly a local developer utility and cannot be run in CI environments (`CI=true` or `GITHUB_ACTIONS=true` fails closed with exit code 2). CI enforces that technical debt is never newly baselined.
- **Pruning the Baseline (`--prune-baseline`)**: When technical debt is paid down (e.g. unused imports removed or exception handling cleaned up), run `python3 scripts/check_ruff.py --prune-baseline` to prune entries from `scripts/lint/ruff-baseline.json` that are no longer present. Unlike `--update-baseline` which records all current violations and can grow the baseline, `--prune-baseline` only shrinks the baseline monotonically and never adds new violations.
- **Stale Entry Handling (`--stale {warn,fail,ignore}`)**: When files modified in a PR resolve baseline violations, those baseline entries become stale. By default (`--stale warn`), the gate prints `[STALE]` notices indicating which entries have been resolved and can be pruned. With `--stale fail`, the gate fails with exit code 1 if stale entries remain in changed files, enforcing that PRs which clean up debt also prune the baseline. With `--stale ignore`, stale checking is skipped.
- **Scanner Fail-Closed Guarantee**: Ruff in JSON mode (`--output-format json`) outputs `[]` on clean scans. Any empty stdout (on exit code 0 or 1), non-list JSON, or unexpected exit code fails closed with exit code 2.

### Test-suite conventions

**a. Default timeouts (never use `--timeout-method=thread`)**
`pyproject.toml` sets `timeout = 60` and `timeout_method = "signal"` as pytest defaults.
Do not pass `--timeout-method=thread` on the command line — it kills the entire pytest
process on the first timeout instead of just the offending test, masking every subsequent
failure.  Use `@pytest.mark.timeout(N)` on individual slow tests to raise the cap.

**b. `os.execvp` / `os.execv` are blocked by an autouse fixture**
`tests/conftest.py` installs a session-scoped autouse fixture `_block_process_replacement`
that monkeypatches `os.execvp` and `os.execv` to raise `RuntimeError`.  Any test that
legitimately needs to assert exec behavior must explicitly monkeypatch those functions
(e.g. with a recorder lambda) before calling the code under test.

**c. Tests must never write outside `tmp_path`**
Commands like `gaia dev docs`, `gaia scan`, and `gaia graph` write render artifacts to
the registry root they resolve.  Run such commands with `cwd` pointing to a directory
inside `tmp_path` (or a full clone of the needed dirs inside `tmp_path`) so writes stay
isolated.  After adding or modifying any test that invokes a write command, verify
isolation with `git status --porcelain` and confirm no files under `docs/`, `registry/`,
`skill-trees/`, or `README.md` are modified.

**d. `tests/_archive/` — quarantine policy (archive, never delete)**
Obsolete tests or tests that target removed functionality are moved (never deleted) to
`tests/_archive/<original-filename>` with a header comment
`# ARCHIVED YYYY-MM-DD: <reason>` and an entry added to `tests/_archive/README.md`.
The directory is excluded from collection via `norecursedirs` in `pyproject.toml`, so
archived tests do not run.  Two failed repair attempts are the threshold for archiving.

**e. `helpers.strip_ansi` for asserting colored CLI output**
The CLI emits ANSI color codes.  Import `strip_ansi` from `tests/helpers.py` to normalize
output before asserting on text content:
```python
from helpers import strip_ansi
assert "Getting started" in strip_ansi(result.stdout)
```

**f. Network and clock are injected, never hit (auth tests)**
`gaia_cli/auth.py` (GitHub sign-in, PRD #155) routes *all* network through a
single `auth.http_request` function — monkeypatch it to go fully offline (see
`FakeHTTP` in `tests/test_auth.py`).  `poll_for_token` takes `sleep=`/`now=`
callables; pass fakes to drive GitHub's device-flow backoff in zero time (these
are parameters, not module attrs — patching `auth.time.sleep` won't reach the
bound default).  Token storage degrades gracefully: `keyring` is the optional
`[auth]` extra; without it the chmod-600 `GAIA_HOME/hosts.json` fallback is used,
so the suite is green with no keyring installed.  Full design + coverage map:
`tests/AUTH_TEST_SUITE_HANDOVER.md`.

**g. Full hermeticity on Windows/pi-shell — known limitations**
A plain `pytest -q` should be clean on any dev machine, but two categories
still need something installed beyond the base `pip install -e .`, and one
category depends on how your shell attaches stdin:
- `@pytest.mark.packaging` tests (`tests/test_packaging.py`) build and
  install a real wheel — they need the optional `build` package
  (`pip install -e ".[dev]"`) and skip cleanly without it.
- `@pytest.mark.tui` tests (`tests/test_tui_tokens.py`) import
  `gaia_cli.tui`, which pulls in the optional `textual` package
  (`pip install -e ".[tui]"` or `".[dev]"`) — they skip cleanly without it.
- If your shell attaches a real TTY to `pytest`'s stdin (common on Windows
  consoles and some pi-shell/xterm setups), subprocess-spawning CLI tests
  that don't force non-interactive mode can trip `gaia push`'s interactive
  multiselect. The suite's own subprocess tests already pass `--yes` /
  force `sys.stdin.isatty() → False` for this reason — if you hit this in
  a new test, do the same rather than relying on the ambient shell.

If you don't have `build`/`textual` installed, run the fast/hermetic subset:
```bash
pytest -m "not packaging and not tui"
```

---

## 4. Common CI Failures & Troubleshooting Reference

Refer to [CLAUDE.md](CLAUDE.md) and [AGENTS.md](AGENTS.md) for full context.

### A. Stale Documentation Crash (`gaia dev docs --check` fails)
* **Symptom:** Modifying `registry/named/` or `registry/nodes/` triggers a CI failure on the docs check.
* **Symptom on a PR that touched no registry data:** a generated file under `docs/api/v1/skills/` differs by one value. Some projected fields are derived from today's date, not from the registry (example: `sourceTenureDaysGte180AorS` in `docs/api/v1/skills/latent-spaces/brag.json` flipped on 2026-12-13, 180 days after its `sourceStartedAt`, and failed an unrelated PR, #2682). The change is not yours. Run `gaia dev docs`, commit only the regenerated file, and say in the PR body that it is a date rollover.
* **`--check` changes no file:** it copies the tree to a temporary directory, runs the whole build there and fails if the committed Class S output drifts. To apply the changes, run the build in write mode (below). See CLAUDE.md § "Class P vs Class S".
* **On a `review/meta/*` curation branch, do not `git add docs/`.** That stages the rolling and decorative files CLAUDE.md § "Curation PR" says to leave out (`docs/api/v1/trending/`, `docs/okf/`, most of `docs/og/` and `docs/badges/`), and the Stale Artifact Guard (§ H) rejects a curation branch that changes trending. Stage with `python scripts/review_meta_close.py stage --contributor <handles> --apply`, then add by hand what its allowlist leaves out but `--check` fails on: `docs/sitemap.xml` when a new contributor profile appeared (`tests/test_seo.py::test_sitemap_script_check_passes`) and the Atlas prerender pages (§ J). Intake #2867 needed a separate commit for each (`eeaab71f5` Atlas pages, `f49fa892b` sitemap), and the stale sitemap failed both the generated-docs check and the unit gate (runs 52794848040 and 52794848258, 2026-12-30).
* **Fix (Local):** Run the documentation build locally and commit the regenerated assets with a `[skip-gen]` commit tag so the auto-sync workflow does not double-regenerate. On a non-curation branch:
  ```bash
  gaia dev docs
  git add docs/                     # Class S site artifacts (tracked)
  # registry/gaia.json is Class P — gitignored on main, do NOT git add it
  git commit -m "chore(docs): regenerate artifacts [skip-gen]"
  ```

  Optional: --auto-clean (local-only)

  If you prefer a local convenience to remove stale left-only generated files in certain bundles (e.g. the okf bundle), run the generator in write mode with --auto-clean. This will remove left-only committed files that are no longer produced by the generator and rewrite generated artifacts:

  ```bash
  python3 scripts/build_docs.py --auto-clean
  ```

  Notes:
  - --auto-clean is opt-in and OFF by default; do NOT enable it in CI. It is intended for local maintainer use only.
  - Always inspect git changes (git status && git diff) before committing; this tool only removes left-only files in targeted bundles.
  - If unsure, prefer the manual regenerate + review workflow above.

  Additional notes:
  - build_docs.py now normalizes the ledger "version" field (and generatedAt) when run with --check to reduce spurious failures caused by routine version bumps. This should make local --check results more consistent with CI; still follow the regenerate+commit flow for intentional version changes.

  Reproduce CI merge snapshot locally (replace <PR_NUMBER>):
  ```bash
  git fetch origin pull/<PR_NUMBER>/merge:refs/tmp/pr-<PR_NUMBER>-merge
  git checkout refs/tmp/pr-<PR_NUMBER>-merge
  gaia dev docs
  git add docs/
  git commit -m "chore(docs): regenerate artifacts [skip-gen]"
  ```
  Notes:
  - Run these commands from the repository root.
  - If your branch introduces new CLI flags, run via the worktree source: `PYTHONPATH=$(pwd)/src gaia dev docs` or install editable (`pip install -e .`) first.
  - Inspect all changes before pushing; prefer small, reviewable commits.

* **Fix (CI):** Manually trigger the **Auto-Sync Registry Artifacts** GitHub Action on your branch.
* **Encoding note (Windows):** `gaia dev docs` invokes subprocess scripts (`generateBadges.py`, `generateOgCards.py`, `renderGraphSvg.py`) that read UTF-8 JSON. On Windows, the default `cp1252` codec will choke on non-ASCII contributor handles or skill descriptions. Always export UTF-8 env before running:
  ```bash
  PYTHONIOENCODING=utf-8 PYTHONUTF8=1 gaia dev docs
  ```

### B. Missing `numpy`/`scipy` / `cairosvg` during Docs Build
* **Symptom:** `ModuleNotFoundError: No module named 'numpy'` or `scipy.linalg` when running `gaia dev docs`.
* **Fix:** `scripts/build_layouts_3d.py` requires these libraries for 3D layout solving. Install them using the virtualenv:
  ```bash
  pip install -e ".[docs]"
  ```
* **Symptom:** Docs build runs but mysteriously deletes PNG images under `docs/og/`.
* **Fix:** This is caused by `cairosvg` not being installed in the environment where the documentation is built. Run `pip install cairosvg` or restore the PNGs using git before committing:
  ```bash
  git checkout HEAD -- docs/og/
  ```

### C. Pre-Existing Test Failures (Not Regressions)
* **Symptom:** Certain tests fail even on clean branches.
* **Explanation:**
  - `test_tui_tokens.py`, `test_meta_merge`, and `test_docs_build_can_run_from_registry_clone_without_registry_flag` fail in environments missing optional dependencies or due to CLI packaging constraints. Do not attempt to fix them in unrelated PRs.
  - `test_built_wheel_contains_only_python_package_data` and `test_wheel_install_smoke_tests_console_script` fail if your system has `setuptools<77` installed. Run `pip install "setuptools>=77"` to resolve this.

### D. Worktree CLI Resolves to Installed Version, Not Branch Source
* **Symptom:** Running `python3 -m gaia_cli ...` (or the `gaia` shim) inside a `.claude/worktrees/<branch>/` checkout uses the system-installed CLI rather than the worktree source. New flags introduced on the branch (e.g. `--source-started-at`, `--reviewers`) are reported as unrecognized arguments.
* **Fix:** Force the interpreter to import from the worktree source by setting `PYTHONPATH`:
  ```bash
  PYTHONPATH=/path/to/worktree/src python3 -m gaia_cli dev evidence ...
  ```
  Alternatively, run `pip install -e .` from inside the worktree to rebind the editable install to that checkout.

### E. Version Lockstep Violation
* **Symptom:** Pre-commit hook fails complaining about version mismatches.
* **Fix:** The version strings in `pyproject.toml`, `packages/cli-npm/package.json`, and `registry/gaia.json` must be identical. Align them automatically:
  ```bash
  gaia dev release <patch|minor|major>
  ```

### F. Windows symlink failures during `gaia skills install` or tests
* **Symptom:** `OSError: [WinError 1314] A required privilege is not held by the client` when installing a named skill, or `test_install` / `test_share` / `test_suite_install` failing with permission errors.
* **Background:** `gaia skills install` symlinks the cached skill into `.agents/skills/<name>/` so the file at the link target is also visible to local agents. On Windows, `os.symlink()` requires Developer Mode (Settings → Privacy & security → For developers) OR the `SeCreateSymbolicLinkPrivilege` token. Many Python builds and nested-process contexts don't inherit the privilege even with Dev Mode on.
* **Fix (since PR #804, v5.0.10+):** the CLI now falls back to NTFS junctions (`mklink /J`) for directories and hardlinks for files via `src/gaia_cli/windowsLinks.py::makeLink`. **No action needed** — the failure should never surface.
* **If you DO see it on a newer Windows runner**: the helper raised `OSError` because all three mechanisms (symlink, junction, hardlink) failed. Check the surrounding message for `mklink` stderr; common causes are an antivirus blocking `cmd.exe` invocation or the target being on a network mount that doesn't support junctions. Workaround: install to a local NTFS path, then sync.
* **Caveat:** `os.readlink()` does **not** work on NTFS junctions. If your code introspects the link target, use `os.path.realpath()` or the project helper `windowsLinks.readLinkTarget()`. The two tests that hit this were updated in PR #804.

### G. Workflow Hygiene Guard fails (`missing-timeout`)
`.github/workflows/workflow-hygiene-guard.yml` blocks any new GitHub Actions job without
`timeout-minutes`. Detection is the Steward `ci-workflow` sensor's own rule, so the gate and the
Steward census always agree; the gate only compares it with
`scripts/lint/workflow-timeout-baseline.json`, the open set when the gate landed.
```bash
python3 scripts/check_workflow_hygiene.py                   # same check as CI
python3 scripts/check_workflow_hygiene.py --base-ref origin/main   # also refuse baseline growth
python3 scripts/check_workflow_hygiene.py --prune-baseline  # drop entries whose job now has a timeout
```
* **`[BLOCKING]`**: a new job (or a new workflow) has no `timeout-minutes`. Add one sized to the
  job's real waits. Do not add it to the baseline: an entry the base ref does not justify fails as
  `[GROWN]`. When the base has no baseline yet, "justified" means it is already a sensor finding at
  the base commit.
* **`[STALE]`**: a baselined job now has a timeout or no longer exists. Run `--prune-baseline` and
  commit the result. The baseline only shrinks. CI only warns (`[STALE-WARN]`) on PRs into and
  pushes to `dev/*`, so one-file Steward repair lanes stay green, and fails everywhere else,
  including the `main` gate; prune once per integration.
* **`[EXCLUDED]`**: jobs in the gh-aw lock files pinned by name in the baseline
  (`excluded.generated-lock-files.files`), and only while each still carries the gh-aw banner and
  has its `.md` source beside it. gh-aw v0.92.6 refuses per-job timeouts on compiled jobs and a hand
  edit is overwritten by the next compile, so they are reported, never blocking, and stay open in the
  Steward census. Never hand-edit a lock file to silence them.
* **`[UNPINNED]`**: a workflow that looks generated (banner or `.lock.yml` name) but is not pinned.
  Its jobs are blocking. A real new gh-aw lock is pinned deliberately in the baseline, and a pin the
  base ref does not justify fails as `[GROWN]`.
* **Exit 2**: the gate could not evaluate (unparseable workflow, malformed baseline, unresolvable
  base ref). It fails closed.
* The same job runs **zizmor** (`--min-severity high --min-confidence high`) as advisory output
  only. Its measured precision and the proposed ratchet criteria are in `scripts/lint/zizmor-triage.md`.

### H. Stale Artifact Guard fails (generated files go back to an old state)
`.github/workflows/stale-artifact-guard.yml` stops a PR from putting back an old copy of a generated
file (#2500). It usually means a merge of `main` kept the branch's copy. It covers the files that
`gaia dev docs` writes: under `docs/` the API and trending data, graph files, badges, OG cards, OKF,
contributor pages, schemas, design tokens, sitemap, tree, weekly reports and the 3D layout, and
outside it `registry/registry.md`, `registry/combinations.md`, `registry/real-skills.md` and `.html`,
and the `skill-tree.md` pages. Pages written by hand that hold generated parts, such as
`docs/index.html`, are not covered.
```bash
python3 scripts/check_stale_artifacts.py        # same check as CI: HEAD against origin/main
python3 scripts/review_meta_close.py check      # the same rules on the staged result, also mid-merge
```
* **`would undo what origin/main already published`**: run the printed `git restore` command, then
  commit. If the branch changes registry sources, run `gaia dev docs` after it and commit the rebuilt
  files. Each file is listed with the reason: a merge kept the branch's side, or part of it, or the
  bytes equal an earlier version.
* **`file(s) go back to an old state, but the branch changed their sources`**: only a note. What goes
  back is something `gaia dev docs --check` never forgives, such as the Origin flag in an API file or
  anything in a contributor page, so that check fails unless the file is a correct build.
* **`review/meta/* branches must keep main's copy`**: a curation branch never changes
  `docs/api/v1/trending/**`. Restore it the same way. No label lifts this rule.
* **The old state is right** (for example a badge after a rank correction is undone, or a deliberate
  revert): a maintainer adds the label `allow-artifact-rollback`. The files are then listed as a
  warning. Locally, use `review_meta_close.py check --allow-rollback`.
* **Exit 2**: the history needed for the answer is missing. In a shallow clone run
  `git fetch --unshallow --filter=blob:none origin`. The guard fails closed.
* New regenerations pass, and so does removing a page that was already published. A rebuild that
  gives the branch's bytes again after a merge passes when it has everything main changed. The guard
  cannot tell who is right when both sides changed the same value; if it is the branch, use the label.
* Not caught: a rebase, a squash or a plain commit that puts the branch's own regeneration, never
  published before, over a newer copy from `main`. Without a merge that had both copies it looks like
  a new build, so it passes.
* Automated release branches in this repository may rebuild a file to earlier bytes; a merge that kept
  an old copy still fails there.

### I. Unit gate fails in `tests/steward/test_security_reconciliation.py` (`changed sourcePath: ...; classification requires re-review`)
The 39 reviewed credential-scan dispositions in `docs/agents/security/2283-dispositions.json` pin the exact SHA-256 of each source file they cover, including `.github/workflows/sync-artifacts.yml` (`scripts/check_security_dispositions.py`). Any edit to one of those files fails the Fast tests (unit gate), even a comment. Do **not** refresh `reviewedSourceSha256` to get green: the hash records that a human re-reviewed the bytes. Split the edit out of your PR, or leave the PR for human security re-review and say so in its body (done for #2686 on 2026-12-14). See `docs/agents/security/2283-reconciliation.md`.

### J. Unit gate fails in `atlas-pages.test.js` ("the committed pages match a fresh build")
The prerendered Atlas pages (for example `docs/changelog/index.html`, between the `gaia:atlas-start` and `gaia:atlas-end` markers) are built from the data under `docs/`. They go stale when the data changes underneath them, typically after merging `main` into a long-lived `dev/*` branch (the #2761 holiday landing failed this way on 2026-12-22, together with the generated-docs check). Run `gaia dev docs` (or `node scripts/atlas/prerender.mjs`, which writes; add `--check` to only list stale pages) and commit the regenerated `docs/` files. Do not edit the markers' contents by hand.

### K. `startup_failure` on Auto-merge, auto-triage or first-time-contributor checks
Every `pull_request_target` workflow ends in `startup_failure` on this repository (#2732, opened 2026-12-19; failing since at least 2026-12-07). It is a repository or organization Actions setting, not your change, and no push fixes it: do not re-run or re-push to clear it. Nothing auto-merges and nothing is auto-labelled meanwhile. Who merges follows [ADR-0002](docs/adr/0002-merge-authority.md): Class C and visible design wait for the founder, and any other PR from a branch in this repository merges once every condition in its section 5 holds. A PR of an allowlisted one-shot run under the founder's own `--oneshot` grant (CLAUDE.md § One-shot execution) keeps its own route: `gaia dev oneshot land <pr>`, which merges with `--apply` only when the final evaluation authorizes it. Never record a grant yourself to use it.

## 5. Safe Merging & Conflict Resolution

* **Class P vs Class S generated artifacts** (codified in PR #800): two distinct classes of generated files live in this repo, and confusing them caused a 12-hour site outage in June 2026 (see `founder/handovers/EPIC780_OPTION_A_DECISION.md`).
  - **Class P (pipeline-internal)** — `registry/gaia.json`, `registry/named-skills.json`, `registry/gaia.gexf`, `registry/gaia.svg`, `registry/layouts_3d.json`, `base_gaia.json`, `src/gaia_cli/data/registry/*`. **Gitignored.** Regenerated by `gaia dev docs` (the first two alone by `gaia dev build --registry-only`); bundled into PyPI wheels at vX.Y.0 minor releases. **NEVER commit these on a feature branch.**
  - **Class S (site-served)** — `docs/graph/gaia.json`, `docs/graph/named/index.json`, `docs/graph/gaia.gexf`, `docs/graph/gaia.svg`. **Tracked in git.** GitHub Pages publishes `main:/docs` as-is; untracking these takes the live site dark. Marked `linguist-generated=true` in `.gitattributes` so PR diff view collapses them.
* **When you change `registry/nodes/` or `registry/named/`**, run `gaia dev docs` and commit the Class S artifacts (`docs/graph/*`) alongside the source change in the same PR. CI Guard E in `docs-cohesion.yml` enforces this.
* **Atomic Refactors:** When moving code (e.g., extracting functions from `main.py` to a new module), do it in a standalone "Move-Only" PR. Do not combine structural refactors with logic changes in the same PR; this causes semantic merge conflicts that Git cannot resolve automatically.
* **Verify after Merge:** Always run a simple smoke test (e.g., `gaia --version`) after resolving merge conflicts to ensure no Git merge markers (`<<<<<<< HEAD`) were accidentally committed.
