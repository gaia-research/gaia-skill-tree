// Living Tree contract v0. The proposal it implements is
// gaia-research docs/plans/living-desktop/CONTRACT.md; where this file differs,
// README.md in this package says how and why.

/** Where a skill was found. Metadata on an instance, never a split of the graph. */
export type SourceKind = "user" | "project" | "nested" | "plugin" | "bundled" | "synced" | "managed" | "unknown";

export type SourceRef = {
  kind: SourceKind;
  scope: "global" | "repository" | "session";
  /** The host's own word for the source, such as "userSettings". */
  hostLabel?: string;
  pluginName?: string;
  /** Local path. PRIVATE: it never leaves the machine and is never painted in full. */
  locator?: string;
  repoUrl?: string;
  ref?: string;
  subpath?: string;
};

/** What an inventory adapter hands over: one entry per place a skill was seen, unsanitized. */
export type RawSkillEntry = {
  /** "listing": the host's session listing (tier 0). "disk": a file read with consent (tier 1). */
  seenIn: "listing" | "disk";
  rawName: string;
  description?: string;
  source: SourceRef;
  /** sha256 of the SKILL.md bytes. Only a disk entry can have one. */
  contentSha256?: string;
};

export type InventoryGap = {
  source: SourceKind;
  reason: "unsupported" | "not-consented" | "truncated" | "unreadable" | "error";
  detail?: string;
};

export type Listing = { total: number; included: number };

export type Inventory = { entries: RawSkillEntry[]; gaps: InventoryGap[]; listing?: Listing };

export interface SkillInventoryAdapter {
  readonly tier: 0 | 1 | 2;
  /** Returns entries or an honest gap. It never throws for a source it does not support. */
  collect(signal: { readonly aborted: boolean }): Promise<Inventory>;
}

export type PlausibleBasis = "name" | "plugin-name" | "word-overlap";
export type PlausibleCandidate = { genericRef: string; namedId?: string; basis: PlausibleBasis };

export type VerifiedMatch = {
  kind: "verified";
  namedId: string;
  genericRef: string;
  treeRevision: string;
  basis: "content-pin" | "source-route";
  content: "same" | "differs" | "unknown";
};

export type CanonicalMatch =
  | VerifiedMatch
  /** A proposal for the inspector's text. Never drawn as canon, never an edge. */
  | { kind: "plausible"; candidates: PlausibleCandidate[] }
  | { kind: "unmapped" };

export type SkillInstance = {
  /** Stable within a snapshot. */
  key: string;
  /** Sanitized display text. */
  name: string;
  /** As the source spelled it. For identity only: never paint it. */
  rawName: string;
  description?: string;
  source: SourceRef;
  contentSha256?: string;
  canonical: CanonicalMatch;
  visibility: "session-listed" | "on-disk-only" | "unknown";
  /** The instance the host resolves instead, when the listing shows it. */
  shadowedBy?: string;
};

/** The slice of the Tree's published data the graph needs, all at one revision. */
export type CanonSnapshot = {
  revision: string;
  generics: CanonGeneric[];
  named: CanonNamed[];
};
export type CanonGeneric = {
  id: string;
  name: string;
  description?: string;
  type: "basic" | "fusion";
  prerequisites: string[];
};
export type CanonBranch = "standard" | "suite" | "unique";
export type CanonNamed = {
  id: string;
  name: string;
  /** null while the Tree has not classified it: such a skill has no capability node to sit on. */
  genericRef: string | null;
  level: string;
  branch: CanonBranch;
  suiteComponents?: string[];
};

/** What proves that a skill is a published one, taken at `revision`. */
export type IdentityPins = {
  revision: string;
  skills: Record<string, IdentityPin>;
};
export type IdentityPin = {
  /** The published route to the skill's own SKILL.md. */
  sourceUrl: string | null;
  /** sha256 of the SKILL.md at that route. NOT the hash of the Tree's registry record (see README.md). */
  skillSha256?: string;
};

export type GraphNode = {
  /** A canon generic id, or "local:" and an instance key. */
  id: string;
  kind: "capability" | "local";
  /** "context" is canon structure the person does not have. */
  role: "possessed" | "context";
  contextReason?: "missing-prerequisite" | "eligible-fusion";
  type?: "basic" | "fusion";
  label: string;
  /** Empty for context nodes. */
  instanceKeys: string[];
  /** The best implementation the person has. Display only. */
  canonRank?: { level: string; branch: CanonBranch; namedId: string };
};

export type GraphEdge = {
  from: string;
  to: string;
  type: "prerequisite" | "suite-member";
  provenance: { treeRevision: string };
};

export type Diagnostic =
  | { kind: "name-collision"; name: string; instanceKeys: string[] }
  | { kind: "revision-mismatch"; canon: string; pins: string }
  | { kind: "cycle-rejected"; from: string; to: string }
  /** The Tree publishes this skill but has not placed it on a capability yet. */
  | { kind: "unclassified-canon"; instanceKey: string; namedId: string }
  | { kind: "limit-reached"; what: "instances" | "eligible-fusions"; omitted: number }
  | { kind: "gap"; gap: InventoryGap };

export type PersonalGraphSnapshot = {
  schema: "gaia.living-tree.graph/v0";
  treeRevision: string;
  /** sha256 of the canonical JSON of nodes, edges and instances. */
  hash: string;
  nodes: GraphNode[];
  edges: GraphEdge[];
  instances: SkillInstance[];
  listing?: Listing;
  diagnostics: Diagnostic[];
};

/** The part of `skill-heaven.observation/v0` the overlay reads. Skill Heaven owns the envelope. */
export type SkillObservation = {
  schemaVersion: "skill-heaven.observation/v0";
  eventId: string;
  timestamp: string;
  harness: string;
  hostVersion?: string;
  sessionId?: string;
  /** null is the main conversation. Absent means the host did not say. */
  agentId?: string | null;
  skillIdentity?: SkillIdentity;
  source: "skill-heaven-summon" | "skill-heaven-preview" | "host-skill-expansion" | "session-lifecycle";
  phase: Phase | "unknown";
  observationKind: "observed" | "reported" | "inferred" | "unknown";
  via?: "summon-result" | "read-tool" | "skill-prompt" | "session-end";
  receiptRef?: string;
};
export type SkillIdentity = {
  id?: string;
  name: string;
  /** sha256 of the SKILL.md bytes. */
  sha256?: string;
  sourceUrl?: string;
  repoUrl?: string;
  ref?: string;
  subpath?: string;
  /** The Tree revision of the summon corpus, when the engine reports it. */
  corpusRevision?: string;
};

export type CapabilityState = "native" | "degraded" | "unsupported" | "unknown";
/** The part of `skill-heaven.host-capabilities/v0` the overlay reads. */
export type ObservationCapabilities = {
  capabilities: {
    bodyReadObservation: { state: CapabilityState };
    nativeSkillObservation: { state: CapabilityState };
    agentAttribution: { state: CapabilityState };
  };
};

export type Phase = "previewed" | "materialized" | "body-read" | "ended";
/** null is the main conversation. */
export type AgentRef = { id: string | null };

export type Halo = {
  nodeId: string;
  subjectKey: string;
  phase: Phase;
  match: "instance" | "capability" | "name-listed";
  agents: AgentRef[];
  firstAt: string;
  lastAt: string;
  count: number;
  receiptRefs: string[];
};
export type Visitor = {
  visitorId: string;
  subjectKey: string;
  kind: "canon" | "external";
  label: string;
  origin: { repoUrl?: string; ref?: string; subpath?: string; sourceUrl?: string };
  canonical?: { namedId: string; genericRef: string };
  /** Skills of the same name whose files were not read. While there are any, the
   * painter may not say "not installed": this could be one of them. */
  possiblyInstalled?: string[];
  phase: Phase;
  agents: AgentRef[];
  firstAt: string;
  lastAt: string;
  count: number;
  receiptRefs: string[];
};
export type OverlayNotice =
  | "read-not-observable"
  | "agents-not-reported"
  | "listing-truncated"
  | "native-activity-not-observable"
  | "revision-mismatch"
  | "events-dropped";

export type Overlay = {
  schema: "gaia.living-tree.overlay/v0";
  graphHash: string;
  halos: Halo[];
  visitors: Visitor[];
  history: { subjectKey: string; label: string; lastPhase: Phase; endedAt: string; placement: "halo" | "visitor" }[];
  unresolved: { observationId: string; reason: "ambiguous-name" | "no-identity" | "revision-mismatch" }[];
  notices: OverlayNotice[];
};
