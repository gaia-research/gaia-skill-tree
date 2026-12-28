// Writes fixtures/canon.json from the Tree's own published files at the revision
// Skill Heaven's identity pins were taken at. Needed only to move that revision.
//
//   npx vite-node scripts/canon-from-tree.ts <arbor-identity.json>

import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { canonFromPublished, pinsFromArborIdentity } from "../src/index.js";

const file = process.argv[2];
if (!file) throw new Error("usage: canon-from-tree.ts <arbor-identity.json>");
const pins = pinsFromArborIdentity(JSON.parse(readFileSync(file, "utf8")));
const published = (path: string): unknown =>
  JSON.parse(execFileSync("git", ["show", `${pins.revision}:${path}`], { encoding: "utf8", maxBuffer: 1 << 28 }));
const canon = canonFromPublished(published("docs/graph/gaia.json"), published("docs/graph/named/index.json"), pins.revision);
writeFileSync(new URL("../fixtures/canon.json", import.meta.url), `${JSON.stringify({ canon, pins })}\n`);
console.log(`${canon.generics.length} capabilities, ${canon.named.length} named skills at ${pins.revision}`);
