import { writeFileSync } from "node:fs";
import { fixtureOf, FIXTURES, scenarios } from "./fixtures.js";

for (const s of scenarios()) {
  writeFileSync(new URL(`${s.id}.json`, FIXTURES), `${JSON.stringify(fixtureOf(s), null, s.id === "F2-large" ? 0 : 2)}\n`);
  console.log(s.id, "-", s.covers);
}
