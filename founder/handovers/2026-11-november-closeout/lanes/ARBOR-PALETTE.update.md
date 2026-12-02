# Arbor palette fork — Heaven / Hell / Ultra, not green (2026-11-27)

**Authority.** Founder, 2026-11-27 evening (`CAMPAIGN.md` §Founder rulings, verbatim): "Arbor was initially green. Have blender and atlas lanes use a different approach: arbor uses heaven and hell colors (and ultra) instead using /impeccable. This means hell is correct--standard (green) is wrong. These are design tokens only probably, but please check canonical reference prismatic colors for heaven in gaia-skill-heaven and then mention to our leads."

Applies to lanes P1-WEB update 4 (`nov-atlas`) and P1-MOTION (`nov-blender`). Use the `impeccable` skill (`.agents/skills/impeccable/SKILL.md`) for the change.

## What changes
- Arbor's **standard (green) world palette is retired.** Arbor's default state is **Heaven**; **Hell** (the existing Hell variant: correct as is) and **Ultra** are its other states. The prototype's `atlas.css` already carries the prism hues and `[data-weather="heaven"|"hell"|"ultra"]`; what goes is the green Arbor ground/accent in `[data-world="arbor"]`.
- Yggdrasil is unchanged. Gaia shell constants (rank ladder, evidence metals, Origin, Honor Red, challenge) are unchanged and keep their meaning in both worlds; Arbor still shows no stars or rank colour.
- Probably tokens only. If a component hard-codes green, fix the component to use the token.

## Canonical reference (read by the Lead from `gaia-research/gaia-skill-heaven@39b6489`, `packages/site/DESIGN.md` §The world and `packages/site/src/styles/system.css`)
```
ground    #1b1a1c void · #211f21 panel · #272426 card   (washed charcoal, never pure black)
ink       #eeebe6 bone · #9a9691 dim · (#67635f faint: hairlines only, fails 4.5:1 as text)
hairline  rgba(238,235,230,.11) · strong rgba(238,235,230,.2)
prism     #a58ae0 violet  primary, interactive
          #6f96d8 blue    structure
          #5fc2d6 cyan    highlight, hover
          #71ccae mint    measured, safe
          #e094c8 rose    spectrum band only (never a UI accent)
          #d478b0 magenta edge
surface   heaven #6f96d8 · ultra #d9b25c · hell: see conflict below
hell page #efece7 paper · #171618 ink · rgba(23,22,24,.16) line  (the document inverted)
```
Band rules (DESIGN.md): **Heaven** = the full prismatic spectrum on deep ground, as split light (rules, rings, borders), never a gradient fill or gradient body text. **Hell** = the inverted spectrum on paper (rust, umber, olive, amber/teal); it reads warm because inversion makes it so; **no UI red is applied by hand**. **Ultra** = Heaven lit with a gold highlight (`#d9b25c`) plus a red edge (`#c81e1e`), not flat gold.

**Conflict to flag, not resolve:** for the Hell surface hue, `DESIGN.md` lists `#e094c8` (rose) while `system.css` (the stylesheet the site imports) sets `--sh-hell: #c89a3f` (amber, comment "warm amber, never red"). Use `system.css`'s amber for UI hue and the inverted-spectrum rule for the band; record the choice in your decision ledger. The older `styles/tokens.css` (`--sh-prism-1…6`, `#7c5cff`…) is superseded; DESIGN.md calls it a collision.

## Gaia repo rules still bind
No hex in `docs/**/*.{js,css}`: add these as named tokens in `docs/css/tokens.css` (or the production atlas token file) and reference them. Blender materials use the same values as linear-colour equivalents, recorded in the contract.
