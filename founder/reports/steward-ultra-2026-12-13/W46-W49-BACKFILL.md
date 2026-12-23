# #2680 — Weeks 46 and 49 recovery record

**Disposition: reconstructed historical snapshots, not exact recovered publications.** This is the W46/W49-only backfill against `main` at `f4526cfb5af5c1f18008060b11d02e889b378026`. It does not change W50 (#2674), the Steward sensor or recovery route, trust, or the registry.

## Search for originals

- On 2026-12-14 UTC, searched full Git history across local refs and all 2,525 advertised remote refs (including PR head/merge refs), fetched without a shallow boundary in a scratch Git store. No W46/W49 canonical JSON, HTML, or week-named draft was present in reachable history. Neither publication branch had a PR in the all-states lookup.
- Checked the retained Actions artifact inventory and queried the exact draft artifact names. [The W46 weekly run](https://github.com/gaia-research/gaia-skill-tree/actions/runs/42673514474) at the pinned source SHA failed and lists zero artifacts. The workflow run listing returned no result in the W49 date range. No retained draft or canonical snapshot for either week was found. Deleted/unadvertised refs, expired artifacts and private external copies cannot be ruled out.
- One local W46 Markdown draft was found (Git blob hash `66b649d604fa8691739f4936ca46c78f681e018c`, embedded generation `2026-11-10T21:22:29Z`). It cannot establish original canonical bytes: it has no commit/run binding, is dated after the W46 run, and its first ascension is dated Nov 8 while the pinned projection was generated Nov 4. The Markdown also omits JSON-only fields and rounds scores. It was not used as an input. No local W49 draft was found in the checked Git worktrees.

## Pinned sources and limits

| Report | Historical `main` source commit | Source commit time (UTC) | CLI version at source |
| --- | --- | --- | --- |
| 2026-46 | `f27bfd1881ee96d14c28c7474914f11743f741c3` | `2026-11-09T07:55:45Z` | `9.3.0` |
| 2026-49 | `4c1f2724daf74a60e1e80fae181efce85e49d4da` | `2026-11-30T07:57:12Z` | `9.5.1` |

All input paths below are under `docs/api/v1/trending/`. Times are the embedded `generatedAt` values, not the time of the reconstruction.

| Report | Input file | Git blob ID | Projection `generatedAt` (UTC) |
| --- | --- | --- | --- |
| 2026-46 | `7d.json` | `29edce3a2e479625588cd93bc9c926e45378f34a` | `2026-11-04T19:15:54Z` |
| 2026-46 | `ascended.json` | `75979e6a25f0c6e4e9b7801e91e9d7cb8d149db6` | `2026-11-04T19:15:54Z` |
| 2026-46 | `contested.json` | `26797be7d7750096493a8e3f7a3329dae32e3e41` | `2026-11-04T19:15:54Z` |
| 2026-49 | `7d.json` | `847198e923d2880564089c270e2069111cf8bd40` | `2026-11-24T04:26:23Z` |
| 2026-49 | `ascended.json` | `85f9616de3e1344708b209dfa88c94fa7daae8cc` | `2026-11-24T04:26:23Z` |
| 2026-49 | `contested.json` | `2467a008afcd5edd7979bd9265da5c28d09925eb` | `2026-11-24T04:26:23Z` |

`generate_weekly_report.py` blobs: W46 `7b47ea74852d5e519cb26b0664a6d85292ec0220`, W49 `862886823c08e8038ec12b294e4b96968faf2af5`. The respective `scripts/contentEngine/templates/` trees are `f61a865831dfed4c5824975f91394f4a46a71d98` and `e89f385345894cd1829a8ae044d9fb20cd338653`; both use report HTML template `8893db66883027df007a67f89047f27b6f40ecd3` and synthesizer `ddc56435f6fa367b66dcf6a6a92d00e97bd6ef47`.

These projections are the committed inputs just before each Monday 08:00 UTC schedule, not fresh projections as of that hour. The displayed report date and JSON `generatedAt` are pinned to the report's source commit time as a deterministic as-of marker; they are not evidence of prior publication or the time the projections were made. The archive's top-level `generatedAt` uses the last replay's as-of marker (W49); all 20 prior row timestamps and values are preserved. The L3 generator takes the historical top entries in projection order. No reranking, live inputs, scoring rebuild, or LLM synthesis was used. Changes after the source projections were produced are not represented.

## Replay into scratch

Run from a checkout of the pinned `main` base with the two source commits available. The verified replay used Python 3.14.6, Jinja2 3.1.6, MarkupSafe 3.0.3 and Node 24.17.0. This writes only a temporary candidate tree. The historical generator rebuilds the archive JSON from base history plus the two additions. The pinned base Atlas prerender refreshes the links inside the original archive shell, leaving its `CollectionPage` JSON-LD and all bytes outside the render markers intact. The base cache-busting helper stamps the new pages' site version and asset references, without changing the historical generator version in the report metadata.

```bash
set -euo pipefail
base=f4526cfb5af5c1f18008060b11d02e889b378026
work=$(mktemp -d)
mkdir "$work/base"
git archive "$base" -- pyproject.toml docs/reports docs/api/v1/reports \
  docs/js/atlas-{core,reports}.js scripts/atlas/prerender.mjs \
  docs/graph/gaia.json docs/graph/named/index.json docs/meta/posts.json \
  | tar -xf - -C "$work/base"
for entry in \
  2026-46:2026-45:f27bfd1881ee96d14c28c7474914f11743f741c3 \
  2026-49:2026-48:4c1f2724daf74a60e1e80fae181efce85e49d4da; do
  IFS=: read -r week prior source <<< "$entry"
  snap="$work/$week"
  mkdir "$snap"
  git archive "$source" -- pyproject.toml scripts/contentEngine scripts/publication_context.py \
    docs/api/v1/trending/{7d,ascended,contested}.json "docs/reports/$prior/index.html" \
    | tar -xf - -C "$snap"
  GAIA_CONTENT_ENGINE_LLM=0 PYTHONPATH=src python - "$snap" "$work/base/docs" \
    "$(git show -s --format=%ct "$source")" "$week" <<'PY'
import sys
import tomllib
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

snap, docs = map(Path, sys.argv[1:3])
clock = datetime.fromtimestamp(int(sys.argv[3]), timezone.utc)
week = sys.argv[4]
assert clock.strftime('%G-%V') == week
for path in (docs / 'reports' / week, docs / 'api/v1/reports' / f'{week}.json'):
    assert not path.exists(), path
sys.path.insert(0, str(snap / 'scripts/contentEngine'))
import generate_weekly_report as gen
version = tomllib.loads((snap / 'pyproject.toml').read_text())['project']['version']
with patch.object(gen, '_isoNow', return_value=clock.strftime('%Y-%m-%dT%H:%M:%SZ')), \
     patch('importlib.metadata.version', return_value=version):
    report = gen.run(snap / 'docs/api/v1', docs, publishFlag=True, now=clock)
assert report['reportId'] == week and report['salvageLayer'] == 'L3'
assert (snap / 'docs' / report['urls']['previous'].lstrip('/') / 'index.html').is_file()
PY
done
git show "$base:docs/reports/index.html" > "$work/base/docs/reports/index.html"
node "$work/base/scripts/atlas/prerender.mjs" --docs "$work/base/docs" --only reports
PYTHONPATH=src python - "$work/base" <<'PY'
import sys
import tomllib
from pathlib import Path
from scripts.build_docs import _apply_cache_busting

root = Path(sys.argv[1])
version = tomllib.loads((root / 'pyproject.toml').read_text())['project']['version']
for week in ('2026-46', '2026-49'):
    page = root / 'docs/reports' / week / 'index.html'
    page.write_text(_apply_cache_busting(page.read_text(encoding='utf-8'), version), encoding='utf-8')
PY
printf 'Candidate docs: %s\n' "$work/base/docs"
```

Expected Git blob IDs (two clean replays produced identical bytes):

| Candidate path | Git blob ID |
| --- | --- |
| `docs/api/v1/reports/2026-46.json` | `57bfe17849da1808a97d796f1f07623ece529116` |
| `docs/api/v1/reports/2026-49.json` | `53fb372a23dd10bb5a7dc485a1b6bef3b4f1cb0d` |
| `docs/reports/2026-46/index.html` | `21b39a3ed6d3eb1655f6dcb555e5b14c925ebe30` |
| `docs/reports/2026-49/index.html` | `134d71404b7fc01aeb7a89f23f0fb81992d0c6dd` |
| `docs/api/v1/reports/index.json` | `94af2e39e32fe10a7589e79382cd49495028adaa` |
| `docs/reports/index.html` | `5a893dd7fd6118a9bc6b2b1f8114f8c794423c33` |

Local checks confirmed that the four report files are additions, all 20 original report pairs are byte-identical to the base, and the JSON and HTML indexes represent the same 22 weeks. The report URLs, prior-week links, JSON fields, JSON-LD, Atlas prerender and nav mounts were checked; all 14 Content Engine tests passed. This local recovery is not an independent verification, a CI verdict, or approval to publish, merge, or change the order in the founder directive.
