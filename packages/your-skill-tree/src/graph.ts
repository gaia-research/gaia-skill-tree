// One personal graph from every place a skill was found.
//
// Verified skills sit on their canon capability. Everything else is an honest local
// node without edges. Canon structure the person lacks appears only as context.

import { byText, canonicalJson, sha256 } from "./hash.js";
import { canonMatcher, type CanonMatcher } from "./identity.js";
import { DESCRIPTION_LIMIT, displayText, safeRef, safeSha256, safeSubpath, safeUrl } from "./text.js";
import type {
  CanonicalMatch,
  CanonSnapshot,
  Diagnostic,
  GraphEdge,
  GraphNode,
  IdentityPins,
  Inventory,
  PersonalGraphSnapshot,
  RawSkillEntry,
  SkillInstance,
  SourceRef,
} from "./types.js";

export const MAX_INSTANCES = 2000;
export const MAX_ELIGIBLE_FUSIONS = 24;

export function buildGraph(inventory: Inventory, canon: CanonSnapshot, pins: IdentityPins): PersonalGraphSnapshot {
  const matcher = canonMatcher(canon, pins);
  const diagnostics: Diagnostic[] = inventory.gaps.map((gap) => ({
    kind: "gap",
    gap: { source: gap.source, reason: gap.reason, ...(gap.detail === undefined ? {} : { detail: displayText(gap.detail) }) },
  }));
  if (!matcher.pinsMatch) diagnostics.push({ kind: "revision-mismatch", canon: canon.revision, pins: pins.revision });

  const instances = instancesOf(inventory, matcher, diagnostics);
  const nodes = possessedNodes(instances, canon);
  addContext(nodes, canon, diagnostics);
  const edges = edgesOf(nodes, instances, canon, diagnostics);
  collisions(nodes, instances, diagnostics);

  const drawn = { nodes: [...nodes.values()].sort((a, b) => byText(a.id, b.id)), edges, instances };
  return {
    schema: "gaia.living-tree.graph/v0",
    treeRevision: canon.revision,
    hash: sha256(canonicalJson(drawn)),
    ...drawn,
    ...(inventory.listing ? { listing: { total: inventory.listing.total, included: inventory.listing.included } } : {}),
    diagnostics: diagnostics.sort((a, b) => byText(canonicalJson(a), canonicalJson(b))),
  };
}

/** "mine" draws what the person has; "gaia" adds the canon structure around it.
 * Two projections of one snapshot: neither works out anything of its own. */
export function viewOf(graph: PersonalGraphSnapshot, view: "mine" | "gaia"): { nodes: GraphNode[]; edges: GraphEdge[] } {
  const nodes = view === "gaia" ? graph.nodes : graph.nodes.filter((n) => n.role === "possessed");
  const drawn = new Set(nodes.map((n) => n.id));
  return { nodes, edges: graph.edges.filter((e) => drawn.has(e.from) && drawn.has(e.to)) };
}

function instancesOf(inventory: Inventory, matcher: CanonMatcher, diagnostics: Diagnostic[]): SkillInstance[] {
  const unique = new Map<string, RawSkillEntry>();
  for (const entry of inventory.entries) unique.set(`${entry.seenIn}|${instanceKey(entry)}`, entry);
  const all = [...unique.entries()].sort(([a], [b]) => byText(a, b)).map(([, entry]) => entry);
  const entries = all.slice(0, MAX_INSTANCES);
  if (all.length > entries.length) diagnostics.push({ kind: "limit-reached", what: "instances", omitted: all.length - entries.length });

  // The listing and the disk can show one skill twice. They are joined only when
  // exactly one file fits the listed entry; if several fit, which one is listed is unknown.
  const place = (e: RawSkillEntry): string => canonicalJson([e.source.kind, e.source.pluginName ?? null, e.rawName]);
  const listed = new Map(entries.filter((e) => e.seenIn === "listing").map((e) => [place(e), e]));
  const disk = entries.filter((e) => e.seenIn === "disk");
  const fits = new Map<string, number>();
  for (const e of disk) fits.set(place(e), (fits.get(place(e)) ?? 0) + 1);

  const out: SkillInstance[] = [];
  for (const [at, e] of listed) if (!fits.has(at)) out.push(instance(e, "session-listed", matcher, diagnostics));
  for (const e of disk) {
    const twin = listed.get(place(e));
    const visibility = !twin ? "on-disk-only" : fits.get(place(e)) === 1 ? "session-listed" : "unknown";
    const label = e.source.hostLabel ?? twin?.source.hostLabel;
    const description = e.description ?? twin?.description;
    out.push(
      instance(
        { ...e, source: { ...e.source, ...(label ? { hostLabel: label } : {}) }, ...(description ? { description } : {}) },
        visibility,
        matcher,
        diagnostics,
      ),
    );
  }

  // A complete listing shows which skill of a name the host uses. A cut one does not.
  if (inventory.listing && inventory.listing.included >= inventory.listing.total) {
    const shown = new Map<string, SkillInstance[]>();
    for (const i of out) if (i.visibility === "session-listed") shown.set(i.rawName, [...(shown.get(i.rawName) ?? []), i]);
    for (const i of out) {
      const used = shown.get(i.rawName);
      if (i.visibility === "on-disk-only" && used?.length === 1) i.shadowedBy = used[0]!.key;
    }
  }
  return out.sort((a, b) => byText(a.key, b.key));
}

function instanceKey(e: RawSkillEntry): string {
  const at = e.source.locator ?? [e.source.hostLabel ?? null, e.source.pluginName ?? null];
  return sha256(canonicalJson([e.source.kind, at, e.rawName]));
}

function instance(e: RawSkillEntry, visibility: SkillInstance["visibility"], matcher: CanonMatcher, diagnostics: Diagnostic[]): SkillInstance {
  const key = instanceKey(e);
  const source = cleanSource(e.source);
  const contentSha256 = safeSha256(e.contentSha256);
  const verdict = matcher.verify({ sha256: contentSha256, repoUrl: source.repoUrl, ref: source.ref, subpath: source.subpath });
  let canonical: CanonicalMatch;
  if (verdict?.kind === "verified") canonical = verdict;
  else {
    if (verdict) diagnostics.push({ kind: "unclassified-canon", instanceKey: key, namedId: verdict.namedId });
    const candidates = verdict ? [] : matcher.propose({ rawName: e.rawName, description: e.description, pluginName: e.source.pluginName });
    canonical = candidates.length > 0 ? { kind: "plausible", candidates } : { kind: "unmapped" };
  }
  return {
    key,
    name: displayText(e.rawName) || "unnamed skill",
    rawName: e.rawName,
    ...(e.description === undefined ? {} : { description: displayText(e.description, DESCRIPTION_LIMIT) }),
    source,
    ...(contentSha256 === undefined ? {} : { contentSha256 }),
    canonical,
    visibility,
  };
}

function cleanSource(s: SourceRef): SourceRef {
  const repoUrl = safeUrl(s.repoUrl);
  const ref = safeRef(s.ref);
  const subpath = safeSubpath(s.subpath);
  return {
    kind: s.kind,
    scope: s.scope,
    ...(s.hostLabel === undefined ? {} : { hostLabel: displayText(s.hostLabel) }),
    ...(s.pluginName === undefined ? {} : { pluginName: displayText(s.pluginName) }),
    ...(s.locator === undefined ? {} : { locator: s.locator }),
    ...(repoUrl === undefined ? {} : { repoUrl }),
    ...(ref === undefined ? {} : { ref }),
    ...(subpath === undefined ? {} : { subpath }),
  };
}

function possessedNodes(instances: SkillInstance[], canon: CanonSnapshot): Map<string, GraphNode> {
  const generics = new Map(canon.generics.map((g) => [g.id, g]));
  const named = new Map(canon.named.map((n) => [n.id, n]));
  // Identical bytes are one skill, wherever they lie.
  const capabilityOfHash = new Map<string, string>();
  for (const i of instances) {
    if (i.canonical.kind === "verified" && i.contentSha256) capabilityOfHash.set(i.contentSha256, i.canonical.genericRef);
  }
  const localOfHash = new Map<string, string>();
  const nodes = new Map<string, GraphNode>();
  for (const i of instances) {
    const capability =
      i.canonical.kind === "verified" ? i.canonical.genericRef : i.contentSha256 ? capabilityOfHash.get(i.contentSha256) : undefined;
    let id = capability;
    if (id === undefined) {
      id = (i.contentSha256 && localOfHash.get(i.contentSha256)) || `local:${i.key}`;
      if (i.contentSha256) localOfHash.set(i.contentSha256, id);
    }
    const node = nodes.get(id);
    if (node) node.instanceKeys.push(i.key);
    else if (capability !== undefined) {
      const g = generics.get(capability)!;
      nodes.set(id, { id, kind: "capability", role: "possessed", type: g.type, label: displayText(g.name), instanceKeys: [i.key] });
    } else nodes.set(id, { id, kind: "local", role: "possessed", label: i.name, instanceKeys: [i.key] });

    if (i.canonical.kind === "verified") {
      const have = named.get(i.canonical.namedId)!;
      const at = nodes.get(id)!;
      const best = at.canonRank;
      if (!best || stars(have.level) > stars(best.level) || (stars(have.level) === stars(best.level) && have.id < best.namedId)) {
        at.canonRank = { level: have.level, branch: have.branch, namedId: have.id };
      }
    }
  }
  return nodes;
}

const stars = (level: string): number => Number.parseInt(level, 10) || 0;

function addContext(nodes: Map<string, GraphNode>, canon: CanonSnapshot, diagnostics: Diagnostic[]): void {
  const possessed = new Set(nodes.keys());
  const generics = [...canon.generics].sort((a, b) => byText(a.id, b.id));
  const byId = new Map(generics.map((g) => [g.id, g]));
  const add = (id: string, contextReason: "missing-prerequisite" | "eligible-fusion"): void => {
    const g = byId.get(id);
    if (g && !nodes.has(id)) {
      nodes.set(id, { id, kind: "capability", role: "context", contextReason, type: g.type, label: displayText(g.name), instanceKeys: [] });
    }
  };
  for (const g of generics) if (g.type === "fusion" && possessed.has(g.id)) for (const p of g.prerequisites) add(p, "missing-prerequisite");
  const eligible = generics.filter(
    (g) => g.type === "fusion" && !nodes.has(g.id) && g.prerequisites.length > 0 && g.prerequisites.every((p) => possessed.has(p)),
  );
  for (const g of eligible.slice(0, MAX_ELIGIBLE_FUSIONS)) add(g.id, "eligible-fusion");
  if (eligible.length > MAX_ELIGIBLE_FUSIONS) {
    diagnostics.push({ kind: "limit-reached", what: "eligible-fusions", omitted: eligible.length - MAX_ELIGIBLE_FUSIONS });
  }
}

/** Canon edges only, between nodes that are present. */
function edgesOf(nodes: Map<string, GraphNode>, instances: SkillInstance[], canon: CanonSnapshot, diagnostics: Diagnostic[]): GraphEdge[] {
  const wanted = new Map<string, GraphEdge>();
  const want = (from: string, to: string, type: GraphEdge["type"]): void => {
    const key = `${from}|${to}`;
    if (from !== to && nodes.has(from) && nodes.has(to) && !wanted.has(key)) {
      wanted.set(key, { from, to, type, provenance: { treeRevision: canon.revision } });
    }
  };
  for (const g of canon.generics) for (const p of g.prerequisites) want(p, g.id, "prerequisite");
  // A suite is a fact about one published implementation, so it needs that one present.
  const named = new Map(canon.named.map((n) => [n.id, n]));
  for (const i of instances) {
    if (i.canonical.kind !== "verified") continue;
    for (const part of named.get(i.canonical.namedId)?.suiteComponents ?? []) {
      const ref = named.get(part)?.genericRef;
      if (ref) want(ref, i.canonical.genericRef, "suite-member");
    }
  }

  const out: GraphEdge[] = [];
  const next = new Map<string, string[]>();
  const reaches = (from: string, to: string): boolean => {
    const seen = new Set([from]);
    for (const at of seen) {
      if (at === to) return true;
      for (const n of next.get(at) ?? []) seen.add(n);
    }
    return false;
  };
  // Prerequisites first, so a suite edge can never push one out.
  const order = [...wanted.values()].sort((a, b) => byText(a.type, b.type) || byText(a.from, b.from) || byText(a.to, b.to));
  for (const e of order) {
    if (reaches(e.to, e.from)) diagnostics.push({ kind: "cycle-rejected", from: e.from, to: e.to });
    else {
      out.push(e);
      next.set(e.from, [...(next.get(e.from) ?? []), e.to]);
    }
  }
  return out;
}

function collisions(nodes: Map<string, GraphNode>, instances: SkillInstance[], diagnostics: Diagnostic[]): void {
  const nodeOf = new Map<string, string>();
  for (const n of nodes.values()) for (const key of n.instanceKeys) nodeOf.set(key, n.id);
  const byName = new Map<string, SkillInstance[]>();
  for (const i of instances) byName.set(i.rawName, [...(byName.get(i.rawName) ?? []), i]);
  for (const same of byName.values()) {
    if (new Set(same.map((i) => nodeOf.get(i.key))).size > 1) {
      diagnostics.push({ kind: "name-collision", name: same[0]!.name, instanceKeys: same.map((i) => i.key) });
    }
  }
}
