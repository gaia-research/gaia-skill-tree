# HOLD-086 — Origin eligibility replay

Compared the checked-in `dev/november-2026-meta` named index at `8a257fdff`
with the projections from `gaia dev docs` under the new rule. The founder’s
03:22 confirmation controls: the phone card marked B, but its note explicitly
excluded 1★ records. The confirmed rule excludes both Awakened records and
any record below published 2★, including live records clamped by grade.

- **244 → 186 occupied buckets; 309 → 220 holder rows.** Fifty-eight buckets
  became vacant; no remaining holder was replaced or added. The previous 14
  Awakened-only buckets account for 38 losses; the other 44 buckets lost 51
  named holders published at 1★.
- **483 → 483 named-skill records.** No skill IDs, classifications, published
  levels, grades, TM or Apex gate results changed. All 354 ledger rows remain,
  including the founder-retained 1★ rows; only three row-level Origin flags
  changed there. The named index, Trust Ledger, Leaderboard API and skills-list
  API agree. About's count of bucketed Origin skills changes from 271 to 220.
  The graph drops Origin-derived display taxonomy from the 44 vacated named
  buckets; the other 14 already had no named Origin overlay.
- **Frozen canonical files touched: 0/24.** The frozen 1★ record in
  `code-explain` loses only the derived aggregate Origin field, like any
  other 1★ record; its locked rank, grade, TM, and source bytes are unchanged.
- This lists buckets and counts, not redacted holder identities.

| Generic bucket | Named 1★ holders before | Awakened holders before | Holders after |
|---|---:|---:|---:|
| `agent-memory-learning` | 2 | 0 | 0 |
| `agentic-workflow-design` | 1 | 0 | 0 |
| `api-call` | 1 | 0 | 0 |
| `bioinformatic-sequence-analysis` | 0 | 1 | 0 |
| `cheminformatics-analysis` | 1 | 0 | 0 |
| `clinical-data-retrieval` | 0 | 4 | 0 |
| `code-explain` | 1 | 0 | 0 |
| `computational-biology-workflows` | 0 | 3 | 0 |
| `computational-science-platform` | 0 | 1 | 0 |
| `crm-data-cleanup` | 1 | 0 | 0 |
| `data-analysis` | 1 | 0 | 0 |
| `edge-optimization` | 1 | 0 | 0 |
| `event-attendance-metrics` | 2 | 0 | 0 |
| `event-attendee-management` | 1 | 0 | 0 |
| `event-support-triage` | 1 | 0 | 0 |
| `event-ticket-transfer` | 1 | 0 | 0 |
| `evidence-attestation` | 1 | 0 | 0 |
| `fine-tune` | 1 | 0 | 0 |
| `generative-media` | 1 | 0 | 0 |
| `genomic-data-retrieval` | 0 | 9 | 0 |
| `grant-application-processing` | 1 | 0 | 0 |
| `graph-neural-network-modeling` | 1 | 0 | 0 |
| `humanize-prose` | 1 | 0 | 0 |
| `literature-review` | 1 | 0 | 0 |
| `map-animation` | 1 | 0 | 0 |
| `mcp-server-creation` | 0 | 1 | 0 |
| `molecular-databases` | 0 | 2 | 0 |
| `molecular-machine-learning` | 1 | 0 | 0 |
| `molecular-visualization` | 0 | 1 | 0 |
| `multimodal-reasoning` | 1 | 0 | 0 |
| `neural-training-orchestration` | 1 | 0 | 0 |
| `object-detection` | 1 | 0 | 0 |
| `parallel-execution` | 1 | 0 | 0 |
| `pathway-ontology-retrieval` | 0 | 3 | 0 |
| `probabilistic-programming` | 1 | 0 | 0 |
| `product-design-review` | 1 | 0 | 0 |
| `protein-structure-analysis` | 0 | 2 | 0 |
| `proteomic-data-retrieval` | 0 | 4 | 0 |
| `quantum-circuit-programming` | 1 | 0 | 0 |
| `rag-pipeline` | 1 | 0 | 0 |
| `registry-curation` | 6 | 0 | 0 |
| `reinforcement-learning-training` | 1 | 0 | 0 |
| `release-automation` | 1 | 0 | 0 |
| `requirements-analysis` | 1 | 0 | 0 |
| `scientific-literature-retrieval` | 0 | 5 | 0 |
| `sentiment-analysis` | 0 | 1 | 0 |
| `single-cell-analysis` | 1 | 0 | 0 |
| `single-cell-omics-modeling` | 1 | 0 | 0 |
| `supabase` | 1 | 0 | 0 |
| `supply-chain-optimization` | 1 | 0 | 0 |
| `token-observability` | 1 | 0 | 0 |
| `transactional-email-resend` | 1 | 0 | 0 |
| `transformer-model-engineering` | 1 | 0 | 0 |
| `video-interactivity` | 1 | 0 | 0 |
| `video-preview` | 1 | 0 | 0 |
| `video-saas` | 1 | 0 | 0 |
| `wiki-search` | 1 | 0 | 0 |
| `x-twitter-automation` | 0 | 1 | 0 |
