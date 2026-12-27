// Turns the scenarios into fixture files.

import { readFileSync } from "node:fs";
import { buildGraph, buildOverlay, sha256, type CanonSnapshot, type IdentityPins, type ObservationCapabilities } from "../src/index.js";
import { claudeMock } from "../tests/adapters/claude-mock.js";
import { large, SCENARIOS, type Scenario, type Step } from "./scenarios.js";

export const FIXTURES = new URL("../fixtures/", import.meta.url);
export const published = JSON.parse(readFileSync(new URL("canon.json", FIXTURES), "utf8")) as { canon: CanonSnapshot; pins: IdentityPins };

const SUMMON = "mcp__plugin_skill-heaven_skill-summon__summon";
const START = Date.parse("2026-10-30T09:00:00.000Z");

export function scenarios(): Scenario[] {
  const skills = Object.entries(published.pins.skills).flatMap(([id, pin]) =>
    pin.sourceUrl && /\/blob\/[^/]+\/.+\/SKILL\.md$/.test(pin.sourceUrl) ? [{ id, url: pin.sourceUrl }] : [],
  );
  return [...SCENARIOS, large(skills)];
}

export function fixtureOf(s: Scenario) {
  const host = { bodyRead: "native", native: "native", agents: "native", ...s.host } as const;
  const capabilities: ObservationCapabilities["capabilities"] = {
    bodyReadObservation: { state: host.bodyRead },
    nativeSkillObservation: { state: host.native },
    agentAttribution: { state: host.agents },
  };
  const steps = s.steps ?? [];
  const claude = steps.map((step, i) => claudeEvent(step, new Date(START + i * 1000).toISOString(), host.agents !== "unsupported"));
  const generic = steps.map((step, i) => JSON.stringify(genericEvent(step, START + i * 1000, host.agents !== "unsupported"))).join("\n");
  const pins = pinsFor(s);
  const graph = buildGraph(s.inventory, published.canon, pins);
  const overlay = buildOverlay(graph, claudeMock(claude, host.agents !== "unsupported"), { capabilities }, published.canon, pins);
  // The large graph is recorded by its hash and size: the file would hold little else.
  const expectedGraph = s.id === "F2-large" ? { hash: graph.hash, nodes: graph.nodes.length, edges: graph.edges.length } : graph;
  return {
    fixture: true,
    id: s.id,
    covers: s.covers,
    canon: "canon.json",
    ...(s.pinnedBytes ? { pinnedBytes: s.pinnedBytes } : {}),
    ...(s.pinsRevision ? { pinsRevision: s.pinsRevision } : {}),
    inventory: s.inventory,
    host: { capabilities },
    events: { claude, generic },
    expected: { graph: expectedGraph, overlay },
  };
}
export type Fixture = ReturnType<typeof fixtureOf>;

export function pinsFor(f: { pinnedBytes?: Record<string, string>; pinsRevision?: string }): IdentityPins {
  const skills = { ...published.pins.skills };
  for (const [id, skillSha256] of Object.entries(f.pinnedBytes ?? {})) skills[id] = { ...skills[id]!, skillSha256 };
  return { revision: f.pinsRevision ?? published.pins.revision, skills };
}

function reply(step: Extract<Step, { do: "summon" | "preview" }>) {
  const ranking = { mode: "relevance-only", sourceRevision: step.corpus ?? published.canon.revision };
  return { [step.do === "summon" ? "summoned" : "previewed"]: step.cards, noMatch: null, ranking };
}

function claudeEvent(step: Step, at: string, agents: boolean): unknown {
  const who = "agent" in step && step.agent && agents ? { agentId: step.agent } : {};
  switch (step.do) {
    case "summon":
    case "preview": {
      const result = JSON.stringify(reply(step));
      const input = { tool: SUMMON, query: "fixture", ...(step.do === "preview" ? { preview: true } : {}), ...who };
      return { hook: "tool.call", at, input, output: { ref: sha256(result).slice(0, 8), result, text: result } };
    }
    case "read":
      return { hook: "tool.call", at, input: { tool: "Read", file_path: step.path, ...(step.partial ? { limit: 20 } : {}), ...who }, output: { result: "…" } };
    case "expand":
      return { hook: "skill.prompt", at, input: { skill: step.skill, text: "…" } };
    case "toggle":
      return { hook: "command.run", at, input: { command: "my-tree", args: "live" } };
    case "end":
      return { hook: "session.end", at, input: {} };
  }
}

function genericEvent(step: Step, ts: number, agents: boolean): unknown {
  const who = agents ? { worker: ("agent" in step && step.agent) || "main" } : {};
  switch (step.do) {
    case "summon":
    case "preview":
      return { type: "tool_execution_end", ts, toolName: "skill_summon", args: { q: "fixture" }, ok: true, result: { structuredContent: reply(step) }, ...who };
    case "read":
      return { type: "tool_execution_end", ts, toolName: "read_file", args: { path: step.path, ...(step.partial ? { range: [1, 20] } : {}) }, ok: true, ...who };
    case "expand":
      return { type: "skill_expanded", ts, name: step.skill };
    case "toggle":
      return { type: "ui_toggle", ts, layer: "live" };
    case "end":
      return { type: "session_shutdown", ts };
  }
}
