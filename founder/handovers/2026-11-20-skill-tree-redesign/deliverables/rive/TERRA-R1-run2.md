# Terra review — R1 run 2

Command: `pi --model openai-codex/gpt-6.1-terra --thinking high --no-session -p <contract below>`, capped at 10 minutes, 2026-11-27. An earlier uncapped attempt hung on the provider and was killed by the Lead without output.

## Output

TERRA VERDICT: FAIL

1. **Blocking — required state names are absent from the published runtime.** The inspected source has the four named animations and the expected Boolean-driven transitions, but the delivered `.riv` runtime reports all four animation names as empty on **each** artboard; state-change names are also empty. `strings` finds none of the four requested names. Thus the named machine contract is not verified in the deliverable. Run 1’s typed-verification finding is **partially resolved**, but the published-name discrepancy is a new blocker.

2. **Non-blocking — artboards and machine behavior.** Run 1’s missing-artboards finding is resolved: the runtime enumerates `lens-glyph-18`, `-24`, and `-48`. Source inspection shows `lens`, Boolean `isArbor`, and the expected conditional transitions on all three. Runtime toggles produced Ygg → Arbor → Ygg on all three, although their state names were blank.

3. **Non-blocking — motion and construction.** Source inspection shows 36 frames at 60 fps in both directions, with monotone cubic-bezier `(0.16, 1, 0.3, 1)` interpolation. The keyed endpoint coordinates therefore do not overshoot their endpoint values. The glyphs use strokes only; both stroke colours have view-model bindings. Runtime tests independently changed the two slots to red and green on all artboards. Neutral black defaults are present; no accent colour is baked in. Sampled WebM frames showed no obvious overshoot.

4. **Non-blocking — visual acceptance.** The 18 px monochrome proof is legible. Independent runtime-versus-prototype 50%-coverage mask comparison at 48 px found maximum edge distances of **0.125 px for Ygg** and **0 px for Arbor**, within 0.5 px. The six posters were viewed.

5. **Non-blocking — packaging and integrity.** Both WebMs are 384 × 384, 60 fps, 0.75 s, and under 2 MB: **50,090** and **64,813 bytes**. Posters are WebP; the deliverable folder contains no PNG. All 11 SHA-256s below match the receipt.

**SHA-256s checked**

```text
6a44e222569c993632fb77c5af7073c6a314fa0d4c86ac4c5d26bb0425ff53ef  lens-glyph-publish-6a44e222.riv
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
You are Terra, the independent verifier for Rive deliverable R1 (lens glyph morph), issue #2483. This is run 2; run 1 FAILED on (1) 18/24 artboards missing from the .riv and (2) machine types/bindings not verifiable from strings (see TERRA-R1-run1.md in the same folder). Read-only review: do not edit, commit or push anything.
Read the contract section "R1 · Lens glyph morph" in founder/handovers/2026-11-20-skill-tree-redesign/rive-claude-local.md, the prototype glyphs in founder/handovers/2026-11-20-skill-tree-redesign/prototype/project/Main.dc.html (.ln-ygg, .ln-arbor), and the receipt founder/handovers/2026-11-20-skill-tree-redesign/deliverables/rive/RECEIPT.md (R1 section).
Evidence: lens-glyph.riv is kept outside git at ~/Documents/gaia-rive-builds/lens-glyph-publish-6a44e222.riv (withdrawn from git for Rive splash branding; judge only its content); in founder/handovers/2026-11-20-skill-tree-redesign/deliverables/rive/: six idle posters (*_idle@2x.webp), two WebM recordings, lens-glyph-overlay-48@8x.webp, lens-glyph-18-mono-1x-nearest8x.webp. Recompute the SHA-256 of each and compare with the receipt. View the images (and extract WebM frames with ffmpeg into /tmp if useful).
Check each acceptance item independently: (1) legible in monochrome at 18 px; (2) endpoints never overshoot; (3) both idles overlay the prototype SVGs within 0.5 px at 48 px; plus the machine spec (states ygg_idle, arbor_idle, to_arbor, to_ygg; Boolean isArbor), 600 ms expo-out, strokes only, two colour slots and no baked colour, 18/24/48 sizes, WebM under 2 MB each, posters WebP, no PNG in the deliverable folder. New in run 2: lens-glyph.riv was rebuilt with `rive --publish=local` from a read-only pull of the cloud file at /tmp/rive-m/lens (scene.rml). For typed verification run `~/.rive/bin/rive inspect /tmp/rive-m/lens --json` (and `--summary`) to check machine states, transitions, conditions, view-model bindings, keyframe interpolation and colours on all three artboards; confirm the .riv names match (strings, or the runtime). A runtime harness exists at /tmp/rive-r1/rt (render.html using @rive-app/canvas-advanced, served by `python3 server.py` on 127.0.0.1:8791, output PNGs to out/); use it only if you have a browser. Confirm whether run 1's two blocking findings are resolved.
Output: a verdict line "TERRA VERDICT: PASS" or "TERRA VERDICT: FAIL", the SHA-256s you checked, and a numbered list of findings (each blocking or non-blocking) with evidence. Be concise.
Only your final message is captured: it must contain the complete findings list and the verdict. Work fast: you have at most 10 minutes.
```
