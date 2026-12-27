import { createHash } from "node:crypto";
import { readdirSync, readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { buildGraph, canonicalJson, canonMatcher, displayText, MAX_INSTANCES, pinsFromArborIdentity, sha256 } from "../src/index.js";
import { published } from "../scripts/fixtures.js";

describe("hashing", () => {
  it.each(["", "abc", "é", "漢字 🌳", "\ud800", "x".repeat(55), "x".repeat(56), "x".repeat(64), "y".repeat(100_000)])("agrees with node:crypto (%#)", (text) => {
    expect(sha256(text)).toBe(createHash("sha256").update(text, "utf8").digest("hex"));
  });

  it("canonical JSON ignores key order and absent fields", () => {
    expect(canonicalJson({ b: 1, a: [{ d: undefined, c: "x" }] })).toBe('{"a":[{"c":"x"}],"b":1}');
  });
});

describe("bounds", () => {
  it("cuts long text and says so", () => {
    expect(displayText("x".repeat(1_000_000))).toBe(`${"x".repeat(79)}…`);
  });

  it("trims a long run of slashes without slowing down", () => {
    const verify = canonMatcher(published.canon, published.pins).verify;
    const started = performance.now();
    const slashes = "/".repeat(200_000);
    expect(verify({ repoUrl: "https://github.com/a/b", ref: "main", subpath: `${slashes}x` })).toBeNull();
    expect(verify({ sourceUrl: `https://github.com/mattpocock/skills/blob/main/skills/productivity/grill-me${slashes}` })).toMatchObject({ kind: "verified" });
    expect(performance.now() - started).toBeLessThan(500);
  });

  it("stops at the instance limit and reports what it left out", () => {
    const entries = Array.from({ length: MAX_INSTANCES + 5 }, (_, i) => ({
      seenIn: "disk" as const,
      rawName: `qzx${i}`,
      source: { kind: "user" as const, scope: "global" as const, locator: `/${i}` },
    }));
    const g = buildGraph({ entries, gaps: [] }, { ...published.canon, generics: [], named: [] }, published.pins);
    expect(g.instances).toHaveLength(MAX_INSTANCES);
    expect(g.diagnostics).toEqual([{ kind: "limit-reached", what: "instances", omitted: 5 }]);
  });
});

describe("the package", () => {
  it("imports nothing but itself", () => {
    const src = new URL("../src/", import.meta.url);
    for (const file of readdirSync(src)) {
      for (const [, from] of readFileSync(new URL(file, src), "utf8").matchAll(/from "([^"]+)"/g)) expect(from, file).toMatch(/^\.\//);
    }
  });

  it("takes only routes from an identity file without SKILL.md hashes: its other hashes are of registry records", () => {
    const pins = pinsFromArborIdentity({
      schema: "skill-heaven.arbor-identity-context/v1",
      commit: "c",
      skills: { "a/b": { contentSha256: "a".repeat(64), sourceUrl: "https://github.com/a/b/blob/main/SKILL.md", canonicalPath: "registry/named/a/b.md" } },
    });
    expect(pins).toEqual({ revision: "c", skills: { "a/b": { sourceUrl: "https://github.com/a/b/blob/main/SKILL.md" } } });
  });

  it("recognizes an installed SKILL.md by the hash the Tree publishes, never by the record's", () => {
    const sourceUrl = "https://github.com/a/b/blob/main/SKILL.md";
    const pins = pinsFromArborIdentity({
      schema: "gaia.arbor-identity/v1",
      sourceRevision: "r",
      skills: {
        "a/b": { contentSha256: "a".repeat(64), skillFileSha256: "b".repeat(64), sourceUrl },
        "a/unread": { contentSha256: "c".repeat(64), skillFileSha256: null, sourceUrl: null },
      },
    });
    expect(pins).toEqual({ revision: "r", skills: { "a/b": { sourceUrl, skillSha256: "b".repeat(64) }, "a/unread": { sourceUrl: null } } });
    const canon = {
      revision: "r",
      generics: [{ id: "g", name: "G", type: "basic" as const, prerequisites: [] }],
      named: [{ id: "a/b", name: "b", genericRef: "g", level: "2★", branch: "standard" as const }],
    };
    const { verify } = canonMatcher(canon, pins);
    expect(verify({ sha256: "b".repeat(64) })).toMatchObject({ kind: "verified", namedId: "a/b", basis: "content-pin", content: "same" });
    expect(verify({ sha256: "a".repeat(64) })).toBeNull();
  });
});
