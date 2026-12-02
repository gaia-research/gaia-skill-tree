## Status
issues_found

## Findings

- `src/gaia_cli/install.py:377` - **critical**: Alias resolution fails in a clean repository checkout. Both candidates point to generated `registry/named-skills.json`, which is absent from this worktree; the committed index is `docs/graph/named/index.json`. Here, `namedAliases('.')` returns zero aliases and `gsd-build/get-shit-done` does not resolve. Installation then falls back to cloning the old GitHub reference rather than the current skill. Read the committed index when appropriate, or derive aliases from the named records when the generated index is absent. Add a test using the clean-checkout layout rather than only a synthetic `registry/named-skills.json`.

- `scripts/add_post.py:1240` - **warning**: A link or announcement URL ending in `.html` is treated as a local file without checking containment. A URL such as `../other.html`, or a path through a symlink, can cause the JSON-LD injector to rewrite an HTML file outside `docs`. Resolve the path, require it to remain under the resolved docs directory, and restrict injection to the report actually created or to validated local pages.

- `src/gaia_cli/identityAliases.py:56` - **warning**: Legacy note-based rename chains are resolved only one step. For notes `a/z → b/z` and `b/z → c/z` on current record `c/z`, `buildAliases` returns only `b/z → c/z`; `a/z` is lost. Iterate trusted note targets to a fixed point, while retaining the existing collision checks.

- `src/gaia_cli/support.py:421` - **warning**: Migration deletes the backup before saving the updated named-install manifest, and treats a manifest save failure as success. The old named entry can therefore remain pointed at the newly installed support piece; a later uninstall of the former ID deletes that piece while its support receipt still claims it is installed. Make the manifest update part of the migration transaction and preserve or restore the backup on failure.

## Verification Limits

- Ran the 11 specified changed test files with `PYTHONPATH=$PWD/src python -m pytest … -q`: **384 passed**. The alias tests use a synthetic generated index and do not cover the clean-checkout failure above.
- `python scripts/injectJsonLd.py --check`, `node scripts/atlas/prerender.mjs --check`, and `python scripts/sync_agent_skill_mirror.py --check`: all passed.
- `python scripts/build_docs.py --check` timed out after 120 seconds; full build determinism was not verified.
- Local report spot-check: the committed index has **69 aliases** and **195 buckets with Origin holders**; the support manifest has **9 pieces**, matching those claims. Other report claims were not exhaustively verified.
- No network, deployment, or live upstream installation checks were performed.
