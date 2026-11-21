# Retrieval expansion provenance

The three expansion files are byte-for-byte copies of
`packages/core/bench/corpus/` in the Skill Heaven repository. Upstream commit
`75a7c0d1f3762391e48ecc5810140faa0bee5e07` credits Gemini 4 Argon for the
refresh: its diff adds terms for 53 skills, restamps five with unchanged texts,
drops seven, and leaves 342 rows unchanged. The raw data has 400 metadata-only
IDs and 2,835 phrases; the rejected list is empty and the cutoff is none.

The predecessor `59e21fa122efcfe0f3624e1a525b4e7eb96bdc41` contains mixed
credited authors. Individual legacy generation identities are unknown unless
explicitly sourced; the refresh credit is not attribution for every row.
