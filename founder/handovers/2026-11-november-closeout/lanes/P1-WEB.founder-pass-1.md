# P1-WEB — founder review, pass 1 (2026-11-27 ~22:25 PST, on the interim preview of `design/nov26-atlas` @ `0758cf680`, phone)

Founder, verbatim:

> Sending you parts. Leaderboard missing names when scrolled horizontally. Ascension overdrive still has the artifacts. share plaque is the old one. Copy buttons missing. Badges page is still the old one. codex page is still the old one. 3D dag still the old one. Possibly a full rebuild is needed unless we really missed these.
>
> More nits: dragging should not stop on the page if I drag the 3d tree downwards.
>
> Nav hamburger not opening.
>
> About page has numbering issues.
>
> Colors are not consistent with rank in about page. Stars are not showing--it should NOT be shown as a number "4 of 6" AT ALL.
>
> Ill have another pass later so get ready with more nits.

Screenshots (9, phone): `~/gaia-archive/november-closeout-2026-11/founder-review/2026-11-27-pass1/` (outside git). In order: Evidence/leaderboard chart (names missing on horizontal scroll); Home Ascension Overdrive with the "locked · live section, unchanged" banner circled; Hall share modal (old plaque); Home "Prompt your agent" block with "copy" scrawled (no copy button); Badges "Seal Bench" (old page); Codex (old page, gradient button); 3D DAG explorer (old); Home with the hamburger and the "Destinations" panel circled (menu does not open properly, panel overlaps the hero); About contributor list ("Unique · rank 4 of 6" circled: wrong colour for rank, must show stars, never "N of 6").

## Lead triage
| # | Item | Cause | Owner |
|---|---|---|---|
| 1 | Leaderboard chart: names vanish on horizontal scroll | port defect | nov-atlas |
| 2 | Ascension Overdrive: wrapper banner/artifacts still visible | port kept the old wrapper; the board's Overdrive composition is not in | nov-atlas |
| 3 | Share plaque old | in progress at the time (`atlas-share.js`, uncommitted then) | nov-atlas |
| 4 | Copy buttons missing (agent prompt and other code blocks) | port defect | nov-atlas |
| 5 | Badges page old | not ported yet; it has no board of its own, so it must adopt the shell and system | nov-atlas (badges are human-gated: visual change only, no data or asset change; flag it in the PR) |
| 6 | Codex / methodology pages old | not ported yet; no board of their own | nov-atlas |
| 7 | 3D DAG explorer old | `Explorer3D` / `Explorer3DHero` boards not ported yet | nov-atlas |
| 8 | Dragging the 3D tree downward stops page scroll | touch handling captures vertical drags | nov-atlas |
| 9 | Hamburger does not open (panel overlaps the hero) | port defect | nov-atlas |
| 10 | About numbering issues | port defect | nov-atlas |
| 11 | About: rank colour inconsistent; shows "rank N of 6" | must use rank colours and star glyphs (Yggdrasil), never "N of 6" anywhere | nov-atlas, site-wide grep |

**Rule this pass adds:** every public page adopts the stamped system, including pages without a board of their own (badges, codex, methodology, legacy routes). No page may keep the old styling.
