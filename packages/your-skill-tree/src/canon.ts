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
 * Pins from Skill Heaven's `skill-heaven.arbor-identity-context/v1` file.
 *
 * Its `contentSha256` is the hash of the Tree's own record of a skill, not of the
 * skill's SKILL.md, so it can never equal the hash of an installed file. Only the
 * route is taken from it.
 */
export function pinsFromArborIdentity(context: unknown): IdentityPins {
  const c = rec(context);
  if (c.schema !== "skill-heaven.arbor-identity-context/v1") throw new Error("unsupported identity context schema");
  return {
    revision: text(c.commit),
    skills: Object.fromEntries(
      Object.entries(rec(c.skills)).map(([id, pin]) => {
        const url = rec(pin).sourceUrl;
        return [id, { sourceUrl: typeof url === "string" ? url : null }];
      }),
    ),
  };
}

const rec = (v: unknown): Rec => (typeof v === "object" && v !== null && !Array.isArray(v) ? (v as Rec) : {});
const list = (v: unknown): Rec[] => (Array.isArray(v) ? v.map(rec) : []);
const text = (v: unknown): string => (typeof v === "string" ? v : "");
const strings = (v: unknown): string[] => (Array.isArray(v) ? v.filter((x): x is string => typeof x === "string") : []);
