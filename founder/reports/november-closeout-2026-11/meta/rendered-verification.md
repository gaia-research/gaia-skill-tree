# November closeout — preview verification

## Final seal: `817f029a8` (2 December 2026)

**Deployment:** [`dev/nov-closeout-seal` at `817f029a804f0d0f9245fc5a4707019b010bc873`](https://github.com/gaia-research/gaia-skill-tree/commit/817f029a804f0d0f9245fc5a4707019b010bc873), the final integration tip with nothing added. [Cloudflare workflow run 46850572340](https://github.com/gaia-research/gaia-skill-tree/actions/runs/46850572340), success, built from `817f029a8`. [Preview URL](https://gaia-skill-tree.marco-tngsn.workers.dev/) is a shared slot. Browser: live Chromium via Ego Browser; desktop 1440×960 and mobile 390×844 with reduced motion. No production writes.

**HTTP byte parity: 14/14** at 09:29:27Z, all status 200, each compared with `git cat-file blob 817f029a8:docs/<path>`: `graph/{named/index.json,gaia.json,ledger/data.json}`, `api/v1/{leaderboard.json,skills/index.json,evidence-types.json,contributors/garrytan.json,skills/browser-use/browser-harness.json}`, `badges/registry.json`, `og/garrytan/gstack.png`, `u/garrytan/index.html`, `evidence/index.html`, `trust/leaderboard/index.html`, `trust/ledger/index.html`. A recheck at 09:31:44Z, after the browser captures (09:30:06Z–09:31:32Z), matched 3/3 (`graph/named/index.json`, `graph/ledger/data.json`, `api/v1/leaderboard.json`). The named index changed in #2630, so a match shows the slot served this tip.

| Surface | Desktop and mobile | Checked against |
|---|---|---|
| Home | Stamp `UPDATED 2 DEC 2026`; 318 capabilities, 424 named skills, 57 contributors, 3 Ultimate. No document-width overflow at either width. | Named index at the tip: 424 entries in buckets plus 44 awaiting classification = 468 named records, the conductor's denominator. |
| About | Rendered after the preview redirect (recorded 2026-11-28: preview `/about` differs from production). | — |
| Evidence and Trust Ledger | `745 NAMED-SKILL ROWS · 352 LEDGER RECORDS`; ledger tiles 3 S, 54 A, 57 B, 235 C, 3 ungraded; 60 table rows on first render at both widths. | `docs/graph/ledger/data.json`: 352 rows, same grade split. |
| Leaderboard | `349 GRADED SKILLS · UPDATED 2 DEC 2026`. | `docs/api/v1/leaderboard.json`: 352 rows, 3 ungraded. |
| Contributor profiles | `/u/garrytan/` rendered; `/u/huggingface/` shows no named skill and "6 more skills are awaiting a name", consistent with `huggingface/huggingface-llm-trainer` at 1★ after #2630. | Redaction rule: 1★ skills have no public row or badge. |
| Badges (focus) | `/badges/?u=mattpocock&s=grill-me`: "Found badges for @mattpocock — 1 approved repo on file"; `grill-me` 3★, rank Ultimate 5★, 39 named skills; all eight badge images loaded at both widths. | `badges/registry.json` byte parity above. |

These are sampled routes, not a crawl of every route, card or asset. The 13-D sweep's liveness dimension is not part of this check; it carries the 2026-11-27 link results (link probing off by Lead ruling, see `inputs/seal-receipts-2026-12-02.json`).

Local archive: `gaia-archive/november-closeout-2026-11/rendered-817f029a8/` (not committed).

| File | SHA-256 |
|---|---|
| `browser-observations.json` | `8c9e9f6d63aa4ec1f85172b782958302665f91731361c313a929940d5d92873b` |
| `badge-focus.json` | `38b9d213e2c15f37391545c89fa9e3f47ea8bedd6c5e9927f8d7eaaa79b77c22` |
| `shots/desktop-about.png` | `0ea77261f9869031dae3b41f57b8af934a6793b6229cd45ec06a7a11d04de5ed` |
| `shots/desktop-badge-focus-output.png` | `29c39456c31dfd7847825f4ba756a5d6bd42c40e14eced50a50557e5eb9c86f0` |
| `shots/desktop-badge-focus.png` | `152277cf3b1168616442dd8df2b4cd12065d3ed13e04a1be989e2c528169e03f` |
| `shots/desktop-evidence.png` | `215b242cf04ebbef845e08791014f310f796284209acfd4b677b7bd43e83d8dc` |
| `shots/desktop-home.png` | `4126cb9aa72e03822948bb46df9a822ed63c8e7569cd920b34bb039483b7b9c2` |
| `shots/desktop-leaderboard.png` | `f0d753817bd4f4b2e2382352c37abb6767655bdab66da9c2cabed8eb644c0e8d` |
| `shots/desktop-ledger.png` | `4ff3d54e9d806de376b55d49c61852964d6915b3b891c015bfa70d44ad7e4cd0` |
| `shots/desktop-profile-garrytan.png` | `52b567bde8b36631f35c703a721263e0b4012264e5d7e44625888566e4a28a4b` |
| `shots/desktop-profile-huggingface.png` | `5925ebe6ed27a275fca98b3a03957c7be6f9f284cacdc356fcbc3f841153c11c` |
| `shots/mobile-about.png` | `29163edaaf0b3de44527ac1394acb5861fa79c161592c0653199a77e77c5603b` |
| `shots/mobile-badge-focus-output.png` | `174363957aa5b674fbfe2260324288048f5c26e2a5c27a2279877f45aff8de51` |
| `shots/mobile-badge-focus.png` | `b4df87c1b4a4a2613179f21bb142eb3763a3befa820e5e3751d12dd1e5f0e22d` |
| `shots/mobile-evidence.png` | `244bf6762882f5e77cca7157b9bb71692abd9b1433d5080acc95c3badf6bd56d` |
| `shots/mobile-home.png` | `2f940ceecc11af5a4f95a92aeac9b3765a708fa76a5efeaf08737a7f6a86d49e` |
| `shots/mobile-leaderboard.png` | `de6d82d60a8cb51b2efd2e13ed2c20e39e620a98c6eb33f8734703155c798a55` |
| `shots/mobile-ledger.png` | `f9f52e52ff3be90bb4f59936debbc753222e56da8b7178a0b8356f0cec8c078a` |
| `shots/mobile-profile-garrytan.png` | `03247c68485561c7f32d8a558ccc8efc5f7e0fcea80082e2b984ba49e8f8ee8a` |
| `shots/mobile-profile-huggingface.png` | `79a3087ca1429edca217d040ee2bd711143e78a31b3044b79a2367f9eebd87c0` |

## Earlier verification: combined preview `d97750c3a` (28 November 2026)

**Deployment:** [`dev/november-2026-meta` at `d97750c3ac5c812d45feba7ee1118e0a1e6e7587`](https://github.com/gaia-research/gaia-skill-tree/commit/d97750c3ac5c812d45feba7ee1118e0a1e6e7587), [Cloudflare workflow run 46125143443](https://github.com/gaia-research/gaia-skill-tree/actions/runs/46125143443), success. [Preview URL](https://gaia-skill-tree.marco-tngsn.workers.dev/) is a shared slot and can be overwritten; counts below are from this run (HTTP receipt `2026-11-28T08:21:02Z`). Browser: live Chromium via Ego Browser; desktop 1440×960 and mobile 390×844, with reduced motion for the focused journey/badge captures. No production writes.

| Surface | Observed on the combined preview | Comparison with the pinned revision |
|---|---|---|
| Home and About | Home stamp `2026-11-28`; 318 capabilities, 437 named skills, 54 contributors. About rendered after redirection and showed 318 generic refs. Both viewports showed the home content without document-width overflow. | Published named index has 437 `named` and 46 awaiting/`awakened` entries (483 total). Do not equate the home count with the whole-corpus denominator. |
| API | `skills/index.json` says 349 published API skills, 50 on page one; evidence-types API has 12 entries. Garry Tan sample contributor API and Browser Harness sample skill API returned 200. | Compared downloaded bytes with `git show <SHA>:docs<path>`; see the HTTP receipt below. The API, named index, and ledger have different inclusion rules. |
| Evidence Library | 759 named-skill evidence rows; first 60 rendered on desktop and mobile. | The 437 `named` records in the named index contain 759 evidence rows. This is not the corpus-wide count including generic and awaiting records. |
| Leaderboard and Trust Ledger | Leaderboard displays 347 graded skills and the ranked chart; Trust Ledger displays 354 records (3 S, 51 A, 55 B, 238 C, 7 ungraded), with 60 table rows initially rendered in both viewports. Top record `/gstack` shows 5★, TM 356.11, S. | Leaderboard API and Trust Ledger JSON each have 354 rows; both still contain five published 1★ rows as directed by the founder. The graded chart excludes the seven ungraded rows. |
| Badges | Rendered bench lookup for `garrytan` found two approved repos and the `/gstack` 5★ badge; the desktop README preview showed 117 named skills. | Badge registry agrees for the sample. All 348 badge IDs map to the combined published index, with four rank differences (three Phase II cases plus the #2524 custody overlap). Main was 0/348 after #2558; see `badge-rank-drift.json`. |
| Contributor profile and journey | Garry Tan profile rendered 117 skill rows; `og:image` points to the absolute `/og/garrytan/gstack.png` URL on production and `twitter:card` is `summary_large_image`. Browser Harness rendered 24 journey events (12 initially visible), including the Nov 24 3★ → 4★ rank-up and the July demotion, at both widths. | Contributor API reports 117. The preview `/og/garrytan/gstack.png` matched pinned bytes. Browser Harness skill API reports 4★, 24 events, and the Nov 24 rank-up at `10:30:10Z`. |

**HTTP byte parity: 14/14**, all final status 200. `graph/{named/index.json,gaia.json,ledger/data.json}`, `api/v1/{leaderboard.json,skills/index.json,evidence-types.json,contributors/garrytan.json,skills/browser-use/browser-harness.json}`, `badges/registry.json`, `og/garrytan/gstack.png`, `u/garrytan/index.html`, `evidence/index.html`, `trust/leaderboard/index.html`, `trust/ledger/index.html`. These are tested samples, not a crawl of every route or card.

**About routing is not production-identical.** Preview `/about.html` and `/about/` return empty 307s to `/about` (no trailing slash), which returns 200 and rendered in the browser. Production `/about.html` returns 200 directly; production `/about/` returns 404. The empty initial preview body is not a blank rendered page.

**Known gaps:** [#2549](https://github.com/gaia-research/gaia-skill-tree/issues/2549) (site TM configuration vs engine) and [#2550](https://github.com/gaia-research/gaia-skill-tree/issues/2550) (`HOLD-086`) remain open; this is not a correction to the formula or Origin rules. The [#2555](https://github.com/gaia-research/gaia-skill-tree/issues/2555) fix is visible on the sampled Garry Tan profile, but the pinned meta revision still had old metadata on its branch-only Martin Stepanoški profile. The appraisal branch regenerated only that generated HTML; it was not part of the pinned preview. The corresponding PNG returned 404 on that preview. No share card or badge was regenerated by this lane. These observations do not certify all media assets or close the calendar month.

## Capture and measurement references

Local archive: `gaia-archive/november-closeout-2026-11/rendered-d97750c3a/` (browser PNGs and raw measurement receipts, not committed). Each viewport was captured on Home, About, Evidence, Leaderboard, Trust Ledger and the sample contributor profile, plus focused badge and journey states. Key hashes below identify the retained artifacts:

| File | SHA-256 |
|---|---|
| `http-json-observations.json` | `21ccce1d425b50ff2d6d13a646443f6b41ba88ac0eb093ee506ae637960ab6ce` |
| `browser-observations.json` | `d7f1b0c38c38f8918ee8a09721a7ae725224b5ae177f61121321d0a57e7983c6` |
| `verified-focus.json` | `bb5f1ccf5cf761e532582a2d8bd86c6964559f4a4fde30ac5f9fc65f49c9eb43` |
| `desktop-home.png` | `7b46f433aef9130629f816528af214d9121e3d65d96bf77a25a162b4aaa31cea` |
| `mobile-home.png` | `977f1640b62b228eb2d2fc9501c3eb79824d8c375b5c88757b5746dff098f823` |
| `desktop-journey-verified.png` | `426844c0ca624dddab1101f294bd8ae9ed29a0e905bd69313545de01af5dd42f` |
| `mobile-journey-verified.png` | `f035f4e9b1763c3f939d9aaa76e8b76bd9a55df2e1c48ec93c428cba3d5f9780` |
| `desktop-badge-verified.png` | `cc47baf5f01106614b5cfb92dd57b14139302cdfec744a0ffadf3b8adf64fa9f` |
| `mobile-badge-verified.png` | `4fab886e37489413faf2c74d96549cbe299b4065cbe079752e1e522f73ec5257` |
