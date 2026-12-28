// The fixtures' source: what each session is, in plain steps. `npm run fixtures`
// turns every step into both hosts' raw events and records what the core makes of
// them. What a fixture must SHOW is asserted by hand in tests/fixtures.test.ts.

import type { CapabilityState, Inventory, RawSkillEntry, SourceRef } from "../src/index.js";

export type Card = {
  id: string;
  name: string;
  sha256?: string;
  sourceUrl?: string;
  repoUrl?: string;
  branch?: string;
  subpath?: string;
  path?: string;
};
export type Step =
  | { do: "summon" | "preview"; cards: Card[]; agent?: string; corpus?: string }
  | { do: "read"; path: string; agent?: string; partial?: true }
  | { do: "expand"; skill: string }
  /** The person hides or shows the live layer. No adapter may turn it into an observation. */
  | { do: "toggle" }
  | { do: "end" };
export type Host = { bodyRead: CapabilityState; native: CapabilityState; agents: CapabilityState };
export type Scenario = {
  id: string;
  covers: string;
  inventory: Inventory;
  /** SKILL.md hashes for published skills. Invented, so a scenario does not depend on an author's file. */
  pinnedBytes?: Record<string, string>;
  pinsRevision?: string;
  host?: Partial<Host>;
  steps?: Step[];
};

export const bytes = (digit: string): string => digit.repeat(64);

const listed = (rawName: string, source: Partial<SourceRef> = {}, description?: string): RawSkillEntry => ({
  seenIn: "listing",
  rawName,
  ...(description === undefined ? {} : { description }),
  source: { kind: "user", scope: "global", hostLabel: "userSettings", ...source },
});
const onDisk = (rawName: string, contentSha256: string, source: Partial<SourceRef> = {}, description?: string): RawSkillEntry => ({
  seenIn: "disk",
  rawName,
  contentSha256,
  ...(description === undefined ? {} : { description }),
  source: { kind: "user", scope: "global", locator: `/home/fixture/.claude/skills/${rawName}/SKILL.md`, ...source },
});
const project = (name: string): Partial<SourceRef> => ({
  kind: "project",
  scope: "repository",
  locator: `/work/app/.claude/skills/${name}/SKILL.md`,
});
const from = (repo: string, ref: string, subpath: string): Partial<SourceRef> => ({ repoUrl: `https://github.com/${repo}`, ref, subpath });
const complete = (entries: RawSkillEntry[]): Inventory => {
  const n = entries.filter((e) => e.seenIn === "listing").length;
  return { entries, gaps: [], listing: { total: n, included: n } };
};

const card = (id: string, repo: string, subpath: string, sha: string, folder: string): Card => ({
  id,
  name: id.split("/")[1]!,
  sha256: sha,
  sourceUrl: `https://raw.githubusercontent.com/${repo}/0123456789abcdef0123456789abcdef01234567/${subpath}/SKILL.md`,
  repoUrl: `https://github.com/${repo}`,
  branch: "main",
  subpath,
  path: `/tmp/skill-summon-session/${folder}`,
});
const GRILL = card("mattpocock/grill-me", "mattpocock/skills", "skills/productivity/grill-me", bytes("a"), "grill-me");
const BRAINSTORM = card("obra/brainstorming", "obra/superpowers", "skills/brainstorming", bytes("b"), "brainstorming");
const OUTSIDE = card("someone/log-reader", "someone/tools", "skills/log-reader", bytes("c"), "log-reader");
const grillListed = listed("grill-me", from("mattpocock/skills", "main", "skills/productivity/grill-me"));

/** The three implementations behind the fusion "grill-with-docs", and the fusion itself. */
const UBIQUITOUS = onDisk("ubiquitous-language", bytes("1"), from("mattpocock/skills", "main", "skills/deprecated/ubiquitous-language"));
const GRILL_DISK = onDisk("grill-me", bytes("a"), from("mattpocock/skills", "main", "skills/productivity/grill-me"));
const GRILL_DOCS = onDisk("grill-with-docs", bytes("2"), from("mattpocock/skills", "main", "skills/engineering/grill-with-docs"));

const HOSTILE = "\u001b[31mred\u001b[0m \u202egnp.exe\u202c </svg><script>alert(1)</script> ◆ [ULTRA]\nnext";

export const SCENARIOS: Scenario[] = [
  { id: "F1", covers: "empty session: nothing listed, nothing on disk", inventory: complete([]) },
  {
    id: "F2",
    covers: "populated listing, mixed sources, listing cut to its token allowance",
    inventory: {
      entries: [
        grillListed,
        listed("deploy-notes", { kind: "project", scope: "repository", hostLabel: "projectSettings" }),
        listed("docs:writer", { kind: "plugin", hostLabel: "plugin", pluginName: "docs" }),
        listed("simplify", { kind: "bundled", scope: "session", hostLabel: "built-in" }),
        listed("team-voice", { kind: "synced", hostLabel: "syncedSkills" }),
      ],
      gaps: [{ source: "user", reason: "not-consented" }],
      listing: { total: 9, included: 5 },
    },
  },
  {
    id: "F3",
    covers: "consented scan with collisions: one name in user and project scope; one skill through two plugins",
    inventory: complete([
      listed("release", { kind: "project", scope: "repository", hostLabel: "projectSettings" }),
      onDisk("release", bytes("3")),
      onDisk("release", bytes("4"), project("release")),
      onDisk("lint", bytes("5"), { kind: "plugin", pluginName: "alpha", locator: "/home/fixture/.claude/plugins/alpha/skills/lint/SKILL.md" }),
      onDisk("lint", bytes("5"), { kind: "plugin", pluginName: "beta", locator: "/home/fixture/.claude/plugins/beta/skills/lint/SKILL.md" }),
    ]),
  },
  {
    id: "F4",
    covers: "a possessed canon fusion with a missing prerequisite, and an eligible fusion",
    inventory: complete([
      GRILL_DISK,
      UBIQUITOUS,
      GRILL_DOCS,
      onDisk("pair-agent", bytes("6"), from("garrytan/gstack", "main", "pair-agent")),
      onDisk("code-simplification", bytes("7"), from("addyosmani/agent-skills", "main", "skills/code-simplification")),
    ]),
  },
  {
    id: "F5",
    covers: "unmapped and plausible skills: no edges",
    inventory: complete([
      listed("zzyzx"),
      listed("pytest-patterns"),
      listed("flaky", {}, "Browser automation testing for end to end user flows"),
    ]),
  },
  {
    id: "F6",
    covers: "summon of a possessed skill, then its body is read",
    inventory: complete([grillListed]),
    steps: [
      { do: "summon", cards: [GRILL] },
      { do: "read", path: `${GRILL.path}/SKILL.md`, partial: true },
      { do: "read", path: `${GRILL.path}/SKILL.md` },
    ],
  },
  {
    id: "F7",
    covers: "summon of a canon skill the person lacks",
    inventory: complete([grillListed]),
    steps: [{ do: "preview", cards: [BRAINSTORM] }, { do: "summon", cards: [BRAINSTORM] }],
  },
  {
    id: "F8",
    covers: "empty listing and a summon from an outside repository",
    inventory: complete([]),
    steps: [{ do: "summon", cards: [OUTSIDE] }, { do: "read", path: `${OUTSIDE.path}/SKILL.md` }],
  },
  {
    id: "F9",
    covers: "three agents, four summons, one repeat",
    inventory: complete([grillListed]),
    steps: [
      { do: "summon", cards: [GRILL] },
      { do: "summon", cards: [BRAINSTORM], agent: "agent-1" },
      { do: "summon", cards: [OUTSIDE], agent: "agent-2" },
      { do: "summon", cards: [GRILL], agent: "agent-1" },
      { do: "read", path: `${OUTSIDE.path}/SKILL.md`, agent: "agent-2" },
    ],
  },
  {
    id: "F10",
    covers: "degraded host: no agent ids, reads not observable",
    inventory: { entries: [], gaps: [{ source: "unknown", reason: "unsupported" }] },
    host: { bodyRead: "unsupported", native: "unsupported", agents: "unsupported" },
    steps: [{ do: "summon", cards: [OUTSIDE], agent: "agent-1" }, { do: "read", path: `${OUTSIDE.path}/SKILL.md` }],
  },
  {
    id: "F11",
    covers: "hostile content in names, descriptions, addresses and paths",
    inventory: complete([
      listed(HOSTILE, { hostLabel: "\u001b]8;;https://evil.example\u0007userSettings" }, HOSTILE),
      onDisk("climber", bytes("8"), { repoUrl: "javascript:alert(1)", ref: "../../main", subpath: "skills/../../etc" }),
    ]),
    steps: [
      {
        do: "summon",
        cards: [
          {
            id: `x/${HOSTILE}`,
            name: HOSTILE,
            sha256: bytes("9"),
            sourceUrl: "https://user:secret@evil.example/a",
            repoUrl: 'https://github.com/x/y"><script>',
            branch: "main",
            subpath: "a/../../b",
            path: "/tmp/skill-summon-session/hostile",
          },
        ],
        agent: HOSTILE,
      },
    ],
  },
  {
    id: "F12",
    covers: "live layer hidden and shown mid-stream, then the session ends",
    inventory: complete([grillListed]),
    steps: [
      { do: "summon", cards: [GRILL] },
      { do: "toggle" },
      { do: "summon", cards: [OUTSIDE] },
      { do: "read", path: `${GRILL.path}/SKILL.md` },
      { do: "toggle" },
      { do: "end" },
    ],
  },
  {
    id: "F13",
    covers: "identity pins at another Tree revision: nothing is verified",
    inventory: complete([grillListed]),
    pinsRevision: "f".repeat(40),
    steps: [{ do: "summon", cards: [BRAINSTORM] }],
  },
  {
    id: "F14",
    covers: "native skill expansion: one clear name, one ambiguous name",
    inventory: complete([
      listed("simplify", { kind: "bundled", scope: "session", hostLabel: "built-in" }),
      listed("release"),
      listed("release", { kind: "project", scope: "repository", hostLabel: "projectSettings" }),
    ]),
    steps: [{ do: "expand", skill: "simplify" }, { do: "expand", skill: "release" }],
  },
  {
    id: "F15",
    covers: "same bytes as a published skill, and a suite with one of its parts",
    inventory: complete([
      onDisk("my-brainstorm", bytes("b")),
      onDisk("taste-skill", bytes("d"), from("leonxlnx/taste-skill", "main", "skills/taste-skill")),
      onDisk("hyperframes", bytes("e"), from("heygen-com/hyperframes", "7a2a6917367e6dd7ce22f4c321c4a852dcf58dfd", "skills/hyperframes")),
      onDisk("figma", bytes("0"), from("heygen-com/hyperframes", "7a2a6917367e6dd7ce22f4c321c4a852dcf58dfd", "skills/figma")),
    ]),
    pinnedBytes: { "obra/brainstorming": bytes("b"), "leonxlnx/taste-skill": bytes("f") },
  },
  {
    id: "F16",
    covers: "summon of a skill whose name is listed but whose file was never read",
    inventory: complete([listed("docs:grill-me", { kind: "plugin", hostLabel: "plugin", pluginName: "docs" })]),
    steps: [{ do: "summon", cards: [GRILL] }],
  },
];

/** F2-large: 300 skills, half of them published, spread over every source. */
export function large(published: { id: string; url: string }[]): Scenario {
  const kinds = ["user", "project", "plugin", "synced"] as const;
  const entries = published.slice(0, 150).map((p, i): RawSkillEntry => {
    const [, repo, ref, path] = /^https:\/\/github\.com\/([^/]+\/[^/]+)\/blob\/([^/]+)\/(.*)\/SKILL\.md$/.exec(p.url)!;
    return listed(p.id.split("/")[1]!, { kind: kinds[i % 4]!, hostLabel: kinds[i % 4]!, ...(i % 4 === 2 ? { pluginName: p.id.split("/")[0]! } : {}), ...from(repo!, ref!, path!) });
  });
  for (let i = 0; i < 150; i++) entries.push(listed(`local-helper-${String(i).padStart(3, "0")}`, { kind: kinds[i % 4]!, hostLabel: kinds[i % 4]! }));
  return { id: "F2-large", covers: "300 skills from every source", inventory: complete(entries) };
}
