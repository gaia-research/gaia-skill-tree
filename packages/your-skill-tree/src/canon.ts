// The Tree's published files, cut down to what the graph needs.

import { byText } from "./hash.js";
import type { CanonBranch, CanonNamed, CanonSnapshot, IdentityPins } from "./types.js";

type Rec = Record<string, unknown>;

/** `graph` is docs/graph/gaia.json and `named` is docs/graph/named/index.json, both at `revision`. */
export function canonFromPublished(graph: unknown, named: unknown, revision: string): CanonSnapshot {
  const buckets = Object.values(rec(rec(named).buckets)).flatMap((b) => list(b));
  return {
    revision,
    generics: list(rec(graph).skills)
      .map((g) => ({
        id: text(g.id),
        name: text(g.name),
        ...(typeof g.description === "string" ? { description: g.description } : {}),
        type: g.type === "fusion" ? ("fusion" as const) : ("basic" as const),
        prerequisites: strings(g.prerequisites),
      }))
      .sort((a, b) => byText(a.id, b.id)),
    named: [...buckets, ...list(rec(named).awaitingClassification)]
      .map((n): CanonNamed => {
        const parts = strings(n.suiteComponents);
        return {
          id: text(n.id),
          name: text(n.name),
          genericRef: typeof n.genericSkillRef === "string" ? n.genericSkillRef : null,
          level: text(n.level),
          branch: (["standard", "suite", "unique"] as CanonBranch[]).find((b) => b === n.branch) ?? "standard",
          ...(parts.length > 0 ? { suiteComponents: parts } : {}),
        };
      })
      .sort((a, b) => byText(a.id, b.id)),
  };
}

/**
 * Pins from the Tree's published identity file (`docs/graph/arbor/identity.json`,
 * `gaia.arbor-identity/v1`), or from Skill Heaven's copy of it
 * (`skill-heaven.arbor-identity-context/v1`).
 *
 * `skillFileSha256` is the hash of the skill's own SKILL.md, so an installed copy can
 * match it. `contentSha256` is the hash of the Tree's record of the skill and never can,
 * so it is not read. An older file without `skillFileSha256` gives the route only.
 */
export function pinsFromArborIdentity(identity: unknown): IdentityPins {
  const file = rec(identity);
  const revision =
    file.schema === "gaia.arbor-identity/v1"
      ? file.sourceRevision
      : file.schema === "skill-heaven.arbor-identity-context/v1"
        ? file.commit
        : undefined;
  if (typeof revision !== "string") throw new Error("unsupported identity file");
  return {
    revision,
    skills: Object.fromEntries(
      Object.entries(rec(file.skills)).map(([id, entry]) => {
        const { sourceUrl, skillFileSha256 } = rec(entry);
        return [
          id,
          {
            sourceUrl: typeof sourceUrl === "string" ? sourceUrl : null,
            ...(typeof skillFileSha256 === "string" ? { skillSha256: skillFileSha256 } : {}),
          },
        ];
      }),
    ),
  };
}

const rec = (v: unknown): Rec => (typeof v === "object" && v !== null && !Array.isArray(v) ? (v as Rec) : {});
const list = (v: unknown): Rec[] => (Array.isArray(v) ? v.map(rec) : []);
const text = (v: unknown): string => (typeof v === "string" ? v : "");
const strings = (v: unknown): string[] => (Array.isArray(v) ? v.filter((x): x is string => typeof x === "string") : []);
