# Dependency-data coverage census and gap ledger (read-only recon)
Repo: <repos>/gaia-skill-tree @ cdc9c32a. Date 2026-11-29. Nothing edited. Fetched upstream bytes saved in `recon/up/`; link checks in `recon/linkcheck.txt`, `recon/links.tsv`.
Provenance caveat: GitHub API was blocked in this sandbox, so no upstream commit SHAs. "Ref" below = branch HEAD at fetch time via raw.githubusercontent.com (branch `main`, or `v8` for graphify). sha256 prefixes are of the exact bytes fetched.

## Step 1 - Denominators (all VERIFIED by command)
| Measure | Value | Command |
|---|---|---|
| Named skills | 483 | `find registry/named -name '*.md' \| wc -l` |
| Generic nodes | 318 (basic 159, fusion 159) | `ls registry/nodes/{basic,fusion}/*.json \| wc -l` |
| Suites (frontmatter `suiteComponents`) | 25 | python frontmatter scan |
| Suite component entries | 262 | same |
| `installable:` | true 15, false 30, missing 438 (only 45 carry the key) | same |
| `links.github` present | 456 (27 have none) | same |
| ...ending SKILL.md | 393 | |
| ...other file | 63: 51 repo-root/tree URLs, 8 non-SKILL .md (README etc.), 1 .py (graphify), 3 blob-on-directory (mattpocock) | |
| Body placeholder "Add installation instructions here." | 186 files (38%) | `grep -l ... \| wc -l` |
| Body install-ish mentions | npx 91, API key 9, _API_KEY 7, requires..cli/python/node 5, pip install 3, docker 1, npm install 1, uvx 1; union 108 | regex over body. Caveat: "npx " is mostly `npx skills add`-style install-of-the-skill, not a runtime dependency; union overstates real dependency declarations. Not hand-classified. |
| Structured dependency field in frontmatter | NONE. Distinct keys (count): id/name/contributor/origin/genericSkillRef/status/level/description/updatedAt/trustMagnitude/overallTrustGrade/timeline/trustMagnitudeInputHash 483; createdAt 475; links 456; title 437; evidence 422; verification 387; suiteRef 292; apexGateStatus 250; tags 172; catalogRef 132; installable 45; suiteComponents 25; upstream 17; role 8; provisionalUntil 2; attribution 2; provisional 1 | key census |
| Installability observations | `docs/graph/installability/index.json`: observations [] ; 483 subjects, all `state: unknown, reason: not-observed` (100%). `registry/installability/` holds only README + schema contracts (observation/projection). | json load |
| Link liveness (raw fetch of 405 blob URLs) | 386 HTTP 200, 19 HTTP 404 (3 of the 19 are blob-on-directory URLs, where raw 404 is not proof of a dead page) | curl, 24 parallel |

Bottom line: typed dependency coverage is 0/483. The only machine-readable "needs" signal is the unobserved installability index (all unknown).

## Step 2 - Representative audit
Classes: DU = declared upstream, DR = declared in registry only, INF = inferred (marked), UNK = unknown.
| id | links.github (registry) | installable | registry body declares | upstream declares (read) |
|---|---|---|---|---|
| safishamsi/graphify | Graphify-Labs/graphify/blob/v8/graphify/__init__.py (WRONG FILE: 1.4 KB lazy-import shim) | missing | prose only, no deps | skill.md (sha256 bbddbc07..., 50.9 KB) is the real skill body, shipped in the pip package, not a repo SKILL.md (root SKILL.md 404). DU: Python >=3.11.5,<3.15 (pyproject requires-python); executable `graphify` CLI from PyPI `graphifyy` (`uv tool install graphifyy` / pipx / pip); `graphify install` registers the skill; many pinned tree-sitter packages; uv recommended. skill.md DU: needs no API key; optional GEMINI_API_KEY/GOOGLE_API_KEY (+ `graphifyy[gemini]`) for semantic extraction; host Agent/subagent tool for semantic extraction (harness feature). Optional: whisper, neo4j/falkordb, Obsidian. |
| trailhq/graft | trailhq/Graft/blob/main/.claude/skills/graft/SKILL.md : 404 (DEAD) | missing | body = placeholder; description is a repo-instruction snippet, not a skill description | Repo renamed "Trail-code (previously graft)"; README+package.json (sha 84f2a24a..., d055911c...) say CLI `trail`, npm `@trailhq/trail-code` (latest 0.30.5) and `@nanonets/graft` (npm latest 0.30.1, old name). DU: Node >=22.3 (20.16 works); `npm install -g @trailhq/trail-code && trail init`; no API key needed for the core map; optional GRAFT_PROVIDER/GRAFT_API_KEY/GRAFT_MODEL/GRAFT_BASE_URL for LLM-written `trail build --deep`; `gh` optional (reads PR reviews); anonymous telemetry ping (DO_NOT_TRACK=1 disables). No SKILL.md found at the three paths I tried; the entrypoint is a CLI that wires hooks/MCP, so this is CLI-managed. Current SKILL.md location UNKNOWN. |
| firecrawl/firecrawl-skills (suite, 5 components) | firecrawl/firecrawl (repo root, not SKILL.md) | missing | DR: description carries `npx -y firecrawl-cli@latest init --all --browser` | not fetched as a unit; CLI-managed install (the onboarding skill confirms the same command installs CLI + skills). |
| firecrawl-build-scrape | firecrawl/skills/.../build/firecrawl-build-scrape/SKILL.md : 200 (sha d8cf8df8...) | missing | placeholder | DU frontmatter `inputs`: FIRECRAWL_API_KEY required, FIRECRAWL_API_URL optional (self-host). Hosted service = paid/credit-bearing (INF: from "hosted" + plan wording). |
| firecrawl-build-search | ...build-search/SKILL.md : 200 (3a59f9b9...) | missing | placeholder | DU same `inputs` block. |
| firecrawl-build-interact | ...build-interact/SKILL.md : 200 (cb282256...) | missing | placeholder | DU same `inputs` block. |
| firecrawl-build-onboarding | ...200 (49858ccd...) | missing | placeholder | DU: FIRECRAWL_API_KEY; CLI `npx -y firecrawl-cli@latest init --all --browser`; browser auth flow; `stripe projects upgrade firecrawl` charges the human's card (human decision). |
| firecrawl-build | ...200 (6c52fd79...) | missing | placeholder | DU: FIRECRAWL_API_KEY or FIRECRAWL_API_URL; says use `firecrawl/cli` for in-session use. |
| firecrawl-research-index | .../skills/core/firecrawl-research-index/SKILL.md : 200 (abf7ff6d...) | missing | placeholder | DU: reached only via `firecrawl_research_*` MCP tools or `firecrawl research` CLI. NO `inputs`/credential block in frontmatter; whether the CLI needs a key is UNK. |
| anthropic/pptx | anthropics/skills/.../pptx/SKILL.md : 200 (598c981d...) | missing | DRIFT: body says it uses `markitdown` | DU: pptxgenjs (node), `python scripts/*.py`, LibreOffice via `scripts/office/soffice.py`; "preinstalled" in Anthropic sandbox, with `npm install pptxgenjs` as the fallback; react-icons/sharp for icons. Registry `markitdown` claim not found in upstream SKILL.md. Python package needs of the scripts: UNK (scripts not read). |
| anthropic/skill-creator | anthropics/skills/.../skill-creator/SKILL.md : 200 (dcd4803e...) | missing | body = generic overview | DU: Python scripts; `claude` CLI (`claude -p`) for description optimization (Claude Code only); frontmatter has no compatibility field. |
| anthropics/brand-guidelines | .../brand-guidelines/SKILL.md : 200 (1120b376...) | missing | placeholder | DU: Poppins and Lora fonts preferred, falls back to Arial/Georgia. |
| anthropics/canvas-design | .../canvas-design/SKILL.md : 200 (a1f28807...) | missing | placeholder | DU: reads `./canvas-fonts` dir (bundled upstream); outputs png/pdf. Tooling to render: UNK. |
| anthropics/creating-financial-models | anthropics/claude-cookbooks/.../SKILL.md : 200 (c6fd5ad7...) | missing | placeholder | DU: references `dcf_model.py`, `sensitivity_analysis.py`; Python deps UNK. |
| mbtiongson1/graphify-triage | gaia-research/gaia-skill-tree/blob/main/.agents/skills/graphify-triage/SKILL.md (local repo copy) | missing | body says it needs graphify | DU (local file): `graphify` on PATH; `gh` authenticated; `uv run` of triage.py. Shares the graphify CLI with safishamsi/graphify. |

Shared-CLI pairs: (a) all 6 firecrawl skills share FIRECRAWL_API_KEY and the firecrawl CLI/service; build-scrape, build-search and build-interact repeat the identical `inputs` block. (b) graphify and graphify-triage share the `graphify` CLI (Python).
Observed facts: the Firecrawl upstream SKILL.md files already carry a typed `inputs:` list (name/description/required) in frontmatter, so a typed source of truth exists upstream for at least this vendor. The registry stores none of it.

## Step 3 - Ledger (priority = risk x reach). "DATA" = noncontroversial correction; "DECISION" = needs schema/governance ruling.
| # | Skill / scope | Gap type | Evidence | Conf. | Remediation | Class |
|---|---|---|---|---|---|---|
| 1 | All 483 | missing typed data (no dependency field at all; 0/483) | frontmatter key census | verified | Needs a schema decision (field shape, who may assert, observed-vs-declared-vs-inferred provenance); then an observation pipeline. | DECISION |
| 2 | All 483 | installability unobserved | docs/graph/installability/index.json (483 unknown/not-observed) | verified | Run the observer; "unknown" must stay unknown. | DECISION/infra |
| 3 | 186 skills | placeholder body "Add installation instructions here." | grep count | verified | Do not backfill by guess. Fill only from upstream-declared text, or leave unknown. | DECISION |
| 4 | trailhq/graft | wrong/dead link + upstream rename (404; Graft -> Trail-code, `trail`, @trailhq/trail-code) | linkcheck; upstream README/package.json | verified (404, rename); current SKILL.md path unknown | Re-point links.github once the live entrypoint is identified; rename is a naming question. Do not guess a path. | DATA (link) + DECISION (rename/identity) |
| 5 | safishamsi/graphify | wrong link (`__init__.py`) + CLI-managed skill (skill ships inside the PyPI package, no repo SKILL.md) | raw fetches above | verified | A link to `graphify/skill.md` on v8 returns 200 and is the real body. Whether that or the repo root is the right "installable surface" is a policy question; Graphify-Labs vs safishamsi owner also differs from evidence URLs. | DATA for link candidate; DECISION for CLI-managed model |
| 6 | 19 links returning 404 (garrytan x2, gooseworks, huggingface, langgenius, leonxlnx, majiayu000, mattpocock x7 incl. 3 dir blobs, mbtiongson1 x2, trailhq, yonatangross) | wrong/dead link | recon/linkcheck.txt | verified as raw 404 on 2026-11-29 (3 dir blobs: not proof); cause (move vs delete) unknown | Per-skill re-resolution against upstream tree; for mattpocock 5 suspect a repo restructure (INF). Established as DATA fix only where the new path is confirmed. mbtiongson1 x2 are in-house: check this repo's `.agents/skills` (gaia-integrity, gaia-wiki-sync). | DATA |
| 7 | 63 links to non-SKILL targets (51 roots, 8 README/.md, 1 .py, 3 dir) | wrong-ish link | census | verified count; each needs a look | Part may be intentional (suites with `suiteComponents` need no own link per CLAUDE.md). Triage, not bulk edit. | DATA/DECISION mix |
| 8 | Firecrawl x6 + suite | undeclared credential (registry) / cost-bearing service | upstream frontmatter `inputs` FIRECRAWL_API_KEY; paid plans | verified (key), inferred (cost) | Registry has nothing; no field to put it in. Upstream issue not needed (upstream declares it). | DECISION (schema) |
| 9 | firecrawl-research-index | credential unknown | no inputs block | verified absent; need UNK | Observe; do not assert none. | upstream/observe |
| 10 | firecrawl-skills (suite) + graphify + graft | CLI-managed skill | description/README install commands | verified | Model "installed by a CLI that also installs the skill" explicitly. | DECISION |
| 11 | anthropic/pptx | registry-body drift (`markitdown` not in upstream SKILL.md; upstream uses pptxgenjs/soffice) | pptx.md vs fetched | verified for SKILL.md text; script contents unread | Body is registry prose; correcting it to upstream text is a data fix but body policy (hand-edit vs CLI) applies. | DATA (via CLI) |
| 12 | graphify, graft (+ graphify-triage) | undeclared runtime / executable (Python 3.11.5-3.14; Node >=22.3; `gh`; harness subagent tool) | upstream README/pyproject | verified upstream; absent in registry | Schema decision first. | DECISION |
| 13 | skill-creator | harness feature (`claude -p`) | upstream text | verified | Same field decision. | DECISION |
| 14 | creating-financial-models, canvas-design, pptx scripts | Python/fonts deps unknown (scripts unread) | | unknown | Observe. | observe |

Noncontroversial data corrections (individually verifiable, no schema change): ledger rows 4 (link only, once target found), 5 (candidate link), 6 for entries where the replacement path is confirmed, 11. Everything about adding dependency fields, CLI-managed modeling, cost flags, and credential flags needs a founder/schema ruling.
Not verified here: upstream commit SHAs (API blocked), contents of upstream `scripts/`, the other ~465 skills, whether `github.com` blob pages (vs raw) resolve for the 3 directory blobs.
