// What changed between two snapshots, so a refresh can explain itself in one line.

import { byText } from "./hash.js";
import type { PersonalGraphSnapshot } from "./types.js";

export type GraphDiff = {
  nodes: { added: string[]; removed: string[] };
  instances: { added: string[]; removed: string[] };
  /** Skills that could not be placed before and are verified now. */
  upgraded: { instanceKey: string; name: string; namedId: string }[];
  revision?: { from: string; to: string };
};

export function diffGraphs(before: PersonalGraphSnapshot, after: PersonalGraphSnapshot): GraphDiff {
  // A consented read gives a listed skill its path and so a new key. Its place is what stays.
  const place = (i: PersonalGraphSnapshot["instances"][number]): string =>
    JSON.stringify([i.source.kind, i.source.pluginName ?? null, i.rawName]);
  const earlier = new Map(before.instances.map((i) => [i.key, i]));
  const listed = new Map(before.instances.filter((i) => i.visibility === "session-listed").map((i) => [place(i), i]));
  const kept = new Set<string>();
  const added: string[] = [];
  const upgraded: GraphDiff["upgraded"] = [];
  for (const i of after.instances) {
    const was = earlier.get(i.key) ?? (i.visibility === "session-listed" ? listed.get(place(i)) : undefined);
    if (was) kept.add(was.key);
    else added.push(i.key);
    if (was && was.canonical.kind !== "verified" && i.canonical.kind === "verified") {
      upgraded.push({ instanceKey: i.key, name: i.name, namedId: i.canonical.namedId });
    }
  }
  return {
    nodes: changes(before.nodes.map((n) => n.id), after.nodes.map((n) => n.id)),
    instances: { added: added.sort(byText), removed: before.instances.filter((i) => !kept.has(i.key)).map((i) => i.key).sort(byText) },
    upgraded: upgraded.sort((a, b) => byText(a.instanceKey, b.instanceKey)),
    ...(before.treeRevision === after.treeRevision ? {} : { revision: { from: before.treeRevision, to: after.treeRevision } }),
  };
}

function changes(before: string[], after: string[]): { added: string[]; removed: string[] } {
  const old = new Set(before);
  const now = new Set(after);
  return { added: after.filter((x) => !old.has(x)).sort(byText), removed: before.filter((x) => !now.has(x)).sort(byText) };
}
