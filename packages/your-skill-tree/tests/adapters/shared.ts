// What both mock adapters share: the summon engine's own reply, which is the same
// on every host, and how an observation is numbered. Everything host-shaped is in
// the two adapters.

import { sha256 } from "../../src/index.js";
import type { SkillIdentity, SkillObservation } from "../../src/index.js";

type Rec = Record<string, unknown>;
export const rec = (v: unknown): Rec => (typeof v === "object" && v !== null && !Array.isArray(v) ? (v as Rec) : {});
export const str = (v: unknown): string | undefined => (typeof v === "string" ? v : undefined);

export type Seen = { at: string; agentId?: string | null };

export class Observer {
  readonly out: SkillObservation[] = [];
  private readonly bodies = new Map<string, SkillIdentity>();
  private receipts = 0;

  constructor(
    private readonly harness: string,
    private readonly hostVersion: string,
  ) {}

  /** One summon reply: a card per skill, and where each body can be read. */
  summon(reply: Rec, seen: Seen): void {
    const corpusRevision = str(rec(reply.ranking).sourceRevision);
    const receiptRef = `receipt:${++this.receipts}`;
    for (const [key, phase] of [["summoned", "materialized"], ["previewed", "previewed"]] as const) {
      for (const value of Array.isArray(reply[key]) ? (reply[key] as unknown[]) : []) {
        const s = rec(value);
        const name = str(s.name) ?? str(s.id);
        if (name === undefined) continue;
        const identity: SkillIdentity = { name };
        for (const [to, from] of [["id", "id"], ["sha256", "sha256"], ["sourceUrl", "sourceUrl"], ["repoUrl", "repoUrl"], ["ref", "branch"], ["subpath", "subpath"]] as const) {
          const v = str(s[from]);
          if (v !== undefined) identity[to] = v;
        }
        if (corpusRevision !== undefined) identity.corpusRevision = corpusRevision;
        const folder = str(s.path);
        if (phase === "materialized" && folder !== undefined) this.bodies.set(`${folder}/SKILL.md`, identity);
        this.emit(seen, {
          skillIdentity: identity,
          source: phase === "previewed" ? "skill-heaven-preview" : "skill-heaven-summon",
          phase,
          via: "summon-result",
          receiptRef,
        });
      }
    }
  }

  read(path: string, seen: Seen): void {
    const skillIdentity = this.bodies.get(path);
    if (skillIdentity) this.emit(seen, { skillIdentity, source: "skill-heaven-summon", phase: "body-read", via: "read-tool" });
  }

  expanded(name: string, seen: Seen): void {
    this.emit(seen, { skillIdentity: { name }, source: "host-skill-expansion", phase: "body-read", via: "skill-prompt" });
  }

  ended(at: string): void {
    this.emit({ at }, { source: "session-lifecycle", phase: "ended", via: "session-end" });
  }

  private emit(seen: Seen, what: Pick<SkillObservation, "source" | "phase" | "via" | "skillIdentity" | "receiptRef">): void {
    this.out.push({
      schemaVersion: "skill-heaven.observation/v0",
      // Numbered by what was seen, not by who saw it.
      eventId: sha256(`${this.out.length}|${what.phase}|${what.skillIdentity?.name ?? ""}`).slice(0, 16),
      timestamp: seen.at,
      harness: this.harness,
      hostVersion: this.hostVersion,
      ...(seen.agentId === undefined ? {} : { agentId: seen.agentId }),
      observationKind: "observed",
      ...what,
    });
  }
}
