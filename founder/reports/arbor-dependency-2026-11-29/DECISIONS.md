# Decision log: Arbor dependency and installation

Founder choices are recorded here **verbatim** or from authoritative founder verdicts before any work acts on them (`CLAUDE.md` § Founder review packets). A card on the board approves only what that card states. Proposals and amended recommendations remain subject to separate contract review and are **not** prematurely activated.

States: **unresolved** (not yet asked) · **asked** (open on the board) · **approved** · **approved with changes** · **revisit / amended recommendation** · **rejected** · **blocked**.

| ID | Question | State | Founder ruling | Recorded | Status / Unlocks |
|---|---|---|---|---|---|
| Q1 | Dedicated Arbor operational graph and projection; Yggdrasil keeps identity, structure and support skills | **approved with changes** (retained) | A + note: extend existing website projection with per-skill dependencies UI | 2026-11-29T08:48:21Z; retained 2026-12-06 | Architecture approved; `T1`, rescoped `W1` still gated on schema & visual review |
| Q2 | Evidence tiers for requirement declarations; `declaresNone` upstream-only | **approved** | Accept `upstream-declared` and `curator-asserted` with explicit provenance labels; only cited upstream evidence may establish `declaresNone` | 2026-12-06 | Architecture approved; `T1` schema review required |
| Q3 | Executor authority (Tree for persistent; session executor location) | **approved with condition** | B + condition: Tree owns persistent installations; Heaven may operate a minimal, session-confined executor consuming Arbor-published installation plans, **only when user-authorized** | 2026-12-06 | Architecture approved; shared conformance tests + explicit scope boundaries required before `T3`/`H2` |
| Q4 | Persistence default, remembered consent, and cleanup | **approved** (`FD-Q4`, 2026-12-08) | Permit automatic preparation for a valid skill-specific *"Do not ask again"* grant; reuse existing passing dependencies as `borrowed` without re-prompting; session cleanup default with optional end-of-session retention prompt; `gaia.arbor-consent/v1` concurrency, ownership, consent, and cleanup design approved | 2026-12-06; ratified 2026-12-08 (`FD-Q4`) | `FD-Q4` approved; `T2`/`T3`/`H2` implementation remains bounded by dedicated PRs and shared conformance tests |
| Q5 | Shared dependency lifecycle (owned vs borrowed) | **approved** | Maintain dependency ownership records; never automatically upgrade, uninstall, or clean up borrowed dependencies Gaia does not own | 2026-12-06 | Architecture approved; gates `T3` & session cleanup |
| Q6 | Permissions: elevation, credentials, cost-bearing services | **approved** | Retain restrictive v1 boundaries: no unauthorized elevation, no unauthorized credential persistence, user-controlled credential supply, explicit acknowledgement for cost-bearing services (remembered consent never bypasses these) | 2026-12-06 | Architecture approved; enforced across `T3` & `H2` |
| Q7 | Supported environments first | **approved with expanded coverage** | Include **Claude Code + Pi + Agy** across **Linux + macOS + Windows**; do not exclude Windows from initial plan; use env-specific adapters and explicitly disclose unsupported combinations/limits | 2026-12-06 | Expanded qualification scope; support claims require per-combination verification |
| Q8 | Readiness threshold for `native` vs `essence-reduced` / `blocked` | **approved** | `native` requires passing dependency probes in the current execution environment; otherwise disclose `essence-reduced` or `blocked`; never silently substitute | 2026-12-06 | Architecture approved; gates `H1`/`H2` readiness reporting |
| Q9 | Sensor authority and Steward integration | **approved** (`FD-Q9`, 2026-12-08) | Preserve Class B calibration and existing Class A/B/C authority boundaries; approve amended four-tier Steward recommendation (Observation / Class B Calibration / Class B PR-bounded Remediation / Class C Governance) | 2026-12-06; ratified 2026-12-08 (`FD-Q9`) | `FD-Q9` approved; `POLICY.yaml` remains unchanged until a dedicated `S1` implementation PR |
| FD-B5-INFRA | Non-VM B5 sandbox provisioning on Unraid (`Tower` / `tower-box` / sibling containers) | **rejected** (2026-12-08) | Unraid sandbox provisioning is explicitly rejected; do not provision `Tower`, `tower-box`, or sibling containers; zero VM requirement retained; pivot candidate B5 qualification to Nova's sandbox (`gaia-research`) | 2026-12-08 | Unraid closed; `b5.status` remains `not-established` pending portable qualification |
| FD-OPS-R3 | Release credential (`RELEASE_PAT`) migration | **deferred** (2026-12-08) | Defer release credential migration; preserve existing OIDC PyPI publishing and current `sync-artifacts.yml` workflow posture | 2026-12-08 | Deferred; no workflow credential edits in this phase |
| FD-ARBOR-I | Coordinated Arbor I release gate (`Tree #2660`, `Heaven #307`, `Research #349`) | **hold retained** (2026-12-08) | Retain the coordinated release hold while transitioning Arbor into a dedicated continuing R&D campaign | 2026-12-08 | Held PRs stay OPEN & Draft; no premature ledger admittance or stamps |

---

## Entries

### Q1 — 2026-11-29T08:48:21Z; retained 2026-12-06

- **Choice:** `A`, "Dedicated Arbor operational graph" + note: *"The second projection in website already exists. We can just add onto it a small frontend UI that lists dependencies for Arbor per skill page."*
- **Outcome:** `approved-with-changes` (retained 2026-12-06).
- **Boundaries:** Arbor owns operational dependency intelligence; Yggdrasil retains existing identity, structural, and support-skill responsibilities. Approving Q1 does **not** ratify the draft `REPORT.md` §3 contract schema; `T1` still requires separate schema review and `W1` still requires founder frontend visual review.

### Q2 — 2026-12-06

- **Outcome:** `approved`
- **Ruling:** Accept both `upstream-declared` and `curator-asserted` dependency requirements with **explicit provenance labels**. Only cited upstream evidence may establish `declaresNone`. Curator inference must never be presented as an upstream declaration.

### Q3 — 2026-12-06

- **Outcome:** `approved` (`B`, with user-authorization condition)
- **Ruling:** Tree owns persistent dependency installations (`project` / `user` scopes). Heaven may operate a minimal, session-confined executor consuming Arbor-published installation plans. Execution is permitted **only when authorized by the user**. Both sides must maintain shared conformance tests and explicit scope boundaries.

### Q4 — 2026-12-06

- **Outcome:** `approved with amendments`
- **Ruling principles:**
  1. Automatic dependency preparation is permitted when the user has explicitly selected a skill-specific equivalent of *"Do not ask again"* — avoid repeated confirmation loops for a valid, applicable remembered authorization.
  2. If the dependency already exists on the host/environment and passes its readiness probe, reuse it as `borrowed` without requesting installation approval again.
  3. Authorization is strictly scoped to the specific `(skillId, scope)` and approved requirements/permissions envelope; remembered consent for one skill is **never** blanket authorization for unrelated skills.
  4. Material changes to dependency requirements, permissions, or installation scope invalidate prior remembered consent and require fresh reconsideration.
  5. Existing installations are `borrowed` unless Gaia installed and owns them (`Q5`).
  6. Session dependencies default to cleanup when the session ends; the agent may ask at session end whether the user wants an installed dependency retained (handing off to Tree's authorized persistent installation/retention workflow if accepted), and must **not** ask again at session end when an applicable preference has already been supplied.
  7. Remembered skill consent **never** bypasses `Q6` permission, elevation, credential, or cost-acknowledgement restrictions.

#### Q4 Consent Record, Revocation & Lifecycle Design — Approved (`FD-Q4`, 2026-12-08)

Approved by founder verdict `FD-Q4` (2026-12-08), including the concurrency, ownership (`owned` vs `borrowed`), consent, and cleanup corrections below. Implementation (`T2`/`T3`/`H2`) remains bounded by dedicated implementation PRs and shared conformance tests; no premature installer activation occurs in documentation updates.

1. **Consent Store Location & Format (`gaia.arbor-consent/v1`):** Stored outside canonical repo trees in user config (`$XDG_CONFIG_HOME/gaia/arbor-consent.json`, or Windows `%APPDATA%\gaia\arbor-consent.json`), shared read/write contract across Claude Code, Pi, and Agy via Tree's conformance fixture.
2. **Scoped Grant Schema (one entry per `(skillId, scope)`):**
   - `skillId` (canonical named skill ID, e.g., `safishamsi/graphify`)
   - `scope` (`"session"` | `"project"` | `"user"`, plus `projectRoot` when `scope == "project"`)
   - `requirementsDigest` (SHA-256 of canonicalized Arbor dependency & install-method plan steps)
   - `permissionsDigest` (SHA-256 of `{ elevation: "none", credentials: [...], costClasses: [...] }`)
   - `remember` (`true` for *"Do not ask again"*, `false` for one-shot)
   - `retentionPreference` (`"cleanup-on-exit"` | `"retain-via-tree"` | `null`)
   - `costAcknowledgedDigest` (required non-null when any dependency has `metered` or `paid` cost class; triggers fresh prompt whenever cost class escalates)
   - `grantedAt`, `lastUsedAt`, `harness` (`"claude-code"` | `"pi"` | `"agy"`)
3. **Evaluation Order at Summon:**
   - First run non-mutating **readiness probes**. Any dependency already present and passing its probe resolves as `ownership: "borrowed"`, requires **no install prompt** (unless `Q6` cost/credential disclosure is unacknowledged for hosted use), and is never upgraded/uninstalled by Gaia.
   - Next check `(skillId, scope)` consent record: auto-prepare only when `remember == true` **and** live `requirementsDigest`, `permissionsDigest`, and `costAcknowledgedDigest` match byte-for-byte **and** no `Q6` rule requires live confirmation (e.g. missing user-supplied credential or newly added cost-bearing service).
   - Any mismatch triggers fresh consideration with explicit diff summary.
4. **Revocation:** Deterministic CLI (`gaia skills consent revoke <skillId> [--scope session|project|user]`, `--all`) and runtime command/slash surface + direct record deletion. Revocation takes effect on the next summon/run, records a revocation entry in session receipts, and leaves `borrowed` host dependencies untouched while marking Gaia-`owned` persistent installs removable only via explicit `uninstall`.
5. **Session Teardown & Retention Handoff:** Session-owned installs live inside session-confined roots (venv/prefix) with ownership ledger entries and clean up automatically at session end by default. Only when `retentionPreference == null` and at least one `owned` dependency was prepared may the agent ask once at session end whether to retain via Tree (`gaia install --apply` persistent workflow) or accept default cleanup; if the user picks either *"always clean up session deps"* or *"retain via Tree for this skill/scope"*, store `retentionPreference` and skip future end-of-session questions.

### Q5 — 2026-12-06

- **Outcome:** `approved`
- **Ruling:** Maintain explicit dependency ownership records (`owned` vs `borrowed`). Never automatically upgrade, uninstall, or clean up dependencies Gaia does not own; borrowed pre-existing dependencies remain untouched.

### Q6 — 2026-12-06

- **Outcome:** `approved`
- **Ruling:** Retain restrictive v1 authorization boundaries: no unauthorized elevated operations; no unauthorized credential persistence; credentials must be supplied via approved user-controlled mechanisms; explicit user acknowledgement required for cost-bearing services. Remembered skill consent (`Q4`) never bypasses these restrictions.

### Q7 — 2026-12-06

- **Outcome:** `approved with expanded coverage`
- **Ruling:** Initial implementation and qualification coverage must include:
  - **Runtimes:** **Claude Code**, **Pi**, **Agy**
  - **Operating Systems:** **Linux**, **macOS**, **Windows** (do not exclude Windows from the initial plan)
- **Rules:** Use environment-specific adapters where necessary (e.g., POSIX symlink/venv/prefix paths vs Windows `Scripts\`, `.cmd`/`.exe` resolution, `%APPDATA%` paths). An environment combination is claimed supported **only** to the extent its implementation has been verified; unsupported `(runtime, OS)` combinations, caveats, and remaining qualification work must be explicitly disclosed in receipts and docs.

### Q8 — 2026-12-06

- **Outcome:** `approved`
- **Ruling:** `native` readiness requires successful dependency probes in the current execution environment. Otherwise, disclose `essence-reduced` or `blocked` accurately. Never silently substitute a reduced execution path.

### Q9 — 2026-12-06; Approved 2026-12-08 (`FD-Q9`)

- **Outcome:** `approved` (`FD-Q9`, 2026-12-08) — preserves Class B calibration and the amended four-tier authority boundaries below.
- **Rejected prior proposal:** The initial `REPORT.md` §7 blanket restriction limiting all new Steward sensors strictly to advisory or Class A behavior is **not** accepted, because **Class B agents can calibrate** under existing Gaia governance.
- **Verified Existing Authority Boundaries (`founder/steward/POLICY.yaml`, `founder/steward/README.md`, `GOVERNANCE.md`, `src/gaia_cli/steward/calibrationroute.py`, `docs/architecture/ecosystem-intelligence.md`):**
  - **Class A (deterministic self-healing mirrors & issue closure):** Registered code executors (`src/gaia_cli/steward/mirrors.py`: `bundled_schema_mirror_drift`, `agent_skill_mirror_drift`; `issue_closure_ready`), zero model judgment, proof-backed (`--check`), strictly scoped `allowedWrites`.
  - **Class B (policy-bounded dispatch, calibration & objective technical challenge closure):**
    - `POLICY.yaml` explicitly routes **executable calibration** (`trust_calibration_drift` → `gaia dev calibrate <skill_id> <target_level> --no-build` under `calibrationroute.py` preflight & diff-proof gates; founder ruling `F1`, `#2283`) and bounded maintenance (`upstream_drift`, `evidence_link_drift`, `generated_projection_drift`, `benchmark_source_drift`, `cli_contract_drift`, `schema_contract_drift`, `dependency_pin_drift`, etc.) as `authority: B`.
    - `GOVERNANCE.md` § Challenge Process (`L83`) & `docs/architecture/ecosystem-intelligence.md` (`L11`) grant Class B authority to close objectively reproducible **technical** challenges with independent proof and linked public receipts — while **forbidding** Class B from inventing canonical evidence assertions, changing Trust Magnitude formulas/grades/stars without preflight proof, transferring Origin, or changing policy.
  - **Class C (governance & canonical adjudication):** Schema contracts, Origin/ranking disputes, evaluative superiority, `trust_evidence_gap`, `trust_stamp_stale`, `generic_mapping`, `credential_leak`, and policy threshold changes (`GOVERNANCE.md:84`, `POLICY.yaml`).
  - **Core invariant (`founder/steward/README.md`):** Authority is a ceiling — runtimes may downgrade A → B → C on ambiguity, never auto-upgrade; no Steward sensor widens `POLICY.yaml` `allowedWrites` or triggers host dependency installs.
- **Four-Tier Classification Approved (`FD-Q9`, 2026-12-08):**
  1. **Observation (advisory / read-only):** Operational probe/installability sweeps, stale requirement/instruction-drift detection, and undeclared-credential flagging emit structured observations (`unknown` / `essence-reduced` / `blocked`) without repository or host mutations.
  2. **Calibration (Class B — preserves existing model):** Refreshing Arbor operational metadata projections (`docs/graph/arbor/operational/` via canonical build verbs), calibrating probe/installability expectations against verified upstream facts, and closing objectively reproducible technical installability/probe challenges with independent receipts remain eligible **Class B** calibration work under bounded proof checks — without changing Yggdrasil trust/rank/Origin or executing host installs.
  3. **Remediation (Class B PR-bounded, gated per `POLICY.yaml`):** Verified upstream link repairs (`upstream_drift` pattern, e.g., `mattpocock/prototype` → `SKILL.md`) or bounded declaration PRs require standard PR independent review and CI before merge; never direct auto-writes or host package installs.
  4. **Governance (Class C):** Contract schema changes (`T1`), executor authority expansion (`T3`/`H2`), elevated-permission exceptions, and `POLICY.yaml` authority changes remain **Class C** founder/maintainer decisions.
  5. **Bounded activation:** `founder/steward/POLICY.yaml` remains unchanged by this decision log; integration requires a dedicated reviewable PR (`S1`) referencing these four tiers.

---

### 2026-12-08 Continuation & Infrastructure Verdicts (`FD-B5-INFRA`, `FD-OPS-R3`, `FD-ARBOR-I`)

- **`FD-B5-INFRA` (`rejected`, 2026-12-08):** Unraid sandbox provisioning is explicitly rejected. Do not provision `Tower`, `tower-box`, or Unraid sibling containers, and do not introduce a VM requirement. Portable, non-destructive B5 qualification moves to `gaia-research` candidate execution environments (starting with Nova's OpenAI Dots sandbox as an unqualified candidate; `b5.status` remains `not-established` until independent review of complete qualification evidence).
- **`FD-OPS-R3` (`deferred`, 2026-12-08):** Release credential (`RELEASE_PAT`) migration is deferred.
- **`FD-ARBOR-I` (`hold retained`, 2026-12-08):** Retain the coordinated release hold on `gaia-research/gaia-skill-tree#2660`, `gaia-research/gaia-skill-heaven#307`, and `gaia-research/gaia-research#349` while transitioning Arbor into a dedicated continuing R&D campaign. Nova and research agents may generate new experimental evidence under the request/result contracts in `gaia-research`, without ratifying held Arbor claims, admitting gated ledger records, or issuing unapproved stamps.
