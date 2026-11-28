# Terra review — R3 run 1

Command: `pi --model openai-codex/gpt-6.1-terra --thinking high --no-session -p <contract below>`, capped at 10 minutes, 2026-11-27. An earlier uncapped attempt hung on the provider and was killed by the Lead without output.

## Output

TERRA VERDICT: PASS

**SHA-256s checked** — all match the R3 receipt:

- `lucy-zero.riv`: `ae101fd4781c35bc6878e83bf02ff28e16349ec7068a52e014ea50e624953d5b`
- `lucy-zero-96@2x-poster.webp`: `da2b023066b3ff98544a9edb67c57fa00c6be2124a490b7d323c0e775213530c`
- `lucy-zero-384-zero_idle.webm`: `c33f24f56b7d78b74af55707db0340d61d5ff898770c24e7dcf458bd2170da41`
- v5 Zero fallback: `89e88e3c0a694b21bd567963682184c1f8f2aadebd133c08855f8a87f9350871`

1. **Non-blocking — reuse:** All 10 master WebP assets occur byte-for-byte in the `.riv`. The master and rig inspection trees match after normalizing IDs, line numbers, and child order. I did not independently decompile the `.riv` to compare its entire scene structure.
2. **Non-blocking — machine and naming:** The `.riv` runtime reports one artboard, one machine, one animation, zero inputs, and active state `zero-idle`. Master inspection shows entry to that 24-second looping animation, with no trigger. The disclosed `zero_idle` versus `zero-idle` spelling difference is acceptable for reuse; consumers must use the actual name.
3. **Non-blocking — character and eyes:** The poster and eight frames sampled across the WebM match the v5 Zero delivery in pose, costume and katana orientation. Eyes appear closed; no eye flare is visible. The master has no separate eye or eye-flare asset.
4. **Non-blocking — reflection:** The sampled renders retain the v5 orientation. The master has no negative static scales; its 216 scale keyframes are positive and linearly interpolated.
5. **Non-blocking — delivery:** The poster is 133 × 192 WebP, suitable for 96 px tall at 2× and as the reduced-motion static. The 24-second WebM is 867,935 bytes, below 2 MB. No PNG is in the deliverables folder.
6. **Non-blocking — authorization:** The recorded founder go at `fe5fa35e7` explicitly permits reuse of the existing master with closed eyes, no eye flare and no new art.

## Review contract

```text
You are Terra, the independent verifier for Rive deliverable R3 (Lucy at rest), issue #2483. Read-only review: do not edit, commit, push, or run any `rive push`/`rive pull`/`rive login` command.
Read the contract section "R3 · Lucy at rest" in founder/handovers/2026-11-20-skill-tree-redesign/rive-claude-local.md, plus the founder go (reuse only, the existing Lucy master, zero_idle, eyes closed, no eye flare, no new art), and the receipt founder/handovers/2026-11-20-skill-tree-redesign/deliverables/rive/RECEIPT.md (R3 section).
Evidence in founder/handovers/2026-11-20-skill-tree-redesign/deliverables/rive/ plus ~/lucy/rig/project-zero/build/lucy-zero.riv (kept outside git; check its SHA-256 against the receipt): lucy-zero-96@2x-poster.webp, lucy-zero-384-zero_idle.webm. A read-only download of the account master is at /tmp/rive-m/lucyzero (scene.rml + assets; `~/.rive/bin/rive inspect /tmp/rive-m/lucyzero --summary` works). The rig that built the .riv is ~/lucy/rig/project-zero. The v5 Zero delivery art is ~/lucy/authority/v5/delivery/lucy-zero.webp (other v5 character-sheet material may be under ~/lucy/authority/v5/).
Check independently: (1) the .riv is reuse of the master with no new art (compare embedded image bytes with the master assets; compare the scene); (2) machine is the zero idle only, no trigger/inputs; (3) matches the character sheet's Zero state (compare poster / WebM frames, extracted with ffmpeg into /tmp, against the v5 Zero delivery WebP); (4) eyes closed; (5) no eye flare; (6) the reflection is never mirrored (no negative scale; the image is not flipped vs v5); (7) 96 px poster WebP, reduced-motion static exists, WebM under 2 MB, no PNG in the folder; (8) SHA-256s match the receipt. Note the naming disclosure (master animation `zero-idle` in state machine `Lucy` vs contract `zero_idle`) and judge it.
Output: a verdict line "TERRA VERDICT: PASS" or "TERRA VERDICT: FAIL", the SHA-256s you checked, and a numbered list of findings (each blocking or non-blocking) with evidence. Be concise.
Only your final message is captured: it must contain the complete findings list and the verdict. Work fast: you have at most 10 minutes.
```
