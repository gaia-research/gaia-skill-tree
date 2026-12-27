// What the session did with skills, laid over the graph. Pure: it reads the graph
// and the observations, changes neither, and knows nothing about what is on screen.

import { byText, sha256 } from "./hash.js";
import { canonMatcher, type Verdict } from "./identity.js";
import { displayText, safeRef, safeSha256, safeSubpath, safeUrl } from "./text.js";
import type {
  AgentRef,
  CanonSnapshot,
  Halo,
  IdentityPins,
  ObservationCapabilities,
  Overlay,
  OverlayNotice,
  PersonalGraphSnapshot,
  Phase,
  SkillObservation,
  Visitor,
} from "./types.js";

export const MAX_OBSERVATIONS = 5000;
const MAX_RECEIPTS = 20;

type Subject = {
  key: string;
  observationId: string;
  name: string;
  id?: string;
  sha256?: string;
  origin: Visitor["origin"];
  corpusRevision?: string;
  /** Seen only as a skill the host itself expanded, which gives a name and nothing else. */
  nativeOnly: boolean;
  phase: Phase;
  agents: Set<string | null>;
  firstAt: string;
  lastAt: string;
  previews: number;
  arrivals: number;
  receiptRefs: string[];
};

type Placement =
  | { at: "halo"; nodeId: string; match: Halo["match"] }
  | { at: "visitor"; canonical?: { namedId: string; genericRef: string } }
  | { at: "unresolved"; reason: Overlay["unresolved"][number]["reason"] };

const RANK: Readonly<Record<Phase, number>> = { previewed: 0, materialized: 1, "body-read": 2, ended: 3 };

/** `canon` and `pins` are the ones the graph was built from. */
export function buildOverlay(
  graph: PersonalGraphSnapshot,
  observations: readonly SkillObservation[],
  host: ObservationCapabilities,
  canon: CanonSnapshot,
  pins: IdentityPins,
): Overlay {
  const notices = new Set<OverlayNotice>();
  const can = host.capabilities;
  const blind = (state: string): boolean => state === "unsupported" || state === "unknown";
  if (blind(can.bodyReadObservation.state)) notices.add("read-not-observable");
  if (blind(can.agentAttribution.state)) notices.add("agents-not-reported");
  if (blind(can.nativeSkillObservation.state)) notices.add("native-activity-not-observable");
  if (graph.listing && graph.listing.included < graph.listing.total) notices.add("listing-truncated");
  if (observations.length > MAX_OBSERVATIONS) notices.add("events-dropped");
  const sameCanon = graph.treeRevision === canon.revision && pins.revision === canon.revision;
  if (!sameCanon) notices.add("revision-mismatch");

  const { live, ended } = subjectsOf(observations.slice(-MAX_OBSERVATIONS), can.bodyReadObservation.state === "unsupported", notices);
  const place = placer(graph, canon, pins, sameCanon);
  const out: Overlay = {
    schema: "gaia.living-tree.overlay/v0",
    graphHash: graph.hash,
    halos: [],
    visitors: [],
    history: [],
    unresolved: [],
    notices: [],
  };
  for (const s of live) {
    const p = place(s);
    const common = {
      phase: s.phase,
      agents: agentsOf(s.agents),
      firstAt: s.firstAt,
      lastAt: s.lastAt,
      count: s.arrivals || s.previews,
      receiptRefs: s.receiptRefs,
    };
    if (p.at === "halo") out.halos.push({ nodeId: p.nodeId, subjectKey: s.key, match: p.match, ...common });
    else if (p.at === "visitor") {
      out.visitors.push({
        visitorId: `visitor:${sha256(s.key).slice(0, 16)}`,
        subjectKey: s.key,
        kind: p.canonical ? "canon" : "external",
        label: s.name,
        origin: s.origin,
        ...(p.canonical ? { canonical: p.canonical } : {}),
        ...namesakes(graph, s),
        ...common,
      });
    } else {
      out.unresolved.push({ observationId: s.observationId, reason: p.reason });
      if (p.reason === "revision-mismatch") notices.add("revision-mismatch");
    }
  }
  for (const { subject, at } of ended) {
    const p = place(subject);
    if (p.at !== "unresolved") {
      out.history.push({ subjectKey: subject.key, label: subject.name, lastPhase: subject.phase, endedAt: at, placement: p.at });
    }
  }
  out.halos.sort((a, b) => byText(a.nodeId, b.nodeId) || byText(a.subjectKey, b.subjectKey));
  out.visitors.sort((a, b) => byText(a.visitorId, b.visitorId));
  out.history.sort((a, b) => byText(a.endedAt, b.endedAt) || byText(a.subjectKey, b.subjectKey));
  out.unresolved.sort((a, b) => byText(a.observationId, b.observationId));
  out.notices = [...notices].sort(byText);
  return out;
}

function namesakes(graph: PersonalGraphSnapshot, s: Subject): { possiblyInstalled?: string[] } {
  const last = (name: string): string => name.slice(name.lastIndexOf(":") + 1).toLowerCase();
  const keys = graph.instances
    .filter((i) => i.contentSha256 === undefined && i.canonical.kind !== "verified" && last(i.name) === s.name.toLowerCase())
    .map((i) => i.key);
  return keys.length > 0 ? { possiblyInstalled: keys } : {};
}

/** The first rule that fits wins (CONTRACT.md section 5). */
function placer(graph: PersonalGraphSnapshot, canon: CanonSnapshot, pins: IdentityPins, sameCanon: boolean): (s: Subject) => Placement {
  const matcher = canonMatcher(canon, pins);
  const nodeOf = new Map<string, string>();
  const possessed = new Set<string>();
  for (const n of graph.nodes) {
    if (n.role === "possessed") possessed.add(n.id);
    for (const key of n.instanceKeys) nodeOf.set(key, n.id);
  }
  return (s) => {
    const halo = (instanceKey: string, match: Halo["match"]): Placement => ({ at: "halo", nodeId: nodeOf.get(instanceKey)!, match });

    if (s.nativeOnly) {
      const listed = graph.instances.filter((i) => i.visibility === "session-listed" && i.rawName === s.id);
      if (listed.length === 1) return halo(listed[0]!.key, "name-listed");
      return { at: "unresolved", reason: listed.length > 1 ? "ambiguous-name" : "no-identity" };
    }

    const sameBytes = s.sha256 === undefined ? undefined : graph.instances.find((i) => i.contentSha256 === s.sha256);
    if (sameBytes) return halo(sameBytes.key, "instance");

    // A skill found in a catalog of another revision cannot be checked against this canon.
    if (!sameCanon || (s.corpusRevision !== undefined && s.corpusRevision !== canon.revision)) {
      return { at: "unresolved", reason: "revision-mismatch" };
    }
    const verdict: Verdict = matcher.verify({ sha256: s.sha256, ...s.origin });
    if (verdict?.kind === "verified") {
      const mine = graph.instances.find((i) => i.canonical.kind === "verified" && i.canonical.namedId === verdict.namedId);
      if (mine) return halo(mine.key, "instance");
      if (possessed.has(verdict.genericRef)) return { at: "halo", nodeId: verdict.genericRef, match: "capability" };
      return { at: "visitor", canonical: { namedId: verdict.namedId, genericRef: verdict.genericRef } };
    }
    // Calling a skill "external" is a claim about where it came from, so it needs an origin or its bytes.
    const known = s.sha256 !== undefined || s.origin.repoUrl !== undefined || s.origin.sourceUrl !== undefined;
    return known ? { at: "visitor" } : { at: "unresolved", reason: "no-identity" };
  };
}

function subjectsOf(
  observations: readonly SkillObservation[],
  readsUnsupported: boolean,
  notices: Set<OverlayNotice>,
): { live: Subject[]; ended: { subject: Subject; at: string }[] } {
  const keyOf = subjectKeys(observations);
  const live = new Map<string, Subject>();
  const history = new Map<string, { subject: Subject; at: string }>();
  const seen = new Set<string>();
  const end = (s: Subject, at: string): void => {
    live.delete(s.key);
    history.set(s.key, { subject: s, at });
  };
  for (const o of observations) {
    if (seen.has(o.eventId)) continue;
    seen.add(o.eventId);
    const at = displayText(o.timestamp, 40);
    if (o.phase === "ended") {
      const one = o.skillIdentity ? live.get(keyOf(o)) : undefined;
      for (const s of o.skillIdentity ? (one ? [one] : []) : [...live.values()]) end(s, at);
      continue;
    }
    if (!o.skillIdentity || o.phase === "unknown") continue;
    const native = o.source === "host-skill-expansion";
    // Only a read somebody saw is a read. Anything weaker says no more than "it arrived".
    const phase: Phase = o.phase === "body-read" && (o.observationKind !== "observed" || (readsUnsupported && !native)) ? "materialized" : o.phase;
    const key = keyOf(o);
    let s = live.get(key);
    if (!s) {
      s = {
        key,
        observationId: displayText(o.eventId, 120),
        name: displayText(o.skillIdentity.name) || "unnamed skill",
        origin: {},
        nativeOnly: true,
        phase,
        agents: new Set(),
        firstAt: at,
        lastAt: at,
        previews: 0,
        arrivals: 0,
        receiptRefs: [],
      };
      live.set(key, s);
    }
    learn(s, o, native);
    if (RANK[phase] > RANK[s.phase]) s.phase = phase;
    if (at < s.firstAt) s.firstAt = at;
    if (at > s.lastAt) s.lastAt = at;
    if (phase === "previewed") s.previews++;
    else if (o.phase === "materialized" || native) s.arrivals++;
    if (o.agentId === undefined) notices.add("agents-not-reported");
    else s.agents.add(o.agentId === null ? null : displayText(o.agentId));
    if (o.receiptRef !== undefined) {
      const ref = displayText(o.receiptRef);
      if (!s.receiptRefs.includes(ref) && s.receiptRefs.length < MAX_RECEIPTS) s.receiptRefs.push(ref);
    }
  }
  return { live: [...live.values()], ended: [...history.values()] };
}

/** Keep what each observation adds: a preview may know less than the summon after it. */
function learn(s: Subject, o: SkillObservation, native: boolean): void {
  const i = o.skillIdentity!;
  if (!native) s.nativeOnly = false;
  // The host's own expansion names a listed skill by its raw name, which is what a listing holds.
  s.id ??= native ? i.name : i.id;
  s.sha256 ??= safeSha256(i.sha256);
  s.corpusRevision ??= i.corpusRevision;
  s.origin.repoUrl ??= safeUrl(i.repoUrl);
  s.origin.sourceUrl ??= safeUrl(i.sourceUrl);
  s.origin.ref ??= safeRef(i.ref);
  s.origin.subpath ??= safeSubpath(i.subpath);
  for (const key of ["repoUrl", "sourceUrl", "ref", "subpath"] as const) if (s.origin[key] === undefined) delete s.origin[key];
}

/**
 * One key per subject: its bytes, else its address, else its id, else its name.
 * An observation that knows less joins one that knows more when exactly one fits.
 */
function subjectKeys(observations: readonly SkillObservation[]): (o: SkillObservation) => string {
  const own = (o: SkillObservation): string[] => {
    const i = o.skillIdentity!;
    if (o.source === "host-skill-expansion") return [`name:${sha256(i.name)}`];
    const bytes = safeSha256(i.sha256);
    const url = safeUrl(i.sourceUrl);
    return [
      ...(bytes ? [`sha256:${bytes}`] : []),
      ...(url ? [`url:${sha256(url)}`] : []),
      ...(i.id === undefined ? [] : [`id:${sha256(i.id)}`]),
      ...(bytes || url || i.id !== undefined ? [] : [`called:${sha256(i.name)}`]),
    ];
  };
  const stronger = new Map<string, Set<string>>();
  for (const o of observations) {
    if (!o.skillIdentity) continue;
    const keys = own(o);
    for (const weak of keys.slice(1)) stronger.set(weak, (stronger.get(weak) ?? new Set()).add(keys[0]!));
  }
  const settled = new Map<string, string>();
  const settle = (key: string): string => {
    let to = settled.get(key);
    if (to === undefined) {
      const up = new Set([...(stronger.get(key) ?? [])].map(settle));
      to = up.size === 1 ? [...up][0]! : key;
      settled.set(key, to);
    }
    return to;
  };
  return (o) => settle(own(o)[0]!);
}

function agentsOf(agents: Set<string | null>): AgentRef[] {
  return [...agents].sort((a, b) => (a === null ? -1 : b === null ? 1 : byText(a, b))).map((id) => ({ id }));
}
