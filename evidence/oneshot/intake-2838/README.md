# One-shot run oneshot-dea61bd292b6: L4 rulings and decisions

Intakes #2838 to #2845. Grant: issue #2838, comment 8183865220.

## Founder rulings, 2026-12-29

The founder approved all 15 cards of the second L4 review page at 2026-12-29T11:12:10Z. No card carried a note or a change. Their words:

> approved everything. Locked, this is how I like L4 decisions for oneshot. Go use the canonical /gaia-full-pipeline oneshot end to end, no need to wait for me

When told that the CLI expects the dashed flag, the founder wrote at 2026-12-29T11:22:39Z:

> gaia full pipeline oneshot. You DONT NEED the phrase from me.

| Card | Ruling | Prerequisites as approved |
|---|---|---|
| `character-animation` | approve | none |
| `beat-synchronization` | approve | none |
| `modeling-3d` | approve | none |
| `realtime-3d-scenes` | approve | none |
| `scroll-animation` | approve | none |
| `music-video` | approve | `beat-synchronization`, `video-composition` |
| `anime-music-video` | approve | `character-animation`, `music-video`, `video-captions` |
| `character-story-video` | approve | `character-animation`, `video-composition` |
| `image-to-procedural-3d` | approve | `modeling-3d`, `code-generation`, `reference-guided-visual-iteration` |
| `video-to-3d` | approve | `modeling-3d`, `code-execution`, `reference-guided-visual-iteration` |
| `playable-3d-game` | approve | `realtime-3d-scenes`, `code-generation`, `evaluate-output` |
| `animated-3d-film` | approve | `modeling-3d`, `timeline-animation`, `creative-direction`, `evaluate-output` |
| `mathematical-animation` | approve | `code-execution`, `timeline-animation` |
| `video-composition` | approve | `video-scaffolding`, `timeline-animation`, `video-preview`, `video-rendering` |
| Connect the two scroll generics | approve | `scroll-world`: `scroll-animation`; `scroll-driven-web-design`: `scroll-animation`, `design-generation` |

## Exception

The `music-video` card also moved `heygen-com/music-to-video` out of `video-composition`. That record is frozen through its suite and the CLI refused the change, so it stays where it is. `music-video` lands as the approved generic and prerequisite, with no named implementation yet. Unfreezing is a separate founder decision.

## Candidate decisions

Sibling mappings and deferrals were made by the run lead under the grant, after an independent reviewer checked them. They are delegated decisions, not founder rulings.

| Candidate | Decision | Generic | Rationale |
|---|---|---|---|
| `adithya-s-k/manimce-best-practices` | MAP | `mathematical-animation` | Founder approved this mapping on the round-2 L4 page, 2026-12-29T11:12:10Z. |
| `cloudai-x/threejs-fundamentals` | NEW_GENERIC | `realtime-3d-scenes` | Founder approved this mapping on the round-2 L4 page, 2026-12-29T11:12:10Z. |
| `egsecda/vocaloid-style-mv` | NEW_FUSION | `anime-music-video` | Founder approved this mapping on the round-2 L4 page, 2026-12-29T11:12:10Z. |
| `greensock/gsap-scrolltrigger` | NEW_GENERIC | `scroll-animation` | Founder approved this mapping on the round-2 L4 page, 2026-12-29T11:12:10Z. |
| `img2threejs/img2threejs` | NEW_FUSION | `image-to-procedural-3d` | Founder approved this mapping on the round-2 L4 page, 2026-12-29T11:12:10Z. |
| `majidmanzarpour/threejs-3d-generator` | DEFER |  | It generates meshes through a paid external service. No existing generic fits, and no new one was put to the founder at L4. Disclosed as omitted on the suite capstone; revisit with a topology ruling. |
| `majidmanzarpour/threejs-aaa-graphics-builder` | DEFER |  | It spans lighting, materials and post-processing. No existing generic fits, and no new one was put to the founder at L4. Disclosed as omitted on the suite capstone; revisit with a topology ruling. |
| `majidmanzarpour/threejs-aaa-vfx-builder` | DEFER |  | It covers real-time visual effects. No existing generic fits, and no new one was put to the founder at L4. Disclosed as omitted on the suite capstone; revisit with a topology ruling. |
| `majidmanzarpour/threejs-audio-generator` | MAP | `generative-media` | Mapped by the run lead under grant #2838; an independent reviewer found no structural fault. It generates audio media. Needs an ElevenLabs API key, disclosed on the record. |
| `majidmanzarpour/threejs-debug-profiler` | MAP | `systematic-debugging` | Mapped by the run lead under grant #2838; an independent reviewer found no structural fault. Its method is reproduce, find root cause, fix and re-measure; the Three.js setting does not change the capability. |
| `majidmanzarpour/threejs-game-director` | SUITE | `playable-3d-game` | Founder approved this mapping on the round-2 L4 page, 2026-12-29T11:12:10Z. Capstone of a suite that lists 6 of 9 siblings. |
| `majidmanzarpour/threejs-game-ui-designer` | MAP | `design-generation` | Mapped by the run lead under grant #2838; an independent reviewer found no structural fault. It designs interfaces; the game setting narrows the use, not the capability. |
| `majidmanzarpour/threejs-gameplay-systems` | MAP | `playable-3d-game` | Mapped by the run lead under grant #2838; an independent reviewer found no structural fault. It builds the playable loop itself, the same capability as the suite capstone. |
| `majidmanzarpour/threejs-image-generator` | MAP | `image-generate` | Mapped by the run lead under grant #2838; an independent reviewer found no structural fault. It generates and edits 2D images. Needs a Gemini API key, disclosed on the record. |
| `majidmanzarpour/threejs-qa-release` | MAP | `e2e-testing` | Mapped by the run lead under grant #2838; an independent reviewer found no structural fault. It drives a real browser through play and release checks. |
| `remi-kailli/procedural-blender-animation` | SUITE | `animated-3d-film` | Founder approved this mapping on the round-2 L4 page, 2026-12-29T11:12:10Z. Capstone of a suite that lists 6 of 12 siblings. |
| `remi-kailli/three-d-body-animation` | MAP | `character-animation` | Mapped by the run lead under grant #2838; an independent reviewer found no structural fault. Performed motion only; it does not design the character. |
| `remi-kailli/three-d-character-modeling` | MAP | `modeling-3d` | Mapped by the run lead under grant #2838; an independent reviewer found no structural fault. The output is a mesh; animating it is separate. |
| `remi-kailli/three-d-face-modeling` | MAP | `modeling-3d` | Mapped by the run lead under grant #2838; an independent reviewer found no structural fault. The output is a mesh; animating it is separate. |
| `remi-kailli/three-d-finishing` | DEFER |  | It covers compositing, sound and delivery. No existing generic fits, and no new one was put to the founder at L4. Disclosed as omitted on the suite capstone; revisit with a topology ruling. |
| `remi-kailli/three-d-hands-contacts` | DEFER |  | It covers hand posing and contact. No existing generic fits, and no new one was put to the founder at L4. Disclosed as omitted on the suite capstone; revisit with a topology ruling. |
| `remi-kailli/three-d-lookdev` | DEFER |  | It covers materials and look development. No existing generic fits, and no new one was put to the founder at L4. Disclosed as omitted on the suite capstone; revisit with a topology ruling. |
| `remi-kailli/three-d-mise-en-scene` | DEFER |  | It covers set dressing and lighting composition. No existing generic fits, and no new one was put to the founder at L4. Disclosed as omitted on the suite capstone; revisit with a topology ruling. |
| `remi-kailli/three-d-modeling` | MAP | `modeling-3d` | Mapped by the run lead under grant #2838; an independent reviewer found no structural fault. |
| `remi-kailli/three-d-motion-principles` | DEFER |  | It is a principles reference shared by its siblings. No existing generic fits, and no new one was put to the founder at L4. Disclosed as omitted on the suite capstone; revisit with a topology ruling. |
| `remi-kailli/three-d-quality-review` | MAP | `evaluate-output` | Mapped by the run lead under grant #2838; an independent reviewer found no structural fault. It judges finished work against set criteria. |
| `remi-kailli/three-d-rigging` | DEFER |  | It covers rigging. No existing generic fits, and no new one was put to the founder at L4. Disclosed as omitted on the suite capstone; revisit with a topology ruling. |
| `remi-kailli/three-d-staging` | MAP | `creative-direction` | Mapped by the run lead under grant #2838; an independent reviewer found no structural fault. It settles intent, story beats, storyboard and cameras before production. |
| `tielixir/blender-anything` | NEW_FUSION | `video-to-3d` | Founder approved this mapping on the round-2 L4 page, 2026-12-29T11:12:10Z. |

## Source snapshot

Read 2026-12-29. Commits and contributors come from full git history; stars from the GitHub API.

| Repository | Commit | Commits | Human contributors | Stars |
|---|---|---|---|---|
| [img2threejs/img2threejs](https://github.com/img2threejs/img2threejs) | `1f038f8865c7dfc16f14488f3317e8f058dd6c46` | 312 (plus 1 bot commit) | 3 | 24175 |
| [EGSECDA/vocaloid-style-mv-pipeline](https://github.com/EGSECDA/vocaloid-style-mv-pipeline) | `1b13be4d16691efec540ef6aee25ed8a0ca5c317` | 5 | 2 | 373 |
| [TiElixir/blender-anything](https://github.com/TiElixir/blender-anything) | `04adc9f1490c1af231711d3dea0bd6f707900f00` | 23 | 5 | 2770 |
| [CloudAI-X/threejs-skills](https://github.com/CloudAI-X/threejs-skills) | `9dd1234d3a3bbc23be6d0d46bce63c2962b940c6` | 49 | 1 | 5828 |
| [majidmanzarpour/threejs-game-skills](https://github.com/majidmanzarpour/threejs-game-skills) | `def2d5b2525bde4cfc1a4f4be33049f7a09c60c9` | 16 | 1 | 4088 |
| [remi-kailli/blender-procedural-animation-skill](https://github.com/remi-kailli/blender-procedural-animation-skill) | `66dc2e977c1fe51909d8094ee3bf30cf3f02d93e` | 26 | 2 | 290 |
| [adithya-s-k/manim_skill](https://github.com/adithya-s-k/manim_skill) | `cef045011722d285692e3381d12d4d637da56e18` | 23 | 1 | 1481 |
| [greensock/gsap-skills](https://github.com/greensock/gsap-skills) | `aed9cfd3277740755f6bfc1155c7aa645403b760` | 24 | 4 | 20635 |

## Evidence audit

An independent reviewer checked all 40 evidence rows against full git history before calibration: pass, with small fixes, all applied. Limits to know:

- Link checks were made against git at the pinned commits. HTTP checks to github.com were blocked in the run environment.
- Star rows measure the whole repository, not use of one skill.
- `tielixir/blender-anything` reaches Grade A with 5 contributors. Three of them have one commit each, and the repository is 13 days old. With 3 contributors it would be Grade B.
- `remi-kailli` skills and code are MIT. The characters, brand and media in that repository are not licensed for reuse, and none are copied here.
- `fahniazz/cartoon-3d-short` and `fahniazz/minecraft-story` rise from 3★ to 4★. This is an effect of the approved move, not new evidence: they now share Origin of `character-story-video`, which lifts the Origin cap that held them at 3★, and they already computed to Grade A (105.8). Their source is not one of the eight listed in the grant, so the founder was asked separately. On 2026-12-29T12:35:01Z the founder chose "Yes, raise both to 4★" on the question "Raise the two fahniazz story skills from 3★ to 4★ in this run?".
