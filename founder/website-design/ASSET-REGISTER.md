# Asset Register — Redesign Images, Rive & Reused Repository Art

**Issue:** [#2484](https://github.com/gaia-research/gaia-skill-tree/issues/2484) (umbrella [#2527](https://github.com/gaia-research/gaia-skill-tree/issues/2527), epic [#2481](https://github.com/gaia-research/gaia-skill-tree/issues/2481))  
**Branch:** `docs/website-design-intent`  
**Status:** Design-intent asset inventory for the approved **20 Nov 2026** redesign prototype (`founder/handovers/2026-11-20-skill-tree-redesign/prototype/`), incorporating campaign status and founder rulings through **2026-11-27** (`/Users/marcotiongson/nov-wt/campaign/founder/handovers/2026-11-november-closeout/CAMPAIGN.md`). **Describes and aligns; never stamps assets and never decides open items.**  
**Data snapshot:** **17 Nov 2026** (`prototype/README.md`).

> **Internal naming note:** `Atlas.dc.html`, `atlas.css`, and `.atlas` are internal prototype identifiers only. Never use `"Atlas"` or `"Living Atlas"` as a product or page name in visitor-facing copy; the public explorer is **Tree Explorer** (`Explore`).

---

## 1. Stamp Rule, Campaign Rulings & Handoff Links

### 1.1 Original 20 Nov 2026 Gate & Updated 2026-11-26 Stamping Ruling

- **20 Nov 2026 packet rule (`founder/handovers/2026-11-20-skill-tree-redesign/README.md` L27–36):** Every new image or Rive deliverable follows a four-step gate: (1) **Deliver** exact files with SHA-256 hashes; (2) **Verify** independently by **Terra** against canon and acceptance criteria; (3) **Stamp** by the redesign design lead (`status: "approved"` in `gaia-research` `content/assets/asset-ledger.json` for images, or stamp line in `deliverables/rive/RECEIPT.md` for Rive); (4) **Veto** reserved to the founder (vetoed entries return as `deprecated` / rejected).
- **2026-11-26 founder ruling update (`CAMPAIGN.md` L95–103):**
  > *"The dev preview is the stamp. For the art, utilize the pi team or agy team for any image generation, then show me the final web preview later. For rive and blender, we can technically do it in the closeout but only until we land the meta update phase."*
  - **Acceptance of the Phase I dev preview (`dev/november-2026-cosmetics → main`) is the stamp** — there is no separate per-asset stamp step.
  - **Nothing is stamped yet.** Every candidate asset in `gaia-research` remains `status: "candidate"` until founder acceptance of the Phase I preview (at which point the Lead records `candidate` → `approved` in the `gaia-research` ledger, or `deprecated` if vetoed). Each unstamped slot uses its approved fallback.
  - **2026-11-26 Rive & Blender rulings (`CAMPAIGN.md` L115–120, L140–141):** All Rive work (**R1–R3**, [#2483](https://github.com/gaia-research/gaia-skill-tree/issues/2483)) is **Opus-only and on hold** until the founder frees an Opus agent; **R3** additionally retains its owner-approval gate. Blender canon (**#2463**) stays with the Pi lead under `P1-MOTION` (after `P1-WEB` reaches ready-for-review), with gold-canon ratification remaining founder-owned; both Rive and Blender share the closeout deadline before Phase II Meta lands (otherwise follow-up).
  - **Image route ruling (`CAMPAIGN.md` L106–111):** Image production routes to Codex (`gpt-image-2.6`) or Agy (`Nano Banana 2` / Gemini 3.1 Flash Image per in-session founder override for this campaign).

### 1.2 Handoff & Blob References

- Image packet brief: [`../handovers/2026-11-20-skill-tree-redesign/image-assets-codex-sol.md`](../handovers/2026-11-20-skill-tree-redesign/image-assets-codex-sol.md) ([#2482](https://github.com/gaia-research/gaia-skill-tree/issues/2482))
- Rive request brief: [`../handovers/2026-11-20-skill-tree-redesign/rive-claude-local.md`](../handovers/2026-11-20-skill-tree-redesign/rive-claude-local.md) ([#2483](https://github.com/gaia-research/gaia-skill-tree/issues/2483))
- Prototype handoff board: `founder/handovers/2026-11-20-skill-tree-redesign/prototype/project/Handoff.dc.html`
- Prototype `/_blob/<id>` mapping: [`../handovers/2026-11-20-skill-tree-redesign/prototype/BLOBS.md`](../handovers/2026-11-20-skill-tree-redesign/prototype/BLOBS.md)
- Campaign record: `/Users/marcotiongson/nov-wt/campaign/founder/handovers/2026-11-november-closeout/CAMPAIGN.md` ([#2527](https://github.com/gaia-research/gaia-skill-tree/issues/2527))

---

## 2. New Image Packets (A1–A5)

Per `image-assets-codex-sol.md` L33 and `CAMPAIGN.md` L91, L101, L153, L156, masters and `content/assets/asset-ledger.json` live in `gaia-research`; no raster carries text, and only approved WebP derivatives enter `docs/assets/` after preview acceptance.

| id | role | surface | source | stamp state | fallback |
|---|---|---|---|---|---|
| `st-redesign-a1-arbor-plate` (**A1**) | Arbor reference plate (`3200×2400` PNG master; `1600×1200` & `900×1200` WebP): 5-plane 45° circuit tree on `#1b1d1b`, traces `#61c674`, bone `#eeeae2` terminals; 7:1 bone copy contrast at 35% opacity. | Arbor Hero (`Home.dc.html`), Tree Explorer (`Atlas.dc.html` / `Scene.dc.html`) | `gaia-research` PR `#338` (head `bbc1f0afabdb7d671f9527c35a854be4df099d26`); Blender canon & glTF ([#2463](https://github.com/gaia-research/gaia-skill-tree/issues/2463)) is a separate `P1-MOTION` lane queued after `P1-WEB`. | **`candidate` (Terra PASS; not stamped yet)** | Schematic `.hero-frame` corner brackets + live 5-plane circuit `Scene` |
| `st-redesign-a1-arbor-plate-hell` (**A1 Hell**) | Hell polarity inversion of A1 (`#efece7` paper, black traces, single `#c2181d` trunk filament, red glow rings, 46 base shards). | Arbor Hero (`Home.dc.html`), Tree Explorer (`Atlas.dc.html`) under `data-weather="hell"` | `gaia-research` PR `#338` (`bbc1f0afabdb7d671f9527c35a854be4df099d26`); `assets/generated/skill-tree-redesign/A1-COPY-CONTRAST.md`. | **`candidate` (Terra PASS under `A1-COPY-CONTRAST.md` composition; not stamped yet)** | Schematic `.hero-frame` + live `Scene` in Hell polarity (`#efece7` / `#171618`) |
| `st-redesign-a2-hall-stage` (**A2**) | Single static ceremonial museum vitrine backdrop (`3840×2160` master; `2560×1440` `< 180 KB` & `900×1200` WebP): dark umber plinth `#14120f`, soft gold pool, sub-legible astrolabe rings; replaces placeholders ([#1326](https://github.com/gaia-research/gaia-skill-tree/issues/1326)). | Hall of Heroes (`Heroes.dc.html`) and reusable `/badges/` backdrop | `gaia-research` PR `#338` (`bbc1f0afabdb7d671f9527c35a854be4df099d26`). | **`candidate` (Terra PASS; not stamped yet)** | `docs/assets/ascension-overdrive/aov4-astrolabe-substrate.webp` (and `haze.webp` on `/badges/`) |
| `st-redesign-a3-observatory-floor` (**A3**) | Optional circular stone observatory floor & compass ring with 3 room light beams (`3000×3000` master; `1600×1600` WebP) aligned to `Observatory.dc.html` dome slits (`180°`, `300°`, `60°`). | The Observatory (`Observatory.dc.html`) behind SVG dome | `gaia-research` PR `#343` @ `7198243` (180° rotation fix completed; WebP SHA-256 `d5e2ff18...51bb`; handoff PR `#2531` merged into `dev/november-2026-cosmetics` at `a282f24d8`; `#343` stays open). | **`candidate` (Terra PASS @ `7198243`; not stamped yet — Phase I preview acceptance stamps or waives)** | Dark `--ground` + subtle SVG `#floorglow` (`Observatory.dc.html` L105–107) |
| **A4 (`Character cameos`)** | Conditional Observatory character cameos (`milim.riv` / `lucy.riv` at `96 px` behind `Quiet` / `Off` control). | The Observatory (`Observatory.dc.html` L148–149) | **Reuse of approved art; no new cameos produced** (`CAMPAIGN.md` 2026-11-26 ruling; `image-assets-codex-sol.md` L198–205). | **`waived / reuse only` (not stamped as new A4)** | `milim.riv` poster (`/_blob/addaa4effaafea78fe4b3a07bbc383bb`) / Lucy v5 Zero WebP (`/_blob/d8f31bcadb5931e0f57b0f6a21876e73`, behind `Quiet` only if owner-approved) / `Off` |
| `st-redesign-a5-keystone-ygg` (**A5 Ygg**) | Rendered 3D Diamond Seal keystone (`160`, `96`, `56 px` transparent `2×` WebP + flat 2-tone SVG; `< 60 KB`): warm gold (`oklch(0.80 0.115 82)`) bevel, raised EB Garamond SemiBold `G`, dark umber recess. Strictly `docs/assets/marks/diamond-seal.svg` (**no extra inner square**). | The Observatory dome center (`90–160 px`, `Observatory.dc.html`) | `gaia-research` PR `#338` (`bbc1f0afabdb7d671f9527c35a854be4df099d26`); geometry from `docs/assets/marks/diamond-seal.svg`. | **`candidate` (Terra PASS; not stamped yet)** | Flat `docs/assets/marks/diamond-seal.svg` / CSS layered `.keystone` stand-in |
| `st-redesign-a5-keystone-arbor` (**A5 Arbor**) | Rendered 3D Diamond Seal keystone in Arbor metal (`160`, `96`, `56 px` transparent `2×` WebP + SVG; `< 60 KB`): green-teal (`oklch(0.745 0.15 148)`) bevel, slate recess, **no gold**, **no extra inner square**. | The Observatory dome center under `[data-world="arbor"]` | `gaia-research` PR `#338` (`bbc1f0afabdb7d671f9527c35a854be4df099d26`); geometry from `docs/assets/marks/diamond-seal.svg`. | **`candidate` (Terra PASS; not stamped yet)** | Flat `docs/assets/marks/diamond-seal.svg` / Arbor CSS `.keystone` stand-in |

---

## 3. Rive Requests (R1–R3)

Per `rive-claude-local.md` ([#2483](https://github.com/gaia-research/gaia-skill-tree/issues/2483)) and the **2026-11-26** founder ruling (`CAMPAIGN.md` L115–118, L140, L154), all Rive work is **Opus-only and on hold** until an Opus agent is assigned.

| id | role | surface | source | stamp state | fallback |
|---|---|---|---|---|---|
| **R1** (`lens-glyph.riv`) | Lens glyph stroke morph (`ygg_idle` ↔ `arbor_idle` via `isArbor` boolean, `600 ms` expo-out, 2 token-bound colour slots; `18`, `24`, `48 px` artboards). | Sticky header `.lens` (`Main.dc.html` L59–68) | `rive-claude-local.md` L28–55 ([#2483](https://github.com/gaia-research/gaia-skill-tree/issues/2483)); idle geometry matched to `.ln-ygg` / `.ln-arbor` in `Main.dc.html` | **`on hold` (Opus-only per 2026-11-26 founder ruling; not stamped)** | Static SVG lens glyphs (`.ln-ygg` / `.ln-arbor` in `Main.dc.html` L61, L65) |
| **R2** (`milim.riv` reuse) | Milim field-note idle (`idle` → `look_up` one-shot on aperture focus → `idle`, `96 px` tall; must pass `marketing-tasks/MILIM.md` face check; no added art). | The Observatory · Gaia Research aperture (`Observatory.dc.html` L148) | `gaia-research` `public/milim` (`rive-claude-local.md` L57–77, [#2483](https://github.com/gaia-research/gaia-skill-tree/issues/2483)) | **`on hold` (Opus-only per founder ruling; `look_up` glance state check pending; not stamped)** | Approved `milim.riv` poster (`/_blob/addaa4effaafea78fe4b3a07bbc383bb`) / `Off` |
| **R3** (`lucy.riv` reuse) | Lucy at rest (`zero_idle` only, seated, eyes closed, hair/ribbon breathing, no eye flare, never mirrored; `96 px` tall). | The Observatory · Gaia Skill Heaven aperture (`Observatory.dc.html` L149) | `gaia-research` `lucy` (`rive-claude-local.md` L79–100, [#2483](https://github.com/gaia-research/gaia-skill-tree/issues/2483); consumer copy `gaia-skill-heaven/packages/site/public/lucy-live` untouched) | **`on hold` (Opus-only per founder ruling; requires owner approval before starting; not stamped)** | Lucy v5 Zero delivery WebP (`/_blob/d8f31bcadb5931e0f57b0f6a21876e73`, behind `Quiet` only if approved; otherwise `Off`) |

---

## 4. Placeholder & Unrequested Graphics

- **Hell-Heaven stamp artwork (`Benchmarks.dc.html` L132–152, `Home.dc.html` L387–395, `Dossier.dc.html` L232):** Six square specimen SVGs (`Heaven-native`, `Heaven-safe`, `Hell-native`, `Hell-safe`, `Dual-safe`, `Ultra-ready`, plus dotted `64 px` Dossier slot) have **approved placement**, while the **artwork itself is a placeholder, not ratified, and not requested** (`design-docs-agy.md` L63, `Handoff.dc.html` L107, `image-assets-codex-sol.md` L264).
- **Prototype inner Diamond Seal square (`Main.dc.html` L38, `Observatory.dc.html` L65, L131):** The second nested inner diamond drawn in the prototype is a **prototype embellishment and is not requested** (`image-assets-codex-sol.md` L226, `handovers/2026-11-20-skill-tree-redesign/README.md` L62). Canonical geometry is `docs/assets/marks/diamond-seal.svg`.

---

## 5. Reused Approved Repository Art & Prototype Snapshot Blobs

Existing approved repository art (`docs/assets/`, `docs/badges/`) remains unchanged (`image-assets-codex-sol.md` L265). Prototype boards load resized/packed copies and snapshot JSONs via `/_blob/<id>` (`prototype/BLOBS.md`); prototype-only captures and fixtures never enter production `docs/`.

| id | role | surface | source | stamp state | fallback |
|---|---|---|---|---|---|
| `docs/assets/origin-wreath-gold.svg` (`/_blob/0d2eb07f0432c1cefb75dd02485bfb39`) | Gold Origin laurel wreath (`136.6%` centered via `atlas.css` L169–171) | Contributors, Dossier, Explorer3D, Heroes, Home, Leaderboard, Share, Skills | Approved repository SVG (`docs/assets/origin-wreath-gold.svg`) | **approved (reused repo art)** | Text Origin label (`Origin of <capability>`) |
| `docs/assets/world-tree/yggdrasil-backdrop-941.webp` & `480.webp` (`/_blob/6a2d8698de517f2560e94464141478fb`) | Yggdrasil hero raster backdrop & Observatory/Share tree visual | Home (`Scene.dc.html`), Observatory (`Observatory.dc.html`), Share (`Share.dc.html`) | Approved repository WebP (`docs/assets/world-tree/yggdrasil-backdrop-{941,480}.webp`) | **approved (reused repo art)** | Live `Scene` canvas / dark `--ground` gradient |
| `docs/assets/ascension-overdrive/aov4-astrolabe-substrate.webp` (`/_blob/344138fe2966bd3daea583bc3b98afa2`, `1920 px`) & `-mobile.webp` | Astrolabe substrate behind Hall of Heroes (`.hh-astro`) and live `#ascension` | Heroes (`Heroes.dc.html`), Home `#ascension` | Approved repository WebP (`docs/assets/ascension-overdrive/`) | **approved (reused repo art)** | Radial `.hh` gradients on `--ground` (or A2 once stamped) |
| `docs/assets/ascension-overdrive/aov4-c{1..6}-suite-*-{badge,card,hero}.webp` (`a683094e…`, `245265bc…`, `d762e0fb…`, `7ecf86e4…`, `067317f2…`, `670ae5fd…`) | Suite rank medallions (`1★`–`6★`; `a683094e…` also used at `opacity: .35` grayscale for `1★` badge cutover) | Contributors, Dossier, Heroes, Home, Skills, States | Approved repository WebPs (`docs/assets/ascension-overdrive/`, `BLOBS.md`) | **approved (reused repo art)** | `.rk` rank chip / `"1★ skills have no badge"` copy |
| `docs/assets/ascension-overdrive/aov4-d{4..6}-unique-*-{badge,card,hero}.webp` (`7601aada…`, `5a4f089a…`, `25a22d93…`) | Unique rank medallions (`4★`–`6★`) | Contributors, Dossier, Heroes, Home, Share (`5a4f089a…`), Skills | Approved repository WebPs (`docs/assets/ascension-overdrive/`, `BLOBS.md`) | **approved (reused repo art)** | `.rk[data-b="unique"]` rank chip |
| `docs/assets/ascension-overdrive/aov4-{rank-{1,2,3}-field,y-fork,apex-seal-*,unique-impossible-terminal}*` & `aov3-{haze-*,suite-plate-*}` & `haze.webp` | Locked Ascension Overdrive (`/#ascension`) stage art + live `/badges/` backdrop (`haze.webp`) | Home `#ascension` (`docs/index.html` L931–1180), `/badges/` (`docs/badges/index.html`) | Approved repository WebPs (`docs/assets/ascension-overdrive/`) | **approved (reused repo art)** | Desktop/phone capture in prototype (`ac2cc599…` / `4ef143c4…`) |
| `docs/assets/marks/diamond-seal.svg` (with `-favicon.svg`, `-preview.svg`) | Canonical Gaia Diamond Seal (`64`-unit diamond + EB Garamond `G`) | Header `.brand-seal`, favicon, OG/Share, Observatory SVG fallback | Approved repository SVG (`docs/assets/marks/diamond-seal.svg`) | **approved (reused repo art)** | Inline SVG (`site-nav.js` L43) |
| `docs/assets/mbtiongson1-avatar.jpg` (`/_blob/f3c4a78f650495709742b34c13ba9ba9`) | Founder portrait on About page | About (`About.dc.html`) | Approved repository JPG (`docs/assets/mbtiongson1-avatar.jpg`) | **approved (reused repo art)** | Monogram `.mono` / `.crest` fallback |
| `docs/badges/{powered-by-gaia,not-found,samples/*,_assets/*}.svg` | Static generic badge, validating state SVG, rank ladder samples, and per-skill `2★+` README badges | `/badges/` (`docs/badges/`), Share (`Share.dc.html` L194–200) | Generated/approved repository SVGs (`scripts/generateBadges.py`) | **approved (reused repo art)** | `"Badge preview unavailable offline"` (`Share.dc.html` L200) |
| `/_blob/ac2cc5993d8a4b999aefcac268fcfe49` & `/_blob/4ef143c437116175bb61ebf5456688ed` | **Prototype-only** desktop (`1440×9493`) and phone captures of live `/#ascension` | Home (`Home.dc.html` L472–474) | Screenshot of live `/` (`BLOBS.md` L21, L29) | **prototype-only (not production art)** | Live `#ascension` DOM (`docs/index.html`) |
| `/_blob/00f360793a1b19d3eefe8877075c5d3a` | **Prototype-only** capture of live `/?tree=1` (19 Nov 2026) | Brief (`Brief.dc.html` L126) | Screenshot of `/?tree=1` (`BLOBS.md` L7) | **prototype-only (not production art)** | Live `Explorer3D` |
| `/_blob/759fe54d3c8d6fc4b0f4b817c52cd7f9` & `/_blob/745d7120f4048829967270ed0745c143` | Packed 8-col `64 px` avatar sprite (`42` Origin holders, 17 Nov 2026) & `@safishamsi` `480 px` Share sample | Explorer3D, Leaderboard (`759fe54d…`); Share (`745d7120…`) | `avatars.githubusercontent.com/<handle>?s=96\|480` (`tools/holders.txt`, `BLOBS.md`) | **prototype-only snapshot (live avatars load from GitHub)** | `.mono` initial circle / `.crest` (`Atlas`/`Heroes`/`Contributors`) |
| `/_blob/ef18f7fbd43f0eaebfd86d10a774593a` | Departure Mono WOFF2 font | `atlas.css` L11–15 | Departure Mono, OFL (`docs/assets/fonts/` in production) | **approved (reused OFL font)** | System monospace stack (`ui-monospace, Menlo, monospace`) |
| `/_blob/{b5829cd5…,c5e5787b…,c71612db…,86f35239…,8b66798f…,42c70ced…}` | **Prototype-only** 17 Nov 2026 JSON snapshot fixtures (`fixtures_v2.py`, `export.cjs`+`augment.cjs`, `changelog_data.py`, `build-local-flow.py`, `hall_data.py`) | All prototype boards (`BLOBS.md` L10, L12–16) | Rebuilt from `docs/graph/*.json`, `docs/api/v1/*`, `docs/graph/arbor/`, `docs/badges/` | **prototype-only fixture (17 Nov 2026)** | Live Class S JSON endpoints in `docs/` |

---

## 6. Open Questions

1. **Phase I dev preview stamp & A1–A5 completion (`CAMPAIGN.md` L97–103, L156):** Per the 2026-11-26 ruling, founder acceptance of the Phase I dev preview stamps approved candidates (`candidate` → `approved` in `gaia-research` `content/assets/asset-ledger.json`). A1 (incl. `-hell` under `A1-COPY-CONTRAST.md`), A2, A5 (`gaia-research` PR `#338`), and A3 (`st-redesign-a3-observatory-floor`, `gaia-research` PR `#343` @ `7198243`; handoff PR `#2531` merged to `dev/november-2026-cosmetics` at `a282f24d8`) all hold **Terra PASS** as `candidate` assets, awaiting only founder Phase I dev preview acceptance (stamp vs. waive for optional A3).
2. **Hell-Heaven stamp artwork (`Benchmarks.dc.html` L132, `Handoff.dc.html` L107):** Six specimen slots are approved in placement, while the artwork remains an unratified placeholder with no open asset commission.
3. **R2 glance state (`milim.riv`, `rive-claude-local.md` L68):** Whether the approved `milim.riv` in `gaia-research` (`public/milim`) already contains `look_up` remains unverified (R2 is on hold under the Opus-only ruling; if `look_up` is absent, R2 cannot add new art without separate approval).
4. **R3 owner approval (`lucy.riv`, `rive-claude-local.md` L81, `Brief.dc.html` L198):** Explicit owner approval is still required before starting R3 (`zero_idle`), in addition to an Opus Rive agent becoming available.
5. **28 px navigation use of A5 keystone (`image-assets-codex-sol.md` L220–221, `design-docs-agy.md` L158):** Whether rendered 3D Diamond Seal **A5** stays scoped to The Observatory dome (`90–160 px`) or replaces the `26–28 px` SVG header seal later remains deferred.
6. **Blender canon (`#2463`) timeline & gold-canon review (`CAMPAIGN.md` L102, L120, `image-assets-codex-sol.md` L91–95):** Separate Pi `P1-MOTION` work (queued after `P1-WEB`, deadline before Phase II Meta lands) and founder gold-canon acceptance remain open.
