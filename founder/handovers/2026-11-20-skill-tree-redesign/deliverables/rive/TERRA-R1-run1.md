# Terra verification — R1, run 1 (2026-11-27)

Command: `pi --model openai-codex/gpt-6.1-terra --thinking high -p "<review contract>"` (contract text below the output). Exit 0.

## Output

TERRA VERDICT: FAIL

1. **Blocking — required artboards missing.** The contract requires 18, 24 and 48 px artboards. The receipt discloses that the delivered `.riv` contains only `lens-glyph-48`; its string table is consistent with that. Scaled posters do not satisfy the artboard requirement.

2. **Blocking — runtime behavior not independently verified.** The `.riv` string table contains the four requested state names, `isArbor`, `colorYgg` and `colorArbor`, but strings alone do not establish their types, bindings or transitions. I could not independently verify the 600 ms expo-out keys, stroke-only construction, or runtime colour binding. The receipt reports both colour slots default to black; it also claims they are runtime-bound. Whether that satisfies “no baked colour” requires inspection of the bindings, not just the string table.

3. **Non-blocking — monochrome legibility.** The supplied 18 px 1× monochrome enlargement shows two distinguishable, recognizable glyphs. The six 2× posters are WebP at the expected 36, 48 and 96 px dimensions.

4. **Non-blocking — overshoot evidence is incomplete.** Sampled frames from both WebMs show no obvious overshoot. That is not proof that endpoints *never* overshoot; the receipt’s monotone-easing construction claim was not independently verified in the `.riv`.

5. **Non-blocking — overlay evidence supports, but does not independently prove, tolerance.** The supplied 48 px overlay appears aligned with the prototype glyphs. The receipt reports maximum error of 0.125 px for Ygg and zero for Arbor; I did not independently reproduce those measurements.

6. **Non-blocking — packaging and hashes.** Both WebMs are 0.75 s, 60 fps, and under 2 MB: 50,090 and 64,813 bytes. Posters are WebP; there are no PNG files in the deliverable folder. All 11 evidence hashes below match the receipt.

**SHA-256s checked**

```text
8c041a7d6618c74d3242901a33f791161a876e388f1c58f59b99dfc518bfca12  lens-glyph.riv
497d70a63c6cc8139035ed70eccef84143e55c023f98feacf798b2ec02dc0a81  lens-glyph-18-ygg_idle@2x.webp
87d85c00bc83ab506a7453f1fdd1fafcd09ce28ff6c8f0271f0cd1606aa6c0a6  lens-glyph-18-arbor_idle@2x.webp
9dd7b2bec6e01962f519b0a7341fe56659ead5d4525f0f54f087eb7ed688ad52  lens-glyph-24-ygg_idle@2x.webp
5136d67c4f617aa507d6707d73d63a897868858c1a4ecf3c2478c4e2d5261922  lens-glyph-24-arbor_idle@2x.webp
cf0dcfb3cf94b2aaff65844c4c3fcb3e830c232e9435fd9fa53be393f8f56eeb  lens-glyph-48-ygg_idle@2x.webp
a95a2faa0d816334935fd10451ac8904ef23f9d2fa3651732f509c9b280c8ea6  lens-glyph-48-arbor_idle@2x.webp
375cd275eb7c47e129969beeee6eda2fa3c25aef63a1f4d32d59c109e91bb3a2  lens-glyph-48@8x-to_arbor.webm
51713ecb6b1e3a8d2021483c11de5ff50cb7119c8f16eb1278cdd3a444d31d1c  lens-glyph-48@8x-to_ygg.webm
20371b166a354f8a1ea1f4ce8ad56ebbd5dd7326ddac6db139d20c5db6435bff  lens-glyph-overlay-48@8x.webp
6266b5be30d075e77496d48b560eb6cf507c1b99a1aeec4addc4e1378c2522b3  lens-glyph-18-mono-1x-nearest8x.webp
```

## Review contract

```text
You are Terra, the independent verifier for Rive deliverable R1 (lens glyph morph), issue #2483. Read-only review: do not edit, commit or push anything.
Read the contract section "R1 · Lens glyph morph" in founder/handovers/2026-11-20-skill-tree-redesign/rive-claude-local.md, the prototype glyphs in founder/handovers/2026-11-20-skill-tree-redesign/prototype/project/Main.dc.html (.ln-ygg, .ln-arbor), and the receipt founder/handovers/2026-11-20-skill-tree-redesign/deliverables/rive/RECEIPT.md (R1 section).
Evidence files are in founder/handovers/2026-11-20-skill-tree-redesign/deliverables/rive/: lens-glyph.riv, six idle posters (*_idle@2x.webp), two WebM recordings, lens-glyph-overlay-48@8x.webp, lens-glyph-18-mono-1x-nearest8x.webp. Recompute the SHA-256 of each and compare with the receipt. View the images (and extract WebM frames with ffmpeg into /tmp if useful).
Check each acceptance item independently: (1) legible in monochrome at 18 px; (2) endpoints never overshoot; (3) both idles overlay the prototype SVGs within 0.5 px at 48 px; plus the machine spec (states ygg_idle, arbor_idle, to_arbor, to_ygg; Boolean isArbor), 600 ms expo-out, strokes only, two colour slots and no baked colour, 18/24/48 sizes, WebM under 2 MB each, posters WebP, no PNG in the deliverable folder. Judge the disclosed gap (24 and 18 artboards missing from the .riv export) on whether it fails the contract.
Output: a verdict line "TERRA VERDICT: PASS" or "TERRA VERDICT: FAIL", the SHA-256s you checked, and a numbered list of findings (each blocking or non-blocking) with evidence. Be concise.
```
