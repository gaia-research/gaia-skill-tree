## Status

findings

## Findings

- **warning** — `registry/schema/skillTree.schema.json:65`: The new pattern also accepts `"Manavarya09/design-extract\n"` because `$` can match before a final newline. The same issue occurs in the patterns at lines 96 and 238 and in both mirrored schema copies. This admits an uppercase ID other than the frozen ID. Use a strict end-of-input assertion and add a newline-suffix rejection test.

## Verification Limits

- The requested test selection passed: **128 passed**. Pytest cache and bytecode writes were disabled for the read-only review.
- Both schemas are valid Draft-07, and their three copies are byte-identical. The named-skill exception uses `const` and admits exactly the frozen ID.
- A scoped search of `src/`, `scripts/`, and `docs/js/` found no direct reads of `properties.id.pattern`. This was a static search, not runtime verification of every consumer.
