# gaiaskilltree.com failover runbook (GitHub Pages ⇄ Cloudflare Worker)

Proven 2026-11-28/29: GitHub hid the gaia-research org after the owner account was
suspended, so Pages returned 404. The site was served from a Cloudflare Worker for
about 21 hours, then switched back to Pages once the account was reinstated.

## Normal state (default)

- GitHub Pages serves `main:/docs`, legacy build, custom domain `gaiaskilltree.com`.
- Cloudflare zone `gaiaskilltree.com` (`f2bb5aac62cb3f0d020223e935f9c474`), Free plan:
  DNS for the apex and `www` is proxied (orange cloud) to GitHub Pages. **The zone has
  no Worker routes.**
- The standby Worker `gaia-skill-tree-backup` stays deployed with **no routes**.
  It is reachable only at its workers.dev URL and serves a frozen snapshot of
  main `cdc9c32ad` `docs/`. It is separate from the PR-preview Worker `gaia-skill-tree`.
- How to tell who is serving: a response with an `x-github-request-id` header came from
  GitHub Pages. The Worker drops `.html` (307 to the extensionless path) and serves `www`
  directly instead of redirecting it to the apex.

## Failover: Pages down → Worker

Use this only when the founder approves it; it is a production deploy.

The quick route, when the standby snapshot is acceptable, is to re-add the two routes.
In the dashboard, open Websites → gaiaskilltree.com → Workers Routes → Add route, and add:
- `gaiaskilltree.com/*` → `gaia-skill-tree-backup`
- `www.gaiaskilltree.com/*` → `gaia-skill-tree-backup`

To also refresh the content, take a local clone (no GitHub API is needed):

```bash
TMP=$(mktemp -d)
git -C ~/gaia-skill-tree archive <main-commit> docs worker wrangler.toml | tar -x -C "$TMP"
cp ~/gaia-archive/november-closeout-2026-11/cloudflare-backup-wrangler.toml "$TMP/wrangler.toml"
# That config already lists both routes; deploying binds them.
(cd "$TMP" && npx wrangler@4.95.0 deploy --config wrangler.toml)
```

The deploy config differs from the repo's `wrangler.toml` in these ways: name
`gaia-skill-tree-backup`, `account_id`, `workers_dev = true`, the two routes, and
`not_found_handling = "404-page"` (serves `docs/404.html` with status 404, like Pages).

Verify: `/` returns 200 and the same bytes as `docs/index.html`, `/named/` returns 200,
an unknown path returns 404, and there is no `x-github-request-id` header.

## Failback: Worker → Pages

1. Check that Pages is published:
   `gh api repos/gaia-research/gaia-skill-tree/pages`
   should report `status: built`, `source main /docs` and `cname gaiaskilltree.com`. This
   is a single call; do not loop it.
2. Check the GitHub origin directly, bypassing Cloudflare:
   `curl -s -o /dev/null -w '%{http_code} %{size_download}\n' --resolve gaiaskilltree.com:443:185.199.108.153 https://gaiaskilltree.com/`
   should return 200 and the size of `docs/index.html`.
3. Delete the two Worker routes. Keep the Worker itself as the standby. Use either the
   dashboard (Workers Routes → delete both) or the API. The wrangler OAuth login works for
   the API: run `npx wrangler@4.95.0 whoami` first to refresh the token.

   ```bash
   TOK=$(grep -E '^oauth_token' ~/Library/Preferences/.wrangler/config/default.toml | sed 's/.*= *"\(.*\)"/\1/')
   ZONE=f2bb5aac62cb3f0d020223e935f9c474
   curl -s -H "Authorization: Bearer $TOK" https://api.cloudflare.com/client/v4/zones/$ZONE/workers/routes        # list the route ids
   curl -s -X DELETE -H "Authorization: Bearer $TOK" https://api.cloudflare.com/client/v4/zones/$ZONE/workers/routes/<id>   # run once per route
   ```

   Never print the token. The OAuth scope cannot purge the cache. Pages responses come
   back `cf-cache-status: DYNAMIC`, so no purge was needed in 2026-11. If stale pages do
   persist, purge from the dashboard (Caching → Purge Everything).
4. Verify: every response carries `x-github-request-id`, `www` returns a 301 to the apex,
   and `/about.html` returns 200 directly.

To remove the standby completely (not the default):
`npx wrangler@4.95.0 delete --name gaia-skill-tree-backup`.

## 2026-11 receipts

- Failover: deployed 2026-11-28 14:11 UTC. Deployment `02de4e68-de9d-4401-a169-569bdc9c2249`,
  version `3c4a9740-332d-467b-9329-a06c147a03b2`, wrangler 4.95.0, 3192 assets.
- Failback: 2026-11-29 11:15 PST. Routes `eefd84d0…` (apex) and `9288b596…` (`www`)
  were deleted through the API and the Worker was kept. Verified that `/`, `/about.html`,
  `/named/` and the `www` redirect were all served by GitHub (`x-github-request-id`).
- Full receipt with byte and hash checks: `~/gaia-archive/november-closeout-2026-11/cloudflare-backup-receipt.md`
  (local only).
