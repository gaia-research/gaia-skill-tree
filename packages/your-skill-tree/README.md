# Your Skill Tree (Living Tree contract v0)

Turns the Agent Skills a person has, and what one session does with them, into a
personal graph with a live overlay. Nothing uses it yet: it is the shared contract the
[Living Tree](https://github.com/gaia-research/gaia-research/tree/main/docs/plans/living-desktop)
will be built on ([#2046](https://github.com/gaia-research/gaia-skill-tree/issues/2046)).
Field names may change until gate G1.

```ts
const graph = buildGraph(inventory, canon, pins);                     // what you have
const { nodes, edges } = viewOf(graph, "mine");                       // or "gaia"
const overlay = buildOverlay(graph, observations, host, canon, pins); // what happened to it
const change = diffGraphs(before, after);                             // what a refresh changed
```

It is pure TypeScript with no dependencies, no Node and no I/O, and it reads the
registry's published files only. It never writes to the registry or to `skill-trees/`.

## Rules it keeps

- A skill is verified only by its bytes or its published route, at the canon's own revision.
  A name or shared words give a suggestion, never a place in the canon.
- Edges come from the canon. None is inferred.
- Only an observed read counts as a read. What a host cannot see becomes a notice.
- The same inputs give the same bytes, whatever order the skills were found in.
- Names, addresses and paths are untrusted. They come out plain and short; a painter
  must still escape them. `rawName` and `source.locator` are never for painting.

## Where v0 differs from the proposal

The proposal is `docs/plans/living-desktop/CONTRACT.md` in gaia-research.

| Change | Why |
|---|---|
| Pins carry `skillSha256`, not `contentSha256` | `contentSha256` hashes the Tree's own record of a skill (`registry/named/…md`), so it can never equal an installed `SKILL.md`. The Tree's identity file (`docs/graph/arbor/identity.json`) carries `skillFileSha256` for that. Without it, only routes verify. |
| An address shared by several published skills verifies none of them | 47 pinned skills share one bare repository address. |
| `buildOverlay` also takes the canon and the pins | A visitor cannot be called canon without them. |
| `possiblyInstalled` on a visitor | The session listing has names but no hashes. Without this, a summon of a listed skill would read "not installed". |
| `unclassified-canon` and `limit-reached` diagnostics, `events-dropped` notice | A published skill without a capability, and every cut, is said out loud. |
| A skill from a catalog at another revision is unresolved, not external | It may well be canon; it cannot be checked. |
| Weaker observations join a stronger one of the same skill | A preview knows less than the summon that follows it. |

## Fixtures

`fixtures/` holds one JSON file per case: F1–F14 and F2-large from the proposal, plus F15
(equal bytes, a changed file, a suite) and F16 (a listed skill that was never read). They
use the real canon at the revision in `canon.json`; every skill hash in them is invented.

Each file has the same session as two different hosts would report it.
`tests/adapters/` reads both, and the overlays must be byte-identical. That shows the
contract is portable. It does not show that any host can draw it.

```bash
npm install
npm run lint
npm test
npm run fixtures   # rewrite the fixtures after changing scripts/scenarios.ts or the core
```

Expected values in the files are recorded from the core. What each case must show is
asserted by hand in `tests/fixtures.test.ts`.
