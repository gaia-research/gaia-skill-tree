// What each fixture must show, written by hand. The files hold what the core
// produced, so comparing with them alone would only prove that it repeats itself.

import { readdirSync, readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { buildGraph, buildOverlay, canonicalJson, diffGraphs, viewOf, type Overlay, type PersonalGraphSnapshot } from "../src/index.js";
import { fixtureOf, FIXTURES, pinsFor, published, scenarios, type Fixture } from "../scripts/fixtures.js";
import { SCENARIOS } from "../scripts/scenarios.js";
import { claudeMock } from "./adapters/claude-mock.js";
import { genericMock } from "./adapters/generic-mock.js";

const load = (id: string): Fixture => JSON.parse(readFileSync(new URL(`${id}.json`, FIXTURES), "utf8")) as Fixture;
const ids = scenarios().map((s) => s.id);
const graphOf = (id: string): PersonalGraphSnapshot => {
  const f = load(id);
  return buildGraph(f.inventory, published.canon, pinsFor(f));
};
const overlayOf = (id: string): Overlay => load(id).expected.overlay;
const node = (g: PersonalGraphSnapshot, id: string) => g.nodes.find((n) => n.id === id);
const named = (g: PersonalGraphSnapshot, rawName: string) => g.instances.filter((i) => i.rawName === rawName);

describe("every fixture", () => {
  it("has a file, and no file is left over", () => {
    const files = readdirSync(FIXTURES).filter((f) => f !== "canon.json").map((f) => f.replace(".json", ""));
    expect(files.sort()).toEqual([...ids].sort());
  });

  it.each(ids)("%s is what its scenario produces (npm run fixtures)", (id) => {
    const scenario = scenarios().find((s) => s.id === id)!;
    expect(load(id)).toEqual(JSON.parse(JSON.stringify(fixtureOf(scenario))));
  });

  it.each(ids)("%s gives byte-identical overlays from both hosts", (id) => {
    const f = load(id);
    const agents = f.host.capabilities.agentAttribution.state !== "unsupported";
    const graph = graphOf(id);
    const pins = pinsFor(f);
    const [a, b] = [claudeMock(f.events.claude, agents), genericMock(f.events.generic, agents)].map((observations) =>
      canonicalJson(buildOverlay(graph, observations, f.host, published.canon, pins)),
    );
    expect(a).toBe(b);
    expect(a).toBe(canonicalJson(f.expected.overlay));
  });

  it.each(ids)("%s draws only canon edges between skills that are there", (id) => {
    const g = graphOf(id);
    const present = new Map(g.nodes.map((n) => [n.id, n]));
    const canon = new Map(published.canon.generics.map((x) => [x.id, x]));
    for (const e of g.edges) {
      expect(present.get(e.from)?.kind).toBe("capability");
      expect(present.get(e.to)?.kind).toBe("capability");
      if (e.type === "prerequisite") expect(canon.get(e.to)!.prerequisites).toContain(e.from);
    }
    for (const n of g.nodes) {
      if (n.kind === "local") expect(n.canonRank).toBeUndefined();
      if (n.role === "context") expect(n.instanceKeys).toEqual([]);
    }
  });

  it.each(ids)("%s does not depend on the order skills were found in", (id) => {
    const f = load(id);
    const turned = { ...f.inventory, entries: [...f.inventory.entries].reverse() };
    expect(canonicalJson(buildGraph(turned, published.canon, pinsFor(f)))).toBe(canonicalJson(graphOf(id)));
  });
});

describe("the graph", () => {
  it("F1: an empty session is an empty tree", () => {
    expect(graphOf("F1")).toMatchObject({ nodes: [], edges: [], instances: [], diagnostics: [], listing: { total: 0, included: 0 } });
  });

  it("F2: keeps every source in one graph and says the listing was cut", () => {
    const g = graphOf("F2");
    expect(new Set(g.instances.map((i) => i.source.kind))).toEqual(new Set(["user", "project", "plugin", "bundled", "synced"]));
    expect(node(g, "grill-me")).toMatchObject({ kind: "capability", role: "possessed", canonRank: { namedId: "mattpocock/grill-me" } });
    expect(g.diagnostics).toEqual([{ kind: "gap", gap: { source: "user", reason: "not-consented" } }]);
    expect(overlayOf("F2").notices).toEqual(["listing-truncated"]);
  });

  it("F3: one name with two contents is two skills; one content in two plugins is one", () => {
    const g = graphOf("F3");
    const [user, project] = ["user", "project"].map((kind) => named(g, "release").find((i) => i.source.kind === kind)!);
    expect(project).toMatchObject({ visibility: "session-listed" });
    expect(user).toMatchObject({ visibility: "on-disk-only", shadowedBy: project!.key });
    expect(g.nodes.map((n) => n.instanceKeys.length).sort()).toEqual([1, 1, 2]);
    expect(g.diagnostics.map((d) => d.kind)).toEqual(["name-collision"]);
  });

  it("F4: shows what a fusion lacks and what could be fused, and only in the Gaia view", () => {
    const g = graphOf("F4");
    expect(node(g, "document-editing")).toMatchObject({ role: "context", contextReason: "missing-prerequisite" });
    expect(node(g, "mcp-debugger-control")).toMatchObject({ role: "context", contextReason: "eligible-fusion" });
    const mine = viewOf(g, "mine");
    expect(mine.nodes.map((n) => n.id)).toEqual(["grill-me", "grill-with-docs", "mcp-integration", "refactor-code", "ubiquitous-language"]);
    expect(mine.edges.map((e) => `${e.from}>${e.to}`)).toEqual(["grill-me>grill-with-docs", "ubiquitous-language>grill-with-docs"]);
    expect(viewOf(g, "gaia").nodes).toEqual(g.nodes);
  });

  it("F5: a likely match stays a suggestion", () => {
    const g = graphOf("F5");
    expect(g.edges).toEqual([]);
    expect(g.nodes.every((n) => n.kind === "local")).toBe(true);
    expect(named(g, "zzyzx")[0]!.canonical).toEqual({ kind: "unmapped" });
    expect(named(g, "pytest-patterns")[0]!.canonical).toMatchObject({ kind: "plausible", candidates: [{ basis: "name" }] });
    expect(named(g, "flaky")[0]!.canonical).toMatchObject({ kind: "plausible", candidates: expect.arrayContaining([expect.objectContaining({ genericRef: "e2e-testing", basis: "word-overlap" })]) });
  });

  it("F13: pins from another revision verify nothing", () => {
    const g = graphOf("F13");
    expect(g.instances.some((i) => i.canonical.kind === "verified")).toBe(false);
    expect(g.diagnostics.map((d) => d.kind)).toEqual(["revision-mismatch"]);
  });

  it("F15: equal bytes prove a renamed skill, a changed file says so, and a suite links its part", () => {
    const g = graphOf("F15");
    expect(named(g, "my-brainstorm")[0]!.canonical).toMatchObject({ kind: "verified", namedId: "obra/brainstorming", basis: "content-pin", content: "same" });
    expect(named(g, "taste-skill")[0]!.canonical).toMatchObject({ kind: "verified", basis: "source-route", content: "differs" });
    expect(g.edges).toContainEqual(expect.objectContaining({ from: "design-source-import", to: "video-composition", type: "suite-member" }));
  });

  it("explains a consented scan as an upgrade, not as a skill lost and another found", () => {
    const listing = { total: 1, included: 1 };
    const source = { kind: "user", scope: "global", hostLabel: "userSettings" } as const;
    const pins = pinsFor(load("F15"));
    const before = buildGraph({ entries: [{ seenIn: "listing", rawName: "brainstorming", source }], gaps: [], listing }, published.canon, pins);
    const after = buildGraph(
      {
        entries: [
          { seenIn: "listing", rawName: "brainstorming", source },
          { seenIn: "disk", rawName: "brainstorming", contentSha256: "b".repeat(64), source: { kind: "user", scope: "global", locator: "/x" } },
        ],
        gaps: [],
        listing,
      },
      published.canon,
      pins,
    );
    const diff = diffGraphs(before, after);
    expect(diff.instances).toEqual({ added: [], removed: [] });
    expect(diff.upgraded).toMatchObject([{ name: "brainstorming", namedId: "obra/brainstorming" }]);
  });

  it("refuses a cycle instead of drawing it", () => {
    const generic = (id: string, prerequisites: string[]) => ({ id, name: id, type: "fusion" as const, prerequisites });
    const canon = {
      revision: "r",
      generics: [generic("a", ["b"]), generic("b", ["a"])],
      named: ["a", "b"].map((x) => ({ id: `x/${x}`, name: x, genericRef: x, level: "2★", branch: "standard" as const })),
    };
    const pins = { revision: "r", skills: { "x/a": { sourceUrl: null, skillSha256: "a".repeat(64) }, "x/b": { sourceUrl: null, skillSha256: "b".repeat(64) } } };
    const entries = ["a", "b"].map((x) => ({ seenIn: "disk" as const, rawName: x, contentSha256: x.repeat(64), source: { kind: "user" as const, scope: "global" as const, locator: x } }));
    const g = buildGraph({ entries, gaps: [] }, canon, pins);
    expect(g.edges).toHaveLength(1);
    expect(g.diagnostics).toEqual([{ kind: "cycle-rejected", from: "b", to: "a" }]);
  });

  it("does not verify an address that several published skills share", () => {
    const shared = "https://github.com/ruvnet/ruflo";
    expect(Object.values(published.pins.skills).filter((p) => p.sourceUrl === shared).length).toBeGreaterThan(1);
    const g = buildGraph(
      { entries: [{ seenIn: "disk", rawName: "x", source: { kind: "user", scope: "global", locator: "x", repoUrl: shared, ref: "main", subpath: "" } }], gaps: [] },
      published.canon,
      published.pins,
    );
    expect(g.instances[0]!.canonical.kind).not.toBe("verified");
  });
});

describe("the overlay", () => {
  it("F6: a summoned skill you have lights its own node, and only a whole read counts as read", () => {
    const o = overlayOf("F6");
    expect(o.visitors).toEqual([]);
    expect(o.halos).toMatchObject([{ nodeId: "grill-me", match: "instance", phase: "body-read", count: 1, agents: [{ id: null }] }]);
    expect(SCENARIOS.find((s) => s.id === "F6")!.steps).toContainEqual(expect.objectContaining({ do: "read", partial: true }));
    const f = load("F6");
    const early = claudeMock(f.events.claude.slice(0, 2), true);
    expect(buildOverlay(graphOf("F6"), early, f.host, published.canon, pinsFor(f)).halos[0]!.phase).toBe("materialized");
  });

  it("F7: a published skill you lack is a canon visitor; its preview is not a second one", () => {
    const o = overlayOf("F7");
    expect(o.halos).toEqual([]);
    expect(o.visitors).toMatchObject([{ kind: "canon", canonical: { namedId: "obra/brainstorming" }, phase: "materialized", count: 1 }]);
  });

  it("F8: a skill from elsewhere is an external visitor with its origin", () => {
    expect(overlayOf("F8").visitors).toMatchObject([
      { kind: "external", label: "log-reader", phase: "body-read", origin: { repoUrl: "https://github.com/someone/tools", ref: "main" } },
    ]);
  });

  it("F9: a repeat raises one count, and each agent keeps its own mark", () => {
    const o = overlayOf("F9");
    expect(o.halos).toMatchObject([{ count: 2, agents: [{ id: null }, { id: "agent-1" }] }]);
    expect(o.visitors.map((v) => [v.label, v.count, v.agents]).sort()).toEqual([
      ["brainstorming", 1, [{ id: "agent-1" }]],
      ["log-reader", 1, [{ id: "agent-2" }]],
    ]);
  });

  it("F10: what the host cannot see is said, never filled in", () => {
    const o = overlayOf("F10");
    expect(o.visitors).toMatchObject([{ phase: "materialized", agents: [] }]);
    expect(o.notices).toEqual(["agents-not-reported", "native-activity-not-observable", "read-not-observable"]);
  });

  it("F11: hostile text comes out as short plain text, and bad addresses not at all", () => {
    const f = load("F11");
    const g = graphOf("F11");
    const painted = [
      ...g.nodes.map((n) => n.label),
      ...g.instances.flatMap((i) => [i.name, i.description ?? "", i.source.hostLabel ?? ""]),
      ...f.expected.overlay.visitors.flatMap((v) => [v.label, ...v.agents.map((a) => a.id ?? "")]),
    ];
    // eslint-disable-next-line no-control-regex
    for (const text of painted) expect(text).not.toMatch(/[\u0000-\u001f\u007f-\u009f\u200b-\u200f\u202a-\u202e\u2066-\u2069◇◆‹›]/);
    const climber = named(g, "climber")[0]!;
    expect(climber.source).toEqual({ kind: "user", scope: "global", locator: climber.source.locator });
    expect(f.expected.overlay.visitors[0]!.origin).toEqual({ ref: "main" });
    expect(JSON.stringify(f.expected.overlay)).not.toContain("secret");
  });

  it("F12: hiding changes nothing, and the end moves every mark to history", () => {
    const f = load("F12");
    const o = f.expected.overlay;
    expect([o.halos, o.visitors]).toEqual([[], []]);
    expect(o.history.map((h) => [h.label, h.lastPhase, h.placement]).sort()).toEqual([
      ["grill-me", "body-read", "halo"],
      ["log-reader", "materialized", "visitor"],
    ]);
    const untouched = f.events.claude.filter((e) => (e as { hook: string }).hook !== "command.run");
    expect(untouched.length).toBeLessThan(f.events.claude.length);
    expect(canonicalJson(buildOverlay(graphOf("F12"), claudeMock(untouched, true), f.host, published.canon, pinsFor(f)))).toBe(canonicalJson(o));
  });

  it("F13: a skill that cannot be checked is unresolved, not external", () => {
    const o = overlayOf("F13");
    expect([o.halos, o.visitors]).toEqual([[], []]);
    expect(o.unresolved).toMatchObject([{ reason: "revision-mismatch" }]);
    expect(o.notices).toEqual(["revision-mismatch"]);
  });

  it("F14: an ambiguous native name is not guessed", () => {
    const o = overlayOf("F14");
    expect(o.halos).toMatchObject([{ match: "name-listed", phase: "body-read" }]);
    expect(o.unresolved).toMatchObject([{ reason: "ambiguous-name" }]);
  });

  it("F16: a listed skill of the same name keeps a visitor from being called not installed", () => {
    const [visitor] = overlayOf("F16").visitors;
    expect(visitor!.possiblyInstalled).toEqual(graphOf("F16").instances.map((i) => i.key));
    expect(overlayOf("F7").visitors[0]!.possiblyInstalled).toBeUndefined();
  });

  it("a different implementation of a capability you have lights that capability", () => {
    const f = load("F6");
    const [seen] = claudeMock(f.events.claude, true);
    const other = published.canon.named.find((n) => n.genericRef === "automated-testing" && n.id === "garrytan/health")!;
    const g = buildGraph(
      { entries: [{ seenIn: "disk", rawName: "p", source: { kind: "user", scope: "global", locator: "p", repoUrl: "https://github.com/aiskillstore/marketplace", ref: "main", subpath: "skills/0xdarkmatter/python-pytest-patterns" } }], gaps: [] },
      published.canon,
      published.pins,
    );
    const skillIdentity = { id: other.id, name: other.name, sourceUrl: published.pins.skills[other.id]!.sourceUrl! };
    const o = buildOverlay(g, [{ ...seen!, skillIdentity }], f.host, published.canon, published.pins);
    expect(o.halos).toMatchObject([{ nodeId: "automated-testing", match: "capability" }]);
  });

  it("a read that was only reported is not shown as a read", () => {
    const f = load("F8");
    const observations = claudeMock(f.events.claude, true).map((o) => ({ ...o, observationKind: "reported" as const }));
    expect(buildOverlay(graphOf("F8"), observations, f.host, published.canon, pinsFor(f)).visitors[0]!.phase).toBe("materialized");
  });
});
